// The frame around every page: menu, channel, bell, status. And the way from one page to the next.
const PAGES = {
  today: { name: 'Today', icon: 'today', run: () => todayPage(), hears: ['reels', 'posts', 'topics', 'comments', 'channels', 'pulse'] },
  reels: { name: 'Reels', icon: 'reels', run: () => reels(), hears: ['reels'] },
  topics: { name: 'Topics', icon: 'topics', run: () => topics(), hears: ['topics'] },
  calendar: { name: 'Calendar', icon: 'calendar', run: y => calendar(y), hears: ['reels', 'channels'] },
  comments: { name: 'Comments', icon: 'comments', run: y => comments(y), hears: ['comments'] },
  results: { name: 'Results', icon: 'results', run: () => results(), hears: ['posts', 'brains'] },
  brain: { name: 'Brain', icon: 'brain', run: () => brainPage(), hears: ['brains', 'pulse', 'reels', 'topics', 'posts'] },
  people: { name: 'Partners', icon: 'people', run: () => people(), hears: ['channels', 'channel_people'] },
  settings: { name: 'Settings', icon: 'settings', run: () => settings(), hears: ['channels'], may: () => admin(here()) },
  super: { name: 'Superadmin', icon: 'super', run: () => superPage(), hears: ['reels', 'channels', 'channel_people'], may: () => superOn() },
  status: { name: 'Live status', icon: 'status', run: () => status(), hears: ['pulse'], aside: true },
  channels: { name: 'Your channels', icon: 'channels', run: () => channels(), hears: ['reels', 'channels', 'channel_people', 'pulse', 'brains'], aside: true },
  reel: { name: 'Reel', icon: 'reels', run: () => reelPage(), hears: ['reels', 'posts'], aside: true, under: 'reels' },
};
const OLD = { admin: 'settings', join: 'channels' };                       // addresses from earlier emails and bookmarks
const FOOT = ['today', 'reels', 'calendar', 'comments'];  // the phone's bottom row, then "More"
const open_ = () => { const p = route()[0]; return OLD[p] || p || 'channels'; };
const allowed = p => PAGES[p] && (!PAGES[p].may || PAGES[p].may());
const profile = () => typeof superSwitch === 'function' && superSwitch();

