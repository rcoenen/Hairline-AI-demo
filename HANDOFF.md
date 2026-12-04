# Hairline: handoff

A C64 demo in early prototyping. This file carries over conversations from 2026-12-01 to 2026-12-03.
Status: a 20-second sketch runs (`src`, see "Sketch 02" below). It writes the word,
pulls it into a horizon, breathes, and folds it into a window with rain. It has one SID voice.
Rob has not watched or heard it yet. One-line concept approved 2026-12-01.

## Decided

- Title: **Hairline**
- Folder: `/Users/rcoenen/Dev/C64/Hairline-AI-demo`
- A real C64 program (6502 assembly), not a browser imitation
- Art direction leads. Rob's note on an effects-first pitch: "a demo is all about art though"

Everything below marked *proposal* is Claude's idea and still open to change.

## Concept (proposal)

One thin line never leaves the screen. Each scene's effect exists only because the line
encloses or carries it. The line has been holding the world together, and at the end it
fractures, letting everything spill out.

The rules that make it one work instead of a list of effects:

1. The line is always present and always continuous until the fracture.
2. No cuts and no fades to black. Every transition is the line becoming something else.
3. Effects run inside the line's shapes, or on the line itself.
4. The line's shape is driven by the same values that drive the SID.
5. Empty space is allowed. Contrast is what makes the dense moments land.
6. If a trick is impressive but the scene doesn't need it, it goes.

### Beat sheet (proposal, about 2:30)

| # | Line becomes | What happens | Sound |
|---|---|---|---|
| 0 | One pixel, then the word *hairline* in a single stroke | The word pulls straight | One sustained note |
| 1 | Horizon | Slight breathing, almost nothing else | Drone, the line is the waveform |
| 2 | Window frame | Weather inside the frame only | Pulse enters |
| 3 | Waveform | The line shows what the voices are doing | Full arrangement |
| 4 | Street and roofline | Parallax below and behind the line, lit windows | Melody |
| 5 | Profile of a face | Held still. It looks at us, or nearly | Arrangement thins out |
| 6 | Flat line, then the crack | The enclosed things from 2 to 5 spill out | Filter opens, then silence |

The last image is undecided.

## What we learned from other demos

Method: muted stills from YouTube captures, 25 to 36 evenly spaced frames per sheet. That
shows composition and structure. It does not show motion or music sync. Nothing was heard.

- **Edge of Disgrace** (Booze Design, 2008): an odd outline draws itself on an empty screen,
  a portrait fills in around it, and an effect plays inside it. Colour changes constantly.
  The repeated grammar is what unifies it: outline, fill, effect, erase. Whole seconds of
  flat colour. https://www.youtube.com/watch?v=rEZGt7aaIG4
- **Comaland 100%** (Censor Design & Oxyron, 2015): scenes connect as places. A wireframe ship
  outside is followed by a cockpit looking out. https://www.youtube.com/watch?v=DzQVECn3tY8
- **Deus Ex Machina** (Crest & Oxyron, 2000): a gallery of showpieces. Pictures break into
  tiles and reassemble. https://www.youtube.com/watch?v=krkP29F9AFE
- **A Mind Is Born** (Linus Akesson, 2017, 256 bytes): one evolving texture. Driven by the
  soundtrack. One counter is the clock, sweeps the filter and animates a colour.
  https://linusakesson.net/scene/a-mind-is-born/

Rejected idea: a BASIC screen that comes apart and returns at the end. Deus Ex Machina opens on
a scattered BASIC screen and A Mind Is Born ends on the boot screen.

## Originality

Study structure, then make our own. No graphics, tunes, logos, characters or code from others.

- **La Linea is the big risk.** Osvaldo Cavandoli's cartoon figure is a single line, and Breeze
  made a C64 tribute to it in 2002. So: no line-man, no mumbling, no hand of the artist. Our
  line is landscape and structure, not a character. Scene 5 must not become a cartoon profile.
  https://setsideb.com/category/indies/demoscene/
- **Edge of Disgrace** also draws outlines that effects live in, and also shows faces. Ours must
  differ: the line never erases, and it carries the transitions.
