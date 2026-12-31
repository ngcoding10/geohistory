// End-to-end check of the main flows in headless Chromium (software WebGL, so allow time).
// Usage: NODE_PATH=$(npm root -g) node tools/e2e.cjs        (starts python3 -m http.server itself)
// Screenshots for a human look go to tools/screens/ (git-ignored).
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

const ROOT = path.join(__dirname, '..');
const PORT = 8765 + (process.pid % 1000);   // parts run side by side
const BASE = `http://127.0.0.1:${PORT}/`;
const SHOTS = path.join(__dirname, 'screens');
let failures = 0;
const ONLY = process.env.E2E_ONLY || '';   // 'phone': only the phone, sheet, fill fallback and asset checks; 'suggest': only the suggestion form and admin page; 'desktop': the rest (the three can run side by side)
const part = (n) => !ONLY || ONLY === 'desktop' || ONLY === 'desktop' + n;
const crypto = require('crypto');
const ok = (cond, msg) => { console.log((cond ? 'PASS ' : 'FAIL ') + msg); if (!cond) failures++; };

async function waitServer() {
  for (let i = 0; i < 50; i++) {
    try { const r = await fetch(BASE); if (r.ok) return; } catch { /* not yet */ }
    await new Promise((r) => setTimeout(r, 200));
  }
  throw new Error('server did not start');
}

async function newPage(browser, viewport) {
  const ctx = await browser.newContext({ viewport, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('requestfailed', (r) => errors.push('request failed: ' + r.url()));
  page.on('response', (r) => { if (r.status() >= 400) errors.push(`HTTP ${r.status()} ${r.url()}`); });
  return { page, errors, ctx };
}

const h1 = (page) => page.locator('#panelBody h1').first().innerText();
const listText = (page) => page.locator('#panelBody .events').first().innerText().catch(() => '');

async function typeYear(page, text) {
  await page.fill('#year', text);
  await page.press('#year', 'Enter');
}

async function waitH1(page, text) {
  await page.waitForFunction((t) => document.querySelector('#panelBody h1')?.textContent === t, text, { timeout: 60000 });
}

async function waitEvents(page) {
  await page.waitForSelector('#panelBody .events li, #panelBody .empty', { timeout: 60000 });
}

// round 30 (in the page): points where, on a change, land of one colour before and after it would take another's
// while it runs, if a state gaining land were held in its label point's old colour over land that was not that colour,
// or a people's land that leaves were laid over the states that covered it
function r30Lib() {
  const bbs = new WeakMap();
  const bbOf = (g) => {
    let b = bbs.get(g);
    if (b) return b;
    b = [Infinity, Infinity, -Infinity, -Infinity];
    for (const p of g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : []) for (const [x, y] of p[0] || []) { b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], y); b[2] = Math.max(b[2], x); b[3] = Math.max(b[3], y); }
    bbs.set(g, b);
    return b;
  };
  const inGeom = (g, x, y) => {
    const b = bbOf(g);
    if (x < b[0] || x > b[2] || y < b[1] || y > b[3]) return false;
    let ins = false;
    for (const p of g.type === 'Polygon' ? [g.coordinates] : g.coordinates) for (const r of p) {
      for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
        const [xi, yi] = r[i], [xj, yj] = r[j];
        if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) ins = !ins;
      }
    }
    return ins;
  };
  // the state drawn at a point (the higher slot where two overlap)
  const topAt = (doc, x, y) => {
    let best = null;
    for (const f of doc.features) {
      const p = f.properties;
      if (p.u === 1 || !(p.k >= 0) || (best && (best.properties.s || 0) >= (p.s || 0))) continue;
      if (inGeom(f.geometry, x, y)) best = f;
    }
    return best;
  };
  const rgb = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
  const dist = (a, b) => { const A = typeof a === 'string' ? rgb(a) : a, B = typeof b === 'string' ? rgb(b) : b; return Math.max(...A.map((v, i) => Math.abs(v - B[i]))); };
  // well inside: the same answer a little way off in each direction
  const inside = (test, x, y, e = 0.6) => test(x, y) && test(x + e, y) && test(x - e, y) && test(x, y + e) && test(x, y - e);
  const grid = (b, fn) => { for (let gx = 0; gx < 9; gx++) for (let gy = 0; gy < 9; gy++) if (fn(b[0] + ((b[2] - b[0]) * (gx + 0.37)) / 9, b[1] + ((b[3] - b[1]) * (gy + 0.61)) / 9) === false) return; };
  // (1) land of a state that gains land, of other colours than its label point had on the old map, before and after
  const cover = (old, doc, d) => {
    const out = [];
    for (const i of d.gained) {
      const f = doc.features[i], l = doc.polities[f.properties.k]?.l, at = l && topAt(old, l[0], l[1]);
      if (!at || at.properties.c === f.properties.c) continue;
      const bad = at.properties.c;
      grid(bbOf(f.geometry), (x, y) => {
        if (!inside((a, b) => inGeom(f.geometry, a, b), x, y)) return;
        const o = topAt(old, x, y), n = topAt(doc, x, y);
        if (!o || !n || dist(o.properties.c, bad) <= 60 || dist(n.properties.c, bad) <= 60) return;
        if (!inside((a, b) => topAt(old, a, b) === o && topAt(doc, a, b) === n, x, y)) return;
        out.push({ x, y, bad, kind: 'cover' });
        return false;
      });
    }
    return out;
  };
  // (2) a state's land over a people's land that leaves, the state the same on both maps
  const under = (old, doc, d) => {
    const out = [], lost = new Set(d.lost);
    for (const i of d.lost) {
      const u = old.features[i];
      if (u.properties.u !== 1) continue;
      grid(bbOf(u.geometry), (x, y) => {
        if (!inside((a, b) => inGeom(u.geometry, a, b), x, y)) return;
        const o = topAt(old, x, y), n = topAt(doc, x, y);
        if (!o || !n || lost.has(old.features.indexOf(o)) || dist(o.properties.c, n.properties.c) > 8 || dist(o.properties.c, u.properties.c) <= 50) return;
        if (!inside((a, b) => topAt(old, a, b) === o && topAt(doc, a, b) === n, x, y)) return;
        out.push({ x, y, bad: u.properties.c, kind: 'under' });
        return false;
      });
    }
    return out;
  };
  return { cover, under, dist };
}
// play from `from` to `to` slowly; at each point found on the first change that has some, read the pixel in every frame
async function r30Run(page, from, to) {
  await page.evaluate((y) => window.__geo.goToYear(y), from);
  await page.waitForFunction(() => !window.__geo.map._run && window.__geo.map.map.loaded(), null, { timeout: 60000 });
  await page.waitForTimeout(800);
  return page.evaluate(async (to) => {
    const G = window.__geo, M = G.map, m = M.map, gl = m.painter.context.gl, L = window.__r30;
    // (names, markers, arrows, the war edge and occupation hatching are not land colour)
    // (shown again at the end: left hidden, the occupations were missing from the checks after this one)
    const hid = [];
    for (const l of m.getStyle().layers) if ((l.type === 'symbol' || l.type === 'circle' || /^(arr|war|occ)/.test(l.id)) && m.getLayoutProperty(l.id, 'visibility') !== 'none') { m.setLayoutProperty(l.id, 'visibility', 'none'); hid.push(l.id); }
    let pts = null;
    const px = new Uint8Array(4);
    const onRender = () => {
      if (!pts) return;
      const cv = m.getCanvas(), r = cv.width / cv.clientWidth, H = gl.drawingBufferHeight;
      for (const p of pts) {
        const q = m.project([p.x, p.y]);
        gl.readPixels(Math.round(q.x * r), Math.round(H - 1 - q.y * r), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
        p.cols.push([px[0], px[1], px[2]]);
      }
    };
    m.on('render', onRender);
    const show0 = M.show;
    M.show = function (id, doc, opts) {
      const old = this._docs?.[this.active];
      if (!pts && old && doc && old !== doc && opts?.dur) {
        const d = this.advanceList(old, doc)?.d;
        const c = d ? [...L.cover(old, doc, d), ...L.under(old, doc, d)] : [];
        if (c.length) pts = c.map((p) => ({ ...p, cols: [] }));   // (read from its first frame: outside a frame the canvas is blank)
      }
      return show0.call(this, id, doc, opts);
    };
    const t = G.travel; t.full = true; t.durScale = 4;
    G.travelTo(to);
    const t0 = performance.now();
    await new Promise((r) => setTimeout(r, 300));
    while ((t.running || M._run) && performance.now() - t0 < 90000) await new Promise((r) => setTimeout(r, 50));
    M.show = show0; m.off('render', onRender); t.durScale = 1;
    for (const id of hid) m.setLayoutProperty(id, 'visibility', 'visible');
    return (pts || []).map((p) => ({ kind: p.kind, bad: p.bad, n: p.cols.length, base: p.cols[0], near: p.cols.filter((c) => L.dist(c, p.bad) <= 24).length, far: L.dist(p.cols[0] || [0, 0, 0], p.bad) > 40 }));
  }, to);
}

// round 31 (in the page): points where an outline blinked round new US states, inside a state whose tint changes,
// and where both years' shapes of an occupation lie
function r31Lib() {
  const bbs = new WeakMap();
  const bbOf = (g) => {
    let b = bbs.get(g);
    if (b) return b;
    b = [Infinity, Infinity, -Infinity, -Infinity];
    for (const p of g.type === 'Polygon' ? [g.coordinates] : g.coordinates) for (const [x, y] of p[0] || []) { b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], y); b[2] = Math.max(b[2], x); b[3] = Math.max(b[3], y); }
    bbs.set(g, b);
    return b;
  };
  const inGeom = (g, x, y) => {
    const b = bbOf(g);
    if (x < b[0] || x > b[2] || y < b[1] || y > b[3]) return false;
    let ins = false;
    for (const p of g.type === 'Polygon' ? [g.coordinates] : g.coordinates) for (const r of p) {
      for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
        const [xi, yi] = r[i], [xj, yj] = r[j];
        if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) ins = !ins;
      }
    }
    return ins;
  };
  const topAt = (doc, x, y) => {
    let best = null;
    for (const f of doc.features) {
      const p = f.properties;
      if (p.u === 1 || !(p.k >= 0) || (best && (best.properties.s || 0) >= (p.s || 0))) continue;
      if (inGeom(f.geometry, x, y)) best = f;
    }
    return best;
  };
  const rgb = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
  const dist = (a, b) => { const A = typeof a === 'string' ? rgb(a) : a, B = typeof b === 'string' ? rgb(b) : b; return Math.max(...A.map((v, i) => Math.abs(v - B[i]))); };
  const around = (test, x, y, e) => test(x, y) && test(x + e, y) && test(x - e, y) && test(x, y + e) && test(x, y - e);
  const grid = (b, n, fn) => { for (let gx = 0; gx < n; gx++) for (let gy = 0; gy < n; gy++) if (fn(b[0] + ((b[2] - b[0]) * (gx + 0.37)) / n, b[1] + ((b[3] - b[1]) * (gy + 0.61)) / n) === false) return; };
  // the US features filled on a date
  const usOn = (fc, d) => fc.features.filter((f) => f.properties.s <= d && f.properties.e >= d && f.properties.t !== 'Other');
  const inUS = (on, x, y) => on.some((f) => inGeom(f.geometry, x, y));
  const usPts = (fc, prev, d) => {
    const before = usOn(fc, prev), now = usOn(fc, d);
    const was = new Set(before.map((f) => f.properties.id + '|' + f.properties.t));
    const fresh = now.filter((f) => !was.has(f.properties.id + '|' + f.properties.t));
    const edge = [], inner = [];
    for (const f of fresh) {
      // on its border, where there is US land all round on both dates (borders inside the US, not its edge)
      for (const p of f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates) {
        const r = p[0], step = Math.max(1, Math.floor(r.length / 16));
        for (let i = 0; i < r.length - 1; i += step) {
          const [x, y] = r[i];
          if (around((a, b) => inUS(before, a, b) && inUS(now, a, b), x, y, 0.25)) edge.push({ x, y, id: f.properties.id, kind: 'edge' });
        }
      }
      // inside a state that was a territory: its tint changes
      if (f.properties.t !== 'State') continue;
      let n = 0;
      grid(bbOf(f.geometry), 7, (x, y) => {
        if (n >= 3) return false;
        if (!around((a, b) => inGeom(f.geometry, a, b), x, y, 0.4)) return;
        const o = before.find((g) => inGeom(g.geometry, x, y));
        if (o?.properties.t !== 'Territory' || !around((a, b) => inGeom(o.geometry, a, b), x, y, 0.4)) return;
        inner.push({ x, y, id: f.properties.id, kind: 'inner' });
        n++;
      });
    }
    return { fresh: fresh.map((f) => f.properties.id), edge, inner };
  };
  // inside both years' shapes of an occupation (margin e degrees), where the map is the same state on both
  const occPts = (old, doc, a, b, max = 8) => {
    const out = [], ba = bbOf(a), bb = bbOf(b);
    const box = [Math.max(ba[0], bb[0]), Math.max(ba[1], bb[1]), Math.min(ba[2], bb[2]), Math.min(ba[3], bb[3])];
    if (box[0] >= box[2] || box[1] >= box[3]) return out;
    grid(box, 9, (x, y) => {
      if (out.length >= max) return false;
      if (!around((p, q) => inGeom(a, p, q) && inGeom(b, p, q), x, y, 0.5)) return;
      const o = topAt(old, x, y), n = topAt(doc, x, y);
      if (!o || !n || dist(o.properties.c, n.properties.c) > 8) return;
      if (!around((p, q) => topAt(old, p, q) === o && topAt(doc, p, q) === n, x, y, 0.5)) return;
      out.push({ x, y, kind: 'occ' });
    });
    return out;
  };
  return { usPts, occPts, dist };
}
// read the mean colour of an 8 x 8 block at each point in every frame drawn (names, markers, arrows and the war
// edge hidden); `setup` (in the page, given the map) returns the points, or null to set them when a change starts
async function r31Run(page, from, to, kind) {
  await page.evaluate((y) => window.__geo.goToYear(y), from);
  await page.waitForFunction((d) => !window.__geo.map._run && window.__geo.map.map.loaded() && (!d || (window.__geo.map._usFC && window.__geo.map.usDate === d)), kind === 'us' ? from * 10000 + 1231 : 0, { timeout: 60000 });
  await page.waitForTimeout(1200);
  const shapes = kind === 'occ' ? await page.evaluate(async () => Promise.all(['germany-france-1917', 'germany-france-1918', 'germany-russian-empire-1917', 'germany-russia-1918'].map((id) => fetch(`data/occupations/${id}.json`).then((r) => r.json()).then((j) => j.g)))) : null;
  return page.evaluate(async ({ to, kind, shapes, from }) => {
    const G = window.__geo, M = G.map, m = M.map, gl = m.painter.context.gl, L = window.__r31;
    const hid = [];
    for (const l of m.getStyle().layers) if ((l.type === 'symbol' || l.type === 'circle' || /^(arr|war)/.test(l.id)) && m.getLayoutProperty(l.id, 'visibility') !== 'none') { m.setLayoutProperty(l.id, 'visibility', 'none'); hid.push(l.id); }
    let pts = null, info = null;
    const px = new Uint8Array(8 * 8 * 4);
    const onRender = () => {
      if (!pts) return;
      const cv = m.getCanvas(), r = cv.width / cv.clientWidth, H = gl.drawingBufferHeight;
      for (const p of pts) {
        const q = m.project([p.x, p.y]), B = p.kind === 'edge' ? 2 : 8;   // (on a border: the pixels on it; inside: a block, the hatching's pattern averaged)
        gl.readPixels(Math.round(q.x * r) - B / 2, Math.round(H - 1 - q.y * r) - B / 2, B, B, gl.RGBA, gl.UNSIGNED_BYTE, px);
        const s = [0, 0, 0];
        for (let i = 0; i < B * B; i++) for (let k = 0; k < 3; k++) s[k] += px[i * 4 + k];
        p.cols.push(s.map((v) => Math.round(v / (B * B))));
      }
    };
    m.on('render', onRender);
    const show0 = M.show;
    if (kind === 'us') {
      const yd = (y) => y * 10000 + 1231;
      info = L.usPts(M._usFC, yd(from), yd(to));
      pts = [...info.edge, ...info.inner].map((p) => ({ ...p, cols: [] }));
      m.triggerRepaint();
    } else {
      M.show = function (id, doc, opts) {
        const old = this._docs?.[this.active];
        if (!pts && old && doc && old !== doc && opts?.dur) pts = [...L.occPts(old, doc, shapes[0], shapes[1]), ...L.occPts(old, doc, shapes[2], shapes[3])].map((p) => ({ ...p, cols: [] }));
        return show0.call(this, id, doc, opts);
      };
    }
    // (durScale does not stretch the US fade: main.js gives it 0.75 s at most, two frames of the software renderer,
    // and now and then neither fell between the two colours: it is slowed down here)
    const us0 = M.setUSDate;
    if (kind === 'us') M.setUSDate = function (d, sel, o) { return us0.call(this, d, sel, o?.dur ? { ...o, dur: o.dur * 5 } : o); };
    const t = G.travel; t.full = true; t.durScale = 4;
    G.travelTo(to);
    const t0 = performance.now();
    await new Promise((r) => setTimeout(r, 300));
    while ((t.running || M._run) && performance.now() - t0 < 90000) await new Promise((r) => setTimeout(r, 50));
    await new Promise((r) => setTimeout(r, 1500));   // (the US fade and the occupations' ends may outlast the change)
    M.show = show0; M.setUSDate = us0; m.off('render', onRender); t.durScale = 1;
    for (const id of hid) m.setLayoutProperty(id, 'visibility', 'visible');
    const luma = (c) => 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2];
    return {
      fresh: info?.fresh,
      pts: (pts || []).map((p) => {
        const c = p.cols, a = c[0], z = c[c.length - 1], Ls = c.map(luma);
        return {
          kind: p.kind, id: p.id, n: c.length, a, z,
          dip: c.length ? Math.round(Math.min(Ls[0], Ls[Ls.length - 1]) - Math.min(...Ls)) : 0,
          mid: c.filter((x) => L.dist(x, a) > 6 && L.dist(x, z) > 6).length,
          back: c.length ? Math.max(0, ...c.map((x, i) => L.dist(x, z) - Math.min(...c.slice(0, i + 1).map((y) => L.dist(y, z))))) : 0,
          dev: c.length ? Math.max(...c.map((x) => L.dist(x, a))) : 0,
        };
      }),
    };
  }, { to, kind, shapes, from });
}

