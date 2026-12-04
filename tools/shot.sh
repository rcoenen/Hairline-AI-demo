#!/bin/sh
# Assemble an ACME source, run it muted in VICE for N cycles, save a screenshot.
# usage: tools/shot.sh proto/00_border/border.asm [cycles]
# The source must write build/<basename>.prg itself (!to).
set -eu
cd "$(dirname "$0")/.."
src=$1; cycles=${2:-8000000}
name=$(basename "$src" .asm)
mkdir -p build
rm -f "build/$name.prg" "build/$name.png"
acme -v1 "$src"
# -limitcycles makes VICE exit with an error status on purpose, so success is
# judged by the screenshot, not by the exit code.
x64sc -default -console -pal +sound -sounddev dummy -warp -jamaction 5 \
  +autostart-delay-random -autostartprgmode 1 -limitcycles "$cycles" \
  -exitscreenshot "build/$name.png" -autostart "build/$name.prg" \
  > "build/$name.log" 2>&1 || status=$?
if [ ! -s "build/$name.png" ]; then
  echo "FAILED: no screenshot (exit ${status:-0}), see build/$name.log" >&2; exit 1
fi
echo "build/$name.png (VICE exit ${status:-0})"
