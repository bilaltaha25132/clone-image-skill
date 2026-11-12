"""How far a render is from the original, and where.

Usage: python diff.py <original> <render.png> [--heat out.png] [--cell 40] [--top 12]
Prints exact-match share, share within 2 / 8 levels, mean error and PSNR, then the
worst grid cells (fix those first). --heat writes the error map, amplified 4x.
"""
import argparse
import cv2
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('original'); ap.add_argument('render')
ap.add_argument('--heat'); ap.add_argument('--cell', type=int, default=40); ap.add_argument('--top', type=int, default=12)
ap.add_argument('--region', help='x0,y0,x1,y1: report this box only')
a = ap.parse_args()

o = cv2.imread(a.original, cv2.IMREAD_COLOR).astype(np.int16)
r = cv2.imread(a.render, cv2.IMREAD_COLOR).astype(np.int16)
assert o.shape == r.shape, f'size differs: {o.shape} vs {r.shape}'
if a.region:
    x0, y0, x1, y1 = map(int, a.region.split(','))
    o, r = o[y0:y1, x0:x1], r[y0:y1, x0:x1]
else:
    x0 = y0 = 0
e = np.abs(o - r).max(2)
mse = float(((o - r) ** 2).mean())
psnr = 99.0 if mse == 0 else 10 * np.log10(255 ** 2 / mse)
print(f'exact {100 * (e == 0).mean():.3f}%  within2 {100 * (e <= 2).mean():.2f}%  within8 {100 * (e <= 8).mean():.2f}%  '
      f'mean {np.abs(o - r).mean():.3f}  max {int(e.max())}  psnr {psnr:.2f} dB')
c = a.cell; h, w = e.shape; rows = []
for y in range(0, h, c):
    for x in range(0, w, c):
        rows.append((float(e[y:y + c, x:x + c].mean()), x + x0, y + y0))
rows.sort(reverse=True)
print('worst cells (mean err, x, y):', ' '.join(f'{m:.1f}@{x},{y}' for m, x, y in rows[:a.top]))
if a.heat:
    cv2.imwrite(a.heat, cv2.applyColorMap(np.clip(e * 4, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO))
