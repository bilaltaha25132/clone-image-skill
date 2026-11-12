"""List the ink boxes of text lines (or any marks) inside a region.

Usage: python lines.py <image> x0,y0,x1,y1 [--thr 40] [--gap 3] [--words]
Background = the region's border median. Rows whose ink exceeds the threshold form
lines; with --words each line is split again at column gaps wider than --gap*2.
Prints x0,y0,x1,y1 per line (padded by 2 px), ready for a fittext spec.
"""
import argparse
import cv2
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('image'); ap.add_argument('box')
ap.add_argument('--thr', type=float, default=40); ap.add_argument('--gap', type=int, default=3)
ap.add_argument('--words', action='store_true')
a = ap.parse_args()
im = cv2.imread(a.image).astype(np.float32)
x0, y0, x1, y1 = map(int, a.box.split(','))
c = im[y0:y1, x0:x1]
bg = np.median(np.concatenate([c[0], c[-1], c[:, 0], c[:, -1]]), 0)
ink = np.abs(c - bg).sum(2) > a.thr


def runs(v, gap):
    out, s, last = [], None, None
    for i, on in enumerate(v):
        if on:
            if s is None: s = i
            last = i
        elif s is not None and i - last > gap:
            out.append((s, last)); s = None
    if s is not None: out.append((s, last))
    return out


for r0, r1 in runs(ink.any(1), a.gap):
    cols = ink[r0:r1 + 1].any(0)
    segs = runs(cols, a.gap * 2) if a.words else [(np.argmax(cols), len(cols) - 1 - np.argmax(cols[::-1]))]
    for c0, c1 in segs:
        print(f'{x0 + c0 - 2},{y0 + r0 - 2},{x0 + c1 + 3},{y0 + r1 + 3}  h{r1 - r0 + 1} w{c1 - c0 + 1}')
