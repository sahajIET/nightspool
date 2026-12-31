"""world.py : a world with a camera in it, for scene.py. Real photos become spaces, films play on surfaces, light travels and touches things. Built from what made reels 1, 2 and 3 good.
Units are metres: x right, y DOWN, z away from us. The camera looks along z.

  cam = Cam(x, y, z, yaw, pitch, roll, f)      f 1500 is a normal lens, 900 wide, 2600 tele.   mix(A, B, p) moves from one to the other, path([(t, Cam)...], t) through many
  Space(folder, holes=[(l, t, r, b)...])       a photo from depth.py; holes are windows one can look through (0..1 of the photo).   .draw(c, cam, lights, ambient, k)   k = how much larger than the frame it stands at home (Cam() at 0,0,0)
  Light(x, y, z, rgb, power, reach)            touches every Space and Flat near it.   ring=r, width=w makes it a wave of light with radius r: a shout running through a crowd
  Flat(image or function, x, y, z, w, h, yaw, pitch)   a picture, a film frame or a drawing standing in the world
  wire(c, cam, points, ...)  sag(a, b, d)      a cable;   pulse(c, cam, points, p)  light running along it
  glow(c, cam, x, y, z, r, rgb, a)             a lamp;   dust(c, cam, t, box, lights)  particles in the air
  neon(c, cam, text, font, x, y, z, h, rgb, on)     a word made of light, standing in the world
  backdrop(c, cam, image)  a sky that turns with the camera;   mirror(c, y, t)  wet ground below the line y;   horizon(cam)
  wave(c, cam, x, y, z, r, rgb)                a ring lying on the ground or on water (flat=True) or facing us
"""
import functools, math, pathlib, random
import numpy as np, skia
from reel import W, H, clamp, lerp, seg, out3, io, col, font, grade
LS = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear); PLUS = skia.BlendMode.kPlus; NEAR = .06
blur = lambda v: skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(.3, v))

class Cam:
    def __init__(s, x=0., y=0., z=0., yaw=0., pitch=0., roll=0., f=1500.):
        s.v = (x, y, z, yaw, pitch, roll, f); s.p = np.array([x, y, z], 'f8'); s.f = f; a, b, g = [math.radians(q) for q in (yaw, pitch, roll)]
        Y = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]]); X = np.array([[1, 0, 0], [0, math.cos(b), math.sin(b)], [0, -math.sin(b), math.cos(b)]]); Z = np.array([[math.cos(g), math.sin(g), 0], [-math.sin(g), math.cos(g), 0], [0, 0, 1]]); s.R = Z@X@Y
    def see(s, P): return (np.asarray(P, 'f8')-s.p)@s.R.T                    # world -> camera
    def at(s, P): q = s.see(np.atleast_2d(P)); z = np.maximum(q[:, 2], NEAR); return W/2+s.f*q[:, 0]/z, H/2+s.f*q[:, 1]/z, q[:, 2]
    def one(s, x, y, z): a, b, d = s.at([[x, y, z]]); return float(a[0]), float(b[0]), float(d[0])
def mix(A, B, p): return Cam(*[lerp(a, b, p) for a, b in zip(A.v, B.v)])
def path(keys, t, ease=io):                          # [(time, Cam)]: a smooth ride through all of them
    if t <= keys[0][0]: return keys[0][1]
    for (a, A), (b, B) in zip(keys, keys[1:]):
        if t <= b: return mix(A, B, ease(clamp((t-a)/max(1e-6, b-a))))
    return keys[-1][1]
def spline(keys, t):                                 # the same without stopping at the keys: a flight
    T = [k[0] for k in keys]; V = np.array([k[1].v for k in keys]); t = clamp(t, T[0], T[-1]); i = min(len(T)-2, max(0, int(np.searchsorted(T, t, 'right'))-1)); h = T[i+1]-T[i]; u = (t-T[i])/h
    m = lambda j: (V[min(j+1, len(T)-1)]-V[max(j-1, 0)])/max(1e-6, T[min(j+1, len(T)-1)]-T[max(j-1, 0)]); a, b = m(i)*h, m(i+1)*h
    return Cam(*((2*u**3-3*u**2+1)*V[i]+(u**3-2*u**2+u)*a+(-2*u**3+3*u**2)*V[i+1]+(u**3-u**2)*b))
