"""The original in a 48K Spectrum. CG_ROM is the 48K ROM, CG_ORIGINAL the player's file."""
import ctypes as C, os, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD = HERE.parent.parent / 'build' / 'test'
KEYS = {}
for row, names in enumerate(['^ZXCV', 'ASDFG', 'QWERT', '12345', '09876', 'POIUY', '#LKJH', ' $MNB']):
    for bit, k in enumerate(names):             # ^ CAPS SHIFT, # ENTER, $ SYMBOL SHIFT
        KEYS[k] = (row, 1 << bit)
FRAME_T = 69888


def need(name):
    if not os.environ.get(name):
        sys.exit(f'{name} is not set: see test/README.md')
    return Path(os.environ[name])


def number(b):
    """A number of the ROM in 5 bytes."""
    if b[0] == 0:
        v = b[2] | b[3] << 8
        return v - 65536 if b[1] else v
    m = int.from_bytes(bytes(b[1:5]), 'big')
    return (-1 if m >> 31 else 1) * (m | 1 << 31) / 2 ** 32 * 2.0 ** (b[0] - 128)


class Registers(C.Structure):
    _fields_ = [(n, C.c_ubyte) for n in 'a f b c d e h l a2 f2 b2 c2 d2 e2 h2 l2'.split()] + \
               [(n, C.c_uint16) for n in ('ix', 'iy', 'sp', 'pc')]


class Original:
    def __init__(self, contended=True):
        BUILD.mkdir(parents=True, exist_ok=True)
        lib = BUILD / 'rig.so'
        src = [HERE / 'z80.c', HERE / 'rig.c']
        if not lib.exists() or lib.stat().st_mtime < max(p.stat().st_mtime for p in src):
            subprocess.run(['cc', '-O2', '-w', '-shared', '-fPIC', '-o', lib, *src], check=True)
        r = self.r = C.CDLL(str(lib))
        r.rig_mem.restype = C.POINTER(C.c_ubyte * 65536)
        r.rig_state.restype = C.POINTER(Registers)
        r.rig_time.restype = C.c_longlong
        r.rig_run.argtypes = [C.c_int, C.c_longlong]
        self.rom = need('CG_ROM').read_bytes()
        self.file = need('CG_ORIGINAL').read_bytes()
        r.rig_reset(self.rom)
        C.c_int.in_dll(r, 'z80_contended').value = contended
        self.m = r.rig_mem().contents
        self.keys = (C.c_ubyte * 8).in_dll(r, 'rig_keys')
        r.rig_run(-1, FRAME_T * 120)            # the ROM, to its copyright message
        self.load()

    def load(self):
        """The four files of the tape at their places, as LOAD leaves them."""
        f, m = self.file, self.m
        prog = 23755
        m[prog:prog + 13881] = list(f[70:70 + 13881])
        m[50000:50000 + 9270] = list(f[20925:20925 + 9270])
        m[65368:65368 + 168] = list(f[30226:30226 + 168])
        end = prog + 13881
        m[end:end + 5] = [0x80, 0x0D, 0x80, 0, 0]
        for a, v in ((23627, prog + 13125), (23641, end + 1), (23643, end + 1), (23649, end + 3), (23651, end + 3), (23653, end + 3), (23637, prog), (23639, prog - 1), (23645, end + 1), (23647, 0)):
            m[a], m[a + 1] = v & 255, v >> 8
        m[23693] = 9                            # PAPER 1, INK 1: line 10

    def start(self, line=25):
        """GO TO a line, typed."""
        for k in 'G' + str(line):
            self.tap(k)
        self.tap('#')

    def line(self):
        return self.word(23621), self.m[23623]

    def find(self, name):
        """The place of a simple number of BASIC, by its letters."""
        m, a = self.m, self.word(23627)
        while m[a] != 0x80:
            t, n = m[a] >> 5, chr((m[a] & 31) + 96)
            at = a + 1
            if t == 5:
                while True:
                    n += chr(m[at] & 127)
                    at += 1
                    if m[at - 1] & 128:
                        break
            if t in (3, 5, 7):
                if n == name:
                    return at
                a = at + (18 if t == 7 else 5)
            else:
                a += 3 + self.word(a + 1)
        raise KeyError(name)

    def var(self, name):
        at = self.find(name)
        return number(self.m[at:at + 5])

    def set(self, name, v):
        at = self.find(name)
        self.m[at:at + 5] = [0, 0, v & 255, v >> 8, 0]

    def press(self, names=''):
        for n in range(8):
            self.keys[n] = 0
        for k in names:
            row, bit = KEYS[k]
            self.keys[row] |= bit

    def run(self, frames, stop=-1):
        return self.r.rig_run(stop, int(frames * FRAME_T))

    def tap(self, k, down=5, up=5):
        self.press(k); self.run(down); self.press(); self.run(up)

    def word(self, a):
        return self.m[a] | self.m[a + 1] << 8

    def value(self, name):
        return C.c_int.in_dll(self.r, name)

    def image(self):
        from PIL import Image
        im = Image.new('RGB', (256, 192))
        px, m = im.load(), self.m
        for y in range(192):
            row = 0x4000 | (y & 0xC0) << 5 | (y & 7) << 8 | (y & 0x38) << 2
            for x in range(256):
                a = m[0x5800 + (y >> 3) * 32 + (x >> 3)]
                c = a & 7 if m[row + (x >> 3)] >> (7 - (x & 7)) & 1 else a >> 3 & 7
                v = 255 if a & 64 else 205
                px[x, y] = (v * (c >> 1 & 1), v * (c >> 2 & 1), v * (c & 1))
        return im
