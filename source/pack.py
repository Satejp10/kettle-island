"""Step 5: squeezes everything into one picture file the page can load (docs/world.png)."""
import json, os, pickle, struct, sys, zlib, math
from paths import work, site
import numpy as np
from scipy import ndimage as ndi
from mesh import MATS, MID, join, take
from mats import P as PAL
A = np.array
w = pickle.load(open(work('world.pkl'), 'rb')); l = pickle.load(open(work('light.pkl'), 'rb')); nav = pickle.load(open(work('nav.pkl'), 'rb')); plants = pickle.load(open(work('plants.pkl'), 'rb')); g = pickle.load(open(work('geom.pkl'), 'rb'))
OUT = []; HEAD = dict(cols=[]); SIZES = {}
def col(name, a, bits=8, step=1, grid=None):
    """one column of whole numbers. step: 0 as it is, 1 difference to the one before, 2 difference on a sheet (grid = its width)"""
    a = np.asarray(a).astype(np.int64).ravel(); M = (1 << bits) - 1; n = len(a)
    if step == 1: d = np.diff(np.r_[0, a])
    elif step == 2: q = np.pad(a.reshape(-1, grid), ((1, 0), (1, 0))); d = (q[1:, 1:] - q[1:, :-1] - q[:-1, 1:] + q[:-1, :-1]).ravel()
    else: d = a
    if step: h = 1 << (bits - 1); d = (d + h & M) - h; d = np.where(d < 0, -2 * d - 1, 2 * d)
    b = b''.join(((d >> s) & 255).astype(np.uint8).tobytes() for s in range(bits - 8, -1, -8)); OUT.append(b); HEAD['cols'].append([name, n, bits, step, grid or 0]); SIZES[name] = len(zlib.compress(b, 6))
def oct_(n):
    n = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9); x, y = n[:, 0].copy(), n[:, 1].copy(); m = n[:, 2] < 0
    x[m], y[m] = (1 - np.abs(n[m, 1])) * np.where(n[m, 0] >= 0, 1, -1), (1 - np.abs(n[m, 0])) * np.where(n[m, 1] >= 0, 1, -1); return np.clip(np.round((np.stack([x, y], 1) * .5 + .5) * 254), 0, 254).astype(int)
def order(t, n):
    """corners in order of first use; returns the order and the new triangles as distance below the highest corner so far"""
    u, first = np.unique(t.ravel(), return_index=True); o = u[np.argsort(first)]; re = np.full(n, -1); re[o] = np.arange(len(o)); f = re[t].ravel(); top = np.maximum.accumulate(np.r_[-1, f])[:-1] + 1; return o, top - f
q16 = lambda v, lo, ex: np.clip(np.round((v - lo) / ex * 65535), 0, 65535).astype(int)
AMAX = [.6, 1.9, 1.3]; LMAX = 5.0; enc = lambda v, m: np.clip(np.sqrt(np.clip(v, 0, m) / m) * 255 + .5, 0, 255).astype(int)
def cells(t, c, size): return np.lexsort((np.floor(c[:, 0] / size), np.floor(c[:, 1] / size)))
def grouped(p, t, size, split=(), keep=None):
    """triangles sorted into squares of land, big ones first inside each; returns new triangles and the table of squares"""
    v = p[t]; c = v.mean(1); a = np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1) / 2; k = np.floor(c[:, 0] / size).astype(int) * 1000 + np.floor(c[:, 1] / size).astype(int); s = np.sqrt(a) if keep is None else np.maximum(np.sqrt(a), keep * 9.); o = np.lexsort((-s, k)); t, k, s = t[o], k[o], s[o]; T = []
    for u in np.unique(k):
        i = np.nonzero(k == u)[0]; q = p[t[i]].reshape(-1, 3); lo, hi = q.min(0), q.max(0); T.append([int(i[0]), len(i), *[int(np.searchsorted(-s[i], -z)) for z in split], *[round(float(x), 2) for x in (*lo, *hi)]])
    return t, T
