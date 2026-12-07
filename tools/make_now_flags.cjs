// Builds the small atlas of today's countries' flags (data/flags/now.png and now.json) from the large one made
// by tools/build_flag_fills.py (data/flags/fill.png and fill.json), by redrawing it in headless Chromium at 48
// pixels high. The site uses it for the small flag after a state's name on the map ("what this is today") and
// for the Then / Today strip in the panels; the large atlas is only loaded for the optional flag fill.
// fill.png holds only the countries some power's fill comes from; the flags of the others (Togo, New Zealand,
// Afghanistan, San Marino) come from tools/curated/now_flags.json: each names its Commons file, licence and
// author, and its image in the repository (a flag of the time in data/flags/b/ when that is the same file, else a
// rendering in tools/curated/now_flags/, made by tools/rasterize_flags.cjs from the Commons file).
// Usage: NODE_PATH=$(npm root -g) node tools/make_now_flags.cjs
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const root = path.join(__dirname, '..');
const dir = path.join(root, 'data', 'flags');
const H = 48, GAP = 2, MAXW = 1024;

/** [width, height] of a PNG file (its IHDR chunk). */
function pngSize(file) {
  const b = fs.readFileSync(file);
  return [b.readUInt32BE(16), b.readUInt32BE(20)];
}

(async () => {
  const fill = JSON.parse(fs.readFileSync(path.join(dir, 'fill.json'), 'utf8'));
  const b64 = fs.readFileSync(path.join(dir, 'fill.png')).toString('base64');
  const extra = JSON.parse(fs.readFileSync(path.join(__dirname, 'curated', 'now_flags.json'), 'utf8')).flags;
  // every flag: [width, height] at its source, and where it comes from (fill.png, or a file of its own)
  const src = {};
  for (const [iso, r] of Object.entries(fill.a)) src[iso] = { w: r[2], h: r[3], fill: r };
  for (const [iso, f] of Object.entries(extra)) {
    if (src[iso]) continue;     // fill.png has it
    const file = path.join(root, f.img);
    if (!fs.existsSync(file)) { console.error(`now flags: ${iso}: no image ${f.img}`); continue; }
    const [w, h] = pngSize(file);
    src[iso] = { w, h, b64: fs.readFileSync(file).toString('base64') };
  }
  const pos = {};
  let x = 0, y = 0;
  for (const iso of Object.keys(src).sort()) {
    const { w, h } = src[iso];
    const dw = Math.round((w / h) * H);
    if (x + dw > MAXW) { x = 0; y += H + GAP; }
    pos[iso] = [x, y, dw, H];
    x += dw + GAP;
  }
  const height = y + H;
  const own = Object.fromEntries(Object.entries(src).filter(([, s]) => s.b64).map(([iso, s]) => [iso, s.b64]));
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const png = await page.evaluate(async ({ b64, fillA, own, pos, W, height }) => {
    const load = async (data) => { const im = new Image(); im.src = 'data:image/png;base64,' + data; await im.decode(); return im; };
    const im = await load(b64);
    const cv = document.createElement('canvas');
    cv.width = W; cv.height = height;
    const cx = cv.getContext('2d');
    cx.imageSmoothingQuality = 'high';
    for (const [iso, [x, y, w, h]] of Object.entries(pos)) {
      if (own[iso]) { const o = await load(own[iso]); cx.drawImage(o, 0, 0, o.naturalWidth, o.naturalHeight, x, y, w, h); }
      else { const r = fillA[iso]; cx.drawImage(im, r[0], r[1], r[2], r[3], x, y, w, h); }
    }
    return cv.toDataURL('image/png').split(',')[1];
  }, { b64, fillA: fill.a, own, pos, W: MAXW, height });
  await browser.close();
  fs.writeFileSync(path.join(dir, 'now.png'), Buffer.from(png, 'base64'));
  // names: the country's own (the first feature of each ISO code in data/base/modern.json; fill.json names
  // Australia after one of its territories)
  const names = {};
  for (const f of JSON.parse(fs.readFileSync(path.join(dir, '..', 'base', 'modern.json'), 'utf8')).features) {
    const { iso, n } = f.properties;
    if (pos[iso] && !names[iso]) names[iso] = n;
  }
  for (const iso of Object.keys(pos)) names[iso] ||= fill.names[iso] || iso;
  fs.writeFileSync(path.join(dir, 'now.json'), JSON.stringify({ a: pos, n: names }));
  console.log('now flags', Object.keys(pos).length, `(${Object.keys(own).length} from tools/curated/now_flags.json)`, MAXW + ' x ' + height);
})();
