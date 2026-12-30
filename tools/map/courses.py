#!/usr/bin/env python3
"""Writes src/rules/course_table.h: what the BASIC lines of the original draw, play and set,
as codes with the places of their numbers and texts in the player's file. The table has no
number and no text of the original.

usage: tools/map/courses.py, with CG_ORIGINAL and CG_ROM set as in test/README.md

A curve is different. The ROM works out the lines of an arc or a circle with sines and
tangents. This program runs them in the ROM, and the table has those lines.
"""
import os
import sys

TOP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(TOP, 'test', 'spectrum'), os.path.dirname(os.path.abspath(__file__))]
from basic import DATA_AT, PROGRAM, lines

OPS = 'END PLOT DRAW CURVE PRINT SET FOR NEXT BEEP PAUSE SAY OVER'.split()
EXPR = 'NUM VAR ADD SUB MUL DIV NEG RND'.split()
VARS = 'q z v r n x y m1 n1 w'.split()
HOLE_LINES = [(1000, 1060), (1500, 1580), (2000, 2070), (2500, 2520), (3000, 3090), (3500, 3580), (4000, 4090), (4500, 4680)]


def rom_curves():
    """{(line, statement): [[(x, y), (dx, dy), ...], ...]}: the lines of each curve, for each
    time that the statement runs."""
    from original import Original
    o = Original()
    out = {}
    for hole, (first, last) in enumerate(HOLE_LINES):
        o.start(25)
        while o.line()[0] != 680:
            o.run(.05)
        o.press('A')
        while o.line()[0] != 720:
            o.run(.05)
        o.press()
        for k in range(hole):
            while o.line()[0] != 330:
                o.run(.05)
            o.press(' ')
            while o.line()[0] != 200:
                o.run(.05)
            o.press()
        while o.line()[0] != 330:
            if o.r.rig_run(0x24BA, 700) and first <= o.line()[0] <= last:
                z = o.r.rig_state().contents
                at = o.line()
                sign = lambda v: v - 256 if v > 127 else v
                x, y = o.m[23677], o.m[23678]
                step = (z.c * sign(z.e), z.b * sign(z.d))
                runs = out.setdefault(at, [])
                last_at, end = getattr(o, 'curve', (None, None)), None
                if last_at[0] == at and last_at[1] == (x, y):
                    runs[-1].append(step)
                else:
                    runs.append([(x, y), step])
                o.curve = (at, (x + step[0], y + step[1]))
                o.r.rig_run(-1, 40)
        o = Original()
    return out


