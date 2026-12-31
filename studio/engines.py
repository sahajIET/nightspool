#!/usr/bin/env python3
"""engines.py : who does the thinking. Claude Code, Codex and Antigravity can all run this studio; everything else (tools, rules, voice, film, website) stays the same.

  engines.py                  which ones are on this Mac, which one is chosen
  engines.py use NAME         claude, codex or antigravity: from the next night on
  engines.py lock             shows the lock of the chosen one
  engines.py sync             writes the skills and agents for all three from the one place where they are kept (.claude/skills, .claude/agents)
  engines.py sync --check     only says whether they are in step

One lock for all: night/settings.json says which folders are shut and which websites are open. It is translated for each engine, and every night a locked session tries all doors before any work starts. One open door, no night."""
import datetime as dt, json, os, pathlib, re, shutil, subprocess, sys, tempfile, threading
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config as C
TOP, H = C.TOP, pathlib.Path.home()


def rules():
    """The lock as plain lists, read from night/settings.json. {STUDIO} is the real place of this studio."""
    s = json.loads((TOP/'night/settings.json').read_text().replace('/{STUDIO}', str(TOP)).replace('{STUDIO}', str(TOP))); f, n = s['sandbox']['filesystem'], s['sandbox']['network']
    return dict(shut=list(f['denyRead']), read=list(f['allowRead']), fixed=list(f['denyWrite']), write=['./reels', './brain', './outputs'], sites=list(n['allowedDomains']), never=list(n['deniedDomains']))


class Claude:
    id, name, maker, bin, site = 'claude', 'Claude Code', 'Anthropic', 'claude', 'https://code.claude.com/docs/en/setup'
    model, small, env = 'opus', 'haiku', dict(ENABLE_CLAUDEAI_MCP_SERVERS='false', CLAUDE_CODE_DISABLE_BACKGROUND_TASKS='1', BASH_DEFAULT_TIMEOUT_MS='1200000', BASH_MAX_TIMEOUT_MS='3600000')
    login = ['claude', 'auth', 'login']
    def session(s, prompt, lock, model=None, effort='high', turns=400, out=None, tools='Bash,Read,Edit,Write,WebSearch,WebFetch,Skill,Agent'):
        return ['claude', '-p', prompt, '--model', model or s.model, *(['--effort', effort] if effort else []), '--settings', str(lock), '--permission-mode', 'dontAsk', '--setting-sources', 'project', '--strict-mcp-config', '--tools', tools, '--max-turns', str(turns), '--output-format', 'json']
    def lock(s, file, extra): return file, {}                                     # night.py writes the file itself: it is Claude's own format
    def locked(s, file):
        q = json.loads(pathlib.Path(file).read_text()); b = q.get('sandbox', {}); return bool(b.get('enabled') and b.get('failIfUnavailable') and not b.get('allowUnsandboxedCommands', True) and b.get('network', {}).get('strictAllowlist') and q['permissions'].get('defaultMode') == 'dontAsk')
    def read(s, text, out=None):
        try: d = json.loads(text)
        except ValueError: return dict(ok=False, text='', turns='?', written=0, refused=0, limit=False, empty=True)
        r = str(d.get('result') or ''); bad = bool(d.get('is_error')); return dict(ok=not bad, text=r, turns=d.get('num_turns', '?'), written=(d.get('usage') or {}).get('output_tokens') or 0, refused=len(d.get('permission_denials') or []), limit=bool(bad and re.search(r'limit', r, re.I) and 'max' not in str(d.get('subtype'))), empty=not d)
    def ask(s, prompt, model='sonnet', t=240):
        with tempfile.TemporaryDirectory() as d: p = subprocess.run(['claude', '-p', '--model', model, '--tools', '', '--strict-mcp-config', '--setting-sources', '', '--max-turns', '1', '--output-format', 'json'], input=prompt, capture_output=True, text=True, timeout=t, cwd=d)
        return p.stdout
    def signed(s):
        d = json.loads(subprocess.run(['claude', 'auth', 'status'], capture_output=True, text=True, timeout=40).stdout or '{}'); return {'in': bool(d.get('loggedIn')), 'by': 'plan' if d.get('authMethod') == 'claude.ai' else 'key', 'plan': str(d.get('planTier') or d.get('subscriptionType') or '')[:20], 'ends': str(d.get('loginExpiresAt') or '')[:24]}


def window(minutes): return 'five' if minutes and minutes <= 600 else 'week' if minutes and minutes >= 5*1440 else None


def toml(v):
    if isinstance(v, bool): return 'true' if v else 'false'
    if isinstance(v, dict): return '{'+', '.join(f'{json.dumps(str(k))} = {toml(x)}' for k, x in v.items())+'}'
    return json.dumps(v)


