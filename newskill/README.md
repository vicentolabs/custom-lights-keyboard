# newskill

Esto es lo que preparé para llevar lo que ya funciona en mi teclado MageGee
(`258a:010c`) a mi teclado Newskill. El Newskill no está conectado ahora, así
que todavía no hay datos de su hardware ni de su protocolo. Todo lo que hay
aquí del Newskill son herramientas y pasos para capturarlo cuando lo conecte
otro agente.

## Qué hay aquí

- `PROMPT.md`: el texto listo para copiar y pasarle al agente del Newskill.
- `HANDOFF.md`: el encargo completo para ese agente, con reglas y pasos.
- `REA.md`: cómo quedó instalado REA (`morluto/rea`) y para qué sirve aquí.
- `tools/`: scripts para ver el teclado, capturar usbmon + teclas y resumir
  la captura. Usan solo Python 3 estándar.
- `device/README.md`: carpeta vacía para que el otro agente guarde el modelo,
  descriptores, capturas y notas del Newskill.

La referencia del MageGee está en el mismo repo, en
[`../keyboards/magegee-258a-010c/`](../keyboards/magegee-258a-010c/):

- `hardware.md`: identificación y protocolo.
- `captures/README.md` y `captures/fixed-color-01/`: captura usbmon real de
  6 segundos con color fijo y evidencia del protocolo.
- `frames/`: tramas de ejemplo de 520 bytes de 7 colores y `frames.json` con
  sus hashes.
- `kb_rgb.py`, `kb_rgb_gui.py`, `install.sh`, servicio, lanzador y reglas
  udev: la herramienta que funciona en el MageGee.
- `descriptors/`: descriptores HID y datos USB del MageGee.

## Lo que probé en el MageGee

- La herramienta manda el color con `SET_REPORT` (feature report ID 6) en la
  interfaz 1 del `258a:010c`, 520 bytes por paquete.
- La captura real con usbmon confirma el setup
  `21 09 03 06 00 01 02 08` (SET_REPORT, feature, ID 6, interfaz 1, 520 bytes)
  y la cabecera `06 08 00 00 01 00 7a 01` seguida de RGB.
- En 6,033 s salieron 182 paquetes, unos 30 por segundo.
- Fn + ç cambia el efecto original del teclado y suelta el color fijo.
- Fn + F12 pasa al siguiente color fijo de la lista de 12.
- El color fijo se mantiene con el servicio encendido. Ese es el comportamiento
  que quiero copiar en el Newskill.

## Lo que falta del Newskill

- Modelo comercial, VID:PID, revisión, interfaces HID y descriptores.
- Captura de tráfico real mientras cambio colores y efectos con su programa
  oficial.
- Códigos de teclado de las combinaciones Fn que use.
- Comprobar si aguanta un color fijo con envío continuo o si solo necesita un
  comando.
- Todo lo demás que el otro agente vaya descubriendo. Hasta probarlo en el
  Newskill, va en "missing".

## Cómo empezar

1. Clona el repo y entra en esta carpeta.
2. Conecta el Newskill.
3. Mira su identificador y sus nodos:

   ```sh
   lsusb
   python3 tools/dump_device.py
   ```

4. Anota el modelo de la etiqueta y su VID:PID en `device/`.
5. Carga usbmon y captura mientras usas el teclado y su programa oficial:

   ```sh
   pkexec modprobe usbmon
   pkexec python3 tools/capture_activity.py \
     --vid XXXX --pid YYYY --seconds 30 \
     --outdir device/captures/01-cambios-oficial
   ```

6. Resume la captura:

   ```sh
   python3 tools/analyze_capture.py device/captures/01-cambios-oficial
   ```

7. Sigue `HANDOFF.md` o pásale `PROMPT.md` al agente.

## Aviso

No copies el protocolo del MageGee al Newskill. Cada teclado puede usar otro
informe HID, otro tamaño y otra cabecera. En el MageGee evité el comando de
configuración `0x04` porque escribe memoria no volátil y puede dejar el teclado
sin escribir. No envíes comandos de configuración al Newskill sin evidencia y
sin preguntar.
