#!/usr/bin/env python3
"""fit.py PICTURE SOUND OUT [--from MB --to MB] : joins picture and sound and leaves no notes in the file (no encoder, title, comment or date).
A film up to the upper size stays exactly as it is, at full quality. Only a heavier one is pressed, in two careful passes, and lands inside the range.
The range is in size.json. The free storeroom takes no file over 50 MB, so "to" stays under that. A finished sound (mp4) is copied, a wav is packed."""
import json, pathlib, subprocess, sys, tempfile
def size(): r = json.loads((pathlib.Path(__file__).parent/'size.json').read_text()); return r['from'], r['to']
def ff(*a): subprocess.run(['ffmpeg', '-y', '-v', 'error', *map(str, a)], check=True)
def join(pic, snd, out): ff('-i', pic, '-i', snd, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', *(['-c:a', 'aac', '-b:a', '256k'] if str(snd).endswith('.wav') else ['-c:a', 'copy']), '-map_metadata', '-1', '-map_chapters', '-1', '-fflags', '+bitexact', '-flags:v', '+bitexact', '-flags:a', '+bitexact', '-bsf:v', 'filter_units=remove_types=6', '-movflags', '+faststart', out)
def fit(pic, snd, out, lo=None, hi=None, tmp=None):
    a, b = size(); lo, hi = lo or a, hi or b; out = pathlib.Path(out); mb = lambda: out.stat().st_size/1e6
    join(pic, snd, out)
    if mb() <= hi: return mb()
    sec = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(pic)], capture_output=True, text=True, check=True).stdout); goal = (lo+hi)/2; was = mb()
    with tempfile.TemporaryDirectory(dir=tmp or out.parent) as t:
        kb = goal*8000/sec-270; T = ['-c:v', 'libx264', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-an', '-passlogfile', f'{t}/p']
        for k in range(4):
            r = ['-b:v', f'{kb:.0f}k', '-maxrate', f'{kb*2:.0f}k', '-bufsize', f'{kb*3:.0f}k']
            if k == 0: ff('-i', pic, *T, *r, '-pass', '1', '-f', 'null', '/dev/null')
            ff('-i', pic, *T, *r, '-pass', '2', f'{t}/v.mp4'); join(f'{t}/v.mp4', snd, out); print(f'{out.name}: {was:.1f} MB was over {hi:g}, pressed to {mb():.1f} MB', flush=True)
            if lo <= mb() <= hi: return mb()
            kb += (goal-mb())*8000/sec
    sys.exit(f'NO  {out.name} does not land between {lo:g} and {hi:g} MB: {mb():.1f}')
if __name__ == '__main__':
    A = sys.argv[1:]; o = lambda k: float(A[A.index(k)+1]) if k in A else None
    if len(A) < 3: sys.exit(__doc__)
    print(f"{fit(A[0], A[1], A[2], o('--from'), o('--to'), pathlib.Path(A[0]).parent):.1f} MB")
