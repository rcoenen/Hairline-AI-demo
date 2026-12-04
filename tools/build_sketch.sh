#!/bin/sh
# Generate the sketch data and assemble build/sketch.prg.
# usage: tools/build_sketch.sh [--preview]
set -eu
cd "$(dirname "$0")/.."
python3 tools/gen_sketch.py "$@"
acme -v1 proto/02_sketch/sketch.asm
