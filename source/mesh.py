"""Turns polygons into triangles with corner normals, material numbers and tints."""
import numpy as np

MATS = ['rock', 'rockwarm', 'stone', 'log', 'logend', 'wood', 'greywood', 'shingle', 'char', 'red', 'green', 'blue', 'cream', 'rust', 'metal', 'rope', 'cloth', 'bark', 'deadbark', 'birch', 'grass', 'reed', 'berry', 'crow', 'fur',
        'snow', 'icicle', 'glow', 'lampglow', 'fire', 'hill', 'needle', 'needlesnow', 'farsnow']
MID = {m: i for i, m in enumerate(MATS)}

def tris(v, ls, lt, li, mat, tint, smooth, flip=False):
    """polygons -> dict(p, n, t, m, r): shared corners where a face is smooth, own corners where it is flat"""
    v = np.asarray(v, float); F = len(ls)
    k = np.repeat(np.arange(F), lt - 2); first = np.cumsum(np.r_[0, (lt - 2)[:-1]]); j = np.arange(len(k)) - first[k] + 1
    a, b, c = ls[k], ls[k] + j, ls[k] + j + 1                    # loop numbers of a fan
    if flip: b, c = c, b
    L = np.stack([a, b, c], 1); T = li[L]
    e = np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]])
    fn = np.stack([np.bincount(k, e[:, i], F) for i in range(3)], 1); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    vn = np.zeros_like(v); sk = smooth[k]
    for i in range(3):
        for q in range(3): vn[:, q] += np.bincount(T[sk, i], e[sk, q], len(v))
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    lp = np.repeat(np.arange(F), lt); vi = li                     # one entry per loop
    tq = np.round(np.clip(tint, 0, 1) * 255).astype(np.int64)
    key = np.where(smooth[lp], vi.astype(np.int64) * 64 * 256 + mat[lp] * 256 + tq[lp], (1 << 52) + np.arange(len(lp)))
    # flat faces that share a plane, colour and corner may share it too: leave that to weld() below
    u, ix, inv = np.unique(key, return_index=True, return_inverse=True)
    p = v[vi[ix]]; n = np.where(smooth[lp[ix]][:, None], vn[vi[ix]], fn[lp[ix]])
    pos = np.zeros(len(li), np.int64); pos[:] = inv
    t = pos[L]; ok = np.linalg.norm(e, axis=1) > 1e-10
    return dict(p=p.astype(np.float32), n=n.astype(np.float32), t=t[ok].astype(np.int64), m=mat[lp[ix]].astype(np.uint8), r=tint[lp[ix]].astype(np.float32))

def bevelled(v, ls, lt, li, mat, tint, flip=False):
    """Cut stone: the narrow worn edges borrow the corners of the big faces beside them, so they look rounded and cost little.
    Colour and tint of a triangle are read from its last corner, so every worn edge keeps one corner of its own."""
    v = np.asarray(v, float); F = len(ls); lp = np.repeat(np.arange(F), lt); edge = tint > .70
    k = np.repeat(np.arange(F), lt - 2); first = np.cumsum(np.r_[0, (lt - 2)[:-1]]); j = np.arange(len(k)) - first[k] + 1
    a, b, c = ls[k], ls[k] + j, ls[k] + j + 1
    if flip: b, c = c, b
    T = li[np.stack([a, b, c], 1)]; e = np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]); fn = np.stack([np.bincount(k, e[:, i], F) for i in range(3)], 1); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    host = np.full(len(v), -1); big = ~edge[lp]; host[li[big]] = np.nonzero(big)[0]              # a loop of a big face at each point
    own = np.arange(len(li)); red = own.copy(); e_ = np.nonzero(edge[lp])[0]; h = host[li[e_]]; ok = h >= 0; red[e_[ok]] = h[ok]
    red[ls] = ls                                              # first corner of each face stays its own and closes every triangle
    u, inv = np.unique(red, return_inverse=True); n = fn[lp[u]].copy(); q = np.nonzero(edge[lp[u]])[0]; h = host[li[u[q]]]; n[q[h >= 0]] = fn[lp[h[h >= 0]]]
    t = np.stack([inv[b], inv[c], inv[a]], 1); ok = np.linalg.norm(e, axis=1) > 1e-10
    return dict(p=v[li[u]].astype(np.float32), n=n.astype(np.float32), t=t[ok].astype(np.int64), m=mat[lp[u]].astype(np.uint8), r=tint[lp[u]].astype(np.float32))

