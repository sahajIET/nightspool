// Log in with a code by email, no password.
const mark = () => h('span', { class: 'mark' }, h('img', { src: 'icon.svg', alt: '' }), CONFIG.name);

function login(email = '') {
  document.body.className = 'out';
  $('#nav').hidden = true;
  visit++;
  const box = h('input', { type: 'email', id: 'email', autocomplete: 'email', value: email, required: true });
  const f = h('form', { onsubmit: ev => {
    ev.preventDefault();
    busy(f.querySelector('button'), async () => {
      const m = box.value.trim().toLowerCase();
      try { await db.sendCode(m); } catch (e) { if (!/signups not allowed|not found/i.test(e.message)) throw e; }
      code(m);
    });
  } }, h('label', { htmlFor: 'email' }, 'Your email'), box, h('button', { class: 'main' }, 'Send me a code'));
  view()(h('div', { class: 'door' }, mark(), h('h1', {}, 'Your reels are made at night. You decide what goes out'), h('p', { class: 'quiet' }, 'No password. You get a code by email.'), f, h('button', { class: 'plain', onclick: () => invited(box.value) }, 'I have an invitation code')));
}

// somebody new: the address and the code from the invitation are enough
function invited(email = '') {
  document.body.className = 'out';
  $('#nav').hidden = true;
  visit++;
  const box = h('input', { type: 'email', id: 'email', autocomplete: 'email', value: email, required: true }), key = h('input', { id: 'invitation', autocomplete: 'off', autocapitalize: 'none', spellcheck: false, placeholder: 'The whole code', value: route()[0] === 'join' ? decodeURIComponent(route().slice(1).join('/')) : '', required: true });
  const f = h('form', { onsubmit: ev => {
    ev.preventDefault();
    busy(f.querySelector('button'), async () => {
      await db.join(box.value.trim().toLowerCase(), key.value.trim());
      const id = await db.accept(key.value.trim());
      localStorage.setItem('channel', id);
      location.hash = 'today';
      await start();
    });
  } }, h('label', { htmlFor: 'email' }, 'The address your invitation was sent to'), box, h('label', { htmlFor: 'invitation' }, 'Invitation code'), key, h('button', { class: 'main' }, 'Join'));
  view()(h('div', { class: 'door' }, mark(), h('h1', {}, 'Join a channel'), h('p', { class: 'quiet' }, 'The code is in your invitation email.'), f, h('button', { class: 'plain', onclick: () => login(box.value) }, 'I already have a login')));
  (email ? key : box).focus();
}

function code(email) {
  const box = h('input', { id: 'code', inputMode: 'numeric', autocomplete: 'one-time-code', maxLength: 10, required: true });
  const f = h('form', { onsubmit: ev => {
    ev.preventDefault();
    busy(f.querySelector('button'), async () => { await db.enterCode(email, box.value.replace(/\D/g, '')); await start(); });
  } }, h('label', { htmlFor: 'code' }, 'Code'), box, h('button', { class: 'main' }, 'Log in'));
  view()(h('div', { class: 'door' }, mark(), h('h1', {}, 'Look in your email'), h('p', { class: 'quiet' }, `If ${email} is invited, a code is on its way. It can take a minute. Look in Spam too.`), f, h('button', { class: 'plain', onclick: () => login(email) }, 'Use another email')));
  box.focus();
}

const notInvited = email => {
  document.body.className = 'out';
  $('#nav').hidden = true;
  view()(h('div', { class: 'door' }, mark(), h('h1', {}, 'You are not invited yet'), h('p', { class: 'quiet' }, `${email} has no place here yet. Write the code from your invitation email, or ask the owner of the channel for one.`), joinForm(), h('button', { onclick: async () => { await db.leave(); login(); } }, 'Use another email')));
};
