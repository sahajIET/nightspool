#!/usr/bin/env python3
"""capacity.py : how many reels can be ready in time, learned from the reels this studio has really made.
  capacity.py                show Claude's limits right now, what one reel took so far, and what fits into the next night
  capacity.py learn          read the timings of finished nights again (night/logs) into brain/timings.json
Nothing here is a fixed guess: without finished reels, or when Claude does not tell its limits, it says so.
The same calculation runs on the website (cloud/site/capacity.js); cloud/site-test/capacity.json keeps both the same."""
import datetime as dt, json, pathlib, re, statistics, subprocess, sys, tempfile
from zoneinfo import ZoneInfo

sys.path.insert(0, str(pathlib.Path(__file__).parent)); import config
FILE, LOGS = config.ROOT/'brain/timings.json', config.LOGS
WINDOW, WEEK, LAST = 300, 7*1440, 12                    # minutes in a 5-hour window and in a week; only the last 12 reels count, because the studio changes


# ---- what Claude says about its own limits
def moment(text, now):
    """'Dec 31 at 9:30pm (Asia/Calcutta)' or '3:30am (Asia/Calcutta)' as a real moment."""
    m = re.match(r'(?:([A-Z][a-z]{2}) (\d{1,2})(?:,? at)? )?(\d{1,2})(?::(\d\d))?\s?([ap]m)\s*\(([^)]+)\)', text.strip())
    if not m: return None
    mon, day, h, mi, ap, zone = m.groups(); z = ZoneInfo(zone); here = now.astimezone(z)
    t = here.replace(hour=int(h) % 12+(12 if ap == 'pm' else 0), minute=int(mi or 0), second=0, microsecond=0)
    if mon:
        t = t.replace(month=dt.datetime.strptime(mon, '%b').month, day=int(day))
        if t < here-dt.timedelta(days=60): t = t.replace(year=t.year+1)
    elif t < here-dt.timedelta(minutes=1): t += dt.timedelta(days=1)
    return t.astimezone(dt.timezone.utc)


def read_usage(text, now):
    out = {}
    for name, label in (('five', r'Current session'), ('week', r'Current week \(all models\)')):
        m = re.search(label+r':\s*(\d+)% used(.*)', text)
        if m:
            r = re.search(r'resets (.+)', m[2]); t = moment(r[1], now) if r else None
            out[name] = dict(used=int(m[1]), resets=t.isoformat() if t else None)
    return out or None


