// Draws the page's own world in Node: node shot.mjs "name:look:camera[:height]" ... ; env W H LEVEL T
import { createCanvas } from 'gl'; import fs from 'fs'; import { PNG } from 'pngjs';
import { SITE, SHOTS } from './where.mjs'; const W = +(process.env.W || 960), H = +(process.env.H || 540), LEVEL = process.env.LEVEL || 'medium', T = +(process.env.T || 0);
globalThis.devicePixelRatio = +(process.env.DPR || 1); globalThis.innerWidth = W; globalThis.innerHeight = H;
const { World, LEVELS } = await import(SITE + '/js/scene.js'); const { fetchWorld } = await import(SITE + '/js/load.js');
if (process.env.TREE) for (const k in LEVELS) LEVELS[k].tree = +process.env.TREE;
if (process.env.SH) for (const k in LEVELS) LEVELS[k].sh = +process.env.SH;
let t = performance.now(); const lap = (n) => { const x = performance.now(); console.log(n.padEnd(22), Math.round(x - t), 'ms'); t = x; };
const file = fs.readFileSync(SITE + '/world.png'); globalThis.fetch = async () => new Response(file);
const data = await fetchWorld('world.png', file.length, () => {}); lap('unpacked');
const canvas = createCanvas(W, H); canvas.clientWidth = W; canvas.clientHeight = H;
const w = await World.make(canvas, data, LEVEL); w.resize(W, H, devicePixelRatio); const g = w.gl; lap('world made'); let e = g.getError(); if (e) console.log('GL error after start', e);
const rad = Math.PI / 180, VF = (h) => 2 * Math.atan(Math.tan(h * rad / 2) * 9 / 16);
const CAM = { eye: { eye: [3.6, -22.4, 1.8], dir: [4.9, 24.4, 3.2], fov: VF(74), h: 0 }, high: { eye: [1.4, 4.5 - 75.5 * Math.cos(40 * rad), 2 + 75.5 * Math.sin(40 * rad)], dir: [0, Math.cos(40 * rad), -Math.sin(40 * rad)], fov: VF(37.5), h: 1 } };
for (const a of process.argv.slice(2)) {
  const [name, look, c] = a.split(':'); let cam = CAM[c];
  if (!cam) { const [x, y, z, yaw, pitch, fov] = c.split(',').map(Number); cam = { eye: [x, y, z], dir: [Math.sin(yaw * rad) * Math.cos(pitch * rad), Math.cos(yaw * rad) * Math.cos(pitch * rad), Math.sin(pitch * rad)], fov: (fov || 50) * rad, h: 0 }; }
  const dl = Math.hypot(...cam.dir); cam = { ...cam, dir: cam.dir.map((v) => v / dl) }; w.w = [0, 1, 2].map((i) => +(i === +look)); w.sunLook = +look; w.sunFade = 1; w.height = cam.h; if (process.env.TWICE !== '0') w.draw(T, cam); w.draw(T, cam); g.finish();
  if (process.env.MIR) { const m = w.mir, f = new Float32Array(m.w * m.h * 4); g.bindFramebuffer(g.FRAMEBUFFER, m.f); g.readPixels(0, 0, m.w, m.h, g.RGBA, g.FLOAT, f); const p = new PNG({ width: m.w, height: m.h }); for (let y = 0; y < m.h; y++) for (let x = 0; x < m.w; x++) { const i = (y * m.w + x) * 4, o = ((m.h - 1 - y) * m.w + x) * 4; for (let k = 0; k < 3; k++) p.data[o + k] = 255 * Math.min(1, Math.max(0, f[i + k])) ** 0.45; p.data[o + 3] = 255; } fs.writeFileSync(SHOTS + '/' + name + '_mir.png', PNG.sync.write(p)); } e = g.getError(); lap(name + (e ? ' GL ERROR ' + e : '') + ' ' + Math.round(w.tris / 1000) + 'k');
  const px = new Uint8Array(w.W * w.H * 4); g.bindFramebuffer(g.FRAMEBUFFER, null); g.readPixels(0, 0, w.W, w.H, g.RGBA, g.UNSIGNED_BYTE, px); const p = new PNG({ width: w.W, height: w.H }); for (let y = 0; y < w.H; y++) p.data.set(px.subarray((w.H - 1 - y) * w.W * 4, (w.H - y) * w.W * 4), y * w.W * 4); for (let i = 3; i < p.data.length; i += 4) p.data[i] = 255; fs.writeFileSync(SHOTS + '/' + name + '.png', PNG.sync.write(p, { deflateLevel: 1 }));
}
process.exit(0);
