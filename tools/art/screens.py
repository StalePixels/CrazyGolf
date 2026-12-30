"""The title, the loading screen, and the small things: pictures that are painted over the
original's, for tools/masks.py. The scene behind the title is ours."""
import math
import os
import random

from PIL import Image

from course import TOP, need
from paint import *

SKY = [(0, 0, 3), (0, 1, 4), (0, 1, 5), (1, 2, 5), (1, 2, 6), (2, 3, 6), (3, 4, 6)]
INKS = {0: (3, 3, 4), 1: (3, 4, 7), 2: (7, 1, 1), 3: (7, 3, 7), 4: (2, 7, 2), 5: (2, 7, 7), 6: (7, 7, 1), 7: (7, 7, 7)}
TITLE, LOADING = 20925, 13982


def screen(place):
    """The bits and the attributes of a Spectrum screen in the player's file."""
    with open(need('CG_ORIGINAL'), 'rb') as f:
        d = f.read()[place:place + 6912]
    bits = [[d[(y & 192) << 5 | (y & 7) << 8 | (y & 56) << 2 | x >> 3] >> (7 - (x & 7)) & 1 for x in range(256)] for y in range(192)]
    return bits, [list(d[6144 + r * 32:6176 + r * 32]) for r in range(24)]


def ramp(c, k):
    """k from 0, the top, to 3."""
    return (light(c, 2) if min(c) < 5 else c, c, dark(c), dark(c, 2))[k]


def golf_ball(put, cx, cy, r):
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            u, v = (x + .5 - cx) / r, (y + .5 - cy) / r
            q = u * u + v * v
            if q > 1:
                continue
            lit = -(u + v) * .5 + math.sqrt(1 - q) * .75        # the light is at the upper left
            c = (7, 7, 7) if lit > .72 else (6, 7, 7) if lit > .45 else (5, 6, 7) if lit > .2 else (3, 4, 6) if lit > -.1 else (2, 3, 5)
            # dimples, closer together to the edge
            z = math.asin(min(1, math.sqrt(q))) / max(.001, math.sqrt(q))
            a, b = u * z * r / 5.2, v * z * r / 4.6
            row = round(b)
            a -= row % 2 * .5
            da, db = (a - round(a)) * 5.2, (b - row) * 4.6
            if q < .9 and da * da + db * db < 2.6:
                c = dark(c, 2) if da + db < 0 else dark(c)
            put(x, y, c)


