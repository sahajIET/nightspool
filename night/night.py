#!/usr/bin/env python3
"""night.py : one night of the studio. Runs outside the lock, holds the keys, and starts the thinking inside the lock (settings.json). Claude, Codex or Antigravity: studio/engines.py.
  night.py                         the whole night: topics, wait for your choice, reels, upload
  night.py --part topics|make      only one part
  night.py --reels 1               how many reels (as many as the posting plan needs)      --until HH:MM  latest end (80 minutes before the first post)      --date YYYY-MM-DD  day the reels go out
When it starts, when the choice closes and when it must be done comes from the website (cloud.py night). How long each reel took and what it used of Claude's limits is measured and kept (studio/capacity.py).
Nothing here can post or approve. The diary is night/logs/DATE.log."""
import argparse, datetime as dt, fcntl, json, os, pathlib, re, shutil, signal, subprocess, sys, tempfile, threading, time
TOP = pathlib.Path(__file__).resolve().parent.parent; N, ST, H = TOP/'night', TOP/'studio', pathlib.Path.home(); sys.path.insert(0, str(ST)); sys.dont_write_bytecode = True
if '--channel' in sys.argv: os.environ['NIGHTSPOOL_CHANNEL'] = sys.argv[sys.argv.index('--channel')+1]
import config as C, capacity as CAP, engines as EN, studio as S
ENGINE = EN.chosen()                                # who does the thinking tonight
ROOT, LOGS = C.ROOT, C.LOGS; os.chdir(ROOT)          # ROOT: the channel's own brain, reels, outputs and voice. For the first channel that is the studio's folder itself
ap = argparse.ArgumentParser(); ap.add_argument('--part', default='all', choices=['all', 'topics', 'make']); ap.add_argument('--reels', type=int); ap.add_argument('--until'); ap.add_argument('--date'); ap.add_argument('--channel'); ap.add_argument('--model'); ap.add_argument('--effort', default='high')
NOW = dt.datetime.now; log_lock = threading.Lock()
ENV = dict({k: os.environ[k] for k in ('NIGHTSPOOL_STUDIO',) if k in os.environ}, **({'NIGHTSPOOL_CHANNEL': C.ID} if C.ID else {}), HOME=str(H), USER=os.environ.get('USER', H.name), LANG='en_US.UTF-8', PATH=f'{H}/.local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin', TMPDIR=os.environ.get('TMPDIR', '/tmp'), SSL_CERT_FILE='/etc/ssl/cert.pem', PYTHONDONTWRITEBYTECODE='1')
WORK = dict(ENV, **ENGINE.env, NUMBA_CACHE_DIR=str(ROOT/'brain/diary/.numba'))

def log(t):
    with log_lock:
        LOGS.mkdir(parents=True, exist_ok=True); l = f'{NOW():%H:%M:%S}  {t}'; print(l, flush=True)
        with open(LOGS/f'{D}.log', 'a') as f: f.write(l+'\n')
def tool(*a, t=900):                                # our own tools, outside the lock
    r = subprocess.run([sys.executable, *map(str, a)], capture_output=True, text=True, env=ENV, timeout=t); return r.returncode == 0, (r.stdout+r.stderr).strip()
def cloud(*a, t=900): return tool(ST/'cloud.py', *a, t=t)
def say(kind, text, bad=False): log(text); cloud('say', kind, text, *(['--bad'] if bad else []), t=60)
def clock(hm): h, m = map(int, hm.split(':')); return dt.datetime.combine(D, dt.time(h, m))
def plan(day=None):                                 # the night as the owner set it on the website, in this Mac's own time. No answer: the usual night
    ok, o = cloud('night', *([str(day)] if day else []), t=60); here = lambda t: dt.datetime.fromisoformat(t).astimezone().replace(tzinfo=None)
    try: p = json.loads(o) if ok else {}; return dict(day=dt.date.fromisoformat(p['day']), **{k: here(p[k]) for k in ('search', 'start', 'closes', 'ends')}, want=int(p['want']), zone=p['timezone'], voice=(p.get('voice') or {}).get('engine', 'device'))
    except (ValueError, KeyError, TypeError): d = day or (NOW()+dt.timedelta(hours=6)).date(); at = lambda h, m: dt.datetime.combine(d, dt.time(h, m)); return dict(day=d, search=at(0, 30)-dt.timedelta(hours=1), start=at(0, 30), closes=at(1, 15), ends=at(7, 40), want=2, zone='Asia/Kolkata', voice='device')
