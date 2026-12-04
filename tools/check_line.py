"""Check a VICE screenshot (384x272) for an unbroken line in the 144 px band.
usage: python3 tools/check_line.py shot.png ...
Every pixel column must hold one solid vertical span that touches its neighbour."""
import sys
from PIL import Image
X0, Y0, H = 32, 35 + 16, 144
bad = False
for f in sys.argv[1:]:
    im = Image.open(f).convert('RGB').load()
    spans, problems, px = [], [], 0
    for x in range(320):
        ys = [y for y in range(H) if sum(im[X0 + x, Y0 + y]) > 600]
        px += len(ys)
        if not ys: problems.append((x, 'empty')); spans.append(None); continue
        if ys[-1] - ys[0] + 1 != len(ys): problems.append((x, 'split span'))
        spans.append((ys[0], ys[-1]))
    for x in range(1, 320):
        a, b = spans[x - 1], spans[x]
        if a and b and (b[0] > a[1] + 1 or a[0] > b[1] + 1): problems.append((x, 'gap'))
    bad |= bool(problems)
    print(f, 'OK' if not problems else f'BROKEN {len(problems)}: {problems[:5]}', f'pixels={px}')
sys.exit(bad)
