#!/usr/bin/env python3
"""setup.py : sets up your own studio, step by step. Start it with ./setup.sh ; it goes on where it stopped, and every step can be done again.
  setup.sh                 all steps
  setup.sh check           only looks what is there and what is missing
  setup.sh update          brings the newest version of the studio; your channels, rules, keys and reels stay
  setup.sh STEP            one step: speaker mac tools helper boxes demo storeroom website mail person channel moving voice styles apps jobs
You need: a Mac with an Apple chip, your own plan (or key) for Claude, Codex or Antigravity, and free accounts at Supabase, Cloudflare and Google.
You log in everywhere yourself, in your own browser. This program never asks for a password of yours; keys go into your Mac's Keychain, never into a file."""
import getpass, json, os, pathlib, platform, re, secrets, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.request
os.environ.setdefault('SSL_CERT_FILE', '/etc/ssl/cert.pem')
TOP = pathlib.Path(__file__).resolve().parent.parent; FILE, DONE = TOP/'studio.json', TOP/'.setup.json'; sys.path.insert(0, str(TOP/'studio'))
NODE = next((p for p in ('/opt/homebrew/opt/node@22/bin', '/opt/homebrew/bin', '/usr/local/bin') if pathlib.Path(p, 'node').exists()), '')
ENV = dict(os.environ, PATH=os.pathsep.join(x for x in (NODE, os.environ['PATH']) if x))
read = lambda p: json.loads(p.read_text()) if p.exists() else {}
def write(p, d): q = p.with_suffix('.tmp'); q.write_text(json.dumps(d, indent=1, ensure_ascii=False)+'\n'); q.replace(p)
def studio(**new): d = read(FILE); d.update(new); d.setdefault('name', 'Nightspool'); d.setdefault('keychain', 'nightspool'); d.setdefault('channels', {}); new and write(FILE, d); return d
ANSWERS = json.loads(pathlib.Path(os.environ['SETUP_ANSWERS']).read_text()) if os.environ.get('SETUP_ANSWERS') else None      # for a test run without a person


class Stop(Exception): pass


def tell(*t): print(*t, flush=True)
def ask(key, question, default='', ok=lambda x: True, why='Please try again.'):
    if ANSWERS is not None:
        if key not in ANSWERS and not default: raise Stop(f'no answer for {key}')
        return ANSWERS.get(key, default)
    while True:
        a = input(f'\n{question}'+(f' [{default}]' if default else '')+': ').strip() or default
        if a and ok(a): return a
        tell(why)
def yes(key, question, default=True):
    if ANSWERS is not None: return ANSWERS.get(key, default)
    a = input(f"\n{question} [{'Y/n' if default else 'y/N'}]: ").strip().lower(); return default if not a else a[0] in 'yj'
def run(*c, show=False, cwd=None, env=None, stdin=None, may_fail=False, t=1800):
    p = subprocess.run([str(x) for x in c], cwd=cwd or TOP, env=dict(ENV, **(env or {})), text=True, input=stdin, timeout=t, **({} if show else dict(capture_output=True)))
    if p.returncode and not may_fail: raise Stop(f"{' '.join(str(x) for x in c[:3])} did not work:\n{((p.stderr or '')+(p.stdout or ''))[-700:]}")
    return p
def keep(item, value): subprocess.run(['security', '-i'], input=f'add-generic-password -U -a {studio()["keychain"]} -s {item} -w {value}\n', text=True, capture_output=True, check=True)
def kept(item): p = subprocess.run(['security', 'find-generic-password', '-a', studio()['keychain'], '-s', item, '-w'], capture_output=True, text=True); return p.stdout.strip() if p.returncode == 0 else ''
def supa(*c, **k): return run('supabase', *c, '--remote='+studio()['supabase'], cwd=TOP/'cloud', **k)
def rows(sql): d = json.loads(supa('db', 'query', '--output-format', 'json', '--yes', sql).stdout); return d.get('rows') or []
def first(): return (TOP/next(iter(studio()['channels'].values()), '.')).resolve()      # the folder of the first channel: the studio's own, or one next to the tools
def rest(m, path, body=None):
    s = studio(); k = kept(f"{s['keychain']}-supabase-key"); q = urllib.request.Request(f"https://{s['supabase']}.supabase.co{path}", method=m, data=None if body is None else json.dumps(body).encode(), headers={'apikey': k, 'content-type': 'application/json', 'prefer': 'return=representation'})
    try:
        with urllib.request.urlopen(q, timeout=60) as r: t = r.read(); return json.loads(t) if t else None
    except urllib.error.HTTPError as e: raise Stop(f'Supabase said {e.code}: {e.read().decode()[:200]}')


