#!/usr/bin/env python3
"""pulse.py : tells the website, once a minute, that this Mac is awake and what it is doing (night/pulse.sh starts it).
The answer brings the owner's settings: when the night starts (the Mac's alarm is moved to it) and which voice speaks.
  pulse.py            send one heartbeat
  pulse.py --show     only print it
It reads, and it sends one row. It never starts Claude for work, never posts and never approves. No name, address or key is sent."""
import datetime as dt, json, os, pathlib, plistlib, re, shutil, subprocess, sys

AGENTS = pathlib.Path.home()/'Library/LaunchAgents'
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config as C
import capacity, engines
ROOT, LOGS, NIGHT = C.ROOT, C.LOGS, AGENTS/(C.label('night')+'.plist')
# the stations a viewer of the website sees, and the last step of studio.py that ends each one
STATIONS = {'script': ('script', 'facts', 'viewer', 'vision'), 'voice': ('footage', 'voice'), 'film': ('picture',), 'checks': ('gate', 'package', 'final')}


def read(path, other):
    try: return json.loads(path.read_text())
    except (OSError, ValueError): return other


def running():
    """Is a night (night.py) at work right now?"""
    if subprocess.run(['pgrep', '-f', 'night/night.py'], capture_output=True).returncode: return False
    try: return (C.TOP/'night/logs/.running').read_text().strip() in ('', C.ID)      # one night at a time works on this Mac; the file says for which channel
    except OSError: return True


def making(reels, now):
    """Reels that were begun in the last three days and are not finished, with the station each one is at."""
    out = []
    for slug, r in reels.items():
        try: young = now - dt.datetime.fromisoformat(r['started']) < dt.timedelta(days=3)
        except (KeyError, ValueError, TypeError): young = False
        done = set(r.get('steps') or {})
        if not young or r.get('old') or r.get('posted') or r.get('approved') or 'final' in done: continue
        at = next((s for s, need in STATIONS.items() if not done >= set(need)), 'checks')
        out.append(dict(slug=slug, title=str(r.get('title', slug))[:140], at=at, since=r['started']))
    return sorted(out, key=lambda x: x['since'])[-3:]


def limit(log, night):
    """Has the night just written that Claude's limit is used up? Only the newest word counts."""
    if not night or not log: return False
    said = [l for l in log.splitlines() if re.search(r"(?:Claude(?: Code)?|Codex|Antigravity) (?:starts|stopped)|limit is used up", l)]
    return bool(said) and 'limit is used up' in said[-1]


def claude(now, every=900):
    """Is tonight's engine (Claude Code, Codex or Antigravity) signed in on this Mac? Asked every 15 minutes at most, because it takes a moment."""
    f = LOGS/'.claude.json'; old = read(f, {})
    if now.timestamp() - old.get('asked', 0) < every: return old['is']
    try: x = engines.chosen().signed()
    except (OSError, ValueError, subprocess.TimeoutExpired): return old.get('is') or {}
    LOGS.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps({'asked': now.timestamp(), 'is': x})); return x


def limits(now, every=600):
    """How much of Claude's 5-hour window and week is used. Asked every 10 minutes at most; an answer older than an hour is not shown."""
    f = LOGS/'.usage.json'; old = read(f, {})
    if now.timestamp() - old.get('asked', 0) >= every:
        u = capacity.usage()
        old = {'asked': now.timestamp(), 'is': u, 'at': now.timestamp()} if u else dict(old, asked=now.timestamp())
        LOGS.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(old))
    return old.get('is') if now.timestamp() - old.get('at', 0) < 3600 else None


def lock_since(log, night):
    """Since when the lock of this night is on. night.py writes that line only after a locked session has tried the doors."""
    m = re.findall(r'^(\d\d:\d\d):\d\d  the Mac lock is on(?:: (\d+) doors)?', log or '', re.M)
    return dict(since=m[-1][0], doors=int(m[-1][1] or 0)) if night and m else None


def voices():
    """The voices this Mac can speak with. The key of ElevenLabs is only looked for, never read."""
    e = read(ROOT/'voice/engines.json', {}).get('elevenlabs') or {}
    key = subprocess.run(['security', 'find-generic-password', '-a', C.KEYS, '-s', C.item('elevenlabs')], capture_output=True).returncode == 0
    here = (ROOT/'voice/final/calm.wav').exists() and (pathlib.Path.home()/'.cache/huggingface/voxcpm2-8bit').is_dir()
    return dict(device=dict(ok=here, name='VoxCPM2', detail='8-bit'), elevenlabs=dict(ok=bool(e and key), name=str(e.get('voice', ''))[:60], detail=str(e.get('model', ''))[:60]))