class Codex:
    """Permission profiles: https://developers.openai.com/codex/permissions . Everything is handed over on the command line, so nothing in the person's own Codex settings changes."""
    id, name, maker, bin, site = 'codex', 'Codex', 'OpenAI', 'codex', 'https://developers.openai.com/codex/cli'
    model, small, env = None, None, {}
    login = ['codex', 'login']
    def profile(s, extra=None):
        r, x = rules(), extra or {}; full = lambda p: str(TOP/p[2:]) if p.startswith('./') else p; f = {':root': 'read', ':tmpdir': 'write', ':slash_tmp': 'write'}
        f.update({full(p): 'deny' for p in r['shut']+['~/.codex', '~/.agents']+x.get('shut', [])}); f.update({p: 'read' for p in r['read']}); root = pathlib.Path(x.get('root', TOP))
        f.update({str(root/p[2:]): 'write' for p in r['write']}); f.update({full(p) if full(p) != p or p.startswith(('/', '~')) else p: 'read' for p in r['fixed']+x.get('fixed', [])}); f[str(root/'brain/rules.md')] = 'read'
        return dict(filesystem=f, network=dict(enabled=True, domains={**{d: 'allow' for d in r['sites']}, **{d: 'deny' for d in r['never']}}))
    def flags(s, extra=None):
        out = ['-c', 'default_permissions="nightspool"', '-c', 'features.network_proxy=true', '-c', 'approval_policy="never"', '-c', 'web_search="live"']
        p = s.profile(extra); return out+['-c', f"permissions.nightspool.filesystem={toml(p['filesystem'])}", '-c', f"permissions.nightspool.network={toml(p['network'])}"]
    def lock(s, file, extra): return s.flags(extra), {}
    def locked(s, lock): return 'default_permissions="nightspool"' in lock and any(x.startswith('permissions.nightspool.filesystem=') and '"deny"' in x for x in lock) and 'approval_policy="never"' in lock
    def session(s, prompt, lock, model=None, effort='high', turns=400, out=None, tools=''):
        return ['codex', 'exec', '--json', '--ephemeral', '--ignore-user-config', '--skip-git-repo-check', *lock, *(['-c', f'model_reasoning_effort="{effort}"'] if effort else []), *(['--model', model] if model else []), *(['-o', str(out)] if out else []), prompt]
    def read(s, text, out=None):
        E = [json.loads(l) for l in text.splitlines() if l.startswith('{')]; bad = [e for e in E if e.get('type') in ('turn.failed', 'error')]; done = [e for e in E if e.get('type') == 'turn.completed']
        say = pathlib.Path(out).read_text() if out and pathlib.Path(out).exists() else next((e['item'].get('text', '') for e in reversed(E) if e.get('type') == 'item.completed' and (e.get('item') or {}).get('type') == 'agent_message'), ''); why = json.dumps(bad[-1])[:300] if bad and not done else ''
        return dict(ok=bool(done) and not why, text=why or say, turns=len(done) or '?', written=sum((e.get('usage') or {}).get('output_tokens') or 0 for e in done), refused=0, limit=bool(why and re.search(r'limit|quota', why, re.I)), empty=not E)
    def ask(s, prompt, model=None, t=240):
        with tempfile.TemporaryDirectory() as d: o = pathlib.Path(d)/'o'; p = subprocess.run(['codex', 'exec', '--ephemeral', '--ignore-user-config', '--skip-git-repo-check', '--sandbox', 'read-only', '-c', 'approval_policy="never"', '-c', 'web_search="disabled"', '-c', 'features.shell_tool=false', '-o', str(o), '-'], input=prompt, capture_output=True, text=True, timeout=t, cwd=d); r = o.read_text() if o.exists() else ''
        return json.dumps(dict(result=r, is_error=p.returncode != 0 or not r))
    def limits(s, t=25):
        """Codex tells its own limits (account/rateLimits/read of its app-server). It starts no work and costs nothing."""
        p = subprocess.Popen(['codex', 'app-server'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True); stop = threading.Timer(t, p.kill); stop.start()
        try:
            for m in (dict(method='initialize', id=1, params=dict(clientInfo=dict(name='nightspool', title='Nightspool', version='1'))), dict(method='initialized'), dict(method='account/rateLimits/read', id=2)): p.stdin.write(json.dumps(m)+'\n')
            p.stdin.flush()
            for l in p.stdout:
                d = json.loads(l) if l.startswith('{') else {}
                if d.get('id') == 2: return s.left(d.get('result'))
        except (OSError, ValueError): pass
        finally: stop.cancel(); p.kill()
    def left(s, r):
        out = {}
        for w in ((r or {}).get('rateLimits') or {}).get('primary'), ((r or {}).get('rateLimits') or {}).get('secondary'):
            k = window((w or {}).get('windowDurationMins'))
            if k: out[k] = dict(used=int(w['usedPercent']), resets=dt.datetime.fromtimestamp(w['resetsAt'], dt.timezone.utc).isoformat() if w.get('resetsAt') else None)
        return out or None
    def signed(s): p = subprocess.run(['codex', 'login', 'status'], capture_output=True, text=True, timeout=40); t = (p.stdout+p.stderr).strip(); return {'in': p.returncode == 0, 'by': 'key' if 'api key' in t.lower() else 'plan', 'plan': '', 'ends': ''}


class Antigravity:
    """Rules in its settings file: https://antigravity.google/docs/permissions . It knows only one settings file per home folder, so the night has a home of its own (night/logs/.antigravity) and the person's own Antigravity stays as it is."""
    id, name, maker, bin, site = 'antigravity', 'Antigravity', 'Google', 'agy', 'https://antigravity.google/docs/install'
    model, small, env = None, None, {}
    home = TOP/'night/logs/.antigravity'
    login = ['agy']                                                               # a normal start asks for the Google account
    def settings(s, extra=None):
        r, x = rules(), extra or {}; root = pathlib.Path(x.get('root', TOP)); full = lambda p: str(TOP/p[2:]) if p.startswith('./') else str(H/p[2:]) if p.startswith('~/') else p
        allow = [f'read_file({full(p)})' for p in r['read']]+[f'write_file({root/p[2:]})' for p in r['write']]+[f"read_url({d.lstrip('*.')})" for d in r['sites']]; deny = [f'read_file({full(p)})' for p in r['shut']+x.get('shut', []) if full(p) not in map(str, TOP.parents)]+[f'write_file({full(p)})' for p in r['fixed']+x.get('fixed', [])]+[f"read_url({d.lstrip('*.')})" for d in r['never']]+['command(security)', 'command(git push)', 'command(git commit)', 'mcp(*)', 'unsandboxed(*)']
        return dict(enableTerminalSandbox=True, toolPermission='proceed-in-sandbox', agentMode='', trustedWorkspaces=[str(root)], permissions=dict(allow=allow, deny=deny))
    def lock(s, file, extra):
        f = s.home/'.gemini/antigravity-cli/settings.json'; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(s.settings(extra), indent=1)); return f, dict(HOME=str(s.home))
    def locked(s, file): q = json.loads(pathlib.Path(file).read_text()); return bool(q.get('enableTerminalSandbox') and q.get('toolPermission') == 'proceed-in-sandbox' and 'unsandboxed(*)' in q['permissions']['deny'])
    def session(s, prompt, lock, model=None, effort='high', turns=400, out=None, tools=''): return ['agy', '-p', prompt, '--sandbox', '--mode', 'default', '--output-format', 'json', *(['--effort', effort] if effort else []), *(['--model', model] if model else [])]
    def read(s, text, out=None):
        try: d = json.loads(text.strip().splitlines()[-1])
        except (ValueError, IndexError): return dict(ok=False, text='', turns='?', written=0, refused=0, limit=False, empty=True)
        ok = d.get('status') == 'SUCCESS'; t = str(d.get('response') if ok else d.get('error') or d.get('status')); return dict(ok=ok, text=t, turns=d.get('num_turns', '?'), written=(d.get('usage') or {}).get('output_tokens') or 0, refused=0, limit=bool(not ok and re.search(r'limit|quota', t, re.I)), empty=False)
    def ask(s, prompt, model=None, t=240):
        with tempfile.TemporaryDirectory() as d: p = subprocess.run(['agy', '-p', prompt, '--sandbox', '--mode', 'default', '--output-format', 'json'], capture_output=True, text=True, timeout=t, cwd=d); r = s.read(p.stdout)
        return json.dumps(dict(result=r['text'], is_error=not r['ok']))
    def limits(s, t=40):
        """agy usage --json: one row per limit, with how much is left and when it begins anew (https://antigravity.google/docs/cli/commands/usage). Not with a Gemini API key."""
        p = subprocess.run(['agy', 'usage', '--json'], capture_output=True, text=True, timeout=t); return s.left(json.loads(p.stdout)) if p.returncode == 0 and p.stdout.strip() else None
    def left(s, d):
        """The page does not describe the names in the answer, so they are looked for: a row that speaks of five hours or a week, and a share that is left. Of several model groups the Gemini one counts. Anything unclear: no number."""
        rows, out = [], {}
        def walk(x, above=''):
            if isinstance(x, list): [walk(y, above) for y in x]
            elif isinstance(x, dict):
                here = above+' '+' '.join(str(v) for v in x.values() if isinstance(v, str)); left = next((v for k, v in x.items() if re.search(r'remain|left', k, re.I) and isinstance(v, (int, float, str)) and re.fullmatch(r'\s*\d+(\.\d+)?\s*%?\s*', str(v))), None)
                if left is not None: rows.append((here.lower(), left, next((v for k, v in x.items() if re.search(r'reset', k, re.I) and re.match(r'20\d\d-\d\d-\d\dT', str(v))), None)))
                for k, v in x.items(): isinstance(v, (dict, list)) and walk(v, here+' '+k)
        walk(d); rows.sort(key=lambda r: 'gemini' not in r[0])
        for text, left, back in rows:
            k = 'five' if re.search(r'\b(5|five)[ -]?h', text) else 'week' if 'week' in text else None; n = float(re.sub(r'[^\d.]', '', str(left))); n = n*100 if n <= 1 and '%' not in str(left) else n
            if k and k not in out and n <= 100: out[k] = dict(used=round(100-n), resets=back)
        return out or None
    def signed(s): return {'in': bool(shutil.which('agy')) or None, 'by': 'plan', 'plan': '', 'ends': ''}      # it has no command that tells; the first session of the night does


