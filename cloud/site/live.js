// What needs you, and whether everything is running. Both stay fresh by themselves.
const feed = { reels: [], topics: [], comments: [], brains: [], teams: {}, health: null, asked: 0, ms: null, site: null, line: false, error: false };

async function refresh() {
  const t0 = performance.now();
  const [H, R, T, C, S, W, B, ...L] = await Promise.allSettled([db.health(), db.reels(), db.topics(), db.comments(), pingSite(), db.roles(), db.brains?.() ?? [], ...chans.map(c => db.team(c.id))]);
  if (W.status === 'fulfilled') roles = Object.fromEntries(W.value.map(r => [r.channel_id, r]));
  L.forEach((x, i) => x.status === 'fulfilled' && x.value && (feed.teams[chans[i].id] = x.value));
  feed.error = H.status !== 'fulfilled';
  if (!feed.error) Object.assign(feed, { health: H.value, asked: Date.now(), ms: Math.round(H.took ?? performance.now() - t0) });
  if (R.status === 'fulfilled') feed.reels = R.value;
  if (T.status === 'fulfilled') feed.topics = T.value;
  if (B.status === 'fulfilled') feed.brains = B.value;
  if (C.status === 'fulfilled') feed.comments = C.value.filter(x => x.posts?.reels);
  feed.site = S.status === 'fulfilled' ? S.value : null;
}
// Cloudflare serves these pages: ask it for one tiny file, past the browser's memory
async function pingSite() {
  const t0 = performance.now(), r = await fetch('icon.svg', { cache: 'no-store', method: 'HEAD' });
  if (!r.ok) throw new Error('no answer');
  return Math.round(performance.now() - t0);
}

// ---- the bell: only what a person has to do, for all channels together
const needs = id => {
  const L = [];
  for (const c of chans.filter(c => !id || c.id === id)) {
    const R = feed.reels.filter(r => r.channel_id === c.id), wait = admin(c) ? R.filter(r => r.state === 'waiting' && !decided(r)) : [], add = (n, icon, text, to, extra) => n > 0 && L.push({ n, icon, text, to, channel: c.id, ...extra });
    const yes = wait.filter(r => !r.for_backup), spare = wait.filter(r => r.for_backup), said = feed.comments.filter(x => x.posts.reels.channel_id === c.id && x.state === 'new' && x.kind !== 'spam');
    const broken = R.filter(r => r.state === 'failed' && Date.parse(r.slot) > Date.now() - 3 * 864e5), hc = feed.health?.channels?.[c.id];
    add(yes.length, 'reels', yes.length === 1 ? `“${yes[0].title}” waits for your yes` : `${yes.length} reels wait for your yes`, yes.length === 1 ? `reel/${yes[0].id}` : 'reels');
    if (admin(c)) add(openTopics(feed.topics, c), 'topics', openTopics(feed.topics, c) === 1 ? 'Choose one more topic for tonight' : 'Choose tonight’s topics', 'topics');
    add(said.length, 'comments', `${said.length === 1 ? '1 comment waits' : `${said.length} comments wait`} for your answer`, 'comments');
    add(spare.length, 'reels', spare.length === 1 ? `“${spare[0].title}” needs your yes as a backup` : `${spare.length} backup reels need your yes`, spare.length === 1 ? `reel/${spare[0].id}` : 'reels/backup');
    broken.forEach(r => add(1, 'problem', `“${r.title}” could not be posted`, `reel/${r.id}`, { bad: true }));
    Object.entries(hc?.apps || {}).forEach(([a, x]) => x.on && (x.bad || !x.key) && add(1, 'problem', `${APP[a]} needs a new login`, 'status', { bad: true }));
    const left = myMac(c) ? loginEnds(hc) : null, E = engineOf(hc);
    if (left != null && left <= 14) add(1, E.id, left <= 0 ? `The ${E.name} login on your Mac has ended` : `The ${E.name} login on your Mac ends in ${count(left, 'day')}`, 'status');
  }
  return L;
};
const news = () => feed.reels.filter(r => r.state === 'posted' && Date.parse(r.slot) > Date.now() - 2 * 864e5).sort((a, b) => (a.slot < b.slot ? 1 : -1)).slice(0, 4);

// the clock of the storeroom a channel lies in, not the clock of this phone
const nowOf = id => { const H = feed.health, n = H?.channels?.[id]?.now ?? H?.now; return n ? Date.parse(n) + (Date.now() - feed.asked) : Date.now(); };

