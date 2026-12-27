// The page itself: fetching, moving about, the view from above, the weather dial.
import { World, LOOKS } from './scene.js';
import { Land, Trip, Walker, Wolf, crows } from './walk.js';
import { Person } from './person.js';
import { Follow, FARTHEST, NEAREST } from './follow.js';
import { fetchWorld } from './load.js';
import { clamp, mix, smooth } from './maths.js';

const $ = (id) => document.getElementById(id), canvas = $('view'), body = document.body, RAD = Math.PI / 180;
const ask = new URLSearchParams(location.search), touchy = matchMedia('(pointer: coarse)').matches, still = matchMedia('(prefers-reduced-motion: reduce)');
const WORLD = 11302851;                                             // bytes in world.png, filled in when the page is packed

// ------------------------------------------------------------------ how rich the picture may be on this machine
const LADDER = ['basic', 'low', 'medium', 'high'];
function firstLevel() {
  if (LADDER.includes(ask.get('quality'))) return ask.get('quality');
  let name = '';
  try { const g = document.createElement('canvas').getContext('webgl2'), e = g.getExtension('WEBGL_debug_renderer_info'); name = String(g.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : g.RENDERER)); g.getExtension('WEBGL_lose_context')?.loseContext(); } catch { /* the default will do */ }
  if (/swiftshader|llvmpipe|software|basic render/i.test(name)) return 'basic';
  if (touchy && !/apple m\d|rtx|radeon rx/i.test(name)) return /adreno.*(7[3-9]\d|8\d\d)|apple gpu|immortalis|xclipse 9/i.test(name) ? 'medium' : 'low';
  return /rtx|gtx 1[06]|radeon rx|rx \d{3,4}|arc.*a\d|apple m\d|quadro/i.test(name) ? 'high' : 'medium';
}

// ------------------------------------------------------------------ state
let world, land, walker, wolf, data, level = firstLevel(), lost = false, shown = false;
let look = 0, turning = 1, begin = [1, 0, 0], sun = 0, sunFade = 1;   // the look chosen, how far the change has come, and what it came from
let above = false, lift = 0;                                 // seen from above? and how far up the camera is
let person, chase, trip = null, behind = false, back = 0;      // the figure, the view that follows it, where it was sent; seen from behind? and how far back the camera is
let tilted = true, blur = 1;                                 // tilt-shift wanted from above? and how far the change to it has come
let settled = 0, moved = 0, looked = 0;                      // the opening picture widens once somebody moves
const orbit = { yaw: 0, pitch: 40, far: 75.5, at: [1.4, 4.5, 2], vy: 0, vp: 0 }, keys = new Set(), stick = { id: -1, x: 0, y: 0, dx: 0, dy: 0 }, spin = { yaw: 0, pitch: 0 };