# ------------------------------------------------------------------ the steps. Each one first looks whether it is done
SPEAKER = dict(device='your own voice, cloned on this Mac', elevenlabs='ElevenLabs')
def speaker(look):
    if look: return SPEAKER[studio().get('voice', 'device')]
    tell('''
Which voice shall speak in your films?

  1. Your own voice, cloned here on your Mac (VoxCPM2). Free, and the recordings never leave the Mac.
     You need: five short sample recordings of 10 to 15 seconds.
  2. ElevenLabs. Costs their price.
     You need: an account and a key there, and a voice: one you already have in the account,
     or one to two minutes of sample recordings to clone (their Starter plan or a higher one).

The sample recordings go into one folder, voice/recordings. The step "voice" shows you where, later on.
You can change your choice at any time, here or on the website under Settings.''')
    a = ask('speaker', 'Number', '2' if studio().get('voice') == 'elevenlabs' else '1', lambda x: x in ('1', '2'), '1 or 2, please.'); s = studio(voice='elevenlabs' if a == '2' else 'device'); return SPEAKER[s['voice']]


def mac(look):
    if platform.system() != 'Darwin' or platform.machine() != 'arm64': raise Stop('this studio needs a Mac with an Apple chip (M1 or newer): your voice is made by a model that runs on this chip')
    ram, free, v = int(run('sysctl', '-n', 'hw.memsize').stdout)/2**30, shutil.disk_usage(TOP).free/1e9, platform.mac_ver()[0]
    if int(v.split('.')[0]) < 15: raise Stop(f'macOS {v} is too old for the voice engine, please update to macOS 15 or newer')
    load = sum(gb for _, gb in lacking()); need = 6+load*1.5                          # every reel needs room to work, and loading needs a bit more than what stays
    if not look and free < need: raise Stop(f'only {free:.0f} GB are free. '+(f'Tools and models of about {load:.0f} GB are still to be loaded, and every reel' if load >= 1 else 'Every reel')+f' needs room to work: please have {need:.0f} GB free first')
    return f'Apple chip, macOS {v}, {ram:.0f} GB memory, {free:.0f} GB free'+('. With 8 GB, close big programs while a reel is made' if ram < 12 else '')


def tools(look):
    need = [(x, b) for x, b in (('ffmpeg', 'ffmpeg'), ('uv', 'uv'), ('supabase', 'supabase/tap/supabase')) if not shutil.which(x, path=ENV['PATH'])]+([] if NODE else [('node', 'node@22')])
    if need:
        if look: raise Stop('missing: '+', '.join(x for x, _ in need))
        if not shutil.which('brew', path=ENV['PATH']): raise Stop('please install Homebrew first: open https://brew.sh, copy the one line there into the Terminal, then start this again')
        tell('Installing', ', '.join(x for x, _ in need), '(a few minutes)'); run('brew', 'install', *[b for _, b in need], show=True)
    if not (TOP/'cloud/node_modules/wrangler').exists():
        if look: raise Stop('the website tool is missing')
        run('npm', 'install', '--silent', cwd=TOP/'cloud')
    return 'ffmpeg, uv, Supabase, Node and Wrangler are here'


def helper(look):
    """Who does the thinking: Claude Code, Codex or Antigravity. All three read the same rules, skills and agents (studio/engines.py)."""
    sys.path.insert(0, str(TOP/'studio')); import engines as E; have = lambda e: shutil.which(e.bin, path=ENV['PATH']); now = E.ALL[studio().get('engine', 'claude')]
    if not look and (ANSWERS is not None or 'engine' not in studio()):
        n = ask('engine', '\nWho shall do the thinking? You need one of them, with your own plan or key.\n\n'+'\n'.join(f"  {i}. {e.name} by {e.maker}{'  (is on this Mac)' if have(e) else ''}" for i, e in enumerate(E.ALL.values(), 1))+'\n\nNumber', '1', lambda a: a in ('1', '2', '3'), 'Please write 1, 2 or 3.')
        now = list(E.ALL.values())[int(n)-1]; studio(engine=now.id)
    if not have(now): raise Stop(f'please install {now.name} first: {now.site} . You sign in there with your own account')
    if now.id != 'antigravity' and not now.signed().get('in'):
        if look: raise Stop(f'{now.name} is not signed in')
        tell(f'Your browser opens. Sign in with your own account at {now.maker}.'); run(*now.login, show=True)
        if not now.signed().get('in'): raise Stop(f'{now.name} is still not signed in')
    if now.id == 'antigravity' and not look and yes('antigravity', 'The night uses a settings folder of its own, so your everyday Antigravity stays as it is. Sign in there once now? (close it with /quit afterwards)'): now.lock(None, {}); run(*now.login, show=True, env=dict(HOME=str(now.home)))
    run(sys.executable, 'studio/engines.py', 'sync'); return f"{now.name} does the thinking{'' if now.id == 'antigravity' else ', it is signed in'}"


