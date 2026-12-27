"""Buildings and things people left behind. Each function draws in its own local space: front faces -y."""
import math, random
import numpy as np
from lib import MB, Mx, TAU, cut_rock, curve
from trees import blob
U = random.uniform
A = np.array

def plank_wall(mb, x0, x1, z0, topz, y, mat='wood', w=.2, t=.05, gaps=0., holes=()):
    x = x0
    while x < x1 - .02:
        k = min(w * U(.8, 1.2), x1 - x); m = x + k / 2; hi = topz(m) if callable(topz) else topz
        segs = [(z0, hi)]
        for a, b, c, d in holes:
            if a - .02 < m < b + .02: segs = [q for s in segs for q in ((s[0], min(s[1], c)), (max(s[0], d), s[1])) if q[1] - q[0] > .04]
        if random.random() >= gaps:
            for a, b in segs: mb.box((k * .95, t, b - a + U(-.03, .03) * (b == hi)), (m, y + U(-.012, .012), (a + b) / 2), mat, (0, U(-.012, .012), 0))
        x += k

def slope(mb, O, u, v, Ul, Vl, mat='shingle', course=.25, w=.17, miss=0.):
    """courses of shingles from the eave up; O is the ridge corner, v runs down the slope"""
    O, u, v = A(O, float), A(u, float), A(v, float); n = np.cross(u, v); n = n if n[2] > 0 else -n
    mb.add([O - n * .05, O + u * Ul - n * .05, O + u * Ul + v * Vl - n * .05, O + v * Vl - n * .05, O - n * .01, O + u * Ul - n * .01, O + u * Ul + v * Vl - n * .01, O + v * Vl - n * .01],
           [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], 'wood', .1)
    nc = int(Vl / course) + 1; course = Vl / nc
    for c in range(nc):
        s = -U(0, w)
        while s < Ul:
            k = w * U(.7, 1.35); a = max(0, s); b = min(Ul, s + k); s += k
            if b - a < .05 or random.random() < miss: continue
            e = U(-.025, .04); lift = U(.028, .05)
            p = O + v * (c * course); q = O + v * ((c + 1) * course + e)
            P = [p + u * (a + .008), p + u * (b - .008), q + u * (b - .008) + n * lift, q + u * (a + .008) + n * lift]
            mb.add(P + [P[2] - n * .03, P[3] - n * .03], [(3, 2, 1, 0), (3, 5, 4, 2)], mat)

def tin(mb, O, u, v, Ul, Vl, mat='rust', sheet=.9):
    O, u, v = A(O, float), A(u, float), A(v, float); n = np.cross(u, v); n = n if n[2] > 0 else -n; s = 0
    while s < Ul - .05:
        k = min(sheet, Ul - s); N = int(k / .075); dv = U(-.06, .10); lift = U(0, .025); V = []; F = []
        for i in range(N + 1):
            q = O + u * (s + k * i / N) + n * (.02 + lift + .018 * (i % 2)); V += [q, q + v * (Vl + dv), q + v * (Vl + dv) - n * .012, q - n * .012]
        for i in range(N): a = i * 4; F += [(a, a + 1, a + 5, a + 4), (a + 3, a + 7, a + 6, a + 2), (a + 1, a + 2, a + 6, a + 5)]
        mb.add(V, [f[::-1] for f in F], mat, U(.1, .9)); s += k

def icicles(mb, a, b, dens=5, L=.35):
    a, b = A(a, float), A(b, float); D = np.linalg.norm(b - a)
    ph = U(0, 9)
    for i in range(int(D * dens * 1.3)):
        t = random.random(); g = math.sin(t * D * 1.7 + ph) + .6 * math.sin(t * D * 4.1 + ph * 2)
        if g < .15: continue
        l = L * U(.15, 1.1) ** 1.5 * (.6 + .7 * g); p = a + (b - a) * t
        mb.tube([p + [0, 0, .04], p - [0, 0, l * .5], p - [0, 0, l]], [.024 + l * .035, .014 + l * .02, .002], 5, 'icicle', False, .5)

def window(mb, x, y, z, w=.8, h=.8, lit=True, nx=2, nz=2, mat='greywood', shut=None, face=-1):
    f = face
    mb.box((w, .03, h), (x, y - f * .02, z), 'glow' if lit else 'metal', tint=U(.4, .9) if lit else .1)
    t = .07
    for s in (-1, 1):
        mb.box((t, .1, h + .16), (x + s * (w / 2 + t / 2), y + f * .04, z), mat); mb.box((w + .26, .12, t), (x, y + f * .05, z + s * (h / 2 + t / 2)), mat)
    for i in range(1, nx): mb.box((.035, .05, h), (x - w / 2 + w * i / nx, y + f * .015, z), mat, tint=.3)
    for i in range(1, nz): mb.box((w, .05, .035), (x, y + f * .015, z - h / 2 + h * i / nz), mat, tint=.3)
    mb.box((w + .34, .20, .05), (x, y + f * .10, z - h / 2 - .10), mat, tint=.7)
    if shut:
        for s in (-1, 1):
            tilt = U(-.16, .16) if s > 0 else 0
            for i in range(3): mb.box((.14, .035, h + .08), (x + s * (w / 2 + .20 + i * .15), y + f * .07, z - abs(tilt) * .3), shut, (0, tilt, 0))
            for q in (-.28, .28): mb.box((.44, .03, .07), (x + s * (w / 2 + .35), y + f * .10, z + q * h - abs(tilt) * .3), shut, (0, tilt, 0), tint=.2)

def door(mb, x, y, z, w=.95, h=2., mat='green', face=-1, open_=0.):
    f = face
    for s in (-1, 1): mb.box((.10, .16, h + .1), (x + s * (w / 2 + .05), y + f * .04, z + h / 2), 'greywood')
    mb.box((w + .3, .16, .11), (x, y + f * .04, z + h + .06), 'greywood')
    mb.push(Mx((x - w / 2, y + f * .03, z), (0, 0, f * open_)))
    for i in range(5): mb.box((w / 5 * .96, .05, h), (w / 5 * (i + .5), 0, h / 2), mat)
    for q in (.35, 1.65): mb.box((w * .92, .035, .11), (w / 2, f * .04, q), mat, tint=.15)
    mb.box((w * 1.1, .03, .09), (w / 2, f * .045, 1.0), mat, (0, .88, 0), tint=.2); mb.box((.05, .08, .16), (w * .88, f * .06, 1.02), 'metal'); mb.pop()

def stones(mb, x, y, z0, z1, sx, sy, seed, course=.24, mat='stone', taper=0.):
    """a stack laid in rough courses"""
    R = random.Random(seed); z = z0; k = 0; H = z1 - z0
    mb.box((sx * .86, sy * .86, H), (x, y, (z0 + z1) / 2), mat, tint=.05, taper=1 - taper)
    while z < z1 - .05:
        f = 1 - taper * (z - z0) / H; h = course * R.uniform(.8, 1.2); hx, hy = sx * f / 2, sy * f / 2
        for a, b, L, rot in ((-hx, -hy, 2 * hx, 0), (hx, -hy, 2 * hy, math.pi / 2), (hx, hy, 2 * hx, math.pi), (-hx, hy, 2 * hy, -math.pi / 2)):
            s = 0
            while s < L - .04:
                l = min(R.uniform(.18, .42), L - s); c, d = math.cos(rot), math.sin(rot); m = s + l / 2
                mb.box((l * .94, R.uniform(.10, .17), h * .92), (x + a + c * m, y + b + d * m, z + h / 2), mat, (0, 0, rot), j=.018, tint=R.random()); s += l
        z += h; k += 1

