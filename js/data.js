// Data loading: small JSON files, fetched on demand and kept in memory. URLs carry the data version so
// browsers can cache them until the data changes.
import { tx } from './i18n.js';
import { DATA_VERSION } from './data-version.js';

const memo = new Map();
const base = new URL('../data/', import.meta.url);
// The Spanish site (its own repository) keeps only its translated files under data/ and reads the rest from the
// English site: its page names that folder in <meta name="gh-shared-data">, and its data-own the files and folders it has itself.
const sharedMeta = typeof document !== 'undefined' && document.querySelector('meta[name="gh-shared-data"]');
const shared = sharedMeta ? new URL(sharedMeta.content, location.href) : base;
const ownDirs = sharedMeta ? (sharedMeta.dataset.own || '').split(/\s+/).filter(Boolean) : null;
const own = (path) => !ownDirs || ownDirs.some((d) => path === d || path.startsWith(d + '/'));

export function dataUrl(path) {
  return new URL(path, own(path) ? base : shared).href + '?v=' + DATA_VERSION;
}

export function getJSON(path) {
  if (!memo.has(path)) {
    const p = fetch(dataUrl(path)).then((r) => {
      if (!r.ok) throw new Error(tx`Could not load ${path} (${r.status})`);
      return r.json();
    });
    p.catch(() => memo.delete(path));
    memo.set(path, p);
  }
  return memo.get(path);
}

// ---- borders ----
let bordersIndex = null;
let csIndex = null;
let clioIndex = null;
export async function loadBordersIndex() {
  if (!bordersIndex) {
    const [b, cs, clio] = await Promise.all([getJSON('borders/index.json'), getJSON('dated/index.json'),
      getJSON('clio/index.json').catch(() => null)]);
    bordersIndex = b.snapshots;
    csIndex = cs;
    clioIndex = clio;
  }
  return bordersIndex;
}

/** Yearly border sources: 'dated' (1886 to 2019, as on 1 July: tools/dated_units.py) or 'clio' (Cliopatria, one map per year), else null. */
export function yearlySource(y) {
  if (csIndex && y >= csIndex.from && y <= csIndex.to) return 'dated';
  if (clioIndex && y >= clioIndex.from && y <= clioIndex.to) return 'clio';
  return null;
}
export const isDatedYear = (y) => !!yearlySource(y);
export const datedRange = () => csIndex && [csIndex.from, csIndex.to];
export const clioRange = () => clioIndex && [clioIndex.from, clioIndex.to];

/** The border map for a year: a yearly map (dated or Cliopatria), else the latest snapshot at or before it.
 *  After 2019 the last dated map stands: the newest sketch map (2010) is older and out of date there
 *  (Zaire, no South Sudan). tools/yearly.py places events by the same rule. */
export function snapshotFor(year) {
  const src = yearlySource(year);
  if (src === 'clio') return { y: clioStored(year), cs: true, src };
  if (src) return { y: year, cs: true, src };
  if (csIndex && year > csIndex.to) return { y: csIndex.to, cs: true, src: 'dated' };
  let best = null;
  for (const s of bordersIndex || []) if (s.y <= year) best = s;
  return best;
}

/** Cliopatria stores a map only for years in which something changes: the latest stored year at or before y. */
function clioStored(y) {
  const ys = clioIndex.years;
  let lo = 0, hi = ys.length - 1;
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    if (ys[mid] <= y) lo = mid; else hi = mid - 1;
  }
  return ys[lo];
}

export function nextSnapshotAfter(y) {
  if (yearlySource(y) === 'clio') {
    const n = clioIndex.years.find((v) => v > y);
    if (n != null) return { y: n, cs: true, src: 'clio' };
  }
  if (yearlySource(y + 1)) return { y: y + 1, cs: true, src: yearlySource(y + 1) };
  const n = (bordersIndex || []).find((s) => s.y > y);
  const firstYearly = [clioIndex, csIndex].filter(Boolean).map((i) => i.from).filter((f) => f > y).sort((a, b) => a - b)[0];
  if (firstYearly && (!n || firstYearly <= n.y)) return { y: firstYearly, cs: true, src: yearlySource(firstYearly) };
  return n || null;
}

// ---- compact geometry (tools/geo.py encode_geom): rings as delta-encoded strings, 0.001 degree ----
function decodeRing(s) {
  const out = [];
  let x = 0, y = 0, i = 0;
  const n = s.length;
  while (i < n) {
    for (let k = 0; k < 2; k++) {
      let shift = 0, res = 0, b;
      do { b = s.charCodeAt(i++) - 63; res |= (b & 0x1f) << shift; shift += 5; } while (b >= 0x20);
      const d = res & 1 ? ~(res >> 1) : res >> 1;
      if (k === 0) x += d; else y += d;
    }
    out.push([x / 1000, y / 1000]);
  }
  return out;
}
export function decodeGeom(g) {
  if (g.coordinates) return g;
  return g.type === 'Polygon' ? { type: 'Polygon', coordinates: g.enc.map(decodeRing) }
    : { type: 'MultiPolygon', coordinates: g.enc.map((p) => p.map(decodeRing)) };
}

