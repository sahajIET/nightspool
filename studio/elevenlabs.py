#!/usr/bin/env python3
"""elevenlabs.py REEL : record the script with the owner's own voice at ElevenLabs. Does the same work as speak.py and leaves the same kind of files, so everything after it stays the same.
  elevenlabs.py connect      asks for the key and the voice, tries them, and keeps the key in this Mac's Keychain (studio/connect-elevenlabs.sh).
                             The voice is one of the account, or a new clone made from the sample recordings in voice/recordings
  elevenlabs.py check        is it still connected, and how many letters are left
It sends the spoken lines and nothing else. ElevenLabs charges the owner's account per letter, so it makes two takes of a passage, not four."""
import getpass, hashlib, json, os, pathlib, re, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request, uuid
os.environ.setdefault('SSL_CERT_FILE', '/etc/ssl/cert.pem')
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config as C
API, ITEM, INFO = os.environ.get('EL_API', 'https://api.elevenlabs.io'), os.environ.get('EL_ITEM') or C.item('elevenlabs'), C.ROOT/'voice/engines.json'
MODELS = {'1': ('eleven_v4', 'the newest, most lively'), '2': ('eleven_multilingual_v2', 'older, very steady')}
TAKES = 2


class No(Exception): pass


def key(): return subprocess.run(['security', 'find-generic-password', '-a', C.KEYS, '-s', ITEM, '-w'], capture_output=True, text=True).stdout.strip()


def ask(path, k, body=None, kind='application/json'):
    q = urllib.request.Request(API+path, data=None if body is None else body if isinstance(body, bytes) else json.dumps(body).encode(), headers={'xi-api-key': k, 'content-type': kind})
    for n in range(3):
        try:
            with urllib.request.urlopen(q, timeout=180) as r: return r.read()
        except urllib.error.HTTPError as e:
            t = e.read().decode(errors='ignore')
            if e.code == 401: raise No('ElevenLabs does not accept the key any more. Run studio/connect-elevenlabs.sh again') if 'quota' not in t else No('the letters of your ElevenLabs plan are used up')
            if e.code in (429, 500, 502, 503) and n < 2: time.sleep(4*(n+1)); continue
            raise No(f'ElevenLabs said {e.code}: {re.sub(chr(60)+".*?>", "", t)[:200]}')
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if n == 2: raise No(f'no connection to ElevenLabs: {e}')
            time.sleep(3)


def left(k): s = json.loads(ask('/v1/user', k))['subscription']; return s['character_limit']-s['character_count'], s.get('tier', '')
def info():
    try: return json.loads(INFO.read_text()).get('elevenlabs') or {}
    except (OSError, ValueError): return {}


def aside(takes, mine):
    """Takes of the other voice go into a drawer: one reel never speaks with two voices."""
    for f in takes.glob('p*.wav'):
        if bool(re.match(r'p\d+_e\d', f.name)) != mine: (takes/'other-voice').mkdir(exist_ok=True); f.replace(takes/'other-voice'/f.name)


def speak(reel):
    k, me = key(), info()
    if not k or not me.get('voice_id'): raise No('ElevenLabs is not connected. Run studio/connect-elevenlabs.sh')
    J = json.loads((reel/'script.json').read_text()); T = {s['id']: s.get('spoken', s['text']) for s in J['segments']}; out = reel/'audio/takes'; out.mkdir(parents=True, exist_ok=True); aside(out, True); P = J['passages']; jobs = []
    for i, p in enumerate(P):
        text = ' '.join(T[x] for x in p['lines']); near = lambda q: ' '.join(T[x] for x in q['lines'])
        for seed in p.get('seeds', [1, 2])[:TAKES]:
            f = out/f"p{p['id']}_e{seed}_{hashlib.sha1((text+me['voice_id']+me['model']).encode()).hexdigest()[:6]}.wav"
            if not f.exists(): jobs.append((f, dict(text=text, model_id=me['model'], seed=int(seed), voice_settings=dict(stability=.45, similarity_boost=.85, speed=max(.8, min(1.15, p.get('pace', 160)/160)))), dict(previous_text=near(P[i-1]) if i else None, next_text=near(P[i+1]) if i+1 < len(P) else None)))
    need, have = sum(len(b['text']) for _, b, _ in jobs), left(k)[0] if jobs else 0
    if need > have: raise No(f'this reel needs {need} letters, your ElevenLabs plan has {have} left')
    for f, body, around in jobs:
        t0 = time.time(); path = f"/v1/text-to-speech/{urllib.parse.quote(me['voice_id'], safe='')}?output_format=mp3_44100_128"
        try: a = ask(path, k, dict(body, **{x: y for x, y in around.items() if y}))
        except No as e:
            if 'said 4' not in str(e): raise
            a = ask(path, k, body)                      # not every model takes the neighbouring lines
        m, tmp = f.with_suffix('.mp3'), f.with_suffix('.tmp.wav'); m.write_bytes(a)
        r = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(m), '-ac', '1', '-ar', '48000', '-c:a', 'pcm_f32le', '-map_metadata', '-1', str(tmp)], capture_output=True, text=True); m.unlink()
        if r.returncode or tmp.stat().st_size < 5000: raise No('ElevenLabs sent no sound')
        tmp.replace(f); print(f'{f.stem}: {f.stat().st_size/192000:.1f} s in {time.time()-t0:.0f} s', flush=True)