def shake(cam, t, a=.004, s=1.): v = list(cam.v); v[3] += 57*a*s*math.sin(t*1.7)*.35; v[4] += 57*a*s*math.sin(t*2.3+1)*.3; v[5] += 57*a*s*math.sin(t*1.1+2)*.2; return Cam(*v)      # a hand holds the camera

class Light:
    def __init__(s, x, y, z, rgb=(255, 180, 90), power=1., reach=1.5, ring=None, width=.35, flat=False): s.p = np.array([x, y, z], 'f8'); s.rgb = np.array(rgb, 'f8')/255; s.power, s.reach, s.ring, s.width, s.flat = power, reach, ring, width, flat
    def on(s, P, N=None):
        d = P-s.p; r = np.sqrt((d*d).sum(1))+1e-6; g = np.exp(-((r-s.ring)/s.width)**2)/(1+(s.ring/s.reach)**2) if s.ring is not None else 1/(1+(r/s.reach)**2)
        if N is not None and not s.flat: g = g*(.30+.70*np.clip(-(d*N).sum(1)/r, 0, 1))
        return g[:, None]*s.rgb*s.power
def colours(L): v = (np.clip(L, 0, 1)*255).astype('u4'); return (0xFF000000 | v[:, 0] << 16 | v[:, 1] << 8 | v[:, 2]).tolist()

def graded(im, **g):
    f = skia.Surface(im.width(), im.height()); c = f.getCanvas(); c.clear(0); c.drawImage(im, 0, 0, skia.SamplingOptions(), skia.Paint(ColorFilter=grade(**g))); return f.makeImageSnapshot()
def opened(im, holes, fade, bars):                   # cuts windows out (their crossbars stay) and lets the edges end softly: fade = left, right, bottom, 0..1
    w, h = im.width(), im.height(); f = skia.Surface(w, h); c = f.getCanvas(); c.clear(0); c.drawImage(im, 0, 0); out = skia.Paint(AntiAlias=True, BlendMode=skia.BlendMode.kDstOut)
    for l, t, r, b in holes:
        c.drawRect(skia.Rect.MakeLTRB(l*w, t*h, r*w, b*h), out)
        if bars: q = skia.Paint(AntiAlias=True, Color=0xFF0A0C12); m = (r-l)*w*.045; y = (t+b)/2*h; c.drawRect(skia.Rect.MakeLTRB(l*w, y-m, r*w, y+m), q); x = (l+r)/2*w; (r-l)*w > 90 and c.drawRect(skia.Rect.MakeLTRB(x-m*.6, t*h, x+m*.6, b*h), q)
    for x0, x1, y0, y1, a in ((0, fade[0]*w, 0, 0, fade[0]), (w, w-fade[1]*w, 0, 0, fade[1]), (0, 0, h, h-fade[2]*h, fade[2])):
        if a: c.drawPaint(skia.Paint(BlendMode=skia.BlendMode.kDstIn, Shader=skia.GradientShader.MakeLinear([skia.Point(x0, y0), skia.Point(x1, y1)], [0x00FFFFFF, 0xFFFFFFFF])))
    return f.makeImageSnapshot()
