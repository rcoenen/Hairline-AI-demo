"""Generate the data for Hairline (src/hairline.asm).

Writes build/hairline_data.asm (ACME) and, with --preview, build/sheet.png plus
build/frames/*.png rendered the way the C64 player draws them.

Coordinates: x is stored halved (x2 = 0..159, pixel x = 2*x2), y = 0..199.
The timeline has one record per 25 Hz tick (T = 0..499). Each record says either "the first
n points of the word" (it is being written) or points at a stream of (x2, y) pairs, where
y = $fe lifts the pen and y = $ff ends the stream. Points on a straight run are dropped.
The record also holds the cell rectangle to clear before drawing, rain and window light.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import script_font
import logo

N = 128            # points per keyframe (x in bytes 0..127, y in 128..255 of one page)
NT = 255           # points of the written word
FRAMES = 250       # 20 s
HY = 129           # horizon y. Raster line 51 + HY must not be a badline ((51 + y) & 7 != 3,
                   # i.e. y & 7 != 0): the border colour write there would sometimes land late.
WIN = (112, 64, 208, 128)   # window frame: left, top, right, bottom (cell aligned on 3 sides)

# ------------------------------------------------------------------ the word
# One stroke, own design. Units: baseline y=0, x-height 1, ascender about 2.4, y up.
WORD = [
    (-0.30, 0.00), (0.10, 0.25),                                   # lead-in
    (0.50, 1.00), (0.85, 1.90), (0.80, 2.35), (0.60, 2.42),        # h loop up
    (0.45, 2.10), (0.40, 1.20), (0.36, 0.02),                      # h stem down
    (0.45, 0.60), (0.72, 0.95), (0.98, 0.85), (1.04, 0.45),        # h shoulder
    (1.04, 0.10), (1.20, -0.02), (1.42, 0.20),                     # to a
    (1.88, 0.88), (1.68, 1.00), (1.44, 0.86), (1.34, 0.45),        # a bowl
    (1.45, 0.07), (1.70, 0.05), (1.88, 0.40), (1.96, 1.00),        # back up the stem
    (1.97, 0.30), (2.08, 0.00), (2.25, 0.10),                      # to i
    (2.48, 1.08), (2.43, 0.25), (2.52, 0.00), (2.72, 0.18),        # i, pointed
    (2.92, 1.06), (2.96, 0.86), (3.10, 0.90), (3.24, 1.00),        # r: point, notch, shoulder
    (3.20, 0.45), (3.22, 0.04), (3.42, 0.12),                      # r down, to l
    (3.85, 1.80), (3.95, 2.30), (3.79, 2.44), (3.63, 2.20),        # l loop
    (3.62, 1.00), (3.67, 0.08), (3.86, -0.01), (4.02, 0.18),       # l down, to i
    (4.24, 1.08), (4.19, 0.25), (4.28, 0.00), (4.46, 0.18),        # i, pointed
    (4.60, 0.92), (4.60, 0.02),                                    # n: up, back down
    (4.72, 0.70), (4.94, 0.97), (5.12, 0.75), (5.12, 0.12),        # n: one hump
    (5.24, -0.01), (5.48, 0.25),                                   # to e
    (5.82, 0.58), (5.86, 0.86), (5.66, 0.97), (5.50, 0.72),        # e loop
    (5.50, 0.28), (5.70, -0.01), (6.00, 0.04), (6.34, 0.30),       # e exit
]
UNIT, SLANT, X0, BASE = 27.0, 0.24, 72.0, 110.0


def catmull(pts, steps=24):
    """Centripetal Catmull-Rom through pts."""
    out = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        def tj(ti, a, b):
            return ti + max(math.dist(a, b), 1e-6) ** 0.5
        t0 = 0.0; t1 = tj(t0, p0, p1); t2 = tj(t1, p1, p2); t3 = tj(t2, p2, p3)
        for s in range(steps):
            t = t1 + (t2 - t1) * s / steps
            def lerp(a, b, ta, tb):
                w = (t - ta) / (tb - ta)
                return (a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w)
            a1 = lerp(p0, p1, t0, t1); a2 = lerp(p1, p2, t1, t2); a3 = lerp(p2, p3, t2, t3)
            b1 = lerp(a1, a2, t0, t2); b2 = lerp(a2, a3, t1, t3)
            out.append(lerp(b1, b2, t1, t2))
    out.append(pts[-1])
    return out


def resample(path, n):
    d = [0.0]
    for a, b in zip(path, path[1:]):
        d.append(d[-1] + math.dist(a, b))
    total, out, j = d[-1], [], 0
    for k in range(n):
        s = total * k / (n - 1)
        while j < len(d) - 2 and d[j + 1] < s:
            j += 1
        w = 0 if d[j + 1] == d[j] else (s - d[j]) / (d[j + 1] - d[j])
        a, b = path[j], path[j + 1]
        out.append((a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w))
    return out, total


word = [(X0 + (x + SLANT * y) * UNIT, BASE - y * UNIT) for x, y in catmull(WORD)]
TITLE, TITLE_LEN = resample(word, NT)
HORIZON = [(318.0 * k / (N - 1), float(HY)) for k in range(N)]


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def lerp(a, b, w):
    return a + (b - a) * w


# ------------------------------------------------------------------ pull straight
def pull(u):
    """The thread is pulled from both ends: the ends straighten first, the middle of the
    word lets go last. Each point slides along a straight path, so nothing leaves the screen."""
    H = [(318.0 * k / (NT - 1), float(HY)) for k in range(NT)]
    out = []
    for k, (t, h) in enumerate(zip(TITLE, H)):
        w = 1 - abs(2 * k / (NT - 1) - 1)         # 0 at the ends, 1 in the middle
        v = min(max((u - 0.45 * w) / 0.55, 0.0), 1.0)
        e = v * v                                 # pulled taut: points arrive with speed, so the
                                                  # ends hit the edges and the borders open on impact
        out.append((lerp(t[0], h[0], e), lerp(t[1], h[1], e)))
    return out


# ------------------------------------------------------------------ breathing
def breath(u):
    """One breath, u in [0,1). Flat at u=0, so the loop and its neighbours join."""
    amp = 4.0 * math.sin(math.pi * u) ** 2
    return [(x, HY - amp * math.sin(2 * math.pi * (1.5 * k / (N - 1) - u)) *
             math.sin(math.pi * k / (N - 1))) for k, (x, _) in enumerate(HORIZON)]


# ------------------------------------------------------------------ fold into the window
def fold(u):
    """The horizon folds like a strip of paper: sides swing up, then the tips bend in."""
    l, t, r, b = WIN
    a1 = smooth(u / 0.62) * math.pi / 2              # side hinges at the bottom corners
    a2 = smooth((u - 0.38) / 0.62) * math.pi / 2     # tip hinges at the top corners
    p5 = lerp(318.0 - 272.0, 48.0, smooth(u))        # right tip grows 46 -> 48 so the ends meet
    side = b - t
    out = []
    for k in range(N):
        s = 318.0 * k / (N - 1)
        if s <= 112:                                  # left half, measured from the corner
            d = 112 - s
            sgn, cx = -1, l
            p1 = 48.0
        elif s >= 208:
            d = (s - 208) * ((64 + p5) / (318 - 208)) if s > 208 else 0.0
            sgn, cx = 1, r
            p1 = p5
        else:
            out.append((s, float(b))); continue
        if d <= side:                                 # on the side piece
            x = cx + sgn * d * math.cos(a1); y = b - d * math.sin(a1)
        else:                                         # on the tip piece
            hx = cx + sgn * side * math.cos(a1); hy = b - side * math.sin(a1)
            e = d - side
            ang = a1 + a2                             # total turn from pointing outwards
            x = hx + sgn * e * math.cos(ang); y = hy - e * math.sin(ang)
        out.append((x, y))
    return out


# ------------------------------------------------------------------ timeline, 25 Hz ticks
# The loader ends on one white line at the pen's height; the demo opens on that line, which
# shrinks into the pen's first pixel (INTRO ticks). Everything after is shifted by INTRO.
INTRO = 20
PIXEL_END, WRITE_END, HOLD_END = INTRO + 26, INTRO + 150, INTRO + 176
PULL_END, BREATH_END = INTRO + 226, INTRO + 326
BREATH_LEN = 50

# Captions: the horizon rises into handwriting standing on it, holds, and sinks back.
# The C64 computes the heights itself: y = HY -/+ (d * level) >> 6, d = |caption y - HY|.
CAPTIONS = [  # text, ticks to grow, hold, sink, rest flat
    ('this is one line', 40, 60, 36, 24), ('it never lifts.', 40, 60, 36, 24),
    ('no font. no sprites.', 40, 60, 36, 24),
    ('written, coded,', 24, 34, 16, 6), ('designed and scored', 24, 34, 16, 6),   # 2 bars each
    ('by', 12, 14, 10, 4),                                                         # 1 bar
    ('', 30, 60, 20, 10),             # 3 bars, flat horizon: the Claude Opus logo (when the file is in)
    ("that's right.", 24, 34, 16, 6), ('purely written by ai', 24, 34, 16, 6),
    ('thanks for watching', 40, 60, 36, 24),
]
assert len(CAPTIONS) <= 15
CAP_START = BREATH_END
CAP_AT = [CAP_START]
for _, g, h, k, r in CAPTIONS: CAP_AT.append(CAP_AT[-1] + g + h + k + r)
# The ending: after the last caption sinks, the line shrinks into the pixel the pen started
# from, which blinks twice and goes out. The note is released as the line arrives; then silence.
END_START = CAP_AT[-1] - CAPTIONS[-1][4]
CONTRACT, BLINK, BLACK = 50, 28, 25
TICKS = END_START + CONTRACT + BLINK + BLACK


def write_count(T):
    """Points of the word visible at tick T (continuous)."""
    if T < PIXEL_END: return 1.0
    if T >= WRITE_END: return float(NT)
    u = (T - PIXEL_END) / (WRITE_END - PIXEL_END)
    return 1 + (NT - 1) * (0.5 * u + 0.5 * smooth(u))


def q(pts):
    return [(max(0, min(159, int(round(x / 2)))), max(0, min(199, int(round(y))))) for x, y in pts]


def simplify(pts, tol):
    """Drop repeated points, then Douglas-Peucker in pixel space (x = 2 * x2)."""
    p = [pts[0]] + [b for a, b in zip(pts, pts[1:]) if a != b]
    if tol <= 0 or len(p) < 3:
        return p
    keep = [False] * len(p); keep[0] = keep[-1] = True
    stack = [(0, len(p) - 1)]
    while stack:
        i, j = stack.pop()
        ax, ay = p[i][0] * 2, p[i][1]; bx, by = p[j][0] * 2, p[j][1]
        L = math.hypot(bx - ax, by - ay)
        best, bi = 0.0, None
        for k in range(i + 1, j):
            px, py = p[k][0] * 2, p[k][1]
            d = math.hypot(px - ax, py - ay) if L == 0 else abs((bx - ax) * (ay - py) - (ax - px) * (by - ay)) / L
            if d > best: best, bi = d, k
        if bi is not None and best > tol:
            keep[bi] = True; stack += [(i, bi), (bi, j)]
    out = [pt for pt, k in zip(p, keep) if k]
    split = [out[0]]                       # the player's segments are at most 127 x2 wide
    for a, b in zip(out, out[1:]):
        if abs(b[0] - a[0]) > 127:
            split.append(((a[0] + b[0]) // 2, (a[1] + b[1]) // 2))
        split.append(b)
    return split


TQ = q(TITLE)

# i-dots: two taps once the word is written; when the thread is pulled they fall into it
def tr(x, y):
    return (X0 + (x + SLANT * y) * UNIT, BASE - y * UNIT)


DOTS = [(tr(2.48 + 0.10, 1.62), INTRO + 154, INTRO + 180),
        (tr(4.24 + 0.10, 1.62), INTRO + 160, INTRO + 184)]   # pos, appear, fall


def line_at(T):
    """Main line of tick T as quantised points (before simplifying)."""
    if T < HOLD_END: return TQ
    if T < PULL_END: return q(pull((T - HOLD_END) / (PULL_END - HOLD_END - 1)))
    if T < BREATH_END: return q(breath(((T - PULL_END) % BREATH_LEN) / BREATH_LEN))
    if T < FOLD_END: return q(fold((T - BREATH_END) / (FOLD_END - BREATH_END - 1)))
    return q(fold(1.0))


dot_y = []
for (dxp, dyp), appear, fall in DOTS:
    x2 = int(round(dxp / 2)); ys = []
    for T in range(TICKS):
        if T < appear or (ys and ys[-1] is None and T > appear): ys.append(None); continue
        y = dyp + (0.5 * 0.6 * (T - fall) ** 2 if T > fall else 0)
        near = [py for px, py in line_at(T) if abs(px - x2) <= 2] if T >= HOLD_END else []
        if near and y >= min(near) - 1: ys.append(None); continue
        ys.append(min(199, int(round(y))))
    dot_y.append((x2, ys))

# caption strokes: flat lead-in from the left edge, the words on the horizon, lead-out
caps = []
for text, *_ in CAPTIONS:
    if not text:
        caps.append(None); continue
    unit = 18.0
    while True:
        pts, marks, w = script_font.to_screen(text, unit, 0, HY)
        if w + 2 * unit < 280 or unit < 12: break
        unit -= 1
    x0 = (320 - w) / 2 - unit * 0.3
    pts, marks, w = script_font.to_screen(text, unit, x0, HY)
    word, wl = resample(pts, max(2, int(sum(math.dist(a, b) for a, b in zip(pts, pts[1:])) / 5)))
    line = q([(0.0, HY)] + word + [(318.0, HY)])
    line = [line[0]] + [b for a, b in zip(line, line[1:]) if a != b]
    split = [line[0]]
    for a, b in zip(line, line[1:]):
        if abs(b[0] - a[0]) > 127: split.append(((a[0] + b[0]) // 2, HY))
        split.append(b)
    assert len(split) <= 255, (text, len(split))
    caps.append(dict(text=text, unit=unit, x=[p[0] for p in split], y=[p[1] for p in split],
                     marks=[q(m) for m in marks]))


def cap_points(c, level):
    """Exactly what the player computes for caption c at level 0..64."""
    out = []
    for x, y in zip(c['x'], c['y']):
        d = abs(y - HY); p = (d * level) >> 6
        out.append((x, HY - p if y < HY else HY + p))
    return out


def cap_state(T):
    """(caption index, level 0..64, tick within caption) or None."""
    if T < CAP_START or T >= END_START: return None
    k = max(i for i in range(len(CAPTIONS)) if CAP_AT[i] <= T)
    if not CAPTIONS[k][0]: return None                  # a blank slot: the flat horizon
    t = T - CAP_AT[k]; _, G_, H_, S_, _r = CAPTIONS[k]
    if t < G_: lv = smooth((t + 1) / G_)
    elif t < G_ + H_: lv = 1.0
    elif t < G_ + H_ + S_: lv = 1 - smooth((t - G_ - H_ + 1) / S_)
    else: lv = 0.0
    return k, int(round(64 * lv)), t


def line_at(T):
    """Main line of tick T as quantised points (before simplifying); None while a caption shows."""
    if T < HOLD_END: return TQ
    if T < PULL_END: return q(pull((T - HOLD_END) / (PULL_END - HOLD_END - 1)))
    if T < BREATH_END: return q(breath(((T - PULL_END) % BREATH_LEN) / BREATH_LEN))
    if T < END_START and not cap_state(T): return q(HORIZON)    # blank caption slot
    return None


dot_y = []
for (dxp, dyp), appear, fall in DOTS:
    x2 = int(round(dxp / 2)); ys = []
    for T in range(TICKS):
        if T >= PULL_END or T < appear or (ys and ys[-1] is None and T > appear): ys.append(None); continue
        y = dyp + (0.5 * 0.6 * (T - fall) ** 2 if T > fall else 0)
        near = [py for px, py in line_at(T) if abs(px - x2) <= 2] if T >= HOLD_END else []
        if near and y >= min(near) - 1: ys.append(None); continue
        ys.append(min(199, int(round(y))))
    dot_y.append((x2, ys))


def cap_marks(T):
    """Marks (dots, bars, stops) of the caption: tapped in after it grows, fall when it sinks."""
    st = cap_state(T)
    if not st: return []
    k, lv, t = st
    G_, H_ = CAPTIONS[k][1], CAPTIONS[k][2]
    out = []
    for m, mark in enumerate(caps[k]['marks']):
        if t < G_ + 3 * m + 2: continue
        fall = t - (G_ + H_)
        dy = 0.5 * 0.9 * fall ** 2 if fall > 0 else 0
        moved = [(x, int(round(y + dy))) for x, y in mark]
        if max(y for _, y in moved) >= HY - 1: continue           # landed in the line
        out.append(moved)
    return out


streams, stream_id, rec = [], {}, []


def add_stream(body):
    key = tuple(body)
    if key not in stream_id:
        stream_id[key] = len(streams); streams.append(body)
    return stream_id[key]


for T in range(TICKS):
    dots = [[(x2, ys[T])] for x2, ys in dot_y if ys[T] is not None]
    st = cap_state(T)
    capbyte, pts, line, capk = 0, [], [], None
    if T < INTRO:                     # the loader's line shrinking into the first pixel
        cnt = 0
        e = smooth((T + 1) / INTRO); px = TQ[0][0] * 2
        line = q([(lerp(0, px, e), TQ[0][1]), (lerp(318, px, e), TQ[0][1])])
        if abs(line[1][0] - line[0][0]) > 127:
            line.insert(1, ((line[0][0] + line[1][0]) // 2, TQ[0][1]))
        if line[0] == line[-1]: line = [line[0]]
        body = []
        for x, y in line: body += [x, y]
        body += [0, 0xff]
        sid = add_stream(body); pts = list(line); marks = []
    elif T < WRITE_END:
        cnt = int(round(write_count(T))); pts = TQ[:cnt]; sid = None
    else:
        cnt = 0
        if T >= END_START:
            t = T - END_START
            px, py = TQ[0][0] * 2, TQ[0][1]
            if t < CONTRACT:
                e = smooth((t + 1) / CONTRACT)
                ends = [(lerp(0, px, e), lerp(HY, py, e)), (lerp(318, px, e), lerp(HY, py, e))]
                line = q(ends)
                if abs(line[1][0] - line[0][0]) > 127:
                    line.insert(1, ((line[0][0] + line[1][0]) // 2, (line[0][1] + line[1][1]) // 2))
                if line[0] == line[-1]: line = [line[0]]
            else:
                b = t - CONTRACT
                line = [TQ[0]] if b < 7 or 14 <= b < 21 else []
            pts = list(line); marks = []
        elif st:
            k, lv, _ = st
            l5 = 31 if lv == 64 else min(30, lv // 2)       # height in 32 steps; 31 = full
            capbyte = (((k + 1) & 7) << 5) | l5; capk = k
            pts = cap_points(caps[k], 64 if l5 == 31 else 2 * l5)
            marks = cap_marks(T)
        else:
            line = simplify(line_at(T), 0 if T < HOLD_END else 0.9 if T < PULL_END else 1.1)
            pts = list(line); marks = dots
        body = []
        for x, y in line: body += [x, y]
        for m in marks:
            body += [0, 0xfe]
            for x, y in m: body += [x, y]
            pts += m
        body += [0, 0xff]
        sid = add_stream(body)
    allp = [(x * 2, y) for x, y in pts] or [(0, 0)]
    c0 = min(x for x, _ in allp) >> 3; c1 = max(x for x, _ in allp) >> 3
    r0 = min(y for _, y in allp) >> 3; r1 = max(y for _, y in allp) >> 3
    redraw = False
    # The line through the side borders: when the main line runs from the left edge to the
    # right edge at one height, the player colours the border on that raster line.
    main = cap_points(caps[capk], 64 if (capbyte & 31) == 31 else 2 * (capbyte & 31)) \
        if capk is not None else (line if cnt == 0 else [])   # (capbyte can be 0 for caption 8)
    bord = 0
    if main and main[0][0] == 0 and main[-1][0] == 159 and main[0][1] == main[-1][1]:
        bord = main[0][1]
    if T == 0: bord = TQ[0][1]           # the loader's line, still running through the borders
    if cnt == 0 and capk is None and not bord:   # rough cycle costs of the two ways to erase
        cells = (c1 - c0 + 1) * (r1 - r0 + 1)
        pix = sum(max(abs(b[0] - a[0]) * 2, abs(b[1] - a[1])) + 1 for a, b in zip(line, line[1:]))
        redraw = pix * 32 + max(0, len(line) - 1) * 160 + len(marks) * 120 < cells * 72
    if bord: c1 = 39                 # the last pixel (x 319), plotted by the player
    rec.append(dict(cnt=cnt, sid=sid, box=(c0, c1, r0, r1), cap=capbyte, capk=capk, redraw=redraw, bord=bord))

for st in streams:
    pairs = list(zip(st[0::2], st[1::2]))
    for a, b in zip(pairs, pairs[1:]):
        if a[1] < 0xfe and b[1] < 0xfe:
            assert abs(a[0] - b[0]) <= 127, (a, b)


# ------------------------------------------------------------------ sound (one value per 25 Hz tick)
def pen_y(T):
    i = min(int(write_count(T)) - 1, NT - 1)
    return TITLE[i][1]


SND = TICKS
cut, pwh = [], []
for i in range(SND):
    T = float(i); t = i / 25.0
    if T < PIXEL_END:
        c = 0x10
    elif T < WRITE_END:
        c = 0x16 + (130 - pen_y(T)) * 0.55
    elif T < HOLD_END:
        c = lerp(0x16 + (130 - pen_y(WRITE_END - 0.01)) * 0.55, 0x30, smooth((T - WRITE_END) / 12))
    elif T < PULL_END:
        c = lerp(0x30, 0x14, smooth((T - HOLD_END) / (PULL_END - HOLD_END)))
    elif T < BREATH_END:
        u = ((T - PULL_END) % BREATH_LEN) / BREATH_LEN
        c = 0x14 + 0x1c * math.sin(math.pi * u) ** 2
    elif T < END_START:               # brighter as the letters stand up
        cs = cap_state(int(T))
        c = 0x14 + 0x30 * (cs[1] if cs else 0) / 64
    else:                             # closing as the line shrinks
        c = lerp(0x14, 0x06, smooth((T - END_START) / CONTRACT))
    cut.append(max(0, min(255, int(round(c)))))


# ------------------------------------------------------------------ memory layout
# $0801-$13ff code. Then records (8 bytes per tick), sound, word, squares, captions, the caption
# work list, streams. $cf00 page: render counts and the "HL" marker (measuring).
def page_up(a): return (a + 255) & ~255


REC = 0x1400
assert REC + 5 * TICKS <= 0x4000, hex(REC + 5 * TICKS)
TX_A, TY_A, SQLO, SQHI = 0x4400, 0x4500, 0x4600, 0x4700   # above screen 0
CAPP = 0x4800                          # two pages per caption (x, y)
CYL = CAPP + 0x200 * len(caps)         # computed caption heights
CAPT = CYL + 0x100                     # small caption tables (page and length per caption)
CUT_A = 0xe800                         # filter cutoff, one byte per tick (under the KERNAL)
assert CUT_A + SND <= 0xf000, hex(CUT_A + SND)
REGIONS = [(page_up(REC + 5 * TICKS), 0x4000), (CAPT + 0x20, 0x6000), (0x8400, 0xa000), (0xc000, 0xcf00)]
MUSIC_A = 0xe000                       # RAM under the KERNAL (off while the demo runs): music
BOXT = 0xf000                          # box table, 4 pages
MUSICCODE = 0xf400                     # the music player (src/hairline.asm puts it here)
saddr, ri, pc = [], 0, REGIONS[0][0]
for st in streams:
    while pc + len(st) > REGIONS[ri][1]:
        ri += 1; assert ri < len(REGIONS), 'out of memory for streams'; pc = REGIONS[ri][0]
    saddr.append(pc); pc += len(st)
used = sum(len(s) for s in streams)


# ------------------------------------------------------------------ glow while writing
# Colour is per 8x8 cell. A cell the pen reaches flashes white, turns yellow, then settles on
# the line's light grey. Events: tick, cell low byte, cell high bits | colour << 4; $ff ends.
GLOW = [(0, 1), (4, 7), (18, 15)]      # (ticks after first ink, colour): white 0.16 s, yellow 0.56 s


def glow_events():
    from PIL import Image
    first = {}
    for T in range(HOLD_END):
        img = Image.new('1', (320, 200), 0)
        draw_runs(img, runs_of(T))
        for (x, y) in [(x, y) for y in range(200) for x in range(0, 320) if img.getpixel((x, y))]:
            c = (y >> 3) * 40 + (x >> 3)
            first.setdefault(c, T)
    ev = sorted((t0 + dt, c, col) for c, t0 in first.items() for dt, col in GLOW)
    out = []
    for t, c, col in ev:
        assert t < 255
        out += [t, c & 255, (c >> 8) | (col << 4)]
    return out + [255]


# ------------------------------------------------------------------ music
# 150 BPM: a beat is 20 frames, a bar 80 frames = 40 ticks, so a caption (160 ticks) is 4 bars.
# Events: frame (2 bytes), command (voice in bits 0-1, kind in bits 2-4), argument.
# Kinds: 0 note on (argument: note, MIDI - 24), 1 gate off, 2 instrument, 3 chord (0, minor, major).
BEAT, BAR = 20, 80
INSTR = [  # wave (no gate), attack/decay, sustain/release
    (0x40, 0xa0, 0xf9),   # 0 drone: pulse, slow attack, long release
    (0x40, 0x05, 0x96),   # 1 bass: plucked pulse
    (0x40, 0x08, 0x65),   # 2 arpeggio: pulse, quick decay to a middle sustain
    (0x10, 0x0a, 0xc8),   # 3 lead: triangle
]
INSTR += [
    (0x40, 0x05, 0x9a),   # 4 bass, long release (the ending rings out)
    (0x40, 0x08, 0x6a),   # 5 arpeggio, long release
    (0x10, 0x0a, 0xca),   # 6 lead, long release
    (0x80, 0x09, 0x00),   # 7 splash: noise, quick decay
]
MINOR, MAJOR = 1, 2
CHORD = {'Am': (45, 57, MINOR), 'F': (41, 53, MAJOR), 'C': (48, 60, MAJOR), 'G': (43, 55, MAJOR),
         'E': (40, 52, MAJOR), 'A1': (33, 57, MINOR)}
LEAD = {   # per bar: (beats, MIDI note)
    'Am': [(1, 76), (1, 74), (2, 72)], 'F': [(3, 69), (1, 72)], 'C': [(1, 67), (1, 64), (2, 67)],
    'G': [(3, 74), (1, 71)], 'G2': [(2, 74), (2, 76)],
    # the ending: rising to a high A over F G E Am, the A held until the release
    'tF': [(1, 72), (1, 74), (2, 76)], 'tG': [(1, 74), (1, 76), (2, 79)], 'tE': [(2, 80), (2, 76)],
    'tAm': [(4, 81)],
}


def music_events():
    ev = []
    def at(frame, voice, kind, arg): ev.append((int(frame), voice | (kind << 2), arg))
    gate_off_all = (END_START + CONTRACT) * 2
    # before the song: the drone under the writing, the arpeggio once the line is a horizon
    at((INTRO + 25) * 2, 0, 2, 0); at((INTRO + 25) * 2, 0, 0, 45 - 24)
    at(PULL_END * 2, 1, 2, 2); at(PULL_END * 2, 1, 3, MINOR); at(PULL_END * 2, 1, 0, 57 - 24)
    # the song: one bar per 40 ticks from the first caption
    bars = ['Am', 'F', 'C', 'G'] * 6 + ['F', 'G', 'E', 'Am', 'A1']
    lead = {b: n for b, n in enumerate(['Am', 'F', 'C', 'G'] * 6) if 4 <= b < 12 or 20 <= b < 24}
    lead[11] = 'G2'
    lead.update({24: 'tF', 25: 'tG', 26: 'tE', 27: 'tAm'})
    at(CAP_START * 2, 0, 2, 1); at(CAP_START * 2, 2, 2, 3)
    for b, name in enumerate(bars):
        f0 = (CAP_START + 40 * b) * 2
        if f0 >= gate_off_all: break
        bass, arp, kind = CHORD[name]
        if name == 'A1':                                  # the last chord: one long low A
            at(f0, 0, 0, bass - 24)
        else:
            for i, off in enumerate([0, None, 0, 12, None, 0, 7, None]):     # eighths
                if off is not None and f0 + 10 * i < gate_off_all:
                    at(f0 + 10 * i, 0, 0, bass + off - 24); at(f0 + 10 * i + 8, 0, 1, 0)
        at(f0, 1, 3, kind); at(f0, 1, 0, arp - 24)
        if b in lead:
            t = f0
            for beats, note in LEAD[lead[b]]:
                if t < gate_off_all:
                    at(t, 2, 0, note - 24)
                    if lead[b] != 'tAm': at(t + beats * BEAT - 3, 2, 1, 0)   # the last A rings on
                t += beats * BEAT
    # just before the release: long releases, so everything rings out while the line shrinks
    for v, ins in ((0, 4), (1, 5), (2, 6)): at(gate_off_all - 1, v, 2, ins)
    # the flash: a noise splash on voice 3
    flash = (END_START + CONTRACT + 21) * 2
    at(flash, 2, 2, 7); at(flash, 2, 0, 84 - 24)
    ev.sort(key=lambda e: (e[0], e[1] >> 2 != 2))   # instrument changes first in a frame
    out = []
    for f, c, a in ev:
        assert f <= gate_off_all or f == (END_START + CONTRACT + 21) * 2, f
        out += [f & 255, f >> 8, c, a]
    return out + [255, 255, 0, 0]


def note_table():
    lo, hi = [], []
    for n in range(96):
        v = int(round(440 * 2 ** ((n + 24 - 69) / 12) * 16777216 / 985248))
        v = min(v, 65535); lo.append(v & 255); hi.append(v >> 8)
    return lo, hi


# ------------------------------------------------------------------ logo
# In the blank caption slot: columns lo..hi-1 of the logo block (16 x 16 cells, screen columns
# 12-27, rows 0-15) are shown. It wipes in left to right, holds, and wipes out left to right.
LOGO_C0 = 12
LOGO_K = next(i for i, c in enumerate(CAPTIONS) if not c[0])
LOGO_T0 = CAP_AT[LOGO_K]
LOGO_LEN = sum(CAPTIONS[LOGO_K][1:])
LOGO_A = 0xf500                         # bitmap 2 KB, colours, lo/hi tables (under the KERNAL)


def logo_state(T):
    i = T - LOGO_T0
    if not 0 <= i < LOGO_LEN: return 0, 0
    wipe = 16
    if i < wipe: return 0, i + 1
    out = LOGO_LEN - 6 - wipe
    if i < out: return 0, 16
    return min(16, i - out + 1), 16


def emit(path):
    global pc, ri
    assert (51 + HY) & 7 != 3 and (51 + TQ[0][1]) & 7 != 3, 'border line on a badline'
    glow = glow_events()
    while pc + len(glow) > REGIONS[ri][1]:
        ri += 1; assert ri < len(REGIONS), 'out of memory for glow'; pc = REGIONS[ri][0]
    glow_at = pc
    assert {r['bord'] for r in rec} <= {0, HY, TQ[0][1]}, {r['bord'] for r in rec}
    L = ['; generated by tools/gen_hairline.py, do not edit', f'NT = {NT}', f'REC = ${REC:04x}',
         f'CUT = ${CUT_A:04x}', f'TX = ${TX_A:04x}', f'TY = ${TY_A:04x}',
         f'SQLO = ${SQLO:04x}', f'SQHI = ${SQHI:04x}', f'CYL = ${CYL:04x}', f'HY = {HY}',
         f'LASTT = {TICKS - 1}', f'SNDLAST = {SND - 1}',
         f'GATEOFF = {(END_START + CONTRACT) * 2}', f'MUTE = {(END_START + CONTRACT + 21) * 2 + 45}',
         f'FLASH = {(END_START + CONTRACT + 21) * 2}',
         f'RESETF = {(END_START + CONTRACT + 21) * 2 + 19 + 50}', f'GLOWEV = ${glow_at:04x}',
         f'PENY = {TQ[0][1]}', '']
    def block(addr, data):
        L.append(f'* = ${addr:04x}')
        for i in range(0, len(data), 16):
            L.append('        !byte ' + ','.join(str(v) for v in data[i:i + 16]))
    recs, boxes = [], {}
    for r in rec:
        a = saddr[r['sid']] if r['sid'] is not None else 0
        c0, c1, r0, r1 = r['box']
        bb = 0x80 if r['bord'] == HY else 0x40 if r['bord'] else 0    # line through the borders
        hi = 0x20 if r['capk'] is not None and (r['capk'] + 1) & 8 else 0   # caption number bit 3
        key = (c0, c1, r0 | (0x80 if r['redraw'] else 0) | hi, r1 | bb)
        boxes.setdefault(key, len(boxes))
        recs += [r['cnt'], a & 255, a >> 8, boxes[key], r['cap']]
    assert len(boxes) <= 256, len(boxes)
    block(REC, recs)
    bt = sorted(boxes, key=boxes.get)
    L.append(f'BXC0 = ${BOXT:04x}'); L.append(f'BXC1 = ${BOXT + 0x100:04x}')
    L.append(f'BXR0 = ${BOXT + 0x200:04x}'); L.append(f'BXR1 = ${BOXT + 0x300:04x}')
    for i in range(4): block(BOXT + 0x100 * i, [b[i] for b in bt])
    print(f'{len(boxes)} boxes')
    block(CUT_A, cut)
    block(TX_A, [x for x, _ in TQ] + [0])
    block(TY_A, [y for _, y in TQ] + [0])
    block(SQLO, [(n * n // 4) & 255 for n in range(256)])
    block(SQHI, [(n * n // 4) >> 8 for n in range(256)])
    assert 2 * (len(caps) + 1) <= 0x20, 'caption tables overflow'
    L.append(f'* = ${CAPT:04x}')
    L.append('capxh   !byte 0' + ''.join(f', ${(CAPP >> 8) + 2 * k:02x}' for k in range(len(caps))))
    L.append('capn    !byte 0' + ''.join(f', {len(c["x"]) if c else 0}' for c in caps))
    for k, c in enumerate(caps):
        if not c: continue
        block(CAPP + 0x200 * k, c['x'])
        block(CAPP + 0x200 * k + 0x100, c['y'])
    for a, st in zip(saddr, streams):
        block(a, st)
    block(glow_at, glow)
    mev = music_events(); nlo, nhi = note_table()
    L.append(f'NOTELO = ${MUSIC_A:04x}'); L.append(f'NOTEHI = ${MUSIC_A + 96:04x}')
    L.append(f'INSTWV = ${MUSIC_A + 192:04x}'); L.append(f'INSTAD = ${MUSIC_A + 200:04x}')
    L.append(f'INSTSR = ${MUSIC_A + 208:04x}'); L.append(f'MUSICEV = ${MUSIC_A + 256:04x}')
    assert len(INSTR) <= 8
    pad = lambda v: v + [0] * (8 - len(v))
    block(MUSIC_A, nlo + nhi + pad([i[0] for i in INSTR]) + pad([i[1] for i in INSTR]) + pad([i[2] for i in INSTR]))
    block(MUSIC_A + 256, mev)
    assert MUSIC_A + 256 + len(mev) <= CUT_A, hex(MUSIC_A + 256 + len(mev))
    L.append(f'MUSICCODE = ${MUSICCODE:04x}')
    print(f'music: {len(mev) // 4} events, ends at ${MUSIC_A + 256 + len(mev):04x}')
    canvas, colours, _, _ = logo.convert()
    st = [logo_state(LOGO_T0 + i) for i in range(LOGO_LEN)]
    assert LOGO_LEN <= 128
    block(LOGO_A, logo.cells(canvas))
    block(LOGO_A + 0x800, [c for row in colours for c in row])
    block(LOGO_A + 0x900, [lo for lo, _ in st]); block(LOGO_A + 0x980, [hi for _, hi in st])
    L.append(f'LOGOBM = ${LOGO_A:04x}'); L.append(f'LOGOCOL = ${LOGO_A + 0x800:04x}')
    L.append(f'LOGOLO = ${LOGO_A + 0x900:04x}'); L.append(f'LOGOHI = ${LOGO_A + 0x980:04x}')
    L.append(f'LOGOT0 = {LOGO_T0}'); L.append(f'LOGOLEN = {LOGO_LEN}'); L.append(f'LOGOC0 = {LOGO_C0}')
    logocode = (CUT_A + SND + 15) & ~15          # between the filter table and the box table
    assert logocode + 0x160 <= BOXT, hex(logocode)
    L.append(f'LOGOCODE = ${logocode:04x}')
    print(f'glow: {len(glow) // 3} colour changes at ${glow_at:04x}')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w').write('\n'.join(L) + '\n')


# ------------------------------------------------------------------ preview (same algorithm as the player)
def plot_seg(img, a, b):
    (xa, ya), (xb, yb) = a, b
    if xb < xa: (xa, ya), (xb, yb) = (xb, yb), (xa, ya)
    x, y = xa * 2, ya; dx = (xb - xa) * 2; dy = abs(yb - ya); sy = 1 if yb >= ya else -1
    if dy < dx:
        err = dx >> 1
        for _ in range(dx + 1):
            img.putpixel((x, y), 1); x += 1; err -= dy
            if err < 0: err += dx; y += sy
    else:
        err = dy >> 1
        for _ in range(dy + 1):
            img.putpixel((x, y), 1); y += sy; err -= dx
            if err < 0: err += dy; x += 1


def draw_runs(img, runs):
    for run in runs:
        if len(run) == 1: img.putpixel((run[0][0] * 2, run[0][1]), 1)
        for a, b in zip(run, run[1:]): plot_seg(img, a, b)


def runs_of(T):
    r = rec[T]; runs = []
    if r['cnt']:
        runs = [TQ[:r['cnt']]]
    else:
        st = streams[r['sid']]; cur = []
        for x, y in zip(st[0::2], st[1::2]):
            if y >= 0xfe:
                if cur: runs.append(cur)
                cur = []
                if y == 0xff: break
            else:
                cur.append((x, y))
        if r['capk'] is not None:
            l5 = r['cap'] & 31
            runs.append(cap_points(caps[r['capk']], 64 if l5 == 31 else 2 * l5))
    return runs


def preview():
    from PIL import Image, ImageDraw
    os.makedirs('build/frames', exist_ok=True)
    frames = []
    for T in range(TICKS):
        ink = Image.new('1', (320, 200), 0)
        draw_runs(ink, runs_of(T))
        if rec[T]['bord']: ink.putpixel((319, rec[T]['bord']), 1)
        lo, hi = logo_state(T)
        if hi > lo:
            if not hasattr(preview, 'logo'): preview.logo = logo.convert()[0]
            part = preview.logo.crop((lo * 8, 0, hi * 8, 128))
            ink.paste(1, ((LOGO_C0 + lo) * 8, 0), part)
        frames.append(ink)
        ink.convert('RGB').save(f'build/frames/{T:04d}.png')
    picks = list(range(0, TICKS, 14))
    sheet = Image.new('RGB', (10 * 160, ((len(picks) + 9) // 10) * 100), (40, 40, 40))
    dr = ImageDraw.Draw(sheet)
    for n, T in enumerate(picks):
        x, y = (n % 10) * 160, (n // 10) * 100
        sheet.paste(frames[T].convert('RGB').resize((160, 100), Image.LANCZOS), (x, y))
        dr.text((x + 2, y + 2), f'{T / 25:.1f}s', fill=(255, 200, 0))
    sheet.save('build/sheet.png')
    frames[170].convert('RGB').resize((640, 400), Image.NEAREST).save('build/word.png')


if __name__ == '__main__':
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    emit('build/hairline_data.asm')
    open('build/pen.asm', 'w').write(f'; generated by tools/gen_hairline.py\nPENY = {TQ[0][1]}\n')
    npts = [len(s) // 2 for s in streams]
    print(f'{TICKS} ticks ({TICKS / 25:.1f} s), {len(streams)} streams, {used} bytes, end ${pc:04x}, '
          f'captions {[ (c["text"], c["unit"], len(c["x"])) for c in caps if c]}, records end ${REC + 5 * TICKS:04x}')
    if '--preview' in sys.argv:
        preview(); print('build/sheet.png, build/word.png, build/frames/')
