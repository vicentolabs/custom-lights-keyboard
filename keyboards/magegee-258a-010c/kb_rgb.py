#!/usr/bin/env python3
"""Control de la luz RGB del teclado BY Tech / MageGee (SinoWealth 258a:010c).

Protocolo: informe HID de característica (feature report) ID 6, 520 bytes.
Cabecera fija [06 08 00 00 01 00 7A 01] + 170 LEDs RGB (510 bytes) + relleno.

Uso:
  kb_rgb.py daemon
  kb_rgb.py set '#ff0000' [--mode solid|breath|cycle] [--brightness 90]
  kb_rgb.py on
  kb_rgb.py off
  kb_rgb.py status
"""

import argparse
import colorsys
import fcntl
import glob
import json
import math
import os
import signal
import struct
import subprocess
import sys
import time

VID = "258A"
PID = "010C"
CONFIG_DIR = os.path.expanduser("~/.config/kb-rgb")
STATE_FILE = os.path.join(CONFIG_DIR, "state.json")
SERVICE = "kb-rgb.service"

REPORT_LEN = 520
HEADER = bytes([0x06, 0x08, 0x00, 0x00, 0x01, 0x00, 0x7A, 0x01])
LED_SLOTS = 170  # 510 bytes; quedan 2 bytes de relleno hasta 520
FPS = 30
KEY_BACKSLASH = 43  # la tecla ç (debajo de Retroceso) reporta este código
KEY_F12 = 88  # Fn + F12 reporta el mismo código que F12

PRESET_COLORS = [
    "#ff0000", "#ff8000", "#ffff00", "#00ff00", "#00ffaa", "#00ffff",
    "#00aaff", "#0000ff", "#aa00ff", "#ff00aa", "#ffffff", "#ffb46b",
]

DEFAULT_STATE = {
    "enabled": False,
    "mode": "solid",
    "color": "#00aaff",
    "brightness": 0.9,
}

COLOR_NAMES = {
    "rojo": "#ff0000", "verde": "#00ff00", "azul": "#0000ff",
    "blanco": "#ffffff", "cian": "#00ffff", "amarillo": "#ffff00",
    "naranja": "#ff8000", "morado": "#8000ff", "rosa": "#ff00aa",
    "calido": "#ffb46b", "turquesa": "#00ffaa", "violeta": "#aa00ff",
}


# ----------------------------------------------------------------------------
# Dispositivo
# ----------------------------------------------------------------------------

def find_device():
    """Devuelve /dev/hidrawN de la interfaz 1 del teclado, o None."""
    wanted = "0003:0000%s:0000%s" % (VID, PID)
    fallback = None
    for dev in sorted(glob.glob("/dev/hidraw*"), key=lambda p: int(p[11:] or 0)):
        name = os.path.basename(dev)
        try:
            with open("/sys/class/hidraw/%s/device/uevent" % name) as f:
                info = dict(line.split("=", 1) for line in f.read().splitlines() if "=" in line)
        except OSError:
            continue
        if info.get("HID_ID", "").upper() != wanted:
            continue
        if info.get("HID_PHYS", "").endswith("input1"):
            return dev
        fallback = fallback or dev
    return fallback


def find_event_device():
    """Devuelve /dev/input/eventN del teclado principal (interfaz input0)."""
    for path in sorted(glob.glob("/dev/input/event*"), key=lambda p: int(p.split("event")[-1])):
        name = os.path.basename(path)
        base = "/sys/class/input/%s/device" % name
        try:
            with open(base + "/uevent") as f:
                info = dict(line.split("=", 1) for line in f.read().splitlines() if "=" in line)
            with open(base + "/phys") as f:
                phys = f.read().strip()
        except OSError:
            continue
        if info.get("PRODUCT", "").lower() == "3/258a/10c/111" and phys.endswith("input0"):
            return path
    return None


def read_keys(fd):
    """Lee eventos del teclado; devuelve los códigos de teclas pulsadas."""
    if fd is None:
        return set()
    try:
        data = os.read(fd, 4096)
    except (BlockingIOError, OSError):
        return set()
    keys = set()
    for i in range(0, len(data) - 23, 24):
        _sec, _usec, typ, code, val = struct.unpack("llHHi", data[i:i + 24])
        if typ == 1 and val == 1:
            keys.add(code)
    return keys