def beat(now=None):
    now = now or dt.datetime.now(); night = running(); logs = sorted(LOGS.glob('20??-??-??.log')); log = logs[-1].read_text(errors='ignore') if logs else ''
    c = dict(claude(now)); c['limit'] = limit(log, night)
    return dict(night=dict(on=NIGHT.exists(), running=night, lock=lock_since(log, night)), replies=(AGENTS/(C.label('replies', next(iter(C.CHANNELS), None))+'.plist')).exists(), engine=dict(id=engines.chosen().id, name=engines.chosen().name), claude=c, limits=limits(now), reel=capacity.one_reel(capacity.load()['reels']),
                voices=voices(), making=making(read(ROOT/'brain/reels.json', {}), now), free=round(shutil.disk_usage(ROOT).free/1e9))


def alarm(plan, now, set_at, have_run, night):
    """What has to happen so that the night starts when the owner wants: ('set', 'HH:MM'), ('start',) or nothing. Never while a night is running."""
    if night or not set_at or not plan: return None
    here = lambda t: dt.datetime.fromisoformat(t).astimezone().replace(tzinfo=None); at = here(plan['search'])
    if f'{at:%H:%M}' != set_at: return 'set', f'{at:%H:%M}'
    late = at + dt.timedelta(minutes=2) <= now < here(plan['ends']) - dt.timedelta(hours=2)      # the start was moved to a time that is already here, or the Mac was asleep
    return ('start',) if late and not have_run else None


def remember(answer):
    """The switch on the website, kept on this Mac: night/night.py asks the website itself, and looks here when there is no internet."""
    if not answer or 'night' not in answer: return
    LOGS.mkdir(parents=True, exist_ok=True); (LOGS/'.switch').write_text('on' if answer['night'] and not answer.get('paused') else 'off')


def follow(answer, now=None):
    now = now or dt.datetime.now(); p = (answer or {}).get('plan')
    if not p or answer.get('paused') or not answer.get('night'): return
    try: c = plistlib.loads(NIGHT.read_bytes())['StartCalendarInterval']; set_at = None if 'Day' in c else f"{c['Hour']:02d}:{c['Minute']:02d}"
    except (OSError, KeyError, ValueError): set_at = None
    log = LOGS/f"{p['day']}.log"; do = alarm(p, now, set_at, log.exists() and 'begins' in log.read_text(errors='ignore'), running())
    if do and do[0] == 'set': subprocess.run(['bash', str(C.TOP/'night/switch.sh'), 'on', do[1]], capture_output=True, env=dict(os.environ, NIGHTSPOOL_CHANNEL=C.ID))
    elif do: subprocess.run(['launchctl', 'kickstart', f"gui/{os.getuid()}/{C.label('night')}"], capture_output=True)


def send(data):
    import cloud
    cloud.K = cloud.key()
    return cloud.go('POST', '/rest/v1/rpc/beat', dict(p_channel=cloud.CH, p_data=data))


if __name__ == '__main__':
    if len(C.CHANNELS) > 1 and not os.environ.get('NIGHTSPOOL_CHANNEL') and '--show' not in sys.argv:      # one job for all channels, one after the other; a channel in trouble does not stop the others
        sys.exit(max(subprocess.run([sys.executable, __file__], env=dict(os.environ, NIGHTSPOOL_CHANNEL=c)).returncode for c in C.CHANNELS))
    data = beat()
    if '--show' in sys.argv: sys.exit(print(json.dumps(data, indent=1, ensure_ascii=False)))
    answer = send(data); remember(answer); follow(answer)
    if dt.datetime.now().minute % 5 == 0:            # the living brain on the website: only sent when something in the studio has changed
        try: subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name('cloud.py')), 'brain', '--if-new'], env=dict(os.environ, NIGHTSPOOL_CHANNEL=C.ID), capture_output=True, timeout=50)
        except subprocess.TimeoutExpired: pass
        if (C.ROOT/'own/inbox').is_dir() and not running(): subprocess.Popen([sys.executable, str(pathlib.Path(__file__).with_name('bring.py')), 'inbox'], env=dict(os.environ, NIGHTSPOOL_CHANNEL=C.ID), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)      # films the owner has dropped in
