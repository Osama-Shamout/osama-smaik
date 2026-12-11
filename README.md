# Osama Smaik — Architecture Portfolio (flipbook)

Static flipbook: StPageFlip (page curl) + GSAP. Pages rendered from the PDF to WebP (`pages/hi` 1600px, `pages/lo` 560px).

Rebuild: `pdftoppm -r 190 -png portfolio.pdf src-render/p`, then `tools/make_thankyou.py`, then split spreads into halves.
