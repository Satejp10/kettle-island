// Runs the page's own main.js with a stand-in for the browser: real shaders and real drawing, pretend keys, mouse and fingers.
import { createCanvas } from 'gl'; import { JSDOM } from 'jsdom'; import fs from 'fs'; import http from 'http'; import path from 'path'; import { PNG } from 'pngjs';
import { SITE, SHOTS } from './where.mjs'; const W = +(process.env.W || 640), H = +(process.env.H || 360), touch = !!process.env.TOUCH, Q = process.env.Q || 'low', OUT = process.env.OUT || 'page';
const dom = new JSDOM(fs.readFileSync(SITE + '/index.html', 'utf8'), { url: 'https://example.org/some/folder/?debug&view=eyes&quality=' + Q + (process.env.LOOK ? '&look=' + process.env.LOOK : ''), pretendToBeVisual: false }), win = dom.window, doc = win.document;
const real = createCanvas(W, H); let glc = null;
win.HTMLCanvasElement.prototype.getContext = function (k, o) { if (this.id === 'view') { if (!glc) { glc = real.getContext('webgl2', o); } return glc; } return { getExtension: () => null, getParameter: () => 'Pretend GPU', RENDERER: 1 }; };
const cv = doc.getElementById('view'); Object.defineProperty(cv, 'width', { set(v) { real.width = v; }, get() { return real.width; } }); Object.defineProperty(cv, 'height', { set(v) { real.height = v; }, get() { return real.height; } }); Object.defineProperty(cv, 'clientWidth', { value: W }); Object.defineProperty(cv, 'clientHeight', { value: H });
cv.setPointerCapture = () => {}; cv.requestPointerLock = () => { page.locks++; return Promise.resolve(); }; doc.exitPointerLock = () => {}; doc.hasFocus = () => true; win.focus = () => {}; win.matchMedia = (q) => ({ matches: /coarse/.test(q) ? touch : false, addEventListener() {} });
const page = { locks: 0 }; let queue = [], now = 0; const log = [];
const G = globalThis; const set = (k, v) => Object.defineProperty(G, k, { value: v, configurable: true, writable: true });
set('window', win); set('document', doc); set('location', win.location); set('innerWidth', W); set('innerHeight', H); set('devicePixelRatio', 1); set('matchMedia', win.matchMedia); set('addEventListener', win.addEventListener.bind(win)); set('requestAnimationFrame', (f) => queue.push(f)); set('performance', { now: () => now });
const file = fs.readFileSync(SITE + '/world.png'); set('fetch', async (u) => { log.push('fetch ' + u); return new Response(file); });
console.error = (e) => { log.push('ERROR ' + (e?.stack || e)); };
process.on('unhandledRejection', (e) => { console.log('UNHANDLED', e); process.exit(1); });
await import(SITE + '/js/main.js');
const spin = async (n = 1, ms = 16.7) => { for (let i = 0; i < n; i++) { now += ms; const q = queue; queue = []; q.forEach((f) => f(now)); await new Promise((r) => setImmediate(r)); } };
for (let i = 0; i < 4000 && !doc.body.classList.contains('ready') && !doc.body.classList.contains('failed'); i++) { await spin(1); await new Promise((r) => setTimeout(r, 2)); }
const I = win.island; if (!I || !I.world) { console.log('did not start:', doc.getElementById('loading').textContent, log.join('\n')); process.exit(1); }
const g = I.world.gl, draw = I.world.draw.bind(I.world); let pictures = true; I.world.draw = (t, c) => { page.cam = c; if (pictures) draw(t, c); };
const shot = (name) => { pictures = true; draw(now / 1000, page.cam); const w = I.world, px = new Uint8Array(w.W * w.H * 4); g.bindFramebuffer(g.FRAMEBUFFER, null); g.readPixels(0, 0, w.W, w.H, g.RGBA, g.UNSIGNED_BYTE, px); const p = new PNG({ width: w.W, height: w.H }); for (let y = 0; y < w.H; y++) p.data.set(px.subarray((w.H - 1 - y) * w.W * 4, (w.H - y) * w.W * 4), y * w.W * 4); for (let i = 3; i < p.data.length; i += 4) p.data[i] = 255; fs.writeFileSync(`${SHOTS}/${OUT}_${name}.png`, PNG.sync.write(p)); pictures = false; const e = g.getError(); if (e) console.log('GL ERROR', e, 'at', name); };
pictures = false;
const key = (type, code, k) => win.dispatchEvent(new win.KeyboardEvent(type, { code, key: k || code, bubbles: true }));
const ptr = (type, x, y, id = 1, kind = touch ? 'touch' : 'mouse', more = {}) => { const e = new win.MouseEvent(type, { clientX: x, clientY: y, bubbles: true, button: 0, cancelable: true }); Object.defineProperties(e, { pointerId: { value: id }, pointerType: { value: kind }, ...Object.fromEntries(Object.entries(more).map(([a, b]) => [a, { value: b }])) }); cv.dispatchEvent(e); };
const text = (id) => doc.getElementById(id).textContent, at = () => I.walker.p.map((v) => +v.toFixed(2)).join(', ') + ' floor ' + I.walker.z.toFixed(2);
export { I, page, spin, shot, key, ptr, text, at, doc, win, log, W, H, g, touch };
