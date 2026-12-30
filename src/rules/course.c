/* The course of a hole. The original draws it with BASIC, and the ball bounces off its
 * pixels. So this has the pixels of the original's screen, one bit for each, which only
 * the rules see. course_table.h says what to draw, and the player's file has with which
 * numbers. */
#include <string.h>

#include "bank.h"
#include "rules.h"
#include "course.h"
#include "course_table.h"

BANK_TABLE(uint8_t, course_code);
BANK_TABLE(uint16_t, course_at);

BANK_ARRAY(uint8_t, pixels, 6144);          /* rows of 32 bytes from the top */
BANK_ARRAY(uint8_t, font, 96 * 8);
BANK_ARRAY(uint8_t, drawn, 21 * 8);         /* the UDGs */
BANK_ARRAY(int32_t, vars, COURSE_VARS);

static uint8_t at_x, at_y;                  /* of the last PLOT */
static uint8_t over;
static uint8_t chance;                      /* RND had a say in what comes next */

static const uint8_t bit_of_room[8] = { 128, 64, 32, 16, 8, 4, 2, 1 };
BANK_TABLE(uint8_t, bit_of);

uint8_t point(int16_t x, int16_t y)
{
    if (x < 0)
        x = -x;                             /* the ROM leaves out the sign */
    if (y < 0)
        y = -y;
    if (x & 0xFF00 || y > 175)
        return 1;                           /* the original stops with an error: shot_step */
    return pixels[((uint16_t)(175 - y) << 5) + (x >> 3)] & bit_of[x & 7] ? 1 : 0;
}

void plot_over(uint8_t x, uint8_t y)
{
    pixels[((uint16_t)(uint8_t)(175 - y) << 5) + (x >> 3)] ^= bit_of[x & 7];
    at_x = x;
    at_y = y;
}

void plot(uint8_t x, uint8_t y)
{
    uint8_t *p = pixels + ((uint16_t)(uint8_t)(175 - y) << 5) + (x >> 3), b = bit_of[x & 7];

    if (over)
        *p ^= b;
    else
        *p |= b;
    at_x = x;
    at_y = y;
}

/* The ROM's line: one step along the longer side each time, and one along the other when
 * the sum of the shorter side passes the longer one. */
static void draw(int16_t dx, int16_t dy)
{
    int8_t sx = 1, sy = 1;
    uint8_t w, h, n, most, least, x = at_x, y = at_y;
    uint16_t sum;

    if (dx < 0) {
        sx = -1;
        dx = -dx;
    }
    if (dy < 0) {
        sy = -1;
        dy = -dy;
    }
    w = (uint8_t)dx;
    h = (uint8_t)dy;
    most = w >= h ? w : h;
    least = w >= h ? h : w;
    sum = most >> 1;
    for (n = most; n; --n) {
        sum += least;
        if (sum >= most) {
            sum -= most;
            x += sx;
            y += sy;
        } else if (w >= h)
            x += sx;
        else
            y += sy;
        plot(x, y);
    }
}

/* ---- numbers ---- */

/* A number of the ROM: 0, sign, low, high; or an exponent and 32 bits. */
static int32_t number(uint16_t place)
{
    uint8_t b[5], down;
    uint32_t m;

    tape_take(place, b, 5);
    if (!b[0])
        return FIXED((int16_t)(b[2] | (uint16_t)b[3] << 8));
    m = (uint32_t)(b[1] | 0x80) << 24 | (uint32_t)b[2] << 16 | (uint16_t)b[3] << 8 | b[4];
    down = 144 - b[0];                      /* the point is after the first 16 bits at 0x90 */
    if (down > 31)
        return 0;
    if (down) {
        while (--down)
            m >>= 1;
        m = m + 1 >> 1;
    }
    return b[1] & 0x80 ? -(int32_t)m : (int32_t)m;
}

static const uint8_t *code;

static uint16_t word_next(void)
{
    uint16_t v = *code++;

    return v | (uint16_t)*code++ << 8;
}

BANK_ARRAY(int32_t, stack, 6);

static int32_t value(void)
{
    int32_t *top = stack;
    uint8_t c;

    while ((c = *code++) != X_END) {
        switch (c) {
        case X_NUM: *top++ = number(word_next()); break;
        case X_VAR: *top++ = vars[*code++]; break;
        case X_RND: *top++ = rnd(); chance = 1; break;
        case X_NEG: top[-1] = -top[-1]; break;
        case X_ADD: --top; top[-1] += *top; break;
        case X_SUB: --top; top[-1] -= *top; break;
        case X_MUL: --top; top[-1] *= *top >> 16; break;    /* the second is whole */
        case X_DIV: --top; top[-1] /= *top >> 16; break;
        }
    }
    return top == stack ? FIXED(1) : *stack;
}

/* To the nearest whole number, as PLOT and DRAW take it. */
static int16_t nearest(int32_t v)
{
    return v < 0 ? -(int16_t)(-v + 0x8000 >> 16) : (int16_t)(v + 0x8000 >> 16);
}

static int16_t whole(void) { return nearest(value()); }

/* ---- characters ---- */

void letter_put(uint8_t c, uint8_t row, uint8_t col)
{
    uint8_t n, v;
    uint8_t *p = pixels + ((uint16_t)row << 8) + col;
    const uint8_t *g = 0;

    if (c >= 144)
        g = drawn + ((uint16_t)(uint8_t)(c - 144) << 3);
    else if (c < 128)
        g = font + ((uint16_t)(uint8_t)(c - 32) << 3);
    for (n = 0; n != 8; ++n, p += 32) {
        if (g)
            v = *g++;
        else {                              /* four squares: upper right, upper left, lower */
            v = n < 4 ? c : c >> 2;
            v = (v & 1 ? 0x0F : 0) | (v & 2 ? 0xF0 : 0);
        }
        *p = v;
    }
}