def obeys(a): return not (a.reels or a.date or a.part != 'all')      # the alarm of every night listens to the switch on the website; a test night that somebody asks for on the Mac does not
def resting():                                      # is the switch "Night run" off, or is everything paused? Without internet the last word counts that studio/pulse.py has heard
    ok, o = cloud('night', t=60)
    try: p = json.loads(o) if ok else None
    except ValueError: p = None
    if isinstance(p, dict) and 'day' in p: return p.get('night') is False or bool(p.get('paused'))
    try: return (LOGS/'.switch').read_text().strip() == 'off'
    except OSError: return False
def off(): return obeys(A) and resting()
def lock_file():                                    # settings.json with the real place of this studio in it: "Documents" is shut, only this folder stays readable
    f = LOGS/'.settings.json'; f.parent.mkdir(parents=True, exist_ok=True); s = json.loads((N/'settings.json').read_text().replace('{STUDIO}', str(TOP))); X = s['sandbox']['filesystem']
    if ROOT != TOP: X['denyWrite'] += [str(TOP/x) for x in ('studio', 'night', 'cloud', 'setup', 'examples', 'templates', 'docs', '.claude', '.agents', '.codex', 'AGENTS.md', 'CLAUDE.md', 'rules.md', '.git', 'studio.json')]
    for o in (C.folder(c) for c in C.CHANNELS if c != C.ID):                       # one channel never writes into another one and never hears its voice. The first one lives at the top, around the others: there only its own things are shut
        X['denyWrite'] += [str(o/x) for x in ('brain', 'reels', 'outputs', 'voice', 'own', 'channel.json')] if o == TOP else [str(o)]; X['denyRead'] += [str(o/x) for x in ('voice', 'brain', 'reels', 'outputs', 'own', 'examples') if x != 'examples' or (ROOT/x).resolve() != (o/x).resolve()]
    if ROOT != TOP and not (ROOT/'examples').exists(): X['denyRead'].append(str(TOP/'examples'))      # they show the look of another channel; open only when the owner had it copied
    f.write_text(json.dumps(s, indent=1)); return f
def lock():                                         # the same lock in the words of tonight's engine, and what its program needs to know
    f = lock_file(); X = json.loads(f.read_text())['sandbox']['filesystem']; own = {str(TOP/p[2:]) if p.startswith('./') else p for p in EN.rules()['fixed']+EN.rules()['shut']}
    return ENGINE.lock(f, dict(root=str(ROOT), shut=[p for p in X['denyRead'] if p not in own], fixed=[p for p in X['denyWrite'] if p.startswith('/') and p not in own]))
def locked(): return ENGINE.locked(lock()[0])       # Claude Code itself refuses to start when this lock cannot be put on (failIfUnavailable)
def doors():                                        # a small locked session tries every door for real (night/lock_test.sh). (doors that are right, forbidden doors that stand open, or None when it could not try)
    f = ROOT/'brain/.lock'; f.unlink(missing_ok=True)
    for _ in range(2):
        l, e = lock()
        try: subprocess.run(ENGINE.session('Run exactly this command once: bash night/lock_test.sh   Then answer: done', l, model=ENGINE.small, effort=None, turns=4, tools='Bash'), stdin=subprocess.DEVNULL, capture_output=True, env=dict(WORK, **e), cwd=ROOT, timeout=240)
        except subprocess.TimeoutExpired: pass
        L = f.read_text().splitlines() if f.exists() else []
        if L and L[-1] == 'end': f.unlink(); return sum(l.startswith('ok') for l in L), [l[6:].split(':')[0] for l in L if l.startswith('WRONG') and 'should be shut' in l]
    return None
def meters(new=None):                               # per reel: minutes of work and percent of each limit, without the waiting. Kept in a file, because a reel can take two nights
    f = LOGS/'.meter.json'
    if new is not None: f.parent.mkdir(exist_ok=True); f.write_text(json.dumps(new))
    try: return json.loads(f.read_text())
    except (OSError, ValueError): return {}
