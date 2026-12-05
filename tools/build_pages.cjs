// Static, indexable pages of the map: one per region and year ("Europe in 1500"), each with a picture of the map,
// a close-up of one state, and text put together from the site's own data only: the states drawn on the map in
// that region and year (with the flag they flew, from data/flags), the curated descriptions of data/polities.json
// or else Wikidata's short descriptions (data/entities.json), that year's events in the region (data/events), and
// the curated summary of the decade or century (data/decades.json, data/centuries.json). Nothing is written by
// hand per page, and no figure is invented: areas are the map's own (rounded), and every list says where it comes
// from. Writes pages/<region>-<year>.html, pages/index.html, pages/img/*.webp, and the sitemap entries.
//
// Usage: NODE_PATH=$(npm root -g) node tools/build_pages.cjs [--force] [year ...]   (no years: all of YEARS)
// Pictures that already exist are kept (the text is always made again); --force draws them again too.
// Needs Playwright with Chromium (it runs the site itself to draw the maps) and Python 3 with Pillow (WebP).
const { chromium } = require('playwright');
const { spawn, execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const ROOT = path.join(__dirname, '..');
const OUT = path.join(ROOT, 'pages');
const IMG = path.join(OUT, 'img');
const TMP = path.join(OUT, '.tmp');
// the site's address, from its one place (tools/site_url.py SITE_URL)
const SITE = fs.readFileSync(path.join(ROOT, 'tools', 'site_url.py'), 'utf8').match(/^SITE_URL = '([^']+)'/m)[1];
const PORT = 8600 + Math.floor(Math.random() * 300);

const REGIONS = [
  { slug: 'world', name: 'The world', in: 'the world', bbox: [-180, -60, 180, 85], view: [15, 22, 1.15] },
  { slug: 'europe', name: 'Europe', in: 'Europe', bbox: [-25, 34, 45, 72], view: [15, 51, 2.95] },
  { slug: 'middle-east', name: 'The Middle East and North Africa', in: 'the Middle East and North Africa', bbox: [-18, 12, 63, 43], view: [24, 29, 2.75] },
  { slug: 'africa', name: 'Africa', in: 'Africa', bbox: [-20, -36, 52, 38], view: [17, 2, 2.2] },
  { slug: 'asia', name: 'Asia', in: 'Asia', bbox: [60, -11, 150, 56], view: [100, 27, 2.15] },
  { slug: 'americas', name: 'The Americas', in: 'the Americas', bbox: [-170, -56, -30, 72], view: [-78, 12, 1.5] },
];
const YEARS = [1, 500, 800, 1000, 1200, 1300, 1400, 1453, 1500, 1600, 1648, 1700, 1789, 1815, 1871, 1914, 1939, 1945, 1989, 2000];

const read = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), 'utf8'));
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const fy = (y) => (y < 0 ? `${-y} BC` : y < 1000 ? `AD ${y}` : String(y));
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const fdate = (e) => (e.m ? `${e.dd ? e.dd + ' ' : ''}${MONTHS[e.m - 1]} ${fy(e.y)}` : fy(e.y));
const fmtArea = (a) => (a >= 1e6 ? `about ${(a / 1e6).toFixed(a >= 1e7 ? 0 : 1)} million km²` : `about ${(Math.round(a / (a >= 1e4 ? 1000 : 100)) * (a >= 1e4 ? 1000 : 100)).toLocaleString('en-GB')} km²`);
const hash = (p) => crypto.createHash('sha256').update(fs.readFileSync(path.join(ROOT, p))).digest('hex').slice(0, 10);
const list = (xs) => (xs.length <= 1 ? xs.join('') : `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}`);

const TYPES = { war: 'War', battle: 'Battle', revolt: 'Revolt', violence: 'Massacre or attack', treaty: 'Treaty', state: 'State change', ruler: 'Ruler',
  politics: 'Politics', economy: 'Economy', epidemic: 'Epidemic', disaster: 'Disaster', discovery: 'Discovery', invention: 'Invention', religion: 'Religion',
  founding: 'Founding', culture: 'Culture', birth: 'Birth', death: 'Death', other: 'Event' };

