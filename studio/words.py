#!/usr/bin/env python3
"""words.py : measures what can be measured in words. It cannot tell whether a line is true or loved; a person decides that.
  hook "LINE" ["LINE" ...] [--json]      how strong an opening is, 0 to 100, and why
  hooks FILE.txt                         the same for a list, best first
  caption FILE.txt                       is this Instagram caption ready?
  title "TITLE" [--cover "WORDS"]        is this YouTube title ready, and does the cover say something else?
  beat FILE.json [--min 2]               [{channel, title, views, link}]: which videos beat the usual one of their own channel
  leave FILE.csv [--seconds 60]          where viewers leave, from an audience-retention export of YouTube Studio"""
import csv, json, pathlib, re, statistics, sys

W = lambda t: re.findall(r"[^\W_]+(?:['’][^\W_]+)?", t.lower())
WORN = ("did you know", "in this video", "hey guys", "welcome back", "you won't believe", "you will not believe", "let me tell you", "here's the strange part", "here is the strange part", "sound familiar", "imagine this", "have you ever wondered", "fun fact", "wait for it", "stay till the end", "watch till the end", "this will blow your mind", "today we", "let's talk about")
TURN = set("but never not no nobody nothing wrong banned stopped lost stole hid secret refused forbidden instead until before without only actually lied failed died killed burned vanished refuses isn't wasn't didn't doesn't don't can't couldn't won't".split())
MILD = set("the a an of to in on at and or is are was were be been it its this that these those there here with for from by as so very really just some many much more most thing things something stuff people someone maybe perhaps".split())
VAGUE = set("amazing incredible insane crazy unbelievable epic ultimate best mind-blowing awesome interesting".split())


def hook(line):
    """An opening works when it is short, about something one can see, and leaves a gap that wants to be closed."""
    w, low = W(line), line.lower(); n = len(w); why, s = [], 30
    def add(p, t): nonlocal s; s += p; why.append(f'{p:+d} {t}')
    if not n: return 0, ['empty']
    add(*((18, 'short enough to say in one breath') if 4 <= n <= 11 else (10, 'a little long') if n <= 15 else (-6, f'{n} words are too many for three seconds') if n > 18 else (4, 'long') if n > 3 else (0, 'very short')))
    if re.search(r'\d', line) or any(x in w for x in 'one two three four five six seven eight nine ten hundred thousand million billion once twice'.split()): add(9, 'a number one can hold on to')
    names = [x for x in re.findall(r"(?<=\s)[A-Z][\w'’-]+", line) if x not in ('I', "I'm")]
    if names: add(6, f'names something real: {names[0]}')
    if TURN & set(w): add(14, 'something is not as expected: '+sorted(TURN & set(w))[0])
    if {'you', 'your', "you're", "you've"} & set(w): add(8, 'speaks to the viewer')
    if line.strip().endswith('?') or w[0] in ('why', 'who', 'how', 'what', 'when', 'where'): add(12, 'asks a question')
    solid = [x for x in w if x not in MILD and len(x) > 3]; share = len(set(solid))/n
    add(*((12, 'most words carry a picture') if share >= .45 else (6, 'some words carry a picture') if share >= .3 else (-6, 'mostly small words')))
    if w[0] not in MILD and w[0] not in ('so', 'well', 'okay', 'hello', 'hi', 'hey'): add(5, 'starts with the thing itself')
    if w[0] in ('before', 'after', 'when', 'whenever', 'while', 'although', 'though', 'if', 'until', 'since', 'because', 'despite', 'as') and not line.strip().endswith('?'): add(-35, f'"{w[0]} ..." makes people wait for the point: say it plainly (rule S11)')
    for x in WORN:
        if x in low: add(-35, f'worn phrase: "{x}"')
    if VAGUE & set(w): add(-12, 'empty word: '+sorted(VAGUE & set(w))[0])
    return max(0, min(100, s)), why


def caption(text):
    """(problems, notes). A problem holds the caption back."""
    L = text.strip().splitlines(); first = L[0].strip() if L else ''; bad, note = [], []; tags = re.findall(r'(?:^|\s)#\w+', text)
    if not first: return ['the caption is empty'], []
    if len(first) > 125: bad.append(f'the first line has {len(first)} letters, only about 125 are seen before "more"')
    if first.startswith('#'): bad.append('it starts with a hashtag')
    if len(text) > 2200: bad.append(f'{len(text)} letters, Instagram takes 2200')
    if len(tags) > 5: bad.append(f'{len(tags)} hashtags, at most 5')
    if not tags: note.append('no hashtag')
    if re.search(r'https?://|www\.', text): bad.append('links cannot be tapped in a caption')
    for x in WORN:
        if x in text.lower(): bad.append(f'worn phrase: "{x}"')
    if len(L) > 1 and max(len(x) for x in L) > 420: note.append('one very long block, split it')
    if text.count('!') > 2: note.append('many exclamation marks')
    return bad, note


