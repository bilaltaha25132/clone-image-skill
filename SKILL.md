---
name: clone-image
description: Reverse-engineer a picture (screenshot, mockup, poster, illustration, photo) into HTML/CSS/SVG that renders pixel for pixel identical to it in Chromium. Text becomes real fitted text, shapes become CSS, illustrations and photos become SVG paths, and a solved correction layer closes the last gap so the diff is exactly zero. Use when asked to "reverse engineer this image", "turn this picture into HTML/CSS", "recreate this screenshot in code", "pixel-perfect HTML from an image".
---

# Picture to code, pixel for pixel

The promise is: the page, rendered in Chromium at the image's size, differs from the
image by 0 pixels. It is kept in two parts, and both numbers get reported:

1. **Code** — HTML, CSS and SVG built from measurements. This is the real work and its
   score is the honest one: mean error, share of pixels within 2 and 8 levels, PSNR.
2. **Correction layer** — two images blended over the page (`fix.py`): what code could
   not express (JPEG noise, the source's own resampling, anti-aliasing). Solved, then
   verified by a fresh render. It always reaches 0, even over a blank page, so never
   present the 0 as the achievement; present the code score and the 0 together.

Never call a page done from a look. Every claim comes from `diff.py`.

## Setup

```bash
cd ~/.claude/skills/clone-image && npm install          # Playwright, pinned
npx playwright install chromium                         # skip if this Playwright's Chromium is cached
pip install opencv-python numpy scipy vtracer
```

Project folder: `Desktop\Image clones\<name>\` with `source/original.<ext>`, `build/`
(the page and its files), `out/`, `dbg/`. Fonts come from npm (`@fontsource/*`,
`@fontsource-variable/*`) copied into `build/fonts/` and declared in `build/fonts.css`.

## Method, in order

1. **Structure.** Find the big bands and boxes from colour profiles (rows, columns,
   edge jumps). Write down every box in image px; 1 CSS px = 1 image px.
2. **Backgrounds.** `fitbg.py` fits a flat colour plus radial gradients by least squares
   on flat pixels only. Use it for the page and for every tinted screen or card header.
3. **Text.** `lines.py` lists ink boxes. Put each run in a spec; `fittext.py --refine`
   renders every family × weight × size × letter-spacing on one page, matches each to
   the original, and returns the font, the solved colour and the exact left/top
   (for `line-height: 1; white-space: nowrap`). Pin pure white or black text by hand when
   the solved colour comes out grey: thin strokes in a soft source never reach the ink.
4. **Pictures and icons.** `vectorize.py` traces a box into SVG paths. `--cutout` keeps
   only what differs from a smooth background, so the CSS gradient under it stays code.
   `--detail 3` for photos and small icons.
5. **Repeated hardware** (phone frames, cards). Measure each side's colour profile
   across the edge on a straight stretch: draw straight sides as pixel-stop
   gradients, corners as concentric inset shadows. Search radii with `diff.py --region`
   on the corners; do not judge radii by eye (it picked the wrong direction here).
6. **Softness.** Sources are softer than Chromium (downscaled screenshots, video
   frames, JPEG). `fitblur.py` solves a 5×5 kernel; apply it as an SVG
   `feConvolveMatrix` filter, on text only unless the diff says otherwise. CSS `blur()`
   is quantised (0.3–0.7 px do nothing, 0.8–1.2 px are the same) and only suits photos.
7. **Loop.** Render with `--hide "#fix"`, run `diff.py --heat`, fix the worst cells,
   then check the error share per region before choosing the next fix.
8. **Close it.** Wrap the picture in `<div id="stage">` (relative, the image's size,
   `isolation: isolate`) and paste `fix.py --snippet` last inside it. Run `fix.py`, then
   verify with independent renders at the image's size **and** in wide windows
   (`render.mjs --window 1912x1000`, `2560x1440`): `max 0` in every one. A window the
   exact size of the image hides layout bugs: the first delivery here stretched the
   correction layer across the user's whole browser.

## Scripts

| Script | What it does |
|---|---|
| `render.mjs page.html out.png --size WxH [--hide sel]` | Chromium render at 1 CSS px = 1 px, sRGB, greyscale AA |
| `diff.py orig render [--heat] [--region] [--cell] [--top]` | exact / within 2 / within 8 / mean / PSNR, worst cells |
| `lines.py img box [--thr] [--words]` | ink boxes of text lines inside a box |
| `fittext.py img spec.json --out fit.json --refine` | font, weight, size, spacing, colour, position per text run |
| `fitbg.py img --box --n --exclude` | flat colour + N radial gradients, as CSS |
| `vectorize.py img box out.svg [--cutout] [--detail]` | box to SVG paths (vtracer), optionally cut out |
| `fitblur.py orig render box` | the source's softness as an SVG convolution filter |
| `fix.py orig page.html --size WxH` / `--snippet` | solves and verifies the correction layer |

`references/method.md` has why each piece works and the traps; `references/case-studies/`
has finished images with their scores and where the time went. Read the closest one first.

## Limits to state plainly

- 0 px is verified in headless Chromium (with and without the render flags). A desktop
  browser with a non-sRGB monitor profile, GPU rasterisation or LCD text can differ by
  a level or two; say so when the page is meant for other browsers.
- Photos and painterly art become many SVG paths; they are code, but not hand-editable
  the way the layout and text are.
- Fonts must be available; when the exact face is not, `fittext.py` finds the nearest
  and the correction layer carries the rest. Name the substitution in the report.
