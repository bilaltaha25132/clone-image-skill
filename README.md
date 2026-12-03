# clone-image

A Claude Code skill that turns a picture (a screenshot, mockup, poster, illustration or photo) into HTML, CSS
and SVG that renders pixel for pixel the same as the picture in Chromium. Text becomes real text in the fitted
font, backgrounds become CSS gradients, illustrations and icons become SVG paths. A solved correction layer
closes the last gap, so the finished page differs from the image by 0 pixels, checked by a fresh render.

Every result is reported as two scores, because the correction layer can reach 0 over anything:

| | |
|---|---|
| Code only | how close the HTML/CSS/SVG gets by itself: mean error, share of pixels within 2 and 8 levels, PSNR |
| With correction | 0 pixels different, verified in headless Chromium at the image's size and in wide windows |

Measured on the first finished image, a 720×1600 phone screenshot with four phone mockups, text, two
illustrations and two photos:

| | exact | within 2 | within 8 | mean error | PSNR |
|---|---|---|---|---|---|
| Code only | 37.6% | 69.2% | 90.3% | 3.56 levels | 27.4 dB |
| With correction layer | 100% | 100% | 100% | 0 | — |

## What it does

- **Fits text, not just draws it.** Every text run is matched against every candidate font, weight, size and
  letter spacing in one Chromium render. The best match gives the font, the colour and the exact position.
- **Fits backgrounds.** Flat colour plus radial gradients, solved by least squares on the flat pixels, printed
  as a CSS `background`.
- **Traces pictures and icons** into SVG paths. With `--cutout`, an illustration sitting on a gradient is cut
  out of it, so the gradient underneath stays CSS.
- **Builds repeated hardware** (phone frames, cards) from measured edge profiles, with corner radii found by
  search rather than by eye.
- **Matches the source's softness.** Downscaled screenshots and JPEGs are softer than Chromium; a solved 5×5
  kernel is applied as an SVG filter on the text.
- **Closes the gap and proves it.** `fix.py` solves two images blended over the page (CSS has no subtract mode,
  so it is built from invert → add → invert), then renders the page again and checks for 0.
- **Never judges by eye.** Every claim comes from `diff.py`, which also shows where the error is, so the worst
  regions get fixed first.

## Install

Requirements: [Claude Code](https://claude.com/claude-code), Node 20+, Python 3.10+.

```bash
git clone https://github.com/bilaltaha25132/clone-image-skill ~/.claude/skills/clone-image
cd ~/.claude/skills/clone-image
npm install                                   # Playwright
npx playwright install chromium               # the browser it renders with
pip install opencv-python numpy scipy vtracer
```

On Windows, `~` is your user folder (`C:\Users\<you>`). Restart Claude Code afterwards so it picks the skill up.

## Use it

In Claude Code, give it a picture and ask:

> Turn this picture into HTML/CSS, pixel perfect: `C:\path\to\screenshot.png`

It also starts on "reverse engineer this image", "recreate this screenshot in code", or `/clone-image`.

Claude makes a project folder (`Desktop\Image clones\<name>\`) with the original in `source/`, the page in
`build/index.html` and the comparison in `out/`. Open `build/index.html` in a browser to see the result. It
reports the code-only score and the final 0 together, and names any font it had to substitute.

The scripts also work on their own:

```bash
node scripts/render.mjs build/index.html out/render.png --size 720x1600 --hide "#fix"   # render without the correction
python scripts/diff.py source/original.png out/render.png --heat out/heat.png            # how far off, and where
python scripts/fix.py source/original.png build/index.html --size 720x1600                # solve and verify the correction
```

| Script | What it does |
|---|---|
| `render.mjs page.html out.png --size WxH [--hide sel] [--window WxH]` | Chromium render at 1 CSS px = 1 image px, sRGB, greyscale anti-aliasing |
| `diff.py orig render [--heat] [--region] [--cell] [--top]` | exact / within 2 / within 8 / mean / PSNR, and the worst cells |
| `lines.py img box [--thr] [--words]` | ink boxes of the text lines inside a box |
| `fittext.py img spec.json --out fit.json --refine` | font, weight, size, spacing, colour and position of each text run |
| `fitbg.py img --box --n --exclude` | flat colour + N radial gradients, as CSS |
| `vectorize.py img box out.svg [--cutout] [--detail]` | a box of the image to SVG paths |
| `fitblur.py orig render box` | the source's softness as an SVG convolution filter |
| `fix.py orig page.html --size WxH` / `--snippet` | solves and verifies the correction layer |

Each script prints its full usage at the top of the file.

## Limits

- 0 pixels is verified in headless Chromium. A desktop browser with a non-sRGB monitor profile, GPU
  rasterisation or LCD text can differ by a level or two.
- Photos and painterly art become many SVG paths: real code, but not hand-editable the way layout and text are.
- When the exact font is not available, the nearest one is used and the correction layer carries the rest.
- 3D objects are not handled yet.

## Layout

```
SKILL.md            The instructions Claude follows: the method in order, the scripts, the limits.
scripts/            render, diff, text / background / blur fitting, tracing, the correction layer.
references/         method.md (why each piece works, and the traps) and case-studies/ (finished images with scores).
package.json        Playwright, pinned.
```

## Licences

Uses Playwright (Apache-2.0) with Chromium, OpenCV (Apache-2.0), NumPy (BSD), SciPy (BSD) and vtracer (MIT).
Fonts are installed per project from npm (`@fontsource/*`) and keep their own licences, usually OFL.