class Compiler:
    def __init__(self, program, curves):
        self.lines, self.curves = lines(program), curves
        self.phrases = [(n, k) for n in sorted(self.lines) for k, s in enumerate(self.lines[n])
                        if any(i[1] == 's$' for i in s)]

    def expr(self, items):
        """One expression to codes, last operand first out. + and - come after * and /."""
        self.items = items
        out = self.sum()
        assert not self.items, self.items
        return out + ['END']

    def sum(self):
        out = self.product()
        while self.items and self.items[0][1] in '+-':
            op = self.items.pop(0)[1]
            out += self.product() + ['ADD' if op == '+' else 'SUB']
        return out

    def product(self):
        out = self.value()
        while self.items and self.items[0][1] in ('*', '/'):
            op = self.items.pop(0)[1]
            out += self.value() + ['MUL' if op == '*' else 'DIV']
        return out

    def value(self):
        kind, v, at = self.items.pop(0)
        if v == '-':
            return self.value() + ['NEG']
        if v == '(':
            out = self.sum()
            assert self.items.pop(0)[1] == ')'
            return out
        if v == 'RND':
            return ['RND']
        if kind == 'num':
            return ['NUM', DATA_AT + at]
        return ['VAR', VARS.index(v)]

    @staticmethod
    def split(items, sign=','):
        out, depth = [[]], 0
        for i in items:
            depth += (i[1] == '(') - (i[1] == ')')
            if i[1] == sign and not depth:
                out.append([])
            else:
                out[-1].append(i)
        return [p for p in out if p]

    def statement(self, n, k):
        s = self.lines[n][k]
        word, rest = s[0][1], s[1:]
        if word in ('INK', 'PAPER', 'RETURN', 'RESTORE', 'BORDER', 'POKE', 'DATA', 'READ', 'IF', 'GOTO', 'GOSUB'):
            return []
        if word == 'OVER':
            return ['OVER'] + self.expr(rest)
        over = []
        while rest and rest[0][1] in ('INK', 'PAPER', 'OVER') and word != 'PRINT':     # colours that only this one has
            if rest[0][1] == 'OVER':
                over = [1]
            rest = rest[3:]
        if word in ('PLOT', 'DRAW', 'CIRCLE'):
            p = self.split(rest)
            if len(p) == 3:                             # an arc, or a circle
                runs = self.curves[n, k + 1]
                assert len(runs) == 1 or len(runs) == 2
                out = []
                for r in range(2):
                    # one more is for the pass of the loop with q = 1
                    lines_ = runs[r % len(runs)]
                    out += lines_[0] if word == 'CIRCLE' else (255, 255)
                    out += [len(lines_) - 1] + [v & 255 for d in lines_[1:] for v in d]
                return ['CURVE', ('LEN', out)]
            out = [word] + self.expr(p[0]) + self.expr(p[1])
            if over:
                one = next(i for i in s if i[1] == 'OVER')
                at = s[s.index(one) + 1]
                zero = [i for st in self.lines[480] for i in st if i[0] == 'num' and i[1] == 0][0]
                out = ['OVER', 'NUM', DATA_AT + at[2], 'END'] + out + ['OVER', 'NUM', DATA_AT + zero[2], 'END']
            return out
        if word == 'PRINT':
            out, at = [], None
            for part in self.split(rest, ';'):
                if part[0][1] in ('INK', 'PAPER'):
                    continue
                if part[0][1] == 'AT':
                    at = [self.expr(e) for e in self.split(part[1:])]
                else:
                    assert part[0][0] == 'str' and len(part) == 1, (n, part)
                    out += ['PRINT'] + at[0] + at[1] + ['WORD', DATA_AT + part[0][2], len(part[0][1])]
            return out
        if word == 'LET':
            if rest[0][1] == 's$':
                return ['SAY', self.phrases.index((n, k))]
            return ['SET', VARS.index(rest[0][1])] + self.expr(rest[2:])
        if word == 'FOR':
            words = [i[1] for i in rest]
            a, b = words.index('TO'), words.index('STEP') if 'STEP' in words else len(rest)
            step = self.expr(rest[b + 1:]) if b < len(rest) else ['END']        # nothing: 1
            return ['FOR', VARS.index(rest[0][1])] + self.expr(rest[2:a]) + self.expr(rest[a + 1:b]) + step
        if word == 'NEXT':
            return ['NEXT']
        if word == 'BEEP':
            p = self.split(rest)
            return ['BEEP'] + self.expr(p[0]) + self.expr(p[1])
        if word == 'PAUSE':
            return ['PAUSE'] + self.expr(rest)
        raise SystemExit(f'line {n}: {word}')

    def part(self, first, last, words=None):
        out = []
        for n in sorted(self.lines):
            if first <= n <= last:
                for k, s in enumerate(self.lines[n]):
                    if words and s[0][1] not in words:
                        continue
                    out += self.statement(n, k)
        return out + ['STOP']

    def jingle(self):
        """Line 480: the tones around the loop, and the loop with the numbers of DATA."""
        s = self.lines[480]
        data = [i for st in s if st[0][1] == 'DATA' for i in st[1:] if i[0] == 'num']
        out, inside = [], None
        for k, st in enumerate(s):
            if st[0][1] == 'FOR':
                inside = []
            elif st[0][1] == 'NEXT':
                for d in data:
                    for b in inside:
                        out += ['BEEP'] + self.expr(self.split(b[1:])[0]) + ['NUM', DATA_AT + d[2], 'END']
                inside = None
            elif st[0][1] == 'BEEP':
                if inside is None:
                    out += self.statement(480, k)
                else:
                    inside.append(st)
        return out + ['STOP']


