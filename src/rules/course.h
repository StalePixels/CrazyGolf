/* Inside bank rules: the pixels that the ball bounces off. x and y are those of PLOT. */
#ifndef COURSE_H
#define COURSE_H

#include <stdint.h>

uint8_t point(int16_t x, int16_t y);        /* 1: this pixel is set */
void plot(uint8_t x, uint8_t y);
void plot_over(uint8_t x, uint8_t y);
void letter_put(uint8_t c, uint8_t row, uint8_t col);
void numbers_show(void);                    /* the strokes and the total */
void club_show(void);                       /* shot.c: the arrow at its place */

#endif
