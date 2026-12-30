/* The sprites, and the panel. */
#include <stdint.h>
#include <string.h>
#include <arch/zxn.h>

#include "sprite/sprite.h"
#include "game.h"

/* Patterns */
#define P_BALL        0             /* 4 as it rolls, then 3 as it falls */
#define P_FALLS       4
#define P_SHADOW      7
#define P_FLAG        8
#define P_CUP         9
#define P_ARROW       10            /* 16 */

BANK_ARRAY(uint8_t, pattern, 256);

/* The ball, 6 x 6 round its 2 x 2 of the original. Indexes of the set things. */
static const uint8_t ball_room[36] = {
    0, 15, 2, 2, 15, 0,
    15, 2, 2, 2, 2, 16,
    2, 2, 2, 2, 2, 16,
    2, 2, 2, 2, 16, 16,
    15, 2, 2, 16, 16, 17,
    0, 16, 16, 17, 17, 0
};
BANK_TABLE(uint8_t, ball);
/* where its mark is in each of the 4 */
static const uint8_t mark_room[8] = { 8, 20, 14, 26, 21, 9, 15, 27 };
BANK_TABLE(uint8_t, mark);

static uint8_t *put;

static void sprite(uint16_t x, uint8_t y, uint8_t n)
{
    *put++ = (uint8_t)x;
    *put++ = y;
    *put++ = (uint8_t)(x >> 8);
    *put++ = 0xC0 | n;
    *put++ = 0;
}

/* The flag is over the hole, and on hole 3 to the left of it. */
#define FLAG_LEFT_AT  3
#define FLAG_IN       2             /* where the picture is in its pattern */

/* The place in a step, as the time has gone by. */
static int16_t between(int16_t from, int16_t to)
{
    if (ball_time >= ball_whole || from == to)
        return to;
    return from + (int16_t)((to - from) * (int32_t)ball_time / ball_whole);
}

/* The nearest first: sprite 0 is on top. */
void *view_sprites(void)
{
    int16_t x = 0, y = 0;
    uint8_t n;

    put = sprite_bytes;
    if (show_ball) {
        x = between(ball_from_x, ball_x);
        y = between(ball_from_y, ball_y);
        n = show_ball >= BALL_FALLS ? P_FALLS + (show_ball - BALL_FALLS >> 1) : ((uint8_t)(x + y) >> 1) & 3;
        x += FIELD_X - 2;
        y = FIELD_Y + 175 - 3 - y;
        sprite(x, (uint8_t)y, P_BALL + n);
    }
    if (show_cup)
        sprite(FIELD_X - FLAG_IN + ((uint16_t)(uint8_t)(hole == FLAG_LEFT_AT ? cup_col - 1 : cup_col) << 3),
               FIELD_Y - FLAG_IN + ((hole == FLAG_LEFT_AT ? cup_row : cup_row - 1) << 3), P_FLAG);
    if (show_club)
        sprite(FIELD_X - 1 + ((uint16_t)arrow_col << 3), FIELD_Y - 1 + (arrow_row << 3), P_ARROW - 1 + club);
    if (show_ball == BALL_THERE)
        sprite(x + 1, (uint8_t)y + 2, P_SHADOW);
    if (show_cup)
        sprite(FIELD_X + ((uint16_t)cup_col << 3), FIELD_Y + (cup_row << 3), P_CUP);
    while (put != sprite_bytes + SPRITES * 5) {
        put[3] = 0x40;                  /* off, with its fifth byte */
        put += 5;
    }
    return 0;
}

static void blank(void) { memset(pattern, PIC_TRANSPARENT, 256); }

static void send(uint8_t n) { sp_spr_8bpp_pattern_upload(n, 1, pattern); }

/* A finished picture of 8 x 8, at dx, dx of the pattern. */
static void picture(uint16_t n, uint8_t d)
{
    uint8_t y;

    blank();
    pic_get(n, &picture_at);
    ZXN_WRITE_MMU3(picture_at.page);
    for (y = 0; y != 8; ++y)
        memcpy(pattern + ((uint16_t)(uint8_t)(y + d) << 4) + d, SP_PTR(WIN_B) + picture_at.off + (y << 3), 8);
}

static void outline(void)
{
    uint8_t n = 0;

    do {
        if (pattern[n] != PIC_TRANSPARENT && pattern[n] != 1) {
            if (pattern[(uint8_t)(n + 1)] == PIC_TRANSPARENT)
                pattern[(uint8_t)(n + 1)] = 1;
            if (pattern[(uint8_t)(n - 1)] == PIC_TRANSPARENT)
                pattern[(uint8_t)(n - 1)] = 1;
            if (pattern[(uint8_t)(n + 16)] == PIC_TRANSPARENT)
                pattern[(uint8_t)(n + 16)] = 1;
            if (pattern[(uint8_t)(n - 16)] == PIC_TRANSPARENT)
                pattern[(uint8_t)(n - 16)] = 1;
        }
    } while (++n);
}

