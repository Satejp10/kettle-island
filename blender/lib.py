"""Mesh building helpers: everything is made from numbers, no image files."""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi

TAU = math.tau

# ---------- noise ----------
def _hash(ix, iy, seed):
    n = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 982451653) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0

def vnoise(x, y, seed=0):
    x = np.asarray(x, float); y = np.asarray(y, float)
    ix = np.floor(x); iy = np.floor(y)
    fx = x - ix; fy = y - iy
    ux = fx * fx * fx * (fx * (fx * 6 - 15) + 10); uy = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    ix = ix.astype(np.int64); iy = iy.astype(np.int64)
    a = _hash(ix, iy, seed); b = _hash(ix + 1, iy, seed); c = _hash(ix, iy + 1, seed); d = _hash(ix + 1, iy + 1, seed)
    return (a + (b - a) * ux) * (1 - uy) + (c + (d - c) * ux) * uy

def fbm(x, y, seed=0, oct=4, gain=.5):
    s = 0; a = 1; t = 0
    for o in range(oct):
        s = s + a * vnoise(np.asarray(x) * 2 ** o + 17.3 * o, np.asarray(y) * 2 ** o - 9.1 * o, seed + o); t += a; a *= gain
    return s / t          # 0..1

def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def poly_sd(P, x, y):
    """signed distance to polygon, positive inside"""
    P = np.asarray(P, float); x = np.asarray(x, float); y = np.asarray(y, float)
    d = np.full(x.shape, 1e9); ins = np.zeros(x.shape, bool)
    for i in range(len(P)):
        a = P[i]; b = P[(i + 1) % len(P)]; e = b - a
        wx = x - a[0]; wy = y - a[1]
        t = np.clip((wx * e[0] + wy * e[1]) / (e @ e), 0, 1)
        d = np.minimum(d, np.hypot(wx - t * e[0], wy - t * e[1]))
        c = ((a[1] <= y) & (b[1] > y)) | ((b[1] <= y) & (a[1] > y))
        with np.errstate(divide='ignore', invalid='ignore'):
            xi = a[0] + (y - a[1]) / (b[1] - a[1] + 1e-12) * e[0]
        ins ^= c & (x < xi)
    return np.where(ins, d, -d)

def smooth_poly(P, n=3):
    P = np.asarray(P, float)
    for _ in range(n):
        Q = np.roll(P, -1, 0); P = np.stack([P * .75 + Q * .25, P * .25 + Q * .75], 1).reshape(-1, P.shape[1])
    return P

def curve(P, step=.1):
    """Catmull-Rom through the points, evenly spaced"""
    P = [np.array(p, float) for p in P]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        n = max(2, int(np.linalg.norm(P[i + 1] - P[i]) / step))
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = P[i - 1:i + 3]
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-2]); return np.array(out)

# ---------- mesh builder ----------
def Mx(loc=(0, 0, 0), rot=(0, 0, 0), sc=1):
    from mathutils import Euler
    s = (sc, sc, sc) if np.isscalar(sc) else sc
    return Matrix.LocRotScale(Vector(loc), Euler(rot), Vector(s))

