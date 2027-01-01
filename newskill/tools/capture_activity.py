#!/usr/bin/env python3
"""Captura a la vez tráfico USB (usbmon) y teclas (evdev) de un teclado.

Necesita root para leer /sys/kernel/debug/usb/usbmon. Ejemplo:
  pkexec python3 tools/capture_activity.py --vid 258a --pid 010c --seconds 20 --outdir captures/magegee-prueba

Guarda:
  <outdir>/usbmon.jsonl  una línea por URB del dispositivo (crudo + datos)
  <outdir>/evdev.jsonl   una línea por evento de teclado del dispositivo
  <outdir>/capture.json  metadatos de la captura

Si usbmon no está cargado:
  pkexec modprobe usbmon
"""
import argparse
import glob
import json
import os
import re
import select
import sys
import threading
import time
from pathlib import Path


def read(path, default=""):
    try:
        return Path(path).read_text(errors="replace").strip()
    except OSError:
        return default


def norm_id(value):
    return value.lower().replace("0x", "").zfill(4)


def find_usb_device(vid, pid):
    vid, pid = norm_id(vid), norm_id(pid)
    for base in sorted(glob.glob("/sys/bus/usb/devices/*")):
        v = read(base + "/idVendor")
        p = read(base + "/idProduct")
        if v.lower() == vid and p.lower() == pid:
            return {
                "sysfs": base,
                "vid": v.lower(),
                "pid": p.lower(),
                "manufacturer": read(base + "/manufacturer"),
                "product": read(base + "/product"),
                "busnum": int(read(base + "/busnum", "0")),
                "devnum": int(read(base + "/devnum", "0")),
            }
    return None


def find_events(vid, pid):
    vid, pid = norm_id(vid), norm_id(pid)
    result = []
    text = read("/proc/bus/input/devices")
    for block in text.split("\n\n"):
        m = re.search(r"Vendor=([0-9a-fA-F]+)\s+Product=([0-9a-fA-F]+)", block)
        if not m:
            continue
        if m.group(1).lower() != vid or m.group(2).lower() != pid:
            continue
        nm = re.search(r'^N: Name="(.*)"', block, re.M)
        pm = re.search(r"^P: Phys=(.*)", block, re.M)
        hm = re.search(r"^H: Handlers=(.*)", block, re.M)
        name = nm.group(1) if nm else ""
        phys = pm.group(1).strip() if pm else ""
        handlers = hm.group(1).split() if hm else []
        for h in handlers:
            if h.startswith("event"):
                result.append({
                    "node": "/dev/input/" + h,
                    "name": name,
                    "phys": phys,
                })
    return result


def load_key_names():
    names = {}
    path = "/usr/include/linux/input-event-codes.h"
    try:
        text = Path(path).read_text(errors="replace")
    except OSError:
        return names
    for m in re.finditer(r"^#define\s+(KEY_[A-Z0-9_]+)\s+(0x[0-9a-fA-F]+|\d+)", text, re.M):
        names[int(m.group(2), 0)] = m.group(1)
    return names


def parse_usbmon_line(line):
    """Convierte una línea de usbmon en un dict. Conserva siempre la línea cruda."""
    raw = line.rstrip("\n")
    parts = raw.split()
    entry = {"raw": raw}
    if len(parts) < 6:
        return entry
    entry["tag"] = parts[0]
    try:
        entry["time"] = float(parts[1])
    except ValueError:
        return entry
    entry["event"] = parts[2]
    addr = parts[3]
    m = re.match(r"^([A-Za-z]+):(\d+):(\d+):(\d+)$", addr)
    if not m:
        return entry
    entry["transfer_type"] = m.group(1)
    entry["bus"] = int(m.group(2))
    entry["dev"] = int(m.group(3))
    entry["endpoint"] = int(m.group(4))
    entry["address"] = addr
    entry["status"] = parts[4]
    entry["length"] = parts[5]

    # Datos: usbmon agrupa los bytes en bloques (por ejemplo 06080000).
    before, sep, after = raw.partition(" = ")
    if sep:
        chunks = [t.lower() for t in after.split() if re.fullmatch(r"[0-9a-fA-F]+", t)]
        joined = "".join(chunks)
        if joined and len(joined) % 2 == 0:
            entry["data_hex"] = joined
        # Paquete de setup de una transferencia de control: tras la marca 's'.
        sm = re.search(r"\bs\s+([0-9a-fA-F ]+)$", before)
        if sm:
            toks = sm.group(1).split()
            if len(toks) >= 5:
                setup = "".join(toks[:5]).lower()
                if len(setup) % 2 == 0:
                    entry["setup_hex"] = setup
    return entry


