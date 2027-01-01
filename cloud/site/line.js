// The way of a reel: ten stations on one strip of film. Two of them are lit, because only a person can open them.
const STATIONS = [
  { id: 'topic', name: 'Topic', what: c => `${ideas(c)} ideas with scores, every night at ${time(nightFor(c).start, c.timezone)}` },
  { id: 'choose', name: 'You choose', what: c => `By ${time(nightFor(c).closes, c.timezone)}, or the best scores are taken`, you: true },
  { id: 'script', name: 'Script', what: 'Facts checked, story written' },
  { id: 'voice', name: 'Voice', what: 'Recorded in your voice, real footage found' },
  { id: 'film', name: 'Film', what: 'Pictures, music and sound' },
  { id: 'checks', name: 'Checks', what: 'Quality checks, covers and texts' },
  { id: 'yes', name: 'Your yes', what: 'Nothing goes out without it', you: true },
  { id: 'time', name: 'Waits for its time', what: 'Already on YouTube, still private' },
  { id: 'online', name: 'Live', what: 'Instagram and YouTube, first comment' },
  { id: 'after', name: 'Comments and numbers', what: 'Replies, and results after 24 hours' },
];
const ideas = c => ['Five', 'Six', 'Seven', 'Eight'][Math.max(5, c.post_times.length + 3) - 5];      // three more than the plan needs, at least five
const about = (s, c) => (typeof s.what === 'function' ? s.what(c) : s.what);
const STEP = Object.fromEntries(STATIONS.map((s, i) => [s.id, i]));
const AT = { waiting: 'yes', change: 'film', approved: 'time', backup: 'time', posting: 'online', failed: 'online', posted: 'after' };
const stationOf = r => STEP[r.at || AT[r.state]];

// one sentence that says where this reel is and what it waits for
const whereIs = r => {
  if (r.at) return 'Being made right now';
  if (r.state === 'waiting') return decided(r) ? `You said yes. ${missing(r)}` : r.for_backup ? 'Shall it be a backup? You decide' : 'Your turn: approve, change or skip';
  if (r.state === 'approved') return r.slot ? `Goes out ${when(r.slot, zone(r.channel_id))}` : 'Approved';
  if (r.state === 'backup') return 'Goes out when no approved reel is ready';
  if (r.state === 'change') return 'Being changed the way you wrote';
  if (r.state === 'posted') return 'Live. Comments and numbers come in';
  return WORD[r.state] || '';
};

// whose yes is still missing, by the rule of the channel
const missing = r => {
  const T = feed.teams[r.channel_id], P = (T?.people || []).filter(p => p.role !== 'viewer'), yes = P.filter(p => r.decisions.some(d => d.person_id === p.id && d.film_sha === r.film_sha && d.answer === 'yes')), open = P.filter(p => !yes.includes(p)).map(p => p.name);
  if (!open.length) return 'Waits for your partner';
  const more = Math.floor(P.length / 2) + 1 - yes.length;
  return T.rule === 'majority' && more < open.length ? `${more} more yes ${more === 1 ? 'is' : 'are'} needed, from ${open.slice(0, -1).join(', ')} or ${open.at(-1)}` : `Waits for ${list(open)}`;
};

// the small strip: ten frames, the lit one is now
const strip = r => {
  const now = stationOf(r);
  if (now == null) return false;
  const lit = STATIONS[now].you && !(r.state === 'waiting' && decided(r));
  return h('div', { class: 'way' },
    h('div', { class: 'strip', role: 'img', 'aria-label': `Step ${now + 1} of ${STATIONS.length}: ${STATIONS[now].name}` },
      STATIONS.map((s, i) => h('i', { class: i < now ? 'done' : i === now ? (r.state === 'failed' ? 'now bad' : lit ? 'now lit' : 'now') : '' }))),
    h('p', { class: 'quiet' }, h('b', {}, STATIONS[now].name), h('span', {}, whereIs(r))));
};
// the same strip with every station written out
const wholeWay = r => {
  const now = stationOf(r);
  return now != null && h('details', { class: 'steps' }, h('summary', {}, 'All ten steps'),
    h('ol', {}, STATIONS.map((s, i) => h('li', { class: [i < now ? 'done' : i === now ? 'now' : '', s.you ? 'you' : ''].join(' ').trim(), 'aria-current': i === now ? 'step' : null }, h('b', {}, s.name), h('span', { class: 'quiet' }, i === now ? whereIs(r) : about(s, chans.find(c => c.id === r.channel_id) || here()))))));
};