class Space:
    """A photo with depth. At home (Cam() with this f) it looks exactly like the photo, k times as large as needed to fill the frame, looked at around (cx, cy)."""
    def __init__(s, folder, deep=3.2, near=1.6, holes=(), fade=(0, 0, 0), bars=True, **g):
        f = pathlib.Path(folder); q = np.load(f/'space.npz'); s.w, s.h = [int(v) for v in q['size']]; s.D = q['shape']; s.deep, s.near = deep, near; n = len(s.D); s.im = [graded(skia.Image.open(str(f/('0.jpg' if i == 0 else f'{i}.png'))), **{**dict(sat=0, con=1.16, bri=.10), **g}) for i in range(n)]
        if holes or any(fade): s.im[-1] = opened(s.im[-1], holes, fade, bars)
        gy, gx = s.D.shape[1:]; s.u, s.v = [a.reshape(-1) for a in np.meshgrid(np.linspace(0, s.w, gx), np.linspace(0, s.h, gy))]; ix = np.arange(gx*gy).reshape(gy, gx); a, b, c, d = [m.reshape(-1) for m in (ix[:-1, :-1], ix[:-1, 1:], ix[1:, :-1], ix[1:, 1:])]
        s.tex = [skia.Point(float(x), float(y)) for x, y in zip(s.u, s.v)]; s.Z = [near/(1/deep+(1-1/deep)*D.reshape(-1)) for D in s.D]; s.N = []; s.T = []
        for D, Z in zip(s.D, s.Z):
            z = Z[a]+Z[d]; o = np.argsort(-z); s.T.append(np.stack([a, b, c, b, d, c], 1)[o].reshape(-1, 3).astype(int)); G = Z.reshape(gy, gx); s.N.append(G)
        s.shape = (gy, gx); s.sh = {}
    def place(s, f=1500., k=1.05, cx=.5, cy=.5):     # where every point of the photo stands
        key = (f, k, cx, cy)
        if key not in s.sh:
            z = max(W/s.w, H/s.h)*k; P = []; M = []
            for Z, G in zip(s.Z, s.N):
                p = np.stack([(s.u-cx*s.w)*z*Z/f, (s.v-cy*s.h)*z*Z/f, Z], 1); q = p.reshape(*s.shape, 3); n = np.cross(np.gradient(q, axis=1), np.gradient(q, axis=0)).reshape(-1, 3); n /= np.linalg.norm(n, axis=1)[:, None]+1e-9; n *= np.where(n[:, 2:] > 0, -1, 1); P.append(p); M.append(n)
            s.sh = {key: (P, M)}
        return s.sh[key]
    def spot(s, fx, fy, layer=-1, f=1500., k=1.05, cx=.5, cy=.5): P = s.place(f, k, cx, cy)[0][layer]; i = int(np.argmin((s.u-fx*s.w)**2+(s.v-fy*s.h)**2)); return P[i]      # the place in the world of a point of the photo
    def where(s, fx, fy, pos=(0, 0, 0), scale=1., mirror=False, layer=-1, **k): q = s.spot(fx, fy, layer, **k); return np.array([-q[0] if mirror else q[0], q[1], q[2]])*scale+np.array(pos)
    def draw(s, c, cam, lights=(), ambient=(.24, .30, .42), k=1.05, cx=.5, cy=.5, f=1500., a=1., layers=None, soft_back=0., over=.55, pos=None, scale=1., mirror=False):
        P, N = s.place(f, k, cx, cy)
        if pos is not None or scale != 1 or mirror: m = np.array([-scale if mirror else scale, scale, scale]); P = [p*m+np.array(pos if pos is not None else (0, 0, 0)) for p in P]; N = [n*np.array([-1 if mirror else 1, 1, 1]) for n in N]
        for i, (p, n) in enumerate(zip(P, N)):
            if layers is not None and i not in layers: continue
            x, y, z = cam.at(p)
            if z.max() <= NEAR or x[z > NEAR].min() > W+60 or x[z > NEAR].max() < -60: continue
            am = ambient[i] if isinstance(ambient, list) else ambient; L = np.array(am)[None]+sum((l.on(p, n) for l in lights), np.zeros((len(p), 3))); pt = list(map(skia.Point, x.tolist(), y.tolist())); sd = s.im[i].makeShader(skia.TileMode.kClamp, skia.TileMode.kClamp, LS)
            ok = z > NEAR*3; tri = s.T[i] if ok.all() else s.T[i][ok[s.T[i]].all(1)]; tri = tri.reshape(-1).tolist()         # nothing that lies behind the camera
            if not tri: continue
            pa = skia.Paint(Shader=sd, Alphaf=a)
            if soft_back and i == 0: pa.setImageFilter(skia.ImageFilters.Blur(soft_back, soft_back))
            c.drawVertices(skia.Vertices(skia.Vertices.kTriangles_VertexMode, pt, s.tex, colours(L), tri), pa, skia.BlendMode.kModulate)
            hot = L-1                                # where the light is stronger than white it burns
            if over and hot.max() > .02: c.drawVertices(skia.Vertices(skia.Vertices.kTriangles_VertexMode, pt, s.tex, colours(hot*over), tri), skia.Paint(Shader=sd, Alphaf=a, BlendMode=PLUS), skia.BlendMode.kModulate)