def log_walls(mb, L, W, z0, n, r, holes):
    """horizontal logs with crossed corners; holes = {'S','N','E','W': [(a0,a1,z0,z1)]}"""
    h = r * 1.80
    for side, (o, d, ln) in {'S': ((-L / 2, -W / 2), (1, 0), L), 'N': ((-L / 2, W / 2), (1, 0), L), 'W': ((-L / 2, -W / 2), (0, 1), W), 'E': ((L / 2, -W / 2), (0, 1), W)}.items():
        off = 0 if side in 'SN' else h / 2
        for i in range(n):
            z = z0 + r + i * h + off; e = U(.18, .34)
            segs = [(-e, ln + U(.18, .34))]
            for a, b, c, dd in holes.get(side, []):
                if c < z < dd: segs = [q for s in segs for q in ((s[0], min(s[1], a)), (max(s[0], b), s[1])) if q[1] - q[0] > .08]
            for a, b in segs: mb.log((o[0] + d[0] * a, o[1] + d[1] * a, z), (o[0] + d[0] * b, o[1] + d[1] * b, z), r * U(.95, 1.06), 8)
            c = ln / 2; q = [(0, ln)]
            for a, b, c0, dd in holes.get(side, []):
                if c0 < z + h / 2 < dd: q = [k for s in q for k in ((s[0], a), (b, s[1])) if k[1] > k[0]]
            for a, b in q: mb.box((b - a, r * .9, h * .55) if d[0] else (r * .9, b - a, h * .55), (o[0] + d[0] * (a + b) / 2, o[1] + d[1] * (a + b) / 2, z + h / 2), 'cream', tint=.1)
    return z0 + n * h + r * .3

def cabin(mb, roof):
    L, W, z0 = 7.4, 5.2, .42
    for x in np.arange(-L / 2, L / 2 + .1, .62):
        for y in (-W / 2, W / 2):
            V, F, T = cut_rock((U(.55, .75), U(.5, .7), .7), random.randrange(9999), 8, .02); mb.add(V, F, 'stone', T, M=Mx((x, y, .18)))
    for y in np.arange(-W / 2 + .5, W / 2, .62):
        for x in (-L / 2, L / 2): V, F, T = cut_rock((U(.5, .7), U(.55, .75), .7), random.randrange(9999), 8, .02); mb.add(V, F, 'stone', T, M=Mx((x, y, .18)))
    holes = {'S': [(1.0, 1.95, z0 + .75, z0 + 1.75), (3.05, 4.05, z0 - 1, z0 + 2.05), (5.15, 6.35, z0 + .75, z0 + 1.75)], 'E': [(1.9, 3.2, z0 + .8, z0 + 1.8)], 'W': [(3.3, 4.2, z0 + .8, z0 + 1.7)]}
    top = log_walls(mb, L, W, z0, 9, .145, holes)
    y = -W / 2
    window(mb, 1.475 - L / 2, y - .08, z0 + 1.25, .85, .9, True, shut='red'); window(mb, 5.75 - L / 2, y - .08, z0 + 1.25, 1.1, .9, True, 3, 2)
    door(mb, 3.55 - L / 2, y - .06, z0, .92, 1.98, 'green')
    mb.push(Mx((L / 2 + .08, 0, 0), (0, 0, math.pi / 2))); window(mb, -.05, 0, z0 + 1.3, 1.15, .9, True, 3, 2, shut='red'); mb.pop()
    rise = 2.25; hs = W / 2 + .55; k = rise / (W / 2); ez = top - .55 * k; rz = top + rise
    for s in (-1, 1):                                                     # board gables with a loft window
        mb.push(Mx((s * (L / 2), 0, 0), (0, 0, s * math.pi / 2)))
        plank_wall(mb, -W / 2 - .1, W / 2 + .1, top - .15, lambda x: rz - abs(x) * k - .10, -.02, 'wood', .22, .06, holes=((-.35, .35, top + .55, top + 1.2),))
        window(mb, 0, -.06, top + .88, .6, .6, s > 0, 2, 2)
        for q in (-1, 1): mb.box((.13, .10, math.hypot(hs, hs * k) + .1), (q * hs / 2, -.42, rz - hs * k / 2 + .02), 'greywood', (0, -q * math.atan2(1, k), 0))
        mb.pop()
    ox = .5; sl = math.hypot(hs, hs * k)
    for s in (-1, 1):
        v = A((0, s * hs, -hs * k)) / sl
        slope(roof, (-L / 2 - ox, 0, rz + .06), (1, 0, 0), v, L + 2 * ox, sl)
        for x in np.arange(-L / 2 - ox + .1, L / 2 + ox, .72): mb.box((.09, .14, .55), (x, s * (hs - .20), ez + .17), 'wood', (s * (math.pi / 2 - math.atan(k)), 0, 0))
    mb.log((-L / 2 - ox - .1, 0, rz - .10), (L / 2 + ox + .1, 0, rz - .10), .09)
    # porch
    px0, px1, pd = -1.35, 3.35, 1.75
    for x in np.arange(px0, px1, .19): mb.box((.17, pd + .1, .06), (x + .1, y - pd / 2 - .05, z0 - .03), 'greywood', (0, 0, U(-.01, .01)))
    mb.box((px1 - px0, .12, .16), ((px0 + px1) / 2, y - pd, z0 - .14), 'wood')
    for i, x in enumerate((px0 + .1, .95, px1 - .1)):
        mb.log((x, y - pd + .1, z0 - .35), (x, y - pd + .1, z0 + 2.0), .075, 7)
        mb.box((.07, .07, .6), (x + .17 * (1 if i < 2 else -1), y - pd + .1, z0 + 1.78), 'wood', (0, .8 * (1 if i < 2 else -1), 0))
    mb.log((px0 - .2, y - pd + .1, z0 + 2.05), (px1 + .2, y - pd + .1, z0 + 2.05), .08, 7)
    v = A((0, -(pd + .45), -.82)); vl = np.linalg.norm(v)
    slope(roof, (px0 - .3, y + .12, z0 + 2.92), (1, 0, 0), v / vl, px1 - px0 + .6, vl, miss=.02)
    for z in (.42, .86):
        mb.log((.95, y - pd + .1, z0 + z), (px1 - .1, y - pd + .1, z0 + z), .042, 6)
        mb.log((px1 - .1, y - pd + .1, z0 + z), (px1 - .1, y - .15, z0 + z), .042, 6)
    for i, q in enumerate((.32, .12)): mb.box((1.4, .34, .09), (-.15, y - pd - .22 - i * .34, z0 - .22 - i * .20), 'greywood')
    icicles(mb, (px0 - .3, y - pd - .36, z0 + 2.08), (px1 + .3, y - pd - .36, z0 + 2.08), 5, .42)
    icicles(mb, (-L / 2 - ox, -hs - .02, ez + .02), (px0 - .4, -hs - .02, ez + .02), 6, .55); icicles(mb, (px1 + .4, -hs - .02, ez + .02), (L / 2 + ox, -hs - .02, ez + .02), 6, .6)
    # things on the porch
    mb.box((1.3, .36, .07), (2.2, y - .32, z0 + .46), 'greywood'); [mb.box((.07, .3, .44), (2.2 + s * .55, y - .32, z0 + .22), 'greywood') for s in (-1, 1)]
    barrel(mb, -1.0, y - .42, z0); crate(mb, 2.95, y - 1.2, z0, .5); crate(mb, 2.92, y - 1.18, z0 + .5, .36, .5)
    lantern(mb, (.62, y - pd + .12, z0 + 1.62)); snowshoes(mb, .72, y - .14, z0 + 1.35)
    antlers(mb, 3.55 - L / 2, y - .22, z0 + 2.28)
    # chimney on the west gable
    stones(mb, -L / 2 - .42, .55, -.3, rz + .75, 1.15, 1.35, 5, .25, taper=.38)
    mb.box((.95, 1.05, .10), (-L / 2 - .42, .55, rz + .80), 'stone', tint=.9); mb.cyl(.17, .15, .34, (-L / 2 - .42, .45, rz + .84), 9, 'rust')
    # split wood stacked along the east wall
    woodpile(mb, L / 2 + .55, -1.9, 0, 1.25, 4, .5, math.pi / 2)
    return dict(chim=(-L / 2 - .42, .45, rz + 1.2), lamps=[(1.475 - L / 2, y - .5, z0 + 1.2), (5.75 - L / 2, y - .5, z0 + 1.2), (L / 2 + .5, 0, z0 + 1.3)], lantern=(.62, y - pd - .1, z0 + 1.6), rz=rz)

