#!/usr/bin/env python3
"""brainmap.py : what the studio is made of right now, read from its own files: agents, skills, engines, rules, what it has learned, and how every reel was made.
The website draws the living brain from it (cloud/site/brain). Nothing is written by hand, so the picture is always true.
  brainmap.py          shows it          (cloud.py brain sends it; the pulse does that by itself when something has changed)"""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config as C, engines as EN, learn as L, studio as S, style
STEP = {'fact-checker': ['facts'], 'viewer': ['viewer'], 'art-director': ['vision', 'final'], 'final-checker': ['picture', 'final'], 'topic-scout': ['topics'], 'insights-analyst': ['learn'], 'niche-watcher': ['research']}      # which station of a reel wakes which agent
plain = lambda s: re.sub(r'\s+', ' ', re.sub(r'[*`]', '', s)).strip()
name = lambda s: re.sub(r'^strange-', '', s).replace('-', ' ').capitalize()


def short(t, n=170):
    """The first sentence or two, without the owner's own words in quotes: those are nobody else's business."""
    t = re.sub(r'^\([^()]*(?:\([^()]*\)[^()]*)*\)\s*', '', plain(t)); t = re.sub(r'"[^"]*"', '…', t); t = re.sub(r'\s*\((?:owner|their words)[^)]*\)', '', t); out = ''
    for s in re.split(r'(?<=[.!?])\s+', t):
        if out and len(out)+len(s) > n: break
        out = (out+' '+s).strip()
    return out[:n+60]


def agents():
    out = []
    for f in sorted((C.TOP/'.claude/agents').glob('*.md')):
        d, _ = EN.front(f.read_text()); i = re.sub(r'^strange-', '', f.stem); out.append(dict(id=i, name=name(f.stem), text=short(d['description']), wakes=STEP.get(i, [])))
    return out


def skills(): return [dict(id=re.sub(r'^strange-', '', f.parent.name), name=name(f.parent.name), text=short(EN.front(f.read_text())[0]['description'])) for f in sorted((C.TOP/'.claude/skills').glob('*/SKILL.md'))]


def rules():
    out = []                                        # first the rules for every channel, then the channel's own: the same number replaces
    for f in (C.TOP/'rules.md', S.B/'rules.md'):
        g = None
        for l in f.read_text().splitlines() if f.exists() else []:
            if l.startswith('## '): g = next((x for x in out if x['name'] == l[3:].strip()), None) or out.append(dict(name=l[3:].strip(), items=[])) or out[-1]
            elif g and (m := re.match(r'- \*\*([A-Z]\d+)\*\*:?\s*(.*)', l)): g['items'] = [x for x in g['items'] if x['id'] != m[1]]+[dict(id=m[1], text=short(m[2]))]
    return [g for g in out if g['items']]


def reels():
    R, out = S.load('reels'), {}
    for n, r in R.items():
        f = S.REELS/n; m = L.made(n, r); g = L.S.REELS/n/'work/gate.json'; look = r.get('look') or {}
        x = dict(way=m.get('way'), idea=(look.get('idea') or '')[:200], first=(m.get('first') or '')[:140], opening=m.get('opening'), words=m.get('words'), sec=round(m['sec']) if m.get('sec') else None, liked=bool(r.get('liked')), steps=[s for s in S.STEPS if s in (r.get('steps') or {})])
        c = {}
        for k in ('facts', 'viewer', 'vision', 'stills', 'cinema', 'final'):
            q = f/f'checks/{k}.md'
            if q.exists(): t = q.read_text()[:400]; s = re.search(r'Score: (\d+)', t); c[k] = dict(ok='VERDICT: PASS' in t, score=int(s[1]) if s else None)
        x['checks'] = c; x['learn'] = r.get('learn') or None; out[n] = {k: v for k, v in x.items() if v not in (None, '', [], {})}
    return out


def look():
    s = style.mine(); return {k: s[k] for k in ('name', 'pictures', 'movement', 'ground', 'type', 'colours', 'never', 'maker')} | dict(ways=s['ways']) if s else None


def learning():
    M = L.load(); T = L.compare(S.load('reels')); e = M['experiment']; cut = lambda d: {k: d.get(k) for k in ('id', 'change', 'keep', 'why', 'measure', 'state', 'better', 'sure', 'since', 'closed') if d.get(k) is not None}
    return dict(counted=len(T), need=L.NEED, after=L.OLD, measures=L.MEASURES, experiment=dict(cut(e), reels=e.get('reels', []), of=L.TRY) if e else None, lessons=[dict(cut(l), count=l.get('count', 0)) for l in M['lessons']], dropped=[cut(d) for d in M['dropped'][-12:]], hunches=M['hunches'], question=M['question'], history=M['history'][-12:],
                leaves={k: v['leaves'][:3] for k, v in M['curves'].items()}, reels={n: x['rel'] for n, x in T.items()})


def build():
    f = S.B/'feedback.md'; now = EN.chosen()
    return dict(v=1, engine=now.id, engines=[dict(id=e.id, name=e.name, maker=e.maker, here=bool(e in EN.here()), on=e is now) for e in EN.ALL.values()], agents=agents(), skills=skills(), tools=len(list((C.TOP/'studio').glob('*.py'))), rules=rules(),
                taste=len(re.findall(r'^- 20', f.read_text(), re.M)) if f.exists() else 0, look=look(), learning=learning(), reels=reels())


if __name__ == '__main__': d = build(); print(json.dumps(d, indent=1, ensure_ascii=False)); print(f"{len(json.dumps(d))/1000:.0f} kB", file=sys.stderr)
