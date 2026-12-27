"""Trees and undergrowth in up to four levels of detail, grown from the same seeds as the pictures."""
import sys, math, random
from paths import work
import numpy as np
import lib, trees
from lib import MB, TAU
from mesh import from_mb

class Null:
    def add(s, *a, **k): pass

def lite_frond(mb, R, o, a, L, drop, load, u, lod, k):
    ca, sa = math.cos(a), math.sin(a); lift = .10 + .28 * u; Q = random.Random(k)
    def P(t, w, dz=0): r = L * t; z = L * (lift * t - drop * t ** 1.7) - abs(w) * .42 + dz; return (o[0] + ca * r - sa * w, o[1] + sa * r + ca * w, o[2] + z)
    W = lambda t: L * .30 * math.sin(math.pi * min(1, .16 + t * .80)) ** .8 + .03
    def leaf(n, k, dz, mat, tint, wob, t0=0., puff=0.):
        V = []; F = []; T = []; tt = [t0 + (1 - t0) * i / n for i in range(n + 1)]
        for i, t in enumerate(tt): V.append(P(t * (k if mat == 'needlesnow' else 1), 0, dz + puff * (1 if 0 < i < n else .15)))
        for s in (-1, 1):
            tip = []; nt = []
            for i in range(n):
                t = tt[i]; w = W(t) * k * Q.uniform(1 - wob, 1 + wob); f = min(1.03, t + (.16 + .05 * Q.random()) * (1 - t0) * 5 / max(4, n))
                tip.append(len(V)); V.append(P(f, s * w, dz - (.03 if puff else 0))); t2 = (tt[i] + tt[i + 1]) / 2; nt.append(len(V)); V.append(P(min(1, t2 + .07), s * W(t2) * k * .50, dz))
            for i in range(n):
                q = [(i, tip[i], nt[i]), (i, nt[i], i + 1)] + ([(i + 1, nt[i], tip[i + 1])] if i < n - 1 else [])
                for f in q: F.append(f if s < 0 else f[::-1])
        mb.add(V, F, mat, min(1, max(0, tint + Q.uniform(-.14, .14))), True)
    def kite(k, dz, mat, tint, t0, wide):
        w = W(.42) * k * wide; V = [P(t0, 0, dz), P(.52 * k, -w, dz), P(k, 0, dz), P(.52 * k, w, dz)]; mb.add(V, [(0, 1, 2), (0, 2, 3)], mat, tint, True)
    snow = min(.95, .42 + load * .55); puff = .05 + .11 * load * min(1, L); st = min(1, .35 + load * .6)
    if lod == 0:
        n = 4 if L > .8 else 3
        leaf(n, .98, 0, 'needle', .42, .30)
        if load > .22: leaf(n, snow, .025, 'needlesnow', st, .22, max(0, Q.uniform(-.1, .38)), puff)
    elif lod == 1:
        leaf(2, 1.0, 0, 'needle', .42, .22)
        if load > .22: leaf(2, snow, .03, 'needlesnow', st, .15, max(0, Q.uniform(-.1, .3)), puff)
    else:
        leaf(1, 1.04, 0, 'needle', .42, .15)
        if load > .22: leaf(1, min(1, snow * 1.1), .035, 'needlesnow', st, .1, max(0, Q.uniform(-.1, .22)), puff)

def spruce(seed, lod, **h):
    """the same tree as trees.spruce, with lighter fronds"""
    if lod == 3: return far_spruce(seed, **h)
    keep = trees.frond; cnt = [0]
    def fr(mb, R, o, a, L, drop, load, u, fine=1):
        keep(Null(), R, o, a, L, drop, load, u, fine); cnt[0] += 1            # spends the same random numbers
        if lod == 2:
            if cnt[0] % 3 == 0: return
            L *= 1.05
        lite_frond(mb, R, o, a, L, drop, load, u, lod, seed * 1000 + cnt[0])
    trees.frond = fr; tb = MB.tube
    def tube(s, P, R, n=8, mat='wood', caps=True, tint=None, smooth=True, capmat=None, squash=1.):
        P = np.asarray(P, float); R = np.broadcast_to(np.asarray(R, float), (len(P),)); r = R.max()
        if lod == 1 and r < .04 and mat == 'bark': return s
        if lod == 2 and r < .06: return s
        st = (1, 2, 4)[lod] if len(P) > 4 else 1; ix = np.unique(np.r_[np.arange(0, len(P), st), len(P) - 1])
        return tb(s, P[ix], R[ix], max(3, min(n, (7, 5, 3)[lod])), mat, False, tint, smooth, None, squash)
    MB.tube = tube
    try: return trees.spruce(seed, **h)
    finally: trees.frond = keep; MB.tube = tb