// round 32 (in the page): points on the borders round land that a change holds in its old colour until its moment,
// away from land an advance sweeps (its front and the cover of the border it overruns are drawn there on purpose)
function r32Lib() {
  const bbs = new WeakMap();
  const bbOf = (g) => {
    let b = bbs.get(g);
    if (b) return b;
    b = [Infinity, Infinity, -Infinity, -Infinity];
    for (const p of g.type === 'Polygon' ? [g.coordinates] : g.coordinates) for (const [x, y] of p[0] || []) { b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], y); b[2] = Math.max(b[2], x); b[3] = Math.max(b[3], y); }
    bbs.set(g, b);
    return b;
  };
  const inGeom = (g, x, y) => {
    const b = bbOf(g);
    if (x < b[0] || x > b[2] || y < b[1] || y > b[3]) return false;
    let ins = false;
    for (const p of g.type === 'Polygon' ? [g.coordinates] : g.coordinates) for (const r of p) {
      for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
        const [xi, yi] = r[i], [xj, yj] = r[j];
        if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) ins = !ins;
      }
    }
    return ins;
  };
  const rgb = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
  const dist = (a, b) => { const A = typeof a === 'string' ? rgb(a) : a, B = typeof b === 'string' ? rgb(b) : b; return Math.max(...A.map((v, i) => Math.abs(v - B[i]))); };
  const near = (gs, x, y, e) => gs.some((g) => [[0, 0], [e, 0], [-e, 0], [0, e], [0, -e], [e, e], [-e, e], [e, -e], [-e, -e]].some(([dx, dy]) => inGeom(g, x + dx, y + dy)));
  const held = (doc, d, swept) => {
    const out = [];
    for (const i of d.gained) {
      if (!d.oc?.has(i) || !(d.t.get('n' + i) > 0)) continue;
      for (const ol of doc.outlines || []) {
        if (ol.properties.fi !== i || ol.properties.e !== 'b') continue;
        for (const line of ol.geometry.coordinates) {
          const step = Math.max(1, Math.floor(line.length / 6));
          for (let k = step; k < line.length - 1; k += step) if (!near(swept, line[k][0], line[k][1], 1)) out.push({ x: line[k][0], y: line[k][1], i });
        }
      }
    }
    return out;
  };
  return { held, dist };
}
// play from `from` to `to` slowly; at the points found on the first change that has some, read a 2 x 2 block in
// every frame (names, markers, arrows, the war edge and occupation hatching hidden; shown again at the end)
async function r32Run(page, from, to) {
  await page.evaluate((y) => window.__geo.goToYear(y), from);
  await page.waitForFunction(() => !window.__geo.map._run && window.__geo.map.map.loaded(), null, { timeout: 60000 });
  await page.waitForTimeout(800);
  return page.evaluate(async (to) => {
    const G = window.__geo, M = G.map, m = M.map, gl = m.painter.context.gl, L = window.__r32;
    const hid = [];
    for (const l of m.getStyle().layers) if ((l.type === 'symbol' || l.type === 'circle' || /^(arr|war|occ)/.test(l.id)) && m.getLayoutProperty(l.id, 'visibility') !== 'none') { m.setLayoutProperty(l.id, 'visibility', 'none'); hid.push(l.id); }
    let pts = null;
    const px = new Uint8Array(16);
    const onRender = () => {
      if (!pts) return;
      const cv = m.getCanvas(), r = cv.width / cv.clientWidth, H = gl.drawingBufferHeight;
      for (const p of pts) {
        const q = m.project([p.x, p.y]);
        gl.readPixels(Math.round(q.x * r) - 1, Math.round(H - 1 - q.y * r) - 1, 2, 2, gl.RGBA, gl.UNSIGNED_BYTE, px);
        p.cols.push([0, 1, 2].map((k) => Math.round((px[k] + px[4 + k] + px[8 + k] + px[12 + k]) / 4)));
      }
    };
    m.on('render', onRender);
    const show0 = M.show;
    M.show = function (id, doc, opts) {
      const old = this._docs?.[this.active];
      if (!pts && old && doc && old !== doc && opts?.dur) {
        const al = this.advanceList(old, doc), d = al?.d;
        const swept = al?.items.length ? this._sweepOf(al).pieces.map((pc) => old.features[pc.i].geometry) : [];
        const cv = m.getCanvas();
        const c = d ? L.held(doc, d, swept).filter((p) => { const q = m.project([p.x, p.y]); return q.x > 4 && q.y > 4 && q.x < cv.clientWidth - 4 && q.y < cv.clientHeight - 4; }) : [];
        if (c.length) pts = c.slice(0, 60).map((p) => ({ ...p, cols: [] }));
      }
      return show0.call(this, id, doc, opts);
    };
    const t = G.travel; t.full = true; t.durScale = 4;
    G.travelTo(to);
    const t0 = performance.now();
    await new Promise((r) => setTimeout(r, 300));
    while ((t.running || M._run) && performance.now() - t0 < 90000) await new Promise((r) => setTimeout(r, 50));
    M.show = show0; m.off('render', onRender); t.durScale = 1;
    for (const id of hid) m.setLayoutProperty(id, 'visibility', 'visible');
    return (pts || []).map((p) => {
      const c = p.cols, a = c[0], z = c[c.length - 1];
      return { i: p.i, n: c.length, a, z, same: a && z ? L.dist(a, z) : 999, ex: c.length ? Math.max(...c.map((x) => Math.min(L.dist(x, a), L.dist(x, z)))) : 0 };
    });
  }, to);
}
(async () => {
  const server = spawn('python3', ['-m', 'http.server', String(PORT), '--bind', '127.0.0.1'], { cwd: ROOT, stdio: 'ignore' });
  fs.mkdirSync(SHOTS, { recursive: true });
  let browser;
  try {
    await waitServer();
    browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });

    // ---------------- desktop ----------------
    if (part(1)) {   // the desktop checks are in five parts, each with a page of its own (E2E_ONLY=desktop3 runs only the third)
    const { page, errors } = await newPage(browser, { width: 1280, height: 800 });
    await page.goto(BASE + '?y=1700');
    await waitH1(page, 'The world in 1700');
    await page.waitForFunction(() => window.__geo?.state.snapDoc, null, { timeout: 60000 });
    ok(!(await page.locator('#mapStatus.error').count()), 'map started (WebGL available)');

    await typeYear(page, '1776');
    await waitH1(page, 'The world in 1776');
    await waitEvents(page);
    const badge = await page.locator('#badge').innerText();
    ok(/^Borders in 1776 \(approximate\)/.test(badge), `1776 has its own border map (badge "${badge}")`);
    const snap1776 = await page.evaluate(() => { const d = window.__geo.state.snapDoc; return { src: d.src, n: d.polities.length, usa: d.polities.some((p) => /United States/.test(p.n)), under: d.polities.filter((p) => p.under).length }; });
    ok(snap1776.src === 'clio' && snap1776.n > 100 && snap1776.usa, `the 1776 map comes from Cliopatria and shows the United States (${snap1776.n} territories, ${snap1776.under} from the older sketch map)`);
    // the full list, so a lower-ranked headline still counts
    if (await page.locator('#panelBody .more').count()) await page.locator('#panelBody .more').first().click();
    ok(/Context: the 1770s/i.test(await page.locator('#panelBody').innerText()), 'the 1776 panel has the curated summary of the 1770s, under its own heading');
    const t1776 = await listText(page);
    ok(/Declaration of Independence/.test(t1776), '1776 list contains the Declaration of Independence');
    await page.screenshot({ path: path.join(SHOTS, 'desktop-1776.png') });

    // step 1773 -> 1776, the list changes every year
    await typeYear(page, '1773');
    await waitH1(page, 'The world in 1773');
    await waitEvents(page);
    let prev = await listText(page);
    ok(/Boston Tea Party/.test(prev), '1773 list contains the Boston Tea Party');
    for (const y of [1774, 1775, 1776]) {
      await page.focus('#slider'); await page.keyboard.press('ArrowRight');
      await waitH1(page, `The world in ${y}`);
      await waitEvents(page);
      await page.waitForTimeout(300);
      const cur = await listText(page);
      ok(cur && cur !== prev, `the Right arrow on the timeline steps to ${y} and changes the event list`);
      prev = cur;
    }
    ok(/Lexington and Concord|Bunker Hill/.test(await (async () => { await typeYear(page, '1775'); await waitH1(page, 'The world in 1775'); await waitEvents(page); return listText(page); })()), '1775 has Lexington and Concord or Bunker Hill');

    // a full date highlights that day
    await typeYear(page, '4 July 1776');
    await waitH1(page, 'The world in 1776');
    await waitEvents(page);
    const today = await page.locator('#panelBody .ev.today').first().innerText().catch(() => '');
    ok(/Declaration of Independence/.test(today), '"4 July 1776" highlights the Declaration');

    // famous items that the first round missed, and approximate dates
    await typeYear(page, '1969');
    await waitH1(page, 'The world in 1969');
    await waitEvents(page);
    if (await page.locator('#panelBody .more').count()) await page.locator('#panelBody .more').first().click();
    ok(/Apollo 11/.test(await listText(page)), '1969 list contains Apollo 11');
    await typeYear(page, '1215');
    await waitH1(page, 'The world in 1215');
    await waitEvents(page);
    if (await page.locator('#panelBody .more').count()) await page.locator('#panelBody .more').first().click();
    ok(/Magna Carta/.test(await listText(page)), '1215 list contains Magna Carta');

    // BC years
    await typeYear(page, '44 BC');
    await waitH1(page, 'The world in 44 BC');
    ok(/^Borders in 44 BC \(approximate\)/.test(await page.locator('#badge').innerText()), '44 BC has a Cliopatria map (badge "Borders in 44 BC (approximate)")');
    const snap44 = await page.evaluate(() => { const d = window.__geo.state.snapDoc; return { src: d.src, rome: d.polities.some((p) => /Roman Republic/.test(p.n)), under: d.polities.filter((p) => p.under).length, feats: d.features.length }; });
    ok(snap44.src === 'clio' && snap44.rome && snap44.under > 5, `the 44 BC map shows the Roman Republic and ${snap44.under} territories from the older sketch map (${snap44.feats} outlines)`);
    await typeYear(page, '-44');
    await waitH1(page, 'The world in 44 BC');
    ok(new URL(page.url()).searchParams.get('y') === '-44', '"-44" is 44 BC and the URL says y=-44');

    // before 1700 Cliopatria is used too; before 3400 BC the coarse snapshots remain
    await typeYear(page, '1660');
    await waitH1(page, 'The world in 1660');
    ok(/^Borders in 1660 \(approximate\)/.test(await page.locator('#badge').innerText()), '1660 has a Cliopatria map (badge "Borders in 1660 (approximate)")');
    await typeYear(page, '1453');
    await waitH1(page, 'The world in 1453');
    await page.waitForFunction(() => window.__geo.state.snapDoc?.src === 'clio' && window.__geo.state.snapDoc.year <= 1453 && window.__geo.state.snapDoc.year > 1400, null, { timeout: 60000 });
    const n1453 = await page.evaluate(() => window.__geo.state.snapDoc.polities.map((p) => p.n).join('|'));
    ok(/Ottoman/.test(n1453) && /Ming/.test(n1453) && /Inca/.test(n1453), 'the 1453 map has the Ottoman Empire, the Ming and the Inca');
    await typeYear(page, '5000 BC');
    await waitH1(page, 'The world in 5,000 BC');
    ok(/^Borders as of 5,000 BC/.test(await page.locator('#badge').innerText()), '5000 BC, before Cliopatria starts, uses the 5000 BC snapshot');
    // borders change between nearby years in the yearly range: Poland is on the 1790 map and gone from 1800
    const names = async (y) => { await typeYear(page, String(y)); await waitH1(page, `The world in ${y}`); await page.waitForFunction((yy) => { const d = window.__geo.state.snapDoc; return d && d.year <= yy && window.__geo.state.snap?.y === d.year && window.__geo.state.year === yy; }, y, { timeout: 60000 }); return page.evaluate(() => window.__geo.state.snapDoc.polities.map((p) => p.n).join('|')); };
    const n1790 = await names(1790);
    const n1800 = await names(1800);
    ok(/Polish/.test(n1790) && !/Polish-Lithuanian/.test(n1800), 'Poland-Lithuania is on the 1790 map and gone from the 1800 map');
    const n1860 = await names(1860);
    const n1872 = await names(1872);
    ok(!/German Empire/.test(n1860) && /German Empire/.test(n1872), 'the German Empire is absent in 1860 and present in 1872');
    await page.click('#badge');
    ok(/Cliopatria/.test(await page.locator('#badgeInfo').innerText()), 'the badge explains that the map is derived from Cliopatria and approximate');
    await page.click('#badge');

    // the dated borders, the change strip, colonies
    await typeYear(page, '1914');
    await waitH1(page, 'The world in 1914');
    ok(/^Borders on 1 July 1914/.test(await page.locator('#badge').innerText()), '1914 uses dated borders (badge "Borders on 1 July 1914")');
    await typeYear(page, '1772');
    await waitH1(page, 'The world in 1772');
    await page.waitForSelector('.strip', { timeout: 30000 }).catch(() => {});
    ok(/Poland/.test(await page.locator('#panelBody').innerText()), '1772 "What changed this year" names the partition of Poland');

    // after the last dated map (2019) it stands, not the older sketch map of 2010 (Zaire, no South Sudan)
    await typeYear(page, '2024');
    await waitH1(page, 'The world in 2024');
    await page.waitForFunction(() => window.__geo?.state.year === 2024 && window.__geo.state.snapDoc?.polities.some((p) => p.n === 'South Sudan'), null, { timeout: 60000 }).catch(() => {});
    await page.waitForFunction(() => /Crimea/.test(document.querySelector('#panelBody').innerText), null, { timeout: 30000 }).catch(() => {});
    const m24 = await page.evaluate(() => ({ n: window.__geo.state.snapDoc.polities.map((p) => p.n), badge: document.querySelector('#badge').textContent, t: document.querySelector('#panelBody').innerText }));
    ok(/^Borders on 1 July 2019/.test(m24.badge) && m24.n.includes('DR Congo') && m24.n.includes('South Sudan') && !m24.n.includes('Zaire') && /by Russia: Crimea/.test(m24.t),
      `2024 shows the last dated map (badge "${m24.badge}": DR Congo and South Sudan, no Zaire), and the year panel lists Crimea as annexed by Russia`);

    // click a territory on the map
    await typeYear(page, '1776');
    await waitH1(page, 'The world in 1776');
    await page.waitForTimeout(1500);
    const pt = await page.evaluate(() => { const p = window.__geo.map.map.project([90, 60]); return { x: p.x, y: p.y }; });
    const box = await page.locator('#map').boundingBox();
    await page.mouse.click(box.x + pt.x, box.y + pt.y);
    await page.waitForFunction(() => document.querySelector('#panelBody .kicker')?.textContent === 'Territory', null, { timeout: 30000 }).catch(() => {});
    const terr = await h1(page);
    ok((await page.locator('#panelBody .kicker').first().textContent()) === 'Territory', `clicking the map opens a territory panel ("${terr}")`);
    await page.waitForSelector('#panelBody h2', { timeout: 30000 });
    await page.screenshot({ path: path.join(SHOTS, 'desktop-territory.png') });

    // fuzzy search
    await page.click('#q');
    await page.fill('#q', 'ottomon');
    await page.waitForSelector('#results li[data-i]', { timeout: 30000 });
    const res = await page.locator('#results').innerText();
    ok(/Ottoman Empire/.test(res), 'fuzzy search "ottomon" finds the Ottoman Empire');
    await page.locator('#results li', { hasText: /^Ottoman Empire\s*Territory/ }).first().click();
    await waitH1(page, 'Ottoman Empire');
    ok(true, 'choosing it opens the Ottoman Empire panel');
    await page.waitForSelector('#panelBody p.about', { timeout: 30000 }).catch(() => {});
    ok(/Anatolia/.test(await page.locator('#panelBody p.about').first().innerText().catch(() => '')), 'the Ottoman Empire panel shows the curated description, tagged as curated');
    for (const q of ['prusia', 'constantinopel']) {
      await page.fill('#q', q);
      await page.waitForSelector('#results li[data-i]', { timeout: 30000 }).catch(() => {});
      const r = await page.locator('#results').innerText();
      ok(/Prussia|Constantinople/.test(r), `fuzzy search "${q}" finds something (${r.split('\n')[0]})`);
    }
    // states drawn only on the filled land of the dated years (tools/build_dated_fill.py, tools/map_patch.py), by an alias too,
    // and a small territory the maps have had since December 2026
    for (const [q, want] of [['mahdist sudan', /Mahdist State/], ['free territory of trieste', /Free Territory of Trieste/], ['tannu tuva', /Tannu Tuva/]]) {
      await page.fill('#q', q);
      await page.waitForSelector('#results li[data-i]', { timeout: 30000 }).catch(() => {});
      const r = await page.locator('#results').innerText();
      ok(want.test(r), `search "${q}" finds ${want.source} (${r.split('\n')[0]})`);
    }
    await page.keyboard.press('Escape');

    // URL round trip
    const url = page.url();
    const before = { h: await h1(page), y: await page.inputValue('#year') };
    ok(/[?&]c=/.test(url) && /[?&]y=/.test(url), `URL holds year and territory (${new URL(url).search})`);
    await page.goto(url);
    await waitH1(page, before.h);
    ok((await page.inputValue('#year')) === before.y, `reload keeps the view (${before.h}, ${before.y})`);

    // ---- round 3: ranking, year-article text, rulers, map notes, aliases, US fills ----
    await page.goto(BASE + '?y=1453');
    await waitH1(page, 'The world in 1453');
    await waitEvents(page);
    const first1453 = await page.locator('#panelBody ul.events li .t').first().innerText();
    ok(/^Fall of Constantinople/.test(first1453), `the 1453 list starts with the fall of Constantinople ("${first1453}")`);
    const top5 = async (y) => { await page.goto(BASE + '?y=' + y); await waitH1(page, 'The world in ' + (y < 0 ? -y + ' BC' : y)); await waitEvents(page); return (await page.locator('#panelBody ul.events li .t').allInnerTexts()).slice(0, 5).join(' | '); };
    for (const [y, re] of [[1066, /Battle of Hastings/], [1688, /Glorious Revolution/], [1861, /American Civil War/], [1911, /Xinhai Revolution/], [1941, /Pearl Harbor/],
      [1054, /Schism/], [1096, /First Crusade/], [1337, /Hundred Years/], [1521, /Tenochtitlan/], [1618, /Thirty Years/], [1865, /Abraham Lincoln/], [1929, /Wall Street/]]) {
      const t5 = await top5(y);
      ok(re.test(t5), `top five of ${y} include ${re.source} (${t5.slice(0, 110)})`);
    }
    // a year-article event: the title, with Wikipedia's sentence under it and the licence in its panel
    await page.goto(BASE + '?y=-44');
    await waitH1(page, 'The world in 44 BC');
    await waitEvents(page);
    const unv = page.locator('#panelBody ul.events li', { hasText: 'unverified' }).first();
    ok(await unv.count() > 0, '44 BC lists unverified sentences from the year article');
    await unv.locator('button').click();
    await page.waitForFunction(() => /CC BY-SA 4\.0/.test(document.querySelector('#panelBody')?.innerText || ''), null, { timeout: 30000 }).catch(() => {});
    const evText = await page.locator('#panelBody').innerText();
    ok(/Text from Wikipedia's article for this year/.test(evText) && /CC BY-SA 4\.0/.test(evText) && /unverified/.test(evText), 'its panel credits Wikipedia (CC BY-SA 4.0) and says the date is unverified');
    // rulers attached from Wikidata and from the curated lists
    await page.goto(BASE + '?y=100&c=' + encodeURIComponent('Roman Empire'));
    await waitH1(page, 'Roman Empire');
    await page.waitForFunction(() => /In office in 100/.test(document.querySelector('#panelBody')?.innerText || ''), null, { timeout: 30000 }).catch(() => {});
    ok(/Trajan/.test(await page.locator('#panelBody').innerText()), 'the Roman Empire panel in 100 names Trajan');
    await page.goto(BASE + '?y=1700&c=' + encodeURIComponent('Qing Dynasty'));
    await waitH1(page, 'Qing Dynasty');
    await page.waitForFunction(() => /In office in 1700/.test(document.querySelector('#panelBody')?.innerText || ''), null, { timeout: 30000 }).catch(() => {});
    const qing = await page.locator('#panelBody').innerText();
    ok(/Kangxi Emperor/.test(qing) && /curated/i.test(qing), 'the Qing panel in 1700 names the Kangxi Emperor, tagged curated');
    ok(/Also called/i.test(qing) && /Manchu Empire/.test(qing), 'the Qing panel lists its aliases (Manchu Empire)');
    ok(/Cliopatria gives this shape for/.test(qing) && !/undefined|Drawn with these borders/.test(qing), 'the Qing panel in 1700 says which years Cliopatria gives its shape for (not the dates of the yearly maps)');
    await page.goto(BASE + '?y=1680&c=' + encodeURIComponent('Kingdom of Scotland'));
    await waitH1(page, 'Kingdom of Scotland');
    const scot = await page.locator('#panelBody').innerText();
    ok(/drawn again for 1660 to 1706/.test(scot), 'Scotland is a kingdom of its own on the map of 1680 (Cliopatria merges it into England), and its panel says where the outline comes from');
    // Cliopatria rows that hold more than one state, or whose label point fell in a colony (curated/clio_parts.json)
    const labelsAt = async (y) => {
      await page.goto(BASE + '?y=' + y);
      await waitH1(page, 'The world in ' + y);
      await page.waitForFunction((yy) => window.__geo?.state.year === yy && window.__geo.state.snapDoc && window.__geo.map?.ready, y, { timeout: 60000 });
      await page.waitForTimeout(600);
      return page.evaluate(() => window.__geo.state.snapDoc.polities.map((p) => ({ n: p.n, l: p.l })));
    };
    const p1700 = await labelsAt(1700);
    const dutch = p1700.find((p) => p.n === 'Dutch Republic');
    ok(dutch && dutch.l[0] > 0 && dutch.l[1] > 50, `1700: the Dutch Republic's name sits in the Netherlands, not in Suriname (${dutch && dutch.l})`);
    const p1640 = await labelsAt(1640);
    const nn = p1640.find((p) => p.n === 'New Netherland');
    ok(p1640.some((p) => p.n === 'Dutch Brazil') && nn && nn.l[1] > 35, `1640: Dutch Brazil is drawn under its own name and New Netherland's name sits on the Hudson (${nn && nn.l})`);
    const p1460 = await labelsAt(1460);
    ok(p1460.some((p) => p.n === 'County of Gorizia') && !p1460.some((p) => p.n === 'Duchy of Styria'), '1460: the shape around Gorizia is the County of Gorizia, not a Duchy of Styria drawn in Friuli');
    // today's countries keep a piece that is a twentieth of their land or more (tools/build_borders.py)
    const modern = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'base', 'modern.json'), 'utf8')).features;
    const inRing = (r, x, y) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { if ((r[i][1] > y) !== (r[j][1] > y) && x < ((r[j][0] - r[i][0]) * (y - r[i][1])) / (r[j][1] - r[i][1]) + r[i][0]) c = !c; } return c; };
    const isoAt = (x, y) => modern.find((f) => (f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates).some((pl) => inRing(pl[0], x, y) && !pl.slice(1).some((h) => inRing(h, x, y))))?.properties.iso;
    ok(isoAt(34.45, 31.5) === 'PS' && isoAt(113.95, 22.26) === 'HK', `today's map: Gaza City is in Palestine and Lantau in Hong Kong (${isoAt(34.45, 31.5)}, ${isoAt(113.95, 22.26)})`);
    // today's map keeps the recognised border where the yearly maps do and hatch the occupation (tools/modern_patch.py)
    // an event by its year and id: the block file is looked up in the index (the blocks are cut again as events are added)
    const evBlocks = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'events', 'index.json'), 'utf8')).blocks;
    const evOf = (year, id) => JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'events', evBlocks.find((b) => year >= b.a && year < b.b).f), 'utf8')).events.find((e) => e.i === id);
    const yalta = evOf(1945, 'Q161227');
    ok(isoAt(34.1, 44.95) === 'UA' && isoAt(35.69, 32.99) === 'SY' && isoAt(35.53, 32.79) === 'IL' && yalta?.mc === 'UA',
      `today's map: Simferopol is in Ukraine, Katzrin on the Golan Heights in Syria, Tiberias in Israel, and the Yalta Conference is today in Ukraine (${isoAt(34.1, 44.95)}, ${isoAt(35.69, 32.99)}, ${isoAt(35.53, 32.79)}, ${yalta?.mc})`);
    // territories the 1:50m map leaves out ('area' rules): an event there has the territory's country, not the neighbour's
    const evIn = (year, id) => evOf(year, id)?.mc;
    const enclaves = [evIn(1779, 'Q815145'), evIn(1415, 'Q2888296'), evIn(1497, 'Q556776'), evIn(1909, 'Q3027801')];
    ok(enclaves.join() === 'GB,ES,ES,MA',
      `today's map: the Great Siege of Gibraltar is today in the United Kingdom, the conquests of Ceuta and Melilla in Spain, the Battle of Wolf Ravine near Melilla in Morocco (${enclaves.join(', ')})`);
    // an empire renamed in a year that keeps the year before's border map (Cliopatria's map of 1564 serves 1569, when
    // Poland and Lithuania under the Jagiellons become the Polish–Lithuanian Commonwealth): the name on the map
    // follows the year (round 21: the map was not sent again, its signature took in the groups but not their names)
    // (the names of empires: a member's own name, a row of the map, is a label too)
    const mapNames = () => page.evaluate(() => window.__geo.map.map.querySourceFeatures('labels').filter((f) => f.properties.t === 'e').map((f) => f.properties.n));
    const PLC = 'Polish–Lithuanian Commonwealth', JAG = 'Poland and Lithuania (Jagiellon union)';
    await page.goto(BASE + '?y=1568');
    await waitH1(page, 'The world in 1568');
    await page.waitForFunction(() => window.__geo?.state.snapDoc && window.__geo.map?.ready && window.__geo.map.map.querySourceFeatures('labels').length > 20, null, { timeout: 60000 }).catch(() => {});
    const n1568 = await mapNames();
    await page.evaluate(() => window.__geo.goToYear(1569));
    await waitH1(page, 'The world in 1569');
    await page.waitForFunction((n) => window.__geo.map.map.querySourceFeatures('labels').some((f) => f.properties.t === 'e' && f.properties.n === n), PLC, { timeout: 15000 }).catch(() => {});
    const n1569 = await mapNames();
    ok(n1568.includes(JAG) && n1569.includes(PLC) && !n1569.includes(JAG),
      `stepping from 1568 to 1569 (the same border map) renames Poland and Lithuania the Polish–Lithuanian Commonwealth on the map (${n1568.includes(JAG)}, ${n1569.includes(PLC)}, ${n1569.includes(JAG)})`);
    await page.goto(BASE + '?y=1800&c=' + encodeURIComponent('Danish India'));
    await waitH1(page, 'Danish India');
    await page.waitForFunction(() => /map note/.test(document.querySelector('#panelBody')?.innerText || ''), null, { timeout: 30000 }).catch(() => {});
    ok(/Serampore/.test(await page.locator('#panelBody').innerText()), 'the Danish India panel in 1800 carries the map note about Serampore and Calcutta');
    // China: the leased-ports note while it applies, with all six of its articles by title; Hong Kong and Macau are drawn
    // apart, each with its own note, until China took them back
    const cnNotes = async (y, c = 'China') => {
      await page.goto(BASE + `?y=${y}&c=${encodeURIComponent(c)}`);
      await waitH1(page, c);
      await page.waitForFunction(() => document.querySelector('#panelBody p.note'), null, { timeout: 15000 }).catch(() => {});
      return page.evaluate(() => [...document.querySelectorAll('#panelBody p.note')].map((e) => e.innerText).filter((t) => /^map note/.test(t)));
    };
    const cn1900 = await cnNotes(1900), hk1900 = await cnNotes(1900, 'Hong Kong'), mo1998 = await cnNotes(1998, 'Macau');
    const ports = cn1900.find((t) => /Kiautschou Bay/.test(t)) || '';
    ok(/Sources: Kiautschou Bay Leased Territory, Siege of Tsingtao, British Weihaiwei, Guangzhouwan, Convention for the Lease of the Liaotung Peninsula, Treaty of Portsmouth$/.test(ports.trim()),
      `the China panel in 1900 has the leased-ports note with its six sources by title (${cn1900.length} notes; ${ports.slice(-120)})`);
    ok(hk1900.some((t) => /British colony from 1841/.test(t)) && mo1998.some((t) => /Portuguese rule/.test(t)),
      `Hong Kong in 1900 and Macau in 1998 are territories of their own, each with its note (${hk1900.length}, ${mo1998.length})`);
    const cn98 = await page.evaluate(async () => { const n = (y) => window.__geo.goToYear(y).then(() => 0); await n(1998); const d = window.__geo.state.snapDoc; return d.polities.map((p) => p.n).filter((x) => /Hong Kong|Macau/.test(x)); }).catch((e) => [String(e)]);
    ok(!cn98.includes('Hong Kong') && cn98.includes('Macau'), `1998: Hong Kong is in China again, Macau not yet (${cn98.join(', ')})`);
    await page.click('#q');
    await page.fill('#q', 'Manchu Empire');
    await page.waitForSelector('#results li[data-i]', { timeout: 30000 });
    ok(/Qing Dynasty/.test(await page.locator('#results').innerText()), 'searching "Manchu Empire" finds the Qing Dynasty through the alias table');
    await page.keyboard.press('Escape');
    // US states and territories are filled from 1783 to 1912
    const usFill = async (y) => { await page.goto(BASE + '?y=' + y); await waitH1(page, 'The world in ' + y); await page.waitForFunction(() => window.__geo?.map?.usDate != null, null, { timeout: 60000 }); await page.waitForTimeout(800); return page.evaluate(() => { const m = window.__geo.map.map; return { fill: JSON.stringify(m.getPaintProperty('us-fill', 'fill-color')), n: m.querySourceFeatures('us').length }; }); };
    const us1850 = await usFill(1850);
    const us1950 = await usFill(1950);
    ok(/Unorganized Territory/.test(us1850.fill) && !/Unorganized Territory/.test(us1950.fill), 'US states and territories are filled by status in 1850 and are outlines only in 1950');

    await page.goto(BASE + '?y=1750&col=VA');
    await waitH1(page, 'Colony of Virginia');
    ok(true, 'colony panel opens from the URL (Colony of Virginia, 1750)');

    // ---- round 4: what a look at the map by eye turned up ----
    const polAt = async (y) => { await page.goto(BASE + '?y=' + y); await waitH1(page, 'The world in ' + (y < 0 ? (-y).toLocaleString('en-US') + ' BC' : y)); await page.waitForFunction((yy) => window.__geo?.state.year === yy && window.__geo.state.snapDoc && window.__geo.map?.ready, y, { timeout: 60000 }); await page.waitForTimeout(600); return page.evaluate(() => window.__geo.state.snapDoc.polities.map((p) => ({ n: p.n, s: p.s || '', u: !!p.under }))); };
    const layers = await page.evaluate(() => { const m = window.__geo.map.map; const ids = m.getStyle().layers.map((l) => l.id); return { u: ids.indexOf('ufillA'), f: ids.indexOf('fill0A'), ul: ids.includes('lbl-people') && ids.includes('lbl-region'), usl: m.getLayer('us-label').source }; });
    ok(layers.u >= 0 && layers.u < layers.f && layers.ul, 'sketch-map territories have their own fill below the states and their own label layers');
    ok(layers.usl === 'us-lbl', 'US state names come from one label point per state');
    const p1914 = await polAt(1914);
    ok(p1914.some((p) => p.n === 'French Sudan') && !p1914.some((p) => p.n === 'Mali') && p1914.some((p) => p.n === 'Belgian Congo'), '1914 uses colonial names (French Sudan, Belgian Congo), not the names of today\'s countries');
    const p1930 = await polAt(1930);
    const zan = p1930.find((p) => p.n === 'Zanzibar'), tan = p1930.find((p) => p.n === 'Tanganyika');
    ok(zan && /United Kingdom/.test(zan.s) && tan && /United Kingdom/.test(tan.s), `1930: Zanzibar and Tanganyika are British ("${zan?.s}", "${tan?.s}")`);
    const p1942 = await polAt(1942);
    await page.waitForFunction(() => /see note/.test(document.querySelector('#badge').textContent), null, { timeout: 20000 }).catch(() => {});
    await waitEvents(page);   // the panel is complete (it loads the year's notes, summaries and events one after another)
    ok(/see note/.test(await page.locator('#badge').innerText()) && /lines in the occupier's colour/.test(await page.locator('#panelBody').innerText()) && /Manchukuo/.test(await page.locator('#panelBody').innerText()), '1942: the badge and the year panel say that the borders are the recognised ones, that occupied countries are hatched, and what is not shown');
    ok(p1942.length > 100, '1942 map loaded');
    const p1848 = await polAt(1848);
    const bna = p1848.find((p) => p.n === 'British North America');
    ok(bna && bna.u && /United Kingdom/.test(bna.s) && !p1848.some((p) => p.n === 'Canada'), '1848: the sketch map\'s "Canada" is shown as British North America under the United Kingdom');
    const pm1300 = await polAt(-1300);
    ok(!pm1300.some((p) => /^(Urartu|Phrygians|Greek city-states)$/.test(p.n)) && pm1300.some((p) => p.n === 'Hittites'), '1300 BC: Urartu, the Phrygians and the Greek city-states are not drawn centuries early');
    await page.goto(BASE + '?y=1861');
    await waitH1(page, 'The world in 1861');
    await page.waitForFunction(() => window.__geo?.map?.usDate != null, null, { timeout: 60000 });
    await page.waitForTimeout(800);
    const csa = await page.evaluate(() => JSON.stringify(window.__geo.map.map.getPaintProperty('us-fill', 'fill-color')));
    ok(/va_state/.test(csa) && /tn_state/.test(csa) && !/ky_state/.test(csa), '1861: the eleven seceded states are filled in the Confederacy\'s colour');
    const office = async (y, name) => { await page.goto(BASE + '?y=' + y + '&c=' + encodeURIComponent(name)); await waitH1(page, name); await page.waitForSelector('#panelBody .changes-list, #panelBody .empty', { timeout: 60000 }); return (await page.locator('#panelBody .changes-list').first().innerText().catch(() => '')).replace(/\n/g, ' | '); };
    const o1812 = await office(1812, 'First French Empire');
    ok(/Napoleon/.test(o1812), `France 1812 lists Napoleon in office ("${o1812.slice(0, 80)}")`);
    const o1942 = await office(1942, 'Germany');
    ok(/Adolf Hitler/.test(o1942), `Germany 1942 lists Hitler in office ("${o1942.slice(0, 80)}")`);
    const o1600 = await office(1600, 'Ottoman Empire');
    ok(/^Mehmed III, Sultan/.test(o1600) && !/Haseki|Hürrem/.test(o1600), `Ottoman Empire 1600: the sultan comes first and consorts are not listed ("${o1600.slice(0, 90)}")`);
    const o1700 = await office(1700, 'Tokugawa Shogunate');
    ok(/Emperor of Japan/.test(o1700) && /Shogun/.test(o1700), `Tokugawa Japan 1700 shows the emperor and the shogun as separate offices ("${o1700.slice(0, 110)}")`);
    const o63 = await office(-63, 'Roman Republic');
    ok(/Cicero/.test(o63) && /consul/i.test(o63), `Roman Republic 63 BC lists Cicero as consul ("${o63.slice(0, 100)}")`);
    const o1580 = await office(1580, 'Spanish Empire');
    ok(/Philip II/.test(o1580), `Spanish Empire 1580 lists Philip II ("${o1580.slice(0, 80)}")`);
    const t1945 = await top5(1945);
    ok(!/Cold War/.test(t1945), `the Cold War is not among the top five of 1945 (${t1945})`);
    const t1492 = await top5(1492);
    ok(!/European colonization/.test(t1492) && /Columbus/.test(t1492), `1492 is led by Columbus, not by "European colonization of the Americas" (${t1492})`);
    const t800 = await top5(800);
    ok(!/Denmark founded/.test(t800) && /Charlemagne/.test(t800), `"Denmark founded" is not among the top five of 800 (${t800})`);
    await page.goto(BASE + '?y=1942');
    await waitH1(page, 'The world in 1942');
    await waitEvents(page);
    const mid = await page.locator('#panelBody ul.events li', { hasText: 'Battle of Midway' }).first().innerText().catch(() => '');
    ok(mid && !/Congo/.test(mid), `the Battle of Midway is not placed in the Congo ("${mid.replace(/\n/g, ' / ').slice(0, 90)}")`);
    await page.click('#q');
    await page.fill('#q', 'bizantine empir');
    await page.waitForSelector('#results li[data-i]', { timeout: 30000 });
    const firstHit = await page.locator('#results li').first().innerText();
    ok(/^Byzantine Empire\s*Territory/.test(firstHit), `searching "bizantine empir" puts the territory first ("${firstHit.replace(/\n/g, ' ')}")`);
    await page.keyboard.press('Escape');

    ok(errors.length === 0, `no console errors in desktop part 1${errors.length ? ': ' + errors.slice(0, 5).join(' | ') : ''}`);
    await page.context().close();
    }
    if (part(2)) {
    const { page, errors } = await newPage(browser, { width: 1280, height: 800 });
    const polAt = async (y) => { await page.goto(BASE + '?y=' + y); await waitH1(page, 'The world in ' + (y < 0 ? (-y).toLocaleString('en-US') + ' BC' : y)); await page.waitForFunction((yy) => window.__geo?.state.year === yy && window.__geo.state.snapDoc && window.__geo.map?.ready, y, { timeout: 60000 }); await page.waitForTimeout(600); return page.evaluate(() => window.__geo.state.snapDoc.polities.map((p) => ({ n: p.n, s: p.s || '', u: !!p.under }))); };
    await page.goto(BASE + '?y=1914');
    await waitH1(page, 'The world in 1914');
    // ---------------- empires and their parts ----------------
    await page.goto(BASE + '?y=1914&v=flat');
    await waitH1(page, 'The world in 1914');
    await page.waitForFunction(() => window.__geo?.state.snapDoc?.groups, null, { timeout: 60000 });
    const grp = await page.evaluate(() => {
      const d = window.__geo.state.snapDoc;
      const g = d.groups.find((x) => x.key === 'e:britain');
      const prop = (n) => d.features.find((f) => d.polities[f.properties.k].n === n)?.properties;
      return { n: g?.members.length, name: g?.name, india: prop('India'), canada: prop('Canada'), france: prop('France') };
    });
    ok(grp.name === 'British Empire' && grp.n > 25, `1914: the British Empire is one group of ${grp.n} drawn parts`);
    ok(grp.india.g === grp.canada.g && grp.india.c === grp.canada.c && grp.india.s === grp.canada.s && grp.india.c !== grp.france.c,
      '1914: India and Canada share the empire colour and draw slot, France has another colour');
    await page.evaluate(() => window.__geo.map.map.jumpTo({ center: [60, 25], zoom: 1.6 }));
    await page.waitForFunction(() => window.__geo.map.map.queryRenderedFeatures({ layers: ['lbl-emp', 'lbl-emp-fb', 'lbl-emp-line'] }).some((f) => f.properties.n === 'British Empire'), null, { timeout: 40000 }).catch(() => {});
    await page.waitForTimeout(1500);
    const lowZoom = await page.evaluate(() => {
      const m = window.__geo.map.map;
      const names = (ls) => m.queryRenderedFeatures({ layers: ls }).map((f) => f.properties.n);
      return { emp: names(['lbl-emp', 'lbl-emp-fb', 'lbl-emp-line']), parts: names(['lbl-part', 'lbl-s', 'lbl-xs']).filter((n) => ['India', 'Nigeria', 'Algeria', 'Uganda'].includes(n)),
        inner: m.getPaintProperty('inner' + window.__geo.map.active, 'line-opacity') };
    });
    ok(lowZoom.emp.includes('British Empire') && lowZoom.parts.length === 0, `world zoom shows the empire label and no part labels (${[...new Set(lowZoom.emp)].slice(0, 5).join(', ')})`);
    const px = await page.evaluate(() => { const p = window.__geo.map.map.project([78, 22]); return [p.x, p.y]; });
    await page.mouse.click(px[0], px[1]);
    await waitH1(page, 'British Empire');
    const empText = await page.locator('#panelBody').innerText();
    ok(/Parts on the map in 1914/i.test(empText) && /India/.test(empText) && /Canada/.test(empText), 'clicking India at world zoom opens the British Empire with its parts listed');
    await page.locator('#panelBody .parts button', { hasText: /^India$/ }).first().click();
    await waitH1(page, 'India');
    const partText = await page.locator('#panelBody .facts').innerText();
    ok(/Part of\s*British Empire/i.test(partText), 'the part\'s panel says "Part of British Empire"');
    await page.evaluate(() => window.__geo.map.map.jumpTo({ center: [8, 9], zoom: 4.4 }));
    await page.waitForTimeout(5000);
    const hiZoom = await page.evaluate(() => {
      const m = window.__geo.map.map;
      return { parts: m.queryRenderedFeatures({ layers: ['lbl-part', 'lbl-s', 'lbl-xs'] }).map((f) => f.properties.n), emp: m.queryRenderedFeatures({ layers: ['lbl-emp', 'lbl-emp-fb', 'lbl-emp-line'] }).length };
    });
    ok(hiZoom.parts.includes('Nigeria') && hiZoom.emp === 0, `zoomed in, the parts carry their own labels (${[...new Set(hiZoom.parts)].slice(0, 6).join(', ')}) and the empire label is gone`);
    const px2 = await page.evaluate(() => { const p = window.__geo.map.map.project([8, 9.5]); return [p.x, p.y]; });
    await page.mouse.click(px2[0], px2[1]);
    await waitH1(page, 'Nigeria');
    ok(true, 'zoomed in, a click selects the part (Nigeria), not the empire');
    await page.goto(BASE + '?y=1935&v=flat&c=Canada');
    await waitH1(page, 'Canada');
    await page.waitForSelector('#panelBody .facts');
    ok(!/Part of/i.test(await page.locator('#panelBody .facts').innerText()), '1935: Canada is no longer part of the British Empire');
    await page.goto(BASE + '?y=1700&v=flat&em=spain');
    await waitH1(page, 'Spanish Empire');
    ok(/Viceroyalty of New Spain/.test(await page.locator('#panelBody').innerText()), '1700: the Spanish Empire panel lists New Spain as a part without a shape');

    // ---------------- state context (round 9) ----------------
    const ctxSections = async (q, h1) => {
      await page.goto(BASE + q);
      await waitH1(page, h1);
      await page.waitForSelector('#panelBody .ctx-glance', { timeout: 60000 });
      return page.evaluate(() => [...document.querySelectorAll('#panelBody details.ctx')].map((d) => d.dataset.sec));
    };
    const ussr = await ctxSections('?y=1950&v=flat&c=Soviet+Union', 'Soviet Union');
    ok(['glance', 'pop', 'gov', 'rel', 'lead'].every((k) => ussr.includes(k)), `1950: the Soviet Union panel has At a glance, Population, Government, Religion and Leaders (${ussr.join(', ')})`);
    const ussrText = await page.locator('#panelBody .ctx-wrap').innerText();
    ok(/Communist Party of the Soviet Union/.test(ussrText), '1950: the Soviet Union\'s ruling party is the CPSU');
    ok(/estimate/i.test(ussrText), 'population figures are labelled as estimates');
    await page.screenshot({ path: path.join(SHOTS, 'context-ussr-1950.png') });
    const ott = await ctxSections('?y=1600&v=flat&c=Ottoman+Empire', 'Ottoman Empire');
    ok(ott.includes('rel') && /Sunni Islam/.test(await page.locator('#panelBody .ctx-wrap').innerText()), `1600: the Ottoman panel gives Sunni Islam as official religion (${ott.join(', ')})`);
    await page.screenshot({ path: path.join(SHOTS, 'context-ottoman-1600.png') });
    const usa = await ctxSections('?y=1876&v=flat&c=United+States+of+America', 'United States of America');
    ok(usa.includes('disc') && /Telephone/.test(await page.locator('#panelBody details[data-sec=disc]').innerText()), '1876: the telephone is among the discoveries of the United States');
    const tel = await page.evaluate(async () => {
      const { eventsBetween } = await import('./js/data.js');
      const d = await eventsBetween(1876, 1876);
      return d.events.filter((e) => e.y === 1876 && e.t === 'invention' && /^Telephone$/.test(e.l)).map((e) => ({ i: e.i, p: e.p, lo: e.lo }));
    });
    ok(tel.length === 1 && tel[0].p === 'United States of America' && tel[0].lo != null, `1876: a telephone invention event placed in the United States (${JSON.stringify(tel)})`);
    if (tel.length) {
      await page.goto(BASE + '?y=1876&v=flat&e=' + tel[0].i);
      await page.waitForSelector('#panelBody .wu, #panelBody .wu-none', { timeout: 60000 });
      const evText = await page.locator('#panelBody').innerText();
      ok(/Meucci/.test(evText) && /Gray/.test(evText), 'the telephone event names Meucci and Gray');
      ok(/From Wikipedia|What happened/i.test(evText) && /Wikipedia|Source/i.test(evText), 'the telephone event shows a write-up with its source');
      await page.screenshot({ path: path.join(SHOTS, 'telephone-1876.png') });
    }
    await page.goto(BASE + '?y=1066&v=flat&e=Q83224');
    await page.waitForSelector('#panelBody .wu', { timeout: 60000 });
    const hast = await page.locator('#panelBody .wu').innerText();
    ok(/AI-written/i.test(hast) && /Sources/i.test(hast) && (await page.locator('#panelBody .wu-src li').count()) >= 2, 'Battle of Hastings: a written write-up labelled AI-written with at least two sources');
    // a hand-corrected date (tools/curated/event_overrides.json): Wikidata dated the Battle of Calderón Bridge 2000
    const cald = await page.evaluate(async () => {
      const { eventsBetween } = await import('./js/data.js');
      const [a, b] = await Promise.all([eventsBetween(1811, 1811), eventsBetween(2000, 2000)]);
      return { y1811: a.events.filter((e) => e.i === 'Q786657').map((e) => e.po), y2000: b.events.filter((e) => e.i === 'Q786657').length };
    });
    ok(cald.y1811.length === 1 && cald.y1811[0] === 'Mexican War of Independence' && cald.y2000 === 0,
      `the Battle of Calderón Bridge is in 1811, filed under the Mexican War of Independence, and no longer in 2000 (${JSON.stringify(cald)})`);
    await page.goto(BASE + '?y=1811&v=flat&e=Q786657');
    await page.waitForSelector('#panelBody .note', { timeout: 60000 });
    ok(/corrected by hand/i.test(await page.locator('#panelBody').innerText()), 'a hand-corrected event says so in its panel');

    // ---------------- show only: topics ----------------
    await page.goto(BASE + '?y=1966&v=flat&topic=sport');
    await page.waitForSelector('#panelBody .topic-bar button[aria-pressed="true"]', { timeout: 30000 });
    ok(await page.locator('#panelBody h2', { hasText: /^Sports in 1966$/i }).count() > 0, 'with topic=sport the 1966 panel has a "Sports in 1966" heading');
    await page.locator('#panelBody .topic-bar button', { hasText: /Music/ }).first().click();
    await page.waitForFunction(() => /Music in 1966/.test(document.querySelector('#panelBody')?.textContent || ''), null, { timeout: 30000 });
    ok(new URL(page.url()).searchParams.get('topic') === 'music', 'clicking Music puts topic=music in the address');
    await page.locator('#panelBody .topic-bar button', { hasText: /Everything/ }).first().click();
    await page.waitForFunction(() => !new URL(location.href).searchParams.get('topic'), null, { timeout: 30000 });
    ok(true, 'Everything clears the topic');

    // ---------------- before and after ----------------
    await page.goto(BASE + '?y=1900&v=flat&c=Ottoman+Empire');
    await waitH1(page, 'Ottoman Empire');
    await page.waitForSelector('#panelBody .succ h2', { timeout: 30000 });
    const succText = await page.locator('#panelBody .succ').innerText();
    ok(/Before/i.test(succText) && /Byzantine Empire/.test(succText) && /After/i.test(succText) && /Turkey/.test(succText), 'the Ottoman Empire panel has Before (Byzantine Empire) and After (Turkey)');
    await page.waitForFunction(() => /Today this is/.test(document.querySelector('#panelBody .today')?.textContent || ''), null, { timeout: 30000 });
    ok(/Turkey/.test(await page.locator('#panelBody .today').first().innerText()), '"Today this is" names Turkey for the Ottoman Empire of 1900');
    await page.locator('#panelBody .succ button', { hasText: /^Turkey$/ }).first().click();
    await waitH1(page, 'Turkey');
    const ty = await page.evaluate(() => window.__geo.state.year);
    ok(ty >= 1923 && ty <= 1925, `clicking "Turkey" under After jumps to Turkey in ${ty}`);
    await page.waitForSelector('#panelBody .succ h2', { timeout: 30000 });
    ok(/Before[\s\S]*Ottoman Empire/i.test(await page.locator('#panelBody .succ').innerText()), 'Turkey lists the Ottoman Empire under Before');
    await page.goto(BASE + '?y=1700&v=flat&mc=PL');
    await waitH1(page, 'Poland');
    await page.waitForFunction(() => /In 1700 this was/.test(document.querySelector('#panelBody .today')?.textContent || ''), null, { timeout: 30000 });
    ok(/Polish-Lithuanian Commonwealth/.test(await page.locator('#panelBody .today').first().innerText()), 'today\'s Poland: "In 1700 this was" names the Polish-Lithuanian Commonwealth');

    // ---------------- round 5: occupations, filled blanks, de facto leaders ----------------
    await page.goto(BASE + '?y=1942&v=flat');
    await waitH1(page, 'The world in 1942');
    await page.waitForFunction(() => window.__geo?.map?.map.getSource('occ') && window.__geo.map.map.querySourceFeatures('occ').length > 0, null, { timeout: 60000 }).catch(() => {});
    await waitEvents(page);
    const occ42 = await page.evaluate(() => ({ n: new Set(window.__geo.map.map.querySourceFeatures('occ').map((f) => f.properties.by)).size, t: document.querySelector('#panelBody').innerText }));
    const leg42 = await page.evaluate(() => ({ sw: document.querySelectorAll('#panelBody .hatchsw').length, wash: !!window.__geo.map.map.getLayer('occ-wash'),
      ukr: window.__geo.map.map.querySourceFeatures('occ').length, by: [...document.querySelectorAll('#panelBody .hatchsw')].map((e) => e.nextSibling.textContent).join('|') }));
    ok(leg42.sw >= 3 && leg42.wash && /by Germany/.test(leg42.by) && /by Japan/.test(leg42.by) && /occupied west of the Soviet Union/.test(occ42.t), `1942: the year panel has a hatch legend (${leg42.sw} occupiers with a swatch), the own fill is washed out under the hatch, and the occupied part of the Soviet Union is listed`);
    ok(occ42.n >= 2 && /occupied/i.test(occ42.t) && /Poland/.test(occ42.t) && /France/.test(occ42.t), `1942: occupied countries are hatched on the map (${occ42.n} occupiers) and listed in the year panel`);
    await page.goto(BASE + '?y=1942&v=flat&c=Poland');
    await waitH1(page, 'Poland');
    await page.waitForSelector('#panelBody .occ', { timeout: 30000 });
    ok(/Occupied by Germany/.test(await page.locator('#panelBody .occ').first().innerText()), '1942: the Poland panel says "Occupied by Germany" with dates and a source');
    await page.goto(BASE + '?y=1938&v=flat&c=Poland');
    await waitH1(page, 'Poland');
    await page.waitForSelector('#panelBody .facts');
    ok((await page.locator('#panelBody .occ').count()) === 0, '1938: Poland is not marked occupied');
    // Crimea: the map keeps the recognised border and hatches what Russia annexed on 18 March 2014
    await page.goto(BASE + '?y=2015&v=flat&c=Ukraine');
    await waitH1(page, 'Ukraine');
    await page.waitForSelector('#panelBody .occ', { timeout: 30000 }).catch(() => {});
    await page.waitForFunction(() => window.__geo?.map?.map.getSource('occ') && window.__geo.map.map.querySourceFeatures('occ').length > 0, null, { timeout: 30000 }).catch(() => {});
    const ua15 = await page.evaluate(() => {
      const doc = window.__geo.state.snapDoc;
      const inRing = (x, y, r) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c; } return c; };
      const inGeom = (x, y, g) => (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).some((q) => inRing(x, y, q[0]) && !q.slice(1).some((h) => inRing(x, y, h)));
      const f = doc.features.find((ft) => ft.geometry && inGeom(34.1, 44.95, ft.geometry));   // Simferopol
      return { at: f ? doc.polities[f.properties.k].n : null, occ: document.querySelector('#panelBody .occ')?.innerText || '',
        hatch: window.__geo.map.map.querySourceFeatures('occ').some((ft) => ft.properties.by === 'Russia') };
    });
    ok(ua15.at === 'Ukraine' && /Crimea: annexed by Russia since 18 March 2014/.test(ua15.occ) && ua15.hatch,
      `2015: Simferopol is inside Ukraine on the map (${ua15.at}), Crimea is hatched in Russia's colour, and the Ukraine panel says "Crimea: annexed by Russia since 18 March 2014"`);
    // round 41: the territories Israel took in 1967, East Timor from 1975 and northern Cyprus: the map keeps the recognised
    // borders and hatches them (tools/dated_units.py, tools/curated/occupations.json)
    const at41 = async (url, h1) => {
      await page.goto(BASE + url);
      await waitH1(page, h1);
      await page.waitForSelector('#panelBody .occ', { timeout: 30000 }).catch(() => {});
      await page.waitForFunction(() => window.__geo?.map?.map.getSource('occ') && window.__geo.map.map.querySourceFeatures('occ').length > 0, null, { timeout: 30000 }).catch(() => {});
      return page.evaluate((pts) => {
        const doc = window.__geo.state.snapDoc;
        const inRing = (x, y, r) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c; } return c; };
        const inGeom = (x, y, g) => (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).some((q) => inRing(x, y, q[0]) && !q.slice(1).some((hl) => inRing(x, y, hl)));
        const at = Object.fromEntries(Object.entries(pts).map(([k, [x, y]]) => { const f = doc.features.find((ft) => ft.geometry && inGeom(x, y, ft.geometry)); return [k, f ? doc.polities[f.properties.k].n : null]; }));
        return { at, by: [...new Set(window.__geo.map.map.querySourceFeatures('occ').map((ft) => ft.properties.by))],
          occ: [...document.querySelectorAll('#panelBody .occ')].map((e) => e.innerText).join(' | '), facts: document.querySelector('#panelBody .facts')?.innerText || '' };
      }, { ramallah: [35.2034, 31.9038], oldCity: [35.2354, 31.7781], westJm: [35.2053, 31.7767], gaza: [34.4668, 31.5017], arish: [33.80, 31.13], quneitra: [35.824, 33.125], dili: [125.57, -8.56], kupang: [123.6, -10.17], kyrenia: [33.32, 35.33] });
    };
    const wb75 = await at41('?y=1975&v=flat&c=West%20Bank', 'West Bank');
    ok(wb75.at.ramallah === 'West Bank' && wb75.at.oldCity === 'West Bank' && wb75.at.westJm === 'Israel' && wb75.at.gaza === 'Gaza' && wb75.at.arish === 'Egypt' && wb75.at.quneitra === 'Syria'
      && wb75.by.includes('Israel') && /Occupied by Israel since 10 June 1967/.test(wb75.occ) && /Status\s*Occupied by Israel/.test(wb75.facts),
      `1975: the map keeps Israel's border of before June 1967 (Ramallah and the Old City in ${wb75.at.ramallah}/${wb75.at.oldCity}, West Jerusalem in ${wb75.at.westJm}, Gaza City in ${wb75.at.gaza}, El Arish in ${wb75.at.arish}, Quneitra in ${wb75.at.quneitra}), hatches what Israel holds (${wb75.by.join(', ')}), and the West Bank panel says "Occupied by Israel since 10 June 1967"`);
    const et90 = await at41('?y=1990&v=flat&c=East%20Timor', 'East Timor');
    ok(et90.at.dili === 'East Timor' && et90.at.kupang === 'Indonesia' && et90.by.includes('Indonesia') && /Occupied by Indonesia from 7 December 1975 to 31 October 1999/.test(et90.occ) && /Status\s*Occupied by Indonesia/.test(et90.facts),
      `1990: East Timor is drawn apart from Indonesia (Dili in ${et90.at.dili}, Kupang in ${et90.at.kupang}), hatched in Indonesia's colour (${et90.by.join(', ')}), and its panel says "Occupied by Indonesia from 7 December 1975 to 31 October 1999"`);
    const cy90 = await at41('?y=1990&v=flat&c=Cyprus', 'Cyprus');
    ok(cy90.at.kyrenia === 'Cyprus' && cy90.by.includes('Turkey') && /Northern Cyprus: occupied by Turkey since 20 July 1974/.test(cy90.occ),
      `1990: Kyrenia is inside Cyprus on the map (${cy90.at.kyrenia}), the north is hatched in Turkey's colour (${cy90.by.join(', ')}), and the Cyprus panel says "Northern Cyprus: occupied by Turkey since 20 July 1974"`);
    // round 42: the Greek-held west of Anatolia and eastern Thrace, 1920 to 1922 (Cliopatria's outline of Greece cut to
    // the map's Ottoman Empire, which keeps them): hatched in Greece's colour over the Ottoman Empire; Ankara is not
    await page.goto(BASE + '?y=1921&v=flat&c=Ottoman%20Empire');
    await waitH1(page, 'Ottoman Empire');
    await page.waitForSelector('#panelBody .occ', { timeout: 30000 }).catch(() => {});
    await page.waitForFunction(() => window.__geo?.map?.map.getSource('occ') && window.__geo.map.map.querySourceFeatures('occ').some((ft) => ft.properties.by === 'Greece'), null, { timeout: 30000 }).catch(() => {});
    const gr21 = await page.evaluate((pts) => {
      const doc = window.__geo.state.snapDoc;
      const inRing = (x, y, r) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c; } return c; };
      const inGeom = (x, y, g) => (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).some((q) => inRing(x, y, q[0]) && !q.slice(1).some((hl) => inRing(x, y, hl)));
      const greek = window.__geo.map.map.querySourceFeatures('occ').filter((ft) => ft.properties.by === 'Greece');
      const uk = window.__geo.map.map.querySourceFeatures('occ').filter((ft) => ft.properties.by === 'the United Kingdom');
      const out = {};
      for (const [k, [x, y]] of Object.entries(pts)) {
        const f = doc.features.find((ft) => ft.geometry && inGeom(x, y, ft.geometry));
        out[k] = { at: f ? doc.polities[f.properties.k].n : null, gr: greek.some((ft) => inGeom(x, y, ft.geometry)), uk: uk.some((ft) => inGeom(x, y, ft.geometry)) };
      }
      return { pts: out, occ: [...document.querySelectorAll('#panelBody .occ')].map((e) => e.innerText).join(' | ') };
    }, { izmir: [27.14, 38.42], edirne: [26.56, 41.68], ankara: [32.86, 39.93], esenler: [28.85, 41.05], ezine: [26.34, 39.79] });
    ok(gr21.pts.izmir.at === 'Ottoman Empire' && gr21.pts.edirne.at === 'Ottoman Empire' && gr21.pts.izmir.gr && gr21.pts.edirne.gr && !gr21.pts.ankara.gr
      && /western Anatolia and eastern Thrace: held by Greece/i.test(gr21.occ),
      `1921: Smyrna and Edirne are inside the Ottoman Empire on the map (${gr21.pts.izmir.at}, ${gr21.pts.edirne.at}) and hatched in Greece's colour (${gr21.pts.izmir.gr}, ${gr21.pts.edirne.gr}; Ankara ${gr21.pts.ankara.gr}), and the panel says "western Anatolia and eastern Thrace: held by Greece"`);
    // round 43: the Allied zone of Constantinople and the Straits, 1920 to 1923, as Cliopatria draws it (British)
    ok(gr21.pts.esenler.at === 'Ottoman Empire' && gr21.pts.ezine.at === 'Ottoman Empire' && gr21.pts.esenler.uk && gr21.pts.ezine.uk && !gr21.pts.esenler.gr
      && !gr21.pts.ankara.uk && !gr21.pts.edirne.uk && /Constantinople and the Straits: held by the United Kingdom/i.test(gr21.occ),
      `1921: Constantinople's European side and the Asian shore of the Dardanelles are hatched in the United Kingdom's colour (${gr21.pts.esenler.uk}, ${gr21.pts.ezine.uk}; Ankara ${gr21.pts.ankara.uk}, Edirne ${gr21.pts.edirne.uk}), and the panel says "Constantinople and the Straits: held by the United Kingdom"`);
    // round 43: where two occupiers' lines would look alike in one country at the same time, the occupation with less
    // land takes another hue for all its years (js/main.js occColors): Britain's, France's and Greece's map colours
    // are all blue, and their lines in Anatolia are drawn apart; Britain's and France's are the same in 1919
    // (the zones of Anatolia and the Levant only: in these years the United Kingdom and France also hold zones of the
    // Rhineland, in other colours)
    const lineCols = () => { const ce = {}; for (const ft of window.__geo.map.map.querySourceFeatures('occ')) if (/Straits|Cilicia|Anatolia|Lebanon|Palestine/.test(ft.properties.l || '')) ce[ft.properties.by] = ft.properties.ce; return ce; };
    const ce21 = await page.evaluate(lineCols);
    const dist21 = await page.evaluate((ce) => [['the United Kingdom', 'France'], ['the United Kingdom', 'Greece'], ['France', 'Greece']]
      .map(([a, b]) => (ce[a] && ce[b] ? window.__geo.hexDist(ce[a], ce[b]) : -1)), ce21);
    await page.evaluate(() => window.__geo.goToYear(1919));
    await page.waitForFunction(() => window.__geo.state.year === 1919 && window.__geo.map.map.querySourceFeatures('occ').some((ft) => /Lebanon/.test(ft.properties.l || '')), null, { timeout: 30000 }).catch(() => {});
    const ce19 = await page.evaluate(lineCols);
    ok(Math.min(...dist21) >= 0.12 && ce19['the United Kingdom'] === ce21['the United Kingdom'] && ce19.France === ce21.France,
      `1919 to 1921: the lines of the United Kingdom, France and Greece in Anatolia are of clearly different colours (${JSON.stringify(ce21)}; distances ${dist21.map((v) => v.toFixed(3)).join(', ')}), and Britain's and France's are the same in 1919 (${ce19['the United Kingdom']}, ${ce19.France})`);
    // round 44: the Allied occupation of the Rhineland, 1 December 1918 to 30 June 1930 (Cliopatria's outlines of the
    // four powers cut to Germany): the zones round Cologne (British), Koblenz (American; French from 27 January 1923),
    // Mainz (French) and Aachen (Belgian), each in lines of its own colour; Frankfurt is not hatched; the Ruhr has a note
    const rhine = async (y) => {
      await page.goto(BASE + `?y=${y}&v=flat&c=Germany`);
      await waitH1(page, 'Germany');
      await page.waitForSelector('#panelBody .facts', { timeout: 30000 }).catch(() => {});
      await page.waitForFunction(() => window.__geo?.map?.map.getSource('occ') && window.__geo.map.map.querySourceFeatures('occ').some((ft) => ft.properties.by === 'Belgium'), null, { timeout: 30000 }).catch(() => {});
      return page.evaluate((pts) => {
        const occ = window.__geo.map.map.querySourceFeatures('occ');
        const inRing = (x, y, r) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c; } return c; };
        const inGeom = (x, y, g) => (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).some((q) => inRing(x, y, q[0]) && !q.slice(1).some((hl) => inRing(x, y, hl)));
        const at = {};
        for (const [k, [x, y]] of Object.entries(pts)) at[k] = [...new Set(occ.filter((ft) => inGeom(x, y, ft.geometry)).map((ft) => ft.properties.by))].join('/');
        const ce = {};
        for (const ft of occ) if (['France', 'the United Kingdom', 'the United States', 'Belgium'].includes(ft.properties.by)) ce[ft.properties.by] = ft.properties.ce;
        const bys = Object.keys(ce);
        let min = 9;
        for (let i = 0; i < bys.length; i++) for (let j = i + 1; j < bys.length; j++) min = Math.min(min, window.__geo.hexDist(ce[bys[i]], ce[bys[j]]));
        return { at, ce, min, text: document.querySelector('#panelBody')?.innerText || '' };
      }, { cologne: [6.96, 50.94], cochem: [7.17, 50.15], kaisersl: [7.77, 49.44], krefeld: [6.56, 51.33], aachen: [6.08, 50.78], frankfurt: [8.68, 50.11] });
    };
    const rh21 = await rhine(1921);
    ok(rh21.at.cologne === 'the United Kingdom' && rh21.at.cochem === 'the United States' && rh21.at.kaisersl === 'France' && rh21.at.krefeld === 'Belgium'
      && rh21.at.frankfurt === '' && Object.keys(rh21.ce).length === 4 && rh21.min >= 0.12
      && /British zone of the Rhineland, round Cologne: held by the United Kingdom/i.test(rh21.text) && /American zone of the Rhineland, round Koblenz: held by the United States/i.test(rh21.text),
      `1921: Cologne, Cochem, Kaiserslautern and Krefeld are hatched by the United Kingdom, the United States, France and Belgium (${JSON.stringify(rh21.at)}), in four clearly different colours (${JSON.stringify(rh21.ce)}, closest ${rh21.min.toFixed(3)}), and the Germany panel names the zones`);
    const rh25 = await rhine(1925);
    ok(rh25.at.cologne === 'the United Kingdom' && rh25.at.cochem === 'France' && rh25.at.krefeld === 'Belgium' && rh25.at.frankfurt === ''
      && rh25.ce['the United Kingdom'] === rh21.ce['the United Kingdom'] && rh25.ce.France === rh21.ce.France && /Ruhr district/.test(rh25.text),
      `1925: Cologne is still British (the outline of 1923), the Koblenz zone is French, Krefeld Belgian (${JSON.stringify(rh25.at)}), the colours are those of 1921 (${JSON.stringify(rh25.ce)}), and the Germany panel has the note on the Ruhr`);
    const rh27 = await rhine(1927);
    ok(rh27.at.cologne === '' && rh27.at.aachen === 'Belgium' && rh27.at.kaisersl === 'France' && !rh27.ce['the United Kingdom'],
      `1927: after the British left in January 1926, Cologne is not hatched; Aachen is Belgian and Kaiserslautern French (${JSON.stringify(rh27.at)})`);
    // 1919: Austria-Hungary's lands are with the states that took them in October and November 1918, not in a large Austria
    // or Hungary that no longer existed
    await page.goto(BASE + '?y=1919&v=flat&c=Austria');
    await waitH1(page, 'Austria');
    await page.waitForSelector('#panelBody .facts');
    const at19 = await page.evaluate(() => {
      const doc = window.__geo.state.snapDoc;
      const inRing = (x, y, r) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c; } return c; };
      const inGeom = (x, y, g) => (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).some((q) => inRing(x, y, q[0]) && !q.slice(1).some((h) => inRing(x, y, h)));
      const at = (x, y) => { const f = doc.features.find((ft) => ft.geometry && inGeom(x, y, ft.geometry)); return f ? doc.polities[f.properties.k].n : null; };
      return { lviv: at(24.03, 49.84), ljubljana: at(14.51, 46.05), bolzano: at(11.35, 46.5), chernivtsi: at(25.94, 48.29), vienna: at(16.37, 48.21), cluj: at(23.6, 46.77), zagreb: at(15.98, 45.81), bratislava: at(17.11, 48.17),
        map: [...document.querySelectorAll('#panelBody .facts dt')].find((d) => d.textContent === 'Map')?.nextElementSibling?.innerText || '' };
    });
    ok(at19.lviv === 'Poland' && at19.ljubljana === 'Kingdom of Serbs, Croats and Slovenes' && at19.bolzano === 'Italy' && at19.chernivtsi === 'Romania' && at19.vienna === 'Austria'
      && at19.cluj === 'Romania' && at19.zagreb === 'Kingdom of Serbs, Croats and Slovenes' && at19.bratislava === 'Czechoslovakia',
      `1919: Lviv is in Poland (${at19.lviv}), Ljubljana in the Kingdom of Serbs, Croats and Slovenes (${at19.ljubljana}), Bolzano in Italy (${at19.bolzano}), Chernivtsi in Romania (${at19.chernivtsi}), Vienna in Austria (${at19.vienna}), Cluj in Romania (${at19.cluj}), Zagreb in ${at19.zagreb}, Bratislava in ${at19.bratislava}`);
    const p117 = await polAt(117);
    ok(p117.some((p) => /Irish kingdoms/.test(p.n) && p.u) && p117.some((p) => /Germanic peoples/.test(p.n) && p.u), 'AD 117: Ireland and Germania are labelled as peoples (italic, from the sketch maps), not left blank');
    const p1770 = await polAt(1770);
    const lou = p1770.find((p) => p.n === 'Spanish Louisiana');
    ok(lou && /Spanish/.test(lou.s), `1770: Spanish Louisiana is on the map under the Spanish Empire ("${lou?.s}")`);
    await page.goto(BASE + '?y=1935&v=flat&c=Soviet+Union');
    await waitH1(page, 'Soviet Union');
    await page.waitForFunction(() => /In office in 1935/i.test(document.querySelector('#panelBody').innerText), null, { timeout: 30000 });
    ok(/Stalin/.test(await page.locator('#panelBody').innerText()), '1935: Stalin is listed in office for the Soviet Union');

    ok(errors.length === 0, `no console errors in desktop part 2${errors.length ? ': ' + errors.slice(0, 5).join(' | ') : ''}`);
    await page.context().close();
    }
    if (part(3)) {
    const { page, errors } = await newPage(browser, { width: 1280, height: 800 });
    const PLC = 'Polish–Lithuanian Commonwealth', JAG = 'Poland and Lithuania (Jagiellon union)';
    const mapNames = () => page.evaluate(() => window.__geo.map.map.querySourceFeatures('labels').filter((f) => f.properties.t === 'e').map((f) => f.properties.n));
    await page.goto(BASE + '?y=1914');
    await waitH1(page, 'The world in 1914');
    // ---------------- time travel: the map runs through every stored map between two years ----------------
    await page.goto(BASE + '?y=1914&v=flat');
    await waitH1(page, 'The world in 1914');
    await page.waitForFunction(() => window.__geo?.travel && window.__geo.state.snapDoc, null, { timeout: 60000 });
    const runTo = async (fn) => {
      await page.evaluate((src) => {
        const g = window.__geo; const t = g.travel;
        t.full = true;   // software rendering is slow: test the full animation, not the degraded path
        window.__seen = []; window.__shown = [];
        if (!t._wrapped) { const o = t.onStep; t.onStep = (y, st) => { window.__seen.push(y); if (!st.same) window.__shown.push(y); o(y, st); }; t._wrapped = true; }
        (0, eval)(src)();
      }, fn.toString());
      await page.waitForFunction(() => !window.__geo.travel.running, null, { timeout: 240000 });
      return page.evaluate(() => ({ seen: window.__seen, shown: window.__shown, year: window.__geo.state.year, input: document.querySelector('#year').value,
        h1: document.querySelector('#panelBody h1')?.textContent, badge: document.querySelector('#badge').textContent, tr: window.__geo.travel.stats.transitions }));
    };
    const fwd = await runTo(() => window.__geo.step(10));
    await waitH1(page, 'The world in 1924');
    const want = () => [1915, 1916, 1917, 1918, 1919, 1920, 1921, 1922, 1923, 1924];
    ok(JSON.stringify(fwd.seen) === JSON.stringify(want()) && fwd.year === 1924 && fwd.input === '1924' && /1924/.test(fwd.badge),
      `+10 from 1914 runs through every yearly map in between (${fwd.seen.join(',')}; ${fwd.shown.length} animated changes) and rests on 1924`);
    const back = await runTo(() => window.__geo.step(-10));
    await waitH1(page, 'The world in 1914');
    ok(back.seen.length === 10 && back.seen[0] === 1923 && back.seen[9] === 1914 && back.year === 1914, `-10 runs backwards through ${back.seen.join(',')} and rests on 1914`);
    // Cliopatria years: only the stored change years are passed, and the end year is the one asked for
    await page.goto(BASE + '?y=1600&v=flat');
    await waitH1(page, 'The world in 1600');
    await page.waitForFunction(() => window.__geo?.travel && window.__geo.state.snapDoc, null, { timeout: 60000 });
    const romeStops = await page.evaluate(() => window.__geo.stopsBetween(1600, 1480).length);
    const rome = await runTo(() => window.__geo.travelTo(1480));
    ok(rome.year === 1480 && rome.seen.length === romeStops && rome.seen.length >= 10 && rome.seen.every((y, i) => !i || y < rome.seen[i - 1]),
      `1600 -> 1480 passes all ${rome.seen.length} change years of the Cliopatria maps in order (${rome.shown.length} animated) and rests on 1480`);
    await waitH1(page, 'The world in 1480');
    // a rename on an unchanged border map is a change of its own while the years run (the Polish–Lithuanian
    // Commonwealth from 1569, on the map of 1564): it is shown, not skipped as the same map
    await page.goto(BASE + '?y=1568&v=flat');
    await waitH1(page, 'The world in 1568');
    await page.waitForFunction(() => window.__geo?.travel && window.__geo.state.snapDoc && window.__geo.map?.ready, null, { timeout: 60000 });
    const plc = await runTo(() => window.__geo.travelTo(1570));
    await page.waitForFunction((n) => window.__geo.map.map.querySourceFeatures('labels').some((f) => f.properties.t === 'e' && f.properties.n === n), PLC, { timeout: 15000 }).catch(() => {});
    const n1570 = await mapNames();
    ok(plc.year === 1570 && plc.shown.includes(1569) && n1570.includes(PLC) && !n1570.includes(JAG),
      `1568 -> 1570 shows the change of 1569, in which Poland and Lithuania become the Polish–Lithuanian Commonwealth on the same border map (seen ${plc.seen.join(',')}, animated ${plc.shown.join(',')})`);
    // a map that is still being put in when the years run (the opening one, on a slow device) must not come on over
    // them: here the map of 1570, held back for 4 s
    await page.evaluate(() => {
      const g = window.__geo, m = g.map, stage = m.stage;
      let n = 0;
      m.stage = async (doc) => { const late = !n++, id = await stage.call(m, doc); if (late) await new Promise((r) => setTimeout(r, 4000)); return id; };
      window.__late = m.setSnapshot(g.state.snapDoc, { fade: false }).then(() => { delete m.stage; window.__lateIn = true; });
      g.travelTo(1567);
    });
    await page.waitForFunction(() => window.__lateIn && !window.__geo.travel.running, null, { timeout: 60000 });
    const late = await page.evaluate(() => ({ year: window.__geo.state.year, right: window.__geo.map.shownDoc() === window.__geo.state.snapDoc }));
    ok(late.year === 1567 && late.right, `a map still being put in when the years run does not come on over them (1570 -> 1567 rests on the map of ${late.year}: ${late.right})`);
    // at world zoom a large name moves aside from an event marker on its label point (it was fixed there, and hidden)
    await page.goto(BASE + '?y=1903&v=flat');
    await waitH1(page, 'The world in 1903');
    await page.waitForFunction(() => window.__geo?.travel && window.__geo.state.snapDoc && window.__geo.map?.ready, null, { timeout: 60000 });
    const bigNames = () => page.evaluate(() => {
      const m = window.__geo.map.map;
      const big = ['lbl-l', 'lbl-l-fb', 'lbl-l-line', 'lbl-emp', 'lbl-emp-fb', 'lbl-emp-line'];
      try { return { z: Math.round(m.getZoom() * 100) / 100, names: [...new Set(m.queryRenderedFeatures({ layers: big }).map((f) => f.properties.n))] }; } catch { return { z: m.getZoom(), names: [] }; }
    });
    // (the names come in once their glyphs and the event markers are in: wait for them, then for the markers' place)
    for (let i = 0; i < 30 && !(await bigNames()).names.length; i++) await page.waitForTimeout(1000);
    await page.waitForTimeout(2500);
    const ru03 = await bigNames();
    ok(ru03.z < 1 && ru03.names.includes('Russian Empire') && ru03.names.length >= 12,
      `1903 in the world view (zoom ${ru03.z}): the Russian Empire's name is drawn beside the event marker by its label point (${ru03.names.length} large names: ${ru03.names.slice(0, 8).join(', ')})`);
    // play and pause
    await page.goto(BASE + '?y=1989&v=flat');
    await waitH1(page, 'The world in 1989');
    await page.waitForFunction(() => window.__geo?.travel && window.__geo.state.snapDoc, null, { timeout: 60000 });
    await page.evaluate(() => { window.__geo.travel.full = true; });
    await page.selectOption('#speedSel', '5');
    // every year shown while playing, in order
    await page.evaluate(() => {
      const s = window.__geo.state; let v = s.year; window.__seenYears = [];
      Object.defineProperty(s, 'year', { get: () => v, set: (x) => { if (x !== v) window.__seenYears.push(x); v = x; }, configurable: true });
      // round 26: the war and battle markers that go while playing
      window.__gone = new Set();
      new MutationObserver((ms) => { for (const m of ms) if (m.target.classList?.contains('warwrap') && m.target.classList.contains('gone')) window.__gone.add(m.target); })
        .observe(document.body, { subtree: true, attributes: true, attributeFilter: ['class'] });
    });
    await page.click('#playBtn');
    await page.waitForFunction(() => window.__geo.state.year >= 1992, null, { timeout: 120000 });
    const holdOn = await page.evaluate(() => window.__geo.map.map.getLayoutProperty('ev-pad', 'text-ignore-placement'));
    const edgePlay = await page.evaluate(() => { const m = window.__geo.map.map; return [m.getPaintProperty('war-edge', 'line-opacity'), m.getPaintProperty('war-glow', 'line-opacity'), m.querySourceFeatures('warland').length]; });
    ok((await page.getAttribute('#playBtn', 'aria-pressed')) === 'true', 'play runs (the button shows pause)');
    await page.click('#playBtn');
    await page.waitForFunction(() => !window.__geo.travel.running, null, { timeout: 60000 });
    const holdOff = await page.evaluate(() => window.__geo.map.map.getLayoutProperty('ev-pad', 'text-ignore-placement'));
    ok(holdOn === true && holdOff === false,
      `while the years play the names keep their places, over the event markers (${holdOn}), and move aside from them again when the map rests (${holdOff})`);
    const seenY = await page.evaluate(() => window.__seenYears.slice());
    ok(seenY.length >= 3 && seenY.every((y, i) => y > 1989 && (i === 0 || y >= seenY[i - 1])),
      `playing from 1989 the year only moves forward (${seenY.slice(0, 8).join(', ')}); a frame's time from before the press of Play used to show 1988 for a moment`);
    const paused = await page.evaluate(() => ({ y: window.__geo.state.year, snap: window.__geo.state.snap?.y, key: window.__geo.state.snapDoc?.year }));
    await waitH1(page, `The world in ${paused.y}`);
    ok(paused.y >= 1992 && paused.snap === paused.y, `pause rests on a year with its own map (${paused.y}, map ${paused.snap})`);
    const edgeRest = await page.evaluate(() => { const m = window.__geo.map.map; return [m.getPaintProperty('war-edge', 'line-opacity'), m.getPaintProperty('war-glow', 'line-opacity'), m.getLayoutProperty('war-edge', 'visibility')]; });
    ok(edgePlay[0] === 0 && edgePlay[1] === 0 && edgeRest[0] === 1 && edgeRest[1] === 0.25 && edgeRest[2] === 'visible',
      `the red edge of the land with battles is not drawn while the years play (opacity ${edgePlay[0]}, ${edgePlay[2]} pieces of land), and is back when the map rests (opacity ${edgeRest[0]}); it used to jump from state to state every year`);
    await page.waitForFunction(() => !document.querySelector('.warwrap.gone'), null, { timeout: 5000 }).catch(() => {});
    const gone = await page.evaluate(() => { const g = [...window.__gone]; return { n: g.length, out: g.filter((e) => !e.isConnected).length, back: g.filter((e) => e.isConnected && !e.classList.contains('gone')).length, left: document.querySelectorAll('.warwrap.gone').length }; });
    ok(gone.n >= 3 && gone.out + gone.back === gone.n && gone.left === 0,
      `while playing from 1989 the war and battle markers that go fade out, then are removed (${gone.out} removed, ${gone.back} listed again while fading, ${gone.left} left fading); they used to go in one frame`);
    // the timeline dragged far: it may take larger steps, but ends on the year of the thumb
    const scrub = await runTo(() => { const s = document.querySelector('#slider'); s.value = 2560; s.dispatchEvent(new Event('input')); });
    const scrubY = await page.evaluate(() => (window.__geo.state.year));
    ok(scrub.seen.length >= 1 && scrub.seen.length <= 5 && scrubY === scrub.year, `dragging the timeline from ${paused.y} to ${scrubY} animates ${scrub.seen.length} steps (coarser when far) and ends on the thumb's year`);
    // round 40: Pause pressed in the very moment a map is shown rests on that map's year (the play clock waits just
    // short of a map's year until the map is in; a pause then rested on the year before, and its map came back)
    const inStep = await page.evaluate(async () => {
      const t = window.__geo.travel, s = window.__geo.state, orig = t.onStep;
      const shown = new Promise((res) => {
        t.onStep = (y, st) => { orig(y, st); t.onStep = orig; if (t.playing) document.querySelector('#playBtn').click(); res(y); };
      });
      document.querySelector('#playBtn').click();
      const y = await shown;
      await new Promise((r) => { const c = () => (t.running ? setTimeout(c, 50) : r()); c(); });
      return { y, rest: s.year, snap: s.snap?.y ?? null };
    });
    if (inStep.rest > 0) await waitH1(page, `The world in ${inStep.rest}`);
    ok(inStep.rest === inStep.y, `Pause pressed as the map of ${inStep.y} comes in rests on ${inStep.rest} (map ${inStep.snap}); it rested on the year before, whose map came back`);

    ok(errors.length === 0, `no console errors in desktop part 3${errors.length ? ': ' + errors.slice(0, 5).join(' | ') : ''}`);
    await page.context().close();
    }
    if (part(4)) {
    const { page, errors } = await newPage(browser, { width: 1280, height: 800 });
    await page.goto(BASE + '?y=1914');
    await waitH1(page, 'The world in 1914');
    // ---------------- round 8: only changed land animates; next/previous change; timeline ticks ----------------
    await page.goto(BASE + '?y=1990&v=flat');
    await waitH1(page, 'The world in 1990');
    await page.waitForFunction(() => window.__geo?.travel && window.__geo.state.snapDoc, null, { timeout: 60000 });
    await page.evaluate(() => { window.NOPAD = 1; window.__geo.map.map.jumpTo({ center: [60, 50], zoom: 2 }); });
    await page.waitForTimeout(2500);
    // a fixed spot in China (unchanged in 1991-1992) and the map's stack opacities, sampled through the change
    const spot = await page.evaluate(() => { const p = window.__geo.map.map.project([104, 33]); return [Math.round(p.x), Math.round(p.y)]; });
    const mbox = await page.locator("#map").boundingBox();
    // the leaving land's lines, in every frame: in the leave source with the id of their land (w: the unseen line that
    // the map draws once beforehand, so that the first real one does not stutter)
    await page.evaluate(() => {
      const m = window.__geo.map.map, seen = window.__leave = { land: 0, lines: 0, orphan: 0 };
      window.__leaveOff = () => m.off('render', look);
      const look = () => {
        const fs = m.querySourceFeatures('leave').filter((f) => f.properties.w !== 1), land = new Set(fs.filter((f) => f.properties.ol !== 1).map((f) => f.id));
        const ls = fs.filter((f) => f.properties.ol === 1);
        if (ls.length > seen.lines) Object.assign(seen, { land: land.size, lines: ls.length, orphan: ls.filter((f) => !land.has(f.id)).length });
      };
      m.on('render', look);
    });
    await page.evaluate(() => { const t = window.__geo.travel; t.full = true; t.durScale = 6; window.__mid = []; window.__geo.travelTo(1992); });
    const px = [];
    const opac = [];
    const fxSeen = { a: new Set(), e: new Set(), o: new Set() };
    for (let i = 0; i < 8; i++) {
      const buf = await page.screenshot({ clip: { x: mbox.x + spot[0], y: mbox.y + spot[1], width: 2, height: 2 } });
      px.push(buf.toString('base64'));
      opac.push(await page.evaluate(() => { const M = window.__geo.map, m = M.map; return ['A', 'B', 'C'].map((s) => m.getPaintProperty('fill0' + s, 'fill-opacity')).join(','); }));
      const st = await page.evaluate(() => { const m = window.__geo.map.map; const out = []; for (let j = 0; j < 40; j++) { out.push(m.getFeatureState({ source: 'fx', id: j }), m.getFeatureState({ source: 'leave', id: j })); } return out; });
      for (const x of st) for (const k of ['a', 'e', 'o']) if (typeof x[k] === 'number') fxSeen[k].add(x[k]);
      await page.waitForTimeout(250);
    }
    await page.waitForFunction(() => !window.__geo.travel.running, null, { timeout: 120000 });
    const leaveSeen = await page.evaluate(() => { window.__leaveOff(); return window.__leave; });
    const lc = await page.evaluate(() => ({ ...window.__geo.map.lastChange, n: window.__geo.state.snapDoc.features.length }));
    ok(new Set(px).size === 1, `while 1991 -> 1992 runs, unchanged land (China) never changes colour (${new Set(px).size} distinct samples in ${px.length})`);
    ok(opac.every((o) => o.split(',').every((v) => v === '0' || v === '1')), `stacks are only ever fully on or off, never cross-faded (${[...new Set(opac)].join(' | ')})`);
    ok(opac.every((o) => o.split(',').filter((v) => v === '1').length === 1), `one map is on at a time: the new one comes on in the frame the old one goes (no lines drawn twice, no new border over the old land) (${[...new Set(opac)].join(' | ')})`);
    const lvOrder = await page.evaluate(() => { const ids = window.__geo.map.map.getStyle().layers.map((l) => l.id); return ['leave-fill', 'leave-line', 'leave-inner', 'sw-new'].map((id) => ids.indexOf(id)); });
    ok(leaveSeen.lines > 0 && leaveSeen.orphan === 0 && lvOrder[0] >= 0 && lvOrder[0] < lvOrder[1] && lvOrder[1] < lvOrder[2] && lvOrder[2] < lvOrder[3],
      `1992: the leaving land carries its own lines from the old map, over it and under the sweep, with the id of their land (${leaveSeen.lines} line pieces on ${leaveSeen.land} pieces of land, ${leaveSeen.orphan} without; layers ${lvOrder.join(' < ')})`);
    ok(lc.gained >= 10 && lc.lost >= 1 && lc.gained < lc.n / 3, `1992: only the changed territories animate (${lc.lost} old shapes leave, ${lc.gained} of ${lc.n} new shapes settle in)`);
    // round 45: the leaving land in layers as the stacks draw it (a people's land without a rim, then a layer per
    // slot), and over it and the sweep the states drawn over it on the old map, drawn again with their lines
    const lvLayers = await page.evaluate(() => {
      const m = window.__geo.map.map, ids = m.getStyle().layers.map((l) => l.id), at = (id) => ids.indexOf(id);
      const slots = [0, 1, 2, 3, 4, 5, 6];
      return { fill: [at('leave-fill'), ...slots.map((s) => at('leave-fill' + s)), at('leave-line')], top: [at('sw-front'), ...slots.map((s) => at('leave-top-fill' + s)), at('leave-top-line'), at('leave-top-inner')],
        aa: [m.getPaintProperty('leave-fill', 'fill-antialias'), m.getPaintProperty('leave-fill3', 'fill-antialias'), m.getPaintProperty('leave-top-fill3', 'fill-antialias')] };
    });
    const rising = (a) => a.every((v, i) => v >= 0 && (i === 0 || v > a[i - 1]));
    ok(rising(lvLayers.fill) && rising(lvLayers.top) && lvLayers.aa[0] === false && lvLayers.aa[1] !== false && lvLayers.aa[2] !== false,
      `the leaving land is drawn a layer per slot, a people's land under it without a rim, and the states drawn again over it above the sweep (${lvLayers.fill.join('<')}; ${lvLayers.top.join('<')}; rims ${lvLayers.aa.join('/')})`);
    const mid = (set) => [...set].filter((v) => v > 0 && v < 1).length;
    const ez = await page.evaluate(() => { const c = window.__geo.map.lastChange; return { e: c.eases?.size || 0, f: c.fades?.size || 0, seen: 0 }; });
    ok(ez.e === 0 && ez.f >= 1 && mid(fxSeen.e) + mid(fxSeen.a) === 0, `1992: the leaving land eases away in steps (${ez.f} in-between values) and nothing flashes: no lighter tint, no outline blinking in and out (${mid(fxSeen.e) + mid(fxSeen.a)} seen)`);
    const calm = await page.evaluate(() => { const m = window.__geo.map.map; return { pop: !!m.getLayer('fx-pop') || !!m.getLayer('fx-line'), us: !!m.getLayer('us-flash'), edge: JSON.stringify(m.getPaintProperty('fx-edge', 'line-color')) }; });
    ok(!calm.pop && !calm.us && calm.edge === '["get","ce"]', `no white flash layers, and no outline layer to blink round new US states; the outline of changed land is in the new owner's colour (${calm.edge})`);
    // round 29: the next change does not bring back the land the last one took away. That land is hidden when its
    // change ends, and its states are cleared only once the next change's own leaving land is in: cleared when the
    // next change was set up, the last change's land, still in the source's tiles, came back at full strength, in
    // its colours of two maps ago, for a frame or more (playing from 1989: at the start of 1991 and of 1993)
    const stale = await page.evaluate(async () => {
      const M = window.__geo.map, m = M.map, S = (j) => m.getFeatureState({ source: 'leave', id: j }).o;
      const ids = [];
      for (let j = 0; j < 400; j++) if (S(j) !== undefined) ids.push(j);
      const atEnd = ids.map(S);
      const show0 = M.show;
      let seen = null;
      M.show = function (...a) { const r = show0.apply(this, a); if (!seen) seen = ids.map(S); return r; };
      const t = window.__geo.travel; t.full = true; t.durScale = 6;
      window.__geo.travelTo(1993);
      const t0 = performance.now();
      while (!seen && performance.now() - t0 < 60000) await new Promise((r) => setTimeout(r, 50));
      M.show = show0;
      return { n: ids.length, atEnd, seen };
    });
    await page.waitForFunction(() => !window.__geo.travel.running && !window.__geo.map._run, null, { timeout: 120000 });
    ok(stale.n > 0 && stale.atEnd.every((o) => o === 0) && stale.seen?.length === stale.n && stale.seen.every((o) => o === 0),
      `1992 -> 1993: the land 1992's change took away is hidden when that change ends (${stale.atEnd.filter((o) => o === 0).length} of ${stale.n} pieces), and stays hidden as the next change is set up (${(stale.seen || []).filter((o) => o === 0).length} of ${stale.n}) until that change's own land is in`);
    // round 30: land of one colour before and after a change keeps it while the change runs. A state that gains land
    // is held in the colour its label point had on the old map until its moment; read there only, land that had been
    // another state's took that colour too (-328: blue land went green for 0.15 s). And a people's land that changed
    // was laid over the new map whole, over states that covered it before and after (1717: land went pale)
    await page.evaluate(`window.__r30 = (${r30Lib.toString()})();`);
    const r30 = [...await r30Run(page, -331, -326), ...await r30Run(page, 1718, 1721)];
    const cov = r30.filter((p) => p.kind === 'cover' && p.far), und = r30.filter((p) => p.kind === 'under' && p.far);
    ok(cov.length >= 1 && und.length >= 1 && [...cov, ...und].every((p) => p.n >= 5 && p.near === 0),
      `-331 -> -326 and 1718 -> 1721: land of one colour before and after a change never takes another's while it runs: ${cov.length} points where a state gaining land was held in its label point's old colour (${cov.reduce((s, p) => s + p.near, 0)} frames in it), ${und.length} where a people's land that left lay under a state (${und.reduce((s, p) => s + p.near, 0)} frames in its colour), ${r30.reduce((s, p) => s + p.n, 0)} frames read`);
    // round 31: no outline blinks round new US states and territories: their fills ease in over the old date's
    // (an outline in the US line colour used to ease in and out round them, dark over the light fills); and an
    // occupation drawn with an outline of its own for each year keeps its wash and hatching where both lie (faded
    // out and in one over the other, they thinned halfway and came back, every year)
    await page.evaluate(`window.__r31 = (${r31Lib.toString()})();`);
    await page.evaluate(() => window.__geo.map.map.jumpTo({ center: [-86, 39.5], zoom: 4.2 }));
    const us31 = await r31Run(page, 1802, 1803, 'us');
    const edge31 = us31.pts.filter((p) => p.kind === 'edge' && p.n >= 5), in31 = us31.pts.filter((p) => p.kind === 'inner' && p.n >= 5 && p.a && p.z && Math.max(...p.a.map((v, i) => Math.abs(v - p.z[i]))) > 15);
    ok(edge31.length >= 5 && edge31.every((p) => p.dip <= 12) && in31.length >= 1 && in31.every((p) => p.mid >= 1 && p.back <= 8),
      `1802 -> 1803: no outline blinks round the new states and territories (${(us31.fresh || []).join(', ')}): at ${edge31.length} points on their borders inside the US the colour never goes more than ${Math.max(0, ...edge31.map((p) => p.dip))} darker than before and after it; inside ${[...new Set(in31.map((p) => p.id))].join(', ')} the territory's tint eases into the state's (${in31.map((p) => p.mid).join(', ')} frames between them, ${Math.max(0, ...in31.map((p) => p.back))} back at most)`);
    await page.evaluate(() => window.__geo.map.map.jumpTo({ center: [15, 50], zoom: 4 }));
    const oc31 = (await r31Run(page, 1917, 1918, 'occ')).pts.filter((p) => p.n >= 5);
    ok(oc31.length >= 4 && oc31.every((p) => p.dev <= 8),
      `1917 -> 1918: where both years' outlines of an occupation lie (the occupied north of France, the occupied west of Russia), its wash and hatching stay as they are while it takes its new shape: ${oc31.length} points, colour moved at most ${Math.max(0, ...oc31.map((p) => p.dev))} (${oc31.map((p) => p.dev).join(' ')}; ${JSON.stringify(oc31[0]?.a)} at the first)`);
    // round 32: the borders round land that a change holds in its old colour stay whole while it is held. The cover
    // that holds it lay over the inner half of the border round it and over the old map's lines (1518: a border
    // thinned for 1.3 s), and of the two copies of a border between two pieces that both change, each went with its
    // own piece (1519: the line stepped aside, then thinned, when the first went; js/outline.js now gives each
    // border line the piece across it, and the copy goes with whichever goes last)
    await page.goto(BASE + '?y=1718');
    await page.waitForFunction(() => window.__geo?.map?.ready && window.__geo.state.snapDoc?.groups, null, { timeout: 90000 });
    await page.evaluate(`window.__r32 = (${r32Lib.toString()})();`);
    const r32 = [...await r32Run(page, 1718, 1721), ...await r32Run(page, 1517, 1519)];
    const pts32 = r32.filter((p) => p.n >= 5 && p.same <= 12);
    ok(pts32.length >= 10 && pts32.every((p) => p.ex <= 20),
      `1718 -> 1721 and 1517 -> 1519: the borders round land held in its old colour stay whole while it is held: at ${pts32.length} points on them the colour stays within ${Math.max(0, ...pts32.map((p) => p.ex))} of its colour before or after the change (${pts32.map((p) => p.ex).join(' ')})`);
    // round 45: the states drawn over a change's leaving land on the old map are drawn again over it, where they meet
    // it, with their lines and the other side's copy of each of their borders (laid over the new map alone, the
    // leaving land covered its neighbour's side of the border, 1483 to 1490, and enclaves whole). 1486 -> 1487: some
    // are, and each line drawn again goes with its land. (The round 32 test above covers their lines: in 1517 -> 1519,
    // without the copy of the leaving land drawn over one of them on the old map, a border there went thin, to 21.)
    await page.goto(BASE + '?y=1486&v=flat');
    await page.waitForFunction(() => window.__geo?.map?.ready && window.__geo.state.snapDoc?.groups, null, { timeout: 90000 });
    await page.waitForTimeout(1500);
    const top45 = await page.evaluate(async () => {
      const M = window.__geo.map, t = window.__geo.travel, load0 = M._load;
      let data = null;
      // (_run: the change's own land. The map's warm-up puts a line of its own in that source some seconds after the
      // page opens, _warmUp in js/map.js; on a slow run it came just before the change and was taken for its land)
      M._load = function (id, fs) { if (id === 'leave' && fs.length && this._run && !data) data = fs; return load0.call(this, id, fs); };
      t.full = true; t.durScale = 6;
      window.__geo.travelTo(1487);
      const t0 = performance.now();
      while (!data && performance.now() - t0 < 30000) await new Promise((r) => setTimeout(r, 50));
      M._load = load0;
      if (!data) return { land: 0, lines: 0, orphan: 0, stat: 0 };
      // (a line drawn again goes with its land, or with the leaving land under it along their border)
      const ids = new Set(data.filter((f) => f.properties.ol !== 1).map((f) => f.id)), top = data.filter((f) => f.properties.top === 1);
      const ls = top.filter((f) => f.properties.ol === 1);
      return { land: top.length - ls.length, lines: ls.length, orphan: ls.filter((f) => !ids.has(f.id)).length, stat: M.lastChange?.top || 0 };
    });
    await page.waitForFunction(() => !window.__geo.travel.running && !window.__geo.map._run, null, { timeout: 120000 });
    ok(top45.land >= 3 && top45.lines > top45.land && top45.orphan === 0 && top45.stat >= 3,
      `1486 -> 1487: the states drawn over the leaving land are drawn again over it, with their lines (${top45.stat} states, ${top45.land} pieces of land, ${top45.lines} line pieces, ${top45.orphan} without their land)`);
    await page.evaluate(() => { window.__geo.travel.durScale = 1; });
    // round 33: playing, the occupations of the coming years are loaded ahead, hidden, so that an occupation's fade
    // starts with its change. Loaded at the change, its outlines came in up to a second late, and an occupation
    // drawn with an outline of its own for each year lost its hatching between its two outlines (over Poland, in
    // the occupied west of Russia, around the changes of 1917 and 1918)
    await page.goto(BASE + '?y=1913&v=flat');
    await page.waitForFunction(() => window.__geo?.map?.ready && window.__geo.state.snapDoc?.groups && window.__geo.travel, null, { timeout: 90000 });
    await page.waitForTimeout(1500);
    await page.evaluate(() => {
      const G = window.__geo, M = G.map, m = M.map, so = M.setOccupied;
      G.travel.full = true;
      const r = (window.__r33 = { calls: [], h: [] });
      M.setOccupied = function (feats, opt) {
        const out = so.apply(this, arguments);
        r.calls.push({ y: G.state.year, fade: !!this._occ?.fade, started: !!this._occ?.fade?.started });
        return out;
      };
      // in every frame of 1917 and 1918: the hatching's opacity at a point in occupied Poland (the larger of the
      // two outlines' while one takes the other's place; 'occ' layer: coalesce(h, o, 1))
      m.on('render', () => {
        if (G.state.year < 1917 || G.state.year > 1918) return;
        const p = m.project([21.2, 51.4]);
        let h = 0;
        for (const f of m.queryRenderedFeatures([p.x, p.y], { layers: ['occ'] })) {
          const s = m.getFeatureState({ source: 'occ', id: f.id });
          h = Math.max(h, s.h ?? s.o ?? 1);
        }
        r.h.push(Math.round(h * 100) / 100);
      });
    });
    await page.selectOption('#speedSel', '5');
    await page.click('#playBtn');
    await page.waitForFunction(() => window.__geo.state.year >= 1919, null, { timeout: 120000 }).catch(() => {});
    await page.click('#playBtn');
    await page.waitForFunction(() => !window.__geo.travel.running, null, { timeout: 60000 }).catch(() => {});
    const r33 = await page.evaluate(() => { window.__geo.travel.full = false; return window.__r33; });
    const ch33 = r33.calls.filter((c) => c.y === 1917 || c.y === 1918);
    ok(ch33.length >= 2 && ch33.every((c) => c.fade && c.started) && r33.h.length >= 3 && Math.min(...r33.h) >= 0.7,
      `playing 1913 to 1919: the occupations' fades of 1917 and 1918 start with their changes, their outlines loaded ahead (${ch33.map((c) => `${c.y}: ${c.started ? 'at once' : c.fade ? 'waiting' : 'none'}`).join(', ')}), and over occupied Poland the hatching stays (opacity at least ${Math.min(...r33.h)} in ${r33.h.length} frames)`);
    // round 34: Poland from September 1939 to June 1941 is drawn in two parts, the German and the Soviet, each in
    // its occupier's colour (Cliopatria's outlines, of 1940 for 1939, which has none), instead of all of it in
    // Germany's; the year's legend lists the two parts instead of the whole country
    await page.goto(BASE + '?y=1940&v=flat');
    await waitH1(page, 'The world in 1940');
    await page.waitForFunction(() => window.__geo?.map?.map.getSource('occ') && window.__geo.map.map.querySourceFeatures('occ').some((f) => f.properties.by === 'the Soviet Union'), null, { timeout: 30000 }).catch(() => {});
    await page.waitForFunction(() => [...document.querySelectorAll('#panelBody .worldnote')].some((e) => /occupied east of Poland/.test(e.innerText)), null, { timeout: 30000 }).catch(() => {});
    const lg40 = await page.evaluate(() => ({ leg: [...document.querySelectorAll('#panelBody .worldnote')].map((e) => e.innerText).find((t) => /^occupied/.test(t)) || '',
      by: [...new Set(window.__geo.map.map.querySourceFeatures('occ').filter((f) => /Poland/.test(f.properties.l)).map((f) => `${f.properties.l}/${f.properties.by}`))] }));
    const lgOf = (who) => ((lg40.leg.match(new RegExp(`by ${who}: ([^;]*)`)) || [])[1] || '').split('. On the map')[0].split(', ');
    const lgDe = lgOf('Germany'), lgSu = lgOf('the Soviet Union');
    ok(lgDe.includes('the occupied west of Poland') && !lgDe.includes('Poland') && lgSu.includes('the occupied east of Poland')
      && lg40.by.some((v) => /east of Poland\/the Soviet Union/.test(v)) && lg40.by.some((v) => /west of Poland\/Germany/.test(v)) && !lg40.by.includes('Poland/Germany'),
      `1940: Poland is hatched in two parts, German and Soviet (${lg40.by.join(', ')}), and the year's legend lists the parts, not the whole country (by Germany: ${lgDe.join(', ')}; by the Soviet Union: ${lgSu.join(', ')})`);
    await page.goto(BASE + '?y=1940&v=flat&c=Poland');
    await waitH1(page, 'Poland');
    await page.waitForSelector('#panelBody .occ', { timeout: 30000 }).catch(() => {});
    await page.waitForFunction(() => document.querySelectorAll('#panelBody .occ').length >= 3, null, { timeout: 30000 }).catch(() => {});
    const pl40 = await page.evaluate(() => [...document.querySelectorAll('#panelBody .occ')].map((e) => e.innerText).join(' | '));
    ok(/occupied west of Poland: held by Germany/i.test(pl40) && /occupied east of Poland: held by the Soviet Union/i.test(pl40),
      '1940: the Poland panel describes both parts and who held each');
    await page.goto(BASE + '?y=1939&d=10-1&v=flat&c=Poland');
    await waitH1(page, 'Poland');
    await page.waitForSelector('#panelBody .occ', { timeout: 30000 }).catch(() => {});
    await page.waitForFunction(() => /held by the Soviet Union/.test(document.querySelector('#panelBody')?.innerText || ''), null, { timeout: 30000 }).catch(() => {});
    const pl39 = await page.evaluate(() => [...document.querySelectorAll('#panelBody .occ')].map((e) => e.innerText).join(' | '));
    ok(/held by the Soviet Union, outline of 1940/.test(pl39), '1 October 1939: the Soviet part of Poland is drawn from Cliopatria\'s outline of 1940, and the panel names that year');
    // round 37: the maps draw the Ottoman Empire whole until the mandates of 1920; the parts that British, French
    // and Russian forces held in and after the First World War are hatched (Cliopatria's outlines cut to it)
    await page.goto(BASE + '?y=1917&v=flat');
    await waitH1(page, 'The world in 1917');
    await page.waitForFunction(() => window.__geo?.map?.map.getSource('occ') && window.__geo.map.map.querySourceFeatures('occ').some((f) => f.properties.by === 'Russia'), null, { timeout: 30000 }).catch(() => {});
    const ot17 = await page.evaluate(() => [...new Set(window.__geo.map.map.querySourceFeatures('occ').filter((f) => /Mesopotamia|Anatolia/.test(f.properties.l)).map((f) => `${f.properties.l}/${f.properties.by}`))]);
    ok(ot17.includes('occupied Mesopotamia/the United Kingdom') && !ot17.some((l) => /Palestine/.test(l)) && ot17.includes('occupied eastern Anatolia/Russia'),
      `1 July 1917: British-held Mesopotamia (not yet southern Palestine) and the Russian-held east of the Ottoman Empire are hatched (${ot17.join(', ')})`);
    // the south of Palestine is in the British part only from the capture of Beersheba (31 October 1917); the note
    // links its two articles by title
    await page.goto(BASE + '?y=1917&d=12-15&v=flat&c=Ottoman+Empire');
    await waitH1(page, 'Ottoman Empire');
    await page.waitForFunction(() => /southern Palestine: held by/.test(document.querySelector('#panelBody')?.innerText || ''), null, { timeout: 30000 }).catch(() => {});
    const ot17d = await page.evaluate(() => [...document.querySelectorAll('#panelBody .occ')].map((e) => e.innerText).join(' | '));
    ok(/Mesopotamia and southern Palestine: held by the United Kingdom, outline of 1917\./.test(ot17d) && /Sources: Mesopotamian campaign, Sinai and Palestine campaign/.test(ot17d),
      `15 December 1917: the British part takes in southern Palestine, and its note links both articles (${ot17d.slice(0, 160)})`);
    await page.goto(BASE + '?y=1919&v=flat&c=Ottoman+Empire');
    await waitH1(page, 'Ottoman Empire');
    await page.waitForFunction(() => document.querySelectorAll('#panelBody .occ').length >= 2, null, { timeout: 30000 }).catch(() => {});
    const ot19 = await page.evaluate(() => ({ occ: [...document.querySelectorAll('#panelBody .occ')].map((e) => e.innerText).join(' | '), t: document.querySelector('#panelBody').innerText }));
    ok(/Mesopotamia and the Straits: held by the United Kingdom, outline of 1919/.test(ot19.occ) && /Cilicia: held by France, outline of 1919/.test(ot19.occ) && !/King of the Hejaz/.test(ot19.t),
      `1919: the Ottoman Empire panel lists the British and the French parts (${ot19.occ.slice(0, 200)})`);
    await page.goto(BASE + '?y=1919&v=flat&c=Kingdom+of+Hejaz');
    await waitH1(page, 'Kingdom of Hejaz');
    const hj19 = await page.waitForFunction(() => /King of the Hejaz in June 1916/.test(document.querySelector('#panelBody')?.innerText || ''), null, { timeout: 30000 }).then(() => true, () => false);
    ok(hj19, '1919: the Kingdom of Hejaz is drawn apart from the Ottoman Empire, with the note on its king');
    // round 38: the land no state or colony had reached (inland Africa in 1886) is filled as the maps before 1886
    // are: states Cliopatria has (tools/curated/dated_fill.json) and the sketch maps' peoples and regions
    await page.goto(BASE + '?y=1886&v=flat');
    await waitH1(page, 'The world in 1886');
    await page.waitForFunction(() => window.__geo?.state?.snapDoc?.src === 'dated', null, { timeout: 60000 }).catch(() => {});
    const s86 = await page.evaluate(() => { const d = window.__geo.state.snapDoc; return { all: d.polities.map((p) => p.n), fill: d.polities.filter((p) => p.fill).map((p) => p.n), under: d.polities.filter((p) => p.under).map((p) => p.n) }; });
    ok(['Sokoto Caliphate', 'Mahdist State', 'Ashanti Empire'].every((n) => s86.fill.includes(n)) && ['Emirate of Jabal Shammar', 'Greenland'].every((n) => s86.all.includes(n) && !s86.fill.includes(n)) && ['Buganda', 'Tuareg and other Saharan peoples'].every((n) => s86.under.includes(n)),
      `1886: states no colony had reached are drawn from Cliopatria (${s86.fill.length}: ${s86.fill.slice(0, 6).join(', ')} …) and the sketch map's regions under them (${s86.under.length})`);
    await page.goto(BASE + '?y=1890&v=flat&c=Mahdist+State');
    await waitH1(page, 'Mahdist State');
    const md90 = await page.evaluate(() => document.querySelector('#panelBody').innerText);
    ok(/Cliopatria's outline of Mahdist State for .*drawn where no colony had reached/.test(md90), `1890: the Mahdist State's panel says the outline is Cliopatria's (${(md90.match(/Cliopatria's outline of[^\n]*/) || [''])[0]})`);
    // no land is blank between two dates: West Africa in 1904 is the French colonies, in the French Empire's colour
    await page.goto(BASE + '?y=1904&v=flat');
    await waitH1(page, 'The world in 1904');
    await page.waitForFunction(() => window.__geo?.state?.snapDoc?.src === 'dated' && window.__geo.state.snapDoc.groups?.length, null, { timeout: 60000 }).catch(() => {});
    const fw04 = await page.evaluate(() => {
      const d = window.__geo.state.snapDoc, of = (n) => d.polities.find((p) => p.n === n), g = (n) => { const p = of(n); return p ? d.groups?.[p.g]?.name : null; };
      return { niger: g('Niger'), senegal: g('Senegal'), guinea: g('French Guinea'), a: d.polities.filter((p) => d.groups?.[p.g]?.name === 'French Empire').reduce((t, p) => t + (p.a || 0), 0) };
    });
    ok(fw04.niger === 'French Empire' && fw04.senegal === 'French Empire' && fw04.guinea === 'French Empire' && fw04.a > 7e6, `1904: Niger, Senegal and French Guinea are in the French Empire (${Math.round(fw04.a / 1000)}k km² in all)`);
    await page.goto(BASE + '?y=1950&v=flat&c=Greenland');
    await waitH1(page, 'Greenland');
    const gl50 = await page.evaluate(() => document.querySelector('#panelBody').innerText);
    ok(/Part of\s*Danish Realm/.test(gl50), '1950: Greenland is on the map, part of the Danish Realm');
    // Svalbard: in Norway from 1926 (the Svalbard Treaty came into force on 14 August 1925), nobody's before
    const sv = await page.evaluate(async () => {
      const inRing = (x, y, r) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c; } return c; };
      const at = (x, y) => { const d = window.__geo.state.snapDoc; const f = d.features.find((ft) => ft.geometry && (ft.geometry.type === 'Polygon' ? [ft.geometry.coordinates] : ft.geometry.coordinates).some((q) => inRing(x, y, q[0]))); return f ? d.polities[f.properties.k].n : null; };
      const out = { 1950: at(16, 78.6) };
      await window.__geo.goToYear(1920); for (let i = 0; i < 100 && window.__geo.state.snapDoc?.fy !== 1920; i++) await new Promise((r) => setTimeout(r, 200));
      out[1920] = at(16, 78.6);
      return out;
    });
    ok(sv[1950] === 'Norway' && sv[1920] === null, `Svalbard is drawn in Norway in 1950 (${sv[1950]}) and in no state in 1920 (${sv[1920]})`);
    // round 22: the powers choose their colours in the order of the largest each ever is (data/ranks.json), the same
    // in every year: by their size in the year shown, neighbours of about the same size took turns to choose first
    await page.goto(BASE + '?y=1840');
    await waitH1(page, 'The world in 1840');
    await page.waitForFunction(() => window.__geo?.state?.snapDoc?.groups?.length, null, { timeout: 60000 });
    const cols = [];
    for (const y of await page.evaluate(() => [1840, ...window.__geo.stopsBetween(1840, 1870)])) {
      await page.evaluate((y) => window.__geo.goToYear(y), y);
      await page.waitForFunction((y) => { const s = window.__geo.state; return s.year === y && s.snapDoc?.fy === y && s.snapDoc.groups.every((g) => g.kind === 'region' || g.color); }, y, { timeout: 60000 });
      cols.push(await page.evaluate(() => { const d = window.__geo.state.snapDoc; const c = (pk) => d.groups.filter((g) => g.pk === pk).sort((a, b) => b.area - a.area)[0]?.color; return [d.fy, c('britain'), c('russia')]; }));
    }
    const brC = new Set(cols.map((c) => c[1])), ruC = new Set(cols.map((c) => c[2]));
    ok(cols.length >= 20 && brC.size === 1 && ruC.size === 1 && [...brC][0] !== [...ruC][0],
      `1840 to 1870 (${cols.length} maps): the British Empire keeps one colour (${[...brC].join(', ')}) and the Russian Empire another (${[...ruC].join(', ')}); they used to trade red and blue six times`);
    // round 36: the colour each power keeps from one map to the next (data/colorplan.json, tools/build_colors.mjs).
    // Choosing afresh in every year, a power whose colour a neighbour took changed colour while they bordered and
    // changed back when the border went: France 1882 to 1885, Indonesia 1949; and the United States from 1868 to
    // 1886 for its concession in Tianjin (a tiny part of a shape no longer makes a neighbour for the colours)
    const keeps = async (y0, y1, pks) => {
      const seen = {};
      for (const y of await page.evaluate(([a, b]) => [a, ...window.__geo.stopsBetween(a, b)], [y0, y1])) {
        await page.evaluate((y) => window.__geo.goToYear(y), y);
        await page.waitForFunction((y) => { const s = window.__geo.state; return s.year === y && s.snapDoc?.fy === y && s.snapDoc.groups.every((g) => g.kind === 'region' || g.color); }, y, { timeout: 60000 });
        const c = await page.evaluate((pks) => { const d = window.__geo.state.snapDoc; return pks.map((pk) => d.groups.filter((g) => g.pk === pk).sort((a, b) => b.carea - a.carea)[0]?.color || null); }, pks);
        pks.forEach((pk, i) => { if (c[i]) (seen[pk] ||= new Set()).add(c[i]); });
      }
      return seen;
    };
    const k60 = await keeps(1860, 1890, ['usa', 'france']);
    const k45 = await keeps(1945, 1955, ['indonesia']);
    ok(k60.usa?.size === 1 && k60.france?.size === 1 && k45.indonesia?.size === 1,
      `1860 to 1890 the United States (${[...(k60.usa || [])].join(', ')}) and France (${[...(k60.france || [])].join(', ')}), and 1945 to 1955 Indonesia (${[...(k45.indonesia || [])].join(', ')}), keep one colour each`);
    const colorsAt = () => page.evaluate(() => { const d = window.__geo.state.snapDoc; return d.groups.filter((g) => g.kind !== 'region').map((g) => g.pk + '|' + g.name + '=' + g.color).sort().join(' '); });
    const atYear36 = async (y) => {
      await page.evaluate((y) => window.__geo.goToYear(y), y);
      await page.waitForFunction((y) => { const s = window.__geo.state; return s.year === y && s.snapDoc?.fy === y && s.snapDoc.groups.every((g) => g.kind === 'region' || g.color); }, y, { timeout: 60000 });
    };
    await atYear36(1949); await atYear36(1950);
    const c50a = await colorsAt();
    await atYear36(1700); await atYear36(1950);
    const c50b = await colorsAt();
    ok(c50a === c50b && c50a.length > 500, `1950 has the same colours reached from 1949 and from 1700 (${c50a.split(' ').length} groups)`);
    // round 17: a state about to take land is announced (arrows, and the edge of that land in its colour), and
    // the land is then taken slice by slice from the taker's side
    await page.goto(BASE + '?y=1939&v=flat');
    await waitH1(page, 'The world in 1939');
    await page.waitForFunction(() => window.__geo?.map?.advanceShown?.arrows > 0, null, { timeout: 60000 }).catch(() => {});
    await page.waitForTimeout(1200);   // the preview eases in
    const adv0 = await page.evaluate(() => { const M = window.__geo.map, d = window.__geo.state.snapDoc, st = M.advanceState(); return { ...M.advanceShown, frac: st?.target, P: st?.P, who: (st?.pieces || []).map((i) => d.polities[d.features[i].properties.k].n).sort().join(', ') }; });
    ok(adv0.arrows >= 3 && adv0.bites >= 3 && adv0.mode === 'pre' && /Estonia/.test(adv0.who) && /Latvia/.test(adv0.who) && /Lithuania/.test(adv0.who) && adv0.frac > 0.1 && adv0.P.every((x) => Math.abs(x - adv0.frac) < 1e-6),
      `1939, a year before the Soviet Union takes the Baltic states: ${adv0.arrows} arrows and ${adv0.bites} edges of land already in the taker's colour (${adv0.who}; ${Math.round((adv0.frac || 0) * 100)}% of the way in)`);
    await page.evaluate(() => { const t = window.__geo.travel; t.full = true; t.durScale = 5; window.__geo.travelTo(1940); });
    await page.waitForFunction(() => window.__geo.map._run?.t0 != null, null, { timeout: 60000 }).catch(() => {});
    await page.waitForTimeout(800);
    const advRun = await page.evaluate(async () => { const M = window.__geo.map; const d = await M.map.getSource('sw').getData(); const st = M.advanceState(); return { strips: d.features.filter((f) => f.properties.t === 's').length, fronts: d.features.filter((f) => f.properties.t === 'f').length, arrows: M.advanceShown?.arrows, mode: st?.mode, P: st?.P }; });
    await page.waitForFunction(() => !window.__geo.travel.running && !window.__geo.map._run, null, { timeout: 120000 });
    await page.waitForTimeout(1500);
    const adv1 = await page.evaluate(() => ({ ...window.__geo.map.advanceShown, y: window.__geo.state.year }));
    ok(advRun.strips >= 60 && advRun.fronts >= 30 && advRun.arrows >= 3 && advRun.mode === 'run' && advRun.P.some((x) => x > 0.21) && adv1.y === 1940 && adv1.arrows === 0,
      `1940: the land taken is swept across from the taker's side, a border line moving with the front, the arrows growing with it (${advRun.strips} slices, ${advRun.fronts} front lines, ${advRun.arrows} arrows while it runs, fronts at ${(advRun.P || []).map((x) => x.toFixed(2)).join(', ')}; ${adv1.arrows} arrows left afterwards)`);
    await page.evaluate(() => { window.__geo.travel.durScale = 1; window.__geo.travel.full = false; });
    // playing at Normal speed (a year: 200 ms) a change the eye can follow gets the time its sweep needs
    await page.goto(BASE + '?y=1938&v=flat&at=22,52,3.3');
    await waitH1(page, 'The world in 1938');
    await page.waitForFunction(() => window.__geo?.travel && window.__geo.state.snapDoc, null, { timeout: 60000 });
    await page.evaluate(() => {
      const M = window.__geo.map, o = M.show.bind(M);
      window.__geo.travel.full = true;
      window.__held = [];
      M.show = (id, doc, opts) => { window.__held.push({ px: Math.round(M.sweepPx(doc)), dur: opts?.dur }); return o(id, doc, opts); };
    });
    await page.selectOption('#speedSel', '5');
    await page.click('#playBtn');
    await page.waitForFunction(() => window.__geo.state.year >= 1941, null, { timeout: 240000 }).catch(() => {});
    await page.click('#playBtn');
    await page.waitForFunction(() => !window.__geo.travel.running, null, { timeout: 60000 }).catch(() => {});
    const hd = await page.evaluate(() => ({ log: window.__held, held: window.__geo.travel.stats.held }));
    ok(hd.held >= 1 && hd.log.some((e) => e.px >= 40 && e.dur === 640) && hd.log.filter((e) => e.px < 40).every((e) => e.dur !== 640),
      `playing at Normal speed, a change with land taken that is drawn large (the Baltic states in 1940) gets ${Math.max(...hd.log.map((e) => e.dur))} ms for its sweep; the others keep the pace (${hd.log.map((e) => `${e.px} px: ${e.dur} ms`).join(', ')})`);
    await page.evaluate(() => { window.__geo.travel.full = false; });
    await page.goto(BASE + '?y=1938&v=flat');
    await waitH1(page, 'The world in 1938');
    await page.waitForFunction(() => window.__geo?.travel && window.__geo.state.snapDoc, null, { timeout: 60000 });
    const key38 = await page.evaluate(() => window.__geo.state.snapDoc.key);
    await page.click('#nextChange');
    await page.waitForFunction(() => window.__geo.state.year > 1938 && !window.__geo.travel.running, null, { timeout: 60000 });
    const nc = await page.evaluate(() => ({ y: window.__geo.state.year, key: window.__geo.state.snapDoc.key }));
    ok(nc.y >= 1939 && nc.key !== key38, `"Next change" goes from 1938 to ${nc.y}, the next year whose borders differ`);
    await page.click('#prevChange');
    await page.waitForFunction((y) => window.__geo.state.year < y && !window.__geo.travel.running, nc.y, { timeout: 60000 });
    ok(await page.evaluate(() => window.__geo.state.year) === nc.y - 1, '"Previous change" goes back to the last year of the earlier borders');
    const tk = await page.evaluate(() => [...document.querySelectorAll('#ticks b')].map((b) => b.textContent));
    ok(tk.length >= 8 && tk.some((t) => / BC$/.test(t)) && tk.some((t) => /^AD /.test(t)) && tk.includes('1900'), `the timeline has labelled ticks (${tk.join(', ')})`);
    ok((await page.locator('[data-step]').count()) === 0 && (await page.locator('#speedSel option').count()) === 4, 'no +1/+10/+100 buttons; one speed control with 4 named speeds');

    ok(errors.length === 0, `no console errors in desktop part 4${errors.length ? ': ' + errors.slice(0, 5).join(' | ') : ''}`);
    await page.context().close();
    }
    if (part(5)) {
    const { page, errors } = await newPage(browser, { width: 1280, height: 800 });
    await page.goto(BASE + '?y=1914');
    await waitH1(page, 'The world in 1914');
    // ---------------- round 8: war on the map and the key ----------------
    await page.goto(BASE + '?y=1916&v=flat');
    await waitH1(page, 'The world in 1916');
    await waitEvents(page);
    await page.waitForSelector('.warmk', { timeout: 30000 });
    const wm = await page.evaluate(() => ({ all: document.querySelectorAll('.warwrap:not(.gone)').length, shown: [...document.querySelectorAll('.warwrap:not(.gone)')].filter((e) => getComputedStyle(e).display !== 'none').length,
      edge: window.__geo.map.map.getLayoutProperty('war-edge', 'visibility'), wars: [...document.querySelectorAll('#key .kwars button')].map((b) => b.textContent) }));
    ok(wm.shown >= 3 && wm.shown <= 11 && wm.all <= 27, `1916: ${wm.shown} war markers at world zoom (of ${wm.all}, capped)`);
    ok(wm.edge === 'visible' && wm.wars.some((w) => /World War I/.test(w)), `1916: land with battles is edged in red and the key names the major wars (${wm.wars.slice(0, 3).join(', ')})`);
    const bt = page.locator('.warwrap:not(.minor) .warmk.battle').first();
    const btName = await bt.getAttribute('aria-label');
    await bt.evaluate((el) => el.click());
    await page.waitForFunction(() => /Battle/.test(document.querySelector('#panelBody .kicker')?.textContent || ''), null, { timeout: 30000 });
    const btText = await page.locator('#panelBody').innerText();
    ok(/Part of/i.test(btText) && (await page.evaluate(() => window.__geo.state.year)) === 1916, `clicking a battle marker opens it in 1916 with its war ("${btName.slice(0, 60)}")`);
    ok(await page.locator('#key .key-toggle').isVisible() && /One solid colour per state/.test(await page.locator('#key').innerText()) && /Large flag under a name = the state's own flag in that year/.test(await page.locator('#key').innerText()) && /Occupied/.test(await page.locator('#key').innerText()), 'the map key is visible and explains states, empires, occupation, war and events');
    await page.locator('#key input[type=checkbox]').uncheck();
    await page.waitForTimeout(500);
    ok(await page.evaluate(() => [...document.querySelectorAll('.warwrap')].every((e) => getComputedStyle(e).display === 'none') && window.__geo.map.map.getLayoutProperty('war-edge', 'visibility') === 'none'), 'the key turns the war layer off');
    await page.locator('#key input[type=checkbox]').check();
    // round 14: plain solid black borders (no pale casing, no coloured rim), bold black names with no halo,
    // a small red war marker with a sword through it, white bars with blue buttons
    await page.waitForFunction(() => window.__geo.map.map.isSourceLoaded('labels'), null, { timeout: 30000 }).catch(() => {});
    await page.waitForTimeout(1500);
    const look = await page.evaluate(() => {
      const M = window.__geo.map, m = M.map, sid = M.active, ids = m.getStyle().layers.map((l) => l.id);
      const lbl = ['lbl-xs', 'lbl-s', 'lbl-part', 'lbl-m', 'lbl-l', 'lbl-l-fb', 'lbl-l-line', 'lbl-emp', 'lbl-emp-fb', 'lbl-emp-line'];
      const r = (el) => el.getBoundingClientRect();
      const mk = document.querySelector('.warwrap:not(.minor) .warmk');
      return {
        casing: ids.filter((id) => /^(fcase|glow)/.test(id)),
        bord: [m.getPaintProperty('bord' + sid, 'line-color'), JSON.stringify(m.getPaintProperty('bord' + sid, 'line-width')).includes('"pa"'), m.getLayoutProperty('bord' + sid, 'line-join')],
        old: ids.filter((id) => /^(fline|line\d)/.test(id)),
        halo: lbl.map((l) => m.getPaintProperty(l, 'text-halo-width')),
        color: [...new Set(lbl.map((l) => JSON.stringify(m.getPaintProperty(l, 'text-color'))))],
        tones: m.queryRenderedFeatures({ layers: lbl }).map((f) => [f.properties.n, f.properties.lc]),
        font: [...new Set(lbl.map((l) => m.getLayoutProperty(l, 'text-font').join()))],
        peoples: m.getPaintProperty('lbl-people', 'text-halo-width'),
        mk: mk ? [Math.round(r(mk.querySelector('svg')).width), mk.querySelector('circle')?.getAttribute('fill'), !!mk.querySelector('g[transform^="rotate"]'), Math.round(r(mk).width)] : null,
        top: getComputedStyle(document.querySelector('.top')).backgroundColor, bar: getComputedStyle(document.querySelector('.timebar')).backgroundColor,
        go: getComputedStyle(document.querySelector('.go')).backgroundColor, yearFont: getComputedStyle(document.querySelector('.year-input')).fontFamily,
        eras: getComputedStyle(document.querySelector('.eras > span') || document.body).fontVariantCaps,
      };
    });
    ok(look.casing.length === 0 && look.bord[0] === '#ffffff' && look.bord[1] && look.bord[2] === 'round' && look.old.length === 0,
      `borders are one thin white line (by day), no casing or rim layers (${look.casing.length} casing layers; border ${look.bord.join(' ')}; old border layers ${look.old.length})`);
    ok(look.halo.every((w) => w === 1.1) && look.peoples === 0 && look.color.length === 1 && look.color[0] === JSON.stringify(['match', ['get', 'lc'], 'dark', '#ffffff', 'light', '#111111', '#111111']) && look.font.length === 1 && look.font[0] === 'Atlas Sans Bold',
      `state and empire names are bold, black or white by the land under them, with a soft thin halo (${look.font.join()}, halos ${[...new Set(look.halo)].join()})`);
    const darkL = look.tones.filter((t) => t[1] === 'dark').map((t) => t[0]), lightL = look.tones.filter((t) => t[1] === 'light').map((t) => t[0]);
    // by day the solid colours are light, so nearly every name is black; white stays for the few names over deep colours
    ok(lightL.length && darkL.length <= lightL.length / 3, `names are black over light land and white only over dark land (white: ${[...new Set(darkL)].slice(0, 4).join(', ') || 'none'}; black: ${[...new Set(lightL)].slice(0, 4).join(', ')})`);
    ok(look.mk && look.mk[0] <= 18 && /^#(d9261c|e0261b)$/.test(look.mk[1]) && look.mk[2] && look.mk[3] >= 24, `war markers are small red discs with a sword through them, in a 24 px touch target (${look.mk && look.mk.join(' ')})`);
    ok(/255/.test(look.top) && /255/.test(look.bar) || /srgb 1 1 1/.test(look.top + look.bar) ? look.go === 'rgb(37, 99, 235)' && /Inter/.test(look.yearFont) && look.eras === 'normal' : false,
      `white top and time bars, a blue Go button, Inter text in normal case (${look.top}, ${look.bar}, ${look.go}, ${look.yearFont.split(',')[0]}, caps ${look.eras})`);
    await page.click('#key .key-toggle');
    ok(await page.locator('#keyBody').isHidden(), 'the key collapses');
    await page.click('#key .key-toggle');
    // ---------------- flags: fills from today's country's flag, badges with the flag at the time ----------------
    const { page: fp, errors: fErr, ctx: fCtx } = await newPage(browser, { width: 1280, height: 800 });
    const atYear = async (y, view, fill = '') => {
      await fp.goto(BASE + '?y=' + y + fill);
      await waitH1(fp, 'The world in ' + y);
      await fp.waitForFunction((yy) => window.__geo?.state.year === yy && window.__geo.state.snapDoc && window.__geo.map?.ready, y, { timeout: 60000 });
      if (view) await fp.evaluate((v) => window.__geo.map.map.jumpTo(v), view);
      await fp.waitForFunction(() => window.__geo.map.badgeCount > 0, null, { timeout: 30000 }).catch(() => {});
      await fp.waitForTimeout(3000);
      // badges placed on screen (each layer on its own: MapLibre can throw on a query across layers while a
      // symbol source is being replaced; then ask again)
      let last = [];
      for (let i = 0; i < 20; i++) {
        try {
          last = await fp.evaluate(() => ['badge-lo', 'badge-hi'].flatMap((l) => window.__geo.map.map.queryRenderedFeatures({ layers: [l] }))
            .map((f) => ({ n: f.properties.n, id: f.properties.id, a: f.properties.a, file: window.__geo.flagFor(f.properties.n, window.__geo.state.year)?.file || '' })));
          if (last.length) return last;
        } catch (e) { if (i > 15) throw e; }
        await fp.waitForTimeout(1000);   // badges come in once the map rests and the era's sheet is loaded
      }
      return last;
    };
    const world = { center: [40, 35], zoom: 1.6 };
    const b50 = await atYear(1950, world);
    ok(b50.some((b) => b.n === 'Soviet Union' && /Soviet Union/.test(b.file)), `1950 at world zoom: the Soviet Union has a badge with the Soviet flag (${b50.length} badges: ${b50.slice(0, 6).map((b) => b.n).join(', ')})`);
    ok(b50.length >= 6 && b50.length <= 45 && b50.every((b) => b.a >= 150000), `1950 at world zoom: the larger states carry their flag, at most 45 (${b50.length}; smallest ${Math.min(...b50.map((b) => b.a))} km2)`);
    const nb = await fp.evaluate(() => {
      const d = window.__geo.state.snapDoc; let pairs = 0, bad = 0, min = 9;
      for (const [i, js] of d.adj) for (const j of js) {
        const a = d.groups[i], b = d.groups[j];
        if (i >= j || a.kind === 'region' || b.kind === 'region') continue;
        pairs++; const dd = window.__geo.hexDist(a.color, b.color); min = Math.min(min, dd); if (a.color === b.color || dd < 0.08) bad++;
      }
      const ru = d.groups.find((g) => g.name === 'Soviet Union');
      return { pairs, bad, min: Math.round(min * 1000) / 1000, ru: ru && ru.iso };
    });
    ok(nb.pairs > 100 && nb.bad === 0 && nb.ru === 'RU', `1950: all ${nb.pairs} neighbouring fills differ (closest pair ${nb.min} in OKLab), the Soviet Union is filled from Russia's flag (${nb.ru})`);
    await fp.evaluate(() => window.__geo.selectPolityByName('Soviet Union', { fly: false }));
    await fp.waitForSelector('#panelBody .flagbox img', { timeout: 30000 });
    ok(/Soviet Union/.test(await fp.locator('#panelBody .flagbox').innerText()) && /shown for 19\d\d to 19\d\d/.test(await fp.locator('#panelBody .flagbox').innerText()), 'the Soviet Union panel shows its flag larger, with its name and years');
    const europe = { center: [14, 50], zoom: 3.6 };
    const b40 = await atYear(1940, europe);
    ok(b40.some((b) => b.n === 'Germany' && /Flag of Germany \(1935–1945\)/.test(b.file)), `1940 in Europe: Germany's badge is the swastika flag of 1935 to 1945 (${b40.map((b) => b.n).join(', ')})`);
    const sw = (bs) => bs.filter((b) => /1935–1945/.test(b.file)).length;
    const b30 = await atYear(1930, europe);
    const f30 = await fp.evaluate(() => window.__geo.flagFor('Germany', 1930)?.file || '');
    ok(sw(b30) === 0 && /3-2/.test(f30), `1930: no swastika flag; Germany's badge is the Weimar black-red-gold (${f30})`);
    const b46 = await atYear(1946, europe);
    ok(sw(b46) === 0, `1946: no swastika flag on the map (${b46.length} badges)`);
    const b00 = await atYear(1900, world);
    ok(b00.some((b) => b.n === 'Russian Empire' && /Flag of Russia/.test(b.file)), `1900 at world zoom: the Russian Empire has a badge with its flag (${b00.map((b) => b.n).join(', ')})`);
    ok(b00.every((b) => b.a >= 100000) && !b00.some((b) => /Luxembourg|Montenegro|Andorra|Monaco/.test(b.n)), `1900 at world zoom: no badge on the smallest states (smallest ${Math.min(...b00.map((b) => b.a))} km2)`);
    ok(fErr.length === 0, `no console errors on the flag checks${fErr.length ? ': ' + fErr.slice(0, 3).join(' | ') : ''}`);

    ok(errors.length === 0, `no console errors on desktop${errors.length ? ': ' + errors.slice(0, 5).join(' | ') : ''}`);

    // reduced motion: no animation, the year changes at once
    {
      const ctxR = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1, reducedMotion: 'reduce' });
      const pr = await ctxR.newPage();
      const errR = [];
      pr.on('console', (m) => { if (m.type() === 'error') errR.push(m.text()); });
      pr.on('pageerror', (e) => errR.push(String(e)));
      await pr.goto(BASE + '?y=1914&v=flat');
      await waitH1(pr, 'The world in 1914');
      await pr.waitForFunction(() => window.__geo?.travel && window.__geo.state.snapDoc, null, { timeout: 60000 });
      await pr.evaluate(() => window.__geo.step(10));
      await waitH1(pr, 'The world in 1924');
      await pr.waitForFunction(() => window.__geo.state.snapDoc?.year === 1924, null, { timeout: 60000 });
      const r = await pr.evaluate(() => ({ tr: window.__geo.travel.stats.transitions, running: window.__geo.travel.running }));
      ok(r.tr === 0 && !r.running, `with reduced motion +10 jumps straight to 1924 (${r.tr} animated steps)`);
      await pr.click('#nextChange');
      await pr.waitForFunction(() => window.__geo.state.year > 1924 && document.querySelector('#panelBody h1')?.textContent === `The world in ${window.__geo.state.year}`, null, { timeout: 60000 });
      const rn = await pr.evaluate(() => ({ y: window.__geo.state.year, tr: window.__geo.travel.stats.transitions }));
      ok(rn.tr === 0, `with reduced motion "Next change" jumps at once to the next year with a border change (${rn.y})`);
      ok(errR.length === 0, `no console errors with reduced motion${errR.length ? ': ' + errR.slice(0, 3).join(' | ') : ''}`);
      await ctxR.close();
    }

    // ---------------- round 16: solid colours; the flag of the time under the name, today's flag after it ----------------
    const s50 = await atYear(1950, world);
    const solid = await fp.evaluate(() => {
      const g = window.__geo, M = g.map, m = M.map, d = g.state.snapDoc;
      const lab = (n, t) => d.labels.features.find((f) => f.properties.n === n && f.properties.t === t)?.properties.mf || null;
      const im = (id) => { const i = m.style.getImage(id)?.data; return i ? [i.width, i.height] : null; };
      return { at: M.fillAt(37.6, 55.75), mode: M.fillMode, su: lab('Soviet Union', 'e') || lab('Soviet Union', 's'), cn: lab('China', 's'), us: lab('United States', 'e') || lab('United States', 's'),
        now: im('now-RU'), key: document.querySelector('#key').textContent, seg: !!document.querySelector('#key .kseg'), minZoom: m.getMinZoom() };
    });
    const sb = s50.find((b) => b.n === 'Soviet Union');
    const sbImg = sb ? await fp.evaluate((id) => { const i = window.__geo.map.map.style.getImage(id)?.data; return i ? [i.width, i.height, i.data[(1 * i.width + (i.width >> 1)) * 4]] : null; }, sb.id) : null;
    ok(solid.mode === 'plain' && solid.at && !solid.at.on && !solid.seg, `land is one solid colour per state by default: no flag fill and no switch for it in the key (mode ${solid.mode})`);
    ok(solid.su === 'now-RU' && solid.cn == null && solid.us == null && solid.now && solid.now[1] <= 30,
      `1950: the Soviet Union's name is followed by Russia's flag of today (${solid.su}, ${solid.now && solid.now.join('x')} px); China and the United States, which are the same country today, have none`);
    ok(sbImg && sbImg[1] >= 56 && sbImg[2] > 200, `the flag of the time under the name is large (${sbImg && sbImg.slice(0, 2).join('x')} px at pixel ratio 2) in a white frame`);
    ok(/Small flag after a name/.test(solid.key) && /state's own flag in that year/.test(solid.key), 'the key explains the large flag (then) and the small flag (today)');
    ok(solid.minZoom > 0.3, `the flat map cannot be zoomed out to two worlds side by side (smallest zoom ${solid.minZoom.toFixed(2)})`);
    await fp.evaluate(() => window.__geo.selectPolityByName('Soviet Union', { fly: false }));
    await fp.waitForSelector('#panelBody .thennow', { timeout: 30000 }).catch(() => {});
    const tn = await fp.evaluate(() => { const b = document.querySelector('#panelBody .thennow'); return b ? { t: b.textContent, flag: !!b.querySelector('img.tn-flag'), now: !!b.querySelector('button.tn .nowflag') } : null; });
    ok(tn && /In 1950\s*Soviet Union/.test(tn.t) && /Today, mostly\s*Russia/.test(tn.t) && tn.flag && tn.now, `the Soviet Union's panel opens with then and today, each with its flag (${tn && tn.t})`);
    const parts = await atYear(1914, { center: [20, 5], zoom: 3.6 });
    const pmf = await fp.evaluate(() => { const d = window.__geo.state.snapDoc; const mf = (n) => d.labels.features.find((f) => f.properties.n === n && f.properties.t === 'p')?.properties.mf || null; return [mf('Belgian Congo'), mf('India'), mf('French Sudan')]; });
    ok(pmf[0] === 'now-CD' && pmf[1] == null && pmf[2] === 'now-ML' && parts.length >= 0, `1914: a colony's name is followed by the flag of the country its land is today (Belgian Congo ${pmf[0]}, French Sudan ${pmf[2]}; India, the same name, none)`);
    // a dependency drawn as a state of its own, in its ruler's colour: today's country of its land, not its ruler's
    const egMf = await fp.evaluate(() => { const f = window.__geo.state.snapDoc.labels.features.find((x) => x.properties.n === 'Egypt' && x.properties.t === 's'); return f ? f.properties.mf || null : 'missing'; });
    await fp.evaluate(() => window.__geo.selectPolityByName('Belgian Congo', { fly: false }));
    await fp.waitForSelector('#panelBody .thennow', { timeout: 30000 }).catch(() => {});
    const bcNow = await fp.evaluate(() => document.querySelector('#panelBody .thennow')?.textContent || '');
    // a state of its own: today's country by its land in the year shown; an empire: where it was ruled from
    const tnOf = async (sel) => {
      await fp.evaluate(sel);
      await fp.waitForFunction(() => document.querySelector('#panelBody .thennow'), null, { timeout: 30000 }).catch(() => {});
      return fp.evaluate(() => document.querySelector('#panelBody .thennow')?.textContent.replace(/\s+/g, ' ') || '');
    };
    const otNow = await tnOf(() => window.__geo.selectPolityByName('Ottoman Empire', { fly: false }));
    const brNow = await tnOf(() => window.__geo.selectEmpire('britain', { fly: false }));
    ok(/Today, largely in ?Turkey, Saudi Arabia and Iraq/.test(otNow) && /Ruled from today's ?United Kingdom/.test(brNow),
      `1914: the Ottoman Empire's land is today largely in Turkey, Saudi Arabia and Iraq (not "mostly Turkey": ${otNow}); the British Empire is ruled from today's United Kingdom (${brNow})`);
    ok(egMf === null && /Today, mostly\s*Democratic Republic of the Congo/.test(bcNow), `1914: Egypt under British occupation has no flag of today after its name (not the United Kingdom's: ${egMf}), and the Belgian Congo's panel says today mostly DR Congo, not Belgium (${bcNow})`);

    // ---------------- round 11: flag fill (today's successor's flag over the land), kept behind ?fill=flag ----------------
    const fillAt = (lon, lat) => fp.evaluate(([x, y]) => window.__geo.map.fillAt(x, y), [lon, lat]);
    const waitFill = () => fp.waitForFunction(() => { const M = window.__geo.map; return M._flagOn(M.active); }, null, { timeout: 30000 }).catch(() => {});
    const r50 = await atYear(1950, world, '&fill=flag'); await waitFill();
    const ru50 = await fillAt(37.6, 55.75);
    ok(ru50?.on && ru50.key === 'm:RU' && r50.some((b) => b.n === 'Soviet Union' && /Soviet Union/.test(b.file)), `1950: Moscow (${ru50?.name}) is drawn with the Russian flag fill (${ru50?.key}) and the Soviet Union keeps its Soviet badge`);
    await fp.screenshot({ path: path.join(SHOTS, 'flagfill-1950.png') });
    const r40 = await atYear(1940, europe, '&fill=flag'); await waitFill();
    const de40 = await fillAt(13.4, 52.5);
    ok(de40?.on && de40.key === 'm:DE' && r40.some((b) => b.n === 'Germany' && /1935–1945/.test(b.file)), `1940: Berlin (${de40?.name}) has the German flag fill (${de40?.key}) and the swastika badge`);
    await atYear(1900, world, '&fill=flag'); await waitFill();
    const in00 = await fillAt(77.2, 28.6);
    ok(in00?.on && in00.key === 'm:GB', `1900: Delhi (${in00?.name}) is drawn with the UK flag fill (${in00?.key})`);
    const ah00 = await fillAt(16.37, 48.2);
    ok(ah00?.on && /^h:/.test(ah00.key || ''), `1900: Vienna (${ah00?.name}), with no obvious successor, is filled with its own flag of the time (${ah00?.key})`);
    ok(fErr.length === 0, `no console errors with flag fill${fErr.length ? ': ' + fErr.slice(0, 3).join(' | ') : ''}`);

    // ---------------- round 11: the year panel opens with the year itself ----------------
    for (const [q, label] of [['2009', '2009'], ['1969', '1969'], ['1914', '1914'], ['1492', '1492'], ['AD 800', '800'], ['300 BC', '300 BC']]) {
      await fp.goto(BASE + '?y=' + encodeURIComponent(q));
      await waitH1(fp, 'The world in ' + label);
      await fp.waitForSelector('#panelBody .yearhead', { timeout: 60000 });
      const yh = await fp.evaluate(() => {
        const b = document.querySelector('#panelBody');
        const head = b.querySelector('.yearhead'), ctxH = b.querySelector('h2.context');
        return { y: +head.querySelector('.yh-top')?.dataset.y, date: head.querySelector('.yh-date')?.textContent || '', year: window.__geo.state.year,
          first: [...b.children].findIndex((n) => n.classList.contains('yearhead')), ctx: ctxH ? [...b.children].indexOf(ctxH) : -1, ctxText: ctxH?.textContent || '' };
      });
      const dateYear = (yh.date.match(/(\d+(?: BC)?)(?: to .*)?$/) || [])[1];
      ok(yh.y === yh.year && dateYear === label && yh.first >= 0 && (yh.ctx < 0 || yh.ctx > yh.first),
        `${label}: the first headline is dated in ${label} itself ("${yh.date}"), and the overview comes after it under "${yh.ctxText}"`);
    }
    // (5000 BC has the Samara and Khvalynsk cultures since rough dates BC are no longer a year early)
    await fp.goto(BASE + '?y=4999%20BC');
    await waitH1(fp, 'The world in 4,999 BC');
    await fp.waitForSelector('#panelBody .yearhead', { timeout: 60000 });
    ok(/No major recorded events for 4,999 BC in this dataset/.test(await fp.locator('#panelBody .yearhead').innerText()), 'a year with no events of its own says so plainly before any overview');
    await fCtx.close();

    // ---------------- round 17: era and region pages, links to them, ?at= views, the Sources dialog ----------------
    {
      const { page: ep, errors: eErr, ctx: eCtx } = await newPage(browser, { width: 1280, height: 800 });
      const pagesIdx = fs.existsSync(path.join(ROOT, 'pages', 'pages.json')) ? JSON.parse(fs.readFileSync(path.join(ROOT, 'pages', 'pages.json'), 'utf8')) : {};
      if (pagesIdx['europe-1500']) {
        await ep.goto(BASE + 'pages/europe-1500.html');
        const pg1 = await ep.evaluate(() => ({ h1: document.querySelector('h1')?.textContent, img: document.querySelector('.mapfig img')?.naturalWidth || 0,
          powers: document.querySelectorAll('.powers .power').length, evs: document.querySelectorAll('.evs li').length,
          ld: [...document.querySelectorAll('script[type="application/ld+json"]')].flatMap((x) => [].concat(JSON.parse(x.textContent)).map((o) => o['@type'])).join(','),
          map: document.querySelector('.actions .button')?.getAttribute('href') || '', canon: document.querySelector('link[rel=canonical]')?.href || '' }));
        ok(pg1.h1 === 'Europe in 1500' && pg1.img === 1200 && pg1.powers >= 5 && pg1.evs >= 3 && /Article/.test(pg1.ld) && /at=15,51,2\.95/.test(pg1.map) && /pages\/europe-1500\.html$/.test(pg1.canon),
          `pages/europe-1500.html: a heading, its map (${pg1.img} px wide), ${pg1.powers} powers, ${pg1.evs} events, structured data (${pg1.ld}) and a link to the map at that view`);
        const sm = fs.readFileSync(path.join(ROOT, 'sitemap.xml'), 'utf8');
        ok(Object.keys(pagesIdx).every((k) => sm.includes(`pages/${k}.html`)) && Object.keys(pagesIdx).every((k) => fs.existsSync(path.join(ROOT, 'pages', k + '.html')) && fs.existsSync(path.join(ROOT, 'pages', 'img', k + '.webp'))),
          `all ${Object.keys(pagesIdx).length} era and region pages exist with their pictures and are in the sitemap`);
        await ep.goto(BASE + '?y=1500&v=flat');
        await waitH1(ep, 'The world in 1500');
        await ep.waitForSelector('#panelBody .era-links a', { timeout: 30000 }).catch(() => {});
        const el = await ep.evaluate(() => [...document.querySelectorAll('#panelBody .era-links a')].map((a) => a.getAttribute('href')));
        ok(el.includes('pages/europe-1500.html') && el.length >= 5, `the year panel of 1500 links its era and region pages (${el.length}: ${el.slice(0, 3).join(', ')})`);
      }
      await ep.goto(BASE + '?y=1914&v=flat&at=15,51,3.5');
      await waitH1(ep, 'The world in 1914');
      const v = await ep.evaluate(() => { const m = window.__geo.map.map, c = m.getCenter(); return [c.lng, c.lat, m.getZoom()]; });
      ok(Math.abs(v[0] - 15) < 0.5 && Math.abs(v[1] - 51) < 0.5 && Math.abs(v[2] - 3.5) < 0.05, `?at=15,51,3.5 opens the map on that view (${v.map((x) => x.toFixed(2)).join(', ')})`);
      await ep.click('#sourcesBtn');
      await ep.waitForFunction(() => /Spot checks of famous years/.test(document.querySelector('#sourcesBody')?.textContent || ''), null, { timeout: 30000 }).catch(() => {});
      const src = await ep.locator('#sourcesBody').innerText();
      ok(/The arrows and the moving border/.test(src) && /does not show where a front/.test(src) && /Colours, lines and flags/.test(src) && /\d+ states have a dated flag/.test(src) && /\d+ are written for GeoHistory/.test(src) && /Spot checks of famous years/.test(src)
        && /\d+ events whose date, name or place was plainly wrong/.test(src),
        'the Sources dialog explains the colours, flags (with counts), the arrows (an animation, not where a front stood), the write-ups (with their count), the hand corrections (with their count) and the spot checks');
      ok(eErr.length === 0, `no console errors on the era page, the panel's era links and the Sources dialog${eErr.length ? ': ' + eErr.slice(0, 3).join(' | ') : ''}`);
      await eCtx.close();
    }

    }   // end of the desktop checks
    // ---------------- reader suggestions and the hidden admin page (E2E_ONLY=suggest runs only these) ----------------
    // Firebase is replaced by small fake modules served in place of Google's CDN files, so the real js/cloud.js and
    // js/core.js run, and the two callables answer like the backend does (see functions/src/geo.js in backend-combination).
    if (!ONLY || ONLY === 'suggest') {
      const FAKE_SDK = {
        'firebase-app.js': 'export function initializeApp(o, name) { return { options: o, name: name || "[DEFAULT]" }; }',
        'firebase-app-check.js': 'export function initializeAppCheck() { window.__fake.appCheck = true; return {}; } export class ReCaptchaEnterpriseProvider { constructor(k) { window.__fake.siteKey = k; } }',
        'firebase-firestore.js': 'export const initializeFirestore = () => ({}); export const getFirestore = () => ({}); export const persistentLocalCache = () => ({}); export const persistentMultipleTabManager = () => ({}); export const connectFirestoreEmulator = () => {};',
        'firebase-functions.js': 'export const getFunctions = () => ({}); export const connectFunctionsEmulator = () => {}; export function httpsCallable(_f, name) { return async (data) => ({ data: await window.__fake.call(name, data) }); }',
        'firebase-auth.js': `const L = new Set();
          const wrap = (u) => u && { uid: u.uid, displayName: u.name || '', email: u.email || '', photoURL: '', emailVerified: true, providerData: [{ providerId: 'google.com' }] };
          const tell = () => { for (const cb of [...L]) cb(wrap(window.__fake.user)); };
          export const getAuth = () => ({});
          export function onAuthStateChanged(_a, cb) { L.add(cb); setTimeout(() => cb(wrap(window.__fake.user)), 0); return () => L.delete(cb); }
          export const getRedirectResult = async () => null;
          export class GoogleAuthProvider { setCustomParameters() {} }
          export async function signInWithPopup() { window.__fake.user = window.__fake.nextUser; tell(); return { user: wrap(window.__fake.user) }; }
          export async function signInWithRedirect() {}
          export async function signOut() { window.__fake.user = null; tell(); }
          export const connectAuthEmulator = () => {};`,
      };
      const fakeInit = () => {
        const err = (code, message) => Object.assign(new Error(message), { code: 'functions/' + code });
        const day = 86400e3, t0 = Date.parse('2026-11-20T10:00:00Z');
        window.__fake = {
          calls: [], user: null, fail: null, admins: ['ownerUid12345'], nextUser: { uid: 'readerUid987', email: 'reader@example.com' },
          store: [
            { id: 'aaaaaaaaaaaa1', text: 'The Battle of Long Island (27 August 1776) is missing from the year.', place: 'Brooklyn', date: '27 August 1776', year: 1776, subject: { kind: 'polity', id: 'United States', name: 'United States' }, sourceUrl: 'https://en.wikipedia.org/wiki/Battle_of_Long_Island', email: 'reader@example.com', status: 'new', note: '', createdAt: t0 + 3 * day },
            { id: 'aaaaaaaaaaaa2', text: 'Tupac Amaru II led a great revolt in Peru.', place: 'Cusco', date: '1780', year: 1780, subject: null, sourceUrl: '', email: '', status: 'added', note: 'Added 28 Nov.', createdAt: t0 + 2 * day },
            { id: 'aaaaaaaaaaaa3', text: 'The Library of Alexandria burned in 48 BC.', place: 'Alexandria', date: '48 BC', year: -48, subject: { kind: 'event', id: 'Q435', name: 'Library of Alexandria' }, sourceUrl: '', email: '', status: 'reviewing', note: '', createdAt: t0 + day },
          ],
          async call(name, data) {
            this.calls.push({ name, data: JSON.parse(JSON.stringify(data)) });
            if (name === 'geoSuggest') { if (this.fail) throw err('resource-exhausted', this.fail); return { ok: true }; }
            if (!this.user) throw err('unauthenticated', 'Sign in first.');
            if (!this.admins.includes(this.user.uid)) throw err('permission-denied', 'Not an admin.');
            const s = this.store.find((x) => x.id === data.id);
            if (data.action === 'update') { if (data.status) s.status = data.status; if (data.note !== undefined) s.note = data.note; return { ok: true, id: s.id, status: s.status, note: s.note }; }
            if (data.action === 'delete') { this.store = this.store.filter((x) => x !== s); return { ok: true, id: data.id }; }
            const q = (data.q || '').toLowerCase();
            const items = this.store.filter((x) => (!data.status || x.status === data.status) && (data.yearFrom == null || x.year >= data.yearFrom)
              && (data.yearTo == null || x.year <= data.yearTo) && (!q || (x.text + ' ' + x.place).toLowerCase().includes(q))).sort((a, b) => b.createdAt - a.createdAt);
            const counts = { all: this.store.length };
            for (const k of ['new', 'reviewing', 'added', 'rejected']) counts[k] = this.store.filter((x) => x.status === k).length;
            return { items: JSON.parse(JSON.stringify(items)), cursor: null, counts };
          },
        };
      };
      const sctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 });
      await sctx.addInitScript(fakeInit);
      await sctx.route('https://www.gstatic.com/firebasejs/**', (r) => r.fulfill({ status: 200, contentType: 'application/javascript',
        headers: { 'Access-Control-Allow-Origin': '*' }, body: FAKE_SDK[r.request().url().split('/').pop()] || 'export {};' }));
      const sp = await sctx.newPage();
      const sErr = [], reqs = [];
      sp.on('console', (m) => { if (m.type() === 'error') sErr.push(m.text()); });
      sp.on('pageerror', (e) => sErr.push(String(e)));
      sp.on('request', (r) => reqs.push(r.url()));
      const cloudish = () => reqs.filter((u) => /\/js\/(cloud|core|config|suggest|admin)\.js|gstatic\.com/.test(u));
      const fake = (fn) => sp.evaluate(fn);
      await sp.goto(BASE + '?y=1776');
      await waitH1(sp, 'The world in 1776');
      await waitEvents(sp);
      await sp.waitForSelector('#panelBody > details.suggest', { timeout: 60000 });
      const last = await sp.evaluate(() => [...document.querySelectorAll('#panelBody > :not(#siteIntro)')].pop()?.matches('details.suggest:not([open])'));
      ok(last && cloudish().length === 0, `the 1776 panel ends (before the text about the site) with a closed "Suggest something we missed" box, and the page has loaded no Firebase code (${cloudish().length} requests)`);

      // open it: the form, prefilled with the year, and only now the Firebase code
      await sp.click('#panelBody details.suggest > summary');
      await sp.waitForSelector('#panelBody .sg-form', { timeout: 20000 });
      const f0 = await sp.evaluate(() => {
        const f = document.querySelector('#panelBody .sg-form');
        const hp = f.querySelector('.sg-hp'), r = hp.getBoundingClientRect();
        return { date: f.querySelector('input[name=date]').value, about: f.querySelector('.sg-about').textContent, labels: [...f.querySelectorAll('label')].map((l) => l.textContent),
          hpHidden: hp.getAttribute('aria-hidden') === 'true' && r.right < 0 && f.querySelector('input[name=website]').tabIndex === -1, privacy: f.querySelector('.sg-privacy').textContent };
      });
      ok(f0.date === '1776' && /The world in 1776/.test(f0.about), `the form is prefilled with the year shown (${f0.date}) and says what it is about ("${f0.about}")`);
      ok(f0.labels.some((l) => /What happened\? \(required\)/.test(l)) && f0.labels.filter((l) => /\(optional\)/.test(l)).length === 4 && f0.labels.some((l) => /email.*\(optional\)/i.test(l)),
        'it has the required "what happened" field and four optional ones (place, date, source link, email marked optional)');
      ok(f0.hpHidden && /address on the internet is not stored/.test(f0.privacy) && /Privacy policy/.test(f0.privacy), 'the honeypot field is off screen and out of the tab order; a plain privacy note sits above the button');
      await sp.waitForFunction(() => window.__fake && performance.getEntriesByType('resource').some((r) => /gstatic\.com\/firebasejs/.test(r.name)), null, { timeout: 20000 }).catch(() => {});
      ok(cloudish().some((u) => /suggest\.js/.test(u)) && cloudish().some((u) => /cloud\.js/.test(u)) && cloudish().some((u) => /gstatic\.com\/firebasejs/.test(u)), 'opening the form loads js/suggest.js, then js/cloud.js and the Firebase SDK');

      // validation: nothing is sent while it is wrong
      const sg = (sel) => sp.locator('#panelBody .sg-form ' + sel);
      await sg('.sg-send').click();
      const e1 = await sg('.sg-err:not([hidden])').allInnerTexts();
      await sg('textarea').fill('too short');
      await sg('.sg-send').click();
      const e2 = await sg('.sg-err:not([hidden])').allInnerTexts();
      await sg('textarea').fill('  The Battle of Long Island, fought on 27 August 1776, is not on the map.  ');
      await sg('input[name=sourceUrl]').fill('not a link');
      await sg('input[name=email]').fill('nobody@');
      await sg('.sg-send').click();
      const e3 = await sg('.sg-err:not([hidden])').allInnerTexts();
      const sent0 = await fake(() => window.__fake.calls.filter((c) => c.name === 'geoSuggest').length);
      ok(/at least 10 characters/.test(e1.join()) && /at least 10 characters/.test(e2.join()) && e3.some((t) => /web address/.test(t)) && e3.some((t) => /email address/.test(t)) && sent0 === 0,
        `empty, too short, a bad link and a bad email are each refused before sending (${e3.length} messages on the last try, ${sent0} sent)`);
      // a good one is sent, once, and thanked
      await sg('input[name=sourceUrl]').fill('https://en.wikipedia.org/wiki/Battle_of_Long_Island');
      await sg('input[name=email]').fill('');
      await sg('input[name=place]').fill('Brooklyn');
      await sp.screenshot({ path: path.join(SHOTS, 'suggest-form.png') });
      await sg('.sg-send').click();
      await sp.waitForSelector('#panelBody .sg-done', { timeout: 20000 });
      const c1 = await fake(() => window.__fake.calls.filter((c) => c.name === 'geoSuggest'));
      const d1 = c1[0]?.data || {};
      ok(c1.length === 1 && d1.text === 'The Battle of Long Island, fought on 27 August 1776, is not on the map.' && d1.year === 1776 && d1.subject === null && d1.place === 'Brooklyn'
        && d1.sourceUrl === 'https://en.wikipedia.org/wiki/Battle_of_Long_Island' && d1.hp === '' && d1.email === '' && d1.ms >= 3000,
      `a good suggestion goes to geoSuggest once, with the year, place, link, an empty honeypot and the time on the form (${d1.ms} ms)`);
      ok(/Thank you\. Your suggestion has been sent\./.test(await sp.locator('#panelBody .sg-done').innerText()), 'the reader sees a thank-you message');
      // a refusal from the server is shown, and the form stays filled
      await sp.click('#panelBody .sg-done button');
      await fake(() => { window.__fake.fail = 'We cannot take more suggestions from here today. Thank you, and please try again tomorrow.'; });
      await sg('textarea').fill('Another missing event, the Siege of Boston ended in March.');
      await sg('.sg-send').click();
      await sp.waitForSelector('#panelBody .sg-status.err', { timeout: 20000 });
      ok(/try again tomorrow/.test(await sg('.sg-status').innerText()) && (await sg('textarea').inputValue()).startsWith('Another'), 'a refusal from the server (daily limit) is shown and what was typed is kept');
      await fake(() => { window.__fake.fail = null; });

      // a state panel and an event panel send their subject
      for (const [url, h1t, kind, id] of [['?y=1700&c=' + encodeURIComponent('Qing Dynasty'), 'Qing Dynasty', 'polity', 'Qing Dynasty'],
        ['?y=1776&e=Q127912', null, 'event', 'Q127912']]) {
        await sp.goto(BASE + url);
        if (h1t) await waitH1(sp, h1t); else await sp.waitForFunction(() => /Declaration/.test(document.querySelector('#panelBody h1')?.textContent || ''), null, { timeout: 60000 });
        await sp.waitForSelector('#panelBody > details.suggest', { timeout: 60000 });
        await sp.click('#panelBody details.suggest > summary');
        await sp.waitForSelector('#panelBody .sg-form', { timeout: 20000 });
        const about = await sg('.sg-about').innerText();
        const date = await sg('input[name=date]').inputValue();
        await sg('textarea').fill(`Something missing about ${id}, written by the end-to-end test.`);
        await sg('.sg-send').click();
        await sp.waitForSelector('#panelBody .sg-done', { timeout: 20000 });
        const d = (await fake(() => window.__fake.calls.filter((c) => c.name === 'geoSuggest'))).at(-1).data;
        ok(d.subject?.kind === kind && d.subject?.id === id && (kind === 'event' ? /4 July 1776/.test(date) && d.year === 1776 : date === '1700' && d.year === 1700),
          `the ${kind} panel's form is about "${about.replace(/^About: /, '')}" and sends subject ${d.subject?.kind}:${d.subject?.id}, date "${date}"`);
      }

      // the hidden door: on the year 2008, search "lavafoundry" and press Enter
      await sp.goto(BASE + '?y=1776');
      await waitH1(sp, 'The world in 1776');
      await sp.fill('#q', 'lavafoundry');
      await sp.press('#q', 'Enter');
      await sp.waitForTimeout(800);
      ok(!/admin\.html/.test(sp.url()), 'searching "lavafoundry" on a year other than 2008 does not open admin');
      await sp.goto(BASE + '?y=2008');
      await waitH1(sp, 'The world in 2008');
      await sp.fill('#q', 'lavafoundry');
      await sp.press('#q', 'Enter');
      await sp.waitForURL(/admin\.html$/, { timeout: 15000 }).catch(() => {});
      ok(/admin\.html$/.test(sp.url()), 'on 2008, searching "lavafoundry" and pressing Enter opens admin.html');

      // admin.html: a signed-in account that is not on the list sees only its own id
      await sp.waitForFunction(() => !document.querySelector('#signIn').disabled, null, { timeout: 20000 });
      await sp.click('#signIn');
      await sp.waitForSelector('#denied:not([hidden])', { timeout: 20000 });
      const den = await sp.locator('#denied').innerText();
      ok(/Not an admin\. Your account id is readerUid987/.test(den) && await sp.locator('#app').isHidden() && !(await sp.locator('.card').count()),
        'a signed-in account that is not an admin sees "Not an admin. Your account id is readerUid987" and no suggestions');
      // the owner: list, counts, filters, status, note, map link
      await fake(() => { window.__fake.nextUser = { uid: 'ownerUid12345', email: 'owner@example.com' }; });
      await sp.click('#signOut');
      await sp.waitForSelector('#gate:not([hidden])');
      await sp.click('#signIn');
      await sp.waitForSelector('#app:not([hidden]) .card', { timeout: 20000 });
      const cards = await sp.locator('.card .txt').allInnerTexts();
      const cl = await sp.locator('#countLine').innerText();
      ok(cards.length === 3 && /Long Island/.test(cards[0]) && /Alexandria/.test(cards[2]) && /3 in all · 1 new · 1 reviewing · 1 added · 0 rejected/.test(cl), `the owner sees every suggestion, newest first, with counts ("${cl}")`);
      const first = sp.locator('.card').first();
      const href = await first.locator('a.map').getAttribute('href');
      const src = await first.locator('dd a[href^="https://en.wikipedia"]').count();
      const mail = await first.locator('a[href="mailto:reader@example.com"]').count();
      ok(href === './?y=1776&c=United+States' && src === 1 && mail === 1, `each item shows its links: source, reply email, and "View on map" (${href})`);
      const ev = await sp.locator('.card').nth(2).locator('a.map').getAttribute('href');
      ok(ev === './?y=-48&e=Q435', `an event suggestion's map link opens that event (${ev})`);
      await sp.click('#statusSeg button[data-status="added"]');
      await sp.waitForFunction(() => document.querySelectorAll('.card').length === 1, null, { timeout: 10000 }).catch(() => {});
      const added = await sp.locator('.card .txt').allInnerTexts();
      await sp.click('#statusSeg button[data-status="all"]');
      await sp.waitForFunction(() => document.querySelectorAll('.card').length === 3, null, { timeout: 10000 }).catch(() => {});
      await sp.fill('#yFrom', '1700'); await sp.fill('#yTo', '1800');
      await sp.waitForFunction(() => document.querySelectorAll('.card').length === 2, null, { timeout: 10000 }).catch(() => {});
      const ranged = await sp.locator('.card').count();
      await sp.fill('#yFrom', ''); await sp.fill('#yTo', ''); await sp.fill('#q', 'cusco');
      await sp.waitForFunction(() => document.querySelectorAll('.card').length === 1, null, { timeout: 10000 }).catch(() => {});
      const found = await sp.locator('.card .txt').allInnerTexts();
      ok(added.length === 1 && /Tupac/.test(added[0]) && ranged === 2 && found.length === 1 && /Tupac/.test(found[0]), 'filters work: by status (Added), by year range (1700-1800: 2) and by text ("cusco")');
      await sp.fill('#q', '');
      await sp.waitForFunction(() => document.querySelectorAll('.card').length === 3, null, { timeout: 10000 }).catch(() => {});
      await first.locator('.seg.small button', { hasText: 'Reviewing' }).click();
      await sp.waitForFunction(() => document.querySelector('.card .pill')?.textContent === 'Reviewing', null, { timeout: 10000 }).catch(() => {});
      await first.locator('textarea').fill('Check the date against two sources.');
      await first.locator('button', { hasText: 'Save note' }).click();
      await first.locator('.notebox .status', { hasText: 'Saved' }).waitFor({ timeout: 10000 }).catch(() => {});
      const st = await fake(() => window.__fake.store.find((x) => x.id === 'aaaaaaaaaaaa1'));
      const cl2 = await sp.locator('#countLine').innerText();
      ok(st.status === 'reviewing' && st.note === 'Check the date against two sources.' && /0 new · 2 reviewing/.test(cl2), `status buttons and the note are saved through the admin function (counts now "${cl2}")`);
      await sp.screenshot({ path: path.join(SHOTS, 'admin-desktop.png'), fullPage: true });
      ok(sErr.length === 0, `no console errors in the suggestion and admin checks${sErr.length ? ': ' + sErr.slice(0, 3).join(' | ') : ''}`);

      // phones: the admin page and the form fit a 360 px screen
      await sp.setViewportSize({ width: 360, height: 740 });
      await sp.waitForTimeout(300);
      const aw = await sp.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
      ok(aw[0] <= aw[1] && await sp.locator('.card').first().isVisible(), `admin.html fits a 360 px phone with no sideways scroll (${aw.join('/')})`);
      await sp.screenshot({ path: path.join(SHOTS, 'admin-phone.png'), fullPage: true });
      await sp.goto(BASE + '?y=1776');
      await waitH1(sp, 'The world in 1776');
      await sp.click('#sheetHandle').catch(() => {});
      await sp.waitForSelector('#panelBody > details.suggest', { state: 'attached', timeout: 60000 });
      await sp.evaluate(() => { const d = document.querySelector('#panelBody > details.suggest'); d.scrollIntoView(); d.querySelector('summary').click(); });
      await sp.waitForSelector('#panelBody .sg-form', { state: 'attached', timeout: 20000 });
      await sp.waitForTimeout(400);
      const pw = await sp.evaluate(() => { const b = document.querySelector('#panelBody'); const f = b.querySelector('.sg-form').getBoundingClientRect(); return [b.scrollWidth, b.clientWidth, Math.round(f.right), document.documentElement.scrollWidth, window.innerWidth]; });
      ok(pw[0] <= pw[1] && pw[2] <= pw[4] && pw[3] <= pw[4], `the form fits the phone panel (${pw.join('/')})`);
      await sctx.close();
    }

    if (!ONLY || ONLY === 'site') {   // the menu, the guides and the text pages, on a computer and a phone (E2E_ONLY=site runs only these)
      const maps = fs.readFileSync(path.join(ROOT, 'sitemap.xml'), 'utf8').match(/<loc>[^<]*<\/loc>/g).map((x) => x.slice(5, -6).replace(/^https:\/\/[^/]+\/(geohistory\/)?/, ''));
      const guides = maps.filter((x) => x.startsWith('guides/')), eraPages = maps.filter((x) => /^pages\/.*-\d+\.html$/.test(x));
      ok(guides.length >= 13 && eraPages.length === 120 && maps.includes('sources.html'), `the sitemap lists ${guides.length - 1} guides with their index, ${eraPages.length} era pages and the sources page`);
      // every page's own HTML: a title of its own, one h1, the menu, the footer, no ads, and links that lead somewhere
      const all = [...new Set([...maps.filter(Boolean), '404.html'])], titles = new Map(), bad = [];
      const exists = new Map(), there = (p) => { if (!exists.has(p)) exists.set(p, fs.existsSync(path.join(ROOT, p))); return exists.get(p); };
      for (const f of all) {
        const t = fs.readFileSync(path.join(ROOT, f), 'utf8');
        const title = t.match(/<title>(.*?)<\/title>/)[1];
        if (titles.has(title)) bad.push(`${f}: same title as ${titles.get(title)}`);
        titles.set(title, f);
        if ((t.match(/<h1[ >]/g) || []).length !== 1) bad.push(`${f}: h1`);
        const nav = t.match(/<header class="top">.*?<\/header>/s)?.[0] || '', foot = t.match(/<footer>.*?<\/footer>/s)?.[0] || '';
        for (const w of ['Guides', 'About', 'Contact', 'Open the map']) if (!nav.includes(`>${w}<`)) bad.push(`${f}: no ${w} in the menu`);
        for (const w of ['Privacy policy', 'Terms of service', 'Sources and credits']) if (!foot.includes(`>${w}<`)) bad.push(`${f}: no ${w} in the footer`);
        if (/adsbygoogle|<body class="ads"/.test(t)) bad.push(`${f}: ads`);
        for (const [, u] of f === '404.html' ? [] : t.matchAll(/(?:href|src)="([^"]+)"/g)) {
          if (/^(https?:|mailto:|data:|#)/.test(u)) continue;
          const p = path.posix.join(path.posix.dirname(f), decodeURIComponent(u.split(/[?#]/)[0]));
          if (!there(p)) bad.push(`${f}: ${u} leads nowhere`);
        }
      }
      // the Spanish pages: the same pages, every link and picture there, nothing said to be in English only
      const esBad = [], esAll = [...all.filter((x) => x !== '404.html')].map((x) => 'es/' + x);
      for (const f of esAll) {
        if (!there(f)) { esBad.push(`${f} is missing`); continue; }
        const t = fs.readFileSync(path.join(ROOT, f), 'utf8');
        if (!t.includes('<html lang="es">') || /en inglés\)<\/a>/.test(t.match(/<header class="top">.*?<\/header>/s)?.[0] + t.match(/<footer>.*?<\/footer>/s)?.[0])) esBad.push(`${f}: language or menu`);
        for (const [, u] of t.matchAll(/(?:href|src)="([^"]+)"/g)) {
          if (/^(https?:|mailto:|data:|#)/.test(u)) continue;
          if (!there(path.posix.join(path.posix.dirname(f), decodeURIComponent(u.split(/[?#]/)[0])))) esBad.push(`${f}: ${u} leads nowhere`);
        }
      }
      ok(!esBad.length, `all ${esAll.length} Spanish text pages are there, with no broken link (${esBad.slice(0, 6).join('; ') || 'no faults'})`);
      ok(!bad.length, `all ${all.length} text pages have a title of their own, one heading, the menu, the footer, no ads and no broken link (${bad.length} faults${bad.length ? ': ' + bad.slice(0, 6).join('; ') : ''})`);
      const js = fs.readFileSync(path.join(ROOT, 'analytics.js'), 'utf8');
      const off = /ADSENSE_CLIENT = ''/.test(js), says = fs.readFileSync(path.join(ROOT, 'privacy.html'), 'utf8').includes('There are no ads on GeoHistory at the moment');
      ok(off === says, `the privacy policy says what is so: ads are ${off ? 'off' : 'on'}`);
      for (const [name, viewport] of [['computer', { width: 1366, height: 820 }], ['tablet', { width: 768, height: 1024 }], ['small tablet', { width: 600, height: 960 }], ['phone', { width: 390, height: 780 }], ['small phone', { width: 320, height: 640 }]]) {
        const { page: sp, errors: se, ctx: sc } = await newPage(browser, viewport);
        const wide = [];
        for (const f of ['about.html', 'contact.html', 'privacy.html', 'terms.html', 'sources.html', 'pages/index.html', 'pages/europe-1914.html', ...guides,
          ...['about.html', 'sources.html', 'pages/index.html', 'pages/europe-1914.html', 'guides/index.html', 'guides/largest-empires.html'].map((x) => 'es/' + x)]) {
          await sp.goto(BASE + f);
          const o = await sp.evaluate(() => ({ over: document.documentElement.scrollWidth - innerWidth,
            hidden: [...document.querySelectorAll('.top nav a')].filter((a) => { const r = a.getBoundingClientRect(); return !r.width || r.right > innerWidth + 1 || r.left < -1 || r.bottom > document.querySelector('header.top').getBoundingClientRect().bottom + 1; }).length }));
          if (o.over > 0 || o.hidden) wide.push(`${f} (${o.over} px over, ${o.hidden} menu links out of sight)`);
        }
        ok(!wide.length && !se.length, `${name}: the text pages fit the screen with the whole menu in sight (${[...wide, ...se].slice(0, 4).join('; ') || 'no errors'})`);
        await sp.goto(BASE + '?y=1500');
        await sp.waitForFunction(() => document.querySelector('#panelBody #siteIntro') && !document.querySelector('#panelBody .muted'), null, { timeout: 90000 }).catch(() => {});
        await sp.click('#siteMenu > summary');
        const m = await sp.evaluate(() => { const n = document.querySelector('#siteMenu nav').getBoundingClientRect(); return { inside: n.left >= 0 && n.right <= innerWidth && n.bottom <= innerHeight, over: document.documentElement.scrollWidth - innerWidth,
          top: document.elementFromPoint(n.left + n.width / 2, n.top + 30)?.closest('#siteMenu') != null, links: [...document.querySelectorAll('#siteMenu nav a')].map((a) => a.textContent) }; });
        ok(m.inside && m.top && m.over <= 0 && ['Guides', 'Eras and regions', 'About', 'Contact', 'Privacy policy', 'Terms of service'].every((x) => m.links.includes(x)), `${name}: the map's Menu opens over the map, inside the screen, with ${m.links.join(', ')}`);
        await sp.keyboard.press('Escape');
        ok(!(await sp.evaluate(() => document.querySelector('#siteMenu').open)), `${name}: Escape closes the menu`);
        await sp.click('#siteMenu > summary'); await sp.click('#menuSources');
        await sp.waitForFunction(() => document.querySelector('#sources').open, null, { timeout: 30000 }).catch(() => {});
        ok(await sp.evaluate(() => document.querySelector('#sources').open && !document.querySelector('#siteMenu').open), `${name}: "How accurate is the map?" opens the sources window`);
        await sp.click('#sources [data-close]');
        const intro = await sp.evaluate(() => ({ last: document.querySelector('#panelBody').lastElementChild?.id, n: document.querySelectorAll('#siteIntro a').length }));
        ok(intro.last === 'siteIntro' && intro.n >= 10, `${name}: the year panel ends with what the site is and ${intro.n} links`);
        await sp.click('#siteMenu > summary'); await sp.click('#siteMenu nav a'); await sp.waitForURL(/guides\/index\.html/);
        ok(!se.length, `${name}: the menu leads to the guides, no page errors (${se.slice(0, 2).join('; ')})`);
        await sc.close();
      }
    }
    if (!ONLY || ONLY === 'phone') {   // the phone checks (E2E_ONLY=phone runs only these)
    // ---------------- phones ----------------
    for (const vp of [{ width: 390, height: 844 }, { width: 360, height: 740 }]) {
      const p = await newPage(browser, vp);
      await p.page.goto(BASE + '?y=1776');
      await waitH1(p.page, 'The world in 1776');
      await p.page.waitForFunction(() => window.__geo?.state.snapDoc, null, { timeout: 60000 });
      await p.page.waitForSelector('#panelBody .events li, #panelBody .empty', { state: 'attached', timeout: 60000 });   // the sheet starts collapsed
      await p.page.waitForTimeout(2500);
      const sw = await p.page.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth, document.body.scrollWidth]);
      ok(sw[0] <= sw[1] && sw[2] <= sw[1], `no horizontal scroll at ${vp.width}px (${sw.join('/')})`);
      ok(await p.page.locator('#key .key-toggle').isVisible() && await p.page.locator('#keyBody').isHidden() && await p.page.locator('#playBtn').isVisible() && await p.page.locator('#nextChange').isVisible(),
        `${vp.width}px: the key is a closed button, play and next change are on screen`);
      await p.page.screenshot({ path: path.join(SHOTS, `phone-${vp.width}.png`) });
      if (vp.width === 390) {
        await p.page.click('#sheetHandle');
        await p.page.waitForTimeout(400);
        await p.page.screenshot({ path: path.join(SHOTS, 'phone-390-open.png') });
      }
      ok(p.errors.length === 0, `no console errors at ${vp.width}px${p.errors.length ? ': ' + p.errors.slice(0, 5).join(' | ') : ''}`);
      await p.ctx.close();
    }

    // ---------------- round 15: one rule for every line, faded flags, larger framed badges (1776 on a phone) ----------------
    {
      const p = await newPage(browser, { width: 390, height: 844 });
      const pg = p.page;
      await pg.goto(BASE + '?y=1776&fill=flag');
      await waitH1(pg, 'The world in 1776');
      await pg.waitForFunction(() => window.__geo?.state.snapDoc && window.__geo.map?.ready && window.__geo.map.fillDiag().on, null, { timeout: 60000 }).catch(() => {});
      await pg.waitForTimeout(2000);
      // every line layer, in every stack and in both fill modes
      const lines = await pg.evaluate(async () => {
        const M = window.__geo.map, m = M.map, ids = m.getStyle().layers.map((l) => l.id);
        const P = (id, k) => JSON.stringify(m.getPaintProperty(id, k));
        const bcol = m.getPaintProperty('bordA', 'line-color');
        const black = m.getStyle().layers.filter((l) => l.type === 'line' && m.getPaintProperty(l.id, 'line-color') === bcol).map((l) => l.id);
        const src = m.getSource('t' + M.active);
        const flag = { w: ['A', 'B', 'C'].map((s) => P('bord' + s, 'line-width')), op: P('bord' + M.active, 'line-opacity'), open: P('open' + M.active, 'line-width'), coast: P('coast', 'line-width'), ocol: m.getPaintProperty('open' + M.active, 'line-color'), ccol: m.getPaintProperty('coast', 'line-color') };
        M.setFillMode('plain');
        await new Promise((r) => setTimeout(r, 500));
        const plain = { w: P('bord' + M.active, 'line-width'), op: P('bord' + M.active, 'line-opacity') };
        M.setFillMode('flag');
        await new Promise((r) => setTimeout(r, 1500));
        const d = window.__geo.state.snapDoc, c = { b: 0, i: 0, o: 0 };
        for (const f of d.outlines || []) c[f.properties.e]++;
        return { black, bcol, flag, plain, leave: P('sw-keep', 'line-width'), lw: P('leave-line', 'line-width'), tol: src.workerOptions?.geojsonVtOptions?.tolerance, old: ids.filter((id) => /^(fline|line\d)/.test(id)), c,
          inner: [m.getLayer('inner' + M.active).minzoom, m.getPaintProperty('inner' + M.active, 'line-color')], uline: m.getPaintProperty('uline' + M.active, 'line-color'), udash: m.getPaintProperty('uline' + M.active, 'line-dasharray') };
      });
      const w0 = lines.flag.w[0];
      // one width per zoom, the sweep's: the only rule by feature leaves out the outlines of specks (width 0); the
      // leaving land's own lines are drawn as the stacks draw theirs
      const oneWidth = (() => {
        try {
          const e = JSON.parse(w0), lv = JSON.parse(lines.leave), st = lv.slice(3);
          const at = (z) => { if (z <= st[0]) return st[1]; for (let i = 2; i < st.length; i += 2) if (z <= st[i]) return st[i - 1] + ((st[i + 1] - st[i - 1]) * (z - st[i - 2])) / (st[i] - st[i - 2]); return st[st.length - 1]; };
          const stops = e.slice(3);
          return e[0] === 'interpolate' && stops.length > 8 && stops.every((v, i) => i % 2 === 0 || (Array.isArray(v) && v[0] === 'case' && JSON.stringify(v[1]).includes('"pa"') && v[2] === 0 && Math.abs(v[3] - at(stops[i - 1])) < 0.01));
        } catch { return false; }
      })();
      ok(lines.flag.w.every((w) => w === w0) && lines.plain.w === w0 && lines.lw === w0 && oneWidth && lines.flag.op === lines.plain.op && lines.old.length === 0
        && lines.bcol === '#ffffff' && lines.black.every((id) => /^(bord[ABC]|open[ABC]|inner[ABC]|leave-(top-)?(line|inner)|fx-cover-(line|inner)|sw-keep|sw-edge|sw-front|arr1?-line|coast)$/.test(id)),
        `every state border is one line layer of one colour and one width per zoom, in flag and plain mode alike (${lines.bcol}, ${w0}; layers in that colour: ${lines.black.join(', ')})`);
      ok(lines.flag.open === w0 && lines.flag.ocol === lines.bcol && lines.flag.ccol === lines.bcol && lines.c.b > 50 && lines.c.o > 50 && lines.c.i > 5,
        `a state's edge towards the sea or land of no state is the same line as a border (${lines.flag.ocol}); the coast is drawn in the same colour (${lines.flag.ccol}); 1776 outlines: ${lines.c.b} border, ${lines.c.o} open, ${lines.c.i} inner`);
      ok(lines.inner[0] >= 2.5 && lines.inner[1] === lines.bcol, `lines between the parts of an empire are the same line, thinner, and shown only when zoomed in (from zoom ${lines.inner[0]}, ${lines.inner[1]})`);
      ok(Math.abs(lines.tol - 1.4 * 16) < 1e-6 && lines.uline !== '#111111' && lines.udash == null, `borders are simplified to 1.4 screen pixels by zoom (tolerance ${lines.tol} tile units); peoples get a light hairline (${lines.uline})`);
      // the pixels: black next to beige land (peoples, no state) in the South America and Sahel views
      const beige = async (c, z) => {
        await pg.evaluate(([c, z]) => { const m = window.__geo.map.map; m.jumpTo({ center: c, zoom: z });
          for (const l of m.getStyle().layers) if (l.type === 'symbol' || l.type === 'circle') m.setLayoutProperty(l.id, 'visibility', 'none');
          document.querySelectorAll('.warwrap,.maplibregl-marker').forEach((e) => { e.style.visibility = 'hidden'; }); }, [c, z]);
        await pg.waitForTimeout(5000);
        const shot = (await pg.screenshot({ clip: { x: 0, y: 150, width: 390, height: 500 } })).toString('base64');
        return pg.evaluate(async (b64) => {
          const im = new Image(); im.src = 'data:image/png;base64,' + b64; await im.decode();
          const cv = document.createElement('canvas'); cv.width = im.width; cv.height = im.height;
          const cx = cv.getContext('2d'); cx.drawImage(im, 0, 0);
          const { data: d, width: W, height: H } = cx.getImageData(0, 0, cv.width, cv.height);
          const at = (x, y) => (y * W + x) * 4;
          const pale = (o) => { const l = (0.299 * d[o] + 0.587 * d[o + 1] + 0.114 * d[o + 2]) / 255, ch = Math.max(d[o], d[o + 1], d[o + 2]) - Math.min(d[o], d[o + 1], d[o + 2]); return l >= 0.82 && l <= 0.95 && ch < 40; };
          let edge = 0, blk = 0;
          for (let y = 3; y < H - 3; y++) for (let x = 3; x < W - 3; x++) {
            const o = at(x, y);
            if (pale(o)) { if (!pale(at(x + 1, y)) || !pale(at(x, y + 1)) || !pale(at(x - 1, y)) || !pale(at(x, y - 1))) edge++; continue; }
            if (!(d[o] < 60 && d[o + 1] < 60 && d[o + 2] < 60)) continue;
            if ([[2, 0], [-2, 0], [0, 2], [0, -2], [3, 0], [-3, 0], [0, 3], [0, -3]].some(([dx, dy]) => pale(at(x + dx, y + dy)))) blk++;
          }
          return { edge, blk, ratio: blk / Math.max(1, edge) };
        }, shot);
      };
      const bSA = await beige([-62, -10], 2.6), bAF = await beige([5, 12], 2.6);
      ok(bSA.edge > 500 && bAF.edge > 500 && bSA.ratio < 0.06 && bAF.ratio < 0.06,
        `beige land of peoples or no state has no black outline (black pixels by its edge: Amazon ${bSA.blk} of ${bSA.edge}, Sahel ${bAF.blk} of ${bAF.edge}; before round 15 about 60%)`);
      await pg.evaluate(() => { const m = window.__geo.map.map; for (const l of m.getStyle().layers) if (l.type === 'symbol' || l.type === 'circle') m.setLayoutProperty(l.id, 'visibility', 'visible'); });
      // flags: every piece of a state with a flag shows it; the flag is faded; the badges are not
      const fl = await pg.evaluate(async () => {
        const M = window.__geo.map, m = M.map;
        let tested = 0, missing = [];
        for (const [c, z] of [[[-60, -18], 2.5], [[10, 20], 0.6]]) {
        m.jumpTo({ center: c, zoom: z });
        await new Promise((r) => setTimeout(r, 6000));
        const f = M._fc[M.active], ext = f.ext, doc = f.doc;
        const mx = (lon) => (lon + 180) / 360, my = (lat) => { const l = Math.max(-85.05, Math.min(85.05, lat)) * Math.PI / 180; return 0.5 - Math.log(Math.tan(Math.PI / 4 + l / 2)) / (2 * Math.PI); };
        const sx = ext.W / (ext.x1 - ext.x0), sy = ext.H / (ext.y1 - ext.y0);
        const cx = f.cv.getContext('2d');
        for (const [i, fill] of f.fills) {
          const g = doc.features[i].geometry;
          for (const poly of (g.type === 'Polygon' ? [g.coordinates] : g.coordinates)) {
            const pts = poly[0].map((p) => [(mx(p[0]) - ext.x0) * sx, (my(p[1]) - ext.y0) * sy]);
            const ys = pts.map((p) => p[1]), xs = pts.map((p) => p[0]);
            const y0 = Math.min(...ys), y1 = Math.max(...ys), x0 = Math.min(...xs), x1 = Math.max(...xs);
            if ((x1 - x0) * (y1 - y0) < 150 || x1 < 2 || y1 < 2 || x0 > ext.W - 2 || y0 > ext.H - 2) continue;
            // the middle of the widest stretch inside the piece on its middle row
            const y = (y0 + y1) / 2, xsx = [];
            for (const ring of poly) {
              const q = ring.map((p) => [(mx(p[0]) - ext.x0) * sx, (my(p[1]) - ext.y0) * sy]);
              for (let j = 0; j < q.length - 1; j++) { const [ax, ay] = q[j], [bx, by] = q[j + 1]; if ((ay > y) !== (by > y)) xsx.push(ax + ((y - ay) * (bx - ax)) / (by - ay)); }
            }
            xsx.sort((a, b) => a - b);
            let best = null;
            for (let j = 0; j + 1 < xsx.length; j += 2) if (!best || xsx[j + 1] - xsx[j] > best[1] - best[0]) best = [xsx[j], xsx[j + 1]];
            if (!best || best[1] - best[0] < 6) continue;
            const x = Math.round((best[0] + best[1]) / 2), yy = Math.round(y);
            if (x < 0 || yy < 0 || x >= ext.W || yy >= ext.H) continue;
            tested++;
            if (cx.getImageData(x, yy, 1, 1).data[3] < 200) missing.push(doc.polities[doc.features[i].properties.k]?.n + ' ' + fill.key);
          }
        }
        }
        const f = M._fc[M.active], ext = f.ext, cx = f.cv.getContext('2d');
        // saturation of the drawn flags (HSV), on a grid over the canvas
        const { data } = cx.getImageData(0, 0, ext.W, ext.H);
        let maxS = 0, n = 0;
        for (let o = 0; o < data.length; o += 4 * 7) {
          if (data[o + 3] < 250) continue;
          const mxv = Math.max(data[o], data[o + 1], data[o + 2]), mnv = Math.min(data[o], data[o + 1], data[o + 2]);
          if (mxv > 0) { maxS = Math.max(maxS, (mxv - mnv) / mxv); n++; }
        }
        // the same flags at full colour, for comparison: Spain's yellow
        const es = M._fc[M.active].fills && [...f.fills.values()].find((v) => v.key === 'm:ES');
        // badges: the images on the map are the flags of the time at full colour, in a dark frame
        const bs = [];
        for (const [c, z] of [[[0, 0], 0.43], [[60, 48], 1.9], [[-60, -18], 2.5], [[12, 48], 3.6]]) {
          m.jumpTo({ center: c, zoom: z });
          await new Promise((r) => setTimeout(r, 3000));
          // each layer on its own, again if MapLibre throws while it places symbols
          for (let t = 0; t < 10; t++) {
            try { bs.push(...['badge-lo', 'badge-hi'].flatMap((l) => m.queryRenderedFeatures({ layers: [l] })).map((b) => b.properties.id)); break; } catch { await new Promise((r) => setTimeout(r, 300)); }
          }
        }
        const bsat = [...new Set(bs)].map((id) => {
          const im = m.style.getImage(id)?.data;
          if (!im) return null;
          let s2 = 0;
          for (let y = 3; y < im.height - 3; y++) for (let x = 3; x < im.width - 3; x++) {
            const o = (y * im.width + x) * 4, a = im.data[o], b = im.data[o + 1], c = im.data[o + 2], mv = Math.max(a, b, c);
            if (mv > 40) s2 = Math.max(s2, (mv - Math.min(a, b, c)) / mv);
          }
          const fo = (1 * im.width + (im.width >> 1)) * 4;   // the middle of the second row: the white frame
          return { id, s: s2, frame: Math.min(im.data[fo], im.data[fo + 1], im.data[fo + 2]) > 200, w: im.width, h: im.height };
        }).filter(Boolean);
        return { tested, missing, maxS, n, es: !!es, bsat, size: JSON.stringify(m.getLayoutProperty('badge-lo', 'text-field')).replace(/^(.{0,90}).*$/, '$1') };
      });
      ok(fl.tested > 40 && fl.missing.length === 0, `flag mode: every piece of a state with a flag shows the flag, none the plain colour (${fl.tested} pieces tested in South America and the world${fl.missing.length ? '; plain: ' + fl.missing.slice(0, 5).join(', ') : ''})`);
      ok(fl.n > 1000 && fl.maxS < 0.66 && fl.es, `the flags on the land are faded: highest saturation on the canvas ${fl.maxS.toFixed(2)} (full-colour flags reach 1.0)`);
      ok(fl.bsat.length >= 3 && fl.bsat.some((b) => b.s > 0.85) && fl.bsat.every((b) => b.frame && b.h >= 56) && /"font-scale":0\.85/.test(fl.size),
        `badges stay at full colour in a white frame and are large (${fl.bsat.length} badges; highest saturation ${Math.max(...fl.bsat.map((b) => b.s)).toFixed(2)}; size ${fl.size})`);
      const tones = await pg.evaluate(async () => {
        const m = window.__geo.map.map;
        m.jumpTo({ center: [20, 45], zoom: 2.2 });
        await new Promise((r) => setTimeout(r, 4000));
        const t = m.queryRenderedFeatures({ layers: ['lbl-m', 'lbl-l', 'lbl-l-fb', 'lbl-l-line', 'lbl-emp', 'lbl-emp-fb', 'lbl-emp-line', 'lbl-s'] }).map((f) => f.properties.lc);
        return { light: t.filter((x) => x === 'light').length, dark: t.filter((x) => x === 'dark').length };
      });
      ok(tones.light >= 3 * tones.dark && tones.light > 5, `over the faded flags most names are black (${tones.light} black, ${tones.dark} white)`);
      ok(/One solid colour per state/.test(await pg.locator('#key').textContent()), 'the key says that each state is one solid colour');
      ok(p.errors.length === 0, `no console errors in the line and flag checks${p.errors.length ? ': ' + p.errors.slice(0, 3).join(' | ') : ''}`);
      await p.ctx.close();
    }

    // ---------------- round 12: fresh code on phones, flag fill that cannot fail silently, the bottom sheet ----------------
    {
      // every script and stylesheet URL carries the hash of its file; the modules are versioned by an import map
      const html = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
      const hash = (rel) => crypto.createHash('sha256').update(fs.readFileSync(path.join(ROOT, rel))).digest('hex').slice(0, 10);
      const refs = [...html.matchAll(/(?:src|href)="((?:js|css|vendor)\/[^"]+)"/g)].map((m) => m[1]);
      const badRef = refs.filter((u) => { const [f, q] = u.split('?v='); return !q || q !== hash(f); });
      const imap = JSON.parse((html.match(/<script type="importmap">([\s\S]*?)<\/script>/) || [])[1] || '{"imports":{}}').imports;
      const mods = fs.readdirSync(path.join(ROOT, 'js')).filter((f) => f.endsWith('.js'));
      const badMod = mods.filter((f) => imap[`./js/${f}`] !== `./js/${f}?v=${hash('js/' + f)}`);
      ok(refs.length >= 4 && !badRef.length && !badMod.length && /<meta name="build" content="[0-9a-f]{10}">/.test(html),
        `asset URLs are versioned by content (${refs.length} script/style URLs, ${mods.length} modules in the import map${badRef.length || badMod.length ? '; stale: ' + [...badRef, ...badMod].join(', ') + ' (run python3 tools/build_assets.py)' : ''})`);
      const phone = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true };
      // an old "Plain colours" choice (before round 12) does not turn the flags off
      const ctx = await browser.newContext(phone);
      await ctx.addInitScript(() => { try { if (!sessionStorage.getItem('seeded')) { localStorage.setItem('geohistory.fill', '"plain"'); sessionStorage.setItem('seeded', '1'); } } catch {} });
      const pg = await ctx.newPage();
      const perr = [];
      pg.on('pageerror', (e) => perr.push(String(e)));
      pg.on('console', (m) => { if (m.type() === 'error') perr.push(m.text()); });
      await pg.goto(BASE + '?y=1914&debug=1&fill=flag');
      await waitH1(pg, 'The world in 1914');
      await pg.waitForFunction(() => window.__geo?.state.snapDoc && window.__geo.map?.ready, null, { timeout: 60000 });
      await pg.waitForFunction(() => window.__geo.map.fillDiag().on, null, { timeout: 30000 }).catch(() => {});
      const d0 = await pg.evaluate(() => ({ ...window.__geo.map.fillDiag(), at: window.__geo.map.fillAt(37.6, 55.75), diag: document.querySelector('.diag')?.textContent || '' }));
      ok(d0.mode === 'flag' && d0.impl === 'canvas' && d0.at?.on && d0.at.key === 'm:RU', `phone: with ?fill=flag the flag fill is on (${d0.mode} via ${d0.impl}; Moscow ${d0.at?.key}, ${d0.check})`);
      ok(/fill flag via canvas/.test(d0.diag) && /max texture \d+/.test(d0.diag) && d0.cap <= Math.min(1536, d0.maxTex), `?debug=1 shows the renderer, texture size, canvases and fill mode (canvas cap ${d0.cap}, ${d0.canvasMB} MB)`);
      const js = await pg.evaluate(() => performance.getEntriesByType('resource').map((r) => r.name).filter((n) => /\/js\/[^/]+\.js/.test(n)));
      ok(js.length >= 10 && js.every((n) => /\?v=[0-9a-f]{10}$/.test(n)), `every module is fetched with its version (${js.length} modules${js.filter((n) => !/\?v=/.test(n)).map((n) => ' unversioned: ' + n).join('')})`);
      // the bottom sheet
      const geo = () => pg.evaluate(() => {
        const p = document.querySelector('#panel').getBoundingClientRect(), st = document.querySelector('.stage').getBoundingClientRect();
        return { size: document.querySelector('#panel').dataset.size, top: Math.round(p.top), mapVisible: Math.round(p.top - st.top), title: document.querySelector('#sheetTitle').textContent };
      });
      // the sheet has stopped moving (software WebGL makes the transition slow)
      const settle = async () => {
        let last = -1;
        for (let i = 0; i < 40; i++) {
          await pg.waitForTimeout(150);
          const t = await pg.evaluate(() => Math.round(document.querySelector('#panel').getBoundingClientRect().top));
          if (t === last) return;
          last = t;
        }
      };
      const g0 = await geo();
      ok(g0.size === 'collapsed' && g0.mapVisible > 844 * 0.7 && g0.title === 'The world in 1914', `phone: the sheet starts collapsed with the year as its title; the map shows ${g0.mapVisible}px of 844`);
      await pg.tap('#sheetHandle'); await settle();
      const g1 = await geo();
      ok(g1.size === 'half' && g1.mapVisible < g0.mapVisible - 200, `tapping the handle opens the sheet half way, and its click (however late it comes) leaves it so (${g1.size}; map ${g0.mapVisible} -> ${g1.mapVisible}px)`);
      // drags by touch (CDP touch events: the phone's own path)
      const cdp = await ctx.newCDPSession(pg);
      // each event carries its own time, `pause` ms apart (a slow software renderer then does not turn a swipe into a drag)
      let clock = Date.now() / 1000;
      const touch = (type, x, y) => cdp.send('Input.dispatchTouchEvent', { type, timestamp: clock, touchPoints: type === 'touchEnd' ? [] : [{ x, y }] });
      const drag = async (from, to, steps, pause) => {
        clock = Date.now() / 1000;
        await touch('touchStart', from.x, from.y);
        for (let i = 1; i <= steps; i++) { clock += (pause || 12) / 1000; await touch('touchMove', from.x + (to.x - from.x) * i / steps, from.y + (to.y - from.y) * i / steps); if (pause) await pg.waitForTimeout(pause); }
        clock += 0.005;
        await touch('touchEnd');
        await settle();
      };
      const barAt = async () => { const b = await pg.locator('#sheetBar').boundingBox(); return { x: b.x + 60, y: b.y + 22 }; };
      await drag(await barAt(), { x: 60, y: 120 }, 12, 40);
      const g2 = await geo();
      ok(g2.size === 'full' && g2.top < g1.top, `dragging the handle up opens it fully (top ${g1.top} -> ${g2.top})`);
      const b2 = await barAt();
      await drag(b2, { x: b2.x, y: b2.y + 300 }, 3, 0);
      const g3 = await geo();
      ok(g3.size === 'collapsed' && g3.mapVisible >= g0.mapVisible - 2, `a swipe down collapses it and the map gets its room back (${g3.size}, map ${g3.mapVisible}px)`);
      await pg.tap('#sheetChev'); await settle();
      const c1 = (await geo()).size;
      await pg.tap('#sheetChev'); await settle();
      const c2 = (await geo()).size;
      await pg.tap('#sheetChev'); await settle();
      const c3 = (await geo()).size;
      ok(c1 === 'half' && c2 === 'full' && c3 === 'collapsed', `the chevron button steps the sheet: ${c1}, ${c2}, ${c3}`);
      await pg.tap('#sheetChev'); await settle();
      // a pan on the map leaves the sheet alone; scrolling the panel leaves the map alone
      const c0 = await pg.evaluate(() => window.__geo.map.map.getCenter().lng);
      await pg.evaluate(() => { const b = document.querySelector('#panelBody'); b.scrollTop = 200; });
      const c0b = await pg.evaluate(() => window.__geo.map.map.getCenter().lng);
      const st0 = (await geo()).size;
      await drag({ x: 200, y: 200 }, { x: 120, y: 260 }, 6, 30);
      const st1 = await geo();
      const c1m = await pg.evaluate(() => window.__geo.map.map.getCenter().lng);
      ok(c0 === c0b && c1m !== c0 && st0 === 'half' && st1.size === 'half', `a pan on the map leaves the sheet alone, the panel's scroll leaves the map alone (${st0} -> ${st1.size}; map moved ${Math.abs(c1m - c0).toFixed(1)} degrees)`);
      await pg.reload();
      await waitH1(pg, 'The world in 1914');
      ok((await geo()).size === 'half', 'the sheet comes back at the height last chosen');
      const sw = await pg.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
      const row = await pg.evaluate(() => { const r = document.querySelector('.timebar').getBoundingClientRect(); return Math.round(r.height); });
      ok(sw[0] <= sw[1] && row <= 110, `the time bar is one compact row over the timeline (${row}px), no sideways scroll`);
      ok(perr.length === 0, `no console errors on the phone checks${perr.length ? ': ' + perr.slice(0, 3).join(' | ') : ''}`);
      await ctx.close();
      // the canvas path made to fail: the flags come in as a tiled pattern instead of not at all
      const ctxF = await browser.newContext(phone);
      const pf = await ctxF.newPage();
      await pf.goto(BASE + '?y=1914&fill=fail');
      await waitH1(pf, 'The world in 1914');
      await pf.waitForFunction(() => window.__geo?.map?.ready && window.__geo.map.fillImpl === 'pattern' && window.__geo.map.fillDiag().on, null, { timeout: 60000 }).catch(() => {});
      const fb = await pf.evaluate(() => ({ d: window.__geo.map.fillDiag(), at: window.__geo.map.fillAt(37.6, 55.75), pat: window.__geo.map.map.getPaintProperty('fpat' + window.__geo.map.active, 'fill-pattern') }));
      ok(fb.d.impl === 'pattern' && fb.at?.on && fb.at.key === 'm:RU' && Array.isArray(fb.pat) && fb.d.canvasMB < 0.1,
        `when the canvas check fails the pattern fill takes over (${fb.d.impl}, ${fb.d.why}; Moscow ${fb.at?.key} ${fb.at?.on ? 'shown' : 'not shown'}; canvases freed: ${fb.d.canvasMB} MB)`);
      await pf.evaluate(() => window.__geo.goToYear(1950));
      await waitH1(pf, 'The world in 1950');
      // (the year's title changes before the new map is in: wait for the 1950 map itself, the Soviet Union at Moscow,
      // not only the title, or the old map's fill passes for the new one, or the switch's own frames read as a failure)
      await pf.waitForFunction(() => window.__geo.state.snapDoc?.year === 1950 && !window.__geo.map._run
        && window.__geo.map.fillAt(37.6, 55.75)?.name === 'Soviet Union' && window.__geo.map.fillAt(37.6, 55.75)?.on, null, { timeout: 60000 }).catch(() => {});
      const fb2 = await pf.evaluate(() => window.__geo.map.fillAt(37.6, 55.75));
      ok(fb2?.on && fb2.impl === 'pattern' && fb2.name === 'Soviet Union', `the pattern fill follows a change of year (1950: ${fb2?.name}, ${fb2?.key} ${fb2?.on ? 'shown' : 'not shown'})`);
      await ctxF.close();
    }
    }   // end of the phone checks
  } catch (e) {
    console.error(e);
    failures++;
  } finally {
    if (browser) await browser.close();
    server.kill();
  }
  console.log(failures ? `${failures} check(s) failed` : 'all checks passed');
  process.exit(failures ? 1 : 0);
})();
