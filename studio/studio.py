#!/usr/bin/env python3
"""studio.py : the studio's memory and its locks. Everything is kept in brain/reels.json and brain/topics.json.

  status                                   every reel, what is done, what is missing, spare reels, free space
  new SLUG "TITLE" [--date YYYY-MM-DD]     start a reel folder with the next number
  look REEL "TYPE" "COLOURS" "IDEA"        register its look; refused if it repeats a reel the owner did not like
  step REEL NAME ["note"]                  mark a step done: research script facts viewer vision footage voice picture gate package final
  ready REEL                               may it be shown to the owner as finished? lists what is missing
  approve REEL yes|change|skip "WORDS"     the owner's own answer, in the owner's own words
  accept REEL "WORDS"                      the owner accepts the film with its small remaining points
  like REEL                                people or the owner liked it: its style may come back
  canpost REEL                             YES only if the owner approved exactly this file
  posted REEL instagram|youtube URL [--at ISO]
  numbers [REEL PLATFORM views=.. watch=.. sends=.. saves=.. follows=.. skip=.. [--at ISO]]
  topic add "TEXT" [--score N] [--why ..] | list | use "TEXT" | drop "TEXT"
  clean [REEL] [--yes]                     heavy working files of reels made before yesterday, on the website and approved; shows them first"""
import datetime as dt, hashlib, json, os, pathlib, re, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config as C, style
ROOT = C.ROOT; B, REELS, OUT = ROOT/'brain', ROOT/'reels', ROOT/'outputs'
STEPS = ['research', 'script', 'facts', 'viewer', 'vision', 'footage', 'voice', 'picture', 'gate', 'package', 'final']; CHECKS = ('facts', 'viewer', 'vision', 'final')
KINDS = ('world', 'space', 'build', 'data', 'clip', 'photo'); PLAIN = ('clip', 'photo')      # how a shot is made; the last two only play or zoom. Which ways of building a film a channel has, its brain/style.json says (style.py)
NEEDS = {'script': ['research'], 'facts': ['script'], 'viewer': ['script'], 'vision': ['script'], 'footage': ['vision'], 'voice': ['facts', 'viewer', 'vision'], 'picture': ['footage', 'voice'], 'gate': ['picture'], 'package': ['script'], 'final': ['gate', 'package']}
FILES = ['.mp4', '_cover.jpg', '_cover_b.jpg', '_cover_c.jpg', '_caption.txt', '_youtube.txt', '_credits.md']; MAXMB = json.loads((pathlib.Path(__file__).parent/'size.json').read_text())['to']
TOOLS = r'\b(claude|anthropic|chatgpt|openai|voxcpm|voicestudio|elevenlabs|omnivoice|hyperframes|remotion|skia|whisper|ai[- ]generated|ai[- ](?:voice|video|made)|made with ai|cloned voice|voice clone|text[- ]to[- ]speech)\b'
def die(m): sys.exit('NO  '+m)
def load(n): p = B/f'{n}.json'; return json.loads(p.read_text()) if p.exists() else {}
def save(n, d): B.mkdir(exist_ok=True); p = B/f'{n}.json'; q = p.with_suffix('.tmp'); q.write_text(json.dumps(d, indent=1, ensure_ascii=False)); q.replace(p)
now = lambda: dt.datetime.now().isoformat(timespec='minutes')
def opt(a, k, d=None):
    if k not in a: return d
    i = a.index(k); v = a[i+1]; del a[i:i+2]; return v
def reel(R, n): return n if n in R else die(f'no reel called {n}; known: {", ".join(R) or "none"}')
def words(n):                                       # what is said and shown as text, not its timing
    p = REELS/n/'script.json'
    if not p.exists(): return ''
    return hashlib.sha1(json.dumps([[s.get('text'), s.get('caption')] for s in json.loads(p.read_text())['segments']]).encode()).hexdigest()[:12]
