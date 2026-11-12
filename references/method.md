# Why each piece works, and the traps

## The correction layer

CSS has `plus-lighter` (saturating add) and `difference`, but no subtract. Subtraction
is built as invert → add → invert: a white `difference` layer turns the backdrop into
1 − C, `plus-lighter` adds the negative residual, a second white `difference` turns it
back into C − neg. Then `plus-lighter` adds the positive residual. 8-bit blending is
exact here; `fix.py` still feeds any leftover back in for a second round, and in
practice round 2 is always 0.

Its blends must stay inside the picture: the layer sits in a `#stage` element with the
image's size, `position: relative` and `isolation: isolate`. Without it, `inset: 0`
resolves against the browser window, the images stretch to the window, and the
blends reach whatever else is on screen. This shipped once, unseen, because every
test render used a window exactly the image's size.

Because it reaches 0 over anything, the correction layer proves nothing about the
code. Report the code-only score first.

## Text

- Match on grey levels with `matchTemplate` (SQDIFF) over a loose box: the best shift
  comes free, so the position is exact without guessing baselines. Bug to avoid: the
  best match is `minMaxLoc(r)[2]`, the minimum location.
- Colour: solve it from the coverage of a black-on-white render of the winner
  (least squares, per channel). The darkest pixel is too dark for soft text.
- A path with a space in it breaks unquoted `url()` in @font-face: render candidates
  with `<base href>` set to the CSS folder's file URI instead of rewriting urls.
- Try the variable font when weights between the static ones look likely; here 400
  still won, the difference was softness, not weight.

## Phone frames

The sides of a photographed phone differ (a 3D frame lit from one side): top and bottom
show 3 px of metal then black glass; left and right show ~10 px of metal. Measure each
side's profile as a median across a straight stretch. Draw the straight parts as
`linear-gradient` strips with one hard stop per pixel, sized `calc(100% - 2R)` so they
keep clear of the corners; let concentric `inset` box-shadows (the averaged side
profile) form the corners; fill the gap between the rings and the screen with a square
black "glass" layer at exactly the screen depth per side.
A Python f-string trap cost a round: CSS sizes built from `{2 * FRAME_R}` inside a
plain string were emitted literally and the whole `background` was dropped silently.
Grep the built HTML for unresolved braces.

## Softness

`fitblur.py`'s kernel for a downscaled phone screenshot came out as centre ≈ 0.37–0.42,
ring ≈ 0.17, slightly negative outer ring (the downscaler's sharpening). Fitted on hero
text it carried over to UI text in other regions. Whole-page application hurt: the
negative lobes disturb flat areas that were already exact.

## Reading the diff

Use `--cell 20` for worst cells and per-region error shares. The useful order on a
screenshot of phones was: background gradients → text fit → bezel profiles → corner
radii (by search) → text softness → icon blur off.