MODEL, EAR = pathlib.Path.home()/'.cache/huggingface/voxcpm2-8bit', pathlib.Path.home()/'.cache/whisper-cpp/ggml-large-v3-turbo-q5_0.bin'
VOX, WH = 'https://huggingface.co/mlx-community/VoxCPM2-8bit/resolve/main/', 'https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin'
DEEP, WORDS = pathlib.Path.home()/'.cache/nightspool/depth-anything-v2-small.onnx', pathlib.Path.home()/'.cache/whisper/small.en.pt'
DA = 'https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx'
def fetch(url, to):
    if to.exists(): return
    to.parent.mkdir(parents=True, exist_ok=True); part = to.with_name(to.name+'.part'); tell('  loading', to.name); run('curl', '-fL', '--retry', '5', '-C', '-', '-#', '-o', part, url, show=True, t=7200); part.replace(to)
FILES = [MODEL/x for x in ('config.json', 'tokenizer.json', 'tokenizer_config.json', 'special_tokens_map.json', 'model.safetensors')]
def lacking():
    import config as C
    mine = studio().get('voice') != 'elevenlabs'                                   # who speaks with ElevenLabs does not need the big voice model
    return [(b, gb) for b, gb in (('media', 1.5), *([('voice2', .7)] if mine else []), ('cut', .6)) if not pathlib.Path(C.py(b)).exists()]+[(n, gb) for n, gb, f in (*([('the voice model', 3.3, FILES)] if mine else []), ('the listening models', 1.1, [EAR, WORDS]), ('the model for depth in photos', .1, [DEEP])) if not all(x.exists() for x in f)]
def boxes(look):
    import config as C
    miss = [n for n, _ in lacking()]; lack = [b for b in ('media', 'voice2', 'cut') if b in miss]
    if look and miss: raise Stop('missing: '+', '.join(miss))
    for b in lack:
        d = TOP/'.envs'/b; tell(f'Tool box "{b}" (some minutes)'); run('uv', 'venv', '-q', '--python', '3.12' if b == 'voice2' else '3.11', d); run('uv', 'pip', 'install', '-q', '--python', d/'bin/python', '-r', TOP/f'setup/{b}.txt', show=True, t=3600)
        if b == 'media': run('uv', 'pip', 'install', '-q', '--no-deps', '--python', d/'bin/python', 'resemblyzer==0.1.4')
    'the voice model' in miss and [fetch(VOX+f.name, f) for f in FILES]; fetch(WH, EAR); fetch(DA, DEEP)
    if not WORDS.exists(): tell('  loading small.en.pt'); run(C.py('media'), '-c', "import whisper; whisper.load_model('small.en')", t=3600)      # at night there is no way to load it
    return 'the tool boxes'+(', the voice model (VoxCPM2, Apache 2.0)' if studio().get('voice') != 'elevenlabs' else '')+' and the listening model are here'


def demo(look):
    """The first success, before any account is needed: one of the example films, with music, from free NASA pictures."""
    import config as C
    out, src, r = TOP/'outputs/example.mp4', next((d for d in (TOP/'setup/starter/night', TOP/'examples/night') if d.exists()), None), TOP/'.demo/example'
    if out.exists(): return 'the example film lies in outputs/example.mp4'
    if look: return 'no example film. If you want one: ./setup.sh demo'
    if not yes('demo', 'Make a small example film now, to see that everything works? A minute or two, no account needed'): return 'no example film. Later: ./setup.sh demo'
    shutil.rmtree(r, ignore_errors=True); shutil.copytree(src, r); (r/'work').mkdir(exist_ok=True); out.parent.mkdir(exist_ok=True); tell('  1 of 3: free pictures from NASA'); run(sys.executable, 'studio/footage.py', 'pictures', r); run(sys.executable, 'studio/draft.py', r, '--silent')
    tell('  2 of 3: music and effects'); run(C.py('media'), 'studio/render.py', r, '--cues'); run(C.py('media'), 'studio/audio.py', r); tell('  3 of 3: every single picture is drawn'); run(sys.executable, 'studio/draw.py', r, '--out'); run(sys.executable, 'studio/fit.py', r/'work/film.mp4', r/'audio/mix.wav', out)
    shutil.rmtree(TOP/'.demo', ignore_errors=True); ANSWERS is None and run('open', out, may_fail=True); return 'your Mac can make films: outputs/example.mp4 (without a voice, that comes later)'


