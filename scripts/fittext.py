"""Find each text run's font, weight, size and exact position by rendering candidates.

spec.json: {"css": "fonts.css",           # @font-face rules, path relative to the spec
            "items": [{"id": "title", "text": "A Step Toward Rawdah", "box": [x0,y0,x1,y1],
                       "families": ["IBM Plex Sans"], "weights": [300,400],
                       "sizes": [16, 22], "spacing": [0], "color": "#222", "bg": "#fff"}]}
box is a loose box around the ink. color and bg are measured when left out.

All candidates go on one page, rendered once in Chromium (render.mjs). Each is matched
against the original with matchTemplate, so the shift that lines it up is found too.
Prints and writes, per item, the CSS to use: font, size, color and the element's
left/top (with line-height: 1 and white-space: nowrap, as rendered here).

Usage: python fittext.py <image> <spec.json> [--out fit.json] [--refine]
--refine searches 0.1 px sizes and 0.05 px letter-spacing around the first winner.
"""
import argparse, json, os, pathlib, subprocess, tempfile
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
M = 6   # margin around each candidate cell


def hexrgb(c):
    return '#%02x%02x%02x' % tuple(int(v) for v in c)


def measure(crop):
    """bg = the box border's median; ink = the far end of the colour spread from it."""
    border = np.concatenate([crop[0], crop[-1], crop[:, 0], crop[:, -1]]).astype(np.float32)
    bg = np.median(border, 0)
    d = np.abs(crop.astype(np.float32) - bg).sum(2)
    ink = crop.reshape(-1, 3)[np.argsort(d.ravel())[-max(3, d.size // 200):]].astype(np.float32).mean(0)
    return bg, ink


def candidates(it, refine=None):
    if refine:
        f, w, s, ls = refine
        return [(f, w, round(s + d, 2), round(ls + e, 3)) for d in np.arange(-0.4, 0.41, 0.1) for e in (-0.1, -0.05, 0, 0.05, 0.1)]
    s0, s1 = it['sizes']
    return [(f, w, round(s, 2), ls) for f in it['families'] for w in it['weights']
            for s in np.arange(s0, s1 + 1e-6, it.get('step', 0.5)) for ls in it.get('spacing', [0])]


def render_cells(css, cells, cw, ch, cols=8):
    rows = (len(cells) + cols - 1) // cols
    W, H = cw * cols, ch * rows
    parts = [f'<!doctype html><html><head><meta charset="utf-8"><base href="{BASE}"><style>{css}'
             f'html,body{{margin:0;width:{W}px;height:{H}px;overflow:hidden}}'
             f'.c{{position:absolute;width:{cw}px;height:{ch}px;overflow:hidden}}'
             f'.t{{position:absolute;left:{M}px;top:{M}px;line-height:1;white-space:nowrap}}</style></head><body>']
    for i, (text, fam, wt, sz, ls, col, bg) in enumerate(cells):
        x, y = (i % cols) * cw, (i // cols) * ch
        parts.append(f'<div class="c" style="left:{x}px;top:{y}px;background:{bg}"><span class="t" style="'
                     f"font-family:'{fam}';font-weight:{wt};font-size:{sz}px;letter-spacing:{ls}px;color:{col}\">"
                     f'{text}</span></div>')
    parts.append('</body></html>')
    d = tempfile.mkdtemp(); page = os.path.join(d, 'cells.html'); out = os.path.join(d, 'cells.png')
    open(page, 'w', encoding='utf-8').write(''.join(parts))
    subprocess.run(['node', os.path.join(HERE, 'render.mjs'), page, out, '--size', f'{W}x{H}'], check=True)
    if os.environ.get('FIT_DEBUG'): print('  cells:', out)
    return cv2.imread(out), cols


def fit(img, it, css, refine=None):
    x0, y0, x1, y1 = it['box']
    crop = img[y0:y1, x0:x1]
    bg, ink = measure(crop)
    col = it.get('color') or hexrgb(ink[::-1]); bgc = it.get('bg') or hexrgb(bg[::-1])
    cand = candidates(it, refine)
    h, w = y1 - y0, x1 - x0
    cw, ch = w + 2 * M + int(w * 0.25) + 10, h + 2 * M + 10
    shot, cols = render_cells(css, [(it['text'], f, wt, s, ls, col, bgc) for f, wt, s, ls in cand], cw, ch)
    tpl = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY).astype(np.float32)
    best = None
    for i, c in enumerate(cand):
        cx, cy = (i % cols) * cw, (i // cols) * ch
        cell = cv2.cvtColor(shot[cy:cy + ch, cx:cx + cw], cv2.COLOR_BGR2GRAY).astype(np.float32)
        r = cv2.matchTemplate(cell, tpl, cv2.TM_SQDIFF)
        _, _, (u, v), _ = cv2.minMaxLoc(r)   # minimum squared difference
        err = float(np.sqrt(r[v, u] / tpl.size))
        if best is None or err < best[0]:
            best = (err, c, u, v)
    err, (fam, wt, sz, ls), u, v = best
    if not it.get('color'):
        # the colour that fits best is rarely the darkest ink pixel: solve it from the coverage
        one, _ = render_cells(css, [(it['text'], fam, wt, sz, ls, '#000', '#fff')], cw, ch, cols=1)
        cov = 1 - cv2.cvtColor(one[v:v + h, u:u + w], cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
        o = crop.astype(np.float32) - bg
        c = bg + (cov[..., None] * o).sum((0, 1)) / max(float((cov ** 2).sum()), 1e-6)
        c = np.clip(c, 0, 255)
        err = float(np.sqrt(((crop - (bg + cov[..., None] * (c - bg))) ** 2).mean()))
        col = hexrgb(c[::-1])
    return {'id': it['id'], 'text': it['text'], 'family': fam, 'weight': int(wt), 'size': float(sz), 'spacing': float(ls),
            'color': col, 'left': x0 + M - u, 'top': y0 + M - v, 'rms': round(err, 2)}


ap = argparse.ArgumentParser()
ap.add_argument('image'); ap.add_argument('spec'); ap.add_argument('--out'); ap.add_argument('--refine', action='store_true')
ap.add_argument('--only', help='comma-separated ids')
a = ap.parse_args()
img = cv2.imread(a.image)
spec = json.load(open(a.spec, encoding='utf-8'))
css_path = os.path.join(os.path.dirname(os.path.abspath(a.spec)), spec['css'])
css = open(css_path, encoding='utf-8').read()
BASE = pathlib.Path(os.path.dirname(css_path)).as_uri() + '/'   # font urls stay relative to the css
old = json.load(open(a.out, encoding='utf-8')) if a.out and os.path.exists(a.out) else {}
only = set(a.only.split(',')) if a.only else None
for it in spec['items']:
    if only and it['id'] not in only: continue
    r = fit(img, it, css)
    if a.refine:
        r2 = fit(img, it, css, refine=(r['family'], r['weight'], r['size'], r['spacing']))
        if r2['rms'] <= r['rms']: r = r2
    old[it['id']] = r
    print(f"{r['id']:>14}: {r['family']} {r['weight']} {r['size']}px ls {r['spacing']} {r['color']} at {r['left']},{r['top']}  rms {r['rms']}")
if a.out: json.dump(old, open(a.out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
