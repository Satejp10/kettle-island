// The view from behind and above: it follows the figure, keeps still when it can, and looks over hills that stand in the way.
import { clamp, mix, smooth } from './maths.js';

const RAD = Math.PI / 180;
export const NEAREST = 11, FARTHEST = 58;

export class Follow {
  constructor(land, data) {
    this.land = land; this.cover = this.hills(data); this.pitch = 33; this.far = 30; this.want = 30; this.vy = this.vp = 0; this.steep = 33; this.tip = 0; this.open = 0; this.at = [0, 0, 0]; this.go = [0, 0]; this.lead = [0, 0]; this.fresh = true;
  }
  // how high things stand, every half metre. o: the land, snow and rocks, which the view looks over; all: trees and houses too, which open up when they hide the figure
  hills({ head: h, c }) {
    const s = h.snow, k = 5, w = Math.ceil(s.w / k), n = Math.ceil(s.h / k), o = new Float32Array(w * n).fill(-1), all = new Float32Array(w * n).fill(-1), step = s.res * k, map = { w, h: n, x: s.box[0], y: s.box[1], step, o, all };
    for (let y = 0; y < s.h; y++) for (let x = 0; x < s.w; x++) { const i = ((y / k) | 0) * w + ((x / k) | 0), z = c.hs[y * s.w + x] * s.step + s.lo; if (z > o[i]) o[i] = z; }
    const b = h.solidBox, kx = b[3] / 65535 / step, ky = b[4] / 65535 / step, kz = b[5] / 65535 / 3, x_ = (b[0] - map.x) / step, y_ = (b[1] - map.y) / step, { si, s0, s1, s2, sm } = c; let top = 0;
    const corner = (i) => { const v = top - si[i]; if (v === top) top++; return v; };
    for (let i = 0; i < h.nSolid[1]; i += 3) {
      const A = corner(i), B = corner(i + 1), C = corner(i + 2), z = (s2[A] + s2[B] + s2[C]) * kz + b[2], rock = sm[C] < 2;
      const x0 = Math.max(0, Math.min(s0[A], s0[B], s0[C]) * kx + x_ | 0), x1 = Math.min(w - 1, Math.max(s0[A], s0[B], s0[C]) * kx + x_ | 0), y0 = Math.max(0, Math.min(s1[A], s1[B], s1[C]) * ky + y_ | 0), y1 = Math.min(n - 1, Math.max(s1[A], s1[B], s1[C]) * ky + y_ | 0);
      for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const j = y * w + x; if (rock && z > o[j]) o[j] = z; if (z > all[j]) all[j] = z; }
    }
    for (const e of h.plants) if (e.top > 2.5) for (let i = e.m; i < e.m + e.n; i++) {        // trees as cones, trunks bare at the foot
      const X = (c.mt0[i] / 1024 - 512 - map.x) / step, Y = (c.mt1[i] / 1024 - 512 - map.y) / step, z = c.mt2[i] / 1024 - 512, size = Math.hypot(...[2, 5, 8].map((j) => (c.mr[i * 9 + j] - 32768) / 4096)), r = Math.max(e.rad * size * (e.k[0] === 's' && e.k[1] === 'p' ? 0.85 : 0.3) / step, 0.5), top = e.top * size;
      for (let y = Math.max(0, Math.floor(Y - r)); y <= Math.min(n - 1, Y + r); y++) for (let x = Math.max(0, Math.floor(X - r)); x <= Math.min(w - 1, X + r); x++) { const d = Math.hypot(x + 0.5 - X, y + 0.5 - Y) / r; if (d < 1) all[y * w + x] = Math.max(all[y * w + x], z + top * (1 - d * 0.8)); }
    }
    return map;
  }
  hill(x, y) { const m = this.cover, i = ((x - m.x) / m.step) | 0, j = ((y - m.y) / m.step) | 0; return i < 0 || j < 0 || i >= m.w || j >= m.h ? 0 : m.o[j * m.w + i]; }
  // is something between the eye and somebody at p?
  hidden(p, z, yaw) {
    const m = this.cover, s = Math.sin(yaw), c = Math.cos(yaw), up = Math.tan(Math.min(this.steep, 80) * RAD), reach = this.far * Math.cos(this.steep * RAD) - 1;
    for (const b of [0.35, 1.0, 1.7]) for (let d = 1.0; d < reach; d += 0.4) { const i = ((p[0] - s * d - m.x) / m.step) | 0, j = ((p[1] - c * d - m.y) / m.step) | 0; if (i >= 0 && j >= 0 && i < m.w && j < m.h && m.all[j * m.w + i] > z + b + up * d) return true; }
    return false;
  }
  // how steeply one has to look down to see somebody at p over the land between, in degrees
  over(p, z, yaw, reach) {
    const s = Math.sin(yaw), c = Math.cos(yaw); let most = -9;
    for (let d = 1.6; d < reach; d += 0.5) { const h = this.hill(p[0] - s * d, p[1] - c * d) + 0.25 - (z + 0.9); if (h > most * d) most = h / d; }
    return Math.atan(most) / RAD;
  }
  tick(dt, p, z, v, yaw) {
    const pace = Math.hypot(...v), k = (r) => 1 - Math.exp(-dt * r);
    if (this.fresh || Math.hypot(p[0] - this.at[0], p[1] - this.at[1]) > 12) { this.fresh = false; this.at = [...p, z]; this.go = [0, 0]; this.lead = [0, 0]; this.tip = 0; this.steep = clamp(this.over(p, z, yaw, 30), this.pitch, 62); }
    // it looks a little ahead of where the figure goes, and starts and stops softly
    for (let i = 0; i < 2; i++) {
      this.lead[i] += ((pace > 0.3 ? v[i] * 0.55 : 0) - this.lead[i]) * k(1.8);
      const r = 5.5, x = this.at[i] - p[i] - this.lead[i], q = (this.go[i] + r * x) * dt, e = Math.exp(-r * dt); this.go[i] = (this.go[i] - r * q) * e; this.at[i] = p[i] + this.lead[i] + (x + q) * e;
    }
    this.at[2] += (z - this.at[2]) * k(3.2); this.far += (this.want - this.far) * k(7);
    const reach = Math.min(this.far, 34), need = Math.max(this.over(p, z, yaw, reach), this.over([p[0] + v[0] * 0.7, p[1] + v[1] * 0.7], z, yaw, reach)), to = clamp(need + 2, this.pitch, Math.max(62, this.pitch)); const w = to > this.steep ? 2.8 : 1.6, e = Math.exp(-w * dt), x = this.steep - to, q = (this.tip + w * x) * dt; this.tip = (this.tip - w * q) * e; this.steep = to + (x + q) * e;
    const shut = this.hidden(p, z, yaw) ? 1 : 0; this.open += (shut - this.open) * k(shut ? 9 : 3);
  }
  cam(yaw, aspect) {
    const p = this.steep * RAD, tall = clamp(aspect, 0.4, 1.6), fov = clamp(2 * Math.atan(Math.tan(11.5 * RAD) / tall), 27 * RAD, 46 * RAD), far = this.far * mix(0.86, 1, smooth(0.5, 1.2, aspect));
    const d = [Math.sin(yaw) * Math.cos(p), Math.cos(yaw) * Math.cos(p), -Math.sin(p)], on = far * mix(0.13, 0.055, smooth(0.6, 1.4, aspect)), t = [this.at[0] + Math.sin(yaw) * on, this.at[1] + Math.cos(yaw) * on, this.at[2] + 0.95];
    return { eye: t.map((v, i) => v - d[i] * far), pitch: -p, fov, far, sharp: [this.at[0] - this.lead[0], this.at[1] - this.lead[1], this.at[2] + 0.9] };
  }
}
