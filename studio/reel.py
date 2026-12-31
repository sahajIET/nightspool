"""Vertical reel engine: real photos, a moving camera, type and captions timed to spoken words (Skia)."""
import difflib, functools, json, math, pathlib, random, re
import numpy as np, skia
W, H, FPS = 1080, 1920, 30
HERE = pathlib.Path(__file__).parent
ICE, RED, INK = (244, 247, 248), (255, 92, 54), (9, 13, 16)
X0, X1 = 112, 846                       # text stays between these on every platform's safe area

clamp = lambda v, a=0., b=1.: max(a, min(b, v))
lerp = lambda a, b, p: a+(b-a)*p
def seg(t, a, d): return clamp((t-a)/d) if d > 0 else float(t >= a)
def out3(p): return 1-(1-p)**3
def out5(p): return 1-(1-p)**5
def in3(p): return p**3
def io(p): return p*p*(3-2*p)
def col(rgb, a=1.): return skia.Color(*[int(v) for v in rgb], int(clamp(a)*255))
norm = lambda w: re.sub(r'[^a-z0-9.]', '', w.lower()).strip('.')

class Timing:
    def __init__(s, reel):
        d = json.loads((pathlib.Path(reel)/'audio/timing.json').read_text()); s.total = d['total']; s.voice = d['voice']; s.lines = {l['id']: l for l in d['lines']}
    def S(s, i): return s.lines[i]['start']
    def E(s, i): return s.lines[i]['end']
    def w(s, i, word, nth=0, end=False):
        m = [x for x in s.lines[i]['words'] if norm(x['w']) == norm(word)]
        m = m or [x for x in s.lines[i]['words'] if norm(x['w']).startswith(norm(word))]      # 'ninety' also finds 'ninety-two'
        return m[nth]['e' if end else 's']

@functools.lru_cache(None)
def font(name, size):                                # the fonts of the channel (own/fonts) come before those of the studio
    from config import ROOT
    f = next((p for d in (ROOT/'own/fonts', HERE/'fonts') for p in (d/f'{name}.ttf', d/f'{name}.otf') if p.exists()), HERE/'fonts'/f'{name}.ttf'); f = skia.Font(skia.Typeface.MakeFromFile(str(f)), size); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); return f
HEAD, CAPF, LAB = 'SofiaSansExtraCondensed-900', 'SofiaSansCondensed-800', 'SofiaSans-600'
def fit(text, name, size, width):
    w = font(name, size).measureText(text); return size if w <= width else size*width/w

def text(c, s, x, y, size, name=HEAD, rgb=ICE, a=1., track=0., shadow=.45):
    if a <= .003: return
    f = font(name, round(size, 1)); p = skia.Paint(AntiAlias=True, Color=col(rgb, a))
    sh = skia.Paint(AntiAlias=True, Color=col((0, 0, 0), a*shadow), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(4, size*.09)))
    if not track:
        if shadow: c.drawString(s, x, y+size*.02, f, sh)
        c.drawString(s, x, y, f, p); return
    for ch in s:
        if shadow: c.drawString(ch, x, y+1, f, sh)
        c.drawString(ch, x, y, f, p); x += f.measureText(ch)+track

def headline(c, t, rows, y, t0, t1, size=230, stagger=.07, width=X1-X0, lead=.84):
    """rows: [(text, rgb, start or None)]. Each row rises out of a mask, then leaves fast."""
    out = 1-seg(t, t1-.12, .12)
    if t < t0 or out <= 0: return
    for i, (s, rgb, st) in enumerate(rows):
        z = fit(s, HEAD, size, width); y += z*lead; p = out5(seg(t, st if st is not None else t0+i*stagger, .34))
        if p <= 0: continue
        c.save(); c.clipRect(skia.Rect.MakeLTRB(0, y-z*.86, W, y+z*.16)); text(c, s, X0-z*.02, y+(1-p)*z*.95, z, rgb=rgb, a=out, shadow=.5); c.restore()

def plate(c, x, y, w, h, a):                         # soft dark cloud behind small type, so it reads on snow
    c.drawRoundRect(skia.Rect.MakeXYWH(x-26, y, w+52, h), 30, 30, skia.Paint(AntiAlias=True, Color=col(INK, a), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 26)))

