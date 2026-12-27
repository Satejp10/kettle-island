// All shaders. Metres, z up, the ice lies at z = 0. Brightness is linear until the last step.

const HEAD = /* glsl */`#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler3D;
precision highp sampler2DArray;
precision highp sampler2DArrayShadow;
`;

export const COMMON = HEAD + /* glsl */`
uniform vec3 uEye;                       // where the picture is seen from
uniform float uTime, uClip;              // seconds; nothing below uClip is drawn (for the mirror image)
uniform vec4 uHaze;                      // where haze starts, how dense, at most how much, how high it reaches
uniform vec3 uHazeC;
uniform vec3 uSunD, uSunC;               // towards the sun or moon, and its brightness on white paper
uniform vec3 uW;                         // share of each look: aurora night, first light, storm
uniform vec3 uCube[6];                   // light on something standing free, by direction: +x +y +z -x -y -z
uniform vec3 uOpen;                      // light of the open sky on flat snow far away
uniform vec2 uLamp;                      // strength of window light and of the camp fire
uniform mat4 uShM[2];                    // into the two shadow pictures: the island, the whole bay
uniform sampler2DArrayShadow uSh;
uniform float uShPx;
uniform sampler2DArrayShadow uShO;       // the figure's own shadow, drawn anew for every picture
uniform mat4 uShOM;
uniform vec4 uMe, uLant;                 // the figure's feet and how much of it is there; its lantern and how strong it burns
uniform sampler3D uNoise;                // four soft noises, repeating every 4 units
const vec3 WARM = vec3(1.0, 0.50, 0.19), FIRE = vec3(1.0, 0.36, 0.09), SNOW = vec3(0.80, 0.83, 0.87);

vec4 noise(vec3 p) { return texture(uNoise, p * 0.25); }
float haze(vec3 p) {
  float d = max(distance(p, uEye) - uHaze.x, 0.0), h = exp(-max(p.z, 0.0) / uHaze.w);
  return (1.0 - exp(-d * uHaze.y * (h + 0.35))) * uHaze.z;
}
vec3 octDecode(vec2 e) {
  e = e / 127.0 - 1.0;
  vec3 n = vec3(e, 1.0 - abs(e.x) - abs(e.y));
  float t = max(-n.z, 0.0);
  n.x += n.x >= 0.0 ? -t : t; n.y += n.y >= 0.0 ? -t : t;
  return normalize(n);
}
vec3 around(vec3 n) {                    // free standing light from direction n
  vec3 q = n * n;
  return q.x * (n.x > 0.0 ? uCube[0] : uCube[3]) + q.y * (n.y > 0.0 ? uCube[1] : uCube[4]) + q.z * (n.z > 0.0 ? uCube[2] : uCube[5]);
}
float tap(vec2 u, float l, float z) { return texture(uSh, vec4(u, l, z)); }
float standing(vec3 p, vec3 n) {
  vec3 q = (uShM[0] * vec4(p + n * 0.030, 1.0)).xyz;
  vec3 e = abs(q - 0.5);
  float l = 0.0, k = 1.15, away = 0.0;
  if (max(e.x, max(e.y, e.z)) > 0.492) {
    q = (uShM[1] * vec4(p + n * 0.09, 1.0)).xyz;
    e = abs(q - 0.5);
    if (max(e.x, max(e.y, e.z)) > 0.495) return 1.0;
    l = 1.0; k = 0.8; away = smoothstep(0.36, 0.49, max(e.x, e.y));     // shadows fade out towards the end of the bay
  }
  float r = uShPx * k;
#ifdef SOFT
  float s = tap(q.xy, l, q.z) * 2.0;
  s += tap(q.xy + vec2(r, 0.35 * r), l, q.z) + tap(q.xy + vec2(-r, -0.35 * r), l, q.z) + tap(q.xy + vec2(-0.35 * r, r), l, q.z) + tap(q.xy + vec2(0.35 * r, -r), l, q.z);
  s += tap(q.xy + vec2(2.1 * r, -1.1 * r), l, q.z) + tap(q.xy + vec2(-2.1 * r, 1.1 * r), l, q.z) + tap(q.xy + vec2(1.1 * r, 2.1 * r), l, q.z) + tap(q.xy + vec2(-1.1 * r, -2.1 * r), l, q.z);
  return mix(s * 0.1, 1.0, away);
#else
  return mix((tap(q.xy + vec2(r, 0.4 * r), l, q.z) + tap(q.xy + vec2(-r, -0.4 * r), l, q.z) + tap(q.xy + vec2(-0.4 * r, r), l, q.z) + tap(q.xy + vec2(0.4 * r, -r), l, q.z)) * 0.25, 1.0, away);
#endif
}
float own(vec3 p) {                      // 0 in the figure's shadow
  if (uMe.w < 0.01) return 1.0;
  vec3 q = (uShOM * vec4(p, 1.0)).xyz, e = abs(q - 0.5);
  if (max(e.x, max(e.y, e.z)) > 0.49) return 1.0;
  float r = 1.3 / float(textureSize(uShO, 0).x), s = 0.0;
  s += texture(uShO, vec4(q.xy + vec2(r, 0.4 * r), 0.0, q.z)) + texture(uShO, vec4(q.xy + vec2(-r, -0.4 * r), 0.0, q.z)) + texture(uShO, vec4(q.xy + vec2(-0.4 * r, r), 0.0, q.z)) + texture(uShO, vec4(q.xy + vec2(0.4 * r, -r), 0.0, q.z));
  return mix(1.0, s * 0.25, uMe.w);
}
float shadow(vec3 p, vec3 n) {
  if (uSunC.r + uSunC.b < 0.002) return 0.0;
  return standing(p, n) * own(p + n * 0.02);
}
// the sky sees less of the ground right by the figure's feet
float feet(vec3 p) { vec3 q = p - uMe.xyz; return 1.0 - uMe.w * 0.55 * exp(-dot(q.xy, q.xy) * 5.5) * smoothstep(0.7, 0.0, abs(q.z)); }
// light of the lantern; whoever carries it stands in its way
vec3 lantern(vec3 p, vec3 n) {
  vec3 l = uLant.xyz - p; float d = dot(l, l);
  if (uLant.w < 0.001 || d > 100.0) return vec3(0.0);
  float a = 1.0 - d * 0.01, k = max(dot(n, l) / sqrt(d) * 0.86 + 0.14, 0.0);
  vec2 b = p.xy - uLant.xy, c = uMe.xy - uLant.xy; float t = dot(c, b) / max(dot(b, b), 1e-4);
  if (t > 0.0 && t < 1.0) k *= mix(1.0, smoothstep(0.02, 0.34, length(c - b * t)), 0.70 * smoothstep(1.9, 1.0, p.z - uMe.z) * smoothstep(1.0, 0.75, t));
  return WARM * uLant.w * k * a * a / (d + 0.35);
}
float flick() { return 1.0 + 0.10 * sin(uTime * 9.1) * sin(uTime * 5.3 + 1.0) + 0.07 * sin(uTime * 14.7 + 2.0) + 0.05 * sin(uTime * 3.1); }
float calm() { return 1.0 + 0.012 * sin(uTime * 2.3) * sin(uTime * 1.1); }
`;

// ------------------------------------------------------------------ the noise Blender uses, for skies and cracks
const PERLIN = /* glsl */`
uint rot(uint x, int k) { return (x << k) | (x >> (32 - k)); }
uint hash3(ivec3 p) {
  uint k = 0xdeadbeefu + 25u, a = k + uint(p.x), b = k + uint(p.y), c = k + uint(p.z);
  c ^= b; c -= rot(b, 14); a ^= c; a -= rot(c, 11); b ^= a; b -= rot(a, 25); c ^= b; c -= rot(b, 16); a ^= c; a -= rot(c, 4); b ^= a; b -= rot(a, 14); c ^= b; c -= rot(b, 24);
  return c;
}
float grad(uint h, vec3 p) {
  h &= 15u;
  float u = h < 8u ? p.x : p.y, v = h < 4u ? p.y : (h == 12u || h == 14u ? p.x : p.z);
  return ((h & 1u) != 0u ? -u : u) + ((h & 2u) != 0u ? -v : v);
}
float perlin(vec3 p) {
  ivec3 i = ivec3(floor(p)); vec3 f = fract(p), w = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  #define C(x, y, z) grad(hash3(i + ivec3(x, y, z)), f - vec3(x, y, z))
  return 0.982 * mix(mix(mix(C(0, 0, 0), C(1, 0, 0), w.x), mix(C(0, 1, 0), C(1, 1, 0), w.x), w.y), mix(mix(C(0, 0, 1), C(1, 0, 1), w.x), mix(C(0, 1, 1), C(1, 1, 1), w.x), w.y), w.z);
}
float fbm(vec3 p, int oct, float rough) { float s = 0.0, a = 1.0, m = 0.0; for (int i = 0; i < oct; i++) { s += a * perlin(p); m += a; a *= rough; p *= 2.0; } return 0.5 * s / m + 0.5; }
vec3 bend(vec3 p, float k) { return p + k * vec3(perlin(p + OFF0), perlin(p + OFF1), perlin(p + OFF2)); }
`;
export const perlinWith = (off) => PERLIN.replace(/OFF(\d)/g, (_, i) => `vec3(${off[i].map((v) => v.toFixed(5)).join(',')})`);

