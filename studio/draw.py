#!/usr/bin/env python3
"""draw.py : draws a film, whoever draws it. One command for every look, by day and at night.
  draw.py REEL --probe 1,2.5,4 [--scale .3] [--sheet work/x.jpg]      stills on one sheet
  draw.py REEL --strip 9:10.5:8 [--sheet work/x.jpg]                  a move, picture by picture
  draw.py REEL --out                                                  the whole film without sound -> work/film.mp4
  draw.py REEL --covers                                               three covers -> outputs/REEL/
What lies in reels/REEL/film/ decides: make.sh, or own/make.sh for a whole channel (any other skill or an own template: it gets the name of the file to make, 1080 x 1920, 30 pictures a second; covers are film/cover1.jpg to cover3.jpg) | index.html (page.py) | index.jsx (remotion.py) | nothing: scene.py (render.py)
At night the lock keeps every inner door of the Mac shut, and films from web pages need one. Then this leaves a note, and night/night.py draws in a locked room of its own: no internet, no keys, no private folders, it can write only into this reel."""
import json, os, pathlib, re, shutil, socket, subprocess, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config as C, style
HERE = pathlib.Path(__file__).parent


MINE = C.ROOT/'own/make.sh'                          # a channel with a template of its own: one script for all its reels, called with the folder of the reel and the name of the film
def maker(r): f = r/'film'; return 'own' if (f/'make.sh').exists() or MINE.exists() and not (f/'index.html').exists() and not (f/'index.jsx').exists() and (style.mine() or {}).get('maker') == 'own' else 'page' if (f/'index.html').exists() else 'remotion' if (f/'index.jsx').exists() else 'scene'
def door():
    """Can a program here talk to another one on this Mac? In the night lock it cannot."""
    try:
        with socket.socket() as s: s.bind(('127.0.0.1', 0)); return True
    except OSError: return False


def clean(a):
    """Only these words are understood, at night too: nothing else can be handed into the drawing room."""
    a, out, k = list(a), [], 0
    while k < len(a):
        w, v = a[k], a[k+1] if k+1 < len(a) else ''
        if w in ('--out', '--covers'): out.append(w); k += 1 if v.startswith('--') or not v else 2; continue
        ok = dict([('--probe', r'\d+(\.\d+)?(,\d+(\.\d+)?){0,63}'), ('--strip', r'\d+(\.\d+)?:\d+(\.\d+)?:\d{1,2}'), ('--scale', r'0?\.\d{1,3}|1'), ('--sheet', r'work/[\w-]{1,60}\.jpg')]).get(w)
        if not ok or not re.fullmatch(ok, v): sys.exit(f'NO  not understood: {w} {v}\n\n{__doc__}')
        out += [w, v]; k += 2
    if not {'--probe', '--strip', '--out', '--covers'} & set(out): sys.exit(__doc__)
    return out


def run(*c, **k): p = subprocess.run([str(x) for x in c], **k); p.returncode and sys.exit(p.returncode)
def draw(r, a):
    n = r.name; m = maker(r); opt = lambda k, d: a[a.index(k)+1] if k in a else d; film, cover = r/'work/film.mp4', C.ROOT/'outputs'/n/f'{n}_cover.jpg' if r.parent == C.ROOT/'reels' else r.parent.parent/'outputs'/n/f'{n}_cover.jpg'; (r/'work').mkdir(exist_ok=True); look = []
    if '--strip' in a: p, q, k = opt('--strip', '').split(':'); k = int(k); look = [str(round(float(p)+(float(q)-float(p))*i/max(1, k-1), 3)) for i in range(k)]
    if '--probe' in a: look = opt('--probe', '').split(',')
    sheet, scale = opt('--sheet', 'work/probe.jpg'), opt('--scale', '.3'); '--covers' in a and cover.parent.mkdir(parents=True, exist_ok=True)
    if m == 'own':
        if '--out' in a:
            if (r/'film/make.sh').exists(): run('bash', 'make.sh', film, cwd=r/'film')
            else: (r/'film').mkdir(exist_ok=True); run('bash', MINE, r, film, cwd=MINE.parent)
            film.exists() or sys.exit('NO  make.sh made no film')
        if look:
            if not film.exists(): sys.exit('NO  this film comes from another skill: draw it once with --out, then look at it')
            f = '+'.join(f'eq(n\\,{round(float(t)*30)})' for t in look); c = min(8, len(look)); run('ffmpeg', '-y', '-v', 'error', '-i', film, '-vf', f"select='{f}',scale=iw*{scale}:-2,tile={c}x{-(-len(look)//c)}:padding=6", '-frames:v', 1, '-fps_mode', 'vfr', r/sheet); print(r/sheet)
        for i, x, at in ((1, '', .02), (2, '_b', .4), (3, '_c', .75)) if '--covers' in a else ():      # no cover of its own: a picture out of the film
            c, to = r/f'film/cover{i}.jpg', str(cover).replace('.jpg', x+'.jpg')
            if c.exists(): shutil.copy2(c, to)
            else: run('ffmpeg', '-y', '-v', 'error', '-ss', round(json.loads((r/'audio/timing.json').read_text())['total']*at, 2), '-i', film, '-frames:v', 1, '-q:v', 2, to)
        return
    tool = [sys.executable, HERE/f'{m}.py', r] if m != 'scene' else [C.py('media'), HERE/'render.py', r]
    if look: run(*tool, '--probe', ','.join(look), '--scale', scale, '--sheet', sheet)
    if '--out' in a: run(*tool, '--out', film, *(['--audio', 'none'] if m == 'scene' else []))
    if '--covers' in a: run(C.py('media'), HERE/'cover.py', r, cover) if m == 'scene' else run(*tool, '--covers', cover)


def ask(r, a):
    """At night: a note for night.py, and its answer."""
    q, ans = r/'work/draw.ask', r/'work/draw.answer'; (r/'work').mkdir(exist_ok=True); ans.unlink(missing_ok=True); f = r/'work/draw.tmp'; f.write_text(json.dumps(a)); f.replace(q); t0 = time.time()
    while not ans.exists():
        if time.time()-t0 > 5400: q.unlink(missing_ok=True); sys.exit('NO  nobody answered from the drawing room')
        time.sleep(1)
    time.sleep(.2); d = json.loads(ans.read_text()); print(d['log']); sys.exit(0 if d['ok'] else 'NO  '+d['why'])


if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    r = pathlib.Path(sys.argv[1]); r = (r if r.is_dir() else C.ROOT/'reels'/r.name).resolve(); a = clean(sys.argv[2:]); r.is_dir() or sys.exit(f'NO  no reel called {r.name}')
    if maker(r) == 'scene' or door() or os.environ.get('DRAWING_ROOM'): draw(r, a)
    else: ask(r, a)
