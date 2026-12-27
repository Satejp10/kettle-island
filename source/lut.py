"""The exact colour rendering of the pictures (AgX, medium high contrast), stored as a small table."""
from paths import work
import bpy
import numpy as np
from PIL import Image

N, LO, HI = 40, -10.0, 5.5                             # log2 brightness from LO to HI
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = 0.0
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_depth = '16'
v = 2.0 ** (LO + (HI - LO) * np.arange(N) / (N - 1))
v[0] = 0.0
b, g_, r = np.meshgrid(v, v, v, indexing='ij')         # r runs fastest
px = np.stack([r, g_, b, np.ones_like(r)], -1).reshape(N * N, N, 4)
im = bpy.data.images.new('t', N, N * N, float_buffer=True, is_data=False)
im.colorspace_settings.name = 'Linear Rec.709'
im.pixels.foreach_set(px[::1].astype(np.float32).ravel())
im.update()
im.save_render(work('lut.png'), scene=sc)
a = np.array(Image.open(work('lut.png')))
print(a.shape, a.dtype)
a = a[::-1]                                            # Blender stores rows from the bottom
if a.dtype == np.uint16:
    a = (a / 257).round().astype(np.uint8)
a = a[..., :3]
print('white', a.reshape(N, N, N, 3)[N - 1, N - 1, N - 1], 'mid grey', a.reshape(N, N, N, 3)[[int(round((np.log2(0.18) - LO) / (HI - LO) * (N - 1)))] * 1, [int(round((np.log2(0.18) - LO) / (HI - LO) * (N - 1)))] * 1, [int(round((np.log2(0.18) - LO) / (HI - LO) * (N - 1)))] * 1])
Image.fromarray(a, 'RGB').save(work('tones.png'))
import os
print(os.path.getsize(work('tones.png')))