export const quadV = HEAD + /* glsl */`
out vec2 vU;
void main() { vec2 p = vec2(gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0); vU = p * 0.5 + 0.5; gl_Position = vec4(p, 0.0, 1.0); }`;

// curtains of the aurora depend on the compass direction alone, so one line of numbers holds them
export const auroraF = (P) => HEAD + P + /* glsl */`
uniform float uT;
in vec2 vU;
out vec4 o;
void main() {
  float a = vU.x * 13.0 - 4.0, e = vU.x * 18.0 - 1.0;
  o = vec4(fbm(vec3(a, 0.0, uT * 0.010) * 1.9, 4, 0.55), fbm(vec3(a * 9.0, 0.0, uT * 0.055), 4, 0.62), fbm(vec3(a * 34.0, 0.0, uT * 0.11), 2, 0.5), fbm(vec3(e, 0.0, uT * 0.012) * 1.7, 3, 0.5));
}`;
export const cloudF = (P) => HEAD + P + /* glsl */`
in vec2 vU;
out vec4 o;
void main() {
  float az = vU.x * 6.6 - 3.3, e = vU.y * 1.65 * 2.9;
  o = vec4(fbm(bend(vec3(az, e, 0.0) * 2.3, 1.1), 6, 0.56), fbm(bend(vec3(az + 0.055, e - 0.10, 0.0) * 2.3, 1.1), 6, 0.56), 0.0, 1.0);
}`;
// distances to the nearest crack in the ice: big ones, fine ones
export const crackF = (P) => HEAD + P + /* glsl */`
uniform vec4 uBox;
in vec2 vU;
out vec4 o;
vec2 h2(ivec2 p) { uint a = hash3(ivec3(p, 7)), b = hash3(ivec3(p, 19)); return vec2(a & 65535u, b & 65535u) / 65535.0; }
float edge(vec2 x) {
  ivec2 n = ivec2(floor(x)), mg = ivec2(0); vec2 f = fract(x), mr = vec2(0.0); float md = 8.0;
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { ivec2 g = ivec2(i, j); vec2 r = vec2(g) + h2(n + g) - f; float d = dot(r, r); if (d < md) { md = d; mr = r; mg = g; } }
  md = 8.0;
  for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) { ivec2 g = mg + ivec2(i, j); vec2 r = vec2(g) + h2(n + g) - f; if (dot(mr - r, mr - r) > 1e-5) md = min(md, dot(0.5 * (mr + r), normalize(r - mr))); }
  return md;
}
void main() {
  vec3 p = vec3(uBox.xy + vU * uBox.zw, 0.0), q = p * 0.16;
  p.xy += 6.5 * vec2(fbm(q, 4, 0.5), fbm(q + 31.7, 4, 0.5));
  float big = edge(p.xy * vec2(1.0, 0.7) * 0.13), fine = edge(p.xy * vec2(0.8, 1.2) * 0.55);
  o = vec4(big / 0.16, fine / 0.10, fbm(vec3(p.xy, 0.0) * 0.11, 4, 0.5), fbm(vec3(p.xy * vec2(1.0, 0.5), 3.0) * 0.45, 5, 0.5));
}`;

// ------------------------------------------------------------------ the shape of the snow
// slopes of the snow and how deep each footprint is, drawn once at the start and again wherever somebody steps
export const slopeF = HEAD + /* glsl */`
uniform highp usampler2D uH;             // snow height, every 10 cm
uniform sampler2D uPress, uMarks;        // how far prints press the snow down; trodden snow
uniform vec4 uBox, uHBox;                // the piece of land drawn (corner, size); corner and spacing of the heights
in vec2 vU;
out vec4 o;
float h(ivec2 i) { return float(texelFetch(uH, clamp(i, ivec2(0), textureSize(uH, 0) - 1), 0).r) / 4096.0; }
vec4 w3(float t) { return vec4((1.0 - t) * (1.0 - t) * (1.0 - t), 4.0 - 6.0 * t * t + 3.0 * t * t * t, 1.0 + 3.0 * t + 3.0 * t * t - 3.0 * t * t * t, t * t * t) / 6.0; }
vec4 d3(float t) { return vec4(-(1.0 - t) * (1.0 - t), 3.0 * t * t - 4.0 * t, 1.0 + 2.0 * t - 3.0 * t * t, t * t) * 0.5; }
void main() {
  vec2 p = uBox.xy + vU * uBox.zw, q = (p - uHBox.xy) / uHBox.z; ivec2 i = ivec2(floor(q)); vec2 f = fract(q);
  vec4 ax = w3(f.x), ay = w3(f.y), bx = d3(f.x), by = d3(f.y); vec2 g = vec2(0.0);
  for (int y = 0; y < 4; y++) for (int x = 0; x < 4; x++) { float v = h(i + ivec2(x - 1, y - 1)); g += v * vec2(bx[x] * ay[y], ax[x] * by[y]); }
  g /= uHBox.z;
#ifdef PRESS
  vec2 e = 1.0 / vec2(textureSize(uPress, 0)), m = e * uBox.zw;
  float l = texture(uPress, vU - vec2(e.x, 0.0)).r, r = texture(uPress, vU + vec2(e.x, 0.0)).r, d = texture(uPress, vU - vec2(0.0, e.y)).r, u = texture(uPress, vU + vec2(0.0, e.y)).r;
  g += vec2(r - l, u - d) / (2.0 * m);
  float dep = clamp(-texture(uPress, vU).r / 0.10, 0.0, 1.0);
#else
  float dep = 0.0;
#endif
  vec2 k = texture(uMarks, (p - uHBox.xy) / (uHBox.z * vec2(textureSize(uH, 0)))).rg;
  o = vec4(g, dep, k.g);
}`;
export const pressV = HEAD + /* glsl */`
in vec4 aA; in vec2 aB;                  // place, direction, length / width, depth
uniform vec4 uBox;
out vec2 vL; flat out vec3 vS;
void main() {
  vec2 c = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.0 - 1.0; float r = aA.w * 0.5 + 0.16; vL = c * r; vS = vec3(aA.w, aB);
  float s = sin(aA.z), k = cos(aA.z); vec2 p = aA.xy + vec2(vL.x * k - vL.y * s, vL.x * s + vL.y * k);
  gl_Position = vec4((p - uBox.xy) / uBox.zw * 2.0 - 1.0, 0.0, 1.0);
}`;
export const pressF = HEAD + /* glsl */`
in vec2 vL; flat in vec3 vS;
out vec4 o;
void main() {
  float u = vL.x / (vS.x * 0.5), v = vL.y / (vS.y * 0.5 * (1.0 + 0.18 * u)), r = sqrt(u * u + v * v);
  o = vec4(-vS.z * (1.0 - smoothstep(0.72, 1.12, r)) + 0.022 * exp(-pow((r - 1.4) / 0.28, 2.0)) * step(r, 2.4), 0.0, 0.0, 0.0);
}`;

