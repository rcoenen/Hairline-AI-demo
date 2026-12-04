#!/bin/sh
# Build build/hairline.d64: Sparkle's installer, our loading part (bundle 0), the demo (bundle 1).
# Sparkle 3 is by Sparta/OMG (BSD-3); its licence is in licenses/Sparkle-LICENSE.txt.
# usage: tools/build_disk.sh            (set SPARKLE to override the tool's path)
set -eu
cd "$(dirname "$0")/.."
SPARKLE=${SPARKLE:-$HOME/Dev/C64/Sparkle3/bin/macos/sparkle}
tools/build_sketch.sh >/dev/null
acme -v1 proto/02_sketch/stage1.asm
# The demo in four pieces, skipping the screens and bitmaps its start-up code clears anyway.
end=$(python3 -c "import os; print('%04x' % (0x0801 + os.path.getsize('build/sketch.prg') - 3))")
TAB=$(printf '\t')
cat > build/hairline.sls <<EOF
Path:${TAB}"hairline.d64"
Header:${TAB}HAIRLINE
ID:${TAB}2026
Name:${TAB}HAIRLINE
Start:${TAB}cc00
Tracks:${TAB}35

File:${TAB}"stage1.prg"

File:${TAB}"sketch.prg"${TAB}-${TAB}0801${TAB}3fff
File:${TAB}"sketch.prg"${TAB}-${TAB}4400${TAB}5fff
File:${TAB}"sketch.prg"${TAB}-${TAB}8400${TAB}9fff
File:${TAB}"sketch.prg"${TAB}-${TAB}c000${TAB}${end}
EOF
"$SPARKLE" build/hairline.sls
ls -l build/hairline.d64