def film(n): p = OUT/n/f'{n}.mp4'; return hashlib.sha1(p.read_bytes()).hexdigest()[:12] if p.exists() else ''
def verdict(n, k): p = REELS/n/f'checks/{k}.md'; m = re.search(r'VERDICT:\s*(\w+)', p.read_text()) if p.exists() else None; return m.group(1).upper() if m else ''
STOPPERS = ('Built, not played', 'Pictures that explain', 'Format', 'Audio and video end together', 'No black screen', 'Voice matches script', 'Voice over background', 'Your own voice', 'No metadata notes', 'File size')      # these hold a reel back, whatever the score
def early(n):                                       # what the script alone can tell, before anything costs time
    W = lambda f: [re.sub(r"[^a-z' ]", '', x['text'].lower()).split() for x in json.loads(f.read_text())['segments']]; four = lambda q: {' '.join(l[k:k+4]) for l in q for k in range(len(l)-3)}; me = REELS/n/'script.json'; q = W(me); E = []
    c = sum(len(x['text'].replace('-', ' ').split()) for x in json.loads(me.read_text())['segments'])
    Z = style.limits()
    if c > Z['words']: E.append(f'{c} words, cut to {Z["words"]} or fewer')
    if Z['goodbye'] and (Z['goodbye'].lower() not in q[-1] or len(q[-1]) < 5): E.append(f'the last line needs a full sentence with "{Z["goodbye"]}"')
    for f in REELS.glob('*/script.json'):
        if f.parent.name != n: o = W(f); E += [f'same first words as {f.parent.name}']*(q[0][:3] == o[0][:3])+[f'"{x}" was already said in {f.parent.name}' for x in sorted(four(q) & four(o))[:2]]
    return E
def plain(n):                                       # what is wrong with the plan of the picture (reels/REEL/vision.json), before anything is made
    f = REELS/n/'vision.json'
    if not f.exists(): return ['no vision.json yet: the plan of the picture (make-reel)']
    Y = style.mine()
    if not Y: return [style.NONE]
    j = json.loads(f.read_text()); long = lambda v, k: len(str(v or '').split()) >= k; E = [f'"{k}" is missing or too short' for k in ('world', 'camera', 'thread', 'light', 'sound') if not long(j.get(k), 5)]
    L = {s['id']: len(s['text'].split()) for s in json.loads((REELS/n/'script.json').read_text())['segments']}; S = j.get('shots') or []; got = {i for s in S for i in s.get('lines', [])}
    if set(L)-got: E.append(f'no picture for line {", ".join(map(str, sorted(set(L)-got)))}')
    E += [f'shot {i+1}: kind must be one of {", ".join(KINDS)}, with "seen" (what the viewer sees) and "move" (what moves, and how)' for i, s in enumerate(S) if s.get('kind') not in KINDS or not long(s.get('seen'), 5) or not long(s.get('move'), 2)]
    if j.get('way') not in Y['ways']: E.append(f'"way" must be one of the ways of this channel: {", ".join(Y["ways"])} (brain/style.json)')
    w = lambda s: sum(L.get(i, 0)/max(1, sum(i in t.get('lines', []) for t in S)) for i in s.get('lines', [])); share = sum(w(s) for s in S if s.get('kind') in PLAIN)/max(1, sum(L.values()))
    made = sum(w(s) for s in S if not long(s.get('real'), 2))/max(1, sum(L.values()))
    if made > 1-Y['real']+.001: E.append(f'{made:.0%} of the film has no real photo, film or measurement in it ("real"); at most {1-Y["real"]:.0%} in this channel')
    most = Y['plain_in'].get(j.get('way'), Y['plain'])
    if share > most: E.append(f'{share:.0%} of the film only plays or zooms; at most {most:.0%} in this channel')
    if sum(long(s.get('shows'), 4) and s.get('kind') not in PLAIN for s in S) < Y['shows']: E.append(f'fewer than {Y["shows"]} shots where the picture itself shows the fact ("shows")')
    M = [str(s.get('move')).strip().lower() for s in S]; E += [f'the same move {M.count(m)} times: {m}' for m in sorted(set(M)) if M.count(m) > 2]
    return E
