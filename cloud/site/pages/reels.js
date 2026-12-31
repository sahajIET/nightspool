// The reels of a channel: what waits for you, what is planned, your backups, and what you skipped.
let tab = 'waiting', spare = null;                      // the open tab, and the backup that would go out next
const TABS = ['waiting', 'way', 'live', 'backup', 'skipped'];
const songs = r => chans.find(c => c.id === r.channel_id)?.songs;
const songName = s => (s.artist ? `${s.title}, ${s.artist}` : s.title);
const GONE = 'This film is no longer on the website. It is still on your Mac';

// the address remembers the tab, so Back leads to the same one
const openTab = k => { tab = k; history.replaceState(null, '', k === 'waiting' ? '#reels' : `#reels/${k}`); };

async function reels() {
  const show = view(), c = here(), [R] = await Promise.all([db.reels(c?.id), c && teamOf(c.id)]);
  const wait = R.filter(r => r.state === 'waiting'), asked = wait.filter(r => r.for_backup && !decided(r)).sort(older), todo = wait.filter(r => !r.for_backup && !decided(r)), others = wait.filter(decided);
  const way = R.filter(r => ['approved', 'change', 'posting', 'failed'].includes(r.state)).sort(bySlot), gone = R.filter(r => r.state === 'skipped'), keep = R.filter(r => r.state === 'backup').sort(older), live = R.filter(r => r.state === 'posted' || liveApps(r).length).sort((a, b) => -bySlot(a, b));
  spare = keep[0] || null;
  const N = { waiting: ['Waiting', todo.length + others.length], way: ['Planned', way.length], live: ['Live', live.length], backup: ['Backup', keep.length + asked.length], skipped: ['Skipped', gone.length] };
  const tabs = h('div', { class: 'tabs' }, Object.entries(N).map(([k, [t, n]]) => h('button', { 'aria-pressed': String(k === tab), onclick: ev => { openTab(k); busy(ev.currentTarget.firstChild, reels); } }, h('span', {}, t), h('b', {}, n))));
  const row = url => (r, i) => line(r, url, i);
  if (tab === 'waiting') {
    const url = todo.length ? await db.files(todo.flatMap(r => [r.preview_path || r.film_path, ...r.cover_paths])) : {}, more = await covers(others);
    show(tabs, h('h1', {}, todo.length ? `${todo.length} ${todo.length === 1 ? 'reel waits' : 'reels wait'} for you` : 'Nothing waits for you'), h('p', { class: 'quiet' }, todo.length ? 'Nothing is posted without your yes.' : `New reels come every day at ${early(c)}.`),
      asked.length > 0 && h('div', { class: 'row' }, h('button', { onclick: ev => { openTab('backup'); busy(ev.target, reels); } }, `${asked.length} backup ${asked.length === 1 ? 'reel needs' : 'reels need'} your yes`)),
      todo.map(r => card(r, url)), others.length > 0 && [h('h2', {}, 'Waiting for your partner'), others.map(row(more))]);
  } else if (tab === 'way') {
    show(tabs, h('h1', {}, 'Planned reels'), h('p', { class: 'quiet' }, way.length ? 'To change a time, use the calendar.' : 'Nothing is planned. A reel comes here when you approve it.'), way.map(row(await covers(way))));
  } else if (tab === 'live') {
    show(tabs, h('h1', {}, 'Live reels'), h('p', { class: 'quiet' }, live.length ? 'They are out. Tap an app to open the reel there.' : 'Nothing is live yet. A reel comes here as soon as it is out.'), live.map(row(await covers(live))));
  } else if (tab === 'skipped') {
    show(tabs, h('h1', {}, 'Skipped reels'), h('p', { class: 'quiet' }, gone.length ? 'They are not posted. You can bring each one back.' : 'Nothing is skipped right now. A reel you skip comes here with your reason, and you can bring it back.'), gone.map(row(await covers(gone))));
  } else {
    const url = await covers([...asked, ...keep]);
    show(tabs, h('h1', {}, 'Backup reels'), h('p', { class: 'quiet' }, `They work for every posting time, ${times(c?.id)}. When no approved reel is ready, your next backup goes out. Each one is used once.`),
      asked.length > 0 && [h('h2', {}, asked.length === 1 ? 'Needs your yes' : 'These need your yes'), asked.map(r => line(r, url))], keep.length > 0 && [h('h2', {}, 'Ready, in this order'), keep.map(row(url))],
      !keep.length && !asked.length && h('p', { class: 'pad' }, 'No backup reel yet. Open a reel and tap Keep as backup.'));
  }
}

