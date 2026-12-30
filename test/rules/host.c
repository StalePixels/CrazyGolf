/* What the rules need from the program, on this computer. */
#include <string.h>
#include "../../src/rules/rules.h"

static uint8_t tape[30395];
int beeps;
int32_t beep_time[64];
int8_t beep_pitch[64];

void host_tape(const uint8_t *from) { memcpy(tape, from, sizeof tape); }
void tape_take(uint16_t place, void *to, uint16_t n) { memcpy(to, tape + place, n); }
void beep(int32_t time, int8_t pitch)
{
    beep_time[beeps & 63] = time;
    beep_pitch[beeps++ & 63] = pitch;
}
void sound_fill(void) {}
