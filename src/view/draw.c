/* The picture on Layer 2: scenes, texts, boxes, and the wipes between scenes.
 *
 * Layer 2 has 320 x 256 pixels in columns: pixel x, y is at y of the 256 bytes x.
 * PAGE_CLEAN has the scene with nothing on it, so a text can go away. */
#include <stdint.h>
#include <string.h>
#include <arch/zxn.h>

#include "layer2/layer2.h"
#include "game.h"

#define PLACE_FONT    29181         /* in the player's file: from the space on */
#define PLACE_FLAG    30354         /* the flag, which the panel prints as a letter */
#define FLAG_LETTER   160

BANK_ARRAY(uint8_t, font, 96 * 8);
BANK_ARRAY(uint8_t, flag, 8);
BANK_ARRAY(uint8_t, colours, 512);

static uint8_t *column(uint16_t x)
{
    ZXN_WRITE_MMU2(PAGE_L2 + (uint8_t)(x >> 5));
    return SP_PTR(WIN_A | (uint16_t)((uint8_t)x & 31) << 8);
}

static uint8_t *clean(uint16_t x)
{
    ZXN_WRITE_MMU3(PAGE_CLEAN + (uint8_t)(x >> 5));
    return SP_PTR(WIN_B | (uint16_t)((uint8_t)x & 31) << 8);
}

/* ---- a scene ---- */

/* The packing is in tools/art/scenes.py. */
static void unpack(uint8_t *to)
{
    uint8_t *end = to + 0x2000;
    const uint8_t *from = SP_PTR(WIN_B);
    uint8_t n, v, row = 0;

    while (to != end) {
        if (((uint8_t)((uint16_t)to >> 8) & 0xFC) != row) {     /* each 1K */
            row = (uint8_t)((uint16_t)to >> 8) & 0xFC;
            sound_fill();
        }
        n = *from++;
        if (n >= 0xC0) {
            n -= 0xBD;
            memcpy(to, to - 256, n);
            to += n;
        } else if (n & 0x80) {
            n -= 125;
            v = *from++;
            memset(to, v, n);
            to += n;
        } else {
            ++n;
            memcpy(to, from, n);
            to += n;
            from += n;
        }
    }
}

/* The original's title, 256 x 192 in rows, over the scene. */
static void title_put(void)
{
    uint8_t x, y;
    const uint8_t *from;
    uint8_t *to;

    pic_get(PIC_TITLE_SCREEN, &picture_at);
    x = 0;
    do {
        to = clean(FIELD_X + x) + FIELD_Y;
        for (y = 0; y != 192; ++y) {
            if (!(y & 31))
                ZXN_WRITE_MMU2(picture_at.page + (y >> 5));
            from = SP_PTR(WIN_A | (uint16_t)(y & 31) << 8) + x;
            if (*from != PIC_TRANSPARENT)
                *to = *from;
            ++to;
        }
        if (!(x & 7))
            sound_fill();
    } while (++x);
}

/* The stones that RND put on the course. Hole 3 has them in fours: lower left, lower right,
 * upper left, upper right. */
static void pebbles_put(void)
{
    uint8_t n;

    for (n = 0; n != dots; ++n)
        *(clean(FIELD_X + dot_x[n]) + FIELD_Y + (uint8_t)(175 - dot_y[n])) = hole == 3 && (n & 3) == 2 ? PEBBLE + 1 : PEBBLE + 2;
}

void *draw_scene(void)
{
    uint8_t page;

    scene_part(scene, 0);
    memcpy(colours, SP_PTR(WIN_B), 512);
    for (page = 0; page != 10; ++page) {
        if (scene_part(scene, page + 1))
            break;
        ZXN_WRITE_MMU2(PAGE_CLEAN + page);
        unpack(SP_PTR(WIN_A));
        sound_fill();
    }
    if (scene == SCENE_TITLE)
        title_put();
    else
        pebbles_put();
    return 0;
}

