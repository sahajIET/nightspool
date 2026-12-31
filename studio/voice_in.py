#!/usr/bin/env python3
"""voice_in.py : turns the owner's phone recordings (voice/recordings/calm, told, hook, asks, close) into the samples the voice engine learns from (voice/final). Run with studio/py media.
Only steady room hiss is lowered a little; the voice itself is not touched. The recordings are never changed or deleted."""
import pathlib, subprocess, sys, numpy as np, soundfile as sf
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config as C; from voicefx import denoise
SR, V, NAMES, KINDS = 24000, C.ROOT/'voice', ('calm', 'told', 'hook', 'asks', 'close'), ('.m4a', '.wav', '.mp3', '.aac', '.flac', '.caf', '.ogg')


def sample(path):
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4').copy(); y -= y.mean()
    if len(y) < 4*SR: return None, f'only {len(y)/SR:.0f} seconds long, please speak for 10 to 15'
    if np.abs(y).max() < .01: return None, 'there is almost no sound in it'
    if (np.abs(y) > .985).mean() > .002: return None, 'it is too loud and distorted, hold the phone further away'
    z = denoise(y, SR, 8).astype('f4'); k = np.where(np.abs(z) > .06*np.abs(z).max())[0]; z = z[max(0, k[0]-2400):k[-1]+4000][:20*SR]; f = 480; z[:f] *= np.linspace(0, 1, f); z[-f:] *= np.linspace(1, 0, f)
    e = np.sqrt((y[:len(y)//480*480].reshape(-1, 480)**2).mean(1)); room = 20*np.log10(np.percentile(e, 90)/max(np.percentile(e, 5), 1e-6))
    z *= .09/np.sqrt((z[np.abs(z) > .01]**2).mean()); z *= min(1, .95/np.abs(z).max())
    return np.r_[np.zeros(2400, 'f4'), z, np.zeros(4800, 'f4')], '' if room > 22 else 'the room is noisy; it works, but a quieter room sounds better'


if __name__ == '__main__':
    (V/'final').mkdir(parents=True, exist_ok=True); ok = 0
    for n in NAMES:
        f = next((p for p in sorted((V/'recordings').glob('*')) if p.stem.lower() == n and p.suffix.lower() in KINDS), None)
        if not f: print(f'     {n}: no recording yet'); continue
        z, why = sample(f)
        if z is None: print(f'FIX  {n}: {why}'); continue
        sf.write(V/'final'/f'{n}.wav', z, SR); ok += 1; print(f'ok   {n}: {len(z)/SR:.0f} seconds'+(f', but {why}' if why else ''))
    if not (V/'final/calm.wav').exists(): sys.exit('NO  the clip "calm" is needed, it is the main one')
    print(f'\n{ok} of {len(NAMES)} samples are ready.'+('' if ok == len(NAMES) else ' More moods make the reels livelier, but it works like this.'))
