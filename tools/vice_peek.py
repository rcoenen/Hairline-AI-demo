"""Run a .prg in VICE (muted, headless, warp) and dump memory once the program's own
frame counter passes a value. Talks to VICE's remote monitor on 127.0.0.1:6510.

usage: python3 tools/vice_peek.py PRG COUNTER_ADDR UNTIL START END [MAGIC_ADDR MAGIC_HEX]
  e.g. tools/vice_peek.py build/hairline.prg 15 1100 c200 c2f9 c2fe 484c
Addresses in hex, UNTIL decimal. With MAGIC, waits until those bytes are in memory first,
so a counter that BASIC also uses before the program starts is not read too early.
Prints the bytes START..END, comma separated.
"""
import re, socket, subprocess, sys, time

prg, caddr, until, a, b = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3]), sys.argv[4], sys.argv[5]
magic = (int(sys.argv[6], 16), bytes.fromhex(sys.argv[7])) if len(sys.argv) > 7 else None
vice = subprocess.Popen(['x64sc', '-default', '-console', '-pal', '+sound', '-sounddev', 'dummy', '-warp',
                         '+autostart-delay-random', '-autostartprgmode', '1', '-remotemonitor',
                         '-remotemonitoraddress', 'ip4://127.0.0.1:6510', '-autostart', prg],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(100):
        try:
            s = socket.create_connection(('127.0.0.1', 6510), timeout=0.5); break
        except OSError:
            time.sleep(0.2)
    else:
        sys.exit('no monitor')

    def cmd(c, want=None):
        s.sendall((c + '\n').encode())
        if want is None:
            return ''
        buf, t0 = b'', time.time()
        while time.time() - t0 < 5:
            try:
                buf += s.recv(65536)
            except socket.timeout:
                continue
            if want in buf and re.search(rb'\(C:\$[0-9a-f]{4}\) $', buf): break
        return buf.decode(errors='replace')

    def mem(lo, hi):
        out = cmd(f'm {lo} {hi}', want=b'>C:')
        vals = []
        for line in out.splitlines():
            m = re.search(r'>C:([0-9a-f]{4})\s+((?:[0-9a-f]{2}\s+)+)', line)
            if m: vals += [int(v, 16) for v in m.group(2).split()]
        return vals

    while magic:
        m = mem(f'{magic[0]:04x}', f'{magic[0] + len(magic[1]) - 1:04x}')
        if bytes(m[:len(magic[1])]) == magic[1]: break
        cmd('x'); time.sleep(0.2)
    while True:
        v = mem(f'{caddr:04x}', f'{caddr + 1:04x}')
        if len(v) >= 2 and v[0] + 256 * v[1] >= until: break
        cmd('x'); time.sleep(0.5)
    n = int(b, 16) - int(a, 16) + 1
    print(','.join(map(str, mem(a, b)[:n])))
    cmd('quit')
finally:
    time.sleep(0.5); vice.kill()