// after a decision: back to the list, wherever it was made
const settled = async () => { refresh().then(paint); if (route()[0] === 'reel') location.hash = 'reels'; else await reels(); };

// ---- one reel as a line in a list
const keepIt = (btn, r, more = {}, first = null) => busy(btn, async () => {
  await first?.();
  await db.decide({ p_reel: r.id, p_answer: 'yes', p_film_sha: r.film_sha, p_backup: true, ...more });
  say('Kept as backup. It goes out when no approved reel is ready at a posting time.');
  await settled();
});
const STAYS = 'Your answer is written down. The superadmin has already approved this reel, so it stays.';
const putOff = (btn, r, words) => busy(btn, async () => { const d = await db.decide({ p_reel: r.id, p_answer: 'skip', p_film_sha: r.film_sha }); say(d?.state && d.state !== 'skipped' ? STAYS : words); await settled(); });
const tapSong = (btn, r, after) => busy(btn, async () => {
  const d = await db.song(r.id, !r.song_ok);
  r.song_ok = d.song_ok;
  say(r.song_ok ? 'The song is added.' : 'No song. The reel goes out with our own sound.');
  await after();
});
const wentAsBackup = r => (latest(r, 'yes')?.backup ? 'Your backup, because no approved reel was ready. ' : '');

function line(r, url, i) {
  const badge = { waiting: r.for_backup ? 'New' : 'Waiting', change: 'Changing', approved: 'Ready', failed: 'Failed', posted: 'Live', skipped: 'Skipped', backup: i ? `${i + 1}.` : 'Next' }[r.state] || 'Now';
  const why = { change: () => `You wrote: ${last(r, 'change')}`, skipped: () => (last(r, 'skip') ? `You wrote: ${last(r, 'skip')}` : 'No reason written.'), backup: () => 'You said yes to it as a backup.' }[r.state];
  const text = r.slot && r.state === 'posted' ? `Went out ${when(r.slot, zone(r.channel_id))}` : r.slot ? `${wentAsBackup(r)}Goes out ${when(r.slot, zone(r.channel_id))}` : why ? why() : r.state === 'waiting' && decided(r) ? `You said yes. ${missing(r)}` : r.for_backup ? 'Finished. Shall it be a backup?' : WORD[r.state];
  const song = ['approved', 'backup'].includes(r.state) && songs(r) && r.song?.id, watch = t => h('a', { class: 'btn small', href: `#reel/${r.id}` }, t);
  const btns = [
    song && small(r.song_ok ? 'Remove the song' : 'Add the song', b => tapSong(b, r, reels)),
    r.state === 'approved' && [watch('Watch and edit'), h('a', { class: 'btn small', href: '#calendar' }, 'Move'), small('Take it back', b => putOff(b, r, 'Taken back. You find it under Skipped.'))],
    r.state === 'skipped' && watch('Look again'),
    r.state === 'posted' && watch('Look at it'),
    r.state === 'backup' && [watch('Watch and edit'), small('Take it off', b => putOff(b, r, 'Taken off. You find it under Skipped.'))],
    r.state === 'waiting' && r.for_backup && [small('Keep as backup', b => keepIt(b, r), 'go'), watch('Watch')],
  ].flat().filter(Boolean);
  return h('div', { class: 'slot' }, h('a', { href: `#reel/${r.id}`, tabIndex: -1, 'aria-hidden': 'true' }, thumb(r, url)),
    h('div', {}, h('header', {}, h('b', {}, r.title), h('span', { class: 'state ' + r.state }, badge)), h('p', { class: 'quiet' }, text), liveAt(r), ['waiting', 'change', 'skipped'].includes(r.state) && saidShort(r),
      song && h('p', { class: 'quiet' }, `Song for Instagram: ${songName(r.song)}. ${r.song_ok ? 'Added.' : 'Not added.'} `, h('a', { href: r.song.link, target: '_blank', rel: 'noopener' }, 'Listen')),
      btns.length > 0 && h('div', { class: 'row' }, btns)));
}

