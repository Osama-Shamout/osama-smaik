# Osama Smaik — Architecture Portfolio (3D book)

Real 3D book in WebGL (three.js): bending paper leaves, lamp shadows, page-block thickness, drafting-mat desk. GSAP for motion.
Pages: PDF rendered to WebP in 4 sizes (`pages/xs` 256, `lo` 560, `md` 1100, `hi` 1600), streamed around the open spread.
Sound: recorded page turns from Kenney RPG Audio (CC0), see `sound/`.

Rebuild pages: `pdftoppm -r 190 -png portfolio.pdf src-render/p`, `tools/make_thankyou.py`, then split spreads into halves.
