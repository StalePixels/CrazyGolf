#!/usr/bin/env python3
"""Compares the voice of the NEX with the same C on this computer: test/next/run.py makes the
output for steps/voice.steps first, with CG_VOICE=1. The NEX has the assembly loops."""
import sys
from pathlib import Path

TOP = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(TOP / 'test' / 'speech'))
from speech import Voice, phrases

got = b''.join(bytes.fromhex(l.split()[1]) for l in open(TOP / 'build/test/next/voice/out.txt') if l.startswith('V '))
got = [b - 256 if b > 127 else b for b in got]
voice, texts = Voice(), phrases()
said = {n: voice.say(t)[0] for n, t in texts.items()}
at, order, bad = 0, [], False
while at < len(got):
    def same(n):
        return next((k for k, (a, b) in enumerate(zip(got[at:], said[n])) if a != b), min(len(said[n]), len(got) - at))
    n = max(said, key=same)
    k = same(n)
    order.append(n)
    if k < len(said[n]) and at + k < len(got):
        print(f'line {n}: sample {k} of {len(said[n])} differs')
        bad = True
        break
    at += len(said[n])
print(len(got), 'samples. Lines:', *order)
sys.exit(bad or len(order) < 5)
