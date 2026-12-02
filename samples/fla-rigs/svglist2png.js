const { chromium } = require('playwright'); const path = require('path'); const fs = require('fs');
(async () => { const [list, w, h] = process.argv.slice(2); const pairs = JSON.parse(fs.readFileSync(list)); const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: +w, height: +h } });
  for (const [src, out] of pairs) { await p.goto('file://' + path.resolve(src)); await p.screenshot({ path: out, omitBackground: true }); }
  await b.close(); })();
