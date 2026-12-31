#!/usr/bin/env python3
"""see.py : the finished film on one sheet, made from the mp4 itself, so that it can be looked at. Works at night too.
  see.py REEL                    one picture per second        -> reels/REEL/work/see.jpg
  see.py REEL 12.5:14 [N]        N pictures between two moments (12), to judge a move
  see.py REEL covers             the three covers side by side"""
import pathlib, re, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import studio as S
if len(sys.argv) < 2: sys.exit(__doc__)
n = S.reel(S.load('reels'), sys.argv[1]); a = sys.argv[2] if len(sys.argv) > 2 else ''; o, w = S.OUT/n, S.ROOT/'reels'/n/'work'; w.mkdir(parents=True, exist_ok=True); f, out = o/f'{n}.mp4', w/'see.jpg'
run = lambda *x: subprocess.run(['ffmpeg', '-y', '-v', 'error', *map(str, x)], check=True)
if a == 'covers':
    C = [o/f'{n}_cover{x}.jpg' for x in ('', '_b', '_c') if (o/f'{n}_cover{x}.jpg').exists()]; out = w/'see_covers.jpg'
    run(*[y for c in C for y in ('-i', c)], '-filter_complex', ';'.join(f'[{i}]scale=360:-1[a{i}]' for i in range(len(C)))+';'+''.join(f'[a{i}]' for i in range(len(C)))+f'hstack={len(C)}', '-frames:v', 1, out)
elif re.fullmatch(r'[\d.]+:[\d.]+', a):
    p, q = map(float, a.split(':')); k = int(sys.argv[3]) if len(sys.argv) > 3 else 12; out = w/'see_move.jpg'; run('-ss', p, '-t', q-p, '-i', f, '-vf', f'fps={k/(q-p):.4f},scale=270:-2,tile={min(8, k)}x{-(-k//8)}', '-frames:v', 1, out)
else: run('-i', f, '-vf', 'fps=1,scale=216:-2,tile=10x7', '-frames:v', 1, out)
print(out)
