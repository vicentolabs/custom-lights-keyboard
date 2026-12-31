# custom-lights-keyboard

Esto es lo que hice para controlar la luz de mi teclado MageGee (BY Tech,
`258a:010c`) desde Linux. El teclado ya trae sus efectos, pero de fábrica no
trae un color fijo que se pueda elegir. Con esto tengo las dos cosas: los
efectos originales con Fn + ç y un color fijo con Fn + F12.

Lo probé en mi Dell Latitude 3440 con Cutefish 1.0 (Debian trixie), kernel
6.12. También lo escribí para que otra persona con un teclado MageGee del
mismo modelo lo pueda usar.

## Qué hay aquí

- [`keyboards/magegee-258a-010c/`](keyboards/magegee-258a-010c/): mi teclado,
  con la herramienta, la ventana, el servicio y la documentación del hardware.
- Los descriptores HID que saqué de mi teclado están en
  `keyboards/magegee-258a-010c/descriptors/`.

## Lo que funciona en mi teclado

- Color fijo desde consola y desde la ventana.
- Efectos de la herramienta: Fijo, Respiración y Ciclo de color.
- Fn + ç cambia el efecto original del teclado. Si tenía un color fijo, lo
  suelta y deja ver el efecto.
- Fn + F12 pasa al siguiente color fijo de una lista de 12 colores.
- El color fijo aguanta encendido mientras el servicio está activo.
- Al pulsar "Volver a los efectos del teclado" o `kb_rgb.py off`, el teclado
  recupera sus efectos de fábrica.

## Lo que falta o no he probado

- No lo probé en otros modelos MageGee ni en otras revisiones del `258a:010c`.
- No lo probé con teclados de otra distribución de teclas.
- No lo probé en otras distros, ni sin systemd, ni con otra versión de Python
  o GTK.
- No guardé el color dentro de la memoria del teclado. Hace falta el servicio
  encendido; si se para, el teclado vuelve a su efecto original.
- No tengo fotos reales del teclado dentro del repo.

## Instalación

Estos son los pasos que ejecuté en mi equipo:

```sh
cd keyboards/magegee-258a-010c

# acceso al hidraw y a las teclas del teclado
pkexec cp 70-sinowealth-258a.rgb.rules 70-sinowealth-258a.input.rules /etc/udev/rules.d/
pkexec udevadm control --reload-rules
pkexec udevadm trigger --action=add --subsystem-match=hidraw --subsystem-match=input

# servicio de usuario y lanzador del menú
sh install.sh
```

Luego se abre **Colores del teclado** en el menú, o se usa por consola.

## Aviso

Esto escribe el informe de luz del teclado. No envío el comando de
configuración `0x04`, que según lo que leí escribe memoria no volátil y puede
dejar el teclado sin escribir. Si tu teclado es otro, mira primero su
identificador USB y su descriptor HID antes de probar.