// ------------------------------------------------------------------ paint
const PAINT = /* glsl */`
uniform vec4 uPA[34], uPB[34], uPC[34];  // dark colour + frost, light colour + patch size, stretch + roughness
uniform float uGlow;
const int M_SNOW = 25, M_ICICLE = 26, M_GLOW = 27, M_LANTERN = 28, M_FIRE = 29, M_HILL = 30, M_NEEDLE = 31, M_NEEDLESNOW = 32, M_FARSNOW = 33;
vec3 snowPaint(vec3 p) { float a = smoothstep(0.3, 0.7, noise(p * 0.55 * vec3(1.0, 1.7, 1.0)).r); return mix(vec3(0.745, 0.785, 0.845), vec3(0.86, 0.875, 0.895), a); }
vec3 paint(int m, float tint, vec3 p, vec3 n) {
  if (m == M_SNOW || m == M_FARSNOW) return snowPaint(p);
  if (m == M_ICICLE) return vec3(0.62, 0.76, 0.84);
  if (m >= M_HILL) {
    float k = n.z + (noise(p * 0.035).r - 0.5) * 0.55;
    return mix(mix(vec3(0.035, 0.042, 0.060), vec3(0.095, 0.095, 0.110), smoothstep(0.4, 0.6, noise(p * 0.02).g)), vec3(0.74, 0.78, 0.84), smoothstep(0.50, 0.58, k));
  }
  vec4 A = uPA[m], B = uPB[m], C = uPC[m];
  float a = smoothstep(0.33, 0.67, noise(p * B.a * C.xyz).r), k = clamp(tint * 0.62 + a * 0.38, 0.0, 1.0);
  vec3 c = mix(A.rgb, B.rgb, k);
  if (m < 2) {                           // rock: layers, dry brush strokes, pale scratches
    c = mix(c, A.rgb * 0.35, smoothstep(0.50, 0.60, noise(p * vec3(0.35, 0.35, 5.5)).g) * 0.42);
    c = mix(c, A.rgb * 0.55, (1.0 - smoothstep(0.30, 0.72, noise(p * 3.4 * vec3(0.55, 0.55, 2.6)).b)) * 0.55);
#ifdef SOFT
    c = mix(c, B.rgb * 1.7, smoothstep(0.60, 0.70, noise(p * 7.5 * vec3(0.5, 0.5, 1.8)).a) * 0.28);
    { float dd = distance(p, uEye), k1 = smoothstep(22.0, 6.0, dd), k2 = smoothstep(7.0, 1.5, dd); vec4 f1 = noise(p * vec3(9.0, 9.0, 17.0)), f2 = noise(p * 43.0); c *= 1.0 + k1 * (smoothstep(0.42, 0.58, f1.r) - 0.5) * 0.40 + k2 * (f2.g - 0.5) * 0.9; c = mix(c, B.rgb * 1.5, k1 * smoothstep(0.60, 0.66, f1.b) * 0.30); }
#endif
    c = mix(c, B.rgb * 1.35, smoothstep(0.58, 0.70, noise(p * 2.2 * vec3(1.6, 1.6, 0.5)).r) * 0.35);
  }
#ifdef SOFT
  if (m >= 2 && m < 25) { float dd = distance(p, uEye), k2 = smoothstep(9.0, 2.0, dd); if (k2 > 0.0) { vec3 st = m >= 3 && m <= 11 || m == 17 || m == 18 ? vec3(9.0, 9.0, 9.0) : vec3(16.0); c *= 1.0 + k2 * ((noise(p * st).b - 0.5) * 0.55 + (noise(p * 37.0).r - 0.5) * 0.45); } }
#endif
  if (A.a > 0.0) { float f = smoothstep(0.45, 0.95, n.z) * smoothstep(0.30, 0.62, noise(p * 2.6).g); c = mix(c, SNOW, clamp(f * A.a * 1.5, 0.0, 1.0)); }
  return c;
}
vec3 glowing(int m, float t) {
  if (m == M_GLOW) return mix(vec3(1.0, 0.33, 0.07), vec3(1.0, 0.62, 0.24), t) * 5.0 * uGlow * calm();
  if (m == M_LANTERN) return vec3(1.0, 0.55, 0.20) * 9.0 * uGlow * calm();
  if (m == M_FIRE) return mix(vec3(1.0, 0.14, 0.015), vec3(1.0, 0.60, 0.14), t) * 11.0 * uGlow * flick();
  return vec3(0.0);
}
`;

// ------------------------------------------------------------------ what stands between the eye and the figure opens up around it
const GIVE = /* glsl */`
uniform vec4 uHole;                      // where the figure is on the picture (dots), how far around it things in front give way, and how far off it is
float inTheWay(float a, float b) {         // a..b: how much nearer than the figure, in metres, things begin to go and are gone
  if (uHole.z < 1.0) return 0.0;
  float near = uHole.w - 1.0 / gl_FragCoord.w; if (near < a) return 0.0;
  vec2 q = (gl_FragCoord.xy - uHole.xy) / uHole.z; if (q.y < 0.0) q.y *= 1.7;
  return smoothstep(1.0, 0.76, length(q)) * smoothstep(a, b, near);
}
void giveWay(float a, float b) {
  float k = inTheWay(a, b);
  if (k > 0.0 && k > fract(52.9829189 * fract(dot(floor(gl_FragCoord.xy), vec2(0.06711056, 0.00583715))))) discard;
}
`;

// ------------------------------------------------------------------ solid things
export const solidV = COMMON + /* glsl */`
in vec4 aP, aN, aL0, aL1, aL2;
uniform mat4 uVP; uniform vec3 uLo, uEx, uAMax, uFireAt; uniform float uLMax;
out vec3 vW, vN, vA; out vec2 vL;
flat out int vM; flat out float vR;
void main() {
  vW = aP.xyz * uEx + uLo; vN = octDecode(aN.xy); vM = int(aN.z + 0.5); vR = aN.w / 255.0;
  if (vM == 29) {                        // flames lick and lean
    vec3 q = vW - uFireAt; float h = clamp(q.z + 0.35, 0.0, 1.2), s = vR * 20.0;
    q.z += h * (0.28 * sin(uTime * 11.0 + s) + 0.18 * sin(uTime * 17.0 + s * 2.0)); q.xy += h * h * 0.16 * vec2(sin(uTime * 6.0 + s) + 0.5, cos(uTime * 7.3 + s * 1.7)); vW = uFireAt + q;
  }
  vA = aL0.rgb * aL0.rgb * uAMax.x * uW.x + aL1.rgb * aL1.rgb * uAMax.y * uW.y + aL2.rgb * aL2.rgb * uAMax.z * uW.z;
  vL = vec2(aL0.a * aL0.a, aL1.a * aL1.a) * uLMax;
  gl_Position = uVP * vec4(vW, 1.0);
}`;
export const solidF = COMMON + PAINT + GIVE + /* glsl */`
in vec3 vW, vN, vA; in vec2 vL;
flat in int vM; flat in float vR;
out vec4 o;
void main() {
  if (vW.z < uClip) discard;
  giveWay(0.35, 0.9);
  vec3 n = normalize(vN), v = normalize(uEye - vW);
  if (!gl_FrontFacing && vM != M_SNOW) n = -n;
  vec3 c = paint(vM, vR, vW, n);
  vec3 E = (vA + vec3(0.008, 0.011, 0.015)) * feet(vW) + lantern(vW, n) + WARM * vL.x * uLamp.x * calm() + FIRE * vL.y * uLamp.y * flick();
  float nl = max(dot(n, uSunD), 0.0);
  vec3 sun = nl > 0.0 ? uSunC * nl * shadow(vW, n) : vec3(0.0);
  E += sun;
  float rough = vM < 25 ? uPC[vM].a : vM == M_ICICLE ? 0.15 : 0.75, fr = pow(1.0 - max(dot(n, v), 0.0), 5.0);
  vec3 spec = around(reflect(-v, n)) * (0.012 + 0.30 * fr * (1.0 - rough)) + sun * pow(max(dot(n, normalize(uSunD + v)), 0.0), 2.0 / (rough * rough * rough + 0.004)) * 0.10 * (1.0 - rough);
  vec3 col = c * E + spec;
  if (vM >= M_GLOW && vM <= M_FIRE) col = glowing(vM, vR);
  o = vec4(mix(col, uHazeC, haze(vW)), gl_FragCoord.w);
}`;

