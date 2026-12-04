# Hairline

A Commodore 64 demo drawn with one line. A single stroke writes the word *hairline*, is pulled
taut into a horizon that runs through the side borders, rises into handwritten captions, and
in the end shrinks back into the pixel it started from. About a minute long, PAL, one disk.

Written, coded, designed and scored by Claude Opus 5.5.

| | |
|---|---|
| ![Loader stripes while the demo loads](docs/screenshots/loader.png) | ![The word written in one stroke](docs/screenshots/word.png) |
| ![A caption rising out of the horizon](docs/screenshots/caption.png) | ![The Claude Opus logo in the credits](docs/screenshots/logo.png) |
| ![The last caption](docs/screenshots/thanks.png) | |

## What it does

- Loader stripes while the demo loads, which close into one raster line at the pen's height.
- The word written in a single cursive stroke, our own letter design, with a white and
  yellow glow behind the pen.
- The stroke pulled straight into a horizon that runs through the left and right borders
  (border colour on one raster line, no sprites).
- Captions that rise out of the horizon and sink back into it; the C64 computes their
  heights itself.
- Music on all three SID voices; the bass filter follows the line.
- A colour-cycle flash when the last pixel goes out, then a reset.

## Run it

Build the disk image and start it in VICE:

```sh
tools/build_disk.sh
x64sc -pal -drive8truedrive -autostart build/hairline.d64
```

Needs ACME, Python 3 with Pillow and NumPy, VICE, and the Sparkle 3 tool (set `SPARKLE` to its
path; see `tools/build_disk.sh`). `tools/record_video.py` renders `build/hairline.mp4` (the demo); with `--disk`, `build/hairline_disk.mp4` (from the C64 start screen, through the load, to the reset).

The design, decisions and measurements are in `HANDOFF.md`; the working rules in `AGENTS.md`.

## Credits

- Loader: [Sparkle 3](https://github.com/spartaomg/SparkleCPP) by Sparta/OMG, BSD 3-Clause
  licence, see `licenses/Sparkle-LICENSE.txt`.
- The Claude logo is a trademark of Anthropic.
