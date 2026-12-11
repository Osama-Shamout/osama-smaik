# Osama Smaik — Architecture Portfolio (3D book)

Page-curl book (StPageFlip, patched for easier drags on phones): paper bends with the mouse or finger, slow magazine-style turns, hard covers, page-block edges. GSAP for motion.

Theme from the book itself: dark walnut desk (ambientCG Wood051), leather drafting mat (Leather030) with an ivory cm grid and ruler numbers, boards in dark linen bookcloth (Fabric030), sepia accents; SVG drafting tools. All textures CC0 from ambientCG, 2K, baked with their normal maps and graded to the book's palette.

Pages: `pages/{lo,md,hi}` for the book, `pages/uhd` (300 dpi, 3400 px) for 4K screens and the zoom view.
Pages: PDF rendered to WebP in 4 sizes (`pages/xs` 256, `lo` 560, `md` 1100, `hi` 1600), streamed around the open spread.
Sound: page turns from Pixabay (Pixabay Content License), see `sound/CREDITS.txt`. Decoded on load, one sound per turn matched to its length, 25% volume.

Rebuild pages: `pdftoppm -r 190 -png portfolio.pdf src-render/p`, `tools/make_thankyou.py`, then split spreads into halves.

Live: https://osama-smaik.web.app (Firebase Hosting, project osama-smaik). Deploy: `npx -y firebase-tools@latest deploy --only hosting --project osama-smaik`. Mirror: GitHub Pages.

Drafting tools: real 3D models rendered in Blender Cycles (`tools/tools3d_scene.py`, prints from `tools/prints.py`), lit by the Poly Haven HDRI studio_small_09 (CC0), shadows baked; images in `tex/tools/`.