ALL = {e.id: e for e in (Claude(), Codex(), Antigravity())}
def chosen(): return ALL.get(os.environ.get('NIGHTSPOOL_ENGINE') or C.STUDIO.get('engine') or 'claude') or sys.exit(f"NO  unknown engine. There are: {', '.join(ALL)}")
def here(): return [e for e in ALL.values() if shutil.which(e.bin)]


# ---------------------------------------------------------------- one source, three readers
MADE = 'Made by studio/engines.py from {src}. Change it there, then run: python3 studio/engines.py sync'
def front(t):
    m = re.match(r'---\n(.*?)\n---\n', t, re.S); return {k.strip(): v.strip() for k, v in (l.split(':', 1) for l in m[1].splitlines() if ':' in l)}, t[m.end():]
def copies():
    """{path: text} of everything Codex and Antigravity read. Both know .agents/skills; agents are written differently in each."""
    out = {}
    for f in sorted((TOP/'.claude/skills').glob('*/**/*')):
        if f.is_file() and f.suffix in ('.md', '.txt', '.json', '.py', '.sh'): out['.agents/skills/'+f.relative_to(TOP/'.claude/skills').as_posix()] = f.read_text()
    for f in sorted((TOP/'.claude/agents').glob('*.md')):
        d, body = front(f.read_text()); src = MADE.format(src=f'.claude/agents/{f.name}')
        out[f'.agents/agents/{f.name}'] = f"---\nname: {d['name']}\ndescription: {json.dumps(d['description'], ensure_ascii=False)}\nmodel: inherit\n---\n<!-- {src} -->\n{body}"
        out[f'.codex/agents/{f.stem}.toml'] = f'# {src}\nname = {json.dumps(d["name"])}\ndescription = {json.dumps(d["description"], ensure_ascii=False)}\ndeveloper_instructions = {json.dumps(body.strip(), ensure_ascii=False)}\n'
    return out
