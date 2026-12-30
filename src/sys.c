/* The interrupt, the time, and bytes of the files. */
#include <stdint.h>
#include <string.h>
#include <arch/zxn.h>
#include <intrinsic.h>

#include "file/file.h"
#include "irq/irq.h"
#include "game.h"

volatile uint8_t ticks;
uint16_t clock;
uint8_t hz60;
uint16_t ticks_late;
uint8_t sprite_bytes[SPRITES * 5];
volatile uint8_t picture_ready;
pic_t picture_at;
uint8_t scenes_bad;
static uint8_t card[512];

uint16_t box_x;
uint8_t box_y, box_w, box_h, box_index, text_n, text_hue;
char text_line[33];
uint8_t wipe_row, wipe_letter, wipe_ink, wipe_paper, scene;

uint8_t show_ball, show_club, show_cup;
int16_t ball_from_x, ball_from_y;
uint16_t ball_time, ball_whole;

static uint8_t vectors[64];
static uint8_t last_tick, sixth;
static uint16_t owed;

/* ---- files ---- */

void tape_take(uint16_t place, void *to, uint16_t n)
{
    uint8_t *p = to;
    const uint8_t *from = SP_PTR(WIN_B + (place & 0x1FFF));
    uint8_t page = PAGE_TAPE + (uint8_t)(place >> 13);

    ZXN_WRITE_MMU3(page);
    for (; n; --n) {
        *p++ = *from++;
        if (from == SP_PTR(WIN_B + 0x2000)) {
            from = SP_PTR(WIN_B);
            ZXN_WRITE_MMU3(++page);
        }
    }
}

/* data/scenes.bin is before the data of SPO/OGE in the NEX, and ends with its table. */
typedef struct {
    int32_t at;
    uint16_t length;
} part_t;
static part_t part_at;

uint8_t scene_part(uint8_t n, uint8_t part)
{
    uint8_t *to = SP_PTR(WIN_B);
    uint16_t left, some;

    ZXN_WRITE_MMU3(11);
    scenes_bad = sp_nex_data_seek(0 - (uint32_t)(SCENES * SCENE_PARTS - (n * SCENE_PARTS + part)) * sizeof part_at)
        || sp_nex_data_read(&part_at, sizeof part_at) != sizeof part_at
        || sp_nex_data_seek((uint32_t)part_at.at);
    for (left = part_at.length; left && !scenes_bad; left -= some) {
        some = left > sizeof card ? sizeof card : left;
        scenes_bad = sp_nex_data_read(card, some) != some;
        ZXN_WRITE_MMU3(PAGE_PART);
        memcpy(to, card, some);
        ZXN_WRITE_MMU3(11);
        to += some;
        sound_fill();
    }
    ZXN_WRITE_MMU3(PAGE_PART);
    return scenes_bad;
}

/* ---- the interrupt ---- */

static void sprites_send(void) __naked __preserves_regs(iyl,iyh)
{
__asm
    ld bc,0x303B
    xor a,a
    out (c),a
    ld hl,_sprite_bytes
    ld bc,0x2857                ; 40 bytes
    otir
    ret
__endasm;
}
/* The same in C:
static void sprites_send(void)
{
    uint8_t n;

    IO_SPRITE_SLOT = 0;
    for (n = 0; n != SPRITES * 5; ++n)
        IO_SPRITE_ATTRIBUTE = sprite_bytes[n];
}
 */

static void frame(void)
{
    if (picture_ready) {
        sprites_send();
        picture_ready = 0;
    }
    sound_frame();
    if (hz60 && ++sixth == 6) {         /* 5 ticks in 6 frames */
        sixth = 0;
        return;
    }
    ++ticks;
}

/* When the work took too long, the next tick does not wait, so the game stays on time. */
void tick(void)
{
    keys_poll();
    sound_fill();
    ++clock;
    if (last_tick == ticks) {
        while (picture_ready)
            intrinsic_halt();
        sp_far16(view_sprites, VIEW);
        picture_ready = 1;
        while (last_tick == ticks)
            intrinsic_halt();
    } else
        ++ticks_late;
    ++last_tick;
    if ((uint8_t)(ticks - last_tick) > 5)
        last_tick = ticks;
}

/* What is left of a tick is for the next time. */
void spend(uint16_t hundredths)
{
    for (owed += hundredths; owed >= 100; owed -= 100) {
        ball_time += 100;
        tick();
    }
}

void sys_start(void)
{
    uint8_t *table = vectors + (0x20 - ((uint8_t)(uint16_t)vectors & 0x1F));

    hz60 = sp_video_is_60hz();
    sound_start();
    sp_irq_im2_on(table, frame);
}
