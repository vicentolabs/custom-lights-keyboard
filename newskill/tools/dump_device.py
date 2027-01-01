#!/usr/bin/env python3
"""Lista teclados HID conectados y sus nodos, sin necesitar root.

Uso:
  python3 tools/dump_device.py
  python3 tools/dump_device.py --vid 258a --pid 010c
  python3 tools/dump_device.py --vid 258a --pid 010c --json
"""
import argparse
import glob
import json
import os
import re
import sys
from pathlib import Path


def read(path, default=""):
    try:
        return Path(path).read_text(errors="replace").strip()
    except OSError:
        return default


def norm_id(value):
    return value.lower().replace("0x", "").zfill(4)


def find_usb_devices(vid=None, pid=None):
    out = []
    for base in sorted(glob.glob("/sys/bus/usb/devices/*")):
        v = read(base + "/idVendor")
        p = read(base + "/idProduct")
        if not v or not p:
            continue
        if vid and v.lower() != norm_id(vid):
            continue
        if pid and p.lower() != norm_id(pid):
            continue
        out.append({
            "sysfs": base,
            "vid": v.lower(),
            "pid": p.lower(),
            "manufacturer": read(base + "/manufacturer"),
            "product": read(base + "/product"),
            "serial": read(base + "/serial"),
            "bcdDevice": read(base + "/bcdDevice"),
            "busnum": read(base + "/busnum"),
            "devnum": read(base + "/devnum"),
        })
    return out


def hidraw_for_usb(sysfs):
    """Devuelve los /dev/hidrawN que cuelgan de este dispositivo USB."""
    result = []
    for h in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        real = os.path.realpath(h + "/device")
        if real.startswith(os.path.realpath(sysfs) + "/"):
            name = os.path.basename(h)
            try:
                desc_bytes = Path("/sys/class/hidraw/%s/device/report_descriptor" % name).read_bytes()
            except OSError:
                desc_bytes = b""
            result.append({
                "node": "/dev/" + name,
                "sysfs": h,
                "phys": read("/sys/class/hidraw/%s/device/uevent" % name),
                "report_descriptor_hex": " ".join("%02x" % b for b in desc_bytes),
            })
    return result


def input_nodes_for_usb(vid, pid):
    """Lee /proc/bus/input/devices y busca los eventN de ese VID:PID."""
    result = []
    text = read("/proc/bus/input/devices")
    for block in text.split("\n\n"):
        m = re.search(r"Vendor=([0-9a-fA-F]+)\s+Product=([0-9a-fA-F]+)", block)
        if not m:
            continue
        if m.group(1).lower() != vid.lower() or m.group(2).lower() != pid.lower():
            continue
        name = ""
        nm = re.search(r'^N: Name="(.*)"', block, re.M)
        if nm:
            name = nm.group(1)
        phys = ""
        pm = re.search(r"^P: Phys=(.*)", block, re.M)
        if pm:
            phys = pm.group(1).strip()
        handlers = []
        hm = re.search(r"^H: Handlers=(.*)", block, re.M)
        if hm:
            handlers = hm.group(1).split()
        for h in handlers:
            if h.startswith("event"):
                result.append({
                    "node": "/dev/input/" + h,
                    "name": name,
                    "phys": phys,
                    "handlers": handlers,
                })
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vid", help="VID en hex, por ejemplo 258a o 0x258a")
    ap.add_argument("--pid", help="PID en hex, por ejemplo 010c o 0x010c")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    devices = find_usb_devices(args.vid, args.pid)
    result = []
    for dev in devices:
        hids = hidraw_for_usb(dev["sysfs"])
        if not hids:
            continue
        dev["hidraw"] = hids
        dev["input"] = input_nodes_for_usb(dev["vid"], dev["pid"])
        result.append(dev)

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    if not result:
        print("No encontrado. Conecta el teclado y ejecuta: lsusb")
        print("Luego repite con: python3 tools/dump_device.py --vid XXXX --pid YYYY")
        return 1

    for dev in result:
        print("%s:%s  %s / %s  bcdDevice=%s" % (
            dev["vid"], dev["pid"], dev["manufacturer"] or "?",
            dev["product"] or "?", dev["bcdDevice"] or "?"))
        print("  bus=%s dev=%s serial=%r" % (dev["busnum"], dev["devnum"], dev["serial"]))
        for h in dev["hidraw"]:
            print("  hidraw: %s" % h["node"])
            print("    uevent: %s" % " | ".join(
                line for line in h["phys"].splitlines()
                if line.startswith(("HID_ID=", "HID_NAME=", "HID_PHYS="))))
            print("    descriptor: %d bytes" % len(h["report_descriptor_hex"].split()))
        for inp in dev["input"]:
            print("  input: %s  name=%r  phys=%r" % (inp["node"], inp["name"], inp["phys"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