// ------------------------------------------------------------------ snow on the ground
export const groundV = COMMON + /* glsl */`
in vec4 aP;
uniform mat4 uVP; uniform vec3 uLo, uEx;
out vec3 vW;
void main() { vW = aP.xyz * uEx + uLo; gl_Position = uVP * vec4(vW, 1.0); }`;
export const SHEETS = /* glsl */`
uniform sampler2DArray uGA; uniform sampler2D uGL;           // light on the ground: sky and bounce for each look, lamps and fire
uniform vec4 uGBox; uniform vec3 uAMax; uniform float uLMax;
vec3 groundLight(vec2 p, vec3 n, out vec2 lamp) {
  vec2 u = (p - uGBox.xy) / uGBox.zw, e = min(p - uGBox.xy, uGBox.xy + uGBox.zw - p); float k = smoothstep(0.0, 5.0, min(e.x, e.y));
  vec3 a = vec3(0.0);
  if (uW.x > 0.001) { vec3 c = texture(uGA, vec3(u, 0.0)).rgb; a += c * c * uAMax.x * uW.x; }
  if (uW.y > 0.001) { vec3 c = texture(uGA, vec3(u, 1.0)).rgb; a += c * c * uAMax.y * uW.y; }
  if (uW.z > 0.001) { vec3 c = texture(uGA, vec3(u, 2.0)).rgb; a += c * c * uAMax.z * uW.z; }
  vec2 l = texture(uGL, u).rg; lamp = l * l * uLMax * k;
  return mix(uOpen, a, k);
}
`;
export const groundF = COMMON + PAINT + SHEETS + GIVE + /* glsl */`
uniform sampler2D uFine, uCoarse, uGrain, uMarks;
uniform vec4 uFBox, uCBox;
in vec3 vW;
out vec4 o;
void main() {
  if (vW.z < uClip) discard;
  giveWay(0.35, 0.9);
  vec2 fu = (vW.xy - uFBox.xy) / uFBox.zw, cu = (vW.xy - uCBox.xy) / uCBox.zw;
  vec4 s = texture(uCoarse, cu);
  float ins = smoothstep(0.0, 0.02, min(min(fu.x, fu.y), min(1.0 - fu.x, 1.0 - fu.y)));
  if (ins > 0.0) s = mix(s, texture(uFine, fu), ins);
  vec3 v = uEye - vW; float d = length(v); v /= d;
  // grain and small wind marks
  vec2 r = vec2(vW.x * 0.8628 - vW.y * 0.5055, vW.x * 0.5055 + vW.y * 0.8628) * vec2(1.1, 5.2) * 1.15 / 8.0;
  vec3 g = texture(uGrain, r).rgb; vec2 gs = (g.xy - 0.5) * vec2(1.1, 5.2) * 0.115 * smoothstep(60.0, 8.0, d); gs = vec2(gs.x * 0.8628 + gs.y * 0.5055, -gs.x * 0.5055 + gs.y * 0.8628);
#ifdef SOFT
  vec2 g2 = (texture(uGrain, vW.xy * 0.9).xy - 0.5) * 0.10 * smoothstep(9.0, 1.0, d); gs += g2;
#endif
  vec3 n = normalize(vec3(-s.xy - gs, 1.0));
  float rk = texture(uMarks, cu).r, a = smoothstep(0.3, 0.7, noise(vW * 0.35 * vec3(1.0, 2.2, 1.0)).r);
  vec3 c = mix(vec3(0.735, 0.775, 0.84), vec3(0.86, 0.875, 0.895), a);
  float bare = smoothstep(0.49, 0.53, rk + (noise(vW * 2.2).g - 0.5) * 0.7);
  if (bare > 0.0) c = mix(c, mix(vec3(0.022, 0.026, 0.036), vec3(0.095, 0.098, 0.11), smoothstep(0.35, 0.65, noise(vW * 1.1 * vec3(1.0, 1.0, 2.5)).r)), bare);
  c = mix(c, vec3(0.50, 0.53, 0.60), s.w * 0.30);
  c = mix(c, vec3(0.30, 0.38, 0.52), s.z * 0.60);
  vec2 lamp; vec3 A = groundLight(vW.xy, n, lamp) * (1.0 - 0.35 * s.z);
  A *= 1.0 + 0.55 * dot(n.xy, (uCube[0].g - uCube[3].g) * vec2(1.0, 0.0) + (uCube[1].g - uCube[4].g) * vec2(0.0, 1.0)) / max(uCube[2].g, 0.01);
  vec3 E = A * feet(vW) + lantern(vW, n) + WARM * lamp.x * uLamp.x * calm() + FIRE * lamp.y * uLamp.y * flick();
  float nl = max(dot(n, uSunD), 0.0); vec3 sun = vec3(0.0);
  if (nl > 0.0) sun = uSunC * nl * shadow(vW, vec3(0.0, 0.0, 1.0));
  E += sun;
  vec3 col = c * E;
#ifdef SOFT
  // single crystals catch the light close by
  vec3 q = floor(vW * 90.0); float sp = fract(sin(dot(q, vec3(12.9898, 78.233, 37.719))) * 43758.5453), hv = fract(sp * 57.3 + dot(v, vec3(7.1, 5.3, 9.7)));
  col += (sun * 1.6 + WARM * lamp.x * uLamp.x * 0.5) * step(0.985, sp) * smoothstep(0.90, 1.0, hv) * smoothstep(9.0, 2.0, d) * (1.0 - bare) * 2.2;
#endif
  o = vec4(mix(col, uHazeC, haze(vW)), gl_FragCoord.w);
}`;

// ------------------------------------------------------------------ ice
export const iceF = COMMON + SHEETS + /* glsl */`
#ifdef SOFT
const int TAPS = 11, SHEETS = 4;
#else
const int TAPS = 6, SHEETS = 2;
#endif
uniform sampler2D uCrack, uDeep, uGrain;
uniform sampler2D uMirror;               // the world upside down; its fourth number is 1 / how far away
uniform mat4 uVP;
uniform vec4 uCrBox, uCBox;
uniform vec2 uSize; uniform float uShine;                    // the picture in dots; how much light bare ice gives back seen from right above
in vec3 vW;
out vec4 o;
vec4 cracks(vec2 p) { return texture(uCrack, (p - uCrBox.xy) / uCrBox.zw); }
// A small slope in the ice sends a glance off another way. Where in the mirror image does it end up, t metres on?
vec2 seen(vec3 i, vec2 slope, float t) {
  vec3 r = reflect(i, normalize(vec3(-slope, 1.0)));
  vec4 c = uVP * vec4(vW + vec3(r.xy, -max(r.z, 0.004)) * t, 1.0);
  return c.xy / max(c.w, 0.05) / 2.4 + 0.5;
}
float away(float near, float d) { return d * min(gl_FragCoord.w / max(near, 1e-5) - 1.0, 400.0 / d); }     // metres from the ice to the thing mirrored in it
void main() {
  float S = texture(uDeep, (vW.xy - uCBox.xy) / uCBox.zw).r;
  if (S > 0.25) discard;
  vec3 v = uEye - vW; float d = length(v); v /= d;
  vec4 k = cracks(vW.xy), n2 = noise(vW * 0.3), n3 = noise(vW * 1.1 + 7.0), n4 = noise(vec3(dot(vW.xy, vec2(0.86, -0.51)) * 0.22, dot(vW.xy, vec2(0.51, 0.86)) * 0.80, 0.5));
  // right on a crack the map is too coarse for a thin line; the difference between both sides of it is not
  vec4 kx = abs(cracks(vW.xy + vec2(0.09, 0.0)) - cracks(vW.xy - vec2(0.09, 0.0))), ky = abs(cracks(vW.xy + vec2(0.0, 0.09)) - cracks(vW.xy - vec2(0.0, 0.09)));
  k.rg = mix(max(kx.rg, ky.rg) * 0.5, k.rg, smoothstep(vec2(0.030, 0.20), vec2(0.055, 0.37), k.rg));
  vec3 g1 = texture(uGrain, vW.xy * vec2(0.16, 0.30)).rgb - 0.5, g2 = texture(uGrain, vW.yx * vec2(1.1, 0.8)).rgb - 0.5;
  // clear black ice, dull patches where slush froze on, and dry snow the wind left lying
  float frost = smoothstep(0.44, 0.66, k.a + (n3.r - 0.5) * 0.45 + g1.z * 0.12);
  float dust = smoothstep(0.44, 0.62, smoothstep(-0.12, 0.02, S) * 0.75 + smoothstep(0.36, 0.70, n4.r) * 0.55 + (n3.g - 0.5) * 0.35 + g1.z * 0.30 + g2.z * 0.25);
  // looking into it: dark water below, cracks standing in the ice like pale sheets
  vec3 c = mix(vec3(0.004, 0.017, 0.026), vec3(0.020, 0.066, 0.084), smoothstep(0.30, 0.72, k.b));
  vec3 into = refract(-v, vec3(0.0, 0.0, 1.0), 0.763);
  vec2 dot_ = fwidth(vW.xy); float px = max(dot_.x, dot_.y), big = k.r * 0.16, fine = k.g * 0.10, sheet = 0.0;      // px: how much ice one dot covers. No line gets thinner than that, it gets fainter
  for (int j = 1; j <= SHEETS; j++) { float z = float(j) * 0.34 / float(SHEETS); sheet += (1.0 - smoothstep(0.0, 0.014 + z * 0.05 + px * 0.06, cracks(vW.xy - into.xy / into.z * z).r * 0.16)) * (1.0 - z * 2.2); }
  sheet *= 4.0 / float(SHEETS);
  float line = (1.0 - smoothstep(0.0010, 0.0045 + px * 0.10, big)) / (1.0 + px * 4.0) * smoothstep(-0.30, 0.25, g2.z + g1.z + n3.b - 0.35), hair = (1.0 - smoothstep(0.002, 0.008 + px * 0.55, fine)) / (1.0 + px * 16.0) * smoothstep(0.44, 0.60, n2.g);
  c = mix(c, vec3(0.20, 0.31, 0.36), frost * (0.34 + 0.25 * g2.z));
  c = mix(c, vec3(0.24, 0.46, 0.53), min(sheet * 0.34 * (0.55 + 0.9 * n2.b), 0.75)); c = mix(c, vec3(0.30, 0.43, 0.48), (1.0 - smoothstep(0.0, 0.13, big)) * 0.10);
  c = mix(c, vec3(0.50, 0.62, 0.67), hair * 0.38); c = mix(c, vec3(0.72, 0.80, 0.84), line * 0.75); c = mix(c, SNOW * (0.92 + 0.14 * n3.g), dust);
  vec2 lamp; vec3 E = groundLight(vW.xy, vec3(0.0, 0.0, 1.0), lamp), sun = uSunC * shadow(vW, vec3(0.0, 0.0, 1.0));
  E = E * feet(vW) + lantern(vW, vec3(0.0, 0.0, 1.0)) + WARM * lamp.x * uLamp.x + FIRE * lamp.y * uLamp.y * flick() + sun * max(uSunD.z, 0.0);
  // Its skin: gentle hollows, crystal grain, and roughness too fine to see. Grain too far off to be seen counts as roughness.
  float close = smoothstep(26.0, 3.0, d), rough = mix(0.016, 0.080, max(frost, max(line, hair * 0.6))) + (1.0 - close) * 0.012;
  vec2 s = (noise(vW * 0.55).rg - 0.5) * 0.040 + g1.xy * 0.034 * smoothstep(45.0, 8.0, d) + g2.xy * 0.055 * close, h = -v.xy / max(length(v.xy), 1e-4);
  // The mirror image was drawn with the same camera, so each dot finds its own at the same place. First: how far away is what is mirrored here?
  vec2 u = (gl_FragCoord.xy / uSize - 0.5) / 1.2 + 0.5, size = vec2(textureSize(uMirror, 0));
  float t = away(textureLod(uMirror, u, 2.0).a, d);
  vec2 a = seen(-v, s, t), up = seen(-v, s + h * rough, t) - a; float lod = log2(max(length(up * size), 1.0));
  t = away((textureLod(uMirror, a, lod).a + textureLod(uMirror, a + up, lod).a + textureLod(uMirror, a - up * 0.5, lod).a) / 3.0, d);
  // Then gather light from all the ways the grain can send the glance. Seen from low down that is a tall, thin streak, longer the farther away the thing is.
  a = seen(-v, s, t); up = seen(-v, s + h * rough, t) - a; vec2 side = seen(-v, s + vec2(h.y, -h.x) * rough, t) - a;
  float lo = -min(1.9, 0.45 * v.z / rough), hi = 1.9, step_ = (hi - lo) / float(TAPS), sum = 0.0; vec3 back = vec3(0.0);
  lod = log2(max(max(length(up * size) * step_, length(side * size) * 0.9) * 1.1, 1.5));
  for (int j = 0; j < TAPS; j++) { float x = lo + (float(j) + 0.5) * step_, w = exp(-0.5 * x * x); back += textureLod(uMirror, a + up * x + side * ((j & 1) == 0 ? 0.6 : -0.6), lod).rgb * w; sum += w; }
  back /= sum;
  // Looking down, ice gives back almost nothing and one sees into it. Looking far across, it gives back nearly everything.
  float slant = clamp(dot(normalize(vec3(-s, 1.0)), v), 0.0, 1.0) + rough * 0.5, bare = (1.0 - dust * 0.94) * (1.0 - 0.35 * frost) * (1.0 - 0.6 * line);
  float F = (uShine + (1.0 - uShine) * pow(max(1.0 - slant, 0.0), 4.0)) * bare;
  vec3 col = c * E * (1.0 - F) + back * F;
  // sun or moon on the grain
  vec3 H = normalize(uSunD + v); vec2 q = -H.xy / max(H.z, 0.05) - s; float r2 = 2.0 * (rough * rough + 0.00012);
  col += sun * bare * (0.02 + 0.98 * pow(1.0 - max(dot(v, H), 0.0), 5.0)) * min(exp(-dot(q, q) / r2) / r2 / (10.0 * max(v.z, 0.12)), 12.0);
  o = vec4(mix(col, uHazeC, haze(vW)), gl_FragCoord.w);
}`;