def label(c, t, s, x, y, t0, t1, size=34, rgb=ICE, rule=None):
    a = out3(seg(t, t0, .25))*(1-seg(t, t1-.12, .12))
    if a <= 0: return
    plate(c, x, y-size*.95, font(LAB, round(size, 1)).measureText(s)+22*bool(rule), size*1.3, .42*a)
    if rule: c.drawRect(skia.Rect.MakeXYWH(x, y-size*.78, 6, size*.92*a), skia.Paint(Color=col(rule, a))); x += 22
    text(c, s, x, y, size, LAB, rgb, a, shadow=.6)

class Photos:
    def __init__(s, root): s.root = pathlib.Path(root); s.c = {}
    def get(s, k):
        if k not in s.c:
            p = next(s.root.glob(k+'.*')); s.c[k] = skia.Image.open(str(p)).makeRasterImage()
        return s.c[k]

class Clips:                                        # film clips stored as numbered jpgs, 30 per second: get(name, seconds)
    def __init__(s, root, keep=48): s.root = pathlib.Path(root); s.n = {}; s.c = {}; s.keep = keep
    def get(s, k, t, loop=True):
        if k not in s.n: s.n[k] = len(list((s.root/k).glob('*.jpg')))
        n = s.n[k]; i = int(t*FPS+1e-3); i = (i % n if loop else min(max(i, 0), n-1))+1
        if (k, i) not in s.c:
            if len(s.c) >= s.keep: s.c.pop(next(iter(s.c)))
            s.c[k, i] = skia.Image.open(str(s.root/k/f'{i:04d}.jpg')).makeRasterImage()
        return s.c[k, i]

def grade(sat=1., con=1., bri=0., tint=(1, 1, 1)):
    r, g, b = .213, .715, .072; k = 1-sat; o = .5*(1-con)+bri; m = []
    for i, tn in enumerate(tint):
        row = [r*k, g*k, b*k]; row[i] += sat; m += [v*con*tn for v in row]+[0, o*tn]
    return skia.ColorFilters.Matrix(m+[0, 0, 0, 1, 0])

def photo(c, img, cx, cy, z=1., rot=0., crop=None, a=1., blur=(0, 0), **g):
    iw, ih = img.width(), img.height(); L, T, R, B = [q*d for q, d in zip(crop or (0, 0, 1, 1), (iw, ih, iw, ih))]; cw, ch = R-L, B-T
    k = max(W/cw, H/ch)*max(z, 1.0+abs(rot)*.03); hx, hy = W/k/2+abs(rot)*3, H/k/2+abs(rot)*3
    x = L+cw*cx; y = T+ch*cy; x = clamp(x, L+hx, R-hx) if cw > 2*hx else (L+R)/2; y = clamp(y, T+hy, B-hy) if ch > 2*hy else (T+B)/2
    p = skia.Paint(AntiAlias=True, Alphaf=clamp(a), ColorFilter=grade(**g))
    if max(blur) > .4: p.setImageFilter(skia.ImageFilters.Blur(blur[0], blur[1], skia.TileMode.kClamp))
    c.save(); c.translate(W/2, H/2); c.rotate(rot); c.scale(k, k); c.translate(-x, -y)
    s = skia.SamplingOptions(skia.CubicResampler.Mitchell()) if k > 1.02 else skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kNone)
    r = skia.Rect.MakeLTRB(L, T, R, B)
    if max(blur) > .4: p.setImageFilter(skia.ImageFilters.Blur(blur[0]/k, blur[1]/k, skia.TileMode.kClamp))
    c.drawImageRect(img, r, r, s, p); c.restore()
    return lambda fx, fy: skia.Point(W/2+(L+cw*fx-x)*k, H/2+(T+ch*fy-y)*k), k      # where a point of the photo is on screen

def lin(c, y0, y1, a0, a1, rgb=INK):
    c.drawRect(skia.Rect.MakeLTRB(0, min(y0, y1), W, max(y0, y1)), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, y0), skia.Point(0, y1)], [col(rgb, a0), col(rgb, a1)])))
def scrims(c, top=.55, bot=.60):
    if top: lin(c, 0, 940, top, 0)
    ys = [i/10 for i in range(11)]; y0, y1 = 780, 1330      # eased, so no visible edge
    c.drawRect(skia.Rect.MakeLTRB(0, y0, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, y0), skia.Point(0, y1)], [col(INK, bot*io(v)) for v in ys], ys)))
