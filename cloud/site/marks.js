// Two marks every reel carries: where it is live, and what everybody answered.

// ---- live: on which app, with a link to it
const APPS = ['instagram', 'youtube'];
const liveApps = r => APPS.flatMap(a => (r.posts || []).filter(p => p.platform === a && p.state === 'online'));
const liveOn = p => h(p.url ? 'a' : 'span', { class: 'live-on', ...(p.url && { href: p.url, target: '_blank', rel: 'noopener', 'aria-label': `Live on ${APP[p.platform]}, open it` }) }, h('i', { class: 'dot good' }), h('b', {}, 'Live'), logo(p.platform), APP[p.platform]);
const liveAt = r => {
  const on = liveApps(r), not = r.state === 'failed' ? (r.posts || []).filter(p => p.state === 'failed') : [];
  if (!on.length && r.state !== 'posted') return false;
  return h('div', { class: 'live-at' }, on.length ? on.map(liveOn) : h('span', { class: 'live-on' }, h('i', { class: 'dot good' }), h('b', {}, 'Live')), not.map(p => h('span', { class: 'live-on not' }, h('i', { class: 'dot bad' }), h('b', {}, 'Not live'), logo(p.platform), APP[p.platform])));
};

// ---- the answers: every person who may approve, with the last answer to exactly this film
const answers = r => (feed.teams[r.channel_id]?.people || []).filter(p => p.role !== 'viewer').map(p => ({ p, d: r.decisions.filter(d => d.person_id === p.id && d.film_sha === r.film_sha).sort((a, b) => (a.at < b.at ? 1 : -1))[0] }));
const SAID = { yes: ['Approved', 'good'], change: ['Wants a change', 'warn'], skip: ['Skipped', 'bad'] };
const saidRow = ({ p, d }, r) => {
  const [t, light] = d ? SAID[d.answer] : [r.state === 'waiting' ? 'Not answered yet' : 'No answer', 'rest'];
  return h('li', {}, h('span', { class: 'face' }, p.name[0]), h('div', {}, h('b', {}, p.name, p.me && ' (you)'), d && h('span', { class: 'quiet' }, when(d.at, zone(r.channel_id))), d?.answer !== 'yes' && d?.words && h('span', { class: 'quiet' }, `“${d.words}”`)),
    h('span', { class: `answer ${light}` }, h('i', { class: `dot ${light}` }), d?.answer === 'yes' && d.backup ? 'Approved as backup' : t));
};
const whoSaid = r => {
  const A = answers(r), T = feed.teams[r.channel_id];
  if (!A.length || ['posting', 'posted', 'failed'].includes(r.state)) return false;
  return h('section', { class: 'said-by', 'aria-label': 'Answers' }, h('h3', {}, 'Answers'), h('ul', {}, A.map(a => saidRow(a, r))), A.length > 1 && h('p', { class: 'quiet' }, { any: 'One yes is enough.', majority: 'The majority must approve.', all: 'Everyone must approve.' }[T.rule]));
};
// the same in one line, for lists
const saidShort = r => {
  const A = answers(r);
  return A.length > 1 && h('p', { class: 'said-line' }, A.map(({ p, d }) => h('span', {}, h('i', { class: `dot ${d ? SAID[d.answer][1] : 'rest'}` }), `${p.me ? 'You' : p.name}: ${d ? SAID[d.answer][0].toLowerCase() : 'not answered yet'}`)));
};
const teamOf = async id => (feed.teams[id] ??= (await db.team(id).catch(() => null)) || undefined);
