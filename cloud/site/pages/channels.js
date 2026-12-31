// The first page after the login: all your channels.
const face = (c, url) => {
  const box = h('span', { class: 'face' }, c.name[0]);
  if (c.avatar && url[c.avatar]) box.replaceChildren(h('img', { src: url[c.avatar], alt: '', onerror: () => box.replaceChildren(c.name[0]) }));
  return box;
};
const openChannel = id => {
  chan = id;
  localStorage.setItem('channel', id);
  location.hash = 'today';
};

const ownerOf = c => feed.teams[c.id]?.people.find(p => p.role === 'owner')?.name || 'another';
// another studio that needs a word: a login on this device, no channel there any more, or no answer
const linkCard = s => {
  const box = h('section', { class: 'card join' }), again_ = async () => { chans = await db.channels(); await refresh(); await channels(); paint(); };
  const drop = small('Disconnect', b => busy(b, async () => { await db.forget(s.ref); await again_(); }));
  const ask = () => {
    const key = h('input', { inputMode: 'numeric', autocomplete: 'one-time-code', maxLength: 10, required: true, 'aria-label': 'Code from the email' });
    box.replaceChildren(h('label', {}, 'Look in your email'), h('p', { class: 'quiet' }, 'The other studio has sent you a code.'), h('form', { class: 'row', onsubmit: ev => { ev.preventDefault(); busy(ev.currentTarget.querySelector('button'), async () => { await db.confirm(s.ref, me.email, key.value.replace(/\D/g, '')); await again_(); }); } }, key, h('button', { class: 'go' }, 'Confirm')));
    key.focus();
  };
  const say_ = { code: ['A channel in another studio', 'You use this device for the first time. Confirm once that it is you.', small('Send me a code', b => busy(b, async () => { await db.knock(s.ref, me.email); ask(); }), 'go')], gone: ['A channel is no longer shared with you', 'The other studio has no channel for you any more.', drop], silent: ['Another studio does not answer', 'Its channel comes back by itself as soon as it does.', drop] }[s.state];
  box.append(h('b', {}, say_[0]), h('p', { class: 'quiet' }, say_[1]), h('div', { class: 'row' }, say_[2]));
  return box;
};

// what is done rarely waits behind two buttons next to the title, and opens as one strip under it
const strips = (...L) => {
  const buttons = L.map(([label, sign, box]) => h('button', { class: 'small', 'aria-expanded': 'false', 'aria-controls': box.id, onclick: ev => {
    const open = box.hidden;
    L.forEach(([, , b], i) => { b.hidden = !(open && b === box); buttons[i].setAttribute('aria-expanded', String(!b.hidden)); });
    if (open) box.querySelector('input')?.focus();
  } }, icon(sign), label));
  L.forEach(([, , b]) => { b.hidden = true; });
  return buttons;
};
const newChannel = () => h('section', { class: 'card strip-card', id: 'newchannel' }, h('div', {}, h('h2', {}, 'A new channel'), h('p', { class: 'quiet' }, 'A channel has its own voice, rules and keys, so it is made on your Mac. Open Claude Code, Codex or Antigravity in the folder of your studio and write:')),
  h('div', { class: 'code' }, h('code', {}, 'I want a new channel'), small('Copy', b => navigator.clipboard.writeText('I want a new channel').then(() => { b.textContent = 'Copied'; }).catch(() => say('Please copy it by hand.')))));

async function channels() {
  const show = view(), asked = route()[0] === 'join', next = c => feed.reels.filter(r => r.channel_id === c.id && r.state === 'approved' && Date.parse(r.slot) > Date.now()).sort(bySlot);
  const url = await db.files(chans.flatMap(c => [c.avatar, ...next(c).slice(0, 4).map(coverPath)]).filter(Boolean)).catch(() => ({}));
  const join = joinForm(), add = chans.some(myMac) && newChannel(), buttons = chans.length > 0 && !asked && strips(['Join with a code', 'people', join], ...(add ? [['New channel', 'plus', add]] : []));
  show(h('header', { class: 'titlebar' }, h('div', {}, h('h1', {}, chans.length === 1 ? 'Your channel' : 'Your channels'), h('p', { class: 'quiet' }, chans.length ? 'Tap a channel to open it.' : 'No channel yet. Write the code from your invitation below.')), buttons && h('div', { class: 'acts' }, buttons)),
    join, buttons && add,
    chans.length > 0 && !asked && brainCard(),
    h('div', { class: chans.length === 1 ? 'chans one' : 'chans' }, chans.map(c => {
      const N = next(c), n = needs(c.id).reduce((s, x) => s + x.n, 0), [light, words] = overall(c.id);
      return h('a', { class: 'chan', href: '#today', onclick: ev => { ev.preventDefault(); openChannel(c.id); } },
        h('header', {}, face(c, url), h('div', {}, h('h2', {}, c.name), h('p', { class: 'quiet' }, [c.handle || '@' + c.id, c.language || 'English', c.studio && `in ${ownerOf(c)}’s studio`, roles[c.id] && feed.teams[c.id]?.people.length > 1 && `your share ${pct(roles[c.id].share)}`].filter(Boolean).join(', ')))),
        N.length > 0 && h('div', { class: 'reelrow' }, N.slice(0, 4).map(r => thumb(r, url))),
        h('p', { class: 'nextup' }, N[0] ? [h('b', {}, `Next: ${when(N[0].slot, c.timezone)}`), h('span', { class: 'quiet' }, N[0].title)] : [h('b', {}, c.paused ? 'Paused' : 'Nothing is planned'), h('span', { class: 'quiet' }, c.paused ? 'Nothing is made or posted' : 'Approve a reel and it gets a time')]),
        h('footer', {}, n ? h('span', { class: 'lamp' }, `${n} ${n === 1 ? 'thing needs' : 'things need'} you`) : h('span', { class: 'quiet' }, 'Nothing needs you'), h('span', { class: `light ${light}` }, words)));
    })), (db.links?.() || []).map(linkCard));
  inUse = () => writing() || (!join.hidden && !!$('#invitation')?.value);      // a code half written is not thrown away by news from outside
  if (asked && route()[1]) $('#invitation').value = decodeURIComponent(route().slice(1).join('/'));
  if (asked || !chans.length) $('#invitation').focus();
}
