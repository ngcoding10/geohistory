// Step 4c (after the border maps, data/empires.json and data/powers.json): write data/ranks.json, the largest each
// power ever is on the yearly maps, by the size its colour is chosen by (js/groups.js groupSize: a state's land, an
// empire's ruling state's land or a quarter of the whole). The map lets the powers choose their colours in this
// order (js/groups.js colorGroups): by their size in the year shown, two neighbours of about the same size took
// turns to choose first from one map to the next and traded colours (the British and Russian Empires, red and
// blue, six times between 1846 and 1868).
//
//   node tools/build_ranks.mjs
//
// Every year of the yearly maps (Cliopatria to 1885, CShapes from 1886, its last map until today) is grouped as the
// map groups it (js/groups.js attachGroups, the same code), so empires count as they are drawn in each year.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DATA = path.join(ROOT, 'data');
const { attachGroups, powerKey, groupSize } = await import(path.join(ROOT, 'js', 'groups.js'));
const read = (p) => JSON.parse(fs.readFileSync(path.join(DATA, p), 'utf8'));

const emp = read('empires.json');
const powers = read('powers.json');
const MAX_YEAR = new Date().getFullYear();

// shape areas (and label points) by source and id, from the shape files a year needs
const shapes = new Map();
const loadedFiles = new Set();
function needShapes(src, files) {
  for (const f of files) {
    if (loadedFiles.has(src + '/' + f)) continue;
    for (const [id, sh] of Object.entries(read(`${src}/${f}`))) shapes.set(src + ':' + id, { a: sh.a, l: sh.l });
    loadedFiles.add(src + '/' + f);
  }
}
// the older world snapshots that Cliopatria years borrow territories without a state from (js/data.js loadCsYear)
const underDocs = new Map();
function underDoc(yr, sy) {
  const f = yr.ux?.includes(sy) ? `clio/u${sy}.json` : yr.ox?.includes(sy) ? `clio/o${sy}.json` : `borders/${sy}.json`;
  if (!underDocs.has(f)) underDocs.set(f, read(f).polities);
  return underDocs.get(f);
}
// the polities of a stored year, as js/data.js loadCsYear makes them (the fields grouping uses)
const polCache = new Map();
function polities(src, y) {
  const key = src + ':' + y;
  if (polCache.has(key)) return polCache.get(key);
  const yr = read(`${src}/years/${y}.json`);
  needShapes(src, yr.need);
  const clio = src === 'clio';
  const pols = yr.rows.map(([id, n, p, s, extra, alt]) => {
    if (clio && extra) {
      const src0 = underDoc(yr, extra)[id];
      const pol = { n, p, a: src0.a, l: alt || src0.l, under: extra };
      if (s) pol.s = s;
      return pol;
    }
    const sh = shapes.get(src + ':' + id);
    const pol = { n, p, a: sh.a, l: sh.l };
    if (s) pol.s = s;
    return pol;
  });
  polCache.clear();   // one stored year at a time: the years are walked in order
  polCache.set(key, pols);
  return pols;
}

const clioIdx = read('clio/index.json');
const csIdx = read('cshapes/index.json');
const clioStored = (y) => { let best = null; for (const s of clioIdx.years) { if (s > y) break; best = s; } return best; };
const peak = new Map();
let n = 0;
const visit = (src, stored, year) => {
  const pols = polities(src, stored);
  const { groups } = attachGroups({ polities: pols }, emp, year);
  for (const g of groups) {
    if (g.kind === 'region') continue;
    const pk = powerKey(g, pols, emp, powers);
    if (!pk) continue;
    const s = groupSize(g, pols, emp);
    if (s > (peak.get(pk) || 0)) peak.set(pk, s);
  }
  n++;
};
for (let y = clioIdx.from; y <= clioIdx.to; y++) if (y !== 0) visit('clio', clioStored(y), y);
for (let y = csIdx.from; y <= csIdx.to; y++) visit('cshapes', y, y);
for (let y = csIdx.to + 1; y <= MAX_YEAR; y++) visit('cshapes', csIdx.to, y);

// in thousands of km², powers that reach 1,000 km² (the others choose by their size in the year, which is less)
const z = {};
for (const [pk, s] of [...peak].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1))) {
  const v = Math.round(s / 1000);
  if (v >= 1) z[pk] = v;
}
const out = {
  _about: 'The largest each power ever is on the yearly maps, in thousands of km², by the size its colour is chosen by '
    + '(js/groups.js groupSize); the powers choose their colours in this order. Written by tools/build_ranks.mjs.',
  z,
};
fs.writeFileSync(path.join(DATA, 'ranks.json'), JSON.stringify(out, null, 0) + '\n');
console.log(`${n} years grouped; ${Object.keys(z).length} powers ranked; largest:`,
  Object.entries(z).slice(0, 8).map(([k, v]) => `${k} ${v}`).join(', '));
