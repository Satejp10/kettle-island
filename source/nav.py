"""Step 4: where one can walk (nav.pkl). Floors come from the snow and from boards; walls, rocks and trunks take room away."""
import sys, pickle, time, math
from paths import work
import numpy as np
from collections import deque
from scipy import ndimage as ndi
from mesh import MID, from_obj, join
from lib import ss, curve
t0 = time.time(); A = np.array
g = pickle.load(open(work('geom.pkl'), 'rb')); w = pickle.load(open(work('world.pkl'), 'rb')); X0, Y0, X1, Y1, R0 = w['box']; S = w['S'].astype(float)
C = .1; B = (-47., -27., 51., 46.); nx, ny = int(round((B[2] - B[0]) / C)) + 1, int(round((B[3] - B[1]) / C)) + 1; xs = B[0] + C * np.arange(nx); ys = B[1] + C * np.arange(ny); GX, GY = np.meshgrid(xs, ys)
ground = np.maximum(ndi.map_coordinates(ndi.gaussian_filter(S, 1.5), [(GY - Y0) / R0, (GX - X0) / R0], order=1), .0)
def points(d, step=.05, sel=None):
    """points spread evenly over triangles"""
    p = d['p'][d['t']].astype(float); p = p if sel is None else p[sel]; e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]; L = np.maximum(np.maximum(np.linalg.norm(e1, axis=1), np.linalg.norm(e2, axis=1)), np.linalg.norm(e2 - e1, axis=1)); n = np.clip(np.ceil(L / step).astype(int), 1, 200); out = []
    for k in np.unique(n):
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing='ij'); m = i + j <= k; u, v = i[m] / k, j[m] / k; q = n == k; out.append((p[q, None, 0] + e1[q, None] * u[None, :, None] + e2[q, None] * v[None, :, None]).reshape(-1, 3))
    return np.concatenate(out) if out else np.zeros((0, 3))
ij = lambda p: (np.round((p[:, 1] - B[1]) / C).astype(int), np.round((p[:, 0] - B[0]) / C).astype(int))
inside = lambda i, j: (i >= 0) & (i < ny) & (j >= 0) & (j < nx)
# ---- boards one can stand on
FL = {}
WALK = ('steps0', 'steps1', 'bridge', 'dock', 'station', 'cabin', 'boathouse')
objs = {o['name']: o for o in g['objs']}
for k in WALK:
    d = from_obj(objs[k]); t = d['t']; p = d['p'][t]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); a = np.linalg.norm(n, axis=1); nz = n[:, 2] / np.maximum(a, 1e-9); sel = (nz > .72) & (d['m'][t[:, 2]] == MID['greywood']) & (a > .02)
    q = points(d, .05, sel); i, j = ij(q); m = inside(i, j); h = np.full((ny, nx), -9.); np.maximum.at(h, (i[m], j[m]), q[m, 2])
    if k == 'cabin': h[h > 5.6] = -9
    if k == 'station': h[h > 10.2] = -9
    gap = ndi.grey_closing(h, size=(7, 7) if k in ('bridge', 'dock') else (5, 5)); h = np.where(h < -5, np.where(gap > -5, gap, h), h); FL[k] = h; print(k, int((h > -5).sum()), 'cells', h[h > -5].min().round(2), h.max().round(2))
# ---- everything solid as a cloud of points, kept as small cubes of room
nz = 150; zz0 = -.5; occ = np.zeros((nz, ny, nx), bool)
for name, kd, d in w['solid']:
    if name in ('wires', 'crows', 'mast') and name != 'mast': continue
    q = points(d); i, j = ij(q); z = np.floor((q[:, 2] - zz0) / C).astype(int); m = inside(i, j) & (z >= 0) & (z < nz); occ[z[m], i[m], j[m]] = True
SPH = g['SPH']; block = np.zeros((ny, nx), bool)
def disc(x, y, r, dst=None):
    i0, i1, j0, j1 = int((y - r - B[1]) / C), int((y + r - B[1]) / C) + 2, int((x - r - B[0]) / C), int((x + r - B[0]) / C) + 2; i0, j0 = max(i0, 0), max(j0, 0); s = (slice(i0, max(i0, i1)), slice(j0, max(j0, j1))); block[s] |= np.hypot(GX[s] - x, GY[s] - y) < r