def title_scene():
    c = Canvas()
    for y in range(H):
        c.box(0, y, W, 1, SKY[min(6, y // 32)])
    some = random.Random(4)
    for _ in range(70):
        x, y = some.randrange(W), some.randrange(150)
        c.put(x, y, some.choice([(7, 7, 7), (4, 5, 7), (3, 3, 6)]))
    # far hills, then near ones
    for x in range(W):
        a = int(214 + 7 * math.sin(x / 31) + 4 * math.sin(x / 13 + 1))
        b = int(228 + 5 * math.sin(x / 47 + 2) + 2 * math.sin(x / 17))
        for y in range(a, H):
            c.put(x, y, (1, 3, 3) if y > a + 1 else (2, 4, 4))
        for y in range(b, H):
            k = y - b
            c.put(x, y, (3, 7, 1) if k < 2 else (2, 5, 1) if (x + k * 2) // 24 % 2 else (1, 5, 1))
    # a windmill
    x, y = 276, 196
    c.poly([(x - 11, y), (x + 11, y), (x + 16, y + 44), (x - 16, y + 44)], (7, 6, 5))
    c.poly([(x + 3, y), (x + 11, y), (x + 16, y + 44), (x + 5, y + 44)], (5, 4, 4))
    for j in range(4, 44, 8):
        for i in range(-14, 15, 7):
            if c.px[y + j][x + i] in ((7, 6, 5), (5, 4, 4)):
                c.box(x + i, y + j, 3, 1, dark(c.px[y + j][x + i]))
    c.poly([(x - 14, y + 1), (x, y - 14), (x + 14, y + 1)], (7, 2, 1))
    c.poly([(x + 2, y + 1), (x, y - 14), (x + 14, y + 1)], (4, 1, 1))
    c.box(x - 5, y + 30, 10, 14, (3, 1, 0))
    c.ellipse(x, y + 30, 5, 5, (3, 1, 0))
    c.box(x - 3, y + 14, 6, 7, (3, 1, 0))
    c.box(x - 2, y + 15, 4, 5, (7, 7, 2))
    for n in range(4):
        t = math.pi / 2 * n + .5
        ux, uy = math.cos(t), math.sin(t)
        for k in range(4, 31):
            for w in range(0, 8):
                a = (7, 7, 7) if w in (0, 7) or k % 6 == 4 or k == 30 else (7, 5, 1)
                if w and k < 8:
                    continue
                c.put(int(x + ux * k - uy * w), int(y - 1 + uy * k + ux * w), dark(a, 3) if a[2] == 1 else a)
    c.disc(x, y - 1, 3, (7, 6, 0))
    c.disc(x - .5, y - 1.5, 1.5, (7, 7, 4))
    # a castle for the ball to go through
    x, y = 24, 219
    for i, w, h in ((0, 13, 38), (13, 24, 26), (37, 13, 38)):
        top = y + 38 - h
        c.box(x + i, top, w, h, lambda px, py: dark((5, 5, 6), 1 if (px + py // 4 % 2 * 4) % 8 == 0 or py % 4 == 0 else 0))
        c.box(x + i + w - 3, top, 3, h, (3, 3, 4))
        for m in range(0, w, 5):
            c.box(x + i + m, top - 3, 3, 3, (6, 6, 7))
    c.ellipse(x + 25, y + 32, 7, 9, (1, 0, 1))
    c.box(x + 18, y + 32, 14, 6, (1, 0, 1))
    for i in (6, 43):
        c.box(x + i - 1, y + 10, 3, 7, (1, 0, 1))
        c.box(x + i, y - 14, 1, 11, (6, 6, 6))
        c.poly([(x + i + 1, y - 14), (x + i + 10, y - 11), (x + i + 1, y - 7)], (7, 1, 1))
    for x, r, a in ((8, 9, (1, 5, 1)), (92, 8, (1, 5, 1)), (106, 6, (2, 6, 1)), (238, 7, (1, 5, 1)), (308, 9, (2, 5, 1))):
        c.box(x - 1, 236, 3, 10, (3, 2, 0))
        for lx, ly, s, d in ((0, 0, 1, 2), (-1, -1, .85, 0), (-2, -3, .45, -1)):
            c.disc(x + lx, 230 + ly, r * s, dark(a, d) if d >= 0 else light(a))
    # the green, with a hole and its flag
    c.ellipse(170, 247, 44, 7, (2, 7, 2))
    c.ellipse(170, 246, 41, 5.5, (3, 7, 3))
    c.ellipse(190, 246, 4, 1.6, (0, 1, 0))
    c.box(190, 214, 1, 32, (7, 7, 7))
    c.box(191, 214, 1, 32, (4, 4, 5))
    c.poly([(192, 214), (208, 219), (192, 224)], (7, 1, 1))
    c.poly([(192, 219), (208, 219), (192, 224)], (5, 0, 0))
    golf_ball(c.put, 150, 243, 4)
    return c


def title_layer():
    """The original's title on nothing: {(x, y): colour}."""
    bits, attr = screen(TITLE)
    out = {}
    put = lambda x, y, c: out.__setitem__((x, y), c) if 0 <= x < 256 and 0 <= y < 192 else None
    ink = lambda x, y: INKS[attr[y >> 3][x >> 3] & 7]
    # the big letters are 3 pixels lower, with room for an outline
    big = {(x, y) for y in range(32) for x in range(9, 246) if bits[y][x]}
    near = [(i, j) for j in (-1, 0, 1) for i in (-1, 0, 1)]
    body = {}
    for x, y in big:
        for i, j in near:
            body.setdefault((x + i, y + j + 3), ink(x, y))
    for x, y in body:
        for i in range(-1, 4):
            for j in range(-1, 4):
                if (x + i, y + j) not in body and (i <= 1 and j <= 1 or i == j or abs(i - j) == 1):
                    put(x + i, y + j, (0, 0, 1))
    for (x, y), c in body.items():
        lit = (x - 1, y) not in body or (x, y - 1) not in body
        put(x, y, light(c, 3) if lit else ramp(c, min(3, y // 9)))
    # the two balls, on tees
    for cx in (48.5, 208.5):
        for y in range(94, 108):
            w = 7 - (y - 94) if y < 98 else 2
            for x in range(int(cx) - w, int(cx) + w + 1):
                put(x, y, (7, 3, 1) if x < cx else (4, 1, 1))
        golf_ball(put, cx, 67.5, 27.5)
    # the texts
    for y in range(192):
        for x in range(256):
            if bits[y][x] and (x, y) not in big and not (36 <= y < 100 and (18 < x < 80 or 178 < x < 240)):
                put(x, y, ramp(ink(x, y), (y & 7) // 2))
                for i, j in ((1, 0), (0, 1), (1, 1)):
                    if x + i < 256 and y + j < 192 and not bits[y + j][x + i]:
                        out.setdefault((x + i, y + j), (0, 0, 1))
    return out


def loading():
    bits, attr = screen(LOADING)
    px = [[(0, 0, 0)] * 256 for _ in range(192)]
    inside = lambda x, y: 24 <= x < 184 and 24 <= y < 128
    sky = set()
    todo = [(30, 26), (180, 26)]
    while todo:
        x, y = todo.pop()
        if inside(x, y) and (x, y) not in sky and not bits[y][x]:
            sky.add((x, y))
            todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    # the ground is below the first white line of each column
    line = [next((y for y in range(78, 128) if bits[y][x] and attr[y >> 3][x >> 3] & 7 == 7), None) for x in range(256)]
    known = [x for x in range(24, 184) if line[x] and not 160 < x < 172]           # not the pole of the flag
    line = [line[min(known, key=lambda k: abs(k - x))] for x in range(256)]
    for y in range(192):
        for x in range(256):
            a = attr[y >> 3][x >> 3]
            if bits[y][x]:
                k = a & 7
                c = INKS[k]
                if a >> 3 & 7 == 7:             # on white
                    c = (5, 0, 0) if k == 2 else (0, 1, 5)
                elif k == 2:
                    c = ((7, 5, 1), (7, 4, 1), (7, 3, 1), (7, 2, 1), (7, 1, 1), (6, 1, 1), (6, 0, 1), (5, 0, 1))[y // 24]
                elif k == 0:
                    c = (0, 0, 0)
                elif k == 4 and y < 56:
                    c = ramp((3, 7, 1), min(3, (y - 30) // 6)) if y >= 30 else (6, 7, 4)
                elif k in (1, 4, 5):
                    c = ramp(INKS[k], (y & 7) // 2)
            else:
                k = a >> 3 & 7
                c = {0: (0, 0, 1), 7: (6, 6, 7) if (y & 7) < 4 else (5, 5, 6), 4: (0, 4, 1)}.get(k, (0, 1, 3))
                if inside(x, y):
                    if a >> 3 & 7 == 3:
                        c = (7, 3, 6) if x < 78 else (6, 2, 5)
                    elif y > line[x]:
                        c = (2, 6, 1) if (x + y * 2) // 16 % 2 else (1, 5, 1)
                    elif (x, y) in sky:
                        c = ((0, 1, 5), (0, 2, 6), (1, 3, 6), (1, 4, 7), (2, 5, 7), (3, 6, 7), (4, 6, 7))[min(6, (y - 24) // 11)]
                    else:
                        c = (0, 1, 3)
            px[y][x] = c
    return px


def palette_image(size, get, colours):
    im = Image.new('P', size)
    im.putpalette([v * 255 // 7 for c in colours for v in c])
    im.putdata([get(x, y) for y in range(size[1]) for x in range(size[0])])
    return im


def save(name, im):
    im.save(os.path.join(TOP, 'art', name + '.png'))


def things():
    """The arrow, the flag and the hole, 8 x 8. 0 to 63, and 227 where nothing is."""
    colours = [(0, 0, 0)] * 256
    names = [(1, 0, 0), (7, 7, 7), (7, 7, 3), (7, 6, 0), (7, 4, 0), (6, 2, 0),        # 1 to 6: the outline, and the arrow by rows
             (7, 3, 2), (7, 1, 1), (5, 0, 0), (7, 7, 7), (4, 4, 5), (0, 0, 0),        # 7 to 12: the flag, its pole, black
             (1, 2, 1), (4, 5, 4), (6, 7, 6), (5, 6, 7), (3, 4, 6), (0, 1, 0)]        # 13 to 18: the rim, the ball, a shadow
    for n, c in enumerate(names):
        colours[n + 1] = c
    colours[227] = (7, 0, 7)
    with open(need('CG_ORIGINAL'), 'rb') as f:
        udg = f.read()[30226:30226 + 168]
    on = lambda n, x, y: udg[n * 8 + y] >> (7 - x) & 1
    for n in range(16):
        save(f'things/arrow{n}', palette_image((8, 8), lambda x, y: (2, 2, 3, 3, 4, 4, 5, 5)[y] if on(n, x, y) else 227, colours))

    def flag(x, y):
        if not on(16, x, y):
            return 227
        column = [sum(on(16, i, j) for j in range(8)) for i in range(8)]
        if column[x] == 8 or y > 5:
            return 10 if column[x - 1] < 8 else 11
        return 7 if y < 3 else 8 if y < 5 else 9
    save('things/flag', palette_image((8, 8), flag, colours))

    def cup(x, y):
        d = (x - 3.5) ** 2 + (y - 3.5) ** 2
        if d > 17:
            return 227
        if d > 9.5:
            return 15 if x + y > 7 else 14
        return 12 if y < 5 else 13
    save('things/cup', palette_image((8, 8), cup, colours))
    return colours
