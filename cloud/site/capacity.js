// How many reels can be ready in time. The same calculation as studio/capacity.py; site-test/capacity.json keeps both the same.
// It only knows what the Mac has really measured. All times in minutes from the same zero.
const readyTimes = (start, end, five, week, minutes, takeFive, takeWeek, most = 10) => {
  const WINDOW = 300, WEEK = 7 * 1440, out = [];
  let t = start, [a, ra] = five || [0, null], [b, rb] = week || [0, null];
  const fa = five && takeFive ? takeFive / minutes : 0, fb = week && takeWeek ? takeWeek / minutes : 0;
  while (out.length < most) {
    let left = minutes;
    while (left > 1e-6) {
      if (ra != null && t >= ra - 1e-6) [a, ra] = [0, null];
      if (rb != null && t >= rb - 1e-6) [b, rb] = [0, rb + WEEK];
      if (ra == null) ra = t + WINDOW;                   // a 5-hour window opens with the first work after the last one
      if (fb && b >= 100 - 1e-6) t = rb != null ? rb : end + 1;
      else if (fa && a >= 100 - 1e-6) t = ra;
      else {
        const step = Math.max(1e-6, Math.min(left, ra - t, fa ? (100 - a) / fa : 1e9, fb ? (100 - b) / fb : 1e9, rb != null ? rb - t : 1e9));
        t += step; a += step * fa; b += step * fb; left -= step;
      }
      if (t > end + 1e-6) return out;
    }
    out.push(Math.round(t));
  }
  return out;
};

// is the night run switched on here? Off: no topics and no new reels at night
const nightOn = c => c.night !== false && !c.paused;

// the night that is running or comes next, for any start and any posting times. The same rule as app.night in the storeroom
const inZone = (d, t, z) => {
  const g = Date.parse(`${d}T${t}:00Z`), shown = new Intl.DateTimeFormat('sv-SE', { timeZone: z, dateStyle: 'short', timeStyle: 'medium' }).format(new Date(g));
  return 2 * g - Date.parse(shown.replace(' ', 'T') + 'Z');
};
const nightFor = (c, startsAt = c.night_at, times = c.post_times) => {
  const z = c.timezone, at = (startsAt || '00:30').slice(0, 5), H = 36e5, now = Date.now(), first = Date.parse(today(z) + 'T12:00:00Z');
  for (let k = -1; k < 4; k++) {
    const d = n => new Date(first + (k + n) * 864e5).toISOString().slice(0, 10), start = inZone(at < '12:00' ? d(0) : d(-1), at, z);
    const post = Math.min(...[0, 1].flatMap(n => (c.special?.[d(n)] || times).map(t => inZone(d(n), t.slice(0, 5), z))).filter(t => t >= start + 3 * H)), ends = Math.min(post - 80 * 6e4, start + 10 * H);
    if (ends > now) return { day: d(0), search: start - H, start, closes: start + 45 * 6e4, ends, first: post };
  }
};

// likely: with the middle values of the reels so far. sure: if every reel were as slow and as hungry as the worst one
const predict = (start, end, limits, reel, most = 10) => {
  if (!reel?.minutes) return null;
  const now = Date.now(), m = t => (+new Date(t) - now) / 6e4, lim = k => (limits?.[k] ? [limits[k].used, limits[k].resets ? m(limits[k].resets) : null] : null), s = Math.max(0, m(start));
  const go_ = (minutes, f, w) => readyTimes(s, m(end), lim('five'), lim('week'), minutes, f, w, most);
  return { likely: go_(reel.minutes, reel.five, reel.week).map(x => new Date(now + x * 6e4).toISOString()), sure: go_(reel.slow, reel.five_slow, reel.week_slow).length };
};