def from_mb(mb):
    """a mesh builder from lib.py -> dict"""
    lt = np.array([len(f) for f in mb.F]); li = np.concatenate([np.asarray(f) for f in mb.F]); ls = np.r_[0, np.cumsum(lt)[:-1]]
    return tris(np.concatenate(mb.V), ls, lt, li, np.array([MID[m] for m in mb.mat]), np.array(mb.tint, float), np.array(mb.sm, bool))

def from_obj(o):
    n = len(o['ls']); m = np.array([MID.get(x, 0) for x in o['mats']])[np.minimum(o['mi'], len(o['mats']) - 1)]
    t = o['at'].get('tint'); tint = np.full(n, .5) if t is None or t[0] != 'FACE' else t[1].astype(float)
    st = np.isin(m, [MID['rock'], MID['rockwarm'], MID['stone']]) & ~o['sm']; out = []
    for sel, fn in ((st, 1), (~st, 0)):
        if not sel.any(): continue
        ls, lt = o['ls'][sel], o['lt'][sel]; li = o['li'][np.repeat(ls - np.r_[0, np.cumsum(lt)[:-1]], lt) + np.arange(lt.sum())]; ls = np.r_[0, np.cumsum(lt)[:-1]]
        out.append(bevelled(o['v'], ls, lt, li, m[sel], tint[sel], o['flip']) if fn else tris(o['v'], ls, lt, li, m[sel], tint[sel], o['sm'][sel], o['flip']))
    return join(out)

def join(L):
    o = 0; T = []
    for d in L: T.append(d['t'] + o); o += len(d['p'])
    r = {k: np.concatenate([d[k] for d in L]) for k in L[0] if k != 't'}; r['t'] = np.concatenate(T); return r

def take(d, keep):
    """only some triangles, corners tidied"""
    t = d['t'][keep]; u, inv = np.unique(t, return_inverse=True)
    return dict({k: d[k][u] for k in d if k != 't'}, t=inv.reshape(-1, 3))

def split(d, lim):
    """cut long triangles in halves so that light has corners to live on; lim: longest edge allowed, per triangle"""
    for _ in range(9):
        p, t = d['p'], d['t']; e = np.stack([np.linalg.norm(p[t[:, (i + 1) % 3]] - p[t[:, i]], axis=1) for i in range(3)], 1)
        L = lim(p[t].mean(1)) if callable(lim) else lim; big = e.max(1) > L
        if not big.any(): break
        i = e[big].argmax(1); q = t[big]; r = np.arange(len(q)); a, b, c = q[r, i], q[r, (i + 1) % 3], q[r, (i + 2) % 3]
        lo, hi = np.minimum(a, b), np.maximum(a, b); u, ix, inv = np.unique((lo * 10 ** 7 + hi) * 40000 + d['m'][q[:, 2]].astype(np.int64) * 256 + np.round(d['r'][q[:, 2]] * 255).astype(np.int64), return_index=True, return_inverse=True); m = len(p) + inv; A, B = a[ix], b[ix]
        new = {}
        for k in d:
            if k == 't': continue
            x = d[k]; new[k] = np.concatenate([x, x[A] if k == 'm' else ((x[A].astype(float) + x[B]) / 2).astype(x.dtype)])
        nn = new['n']; nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
        last = q[:, 2]                                        # the corner that carries the colour stays last; a new corner takes its colour
        for x in ('m', 'r'): new[x][m] = d[x][last]
        t1, t2 = np.stack([a, m, c], 1), np.stack([m, b, c], 1); out = []
        for z in (t1, t2):
            w = np.where((z == last[:, None]).any(1), (z == last[:, None]).argmax(1), (z == m[:, None]).argmax(1)); rr = np.arange(len(z)); out.append(np.stack([z[rr, (w + 1) % 3], z[rr, (w + 2) % 3], z[rr, w]], 1))
        new['t'] = np.concatenate([t[~big]] + out); d = new
    return d

def turn(d, which):
    """turns some triangles round; they get corners of their own"""
    t = d['t'].copy(); w = np.nonzero(which)[0]
    if not len(w): return d
    u, inv = np.unique(t[w], return_inverse=True); n = len(d['p']); new = {k: np.concatenate([d[k], d[k][u] * (-1 if k == 'n' else 1)]).astype(d[k].dtype) for k in d if k != 't'}; q = n + inv.reshape(-1, 3); t[w] = q[:, [1, 0, 2]]; return dict(new, t=t)