# three files are made from studio.json and hold your address. In a copy from GitHub git looks away from them, so they never go up with your own changes
MADE = ('cloud/site/config.js', 'cloud/supabase/config.jsonc', 'cloud/wrangler.jsonc')
def aside(on): (TOP/'.git').exists() and (TOP/'.nightspool-copy').exists() and run('git', 'update-index', '--skip-worktree' if on else '--no-skip-worktree', *MADE, may_fail=True)
def update():
    if not ((TOP/'.git').exists() and (TOP/'.nightspool-copy').exists()): tell('This folder is no copy from GitHub, so there is nothing to bring.'); return 1
    aside(False); run('git', 'checkout', '--', *MADE, may_fail=True); p = run('git', 'pull', '--ff-only', may_fail=True); s = studio(); s.get('supabase') and apply(s); aside(True)
    if p.returncode: tell('The newest version could not be brought. Git says:\n'+(p.stderr or p.stdout).strip()[-600:]+'\nNothing of yours was changed. Ask your helper in this folder to look at it.'); return 1
    if s.get('channels') and not (TOP/'rules.md').exists(): shutil.copy2(TOP/'templates/rules.md', TOP/'rules.md')      # since January 2027 the rules for every channel have a file of their own; the ones a channel has already still count
    for d in ((TOP/x).resolve() for x in (s.get('channels') or {}).values()):
        if d != TOP and not (d/'rules.md').exists(): (d/'rules.md').symlink_to(os.path.relpath(TOP/'rules.md', d))
    tell((p.stdout.strip().splitlines() or ['done'])[-1]); todo = ['tools', 'helper', 'boxes', *(['storeroom'] if s.get('supabase') else []), *(['website'] if s.get('site') else [])]
    return subprocess.run([sys.executable, str(TOP/'setup/setup.py'), *todo], cwd=TOP).returncode      # a fresh start, because this program may be new as well


def apply(s):
    """studio.json is the only place that is written by hand or by this program; the files of Supabase and Cloudflare are made from it."""
    ref, site, mail = s.get('supabase', ''), s.get('site', ''), s.get('mail', '')
    (TOP/'cloud/site/config.js').write_text("// The studio's name and its storeroom. The key is the public one: it opens nothing by itself, the rules in the database do.\nwindow.CONFIG = {\n"+f"  name: {json.dumps(s['name'])},\n  url: {json.dumps(f'https://{ref}.supabase.co')},\n  key: {json.dumps(s.get('public_key', ''))},\n"+'};\n')
    p = TOP/'cloud/supabase/config.jsonc'; t = p.read_text()
    def put(pat, new):
        nonlocal t; t, n = re.subn(pat, lambda m: m[1]+new+m[2], t); assert n >= 1, pat
    put(r'(\n\s*"site_url": ")[^"]*(")', site or 'http://localhost:3000'); put(r'(\n\s*"additional_redirect_urls": \[")[^"]*("\])', site or 'http://localhost:3000')
    if mail: put(r'(\n\s*"enabled": true, "host": "smtp\.gmail\.com", "port": 465, "user": ")[^"]*(")', mail); put(r'(\n\s*"admin_email": ")[^"]*(")', mail)
    put(r'(\n\s*"admin_email": "[^"]*", "sender_name": ")[^"]*(")', s['name']); put(r'("subject": "\{\{ \.Token \}\} is your )[^"]*( code")', s['name']); p.write_text(t)
    w = TOP/'cloud/wrangler.jsonc'; w.write_text(re.sub(r'("name": ")[^"]*(")', lambda m: m[1]+s.get('worker', 'nightspool')+m[2], w.read_text())); aside(True)


