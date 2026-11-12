"""Fit a soft background as CSS: a flat colour plus N elliptical radial gradients.

Each gradient is `radial-gradient(Rx Ry at Cx Cy, rgba(c, a) 0, rgba(c, 0) 100%)`,
which is linear in alpha along the normalised radius, the way Chromium draws it.
Only flat pixels are fitted (local std below --flat), outside --exclude boxes.

Usage: python fitbg.py <image> --box x0,y0,x1,y1 [--n 2] [--exclude x0,y0,x1,y1;...]
Prints the CSS `background` value and the fit error on the fitted pixels.
"""
import argparse
import cv2
import numpy as np
from scipy.optimize import least_squares

ap = argparse.ArgumentParser()
ap.add_argument('image'); ap.add_argument('--box', required=True)
ap.add_argument('--n', type=int, default=2); ap.add_argument('--flat', type=float, default=1.5)
ap.add_argument('--exclude', default=''); ap.add_argument('--step', type=int, default=3)
a = ap.parse_args()

im = cv2.imread(a.image).astype(np.float32)[..., ::-1]
x0, y0, x1, y1 = map(int, a.box.split(','))
g = cv2.cvtColor(im.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
std = np.sqrt(np.maximum(cv2.blur(g * g, (7, 7)) - cv2.blur(g, (7, 7)) ** 2, 0))
m = np.zeros(g.shape, bool); m[y0:y1, x0:x1] = True
m &= std < a.flat
for b in filter(None, a.exclude.split(';')):
    ex0, ey0, ex1, ey1 = map(int, b.split(',')); m[ey0:ey1, ex0:ex1] = False
ys, xs = np.nonzero(m); ys, xs = ys[::a.step], xs[::a.step]
target = im[ys, xs] / 255.0
X, Y = xs - x0 + 0.5, ys - y0 + 0.5      # CSS pixel centres, box-relative
w, h = x1 - x0, y1 - y0


def model(p):
    out = np.broadcast_to(p[:3], target.shape).copy()
    for i in range(a.n):
        cx, cy, rx, ry, r, gg, bb, al = p[3 + 8 * i: 11 + 8 * i]
        t = np.sqrt(((X - cx) / max(rx, 1)) ** 2 + ((Y - cy) / max(ry, 1)) ** 2)
        alpha = np.clip(al * (1 - t), 0, 1)[:, None]
        out = out * (1 - alpha) + np.array([r, gg, bb]) * alpha
    return out


base = np.median(target, 0)
p0 = list(base); lo = [0, 0, 0]; hi = [1, 1, 1]
dark = np.argsort(target.sum(1))[:max(1, len(target) // 50)]   # seed at the most tinted pixels
sx, sy = X[dark].mean(), Y[dark].mean()
for i in range(a.n):
    p0 += [sx + i * w * 0.2, sy - i * h * 0.2, w * 0.7, h * 0.5, *target[dark].mean(0), 0.8]
    lo += [-w, -h, 10, 10, 0, 0, 0, 0]; hi += [2 * w, 2 * h, 3 * w, 3 * h, 1, 1, 1, 1]
res = least_squares(lambda p: (model(p) - target).ravel(), p0, bounds=(lo, hi), loss='soft_l1', f_scale=0.01)
p = res.x
err = np.abs(model(p) - target) * 255
print(f'fitted px {len(target)}  mean err {err.mean():.2f}  p95 {np.percentile(err.max(1), 95):.1f}')
c = lambda v: int(round(v * 255))
layers = []
for i in range(a.n):
    cx, cy, rx, ry, r, gg, bb, al = p[3 + 8 * i: 11 + 8 * i]
    layers.append(f'radial-gradient({rx:.1f}px {ry:.1f}px at {cx:.1f}px {cy:.1f}px, '
                  f'rgba({c(r)},{c(gg)},{c(bb)},{al:.3f}) 0%, rgba({c(r)},{c(gg)},{c(bb)},0) 100%)')
print('background: ' + ', '.join(reversed(layers)) + f', rgb({c(p[0])},{c(p[1])},{c(p[2])});')
