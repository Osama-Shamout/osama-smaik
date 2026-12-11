# printed artwork for the tools (ink layers), drawn at high resolution
from PIL import Image, ImageDraw, ImageFont
F = "C:/Users/osama/AppData/Local/Microsoft/Windows/Fonts/"
import os
def font(sz):
    for f in [F + "IBMPlexMono-Regular.ttf", "C:/Windows/Fonts/consola.ttf"]:
        if os.path.exists(f): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()
# ruler faces: 30 cm, 4096 x 400 px, ink on transparent
def ruler(name, label, div, ink=(38, 40, 40, 255), red=(150, 52, 40, 255)):
    W, H = 4096, 420; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x0, x1 = 90, W - 90
    n = 300
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        if i % div == 0: h, w = 120, 5
        elif i % (div // 2 if div > 1 else 1) == 0: h, w = 80, 4
        else: h, w = 48, 3
        d.rectangle([x - w / 2, 0, x + w / 2, h], fill=ink)
        if i % (div * 2) == 0:
            t = str(i // div); d.text((x, 175), t, font=font(68), fill=ink, anchor='mm')
    d.text((x1 - 10, 300), label, font=font(64), fill=red, anchor='rm')
    d.text((x0 + 10, 300), "ARCHITECT'S SCALE  ·  m", font=font(44), fill=ink, anchor='lm')
    im.save(name)
ruler('ruler_a.png', '1:100', 10)
ruler('ruler_b.png', '1:50', 10)
# set square print: mm scale along both legs (bottom and left edges), white ink
W = 2048; im = Image.new('RGBA', (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
ink = (250, 250, 250, 235)
for i in range(0, 201):
    t = 60 + (W - 360) * i / 200
    h = 70 if i % 10 == 0 else 42 if i % 5 == 0 else 26
    d.rectangle([t - 2, W - 14 - h, t + 2, W - 14], fill=ink)          # bottom leg
    d.rectangle([14, W - t - 2, 14 + h, W - t + 2], fill=ink)          # left leg
    if i % 20 == 0 and i:
        d.text((t, W - 125), str(i // 10), font=font(40), fill=ink, anchor='mm')
        d.text((125, W - t), str(i // 10), font=font(40), fill=ink, anchor='mm')
d.text((1430, W - 250), "45°  ·  cm", font=font(48), fill=ink, anchor='lm')
im.save('square.png')
# tracing roll label band
W, H = 4096, 1024; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.text((900, 512), "TRACING PAPER   90 g/m²   33 cm × 20 m", font=font(110), fill=(70, 64, 55, 200), anchor='lm')
im.save('roll.png')
# roll end: spiral layers
S = 1024; im = Image.new('RGB', (S, S), (236, 232, 220)); d = ImageDraw.Draw(im)
import math
for r in range(int(S * .19), int(S * .5), 5):
    g = 215 + (r * 37) % 23
    d.ellipse([S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r], outline=(g, g - 4, g - 14), width=2)
im.save('roll_end.png')
print('prints ok')
