"""Spruces, dead snags, birches, brush, grass. Every variant is grown from its own seed."""
import math, random
import numpy as np
from lib import MB, Mx, TAU

def spruce(seed, H=12., bare=.22, spread=.165, load=.6, ragged=.3, droop=1., gap=1., bend=.03, fine=1, twin=False):
    R = random.Random(seed); random.seed(seed); np.random.seed(seed); mb = MB()
    bx, by = R.uniform(-bend, bend) * H, R.uniform(-bend, bend) * H; dead = [R.uniform(0, TAU) for _ in range(2)]; hole = R.uniform(.2, .8)
    ax = lambda z: np.array([bx * (z / H) ** 2, by * (z / H) ** 2, z])
    r0 = .016 * H + .05
    zs = np.linspace(0, H, 9); mb.tube([ax(z) for z in zs], [r0 * (1.5 if i == 0 else 1) * (1 - .93 * z / H) for i, z in enumerate(zs)], 8, 'bark', False, .4)
    z0 = bare * H
    for i in range(int(4 + bare * 16)):                       # dead stubs on the bare trunk
        z = R.uniform(.05, .95) * z0 + .3; a = R.uniform(0, TAU); L = R.uniform(.25, .9); p = ax(z)
        d = np.array([math.cos(a), math.sin(a), R.uniform(-.35, .2)])
        mb.tube([p, p + d * L * .5, p + d * L + [0, 0, -.1]], [.035, .022, .006], 4, 'bark', False, .6)
    lop = R.uniform(0, TAU); z = z0; k = 0
    while z < H - .15:
        u = (z - z0) / (H - z0)
        Rm = spread * H * (1 - u) ** .82 * min(1, .55 + u * 5) + .12
        nb = 7 if u < .5 else (6 if u < .8 else 4)
        a0 = R.uniform(0, TAU)
        for b in range(nb):
            if R.random() < ragged * .40 * (1 - u * .6): continue
            a = a0 + TAU * b / nb + R.uniform(-.3, .3)
            if ragged > .5 and abs(u - hole) < .10 and math.cos(a - dead[0]) > .2: continue        # an old broken gap
            L = Rm * R.uniform(.72 - .2 * ragged, 1.16 + .2 * ragged) * (1 + (.10 + .22 * ragged) * math.cos(a - lop))
            drop = (.62 - .55 * u) * R.uniform(.7, 1.3) * droop
            frond(mb, R, ax(z + R.uniform(-.1, .1)), a, L, drop, load * R.uniform(.45, 1.35), u, fine)
        z += ((.052 - .024 * u) * H * R.uniform(.62, 1.) * .72 + .06) * gap; k += 1
    p = ax(H); mb.tube([p - [0, 0, .5], p + [0, 0, .28]], [.05, .012], 4, 'needle', False, .5)
    return mb

def frond(mb, R, o, a, L, drop, load, u, fine=1):
    ca, sa = math.cos(a), math.sin(a); n = (5 if L > .8 else 3) + (4 if fine > 1 and L > .6 else 0)
    ts = np.linspace(0, 1, n + 1); lift = .10 + .28 * u
    def P(t, w, dz=0):            # along, across
        r = L * t; z = L * (lift * t - drop * t ** 1.7) - abs(w) * .42 + dz
        return (o[0] + ca * r - sa * w, o[1] + sa * r + ca * w, o[2] + z)
    W = lambda t: L * .30 * math.sin(math.pi * min(1, .16 + t * .80)) ** .8 + .03
    def leaf(k, dz, mat, tint, wob, t0=0., puff=0.):
        V = []; F = []; T = []
        tt = t0 + (1 - t0) * ts
        for i, t in enumerate(tt): V.append(P(t * (k if mat == 'needlesnow' else 1), 0, dz + puff * (1 if 0 < i < n else .15)))
        m = len(V)
        for s in (-1, 1):
            tip = []; nt = []
            for i in range(n):
                t = tt[i]; w = W(t) * k * R.uniform(1 - wob, 1 + wob)
                f = min(1.03, t + (.16 + .05 * R.random()) * (1 - t0) * 5 / max(5, n))
                tip.append(len(V)); V.append(P(f, s * w, dz - (.03 if puff else 0)))
                t2 = (tt[i] + tt[i + 1]) / 2; nt.append(len(V)); V.append(P(min(1, t2 + .07), s * W(t2) * k * .50, dz))
            for i in range(n):
                q = [(i, tip[i], nt[i]), (i, nt[i], i + 1)] + ([(i + 1, nt[i], tip[i + 1])] if i < n - 1 else [])
                for f in q: F.append(f if s < 0 else f[::-1]); T.append(min(1, max(0, tint + R.uniform(-.18, .18))))
        mb.add(V, F, mat, T, bool(puff))
    leaf(1.0, -.05 * L - .03, 'needle', .10, .35)
    leaf(.92, 0, 'needle', .55, .30)
    if load > .22:
        leaf(min(.95, .42 + load * .55), .025, 'needlesnow', min(1, .35 + load * .6), .22, max(0, R.uniform(-.1, .38)), .05 + .11 * load * min(1, L))

