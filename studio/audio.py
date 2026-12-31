#!/usr/bin/env python3
"""audio.py REEL : original score + recorded ambience + effects under the narration. Writes audio/mix.wav at -14 LUFS.
Reads audio/cues.json (from render.py --cues): effects, and score sections [{t, chord, pad, pulse, keys}]."""
import json, pathlib, re, subprocess, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly
SR = 48000; R = np.random.default_rng(3)
reel = pathlib.Path(sys.argv[1]); ad = reel/'audio'; raw = reel/'assets/audio'; J = json.loads((ad/'cues.json').read_text()); N = int(J['total']*SR)
bp = lambda x, lo=None, hi=None, o=2: sosfilt(butter(o, [lo, hi] if lo and hi else (lo or hi), 'band' if lo and hi else ('high' if lo else 'low'), fs=SR, output='sos'), x, axis=0)
def load(p, pk=None, dur=None):
    y = np.frombuffer(subprocess.run(['ffmpeg','-v','error',*(['-t', str(dur)] if dur else []),'-i',str(p),'-f','f32le','-ac','2','-ar',str(SR),'-'], capture_output=True, check=True).stdout, 'f4').reshape(-1, 2).astype('f8')
    return y/(np.abs(y).max()+1e-9)*pk if pk else y
def rms(y, db): return y*10**(db/20)/(np.sqrt((y**2).mean())+1e-9)
def add(b, y, t, g=1.):
    i = int(t*SR); k = max(0, -i); i = max(0, i); n = min(len(y)-k, len(b)-i)
    if n > 0: b[i:i+n] += y[k:k+n]*g
def env(n, a, r): e = np.ones(n); a, r = min(int(a*SR), n), min(int(r*SR), n); e[:a] = np.sin(np.linspace(0, np.pi/2, a))**2; e[n-r:] *= np.cos(np.linspace(0, np.pi/2, r))**2; return e
def curve(pts, sm=.25):                          # automation [(t, gain)], smoothed
    x = np.arange(N)/SR; g = np.interp(x, *zip(*pts)); w = int(sm*SR); return np.convolve(np.pad(g, w, 'edge'), np.ones(w)/w, 'same')[w:-w][:, None]
tt = lambda d: np.arange(int(d*SR))/SR
NOTE = dict(C=0, Db=1, D=2, Eb=3, E=4, F=5, Gb=6, G=7, Ab=8, A=9, Bb=10, B=11); hz = lambda n: 440*2**((NOTE[n[:-1]]+12*(int(n[-1])+1)-69)/12)
ir_t = tt(3.2); IR = np.stack([bp(R.normal(size=len(ir_t)), 180, 5200)*np.exp(-ir_t*1.9)*np.minimum(1, ir_t/.018) for _ in 'LR'], 1); IR /= np.sqrt((IR**2).sum(0))
verb = lambda x, w: x*(1-.4*w)+np.stack([fftconvolve(x[:, c], IR[:, c])[:len(x)] for c in (0, 1)], 1)*w*.9
def pad(freqs, d):                                # built at 12 kHz (nothing above 1.9 kHz survives the filter), then resampled
    r = SR//4; t = np.arange(int(d*r))/r; y = np.zeros((len(t), 2))
    for f in freqs:
        for k in range(5):
            det = f*2**(R.uniform(-9, 9)/1200); ph = R.uniform(0, 6.28); base = 2*np.pi*det*np.cumsum(1+.0016*np.sin(2*np.pi*R.uniform(.1, .35)*t+ph))/r+ph; w = sum(np.sin(base*h)/h**1.7 for h in range(1, 9) if f*h < 5500); p = R.uniform(.15, .85); y += w[:, None]*[np.sqrt(1-p), np.sqrt(p)]/len(freqs)
    return bp(resample_poly(y, 4, 1, axis=0), 70, 1900)
def key(f, d=3.2):                                # soft felt-piano-like tone
    t = tt(d); y = sum(a*np.sin(2*np.pi*f*h*(1+.0003*h*h)*t)*np.exp(-t*(1.3+.9*h)) for h, a in ((1, 1), (2, .42), (3, .2), (4, .1), (5, .05))); th = bp(R.normal(size=len(t)), 200, 900)*np.exp(-t*70)*.12; return np.repeat(((y+th)*np.minimum(1, t/.006))[:, None], 2, 1)