def barrel(mb, x, y, z, r=.29, h=.82, mat='wood', rot=(0, 0, 0)):
    mb.push(Mx((x, y, z), rot)); mb.tube([(0, 0, h * t) for t in (0, .25, .5, .75, 1)], [r * .84, r * .97, r, r * .97, r * .84], 12, mat, True)
    for t in (.18, .82): mb.tube([(0, 0, h * t - .03), (0, 0, h * t + .03)], [r * .97, r * .97], 12, 'metal', False, .4)
    mb.pop()
def drum(mb, x, y, z, mat='blue', rot=(0, 0, 0)):
    mb.push(Mx((x, y, z), rot)); mb.cyl(.29, .29, .88, n=14, mat=mat, tint=U(.2, .8))
    for t in (.02, .3, .58, .86): mb.cyl(.305, .305, .03, (0, 0, t), 14, mat, tint=.9)
    mb.pop()
def crate(mb, x, y, z, s=.5, rot=0., mat='wood'):
    mb.push(Mx((x, y, z), (0, 0, rot))); mb.box((s * .94, s * .94, s * .94), (0, 0, s / 2), mat, tint=.1)
    for q in range(4):
        mb.push(Mx((0, 0, 0), (0, 0, q * math.pi / 2)))
        for i in range(4): mb.box((s, .025, s * .22), (0, -s / 2, s * (.125 + i * .25)), mat)
        for e in (-1, 1): mb.box((.05, .03, s), (e * s * .47, -s / 2 - .02, s / 2), mat, tint=.8)
        mb.pop()
    for i in range(4): mb.box((s * .23, s, .025), (s * (-.375 + i * .25), 0, s), mat)
    mb.pop()
def lantern(mb, c, k=1.):
    x, y, z = c; mb.cyl(.075 * k, .075 * k, .05 * k, (x, y, z - .15 * k), 8, 'metal'); mb.cyl(.055 * k, .055 * k, .17 * k, (x, y, z - .10 * k), 8, 'lampglow', tint=.8); mb.cyl(.085 * k, .03 * k, .09 * k, (x, y, z + .07 * k), 8, 'metal')
    for a in range(4): mb.box((.012, .012, .2 * k), (x + math.cos(a * TAU / 4) * .07 * k, y + math.sin(a * TAU / 4) * .07 * k, z), 'metal')
    mb.tube([(x - .05 * k, y, z + .15 * k), (x, y, z + .25 * k), (x + .05 * k, y, z + .15 * k)], .008, 4, 'metal', False)
def snowshoes(mb, x, y, z):
    for s in (-1, 1):
        P = [(x + s * .16 + .13 * math.cos(a) * (1 if math.sin(a) > -.6 else .6), y, z + .42 * math.sin(a)) for a in np.linspace(0, TAU, 14)]
        mb.tube(P, .015, 4, 'rust', False)
        for i in range(-3, 4): mb.box((.22, .008, .012), (x + s * .16, y, z + i * .09), 'rope')
def antlers(mb, x, y, z):
    mb.box((.26, .05, .3), (x, y, z), 'wood', tint=.2)
    for s in (-1, 1):
        m = [A((x + s * .05, y - .03, z + .08)), A((x + s * .30, y - .12, z + .18)), A((x + s * .48, y - .16, z + .42)), A((x + s * .44, y - .2, z + .66))]
        mb.tube(m, [.028, .024, .018, .006], 5, 'cream', False, .8)
        for i, d in ((1, (0, -.06, .26)), (2, (s * .2, -.05, .12)), (2, (-s * .10, -.05, .22))): mb.tube([m[i], m[i] + d], [.018, .005], 4, 'cream', False, .8)
def woodpile(mb, x, y, z, h, w, L, rot=0.):
    mb.push(Mx((x, y, z), (0, 0, rot))); r = .085; n = int(w / (2 * r))
    for j in range(int(h / (1.75 * r))):
        for i in range(n - (j % 2)):
            if j * 1.75 * r > h * (.72 + .28 * math.sin(i * .7)): continue
            q = r * U(.78, 1.08); mb.tube([(r + i * 2 * r + (j % 2) * r, U(-.05, .05) - L / 2, r + j * 1.75 * r), (r + i * 2 * r + (j % 2) * r, L / 2 + U(-.05, .05), r + j * 1.75 * r)], q, random.choice((5, 6, 7)), 'bark', True, None, False, 'logend')
    for e in (0, n * 2 * r): mb.box((.07, .07, h + .2), (e, 0, h / 2), 'greywood')
    mb.pop()

def woodshed(mb, roof):
    L, W, H = 3.3, 1.9, 2.0
    for x in (-L / 2, 0, L / 2):
        for y, h in ((-W / 2, H + .35), (W / 2, H - .15)): mb.log((x, y, -.3), (x + U(-.04, .04), y, h), .075, 7)
    plank_wall(mb, -L / 2, L / 2, .05, H - .25, W / 2 + .06, 'greywood', .2, .04, .08)
    for s in (-1, 1): mb.push(Mx((s * (L / 2 + .06), 0, 0), (0, 0, math.pi / 2))); plank_wall(mb, -W / 2, W / 2, .05, lambda x: H - .05 - x * .26, 0, 'greywood', .2, .04, .1); mb.pop()
    v = A((0, W + .8, -.58)); n = np.linalg.norm(v); tin(roof, (-L / 2 - .3, -W / 2 - .45, H + .55), (1, 0, 0), v / n, L + .6, n, 'rust')
    mb.log((-L / 2 - .2, -W / 2, H + .30), (L / 2 + .2, -W / 2, H + .30), .07, 7)
    woodpile(mb, -L / 2 + .1, .42, 0, 1.55, 1.5, .55); woodpile(mb, .1, .42, 0, 1.15, 1.4, .55); woodpile(mb, -L / 2 + .15, -.3, 0, .8, 1.3, .5)
    icicles(mb, (-L / 2, W / 2 + .34, H + .02), (L / 2, W / 2 + .34, H + .02), 4, .3)

def axe_stump(mb):
    mb.tube([(0, 0, -.2), (0, 0, .15), (0, 0, .55)], [.42, .34, .31], 11, 'bark', True, .5, True, 'logend')
    mb.push(Mx((.05, 0, .60), (0, .75, .4))); mb.tube([(0, 0, 0), (.0, .02, .4), (0, 0, .8)], [.02, .017, .024], 6, 'rope'); mb.box((.05, .22, .15), (0, .04, .02), 'metal', tint=.9); mb.pop()
    for i in range(16):
        a = U(0, TAU); r = U(.5, 1.5); mb.push(Mx((r * math.cos(a), r * math.sin(a), .10), (U(-.3, .3), U(-.3, .3), U(0, TAU)))); mb.box((.45, .13, .12), (0, 0, 0), 'logend', j=.02, tint=U(.2, 1)); mb.pop()

