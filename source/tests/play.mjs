// The figure seen from behind, without drawing: the way it finds, its feet, and what the view does.  node play.mjs   needs nothing but Node
import fs from 'fs'; import { SITE } from './where.mjs';
const { Land, Trip, Walker } = await import(SITE + '/js/walk.js'), { Person, BONES, shape } = await import(SITE + '/js/person.js'), { Follow } = await import(SITE + '/js/follow.js'), { fetchWorld } = await import(SITE + '/js/load.js');
const file = fs.readFileSync(SITE + '/world.png'); globalThis.fetch = async () => new Response(file); const data = await fetchWorld('x', file.length, () => {}), L = new Land(data); let bad = 0; const ok = (n, v, x = '') => { if (!v) bad++; console.log(v ? 'ok  ' : 'FAIL', n, x); };
const goals = { 'dock end': [11.2, -9.6], terrace: [6.0, 1.2], porch: [6, 3.3], woodshed: [-1.4, 3], 'hut hill': [-2.6, 10.4], 'hut deck': [-5, 9.2], camp: [-12.2, -2], ruin: [-12.2, 2.6], bridge: [6.95, 22.6], 'far shore': [6.6, 29.5], 'forest path end': [2.6, 39], 'wolf spot': [25, 7], boathouse: [17, 0.9], 'ice hole': [-8.6, -10.8], 'west islet': [-24, 0], start: [3.6, -22.4], 'east lake': [45, -20] };
const s = shape(); ok('the shape', s.p.length === s.n.length && Math.max(...s.i) < s.p.length / 3 && s.p.every(Number.isFinite) && s.b.every((v, i) => i % 4 > 1 || v < BONES), s.i.length / 3 + ' triangles');
const me = new Walker(L, null), who = new Person(L), eye = new Follow(L, data); me.yaw = 0; me.marks = false; who.reset(me.p, me.z, 0);
let slip = 0, bent = 0, prints = 0, off = 0, jolt = 0, was = null, before = null, slowest = 0, broken = 0;
// one sixtieth of a second: the walker goes, the figure and the view follow
function tick(dt, q, run) {
  me.tick(dt, q ? q[1] : 0, q ? q[0] : 0, run); who.tick(dt, me.p, me.z, { print: (x, y) => { prints++; off = Math.max(off, Math.hypot(x - me.p[0], y - me.p[1])); }, wind: 0.5 }); eye.tick(dt, me.p, me.z, me.v, me.yaw);
  const f = who.feet.map((k) => (k.up ? null : [...k.at])); if (was) f.forEach((k, i) => { if (k && was[i]) slip = Math.max(slip, Math.hypot(k[0] - was[i][0], k[1] - was[i][1])); }); was = f;
  bent = Math.max(bent, 0.875 - who.dip); if (!who.bones.every(Number.isFinite)) broken++;
  const c = eye.cam(me.yaw, 1.6).eye; if (before) jolt = Math.max(jolt, Math.hypot(...c.map((v, i) => v - before[i])) / dt); before = c;
}
for (const run of [false, true]) for (const [k, g] of Object.entries(goals)) {
  const to = L.near(...g, 4), t0 = performance.now(), trip = new Trip(L, me.p, to, run); slowest = Math.max(slowest, performance.now() - t0); if (!trip.line) { ok((run ? 'run to ' : 'walk to ') + k, false, 'no way'); continue; }
  let t = 0, q; while ((q = trip.tick(1 / 60, me.p)) && t < 150) { tick(1 / 60, q, run); t += 1 / 60; } const d = Math.hypot(me.p[0] - to[0], me.p[1] - to[1]); ok((run ? 'run to ' : 'walk to ') + k, d < 0.4, `${t.toFixed(0)} s, ${d.toFixed(2)} m off, floor ${me.z.toFixed(2)}`);
}
for (let i = 0; i < 90; i++) tick(1 / 60, null, false); ok('comes to rest on both feet', who.feet.every((f) => !f.up) && who.pace < 0.02);
ok('feet stay where they stand', slip < 1e-9, slip.toFixed(4) + ' m'); ok('never squats', bent < 0.26, bent.toFixed(2) + ' m'); ok('prints are under the boots', off < 0.9, prints + ' prints, at most ' + off.toFixed(2) + ' m from the middle'); ok('no broken numbers', !broken); ok('the view moves smoothly', jolt < 26, 'at most ' + jolt.toFixed(1) + ' m/s'); console.log('longest search for a way', slowest.toFixed(0), 'ms');
// slow and uneven pictures must not trip it up
let q = 0; me.put(3.6, -20); who.reset(me.p, me.z, 0); was = before = null; for (let i = 0; i < 400; i++) { const dt = [0.1, 0.004, 0.05, 0.03][i % 4]; if (i % 60 === 0) q = [Math.cos(i), Math.sin(i * 1.7)]; tick(dt, i % 200 < 150 ? q : null, i % 120 < 60); } ok('holds at slow and uneven pace', !broken && slip < 1e-9);
process.exit(bad ? 1 : 0);