// ------------------------------------------------------------------ far country
export const farV = COMMON + /* glsl */`
in vec4 aP, aN;
uniform mat4 uVP; uniform vec3 uLo, uEx;
out vec3 vW, vN; flat out int vM;
void main() { vW = aP.xyz * uEx + uLo; vN = octDecode(aN.xy); vM = int(aN.z + 0.5); gl_Position = uVP * vec4(vW, 1.0); }`;
export const farF = COMMON + PAINT + /* glsl */`
in vec3 vW, vN; flat in int vM;
out vec4 o;
void main() {
  if (vW.z < uClip) discard;
  vec3 n = normalize(vN), c = paint(vM, 0.5, vW, n), E = mix(around(n) * 1.35, uOpen, vM == M_FARSNOW ? n.z * n.z : 0.4);
  float nl = max(dot(n, uSunD), 0.0); if (nl > 0.0) E += uSunC * nl * shadow(vW, n);
  o = vec4(mix(c * E, uHazeC, haze(vW)), gl_FragCoord.w);
}`;

// ------------------------------------------------------------------ trees, brush, grass: many copies of a few shapes
export const plantV = COMMON + /* glsl */`
in vec4 aP, aN, iA, iB, iC;
uniform mat4 uVP; uniform vec4 uBox; uniform float uTop, uWind;
uniform sampler3D uAirA, uAirB; uniform vec3 uAirLo, uAirDim; uniform float uLMax;
uniform vec4 uPush;                      // somebody walking by bends the grass
out vec3 vW, vN, vA, vL; flat out int vM; flat out vec2 vR; out float vO;
void main() {
  vec4 p = vec4(aP.xyz * uBox.w + uBox.xyz, 1.0); vec3 n0 = octDecode(aN.xy);
  vW = vec3(dot(iA, p), dot(iB, p), dot(iC, p)); vN = normalize(vec3(dot(iA.xyz, n0), dot(iB.xyz, n0), dot(iC.xyz, n0)));
  float h = p.z / max(uTop, 0.5), id = fract(iA.w * 0.713 + iB.w * 1.37), g = 0.6 + 0.4 * sin(uTime * 0.5 + iA.w * 0.10 - iB.w * 0.07);
  vec2 sway = vec2(0.86, -0.5) * (g * 0.8 + 0.35 * sin(uTime * (1.3 + id) + id * 40.0)) + vec2(0.5, 0.86) * 0.25 * sin(uTime * (1.7 + id) + id * 90.0);
  vW.xy += sway * uWind * h * h * (uTop > 2.5 ? 0.16 : 0.10);
  if (uTop > 2.5) vW += uWind * 0.018 * sin(uTime * 4.0 + aP.xyz * 40.0 + id * 9.0) * step(0.1, h);
  else { vec2 q = vW.xy - uPush.xy; float r = length(q); vW.xy += q / max(r, 0.05) * 0.30 * h * smoothstep(0.75, 0.0, r) * step(abs(vW.z - uPush.z), 1.6); }
  vM = int(aN.z + 0.5); vR = vec2(aN.w / 255.0, id); vO = aP.w * aP.w;
  vec3 c = (vW - uAirLo + 0.5) / uAirDim, e = abs(c - 0.5); float out_ = smoothstep(0.47, 0.5, max(e.x, max(e.y, e.z)));
  vec4 a = mix(texture(uAirA, c), vec4(0.0, 0.0, 0.88, 0.0), out_); a.xyz *= a.xyz;
  vec3 dir = texture(uAirB, c).xyz * 2.0 - 1.0; float dl = length(dir);
  float f = mix(0.35, clamp(dot(vN, dir / max(dl, 0.01)) * 0.7 + 0.3, 0.05, 1.0), min(dl * 1.2, 1.0));
  vL = vec3(a.xy * uLMax * f, a.z);
  vA = around(vN) * mix(0.55, 1.25, a.z) * mix(0.25, 1.0, vO);
  gl_Position = uVP * vec4(vW, 1.0);
}`;
export const plantF = COMMON + PAINT + GIVE + /* glsl */`
in vec3 vW, vN, vA, vL; flat in int vM; flat in vec2 vR; in float vO;
uniform float uNear;
out vec4 o;
void main() {
  if (vW.z < uClip) discard;
  float d = distance(vW, uEye);
  if (d < uNear && fract(dot(floor(gl_FragCoord.xy), vec2(0.754877, 0.569840))) > smoothstep(uNear * 0.35, uNear, d)) discard;   // twigs right before the eye melt away
  giveWay(0.12, 0.5);
  vec3 n = normalize(vN), c;
  if (!gl_FrontFacing) n = -n;
  if (vM == M_NEEDLE) c = mix(mix(vec3(0.016, 0.030, 0.034), vec3(0.030, 0.046, 0.042), vR.y), mix(vec3(0.050, 0.085, 0.090), vec3(0.080, 0.110, 0.098), vR.y), vR.x);
  else if (vM == M_NEEDLESNOW) c = gl_FrontFacing ? mix(mix(vec3(0.44, 0.53, 0.60), vec3(0.60, 0.66, 0.71), vR.y), mix(vec3(0.74, 0.79, 0.84), vec3(0.84, 0.86, 0.885), vR.y), vR.x) : vec3(0.05, 0.08, 0.085);
  else c = paint(vM, vR.x, vW, n);
  vec3 E = vA + lantern(vW, n) + WARM * vL.x * uLamp.x * calm() + FIRE * vL.y * uLamp.y * flick();
  float nl = dot(n, uSunD); nl = max(nl, 0.0);
  if (nl > 0.0) E += uSunC * nl * shadow(vW, n);
  o = vec4(mix(c * E, uHazeC, haze(vW)), gl_FragCoord.w);
}`;

// ------------------------------------------------------------------ shadow pictures
export const depthV = (kind) => HEAD + (kind === 'plant' ? /* glsl */`
in vec4 aP, iA, iB, iC; uniform mat4 uVP; uniform vec4 uBox;
void main() { vec4 p = vec4(aP.xyz * uBox.w + uBox.xyz, 1.0); gl_Position = uVP * vec4(dot(iA, p), dot(iB, p), dot(iC, p), 1.0); }` : /* glsl */`
in vec4 aP; uniform mat4 uVP; uniform vec3 uLo, uEx;
void main() { gl_Position = uVP * vec4(aP.xyz * uEx + uLo, 1.0); }`);
export const depthF = HEAD + 'void main() {}';

