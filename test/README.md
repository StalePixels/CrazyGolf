# Tests

`test/rules` compares the rules with the original. It compiles `src/rules` on this computer, and runs the player's own copy of the original in a small 48K Spectrum, `test/spectrum`. `test/next` runs the NEX in an emulator. `test/speech/speech.py` is the voice on this computer.

The tests find what they need in variables of the shell:

| Variable | What it is |
|---|---|
| `CG_ROM` | the ROM of a 48K Spectrum, 16384 bytes |
| `CG_ORIGINAL` | the original, `Crazy Golf.tzx` |
| `PINESY_HARNESS` | the folder of pinesy-harness, for `test/next` |
| `CG_IMAGES` | a folder for SD card images, for `test/next` |

A C compiler with the name `cc` and Python with Pillow are needed too.

## The rules

```
python3 test/rules/run.py courses       the pixels of each hole, with the same seed
python3 test/rules/run.py sounds        each tone: its cycles and its pitch
python3 test/rules/run.py shots 25 3    25 shots on hole 3. With no hole: all of them
```

`shots` compares the ball after every step, and all pixels after every shot. The holes do not depend on each other, so run them at the same time.

## The program

```
python3 test/next/run.py test/next/steps/holes.steps 100
```

A file of steps has the keys, and what to write or show at which tick. `test/next/drive.lua` has the list of commands. The second number is how many seconds the machine runs at most. The output and the pictures go to `build/test/next`. With `--debug` it takes the debug build.

- `holes`: every hole, the end of a game, and the title again.
- `shot`: a shot on hole 1. Then `python3 test/next/shot.py` compares each step with the rules on this computer, and counts late ticks.
- `holed`: a ball that goes in, and the next hole.
- `voice`: run it with `CG_VOICE=1`. Then `python3 test/next/voice.py` compares every sample of the voice with the C form of the framework's `speech` folder on this computer, and lists the phrases. `voice_late` counts the frames with too few samples: a phrase that starts can add one.
- `time`: 500 ticks take about 10 seconds. With `CG_60=1` the machine runs at 60 Hz, and the time is the same.

`run.py missing` starts the program with no original on the card. With WiFi it gets the file from the server.

## The original in other files

`python3 test/leaks.py` looks for data, texts and code of the original in the NEX and in every file that git would take. `python3 tools/map/check.py` decodes the original by its map.
