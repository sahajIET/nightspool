#!/usr/bin/env python3
"""channel.py : the channels of this studio.
  list                                   what is there
  new ID "NAME" --about ".." --topics ".." [--handle @x] [--language English] [--timezone Asia/Kolkata] [--audience ".."] [--places ".."] [--viewer ".."] [--owner EMAIL] [--only-here]
                                         a new channel: its own folder with rules, topics, reels and voice, and its place in the storeroom. Nothing is posted or switched on
The new channel gets its own keys (Instagram, YouTube, Gmail) and its own voice; it never sees the ones of another channel."""
import datetime, json, os, pathlib, re, shutil, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config as C
SHARED = ('studio', 'night', 'cloud', 'docs', '.claude', '.agents', '.codex', 'AGENTS.md', 'CLAUDE.md', 'rules.md')                  # the tools: links, so that every instruction works from inside the channel's folder. No examples: a look belongs to one channel (style.py)

KEEP = ('studio', 'night', 'cloud', 'docs', 'setup', 'templates', 'examples', 'channels', 'supabase', 'facts')      # with "home": "." in studio.json the channels lie next to these folders


def new(a):
    opt = lambda k, d='': a[a.index(k)+1] if k in a else d
    if len(a) < 2 or not opt('--about') or not opt('--topics'): sys.exit(__doc__)
    i, name = a[0], a[1].strip()
    if not re.fullmatch(r'[a-z][a-z0-9_]{2,30}', i): sys.exit('NO  the short name has 3 to 31 small letters or digits, for example tinyhistories')
    if i in C.CHANNELS: sys.exit(f'NO  {i} is there already')
    handle = opt('--handle', '@'+i); handle = handle if handle.startswith('@') else '@'+handle; tz = opt('--timezone', 'UTC')
    if not re.fullmatch(r'@[\w.]{2,30}', handle): sys.exit('NO  a handle looks like @name')
    try: __import__('zoneinfo').ZoneInfo(tz)
    except Exception: sys.exit(f'NO  {tz} is no time zone. For example Asia/Kolkata')
    me = dict(id=i, name=name, handle=handle, language=opt('--language', 'English'), about=opt('--about'), topics=opt('--topics'), audience=opt('--audience', 'people all over the world'), places=opt('--places', 'the world'),
              viewer=opt('--viewer', 'You are 24 and scroll at night with the phone in one hand.'), description_first=f'Subscribe to {name} for more.', first_comment_end='Subscribe for the next one.', goodbye_youtube=f'Subscribe to {name} for the next one. 🔔', goodbye_instagram=f'Follow {name} for the next one. 👀')
    first = not C.CHANNELS and '--in-folder' not in a; home = C.STUDIO.get('home', 'channels'); rel = '.' if first else i if home == '.' else f'{home}/{i}'; d = (C.TOP/rel).resolve()
    if home == '.' and not first and (d.exists() and any(x.name != '.DS_Store' for x in d.iterdir()) or i in KEEP): sys.exit(f'NO  there is a folder {i} in the studio already. Please take another short name')
    d.mkdir(parents=True, exist_ok=True); T = C.TOP/'templates/channel'; fresh = lambda t: re.sub(r'\{([A-Z]+)\}', lambda m: str(me.get(m[1].lower(), m[0])), t)
    if (d/'channel.json').exists(): sys.exit(f'NO  {d} holds a channel already')
    if '--only-here' not in a: row(me, tz, opt('--owner'))                    # the storeroom first: if it says no, nothing is left lying around here
    for f in T.rglob('*'):
        to = d/f.relative_to(T)
        if f.is_dir(): to.mkdir(parents=True, exist_ok=True)
        elif not to.exists(): to.parent.mkdir(parents=True, exist_ok=True); to.write_text(fresh(f.read_text()))
    R = C.TOP/'rules.md'; R.exists() or shutil.copy2(C.TOP/'templates/rules.md', R)      # the rules for every channel: made once, then they belong to the owner
    for x in ('reels', 'outputs', 'voice/recordings', 'voice/final', 'brain/diary'): (d/x).mkdir(parents=True, exist_ok=True)
    if d != C.TOP: [(d/x).symlink_to(os.path.relpath(C.TOP/x, d)) for x in SHARED if not (d/x).exists()]
    (d/'channel.json').write_text(json.dumps(me, indent=1, ensure_ascii=False)+'\n')
    s = dict(C.STUDIO); s['channels'] = dict(C.CHANNELS, **{i: rel}); f = pathlib.Path(os.environ.get('NIGHTSPOOL_STUDIO') or C.TOP/'studio.json'); q = f.with_suffix('.tmp'); q.write_text(json.dumps(s, indent=1, ensure_ascii=False)+'\n'); q.replace(f)
    print(f'{name} is ready in {d}\n\nNext, for this channel:\n  1. voice:      your own, cloned here: read {d}/voice/recording-guide.md, put the sample recordings into {d}/voice/recordings, then NIGHTSPOOL_CHANNEL={i} ./setup.sh voice\n                 or ElevenLabs: NIGHTSPOOL_CHANNEL={i} bash studio/connect-elevenlabs.sh, then turn it on under Settings, Voice\n  2. YouTube:    NIGHTSPOOL_CHANNEL={i} bash cloud/connect-youtube.sh\n  3. Instagram:  NIGHTSPOOL_CHANNEL={i} bash cloud/connect-instagram.sh channel\n  4. the night:  NIGHTSPOOL_CHANNEL={i} bash night/switch.sh on')


def row(me, tz, owner):
    import cloud
    cloud.K = cloud.key(); P = cloud.go('GET', '/rest/v1/people?select=id,email&order=created_at') or []; p = next((x for x in P if x['email'] == owner.lower()), None) if owner else P[0] if len(P) == 1 else None
    if not p: sys.exit('NO  who owns this channel? Add --owner EMAIL, an address that can log in to this studio' if not owner else f'NO  {owner} is not known here')
    if cloud.go('GET', f"/rest/v1/channels?id=eq.{me['id']}&select=id"): sys.exit(f"NO  the storeroom has a channel {me['id']} already")
    cloud.go('POST', '/rest/v1/channels', dict(id=me['id'], name=me['name'], handle=me['handle'], language=me['language'], timezone=tz, starts_on=str(datetime.date.today()+datetime.timedelta(7)), texts=dict(youtube=me['goodbye_youtube'], instagram=me['goodbye_instagram'])))      # the owner can move the first day in Settings; without a yes nothing goes out anyway
    cloud.go('POST', '/rest/v1/channel_people', dict(channel_id=me['id'], person_id=p['id'], role='owner', share=100))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['new']: new(a[1:])
    elif a[:1] == ['list']: [print(f"{i:<20} {(C.read(C.folder(i)/'channel.json') or {}).get('name', '?'):<26} {C.folder(i)}") for i in C.CHANNELS]
    else: sys.exit(__doc__)
