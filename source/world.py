"""Step 2: everything that stands still, in world space (world.pkl): solid things, ground, far country, where plants stand."""
import sys, pickle, time, math, random
from paths import work
import numpy as np
from scipy import ndimage as ndi
from lib import fbm, ss, TAU
import fast_simplification as fs
from mesh import MATS, MID, from_obj, join, split, take, turn, tris
t0 = time.time()
g = pickle.load(open(work('geom.pkl'), 'rb')); X0, Y0, X1, Y1, R0 = g['box']
A = np.array
def shore(x): return 25.2 - .0042 * x * x + 3.0 * (fbm(x / 9., x * 0 + 3.3, 41, 2) - .5) * 2
def south(x): return -(172 + 46 * (fbm(x / 60., x * 0 + 1.7, 51, 3) - .5) * 2 - .0011 * x * x)
def landfar(x, y):
    dn = (y - shore(x)) / np.sqrt(1 + (.0084 * np.maximum(np.abs(x) - 50, 0)) ** 2); dsou = south(x) - y; return np.maximum(dn, dsou)
def farh(x, y):
    d = landfar(x, y); return np.where(d > 0, 1.7 * ss(0, 1.8, d) + .24 * np.clip(d - 3, 0, 46) + .06 * np.maximum(0, d - 49) + ss(1, 6, d) * 4.4 * (fbm(x / 11., y / 11., 31, 3) - .42) + ss(40, 120, d) * 26 * (fbm(x / 60., y / 60., 33, 3) - .40), 0)
def fars(x, y): return farh(x, y) + .32 * (landfar(x, y) > 0) + .05

# ---- ground: the snow heights, eased into the far country at the rim
gx = np.arange(X0, X1 + R0, R0); gy = np.arange(Y0, Y1 + R0, R0); GX, GY = np.meshgrid(gx, gy); S = g['fields']['S'].astype(float)
rim = np.minimum(np.minimum(GX - X0, X1 - GX), np.minimum(GY - Y0, Y1 - GY)); k = 1 - ss(.4, 6., rim + (fbm(GX / 3., GY / 3., 92, 3) - .5) * 4 * (rim > .8)); k[rim < .5] = 1
cg = slice(None, None, 4); F4 = fars(GX[cg, cg], GY[cg, cg]); FS = ndi.zoom(F4, (GX.shape[0] / F4.shape[0], GX.shape[1] / F4.shape[1]), order=1)
S = S * (1 - k) + np.maximum(FS, .05) * k
st = 2; s2 = ndi.gaussian_filter(S, .6)[::st, ::st]; ny, nx = s2.shape; V = np.stack([GX[::st, ::st].ravel(), GY[::st, ::st].ravel(), s2.ravel()], 1).astype(np.float32); ix = np.arange(nx * ny).reshape(ny, nx)
q = np.stack([ix[:-1, :-1], ix[:-1, 1:], ix[1:, 1:], ix[1:, :-1]], 2).reshape(-1, 4); T = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
low = V[T][:, :, 2].max(1) < -.32; T = T[~low]                          # deep under the ice: never seen
def simp(n):
    v, t = V, T.astype(np.int32)
    while len(t) > n * 1.02: v, t = fs.simplify(v, t.astype(np.int32), target_count=n)
    e = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); f = e[:, 2] < 0; t[f] = t[f][:, ::-1]; return dict(v=v, t=t)
G = [simp(110000), simp(42000)]
print('ground', [(len(a['v']), len(a['t'])) for a in G], '%.1fs' % (time.time() - t0), flush=True)

# ---- far country
def spread(a, b, m, step, reach):                        # grid lines: even in the middle, wider and wider outside
    L = list(np.arange(a, b + .01, step)); s = step
    while L[-1] < reach: s *= m; L.append(L[-1] + s)
    s = step
    while L[0] > -reach: s *= m; L.insert(0, L[0] - s)
    return A(L)
