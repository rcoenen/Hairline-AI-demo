"""Screenshot build/hairline.prg in VICE (muted, headless) at many moments and match each shot
against the preview frames from tools/gen_hairline.py --preview.

usage: python3 tools/shots.py [first_s last_s step_s]
Prints, per shot: seconds since power-on, best matching 25 Hz preview frame, wrong pixels.
Writes build/vice_sheet.png.
"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
CPS = 985248                      # PAL cycles per second
a, b, st = (float(v) for v in sys.argv[1:4]) if len(sys.argv) > 3 else (2.0, 26.0, 0.4)
times = [round(a + i * st, 3) for i in range(int((b - a) / st) + 1)]
os.makedirs('build/sk', exist_ok=True)


def shot(t):
    out = f'build/sk/{t:07.3f}.png'
    subprocess.run(['x64sc', '-default', '-console', '-pal', '+sound', '-sounddev', 'dummy', '-warp',
                    '-jamaction', '5', '+autostart-delay-random', '-autostartprgmode', '1',
                    '-limitcycles', str(int(t * CPS)), '-exitscreenshot', out,
                    '-autostart', 'build/hairline.prg'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out


def ink(im):
    im = im.convert('RGB')
    return {(x, y) for y in range(200) for x in range(320) if sum(im.getpixel((x, y))) > 60}


ref = {}
def ref_ink(T):
    if T not in ref:
        ref[T] = ink(Image.open(f'build/frames/{T:04d}.png'))
    return ref[T]


with ThreadPoolExecutor(8) as ex:
    files = list(ex.map(shot, times))

NFRAMES = len([f for f in os.listdir('build/frames') if f.endswith('.png')])
rows, prev = [], 0
sheet = Image.new('RGB', (8 * 192, ((len(times) + 7) // 8) * 136), (40, 40, 40))
dr = ImageDraw.Draw(sheet)
for n, (t, fn) in enumerate(zip(times, files)):
    im = Image.open(fn).crop((32, 35, 352, 235))
    got = ink(im)
    if len(got) > 30000:              # the BASIC screen before the program runs
        print(f'{t:6.2f}s  (not started)'); continue
    te = int((t - 3.36) * 25)          # the program starts about 3.36 s after power-on
    best = min(range(max(0, te - 40), min(NFRAMES, te + 15)), key=lambda T: len(got ^ ref_ink(T)))
    wrong = len(got ^ ref_ink(best))
    prev = best if got else prev
    print(f'{t:6.2f}s  preview {best / 25:5.2f}s (T={best:3d})  wrong pixels {wrong}  ink {len(got)}')
    x, y = (n % 8) * 192, (n // 8) * 136
    sheet.paste(im.resize((192, 120)), (x, y))
    dr.text((x + 2, y + 122), f'{t:.1f}s  T={best}  x{wrong}', fill=(255, 200, 0))
sheet.save('build/vice_sheet.png')
print('build/vice_sheet.png')
