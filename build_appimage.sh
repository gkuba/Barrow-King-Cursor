#!/usr/bin/env bash
# Builds Barrow-King-Cursor-x86_64.AppImage: the picker with Python and its libraries in one file.
# Downloads go to Drafts/appimage and are reused on the next run.
set -euo pipefail

root=$(dirname "$(readlink -f "$0")")
work=$root/Drafts/appimage
app=$work/AppDir
mkdir -p "$work/dl"

fetch() {  # repository, name pattern, output file; checks the SHA-256 GitHub publishes
    [ -f "$3" ] && return 0
    local url sum
    read -r url sum < <(curl -fsSL "https://api.github.com/repos/$1/releases/latest" | python3 -I -c '
import json, re, sys
a = next(a for a in json.load(sys.stdin)["assets"] if re.fullmatch(sys.argv[1], a["name"]))
print(a["browser_download_url"], a["digest"].removeprefix("sha256:"))' "$2")
    curl -fsSL -o "$3.part" "$url"
    echo "$sum  $3.part" | sha256sum -c --quiet
    mv "$3.part" "$3"
}

echo "==> 1/6 Python"
fetch astral-sh/python-build-standalone 'cpython-3\.12\..*-x86_64-unknown-linux-gnu-install_only_stripped\.tar\.gz' "$work/dl/python.tar.gz"
echo "==> 2/6 appimagetool"
fetch AppImage/appimagetool 'appimagetool-x86_64\.AppImage' "$work/dl/appimagetool"
chmod +x "$work/dl/appimagetool"

echo "==> 3/6 libraries"
rm -rf "$app"
mkdir -p "$app/app"
tar -xzf "$work/dl/python.tar.gz" -C "$app"
"$app/python/bin/python3" -I -m pip install --quiet --only-binary=:all: --cache-dir "$work/dl/pip" numpy pillow PyQt6

# Qt needs this on X11 and many systems lack it. Debian 12's build runs on older glibc than a newer host's.
deb=$work/dl/libxcb-cursor0.deb
if [ ! -f "$deb" ]; then
    curl -fsSL -o "$deb.part" https://deb.debian.org/debian/pool/main/x/xcb-util-cursor/libxcb-cursor0_0.1.4-1_amd64.deb
    echo "a4b3c32dc008275ffcacccc1c77c030f01aad38e232e05d5ad116b76656c607c  $deb.part" | sha256sum -c --quiet
    mv "$deb.part" "$deb"
fi
rm -rf "$work/deb"
mkdir -p "$work/deb"
bsdtar -xOf "$deb" 'data.tar.*' | bsdtar -xf - -C "$work/deb"
cp -L "$work"/deb/usr/lib/x86_64-linux-gnu/libxcb-cursor.so.0 "$app"/python/lib/python3*/site-packages/PyQt6/Qt6/lib/

echo "==> 4/6 app files"
cp "$root/barrow_cursor.py" "$root/cursor_set.py" "$app/app/"
cat > "$app/AppRun" <<'RUN'
#!/bin/sh
here=$(dirname "$(readlink -f "$0")")
exec "$here/python/bin/python3" -E -s -B "$here/app/barrow_cursor.py" "$@"
RUN
chmod +x "$app/AppRun"
cat > "$app/barrow-king-cursor.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=Barrow King Cursor
Comment=Pick a rune and a colour for the Barrow King cursor theme
Exec=AppRun
Icon=barrow-king-cursor
Categories=Settings;
Terminal=false
DESKTOP
"$app/python/bin/python3" -E -s -B -c 'import sys; sys.path.insert(0, sys.argv[1]); import barrow_cursor as b
b.shrink(b.render("default", "Ansuz", "#9e75ff", 768)[0], 256).save(sys.argv[2])' "$app/app" "$app/barrow-king-cursor.png"
ln -s barrow-king-cursor.png "$app/.DirIcon"

echo "==> 5/6 packing"
cd "$work"  # appimagetool is itself an AppImage; extract-and-run avoids needing FUSE
ARCH=x86_64 "$work/dl/appimagetool" --appimage-extract-and-run --no-appstream "$app" "$root/Barrow-King-Cursor-x86_64.AppImage"
ls -l "$root/Barrow-King-Cursor-x86_64.AppImage"