for k, Ms in w['near'].items():
    for M in Ms:
        x, y, s = M[0, 3], M[1, 3], np.linalg.norm(M[:3, 2])
        if k.startswith('spruce'): H = SPH[int(k[6:])] * s; r = .016 * H + .05 + .28 if H > 6 else .20 * H * .42 + .2
        elif k.startswith(('snag', 'birch')): r = .22
        elif k.startswith('stump'): r = .34
        elif k.startswith(('rosehip', 'twigs')): r = .28
        elif k.startswith('fallen'):
            for q in np.linspace(0, 5.2, 14): v = M[:3, :3] @ A([q, 0, 0]); disc(x + v[0], y + v[1], .3)
            continue
        else: continue
        disc(x, y, r)
R = .26; k = int(round(R / C)); yy, xx = np.mgrid[-k:k + 1, -k:k + 1]; ker = np.hypot(yy, xx) <= R / C + .3
fat = np.stack([ndi.binary_dilation(o, ker) if o.any() else o for o in occ]); cum = np.concatenate([np.zeros((1, ny, nx), np.int32), np.cumsum(fat, 0, dtype=np.int32)]); blk = ndi.binary_dilation(block, ker)
def room(h, lo=.50, hi=1.70):
    a = np.clip(np.floor((h + lo - zz0) / C).astype(int), 0, nz); b = np.clip(np.floor((h + hi - zz0) / C).astype(int), 0, nz); I, J = np.indices(h.shape); return (cum[b, I, J] - cum[a, I, J]) == 0
LAY = [('ground', ground)] + list(FL.items()); OKL = []
for k_, h in LAY: m = (h > -5) & room(h) & (~blk if k_ == 'ground' else True); OKL.append(m)
# low stones: step over them if they are low, go round them if not (their tops lift the floor a little)
low = np.full((ny, nx), 0.); 
print('rooms', '%.1fs' % (time.time() - t0), flush=True)
# ---- three places where stairs meet boards: a hand-laid strip joins them (points: x, y, floor)
stM = next(o['M'] for o in g['objs'] if o['name'] == 'station'); sw = lambda x, y, z: tuple((stM @ A([x, y, z, 1]))[:3])
JOIN = [([(10.45, -5.3, 1.02), (10.2, -4.6, 1.10), (9.75, -4.15, 1.42), (9.75, -3.7, 1.62)], .22), ([(-1.9, 9.45, 7.3), (-2.0, 9.75, 7.6), sw(3.75, -2.2, .0)], .24), ([sw(3.75, -2.2, .0), sw(3.66, -2.2, -.05), sw(2.1, -2.2, 1.24), sw(1.4, -2.2, 1.39), sw(.6, -2.2, 1.39)], .20),
        ([sw(3.75, -2.2, .0), (-1.35, 10.9, 7.6), (-1.55, 11.6, 7.65), (-1.9, 12.3, 7.7)], .24)]
HJ = np.full((ny, nx), -9.); DJ = np.full((ny, nx), 9.)
for P_, r in JOIN:
    c = curve(P_, .03); from scipy.spatial import cKDTree; q, i_ = cKDTree(c[:, :2]).query(np.stack([GX.ravel(), GY.ravel()], 1), distance_upper_bound=r); m = np.isfinite(q); u = np.nonzero(m)[0]; bet = q[u] < DJ.ravel()[u]; u = u[bet]; HJ.ravel()[u] = c[i_[u], 2]; DJ.ravel()[u] = q[u]
    for name, kd, d in w['solid']:
        z = points(d, .08); dd, k2 = cKDTree(c[:, :2]).query(z[:, :2], distance_upper_bound=r); v = np.isfinite(dd); v[v] &= (z[v, 2] > c[k2[v], 2] + .55) & (z[v, 2] < c[k2[v], 2] + 1.6)
        if v.any(): print('  strip', [tuple(np.round(q, 1)) for q in P_][:2], 'passes', name, int(v.sum()), z[v].mean(0).round(2))
LAY.append(('strips', HJ)); OKL.append(HJ > -5)
H = np.stack([h for _, h in LAY]); M = np.stack(OKL); seen = np.zeros(M.shape, bool); start = (int(round((-22.4 - B[1]) / C)), int(round((3.6 - B[0]) / C))); dq = deque([(0, *start)]); seen[(0, *start)] = True; nl = len(LAY)
Hl, Ml, Sl = H.tolist(), M.tolist(), seen.tolist()
while dq:
    l, i, j = dq.popleft(); h = Hl[l][i][j]
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        a, b = i + di, j + dj
        if not (0 <= a < ny and 0 <= b < nx): continue
        for q in range(nl):
            if Ml[q][a][b] and not Sl[q][a][b] and abs(Hl[q][a][b] - h) < (.135 if l == q == 0 else .42): Sl[q][a][b] = True; dq.append((q, a, b))