// ------------------------------------------------------------------ sky
export const skyV = HEAD + /* glsl */`
uniform mat4 uInv; out vec3 vD;
void main() { vec2 p = vec2(gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0); vec4 a = uInv * vec4(p, 1.0, 1.0), b = uInv * vec4(p, -1.0, 1.0); vD = a.xyz / a.w - b.xyz / b.w; gl_Position = vec4(p, 1.0, 1.0); }`;
export const skyF = COMMON + /* glsl */`
uniform sampler2D uCurtain, uCloud; uniform float uStars;     // stars and the discs of sun and moon: 1 in the sky, 0 in the mirror image
in vec3 vD;
out vec4 o;
float ss(float a, float b, float x) { return smoothstep(a, b, x); }
vec3 curtain(float az, float el, float foot0, float amp, float pw, float seed, float tall, float gate) {
  float a = az + seed, fold = texture(uCurtain, vec2((a + 4.0) / 13.0, 0.5)).r, q = el - (foot0 + fold * amp), h = q / tall;
  vec4 r = texture(uCurtain, vec2((a + el * 0.16 + 4.0) / 13.0, 0.5));
  float rays = (0.12 + ss(0.36, 0.70, r.g) * 1.12) * (0.55 + r.b * 0.9), env = max(texture(uCurtain, vec2((az + seed * 2.0 + 3.0 + 1.0) / 18.0, 0.5)).a * 3.6 - gate, 0.0);
  vec3 c = mix(vec3(0.09, 1.0, 0.40), vec3(0.07, 0.62, 0.66), ss(0.10, 0.62, h)); c = mix(c, vec3(0.46, 0.18, 0.92), ss(0.45, 1.35, h));
  return c * ss(-0.012, 0.055, q) * exp(-2.3 * max(h, 0.0)) * rays * env * pw;
}
vec3 ramp4(float z, vec3 a, vec3 b, vec3 c, vec3 d, vec3 e, vec3 s) { vec3 r = mix(a, b, clamp(z / s.x, 0.0, 1.0)); r = mix(r, c, clamp((z - s.x) / (s.y - s.x), 0.0, 1.0)); r = mix(r, d, clamp((z - s.y) / (s.z - s.y), 0.0, 1.0)); return mix(r, e, clamp((z - s.z) / (1.0 - s.z), 0.0, 1.0)); }
void main() {
  vec3 d = normalize(vD), c = vec3(0.0); float z = max(d.z, 0.0), az = atan(d.x, d.y), el = asin(clamp(d.z, -1.0, 1.0));
  if (uW.x > 0.001) {
    vec3 s = mix(mix(vec3(0.016, 0.036, 0.085), vec3(0.012, 0.024, 0.072), min(z / 0.3, 1.0)), vec3(0.007, 0.013, 0.045), clamp((z - 0.3) / 0.7, 0.0, 1.0)) * 0.80;
    s += curtain(az, el, -0.06, 0.64, 0.95, 0.0, 0.36, 1.0) + curtain(az, el, 0.34, 0.60, 0.75, 5.0, 0.42, 1.2) + vec3(0.10, 0.85, 0.48) * exp(-4.2 * max(el, 0.0)) * 0.085;
    if (uStars > 0.0) {
      vec3 g = d * 95.0, i = floor(g), f = fract(g) - 0.5; vec3 h = fract(sin(vec3(dot(i, vec3(127.1, 311.7, 74.7)), dot(i, vec3(269.5, 183.3, 246.1)), dot(i, vec3(113.5, 271.9, 124.6)))) * 43758.5453);
      float t = fract(h.x * 91.7 + h.y * 13.1), k = length(f - (h - 0.5) * 0.7); s += vec3(0.80, 0.90, 1.0) * (1.0 - ss(0.02, 0.10, k)) * pow(t, 7.0) * 3.2 * ss(0.02, 0.2, el) * uStars * (0.8 + 0.2 * sin(uTime * (1.0 + 2.0 * h.z) + t * 60.0));
    }
    vec3 md = vec3(-0.7320, 0.3892, 0.5592); float a = acos(clamp(dot(d, md), -1.0, 1.0)); vec3 mx = normalize(cross(md, vec3(0.0, 0.0, 1.0))), my = cross(mx, md); vec2 mp = vec2(dot(d, mx), dot(d, my)) / 0.030;
    s += vec3(0.46, 0.62, 1.0) * (0.10 * exp(-a * 9.0)); s = mix(s, vec3(0.92, 0.97, 1.05) * (1.30 - 0.75 * ss(0.44, 0.62, noise(vec3(mp * 0.9, 2.0)).r)), ss(0.0312, 0.0292, a) * uStars);
    c += s * uW.x;
  }
  if (uW.y > 0.001) {
    vec3 sd = vec3(0.9543, -0.1341, 0.2672); float g = dot(d, sd) * 0.5 + 0.5;
    vec3 s = ramp4(z, vec3(0.95, 0.56, 0.34), vec3(0.86, 0.55, 0.40), vec3(0.50, 0.47, 0.56), vec3(0.20, 0.32, 0.52), vec3(0.09, 0.18, 0.38), vec3(0.09, 0.24, 0.48));
    s = mix(s, vec3(1.25, 0.66, 0.30), min(pow(g, 5.0) * 0.85, 1.0));
    float x = az + uTime * 0.0011; x = x > 3.1416 ? x - 6.2832 : x; vec2 b = texture(uCloud, vec2((x + 3.3) / 6.6, max(el, 0.0) / 1.65)).rg; float w = ss(2.95, 3.14, abs(x));
    if (w > 0.0) b = mix(b, texture(uCloud, vec2(((x > 0.0 ? x - 6.2832 : x + 6.2832) + 3.3) / 6.6, max(el, 0.0) / 1.65)).rg, w * 0.5);
    float cov = ss(0.50, 0.575, b.r) * ss(0.03, 0.16, el), ed = ss(-0.012, 0.045, b.r - b.g);
    vec3 cl = mix(vec3(0.36, 0.29, 0.37), vec3(1.18, 0.70, 0.44), ed); cl = mix(cl, vec3(0.30, 0.27, 0.38), ss(0.60, 0.74, b.r));
    float a = acos(clamp(dot(d, sd), -1.0, 1.0)); s = mix(s, cl, cov * 0.92 * (1.0 - 0.6 * exp(-a * 14.0))); s += vec3(1.0, 0.62, 0.30) * (exp(-a * 11.0) * 1.1 + 14.0 * uStars * ss(0.030, 0.022, a));
    c += s * 0.98 * uW.y;
  }
  if (uW.z > 0.001) { float m = noise(vec3(az * 1.6 - uTime * 0.02, el * 3.2, uTime * 0.012)).r; c += vec3(0.205, 0.325, 0.370) * mix(0.93, 1.12, ss(0.3, 0.7, m)) * uW.z; }
  o = vec4(c, 0.0);
}`;

