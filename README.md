# Osama Smaik — Architecture Portfolio (3D book)

Page-curl book (StPageFlip, patched for easier drags on phones): paper bends with the mouse or finger, slow magazine-style turns, hard covers, page-block edges. GSAP for motion.

Architect desk: smooth concrete table, black leather desk pad and linen boards (ambientCG, CC0), and SVG drafting tools (scale ruler, set square, mechanical pencil, tracing roll), see `tex/`.
Pages: PDF rendered to WebP in 4 sizes (`pages/xs` 256, `lo` 560, `md` 1100, `hi` 1600), streamed around the open spread.
Sound: recorded page turns from Mixkit (Mixkit Sound Effects Free License), see `sound/CREDITS.txt`. Played at 50% volume.

Rebuild pages: `pdftoppm -r 190 -png portfolio.pdf src-render/p`, `tools/make_thankyou.py`, then split spreads into halves.

Live: https://osama-smaik.web.app (Firebase Hosting, project osama-smaik). Deploy: `npx -y firebase-tools@latest deploy --only hosting --project osama-smaik`. Mirror: GitHub Pages.
