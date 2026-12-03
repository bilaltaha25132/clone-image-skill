# Case study: app promo screenshot with phone mockups (2026-11-12)

**Input.** 720×1600 JPEG of an Android screenshot, sent through a chat app: status bar,
an app's promo screen with four phone mockups (two cut off), UI text in one sans family
(IBM Plex Sans), two illustrations, two photos, a hero headline and body copy.

**Fingerprint.** Mockup phones on a soft gradient, app UI inside them, one sans family.
Source is soft (downscaled screenshot of a video-like promo, then JPEG).

**Result.**
| | exact | within 2 | within 8 | mean | PSNR |
|---|---|---|---|---|---|
| code only (HTML/CSS/SVG) | 37.6% | 69.2% | 90.3% | 3.56 | 27.4 dB |
| with correction layer | 100% | 100% | 100% | 0 | — |

Verified in headless Chromium with and without the render flags.

**How the code score moved.** first pass 5.08 → fitted screen headers 4.68 →
bezel side profiles 3.92 → corner radius search + screen offset fixes 3.74 →
icons unblurred 3.72 → softness kernel on text 3.56.

**What it is made of.** 36 fitted text runs (Plex 300/400/500, 7–46 px); page background
= 2 radial gradients; screen headers fitted the same way; 5 traced pictures
(52–669 paths) and 21 traced icons; phone frames from per-side profiles.

**Where the time went.** The text fitter (a font URL bug and a min/max bug), and the
phone frames (four rounds). The rest was quick.

**Left in the correction layer.** Glyph rasterisation (Android at 1.5× then downscaled
vs Chromium at 1×), JPEG ringing, photo detail beyond the traced paths, the phone side
buttons (not drawn).
