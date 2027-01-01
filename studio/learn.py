#!/usr/bin/env python3
"""learn.py : the studio learns from its own numbers, one change at a time, again and again.

  numbers of posted reels -> what worked -> one experiment -> the next reels carry it out -> their numbers decide -> keep it or drop it -> next experiment

  learn.py table               every posted reel: how it was made, next to what it did
  learn.py update              after new numbers: closes experiments, checks old lessons again, writes brain/playbook.md
  learn.py due                 YES if there is something new to think about (at least 5 reels with numbers from both apps, 72 hours old)
  learn.py propose FILE.json   takes the next experiment from the insights analyst, after checking it
  learn.py stop ID             the owner does not want this experiment or lesson. It never comes back
  learn.py curves              where people leave, second by second (YouTube). Needs the internet and the key

Every new reel reads brain/playbook.md. The owner's rules (rules.md for every channel, brain/rules.md for this one) always stand above it."""
import datetime as dt, json, math, pathlib, random, re, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import studio as S
FILE, BOOK = S.B/'learning.json', S.B/'playbook.md'
NEED, OLD = 5, 72                                    # reels before the first conclusion, hours before a number counts
MEASURES = {                                         # what a number means in simple words, and which part of a reel it judges
    'opening': 'people who stay after the first seconds', 'hold': 'how much of the film is watched', 'send': 'sent to a friend, per 1,000 views',
    'follow': 'new followers, per 1,000 views', 'reach': 'views'}
PART = {'opening': 'the first line and the first picture', 'hold': 'the middle: pace, order, turns', 'send': 'the moment worth sharing', 'follow': 'the last line', 'reach': 'topic, title and cover'}
TRY, MOST = 3, 6                                     # an experiment is judged after 3 reels, at the latest after 6
now = lambda: dt.datetime.now().isoformat(timespec='minutes')


# ---------------------------------------------------------------- from raw numbers to comparable ones
def rates(app, n, sec):
    """One app's raw numbers of one reel as the five measures. What an app does not tell is left out."""
    v = n.get('views') or 0; out = {'reach': v}
    if v < 1: return {}
    if app == 'youtube':
        if 'engagedViews' in n: out['opening'] = min(100, 100*n['engagedViews']/v)
        if n.get('averageViewPercentage'): out['hold'] = n['averageViewPercentage']
        elif n.get('watch') and sec: out['hold'] = 100*n['watch']/sec
        if 'subscribersGained' in n or 'follows' in n: out['follow'] = 1000*n.get('subscribersGained', n.get('follows', 0))/v
    else:
        if 'skip' in n: out['opening'] = 100-n['skip']
        if n.get('watch') and sec: out['hold'] = 100*n['watch']/sec
        if 'follows' in n: out['follow'] = 1000*n['follows']/v
    if 'sends' in n or 'shares' in n: out['send'] = 1000*n.get('sends', n.get('shares', 0))/v
    return out


def newest(rows, app, age=OLD):
    """The first reading that is old enough, so every reel is judged at the same age."""
    R = sorted((r for r in rows if r['on'] == app and r['age'] >= age), key=lambda r: r['age']); return R[0] if R else None


def opening_kind(line):
    w = re.findall(r"[a-z0-9']+", line.lower())
    return 'a question' if line.strip().endswith('?') else 'a number' if re.search(r'\d|\b(two|three|four|five|six|seven|eight|nine|ten|hundred|thousand|million)\b', line.lower()) else 'speaks to you' if {'you', 'your'} & set(w) else 'a plain statement'


def made(n, r):
    """How a reel was made, as far as the files tell."""
    f = S.REELS/n; b = r.get('brought') or {}; out = {k: v for k, v in dict(sec=b.get('sec'), first=b.get('first'), opening=opening_kind(b['first']) if b.get('first') else None).items() if v}
    try: J = json.loads((f/'script.json').read_text()); a = J['segments'][0]['text']; out.update(first=a, opening=opening_kind(a), words=sum(len(s['text'].split()) for s in J['segments']))
    except (OSError, ValueError, KeyError, IndexError): pass
    try: out['way'] = json.loads((f/'vision.json').read_text()).get('way')
    except (OSError, ValueError): pass
    try: out['sec'] = json.loads((f/'audio/timing.json').read_text())['total']
    except (OSError, ValueError, KeyError): pass
    at = [p['at'] for p in (r.get('posted') or {}).values() if p.get('at')]
    if at: t = dt.datetime.fromisoformat(min(at)); out.update(day=t.strftime('%A'), hour='morning' if t.hour < 12 else 'afternoon' if t.hour < 17 else 'evening', posted=min(at))
    return out