// ------------------------------------------------------------------ cameras
const widthTo = (h, a) => 2 * Math.atan(Math.tan(h * RAD / 2) / a);                        // height angle that gives this width angle
const coverFov = (a) => (a >= 16 / 9 ? widthTo(74, a) : 45.9 * RAD);                       // exactly the still picture, cropped as it is
const walkFov = (a) => clamp(widthTo(86, a), 50 * RAD, 68 * RAD);
const highFov = (a) => clamp(Math.max(21.6 * RAD, widthTo(27, a)), 0, 58 * RAD);
const aim = (yaw, pitch) => [Math.sin(yaw) * Math.cos(pitch), Math.cos(yaw) * Math.cos(pitch), Math.sin(pitch)];
function orbitEye() { const d = aim(orbit.yaw * RAD, -orbit.pitch * RAD); return orbit.at.map((v, i) => v - d[i] * orbit.far); }
const ease = (t) => t * t * t * (t * (t * 6 - 15) + 10);
// the view while on the ground: through one's own eyes, from behind the figure, or on the way between the two
function onGround() {
  const a = world.aspect || 1.6, own = { eye: walker.eye(still.matches || lift > 0), yaw: walker.yaw + spin.yaw, pitch: clamp(walker.pitch + spin.pitch, -1.45, 1.45), fov: mix(coverFov(a), walkFov(a), smooth(0, 1, settled)) };
  if (back <= 0) return own;
  const c = chase.cam(walker.yaw, a), t = ease(back); return { eye: own.eye.map((v, i) => mix(v, c.eye[i], t)), yaw: own.yaw, pitch: mix(own.pitch, c.pitch, smooth(0, 0.6, back)), fov: mix(own.fov, c.fov, smooth(0.1, 1, back)), sharp: c.sharp, soft: 0.75 * smooth(0.45, 1, back) };
}
function camera() {
  const a = world.aspect || 1.6, w = onGround(), e = w.eye, f = w.fov;
  if (lift <= 0) return { eye: e, dir: aim(w.yaw, w.pitch), fov: f, sharp: w.sharp, soft: w.soft };
  const o = orbitEye(), t = ease(lift), out = t ** 1.35, up = 1 - (1 - t) ** 1.35;
  let turn = orbit.yaw * RAD - w.yaw; turn = Math.atan2(Math.sin(turn), Math.cos(turn));
  return { eye: [mix(e[0], o[0], out), mix(e[1], o[1], out), mix(e[2], o[2], up)], dir: aim(w.yaw + turn * t, mix(w.pitch, -orbit.pitch * RAD, t)), fov: mix(f, highFov(a), t), sharp: (w.sharp || orbit.at).map((v, i) => mix(v, orbit.at[i], t)), soft: mix(w.soft || 0, 1, smooth(0.25, 0.9, lift)) };
}

// ------------------------------------------------------------------ the weather dial and the way up
const dial = [...document.querySelectorAll('#dial button')], angle = [-58, 0, 58];
function setLook(i, at_once) {
  if (i === look && !at_once) return;
  begin = world ? [...world.w] : begin; look = i; turning = at_once ? 1 : 0; if (at_once) { sun = i; sunFade = 1; }
  dial.forEach((b, k) => b.setAttribute('aria-pressed', k === i)); $('needle').style.transform = `rotate(${angle[i]}deg)`; $('weather').textContent = LOOKS[i].name;
  wake();
}
dial.forEach((b, i) => b.addEventListener('click', () => { setLook(i); b.blur(); }));
function setAbove(up) {
  if (!world || up === above) return;
  above = up; body.classList.toggle('above', up); $('up').setAttribute('aria-pressed', up); $('uplabel').textContent = up ? 'Back to the ground' : 'From above'; if (up) { document.exitPointerLock?.(); orbit.vy = orbit.vp = 0; }
  if (still.matches) { lift = up ? 1 : 0; }
  hint(up ? 'above' : ''); wake();
}
$('up').addEventListener('click', () => { setAbove(!above); $('up').blur(); });
// through one's own eyes, or from behind the figure
function setBehind(on, words = true) {
  if (!world || on === behind) return;
  behind = on; trip = null; body.classList.toggle('behind', on); $('who').setAttribute('aria-pressed', on); $('wholabel').textContent = on ? 'First person' : 'From behind'; $('spot').classList.remove('on');
  if (on) { document.exitPointerLock?.(); if (back === 0) { person.reset(walker.p, walker.z, walker.yaw); chase.fresh = true; } } else walker.pitch = 0.02;
  if (still.matches) back = on ? 1 : 0;
  if (words) hint(on ? 'behind' : ''); wake();
}
$('who').addEventListener('click', () => { setBehind(!behind); $('who').blur(); });
// tilt-shift from above: on, unless it was switched off here before
const KEEP = 'kettle-island tilt-shift';
function setTilt(on, first) {
  tilted = on; if (first || still.matches) blur = +on;
  $('tilt').setAttribute('aria-pressed', on); $('tiltlabel').textContent = on ? 'Tilt-shift on' : 'Tilt-shift off';
  if (!first) { try { localStorage.setItem(KEEP, on ? 'on' : 'off'); } catch { /* it just isn't remembered */ } wake(); }
}
$('tilt').addEventListener('click', () => { setTilt(!tilted); $('tilt').blur(); });
let kept; try { kept = localStorage.getItem(KEEP); } catch { /* private windows may refuse */ } setTilt(kept !== 'off', true);
let quiet; function wake() { body.classList.remove('quiet'); clearTimeout(quiet); quiet = setTimeout(() => body.classList.add('quiet'), 7000); }

