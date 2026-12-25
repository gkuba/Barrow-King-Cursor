"""Shapes of every cursor in the theme.

Coordinates are drawing units on a canvas running from -5 to 151. A cursor is:
  parts    pieces of metal, joined together: ('poly', points), ('cap', a, b, radius),
           ('circ', centre, radius) or ('ring', centre, radius, half_width)
  hot      the click point
  rim      width of the silver edge
  runes    (centre, scale) where the chosen rune is engraved
  marks    (width, points) glowing lines in the rune colour
  grooves  point lists cut into the metal without glow
  spin     (centre, radius, width) of the turning light on the busy cursors
"""
import math

HEAD = [(0, 0), (26, 132), (49, 82), (99, 57)]
C = (68, 68)


def turn(points, degrees, at=C):
    """Rotate points drawn around (0, 0) and move them to `at`."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(at[0] + x * c - y * s, at[1] + x * s + y * c) for x, y in points]


def cursor(parts, hot=C, rim=4.0, runes=(), marks=(), grooves=(), spin=None):
    return dict(parts=parts, hot=hot, rim=rim, runes=list(runes), marks=list(marks),
                grooves=list(grooves), spin=spin)


def poly(points, degrees=0, at=C):
    return ('poly', turn(points, degrees, at))


def rect(x0, y0, x1, y1):
    return ('poly', [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def dot(p, width):
    return (width, [p, p])


def circle_line(centre, radius, width):
    return (width, [(centre[0] + radius * math.cos(i / 24 * math.tau),
                     centre[1] + radius * math.sin(i / 24 * math.tau)) for i in range(25)])


ARROW = cursor([('poly', HEAD)], hot=(0, 0), rim=5.2, runes=[((38.5, 55.5), 1.75)])


def arrow_badge(badge_parts, marks=(), spin=None):
    """The default arrow with something at its lower right."""
    return cursor([('poly', HEAD)] + badge_parts, hot=(0, 0), rim=5.2,
                  runes=[((38.5, 55.5), 1.75)], marks=marks, spin=spin)


BADGE = (83, 113)


def badge(*marks):
    return arrow_badge([('circ', BADGE, 26)], marks)


def shift(points, at=BADGE):
    return [(at[0] + x * .82, at[1] + y * .82) for x, y in points]


def prohibit(at):
    return [circle_line(at, 13, 5), (5, shift([(-11, -11), (11, 11)], at))]


# gauntleted hands
PALM = ('poly', [(38, 70), (113, 76), (107, 110), (95, 122), (59, 122), (40, 100)])
CUFF = ('poly', [(55, 119), (99, 119), (103, 139), (51, 139)])
CUFF_LINE = [(59, 122), (95, 122)]


def hand(fingers, thumb, grooves, rune_at, hot):
    parts = [('cap', a, b, r) for a, b, r in fingers + [thumb]] + [PALM, CUFF]
    return cursor(parts, hot=hot, rim=3.6, runes=[(rune_at, 1.25)], grooves=grooves + [CUFF_LINE])


POINTER = hand([((48, 15), (49, 82), 11), ((70, 66), (70, 84), 11), ((90, 71), (89, 87), 10.5),
                ((107, 79), (105, 92), 9.5)], ((21, 73), (50, 100), 11),
               [[(59.5, 66), (59.5, 84)], [(80, 72), (80, 87)], [(98.5, 79), (97.5, 92)]], (76, 97), (48, 4))
OPEN = hand([((46, 34), (52, 86), 10.5), ((69, 16), (69, 84), 11), ((92, 26), (90, 88), 10.5),
             ((113, 46), (105, 93), 9.5)], ((18, 70), (50, 102), 11),
            [[(58, 42), (60, 80)], [(80.5, 36), (80, 80)], [(101, 54), (99, 86)]], (76, 98), (70, 68))
CLOSED = hand([((49, 60), (50, 82), 11), ((70, 53), (70, 80), 11), ((91, 57), (90, 82), 10.5),
               ((109, 66), (105, 90), 9.5)], ((30, 80), (52, 102), 11),
              [[(59.5, 58), (60, 82)], [(81, 58), (80, 82)], [(100, 66), (98, 86)]], (76, 97), (70, 76))


def scaled(shape, k, extra_parts, marks):
    """Shrink a cursor towards the top left and add a badge."""
    f = lambda p: (p[0] * k, p[1] * k)
    parts = [('poly', [f(p) for p in s[1]]) if s[0] == 'poly' else ('cap', f(s[1]), f(s[2]), s[3] * k)
             for s in shape['parts']]
    return cursor(parts + extra_parts, hot=f(shape['hot']), rim=3.4,
                  runes=[(f(at), s * k) for at, s in shape['runes']], marks=marks,
                  grooves=[[f(p) for p in g] for g in shape['grooves']])


# arrows that show directions
DOUBLE = [(-66, 0), (-31, -30), (-31, -11), (31, -11), (31, -30), (66, 0), (31, 30), (31, 11), (-31, 11), (-31, 30)]
SINGLE = [(0, -64), (35, -22), (13, -22), (13, 60), (-13, 60), (-13, -22), (-35, -22)]
EDGE = [(0, -44), (34, -4), (13, -4), (13, 58), (-13, 58), (-13, -4), (-34, -4)]
EDGE_BAR = [(-33, -65), (33, -65), (33, -49), (-33, -49)]


def double(degrees):
    return cursor([poly(DOUBLE, degrees)], rim=3.6, marks=[(5, turn([(-34, 0), (34, 0)], degrees))])


def single(degrees):
    return cursor([poly(SINGLE, degrees)], hot=turn([(0, -64)], degrees)[0], rim=3.8,
                  marks=[(5, turn([(0, -28), (0, 46)], degrees))])


def edge(degrees):
    return cursor([poly(EDGE, degrees), poly(EDGE_BAR, degrees)], hot=turn([(0, -62)], degrees)[0], rim=3.6,
                  marks=[(5, turn([(0, -16), (0, 44)], degrees)), (5, turn([(-23, -57), (23, -57)], degrees))])


IBEAM = [(-25, -59), (25, -59), (25, -44), (9, -44), (9, 44), (25, 44), (25, 59), (-25, 59), (-25, 44),
         (-9, 44), (-9, -44), (-25, -44)]


def ibeam(degrees):
    return cursor([poly(IBEAM, degrees)], rim=3.4, marks=[(5, turn([(0, -38), (0, 38)], degrees))])


ARM = [(-9, -9), (-9, -37), (-23, -37), (0, -66), (23, -37), (9, -37), (9, -9)]
MOVE = cursor([('poly', [p for quarter in range(4) for p in turn(ARM, 90 * quarter)])], rim=3.4,
              marks=[dot(C, 11)] + [(4, turn([(0, -18), (0, -40)], 90 * q)) for q in range(4)])


def plus(half_length, half_width, degrees=0, rim=3.4, **extra):
    w, n = half_width, half_length
    points = [(-w, -n), (w, -n), (w, -w), (n, -w), (n, w), (w, w), (w, n), (-w, n), (-w, w), (-n, w),
              (-n, -w), (-w, -w)]
    return cursor([poly(points, degrees)], rim=rim, **extra)


def magnifier(sign):
    lens = (56, 56)
    marks = [(8, [(38, 56), (74, 56)])] + ([(8, [(56, 38), (56, 74)])] if sign == '+' else [])
    groove = circle_line(lens, 35, 0)[1]
    return cursor([('circ', lens, 49), ('cap', (90, 90), (130, 130), 12)], hot=lens, rim=4.4,
                  marks=marks, grooves=[groove])


def tool(degrees, tip, length, half, bulb=0):
    """A pencil or dropper lying along the angle `degrees`, starting at its tip."""
    body = [(0, 0), (30, -half), (length, -half), (length, half), (30, half)]
    parts = [('poly', turn(body, degrees, tip))]
    if bulb:
        parts.append(('circ', turn([(length, 0)], degrees, tip)[0], bulb))
    return cursor(parts, hot=tip, rim=3.4, marks=[(5, turn([(34, 0), (length - 18, 0)], degrees, tip))],
                  grooves=[turn([(30, -half), (30, half)], degrees, tip),
                           turn([(length - 10, -half), (length - 10, half)], degrees, tip)])


WAIT = cursor([('ring', C, 49, 15), ('circ', C, 28)], rim=3.6, runes=[(C, 1.3)], spin=(C, 49, 9))

SKULL = cursor([('circ', (68, 56), 50), rect(42, 80, 94, 126)], rim=4.4,
               marks=[dot((48, 62), 24), dot((88, 62), 24), (6, [(68, 80), (68, 90)])],
               grooves=[[(x, 104), (x, 124)] for x in (55, 68, 81)])

_right = [(99 - x, y) for x, y in HEAD]

CURSORS = {
    'default': ARROW,
    'wayland-cursor': ARROW,
    'pointer': POINTER,
    'openhand': OPEN,
    'dnd-move': CLOSED,
    'dnd-no-drop': scaled(CLOSED, .95, [('circ', (108, 115), 25)], prohibit((108, 115))),
    'text': ibeam(0),
    'vertical-text': ibeam(90),
    'wait': WAIT,
    'progress': arrow_badge([('ring', BADGE, 18, 9)], spin=(BADGE, 18, 7)),
    'help': badge((6, shift([(-11, -8), (-8, -15), (0, -18), (9, -14), (11, -6), (0, 4), (0, 8)])),
                  dot(shift([(0, 18)])[0], 8)),
    'copy': badge((8, shift([(-15, 0), (15, 0)])), (8, shift([(0, -15), (0, 15)]))),
    'alias': badge((6, shift([(-13, 15), (-11, -1), (0, -8), (12, -8)])), (6, shift([(3, -17), (13, -8), (3, 1)]))),
    'context-menu': badge(*[(6, shift([(-14, y), (14, y)])) for y in (-11, 0, 11)]),
    'no-drop': badge(*prohibit(BADGE)),
    'not-allowed': cursor([('ring', C, 49, 15), ('cap', (35, 35), (101, 101), 12)], rim=3.8,
                          marks=[(8, [(40, 40), (96, 96)])]),
    'crosshair': plus(66, 9, marks=[dot(C, 9), (3, [(68, 14), (68, 44)]), (3, [(68, 92), (68, 122)]),
                                    (3, [(14, 68), (44, 68)]), (3, [(92, 68), (122, 68)])]),
    'cell': plus(58, 20, rim=4.4, marks=[(6, [(68, 26), (68, 110)]), (6, [(26, 68), (110, 68)])]),
    'x-cursor': plus(70, 14, 45, marks=[dot(C, 12)]),
    'pirate': SKULL,
    'fleur': MOVE,
    'all-scroll': cursor([('circ', C, 17)] + [poly([(0, -66), (25, -36), (-25, -36)], 90 * q) for q in range(4)],
                         rim=3.6, marks=[dot(C, 13)]),
    'size_hor': double(0),
    'size_ver': double(90),
    'size_fdiag': double(45),
    'size_bdiag': double(-45),
    'up-arrow': single(0),
    'right-arrow': single(90),
    'down-arrow': single(180),
    'left-arrow': single(270),
    'top_side': edge(0),
    'top_right_corner': edge(45),
    'right_side': edge(90),
    'bottom_right_corner': edge(135),
    'bottom_side': edge(180),
    'bottom_left_corner': edge(225),
    'left_side': edge(270),
    'top_left_corner': edge(315),
    'col-resize': None,
    'row-resize': None,
    'center_ptr': cursor([('poly', turn([(0, -64), (46, 56), (0, 30), (-46, 56)], 0))], hot=(68, 4), rim=4.8,
                         runes=[((68, 66), 1.2)]),
    'right_ptr': cursor([('poly', _right)], hot=(99, 0), rim=5.2, runes=[((60.5, 55.5), 1.75)]),
    'pencil': tool(-45, (8, 128), 154, 17),
    'draft': tool(45, (4, 4), 154, 17),
    'color-picker': tool(-45, (8, 128), 140, 11, bulb=26),
    'zoom-in': magnifier('+'),
    'zoom-out': magnifier('-'),
}


def splitter(degrees):
    side = [(-66, 0), (-36, -28), (-36, -10), (-19, -10), (-19, 10), (-36, 10), (-36, 28)]
    bar = [(-9, -56), (9, -56), (9, 56), (-9, 56)]
    return cursor([poly(side, degrees), poly(side, degrees + 180), poly(bar, degrees)], rim=3.4,
                  marks=[(5, turn([(0, -42), (0, 42)], degrees))])


CURSORS['col-resize'] = splitter(0)
CURSORS['row-resize'] = splitter(90)

# Other names that applications ask for.
ALIASES = {
    'default': 'arrow left_ptr top_left_arrow',
    'pointer': 'hand1 hand2 pointing_hand 9d800788f1b08800ae810202380a0822 e29285e634086352946a0e7090d73106',
    'openhand': 'grab',
    'dnd-move': 'closedhand grabbing move dnd-none 4498f0e0c1937ffe01fd06f973665830 '
                '9081237383d90e509aa00f00170e968f fcf21c00b30f7e3f83fe0dfd12e71cff',
    'text': 'ibeam xterm',
    'wait': 'watch',
    'progress': 'half-busy left_ptr_watch 00000000000000020006000e7e9ffc3f '
                '08e8e1c95fe2fc01f976f1e063a24ccd 3ecb610c1bf2410f44200f48c40d3599',
    'help': 'left_ptr_help question_arrow whats_this 5c6cd98b3f3ebcb1f9c7f1c204630408 d9ce0ab605698f320427677b458ad60b',
    'copy': 'dnd-copy 1081e37283d90000800003c07f3ef6bf 6407b0e94181790501fd1e167b474872 b66166c04f8c3109214a4fbd64a50fc8',
    'alias': 'link 3085a0e285430894940527032f8b26df 640fb0e74195791501fd1ed57b41487f a2a266d0498c3104214a47bd64ab0fc8',
    'not-allowed': 'circle crossed_circle 03b6e0fcb3499374a867c041f52298f0',
    'no-drop': 'forbidden',
    'crosshair': 'cross tcross',
    'cell': 'plus',
    'fleur': 'size_all',
    'size_hor': 'e-resize ew-resize w-resize h_double_arrow sb_h_double_arrow size-hor',
    'size_ver': 'n-resize s-resize ns-resize v_double_arrow sb_v_double_arrow size-ver 00008160000006810000408080010102',
    'size_fdiag': 'nw-resize se-resize nwse-resize size-fdiag',
    'size_bdiag': 'ne-resize sw-resize nesw-resize size-bdiag',
    'col-resize': 'split_h',
    'row-resize': 'split_v',
}


# Cursors that are not arrows looked larger than the arrow, so they are drawn smaller, about the centre.
SHRINK = .8
ARROWS = {'default', 'wayland-cursor', 'right_ptr', 'center_ptr', 'progress', 'help', 'copy', 'alias',
          'context-menu', 'no-drop'}


def smaller(shape, k=SHRINK):
    at = lambda p: (C[0] + (p[0] - C[0]) * k, C[1] + (p[1] - C[1]) * k)
    line = .9  # edges and glowing lines thin less than the shapes, to stay readable

    def part(p):
        kind, *a = p
        if kind == 'poly':
            return (kind, [at(q) for q in a[0]])
        if kind == 'cap':
            return (kind, at(a[0]), at(a[1]), a[2] * k)
        return (kind, at(a[0]), *(v * k for v in a[1:]))

    spin = shape['spin']
    return dict(parts=[part(p) for p in shape['parts']], hot=at(shape['hot']), rim=shape['rim'] * line,
                runes=[(at(c), size * k) for c, size in shape['runes']],
                marks=[(width * line, [at(q) for q in points]) for width, points in shape['marks']],
                grooves=[[at(q) for q in points] for points in shape['grooves']],
                spin=spin and (at(spin[0]), spin[1] * k, spin[2] * k))


CURSORS = {name: shape if name in ARROWS else smaller(shape) for name, shape in CURSORS.items()}