class Device:
    def __init__(self):
        self.fd = None
        self.path = None

    def open(self):
        path = find_device()
        if not path:
            raise FileNotFoundError("teclado 258a:010c no encontrado")
        self.fd = os.open(path, os.O_RDWR)
        self.path = path

    def close(self):
        if self.fd is not None:
            try:
                os.close(self.fd)
            except OSError:
                pass
        self.fd = None
        self.path = None

    def write(self, data):
        n = len(data)
        req = 0xC0000000 | (n << 16) | (0x48 << 8) | 0x06  # HIDIOCSFEATURE(n)
        fcntl.ioctl(self.fd, req, bytearray(data), True)


def make_frame(r, g, b):
    pkt = bytearray(REPORT_LEN)
    pkt[:len(HEADER)] = HEADER
    px = bytes((r, g, b))
    off = len(HEADER)
    for i in range(LED_SLOTS):
        pkt[off + i * 3: off + i * 3 + 3] = px
    return bytes(pkt)


# ----------------------------------------------------------------------------
# Estado
# ----------------------------------------------------------------------------

def load_state():
    state = dict(DEFAULT_STATE)
    try:
        with open(STATE_FILE) as f:
            data = json.load(f)
        if isinstance(data, dict):
            state.update(data)
    except (OSError, ValueError):
        pass
    return state


def save_state(state):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    clean = {k: state.get(k, DEFAULT_STATE[k]) for k in DEFAULT_STATE}
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(clean, f, indent=2)
    os.replace(tmp, STATE_FILE)


def next_fixed_color(state):
    cur = str(state.get("color", "")).lower()
    try:
        idx = PRESET_COLORS.index(cur)
    except ValueError:
        idx = -1
    idx = (idx + 1) % len(PRESET_COLORS)
    state["color"] = PRESET_COLORS[idx]
    state["mode"] = "solid"
    state["enabled"] = True
    return state


def parse_color(value):
    s = str(value).strip().lower()
    if s in COLOR_NAMES:
        s = COLOR_NAMES[s]
    if s.startswith("#"):
        s = s[1:]
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        raise ValueError("color no válido: %r (usa #rrggbb)" % value)
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def color_at(state, t):
    r, g, b = parse_color(state.get("color", "#00aaff"))
    mode = state.get("mode", "solid")
    try:
        br = float(state.get("brightness", 0.9))
    except (TypeError, ValueError):
        br = 0.9
    br = max(0.0, min(1.0, br))
    if mode == "breath":
        br *= 0.15 + 0.85 * (0.5 - 0.5 * math.cos(2 * math.pi * t / 3.0))
    elif mode == "cycle":
        r, g, b = [int(255 * c) for c in colorsys.hsv_to_rgb((t * 0.08) % 1.0, 1.0, 1.0)]
    return int(r * br), int(g * br), int(b * br)


# ----------------------------------------------------------------------------
# Servicio
# ----------------------------------------------------------------------------