static void number_put(uint16_t n, uint8_t row, uint8_t col)
{
    uint8_t d[5], k = 0;

    do {
        d[k++] = '0' + n % 10;
        n /= 10;
    } while (n);
    while (k)
        letter_put(d[--k], row, col++);
}

/* A ball that went through a wall can come to the numbers too. */
void numbers_show(void)
{
    number_put(strokes, 21, 30);
    number_put(total, 21, 11);
}

/* ---- the range ---- */

#define RANGE_Y       171

/* The original takes the end of the line away with OVER, also when the range is at its
 * least and does not get less. */
void *range_change(void)
{
    if (rules_arg == 1) {
        range += FIXED(3);
        if (range > FIXED(RANGE_MOST))
            range = FIXED(RANGE_MOST);
        plot((uint8_t)nearest(range), RANGE_Y);
        draw(-2, 0);
    } else {
        plot_over((uint8_t)nearest(range), RANGE_Y);
        range -= FIXED(1);
        if (range < FIXED(RANGE_LEAST))
            range = FIXED(RANGE_LEAST);
    }
    return 0;
}

/* ---- a part of the table ---- */

#define LOOPS         3
typedef struct {
    int32_t to, step;
    const uint8_t *body;
    uint8_t var;
} loop_t;
BANK_ARRAY(loop_t, loops, LOOPS);

static void curve(void)
{
    uint8_t n;
    uint8_t second = vars[V_Q] == FIXED(1);

    for (;;) {
        n = code[2];
        if (!second)
            break;
        code += 3 + n * 2;
        second = 0;
    }
    second = vars[V_Q] == FIXED(1);
    if (*code != 255)
        plot(code[0], code[1]);
    code += 3;
    for (; n; --n, code += 2)
        draw((int8_t)code[0], (int8_t)code[1]);
    if (!second)
        code += 3 + code[2] * 2;
}

static void run(uint8_t part)
{
    loop_t *l = loops;
    uint8_t c, n, row, col;
    int16_t a;
    int32_t v;

    code = course_code + course_at[part];
    while ((c = *code++) != DO_END) {
        sound_fill();                       /* a course takes some time */
        switch (c) {
        case DO_PLOT:
            a = whole();
            n = (uint8_t)whole();
            plot((uint8_t)a, n);
            if (chance && dots != DOTS) {
                dot_x[dots] = (uint8_t)a;
                dot_y[dots++] = n;
            }
            break;
        case DO_DRAW:
            a = whole();
            draw(a, whole());
            break;
        case DO_CURVE:
            curve();
            break;
        case DO_PRINT:
            row = (uint8_t)whole();
            col = (uint8_t)whole();
            {
                uint16_t from = word_next();
                uint8_t b;

                for (n = *code++; n; --n) {
                    tape_take(from++, &b, 1);
                    letter_put(b, row, col);
                    if (++col == 32) {
                        col = 0;
                        ++row;
                    }
                }
            }
            break;
        case DO_SET:
            n = *code++;
            vars[n] = value();
            break;
        case DO_FOR:
            l->var = *code++;
            vars[l->var] = value();
            l->to = value();
            l->step = value();
            l->body = code;
            ++l;
            break;
        case DO_NEXT:
            chance = 0;
            --l;
            v = vars[l->var] + l->step;
            vars[l->var] = v;
            if (v <= l->to) {
                code = l->body;
                ++l;
            }
            break;
        case DO_BEEP:
            v = value();
            beep(v, (int8_t)(value() >> 16));
            break;
        case DO_PAUSE:
            value();
            break;
        case DO_SAY:
            ++code;
            break;
        case DO_OVER:
            over = value() != 0;
            break;
        }
    }
}

/* ---- from outside ---- */

#define PLACE_FONT    29181                 /* in the player's file: from the space on */
#define PLACE_DRAWN   30226

void *rules_start(void)
{
    tape_take(PLACE_FONT, font, 96 * 8);
    tape_take(PLACE_DRAWN, drawn, 21 * 8);
    return 0;
}

void *course_draw(void)
{
    memset(pixels, 0, 6144);
    over = chance = dots = 0;
    club = 1;
    run(PART_FRAME);
    club_show();
    /* RND also says how long the line of the range is at the start. */
    range = FIXED(10) + (int32_t)rnd() * 40;
    plot(RANGE_LEAST, RANGE_Y);
    draw(nearest(range), 0);
    range += FIXED(RANGE_LEAST);
    plot((uint8_t)nearest(range), RANGE_Y);
    run(PART_HOLE_1 - 1 + hole);
    ball_x = (int16_t)(vars[V_X] >> 16);
    ball_y = (int16_t)(vars[V_Y] >> 16);
    cup_col = (uint8_t)(vars[V_M1] >> 16);
    cup_row = (uint8_t)(vars[V_N1] >> 16);
    par = (uint8_t)(vars[V_W] >> 16);
    number_put(par, 20, 30);
    numbers_show();
    plot((uint8_t)ball_x, (uint8_t)ball_y);
    plot((uint8_t)ball_x + 1, (uint8_t)ball_y);
    plot((uint8_t)ball_x + 1, (uint8_t)ball_y + 1);
    plot((uint8_t)ball_x, (uint8_t)ball_y + 1);
    return 0;
}

void *course_sound(void)
{
    run(rules_arg);
    return 0;
}

/* The same pixels, for a test on another computer. */
uint8_t *course_pixels(void) { return pixels; }
