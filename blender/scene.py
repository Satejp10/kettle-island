"""Puts the place together and saves scene.blend.  python scene.py [out.blend], or out/scene.blend beside this file"""
import sys, os, math, random, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Matrix, Vector
from scipy import ndimage as ndi
from scipy.spatial import Delaunay
import lib, mats, trees, houses
from lib import *
t0 = time.time()
def say(*a): print(f'[{time.time() - t0:5.1f}s]', *a, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True); mats.reset()
random.seed(7); np.random.seed(7); A = np.array; U = random.uniform

# ================= the ground =================
L1 = smooth_poly([(-17.5, 1.5), (-14.5, -3), (-8.5, -4.8), (-2, -4.6), (4, -5.6), (10, -4.8), (16, -4.6), (21, -1), (22.5, 6), (19.5, 12), (13, 16.5), (5, 18.8), (-4, 19.2), (-11, 17), (-16.5, 11.5), (-18.5, 6)], 2)
L2 = smooth_poly([(-6.5, .2), (-1, -2.2), (5, -2.6), (10.5, -1.6), (13.4, 2), (14.2, 8), (10.5, 13.4), (3, 15.8), (-6, 16.8), (-12, 13.5), (-13.2, 8.5), (-10, 4)], 2)
L3 = smooth_poly([(-10.6, 9.4), (-7, 6.8), (-2.2, 7.6), (.2, 11.5), (-2, 15.2), (-7, 16), (-11, 13.4)], 2)
g2 = lambda x, y, cx, cy, r: np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (r * r))
rag = lambda x, y, k: fbm(x / 1.9, y / 1.9, k, 2)
def w1(x, y): return .8 + 1.4 * rag(x, y, 81) + 4.2 * g2(x, y, -11.5, -2.5, 4.2) + 1.6 * g2(x, y, 9.3, -4.6, 2.2) + 2.5 * g2(x, y, 5, 18, 5)
def w2(x, y): return .8 + 1.7 * rag(x, y, 82) + 3.2 * g2(x, y, 9.8, -1.2, 2.0) + 2.6 * g2(x, y, 13, 9.5, 3) + 2.4 * g2(x, y, 5, 15, 5) + 3.4 * g2(x, y, -9.4, 3.0, 1.5)
def w3(x, y): return .8 + 1.7 * rag(x, y, 83) + 2.6 * g2(x, y, -.6, 8.6, 2.2)
def shore(x): return 25.2 - .0042 * x * x + 3.0 * (fbm(x / 9., x * 0 + 3.3, 41, 2) - .5) * 2
ISL = (-20.2, -.6, 3.3)
def ground(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float); wob = (fbm(x / 2.6, y / 2.6, 9, 3) - .5) * 1.5
    d1, d2, d3 = (poly_sd(P, x, y) + wob for P in (L1, L2, L3))
    h = 1.15 * ss(0, 1, d1 / w1(x, y)) + 3.25 * ss(0, 1, d2 / w2(x, y)) + 3.1 * ss(0, 1, d3 / w3(x, y))
    h = h + ss(0, 2.5, d1) * (fbm(x / 4.5, y / 4.5, 21, 3) - .5) * .7
    d4 = y - shore(x) + wob; h4 = 1.7 * ss(0, 1.8, d4) + .24 * np.maximum(0, d4 - 3) + ss(1, 6, d4) * 4.4 * (fbm(x / 11., y / 11., 31, 3) - .42)
    d5 = ISL[2] - np.hypot(x - ISL[0], (y - ISL[1]) * 1.25) + wob * .6; h5 = 1.25 * ss(0, 1.5, d5)
    d6 = 2.4 - np.hypot(x - 27.5, (y - 13) * 1.2) + wob * .6; h6 = .9 * ss(0, 1.4, d6)
    return np.maximum.reduce([h, np.where(d4 > 0, h4, 0), h5, h6])
def landd(x, y):
    wob = (fbm(x / 2.6, y / 2.6, 9, 3) - .5) * 1.5
    return np.maximum.reduce([poly_sd(L1, x, y) + wob, y - shore(x) + wob, ISL[2] - np.hypot(x - ISL[0], (y - ISL[1]) * 1.25) + wob * .6, 2.4 - np.hypot(x - 27.5, (y - 13) * 1.2) + wob * .6])
gz = lambda x, y: float(ground(A([x]), A([y]))[0])
DEPTH = .32
sz = lambda x, y: gz(x, y) + DEPTH * .8

# ================= buildings and things =================
GROUPS = {}          # name -> list of (object, kind) ; kind roof/prop/rock decides how snow settles
def put(fn, name, loc, rot=0., two=False, seed=1, kind='prop', **k):
    random.seed(seed); np.random.seed(seed); M = Mx(loc, (0, 0, rot) if np.isscalar(rot) else rot); a = MB(); b = MB()
    r = fn(a, b, **k) if two else fn(a, **k)
    for q, kd in ((a, kind), (b, 'roof')):
        if q.n:
            o = q.obj(name + ('_roof' if kd == 'roof' else ''), 'Buildings'); o.matrix_world = M; GROUPS.setdefault(name, []).append((o, kd))
    def w(p): return tuple(M @ Vector(p))
    if isinstance(r, dict): return {k: ([w(p) for p in v] if isinstance(v, list) else (w(v) if isinstance(v, tuple) else v)) for k, v in r.items()}
    return M
