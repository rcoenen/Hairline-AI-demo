"""Record the demo to build/hairline.mp4: every frame from VICE plus its sound.

VICE (Homebrew) has no video recorder, so: run build/hairline.prg with the remote monitor and a
WAV sound file, break at the demo's interrupt (once per frame), save a screenshot at every break,
continue. Emulation stops at each break, so the WAV stays in emulated time. Then FFmpeg joins
the frames (50 fps) and the sound, from the first frame on.

With --disk it records build/hairline.d64 from power-on instead: the start screen, LOAD, the
loader stripes, the demo and the reset. There is no demo interrupt to break on before the demo
runs, so it breaks on any instruction at the start of raster line 256 (in the lower border),
once per frame whatever runs; VICE's cycle counter drops a second stop in the same frame and
syncs the sound, which starts at power-on. -> build/hairline_disk.mp4

usage: python3 tools/record_video.py [seconds]          (default: until shortly after the reset)
       python3 tools/record_video.py --disk [seconds]   (default: 86 s from power-on)
"""
import os, re, shutil, socket, subprocess, sys, time

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
subprocess.run(['acme', '-l', 'build/hairline.sym', 'src/hairline.asm'], check=True)
sym = {k: int(v, 16) for k, v in re.findall(r'^\s*(\w+)\s*=\s*\$([0-9a-f]+)', open('build/hairline.sym').read(), re.M)}
data = open('build/hairline_data.asm').read()
resetf = int(re.search(r'^RESETF = (\d+)', data, re.M).group(1))
disk = '--disk' in sys.argv
args = [a for a in sys.argv[1:] if a != '--disk']
frames = int(float(args[0]) * 50) if args else (86 * 50 if disk else resetf + 200)

shutil.rmtree('build/vid', ignore_errors=True); os.makedirs('build/vid')
if os.path.exists('build/vid.wav'): os.remove('build/vid.wav')
# VICE runs inside build/ (ignored by git): a command garbled while the emulator runs can save a
# screenshot under a broken name, and that must not land in the repository.
start_args = (['-drive8truedrive', '+autostart-warp', '-autostart', 'hairline.d64'] if disk else
              ['+autostart-delay-random', '-autostartprgmode', '1', '-autostart', 'hairline.prg'])
