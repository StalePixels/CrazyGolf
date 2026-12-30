# CrazyGolf

A NEX program for the ZX Spectrum Next, written in C for z88dk with zsdcc. It uses
the framework at `lib/gitinit2gameshit` (the `sp_` functions).

## Where to read

- The framework's `README.md`, then `docs/tools.md` and `docs/getting-started.md`.
- One doc per library folder in the framework's `docs/`. Read a folder's doc
  before you call its functions: it gives each function's arguments, the MMU
  slots and registers it changes, the library functions it calls, and where it
  may be linked.

## How this project is built

- `Makefile` is the hand-written build. It includes `banks.mk`.
- `banks.mk` belongs to `sp.py`. Do not edit it; run `sp.py` to change it.
- `src/main.lst` lists the files compiled into main memory. Each bank has
  `src/<bank>/<bank>.lst`. Paths in a `.lst` are relative to the `.lst`.
  A line `@path.lst` takes in another list; `sp.py lib add` writes one for a
  library function with a list of its own (the framework's docs/tools.md).
- `make` builds `build/debug/CrazyGolf.nex`. `make release` builds `build/release/CrazyGolf.nex`,
  with zsdcc's slower, deeper register allocator search. Each type builds only
  what changed in its own folder: change type without `make clean`.

## Use sp.py, not hand edits

`sp.py` is `lib/gitinit2gameshit/tools/sp.py`. Run it from this directory.

- `sp.py bank add NAME NUMBER` makes a 16K bank and adds it to `banks.mk`.
  `sp.py bank add NAME PAGE --page` makes an 8K page instead.
- `sp.py bank list` shows main memory and the banks, with their files.
- `sp.py lib add FUNCTION BANK` adds a library function, and every library
  function it calls, to a list. `BANK` is a bank name, a bank number, a page
  name, or `main`. Read its warnings: they quote the doc rules about where the
  function may be linked.
- `sp.py core set VERSION` states the core version the project requires, for
  example 3.03.03. A framework folder that needs a newer core stops the build.
- `sp.py check` compiles every framework file.
- `sp.py size` lists the bytes that each bank and page uses and has free, after
  a build. With a bank or page name, or `main`, it lists what is in it.
- `sp.py trk compile SONG.spm --out FILE` compiles a song for the music player,
  the framework's `tracker` folder (`docs/tracker.md`).
- `sp.py say "TEXT"` changes English into the symbols that the framework's
  `speech` folder speaks (`docs/speech.md`).

Your own `.c` files go in the `.lst` of the bank, or of main memory, where they
belong. Code in a bank runs at 0xC000; call it from main memory with `sp_far16`
or `sp_far16_ptr`. Code in a page runs at 0xC000 too; call it with `sp_far8` or
`sp_far8_ptr` (see the framework's `docs/mem.md`).

## The original game

The program reads its graphics and data from the original files on the SD card.

**Nothing of the original goes into git, the NEX or a release zip**: no code, no
data, no picture made from it. `.gitignore` covers the original files and the
finished PNGs. Masks and palettes are tracked.

- `game.cfg` has the original files, their size and CRC32, the server, the
  start-up screen's text and colours, and the place of the loading screen.
  `tools/config.py` checks it and writes `src/config.h`.
- A `.z80` file is unpacked to RAM at start-up, from its `page` in `game.cfg` on.
  A place in it is a place in the unpacked memory, in every table, tool and call.
  `tools/originals.py` gives the tools those bytes.
- `src/spooge.h` has the memory plan, the results and the start-up.
- `src/disk/disk.h` is the interface for the game: load a group of pictures and
  its data, load a palette, find a picture, read any bytes of an original file.
- `gfx/pictures.json` has the tables of the pictures and the data.
  `tools/pack.py` writes `src/disk/pics.h` and `src/disk/regions.h` from it.
  `gfx/README.md` describes the tables, the masks and `tools/masks.py`.
- `spooge.mk` has the build rules for all of these. The `Makefile` includes it.

Do not edit `src/config.h`, `src/disk/pics.h` or `src/disk/regions.h`: `make`
writes them. A change to the tables can change the numbers in them.

The pages `boot` (40) and `disk` (41) run at 0xC000. Main memory calls them with
`sp_far8` and `sp_far8_ptr`, and a request or a file name for them is in main
memory. The start-up runs with interrupts off. `src/boot/net.lst` has the
network functions, and `make` leaves it out when no file has an `nbn_path`.

RAM from page 48 up is the game's. `gfx/pictures.json` gives out the pages that
the original's data and pictures use, and `game.cfg` those of a `.z80`.
`src/spooge.h` has the ones below.

## This game

`docs/map.md` describes the original: its data, its rules and its times. `tools/map/map.json` has every item, and `tools/map/check.py` decodes them.

| Place | What is there |
|---|---|
| `src/main.c` | the flow: title, holes, aim, shot, end. All times |
| `src/rules/` | bank 16: `course.c` the pixels of a course, `shot.c` the club and the ball. `state.c` is in main memory |
| `src/view/` | bank 17: `draw.c` Layer 2 and the wipes, `view.c` the sprites and the panel |
| `src/sys.c` | the interrupt, the clock, bytes of the files |
| `src/tone.c`, `src/sound.c` | BEEP as cycles, and the cycles as samples that the copper writes to a DAC |
| `src/voice/` | bank 23: `say.c` takes a phrase from the player's file, and the framework's `speech` folder makes its samples. Banks 36 and 37 have the tables of the voice |
| `src/keys.c` | the keys and the joystick |
| `src/splash/` | bank 22: the Stale Pixels splash, the first thing that `main` calls. Its bank is free after it |

`src/game.h` has the table of pages, and what the parts give each other.

- **The course comes from the player's file.** `src/rules/course_table.h` says which PLOT, DRAW and PRINT to do, with the places of their numbers in the file. `tools/map/courses.py` writes it, and `src/phrases.h`, from the original. The lines of arcs and circles are in the table: the tool runs them in the ROM. Never write a number of a course in the source.
- **The ball bounces off pixels that nobody sees.** `course.c` keeps the original's screen, one bit for each pixel, with its texts and digits. What is on Layer 2 has no effect on the ball.
- **Rules never draw.** They compile on any computer, and `test/rules` compares them with the original. Run it after each change of `src/rules` or `src/tone.c`.
- **A tick is 1/50 second.** `spend` takes hundredths of a tick and keeps the rest. At 60 Hz the interrupt leaves out one frame in six.
- **A hole draws RND in the original's order.** A new use of `rnd` changes the stones and the shots after it.
- **MMU2 and MMU3 are windows.** Each function that uses one maps it first. A read of the card needs page 11 in MMU3.
- **Main memory is nearly full.** The stack is under 0xBFE0. Look at `__BSS_END_tail` in the link map after a change, and keep large buffers in pages.
- **The splash has private art.** `src/splash/keys.bin` and `keys.h` are not in git, and must never be in a public repository. The release NEX has the splash. Where the two files are missing, `make` builds the game with no splash. A copy of the splash comes from `StalePixels/splash`, and its `AGENTS.md` says how to take a newer one.
- **Phrases have numbers.** `say(SAY_n)` puts the phrase of line `n` in a queue. The text is the original's `s$` in the player's file, with the symbols of a uSpeech. `src/voice/phrase_table.h` has the places, and `tools/map/courses.py` writes it. Write no phrase in the source.
- **Two rings make the sound.** `wave` has the tones and `speech` has the voice, and the interrupt adds them. A new tone empties `wave` only. Long work calls `sound_fill` often, or the voice stutters: `voice_late` counts the frames in which it had too few samples.

### The picture

Layer 2 is 320x256, and the original's screen starts at 32, 32. `data/scenes.bin` has the title's scene and the eight holes, packed, with a palette each. The program loads one when it starts, unpacks it to `PAGE_CLEAN`, and copies it to Layer 2. A text goes away with a copy from there.

`tools/art/scenes.py` paints all of it. `course.py` reads where the walls and the blocks are, `holes.py` paints the holes, `screens.py` the title, the loading screen, the arrows, the flag and the hole, and `paint.py` has the brushes. A wall is 3 pixels wide round the original's line. After a change:

```
python3 tools/art/scenes.py
tools/masks.py palette title art/title/screen.png
tools/masks.py palette things art/things/flag.png
tools/masks.py palette loading art/loading/screen.png
tools/masks.py make
```

The program itself paints with the indexes below 96: `fixed` in `scenes.py` and the names in `src/game.h`. Change both.

Letters are the original's bits with colours by row. They have no mask, because each text gets its colour when it is drawn. The ball and its shadow are ours.

### What is not as in the original

- The ball moves over its step pixel by pixel, not all at once.
- A key that goes down has its effect at once. A key that stays down repeats at the original's rate.
- A ball that leaves the screen goes back to where the shot began, and the stroke counts. The original stops with an error.
- A course is there after a wipe. The original draws it line by line.
- The seed of a game comes from the moment when it starts, not from when the title came.
- The hole number is on a flag under the card.
- The game speaks with no uSpeech, and in a voice of its own.
- The phrase of line 8111 is heard. A uSpeech refuses it, because of a digit in it. The voice leaves the digit out.
