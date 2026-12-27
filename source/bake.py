"""Step 3: light. Follows rays from every corner and every patch of snow for all three looks at once (light.pkl).
Brightness is that of white paper: light received / pi. Sun and moon themselves are drawn live, so only what they bounce is kept."""
import sys, time, pickle, math
from paths import work
import numpy as np
from scipy import ndimage as ndi
import rays, sky
from rays import G, pool, basis, cosdirs, hit, clear
from mesh import MATS, MID, join
from mats import P as PAL
t0 = time.time(); say = lambda *a: print(*a, '%.1fs' % (time.time() - t0), flush=True); A = np.array
K = 1 / (4 * np.pi ** 2); FAST = '--fast' in sys.argv; NR = 40 if FAST else 112
WARM, FIRE = A((1., .50, .19)), A((1., .36, .09))
w = pickle.load(open(work('world.pkl'), 'rb')); plants = pickle.load(open(work('plants.pkl'), 'rb')); X0, Y0, X1, Y1, R0 = w['box']; S = w['S'].astype(float)
bs = lambda F, x, y: ndi.map_coordinates(F, [(np.asarray(y) - Y0) / R0, (np.asarray(x) - X0) / R0], order=1, mode='nearest')
# ---- lamps
L = w['lights']; LAMPS = [(A(p) + [0, 0, .1], 150, .22, 0) for p in L['cabin']['lamps']] + [(A(L['cabin']['lantern']), 90, .08, 0), (A(L['station']['lamp']), 110, .25, 0), (A(L['fishing']['lamp']), 75, .15, 0), (A(L['camp']['fire']), 260, .22, 1)]
SKYL = [(A((-14., 46, 40)), A((.14, 1., .60)), 2400, 34), (A((44., 24, 34)), A((.50, .28, 1.)), 1500, 30)]      # the two wide aurora lamps
# ---- what the rays can hit
solid = join([d for *_, d in w['solid']]); gr = w['ground'][0]; far = w['far']; ALB = np.zeros((len(MATS), 3))
for m, i in MID.items(): ALB[i] = (A(PAL[m][0]) * .45 + A(PAL[m][1]) * .55) if m in PAL else {'snow': (.80, .83, .87), 'farsnow': (.80, .83, .87), 'icicle': (.62, .76, .84), 'needle': (.05, .075, .078), 'needlesnow': (.66, .71, .76), 'hill': (.4, .42, .46)}.get(m, (.5, .4, .3))
TP, TT, TA = [], [], []; o = 0
for k, Ms in w['near'].items():
    if k.startswith(('grass', 'reeds')): continue
    d = plants[k][min(1, len(plants[k]) - 1)]
    for M in Ms: TP.append(d['p'] @ M[:3, :3].T + M[:3, 3]); TT.append(d['t'] + o); TA.append(d['m'][d['t'][:, 2]]); o += len(d['p'])