// ---- the song for Instagram: only when the switch is on, only after a tap
function songBox(r) {
  if (!songs(r) || !r.song) return false;
  const box = h('div', { class: 'songbox' });
  const flip = ev => {
    const b = ev.currentTarget, t = b.textContent;
    b.disabled = true;
    ownUntil = Date.now() + 5000;
    db.song(r.id, !r.song_ok).then(d => { r.song_ok = d.song_ok; say(r.song_ok ? 'The song is added.' : 'No song. The reel goes out with our own sound.'); draw(); })
      .catch(e => { say(inHead(e.message)); b.disabled = false; b.textContent = t; });
  };
  const draw = () => box.replaceChildren(h('h3', {}, 'Song for Instagram'), ...(r.song.id
    ? [h('p', {}, h('b', {}, songName(r.song))), r.song.why && h('p', { class: 'quiet' }, r.song.why),
      h('div', { class: 'row' }, h('a', { class: 'btn', href: r.song.link, target: '_blank', rel: 'noopener' }, 'Listen'), h('button', { class: r.song_ok ? 'go' : '', 'aria-pressed': String(!!r.song_ok), onclick: flip }, r.song_ok ? 'Added, tap to remove' : 'Add this song')),
      h('p', { class: 'quiet' }, r.song_ok ? 'It runs very quietly under our own sound.' : 'If you do not add it, the reel goes out without a song.')].filter(Boolean)
    : [h('p', { class: 'quiet' }, 'No trending song fits this reel. It goes out with our own sound.')]));
  draw();
  return box;
}

// ---- one reel to decide on: the film on one side, everything else on the other
function card(r, url) {
  let cover = r.cover;
  const kept = r.state === 'backup' || r.for_backup, under = h('div', { class: 'decide' }), own = textsOf(r);
  const film = h('video', { src: url[r.preview_path || r.film_path], controls: true, playsInline: true, preload: 'metadata', poster: url[r.cover_paths[cover - 1]] || '' });
  const pick = h('div', { class: 'covers' }, r.cover_paths.map((p, i) => h('button', { type: 'button', 'aria-pressed': String(i + 1 === cover), 'aria-label': `Cover ${i + 1}`, onclick: () => {
    cover = i + 1;
    [...pick.children].forEach((b, k) => b.setAttribute('aria-pressed', String(k === i)));
  } }, h('img', { src: url[p], alt: '', loading: 'lazy' }))));
  const extra = () => ({ p_cover: r.cover_paths.length ? cover : null });
  const send = (btn, answer, words = '') => busy(btn, async () => {
    await own.flush();
    const d = await db.decide({ p_reel: r.id, p_answer: answer, p_film_sha: r.film_sha, p_words: words, p_backup: false, ...extra() });
    say(answer === 'yes' ? (d.slot ? `Approved. Goes out ${when(d.slot, zone(d.channel_id))}.` : 'Your yes is saved. Now your partner decides.') : ['approved', 'backup'].includes(d.state) ? STAYS : answer === 'change' ? 'Saved. A new version comes to you.' : words ? 'Skipped. Your reason is saved for the next reels.' : 'Skipped. It will not be posted.');
    await settled();
  });
  const ask = (id, title, hint, more, button, go) => {
    const w = h('textarea', { id: id + r.id, placeholder: hint });
    under.replaceChildren(h('label', { htmlFor: id + r.id }, title), ...(more ? [h('p', { class: 'quiet' }, more)] : []), w, h('div', { class: 'row' }, h('button', { onclick: () => under.replaceChildren(...first) }, 'Back'), h('button', { class: 'warn', onclick: ev => go(ev.target, w.value) }, button)));
    w.focus();
  };
  const change = () => ask('w', 'What should change?', 'For example: the voice is too low at the start', '', 'Send', (b, w) => send(b, 'change', w));
  const skip = () => ask('s', 'Why not this one?', 'For example: the pictures are boring, I want it more cinematic', 'You can leave it empty. If you write a reason, the next reels learn from it.', 'Skip it', (b, w) => send(b, 'skip', w.trim()));
  const alone = superFor(r.channel_id) && chans.find(c => c.id === r.channel_id)?.approval_rule !== 'any' && h('p', { class: 'quiet' }, 'Superadmin is on: your yes is enough, nobody else has to answer.');
  const then = h('p', { class: 'quiet' }, 'Nothing is posted without your yes.');
  const first = [
    h('div', { class: 'row' }, h('button', { class: 'go', onclick: ev => send(ev.target, 'yes') }, 'Approve'), h('button', { onclick: change }, 'Change'), h('button', { onclick: skip }, 'Skip')),
    r.state !== 'backup' && h('div', { class: 'row' }, h('button', { onclick: ev => keepIt(ev.target, r, extra(), own.flush) }, 'Keep as backup')), alone, then].filter(Boolean);
  under.append(...first);
  const silence = soon(r.channel_id) ? 'Posting has not started yet, so there is no hurry.' : `No answer by then: ${spare ? `your backup “${spare.title}” goes out instead` : 'nothing is posted, because you have no backup reel'}. This reel keeps waiting for your yes.`;
  db.nextFree(r.id).then(t => t && then.replaceChildren(`Approve now: it goes out ${when(t, zone(r.channel_id))}.${r.state === 'waiting' && !kept ? ' ' + silence : ''}`)).catch(() => {});
  return h('section', { class: 'card review' }, h('header', {}, h('h2', {}, r.title), r.note && h('p', { class: 'quiet' }, r.note), strip(r)),
    h('div', { class: 'screen' }, url[r.preview_path || r.film_path] ? film : h('p', { class: 'nofilm' }, GONE)),
    h('div', { class: 'about' }, under, whoSaid(r),
      r.cover_paths.length > 0 && [h('h3', {}, 'Cover'), pick], songBox(r), own.box, wholeWay(r)));
}