def storeroom(look):
    s = studio()
    if not s.get('supabase'):
        if look: raise Stop('there is no storeroom yet')
        if run('supabase', 'projects', 'list', '--output-format', 'json', may_fail=True).returncode: tell('Supabase keeps your topics, reels and calendar. Your browser opens: sign in or make a free account.'); run('supabase', 'login', show=True)
        O = json.loads(run('supabase', 'orgs', 'list', '--output-format', 'json').stdout); O = O.get('organizations', O) if isinstance(O, dict) else O
        if not O: raise Stop('please open supabase.com once and create an organisation (free plan), then start this again')
        o = O[0] if len(O) == 1 else O[int(ask('org', 'Which organisation?\n'+'\n'.join(f'  {i}. {x["name"]}' for i, x in enumerate(O, 1))+'\nNumber', '1', lambda x: x.isdigit() and 1 <= int(x) <= len(O)))-1]
        name = ask('project', 'A name for your storeroom', 'nightspool', lambda x: re.fullmatch(r'[a-z][a-z0-9-]{2,40}', x), 'Small letters, digits and "-", please.'); region = ask('region', 'Where shall it stand? For example ap-south-1 (India), eu-central-1 (Germany), us-east-1 (USA)', 'ap-south-1' if 'India' in time.tzname[0] or time.timezone == -19800 else 'eu-central-1')
        P = json.loads(run('supabase', 'projects', 'list', '--output-format', 'json').stdout); P = P if isinstance(P, list) else P.get('projects', []); have = next((p for p in P if p['name'] == name), None)
        if not have:
            if not yes('create', f'Create the free project "{name}" in "{o["name"]}" now?'): raise Stop('nothing was created')
            pw = secrets.token_hex(20); keep(f"{s['keychain']}-supabase-db", pw); run('supabase', 'projects', 'create', name, '--org-id', o['id'], '--region', region, '--db-password', pw, '--yes')
        for i in range(60):
            P = json.loads(run('supabase', 'projects', 'list', '--output-format', 'json').stdout); P = P if isinstance(P, list) else P.get('projects', []); p = next((p for p in P if p['name'] == name), {})
            if p.get('status') == 'ACTIVE_HEALTHY': break
            i or tell('It is being built (about two minutes)'); time.sleep(6)
        else: raise Stop('the storeroom is not ready yet. Wait some minutes and start this step again')
        s = studio(supabase=p.get('ref') or p['id'])
    if not kept(f"{s['keychain']}-supabase-key") or not s.get('public_key'):
        if look: raise Stop('the keys of the storeroom are not here')
        for i in range(12):
            K = json.loads(supa('projects', 'api-keys', '--reveal', '--output-format', 'json', may_fail=True).stdout or '[]'); K = K if isinstance(K, list) else K.get('keys') or K.get('api_keys') or []; v = [k.get('api_key') or '' for k in K]; pub, sec = next((x for x in v if x.startswith('sb_publishable_')), ''), next((x for x in v if x.startswith('sb_secret_')), '')
            if pub and sec: break
            time.sleep(5)
        else: raise Stop('Supabase shows no keys. Open the project, Settings, API Keys, and create the new keys there')
        keep(f"{s['keychain']}-supabase-key", sec); s = studio(public_key=pub)
    if look: n = len(rows("select 1 from information_schema.tables where table_schema = 'public' and table_name in ('channels', 'reels', 'invites', 'studios')")); return 'the storeroom is there' if n == 4 else (_ for _ in ()).throw(Stop('its rules are not loaded'))
    apply(s); tell('Loading the rules'); supa('db', 'push', '--yes')
    tok = kept(f"{s['keychain']}-token") or secrets.token_urlsafe(32); keep(f"{s['keychain']}-token", tok); secret_words(tok)
    for f in ('mail', 'post', 'join'): tell('  program:', f); supa('functions', 'deploy', f, '--no-verify-jwt', '--use-api', '--yes')
    return 'the storeroom is there, with its rules, its clock and its programs'


def secret_words(tok=''):
    """What the programs in the cloud need. It travels in a file only this user can read, which is deleted at once."""
    s = studio(); tok = tok or kept(f"{s['keychain']}-token"); pw = kept(f"{s['keychain']}-gmail") or next((kept(x) for x in [f"{s['keychain']}-{c}-gmail" for c in s['channels']] if kept(x)), '')
    L = dict(STUDIO_TOKEN=tok, STUDIO_NAME=s['name'], STUDIO_SITE=s.get('site', ''), STUDIO_MAIL=s.get('mail', ''), STUDIO_SMTP_PASS=pw)
    with tempfile.TemporaryDirectory() as t:
        f = pathlib.Path(t)/'words'; f.touch(0o600); f.write_text('\n'.join(f'{k}={json.dumps(v)}' for k, v in L.items() if v)); supa('secrets', 'set', '--env-file', f, '--yes')
        q = pathlib.Path(t)/'v.sql'; q.touch(0o600); q.write_text(''.join(f"do $x$ declare i uuid; begin select id into i from vault.secrets where name = '{n}'; if i is null then perform vault.create_secret($v${v}$v$, '{n}'); else perform vault.update_secret(i, $v${v}$v$); end if; end $x$;\n" for n, v in (('studio_url', f"https://{s['supabase']}.supabase.co"), ('studio_token', tok)))+'select 1 as ok;'); supa('db', 'query', '--file', q, '--output-format', 'json', '--yes')


