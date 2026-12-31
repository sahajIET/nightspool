// The living brain, drawn. It knows nothing about reels: it gets a node, shows it as a body of light with everything that hangs on it,
// and flies into whatever is tapped. Every level is built by the same few lines, so it goes as deep as the data goes.
import * as THREE from '../vendor/three.min.js';

THREE.ColorManagement.enabled = false;                 // light only adds up here, so the colours stay as they are written
const TAU = Math.PI * 2, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), smooth = t => t * t * (3 - 2 * t), mix = (a, b, t) => a + (b - a) * t;
const dice = s => () => ((s = Math.imul(s ^ (s >>> 15), 1 | s), s ^= s + Math.imul(s ^ (s >>> 7), 61 | s)), ((s ^ (s >>> 14)) >>> 0) / 4294967296);
const hash = t => [...String(t)].reduce((a, c) => (Math.imul(a, 31) + c.charCodeAt(0)) | 0, 7);

// ---- a brain, made by arithmetic: two halves, folds, the small brain below, the stem
const grain = (() => {
  const r = dice(11), P = Array.from({ length: 512 }, () => 0), Q = Array.from({ length: 256 }, (_, i) => i);
  for (let i = 255; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [Q[i], Q[j]] = [Q[j], Q[i]]; }
  for (let i = 0; i < 512; i++) P[i] = Q[i & 255];
  const f = t => t * t * t * (t * (t * 6 - 15) + 10), g = (h, x, y, z) => { const u = (h & 15) < 8 ? x : y, v = (h & 15) < 4 ? y : (h & 15) === 12 || (h & 15) === 14 ? x : z; return (h & 1 ? -u : u) + (h & 2 ? -v : v); };
  return (x, y, z) => {
    const X = Math.floor(x) & 255, Y = Math.floor(y) & 255, Z = Math.floor(z) & 255; x -= Math.floor(x); y -= Math.floor(y); z -= Math.floor(z);
    const u = f(x), v = f(y), w = f(z), A = P[X] + Y, B = P[X + 1] + Y, a = P[A] + Z, b = P[A + 1] + Z, c = P[B] + Z, d = P[B + 1] + Z;
    return mix(mix(mix(g(P[a], x, y, z), g(P[c], x - 1, y, z), u), mix(g(P[b], x, y - 1, z), g(P[d], x - 1, y - 1, z), u), v), mix(mix(g(P[a + 1], x, y, z - 1), g(P[c + 1], x - 1, y, z - 1), u), mix(g(P[b + 1], x, y - 1, z - 1), g(P[d + 1], x - 1, y - 1, z - 1), u), v), w);
  };
})();
const bump = (x, y, z, a, b, c, s) => Math.exp(-((x - a) ** 2 + (y - b) ** 2 + (z - c) ** 2) / s);
function big(x, y, z) {                                // a direction in, a point of the surface and how deep it lies in a fold out
  const side = x < 0 ? 5.3 : 0, ax = Math.abs(x), wx = grain(ax * 2.2 + side, y * 2.2, z * 2.2) * .55, wy = grain(ax * 2.2 + side + 9, y * 2.2, z * 2.2) * .55;
  const r1 = Math.abs(grain(ax * 3.1 + side + wx, y * 3.1 + wy, z * 3.1 + wx)), r2 = Math.abs(grain(ax * 6.4 + side + wy, y * 6.4 + wx, z * 6.4)), ridge = smooth(clamp(r1 / .17)) * .72 + smooth(clamp(r2 / .2)) * .28;
  const split = Math.exp(-((x / .075) ** 2)) * smooth(clamp((y + .42) / .5 + Math.abs(z) * .25)), lobe = .16 * bump(ax, y, z, .78, -.34, .2, .16) + .05 * bump(ax, y, z, .3, .5, .75, .3), k = 1 + lobe - .085 * (1 - ridge) - .26 * split;
  return [x * .8 * (1 - .13 * smooth(clamp(z))) * k + Math.sign(x) * .015, (y < 0 ? y * .66 : y * .84) * k + .06, z * 1.06 * k, clamp(ridge - split)];
}
const small = (x, y, z) => { const g = .5 + .5 * Math.sin(y * 34 + grain(x * 3, y * 3, z * 3) * 3), k = 1 - .05 * (1 - g) - .1 * Math.exp(-((x / .1) ** 2)); return [x * .5 * k, y * .27 * k - .5, z * .34 * k - .66, g]; };
const stem = (x, y, z) => { const t = (1 - y) / 2; return [x * mix(.15, .09, t), mix(-.32, -1.02, t), z * mix(.15, .09, t) - .3 - .16 * t, .8]; };
function ball(n, put) {                                // a cube blown up to a ball: even triangles everywhere
  const P = [], D = [], I = [];
  for (let f = 0; f < 6; f++) {
    const at = P.length / 3;
    for (let i = 0; i <= n; i++) for (let j = 0; j <= n; j++) {
      const a = Math.tan((i / n - .5) * Math.PI / 2), b = Math.tan((j / n - .5) * Math.PI / 2), v = [[1, a, b], [-1, a, -b], [a, 1, -b], [a, -1, b], [a, b, 1], [-a, b, -1]][f], l = Math.hypot(...v), q = put(v[0] / l, v[1] / l, v[2] / l);
      P.push(q[0], q[1], q[2]); D.push(q[3]);
    }
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { const a = at + i * (n + 1) + j; I.push(a, a + n + 1, a + 1, a + 1, a + n + 1, a + n + 2); }
  }
  return { P, D, I };
}
function join(parts) {
  const P = [], D = [], I = [];
  for (const p of parts) { const at = P.length / 3; for (const x of p.P) P.push(x); for (const x of p.D) D.push(x); for (const x of p.I) I.push(x + at); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('aFold', new THREE.Float32BufferAttribute(D, 1)); g.setIndex(I); g.computeVertexNormals(); return g;
}
const brainShape = n => join([ball(n, big), ball(Math.round(n * .4), small), ball(8, stem)]), cellShape = n => join([ball(n, (x, y, z) => { const k = 1 + .05 * grain(x * 2, y * 2, z * 2); return [x * k, y * k, z * k, .5 + .5 * grain(x * 4, y * 4, z * 4)]; })]);

// ---- light
const BODY_V = `attribute float aFold; varying vec3 vN, vV, vP; varying float vFold; void main() { vec4 m = modelViewMatrix * vec4(position, 1.); vN = normalize(normalMatrix * normal); vV = normalize(-m.xyz); vP = position; vFold = aFold; gl_Position = projectionMatrix * m; }`;
const BODY_F = `uniform vec3 uHue, uWarm; uniform float uTime, uFade, uLive, uHot, uSeed, uThick; varying vec3 vN, vV, vP; varying float vFold;
float h(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
float n3(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(h(i), h(i + vec3(1,0,0)), f.x), mix(h(i + vec3(0,1,0)), h(i + vec3(1,1,0)), f.x), f.y), mix(mix(h(i + vec3(0,0,1)), h(i + vec3(1,0,1)), f.x), mix(h(i + vec3(0,1,1)), h(i + vec3(1,1,1)), f.x), f.y), f.z); }
void main() {
  float edge = 1. - abs(dot(normalize(vN), normalize(vV))), rim = pow(edge, 3.) * smoothstep(1.02, .72, edge), back = gl_FrontFacing ? 1. : .3, groove = 1. - vFold, t = uTime * (.5 + uLive) + uSeed * 40.;
  float thought = smoothstep(.62, .95, n3(vP * 2.3 + vec3(0., -t * .32, t * .22))), spark = thought * smoothstep(.35, 1., n3(vP * 9. - t * .8));      // clouds of activity drift through the folds, sparks run inside them
  vec3 c = uHue * (.03 * uThick + rim * .5 + pow(groove, 1.6) * .2 * (1.15 - .75 * edge) + .05 * (1. - edge)) + mix(uHue, uWarm, .35) * (thought * (.05 + .16 * uLive) * (.2 + groove) + spark * (.16 + .42 * uLive)) * (1. - .7 * edge);
  gl_FragColor = vec4(c * back * uFade * (1. + .7 * uHot), 1.); }`;
const LINE_V = `attribute vec3 aA, aB, aC, aHue; attribute float aT, aSide, aLive, aSeed, aWide; uniform float uAspect, uHotSeed; varying float vT, vS, vLive, vSeed, vHot; varying vec3 vHue;
vec3 bez(float t) { return mix(mix(aA, aC, t), mix(aC, aB, t), t); }
void main() { vec4 p = projectionMatrix * modelViewMatrix * vec4(bez(aT), 1.), q = projectionMatrix * modelViewMatrix * vec4(bez(aT + .012), 1.); vec2 d = (q.xy / q.w - p.xy / p.w) * vec2(uAspect, 1.); d = length(d) > 1e-6 ? normalize(d) : vec2(1., 0.);
  p.xy += vec2(-d.y / uAspect, d.x) * aSide * aWide * projectionMatrix[1][1]; vT = aT; vS = aSide; vLive = aLive; vSeed = aSeed; vHue = aHue; vHot = step(abs(aSeed - uHotSeed), .00001); gl_Position = p; }`;
const LINE_F = `uniform float uTime, uFade; varying float vT, vS, vLive, vSeed, vHot; varying vec3 vHue;
void main() { float soft = exp(-vS * vS * 7.), core = exp(-vS * vS * 90.), way = fract(vSeed * 7.) > .5 ? vT : 1. - vT, x = fract(uTime * (.07 + .22 * vLive) + vSeed - way), comet = exp(-x * 11.) * smoothstep(0., .015, x), y = fract(uTime * .19 + vSeed * 3.1 - way * .8), second = exp(-y * 26.) * vLive;
  float ends = smoothstep(0., .1, vT) * smoothstep(1., .9, vT); vec3 c = vHue * (soft * (.05 + .1 * vHot + .07 * vLive) + core * (.17 + .5 * vHot + .15 * vLive)) + mix(vHue, vec3(1.), .55) * (comet + second) * (soft * .4 + core * .95);
  gl_FragColor = vec4(c * ends * uFade, 1.); }`;
const DOT_V = `attribute vec3 aHue; attribute float aSize, aSeed, aLive; uniform float uPx, uTime; varying vec3 vHue; varying float vGlow; void main() { vec4 m = modelViewMatrix * vec4(position + .02 * vec3(sin(uTime * .6 + aSeed * 50.), cos(uTime * .5 + aSeed * 70.), sin(uTime * .4 + aSeed * 90.)), 1.); vHue = aHue; vGlow = .55 + .45 * sin(uTime * (.7 + aSeed * 1.6 + aLive * 3.) + aSeed * 90.); gl_PointSize = clamp(aSize * uPx / -m.z, 1.5, 260.); gl_Position = projectionMatrix * m; }`;
const DOT_F = `uniform float uFade; varying vec3 vHue; varying float vGlow; void main() { float r = length(gl_PointCoord - .5) * 2.; float a = exp(-r * r * 5.5) * .55 + exp(-r * r * 60.); gl_FragColor = vec4(vHue * a * vGlow * uFade * smoothstep(1., .8, r), 1.); }`;
const SKY_F = `varying vec2 vUv; uniform vec3 uHue; uniform float uAspect; float h(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); } void main() { vec2 p = (vUv - vec2(.5, .53)) * vec2(uAspect, 1.); float d = length(p); vec3 c = vec3(.018, .023, .03) + uHue * .1 * exp(-d * d * 3.); gl_FragColor = vec4(c * (1. - .35 * smoothstep(.4, 1.1, d)) + (h(gl_FragCoord.xy) - .5) / 255., 1.); }`;
const rgb = c => new THREE.Color(c), add = { blending: THREE.AdditiveBlending, transparent: true, depthTest: false, depthWrite: false };

/** Draws into `host`. o: { small, calm, onPick(node), onHover(node) } */
export function mount(host, o = {}) {
  const phone = matchMedia('(pointer: coarse)').matches, gl = new THREE.WebGLRenderer({ antialias: !phone, powerPreference: o.small ? 'low-power' : 'high-performance' });
  const canvas = gl.domElement, names = document.createElement('div'); names.className = 'names'; canvas.setAttribute('aria-hidden', 'true'); host.append(canvas, names);
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(30, 1, .1, 120), turn = new THREE.Group(), clockT = { value: 0 }, aspect = { value: 1 }, px = { value: 600 }, sky = { value: rgb('#46d7c8') };
  const wall = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 1., 1.); }', fragmentShader: SKY_F, uniforms: { uHue: sky, uAspect: aspect }, depthTest: false, depthWrite: false })); wall.frustumCulled = false; wall.renderOrder = -1; scene.add(wall, turn);
  const SHAPE = { brain: brainShape(o.small ? 60 : phone ? 72 : 96), baby: brainShape(34), cell: cellShape(16) }, WARM = rgb('#ffe2b0');
  let level = null, going = null, yaw = 1.15, pitch = .42, vy = 0, vp = 0, far = 1, want = 1, hot = null, raf = 0, dead = false, seen = true, last = 0, W = 1, H = 1, skyTo = rgb('#46d7c8');

  const aside = () => (typeof o.right === 'function' ? o.right() : o.right || 0);      // how much of the right side the words need
  const body = (shape, hue, L, live, seed, thick = 1) => new THREE.Mesh(SHAPE[shape], new THREE.ShaderMaterial({ vertexShader: BODY_V, fragmentShader: BODY_F, side: THREE.DoubleSide, uniforms: { uHue: { value: rgb(hue) }, uWarm: { value: WARM }, uTime: clockT, uFade: L.fade, uLive: { value: live }, uHot: { value: 0 }, uSeed: { value: seed }, uThick: { value: thick } }, ...add }));
  const dots = (D, L) => { const g = new THREE.BufferGeometry(); for (const [k, n] of [['position', 3], ['aHue', 3], ['aSize', 1], ['aSeed', 1], ['aLive', 1]]) g.setAttribute(k, new THREE.Float32BufferAttribute(D.flatMap(d => (k === 'position' ? d.p : k === 'aHue' ? rgb(d.hue).toArray() : [d[{ aSize: 'size', aSeed: 'seed', aLive: 'live' }[k]] || 0])), n)); const m = new THREE.Points(g, new THREE.ShaderMaterial({ vertexShader: DOT_V, fragmentShader: DOT_F, uniforms: { uPx: px, uTime: clockT, uFade: L.fade }, ...add })); m.frustumCulled = false; return m; };
  const threads = (E, L) => {
    const N = 28, A = { aA: [], aB: [], aC: [], aHue: [], aT: [], aSide: [], aLive: [], aSeed: [], aWide: [] }, I = [];
    for (const e of E) { const at = A.aT.length, c = rgb(e.hue).toArray(); for (let i = 0; i <= N; i++) for (const s of [-1, 1]) { A.aA.push(...e.a); A.aB.push(...e.b); A.aC.push(...e.c); A.aHue.push(...c); A.aT.push(i / N); A.aSide.push(s); A.aLive.push(e.live); A.aSeed.push(e.seed); A.aWide.push(e.wide); } for (let i = 0; i < N; i++) { const k = at + i * 2; I.push(k, k + 1, k + 2, k + 2, k + 1, k + 3); } }
    const g = new THREE.BufferGeometry(); for (const k in A) g.setAttribute(k, new THREE.Float32BufferAttribute(A[k], ['aA', 'aB', 'aC', 'aHue'].includes(k) ? 3 : 1)); g.setAttribute('position', g.getAttribute('aA')); g.setIndex(I);
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ vertexShader: LINE_V, fragmentShader: LINE_F, side: THREE.DoubleSide, uniforms: { uTime: clockT, uFade: L.fade, uAspect: aspect, uHotSeed: L.hot }, ...add })); m.frustumCulled = false; return m;
  };

  // one level: the node in the middle, its children around it, their children as sparks around them
  function build(node) {
    const g = new THREE.Group(), L = { node, g, fade: { value: 0 }, hot: { value: -1 }, kids: [], R: 1, sig: sign(node) }, K = (node.kids?.() || []).slice(0, 44), n = K.length, tall = W / H < .8, rows = n > 16, R = n < 2 ? 2.4 : clamp(2.45 + n * .05, 2.6, 3.9), r = dice(hash(node.id)), D = [], E = [];
    const mid = body(node.brain ? 'brain' : 'cell', node.hue, L, node.live ?? .2, r(), node.brain ? 1 : 1.5); mid.scale.setScalar(node.brain ? 1.12 : .74); g.add(mid); L.mid = mid;
    for (let i = 0; i < (o.small ? 260 : node.brain ? 620 : 120); i++) { const a = r() * TAU, z = r() * 2 - 1, q = Math.cbrt(r()) * .88, s = Math.sqrt(1 - z * z), k = node.brain ? 1 : .8; D.push({ p: [Math.cos(a) * s * q * .9 * k, z * q * .72 * k + (node.brain ? .06 : 0), Math.sin(a) * s * q * 1.12 * k], hue: r() > .8 ? '#ffe9c9' : node.hue, size: .012 + r() * r() * .05, seed: r(), live: node.live }); }
    for (let i = 0; i < (o.small ? 90 : 260); i++) { const a = r() * TAU, z = r() * 2 - 1, q = 2.5 + r() * 7, s = Math.sqrt(1 - z * z); D.push({ p: [Math.cos(a) * s * q, z * q, Math.sin(a) * s * q], hue: '#8fa6ad', size: .008 + r() * .03, seed: r(), live: 0 }); }
    K.forEach((k, i) => {
      const t = (i + .5) / Math.max(n, 1), ring = n <= 9, y = ring ? (i % 2 ? .14 : -.14) + (r() - .5) * .16 : (1 - 2 * t) * .8, a = ring ? (i + .5) / n * TAU + .4 : i * 2.399963 + (hash(node.id) % 7), s = Math.sqrt(Math.max(0, 1 - y * y)), q = R * (rows ? (i % 2 ? 1.12 : .92) : 1), p = new THREE.Vector3(Math.cos(a) * s * q, y * q, Math.sin(a) * s * q), seed = r(), under = (k.kids?.() || []).slice(0, 26), size = k.brain ? .46 : clamp(.13 + Math.sqrt(under.length + 1) * .034, .15, rows ? .2 : .3);
      const m = body(k.brain ? 'baby' : 'cell', k.hue, L, k.live ?? .1, seed, 2.2); m.position.copy(p); m.scale.setScalar(size); g.add(m); D.push({ p: p.toArray(), hue: k.hue, size: size * 2.1, seed, live: k.live });
      const c = p.clone().multiplyScalar(.52).add(new THREE.Vector3((r() - .5) * 1.1, (r() - .5) * 1.1, (r() - .5) * 1.1)); E.push({ a: p.clone().normalize().multiplyScalar(node.brain ? .72 : .6).toArray(), b: p.toArray(), c: c.toArray(), hue: k.hue, live: k.live ?? .1, seed, wide: .075 });
      if (!o.small || k.brain) under.forEach((u, j) => { const b = j * 2.399963, v = 1 - 2 * (j + .5) / under.length, w = Math.sqrt(1 - v * v), d = size * 1.5 + .16 + r() * .16, e = [p.x + Math.cos(b) * w * d, p.y + v * d, p.z + Math.sin(b) * w * d]; D.push({ p: e, hue: u.hue, size: .085, seed: r(), live: u.live }); E.push({ a: p.toArray(), b: e, c: [(p.x + e[0]) / 2, (p.y + e[1]) / 2 + .04, (p.z + e[2]) / 2], hue: u.hue, live: 0, seed: r(), wide: .02 }); });
      const tag = document.createElement(o.small ? 'span' : 'button'); tag.className = `tag${k.brain ? ' is-brain' : ''}`; if (k.icon) tag.append(k.icon()); tag.append(k.name); if (k.sub) { const e = document.createElement('small'); e.textContent = k.sub; tag.append(e); } tag.style.setProperty('--hue', k.hue);
      const kid = { node: k, p, m, seed, tag, size, shown: 0 }; if (!o.small) { tag.addEventListener('click', ev => { ev.stopPropagation(); if (!L.gone) o.onPick?.(k); }); for (const [ev, on] of [['pointerenter', 1], ['focus', 1], ['pointerleave', 0], ['blur', 0]]) tag.addEventListener(ev, () => heat(on ? kid : null)); } L.kids.push(kid);
    });
    L.R = n ? Math.max(...L.kids.map(k => k.p.length() + k.size + .35)) : 1.7; if (E.length) g.add(threads(E, L)); g.add(dots(D, L)); turn.add(g); return L;
  }
  const sign = n => JSON.stringify([n.id, n.live, (n.kids?.() || []).map(k => [k.id, k.name, k.sub, k.hue, Math.round((k.live ?? 0) * 4), (k.kids?.() || []).length])]);
  const drop = L => { if (!L) return; L.gone = true; turn.remove(L.g); L.g.traverse(m => { if (m.geometry && !Object.values(SHAPE).includes(m.geometry)) m.geometry.dispose(); m.material?.dispose(); }); L.kids.forEach(k => k.tag.remove()); };
  const heat = k => { if (hot === k) return; if (hot) hot.m.material.uniforms.uHot.value = 0; hot = k; if (k) k.m.material.uniforms.uHot.value = 1; if (level) level.hot.value = k ? k.seed : -1; canvas.style.cursor = k ? 'pointer' : 'grab'; o.onHover?.(k?.node || null); };

  function show(node, way = 'in') {                    // way: in (into a child), out (back to the one above), or nothing (the same place with new facts)
    skyTo = rgb(node.hue);
    if (going) { drop(going.old); going = null; if (level) { level.g.position.set(0, 0, 0); level.g.scale.setScalar(1); } }
    const old = level; if (way === 'stay' && old && old.sig === sign(node)) return void (old.node = node); heat(null); level = build(node); names.append(...level.kids.map(k => k.tag));
    if (!old || way === 'stay' || o.calm) { drop(old); level.fade.value = 1; return; }
    old.gone = true; old.kids.forEach(k => (k.tag.style.opacity = 0)); const at = (way === 'out' ? level.kids.find(k => k.node.id === old.node.id) : old.kids.find(k => k.node.id === node.id))?.p.clone() || new THREE.Vector3(); going = { old, at, way, t: 0 }; want = 1; rest = true;
  }
  function fly(dt) {
    if (!going) return void (level && level.fade.value < 1 && (level.fade.value = Math.min(1, level.fade.value + dt * 1.6)));
    going.t = Math.min(1, going.t + dt / 1.15); const t = smooth(going.t), { old, at, way } = going, [far_, near] = way === 'in' ? [old, level] : [level, old], q = way === 'in' ? t : 1 - t, s = mix(1, 5.2, q * q);      // far_: the bigger world, near: the thing inside it
    far_.g.scale.setScalar(s); far_.g.position.copy(at).multiplyScalar(-s * q); far_.fade.value = clamp(1 - q * 1.7); near.g.scale.setScalar(mix(.13, 1, q)); near.g.position.copy(at).multiplyScalar((1 - q) * 1); near.fade.value = clamp(q * 1.8 - .25);
    if (going.t === 1) { drop(old); going = null; level.g.position.set(0, 0, 0); level.g.scale.setScalar(1); level.fade.value = 1; }
  }

  const v = new THREE.Vector3();
  function write() {                                   // names follow their bodies; when two would lie on top of each other, the nearer one stays
    if (o.small && !level?.node.names) return; const used = [], L = level; if (!L) return;
    const Q = L.kids.map(k => { v.copy(k.p).applyMatrix4(L.g.matrixWorld); const z = v.distanceTo(cam.position); v.project(cam); return { k, z, x: (v.x * .5 + .5) * W, y: (-v.y * .5 + .5) * H }; }).sort((a, b) => (b.k === hot) - (a.k === hot) || (b.k.node.brain ? 1 : 0) - (a.k.node.brain ? 1 : 0) || a.z - b.z), mean = Q.reduce((s, q) => s + q.z, 0) / (Q.length || 1);
    for (const q of Q) {
      const k = q.k; k.w ||= k.tag.offsetWidth; k.h ||= k.tag.offsetHeight; const up = k.size * px.value / q.z * .62 + 5, x = clamp(q.x - k.w / 2, 6, Math.max(6, W - k.w - 6)), y = q.y + up, box = [x, y, x + k.w, y + k.h], free = !used.some(b => box[0] < b[2] + 3 && box[2] > b[0] - 3 && box[1] < b[3] + 1 && box[3] > b[1] - 1) && y > 4 && y + k.h < H - (!o.small && aside() ? 58 : 2), on = !going && (free || k === hot);
      if (on) used.push(box); k.shown += ((on ? (k === hot ? 1 : clamp(1.25 - (q.z - mean) * .16, .42, 1)) : 0) - k.shown) * .2; k.tag.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`; k.tag.style.opacity = k.shown.toFixed(2); k.tag.style.pointerEvents = on ? 'auto' : 'none'; k.at = q;
    }
  }
  const under = (x, y) => (going || !level ? null : level.kids.filter(k => k.at).map(k => [Math.hypot(k.at.x - x, k.at.y - y) - k.size * px.value / k.at.z * .6, k]).filter(q => q[0] < (phone ? 20 : 10)).sort((a, b) => a[1].at.z - b[1].at.z)[0]?.[1] || null);

  function size() { W = host.clientWidth || 1; H = host.clientHeight || 1; const r = Math.min(devicePixelRatio || 1, o.small ? 1.5 : phone ? 1.8 : 2); gl.setPixelRatio(r); gl.setSize(W, H); cam.aspect = aspect.value = W / H; const gap = aside(); gap ? cam.setViewOffset(W, H, gap / 2, 30, W, H) : cam.clearViewOffset(); cam.updateProjectionMatrix(); px.value = H / (2 * Math.tan(cam.fov * Math.PI / 360)); level?.kids.forEach(k => (k.w = k.h = 0)); }
  function frame(now) {
    if (dead) return; raf = requestAnimationFrame(frame); if (!seen || document.hidden) return void (last = now); const wait = o.small || o.calm ? 1000 / 31 : 0; if (now - last < wait) return; const dt = Math.min(.05, (now - last) / 1000 || .016); last = now; if (!o.calm) clockT.value += dt;
    if (!grab) { yaw += (vy + (o.calm || hot ? 0 : .085)) * dt; pitch = mix(pitch + vp * dt, clamp(pitch, -.5, 1.15), .1); if (rest) pitch += ((W / H < .95 && !o.small ? .92 : .42) - pitch) * Math.min(1, dt * 1.5); vy *= Math.exp(-dt * 2.6); vp *= Math.exp(-dt * 2.6); }
    far += (want - far) * Math.min(1, dt * 6); sky.value.lerp(skyTo, Math.min(1, dt * 2)); fly(dt); turn.rotation.set(pitch, yaw, 0); const R = level?.R || 3, fit = o.small ? 2.7 : R, wide = (W - (aside())) / H, d = fit / Math.sin(cam.fov * Math.PI / 360) / Math.min(1.12, wide * .98) * (o.small ? 1 : (level?.kids.length || 0) > 9 ? 1.06 : .9) * far; cam.position.set(0, o.small ? 0 : .05, mix(cam.position.z || d, d, .12)); cam.lookAt(0, 0, 0);
    if (level?.mid) level.mid.scale.setScalar((level.node.brain ? 1.12 : .74) * (1 + .012 * Math.sin(clockT.value * 1.1)));
    gl.render(scene, cam); write();
  }

  // ---- hands
  let grab = null, rest = true; const two = new Map();
  const down = e => { two.set(e.pointerId, [e.clientX, e.clientY]); grab = { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t: performance.now(), far: want, d: 0 }; canvas.setPointerCapture(e.pointerId); vy = vp = 0; };
  const move = e => {
    const b = host.getBoundingClientRect(); if (!grab) return heat(under(e.clientX - b.left, e.clientY - b.top)); two.set(e.pointerId, [e.clientX, e.clientY]);
    if (two.size === 2) { const [p, q] = [...two.values()], d = Math.hypot(p[0] - q[0], p[1] - q[1]); if (!grab.d) { grab.d = d; grab.far = want; } want = clamp(grab.far * grab.d / d, .5, 1.7); grab.pinch = true; return; }
    const dx = e.clientX - grab.x, dy = e.clientY - grab.y; grab.x = e.clientX; grab.y = e.clientY; rest = false; yaw += dx * .0062; pitch = clamp(pitch + dy * .0045, -1, 1.35); vy = dx * .22; vp = dy * .12;
  };
  const up = e => { two.delete(e.pointerId); if (!grab) return; const g = grab, b = host.getBoundingClientRect(); if (two.size) return; grab = null; if (!g.pinch && Math.hypot(e.clientX - g.x0, e.clientY - g.y0) < 7 && performance.now() - g.t < 500) { const k = under(e.clientX - b.left, e.clientY - b.top); if (k) o.onPick?.(k.node); } };
  if (!o.small) { canvas.style.touchAction = 'none'; canvas.addEventListener('pointerdown', down); canvas.addEventListener('pointermove', move); canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up); canvas.addEventListener('pointerleave', () => !grab && heat(null)); canvas.addEventListener('wheel', e => { e.preventDefault(); want = clamp(want * Math.exp(e.deltaY * .0011), .5, 1.7); }, { passive: false }); }
  const watch = new ResizeObserver(size), eye = new IntersectionObserver(([x]) => (seen = x.isIntersecting)); watch.observe(host); eye.observe(host); size(); raf = requestAnimationFrame(frame);
  return { show, at: () => level?.node, close() { dead = true; cancelAnimationFrame(raf); watch.disconnect(); eye.disconnect(); drop(going?.old); drop(level); Object.values(SHAPE).forEach(s => s.dispose()); wall.geometry.dispose(); wall.material.dispose(); gl.dispose(); gl.forceContextLoss(); canvas.remove(); names.remove(); }, spin: (y, p) => { yaw = y; pitch = p; vy = vp = 0; rest = false; }, stats: () => gl.info.render };
}