// ---- one reel on its own page, in every state
async function reelPage() {
  const show = view(), id = route()[1], r = (await db.reels()).find(x => x.id === id);
  if (!r) return show(h('h1', {}, 'Not found'), h('p', { class: 'quiet' }, 'This reel is not here any more.'), h('div', { class: 'row' }, h('a', { class: 'btn', href: '#reels' }, 'All reels')));
  if (chan !== r.channel_id) { chan = r.channel_id; paint(); }
  await teamOf(r.channel_id);
  const url = await db.files([r.preview_path || r.film_path, ...r.cover_paths]).catch(() => ({})), back = h('button', { class: 'plain', onclick: () => (history.length > 1 ? history.back() : (location.hash = 'reels')) }, icon('back'), 'Back');
  const film = url[r.preview_path || r.film_path], open = ['waiting', 'backup', 'skipped'].includes(r.state) && !(r.state === 'waiting' && decided(r));
  if (!spare) spare = feed.reels.filter(x => x.channel_id === r.channel_id && x.state === 'backup').sort(older)[0] || null;
  if (open) {
    const hint = !film ? `${GONE}: write under Change what you want.` : r.state === 'backup' ? 'Approve gives it a normal posting time instead.' : r.state === 'skipped' ? 'You skipped this reel. Approve it, keep it as a backup, or write what should change.' : 'Nothing is posted without your yes.';
    show(back, h('h1', {}, { backup: 'Backup reel', skipped: 'Bring it back?' }[r.state] || (r.for_backup ? 'Shall it be a backup?' : 'Your yes is needed')), h('p', { class: 'quiet' }, hint), card(r, url));
  } else {
    const stop = r.state === 'approved' && small('Stop it', b => putOff(b, r, 'Stopped. You find it under Skipped.'), 'warn');
    show(back, h('section', { class: 'card review' }, h('header', {}, h('h1', {}, r.title), strip(r)), h('div', { class: 'screen' }, film ? h('video', { src: film, controls: true, playsInline: true, preload: 'metadata', poster: url[coverPath(r)] || '' }) : thumb(r, url), !film && h('p', { class: 'quiet' }, GONE + '.')),
      h('div', { class: 'about' }, r.state === 'approved' && wentAsBackup(r) && h('p', { class: 'quiet' }, wentAsBackup(r)), r.state === 'change' && h('p', {}, `You wrote: ${last(r, 'change')}`),
        liveAt(r), stop && h('div', { class: 'row' }, h('a', { class: 'btn small', href: '#calendar' }, 'Move'), stop), whoSaid(r),
        textsOf(r).box, wholeWay(r))));
  }
}