class Flat:
    """Something flat standing in the world. what = image, or function(canvas) that draws in a box of w x h * res pixels."""
    def __init__(s, what, x, y, z, w, h, yaw=0., pitch=0., res=400.):
        s.what, s.w, s.h, s.res = what, w, h, res; s.c = np.array([x, y, z], 'f8'); a, b = math.radians(yaw), math.radians(pitch); s.U = np.array([math.cos(a), 0, math.sin(a)]); s.V = np.array([math.sin(b)*math.sin(a), math.cos(b), -math.sin(b)*math.cos(a)])
    def world(s, u, v): return s.c+(u-.5)*s.w*s.U+(v-.5)*s.h*s.V             # a place on it, 0..1
    def enter(s, c, cam):                            # sets the canvas so that 1 unit = 1/res metre on this surface; False if it cannot be seen
        o, U, V = cam.see(s.c), cam.R@s.U/s.res, cam.R@s.V/s.res; w, h = s.w*s.res/2, s.h*s.res/2; zs = [o[2]+x*U[2]+y*V[2] for x in (-w, w) for y in (-h, h)]
        if max(zs) <= NEAR: return False
        M = [cam.f*U[0]+W/2*U[2], cam.f*V[0]+W/2*V[2], cam.f*o[0]+W/2*o[2], cam.f*U[1]+H/2*U[2], cam.f*V[1]+H/2*V[2], cam.f*o[1]+H/2*o[2], U[2], V[2], o[2]]; c.concat(skia.Matrix.MakeAll(*[float(m/abs(o[2]) if abs(o[2]) > 1e-6 else m) for m in M]))
        if min(zs) <= NEAR:                          # part of it is behind us: keep the part in front
            A = [(-w, -h), (w, -h), (w, h), (-w, h)]; d = lambda q: o[2]+q[0]*U[2]+q[1]*V[2]-NEAR*2; out = []
            for p, q in zip(A, A[1:]+A[:1]):
                if d(p) > 0: out.append(p)
                if d(p)*d(q) < 0: m = d(p)/(d(p)-d(q)); out.append((p[0]+(q[0]-p[0])*m, p[1]+(q[1]-p[1])*m))
            if len(out) < 3: return False
            t = skia.Path(); t.addPoly([skia.Point(*map(float, p)) for p in out], True); c.clipPath(t)
        return True
    def draw(s, c, cam, a=1., fade=0., **g):
        c.save()
        if s.enter(c, cam):
            r = skia.Rect.MakeXYWH(-s.w*s.res/2, -s.h*s.res/2, s.w*s.res, s.h*s.res)
            if callable(s.what): c.clipRect(r, True); c.translate(r.left(), r.top()); s.what(c)      # it can never paint outside its own surface
            else: c.drawImageRect(s.what, r, LS, skia.Paint(Alphaf=clamp(a), AntiAlias=True, **({'ColorFilter': grade(**g)} if g else {})))
        c.restore()

# ---------------------------------------------------------------- light, cables, air
def glow(c, cam, x, y, z, r, rgb=(255, 180, 90), a=1., px=None):
    X, Y, d = cam.one(x, y, z) if px is None else (*px, 1.)
    if d <= NEAR: return
    q = r*cam.f/d if px is None else r
    if q < .5: return
    c.drawCircle(X, Y, q, skia.Paint(BlendMode=PLUS, Shader=skia.GradientShader.MakeRadial(skia.Point(X, Y), q, [col(rgb, a), col(rgb, a*.32), col(rgb, a*.08), col(rgb, 0)], [0, .22, .55, 1])))
def sag(a, b, d=.25, n=28): u = np.linspace(0, 1, n)[:, None]; P = np.asarray(a, 'f8')*(1-u)+np.asarray(b, 'f8')*u; P[:, 1] += d*4*(u*(1-u))[:, 0]; return P
HALO = ((15, .018), (11, .024), (8, .032), (5.5, .045), (3.6, .07), (2.2, .12))        # a soft shine out of thin layers
def _butt(c, k, q, rgb, a): c.drawLine(*k, skia.Paint(AntiAlias=True, StrokeWidth=q, Color=col(rgb, a), BlendMode=PLUS))
def wire(c, cam, P, w=.018, rgb=(8, 9, 14), a=1., light=0., lrgb=(255, 180, 90)):       # w in metres; light 0..1 lets it shine
    x, y, z = cam.at(P)
    for i in range(len(P)-1):
        if z[i] <= NEAR*2 or z[i+1] <= NEAR*2: continue
        q = max(1.1, w*cam.f/((z[i]+z[i+1])/2)); k = (float(x[i]), float(y[i]), float(x[i+1]), float(y[i+1]))
        if light: [_butt(c, k, q*m, lrgb, o*light*a) for m, o in HALO]
        c.drawLine(*k, skia.Paint(AntiAlias=True, StrokeWidth=q, Color=col([lerp(u, v, light) for u, v in zip(rgb, lrgb)], a), StrokeCap=skia.Paint.kRound_Cap))