def compare(R):
    """{reel: {'made':…, 'apps': {app: rates}, 'rel': {measure: how it did against our own usual reel, 1.0 = usual}}} for reels with old enough numbers from both apps.
    A reel with few views is pulled towards the usual value, so that 3 lucky viewers never look like a discovery."""
    out = {}
    for n, r in R.items():
        rows = r.get('numbers') or []; m = made(n, r); P = {a: newest(rows, a) for a in ('instagram', 'youtube')}
        if not all(P.values()): continue
        out[n] = dict(made=m, apps={a: rates(a, p['n'], m.get('sec')) for a, p in P.items()}, title=r.get('title', n), learn=r.get('learn') or {})
    for k in MEASURES:
        usual = {a: st.median(v) if (v := [x['apps'][a][k] for x in out.values() if k in x['apps'][a]]) else None for a in ('instagram', 'youtube')}
        for x in out.values():
            q = []
            for a, u in usual.items():
                v = x['apps'][a].get(k)
                if v is None or not u: continue
                views = x['apps'][a]['reach']; q.append(v/u if k == 'reach' else (v*views+u*100)/(views+100)/u)
            if q: x.setdefault('rel', {})[k] = round(math.exp(sum(math.log(max(z, .02)) for z in q)/len(q)), 3)
        for x in out.values(): x.setdefault('rel', {})
    return dict(sorted(out.items(), key=lambda z: z[1]['made'].get('posted') or z[0]))


def judge(after, before):
    """(how many times better, how sure 0 to 1). Drawn 2,000 times from what we have, always with the same dice."""
    if not after or not before: return None, None
    mean = lambda L: math.exp(sum(math.log(max(x, .02)) for x in L)/len(L)); d = random.Random(7); wins = 0
    for _ in range(2000): a, b = mean([d.choice(after) for _ in after]), mean([d.choice(before) for _ in before]); wins += 1 if a > b else .5 if a == b else 0
    return round(mean(after)/mean(before), 2), round(wins/2000, 2)


def verdict(after, before, last):
    x, p = judge(after, before)
    if x is None or len(after) < TRY: return 'running', x, p
    if p >= .85 and x >= 1.08: return 'helped', x, p
    if p <= .15 and x <= .93: return 'hurt', x, p
    return ('no difference' if len(after) >= last else 'running'), x, p


# ---------------------------------------------------------------- the memory of the loop
def load(): return json.loads(FILE.read_text()) if FILE.exists() else dict(experiment=None, lessons=[], dropped=[], hunches=[], question='', curves={}, thought=[], history=[])
def save(M): FILE.write_text(json.dumps(M, indent=1, ensure_ascii=False)+'\n')
def note(M, t): M['history'].append(dict(at=now(), text=t)); M['history'] = M['history'][-60:]; print(t)
def group(T, i): return [n for n, x in T.items() if i in [x['learn'].get('experiment'), *(x['learn'].get('lessons') or [])]]


def update(M, T):
    """Closes what can be closed. This is where the studio corrects itself."""
    e = M.get('experiment')
    if e:
        mine = group(T, e['id']); base = [n for n in e['before'] if n in T]; k = e['measure']; pick = lambda L: [T[n]['rel'][k] for n in L if k in T[n]['rel']]
        s, x, p = verdict(pick(mine), pick(base), MOST); e.update(reels=mine, better=x, sure=p)
        if s != 'running':
            M['experiment'] = None; e.update(state=s, closed=now()); worse = [m for m in MEASURES if m != k and (z := judge([T[n]['rel'][m] for n in mine if m in T[n]['rel']], [T[n]['rel'][m] for n in base if m in T[n]['rel']])) and z[0] and z[0] < .8 and z[1] <= .15]
            if s == 'helped' and not worse: M['lessons'].append(dict(e, state='holds')); note(M, f"Kept: {e['change']} ({MEASURES[k]}: {x} times the usual, {len(mine)} reels)")
            else: M['dropped'].append(dict(e, state=s if s != 'helped' else 'cost too much: '+', '.join(MEASURES[m] for m in worse))); note(M, f"Dropped: {e['change']} ({M['dropped'][-1]['state']}, {len(mine)} reels)")
    for l in list(M['lessons']):                     # a lesson is never finished: the last 5 reels that used it must still be better than the ones before it
        mine = group(T, l['id'])[-5:]; k = l['measure']; x, p = judge([T[n]['rel'][k] for n in mine if k in T[n]['rel']], [T[n]['rel'][k] for n in l['before'] if n in T and k in T[n]['rel']]); l.update(better=x if x else l.get('better'), sure=p if p is not None else l.get('sure'), count=len(group(T, l['id'])))
        if x and len(mine) >= 4 and x < 1:
            if l['state'] == 'doubtful' and l.get('doubt') != mine: M['lessons'].remove(l); M['dropped'].append(dict(l, state='stopped working', closed=now())); note(M, f"Dropped: {l['change']} (it stopped working)")
            elif l['state'] != 'doubtful': l.update(state='doubtful', doubt=mine); note(M, f"In doubt: {l['change']}")
        elif x and x >= 1.03 and l['state'] == 'doubtful': l['state'] = 'holds'; l.pop('doubt', None)
    return M