LIGHTS = {}
CAB = (6.2, 6.6); cz = 4.45
LIGHTS['cabin'] = put(houses.cabin, 'cabin', (*CAB, cz), -.16, True, 3)
put(houses.woodshed, 'woodshed', (-1.6, 4.7, sz(-1.6, 4.7) - .05), .20, True, 4)
put(houses.outhouse, 'outhouse', (12.6, 5.6, sz(12.6, 5.6) - .1), (.05, -.05, -.35), True, 5)
put(houses.boathouse, 'boathouse', (17.0, .9, 1.95), 1.02, True, 6)
LIGHTS['station'] = put(houses.station, 'station', (-5.6, 11.6, gz(-5.6, 11.6) + .15), .22, True, 7)
put(houses.mast, 'mast', (-8.6, 13.2, gz(-8.6, 13.2)), .3, seed=8, kind='thin')
put(houses.instrument_box, 'instruments', (-2.6, 13.6, sz(-2.6, 13.6)), -.3, seed=9)
put(houses.ruin, 'ruin', (-13.9, 4.1, sz(-14.4, 3.6) - .1), .20, seed=10)
LIGHTS['fishing'] = put(houses.fishing_hut, 'fishinghut', (-4.6, -9.4, .02), -.30, True, 11)
put(houses.ice_hole, 'icehole', (-7.6, -10.2, .015), .4, seed=12, kind='bare')
put(houses.sled, 'sled', (-.5, -11.3, .10), 2.62, seed=13)
put(houses.dock, 'dock', (10.3, -4.3, .95), .14, seed=14, L=6.2)
put(houses.workboat, 'workboat', (18.6, -7.6, -.66), (.23, .04, 2.45), seed=15)
put(houses.skiff, 'skiff', (-9.6, -4.1, .42), (.16, .05, .75), seed=16, mat='blue')
put(houses.skiff, 'skiff2', (13.2, -2.6, 1.95), (math.pi + .06, 0, .25), seed=17, mat='green', L=3.3)
put(houses.axe_stump, 'axestump', (1.1, 2.0, sz(1.1, 2.0) - .1), .4, seed=18)
put(houses.camp, 'camp', (-13.4, -.2, sz(-13.4, -.2)), .5, seed=19, kind='bare'); LIGHTS['camp'] = dict(fire=(-13.4, -.2, sz(-13.4, -.2) + .55))
put(houses.leanto, 'leanto', (-15.3, .4, sz(-15.3, .4)), .62, seed=20, kind='bare')
put(houses.clothesline, 'clothesline', (-5.6, 1.3, sz(-5.0, 1.6)), -.12, seed=21, kind='thin')
put(houses.drying_rack, 'dryrack', (19.6, -1.9, sz(19.6, -1.9)), .95, seed=22, kind='thin')
put(houses.signpost, 'signpost', (8.5, -4.3, sz(8.5, -4.3)), .1, seed=23, kind='thin')
def loose(mb):
    houses.drum(mb, 10.6, 3.6, sz(10.6, 3.6) - .1, 'blue'); houses.drum(mb, 11.3, 3.9, sz(11.3, 3.9) - .1, 'red'); houses.drum(mb, 11.0, 2.7, sz(11, 2.7) + .2, 'rust', (math.pi / 2, .0, .6))
    houses.crate(mb, 12.0, -4.2, 1.0, .55, .3); houses.crate(mb, 12.7, -4.0, 1.0, .45, .9); houses.barrel(mb, 13.4, -4.1, 1.1); houses.crate(mb, 15.2, 4.2, sz(15.2, 4.2) - .1, .6, .2)
    houses.crate(mb, -7.4, 8.4, sz(-7.4, 8.4) - .1, .5, .5); houses.drum(mb, -8.3, 11.0, sz(-8.3, 11.) - .1, 'rust')
    mb.log((2.0, 1.2, sz(2, 1.2) + .1), (4.4, .7, sz(4.4, .7) + .12), .16, 9, 'bark'); mb.log((2.2, .8, sz(2.2, .8) + .1), (4.2, .25, sz(4.2, .25) + .12), .13, 9, 'bark')
    for x, y, a in ((4.6, 1.9, .2), (4.8, 1.75, -.25)):                 # shovel and pick stuck in the snow
        z = sz(x, y); mb.tube([(x, y, z - .1), (x + a * .3, y, z + 1.1)], .02, 5, 'rope'); mb.box((.24, .03, .3), (x + a * .33, y, z + 1.2), 'metal', (0, a, 0))
put(loose, 'loose', (0, 0, 0), 0., seed=24)
put(houses.wolf, 'wolf', (25.6, 8.1, .06), 3.55, seed=44, kind='thin')
# stairs
STEPS = [[(9.6, -4.1, 1.40), (10.1, -2.3, 2.55), (9.4, .0, 4.05), (7.9, 1.8, 4.72)], [(1.2, 7.2, 4.72), (-.4, 8.1, 5.8), (-1.6, 9.3, 7.15), (-2.5, 9.9, 7.70)]]
for i, P in enumerate(STEPS): put(houses.steps, f'steps{i}', (0, 0, 0), 0., seed=25 + i, P=P, w=1.25 - .15 * i)
BR = (6.6, 18.3); put(houses.bridge, 'bridge', (*BR, 1.75), -.08, seed=27, L=8.6, kind='prop')
fz = lambda x, y: sz(x, y)
put(lambda mb: (houses.fence(mb, [(14.0, 6.6), (14.0, 8.6), (13.2, 10.8)], fz), houses.fence(mb, [(1.2, -1.9), (4.0, -2.3), (7.2, -2.0)], fz), houses.fence(mb, [(-16.6, 8), (-14, 9.6), (-11.4, 8.8)], fz)), 'fences', (0, 0, 0), 0., seed=28, kind='thin')
POLES = [(15.4, 13.2), (17.8, 27.6), (33, 30)]; ends = []
for i, (x, y) in enumerate(POLES): put(houses.pole, f'pole{i}', (x, y, gz(x, y)), (.05 * (-1) ** i, .07 * (-1) ** i, .9 + i * .3), seed=30 + i, kind='thin'); ends.append(A((x, y, gz(x, y) + 7.1)))
def wires(mb):
    cab = A((9.6, 7.6, 8.1))
    for a, b, s in ((ends[2], ends[1], .9), (ends[1], ends[0], 1.0), (ends[0], cab, .5)):
        for o in (-.6, .6): mb.tube([a + (b - a) * t + [o * (1 - t * (b is cab)), 0, -4 * s * t * (1 - t)] for t in np.linspace(0, 1, 14)], .016, 3, 'char', False)
    m = A((-8.6, 13.2, gz(-8.6, 13.2)))
    for x, y in ((-10.8, 9.6), (-4.4, 15.6), (-11.4, 15.8)): mb.tube([m + [0, 0, 6.6], A((x, y, gz(x, y) + .2))], .012, 3, 'metal', False)
put(wires, 'wires', (0, 0, 0), 0., seed=33, kind='thin')
say('buildings')

# ================= rocks =================
rng = random.Random(11); RK = []
KEEP = [(*CAB, 5.2), (-1.6, 4.7, 2.3), (12.6, 5.6, 1.4), (17., .9, 3.4), (-5.6, 11.6, 3.0), (-13.9, 4.1, 3.2), (-13.4, -.2, 2.1), (-15.3, .4, 1.9), (-9.6, -4.1, 1.9), (13.2, -2.6, 1.8), (1.1, 2., 1.6), (10.3, -4.3, 1.4), (-3.4, 1.1, 1.9), (-5.2, 1.3, 1.2), (6.6, 17.6, 1.7), (7.3, 26.8, 1.8), (12.4, -3.9, 1.5)]
PATHS = [[(10.4, -4.4), (9.7, -3.6), (9.9, -2.2), (9.2, 0), (7.6, 2.0), (6.0, 2.6)], [(6.6, 2.4), (3.6, 2.5), (1.2, 3.6), (-.8, 2.9)], [(7.6, 2.1), (10.4, 2.4), (11.7, 3.4), (12.2, 4.3)], [(1.6, 3.4), (2.0, 5.6), (1.2, 7.2), (-.6, 8.3), (-1.6, 9.4), (-3.0, 9.2)],
         [(11.4, 3.2), (11.0, 6.4), (11.2, 9.4), (10.4, 12.4), (7.6, 15.6), (6.6, 18.2)], [(10.4, -4.2), (12.2, -2.7), (14.6, -2.3), (15.9, -2.6)], [(-10.8, -3.0), (-12.2, -1.4), (-12.6, -.9)], [(-12.8, 1.0), (-11.2, 2.4), (-9.8, 3.8), (-7.2, 3.3), (-3.6, 3.0), (-.6, 2.8)], [(6.9, 26.9), (6.2, 30), (3.0, 34), (2.5, 40)]]
