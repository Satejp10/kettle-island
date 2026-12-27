// The view from behind and above: it follows the figure, keeps still when it can, and looks over hills that stand in the way.
import { clamp, mix, smooth } from './maths.js';

const RAD = Math.PI / 180;
export const NEAREST = 11, FARTHEST = 58;

export class Follow {
  constructor(land, data) {
    this.land = land; this.cover = this.hills(data); this.pitch = 33; this.far = 30; this.want = 30; this.vy = this.vp = 0; this.steep = 33; this.at = [0, 0, 0]; this.go = [0, 0]; this.lead = [0, 0]; this.fresh = true;
  }
  // how high the land stands, snow and rocks, every half metre. Trees and houses are not in it: they open up instead
  hills({ head: h, c }) {
    const s = h.snow, k = 5, w = Math.ceil(s.w / k), n = Math.ceil(s.h / k), o = new Float32Array(w * n).fill(-1), step = s.res * k, map = { w, h: n, x: s.box[0], y: s.box[1], step, o };
    for (let y = 0; y < s.h; y++) for (let x = 0; x < s.w; x++) { const i = ((y / k) | 0) * w + ((x / k) | 0), z = c.hs[y * s.w + x] * s.step + s.lo; if (z > o[i]) o[i] = z; }
    const [lx, ly, lz, ex, ey, ez] = h.solidBox, q = 65535, t = [0, 0, 0]; let top = 0;
    for (let i = 0; i < h.nSolid[1]; i += 3) {
      for (let j = 0; j < 3; j++) { const v = top - c.si[i + j]; t[j] = v; if (v === top) top++; }
      if (c.sm[t[2]] > 1) continue;                          // rocks only
      const X = t.map((v) => (c.s0[v] / q * ex + lx - map.x) / step), Y = t.map((v) => (c.s1[v] / q * ey + ly - map.y) / step), z = (c.s2[t[0]] + c.s2[t[1]] + c.s2[t[2]]) / 3 / q * ez + lz;
      const x0 = Math.max(0, Math.min(...X) | 0), x1 = Math.min(w - 1, Math.max(...X) | 0), y0 = Math.max(0, Math.min(...Y) | 0), y1 = Math.min(n - 1, Math.max(...Y) | 0);
      for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) if (z > o[y * w + x]) o[y * w + x] = z;
    }
    return map;
  }
  hill(x, y) { const m = this.cover, i = ((x - m.x) / m.step) | 0, j = ((y - m.y) / m.step) | 0; return i < 0 || j < 0 || i >= m.w || j >= m.h ? 0 : m.o[j * m.w + i]; }
  // how steeply one has to look down to see somebody at p over the land between, in degrees
  over(p, z, yaw, reach) {
    const s = Math.sin(yaw), c = Math.cos(yaw); let most = -9;
    for (let d = 1.6; d < reach; d += 0.5) { const h = this.hill(p[0] - s * d, p[1] - c * d) + 0.25 - (z + 0.9); if (h > most * d) most = h / d; }
    return Math.atan(most) / RAD;
  }
  tick(dt, p, z, v, yaw) {
    const pace = Math.hypot(...v), k = (r) => 1 - Math.exp(-dt * r);
    if (this.fresh || Math.hypot(p[0] - this.at[0], p[1] - this.at[1]) > 12) { this.fresh = false; this.at = [...p, z]; this.go = [0, 0]; this.lead = [0, 0]; this.steep = clamp(this.over(p, z, yaw, 30), this.pitch, 62); }
    // it looks a little ahead of where the figure goes, and starts and stops softly
    for (let i = 0; i < 2; i++) {
      this.lead[i] += ((pace > 0.3 ? v[i] * 0.55 : 0) - this.lead[i]) * k(1.8);
      const r = 5.5, x = this.at[i] - p[i] - this.lead[i], q = (this.go[i] + r * x) * dt, e = Math.exp(-r * dt); this.go[i] = (this.go[i] - r * q) * e; this.at[i] = p[i] + this.lead[i] + (x + q) * e;
    }
    this.at[2] += (z - this.at[2]) * k(3.2); this.far += (this.want - this.far) * k(7);
    const reach = Math.min(this.far, 34), need = Math.max(this.over(p, z, yaw, reach), this.over([p[0] + v[0] * 0.7, p[1] + v[1] * 0.7], z, yaw, reach)), to = clamp(need + 2, this.pitch, Math.max(62, this.pitch)); this.steep += (to - this.steep) * k(to > this.steep ? 2.6 : 1.1);
  }
  cam(yaw, aspect) {
    const p = this.steep * RAD, tall = clamp(aspect, 0.4, 1.6), fov = clamp(2 * Math.atan(Math.tan(11.5 * RAD) / tall), 27 * RAD, 46 * RAD), far = this.far * mix(0.86, 1, smooth(0.5, 1.2, aspect));
    const d = [Math.sin(yaw) * Math.cos(p), Math.cos(yaw) * Math.cos(p), -Math.sin(p)], on = far * 0.055, t = [this.at[0] + Math.sin(yaw) * on, this.at[1] + Math.cos(yaw) * on, this.at[2] + 0.95];
    return { eye: t.map((v, i) => v - d[i] * far), pitch: -p, fov, far, sharp: [this.at[0] - this.lead[0], this.at[1] - this.lead[1], this.at[2] + 0.9] };
  }
}
