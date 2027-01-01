// The posting plan and the calendar: drag a reel to another place, or tap it and then tap the place.
const HALF = 18e5; // 30 minutes: after that a reel can be stopped, but not moved
async function calendar(y = 0) {
  const show = view(),
    c = here(),
    all = await db.reels(c?.id),
    pics = await covers(all.filter(r => r.slot || r.state === 'backup'));
  if (!c) return show(h('h1', {}, 'Calendar'));
  const z = c.timezone,
    key = t => new Intl.DateTimeFormat('sv-SE', { timeZone: z, dateStyle: 'short', timeStyle: 'short' }).format(new Date(t)),
    at = (d, t) => {
      const g = Date.parse(`${d}T${t}:00Z`);
      return 2 * g - Date.parse(key(g).replace(' ', 'T') + ':00Z');
    },
    noon = d => day(d + 'T12:00:00Z', 'UTC');
  let plan,
    by,
    edit = null,
    turn = 0;
  const R = all.filter(r => r.channel_id === c.id),
    keep = R.filter(r => r.state === 'backup').sort((a, b) => (a.created_at < b.created_at ? -1 : 1)),
    wait = R.filter(r => r.state === 'waiting' && !r.for_backup).length;
  const now = Date.now(),
    start = soon(c.id),
    from = start ? Date.parse(start + 'T12:00:00Z') : now,
    ahead = R.filter(r => r.slot && r.state === 'approved' && Date.parse(r.slot) > now);
  const every = () => (edit?.plan?.times || c.post_times).map(t => t.slice(0, 5)).sort(),
    own = () => (edit?.plan || c).special || {},
    on = d => (own()[d] ? [...own()[d]].sort() : every()); // while a new plan is open, the page shows how it would be
  const far = t => t >= Date.now() + HALF,
    free = r => r.state === 'backup' || (r.state === 'approved' && Math.abs(Date.parse(r.slot) - Date.now()) >= HALF);
  const fits = (r, t) => {
    const o = by[key(t)];
    return far(t) && o !== r && (!o || (o.state === 'approved' && r.state === 'approved' && far(Date.parse(r.slot))));
  };
  let pick = null,
    drag = false,
    skip = false,
    held = true;
  const tiles = new Map(),
    box = h('div', { class: 'plan' }),
    bar = h('div', { class: 'bar', role: 'group', 'aria-label': 'The chosen reel', hidden: true });
  const choose = (r, quietly) => {
    pick = r;
    const go = r && free(r);
    tiles.forEach((b, q) => b.setAttribute('aria-pressed', String(q === r)));
    box.classList.toggle('on', !!go);
    box.querySelectorAll('.place').forEach(p => {
      const can = !!go && fits(r, +p.dataset.t),
        f = p.querySelector('.free');
      p.classList.toggle('can', can);
      if (f) f.disabled = !can;
    });
    bar.hidden = !r || !!quietly;
    if (!r) return;
    bar.replaceChildren(
      h('b', {}, r.title),
      h(
        'p',
        { class: 'quiet' },
        go
          ? 'Now tap the new time.'
          : r.state === 'approved'
            ? 'It goes out in a few minutes, so it cannot be moved any more. You can still stop it.'
            : `${WORD[r.state]}.`,
      ),
      liveAt(r),
      h(
        'div',
        { class: 'row' },
        h('a', { class: 'btn small', href: `#reel/${r.id}` }, 'Watch'),
        r.state === 'approved' &&
          small(
            'Stop it',
            b =>
              busy(b, async () => {
                await db.decide({ p_reel: r.id, p_answer: 'skip', p_film_sha: r.film_sha });
                say('Stopped. You find it under Skipped.');
                await calendar(scrollY);
              }),
            'warn',
          ),
        small('Close', () => choose(null)),
      ),
    );
  };
  const move = async (r, t) => {
    const back = async () => route()[0] === 'calendar' && (await calendar(scrollY));
    choose(null);
    box.classList.add('wait');
    try {
      const d = await db.move({ p_reel: r.id, p_slot: new Date(t).toISOString(), p_film_sha: r.film_sha });
      await back();
      say(`Moved to ${when(d.slot, z)}.${d.other ? ` “${d.other.title}” now goes out ${when(d.other.slot, z)}.` : ''}`);
    } catch (e) {
      await back().catch(() => box.classList.remove('wait'));
      say(e.message === 'Failed to fetch' ? 'No connection. Nothing was moved.' : inHead(e.message) + '.');
    }
  };
  const ask = (r, t) => {
    // two things are worth a second look: a reel that belongs to a day, and the last backups
    const o = by[key(t)],
      W = [
        [r, t],
        [o, r.slot],
      ]
        .filter(([x, s]) => x?.for_day && s && key(s).slice(0, 10) !== x.for_day)
        .map(([x]) => `“${x.title}” is about ${noon(x.for_day)}.`);
    if (r.state === 'backup' && keep.length < 3) W.push(keep.length === 2 ? 'Only one backup is left after this.' : 'No backup is left after this.');
    if (!W.length) return move(r, t);
    choose(r);
    bar.replaceChildren(
      h('b', {}, `Move it to ${when(t, z)}?`),
      h('p', { class: 'quiet' }, W.join(' ')),
      h(
        'div',
        { class: 'row' },
        small('Leave it', () => choose(null)),
        small('Move anyway', () => move(r, t), 'warn'),
      ),
    );
  };
  const tile = r => {
    const b = h(
      'button',
      {
        class: 'tile ' + r.state,
        'aria-pressed': 'false',
        onclick: () => {
          if (skip || edit) return;
          const p = b.closest('.place');
          pick && pick !== r && p?.classList.contains('can') ? ask(pick, +p.dataset.t) : choose(pick === r ? null : r);
        },
      },
      thumb(r, pics),
      h('span', {}, r.title),
      h(
        'small',
        {},
        r.was ? `Before: ${when(r.was, z)}` : r.for_day && r.state === 'approved' ? `Approved, for ${noon(r.for_day)}` : r.state === 'backup' ? 'Backup' : WORD[r.state],
        liveApps(r).map(p => logo(p.platform)),
      ),
    );
    r.was && b.classList.add('moves');
    tiles.set(r, b);
    if (!free(r)) {
      b.classList.add('fixed');
      return b;
    }
    b.addEventListener('contextmenu', e => e.preventDefault());
    b.addEventListener('touchstart', e => (held = e.cancelable), { passive: true }); // held = false: the page is still gliding, the browser keeps this finger for scrolling
    b.addEventListener('touchmove', e => drag && e.preventDefault(), { passive: false }); // a long press picks it up; a normal swipe still scrolls the page
    b.addEventListener('pointerdown', e => {
      if (e.button || drag || edit) return;
      const finger = e.pointerType !== 'mouse',
        me_ = e.pointerId;
      let last = e,
        ghost,
        over,
        frame,
        hold = finger && setTimeout(lift, 280);
      function lift() {
        if (finger && !held) return end();
        drag = true;
        const q = b.getBoundingClientRect();
        ghost = b.cloneNode(true);
        ghost.classList.add('ghost');
        Object.assign(ghost.style, { width: q.width + 'px', left: q.left + 'px', top: q.top + 'px' });
        document.body.append(ghost);
        choose(r, true);
        b.classList.add('gone');
        navigator.vibrate?.(12);
        letGo = () => {
          end();
          choose(null);
        };
        tick();
      }
      function tick() {
        ghost.style.transform = `translate(${last.clientX - e.clientX}px,${last.clientY - e.clientY}px) rotate(1.2deg)`;
        const s = last.clientY < 70 ? -10 : last.clientY > innerHeight - 110 ? 10 : 0;
        if (s) scrollBy(0, s);
        const p = document.elementFromPoint(last.clientX, last.clientY)?.closest('.place.can') || null;
        if (p !== over) {
          over?.classList.remove('over');
          p?.classList.add('over');
          over = p;
        }
        frame = requestAnimationFrame(tick);
      }
      const mv = v => {
        if (v.pointerId !== me_) return;
        last = v;
        if (drag) return;
        const d = Math.hypot(v.clientX - e.clientX, v.clientY - e.clientY);
        finger ? d > 9 && end() : d > 5 && lift();
      };
      const end = () => {
        clearTimeout(hold);
        cancelAnimationFrame(frame);
        removeEventListener('pointermove', mv);
        removeEventListener('pointerup', up);
        removeEventListener('pointercancel', off);
        ghost?.remove();
        over?.classList.remove('over');
        b.classList.remove('gone');
        drag = false;
        letGo = leave;
      };
      const up = v => {
          if (v.pointerId !== me_) return;
          const was = drag,
            to = over;
          end();
          if (!was) return;
          skip = true;
          setTimeout(() => (skip = false), 60);
          to ? ask(r, +to.dataset.t) : choose(null);
        },
        off = v => {
          if (v.pointerId !== me_) return;
          const was = drag;
          end();
          if (was) choose(null);
        };
      addEventListener('pointermove', mv);
      addEventListener('pointerup', up);
      addEventListener('pointercancel', off);
    });
    return b;
  };
  const place = (d, t) => {
    const s = at(d, t),
      r = by[`${d} ${t}`];
    return h(
      'div',
      { class: 'spot' },
      h('b', {}, time(`${d}T${t}:00Z`, 'UTC')),
      h(
        'div',
        { class: 'place', 'data-t': s },
        r
          ? tile(r)
          : s < now
            ? h('span', { class: 'quiet' }, 'Nothing was posted')
            : h(
                'button',
                { class: 'free', disabled: true, 'aria-label': `Free: ${noon(d)}, ${time(`${d}T${t}:00Z`, 'UTC')}`, onclick: () => pick && ask(pick, s) },
                'Free',
              ),
      ),
    );
  };
  const dayBox = d => {
    // a day never shows more places than its plan has, also when its times were changed after the first reel
    const T = on(d),
      S = plan.filter(r => key(r.slot).startsWith(d)).map(r => key(r.slot).slice(11)),
      F = T.filter(t => !S.includes(t) && !(edit && at(d, t) < now)),
      k = Math.max(0, T.length - S.length);
    return h(
      'section',
      { class: 'day' },
      h(
        'h3',
        {},
        h('button', { class: 'date', 'aria-label': `${noon(d)}: change the times of this day`, onclick: () => open(d) }, noon(d)),
        own()[d] && h('i', {}, 'own times'),
      ),
      [...S, ...F.slice(F.length - Math.min(k, F.length))].sort().map(t => place(d, t)),
    );
  };
  const draw = () => {
    const to = Object.fromEntries((edit?.plan?.moves || []).map(m => [m.id, m.slot]));
    plan = R.filter(r => r.slot).map(r => (to[r.id] && Date.parse(to[r.id]) !== Date.parse(r.slot) ? { ...r, slot: to[r.id], was: r.slot } : r));
    by = Object.fromEntries(plan.map(r => [key(r.slot), r]));
    tiles.clear();
    const n = Math.min(61, Math.max(14, ...plan.map(r => Math.ceil((Date.parse(r.slot) - from) / 864e5) + 1))),
      days = [...Array(n)].map((_, i) => key(from + i * 864e5).slice(0, 10));
    box.replaceChildren(
      h('div', { class: 'cal' }, days.map(dayBox)),
      h(
        'section',
        { class: 'tray' },
        h('h3', {}, 'Backup reels'),
        h('p', { class: 'quiet' }, keep.length ? 'Put one on a free time if you want it to go out for sure.' : 'No backup reel is ready.'),
        h('div', { class: 'tiles' }, keep.map(tile)),
      ),
    );
  };
  // the posting plan: how many a day and when, for every day or for one date. First the calendar shows it, then it is saved
  const form = h('div', { class: 'bar', role: 'group', 'aria-label': 'Posting plan', hidden: true }),
    note = h('p', { class: 'quiet', role: 'status' }),
    same = (a, b) => [...a].sort().join() === [...b].sort().join(),
    half = [...Array(35)].map((_, i) => `${String(6 + (i >> 1)).padStart(2, '0')}:${i % 2 ? '30' : '00'}`);
  const shut = () => {
      edit = null;
      turn++;
      form.hidden = true;
      box.classList.remove('edit');
      draw();
    },
    leave = () => (edit ? shut() : choose(null));
  const open = d => {
    choose(null);
    edit = { day: d, was: on(d), times: on(d), plan: null };
    box.classList.add('edit');
    fill();
  };
  const more = n => {
    const L = edit.times,
      m = t => t.slice(0, 2) * 60 + +t.slice(3),
      room = t => Math.min(...L.map(x => Math.abs(m(x) - m(t))));
    // fewer: the one closest to its neighbours goes. More: the widest gap of the day is filled
    while (L.length > n) L.splice(n === 1 ? L.length - 1 : L.slice(1, -1).reduce((best, t, i) => (m(L[i + 2]) - m(L[i]) < m(L[best + 1]) - m(L[best - 1]) ? i + 1 : best), 1), 1);
    const hours = n < 4 ? ['09:00', '14:00', '19:00'] : CLOCK.slice(14, 44).filter(t => t.endsWith('00'));
    while (L.length < n) L.push([...hours].sort((a, b) => room(b) - room(a))[0]) && L.sort();
    L.sort();
    fill();
  };
  // what the night can really make with these times, learned from the reels so far (tonight.js)
  const fits_ = T => {
    const M = macOf(c),
      t = { ...c, post_times: T },
      n = nightFor(t),
      p = M.reel && predict(Math.max(Date.now(), n.start + 10 * 6e4), n.ends, M.limits, M.reel, T.length);
    if (!nightOn(c) || !p || p.likely.length >= T.length) return '';
    return `The next night can make about ${p.likely.length || 'none'} of these ${T.length} by ${time(n.ends, z)}. The other places use your backups.`;
  };
  const ask4 = async () => {
    const my = ++turn,
      save = form.querySelector('.go');
    save.disabled = true;
    if (same(edit.times, edit.was)) {
      edit.plan = null;
      note.textContent = 'Choose how many and when, up to five a day. You see the new calendar before you save.';
      return draw();
    }
    note.textContent = 'One moment…';
    let p = null,
      bad = '';
    try {
      p = await db.plan({ p_channel: c.id, p_times: [...edit.times].sort(), p_day: edit.day });
    } catch (e) {
      bad = e.message === 'Failed to fetch' ? 'No connection. Please try again.' : inHead(e.message) + '.';
    }
    if (my !== turn) return;
    edit.plan = p;
    draw();
    const M = plan.filter(r => r.was),
      off = M.filter(r => r.for_day && key(r.was).startsWith(r.for_day) && !key(r.slot).startsWith(r.for_day));
    save.disabled = !p;
    note.textContent =
      bad ||
      [
        M.length ? `${M.length} ${M.length === 1 ? 'reel gets' : 'reels get'} a new time. You do not have to approve again.` : 'No reel has to move.',
        ...off.map(r => `“${r.title}” is about ${noon(r.for_day)} and has no place there any more.`),
        !edit.day && fits_(edit.times),
      ]
        .filter(Boolean)
        .join(' ');
  };
  const fill = () => {
    const d = edit.day,
      normal = d && c.special?.[d],
      T = c.post_times.map(t => t.slice(0, 5));
    form.hidden = false;
    form.replaceChildren(
      h('b', {}, d ? `Only ${noon(d)}` : 'Every day'),
      h(
        'div',
        { class: 'seg', role: 'group', 'aria-label': 'Reels a day' },
        [1, 2, 3, 4, 5].map(n =>
          h('button', { 'aria-pressed': String(n === edit.times.length), onclick: () => n !== edit.times.length && more(n) }, `${n} ${n === 1 ? 'reel' : 'reels'}`),
        ),
      ),
      h(
        'div',
        { class: 'clocks' },
        edit.times.map((t, i) =>
          h(
            'select',
            {
              'aria-label': `Time of reel ${i + 1}`,
              onchange: ev => {
                edit.times[i] = ev.target.value;
                ask4();
              },
            },
            [...new Set([...half, t])].sort().map(x => h('option', { value: x, selected: x === t }, oclock(x))),
          ),
        ),
      ),
      note,
      h(
        'div',
        { class: 'row' },
        small('Cancel', shut),
        normal &&
          small('Like every day', () => {
            edit.times = T;
            fill();
          }),
        small(
          'Save',
          b =>
            busy(b, async () => {
              try {
                await db.plan({ p_channel: c.id, p_times: [...edit.times].sort(), p_day: d, p_save: true, p_seen: edit.plan.seen });
              } catch (e) {
                if (!/meanwhile/.test(e.message)) throw e;
                await calendar(scrollY);
                return say('The calendar changed meanwhile. Please choose again.');
              }
              chans = await db.channels();
              await calendar(scrollY);
              say(d ? `Saved for ${noon(d)}.` : 'Saved for every day.');
            }),
          'go',
        ),
      ),
    );
    ask4();
  };
  draw();
  const shown = show(
    h('h1', {}, 'Calendar'),
    c.paused
      ? h('p', { class: 'quiet' }, 'Everything is paused.')
      : h(
          'p',
          { class: 'quiet' },
          `${start ? `Posting starts on ${noon(start)}. ` : ''}${ahead.length ? `${ahead.length} ${ahead.length === 1 ? 'reel is' : 'reels are'} planned. ` : 'Nothing is planned yet. '}To move a reel, drag it, or tap it and then tap the new time. Tap a date to change only that day.`,
        ),
    h(
      'div',
      { class: 'rhythm' },
      h('b', {}, `${c.post_times.length} ${c.post_times.length === 1 ? 'reel' : 'reels'} a day, at ${says(c.post_times)}`),
      small('Change', () => open(null)),
    ),
    wait > 0 && h('div', { class: 'row' }, h('button', { onclick: () => (location.hash = 'reels') }, `${wait} ${wait === 1 ? 'reel waits' : 'reels wait'} for your yes`)),
    box,
    bar,
    form,
  );
  if (!shown) return;
  app.classList.add('wide');
  letGo = leave;
  inUse = () => !!(edit || pick || drag);
  if (y) scrollTo(0, y);
}