def boathouse(mb, roof):
    L, W, H = 5., 3.5, 2.3                       # ridge along x, the big doors face -x
    for x in np.linspace(-L / 2, L / 2, 4):
        for y in (-W / 2, W / 2): mb.log((x, y, -1.0), (x, y, .3), .10, 7)
    for s in (-1, 1): plank_wall(mb, -L / 2, L / 2, .1, H, s * W / 2, 'red', .23, .05, .03, holes=((-.5, .4, 1.0, 1.75),) if s < 0 else ())
    window(mb, -.05, -W / 2 - .05, 1.37, .85, .7, False, 2, 2)
    rise = 1.45; k = rise / (W / 2)
    for s in (-1, 1):
        mb.push(Mx((s * L / 2, 0, 0), (0, 0, s * math.pi / 2))); plank_wall(mb, -W / 2, W / 2, .1 if s > 0 else 2.15, lambda x: H + rise - abs(x) * k - .05, 0, 'red', .23, .05, .02); mb.pop()
    mb.box((.10, W * .98, .16), (-L / 2 - .05, 0, 2.18), 'greywood')
    for s in (-1, 1):                              # one door open, one ajar
        mb.push(Mx((-L / 2 - .05, s * W / 2 * .96, .1), (0, 0, -math.pi / 2 - 1.95 if s > 0 else math.pi / 2 + .42)))
        for i in range(7): mb.box((.22, .045, 2.0 + U(-.04, .02)), (.12 + i * .225, 0, 1.0), 'red')
        for z in (.35, 1.6): mb.box((1.55, .04, .13), (.8, -.05, z), 'greywood')
        mb.box((1.9, .035, .11), (.8, -.05, .98), 'greywood', (0, .68, 0)); mb.pop()
    hs = W / 2 + .4; sl = math.hypot(hs, hs * k); ov = .4
    for s in (-1, 1):
        v = A((0, s * hs, -hs * k)) / sl; tin(roof, (-L / 2 - ov, 0, H + rise + .05), (1, 0, 0), v, L + 2 * ov, sl, 'rust', .85)
        for q in (-1, 1): mb.box((.06, .13, sl), (q * (L / 2 + ov - .05), s * hs / 2, H + rise - hs * k / 2 - .02), 'greywood', (s * (math.pi / 2 - math.atan(k)) + (0 if s > 0 else 0), 0, 0))
    mb.box((L + .9, .22, .05), (0, 0, H + rise + .11), 'rust', tint=.3)
    for i in range(9): mb.box((.20, 2.1, .06), (-L / 2 - .25 - i * .23, 0, .06 - i * .105), 'greywood', (0, -.42, U(-.03, .03)))
    for s in (-1, 1): mb.box((2.3, .11, .12), (-L / 2 - 1.1, s * .8, -.42), 'wood', (0, -.43, 0))
    mb.push(Mx((.5, -W / 2 - .12, 1.0))); ring(mb, (1.3, 0, .6), .33); mb.pop()
    icicles(mb, (-L / 2, -hs, H - .08 - .4 * k + .2), (L / 2, -hs, H - .08 - .4 * k + .2), 5, .45)
    for i in range(3): mb.tube([(1.55 + i * .13, -W / 2 - .10, .2), (1.70 + i * .13, -W / 2 - .07, 2.0)], [.022, .02], 5, 'greywood'); mb.box((.14, .03, .5), (1.72 + i * .13, -W / 2 - .07, 2.0), 'greywood')
def ring(mb, c, r):
    P = [(c[0] + r * math.cos(a), c[1], c[2] + r * math.sin(a)) for a in np.linspace(0, TAU, 17)]; V = 'cream'
    for i in range(4): mb.tube(P[i * 4:i * 4 + 5], .062, 7, 'cream' if i % 2 else 'red', False, .8)

def outhouse(mb, roof):
    w, H = 1.25, 2.1
    for s in (-1, 1):
        plank_wall(mb, -w / 2, w / 2, 0, H + (.35 if s < 0 else 0), s * w / 2, 'greywood', .2, .05, 0, holes=((-.36, .36, .1, 1.95),) if s < 0 else ())
        mb.push(Mx((s * w / 2, 0, 0), (0, 0, math.pi / 2))); plank_wall(mb, -w / 2, w / 2, 0, lambda x: H + .17 - x * .28, 0, 'greywood', .2, .05); mb.pop()
    mb.push(Mx((-.36, -w / 2 - .04, .1), (0, 0, -.55)))
    for i in range(4): mb.box((.175, .045, 1.85), (.09 + i * .18, 0, .93), 'blue')
    for z in (.3, 1.5): mb.box((.7, .035, .1), (.36, -.04, z), 'blue', tint=.1)
    P = [(.36 + .10 * math.cos(a), -.032, 1.25 + .10 * math.sin(a)) for a in np.linspace(.9, TAU - .9, 9)] + [(.36 + .02 + .075 * math.cos(a), -.032, 1.25 + .075 * math.sin(a)) for a in np.linspace(TAU - 1.1, 1.1, 9)]
    mb.add(P, [(i, i + 1, 16 - i, 17 - i) for i in range(8)], 'char', .1); mb.pop()
    v = A((0, w + .5, -.45)); n = np.linalg.norm(v); slope(roof, (-w / 2 - .22, -w / 2 - .28, H + .52), (1, 0, 0), v / n, w + .44, n, 'shingle', .27, .22)

def station(mb, roof):
    """weather hut on stilts with a mast, wind cups and a slatted instrument box"""
    L, W, z0, H = 3.3, 2.9, 1.35, 2.15
    for x in (-L / 2 + .1, L / 2 - .1):
        for y in (-W / 2 + .1, W / 2 - .1): mb.log((x, y, -.8), (x, y, z0), .11, 7)
    for y in (-W / 2 + .1, W / 2 - .1): mb.box((3.6, .07, .11), (0, y, z0 / 2 - .1), 'wood', (0, .42, 0)); mb.box((3.6, .07, .11), (0, y + .08, z0 / 2 - .1), 'wood', (0, -.42, 0))
    for x in np.arange(-L / 2 - .1, L / 2 + .1, .2): mb.box((.18, W + 1.5, .07), (x + .1, -.65, z0), 'greywood')
    z = z0 + .04
    plank_wall(mb, -L / 2, L / 2, z, z + H, -W / 2, 'green', .19, .05, holes=((-1.35, .25, z + .85, z + 1.7), (.55, 1.4, z, z + 1.95)))
    plank_wall(mb, -L / 2, L / 2, z, z + H, W / 2, 'green', .19, .05)
    for s in (-1, 1): mb.push(Mx((s * L / 2, 0, 0), (0, 0, s * math.pi / 2))); plank_wall(mb, -W / 2, W / 2, z, z + H, 0, 'green', .19, .05, holes=((-.75, .75, z + .85, z + 1.7),)); window(mb, 0, -.03, z + 1.27, 1.45, .8, True, 3, 1, 'cream'); mb.pop()
    window(mb, -.55, -W / 2 - .03, z + 1.27, 1.55, .8, True, 3, 1, 'cream'); door(mb, .98, -W / 2 - .02, z, .8, 1.9, 'cream')
    for sx in (-1, 1):
        for sy in (-1, 1): mb.box((.12, .12, H), (sx * L / 2, sy * W / 2, z + H / 2), 'cream', tint=.6)
    hx, hy, rz, ez = L / 2 + .45, W / 2 + .45, z + H + 1.0, z + H                     # hipped roof
    for (a, b) in (((-hx, -hy), (hx, -hy)), ((hx, -hy), (hx, hy)), ((hx, hy), (-hx, hy)), ((-hx, hy), (-hx, -hy))):
        a = A((*a, ez)); b = A((*b, ez)); p = A((0, 0, rz)); nn = 7
        for i in range(nn):
            t0, t1 = i / nn, (i + 1) / nn + .02; m = max(1, int(np.linalg.norm(b - a) * (1 - t0) / .28))
            for j in range(m):
                q = lambda t, s: a * (1 - s) * (1 - t) + b * s * (1 - t) + p * t
                l = .035 * U(.6, 1.4); V = [q(t0, (j + .03) / m) + [0, 0, l + .03], q(t0, (j + .97) / m) + [0, 0, l + .03], q(min(t1, 1), (j + .97) / m) + [0, 0, .03], q(min(t1, 1), (j + .03) / m) + [0, 0, .03]]; roof.add(V + [V[0] - A((0, 0, .06)), V[1] - A((0, 0, .06))], [(0, 1, 2, 3), (4, 5, 1, 0)], 'shingle')
    roof.add([(-hx, -hy, ez), (hx, -hy, ez), (hx, hy, ez), (-hx, hy, ez), (0, 0, rz)], [(3, 2, 1, 0), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], 'wood', .1)
    dy = -W / 2 - 1.3
    for x in np.linspace(-L / 2 - .05, L / 2 + .05, 5): mb.log((x, dy, z0), (x, dy, z0 + 1.0), .04, 6)
    for q in (.5, .98): mb.log((-L / 2 - .1, dy, z0 + q), (L / 2 + .1, dy, z0 + q), .035, 6)
    for x in (-L / 2 - .05,): mb.log((x, dy, z0 + .98), (x, -W / 2, z0 + .98), .035, 6)
    for i in range(7): mb.box((.24, .85, .05), (L / 2 + .45 + i * .26, -W / 2 - .75, z0 - .15 - i * .22), 'greywood')
    for s in (-1, 1): mb.box((2.4, .06, .15), (L / 2 + 1.2, -W / 2 - .75 + s * .43, z0 - .85), 'wood', (0, .70, 0))
    mb.cyl(.08, .08, .9, (-.9, .5, rz - .75), 8, 'metal'); mb.cyl(.15, .03, .14, (-.9, .5, rz + .2), 8, 'metal')
    icicles(mb, (-hx, -hy, ez), (hx, -hy, ez), 5, .4)
    return dict(stove=(-.9, .5, rz + .35), lamp=(-.4, -W / 2 - .5, z + 1.2))