void *draw_colours(void)
{
    uint8_t n = 0;
    const uint8_t *p = colours;

    ZXN_NEXTREG(REG_PALETTE_CONTROL, RPC_SELECT_LAYER_2_PALETTE_0);
    ZXN_NEXTREG(REG_PALETTE_INDEX, 0);
    do {
        ZXN_NEXTREGA(REG_PALETTE_VALUE_16, *p++);
        ZXN_NEXTREGA(REG_PALETTE_VALUE_16, *p++);
    } while (++n);
    return 0;
}

void *draw_row(void)
{
    uint8_t page, n, y = wipe_row << 3, *to, *from;

    for (page = 0; page != 10; ++page) {
        ZXN_WRITE_MMU2(PAGE_L2 + page);
        ZXN_WRITE_MMU3(PAGE_CLEAN + page);
        to = SP_PTR(WIN_A) + y;
        from = SP_PTR(WIN_B) + y;
        for (n = 32; n; --n) {
            memcpy(to, from, 8);
            to += 256;
            from += 256;
        }
    }
    return 0;
}

/* A letter in columns, then 40 times that. */
void *draw_tiles(void)
{
    static uint8_t tile[64];
    uint8_t page, n, k, bit, *to = tile;
    const uint8_t *g = font + ((uint16_t)(uint8_t)(wipe_letter - ' ') << 3);

    for (bit = 128; bit; bit >>= 1)
        for (k = 0; k != 8; ++k)
            *to++ = g[k] & bit ? wipe_ink : wipe_paper;
    for (page = 0; page != 10; ++page) {
        ZXN_WRITE_MMU2(PAGE_L2 + page);
        to = SP_PTR(WIN_A) + (wipe_row << 3);
        for (n = 0; n != 32; ++n) {
            memcpy(to, tile + ((n & 7) << 3), 8);
            to += 256;
        }
    }
    return 0;
}

/* ---- boxes and texts ---- */

void *draw_restore(void)
{
    uint8_t n;
    uint16_t x = box_x;

    for (n = box_w; n; --n, ++x)
        memcpy(column(x) + box_y, clean(x) + box_y, box_h);
    return 0;
}

void *draw_box(void)
{
    uint8_t n;
    uint16_t x = box_x;

    for (n = box_w; n; --n, ++x)
        memset(column(x) + box_y, box_index, box_h);
    return 0;
}

/* wipe_row 255: to the clean pages. 254: to the screen, over what is there. Else to the
 * screen, over what the scene has there. */
void *draw_text(void)
{
    uint16_t x = box_x;
    uint8_t n, k, bit, c, hue, *to, only_clean = wipe_row == 255;
    const uint8_t *g;

    for (n = 0; n != text_n; ++n) {
        sound_fill();
        c = (uint8_t)text_line[n];
        hue = text_hue;
        if (c == FLAG_LETTER) {
            g = flag;
            hue = HUE_RED;
        } else
            g = font + ((uint16_t)(uint8_t)((c & 0x7F) - ' ') << 3);
        for (bit = 128; bit; bit >>= 1, ++x) {
            to = clean(x) + box_y;
            if (!only_clean) {
                uint8_t *from = to;

                to = column(x) + box_y;
                if (wipe_row != 254)
                    memcpy(to, from, 8);
            }
            for (k = 0; k != 8; ++k, ++to)
                if (g[k] & bit)
                    *to = hue + k;
        }
    }
    return 0;
}

void *draw_start(void)
{
    uint8_t n = 0;

    tape_take(PLACE_FONT, font, 96 * 8);
    tape_take(PLACE_FLAG, flag, 8);
    ZXN_NEXTREG(REG_PALETTE_CONTROL, RPC_SELECT_LAYER_2_PALETTE_0);
    ZXN_NEXTREG(REG_PALETTE_INDEX, 0);
    do {                                    /* black, for the change of the mode */
        ZXN_NEXTREG(REG_PALETTE_VALUE_16, 0);
        ZXN_NEXTREG(REG_PALETTE_VALUE_16, 0);
    } while (++n);
    sp_l2_mode_set(SP_L2_MODE_320, 0);
    sp_l2_320_clip_set(0, 319, 0, 255);
    for (wipe_row = 0; wipe_row != ROWS; ++wipe_row) {
        wipe_letter = ' ';
        wipe_paper = BOX_DARK;
        draw_tiles();
    }
    sp_l2_show();
    return 0;
}