const shapeStore = new Map();
/** One shape of a yearly source by file and id (used for occupied countries that are off the map that year). */
export async function loadShape(src, f, id) {
  if (!shapeStore.has(src + '/' + f)) {
    const d = await getJSON(src + '/' + f);
    for (const [sid, sh] of Object.entries(d)) { sh.g = decodeGeom(sh.g); shapeStore.set(src + ':' + sid, sh); }
    shapeStore.set(src + '/' + f, true);
  }
  return shapeStore.get(src + ':' + id);
}
async function loadCsYear(y, src) {
  const yr = await getJSON(`${src}/years/${y}.json`);
  await Promise.all(yr.need.map(async (f) => {
    if (shapeStore.has(src + '/' + f)) return;
    const d = await getJSON(src + '/' + f);
    for (const [id, sh] of Object.entries(d)) { sh.g = decodeGeom(sh.g); shapeStore.set(src + ':' + id, sh); }
    shapeStore.set(src + '/' + f, true);
  }));
  const features = [];
  const clio = src === 'clio';
  // territories without a state point at a polity of an older world snapshot: rows with a snapshot year in the
  // Cliopatria years, the 'under' rows in the years from 1886 (tools/build_dated_fill.py)
  const under = new Map();
  const uRows = clio ? yr.rows.filter((r) => r[4]) : yr.under || [];
  await Promise.all([...new Set(uRows.map((r) => r[4]))].map(async (sy) => {
    // the outlines come from small extracts: of a snapshot borrowed from (u), or of the year's own (o) (tools/build_clio.py)
    const d = await getJSON(yr.ux?.includes(sy) ? `${src}/u${sy}.json` : yr.ox?.includes(sy) ? `${src}/o${sy}.json` : `borders/${sy}.json`);
    if (!d._byK) {
      d._byK = new Map();
      for (const f of d.features) {
        if (!d._byK.has(f.properties.k)) d._byK.set(f.properties.k, []);
        d._byK.get(f.properties.k).push(f.geometry);
      }
    }
    under.set(sy, d);
  }));
  const underPol = (id, n, p, s, sy, alt, k) => {
    const d = under.get(sy);
    const src0 = d.polities[id];
    for (const g of d._byK.get(id) || []) features.push({ type: 'Feature', geometry: g, properties: { k, c: null, p, u: 1 } });
    const pol = { n, p, a: src0.a, l: alt || src0.l, bb: src0.bb, pr: 3, under: sy };   // alt: a label point outside the states that cover part of it
    if (src0.ln && n === src0.n) pol.ln = src0.ln;   // the sketch map's label text, unless the row is renamed
    if (s) pol.s = s;
    return pol;
  };
  const polities = yr.rows.map(([id, n, p, s, extra, alt], k) => {
    if (clio && extra) return underPol(id, n, p, s, extra, alt, k);
    const sh = shapeStore.get(src + ':' + id);
    features.push({ type: 'Feature', geometry: sh.g, properties: { k, c: null, p } });
    const pol = { n, p, a: sh.a, l: sh.l, bb: sh.bb, pr: 3 };
    if (clio) pol.clio = [sh.s, sh.e];
    if (sh.o) {   // an OpenHistoricalMap outline the sources lack (tools/curated/ohm_patches.json), or a Cliopatria
      pol.o = sh.o;   // outline drawn again where Cliopatria merges that land into a larger state (curated/clio_dates.json)
      if (sh.ohm) pol.ohm = sh.ohm;
      if (sh.src) pol.src = sh.src;
    }
    else if (sh.fill) pol.fill = sh.fill;   // land no row of the dated table covers: a Cliopatria state's outline (tools/build_dated_fill.py)
    else if (!clio) {   // the dated maps: the days (YYYYMMDD) these borders held
      pol.dated = [sh.s, sh.e];
      if (sh.ap) pol.ap = 1;   // cut to a Cliopatria outline, which stands for a range of years
      if (extra) pol.cur = 1;
    }
    if (s) pol.s = s;
    return pol;
  });
  if (!clio) for (const [id, n, p, s, sy, alt] of uRows) polities.push(underPol(id, n, p, s, sy, alt, polities.length));
  // what is drawn, independent of the year: consecutive years with the same rows look the same
  const key = src + ':' + yr.rows.map((r) => r.slice(0, 5).join(',')).join('|') + (clio ? '' : '|' + uRows.map((r) => r.slice(0, 5).join(',')).join('|'));
  return { type: 'FeatureCollection', year: y, cs: true, src, date: yr.date, features, polities, largest: yr.largest, changes: yr.changes, key };
}