// the whole line of a channel: which reel stands where
const theLine = ({ reels, topics, making }, url) => {
  const c = here(), tonight = topics.filter(t => t.state !== 'saved' && inTime(t, c)), fresh = Date.now() - 3 * 864e5;
  const at = id => id === 'topic' ? [] : id === 'after' ? reels.filter(r => r.state === 'posted' && Date.parse(r.slot) > fresh)
    : id === 'choose' ? [] : [...making.filter(m => m.at === id), ...reels.filter(r => !['posted', 'backup', 'skipped'].includes(r.state) && !(r.state === 'waiting' && r.for_backup) && AT[r.state] === id).sort(bySlot)];
  const says = { topic: tonight.length ? count(tonight.length, 'idea') : '', choose: openTopics(topics, c) ? `${openTopics(topics, c)} to choose` : tonight.some(t => t.state === 'chosen') ? 'Chosen' : '' };
  return h('section', { class: 'line' }, h('header', {}, h('h2', {}, 'The way of a reel'), h('p', { class: 'quiet' }, 'The lit steps are yours. Everything else runs by itself.')),
    h('ol', {}, STATIONS.map((s, i) => {
      const R = at(s.id), wants = s.id === 'yes' ? R.some(r => !decided(r)) : s.id === 'choose' && openTopics(topics, c) > 0;
      return h('li', { class: [s.you ? 'you' : '', R.length || says[s.id] ? 'has' : '', wants ? 'wants' : ''].join(' ').trim() },
        h('div', { class: 'head' }, h('span', { class: 'no' }, i + 1), h('b', {}, s.name), h('p', { class: 'quiet' }, about(s, c))),
        h('div', { class: 'who' }, says[s.id] && h('a', { class: 'say', href: '#topics' }, says[s.id]),
          R.slice(0, 6).map(r => r.id ? h('a', { href: `#reel/${r.id}`, title: r.title, 'aria-label': `${r.title}. ${whereIs(r)}` }, thumb(r, url)) : h('span', { class: 'made', title: r.title }, r.title)), R.length > 6 && h('span', { class: 'quiet' }, `+${R.length - 6}`)));
    })));
};

// topics can be chosen until 45 minutes after the start of their night
const closes = (c, day) => { const at = (c.night_at || '00:30').slice(0, 5), before = new Date(Date.parse(day + 'T12:00:00Z') - 864e5).toISOString().slice(0, 10); return inZone(at < '12:00' ? day : before, at, c.timezone) + 45 * 6e4; };
// the night that can still take a choice: the running one until it closes, then the next
const nextChoice = c => [-1, 0, 1, 2].map(n => new Intl.DateTimeFormat('sv-SE', { timeZone: c.timezone, dateStyle: 'short' }).format(new Date(Date.now() + n * 864e5))).find(d => closes(c, d) > Date.now());
const inTime = (t, c) => Date.now() < closes(c, t.offered_for);
const openTopics = (T, c) => {
  if (!nightOn(c)) return 0;                                                // nobody would make them
  const L = T.filter(t => t.channel_id === c.id && t.state !== 'saved' && inTime(t, c)), taken = L.filter(t => t.state !== 'offered').length;
  return L.some(t => t.state === 'offered') ? Math.max(0, Math.min(5, c.post_times.length) - taken) : 0;
};