def due(M, T): return len(T) >= NEED and not M.get('experiment') and sorted(T) != M.get('thought')


def propose(M, T, q):
    """The analyst's proposal becomes the running experiment, if it is one clear change with one number that decides."""
    x = q.get('experiment') or {}; bad = []
    if len(T) < NEED: bad.append(f'only {len(T)} reels have numbers from both apps, {NEED} are needed')
    if M.get('experiment'): bad.append('an experiment is still running: '+M['experiment']['change'])
    if x.get('measure') not in MEASURES: bad.append('measure must be one of: '+', '.join(MEASURES))
    for k, top in (('change', 160), ('keep', 200), ('why', 300)):
        if not 8 <= len(str(x.get(k, '')).strip()) <= top: bad.append(f'"{k}" is missing or longer than {top} letters')
    if re.search(r'\b(and also|as well as)\b', str(x.get('change', ''))): bad.append('one change at a time')
    old = {re.sub(r'\W+', ' ', d['change'].lower()).strip() for d in M['dropped']}
    if re.sub(r'\W+', ' ', str(x.get('change', '')).lower()).strip() in old: bad.append('this was tried and dropped already')
    if bad: raise ValueError('; '.join(bad))
    i = f"e{1+max([int(z['id'][1:]) for z in [*M['lessons'], *M['dropped']]]+[0])}"
    M['experiment'] = dict(id=i, change=x['change'].strip(), keep=x['keep'].strip(), why=x['why'].strip(), measure=x['measure'], since=now(), before=[n for n in T][-6:], reels=[], state='running')
    M['hunches'] = [str(t)[:200] for t in q.get('hunches', [])][:5]; M['question'] = str(q.get('question', ''))[:300]; M['thought'] = sorted(T); note(M, f"New experiment: {x['change'].strip()}"); return M


def stop(M, i):
    e = M.get('experiment')
    if e and e['id'] == i: M['experiment'] = None; M['dropped'].append(dict(e, state='the owner stopped it', closed=now())); note(M, f"The owner stopped: {e['change']}"); return True
    for l in M['lessons']:
        if l['id'] == i: M['lessons'].remove(l); M['dropped'].append(dict(l, state='the owner stopped it', closed=now())); note(M, f"The owner stopped: {l['change']}"); return True
    return False


# ---------------------------------------------------------------- where people leave
def leaves(curve, lines, total):
    """The lines that lose most people per second, from YouTube's curve of the film (100 values, 1.0 = everybody)."""
    if len(curve) < 20 or not lines: return []
    at = lambda s: curve[min(len(curve)-1, max(0, int(s/total*len(curve))))]; L = []
    for a, b in zip(lines, lines[1:]+[None]): t0, t1 = a['start'], b['start'] if b else total; t1 > t0 and L.append((round((at(t0)-at(t1-.01))/max(.8, t1-t0)*100, 1), round(t0, 1), a['text']))
    return [dict(lost=x, at=t, line=s) for x, t, s in sorted(L, reverse=True)[:3] if x > 0]


def curves(M, R):
    import youtube as Y; n = 0
    for k, r in R.items():
        p = (r.get('posted') or {}).get('youtube')
        if not p or k in M['curves'] and M['curves'][k].get('age', 0) >= OLD: continue
        age = (dt.datetime.now()-dt.datetime.fromisoformat(p['at'])).total_seconds()/3600; i = re.search(r'([\w-]{11})$', p['url'])
        if age < 24 or not i: continue
        try: a = Y.go('GET', f"https://youtubeanalytics.googleapis.com/v2/reports?ids=channel==MINE&startDate={p['at'][:10]}&endDate={dt.date.today()}&metrics=audienceWatchRatio&dimensions=elapsedVideoTimeRatio&filters=video=={i[1]}"); c = [float(x[1]) for x in (a[0] if isinstance(a, tuple) else a).get('rows') or []]
        except Exception as e: print(f'{k}: no curve yet ({str(e)[:120]})'); continue
        try: T = json.loads((S.REELS/k/'audio/timing.json').read_text())
        except (OSError, ValueError): continue
        if len(c) >= 20: M['curves'][k] = dict(age=round(age), leaves=leaves(c, T['lines'], T['total'])); n += 1
    print(f'{n} new curves'); return M