def mast(mb, H=9.5):
    t = .22
    c = [(t * math.cos(a), t * math.sin(a)) for a in (.5, .5 + TAU / 3, .5 + 2 * TAU / 3)]
    for x, y in c: mb.tube([(x, y, -.3), (x * .4, y * .4, H)], .026, 5, 'metal')
    n = 20
    for i in range(n):
        z0, z1 = H * i / n, H * (i + 1) / n; f0, f1 = 1 - .6 * i / n, 1 - .6 * (i + 1) / n
        for k in range(3): a, b = c[k], c[(k + 1) % 3]; mb.tube([(a[0] * f0, a[1] * f0, z0), (b[0] * f1, b[1] * f1, z1)], .012, 3, 'red' if (i // 4) % 2 else 'cream', False)
    mb.tube([(0, 0, H), (0, 0, H + 1.5)], [.022, .010], 5, 'metal'); mb.box((1.3, .04, .04), (0, 0, H - .1), 'metal', (0, 0, .5))
    for s in (-1, 1):                              # cups and vane
        x, y = s * .62 * math.cos(.5), s * .62 * math.sin(.5); mb.cyl(.014, .014, .3, (x, y, H - .1), 5, 'metal')
        if s > 0:
            for k in range(3): a = k * TAU / 3; mb.box((.26, .02, .02), (x + .13 * math.cos(a), y + .13 * math.sin(a), H + .2), 'metal', (0, 0, a)); blob(mb, (x + .27 * math.cos(a), y + .27 * math.sin(a), H + .2), .06, 'metal', .9)
        else: mb.box((.5, .015, .02), (x, y, H + .22), 'metal', (0, 0, 1.1)); mb.box((.2, .012, .18), (x - .12, y - .23, H + .22), 'red', (0, 0, 1.1))
    for i, z in enumerate((H * .62, H * .72)): mb.box((.7, .05, .05), (0, 0, z), 'metal', (0, 0, i * 1.5)); mb.cyl(.16, .24, .09, (.4 * math.cos(i * 1.5), .4 * math.sin(i * 1.5), z), 10, 'cream', (1.4, 0, i))

def instrument_box(mb):
    for x in (-.3, .3):
        for y in (-.25, .25): mb.box((.06, .06, 1.3), (x, y, .5), 'cream')
    mb.box((.62, .52, .6), (0, 0, 1.4), 'greywood', tint=0)
    for q in range(4):
        mb.push(Mx((0, 0, 0), (0, 0, q * math.pi / 2)))
        for i in range(7): mb.box((.70 if q % 2 == 0 else .6, .03, .075), (0, -.30 if q % 2 == 0 else -.35, 1.14 + i * .085), 'cream', (.6, 0, 0), tint=.8)
        mb.pop()
    mb.box((.9, .8, .05), (0, 0, 1.79), 'cream', (.08, 0, 0), tint=.9)

def dock(mb, L, w=1.5):
    """runs along -y from the shore"""
    s = 0; i = 0
    while s < L:
        k = .20 * U(.85, 1.15)
        if not (i in (9, 17, 18)): mb.box((w * U(.95, 1.08), k * .9, .06), (U(-.04, .04), -s - k / 2, .02 + U(-.015, .02)), 'greywood', (U(-.02, .02), U(-.02, .02), U(-.03, .03)))
        s += k; i += 1
    for x in (-w * .4, w * .4): mb.box((.12, L, .14), (x, -L / 2, -.10), 'wood')
    for y in np.arange(.2, L + .1, 1.75):
        for x in (-w / 2 - .06, w / 2 + .06):
            h = U(.45, .85); q = U(-.06, .06); mb.log((x, -y, -1.4), (x + q, -y + U(-.05, .05), h), .10, 8)
            if random.random() < .4: mb.tube([(x + q + .12 * math.cos(a), -y + .12 * math.sin(a), h - .25 + a * .012) for a in np.linspace(0, TAU * 3, 26)], .018, 4, 'rope', False)

def skiff(mb, L=3.6, W=1.35, D=.5, mat='blue', seats=True, tint=.5):
    """open boat, hull loft in planks; keel down, bow to +x"""
    n = 12; m = 5; V = []; S = np.linspace(0, 1, n + 1)
    for t in S:
        b = W / 2 * (math.sin(math.pi * min(1, (.62 * t + .30) if t < .55 else (.641 + (t - .55) * .80))) ** .8 if t < 1 else 0.02) * (1 if t < .5 else (1 - ((t - .5) / .5) ** 2.6) ** .75 if t < 1 else .02)
        sheer = D * (1 + .22 * (2 * t - .8) ** 2); keel = .10 * D * max(0, (t - .75) / .25) ** 2 * 6
        for s in (-1, 1):
            for j in range(m + 1): a = j / m; V.append(((t - .5) * L + .10 * L * (t > .9) * a * (t - .9) * 10 * .5, s * b * a ** .62, keel + (sheer - keel) * a ** 1.5))
    q = 2 * (m + 1); F = []; T = []
    for i in range(n):
        for s in (0, 1):
            for j in range(m):
                a = i * q + s * (m + 1) + j; f = (a, a + 1, a + q + 1, a + q); F.append(f if s else f[::-1]); T.append(tint + (.25 if j % 2 else -.12) + (.4 if j == m - 1 else 0))
    mb.add(V, F, mat, T); Vi = A(V) * [.97, .93, 1] + [0, 0, .035]; mb.add(Vi, [f[::-1] for f in F], 'greywood', [.3 + .3 * (k % 3) / 3 for k in range(len(F))])
    tr = [k for k in range(m, -1, -1)] + [m + 1 + k for k in range(1, m + 1)]; mb.add([V[k] for k in tr], [tuple(range(len(tr)))], mat, tint); mb.add([V[k] for k in tr], [tuple(range(len(tr)))[::-1]], mat, tint)
    for s in (0, 1): P = [A(V[i * q + s * (m + 1) + m]) + [0, 0, .015] for i in range(n + 1)]; mb.tube(P, .034, 5, 'greywood', True, .8)
    mb.tube([A(V[i * q]) - [0, 0, .02] for i in range(n + 1)], .03, 4, 'wood', True, .3)
    if seats:
        for t in (.2, .48, .74): i = int(t * n); w = V[i * q + m + 1 + m][1] * 1.75; mb.box((.24, w, .04), ((t - .5) * L, 0, D * .72), 'greywood')
    return V

def workboat(mb):
    """old lake boat, held in the ice"""
    L, W, D = 6.8, 2.5, 1.25; skiff(mb, L, W, D, 'cream', False, .25)
    for x in np.arange(-L / 2 + .35, L / 2 - 1.1, .19): t = x / L + .5; w = W * .9 * math.sin(math.pi * min(.9, .30 + t * .62)) ** .6 * (1 if t < .55 else (1 - ((t - .5) / .5) ** 2.6) ** .7); mb.box((.175, w, .05), (x, 0, D * .84), 'greywood')
    z = D * .86; cx = -.35                                               # wheelhouse
    for s in (-1, 1): mb.push(Mx((cx, 0, z))); plank_wall(mb, -.95, .95, 0, 1.75, s * .72, 'cream', .2, .045, .0, holes=((-.65, .55, .9, 1.45),)); window(mb, -.05, s * .75, 1.17, 1.1, .5, False, 2, 1, 'red', None, s); mb.pop()
    for s in (-1, 1): mb.push(Mx((cx + s * .95, 0, z), (0, 0, s * math.pi / 2))); plank_wall(mb, -.72, .72, 0, 1.75, 0, 'cream', .2, .045, holes=((-.5, .5, .9, 1.45),) if s > 0 else ((-.3, .35, 0, 1.6),)); (window(mb, 0, -.03, 1.17, .95, .5, False, 2, 1, 'red') if s > 0 else None); mb.pop()
    mb.box((2.3, 1.75, .07), (cx, 0, z + 1.80), 'red', (0, .03, 0), tint=.5); mb.cyl(.09, .09, .75, (cx - .6, .3, z + 1.8), 8, 'rust'); 
    mb.tube([(1.45, 0, z - .1), (1.40, .03, z + 2.0), (1.32, .05, z + 3.9)], [.075, .065, .045], 7, 'wood'); mb.tube([(1.42, 0, z + .75), (2.9, -.75, z + 1.9)], [.05, .035], 6, 'wood')
    mb.tube(curve([(1.33, .05, z + 3.8), (2.35, .0, z + 1.75), (3.3, 0, z + .42)], .4), .010, 3, 'rope', False); mb.tube(curve([(1.33, .05, z + 3.8), (.1, .1, z + 2.4), (cx - .9, .1, z + 1.85)], .4), .010, 3, 'rope', False); mb.tube(curve([(1.33, .05, z + 3.8), (2.1, -.4, z + 2.4), (2.9, -.75, z + 1.9)], .4), .009, 3, 'rope', False)
    drum(mb, -2.4, .45, z, 'blue'); crate(mb, -2.3, -.4, z, .5, .3); crate(mb, 2.0, .35, z, .38, .8); ring(mb, (cx + .1, -.80, z + .52), .25)
    for s in (-1, 1):
        for x in (-1.9, .4, 1.8): mb.tube([(x + .16 * math.cos(a), s * (W * .47 - .06 * abs(x)), D * .56 + .16 * math.sin(a)) for a in np.linspace(0, TAU, 10)], .06, 6, 'char', False)

def fishing_hut(mb, roof):
    L, W, H = 2.1, 1.9, 1.95
    for s in (-1, 1): mb.tube([(-L / 2 - .45, s * .7, .20), (-L / 2 - .2, s * .7, .06), (L / 2 + .2, s * .7, .06), (L / 2 + .45, s * .7, .20)], .065, 6, 'wood')
    z = .14
    plank_wall(mb, -L / 2, L / 2, z, z + H, -W / 2, 'red', .2, .045, holes=((-.8, 0, z, z + 1.75), (.3, .85, z + .85, z + 1.4))); plank_wall(mb, -L / 2, L / 2, z, z + H - .3, W / 2, 'red', .2, .045)
    for s in (-1, 1): mb.push(Mx((s * L / 2, 0, 0), (0, 0, math.pi / 2))); plank_wall(mb, -W / 2, W / 2, z, lambda x: z + H - .15 - x * .16, 0, 'red', .2, .045, holes=((-.35, .35, z + .85, z + 1.4),)); mb.pop(); mb.push(Mx((s * L / 2, 0, 0), (0, 0, s * math.pi / 2))); window(mb, 0, -.03, z + 1.12, .6, .5, True, 2, 1, 'cream'); mb.pop()
    window(mb, .57, -W / 2 - .02, z + 1.12, .5, .5, True, 2, 1, 'cream'); door(mb, -.4, -W / 2 - .01, z, .72, 1.68, 'cream')
    v = A((0, W + .55, -.40)); n = np.linalg.norm(v); tin(roof, (-L / 2 - .25, -W / 2 - .3, z + H + .14), (1, 0, 0), v / n, L + .5, n, 'metal', .8)
    mb.cyl(.065, .065, .95, (.6, .35, z + H - .25), 8, 'rust'); mb.cyl(.13, .03, .12, (.6, .35, z + H + .74), 8, 'rust')
    icicles(mb, (-L / 2, -W / 2 - .3, z + H + .08), (L / 2, -W / 2 - .3, z + H + .08), 5, .22)
    return dict(stove=(.6, .35, z + H + .9), lamp=(.57, -W / 2 - .45, z + 1.1))

def ice_hole(mb):
    mb.cyl(.30, .30, .02, (0, 0, .012), 18, 'char', tint=0); 
    for i in range(26): a = U(0, TAU); r = U(.33, .62); mb.push(Mx((r * math.cos(a), r * math.sin(a), .04), (U(-1, 1), U(-1, 1), 0))); mb.box((U(.06, .16),) * 3, (0, 0, 0), 'icicle', j=.02); mb.pop()
    mb.cyl(.17, .17, .38, (.95, .35, .02), 10, 'wood'); mb.tube([(.75, .3, .35), (.35, .12, .75), (-.02, .0, .95)], [.018, .012, .006], 5, 'rope'); mb.tube([(-.02, 0, .95), (0, 0, .02)], .004, 3, 'rope', False)
    mb.cyl(.15, .18, .30, (1.05, -.45, .02), 10, 'metal'); [mb.box((.30, .07, .05), (-.75 + U(-.1, .1), -.2 + i * .13, .05), 'metal', (0, 0, U(-.3, .3)), tint=.9) for i in range(4)]
    mb.tube([(-.6, .7, .02), (-.55, .72, .7), (-.6, .7, 1.35)], [.02, .016, .02], 5, 'metal'); mb.tube([(-.6, .7, 1.35), (-.35, .7, 1.35)], .018, 5, 'wood')

def sled(mb):
    """hauling sled: long upturned runners, a push bar at the back, a lashed load"""
    for s in (-1, 1):
        y = s * .29; mb.tube(curve([(-1.25, y, .035), (-.4, y, .03), (.55, y, .03), (.95, y, .07), (1.20, y, .24), (1.24, y, .46), (1.10, y, .58)], .09), .032, 7, 'rope', True, .75)
        for x in (-.85, -.25, .35, .80): mb.tube([(x, y, .04), (x, y * .93, .31)], .024, 6, 'wood', True, .6)
        mb.tube([(-.95, y * .93, .30), (.98, y * .93, .30), (1.12, y, .56)], .026, 6, 'wood', True, .7)
        mb.tube(curve([(-.55, y * .95, .31), (-1.0, y, .66), (-1.28, y * .9, 1.0)], .12), .026, 6, 'rope', True, .6); mb.tube([(-1.05, y, .04), (-1.02, y, .68)], .020, 6, 'wood', True, .5)
    mb.tube(curve([(-1.28, -.26, 1.0), (-1.36, 0, 1.04), (-1.28, .26, 1.0)], .1), .030, 7, 'rope', True, .5); mb.tube([(1.10, -.29, .58), (1.10, .29, .58)], .026, 6, 'wood')
    for x in np.linspace(-.9, .9, 10): mb.box((.12, .56, .025), (x, 0, .335), 'wood')
    mb.push(Mx((-.30, 0, .35))); V = [(x * (.52 - .10 * (z > .2)), y * (.25 - .06 * (z > .2)), z) for z in (0, .16, .34) for x, y in ((-1, -1), (0, -1.1), (1, -.9), (1.08, 0), (1, 1), (0, 1.12), (-1, 1), (-1.05, 0))]
    mb.add(V, [(j * 8 + i, j * 8 + (i + 1) % 8, (j + 1) * 8 + (i + 1) % 8, (j + 1) * 8 + i) for j in (0, 1) for i in range(8)] + [tuple(16 + i for i in range(8))], 'cloth', .35)
    for x in (-.34, .02, .36): mb.tube([(x, -.29, 0), (x, -.27, .18), (x, -.20, .355), (x, .20, .355), (x, .27, .18), (x, .29, 0)], .013, 4, 'rope', False, .9)
    mb.tube([(-.42, .02, .45), (.38, -.02, .45)], .105, 10, 'red', True, .7); [mb.tube([(x + .001 * k, .01 + .112 * math.cos(k * TAU / 10), .45 + .112 * math.sin(k * TAU / 10)) for k in range(11)], .012, 4, 'char', False) for x in (-.25, .20)]; mb.pop()
    crate(mb, .58, 0, .35, .33, .1); mb.tube([(-.75, .31, .42), (.45, .33, .46)], .018, 6, 'rope'); mb.box((.24, .02, .22), (.55, .33, .46), 'metal', tint=.9)
    mb.tube(curve([(1.22, .27, .42), (1.7, .16, .10), (2.3, .3, .05), (1.8, -.1, .06), (1.22, -.27, .42)], .15), .013, 4, 'rope', False)

def ruin(mb):
    """a cabin that burned: low charred walls, fallen beams, the chimney still up"""
    L, W, r = 5., 3.9, .14; h = r * 1.8
    for o, d, ln, f in (((-L / 2, -W / 2), (1, 0), L, lambda t: 3 - 2.6 * t), ((-L / 2, W / 2), (1, 0), L, lambda t: 6.5 - 3 * abs(t - .3)), ((-L / 2, -W / 2), (0, 1), W, lambda t: 3 + 4 * t), ((L / 2, -W / 2), (0, 1), W, lambda t: 1.2 + 4 * t)):
        for i in range(8):
            z = -.05 + r + i * h + (0 if d[0] else h / 2); T = [t for t in np.linspace(0, 1, 30) if f(t) > i]
            if len(T) < 3: continue
            a, b = min(T) * ln, max(T) * ln; a -= .25 * (min(T) < .01); b += .25 * (max(T) > .99)
            mb.log((o[0] + d[0] * a, o[1] + d[1] * a, z), (o[0] + d[0] * b, o[1] + d[1] * b, z), r * U(.85, 1.02), 8, 'char' if i > 0 or random.random() < .5 else 'log', 'char')
    stones(mb, L / 2 - .2, .75, -.3, 4.7, 1.3, 1.15, 9, .26, taper=.42); mb.box((.35, .55, .55), (L / 2 - .82, .75, .45), 'char', tint=0)
    for a, b in (((-2.2, 1.9, 1.75), (1.4, -1.6, .15)), ((-1.0, 2.0, 1.9), (2.0, -1.3, .25)), ((-2.4, -.3, 1.3), (.4, 1.7, .5)), ((-.2, 1.9, 1.7), (.9, -2.9, .1)), ((-2.3, 1.2, .3), (1.2, .4, .35))): mb.log(a, b, U(.07, .10), 7, 'char', 'char')
    for i in range(16): mb.push(Mx((U(-2, 1.8), U(-1.5, 1.5), U(.1, .3)), (U(-.4, .4), U(-.4, .4), U(0, TAU)))); mb.box((U(.5, 1.4), .15, .04), (0, 0, 0), 'char'); mb.pop()
    mb.push(Mx((-1.35, -.55, .28), (0, 0, .3))); [mb.box((.05, .05, 1.0 if x < 0 else .6), (x, y, .3), 'metal', tint=.7) for x in (-.95, .95) for y in (-.4, .4)]; mb.box((1.9, .8, .04), (0, 0, .28), 'rust')
    for x in np.linspace(-.38, .38, 5): mb.box((.02, .02, .55), (-.95, x, .5), 'metal')
    mb.pop()

def camp(mb):
    for i in range(11): a = i * TAU / 11; V, F, T = cut_rock((U(.26, .36), U(.24, .32), .26), i + 50, 8, .012); mb.add(V, F, 'stone', T, M=Mx((.48 * math.cos(a), .48 * math.sin(a), .06), (0, 0, a)))
    for i in range(6): a = i * TAU / 6 + .3; mb.tube([(.34 * math.cos(a), .34 * math.sin(a), .06), (.03 * math.cos(a), .03 * math.sin(a), .36)], [.045, .035], 6, 'char')
    for i in range(9): a = U(0, TAU); q = U(0, .17); h = U(.25, .62) * (1 - q * 2.5); w = U(.06, .10); b = A((q * math.cos(a), q * math.sin(a), .12)); mb.add([b + [w, 0, 0], b + [0, w, 0], b + [-w, 0, 0], b + [0, -w, 0], b + [U(-.05, .05), U(-.05, .05), h]], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], 'fire', U(.2, 1))
    for a, l in ((-.7, 1.6), (.85, 1.4)): c = A((1.35 * math.cos(a), 1.35 * math.sin(a))); d = A((-math.sin(a), math.cos(a))) * l / 2; mb.log((*(c - d), .17), (*(c + d), .17), .17, 9, 'bark')
    for x in (-.55, .55): mb.tube([(x, 0, -.05), (x * 1.02, .02, 1.0)], .025, 5, 'wood')
    mb.tube([(-.65, 0, .98), (.65, 0, 1.0)], .02, 5, 'wood'); mb.tube([(0, 0, .98), (0, 0, .74)], .006, 3, 'metal'); mb.cyl(.12, .14, .17, (0, 0, .56), 10, 'metal')

def leanto(mb):
    """tarp shelter with a bedroll"""
    for x in (-1.15, 1.15): mb.tube([(x, -.75, -.1), (x * .98, -.72, 1.55)], .04, 6, 'bark')
    mb.tube([(-1.4, -.72, 1.5), (1.4, -.72, 1.52)], .035, 6, 'bark'); n = 10; m = 7; V = []
    for j in range(m + 1):
        for i in range(n + 1): u = i / n; v = j / m; V.append((-1.3 + 2.6 * u, -.80 + 2.0 * v, 1.56 - 1.5 * v - .16 * math.sin(math.pi * u) * math.sin(math.pi * v) - .05 * math.sin(u * 9 + v * 3)))
    F = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]; mb.add(V, F, 'cloth', .55); mb.add(A(V) - [0, 0, .015], [f[::-1] for f in F], 'cloth', .1)
    mb.box((1.9, .7, .10), (0, .05, .12), 'green', j=.03, tint=.5); mb.cyl(.13, .13, .62, (-.85, .36, .28), 9, 'red', (math.pi / 2, 0, 0)); mb.push(Mx((1.0, -.35, .08), (0, .1, .4))); mb.box((.38, .28, .52), (0, 0, .26), 'cloth', j=.04, tint=.0); mb.box((.30, .10, .24), (0, -.18, .2), 'cloth', tint=.2); mb.pop()