PC = np.concatenate([curve(P, .3) for P in PATHS])
def clear(x, y, r, pad=.9): return all(math.hypot(x - a, y - b) > c * .86 + r for a, b, c in KEEP) and np.min(np.hypot(PC[:, 0] - x, PC[:, 1] - y)) > r + pad
SOLID = [(6.2, 6.6, 4.3), (-1.6, 4.7, 1.7), (12.6, 5.6, 1.0), (17., .9, 2.9), (-5.6, 11.6, 2.4), (-13.9, 4.1, 2.2), (-11.6, 5.3, 1.35), (-13.4, -.2, 1.3), (-15.3, .4, 1.4), (-9.6, -4.1, 1.6), (13.2, -2.6, 1.5), (10.3, -4.3, 1.0), (6.6, 17.6, 1.2)]
ways = np.concatenate([curve(P, .3)[:, :2] for P in STEPS] + [curve(PATHS[4], .3), curve(PATHS[7], .3), curve(PATHS[5], .3), curve(PATHS[6], .3)])
def free(x, y, r): return all(math.hypot(x - a, y - b) > c + r * .6 for a, b, c in SOLID) and np.min(np.hypot(ways[:, 0] - x, ways[:, 1] - y)) > r * .75 + .55
def rock(x, y, size, top, rot=None, tilt=.10, mat='rock', seed=None, cuts=13):
    s = rng.randrange(10 ** 6) if seed is None else seed; V, F, T = cut_rock(size, s, cuts, .03 + .008 * min(size)); mb = MB()
    M = Mx((x, y, top - size[2] / 2), (rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), rng.uniform(0, TAU) if rot is None else rot)); mb.add(V, F, mat, T); o = mb.obj('rock', 'Rocks'); o.matrix_world = M; RK.append(o); return o
DIP = (.10, -.07)                                         # the whole hill leans the same way, like real bedded rock
def slab(x, y, size, top, rot, seed=None):
    s_ = rng.randrange(10 ** 6); V, F, T = jointed_rock(size, s_, rng.randrange(9, 14), 2 + int(min(5, size[0] * 1.3)), .035 + .010 * min(size)); mb = MB()
    M = Mx((x, y, top - size[2] / 2), (DIP[0] + rng.uniform(-.06, .06), DIP[1] + rng.uniform(-.06, .06), rot)); mb.add(V, F, 'rock' if rng.random() < .8 else 'rockwarm', T); o = mb.obj('rock', 'Rocks'); o.matrix_world = M; RK.append(o)
def cliff(P, wfun, height, step, keepw=1.9, gap=.0, up=.25):
    P = np.vstack([P, P[:1]]); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); s = 0
    while s < d[-1]:
        big = rng.random() < .45; L = step * (rng.uniform(1.5, 2.3) if big else rng.uniform(.6, 1.1)); m = min(s + L / 2, d[-1]); s += L * .82
        x, y = np.interp(m, d, P[:, 0]), np.interp(m, d, P[:, 1]); xa, ya = np.interp(min(m + .5, d[-1]), d, P[:, 0]), np.interp(min(m + .5, d[-1]), d, P[:, 1]); a = math.atan2(ya - y, xa - x) if m + .5 < d[-1] else a; nx, ny = math.sin(a), -math.cos(a)
        if wfun(x, y) > keepw or rng.random() < gap: continue
        o = rng.uniform(-.95, -.25); D_ = rng.uniform(2.3, 3.2) * (1.2 if big else .95)
        if not free(x + nx * o, y + ny * o, L * .5): L *= .55
        if not free(x + nx * o, y + ny * o, L * .5): continue
        top = gz(x - nx * 1.7, y - ny * 1.7) + up + (rng.uniform(-.1, .75) if big else rng.uniform(-.9, .3)); foot = gz(x + nx * 2, y + ny * 2); h = max(1.0, top - foot + .9); rot = a + rng.uniform(-.28, .28)
        slab(x + nx * o, y + ny * o, (L * 1.35, D_, h), top, rot)
        q = o + D_ * .42                                  # ledges stepping down in front
        for f in ((.66, .34) if big and height > 2 else (.45,)):
            if rng.random() < .25: continue
            q += rng.uniform(.2, .55); u = rng.uniform(-.4, .4) * L; X, Y = x + nx * q - ny * u, y + ny * q + nx * u
            if free(X, Y, .7): slab(X, Y, (L * rng.uniform(.5, .9), D_ * rng.uniform(.5, .8), h * .8), foot + (top - foot) * f * rng.uniform(.8, 1.15), rot + rng.uniform(-.3, .3))
        for _ in range(rng.randrange(1, 5)):              # rubble at the bottom
            k = q + D_ * .3 + abs(rng.gauss(0, .8)); u = rng.uniform(-.7, .7) * L; r = min(1.1, .28 + rng.expovariate(3.2)); X, Y = x + nx * k - ny * u, y + ny * k + nx * u
            if clear(X, Y, r * .4, .2): rock(X, Y, (r * 1.4, r, r * 1.1), gz(X, Y) + .15 + r * rng.uniform(.25, .7), None, .3)
cliff(L2, w2, 3.2, 2.1, 2.8, up=.42); cliff(L3, w3, 3.1, 2.1, 2.8, up=.38); cliff(L1, w1, 1.15, 1.8, 2.4, gap=.42, up=.1)
def patch():                                             # any steep bank still bare gets its own rock
    xs, ys = np.meshgrid(np.arange(-19, 23, .5), np.arange(-6, 19, .5)); h = ground(xs, ys); a, b = np.gradient(h, .5); st = np.hypot(a, b)
    z, _, _ = Solids(RK).top(xs, ys); bad = (st > 1.05) & (z < h + .12); pts = np.stack([xs[bad], ys[bad], np.arctan2(a[bad], b[bad])], 1); n = 0
    while len(pts):
        i = rng.randrange(len(pts)); x, y, g = pts[i]; pts = pts[np.hypot(pts[:, 0] - x, pts[:, 1] - y) > .95]
        for q in (1.0, .62, .38):
            if free(x, y, q): slab(x, y, (2.3 * q * rng.uniform(.9, 1.3), 1.9 * q, 2.6 * q + .3), gz(x, y) + .55 * q + rng.uniform(-.1, .25), g + math.pi / 2 + rng.uniform(-.35, .35)); n += 1; break
    say('patched', n)
patch()
for cx, cy, r, n in ((ISL[0], ISL[1], 2.9, 13), (27.5, 13, 2.1, 7)):
    for i in range(n): a = TAU * i / n + rng.uniform(-.2, .2); q = r * rng.uniform(.7, 1.1); s = rng.uniform(.9, 2.3); slab(cx + q * math.cos(a), cy + q * math.sin(a) * .8, (s * 1.3, s, s * 1.3), .5 + s * rng.uniform(.25, .75), a)
for x in np.arange(-36, 40, 1.9):                       # far bank
    if abs(x - 7.3) > 2 and rng.random() < .85: s = rng.uniform(1.2, 3.2); y = float(shore(A([x]))[0]); (slab if s > 1.7 else rock)(x + rng.uniform(-.8, .8), y + rng.uniform(-.8, .9), (s * 1.4, s, s * .95), rng.uniform(.8, 2.4), rng.uniform(-.5, .5))
for _ in range(26):
    x, y = rng.uniform(-34, 36), rng.uniform(30, 44); s = rng.uniform(1.5, 4.2)
    if clear(x, y, s * .5): slab(x, y, (s * 1.3, s, s * .9), gz(x, y) + s * rng.uniform(.3, .6), rng.uniform(0, TAU))