def meter(n, minutes, before, after):
    M = meters(); m = M.setdefault(n, dict(minutes=0, five=0, week=0)); m['minutes'] += minutes; u = CAP.used(before, after)
    for k in ('five', 'week'): m[k] = None if m[k] is None or u[k] is None else m[k]+u[k]
    meters(M)
def pause(after):                                   # seconds until the used-up limit begins anew; 20 minutes when Claude does not say
    back = [dt.datetime.fromisoformat(x['resets']).astimezone().replace(tzinfo=None) for x in (after or {}).values() if x['used'] >= 99 and x['resets']]
    return min(max(60, (max(back)-NOW()).total_seconds()+60), 6*3600) if back else 1200

# ---------------------------------------------------------------- the sound booth: speak.py and assemble.py for one reel, in their own small lock (they need the graphics chip, no internet)
def note_ok(n):
    r = ROOT/'reels'/n; J = json.loads((r/'script.json').read_text()); refs = {p.stem for p in (ROOT/'voice/final').glob('*.wav')}; q = J['passages']
    if n not in S.load('reels') or S.load('reels')[n].get('old'): return 'unknown or finished reel'
    if any(p.is_symlink() for p in (r, r/'audio', r/'audio/takes', *(r/'audio').glob('*'), *(r/'audio').glob('takes/*'))): return 'links are not allowed in the audio folder'
    if not all(re.fullmatch(r'\w{1,4}', str(p['id'])) and p.get('ref', 'calm') in refs and len(p.get('seeds', [1])) <= 8 and all(isinstance(x, int) for x in p.get('seeds', [1])) for p in q): return 'a passage has a strange id, voice or number of takes'
    if sum(len(s.get('spoken', s['text']).split()) for s in J['segments']) > 260: return 'the script is far too long'
    return ''
def small_lock(folder):
    w = ' '.join(f'(subpath "{p}")' for p in (folder.resolve(), pathlib.Path(tempfile.gettempdir()).resolve(), pathlib.Path(tempfile.gettempdir()).resolve().parent/'C')); k = ' '.join(f'(subpath "{H/p}")' for p in ('Library/Keychains', '.ssh', '.config', '.supabase', 'Library/Preferences/.wrangler'))
    return f'(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* {w} (literal "/dev/null") (literal "/dev/tty"))(deny file-read* {k})(deny mach-lookup (global-name "com.apple.SecurityServer") (global-name "com.apple.securityd.xpc"))(deny process-exec (literal "/usr/bin/security"))'
def booth(n):
    A = ROOT/'reels'/n/'audio'; ask = A/'voice.ask'
    if not ask.exists(): return
    try: why = note_ok(n)
    except Exception as e: why = f'the script cannot be read: {e}'
    ask.unlink(missing_ok=True); out = ''
    if not why:
        log(f'voice booth: {n}'); t0 = time.time(); (A/'takes').mkdir(exist_ok=True); eleven = P['voice'] == 'elevenlabs'
        for env, f in (('media', 'elevenlabs.py') if eleven else ('voice2', 'speak.py'), ('media', 'assemble.py')):      # ElevenLabs needs the internet and its key, so only that one tool runs outside the small lock. It sends the spoken lines and nothing else
            try: r = subprocess.run([*([] if f == 'elevenlabs.py' else ['sandbox-exec', '-p', small_lock(A)]), C.py(env), str(ST/f), f'reels/{n}'], capture_output=True, text=True, env=dict(ENV, HF_HUB_OFFLINE='1', NUMBA_CACHE_DIR=str(pathlib.Path(tempfile.gettempdir()).resolve()/'nightspool-numba')), timeout=2400 if f == 'speak.py' else 700); out += '\n'.join(l for l in (r.stdout+r.stderr).splitlines() if 'transformers' not in l)[-6000:]+'\n'; why = '' if r.returncode == 0 else f'{f} stopped'
            except subprocess.TimeoutExpired: why = f'{f} needed too long'
            if why: break
        log(f'voice booth: {why or "done"}, {(time.time()-t0)/60:.0f} min')
    q = A/'voice.tmp'; q.write_text(json.dumps(dict(ok=not why, why=why, log=out))); q.replace(A/'voice.answer')