def clothesline(mb, L=4.2):
    for x in (0, L): mb.log((x, 0, -.5), (x, 0, 1.9), .06, 7); mb.box((.08, .7, .07), (x, 0, 1.82), 'greywood')
    line = lambda x: 1.80 - .22 * math.sin(math.pi * x / L)
    for y in (-.28, .28): mb.tube([(x, y, line(x)) for x in np.linspace(0, L, 9)], .008, 3, 'rope', False)
    def cloth(x0, w, h, y, mats):
        n, m = 8, 8; V = [(x0 + w * i / n + .02 * j / m, y + .05 * math.sin(i * 1.3 + j * .5) * j / m + .10 * (j / m) ** 2, line(x0 + w * i / n) - h * j / m) for j in range(m + 1) for i in range(n + 1)]
        for j in range(m):
            for i in range(n): f = (j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i); a = mats(i, j); P = [V[k] for k in f]; mb.add(P, [(0, 1, 2, 3)], a[0], a[1]); mb.add(A(P) + [0, .012, 0], [(3, 2, 1, 0)], a[0], a[1])
    cloth(.45, 1.5, 1.15, -.28, lambda i, j: ('char', .9) if i % 3 == 1 and j % 3 == 1 else (('red', .15) if i % 3 == 1 or j % 3 == 1 else ('red', .85)))
    cloth(2.4, .7, .8, -.28, lambda i, j: ('cream', .6)); cloth(1.5, .9, .7, .28, lambda i, j: ('blue', .6))

