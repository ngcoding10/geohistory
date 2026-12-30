// The maps in the guides (guides/img/*.webp, 1200 x 750), drawn by the site itself, as tools/build_pages.cjs does.
// Usage: NODE_PATH=$(npm root -g) node tools/guide_maps.cjs [--force] [name ...]   (pictures that exist are kept)
// Needs Playwright with Chromium and Python 3 with Pillow (WebP).
const { chromium } = require('playwright');
const { spawn, execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');
const ROOT = path.join(__dirname, '..');
const OUT = path.join(ROOT, 'guides', 'img');
const PORT = 8900 + Math.floor(Math.random() * 90);
// name: [year, [lon, lat, zoom]]
const MAPS = {
  'world-1921': [1921, [15, 22, 1.15]],
  'mongol-1227': [1227, [80, 42, 2]], 'mongol-1279': [1279, [80, 42, 2]], 'mongol-1300': [1300, [80, 42, 2]],
  'constantinople-1451': [1451, [31, 38, 3.6]], 'constantinople-1520': [1520, [31, 38, 3.6]],
  'westphalia-1618': [1618, [11, 50, 4.2]], 'westphalia-1648': [1648, [11, 50, 4.2]],
  'unification-1852': [1852, [11, 47.5, 4.1]], 'unification-1871': [1871, [11, 47.5, 4.1]],
  'africa-1886': [1886, [18, 2, 2.75]], 'africa-1900': [1900, [18, 2, 2.75]], 'africa-1914': [1914, [18, 2, 2.75]],
  'africa-1959': [1959, [18, 2, 2.75]], 'africa-1961': [1961, [18, 2, 2.75]],
  'empires-1914': [1914, [32, 46, 2.9]], 'empires-1923': [1923, [32, 46, 2.9]],
  'occupied-1942': [1942, [18, 51, 2.95]],
};

(async () => {
  const force = process.argv.includes('--force');
  const only = process.argv.slice(2).filter((a) => !a.startsWith('--'));
  const todo = Object.entries(MAPS).filter(([n]) => (!only.length || only.includes(n)) && (force || only.length || !fs.existsSync(path.join(OUT, n + '.webp'))));
  if (!todo.length) { console.log('guide maps: all there'); return; }
  fs.mkdirSync(OUT, { recursive: true });
  const tmp = fs.mkdtempSync(path.join(require('os').tmpdir(), 'guide-maps-'));
  const srv = spawn('python3', ['-m', 'http.server', String(PORT), '--bind', '127.0.0.1'], { cwd: ROOT, stdio: 'ignore' });
  try {
    for (let i = 0; i < 100; i++) { try { if ((await fetch(`http://127.0.0.1:${PORT}/robots.txt`)).ok) break; } catch { /* not yet */ } await new Promise((r) => setTimeout(r, 200)); }
    const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
    const ctx = await browser.newContext({ viewport: { width: 1200, height: 750 }, deviceScaleFactor: 1, colorScheme: 'light' });
    await ctx.addInitScript(() => { window.NOPAD = 1; });
    const page = await ctx.newPage();
    await page.goto(`http://127.0.0.1:${PORT}/?y=${todo[0][1][0]}&v=flat`);
    await page.waitForFunction(() => window.__geo?.map?.ready && window.__geo.state.snapDoc, null, { timeout: 120000 });
    await page.addStyleTag({ content: '.top,.timebar,.panel,.key,.badges,.map-status,.maplibregl-control-container,.warwrap,.skip{display:none!important} .stage{inset:0!important}' });
    await page.evaluate(() => { const M = window.__geo.map; M.setPadding({ top: 0, bottom: 0, left: 0, right: 0 }); M.map.resize(); M.map.setMinZoom(0); });
    for (const [name, [y, [lo, la, z]]] of todo) {
      await page.evaluate(async (yy) => { await window.__geo.goToYear(yy); }, y);
      await page.evaluate(([lon, lat, zoom]) => {
        const M = window.__geo.map;
        M.setEvents([]); M.setAdvance(null); M.setAdvance = () => {}; M.setWarVisible(false);
        M.map.setMinZoom(0); M.map.jumpTo({ center: [lon, lat], zoom });
      }, [lo, la, z]);
      await page.evaluate(() => new Promise((res) => { const m = window.__geo.map.map; m.once('idle', res); m.triggerRepaint(); setTimeout(res, 9000); }));
      await page.waitForTimeout(1800);
      await page.screenshot({ path: path.join(tmp, name + '.png') });
      console.log(name);
    }
    await browser.close();
  } finally { srv.kill(); }
  execFileSync('python3', ['-c', `
import glob, os, sys
from PIL import Image
for f in glob.glob(os.path.join(sys.argv[1], '*.png')):
    Image.open(f).convert('RGB').save(os.path.join(sys.argv[2], os.path.basename(f)[:-4] + '.webp'), 'WEBP', quality=82, method=6)
`, tmp, OUT], { stdio: 'inherit' });
  fs.rmSync(tmp, { recursive: true, force: true });
})().catch((e) => { console.error(e); process.exit(1); });
