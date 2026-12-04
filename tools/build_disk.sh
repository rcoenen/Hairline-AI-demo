#!/bin/sh
# Build build/hairline.d64: Sparkle's installer, our loading part (bundle 0), the demo (bundle 1).
# Sparkle 3 is by Sparta/OMG (BSD-3); its licence is in licenses/Sparkle-LICENSE.txt.
# usage: tools/build_disk.sh            (set SPARKLE to override the tool's path)
set -eu
cd "$(dirname "$0")/.."
SPARKLE=${SPARKLE:-$HOME/Dev/C64/Sparkle3/bin/macos/sparkle}
tools/build_prg.sh >/dev/null
acme -v1 src/loader.asm
# The demo in five pieces, skipping the screens and bitmaps its start-up code clears anyway, and
# the I/O area. The last piece (music) goes to the RAM under the KERNAL, which the demo turns off.
# tools/gen_hairline.py keeps the \$c000 piece below \$cf00.
end=$(python3 -c "import os; print('%04x' % (0x0801 + os.path.getsize('build/hairline.prg') - 3))")
# The loader (bundle 0) must survive loading bundle 1: it lives at \$0400-\$07ff, below the demo,
# and the demo must stay below \$cf00 (its measuring page).
python3 - <<PY
import os, sys
ld = os.path.getsize('build/loader.prg') - 2
if 0x0400 + ld > 0x0801: sys.exit('loader too big: ends at \$%04x, the demo starts at \$0801' % (0x0400 + ld))
if not 0xe000 < 0x$end < 0xfff0: sys.exit('demo data should end under the KERNAL, not at \$$end')
PY
TAB=$(printf '\t')
cat > build/hairline.sls <<EOF
Path:${TAB}"hairline.d64"
Header:${TAB}HAIRLINE
ID:${TAB}2026
Name:${TAB}HAIRLINE
Start:${TAB}0400
Tracks:${TAB}35

File:${TAB}"loader.prg"

File:${TAB}"hairline.prg"${TAB}-${TAB}0801${TAB}3fff
File:${TAB}"hairline.prg"${TAB}-${TAB}4400${TAB}5fff
File:${TAB}"hairline.prg"${TAB}-${TAB}8400${TAB}9fff
File:${TAB}"hairline.prg"${TAB}-${TAB}c000${TAB}ceff
File:${TAB}"hairline.prg"${TAB}-${TAB}e000${TAB}${end}
EOF
"$SPARKLE" build/hairline.sls
ls -l build/hairline.d64
