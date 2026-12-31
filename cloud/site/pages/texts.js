// The words of a reel: first Instagram, then YouTube, each with its own Edit button. What stands here is exactly what goes out.
const WORDS = {
  instagram: [['caption', 'Caption', 2200], ['comment_instagram', 'First comment', 300]],
  youtube: [['youtube_title', 'Title', 100], ['youtube_description', 'Description', 4900], ['comment_youtube', 'First comment', 1000]],
};
const letters = t => [...t.trim()].length;

function textsOf(r) {
  const c = chans.find(c => c.id === r.channel_id), box = h('div', { class: 'texts' }), open = new Map();      // open: app -> its boxes while somebody writes
  const known = 'comment_instagram' in r;                                         // the studio of somebody else may still be an older one
  const out = a => ['posting', 'posted'].includes(r.state) || (r.posts || []).some(p => p.platform === a && p.state === 'online');
  const fields = a => WORDS[a].filter(([k]) => k in r);

  // only what really changed travels, together with what stood there before: so nobody writes over the work of somebody else
  const save = async a => {
    const T = open.get(a), now = {}, was = {};
    for (const [k] of fields(a)) {
      const v = k === 'youtube_title' ? T[k].value.replace(/\s*\n\s*/g, ' ') : T[k].value;
      if (v.trim() !== (r[k] ?? '')) { now[k] = v; was[k] = r[k] ?? ''; }
    }
    if (Object.keys(now).length) {
      const d = await db.texts(r.id, now, was);
      for (const [k] of fields(a)) r[k] = d[k];
    }
    open.delete(a);
    return Object.keys(now).length;
  };

  const part = a => {
    const el = h('section', { id: 'texts-' + a, 'aria-label': `${APP[a]} texts` });
    const head = button => h('header', {}, h('h3', {}, logo(a), APP[a]), button);
    const read = focus => {
      const edit = known && admin(c) && !out(a) && h('button', { class: 'small', 'aria-label': `Edit the ${APP[a]} texts`, onclick: write }, 'Edit');
      el.replaceChildren(head(edit), ...fields(a).flatMap(([k, label]) => [h('h4', {}, label), r[k] ? h('pre', {}, r[k]) : h('p', { class: 'quiet' }, k.startsWith('comment') ? 'No first comment.' : 'Empty.')]),
        known && h('p', { class: 'quiet' }, out(a) ? `It is out. To change something, open it on ${APP[a]}.` : c?.apps?.includes(a) ? 'The first comment is posted right after the reel. Please pin it by hand.' : 'You post here by hand, the first comment too.'));
      if (focus && edit) edit.focus();
    };
    const write = () => {
      const T = {};
      open.set(a, T);
      const rows = fields(a).flatMap(([k, label, most]) => {
        const id = `${k}-${r.id}`, n = h('span', { class: 'quiet', id: id + '-n' });
        const count_ = () => { const l = letters(T[k].value); n.textContent = `${l} of ${most} letters`; n.classList.toggle('over', l > most); };
        T[k] = h('textarea', { id, value: r[k] ?? '', 'data-was': r[k] ?? '', class: k === 'youtube_title' || k.startsWith('comment') ? 'low' : '', oninput: count_, 'aria-describedby': id + '-n' });
        count_();
        return [h('label', { htmlFor: id }, label), T[k], n];
      });
      const keep = async ev => {
        const b = ev.currentTarget;
        b.disabled = true;
        b.textContent = 'One moment…';
        ownUntil = Date.now() + 6e4;
        try {
          say((await save(a)) ? `Saved. ${APP[a]} gets exactly these words.` : 'Nothing was changed.');
          read(true);
        } catch (e) {
          say(e.message === 'Failed to fetch' ? 'No connection. Please try again.' : inHead(e.message));
          b.disabled = false;
          b.textContent = 'Save';
        } finally {
          ownUntil = Date.now() + 1500;
        }
      };
      el.replaceChildren(head(), ...rows, h('div', { class: 'row' }, h('button', { onclick: () => { open.delete(a); read(true); } }, 'Cancel'), h('button', { class: 'go', onclick: keep }, 'Save')));
      T[fields(a)[0][0]].focus();
    };
    read();
    return el;
  };
  box.append(part('instagram'), ...(r.youtube_title || known ? [part('youtube')] : []));
  // somebody approves while a box is still open: their words are saved first, never lost
  return { box, flush: async () => { for (const a of [...open.keys()]) await save(a); } };
}
