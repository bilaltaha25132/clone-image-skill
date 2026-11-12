"""Measure how soft the original is compared with a sharp render, as a convolution kernel.

Screenshots that were scaled down, video frames and JPEGs are softer than what
Chromium draws. CSS blur() is quantised and cannot go below about 1 px, but an SVG
feConvolveMatrix takes any kernel. This solves the symmetric 5x5 kernel that maps the
render onto the original in a box (least squares, on grey levels), and prints the
filter to paste into the page.

Usage: python fitblur.py <original> <render.png> x0,y0,x1,y1 [--id soft]
Fit it on a box the render already matches in position (text, icons), never on photos.
"""
import argparse
import cv2
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('original'); ap.add_argument('render'); ap.add_argument('box'); ap.add_argument('--id', default='soft')
a = ap.parse_args()
x0, y0, x1, y1 = map(int, a.box.split(','))
o = cv2.imread(a.original, cv2.IMREAD_GRAYSCALE).astype(np.float64)
r = cv2.imread(a.render, cv2.IMREAD_GRAYSCALE).astype(np.float64)
# symmetric 5x5: 6 distinct weights by squared distance 0,1,2,4,5,8
cls = {}
for dy in range(-2, 3):
    for dx in range(-2, 3):
        cls.setdefault(dx * dx + dy * dy, []).append((dy, dx))
keys = sorted(cls)
ys, xs = np.mgrid[y0:y1, x0:x1]
cols = []
for k in keys:
    cols.append(sum(r[ys + dy, xs + dx] for dy, dx in cls[k]).ravel())
A = np.stack(cols, 1); b = o[y0:y1, x0:x1].ravel()
w, *_ = np.linalg.lstsq(A, b, rcond=None)
w = w / sum(wk * len(cls[k]) for wk, k in zip(w, keys))   # keep brightness: weights sum to 1
K = np.zeros((5, 5))
for wk, k in zip(w, keys):
    for dy, dx in cls[k]: K[dy + 2, dx + 2] = wk
before = np.abs(r[y0:y1, x0:x1] - o[y0:y1, x0:x1]).mean()
after = np.abs(cv2.filter2D(r, -1, K, borderType=cv2.BORDER_REPLICATE)[y0:y1, x0:x1] - o[y0:y1, x0:x1]).mean()
print(f'mean error in box: {before:.2f} sharp -> {after:.2f} with kernel')
print(' '.join(f'{v:.4f}' for v in K.ravel()))
print(f'<svg width="0" height="0" style="position:absolute"><filter id="{a.id}" color-interpolation-filters="sRGB">'
      f'<feConvolveMatrix order="5" edgeMode="duplicate" kernelMatrix="{" ".join(f"{v:.5f}" for v in K.ravel())}"/></filter></svg>')