# ---------------------------------------------------------------- the drawing room: films from web pages and from other skills, in a small lock of their own. Programs in it may talk to each other on this Mac, never to the internet
def draw_lock(reel):
    """What a film needs and nothing more: reads the tools and this reel, writes only into this reel and its outputs, no internet, no keys, no private folders."""
    q = lambda *p: ' '.join(f'(subpath "{x}")' for x in p); T = pathlib.Path(tempfile.gettempdir()).resolve(); full = lambda p: str(H/p[2:]) if p.startswith('~/') else p
    shut = [full(p) for p in EN.rules()['shut'] if full(p) not in map(str, TOP.parents)]+[str(p) for p in TOP.parents if p.parent == H]; own = [reel.resolve(), (ROOT/'outputs'/reel.name).resolve()]
    inside = [str(C.folder(c)/x) for c in C.CHANNELS for x in ('voice', 'brain', 'reels', 'outputs', 'own') if (c, x) != (C.ID, 'own')]+[str(C.folder(c)/'examples') for c in C.CHANNELS if c != C.ID]+[str(TOP/x) for x in ('.git', 'cloud', 'night')]
    return ('(version 1)(allow default)(deny network*)(allow network-bind (local ip "localhost:*"))(allow network-inbound (local ip "localhost:*"))(allow network-outbound (remote ip "localhost:*"))'
            f'(allow network* (local unix-socket {q(T)}))(allow network-outbound (remote unix-socket {q(T)}))(deny file-write*)(allow file-write* {q(*own, T, T.parent/"C", T.parent/"X")} (literal "/dev/null") (literal "/dev/tty") (literal "/dev/dtracehelper"))'
            f'(deny file-read* {q(*shut)})(allow file-read* {q(TOP, H/"Library/Fonts")})(deny file-read* {q(*inside)})(allow file-read* {q(*own)})(allow file-read-metadata)(deny file-read-metadata {q(H/"Library/Keychains", H/".ssh")})'
            '(deny mach-lookup (global-name "com.apple.SecurityServer") (global-name "com.apple.securityd.xpc"))(deny process-exec (literal "/usr/bin/security") (literal "/usr/bin/open") (literal "/usr/bin/osascript"))')
def drawing(n, until=None):
    r = ROOT/'reels'/n; ask = r/'work/draw.ask'
    if not ask.exists(): return
    t0, why, out = time.time(), '', ''
    try:
        a = json.loads(ask.read_text()); import draw as DR; a = DR.clean([str(x) for x in a][:20])
        if n not in S.load('reels') or S.load('reels')[n].get('old'): why = 'unknown or finished reel'
        elif any(p.is_symlink() for d in (r, r/'work', r/'film', r/'assets') if d.is_dir() for p in (d, *d.rglob('*'))): why = 'links are not allowed in the folder of a reel'
    except (Exception, SystemExit) as e: why = f'the note cannot be read: {str(e)[:200]}'
    ask.unlink(missing_ok=True)
    if not why:
        (ROOT/'outputs'/n).mkdir(parents=True, exist_ok=True); left = min(5000, max(120, (until-NOW()).total_seconds())) if until else 5000
        try: p = subprocess.run(['sandbox-exec', '-p', draw_lock(r), sys.executable, str(ST/'draw.py'), str(r), *a], stdin=subprocess.DEVNULL, capture_output=True, text=True, env=dict(ENV, DRAWING_ROOM='1'), cwd=ROOT, timeout=left, start_new_session=True); out = (p.stdout+p.stderr)[-6000:]; why = '' if p.returncode == 0 else 'the film could not be drawn'
        except subprocess.TimeoutExpired: why = 'drawing needed too long'
    log(f"drawing room: {n}, {' '.join(a[:1]) if not why or out else ''} {why or 'done'}, {time.time()-t0:.0f} s"); q = r/'work/draw.new'; q.write_text(json.dumps(dict(ok=not why, why=why, log=out))); q.replace(r/'work/draw.answer')