def website(look):
    s = studio()
    if look and not s.get('site'): raise Stop('there is no website yet')
    if look: return s['site']
    if 'not authenticated' in (lambda p: p.stdout+p.stderr)(run('npx', 'wrangler', 'whoami', cwd=TOP/'cloud', may_fail=True)).lower(): tell('Cloudflare shows your private website, free of charge. Your browser opens: sign in or make a free account.'); run('npx', 'wrangler', 'login', cwd=TOP/'cloud', show=True)
    if not s.get('worker'): s = studio(worker=ask('worker', 'A name for the address of your website', 'nightspool', lambda x: re.fullmatch(r'[a-z][a-z0-9-]{2,40}', x), 'Small letters, digits and "-", please.'))
    apply(s); o = run('npx', 'wrangler', 'deploy', cwd=TOP/'cloud'); m = re.search(r'https://[\w.-]+\.workers\.dev', o.stdout+o.stderr)
    if not m: raise Stop('Cloudflare gave no address. Open dash.cloudflare.com, Workers, choose your free workers.dev name once, then start this step again')
    s = studio(site=m[0]); apply(s); kept(f"{s['keychain']}-token") and secret_words(); s.get('mail') and login_mail(); return m[0]


def login_mail(): s = studio(); supa('config', 'push', '--yes', env={'STUDIO_SMTP_PASS': kept(f"{s['keychain']}-gmail")})
def mail(look):
    s = studio()
    if look: return f"emails come from {s['mail']}" if s.get('mail') and kept(f"{s['keychain']}-gmail") else (_ for _ in ()).throw(Stop('no Gmail yet, so nobody can log in to the website'))
    a = ask('mail', 'The Gmail of your studio. All emails and login codes come from it; a new free one is best', s.get('mail', ''), lambda x: re.fullmatch(r'[\w.+-]+@gmail\.com', x), 'It looks like name@gmail.com'); studio(mail=a.lower())
    if ANSWERS is None: tell('\nGoogle gives programs a password of their own:\n  1. Open myaccount.google.com, logged in as this Gmail\n  2. Security, turn on 2-Step Verification\n  3. Open myaccount.google.com/apppasswords, write "studio", click Create\n  4. Copy the 16 letters')
    run('bash', 'cloud/set-mail.sh', a, show=True)
    s = studio(); import importlib, config as C; importlib.reload(C); own = C.item('gmail'); own != f"{s['keychain']}-gmail" and keep(f"{s['keychain']}-gmail", kept(own)); apply(s); secret_words(); login_mail(); return f'emails come from {a}'


def person(look):
    P = rest('GET', '/rest/v1/people?select=id,name,email&order=created_at')
    if P: return f"{P[0]['name']} can log in"+(f", and {len(P)-1} more" if len(P) > 1 else '')
    if look: raise Stop('nobody can log in yet')
    e = ask('email', 'Your own email address. You log in to the website with it', ok=lambda x: re.fullmatch(r'[^@\s]+@[^@\s]+\.[a-z]{2,}', x.lower()), why='A full address, please.').lower(); n = ask('name', 'Your first name', e.split('@')[0].split('.')[0].title())
    rest('POST', '/rest/v1/people', dict(email=e, name=n[:40]))
    try: rest('POST', '/auth/v1/admin/users', dict(email=e, email_confirm=True))
    except Stop as x:
        if 'already' not in str(x): raise
    return f'{n} can log in'


def channel(look):
    s = studio()
    if s['channels']: return 'channels: '+', '.join(s['channels'])
    if look: raise Stop('no channel yet')
    tell('\nNow your first channel. You can change all of this later in channel.json.'); n = ask('channel', 'Its name, for example Tiny Histories'); i = ask('id', 'A short name without spaces', re.sub(r'[^a-z0-9]', '', n.lower())[:30], lambda x: re.fullmatch(r'[a-z][a-z0-9_]{2,30}', x)); A = [i, n]
    for k, q, d in (('about', 'What is it, in one line? For example: one-minute true stories about everyday things', ''), ('topics', 'Which topics belong to it? For example: the story behind things people see, say or do every day', ''), ('language', 'Its language', 'English'), ('audience', 'Who watches it?', 'people all over the world'), ('places', 'Which places matter to them? For example: India and the world', 'the world'), ('handle', 'Its name on Instagram and YouTube', '@'+i), ('timezone', 'Your time zone', os.path.realpath('/etc/localtime').split('zoneinfo/')[-1])): A += ['--'+k, ask(k, q, d)]
    p = subprocess.run([sys.executable, TOP/'studio/channel.py', 'new', *A], cwd=TOP, env=ENV, text=True, capture_output=True)
    if p.returncode: raise Stop((p.stderr or p.stdout).strip())
    if s.get('mail'): f = first()/'channel.json'; write(f, dict(read(f), mail=s['mail']))
    return f'{n} has its folder and its place in the storeroom'
