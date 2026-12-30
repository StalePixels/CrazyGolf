"""The framework's speech folder as a library of this computer. Its assembly routines have
their C form in a comment, and this takes that."""
import ctypes as C, os, re, subprocess, sys
from pathlib import Path

TOP = Path(__file__).resolve().parent.parent.parent
LIB = TOP / 'lib' / 'gitinit2gameshit' / 'src'
OUT = TOP / 'build' / 'test' / 'speech'
RATE = 15625

MEM_H = '''#include <stdint.h>
extern uint8_t host_mem[65536];
#define SP_PTR(a) (host_mem + (uint16_t)(a))
int8_t sp_mmu_slot_map(uint8_t slot, uint8_t page);
uint8_t sp_mmu_slot_get(uint8_t slot);
'''
HOST_C = '''#include <string.h>
#include "mem/mem.h"
uint8_t host_mem[65536], host_tables[32768];
static uint8_t slots[8] = { 255, 255, 10, 11, 4, 5, 0, 1 };
int8_t sp_mmu_slot_map(uint8_t slot, uint8_t page)
{
    if (slots[slot] != page && page >= 100 && page < 104)
        memcpy(host_mem + slot * 8192, host_tables + (page - 100) * 8192, 8192);
    slots[slot] = page;
    return 0;
}
uint8_t sp_mmu_slot_get(uint8_t slot) { return slots[slot]; }
'''


def plain(source):
    """The source with the C form of each assembly routine."""
    return re.sub(r'static void \w+\(void\) __naked.*?__endasm;\n}\n/\* The same in C, for reference: not compiled\.\n(.*?)\*/\n',
                  lambda m: m.group(1), source, flags=re.S)


class Voice:
    def __init__(self):
        (OUT / 'mem').mkdir(parents=True, exist_ok=True)
        (OUT / 'arch').mkdir(exist_ok=True)
        (OUT / 'mem' / 'mem.h').write_text(MEM_H)
        (OUT / 'arch' / 'zxn.h').write_text('')
        (OUT / 'host.c').write_text(HOST_C)
        names = ['sp_say_state', 'sp_say_start', 'sp_say_make']
        for n in names:
            (OUT / f'{n}.c').write_text(plain((LIB / 'speech' / f'{n}.c').read_text()))
        so = OUT / f'voice{os.getpid()}.so'
        subprocess.run(['cc', '-O2', '-Wall', '-Wno-parentheses', '-D__z88dk_callee=', '-shared', '-fPIC', f'-I{OUT}', f'-I{LIB}', '-o', so,
                        OUT / 'host.c', *(OUT / f'{n}.c' for n in names)], check=True)
        self.lib = C.CDLL(str(so))
        so.unlink()
        tables = (LIB / 'speech/sp_say_waves.bin').read_bytes() + (LIB / 'speech/sp_say_noises.bin').read_bytes()
        (C.c_ubyte * 32768).in_dll(self.lib, 'host_tables')[:len(tables)] = tables
        C.c_uint8.in_dll(self.lib, 'sp_say_page').value = 100

    def say(self, text, block=312):
        """The samples of a text, and what sp_say_start returned."""
        if isinstance(text, str):
            text = text.encode()
        left = self.lib.sp_say_start(text, len(text)) & 255
        out, buf = [], (C.c_int8 * block)()
        while True:
            n = self.lib.sp_say_make(buf, block) & 0xFFFF
            out += buf[:n]
            if n < block:
                return out, left


def phrases():
    """{line: text} of the original."""
    sys.path.insert(0, str(TOP / 'tools' / 'map'))
    from basic import DATA_AT, PROGRAM, lines
    data = open(os.environ.get('CG_ORIGINAL') or sys.exit('CG_ORIGINAL is not set: see test/README.md'), 'rb').read()
    out = {}
    for n, sts in lines(data[DATA_AT:DATA_AT + PROGRAM]).items():
        for s in sts:
            for a, b in zip(s, s[2:]):
                if a[1] == 's$' and b[0] == 'str':
                    out[n] = b[1]
    return out