# ---------------------------------------------------------------- what every new reel reads
def book(M, T):
    L = ['# The playbook: what our own numbers say', '', 'Written by `studio/learn.py` after every new number. Read it before topics, script and picture. `rules.md` stands above it.', '']
    if len(T) < NEED: L += [f'**Not enough numbers yet: {len(T)} of {NEED} reels** have numbers from both apps that are {OLD} hours old. Until then `rules.md`, `feedback.md` and `lessons.md` decide.', '']
    e = M.get('experiment')
    if e: L += ['## Do this in the next reel (running experiment)', f"**{e['change']}**", f"- Stays the same: {e['keep']}", f"- Why: {e['why']}", f"- Decided by: {MEASURES[e['measure']]}. {len(e.get('reels', []))} of {TRY} reels are in.", '- Write into `plan.test` of `script.json` how this reel carries it out, or `no: ` and the reason. Only one of the two is honest, and only reels that really do it count.', '']
    L += ['## Keep doing (it worked, and is checked again with every reel)', *([f"- {l['change']} ({MEASURES[l['measure']]}: {l.get('better') or '?'} times the usual{', in doubt right now' if l['state'] == 'doubtful' else ''})" for l in M['lessons']] or ['- Nothing proven yet.']), '']
    if M['dropped']: L += ['## Tried and dropped', *[f"- {d['change']} ({d['state']})" for d in M['dropped'][-12:]], '']
    W = [(k, x) for k, v in M['curves'].items() for x in v['leaves'][:1]]
    if W: L += ['## Where people left', *[f"- {k}, at {x['at']:.0f} s: \"{x['line']}\"" for k, x in W[-8:]], '']
    if len(T) >= 3:
        L += ['## Our reels against our own usual (1.0)', '| Reel | '+' | '.join(MEASURES)+' |', '|---|'+'---|'*len(MEASURES)] + [f"| {x['title'][:48]} | "+' | '.join(f"{x['rel'][k]:.2f}" if k in x['rel'] else '-' for k in MEASURES)+' |' for x in T.values()] + ['']
    if M['hunches']: L += ['## Hunches (too few reels to know)', *[f'- {h}' for h in M['hunches']], '']
    BOOK.write_text('\n'.join(L).rstrip()+'\n')


def table(T):
    if not T: return print('no reel has numbers from both apps that are 72 hours old yet')
    for n, x in T.items(): print(f"{n}\n   made: "+', '.join(f'{k} {v}' for k, v in x['made'].items() if k in ('opening', 'way', 'sec', 'words', 'day', 'hour'))+f"\n   first line: {x['made'].get('first', '?')}\n   against our usual: "+', '.join(f'{k} {v:.2f}' for k, v in x['rel'].items())+''.join(f"\n   {a}: "+', '.join(f'{k} {v:.1f}' for k, v in q.items()) for a, q in x['apps'].items()))
    print('\nSplits, only a hint while the groups are small:')
    for k in ('opening', 'way', 'hour', 'day'):
        G = {}
        for x in T.values(): x['made'].get(k) and G.setdefault(x['made'][k], []).append(x['rel'])
        if len(G) > 1: print(f'  {k}: '+' | '.join(f"{g} ({len(v)}): "+', '.join(f'{m} {st.mean(z):.2f}' for m in MEASURES if (z := [q[m] for q in v if m in q])) for g, v in G.items()))


def carries(n):
    """Called when a script is finished: what this reel tries, and which lessons it uses. Without an answer to the running experiment the script is not finished."""
    M = load(); e = M.get('experiment'); t = str(((json.loads((S.REELS/n/'script.json').read_text())).get('plan') or {}).get('test', '')).strip()
    if e and len(t) < 8: return None, f"brain/playbook.md: the experiment \"{e['change']}\" is running. Write into plan.test how this reel carries it out, or \"no: \" and the reason"
    return dict(experiment=e['id'] if e and not t.lower().startswith('no:') else None, lessons=[l['id'] for l in M['lessons']]), ''


if __name__ == '__main__':
    a = sys.argv[1:]; R = S.load('reels'); M = load(); T = compare(R)
    if not a or a[0] not in ('table', 'update', 'due', 'propose', 'stop', 'curves'): sys.exit(__doc__)
    if a[0] == 'table': table(T)
    elif a[0] == 'due': print('YES' if due(M, T) else f'no ({len(T)} of {NEED} reels)' if len(T) < NEED else 'no')
    elif a[0] == 'propose':
        try: save(propose(M, T, json.loads(pathlib.Path(a[1]).read_text()))); book(M, T)
        except ValueError as e: sys.exit(f'NO  {e}')
    elif a[0] == 'stop': ok = stop(M, a[1]); save(M); book(M, T); sys.exit(0 if ok else 'NO  no such experiment or lesson')
    elif a[0] == 'curves': save(curves(M, R)); book(M, T)
    else: save(update(M, T)); book(M, T); print(f'{len(T)} reels counted')
