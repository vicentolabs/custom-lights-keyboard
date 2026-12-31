#!/usr/bin/env python3
"""Ventana GTK para elegir el color y el efecto del teclado (258a:010c)."""

import os
import sys

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gtk  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import kb_rgb  # noqa: E402

PRESETS = [
    ("Rojo", "#ff0000"),
    ("Naranja", "#ff8000"),
    ("Amarillo", "#ffff00"),
    ("Verde", "#00ff00"),
    ("Turquesa", "#00ffaa"),
    ("Cian", "#00ffff"),
    ("Azul", "#0000ff"),
    ("Azul claro", "#00aaff"),
    ("Violeta", "#aa00ff"),
    ("Rosa", "#ff00aa"),
    ("Blanco", "#ffffff"),
    ("Cálido", "#ffb46b"),
]

MODES = [
    ("Fijo", "solid"),
    ("Respiración", "breath"),
    ("Ciclo de color", "cycle"),
]


class KbRgbWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Colores del teclado")
        self.set_border_width(16)
        self.set_default_size(420, 460)
        self.set_icon_name("input-keyboard")

        self.state = kb_rgb.load_state()
        self._updating = True

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add(box)

        title = Gtk.Label()
        title.set_markup("<big><b>Colores del teclado</b></big>")
        title.set_xalign(0)
        box.pack_start(title, False, False, 0)

        sub = Gtk.Label(label="Fn + ç: efecto original · Fn + F12: color fijo")
        sub.set_xalign(0)
        sub.get_style_context().add_class("dim-label")
        box.pack_start(sub, False, False, 0)

        grid = Gtk.Grid(column_spacing=8, row_spacing=8)
        box.pack_start(grid, False, False, 0)
        for i, (name, color) in enumerate(PRESETS):
            btn = Gtk.Button()
            btn.set_tooltip_text(name)
            btn.set_size_request(48, 36)
            css = Gtk.CssProvider()
            css.load_from_data(("button { background-image: none; background-color: %s; }" % color).encode())
            btn.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            btn.connect("clicked", self.on_preset, color)
            grid.attach(btn, i % 6, i // 6, 1, 1)

        custom_row = Gtk.Box(spacing=8)
        box.pack_start(custom_row, False, False, 0)
        lbl = Gtk.Label(label="Color personalizado:")
        custom_row.pack_start(lbl, False, False, 0)
        self.color_btn = Gtk.ColorButton()
        rgba = Gdk.RGBA()
        rgba.parse(self.state.get("color", "#00aaff"))
        self.color_btn.set_rgba(rgba)
        self.color_btn.connect("color-set", self.on_custom_color)
        custom_row.pack_start(self.color_btn, False, False, 0)

        mode_row = Gtk.Box(spacing=8)
        box.pack_start(mode_row, False, False, 0)
        mode_row.pack_start(Gtk.Label(label="Efecto:"), False, False, 0)
        self.mode_combo = Gtk.ComboBoxText()
        for label, value in MODES:
            self.mode_combo.append(value, label)
        current_mode = self.state.get("mode", "solid")
        self.mode_combo.set_active_id(current_mode if current_mode in ("solid", "breath", "cycle") else "solid")
        self.mode_combo.connect("changed", self.on_mode)
        mode_row.pack_start(self.mode_combo, False, False, 0)

        bright_row = Gtk.Box(spacing=8)
        box.pack_start(bright_row, False, False, 0)
        bright_row.pack_start(Gtk.Label(label="Brillo:"), False, False, 0)
        self.brightness = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 5, 100, 5)
        self.brightness.set_value(round(float(self.state.get("brightness", 0.9)) * 100))
        self.brightness.set_hexpand(True)
        self.brightness.connect("value-changed", self.on_brightness)
        bright_row.pack_start(self.brightness, True, True, 0)

        self.status = Gtk.Label()
        self.status.set_xalign(0)
        self.status.set_line_wrap(True)
        box.pack_start(self.status, False, False, 0)

        off_btn = Gtk.Button(label="Volver a los efectos del teclado")
        off_btn.connect("clicked", self.on_off)
        box.pack_end(off_btn, False, False, 0)

        self.connect("destroy", Gtk.main_quit)
        self.connect("focus-in-event", self.on_focus)
        self._updating = False
        self.refresh_status()

    def apply(self):
        kb_rgb.save_state(self.state)
        kb_rgb.ensure_service()
        self.refresh_status()

    def on_focus(self, *_args):
        self.state = kb_rgb.load_state()
        self._updating = True
        rgba = Gdk.RGBA()
        rgba.parse(self.state.get("color", "#00aaff"))
        self.color_btn.set_rgba(rgba)
        self.brightness.set_value(round(float(self.state.get("brightness", 0.9)) * 100))
        mode = self.state.get("mode", "solid")
        self.mode_combo.set_active_id(mode if mode in ("solid", "breath", "cycle") else "solid")
        self._updating = False
        self.refresh_status()
        return False

    def refresh_status(self):
        if self.state.get("enabled", True):
            mode = self.state.get("mode", "solid")
            mode_name = dict((v, k) for k, v in MODES).get(mode, mode)
            self.status.set_text("Activo: %s · %s · brillo %d%%" % (
                self.state.get("color"), mode_name, round(float(self.state.get("brightness", 0.9)) * 100)))
        else:
            self.status.set_text("Inactivo: mandan los efectos propios del teclado.")

    def on_preset(self, _btn, color):
        self.state["color"] = color
        self.state["enabled"] = True
        rgba = Gdk.RGBA()
        rgba.parse(color)
        self._updating = True
        self.color_btn.set_rgba(rgba)
        self._updating = False
        self.apply()

    def on_custom_color(self, btn):
        if self._updating:
            return
        c = btn.get_rgba()
        hexcolor = "#%02x%02x%02x" % (
            round(c.red * 255), round(c.green * 255), round(c.blue * 255))
        self.state["color"] = hexcolor
        self.state["enabled"] = True
        self.apply()

    def on_mode(self, combo):
        if self._updating:
            return
        mode = combo.get_active_id()
        if mode:
            self.state["mode"] = mode
            self.state["enabled"] = True
            self.apply()

    def on_brightness(self, scale):
        if self._updating:
            return
        self.state["brightness"] = scale.get_value() / 100.0
        self.state["enabled"] = True
        self.apply()

    def on_off(self, _btn):
        self.state["enabled"] = False
        self.apply()


def main():
    win = KbRgbWindow()
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
