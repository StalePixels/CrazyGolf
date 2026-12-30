/* The rules of the game: the course as the original draws it, and the ball on it.
 * docs/map.md has them in words. Nothing here draws or makes a sound, and it all
 * compiles on any computer, for test/rules. */
#ifndef RULES_H
#define RULES_H

#include <stdint.h>

/* The parts of the original that make a picture or a sound: course_table.h. */
enum { PART_FRAME, PART_HOLE_1, PART_SHOT = 9, PART_SKIP, PART_HOLED, PART_READY };

#define FIXED(n)      ((int32_t)(n) << 16)  /* numbers have 16 bits after the point */

#define RANGE_LEAST   76
#define RANGE_MOST    250

/* --- the state, in main memory: state.c ------------------------------------*/

extern int16_t ball_x, ball_y;      /* the lower left pixel of its 2 x 2. y goes up */
extern uint8_t cup_col, cup_row;    /* the character that is the hole */
extern uint8_t par;                 /* of this hole */
extern uint8_t club;                /* the direction, 1 to 16 */
extern int32_t range;               /* RANGE_LEAST to RANGE_MOST, FIXED */
extern uint8_t hole;                /* 1 to 8 */
extern uint16_t total, strokes;
extern uint16_t seed;               /* of RND */
extern int8_t step_x, step_y;       /* the way of the ball in a step */
extern int16_t steps_left;          /* of the shot */
extern uint8_t arrow_code;          /* the character that shows the direction */
extern uint8_t arrow_row, arrow_col;
extern uint8_t rules_arg;           /* of the function in the bank that is called next */

/* The pixels that RND puts on a course, for the picture. */
#define DOTS          150
extern uint8_t dots, dot_x[DOTS], dot_y[DOTS];

/* --- bank rules ------------------------------------------------------------*/

void *rules_start(void);            /* once: the font, and the tables */
void *course_draw(void);            /* hole: its course, and where all things start */
void *course_sound(void);           /* rules_arg, PART_*: calls beep */
void *club_turn(void);              /* rules_arg: 1 to the right, 255 to the left */
void *range_change(void);           /* rules_arg: 1 for 3 more, 0 for 1 less */
void *shot_start(void);             /* sets steps_left */
void *shot_step(void);              /* returns STEP_* */
void *shot_end(void);
#define STEP_BOUNCE_X 1             /* these two can come together */
#define STEP_BOUNCE_Y 2
#define STEP_HOLED    4
#define STEP_LOST     8             /* it left the screen, and is back where the shot began */

uint16_t rnd(void);                 /* RND, 65536 times. In main memory */
#define RND_TIMES(n)  ((uint8_t)((uint32_t)rnd() * (n) >> 16))      /* INT (RND * n) */

#define PLACE_ARROWS  13530         /* in the player's file: the letter of each direction */

/* --- what the rules need from the program ----------------------------------*/

void tape_take(uint16_t place, void *to, uint16_t n);       /* bytes of the player's file */
void beep(int32_t time, int8_t pitch);      /* seconds, FIXED; and semitones from middle C */
void sound_fill(void);

/* --- main memory: tone.c ---------------------------------------------------*/

extern uint16_t tone_half;          /* T-states of the Spectrum in half a cycle */
uint16_t tone_of(int32_t time, int8_t pitch);   /* sets it, and returns how many cycles */

#endif