class MB:
    def __init__(s):
        s.V = []; s.F = []; s.mat = []; s.tint = []; s.sm = []; s.n = 0; s.stack = [Matrix()]
    def push(s, M): s.stack.append(s.stack[-1] @ M); return s
    def pop(s): s.stack.pop()
    def add(s, V, F, mat, tint=None, smooth=False, M=None):
        V = np.asarray(V, float).reshape(-1, 3)
        X = s.stack[-1] @ M if M is not None else s.stack[-1]
        A = np.array(X); V = V @ A[:3, :3].T + A[:3, 3]
        s.V.append(V)
        t = random.random() if tint is None else tint
        flip = np.linalg.det(A[:3, :3]) < 0
        for i, f in enumerate(F):
            g = [k + s.n for k in f]; s.F.append(g[::-1] if flip else g); s.mat.append(mat); s.sm.append(smooth)
            s.tint.append(t[i] if hasattr(t, '__len__') else t)
        s.n += len(V); return s
    def box(s, size, c=(0, 0, 0), mat='wood', rot=(0, 0, 0), j=0., tint=None, taper=1.):
        x, y, z = [k / 2 for k in size]
        V = np.array([[-x, -y, -z], [x, -y, -z], [x, y, -z], [-x, y, -z], [-x, -y, z], [x, -y, z], [x, y, z], [-x, y, z]], float)
        V[4:, :2] *= taper
        if j: V += np.random.uniform(-j, j, V.shape)
        return s.add(V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, tint, M=Mx(c, rot))
    def tube(s, P, R, n=8, mat='wood', caps=True, tint=None, smooth=True, capmat=None, squash=1.):
        P = np.asarray(P, float); R = np.broadcast_to(np.asarray(R, float), (len(P),))
        T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
        up = np.array([0, 0, 1.]) if abs(T[0][2]) < .9 else np.array([1., 0, 0])
        V = []
        for p, t, r in zip(P, T, R):
            a = np.cross(up, t); a /= np.linalg.norm(a) + 1e-9; b = np.cross(t, a)
            for k in range(n):
                q = TAU * (k + .5) / n; V.append(p + r * (math.cos(q) * a + math.sin(q) * b * squash))
        F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(P) - 1) for k in range(n)]
        t = random.random() if tint is None else tint
        s.add(V, F, mat, t, smooth)
        if caps:
            m = len(P) - 1
            s.add(V[:n], [tuple(range(n))[::-1]], capmat or mat, .9 if capmat else t); s.add(V[m * n:], [tuple(range(n))], capmat or mat, .9 if capmat else t)
        return s
    def cyl(s, r0, r1, h, c=(0, 0, 0), n=10, mat='wood', rot=(0, 0, 0), tint=None, capmat=None, smooth=True):
        s.push(Mx(c, rot)); s.tube([(0, 0, 0), (0, 0, h * .5), (0, 0, h)], [r0, (r0 + r1) / 2, r1], n, mat, True, tint, smooth, capmat); s.pop(); return s
    def log(s, a, b, r, n=8, mat='log', capmat='logend', tint=None):
        a = np.array(a, float); b = np.array(b, float)
        m = (a + b) / 2 + np.random.uniform(-1, 1, 3) * r * .12
        return s.tube([a, m, b], [r * random.uniform(.92, 1.06), r, r * random.uniform(.9, 1.04)], n, mat, True, tint, True, capmat)
    def obj(s, name, coll=None):
        me = bpy.data.meshes.new(name)
        V = np.concatenate(s.V); me.from_pydata(V.tolist(), [], s.F)
        names = list(dict.fromkeys(s.mat))
        import mats
        for m in names: me.materials.append(mats.get(m))
        ix = {m: i for i, m in enumerate(names)}
        me.polygons.foreach_set('material_index', np.array([ix[m] for m in s.mat], np.int32))
        me.polygons.foreach_set('use_smooth', np.array(s.sm, bool))
        a = me.attributes.new('tint', 'FLOAT', 'FACE'); a.data.foreach_set('value', np.array(s.tint, np.float32))
        me.update()
        return link(name, me, coll)

def link(name, me, coll=None, M=None):
    o = bpy.data.objects.new(name, me)
    C = bpy.data.collections.get(coll or 'Scene') or bpy.data.collections.new(coll or 'Scene')
    if C.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(C)
    C.objects.link(o)
    if M is not None: o.matrix_world = M
    return o

def raw_mesh(name, V, F, mat, smooth=True, attrs=None, coll=None):
    """fast path for big triangle/quad arrays"""
    V = np.asarray(V, np.float32); F = np.asarray(F, np.int32)
    me = bpy.data.meshes.new(name); k = F.shape[1]
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
    me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, k, dtype=np.int32))
    me.polygons.foreach_set('use_smooth', np.full(len(F), smooth))
    import mats
    me.materials.append(mats.get(mat))
    for n, a in (attrs or {}).items():
        at = me.attributes.new(n, 'FLOAT', 'POINT'); at.data.foreach_set('value', np.asarray(a, np.float32))
    me.update(calc_edges=True); me.validate()
    return link(name, me, coll)

