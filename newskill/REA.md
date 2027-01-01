# REA en este equipo

Instalé REA (`morluto/rea`) en este equipo para el análisis de software:

- Node.js `v24.22.1` en `~/.local/opt/node/bin/`.
- REA `7.2.0` en `~/.local/bin/rea`.
- Enlaces `~/.local/bin/node`, `npm` y `npx`.

REA pide Node 22.x (>=22.23.4), 24.x (>=24.22.1) o 26.12.1+. El Node del
sistema (Debian) es la versión 20, por eso instalé Node 24 en `~/.local`.

## Para qué sirve aquí

REA analiza archivos y grabaciones: binarios nativos, aplicaciones
JavaScript/Electron, firmware, redes y algunos formatos de captura. No captura
tráfico USB/HID ni habla con el teclado. Para el teclado se usan `usbmon` y
`tools/capture_activity.py`.

Si el Newskill tiene un programa oficial para configurar luces, se puede usar
REA para ver cómo escribe los informes HID (buscar llamadas a `hidraw`,
`HIDIOCSFEATURE`, `WriteFile`, etc.) y luego comprobarlo con una captura USB
real. Ese es el uso previsto.

## Estado

`rea --version` devuelve `7.2.0`. `rea doctor` dice que Node está bien, pero no
hay motores de análisis nativo configurados (Ghidra, IDA, JADX, Kuna) ni
registro MCP para los clientes. No ejecuté `rea setup` porque modifica la
configuración de los agentes. Se puede ejecutar si hace falta:

```sh
rea setup
```

Para instalar Ghidra o Java, pregúntame antes.

## Ejemplos

```sh
~/.local/bin/rea --version
~/.local/bin/rea doctor --json
~/.local/bin/rea --help
~/.local/bin/rea analyze-javascript-application /ruta/a/la/app --json
```

No subas el software oficial del Newskill a ningún sitio sin permiso.
