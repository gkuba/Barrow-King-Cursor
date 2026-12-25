# Barrow King cursors

A full Linux cursor theme in dark iron and silver, with a glowing rune.

![The picker window: a large arrow preview, rune buttons, colour swatches and a strip of other cursors](screenshot.png)

Download `Barrow-King-Cursor-x86_64.AppImage` from the
[latest release](https://github.com/gkuba/Barrow-King-Cursor/releases/latest) and double-click it. If your file manager asks, allow it to run as a program.
It needs a 64-bit Intel or AMD distro with glibc 2.34 or newer (Ubuntu 22.04, Debian 12, Fedora 35).

Pick a rune and a rune colour, then press **Apply to desktop**. The theme is installed as
`Barrow-King` in `~/.icons`, so you can switch to and from it in your cursor settings. KDE, GNOME, Cinnamon, MATE and XFCE switch
automatically; elsewhere, choose it yourself.
The size comes from your system settings. To change the rune or colour, open it again.

- `barrow_cursor.py`: drawing, theme building and the picker window.
- `cursor_set.py`: the shape of every cursor.

## Building

`./build_appimage.sh` builds the AppImage. To run from source instead: `python3 barrow_cursor.py`
(needs numpy, Pillow and PyQt6).

## License

GPL-3.0. See [LICENSE](LICENSE). The arrow comes from the menu cursor of Valhalla Wallop: The Barrow King.
