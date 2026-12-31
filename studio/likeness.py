#!/usr/bin/env python3
"""likeness.py REEL VOICE_DIR/clone : how close each narrated line is to the owner's recordings (speaker embedding, 1.0 = same)."""
import json, pathlib, sys, types
sys.modules.setdefault('webrtcvad', types.ModuleType('webrtcvad'))          # only used for trimming, which is not needed here
import pickle, numpy as np, soundfile as sf, librosa, torch
class Safe(pickle.Unpickler):                    # the weights are in an old pickle format: allow tensors only, never code
    OK = {('collections', 'OrderedDict'), ('torch._utils', '_rebuild_tensor'), ('torch._utils', '_rebuild_tensor_v2'), ('torch._utils', '_rebuild_parameter'), ('torch', 'FloatStorage'), ('torch', 'LongStorage'), ('torch', 'DoubleStorage')}
    def find_class(self, m, n):
        if (m, n) in self.OK: return super().find_class(m, n)
        raise pickle.UnpicklingError(f'blocked {m}.{n}')
pm = types.ModuleType('safe_pickle'); pm.Unpickler = Safe; pm.load = lambda f, **k: Safe(f, **k).load(); pm.UnpicklingError = pickle.UnpicklingError
_load = torch.load; torch.load = lambda f, **k: _load(f, **{**k, 'pickle_module': pm, 'weights_only': False})
from resemblyzer import VoiceEncoder
reel, cl = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); E = VoiceEncoder('cpu', verbose=False)
def wav(p):
    x, r = sf.read(p, dtype='float32'); x = x if x.ndim == 1 else x.mean(1); x = librosa.resample(x, orig_sr=r, target_sr=16000); return x*(.05/(np.sqrt((x**2).mean())+1e-9))
def emb(x): return E.embed_utterance(np.tile(x, int(np.ceil(32000/len(x)))) if len(x) < 32000 else x)
def f0(x): f, v, _ = librosa.pyin(x, fmin=65, fmax=350, sr=16000, frame_length=1024); return float(np.nanmedian(f))
def floor(x): e = 20*np.log10(np.sqrt((x[:len(x)//320*320].reshape(-1, 320)**2).mean(1))+1e-7); return float(np.percentile(e, 95)-np.percentile(e, 5))
R = {p.stem: wav(p) for p in sorted(cl.glob('*.wav'))}; RE = {k: emb(v) for k, v in R.items()}; me = np.mean(list(RE.values()), 0); me /= np.linalg.norm(me)
print('own clips against each other:', {f'{a}-{b}': round(float(RE[a]@RE[b]), 2) for a in RE for b in RE if a < b}, '| pitch', {k: round(f0(v)) for k, v in R.items()}, '| clear dB', {k: round(floor(v)) for k, v in R.items()})
S = {s['id']: s for s in json.loads((reel/'script.json').read_text())['segments']}; out = []
for i, s in S.items():
    p = reel/f'audio/lines/{i:02d}.wav'
    if p.exists(): x = wav(p); q = float(emb(x)@me); out.append(q); print(f"{i:>3} {s.get('mood','story'):<8}{len(x)/16000:5.2f}s  like you {q:.2f}  pitch {f0(x):4.0f}  clear {floor(x):3.0f} dB  {s['text'][:50]}")
print(f'average {np.mean(out):.2f}, lowest {min(out):.2f}')
