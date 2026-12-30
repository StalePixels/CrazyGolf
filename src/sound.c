/* The sound. A BEEP is a tone: the speaker of the Spectrum is on for half a cycle, then
 * off for the other half.
 *
 * Here the tones become samples, one for each video line, and the copper writes one to
 * the DAC at each line. wave is a ring: sound_fill writes at wave_in, the interrupt reads
 * at wave_out. The voice has a ring of its own, because a new tone empties wave. The
 * interrupt adds the two. */
#include <stdint.h>
#include <string.h>
#include <arch/zxn.h>
#include <intrinsic.h>

#include "copper/copper.h"
#include "game.h"

#define LINE_T     224                  /* T-states of the original in a line */
#define LINES      312                  /* of the copper's list */
#define REST       76                   /* silence: room for the voice below it */
#define SAMPLES    64                   /* the most that go in one piece */
#define WAVE       1024

static uint8_t wave[WAVE];
static volatile uint16_t wave_in, wave_out;
static uint8_t line_left = LINE_T, line_on;
static uint16_t frame_lines;
static uint8_t quiet;

int8_t speech[WAVE];                    /* the tests read these two */
volatile uint16_t speech_in;
uint16_t speech_made;                   /* all samples so far: for the tests */
static volatile uint16_t speech_out;
static uint8_t speaking;

/* ---- the tones ---- */

static uint16_t half;                   /* T-states of half a cycle */
static uint16_t halves;                 /* how many are left */

static void tone(uint16_t t, uint16_t n)
{
    intrinsic_di();
    wave_in = wave_out = 0;             /* a new sound ends the old one */
    intrinsic_ei();
    line_left = LINE_T;
    line_on = 0;
    half = t;
    halves = n;
    sound_fill();
}

void sound_beep(int32_t time, int8_t pitch)
{
    uint16_t cycles = tone_of(time, pitch);

    if (cycles)
        tone(tone_half, cycles << 1);
}

/* The original stops for a sound. */
void beep(int32_t time, int8_t pitch)
{
    sound_beep(time, pitch);
    while (sound_busy())
        tick();
    spend(50);                          /* and BASIC takes its time to go on */
}

/* ---- the voice ---- */

#define QUEUE      8

uint8_t voice_phrase;
char voice_text[PHRASE_LONGEST];
int8_t *voice_to;
uint16_t voice_n;
uint16_t voice_late;
static uint8_t queue[QUEUE], queue_in, queue_out;

/* A phrase that finds the queue full is lost, as with the uSpeech. */
void say(uint8_t phrase)
{
    uint8_t next = (queue_in + 1) & (QUEUE - 1);

    if (next == queue_out)
        return;
    queue[queue_in] = phrase;
    queue_in = next;
}

uint8_t saying(void) { return speaking || queue_in != queue_out || speech_in != speech_out; }

/* Keeps two frames ahead too. The end of the ring, or of a phrase, makes a short piece, and
 * then there is another one in the same call. */
static void speech_fill(void)
{
    uint16_t have, n, most = 400;

    for (;;) {
        have = (speech_in - speech_out) & (WAVE - 1);
        if (have >= 700 || !most)
            return;
        if (!speaking) {
            if (queue_in == queue_out)
                return;
            voice_phrase = queue[queue_out];
            queue_out = (queue_out + 1) & (QUEUE - 1);
            sp_far16(voice_start, VOICE);
            speaking = 1;
        }
        n = most;
        if (n > WAVE - 4 - have)
            n = WAVE - 4 - have;            /* a full ring would look empty */
        if (n > WAVE - speech_in)
            n = WAVE - speech_in;
        voice_to = speech + speech_in;
        voice_n = n;
        speaking = ASK(VOICE, voice_make);
        speech_in = (speech_in + voice_n) & (WAVE - 1);
        speech_made += voice_n;
        most -= voice_n;
        if (have < 312)
            most += 200;                    /* it is behind */
        if (most > 400)
            most = 400;
    }
}

/* ---- the samples ---- */

static void line_put(void)
{
    wave[wave_in] = REST + (line_on >> 1) - (line_on >> 4);     /* 98 at the most */
    wave_in = (wave_in + 1) & (WAVE - 1);
    line_left = LINE_T;
    line_on = 0;
}

static void hold(uint8_t on, uint16_t t)
{
    while (t >= line_left) {
        if (on)
            line_on += line_left;
        t -= line_left;
        line_put();
    }
    line_left -= (uint8_t)t;
    if (on)
        line_on += (uint8_t)t;
}