def moving(look):
    """Somebody who makes reels already brings the own style, or only the finished films."""
    c = read(first()/'channel.json'); have = first()/'own'
    if c.get('brings') or (have/'found.json').exists(): return {'style': 'your style and files are taken over (own/)', 'films': 'you drop your films into own/inbox'}.get(c.get('brings'), 'your files are in own/')
    if look: return 'nothing was brought along, the channel starts new'
    n = ask('moving', '\nDo you make reels already?\n\n  1. No, this channel starts new. You choose its look later from three samples.\n  2. Yes, and the studio shall make reels in MY style: my rules, fonts, skills, templates, finished reels.\n  3. Yes, and I go on making them myself. The studio does the rest: calendar, posting, comments, numbers.\n\nNumber', '1', lambda a: a in ('1', '2', '3'), 'Please write 1, 2 or 3.')
    if n == '1': return 'a new channel. When you want its look, write to your helper: find a look for this channel'
    if n == '3': (have/'inbox').mkdir(parents=True, exist_ok=True); write(first()/'channel.json', dict(c, brings='films')); return f'drop your films into {have}/inbox. They appear on your website for your yes'
    f = ask('folder', 'In which folder is everything of your channel? You can drag it from Finder into this window', '', lambda a: pathlib.Path(a.strip().strip("'").replace('\\ ', ' ')).expanduser().is_dir(), 'There is no such folder.').strip().strip("'").replace('\\ ', ' '); p = run(sys.executable, TOP/'studio/adopt.py', 'look', f, may_fail=True); tell('\n'+(p.stdout or p.stderr))
    if p.returncode: raise Stop('nothing was taken over. Try again: ./setup.sh moving')
    if not yes('take', 'Copy all this into the studio? Your own files stay where they are and as they are'): return 'nothing was copied. Later: ./setup.sh moving'
    run(sys.executable, TOP/'studio/adopt.py', 'take', f, show=True); write(first()/'channel.json', dict(c, brings='style')); return 'your things are in own/. Now write to your helper: take over my channel'


def voice(look):
    import importlib, config as C; importlib.reload(C); f, E, place = C.ROOT/'voice/final/calm.wav', C.ROOT/'voice/engines.json', C.ROOT/'voice/recordings'; eleven = kept(C.item('elevenlabs')) and (read(E).get('elevenlabs') or {}).get('voice'); want = studio().get('voice', 'device')
    if want == 'elevenlabs':
        if eleven: use(C.ID, 'elevenlabs', look); return f'ElevenLabs speaks with "{eleven}"'
        if look: raise Stop('ElevenLabs is not connected yet')
        place.mkdir(parents=True, exist_ok=True); tell(f'\nElevenLabs. Make a key at elevenlabs.io (Developers, API keys).\nNo voice in your account yet? Then put sample recordings of your voice into this folder first, one to two minutes together:\n  {place}\nHow to record them: {C.ROOT}/voice/recording-guide.md'); ANSWERS is None and input('\nPress Enter when you are ready: ')
        run('bash', 'studio/connect-elevenlabs.sh', show=True, may_fail=True); eleven = (read(E).get('elevenlabs') or {}).get('voice') if kept(C.item('elevenlabs')) else ''
        if not eleven: raise Stop('ElevenLabs is not connected. Everything else goes on; come back with: ./setup.sh voice')
        use(C.ID, 'elevenlabs', look); return f'ElevenLabs speaks with "{eleven}"'
    if f.exists(): return 'your voice samples are ready'
    if look: raise Stop('no voice yet')
    place.mkdir(parents=True, exist_ok=True); tell(f'\nYour voice is learned from five short sample recordings. They stay on this Mac.\n  How to record them:  {C.ROOT}/voice/recording-guide.md\n  Put them here:       {place}\n  Their names:         calm, told, hook, asks, close (calm is the main one, the others make it livelier)')
    if ANSWERS is None: input('\nPress Enter when the recordings are there (or to go on without them): ')
    p = subprocess.run([str(TOP/'studio/py'), 'media', str(TOP/'studio/voice_in.py')], cwd=TOP, env=ENV, text=True, capture_output=True); tell(p.stdout)
    if not f.exists(): raise Stop('no voice yet. Everything else goes on; come back with: ./setup.sh voice')
    return 'your voice samples are ready'
def styles(look):
    """The tool box for films from Remotion and web pages. Only channels with such a look need it."""
    sys.path.insert(0, str(TOP/'studio')); import webbox as W
    if W.there(): return 'the tool box for Remotion and web page films is here'
    if look: raise Stop('no tool box for Remotion and web page films. Only a channel with such a look needs it: ./setup.sh styles')
    if not yes('styles', 'Load the tool box for films made with Remotion or web pages (three.js, GSAP and others)? About 500 MB, you can do it later', False): return 'not loaded. Later: ./setup.sh styles'
    if W.setup(): raise Stop('the tool box could not be loaded. Try again: ./setup.sh styles')
    return 'the tool box for Remotion and web page films is here'