fx, fy = np.meshgrid(spread(-86, 90, 1.09, 4, 620), spread(-62, 98, 1.09, 4, 520)); fz = fars(fx, fy) - .02; core = (fx > X0 + 1.5) & (fx < X1 - 1.5) & (fy > Y0 + 1.5) & (fy < Y1 - 1.5); fz = np.where(core, fz - 2.5, fz)
n_, m_ = fx.shape; ix = np.arange(n_ * m_).reshape(n_, m_); hid = (fx > X0 + 5) & (fx < X1 - 5) & (fy > Y0 + 5) & (fy < Y1 - 5); f = ~(hid[:-1, :-1] & hid[1:, 1:] & hid[1:, :-1] & hid[:-1, 1:])
FQ = np.stack([ix[:-1, :-1][f], ix[:-1, 1:][f], ix[1:, 1:][f], ix[1:, :-1][f]], 1)
def poly(V, F, mat, smooth): F = np.asarray(F); n = len(F); return tris(V, np.arange(n) * F.shape[1], np.full(n, F.shape[1]), F.ravel(), np.full(n, MID[mat]), np.full(n, .5), np.full(n, smooth))
FAR = [poly(np.stack([fx, fy, fz], 2).reshape(-1, 3), FQ, 'farsnow', True)]
e_ = .8; u_, v_ = FAR[0]['p'][:, 0].astype(float), FAR[0]['p'][:, 1].astype(float); gn = np.stack([(fars(u_ - e_, v_) - fars(u_ + e_, v_)) / (2 * e_), (fars(u_, v_ - e_) - fars(u_, v_ + e_)) / (2 * e_), np.ones(len(u_))], 1); FAR[0]['n'] = (gn / np.linalg.norm(gn, axis=1)[:, None]).astype(np.float32)      # slopes of the land itself, not of the hole left for the island
def range_(y0, h, seed, wx, cx, peaks, turn=0.):         # flat-cut peaks, as in scene.py
    xs = np.linspace(-wx, wx, 104); ts = np.linspace(0, 1, 22); X, T_ = np.meshgrid(xs, ts); prof = np.zeros(xs.shape)
    for px_, ph, pw in peaks: prof = np.maximum(prof, ph * np.maximum(0, 1 - np.abs(xs - px_) / pw) ** 1.15)
    prof = prof + .16 * (fbm(xs / (wx * .10), xs * 0 + seed, seed, 4) - .4); rid = 1 - np.abs(2 * fbm(X / (wx * .075) + (1 - T_) * .8, T_ * 2.6 + seed, seed + 3, 4) - 1)
    Zm = h * np.maximum(0, prof[None, :] * (1 - (1 - T_) ** 1.0) * (1 + .75 * (rid - .6) * (1 - T_)) + .05 * (rid - .6)); Ym = y0 - (1 - T_) * h * 1.25 - (rid - .6) * h * .42; Xm = X + (fbm(X / (wx * .05), T_ * 9, seed + 9, 3) - .5) * wx * .03 + cx
    n_, m_ = X.shape; ix = np.arange(n_ * m_).reshape(n_, m_); q = np.stack([ix[:-1, :-1], ix[:-1, 1:], ix[1:, 1:], ix[1:, :-1]], 2).reshape(-1, 4); c, s = math.cos(turn), math.sin(turn)
    return poly(np.stack([Xm * c - Ym * s, Xm * s + Ym * c, Zm - 1.5], 2).reshape(-1, 3), np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]), 'hill', False)
hills = [d for o in g['objs'] if o['data'].startswith('range_') for d in [from_obj(o)]]
if hills: FAR += hills
FAR += [range_(470, 150, 15, 420, 0, ((-230, .8, 180), (40, .55, 150), (260, .9, 170)), 1.62), range_(500, 170, 18, 430, 30, ((-260, .7, 170), (-20, .95, 190), (230, .6, 160)), -1.60),
        range_(470, 95, 21, 430, 0, ((-200, .8, 220), (150, .95, 200)), 2.55), range_(480, 105, 24, 430, 0, ((-180, .95, 200), (170, .7, 210)), -2.62), range_(640, 230, 27, 620, 0, ((-330, .75, 230), (-60, .9, 220), (260, .7, 260)), 3.12)]
far = join(FAR); print('far', len(far['t']), flush=True)

# ---- solid things
skip = ('Air', 'Far'); keep = [o for o in g['objs'] if o['coll'] not in skip and o['name'] not in ('crows', 'wolf')]; D = []
def lighter(d, share):                                    # snow pads keep their roundness with fewer triangles
    p, ix = np.unique(d['p'], axis=0, return_inverse=True); t = ix.ravel()[d['t']].astype(np.int32); n = int(len(t) * share)
    while len(t) > n * 1.02: p, t = fs.simplify(p.astype(np.float32), t.astype(np.int32), target_count=n)
    return tris(p, np.arange(len(t)) * 3, np.full(len(t), 3), t.ravel(), np.full(len(t), MID['snow']), np.full(len(t), .5), np.full(len(t), True))