// ------------------------------------------------------------------ the few words at the start
const say = { behind: touchy ? ['Left thumb walks, or tap a place to go there', 'Drag to look around, pinch to come closer'] : ['Walk with W A S D or the arrow keys, Shift to run', 'Or click a place to go there. Drag to look around, scroll to come closer'], walk: touchy ? ['Left thumb walks, right thumb looks around'] : ['Walk with W A S D or the arrow keys, Shift to run', 'Drag to look around, or click once to look with the mouse'], above: touchy ? ['Drag to turn, pinch to come closer', 'Tap a place to stand there'] : ['Drag to turn, scroll to come closer', 'Click a place to stand there'] };
let hinting = '', saidAbove = false, began = 0;
function hint(which) {
  if (which === 'above' && saidAbove) which = '';
  if (which === 'above') { saidAbove = true; setTimeout(() => hinting === 'above' && hint(''), 9000); }
  hinting = which; began = walker ? walker.gone : 0; const h = $('hint'); h.classList.toggle('on', !!which); if (which) h.replaceChildren(...say[which].map((t) => Object.assign(document.createElement('p'), { textContent: t })));
}

// ------------------------------------------------------------------ hands
addEventListener('keydown', (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  if (/^(Key[WASDHVQET]|Arrow|Shift|Digit[123]$|Space)/.test(e.code) && !/^(BUTTON|A)$/.test(e.target.tagName)) e.preventDefault();
  if (!e.repeat && shown) { if (e.code === 'KeyH') setAbove(!above); if (e.code === 'KeyV' && !above) setBehind(!behind); if (e.code === 'KeyT' && (above || behind)) setTilt(!tilted); const n = '123'.indexOf(e.key); if (n >= 0 && e.key) setLook(n); }
  keys.add(e.code);
});
addEventListener('keyup', (e) => keys.delete(e.code));
addEventListener('blur', () => keys.clear());
const held = (...k) => (k.some((c) => keys.has(c)) ? 1 : 0), hands = new Map(); let pinch = 0;
function gaze(dx, dy, k) { walker.yaw += dx * k; walker.pitch = clamp(walker.pitch - dy * k, -1.35, 1.35); looked += Math.hypot(dx, dy) * k; }
function orbiting(dx, dy) { orbit.vy = -dx * 0.16; orbit.vp = dy * 0.13; orbit.yaw = clamp(orbit.yaw + orbit.vy, -75, 75); orbit.pitch = clamp(orbit.pitch + orbit.vp, 18, 78); }
function circle(dx, dy) { chase.vy = -dx * 0.0042; chase.vp = dy * 0.16; walker.yaw += chase.vy; chase.pitch = clamp(chase.pitch + chase.vp, 15, 72); looked += Math.hypot(dx, dy) * 0.003; }
const closer = (k) => { if (!above) { chase.want = clamp(chase.want * k, NEAREST, FARTHEST); return; } orbit.far = clamp(orbit.far * k, 26, 105); };
canvas.addEventListener('pointerdown', (e) => {
  if (!shown) return;
  window.focus(); canvas.focus({ preventScroll: true }); wake();
  if (e.button > 0) return;
  hands.set(e.pointerId, { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t: performance.now(), far: 0 }); try { canvas.setPointerCapture(e.pointerId); } catch { /* already gone */ }
  if (e.pointerType !== 'mouse' && !above && stick.id < 0 && e.clientX < innerWidth * 0.5) { Object.assign(stick, { id: e.pointerId, x: e.clientX, y: e.clientY, dx: 0, dy: 0 }); $('stick').style.transform = `translate(${e.clientX}px, ${e.clientY}px)`; $('knob').style.transform = ''; $('stick').classList.add('on'); }
  if (behind && stick.id >= 0 && hands.size === 2) {         // two fingers put down together pinch, they don't walk
    const h = hands.get(stick.id); if (h && performance.now() - h.t < 260 && h.far < 14) { stick.id = -1; stick.dx = stick.dy = 0; $('stick').classList.remove('on'); }
  }
  if (hands.size === 2) { const [a, b] = [...hands.values()]; pinch = Math.hypot(a.x - b.x, a.y - b.y); }
  body.classList.add('held');
});
canvas.addEventListener('pointermove', (e) => {
  if (document.pointerLockElement === canvas) { if (!above) gaze(clamp(e.movementX, -160, 160), clamp(e.movementY, -160, 160), 0.0021); return; }
  if (e.pointerType === 'mouse') wake();
  const h = hands.get(e.pointerId); if (!h) return;
  const dx = e.clientX - h.x, dy = e.clientY - h.y; h.x = e.clientX; h.y = e.clientY; h.far += Math.hypot(dx, dy);
  if (e.pointerId === stick.id) {
    const x = h.x - stick.x, y = h.y - stick.y, l = Math.hypot(x, y), R = 46, k = l > R ? R / l : 1; stick.dx = x * k / R; stick.dy = y * k / R; $('knob').style.transform = `translate(${x * k}px, ${y * k}px)`;
  } else if (above || behind) {
    const swing = above ? orbiting : circle, two = hands.size > 1 && stick.id < 0;
    if (two) { const [a, b] = [...hands.values()], d = Math.hypot(a.x - b.x, a.y - b.y); if (pinch > 0) closer(pinch / Math.max(d, 1)); pinch = d; }
    swing(two ? dx / 2 : dx, two ? dy / 2 : dy);
  } else { const m = e.pointerType === 'mouse', k = (m ? 1.5 : 2.6) / Math.max(500, Math.min(innerWidth, innerHeight * 1.6)); gaze(m ? -dx : dx, m ? -dy : dy, k); }   // the mouse pulls the picture along, a thumb steers
});
function letGo(e) {
  const h = hands.get(e.pointerId); hands.delete(e.pointerId); if (!hands.size) body.classList.remove('held');
  if (e.pointerId === stick.id) { stick.id = -1; stick.dx = stick.dy = 0; $('stick').classList.remove('on'); if (!behind) return; }
  if (!h || e.type !== 'pointerup' || h.far > 8 || performance.now() - h.t > 350) return;
  if (above) { const p = lift === 1 && under(e.clientX, e.clientY); if (p) { walker.put(...p); chase.fresh = true; setAbove(false); } return; }
  if (behind) { const now = performance.now(), again = now - sent < 420; sent = now; goTo(e.clientX, e.clientY, again); return; }
  if (e.pointerType === 'mouse' && canvas.requestPointerLock && document.pointerLockElement !== canvas) { try { canvas.requestPointerLock()?.catch?.(() => {}); } catch { /* dragging still works */ } }
}
for (const k of ['pointerup', 'pointercancel']) canvas.addEventListener(k, letGo);
canvas.addEventListener('contextmenu', (e) => e.preventDefault());
canvas.addEventListener('wheel', (e) => { if (above || behind) { e.preventDefault(); closer(Math.exp(clamp(e.deltaY, -120, 120) * 0.0012)); } }, { passive: false });
document.addEventListener('pointerlockchange', () => body.classList.toggle('locked', document.pointerLockElement === canvas));
// sends the figure to the place under a click; clicked twice, it runs
let sent = 0;
function goTo(px, py, run) {
  if (!shown || lift > 0) return;
  if (run && trip) { trip.run = true; return; }
  const p = under(px, py); trip = p ? new Trip(land, walker.p, p, run) : null; if (!trip?.line) { trip = null; return; }
  $('spot').classList.remove('on'); void $('spot').offsetWidth; $('spot').classList.add('on');
}
function mark(c) {                                           // keeps the ring on the snow where the figure is going
  if (!trip) { $('spot').classList.remove('on'); return; }
  const p = [...trip.end, land.floor(...trip.end)], v = p.map((q, i) => q - c.eye[i]), d = c.dir, l = Math.hypot(d[0], d[1]) || 1, r = [d[1] / l, -d[0] / l, 0], u = [r[1] * d[2], -r[0] * d[2], r[0] * d[1] - r[1] * d[0]], on = (a) => v[0] * a[0] + v[1] * a[1] + v[2] * a[2], w = on(d), k = innerHeight / 2 / Math.tan(c.fov / 2) / w;
  $('spot').style.transform = w > 1 ? `translate(${innerWidth / 2 + on(r) * k}px, ${innerHeight / 2 - on(u) * k}px) scale(${k / 100}, ${k / 100 * Math.max(0.2, -d[2])})` : 'translate(-99px, -99px)';
}
// the place on the ground under a click, seen from above
function under(px, py) {
  const c = camera(), a = world.aspect, t = Math.tan(c.fov / 2), x = (px / innerWidth * 2 - 1) * t * a, y = (1 - py / innerHeight * 2) * t, d = c.dir, l = Math.hypot(d[0], d[1]) || 1, r = [d[1] / l, -d[0] / l, 0], u = [r[1] * d[2], -r[0] * d[2], r[0] * d[1] - r[1] * d[0]];
  const v = [0, 1, 2].map((i) => d[i] + r[i] * x + u[i] * y), n = Math.hypot(...v); return land.meet(c.eye, v.map((q) => q / n));
}

