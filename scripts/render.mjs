// Render an HTML file in Chromium at exactly the image's size, 1 CSS px = 1 image px.
// Usage: node render.mjs <page.html> <out.png> --size 720x1600 [--hide "#fix"] [--wait 300] [--window 1912x1000]
import { chromium } from 'playwright';
import { pathToFileURL } from 'node:url';
import path from 'node:path';

const args = process.argv.slice(2);
const opt = (name, dflt) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : dflt; };
const [page, out] = args.filter((a, i) => !a.startsWith('--') && !(i > 0 && args[i - 1].startsWith('--')));
const [width, height] = opt('--size', '720x1600').split('x').map(Number);
const hide = opt('--hide', '');
const wait = Number(opt('--wait', '200'));
const [vw, vh] = opt('--window', `${width}x${height}`).split('x').map(Number);   // the browser window; test a wide one too

// sRGB everywhere and greyscale anti-aliasing: the same pixels on every run
const browser = await chromium.launch({
  args: ['--force-color-profile=srgb', '--disable-lcd-text', '--font-render-hinting=none', '--disable-skia-runtime-opts'],
});
const ctx = await browser.newContext({ viewport: { width: vw, height: vh }, deviceScaleFactor: 1 });
const tab = await ctx.newPage();
await tab.goto(pathToFileURL(path.resolve(page)).href);
await tab.evaluate(async () => {
  await document.fonts.ready;
  await Promise.all([...document.images].map((im) => im.decode().catch(() => {})));
});
if (hide) await tab.addStyleTag({ content: `${hide}{display:none!important}` });
await tab.waitForTimeout(wait);
// a page with a #stage is shot by that element, so its position in the window does not matter
const stage = await tab.$('#stage');
if (stage) await stage.screenshot({ path: out, animations: 'disabled' });
else await tab.screenshot({ path: out, clip: { x: 0, y: 0, width, height }, animations: 'disabled' });
await browser.close();