def along(P, p): L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s = clamp(p)*L[-1]; return np.array([np.interp(s, L, P[:, i]) for i in range(3)])
def pulse(c, cam, P, p, rgb=(255, 196, 110), size=.10, tail=.12, a=1.):                 # light running along a cable: a bright drop, behind it a tail that fades
    if not -.02 < p < 1.02+tail: return
    n = 26; Q = np.array([along(P, p-tail*(1-i/n)) for i in range(n+1)]); x, y, z = cam.at(Q)
    for i in range(n):
        if min(z[i], z[i+1]) <= NEAR*2: continue
        k = (float(x[i]), float(y[i]), float(x[i+1]), float(y[i+1])); v = ((i+1)/n)**2; q = max(1.2, size*.10*cam.f/float(z[i])); [_butt(c, k, q*m, g, a*v*o) for m, o, g in (*((m, o*1.5, rgb) for m, o in HALO), (1.2, .95, (255, 244, 220)))]
    if 0 < p < 1: h = Q[-1]; glow(c, cam, *h, size*2.2, rgb, .75*a); glow(c, cam, *h, size*.45, (255, 246, 226), a)
_r = random.Random(7); _D = np.array([[_r.random() for _ in range(5)] for _ in range(420)])
def dust(c, cam, t, box=(-1.6, 1.6, -2.4, 2.4, .5, 5.), lights=(), n=160, a=.5, rgb=(200, 210, 235), drift=(.05, -.02), size=.005):
    x0, x1, y0, y1, z0, z1 = box; D = _D[:n]; P = np.stack([x0+(x1-x0)*((D[:, 0]+t*drift[0]*(.4+D[:, 3])) % 1), y0+(y1-y0)*((D[:, 1]+t*drift[1]*(.4+D[:, 4])+.012*np.sin(t*.9+D[:, 3]*20)) % 1), z0+(z1-z0)*D[:, 2]], 1); X, Y, Z = cam.at(P)
    L = np.array(rgb)[None]/255*a*.35+sum((l.on(P) for l in lights), np.zeros((n, 3)))*a
    for i in range(n):
        if Z[i] < NEAR*3 or not -40 < X[i] < W+40 or not -40 < Y[i] < H+40: continue
        q = size*(.4+D[i, 3])*cam.f/Z[i]; far = clamp((q-5)/14); k = np.clip(L[i], 0, 1)*255; m = max(k.max(), 1); c.drawCircle(float(X[i]), float(Y[i]), min(q, 26), skia.Paint(AntiAlias=True, BlendMode=PLUS, Color=col(k/m*255, m/255*(1-.7*far)), **({'MaskFilter': blur(q*.45)} if q > 3 else {})))
def wave(c, cam, x, y, z, r, rgb=(255, 180, 90), a=1., w=.05, flat=True, n=96, squash=1.):
    n = max(n, 128); t = np.linspace(0, 2*math.pi, n); P = np.stack([x+r*np.cos(t), np.full(n, y), z+r*squash*np.sin(t)], 1) if flat else np.stack([x+r*np.cos(t), y+r*np.sin(t), np.full(n, z)], 1); X, Y, Z = cam.at(P)
    for i in range(n-1):
        if min(Z[i], Z[i+1]) <= NEAR*2: continue
        q = max(1.2, w*cam.f/Z[i]); k = (float(X[i]), float(Y[i]), float(X[i+1]), float(Y[i+1])); [_butt(c, k, q*m, rgb, a*o) for m, o in (*HALO, (1, .8))]
