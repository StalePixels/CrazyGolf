# Crazy Golf

Crazy Golf by J. Dale (Mr. Micro, 1983), enhanced for the ZX Spectrum Next with [SPO/OGE](https://github.com/StalePixels/SPOOGE). Eight holes, a par of 54, and walls that send the ball back.

You get new pictures for the title and every hole, a ball that moves pixel by pixel, and the original's courses, tones and rules. The original could speak with a Currah µSpeech. This one speaks on every Next, and says the same things.

## What you need

- A ZX Spectrum Next.
- The original, `Crazy Golf.tzx`, 30395 bytes. Put it in the folder of the NEX. When it is not there, the program downloads it with WiFi.

The graphics, courses, letters, tables and spoken phrases come from that file. The program does nothing without it.

## Controls

| Key | Joystick | What it does |
|---|---|---|
| A | fire | starts a game |
| O or 8 | left | turns the club to the left |
| P or 9 | right | turns the club to the right |
| W or 7 | up | a longer shot |
| Q or 6 | down | a shorter shot |
| ENTER or 0 | fire | plays the shot |
| SPACE | | goes to the next hole, for the par and 2 more strokes |

The dial shows where the club hits the ball. The arrow points the way that the ball goes. A shot with the shortest range counts as a stroke and moves nothing.

The joystick is a Kempston or an MD pad in port 1.

## Build it

You need git, make, Python 3.9 or later, and Docker with the image `z88dk/z88dk:latest`.

```
git submodule update --init
make release
```

The program is `build/release/CrazyGolf.nex`. The build does not need the original.

`docs/map.md` describes the original. `AGENTS.md` describes how this program works, and `test/README.md` the tests.

## Licence

The framework in the program, Git Init to Games Hit, is Copyright (c) 2026 Xalior/Stale Pixels, under the [MIT licence](https://github.com/StalePixels/gitinit2gameshit/blob/main/LICENSE).