// ---- the lights: good, rest (nothing wrong, just not now), warn, bad
const APP = { instagram: 'Instagram', youtube: 'YouTube' };
// who does the thinking on that Mac: Claude, Codex or Antigravity
const engineOf = hc => { const e = hc?.mac?.engine; return e ? { id: e.id, name: e.id === 'claude' ? 'Claude' : e.name } : { id: 'claude', name: 'Claude' }; };
// its full name, for the places where it stands next to its logo
const HELPERS = { claude: 'Claude Code', codex: 'Codex', antigravity: 'Antigravity' };
const helperOf = hc => ({ id: engineOf(hc).id, name: HELPERS[engineOf(hc).id] || engineOf(hc).name });
const loginEnds = hc => (hc?.mac?.claude?.in && hc.mac.claude.by === 'plan' && hc.mac.claude.ends ? Math.ceil((Date.parse(hc.mac.claude.ends) - Date.now()) / 864e5) : null);
const lights = id => {
  const H = feed.health, hc = H?.channels?.[id], z = zone(id), off = feed.error || !H, L = [], add = (key, icon, name, light, text, more = '') => L.push({ key, icon, name, light, text, more });
  const tick = hc?.tick ?? H?.tick, now = nowOf(id), since = t => now - Date.parse(t), whose = myMac(chans.find(c => c.id === id)) ? 'Your Mac' : 'The Mac of the studio', their = whose === 'Your Mac' ? 'your Mac' : 'the Mac of the studio';
  add('cloudflare', 'cloudflare', 'Cloudflare', feed.site == null ? 'bad' : 'good', feed.site == null ? 'The website does not answer' : 'The website is online', feed.site == null ? '' : `Answered in ${feed.site} ms`);
  const slow = H && !(tick && since(tick) < 13 * 6e4);
  add('supabase', 'supabase', 'Supabase', off ? 'bad' : slow ? 'bad' : 'good', off ? 'The storeroom does not answer' : slow ? 'The clock has stopped, nothing goes out by itself' : 'Storeroom and clock are running', off ? '' : `${tick ? `Last tick ${ago(new Date(Date.now() - since(tick)))}` : 'No tick yet'}${feed.line ? ', this page is live' : ''}`);
  const awake = hc?.at && since(hc.at) < 3.5 * 6e4, mac = hc?.mac || {}, C = mac.claude || {}, make = awake ? mac.making || [] : [];
  add('mac', 'apple', whose, !hc?.at ? 'rest' : awake ? 'good' : 'rest', off ? 'Not known right now' : !hc?.at ? 'No sign of life yet' : awake ? (mac.night?.running ? 'Awake, the night run is working' : 'Awake') : `Asleep or off since ${since(hc.at) < 864e5 ? time(hc.at, z) : when(hc.at, z)}`,
    !hc?.at ? '' : [mac.night && (mac.night.on && nightOn(chans.find(c => c.id === id) || {}) ? `Night run every day at ${hc.night ? time(hc.night.search, z) : '11:30 pm'}` : 'The night run is off'), mac.free != null && `${mac.free} GB free`].filter(Boolean).join(', '));
  const left = loginEnds(hc), plan = C.by === 'key' ? 'With an own API key' : C.plan ? `${C.plan[0].toUpperCase()}${C.plan.slice(1)} plan` : '';
  const E = engineOf(hc);
  add('claude', E.id, E.name, C.in == null ? 'rest' : !C.in ? 'bad' : (awake && C.limit) || (left != null && left <= 14) ? 'warn' : awake ? 'good' : 'rest',
    C.in == null ? 'Not known yet' : !C.in ? `Logged out on ${their}` : awake && C.limit ? 'The limit is used up, it goes on by itself' : !awake ? 'Works again when the Mac is awake' : make.length ? `Makes “${make.at(-1).title}”` : mac.night?.running ? 'Works on tonight’s reels' : 'Logged in and ready',
    [plan, left != null && (left <= 0 ? 'the login has ended' : left <= 30 ? `login ends in ${count(left, 'day')}` : '')].filter(Boolean).join(', '));
  const c = chans.find(c => c.id === id), V = mac.voices || {}, eleven = c?.voice?.engine === 'elevenlabs';
  if (V.device) add('voice', eleven ? 'elevenlabs' : 'voice', eleven ? 'ElevenLabs' : `Voice, ${V.device.name}`, V[eleven ? 'elevenlabs' : 'device']?.ok ? 'good' : 'bad', eleven ? (V.elevenlabs?.ok ? `Speaks with your voice ${V.elevenlabs.name}` : 'Not connected any more') : V.device.ok ? `The cloned voice, made on ${their}` : `The voice is missing on ${their}`, eleven ? V.elevenlabs?.detail : V.device.detail);
  for (const a of ['instagram', 'youtube']) {
    const x = hc?.apps?.[a];
    if (x) add(a, a, APP[a], x.on && (x.bad || !x.key) ? 'bad' : x.on ? 'good' : 'rest', x.on ? (!x.key ? 'Not connected' : x.bad ? `Needs a new login: ${x.bad.replace(/^\w+: /, '')}` : 'Connected, posts by itself') : x.key ? 'Connected, but you post by hand' : 'Not connected', x.on && x.key && !x.bad ? 'Checked every day at 4 pm' : '');
  }
  if (hc?.mail) add('email', 'gmail', 'Gmail', hc.mail.bad ? 'bad' : 'good', hc.mail.bad ? 'An email did not go out' : 'Emails are going out', hc.mail.bad || (hc.mail.at ? `Last one ${ago(hc.mail.at)}` : ''));
  return L;
};
const overall = id => {
  const L = lights(id).map(l => l.light);
  return L.includes('bad') ? ['bad', count(L.filter(l => l === 'bad').length, 'problem')] : L.includes('warn') ? ['warn', 'Running, look here'] : ['good', 'All running'];
};
const makingNow = id => {
  const hc = feed.health?.channels?.[id];
  return hc?.at && nowOf(id) - Date.parse(hc.at) < 3.5 * 6e4 ? hc.mac?.making || [] : [];
};
