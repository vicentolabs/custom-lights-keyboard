# Hardware: MageGee / BY Tech Gaming Keyboard (SinoWealth 258a:010c)

## Identificación

- **VID:PID**: `258a:010c`
- **Fabricante USB**: `BY Tech` (`iManufacturer=1`)
- **Producto USB**: `Gaming Keyboard` (`iProduct=2`)
- **Versión del dispositivo**: `bcdDevice=2.00` (`ID_REVISION=0200`)
- **Número de serie USB**: no tiene (`iSerial=0`)
- **Controlador del chip**: SinoWealth (`258a` en `usb.ids`)
- **Modelo comercial**: el descriptor USB no publica un modelo MageGee
  concreto. Este teclado se vende como MageGee / BY Tech y comparte el
  protocolo `258a:010c` con otros modelos (por ejemplo Portronics Hydra 10).
  Se identifica por hardware como **258a:010c**.

Nota: para ver la marca/modelo impreso, mira la etiqueta de debajo del
teclado; por USB solo aparece "BY Tech / Gaming Keyboard".

## Conexión USB

- Bus 003 Device 003, USB 2.0 Full Speed (12 Mbps), `MaxPower 500mA`.
- Dos interfaces HID:

| Interfaz | Clase | Endpoint IN | Descriptor HID | Nodos Linux |
| --- | --- | --- | --- | --- |
| 0 | HID teclado de arranque (subclase 1, protocolo 1) | `0x81`, 8 bytes | 67 bytes | `/dev/hidraw2`, `/dev/input/event7` |
| 1 | HID específico del fabricante (subclase 0, protocolo 0) | `0x82`, 16 bytes | 240 bytes | `/dev/hidraw3`, `/dev/input/event9,10,11,12` |

- Entradas de udev:
  - `/dev/input/event7`: teclado principal (`usb-.../input0`), `KEY_*` normales.
  - `/dev/input/event9`: System Control.
  - `/dev/input/event10`: Consumer Control.
  - `/dev/input/event11`: teclado secundario de la interfaz 1.
  - `/dev/input/event12`: ratón del teclado.
- Disposición física: teclado con F12 y tecla `ç` debajo de Retroceso
  (distribución española).

## Descriptores HID (interfaz 1, `/dev/hidraw3`)

Informes definidos:

| Report ID | Tipo | Tamaño | Uso |
| --- | --- | --- | --- |
| 1 | Entrada | 1 byte (3 bits) | System Control |
| 2 | Entrada | 2 bytes | Consumer Control |
| 3 | Entrada | 3 bytes | Específico del fabricante |
| 4 | Entrada | 15 bytes (120 bits) | Mapa de teclas (NKRO) |
| 5 | Feature | 5 bytes | Específico del fabricante |
| 6 | Entrada | 7 bytes | Estado (no usar para luz) |
| 6 | Feature | **519 bytes** | **Control RGB** (520 bytes con report ID) |
| 7 | Entrada | 6 bytes | Ratón |

Los archivos completos están en `descriptors/`.

## Protocolo RGB

- Se escribe el **feature report ID `0x06`** de la interfaz 1 (`/dev/hidraw3`)
  con 520 bytes (report ID incluido):
  - Cabecera fija: `06 08 00 00 01 00 7A 01`
  - 170 LEDs RGB (3 bytes por LED, 510 bytes), relleno a 520.
  - Se llenan los 170 LEDs del mismo color para no depender del mapa físico.
- Se reenvía a ~30 fps desde `kb-rgb.service` para que el firmware no vuelva a
  su animación propia.
- Solo se envía el informe de luz. Nunca se envía el comando de configuración
  `0x04` (escribe memoria no volátil y puede dejar el teclado sin escribir).
- Volumen de la luz: 40-90 % (se controla con el brillo de la herramienta).

## Teclas especiales observadas

| Combinación | Código que recibe Linux | Notas |
| --- | --- | --- |
| Fn + ç (debajo de Retroceso) | `KEY_BACKSLASH` (43) | Mismo código que ç sola. La Fn no llega al sistema. |
| Fn + F12 | `KEY_F12` (88) | Mismo código que F12 sola. La Fn no llega al sistema. |

Comportamiento programado:

- **Fn + ç**: el teclado cambia su efecto original. Si hay un color fijo
  activo, la herramienta lo suelta para que se vea el efecto.
- **Fn + F12**: fija la luz en un color de la lista de 12 colores (pasa al
  siguiente en cada pulsación).

## Archivos de sistema

- `/etc/udev/rules.d/70-sinowealth-258a.rgb.rules` (acceso a `hidraw`).
- `/etc/udev/rules.d/70-sinowealth-258a.input.rules` (acceso a los eventos de
  teclado para detectar Fn + ç y Fn + F12).
- `~/.config/systemd/user/kb-rgb.service`.
- `~/.config/kb-rgb/state.json`.
- `~/.local/share/applications/kb-rgb.desktop`.
