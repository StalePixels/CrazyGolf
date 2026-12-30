/* The club and the ball. A shot is a number of steps, always the same way until a wall.
 * There is no friction. */
#include "bank.h"
#include "rules.h"
#include "course.h"

/* Tables of the original, in the player's file: numbers of 5 bytes, and characters */
#define PLACE_ROWS    13554
#define PLACE_COLS    13640
#define PLACE_STEP_Y  13726
#define PLACE_STEP_X  13812

static int8_t table_take(uint16_t place)
{
    uint8_t b[3];

    tape_take(place + (uint16_t)(uint8_t)(club - 1) * 5, b, 3);
    return (int8_t)b[2];
}

void club_show(void)
{
    arrow_row = (uint8_t)table_take(PLACE_ROWS);
    arrow_col = (uint8_t)table_take(PLACE_COLS);
    tape_take(PLACE_ARROWS + club - 1, &arrow_code, 1);
    letter_put(arrow_code, arrow_row, arrow_col);
}

void *club_turn(void)
{
    letter_put(' ', arrow_row, arrow_col);
    club += rules_arg;
    if (club == 17)
        club = 1;
    if (!club)
        club = 16;
    club_show();
    return 0;
}

static uint8_t spare;                       /* of the range, that a shot does not use */
static uint8_t from_x, from_y;

void *shot_start(void)
{
    step_x = table_take(PLACE_STEP_X);
    step_y = table_take(PLACE_STEP_Y);
    spare = range > FIXED(140) ? RND_TIMES(20) + 66 : RANGE_LEAST;
    range -= FIXED(spare);
    ++strokes;
    ++total;
    numbers_show();
    from_x = (uint8_t)ball_x;
    from_y = (uint8_t)ball_y;
    plot((uint8_t)ball_x, (uint8_t)ball_y);
    steps_left = (int16_t)(range >> 16);
    return 0;
}

/* Takes the ball away, or puts it there. */
static void ball_over(void)
{
    uint8_t x = (uint8_t)ball_x, y = (uint8_t)ball_y;

    plot_over(x + 1, y);
    plot_over(x + 1, y + 1);
    plot_over(x, y + 1);
    plot_over(x, y);
}

/* 1 when the original stops here, with "Integer out of range". */
static uint8_t outside(int16_t x, int16_t y) { return x > 255 || x < -255 || y > 175 || y < -175; }

/* A ball that leaves the screen: the original stops with an error. Here it is back at the
 * place where the shot began, and the stroke counts. */
static void *lost(void)
{
    ball_x = from_x;
    ball_y = from_y;
    ball_over();
    return (void *)(uintptr_t)STEP_LOST;
}

/* The original looks from the lower left pixel of the ball only, and only after a step.
 * So the first step of a shot can go through a wall. */
void *shot_step(void)
{
    uint8_t what = 0;
    int8_t sign;

    ball_over();
    ball_x += step_x;
    ball_y += step_y;
    if (ball_x < 0 || ball_x > 254 || ball_y < 0 || ball_y > 174)
        return lost();
    ball_over();
    seed = (uint16_t)(uint8_t)ball_y << 8 | (uint8_t)ball_x;    /* RANDOMIZE takes it from BC */
    --steps_left;
    if (step_x) {
        sign = step_x < 0 ? -1 : 1;
        if (outside(ball_x + step_x * 2, ball_y)) {
            ball_over();
            return lost();
        }
        if (point(ball_x + step_x * 2, ball_y) || point(ball_x + step_x + sign, ball_y)) {
            if (ball_x + step_x + sign >> 3 == cup_col && 175 - ball_y >> 3 == cup_row)
                goto holed;
            step_x = -step_x;
            what = STEP_BOUNCE_X;
        }
    }
    if (step_y) {
        sign = step_y < 0 ? -1 : 1;
        if (outside(ball_x, ball_y + step_y * 2)) {
            ball_over();
            return lost();
        }
        if (point(ball_x, ball_y + step_y * 2) || point(ball_x, ball_y + step_y + sign)) {
            if (ball_x >> 3 == cup_col && 175 - (ball_y + step_y + sign) >> 3 == cup_row)
                goto holed;
            step_y = -step_y;
            what |= STEP_BOUNCE_Y;
        }
    }
    return (void *)(uintptr_t)what;
holed:
    ball_over();
    return (void *)(uintptr_t)STEP_HOLED;
}

void *shot_end(void)
{
    range += FIXED(spare);
    plot((uint8_t)ball_x, (uint8_t)ball_y);
    return 0;
}
