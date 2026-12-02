// Builds the small atlas of today's countries' flags (data/flags/now.png and now.json) from the large one made
// by tools/build_flag_fills.py (data/flags/fill.png and fill.json), by redrawing it in headless Chromium at 48
// pixels high. The site uses it for the small flag after a state's name on the map ("what this is today") and
// for the Then / Today strip in the panels; the large atlas is only loaded for the optional flag fill.
// Usage: NODE_PATH=$(npm root -g) node tools/make_now_flags.cjs
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const dir = path.join(__dirname, '..', 'data', 'flags');
const H = 48, GAP = 2, MAXW = 1024;

(async () => {
  const fill = JSON.parse(fs.readFileSync(path.join(dir, 'fill.json'), 'utf8'));
  const b64 = fs.readFileSync(path.join(dir, 'fill.png')).toString('base64');
  const pos = {};
  let x = 0, y = 0;
  for (const iso of Object.keys(fill.a).sort()) {
    const [, , w, h] = fill.a[iso];
    const dw = Math.round((w / h) * H);
    if (x + dw > MAXW) { x = 0; y += H + GAP; }
    pos[iso] = [x, y, dw, H];
    x += dw + GAP;
  }
  const height = y + H;
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const png = await page.evaluate(async ({ b64, src, pos, W, height }) => {
    const im = new Image();
    im.src = 'data:image/png;base64,' + b64;
    await im.decode();
    const cv = document.createElement('canvas');
    cv.width = W; cv.height = height;
    const cx = cv.getContext('2d');
    cx.imageSmoothingQuality = 'high';
    for (const [iso, [x, y, w, h]] of Object.entries(pos)) { const r = src[iso]; cx.drawImage(im, r[0], r[1], r[2], r[3], x, y, w, h); }
    return cv.toDataURL('image/png').split(',')[1];
  }, { b64, src: fill.a, pos, W: MAXW, height });
  await browser.close();
  fs.writeFileSync(path.join(dir, 'now.png'), Buffer.from(png, 'base64'));
  // names: the country's own (the first feature of each ISO code in data/base/modern.json; fill.json names
  // Australia after one of its territories)
  const names = { ...fill.names };
  const seen = new Set();
  for (const f of JSON.parse(fs.readFileSync(path.join(dir, '..', 'base', 'modern.json'), 'utf8')).features) {
    const { iso, n } = f.properties;
    if (names[iso] && !seen.has(iso)) { names[iso] = n; seen.add(iso); }
  }
  fs.writeFileSync(path.join(dir, 'now.json'), JSON.stringify({ a: pos, n: names }));
  console.log('now flags', Object.keys(pos).length, MAXW + ' x ' + height);
})();
