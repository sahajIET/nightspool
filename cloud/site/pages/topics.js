// The ideas of a night, and the ones you saved for another day.
async function topics() {
  const show = view(), c = here(), all = await db.topics(c?.id);
  if (!c) return show(h('h1', {}, 'No topics yet'), h('p', { class: 'quiet' }, 'Topics come at night.'));
  const over = t => Date.now() > closes(c, t.offered_for) + 7 * 36e5;             // that night has ended
  const kept = all.filter(t => t.state === 'saved' || (t.state === 'chosen' && t.saved_at && over(t))), T = all.filter(t => !kept.includes(t)), d = T[0]?.offered_for, L = T.filter(t => t.offered_for === d), past = L.length > 0 && over(L[0]);
  const N = ['no topics', 'one topic', 'two topics', 'three topics', 'four topics', 'five topics'], max = Math.min(5, c.post_times.length || 2), n = L.filter(t => t.state !== 'offered').length, more = L.some(t => t.state === 'offered');
  const after = async words => { words && say(words); await topics(); refresh().then(paint); };
  const tap = t => ev => busy(ev.currentTarget.querySelector('strong'), async () => { await db.choose(t.id, t.state === 'offered'); await after(); });
  const why = t => t.tag && h('i', { class: 'why' }, icon(t.tag.startsWith('For ') ? 'calendar' : 'results'), t.tag);
  const idea = t => h('div', { class: 'idea' },
    h('button', { class: 'topic', 'aria-pressed': String(t.state !== 'offered'), disabled: past || ['making', 'made'].includes(t.state) || !admin(c), onclick: tap(t) },
      h('b', {}, t.score ?? '–'), h('strong', {}, t.question), h('span', {}, t.surprise), why(t),
      t.state !== 'offered' ? h('i', {}, t.state === 'chosen' ? 'Chosen, tap to take it off' : t.state === 'making' ? 'Being made now' : 'Made') : t.risk && h('span', {}, `Weak point: ${t.risk}`)),
    t.state === 'offered' && admin(c) && small('Save for later', b => busy(b, async () => { await db.keep(t.id, true); await after('Saved. You find it below, under Saved for later.'); }), 'plain'));

  const next = nextChoice(c), taken = all.filter(t => t.offered_for === next && ['chosen', 'making', 'made'].includes(t.state)).length, full = !roomFor(c);
  const saved = t => h('div', { class: 'idea kept' }, h('div', { class: 'topic' }, h('b', {}, t.score ?? '–'), h('strong', {}, t.question), h('span', {}, t.surprise), why(t), t.state === 'chosen' && h('i', {}, 'Chosen. It is made as soon as a place is free')),
    admin(c) && h('div', { class: 'row' }, t.state === 'chosen' ? small('Take it off', b => busy(b, async () => { await db.choose(t.id, false); await after('It is only saved again.'); }))
      : [small(`Choose for ${day(next + 'T12:00:00Z', 'UTC')}`, b => busy(b, async () => { await db.choose(t.id, true); await after(`Chosen for ${day(next + 'T12:00:00Z', 'UTC')}.`); }), taken < max ? 'go' : ''), small('Remove', b => busy(b, async () => { await db.keep(t.id, false); await after('Removed.'); }))]));

  const head = !L.length ? 'No topics yet' : past ? `Topics of ${day(d + 'T12:00:00Z', 'UTC')}` : n >= max ? (max === 1 ? 'Your topic is chosen' : max === 2 ? 'Both topics are chosen' : 'All topics are chosen') : !more ? `${inHead(N[n])} ${n === 1 ? 'is' : 'are'} chosen` : `Choose ${n ? N[max - n].replace(' topic', ' more topic') : N[max]}`;
  const under = !nightOn(c) && (!L.length || past) ? 'The night run is off, so no new topics come. You can turn it on under Settings.' : !L.length ? `${ideas(c)} new topics come every night at ${time(nightFor(c).start, c.timezone)}.` : past ? `That night is over. You can still save a topic for another day. New ones come at ${time(nightFor(c).start, c.timezone)}.` : `For ${day(d + 'T12:00:00Z', 'UTC')}. ${n >= max ? 'Sleep well.' : !more ? `New ideas come at ${time(nightFor(c).start, c.timezone)}.` : `If you fall asleep, the best scores are taken at ${time(closes(c, d), c.timezone)}.`}`;
  show(h('h1', {}, head), h('p', { class: 'quiet' }, under), L.length > 0 && h('div', { class: 'topics' }, L.map(idea)), L.length > 0 && h('p', { class: 'quiet pad' }, 'The number is an estimate from 0 to 100. Nobody can promise views.'),
    h('section', { class: 'kept-list' }, h('h2', {}, 'Saved for later'), full && h('p', { class: 'quiet' }, `${c.stock || 6} reels are planned or wait for your yes, so no new one is made right now. A topic you choose is made when a place gets free.`),
      kept.length ? h('div', { class: 'topics' }, kept.map(saved)) : h('p', { class: 'quiet' }, 'Nothing is saved. Tap Save for later under a topic you like, and choose it on another day.')));
}