def missing(n, r):
    if r.get('brought'):                             # the owner made this film: only what the apps need is checked (bring.py), never its style
        p = OUT/n/f'{n}.mp4'; return [f'file missing: outputs/{n}/{n}{f}' for f in FILES if not (OUT/n/f'{n}{f}').exists()]+([f'film is {p.stat().st_size/1e6:.0f} MB, the limit is {MAXMB} MB'] if p.exists() and p.stat().st_size > MAXMB*1e6 else [])
    M = [f'step not done: {s}' for s in STEPS if s not in r['steps'] and not (s == 'vision' and (r.get('started') or '9') < '2026-12-27')]
    for k in ('facts', 'viewer'):
        if k in r['steps'] and r['steps'][k].get('of') != words(n): M.append(f'script changed after the {k} check: check it again')
    if 'final' in r['steps'] and r['steps']['final'].get('of') != film(n): M.append('film changed after the final check: check it again')
    fine = (r.get('accepted') or {}).get('of') == film(n) != ''      # the owner took this film as it is
    M += [f'check says {verdict(n, k) or "nothing"}: {k}' for k in CHECKS if k in r['steps'] and verdict(n, k) != 'PASS' and not (fine and k == 'final')]
    M += [f'file missing: outputs/{n}/{n}{f}' for f in FILES if not (OUT/n/f'{n}{f}').exists()]; g = REELS/n/'work/gate.json'
    if g.exists(): G = json.loads(g.read_text()); bad = [c['check'] for c in G if not c['ok']]; M += [f'machine check failed: {b}' for b in bad if b in STOPPERS or 1-len(bad)/len(G) < .95]
    else: M.append('no machine checks yet (gate.py)')
    p = OUT/n/f'{n}.mp4'
    if p.exists() and p.stat().st_size > MAXMB*1e6: M.append(f'film is {p.stat().st_size/1e6:.0f} MB, the limit is {MAXMB} MB')
    for f in ('_caption.txt', '_youtube.txt', '_credits.md'):
        t = re.search(TOOLS, (OUT/n/f'{n}{f}').read_text(), re.I) if (OUT/n/f'{n}{f}').exists() else None
        if t: M.append(f'"{t.group(0)}" in {n}{f}: take it out')
    if not r.get('look'): M.append('its look is not registered (studio.py look)')
    return M
def mb(p): return sum(f.stat().st_size for f in (p.rglob('*') if p.is_dir() else [p]) if f.is_file())/1e6

def status(a, R):
    for n, r in R.items():
        if r.get('old'): s = 'finished earlier, do not change'
        else: M = missing(n, r); done = [x for x in STEPS if x in r['steps']]; s = 'READY' if not M else f"{len(done)}/{len(STEPS)} steps, next: {next((x for x in STEPS if x not in r['steps']), M[0])}"
        ap = r.get('approved') or {}; print(f"{n:<24} {s}{' | owner: '+ap['answer'] if ap else ''}{' | posted: '+', '.join(r['posted']) if r.get('posted') else ''}")
    sp = [n for n, r in R.items() if not r.get('posted') and (r.get('spare') or not r.get('old') and not missing(n, r))]
    print(f"\nspare reels: {len(sp)} ({', '.join(sp) or 'none'})\nopen topics: {sum(t['state'] == 'open' for t in load('topics').get('topics', []))}\nfree space: {shutil.disk_usage(ROOT).free/1e9:.0f} GB{'  LOW: clean posted reels first' if shutil.disk_usage(ROOT).free < 6e9 else ''}")
def new(a, R):
    date = opt(a, '--date'); slug, title = a[0], a[1]; k = max([int(p.name[:2]) for p in REELS.glob('[0-9][0-9]-*')]+[0])+1; n = f'{k:02d}-{slug}'
    [(REELS/n/x).mkdir(parents=True, exist_ok=True) for x in ('checks', 'work', 'audio', 'assets/source', 'assets/photos', 'assets/clips')]; R[n] = dict(title=title, date=date, started=now(), steps={}, look=None, approved=None, posted={}, numbers=[]); save('reels', R); print(n)
def look(a, R):
    n = reel(R, a[0]); L = dict(type=a[1], colours=a[2], idea=a[3]); low = lambda x, k: ((R[x].get('look') or {}).get(k) or '').strip().lower(); good = {(k, low(x, k)) for x in R if R[x].get('liked') for k in L}      # what the owner liked once is always free
    for m in [x for x in list(R) if x != n and x < n][-6:]:
        if R[m].get('liked'): continue
        for k, v in L.items():
            if low(m, k) == v.strip().lower() and (k, low(m, k)) not in good: die(f'{m} has the same {k}: {v}')
    R[n]['look'] = L; save('reels', R); print('look registered')
