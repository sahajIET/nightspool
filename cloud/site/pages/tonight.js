// How many reels the next night can make, and until when. Learned from the reels this Mac has really made, and from what Claude says about its limits. Without either of them it says so.
const hcOf = c => feed.health?.channels?.[c.id], macOf = c => hcOf(c)?.mac || {};
const long = min => { const m = Math.round(min / 5) * 5, hr = Math.floor(m / 60); return hr ? `${hr} h${m % 60 ? ` ${m % 60} min` : ''}` : `${m} min`; };
const roomFor = c => Math.max(0, (c.stock || 6) - feed.reels.filter(r => r.channel_id === c.id && ((r.state === 'approved' && Date.parse(r.slot) > Date.now()) || (r.state === 'waiting' && !r.for_backup))).length);

// one or two sentences for a channel as it is, or as it would be (other start, other times)
function estimate(c, n = nightFor(c), want = c.post_times.length) {
  const M = macOf(c), r = M.reel, begin = Math.max(Date.now(), M.night?.running ? Date.now() : n.start + 10 * 6e4), p = r && predict(begin, n.ends, M.limits, r, Math.max(want, 1)), z = c.timezone;
  if (!p) return h('p', { class: 'quiet' }, 'How many reels fit into a night is not known yet. The studio learns it from the first reel it finishes.');
  const k = p.likely.length, best = k ? h('b', {}, `Probably ${count(k, 'reel')} by ${time(n.ends, z)}`) : h('b', {}, `Probably no reel is ready by ${time(n.ends, z)}`);
  return h('div', { class: 'guess' }, h('p', {}, best, k > 0 && k >= want ? ', all that your plan needs' : k > 0 ? ` of the ${want} your plan needs` : '', p.sure < k ? `. If the work is as slow as on the slowest night: ${p.sure || 'none'}` : ''),
    k > 0 && h('p', { class: 'quiet' }, `Ready at about ${list(p.likely.map(t => time(t, z)))}. `),
    h('p', { class: 'quiet' }, `One reel took ${long(r.minutes)} so far (${long(r.fast)} to ${long(r.slow)}, learned from ${count(r.count, 'reel')}).${!M.limits ? ` ${engineOf(hcOf(c)).name} did not say how much is left, so only the time is counted.` : ''}`));
}

const gauge = (label, used, more) => h('div', { class: 'gauge' }, h('p', {}, h('b', {}, label), h('span', {}, `${used} % used`)), h('i', { role: 'img', 'aria-label': `${used} percent used` }, h('i', { class: used >= 90 ? 'full' : '', style: `width:${Math.min(100, used)}%` })), h('p', { class: 'quiet' }, more));
function gauges(c) {
  const L = macOf(c).limits, r = macOf(c).reel, z = c.timezone, until = x => (x.resets ? `New ${Date.parse(x.resets) - Date.now() < 72e6 ? `at ${time(x.resets, z)}` : `on ${when(x.resets, z)}`}` : '');
  if (macOf(c).claude?.by === 'key') return h('p', { class: 'quiet' }, `${engineOf(hcOf(c)).name} runs with your own API key: you pay for what is used, so there is no limit to count.`);
  if (!L) return h('p', { class: 'quiet' }, `${engineOf(hcOf(c)).name} has not said how much is left. That comes when the Mac is awake.`);
  return h('div', { class: 'gauges' }, L.five && gauge(`${engineOf(hcOf(c)).name}, 5 hours`, L.five.used, [until(L.five), r?.five && `one reel takes about ${Math.round(r.five)} %`].filter(Boolean).join(', ')), L.week && gauge(`${engineOf(hcOf(c)).name}, this week`, L.week.used, [until(L.week), r?.week ? `one reel takes about ${+r.week.toFixed(1)} %` : 'the share of one reel is learned with the next one'].filter(Boolean).join(', ')));
}

// while the night runs: what is locked. It stands here only when night.py has checked the lock itself
const lockNote = c => {
  const N = macOf(c).night, fresh = feed.health?.channels?.[c.id]?.at && nowOf(c.id) - Date.parse(feed.health.channels[c.id].at) < 3.5 * 6e4;
  return !!(N?.running && N.lock && fresh) && h('section', { class: 'locked' }, icon('lock'), h('div', {}, h('b', {}, `Mac lock is on since ${oclock(N.lock.since)}${N.lock.doors ? `, ${N.lock.doors} doors checked` : ''}`), h('p', {}, helperOf(hcOf(c)).name + ' works only in the folders of the reels. Your passwords, keys, messages, pictures and documents stay closed while you are away, and only the sites with free footage are open.')));
};

// who does the thinking on that Mac, with its own logo. The Mac says so once a minute
const byWhom = c => hcOf(c)?.at && h('p', { class: 'by' }, logo(helperOf(hcOf(c)).id), h('b', {}, helperOf(hcOf(c)).name), h('span', { class: 'quiet' }, 'does the thinking'));
const tonight = c => {
  const M = macOf(c), n = nightFor(c), room = roomFor(c), full = !M.night?.running && !room, z = c.timezone, planned = (c.stock || 6) - room;
  if (!nightOn(c) && !M.night?.running) return h('section', { class: 'tonight' }, h('header', {}, h('h2', {}, 'The night run is off'), admin(c) && h('a', { class: 'link', href: '#settings' }, c.paused ? 'Settings' : 'Turn it on')), h('p', {}, c.paused ? 'Everything is paused, so no topics and no new reels are made.' : 'No topics and no new reels are made at night. What you have approved still goes out at its time.'));
  return h('section', { class: 'tonight' }, h('header', {}, h('h2', {}, M.night?.running ? 'The night is running' : Date.now() > n.search ? 'Tonight' : `Next night, ${when(n.start, z)}`), admin(c) && h('a', { class: 'link', href: '#settings' }, 'Change the start')),
    byWhom(c),
    full ? h('p', {}, h('b', {}, 'No new reel is needed'), `. ${planned} reels are planned or wait for your yes, and that is enough. New ones are made when a place gets free.`) : estimate(c, n, Math.min(room || c.post_times.length, c.post_times.length)), gauges(c));
};
