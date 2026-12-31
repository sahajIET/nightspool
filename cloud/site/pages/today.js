// The channel at one glance: what needs you, what goes out next, where every reel stands.
async function todayPage() {
  const show = view(), c = here();
  if (!c) return show(h('h1', {}, 'Today'), h('p', { class: 'quiet' }, 'No channel yet.'));
  const z = c.timezone, R = feed.reels.filter(r => r.channel_id === c.id), T = feed.topics.filter(t => t.channel_id === c.id);
  const plan = R.filter(r => ['approved', 'posting'].includes(r.state) && r.slot).sort(bySlot), url = await covers(R.filter(r => !['skipped', 'backup'].includes(r.state)).slice(0, 24)), N = needs(c.id), first = plan[0], start = soon(c.id);
  const spare = R.filter(r => r.state === 'backup').length;
  show(h('h1', {}, day(Date.now(), z)), h('p', { class: 'quiet' }, c.paused ? 'Everything is paused. Nothing is made or posted.' : start ? `Posting starts on ${day(start + 'T12:00:00Z', 'UTC')}.` : `${count(c.post_times.length, 'reel')} a day, at ${times(c.id)}.`),
    lockNote(c),
    h('div', { class: 'glance' },
      h('section', { class: 'todo' }, h('h2', {}, 'Needs you'), N.length ? N.map(needRow) : h('p', { class: 'calm' }, 'Nothing needs you right now'),
        h('p', { class: 'quiet' }, spare ? `${count(spare, 'backup reel')} ready, in case no approved reel is.` : 'No backup reel is ready. Keep one, so no posting time stays empty.')),
      h('section', { class: 'next' }, first
        ? [h('a', { class: 'big', href: `#reel/${first.id}`, 'aria-label': first.title }, thumb(first, url)),
          h('div', {}, h('p', { class: 'quiet' }, first.state === 'posting' ? 'Going out now' : Date.parse(first.slot) > Date.now() ? `Next, in ${span(Date.parse(first.slot) - Date.now())}` : 'Due now'), h('h2', {}, first.title), h('p', {}, when(first.slot, z)),
            plan.length > 1 && h('ul', {}, plan.slice(1, 4).map(r => h('li', {}, h('a', { href: `#reel/${r.id}` }, thumb(r, url), h('span', {}, h('b', {}, r.title), h('span', { class: 'quiet' }, when(r.slot, z)))))) ),
            plan.length > 4 && h('a', { class: 'link', href: '#calendar' }, `${plan.length - 4} more in the calendar`))]
        : h('div', {}, h('h2', {}, 'Nothing is planned'), h('p', { class: 'quiet' }, 'Approve a reel and it gets the next free time.')))),
    tonight(c),
    theLine({ reels: R, topics: T, making: makingNow(c.id) }, url),
    h('section', { class: 'running' }, h('header', {}, h('h2', {}, 'Is everything running?'), h('a', { class: 'link', href: '#status' }, 'Details')), lightList(lights(c.id))));
}
const needRow = x => h('a', { class: x.bad ? 'need bad' : 'need', href: '#' + x.to, onclick: () => goFor(x) }, icon(x.icon), h('span', {}, x.text), icon('next'));
// a row can belong to another channel than the open one
const goFor = x => {
  const same = location.hash === '#' + x.to && chan === x.channel;
  chan = x.channel;
  localStorage.setItem('channel', chan);
  shutPanel();
  if (!same && location.hash === '#' + x.to) go();
};
const lightList = L => h('ul', { class: 'lights' }, L.map(l => h('li', {}, logo(l.icon), h('div', {}, h('b', {}, l.name), h('span', {}, l.text)), h('i', { class: `dot ${l.light}`, role: 'img', 'aria-label': { good: 'running', rest: 'resting', warn: 'look here', bad: 'problem' }[l.light] }))));
