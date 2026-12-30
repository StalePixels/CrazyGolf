/* Start-up, then the title and the games. The times are the original's, in hundredths of
 * a tick: docs/map.md. */
#include <stdint.h>
#include <arch/zxn.h>
#include <intrinsic.h>

#include "game.h"
#include "splash/splash.h"

uint8_t program_runs;                   /* for the tests: 0xA5 when the memory is set up */
uint8_t game_state;                     /* for the tests: STATE_* */
enum { STATE_START, STATE_TITLE, STATE_HOLE, STATE_AIM, STATE_ROLL, STATE_HOLED, STATE_OVER };

/* ---- wipes ---- */

/* The original has 22 rows, and here are 32. Row n of the original is these. */
#define ROW_FIRST(n)  ((uint8_t)((uint16_t)(n) * ROWS / 22))

static void tiles(uint8_t n, uint8_t letter, uint8_t ink, uint8_t paper)
{
    uint8_t row, end = ROW_FIRST(n + 1);

    wipe_letter = letter;
    wipe_ink = ink;
    wipe_paper = paper;
    for (row = ROW_FIRST(n); row != end; ++row) {
        wipe_row = row;
        CALL(VIEW, draw_tiles);
    }
}

static void clear_screen(void)
{
    uint8_t n;

    for (n = 0; n != 22; ++n) {
        tiles(n, ' ', 0, BOX_DARK);
        spend(208);
    }
}

/* From the top, on the empty screen. */
static void scene_show(uint8_t quick)
{
    CALL(VIEW, draw_colours);
    for (wipe_row = 0; wipe_row != ROWS; ++wipe_row) {
        CALL(VIEW, draw_row);
        sound_fill();
        if (!quick)
            spend(100);
    }
}

#define SOUND_TIME    131               /* 0.002 seconds, FIXED */

/* ---- the title ---- */

static void title(void)
{
    static const struct { int16_t at; uint8_t phrase; } calls[7] = {
        { 150, SAY_686 }, { 250, SAY_687 }, { 350, SAY_688 }, { 450, SAY_686 }, { 600, SAY_687 }, { 700, SAY_688 }, { 850, SAY_689 }
    };
    int16_t passes = 0;
    uint8_t n, call = 0;

    say(SAY_615);
    clear_screen();
    say(SAY_630);
    scene = SCENE_TITLE;
    CALL(VIEW, draw_scene);
    for (n = 0; n != 22; ++n) {
        tiles(n, '#', TILE_WHITE, TILE_BLUE);
        spend(157);
    }
    for (n = 22; n--; ) {
        tiles(n, ' ', 0, BOX_DARK);
        spend(157);
    }
    scene_show(1);
    say(SAY_650);
    game_state = STATE_TITLE;
    keys_forget();
    while (!keys_take(KEY_START)) {
        spend(271);
        ++passes;
        if (passes == calls[call].at) {
            say(calls[call].phrase);
            if (++call == 7) {
                call = 0;
                passes = -150;
            }
        }
    }
    seed = clock;                       /* RANDOMIZE takes it from the frames */
    for (n = 0; n != 22; ++n) {
        tiles(n, '\'', TILE_BLUE, TILE_YELLOW);
        sound_beep(SOUND_TIME, 48 - n);
        spend(190);
        sound_beep(SOUND_TIME, n);
        spend(195);
    }
    for (n = 22; n--; ) {
        tiles(n, ' ', 0, BOX_DARK);
        sound_beep(SOUND_TIME, 48 - n);
        spend(190);
        sound_beep(SOUND_TIME, n);
        spend(195);
    }
}

/* ---- a hole ---- */

static const uint8_t hole_phrase[8] = { SAY_1055, SAY_1575, SAY_2040, SAY_2520, SAY_3085, SAY_3503, SAY_4085, SAY_4575 };

static void hole_begin(void)
{
    game_state = STATE_HOLE;
    show_ball = show_club = show_cup = 0;
    strokes = 0;
    clear_screen();
    say(SAY_7000);
    CALL(RULES, course_draw);
    scene = hole;
    CALL(VIEW, draw_scene);
    sound_fill();
    CALL(VIEW, view_texts);
    say(hole_phrase[hole - 1]);
    scene_show(0);
    CALL(VIEW, view_numbers);
    CALL(VIEW, view_par);
    CALL(VIEW, view_gauge);
    show_club = show_cup = 1;
    ball_from_x = ball_x;
    ball_from_y = ball_y;
    show_ball = BALL_THERE;
    rules_arg = PART_READY;
    CALL(RULES, course_sound);
    keys_forget();
}

static void nag(void)
{
    static const uint8_t phrase[10] = { SAY_8100, SAY_8110, SAY_8120, SAY_8130, SAY_8140, SAY_8150, SAY_8160, SAY_8170, SAY_8180, SAY_8190 };
    uint8_t n = RND_TIMES(10);

    say(phrase[n]);
    if (n == 0)
        say(SAY_8110);
    if (n <= 1)
        say(SAY_8111 + RND_TIMES(5));
    if (n == 5)
        say(SAY_8155);
    if (n == 9)                         /* RND > .8, and then RND > .5 */
        say(rnd() > 52428U ? SAY_8195 : rnd() > 32768U ? SAY_8196 : SAY_8197);
}

/* Waits, but not when a key goes down: a tap has its effect at once. */
static uint8_t wait_keys(uint16_t hundredths)
{
    for (; hundredths > 100; hundredths -= 100) {
        spend(100);
        if (keys_new)
            return 1;
    }
    spend(hundredths);
    return keys_new;
}