- **White Lines** (Plush, 2023) was found by name only. Watch it before finalising the look.
  https://csdb.dk/release/index.php?id=232984
- A CSDb release search for "hairline" returned nothing on 2026-12-01. Pouet was not checked.

## Measured: line prototype, 2026-12-01

`proto/01_line/line.asm`, PAL, 320 columns, 144 px tall, double buffered, no music. Cycle counts
are CIA timers around erase + generate + draw, so they include badlines and IRQs in that time.

| Scene | Worst seen | Update rate | Line pixels | Limits |
|---|---|---|---|---|
| Horizon, slope at most 1 | 16,798 | 50 fps | 320 | Amplitude 14, stays in one 48 px band |
| Waveform, any slope, 3 bands | 65,899 | 12.5 fps | 650 to 705 | Straightforward code, not optimised |

- The horizon fits but leaves about 2,850 cycles. The 12,800 estimate below was too low for this code.
- Unbroken check: 90 of 90 frames passed (`tools/check_line.py`, no gap between columns). Stop VICE
  with the beam in the lower border. Mid-screen stops mix two frames and look broken
  (`tools/tearscan.py` shows the fault moving with the beam).
- Layout: char mode, 3 charsets split by raster, so each pixel column is linear in y in a band.
- Not tried: unrolled per-column speedcode, erase by cell range, cheaper steep runs, slope cap of 1
  for the waveform.

## Sketch 02: the first 20 seconds, 2026-12-03

Why: Rob asked what makes this demo special. The honest answer was "nothing built yet", so
this sketch tests the core idea cheaply. Does one line becoming the next thing carry any
feeling? Rob's verdict is the next step.

### Run it

```sh
tools/build_prg.sh --preview        # generator + ACME -> build/hairline.prg, preview PNGs
x64sc -pal -autostart build/hairline.prg # WITH SOUND: one low pulse note from second 1
```

Claude only ever ran it muted. Nobody has heard the sound yet.

### What it shows (seconds after the program starts)

| Time | Picture | Sound (filter cutoff follows it) |
|---|---|---|
| 0 to 1 | One pixel | Silent, the note's gate opens at 1 s |
| 1 to 6 | One stroke writes *hairline* in cursive | Brighter as the pen goes higher |
| 6 to 7 | Two taps dot the i's | Settles |
| 7 to 9 | Thread pulled from both ends; the middle of the word lets go last; the dots fall into it | Drains darker |
| 9 to 13 | Horizon at y 128 breathes twice, 4 px at most | Swells with each breath |
| 13 to 15.5 | Folds like paper: sides swing up, then the tips bend in and meet | Opens up |
| 15.5 to 20 | Window 96 x 64 lights from the bottom row up; rain inside | Slow wobble |

After 20 s it holds the window with rain.

### How it is built

- `tools/gen_hairline.py` makes all shapes in Python: the word as Catmull-Rom curves through
  hand-set control points (our own design, no font), the pull, breath and fold as functions.
  It writes one 8-byte record per 25 Hz tick: either "first n points of the word", or a
  pointer to a point stream, plus the cell box to clear, rain, and window light. It also
  writes 50 Hz filter cutoff and pulse width tables. `--preview` draws every tick with the
  same line algorithm into `build/frames/` and `build/sheet.png`.
- `src/hairline.asm` (ACME) is the player. Two hires bitmaps sit in VIC banks 1 and 2
  and are swapped in the IRQ at raster line 252. The time comes from the IRQ frame counter, so
  slow renders drop frames instead of drifting from the music. Lines are Bresenham with both
  ends drawn and x stored halved (2 px grid). Erasing is either clearing the old cell box or
  redrawing the old line with zeros; the generator picks the cheaper per tick (bit 7 of r0).
  Rain drops are made at run time.
- Memory: code $0801 to $115a (limit $1400), records $1400, sound $2400 and $2800, word $2c00,
  streams from $2e00, about 10 KB. The two bitmaps are at $6000 and $a000; render counts are at $c000.

### Measured (VICE 3.10 PAL, renders per second; 25 means every tick)

| Part | Rate | Notes |
|---|---|---|
| Writing | 50 | Only the new piece of the word is drawn |
| Pull | about 15, worst 12 at the start | 922 px of word in about 200 segments; the slowest part |
| Breath, fold, window with rain | 22 to 25 | The fold dipped to about 12 before the two fixes below |