def step(a, R):
    n = reel(R, a[0]); s = a[1]; r = R[n]
    if s not in STEPS: die(f'steps are: {" ".join(STEPS)}')
    m = [x for x in NEEDS.get(s, []) if x not in r['steps']]
    if m: die(f'{s} has to wait for: {", ".join(m)}')
    if s == 'script':
        f = REELS/n/'script.json'; j = json.loads(f.read_text()) if f.exists() else die('no script.json yet'); q = j.get('plan') or {}; bad = [k for k in ('question', 'answer', 'steps', 'surprise', 'send_to', 'cut') if not q.get(k)]+(['steps (2 to 4)'] if q.get('steps') and not 2 <= len(q['steps']) <= 4 else [])
        if bad: die(f'the plan in script.json is missing: {", ".join(bad)}')
        if early(n): die('fix these now, while it costs nothing:\n  - '+'\n  - '.join(early(n)))
        import learn; carried, why = learn.carries(n); why and die(why); r['learn'] = dict(carried, at=now()); (REELS/n/'checks/script.txt').write_text('\n'.join(x.get('caption', x['text']) for x in j['segments'])+'\n')
    if s == 'vision' and plain(n): die('the picture is not planned well enough yet:\n  - '+'\n  - '.join(plain(n)))
    if s == 'voice' and (style.mine() or {}).get('voice') == 'none': pass
    elif s == 'voice' and not r.get('look'): die('register the look first (studio.py look), before the voice is recorded')
    if s == 'voice' and json.loads((REELS/n/'audio/timing.json').read_text() if (REELS/n/'audio/timing.json').exists() else '{}').get('test'): die('audio/timing.json is only a guess (draft.py): record the voice first')
    if s == 'picture' and verdict(n, 'stills') != 'PASS': die('checks/stills.md does not say PASS: let the final checker see the stills before the full film is made')
    if s in CHECKS and verdict(n, s) != 'PASS': die(f'checks/{s}.md says {verdict(n, s) or "nothing yet"}, not PASS')
    r['steps'][s] = dict(at=now(), note=a[2] if len(a) > 2 else '', of=film(n) if s == 'final' else words(n)); save('reels', R); print(f'{n}: {s} done')
def ready(a, R): n = reel(R, a[0]); M = missing(n, R[n]); print(f'{n} is READY to show to the owner') if not M else die(f'{n} is not finished:\n  - '+'\n  - '.join(M))
def approve(a, R):
    n = reel(R, a[0]); r = R[n]
    if a[1] not in ('yes', 'change', 'skip'): die('answer is yes, change or skip')
    if len(a) < 3 or not a[2].strip(): die("needs the owner's own words")
    if a[1] == 'yes' and not r.get('old') and missing(n, r): die('it is not finished, see: ready')
    r['approved'] = dict(answer=a[1], words=a[2], at=now(), of=film(n)); save('reels', R); print(f'{n}: owner said {a[1]}')
def accept(a, R):
    n = reel(R, a[0]); r = R[n]
    if len(a) < 2 or not a[1].strip(): die("needs the owner's own words")
    hard = [c['check'] for c in json.loads((REELS/n/'work/gate.json').read_text()) if not c['ok'] and c['check'] in STOPPERS]
    if hard or verdict(n, 'facts') != 'PASS': die(f'cannot be waved through: {", ".join(hard) or "facts"}')
    r['accepted'] = dict(words=a[1], at=now(), of=film(n)); r['steps']['final'] = dict(at=now(), note='accepted by the owner with small points left', of=film(n)); save('reels', R); print(f'{n}: accepted as it is')
def like(a, R): n = reel(R, a[0]); R[n]['liked'] = True; save('reels', R); print(f'{n}: its style may come back')
def why_not(n, r): ap = r.get('approved') or {}; return 'the owner has not answered' if not ap else f"the owner said {ap['answer']}" if ap['answer'] != 'yes' else 'the film changed after the owner approved it' if ap['of'] != film(n) else ''
def canpost(a, R): n = reel(R, a[0]); w = why_not(n, R[n]); print(f'YES  {n} may be posted') if not w else die(f'{n} may not be posted: {w}')
def posted(a, R):
    at = opt(a, '--at', now()); n = reel(R, a[0]); w = why_not(n, R[n])
    if a[1] not in ('instagram', 'youtube'): die('platform is instagram or youtube')
    if w: die(f'{n} was not cleared for posting: {w}')
    R[n].setdefault('posted', {})[a[1]] = dict(url=a[2], at=at); save('reels', R); print(f'{n}: on {a[1]} since {at}')
