#!/usr/bin/env python3
"""style.py : the look of one channel. It belongs to this channel alone: no other channel takes it over, and this one takes nothing from another.
  brain/style.json   what the tools check    brain/style.md   the look in words, for whoever makes and judges the pictures

  style.py                 the look of this channel
  style.py others          what the other channels look like, in one line each, so that a new look stays away from them
  style.py choose FILE     the owner has chosen: FILE is a folder with style.json and style.md. Refused if it is incomplete or too close to another channel
  style.py copy CHANNEL --words ".."   only when the owner has said in their own words that this channel shall look like that one: takes its look, its model reels and its examples

style.json:
  name       a few words the owner recognises                 maker    scene (Python, studio/film.py) | remotion (React, studio/remotion.py) | page (any web page: three.js, GSAP, SVG, canvas, studio/page.py) | own (another skill, the reel brings film/make.sh)
  pictures   what fills the frame: real photos and films, drawn people, paper, maps, 3D, only type ...
  movement   how it moves    ground  light, dark, colour of paper ...    type  the letters    colours  the few colours
  never      what must never appear
  ways       {"NAME": "one sentence"}: the kinds of film this channel makes, one is enough     where   folder with an example of each way, if there is one
  real       smallest share of the film that shows real photos, films or measurements, 0 to 1. 0: none needed
  voice      spoken (the studio speaks: cloned voice or ElevenLabs) | recorded (you record every reel yourself, studio/recorded.py) | none (music and text only)
  skills     names of skills in own/skills that must be read before a picture is made
  limits     only what differs from the usual: length [45, 70] seconds, words 165, pace [140, 185] words a minute, hook 3 seconds, hook_score 65, goodbye "follow" (a word the last line must have, "" for none), loop true, still 0.8
  plain      largest share that only plays or zooms    shows   shots whose picture tells the story by itself    shot, average   longest and average shot in seconds: [plain, built]"""
import json, os, pathlib, re, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config as C
WORDS, MAKERS = ('name', 'pictures', 'movement', 'ground', 'type', 'colours', 'never'), ('scene', 'remotion', 'page', 'own')
LIMITS = dict(length=[45, 70], words=165, pace=[140, 185], hook=3, hook_score=65, goodbye='follow', loop=True, still=.8)
USUAL = dict(maker='scene', ways={}, where='', skills=[], voice='spoken', real=0, plain=.34, plain_in={}, shows=6, shot=[5.2, 7], average=[3.3, 4.3])


def full(s): return dict(USUAL, **s, **{'limits': dict(LIMITS, **(s.get('limits') or {}))}) if 'limits' not in s else dict(USUAL, **{**s, 'limits': dict(LIMITS, **(s['limits'] or {}))})
def of(folder): f = pathlib.Path(folder)/'brain/style.json'; return full(json.loads(f.read_text())) if f.exists() else None
def limits(): return (mine() or full({}))['limits']
def mine(): return of(C.ROOT)
def others(): return {C.read(C.folder(c)/'channel.json', {}).get('name', c): s for c in C.CHANNELS if c != C.ID and (s := of(C.folder(c)))}
NONE = 'this channel has no look of its own yet. First the skill channel-look: the owner chooses one from real samples'


