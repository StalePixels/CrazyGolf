#!/usr/bin/env python3
"""Decodes every item of map.json from the player's file to build/map/items, and lists the
bytes that are in no item. usage: tools/map/check.py. CG_ORIGINAL is the player's file."""
import json
import os
import sys
import zlib

from basic import lines, number, DATA_AT, PROGRAM

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '..', 'build', 'map', 'items')


def grey(name, w, h, rows):
    from PIL import Image
    im = Image.new('L', (w, h))
    im.putdata([v * 255 for r in rows for v in r])
    im.save(os.path.join(OUT, name.replace('/', '_') + '.png'))


def main():
    with open(os.environ.get('CG_ORIGINAL') or sys.exit('CG_ORIGINAL is not set: see test/README.md'), 'rb') as f:
        data = f.read()
    if zlib.crc32(data) != 0xEF3A7332:
        sys.exit('this is not the right file')
    with open(os.path.join(HERE, 'map.json')) as f:
        items = json.load(f)
    os.makedirs(OUT, exist_ok=True)
    program = lines(data[DATA_AT:DATA_AT + PROGRAM])
    seen = bytearray(len(data))
    bad = 0

    def wrong(i, text):
        nonlocal bad
        bad += 1
        print(f'{i["id"]}: {text}')
    for i in items:
        p = i['pieces'][0]
        at, n = p['offset'], p['length']
        if at + n > len(data):
            wrong(i, 'is outside the file')
            continue
        if any(seen[at:at + n]):
            wrong(i, 'has bytes of another item')
        seen[at:at + n] = b'\1' * n
        d = data[at:at + n]
        kind = i['kind']
        if kind == 'screen':
            grey(i['id'], 256, 192, [[d[(y & 192) << 5 | (y & 7) << 8 | (y & 56) << 2 | x >> 3] >> (7 - (x & 7)) & 1 for x in range(256)] for y in range(192)])
        elif kind == 'font':
            if n != i['count'] * 8:
                wrong(i, 'has another length than its letters')
            grey(i['id'], n, 8, [[d[x // 8 * 8 + y] >> (7 - x % 8) & 1 for x in range(n)] for y in range(8)])
        elif kind == 'basic':
            first, last = i['lines']
            if d[0] << 8 | d[1] != first and d[0] << 8 | d[1] < first:
                wrong(i, 'does not start with its first line')
            if n and data[at + n - 1] != 13:
                wrong(i, 'does not end with a line')
            with open(os.path.join(OUT, i['id'].replace('/', '_') + '.txt'), 'w') as f:
                for k in sorted(program):
                    if first <= k <= last:
                        f.write(f'{k} ' + ' : '.join(' '.join(str(t[1]) for t in s) for s in program[k]) + '\n')
        elif kind == 'array':
            count = d[4] | d[5] << 8
            if n != 6 + count * 5:
                wrong(i, 'is not an array of this length')
            with open(os.path.join(OUT, i['id'].replace('/', '_') + '.txt'), 'w') as f:
                f.write(' '.join(str(number(d[6 + k * 5:11 + k * 5])) for k in range(count)) + '\n')
        elif kind == 'unused' and any(d):
            print(f'{i["id"]}: {sum(map(bool, d))} bytes are not 0, and nothing uses them')
        elif kind == 'header':
            x = 0
            for v in d:
                x ^= v
            if x:
                wrong(i, 'has a wrong checksum')
    gaps, k = [], 0
    while k < len(data):
        if not seen[k]:
            start = k
            while k < len(data) and not seen[k]:
                k += 1
            gaps.append((start, k - start))
        k += 1
    print(f'{len(items)} items, {bad} wrong. In no item: {gaps or "nothing"}')
    sys.exit(bool(bad or gaps))


if __name__ == '__main__':
    main()
