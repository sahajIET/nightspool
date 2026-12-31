// What each reel did, on each app, and what the studio makes of it.
function learnCard(c) {
  const L = feed.brains.find(b => b.channel_id === c?.id)?.map?.learning;
  if (!L) return null;
  const e = L.experiment, stopped = feed.brains.find(b => b.channel_id === c.id)?.stopped || [], stop = l => admin(c) && !stopped.includes(l.id) && small('Stop this', b => busy(b, async () => { await db.stopLesson(c.id, l.id); say('Stopped. The next reels do without it.'); await refresh(); await again(); }));
  return h('section', { class: 'card learns' }, h('header', {}, icon('brain'), h('div', {}, h('h2', {}, 'What the studio learns from this'), h('p', { class: 'quiet' }, 'One change at a time. The next reels carry it out, their numbers decide, and then comes the next one.'))),
    e ? h('div', { class: 'try' }, h('p', { class: 'kind' }, `Being tried now, ${count(Math.min(e.reels.length, e.of), 'reel')} of ${e.of} counted`), h('h3', {}, e.change), h('p', { class: 'quiet' }, `${e.why} It is decided by: ${L.measures[e.measure]}.`), stop(e))
      : h('p', {}, L.counted < L.need ? [h('b', {}, `${L.counted} of ${L.need} reels counted. `), `Learning starts when ${L.need} reels have numbers from both apps that are ${L.after / 24} days old.`] : 'Tonight the studio looks for the next thing to try.'),
    L.lessons.length > 0 && [h('h3', {}, 'It worked, so every new reel does it'), h('ul', {}, L.lessons.map(l => h('li', {}, h('span', {}, h('b', {}, l.change), h('span', { class: 'quiet' }, `${l.better ? `${l.better} times our usual, ` : ''}${L.measures[l.measure]}${l.state === 'doubtful' ? '. In doubt right now' : ''}`)), stop(l))))],
    L.dropped.length > 0 && h('details', {}, h('summary', {}, `${count(L.dropped.length, 'thing')} tried and dropped`), h('ul', {}, L.dropped.map(l => h('li', {}, h('span', {}, h('b', {}, l.change), h('span', { class: 'quiet' }, l.state)))))), 
    L.question && h('p', { class: 'ask' }, h('b', {}, 'A question for you: '), L.question));
}
async function results() {
  const show = view(), c = here(), P = (await db.reels(c?.id)).filter(r => r.posts.some(p => p.state === 'online')).sort((a, b) => ((a.slot || a.created_at) < (b.slot || b.created_at) ? 1 : -1));
  if (!P.length) return show(h('h1', {}, 'No results yet'), h('p', { class: 'quiet' }, 'Numbers appear 24 hours after the first reel is posted.'), learnCard(c));
  const L = { views: 'views', watch: 'seconds watched', sends: 'sent to a friend', saves: 'saved', follows: 'new followers', skip: '% left in 3 seconds' }, url = await covers(P);
  const one = p => {
    const n = [...p.numbers].sort((a, b) => (a.taken_at < b.taken_at ? 1 : -1))[0];
    return h('div', { class: 'on' }, liveOn(p),
      n ? [h('p', { class: 'quiet' }, n.age_hours < 72 ? `After ${Math.round(n.age_hours)} hours. Too early to judge.` : `After ${Math.round(n.age_hours / 24)} days.`),
        h('dl', { class: 'num' }, Object.entries(L).filter(([k]) => n.data[k] != null).map(([k, w]) => h('div', {}, h('dt', {}, w), h('dd', {}, Number(n.data[k]).toLocaleString('en-IN')))))]
        : h('p', { class: 'quiet' }, 'Numbers come after 24 hours.'));
  };
  show(h('h1', {}, 'Results'), learnCard(c), h('div', { class: 'grid' }, P.map(r => h('section', { class: 'card result' }, h('header', {}, thumb(r, url), h('div', {}, h('h2', {}, r.title), r.slot && h('p', { class: 'quiet' }, when(r.slot, zone(r.channel_id))))), r.posts.filter(p => p.state === 'online').map(one)))));
}
