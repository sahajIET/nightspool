#!/usr/bin/env python3
"""assemble.py REEL : pick the best take of every passage, cut it into lines at the speaker's own pauses, set the pauses from script.json and time every word.
The speech itself is not stretched, re-toned or compressed. Writes audio/narration.wav, audio/lines/NN.wav, audio/timing.json, audio/takes.json. Run with skill-envs/media python, after speak.py."""
import difflib, json, os, pathlib, re, sys
os.environ.setdefault('SSL_CERT_FILE', '/etc/ssl/cert.pem'); import numpy as np, soundfile as sf, whisper; from scipy.signal import butter, sosfiltfilt
here = pathlib.Path(__file__).parent; sys.path.insert(0, str(here)); reel = pathlib.Path(sys.argv[1]); ad = reel/'audio'; J = json.loads((reel/'script.json').read_text()); SEG = {s['id']: s for s in J['segments']}; SR = 48000; LEAD, TAIL = .10, J.get('tail', .9)
if J.get('keep'): LEAD = json.loads((reel/J['keep']).read_text())['lines'][0]['start']; TAIL = 0
src = (here/'likeness.py').read_text().split('reel, cl =')[0]; exec(src); ENC = VoiceEncoder('cpu', verbose=False); ME = np.mean([ENC.embed_utterance(librosa.load(p, sr=16000)[0]) for p in sorted((reel.resolve().parent.parent/'voice/final').glob('*.wav')) if p.stem in ('calm', 'told', 'asks', 'hook', 'close')] or [np.zeros(256)], 0); ME /= np.linalg.norm(ME) or 1      # without own recordings nothing is compared
n = lambda w: re.sub(r'[^a-z0-9]', '', w.lower()); M = whisper.load_model('small.en'); pick = json.loads((ad/'pick.json').read_text()) if (ad/'pick.json').exists() else {}
def words(y): r = M.transcribe(librosa.resample(y.astype('f4'), orig_sr=SR, target_sr=16000), word_timestamps=True, language='en', fp16=False, condition_on_previous_text=False); return [w for s in r['segments'] for w in s.get('words', [])]
NUM = {'1977': 'nineteenseventyseven', '1981': 'nineteeneightyone', '24': 'twentyfour', '1': 'one', '2023': 'twentytwentythree', '92': 'ninetytwo', '200': 'twohundred', '9': 'nine', 'meters': 'metres', '3': 'three', '4': 'four', '18': 'eighteen', '40': 'forty', '50': 'fifty', '100': 'ahundred', '150': 'ahundredandfifty', '1839': 'eighteenthirtynine', '1969': 'nineteensixtynine', 'okay': 'ok', '1902': 'nineteenotwo', '1700': 'seventeenhundred', '6th': 'sixth', 'christmastime': 'christmas', 'tons': 'tonnes', 'ton': 'tonne', 'kilometers': 'kilometres'}
def flat(ws): return ''.join(NUM.get(n(w), n(w)) for w in ws)
KEEP = {l['id']: l for l in json.loads((reel/J['keep']).read_text())['lines']} if J.get('keep') else {}; ORDER = [s['id'] for s in J['segments']]; KT = json.loads((reel/J['keep']).read_text())['total'] if KEEP else 0
def slot(i): k = ORDER.index(i); return (KEEP[ORDER[k+1]]['start'] if k+1 < len(ORDER) else KT)-KEEP[i]['start']      # "keep": every line starts where it did in an earlier version, so the edit does not move
cache = json.loads((ad/'takes.json').read_text()) if (ad/'takes.json').exists() else {}; best = {}
for p in J['passages']:
    want = [w for i in p['lines'] for w in SEG[i]['text'].replace('-', ' ').split()]; C = []
    for f in sorted((ad/'takes').glob(f"p{p['id']}_*.wav")):
        if f.stem not in cache:
            y, _ = sf.read(f, dtype='f8'); W = words(y); x = librosa.resample(y, orig_sr=SR, target_sr=16000); f0 = librosa.yin(x, fmin=65, fmax=350, sr=16000, frame_length=1024, hop_length=160); e = librosa.feature.rms(y=x, frame_length=640, hop_length=160)[0]; k = min(len(f0), len(e)); db = 20*np.log10(e[:k]+1e-7); v = (db > np.percentile(db, 95)-22) & (f0[:k] > 70) & (f0[:k] < 300)
            cache[f.stem] = dict(words=[dict(w=w['word'].strip(), s=round(float(w['start']), 3), e=round(float(w['end']), 3)) for w in W], like=round(float(ENC.embed_utterance(np.tile(x, max(1, int(np.ceil(3.4*16000/len(x))))).astype('f4'))@ME), 3), pitch=round(float(np.median(f0[:k][v]))), move=round(float(np.std(12*np.log2(f0[:k][v]/np.median(f0[:k][v])))), 2))
            (ad/'takes.json').write_text(json.dumps(cache, indent=0))
        q = cache[f.stem]; H = [w['w'] for w in q['words']]; q['match'] = round(difflib.SequenceMatcher(None, flat(want), flat(H), autojunk=False).ratio(), 3); dur = q['words'][-1]['e']-q['words'][0]['s']; q['pace'] = round(len(want)/dur*60)
        q['score'] = round(8*min(q['match'], .985)+2*q['like']+.18*min(q['move'], 4)-abs(q['pace']-p.get('pace', 165))/70, 2)
        if KEEP: room = sum(slot(i) for i in p['lines'][:-1])+KEEP[p['lines'][-1]]['end']-KEEP[p['lines'][-1]]['start']; q['score'] = round(8*min(q['match'], .985)+2*q['like']+.18*min(q['move'], 4)-2.2*max(0, dur/room-1.0)-1.0*max(0, .72-dur/room), 2); q['pace'] = f"{dur:.1f} of {room:.1f} s"
        C.append((q['score'], f, q))
    top, mid = max(q['like'] for _, _, q in C), float(np.median([q['pitch'] for _, _, q in C]))      # a take that does not sound like the owner never wins on words alone (reel 13: pitch 239 instead of 160)
    C = [(round(s-25*max(0, top-.045-q['like'])-(1 if abs(12*np.log2(q['pitch']/mid)) > 4 else 0), 2), f, q) for s, f, q in C]
    C.sort(key=lambda c: -c[0]); w = next((c for c in C if c[1].stem == pick.get(str(p['id']))), C[0]); best[p['id']] = w
    for s, f, q in C: print('*' if f == w[1] else ' ', f.stem, 'score', s, 'words', q['match'], 'like', q['like'], 'pitch', q['pitch'], 'move', q['move'], 'pace', q['pace'], '' if q['match'] > .97 else ' '.join(x['w'] for x in q['words']))