for (x, y, s) in ((-15, -8.6, 1.5), (-16.4, -7.4, .9), (-13.7, -9.5, .7), (3.2, -8.4, 1.3), (4.7, -9.1, .7), (24.2, 1.8, 1.5), (25.6, 3.4, .8), (23.4, -2.7, .7), (-24, 9.6, 1.9), (-25.8, 10.8, 1.1), (-22.6, 11.6, .8), (-21.6, 17, 1.4), (24.5, 19.4, 1.6), (22.8, 20.3, .8), (-7.5, 22.6, 1.0), (15, 20.6, .9), (1.0, -7.4, .6), (-27.5, 2.3, 1.2)):
    rock(x, y, (s * 1.5, s * 1.1, s * 1.2), s * .55); rock(x + s * .8, y - s * .4, (s * .8, s * .7, s * .7), s * .28)
for _ in range(60):                                      # loose stones on land
    x, y = rng.uniform(-17, 21), rng.uniform(-4, 18); r = rng.uniform(.3, .9)
    if poly_sd(L1, A([x]), A([y]))[0] > .8 and clear(x, y, r, .3): rock(x, y, (r * 1.4, r, r), gz(x, y) + .3 + r * rng.uniform(.1, .45))
say(len(RK), 'rocks')

# ================= trees =================
def lib_of(fn, n, name, pars): return [fn(100 + i, **pars(i)).obj(f'{name}{i}', 'Library').data for i in range(n)]
rt = random.Random(5)
SPH = [7.5, 9, 10.5, 12, 13.5, 15, 16.5, 11, 8.2, 14.2, 12.8, 10, 5.2, 3.8, 2.6, 9.6, 11.6, 13., 15.6, 6.6, 4.4]
HAB = [dict(spread=.165, load=.6, ragged=.2), dict(spread=.125, load=.75, ragged=.1, droop=1.35, gap=.85), dict(spread=.21, load=.5, ragged=.45, droop=.8), dict(spread=.15, load=.9, ragged=.25), dict(spread=.175, load=.35, ragged=.75, gap=1.25, bend=.06), dict(spread=.135, load=.65, ragged=.35, droop=1.2), dict(spread=.19, load=.8, ragged=.3, gap=1.1)]
def habit(i):
    h = dict(HAB[(i * 3 + i // 7) % 7]); small = SPH[i] < 6; h['spread'] *= rt.uniform(.93, 1.08) * (1.3 if small else 1); h['bare'] = .04 if small else rt.uniform(.08, .34); h['H'] = SPH[i]; return h
SP = lib_of(trees.spruce, len(SPH), 'spruce', habit)
SN = lib_of(trees.snag, 5, 'snag', lambda i: dict(H=(6, 9, 11, 7.5, 4.5)[i])); BI = lib_of(trees.birch, 4, 'birch', lambda i: dict(H=(6, 7.5, 5, 8.2)[i]))
BR_ = lib_of(trees.brush, 3, 'rosehip', lambda i: dict(berries=True)) + lib_of(trees.brush, 2, 'twigs', lambda i: dict(berries=False, S=1.25)); GR = lib_of(trees.grass, 6, 'grass', lambda i: dict(S=rt.uniform(.5, .85))); RE = lib_of(trees.reeds, 4, 'reeds', lambda i: {})
FA = lib_of(trees.fallen, 2, 'fallen', lambda i: dict(L=(6, 4.6)[i])); ST = lib_of(trees.stump, 3, 'stump', lambda i: dict(r=(.3, .24, .36)[i], h=(.55, .7, .4)[i]))
for o in list(bpy.data.collections['Library'].objects): bpy.data.objects.remove(o)
bpy.data.collections.remove(bpy.data.collections['Library'])
TR = []
def plant(me, x, y, dz=0., s=None, tilt=.035, coll='Trees', rot=None):
    s = rt.uniform(.9, 1.12) if s is None else s
    o = link(me.name, me, coll, Mx((x, y, gz(x, y) + DEPTH * .5 + dz), (rt.uniform(-tilt, tilt), rt.uniform(-tilt, tilt), rt.uniform(0, TAU) if rot is None else rot), (s * rt.uniform(.93, 1.07), s * rt.uniform(.93, 1.07), s))); return o
def tryplace(x, y, r):
    if any((x - a) ** 2 + (y - b) ** 2 < (r + c) ** 2 for a, b, c in TR): return False
    TR.append((x, y, r)); return True
SEE = [(6.0, 3.6, 4.4, 4.5), (-1.6, 4.4, 2.3, 4.4), (12.6, 5.4, 1.2, 4.6), (16.6, .4, 2.9, 1.5), (-5.6, 10.6, 2.6, 8.2), (-13.6, 3.2, 3.2, 1.6), (-13.4, -.4, 1.8, 1.2), (-3.4, 1.2, 2.4, 4.4), (-1.0, 8.6, 1.4, 6), (7.0, 21, 1.4, 1.5), (-15.3, .2, 1.4, 1.6)]
def hides(x, y, h): return any(abs(x - a) < r + .12 * h and 0 < b - y < 1.19 * (h + gz(x, y) - z) for a, b, r, z in SEE)
def spruce_at(x, y, hmin, hmax, r=.9):
    c = [i for i, h in enumerate(SPH) if hmin <= h <= hmax and not hides(x, y, h)] or [i for i, h in enumerate(SPH) if h < hmin and not hides(x, y, h)]
    if not c or not clear(x, y, .2, .5): return
    if tryplace(x, y, r): plant(SP[rt.choice(c)], x, y)
# island: chosen groups, so nothing hides the cabin
for x, y, a, b in ((-9.6, 15.6, 12, 17), (-7.2, 16.9, 10, 15), (-4.6, 17.4, 12, 17), (-1.9, 17.2, 9, 13), (-11.7, 14.2, 11, 15), (-13.2, 12.2, 9, 14), (-11.0, 11.6, 7, 11), (-15.0, 10.6, 10, 14), (-1.0, 14.6, 7, 11), (.8, 16.6, 11, 15), (3.0, 17.0, 9, 13), (-16.6, 7.9, 7, 11), (-18.6, 6.8, 5, 9), (-8.7, 6.6, 3, 5), (1.4, 13.4, 5, 9), (10.4, 15.4, 10, 14), (12.4, 14.6, 9, 13), (17.4, 11.6, 11, 15), (19.6, 9.6, 9, 13), (18.6, 7.4, 7, 11), (20.9, 6.4, 5, 9), (16.4, 8.6, 5, 9), (15.6, 6.6, 2, 5), (20.9, 3.4, 3, 6), (8.9, 13.2, 3, 6), (-5.4, 1.7, 5, 8), (-7.9, .3, 3, 6), (-19.2, 3.4, 4, 8), (-17.6, 10.6, 8, 14), (-14.6, 13.8, 10, 16), (6.2, 16.6, 7, 11), (8.6, 16.9, 8, 12), (14.6, 12.4, 9, 13), (16.4, 13.6, 9, 14), (-6.1, -3.2, 2, 4), (12.0, .4, 2, 4), (-16.2, -.8, 5, 8), (-19.6, .2, 5, 8), (-21.4, .1, 3, 6), (3.6, 13.8, 7, 11), (-3.8, 6.6, 2, 4)): spruce_at(x, y, a, b, .55)
for i, (x, y) in enumerate(((-18.9, -1.9), (-12.6, 9.2), (14.9, 3.0), (-8.6, 2.4), (5.4, 15.6), (20.4, 11.6), (-26, 9.9))): plant(SN[i % 5], x, y, tilt=.10); TR.append((x, y, .5))
for i, (x, y) in enumerate(((11.6, 12.4), (15.9, 10.4), (-9.9, .9), (.4, -1.2), (-15.4, 3.2), (12.9, 6.2), (18.7, 4.7))): plant(BI[i % 4], x, y, s=.85, tilt=.06); TR.append((x, y, .4))
nb = 0
for _ in range(5200):                                    # forest on the far shore, thinning at the bank
    x = rt.uniform(-47, 49); y = rt.uniform(22, 62); d = y - float(shore(A([x]))[0])
    if d < 1.0 or not clear(x, y, .3, 1.2): continue
    den = float(fbm(A([x / 7.]), A([y / 7.]), 77, 2)[0])
    if den < .36 + .10 * rt.random() or (y > 46 and rt.random() < .4): continue
    q = rt.random()
    if q < .84:
        c = [i for i, h in enumerate(SPH) if (3 if d < 4 else 7) <= h <= (12 if d < 4 else 17)]
        c = [i for i in c if not hides(x, y, SPH[i])]
        if c and tryplace(x, y, .95 if d > 4 else .8): plant(SP[rt.choice(c)], x, y); nb += 1
    elif q < .93:
        if tryplace(x, y, .7): plant(SN[rt.randrange(5)], x, y, tilt=.08)
    elif tryplace(x, y, .7): plant(BI[rt.randrange(4)], x, y)
for x, y, a in ((-19.2, 13.4, .5), (22.0, 23.4, 2.4), (-11.5, 23.2, 1.1)): plant(FA[rt.randrange(2)], x, y, rot=a, coll='Trees', tilt=.02)
for x, y in ((2.7, -.6), (-3.2, 2.2), (-6.4, 4.4), (11.6, 1.7), (-10.2, 2.0), (3.3, 12.6), (8.4, 28.6), (4.8, 28.9)): GROUPS.setdefault('stumps', []).append((plant(ST[rt.randrange(3)], x, y, .1), 'prop'))
for x, y, k in ((-3.0, .4, 0), (5.6, -1.6, 1), (-7.0, -1.8, 0), (-11.6, 2.9, 1), (14.8, .8, 2), (.4, .8, 3), (2.4, 15.2, 0), (18.4, -2.8, 1), (-15.4, -2.0, 2), (9.9, 11.4, 4), (-3.9, 9.0, 0), (-12.0, 7.4, 3), (16.2, 12.0, 1), (4.4, 26.8, 0), (10.6, 26.4, 2), (-21.0, -2.1, 1), (19.9, 1.7, 0), (-8.9, 9.4, 4), (1.9, 9.9, 2)): plant(BR_[k], x, y, .02, coll='Undergrowth')
n = 0
for _ in range(3000):
    x, y = rt.uniform(-23, 24), rt.uniform(-6, 30)
    if rt.random() > .25 + .9 * float(ss(.45, .7, fbm(A([x / 3.]), A([y / 3.]), 55, 2))[0]): continue
    ld = float(landd(A([x]), A([y]))[0])
    if ld > .25 and ld < 9 and clear(x, y, 0, .55): plant(GR[rt.randrange(6)], x, y, .10, rt.uniform(.6, 1.15), coll='Undergrowth'); n += 1
for cx, cy, m, r in ((-6.0, -5.9, 11, 1.6), (-17.6, -3.0, 8, 1.4), (5.6, -6.6, 6, 1.1), (21.6, -3.4, 9, 1.5), (-13.6, 18.2, 9, 2.), (12.6, 22.8, 9, 2.4), (-2.0, 23.0, 8, 2.2), (-23.4, 1.8, 6, 1.3), (22.6, 9.6, 7, 1.4)):
    for _ in range(m): plant(RE[rt.randrange(4)], cx + rt.gauss(0, r), cy + rt.gauss(0, r * .45), -.15, rt.uniform(.7, 1.05), coll='Undergrowth')
say(nb, 'forest spruces,', len(TR), 'trees,', n, 'grass')

# ================= snow on the ground =================
R0 = .1; X0, Y0, X1, Y1 = -50, -30, 54, 66
gx = np.arange(X0, X1 + R0, R0); gy = np.arange(Y0, Y1 + R0, R0); GX, GY = np.meshgrid(gx, gy)
cg = slice(None, None, 2); up = lambda a: ndi.zoom(a, (GX.shape[0] / a.shape[0], GX.shape[1] / a.shape[1]), order=1)
H = up(ground(GX[cg, cg], GY[cg, cg])); LD = up(landd(GX[cg, cg], GY[cg, cg]))
wind = A((.86, -.5))                                     # blows toward +x, -y
al = GX * wind[0] + GY * wind[1]; ac = -GX * wind[1] + GY * wind[0]
dune = fbm(al / 7., ac / 3.2, 61, 4); wv = (fbm(GX / 5., GY / 5., 65, 2) - .5) * 2.4; rip = 1 - np.abs(2 * fbm(al / 2.1 + wv * .3, (ac + wv) / .55, 63, 3) - 1); rip = rip ** 1.6; fine_ = fbm(al / .7, ac / .22, 67, 2)
land = ss(-.2, 1.2, LD); lake = 1 - land
S = H + DEPTH * land * (.75 + .8 * (dune - .5)) + (dune - .5) * .35 * land + ((rip - .5) * .085 + (fine_ - .5) * .020) * (.35 + .65 * ss(.35, .65, fbm(GX / 6., GY / 6., 69, 2)))
S += lake * ((dune - .755) * .85 - .02 + (rip - .5) * .06 + .30 * np.exp(np.minimum(LD, 0) / .75))
allobj = [o for g in GROUPS.values() for o, k in g if k in ('prop', 'roof', 'rock')] + RK
sol = Solids(allobj); kind = {}
for g, l in GROUPS.items():
    for o, k in l: kind[o.name] = (g, k)
i0, i1 = np.searchsorted(gx, (-37, 39)); j0, j1 = np.searchsorted(gy, (-15, 46)); sub = (slice(j0, j1), slice(i0, i1))
Zt, Nt, It = sol.top(GX[sub][::1, ::1], GY[sub])
say('looked down', Zt.size, 'points')
skip = {k for k, o in enumerate(allobj) if kind.get(o.name, ('', ''))[0] in ('leanto', 'bridge', 'dock', 'sled', 'steps0', 'steps1')}
M = np.zeros(GX.shape, bool); M[sub] = (Zt - S[sub] > .28) & ~np.isin(It, list(skip))
Zfull = np.full(GX.shape, -9.); Zfull[sub] = Zt; D = ndi.distance_transform_edt(~M) * R0; B = ndi.gaussian_filter(M.astype(float), 9)
lee = ndi.shift(B, (wind[1] * 1.3 / R0, wind[0] * 1.3 / R0), order=1); wwd = ndi.shift(B, (-wind[1] * 1.0 / R0, -wind[0] * 1.0 / R0), order=1)
tall = ndi.gaussian_filter(np.where(M, np.clip(Zfull - S, 0, 2.2), 0), 7); tall = np.clip(tall / np.maximum(ndi.gaussian_filter(M.astype(float), 7), .02), 0, 2.2) / 2.2
S += (.30 + .75 * tall) * lee * np.exp(-D / (.55 + .6 * tall)) + .16 * np.exp(-D / .35) - .30 * np.clip(wwd - lee, 0, 1) * np.exp(-((D - .5) / .4) ** 2)
tree = np.zeros(GX.shape)
for x, y, r in TR:                                       # wells and mounds round the trunks
    if -40 < x < 42 and -14 < y < 50:
        a, b = int((y - Y0) / R0), int((x - X0) / R0); q = 16; w = (slice(max(0, a - q), a + q), slice(max(0, b - q), b + q)); d = np.hypot(GX[w] - x, GY[w] - y); tree[w] += .16 * np.exp(-((d - .75) / .35) ** 2) - .10 * np.exp(-(d / .35) ** 2)
S += tree
PM = np.zeros(GX.shape, bool); pp = np.concatenate([curve(P, .05) for P in PATHS]); PM[((pp[:, 1] - Y0) / R0).round().astype(int), ((pp[:, 0] - X0) / R0).round().astype(int)] = True
PD = ndi.distance_transform_edt(~PM) * R0; lump = fbm(GX / .33, GY / .33, 71, 2)
worn = 1 - ss(.30, .62, PD); S = np.where(PD < 2, S - worn * (.20 + .16 * (lump - .5)) + .10 * np.exp(-((PD - .72) / .16) ** 2) * (.5 + lump), S)
S = ndi.gaussian_filter(S, .7)
rx, ry = GX - 17.0, GY - .9; u_ = rx * math.cos(1.02) + ry * math.sin(1.02); v_ = -rx * math.sin(1.02) + ry * math.cos(1.02); dig = ss(-5.6, -4.2, u_) * (1 - ss(-2.4, -1.9, u_)) * (1 - ss(1.1, 1.75, np.abs(v_))); S = S * (1 - dig) + np.minimum(S, 1.95 + (u_ + 2.7) * .47 - .10) * dig
inside = (np.abs(u_) < 2.5) & (np.abs(v_) < 1.75); S = np.where(inside, np.minimum(S, 1.9), S)

# ================= tracks =================
ST_ = []
def walk(P, step=.64, side=.15, l=.36, w=.16, dep=.15, jit=.05, start=0.):
    C = curve(P, .05); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); s = start; k = 0
    while s < d[-1]:
        x, y = np.interp(s, d, C[:, 0]), np.interp(s, d, C[:, 1]); x2, y2 = np.interp(s + .2, d, C[:, 0]), np.interp(s + .2, d, C[:, 1]); a = math.atan2(y2 - y, x2 - x) if s + .2 < d[-1] else a; q = side * (1 if k % 2 else -1) + rt.uniform(-jit, jit) * .5
        ST_.append((x - math.sin(a) * q, y + math.cos(a) * q, a + (.16 if k % 2 else -.16) + rt.uniform(-.1, .1), l, w, dep * rt.uniform(.75, 1.15))); s += step * rt.uniform(.88, 1.12); k += 1
SH = dict(step=.78, side=.19, l=.62, w=.25, dep=.13); walk([(-27, -12.5), (-21, -8.6), (-15.5, -5.6), (-11.6, -3.4)], **SH); walk([(-11.4, 2.4), (-8.6, .6), (-6.6, -2.6), (-8.0, -6.6), (-13, -8.2), (-19, -10.8), (-26, -14)], **SH)                                  # someone came in across the lake
walk([(-10.6, -4.8), (-9.6, -7.6), (-8.3, -9.4)]); walk([(-4.6, -11.2), (1, -10.6), (6, -11.4), (10.6, -10.6)]); walk([(-5.6, -11.2), (-6.8, -10.7)], .45)
walk([(11.2, -10.6), (14.2, -10.9), (16.2, -10.2), (17.0, -9.4)]); walk([(-13.4, 1.8), (-12.0, 2.9), (-10.6, 3.9)], .5)
walk([(3.4, 3.4), (3.0, .9), (2.6, .2)], .55); walk([(-3.2, 12.6), (-2.7, 13.0)], .5); walk([(4.2, 1.4), (5.6, .2), (6.3, -.6)], .6)
for o in (0, .33): walk([(36, 21), (32.5, 13.5), (29, 9.6), (26.0, 8.25)], .52, .05, .12, .10, .08, .04, o)
for o in (0, .33): walk([(30, 21), (22, 17.4), (16, 19.8), (8, 21.6), (-2, 21.4), (-12, 21.8), (-21, 20), (-30, 14)], .52, .05, .10, .09, .07, .04, o)          # wolf, straight line
walk([(-33, 6), (-26, 6.6), (-21.5, 6), (-19.6, 3.4)], .48, .05, .10, .09, .07); walk([(27, -2), (25.4, 7), (24.2, 15), (26.5, 24), (29, 33)], .42, .11, .10, .055, .10)   # deer
for i, P in enumerate(PATHS[:8]):                       # people have gone back and forth here for weeks
    for j in range(3): o = (j - 1) * .24; walk([(a + rt.uniform(-.12, .12) + o * .6, b + rt.uniform(-.12, .12) + o * .6) for a, b in (P if j % 2 else P[::-1])], .60, .13, dep=.11)
walk([(3.4, -26), (4.2, -20.5), (6.2, -16.8), (9.2, -13.2), (11.0, -11.0)], .74, .17, .40, .17, .13)
SP_ = A(ST_)
TM = np.ones(GX.shape, bool); TM[np.clip(((SP_[:, 1] - Y0) / R0).round().astype(int), 0, GX.shape[0] - 1), np.clip(((SP_[:, 0] - X0) / R0).round().astype(int), 0, GX.shape[1] - 1)] = False; TD = ndi.distance_transform_edt(TM) * R0
S = np.maximum(S, (.10 + .10 * (dune - .5) + .04 * (rip - .5)) * (1 - ss(.35, 1.5, TD + (fbm(GX / .9, GY / .9, 91, 3) - .5) * 1.6)) - .12 * ss(.35, 1.5, TD) - .5 * (TD > 3))
bs = lambda F, x, y: ndi.map_coordinates(F, [(np.asarray(y) - Y0) / R0, (np.asarray(x) - X0) / R0], order=1, mode='nearest')
def stamp(x, y):
    """how far each point is pressed down by footprints"""
    from scipy.spatial import cKDTree
    out = np.zeros(len(x)); tr = cKDTree(np.stack([x, y], 1))
    for (sx, sy, a, l, w, dep), ix in zip(ST_, tr.query_ball_point(SP_[:, :2], .46)):
        ix = A(ix, int)
        if not len(ix): continue
        dx, dy = x[ix] - sx, y[ix] - sy; u = (dx * math.cos(a) + dy * math.sin(a)) / (l / 2); v = (-dx * math.sin(a) + dy * math.cos(a)) / (w / 2 * (1 + .18 * u)); r = np.sqrt(u * u + v * v)
        out[ix] += -dep * (1 - ss(.72, 1.12, r)) + .022 * np.exp(-((r - 1.4) / .28) ** 2)
    return out
g = .16; bx, by = np.meshgrid(np.arange(-49, 53, g), np.arange(-29, 65, g)); bx = bx.ravel(); by = by.ravel()
core = (np.abs(bx) < 36) & (by > -26) & (by < 34); far = (np.round((bx + 49) / g) % 3 == 0) & (np.round((by + 29) / g) % 3 == 0); k = core | far; bx, by = bx[k], by[k]
fine = []
o = np.arange(-.42, .421, .046); ox, oy = np.meshgrid(o, o); q = np.hypot(ox, oy) < .42; ox, oy = ox[q], oy[q]
for sx, sy, a, l, w, dep in ST_:
    m = 1 if l > .5 else (.68 if l > .2 else .45); fine.append(np.stack([sx + ox * m, sy + oy * m], 1))
hx, hy = np.meshgrid(np.arange(-6, 16, .08), np.arange(-22.5, -10, .08)); nr = np.hypot(hx - 4.8, (hy + 21.5)) < 8.5; ST_near = np.stack([hx[nr], hy[nr]], 1)
fine = np.concatenate(fine + [ST_near]); key = np.unique((fine / .036).round().astype(int), axis=0, return_index=True)[1]; fine = fine[key]
from scipy.spatial import cKDTree
kd = cKDTree(fine); dd, _ = kd.query(np.stack([bx, by], 1), distance_upper_bound=.12); keep = ~np.isfinite(dd); px = np.concatenate([bx[keep], fine[:, 0]]); py = np.concatenate([by[keep], fine[:, 1]])
px = px + np.random.uniform(-.004, .004, len(px)); py = py + np.random.uniform(-.004, .004, len(py))
pr = stamp(px, py); pz = np.maximum(bs(S, px, py) + pr, np.where(pr < -.02, .012, -9)); tri = Delaunay(np.stack([px, py], 1)).simplices
ok = pz[tri].max(1) > -.05; tri = tri[ok]
a_, b_, c_ = (np.stack([px, py], 1)[tri[:, k]] for k in range(3)); e1, e2 = b_ - a_, c_ - a_; neg = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0] < 0; tri[neg] = tri[neg][:, ::-1]
us, inv = np.unique(tri, return_inverse=True); tri = inv.reshape(-1, 3); px, py, pz, pr = px[us], py[us], pz[us], pr[us]
gyy, gxx = np.gradient(ndi.gaussian_filter(H, 2), R0); steep = ss(1.9, 2.6, np.hypot(gxx, gyy))
raw_mesh('snow_ground', np.stack([px, py, pz], 1), tri, 'terrain', True, dict(rock=bs(steep, px, py) * ss(1.4, 2.6, cKDTree(ways).query(np.stack([px, py], 1))[0]), prints=np.clip(-pr / .10, 0, 1), worn=bs(np.where(PD < 2, worn, 0), px, py)), 'Snow')
say('ground', len(px), 'points,', len(ST_), 'prints')
# ice
g = .22; ix, iy = np.meshgrid(np.arange(-49, 53, g), np.arange(-29, 34, g)); q = bs(LD, ix, iy) < 2.; n_, m_ = ix.shape; idx = np.arange(n_ * m_).reshape(n_, m_); bare_ = ndi.maximum_filter((bs(S, ix, iy) < .06).astype(np.uint8), 3) > 0; q &= bare_; f = q[:-1, :-1] & q[1:, 1:] & q[1:, :-1] & q[:-1, 1:]; F = np.stack([idx[:-1, :-1][f], idx[:-1, 1:][f], idx[1:, 1:][f], idx[1:, :-1][f]], 1); us, inv = np.unique(F, return_inverse=True)
ixx, iyy = ix.ravel()[us], iy.ravel()[us]; raw_mesh('ice', np.stack([ixx, iyy, ixx * 0], 1), inv.reshape(-1, 4), 'ice', True, dict(dust=ss(-.22, .03, bs(S, ixx, iyy))), 'Snow')
def ridge(mb):                                          # slabs pushed up where the ice sheets meet
    for P, n in (([(26, -10), (20.5, -3.6), (23.8, 4), (21.8, 14), (25, 22)], 60), ([(-29, -4), (-24.5, -5.4), (-19.5, -7.2), (-12, -12.6)], 34)):
        C = curve(P, .2)
        for i in range(n):
            p = C[int(len(C) * (i + U(0, 1)) / n) % len(C)]; s = U(.35, 1.15); 
            if math.hypot(p[0] - 18.6, p[1] + 7.6) < 3.6: continue
            mb.box((s * 1.3, s, U(.14, .30)), (p[0] + U(-.35, .35), p[1] + U(-.35, .35), s * U(.05, .26)), 'icicle', (U(-.8, .8), U(-.8, .8), U(0, TAU)), j=.09)
put(ridge, 'ridge', (0, 0, 0), 0., seed=40)

# ================= snow on everything else =================
floor = lambda x, y: bs(S, x, y)
allobj = [o for g in GROUPS.values() for o, k in g if k != 'thin'] + RK; sol = Solids(allobj); names = [o.name for o in allobj]
ids = lambda f: [i for i, n in enumerate(names) if f(*kind.get(n, ('rock', 'rock')))]
for g, l in GROUPS.items():
    for o, k in l: kind[o.name] = (g, k)
a = snowcap(sol, ids(lambda g, k: k == 'rock'), (-36, -14, 38, 45), .1, .24, 47, .34, .10, None, 'rock_snow', 1.7, floor); say('rock snow')
def roofcap(g, box, T, w=.34, bare=None, res=.07, slope=52): 
    r = snowcap(sol, ids(lambda a, k: a == g and k == 'roof'), box, res, T, slope, w, .12, bare, g + '_snow', 3.2, None, seed=len(g) * 7, flat=True, soft=9)
near = lambda cx, cy, r: (lambda x, y, z: np.hypot(x - cx, y - cy) + (fbm(x * 1.3, y * 1.3, 5, 3) - .5) * 1.6 < r)
cw = LIGHTS['cabin']['chim']
roofcap('cabin', (.5, .5, 12.5, 11.8), .40, .36, lambda x, y, z: near(cw[0] + .9, cw[1] - .2, 1.75)(x, y, z) | near(9.6, 3.6, 1.15)(x, y, z) | near(4.9, 1.7, .55)(x, y, z))
roofcap('woodshed', (-4.6, 2.2, 1.6, 7.2), .30, .3, near(.0, 3.4, .55)); roofcap('outhouse', (12, 10, 15.4, 13.4), .28, .26)
roofcap('boathouse', (12.5, -3.6, 21.5, 5.4), .30, .34, lambda x, y, z: near(18.6, .9, 1.25)(x, y, z) | near(15.2, -1.5, .7)(x, y, z)); roofcap('station', (-9.2, 8, -2, 15.2), .32, .3, near(-6.4, 12., .5)); roofcap('fishinghut', (-6.8, -11.6, -2.4, -7.4), .24, .26, near(-3.9, -9.2, .42))
foot_ = np.concatenate([curve(P, .1)[:, :2] for P in STEPS + [[(10.3, -4.3, 0), (11.2, -10.6, 0)], [(6.6, 18.3, 0), (7.3, 26.8, 0)], [(6.0, 3.2, 0), (6.2, 2.2, 0)]]]); kf = cKDTree(foot_)
def trod(x, y, z): d, _ = kf.query(np.stack([x.ravel(), y.ravel()], 1), distance_upper_bound=1.2); return d.reshape(x.shape) + (fbm(x * 2.4, y * 2.4, 15, 3) - .5) * .9 < .30
BOARDS = ('dock', 'bridge', 'steps0', 'steps1', 'boathouse')
snowcap(sol, ids(lambda g, k: g == 'boathouse' and k == 'prop'), (11.5, -5, 21.5, 5.4), .05, .07, 50, .14, .04, None, 'ramp_snow', 1.8, lambda x, y: floor(x, y) + .02, flat=True, soft=7, close=5, seed=9)
for g, box in (('dock', (8.6, -11.5, 13, -3.6)), ('bridge', (5.4, 17.6, 9, 27.8)), ('steps0', (6.8, -5, 11.6, 2.8)), ('steps1', (-3.8, 6.2, 2.4, 10.8))): snowcap(sol, ids(lambda a, k: a == g), box, .05, .085, 50, .12, .03, trod, g + '_snow', 2.2 if g in ('dock', 'bridge') else 1.0, None, flat=g in ('dock', 'bridge'), soft=7, close=5 if g in ('dock', 'bridge') else 3, seed=3)
snowcap(sol, ids(lambda g, k: k == 'prop' and g not in BOARDS), (-19, -13.5, 23, 28), .055, .13, 50, .11, .012, trod, 'prop_snow', 1.1, lambda x, y: floor(x, y) + .05); say('snow on roofs and things')

# ================= far country =================
def farh(x, y):
    d = y - shore(x); base = np.where(d > 0, 1.7 * ss(0, 1.8, d) + .24 * np.clip(d - 3, 0, 46) + .06 * np.maximum(0, d - 49) + ss(1, 6, d) * 4.4 * (fbm(x / 11., y / 11., 31, 3) - .42) + ss(40, 120, d) * 26 * (fbm(x / 60., y / 60., 33, 3) - .40), 0)
    return base
g = 3.; fx, fy = np.meshgrid(np.arange(-420, 421, g), np.arange(-60, 330, g)); fz_ = farh(fx, fy) + DEPTH * (fy > shore(fx)) + .05; core_ = (fx > -47.5) & (fx < 51.5) & (fy > -27) & (fy < 63.5); fz_ = np.where(core_, fz_ - 3, fz_)
n_, m_ = fx.shape; idx = np.arange(n_ * m_).reshape(n_, m_); hide = (fx > -44) & (fx < 48) & (fy > -24) & (fy < 60); f = ~(hide[:-1, :-1] & hide[1:, 1:])
raw_mesh('far_ground', np.stack([fx, fy, fz_], 2).reshape(-1, 3), np.stack([idx[:-1, :-1][f], idx[:-1, 1:][f], idx[1:, 1:][f], idx[1:, :-1][f]], 1), 'snow', True, None, 'Far')
nf = 0
for _ in range(9000):                                    # forest climbing away, only where the eye-height camera looks
    y = 40 + 190 * rt.random() ** 1.5; x = 8 + rt.uniform(-1, 1) * (30 + (y + 17) * 1.0); d = y - float(shore(A([x]))[0])
    if d < 2 or (abs(x) < 47 and y < 62) or nf > 1150: continue
    if float(fbm(A([x / 16.]), A([y / 16.]), 78, 2)[0]) < .40 + .0006 * y: continue
    i = rt.choice([k for k, h in enumerate(SPH) if h > 8.9]); s_ = rt.uniform(.95, 1.35); link(SP[i].name, SP[i], 'Far', Mx((x, y, float(farh(A([x]), A([y]))[0])), (0, 0, rt.uniform(0, TAU)), (s_ * rt.uniform(.9, 1.1), s_, s_ * rt.uniform(.95, 1.15)))); nf += 1
def range_(name, y0, h, seed, wx, cx, peaks):            # flat-cut peaks, each range a silhouette behind the last
    xs = np.linspace(-wx, wx, 150); ts = np.linspace(0, 1, 34); X, T_ = np.meshgrid(xs, ts); prof = np.zeros(xs.shape)
    for px_, ph, pw in peaks: prof = np.maximum(prof, ph * np.maximum(0, 1 - np.abs(xs - px_) / pw) ** 1.15)
    prof = prof + .16 * (fbm(xs / (wx * .10), xs * 0 + seed, seed, 4) - .4); rid = 1 - np.abs(2 * fbm(X / (wx * .075) + (1 - T_) * .8, T_ * 2.6 + seed, seed + 3, 4) - 1)
    Zm = h * np.maximum(0, prof[None, :] * (1 - (1 - T_) ** 1.0) * (1 + .75 * (rid - .6) * (1 - T_)) + .05 * (rid - .6)); Ym = y0 - (1 - T_) * h * 1.25 - (rid - .6) * h * .42; Xm = X + (fbm(X / (wx * .05), T_ * 9, seed + 9, 3) - .5) * wx * .03 + cx
    n_, m_ = X.shape; idx = np.arange(n_ * m_).reshape(n_, m_); q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], 2).reshape(-1, 4); tr_ = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); raw_mesh(name, np.stack([Xm, Ym, Zm], 2).reshape(-1, 3), tr_, 'hill', False, None, 'Far')