KINDS, LEAST, MOST = ('.m4a', '.wav', '.mp3', '.aac', '.flac', '.caf', '.ogg'), 10, 180      # seconds: ElevenLabs needs 10 at least, likes 1 to 2 minutes, and more than 3 do not help
def samples():
    """The sample recordings of this channel: [(file, seconds)], at most three minutes together."""
    L, total = [], 0
    for f in sorted((INFO.parent/'recordings').glob('*')):
        if f.suffix.lower() not in KINDS: continue
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)], capture_output=True, text=True).stdout.strip(); s = float(r) if re.fullmatch(r'[\d.]+', r) else 0
        if s >= 5 and total+s <= MOST: L.append((f, s)); total += s
    return L


def clone(k, L, name):
    """A new voice in the owner's own account, made from these recordings. They are sent to ElevenLabs, nothing else is."""
    b = uuid.uuid4().hex; part = lambda head, data: f'--{b}\r\nContent-Disposition: form-data; {head}\r\n\r\n'.encode()+data+b'\r\n'; body = part('name="name"', name.encode())
    with tempfile.TemporaryDirectory() as t:
        for i, (f, _) in enumerate(L, 1):
            m = pathlib.Path(t)/f'{i}.mp3'; r = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(f), '-ac', '1', '-b:a', '192k', '-map_metadata', '-1', str(m)], capture_output=True, text=True)
            if r.returncode: raise No(f'{f.name} cannot be read')
            body += part(f'name="files"; filename="sample{i}.mp3"\r\nContent-Type: audio/mpeg', m.read_bytes())
    try: d = json.loads(ask('/v1/voices/add', k, body+f'--{b}--\r\n'.encode(), f'multipart/form-data; boundary={b}'))
    except No as e: raise No('ElevenLabs did not make the voice. Cloning needs their Starter plan or a higher one'+(f'. They said: {e}' if 'said' in str(e) else '')) from None
    if not d.get('voice_id'): raise No('ElevenLabs gave no voice back')
    return dict(voice_id=d['voice_id'], name=name, check=bool(d.get('requires_verification')))


def connect(say=print, ask_key=lambda: getpass.getpass('Paste your ElevenLabs key and press Enter (nothing appears, that is normal): '), choose=input):
    k = ask_key().strip()
    if not re.fullmatch(r'[\w-]{20,200}', k): raise No('that does not look like a key. Please copy it again')
    n, tier = left(k); L = json.loads(ask('/v2/voices?page_size=100', k))['voices']; L.sort(key=lambda v: (v.get('category') not in ('cloned', 'professional'), v.get('name', '')))
    say(f'\nThe key works ({tier} plan, {n} letters left). Which voice shall speak?\n'); own = [v for v in L if v.get('category') in ('cloned', 'professional')]; L = (own or L)[:30]; R = samples(); long = sum(s for _, s in R); place = INFO.parent/'recordings'
    if long >= LEAST: say(f"  0. A new clone, made now from your {len(R)} recordings in {place} ({long:.0f} seconds{'' if long >= 60 else '; one to two minutes sound better'})")
    else: say(f'  (To clone your voice here: put sample recordings into {place}, one to two minutes together, and start this again. Cloning needs their Starter plan or higher)')
    if not L and long < LEAST: raise No('there is no voice in this account yet')
    for i, v in enumerate(L, 1): say(f"  {i}. {v['name']}{' (your own voice)' if v in own else ''}")
    c = choose('\nNumber of the voice: ').strip()
    if not c.isdigit() or not (0 if long >= LEAST else 1) <= int(c) <= len(L): raise No('there is no such number')
    if c == '0':
        if choose('\nIs this your own voice, or has this person clearly allowed it? The recordings are sent to ElevenLabs. (yes/no): ').strip().lower() not in ('yes', 'y'): raise No('nothing was sent')
        say('One moment, ElevenLabs makes the voice...'); v = clone(k, R, f"{C.ME.get('name') or 'My'} voice"[:60])
        if v['check']: say('ElevenLabs wants you to confirm this voice first: log in at elevenlabs.io, Voices, and follow the steps there.')
    else: v = L[int(c)-1]
    say('\nWhich model?'); [say(f'  {x}. {m}, {d}') for x, (m, d) in MODELS.items()]; m = MODELS.get(choose('\nNumber of the model (Enter = 1): ').strip() or '1')
    if not m: raise No('there is no such number')
    subprocess.run(['security', 'add-generic-password', '-U', '-a', C.KEYS, '-s', ITEM, '-w', k], check=True, capture_output=True)
    try: d = json.loads(INFO.read_text())
    except (OSError, ValueError): d = {}
    d['elevenlabs'] = dict(voice_id=v['voice_id'], voice=v['name'], model=m[0]); INFO.parent.mkdir(exist_ok=True); INFO.write_text(json.dumps(d, indent=1, ensure_ascii=False))
    say(f"\nConnected: {v['name']}. In a minute the website shows it. Turn it on there under Settings, Voice.")


if __name__ == '__main__':
    try:
        a = sys.argv[1:] or sys.exit(__doc__)
        if a[0] == 'connect': connect()
        elif a[0] == 'check': k = key(); print(json.dumps(dict(info(), left=left(k)[0])) if k else sys.exit('NO  not connected'))
        else: speak(pathlib.Path(a[0]))
    except No as e: sys.exit(f'NO  {e}')
