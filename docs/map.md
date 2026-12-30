# The original

Crazy Golf by J. Dale, Mr. Micro, 1983, for a 48K Spectrum. The game is a BASIC program with two short routines in machine code. A Currah µSpeech unit, when there is one, speaks its phrases.

The player's file is `Crazy Golf.tzx`, 30395 bytes, with four files in standard blocks. `tools/map/map.json` has every byte of it, and `tools/map/check.py` decodes the items.

| In the file | Length | In memory | What |
|---|---|---|---|
| 70 | 13881 | 23755 | the BASIC program, with its variables from 13195 on |
| 13982 | 6912 | the screen | the loading screen |
| 20925 | 9270 | 50000 | the title, the font and the routines |
| 30226 | 168 | 65368 | 21 characters that the program draws itself (UDG) |

An address of the program is its place in the file plus 23685. One of the code block is the place plus 29075.

## The parts

- **Title**, 50000: a screen of 6912 bytes. 57100 copies it to the screen.
- **Font**, 58256: 96 letters from the space on. The digits 2 and Z have an unusual form. Some signs are tiles for the wipes and the obstacles.
- **UDG**, 65368: 16 arrows, the flag (the 17th, character 160), the hole (character 161), and three that nothing uses.
- **59100** moves the ball. It takes the 2 x 2 ball away with OVER, adds the bytes at 59250 and 59252 to its place, and puts it there. It leaves the new place in BC, and `RANDOMIZE USR` makes that the seed of RND.

## Tables

They are arrays in the variables that were saved with the program. A number has 5 bytes.

| Array | First number | What |
|---|---|---|
| x, y | 13438, 13484 | the colours of the paper and the border of each hole |
| a$ | 13530 | the arrow for each of the 16 directions |
| s, q | 13554, 13640 | the row and the column of the arrow in its box |
| j, k | 13726, 13812 | the step of the ball: up, and to the right |

A step is 0, 1 or 2 pixels in each way. Direction 13, straight to the right, has a step of 1, and the other straight ones have 2. So a ball to the right goes half as far.

## A game

There are 8 holes, with a par of 54 in total. The lines of hole `n` start at `n * 500 + 500`. Each sets the place of the ball, the character cell of the hole, and the par, and draws the course with PLOT, DRAW, CIRCLE and PRINT. Hole 4 does not set a par, so it has the one of hole 3.

Holes 3 and 8 have stones at places from RND: 36 of 2 x 2 pixels, and 30 of one pixel.

**Aim** (line 300). The program looks for a turn of the club, then three times for the range, the shot, and the next hole.

| Keys | Joystick | What |
|---|---|---|
| P, 9 | right | the next direction, 1 to 16 and round |
| O, 8 | left | the one before |
| W, 7 | up | the range 3 more, 250 at most |
| Q, 6 | down | the range 1 less, 76 at least |
| ENTER, 0 | fire | the shot |
| SPACE | | the next hole, for the par and 2 more strokes |

With a SHIFT, BASIC sees another character and does nothing. The range starts at 86 plus RND * 40, with its fraction. After 30 passes with no Q, a phrase tells the player to go on.

**Shot** (line 390). A part of the range is not used: 76, or a number from 66 to 85 when the range is above 140. The rest is the number of steps. So a range of 76 is a stroke with no movement. The range has its old value again when the ball stops.

**A step** (line 400). The ball moves. Then the program looks at two pixels on each axis on which it moves: 2 steps from the lower left pixel of the ball, and one step and one pixel from it. When one of them is set, that axis turns round. When the pixel after the step is in the character cell of the hole, the ball is in. Nothing slows the ball.

Faults that a player can see:

- The first step of a shot looks at nothing. A ball that lies at a wall can go through it.
- Only the lower left pixel of the ball counts, so it can touch things with its other side.
- The ball can come to the flag and bounce, because its pixels are set too.
- A ball that has gone through the outer wall can leave the screen. The program then stops with an error.
- A pixel that the ball covers when it goes over a line changes for good in some cases, because PLOT without OVER follows.

**Scores.** Each shot is one stroke, for the hole and in total. There are no other points, and no best score.

## Random numbers

RND of the ROM: the seed becomes `75 * (seed + 1) - 1`, modulo 65537, and the result is seed / 65536. The title sets the seed from the frame counter. Each step of the ball sets it from the place of the ball, `256 * y + x`. In order, a hole takes one number for the range, and those of its stones. A shot with a range above 140 takes one. A ball that is in takes one for the phrase.

## Times

In frames of 1/50 second.

| What | Time |
|---|---|
| a pass of the aim with no key | 21.3 |
| one of its three looks | 5.5, and 5.9 with a key for the range |
| a pass with a turn | 23 |
| from the key to the first step | 12.6 |
| a step | 4.1 |
| a bounce, each axis | 4.15 more |
| from the last step to the aim | 0.9 |
| the sound of a ball that is in | 78 |
| a pass of the title | 2.71 |
| the screen goes empty | 44 to 46 |
| "game over" stays | 147, then 250 more or a key |

## Sounds

All are BEEP. The number of cycles is the time multiplied by the frequency, to the nearest whole number. A very short BEEP is one cycle, which sounds as a click.

| Line | When |
|---|---|
| 352 | the next hole: 2 low tones |
| 398 | a shot: 4 short tones |
| 462, 472 | a bounce: one cycle at the pitch of the new step, -2 to 2 |
| 480 | the ball is in: 10 tones, 6 of them from DATA |
| 530 | the ball is on its place |
| 560 to 710 | a tone for each row of a wipe |

## Speech

A µSpeech speaks a string with the name `s$`. The program sets it 50 times. Three phrases are in lines that it never comes to: 7119, 8116 and 8200. The unit refuses the one of line 8111, because it has a digit. The phrases are for the title and its wait, the number and the par of a hole, a ball that is in (line 7110 on), a player who waits (line 8000 on), and the end.
