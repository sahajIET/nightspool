// The settings of one channel, for its owner and its admins.
const CLOCK = [...Array(48)].map((_, i) => `${String(i >> 1).padStart(2, '0')}:${i % 2 ? '30' : '00'}`);
const flip = (on, label, job, off = false) => h('button', { role: 'switch', 'aria-checked': String(!!on), 'aria-labelledby': label, disabled: off, onclick: ev => job(ev.currentTarget.firstChild) }, h('span'));

async function settings() {
  const show = view(), c = here();
  if (!c || !admin(c)) return show(h('h1', {}, 'Not found'));
  const z = c.timezone, V = feed.health?.channels?.[c.id]?.mac?.voices, engine = c.voice?.engine || 'device', mac = myMac(c) ? 'your Mac' : 'the Mac of the studio';
  const save = (btn, change, words) => busy(btn, async () => { await db.channel(c.id, change); chans = await db.channels(); say(words); if (route()[0] === 'settings') await settings(); refresh().then(paint); });
  const turn = (key, title, on, off, saidOn, saidOff) => h('div', { class: 'switch' }, h('div', {}, h('b', { id: key + c.id }, title), h('p', { class: 'quiet' }, c[key] ? on : off)), flip(c[key], key + c.id, b => save(b, { [key]: !c[key] }, c[key] ? saidOff : saidOn)));

  const code = cmd => h('div', { class: 'code' }, h('code', {}, cmd), small('Copy', b => navigator.clipboard.writeText(cmd).then(() => { b.textContent = 'Copied'; }).catch(() => say('Please copy it by hand.'))));

  // the night run. Its alarm is set up once on the Mac; from then on this switch decides, and the Mac asks before it starts and before every new reel
  const N = feed.health?.channels?.[c.id]?.mac?.night, ready = c.night !== false || !!N?.on, begins = time(nightFor(c).search, z);
  const night_ = h('div', { class: 'switch' }, h('div', {}, h('b', { id: 'night' + c.id }, 'Night run'),
      h('p', { class: 'quiet' }, c.night !== false ? (c.paused ? 'On, but everything is paused, so nothing is made at night.' : `On. Every night at ${begins} ${mac} looks for topics and makes new reels.`) : ready ? 'Off. No topics and no new reels at night. Approved reels still go out at their time.' : `Not set up yet on ${mac}.`),
      !ready && myMac(c) && h('details', {}, h('summary', {}, 'How to set it up'), h('p', { class: 'quiet' }, 'Open the Terminal on your Mac in the studio’s folder and run this once. Keep the Mac plugged in and open at night.'), code('bash night/switch.sh on'))),
    flip(c.night !== false, 'night' + c.id, b => save(b, { night: c.night === false }, c.night === false ? `On. The next night starts at ${begins}.` : N?.running ? 'Off. The reel in work is finished, then your Mac stops.' : 'Off. Nothing is made at night.'), !ready));

  // who does the thinking: what the Mac says, so it is always the one that is really used
  const H_ = helperOf(feed.health?.channels?.[c.id]), helper_ = feed.health?.channels?.[c.id]?.at && h('div', { class: 'helper' }, h('div', {}, logo(H_.id), h('div', {}, h('b', {}, H_.name), h('p', { class: 'quiet' }, 'Does the thinking.'))),
    myMac(c) && h('details', {}, h('summary', {}, 'Use another one'), h('p', { class: 'quiet' }, 'Open the Terminal on your Mac in the studio’s folder. It counts from the next night on, for all your channels.'), Object.keys(HELPERS).filter(k => k !== H_.id).map(k => [h('p', { class: 'named' }, logo(k), HELPERS[k]), code(`python3 studio/engines.py use ${k}`)])));

  // the start of the night: the estimate below follows the choice before anything is saved
  const at = (c.night_at || '00:30').slice(0, 5), pick = h('select', { id: 'start' }, [...new Set([...CLOCK, at])].sort().map(t => h('option', { value: t, selected: t === at }, oclock(t)))), guess = h('div', { role: 'status' });
  const zones = [...new Set([z, ...(Intl.supportedValuesOf?.('timeZone') || [])])].sort(), where = h('select', { id: 'zone', disabled: !owns(c) }, zones.map(t => h('option', { value: t, selected: t === z }, t.replaceAll('_', ' '))));
  const keep = h('button', { class: 'go', disabled: true, onclick: ev => save(ev.currentTarget, { ...(pick.value !== at && { night_at: pick.value }), ...(where.value !== z && { timezone: where.value }) }, 'Saved. The Mac follows within a minute.') }, 'Save');
  const draw = () => {
    const t = { ...c, timezone: where.value, night_at: pick.value }, n = nightFor(t);
    keep.disabled = pick.value === at && where.value === z;
    guess.replaceChildren(...(!nightOn(c) ? [h('p', { class: 'quiet' }, 'This counts as soon as the night run is on again.')] : [h('p', { class: 'quiet' }, `At ${time(n.search, t.timezone)} ${mac} looks for topics. At ${time(n.start, t.timezone)} you get them and the making starts as soon as you have chosen, at ${time(n.closes, t.timezone)} at the latest. It ends at ${time(n.ends, t.timezone)}, ${span(n.first - n.ends)} before the first post.`), estimate(t, n)]));
  };
  pick.addEventListener('change', draw);
  where.addEventListener('change', draw);
  draw();

  const voice = (key, sign, title, text, extra) => h('div', { class: 'switch' }, h('div', {}, h('b', { id: 'voice-' + key, class: 'named' }, logo(sign), title), h('p', { class: 'quiet' }, text), extra), flip(engine === key, 'voice-' + key, b => engine !== key && save(b, { voice: { engine: key } }, key === 'device' ? 'Your Mac speaks again.' : 'ElevenLabs speaks from the next reel on.'), engine === key || !V?.[key]?.ok));
  const eleven = V?.elevenlabs;
  const how = (title, ...kids) => myMac(c) && h('details', {}, h('summary', {}, title), kids);

  // where the studio posts by itself, and from which day on. Only the owner turns these
  const A = feed.health?.channels?.[c.id]?.apps || {}, begun = feed.reels.some(r => r.channel_id === c.id && ['posting', 'posted'].includes(r.state));
  const app_ = a => {
    const on = (c.apps || []).includes(a), key = !!A[a]?.key;
    return h('div', { class: 'switch' }, h('div', {}, h('b', { id: 'app-' + a, class: 'named' }, logo(a), APP[a]), h('p', { class: 'quiet' }, on ? 'On. Approved reels go out by themselves at their time.' : key ? 'Off. You get an email at each posting time and post by hand.' : 'Not connected yet. You get an email at each posting time and post by hand.')),
      flip(on, 'app-' + a, b => save(b, { apps: on ? c.apps.filter(x => x !== a) : [...(c.apps || []), a] }, on ? `${APP[a]} is off. You post there by hand.` : `${APP[a]} is on. The next approved reel goes out by itself.`), !owns(c) || (!on && !key)));
  };
  const first_ = !begun && h('div', { class: 'day1' }, h('label', { htmlFor: 'first' }, 'First posting day'), h('input', { type: 'date', id: 'first', value: c.starts_on || '', min: today(z), disabled: !owns(c), onchange: ev => { const v = ev.currentTarget.value; if (v && v !== c.starts_on) save(ev.currentTarget, { starts_on: v }, `Posting starts on ${day(v + 'T12:00:00Z', 'UTC')}. Planned reels moved with it.`); } }), h('p', { class: 'quiet' }, 'Before this day nothing goes out. Planned reels move with it.'));
  show(h('h1', {}, 'Settings'), h('p', { class: 'quiet' }, `${c.name}. The owner and the admins see this page.`),
    h('div', { class: 'grid' },
      h('section', { class: 'card' }, h('h2', {}, 'The night'), night_, helper_, h('div', { class: 'pair even' }, h('div', {}, h('label', { htmlFor: 'start' }, 'Topics and start'), pick), h('div', {}, h('label', { htmlFor: 'zone' }, 'Time zone'), where)), guess, h('div', { class: 'row' }, keep)),
      h('section', { class: 'card' }, h('h2', {}, 'Voice'),
        voice('device', 'voice', 'Voice on this Mac', V?.device?.ok ? `The cloned voice, made on ${mac}. Model: ${V.device.name}, ${V.device.detail}. It is free, and nothing leaves the Mac.` : `No voice found yet on ${mac}. It is learned from five short sample recordings.`,
          !V?.device?.ok && how('How to make it', h('p', { class: 'quiet' }, 'Record five clips of 10 to 15 seconds: calm, told, hook, asks and close. The recording guide lies next to them. Put them into the folder voice/recordings of this channel on your Mac. Then open the Terminal in the studio’s folder and run this.'), code('./setup.sh voice'))),
        voice('elevenlabs', 'elevenlabs', 'ElevenLabs', eleven?.ok ? `Connected. Voice: ${eleven.name}. Model: ${eleven.detail}. ElevenLabs charges your own account.` : 'Not connected. It uses your own ElevenLabs account and voice, and it costs their fee.',
          !eleven?.ok && how('How to connect it', h('p', { class: 'quiet' }, 'Open the Terminal on your Mac in the studio’s folder and run this. It asks for your key there. The key stays in your Mac’s Keychain and never comes to this website.'), code('bash studio/connect-elevenlabs.sh'),
            h('p', { class: 'quiet' }, 'Then you choose a voice of your account, or clone your own from sample recordings in the folder voice/recordings, one to two minutes together. Cloning needs their Starter plan or a higher one.'))),
        h('p', { class: 'quiet' }, 'A change counts from the next reel on. With ElevenLabs your Mac sends only the spoken lines and gets the sound back. Everything else stays the same.')),
      h('section', { class: 'card' }, h('h2', {}, 'Runs by itself'),
        turn('songs', 'Trending song on Instagram', 'On. The studio suggests a song for each reel, and you decide.', 'Off. Reels go out with our own sound, and nobody asks you.', 'On. Suggestions come with the next night run.', 'Off. No reel gets a song.'),
        turn('replies', 'Automatic replies', 'On. The first 10 normal comments on each reel are answered by themselves, on each app. Criticism, personal questions and spam wait for you.', 'Off. You find a suggestion for every comment under Comments, and you send it.', 'On. The studio answers by itself now.', 'Off. Nothing is answered without your tap.')),
      h('section', { class: 'card' }, h('h2', {}, 'Posting'), h('p', { class: 'quiet' }, `${count(c.post_times.length, 'reel')} a day, at ${says(c.post_times)}. ${c.approval_rule === 'any' ? 'One yes is enough.' : c.approval_rule === 'all' ? 'Everyone must approve.' : 'The majority must approve.'}`), first_, app_('instagram'), app_('youtube'),
        h('div', { class: 'row' }, h('a', { class: 'btn', href: '#calendar' }, 'Change the times'), h('a', { class: 'btn', href: '#people' }, 'Partners'), h('button', { class: c.paused ? 'go' : 'warn', onclick: ev => save(ev.currentTarget, { paused: !c.paused }, c.paused ? 'Running again.' : 'Paused. Nothing is made or posted.') }, c.paused ? 'Start again' : 'Pause everything')))));
}
const signOut = async () => { await db.leave(); location.hash = ''; location.reload(); };
