// The only file that talks to a storeroom. The keys here are public ones: what a person may see or do is decided in each database.
// This website can be connected to several studios: its own, and those of other people who invited you. Each one has its own login; nothing is copied from one to the other.

// the door of a studio for invited people: address and code become a login
const knockAt = async (url, email, code) => {
  const r = await fetch(`${url}/functions/v1/join`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ email, code }) }), a = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(a.error || 'that did not work, please try again');
  return a;
};

// ---- one connection to one storeroom
const connect = ({ url, key, ref }) => {
  const c = supabase.createClient(url, key, { auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: !ref, ...(ref && { storageKey: `studio-${ref}` }) } });
  const ok = async q => {
    const { data, error } = await q;
    if (error) throw new Error(error.message);
    return data;
  };
  const from = (q, channel) => (channel ? q.eq('channel_id', channel) : q);
  return {
    email: async () => (await c.auth.getSession()).data.session?.user.email,
    sendCode: email => ok(c.auth.signInWithOtp({ email, options: { shouldCreateUser: false, ...(!ref && { emailRedirectTo: location.origin }) } })),
    enterCode: (email, token) => ok(c.auth.verifyOtp({ email, token, type: 'email' })),
    leave: () => c.auth.signOut({ scope: 'local' }),
    me: async email => (await ok(c.from('people').select('*').eq('email', email.toLowerCase())))[0],
    channels: () => ok(c.from('channels').select('*').order('created_at')),
    channel: (id, change) => ok(c.rpc('set_channel', { p_channel: id, p_change: change })),
    reels: channel => ok(from(c.from('reels').select('*, decisions(answer, words, bypass, backup, at, film_sha, person_id), posts(platform, state, url, posted_at, numbers(age_hours, data, taken_at))'), channel).order('created_at', { ascending: false }).limit(60)),
    topics: async channel => {
      const now = await ok(from(c.from('topics').select('*'), channel).in('state', ['offered', 'chosen', 'making', 'made']).order('offered_for', { ascending: false }).order('score', { ascending: false, nullsFirst: false }).limit(20));
      const kept = await ok(from(c.from('topics').select('*'), channel).in('state', ['saved', 'chosen']).not('saved_at', 'is', null).order('saved_at', { ascending: false }).limit(60)).catch(() => []);      // an older studio of somebody else has no saved topics yet
      return [...now, ...kept.filter(k => !now.some(t => t.id === k.id))];
    },
    comments: () => ok(c.from('comments').select('*, posts(platform, url, reels(title, slug, channel_id))').order('at', { ascending: false }).limit(200)),
    events: () => ok(c.from('events').select('*').order('at', { ascending: false }).limit(30)),
    health: () => ok(c.rpc('health')),
    brains: channel => ok(from(c.from('brains').select('*'), channel)).catch(() => []),      // an older studio of somebody else has none
    stopLesson: (channel, id) => ok(c.rpc('stop_lesson', { p_channel: channel, p_id: id })),
    roles: () => ok(c.from('channel_people').select('channel_id, person_id, role, share')),
    team: channel => ok(c.rpc('team', { p_channel: channel })),
    setSuper: on => ok(c.rpc('set_super', { p_on: on })),
    invite: (channel, email, share) => ok(c.rpc('invite', { p_channel: channel, p_email: email, p_share: share })),
    cancelInvite: id => ok(c.rpc('cancel_invite', { p_invite: id })),
    shares: (channel, list) => ok(c.rpc('set_shares', { p_channel: channel, p_shares: list })),
    remove: (channel, person) => ok(c.rpc('remove_person', { p_channel: channel, p_person: person })),
    // a wrong code comes back as an answer, not as an error, so that the storeroom can count the tries
    accept: async code => {
      const a = await ok(c.rpc('accept_invite', { p_code: code }));
      if (!a.ok) throw new Error(a.why);
      return a.channel;
    },
    sign: (paths, seconds) => ok(c.storage.from('films').createSignedUrls(paths, seconds)),
    studios: () => ok(c.from('studios').select('ref, key').order('added')),
    addStudio: (r, k) => ok(c.rpc('add_studio', { p_ref: r, p_key: k })),
    dropStudio: r => ok(c.from('studios').delete().eq('ref', r)),
    nextFree: id => ok(c.rpc('next_free', { p_reel: id })),
    decide: a => ok(c.rpc('decide', a)),
    move: a => ok(c.rpc('move_reel', a)),
    plan: a => ok(c.rpc('set_plan', a)),
    song: (id, on) => ok(c.rpc('choose_song', { p_reel: id, p_on: on })),
    texts: (id, now, was) => ok(c.rpc('set_texts', { p_reel: id, p_new: now, p_was: was })),
    choose: (id, on) => ok(c.rpc('choose_topic', { p_topic: id, p_on: on })),
    keep: (id, on) => ok(c.rpc('save_topic', { p_topic: id, p_on: on })),
    answer: (id, text) => ok(c.rpc('answer_comment', { p_comment: id, p_text: text })),
    commentDo: (id, what) => ok(c.rpc('comment_do', { p_comment: id, p_what: what })),
    enter: token_hash => ok(c.auth.verifyOtp({ token_hash, type: 'email' })),
    // tells the page which table changed, and whether the line to the storeroom is open
    listen: (changed, line) => {
      const l = c.channel('studio');
      for (const table of ['channels', 'topics', 'reels', 'posts', 'comments', 'pulse', 'channel_people', 'brains']) l.on('postgres_changes', { event: '*', schema: 'public', table }, () => changed(table));
      l.subscribe(s => line(s === 'SUBSCRIBED'));
    },
  };
};

