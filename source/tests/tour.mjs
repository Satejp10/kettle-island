// node tour.mjs name:look:x,y,yaw,pitch ...   stands the walker there and draws, wolf and crows included
import { createCanvas } from 'gl'; import fs from 'fs'; import { PNG } from 'pngjs';
import { SITE, SHOTS } from './where.mjs'; const W = +(process.env.W || 960), H = +(process.env.H || 540), LEVEL = process.env.LEVEL || 'medium'; globalThis.devicePixelRatio = 1; globalThis.innerWidth = W; globalThis.innerHeight = H;
const { World } = await import(SITE + '/js/scene.js'), { fetchWorld } = await import(SITE + '/js/load.js'), { Land, Walker, Wolf, crows, figure } = await import(SITE + '/js/walk.js');
const file = fs.readFileSync(SITE + '/world.png'); globalThis.fetch = async () => new Response(file); const data = await fetchWorld('w', file.length, () => {}); const cv = createCanvas(W, H); cv.clientWidth = W; cv.clientHeight = H; const w = await World.make(cv, data, LEVEL); w.resize(W, H, 1); const g = w.gl, land = new Land(data);
for (const a of process.argv.slice(2)) {
  const [name, look, c] = a.split(':'), [x, y, yaw, pitch, fov] = c.split(',').map(Number), me = new Walker(land, null); const p = land.near(x, y) || [x, y]; me.put(...p); me.yaw = yaw * Math.PI / 180; me.pitch = (pitch || 0) * Math.PI / 180;
  const wolf = new Wolf(land); for (let i = 0; i < 200; i++) wolf.tick(.03, me.p, null); w.w = [0, 1, 2].map((i) => +(i === +look)); w.sunLook = +look; w.sunFade = 1; w.height = 0; w.creatures = [wolf.tick(.01, me.p, null), ...crows(9, +look === 1 ? 0 : 1)]; w.push = [me.p[0], me.p[1], me.z, 0];
  const cam = { eye: me.eye(true), dir: [Math.sin(me.yaw) * Math.cos(me.pitch), Math.cos(me.yaw) * Math.cos(me.pitch), Math.sin(me.pitch)], fov: (fov || 55) * Math.PI / 180 }; w.draw(7, cam); w.draw(7, cam); const e = g.getError(); if (e) console.log(name, 'GL ERROR', e);
  const px = new Uint8Array(w.W * w.H * 4); g.bindFramebuffer(g.FRAMEBUFFER, null); g.readPixels(0, 0, w.W, w.H, g.RGBA, g.UNSIGNED_BYTE, px); const q = new PNG({ width: w.W, height: w.H }); for (let j = 0; j < w.H; j++) q.data.set(px.subarray((w.H - 1 - j) * w.W * 4, (w.H - j) * w.W * 4), j * w.W * 4); for (let i = 3; i < q.data.length; i += 4) q.data[i] = 255; fs.writeFileSync(SHOTS + '/' + name + '.png', PNG.sync.write(q)); console.log(name, me.p.map((v) => v.toFixed(1)).join(','), 'floor', me.z.toFixed(2), Math.round(w.tris / 1000) + 'k');
}
process.exit(0);
