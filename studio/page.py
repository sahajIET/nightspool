#!/usr/bin/env python3
"""page.py : films drawn by a web page: three.js, GSAP, anime.js, SVG, canvas, CSS, Lottie, p5, Pixi, D3 or plain JavaScript. One picture after the other, so it is always exact, however long a picture takes.
  page.py new REEL_FOLDER            makes REEL/film/index.html with a first page, and a scene.py for shots and sound
  page.py REEL --probe 1,2.5,4 [--sheet work/x.jpg]     page.py REEL --out FILE.mp4     page.py REEL --covers OUT.jpg
The page (1080 x 1920) gets window.VOICE before anything else runs: {total, lines, line(id), word(id, 'moon')}, all from audio/timing.json. A cut or a word never hangs on a fixed second.
It draws the moment t in one of two ways: a function window.renderAt = async t => {...}; or nothing at all, then CSS and Web animations, GSAP's global timeline and <video> are set to t.
Covers: the same page is asked with window.COVER = 1, 2 or 3 and renderAt(0).  Libraries: import * as THREE from '/lib/three/build/three.module.js' (everything of the tool box lies under /lib/).  The photos of the reel lie under /assets/, what the channel brought along (fonts, logos) under /own/, the fonts of the studio under /fonts/."""
import json, pathlib, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from webbox import BOX, CHROME, ENV, ready
import config as C
PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
  /* The look comes from brain/style.md of this channel, not from this first draft: replace everything you see here. */
  html, body { margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: #e9e4da; color: #1c1a17; font: 112px/1.05 Georgia, serif }
  #line { padding: 300px 234px 0 112px }
</style></head><body><div id="line"></div><script>
  const box = document.querySelector('#line');
  window.renderAt = async t => {
    if (window.COVER) { box.textContent = ['First idea', 'Second idea', 'Third idea'][window.COVER - 1]; return; }
    const l = [...VOICE.lines].reverse().find(l => l.start <= t) || VOICE.lines[0];
    box.replaceChildren(...l.words.flatMap(w => { const s = document.createElement('span'); s.textContent = w.w; s.style.opacity = t < w.s - .05 ? .15 : 1; return [s, ' ']; }));
  };
</script></body></html>
"""
JS = r"""
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { spawn } from 'node:child_process'; import { pathToFileURL } from 'node:url';
const o = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), { default: puppeteer } = await import(pathToFileURL(path.join(o.box, 'node_modules/puppeteer-core/lib/esm/puppeteer/puppeteer-core.js')).href);
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.mp4': 'video/mp4', '.woff2': 'font/woff2', '.ttf': 'font/ttf', '.glb': 'model/gltf-binary', '.wasm': 'application/wasm' };
const ROOTS = { lib: path.join(o.box, 'node_modules'), assets: path.join(o.reel, 'assets'), fonts: o.fonts, own: o.own };
const srv = http.createServer((q, s) => { const u = decodeURIComponent(q.url.split('?')[0]).slice(1), [a, ...rest] = u.split('/'), root = ROOTS[a] || path.join(o.reel, 'film'), f = path.resolve(root, ROOTS[a] ? rest.join('/') : u || 'index.html'); if (!f.startsWith(path.resolve(root))) { s.writeHead(403); return s.end(); } fs.readFile(f, (e, b) => { s.writeHead(e ? 404 : 200, { 'content-type': TYPE[path.extname(f)] || 'application/octet-stream' }); s.end(b); }); });
await new Promise(r => srv.listen(0, '127.0.0.1', r)); const url = `http://127.0.0.1:${srv.address().port}/index.html`;
const open = () => puppeteer.launch({ executablePath: o.chrome, headless: 'new', args: ['--no-sandbox', '--hide-scrollbars', '--use-angle=metal', '--enable-gpu', '--force-color-profile=srgb', '--use-mock-keychain', '--password-store=basic', '--disable-background-networking', '--disable-component-update', '--no-first-run', '--autoplay-policy=no-user-gesture-required'] });
const page = async (b, cover) => {
  const p = await b.newPage(), bad = []; p.on('pageerror', e => bad.push(e.message)); p.on('requestfailed', r => bad.push('missing: ' + r.url())); await p.setViewport({ width: 1080, height: 1920, deviceScaleFactor: o.scale || 1 });
  await p.evaluateOnNewDocument((T, C) => { const plain = w => w.toLowerCase().replace(/[^\p{L}\p{N}]/gu, ''); T.line = id => T.lines.find(l => l.id === id); T.word = (id, w, n = 0) => { const W = T.line(id).words, m = W.filter(x => plain(x.w) === plain(w)), k = m.length ? m : W.filter(x => plain(x.w).startsWith(plain(w))); if (!k[n]) throw new Error(`line ${id} has no word "${w}"`); return k[n].s; }; window.VOICE = T; window.COVER = C; }, o.timing, cover);
  await p.goto(url, { waitUntil: 'networkidle0', timeout: 90000 }); await p.evaluate(() => document.fonts.ready.then(() => 0)); p.bad = bad; return p;
};
const at = (p, t) => p.evaluate(async t => {
  if (window.renderAt) await window.renderAt(t);
  else { document.getAnimations().forEach(a => { a.pause(); a.currentTime = t * 1000; }); window.gsap?.globalTimeline?.pause(t); await Promise.all([...document.querySelectorAll('video')].map(v => new Promise(r => { v.pause(); if (Math.abs(v.currentTime - t) < .001) return r(); v.addEventListener('seeked', r, { once: true }); v.currentTime = t; }))); }
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
}, t);
const stop = (b, p) => { if (p.bad.length) { console.error('NO  the page has mistakes:\n' + [...new Set(p.bad)].slice(0, 8).join('\n')); process.exit(1); } };
if (o.stills) { const b = await open(); let p = await page(b, 0), last = 0; for (const s of o.stills) { if ((s.cover || 0) !== last) { await p.close(); p = await page(b, s.cover || 0); last = s.cover || 0; } await at(p, s.t); stop(b, p); await p.screenshot({ path: s.file, type: s.file.endsWith('.jpg') ? 'jpeg' : 'png', ...(s.file.endsWith('.jpg') && { quality: 93 }) }); } await b.close(); }
if (o.out) {
  const N = Math.round(o.timing.total * 30), k = o.workers, cut = [...Array(k + 1)].map((_, i) => Math.round(N * i / k)), parts = [...Array(k)].map((_, i) => path.join(o.tmp, `p${i}.mp4`));
  await Promise.all(parts.map(async (f, i) => { const b = await open(), p = await page(b, 0), ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-vf', 'format=gbrp,scale=1080:1920:out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-r', '30', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', f], { stdio: ['pipe', 'inherit', 'inherit'] }), done = new Promise((r, j) => ff.on('close', c => (c ? j(new Error('ffmpeg stopped')) : r()))); for (let n = cut[i]; n < cut[i + 1]; n++) { await at(p, n / 30); stop(b, p); const x = await p.screenshot({ type: 'jpeg', quality: 97, optimizeForSpeed: true }); if (!ff.stdin.write(x)) await new Promise(r => ff.stdin.once('drain', r)); } ff.stdin.end(); await done; await b.close(); }));
  fs.writeFileSync(path.join(o.tmp, 'l.txt'), parts.map(f => `file '${f}'\n`).join('')); await new Promise((r, j) => spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', path.join(o.tmp, 'l.txt'), '-c', 'copy', '-movflags', '+faststart', o.out], { stdio: 'inherit' }).on('close', c => (c ? j(new Error('ffmpeg stopped')) : r())));
}
srv.close(); process.exit(0);
"""


def new(r):
    from remotion import SCENE
    f = r/'film'; f.mkdir(parents=True, exist_ok=True); (f/'index.html').exists() or (f/'index.html').write_text(PAGE); (r/'scene.py').exists() or (r/'scene.py').write_text(SCENE.replace('(Remotion)', '(a web page)').replace('film/Film.jsx', 'film/index.html')); print('made', f)


def main(a):
    if a[:1] == ['new'] and len(a) > 1: return new(pathlib.Path(a[1]).resolve())
    if len(a) < 3: sys.exit(__doc__)
    ready(); r = pathlib.Path(a[0]).resolve(); opt = lambda k, d=None: a[a.index(k)+1] if k in a else d; (r/'work').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        d = pathlib.Path(t); o = dict(box=str(BOX), chrome=CHROME, reel=str(r), fonts=str(pathlib.Path(__file__).parent/'fonts'), own=str(C.ROOT/'own'), timing=json.loads((r/'audio/timing.json').read_text()), tmp=t, workers=int(opt('--workers', '3'))); (d/'page.mjs').write_text(JS)
        def go(**k):
            (d/'o.json').write_text(json.dumps(dict(o, **k))); p = subprocess.run(['node', str(d/'page.mjs'), str(d/'o.json')], env=ENV, capture_output=True, text=True); p.returncode and sys.exit((p.stderr or p.stdout)[-1800:] or 'NO  the page could not be drawn')
        if '--probe' in a:
            T = [float(x) for x in opt('--probe').split(',')]; go(scale=float(opt('--scale', '.3')), stills=[dict(t=x, file=str(d/f'{i:03d}.png')) for i, x in enumerate(T)]); out = r/opt('--sheet', 'work/probe.jpg'); c = min(8, len(T))
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(d/'%03d.png'), '-vf', f'tile={c}x{-(-len(T)//c)}:padding=6', '-frames:v', '1', str(out)], check=True); print(out)
        if '--covers' in a: go(stills=[dict(t=0, cover=k, file=str(pathlib.Path(opt('--covers')).resolve()).replace('.jpg', x+'.jpg')) for k, x in zip((1, 2, 3), ('', '_b', '_c'))])
        if '--out' in a: f = str(pathlib.Path(opt('--out')).resolve()); go(out=f); print(f)


if __name__ == '__main__': main(sys.argv[1:])