// ------------------------------------------------------------------ one picture after another
const times = []; let spent = 0, last = 0, slow = 0, clock = 0, fast = 0, tried = 0;
function keepPace(ms) {                                      // a slower machine gets a slightly smaller, then a simpler picture
  if (ask.get('quality') || document.hidden) return;
  times.push(ms); spent += ms; if (times.length < 50 && spent < 1500) return;
  const t = times.sort((a, b) => a - b)[times.length >> 1], at = LADDER.indexOf(level); times.length = spent = 0;
  const resize = (s) => { world.scale = s; world.resize(innerWidth, innerHeight); };
  if (t > 24) {
    fast = 0; if (t < 45 && ++slow < 2) return;
    slow = 0; tried++;
    if (at > 0 && (t > 60 || world.scale <= 0.72)) { level = LADDER[at - 1]; world.scale = Math.max(world.scale, 0.85); world.setLevel(level); } else if (world.scale > 0.6) resize(Math.max(0.6, world.scale * (t > 40 ? 0.76 : 0.86)));
  } else { slow = 0; if (t < 17.5 && world.scale < 1 && tried < 4 && ++fast > 8) { fast = 0; resize(Math.min(1, world.scale * 1.12)); } }
}
function frame(now) {
  requestAnimationFrame(frame);
  if (lost || !world) return;
  const ms = now - last, dt = clamp(ms / 1000, 0, 0.1); last = now; clock += dt; if (ms < 400) keepPace(ms);
  tick(dt); const c = camera(); world.draw(clock, c); mark(c);
}
function tick(dt) {
  // the change of weather: the old sun goes, the new one comes
  const pace = dt / (still.matches ? 0.8 : 2.8); turning = Math.min(1, turning + pace);
  const t = smooth(0, 1, turning); world.w = begin.map((v, i) => mix(v, +(i === look), t));
  if (sun !== look) { sunFade -= pace * 2.2; if (sunFade <= 0) { sunFade = 0; sun = look; } } else sunFade = Math.min(1, sunFade + pace * 2.2);
  world.sunLook = sun; world.sunFade = smooth(0, 1, sunFade);
  // up and down
  lift = clamp(lift + (above ? 1 : -1) * dt / 2.4, 0, 1); back = clamp(back + (behind ? 1 : -1) * dt / 2.2, 0, 1); world.height = mix(0.45 * smooth(0.15, 1, back), 1, smooth(0.25, 0.9, lift));
  blur = clamp(blur + (tilted ? 1 : -1) * dt / 0.6, 0, 1); world.tilt = smooth(0, 1, blur);
  if (above) {
    const y = held('ArrowRight', 'KeyD') - held('ArrowLeft', 'KeyA'), p = held('ArrowUp', 'KeyW') - held('ArrowDown', 'KeyS'); if (y || p) { orbit.vy = -y * 34 * dt; orbit.vp = p * 24 * dt; }
    if (!hands.size) { const k = Math.exp(-dt * 4.5); orbit.yaw = clamp(orbit.yaw + orbit.vy, -75, 75); orbit.pitch = clamp(orbit.pitch + orbit.vp, 18, 78); orbit.vy *= k; orbit.vp *= k; }
    if (held('Equal', 'NumpadAdd')) closer(1 - dt); if (held('Minus', 'NumpadSubtract')) closer(1 + dt);
  }
  // walking
  const can = shown && lift === 0 && !above, run = held('ShiftLeft', 'ShiftRight') || Math.hypot(stick.dx, stick.dy) > 0.93;
  let ahead = 0, aside = 0, runs = run;
  if (can && !behind) { const r = held('ArrowRight') - held('ArrowLeft'); if (r) gaze(r * dt * 1.7, 0, 1); }
  if (can) { ahead = held('KeyW', 'ArrowUp') - held('KeyS', 'ArrowDown') - stick.dy; aside = held('KeyD') - held('KeyA') + stick.dx + (behind ? held('ArrowRight') - held('ArrowLeft') : 0); }
  if (ahead || aside || !can || !behind) trip = null;        // whoever takes the keys goes their own way
  else if (trip) { const q = trip.tick(dt, walker.p); if (q) { const s = Math.sin(walker.yaw), c = Math.cos(walker.yaw); ahead = s * q[0] + c * q[1]; aside = c * q[0] - s * q[1]; runs = run || trip.run; } else trip = null; }
  walker.marks = !behind; walker.tick(dt, ahead, aside, runs);
  if (behind && can) {
    const r = held('KeyE') - held('KeyQ'); if (r) chase.vy = r * dt * 1.5; if (!hands.size) { walker.yaw += chase.vy; chase.pitch = clamp(chase.pitch + chase.vp, 15, 72); } const k = Math.exp(-dt * 7); if (!hands.size) { chase.vy *= k; chase.vp *= k; }
    if (held('Equal', 'NumpadAdd')) closer(1 - dt); if (held('Minus', 'NumpadSubtract')) closer(1 + dt);
  }
  if (back > 0 || lift > 0) {
    chase.tick(dt, walker.p, walker.z, walker.v, walker.yaw); if (back === 0) person.face = walker.yaw;
    const near = Math.hypot(world.wolf[0] - walker.p[0], world.wolf[1] - walker.p[1]) < 17, on = smooth(0, 0.3, Math.max(back, lift)), wind = LOOKS.reduce((a, l, i) => a + l.wind * world.w[i], 0);
    person.tick(dt, walker.p, walker.z, { wind, mind: near ? world.wolf : null, print: behind && world.steps.length < 6000 ? tread : null });
    world.person = { bones: person.bones, at: [...walker.p, walker.z], light: person.light, show: on, open: chase.open * (1 - lift), shine: on * (world.w[0] * 1.7 + world.w[1] * 0.55 + world.w[2] * 1.8) };
  } else world.person = null;
  if (shown && (walker.gone > 0.15 || looked > 0.05)) settled = Math.min(1, settled + dt / 2.5);
  if ((hinting === 'walk' || hinting === 'behind') && ((walker.gone > began + 3 && looked > 0.25) || walker.gone > began + 14 || above)) hint('');
  if (walker.gone > 3 || above) $('title').classList.remove('on');
  world.push = [walker.p[0], walker.p[1], walker.z, 0];
  // the others out here
  const away = 1 - world.w[1], w = wolf.tick(dt, walker.p, world); world.wolf = [w.m[12], w.m[13]]; world.creatures = [w, ...crows(clock, away)];
}
// a boot comes down: it leaves a print, but not on boards or bare ice
function tread(x, y, dir) { if (!land.boards(x, y) && land.snow(x, y) > 0.03 && x > -37 && x < 39 && y > -27 && y < 35) world.print([x, y, dir, 0.36, 0.155, 0.10]); }

