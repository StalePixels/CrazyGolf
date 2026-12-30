#!/usr/bin/env python3
"""Paints all pictures. usage: tools/art/scenes.py [--only-png]

It writes data/scenes.bin, with the title's scene and the eight holes, and src/scenes.h.
It also writes the PNGs of art/, for tools/masks.py. CG_ORIGINAL is the player's file.

data/scenes.bin: for each scene, 512 bytes of palette, then ten pages of Layer 2, each
packed by itself. At its end, a table: for each scene its palette, then its pages, as
an offset from the end of the file (4 bytes, negative) and a length (2 bytes). A page has
columns of 256 bytes. n below 128 is n + 1 bytes as they are. n from 128 is the next byte
n - 125 times. From 0xC0, n - 0xBD bytes from one column back.
"""
import os
import struct
import sys

import holes
import screens
from course import TOP
from paint import W, H, palette

# What the program itself paints with: indexes below 96.
RAMPS = [[(2, 1, 1)] * 8,                                                            # 0: dark letters on the card
         [(5, 0, 0)] * 8, [(1, 1, 5)] * 8, [(0, 3, 0)] * 8,
         [(7, 7, 7), (7, 7, 7), (7, 7, 4), (7, 7, 2), (7, 6, 0), (7, 5, 0), (7, 4, 0), (6, 3, 0)]]   # 4: gold
GAUGE = [(1, 5, 1), (3, 6, 1), (5, 7, 1), (7, 7, 0), (7, 6, 0), (7, 4, 0), (7, 2, 0), (7, 0, 0)]


def fixed():
    out = {n * 8 + k: c for n, r in enumerate(RAMPS) for k, c in enumerate(r)}
    out.update({64 + k: c for k, c in enumerate(GAUGE)})
    out.update({72 + k: tuple(min(7, v + 3) for v in c) for k, c in enumerate(GAUGE)})
    out[80], out[81], out[82] = (7, 7, 7), (5, 5, 6), (2, 2, 3)                      # a pebble
    out[83], out[84], out[85] = (0, 0, 2), (1, 1, 4), (3, 4, 7)                      # a box for a text
    out[86], out[87], out[88], out[89] = (6, 1, 6), (7, 7, 1), (1, 1, 5), (7, 7, 7)  # the tiles of the wipes
    return out


def entry(c):
    v = c[0] << 6 | c[1] << 3 | c[2]
    return bytes((v >> 1, v & 1))


def pack(page):
    out, k, plain = bytearray(), 0, bytearray()

    def flush():
        while plain:
            n = min(128, len(plain))
            out.append(n - 1)
            out.extend(plain[:n])
            del plain[:n]
    while k < len(page):
        end = min(len(page), (k | 255) + 1)             # a run ends with its column
        n = 1
        while k + n < end and page[k + n] == page[k] and n < 66:
            n += 1
        m = 0
        if k >= 256:
            while k + m < end and page[k + m] == page[k + m - 256] and m < 66:
                m += 1
        if m >= 3 and m >= n:
            flush()
            out.append(0xC0 + m - 3)
            k += m
        elif n >= 3:
            flush()
            out += bytes((128 + n - 3, page[k]))
            k += n
        else:
            plain.append(page[k])
            k += 1
            if not k & 255:
                flush()
    flush()
    return bytes(out)


def main():
    for d in ('title', 'things', 'loading'):
        os.makedirs(os.path.join(TOP, 'art', d), exist_ok=True)
    screens.things()
    scene, layer = screens.title_scene(), screens.title_layer()
    more = sorted(set(layer.values()) - {c for r in scene.px for c in r})      # the palette has the colours of both
    colours, index = palette(scene, {**fixed(), **{228 + k: c for k, c in enumerate(more)}})
    find = {c: n for n, c in enumerate(colours) if n >= 96 and n != 227}
    screens.save('title/screen', screens.palette_image((256, 192), lambda x, y: find[layer[x, y]] if (x, y) in layer else 227, colours))
    px = screens.loading()
    use = sorted({c for r in px for c in r})
    screens.save('loading/screen', screens.palette_image((256, 192), lambda x, y: use.index(px[y][x]), (use + [(0, 0, 0)] * 256)[:256]))
    if '--only-png' in sys.argv:
        return
    items = []
    for n in range(9):
        if n:
            colours, index = palette(holes.Painter(n).c, fixed())
        items.append(b''.join(map(entry, colours)))
        data = bytes(index[y][x] for x in range(W) for y in range(H))
        items += [pack(data[p * 8192:p * 8192 + 8192]) for p in range(10)]
    at = -sum(map(len, items)) - 6 * len(items)
    table = b''
    for i in items:
        table += struct.pack('<iH', at, len(i))
        at += len(i)
    with open(os.path.join(TOP, 'data', 'scenes.bin'), 'wb') as f:
        f.write(b''.join(items) + table)
    most = max(map(len, items))
    with open(os.path.join(TOP, 'src', 'scenes.h'), 'w') as f:
        f.write('/* Written by tools/art/scenes.py. */\n')
        f.write(f'#define SCENES        9\n#define SCENE_PARTS   11            /* a palette and ten pages */\n#define SCENE_LONGEST {most}\n')
    print(sum(map(len, items)), 'bytes, longest', most)


if __name__ == '__main__':
    main()