Correctness: `tools/shots.py` screenshots VICE every 0.5 s and compares each shot with the
preview frames. Every shot from 0 to 20 s matched with 0 wrong pixels, on the build before the
last tolerance change. Re-run it once on the current data.

### What we learned

- **Costs, roughly:** each segment carries 150 to 180 cycles of setup, and each pixel costs
  about 45 to draw. Clearing an 8x8 cell costs about 72. Many short segments cost more than
  long lines.
- **Simplify every frame offline.** Dropping points on straight runs made the horizon and
  fold cheap. The tolerance must be above 1 px, because the 2 px x grid makes straight rods
  zigzag and kills the gain.
- **Erasing:** a bounding box is cheap for compact shapes and wasteful for big thin ones,
  such as the fold's U. Choose per frame from a cost estimate.
- **Legibility:** cursive "ai" reads as "w" without the i-dots. The dots are now pen taps that
  fall into the line. This is the only place the line is not one stroke.
- **The pull:** unwinding the stroke's angles looked chaotic. Pulling from both ends, with the
  middle last, reads as a thread drawn out.
- **Testing:** a Python preview using the same algorithm, plus pixel comparison against VICE,
  catches drawing bugs exactly. A VICE screenshot taken mid-frame shows the new picture above
  the beam and the previous one below it. Small mismatches in the lower rows are that, not bugs.
- **Reading memory:** `tools/vice_peek.py` reads memory through VICE's remote monitor once a
  marker appears. BASIC uses low zero page before the program starts, so a counter there
  alone is not proof the program is running.
- **ACME gotchas:** `LXA` is an opcode name, so it can't be a label. `!if` cannot use a symbol
  defined later in the file.

### Open (sketch)

- Rob watched it with sound on 2026-12-03: "great opening". The ending (the window just holding
  with rain) is where the sketch stops, not a designed ending.
- Rob, 12-04: the window part reads as "just a blue box", and the sound is monotone. He wants
  text that says what we are looking at, written by the line (approved: "Line writes it").
  Alphabet draft: `tools/script_font.py`, specimen in `build/font_specimen.png`. Numbers read
  better spelled out ("nine hundred pixels") than as digits.
- Rob, 12-04: the blue window has no value, technically or artistically. Removed. Since 12-04
  the sketch runs 32 s: after the breath, the horizon rises into three captions standing on it
  ("this is one line", "it never lifts.", "no font. no sprites."), which sink back in turn.
  The C64 computes caption heights itself (quarter-square multiply, `drawcap`). Pixel check:
  0 wrong from 3 to 36 s. Rob also asked for a loader-style flashing border at the start and
  white/yellow fading colours in the line: not built yet.
- Ending (Rob approved, 12-04): a fourth caption, "thanks for watching", sinks; the line then
  shrinks from both ends into the pixel the pen started from, which blinks twice and goes
  out. The note is released as the line arrives (`GATEOFF`), and volume goes to 0 1.2 s later
  (`MUTE`). The sketch is now 41.8 s. The sound tables are one value per 25 Hz tick, and caption
  height is stored in 32 steps. Pixel check: 0 wrong in 67 shots from 14 to 47 s. Nobody has
  heard the ending yet.
