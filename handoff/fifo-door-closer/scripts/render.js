// node render.js in.svg out.png [scale]  -- cần playwright (npm i playwright)
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [svgPath, outPath, scale] = process.argv.slice(2);
  const svg = fs.readFileSync(svgPath, 'utf8');
  const m = svg.match(/viewBox="0 0 (\d+) (\d+)"/);
  const W = +m[1], H = +m[2];
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: Number(scale || 1) });
  await page.setContent(`<html><body style="margin:0">${svg}</body></html>`);
  await page.waitForTimeout(300);
  await page.screenshot({ path: outPath, clip: { x: 0, y: 0, width: W, height: H } });
  await browser.close();
})();
