"""lay a re-rendered part of the frame back into a finished picture, with a soft edge.  patch.py picture.png part.png x0 y0 [edges that touch the frame: LRTB]"""
import sys
import numpy as np
from PIL import Image
pic, part, x0, y0 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]); at = sys.argv[5] if len(sys.argv) > 5 else ''
A = Image.open(pic).convert('RGB'); B = Image.open(part).convert('RGB'); a = np.asarray(A).astype(float); b = np.asarray(B).astype(float); h, w = b.shape[:2]; X = round(x0 * A.width); Y = round(y0 * A.height)
if X + w > A.width: X = A.width - w
if Y + h > A.height: Y = A.height - h
f = 28; x = np.arange(w); y = np.arange(h); mx = np.ones(w); my = np.ones(h)
if 'L' not in at: mx = np.minimum(mx, x / f)
if 'R' not in at: mx = np.minimum(mx, (w - 1 - x) / f)
if 'T' not in at: my = np.minimum(my, y / f)
if 'B' not in at: my = np.minimum(my, (h - 1 - y) / f)
m = np.clip(np.outer(my, mx), 0, 1)[..., None]; old = a[Y:Y + h, X:X + w]; rim = (m[..., 0] < .9); print('seam difference', round(float(np.abs(old - b)[rim].mean()), 2), 'of 255')
a[Y:Y + h, X:X + w] = old * (1 - m) + b * m; Image.fromarray(a.round().astype(np.uint8)).save(pic, optimize=False)