# ---------- cut rock ----------
def cut_rock(size, seed, cuts=13, bevel=.035, lean=.25, flat_top=.6):
    """A block chiselled by flat planes, like the big ledges in northern lake country."""
    R = random.Random(seed); bm = bmesh.new()
    sx, sy, sz = size
    bmesh.ops.create_cube(bm, size=2.0)
    for v in bm.verts:
        v.co.x += R.uniform(-.18, .18); v.co.y += R.uniform(-.18, .18); v.co.z += R.uniform(-.1, .1)
    def cut(n, d):
        n = Vector(n).normalized()
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        r = bmesh.ops.bisect_plane(bm, geom=g, plane_co=n * d, plane_no=n, clear_outer=True)
        e = [x for x in r['geom_cut'] if isinstance(x, bmesh.types.BMEdge)]
        if e: bmesh.ops.contextual_create(bm, geom=e)
    cut((R.uniform(-.14, .14), R.uniform(-.2, .05), 1), R.uniform(flat_top, .95))
    for i in range(cuts):
        a = TAU * (i + R.random()) / cuts * 2
        cut((math.cos(a), math.sin(a), R.uniform(-lean, lean * 1.6)), R.uniform(.72, 1.06))
    for i in range(4):
        a = R.uniform(0, TAU); cut((math.cos(a), math.sin(a), R.uniform(.7, 1.3)), R.uniform(.95, 1.2))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.03)
    for v in bm.verts: v.co = Vector((v.co.x * sx / 2, v.co.y * sy / 2, v.co.z * sz / 2))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nb = len(bm.faces)
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect='EDGES', profile=.5)
    V = [tuple(v.co) for v in bm.verts]; bm.verts.index_update()
    F = [tuple(v.index for v in f.verts) for f in bm.faces]
    ar = [f.calc_area() for f in bm.faces]; md = max(ar)
    # worn edges are painted lighter than the big faces
    T = [R.uniform(.15, .55) if a > md * .03 else R.uniform(.75, 1.) for a in ar]
    bm.free(); return V, F, T

def jointed_rock(size, seed, cuts=11, splits=4, bevel=.04):
    """A chiselled mass broken by joints and bedding planes, pieces shifted, so it reads as real ledge rock."""
    R = random.Random(seed); V, F, _ = cut_rock(size, seed, cuts, 0, R.uniform(.25, .55)); V = np.array(V)
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]
    for f in F:
        try: bm.faces.new([vs[i] for i in f])
        except ValueError: pass
    parts = [bm]; sx, sy, sz = size; base = R.uniform(-.25, .25)
    def half(b, co, n, keep):
        c = b.copy(); r = bmesh.ops.bisect_plane(c, geom=c.verts[:] + c.edges[:] + c.faces[:], plane_co=co, plane_no=n, clear_outer=keep, clear_inner=not keep)
        e = [x for x in r['geom_cut'] if isinstance(x, bmesh.types.BMEdge)]
        if e: bmesh.ops.contextual_create(c, geom=e)
        return c
    for k in range(splits):
        vol = [b.calc_volume(signed=False) if len(b.faces) > 3 else 0 for b in parts]; i = max(range(len(parts)), key=lambda j: vol[j] * R.uniform(.5, 1)); b = parts[i]
        if len(b.verts) < 5: continue
        c = sum((v.co for v in b.verts), Vector()) / len(b.verts); ex = [max(v.co[a] for v in b.verts) - min(v.co[a] for v in b.verts) for a in range(3)]
        if ex[2] > .55 * max(ex[0], ex[1]) and R.random() < .55: n = Vector((R.uniform(-.12, .12), R.uniform(-.15, .10), 1)); co = c + Vector((0, 0, R.uniform(-.22, .22) * ex[2]))   # bedding
        else: a = base + (math.pi / 2 if ex[1] > ex[0] else 0) + R.uniform(-.42, .42); n = Vector((math.cos(a), math.sin(a), R.uniform(-.38, .38))); co = c + n * R.uniform(-.2, .2) * max(ex[0], ex[1])
        p, q = half(b, co, n, True), half(b, co, n, False)
        if len(p.faces) < 4 or len(q.faces) < 4: p.free(); q.free(); continue
        sh = Vector((R.uniform(-.05, .05) * sx, -abs(R.gauss(0, .05)) * sy, -abs(R.gauss(0, .06)) * sz))
        for v in (p if n.z > .5 else (p if R.random() < .5 else q)).verts: v.co += sh if n.z < .5 else Vector((sh.x, sh.y, 0))
        b.free(); parts[i:i + 1] = [p, q]
    VV = []; FF = []; TT = []
    for b in parts:
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=.03); bmesh.ops.dissolve_limit(b, angle_limit=.06, verts=b.verts, edges=b.edges); bmesh.ops.recalc_face_normals(b, faces=b.faces)
        if len(b.faces) < 4: b.free(); continue
        bmesh.ops.bevel(b, geom=b.edges[:], offset=bevel * R.uniform(.7, 1.3), segments=1, affect='EDGES', profile=.5); b.verts.index_update(); o = len(VV); md = max(f.calc_area() for f in b.faces); t0 = R.uniform(0, .35)
        VV += [tuple(v.co) for v in b.verts]
        for f in b.faces: FF.append(tuple(v.index + o for v in f.verts)); TT.append(t0 + R.uniform(0, .32) if f.calc_area() > md * .03 else R.uniform(.72, 1.))
        b.free()
    return VV, FF, TT

