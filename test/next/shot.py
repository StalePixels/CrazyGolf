#!/usr/bin/env python3
"""Compares a shot of the NEX with the rules on this computer: test/next/run.py makes the
output for steps/shot.steps first. The place at each tick must go through the same steps."""
import sys
from pathlib import Path

TOP = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(TOP / 'test' / 'rules'))
from rules import Rules

rows = [l.split() for l in open(TOP / 'build/test/next/shot/out.txt')]
word = lambda h: int.from_bytes(bytes.fromhex(h), 'little')
v = {}
for r in rows:
    if r[0] == 'S':
        v.setdefault(r[2], []).append(word(r[3]))
log, now, tick = [], {}, 0
for r in rows:
    if r[0] == 'L':
        now[r[2]] = word(r[3])
        tick += r[2] == 'ball_y'
        if r[2] == 'ball_y' and (not log or log[-1][1:] != (now['ball_x'], now['ball_y'])):
            log.append((tick, now['ball_x'], now['ball_y']))
r = Rules()
r.hole = 1
r.lib.course_draw()
start = r.ball_x, r.ball_y
for _ in range(v['club'][0] - 1):
    r.rules_arg = 1
    r.lib.club_turn()
r.range, r.seed = v['range'][0], v['seed'][0]
r.lib.shot_start()
want = [start]
while r.steps_left > 0:
    r.lib.shot_step()
    want.append((r.ball_x, r.ball_y))
got = [l[1:] for l in log]
print('steps', len(want) - 1, 'the same' if got == want else f'DIFFER {got[:8]} {want[:8]}')
print('ticks for each step', round((log[-1][0] - log[1][0]) / (len(log) - 2), 2))
late = v['ticks_late']
print('late ticks in the shot', late[1] - late[0])
sys.exit(got != want or late[0] != late[1])
