"""What is on a hole of the original, for the painter: its lines, the characters that it
prints, and which parts the ball can come to. It reads the player's file, and has nothing
of it."""
import os
import sys

TOP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(TOP, 'test', 'rules'), os.path.join(TOP, 'tools', 'map')]
from basic import DATA_AT, PROGRAM, lines
from courses import HOLE_LINES
from rules import Rules, need
import ctypes

W, H = 256, 192


class Hole:
    """bits[y][x], y from the top: 1, a line; the code of a character that is printed there."""
    rules = None

    def __init__(self, n):
        if not Hole.rules:
            Hole.rules = Rules()
        r = Hole.rules
        r.hole, r.seed, r.total, r.strokes = n, 1, 0, 0
        r.lib.course_draw()
        data = r.pixels()
        self.bits = [[data[y * 32 + (x >> 3)] >> (7 - (x & 7)) & 1 for x in range(W)] for y in range(H)]
        self.ball = r.ball_x, 175 - r.ball_y
        self.cup = r.cup_col * 8, r.cup_row * 8
        self.cells = {}                         # (row, column): (code, INK)
        self.prints(n)
        for row, col in self.cells:
            for y in range(row * 8, row * 8 + 8):
                for x in range(col * 8, col * 8 + 8):
                    self.bits[y][x] *= self.cells[row, col][0]
        dx = (ctypes.c_uint8 * 150).in_dll(r.lib, 'dot_x')
        dy = (ctypes.c_uint8 * 150).in_dll(r.lib, 'dot_y')
        for k in range(r.dots):
            if self.bits[175 - dy[k]][dx[k]] == 1:
                self.bits[175 - dy[k]][dx[k]] = 0
        for j in (0, 1):                        # what moves is not in the picture
            for i in (0, 1):
                self.bits[self.ball[1] - j][self.ball[0] + i] = 0
        for y in range(8):
            for x in range(8):
                self.bits[self.cup[1] + y][self.cup[0] + x] = 0
        for (row, col), (code, ink) in self.cells.items():
            if code == 160:                     # the flag
                for y in range(8):
                    for x in range(8):
                        self.bits[row * 8 + y][col * 8 + x] = 0
                self.flag = col * 8, row * 8
        self.reach()

    def prints(self, n):
        """Runs the loops of the hole for its PRINT lines only."""
        with open(need('CG_ORIGINAL'), 'rb') as f:
            program = lines(f.read()[DATA_AT:DATA_AT + PROGRAM])
        first, last = HOLE_LINES[n - 1]
        flat = [s for k in sorted(program) if first <= k <= last for s in program[k]]
        v, loops, k, ink = {}, [], 0, 9

        def ev(items):
            words = [str(i[1]) for i in items if i[0] != 'key']
            return eval(' '.join(words), {}, v) if len(words) == len(items) else 0
        while k < len(flat):
            s = flat[k]
            w = s[0][1]
            if w == 'LET' and s[1][1] in ('m1', 'n1'):
                v[s[1][1]] = ev(s[3:])
            elif w == 'FOR':
                at = [i[1] for i in s].index('TO')
                step = [i[1] for i in s].index('STEP') if 'STEP' in [i[1] for i in s] else len(s)
                v[s[1][1]] = ev(s[3:at])
                loops.append((s[1][1], ev(s[at + 1:step]), ev(s[step + 1:]) if step < len(s) else 1, k))
            elif w == 'NEXT':
                name, to, step, back = loops[-1]
                v[name] += step
                if v[name] <= to:
                    k = back
                else:
                    loops.pop()
            elif w == 'INK':
                ink = s[1][1]
            elif w == 'PRINT':
                parts, part = [], []
                for i in s[1:] + [('op', ';', 0)]:
                    if i[1] == ';':
                        parts.append(part)
                        part = []
                    else:
                        part.append(i)
                here = ink
                for p in parts:
                    if not p:
                        continue
                    if p[0][1] == 'AT':
                        comma = [i[1] for i in p].index(',')
                        row, col = ev(p[1:comma]), ev(p[comma + 1:])
                    elif p[0][1] == 'INK':
                        here = p[1][1]
                    elif p[0][0] == 'str':
                        for c in p[0][1]:
                            self.cells[row, col] = (c, here)
                            col += 1
            k += 1

    def reach(self):
        """open[y][x]: a ball can come here without a jump."""
        self.open = [[0] * W for _ in range(H)]
        todo = [self.ball]
        while todo:
            x, y = todo.pop()
            if 0 <= x < W and 8 <= y < 160 and not self.open[y][x] and not self.bits[y][x]:
                self.open[y][x] = 1
                todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