TP, TT, TA = np.concatenate(TP), np.concatenate(TT), np.concatenate(TA); parts = [('solid', solid['p'], solid['t']), ('ground', gr['v'], gr['t']), ('trees', TP, TT), ('far', far['p'], far['t'])]
P, T, off, o = [], [], {}, 0; n = 0
for k, p, t in parts: P.append(p); T.append(t + o); off[k] = (n, n + len(t)); n += len(t); o += len(p)
rays.setup(np.concatenate(P), np.concatenate(T)); NT = n; say('things to hit', NT)
alb = np.zeros((NT, 3), np.float32); a, b = off['solid']; alb[a:b] = ALB[solid['m'][solid['t'][:, 2]]]; a, b = off['ground']; alb[a:b] = ALB[MID['snow']]; a, b = off['trees']; alb[a:b] = ALB[TA]; a, b = off['far']; alb[a:b] = ALB[MID['snow']]
# ---- where light is worked out: corners of solid things, then a sheet of points over the ground
p, t = solid['p'].astype(float), solid['t']; c = p[t].mean(1); mv = np.zeros_like(p); cnt = np.zeros(len(p))
for i in range(3): np.add.at(mv, t[:, i], c); np.add.at(cnt, t[:, i], 1)
mv = mv / np.maximum(cnt, 1)[:, None] - p; q = np.linalg.norm(mv, axis=1); mv *= np.minimum(1, .07 / np.maximum(q, 1e-6))[:, None]; sp = p + mv; sn = solid['n'].astype(float)
LB = (-36., -26., 38., 36.); LR = .1 if not FAST else .2; lx = np.arange(LB[0], LB[2] + .01, LR); ly = np.arange(LB[1], LB[3] + .01, LR); LX, LY = np.meshgrid(lx, ly); Sg = ndi.gaussian_filter(S, 1.2); gy, gx = np.gradient(Sg, R0); nrm = np.stack([-bs(gx, LX, LY), -bs(gy, LX, LY), np.ones(LX.shape)], 2).reshape(-1, 3); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
gp = np.stack([LX.ravel(), LY.ravel(), np.maximum(bs(S, LX.ravel(), LY.ravel()), 0) + .035], 1)
PT = np.concatenate([sp, gp]); NM = np.concatenate([sn, nrm]); NS = len(sp); say('points', len(PT), 'of them on the ground', len(gp))
G.update(PT=PT, NM=NM); looks = sky.NAMES; SUN = [sky.sundir(k) for k in looks]
def direct(a):
    """sun, moon and lamps straight onto points -> sun share for each look, lamp, fire, wide aurora light"""
    i, N, seed = a; p = G['PT'][i]; n = G['NM'][i] if N else None; rs = np.random.default_rng(seed); m = len(p); o = p + (n * .025 if N else 0); out = np.zeros((m, 8), np.float32)
    for k, d0 in enumerate(SUN):
        r = math.radians(sky.LOOKS[looks[k]]['sun_size'] / 2); ns = 10 if r > .1 else 2
        for _ in range(ns):
            d = d0 + rs.normal(size=(m, 3)) * r * .6; d /= np.linalg.norm(d, axis=1, keepdims=True); c = np.maximum(np.einsum('ij,ij->i', n, d), 0) if N else np.ones(m); j = np.nonzero(c > 0)[0]; out[j, k] += c[j] * clear(o[j], d[j], np.full(len(j), 900.)) / ns
    for pos, pw, rad, ch in LAMPS:
        v = pos - o; r = np.linalg.norm(v, axis=1); c = np.maximum(np.einsum('ij,ij->i', n, v) / r, 0) if N else np.ones(m); e = pw * K / np.maximum(r, rad * .8) ** 2 * c; j = np.nonzero(e > .0015)[0]; vis = np.zeros(len(j)); ns = 6
        for _ in range(ns): q = rs.normal(size=(len(j), 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); q = pos + q * rad * .9 - o[j]; R = np.linalg.norm(q, axis=1); vis += clear(o[j], q / R[:, None], np.maximum(R - .02, .01))
        out[j, 3 + ch] += e[j] * vis / ns
    for pos, col, pw, size in SKYL:
        z = pos - A((2, 4, 0)); z = z / np.linalg.norm(z); x = np.cross((0, 0, 1), z); x /= np.linalg.norm(x); y = np.cross(z, x); L_ = pw / (np.pi * size ** 2); ns = 6 if FAST else 12
        for k in range(ns):
            u = (rs.random((m, 2)) - .5) * size; v = pos + x * u[:, :1] + y * u[:, 1:] - o; r = np.linalg.norm(v, axis=1); d = v / r[:, None]; c1 = np.maximum(np.einsum('ij,ij->i', n, d), 0) if N else np.full(m, .25); c2 = np.maximum(d @ z, 0); e = L_ * size ** 2 * c1 * c2 / r ** 2 / np.pi / ns; j = np.nonzero(e > 1e-6)[0]; e[j] *= clear(o[j], d[j], r[j] - .5); e[c1 <= 0] = 0; out[:, 5:8] += e[:, None] * col
    return out
B = 50000; idx = [np.arange(i, min(i + B, len(PT))) for i in range(0, len(PT), B)]
D = np.concatenate(pool(direct, [(i, True, k) for k, i in enumerate(idx)])); say('direct light')
sunc = [A(sky.LOOKS[k]['sun']) * sky.LOOKS[k]['sun_e'] / np.pi for k in looks]; lk = [sky.LOOKS[k]['lamp'] for k in looks]
def total(D, ind):
    R = np.zeros((len(D), 3, 3), np.float32)
    for k in range(3): R[:, k] = D[:, k:k + 1] * sunc[k] + (D[:, 3:4] * WARM + D[:, 4:5] * FIRE) * lk[k] + (D[:, 5:8] if k == 0 else 0)
    return R + ind
# trees and far country as things that pass light on
tc = TP[TT].mean(1); e = np.cross(TP[TT[:, 1]] - TP[TT[:, 0]], TP[TT[:, 2]] - TP[TT[:, 0]]); e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-9); e[e[:, 2] < 0] *= -1; G.update(TC=tc, TN=e)
def treesun(a):
    i, seed = a; p, n = G['TC'][i], G['TN'][i]; out = np.zeros((len(i), 3), np.float32)
    for k, d in enumerate(SUN): c = np.maximum(n @ d, 0); j = np.nonzero(c > 0)[0]; out[j, k] = c[j] * clear(p[j] + n[j] * .02, np.tile(d, (len(j), 1)), np.full(len(j), 900.))
    return out
