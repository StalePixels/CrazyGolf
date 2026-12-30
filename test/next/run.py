#!/usr/bin/env python3
"""Runs the NEX on NextZXOS in MAME, with pinesy-harness.

usage: test/next/run.py [--debug] STEPS SECONDS
       test/next/run.py missing

STEPS is a file of lines for drive.lua. CG_ORIGINAL is the player's file, PINESY_HARNESS
the folder of pinesy-harness, and CG_IMAGES a folder for the SD card images. The output
goes to build/test/next/NAME, where NAME is that of the file. CG_MAME can have more options
for MAME. The status is 0 when all
steps were done.
"""
import os
import subprocess
import sys

TOP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def setting(name):
    return os.environ.get(name) or sys.exit(f'{name} is not set: see test/README.md')


def missing(build):
    """The start with no original on the card. It uses the network, so it runs at real
    speed. With WiFi the program gets the file and goes on, and the pictures show it."""
    out = os.path.join(TOP, 'build', 'test', 'next', 'missing')
    os.makedirs(out, exist_ok=True)
    scenario = os.path.join(out, 'missing.scn')
    with open(scenario, 'w') as f:
        f.write('put $CG_NEX /cg/CrazyGolf.nex\nautostart CD "/cg"\nautostart .nexload CrazyGolf.nex\n'
                'seconds 40\nsnap 9 10 12 14 18 24 30 39\ntimeout 100\n')
    env = dict(os.environ, CG_NEX=f'{TOP}/build/{build}/CrazyGolf.nex', PINESY_HARNESS_RUNS=os.path.join(out, 'runs'),
               PINESY_HARNESS_IMAGES=os.path.join(setting('CG_IMAGES'), 'missing'))
    return subprocess.run([sys.executable, os.path.join(setting('PINESY_HARNESS'), 'run.py'), scenario], env=env, capture_output=True, text=True).returncode


def run(steps, seconds, build='release'):
    steps = os.path.abspath(steps)
    name = os.path.splitext(os.path.basename(steps))[0]
    out = os.path.join(TOP, 'build', 'test', 'next', name)
    os.makedirs(out, exist_ok=True)
    scenario = os.path.join(out, name + '.scn')
    with open(scenario, 'w') as f:
        f.write('put $CG_NEX /cg/CrazyGolf.nex\nput $CG_TAPE /cg/TAPE.TZX\nautostart CD "/cg"\n'
                'autostart MOVE "TAPE.TZX" TO "Crazy Golf.tzx"\nautostart .nexload CrazyGolf.nex\n'
                f'no-network\nmame -nothrottle {os.environ.get("CG_MAME", "")}\nseconds {seconds}\ntimeout 110\n')
    log = os.path.join(out, 'out.txt')
    open(log, 'w').close()
    env = dict(os.environ, CG_NEX=f'{TOP}/build/{build}/CrazyGolf.nex', CG_TAPE=setting('CG_ORIGINAL'),
               CG_MAP=os.path.join(TOP, 'build', build, 'tmp', 'CrazyGolf.map'), CG_OUT=log, CG_STEPS=steps,
               PINESY_HARNESS_PROBE=os.path.join(TOP, 'test', 'next', 'drive.lua'), PINESY_HARNESS_RUNS=os.path.join(out, 'runs'),
               PINESY_HARNESS_IMAGES=os.path.join(setting('CG_IMAGES'), name))
    r = subprocess.run([sys.executable, os.path.join(setting('PINESY_HARNESS'), 'run.py'), scenario], env=env, capture_output=True, text=True)
    with open(os.path.join(out, 'harness.txt'), 'w') as f:
        f.write(r.stdout + r.stderr)
    with open(log) as f:
        return f.read()


if __name__ == '__main__':
    args = sys.argv[1:]
    build = 'debug' if '--debug' in args else 'release'
    args = [a for a in args if a != '--debug']
    if args[0] == 'missing':
        sys.exit(missing(build))
    text = run(args[0], args[1], build)
    print(text, end='')
    done = 'PASS' in text.split()
    print('passed' if done else 'FAILED')
    sys.exit(not done)
