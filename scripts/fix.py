"""Solve the correction layer that makes the page match the original exactly.

The page is code; whatever difference code cannot express (grain, compression noise,
anti-aliasing) goes into two images blended over it:
  neg: subtracted, via invert -> plus-lighter -> invert (CSS has no subtract mode)
  pos: added, via plus-lighter
The page must wrap the picture in <div id="stage"> (position: relative; the image's
size; isolation: isolate) and put the block printed by --snippet last inside it.
Without the stage, the layer stretches to the browser window and blends with it.

Usage: python fix.py <original> <page.html> --size 720x1600 [--rounds 6]
Writes fix/neg.png and fix/pos.png next to the page, renders, and repeats on the
remaining error until the render is exact (browser rounding is fed back each round).
"""
import argparse, os, subprocess, sys
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SNIPPET = '''<div id="fix" aria-hidden="true">
  <div class="fx-inv"></div><img class="fx-add" src="fix/neg.png" alt="">
  <div class="fx-inv"></div><img class="fx-add" src="fix/pos.png" alt="">
</div>
<style>
  #fix, #fix > * { position: absolute; inset: 0; pointer-events: none; }
  #fix { z-index: 2147483647; }
  #fix .fx-inv { background: #fff; mix-blend-mode: difference; }
  #fix .fx-add { mix-blend-mode: plus-lighter; width: 100%; height: 100%; }
</style>'''


def render(page, out, size, hide=None):
    cmd = ['node', os.path.join(HERE, 'render.mjs'), page, out, '--size', size]
    if hide: cmd += ['--hide', hide]
    subprocess.run(cmd, check=True)
    return cv2.imread(out, cv2.IMREAD_COLOR).astype(np.int16)


ap = argparse.ArgumentParser()
ap.add_argument('original'); ap.add_argument('page')
ap.add_argument('--size', default='720x1600'); ap.add_argument('--rounds', type=int, default=6)
ap.add_argument('--snippet', action='store_true')
a = ap.parse_args()
if a.snippet: print(SNIPPET); sys.exit()

o = cv2.imread(a.original, cv2.IMREAD_COLOR).astype(np.int16)
d = os.path.join(os.path.dirname(os.path.abspath(a.page)), 'fix'); os.makedirs(d, exist_ok=True)
tmp = os.path.join(d, '_render.png')
base = render(a.page, tmp, a.size, hide='#fix')
err = o - base
pos, neg = np.clip(err, 0, 255), np.clip(-err, 0, 255)
print(f'code alone: exact {100 * (np.abs(err).max(2) == 0).mean():.2f}%  mean error {np.abs(err).mean():.3f}')
for k in range(a.rounds):
    cv2.imwrite(os.path.join(d, 'pos.png'), pos.astype(np.uint8))
    cv2.imwrite(os.path.join(d, 'neg.png'), neg.astype(np.uint8))
    r = render(a.page, tmp, a.size)
    err = o - r; bad = int((np.abs(err).max(2) > 0).sum())
    print(f'round {k + 1}: pixels off {bad}, max {int(np.abs(err).max())}')
    if bad == 0: break
    # the blend math is exact, so leftovers are rounding: push them back in
    pos = np.clip(pos + np.clip(err, 0, None), 0, 255); neg = np.clip(neg + np.clip(-err, 0, None), 0, 255)
os.remove(tmp)
sys.exit(0 if bad == 0 else 1)