def use(channel, engine, look): look or not channel or rest('PATCH', f'/rest/v1/channels?id=eq.{channel}', dict(voice=dict(engine=engine)))


def apps(look):
    import importlib, config as C; importlib.reload(C); have = [a for a in ('youtube', 'instagram') if kept(C.item(a))]
    if look: return 'connected: '+(' and '.join(have) or 'nothing yet. You can post by hand') if have else (_ for _ in ()).throw(Stop('Instagram and YouTube are not connected. The studio works without them, you post by hand'))
    if 'youtube' not in have and yes('youtube', 'Connect YouTube now? The guide is docs/setup.md, part "YouTube"', False): run('bash', 'cloud/connect-youtube.sh', show=True, may_fail=True)
    if 'instagram' not in have and yes('instagram', 'Connect Instagram now? The guide is docs/setup.md, part "Instagram"', False): run('bash', 'cloud/connect-instagram.sh', 'channel', show=True, may_fail=True)
    run(sys.executable, 'studio/cloud.py', 'keys', may_fail=True); have = [a for a in ('youtube', 'instagram') if kept(C.item(a))]; return 'connected: '+(' and '.join(have) or 'nothing yet, you post by hand. Later: ./setup.sh apps')


def jobs(look):
    on = {j: 'is on' in run('bash', f'night/{j}.sh', may_fail=True).stdout or 'are on' in run('bash', f'night/{j}.sh', may_fail=True).stdout for j in ('pulse', 'replies', 'switch')}
    if look: return 'the heartbeat, the replies and the night run are on' if all(on.values()) else (_ for _ in ()).throw(Stop('off: '+', '.join({'pulse': 'heartbeat', 'replies': 'replies', 'switch': 'night run'}[j] for j, x in on.items() if not x)))
    if not yes('jobs', 'Start the heartbeat and the replies now? They run in the background while your Mac is awake, and only report'): return 'nothing was started'
    run('bash', 'night/pulse.sh', 'on'); run('bash', 'night/replies.sh', 'on')
    if yes('night', 'Shall your Mac make reels every night? It uses your own plan. You can stop it at any time: bash night/switch.sh off', False): run('bash', 'night/switch.sh', 'on'); C_ = next(iter(studio()['channels']), ''); C_ and rest('PATCH', f'/rest/v1/channels?id=eq.{C_}', dict(night=True)); return 'all three are on. Keep your Mac open and plugged in at night'
    return 'the heartbeat and the replies are on, the night run is off'


STEPS = dict(speaker=speaker, mac=mac, tools=tools, helper=helper, boxes=boxes, demo=demo, storeroom=storeroom, website=website, mail=mail, person=person, channel=channel, moving=moving, voice=voice, styles=styles, apps=apps, jobs=jobs)
TITLE = dict(speaker='Which voice', mac='Your Mac', tools='Small tools', helper='Who does the thinking', boxes='Voice and film tools', demo='An example film', storeroom='Storeroom (Supabase)', website='Website (Cloudflare)', mail='Emails (Gmail)', person='Who logs in', channel='Your channel', moving='What you have already', voice='Your voice', styles='Tools for more styles', apps='Instagram and YouTube', jobs='Background jobs')
SOFT = ('demo', 'voice', 'styles', 'apps', 'jobs')                     # the studio stands without them


def main(a):
    if a == ['update']: return update()
    look = a[:1] == ['check']; a = [x for x in a if x != 'check']; todo = a or [s for s in STEPS if s not in (ANSWERS or {}).get('skip', [])]; bad = 0
    if set(todo)-set(STEPS): sys.exit(__doc__)
    if not look: studio(name=studio()['name'])
    for i, s in enumerate(todo, 1):
        if not look: tell(f'\n--- {i} of {len(todo)}: {TITLE[s]}')
        try: t = STEPS[s](look); tell(f'  ok    {TITLE[s]}: {t}'); not look and write(DONE, dict(read(DONE), **{s: time.strftime('%Y-%m-%d %H:%M')}))
        except Stop as e:
            bad += 1; tell(f'  {"open " if look or s in SOFT else "STOP "} {TITLE[s]}: {e}')
            if not look and s not in SOFT: tell('\nWhen that is done, start ./setup.sh again. It goes on right here.'); return 1
        except KeyboardInterrupt: tell('\nStopped. ./setup.sh goes on here next time.'); return 1
    if not look and not a: s = studio(); tell(f"\nYour studio is ready.\n  Website:  {s.get('site') or '(not yet)'}\n  Helper:   open Claude Code, Codex or Antigravity in this folder and write: show me what is ready\n  Next:     docs/setup.md, station 100, and docs/daily.md for every day")
    return 1 if look and bad else 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