@functools.lru_cache(400)
def _word(text, name, h): f = font(name, 200); p = skia.Path(); x = 0
def neon(c, cam, text, name, x, y, z, h, rgb=(255, 176, 84), on=1., yaw=0., pitch=0., align=.5, dead=(70, 66, 72), letters=None, track=.04, core=(255, 246, 226)):
    """A word of light, h metres tall, its foot at y. on = brightness; letters = list of brightness per letter (for a broken sign). Returns its width in metres."""
    R = 260.; f = font(name, 260); ws = [f.measureText(ch)+track*R for ch in text]; w = sum(ws)-track*R; k = h/(R*.72); fl = Flat(None, x+(.5-align)*w*k, y-h/2, z, w*k*1.6, h*2.6, yaw, pitch, 1/k); c.save()
    if fl.enter(c, cam):
        d = max(.2, cam.see(fl.c)[2]); px = cam.f/d*k; X = -w/2; Y = R*.36
        for i, (ch, cw) in enumerate(zip(text, ws)):
            b = on*(letters[i] if letters else 1)
            if b < .98: c.drawString(ch, X, Y, f, skia.Paint(AntiAlias=True, Color=col(dead, .9*(1-b)*min(1, .3+on+.7)), Style=skia.Paint.kStroke_Style, StrokeWidth=R*.028))
            if b > .02:
                for s, o in ((.34, .30), (.13, .42), (.045, .50)): c.drawString(ch, X, Y, f, skia.Paint(AntiAlias=True, Color=col(rgb, o*b), MaskFilter=blur(R*s), BlendMode=PLUS))
                c.drawString(ch, X, Y, f, skia.Paint(AntiAlias=True, Color=col(rgb, b))); c.drawString(ch, X, Y, f, skia.Paint(AntiAlias=True, Color=col(core, .92*b), MaskFilter=skia.MaskFilter.MakeBlur(skia.kInner_BlurStyle, R*.03)))
            X += cw
    c.restore(); return w*k
def horizon(cam): return H/2+cam.f*math.tan(math.radians(cam.v[4]))                      # where the horizon is on the screen
def backdrop(c, cam, im, foot=.96, size=1.25, a=1., **g):      # a sky far away: it turns with the camera, never comes closer. foot = where in the picture the horizon is
    h = max(H*size, 1)*cam.f/1400; w_ = h*im.width()/im.height(); y = horizon(cam)-h*foot; x = W/2-math.radians(cam.v[3])*cam.f-cam.p[0]*3; i0 = math.floor((0-x)/w_+.5)
    for i in range(i0-1, i0+3):                      # every second one is mirrored, so no seam shows
        l = x+(i-.5)*w_
        if l > W or l+w_ < 0: continue
        c.save(); (i % 2) and (c.translate(2*l+w_, 0), c.scale(-1, 1)); c.drawImageRect(im, skia.Rect.MakeXYWH(l, y, w_+1, h), LS, skia.Paint(Alphaf=a, **({'ColorFilter': grade(**g)} if g else {}))); c.restore()
def mirror(c, y, t, a=.45, depth=620, rgb=(4, 6, 12), k_=1.):       # wet ground: what stands above the line y shows upside down below it, softly broken
    s = c.getSurface()
    if s is None or y >= H-20: return
    y = int(max(80, y)); im = s.makeImageSnapshot(skia.IRect.MakeLTRB(0, max(0, y-depth), W, y)); k = 6; n = int(min(H-y, depth))//k; c.drawRect(skia.Rect.MakeLTRB(0, y, W, H), skia.Paint(Color=col(rgb, k_))); F = skia.ImageFilters.Blur(5, 13)
    c.saveLayer(skia.Rect.MakeLTRB(0, y, W, H), skia.Paint(ImageFilter=F, Alphaf=a)); ih = im.height()
    for i in range(n):
        v = i*k; dx = (2+v*.045)*math.sin(v*.11-t*2.6)+(1+v*.02)*math.sin(v*.31+t*3.7); c.drawImageRect(im, skia.Rect.MakeXYWH(0, max(0, ih-v-k), W, k), skia.Rect.MakeXYWH(dx, y+v, W, k+1), LS)
    c.restore(); c.drawRect(skia.Rect.MakeLTRB(0, y, W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, y), skia.Point(0, y+depth)], [col(rgb, .10*k_), col(rgb, k_)])))
def fog(c, y0, y1, rgb, a): c.drawRect(skia.Rect.MakeLTRB(0, y0, W, y1), skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0, y0), skia.Point(0, y1)], [col(rgb, 0), col(rgb, a)])))