/* Keeps two frames ahead, with not much more than one of them in a call. */
void sound_fill(void)
{
    uint16_t start = wave_in;

    while (halves && ((wave_in - wave_out) & (WAVE - 1)) < 700 && ((wave_in - start) & (WAVE - 1)) < 350) {
        hold(!(halves & 1), half);
        if (!--halves && line_left != LINE_T)
            line_put();
    }
    speech_fill();
}

uint8_t sound_busy(void) { return halves || wave_in != wave_out; }

/* Writes send_n samples, 1 to 64, to the copper's list, from the low byte of the address in
 * its memory. A sample is the low byte of a MOVE, 4 bytes from the next one, and the sum of
 * a tone and the voice. */
static const uint8_t *send_wave;
static const int8_t *send_speech;
static uint8_t send_n, send_at;
static uint8_t rest[SAMPLES];
static const int8_t silence[SAMPLES];

static void samples_send(void) __naked __preserves_regs(iyl,iyh)
{
__asm
    ld hl,(_send_wave)
    ld de,(_send_speech)
    ld a,(_send_n)
    ld b,a
    ld a,(_send_at)
    ld c,a
samples_loop:
    ld a,c
    nextreg 0x61,a
    add a,4
    ld c,a
    ld a,(de)
    inc de
    add a,(hl)
    inc hl
    nextreg 0x60,a
    djnz samples_loop
    ret
__endasm;
}
/* The same in C:
static void samples_send(void)
{
    uint8_t n = send_n, at = send_at;

    do {
        ZXN_NEXTREGA(REG_COPPER_CONTROL_L, at);
        ZXN_NEXTREGA(REG_COPPER_DATA, *send_wave++ + *send_speech++);
        at += 4;
    } while (--n);
}
 */

/* A frame of samples, from the line that the beam comes to next. */
void sound_frame(void)
{
    uint16_t tones = (wave_in - wave_out) & (WAVE - 1), words = (speech_in - speech_out) & (WAVE - 1);
    uint16_t todo = frame_lines, line;
    uint8_t n;

    if (!tones && !words) {
        if (speaking)
            ++voice_late;
        if (quiet)
            return;
        quiet = 1;
    } else {
        quiet = 0;
        if (speaking && words < frame_lines)
            ++voice_late;
    }
    line = ((uint16_t)(ZXN_READ_REG(REG_ACTIVE_VIDEO_LINE_H) & 1) << 8 | ZXN_READ_REG(REG_ACTIVE_VIDEO_LINE_L)) + 3;
    if (line >= frame_lines)
        line -= frame_lines;
    while (todo) {
        n = 64 - ((uint8_t)line & 63);      /* to the end of 256 bytes */
        if (n > frame_lines - line)
            n = (uint8_t)(frame_lines - line);
        if (n > todo)
            n = (uint8_t)todo;
        if (tones) {
            if (n > tones)
                n = (uint8_t)tones;
            if (n > WAVE - wave_out)
                n = (uint8_t)(WAVE - wave_out);
        }
        if (words) {
            if (n > words)
                n = (uint8_t)words;
            if (n > WAVE - speech_out)
                n = (uint8_t)(WAVE - speech_out);
        }
        send_wave = rest;
        if (tones) {
            send_wave = wave + wave_out;
            wave_out = (wave_out + n) & (WAVE - 1);
            tones -= n;
        }
        send_speech = silence;
        if (words) {
            send_speech = speech + speech_out;
            speech_out = (speech_out + n) & (WAVE - 1);
            words -= n;
        }
        ZXN_NEXTREGA(REG_COPPER_CONTROL_H, 0xC0 | (uint8_t)(line >> 6));
        send_at = (uint8_t)(line << 2) + 3;
        send_n = n;
        samples_send();
        todo -= n;
        line += n;
        if (line == frame_lines)
            line = 0;
    }
}

/* A line of the copper's list: wait, then write the DAC. */
static uint16_t line_code[2];

void sound_start(void)
{
    uint16_t n;

    memset(rest, REST, sizeof rest);
    frame_lines = hz60 ? 262 : LINES;
    ZXN_WRITE_REG(REG_PERIPHERAL_3, ZXN_READ_REG(REG_PERIPHERAL_3) | 0x08);     /* the DACs on */
    sp_copper_mode(SP_COPPER_STOP);
    line_code[1] = SP_COPPER_MOVE(0x2D, REST);
    for (n = 0; n != LINES; ++n) {
        line_code[0] = SP_COPPER_WAIT(n, 0);
        sp_copper_load(n * 2, line_code, 2);
    }
    line_code[0] = SP_COPPER_HALT;
    sp_copper_load(LINES * 2, line_code, 1);
    sp_copper_mode(SP_COPPER_FRAME);
}
