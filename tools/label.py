from PIL import Image, ImageDraw, ImageFont
im = Image.open('out/roll.png').convert('RGBA'); W, H = im.size
f = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 30)
t = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(t)
d.text((W * .2, H / 2 - 6), 'TRACING PAPER   90 g/m²   33 cm × 20 m', font=f, fill=(60, 54, 46, 150), anchor='lm')
im.alpha_composite(t); im.save('out/roll.png')
