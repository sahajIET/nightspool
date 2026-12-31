// the website and the Mac must count the same: every case of capacity.json, also checked by studio/tests/test_capacity.py
import fs from 'fs'; const D = new URL('.', import.meta.url).pathname, js = fs.readFileSync(fs.existsSync(D + 'capacity.js') ? D + 'capacity.js' : D + '../site/capacity.js', 'utf8'), { readyTimes, predict } = new Function(js + '; return { readyTimes, predict };')();
const out = [], ok = (n, v, x) => { out.push(v ? 1 : 0); console.log(v ? 'ok  ' : 'FAIL', n, v ? '' : JSON.stringify(x)); };
for (const c of JSON.parse(fs.readFileSync(D + 'capacity.json'))) { const r = readyTimes(...c.in); ok(c.what, JSON.stringify(r) === JSON.stringify(c.out), [r, c.out]); }
const at = m => new Date(Date.now() + m * 6e4).toISOString(), reel = { minutes: 95, slow: 110, five: 51, five_slow: 62, week: null, week_slow: null }, p = predict(at(0), at(430), { five: { used: 0, resets: null }, week: { used: 74, resets: at(2700) } }, reel); ok('likely three, two for sure', p.likely.length === 3 && p.sure === 2, p); ok('nothing learned yet: no number', predict(at(0), at(430), null, null) === null);
console.log(out.filter(Boolean).length + ' of ' + out.length);
