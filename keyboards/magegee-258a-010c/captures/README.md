# Capturas y tramas del MageGee (BY Tech 258a:010c)

Esto es lo que saqué del teclado MageGee que tengo conectado. Sirve de modelo
para el Newskill, pero cada teclado puede usar otro protocolo.

## Identificación

- VID:PID: `258a:010c`
- Fabricante USB: `BY Tech`
- Producto USB: `Gaming Keyboard`
- `bcdDevice`: `2.00`
- Chip: SinoWealth (`258a`)
- Modelo comercial: el descriptor USB no lo publica. El teclado se vende como
  MageGee / BY Tech y este es el que llamo `magegee-258a-010c`.

En la captura de abajo el teclado estaba en bus 3, dispositivo 5, con
`/dev/hidraw6` (interfaz 0, teclado) y `/dev/hidraw7` (interfaz 1, RGB y
vendor). Los números de `hidraw` y `event` cambian al reconectar. La
identificación del hardware está en [../hardware.md](../hardware.md) y los
descriptores en [../descriptors/](../descriptors/).

## Captura real

Carpeta: `captures/fixed-color-01/`.

- 6 segundos de `usbmon` en bus 3, dispositivo 5, mientras el servicio
  `kb-rgb.service` mantenía el color `#00aaff` con brillo 90 %.
- 363 líneas del dispositivo: 182 `S Co` de control, 181 `C Co` de
  finalización con estado 0 y longitud 520.
- En 6,033 s salieron 182 paquetes: unos 30 por segundo.
- Paquete de setup de cada envío:
  `21 09 03 06 00 01 02 08`
  - `21`: clase, interfaz, host a dispositivo.
  - `09`: `SET_REPORT`.
  - `0306`: feature report ID 6 (`wValue`).
  - `0001`: interfaz 1 (`wIndex`).
  - `0208`: 520 bytes (`wLength`).
- Los datos empiezan por:
  `06 08 00 00 01 00 7a 01 00 99 e5 ...`
  - Cabecera: `06 08 00 00 01 00 7a 01`.
  - Después van LEDs RGB; `00 99 e5` es azul `#00aaff` al 90 %
    (`0, 170*0.9=153, 255*0.9=229.5 -> 229`).
- El texto de usbmon solo enseña los primeros 32 bytes de cada línea. Eso
  basta para ver la cabecera y varios LEDs. El paquete completo son 520 bytes
  según `wLength`, y la herramienta llena 170 LEDs (`510` bytes) más 2 de
  relleno. La captura no enseña los 2 últimos bytes; las tramas de ejemplo de
  `frames/` sí.

Se puede resumir con:

```sh
python3 newskill/tools/analyze_capture.py keyboards/magegee-258a-010c/captures/fixed-color-01
```

## Formato usado por `kb_rgb.py`

- Informe HID de característica (feature report) ID 6 en la interfaz 1.
- 520 bytes con el report ID incluido:
  - Cabecera fija: `06 08 00 00 01 00 7a 01`.
  - 170 LEDs RGB, 3 bytes por LED, 510 bytes.
  - 2 bytes de relleno.
- Se rellenan los 170 LEDs con el mismo color para no depender del mapa físico
  de teclas.
- Se reenvía a unos 30 fps desde el servicio de usuario. Si se deja de enviar,
  el firmware vuelve a su animación.
- Solo se envía el informe de luz. No se envía el comando de configuración
  `0x04`, porque escribe memoria no volátil y puede dejar el teclado sin
  escribir.

Tramas de ejemplo: `frames/frames.json` y `frames/*.bin`. Cada `.bin` son los
520 bytes exactos. El archivo `frames.json` tiene color, SHA-256 y primeros
bytes.

## Teclas Fn (probado antes en este teclado)

- Fn + ç (la tecla debajo de Retroceso) llega como `KEY_BACKSLASH` (43), igual
  que ç sola. Con un color fijo activo, la herramienta suelta el color fijo y
  deja ver el efecto original. Si no hay color fijo, no hace nada y el teclado
  cambia de efecto.
- Fn + F12 llega como `KEY_F12` (88), igual que F12 sola. Pasa al siguiente
  color fijo de una lista de 12 colores.

En la captura `fixed-color-01` no se pulsó ninguna tecla: hay 0 eventos de
teclado. La correspondencia de teclas viene de las pruebas anteriores y del
código `kb_rgb.py`; no está grabada en esta captura.

## Efectos originales

Los efectos originales del MageGee los hace el propio firmware. Cuando la
herramienta deja de enviar o suelta el color fijo, el teclado se queda con su
efecto. En la captura solo se ve el tráfico del color fijo que manda el
servicio, no los efectos internos del teclado. Para el Newskill habrá que ver
cómo funciona su firmware y su programa oficial.

## Límites de esta evidencia

- No sé qué significan todos los bytes de la cabecera; solo sé que esta copia
  funciona en mi teclado.
- No verifiqué en esta captura los dos bytes de relleno del final.
- No capturé los efectos originales del MageGee por USB, solo el color fijo.
- No sé si otros modelos `258a:010c` usan lo mismo.
- Para el Newskill no des nada por hecho hasta capturarlo a él.