def bridge(mb, L, sag=.35, w=1.15):
    """plank footbridge on cables, along +y from the origin; two boards gone"""
    z = lambda y: -sag * math.sin(math.pi * y / L); y = 0; i = 0
    while y < L:
        k = .19
        if i not in (11, 12, 23): mb.box((w * U(.95, 1.06), k * .82, .05), (U(-.03, .03), y + k / 2, z(y)), 'greywood', (U(-.03, .03) - sag * math.pi / L * math.cos(math.pi * y / L), U(-.04, .04), U(-.04, .04)))
        y += k; i += 1
    for s in (-1, 1):
        x = s * w * .56
        for q, r in ((-.04, .022), (.95, .020)): mb.tube([(x, t, z(t) + q) for t in np.linspace(0, L, 16)], r, 5, 'rope', False)
        for t in np.linspace(.5, L - .5, 11): mb.tube([(x, t, z(t)), (x, t + .1, z(t) + .95)], .010, 3, 'rope', False)
        for t in (-.05, L + .05): mb.log((x, t, -1.6), (x + s * .04, t, 1.35), .11, 8)

def steps(mb, P, w=1.3, mat='greywood', rail=True):
    """log-edged steps along a path of points"""
    P = curve(P, .05); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = int(d[-1] / .42); posts = []
    for i in range(n + 1):
        t = d[-1] * i / n; p = A([np.interp(t, d, P[:, k]) for k in range(3)]); q = A([np.interp(min(t + .1, d[-1]), d, P[:, k]) for k in range(3)]) - A([np.interp(max(t - .1, 0), d, P[:, k]) for k in range(3)])
        a = math.atan2(q[1], q[0]); mb.push(Mx(p, (0, 0, a))); mb.box((.40, w, .08), (0, U(-.03, .03), 0), mat, (0, 0, U(-.04, .04))); mb.log((-.20, -w / 2 - .06, -.09), (-.20, w / 2 + .06, -.09), .085, 7)
        if rail and i % 3 == 0:
            for s in (-1, 1): mb.log((0, s * (w / 2 + .12), -.5), (0, s * (w / 2 + .12), .95), .05, 6); posts.append((s, A(p) + [-math.sin(a) * s * (w / 2 + .12), math.cos(a) * s * (w / 2 + .12), .85]))
        mb.pop()
    for s in (-1, 1):
        Q = [p for k, p in posts if k == s]
        for a, b in zip(Q, Q[1:]): mb.tube([a, (a + b) / 2 - [0, 0, .10], b], .018, 5, 'rope', False)