// ---- the site's data
const POL = read('data/polities.json').polities;
const ENT = read('data/entities.json');
const DEC = read('data/decades.json').decades;
const CEN = read('data/centuries.json').centuries;
const NOW = read('data/flags/now.json');
const EVIDX = read('data/events/index.json').blocks;
const evCache = new Map();
function eventsOf(y) {
  const out = [], ongoing = [];
  for (const b of EVIDX) {
    if (!(b.a <= y && y <= b.b)) continue;
    if (!evCache.has(b.f)) evCache.set(b.f, read('data/events/' + b.f));
    const d = evCache.get(b.f);
    for (const e of d.events) if (e.y === y) out.push(e);
    for (const e of d.ongoing || []) if (e.y < y && (e.y2 ?? e.y) >= y) ongoing.push(e);
  }
  const seen = new Set();
  const uniq = (xs) => xs.filter((e) => !seen.has(e.i) && seen.add(e.i));
  return { events: uniq(out), ongoing: uniq(ongoing) };
}
// a description only for the years it is about (a name can stand for another regime before or after: Brazil in
// 1914 is not the Empire of Brazil of 1822 to 1889)
function about(name, y) {
  const fits = (x) => (x.from == null || x.from - 10 <= y) && (x.to == null || y <= x.to + 3);
  const gap = (x) => (x.from != null && y < x.from ? x.from - y : x.to != null && y > x.to ? y - x.to : 0);
  const p = POL.filter((x) => x.names.includes(name) && fits(x)).sort((a, b) => gap(a) - gap(b))[0];
  if (p) return { text: p.text, src: p.verified ? 'curated' : 'curated, not every year confirmed in Wikidata' };
  const e = ENT[name];
  if (e?.d && fits(e)) return { text: e.d.charAt(0).toUpperCase() + e.d.slice(1) + '.', src: 'Wikidata' };
  return null;
}
// "the British Empire", "the Kingdom of France", but "China" and "Brazil"
const THE = /\b(Empire|Kingdom|Union|Republic|Dynasty|Sultanate|Khanate|Caliphate|Confederation|Confederacy|States|Horde|Realm|Principality|Duchy|Emirate|Shogunate|Commonwealth|Federation|Provinces|Islands|Crown|House|Order|League|Raj|Conference|Protectorate|Mandate|Territory|Colony|Settlements|Imamate|Khaganate|Tsardom|Papal)\b/;
const the = (n) => (/^the /i.test(n) || !THE.test(n) ? n : 'the ' + n);
const norm = (t) => String(t || '').toLowerCase().replace(/^the /, '');
function today(iso, name) {
  const n = iso && NOW.n[iso];
  if (!n) return null;
  if (norm(name).includes(norm(n)) || norm(n).includes(norm(name))) return null;
  return { iso, n };
}
function nowFlag(iso, px = 14) {
  const r = NOW.a[iso];
  if (!r) return '';
  const k = px / r[3];
  return `<span class="nowflag" role="img" aria-label="Flag of ${esc(NOW.n[iso])}" style="width:${Math.round(r[2] * k)}px;height:${px}px;background-image:url('../data/flags/now.webp');background-size:${Math.round(1024 * k)}px auto;background-position:${-Math.round(r[0] * k)}px ${-Math.round(r[1] * k)}px"></span>`;
}
function context(y) {
  if (y >= 1500) {
    const d = DEC.find((x) => x.from <= y && y <= x.to);
    if (d) return { title: `The ${Math.floor(y / 10) * 10}s`, text: d.text, verified: d.verified };
  }
  const c = CEN.find((x) => x.from <= y && y <= x.to);
  if (c) return { title: `${fy(c.from)} to ${fy(c.to)}`, text: c.text, verified: c.verified };
  return null;
}

// ---- drawing the maps with the site itself
function serve() {
  const srv = spawn('python3', ['-m', 'http.server', String(PORT), '--bind', '127.0.0.1'], { cwd: ROOT, stdio: 'ignore' });
  return srv;
}
async function waitServer() {
  for (let i = 0; i < 100; i++) {
    try { const r = await fetch(`http://127.0.0.1:${PORT}/`); if (r.ok) return; } catch { /* not yet */ }
    await new Promise((r) => setTimeout(r, 200));
  }
  throw new Error('server did not start');
}