// ---- drawing the frame
const pageOf = to => PAGES[to.split('/')[0]].under || to.split('/')[0];
const badge = p => {
  const n = here() ? needs(here().id).filter(x => pageOf(x.to) === p).reduce((s, x) => s + x.n, 0) : 0;
  return n ? h('span', { class: 'n', 'aria-label': `${n} waiting` }, n) : false;
};
// only what really changed is drawn again, so nothing flickers and the keyboard keeps its place
const swap = (box, ...kids) => {
  const next = document.createElement('div');
  next.append(...kids.filter(Boolean));
  if (next.innerHTML !== box.innerHTML) box.replaceChildren(...next.childNodes);
};
function paint() {
  if (!me) return;
  const p = open_(), at = PAGES[p]?.under || p, c = here(), inside = c && p !== 'channels', N = needs(), n = N.reduce((s, x) => s + x.n, 0), [light, words] = c ? overall(c.id) : ['good', ''];
  document.body.className = inside ? 'in' : 'in all';
  document.title = `${n ? `(${n}) ` : ''}${CONFIG.name}`;
  const link = (k, cls) => h('a', { href: '#' + k, class: cls, 'aria-current': k === at ? 'page' : null }, icon(PAGES[k].icon), h('span', {}, PAGES[k].name), badge(k));
  const pages = Object.keys(PAGES).filter(k => !PAGES[k].aside && allowed(k)), face_ = c && face(c, faces);
  swap($('#side'), h('a', { class: 'mark', href: '#channels' }, h('img', { src: 'icon.svg', alt: '' }), CONFIG.name),
    ...(inside ? [h('a', { class: 'who', href: '#channels', 'aria-label': `${c.name}. All channels` }, face_, h('span', {}, h('b', {}, c.name), h('small', {}, chans.length > 1 ? 'Change channel' : 'All channels')), icon('down')), h('nav', { 'aria-label': 'Pages' }, pages.map(k => link(k)))] : []),
    h('footer', {}, c && inside && h('a', { class: 'live', href: '#status', 'aria-current': p === 'status' ? 'page' : null }, h('i', { class: `dot ${light}` }), words), profile(), h('button', { class: 'plain', onclick: signOut }, icon('leave'), 'Log out')));
  swap($('#top'),
    inside ? h('a', { class: 'who', href: '#channels', 'aria-label': `${c.name}. All channels` }, face(c, faces), h('b', {}, c.name), icon('down')) : h('span', { class: 'mark' }, h('img', { src: 'icon.svg', alt: '' }), CONFIG.name),
    h('p', { class: 'crumb' }, inside ? [h('span', {}, c.name), h('b', {}, PAGES[p]?.name || '')] : h('b', {}, 'Your channels')),
    h('div', { class: 'tools' }, superOn() && h('a', { class: 'live', href: '#super', 'aria-label': 'Superadmin is on', title: 'Superadmin is on: your yes is enough' }, icon('super')), inside && h('a', { class: 'live', href: '#status', 'aria-label': `Live status: ${words}` }, h('i', { class: `dot ${light}` }), h('span', {}, words)),
      h('button', { class: 'bell', 'aria-label': n ? `${n} things need you` : 'Nothing needs you', 'aria-expanded': String(panel === 'bell'), onclick: () => togglePanel('bell') }, icon('bell'), n > 0 && h('span', { class: 'n' }, n > 99 ? '99+' : n))));
  const foot = $('#nav'), rest = pages.filter(k => !FOOT.includes(k)).concat('status'), more = rest.includes(at);
  foot.hidden = !inside;
  swap(foot, ...FOOT.map(k => link(k)), h('button', { 'aria-expanded': String(panel === 'more'), 'aria-current': more ? 'page' : null, onclick: () => togglePanel('more') }, icon('more'), h('span', {}, 'More'), badge('topics')));
  if (panel) drawPanel();
}

// ---- the bell and "More" open the same panel
let panel = '', faces = {};
function drawPanel() {
  const box = $('#panel'), N = needs();
  box.className = panel ? `is-${panel}` : '';
  box.hidden = !panel;
  if (!panel) return;
  const head = t => h('header', {}, h('h2', {}, t), h('button', { class: 'plain', 'aria-label': 'Close', onclick: shutPanel }, icon('close')));
  if (panel === 'bell') {
    const many = chans.length > 1, fresh = news();
    box.replaceChildren(h('div', { class: 'sheet', role: 'dialog', 'aria-label': 'What needs you' }, head('Needs you'),
      N.length ? chans.filter(c => N.some(x => x.channel === c.id)).map(c => [many && h('h3', {}, c.name), N.filter(x => x.channel === c.id).map(needRow)]) : h('p', { class: 'calm' }, 'Nothing needs you right now'),
      fresh.length > 0 && [h('h3', {}, 'Live now'), fresh.map(r => h('a', { class: 'need quiet', href: `#reel/${r.id}`, onclick: shutPanel }, h('span', { class: 'apps' }, liveApps(r).map(p => logo(p.platform))), h('span', {}, `“${r.title}”, ${when(r.slot, zone(r.channel_id))}`), icon('next')))]));
  } else {
    const L = Object.keys(PAGES).filter(k => allowed(k) && !FOOT.includes(k) && k !== 'reel' && k !== 'channels').concat('channels');
    box.replaceChildren(h('div', { class: 'sheet', role: 'dialog', 'aria-label': 'More pages' }, head('More'), L.map(k => h('a', { class: 'need', href: '#' + k, onclick: shutPanel }, icon(PAGES[k].icon), h('span', {}, PAGES[k].name), badge(k) || icon('next'))), profile(), h('button', { class: 'need', onclick: () => { shutPanel(); signOut(); } }, icon('leave'), h('span', {}, 'Log out'))));
  }
}
const togglePanel = k => { panel = panel === k ? '' : k; drawPanel(); paint(); if (panel) $('#panel button')?.focus({ preventScroll: true }); };
const shutPanel = () => { if (panel) { panel = ''; drawPanel(); paint(); } };
$('#panel').addEventListener('click', e => e.target === $('#panel') && shutPanel());
// the way of the click is asked, not the button itself: the button may have been drawn anew meanwhile
document.addEventListener('click', e => panel && !e.composedPath().some(n => ['panel', 'top', 'nav'].includes(n.id)) && shutPanel());
addEventListener('keydown', e => e.key === 'Escape' && (panel ? shutPanel() : letGo?.()));

