// The living brain of the studio. In the middle the master agent, around it a brain for every channel, and inside each of them the same again: agents, rules, reels, lessons.
// Everything comes from the studio's own files and the storeroom (studio/brainmap.py), so the picture is never out of date.
const HUE = { studio: '#ffd49a', agents: '#74dcff', skills: '#8fb8ff', engines: '#ffb38a', rules: '#ece4cf', learning: '#9ff08a', topics: '#ffd76a', reels: '#5fe3d0', body: '#b9c8d0', good: '#7ff0b0', bad: '#ff8a7a' };
const OURS = ['#46d7c8', '#ff9b6a', '#8fd460', '#7fb4ff', '#ffc65c', '#ff8fa8'];
const WAKES = { script: ['viewer', 'fact-checker', 'art-director'], voice: [], film: ['final-checker'], checks: ['final-checker', 'art-director'] };       // the station a reel is at, and who is busy there
const leaf = (id, name, hue, o = {}) => ({ id, name, hue, ...o });
const box = (id, name, hue, kids, o = {}) => ({ id, name, hue, kids: () => kids, sub: o.sub ?? (kids.length ? String(kids.length) : 'none yet'), ...o });

function brainTree() {
  const mine = c => feed.brains.find(b => b.channel_id === c.id)?.map || {}, first = chans.map(mine).find(m => m.agents) || {}, awake = c => { const hc = feed.health?.channels?.[c.id]; return hc?.at && nowOf(c.id) - Date.parse(hc.at) < 3.5 * 6e4 ? hc.mac : null; };
  const busy_ = c => new Set(makingNow(c.id).flatMap(m => WAKES[m.at] || [])), agent = (a, on) => leaf(a.id, a.name, HUE.agents, { live: on ? 1 : .08, sub: on ? 'working' : null, kind: 'Agent', text: a.text });
  const helpers = (m, on, of) => box('agents', 'Agents', HUE.agents, (m.agents || []).map(a => agent(a, on.has(a.id))), { sub: of ? `${(m.agents || []).length}, shared` : String((m.agents || []).length), kind: of ? 'The same team as in the middle' : 'One team for all your channels', live: on.size ? .9 : .15, text: of ? `These are not other agents. Here the same ones work for ${of}, with its own rules, its taste and its numbers.` : 'Each one has a single job and never sees what the master agent hopes to hear. That keeps the checks honest. Every channel uses the same team, with its own rules.' });
  const channel = (c, i) => {
    const m = mine(c), hue = OURS[i % OURS.length], R = feed.reels.filter(r => r.channel_id === c.id), T = feed.topics.filter(t => t.channel_id === c.id && ['offered', 'saved', 'chosen', 'making'].includes(t.state)), L = m.learning || {}, making = makingNow(c.id), on = busy_(c), mac = awake(c), e = L.experiment;
    const reel = r => {
      const x = m.reels?.[r.slug] || {}, out = r.posts.filter(p => p.state === 'online'), K = [];
      if (x.first) K.push(leaf('first', 'First line', HUE.rules, { kind: x.opening ? `Opens with ${x.opening}` : 'First line', text: `“${x.first}”` }));
      if (x.idea) K.push(leaf('idea', 'The idea', hue, { kind: x.way ? `Built in the way “${x.way}”` : 'The picture', text: x.idea }));
      const C = Object.entries(x.checks || {}).map(([k, v]) => leaf(k, { facts: 'Facts', viewer: 'Viewer', vision: 'Plan of the picture', stills: 'Stills', cinema: 'Cinema', final: 'Final check' }[k] || k, v.ok ? HUE.good : HUE.bad, { sub: v.score ? `${v.score} of 100` : v.ok ? 'passed' : 'open', kind: 'Check' })); if (C.length) K.push(box('checks', 'Checks', HUE.good, C, { kind: 'What the agents said' }));
      if (x.sec) K.push(leaf('film', 'Film', hue, { sub: `${x.sec} s`, kind: 'The film', text: `${x.sec} seconds, ${x.words} words.` }));
      out.forEach(p => { const n = [...p.numbers].sort((a, b) => (a.taken_at < b.taken_at ? 1 : -1))[0]?.data; K.push(leaf(p.platform, APP[p.platform], HUE.topics, { live: .5, sub: n?.views != null ? count(n.views, 'view') : 'live', kind: 'Posted', text: n ? '' : 'Numbers come after 24 hours.', facts: n && [['Views', n.views], ['Seconds watched', n.watch], ['Sent to a friend', n.sends], ['Saved', n.saves]].filter(f => f[1] != null) })); });
      const rel = L.reels?.[r.slug]; if (rel) K.push(leaf('against', 'Against our usual', HUE.learning, { kind: '1.0 is our usual reel', facts: Object.entries(rel).map(([k, v]) => [L.measures?.[k] || k, v.toFixed(2)]) }));
      (L.leaves?.[r.slug] || []).slice(0, 1).forEach(q => K.push(leaf('left', 'Where people left', HUE.bad, { sub: `at ${Math.round(q.at)} s`, kind: 'Most people left here', text: `“${q.line}”` })));
      return box(r.slug, r.title, { waiting: HUE.topics, change: HUE.topics, backup: HUE.body, posted: HUE.good, posting: HUE.good, failed: HUE.bad }[r.state] || hue, K, { sub: WORD[r.state], kind: 'Reel', live: r.state === 'posting' ? 1 : r.state === 'posted' ? .45 : r.state === 'waiting' ? .6 : .12, text: r.slot ? `${WORD[r.state]}, ${when(r.slot, c.timezone)}.` : `${WORD[r.state]}.`, go: ['Open this reel', `reel/${r.id}`] });
    };
    const work = making.filter(q => !R.some(r => r.slug === q.slug)).map(q => leaf(q.slug, q.title, hue, { live: 1, sub: 'being made now', kind: 'Reel in the making', text: `At the station “${q.at}”.` }));
    const lesson = (l, name) => leaf(l.id, name || l.change, HUE.learning, { live: l.state === 'running' ? .9 : .35, sub: l.better ? `${l.better} times our usual` : l.state, kind: { running: 'Running experiment', holds: 'It worked, so we keep it', doubtful: 'In doubt right now' }[l.state] || l.state, text: l.change, facts: [['Decided by', L.measures?.[l.measure]], ['Stays the same', l.keep], ['Why', l.why]].filter(f => f[1]), stop: admin(c) && ['running', 'holds', 'doubtful'].includes(l.state) && !feed.brains.find(b => b.channel_id === c.id)?.stopped?.includes(l.id) ? [c.id, l.id] : null });
    const learn = [...(e ? [lesson(e, 'Now: ' + e.change)] : [leaf('wait', L.counted >= L.need ? 'Looking for the next test' : `${L.counted || 0} of ${L.need || 5} reels counted`, HUE.learning, { live: .3, kind: 'Next step', text: L.counted >= L.need ? 'Tonight the studio looks for the next thing to try.' : `Learning starts when ${L.need || 5} reels have numbers from both apps that are ${(L.after || 72) / 24} days old.` })]), ...(L.lessons || []).map(l => lesson(l)), ...(L.hunches || []).map((t, k) => leaf('h' + k, 'A hunch', HUE.topics, { kind: 'Too few reels to know', text: t })), ...(L.dropped?.length ? [box('dropped', 'Tried and dropped', HUE.body, L.dropped.map(d => leaf(d.id, d.change, HUE.body, { sub: d.state, kind: 'Dropped', text: d.change })), { kind: 'Never tried again' })] : []), ...(L.question ? [leaf('question', 'A question for you', HUE.topics, { live: .8, kind: 'The numbers speak against one of your rules', text: L.question })] : [])];
    const parts = lights(c.id).filter(l => !['cloudflare', 'supabase', 'email'].includes(l.key)).map(l => leaf(l.key, l.name, l.light === 'bad' ? HUE.bad : l.light === 'good' ? HUE.good : HUE.body, { icon: () => logo(l.icon), live: l.light === 'good' ? .4 : .05, kind: 'Part of the studio', text: [l.text, l.more].filter(Boolean).join('. ') + '.' }));
    const Y = m.look, MAKER = { scene: 'Drawn by the studio itself', remotion: 'Made with Remotion', own: 'Made with a skill of its own' };
    const look = Y ? box('look', 'Look', '#e7a6ff', [leaf('pictures', 'Pictures', '#e7a6ff', { kind: 'What fills the frame', text: Y.pictures }), leaf('movement', 'Movement', '#e7a6ff', { kind: 'How it moves', text: Y.movement }), leaf('ground', 'Light and ground', '#e7a6ff', { kind: 'Where it takes place', text: Y.ground }), leaf('type', 'Letters and colours', '#e7a6ff', { kind: 'On the screen', text: `${Y.type}. ${Y.colours}.` }), leaf('never', 'Never', HUE.bad, { kind: 'What this channel never shows', text: Y.never }), ...Object.entries(Y.ways).map(([k, v]) => leaf('way-' + k, k[0].toUpperCase() + k.slice(1), '#e7a6ff', { kind: 'A way to build a film here', text: v }))], { sub: 'its own', kind: MAKER[Y.maker] || '', text: `${Y.name}. This look belongs to ${c.name} alone.` }) : m.agents ? leaf('look', 'Look', '#e7a6ff', { sub: 'not chosen yet', live: .6, kind: 'Its own cinematography', text: 'This channel has no look yet. Write to your helper: “find a look for this channel”. You choose from three real samples.' }) : null;
    const rules = m.rules || [], nRules = rules.reduce((s, g) => s + g.items.length, 0), nReels = R.filter(r => r.state !== 'skipped').length;
    return { id: c.id, brain: true, name: c.name, hue, kind: 'Channel brain', live: making.length ? 1 : mac ? .35 : .12, sub: making.length ? 'making a reel' : count(nReels, 'reel'), text: `Everything this channel knows and does. ${making.length ? `Right now: “${making.at(-1).title}”.` : ''}`, facts: [['Reels', nReels], ['Rules from you', nRules], ['Lessons from its numbers', (L.lessons || []).length], ['Notes on your taste', m.taste || 0]], go: ['Open the channel', 'today', c.id], kids: () => [
      box('reels', 'Reels', hue, [...work, ...[...R].filter(r => r.state !== 'skipped').sort((a, b) => ((a.slot || a.created_at) < (b.slot || b.created_at) ? 1 : -1)).map(reel)], { kind: 'Every reel, newest first', live: making.length ? 1 : .3, go: ['Open the reels', 'reels', c.id] }), helpers(m, on, c.name),
      box('learning', 'Learning', HUE.learning, learn, { sub: e ? 'testing now' : (L.lessons || []).length ? count(L.lessons.length, 'lesson') : 'getting ready', live: e ? .8 : .3, kind: 'It learns from its own numbers', text: 'One change at a time. The next reels carry it out, their numbers decide, and it is kept or dropped. Then the next one.', go: ['Open the results', 'results', c.id] }),
      box('rules', 'Rules', HUE.rules, rules.map(g => box(g.name, g.name, HUE.rules, g.items.map(r => leaf(r.id, r.id, HUE.rules, { sub: r.text.split(' ').slice(0, 5).join(' ').replace(/[.,:;]$/, '') + '…', kind: g.name, text: r.text })), { kind: 'Rules' })), { sub: String(nRules), kind: 'Your word', text: 'What you have told the studio. It always stands above everything the numbers say.' }),
      ...(look ? [look] : []),
      box('topics', 'Topics', HUE.topics, T.slice(0, 30).map(t => leaf(t.id, t.question, HUE.topics, { sub: t.tag || (t.score ? `${t.score} of 100` : ''), live: ['chosen', 'making'].includes(t.state) ? .9 : .15, kind: { offered: 'Offered', saved: 'Saved for later', chosen: 'Chosen', making: 'Being made' }[t.state], text: t.surprise })), { kind: 'Stories that could come next', go: ['Open the topics', 'topics', c.id] }),
      box('parts', 'Body', HUE.body, parts, { kind: 'What it runs on', live: mac ? .4 : .05, go: ['Open the live status', 'status', c.id] }),
    ] };
  };
  const kids = chans.map(channel), all = new Set(chans.flatMap(c => [...busy_(c)])), E = first.engines || [], S = first.skills || [], working = kids.some(k => k.live === 1), n = { agents: (first.agents || []).length, skills: S.length, reels: feed.reels.filter(r => r.state !== 'skipped').length, lessons: chans.reduce((s, c) => s + (mine(c).learning?.lessons || []).length, 0) };
  return { id: 'studio', brain: true, name: CONFIG.name, hue: HUE.studio, kind: 'The master agent', live: working ? 1 : kids.some(k => k.live > .3) ? .4 : .15, counts: n, text: 'It writes, designs and cuts every reel, sends the agents, and brings what one brain learns to the next reel.', facts: [['Channels', kids.length], ['Agents', n.agents], ['Skills', n.skills], ['Tools', first.tools || 0], ['Reels', n.reels], ['Lessons', n.lessons]], kids: () => [...kids, ...(n.agents ? [helpers(first, all), box('skills', 'Skills', HUE.skills, S.map(s => leaf(s.id, s.name, HUE.skills, { kind: 'Skill', text: s.text })), { kind: 'What it has learned to do' }), box('engines', 'Engines', HUE.engines, E.map(e => leaf(e.id, e.name, HUE.engines, { icon: () => logo(e.id), live: e.on ? .7 : .05, sub: e.on ? 'thinking now' : e.here ? 'ready' : 'not on this Mac', kind: `By ${e.maker}`, text: e.on ? 'This one does the thinking.' : `To use it, run on your Mac: python3 studio/engines.py use ${e.id}` })), { sub: E.find(e => e.on)?.name, kind: 'Who does the thinking', live: working ? .8 : .2 })] : [])] };
}
const branch = (root, path) => { const way = [root]; for (const p of path) { const k = (way.at(-1).kids?.() || []).find(k => k.id === p); if (!k) break; way.push(k); } return way; };
const pathTo = way => ['brain', ...way.slice(1).map(k => encodeURIComponent(k.id))].join('/');
// what happens in the studio at this moment, in one line
function brainNow() {
  const M = chans.flatMap(c => makingNow(c.id).map(m => ({ ...m, c }))), N = feed.reels.filter(r => ['approved', 'posting'].includes(r.state) && r.slot && Date.parse(r.slot) > Date.now() - 6e5).sort(bySlot)[0], night = chans.find(c => feed.health?.channels?.[c.id]?.mac?.night?.running);
  return M.length ? ['on', `Making “${M.at(-1).title}”`] : night ? ['on', 'The night run is working'] : N ? ['', `Resting. Next: “${N.title}”, ${when(N.slot, zone(N.channel_id))}`] : ['', 'Resting'];
}
let drawer, drawing = null;                                             // the 3D part is loaded only when a brain is shown
let can;                                                                // without a graphics chip the picture would crawl: then the list is the page
const canDraw = () => { if (can == null) try { const x = document.createElement('canvas').getContext('webgl2', { failIfMajorPerformanceCaveat: true }); can = !!x; x?.getExtension('WEBGL_lose_context')?.loseContext(); } catch { can = false; } return can; };
const draws = () => (drawer ||= import('../brain/scene.js').catch(e => { drawer = null; throw e; }));
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