void *view_start(void)
{
    uint8_t n, x, y, v;

    for (n = 0; n != 4; ++n) {
        blank();
        for (y = 0; y != 6; ++y)
            for (x = 0; x != 6; ++x) {
                v = ball[y * 6 + x];
                if (v)
                    pattern[(y << 4) + x] = v;
            }
        for (x = 0; x != 2; ++x) {
            v = mark[(n << 1) + x];
            pattern[(uint8_t)(v / 6 << 4) + v % 6] = 16;
        }
        send(P_BALL + n);
    }
    for (n = 0; n != 3; ++n) {              /* smaller, and darker */
        blank();
        for (y = n + 1; y != 5; ++y)
            for (x = 1; x != 5 - n; ++x)
                pattern[(y << 4) + x] = n == 2 ? 17 : n ? 16 : 15;
        send(P_FALLS + n);
    }
    blank();                                /* a crescent, below and to the right */
    for (y = 1; y != 5; ++y)
        for (x = 1; x != 7; ++x)
            if (!(y == 4 && (x == 1 || x == 6)) && !(y == 1 && x == 6))
                pattern[(y << 4) + x] = 18;
    send(P_SHADOW);
    picture(PIC_THINGS_FLAG, FLAG_IN);
    for (y = FLAG_IN + 8; y != FLAG_IN + 11; ++y)   /* the pole goes down to the hole */
        memcpy(pattern + (y << 4), pattern + ((uint16_t)(FLAG_IN + 7) << 4), 16);
    outline();
    send(P_FLAG);
    picture(PIC_THINGS_CUP, 0);
    send(P_CUP);
    for (n = 0; n != 16; ++n) {
        /* the letters of the arrows are not in the order of the directions */
        tape_take(PLACE_ARROWS + n, &v, 1);
        picture(PIC_THINGS_ARROW0 + (v - 144), 1);
        outline();
        send(P_ARROW + n);
    }
    ZXN_WRITE_MMU3(11);                     /* a read of the card needs it */
    load_palette(SET_THINGS, RPC_SELECT_SPRITES_PALETTE_0);
    sp_spr_transparency_set(PIC_TRANSPARENT);
    sp_spr_layers_set(RSLS_SPRITES_VISIBLE | RSLS_SPRITES_OVER_BORDER | RSLS_LAYER_PRIORITY_SLU | 0x40);
    view_sprites();
    return 0;
}

/* ---- the panel ---- */

/* Texts of the original: places in the player's file */
#define TEXT_RANGE    531
#define TEXT_TOTAL    1193
#define TEXT_YOURS    1246
#define TEXT_GAME     3728
#define TEXT_OVER     3756

/* The rows of the card are a little apart. */
#define CARD_1        ((uint8_t)(FIELD_Y + 166))
#define CARD_2        ((uint8_t)(FIELD_Y + 175))
#define NUMBERS_X     (FIELD_X + 88)
#define STROKES_X     (FIELD_X + 240)

static void text_from(uint16_t place, uint8_t n, uint16_t x, uint8_t y, uint8_t hue)
{
    tape_take(place, text_line, n);
    text_n = n;
    text_hue = hue;
    box_x = x;
    box_y = y;
    draw_text();
}

void *view_texts(void)
{
    wipe_row = 255;
    text_from(TEXT_RANGE, 5, FIELD_X + 34, FIELD_Y, HUE_DARK);
    text_from(TEXT_TOTAL, 32, FIELD_X, CARD_1, HUE_DARK);
    text_from(TEXT_YOURS, 32, FIELD_X, CARD_2, HUE_DARK);
    return 0;
}

static void number(uint16_t n, uint16_t x, uint8_t y, uint8_t hue)
{
    char d[5];
    uint8_t k = 0;

    do {
        d[k++] = '0' + n % 10;
        n /= 10;
    } while (n);
    for (text_n = 0; k; )
        text_line[text_n++] = d[--k];
    box_x = x;
    box_y = y;
    text_hue = hue;
    draw_text();
}

void *view_numbers(void)
{
    wipe_row = 0;
    number(total, NUMBERS_X, CARD_2, HUE_BLUE);
    number(strokes, STROKES_X, CARD_2, HUE_BLUE);
    return 0;
}

void *view_par(void)
{
    wipe_row = 0;
    number(par, STROKES_X, CARD_1, HUE_RED);
    return 0;
}

static uint8_t gauge;                       /* where its end is on the screen */

/* From green to red, with a light upper edge. */
void *view_gauge(void)
{
    uint8_t want = (uint8_t)(range + 0x8000 >> 16);

    if (show_club == 0)
        gauge = RANGE_LEAST;                /* a new picture */
    if (want < RANGE_LEAST)
        want = RANGE_LEAST;                 /* a shot takes some of it away */
    box_w = 1;
    for (; gauge < want; ++gauge) {
        box_x = FIELD_X + gauge;
        box_y = FIELD_Y + 3;
        box_h = 3;
        box_index = GAUGE + (uint8_t)((gauge - RANGE_LEAST) / 22);
        draw_box();
        box_h = 1;
        box_index += 8;
        draw_box();
    }
    if (gauge > want) {
        box_x = FIELD_X + want;
        box_y = FIELD_Y + 3;
        box_w = gauge - want;
        box_h = 3;
        draw_restore();
        gauge = want;
    }
    return 0;
}

void *view_over(void)
{
    uint8_t n;

    box_x = FIELD_X + 100;
    box_y = FIELD_Y + 68;
    box_w = 56;
    box_h = 40;
    for (n = 0; n != 3; ++n) {              /* a frame round the box */
        box_index = n == 1 ? BOX_LIGHT : n ? BOX : BOX_DARK;
        draw_box();
        ++box_x;
        ++box_y;
        box_w -= 2;
        box_h -= 2;
    }
    wipe_row = 254;
    text_from(TEXT_GAME, 6, FIELD_X + 104, FIELD_Y + 80, HUE_GOLD);
    text_from(TEXT_OVER, 6, FIELD_X + 104, FIELD_Y + 88, HUE_GOLD);
    return 0;
}