// ---- from page to page
async function go(y = 0) {
  const p = open_();
  if (route()[0] === 'admin') history.replaceState(null, '', '#settings');
  visit++;
  panel = '';
  drawPanel();
  if (p !== 'channels' && !here()) return void (location.hash = 'channels');
  if (p === 'reels') tab = TABS.includes(route()[1]) ? route()[1] : 'waiting';
  paint();
  try {
    if (allowed(p)) await PAGES[p].run(y);
    else view()(h('h1', {}, 'Not found'));
  } catch (e) {
    view()(h('h1', {}, 'That did not load'), h('p', { class: 'quiet' }, 'Check your connection and try again.'), h('div', { class: 'row' }, h('button', { class: 'main', onclick: () => go() }, 'Try again')));
  }
}
// the same page again, with what is new, at the same place
async function again() {
  const y = scrollY, p = open_();
  if (!allowed(p)) return;
  try { await PAGES[p].run(y); if (scrollY !== y) scrollTo(0, y); } catch { /* the old page stays */ }
}

// ---- changes from outside: the frame follows at once, the page too unless somebody is busy on it
let soonAgain, heard = new Set();
const changed = table => {
  heard.add(table);
  clearTimeout(soonAgain);
  soonAgain = setTimeout(async () => {
    const T = heard, own = Date.now() < ownUntil;
    heard = new Set();
    if (T.has('channels') || T.has('channel_people')) chans = await db.channels().catch(() => chans);
    await refresh();
    paint();
    if (own || !PAGES[open_()]?.hears.some(t => T.has(t))) return;
    if (inUse() || document.activeElement?.matches('#app input, #app textarea, #app select')) $('#fresh').hidden = false;
    else await again();
  }, 500);
};
$('#fresh').addEventListener('click', () => { $('#fresh').hidden = true; again(); });

let ticking;
async function start() {
  const email = await db.email();
  if (!email) return route()[0] === 'join' ? invited() : login();
  me = await db.me(email);
  if (!me) return notInvited(email);
  chans = await db.channels();
  const kept = localStorage.getItem('channel');
  chan = (chans.find(c => c.id === kept) || chans[0])?.id || null;
  await refresh();
  faces = await db.files(chans.map(c => c.avatar).filter(Boolean)).catch(() => ({}));
  await go();
  if (ticking) return;
  ticking = setInterval(async () => {
    if (document.hidden || !me || document.body.className === 'out') return;
    await refresh();
    paint();
    if (['status', 'today', 'channels', 'brain'].includes(open_()) && !inUse() && !panel) await again();
  }, 6e4);
  document.addEventListener('visibilitychange', () => !document.hidden && feed.asked < Date.now() - 6e4 && ['reels', 'comments', 'topics', 'pulse'].forEach(changed));
  db.listen?.(changed, on => { feed.line = on; paint(); });
}
addEventListener('hashchange', () => me && document.body.className !== 'out' && go());
start().catch(() => view()(h('h1', {}, 'That did not load'), h('p', { class: 'quiet' }, 'Check your connection and open the page again.')));
