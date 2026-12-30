/* What the parts of the program share: the pages, main memory, and the calls into the
 * banks. The rules are in rules/rules.h. docs/map.md has the original. */
#ifndef GAME_H
#define GAME_H

#include <stdint.h>
#include <arch/zxn.h>

#include "mem/mem.h"
#include "spooge.h"
#include "bank.h"
#include "scenes.h"
#include "phrases.h"
#include "rules/rules.h"

/* --- pages above 11 ---------------------------------------------------------
 *
 * 18 to 27     Layer 2, 320 x 256
 * 28, 29       SPO/OGE: where the files are on the card
 * 32, 33       bank rules (16)
 * 34, 35       bank view (17)
 * 40 to 42     SPO/OGE: pages boot and disk, and the index of the pictures
 * 44, 45       bank splash (22), at the start only. Free after it, with old bytes in it
 * 46, 47       bank voice (23)
 * 48 to 51     the player's file, from its first byte
 * 52 to 58     the finished pictures: the title, and the small things
 * 60 to 69     the scene with nothing on it
 * 70           a packed page of a scene
 * 72 to 75     the tables of the voice, in banks waves (36) and noises (37)
 */
#define BANK_RULES    16
#define BANK_VIEW     17
#define BANK_SPLASH   22
#define BANK_VOICE    23
#define PAGE_L2       18
#define PAGE_TAPE     DATA_TAPE
#define PAGE_CLEAN    60
#define PAGE_WAVES    72
#define PAGE_PART     70            /* SCENE_LONGEST bytes at most */

#define VIEW          SP_BANK16(BANK_VIEW)
#define RULES         SP_BANK16(BANK_RULES)
#define VOICE         SP_BANK16(BANK_VOICE)

/* MMU2 and MMU3 are windows. A function that uses one maps it first, and nothing expects
 * to find it as it was. A read of the card needs page 11 in MMU3. */
#define WIN_A         0x4000        /* MMU2 */
#define WIN_B         0x6000        /* MMU3 */

/* The original's screen is at 32, 32 of the picture. */
#define FIELD_X       32
#define FIELD_Y       32U

/* --- main memory: sys.c ----------------------------------------------------
 * A tick is 1/50 second, at 60 Hz too. The times of the original are in hundredths. */

void sys_start(void);
extern volatile uint8_t ticks;
extern uint16_t clock;              /* ticks since the start */
extern uint8_t hz60;
void tick(void);                    /* shows the sprites, and waits for the next tick */
void spend(uint16_t hundredths);
extern uint16_t ticks_late;         /* ticks that came before the work was ready */

/* What the next interrupt sends: SPRITES sprites of 5 bytes. */
#define SPRITES       8
extern uint8_t sprite_bytes[SPRITES * 5];
extern volatile uint8_t picture_ready;

extern pic_t picture_at;            /* for pic_get, which cannot write to a bank */
extern uint8_t scenes_bad;          /* the scenes could not be read */
uint8_t scene_part(uint8_t scene, uint8_t part);    /* 0: the palette; 1 to 10: a page. To WIN_B, packed */

/* What the drawing functions take. */
extern uint16_t box_x;              /* in the picture */
extern uint8_t box_y, box_w, box_h, box_index;
extern uint8_t text_n, text_hue;    /* text_line at box_x, box_y */
extern char text_line[33];
extern uint8_t wipe_row, wipe_letter, wipe_ink, wipe_paper, scene;

/* --- main memory: keys.c ---------------------------------------------------*/

#define KEY_LEFT      0x01
#define KEY_RIGHT     0x02
#define KEY_UP        0x04
#define KEY_DOWN      0x08
#define KEY_FIRE      0x10
#define KEY_SKIP      0x20
#define KEY_START     0x40
void keys_poll(void);               /* once for each tick */
extern uint8_t keys_new;            /* went down, and nothing has asked for it yet */
uint8_t keys_take(uint8_t which);   /* those that are down, or went down since the last time */
void keys_forget(void);
uint8_t any_key(void);

/* --- main memory: sound.c --------------------------------------------------*/

void sound_start(void);             /* the copper's list */
void sound_frame(void);             /* from the interrupt */
void sound_fill(void);              /* makes samples ahead: once for each tick, and often in long work. It keeps MMU2 and MMU3 */
uint8_t sound_busy(void);
void sound_beep(int32_t time, int8_t pitch);    /* as beep, and does not wait for its end */
void say(uint8_t phrase);           /* SAY_*. Those before it go on to their end first */
uint8_t saying(void);               /* a phrase is not at its end */
extern uint16_t voice_late;         /* frames in which the voice had no samples ready */

/* --- bank voice: say.c -----------------------------------------------------*/

extern uint8_t voice_phrase;
extern char voice_text[PHRASE_LONGEST];
extern int8_t *voice_to;
extern uint16_t voice_n;
void *voice_start(void);
void *voice_make(void);

/* --- bank view: draw.c, the picture on Layer 2 ------------------------------*/

#define SCENE_TITLE   0             /* then the holes */

void *draw_start(void);             /* once */
void *draw_scene(void);             /* scene: to the clean pages */
void *draw_colours(void);           /* its palette */
void *draw_row(void);               /* wipe_row, 8 lines: from the clean pages */
void *draw_tiles(void);             /* wipe_row: wipe_letter in wipe_ink on wipe_paper */
void *draw_text(void);
void *draw_restore(void);           /* the box box_*, as in the scene */
void *draw_box(void);               /* the box box_*, in box_index */
#define ROWS          32

/* Indexes that every scene has: tools/art/scenes.py */
#define HUE_DARK      0
#define HUE_RED       8
#define HUE_BLUE      16
#define HUE_GREEN     24
#define HUE_GOLD      32
#define GAUGE         64
#define GAUGE_LIGHT   72
#define PEBBLE        80
#define BOX_DARK      83
#define BOX           84
#define BOX_LIGHT     85
#define TILE_MAGENTA  86
#define TILE_YELLOW   87
#define TILE_BLUE     88
#define TILE_WHITE    89

/* --- bank view: view.c, the sprites and the panel --------------------------*/

extern uint8_t show_ball, show_club, show_cup;
extern int16_t ball_from_x, ball_from_y;    /* where it was at the start of a step */
extern uint16_t ball_time, ball_whole;      /* how much of the step has gone by */
#define BALL_HIDDEN   0
#define BALL_THERE    1
#define BALL_FALLS    2             /* to 7: smaller each time */

void *view_start(void);             /* once */
void *view_sprites(void);           /* fills sprite_bytes. tick calls it */
void *view_things(void);            /* the arrow, the flag and the hole of this course */
void *view_texts(void);             /* the panel, to the clean pages and not on the screen */
void *view_numbers(void);
void *view_par(void);
void *view_gauge(void);
void *view_over(void);              /* the end of a game */

/* Calls from anywhere. A function in a bank takes nothing, and returns a byte or nothing. */
#define CALL(bank, f) sp_far16(f, bank)
#define ASK(bank, f)  ((uint8_t)(uint16_t)sp_far16(f, bank))

#endif
