# Herramientas de captura

Todas usan solo Python 3 estándar. Sirven para cualquier teclado HID USB, no
solo para el MageGee. Se ejecutan desde `newskill/`.

## 1. Ver qué teclado está conectado

```sh
python3 tools/dump_device.py
python3 tools/dump_device.py --vid XXXX --pid YYYY
```

Muestra VID:PID, fabricante, producto, `hidraw`, nodos `/dev/input/eventN` y
el descriptor HID de cada interfaz.

## 2. Capturar una sesión

Primero carga usbmon (una vez por arranque):

```sh
pkexec modprobe usbmon
```

Después conecta el teclado Newskill, identifica su VID:PID y lanza:

```sh
pkexec python3 tools/capture_activity.py \
  --vid XXXX --pid YYYY --seconds 30 \
  --outdir device/captures/newskill-01
```

Mientras corre la captura, cambia efectos y colores con el teclado y con su
programa oficial. También pulsa las teclas Fn que quieras documentar.

La captura guarda:

- `usbmon.jsonl`: cada URB del teclado (datos en hex, línea cruda incluida).
- `evdev.jsonl`: cada tecla, con `key_name` y código Linux.
- `capture.json`: bus, dispositivo, nodos abiertos y contadores.

## 3. Resumir la captura

```sh
python3 tools/analyze_capture.py device/captures/newskill-01
```

Agrupa los URBs por tipo, longitud, endpoint y primeras bytes. Así se ve
rápido qué informe lleva el RGB y qué tecla manda cada combinación Fn.

## 4. Si usbmon no está disponible

Puedes empezar por los descriptores y por el software oficial del teclado.
Sin usbmon se pierden los paquetes reales; no inventes el protocolo a partir de
otro modelo.
