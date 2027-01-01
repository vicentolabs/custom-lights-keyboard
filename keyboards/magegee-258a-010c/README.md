# MageGee / BY Tech Gaming Keyboard (SinoWealth 258a:010c)

Este es mi teclado y lo que hice para manejar su luz desde Linux. La
identificación completa de hardware y el protocolo están en
[hardware.md](hardware.md).

## Lo que probé en mi teclado

- Color fijo con cualquier color desde la ventana o la consola.
- Efectos de la herramienta: Fijo, Respiración y Ciclo de color, con brillo.
- Fn + ç cambia el efecto original del teclado. Si hay un color fijo activo, lo
  suelta para que se vea ese efecto.
- Fn + F12 pasa al siguiente color fijo de 12 colores, sin efecto.
- El color fijo se mantiene con el servicio encendido.
- La ventana abre y guarda el estado.

## Lo que no probé o queda en missing

- Otros modelos MageGee o teclados con otro PID de SinoWealth.
- Otras distribuciones de teclas. La tecla `ç` y F12 pueden cambiar de sitio.
- Otras distros, sistemas sin systemd o escritorios sin GTK 3.
- Guardar el color en la memoria del teclado. Mi solución solo usa el
  servicio de usuario; si se para, vuelve el efecto original.
- Fotos reales del teclado: no las tengo metidas en el repo.

## Instalación

Lo ejecuté así en mi equipo:

```sh
pkexec cp 70-sinowealth-258a.rgb.rules 70-sinowealth-258a.input.rules /etc/udev/rules.d/
pkexec udevadm control --reload-rules
pkexec udevadm trigger --action=add --subsystem-match=hidraw --subsystem-match=input
sh install.sh
```

`install.sh` crea el servicio de usuario `kb-rgb.service`, el lanzador
`kb-rgb.desktop` y lo reinicia. El estado se guarda en
`~/.config/kb-rgb/state.json`.

Antes de ejecutar `install.sh`, asegúrate de que el teclado es un
`258a:010c`:

```sh
lsusb | grep 258a:010c
```

## Uso

```sh
# color fijo
python3 kb_rgb.py set '#ff0000'

# con efecto y brillo
python3 kb_rgb.py set '#00ffaa' --mode breath --brightness 80
python3 kb_rgb.py set '#ff00aa' --mode cycle

# volver a los efectos del teclado
python3 kb_rgb.py off

# siguiente color fijo (igual que Fn + F12)
python3 kb_rgb.py next-color

# estado
python3 kb_rgb.py status
```

Ventana gráfica: **Colores del teclado** en el menú, o:

```sh
python3 kb_rgb_gui.py
```

## Teclas Fn

El teclado no manda la tecla Fn al sistema. Linux solo ve la tecla normal, así
que hay que tener en cuenta esto:

- **Fn + ç**: el sistema recibe `KEY_BACKSLASH` (43), igual que ç sola. Con un
  color fijo activo, esa pulsación suelta el color fijo. Si no hay color fijo,
  no toco nada y el teclado hace su cambio de efecto.
- **Fn + F12**: el sistema recibe `KEY_F12` (88), igual que F12 sola. Por eso
  F12 sola también pasa al siguiente color fijo.

Un efecto secundario de esto: si escribes ç con un color fijo activo, se
quita el color fijo. En español no es una tecla que se use mucho, pero está
ahí.

## Protocolo y riesgos

- Escribo el feature report ID `6` de la interfaz 1 con 520 bytes.
- La cabecera es fija: `06 08 00 00 01 00 7A 01`.
- Detrás van 170 LEDs RGB, 510 bytes, y dos bytes de relleno. Los lleno todos
  con el mismo color para no depender del mapa físico de teclas.
- El servicio reenvía el color a unos 30 fps para que el firmware no vuelva a
  su animación.
- No envío el comando de configuración `0x04`. Según lo que leí en proyectos
  parecidos, escribe memoria no volátil y puede dejar el teclado sin escribir.
- Si falla un envío, el servicio reintenta rápido. Antes esperaba un segundo y
  el teclado mostraba su efecto durante ese rato. Ese fue el fallo que vi al
  dejar un color fijo: de vez en cuando cambiaba de color solo durante un
  momento.

## Descriptores

En `descriptors/` guardé:

- `hidraw2-if0-report-descriptor.hex`
- `hidraw3-if1-report-descriptor.hex`
- `lsusb-258a-010c.txt`
- `hidraw3-uevent.txt`
- `input-event7-uevent.txt`

## Capturas y tramas

- `captures/fixed-color-01/`: captura real de usbmon de 6 segundos con el
  color fijo `#00aaff` al 90 %. En `captures/README.md` está la evidencia del
  setup, de la cabecera y de los límites.
- `frames/`: tramas de ejemplo de 520 bytes de 7 colores y `frames.json` con
  sus hashes y primeros bytes.

## Dependencias

- Python 3. El CLI y el daemon usan solo la biblioteca estándar.
- `python3-gi` con GTK 3 para la ventana. En Cutefish ya venía.
