// Small helpers every page uses. Text always goes in as text, never as code.
const $ = s => document.querySelector(s);
const app = $('#app'), db = makeDb();
let me, chans = [], chan = null;                       // who is logged in, their channels, and the open one
let letGo = null;                                      // what Escape does on this page
let inUse = () => false;                               // a page says here that a change from outside must wait

const h = (tag, props = {}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'class') e.className = v;
    else if (k in e && k !== 'list') e[k] = v;
    else e.setAttribute(k, v);
  }
  e.append(...kids.flat(9).filter(x => x != null && x !== false));
  return e;
};

// ---- pages: a slow page never paints over the one that was opened after it
let visit = 0;
const view = () => {
  const mine = visit;
  return (...kids) => {
    if (mine !== visit) return;
    app.classList.remove('wide');
    letGo = null;
    inUse = writing;
    $('#fresh').hidden = true;
    app.replaceChildren(...kids.flat(9).filter(Boolean));
    scrollTo(0, 0);
    return true;
  };
};
// a change from outside never throws away what somebody is writing or watching
const writing = () => [...app.querySelectorAll('textarea')].some(t => t.value !== (t.dataset.was ?? '')) || [...app.querySelectorAll('video')].some(v => !v.paused || v.currentTime > 0);
const route = () => location.hash.slice(1).split('/');
const here = () => chans.find(c => c.id === chan) || chans[0];
// who I am in a channel. The storeroom asks the same questions again at every tap
let roles = {};
const superOn = () => !!(me?.is_owner && me.super_on && typeof superPage === 'function');      // the switch of the superadmin lies in the storeroom, the same on every device
const superFor = id => superOn() && (db.superIn?.(id) ?? true);                                // and in every other studio that invited them
const owns = c => roles[c?.id]?.role === 'owner';
const admin = c => ['owner', 'approver'].includes(roles[c?.id]?.role);
const myMac = c => owns(c) && !c.studio;                                                        // is it this person's own Mac that makes the reels of this channel?
const pct = n => `${+(+n).toFixed(2)} %`;

let hush;
const say = text => {
  const b = $('#toast');
  b.textContent = text;
  b.className = 'on';
  clearTimeout(hush);
  hush = setTimeout(() => (b.className = ''), 4200);
};
const inHead = t => t.replace(/\b[a-z]/, c => c.toUpperCase());

// one thing at a time: while something is being saved, no other button works
let ownUntil = 0;
const busy = async (btn, job) => {
  const all = [...document.querySelectorAll('#app button')].filter(b => !b.disabled), field = btn.matches?.('input, select'), t = btn.textContent;
  all.forEach(b => (b.disabled = true));
  if (!field) btn.textContent = 'One moment…';
  ownUntil = Date.now() + 6e4;
  try {
    return await job();
  } catch (e) {
    say(e.message === 'Failed to fetch' ? 'No connection. Please try again.' : e.message[0].toUpperCase() + e.message.slice(1));
    if (!field) btn.textContent = t;
    all.forEach(b => (b.disabled = false));
  } finally {
    ownUntil = Date.now() + 1500;                       // the page has just drawn its own change
  }
};

// ---- time, always in the channel's own time zone
const zone = id => chans.find(c => c.id === id)?.timezone || 'Asia/Kolkata';
const name = id => chans.find(c => c.id === id)?.name || id;
const day = (t, z) => new Intl.DateTimeFormat('en-GB', { weekday: 'short', day: 'numeric', month: 'short', timeZone: z }).format(new Date(t));
const time = (t, z) => new Intl.DateTimeFormat('en-US', { hour: 'numeric', minute: '2-digit', timeZone: z }).format(new Date(t)).toLowerCase();
const when = (t, z) => `${day(t, z)}, ${time(t, z)}`;
const today = z => new Intl.DateTimeFormat('sv-SE', { timeZone: z, dateStyle: 'short' }).format(new Date());
const oclock = t => time(`2026-01-01T${t.slice(0, 5)}:00Z`, 'UTC');
const list = L => (L.length < 2 ? L.join('') : `${L.slice(0, -1).join(', ')} and ${L.at(-1)}`);
const says = T => list([...T].sort().map(oclock));
const times = id => says(chans.find(c => c.id === id)?.post_times || ['09:00', '19:00']);
const span = ms => {
  const m = Math.max(0, Math.round(ms / 6e4)), d = Math.floor(m / 1440), hr = Math.floor((m % 1440) / 60);
  if (d) return `${d} ${d === 1 ? 'day' : 'days'}${hr ? ` ${hr} h` : ''}`;
  if (hr) return `${hr} h${m % 60 ? ` ${m % 60} min` : ''}`;
  return m < 1 ? 'less than a minute' : `${m} min`;
};
const ago = t => (Date.now() - Date.parse(t) < 9e4 ? 'just now' : `${span(Date.now() - Date.parse(t))} ago`);
// the email with new reels comes one hour before the day's first post
const early = c => {
  const t = [...(c?.special?.[today(c.timezone)] || c?.post_times || ['09:00'])].sort()[0];
  return oclock(`${String(t.slice(0, 2) - 1).padStart(2, '0')}${t.slice(2, 5)}`);
};
// the first posting day, while it is still ahead
const soon = id => {
  const c = chans.find(c => c.id === id), d = c?.starts_on;
  return d && d > today(c.timezone) ? d : '';
};

// ---- reels
const WORD = { waiting: 'Waits for you', approved: 'Approved', backup: 'Backup', change: 'Being changed', skipped: 'Skipped', posting: 'Going out now', posted: 'Live', failed: 'Could not be posted' };
const latest = (r, a) => r.decisions.filter(d => d.answer === a).sort((x, y) => (x.at < y.at ? 1 : -1))[0];
const last = (r, a) => latest(r, a)?.words || '';
// have I done my part? With superadmin on, a reel that still waits always needs just my yes
const decided = r => !superFor(r.channel_id) && r.decisions.some(d => d.person_id === (roles[r.channel_id]?.person_id ?? me.id) && d.film_sha === r.film_sha && d.answer === 'yes');
const older = (a, b) => (a.created_at < b.created_at ? -1 : 1);
const bySlot = (a, b) => ((a.slot || '9') < (b.slot || '9') ? -1 : 1);
const coverPath = r => r.cover_paths[r.cover - 1] || r.cover_paths[0];
const covers = R => db.files(R.map(coverPath).filter(Boolean)).catch(() => ({}));
// the chosen cover, or a quiet empty frame when it is no longer stored
const thumb = (r, url = {}) => {
  const box = h('span', { class: 'thumb' }), src = r.cover_paths && url[coverPath(r)];
  box.append(src ? h('img', { src, alt: '', loading: 'lazy', onerror: () => box.replaceChildren(icon('reels')) }) : icon('reels'));
  return box;
};
const small = (text, job, kind = '') => h('button', { class: `small ${kind}`.trim(), onclick: ev => job(ev.currentTarget) }, text);
const count = (n, one, many = one + 's') => `${n} ${n === 1 ? one : many}`;