ts = np.concatenate(pool(treesun, [(i, 0) for i in np.array_split(np.arange(len(tc)), 24)])); say('sun on trees')
SKYUP = np.stack([sky.diffuse(k, basis(A([[0, 0, 1.]]))[0] * 0 + cosdirs(np.tile(A([[0, 0, 1.]]), (4000, 1)), *basis(np.tile(A([[0, 0, 1.]]), (4000, 1))), 0, 1, np.random.default_rng(1).random((4000, 2)))).mean(0) for k in looks]); say('open sky', SKYUP.round(3).tolist())
fn = np.cross(far['p'][far['t'][:, 1]] - far['p'][far['t'][:, 0]], far['p'][far['t'][:, 2]] - far['p'][far['t'][:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-9)
gt = gr['v'][gr['t']].mean(1)
def triangles(R):
    """brightness leaving every triangle, for the three looks"""
    E = np.zeros((NT, 3, 3), np.float32); a, b = off['solid']; E[a:b] = R[:NS][solid['t']].mean(1); g_ = R[NS:].reshape(*LX.shape, 9); a, b = off['ground']; ins = (gt[:, 0] > LB[0]) & (gt[:, 0] < LB[2]) & (gt[:, 1] > LB[1]) & (gt[:, 1] < LB[3]); u = [(gt[:, 1] - LB[1]) / LR, (gt[:, 0] - LB[0]) / LR]
    open_ = np.stack([SKYUP[k] * .85 + sunc[k] * SUN[k][2] for k in range(3)]); E[a:b] = np.where(ins[:, None, None], np.stack([ndi.map_coordinates(g_[..., j], u, order=1, mode='nearest') for j in range(9)], 1).reshape(-1, 3, 3), open_)
    a, b = off['trees']; E[a:b] = np.stack([SKYUP[k] * .35 + ts[:, k:k + 1] * sunc[k] for k in range(3)], 1); a, b = off['far']; E[a:b] = np.stack([SKYUP[k] * .8 + np.maximum(fn @ SUN[k], 0)[:, None] * sunc[k] for k in range(3)], 1); return E * alb[:, None, :]
def gather(a):
    i, nr, seed, N = a; p = G['PT'][i]; n = G['NM'][i]; X, Y = basis(n); rot = np.random.default_rng(seed).random((len(p), 2)); m = len(p); out = np.zeros((m, 3, 3)); back = np.zeros(m); up = np.zeros(m); o = p + n * .02
    for k in range(nr):
        d = cosdirs(n, X, Y, k, nr, rot); q, tf, _ = hit(o, d); h = q >= 0; ice = (d[:, 2] < -1e-4) & (~h | (tf > -o[:, 2] / np.minimum(d[:, 2], -1e-4) + .02)) & (o[:, 2] > 0)
        free = ~h & ~ice; j = np.nonzero(free)[0]
        for c in range(3): out[j, c] += sky.diffuse(looks[c], d[j]) if c else np.stack([np.interp(d[j, 2], G['tz'], G['tab'][:, z]) for z in range(3)], 1)
        up += free; j = np.nonzero(ice)[0]; out[j] += G['icev']
        j = np.nonzero(h & ~ice)[0]; b = np.einsum('ij,ij->i', G['n'][q[j]], d[j]) > 0; back[j] += b & (tf[j] < 1.2); f = j[~(b & (tf[j] < .5))]; out[f] += G['E'][q[f]]
    return (out / nr).astype(np.float32), (back / nr).astype(np.float32), (up / nr).astype(np.float32)
z = np.linspace(0, 1, 40); an = np.linspace(-np.pi, np.pi, 240, endpoint=False); dd = np.stack([np.sin(an)[None] * np.sqrt(1 - z ** 2)[:, None], np.cos(an)[None] * np.sqrt(1 - z ** 2)[:, None], np.repeat(z[:, None], 240, 1)], 2); G['tab'] = sky.diffuse('aurora', dd).mean(1); G['tz'] = z
G['icev'] = np.stack([SKYUP[k] * .22 for k in range(3)]).astype(np.float32)
ind = np.zeros((len(PT), 3, 3), np.float32)
for it, nr in enumerate((32 if not FAST else 16, NR)):
    G['E'] = triangles(total(D, ind)); R = pool(gather, [(i, nr, 10 * it + k, True) for k, i in enumerate(idx)]); ind = np.concatenate([r[0] for r in R]); back = np.concatenate([r[1] for r in R]); up = np.concatenate([r[2] for r in R]); say('round', it + 1, 'mean', ind.mean((0, 2)).round(3))
# ---- hidden corners borrow from their neighbours; a little smoothing takes the grain out
ok = back[:NS] < .30; amb = ind.copy(); amb[:, 0] += D[:, 5:8]; amb[:, 2] += D[:, 2:3] * sunc[2]                # the storm's sun is so soft that it belongs here
from scipy.sparse import coo_matrix
E_ = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); pk = np.unique(np.round(p * 500).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); nk = np.unique(np.round(sn * 6).astype(np.int64), axis=0, return_inverse=True)[1].ravel()      # corners at one place that face the same way count as one
grp = np.unique(pk * 100000 + nk, return_inverse=True)[1].ravel(); ng = grp.max() + 1; e1 = grp[E_]; W = coo_matrix((np.ones(len(e1) * 2), (np.r_[e1[:, 0], e1[:, 1]], np.r_[e1[:, 1], e1[:, 0]])), (ng, ng)).tocsr(); W.data[:] = 1
V = np.concatenate([amb[:NS].reshape(NS, 9), D[:NS, 3:5], up[:NS, None]], 1); c_ = np.bincount(grp, ok, ng); v_ = np.stack([np.bincount(grp, V[:, j] * ok, ng) for j in range(V.shape[1])], 1) / np.maximum(c_, 1)[:, None]; good = (c_ > 0).astype(float)
for it, mixv in enumerate((.42, .30, 0, 0, 0, 0)):
    s_ = W @ (v_ * good[:, None]); n_ = W @ good; av = s_ / np.maximum(n_, 1)[:, None]; mk = A([mixv] * 9 + [mixv * .25] * 2 + [mixv]); v_ = np.where(good[:, None] > 0, np.where(n_[:, None] > 0, v_ * (1 - mk) + av * mk, v_), av); good = np.maximum(good, n_ > 0)
V = v_[grp]; say('buried corners', int((~ok).sum()))
g_ = np.concatenate([amb[NS:].reshape(-1, 9), D[NS:, 3:5], D[NS:, :2], up[NS:, None]], 1).reshape(*LX.shape, 14); gk = (back[NS:].reshape(LX.shape) < .25).astype(float); from_ = gk.copy(); val = g_ * gk[..., None]
for r in (1, 2, 4, 8):
    if from_.min() > 0: break
    f = ndi.gaussian_filter(from_, r); v2 = np.stack([ndi.gaussian_filter(val[..., j], r) for j in range(14)], 2) / np.maximum(f, 1e-6)[..., None]; m = from_ <= 0; m &= f > .02; val[m] = v2[m]; from_[m] = 1
f = ndi.gaussian_filter(from_, .8); sm = np.stack([ndi.gaussian_filter(val[..., j] * from_, .8 if j < 9 else .45) for j in range(14)], 2) / np.maximum(np.stack([f if j < 9 else ndi.gaussian_filter(from_, .45) for j in range(14)], 2), 1e-6)
# ---- light in the air for plants, and how open sky, snow and forest light something standing free
gl, gs, gd = A((-26., -20., 0.)), 1.0, (54, 46, 20); ax = [gl[k] + gs * np.arange(gd[k]) for k in range(3)]; Q = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3); Q[:, 2] = np.maximum(Q[:, 2], .3)
G.update(PT=Q); qi = np.array_split(np.arange(len(Q)), 12)
def air(a):
    i, seed = a; p = G['PT'][i]; rs = np.random.default_rng(seed); E = np.zeros((len(i), 2)); Dv = np.zeros((len(i), 3))
    for pos, pw, rad, ch in LAMPS:
        v = pos - p; r = np.linalg.norm(v, axis=1); e = pw * K / np.maximum(r, .7) ** 2; j = np.nonzero(e > .002)[0]; vis = np.zeros(len(j))
        for _ in range(4): q = pos + rs.normal(size=(len(j), 3)) * .25 - p[j]; R = np.linalg.norm(q, axis=1); vis += clear(p[j], q / R[:, None], np.maximum(R - .3, .01)) / 4
        E[j, ch] += e[j] * vis; Dv[j] += (e[j] * vis)[:, None] * v[j] / r[j, None]
    op = np.zeros(len(i)); d = rs.normal(size=(24, 3)); d[:, 2] = np.abs(d[:, 2]); d /= np.linalg.norm(d, axis=1, keepdims=True)
    for q in d: op += clear(p + q * .6, np.tile(q, (len(p), 1)), np.full(len(p), 60.)) / 24
    return np.concatenate([E, Dv, op[:, None]], 1)
