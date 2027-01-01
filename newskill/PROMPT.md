Copia este texto y pásaselo al agente que va a montar el teclado Newskill.

---

Vas a replicar en mi teclado Newskill lo que ya funciona en mi teclado
MageGee (`258a:010c`) desde Linux: color fijo, lista de colores, teclas Fn
para soltar el color fijo y volver a los efectos originales, y un servicio que
mantiene el color mientras el teclado está conectado.

Todo el material está en el repo público
https://github.com/vicentolabs/custom-lights-keyboard

Empieza clonando el repo en tu equipo de trabajo:

```sh
git clone https://github.com/vicentolabs/custom-lights-keyboard.git
cd custom-lights-keyboard/newskill
```

Recursos que tienes ahí:

- `HANDOFF.md`: el encargo completo, con pasos y reglas. Léelo antes de tocar
  nada.
- `PROMPT.md`: este texto.
- `README.md`: resumen del traspaso y cómo empezar.
- `REA.md`: REA 7.2.0 ya está instalado en el equipo de vicentolabs en
  `~/.local/bin/rea`. Sirve para analizar el programa oficial del Newskill
  (binarios, JavaScript/Electron, firmware). No captura USB/HID.
- `tools/dump_device.py`: lista el teclado, sus `hidraw`, sus `/dev/input/eventN`
  y los descriptores HID. Solo Python 3 estándar.
- `tools/capture_activity.py`: captura a la vez `usbmon` y teclas (`evdev`) de
  un teclado USB. Necesita root solo para leer usbmon.
- `tools/analyze_capture.py`: resume una captura por tipos de URB, cabeceras,
  setups y teclas.
- `device/README.md`: plantilla para anotar lo que descubras del Newskill.
- Referencia del MageGee, en el repo:
  `keyboards/magegee-258a-010c/`.
  - `hardware.md`: identificación y protocolo del MageGee.
  - `kb_rgb.py`, `kb_rgb_gui.py`, `install.sh`, servicio, lanzador y reglas
    udev: la herramienta que funciona en el MageGee.
  - `captures/README.md` y `captures/fixed-color-01/`: captura real de usbmon
    con el color fijo `#00aaff` y evidencia del setup
    `21 09 03 06 00 01 02 08` y de la cabecera `06 08 00 00 01 00 7a 01`.
  - `frames/`: tramas `.bin` de 520 bytes de 7 colores y `frames.json` con
    sus hashes.
  - `descriptors/`: descriptores HID y datos USB del MageGee.

El Newskill no está conectado todavía. No hay modelo, VID:PID, descriptores,
capturas ni protocolo del Newskill. No inventes nada de eso.

Pasos:

1. Conecta el Newskill. Ejecuta `lsusb`, `python3 tools/dump_device.py` y
   guarda modelo de la etiqueta, VID:PID, `bcdDevice`, interfaces, `hidraw`,
   nodos de entrada y descriptores HID en `device/`.
2. Captura tráfico real antes de programar nada:
   `pkexec modprobe usbmon` y luego
   `pkexec python3 tools/capture_activity.py --vid XXXX --pid YYYY --seconds 30 --outdir device/captures/01-cambios-oficial`
   Haz una captura por acción: cambiar un color, cambiar un efecto, brillo,
   cada combinación Fn. Mientras capturas, usa el programa oficial y el propio
   teclado. Resume con `analyze_capture.py`.
3. No copies el protocolo del MageGee al Newskill. El report ID, el tamaño, la
   cabecera, el número de LEDs y el envío continuo pueden ser distintos. Mira
   cómo están documentados y capturados en el MageGee y haz lo mismo con el
   Newskill.
4. Solo lo probado en el Newskill cuenta como funcionando. Lo no probado va en
   una sección "missing".
5. Si hay programa oficial de luces del Newskill, puedes analizarlo con REA
   (`~/.local/bin/rea --version` da 7.2.0, mira `REA.md`). Si REA pide
   instalar Ghidra, Java u otro motor, pregunta antes. No pegues tokens en el
   chat. No subas el software oficial a ningún sitio sin permiso.
6. Monta la herramienta del Newskill tomando como base
   `keyboards/magegee-258a-010c/`. Servicio y estado propios, por ejemplo
   `newskill-rgb.service` y `~/.config/newskill-rgb/state.json`. No toques
   `kb-rgb.service` ni el estado del MageGee: los dos teclados pueden convivir.
   Busca el dispositivo por VID:PID y por su interfaz, no fijes
   `/dev/hidrawN` ni `/dev/input/eventN`. Reglas udev propias con su VID:PID.
7. Riesgos: no envíes comandos de configuración que escriban memoria no
   volátil del teclado sin evidencia y sin preguntarme. En el MageGee se evitó
   el comando `0x04` por ese motivo. Empieza por el informe de luz volátil.
   Apunta cada comando que envíes y qué pasó. Si un comando cambia el
   comportamiento del teclado, no lo repitas a ciegas.
8. Documentación con el estilo del repo: español, primera persona, frases
   cortas, sin guion largo (usa "-"), sin firmas de IA. Incluye lo probado, lo
   que está en "missing", las capturas reales y los pasos de instalación que
   ejecutaste.
9. Verifica lo que aplique: `python3 -m py_compile` de los scripts,
   `bash -n install.sh`, arranque de la ventana si existe, `status`, servicio
   activo y journal sin errores. Prueba en el Newskill: color fijo varios
   minutos, cambio de colores, la tecla equivalente a Fn + F12 y la
   equivalente a Fn + ç, brillo y modos. Di qué no pudiste verificar.
10. Termina con un resumen: cambios, capturas, protocolo encontrado, lo que
    funciona en el Newskill, lo que queda en "missing" y checks. No hagas push
    al repo de GitHub sin preguntarme.