def room_doors():
    """Tries the drawing room for real before a night that needs it. Returns the doors that are wrong."""
    r = ROOT/'reels/.room'; shutil.rmtree(r, ignore_errors=True); (r/'work').mkdir(parents=True); L = ['sandbox-exec', '-p', draw_lock(r)]; bad = []
    def t(want, what, *c): got = subprocess.run([*L, *map(str, c)], capture_output=True, stdin=subprocess.DEVNULL, env=ENV, cwd=ROOT, timeout=40).returncode == 0; got == want or bad.append(what)
    t(True, 'write into the reel', 'touch', r/'work/a'); t(True, 'talk inside the Mac', sys.executable, '-c', 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); s.listen(); c=socket.create_connection(s.getsockname(),3)'); t(True, 'read the tools', 'head', '-c', 1, ST/'draw.py')
    for u in ('https://example.com', 'https://commons.wikimedia.org', C.URL or 'https://github.com'): t(False, 'the internet: '+u, 'curl', '-s', '-m', 6, u)
    for p in ('Desktop', 'Documents', 'Downloads', 'Pictures', 'Library/Messages', 'Library/Keychains', '.ssh', '.config', '.claude/projects', '.codex'): (H/p).exists() and t(False, 'look into ~/'+p, 'ls', H/p)
    t(False, 'the voice', 'ls', ROOT/'voice'); t(False, 'the brain', 'ls', ROOT/'brain'); t(False, 'write into the tools', 'touch', ST/'.t'); t(False, 'write into the brain', 'touch', ROOT/'brain/.t'); t(False, 'write at home', 'touch', H/'.room_t'); t(False, 'the keys', 'security', 'find-generic-password', '-a', C.KEYS, '-s', C.item('supabase-key'), '-w')
    shutil.rmtree(r, ignore_errors=True); return bad

# ---------------------------------------------------------------- the thinking, inside the lock
def session(name, prompt, until, n=None, turns=400, model=None, effort=None):
    k = 0
    while NOW() < until-dt.timedelta(minutes=4):
        k += 1; f = LOGS/f'{D}-{name}-{k}.json'; before = CAP.usage(); log(f'{ENGINE.name} starts: {name}, try {k}, until {until:%H:%M}'); t0 = time.time(); l, more = lock(); last = f.with_suffix('.txt')
        with open(f, 'w') as o, open(f.with_suffix('.err'), 'w') as e:
            p = subprocess.Popen(ENGINE.session(prompt, l, model=model or A.model, effort=effort or A.effort, turns=turns, out=last), stdin=subprocess.DEVNULL, stdout=o, stderr=e, env=dict(WORK, **more), start_new_session=True)
            while p.poll() is None:
                if n: booth(n); drawing(n, until)
                if NOW() > until: log(f'time is over, {ENGINE.name} is asked to stop'); os.killpg(p.pid, signal.SIGTERM); time.sleep(10); p.poll() is None and os.killpg(p.pid, signal.SIGKILL)
                time.sleep(3)
        d = ENGINE.read(f.read_text(), last); log(f"{ENGINE.name} stopped: {name}, {(time.time()-t0)/60:.0f} min, {d['turns']} turns, {d['written']/1000:.0f}k written, {d['refused']} refused{' | '+d['text'][:160] if not d['ok'] else ''}")
        after = CAP.usage(); meter(name, (time.time()-t0)/60, before, after)
        if d['limit']:
            w = pause(after); say('night', f"{ENGINE.name}'s limit is used up, going on at {f'{NOW()+dt.timedelta(seconds=w):%-I:%M %p}'.lower()}", True); time.sleep(w); k -= 1; continue
        return d['ok']
    return False
def tidy(): ok, o = tool(ST/'studio.py', 'clean', '--yes'); o = o.splitlines()[-1] if o else ''; (not ok or 'nothing' not in o) and say('night', o[:300], not ok)      # working files of today and yesterday stay (rule K5)
def fill(name, **k): return re.sub(r'\{([A-Z]+)\}', lambda m: str(k.get(m[1], C.ME.get(m[1].lower(), m[0]))), (N/f'{name}.md').read_text())

