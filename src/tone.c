/* BEEP: its time and its pitch as cycles of the speaker. It compiles on any computer, for
 * test/rules. */
#include "rules/rules.h"

/* T-states of half a cycle, from middle C up by semitones. */
static const uint16_t half_of[12] = { 6689, 6313, 5959, 5625, 5309, 5011, 4730, 4464, 4214, 3977, 3754, 3543 };

uint16_t tone_half;

/* The number of cycles is the nearest to the time, and can be 1 for a time that is shorter
 * than a cycle. That is the knock of the ball. */
uint16_t tone_of(int32_t time, int8_t pitch)
{
    uint8_t p = pitch + 60, octave = 0;

    while (p >= 12) {
        p -= 12;
        ++octave;
    }
    tone_half = half_of[p];
    for (; octave > 5; --octave)        /* octave 5 has middle C */
        tone_half = tone_half + 1 >> 1;
    for (; octave < 5; ++octave)
        tone_half <<= 1;
    return (uint16_t)(time * (int32_t)(uint16_t)(1750000UL / tone_half) + 0x8000 >> 16);
}