def main():
    ap = argparse.ArgumentParser(description="Captura usbmon + evdev de un teclado USB")
    ap.add_argument("--vid", required=True, help="VID en hex (ej. 258a)")
    ap.add_argument("--pid", required=True, help="PID en hex (ej. 010c)")
    ap.add_argument("--seconds", type=float, default=20, help="duración de la captura")
    ap.add_argument("--outdir", required=True, help="carpeta de salida")
    args = ap.parse_args()

    dev = find_usb_device(args.vid, args.pid)
    if not dev:
        print("No encuentro el USB %s:%s. Mira lsusb." % (args.vid, args.pid), file=sys.stderr)
        return 1

    bus, devnum = dev["busnum"], dev["devnum"]
    usbmon_path = "/sys/kernel/debug/usb/usbmon/%du" % bus
    if not os.path.exists(usbmon_path):
        print("No existe %s. Ejecuta: pkexec modprobe usbmon" % usbmon_path, file=sys.stderr)
        return 2
    try:
        usbmon = open(usbmon_path, "r", errors="replace")
    except OSError as exc:
        print("No puedo leer %s: %s" % (usbmon_path, exc), file=sys.stderr)
        print("Ejecuta el script con pkexec o como root.", file=sys.stderr)
        return 3

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    usb_path = outdir / "usbmon.jsonl"
    ev_path = outdir / "evdev.jsonl"
    meta_path = outdir / "capture.json"

    events = find_events(args.vid, args.pid)
    key_names = load_key_names()
    stopped = threading.Event()
    usb_count = [0, 0]  # leídas, guardadas

    def usb_reader():
        try:
            with usb_path.open("w") as out:
                for line in usbmon:
                    if stopped.is_set() and usb_count[0] > 20000:
                        break
                    usb_count[0] += 1
                    entry = parse_usbmon_line(line)
                    if entry.get("bus") == bus and entry.get("dev") == devnum:
                        entry["captured_at"] = time.time()
                        out.write(json.dumps(entry, ensure_ascii=False) + "\n")
                        out.flush()
                        usb_count[1] += 1
        except (ValueError, OSError):
            if not stopped.is_set():
                print("Error en lector usbmon", file=sys.stderr)
        except Exception as exc:
            if not stopped.is_set():
                print("Error en lector usbmon: %s" % exc, file=sys.stderr)

    thread = threading.Thread(target=usb_reader, daemon=True)
    thread.start()

    fds = {}
    for ev in events:
        try:
            fd = os.open(ev["node"], os.O_RDONLY | os.O_NONBLOCK)
            fds[fd] = ev
        except OSError as exc:
            print("No puedo abrir %s: %s" % (ev["node"], exc), file=sys.stderr)

    start = time.time()
    end = start + args.seconds
    ev_count = 0
    with ev_path.open("w") as out:
        while time.time() < end:
            if not fds:
                time.sleep(0.1)
                continue
            ready, _, _ = select.select(list(fds), [], [], 0.1)
            for fd in ready:
                try:
                    data = os.read(fd, 4096)
                except (BlockingIOError, OSError):
                    continue
                ev = fds[fd]
                for i in range(0, len(data) - 23, 24):
                    sec, usec, typ, code, val = __import__("struct").unpack("llHHi", data[i:i + 24])
                    rec = {
                        "captured_at": time.time(),
                        "kernel_time": sec + usec / 1e6,
                        "device": ev["node"],
                        "name": ev["name"],
                        "type": typ,
                        "code": code,
                        "value": val,
                    }
                    if typ == 1:
                        rec["key_name"] = key_names.get(code, "KEY_%d" % code)
                    out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    ev_count += 1
                out.flush()

    stopped.set()
    try:
        usbmon.close()
    except Exception:
        pass
    for fd in fds:
        try:
            os.close(fd)
        except OSError:
            pass
    thread.join(timeout=1.0)

    meta = {
        "device": dev,
        "usbmon": usbmon_path,
        "input_devices": events,
        "seconds": args.seconds,
        "started_at": start,
        "usbmon_lines_read": usb_count[0],
        "usbmon_lines_saved": usb_count[1],
        "evdev_events": ev_count,
    }
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    # Si se lanzó con pkexec, deja los archivos a nombre del usuario que lo pidió.
    uid = os.environ.get("PKEXEC_UID")
    if uid:
        try:
            for path in (usb_path, ev_path, meta_path):
                os.chown(path, int(uid), -1)
        except OSError:
            pass
    print("Captura guardada en %s" % outdir)
    print("  usbmon: %d líneas del dispositivo" % usb_count[1])
    print("  evdev:  %d eventos" % ev_count)
    return 0


if __name__ == "__main__":
    sys.exit(main())