def snag(seed, H=9.):
    R = random.Random(seed); random.seed(seed); mb = MB(); n = 9
    b = [np.array([0., 0, 0])]
    d = np.array([R.uniform(-.08, .08), R.uniform(-.08, .08), 1.])
    for i in range(n): d = d + [R.uniform(-.05, .05), R.uniform(-.05, .05), 0]; b.append(b[-1] + d * H / n)
    r0 = .022 * H + .05; rr = [r0 * (1.6 if i == 0 else 1) * (1 - .72 * i / n) for i in range(n + 1)]
    mb.tube(b, rr, 7, 'deadbark', True, .4, True, 'logend')
    t = b[-1]
    for i in range(4):
        a = R.uniform(0, TAU); mb.tube([t + [math.cos(a) * rr[-1] * .6, math.sin(a) * rr[-1] * .6, -.1], t + [math.cos(a) * rr[-1] * .8, math.sin(a) * rr[-1] * .8, R.uniform(.2, .75)]], [rr[-1] * .5, .01], 4, 'deadbark', False, .7)
    for i in range(int(H * 2.4)):
        k = R.uniform(.22, .97); j = k * n; i0 = min(n - 1, int(j)); p = b[i0] + (b[i0 + 1] - b[i0]) * (j - i0); a = R.uniform(0, TAU)
        L = R.uniform(.3, 1.) * (1.9 * (1 - k) + .5) * H / 9
        e = np.array([math.cos(a), math.sin(a), R.uniform(-.45, .15)])
        q = p + e * L * .5; w = q + e * L * .5 + [R.uniform(-.15, .15), R.uniform(-.15, .15), R.uniform(.0, .30) * L]
        mb.tube([p, q, w], [.05 * L + .02, .03 * L + .015, .008], 4, 'deadbark', False, .55)
        if L > .8: s = q + (w - q) * .3; mb.tube([s, s + [e[1] * .4, -e[0] * .4, .15]], [.02, .005], 3, 'deadbark', False, .6)
    return mb

def birch(seed, H=7.):
    R = random.Random(seed); random.seed(seed); mb = MB()
    def grow(p, d, L, r, k):
        n = 4; pts = [p]; 
        for i in range(n):
            d = d + np.array([R.uniform(-.13, .13), R.uniform(-.13, .13), .06]); d /= np.linalg.norm(d); pts.append(pts[-1] + d * L / n)
        rr = [r * (1 - .55 * i / n) for i in range(n + 1)]
        mb.tube(pts, rr, 7 if k == 0 else (4 if k == 1 else 3), 'birch' if k < 1 else ('birch' if r > .035 else 'bark'), False, R.uniform(.4, .9) if k < 2 else .8)
        if k == 3: return
        for j in range((7, 5, 4)[k]):
            f = R.uniform(.35 if k == 0 else .2, 1); i = min(n - 1, int(f * n)); q = pts[i] + (pts[i + 1] - pts[i]) * (f * n - i)
            a = R.uniform(0, TAU); up = (.75, .55, .3)[k]
            grow(q, np.array([math.cos(a), math.sin(a), up]) / math.hypot(1, up), L * R.uniform(.34, .52), rr[i] * .5, k + 1)
    grow(np.array([0., 0, 0]), np.array([R.uniform(-.12, .12), R.uniform(-.12, .12), 1.]), H * .82, .012 * H + .02, 0)
    return mb

