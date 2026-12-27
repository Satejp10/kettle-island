// Puts the unpacked world on the graphics card and draws it: shadow, mirror image, picture, glow, colours.
import * as S from './glsl.js';
import { corners } from './load.js';
import { shape } from './person.js';
import { clamp, cross, invert, look, mix, mul, norm, ortho, planes, seesBall, seesBox, smooth } from './maths.js';

// Light, haze and colour of the three looks, the same numbers as in the Blender file.
// high = seen from above, eye = walking
export const LOOKS = [
  { name: 'Aurora night', haze: [0.014, 0.036, 0.070], high: [62, 0.012, 0.80], eye: [26, 0.0085, 0.86], lamp: 1.0, glow: 1.0, smoke: [0.075, 0.13, 0.16, 0.45], shine: 0.11, gain: [0.86, 1.0], over: 0.9, wind: 0.25 },
  { name: 'First light', haze: [0.62, 0.53, 0.54], high: [66, 0.0070, 0.72], eye: [22, 0.0060, 0.74], lamp: 0.45, glow: 0.55, smoke: [0.80, 0.66, 0.60, 0.34], shine: 0.03, gain: [0.06, 0.0], over: 1.6, wind: 0.35 },
  { name: 'Storm coming in', haze: [0.205, 0.325, 0.370], high: [63, 0.029, 0.96], eye: [15, 0.029, 0.985], lamp: 1.15, glow: 1.0, smoke: [0.22, 0.31, 0.34, 0.5], shine: 0.03, gain: [0.02, 0.12], over: 1.6, wind: 1.6 },
];
export const LEVELS = {
  high: { px: 1.6, dots: 3.4e6, msaa: 4, sh: 4096, fine: 2816, mirror: 0.6, tree: 2.0, mtree: 0.5, ground: 0, flakes: 14000, soft: true, grass: 46, lens: 56 },
  medium: { px: 1.3, dots: 2.1e6, msaa: 4, sh: 2560, fine: 2048, mirror: 0.45, tree: 1.15, mtree: 0.3, ground: 0, flakes: 9000, soft: true, grass: 30, lens: 40 },
  low: { px: 1.25, dots: 1.0e6, msaa: 2, sh: 2048, fine: 1408, mirror: 0.42, tree: 0.5, mtree: 0.16, ground: 1, flakes: 3600, soft: false, grass: 18, lens: 26 },
  basic: { px: 1.0, dots: 5.5e5, msaa: 0, sh: 1536, fine: 1024, mirror: 0.32, tree: 0.3, mtree: 0.1, ground: 1, flakes: 1600, soft: false, grass: 12, lens: 18 },
};
const OFFS = [[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [1, 2], [2, 0], [2, 1], [2, 2]];
const FINE = [-38, -28, 78, 64], CRACK = [-51, -31, 106, 68];
const REF = Math.tan(22.95 * Math.PI / 180);

// the same random offsets Blender adds when it bends a noise
function offsets() {
  const U = (v) => v >>> 0, rot = (x, k) => U((x << k) | (x >>> (32 - k))), f = new Float32Array(1), u = new Uint32Array(f.buffer), bits = (v) => { f[0] = v; return u[0]; };
  const h = (x, y) => {
    const k = U(0xdeadbeef + 21); let a = U(k + bits(x)), b = U(k + bits(y)), c = k;
    c = U(U(c ^ b) - rot(b, 14)); a = U(U(a ^ c) - rot(c, 11)); b = U(U(b ^ a) - rot(a, 25)); c = U(U(c ^ b) - rot(b, 16)); a = U(U(a ^ c) - rot(c, 4)); b = U(U(b ^ a) - rot(a, 14)); c = U(U(c ^ b) - rot(b, 24));
    return c / 4294967295;
  };
  const v = OFFS.map(([s, k]) => 100 + 100 * h(s, k));
  return [v.slice(0, 3), v.slice(3, 6), v.slice(6, 9)];
}

export class World {
  // breathe: lets the browser draw and react between the heavier parts
  static async make(canvas, data, level, breathe = async () => {}, steps = []) {
    const w = new World(canvas, data, level), g = w.gl, side = g.getExtension('KHR_parallel_shader_compile');
    w.programs(); w.lit = w.set(LEVELS[level].soft); g.flush(); await breathe();
    for (const part of ['textures', 'meshes', 'plants', 'air']) { w[part](); await breathe(); }
    w.steps = steps; w.setLevel(level, true); await breathe();
    if (side) for (const end = performance.now() + 30000; performance.now() < end && [...Object.values(w.p), ...Object.values(w.lit)].some((q) => !g.getProgramParameter(q.p, side.COMPLETION_STATUS_KHR));) await breathe(40);
    return w;
  }
  constructor(canvas, data, level) {
    const g = this.gl = canvas.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'high-performance', stencil: false, depth: false });
    if (!g) throw new Error('no WebGL 2');
    this.canvas = canvas; this.data = data; this.head = data.head;
    this.level = LEVELS[level]; this.levelName = level;
    if (!g.getExtension('EXT_color_buffer_float') && !g.getExtension('EXT_color_buffer_half_float')) throw new Error('no wide colours');
    g.getExtension('OES_texture_float_linear');
    const pv = g.getExtension('WEBGL_provoking_vertex'); if (pv) { pv.provokingVertexWEBGL(pv.FIRST_VERTEX_CONVENTION_WEBGL); this.lead = true; }
    this.scale = 1; this.time = 0;
    this.w = [1, 0, 0];                                      // share of each look
    this.sunLook = 0; this.sunFade = 1; this.height = 0;     // height: 0 walking, 1 seen from above
    this.tilt = 0;                                           // how much tilt-shift from above: 0 none, 1 all of it
    this.steps = []; this.push = [0, 0, -99, 0];
    this.empty = g.createVertexArray();
  }

  // ---------------------------------------------------------------- programs
  program(vs, fs, defs = '') {
    const g = this.gl, p = g.createProgram(), list = [];
    for (const [type, src] of [[g.VERTEX_SHADER, vs], [g.FRAGMENT_SHADER, fs]]) {
      const s = g.createShader(type);
      g.shaderSource(s, defs ? src.replace('#version 300 es\n', '#version 300 es\n' + defs) : src);
      g.compileShader(s); g.attachShader(p, s); list.push(s);
    }
    ['aP', 'aN', 'aL0', 'aL1', 'aL2', 'iA', 'iB', 'iC', 'aA', 'aB'].forEach((n, i) => g.bindAttribLocation(p, i, n));
    g.linkProgram(p);
    return { p, list, u: null, unit: 0 };
  }
  ready(q) {                                                 // look the program over the first time it is used
    if (q.u) return q;
    const g = this.gl;
    if (!g.getProgramParameter(q.p, g.LINK_STATUS) && !g.isContextLost()) throw new Error('shader: ' + q.list.map((s) => g.getShaderInfoLog(s)).join('\n') + g.getProgramInfoLog(q.p));
    q.u = {};
    const n = g.getProgramParameter(q.p, g.ACTIVE_UNIFORMS);
    for (let i = 0; i < n; i++) {
      const a = g.getActiveUniform(q.p, i), name = a.name.replace('[0]', ''), at = g.getUniformLocation(q.p, a.name), tex = [g.SAMPLER_2D, g.SAMPLER_3D, g.SAMPLER_2D_ARRAY, g.SAMPLER_2D_ARRAY_SHADOW, g.UNSIGNED_INT_SAMPLER_2D].includes(a.type);
      q.u[name] = { at, type: a.type, many: a.size > 1, unit: tex ? q.unit++ : -1 };
    }
    return q;
  }
  use(q, set = {}) {
    const g = this.gl;
    this.ready(q); g.useProgram(q.p); this.now = q;
    for (const k in q.u) { const v = k in set ? set[k] : this.common[k]; if (v !== undefined) this.put(k, v); }
  }
  put(k, v) {
    const g = this.gl, u = this.now.u[k];
    if (!u) return;
    if (u.unit >= 0) { g.activeTexture(g.TEXTURE0 + u.unit); g.bindTexture(v.kind, v.t); g.uniform1i(u.at, u.unit); return; }
    switch (u.type) {
      case g.FLOAT: g.uniform1f(u.at, v); break;
      case g.FLOAT_VEC2: g.uniform2fv(u.at, v); break;
      case g.FLOAT_VEC3: g.uniform3fv(u.at, v); break;
      case g.FLOAT_VEC4: g.uniform4fv(u.at, v); break;
      case g.FLOAT_MAT4: g.uniformMatrix4fv(u.at, false, v); break;
      default: g.uniform1i(u.at, v);
    }
  }
  programs() {
    const P = S.perlinWith(offsets()), p = this.p = {};
    p.aurora = this.program(S.quadV, S.auroraF(P)); p.cloud = this.program(S.quadV, S.cloudF(P)); p.crack = this.program(S.quadV, S.crackF(P));
    p.slope = this.program(S.quadV, S.slopeF); p.slopeFine = this.program(S.quadV, S.slopeF, '#define PRESS\n'); p.press = this.program(S.pressV, S.pressF);
    p.depth = this.program(S.depthV('solid'), S.depthF); p.depthPlant = this.program(S.depthV('plant'), S.depthF);
    p.person = this.program(S.personV(), S.personF); p.depthPerson = this.program(S.personV('depth'), S.depthF);
    p.sky = this.program(S.skyV, S.skyF); p.smoke = this.program(S.smokeV, S.smokeF); p.veil = this.program(S.veilV, S.veilF); p.flake = this.program(S.flakeV, S.flakeF); p.spark = this.program(S.sparkV, S.sparkF);
    p.bright = this.program(S.quadV, S.brightF); p.down = this.program(S.quadV, S.downF); p.up = this.program(S.quadV, S.upF); p.final = this.program(S.quadV, S.finalF); p.half = this.program(S.quadV, S.halfF);
  }
  set(soft) {                                                // the programs that draw the lit world, with soft or plain shadow edges
    const d = soft ? '#define SOFT\n' : ''; this.sets ||= {};
    return this.sets[soft] ||= { solid: this.program(S.solidV, S.solidF, d), ground: this.program(S.groundV, S.groundF, d), ice: this.program(S.groundV, S.iceF, d), far: this.program(S.farV, S.farF, d), plant: this.program(S.plantV, S.plantF, d), beast: this.program(S.beastV, S.plantF, d) };
  }

  // ---------------------------------------------------------------- pictures made once
  tex(kind, set) { const g = this.gl, t = g.createTexture(); g.bindTexture(kind, t); for (const k in set) g.texParameteri(kind, g[k], set[k]); return { t, kind }; }
  flat(w, h, inside, format, type, data, filter, wrap, mips) {
    const g = this.gl, t = this.tex(g.TEXTURE_2D, { TEXTURE_MAG_FILTER: filter, TEXTURE_MIN_FILTER: mips ? g.LINEAR_MIPMAP_LINEAR : filter, TEXTURE_WRAP_S: wrap, TEXTURE_WRAP_T: wrap });
    g.pixelStorei(g.UNPACK_ALIGNMENT, 1); g.texImage2D(g.TEXTURE_2D, 0, inside, w, h, 0, format, type, data); t.w = w; t.h = h;
    if (mips) { g.generateMipmap(g.TEXTURE_2D); const e = g.getExtension('EXT_texture_filter_anisotropic'); if (e) g.texParameterf(g.TEXTURE_2D, e.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, g.getParameter(e.MAX_TEXTURE_MAX_ANISOTROPY_EXT))); }
    return t;
  }
  target(t, layer) {
    const g = this.gl, f = g.createFramebuffer(); g.bindFramebuffer(g.FRAMEBUFFER, f);
    if (layer === undefined) g.framebufferTexture2D(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.TEXTURE_2D, t.t, 0);
    return { f, w: t.w, h: t.h, tex: t };
  }
  quad(prog, to, set) {
    const g = this.gl;
    g.bindFramebuffer(g.FRAMEBUFFER, to ? to.f : null); g.viewport(0, 0, to ? to.w : this.W, to ? to.h : this.H);
    this.use(prog, set); g.bindVertexArray(this.empty); g.drawArrays(g.TRIANGLES, 0, 3);
  }
  textures() {
    const g = this.gl, { head: h, c } = this.data, L = g.LINEAR, C = g.CLAMP_TO_EDGE, U8 = g.UNSIGNED_BYTE, HF = g.HALF_FLOAT, com = this.common = {};
    const vol = (w, h_, d, inside, format, a, wrap) => { const t = this.tex(g.TEXTURE_3D, { TEXTURE_MAG_FILTER: L, TEXTURE_MIN_FILTER: L, TEXTURE_WRAP_S: wrap, TEXTURE_WRAP_T: wrap, TEXTURE_WRAP_R: wrap }); g.pixelStorei(g.UNPACK_ALIGNMENT, 1); g.texImage3D(g.TEXTURE_3D, 0, inside, w, h_, d, 0, format, U8, a); return t; };
    // four soft noises that repeat every 4 units
    const N = 64;
    const noise3 = this.soft3(N); com.uNoise = vol(N, N, N, g.RGBA8, g.RGBA, noise3.vol, g.REPEAT);
    com.uGrain = this.flat(256, 256, g.RGBA8, g.RGBA, U8, noise3.grain, L, g.REPEAT, true);
    const zip = (n, ...a) => { const k = a.length, o = new Uint8Array(n * k); for (let j = 0; j < k; j++) { const s = a[j]; if (typeof s === 'number') for (let i = 0; i < n; i++) o[i * k + j] = s; else for (let i = 0; i < n; i++) o[i * k + j] = s[i]; } return o; };
    com.uTones = vol(40, 40, 40, g.RGB8, g.RGB, zip(64000, c.tone0, c.tone1, c.tone2), C);
    const [ax, ay, az] = h.air.dim, an = ax * ay * az;
    com.uAirA = vol(ax, ay, az, g.RGBA8, g.RGBA, zip(an, c.al, c.af, c.ao, 255), C); com.uAirB = vol(ax, ay, az, g.RGBA8, g.RGBA, zip(an, c.ad0, c.ad1, c.ad2, 255), C);
    com.uAirLo = h.air.lo; com.uAirDim = h.air.dim;
    // snow: heights, marks, light
    const s = h.snow, n = s.w * s.h, half = Math.ceil(s.w / 2), marks = new Uint8Array(n * 2);
    this.heights = c.hs; this.snow = s;
    for (let y = 0; y < s.h; y++) for (let x = 0; x < s.w; x++) { marks[(y * s.w + x) * 2] = c.hr[(y >> 1) * half + (x >> 1)]; marks[(y * s.w + x) * 2 + 1] = c.hw[y * s.w + x]; }
    com.uH = this.flat(s.w, s.h, g.R16UI, g.RED_INTEGER, g.UNSIGNED_SHORT, c.hs, g.NEAREST, C);
    com.uMarks = this.flat(s.w, s.h, g.RG8, g.RG, U8, marks, L, C);
    const deep = new Float32Array(n); for (let i = 0; i < n; i++) deep[i] = Math.min(c.hs[i] * s.step + s.lo, 1);
    com.uDeep = this.flat(s.w, s.h, g.R16F, g.RED, g.FLOAT, deep, L, C);
    com.uHBox = [s.box[0], s.box[1], s.res, 0]; com.uCBox = [s.box[0] - s.res / 2, s.box[1] - s.res / 2, s.w * s.res, s.h * s.res];
    const q = h.gl, ga = this.tex(g.TEXTURE_2D_ARRAY, { TEXTURE_MAG_FILTER: L, TEXTURE_MIN_FILTER: L, TEXTURE_WRAP_S: C, TEXTURE_WRAP_T: C }), am = q.aw * q.ah;
    const all = new Uint8Array(am * 9); for (let k = 0; k < 3; k++) all.set(zip(am, c['ga' + k * 3], c['ga' + (k * 3 + 1)], c['ga' + (k * 3 + 2)]), k * am * 3);
    g.texImage3D(g.TEXTURE_2D_ARRAY, 0, g.RGB8, q.aw, q.ah, 3, 0, g.RGB, U8, all); com.uGA = ga;
    com.uGL = this.flat(q.w, q.h, g.RG8, g.RG, U8, zip(q.w * q.h, c.gl, c.gf), L, C); com.uGBox = [q.box[0] - q.res / 2, q.box[1] - q.res / 2, q.w * q.res, q.h * q.res];
    com.uAMax = h.amax; com.uLMax = h.lmax;
    // skies and cracks, drawn by the card itself
    const cur = this.flat(4096, 1, g.RGBA16F, g.RGBA, HF, null, L, g.REPEAT); this.curtain = this.target(cur); com.uCurtain = cur;
    const cl = this.flat(1536, 384, g.RG8, g.RG, U8, null, L, C); this.quad(this.p.cloud, this.target(cl)); com.uCloud = cl;
    const cr = this.flat(2048, 1312, g.RGBA8, g.RGBA, U8, null, L, C), ct = this.target(cr); com.uBox = CRACK; this.quad(this.p.crack, ct); g.bindTexture(g.TEXTURE_2D, cr.t); g.generateMipmap(g.TEXTURE_2D); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, g.LINEAR_MIPMAP_LINEAR);
    com.uCrack = cr; com.uCrBox = CRACK;
    const co = this.flat(s.w, s.h, g.RGBA16F, g.RGBA, HF, null, L, C); this.quad(this.p.slope, this.target(co), { uBox: com.uCBox }); com.uCoarse = co;
    const A = new Float32Array(136), B = new Float32Array(136), D = new Float32Array(136);
    h.pal.forEach((r, i) => { if (r) { A.set(r.slice(0, 4), i * 4); B.set(r.slice(4, 8), i * 4); D.set(r.slice(8, 12), i * 4); } }); com.uPA = A; com.uPB = B; com.uPC = D;
  }
  soft3(N) {
    let q = 12345; const rnd = () => (q = (Math.imul(q, 1103515245) + 12345) >>> 0) / 4294967296, perm = [...Array(256).keys()];
    for (let i = 255; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [perm[i], perm[j]] = [perm[j], perm[i]]; }
    const G = [[1, 1, 0], [-1, 1, 0], [1, -1, 0], [-1, -1, 0], [1, 0, 1], [-1, 0, 1], [1, 0, -1], [-1, 0, -1], [0, 1, 1], [0, -1, 1], [0, 1, -1], [0, -1, -1], [1, 1, 0], [0, -1, 1], [-1, 1, 0], [0, -1, -1]], gx = G.map((v) => v[0]), gy = G.map((v) => v[1]), gz = G.map((v) => v[2]);
    const sum = new Float32Array(N * N * N * 4), F = (t) => t * t * t * (t * (t * 6 - 15) + 10);
    for (let ch = 0; ch < 4; ch++) for (let o = 0, a = 1; o < 4; o++, a *= 0.5) {
      const per = 4 << o, st = per / N, cells = N / per, H = (x, y, z) => perm[(perm[(perm[(x + ch * 37) & 255] + y + o * 11) & 255] + z) & 255] & 15;
      for (let zc = 0; zc < per; zc++) for (let yc = 0; yc < per; yc++) for (let xc = 0; xc < per; xc++) {
        const x1 = (xc + 1) % per, y1 = (yc + 1) % per, z1 = (zc + 1) % per, h = [H(xc, yc, zc), H(x1, yc, zc), H(xc, y1, zc), H(x1, y1, zc), H(xc, yc, z1), H(x1, yc, z1), H(xc, y1, z1), H(x1, y1, z1)];
        for (let k = 0; k < cells; k++) for (let j = 0; j < cells; j++) for (let i = 0; i < cells; i++) {
          const x = (i + 0.5) * st, y = (j + 0.5) * st, z = (k + 0.5) * st, u = F(x), v = F(y), w = F(z), d = (n, X, Y, Z) => gx[h[n]] * X + gy[h[n]] * Y + gz[h[n]] * Z;
          const a0 = d(0, x, y, z), a1 = d(1, x - 1, y, z), a2 = d(2, x, y - 1, z), a3 = d(3, x - 1, y - 1, z), a4 = d(4, x, y, z - 1), a5 = d(5, x - 1, y, z - 1), a6 = d(6, x, y - 1, z - 1), a7 = d(7, x - 1, y - 1, z - 1);
          const l0 = a0 + (a1 - a0) * u, l1 = a2 + (a3 - a2) * u, l2 = a4 + (a5 - a4) * u, l3 = a6 + (a7 - a6) * u, m0 = l0 + (l1 - l0) * v, m1 = l2 + (l3 - l2) * v;
          sum[(((zc * cells + k) * N + yc * cells + j) * N + xc * cells + i) * 4 + ch] += (m0 + (m1 - m0) * w) * a;
        }
      }
    }
    const vol = new Uint8Array(sum.length); for (let i = 0; i < sum.length; i++) vol[i] = clamp((0.982 * 0.5 * sum[i] / 1.875 + 0.5) * 255 + 0.5, 0, 255);
    // a sheet of fine grain with its slopes, 8 units wide
    const M = 256, hgt = new Float32Array(M * M), grain = new Uint8Array(M * M * 4);
    for (let o = 0, a = 1; o < 5; o++, a *= 0.5) {
      const per = 8 << o, H = (x, y) => perm[(perm[(x + 91 + o * 7) & 255] + y) & 255] & 15;
      for (let y = 0; y < M; y++) for (let x = 0; x < M; x++) {
        const X = x * per / M, Y = y * per / M, xi = Math.floor(X), yi = Math.floor(Y), fx = X - xi, fy = Y - yi, u = F(fx), v = F(fy), x1 = (xi + 1) % per, y1 = (yi + 1) % per, d = (k, p, r) => gx[k] * p + gy[k] * r;
        const a0 = d(H(xi, yi), fx, fy), a1 = d(H(x1, yi), fx - 1, fy), a2 = d(H(xi, y1), fx, fy - 1), a3 = d(H(x1, y1), fx - 1, fy - 1), l0 = a0 + (a1 - a0) * u, l1 = a2 + (a3 - a2) * u;
        hgt[y * M + x] += (l0 + (l1 - l0) * v) * a;
      }
    }
    for (let y = 0; y < M; y++) for (let x = 0; x < M; x++) { const at = (i, j) => hgt[((j + M) % M) * M + (i + M) % M], i = (y * M + x) * 4; grain[i] = clamp(128 + (at(x + 1, y) - at(x - 1, y)) * 160, 0, 255); grain[i + 1] = clamp(128 + (at(x, y + 1) - at(x, y - 1)) * 160, 0, 255); grain[i + 2] = clamp(128 + hgt[y * M + x] * 90, 0, 255); grain[i + 3] = 255; }
    return { vol, grain };
  }

  // ---------------------------------------------------------------- shapes
  buffer(data, kind = this.gl.ARRAY_BUFFER, use = this.gl.STATIC_DRAW) { const g = this.gl, b = g.createBuffer(); g.bindBuffer(kind, b); g.bufferData(kind, data, use); return b; }
  // The last corner of a triangle carries its material. Most graphics drivers would rather take that from the first, so where the browser lets us choose, the corners are turned round by one.
  turned(t) {
    if (this.lead) for (let i = 0; i < t.length; i += 3) { const last = t[i + 2]; t[i + 2] = t[i + 1]; t[i + 1] = t[i]; t[i] = last; }
    return t;
  }
  mesh(attribs, index) {
    const g = this.gl, v = g.createVertexArray(); g.bindVertexArray(v);
    for (const [at, data, size, type, normal] of attribs) { this.buffer(data); g.enableVertexAttribArray(at); g.vertexAttribPointer(at, size, type, normal, 0, 0); }
    this.buffer(this.turned(index), g.ELEMENT_ARRAY_BUFFER); g.bindVertexArray(null);
    return { v, type: index instanceof Uint16Array ? g.UNSIGNED_SHORT : g.UNSIGNED_INT, n: index.length };
  }
  meshes() {
    const g = this.gl, { head: h, c } = this.data, US = g.UNSIGNED_SHORT, UB = g.UNSIGNED_BYTE;
    const four = (Kind, n, ...a) => { const o = new Kind(n * 4); for (let k = 0; k < 4; k++) if (a[k]) for (let i = 0; i < n; i++) o[i * 4 + k] = a[k][i]; return o; };
    let n = h.nSolid[0];
    this.solid = this.mesh([[0, four(Uint16Array, n, c.s0, c.s1, c.s2), 4, US, true], [1, four(Uint8Array, n, c.sn0, c.sn1, c.sm, c.sr), 4, UB, false], [2, four(Uint8Array, n, c.sa0, c.sa1, c.sa2, c.sl), 4, UB, true], [3, four(Uint8Array, n, c.sa3, c.sa4, c.sa5, c.sf), 4, UB, true], [4, four(Uint8Array, n, c.sa6, c.sa7, c.sa8), 4, UB, true]], corners(c.si, 0, h.nSolid[1], Uint32Array));
    this.solid.lo = h.solidBox.slice(0, 3); this.solid.ex = h.solidBox.slice(3); this.solid.tab = h.solid.map((t) => ({ i: t[0], n: t[1], cut: [t[1], t[2], t[3]], b: t.slice(4) }));
    this.ground = h.ground.map((e, i) => { const m = this.mesh([[0, four(Uint16Array, e.n, c[`g${i}0`], c[`g${i}1`], c[`g${i}2`]), 4, US, true]], corners(c[`g${i}i`], 0, e.ni, e.n < 65536 ? Uint16Array : Uint32Array)); m.lo = h.groundBox.slice(0, 3); m.ex = h.groundBox.slice(3); m.tab = e.tab.map((t) => ({ i: t[0], n: t[1], cut: [t[1]], b: t.slice(2) })); return m; });
    n = h.nFar[0]; this.far = this.mesh([[0, four(Uint16Array, n, c.f0, c.f1, c.f2), 4, US, true], [1, four(Uint8Array, n, c.fn0, c.fn1, c.fm), 4, UB, false]], corners(c.fi, 0, h.nFar[1], Uint32Array)); this.far.lo = h.farBox.slice(0, 3); this.far.ex = h.farBox.slice(3); this.far.tab = h.far.map((t) => ({ i: t[0], n: t[1], cut: [t[1]], b: t.slice(2) }));
    this.ice = this.mesh([[0, new Uint16Array([0, 0, 0, 0, 65535, 0, 0, 0, 65535, 65535, 0, 0, 0, 65535, 0, 0]), 4, US, true]], new Uint16Array([0, 1, 2, 0, 2, 3])); this.ice.lo = [CRACK[0] + 1.5, CRACK[1] + 1.5, 0]; this.ice.ex = [CRACK[2] - 3, CRACK[3] - 3, 0];
    n = c.b0.length; const bi = c.bi, bp = four(Uint16Array, n, c.b0, c.b1, c.b2, c.b3), bn = four(Uint8Array, n, c.bn0, c.bn1, c.bn2, c.bn3); this.beasts = {};
    for (const k in h.beasts) { const e = h.beasts[k], m = this.mesh([[0, bp.slice(e.v * 4, (e.v + e.nv) * 4), 4, US, true], [1, bn.slice(e.v * 4, (e.v + e.nv) * 4), 4, UB, false]], corners(bi, e.i, e.ni, Uint16Array)); m.box = e.box; this.beasts[k] = m; }
    this.creatures = [];                                     // filled anew before every picture: { kind, m, pose }
    const q = shape(), F = g.FLOAT; this.body = this.mesh([[0, q.p, 3, F, false], [1, q.n, 3, F, false], [2, q.c, 4, UB, true], [3, q.b, 4, UB, false]], q.i);
    this.person = null;                                      // the figure: { bones, at, light, show, shine: how strong the lantern is, open: how wide things in front of it open up }
  }
  plants() {
    const g = this.gl, { head: h, c } = this.data, n = c.p0.length, P = new Uint16Array(n * 4), N = new Uint8Array(n * 4);
    for (let i = 0; i < n; i++) { P[i * 4] = c.p0[i]; P[i * 4 + 1] = c.p1[i]; P[i * 4 + 2] = c.p2[i]; P[i * 4 + 3] = c.po[i] * 257; N[i * 4] = c.pn0[i]; N[i * 4 + 1] = c.pn1[i]; N[i * 4 + 2] = c.pm[i]; N[i * 4 + 3] = c.pr[i]; }
    const bp = this.buffer(P), bn = this.buffer(N); this.kinds = [];
    const m = h.nCopies, M = this.copies = new Float32Array(m * 12), at = [0, 1, 2, 4, 5, 6, 8, 9, 10];
    for (let i = 0; i < m; i++) { for (let k = 0; k < 9; k++) M[i * 12 + at[k]] = (c.mr[i * 9 + k] - 32768) / 4096; for (let k = 0; k < 3; k++) M[i * 12 + k * 4 + 3] = c['mt' + k][i] / 1024 - 512; }
    this.moving = g.createBuffer(); this.sorted = new Float32Array(m * 12);
    for (const e of h.plants) {
      const lods = e.lod.map(([v, nv, i, ni]) => {
        const va = g.createVertexArray(); g.bindVertexArray(va);
        g.bindBuffer(g.ARRAY_BUFFER, bp); g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 4, g.UNSIGNED_SHORT, true, 0, v * 8);
        g.bindBuffer(g.ARRAY_BUFFER, bn); g.enableVertexAttribArray(1); g.vertexAttribPointer(1, 4, g.UNSIGNED_BYTE, false, 0, v * 4);
        for (const k of [5, 6, 7]) { g.enableVertexAttribArray(k); g.vertexAttribDivisor(k, 1); }
        this.buffer(this.turned(corners(c.pi, i, ni, Uint16Array)), g.ELEMENT_ARRAY_BUFFER);
        return { va, n: ni };
      });
      const small = /^(grass|reeds|rosehip|twigs|stump|fallen)/.test(e.k), balls = new Float32Array(e.n * 4);
      for (let i = 0; i < e.n; i++) { const q = (e.m + i) * 12, s = Math.hypot(M[q + 2], M[q + 6], M[q + 10]); balls[i * 4] = M[q + 3]; balls[i * 4 + 1] = M[q + 7]; balls[i * 4 + 2] = M[q + 11] + e.top * s * 0.5; balls[i * 4 + 3] = Math.hypot(e.top * 0.5, e.rad) * s; }
      this.kinds.push({ ...e, lods, small, balls, spruce: e.k.startsWith('spruce'), pick: new Uint8Array(e.n) });
    }
    g.bindVertexArray(null);
  }
  air() {
    const g = this.gl, h = this.head; let q = 99; const r = () => (q = (Math.imul(q, 16807) % 2147483647 + 2147483647) % 2147483647) / 2147483647;
    const inst = (a, sizes) => { const v = g.createVertexArray(); g.bindVertexArray(v); this.buffer(a); let o = 0; const st = sizes.reduce((x, y) => x + y) * 4; sizes.forEach((s, i) => { g.enableVertexAttribArray(8 + i); g.vertexAttribPointer(8 + i, s, g.FLOAT, false, st, o); g.vertexAttribDivisor(8 + i, 1); o += s * 4; }); return v; };
    const N = 14000, a = new Float32Array(N * 6);
    for (let i = 0; i < N; i++) { const z = Math.sqrt(-2 * Math.log(r() + 1e-9)) * Math.cos(6.2832 * r()), big = r() < 0.05; a.set([r(), r(), r(), (big ? 1.9 : 0.75) * Math.exp(z * 0.38), r(), 0.45 + 0.5 * r()], i * 6); }
    this.flakes = { v: inst(a, [4, 2]), n: N };
    const V = [[-21, -8, 0.6, 9, 1.6], [-13, -10, 0.5, 7, 1.1], [1, -8, 0.7, 10, 1.5], [14, -11, 0.6, 8, 1.3], [25, -3, 0.8, 9, 1.8], [27, 8, 1.0, 10, 2.2], [-27, 5, 1.0, 10, 2], [-6, 21, 1.2, 12, 2.2], [17, 20, 1.2, 11, 2], [-9, 14, 12, 10, 1.9], [17, 3, 6.4, 7, 1.2], [-30, 16, 2, 12, 2.6], [4, -17, 0.5, 10, 1.2], [-16, -19, 0.6, 11, 1.5], [22, -18, 0.7, 11, 1.6], [6, 1, 5.6, 8, 1.1], [-2, 10, 9, 8, 1.3], [8, 30, 3.4, 10, 1.8]], b = new Float32Array(V.length * 6);
    V.forEach((e, i) => b.set([e[0], e[1], e[2], e[3] * 0.95, e[4] * 0.85, r()], i * 6)); this.veils = { v: inst(b, [4, 2]), n: V.length };
    g.bindVertexArray(null);
    const l = h.lights; this.smokes = [[l.cabin.chim, [5.2, -1.2], [7.5, 0.16, 1.05]], [l.station.stove, [3.6, -0.8], [4.6, 0.09, 0.62]], [l.fishing.stove, [2.4, -0.6], [3.0, 0.07, 0.45]], [l.camp.fire, [3.0, -0.7], [4.2, 0.12, 0.60]]]; this.common.uFireAt = l.camp.fire;
  }

  // ---------------------------------------------------------------- what depends on the picture level
  setLevel(name, first) {
    const g = this.gl, L = LEVELS[name]; this.level = L; this.levelName = name;
    this.lit = this.set(L.soft); this.lenses ||= {}; this.p.soft = this.lenses[L.lens] ||= this.program(S.quadV, S.softF(L.lens));
    if (!this.shadow || this.shadow.n !== L.sh) {
      if (this.shadow) { g.deleteTexture(this.shadow.t.t); this.shadow.f.forEach((f) => g.deleteFramebuffer(f)); }
      const t = this.tex(g.TEXTURE_2D_ARRAY, { TEXTURE_MAG_FILTER: g.LINEAR, TEXTURE_MIN_FILTER: g.LINEAR, TEXTURE_WRAP_S: g.CLAMP_TO_EDGE, TEXTURE_WRAP_T: g.CLAMP_TO_EDGE, TEXTURE_COMPARE_MODE: g.COMPARE_REF_TO_TEXTURE, TEXTURE_COMPARE_FUNC: g.LEQUAL });
      g.texStorage3D(g.TEXTURE_2D_ARRAY, 1, g.DEPTH_COMPONENT24, L.sh, L.sh, 2);
      const f = [0, 1].map((i) => { const b = g.createFramebuffer(); g.bindFramebuffer(g.FRAMEBUFFER, b); g.framebufferTextureLayer(g.FRAMEBUFFER, g.DEPTH_ATTACHMENT, t.t, 0, i); g.drawBuffers([g.NONE]); g.readBuffer(g.NONE); return b; });
      this.shadow = { t, f, n: L.sh, look: -1 }; this.common.uSh = t; this.common.uShPx = 1 / L.sh;
    }
    if (!this.fine || this.fine.w !== L.fine) {
      if (this.fine) for (const q of [this.fine, this.press]) { g.deleteTexture(q.tex.t); g.deleteFramebuffer(q.f); }
      const w = L.fine, h = Math.round(w * FINE[3] / FINE[2]), HF = g.HALF_FLOAT, C = g.CLAMP_TO_EDGE;
      this.press = this.target(this.flat(w, h, g.R16F, g.RED, HF, null, g.LINEAR, C)); this.fine = this.target(this.flat(w, h, g.RGBA16F, g.RGBA, HF, null, g.LINEAR, C, true));
      this.common.uPress = this.press.tex; this.common.uFine = this.fine.tex; this.common.uFBox = FINE;
      this.stamp([...this.head.stamps, ...this.steps], true);
    }
    this.W = 0; if (!first) this.resize();
  }
  // presses footprints into the snow: [x, y, direction, length, width, depth]
  stamp(list, all) {
    const g = this.gl, a = new Float32Array(list.length * 6); list.forEach((s, i) => a.set(s, i * 6));
    this.printV ||= (() => { const v = g.createVertexArray(); g.bindVertexArray(v); this.printB = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, this.printB); [[8, 4, 0], [9, 2, 16]].forEach(([k, n, o]) => { g.enableVertexAttribArray(k); g.vertexAttribPointer(k, n, g.FLOAT, false, 24, o); g.vertexAttribDivisor(k, 1); }); return v; })();
    g.bindVertexArray(this.printV); g.bindBuffer(g.ARRAY_BUFFER, this.printB); g.bufferData(g.ARRAY_BUFFER, a, g.DYNAMIC_DRAW);
    const { w, h } = this.press; g.disable(g.DEPTH_TEST); g.bindFramebuffer(g.FRAMEBUFFER, this.press.f); g.viewport(0, 0, w, h);
    if (all) { g.clearColor(0, 0, 0, 0); g.clear(g.COLOR_BUFFER_BIT); }
    g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE); this.use(this.p.press, { uBox: FINE }); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, list.length); g.disable(g.BLEND);
    if (!all) { const [x, y, , l] = list[0], k = w / FINE[2], r = (l * 0.5 + 0.3) * k; g.enable(g.SCISSOR_TEST); g.scissor(Math.floor((x - FINE[0]) * k - r), Math.floor((y - FINE[1]) * k - r), Math.ceil(2 * r), Math.ceil(2 * r)); }
    this.quad(this.p.slopeFine, this.fine, { uBox: FINE }); g.disable(g.SCISSOR_TEST); g.bindTexture(g.TEXTURE_2D, this.fine.tex.t); g.generateMipmap(g.TEXTURE_2D);
  }
  step(x, y, dir, side) {                                    // the walker leaves tracks too
    const s = [x - Math.sin(dir) * side * 0.13, y + Math.cos(dir) * side * 0.13, dir - side * 0.12, 0.36, 0.155, 0.10];
    this.print(s);
  }
  print(s) { this.steps.push(s); this.stamp([s], false); }
  resize(w = this.canvas.clientWidth || innerWidth, h = this.canvas.clientHeight || innerHeight, dpr = devicePixelRatio || 1) {
    const g = this.gl, L = this.level, k = Math.min(dpr, L.px, Math.sqrt(L.dots / (w * h))) * this.scale, W = Math.max(2, Math.round(w * k)), H = Math.max(2, Math.round(h * k));
    this.aspect = w / h;
    if (W === this.W && H === this.H) return;
    this.W = W; this.H = H; this.canvas.width = W; this.canvas.height = H;
    for (const f of this.kept || []) { if (f.f) g.deleteFramebuffer(f.f); if (f.tex) g.deleteTexture(f.tex.t); if (f.r) g.deleteRenderbuffer(f.r); }
    const K = this.kept = [], HF = g.HALF_FLOAT, C = g.CLAMP_TO_EDGE, L_ = g.LINEAR, make = (a, b, mips) => { const t = this.target(this.flat(a, b, g.RGBA16F, g.RGBA, HF, null, L_, C)); if (mips) { g.generateMipmap(g.TEXTURE_2D); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, g.LINEAR_MIPMAP_LINEAR); } K.push(t); return t; };
    const buf = (kind, a, b, n, at) => { const r = g.createRenderbuffer(); g.bindRenderbuffer(g.RENDERBUFFER, r); if (n) g.renderbufferStorageMultisample(g.RENDERBUFFER, n, kind, a, b); else g.renderbufferStorage(g.RENDERBUFFER, kind, a, b); g.framebufferRenderbuffer(g.FRAMEBUFFER, at, g.RENDERBUFFER, r); K.push({ r }); };
    this.pic = make(W, H); if (!L.msaa) buf(g.DEPTH_COMPONENT24, W, H, 0, g.DEPTH_ATTACHMENT);
    this.many = null;
    if (L.msaa) { const f = g.createFramebuffer(); g.bindFramebuffer(g.FRAMEBUFFER, f); const n = Math.min(L.msaa, g.getParameter(g.MAX_SAMPLES)); buf(g.RGBA16F, W, H, n, g.COLOR_ATTACHMENT0); buf(g.DEPTH_COMPONENT24, W, H, n, g.DEPTH_ATTACHMENT); this.many = { f, w: W, h: H }; K.push({ f }); }
    const mw = Math.max(2, Math.round(W * L.mirror)), mh = Math.max(2, Math.round(H * L.mirror)); this.mir = make(mw, mh, true); g.bindFramebuffer(g.FRAMEBUFFER, this.mir.f); buf(g.DEPTH_COMPONENT24, mw, mh, 0, g.DEPTH_ATTACHMENT);
    this.half = make(Math.max(1, W >> 1), Math.max(1, H >> 1), true); this.blurred = make(this.half.w, this.half.h);
    this.glow = []; for (let a = W >> 1, b = H >> 1, i = 0; i < 7 && a > 3 && b > 3; i++, a >>= 1, b >>= 1) this.glow.push([make(a, b), make(a, b)]);
  }

  // ---------------------------------------------------------------- drawing
  // solid pieces of land in view; far away only the bigger triangles of each
  pieces(m, P, eye, far = 1e9, zoom = 1) {
    const g = this.gl, b = m.type === g.UNSIGNED_INT ? 4 : 2; g.bindVertexArray(m.v); let run = 0, from = 0;
    const flush = () => { if (run) { g.drawElements(g.TRIANGLES, run * 3, m.type, from * 3 * b); this.tris += run; } run = 0; };
    for (const t of m.tab) {
      if (P && !seesBox(P, t.b, 0)) continue;
      let n = t.n;
      if (t.cut.length > 1) { const d = Math.hypot(Math.max(t.b[0] - eye[0], eye[0] - t.b[3], 0), Math.max(t.b[1] - eye[1], eye[1] - t.b[4], 0), Math.max(t.b[2] - eye[2], eye[2] - t.b[5], 0)) * zoom; n = d > far * 2 ? t.cut[1] : d > far ? t.cut[2] : t.n; }
      if (run && from + run === t.i) run += n; else { flush(); from = t.i; run = n; }
      if (n < t.n) flush();
    }
    flush();
  }
  // trees and brush: every copy in view goes into the group of its size on screen
  forest(prog, P, eye, k, set, pass) {
    const g = this.gl, M = this.copies, O = this.sorted, L = this.level, lim = [15 * k, 48 * k, 118 * k], jobs = []; let o = 0;
    for (const e of this.kinds) {
      if (e.small && pass === 'mirror' && !/^reeds/.test(e.k)) continue;
      if (pass === 'shadow' && /^(grass)/.test(e.k)) continue;
      const cnt = [0, 0, 0, 0], B = e.balls, pick = e.pick, last = e.lods.length - 1, reach = pass === 'shadow' ? 1e9 : e.k[0] === 'g' ? L.grass * (pass === 'mirror' ? 0.4 : 1) : e.small ? L.grass * 2.2 : 1e9;
      for (let i = 0; i < e.n; i++) {
        const x = B[i * 4], y = B[i * 4 + 1], z = B[i * 4 + 2], r = B[i * 4 + 3]; pick[i] = 9;
        if (!seesBall(P, x, y, z, r)) continue;
        const d = Math.max(0, Math.hypot(x - eye[0], y - eye[1], z - eye[2]) - r * 0.5) * this.zoom;
        if (d > reach) continue;
        const b = e.small ? (d > lim[0] ? Math.min(1, last) : 0) : Math.min(last, d < lim[0] ? 0 : d < lim[1] ? 1 : d < lim[2] ? 2 : 3); pick[i] = b; cnt[b]++;
      }
      for (let b = 0; b <= last; b++) if (cnt[b]) { const from = o; for (let i = 0; i < e.n; i++) if (pick[i] === b) { const q = (e.m + i) * 12; for (let j = 0; j < 12; j++) O[o + j] = M[q + j]; o += 12; } jobs.push([e, b, from, cnt[b]]); }
    }
    if (!o) return;
    g.bindBuffer(g.ARRAY_BUFFER, this.moving); g.bufferData(g.ARRAY_BUFFER, O.subarray(0, o), g.STREAM_DRAW); this.use(prog, set); let was = null;
    for (const [e, b, from, n] of jobs) {
      if (e !== was) { this.put('uBox', e.box); this.put('uTop', e.top); was = e; }
      const l = e.lods[b]; g.bindVertexArray(l.va); g.bindBuffer(g.ARRAY_BUFFER, this.moving); [5, 6, 7].forEach((a, i) => g.vertexAttribPointer(a, 4, g.FLOAT, false, 48, from * 4 + i * 16));
      g.drawElementsInstanced(g.TRIANGLES, l.n, g.UNSIGNED_SHORT, 0, n); this.tris += l.n / 3 * n;
    }
  }
  // Nothing that throws a shadow moves far, so the shadow pictures are drawn only when the sun or moon changes.
  castShadows() {
    const g = this.gl, d = this.head.sun[this.sunLook], boxes = [[-24, -26, -0.6, 27, 22, 24], [-50, -30, -1, 54, 66, 27]]; this.shadow.look = this.sunLook; this.common.uShM = new Float32Array(32);
    g.enable(g.DEPTH_TEST); g.depthMask(true); g.enable(g.POLYGON_OFFSET_FILL); g.polygonOffset(1.6, 3);
    boxes.forEach((b, i) => {
      const V = look(d.map((v) => v * 300), d.map((v) => -v)), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
      for (let k = 0; k < 8; k++) { const p = [b[k & 1 ? 3 : 0], b[k & 2 ? 4 : 1], b[k & 4 ? 5 : 2]]; for (let a = 0; a < 3; a++) { const v = V[a] * p[0] + V[4 + a] * p[1] + V[8 + a] * p[2] + V[12 + a]; lo[a] = Math.min(lo[a], v); hi[a] = Math.max(hi[a], v); } }
      const VP = mul(ortho(lo[0], hi[0], lo[1], hi[1], -hi[2] - 160, -lo[2] + 2), V);
      this.common.uShM.set(mul(new Float32Array([0.5, 0, 0, 0, 0, 0.5, 0, 0, 0, 0, 0.5, 0, 0.5, 0.5, 0.5, 1]), VP), i * 16);
      g.bindFramebuffer(g.FRAMEBUFFER, this.shadow.f[i]); g.viewport(0, 0, this.shadow.n, this.shadow.n); g.clear(g.DEPTH_BUFFER_BIT);
      const P = planes(VP); this.zoom = 1;
      for (const m of [this.solid, this.ground[this.level.ground], ...(i ? [this.far] : [])]) { this.use(this.p.depth, { uVP: VP, uLo: m.lo, uEx: m.ex }); this.pieces(m, P, [0, 0, 0]); }
      this.forest(this.p.depthPlant, P, [2, 4, 6], i ? 0.35 : this.level.soft ? 1.6 : 0.7, { uVP: VP }, 'shadow');
    });
    g.disable(g.POLYGON_OFFSET_FILL);
  }

  // The figure's shadow moves with it, so it has a small shadow picture of its own.
  castOwn() {
    const g = this.gl, d = this.head.sun[this.sunLook], q = this.person, n = this.level.soft ? 640 : 384;
    if (!this.ownSh || this.ownSh.n !== n) {
      if (this.ownSh) { g.deleteTexture(this.ownSh.t.t); g.deleteFramebuffer(this.ownSh.f); }
      const t = this.tex(g.TEXTURE_2D_ARRAY, { TEXTURE_MAG_FILTER: g.LINEAR, TEXTURE_MIN_FILTER: g.LINEAR, TEXTURE_WRAP_S: g.CLAMP_TO_EDGE, TEXTURE_WRAP_T: g.CLAMP_TO_EDGE, TEXTURE_COMPARE_MODE: g.COMPARE_REF_TO_TEXTURE, TEXTURE_COMPARE_FUNC: g.LEQUAL }), f = g.createFramebuffer();
      g.texStorage3D(g.TEXTURE_2D_ARRAY, 1, g.DEPTH_COMPONENT24, n, n, 1); g.bindFramebuffer(g.FRAMEBUFFER, f); g.framebufferTextureLayer(g.FRAMEBUFFER, g.DEPTH_ATTACHMENT, t.t, 0, 0); g.drawBuffers([g.NONE]); g.readBuffer(g.NONE); this.ownSh = { t, f, n };
    }
    this.common.uShO = this.ownSh.t; this.common.uShOM = new Float32Array(16); this.common.uMe = [0, 0, -99, 0]; this.common.uLant = [0, 0, -99, 0]; if (!q || q.show <= 0) return;
    this.common.uMe = [...q.at, q.show]; this.common.uLant = [...q.light, q.shine];
    if (this.sunLook === 2 || this.sunFade <= 0) return;
    const at = [q.at[0], q.at[1], q.at[2] + 0.95], V = look(at.map((v, i) => v + d[i] * 4), d.map((v) => -v)), VP = mul(ortho(-1.35, 1.35, -1.35, 1.35, 1, 46), V);
    this.common.uShOM = mul(new Float32Array([0.5, 0, 0, 0, 0, 0.5, 0, 0, 0, 0, 0.5, 0, 0.5, 0.5, 0.5, 1]), VP);
    g.bindFramebuffer(g.FRAMEBUFFER, this.ownSh.f); g.viewport(0, 0, n, n); g.enable(g.DEPTH_TEST); g.depthFunc(g.LEQUAL); g.depthMask(true); g.clear(g.DEPTH_BUFFER_BIT); g.enable(g.POLYGON_OFFSET_FILL); g.polygonOffset(1.5, 3);
    this.use(this.p.depthPerson, { uVP: VP, uB: q.bones }); g.bindVertexArray(this.body.v); g.drawElements(g.TRIANGLES, this.body.n, this.body.type, 0); g.disable(g.POLYGON_OFFSET_FILL);
  }

  // cam: { eye, dir, up, fov (up and down, radians), sharp: the place tilt-shift keeps sharp, soft: how much of it }
  draw(time, cam) {
    const g = this.gl, com = this.common, h = this.head, w = this.w, L = this.level, H = this.height; this.time = time; this.tris = 0;
    if (g.isContextLost()) return;
    const mixed = (f) => { const a = LOOKS.map(f); return Array.isArray(a[0]) ? a[0].map((_, i) => a[0][i] * w[0] + a[1][i] * w[1] + a[2][i] * w[2]) : a[0] * w[0] + a[1] * w[1] + a[2] * w[2]; };
    if (this.shadow.look !== this.sunLook) this.castShadows();
    this.castOwn(); com.uHole = [0, 0, 0, 0];
    const hz = mixed((l) => l.eye.map((v, i) => mix(v, l.high[i], H))), wind = mixed((l) => l.wind);
    Object.assign(com, { uTime: time, uHaze: [...hz, mix(30, 14, H)], uHazeC: mixed((l) => l.haze), uSunD: h.sun[this.sunLook], uSunC: h.sunc[this.sunLook].map((v) => (this.sunLook === 2 ? 0 : v * this.sunFade)), uW: w, uLamp: [mixed((l) => l.lamp), mixed((l) => l.lamp)], uGlow: mixed((l) => l.glow), uWind: wind, uPush: this.push, uNear: H > 0.5 ? 0 : 0.9 });
    com.uCube = new Float32Array(18); for (let k = 0; k < 6; k++) for (let i = 0; i < 3; i++) com.uCube[k * 3 + i] = h.cube[k][0][i] * w[0] + h.cube[k][1][i] * w[1] + h.cube[k][2][i] * w[2];
    com.uOpen = [0, 1, 2].map((i) => h.open[0][i] * w[0] + h.open[1][i] * w[1] + h.open[2][i] * w[2]);
    g.disable(g.BLEND); g.disable(g.DEPTH_TEST);
    if (w[0] > 0.001) this.quad(this.p.aurora, this.curtain, { uT: time });
    const V = look(cam.eye, cam.dir, cam.up), Pr = perspectiveOf(cam.fov, this.aspect), VP = mul(Pr, V); this.zoom = Math.tan(cam.fov / 2) / REF;
    // mirror image: the same camera looks at a world turned upside down
    const flip = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, -1, 0, 0, 0, 0, 1]), MV = mul(V, flip), wide = Pr.slice(), eye = cam.eye, meye = [eye[0], eye[1], -eye[2]];
    g.enable(g.DEPTH_TEST); g.depthFunc(g.LEQUAL); g.depthMask(true); g.clearColor(0, 0, 0, 1);
    wide[0] /= 1.2; wide[5] /= 1.2; const MVP = mul(wide, MV);          // a little wider, so soft reflections find something past the rim
    const spot = !this.canSeeIce || this.canSeeIce(planes(VP));
    if (spot) {
      g.bindFramebuffer(g.FRAMEBUFFER, this.mir.f); g.viewport(0, 0, this.mir.w, this.mir.h); g.clear(g.COLOR_BUFFER_BIT | g.DEPTH_BUFFER_BIT); com.uEye = meye; com.uClip = 0.02; g.frontFace(g.CW); this.scene(MVP, meye, L.mtree * mix(1, 1.6, H), 'mirror'); g.frontFace(g.CCW);
      g.bindTexture(g.TEXTURE_2D, this.mir.tex.t); g.generateMipmap(g.TEXTURE_2D);
    }
    const to = this.many || this.pic; g.bindFramebuffer(g.FRAMEBUFFER, to.f); g.viewport(0, 0, this.W, this.H); g.clear(g.COLOR_BUFFER_BIT | g.DEPTH_BUFFER_BIT); com.uEye = eye; com.uClip = -50; if (this.person?.show > 0) com.uHole = this.opening(VP, cam); this.scene(VP, eye, L.tree * mix(1, 1.4, H), 'picture', cam);
    if (this.many) { g.bindFramebuffer(g.READ_FRAMEBUFFER, this.many.f); g.bindFramebuffer(g.DRAW_FRAMEBUFFER, this.pic.f); g.blitFramebuffer(0, 0, this.W, this.H, 0, 0, this.W, this.H, g.COLOR_BUFFER_BIT, g.NEAREST); }
    // glow round bright things, then the colours of the finished pictures
    g.disable(g.DEPTH_TEST); g.disable(g.BLEND); const G = this.glow, n = G.length;
    this.quad(this.p.bright, G[0][0], { uIn: this.pic.tex, uTexel: [0.5 / G[0][0].w, 0.5 / G[0][0].h], uOver: mixed((l) => l.over) });
    for (let i = 1; i < n; i++) this.quad(this.p.down, G[i][0], { uIn: G[i - 1][0].tex, uTexel: [1 / G[i - 1][0].w, 1 / G[i - 1][0].h] });
    let last = G[n - 1][0]; for (let i = n - 2; i >= 0; i--) { this.quad(this.p.up, G[i][1], { uIn: last.tex, uAdd: G[i][0].tex, uTexel: [0.5 / last.w, 0.5 / last.h] }); last = G[i][1]; }
    // tilt-shift: an upright sheet through cam.sharp, square to the way the camera looks, stays sharp
    const T = this.tilt * (cam.soft ?? H * H), band = [0, 0, 0, 0], side = Math.min(this.H, this.W * 0.9), most = 0.016 * side;
    if (T > 0.002 && cam.sharp) {
      const d = norm(cam.dir), l = Math.hypot(d[0], d[1]) || 1e-3, far = Math.hypot(...eye.map((v, i) => v - cam.sharp[i])) || 1, h = this.half;
      band[0] = ((eye[0] - cam.sharp[0]) * d[0] + (eye[1] - cam.sharp[1]) * d[1]) / l / far; band[1] = l / far; band[2] = -d[2] * Math.tan(cam.fov / 2) / far; band[3] = T * 0.105 * side;
      this.quad(this.p.half, h, { uIn: this.pic.tex, uBand: band, uMost: most }); g.bindTexture(g.TEXTURE_2D, h.tex.t); g.generateMipmap(g.TEXTURE_2D);
      this.quad(this.p.soft, this.blurred, { uIn: h.tex, uTexel: [0.5 / h.w, 0.5 / h.h], uMost: most });
    }
    this.quad(this.p.final, null, { uIn: this.pic.tex, uBloom: last.tex, uSoft: this.blurred.tex, uBand: band, uMost: most, uAdd: 0.35, uGain: 2 ** mixed((l) => mix(l.gain[1], l.gain[0], H)) });
  }

  // things in front of the figure give way in a round opening about it
  opening(VP, cam) {
    const q = this.person, p = [q.at[0], q.at[1], q.at[2] + 0.95], w = VP[3] * p[0] + VP[7] * p[1] + VP[11] * p[2] + VP[15]; if (w < 3) return [0, 0, 0, 0];
    const x = (VP[0] * p[0] + VP[4] * p[1] + VP[8] * p[2] + VP[12]) / w, y = (VP[1] * p[0] + VP[5] * p[1] + VP[9] * p[2] + VP[13]) / w;
    return [(x * 0.5 + 0.5) * this.W, (y * 0.5 + 0.5) * this.H, mix(1.0, 2.35, q.open) / w * this.H * 0.5 / Math.tan(cam.fov / 2), w];
  }
  scene(VP, eye, k, pass, cam) {
    const g = this.gl, com = this.common, P = planes(VP), main = pass === 'picture', L = this.level, w = this.w, H = this.height; com.uVP = VP;
    this.use(this.lit.solid, { uLo: this.solid.lo, uEx: this.solid.ex }); this.pieces(this.solid, P, eye, main ? 34 * L.tree + 6 : 10, this.zoom);
    this.forest(this.lit.plant, P, eye, k, {}, pass);
    if (this.creatures.length) { this.use(this.lit.beast); for (const c of this.creatures) { const m = this.beasts[c.kind]; this.put('uBox', m.box); this.put('uM', c.m); this.put('uPose', c.pose); g.bindVertexArray(m.v); g.drawElements(g.TRIANGLES, m.n, m.type, 0); } }
    if (this.person?.show > 0) { this.use(this.p.person, { uB: this.person.bones }); g.bindVertexArray(this.body.v); g.drawElements(g.TRIANGLES, this.body.n, this.body.type, 0); }
    const gr = this.ground[main ? L.ground : 1]; this.use(this.lit.ground, { uLo: gr.lo, uEx: gr.ex }); this.pieces(gr, P, eye);
    this.use(this.lit.far, { uLo: this.far.lo, uEx: this.far.ex }); this.pieces(this.far, P, eye);
    if (main) { this.use(this.lit.ice, { uLo: this.ice.lo, uEx: this.ice.ex, uMirror: this.mir.tex, uSize: [this.W, this.H], uShine: LOOKS.reduce((a, l, i) => a + l.shine * w[i], 0) }); g.bindVertexArray(this.ice.v); g.drawElements(g.TRIANGLES, 6, this.ice.type, 0); }
    this.use(this.p.sky, { uInv: invert(VP), uStars: main ? 1 : 0 }); g.bindVertexArray(this.empty); g.drawArrays(g.TRIANGLES, 0, 3);
    // things one can see through
    g.colorMask(true, true, true, false);                     // smoke and snowflakes say nothing about how far away things are
    g.enable(g.BLEND); g.depthMask(false); g.blendFuncSeparate(g.SRC_ALPHA, g.ONE_MINUS_SRC_ALPHA, g.ONE, g.ONE_MINUS_SRC_ALPHA);
    const sm = [0, 1, 2, 3].map((i) => LOOKS.reduce((a, l, j) => a + l.smoke[i] * w[j], 0)); this.use(this.p.smoke, { uCol: sm, uGust: 0.8 + com.uWind * 0.9 }); g.bindVertexArray(this.empty);
    for (const [from, dr, shape] of this.smokes) { this.put('uFrom', from); this.put('uDrift', [...dr, 0]); this.put('uShape', shape); g.drawArrays(g.TRIANGLE_STRIP, 0, 50); }
    if (main) {
      const veil = w[2] * mix(0.62, 0.5, H) + w[0] * 0.05 + w[1] * 0.07;
      this.use(this.p.veil, { uVeil: veil, uCol: [0, 1, 2].map((i) => [0.10, 0.16, 0.20][i] * w[0] + [0.95, 0.80, 0.74][i] * w[1] + [0.50, 0.62, 0.66][i] * w[2]) }); g.bindVertexArray(this.veils.v); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, this.veils.n);
      const big = 1 + H * 2.6, n = Math.round(L.flakes * (w[2] + 0.035 * w[0] + 0.06 * w[1])), S = [26 * big, 26 * big, 15 * big], at = eye.map((v, i) => v + cam.dir[i] * 9 * big), wd = LOOKS.map((_, i) => [[0.5, -0.3, -0.45], [0.35, -0.2, -0.16], [6.4, -3.6, -2.3]][i]);
      this.use(this.p.flake, { uBoxAt: at, uBoxS: S, uWindV: [0, 1, 2].map((i) => (wd[0][i] * w[0] + wd[1][i] * w[1] + wd[2][i] * w[2])), uFl: [0.019 * big * (w[2] + 0.55 * w[0] + 0.40 * w[1]), w[2] + 0.5 * w[0] + 0.7 * w[1], this.H * 0.5 / Math.tan(cam.fov / 2), n], uPix: [this.W / 2, this.H / 2], uTrail: 0.016 * big, uCol: [0, 1, 2].map((i) => [0.20, 0.30, 0.42][i] * w[0] + [2.2, 1.5, 1.0][i] * w[1] + [0.86, 0.94, 1.0][i] * w[2]) });
      g.bindVertexArray(this.flakes.v); g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, Math.min(n, this.flakes.n));
    }
    g.blendFunc(g.ONE, g.ONE); this.use(this.p.spark, { uFrom: com.uFireAt, uDrift: [2.0 + com.uWind * 2, -0.6 - com.uWind, 0], uPt: this.H / Math.tan(cam ? cam.fov / 2 : 0.4) }); g.bindVertexArray(this.empty); g.drawArrays(g.POINTS, 0, 46);
    g.disable(g.BLEND); g.depthMask(true); g.colorMask(true, true, true, true);
  }
}
function perspectiveOf(fov, aspect) { const f = 1 / Math.tan(fov / 2), n = 0.07, o = new Float32Array(16); o[0] = f / aspect; o[5] = f; o[10] = -1.00001; o[11] = -1; o[14] = -2 * n; return o; }