def usage(now=None):
    """Claude's own /usage page. It costs nothing and starts no work. None when there is no answer (for example with an API key)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    import engines; e = engines.chosen()
    if e.id != 'claude':                             # Codex and Antigravity tell it in their own way
        try: return e.limits()
        except (OSError, ValueError, subprocess.TimeoutExpired): return None
    try: p = subprocess.run(['claude', '-p', '/usage', '--output-format', 'json', '--setting-sources', '', '--strict-mcp-config'], capture_output=True, text=True, timeout=60, cwd=tempfile.gettempdir())
    except (OSError, subprocess.TimeoutExpired): return None
    try: return read_usage(str(json.loads(p.stdout).get('result') or ''), now)
    except ValueError: return None


# ---- learning: one line per finished reel
def load():
    try: return json.loads(FILE.read_text())
    except (OSError, ValueError): return dict(reels=[])


def add(line):
    d = load(); d['reels'] = [r for r in d['reels'] if r['slug'] != line['slug']]+[line]; d['reels'].sort(key=lambda r: r['date'])
    FILE.parent.mkdir(parents=True, exist_ok=True); q = FILE.with_suffix('.tmp'); q.write_text(json.dumps(d, indent=1, ensure_ascii=False)); q.replace(FILE)


def used(before, after):
    """What a piece of work took of each limit, in percent. None when the limit began anew in between, because then nobody can say."""
    out = {}
    for k in ('five', 'week'):
        a, b = (before or {}).get(k), (after or {}).get(k)
        same = a and b and a['resets'] and b['resets'] and abs((dt.datetime.fromisoformat(a['resets'])-dt.datetime.fromisoformat(b['resets'])).total_seconds()) < 900
        out[k] = max(0, b['used']-a['used']) if same else None
    return out


def one_reel(lines):
    """What one reel takes: the middle of what was seen, and the slow end of it. Measured values count before calculated ones."""
    L = [r for r in lines if r.get('minutes')][-LAST:]
    if not L: return None
    out = dict(count=len(L), minutes=statistics.median(r['minutes'] for r in L), slow=max(r['minutes'] for r in L), fast=min(r['minutes'] for r in L))
    for k in ('five', 'week'):
        real = [r[k] for r in L if r.get(k) is not None and r.get('how') == 'measured']; v = real if len(real) >= 3 else [r[k] for r in L if r.get(k) is not None]
        out[k], out[k+'_slow'], out[k+'_real'] = (statistics.median(v), max(v), len(real)) if v else (None, None, 0)
    return out


# ---- the calculation. All times in minutes from the same zero
def ready_times(start, end, five, week, minutes, take_five, take_week, most=10):
    """When each reel would be ready, one after the other. A used-up limit means waiting until it begins anew, as the night really does.
    five, week: (percent used, minute of the next reset) or None when unknown; then that limit is left out."""
    t, out = float(start), []
    a, ra = five if five else (0, None); b, rb = week if week else (0, None)
    fa = take_five/minutes if five and take_five else 0; fb = take_week/minutes if week and take_week else 0
    while len(out) < most:
        left = float(minutes)
        while left > 1e-6:
            if ra is not None and t >= ra-1e-6: a, ra = 0, None
            if rb is not None and t >= rb-1e-6: b, rb = 0, rb+WEEK
            if ra is None: ra = t+WINDOW                     # a 5-hour window opens with the first work after the last one
            if fb and b >= 100-1e-6: t = rb if rb is not None else end+1
            elif fa and a >= 100-1e-6: t = ra
            else:
                step = min([left, ra-t]+([(100-a)/fa] if fa else [])+([(100-b)/fb] if fb else [])+([rb-t] if rb is not None else []))
                step = max(step, 1e-6); t += step; a += step*fa; b += step*fb; left -= step
            if t > end+1e-6: return out
        out.append(int(t+.5))
    return out


def predict(now, start, end, limits, reel, most=10):
    """{'likely': [moments], 'sure': n}. likely: with the middle values; sure: if every reel were as slow and as hungry as the worst one so far."""
    if not reel: return None
    m = lambda t: (t-now).total_seconds()/60; lim = lambda k: (limits[k]['used'], m(dt.datetime.fromisoformat(limits[k]['resets'])) if limits[k].get('resets') else None) if limits and limits.get(k) else None
    s = max(0, m(start)); go = lambda mi, f, w: ready_times(s, m(end), lim('five'), lim('week'), mi, f, w, most)
    return dict(likely=[now+dt.timedelta(minutes=x) for x in go(reel['minutes'], reel['five'], reel['week'])], sure=len(go(reel['slow'], reel['five_slow'], reel['week_slow'])))


# ---- the nights before this file existed: working minutes from the logs, without the hours of waiting for the limit
def from_logs():
    out = {}
    for f in sorted(LOGS.glob('20??-??-??.log')):
        begun = {}
        for l in f.read_text(errors='ignore').splitlines():
            m = re.match(r'(\d\d):(\d\d):(\d\d)  (Claude starts|Claude stopped): (\S+?),', l)
            if m and m[5] != 'topics':
                t = int(m[1])*60+int(m[2])+int(m[3])/60
                if m[4] == 'Claude starts': begun[m[5]] = t
                elif m[5] in begun:
                    r = out.setdefault(m[5], dict(slug=m[5], date=f.stem, minutes=0, five=None, week=None, how='log')); r['minutes'] += (t-begun.pop(m[5])) % 1440
            m = re.match(r'\S+  (\S+) is on the website', l)
            if m and m[1] in out: out[m[1]]['done'] = True
    return [dict({k: v for k, v in r.items() if k != 'done'}, minutes=round(r['minutes'])) for r in out.values() if r.get('done')]


if __name__ == '__main__':
    if sys.argv[1:] == ['learn']:
        have = {r['slug'] for r in load()['reels']}; new = [r for r in from_logs() if r['slug'] not in have]; [add(r) for r in new]; sys.exit(print(f'{len(new)} reels learned from the logs, {len(have)} were known'))
    now = dt.datetime.now(dt.timezone.utc); u = usage(now); r = one_reel(load()['reels']); print(json.dumps(dict(limits=u, one_reel=r), indent=1, default=str))
