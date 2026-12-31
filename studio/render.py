#!/usr/bin/env python3
"""render.py REEL --probe 1,2.5 | --strip a:b:n | --out FILE [--workers 3] [--audio audio/mix.wav] ; --cues writes audio/cues.json"""
import argparse, importlib.util, json, multiprocessing as mp, pathlib, subprocess, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import skia, numpy as np
from reel import W, H, FPS
def load(reel):
    sp = importlib.util.spec_from_file_location('scene', pathlib.Path(reel)/'scene.py'); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m.Scene(pathlib.Path(reel))
def frame(sc, f, surf):
    c = surf.getCanvas(); c.clear(0xFF000000); sc.draw(c, f/FPS, f); return surf
def work(a):
    reel, i, f0, f1, crf = a; sc = load(reel); surf = skia.Surface(W, H); out = pathlib.Path(reel)/f'work/part{i:02d}.mp4'
    p = subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf',str(crf),'-threads','3','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',str(out)], stdin=subprocess.PIPE)
    for f in range(f0, f1): p.stdin.write(frame(sc, f, surf).toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    p.stdin.close(); p.wait(); return str(out)
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('reel'); ap.add_argument('--probe'); ap.add_argument('--strip'); ap.add_argument('--out'); ap.add_argument('--audio', default='audio/mix.wav'); ap.add_argument('--workers', type=int, default=3); ap.add_argument('--crf', type=int, default=17); ap.add_argument('--cues', action='store_true'); ap.add_argument('--sheet', default='work/sheet.jpg'); ap.add_argument('--scale', type=float, default=.3)
    a = ap.parse_args(); reel = pathlib.Path(a.reel).resolve(); (reel/'work').mkdir(exist_ok=True); sc = load(reel); N = round(sc.T.total*FPS)
    if a.cues: (reel/'audio/cues.json').write_text(json.dumps(dict(total=sc.T.total, bpm=getattr(sc,'bpm',104), music=getattr(sc,'music',1), voice_db=getattr(sc,'voice_db',0), room=getattr(sc,'room',.74), step=getattr(sc,'step',.46), cues=sc.cues, score=getattr(sc,'score',[]), beds=getattr(sc,'beds',[]), cuts=[s[0] for s in sc.shots], kinds=[[s[2], s[3]] if len(s) > 4 and s[2] in ('world', 'space', 'build', 'data', 'clip', 'photo') else ['clip', ''] for s in sc.shots]), indent=1)); print(len(sc.cues), 'cues', len(sc.shots), 'shots')
    ts = None
    if a.probe: ts = [float(x) for x in a.probe.split(',')]
    if a.strip: p, q, n = a.strip.split(':'); ts = list(np.linspace(float(p), float(q), int(n)))
    if ts:
        from PIL import Image, ImageDraw
        w, h = int(W*a.scale), int(H*a.scale); cols = min(8, len(ts)); S = Image.new('RGB', (cols*(w+6), -(-len(ts)//cols)*(h+6)), '#444'); surf = skia.Surface(W, H); t0 = time.time()
        for i, t in enumerate(ts):
            im = Image.fromarray(frame(sc, round(t*FPS), surf).toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3].copy()).resize((w, h)); ImageDraw.Draw(im).text((4, 4), f'{t:.2f}', fill='yellow'); S.paste(im, ((i % cols)*(w+6), i//cols*(h+6)))
        S.save(reel/a.sheet); print(f'{(time.time()-t0)/len(ts):.2f}s per frame')
    if a.out:
        t0 = time.time(); n = a.workers*3; e = [round(N*i/n) for i in range(n+1)]
        with mp.get_context('spawn').Pool(a.workers) as pool: parts = pool.map(work, [(str(reel), i, e[i], e[i+1], a.crf) for i in range(n)], chunksize=1)
        (reel/'work/parts.txt').write_text(''.join(f"file '{p}'\n" for p in parts)); au = reel/a.audio
        cmd = ['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',str(reel/'work/parts.txt')]+(['-i',str(au),'-c:a','aac','-b:a','256k','-ar','48000'] if au.exists() else [])+['-c:v','copy','-movflags','+faststart','-t',f'{N/FPS:.3f}',a.out]
        subprocess.run(cmd, check=True); print(f'{N} frames in {time.time()-t0:.0f}s -> {a.out}')
