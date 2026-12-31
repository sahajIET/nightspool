#!/usr/bin/env python3
"""speak.py REEL : record the script in voice B, a passage at a time so the rhythm stays human. Run with skill-envs/voice2 python, alone (it needs about 7 GB).
script.json: passages [{id, lines, style, pace, seeds?, ref?}]. Writes REEL/audio/takes/p<passage>_s<seed>.wav; assemble.py then picks, cuts and times them."""
import sys, json, time, pathlib, hashlib, numpy as np, soundfile as sf, mlx.core as mx
from mlx_audio.tts.utils import load
reel = pathlib.Path(sys.argv[1]); V = reel.resolve().parent.parent/'voice/final'; J = json.loads((reel/'script.json').read_text()); T = {s['id']: s.get('spoken', s['text']) for s in J['segments']}; out = reel/'audio/takes'; out.mkdir(parents=True, exist_ok=True); m = None
only = {int(x) for x in sys.argv[2].split(',')} if len(sys.argv) > 2 else None
for f in out.glob('p*_e*.wav'): (out/'other-voice').mkdir(exist_ok=True); f.replace(out/'other-voice'/f.name)      # takes of ElevenLabs: one reel never speaks with two voices
for p in J['passages']:
    if only and p['id'] not in only: continue
    text = f"({p['style']})"+' '.join(T[i] for i in p['lines']); ref = p.get('ref', 'calm')
    for seed in p.get('seeds', [1, 2, 3]):
        f = out/f"p{p['id']}_s{seed}_{hashlib.sha1((text+ref).encode()).hexdigest()[:6]}.wav"
        if f.exists(): continue
        if m is None: m = load(str(pathlib.Path.home()/'.cache/huggingface/voxcpm2-8bit')); mx.set_cache_limit(400*1024*1024)
        mx.random.seed(seed); t0 = time.time(); a = np.concatenate([np.array(r.audio).ravel() for r in m.generate(text, ref_audio=str(V/f'{ref}.wav'), inference_timesteps=10, cfg_value=p.get('cfg', 2.0), max_tokens=60+int(len(text.split())*9))]).astype('f4')
        sf.write(f, a, 48000); print(f"{f.stem}: {len(a)/48000:.1f} s in {time.time()-t0:.0f} s", flush=True); mx.clear_cache()