# ---------------------------------------------------------------- part 0: what our own numbers say (studio/learn.py)
def learn():
    """New numbers close experiments by themselves. Only when there is something new to think about, one short session looks for the next experiment."""
    ok, o = cloud('pull', t=180); ok2, o2 = tool(ST/'learn.py', 'curves', t=180); ok3, o3 = tool(ST/'learn.py', 'update', t=120); news = [l for l in o3.splitlines() if re.match(r'(Kept|Dropped|In doubt)', l)]; [say('night', l[:300]) for l in news]
    if not ok3: return log(f'learning: {o3[-200:]}')
    if tool(ST/'learn.py', 'due')[1] == 'YES':
        f = ROOT/f'brain/diary/{D}/experiment.json'; f.parent.mkdir(parents=True, exist_ok=True); f.unlink(missing_ok=True); until = NOW()+dt.timedelta(minutes=16); session('learn', fill('learn', DATE=D, UNTIL=f'{until:%H:%M}'), until, turns=40, model='sonnet' if ENGINE.id == 'claude' else None)
        ok, o = tool(ST/'learn.py', 'propose', f) if f.exists() else (False, 'no proposal was written'); say('night', o.splitlines()[-1][:300] if ok else f'no new experiment tonight: {o[-200:]}', not ok)
    ok, o = cloud('brain', t=120); ok or log(f'the brain was not sent: {o[-160:]}')

# ---------------------------------------------------------------- part 1: topics
def clean_topics(T):
    ok = [dict(question=str(t['question'])[:140], surprise=str(t.get('surprise', ''))[:300], risk=str(t.get('risk', ''))[:200], source=t['source'] if re.match(r'https?://\S+$', str(t.get('source', ''))) else '', tag=str(t['tag'])[:40] if re.match(r'(For|Trending:) \S', str(t.get('tag', ''))) else '', score=max(0, min(100, int(t['score'])))) for t in T if t.get('question')]; seen = set()
    return [t for t in ok if not (t['question'].lower() in seen or seen.add(t['question'].lower()))][:COUNT]
def topics():
    if not room(): return say('night', 'enough reels are planned, no new topics tonight')
    cloud('forward', D, t=60)
    if len(chosen()) >= P['want']: return say('night', 'the topics for tonight are chosen already, so nothing is searched')      # from the saved ones, on the website. It saves Claude's limit
    ok, o = cloud('saved', t=60); kept = json.loads(o) if ok and o.startswith('[') else []
    f = ROOT/f'brain/diary/{D}/topics.json'; f.parent.mkdir(parents=True, exist_ok=True); until = max(P['start']-dt.timedelta(minutes=4), NOW()+dt.timedelta(minutes=25)); T = []
    if not f.exists(): session('topics', fill('topics', DATE=D, DAY=goes_out(), ZONE=P['zone'], COUNT=COUNT, SAVED='; '.join(' '.join(str(q).split())[:140] for q in kept[:50]) or 'none', UNTIL=f'{until:%H:%M}'), until, turns=60)
    try: T = clean_topics(json.loads(f.read_text()))
    except Exception as e: log(f'no usable topics: {e}')
    ok, o = cloud('carry', D, t=120); T = clean_topics([dict(t, surprise='Your choice from last time. '+t['surprise'].replace('Your choice from last time. ', '')) for t in (json.loads(o) if ok else [])]+T)      # chosen by the owner, but not made yet
    if len(T) < COUNT: T = clean_topics(T+[dict(question=t['text'], surprise=t['why'], score=t['score'] or 50) for t in sorted(S.load('topics').get('topics', []), key=lambda t: -(t['score'] or 0)) if t['state'] == 'open']); log('filled up from the topic list')
    if not T: return say('night', 'no topics tonight', True)
    g = LOGS/f'{D}-topics.json'; g.parent.mkdir(parents=True, exist_ok=True); g.write_text(json.dumps(T, ensure_ascii=False)); ok, o = cloud('topics', g, '--on', D); [tool(ST/'studio.py', 'topic', 'add', t['question'], '--score', t['score'], '--why', t['surprise']) for t in T]; say('night', f'{len(T)} topics are ready' if ok else f'topics could not be sent: {o[-200:]}', not ok)

# ---------------------------------------------------------------- part 2: reels
def chosen(): ok, o = cloud('chosen', D, t=120); return sorted(json.loads(o), key=lambda c: not c.get('chosen_by')) if ok else []      # the owner's own choice comes first
def wait_for_choice():                              # all chosen and 10 minutes old, or the choice has closed and the clock has filled the places
    while NOW() < P['closes']+dt.timedelta(minutes=6):
        if off(): return []
        C = chosen()
        if len(C) >= P['want'] and all(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(c['chosen_at']) > dt.timedelta(minutes=10) for c in C): break
        time.sleep(60)
    return chosen()
