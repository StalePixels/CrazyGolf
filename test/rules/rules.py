"""src/rules as a library of this computer."""
import ctypes as C, os, subprocess, sys
from pathlib import Path

TOP = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(TOP / 'test' / 'spectrum'))
from original import Original, need

TYPES = dict(ball_x=C.c_int16, ball_y=C.c_int16, cup_col=C.c_uint8, cup_row=C.c_uint8, par=C.c_uint8, club=C.c_uint8,
             hole=C.c_uint8, range=C.c_int32, total=C.c_uint16, strokes=C.c_uint16, seed=C.c_uint16, step_x=C.c_int8,
             step_y=C.c_int8, steps_left=C.c_int16, rules_arg=C.c_uint8, dots=C.c_uint8, beeps=C.c_int, tone_half=C.c_uint16)


class Rules:
    def __init__(self):
        out = TOP / 'build' / 'test' / f'rules{os.getpid()}.so'
        out.parent.mkdir(parents=True, exist_ok=True)
        src = [TOP / 'src/rules' / n for n in ('state.c', 'course.c', 'shot.c')] + [TOP / 'src/tone.c'] + [TOP / 'test/rules/host.c']
        subprocess.run(['cc', '-O1', '-Wall', '-Wno-parentheses', '-Wno-unused-const-variable', '-shared', '-fPIC', f'-I{TOP}/src', '-o', out, *src], check=True)
        self.__dict__['lib'] = l = C.CDLL(str(out))
        out.unlink()
        l.host_tape(need('CG_ORIGINAL').read_bytes())
        l.shot_step.restype = C.c_void_p
        l.course_pixels.restype = C.POINTER(C.c_ubyte * 6144)
        l.rules_start()

    def __getattr__(self, n):
        return TYPES[n].in_dll(self.lib, n).value

    def __setattr__(self, n, v):
        TYPES[n].in_dll(self.lib, n).value = v

    def pixels(self):
        return bytes(self.lib.course_pixels().contents)


def screen(m):
    """The pixels of a Spectrum in rows from the top."""
    rows = [0x4000 | (y & 0xC0) << 5 | (y & 7) << 8 | (y & 0x38) << 2 for y in range(192)]
    return b''.join(bytes(m[a:a + 32]) for a in rows)


def until(o, line, limit=4000):
    for k in range(limit * 20):
        o.run(.05)
        if o.line()[0] == line:
            return
    raise SystemExit(f'the original did not come to line {line}')


def game(hole):
    """The original at the start of a hole, before its first number of RND, with the seed."""
    o = Original()
    o.start(25)
    until(o, 680)
    o.press('A')
    until(o, 720)
    o.press()
    for h in range(1, hole):
        until(o, 330)
        o.press(' ')
        until(o, 200)
        o.press()
    until(o, 240)
    return o, o.word(23670)
