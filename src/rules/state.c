/* The state of the game, in main memory. */
#include "rules.h"

int16_t ball_x, ball_y;
uint8_t cup_col, cup_row, par, club, hole;
int32_t range;
uint16_t total, strokes, seed;
int8_t step_x, step_y;
int16_t steps_left;
uint8_t arrow_code, arrow_row, arrow_col, rules_arg;
uint8_t dots, dot_x[DOTS], dot_y[DOTS];

/* The ROM: the next seed is 75 * (seed + 1) - 1, modulo 65537. */
uint16_t rnd(void)
{
    uint32_t v = ((uint32_t)seed + 1) * 75;

    v = (v & 0xFFFF) - (v >> 16);           /* 65536 is -1 here */
    if (v & 0x80000000)
        v += 65537;
    seed = (uint16_t)(v - 1);
    return seed;
}
