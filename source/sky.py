"""Blender's own noise, rewritten for numpy, and the three skies made with it (as in looks.py)."""
import numpy as np, math
U = np.uint32
def _rot(x, k): return (x << U(k)) | (x >> U(32 - k))
def _final(a, b, c):
    c = c ^ b; c = c - _rot(b, 14); a = a ^ c; a = a - _rot(c, 11); b = b ^ a; b = b - _rot(a, 25); c = c ^ b; c = c - _rot(b, 16); a = a ^ c; a = a - _rot(c, 4); b = b ^ a; b = b - _rot(a, 14); c = c ^ b; c = c - _rot(b, 24); return c
def hash3(x, y, z):
    k = U(0xdeadbeef + (3 << 2) + 13); return _final(k + x.astype(np.int64).astype(U), k + y.astype(np.int64).astype(U), k + z.astype(np.int64).astype(U))
def _h2f(x, y):
    k = U(0xdeadbeef + (2 << 2) + 13); f = lambda v: np.array([v], np.float32).view(U); return float(_final(k + f(x), k + f(y), np.array([k]))[0]) / 0xFFFFFFFF
OFF = [np.array([100 + 100 * _h2f(s, k) for k in (0., 1., 2.)]) for s in (0., 1., 2.)]
def _grad(h, x, y, z):
    h = h & U(15); u = np.where(h < 8, x, y); vt = np.where((h == 12) | (h == 14), x, z); v = np.where(h < 4, y, vt); return np.where(h & U(1), -u, u) + np.where(h & U(2), -v, v)
def snoise(x, y, z):
    with np.errstate(over='ignore'):
        X, Y, Z = np.floor(x), np.floor(y), np.floor(z); fx, fy, fz = x - X, y - Y, z - Z; f = lambda t: t * t * t * (t * (t * 6 - 15) + 10); u, v, w = f(fx), f(fy), f(fz)
        g = lambda i, j, k: _grad(hash3(X + i, Y + j, Z + k), fx - i, fy - j, fz - k); L = lambda a, b, t: a + (b - a) * t
        return .982 * L(L(L(g(0, 0, 0), g(1, 0, 0), u), L(g(0, 1, 0), g(1, 1, 0), u), v), L(L(g(0, 0, 1), g(1, 0, 1), u), L(g(0, 1, 1), g(1, 1, 1), u), v), w)
def noise(x, y, z, scale, det=2, dist=0., rough=.5):
    x, y, z = np.broadcast_arrays(*(np.asarray(k, float) * scale for k in (x, y, z)))
    if dist: d = [snoise(x + o[0], y + o[1], z + o[2]) * dist for o in OFF]; x, y, z = x + d[0], y + d[1], z + d[2]
    s = 0; a = 1; m = 0
    for o in range(det + 1): s = s + a * snoise(x * 2 ** o, y * 2 ** o, z * 2 ** o); m += a; a *= rough
    return .5 * s / m + .5
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mixc(f, a, b): f = np.asarray(f)[..., None]; return np.asarray(a) * (1 - f) + np.asarray(b) * f
def ramp(v, stops): p = [s[0] for s in stops]; return np.stack([np.interp(v, p, [s[1][k] for s in stops]) for k in range(3)], -1)
LOOKS = {
 'aurora': dict(sun=(.46, .62, 1.), sun_e=1.0, sun_dir=(-62, 34), sun_size=1.2, amb=.80, sky=[(0., (.016, .036, .085)), (.3, (.012, .024, .072)), (1., (.007, .013, .045))], lamp=1.0),
 'first_light': dict(sun=(1., .62, .34), sun_e=8.4, sun_dir=(98, 15.5), sun_size=1.2, amb=.98, sky=[(0., (.46, .42, .47)), (.10, (.44, .45, .54)), (.30, (.27, .39, .62)), (1., (.11, .23, .50))], lamp=.45),
 'storm': dict(sun=(.80, .92, 1.), sun_e=1.1, sun_dir=(-38, 48), sun_size=26, amb=.62, sky=[(0., (.34, .47, .52)), (.4, (.30, .43, .49)), (1., (.26, .39, .46))], lamp=1.15)}
NAMES = list(LOOKS)
def sundir(look): az, el = (math.radians(q) for q in LOOKS[look]['sun_dir']); return np.array([math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)])
def curtains(d):
    az, el = np.arctan2(d[..., 0], d[..., 1]), np.arcsin(np.clip(d[..., 2], -1, 1)); c = np.zeros(d.shape)
    for foot0, amp, pw, seed, tall, gate in ((-.06, .64, .95, 0., .36, 1.0), (.34, .60, .75, 5., .42, 1.2)):
        a = az + seed; fold = noise(a, 0, 0, 1.9, 3, 0, .55); q = el - (foot0 + fold * amp); h = q / tall; hem = ss(-.012, .055, q); body = np.exp(-2.3 * np.maximum(h, 0)); lean = a + el * .16
        rays = .12 + ss(.36, .70, noise(lean, 0, 0, 9, 3, 0, .62)) * 1.12; rays = rays * (.55 + noise(lean, 0, 0, 34, 2) * .9); env = np.maximum(noise(az + seed * 2 + 3, 0, 0, 1.7) * 3.6 - gate, 0)
        col = mixc(ss(.10, .62, h), (.09, 1., .40), (.07, .62, .66)); col = mixc(ss(.45, 1.35, h), col, (.46, .18, .92)); c += col * (hem * body * rays * env * pw)[..., None]
    return c + np.array([.10, .85, .48]) * (np.exp(-4.2 * np.maximum(el, 0)) * .085)[..., None]
def diffuse(look, d):
    """what the open sky gives to a matt surface"""
    c = ramp(d[..., 2], LOOKS[look]['sky']) * LOOKS[look]['amb']; return c + .18 * curtains(d) if look == 'aurora' else c
def clouds(az, el):
    e2 = el * 2.9; return noise(az, e2, 0, 2.3, 5, 1.1, .56), noise(az + .055, e2 - .10, 0, 2.3, 5, 1.1, .56)
if __name__ == '__main__':
    from PIL import Image
    from paths import work
    W, H = 960, 540; at = np.array((8.5, 2., 5.)); pos = np.array((3.6, -22.4, 1.8)); f = at - pos; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, f); t = math.tan(math.radians(37))
    x, y = np.meshgrid((np.arange(W) + .5) / W * 2 - 1, 1 - (np.arange(H) + .5) / H * 2); d = f + r * (x * t)[..., None] + u * (y * t * H / W)[..., None]; d /= np.linalg.norm(d, axis=-1, keepdims=True)
    c = curtains(d) + ramp(d[..., 2], LOOKS['aurora']['sky']) * .8; b, l = clouds(np.arctan2(d[..., 0], d[..., 1]), np.arcsin(d[..., 2]))
    Image.fromarray(np.vstack([(np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), np.repeat((np.clip(ss(.5, .575, b) * .7 + .3 * (b - l > 0), 0, 1) * 255).astype(np.uint8)[..., None], 3, 2)])).save(work('skytest.png'))
