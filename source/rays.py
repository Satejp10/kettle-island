"""Ray casting helpers on all four processors."""
import multiprocessing as mp, numpy as np
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
TAU = 2 * np.pi; G = {}
def setup(P, T):
    P = np.asarray(P, np.float32); T = np.asarray(T, np.int32); s = rtcs.EmbreeScene(); TriangleMesh(s, P, T)
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); G.update(s=s, P=P, T=T, n=n)
def basis(N):
    a = np.where(np.abs(N[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); X = np.cross(a, N); X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-9); return X, np.cross(N, X)
def cosdirs(N, X, Y, k, n, rot):
    u = ((k + .5) / n + rot[:, 0] / n) % 1; ph = TAU * ((k * .61803398875 + rot[:, 1]) % 1); s, z = np.sqrt(u), np.sqrt(1 - u); return X * (s * np.cos(ph))[:, None] + Y * (s * np.sin(ph))[:, None] + N * z[:, None]
def hit(o, d, far=None):
    a = (o.astype(np.float32), d.astype(np.float32)) + (() if far is None else (np.asarray(far, np.float32),)); r = G['s'].run(*a, query='INTERSECT', output=1); return r['primID'], r['tfar'], r
def clear(o, d, dist): return G['s'].run(o.astype(np.float32), d.astype(np.float32), np.asarray(dist, np.float32), query='OCCLUDED') == -1
def pool(fn, jobs, n=4):
    with mp.get_context('fork').Pool(n) as p: return p.map(fn, jobs, chunksize=1)
def _seen(a):
    P, N, n, seed = a; X, Y = basis(N); rot = np.random.default_rng(seed).random((len(P), 2)); ok = np.zeros(len(P), bool); o = P + N * .012
    for k in range(n):
        i = np.nonzero(~ok)[0]
        if not len(i): break
        d = cosdirs(N[i], X[i], Y[i], k, n, rot[i]); q, t, _ = hit(o[i], d); back = (q >= 0) & (np.einsum('ij,ij->i', G['n'][np.maximum(q, 0)], d) > 0); ok[i] = (q < 0) | ((t > 1.1) & ~back)
    return ok
def seen(d, n=36):
    """which triangles can be seen from outside"""
    p, t = d['p'], d['t']; c = p[t]; g = c.mean(1); N = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); ok = np.zeros(len(t), bool)
    pts = np.concatenate([g] + [g * .3 + c[:, i] * .7 for i in range(3)]); NN = np.tile(N, (4, 1)); B = 60000
    R = pool(_seen, [(pts[i:i + B], NN[i:i + B], n, i) for i in range(0, len(pts), B)]); return np.concatenate(R).reshape(4, -1).any(0)

def _open(a):
    P, N, n, seed = a; X, Y = basis(N); rot = np.random.default_rng(seed).random((len(P), 2)); ok = np.zeros(len(P)); o = P + N * .012
    for k in range(n): q, t, _ = hit(o, cosdirs(N, X, Y, k, n, rot)); ok += (q < 0) | (t > 1.1)
    return ok / n
def turned(d, n=20):
    """triangles whose outside is really their inside: closed in front, open behind"""
    p, t = d['p'], d['t']; c = p[t]; g = c.mean(1); N = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); B = 60000; f = lambda M: np.concatenate(pool(_open, [(g[i:i + B], M[i:i + B], n, i) for i in range(0, len(g), B)])); a, b = f(N), f(-N); return (b > .12) & (a < b * .25)