def wrong(s, near=None):
    """What is missing in a look, and where it comes too close to another channel."""
    E = [f'"{k}" is missing' for k in WORDS if len(str(s.get(k) or '').split()) < (1 if k in ('name', 'type') else 2)]
    if s.get('maker') not in MAKERS: E.append('maker must be one of: '+', '.join(MAKERS))
    if not s.get('ways') or not all(re.fullmatch(r'[a-z][a-z-]{1,20}', k) and len(str(v).split()) >= 4 for k, v in s['ways'].items()): E.append('"ways" needs at least one name with one sentence')
    if s.get('voice') not in ('spoken', 'recorded', 'none'): E.append('voice must be spoken, recorded or none')
    for k in s.get('skills') or []:
        if not (C.ROOT/'own/skills'/k/'SKILL.md').exists(): E.append(f'the skill {k} is not in own/skills')
    if set(s.get('limits') or {})-set(LIMITS): E.append('unknown limits: '+', '.join(sorted(set(s['limits'])-set(LIMITS))))
    for k in ('real', 'plain'):
        if not isinstance(s.get(k), (int, float)) or not 0 <= s[k] <= 1: E.append(f'"{k}" is a share between 0 and 1')
    bag = lambda q, k: {w for w in re.findall(r'[a-z]{3,}', str(q.get(k, '')).lower()) if w not in ('and', 'the', 'with', 'one', 'every', 'from', 'that')}
    for name, o in (near or {}).items():
        if s.get('copied_from') == name: continue    # the owner wanted exactly that
        same = [k for k in ('pictures', 'movement', 'ground', 'type', 'colours') if (a := bag(s, k)) and (b := bag(o, k)) and len(a & b)/min(len(a), len(b)) >= .5]
        if len(same) >= 2: E.append(f'too close to {name}: {", ".join(same)}')
        if set(s.get('ways') or {}) & set(o['ways']): E.append(f'the way "{sorted(set(s["ways"]) & set(o["ways"]))[0]}" belongs to {name}')
    return E


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        s = mine() or sys.exit('NO  '+NONE); print('\n'.join(f'{k:<9} {s[k]}' for k in (*WORDS[:-1], 'never', 'maker', 'real'))); print('ways'); [print(f'  {k}: {v}') for k, v in s['ways'].items()]
    elif a[0] == 'others': print('\n'.join(f"{n}: {o['name']}. {o['pictures']}; {o['movement']}; {o['ground']}; {o['type']}; {o['colours']}" for n, o in others().items()) or 'no other channel has a look yet')
    elif a[0] == 'choose':
        d = pathlib.Path(a[1]); f, m = d/'style.json', d/'style.md'; s = full(json.loads(f.read_text())); E = wrong(s, others())+([] if m.exists() and len(m.read_text().split()) >= 120 else ['style.md is missing or shorter than 120 words'])
        if E: sys.exit('NO  not taken:\n  - '+'\n  - '.join(E))
        B = C.ROOT/'brain'; B.mkdir(exist_ok=True); [shutil.copy2(p, B/p.name) for p in (f, m)]; print(f"{C.ME['name']} looks like this from now on: {s['name']}")
    elif a[0] == 'copy':
        w = a[a.index('--words')+1].strip() if '--words' in a[:-1] else ''; c = a[1] if len(a) > 1 else ''
        if c not in C.CHANNELS or c == C.ID: sys.exit('NO  which channel? '+', '.join(x for x in C.CHANNELS if x != C.ID))
        o = C.folder(c); name = C.read(o/'channel.json', {}).get('name', c); s = of(o) or sys.exit(f'NO  {name} has no look yet')
        if len(w.split()) < 3: sys.exit('NO  a look is copied only on the own words of the owner: --words "what they wrote"')
        B = C.ROOT/'brain'; (B/'level').mkdir(parents=True, exist_ok=True); s.update(copied_from=name, owner=w); (B/'style.json').write_text(json.dumps(s, indent=1, ensure_ascii=False)+'\n'); shutil.copy2(o/'brain/style.md', B/'style.md'); [shutil.copy2(p, B/'level'/p.name) for p in (o/'brain/level').glob('*.jpg')]
        if s['where'] and not (C.ROOT/s['where']).exists(): (C.ROOT/s['where']).symlink_to(os.path.relpath(next((d for d in (o/s['where'], C.TOP/s['where']) if d.exists()), C.TOP/s['where']), C.ROOT))
        print(f"{C.ME['name']} looks like {name} from now on, because the owner said: {w}")
    else: sys.exit(__doc__)
