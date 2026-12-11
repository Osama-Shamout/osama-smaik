"""Build the closing THANK YOU page at cover resolution.
Paper texture comes from the PDF cover (page 1); the ink splash comes from the
reference screenshot, normalised and multiplied onto clean paper; text is drawn crisp."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

cover_path, shot_path, out_path = sys.argv[1:4]
FONTS = "C:/Windows/Fonts/" if len(sys.argv) < 5 else sys.argv[4]

cover = Image.open(cover_path).convert("RGB")
W, H = cover.size
paper = np.asarray(cover).astype(np.float32)

# 1. clean paper = smooth base (quadratic fit over clean areas) + fibre detail
#    (high-pass of the cover) transplanted with feathered masks over the old
#    building sketch and title.
def blur(a, r):
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r))).astype(np.float32)

def feather(m, r=50):
    im = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))
    return (np.asarray(im).astype(np.float32) / 255)[..., None]

detail = paper - blur(paper, 20)
okm = np.ones((H, W), bool)
okm[int(0.10 * H):int(0.90 * H), :int(0.50 * W)] = False      # sketch
okm[int(0.42 * H):int(0.66 * H), int(0.52 * W):] = False      # title
ys, xs = np.mgrid[0:H:8, 0:W:8]
sel = okm[::8, ::8]
X = np.stack([np.ones_like(xs), xs / W, ys / H, (xs / W) ** 2, (ys / H) ** 2, xs * ys / W / H], -1)
base = np.zeros_like(paper)
yy, xx = np.mgrid[0:H, 0:W]
Xf = np.stack([np.ones_like(xx), xx / W, yy / H, (xx / W) ** 2, (yy / H) ** 2, xx * yy / W / H], -1).astype(np.float32)
for c in range(3):
    coef, *_ = np.linalg.lstsq(X[sel], paper[::8, ::8, c][sel], rcond=None)
    base[..., c] = Xf @ coef.astype(np.float32)
# title detail <- rows above
m = np.zeros((H, W)); m[int(0.40 * H):int(0.68 * H), int(0.50 * W):] = 1
src = np.roll(detail, int(0.30 * H), axis=0)
f = feather(m); detail = detail * (1 - f) + src * f
# sketch detail <- right half
m = np.zeros((H, W)); m[int(0.08 * H):int(0.92 * H), :int(0.52 * W)] = 1
ix = np.arange(W) + int(0.47 * W)
ix = np.where(ix >= W, 2 * (W - 1) - ix, ix)  # reflect, never wrap into the sketch
src = detail[:, ix]
f = feather(m); detail = detail * (1 - f) + src * f
clean = base + detail

# 2. ink splash from the screenshot (page area x 20..883, y 23..632)
shot = Image.open(shot_path).convert("RGB").crop((20, 23, 884, 633))
# remove the viewer's "<" arrow button (centre ~ (32, 305) in page px)
patch = shot.crop((4, 232, 64, 292))
pm = Image.new("L", patch.size, 0)
ImageDraw.Draw(pm).ellipse([6, 6, 54, 54], fill=255)
shot.paste(patch, (4, 276), pm.filter(ImageFilter.GaussianBlur(5)))
shot = shot.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2))
s = np.asarray(shot).astype(np.float32)
paper_col = np.median(s[int(0.1 * H):int(0.3 * H), int(0.55 * W):int(0.95 * W)].reshape(-1, 3), axis=0)
ratio = np.clip(s / paper_col, 0, 1)
# keep only the splash: left side, fade out to the right
mask = np.zeros((H, W), np.float32)
mask[:, :int(0.48 * W)] = 1
fade = np.linspace(1, 0, int(0.06 * W))
mask[:, int(0.42 * W):int(0.42 * W) + fade.size] = fade
mask[:, int(0.42 * W) + fade.size:] = 0
# drop the old small contact text in the bottom-left corner of the shot
mask[int(0.88 * H):, :int(0.25 * W)] = 0
ratio = 1 - (1 - ratio) * mask[..., None]
out = Image.fromarray(np.clip(clean * ratio, 0, 255).astype(np.uint8))

# 3. text, positioned like the reference
d = ImageDraw.Draw(out)
ink = (28, 28, 28)
title = ImageFont.truetype(FONTS + "Poppins-Regular.ttf", int(H * 0.072))
text = "THANK YOU"
track = int(H * 0.030)
widths = [d.textlength(c, font=title) for c in text]
total = sum(widths) + track * (len(text) - 1)
right_edge = int(0.952 * W)
x = right_edge - total
ty = int(0.505 * H)  # baseline-ish anchor
for c, w in zip(text, widths):
    d.text((x, ty), c, font=title, fill=ink, anchor="ls")
    x += w + track

name_f = ImageFont.truetype(FONTS + "Poppins-Light.ttf", int(H * 0.026))
name = "OSAMA SMAIK"
ntrack = int(H * 0.004)
nw = [d.textlength(c, font=name_f) for c in name]
ntotal = sum(nw) + ntrack * (len(name) - 1)
col = ratio[:, int(0.36 * W)].mean(1)
ly = int(np.argmin(col[int(0.5 * H):int(0.7 * H)]) + 0.5 * H)  # follow the ink horizon line
nx = right_edge - ntotal
d.line([(int(0.285 * W), ly), (nx - int(0.006 * W), ly)], fill=ink, width=max(2, H // 700))
for c, w in zip(name, nw):
    d.text((nx, ly + int(0.004 * H)), c, font=name_f, fill=ink, anchor="ls")
    nx += w + ntrack

# 4. contact block, bottom-left
sm = ImageFont.truetype(FONTS + "Poppins-Medium.ttf", int(H * 0.017))
cf = ImageFont.truetype(FONTS + "Poppins-Regular.ttf", int(H * 0.0155))
cx, cy = int(0.025 * W), int(0.835 * H)
d.text((cx, cy), "CONTACT", font=sm, fill=ink, anchor="ls")
lines = ["osamasmaik@gmail.com", "(+962) 78 091 0861", "Jordan . Amman"]
ic = int(H * 0.012)
lw = max(2, H // 800)
for i, ln in enumerate(lines):
    y = cy + int(H * 0.034) * (i + 1)
    ix, iy = cx + 2, y - ic
    if i == 0:  # envelope
        d.rectangle([ix, iy, ix + ic * 1.4, iy + ic], outline=ink, width=lw)
        d.line([(ix, iy), (ix + ic * 0.7, iy + ic * 0.6), (ix + ic * 1.4, iy)], fill=ink, width=lw)
    elif i == 1:  # phone in circle
        d.ellipse([ix, iy - 2, ix + ic * 1.2, iy + ic * 1.2 - 2], outline=ink, width=lw)
        d.arc([ix + ic * 0.25, iy + ic * 0.15, ix + ic * 0.95, iy + ic * 0.85], 100, 260, fill=ink, width=lw + 1)
    else:  # pin
        d.ellipse([ix + ic * 0.1, iy - 2, ix + ic * 1.0, iy + ic * 0.8], outline=ink, width=lw)
        d.polygon([(ix + ic * 0.25, iy + ic * 0.6), (ix + ic * 0.85, iy + ic * 0.6), (ix + ic * 0.55, iy + ic * 1.1)], fill=ink)
        d.line([(ix - 2, iy + ic * 1.15), (ix + ic * 1.2, iy + ic * 1.15)], fill=ink, width=lw)
    d.text((cx + int(ic * 2.1), y), ln, font=cf, fill=ink, anchor="ls")

out.save(out_path)
print("ok", out.size)
