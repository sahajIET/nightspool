#!/usr/bin/env python3
"""compare_voice.py REEL A.json B.json LINES_A LINES_B : how two narrations of the same script differ, line by line (A = the one to match)."""
import json, pathlib, sys
import numpy as np, soundfile as sf, librosa
def load(p): x, r = sf.read(p, dtype='float32'); x = x if x.ndim == 1 else x.mean(1); return librosa.resample(x, orig_sr=r, target_sr=24000)
def feat(x):
    x = x/(np.sqrt((x[np.abs(x) > .01]**2).mean())+1e-9)*.1; P = np.abs(librosa.stft(x, n_fft=1024))**2; f = librosa.fft_frequencies(sr=24000, n_fft=1024); b = lambda lo, hi: 10*np.log10(P[(f >= lo) & (f < hi)].sum()+1e-9)
    tot = b(80, 11000); e = 20*np.log10(librosa.feature.rms(y=x, frame_length=1024, hop_length=256)[0]+1e-5); v = e > e.max()-30; p, _, _ = librosa.pyin(x, fmin=65, fmax=350, sr=24000, frame_length=2048); p = p[~np.isnan(p)]
    return dict(low=b(80, 300)-tot, mid=b(300, 2000)-tot, presence=b(2000, 5000)-tot, air=b(5000, 10000)-tot, punch=e[v].std(), lively=12*np.log2(np.percentile(p, 90)/np.percentile(p, 10)) if len(p) > 8 else np.nan, pitch=np.median(p) if len(p) else np.nan)
if __name__ == '__main__':
    A, B = [json.loads(pathlib.Path(q).read_text()) for q in sys.argv[2:4]]; la, lb = map(pathlib.Path, sys.argv[4:6]); FA, FB = [], []
    print(f"{'line':>4} {'secs A':>7}{'secs B':>7}{'B/A':>6} | {'lively A':>8}{'B':>5} | {'presence A':>10}{'B':>7}")
    for a, b in zip(A['lines'], B['lines']):
        x, y = feat(load(la/f"{a['id']:02d}.wav")), feat(load(lb/f"{b['id']:02d}.wav")); FA.append(x); FB.append(y); da, db = a['end']-a['start'], b['end']-b['start']; print(f"{a['id']:>4} {da:7.2f}{db:7.2f}{db/da:6.2f} | {x['lively']:8.1f}{y['lively']:5.1f} | {x['presence']:10.1f}{y['presence']:7.1f}  {a['text'][:44]}")
    for k in FA[0]: print(f"{k:<9} A {np.nanmean([f[k] for f in FA]):6.1f}   B {np.nanmean([f[k] for f in FB]):6.1f}")