range_('range_near', 340, 118, 5, 420, 0, ((-250, .80, 170), (-75, .62, 120), (150, .60, 150), (330, .9, 180)))
range_('range_far', 640, 350, 8, 760, 20, ((-430, .70, 270), (-165, .86, 200), (55, .66, 150), (215, 1.0, 190), (470, .82, 250)))
say('far country', nf, 'trees')

# ================= small life =================
def flock(mb):
    for x, y, z, r, b in ((-12.5, 7, 9.5, .5, .3), (-15.6, 4.4, 8.2, 1.4, -.3), (-10.8, 2.5, 10.4, 2.2, .2), (-17.5, 8.8, 11, .9, .1)): mb.push(Mx((x, y, z), (b, 0, r), 1.25)); houses.crow(mb); mb.pop()
    for x, y, z, r in ((-18.9, -1.9, 7.2, 1.), (-11.0, 5.95, 6.05, 2.)): mb.push(Mx((x, y, z), (0, -.35, r), 1.2)); houses.crow(mb, False); mb.pop()
put(flock, 'crows', (0, 0, 0), 0., seed=41, kind='thin')
def plume(name, p, n, rise, drift, r0, r1, seed):
    R = random.Random(seed); bm = bmesh.new(); lay = bm.verts.layers.float.new('tint')
    for i in range(n):
        t = i / (n - 1); c = Vector(p) + Vector((drift[0] * t ** 1.35 + R.uniform(-.2, .2) * (.3 + t) * r1, drift[1] * t ** 1.35 + R.uniform(-.2, .2) * (.3 + t) * r1, rise * t ** .75)); r = r0 + (r1 - r0) * t ** .8
        q = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r * R.uniform(.8, 1.2), matrix=Matrix.Translation(c) @ Matrix.Diagonal((1.1, 1, .9, 1)))
        for v in q['verts']: v[lay] = (1 - t) ** 1.3 * min(1, t * 9 + .5)
    for f in bm.faces: f.smooth = True
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mats.get('smoke')); link(name, me, 'Air')
plume('smoke_cabin', cw, 34, 7.5, (5.2, -1.2), .16, 1.05, 1); plume('smoke_station', LIGHTS['station']['stove'], 24, 4.6, (3.6, -.8), .09, .62, 2); plume('smoke_hut', LIGHTS['fishing']['stove'], 20, 3.0, (2.4, -.6), .07, .45, 3); plume('smoke_camp', LIGHTS['camp']['fire'], 22, 4.2, (3.0, -.7), .12, .60, 4)

import json
bpy.context.scene['spots'] = json.dumps(LIGHTS)
import mats as _m; [_m.get(k) for k in ('veil', 'flake')]
out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'scene.blend')); os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
say('saved', out, round(os.path.getsize(out) / 1e6, 1), 'MB', sum(len(m.polygons) for m in bpy.data.meshes), 'faces', len(bpy.data.objects), 'objects')
