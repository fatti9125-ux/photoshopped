// Usage: node render.js <outDir> [frames...|sheet]
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const out = process.argv[2]; fs.mkdirSync(out, { recursive: true });
  const args = process.argv.slice(3);
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const errs = []; page.on('pageerror', e => errs.push(e.message));
  await page.goto('file://' + path.resolve(__dirname, 'scene.html'));
  if (errs.length) { console.error(errs); process.exit(1); }
  const grab = async (name) => { const d = await page.evaluate(() => document.getElementById('c').toDataURL('image/png')); fs.writeFileSync(path.join(out, name), Buffer.from(d.split(',')[1], 'base64')); };
  if (args[0] === 'sheet') { await page.evaluate(() => renderSheet()); await grab('character_lock_sheet.png'); }
  else {
    const total = await page.evaluate(() => TOTAL);
    const frames = args.length ? args.map(Number) : [...Array(total).keys()];
    for (const f of frames) { await page.evaluate(n => renderFrame(n), f); await grab(`f${String(f).padStart(4, '0')}.png`); }
  }
  if (errs.length) console.error(errs);
  await browser.close();
})();
