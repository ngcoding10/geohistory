// Renders the PNG icons from assets/icon.svg, and (with a server running) the 1200x630 share image.
// Usage: NODE_PATH=$(npm root -g) node tools/make_assets.cjs [http://localhost:8765/]
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

(async () => {
  const root = path.join(__dirname, '..');
  const svg = fs.readFileSync(path.join(root, 'assets/icon.svg'), 'utf8');
  const square = svg.replace('rx="14"', 'rx="0"');
  const browser = await chromium.launch();
  const page = await browser.newPage();
  for (const [name, size, src] of [['favicon-32.png', 32, svg], ['icon-192.png', 192, svg], ['icon-512.png', 512, square], ['apple-touch-icon.png', 180, square]]) {
    await page.setViewportSize({ width: size, height: size });
    await page.setContent(`<style>html,body{margin:0;background:transparent}svg{width:${size}px;height:${size}px;display:block}</style>${src}`);
    await page.screenshot({ path: path.join(root, 'assets', name), omitBackground: true });
  }
  const url = process.argv[2];
  if (url) {
    const p2 = await browser.newPage({ viewport: { width: 1280, height: 800 } });
    await p2.goto(url + '?y=1715&v=flat');
    await p2.waitForFunction(() => window.__geo && window.__geo.state.snapDoc, null, { timeout: 60000 });
    await p2.setViewportSize({ width: 1280, height: 800 });
    await p2.waitForTimeout(6000);
    await p2.addStyleTag({ content: '.badges,.key,.maplibregl-control-container{display:none!important}' });
    await p2.evaluate(() => window.__geo.map.setEvents([]));
    await p2.waitForTimeout(1500);
    const shot = await p2.screenshot({ clip: { x: 40, y: 60, width: 800, height: 612 } });
    const b64 = shot.toString('base64');
    // the card: the site's own look (Inter, white, one blue), the map beside it on the same ground
    const font = fs.readFileSync(path.join(root, 'fonts/web/inter-latin-700-normal.woff2')).toString('base64');
    await p2.setContent(`<style>
      @font-face{font-family:I;font-weight:700;src:url(data:font/woff2;base64,${font}) format('woff2')}
      body{margin:0;width:1200px;height:630px;background:#f3f5f8;font-family:I,system-ui,sans-serif;display:flex;overflow:hidden}
      .t{width:430px;padding:70px 40px 0 60px;color:#0f1218;box-sizing:border-box} .m{display:flex;align-items:center;gap:14px;font-size:30px;letter-spacing:-.02em}
      .m svg{width:52px;height:52px} h1{font-size:62px;line-height:1.04;letter-spacing:-.035em;margin:48px 0 18px} p{font-size:26px;line-height:1.4;color:#2b313b;margin:0}
      .y{display:inline-block;margin-top:34px;font-size:30px;color:#fff;background:#2563eb;border-radius:999px;padding:10px 26px}
      .img{flex:1;min-width:0;margin:22px 22px 22px 0;border-radius:22px;overflow:hidden;box-shadow:0 2px 6px rgba(16,24,40,.08),0 18px 40px rgba(16,24,40,.14)}
      img{height:100%;width:100%;object-fit:cover;display:block}</style>
      <div class="t"><div class="m">${svg}GeoHistory</div><h1>The world in any year</h1><p>Who ruled where, and what happened.</p><div class="y">1715</div></div><div class="img"><img src="data:image/png;base64,${b64}"></div>`);
    await p2.setViewportSize({ width: 1200, height: 630 });
    await p2.screenshot({ path: path.join(root, 'assets/share.png') });
  }
  await browser.close();
})();