# ---------- looking down on things ----------
class Solids:
    """All solid geometry joined, for seeing it from straight above"""
    def __init__(s, objs):
        VV = []; FF = []; ID = []; n = 0
        for k, o in enumerate(objs):
            me = o.data; me.calc_loop_triangles()
            v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
            A = np.array(o.matrix_world); v = v @ A[:3, :3].T + A[:3, 3]
            t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t)
            VV.append(v); FF.append(t.reshape(-1, 3) + n); ID.append(np.full(len(t) // 3, k)); n += len(v)
        s.objs = list(objs); s.V = np.concatenate(VV); s.F = np.concatenate(FF); s.ID = np.concatenate(ID)
        s.bvh = BVHTree.FromPolygons(s.V.tolist(), s.F.tolist(), all_triangles=True)
    def top(s, X, Y, z0=60.):
        Z = np.full(X.size, -99.); N = np.zeros(X.size); I = np.full(X.size, -1)
        d = Vector((0, 0, -1)); rc = s.bvh.ray_cast
        for i, (x, y) in enumerate(zip(X.ravel().tolist(), Y.ravel().tolist())):
            p, n, k, _ = rc((x, y, z0), d)
            if p is not None: Z[i] = p[2]; N[i] = abs(n[2]); I[i] = k
        I = np.where(I >= 0, s.ID[I], -1)
        return Z.reshape(X.shape), N.reshape(X.shape), I.reshape(X.shape)

def snowcap(sol, idset, box, res=.1, T=.25, slope=50, w=.3, minarea=.05, bare=None, name='snowcap', sm=1.2, floor=None, coll='Snow', seed=0, mat='snow', flat=False, soft=4, close=0):
    """Snow lying on whatever faces the sky: rounded pads that end in a clean lip."""
    x0, y0, x1, y1 = box; xs = np.arange(x0, x1 + res, res); ys = np.arange(y0, y1 + res, res)
    X, Y = np.meshgrid(xs, ys)
    Z, N, I = sol.top(X, Y)
    if close:                                            # snow bridges the narrow gaps between boards
        Zc = ndi.grey_closing(Z, size=(close, close)); gap = (Zc - Z) > .04; Z = np.where(gap, Zc, Z); N = np.where(gap, 1., N); I = np.where(gap, ndi.maximum_filter(np.where(np.isin(I, list(idset)), I, -1), 3), I)
    M = np.isin(I, list(idset)) & (N > math.cos(math.radians(slope)))
    if floor is not None: M &= Z > floor(X, Y) - .02
    if bare is not None: M &= ~bare(X, Y, Z)
    # break where the height jumps
    lim = res * math.tan(math.radians(min(slope + 14, 76)))
    J = np.zeros_like(M)
    for ax in (0, 1):
        d = np.abs(np.diff(Z, axis=ax)) > lim
        a = [slice(None)] * 2; b = [slice(None)] * 2; a[ax] = slice(0, -1); b[ax] = slice(1, None)
        lo = np.diff(Z, axis=ax) > 0       # the lower side loses its cell
        J[tuple(a)] |= d & lo; J[tuple(b)] |= d & ~lo
    M &= ~J
    M = ndi.binary_opening(M, iterations=1) | (M & ndi.binary_dilation(ndi.binary_opening(M), iterations=1)) if minarea > .03 else M
    L, n = ndi.label(M)
    if n:
        cnt = ndi.sum(M, L, range(1, n + 1)); keep = np.concatenate([[False], cnt * res * res > minarea]); M = keep[L]
    if not M.any(): return None
    D = ndi.distance_transform_edt(np.pad(M, 1))[1:-1, 1:-1] * res
    G = lambda a: ndi.gaussian_filter(a, sm)
    m = M.astype(float); Zf = np.where(M, Z, 0)
    H = G(Zf * m) / np.maximum(G(m), 1e-3)
    D = np.where(M, ndi.gaussian_filter(D, 1.1) / np.maximum(ndi.gaussian_filter(m, 1.1), .2), 0)
    q = np.clip((D - res * .9) / w, 0, 1); prof = np.sqrt(1 - (1 - q) ** 2)
    th = T * (.62 + .76 * fbm(X * .9 + seed, Y * .9, 5 + seed, 3)) * prof
    S = H + th if flat else np.maximum(H * .75 + Z * .25, Z) + th
    # quads with all four corners covered
    q4 = M[:-1, :-1] & M[1:, :-1] & M[:-1, 1:] & M[1:, 1:]
    ny, nx = M.shape; idx = np.arange(nx * ny).reshape(ny, nx)
    F = np.stack([idx[:-1, :-1][q4], idx[:-1, 1:][q4], idx[1:, 1:][q4], idx[1:, :-1][q4]], 1)
    if not len(F): return None
    used, inv = np.unique(F, return_inverse=True); F = inv.reshape(-1, 4)
    V = np.stack([X.ravel()[used], Y.ravel()[used], S.ravel()[used]], 1); Zu = Z.ravel()[used]
    # soften the stair-stepped outline
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); Es = np.sort(E, 1)
    u, c = np.unique(Es, axis=0, return_counts=True); B = u[c == 1]
    isb = np.zeros(len(V), bool); isb[B.ravel()] = True; V[isb, 2] = Zu[isb] - .012
    ring = np.zeros(len(V), bool); ring[u[isb[u[:, 0]]][:, 1]] = True; ring[u[isb[u[:, 1]]][:, 0]] = True; ring &= ~isb
    for it in range(soft):
        acc = np.zeros((len(V), 3)); cn = np.zeros(len(V))
        np.add.at(acc, B[:, 0], V[B[:, 1]]); np.add.at(acc, B[:, 1], V[B[:, 0]]); np.add.at(cn, B[:, 0], 1); np.add.at(cn, B[:, 1], 1)
        t = acc[isb] / cn[isb][:, None]; V[isb] = V[isb] * .45 + t * .55
    for it in range(3):                                  # ease the row behind the lip to follow it
        acc = np.zeros((len(V), 3)); cn = np.zeros(len(V)); np.add.at(acc, u[:, 0], V[u[:, 1]]); np.add.at(acc, u[:, 1], V[u[:, 0]]); np.add.at(cn, u[:, 0], 1); np.add.at(cn, u[:, 1], 1)
        t = acc[ring] / cn[ring][:, None]; V[ring, :2] = V[ring, :2] * .5 + t[:, :2] * .5; V[ring, 2] = V[ring, 2] * .8 + t[:, 2] * .2
    return raw_mesh(name, V, F, mat, True, None, coll)