async function settle(page) {
  await page.evaluate(() => new Promise((res) => {
    const m = window.__geo.map.map;
    let done = false;
    const fin = () => { if (!done) { done = true; res(); } };
    m.once('idle', fin);
    m.triggerRepaint();
    setTimeout(fin, 9000);
  }));
  await page.waitForTimeout(1800);
}

async function main() {
  const force = process.argv.includes('--force');
  const years = process.argv.slice(2).filter((a) => !a.startsWith('--')).map(Number).filter(Number.isFinite);
  const todo = years.length ? years : YEARS;
  fs.mkdirSync(IMG, { recursive: true });
  fs.mkdirSync(TMP, { recursive: true });
  const srv = serve();
  const data = {};
  try {
    await waitServer();
    const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
    const ctx = await browser.newContext({ viewport: { width: 1200, height: 750 }, deviceScaleFactor: 1, colorScheme: 'light' });
    await ctx.addInitScript(() => { window.NOPAD = 1; try { localStorage.setItem('geohistory.keyOpen', 'false'); } catch {} });
    const page = await ctx.newPage();
    page.on('pageerror', (e) => console.warn('page error:', e.message));
    await page.goto(`http://127.0.0.1:${PORT}/?y=${todo[0]}&v=flat`);
    await page.waitForFunction(() => window.__geo?.map?.ready && window.__geo.state.snapDoc, null, { timeout: 120000 });
    // the map alone, edge to edge: no bars, panel, key, markers or controls
    await page.addStyleTag({ content: '.top,.timebar,.panel,.key,.badges,.map-status,.maplibregl-control-container,.warwrap,.skip{display:none!important} .stage{inset:0!important}' });
    await page.evaluate(() => { const M = window.__geo.map; M.setPadding({ top: 0, bottom: 0, left: 0, right: 0 }); M.map.resize(); M.map.setMinZoom(0); });
    for (const y of todo) {
      await page.evaluate(async (yy) => { await window.__geo.goToYear(yy); }, y);
      await page.evaluate(() => { const M = window.__geo.map; M.setEvents([]); M.setAdvance(null); M.setAdvance = () => {}; M.setWarVisible(false); });
      for (const r of REGIONS) {
        const slug = `${r.slug}-${y < 0 ? -y + 'bc' : y}`;
        const draw = force || !fs.existsSync(path.join(IMG, slug + '.webp'));
        if (draw) {
          await page.evaluate(([lo, la, z]) => { const M = window.__geo.map; M.map.setMinZoom(0); M.map.jumpTo({ center: [lo, la], zoom: z }); M.setEvents([]); }, r.view);
          await settle(page);
          await page.screenshot({ path: path.join(TMP, slug + '.png') });
        }
        const info = await page.evaluate(({ y: yy, bbox }) => {
          const g = window.__geo, d = g.state.snapDoc;
          const inBox = (l) => l && l[0] >= bbox[0] && l[0] <= bbox[2] && l[1] >= bbox[1] && l[1] <= bbox[3];
          const states = [], peoples = [];
          for (const gr of d.groups) {
            const ms = gr.members.map((k) => d.polities[k]);
            const inside = ms.filter((p) => inBox(p.l));
            if (!inside.length) continue;
            const area = inside.reduce((a, p) => a + (p.a || 0), 0);
            if (gr.kind === 'region') { for (const p of inside) peoples.push({ n: p.ln || p.n, a: p.a || 0 }); continue; }
            const core = gr.kind === 'empire' ? (ms.find((p) => p.core) || ms[0]) : ms[0];
            const big = inside.reduce((a, p) => ((p.a || 0) > (a.a || 0) ? p : a));
            const f = g.flagFor(core.n, yy);
            states.push({ name: gr.kind === 'empire' && ms.length > 1 ? gr.name : (ms[0].ln || ms[0].n), key: ms[0].n, kind: gr.kind, flagName: core.n,
              flag: f ? f.id : null, flagFile: f ? f.file : null, area, total: gr.area, iso: gr.iso || null, parts: inside.length, at: big.l });
          }
          states.sort((a, b) => b.area - a.area);
          peoples.sort((a, b) => b.a - a.a);
          const s = g.state.snap;
          return { snapYear: d.year, src: s?.src || '', cs: !!s?.cs, states, peoples: peoples.slice(0, 12) };
        }, { y, bbox: r.bbox });
        // the close-up: the largest state, nearer
        const top = info.states.slice(0, 15).find((s) => s.flag) || info.states[0];
        if (top?.at) {
          if (draw) {
            await page.evaluate(([c, z]) => window.__geo.map.map.jumpTo({ center: c, zoom: z }), [top.at, Math.min(6, r.view[2] + 1.7)]);
            await settle(page);
            await page.screenshot({ path: path.join(TMP, slug + '-detail.png'), clip: { x: 300, y: 175, width: 600, height: 400 } });
          }
          if (fs.existsSync(path.join(IMG, slug + '-detail.webp')) || draw) info.detail = top.key;
        }
        data[slug] = { y, region: r, info };
        console.log(slug, info.states.length, 'states', info.peoples.length, 'peoples');
      }
    }
    await browser.close();
  } finally {
    srv.kill();
  }
  // WebP: the map (1200 x 750), a thumbnail (480 x 300) and the close-up (600 x 400)
  execFileSync('python3', ['-c', `
import glob, os, sys
from PIL import Image
tmp, out = sys.argv[1], sys.argv[2]
for f in glob.glob(os.path.join(tmp, '*.png')):
    name = os.path.basename(f)[:-4]
    im = Image.open(f).convert('RGB')
    im.save(os.path.join(out, name + '.webp'), 'WEBP', quality=82, method=6)
    if not name.endswith('-detail'):
        im.resize((480, 300), Image.LANCZOS).save(os.path.join(out, name + '-thumb.webp'), 'WEBP', quality=78, method=6)
    os.remove(f)
`, TMP, IMG], { stdio: 'inherit' });
  fs.rmSync(TMP, { recursive: true, force: true });
  // the pages: those built now, and (for links, the index and the sitemap) all that exist
  const manifestPath = path.join(OUT, 'pages.json');
  const manifest = fs.existsSync(manifestPath) ? JSON.parse(fs.readFileSync(manifestPath, 'utf8')) : {};
  for (const [slug, d] of Object.entries(data)) manifest[slug] = { y: d.y, region: d.region.slug, title: `${d.region.name} in ${fy(d.y)}`, built: new Date().toISOString().slice(0, 10), lead: lead(d) };
  fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 1));
  for (const [slug, d] of Object.entries(data)) fs.writeFileSync(path.join(OUT, slug + '.html'), pageHtml(slug, d, manifest));
  fs.writeFileSync(path.join(OUT, 'index.html'), indexHtml(manifest));
  sitemap(manifest);
  console.log(`pages: ${Object.keys(data).length} built, ${Object.keys(manifest).length} in all`);
}

