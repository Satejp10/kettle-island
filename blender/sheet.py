"""side by side picture of the looks"""
import sys
from PIL import Image, ImageDraw, ImageFont
import glob, os
names = [('first_light', '1  First light'), ('storm', '2  Storm coming in'), ('aurora', '3  Aurora night')]
d = sys.argv[1]; ims = [Image.open(f'{d}/look_{k}.png').convert('RGB') for k, _ in names]
W = 1200; H = int(W * 9 / 16); g = 18; top = 74; o = Image.new('RGB', (W * 3 + g * 4, H + top + g), (18, 22, 28)); dr = ImageDraw.Draw(o)
f = [p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf') if os.path.exists(p)]
font = ImageFont.truetype(f[0], 36) if f else ImageFont.load_default(36)
for i, (im, (_, t)) in enumerate(zip(ims, names)): x = g + i * (W + g); o.paste(im.resize((W, H), Image.LANCZOS), (x, top)); dr.text((x + 4, 18), t, fill=(232, 236, 240), font=font)
o.save(f'{d}/looks side by side.jpg', quality=92); print(o.size)