music = np.zeros((N, 2)); keys = np.zeros((N, 2)); low = np.zeros((N, 2)); seqs = np.zeros((N, 2)); sec = J['score']
for i, s in enumerate(sec):
    a = s['t']; b = sec[i+1]['t'] if i+1 < len(sec) else J['total']; d = b-a+.9
    if s.get('pad'): y = pad([hz(n) for n in s['chord']], d); add(music, rms(y, -27)*env(len(y), s.get('attack', .7), 1.1)[:, None], a-.1, s['pad'])
    if s.get('bass'):
        t = tt(d); f = hz(s['bass']); y = np.tanh(1.6*np.sin(2*np.pi*f*t)+.35*np.sin(4*np.pi*f*t)); add(low, np.repeat(y[:, None], 2, 1)*env(len(t), .35, .9)[:, None]*.13, a, s.get('sub', 1))
    if s.get('pulse'):
        st = 60/J.get('bpm', 104)/2; f = hz(s['bass'])*4; k = 0; x = a
        while x < b-.05:
            t = tt(.32); y = bp(np.sign(np.sin(2*np.pi*f*t))*.5+np.sin(2*np.pi*f*t), None, 700+500*(k % 4 == 0))*np.exp(-t*17)*np.minimum(1, t/.004); p = .5+.28*(-1)**k; add(low, y[:, None]*[np.sqrt(1-p), np.sqrt(p)], x, .10*s['pulse']*(1 if k % 4 == 0 else .55)); x += st; k += 1
    if s.get('seq'):                              # 1970s analogue sequencer: eighth notes, filter opening from cut[0] to cut[1]
        st = 60/J.get('bpm', 104)/2; k = 0; x = np.ceil((a-.02)/st)*st; q0, q1 = s.get('cut', (900, 1800))
        while x < b-.04:
            f = hz(s['seq'][k % len(s['seq'])]); t = tt(.42); fc = float(np.exp(np.interp((x-a)/max(.1, b-a), [0, 1], np.log([q0, q1])))); y = bp(sum((np.sin(2*np.pi*f*h*t*(1+.0012*d))/h) for h in range(1, 14) for d in (-1, 1) if f*h < 9000), None, fc*(1+.35*(k % 4 == 0)))*np.exp(-t*7.5)*np.minimum(1, t/.004); p = .5+.30*np.sin(k*.9); add(seqs, y[:, None]*[np.sqrt(1-p), np.sqrt(p)], x, .052*s.get('seqg', 1)*(1 if k % 4 == 0 else .74)); x += st; k += 1
    beat = 60/J.get('bpm', 104); end_ = a+s.get('until', b-a)
    for j, n in enumerate(s.get('walk', [])):     # upright bass walking, one note a beat
        x = a+j*beat
        if x > end_-.08: break
        t = tt(min(.62, beat*1.1)); f = hz(n); y = sum(a_*np.sin(2*np.pi*f*h*t)*np.exp(-t*(3.2+1.7*h)) for h, a_ in ((1, 1), (2, .62), (3, .34), (4, .16), (5, .08)))*np.minimum(1, t/.006)*env(len(t), .004, .08)+bp(R.normal(size=len(t)), 300, 1600)*np.exp(-t*110)*.22; add(low, np.repeat(y[:, None], 2, 1), x+R.uniform(0, .008), .30*s.get('wg', 1))
    if s.get('snap'):
        for j in (1, 3):
            if a+j*beat < end_-.05: t = tt(.16); y = bp(R.normal(size=len(t)), 1500, 4200)*np.exp(-t*62)*np.minimum(1, t/.0012)+.5*np.sin(2*np.pi*1900*t)*np.exp(-t*90); add(seqs, verb(np.repeat(y[:, None], 2, 1), .35), a+j*beat, .20*s['snap'])
    if s.get('clack'):                            # typewriter keys as a shaker
        x = a; j = 0
        while x < end_-.05:
            g_ = (.9, .25, .55, .4, .7, .2, .6, .5)[j % 8]; t = tt(.05); y = bp(R.normal(size=len(t)), 2600, 9000)*np.exp(-t*170)+.25*bp(R.normal(size=len(t)), 600, 1800)*np.exp(-t*120); p = .5+.28*(-1)**j; add(seqs, y[:, None]*[np.sqrt(1-p), np.sqrt(p)], x+(beat*.07 if j % 2 else 0), .075*g_*s['clack']); x += beat/2; j += 1
    if s.get('stab'):                             # soft vibraphone chords on the off-beats
        for j in (1.5, 3.5):
            if a+j*beat < end_-.1:
                for i_, n in enumerate(s['chord']): t = tt(.9); f = hz(n); y = (np.sin(2*np.pi*f*t)+.28*np.sin(2*np.pi*f*4*t)*np.exp(-t*9))*np.exp(-t*4.4)*(1+.18*np.sin(2*np.pi*5.5*t))*np.minimum(1, t/.004); add(keys, np.repeat(y[:, None], 2, 1), a+j*beat+i_*.006, .062*s['stab'])
    if s.get('box'):                              # music box: the tune on the beat, the chord picked softly between
        st = 60/J.get('bpm', 100); tine = lambda f, d_=1.9: (lambda t: (np.sin(2*np.pi*f*t)*np.exp(-t*3.1)+.34*np.sin(2*np.pi*f*2.005*t)*np.exp(-t*5)+.16*np.sin(2*np.pi*f*6.27*t)*np.exp(-t*16)+.05*bp(R.normal(size=len(t)), 2500, 9000)*np.exp(-t*200))*np.minimum(1, t/.0015))(tt(d_)); up = [hz(n)*2 for n in s['chord']]
        for j, n in enumerate(s['box']):
            if n and a+j*st < b+.02 and a+j*st < J['total']: y = tine(hz(n)); add(keys, np.repeat(y[:, None], 2, 1), a+j*st+R.uniform(0, .008), .105*s.get('boxg', 1))
            if a+(j+.5)*st < J['total']: y = tine(up[(j+1) % len(up)]); p = .5+.25*(-1)**j; add(keys, y[:, None]*[np.sqrt(1-p), np.sqrt(p)], a+(j+.5)*st, .050*s.get('boxg', 1))
    if s.get('mar'):                              # wooden marimba, eighth notes from the start of the section
        st = 60/J.get('bpm', 104)/2; k = 0; x = a
        while x < b-.04:
            f = hz(s['mar'][k % len(s['mar'])]); t = tt(.55); y = (np.sin(2*np.pi*f*t)*np.exp(-t*9)+.55*np.sin(2*np.pi*f*3.93*t)*np.exp(-t*20)+.20*np.sin(2*np.pi*f*9.2*t)*np.exp(-t*48)+.20*bp(R.normal(size=len(t)), 300, 1500)*np.exp(-t*120))*np.minimum(1, t/.0015); p = .5+.32*np.sin(k*1.7); add(seqs, y[:, None]*[np.sqrt(1-p), np.sqrt(p)], x+R.uniform(0, .006), .16*s.get('marg', 1)*(1 if k % 4 == 0 else .72 if k % 2 else .82)); x += st; k += 1
    if s.get('steel'):                            # a steel-pan like bell, eighth notes; None is a rest
        st = 60/J.get('bpm', 104)/2; k = 0; x = a
        while x < b-.04:
            n = s['steel'][k % len(s['steel'])]
            if n: f = hz(n); t = tt(1.3); y = (np.sin(2*np.pi*f*t+.5*np.sin(2*np.pi*f*2*t)*np.exp(-t*7))*np.exp(-t*3.6)+.42*np.sin(2*np.pi*f*2.003*t)*np.exp(-t*5.2)+.16*np.sin(2*np.pi*f*3.01*t)*np.exp(-t*9)+.05*bp(R.normal(size=len(t)), 1200, 5000)*np.exp(-t*150))*np.minimum(1, t/.003); p = .5+.30*np.sin(k*1.9); add(seqs, y[:, None]*[np.sqrt(1-p), np.sqrt(p)], x+R.uniform(0, .007), .075*s.get('steelg', 1)*(1 if k % 4 == 0 else .68))
            x += st; k += 1
    if s.get('drums'):                            # log drums and a seed shaker
        st = 60/J.get('bpm', 104)/2; k = 0; x = a
        while x < b-.04:
            g = (1, 0, .35, .55, .9, .25, .5, .4)[k % 8]; lo_ = (62, 0, 98, 98, 74, 98, 62, 110)[k % 8]
            if g: t = tt(.38); y = np.sin(2*np.pi*np.cumsum(lo_*(1+.55*np.exp(-t*48)))/SR)*np.exp(-t*12)+.25*bp(R.normal(size=len(t)), 180, 1100)*np.exp(-t*70); p = .5+(.2 if lo_ > 90 else 0)*(-1)**k; add(low, y[:, None]*[np.sqrt(1-p), np.sqrt(p)], x, .17*g*s['drums'])
            for h, g2 in ((0, .5), (.5, 1)): t = tt(.07); add(low, bp(R.normal(size=(len(t), 2)), 4200, 9500)*(np.exp(-t*60)*np.minimum(1, t/.006))[:, None], x+h*st, .016*g2*s['drums'])
            x += st; k += 1
    if s.get('pizz'):                             # plucked strings, eighth notes; None is a rest
        st = 60/J.get('bpm', 104)/2; k = 0; x = a
        while x < end_-.04:
            n = s['pizz'][k % len(s['pizz'])]
            if n: f = hz(n); t = tt(.5); y = sum(np.sin(2*np.pi*f*h*t*(1+.0004*h*h))*np.exp(-t*(7+2.6*h))/h**1.1 for h in range(1, 9) if f*h < 7000)*np.minimum(1, t/.002)+.22*bp(R.normal(size=len(t)), 500, 2600)*np.exp(-t*130); p = .5+.26*np.sin(k*2.3); add(seqs, y[:, None]*[np.sqrt(1-p), np.sqrt(p)], x+R.uniform(0, .008), .125*s.get('pizzg', 1)*(1 if k % 4 == 0 else .72))
            x += st; k += 1
    for n, at, dur in s.get('horn', []):          # low brass, a small Roman fanfare
        t = tt(dur+.12); f = hz(n); br = np.minimum(1, t/.07)*(.75+.25*np.exp(-t*5)); ph = 2*np.pi*np.cumsum(f*(1-.02*np.exp(-t*30)))/SR; y = bp(sum(np.sin(ph*h)/h**.9*np.minimum(1, br*1.6/h**.35) for h in range(1, 12) if f*h < 5000), 70, 2100)*br*env(len(t), .025, .12); add(keys, np.repeat(y[:, None], 2, 1), a+at, .062*s.get('horng', 1))
    if s.get('drone'):                            # tanpura: four strings plucked in turn, bright harmonics blooming slowly
        x = a+.05; k = 0
        while x < b-.1: f = hz(s['drone'][k % 4]); t = tt(3.4); y = sum(np.sin(2*np.pi*f*h*t+h*h*.3)*np.exp(-t*(.75+.05*h))*(1/h**.62)*(1-np.exp(-t*(5+h*.7))*.75) for h in range(1, 22) if f*h < 6500); p = (.35, .6, .45, .55)[k % 4]; add(keys, (y*np.minimum(1, t/.008))[:, None]*[np.sqrt(1-p), np.sqrt(p)], x, .020*s.get('droneg', 1)); x += .62; k += 1
    prev = None
    for n, at, dur in s.get('lead', []):          # slow bowed line that slides between notes, original melody
        t = tt(dur+.35); f1 = hz(n); f0 = prev or f1; f = f1+(f0-f1)*np.exp(-t*16); vib = 1+.007*np.sin(2*np.pi*5.4*t)*np.clip((t-.18)/.3, 0, 1); ph = 2*np.pi*np.cumsum(f*vib)/SR; y = bp(sum(np.sin(ph*h)/h**1.35 for h in range(1, 12)), 180, 3600)*env(len(t), .07, .3); add(keys, np.repeat(y[:, None], 2, 1), a+at, .050*s.get('leadg', 1)); prev = f1
    for n, at in s.get('keys', []): add(keys, key(hz(n)), a+at, .16)