vice = subprocess.Popen(['x64sc', '-default', '-console', '-pal', '-sound', '-sounddev', 'wav',
                         '-soundarg', 'vid.wav', '-remotemonitor', '-remotemonitoraddress',
                         'ip4://127.0.0.1:6510'] + start_args, cwd='build',
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(100):
        try:
            s = socket.create_connection(('127.0.0.1', 6510), timeout=0.5); break
        except OSError:
            time.sleep(0.2)
    s.settimeout(3)

    def until(want=b''):
        # The monitor may send its prompt before a command's output: wait for the output too.
        buf = b''
        while not (want in buf and re.search(rb'\(C:\$[0-9a-f]{4}\) $', buf)):
            buf += s.recv(65536)
        return buf.decode(errors='replace')

    def cmd(c, want=b''):
        s.sendall((c + '\n').encode()); return until(want)

    def mem(a, b):
        out = cmd(f'm {a:04x} {b:04x}', b'>C:')
        return [int(v, 16) for line in out.splitlines()
                for m in [re.search(r'>C:[0-9a-f]{4}\s+((?:[0-9a-f]{2}\s+)+)', line)] if m for v in m.group(1).split()]

    if disk:
        cmd('break exec 0000 ffff if (RL == $100) && (CY < $08)', b'BREAK')
        clock = lambda out: int(re.findall(r'\s(\d+)\s*\n', out)[-1])
        c0 = last = None; i = 0
        while i < frames:
            c = clock(cmd('x', b'Stop on'))
            if last is not None and c - last < 10000: continue     # a second stop in this frame
            if c0 is None: c0 = c
            last = c
            cmd(f'screenshot "vid/{i:05d}.png" 2'); i += 1
            if i % 500 == 0: print(f'frame {i}/{frames}', flush=True)
        s.sendall(b'quit\n')
        raise SystemExit
    while mem(0xcffe, 0xcfff)[:2] != [0x48, 0x4c]:      # the program has started (its "HL" marker)
        s.sendall(b'x\n'); time.sleep(0.05)
    cmd(f'break {sym["irq"]:04x}', b'BREAK')
    cmd('x', b'Stop on')                                  # first break: the start of a frame
    f0 = (lambda m: m[0] + 256 * m[1])(mem(0x0f, 0x10))
    i = 0
    while i < frames:
        cmd(f'screenshot "vid/{i:05d}.png" 2')
        i += 1
        try:
            cmd('x', b'Stop on')
        except socket.timeout:          # the demo reset the C64: its interrupt never comes again
            break
        if i % 500 == 0: print(f'frame {i}/{frames}', flush=True)
    s.settimeout(10)
    for _ in range(110):                # then about 2 s of the reset and the start screen, by the clock
        time.sleep(0.015)
        cmd(f'screenshot "vid/{i:05d}.png" 2'); i += 1
        s.sendall(b'x\n')
    print(f'{i} frames')
    s.sendall(b'quit\n')
except SystemExit:
    pass
finally:
    time.sleep(2); vice.kill()

# VICE sometimes skips a screenshot in the clock-timed tail: repeat the previous frame there.
have = sorted(int(f[:-4]) for f in os.listdir('build/vid'))
for n in range(1, have[-1] + 1):
    if not os.path.exists(f'build/vid/{n:05d}.png'):
        shutil.copy(f'build/vid/{n - 1:05d}.png', f'build/vid/{n:05d}.png')

if disk:
    # Start at the first frame that shows the complete start screen: the header, the BYTES FREE
    # line to its end, and READY. (before it: black, the boot garbage, a half-printed screen).
    from PIL import Image
    LB = (115, 133, 255)
    def complete(n):
        im = Image.open(f'build/vid/{n:05d}.png').convert('RGB')
        row = lambda r: [x for x in range(32, 352) if any(im.getpixel((x, 35 + 8 * r + y)) == LB for y in range(8))]
        return row(1) and row(5) and max(row(3) or [0]) > 300
    first = next(n for n in range(len(os.listdir('build/vid'))) if complete(n))
    start = c0 / 985248 + first / 50    # the WAV starts at power-on, cycle 0
    print(f'first frame at cycle {c0}; the start screen is complete at frame {first}; sound from {start:.3f} s')
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-framerate', '50', '-start_number', str(first),
                    '-i', 'build/vid/%05d.png',
                    '-ss', f'{start:.3f}', '-i', 'build/vid.wav',
                    '-vf', 'scale=iw*3:ih*3:flags=neighbor', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                    '-crf', '18', '-c:a', 'aac_at', '-b:a', '192k', '-shortest', 'build/hairline_disk.mp4'], check=True)
    print('build/hairline_disk.mp4'); sys.exit()

# The sound: the program's frame counter was f0 at the first screenshot. Find the program start in
# the WAV from the note's attack (it starts at frame GATEON of the music events) and cut from there.
import wave, numpy as np
w = wave.open('build/vid.wav'); sr = w.getframerate()
a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float)
env = [np.sqrt((a[i * sr // 100:(i + 1) * sr // 100] ** 2).mean()) for i in range(len(a) * 100 // sr)]
onset = next(i for i, v in enumerate(env) if v > 300) / 100
sys.path.insert(0, 'tools'); import gen_hairline as g
gate = (g.INTRO + 25) * 2
start = onset - (gate - f0) / 50 - 0.05
print(f'first frame = program frame {f0}; sound starts at {onset:.2f} s in the WAV; cutting at {start:.2f} s')
subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-framerate', '50', '-i', 'build/vid/%05d.png',
                '-ss', f'{max(0, start):.3f}', '-i', 'build/vid.wav',
                '-vf', 'scale=iw*3:ih*3:flags=neighbor', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18',
                '-c:a', 'aac_at', '-b:a', '192k', '-shortest', 'build/hairline.mp4'], check=True)
print('build/hairline.mp4')