- Rob, 12-04: "ending works!" Added the credit as two captions, "written by" and
  "claude opus 5.5" (Rob wants digits, not words). The 5 has a tapped top bar and climbs in from
  the left, so its belly stays open; it reads, but not beautifully. Also added a flash-out when
  the last pixel goes out: the screen is blanked and the border cycles 1 7 1 13 3 14 4 6 11 0, two
  frames each (white, yellow, white, then Colfade's cool path to black). The pulse width is now a
  slow triangle made in the IRQ, which freed a table. The sketch is now 51 s. Pixel check: 109
  shots, 0 wrong apart from one mid-frame capture (proved: newest frame above line 119, previous
  below).
- Rob, 12-04: credit and flash "works". At his request the demo now resets the C64 one second
  after the flash (`RESETF`: ROMs back in, `jmp ($fffc)`). A VICE screenshot after it shows
  the BASIC start screen.
- Loader (Rob chose Sparkle, 12-04): `tools/build_disk.sh` builds `build/hairline.d64` with
  Sparkle 3 (BSD-3, Sparta/OMG, licence in `licenses/`; an agreed exception to "our own code
  only"). Bundle 0 is `src/loader.asm` at $cc00. It turns the screen off and runs
  raster-interrupt border stripes in random colours, tape-loader style, while it loads bundle 1:
  the demo, in four pieces that skip the screens and bitmaps (121 blocks packed to 59). Then it
  resets the drive, sets the VIC bank bits of $dd02 back to outputs (without this the VIC stayed
  in bank 0 and showed garbage), and jumps to the demo. Checked in VICE, muted, with true drive
  emulation: stripes for about 3.5 s, then the demo, then the reset. Not tried on real hardware.
  Run: `x64sc -pal -drive8truedrive -autostart build/hairline.d64`. Rob: "it works".
- Glow (12-04): the settled line is now light grey ($f0 screens). While the word is written,
  and on the two i-dot taps, each 8x8 cell the pen reaches turns white for 4 ticks (0.16 s), then yellow
  for 14 ticks (0.56 s; Rob: 2+6 too short, 6+26 too much), then light grey (`GLOW` in `tools/gen_hairline.py`; 300 colour events at `GLOWEV`,
  applied by `glow` in the player). `tools/shots.py` now counts any non-black pixel as
  ink. Pixel check: 38 shots, 3 to 22 s, all 0 wrong. Colours checked by eye on 3 screenshots.
- The pull at about 12 to 15 fps is visibly less smooth than the rest. Ideas: carry the
  bitmap pointer from one segment to the next instead of setting it up each time, a looser
  tolerance, or a shorter word.
- The breath is subtle; with the looser tolerance its quietest moments draw as a flat line.
- Colours are white on black with a blue window. Nothing about palette has been decided.

## Technical starting points (proposal, partly tested)

- PAL only: 312 lines x 63 cycles = 19,656 cycles per frame before badlines and sprites.
- **Line as height per column** (horizon, waveform, street, flat line): one y per column, erase
  and replot with unrolled speedcode. Steep slopes need vertical runs to keep it unbroken.
  Rough guess: 40 cycles per column x 320 is about 12,800 cycles, so maybe 50 fps.
- **Line as a path** (title, window, face): keyframed vertices, interpolated, then drawn.
  Probably 25 fps and double-buffered. Alternative: precomputed per-frame pixel changes.
  Both budgets need a prototype before the beat sheet is trusted.
- Hires bitmap for the line. Clashes are per 8x8 cell, so colour has to follow the line's
  position, or the screen stays two-tone with raster splits.
- Effects inside shapes: prefer char or cell resolution, masked by the line's outline.
- Scene data, tables and path keyframes come from Python scripts. Commit the scripts.
- Aim for a single-file `.prg` first. Only go to a trackloader if memory forces it.

## Tools on this Mac (checked 2026-12-01)

| Tool | State |
|---|---|
| ACME 0.97 | Installed, `/opt/homebrew/bin/acme`. Recommended assembler |
| Python with Pillow 12.2, ffmpeg, Java 17 | Installed |
| VICE 3.10 | Installed with `brew` on 2026-12-01, Rob approved. `/opt/homebrew/bin/x64sc` |
| VICE from source | A build at `~/Dev/VICE-C64-svn-mirror/vice/src/x64sc`, version not checked. Not used here |
| KickAssembler | Copies in `../C64Demo-PublicReleases/*/Extras/KickAss/KickAss.jar` |
| exomizer, sidplayfp, 64tass | Not found |

`../C64_REFERENCE.md` is worth reading for VIC, IRQ, stable raster and the VICE monitor. Its
section 19 (tool locations) is out of date: VICE is not in `/Applications`, the aliases are not
in `~/.zshrc`, and no KickAssembler was found under `~/c64`. Its examples use KickAssembler
syntax, not ACME.

`../CLAUDE.md` says to open `openspec/AGENTS.md` for planning, but there is no `../openspec`.

`../C64Demo-PublicReleases` and the other neighbours are other people's work or Rob's earlier
experiments. Read-only for this project.

## Working agreements

- **No surprise audio.** Claude started a video with sound while analysing, and Rob noticed. Run
  VICE with sound off by default and say so before playing anything.
- Rob is the ears and has the final word on taste and timing. Claude cannot hear the music.
- Show moving results early: a screenshot or short capture per step, not a finished demo at
  the end. Say what was actually run and what was not.
- Claude's weak spots: hand-pixelled art and music. Strong spots: procedural drawing, code,
  structure. Design toward those.
- This project is unrelated to AniCraft. Its rules and repository do not apply here.

## First steps

1. Done 2026-12-01. `tools/shot.sh proto/00_border/border.asm` assembles with ACME, runs VICE in
   console mode with sound off, and saves `build/border.png`. VICE exits 1 at the cycle limit;
   that is expected.
2. Partly done 2026-12-01 (horizon 50 fps, waveform 12.5 fps, see Measured). Original task:
   Prototype scene 1 to 3: the unbroken line as height per column, at 50 fps, with a raster-time
   bar in the border so the real cost is visible.
3. Done 2026-12-03 as part of Sketch 02 (horizon to window fold, word to horizon pull).
4. Review Sketch 02 with Rob, then fix the beat sheet. Do not draw further scenes before this.
5. SID: a small own player, a short sketch tune, and shared values driving line and filter.

## Open questions for Rob

- Last image after the crack?
- Palette mood: cold and near-monochrome, or shifting per scene?
- SID target: 6581 or 8580? They differ most in the filter, which the ending relies on.
- Public release, and under what name or handle? Is the AI involvement stated in the credits?
- Loader into the pixel (12-04, Rob chose items 1-3 of the "make it cool" list: music,
  oscilloscope, loader into the pixel; this is the third, done first). After loading,
  `src/loader.asm` follows the beam with interrupts off and closes the stripes in from top
  and bottom, 3 lines per frame, to one white raster line at the pen's height (`PENY` from
  `build/pen.asm`). It holds that line 40 frames, then starts the demo. The demo now opens with
  20 ticks (`INTRO`) of that line, display width, shrinking into the pen's first pixel. The
  timeline is shifted by `INTRO`, the note's gate is at `GATEON`, and the demo is 51.8 s.
  Follow-up (Rob: "almost, the line breaks and there is a black gap"): the loader now prepares
  the demo while the stripes still run (screens, cleared bitmaps, the opening line drawn in
  both), holds the single line with writes exactly at line starts, switches the display on so
  the bitmap line takes over on the same raster line, and enters the demo at its warm entry
  ($0810; the cold entry $080d still serves the single .prg). Checked frame by frame: every
  frame from the squeeze to the shrink shows the line; only the border part of it disappears
  at the switch.
  Lessons: a new stripe costs about 100 cycles, more than a raster line, so wait for "this line
  or later", never one exact line. Write `$d020` only on a change: the 8565 VIC-II that VICE
  emulates leaves a grey dot at every colour write. (The step and the black gap are fixed, see above.)
- Line through the borders (12-04, Rob: "make the line go through the borders, full width"):
  when the main line runs from the left edge to the right edge at one height (the horizon, its
  breath, every caption's lead-in and lead-out, the first frame), the player colours the
  border on that raster line with a second raster interrupt (`irqb`), writes timed at line
  starts. It also plots pixel 319, which the line drawer never reaches. Two record bits say when
  (r1 bit 7 = at HY, bit 6 = at PENY); a per-tick table did not fit in memory. No sprites, so
  "no sprites" stays true. Checked: 52 screenshots of the display, 0 wrong (one mid-frame
  capture explained), and raster row 163 lit across all 384 pixels at 30 s.
- Border line follow-up (Rob: "almost perfect; it opens a fraction late, and it flickers now
  and then"). Flicker: raster line 179 (HY 128) was a badline, and the VIC stalled the
  interrupt's preparation past the line start, so the left border stayed dark. Now HY = 129
  (`gen_hairline.py` asserts the border lines are not badlines), `irqb` is armed two lines
  early, and black is written 57 cycles after the white rather than by polling. Checked: 100
  screenshots, the border line lit over all 64 border pixels with no stray pixel. Late feeling:
  in the pull the ends crept into the edges (ease-out). Now points accelerate (e = v^2), so the
  ends hit the edges and the borders open on impact. Not yet judged by Rob.
- Rob, 12-04: "the demo doesn't load". The snappier pull made more distinct frames, the data
  grew to $cec7 and overwrote the loader at $cc00 while it ran. The loader now lives at
  $0400-$07ff (free: the demo starts at $0801), and `tools/build_disk.sh` refuses to build if
  the loader would reach $0801 or the demo $cf00. Lesson: memory is nearly full; every data
  change needs that check, and the build now does it.
- Music, first version (12-04). 150 BPM, so a caption (160 ticks) is 4 bars; the credit captions
  were retimed to 2 and 3 bars. Chords Am F C G per caption, then Am F | C G Am | F G Am Am.
  Voice 1: the drone while the word is written, then a plucked eighth-note bass, always through
  the low-pass whose cutoff follows the line. Voice 2: a fast 0-3-7 / 0-4-7 arpeggio, one step
  per frame, from the pull. Voice 3: a triangle lead on captions 2 and 3 and on the thanks.
  Everything is released at `GATEOFF`, silent at `MUTE`. `music_events()` in `gen_hairline.py`
  writes 312 timed events; `music` in the IRQ plays them. Note and instrument tables and events
  live in the RAM under the KERNAL ($e000, a fifth disk piece); the code ends at $1378 of $1400.
  Checked: `tools/music_check.py` on a VICE recording (`-sounddev wav`, needs real time, no warp)
  finds the right bass note in all 21 bars, peak about 1/3 of full scale, silence after the mute.
  The music data read from the running disk matches the build. Arpeggio and lead are not
  measured. Nobody but Rob can judge whether it sounds good.
- New ending (12-04, Rob: "the music should end properly; text: written, coded, designed and
  music composed by Claude Opus 5.5, that's right, purely written by AI, thanks for watching").
  Captions after "no font. no sprites.": "written, coded," / "designed and scored" / "by" /
  (3 bars of flat horizon: the slot for the Claude Opus logo) / "that's right." / "purely written
  by ai" / "thanks for watching". The font gained a comma and an apostrophe (taps). Music ends
  on F G E Am with the lead climbing to a high A, then a low A; long releases let it ring while
  the line shrinks, and a noise splash on voice 3 hits at the colour flash; volume 0 at `MUTE`.
  The demo is 61.8 s, about 82 s from power-on with the disk load.
  Memory for this: records are 5 bytes (box number into a 4-page box table at $f000, 125 boxes);
  the caption number has 4 bits (r0 bit 5 holds bit 3, so caption 8 at height 0 has caption
  byte 0: the generator tests `capk`, never the byte); the filter table moved to $e800, the music
  player to $f400 (under the KERNAL); the frame data regions now include $3300-$3fff.
  Checked: 62 of 63 screenshots exact, the other one fixed (it was that caption-8 bug, one
  pixel); bass right in all 29 bars (`tools/music_check.py`, now limited to the bass range);
  disk boots from stripes to reset. `tools/shots.py` now matches by expected time: long
  identical stretches (the logo slot) made the old matcher lose track.
- Logo (Rob, 12-04): the Claude Opus logo, vertical (star, "Claude", "opus 5.5"), from Rob's
  file `assets/claude-opus-logo.png` (Anthropic's trademark; Rob decided, see AGENTS.md).
  `tools/logo.py` converts it to a 16 x 16 cell hires block, screen columns 12-27, rows 0-15, so
  it sits on the horizon: the star 60 px tall in C64 orange (8; light red is nearest by numbers
  but VICE draws it pink), the text white. In the three-bar slot after "by" it wipes in by cell
  columns, holds, and wipes out (`dologo`, per-buffer column state, only differences drawn;
  code at $ee10 between the filter and box tables, data at $f500). Checked: 25 screenshots of
  the slot, all exact (one mid-frame capture explained).
- Git: repository created 12-04 at Rob's request, first commit on `main`. `build/` is
  ignored; run `tools/build_disk.sh` to regenerate everything. No remote.