music = verb(music, .55)+verb(keys, .8)+low+verb(seqs, .35)
# ---- recorded ambience
amb = np.zeros((N, 2))
for b in J['beds']:
    y = bp(load(raw/f"{b['file']}.mp3" if (raw/f"{b['file']}.mp3").exists() else pathlib.Path(__file__).parent/f"sfx/{b['file']}.mp3", dur=J['total']+b.get('skip', 5)+2), b.get('lo', 110), b.get('hi', 7000)); y = y[int(b.get('skip', 5)*SR):]; y = np.tile(y, (1+N//len(y), 1))[:N]; amb += rms(y, b['db'])*curve(b['auto'])
# ---- effects
fx = {k: load(p, .8) for k, p in {**{n: ad/f'sfx/{n}.wav' if (ad/f'sfx/{n}.wav').exists() else pathlib.Path(__file__).parent/f'sfx/{n}.flac' for n in ('boom','drum','whoosh','airy','swell','riser','shutter','crack2','gong','slash')}, **{k: raw/f for k, f in (('crack5', 'crack5.mp3'), ('heart', 'heartbeat.mp3')) if (raw/f).exists()}}.items()}
if 'heart' in fx: h = fx['heart']; on = int(np.argmax(np.abs(h).max(1) > .12)); fx['heart'] = bp(h[max(0, on-300):on+int(.82*SR)]*env(min(len(h)-max(0, on-300), 300+int(.82*SR)), .003, .2)[:, None], None, 900)
S = np.zeros((N, 2)); quiet = []
for c in J['cues']:
    k, t, g = c['type'], c['t'], c['gain']; d = c.get('dur', 1.)
    if k == 'boom': add(S, fx['boom'], t, .62*g); add(S, fx['drum'], t, .34*g)
    elif k == 'hit': add(S, fx['drum'], t, .42*g)
    elif k == 'whoosh': add(S, fx['airy'], t, .30*g); add(S, fx['whoosh'], t-.45, .22*g)
    elif k == 'shutter': add(S, fx['shutter'], t, .42*g)
    elif k == 'slash': add(S, fx['slash'], t-.05, .30*g); add(S, fx['drum'], t, .55*g); add(S, fx['boom'], t, .35*g)
    elif k == 'crack': add(S, verb(np.pad(fx['crack5'], ((0, SR), (0, 0))), .5), t-.05, .34*g); add(S, fx['crack2'], t+.25, .16*g)
    elif k == 'heart': add(S, fx['heart'], t-.02, .95*g)
    elif k in ('riser', 'swell'):
        y = fx['riser' if k == 'riser' else 'swell']; m = int(np.argmax(np.convolve(np.abs(y).max(1), np.ones(2400)/2400, 'same'))); y = y[max(0, m-int(d*SR)):m+int(.05*SR)].copy(); y *= (np.linspace(0, 1, len(y))**1.5)[:, None]; add(S, y, t+d-len(y)/SR+.05, .42*g)
    elif k == 'counter':
        for i in range(int(d/.045)): q = tt(.03); add(S, np.repeat((np.sin(2*np.pi*(2100+500*i/(d/.045))*q)*np.exp(-q*190))[:, None], 2, 1), t+.1+i*.045, .05*g)
    elif k == 'sonar': q = tt(2.6); add(S, verb(np.repeat((np.sin(2*np.pi*880*q)*np.exp(-q*3.2)*np.minimum(1, q/.004))[:, None], 2, 1), .9), t, .12*g)
    elif k == 'sparkle':
        for i, n in enumerate(('A5', 'D6', 'F6', 'A6')): add(S, verb(key(hz(n), 2), .9), t+i*.07, .07*g)
    elif k == 'rumble': q = tt(d); y = bp(R.normal(size=(len(q), 2)), 28, 95, 3); add(S, rms(y, -24)*env(len(q), .5, .7)[:, None], t, g)
    elif k == 'water': y = bp(load(raw/'drip.mp3', .8), 250, 6000)[2*SR:2*SR+int(d*SR)]; add(S, y*env(len(y), .3, .3)[:, None], t, .7*g)
    elif k == 'relay': q = tt(.12); y = bp(R.normal(size=len(q)), 900, 6500)*(np.exp(-q*320)+.6*np.exp(-np.abs(q-.021)*420)*(q > .02))+.8*np.sin(2*np.pi*165*q)*np.exp(-q*70); add(S, verb(np.pad(np.repeat(y[:, None], 2, 1), ((0, SR//3), (0, 0))), .25), t, .17*g)
    elif k == 'tele':
        x = 0.
        while x < d: q = tt(.03); y = bp(R.normal(size=len(q)), 1500, 5200)*np.exp(-q*260)+.35*np.sin(2*np.pi*R.uniform(700, 900)*q)*np.exp(-q*190); p = R.uniform(.35, .65); add(S, y[:, None]*[np.sqrt(1-p), np.sqrt(p)], t+x, .075*g); x += R.uniform(.038, .055)
    elif k == 'scan':
        for i in range(int(d/.055)): q = tt(.045); add(S, np.repeat((np.sin(2*np.pi*(1180+90*(i % 5))*q)*env(len(q), .004, .02))[:, None], 2, 1), t+i*.055, .022*g)
    elif k == 'powerdown':
        q = tt(1.5); f = 40+620*np.exp(-q*4.2); y = np.tanh(1.8*np.sin(2*np.pi*np.cumsum(f)/SR))*np.exp(-q*2.6); add(S, verb(np.repeat(bp(y, 35, 2400)[:, None], 2, 1), .3), t, .34*g); add(S, fx['drum'], t, .5*g); y = bp(R.normal(size=len(q)), 800, 5000)*np.exp(-q*60); add(S, np.repeat(y[:, None], 2, 1), t, .12*g)
    elif k == 'gong': add(S, fx['gong'], t, .35*g)
    elif k == 'sample': y = load(raw/c['file'], .8)[:int(d*SR)].copy(); y *= env(len(y), .002, c.get('fade', .4))[:, None]; add(S, y, t, .42*g)      # a real recording, as it is
    elif k == 'surge':                              # a wall of water: low heave, then falling spray
        q = tt(d+1.2); n = R.normal(size=(len(q), 2)); y = 1.3*bp(n, 45, 420)*(np.minimum(1, q/.09)*np.exp(-q*1.5))[:, None]+.55*bp(n, 700, 6500)*(np.minimum(1, q/.35)*np.exp(-q*1.15))[:, None]; add(S, verb(y, .35), t, .34*g)
    elif k == 'slosh':                              # water swinging from one wall to the other, heard left and right
        q = tt(d); ph = 2*np.pi*q/c.get('period', 1.6); n = R.normal(size=len(q)); y = (bp(n, 90, 620)*1.1+bp(n, 900, 3800)*.30)*(.22+.78*np.abs(np.cos(ph))**1.6)*env(len(q), .25, .35); a = .5+.44*np.cos(ph); add(S, verb(np.stack([y*np.sqrt(1-a), y*np.sqrt(a)], 1), .3), t, .22*g)
    elif k == 'stone':                              # a heavy stone base landing flat: low thump, short crunch, loose grit
        q = tt(.7); f = 44+62*np.exp(-q*26); y = 1.1*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-q*9)+bp(R.normal(size=len(q)), 110, 700)*np.exp(-q*34)*1.5+bp(R.normal(size=len(q)), 1400, 5200)*np.exp(-q*22)*.30*(R.random(len(q)) > .55); add(S, verb(np.repeat(y[:, None], 2, 1), .18), t, .40*g)
    elif k == 'slab': q = tt(.35); f = (70+5*c.get('pitch', 0))*(1+.5*np.exp(-q*40)); y = np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-q*20)+bp(R.normal(size=len(q)), 300, 2200)*np.exp(-q*55)*.9; p = .5+.3*(-1)**int(c.get('pitch', 0)); add(S, y[:, None]*[np.sqrt(1-p), np.sqrt(p)], t, .40*g)
    elif k == 'page': q = tt(.30); y = bp(R.normal(size=(len(q), 2)), 900, 7500)*(np.sin(np.pi*np.clip(q/.26, 0, 1))**1.5*(.65+.35*np.sin(2*np.pi*31*q+2*np.sin(9*q))))[:, None]; add(S, y, t, .20*g)
    elif k == 'tick': q = tt(.08); y = (np.sin(2*np.pi*1650*q)+.5*np.sin(2*np.pi*2480*q))*np.exp(-q*95)+bp(R.normal(size=len(q)), 1500, 7000)*np.exp(-q*160)*.5; add(S, np.repeat(y[:, None], 2, 1), t, .12*g)
    elif k == 'pop': q = tt(.12); f = 330*2**(c.get('pitch', 0)/12)*(1+.9*np.clip(q/.035, 0, 1)); y = np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-q*42)*np.minimum(1, q/.002); p = R.uniform(.25, .75); add(S, verb(np.pad(y[:, None]*[np.sqrt(1-p), np.sqrt(p)], ((0, SR//4), (0, 0))), .15), t, .22*g)
    elif k == 'creak':                              # rope under load: stick and slip
        q = tt(.46); r = np.cumsum(38+34*np.sin(np.pi*q/.46)+6*np.sin(2*np.pi*7*q))/SR; y = np.diff(np.floor(r), prepend=0)*R.uniform(.6, 1.2, len(q)); y = sum(bp(y, f0, f0*1.35)*a for f0, a in ((420, 1.), (900, .8), (1700, .5)))*9*env(len(q), .05, .16); add(S, verb(np.repeat(y[:, None], 2, 1), .12), t, .30*g)
    elif k == 'zip': q = tt(d); y = bp(R.normal(size=(len(q), 2)), 700, 5200)*(np.interp(q, [0, d*.8, d], [.25, 1, 0])*(.6+.4*np.sign(np.sin(2*np.pi*np.cumsum(28+30*q/d)/SR))))[:, None]; add(S, y, t, .085*g)
    elif k == 'slap': q = tt(.22); y = bp(R.normal(size=len(q)), 700, 5200)*np.exp(-q*70)+.8*np.sin(2*np.pi*150*q)*np.exp(-q*40); add(S, verb(np.repeat(y[:, None], 2, 1), .15), t, .34*g); add(S, np.repeat(y[:, None], 2, 1), t+.07, .30*g)
    elif k == 'roll':                               # logs rolling: hollow wooden knocks over a low rumble
        q = tt(d); add(S, bp(R.normal(size=(len(q), 2)), 50, 210)*env(len(q), .08, .15)[:, None], t, .34*g); x = 0.
        while x < d-.05: z = tt(.16); f0 = R.choice([196, 247, 294, 330]); add(S, np.repeat(((np.sin(2*np.pi*f0*z)+.4*np.sin(2*np.pi*f0*2.7*z))*np.exp(-z*34))[:, None], 2, 1), t+x, .20*g); x += R.uniform(.08, .13)
    elif k == 'scrape': q = tt(d); y = bp(R.normal(size=(len(q), 2)), 240, 2400)*((.55+.45*np.sin(2*np.pi*2.3*q))*env(len(q), .1, .2))[:, None]; add(S, y, t, .20*g)
    elif k == 'party':                              # paper confetti bursting out
        q = tt(.9); y = bp(R.normal(size=(len(q), 2)), 500, 7000)*np.exp(-q*16)[:, None]*1.2; add(S, verb(y, .3), t, .24*g); [add(S, verb(np.pad(key(hz(n), .8), ((0, SR//2), (0, 0))), .5), t+.03+i*.055, .085*g) for i, n in enumerate(('C5', 'E5', 'G5', 'C6'))]
    elif k == 'ding': q = tt(1.6); y = sum(a*np.sin(2*np.pi*1318.5*h*q)*np.exp(-q*(3+2.2*h)) for h, a in ((1, 1), (2.76, .35), (5.4, .12))); add(S, verb(np.repeat(y[:, None], 2, 1), .35), t, .15*g)
    elif k == 'fridgehum': q = tt(d); y = sum(a*np.sin(2*np.pi*50*h*q+h) for h, a in ((1, .6), (2, 1), (3, .4), (4, .5), (6, .2)))*(1+.08*np.sin(2*np.pi*3.1*q))+bp(R.normal(size=len(q)), 200, 1200)*.25; add(S, np.repeat((y*env(len(q), .06, .08))[:, None], 2, 1), t, .060*g)
    elif k == 'clunk': q = tt(.5); y = 1.1*np.sin(2*np.pi*(92+50*np.exp(-q*40))*q)*np.exp(-q*17)+bp(R.normal(size=len(q)), 250, 1500)*np.exp(-q*50); add(S, np.repeat(y[:, None], 2, 1), t, .30*g); [add(S, np.repeat((np.sin(2*np.pi*R.uniform(2100, 3900)*(z := tt(.14)))*np.exp(-z*38))[:, None], 2, 1), t+.02+R.uniform(0, .11), .035*g) for _ in range(4)]      # bottles rattle inside
    elif k == 'shimmer': [add(S, verb(key(hz(n), 2), .9), t+i*.09, .055*g) for i, n in enumerate(('E5', 'A5', 'C6', 'E6'))]
    elif k == 'shake':                              # a snow globe being shaken: water and flakes rushing round, small bells
        q = tt(.75); y = bp(R.normal(size=(len(q), 2)), 500, 6500)*(np.sin(np.pi*np.clip(q/.7, 0, 1))**2*(.6+.4*np.sin(2*np.pi*8*q)))[:, None]; add(S, verb(y, .35), t, .17*g); [add(S, verb(np.repeat((np.sin(2*np.pi*R.uniform(2300, 5200)*(z := tt(.3)))*np.exp(-z*22))[:, None], 2, 1), .5), t+R.uniform(.05, .55), .018*g) for _ in range(14)]
    elif k == 'bells':                              # sleigh bells, four shakes
        for i in range(4):
            for _ in range(7): z = tt(.22); f0 = R.uniform(3000, 6800); add(S, np.repeat(((np.sin(2*np.pi*f0*z)+.6*np.sin(2*np.pi*f0*1.51*z))*np.exp(-z*24))[:, None], 2, 1)*[R.uniform(.4, 1), R.uniform(.4, 1)], t+i*J.get('bpm', 100)**-1*30+R.uniform(0, .02), .021*g*(1 if i % 2 == 0 else .6))
    elif k == 'glass': f0 = 1568*2**(c.get('pitch', 0)/12); z = tt(1.3); y = sum(a_*np.sin(2*np.pi*f0*h*z)*np.exp(-z*(4+3*h)) for h, a_ in ((1, 1), (2.32, .4), (4.25, .15))); add(S, verb(np.repeat(y[:, None], 2, 1), .5), t, .085*g)
    elif k == 'bell':                               # one church bell, far away
        z = tt(3.2); y = sum(a_*np.sin(2*np.pi*196*h*z+h)*np.exp(-z*r_) for h, a_, r_ in ((.5, .5, .7), (1, 1, 1.0), (1.19, .6, 1.3), (1.5, .4, 1.7), (2, .7, 2.0), (2.7, .3, 3), (4.1, .15, 5)))*np.minimum(1, z/.004); add(S, verb(np.repeat(y[:, None], 2, 1), .8), t, .12*g)
    elif k == 'coins':                              # a purse of coins landing
        add(S, fx['drum'], t, .22*g)
        for i in range(16): z = tt(.35); f0 = R.uniform(2400, 6400); p = R.uniform(.25, .75); add(S, ((np.sin(2*np.pi*f0*z)+.7*np.sin(2*np.pi*f0*1.34*z)+.4*np.sin(2*np.pi*f0*2.1*z))*np.exp(-z*R.uniform(14, 30)))[:, None]*[np.sqrt(1-p), np.sqrt(p)], t+abs(R.normal(0, .13))*(1+i/20), .040*g)
    elif k == 'boing': z = tt(.75); y = np.sin(2*np.pi*np.cumsum(96+34*np.sin(2*np.pi*6.2*z)*np.exp(-z*3.2))/SR)*np.exp(-z*4.2)*np.minimum(1, z/.01); y = np.tanh(2.2*y); add(S, verb(np.repeat(bp(y, 60, 1500)[:, None], 2, 1), .15), t, .26*g)
    elif k == 'tickroll':                           # the date running on, slowing down
        x = 0.; i = 0
        while x < d: z = tt(.05); add(S, np.repeat((np.sin(2*np.pi*(1500+40*i)*z)*np.exp(-z*120)+bp(R.normal(size=len(z)), 2000, 7000)*np.exp(-z*200)*.4)[:, None], 2, 1), t+x, .11*g); i += 1; x += d/19*(.6+.8*i/19)
    elif k == 'stamp':                              # big type hitting paper
        q = tt(.45); y = 1.2*np.sin(2*np.pi*np.cumsum(58+70*np.exp(-q*42))/SR)*np.exp(-q*13)+bp(R.normal(size=len(q)), 250, 2600)*np.exp(-q*75)*.9; add(S, verb(np.repeat(y[:, None], 2, 1), .14), t, .36*g)
    elif k == 'key':                                # one typewriter key: lever, hammer, frame
        q = tt(.16); y = bp(R.normal(size=len(q)), 1700, 7800)*np.exp(-q*190)+.6*bp(R.normal(size=len(q)), 380, 1300)*np.exp(-q*95)+.35*np.sin(2*np.pi*R.uniform(2300, 2700)*q)*np.exp(-q*70); y[int(.028*SR):] += .4*bp(R.normal(size=len(q)-int(.028*SR)), 900, 5200)*np.exp(-q[:len(q)-int(.028*SR)]*150); add(S, verb(np.repeat(y[:, None], 2, 1), .12), t, .34*g)
    elif k == 'bellding': q = tt(1.3); y = sum(a_*np.sin(2*np.pi*2093*h*q)*np.exp(-q*(4.2+2*h)) for h, a_ in ((1, 1), (2.41, .4), (4.1, .18))); add(S, verb(np.repeat(y[:, None], 2, 1), .3), t, .095*g)
    elif k == 'fly':                                # through the O: air rushing past, then a low arrival
        q = tt(.62); y = bp(R.normal(size=(len(q), 2)), 260, 5200)*(np.interp(q, [0, .40, .47, .62], [0, 1, .5, 0])**2)[:, None]; add(S, verb(y, .25), t, .34*g); add(S, fx['boom'], t+.42, .30*g)
    elif k == 'press':                              # a printing press turning over
        q = tt(d); y = bp(R.normal(size=(len(q), 2)), 120, 1500)*((.35+.65*np.clip(np.sin(2*np.pi*5.2*q), 0, 1)**2)*env(len(q), .06, .12))[:, None]; add(S, y, t, .20*g)
        for i in range(int(d*5.2)): z = tt(.10); add(S, np.repeat((bp(R.normal(size=len(z)), 500, 3000)*np.exp(-z*70)+.8*np.sin(2*np.pi*98*z)*np.exp(-z*40))[:, None], 2, 1), t+i/5.2, .16*g)
    elif k == 'cheer':                              # a street crowd, far off
        q = tt(d); y = np.zeros((len(q), 2))
        for f0, a_ in ((520, 1.), (900, .8), (1500, .5), (2400, .25)): y += bp(R.normal(size=(len(q), 2)), f0*.8, f0*1.25)*(a_*(.7+.3*np.sin(2*np.pi*R.uniform(.7, 2.1)*q+R.uniform(0, 6))))[:, None]
        add(S, verb(y*env(len(q), .35, .5)[:, None], .4), t, .17*g)
    elif k == 'flap': q = tt(.11); y = bp(R.normal(size=(len(q), 2)), 700, 5200)*(np.exp(-q*46)*np.minimum(1, q/.004))[:, None]+.5*np.sin(2*np.pi*(190+c.get('pitch', 0)*12)*q)[:, None]*np.exp(-q*60)[:, None]; add(S, y, t, .26*g)      # one calendar page turning over
    elif k == 'tear':                               # a page torn off along its edge, then falling
        q = tt(.62); r = np.interp(q, [0, .05, .34, .42, .62], [0, 1, .85, .12, 0]); y = bp(R.normal(size=(len(q), 2)), 900, 8200)*(r*(.35+.65*(R.random(len(q)//240+1).repeat(240)[:len(q)]**2)))[:, None]; add(S, verb(y, .12), t, .30*g)
    elif k == 'sea':                                # open water: slow swells left and right, a little spray on top
        q = tt(d); y = np.zeros((len(q), 2))
        for c_ in (0, 1):
            n = R.normal(size=len(q)); sw = lambda r_, o_: .5+.5*np.sin(2*np.pi*r_*q+o_+c_*1.1); y[:, c_] = bp(n, 90, 700)*(.35+.65*sw(.17, 0))+.42*bp(n, 700, 4200)*(.15+.85*sw(.17, -.8)**2)*(.7+.3*sw(.61, 2))
        add(S, rms(y, -25)*env(len(q), .25, .35)[:, None], t, .85*g)
    elif k == 'under':                              # below the surface: everything dull, a deep hum, bubbles rising
        q = tt(d); y = bp(R.normal(size=(len(q), 2)), 40, 240)*1.4+.5*np.sin(2*np.pi*55*q)[:, None]; add(S, rms(y, -21)*env(len(q), .08, .25)[:, None], t, g); x = .05
        while x < d-.1: z = tt(.09); f0 = R.uniform(260, 760); p = R.uniform(.2, .8); add(S, (np.sin(2*np.pi*np.cumsum(f0*(1+1.1*z/.09))/SR)*np.exp(-z*36)*np.minimum(1, z/.004))[:, None]*[np.sqrt(1-p), np.sqrt(p)], t+x, .11*g*np.exp(-x*.8)); x += R.uniform(.03, .11)
    elif k == 'prop':                               # two propellers of a small plane, slightly apart, so they beat; bend > 0 passes over us
        q = tt(d); b_ = c.get('bend', 0); u = q/d; f = 96*(1+(.055-.13/(1+np.exp(-(u-.62)*13)) if b_ > 0 else 0)*np.ones(len(q))); ph = 2*np.pi*np.cumsum(f)/SR; y = sum(np.sin(ph*h_+h_)/h_**.85+.8*np.sin(ph*h_*1.013+2*h_)/h_**.85 for h_ in range(1, 15)); y = bp(np.tanh(.5*y), 85, 1900)+.20*bp(R.normal(size=len(q)), 400, 3500)*(.6+.4*np.sin(ph)); l_ = np.exp(-((u-.60)/.34)**2)+.12 if b_ > 0 else .75+.25*np.sin(2*np.pi*.4*q); p = np.clip(.2+.6*u, 0, 1) if b_ > 0 else np.full(len(q), .5)
        add(S, rms(y, -24)[:, None]*l_[:, None]*np.stack([np.sqrt(1-p), np.sqrt(p)], 1)*env(len(q), .12, .3)[:, None], t, .9*g)
    elif k == 'veil':                               # the light itself: a wet finger on many glasses
        q = tt(d); y = np.zeros((len(q), 2))
        for i, n in enumerate(('D5', 'A5', 'E6', 'Gb6', 'B6')): f = hz(n); p = (.3, .7, .2, .8, .5)[i]; a_ = (.5+.5*np.sin(2*np.pi*(.23+.09*i)*q+i*1.7))/(1+.45*i); y += (np.sin(2*np.pi*f*q+.8*np.sin(2*np.pi*4.6*q+i))*a_)[:, None]*[np.sqrt(1-p), np.sqrt(p)]
        y += .16*bp(R.normal(size=(len(q), 2)), 3200, 9000)*(.5+.5*np.sin(2*np.pi*.7*q))[:, None]; add(S, verb(rms(y, -27)*env(len(q), .3, .45)[:, None], .7), t, .8*g)
    elif k == 'horn':                               # a ship's horn, two low notes
        q = tt(1.5); y = sum(np.sin(2*np.pi*f0*h_*q+h_)/h_**1.05 for f0 in (73.4, 110.) for h_ in range(1, 12)); add(S, verb((bp(np.tanh(.6*y), 60, 1100)*env(len(q), .12, .5))[:, None]*[.7, .7], .6), t, .16*g)
    elif k == 'burst':                              # a firework over water: thump, then crackle
        q = tt(1.5); y = 1.2*np.sin(2*np.pi*np.cumsum(46+50*np.exp(-q*22))/SR)*np.exp(-q*7)+.7*bp(R.normal(size=len(q)), 120, 1400)*np.exp(-q*11); z = bp(R.normal(size=len(q)), 2200, 9000)*(R.random(len(q)//90+1).repeat(90)[:len(q)] > .86)*np.exp(-np.abs(q-.45)*4.2)*.55; p = R.uniform(.3, .7); add(S, verb((y+z)[:, None]*[np.sqrt(1-p), np.sqrt(p)], .5), t, .20*g)
    elif k == 'silence': quiet.append((t, t+d))
hush = np.ones(N)
for a, b in quiet: x = np.arange(N)/SR; hush *= 1-.985*np.clip((x-a)/.25, 0, 1)*np.clip((b-x)/.03, 0, 1)
hush = hush[:, None]
# ---- narration on top: music and ambience step back while it speaks
MUTE = json.loads((ad/'timing.json').read_text())['voice'] == 'none'                 # a channel without a voice: only music, ambience and effects
v = np.zeros(N) if MUTE else sf.read(ad/'narration.wav')[0]; v = np.pad(v, (0, max(0, N-len(v))))[:N]
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from voicefx import match, balance; TJ = json.loads((ad/'timing.json').read_text())
def squeeze(v, fc, th, r): e = np.sqrt(np.maximum(1e-12, sosfiltfilt(butter(2, fc, 'low', fs=SR, output='sos'), v**2))); return v*np.minimum(1, (np.maximum(e, 1e-6)/th)**(1/r-1)), e
if MUTE: e = np.zeros(N)
elif TJ['voice'] in ('own', 'recorded'): v = rms(bp(v, 65), -20); v, e = squeeze(v, 4, .11, 1.45); v = rms(v, -18.5+J.get('voice_db', 0))      # voice B: left as it is, only the level is held a little steadier
else:
    v = bp(v, 75); v, _ = match(v, SR, np.array(json.loads((pathlib.Path(__file__).parent/'clear_voice_curve.json').read_text())), amount=.45)      # clear, close tone
    v = rms(v, -20); v, e = squeeze(v, 6, .08, 2.2); v, _ = squeeze(v, 28, .16, 3); v = v+.05*bp(np.tanh(3*bp(v, 1800, 5200)), 1800, 9000); v = rms(v, -18.5)      # steady level, firm words, a little edge
vs = np.repeat(v[:, None], 2, 1); vs = vs*.985+verb(vs, .10)*.04
talk = np.clip(e/.025, 0, 1); from scipy.ndimage import maximum_filter1d; talk = maximum_filter1d(talk, int(.22*SR)); talk = sosfiltfilt(butter(1, 3, 'low', fs=SR, output='sos'), talk).clip(0, 1)[:, None]
def under(y, most, words): b = bp(y, 900, 5200); return (y-b*words*talk)*(1-most*talk)      # while speaking: quieter overall, and open where words live
# a natural voice has softer consonants, so more room is made for them
own = TJ['voice'] in ('own', 'recorded'); mus = under(music*.60*J.get('music', 1), .50, J.get('room', .74) if own else .60); stems = dict(voice=vs, music=mus*hush, ambience=under(amb, .45, .74 if own else .60)*hush, effects=under(S, J.get('step', .46) if own else .34, J.get('room', .74)+.02 if own else .55)*hush); mix = sum(stems.values()); f = int(.02*SR); mix[-f:] *= np.linspace(1, 0, f)[:, None]
B = {} if MUTE else balance(vs, mix-vs, TJ['lines'], SR); (ad/'balance.json').write_text(json.dumps(B)); (ad/'balance_by_part.json').write_text(json.dumps({} if MUTE else {k: {i: q[0] for i, q in balance(vs, y+1e-9, TJ['lines'], SR).items()} for k, y in stems.items() if k != 'voice'})); print('voice above background, dB (words, overall):', B)
lufs = lambda y: float(re.findall(r'I:\s+(-?[\d.]+) LUFS', subprocess.run(['ffmpeg','-hide_banner','-nostats','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-af','ebur128=peak=true','-f','null','-'], input=y.astype('f4').tobytes(), capture_output=True).stderr.decode())[-1])
def limit(y, c=.86):
    y4 = np.abs(resample_poly(y, 2, 1, axis=0)).max(1); pk = np.maximum(y4[::2], y4[1::2])[:len(y)]; from scipy.ndimage import maximum_filter1d, uniform_filter1d; g = np.minimum(1, c/np.maximum(1e-9, maximum_filter1d(pk, 481))); return y*uniform_filter1d(g, 241)[:, None]
for _ in range(3): mix = limit(mix*10**((-14-lufs(mix))/20))
sf.write(ad/'mix.wav', mix, SR, subtype='PCM_24'); print('mix', round(lufs(mix), 1), 'LUFS, peak %.1f dBFS' % (20*np.log10(np.abs(mix).max())), '|', {k: round(lufs(y), 1) for k, y in stems.items()})
