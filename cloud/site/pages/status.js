// Is everything running? Supabase, Cloudflare, your Mac, Claude, Instagram, YouTube and the emails.
async function status() {
  const show = view(), c = here(), E = admin(c) ? (await db.events()).filter(e => !c || !e.channel_id || e.channel_id === c.id) : [];
  const L = c ? lights(c.id) : [], bad = L.filter(l => l.light === 'bad').length, make = c ? makingNow(c.id) : [];
  show(h('h1', {}, bad ? count(bad, 'problem') : 'Everything is running'), h('p', { class: 'quiet' }, 'This page checks itself every minute.'),
    h('ul', { class: 'lights full' }, L.map(l => h('li', {}, logo(l.icon), h('div', {}, h('b', {}, l.name), h('span', {}, l.text), l.more && h('small', {}, l.more)), h('i', { class: `dot ${l.light}`, role: 'img', 'aria-label': { good: 'running', rest: 'resting', warn: 'look here', bad: 'problem' }[l.light] })))),
    c && [lockNote(c), h('h2', { class: 'named' }, logo(engineOf(hcOf(c)).id), `${engineOf(hcOf(c)).name}’s limits`), gauges(c)],
    make.length > 0 && [h('h2', {}, 'Being made now'), make.map(m => h('section', { class: 'card' }, h('h3', {}, m.title), strip(m)))],
    admin(c) && [h('h2', {}, 'What happened'), E.length ? h('div', { class: 'log' }, E.map(e => h('div', { class: e.ok ? '' : 'bad' }, h('time', {}, when(e.at, zone(e.channel_id))), h('span', {}, `${e.ok ? '' : 'Problem: '}${e.detail || e.kind}`)))) : h('p', { class: 'quiet' }, 'Nothing yet.')]);
}