#define NAG_TIME      638               /* ticks */

/* Returns KEY_FIRE or KEY_SKIP. A pass of the original looks once for a turn, and three
 * times for the rest. */
static uint8_t aim(void)
{
    uint8_t k, n;
    uint16_t since = clock;

    game_state = STATE_AIM;
    for (;;) {
        k = keys_take(KEY_LEFT | KEY_RIGHT);
        if (k) {
            rules_arg = k & KEY_RIGHT ? 1 : 255;
            CALL(RULES, club_turn);
        }
        wait_keys(k ? 650 : 490);
        for (n = 0; n != 3; ++n) {
            k = keys_take(KEY_UP | KEY_DOWN | KEY_FIRE | KEY_SKIP);
            if (k & KEY_FIRE)
                return KEY_FIRE;
            if (k & KEY_SKIP)
                return KEY_SKIP;
            if (k) {
                rules_arg = k & KEY_UP ? 1 : 0;
                CALL(RULES, range_change);
                CALL(VIEW, view_gauge);
                if (k & KEY_DOWN)
                    since = clock;
            }
            if (wait_keys(k ? 588 : 546))
                break;
        }
        if (clock - since >= NAG_TIME) {
            nag();
            since = clock;
        }
    }
}

/* Returns 1 when the ball is in. */
static uint8_t shot(void)
{
    uint8_t what = 0;

    game_state = STATE_ROLL;
    CALL(RULES, shot_start);
    CALL(VIEW, view_numbers);
    spend(530);
    rules_arg = PART_SHOT;
    CALL(RULES, course_sound);
    while (steps_left > 0) {
        ball_from_x = ball_x;
        ball_from_y = ball_y;
        ball_time = 0;
        ball_whole = 410;
        what = ASK(RULES, shot_step);
        if (what & STEP_LOST) {
            show_ball = BALL_HIDDEN;
            ball_from_x = ball_x;
            ball_from_y = ball_y;
            spend(5000);
            show_ball = BALL_THERE;
            break;
        }
        spend(410);
        if (what & STEP_HOLED)
            return 1;
        if (what & STEP_BOUNCE_X) {
            sound_beep(197, step_x);    /* 0.003 seconds: one cycle */
            spend(415);
        }
        if (what & STEP_BOUNCE_Y) {
            sound_beep(197, step_y);
            spend(415);
        }
    }
    CALL(RULES, shot_end);
    spend(93);
    keys_forget();
    return 0;
}

static void holed(void)
{
    uint8_t n;

    game_state = STATE_HOLED;
    /* it goes to the middle of the hole, and down */
    ball_from_x = ball_x;
    ball_from_y = ball_y;
    ball_x = (cup_col << 3) + 3;
    ball_y = 175 - ((cup_row << 3) + 4);
    ball_time = 0;
    ball_whole = 600;
    spend(600);
    for (n = BALL_FALLS; n != BALL_FALLS + 6; ++n) {
        show_ball = n;
        spend(200);
    }
    show_ball = BALL_HIDDEN;
    rules_arg = PART_HOLED;
    CALL(RULES, course_sound);
    say(SAY_7100);
    n = RND_TIMES(10);
    say(n ? SAY_7110 + n - 1 : SAY_7110);
    spend(500);
}

static void play(void)
{
    total = 0;
    for (hole = 1; hole != 9; ++hole) {
        hole_begin();
        for (;;) {
            if (aim() == KEY_SKIP) {
                total += par + 2;
                CALL(VIEW, view_numbers);
                rules_arg = PART_SKIP;
                CALL(RULES, course_sound);
                break;
            }
            if (shot()) {
                holed();
                break;
            }
        }
    }
    hole = 8;
}

static void over(void)
{
    uint16_t n;

    say(SAY_550);
    say(SAY_551);
    CALL(VIEW, view_over);
    game_state = STATE_OVER;
    spend(14700);
    keys_forget();
    for (n = 250; n && !any_key(); --n)
        spend(100);
    show_ball = show_club = show_cup = 0;
    for (n = 0; n != 11; ++n) {
        tiles((uint8_t)n, '&', TILE_MAGENTA, TILE_BLUE);
        tiles(21 - (uint8_t)n, '&', TILE_MAGENTA, TILE_BLUE);
        sound_beep(SOUND_TIME, (int8_t)n);
        spend(375);
    }
    for (n = 11; n--; ) {
        tiles(10 - (uint8_t)n, ' ', 0, BOX_DARK);
        tiles(11 + (uint8_t)n, ' ', 0, BOX_DARK);
        sound_beep(SOUND_TIME, (int8_t)n);
        spend(380);
    }
}

int main(void)
{
    intrinsic_di();
#ifndef NO_SPLASH
    sp_far16(splash_show, SP_BANK16(BANK_SPLASH));
#endif
    ZXN_NEXTREG(REG_TURBO_MODE, 0x03);      /* 28 MHz */
    sp_far8(boot_run, SPO_PAGE_BOOT);
    load_group(GROUP_TAPE);
    CALL(RULES, rules_start);
    CALL(VIEW, view_start);
    sys_start();
    ticks_late = 0;
    spend(15000);                           /* the loading screen stays for a moment */
    CALL(VIEW, draw_start);
    scene = SCENE_TITLE;
    CALL(VIEW, draw_scene);                 /* for its colours */
    CALL(VIEW, draw_colours);
    program_runs = 0xA5;
    for (;;) {
        title();
        play();
        over();
    }
}