def brush(seed, berries=True, S=1.):
    R = random.Random(seed); random.seed(seed); mb = MB()
    for i in range(16):
        a = R.uniform(0, TAU); L = R.uniform(.55, 1.15) * S; o = R.uniform(.1, .55)
        p = [np.array([math.cos(a) * .08, math.sin(a) * .08, 0])]
        for k in range(1, 5): t = k / 4; p.append(np.array([math.cos(a) * o * L * t, math.sin(a) * o * L * t, L * (t - .22 * t * t)]) + [R.uniform(-.05, .05), R.uniform(-.05, .05), 0])
        mb.tube(p, [.014, .012, .01, .007, .003], 3, 'rust' if berries else 'bark', False, .5)
        for k in (2, 3, 4):
            e = p[k] + [R.uniform(-.22, .22), R.uniform(-.22, .22), R.uniform(.02, .2)]; mb.tube([p[k], e], [.007, .003], 3, 'rust' if berries else 'bark', False, .4)
            if berries and R.random() < .75:
                for _ in range(2): blob(mb, e + np.array([R.uniform(-.05, .05) for _ in range(3)]), .034 * S, 'berry')
    return mb

def blob(mb, c, r, mat, tint=None, sq=1.):
    V = [(0, 0, sq), (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, -sq)]
    mb.add(np.array(V) * r + c, [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)], mat, tint, True)

def grass(seed, n=26, S=.6):
    R = random.Random(seed); mb = MB(); lean = R.uniform(0, TAU)
    for i in range(n):
        a = R.uniform(0, TAU); q = R.uniform(0, .20) * S; x, y = q * math.cos(a), q * math.sin(a); L = S * R.uniform(.5, 1.2)
        dx = math.cos(a) * .3 + math.cos(lean) * .35; dy = math.sin(a) * .3 + math.sin(lean) * .35; w = .011 + .008 * S
        px, py = -dy, dx; m = math.hypot(px, py) + 1e-6; px, py = px / m * w, py / m * w
        V = []
        for t in (0, .45, .8): V += [(x + dx * L * t * t - px * (1 - t * .6), y + dy * L * t * t - py * (1 - t * .6), L * t * (1 - .15 * t)), (x + dx * L * t * t + px * (1 - t * .6), y + dy * L * t * t + py * (1 - t * .6), L * t * (1 - .15 * t))]
        V.append((x + dx * L * 1.1, y + dy * L * 1.1, L * .82))
        mb.add(V, [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 6)], 'grass', R.random())
    return mb

def reeds(seed, n=12):
    R = random.Random(seed); random.seed(seed); mb = MB()
    for i in range(n):
        a = R.uniform(0, TAU); q = R.uniform(0, .5); x, y = q * math.cos(a), q * math.sin(a); L = R.uniform(.9, 1.7); d = np.array([R.uniform(-.2, .2), R.uniform(-.2, .2), 1.])
        o = np.array([x, y, 0.]); mb.tube([o, o + d * L * .5, o + d * L], [.013, .012, .008], 3, 'reed', False)
        if R.random() < .7: mb.tube([o + d * L * .80, o + d * L * .98], [.036, .034], 5, 'wood', True, .2)
        if R.random() < .5:
            b = o + d * L * .5; e = b + [R.uniform(-.4, .4), R.uniform(-.4, .4), .25]; mb.tube([o, b, e], [.02, .016, .004], 3, 'grass', False)
    return mb

def stump(seed, r=.28, h=.5):
    R = random.Random(seed); random.seed(seed); mb = MB()
    mb.tube([(0, 0, -.2), (0, 0, .1), (0, 0, h)], [r * 1.5, r * 1.12, r], 10, 'bark', True, .5, True, 'logend'); return mb

def fallen(seed, L=6.):
    R = random.Random(seed); random.seed(seed); mb = MB()
    p = [np.array([L * t, R.uniform(-.08, .08), .22 + R.uniform(-.03, .05)]) for t in np.linspace(0, 1, 7)]
    mb.tube(p, np.linspace(.27, .10, 7), 8, 'deadbark', True, .4, True, 'logend')
    for i in range(9):
        a = R.uniform(0, TAU); d = np.array([-.25, math.cos(a), math.sin(a)]); mb.tube([p[0], p[0] + d * .5, p[0] + d * R.uniform(.7, 1.1) + [R.uniform(-.2, .2), 0, 0]], [.11, .06, .012], 4, 'deadbark', False, .3)
    for i in range(13):
        k = R.randrange(2, 7); a = R.uniform(-.3, math.pi + .3); d = np.array([.45, math.cos(a), max(-.1, math.sin(a))]); l = R.uniform(.4, 1.3)
        mb.tube([p[k], p[k] + d * l * .5, p[k] + d * l + [0, 0, .08]], [.045, .03, .007], 4, 'deadbark', False, .6)
    return mb
