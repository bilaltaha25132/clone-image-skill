"""Turn a region of the image into SVG paths (vtracer), optionally cut out of a smooth background.

Usage: python vectorize.py <image> x0,y0,x1,y1 <out.svg> [--cutout] [--thr 14] [--detail 1..3]
  --cutout  fit a smooth quadratic to the region's background and keep only what differs
            from it (an illustration on a gradient), so the CSS gradient stays visible
  --detail  1 coarse ... 3 fine (photos want 3)
The SVG uses region-local coordinates and the region's size, so place it with
left/top = x0/y0 and width/height = the box size.
"""
import argparse, os, re, tempfile
import cv2
import numpy as np
import vtracer

ap = argparse.ArgumentParser()
ap.add_argument('image'); ap.add_argument('box'); ap.add_argument('out')
ap.add_argument('--cutout', action='store_true'); ap.add_argument('--thr', type=float, default=14)
ap.add_argument('--detail', type=int, default=2)
a = ap.parse_args()

im = cv2.imread(a.image)
x0, y0, x1, y1 = map(int, a.box.split(','))
crop = im[y0:y1, x0:x1].copy()
h, w = crop.shape[:2]
rgba = cv2.cvtColor(crop, cv2.COLOR_BGR2BGRA)
if a.cutout:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    A = np.stack([np.ones_like(xx), xx, yy, xx * xx, xx * yy, yy * yy], -1).reshape(-1, 6) / [1, w, h, w * w, w * h, h * h]
    keep = np.ones(h * w, bool); c = crop.reshape(-1, 3).astype(np.float32)
    for _ in range(5):   # robust: refit on what still looks like background
        coef, *_ = np.linalg.lstsq(A[keep], c[keep], rcond=None)
        d = np.abs(c - A @ coef).max(1); keep = d < a.thr
    fg = (~keep).reshape(h, w).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg)
    fg = np.isin(lab, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 30]).astype(np.uint8)
    fg = cv2.dilate(fg, np.ones((3, 3), np.uint8))
    rgba[..., 3] = fg * 255
    print(f'cutout keeps {100 * fg.mean():.1f}% of the box')
tmp = os.path.join(tempfile.mkdtemp(), 'in.png'); cv2.imwrite(tmp, rgba)
P = {1: dict(filter_speckle=6, color_precision=5, layer_difference=24, corner_threshold=60, length_threshold=6.0, splice_threshold=45),
     2: dict(filter_speckle=3, color_precision=6, layer_difference=12, corner_threshold=60, length_threshold=4.0, splice_threshold=45),
     3: dict(filter_speckle=1, color_precision=7, layer_difference=6, corner_threshold=60, length_threshold=3.5, splice_threshold=45)}[a.detail]
vtracer.convert_image_to_svg_py(tmp, a.out, colormode='color', hierarchical='stacked', mode='spline',
                                 max_iterations=10, path_precision=2, **P)
s = open(a.out, encoding='utf-8').read()
s = re.sub(r'<svg[^>]*>', f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" shape-rendering="geometricPrecision">', s, count=1)
s = re.sub(r'<\?xml[^>]*>\s*', '', s); s = re.sub(r'<!--.*?-->\s*', '', s, flags=re.S)
open(a.out, 'w', encoding='utf-8').write(s)
print(f'{a.out}: {s.count("<path")} paths, {len(s) // 1024} KB')