(ad/'takes.json').write_text(json.dumps(cache, indent=0))
def squeeze(x, top, T):                              # "tighten": no pause inside this line longer than `top` seconds
    if not top: return x, T
    h = int(.005*SR); e = np.sqrt((x[:len(x)//h*h].reshape(-1, h)**2).mean(1)); q = e < max(e.max()*.03, 6e-4); k = 0; cuts = []
    while k < len(q):
        j = k
        while j < len(q) and q[j]: j += 1
        if (j-k)*.005 > top and k > 4 and j < len(q)-4: m = (k+j)//2; d = int(((j-k)*.005-top)/2/.005); cuts.append(((m-d)*h, (m+d)*h))
        k = max(j, k+1)
    out = []; p = 0; f = int(.006*SR)
    for a, b in cuts: s = x[p:a].copy(); s[-f:] *= np.linspace(1, 0, f); s[:f] *= np.linspace(0, 1, f) if p else 1; out.append(s); p = b
    out.append(x[p:].copy()); mv = lambda t: t-sum(min(max(t*SR-a, 0), b-a) for a, b in cuts)/SR; return np.concatenate(out), [(mv(a), mv(b)) for a, b in T]
def rms(y): e = np.sqrt((y[:len(y)//960*960].reshape(-1, 960)**2).mean(1)); return float(np.sqrt((e[e > e.max()*.1]**2).mean()))
ld = ad/'lines'; ld.mkdir(exist_ok=True); base = np.median([rms(sf.read(b[1])[0]) for b in best.values()]); out = [np.zeros(int(LEAD*SR))]; t = LEAD; L = []
for p in J['passages']:
    _, f, q = best[p['id']]; y, _ = sf.read(f, dtype='f8'); y = sosfiltfilt(butter(2, 55, 'high', fs=SR, output='sos'), y); y *= np.clip(base*10**(p.get('level', 0)/20)/rms(y), .6, 1.7); W = q['words']; want = [(i, w) for i in p['lines'] for w in SEG[i]['text'].replace('-', ' ').split()]
    A, B = [NUM.get(n(w), n(w)) for _, w in want], [NUM.get(n(x['w']), n(x['w'])) for x in W]; tm = [None]*len(want); 
    for b in difflib.SequenceMatcher(None, A, B, autojunk=False).get_matching_blocks():
        for k in range(b.size): tm[b.a+k] = (W[b.b+k]['s'], W[b.b+k]['e'])
    i = 0
    while i < len(want):                              # words Whisper wrote as digits: share the gap they sit in
        if tm[i] is None:
            j = i
            while j < len(want) and tm[j] is None: j += 1
            a = tm[i-1][1] if i else W[0]['s']; b = tm[j][0] if j < len(want) else W[-1]['e']; l = [len(w)+1 for _, w in want[i:j]]; c = a
            for k, z in enumerate(l): d = (b-a)*z/sum(l); tm[i+k] = (c, c+d); c += d
            i = j
        else: i += 1
    h = int(.005*SR); e = np.sqrt((y[:len(y)//h*h].reshape(-1, h)**2).mean(1)); th = max(e.max()*.02, 6e-4); edges = []
    for k in range(len(p['lines'])-1):                # the longest quiet stretch around each line end
        a = [x for x, (i, _) in enumerate(want) if i == p['lines'][k]][-1]; u, v = int((tm[a][1]-.35)/.005), int((tm[a+1][0]+.45)/.005); qz = e[max(0, u):v] < max(th, e.max()*.035); bst = (0, 0); z = 0
        while z < len(qz):
            j = z
            while j < len(qz) and qz[j]: j += 1
            if j-z > bst[1]-bst[0]: bst = (z, j)
            z = max(j, z+1)
        if bst[1]-bst[0] < 8: print('  short break after line', p['lines'][k], (bst[1]-bst[0])*5, 'ms')
        edges.append((max(0, u)+bst[0], max(0, u)+bst[1]))
    on = np.where(e > th)[0]; st = [on[0]]+[b for _, b in edges]; en = [a for a, _ in edges]+[on[-1]+1]
    for k, i in enumerate(p['lines']):
        a, b = max(0, int(st[k]*h-.03*SR)), min(len(y), int(en[k]*h+.07*SR)); 
        if k: a = max(a, int((edges[k-1][0]+edges[k-1][1])/2*h))
        if k < len(edges): b = min(b, int((edges[k][0]+edges[k][1])/2*h))
        x = y[a:b].copy(); x, tm_ = squeeze(x, SEG[i].get('tighten'), [(tm[z][0]-a/SR, tm[z][1]-a/SR) for z, (l, _) in enumerate(want) if l == i]); m1, m2 = int(.012*SR), int(.04*SR); x[:m1] *= np.linspace(0, 1, m1); x[-m2:] *= np.linspace(1, 0, m2); sf.write(ld/f'{i:02d}.wav', x, SR); s = SEG[i]; off = t-a/SR
        k_ = 0; ws = []
        for w in s['text'].split():                   # "light-day" was timed as two words: join them again
            g = tm_[k_:k_+len(w.replace('-', ' ').split())]; k_ += len(g); ws.append(dict(w=w, s=round(max(t, min(g[0][0]+t, t+len(x)/SR)), 3), e=round(min(g[-1][1]+t, t+len(x)/SR), 3)))
        gap = s['gap']
        if KEEP: k = ORDER.index(i); gap = (KEEP[ORDER[k+1]]['start'] if k+1 < len(ORDER) else KT)-t-len(x)/SR; print(f"  line {i}: {len(x)/SR:.2f} s in a {slot(i):.2f} s slot{'  TOO LONG' if gap < .06 else ''}"); gap = max(gap, .10)      # a long line borrows from the pause after the next one, then the edit is back in step
        ws[0]['s'] = round(t+.02, 3)
        L.append(dict(id=i, start=round(t, 3), end=round(t+len(x)/SR, 3), text=s['text'], caption=s.get('caption', s['text']), words=ws)); g = np.zeros(int(round(gap*SR))); out += [x, g]; t += (len(x)+len(g))/SR
out.append(np.zeros(int(TAIL*SR))); y = np.concatenate(out); sf.write(ad/'narration.wav', y, SR); 
from hear import listener, load as ld16; import hashlib; Z = None; hf = ad/'heard.json'; HC = json.loads(hf.read_text()) if hf.exists() else {}
for l in L:
    key = hashlib.sha1((ld/f"{l['id']:02d}.wav").read_bytes()).hexdigest()
    if key not in HC: Z = Z or listener(); HC[key] = ' '.join(s.text.strip() for s in Z.transcribe(ld16(ld/f"{l['id']:02d}.wav"), language='en', no_context=True)).strip(); hf.write_text(json.dumps(HC))
    heard = HC[key]; l['heard'] = heard; l['match'] = round(difflib.SequenceMatcher(None, flat(l['text'].replace('-', ' ').split()), flat(heard.replace('-', ' ').split()), autojunk=False).ratio(), 2); print(f"{l['id']:>3} {l['start']:6.2f}-{l['end']:6.2f} {l['match']:.2f} {l['text'][:44]:<46}{'' if l['match'] > .95 else '| heard: '+heard}")
(ad/'timing.json').write_text(json.dumps(dict(total=round(len(y)/SR, 3), voice='own', lines=L), indent=1)); wpm = sum(len(l['text'].split()) for l in L)/(L[-1]['end'])*60; print(f"total {len(y)/SR:.1f} s, {wpm:.0f} words a minute, average likeness {np.mean([b[2]['like'] for b in best.values()]):.2f}")
