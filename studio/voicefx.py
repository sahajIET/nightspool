"""Make a phone recording sound close and clear: lift speech out of room noise, then match its tone to a clear narration curve."""
import numpy as np
from scipy.signal import stft, istft
from scipy.ndimage import uniform_filter1d, gaussian_filter1d
BANDS = np.array([90, 140, 200, 280, 400, 560, 800, 1100, 1600, 2200, 3100, 4400, 6200, 8500, 11000.])
def tone(x, sr):                                   # average level per band while speaking, dB, relative to the whole
    f, _, Z = stft(x, sr, nperseg=1024, noverlap=768); P = np.abs(Z)**2; E = P.sum(0); P = P[:, E > np.percentile(E, 45)].mean(1); e = np.sqrt(BANDS[:-1]*BANDS[1:]); e = np.r_[60, e, 12000]
    b = np.array([10*np.log10(P[(f >= lo) & (f < hi)].mean()+1e-12) for lo, hi in zip(e[:-1], e[1:])]); return b-10*np.log10(P.sum()+1e-12)
def denoise(x, sr, most=14):                       # gentle spectral gate: never more than `most` dB, so the voice stays natural
    f, _, Z = stft(x, sr, nperseg=1024, noverlap=768); A = np.abs(Z); E = (A**2).sum(0); N = np.sqrt((A[:, E <= np.percentile(E, 8)]**2).mean(1))[:, None]*1.6; g = np.clip(1-(N/(A+1e-9))**2, 10**(-most/20), 1)
    g = uniform_filter1d(uniform_filter1d(g, 5, axis=0), 5, axis=1); return istft(Z*g, sr, nperseg=1024, noverlap=768)[1][:len(x)]
def match(x, sr, target, amount=.8, up=10, down=6):
    d = np.clip((target-tone(x, sr))*amount, -down, up); d[BANDS > 5000] = np.maximum(d[BANDS > 5000], 0); f, _, Z = stft(x, sr, nperseg=1024, noverlap=768); g = np.interp(np.log(np.maximum(f, 40)), np.log(BANDS), gaussian_filter1d(d, .6)); y = istft(Z*10**(g/20)[:, None], sr, nperseg=1024, noverlap=768)[1][:len(x)]; return y, d
def balance(voice, bed, lines, sr):                # how far each spoken line stands above everything else, dB, where words are understood
    from scipy.signal import butter, sosfilt
    q = butter(3, [1000, 5000], 'band', fs=sr, output='sos'); w = butter(3, [200, 6000], 'band', fs=sr, output='sos'); m = lambda z: z if z.ndim == 1 else z.mean(1); db = lambda a: 20*np.log10(np.sqrt((a**2).mean())+1e-9)
    V, B, V2, B2 = sosfilt(q, m(voice)), sosfilt(q, m(bed)), sosfilt(w, m(voice)), sosfilt(w, m(bed)); return {l['id']: (round(db(V[a:b])-db(B[a:b]), 1), round(db(V2[a:b])-db(B2[a:b]), 1)) for l in lines for a, b in [(int(l['start']*sr), int(l['end']*sr))]}
