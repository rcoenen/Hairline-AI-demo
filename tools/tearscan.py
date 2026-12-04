"""Scan stop cycles across some frames and report broken shots (assembles once via shot.sh).
usage: python3 tools/tearscan.py start step count"""
import subprocess,sys
from PIL import Image
s,st,n=map(int,sys.argv[1:4])
X0,Y0,H=32,51,144
for i in range(n):
    c=s+i*st
    subprocess.run(['tools/shot.sh','proto/01_line/line.asm',str(c)],check=True,stdout=subprocess.DEVNULL)
    im=Image.open('build/line.png').convert('RGB').load()
    sp=[[y for y in range(H) if sum(im[X0+x,Y0+y])>600] for x in range(320)]
    bad=[x for x in range(320) if not sp[x] or sp[x][-1]-sp[x][0]+1!=len(sp[x])]
    gap=[x for x in range(1,320) if sp[x] and sp[x-1] and (sp[x][0]>sp[x-1][-1]+1 or sp[x-1][0]>sp[x][-1]+1)]
    miss=[y for x in bad if sp[x] for y in range(sp[x][0],sp[x][-1]) if y not in sp[x]]
    print(c, 'ok' if not bad and not gap else f'BROKEN bad={len(bad)} gaps={len(gap)} miss={min(miss) if miss else None}..{max(miss) if miss else None}')
