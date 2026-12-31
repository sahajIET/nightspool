#!/usr/bin/env python3
"""remotion.py : films of a channel whose look is made with Remotion (React). The rest of the studio stays the same: voice, words, sound, checks, posting.
  remotion.py new REEL_FOLDER           makes REEL/film with a first composition that already hears every spoken word, and a scene.py for shots and sound
  remotion.py REEL --probe 1,2.5,4 [--sheet work/x.jpg]     stills on one sheet
  remotion.py REEL --out FILE.mp4       the whole film, without sound
  remotion.py REEL --covers OUT.jpg     compositions Cover1, Cover2, Cover3 -> OUT.jpg, OUT_b.jpg, OUT_c.jpg
The tool box: python3 studio/webbox.py setup. Draw with studio/draw.py, which also knows the way at night.
In the film: useReel() gives {frame, t, line(id), word(id, 'moon'), total}, all from audio/timing.json. A cut or a word on the screen never hangs on a fixed second."""
import json, os, pathlib, shutil, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config as C
from webbox import BOX, CHROME, ENV, ready
INDEX = """import {registerRoot} from 'remotion';
import {Root} from './Root';
registerRoot(Root);
"""
REEL = """// what the voice says and when: the only clock of this film
import {createContext, useContext} from 'react';
import {useCurrentFrame} from 'remotion';
export const Voice = createContext(null);
const plain = w => w.toLowerCase().replace(/[^a-z0-9\\u0900-\\u097f]/g, '');
export const useReel = () => {
  const T = useContext(Voice), frame = useCurrentFrame(), line = id => T.lines.find(l => l.id === id);
  const word = (id, w, nth = 0) => { const W = line(id).words, m = W.filter(x => plain(x.w) === plain(w)), n = m.length ? m : W.filter(x => plain(x.w).startsWith(plain(w))); if (!n[nth]) throw new Error(`line ${id} has no word "${w}"`); return n[nth].s; };
  return {frame, t: frame / 30, total: T.total, lines: T.lines, line, word};
};
"""
ROOT = """import {Composition, Still} from 'remotion';
import {Voice} from './reel';
import {Film, Cover1, Cover2, Cover3} from './Film';
const heard = Part => props => <Voice.Provider value={props.timing}><Part /></Voice.Provider>;
const F = heard(Film), C = [Cover1, Cover2, Cover3].map(heard);
export const Root = () => <>
  <Composition id="Film" component={F} width={1080} height={1920} fps={30} durationInFrames={30} defaultProps={{timing: {total: 1, lines: []}}} calculateMetadata={({props}) => ({durationInFrames: Math.max(1, Math.round(props.timing.total * 30))})} />
  {C.map((X, i) => <Still key={i} id={`Cover${i + 1}`} component={X} width={1080} height={1920} defaultProps={{timing: {total: 1, lines: []}}} />)}
</>;
"""
FILM = """// The pictures of this reel. The look comes from brain/style.md of this channel, not from this first draft: replace everything you see here.
import {AbsoluteFill, interpolate} from 'remotion';
import {useReel} from './reel';
const soft = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'};
export const Film = () => {
  const {t, lines} = useReel(), l = [...lines].reverse().find(l => l.start <= t) || lines[0];
  return <AbsoluteFill style={{background: '#e9e4da', color: '#1c1a17', padding: '300px 234px 0 112px', fontFamily: 'Georgia, serif', fontSize: 112, lineHeight: 1.05}}>
    <div>{l.words.map((w, i) => <span key={i} style={{opacity: interpolate(t, [w.s - .05, w.s + .1], [.15, 1], soft)}}>{w.w} </span>)}</div>
  </AbsoluteFill>;
};
const Cover = ({children}) => <AbsoluteFill style={{background: '#e9e4da', color: '#1c1a17', justifyContent: 'center', padding: '0 112px', fontFamily: 'Georgia, serif', fontSize: 190, lineHeight: 1}}>{children}</AbsoluteFill>;
export const Cover1 = () => <Cover>First idea</Cover>, Cover2 = () => <Cover>Second idea</Cover>, Cover3 = () => <Cover>Third idea</Cover>;
"""
SCENE = '''"""Shots, sound and credits of this reel. The pictures are in film/ (Remotion)."""
from film import *


class Scene(Film):
    def __init__(s, root):
        super().__init__(root); S, w = s.T.S, s.T.w
        s.plan([(0 if i == 0 else l['start'], None, 'build', 'what this picture itself shows', '') for i, l in enumerate(s.T.lines.values())])      # one entry per shot, at the same words as the cuts in film/Film.jsx
        s.cue('boom', .02); s.chord(0, ['D3', 'A3', 'F4'], 'D1', pad=1.)
'''