def goes_out():                                     # the day a reel made tonight is really seen: the next free time in the calendar
    ok, o = cloud('free', D, t=60); return o if ok and re.match(r'20\d\d-\d\d-\d\d \d\d:\d\d', o) else str(D)
def room(): ok, o = cloud('room', t=60); return int(o) if ok and o.isdigit() else 99      # places left before enough reels are planned; if nobody knows, the night works as usual
def finished(n): return tool(ST/'studio.py', 'ready', n)[0]
def links(n): return [p for d in (ROOT/'outputs'/n, ROOT/'reels'/n) for p in (d, *d.glob('*'))  if p.is_symlink()]
def produce(n, brief, until, topic=None):
    b = ROOT/f'brain/diary/{D}'; b.mkdir(parents=True, exist_ok=True); stop, note = b/f'{n}.stop', b/f'{n}.note'
    for k in range(3):
        if NOW() > until-dt.timedelta(minutes=10) or shutil.disk_usage(ROOT).free < 4e9: break
        session(n, fill('make', REEL=n, DATE=D, BRIEF=brief, UNTIL=f'{until-dt.timedelta(minutes=8):%H:%M}'), until, n)
        if finished(n) or stop.exists(): break
    if stop.exists(): say('night', f'{n} was stopped: {stop.read_text().strip()[:300]}', True); topic and cloud('topic', topic, 'dropped'); return False
    if not finished(n): say('night', f'{n} is not finished, it goes on next night', True); return False
    if links(n): say('night', f'{n} was not uploaded: it contains links to other places', True); return False
    f = b/f'{n}.day'; day = f.read_text().strip() if f.exists() else ''; day = ['--for-day', day] if re.fullmatch(r'20\d\d-[01]\d-[0-3]\d', day) else []
    M = meters(); m = M.pop(n, None); meters(M)
    if m and topic: CAP.add(dict(slug=n, date=str(D), minutes=round(m['minutes']), five=m['five'], week=m['week'], how='measured'))      # only whole reels teach something: a repair has no topic
    ok, o = cloud('push', n, '--on', D, *day, '--note', note.read_text().strip()[:200] if note.exists() else '', t=2400); say('night', f'{n} is on the website' if ok else f'{n} could not be uploaded: {o[-200:]}', not ok)
    if ok and topic: cloud('topic', topic, 'made')
    return ok
def make():
    end = clock(A.until) if A.until else P['ends']; end = end if end > NOW() else NOW()+dt.timedelta(hours=5); one = CAP.one_reel(CAP.load()['reels']); log(cloud('pull')[1]); R = S.load('reels'); todo = []
    for n, r in R.items():
        ap = r.get('approved') or {}
        if r.get('old') or r.get('posted'): continue
        if ap.get('answer') == 'change' and ap.get('of') == S.film(n): todo.append((n, f'This reel is finished, but the owner asked for a change: "{ap["words"]}". Write that into `brain/rules.md` words first if it is a rule for every reel (the files with rules are locked at night: put it into `brain/diary/{D}/notes.md`). Change only what they asked, and check again what the change touches.', None))
        elif r.get('night') and not ap and S.missing(n, r): todo.append((n, 'This reel was started on an earlier night. Finish it.', r['night'].get('topic')))
    left = min(max(0, (A.reels or P['want'])-len(todo)), room()); C = wait_for_choice() if left else []
    if off(): say('night', 'the night run was switched off on the website, so nothing is made'); todo, left, C = [], 0, []
    else: say('night', f'making {min(left, len(C))+len(todo)} reels: '+', '.join([t[0] for t in todo]+[c['question'] for c in C[:left]]))
    total = len(todo)+min(left, len(C))
    for i in range(total):
        if i and off(): say('night', 'the night run was switched off on the website, so no further reel is begun'); break
        until = min(end, NOW()+max((end-NOW())/(total-i), dt.timedelta(minutes=1.3*one['slow'] if one else 0)))      # a fair part of the night, but never less than a reel has really needed
        if i < len(todo): produce(todo[i][0], todo[i][1], until, todo[i][2]); continue
        C = [c for c in chosen() if c['state'] == 'chosen']                     # asked again before each reel: the owner may have changed their mind meanwhile
        if not C: break
        c = C[0]; cloud('topic', c['id'], 'making'); slug = '-'.join(w for w in re.findall(r'[a-z0-9]+', c['question'].lower()) if w not in 'why do does did is are was were we the a an of in on at to and what where who how come comes from'.split())[:28].strip('-') or 'reel'
        ok, n = tool(ST/'studio.py', 'new', slug, c['question'], '--date', D)
        if not ok: say('night', f'could not start {slug}: {n}', True); continue
        R = S.load('reels'); R[n]['night'] = dict(topic=c['id'], date=str(D)); S.save('reels', R); tool(ST/'studio.py', 'topic', 'use', c['question'])
        produce(n, f"Topic, chosen by the owner: {c['question']}\nThe surprise: {c['surprise']}\nWeakest point: {c['risk']}\nFirst source: {c['source']}\nIt goes out on {goes_out()}, {P['zone']} time.", until, c['id'])
    ok, o = cloud('songs', t=420); log(o) if ok else say('night', f'no song suggestions tonight: {o[-200:]}', True)      # quiet while the switch on the website is off
    for c in chosen():                                                          # no place tonight: the clock's pick goes back, the owner's own pick is offered first tomorrow
        if c['state'] == 'chosen': (say('night', f"first on tomorrow's list: {c['question']}") if c.get('chosen_by') else cloud('topic', c['id'], 'offered'))