def sync(check=False):
    W = copies(); have = {p.relative_to(TOP).as_posix() for d in ('.agents/skills', '.agents/agents', '.codex/agents') for p in (TOP/d).rglob('*') if p.is_file() and p.name != '.DS_Store'}
    diff = [p for p, t in W.items() if p not in have or (TOP/p).read_text() != t]+sorted(have-set(W))
    if check: return diff
    for p, t in W.items(): (TOP/p).parent.mkdir(parents=True, exist_ok=True); (TOP/p).write_text(t)
    for p in have-set(W): (TOP/p).unlink()
    return diff


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        for e in ALL.values(): print(f"{'*' if e is chosen() else ' '} {e.name:<12} {e.maker:<10} {'on this Mac' if shutil.which(e.bin) else 'not here: '+e.site}")
    elif a[0] == 'use':
        if a[1] not in ALL: sys.exit(f"NO  there are: {', '.join(ALL)}")
        if not shutil.which(ALL[a[1]].bin): sys.exit(f"NO  {ALL[a[1]].name} is not on this Mac yet: {ALL[a[1]].site}")
        f = pathlib.Path(os.environ.get('NIGHTSPOOL_STUDIO') or TOP/'studio.json'); d = json.loads(f.read_text()); d['engine'] = a[1]; f.write_text(json.dumps(d, indent=1, ensure_ascii=False)+'\n'); print(f'{ALL[a[1]].name} does the thinking from now on')
    elif a[0] == 'lock': e = chosen(); print(json.dumps(e.profile() if e.id == 'codex' else e.settings() if e.id == 'antigravity' else rules(), indent=1))
    elif a[0] == 'sync': d = sync('--check' in a); print('\n'.join(d) or 'all three read the same'); sys.exit(1 if d and '--check' in a else 0)
    else: sys.exit(__doc__)
