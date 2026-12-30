/* The keyboard and the joystick. Two keys do each thing, as in the original. */
#include <stdint.h>
#include <z80.h>

#include "input/input.h"
#include "game.h"

uint8_t keys_new;
static uint8_t keys_down, before;

static uint8_t row(uint8_t high) { return (uint8_t)~z80_inp((uint16_t)high << 8 | 0xFE) & 0x1F; }

uint8_t any_key(void) { return row(0) || keys_down; }

static uint8_t keys_read(void)
{
    uint8_t k = 0, r, mode;

    if (!(row(0xFE) & 1) && !(row(0x7F) & 2)) {     /* with a SHIFT, the original sees another letter */
        r = row(0xFB);                  /* Q W E R T */
        if (r & 1)
            k |= KEY_DOWN;
        if (r & 2)
            k |= KEY_UP;
        r = row(0xDF);                  /* P O I U Y */
        if (r & 1)
            k |= KEY_RIGHT;
        if (r & 2)
            k |= KEY_LEFT;
        r = row(0xEF);                  /* 0 9 8 7 6 */
        if (r & 1)
            k |= KEY_FIRE;
        if (r & 2)
            k |= KEY_RIGHT;
        if (r & 4)
            k |= KEY_LEFT;
        if (r & 8)
            k |= KEY_UP;
        if (r & 16)
            k |= KEY_DOWN;
        if (row(0xBF) & 1)
            k |= KEY_FIRE;              /* ENTER */
        if (row(0x7F) & 1)
            k |= KEY_SKIP;              /* SPACE */
        if (row(0xFD) & 1)
            k |= KEY_START;             /* A */
    }
    mode = SP_JOY_MODE_1(ZXN_READ_REG(REG_PERIPHERAL_1));
    if (mode == SP_JOY_KEMPSTON1 || mode == SP_JOY_MD1) {
        r = sp_joy1_read();
        if (r & SP_JOY_RIGHT)
            k |= KEY_RIGHT;
        if (r & SP_JOY_LEFT)
            k |= KEY_LEFT;
        if (r & SP_JOY_DOWN)
            k |= KEY_DOWN;
        if (r & SP_JOY_UP)
            k |= KEY_UP;
        if (r & SP_JOY_FIRE1)
            k |= KEY_FIRE | KEY_START;
    }
    return k;
}

void keys_poll(void)
{
    keys_down = keys_read();
    keys_new |= keys_down & ~before;
    before = keys_down;
}

uint8_t keys_take(uint8_t which)
{
    uint8_t k = (keys_new | keys_down) & which;

    keys_new &= ~which;
    return k;
}

void keys_forget(void) { keys_new = 0; }