seen = A(Sl); print('reached per layer', {k: int(s.sum()) for (k, _), s in zip(LAY, seen)}, '%.1fs' % (time.time() - t0)); two = seen.sum(0) > 1; dif = np.where(seen, H, -99).max(0) - np.where(seen, H, 99).min(0); print('cells with two floors', int((two & (dif > .5)).sum()))
top = np.where(seen, H, -99.).max(0); ok = seen.any(0); lab, n = ndi.label(ok); ok = lab == lab[start]
hole = ndi.binary_closing(ok, iterations=1) & ~ok; f = np.where(ok, top, 0); wgt = ndi.gaussian_filter(ok.astype(float), 1.6); flo = np.where(ok, ndi.gaussian_filter(f, 1.6) / np.maximum(wgt, 1e-3), 0); board = np.zeros((ny, nx), bool)
for q in range(1, nl): board |= seen[q] & (H[q] >= top - .02)
flo = np.where(ok & ~ndi.binary_dilation(board, iterations=3), top, flo)
idx = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True); flo = flo[tuple(idx)]                       # floors go on under walls, so sliding along them is smooth
sd = np.where(ok, ndi.distance_transform_edt(ok), -ndi.distance_transform_edt(~ok) + 1) * C; sd = ndi.gaussian_filter(np.clip(sd, -1.2, 1.2), .7)
edge = np.minimum(np.minimum(GX - B[0], B[2] - GX), np.minimum(GY - B[1], B[3] - GY)) - .3; sd = np.minimum(sd, edge)
pickle.dump(dict(box=B, C=C, sd=sd.astype(np.float32), z=flo.astype(np.float32), ok=ok, board=board), open(work('nav.pkl'), 'wb'), 4)
from PIL import Image
im = np.stack([np.where(ok, np.clip(flo / 11 * 200 + 40, 0, 255), 0), np.where(ok, 120, 0) + board * 120, np.where(ok, 160, 40)], 2).clip(0, 255).astype(np.uint8)[::-1]; Image.fromarray(im).save(work('nav.png'))
P = lambda x, y: (ok[int(round((y - B[1]) / C)), int(round((x - B[0]) / C))], flo[int(round((y - B[1]) / C)), int(round((x - B[0]) / C))])
ref = {}
import re
for nme, x, y in (('dock end', 11.2, -9.6), ('terrace by the cabin', 6.4, 2.2), ('camp', -12.0, -1.0), ('woodshed front', -1.4, 3.0), ('hill by the hut', -2.6, 10.4), ('hut stairs top', -3.1, 11.2), ('hut deck', -5.2, 9.7), ('middle of the bridge', 6.95, 22.6), ('far shore', 6.6, 29.5), ('forest path end', 2.6, 39.0), ('wolf', 24.4, 7.6), ('boathouse inside', 17.0, .9), ('ruin', -12.2, 2.6), ('ice hole', -8.6, -10.8), ('porch', 6.0, 4.0), ('west islet', -24, 0)): r = P(x, y); print(f'{nme:22s}', bool(r[0]), round(float(r[1]), 2))
a, b, c, e = [int(v) for v in ((-22 - B[0]) / C, (24 - B[0]) / C, (-13 - B[1]) / C, (30 - B[1]) / C)]; top2 = np.where(M.any(0), 1, 0); cr = np.stack([top2 * 70, top2 * 60 + ok * 60, ok * 200 + 30], 2)
for q, col in ((1, (255, 200, 60)), (2, (255, 200, 60)), (3, (255, 160, 60)), (4, (255, 90, 90)), (5, (90, 255, 90)), (6, (255, 255, 120)), (7, (200, 120, 255)), (8, (255, 255, 255))): cr[(H[q] > -5) & M[q]] = A(col) * .6; cr[seen[q]] = col
for r, y in ((l, k) for l, k in ()): pass
Image.fromarray(cr[c:e, a:b][::-1].clip(0, 255).astype(np.uint8)).resize(((b - a) * 3, (e - c) * 3), 0).save(work('nav2.png'))
print('done %.1fs' % (time.time() - t0))
