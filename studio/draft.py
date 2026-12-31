#!/usr/bin/env python3
"""draft.py REEL_FOLDER : a guessed timing, so that a film can be looked at before the voice is recorded (render.py --probe).
It counts words. assemble.py replaces it with the real one, and no reel can be finished with a guessed timing.
  draft.py REEL_FOLDER --silent    for a channel without a voice (brain/style.json: voice "none"): the time people need to read each line. This one is final"""
import json, pathlib, re, sys
SILENT = '--silent' in sys.argv; sys.argv = [x for x in sys.argv if x != '--silent']
if len(sys.argv) != 2: sys.exit(__doc__)
r = pathlib.Path(sys.argv[1]); J = json.loads((r/'script.json').read_text()); f = r/'audio/timing.json'; t, L = .1, []
if f.exists() and not json.loads(f.read_text()).get('test'): sys.exit('NO  the real voice is there already')
for s in J['segments']:
    a, W = t, []
    for w in s['text'].split(): d = (.13+.052*len(re.sub(r'\W', '', w)))*(1.12 if SILENT else 1); W.append(dict(w=w, s=round(t, 3), e=round(t+d, 3))); t += d+(.14 if w[-1] in ',.?!:' else 0)
    L.append(dict(id=s['id'], start=round(a, 3), end=round(W[-1]['e'], 3), text=s['text'], caption=s.get('caption', s['text']), words=W)); t = W[-1]['e']+s.get('gap', .4)
f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(dict(total=round(t+J.get('tail', 1)-L[-1].get('gap', 0), 3), **(dict(voice='none') if SILENT else dict(voice='test', test=True)), lines=L), indent=1)); print(f"{'the reading time is' if SILENT else 'a guessed timing of'} {t:.1f} s for {len(L)} lines") if SILENT else print(f'a guessed timing of {t:.1f} s for {len(L)} lines')