def encode(codes):
    out, k = [], 0
    while k < len(codes):
        c = codes[k]
        k += 1
        if isinstance(c, tuple):
            out += c[1]
        elif c == 'STOP':
            out.append(0)
        elif c == 'END':
            out.append(0)
        elif c == 'WORD':
            out += [codes[k] & 255, codes[k] >> 8, codes[k + 1]]
            k += 2
        elif isinstance(c, int):
            out.append(c)
        elif c in EXPR:
            out.append(EXPR.index(c) + 1)
            if c == 'NUM':
                out += [codes[k] & 255, codes[k] >> 8]
                k += 1
            elif c == 'VAR':
                out.append(codes[k])
                k += 1
        else:
            out.append(OPS.index(c))
    return out


def main():
    with open(os.environ.get('CG_ORIGINAL') or sys.exit('CG_ORIGINAL is not set: see test/README.md'), 'rb') as f:
        program = f.read()[DATA_AT:DATA_AT + PROGRAM]
    c = Compiler(program, rom_curves())
    parts = [('FRAME', c.part(210, 230) + [])]
    frame = c.part(260, 260)
    parts[0] = ('FRAME', parts[0][1][:-1] + frame)
    parts += [(f'HOLE_{k + 1}', c.part(*r)) for k, r in enumerate(HOLE_LINES)]
    parts += [('SHOT', c.part(398, 398)), ('SKIP', c.part(352, 352, ['BEEP'])), ('HOLED', c.jingle()), ('READY', c.part(530, 530, ['BEEP']))]
    # line 352 has its tones after THEN
    s = c.lines[352]
    body, at = [], []
    for name, codes in parts:
        at.append(len(body))
        body += encode(codes)
    texts = []
    for n, k in c.phrases:
        i = next(i for i in c.lines[n][k] if i[0] == 'str')
        texts.append((n, i[2] + DATA_AT, len(i[1])))
    with open(os.path.join(TOP, 'src', 'rules', 'course_table.h'), 'w') as f:
        w = f.write
        w('/* Written by tools/map/courses.py. The numbers are codes and places in the player\'s file. */\n')
        w('enum { ' + ', '.join('DO_' + o for o in OPS) + ' };\n')
        w('enum { X_END, ' + ', '.join('X_' + o for o in EXPR) + ' };\n')
        w('enum { ' + ', '.join('V_' + v.upper() for v in VARS) + ', COURSE_VARS };\n\n')
        w('static const uint16_t course_at_room[] = { ' + ', '.join(map(str, at)) + ' };\n\n')
        w('static const uint8_t course_code_room[] = {\n')
        for k in range(0, len(body), 20):
            w('    ' + ', '.join(map(str, body[k:k + 20])) + ',\n')
        w('};\n')
    with open(os.path.join(TOP, 'src', 'phrases.h'), 'w') as f:
        w = f.write
        w('/* Written by tools/map/courses.py. SAY_n is the phrase of line n of the original. */\nenum {\n')
        for n, at_, length in texts:
            w(f'    SAY_{n},\n')
        w('    PHRASES\n};\n')
        w(f'#define PHRASE_LONGEST {max(t[2] for t in texts)}\n')
    with open(os.path.join(TOP, 'src', 'voice', 'phrase_table.h'), 'w') as f:
        w = f.write
        w('/* Written by tools/map/courses.py. Where each phrase is in the player\'s file, and its letters. */\n')
        w('typedef struct {\n    uint16_t at;\n    uint8_t length;\n} phrase_t;\nstatic const phrase_t phrase_table_room[] = {\n')
        for n, at_, length in texts:
            w(f'    {{ {at_}, {length} }},\n')
        w('};\n')
    print(len(body), 'bytes,', len(texts), 'phrases')


if __name__ == '__main__':
    main()