def pole(mb, H=7.5):
    mb.tube([(0, 0, -.6), (.03, 0, H / 2), (0, 0, H)], [.15, .125, .10], 9, 'deadbark', True, .3); mb.box((1.9, .10, .12), (0, -.1, H - .45), 'wood'); mb.box((.07, .05, 1.), (.38, -.1, H - .85), 'wood', (0, .8, 0)); mb.box((.07, .05, 1.), (-.38, -.1, H - .85), 'wood', (0, -.8, 0))
    for x in (-.85, -.3, .3, .85): mb.cyl(.045, .06, .14, (x, -.1, H - .38), 7, 'icicle')
    mb.cyl(.2, .2, .6, (.0, -.32, H - 1.7), 10, 'metal')

def fence(mb, P, z):
    P = curve([(*p, 0) for p in P], .1)[::14]; prev = None
    for i, p in enumerate(P):
        g = z(p[0], p[1]); h = U(.75, 1.0); t = A((p[0] + U(-.08, .08), p[1] + U(-.08, .08), g + h)); mb.log((p[0], p[1], g - .5), t, .055, 6, 'deadbark')
        if prev is not None and i % 6 != 4:
            for q in (.28, .62): mb.log(prev + [0, 0, -q + U(-.05, .05)], t + [0, 0, -q + U(-.05, .05)], .034, 6, 'deadbark')
        prev = t
def drying_rack(mb):
    for x in (-.9, .9):
        for s in (-1, 1): mb.log((x, s * .5, -.2), (x, -s * .06, 1.7), .04, 6, 'deadbark')
    mb.log((-1.15, 0, 1.55), (1.15, 0, 1.6), .04, 6, 'deadbark')
    for i in range(8):
        x = -.75 + i * .21; mb.tube([(x, 0, 1.55), (x, 0, 1.42)], .006, 3, 'rope', False); V = [(x, -.02, 1.42), (x - .06, 0, 1.25), (x, .02, 1.42), (x + .06, 0, 1.25), (x, 0, 1.0), (x - .05, 0, .92), (x + .05, 0, .92)]; mb.add(V, [(0, 1, 4), (0, 4, 3), (4, 5, 6), (4, 1, 0), (3, 4, 0), (6, 5, 4)], 'metal', .9)
def crow(mb, fly=True, span=1.):
    mb.tube([(-.28, 0, 0), (-.12, 0, .0), (.05, 0, .02), (.17, 0, .05), (.26, 0, .04)], [.015, .05, .065, .045, .008], 6, 'crow')
    mb.add([(-.2, .03, 0), (-.2, -.03, 0), (-.42, -.07, 0), (-.42, .07, 0)], [(0, 1, 2, 3), (3, 2, 1, 0)], 'crow', .3)
    for s in (-1, 1):
        if fly: V = [(.10, s * .04, .03), (-.10, s * .04, .03), (.14, s * .30, .17), (-.10, s * .30, .15), (-.02, s * .60, .10), (-.12, s * .56, .09), (-.18, s * .48, .10)]; F = [(0, 1, 3, 2), (2, 3, 6, 5), (2, 5, 4)]; mb.add(V, F + [f[::-1] for f in F], 'crow', .5)
        else: mb.add([(.08, s * .06, .04), (-.24, s * .05, .0), (-.10, s * .075, -.03)], [(0, 1, 2), (2, 1, 0)], 'crow', .6); mb.box((.012, .012, .10), (.0, s * .03, -.09), 'crow')
def wolf(mb):
    """standing, head low and turned; about 1.4 m nose to rump, facing +x"""
    T = lambda P, R_, n=9, m='fur', t=.3: mb.tube(P, R_, n, m, True, t)
    T([(-.62, 0, .66), (-.50, 0, .70), (-.25, 0, .70), (.05, 0, .68), (.30, 0, .69), (.48, 0, .73)], [.07, .135, .125, .145, .18, .13], 10)
    T([(.36, 0, .76), (.56, .02, .80), (.72, .05, .80)], [.165, .14, .10], 9, t=.45); T([(.66, .04, .82), (.80, .07, .79), (.90, .09, .75), (1.04, .12, .72)], [.095, .105, .070, .038], 8, t=.5)
    mb.tube([(1.02, .115, .735), (1.06, .125, .73)], [.024, .018], 6, 'char')
    for s_ in (-1, 1): mb.add([(.74, .06 + s_ * .035, .86), (.82, .07 + s_ * .08, .86), (.76, .07 + s_ * .085, .85), (.76, .065 + s_ * .07, 1.0)], [(0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 1)], 'fur', .1); mb.add([(.70 + .3 * k, .05 + s_ * (.05 + .01 * k), .72 - .10 * k) for k in (0, .5, 1)], [(0, 1, 2), (2, 1, 0)], 'fur', .9)
    for x, y, f in ((.34, .09, .05), (.30, -.09, -.10)): T([(x, y, .62), (x + .02 + f * .3, y, .40), (x + f, y, .20), (x + f, y, .03)], [.075, .048, .032, .034], 7, t=.55); T([(x + f, y, .03), (x + f + .08, y, .02)], [.035, .028], 6, t=.6)
    for x, y, f in ((-.48, .10, -.08), (-.42, -.10, .12)): T([(x, y, .66), (x + .08 + f * .3, y, .46), (x - .06 + f, y, .27), (x + f, y, .03)], [.105, .066, .034, .032], 7, t=.5); T([(x + f, y, .03), (x + f + .08, y, .02)], [.034, .028], 6, t=.6)
    T([(-.60, 0, .70), (-.74, .02, .58), (-.84, .03, .42), (-.86, .04, .26)], [.05, .068, .070, .015], 7, t=.15)
def signpost(mb):
    mb.log((0, 0, -.5), (.05, 0, 2.0), .06, 7, 'deadbark')
    for z, a, l in ((1.75, .3, .9), (1.45, -.5, .75)): mb.push(Mx((.04, -.05, z), (0, U(-.06, .06), a))); mb.box((l, .04, .2), (l * .3, 0, 0), 'greywood'); mb.add([(l * .8, -.02, .10), (l * .8, -.02, -.10), (l * .97, -.02, 0), (l * .8, .02, .10), (l * .8, .02, -.10), (l * .97, .02, 0)], [(0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (2, 1, 4, 5)], 'greywood', .5); mb.pop()
