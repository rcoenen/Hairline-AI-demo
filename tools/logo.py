"""Convert assets/claude-opus-logo.png (Rob's file; Anthropic's logo, used at Rob's decision,
see AGENTS.md) to a C64 hires block for the credits.

Layout: the star big on top, "Claude" and "opus 5.5" below, all above the horizon (rows 0-15),
centred, at most 16 cells wide. Colour per 8x8 cell: the star in the C64 colour nearest to its
orange, the text white; the star's cells and the text's cells never share a row.

python3 tools/logo.py  -> build/logo_preview.png (C64 pixels, 3x)
"""
import os
from PIL import Image

SRC = 'assets/claude-opus-logo.png'
# Pepto's PAL palette
PAL = [(0, 0, 0), (255, 255, 255), (104, 55, 43), (112, 164, 178), (111, 61, 134), (88, 141, 67),
       (53, 40, 121), (184, 199, 111), (111, 79, 37), (67, 57, 0), (154, 103, 89), (68, 68, 68),
       (108, 108, 108), (154, 210, 132), (108, 94, 181), (149, 149, 149)]
COLS, ROWS = 16, 16          # cells: 128 x 128 pixels, rows 0-15 (the horizon is on row 16)


def parts(img):
    """Bounding boxes of the star (orange) and the two text lines (light), in source pixels."""
    rgb = img.convert('RGB'); w, h = rgb.size
    star, text = [], []
    for y in range(h):
        for x in range(w):
            r, g, b = rgb.getpixel((x, y))
            if r > 150 and g < 150 and b < 130: star.append((x, y))
            elif r > 150 and g > 150 and b > 150: text.append((x, y))
    box = lambda pts: (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts) + 1, max(p[1] for p in pts) + 1)
    ys = sorted({y for _, y in text})
    gap = max(range(1, len(ys)), key=lambda i: ys[i] - ys[i - 1])     # between "Claude" and "opus 5.5"
    split = ys[gap]
    claude = box([p for p in text if p[1] < split]); opus = box([p for p in text if p[1] >= split])
    return rgb, box(star), claude, opus


def mask(rgb, box, size, pick, thresh):
    """Scale one part to size and threshold it to 1 bit."""
    part = rgb.crop(box).resize(size, Image.LANCZOS)
    out = Image.new('1', size, 0)
    for y in range(size[1]):
        for x in range(size[0]):
            if pick(part.getpixel((x, y))) > thresh: out.putpixel((x, y), 1)
    return out


def convert():
    rgb, sb, cb, ob = parts(Image.open(SRC))
    canvas = Image.new('1', (COLS * 8, ROWS * 8), 0)
    star_h = 60                                     # star in rows 0-7 (y 0-63)
    sw = round((sb[2] - sb[0]) * star_h / (sb[3] - sb[1]))
    star = mask(rgb, sb, (sw, star_h), lambda p: p[0] - (p[1] + p[2]) / 2, 40)
    canvas.paste(1, ((COLS * 8 - sw) // 2, 2), star)
    # text in rows 8-15 (y 64-127): "Claude" then "opus 5.5", scaled together
    th = (ob[3] - cb[1]); scale = min(60 / th, (COLS * 8 - 2) / (cb[2] - cb[0]))
    for b in (cb, ob):
        size = (round((b[2] - b[0]) * scale), round((b[3] - b[1]) * scale))
        m = mask(rgb, b, size, lambda p: sum(p) / 3, 110)
        canvas.paste(1, ((COLS * 8 - size[0]) // 2, 66 + round((b[1] - cb[1]) * scale)), m)
    near = lambda c: min(range(16), key=lambda i: sum((a - b) ** 2 for a, b in zip(PAL[i], c)))
    sc = rgb.getpixel(((sb[0] + sb[2]) // 2, (sb[1] + sb[3]) // 2))
    # By distance light red, orange and red are nearly tied, but VICE draws light red pink.
    # The star is orange; C64 colour 8 is the only orange.
    orange = 8
    colours = [[(orange if r < 8 else 1) << 4 for c in range(COLS)] for r in range(ROWS)]
    return canvas, colours, orange, sc


def cells(canvas):
    """Bitmap bytes, column-major: for each cell column, for each cell row, 8 bytes."""
    out = []
    for c in range(COLS):
        for r in range(ROWS):
            for y in range(8):
                b = 0
                for x in range(8):
                    if canvas.getpixel((c * 8 + x, r * 8 + y)): b |= 0x80 >> x
                out.append(b)
    return out


if __name__ == '__main__':
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    canvas, colours, orange, sc = convert()
    print(f'star colour in the file {sc}, nearest C64 colour {orange} {PAL[orange]}')
    img = Image.new('RGB', canvas.size)
    for y in range(canvas.size[1]):
        for x in range(canvas.size[0]):
            if canvas.getpixel((x, y)): img.putpixel((x, y), PAL[colours[y // 8][x // 8] >> 4])
    img.resize((canvas.size[0] * 3, canvas.size[1] * 3), Image.NEAREST).save('build/logo_preview.png')
    print('build/logo_preview.png')