def ensure_service():
    subprocess.run(["systemctl", "--user", "start", SERVICE],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def service_active():
    p = subprocess.run(["systemctl", "--user", "is-active", "--quiet", SERVICE],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return p.returncode == 0


# ----------------------------------------------------------------------------
# Daemon
# ----------------------------------------------------------------------------

def run_daemon():
    stop = False

    def handler(signum, frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGTERM, handler)
    signal.signal(signal.SIGINT, handler)

    dev = Device()
    state = load_state()
    last_read = 0.0
    started = time.monotonic()
    next_frame = time.monotonic()
    event_fd = None
    event_retry = 0.0
    last_press = 0.0

    while not stop:
        now = time.monotonic()
        if now - last_read >= 0.3:
            state = load_state()
            last_read = now

        if event_fd is None and now >= event_retry:
            path = find_event_device()
            if path:
                try:
                    event_fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
                except OSError:
                    event_fd = None
            if event_fd is None:
                event_retry = now + 2.0

        keys = read_keys(event_fd)
        if KEY_F12 in keys and now - last_press >= 0.10:
            # Fn + F12: pasa al siguiente color fijo.
            last_press = now
            next_fixed_color(state)
            save_state(state)
            last_read = now
            print("kb-rgb: F12 -> color fijo %s" % state["color"], flush=True)
        elif KEY_BACKSLASH in keys and now - last_press >= 0.10:
            # Fn + ç cambia el efecto propio del teclado. Si había un color
            # fijo activo, soltamos el control para que se vea ese efecto.
            if state.get("enabled", False):
                last_press = now
                state["enabled"] = False
                save_state(state)
                last_read = now
                print("kb-rgb: ç -> efectos originales", flush=True)

        if not state.get("enabled", True):
            if dev.fd is not None:
                dev.close()
            time.sleep(0.2)
            next_frame = time.monotonic()
            started = next_frame
            continue

        try:
            if dev.fd is None:
                dev.open()
            r, g, b = color_at(state, time.monotonic() - started)
            dev.write(make_frame(r, g, b))
        except Exception as exc:
            print("kb-rgb: error de envio: %s" % exc, flush=True)
            dev.close()
            time.sleep(0.05)
            next_frame = time.monotonic()
            continue

        next_frame += 1.0 / FPS
        delay = next_frame - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        else:
            next_frame = time.monotonic()

    if event_fd is not None:
        try:
            os.close(event_fd)
        except OSError:
            pass
    dev.close()


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------

def main():
    p = argparse.ArgumentParser(description="Luz RGB del teclado BY Tech / MageGee (258a:010c)")
    sub = p.add_subparsers(dest="cmd")

    ps = sub.add_parser("set", help="fija un color (y enciende el servicio)")
    ps.add_argument("color", help="color: #rrggbb, rgb o nombre (rojo, verde, azul...)")
    ps.add_argument("--mode", choices=["solid", "breath", "cycle"], default=None,
                    help="solid=fijo, breath=respiración, cycle=ciclo de color")
    ps.add_argument("--brightness", type=float, default=None, help="brillo 0-100")

    sub.add_parser("next-color", help="pasa al siguiente color fijo (como Fn + F12)")
    sub.add_parser("on", help="reactiva el último color guardado")
    sub.add_parser("off", help="devuelve el control a los efectos del teclado")
    sub.add_parser("status", help="muestra el estado actual")
    sub.add_parser("daemon", help="bucle de envío (lo usa el servicio systemd)")

    args = p.parse_args()
    if args.cmd in (None, "help"):
        p.print_help()
        return 0

    if args.cmd == "daemon":
        run_daemon()
        return 0

    state = load_state()

    if args.cmd == "set":
        parse_color(args.color)  # valida
        state["color"] = args.color if args.color.startswith("#") else COLOR_NAMES.get(args.color.lower(), "#" + args.color.lstrip("#"))
        # normaliza a #rrggbb
        r, g, b = parse_color(args.color)
        state["color"] = "#%02x%02x%02x" % (r, g, b)
        if args.mode:
            state["mode"] = args.mode
        if args.brightness is not None:
            state["brightness"] = max(0.0, min(100.0, args.brightness)) / 100.0
        state["enabled"] = True
        save_state(state)
        ensure_service()
        print("Color aplicado: %s (%s)" % (state["color"], state["mode"]))

    elif args.cmd == "next-color":
        next_fixed_color(state)
        save_state(state)
        ensure_service()
        print("Color fijo: %s" % state["color"])

    elif args.cmd == "on":
        state["enabled"] = True
        save_state(state)
        ensure_service()
        print("Luz encendida: %s (%s)" % (state["color"], state["mode"]))

    elif args.cmd == "off":
        state["enabled"] = False
        save_state(state)
        print("Control devuelto a los efectos del teclado.")

    elif args.cmd == "status":
        dev = find_device()
        r, g, b = parse_color(state.get("color", "#00aaff"))
        print("Estado:   %s" % ("encendido" if state.get("enabled") else "apagado (efectos del teclado)"))
        print("Color:    %s (%d, %d, %d)" % (state.get("color"), r, g, b))
        print("Efecto:   %s" % state.get("mode"))
        print("Brillo:   %d%%" % round(float(state.get("brightness", 0.9)) * 100))
        print("Teclado:  %s" % (dev or "no encontrado"))
        print("Servicio: %s" % ("activo" if service_active() else "inactivo"))

    return 0


if __name__ == "__main__":
    sys.exit(main())