function lead(d) {
  const st = d.info.states;
  const names = st.slice(0, 3).map((s) => the(s.name));
  if (!st.length) return `No state on the map holds land in ${d.region.in} in ${fy(d.y)}; the map shows the peoples and cultures of the region.`;
  const where = d.region.slug === 'world' ? '' : ` with land in ${d.region.in}`;
  return `In ${fy(d.y)} the map shows ${st.length} state${st.length > 1 ? 's and empires' : ''}${where}. The largest ${names.length > 1 ? 'were' : 'was'} ${list(names)}.`;
}

function head({ title, desc, canonical, image, css, ld = null }) {
  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="object-src 'none'; base-uri 'self'; form-action 'self'">
  <title>${esc(title)}</title>
  <meta name="description" content="${esc(desc)}">
  <link rel="canonical" href="${canonical}">
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="GeoHistory">
  <meta property="og:title" content="${esc(title)}">
  <meta property="og:description" content="${esc(desc)}">
  <meta property="og:url" content="${canonical}">
  <meta property="og:image" content="${image}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="${image}">
  <link rel="icon" type="image/png" sizes="32x32" href="../assets/favicon-32.png">
  <link rel="icon" type="image/svg+xml" href="../assets/icon.svg">
  <link rel="apple-touch-icon" href="../assets/apple-touch-icon.png">
  <link rel="stylesheet" href="../css/page.css?v=${css}">${ld ? `
  <script type="application/ld+json">${JSON.stringify(ld).replace(/</g, '\\u003c')}</script>` : ''}
</head>`;
}
const topBar = (cur) => `<header class="top"><div class="in"><a class="logo" href="../"><img src="../assets/icon.svg" alt="" width="28" height="28">GeoHistory</a><nav aria-label="Site"><a href="index.html"${cur === 'index' ? ' aria-current="page"' : ''}>Eras and regions</a><a href="../about.html">About</a><a href="../contact.html">Contact</a><a class="cta" href="../">Open the map</a></nav></div></header>`;
const footer = '<footer><a href="../">The map</a><a href="index.html">Eras and regions</a><a href="../about.html">About</a><a href="../contact.html">Contact</a><a href="../privacy.html">Privacy policy</a><a href="../terms.html">Terms of service</a></footer>';
// room for an ad, shown only when ads are switched on (body class "ads"); no ad code here
const adSlot = (id) => `<div class="ad-slot" data-slot="${id}" aria-hidden="true"></div>`;

function sourceNote(info) {
  if (info.src === 'clio') return 'Borders approximate (Cliopatria, Seshat).';
  if (info.cs) return `Borders as recognised on 1 July ${info.snapYear} (CShapes 2.0).`;
  return `Borders as of ${fy(info.snapYear)}, approximate (historical-basemaps).`;
}

function pageHtml(slug, d, manifest) {
  const { y, region: r, info } = d;
  const title = `${r.name} in ${fy(y)}`;
  const canonical = `${SITE}pages/${slug}.html`;
  const mapUrl = `../?y=${y}&v=flat&at=${r.view.join(',')}`;
  const st = info.states.slice(0, 8);
  const ev = eventsOf(y);
  const inBox = (e) => e.lo != null && e.lo >= r.bbox[0] && e.lo <= r.bbox[2] && e.la >= r.bbox[1] && e.la <= r.bbox[3];
  const minor = (e) => ['birth', 'death', 'founding', 'culture'].includes(e.t);
  const byS = (a, b) => (b.s || 0) - (a.s || 0);
  const here = ev.events.filter(inBox);
  const evs = [...here.filter((e) => !minor(e)).sort(byS), ...here.filter(minor).sort(byS)].slice(0, 8);
  const ong = ev.ongoing.filter(inBox).filter((e) => e.t === 'war').sort(byS).slice(0, 4);
  const ctx = context(y);
  const leadText = lead(d);
  const desc = `${title}: who held which land on the map, the flags they flew, and what happened that year. ${st.length ? 'The largest powers were ' + list(st.slice(0, 3).map((s) => the(s.name))) + '.' : ''}`.trim();
  const powers = st.map((s) => {
    const ab = about(s.name, y) || about(s.flagName, y) || (s.kind !== 'empire' ? about(s.key, y) : null);
    const td = today(s.iso, s.name);
    return `<li class="power">
      <div class="ph">${s.flag ? `<img src="../data/flags/w/${s.flag}.webp" alt="${esc(`Flag of ${s.flagName} in ${fy(y)}`)}" width="45" height="30" loading="lazy" decoding="async">` : ''}
        <div><h3>${esc(s.name)}</h3><p class="meta">${s.kind === 'empire' && s.parts > 1 ? `an empire, ${s.parts} parts drawn here; ` : ''}${fmtArea(s.total)} in all${td ? `; today mostly ${nowFlag(td.iso)} ${esc(td.n)}` : ''}</p></div></div>
      ${ab ? `<p>${esc(ab.text)} <span class="src">${esc(ab.src)}</span></p>` : ''}
      <p class="go"><a href="../?y=${y}&v=flat&c=${encodeURIComponent(s.key)}">${esc(s.name)} on the map</a></p>
    </li>`;
  }).join('\n');
  const peoples = !st.length || st.length < 3 ? info.peoples.slice(0, 10).map((p) => esc(p.n)) : [];
  const evList = (xs) => xs.map((e) => `<li><span class="when">${esc(fdate(e))}</span><span class="what"><b>${esc(e.l)}</b>${e.d ? ` · ${esc(e.d)}` : ''} <span class="kind">${esc(TYPES[e.t] || 'Event')}</span> <a href="../?y=${e.y}&v=flat&e=${encodeURIComponent(e.i)}">On the map</a></span></li>`).join('\n');
  const top = info.states.find((s) => s.key === info.detail) || null;
  const others = (key, val) => Object.entries(manifest).filter(([, m]) => m[key] === val).sort((a, b) => (key === 'region' ? a[1].y - b[1].y : REGIONS.findIndex((x) => x.slug === a[1].region) - REGIONS.findIndex((x) => x.slug === b[1].region)));
  const sameRegion = others('region', r.slug);
  const idx = sameRegion.findIndex(([s]) => s === slug);
  const prev = sameRegion[idx - 1], next = sameRegion[idx + 1];
  const td = top ? today(top.iso, top.name) : null;
  const built = manifest[slug]?.built || new Date().toISOString().slice(0, 10);
  const ld = [
    { '@context': 'https://schema.org', '@type': 'Article', headline: title, description: desc, image: [`${SITE}pages/img/${slug}.webp`], mainEntityOfPage: canonical,
      datePublished: built, dateModified: built, author: { '@type': 'Organization', name: 'GeoHistory', url: SITE }, publisher: { '@type': 'Organization', name: 'GeoHistory', url: SITE },
      about: { '@type': 'Place', name: r.slug === 'world' ? 'World' : r.name.replace(/^The /, '') }, temporalCoverage: String(y) },
    { '@context': 'https://schema.org', '@type': 'BreadcrumbList', itemListElement: [
      { '@type': 'ListItem', position: 1, name: 'GeoHistory', item: SITE },
      { '@type': 'ListItem', position: 2, name: 'Eras and regions', item: `${SITE}pages/index.html` },
      { '@type': 'ListItem', position: 3, name: title, item: canonical }] },
  ];
  return `${head({ title: `${title} · GeoHistory`, desc, canonical, image: `${SITE}pages/img/${slug}.webp`, css: hash('css/page.css'), ld })}
<body>
${topBar('page')}
<main class="wrap era">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="../">Map</a><span aria-hidden="true">/</span><a href="index.html">Eras and regions</a><span aria-hidden="true">/</span><span>${esc(title)}</span></nav>
  <h1>${esc(title)}</h1>
  <p class="sub">${esc(leadText)}</p>
  <p class="actions"><a class="button" href="${mapUrl}">Open ${esc(fy(y))} on the map</a>${prev ? `<a class="button ghost" href="${prev[0]}.html">← ${esc(fy(prev[1].y))}</a>` : ''}${next ? `<a class="button ghost" href="${next[0]}.html">${esc(fy(next[1].y))} →</a>` : ''}</p>
  <figure class="mapfig"><a href="${mapUrl}"><img src="img/${slug}.webp" width="1200" height="750" alt="${esc(`Map of ${r.in} in ${fy(y)}${st.length ? ', showing ' + list(st.slice(0, 5).map((s) => the(s.name))) : ''}`)}" fetchpriority="high"></a>
    <figcaption>${esc(sourceNote(info))} Click the map to explore ${esc(fy(y))}.</figcaption></figure>
  ${adSlot('era-top')}
  ${st.length ? `<section>
    <h2>The powers</h2>
    <p>The largest states and empires${r.slug === 'world' ? '' : ` with land in ${esc(r.in)}`} on the ${esc(fy(info.snapYear))} map, by the area the map draws for them. Each is shown with the flag it flew in ${esc(fy(y))} where one is recorded, and with the country most of its land belongs to today.</p>
    <ol class="powers">
${powers}
    </ol>
  </section>` : ''}
  ${peoples.length ? `<section><h2>Peoples and cultures</h2><p>Much of ${esc(r.in)} is drawn from the world sketch maps as peoples and cultures rather than states: ${list(peoples)}.</p></section>` : ''}
  ${top && info.detail ? `<section class="closeup">
    <figure><img src="img/${slug}-detail.webp" width="600" height="400" alt="${esc(`Close-up of ${top.name} on the map in ${fy(y)}`)}" loading="lazy" decoding="async"></figure>
    <div><h2>Close up: ${esc(top.name)}</h2>
      <p>On the map each state is one solid colour. ${top.flag ? `Under the name of ${esc(top.name)} is the flag it flew in ${esc(fy(y))}` : `No flag is recorded for ${esc(top.name)} in ${esc(fy(y))}, so none is shown`}${td ? `; after the name, the small flag of today's ${esc(td.n)}, the country most of that land is in now` : ''}.</p>
      <p><a href="../?y=${y}&v=flat&c=${encodeURIComponent(top.key)}">Open ${esc(top.name)} in ${esc(fy(y))}</a> for its rulers, what came before and after it, and its events.</p></div>
  </section>` : ''}
  <section>
    <h2>What happened in ${esc(fy(y))}</h2>
    ${evs.length ? `<ul class="evs">\n${evList(evs)}\n</ul>` : `<p>No event in ${esc(r.in)} is recorded for ${esc(fy(y))} in the map's data.</p>`}
    ${ong.length ? `<h3>Still under way</h3><ul class="evs">\n${evList(ong)}\n</ul>` : ''}
    <p class="note">Events from Wikidata and Wikipedia, placed on the map by their recorded place, ranked by how widely they are covered.</p>
  </section>
  ${ctx ? `<section><h2>The wider world, ${esc(ctx.title.replace(/^The /, 'the '))}</h2><p>${esc(ctx.text)} <span class="src">${ctx.verified ? 'curated' : 'curated, unverified'}</span></p></section>` : ''}
  <section class="more">
    <h2>More years and regions</h2>
    <p class="chips">${sameRegion.map(([s, m]) => (s === slug ? `<span aria-current="page">${esc(fy(m.y))}</span>` : `<a href="${s}.html">${esc(fy(m.y))}</a>`)).join('')}</p>
    <p class="chips">${others('y', y).map(([s, m]) => (s === slug ? `<span aria-current="page">${esc(REGIONS.find((x) => x.slug === m.region).name)}</span>` : `<a href="${s}.html">${esc(REGIONS.find((x) => x.slug === m.region).name)}</a>`)).join('')}</p>
  </section>
  ${adSlot('era-bottom')}
  <p class="note">This page is put together from the map's own data: the borders of the ${esc(fy(info.snapYear))} map, flags from Wikimedia Commons by way of Wikidata, descriptions written for GeoHistory (marked curated) or Wikidata's own, events from Wikidata and Wikipedia. Borders before 1886 are approximate. <a href="../about.html">Where the history comes from</a>.</p>
  ${footer}
</main>
</body>
</html>
`;
}

function indexHtml(manifest) {
  const years = [...new Set(Object.values(manifest).map((m) => m.y))].sort((a, b) => a - b);
  const title = 'Eras and regions';
  const desc = 'The world, Europe, the Middle East, Africa, Asia and the Americas in famous years from AD 1 to 2000: maps of who ruled where, with the flags of the time and what happened that year.';
  const rows = years.map((y) => {
    const cards = REGIONS.map((r) => {
      const slug = `${r.slug}-${y < 0 ? -y + 'bc' : y}`;
      if (!manifest[slug]) return '';
      return `<li><a class="tile" href="${slug}.html"><img src="img/${slug}-thumb.webp" width="480" height="300" alt="" loading="lazy" decoding="async"><span>${esc(r.name)}</span></a></li>`;
    }).join('');
    return `<section class="yr"><h2 id="y${y}">${esc(fy(y))}</h2><ul class="tiles">${cards}</ul></section>`;
  }).join('\n');
  return `${head({ title: `${title} · GeoHistory`, desc, canonical: `${SITE}pages/index.html`, image: `${SITE}assets/share.png`, css: hash('css/page.css') })}
<body>
${topBar('index')}
<main class="wrap era">
  <h1>${title}</h1>
  <p class="sub">The map in ${years.length} famous years, region by region: who held which land, the flags they flew, and what happened that year. Every page links into the live map.</p>
  <p class="chips">${years.map((y) => `<a href="#y${y}">${esc(fy(y))}</a>`).join('')}</p>
  ${adSlot('index-top')}
${rows}
  ${footer}
</main>
</body>
</html>
`;
}

function sitemap(manifest) {
  const p = path.join(ROOT, 'sitemap.xml');
  let s = fs.readFileSync(p, 'utf8').replace(/\n  <url><loc>[^<]*\/pages\/[^<]*<\/loc>(?:<lastmod>[^<]*<\/lastmod>)?<\/url>/g, '');
  const urls = [`  <url><loc>${SITE}pages/index.html</loc></url>`, ...Object.entries(manifest).sort().map(([slug, m]) => `  <url><loc>${SITE}pages/${slug}.html</loc><lastmod>${m.built}</lastmod></url>`)];
  s = s.replace('</urlset>', urls.join('\n') + '\n</urlset>');
  fs.writeFileSync(p, s);
}

main().catch((e) => { console.error(e); process.exit(1); });
