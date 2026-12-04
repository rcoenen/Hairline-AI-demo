"""Check the music in a VICE recording (build/music.wav, made with -sounddev wav, no warp).

Finds when the program's sound starts, then for every bar of the song measures the lowest
strong pitch at the bar's first eighth (the bass) and the levels at the start and the end.
Claude cannot hear; this only checks pitches, timing and silence. Rob judges the music.
usage: python3 tools/music_check.py
"""
import math, os, re, wave, sys
import numpy as np

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
w = wave.open('build/music.wav'); sr = w.getframerate()
a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float)
if w.getnchannels() == 2: a = a.reshape(-1, 2).mean(axis=1)
sym = dict(re.findall(r'^(\w+) = \$?([0-9a-f]+)', open('build/hairline_data.asm').read(), re.M))
num = lambda k: int(sym[k], 16) if not sym[k].isdigit() else int(sym[k])
sys.path.insert(0, 'tools')
import gen_hairline as g

def rms(t0, t1): s = a[int(t0 * sr):int(t1 * sr)]; return float(np.sqrt((s * s).mean())) if len(s) else 0.0
env = [rms(i / 100, (i + 1) / 100) for i in range(int(len(a) / sr * 100))]
start = next(i for i, v in enumerate(env) if v > 300) / 100          # drone attack becomes audible
prog0 = start - (g.INTRO + 25) * 2 / 50 - 0.05                       # program start, roughly
print(f'audio {len(a) / sr:.1f} s, peak {int(np.abs(a).max())} of 32767, sound starts {start:.2f} s')

def pitch(t0, t1, lo=35, hi=140):      # the bass range, below the arpeggio
    s = a[int(t0 * sr):int(t1 * sr)] * np.hanning(int(t1 * sr) - int(t0 * sr))
    f = np.abs(np.fft.rfft(s, 1 << 16)); fr = np.fft.rfftfreq(1 << 16, 1 / sr)
    m = (fr > lo) & (fr < hi); i = np.argmax(f * m); return fr[i]

name = lambda hz: ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'][round(12 * math.log2(hz / 440) + 69) % 12]
bars = ['Am', 'F', 'C', 'G'] * 6 + ['F', 'G', 'E', 'Am', 'A1']
ok = 0
for b, ch in enumerate(bars):
    t = prog0 + (g.CAP_START + 40 * b) * 2 / 50
    if t + 0.15 > len(a) / sr: break
    hz = pitch(t + 0.02, t + 0.15)
    want = 440 * 2 ** ((g.CHORD[ch][0] - 69) / 12)
    good = abs(12 * math.log2(hz / want)) < 0.5
    ok += good
    print(f'bar {b:2d} {ch:3s} at {t:5.2f} s: bass {hz:6.1f} Hz ({name(hz)}), want {want:6.1f} ({name(want)}) {"ok" if good else "WRONG"}')
end = prog0 + num('MUTE') / 50
print(f'{ok}/{len(bars)} bars right. Level 0.5 s before the release {rms(end - 1.7, end - 1.2):.0f}, '
      f'1 s after mute {rms(end + 1, end + 2):.0f}')
