#!/usr/bin/env python3
"""Looks for the original in what other people get: the NEX, and each file that git would
take. CG_ORIGINAL is the player's file. usage: test/leaks.py [NEX]

It takes all items of tools/map/map.json, in runs of 12 bytes, as they are and inverted. Bytes
with little in them, such as rows of zeros, prove nothing and are left out."""
import json
import os
import subprocess
import sys

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = 12


def main():
    path = os.environ.get('CG_ORIGINAL') or sys.exit('CG_ORIGINAL is not set: see test/README.md')
    with open(path, 'rb') as f:
        data = f.read()
    with open(os.path.join(TOP, 'tools', 'map', 'map.json')) as f:
        items = json.load(f)
    runs = {RUN: {}}
    for it in items:
        if it['kind'] in ('container', 'header', 'unused'):
            continue
        p = it['pieces'][0]
        d = data[p['offset']:p['offset'] + p['length']]
        size = RUN
        for k in range(len(d) - size + 1):
            r = d[k:k + size]
            if len(set(r)) >= 6:
                runs[size].setdefault(r, it['id'])
                runs[size].setdefault(bytes(255 - b for b in r), it['id'] + ', inverted')
    nex = sys.argv[1] if len(sys.argv) > 1 else os.path.join(TOP, 'build', 'release', 'CrazyGolf.nex')
    files = subprocess.run(['git', 'ls-files', '-co', '--exclude-standard'], cwd=TOP, capture_output=True, text=True, check=True).stdout.splitlines()
    files = [os.path.join(TOP, f) for f in files if os.path.isfile(os.path.join(TOP, f))]
    if os.path.exists(nex):
        files.append(nex)
    else:
        print('no NEX')
    found = 0
    for name in files:
        with open(name, 'rb') as f:
            d = f.read()
        hits = {}
        for size, those in runs.items():
            for k in range(len(d) - size + 1):
                i = those.get(d[k:k + size])
                if i:
                    hits.setdefault(i, k)
        for i, k in hits.items():
            print(f'{os.path.relpath(name, TOP)} at {k}: {i}')
        found += len(hits)
    print(f'{len(files)} files, {sum(map(len, runs.values()))} runs of the original: {found} found')
    sys.exit(bool(found))


if __name__ == '__main__':
    main()