// ---- all studios together. A channel of another studio is called "ref:id" on this website; the pages do not notice the difference
window.makeDb = (open = connect, knock = knockAt) => {
  const home = open(CONFIG), HOME = new URL(CONFIG.url).hostname.split('.')[0], others = new Map(), whose = new Map();
  let heard = null;
  const soon = (p, ms = 5000) => Promise.race([p, new Promise((_, no) => setTimeout(() => no(new Error('this studio does not answer')), ms))]);
  const split = id => { const i = String(id ?? '').indexOf(':'); return i < 0 ? [home, id] : [others.get(id.slice(0, i))?.api, id.slice(i + 1)]; };
  const at = id => { const [api, own] = split(id); if (!api) throw new Error('this studio is not connected'); return [api, own]; };
  const by = id => (whose.has(id) ? others.get(whose.get(id))?.api || home : home);        // reels, topics, comments and invitations have a number that exists only once in the world
  // a studio that did not answer is left alone for a minute, so that my own channels never wait for it
  const quiet = s => { s.silent = true; s.rest = Date.now() + 6e4; };
  const live = () => [...others.values()].filter(s => s.state === 'open' && !(s.rest > Date.now()));
  const web = u => (/^https:\/\//.test(u || '') ? u : null);                                // what another studio sends is only shown: no address but a real web address
  const mark = (s, id) => { if (id) whose.set(id, s.ref); };
  const tag = {
    channel: (s, c) => ({ ...c, id: `${s.ref}:${c.id}`, avatar: c.avatar && `${s.ref}:${c.avatar}`, studio: s.ref }),
    reel: (s, r) => (mark(s, r.id), { ...r, channel_id: `${s.ref}:${r.channel_id}`, film_path: `${s.ref}:${r.film_path}`, preview_path: r.preview_path && `${s.ref}:${r.preview_path}`, cover_paths: (r.cover_paths || []).map(p => `${s.ref}:${p}`), ...(r.song && { song: { ...r.song, link: web(r.song.link) } }), posts: (r.posts || []).map(p => ({ ...p, url: web(p.url) })) }),
    row: (s, x) => (mark(s, x.id), { ...x, channel_id: x.channel_id && `${s.ref}:${x.channel_id}` }),
    comment: (s, x) => (mark(s, x.id), { ...x, posts: x.posts && { ...x.posts, url: web(x.posts.url), reels: x.posts.reels && { ...x.posts.reels, channel_id: `${s.ref}:${x.posts.reels.channel_id}` } } }),
  };
  // everything of all studios in one list. If my own does not answer, that is an error; if another one does not, its channels say so
  const all = async (what, how) => {
    const L = live(), [own, ...rest] = await Promise.allSettled([home[what](), ...L.map(async s => (await soon(s.api[what]())).map(x => how(s, x)))]);
    if (own.status === 'rejected') throw own.reason;
    L.forEach((s, i) => (rest[i].status === 'rejected' ? quiet(s) : (s.silent = false)));
    return [...own.value, ...rest.flatMap(r => (r.status === 'fulfilled' ? r.value : []))];
  };
  const one = async (what, channel, how) => {
    if (!channel) return all(what, how);
    const [api, own] = at(channel), L = await api[what](own), s = channel.includes(':') && others.get(channel.split(':')[0]);
    return s ? L.map(x => how(s, x)) : L;
  };

  // the other studios: known to my storeroom, logged in on this device or not yet
  const wake = async ({ ref, key }) => {
    const s = others.get(ref) || { ref, key, api: open({ url: `https://${ref}.supabase.co`, key, ref }) };
    others.set(ref, s);
    if (s.rest > Date.now()) return;
    try {
      const mail = await soon(s.api.email());
      if (!mail) return void (s.state = 'code');
      s.me = await soon(s.api.me(mail));
      s.state = s.me ? 'open' : 'gone';
      s.silent = false;
      if (heard && !s.heard) { s.heard = true; s.api.listen(heard, () => {}); }
    } catch {
      s.state = 'open';
      quiet(s);
    }
  };

  // the browser keeps a picture as long as its address stays the same, so signed addresses are kept until they end
  const KEEP = 'files', DAY = 864e5;
  const files = async paths => {
    const now = Date.now(), film = p => /\.mp4$/.test(p);
    let K = {};
    try { K = Object.fromEntries(Object.entries(JSON.parse(localStorage.getItem(KEEP)) || {}).filter(([, f]) => f.till > now + 36e5)); } catch { /* nothing kept */ }
    const need = [...new Set(paths.filter(Boolean))].filter(p => !K[p]), groups = {};
    for (const p of need) (groups[`${/^[a-z0-9]{20}:/.test(p) ? p.slice(0, 20) : ''}|${film(p)}`] ??= []).push(p);
    await Promise.all(Object.entries(groups).map(async ([g, L]) => {
      const [ref, isFilm] = g.split('|'), s = ref && others.get(ref), long = isFilm === 'true' ? DAY / 2 : DAY * 6;
      if (ref && s?.state !== 'open') return;
      const got = await (ref ? soon(s.api.sign(L.map(p => p.slice(21)), long / 1000)).catch(() => []) : home.sign(L, long / 1000));
      got.forEach(f => f.signedUrl && (K[ref ? `${ref}:${f.path}` : f.path] = { url: f.signedUrl, till: now + long }));
    }));
    try { localStorage.setItem(KEEP, JSON.stringify(K)); } catch { /* private window: it simply asks again */ }
    return Object.fromEntries(paths.map(p => [p, K[p]?.url]));
  };

  // an invitation code can begin with the address of its studio: "ref-ABCDE-FGHJK"
  const read = code => { const m = /^\s*([a-z0-9]{20})\s*[-:. ]\s*(.+)$/.exec(code); return m ? [m[1] === HOME ? '' : m[1], m[2].trim()] : ['', code.trim()]; };

  return {
    ...home,
    leave: async () => { localStorage.removeItem(KEEP); await Promise.allSettled([...others.values()].map(s => s.api.leave())); return home.leave(); },
    channels: async () => {
      const L = await home.studios().catch(() => []);
      await Promise.all(L.map(wake));
      [...others.keys()].filter(r => !L.some(s => s.ref === r)).forEach(r => others.delete(r));
      const list = await all('channels', tag.channel);
      for (const s of live()) if (!s.silent && !list.some(c => c.studio === s.ref)) s.state = 'gone';        // I left, or somebody took me out
      return list;
    },
    // what the page has to say about the other studios: 'code' = log in once on this device, 'gone' = no channel there any more, 'silent' = no answer
    links: () => [...others.values()].map(s => ({ ref: s.ref, state: s.silent ? 'silent' : s.state })).filter(s => s.state !== 'open'),
    knock: async (ref, email) => others.get(ref).api.sendCode(email),
    confirm: async (ref, email, code) => { others.get(ref).rest = 0; await others.get(ref).api.enterCode(email, code); await wake(others.get(ref)); },
    forget: async ref => { await others.get(ref)?.api.leave().catch(() => {}); others.delete(ref); await home.dropStudio(ref); },
    superIn: channel => { const [api] = split(channel), s = [...others.values()].find(s => s.api === api); return s ? !!s.me?.super_on : null; },
    setSuper: async on => {
      const now = await home.setSuper(on);
      const L = live().filter(s => s.me?.is_owner), R = await Promise.allSettled(L.map(async s => { s.me.super_on = await soon(s.api.setSuper(on)); }));
      if (R.some(r => r.status === 'rejected')) throw new Error('one studio did not answer. Please turn the switch again');
      return now;
    },
    reels: ch => one('reels', ch, tag.reel),
    topics: ch => one('topics', ch, tag.row),
    comments: () => all('comments', tag.comment),
    brains: () => all('brains', tag.row),
    stopLesson: (channel, id) => { const [api, ch] = split(channel); return api.stopLesson(ch, id); },
    events: () => all('events', (s, e) => ({ ...e, channel_id: `${s.ref}:${e.channel_id}` })),
    roles: () => all('roles', (s, r) => ({ ...r, channel_id: `${s.ref}:${r.channel_id}` })),
    health: async () => {
      const L = live(), [own, ...rest] = await Promise.allSettled([home.health(), ...L.map(s => soon(s.api.health()))]);
      if (own.status === 'rejected') throw own.reason;
      const H = own.value;
      L.forEach((s, i) => { const h = rest[i].status === 'fulfilled' && rest[i].value; if (h && H) for (const [id, x] of Object.entries(h.channels)) H.channels[`${s.ref}:${id}`] = { ...x, now: h.now, tick: h.tick }; });
      return H;
    },
    files,
    team: async ch => { const [api, id] = at(ch), T = await api.team(id); T?.invites?.forEach(i => ch.includes(':') && whose.set(i.id, ch.split(':')[0])); return T; },
    channel: (ch, change) => { const [api, id] = at(ch); return api.channel(id, change); },
    invite: (ch, email, share) => { const [api, id] = at(ch); return api.invite(id, email, share); },
    shares: (ch, list) => { const [api, id] = at(ch); return api.shares(id, list); },
    remove: (ch, person) => { const [api, id] = at(ch); return api.remove(id, person); },
    plan: a => { const [api, id] = at(a.p_channel); return api.plan({ ...a, p_channel: id }); },
    cancelInvite: id => by(id).cancelInvite(id),
    nextFree: id => by(id).nextFree(id),
    decide: async a => { const r = await by(a.p_reel).decide(a), s = others.get(whose.get(a.p_reel)); return s && r ? tag.reel(s, r) : r; },
    move: a => by(a.p_reel).move(a),
    song: (id, on) => by(id).song(id, on),
    texts: (id, now, was) => by(id).texts(id, now, was),
    choose: (id, on) => by(id).choose(id, on),
    keep: (id, on) => by(id).keep(id, on),
    answer: (id, text) => by(id).answer(id, text),
    commentDo: (id, what) => by(id).commentDo(id, what),
    join: async (email, code) => home.enter((await knock(CONFIG.url, email, read(code)[1])).token_hash),
    accept: async code => {
      const [ref, short] = read(code);
      if (!ref) return home.accept(short);
      // another studio: its door gives a login for my address and its public key; my own storeroom remembers the studio for my other devices
      const mail = await home.email(), url = `https://${ref}.supabase.co`, a = await soon(knock(url, mail, short), 20000), s = { ref, key: a.key, api: open({ url, key: a.key, ref }) };
      await s.api.enter(a.token_hash);
      const id = await s.api.accept(short);
      await home.addStudio(ref, a.key);
      others.set(ref, s);
      await wake(s);
      if (s.me?.is_owner) s.me.super_on = await s.api.setSuper(!!(await home.me(mail))?.super_on).catch(() => s.me.super_on);      // the switch stands the same everywhere
      return `${ref}:${id}`;
    },
    listen: (changed, line) => { heard = changed; home.listen(changed, line); live().forEach(s => { if (!s.heard) { s.heard = true; s.api.listen(changed, () => {}); } }); },
  };
};
