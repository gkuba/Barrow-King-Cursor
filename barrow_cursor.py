#!/usr/bin/env python3
"""Barrow King desktop cursor: pick a rune and its colour, then apply it.

    python3 barrow_cursor.py                              open the picker (rune, colour)
    python3 barrow_cursor.py --build DIR RUNE '#rrggbb'   write the theme into DIR without applying it

Needs numpy, Pillow and PyQt6.
"""
import functools, os, shutil, struct, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from cursor_set import ALIASES, CURSORS

# Geometry, in drawing units. The arrow is 132 units tall with its tip at (0, 0); shapes are in cursor_set.py.
MARGIN, SIDE = 5, 156
RUNE_WIDTH = 3.9
FRAMES, DELAY = 18, 45  # busy animation: frames per turn, milliseconds each
THEME = 'Barrow-King'
# Part of each square cursor image the drawing canvas fills. Makes the arrow about 2/3 of the size
# setting, like other themes.
FILL = .76
CANVAS = SIDE / FILL  # the whole image, in drawing units
SIZES = [24, 30, 32, 36, 40, 48, 60, 64, 72, 96, 128, 192, 256]

# Elder Futhark as strokes in a box 10 wide and 20 tall.
RUNES = {
    'Fehu':     ('ᚠ', 'wealth',   [[(0, 0), (0, 20)], [(0, 8), (9, 1)], [(0, 14), (9, 7)]]),
    'Uruz':     ('ᚢ', 'strength', [[(0, 20), (0, 0), (9, 7), (9, 20)]]),
    'Thurisaz': ('ᚦ', 'giant',    [[(0, 0), (0, 20)], [(0, 4), (9, 10), (0, 16)]]),
    'Ansuz':    ('ᚨ', 'god',      [[(0, 0), (0, 20)], [(0, 0), (9, 6)], [(0, 7), (9, 13)]]),
    'Raidho':   ('ᚱ', 'journey',  [[(0, 20), (0, 0), (9, 5), (0, 10), (9, 20)]]),
    'Kenaz':    ('ᚲ', 'torch',    [[(8, 3), (1, 10), (8, 17)]]),
    'Gebo':     ('ᚷ', 'gift',     [[(0, 2), (10, 18)], [(10, 2), (0, 18)]]),
    'Wunjo':    ('ᚹ', 'joy',      [[(0, 20), (0, 0), (9, 5), (0, 10)]]),
    'Hagalaz':  ('ᚺ', 'hail',     [[(0, 0), (0, 20)], [(10, 0), (10, 20)], [(0, 7), (10, 13)]]),
    'Nauthiz':  ('ᚾ', 'need',     [[(5, 0), (5, 20)], [(1, 7), (9, 13)]]),
    'Isa':      ('ᛁ', 'ice',      [[(5, 0), (5, 20)]]),
    'Jera':     ('ᛃ', 'harvest',  [[(6, 1), (1, 6), (6, 11)], [(4, 9), (9, 14), (4, 19)]]),
    'Eihwaz':   ('ᛇ', 'yew',      [[(9, 5), (5, 0), (5, 20), (1, 15)]]),
    'Perthro':  ('ᛈ', 'fate',     [[(9, 1), (5, 6), (0, 0), (0, 20), (5, 14), (9, 19)]]),
    'Algiz':    ('ᛉ', 'ward',     [[(5, 0), (5, 20)], [(0, 2), (5, 9), (10, 2)]]),
    'Sowilo':   ('ᛋ', 'sun',      [[(8, 0), (2, 7), (8, 13), (2, 20)]]),
    'Tiwaz':    ('ᛏ', 'victory',  [[(5, 0), (5, 20)], [(0, 6), (5, 0), (10, 6)]]),
    'Berkano':  ('ᛒ', 'birch',    [[(0, 0), (0, 20), (9, 15), (0, 10), (9, 5), (0, 0)]]),
    'Ehwaz':    ('ᛖ', 'horse',    [[(0, 20), (0, 0), (5, 7), (10, 0), (10, 20)]]),
    'Mannaz':   ('ᛗ', 'man',      [[(0, 20), (0, 0), (10, 10)], [(10, 20), (10, 0), (0, 10)]]),
    'Laguz':    ('ᛚ', 'water',    [[(3, 20), (3, 0), (9, 6)]]),
    'Ingwaz':   ('ᛜ', 'seed',     [[(5, 3), (10, 10), (5, 17), (0, 10), (5, 3)]]),
    'Dagaz':    ('ᛞ', 'day',      [[(0, 3), (0, 17), (10, 3), (10, 17), (0, 3)]]),
    'Othala':   ('ᛟ', 'home',     [[(0, 20), (10, 8), (5, 2), (0, 8), (10, 20)]]),
}
COLOURS = {
    'Amethyst': '#9e75ff', 'Frost': '#5cc8ff', 'Teal': '#2ee6c4', 'Venom': '#7dff4a',
    'Gold': '#ffc53d', 'Ember': '#ff7a1f', 'Blood': '#ff2f3f', 'Rose': '#ff6ec7', 'Moonlight': '#e8f1ff',
}


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def segment_distance(x, y, a, b):
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    t = np.clip(((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
    return np.hypot(x - ax - t * dx, y - ay - t * dy)


def noise(px, cells, seed, stretch=1):
    """Smooth noise about -1..1 that looks the same at every render resolution."""
    rng = np.random.default_rng(seed)
    grid = rng.standard_normal((cells, max(2, cells // stretch))).astype(np.float32)
    return np.asarray(Image.fromarray(grid).resize((px, px), Image.BICUBIC))


def blur(a, radius):
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32) / 255


def polygon_distance(x, y, points):
    """Signed distance to a polygon, positive inside."""
    dist = np.full_like(x, np.inf)
    inside = np.zeros(x.shape, bool)
    for a, b in zip(points, points[1:] + points[:1]):
        dist = np.minimum(dist, segment_distance(x, y, a, b))
        if a[1] != b[1]:
            crosses = (a[1] > y) != (b[1] > y)
            inside ^= crosses & (x < a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]))
    return np.where(inside, dist, -dist)


def part_distance(x, y, part):
    kind, *args = part
    if kind == 'poly':
        return polygon_distance(x, y, args[0])
    if kind == 'cap':
        return args[2] - segment_distance(x, y, args[0], args[1])
    radius = np.hypot(x - args[0][0], y - args[0][1])
    return args[1] - radius if kind == 'circ' else args[2] - np.abs(radius - args[1])


def lines_distance(x, y, points):
    dist = np.full_like(x, 1e3)
    for a, b in zip(points, points[1:]):
        dist = np.minimum(dist, segment_distance(x, y, a, b))
    return dist


@functools.lru_cache(maxsize=4)
def body(name, px, small=False):
    """Everything that does not depend on the rune: shape, metal texture, outline, shadow."""
    shape = CURSORS[name]
    u = SIDE / px  # units per pixel
    line = (np.arange(px, dtype=np.float32) + .5) * u - MARGIN
    x, y = np.meshgrid(line, line)
    d = np.full_like(x, -np.inf)
    for part in shape['parts']:
        d = np.maximum(d, part_distance(x, y, part))
    edge = shape['rim'] * (1.4 if small else 1)
    detail = .2 if small else 1   # fine grain turns to speckle when shrunk far
    k = shape['rim'] / 5.2

    mask = np.clip(d / u + .5, 0, 1)
    rim = np.clip((edge - d) / u + .5, 0, 1) * mask        # silver edge
    face = mask - rim

    pits = np.clip(noise(px, 150, 5) - 1.3, 0, None)
    hammer = noise(px, 14, 1) * .55 + noise(px, 34, 2) * .22
    grain = noise(px, 90, 3) * .10 + noise(px, 260, 4) * .05
    brushed = noise(px, 420, 6, stretch=14)

    height = (smooth(d / (4.0 * k)) * 3.4 * k                        # outer bevel
              - smooth((d - 4.2 * k) / (1.8 * k)) * 1.5 * k          # step down into the iron
              + smooth((d - 6.6 * k) / (1.4 * k)) * .5 * k           # raised inner line
              - smooth((d - 8.4 * k) / (1.4 * k)) * .5 * k
              + face * (hammer + grain - pits * .35) * detail
              + rim * brushed * .05 * detail)
    for points in shape['grooves']:
        height = height - smooth((2.8 - lines_distance(x, y, points)) / 1.8) * 1.6 * face

    mottle = (noise(px, 9, 7) * .12 + noise(px, 40, 8) * .06) * detail
    iron = np.stack([.150 + mottle * .09, .165 + mottle * .08, .205 + mottle * .09], 2)
    silver = np.array([.80, .84, .91], np.float32) * (1 + (brushed * .04 + noise(px, 60, 9) * .05) * detail)[..., None]
    albedo = iron + (silver - iron) * rim[..., None]

    outline = np.clip((d + 2.4) / u + .5, 0, 1)
    shift = (int(2.5 / u), int(3.5 / u))
    shadow = blur(np.roll(outline, shift[::-1], (0, 1)), 2.4 / u) * .55
    return dict(x=x, y=y, u=u, mask=mask, rim=rim, face=face, height=height,
                albedo=albedo, outline=outline, shadow=shadow)


def render(name, rune, colour, px, small=False, frames=1):
    """RGBA pictures of one cursor in a square of px pixels (SIDE drawing units), one per animation frame."""
    shape, b = CURSORS[name], body(name, px, small)
    weight = 1.5 if small else 1.0   # bolder glowing lines on small cursors
    x, y, u, face, rim = (b[k] for k in ('x', 'y', 'u', 'face', 'rim'))

    strokes = []  # (points, half width)
    for (cx, cy), scale in shape['runes']:
        if small:
            scale *= 1.18   # a bigger rune keeps its arms apart when shrunk
        ox, oy = cx - 5 * scale, cy - 10 * scale
        half = RUNE_WIDTH * min(weight, 1.15) / 2 * (scale / 1.75) ** .5
        strokes += [([(ox + p * scale, oy + q * scale) for p, q in path], half) for path in RUNES[rune][2]]
    strokes += [(points, width * weight / 2) for width, points in shape['marks']]

    cut, core, groove = np.zeros_like(x), np.zeros_like(x), np.zeros_like(x)
    for points, half in strokes:
        dist = lines_distance(x, y, points)
        cut = np.maximum(cut, np.clip((half - dist) / u + .5, 0, 1))
        core = np.maximum(core, smooth(1 - dist / half) ** 2)   # hot centre of each stroke
        groove = np.maximum(groove, smooth((half + 1.1 - dist) / 1.9))
    cut = cut * face
    if shape['spin']:
        (cx, cy), radius, width = shape['spin']
        half = width * weight / 2
        ring = np.abs(np.hypot(x - cx, y - cy) - radius)
        groove = np.maximum(groove, smooth((half + 1.1 - ring) / 1.9))
        angle = np.arctan2(y - cy, x - cx) / (2 * np.pi)
        spin_cut = np.clip((half - ring) / u + .5, 0, 1) * face
        spin_core = smooth(1 - ring / half) ** 2
    height = b['height'] - groove * 1.7 * face

    gy, gx = np.gradient(height, u)
    n = np.dstack([-gx, -gy, np.full_like(height, .85)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    light = np.array([-.55, -.62, .56], np.float32)
    light /= np.linalg.norm(light)
    half_vec = light + np.array([0, 0, 1], np.float32)
    half_vec /= np.linalg.norm(half_vec)
    diffuse = np.clip(n @ light, 0, 1)
    spec = np.clip(n @ half_vec, 0, 1)
    shine = spec ** 18 * face * .22 + (spec ** 36 * .75 + spec ** 6 * .12) * rim

    metal = b['albedo'] * (.42 + .95 * diffuse)[..., None] + shine[..., None] * np.array([.93, .96, 1.0])
    # soft reflection of the sky on the silver
    metal += (rim * np.clip(-n[..., 1], 0, 1) * .10)[..., None] * np.array([.6, .75, 1.0])

    glow = np.array([int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
    mask, outline = b['mask'], b['outline']
    dark = np.array([.03, .035, .05], np.float32)
    alpha = np.maximum(np.maximum(mask, outline), b['shadow'])

    pictures = []
    for frame in range(frames):
        now, hot = cut, core
        if shape['spin']:
            tail = np.clip(1 - ((frame / frames - angle) % 1) / .75, 0, 1) ** 1.4   # comet tail
            now = np.maximum(cut, spin_cut * tail)
            hot = np.maximum(core, spin_core * tail)
        halo = blur(now, 2.6 / u) * mask
        wide = blur(now, 6.5 / u) * face
        out = metal + (halo * .55 + wide * .45)[..., None] * glow * (.45 if small else 1)
        lit = glow * (.82 + .18 * hot[..., None]) + (1 - glow) * (hot * .62)[..., None]
        out = out * (1 - now[..., None]) + lit * now[..., None]
        rgb = np.clip(out, 0, 1) * mask[..., None] + dark * (1 - mask[..., None])
        pictures.append(Image.fromarray((np.dstack([rgb, alpha]) * 255 + .5).astype(np.uint8), 'RGBA'))
    return pictures


def shrink(im, px, sharpen=False):
    im = im.convert('RGBa').resize((px, px), Image.LANCZOS)
    if sharpen:
        im = im.filter(ImageFilter.UnsharpMask(radius=.6, percent=60))
    return im.convert('RGBA')


def chunk(size, im, hot_x, hot_y, delay=0):
    """One Xcursor image. im holds premultiplied pixels in BGRA order."""
    return size, struct.pack('<9I', 36, 0xfffd0002, size, 1, *im.size, hot_x, hot_y, delay) + im.tobytes()


def write_xcursor(path, chunks):
    pos = 16 + 12 * len(chunks)
    toc = b''
    for size, data in chunks:
        toc += struct.pack('<3I', 0xfffd0002, size, pos)
        pos += len(data)
    path.write_bytes(struct.pack('<4s3I', b'Xcur', 16, 0x10000, len(chunks)) + toc
                     + b''.join(data for _, data in chunks))


def cursor_chunks(name, rune, colour):
    """Every size (and animation frame) of one cursor. Small sizes are drawn simpler and bolder."""
    frames = FRAMES if CURSORS[name]['spin'] else 1
    normal = render(name, rune, colour, 768, frames=frames)
    bold = render(name, rune, colour, 768, small=True, frames=frames)
    for size in SIZES:
        px = round(size * FILL)
        hot_x, hot_y = (min(max(round((v + MARGIN) * size / CANVAS), 0), size - 1) for v in CURSORS[name]['hot'])
        for picture in bold if size <= 64 else normal:
            square = Image.new('RGBA', (size, size))  # image as large as its size, like other themes
            square.paste(shrink(picture, px, sharpen=size <= 64), (0, 0))
            r, g, b, a = square.convert('RGBa').split()
            yield chunk(size, Image.merge('RGBA', (b, g, r, a)), hot_x, hot_y, DELAY if frames > 1 else 0)


def build_theme(folder, rune, colour):
    cursors = folder / 'cursors'
    cursors.mkdir(parents=True, exist_ok=True)
    # an earlier version added SVG copies, which Plasma shrinks with jagged edges
    shutil.rmtree(folder / 'cursors_scalable', ignore_errors=True)
    for name in CURSORS:
        (cursors / name).unlink(missing_ok=True)
        write_xcursor(cursors / name, list(cursor_chunks(name, rune, colour)))
    for target, names in ALIASES.items():
        for name in names.split():
            (cursors / name).unlink(missing_ok=True)
            (cursors / name).symlink_to(target)
    (folder / 'index.theme').write_text(
        f'[Icon Theme]\nName={folder.name}\n'
        f'Comment=Barrow King cursors, {rune} rune, {colour}\nInherits=breeze_cursors\n')


# Desktops that take the theme name through gsettings.
GSETTINGS = {'GNOME': 'org.gnome.desktop.interface', 'UNITY': 'org.gnome.desktop.interface',
             'BUDGIE': 'org.gnome.desktop.interface', 'X-CINNAMON': 'org.cinnamon.desktop.interface',
             'MATE': 'org.mate.peripherals-mouse'}


def run(*command):
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(done.stderr.strip() or done.stdout.strip() or f'{command[0]} failed')
    return done.stdout.strip()


def apply_kde():
    version = '6' if shutil.which('kreadconfig6') else '5'
    read = lambda key: run(f'kreadconfig{version}', '--file', 'kcminputrc', '--group', 'Mouse', '--key', key)
    size = read('cursorSize') or '24'
    if read('cursorTheme') == THEME:  # KDE only reloads a theme when it changes
        run('plasma-apply-cursortheme', '--size', size, 'breeze_cursors')
    run('plasma-apply-cursortheme', '--size', size, THEME)


def apply_theme(rune, colour):
    """Install the theme next to the other cursor themes and switch to it, keeping the system's size.

    Returns False if this desktop has no known way to switch, so the user picks it in their settings.
    """
    build_theme(Path.home() / '.icons' / THEME, rune, colour)
    desktops = os.environ.get('XDG_CURRENT_DESKTOP', '').upper().split(':')
    if 'KDE' in desktops and shutil.which('plasma-apply-cursortheme'):
        apply_kde()
        return True
    if 'XFCE' in desktops and shutil.which('xfconf-query'):
        switch = lambda name: run('xfconf-query', '-c', 'xsettings', '-p', '/Gtk/CursorThemeName', '-s', name)
    else:
        schema = next((GSETTINGS[d] for d in desktops if d in GSETTINGS), None)
        if not schema or not shutil.which('gsettings'):
            return False
        switch = lambda name: run('gsettings', 'set', schema, 'cursor-theme', name)
    switch('Adwaita')  # these also only reload on a change
    switch(THEME)
    return True


def picker():
    from PyQt6.QtCore import QPointF, QSize, Qt
    from PyQt6.QtGui import QColor, QIcon, QImage, QPainter, QPen, QPixmap, QPolygonF
    from PyQt6.QtWidgets import (QApplication, QButtonGroup, QColorDialog, QGridLayout, QHBoxLayout,
                                 QLabel, QPushButton, QVBoxLayout, QWidget)

    def pixmap(im):
        return QPixmap.fromImage(QImage(im.tobytes(), im.width, im.height, QImage.Format.Format_RGBA8888).copy())

    def rune_icon(strokes, colour):
        """The rune drawn from its strokes, so no runic font is needed."""
        image = QPixmap(56, 56)
        image.fill(Qt.GlobalColor.transparent)
        paint = QPainter(image)
        paint.setRenderHint(QPainter.RenderHint.Antialiasing)
        paint.setPen(QPen(colour, 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        for path in strokes:
            paint.drawPolyline(QPolygonF([QPointF(16 + x * 2.4, 4 + y * 2.4) for x, y in path]))
        paint.end()
        return QIcon(image)

    class Picker(QWidget):
        def __init__(self):
            super().__init__()
            self.setWindowTitle('Barrow King cursor')
            self.rune, self.colour = 'Ansuz', COLOURS['Amethyst']
            left, right = QVBoxLayout(), QVBoxLayout()

            self.preview = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
            self.preview.setFixedSize(420, 420)
            self.preview.setStyleSheet('background:#2a2c31; border-radius:10px')
            left.addWidget(self.preview)
            self.sizes = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
            left.addWidget(self.sizes)

            right.addWidget(QLabel('<b>Rune</b>'))
            grid = QGridLayout()
            runes = QButtonGroup(self)
            for i, (name, (_, meaning, strokes)) in enumerate(RUNES.items()):
                button = QPushButton(checkable=True, checked=name == self.rune)
                button.setFixedSize(48, 48)
                button.setIcon(rune_icon(strokes, self.palette().buttonText().color()))
                button.setIconSize(QSize(28, 28))
                button.setToolTip(f'{name}: {meaning}')
                button.clicked.connect(lambda _, n=name: self.pick(rune=n))
                runes.addButton(button)
                grid.addWidget(button, i // 8, i % 8)
            right.addLayout(grid)
            self.caption = QLabel()
            right.addWidget(self.caption)

            right.addWidget(QLabel('<b>Rune colour</b>'))
            swatches = QHBoxLayout()
            for name, value in COLOURS.items():
                button = QPushButton()
                button.setFixedSize(36, 36)
                button.setToolTip(name)
                button.setStyleSheet(f'background:{value}; border:2px solid #555; border-radius:18px')
                button.clicked.connect(lambda _, v=value: self.pick(colour=v))
                swatches.addWidget(button)
            right.addLayout(swatches)
            custom = QPushButton('Custom colour…')
            custom.clicked.connect(self.custom)
            right.addWidget(custom)
            right.addStretch()

            self.status = QLabel()
            self.status.setWordWrap(True)
            right.addWidget(self.status)
            apply = QPushButton('Apply to desktop')
            apply.setMinimumHeight(40)
            apply.clicked.connect(self.apply)
            right.addWidget(apply)

            row = QHBoxLayout(self)
            row.addLayout(left)
            row.addLayout(right)
            self.pick()

        def pick(self, rune=None, colour=None):
            self.rune, self.colour = rune or self.rune, colour or self.colour
            big = render('default', self.rune, self.colour, 840)[0]
            shown = pixmap(shrink(big, 420))
            self.preview.setPixmap(shown)
            strip = QPixmap(420, 90)
            strip.fill(QColor('#e9e9ec'))
            paint = QPainter(strip)
            for i, name in enumerate(('default', 'pointer', 'text', 'wait', 'openhand', 'size_fdiag',
                                      'not-allowed', 'zoom-in')):
                small = render(name, self.rune, self.colour, 384, small=True)[0]
                paint.drawPixmap(8 + i * 52, 22, pixmap(shrink(small, 46)))
            paint.end()
            self.sizes.setPixmap(strip)
            self.caption.setText(f'{self.rune}: {RUNES[self.rune][1]}    {self.colour}')

        def custom(self):
            chosen = QColorDialog.getColor(QColor(self.colour), self, 'Rune colour')
            if chosen.isValid():
                self.pick(colour=chosen.name())

        def apply(self):
            self.status.setText('Building all the cursors, about half a minute…')
            QApplication.processEvents()
            try:
                if apply_theme(self.rune, self.colour):
                    self.status.setText(f'Installed and applied as {THEME}. Apps already open may need a restart.')
                else:
                    self.status.setText(f'Installed as {THEME}. Choose it in your cursor or appearance settings.')
            except (OSError, RuntimeError) as error:
                self.status.setText(f'Could not apply: {error}')

    app = QApplication(sys.argv)
    window = Picker()
    window.show()
    if os.environ.get('BARROW_SHOT'):  # save a picture of the window and quit
        window.grab().save(os.environ['BARROW_SHOT'])
        return
    sys.exit(app.exec())


if __name__ == '__main__':
    if sys.argv[1:2] == ['--build']:
        folder, rune, colour = sys.argv[2:5]
        build_theme(Path(folder), rune, colour)
    else:
        picker()