// ------------------------------------------------------------------ smoke, blown snow, flakes, sparks
export const smokeV = COMMON + /* glsl */`
uniform mat4 uVP; uniform vec3 uFrom, uDrift; uniform vec3 uShape; uniform float uGust;      // rise, first and last radius
out vec2 vQ; out vec3 vW;
void main() {
  float t = float(gl_VertexID >> 1) / 24.0, s = (gl_VertexID & 1) == 0 ? -1.0 : 1.0;
  vec3 d = uDrift * uGust, c = uFrom + vec3(d.xy * pow(t, 1.35 - 0.35 * smoothstep(1.0, 2.6, uGust)), uShape.x * pow(t, 0.75) / (0.4 + 0.6 * uGust));
  c.xy += t * t * vec2(sin(uTime * 0.5 + t * 5.0), cos(uTime * 0.4 + t * 6.0)) * 0.35;
  float e = 0.02; vec3 c2 = uFrom + vec3(d.xy * pow(t + e, 1.35 - 0.35 * smoothstep(1.0, 2.6, uGust)), uShape.x * pow(t + e, 0.75) / (0.4 + 0.6 * uGust));
  vec3 side = normalize(cross(c2 - c, uEye - c)); float r = mix(uShape.y, uShape.z, pow(t, 0.8)) * 1.35;
  vW = c + side * s * r; vQ = vec2(s, t); gl_Position = uVP * vec4(vW, 1.0);
}`;
export const smokeF = COMMON + GIVE + /* glsl */`
in vec2 vQ; in vec3 vW; uniform vec4 uCol; uniform vec3 uShape; out vec4 o;
void main() {
  if (vW.z < uClip) discard;
  float t = vQ.y, len = uShape.x * 1.3; vec3 q = vec3(vQ.x * mix(0.35, 0.9, t), t * len - uTime * 0.9, uTime * 0.10);
  float n = noise(q * 1.1).r * 0.65 + noise(q * 2.7 + 5.0).g * 0.35, body = pow(max(1.0 - vQ.x * vQ.x, 0.0), 1.4);
  float a = body * pow(1.0 - t, 1.3) * min(1.0, t * 9.0 + 0.3) * (smoothstep(0.34, 0.60, n + 0.12 * (1.0 - t)) * 1.15 + 0.12) * uCol.a * 1.9 * (1.0 - 0.85 * inTheWay(0.5, 1.4));
  o = vec4(mix(uCol.rgb, uHazeC, haze(vW)), clamp(a, 0.0, 0.9));
}`;
export const veilV = COMMON + /* glsl */`
in vec4 aA, aB;                          // place, length; height, seed
uniform mat4 uVP; uniform vec3 uCam; uniform float uVeil;
out vec2 vQ; out vec3 vW; out float vS, vF;
void main() {
  vec2 c = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.0 - 1.0; vec3 w = vec3(0.8645, -0.5026, 0.0); float life = fract(uTime * (0.045 + 0.03 * fract(aB.y * 7.7)) + aB.y);
  vec3 p = aA.xyz + w * (life - 0.5) * 16.0; vF = sin(life * 3.1416); vS = aB.y;
  vec3 v = normalize(uEye - p), up = normalize(vec3(0.0, 0.0, 1.0) + v * 0.0001), side = normalize(w - v * dot(w, v) * 0.7);
  vec3 hi = normalize(mix(up, normalize(cross(v, side)) * sign(cross(v, side).z + 0.001), clamp(abs(v.z) * 1.6, 0.0, 1.0)));
  vW = p + side * c.x * aA.w + hi * c.y * aB.x; vQ = c; gl_Position = uVP * vec4(vW, 1.0);
}`;
export const veilF = COMMON + /* glsl */`
in vec2 vQ; in vec3 vW; in float vS, vF; uniform float uVeil; uniform vec3 uCol; out vec4 o;
void main() {
  if (vW.z < max(uClip, -0.05)) discard;
  float r = dot(vQ * vec2(1.0, 1.0), vQ), n = noise(vec3(vQ.x * 1.7 - uTime * 0.55 + vS * 9.0, vQ.y * 0.9, vS * 5.0 + uTime * 0.12)).r;
  float a = pow(max(1.0 - r, 0.0), 1.6) * smoothstep(0.34, 0.66, n) * vF * uVeil * smoothstep(5.0, 17.0, distance(vW, uEye)) * smoothstep(-0.05, 0.25, vW.z);
  o = vec4(mix(uCol, uHazeC, haze(vW) * 0.7), a);
}`;
export const flakeV = COMMON + /* glsl */`
in vec4 aA; in vec2 aB;                  // place in the box, size; speed, brightness
uniform mat4 uVP; uniform vec3 uBoxAt, uBoxS, uWindV; uniform vec4 uFl; uniform vec2 uPix; uniform float uTrail;      // size, brightness, glitter, share shown
out vec2 vQ; out float vAl;
void main() {
  vec2 c = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.0 - 1.0; float g = sin(uTime * 0.7 + aA.x * 5.0) * 0.5 + 0.5;
  vec3 vel = uWindV * (0.7 + 0.6 * aB.x) * vec3(1.0, 1.0, 1.0 + 0.5 * g), p = aA.xyz * uBoxS + vel * uTime; p.xy += 0.25 * vec2(sin(uTime * 1.3 + aA.z * 40.0), cos(uTime * 1.1 + aA.x * 50.0)) * min(1.0, 3.0 / (1.0 + length(uWindV)));
  p = uBoxAt + mod(p - uBoxAt + uBoxS * 0.5, uBoxS) - uBoxS * 0.5;
  vec4 a = uVP * vec4(p, 1.0), b = uVP * vec4(p - vel * uTrail, 1.0); float r = uFl.x * aA.w;
  if (a.w < 0.12 || b.w < 0.05 || float(gl_InstanceID) > uFl.w) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); vAl = 0.0; vQ = c; return; }
  vec2 sa = a.xy / a.w * uPix, sb = b.xy / b.w * uPix, d = sa - sb; float l = length(d); d = l > 0.01 ? d / l : vec2(1.0, 0.0);
  float px = r * uPix.y * uBoxAt.z * 0.0 + r * uFl.z / a.w, q = max(px, 0.75), L = min(l * 0.5, q * 3.2) + q;
  vec2 s = (sa + sb) * 0.5 + d * c.x * L + vec2(-d.y, d.x) * c.y * q;
  vec3 e = abs(p - uBoxAt) / (uBoxS * 0.5); float ed = 1.0 - smoothstep(0.75, 1.0, max(e.x, max(e.y, e.z)));
  vAl = aB.y * uFl.y * min(px / q, 1.0) * ed * smoothstep(0.3, 1.6, a.w) * (px > 9.0 ? 9.0 / px : 1.0); vQ = c;
  gl_Position = vec4(s / uPix * a.w, a.z, a.w);
}`;
export const flakeF = HEAD + /* glsl */`
in vec2 vQ; in float vAl; uniform vec3 uCol; out vec4 o;
void main() { float r = dot(vQ, vQ); if (r > 1.0) discard; o = vec4(uCol, vAl * (1.0 - r)); }`;
export const sparkV = COMMON + /* glsl */`
uniform mat4 uVP; uniform vec3 uFrom, uDrift; uniform float uPt; out float vAl;
void main() {
  float i = float(gl_VertexID), a = fract(sin(i * 12.9898) * 43758.5), b = fract(sin(i * 78.233) * 24634.6), t = fract(uTime * (0.22 + 0.2 * a) + b);
  vec3 p = uFrom + vec3(uDrift.xy * t * t * 1.4, t * (1.6 + 1.6 * b)) + 0.28 * vec3(sin(i * 3.1 + uTime * 2.0 * a) * (0.4 + t * 2.0), cos(i * 5.7 + uTime * 1.7) * (0.4 + t * 2.0), 0.0);
  gl_Position = uVP * vec4(p, 1.0); vAl = (1.0 - t) * step(0.25, a) * step(uClip, p.z); gl_PointSize = clamp(uPt * 0.022 / gl_Position.w, 1.0, 6.0);
}`;
export const sparkF = HEAD + /* glsl */`
in float vAl; out vec4 o;
void main() { float r = length(gl_PointCoord - 0.5) * 2.0; o = vec4(vec3(1.0, 0.36, 0.08) * 7.0 * vAl * smoothstep(1.0, 0.2, r), 0.0); }`;

// ------------------------------------------------------------------ living things: crows, the wolf, the walker
export const beastV = COMMON + /* glsl */`
in vec4 aP, aN; uniform mat4 uVP, uM; uniform vec4 uBox; uniform vec4 uPose;       // kind, step, swing, head
out vec3 vW, vN, vA, vL; flat out int vM; flat out vec2 vR; out float vO;
vec2 turn(vec2 p, float a) { float s = sin(a), c = cos(a); return vec2(p.x * c - p.y * s, p.x * s + p.y * c); }
void main() {
  vec3 p = aP.xyz * uBox.w + uBox.xyz, n = octDecode(aN.xy);
  if (uPose.x < 0.5) { float w = smoothstep(0.03, 0.62, abs(p.y)); float a = uPose.y * w * sign(p.y); p.yz = turn(p.yz - vec2(0.0, 0.03), a) + vec2(0.0, 0.03); n.yz = turn(n.yz, a); }
  else if (uPose.x < 1.5) {              // four legs trot in pairs, the body bobs, the head turns
    float front = step(0.0, p.x), side = sign(p.y), hip = 0.60, leg = smoothstep(hip + 0.06, hip - 0.10, p.z) * step(-0.72, p.x) * step(p.x, 0.62) * step(0.03, abs(p.y));
    float ph = uPose.y + (front * 2.0 - 1.0) * side * 1.5708; float a = sin(ph) * uPose.z * leg; vec2 c = vec2(front > 0.5 ? 0.32 : -0.46, hip); p.xz = turn(p.xz - c, a) + c; p.z += max(cos(ph), 0.0) * uPose.z * 0.10 * leg;
    float hd = smoothstep(0.42, 0.72, p.x); p.xy = turn(p.xy - vec2(0.45, 0.0), uPose.w * hd) + vec2(0.45, 0.0); p.z += abs(sin(uPose.y)) * uPose.z * 0.05 + 0.004 * sin(uTime * 2.2) * step(0.5, p.z);
  } else {                               // two legs, two arms
    float s = sign(p.x), leg = smoothstep(0.86, 0.72, p.z) * step(0.02, abs(p.x)), arm = smoothstep(0.24, 0.30, abs(p.x)) * step(0.72, p.z), a = sin(uPose.y) * uPose.z * s;
    p.yz = mix(p.yz, turn(p.yz - vec2(0.0, 0.84), a) + vec2(0.0, 0.84), leg); p.yz = mix(p.yz, turn(p.yz - vec2(0.0, 1.36), -a * 0.8) + vec2(0.0, 1.36), arm * step(s, 0.0)); p.z += abs(sin(uPose.y)) * uPose.z * 0.05;
  }
  vW = (uM * vec4(p, 1.0)).xyz; vN = normalize(mat3(uM) * n); vM = int(aN.z + 0.5); vR = vec2(aN.w / 255.0, 0.5); vO = 1.0;
  vA = around(vN) * 1.1 * mix(0.5, 1.0, aP.w * aP.w); vL = vec3(0.0, 0.0, 1.0); gl_Position = uVP * vec4(vW, 1.0);
}`;