async function brainPage() {
  const show = view(), mine = visit, tree = brainTree(), path = route().slice(1).map(decodeURIComponent), old = app.querySelector('.brain');
  const way = branch(tree, path), node = way.at(-1), kids = node.kids?.() || [], deep = kids.length > 0, last = old && !old.dead ? old.way : null, inner = deep ? way : way.slice(0, -1);      // a thing with nothing inside is shown in the panel, next to its brothers and sisters
  const side = () => {
    const up_ = way.length > 1 && h('a', { class: 'back', href: '#' + pathTo(way.slice(0, -1)) }, icon('back'), way.at(-2).name);
    const open = node.go && h('a', { class: 'btn small', href: '#' + node.go[1], onclick: () => { if (node.go[2]) { chan = node.go[2]; localStorage.setItem('channel', chan); } } }, node.go[0]);
    const stop = node.stop && small('Stop this', b => busy(b, async () => { await db.stopLesson(...node.stop); say('Stopped. The next reels do without it.'); await refresh(); await again(); }));
    return h('section', { class: 'about', style: `--hue:${node.hue}` }, up_, h('p', { class: 'kind' }, node.kind || ''), h('h1', {}, node.icon?.(), node.name), node.text && h('p', {}, node.text), node.facts?.length > 0 && h('dl', {}, node.facts.map(([a, b]) => h('div', {}, h('dt', {}, a), h('dd', {}, String(b))))), (open || stop) && h('div', { class: 'row' }, open, stop));
  };
  const list = h('details', { class: 'aslist' }, h('summary', {}, 'Show as a list'), h('ul', {}, kids.map(k => h('li', {}, h('a', { href: '#' + pathTo([...way, k]) }, h('b', {}, k.name), k.sub && h('span', { class: 'quiet' }, k.sub))))));
  const [on, now] = brainNow(), line = h('p', { class: `now ${on}` }, h('i'), now);
  const at = inner.at(-1), go_ = k => { location.hash = pathTo([...inner, k]); };
  if (last) {                                                           // already there: fly, never build the page anew
    old.querySelector('.about').replaceWith(side()); old.querySelector('.now').replaceWith(line); old.querySelector('.aslist').replaceWith(Object.assign(list, { open: old.querySelector('.aslist').open }));
    const before = old.inner, same = before.map(k => k.id).join('/') === inner.map(k => k.id).join('/'); old.way = way; old.inner = inner; old.pick = go_;
    drawing?.show(at, same ? 'stay' : inner.length > before.length ? 'in' : 'out'); return;
  }
  const stage = h('div', { class: 'stage' }), page = h('div', { class: 'brain' }, stage, side(), h('div', { class: 'foot' }, line, list)); Object.assign(page, { way, inner, pick: go_ });
  if (!show(page)) return; app.classList.add('wide'); inUse = () => false; letGo = () => way_().length > 1 && (location.hash = pathTo(way_().slice(0, -1))); const way_ = () => page.way;
  if (!canDraw()) { list.open = true; page.classList.add('flat'); return; }
  try { const d = await draws(); if (mine !== visit && !page.isConnected) return; closeDrawing(); drawing = d.mount(stage, { calm: calm(), right: () => (matchMedia('(min-width: 1000px)').matches ? 340 : 0), onPick: k => page.pick(k) }); drawing.show(page.inner.at(-1)); } catch { list.open = true; page.classList.add('flat'); }
}
const closeDrawing = () => { drawing?.close(); drawing = null; };
addEventListener('hashchange', () => { if (!['brain', 'channels', ''].includes(route()[0])) closeDrawing(); });

// the card on the home screen: the same brain, small and quiet
function brainCard() {
  const t = brainTree(), n = t.counts, [on, now] = brainNow(), stage = h('div', { class: 'stage' });
  const card = h('a', { class: 'braincard', href: '#brain', 'aria-label': `The brain of your studio. ${now}` }, stage, h('div', {}, h('h2', {}, 'The brain of your studio'), h('p', { class: `now ${on}` }, h('i'), now), n.agents > 0 && h('ul', {}, [[chans.length, 'channel'], [n.agents, 'agent'], [n.skills, 'skill'], [n.reels, 'reel']].map(([k, w]) => h('li', {}, h('b', {}, k), k === 1 ? w : w + 's'))), h('span', { class: 'enter' }, 'Go inside', icon('next'))));
  if (canDraw()) draws().then(d => { if (!card.isConnected) return; closeDrawing(); drawing = d.mount(stage, { small: true, calm: calm(), right: stage.clientWidth >= 600 ? stage.clientWidth * .46 : 0 }); drawing.show({ ...t, kids: () => t.kids() }); }).catch(() => card.classList.add('flat')); else card.classList.add('flat');
  return card;
}