def far_spruce(seed, H=12., bare=.22, spread=.165, load=.6, ragged=.3, droop=1., gap=1., bend=.03):
    """ragged skirts, one over the other, each with a torn sheet of snow on top"""
    R = random.Random(seed); mb = MB(); n = max(9, min(13, round(H * .85))); z0 = bare * H; w = 7
    mb.tube([(0, 0, 0), (0, 0, z0 + .12 * H)], [.02 * H, .012 * H], 3, 'bark', False, .4)
    for i in range(n):
        u = i / n; zc = z0 + (H - z0) * u ** .94; tall = (H - z0) / n; r = (spread * H * (1 - u) ** .82 * 1.10 + .10) * R.uniform(.84, 1.14); a0 = R.uniform(0, TAU); da = TAU / (w * 2)
        tip = [R.uniform(.62, 1.22) for _ in range(w)]; ox, oy = (R.uniform(-.12, .12) * r for _ in range(2)); top = min(H + .3, zc + tall * 1.35)
        def ring(k, dz, inner):
            V = [(0, 0, top + dz)]
            for j in range(w * 2):
                out = j % 2 == 0; q = r * k * (tip[j // 2] if out else inner * (.8 + .4 * R.random())); a = a0 + da * j
                V.append((ox + q * math.cos(a), oy + q * math.sin(a), zc + dz - (.36 * q * droop if out else -.10 * tall) + (1 - k) * tall * 1.42))
            return V
        F = [(0, 1 + j, 1 + (j + 1) % (w * 2)) for j in range(w * 2)]
        mb.add(ring(1., 0, .50), F, 'needle', .38, True)
        if load > .22: V = ring(.52 + .30 * load, .05 * tall + .03, .42); mb.add(V, [f for f in F if R.random() > ragged * .5], 'needlesnow', min(1, .35 + load * .6), True)
    return mb

def thin(fn, lod, *a, rmin=0., seg=1, sides=9, **k):
    """any other plant, with fewer sides and without its finest twigs"""
    tb = MB.tube
    def tube(s, P, R, n=8, mat='wood', caps=True, tint=None, smooth=True, capmat=None, squash=1.):
        P = np.asarray(P, float); R = np.broadcast_to(np.asarray(R, float), (len(P),))
        if R.max() < rmin: return s
        ix = np.unique(np.r_[np.arange(0, len(P), seg), len(P) - 1]) if len(P) > 3 else np.arange(len(P))
        return tb(s, P[ix], R[ix], max(3, min(n, sides)), mat, caps and R.max() > .03, tint, smooth, capmat, squash)
    MB.tube = tube
    try: return fn(*a, **k)
    finally: MB.tube = tb

def library(SPH, HAB):
    """name -> list of (mesh, distance up to which it is used)"""
    rt = random.Random(5); out = {}
    def habit(i):
        h = dict(HAB[(i * 3 + i // 7) % 7]); small = SPH[i] < 6; h['spread'] *= rt.uniform(.93, 1.08) * (1.3 if small else 1); h['bare'] = .04 if small else rt.uniform(.08, .34); h['H'] = SPH[i]; return h
    for i in range(len(SPH)): h = habit(i); out[f'spruce{i}'] = [from_mb(spruce(100 + i, l, **h)) for l in range(4)]
    for i, H in enumerate((6, 9, 11, 7.5, 4.5)): out[f'snag{i}'] = [from_mb(thin(trees.snag, 0, 100 + i, H=H, sides=6)), from_mb(thin(trees.snag, 1, 100 + i, H=H, sides=4, seg=2, rmin=.03)), from_mb(thin(trees.snag, 1, 100 + i, H=H, sides=3, seg=4, rmin=.05))]
    for i, H in enumerate((6, 7.5, 5, 8.2)): out[f'birch{i}'] = [from_mb(thin(trees.birch, 0, 100 + i, H=H, sides=5, seg=2)), from_mb(thin(trees.birch, 1, 100 + i, H=H, sides=3, seg=2, rmin=.0075)), from_mb(thin(trees.birch, 2, 100 + i, H=H, sides=3, seg=4, rmin=.016))]
    for i in range(3): out[f'rosehip{i}'] = [from_mb(thin(trees.brush, 0, 100 + i, berries=True, sides=3, seg=2))]
    for i in range(2): out[f'twigs{i}'] = [from_mb(thin(trees.brush, 0, 100 + i, berries=False, S=1.25, sides=3, seg=2))]
    gs = [rt.uniform(.5, .85) for _ in range(6)]
    def soft(mb): mb.sm = [True] * len(mb.sm); return mb
    for i in range(6): out[f'grass{i}'] = [from_mb(soft(trees.grass(100 + i, S=gs[i]))), from_mb(soft(trees.grass(100 + i, n=11, S=gs[i])))]
    for i in range(4): out[f'reeds{i}'] = [from_mb(thin(trees.reeds, 0, 100 + i, sides=3))]
    for i, L in enumerate((6, 4.6)): out[f'fallen{i}'] = [from_mb(thin(trees.fallen, 0, 100 + i, L=L, sides=7))]
    for i, (r, h) in enumerate(((.3, .55), (.24, .7), (.36, .4))): out[f'stump{i}'] = [from_mb(trees.stump(100 + i, r=r, h=h))]
    return out

if __name__ == '__main__':
    import pickle, time
    t = time.time(); g = pickle.load(open(work('geom.pkl'), 'rb')); L = library(g['SPH'], g['HAB'])
    for k, v in L.items(): print(k, [(len(d['t']), len(d['p'])) for d in v])
    pickle.dump(L, open(work('plants.pkl'), 'wb'), 4); print(round(time.time() - t, 1), 's')
