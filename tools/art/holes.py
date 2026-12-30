"""The pictures of the eight holes. The walls and the blocks are where the original draws
them (course.py): what is painted there, and all the rest, is ours."""
import random

from course import Hole
from paint import *

FX, FY = 32, 32                         # where the original's screen is in the picture
TOP_Y, END_Y = 8, 159                   # its rows of the course

BRICK, WOOD, GREY = (6, 2, 1), (5, 3, 1), (4, 4, 5)
CREAM, CREAM2 = (7, 7, 5), (7, 6, 4)

DIGITS = {'1': '010110010010111', '2': '111001111100111', '3': '111001011001111', '4': '101101111001001',
          '5': '111100111001111', '6': '111100111101111', '7': '111001010010010', '8': '111101111101111'}


def stripes(a, b, n=16, slant=0):
    return lambda x, y: a if ((x + y * slant) // n) & 1 else b


THEMES = {
    1: dict(a=(7, 6, 3), b=(7, 5, 2), slant=1, top=(6, 3, 1), closed='sand'),
    2: dict(a=(2, 5, 1), b=(1, 5, 1), slant=0, top=(6, 6, 6), closed='lawn'),
    3: dict(a=(7, 7, 7), b=(6, 7, 7), slant=1, top=(5, 2, 1), closed='snow'),
    4: dict(a=(7, 7, 6), b=(6, 6, 6), slant=0, top=(1, 3, 7), closed='lawn'),
    5: dict(a=(1, 1, 4), b=(0, 1, 4), slant=1, top=(3, 6, 7), closed='lawn'),
    6: dict(a=(3, 7, 6), b=(2, 6, 6), slant=1, top=(7, 4, 2), closed='water'),
    7: dict(a=(2, 6, 1), b=(2, 5, 1), slant=1, top=(6, 2, 1), closed='lawn'),
    8: dict(a=(7, 7, 3), b=(7, 6, 2), slant=0, top=(6, 1, 1), closed='lawn'),
}


def water(x, y):
    """Short waves, in rows that are moved against each other."""
    row = y // 4
    k = (x + row * 7 + (row % 3) * 5) % 18
    if y % 4 == 0 and k < 5:
        return (6, 7, 7)
    if y % 4 == 1 and (k < 2 or 5 <= k < 7):
        return (3, 6, 7)
    return (1, 4, 7) if row % 2 else (1, 4, 6)


def lawn(x, y):
    k = (x * 7 + y * 13) % 43
    return (2, 5, 1) if k == 0 else (1, 3, 0) if (x + y * 3) % 17 == 3 and x % 2 else (1, 4, 0)


def beds(c, inside, colours, step=7):
    """Flowers where a whole one has room."""
    for y in range(0, 192, step):
        for x in range((y // step % 2) * (step // 2), 256, step):
            if all(inside(x + i, y + j) for i in (-2, 0, 2) for j in (-2, 0, 2)):
                c.flower(FX + x, FY + y, colours[(x // step + y // step * 2) % len(colours)])


class Painter:
    def __init__(self, n):
        self.n, self.hole, self.t = n, Hole(n), THEMES[n]
        self.c = Canvas()
        self.scenery()
        self.ground()
        self.closed()
        self.blocks_under()
        self.walls()
        self.blocks()
        self.extras()
        self.frame()
        self.panel()

    # ---- the course ----

    def inside(self, x, y):
        """A place that no ball comes to."""
        return 1 <= x < 255 and TOP_Y + 1 <= y < END_Y - 1 and not self.hole.open[y][x] and not (x < 34 and y < 34)

    def ground(self):
        t = self.t
        if self.n == 4:                 # a floor of tiles
            def tile(x, y):
                if x % 16 == 15 or y % 16 == 15:
                    return dark(t['b'])
                return t['a'] if (x // 16 + y // 16) & 1 else t['b']
            self.c.box(FX, FY + TOP_Y, 256, END_Y - TOP_Y, tile)
            return
        self.c.box(FX, FY + TOP_Y, 256, END_Y - TOP_Y, stripes(t['a'], t['b'], 16, t['slant']))
        marks = {1: [(6, 4, 1), (7, 7, 4)], 2: [(1, 4, 0), (3, 6, 1)], 3: [(5, 6, 7), (5, 6, 7)], 5: [(4, 5, 7), (2, 2, 6)],
                 6: [(5, 7, 7), (1, 5, 6)], 7: [(1, 4, 0), (3, 7, 2)], 8: [(6, 5, 1), (7, 7, 5)]}[self.n]
        k = 11
        for y in range(TOP_Y + 4, END_Y - 3, 6):        # a few small marks, far from each other
            for x in range(4, 252, 14):
                k = (k * 37 + 11) % 251
                i, j = x + k % 11, y + k % 5
                if k % 3 == 0:
                    self.c.put(FX + i, FY + j, marks[0])
                    if self.n in (2, 7):
                        self.c.put(FX + i + 1, FY + j - 1, marks[1])
                    elif k % 2:
                        self.c.put(FX + i + 1, FY + j, marks[1])

    def closed(self):
        what = {'sand': lambda x, y: (6, 4, 1), 'snow': lambda x, y: (5, 6, 7), 'water': water, 'lawn': lawn}[self.t['closed']]
        for y in range(TOP_Y, END_Y):
            for x in range(256):
                if self.inside(x, y):
                    self.c.put(FX + x, FY + y, what(x, y))
        if self.n == 2:
            beds(self.c, lambda x, y: self.inside(x, y) and 70 < x < 184, [(7, 7, 7), (7, 6, 1), (6, 4, 7)], 11)

    def wall_at(self, x, y):
        return 0 <= x < 256 and TOP_Y <= y < END_Y and self.hole.bits[y][x] == 1 and not (x < 33 and y < 33)

    def walls(self):
        """A line is the middle of a wall of 3 pixels, which has a front and a shadow."""
        t = self.t['top']
        top = [[0] * 258 for _ in range(194)]
        for y in range(TOP_Y, END_Y):
            for x in range(256):
                if self.wall_at(x, y):
                    for j in (-1, 0, 1):
                        for i in (-1, 0, 1):
                            top[y + j][x + i] = 1
        self.top = top
        at = lambda x, y: 0 <= x < 256 and 0 <= y < 192 and top[y][x]
        high = 3
        for y in range(TOP_Y, END_Y):                   # the shadow goes to the lower right
            for x in range(256):
                if not at(x, y) and any(at(x - k, y - k - 1) or at(x - k, y - k - high) for k in (1, 2, 3)) and not any(at(x, y - k) for k in range(1, high + 1)):
                    if not (x < 34 and y < 34):
                        self.c.shade(FX + x, FY + y, 1)
        for y in range(TOP_Y - 1, END_Y + 1):
            for x in range(256):
                if x < 34 and y < 34:
                    continue
                if at(x, y):
                    self.c.put(FX + x, FY + y, self.wall_top(x, y, at))
                else:
                    for k in range(1, high + 1):
                        if at(x, y - k):
                            self.c.put(FX + x, FY + y, self.wall_front(x, y, k))
                            break

    def wall_top(self, x, y, at):
        t = self.t['top']
        lit = not at(x - 1, y) or not at(x, y - 1)
        dim = not at(x + 1, y) or not at(x, y + 1)
        c = t
        if self.n in (1, 7) and (x + y * 2) % 9 == 0:   # bricks
            return dark(t, 2)
        if self.n == 8:                                 # red and white, as a fair
            c = (7, 7, 7) if (x + y) // 6 % 2 else t
        if self.n == 4:                                 # toy bricks of four colours
            c = [(1, 3, 7), (7, 1, 1), (7, 6, 0), (1, 5, 1)][(x // 16 + y // 16) % 4]
            if (x % 4 in (1, 2)) and (y % 4 in (1, 2)):
                return light(c, 2)
        if self.n == 5:                                 # tubes of light
            return (7, 7, 7) if not lit and not dim else (3, 6, 7)
        if self.n == 3 and lit:
            return (7, 7, 7)
        return light(c) if lit else dark(c) if dim else c

    def wall_front(self, x, y, k):
        t = self.t['top']
        if self.n == 8:
            t = (6, 6, 6) if (x + y - k) // 6 % 2 else t
        if self.n == 4:
            t = [(1, 3, 7), (7, 1, 1), (7, 6, 0), (1, 5, 1)][(x // 16 + (y - k) // 16) % 4]
        if self.n == 5:
            return ((1, 3, 6), (0, 2, 5), (0, 0, 2))[k - 1]
        if self.n == 2:
            return dark(t, 3) if x % 5 == 0 else dark(t, k)
        if self.n in (1, 7) and (x + k * 2) % 6 == 0:
            return dark(t, 4)
        return dark(t, k + 1 if k > 1 else 2)

    # ---- the blocks that the original prints ----

    INKS = {1: (1, 3, 7), 2: (7, 1, 1), 3: (6, 1, 6)}

    def blocks_under(self):
        pass

    def blocks(self):
        """A pixel of a block stands up by two pixels, with its own front."""
        h, c = self.hole, self.c
        cell = lambda x, y: h.cells.get((y // 8, x // 8)) if 0 <= x < 256 and 0 <= y < 192 else None
        on = lambda x, y: cell(x, y) and h.bits[y][x] and h.bits[y][x] != 1
        if self.n == 4:
            return self.bumpers()
        for y in range(TOP_Y, END_Y + 3):
            for x in range(256):
                if on(x, y):
                    col = self.INKS[cell(x, y)[1]]
                    if self.n == 2 and cell(x, y)[0] == 143:
                        continue
                    edge = not on(x - 1, y) or not on(x, y - 1)
                    c.put(FX + x, FY + y - 1, light(col, 2) if edge else col)
                    if not on(x, y + 1):
                        c.put(FX + x, FY + y, dark(col, 2))
                        c.put(FX + x, FY + y + 1, dark(col, 4))
                elif on(x - 1, y - 1) and not on(x, y - 1):
                    c.shade(FX + x, FY + y)

    def bumpers(self):
        """Hole 4: each character is a jelly on the floor, with its own form."""
        c = self.c
        for (row, col), (code, ink) in self.hole.cells.items():
            if code >= 128:
                continue
            x, y, k = FX + col * 8, FY + row * 8, self.INKS[ink]
            c.ellipse(x + 5.5, y + 6, 4.6, 3.8, lambda i, j: dark(c.px[j][i]))
            c.disc(x + 4, y + 4, 4.4, dark(k, 3))
            c.disc(x + 4, y + 3.5, 3.9, k)
            c.disc(x + 3.6, y + 3, 2.6, light(k, 2))
            c.box(x + 2, y + 1, 2, 1, (7, 7, 7))
            c.put(x + 1, y + 2, (7, 7, 7))

    # ---- what is special on a hole ----

    def extras(self):
        getattr(self, f'hole_{self.n}', lambda: None)()

    def hole_2(self):
        """The long blocks are beds of tulips, in the two boxes."""
        h, c = self.hole, self.c
        for (row, col), (code, ink) in h.cells.items():
            if code == 143:
                c.box(FX + col * 8, FY + row * 8, 8, 8, (3, 2, 0))
                for j in (0, 4):
                    for i in (0, 4):
                        x, y = FX + col * 8 + i, FY + row * 8 + j
                        k = [(7, 1, 1), (7, 3, 6), (7, 6, 1), (6, 2, 7)][(row + i // 4 + j // 4 * 2) % 4]
                        c.box(x + 1, y, 2, 2, k)
                        c.put(x + 1, y, light(k, 3))
                        c.put(x + 1, y + 2, (1, 5, 1))
                        c.put(x + 2, y + 2, (1, 3, 0))

    def hole_3(self):
        """The bars are a covered bridge: a roof of candy stripes."""
        c = self.c
        for y in range(TOP_Y, 149):
            for x in range(164, 187):
                k = x - 164
                stripe = (y + (k if k < 12 else 22 - k)) // 5 % 2
                a = (7, 7, 7) if stripe else (7, 1, 3)
                if k in (11,):
                    a = (7, 7, 7)
                elif k > 11:
                    a = dark(a, 2)
                if k in (0, 22):
                    a = (3, 1, 1)
                c.put(FX + x, FY + y, a)
        for k in range(23):
            for j, a in enumerate(((3, 1, 1), (5, 3, 1), (4, 2, 1), (2, 1, 0))):
                c.put(FX + 164 + k, FY + 149 + j, a)

    def round_top(self, cx, cy, r, colours, knob):
        """A tent from above: a circle of slices."""
        import math
        c = self.c

        def slice_(i, j):
            t = int((math.atan2(j + .5 - cy, i + .5 - cx) + math.pi) / math.pi * 8) % 16
            k = colours[t % len(colours)]
            return dark(k) if i - cx + j - cy > 0 else k
        c.disc(cx, cy, r, slice_)
        c.disc(cx + 1, cy + 1, 3, dark(knob, 3))
        c.disc(cx, cy, 2.6, knob)
        c.put(int(cx) - 1, int(cy) - 1, (7, 7, 7))

    def hole_6(self):
        c = self.c
        c.palm(FX + 132, FY + 30, 15)                   # an island in each pool
        self.island(FX + 226, FY + 106, 8)
        c.palm(FX + 226, FY + 103, 11)
        self.island(FX + 176, FY + 88, 9)
        c.palm(FX + 175, FY + 84, 12)
        for x, y in ((40, 102), (64, 106), (22, 108)):  # lilies in the eye
            c.ellipse(FX + x, FY + y, 4.5, 3, (1, 4, 1))
            c.ellipse(FX + x - .5, FY + y - .5, 3.5, 2.2, (2, 6, 2))
            c.flower(FX + x, FY + y - 1, (7, 5, 6))

    def island(self, x, y, r):
        self.c.ellipse(x, y, r + 1.5, r, (6, 7, 7))
        self.c.ellipse(x, y, r, r - 1.5, (7, 6, 3))

    def hole_7(self):
        c = self.c
        # the house with a roof of four sides
        x0, y0, x1, y1 = FX + 197, FY + 17, FX + 244, FY + 39
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                u, v = (x - cx) / (x1 - x0), (y - cy) / (y1 - y0)
                if abs(u) > abs(v):
                    a = (6, 2, 1) if u < 0 else (3, 1, 0)
                    a = dark(a) if (x - x0) % 4 == 0 else a
                else:
                    a = (7, 3, 1) if v < 0 else (4, 1, 0)
                    a = dark(a) if (y - y0) % 4 == 0 else a
                if abs(abs(u) - abs(v)) < .025:
                    a = (7, 5, 3)
                c.put(x, y, a)
        c.box(FX + 226, FY + 21, 6, 6, (2, 1, 1))
        c.box(FX + 226, FY + 20, 5, 5, (5, 4, 4))
        c.box(FX + 227, FY + 21, 3, 3, (0, 0, 0))
        # the net is a pond, with a rim of stones
        for y in range(104, 147):
            for x in range(129, 172):
                edge = min(x - 129, 171 - x, y - 104, 146 - y)
                if edge < 3:
                    k = (x if edge == min(y - 104, 146 - y) else y) % 6
                    a = (3, 3, 3) if k == 0 or edge == 2 else (6, 6, 6) if edge == 0 or k == 1 else (5, 5, 5)
                else:
                    a = water(x, y)
                c.put(FX + x, FY + y, a)
        for x, y in ((140, 116), (158, 122), (146, 136)):
            c.ellipse(FX + x, FY + y, 4.5, 3, (1, 3, 1))
            c.ellipse(FX + x - .5, FY + y - .5, 3.5, 2.2, (2, 6, 2))
            c.flower(FX + x, FY + y - 1, (7, 6, 7))
        # flowers round the little castle
        beds(c, lambda x, y: 37 < x < 78 and 80 < y < 126 and self.inside(x, y) and not (44 < x < 76 and 84 < y < 125), [(7, 7, 7), (7, 5, 1)], 6)

    def hole_8(self):
        self.round_top(FX + 80, FY + 35, 11.5, [(7, 1, 1), (7, 7, 7)], (7, 6, 0))
        self.round_top(FX + 228, FY + 35, 11.5, [(1, 3, 7), (7, 7, 7)], (7, 6, 0))
        c = self.c
        for x, y, r, k in ((172, 80, 8, (2, 6, 1)), (190, 104, 9, (1, 5, 1)), (168, 118, 8, (2, 5, 0)), (188, 66, 6, (2, 6, 1)), (210, 80, 5, (1, 5, 1)), (246, 80, 5, (2, 6, 1)), (129, 80, 4, (2, 6, 1)), (90, 136, 5, (1, 5, 1)), (50, 136, 5, (2, 6, 1))):
            c.tree(FX + x, FY + y, r, k, (7, 2, 1) if r > 6 else None)

    # ---- the frame, the club, the card ----

    def frame(self):
        c, wide = self.c, 5
        t = {4: (7, 5, 1), 5: (2, 2, 5), 8: (6, 3, 1)}.get(self.n, WOOD)
        x0, y0, x1, y1 = FX - 1, FY + TOP_Y - 1, FX + 256, FY + END_Y
        for k in range(wide):
            a = (light(t, 2), light(t), t, dark(t), dark(t, 2))
            for x in range(x0 - k, x1 + k + 1):
                c.put(x, y1 + k, a[(k + 1) % 5] if (x + k) % 23 else dark(t, 2))
            for y in range(y0, y1 + k + 1):
                c.put(x0 - k, y, a[wide - 1 - k] if (y + k) % 19 else dark(t, 2))
                c.put(x1 + k, y, a[k] if (y + k) % 19 else dark(t, 2))

    def plate(self, x, y, w, h, c1=CREAM):
        c = self.c
        for k in range(2):
            c.box(x + 2 + k, y + h + k, w - k, 1, lambda i, j: dark(c.px[j][i], 2) if i < W and j < H else None)
            c.box(x + w + k, y + 2 + k, 1, h, lambda i, j: dark(c.px[j][i], 2) if i < W and j < H else None)
        c.box(x, y, w, h, dark(WOOD, 2))
        c.box(x + 1, y + 1, w - 2, h - 2, light(WOOD))
        c.box(x + 2, y + 2, w - 4, h - 4, c1)
        c.box(x + 2, y + 2, w - 4, 1, light(c1))

    def panel(self):
        c = self.c
        self.plate(FX + 30, FY - 4, 230, 14)            # the range
        c.box(FX + 74, FY + 1, 179, 7, (3, 2, 1))
        c.box(FX + 75, FY + 2, 177, 5, (1, 1, 1))
        self.plate(FX - 5, FY - 4, 38, 38)              # the club
        x, y = FX + 20, FY + 20                         # the middle of the places of the arrow
        c.disc(x, y, 12.4, (4, 3, 1))
        c.disc(x, y, 11.6, (1, 4, 1))
        c.disc(x, y, 10.6, (2, 6, 1))
        c.box(x - 1, y - 2, 3, 5, (5, 6, 7))            # the ball
        c.box(x - 2, y - 1, 5, 3, (5, 6, 7))
        c.box(x - 1, y - 1, 2, 2, (7, 7, 7))
        self.plate(FX - 5, FY + 163, 266, 23)           # the card
        c.box(FX + 119, FY + 166, 1, 17, dark(CREAM2, 2))
        # the number of the hole, on a flag under the card
        x, y = 150, 224
        c.box(x - 3, y - 2, 2, 28, (6, 6, 6))
        c.box(x - 1, y - 2, 1, 28, (3, 3, 3))
        c.disc(x - 2, y - 3, 2, (7, 6, 0))
        for j in range(18):
            wave = (0, 0, 1, 1, 1, 0, 0, 0, -1, -1, 0, 0, 1, 1, 1, 0, 0, 0)[j]
            for i in range(22):
                c.put(x + i, y + j + (0, 0, 1, 1, 1, 0, 0, -1, -1)[i // 3 % 9], (7, 1, 1) if i // 6 % 2 == 0 else (6, 0, 0))
        g = DIGITS[str(self.n)]
        for j in range(5):
            for i in range(3):
                if g[j * 3 + i] == '1':
                    dy = (0, 0, 1, 1, 1, 0, 0, -1, -1)[(6 + i * 3) // 3 % 9]
                    c.box(x + 6 + i * 3, y + 2 + j * 3 + dy, 3, 3, (7, 7, 7))

    # ---- round the course ----

    def scenery(self):
        c, n = self.c, self.n
        rows = [(0, 27), (215, 256)]
        places = [(12, 12), (44, 11), (80, 14), (118, 10), (152, 13), (190, 11), (228, 14), (266, 11), (304, 13),
                  (12, 230), (40, 242), (74, 234), (108, 243), (206, 242), (240, 234), (274, 243), (306, 230),
                  (10, 60), (11, 100), (9, 140), (11, 180), (308, 58), (307, 98), (309, 138), (307, 178)]
        base = {1: ((6, 4, 1), (6, 4, 2)), 2: ((1, 4, 0), (1, 3, 0)), 3: ((6, 7, 7), (5, 6, 7)), 4: ((2, 5, 6), (2, 4, 6)),
                5: ((0, 0, 2), (0, 0, 1)), 6: None, 7: ((1, 4, 0), (1, 3, 0)), 8: ((2, 5, 1), (1, 5, 1))}[n]
        if base:
            c.box(0, 0, W, H, stripes(*base, 20, 1 if n != 4 else 0))
        else:
            c.box(0, 0, W, H, water)
        for k, (x, y) in enumerate(places):
            r = 9 + k * 5 % 4
            if n == 1:
                if k % 3 == 1:
                    c.rock(x, y, 8 + k % 3, 6, (5, 3, 2))
                else:
                    c.cactus(x, y, 5 + k % 4)
            elif n == 2:
                c.tree(x, y, r, [(1, 5, 1), (2, 5, 0), (1, 4, 1)][k % 3], (7, 1, 1) if k % 3 == 1 else None)
            elif n == 3:
                c.fir(x, y, r + 2, (1, 4, 2), (7, 7, 7))
            elif n == 4:
                a = [(7, 1, 1), (7, 6, 0), (1, 5, 1), (1, 3, 7), (7, 4, 0), (6, 2, 6)][k % 6]
                if k % 2:
                    c.shadow(x + 3, y + 4, 9)           # a beach ball
                    self.round_top(x, y, 9, [a, (7, 7, 7)], a)
                else:
                    c.box(x - 6, y - 4, 16, 14, lambda i, j: dark(c.px[j][i]) if 0 <= i < W and 0 <= j < H else None)
                    c.box(x - 9, y - 6, 16, 14, dark(a, 3))
                    c.box(x - 9, y - 7, 16, 12, a)
                    c.box(x - 9, y - 7, 16, 1, light(a, 2))
                    for i in (0, 5, 10):
                        for j in (0, 5):
                            c.disc(x - 5.5 + i, y - 3 + j, 2, dark(a, 2))
                            c.disc(x - 6 + i, y - 3.5 + j, 1.8, light(a, 2))
            elif n == 5:
                pass
            elif n == 6:
                if k % 3:
                    self.island(x, y, r)
                    c.palm(x, y - 1, r)
                else:
                    c.rock(x, y, 7, 5, (4, 4, 4))
            elif n == 7:
                c.tree(x, y, r, [(1, 5, 1), (5, 5, 0), (5, 3, 0), (2, 5, 0)][k % 4], (7, 6, 1) if k % 4 == 3 else None)
            elif n == 8:
                a = [(7, 1, 1), (1, 3, 7), (1, 5, 1), (6, 2, 6)][k % 4]
                if k % 3 == 2:
                    c.tree(x, y, r - 1, (1, 5, 1))
                else:
                    c.shadow(x + 3, y + 4, r)
                    self.round_top(x, y, r, [a, (7, 7, 7)], (7, 6, 0))
        if n == 5:                                      # stars, a moon, and planets
            some = random.Random(5)
            for k in range(150):
                x, y = some.randrange(320), some.randrange(256)
                c.put(x, y, [(7, 7, 7), (4, 5, 7), (3, 3, 5), (7, 6, 4)][k % 4])
                if k % 17 == 0:
                    for i, j in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                        c.put(x + i, y + j, (3, 3, 6))
            for x, y, r, a in ((40, 13, 9, (7, 7, 5)), (272, 234, 12, (6, 3, 1)), (60, 236, 10, (3, 5, 7)), (300, 14, 6, (5, 2, 6)), (180, 12, 4, (7, 3, 2)), (11, 120, 6, (2, 5, 3)), (307, 128, 7, (6, 5, 2))):
                c.disc(x, y, r, dark(a, 2))
                c.disc(x - r * .2, y - r * .2, r * .8, a)
                c.disc(x - r * .35, y - r * .35, r * .4, light(a))
            for i in range(-20, 21):                    # a ring
                y = 234 + i // 5
                for j in (0, 1):
                    if abs(i) > 10 or j + i // 5 > 0:
                        c.put(272 + i, y + j, (7, 6, 3) if j == 0 else (4, 3, 1))
        if n in (2, 7):
            some = random.Random(3)
            for k in range(60):
                x, y = some.randrange(2, 318), some.randrange(2, 254)
                if y < 24 or y > 216:
                    if c.px[y][x] in base:
                        c.flower(x, y, [(7, 7, 7), (7, 5, 1), (7, 3, 5)][k % 3])
