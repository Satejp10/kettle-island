// Small matrix helpers. Matrices are column by column, as WebGL wants them; the world has z pointing up, in metres.
export const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export const mix = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const norm = (a) => { const l = Math.hypot(...a) || 1; return a.map((v) => v / l); };

export function mul(a, b, o = new Float32Array(16)) {
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
  return o;
}
export function perspective(fovY, aspect, near, far) {
  const f = 1 / Math.tan(fovY / 2), o = new Float32Array(16);
  o[0] = f / aspect; o[5] = f; o[10] = (far + near) / (near - far); o[11] = -1; o[14] = 2 * far * near / (near - far);
  return o;
}
export function ortho(l, r, b, t, n, f) {
  const o = new Float32Array(16);
  o[0] = 2 / (r - l); o[5] = 2 / (t - b); o[10] = -2 / (f - n); o[12] = -(r + l) / (r - l); o[13] = -(t + b) / (t - b); o[14] = -(f + n) / (f - n); o[15] = 1;
  return o;
}
// the camera at eye, looking along dir
export function look(eye, dir, up = [0, 0, 1]) {
  const z = norm(dir.map((v) => -v)), x = norm(cross(up, z)), y = cross(z, x);
  return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, eye), -dot(y, eye), -dot(z, eye), 1]);
}
export function invert(m) {
  const o = new Float32Array(16), [a, b, c, d, e, f, g, h, i, j, k, l, p, q, r, s] = m;
  const A = a * f - b * e, B = a * g - c * e, C = a * h - d * e, D = b * g - c * f, E = b * h - d * f, F = c * h - d * g;
  const G = i * q - j * p, H = i * r - k * p, I = i * s - l * p, J = j * r - k * q, K = j * s - l * q, L = k * s - l * r;
  const t = 1 / (A * L - B * K + C * J + D * I - E * H + F * G);
  o[0] = (f * L - g * K + h * J) * t; o[1] = (c * K - b * L - d * J) * t; o[2] = (q * F - r * E + s * D) * t; o[3] = (k * E - j * F - l * D) * t;
  o[4] = (g * I - e * L - h * H) * t; o[5] = (a * L - c * I + d * H) * t; o[6] = (r * C - p * F - s * B) * t; o[7] = (i * F - k * C + l * B) * t;
  o[8] = (e * K - f * I + h * G) * t; o[9] = (b * I - a * K - d * G) * t; o[10] = (p * E - q * C + s * A) * t; o[11] = (j * C - i * E - l * A) * t;
  o[12] = (f * H - e * J - g * G) * t; o[13] = (a * J - b * H + c * G) * t; o[14] = (q * B - p * D - r * A) * t; o[15] = (i * D - j * B + k * A) * t;
  return o;
}
// six planes of what a camera sees
export function planes(m) {
  const P = [];
  for (let i = 0; i < 6; i++) {
    const s = i & 1 ? -1 : 1, k = i >> 1, p = [m[3] + s * m[k], m[7] + s * m[4 + k], m[11] + s * m[8 + k], m[15] + s * m[12 + k]], l = Math.hypot(p[0], p[1], p[2]);
    P.push(p.map((v) => v / l));
  }
  return P;
}
export const seesBall = (P, x, y, z, r) => { for (const p of P) if (p[0] * x + p[1] * y + p[2] * z + p[3] < -r) return false; return true; };
export const seesBox = (P, b, o) => { for (const p of P) if (p[0] * (p[0] > 0 ? b[o + 3] : b[o]) + p[1] * (p[1] > 0 ? b[o + 4] : b[o + 1]) + p[2] * (p[2] > 0 ? b[o + 5] : b[o + 2]) + p[3] < 0) return false; return true; };
