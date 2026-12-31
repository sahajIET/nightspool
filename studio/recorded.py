#!/usr/bin/env python3
"""recorded.py REEL_FOLDER : for channels where the owner speaks every reel themselves (brain/style.json: voice "recorded"). Run with studio/py media.
Put one recording of the whole script into REEL/audio/ as recorded.m4a, .wav or .mp3. This listens to it on this Mac, finds every word of the script in it, and writes the timing the film hangs on.
Nothing is cut or changed in the voice, except long pauses between two lines (over 0.8 s become 0.45 s). Missing or different lines are listed."""
import difflib, json, pathlib, re, subprocess, sys, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config as C
SR = 48000; plain = lambda w: re.sub(r'[^\w]', '', unicodedata.normalize('NFKC', w).lower(), flags=re.U)


def match(lines, heard, end):
    """Where each word of the script was spoken. heard: [(word, start, end)]. Words that were not understood get the time between their neighbours."""
    want = [(i, w) for i, l in enumerate(lines) for w in l['text'].split()]; A, B = [plain(w) for _, w in want], [plain(h[0]) for h in heard]; at = [None]*len(want)
    for a, b, n in difflib.SequenceMatcher(None, A, B, autojunk=False).get_matching_blocks():
        for k in range(n): at[a+k] = heard[b+k][1:]
    i = 0
    while i < len(at):
        if at[i] is None:
            j = i
            while j < len(at) and at[j] is None: j += 1
            t0 = at[i-1][1] if i else (heard[0][1] if heard else 0); t1 = at[j][0] if j < len(at) else (heard[-1][2] if heard else end); step = max(.04, (t1-t0)/(j-i))
            for k in range(i, j): at[k] = (t0+step*(k-i), t0+step*(k-i+1))
            i = j
        else: i += 1
    out, k = [], 0
    for i, l in enumerate(lines): W = l['text'].split(); out.append([(w, *at[k+n]) for n, w in enumerate(W)]); k += len(W)
    return out, [difflib.SequenceMatcher(None, ''.join(A[a] for a in range(len(A)) if want[a][0] == i), ''.join(plain(h[0]) for h in heard if out[i][0][1]-.05 <= h[1] < out[i][-1][2]+.05), autojunk=False).ratio() for i in range(len(lines))]


def main(r):
    import numpy as np, soundfile as sf, whisper
    J = json.loads((r/'script.json').read_text()); a = r/'audio'; src = next((p for p in sorted(a.glob('recorded.*')) if p.suffix in ('.m4a', '.wav', '.mp3', '.aac', '.flac', '.caf')), None) or sys.exit(f'NO  put your recording into {a} as recorded.m4a')
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(src), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4').astype('f8'); x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(src), '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4').copy()
    lang = {'english': 'en', 'german': 'de', 'spanish': 'es', 'french': 'fr', 'hindi': 'hi', 'portuguese': 'pt', 'italian': 'it'}.get(C.ME['language'].lower()); R = whisper.load_model('small.en' if lang == 'en' else 'small').transcribe(x, word_timestamps=True, fp16=False, condition_on_previous_text=False, **(dict(language=lang) if lang else {})); heard = [(w['word'].strip(), float(w['start']), float(w['end'])) for s in R['segments'] for w in s.get('words', [])]
    if not heard: sys.exit('NO  no speech was found in the recording')
    S = J['segments']; W, ratio = match(S, heard, len(y)/SR); t, L, out = .1, [], [np.zeros(int(.1*SR))]; (a/'lines').mkdir(exist_ok=True)
    for i, (s, w) in enumerate(zip(S, W)):
        b, e = max(0, w[0][1]-.06), w[-1][2]+.10; e = min(e, W[i+1][0][1]-.02) if i+1 < len(W) and W[i+1][0][1] > w[-1][2] else min(e, len(y)/SR); c = y[int(b*SR):int(e*SR)].copy(); n = min(480, len(c)//4); c[:n] *= np.linspace(0, 1, n); c[-n:] *= np.linspace(1, 0, n); sf.write(a/f"lines/{s['id']:02d}.wav", c, SR)
        L.append(dict(id=s['id'], start=round(t, 3), end=round(t+len(c)/SR, 3), text=s['text'], caption=s.get('caption', s['text']), words=[dict(w=q, s=round(t+p0-b, 3), e=round(t+p1-b, 3)) for q, p0, p1 in w], match=round(ratio[i], 2), heard=' '.join(h[0] for h in heard if b-.05 <= h[1] < e+.05)))
        gap = W[i+1][0][1]-w[-1][2] if i+1 < len(W) else 0; gap = max(.05, min(gap, .45) if gap > .8 else gap); g = np.zeros(int(gap*SR)) if i+1 < len(W) else np.zeros(0); out += [c, g]; t += (len(c)+len(g))/SR; print(f"{s['id']:>3} {ratio[i]:.2f} {s['text'][:60]}{'' if ratio[i] >= .8 else '   | heard: '+L[-1]['heard']}")
    out.append(np.zeros(int(J.get('tail', 1.)*SR))); z = np.concatenate(out); sf.write(a/'narration.wav', z, SR); (a/'timing.json').write_text(json.dumps(dict(total=round(len(z)/SR, 3), voice='recorded', lines=L), indent=1, ensure_ascii=False)); bad = [L[i]['id'] for i, q in enumerate(ratio) if q < .8]; print(f'{len(z)/SR:.1f} s'+(f'. Please listen to line {", ".join(map(str, bad))}: the script says something else. Change the script or record again' if bad else ', every line was found'))


if __name__ == '__main__': main(pathlib.Path(sys.argv[1]).resolve()) if len(sys.argv) == 2 else sys.exit(__doc__)