export async function loadSnapshot(s) {
  if (s.cs) return loadCsYear(s.y, s.src || 'dated');
  // a world sketch map (before 3400 BC): every territory is a people or culture, and each feature gets its
  // power key so that it can be coloured like the yearly maps
  const d = await getJSON('borders/' + s.f);
  const doc = { type: 'FeatureCollection', year: d.year, features: d.features.filter((f) => f.properties.k >= 0).map((f) => ({ type: 'Feature', geometry: f.geometry, properties: { k: f.properties.k, p: d.polities[f.properties.k].p, u: 1 } })),
    polities: d.polities.map((p) => ({ ...p, under: d.year })), largest: d.largest, changes: d.changes, key: tx('sketch:') + d.year };
  return doc;
}

// ---- events ----
let eventsIndex = null;
export async function loadEventsIndex() {
  eventsIndex = eventsIndex || (await getJSON('events/index.json'));
  return eventsIndex;
}

export function blocksFor(y0, y1) {
  return (eventsIndex?.blocks || []).filter((b) => b.b > y0 && b.a <= y1);
}

export function countFor(year) {
  return eventsIndex?.counts?.[year] || 0;
}

/** Years near `year` that have events (for "nothing recorded" hints). */
export function nearestYearsWithEvents(year, n = 3) {
  const ys = Object.keys(eventsIndex?.counts || {}).map(Number);
  ys.sort((a, b) => Math.abs(a - year) - Math.abs(b - year));
  return ys.slice(0, n).sort((a, b) => a - b);
}

export async function loadBlock(b) {
  const doc = await getJSON('events/' + b.f);
  if (!doc._ready) {
    for (const e of doc.events) e._block = b.f;
    doc._ready = true;
  }
  return doc;
}

/** Events that started in [y0, y1] plus long events still running at y1. */
export async function eventsBetween(y0, y1) {
  await loadEventsIndex();
  const docs = await Promise.all(blocksFor(y0, y1).map(loadBlock));
  const seen = new Set();
  const events = [];
  const ongoing = [];
  for (const d of docs) {
    for (const e of d.events) {
      if (e.y >= y0 && e.y <= y1) { events.push(e); seen.add(e.i); }
    }
  }
  for (const d of docs) {
    for (const e of [...d.events, ...(d.ongoing || [])]) {
      if (e.y < y0 && e.y2 && e.y2 >= y1 && !seen.has(e.i)) { ongoing.push(e); seen.add(e.i); }
    }
  }
  return { events, ongoing };
}

export async function findEvent(id) {
  const all = [...memo.keys()].filter((k) => k.startsWith('events/') && k !== 'events/index.json');
  for (const k of all) {
    try {
      const d = await memo.get(k);
      const e = d.events.find((x) => x.i === id);
      if (e) return e;
    } catch { /* ignore */ }
  }
  return null;
}

// ---- other files ----
export const loadPowers = () => getJSON('powers.json');
/** The order in which the powers choose their colours (tools/build_ranks.mjs). */
export const loadRanks = () => getJSON('ranks.json');
/** The colour each power keeps from one map to the next (tools/build_colors.mjs). */
export const loadColorPlan = () => getJSON('colorplan.json');
export const loadEntities = () => getJSON('entities.json');
export const loadUS = () => getJSON('us/states.json');
export const loadModern = () => getJSON('base/modern.json');
/** The sea and lakes: coarse ('lo', for world zoom, loaded first) or full. */
export const loadSea = (lo = false) => getJSON(lo ? 'base/sea_lo.json' : 'base/sea.json').then((d) => ({ sea: decodeGeom(d.sea), lakes: decodeGeom(d.lakes) }));
export const loadEmpires = () => getJSON('empires.json').catch(() => ({ empires: {}, rows: {}, undrawn: {}, notes: [] }));
export const loadSuccession = () => getJSON('succession.json').catch(() => ({}));
export const loadOccupations = () => getJSON('occupations.json').catch(() => ({ rows: [] }));
export const loadSearch = () => getJSON('search.json');
export const loadTopics = () => getJSON('topics.json').catch(() => ({}));
export const loadMeta = () => getJSON('meta.json');

/** Every year in which the drawn border map changes (a stored map starts), ascending. */
let storedCache = null;
export function storedYears() {
  if (storedCache) return storedCache;
  const ys = new Set((bordersIndex || []).map((s) => s.y));
  for (const y of clioIndex?.years || []) ys.add(y);
  if (csIndex) for (let y = csIndex.from; y <= csIndex.to; y++) ys.add(y);
  const sorted = [...ys].sort((a, b) => a - b);
  // a stored year counts when the map for it is its own (a sketch map inside the yearly range is not used)
  storedCache = sorted.filter((y) => snapshotFor(y)?.y === y);
  // the first year after a yearly range falls back to a sketch map: the map changes there too
  for (const r of [clioIndex, csIndex]) if (r && !storedCache.includes(r.to + 1) && snapshotFor(r.to + 1) && snapshotFor(r.to + 1).y !== snapshotFor(r.to).y) storedCache.push(r.to + 1);
  storedCache.sort((a, b) => a - b);
  return storedCache;
}