def numbers(a, R):
    if not a:
        for n, r in R.items():
            for q in r.get('numbers', []): print(f"{n:<22} {q['on']:<10} {q['age']:>4.0f} h  "+'  '.join(f'{k}={v:g}' for k, v in q['n'].items())+('   too early to judge (wait for 72 h)' if q['age'] < 72 else ''))
        return
    at = opt(a, '--at', now()); n = reel(R, a[0]); p = R[n].get('posted', {}).get(a[1]) or die(f'{n} is not posted on {a[1]}'); d = {k: float(v) for k, v in (x.split('=') for x in a[2:])}
    age = (dt.datetime.fromisoformat(at)-dt.datetime.fromisoformat(p['at'])).total_seconds()/3600; R[n].setdefault('numbers', []).append({'on': a[1], 'at': at, 'age': round(age, 1), 'n': d}); save('reels', R); print(f'{n}: numbers after {age:.0f} h saved')
def topic(a, R):
    score, why = opt(a, '--score'), opt(a, '--why', ''); D = load('topics'); T = D.setdefault('topics', []); f = lambda x: next((t for t in T if t['text'].lower() == x.lower()), None)
    if a[0] == 'list': print('\n'.join(f"{t['score'] or '--':>3}  {t['text']}  ({t['why']})" for t in sorted(T, key=lambda t: -(t['score'] or 0)) if t['state'] == 'open') or 'no open topics'); return
    if a[0] == 'add':
        if f(a[1]): die(f"already on the list ({f(a[1])['state']}): {a[1]}")
        T.append(dict(text=a[1], score=int(score) if score else None, why=why, state='open', added=now()))
    else: t = f(a[1]) or die('not on the list'); t['state'] = {'use': 'used', 'drop': 'dropped'}[a[0]]
    save('topics', D); print('saved')
def holds(n, r):                                    # why the working files of a reel must stay; empty = they can go
    ap, f = r.get('approved') or {}, (r.get('steps') or {}).get('final') or {}
    if r.get('old'): return 'one of the first six, cleaned before'
    if not film(n) or not f: return 'not finished'
    if dt.date.fromisoformat(f['at'][:10]) > dt.date.today()-dt.timedelta(days=2): return 'made today or yesterday'
    if why_not(n, r): return why_not(n, r)
    if 'slot' not in ap and not r.get('posted'): return 'not on the website yet'
    return '' if any('http' in p.read_text() for p in (REELS/n/'footage.md', REELS/n/'credits.md') if p.exists()) else 'its list of footage is missing'
def heavy(n):                                       # downloads, cut clips, voice takes and film parts: all of it can be fetched or made again. Never follows a link out of the folder
    d = REELS/n; X = [*(d/'assets'/x for x in ('source', 'clips', 'space')), *(d/'audio'/x for x in ('takes', 'takes_old')), *(p for p in (d/'work').rglob('*') if p.is_file() and p.stat().st_size > 1e6)]
    return [p for p in X if p.exists() and not p.is_symlink() and p.resolve().is_relative_to(REELS.resolve()/n)]
def clean(a, R):
    go = '--yes' in a; a = [x for x in a if x != '--yes']; got = []
    for n in ([reel(R, a[0])] if a else R):
        w = holds(n, R[n])
        if w and a: die(f'{n} keeps its working files: {w}')
        X = [] if w else heavy(n)
        if not X: continue
        size = sum(mb(x) for x in X); got.append(f'{size:.0f} MB from {n}'); [print(f'{mb(x):7.1f} MB  {x.relative_to(ROOT)}') for x in X if not go]
        if go: [shutil.rmtree(x) if x.is_dir() else x.unlink() for x in X]
    print(('old working files deleted: ' if go else 'can be deleted with --yes: ')+', '.join(got) if got else 'nothing old to delete')
if __name__ == '__main__':
    A = sys.argv[1:]; C = dict(status=status, new=new, look=look, step=step, ready=ready, approve=approve, accept=accept, like=like, canpost=canpost, posted=posted, numbers=numbers, topic=topic, clean=clean)
    if not A or A[0] not in C: sys.exit(__doc__)
    try: C[A[0]](A[1:], load('reels'))
    except IndexError: sys.exit(f'too few words after "{A[0]}"\n\n'+__doc__)
