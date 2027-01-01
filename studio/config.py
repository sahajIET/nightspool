#!/usr/bin/env python3
"""config.py : the only place where the tools learn whose studio this is and which channel they work for.
  config.py              shows the studio, its channels and the one that is meant here
  config.py get NAME     one value of the channel, for shell scripts (id, folder, keys, label)
studio.json   (one per studio)   the address of its storeroom and website, its Gmail, and where each channel lives
channel.json  (one per channel)  name, language, what it is about, who watches it, how it says goodbye
Which channel? NIGHTSPOOL_CHANNEL says it, else the folder you stand in, else the first one in studio.json.
Where do new channels lie? In channels/ID, or next to the tools when studio.json says "home": "."."""
import json, os, pathlib, sys

TOP = pathlib.Path(__file__).resolve().parent.parent                          # the tools: studio, night, cloud, .claude. The same for every channel


def read(path, other=None):
    try: return json.loads(path.read_text())
    except FileNotFoundError: return other
    except ValueError as e: sys.exit(f'NO  {path.name} cannot be read: {e}')


STUDIO = read(pathlib.Path(os.environ.get('NIGHTSPOOL_STUDIO') or TOP/'studio.json'), {})
CHANNELS = STUDIO.get('channels') or {}


def which():
    c = os.environ.get('NIGHTSPOOL_CHANNEL')
    if c: return c if c in CHANNELS else sys.exit(f'NO  this studio has no channel "{c}". It has: {", ".join(CHANNELS) or "none yet"}')
    here = pathlib.Path.cwd().resolve()
    for i, folder in CHANNELS.items():
        f = (TOP/folder).resolve()
        if f != TOP and (here == f or f in here.parents): return i
    return next(iter(CHANNELS), '')


def folder(channel): return (TOP/CHANNELS[channel]).resolve() if channel in CHANNELS else TOP


ID = which()
ROOT = pathlib.Path(os.environ.get('NIGHTSPOOL_ROOT') or folder(ID))             # the channel's own things: brain, reels, outputs, voice
ME = dict(dict(id=ID, name=ID, handle='@'+ID, language='English', about='short films', topics='things worth telling', audience='people all over the world', places='the world', viewer=''), **(read(ROOT/'channel.json') or {}))
LOGS = ROOT/'night/logs' if ROOT == TOP or os.environ.get('NIGHTSPOOL_ROOT') else TOP/'night/logs'/ID
URL = f"https://{STUDIO['supabase']}.supabase.co" if STUDIO.get('supabase') else ''
KEYS = STUDIO.get('keychain', 'nightspool')                                   # the account name under which the Keychain keeps everything of this studio


def item(what, channel=None):
    """The name of a key in the Keychain. The storeroom's key belongs to the studio, the keys of the apps to one channel."""
    if what in ('supabase-key', 'supabase-db', 'token'): return f'{KEYS}-{what}'
    c = channel or ID; own = (read(folder(c)/'channel.json') or {}).get('keychain') if channel else ME.get('keychain')      # an older channel keeps the names it always had
    return f'{own}-{what}' if own else f'{KEYS}-{c}-{what}'


def label(what, channel=None):
    """The name of a job of macOS (launchd)."""
    c = channel or ID; own = (read(folder(c)/'channel.json') or {}).get('jobs') if channel else ME.get('jobs')
    return f'{own}.{what}' if own else f'nightspool.{c}.{what}'


def py(env):
    """The Python of one of the tool boxes (media, voice2, cut): inside this studio, or where the first studio keeps them."""
    for d in (TOP/'.envs', pathlib.Path.home()/'.claude/skill-envs'):
        if (d/env/'bin/python').exists(): return str(d/env/'bin/python')
    return str(TOP/'.envs'/env/'bin/python')


def fill(text, **more):
    """{NAME}, {ABOUT} ... in an instruction become the words of the channel."""
    for k, v in {**{k: v for k, v in ME.items() if isinstance(v, str)}, **more}.items(): text = text.replace('{'+k.upper()+'}', str(v))
    return text


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['get']: print({'id': ID, 'folder': ROOT, 'top': TOP, 'keys': KEYS, 'logs': LOGS, 'url': URL, 'site': STUDIO.get('site', ''), 'mail': STUDIO.get('mail', ''), 'ref': STUDIO.get('supabase', ''), 'others': '\n'.join(str(folder(c)) for c in CHANNELS if c != ID)}.get(a[1]) or (label(a[1][6:]) if a[1].startswith('label-') else py(a[1][3:]) if a[1].startswith('py-') else ME.get(a[1], '')))
    else: print(json.dumps(dict(studio={k: v for k, v in STUDIO.items() if k != 'channels'}, channels=CHANNELS, here=ID, folder=str(ROOT), me=ME), indent=1, ensure_ascii=False))
