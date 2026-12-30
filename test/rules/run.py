#!/usr/bin/env python3
"""Compares src/rules with the original in a 48K Spectrum.

usage: test/rules/run.py courses
       test/rules/run.py sounds
       test/rules/run.py shots N [HOLE ...]

courses: the pixels of each hole. sounds: each tone. shots: N shots on each hole, or until the ball is in, with the
place and the way of the ball after each step."""
import ctypes as C
import random
import sys
from rules import *

r = Rules()


def courses():
    bad = 0
    for hole in range(1, 9):
        o, seed = game(hole)
        until(o, 330)
        for r.hole in range(1, hole):                   # a hole can keep the par of the last one
            r.lib.course_draw()
        r.hole, r.seed, r.total, r.strokes = hole, seed, int(o.var('to')), 0
        r.lib.course_draw()
        a, b = bytearray(screen(o.m)), bytearray(r.pixels())
        wrong = [(k % 32 * 8, k // 32) for k in range(6144) if a[k] != b[k]]
        same = (r.ball_x, r.ball_y, r.cup_col, r.cup_row, r.par) == tuple(o.var(n) for n in ('x', 'y', 'm1', 'n1', 'w'))
        near = abs(r.range / 65536 - o.var('range')) < .001
        print(f'hole {hole}: {len(wrong)} bytes differ {wrong[:6]}, places {"same" if same else "DIFFER"}, range {"same" if near else "DIFFERS"}')
        bad += len(wrong) + (not same) + (not near)
    return bad


def shots(n, holes):
    bad = steps = holed = bounced = lost = 0
    for hole in holes:
        rand = random.Random(hole)
        o, seed = game(hole)
        until(o, 330)
        for r.hole in range(1, hole):                   # a hole can keep the par of the last one
            r.lib.course_draw()
        r.hole, r.seed, r.total, r.strokes = hole, seed, int(o.var('to')), 0
        r.lib.course_draw()
        for k in range(n):
            # a new club and range, as the keys would leave them
            for _ in range(rand.randrange(16)):
                r.rules_arg = 1
                r.lib.club_turn()
            size = rand.randrange(77, 251)
            r.range = size << 16
            old = o.var('ro')
            o.set('ro', r.club)
            o.set('range', size)
            clear_arrow(o, old)
            until(o, 325)                               # the new arrow is there
            until(o, 330)
            o.press('0')
            until(o, 390)
            o.press()
            r.seed = o.word(23670)
            r.lib.shot_start()
            while True:
                if r.steps_left <= 0:
                    until(o, 330)
                    r.lib.shot_end()
                    break
                what = r.lib.shot_step() or 0
                steps += 1
                bounced += what in (1, 2, 3)
                # NEXT q is line 440, and a hole goes to 480
                for wait in range(12000):
                    if o.line()[0] in (440, 480):
                        break
                    o.r.rig_run(-1, 200)
                else:
                    if what != 8:
                        print(f'hole {hole} shot {k}: the original stopped, and here {what} at {r.ball_x}, {r.ball_y}')
                        return bad + 1
                    lost += 1
                    break
                a = tuple(o.var(v) for v in 'xyab')
                b = (r.ball_x, r.ball_y, r.step_x, r.step_y)
                if a != b or (what == 4) != (o.line()[0] == 480):
                    print(f'hole {hole} shot {k}: original {a}, here {b}, {what}')
                    return bad + 1
                if what == 4:
                    break
                while o.line()[0] == 440:
                    o.r.rig_run(-1, 200)
            if what in (4, 8):                          # the original has crashed after a lost ball
                holed += what == 4
                break
            p, q = screen(o.m), r.pixels()
            if p[160:] != q[160:]:
                print(f'hole {hole} shot {k}: the pixels differ', [(c % 32, c // 32, p[c], q[c]) for c in range(160, 6144) if p[c] != q[c]][:6], r.ball_x, r.ball_y)
                bad += 1
                break
    print(f'{steps} steps, {bounced} bounces, {holed} in the hole, {lost} lost: {bad} differ')
    return bad


def clear_arrow(o, club):
    """Takes the arrow of the club away, and lets the original put the new one."""
    a = [23755 - 70 + p + (club - 1) * 5 + 2 for p in (13554, 13640)]
    row, col = o.m[a[0]], o.m[a[1]]
    for y in range(8):
        o.m[0x4000 + (row << 5) + col + (y << 8)] = 0


def sounds():
    """The changes of the speaker in each sound: how many, and how far apart."""
    bad = 0

    def ours(part):
        r.beeps, r.rules_arg = 0, part
        r.lib.course_sound()
        times = (C.c_int32 * 64).in_dll(r.lib, 'beep_time')
        pitches = (C.c_int8 * 64).in_dll(r.lib, 'beep_pitch')
        return [tone(times[k], pitches[k]) for k in range(r.beeps)]

    def tone(time, pitch):
        r.lib.tone_of.argtypes = [C.c_int32, C.c_int8]
        n = r.lib.tone_of(time, pitch)
        return n * 2, r.tone_half

    def theirs(o):
        n = o.value('rig_edges').value
        e = (C.c_longlong * (1 << 20)).in_dll(o.r, 'rig_edge')[:n]
        out, start = [], 0
        for k in range(1, n + 1):
            if k == n or e[k] - e[k - 1] > 45000:       # the pause between two sounds
                out.append((k - start, (e[k - 1] - e[start]) / max(1, k - 1 - start)))
                start = k
        return out

    def compare(name, a, b):
        ok = len(a) == len(b) and all(p[0] == q[0] and abs(p[1] - q[1]) < 2 + q[1] * .02 for p, q in zip(a, b))
        print(f'{name}: {"same" if ok else "DIFFERS"}, {len(b)} tones' + ('' if ok else f'\n  here {a}\n  original {[(n, round(t)) for n, t in b]}'))
        return not ok

    o, _ = game(1)
    until(o, 530)
    o.value('rig_edges').value = 0
    until(o, 330)
    bad += compare('ready', ours(12), theirs(o))
    o.value('rig_edges').value = 0
    o.press('0')
    until(o, 400)
    o.press()
    bad += compare('shot', ours(9), theirs(o))
    until(o, 330)
    o.value('rig_edges').value = 0
    o.press(' ')
    until(o, 500)
    o.press()
    bad += compare('skip', ours(10), theirs(o))
    # hole 1: from below the hole, straight up
    o, _ = game(1)
    until(o, 330)
    old = o.var('ro')
    for n, v in (('x', 235), ('y', 90), ('ro', 9), ('range', 120)):
        o.set(n, v)
    clear_arrow(o, old)
    o.press('0')
    until(o, 400)
    o.press()
    until(o, 480)
    o.value('rig_edges').value = 0
    until(o, 7100)
    bad += compare('in the hole', ours(11), theirs(o))
    # to the left, against the wall at x = 180
    o, _ = game(1)
    until(o, 330)
    for n, v in (('x', 200), ('y', 90), ('ro', 5), ('range', 90)):
        o.set(n, v)
    o.press('0')
    until(o, 400)
    o.press()
    o.value('rig_edges').value = 0
    until(o, 330)
    bad += compare('wall', [tone(197, 2)], theirs(o))
    return bad


args = sys.argv[1:]
if args[:1] == ['courses']:
    sys.exit(bool(courses()))
if args[:1] == ['sounds']:
    sys.exit(bool(sounds()))
if args[:1] == ['shots'] and len(args) > 1:
    sys.exit(bool(shots(int(args[1]), [int(a) for a in args[2:]] or range(1, 9))))
sys.exit(__doc__)
