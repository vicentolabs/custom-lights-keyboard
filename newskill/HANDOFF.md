# Encargo para el agente del Newskill

Proyecto: replicar en mi teclado Newskill lo que ya funciona en mi teclado
MageGee (`258a:010c`): color fijo, lista de colores, teclas Fn para soltar el
color fijo y volver a los efectos originales, y el servicio que mantiene el
color.

Repo: https://github.com/vicentolabs/custom-lights-keyboard
Carpeta de trabajo: `newskill/` dentro del repo clonado.
Mantenedor: vicentolabs
Newskill: conectado más tarde. Modelo y VID:PID desconocidos.

Referencia del MageGee en el repo:
`../keyboards/magegee-258a-010c/` (herramienta, protocolo, captura real,
tramas y descriptores).

0. Antes de escribir, lee `README.md`, `PROMPT.md`, `REA.md`, y del MageGee
   `hardware.md`, `captures/README.md` y `README.md`. Revisa los scripts de
   `tools/`. Si algo que necesito no existe, dímelo y propón una alternativa.
   No te lo inventes.

1. Identifica primero el Newskill. Conéctalo y ejecuta `lsusb` y
   `python3 tools/dump_device.py`. Guarda en `device/` el modelo de la
   etiqueta, VID:PID, `bcdDevice`, interfaces, `hidraw`, nodos de entrada y
   los descriptores HID. Los nombres `/dev/hidrawN` y `/dev/input/eventN`
   cambian entre conexiones: búscalos por VID:PID, no los fijes a mano.

2. Captura tráfico real del Newskill antes de programar nada. No se puede
   adivinar el protocolo. Usa:

   ```sh
   pkexec modprobe usbmon
   pkexec python3 tools/capture_activity.py \
     --vid XXXX --pid YYYY --seconds 30 \
     --outdir device/captures/01-cambios-oficial
   ```

   Haz una captura por acción: cambiar un color, cambiar un efecto, subir
   brillo, pulsar cada combinación Fn. Mientras capturas, usa el programa
   oficial del Newskill y el propio teclado. Anota en `device/` qué acción
   corresponde a cada captura. Usa `analyze_capture.py` para ver el resumen.

3. Solo lo probado en el Newskill cuenta como funcionando. Lo no probado va en
   una sección "missing". No copies el protocolo del MageGee al Newskill:
   puede tener otro report ID, otro tamaño, otra cabecera, otro número de LEDs
   o no necesitar envío continuo. En el MageGee el protocolo está en
   `../keyboards/magegee-258a-010c/captures/README.md`; úsalo como ejemplo de
   cómo documentar y como referencia de la herramienta, no como verdad para el
   Newskill.

4. Si el Newskill trae un programa oficial para configurar luces, puedes
   analizarlo con REA, que ya está instalado en el equipo de vicentolabs
   (`~/.local/bin/rea`, versión 7.2.0; mira `REA.md`). REA sirve para
   binarios, JavaScript/Electron, firmware, grabaciones y tráfico de red. No
   captura USB/HID por sí solo: para eso están los scripts de `tools/`. Si
   REA pide instalar Ghidra, Java u otro motor, pregúntame antes. No uses
   tokens pegados en el chat.

5. Cuando tengas el protocolo, monta la herramienta del Newskill tomando como
   base `../keyboards/magegee-258a-010c/kb_rgb.py`, `kb_rgb_gui.py`,
   `install.sh`, las plantillas de servicio y lanzador y las reglas udev.
   Pautas:
   - Servicio de usuario y estado propios del Newskill, por ejemplo
     `newskill-rgb.service` y `~/.config/newskill-rgb/state.json`. No toques
     `kb-rgb.service` ni el estado del MageGee: pueden convivir dos teclados.
   - Reglas udev con el VID:PID del Newskill, con acceso a su `hidraw` y a sus
     eventos de teclado.
   - Descubrimiento del dispositivo por VID:PID y por la interfaz correcta.
   - Color fijo, lista de 12 colores si encaja, siguiente color con Fn + F12 o
     con la tecla que use el Newskill, y forma de soltar el color fijo para
     que se vean los efectos originales del teclado.
   - Respeta los efectos que ya trae el Newskill. Si tiene su propio cambio de
     efecto por teclado, la herramienta debe soltar el color fijo y no pelear
     con el firmware.
   - Brillo, modo fijo, respiración y ciclo si el teclado los permite; si no,
     dilo en "missing".

6. Riesgos. No envíes comandos de configuración que escriban memoria no
   volátil del teclado sin evidencia y sin preguntarme. En el MageGee se evitó
   el comando `0x04` por ese motivo. Empieza por el informe de luz volátil.
   Apunta qué comando has enviado y qué pasó. Si un comando cambia el
   comportamiento del teclado, no lo repitas a ciegas.

7. Documentación con el estilo del repo: español, primera persona, frases
   cortas y claras, como alguien que tiene el teclado delante. Usa "-" en vez
   del guion largo. No pongas firmas de IA. Incluye lo probado, lo que está en
   "missing", las capturas reales y los pasos de instalación que hayas
   ejecutado. Nada de resultados copiados de otro teclado.

8. Verifica lo que aplique: `python3 -m py_compile` de los scripts,
   `bash -n install.sh`, arranque de la ventana si existe, `status`, servicio
   activo y journal sin errores. Prueba en el Newskill: color fijo durante
   varios minutos, cambio de colores, Fn + F12 o equivalente, Fn + ç o
   equivalente para volver a los efectos originales, brillo y modos. Di qué no
   pudiste verificar.

9. Termina con un resumen: cambios, capturas, protocolo encontrado, lo que
   funciona en el Newskill, lo que queda en "missing" y checks. No hagas push
   al repo de GitHub sin preguntarme.