// ------------------------------------------------------------------ getting here
const breathe = (ms = 0) => new Promise((r) => (ms ? setTimeout(r, ms) : requestAnimationFrame(() => setTimeout(r))));
const MB = (n) => (n / 1048576).toFixed(1);
function progress(got, all) { $('line').style.transform = `scaleX(${clamp(got / all, 0, 1)})`; $('loading').textContent = got < all ? `Fetching the island, ${MB(got)} of ${MB(all)} MB` : 'Lighting the lamps'; }
function sorry(e) {
  console.error(e); body.classList.add('failed');
  $('loading').textContent = /webgl|wide colours/i.test(e.message) ? 'This browser can’t draw the island, so here is a picture of it. A current Chrome, Edge, Firefox or Safari can.' : 'The island didn’t arrive. Check the connection and load the page again.';
}
async function start() {
  progress(0, WORLD || 1);
  const test = document.createElement('canvas').getContext('webgl2'); if (!test) throw new Error('no WebGL 2'); test.getExtension('WEBGL_lose_context')?.loseContext();
  data = await fetchWorld(new URL('../world.png', import.meta.url).href, WORLD || 1.2e7, progress); progress(1, 1); await breathe();
  world = await World.make(canvas, data, level, breathe); land = new Land(data); walker = new Walker(land, world); wolf = new Wolf(land); person = new Person(land); chase = new Follow(land, data); world.wolf = [99, 99];
  world.resize(innerWidth, innerHeight); setLook(clamp((+ask.get('look') || 1) - 1, 0, 2) | 0, true);
  tick(0); world.draw(0, camera()); await breathe(); world.draw(0.016, camera()); await breathe();     // the first pictures take longest, so nobody sees them
  body.classList.add('ready'); last = performance.now(); requestAnimationFrame(frame); shown = true; const eyes = ask.get('view') === 'eyes'; hint(eyes ? 'walk' : 'behind'); wake(); if (!eyes) setTimeout(() => setBehind(true, false), still.matches ? 0 : 1100); canvas.focus({ preventScroll: true });
  if (!document.hasFocus() && !touchy) $('hint').prepend(Object.assign(document.createElement('p'), { textContent: 'Click anywhere to begin' }));
}
addEventListener('resize', () => world && !lost && world.resize(innerWidth, innerHeight));
canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); lost = true; });
canvas.addEventListener('webglcontextrestored', async () => {
  const old = world; try { level = LADDER[Math.max(0, LADDER.indexOf(level) - 1)]; world = await World.make(canvas, data, level, breathe, old.steps); walker.world = world; world.wolf = old.wolf; world.resize(innerWidth, innerHeight); lost = false; last = performance.now(); } catch (e) { sorry(e); }
});
start().catch(sorry);
// for looking around while building; nothing on the page depends on it
if (ask.has('debug')) window.island = { get world() { return world; }, get walker() { return walker; }, get wolf() { return wolf; }, get person() { return person; }, get chase() { return chase; }, get trip() { return trip; }, orbit, setLook, setAbove, setBehind, setTilt, get state() { return { look, turning, lift, back, behind, tilted, blur, level, settled, shown, scale: world?.scale }; } };
