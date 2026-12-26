// node scripts/render_svg.js in.svg out-prefix  -> out-prefix.pdf (A3 landscape) + out-prefix.png
const fs = require('fs');
const { chromium } = require('playwright');
(async () => {
  const [, , src, out] = process.argv;
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1588, height: 1123 }, deviceScaleFactor: 2 });
  await p.setContent(`<style>@page{size:420mm 297mm;margin:0}body{margin:0}svg{display:block}</style>${fs.readFileSync(src, 'utf8')}`);
  await p.pdf({ path: out + '.pdf', width: '420mm', height: '297mm', printBackground: true, pageRanges: '1' });
  await p.screenshot({ path: out + '.png' });
  await b.close();
})();