// ------------------------------------------------------------------ the figure: every corner follows one or two bones
export const personV = (kind) => (kind === 'depth' ? HEAD : COMMON) + /* glsl */`
in vec4 aP, aN, aL0, aL1;                // place, way it faces, colour and glow, two bones with their shares
uniform mat4 uVP, uB[17];
` + (kind === 'depth' ? /* glsl */`
void main() { float k = aL1.z / 255.0; gl_Position = uVP * ((uB[int(aL1.x + 0.5)] * (1.0 - k) + uB[int(aL1.y + 0.5)] * k) * vec4(aP.xyz, 1.0)); }` : /* glsl */`
uniform sampler3D uAirA, uAirB; uniform vec3 uAirLo, uAirDim; uniform float uLMax;
out vec3 vW, vN, vA, vC, vQ; out vec2 vL, vK;
void main() {
  float k = aL1.z / 255.0; mat4 m = uB[int(aL1.x + 0.5)] * (1.0 - k) + uB[int(aL1.y + 0.5)] * k;
  vW = (m * vec4(aP.xyz, 1.0)).xyz; vN = normalize(mat3(m) * aN.xyz); vC = aL0.rgb * aL0.rgb; vQ = aP.xyz; vK = vec2(aL1.w / 255.0, aL0.a);
  vec3 c = (uMe.xyz + vec3(0.0, 0.0, 1.0) - uAirLo + 0.5) / uAirDim, e = abs(c - 0.5); float out_ = smoothstep(0.47, 0.5, max(e.x, max(e.y, e.z)));
  vec4 a = mix(texture(uAirA, c), vec4(0.0, 0.0, 0.88, 0.0), out_); a.xyz *= a.xyz;
  vec3 dir = texture(uAirB, c).xyz * 2.0 - 1.0; float dl = length(dir);
  float f = mix(0.35, clamp(dot(vN, dir / max(dl, 0.01)) * 0.7 + 0.3, 0.05, 1.0), min(dl * 1.2, 1.0));
  vL = a.xy * uLMax * f; vA = around(vN) * mix(0.55, 1.25, a.z);
  gl_Position = uVP * vec4(vW, 1.0);
}`);
export const personF = COMMON + /* glsl */`
in vec3 vW, vN, vA, vC, vQ; in vec2 vL, vK;
uniform float uGlow;
out vec4 o;
void main() {
  if (vW.z < uClip) discard;
  float d = distance(vW, uEye);
  if (fract(52.9829189 * fract(dot(floor(gl_FragCoord.xy), vec2(0.06711056, 0.00583715)))) > smoothstep(0.7, 1.9, d) * uMe.w) discard;      // not in one's own eyes
  vec3 n = normalize(vN), v = (uEye - vW) / d, c = vC;
  vec4 b = noise(vQ * vec3(6.0, 6.0, 2.6)), g = noise(vQ * 21.0);                            // brush strokes that go along with it
  c *= 0.80 + 0.42 * smoothstep(0.34, 0.66, b.r); c *= 1.0 + 0.5 * (g.g - 0.5) * smoothstep(20.0, 5.0, d);
  c = mix(c, SNOW, smoothstep(0.62, 0.95, n.z) * smoothstep(0.40, 0.58, b.g) * 0.55 * smoothstep(1.3, 1.6, vQ.z));       // a little snow on cap, shoulders and blanket
  vec3 E = (vA * 1.2 + WARM * uLant.w * (0.085 + 0.06 * max(-n.z, 0.0))) * vK.x + lantern(vW, n) * 0.8 + WARM * vL.x * uLamp.x * calm() + FIRE * vL.y * uLamp.y * flick();
  float nl = max(dot(n, uSunD), 0.0); if (nl > 0.0) E += uSunC * nl * shadow(vW, n);
  vec3 col = c * E + around(n) * pow(1.0 - max(dot(n, v), 0.0), 3.0) * 0.16 * vK.x;
  if (vK.y > 0.5) col = vec3(1.0, 0.55, 0.20) * mix(1.6, 7.0, min(uGlow, 1.0)) * calm();
  o = vec4(mix(col, uHazeC, haze(vW)), gl_FragCoord.w);
}`;

// ------------------------------------------------------------------ last steps
export const brightF = HEAD + /* glsl */`
uniform sampler2D uIn; uniform vec2 uTexel; uniform float uOver; in vec2 vU; out vec4 o;
vec3 s(vec2 d) { vec3 c = min(texture(uIn, vU + d * uTexel).rgb, vec3(24.0)); float m = max(c.r, max(c.g, c.b)); return c * max(m - uOver, 0.0) / max(m, 0.001); }
void main() { o = vec4((s(vec2(-1.0, -1.0)) + s(vec2(1.0, -1.0)) + s(vec2(-1.0, 1.0)) + s(vec2(1.0, 1.0))) * 0.25, 1.0); }`;
export const downF = HEAD + /* glsl */`
uniform sampler2D uIn; uniform vec2 uTexel; in vec2 vU; out vec4 o;
void main() { vec3 c = texture(uIn, vU).rgb * 4.0; c += texture(uIn, vU + uTexel).rgb + texture(uIn, vU - uTexel).rgb + texture(uIn, vU + uTexel * vec2(1.0, -1.0)).rgb + texture(uIn, vU + uTexel * vec2(-1.0, 1.0)).rgb; o = vec4(c / 8.0, 1.0); }`;
export const upF = HEAD + /* glsl */`
uniform sampler2D uIn, uAdd; uniform vec2 uTexel; in vec2 vU; out vec4 o;
void main() {
  vec3 c = texture(uIn, vU + uTexel * vec2(-2.0, 0.0)).rgb + texture(uIn, vU + uTexel * vec2(2.0, 0.0)).rgb + texture(uIn, vU + uTexel * vec2(0.0, 2.0)).rgb + texture(uIn, vU + uTexel * vec2(0.0, -2.0)).rgb;
  c += 2.0 * (texture(uIn, vU + uTexel).rgb + texture(uIn, vU - uTexel).rgb + texture(uIn, vU + uTexel * vec2(1.0, -1.0)).rgb + texture(uIn, vU + uTexel * vec2(-1.0, 1.0)).rgb);
  o = vec4(c / 12.0 * 0.62 + texture(uAdd, vU).rgb * 0.38, 1.0);
}`;
// Tilt-shift, for the view from above: a band across the island is sharp, what lies nearer or farther goes soft, as if a big lens stood close to a small model.
const TILT = /* glsl */`
uniform vec4 uBand;                      // metres in front of (-) or behind (+) the sharp place, as a share of how far the camera is from it: x + away * (y + z * height in the picture); w: how strong
uniform float uMost;                     // the widest blur, in dots
float soft(float near, vec2 u) { float s = uBand.x + (uBand.y + uBand.z * (u.y * 2.0 - 1.0)) / max(near, 1e-4), n = s < 0.0 ? 0.68 : 0.58; return sign(s) * min(max(abs(s) - 0.085, 0.0) * n * uBand.w, uMost); }`;
// half as big, with how soft each dot will be in place of how near it is
export const halfF = HEAD + TILT + /* glsl */`
uniform sampler2D uIn; uniform vec2 uTexel; in vec2 vU; out vec4 o;
void main() { vec4 c = texture(uIn, vU); o = vec4(min(c.rgb, vec3(12.0)), soft(c.a, vU)); }`;
export const softF = (taps) => HEAD + /* glsl */`
uniform sampler2D uIn; uniform vec2 uTexel; uniform float uMost; in vec2 vU; out vec4 o;
void main() {
  vec4 c = texture(uIn, vU); float mine = abs(c.a), sum = 1.0, over = 0.0, lod = max(log2(uMost / sqrt(float(${taps}))) - 0.8, 0.0); vec3 all = c.rgb;
  for (int i = 1; i < ${taps}; i++) {
    float r = sqrt((float(i) + 0.5) / float(${taps})) * uMost, g = float(i) * 2.39996; vec4 q = textureLod(uIn, vU + vec2(cos(g), sin(g)) * r * uTexel, lod);
    float theirs = abs(q.a); if (q.a > c.a) theirs = min(theirs, mine * 1.4);                 // what lies behind does not spill over what is sharp in front of it
    float w = smoothstep(r - 1.5, r + 1.5, theirs); all += mix(all / sum, q.rgb, w); sum += 1.0; if (q.a < 0.0) over += w;
  }
  o = vec4(all / sum, over / float(${taps}));
}`;
export const finalF = HEAD + TILT + /* glsl */`
uniform sampler2D uIn, uBloom, uSoft; uniform sampler3D uTones; uniform float uGain, uAdd, uTime; in vec2 vU; out vec4 o;
void main() {
  vec4 p = texture(uIn, vU);
  if (uBand.w > 0.0) { vec4 b = texture(uSoft, vU); p.rgb = mix(p.rgb, b.rgb, max(smoothstep(0.4, 2.2, abs(soft(p.a, vU))), min(b.a * 2.5, 1.0))); }
  vec3 c = (p.rgb + texture(uBloom, vU).rgb * uAdd) * uGain;
  vec3 t = (log2(max(c, vec3(1e-6))) + 10.0) / 15.5;
  o = vec4(texture(uTones, (clamp(t, 0.0, 1.0) * 39.0 + 0.5) / 40.0).rgb, 1.0);
  o.rgb += (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) - 0.5) / 255.0;
}`;