for o in keep:
    d = from_obj(o)
    if o['mats'] == ['snow']: d = lighter(d, .5 if len(d['t']) > 3000 else .7)
    D.append((o['name'], g['kind'].get(o['name'], ('rock', 'rock') if o['data'].startswith('rock') and o['data'] != 'rock_snow' else ('snow', 'snow')), d))
import rays
J = join([d for *_, d in D]); gr = G[0]; rays.setup(np.concatenate([J['p'], gr['v']]), np.concatenate([J['t'], gr['t'] + len(J['p'])])); tn = rays.turned(J); print('turned round', int(tn.sum())); J = turn(J, tn); o = 0
for i, (a_, b_, d) in enumerate(D): m = len(d['t']); D[i] = (a_, b_, turn(d, tn[o:o + m])); o += m
rays.setup(np.concatenate([J['p'], gr['v']]), np.concatenate([J['t'], gr['t'] + len(J['p'])])); vis = rays.seen(J); print('seen', vis.mean(), '%.1fs' % (time.time() - t0), flush=True)
o = 0; E = []
for name, kd_, d in D:
    m = len(d['t']); v = vis[o:o + m]; o += m
    if not v.any(): continue
    d = take(d, v); r = kd_[1] == 'rock'; c = d['p'].mean(0); near = abs(c[0]) < 26 and -16 < c[1] < 21
    E.append((name, kd_, split(d, (1.7 if near else 5.) if r else (99. if kd_[1] == 'snow' else 1.05))))
D = E
print('solid', sum(len(d['t']) for _, _, d in D), 'triangles', sum(len(d['p']) for _, _, d in D), 'corners', '%.1fs' % (time.time() - t0), flush=True)

# ---- plants
rt = random.Random(77); INST = {k: [M for c, M in v] for k, v in g['inst'].items()}; FARM = {k: [M for c, M in v if c == 'Far'] for k, v in g['inst'].items()}; NEAR = {k: [M for c, M in v if c != 'Far'] for k, v in g['inst'].items()}
have = A([M[:3, 3] for v in INST.values() for M in v])[:, :2]; n = 0; tall = [i for i, h in enumerate(g['SPH']) if h > 8.9]; tries = 0; extra = []
from scipy.spatial import cKDTree
kd = cKDTree(have)
while n < 1500 and tries < 60000:                        # forest the pictures never showed, all the way round
    tries += 1; a = rt.uniform(0, TAU); r = 56 + 330 * rt.random() ** 1.3; x, y = r * math.cos(a), r * math.sin(a)
    if X0 - 1 < x < X1 + 1 and Y0 - 1 < y < Y1 + 1: continue
    d = float(landfar(A([x]), A([y]))[0])
    if d < 2.5 or d > 120: continue
    if kd.query((x, y))[0] < 3 or (abs(x) < .9 * y and y > 40 and rt.random() < .6): continue
    if float(fbm(A([x / 16.]), A([y / 16.]), 78, 2)[0]) < .40 + .0004 * r: continue
    i = rt.choice(tall); s = rt.uniform(.95, 1.4); th = rt.uniform(0, TAU); c, q = math.cos(th) * s, math.sin(th) * s
    M = np.eye(4); M[:3, :3] = [[c, -q, 0], [q, c, 0], [0, 0, s * rt.uniform(.95, 1.15)]]; M[:3, 3] = (x, y, float(farh(A([x]), A([y]))[0])); FARM.setdefault(f'spruce{i}', []).append(M); n += 1
print('extra forest', n, 'near', sum(map(len, NEAR.values())), 'far', sum(map(len, FARM.values())))
pickle.dump(dict(S=S.astype(np.float32), box=g['box'], ground=G, far=far, solid=D, near=NEAR, farm=FARM, stamps=g['stamps'], lights=g['lights'], fields={k: g['fields'][k] for k in ('PD', 'worn', 'steep', 'H', 'LD')}, ways=g['ways'], steps=g['steps'], paths=g['paths'], TR=g['TR']), open(work('world.pkl'), 'wb'), 4)
print('done %.1fs' % (time.time() - t0))