# ---- solid things
solid = join([d for *_, d in w['solid']]); V = l['V']; assert len(V) == len(solid['p']); t, HEAD['solid'] = grouped(solid['p'], solid['t'], 11., (.10, .05), solid['m'][solid['t'][:, 2]] == MID['snow']); o, f = order(t, len(solid['p'])); lo, hi = solid['p'].min(0), solid['p'].max(0); ex = hi - lo; HEAD['solidBox'] = [*lo.tolist(), *ex.tolist()]; HEAD['nSolid'] = [len(o), len(f)]
q = q16(solid['p'][o], lo, ex); [col(f's{k}', q[:, k], 16) for k in range(3)]; n = oct_(solid['n'][o]); col('sn0', n[:, 0]); col('sn1', n[:, 1]); col('sm', solid['m'][o]); col('sr', np.round(solid['r'][o] * 255))
for k in range(9): col(f'sa{k}', enc(V[o, k], AMAX[k // 3]))
col('sl', enc(V[o, 9], LMAX)); col('sf', enc(V[o, 10], LMAX)); col('si', f, 24, 0)
# ---- ground, two finenesses
glo, ghi = w['ground'][0]['v'].min(0), w['ground'][0]['v'].max(0); HEAD['groundBox'] = [*glo.tolist(), *(ghi - glo).tolist()]; HEAD['ground'] = []
for i, G in enumerate(w['ground']):
    v = np.clip(G['v'], glo, ghi); t, tab = grouped(v, G['t'], 13.); o, f = order(t, len(v)); q = q16(v[o], glo, ghi - glo); [col(f'g{i}{k}', q[:, k], 16) for k in range(3)]; col(f'g{i}i', f, 24, 0); HEAD['ground'].append(dict(n=len(o), ni=len(f), tab=tab))
# ---- far country
F = w['far']; t, HEAD['far'] = grouped(F['p'], F['t'], 260.); o, f = order(t, len(F['p'])); lo, ex = F['p'].min(0), np.ptp(F['p'], axis=0); HEAD['farBox'] = [*lo.tolist(), *ex.tolist()]; HEAD['nFar'] = [len(o), len(f)]; q = q16(F['p'][o], lo, ex); [col(f'f{k}', q[:, k], 16) for k in range(3)]; n = oct_(F['n'][o]); col('fn0', n[:, 0]); col('fn1', n[:, 1]); col('fm', F['m'][o]); col('fi', f, 24, 0)
# ---- plants: every size of every kind, then where they stand
ps, ns, ms, rs, os_, fs_ = [], [], [], [], [], []; HEAD['plants'] = []; nv = ni = nm = 0; MM = []
for k in plants:
    Ms = [(M, 0) for M in w['near'].get(k, [])] + [(M, 1) for M in w['farm'].get(k, [])]
    if not Ms: continue
    E = dict(k=k, lod=[], m=nm, near=len(w['near'].get(k, [])), n=len(Ms)); allp = np.concatenate([d['p'] for d in plants[k]]); lo = allp.min(0); ex = float(np.ptp(allp, axis=0).max()); E['box'] = [*[round(float(x), 4) for x in lo], round(ex, 5)]; E['top'] = round(float(allp[:, 2].max()), 2); E['rad'] = round(float(np.hypot(allp[:, 0], allp[:, 1]).max()), 2)
    for d, own in zip(plants[k], l['own'][k]):
        o, f = order(d['t'], len(d['p'])); ps.append(q16(d['p'][o], lo, ex)); ns.append(oct_(d['n'][o])); ms.append(d['m'][o]); rs.append(np.round(d['r'][o] * 255)); os_.append(enc(own[o], 1.)); fs_.append(f); E['lod'].append([nv, len(o), ni, len(f)]); nv += len(o); ni += len(f)
    for M, _ in Ms: MM.append(M[:3].ravel())
    nm += len(Ms); HEAD['plants'].append(E)
ps, ns = np.concatenate(ps), np.concatenate(ns); [col(f'p{k}', ps[:, k], 16) for k in range(3)]; col('pn0', ns[:, 0]); col('pn1', ns[:, 1]); col('pm', np.concatenate(ms)); col('pr', np.concatenate(rs)); col('po', np.concatenate(os_)); col('pi', np.concatenate(fs_), 16, 0)
MM = A(MM); col('mr', np.round(MM[:, [0, 1, 2, 4, 5, 6, 8, 9, 10]] * 4096) + 32768, 16, 0); [col(f'mt{k}', np.round((MM[:, 4 * k + 3] + 512) * 1024), 24, 0) for k in range(3)]; HEAD['nCopies'] = nm
# ---- crows, wolf, walker
bp, bn, bi, bv = [], [], [], 0; HEAD['beasts'] = {}; no = 0
for k, (d, own) in pickle.load(open(work('beasts.pkl'), 'rb')).items():
    o, f = order(d['t'], len(d['p'])); lo = d['p'].min(0); ex = float(np.ptp(d['p'], axis=0).max()); bp.append(np.c_[q16(d['p'][o], lo, ex), np.round(np.sqrt(own[o]) * 65535).astype(int)]); bn.append(np.c_[oct_(d['n'][o]), d['m'][o], np.round(d['r'][o] * 255).astype(int)]); bi.append(f); HEAD['beasts'][k] = dict(v=bv, nv=len(o), i=no, ni=len(f), box=[*[float(x) for x in lo], ex]); bv += len(o); no += len(f)
bp, bn = np.concatenate(bp), np.concatenate(bn); [col(f'b{k}', bp[:, k], 16) for k in range(4)]; [col(f'bn{k}', bn[:, k]) for k in range(4)]; col('bi', np.concatenate(bi), 16, 0)
# ---- sheets: snow height, marks, light on the ground, walking map
S = w['S'].astype(float); X0, Y0, X1, Y1, R0 = w['box']; HEAD['snow'] = dict(box=[X0, Y0], res=R0, w=S.shape[1], h=S.shape[0], lo=-1.0, step=1 / 4096); col('hs', np.clip(np.round((S + 1.0) * 4096), 0, 65535), 16, 2, S.shape[1])
from scipy.spatial import cKDTree
gy = Y0 + R0 * np.arange(S.shape[0]); gx = X0 + R0 * np.arange(S.shape[1]); f_ = w['fields']; near = cKDTree(w['ways']).query(np.stack(np.meshgrid(gx[::4], gy[::4]), -1).reshape(-1, 2))[0].reshape(len(gy[::4]), len(gx[::4])); near = ndi.zoom(near, (S.shape[0] / near.shape[0], S.shape[1] / near.shape[1]), order=1); ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
rock = f_['steep'] * ss(1.4, 2.6, near); worn = np.where(f_['PD'] < 2, f_['worn'], 0); col('hr', np.round(rock[::2, ::2] * 255), 8, 2, rock[::2, ::2].shape[1]); col('hw', np.round(worn * 63) * 4, 8, 2, worn.shape[1])
sm = l['ground'][:l['ground'].shape[0] // 2 * 2, :l['ground'].shape[1] // 2 * 2]; HEAD['gl'] = dict(box=l['gbox'], res=l['gres'], w=sm.shape[1], h=sm.shape[0]); a2 = ndi.uniform_filter(sm[..., :9], (2, 2, 1))[1::2, 1::2]; HEAD['gl'].update(aw=a2.shape[1], ah=a2.shape[0])
for k in range(9): col(f'ga{k}', enc(a2[..., k], AMAX[k // 3]), 8, 2, a2.shape[1])
col('gl', enc(sm[..., 9], LMAX), 8, 2, sm.shape[1]); col('gf', enc(sm[..., 10], LMAX), 8, 2, sm.shape[1])
gl, gs, gd = l['abox']; AR = l['air']; HEAD['air'] = dict(lo=[float(x) for x in gl], st=gs, dim=list(gd)); d = AR[..., 2:5] / np.maximum(AR[..., 0:1] + AR[..., 1:2], 1e-5); Z = lambda a: np.transpose(a, (2, 1, 0))
for k, v in (('al', enc(AR[..., 0], LMAX)), ('af', enc(AR[..., 1], LMAX)), ('ao', enc(AR[..., 5], 1.)), *[(f'ad{j}', np.round(d[..., j] * 127 + 128)) for j in range(3)]): col(k, Z(v), 8, 2, gd[0])
z = nav['z']; HEAD['nav'] = dict(box=[float(x) for x in nav['box']], res=nav['C'], w=z.shape[1], h=z.shape[0]); col('nz', np.round((z + .5) * 512), 16, 2, z.shape[1]); col('nd', np.round(np.clip(nav['sd'], -1.2, 1.2) / 1.2 * 127 + 128), 8, 2, z.shape[1]); col('nb', nav['board'] * 1, 8, 2, z.shape[1])
from PIL import Image
T = np.array(Image.open(work('tones.png')).convert('RGB')).reshape(-1, 3); [col(f'tone{k}', T[:, k], 8, 1) for k in range(3)]
r3 = lambda v: [round(float(x), 3) for x in v]
HEAD['stamps'] = [r3(s) for s in w['stamps']]; HEAD['amax'] = AMAX; HEAD['lmax'] = LMAX; HEAD['cube'] = l['cube'].round(4).tolist(); HEAD['open'] = l['open'].round(4).tolist(); HEAD['sunc'] = [x.round(4).tolist() for x in l['sunc']]; HEAD['sun'] = [x.round(5).tolist() for x in l['sun']]; HEAD['lights'] = w['lights']; HEAD['mats'] = MATS
HEAD['pal'] = [[*PAL[m][0], PAL[m][3], *PAL[m][1], PAL[m][4], *(PAL[m][5] or (1, 1, 1)), PAL[m][2]] if m in PAL else None for m in MATS]
js = json.dumps(HEAD, separators=(',', ':'), default=lambda v: v.tolist() if hasattr(v, 'tolist') else float(v)).encode(); raw = struct.pack('<I', len(js)) + js + b''.join(OUT); W = 4096; raw += b'\0' * (-len(raw) % W); rows = np.frombuffer(raw, np.uint8).reshape(-1, W); z = zlib.compress(np.c_[np.zeros((len(rows), 1), np.uint8), rows].tobytes(), 9)
ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d)); png = b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', W, len(rows), 8, 0, 0, 0, 0)) + b''.join(ch(b'IDAT', z[i:i + 1048576]) for i in range(0, len(z), 1048576)) + ch(b'IEND', b'')
open(site('world.png'), 'wb').write(png); import re; q = open(site('js/main.js'), encoding='utf-8').read(); open(site('js/main.js'), 'w', encoding='utf-8', newline='\n').write(re.sub(r'const WORLD = \d+;', f'const WORLD = {len(png)};', q))
G_ = {}
for k, v in SIZES.items(): G_[k[0] if k[:4] != 'tone' else 'tone'] = G_.get(k[0] if k[:4] != 'tone' else 'tone', 0) + v
print('file %.2f MB, raw %.1f MB, header %d KB' % (len(png) / 1e6, len(raw) / 1e6, len(js) / 1e3), {k: round(v / 1e3) for k, v in sorted(G_.items(), key=lambda q: -q[1])}); print({k: round(v / 1e3) for k, v in sorted(SIZES.items(), key=lambda q: -q[1])[:24]})
