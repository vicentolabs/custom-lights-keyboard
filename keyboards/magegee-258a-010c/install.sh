#!/bin/sh
# Instala la regla udev (necesita root una vez), el servicio de usuario y el lanzador.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)

mkdir -p "$HOME/.config/systemd/user" "$HOME/.local/share/applications"
sed "s|@HERE@|$HERE|g" "$HERE/kb-rgb.service.in" > "$HOME/.config/systemd/user/kb-rgb.service"
sed "s|@HERE@|$HERE|g" "$HERE/kb-rgb.desktop.in" > "$HOME/.local/share/applications/kb-rgb.desktop"

if [ ! -f /etc/udev/rules.d/70-sinowealth-258a.rgb.rules ] || [ ! -f /etc/udev/rules.d/70-sinowealth-258a.input.rules ]; then
    echo "Faltan reglas udev. Ejecuta:"
    echo "  pkexec cp '$HERE/70-sinowealth-258a.rgb.rules' '$HERE/70-sinowealth-258a.input.rules' /etc/udev/rules.d/"
    echo "  pkexec udevadm control --reload-rules"
    echo "  pkexec udevadm trigger --action=add --subsystem-match=hidraw --subsystem-match=input"
fi

systemctl --user daemon-reload
systemctl --user enable kb-rgb.service
systemctl --user restart kb-rgb.service
update-desktop-database "$HOME/.local/share/applications" >/dev/null 2>&1 || true
echo "Instalado. Lanza 'Colores del teclado' desde el menú o: python3 '$HERE/kb_rgb_gui.py'"