AR = np.concatenate(pool(air, [(i, 50 + k) for k, i in enumerate(qi)])).reshape(*gd, 6); say('air')
sel = A([M[:3, 3] + [0, 0, h] for k, Ms in w['near'].items() if k.startswith('spruce') for M in Ms if -22 < M[0, 3] < 24 and -8 < M[1, 3] < 20 for h in (2.5, 6)]) + np.random.default_rng(3).uniform(-1, 1, (1, 3)) * [1.5, 1.5, 0]; ax6 = np.concatenate([np.eye(3), -np.eye(3)]); G.update(PT=np.repeat(sel, 6, 0), NM=np.tile(ax6, (len(sel), 1)))
r = gather((np.arange(len(sel) * 6), 48, 9, True)); Dp = direct((np.arange(len(sel) * 6), True, 3)); r0 = r[0].copy(); r0[:, 0] += Dp[:, 5:8]; r0[:, 2] += Dp[:, 2:3] * sunc[2]; cube = r0.reshape(len(sel), 6, 3, 3); wk = (r[1].reshape(len(sel), 6).max(1) < .3); cube = np.median(cube[wk], 0); say('free standing light', cube[:, :, :].round(3).tolist())
# ---- plants shade themselves
def own(k):
    out = []
    for d in plants[k]:
        P_, T_ = d['p'], d['t']; z0 = 0; F = 60; P2 = np.concatenate([P_, A([[-F, -F, z0], [F, -F, z0], [F, F, z0], [-F, F, z0]], np.float32)]); T2 = np.concatenate([T_, A([[0, 1, 2], [0, 2, 3]]) + len(P_)]); rays.setup(P2, T2); n = d['n'].astype(float); X, Y = basis(n); rot = np.random.default_rng(5).random((len(P_), 2)); s = np.zeros(len(P_)); m = 40; big = P_[:, 2].max() > 2
        for j in range(m): dr = cosdirs(n, X, Y, j, m, rot); q, tf, _ = hit(P_ + n * .03, dr); s += (q < 0) | (q >= len(T_)) | (tf > 2.2)
        s /= m; e = np.concatenate([T_[:, [0, 1]], T_[:, [1, 2]], T_[:, [2, 0]]]); a = np.bincount(e[:, 0], s[e[:, 1]], len(s)); c = np.bincount(e[:, 0], minlength=len(s)); s = s * .6 + .4 * a / np.maximum(c, 1); out.append(s.astype(np.float32))
    return k, out
OWN = dict(pool(own, list(plants))); say('plants')
pickle.dump(dict(V=V.astype(np.float32), ground=sm.astype(np.float32), gbox=LB, gres=LR, air=AR.astype(np.float32), abox=(gl, gs, gd), cube=cube, own=OWN, skyup=SKYUP, open=np.stack([SKYUP[k] * .92 + (sunc[k] * SUN[k][2] if k == 2 else 0) for k in range(3)]), sun=SUN, sunc=sunc), open(work('light.pkl'), 'wb'), 4); say('done')