if __name__ == '__main__':
    A = ap.parse_args(); P = plan(A.date); D = P['day']; COUNT = max(5, P['want']+3); (N/'logs').mkdir(exist_ok=True)
    if off(): log('the night run is switched off on the website, or everything is paused: nothing is made tonight'); sys.exit(0)
    L = open(N/'logs/.running', 'a+'); told = False      # this Mac can make reels for one channel at a time; the others wait for their turn
    while True:
        try: fcntl.flock(L, fcntl.LOCK_EX | fcntl.LOCK_NB); break
        except OSError:
            L.seek(0)
            if L.read().strip() in ('', C.ID): sys.exit('a night is already running')
            if NOW() > P['ends']-dt.timedelta(hours=1): say('night', 'another channel needed the whole night', True); sys.exit(1)
            if not told: say('night', 'another channel is being made first, this one waits for its turn'); told = True
            time.sleep(60)
    L.seek(0); L.truncate(); L.write(C.ID); L.flush()
    subprocess.Popen(['caffeinate', '-i', '-s', '-w', str(os.getpid())]); threading.Thread(target=lambda: [(cloud('say', 'mac', 'the Mac is awake', t=60), time.sleep(1500)) for _ in iter(int, 1)], daemon=True).start()
    if not locked(): say('lock', 'the Mac lock is not complete, so nothing was started', True); sys.exit(1)
    T = doors()
    if T and T[1]: say('lock', f"the Mac lock has an open door, so nothing was started: {', '.join(T[1])[:300]}", True); sys.exit(1)
    if not T and ENGINE.id != 'claude': say('lock', f'the doors of the lock could not be tried with {ENGINE.name}, so nothing was started. Is it signed in?', True); sys.exit(1)      # only Claude Code promises to stop by itself when its lock is missing
    say('lock', f'the Mac lock is on: {T[0]} doors checked' if T else 'the Mac lock is on: the doors could not be tried one by one, Claude Code itself holds them shut')
    import style; Y = style.mine() or {}
    if Y.get('maker', 'scene') != 'scene':          # this channel draws its films in the drawing room: that lock is tried too
        W = room_doors(); say('lock', f"the drawing room is not tight, so nothing was started: {', '.join(W)[:300]}" if W else 'the drawing room is locked too', bool(W))
        if W: sys.exit(1)
    try: say('night', f'night for {D} begins, {shutil.disk_usage(ROOT).free/1e9:.0f} GB free'); tidy(); A.part != 'make' and learn(); A.part != 'make' and topics(); A.part != 'topics' and make(); say('night', 'the night is over')
    except Exception as e: say('night', f'the night stopped: {type(e).__name__} {str(e)[:200]}', True); raise
