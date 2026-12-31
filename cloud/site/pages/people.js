// Partners of one channel: who belongs to it, with which share, who must say yes, and the invitations.
const RULES = { any: 'One yes is enough', majority: 'The majority', all: 'Everyone' };
const ROLE = { owner: 'Owner', approver: 'Admin', viewer: 'Only watches' };
const ruleText = (rule, n) => (n < 2 ? 'As long as you are alone, your yes is enough.' : { any: 'As soon as one of you approves a reel, it gets its time.', majority: n === 2 ? 'With two people, the majority means both.' : `${Math.floor(n / 2) + 1} of ${n} must say yes. One no stops the reel.`, all: `All ${n} must say yes. One no stops the reel.` }[rule]);

async function people() {
  const show = view(), c = here(), T = await db.team(c.id);
  if (!T) return show(h('h1', {}, 'Not found'));
  feed.teams[c.id] = T;
  const P = T.people, me_ = P.find(p => p.me), voters = P.filter(p => p.role !== 'viewer'), own = P.find(p => p.role === 'owner'), given = T.invites.reduce((s, i) => s + +i.share, 0);
  const after = async words => { say(words); if (route()[0] === 'people') await people(); refresh().then(paint); };

  // shares: every number can be changed, and they are saved only when they are 100 together
  const boxes = {}, sum = h('p', { class: 'quiet', role: 'status' }), keep = h('button', { class: 'go small', disabled: true, onclick: ev => busy(ev.currentTarget, async () => { await db.shares(c.id, Object.fromEntries(P.map(p => [p.id, boxes[p.id].value.trim().replace(',', '.')]))); await after('The shares are saved.'); }) }, 'Save the shares');
  const count_ = () => {
    const V = P.map(p => Number(boxes[p.id].value.replace(',', '.'))), all = Math.round(V.reduce((s, x) => s + x, 0) * 100) / 100, changed_ = P.some((p, i) => V[i] !== +p.share), fine = V.every(x => x >= 0 && x <= 100);
    keep.disabled = !changed_ || all !== 100 || !fine;
    keep.hidden = !changed_;
    sum.textContent = !changed_ ? '' : !fine ? 'Each share is a number from 0 to 100.' : all === 100 ? 'Together 100 %.' : all < 100 ? `Together ${pct(all)}, ${pct(100 - all)} are missing.` : `Together ${pct(all)}, that is ${pct(all - 100)} too much.`;
  };
  const row = p => {
    const box = (boxes[p.id] = h('input', { type: 'text', inputMode: 'decimal', value: String(+p.share), 'data-was': String(+p.share), 'aria-label': `Share of ${p.name} in percent`, oninput: count_ }));
    const out = h('button', { class: 'plain small', onclick: () => out.replaceWith(h('span', { class: 'sure' }, small('No', () => people()), small(p.me ? 'Yes, leave' : 'Yes, take out', b => busy(b, async () => {
      await db.remove(c.id, p.id);
      if (!p.me) return after(`${p.name} is out. The share went back to ${own.name}.`);
      chans = await db.channels();
      location.hash = 'channels';
      say(`You left ${c.name}.`);
    }), 'warn'))) }, p.me ? 'Leave' : 'Take out');
    return h('li', {}, h('span', { class: 'face' }, p.name[0]), h('div', {}, h('b', {}, p.name, p.me && ' (you)'), h('span', { class: 'quiet' }, [ROLE[p.role], p.email].filter(Boolean).join(', '))), T.owns ? h('label', { class: 'share' }, box, '%') : h('b', { class: 'share' }, pct(p.share)), (T.owns ? p.role !== 'owner' : p.me && p.role !== 'owner') ? out : h('span'));
  };
  const list_ = h('ul', { class: 'team' }, P.map(row));

  const mail = h('input', { type: 'email', id: 'who', autocomplete: 'off', required: true, placeholder: 'name@gmail.com' }), share = h('input', { type: 'text', id: 'part', inputMode: 'decimal', required: true, placeholder: '40' });
  const invite = T.owns && h('form', { class: 'card', onsubmit: ev => {
    ev.preventDefault();
    const to = mail.value.trim();
    busy(ev.currentTarget.querySelector('.go'), async () => { await db.invite(c.id, to, Number(share.value.replace(',', '.'))); await after(`The invitation is on its way to ${to}.`); });
  } }, h('h2', {}, 'Invite somebody'), h('div', { class: 'pair' }, h('div', {}, h('label', { htmlFor: 'who' }, 'Email'), mail), h('div', {}, h('label', { htmlFor: 'part' }, 'Share in %'), share)),
    h('p', { class: 'note-line' }, 'This person will also become admin'), h('p', { class: 'quiet' }, `The share comes out of yours. You can give up to ${pct(Math.max(0, +own?.share - given))}.`), h('div', { class: 'row' }, h('button', { class: 'go' }, 'Send the invitation')));

  show(h('h1', {}, 'Partners'), h('p', { class: 'quiet' }, P.length === 1 ? `${c.name} belongs to you alone.` : `${count(P.length, 'person', 'people')} run ${c.name} together.`),
    h('section', { class: 'card' }, h('div', { class: 'parts', role: 'img', 'aria-label': P.map(p => `${p.name} ${pct(p.share)}`).join(', ') }, P.filter(p => +p.share > 0).map(p => h('i', { style: `flex:${+p.share}` }, h('span', {}, +p.share >= 12 ? p.name : '')))), list_, T.owns && h('div', { class: 'foot' }, sum, keep), h('p', { class: 'quiet' }, 'The shares are a record for all of you. The website moves no money.')),
    h('div', { class: 'grid' },
      h('section', { class: 'card' }, h('h2', {}, 'Who must approve a reel?'), h('div', { class: 'choices', role: 'radiogroup', 'aria-label': 'Who must approve' }, Object.entries(RULES).map(([k, t]) => h('button', { role: 'radio', 'aria-checked': String(T.rule === k), disabled: !T.owns, onclick: ev => T.rule !== k && busy(ev.currentTarget.firstChild, async () => { await db.channel(c.id, { approval_rule: k }); chans = await db.channels(); await after(`Saved: ${t.toLowerCase()}.`); }) }, h('span', {}, t)))),
        h('p', { class: 'quiet' }, ruleText(T.rule, voters.length)), h('p', { class: 'quiet' }, T.owns ? 'Reels that are already approved stay approved.' : `Only ${own?.name || 'the owner'} can change this.`)),
      invite,
      T.invites.length > 0 && h('section', { class: 'card' }, h('h2', {}, 'Open invitations'), T.invites.map(i => h('div', { class: 'open' }, h('div', {}, h('b', {}, i.email), h('span', { class: 'quiet' }, `${pct(i.share)}, open until ${day(i.until, c.timezone)}`)), small('Take it back', b => busy(b, async () => { await db.cancelInvite(i.id); await after('The invitation no longer works.'); })))))));
  count_();
}

// ---- joining with a code, for somebody who is logged in
const joinForm = () => {
  const box = h('input', { id: 'invitation', autocomplete: 'off', autocapitalize: 'none', spellcheck: false, placeholder: 'The whole code', required: true });
  return h('form', { class: 'card strip-card', id: 'join', onsubmit: ev => {
    ev.preventDefault();
    busy(ev.currentTarget.querySelector('button'), async () => {
      const id = await db.accept(box.value.trim());
      me = await db.me(await db.email());
      chans = await db.channels();
      await refresh();
      say(`Welcome to ${name(id)}.`);
      openChannel(id);
    });
  } }, h('div', {}, h('label', { htmlFor: 'invitation' }, 'Join a channel'), h('p', { class: 'quiet' }, 'Paste the code from your invitation email. It also works for a channel in somebody else’s studio.')), h('div', { class: 'row' }, box, h('button', { class: 'go' }, 'Join')));
};
