#!/bin/sh
# Generate the Hairline data and assemble build/hairline.prg.
# usage: tools/build_prg.sh [--preview]
set -eu
cd "$(dirname "$0")/.."
python3 tools/gen_hairline.py "$@"
acme -v1 src/hairline.asm
