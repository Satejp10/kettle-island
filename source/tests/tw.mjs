// Walking, without drawing: every place on the map, 400 random walks, and the wolf.  node tw.mjs   needs nothing but Node
import fs from 'fs'; import { SITE } from './where.mjs';
const { Land, Walker, Wolf, ROUND } = await import(SITE + '/js/walk.js'); const { fetchWorld } = await import(SITE + '/js/load.js');
const file = fs.readFileSync(SITE + '/world.png'); globalThis.fetch = async () => new Response(file); const data = await fetchWorld('x', file.length, () => {}); const L = new Land(data);
// wolf's round
{ const w = new Wolf(L); let bad = []; w.line.forEach((p, i) => { const r = L.room(...p); if (r < 0.05) bad.push([i, +p[0].toFixed(1), +p[1].toFixed(1), +r.toFixed(2)]); }); console.log('wolf line', w.line.length, 'tight spots', JSON.stringify(bad)); }
// goto test: greedy path search on the map, then steer the walker along it
const n = L.n, W = n.w, H = n.h, ok = new Uint8Array(W * H); for (let i = 0; i < W * H; i++) ok[i] = L.d[i] > 134 ? 1 : 0;        // 6 cm to spare: the stairs to the weather hut have less than 10
const zc = (i) => L.z[i] / 512 - .5, cell = (x, y) => Math.round((y - n.box[1]) / n.res) * W + Math.round((x - n.box[0]) / n.res), xy = (i) => [n.box[0] + (i % W) * n.res, n.box[1] + ((i / W) | 0) * n.res];
function near(x, y) { const p = L.near(x, y, 4); return p && cell(...p); }
function path(a, b) { const from = new Int32Array(W * H).fill(-1), q = [a]; from[a] = a; for (let h = 0; h < q.length; h++) { const i = q[h]; if (i === b) break; for (const d of [1, -1, W, -W]) { const j = i + d; if (j < 0 || j >= W * H || from[j] >= 0 || !ok[j] || Math.abs(zc(i) - zc(j)) > .22) continue; from[j] = i; q.push(j); } } if (from[b] < 0) return null; const o = [b]; while (o[o.length - 1] !== a) o.push(from[o[o.length - 1]]); return o.reverse(); }
const goals = { 'dock end': [11.2, -9.6], 'terrace': [6.0, 1.2], 'porch': [6, 3.3], 'woodshed': [-1.4, 3], 'hut hill': [-2.6, 10.4], 'hut deck': [-5, 9.2], 'camp': [-12.2, -2], 'ruin': [-12.2, 2.6], 'bridge': [6.95, 22.6], 'far shore': [6.6, 29.5], 'forest path end': [2.6, 39], 'wolf spot': [25, 7], 'boathouse': [17, .9], 'ice hole': [-8.6, -10.8], 'west islet': [-24, 0], 'start': [3.6, -22.4], 'east lake': [45, -20] };
const me = new Walker(L, null);
for (const [k, g] of Object.entries(goals)) {
  const b = near(...g), P = b === null ? null : path(near(...me.p), b); if (!P) { console.log(k.padEnd(18), 'NO WAY', b && xy(b)); continue; }
  let i = 0, t = 0, top = 0, stuck = 0, last = [...me.p]; const T = xy(b);
  while (Math.hypot(me.p[0] - T[0], me.p[1] - T[1]) > .35 && t < 200) {
    while (i < P.length - 1 && Math.hypot(xy(P[i])[0] - me.p[0], xy(P[i])[1] - me.p[1]) < .45) i++;
    const q = xy(P[i]); me.yaw = Math.atan2(q[0] - me.p[0], q[1] - me.p[1]); const z = me.z; me.tick(1 / 60, 1, 0, false); top = Math.max(top, Math.abs(me.z - z) * 60); t += 1 / 60;
    if ((t * 60 | 0) % 120 === 0) { if (Math.hypot(me.p[0] - last[0], me.p[1] - last[1]) < .1) stuck++; last = [...me.p]; if (stuck > 3) break; }
  }
  console.log(k.padEnd(18), Math.hypot(me.p[0] - T[0], me.p[1] - T[1]) <= .35 ? 'reached' : 'STUCK at ' + me.p.map((v) => v.toFixed(2)), 'floor', me.z.toFixed(2), Math.round(t) + ' s', 'fastest climb', top.toFixed(1), 'm/s');
}
// random wandering: never outside, never trapped
let seed = 7; const R = () => (seed = (seed * 16807) % 2147483647) / 2147483647; let trapped = 0, worst = 9, jumps = 0, seen = new Set();
for (let k = 0; k < 400; k++) {
  let i; do i = (R() * W * H) | 0; while (!ok[i] || L.d[i] < 140); const u = new Walker(L, null); u.put(...xy(i)); const s0 = [...u.p]; let far = 0;
  for (let t = 0; t < 900; t++) { if (t % 45 === 0) u.yaw = R() * 6.283; const z = L.floor(...u.p); u.tick(1 / 30, 1, R() - .5, k % 2 === 0); worst = Math.min(worst, L.room(...u.p)); if (Math.abs(L.floor(...u.p) - z) > .45) jumps++; far = Math.max(far, Math.hypot(u.p[0] - s0[0], u.p[1] - s0[1])); }
  if (far < 1.2) { trapped++; seen.add(s0.map((v) => v.toFixed(1)).join(',')); }
}
console.log('wander: 400 walks of 30 s, trapped', trapped, [...seen].slice(0, 12).join(' | '), 'least room', worst.toFixed(3), 'jumps', jumps);
// the wolf keeps its distance
{ const w = new Wolf(L); const u = new Walker(L, null); u.put(3.6, -22.4); let least = 99, rests = 0, was = 0; for (let t = 0; t < 60 * 240; t++) { const p = w.spot(w.s); u.yaw = Math.atan2(p[0] - u.p[0], p[1] - u.p[1]); u.tick(1 / 60, 1, 0, t % 3000 > 1500); w.tick(1 / 60, u.p, null); const d = Math.hypot(p[0] - u.p[0], p[1] - u.p[1]); least = Math.min(least, d); if (w.to < 0 && was >= 0) rests++; was = w.to; } console.log('wolf chased for 4 minutes: closest', least.toFixed(1), 'm, rested', rests, 'times'); }
