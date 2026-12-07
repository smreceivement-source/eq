// node shot.js HTML OUTDIR SCALE
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [html, out, scale] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: Number(scale || 1) });
  await p.goto('file://' + path.resolve(html));
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(300);
  const ids = await p.$$eval('section.slide', s => s.map(e => e.id));
  for (const [i, id] of ids.entries()) {
    await p.locator('#' + id).screenshot({ path: `${out}/slide_${String(i + 1).padStart(2, '0')}.png` });
  }
  await b.close();
})();
