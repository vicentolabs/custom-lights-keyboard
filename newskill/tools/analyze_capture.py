#!/usr/bin/env python3
"""Resume una captura hecha con capture_activity.py.

Uso:
  python3 tools/analyze_capture.py captures/sesion-01
  python3 tools/analyze_capture.py captures/sesion-01 --json
"""
import argparse
import collections
import json
import sys
from pathlib import Path


def load_jsonl(path):
    rows = []
    p = Path(path)
    if not p.exists():
        return rows
    for line in p.read_text(errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            pass
    return rows


def summarize(outdir):
    usb = load_jsonl(outdir / "usbmon.jsonl")
    ev = load_jsonl(outdir / "evdev.jsonl")

    by_kind = collections.Counter()
    by_prefix = collections.Counter()
    big_frames = set()
    headers = collections.Counter()
    setups = collections.Counter()
    for row in usb:
        data = row.get("data_hex", "")
        key = (row.get("event"), row.get("transfer_type"), row.get("endpoint"),
               row.get("length"), len(data) // 2)
        by_kind[key] += 1
        if row.get("setup_hex"):
            setups[(row["setup_hex"], row.get("length"))] += 1
        if data:
            prefix = data[:16]
            by_prefix[(key, prefix)] += 1
            b = bytes.fromhex(data)
            if len(b) >= 8:
                headers[b[:8].hex()] += 1
            if len(b) >= 100:
                big_frames.add((len(b), b[:8].hex()))

    keys = collections.Counter()
    for row in ev:
        if row.get("type") == 1:
            keys[(row.get("key_name"), row.get("code"), row.get("value"))] += 1

    return {
        "usbmon_rows": len(usb),
        "evdev_rows": len(ev),
        "usb_by_kind": [{"event": k[0], "type": k[1], "endpoint": k[2],
                         "length_field": k[3], "data_bytes": k[4], "count": v}
                        for k, v in by_kind.most_common(30)],
        "usb_headers": [{"header_hex": k, "count": v} for k, v in headers.most_common(20)],
        "usb_setups": [{"setup_hex": k[0], "length_field": k[1], "count": v}
                       for k, v in setups.most_common(20)],
        "usb_large_frames": [{"length": x[0], "header_hex": x[1]} for x in sorted(big_frames)],
        "usb_payload_prefixes": [{"kind": list(k[0]), "prefix_hex": k[1], "count": v}
                                 for k, v in by_prefix.most_common(20)],
        "keys": [{"key": k[0], "code": k[1], "value": k[2], "count": v}
                 for k, v in keys.most_common(30)],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    outdir = Path(args.outdir)
    if not (outdir / "capture.json").exists():
        print("No encuentro %s/capture.json" % outdir, file=sys.stderr)
        return 1
    res = summarize(outdir)
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0
    print("USB líneas: %d   evdev eventos: %d" % (res["usbmon_rows"], res["evdev_rows"]))
    print("\nTipos de URB / longitud:")
    for r in res["usb_by_kind"][:15]:
        print("  %s %s ep=%s len=%s data=%s x%d" % (
            r["event"], r["type"], r["endpoint"], r["length_field"], r["data_bytes"], r["count"]))
    print("\nCabeceras de datos (primeros 8 bytes):")
    for r in res["usb_headers"][:10]:
        print("  %s x%d" % (r["header_hex"], r["count"]))
    if res["usb_setups"]:
        print("\nPaquetes de setup (control):")
        for r in res["usb_setups"][:10]:
            print("  %s len=%s x%d" % (r["setup_hex"], r["length_field"], r["count"]))
    print("\nTramas grandes:")
    for r in res["usb_large_frames"]:
        print("  %d bytes, cabecera %s" % (r["length"], r["header_hex"]))
    if res["keys"]:
        print("\nTeclas:")
        for r in res["keys"]:
            print("  %s (code %s) valor %s x%d" % (r["key"], r["code"], r["value"], r["count"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