def title(t, cover=''):
    bad, note = [], []; t = t.strip(); n = len(t); same = [x for x in W(cover) if x in W(t) and x not in MILD]
    if not t: return ['no title'], []
    if n > 100: bad.append(f'{n} letters, YouTube takes 100')
    elif n > 60: bad.append(f'{n} letters, after about 60 it is cut')
    if n > 40: note.append(f'on a phone only "{t[:40]}" may be seen, the familiar word must be in it')
    if same: bad.append('title and cover say the same: '+', '.join(same))
    if VAGUE & set(W(t)): bad.append('empty word: '+sorted(VAGUE & set(W(t)))[0])
    if sum(x.isupper() and len(x) > 2 for x in t.split()) > 1: note.append('several words in capitals')
    if len(W(cover)) > 4: note.append('more than four words on the cover are hard to read')
    return bad, note


def beat(rows, least=2.0):
    """A view count says how big a channel is. What counts is how far a video beat the usual one of its own channel."""
    by = {}
    for r in rows: by.setdefault(r['channel'], []).append(r)
    out = []
    for c, L in by.items():
        if len(L) < 4: continue
        for r in L:
            usual = statistics.median(x['views'] for x in L if x is not r) or 1; out.append(dict(r, times=round(r['views']/usual, 1), usual=int(usual)))
    return sorted((r for r in out if r['times'] >= least), key=lambda r: -r['times'])


def leave(rows, seconds=None):
    """[(share of the film 0..1, share still watching)] -> the steepest losses."""
    P = sorted(rows); D = [(P[i][0], P[i+1][0], P[i][1]-P[i+1][1]) for i in range(len(P)-1)]; usual = statistics.median(d[2] for d in D) if D else 0
    return [dict(at=round(a*(seconds or 100), 1), to=round(b*(seconds or 100), 1), lost=round(100*x, 1)) for a, b, x in sorted(D, key=lambda d: -d[2])[:5] if x > max(usual*2, .004)]


def main(a):
    js = '--json' in a; a = [x for x in a if x != '--json']; opt = lambda k, d=None: a[a.index(k)+1] if k in a else d
    if a[:1] == ['hook']:
        R = [dict(line=x, score=hook(x)[0], why=hook(x)[1]) for x in a[1:]]; return print(json.dumps(R)) if js else [print(f"{r['score']:3}  {r['line']}\n       "+', '.join(r['why'])) for r in R]
    if a[:1] == ['hooks']: return [print(f"{s:3}  {x}\n       {', '.join(w)}") for s, w, x in sorted(((*hook(x), x) for x in pathlib.Path(a[1]).read_text().splitlines() if x.strip()), key=lambda r: -r[0])]
    if a[:1] == ['caption']: bad, note = caption(pathlib.Path(a[1]).read_text())
    elif a[:1] == ['title']: bad, note = title(a[1], opt('--cover', ''))
    elif a[:1] == ['beat']: return [print(f"{r['times']:5}x  {r['views']:>10,}  {r['channel']}: {r['title']}  {r.get('link', '')}") for r in beat(json.loads(pathlib.Path(a[1]).read_text()), float(opt('--min', 2)))]
    elif a[:1] == ['leave']:
        num = lambda x: float(re.sub(r'[^\d.]', '', x) or 0); T = [[c for c in r] for r in csv.reader(open(a[1], encoding='utf-8-sig')) if len(r) >= 2 and re.search(r'\d', r[0]) and re.search(r'\d', r[1])]; P = [(num(r[0]), num(r[1])) for r in T]; m = max(p[0] for p in P) or 1; P = [(x/m, y/100) for x, y in P]
        return [print(f"{r['at']} to {r['to']}{' s' if opt('--seconds') else ' %'}: {r['lost']} % leave") for r in leave(P, float(opt('--seconds')) if opt('--seconds') else None)] or print('no sharp loss anywhere')
    else: sys.exit(__doc__)
    [print('FIX ', x) for x in bad]; [print('note', x) for x in note]; print('ready' if not bad else 'not ready'); sys.exit(1 if bad else 0)


if __name__ == '__main__': main(sys.argv[1:])