def cli(*a, cwd): return subprocess.run([str(BOX/'node_modules/.bin/remotion'), *map(str, a)], cwd=cwd, env=ENV, capture_output=True, text=True)
def new(r):
    f = r/'film'; f.mkdir(parents=True, exist_ok=True)
    for n, t in (('index.jsx', INDEX), ('Root.jsx', ROOT), ('reel.jsx', REEL), ('Film.jsx', FILM)): (f/n).exists() or (f/n).write_text(t)
    (r/'scene.py').exists() or (r/'scene.py').write_text(SCENE); print('made', f)


def near(a, b):                                      # a second name for the same file where that is possible, a copy where it is not
    try: os.link(a, b)
    except OSError: shutil.copyfile(a, b)
def bundle(r, d):
    """The film as a small website in a throwaway folder; stills and film are taken from it. The photos of the reel are its public folder."""
    f = r/'film'; (f/'index.jsx').exists() or sys.exit(f'NO  {f} has no index.jsx: remotion.py new {r}'); link = f/'node_modules'
    if not link.exists(): link.symlink_to(BOX/'node_modules')
    pub = d/'public'; pub.mkdir(); own = C.ROOT/'own'                             # staticFile('photos/x.jpg') is the reel's, staticFile('own/fonts/x.ttf') the channel's
    if (r/'assets').is_dir(): shutil.copytree(r/'assets', pub, dirs_exist_ok=True, copy_function=near)
    for x in ('fonts', 'pictures'): (own/x).is_dir() and shutil.copytree(own/x, pub/'own'/x, copy_function=near)
    try: p = cli('bundle', 'index.jsx', '--out-dir', d/'site', '--public-dir', pub, cwd=f)
    finally: link.is_symlink() and link.unlink()
    if p.returncode: sys.exit('NO  the film does not build:\n'+(p.stdout+p.stderr)[-1800:])
    (d/'props.json').write_text(json.dumps(dict(timing=json.loads((r/'audio/timing.json').read_text())))); return d/'site'
def shared(d): return ['--props', d/'props.json', *(['--browser-executable', CHROME] if pathlib.Path(CHROME).exists() else []), '--log', 'error']


def main(a):
    if a[:1] == ['new'] and len(a) > 1: return new(pathlib.Path(a[1]).resolve())
    if len(a) < 3: sys.exit(__doc__)
    ready(); r = pathlib.Path(a[0]).resolve(); opt = lambda k, d=None: a[a.index(k)+1] if k in a else d; (r/'work').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        d = pathlib.Path(t); site = bundle(r, d); fail = lambda p: p.returncode and sys.exit('NO  '+(p.stdout+p.stderr)[-1500:])
        if '--probe' in a:
            T = [float(x) for x in opt('--probe').split(',')]
            for i, s in enumerate(T): fail(cli('still', site, 'Film', d/f'{i:03d}.png', '--frame', round(s*30), '--scale', opt('--scale', '.3'), *shared(d), cwd=d))
            out = r/opt('--sheet', 'work/probe.jpg'); c = min(8, len(T)); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(d/'%03d.png'), '-vf', f'tile={c}x{-(-len(T)//c)}:padding=6', '-frames:v', '1', str(out)], check=True); print(out)
        if '--covers' in a:
            for k, x in zip((1, 2, 3), ('', '_b', '_c')): fail(cli('still', site, f'Cover{k}', opt('--covers').replace('.jpg', x+'.jpg'), '--image-format', 'jpeg', '--jpeg-quality', '93', *shared(d), cwd=d))
        if '--out' in a: o = pathlib.Path(opt('--out')).resolve(); fail(cli('render', site, 'Film', o, '--codec', 'h264', '--crf', opt('--crf', '17'), '--pixel-format', 'yuv420p', '--color-space', 'bt709', '--muted', '--concurrency', opt('--workers', '3'), *shared(d), cwd=d)); print(o)


if __name__ == '__main__': main(sys.argv[1:])