def vignette(c, a=.42):
    c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(W/2, H*.46), 1250, [col((0, 0, 0), 0), col((0, 0, 0), 0), col((0, 0, 0), a)], [0, .5, 1])))
@functools.lru_cache(None)
def _grain(i):
    n = np.random.default_rng(i).normal(128, 26, (H//2, W//2)).clip(0, 255).astype('u1'); return skia.Image.fromarray(np.ascontiguousarray(np.dstack([n, n, n, np.full_like(n, 255)])))
def grain(c, f, a=.075):
    c.drawImageRect(_grain(f % 6), skia.Rect.MakeWH(W, H), skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alphaf=a, BlendMode=skia.BlendMode.kOverlay))
_r = random.Random(4); _fl = [(_r.random(), _r.random(), _r.random()) for _ in range(70)]
def snow(c, t, a=.5):
    for x, y, d in _fl:
        s = .35+d; px = ((x+t*.035*s+math.sin(t*.8+x*9)*.012) % 1.08-.04)*W; py = ((y+t*.085*s) % 1.06-.03)*H
        c.drawCircle(px, py, 1.2+3.6*d*d, skia.Paint(AntiAlias=True, Color=col((255, 255, 255), a*(.25+.5*d)), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, .8+2.2*d*d)))

class Captions:
    def __init__(s, T, hide=(), hot=(), size=74, maxw=4, maxc=24):
        s.size, s.hot, s.ch = size, {norm(h) for h in hot}, []
        for l in T.lines.values():
            if l['id'] in hide: continue
            cap = l['caption'].split(); sp = l['words']; tm = [None]*len(cap)
            for op, a0, a1, b0, b1 in difflib.SequenceMatcher(None, [norm(w) for w in cap], [norm(w['w']) for w in sp], autojunk=False).get_opcodes():
                if op == 'equal':
                    for k in range(a1-a0): tm[a0+k] = (sp[b0+k]['s'], sp[b0+k]['e'])
                elif a1 > a0:
                    p, q = (sp[b0]['s'], sp[b1-1]['e']) if b1 > b0 else (sp[max(0, b0-1)]['e'],)*2; n = a1-a0
                    for k in range(n): tm[a0+k] = (lerp(p, q, k/n), lerp(p, q, (k+1)/n))
            g = []
            for w, z in zip(cap, tm):
                if g and (len(g) >= maxw or len(' '.join(x[0] for x in g)+w) > maxc or g[-1][0][-1] in ',.?!'): s.ch.append(g); g = []
                g.append((w, *z))
            s.ch.append(g)
        loose = {'a', 'the', 'of', 'for', 'in', 'and', 'to', 'by', 'on', 'if', 'at', 'is', 'that'}
        for i in range(len(s.ch)-1):                       # never end a caption on a small word
            while len(s.ch[i]) > 1 and norm(s.ch[i][-1][0]) in loose and s.ch[i][-1][0][-1] not in ',.?!': s.ch[i+1].insert(0, s.ch[i].pop())
        for i, g in enumerate(s.ch):                       # hold until the next chunk, at most .5 s
            e = g[-1][2]; n = s.ch[i+1][0][1] if i+1 < len(s.ch) else 1e9; s.ch[i] = (g[0][1]-.04, min(e+.5, n-.04), g)
    def draw(s, c, t, y=1168):
        for a, b, g in s.ch:
            if not a <= t < b: continue
            f = font(CAPF, s.size); sp = f.measureText(' '); rows, x = [[]], 0
            for w in g:
                ww = f.measureText(w[0])
                if x+ww > X1-X0-30 and rows[-1]: rows.append([]); x = 0
                rows[-1].append((x, *w)); x += ww+sp
            y0 = y-(len(rows)-1)*s.size*1.04; pop = out3(seg(t, a, .12))
            for i, r in enumerate(rows):
                plate(c, X0, y0+(i-.86)*s.size*1.04, r[-1][0]+f.measureText(r[-1][1]), s.size*1.12, .50*pop)
                for wx, w, ws, we in r:
                    on = seg(t, ws-.03, .09); rgb = RED if norm(w) in s.hot else ICE
                    text(c, w, X0+wx, y0+i*s.size*1.04+(1-pop)*10, s.size, CAPF, rgb, pop*lerp(.58, 1, on), shadow=.8)
