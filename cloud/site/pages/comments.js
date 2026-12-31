// A suggestion for each comment. The owner sends, changes or ignores it.
let pile = 'you';
async function comments(y = 0) {
  const show = view(),
    c = here(),
    L = (await db.comments()).filter(x => x.posts?.reels && (!c || x.posts.reels.channel_id === c.id)),
    spam = x => (x.state === 'new' && x.kind === 'spam') || x.state === 'hiding' || x.state === 'hidden',
    said = x => ['going', 'answered', 'unsaying'].includes(x.state);
  const P = {
      you: ['For you', L.filter(x => x.state === 'new' && x.kind !== 'spam')],
      said: ['Answered', L.filter(said)],
      rest: ['Put aside', L.filter(x => spam(x) || x.state === 'ignored')],
    },
    [, now] = P[pile],
    again = () => (refresh().then(paint), route()[0] === 'comments' && comments(scrollY));
  const tap = (t, f, k = '') => small(t, b => busy(b, () => f(b)), k),
    act = (x, what, words) => async () => {
      await db.commentDo(x.id, what);
      say(words);
      await again();
    };
  const one = x => {
    const r = x.posts.reels,
      app_ = APP[x.posts.platform],
      box = h('textarea', { 'aria-label': `Reply to ${x.author}`, maxLength: 500, placeholder: 'Write a reply' });
    box.value = box.dataset.was = x.draft || '';
    return h(
      'section',
      { class: 'note' },
      h('p', { class: 'quiet' }, `${app_}, ${r.title}`),
      h('p', { class: 'said' }, x.text),
      h('p', { class: 'quiet' }, `${x.author}, ${when(x.at, zone(r.channel_id))}`),
      x.last_error && x.state === 'new' && h('p', { class: 'bad' }, `The reply did not go out: ${x.last_error}`),
      pile === 'you'
        ? [
            !x.draft && !x.kind && h('p', { class: 'quiet' }, 'A suggestion comes when your Mac is on.'),
            box,
            h(
              'div',
              { class: 'row' },
              tap(
                'Send',
                async () => {
                  await db.answer(x.id, box.value);
                  say('Your reply is on its way.');
                  await again();
                },
                'go',
              ),
              tap('Ignore', act(x, 'ignore', 'Ignored. You find it under Put aside.')),
              tap('Hide', act(x, 'hide', 'Nobody sees this comment any more.')),
            ),
          ]
        : said(x)
          ? [
              h('p', { class: 'reply' }, h('b', {}, x.by_studio ? 'The studio: ' : 'You: '), x.reply),
              x.state === 'answered'
                ? x.reply_id &&
                  h(
                    'div',
                    { class: 'row' },
                    tap('Take the reply back', act(x, 'unsay', 'The reply is being deleted.')),
                    tap('Hide the comment', act(x, 'hide', 'Nobody sees this comment any more.')),
                  )
                : h('p', { class: 'quiet' }, x.state === 'going' ? 'On its way.' : 'Being deleted.'),
            ]
          : x.state === 'hidden' || x.state === 'hiding'
            ? h('p', { class: 'quiet' }, 'Hidden. Nobody sees it.')
            : [
                x.kind === 'spam' && x.why && h('p', { class: 'quiet' }, x.why),
                h(
                  'div',
                  { class: 'row' },
                  x.state === 'new' && tap('Hide', act(x, 'hide', 'Nobody sees this comment any more.'), 'warn'),
                  tap(x.state === 'ignored' ? 'Bring it back' : 'Not spam', act(x, 'back', 'You find it under For you.')),
                ),
              ],
    );
  };
  show(
    h(
      'div',
      { class: 'tabs three' },
      Object.entries(P).map(([k, [t, l]]) =>
        h(
          'button',
          {
            'aria-pressed': String(k === pile),
            onclick: ev => {
              pile = k;
              busy(ev.currentTarget.firstChild, () => comments());
            },
          },
          h('span', {}, t),
          h('b', {}, l.length),
        ),
      ),
    ),
    h(
      'h1',
      {},
      pile === 'you' ? (now.length ? `${now.length} ${now.length === 1 ? 'comment waits' : 'comments wait'} for you` : 'No comment waits for you') : P[pile][0],
    ),
    h(
      'p',
      { class: 'quiet' },
      c?.replies ? 'The studio answers the first 10 normal comments on each reel by itself. Everything else waits here.' : 'Nothing is answered without your tap.',
    ),
    h('div', { class: 'grid notes' }, now.map(one)),
  );
  if (y) scrollTo(0, y);
}
