"""A canvas of 320 x 256 in the colours of the Next, 3 bits each, and things to paint on it.
Flat areas and clean steps only: no dither, no blur."""
W, H = 320, 256


def dark(c, n=1):
    return tuple(max(0, v - n) for v in c)


def light(c, n=1):
    return tuple(min(7, v + n) for v in c)


class Canvas:
    def __init__(self, c=(0, 0, 0)):
        self.px = [[c] * W for _ in range(H)]

    def put(self, x, y, c):
        if 0 <= x < W and 0 <= y < H and c is not None:
            self.px[y][x] = c

    def box(self, x, y, w, h, c):
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.put(i, j, c(i, j) if callable(c) else c)

    def ellipse(self, cx, cy, rx, ry, c):
        for j in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for i in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((i + .5 - cx) / rx) ** 2 + ((j + .5 - cy) / ry) ** 2 <= 1:
                    self.put(i, j, c(i, j) if callable(c) else c)

    def disc(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
                if (y0 <= y + .5) != (y1 <= y + .5):
                    xs.append(x0 + (y + .5 - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                for x in range(round(a), round(b)):
                    self.put(x, y, c(x, y) if callable(c) else c)

    def shade(self, x, y, n=1):
        if 0 <= x < W and 0 <= y < H:
            self.px[y][x] = dark(self.px[y][x], n)

    # ---- things seen from above, with the light from the upper left ----

    def shadow(self, cx, cy, r):
        for j in range(int(cy - r), int(cy + r) + 1):
            for i in range(int(cx - r), int(cx + r) + 1):
                if (i + .5 - cx) ** 2 + (j + .5 - cy) ** 2 <= r * r:
                    self.shade(i, j)

    def tree(self, cx, cy, r, c, fruit=None):
        """Leaves in rings of lobes, lighter to the upper left."""
        self.shadow(cx + 3, cy + 4, r)
        a, b, d, e = dark(c, 2), dark(c), c, light(c)
        lobes = ((0, -1), (.7, -.7), (1, 0), (.7, .7), (0, 1), (-.7, .7), (-1, 0), (-.7, -.7))
        for k, (s, col) in enumerate(((1, a), (.86, b))):
            for lx, ly in lobes:
                self.disc(cx + lx * r * .55 * s, cy + ly * r * .55 * s, r * .5 * s, col)
            self.disc(cx, cy, r * .7 * s, col)
        for lx, ly in lobes[5:] + lobes[:2]:
            self.disc(cx - 1 + lx * r * .42, cy - 1 + ly * r * .42, r * .32, d)
        self.disc(cx - 1, cy - 1, r * .42, d)
        for lx, ly in ((-.45, -.45), (0, -.55), (-.6, 0), (.1, -.05)):
            self.disc(cx + lx * r, cy + ly * r, r * .17, e)
        if fruit:
            for lx, ly in ((-.3, .3), (.4, -.2), (.2, .5), (-.1, -.3), (.6, .3)):
                x, y = int(cx + lx * r), int(cy + ly * r)
                self.box(x, y, 2, 2, fruit)
                self.put(x, y, light(fruit, 3))

    def fir(self, cx, cy, r, c, snow):
        """A star of branches in three layers, with snow."""
        import math
        self.shadow(cx + 3, cy + 4, r * .8)
        for k, (s, col) in enumerate(((1, dark(c)), (.72, c), (.45, light(c)))):
            pts = []
            for n in range(16):
                q = r * s * (1 if n % 2 == 0 else .62)
                t = math.pi * (n + k) / 8
                pts.append((cx + q * math.cos(t), cy + q * math.sin(t)))
            self.poly(pts, col)
            for n in range(0, 16, 2):
                t = math.pi * (n + k) / 8
                if math.cos(t) + math.sin(t) < .5:
                    self.put(int(cx + r * s * .8 * math.cos(t)), int(cy + r * s * .8 * math.sin(t)), snow)
                    self.put(int(cx + r * s * .65 * math.cos(t)), int(cy + r * s * .65 * math.sin(t)), snow)
        self.disc(cx, cy, 1.6, snow)

    def flower(self, x, y, c, heart=(7, 6, 0)):
        for i, j in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            self.put(x + i, y + j, c)
        self.put(x, y, heart)

    def cactus(self, cx, cy, r):
        self.shadow(cx + 3, cy + 3, r)
        self.disc(cx, cy, r, (1, 3, 1))
        self.disc(cx - .5, cy - .5, r - 1.2, (2, 5, 1))
        for k in range(-int(r) + 2, int(r) - 1, 3):
            self.box(int(cx + k), int(cy - r * .6), 1, int(r * 1.2), (1, 3, 1))
        self.flower(int(cx), int(cy), (7, 2, 4))

    def rock(self, cx, cy, rx, ry, c):
        self.ellipse(cx + 2, cy + 2, rx, ry, lambda x, y: dark(self.px[y][x]) if 0 <= x < W and 0 <= y < H else None)
        self.ellipse(cx, cy, rx, ry, dark(c, 2))
        self.ellipse(cx - .6, cy - .8, rx - 1, ry - 1, c)
        self.ellipse(cx - rx * .3, cy - ry * .35, rx * .45, ry * .4, light(c))

    def palm(self, cx, cy, r, c=(1, 5, 1)):
        import math
        self.shadow(cx + 5, cy + 6, r * .75)
        for n in range(8):
            t = math.pi * n / 4 + .3
            for k in range(int(r)):
                x, y = cx + k * math.cos(t), cy + k * math.sin(t) + (k / r) ** 2 * 3
                wide = 2.4 * (1 - abs(k / r - .45))
                for w in range(-3, 4):
                    if abs(w) <= wide:
                        px, py = x - w * math.sin(t), y + w * math.cos(t)
                        self.put(int(px), int(py), light(c) if w < 0 else c if w == 0 else dark(c, 2))
        self.disc(cx, cy, 2.5, (4, 2, 0))
        self.put(int(cx) - 1, int(cy) - 1, (6, 4, 1))

    def bricks(self, x, y, c, along=True):
        """The colour of a brick wall that is seen from above or from the front."""
        row = y // 3
        if y % 3 == 2:
            return dark(c, 2)
        return dark(c, 2) if (x + row % 2 * 4) % 8 == 7 else light(c) if y % 3 == 0 else c


def palette(canvas, fixed, first=96):
    """Gives each colour an index from `first` up. fixed: {index: colour}. Returns the 256
    colours and the indexes."""
    use = {}
    colours = dict(fixed)
    free = [n for n in range(first, 256) if n != 227 and n not in fixed]
    for row in canvas.px:
        for c in row:
            if c not in use:
                assert free, 'more colours than indexes'
                n = free.pop(0)
                use[c] = n
                colours[n] = c if c != (7, 0, 7) else (6, 0, 6)     # 0xE3 is transparent
    colours[227] = (7, 0, 7)
    return [colours.get(n, (0, 0, 0)) for n in range(256)], [[use[c] for c in row] for row in canvas.px]
