"""Things that move by themselves: crows, the wolf, and the small figure that shows where you are from above."""
import sys, math, random, pickle
from paths import work
import numpy as np, houses, rays
from lib import MB, TAU
from mesh import from_mb, split
A = np.array
def walker(mb):
    """1.75 m tall, facing +y, in a hooded coat with a pack"""
    for s in (-1, 1):
        mb.tube([(s * .10, 0, .86), (s * .115, .01, .46), (s * .12, -.01, .10)], [.098, .078, .068], 8, 'char', True, .5); mb.tube([(s * .12, -.09, .06), (s * .125, .06, .06), (s * .13, .19, .05)], [.062, .066, .045], 7, 'bark', True, .7)
        mb.tube([(s * .20, .0, 1.40), (s * .285, -.02, 1.15), (s * .30, .07, .90)], [.075, .070, .055], 7, 'rust', True, .75); mb.tube([(s * .30, .07, .90), (s * .305, .10, .80)], [.050, .045], 6, 'char', True, .9)
    mb.tube([(0, 0, .66), (0, 0, .78), (0, 0, 1.05), (0, -.01, 1.32), (0, -.01, 1.46), (0, .0, 1.52)], [.205, .215, .195, .205, .165, .10], 12, 'rust', True, .55, squash=.78)
    mb.tube([(0, 0, .74), (0, 0, .80)], [.222, .220], 12, 'cloth', False, .3, squash=.78)
    mb.tube([(0, -.02, 1.47), (0, -.03, 1.56), (0, -.03, 1.66), (0, -.03, 1.74), (0, -.04, 1.78)], [.10, .135, .142, .105, .02], 10, 'rust', True, .8)
    mb.tube([(.092 * math.cos(a), .098 + .012 * math.sin(a), 1.625 + .10 * math.sin(a)) for a in np.linspace(0, TAU, 13)], .032, 6, 'fur', False, .95); mb.tube([(0, .05, 1.62), (0, .112, 1.62)], [.085, .06], 8, 'cloth', True, .8)
    mb.box((.30, .17, .44), (0, -.25, 1.20), 'green', (.06, 0, 0), .01, .55); mb.tube([(-.21, -.25, 1.46), (.21, -.25, 1.46)], [.07, .07], 8, 'cloth', True, .4)
def crow(mb): houses.crow(mb, True)
def make():
    out = {}
    for k, f in (('crow', crow), ('wolf', houses.wolf), ('walker', walker)):
        random.seed(44); np.random.seed(44); mb = MB(); f(mb); d = split(from_mb(mb), .32 if k == 'crow' else 9.); p, t = d['p'], d['t']; F = 30
        rays.setup(np.concatenate([p, A([[-F, -F, 0], [F, -F, 0], [F, F, 0], [-F, F, 0]], np.float32)]), np.concatenate([t, A([[0, 1, 2], [0, 2, 3]]) + len(p)])); n = d['n'].astype(float); X, Y = rays.basis(n); rot = np.random.default_rng(1).random((len(p), 2)); s = np.zeros(len(p))
        for j in range(48): q, tf, _ = rays.hit(p + n * .01, rays.cosdirs(n, X, Y, j, 48, rot)); s += (q < 0) | (q >= len(t)) | (tf > 1)
        out[k] = (d, np.ones(len(p)) if k == 'crow' else np.clip(s / 48, 0, 1)); print(k, len(t), len(p))
    return out
if __name__ == '__main__': pickle.dump(make(), open(work('beasts.pkl'), 'wb'), 4)
