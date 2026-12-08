// Turns a loaded border snapshot into what the map draws for one year: groups (empires, states, regions of
// peoples), draw slots, colours, and labels (points, and lines across the largest states for spaced lettering).
import { attachGroups, slotSteps, tones, empireName, colorGroups, fillCandidates, powerKey, groupSize } from './groups.js';

// today's countries' flag colours (data/flags/colors.json): {p: power key -> ISO, c: ISO -> [first, second]}
let FC = null;
export function setFlagColors(fc) { FC = fc; }
// the largest each power ever is, in thousands of km² (data/ranks.json, tools/build_ranks.mjs): the order in which
// the powers choose their colours. Without it they choose by their size in the year shown.
let RANKS = null;
export function setRanks(r) { RANKS = r?.z || null; }
// the colour each power keeps from one map to the next (data/colorplan.json, tools/build_colors.mjs): power key (or
// 'power key|group name' for another group of a power) -> [[from year, colour or null], ...]. From that year on (until
// its next entry) the power tries that colour before its own (null: its own first). Without it every map chooses
// afresh, and a power whose colour a neighbour took changed colour while they bordered and changed back when the
// border went.
let PLAN = null;
export function setColorPlan(p) { PLAN = p?.p || null; }
export function plannedColor(pk, year) {
  const runs = PLAN?.[pk];
  if (!runs) return null;
  let c = null;
  for (const [y, col] of runs) { if (y > year) break; c = col; }
  return c;
}
/** The present-day country a power's fill comes from (ISO code), or null. */
export const modernOf = (pk) => FC?.p?.[pk] || null;
import { makeAreaTest, bboxOf } from './geo.js';
import { outlineSteps } from './outline.js';
import { runSync, runSliced } from './steps.js';
import { flagFor, nowName, nowChipWidth } from './flags.js';
import { BOLD_ADV } from './glyphw.js';

// today's country at a point (set by main.js once data/base/modern.json is in): (lon, lat) -> ISO code or null
let modernAt = null;
export function setModernAt(fn) { modernAt = fn; }
/** Whether a polity is ruled from elsewhere: a dependency drawn with a ruler of another name (Egypt under British
 *  occupation, Haiti under American occupation) or a part of an empire that is not its ruling state (British
 *  India). Its power key, and so its colour, is its ruler's; its land is its own. */
export const ruledFrom = (p) => !!((p.s && p.s !== p.n) || (p.e && !p.core));
/** Today's country of a polity's own land (ISO), measured over all the land drawn for its name in the yearly maps
 *  (colors.json 'd', tools/build_flags.py), else the country at its label point once today's countries are in.
 *  Null when no one country holds half of it (French West Africa: see landSplit) or none is shown. */
export function landOf(p) {
  const v = FC?.d?.[p.n];
  if (v !== undefined) return typeof v === 'string' ? v : null;
  return modernAt && p.l ? modernAt(p.l[0], p.l[1]) : null;
}
/** The countries of today a dependency is split between, largest first ([ISO, ...]), or null. */
export const landSplit = (n) => (Array.isArray(FC?.d?.[n]) ? FC.d[n] : null);
/** Today's country for a polity: of its own land when it is ruled from elsewhere, else of its power (g: its group). */
export const nowIsoOf = (p, g) => (ruledFrom(p) ? landOf(p) : g?.iso ?? modernOf(p.p));
const norm = (t) => String(t || '').toLowerCase().replace(/^the /, '');
/** Today's flag to show after a name on the map ('now-XX'): the country that holds most of that land today.
 *  Null when the name already says it (Russia, West Germany) or the flag of the time shown under the name is
 *  that country's own (the British Empire under the Union Jack). */
export function nowChip(iso, label, flagName, year) {
  const mn = iso && nowName(iso);
  if (!mn) return null;
  const a = norm(label), b = norm(mn);
  if (!a || a.includes(b) || b.includes(a)) return null;
  const f = flagName && flagFor(flagName, year);
  if (f && norm(f.file).includes(b)) return null;
  return 'now-' + iso;
}

const REGION_HUES = ['#d9c08c', '#b4cf9c', '#dab4a0', '#a9cfc6', '#dccb8e', '#c9c0e0', '#bcd3a0', '#e0b7b9', '#a8c6dc', '#d6c4a2'];
const hash = (s) => { let hsh = 0; for (let i = 0; i < s.length; i++) hsh = (hsh * 31 + s.charCodeAt(i)) >>> 0; return hsh; };
const mercY = (lat) => (180 / Math.PI) * Math.log(Math.tan(Math.PI / 4 + (Math.max(-84, Math.min(84, lat)) * Math.PI) / 360));
const unmercY = (y) => (360 / Math.PI) * Math.atan(Math.exp((y * Math.PI) / 180)) - 90;
const BIG = 1300000;

/** A gently curved line across a polygon through its label point, along its long axis when that is not too
 *  steep: {line: [[lon, lat] x 3], len (Mercator degrees)} or null. */
function labelLine(geoms, l) {
  // the polygon that holds the label point (the largest one by construction of the label point)
  let best = null;
  const px = l[0], py = mercY(l[1]);
  for (const g of geoms) {
    for (const poly of (g.type === 'Polygon' ? [g.coordinates] : g.coordinates)) {
      const r = poly[0];
      let w = Infinity, e = -Infinity, s = Infinity, n = -Infinity;
      for (const p of r) { if (p[0] < w) w = p[0]; if (p[0] > e) e = p[0]; if (p[1] < s) s = p[1]; if (p[1] > n) n = p[1]; }
      if (l[0] < w || l[0] > e || l[1] < s || l[1] > n) continue;
      const size = (e - w) * (n - s);
      if (!best || size > best.size) best = { poly, size };
    }
  }
  if (!best) return null;
  const ring = best.poly[0];
  // long axis (principal component of the outline, in Mercator)
  const step = Math.max(1, Math.floor(ring.length / 400));
  let mx = 0, my = 0, cnt = 0;
  const pts = [];
  for (let i = 0; i < ring.length; i += step) { const x = ring[i][0], y = mercY(ring[i][1]); pts.push([x, y]); mx += x; my += y; cnt++; }
  mx /= cnt; my /= cnt;
  let sxx = 0, syy = 0, sxy = 0;
  for (const [x, y] of pts) { sxx += (x - mx) ** 2; syy += (y - my) ** 2; sxy += (x - mx) * (y - my); }
  let ang = 0.5 * Math.atan2(2 * sxy, sxx - syy);
  if (Math.abs(ang) > 0.61 || sxx + syy === 0) ang = 0;          // steeper than 35 degrees: write it level
  const elong = Math.sqrt(Math.max(sxx, syy) / (Math.min(sxx, syy) || 1));
  if (elong < 1.25) ang = 0;                                      // roundish shapes read best level
  const dx = Math.cos(ang), dy = Math.sin(ang);
  // crossings of the axis through the label point with every ring of the polygon
  const ts = [];
  for (const r of best.poly) {
    for (let i = 0; i < r.length - 1; i++) {
      const ax = r[i][0] - px, ay = mercY(r[i][1]) - py, bx = r[i + 1][0] - px, by = mercY(r[i + 1][1]) - py;
      const ca = ax * dy - ay * dx, cb = bx * dy - by * dx;
      if ((ca > 0) === (cb > 0)) continue;
      const f = ca / (ca - cb);
      ts.push((ax + (bx - ax) * f) * dx + (ay + (by - ay) * f) * dy);
    }
  }
  ts.sort((a, b) => a - b);
  let t0 = null, t1 = null;
  for (let i = 0; i + 1 < ts.length; i += 2) if (ts[i] <= 0 && ts[i + 1] >= 0) { t0 = ts[i]; t1 = ts[i + 1]; break; }
  if (t0 == null) return null;
  const len = t1 - t0;
  const a = t0 + len * 0.1, b = t1 - len * 0.1, mid = (a + b) / 2;
  const bulge = len * 0.025;      // a slight arc, bowed towards the pole
  const sgn = l[1] >= 0 ? 1 : -1;
  const pt = (t, off) => [px + t * dx - off * dy * sgn, unmercY(py + t * dy + off * dx * sgn)];
  const line = [];
  for (let i = 0; i <= 8; i++) { const t = a + ((b - a) * i) / 8; const u = (t - mid) / ((b - a) / 2); line.push(pt(t, bulge * (1 - u * u))); }
  return { line, len: (b - a) };
}

// ---- where a name may move (round 46)
// A name that cannot stand on its point (an event marker is there) moves above or beside it (round 24). At world zoom
// such a move is wide in degrees: in ten sample years the middle of a moved name stood over another state's land in
// 13 of the 74 large and medium names drawn on a phone (390 x 844; in 1415 the Mamluk Sultanate's name over the
// Sahara, the Polish–Lithuanian union's over the Golden Horde, the Sayyid dynasty's over the Timurid Empire) and in
// 20 of 121 in a 1280 x 800 window (the French Empire's over Egypt in 1950). So each name is given, for each tile
// zoom it is laid out at (0 to 4; above that all moves are short), only the places that keep its middle over its own
// land (an empire's: over any of its parts) or over the sea somewhere in that zoom step, the best first; besides
// above and beside its point it may shift a little about it, and on its point it may always stand. In the same years
// 79 names were drawn on the phone, 6 of them over another's land, and 123 in the window, 4 of them.
// The layers take them as text-variable-anchor-offset (js/map.js), with the offsets text-radial-offset gave.
const MID = 250000;             // the medium names (js/map.js AREA.m); BIG is the large ones (AREA.l)
const MOVE = {
  // big: the large states and the empires (js/map.js bigPt); mid: lbl-m; part: lbl-part, each with the layout its
  // layer gives it: capitals or not, text-letter-spacing and text-max-width in ems, text-line-height
  big: { r: 0.9, anchors: ['bottom', 'left', 'right', 'bottom-left', 'bottom-right'], nudges: [[-1.2, 0], [1.2, 0], [0, -0.8], [-1.2, -0.6], [1.2, -0.6], [-2.4, 0], [2.4, 0], [-2.4, -0.9], [2.4, -0.9]], upper: true, sp: 0.04, maxW: 7, lh: 1.1, bands: [0, 1, 2, 3, 4] },
  mid: { r: 0.8, anchors: ['top', 'bottom', 'left', 'right'], nudges: [[-1.2, 0], [1.2, 0], [0, -0.7], [0, 0.7]], upper: false, sp: 0, maxW: 7.5, lh: 1.2, bands: [1, 2, 3, 4] },
  part: { r: 0.8, anchors: ['top', 'bottom'], nudges: [[-1.2, 0], [1.2, 0]], upper: false, sp: 0, maxW: 7.5, lh: 1.2, bands: [3, 4] },
};
const lerp = (x, x0, x1, y0, y1) => (x <= x0 ? y0 : x >= x1 ? y1 : y0 + ((y1 - y0) * (x - x0)) / (x1 - x0));
// the text size at a zoom, as js/map.js sets it (bigSize, and zoomIn for lbl-m and lbl-part)
const sizeAt = (kind, z, a) => (kind === 'big' ? lerp(z, 1, 5, lerp(a, 1300000, 12000000, 9.8, 12), lerp(a, 1300000, 12000000, 12.5, 15.5))
  : kind === 'mid' ? lerp(z, 1.5, 5, 10.5, 13.5) : lerp(z, 3, 6, 11.5, 14));
// the offset of each anchor in ems (text-radial-offset r: diagonal anchors r/√2 each way), and the middle of the
// name from its point in px for a box of w x h px at text size f
const offsetOf = (an, r) => { const q = r / Math.SQRT2; return { bottom: [0, -r], top: [0, r], left: [r, 0], right: [-r, 0], 'bottom-left': [q, -q], 'bottom-right': [-q, -q] }[an]; };
const middleOf = (an, off, w, h, f) => [off[0] * f + (an.endsWith('left') ? w / 2 : an.endsWith('right') ? -w / 2 : 0),
  off[1] * f + (an.startsWith('bottom') ? -h / 2 : an.startsWith('top') ? h / 2 : 0)];
// The lines of a name as MapLibre lays them out (src/symbol/shaping.ts): it may break after a space, a dash and a few
// other marks, or after an image, and picks the breaks that bring the lines nearest an even share of the whole width
// within text-max-width (the last line rather shorter than longer), counting the glyphs' own widths (js/glyphw.js).
// Worked out like this, the boxes of the big names drawn in four sample years on a phone came within a pixel or two
// of MapLibre's; counted at 0.72 em a letter and broken at the max width, a name of three words and a flag (the Holy
// Roman Empire's in 1100, in four lines) was put in two.
const advOf = (cp) => { const b = BOLD_ADV[cp - (cp % 256)]; return b ? b.charCodeAt(cp % 256) - 48 : 0; };
const BREAKS = new Set([10, 32, 38, 41, 43, 45, 47, 173, 183, 8203, 8208, 8211, 8231]);
const IMG = -1;
/** [[ems of the glyphs, px of the image], ...] for each line of name n in a layer of kind m; chip: the width in px of
 *  today's flag after the name (0: none); lts: the text size the tile is laid out with (at its zoom + 1). */
const linesOf = (n, m, chip, lts) => {
  const cps = Array.from(m.upper ? n.toUpperCase() : n, (c) => c.codePointAt(0));
  if (chip) cps.push(32, IMG);
  const adv = (cp) => (cp === IMG ? chip / lts : advOf(cp) / 24) + m.sp;
  let total = 0;
  for (const cp of cps) total += adv(cp);
  const target = total / Math.max(1, Math.ceil(total / m.maxW));
  const bad = (w, last) => { const r = (w - target) ** 2; return last ? (w < target ? r / 2 : r * 2) : r; };
  const brk = [];
  const at = (i, x, last) => {
    let prior = null, b = bad(x, last);
    for (const q of brk) { const v = bad(x - q.x, last) + q.b; if (v <= b) { prior = q; b = v; } }
    return { i, x, prior, b };
  };
  let x = 0;
  cps.forEach((cp, i) => {
    if (cp !== 32 && cp !== 10) x += adv(cp);    // (a space takes no room at the end of a line)
    if (i < cps.length - 1 && (BREAKS.has(cp) || cp === IMG)) brk.push(at(i + 1, x, false));
  });
  const cuts = [];
  for (let e = at(cps.length, x, true); e; e = e.prior) cuts.unshift(e.i);
  const lines = [];
  let s = 0;
  for (const c of cuts) {
    let a = s, b = c;
    while (a < b && cps[a] === 32) a++;
    while (b > a && cps[b - 1] === 32) b--;
    let em = 0, img = 0;
    for (let i = a; i < b; i++) if (cps[i] === IMG) img = chip; else em += advOf(cps[i]) / 24 + m.sp;
    lines.push([em, img]);
    s = c;
  }
  return lines;
};
// the box of those lines in px at text size f (the flag scales with the text from its size at lts; a line with it is
// as high as the flag, 13 px, if that is more)
const boxOf = (lines, m, f, lts) => {
  let w = 0, h = 0;
  for (const [em, img] of lines) {
    w = Math.max(w, em * f + (img * f) / lts);
    h += img ? Math.max(m.lh * f, (13 * f) / lts) : m.lh * f;
  }
  return [w, h];
};
// the places a name may take other than its point, as [anchor, offset in ems]: first the whole name shifted a little
// (still about its point), then the name above or beside its point
const CANDS = Object.fromEntries(Object.entries(MOVE).map(([k, m]) => [k, [...m.nudges.map((o) => ['center', o]), ...m.anchors.map((an) => [an, offsetOf(an, m.r)])]]));
export const MOVE_FULL = Object.fromEntries(Object.entries(CANDS).map(([k, c]) => [k, ['center', [0, 0], ...c.flat()]]));

// the places found for a name at a zoom step, by all they depend on (see nameMoves); a shape is known by a number
const MOVES_SEEN = new Map();
const GEOM_ID = new WeakMap();
let geomIds = 0;
const idOf = (g) => { let i = GEOM_ID.get(g); if (i === undefined) GEOM_ID.set(g, (i = geomIds++)); return i; };

/** For a prepared map: (t, n, a, at, chip, own) => the properties v0 to v4 (the places a name may take at each tile
 *  zoom, as anchor-offset lists) and vk (a key of them), for the names whose layers move them; chip: the width of the
 *  flag after the name (0: none); own(feature): is that shape the name's own land. */
function nameMoves(doc) {
  // the shapes by 10-degree cells (of longitude and of Mercator y in degrees), to find the land under a point
  const cells = new Map();
  const cy = (lat) => Math.min(35, Math.max(0, Math.floor((mercY(lat) + 180) / 10)));
  const cx = (lon) => Math.min(35, Math.max(0, Math.floor((lon + 180) / 10)));
  for (const f of doc.features) {
    const b = f._bb;
    if (!b) continue;
    for (let i = cx(b[0]); i <= cx(b[2]); i++) for (let j = cy(b[1]); j <= cy(b[3]); j++) {
      const c = i * 36 + j;
      let l = cells.get(c);
      if (!l) cells.set(c, (l = []));
      l.push(f);
    }
  }
  // may a name's middle stand at x, y: over the sea (no shape there) or over its own land (`own` says of a shape
  // whether it is); a shape that is not its own is only tested while no land has been found
  const free = (x, y, own) => {
    let land = false;
    for (const f of cells.get(cx(x) * 36 + cy(y)) || []) {
      const b = f._bb;
      if (x < b[0] || x > b[2] || y < b[1] || y > b[3]) continue;
      if (own(f)) { if (makeAreaTest([f.geometry])(x, y)) return true; }
      else if (!land && makeAreaTest([f.geometry])(x, y)) land = true;
    }
    return !land;
  };
  return (t, n, a, at, chip, own) => {
    const kind = t === 'e' || (t === 's' && a >= BIG) ? 'big' : t === 's' && a >= MID ? 'mid' : t === 'p' && a >= MID ? 'part' : null;
    if (!kind || !at) return {};
    const m = MOVE[kind];
    const out = {};
    let vk = '';
    const cands = CANDS[kind];
    const base = t + kind + '|' + n + '|' + at[0] + ',' + at[1] + '|' + chip + '|';
    for (const z of m.bands) {
      // each place is tried at three zooms across the step (a move is widest in degrees at the lower end, the name
      // largest at the upper): a place whose middle is over another state's land at all three is left out, and those
      // over the name's own land or the sea at more of them come first, else in the order of the list. (With only
      // the places above and beside the point, and the box guessed from the number of letters, the Ottoman and
      // Spanish empires' names had none left on the phone's world view in 1600 and were not drawn.)
      const lts = sizeAt(kind, z + 1, a), lines = linesOf(n, m, chip, lts);
      const sz = [z + 0.15, z + 0.5, z + 0.85].map((zz) => { const f = sizeAt(kind, zz, a); return [360 / (512 * 2 ** zz), f, ...boxOf(lines, m, f, lts)]; });
      // the middle of the name in each place at each zoom
      const pts = cands.map(([an, off]) => sz.map(([deg, f, w, h]) => {
        const [dx, dy] = middleOf(an, off, w, h, f);
        return [((((at[0] + dx * deg + 180) % 360) + 360) % 360) - 180, unmercY(mercY(at[1]) - dy * deg)];
      }));
      // the shapes those may fall in, and which of them are the name's own: a name with the same shapes about it as
      // in a year before has the same places (while the years play, most names are looked up, not worked out again)
      const near = new Set();
      for (const ps of pts) {
        for (const [x, y] of ps) {
          for (const f of cells.get(cx(x) * 36 + cy(y)) || []) {
            const b = f._bb;
            if (x >= b[0] && x <= b[2] && y >= b[1] && y <= b[3]) near.add(f);
          }
        }
      }
      const key = base + z + '|' + sz.map((q) => q[1]).join(',') + '|' + lts + '|' + [...near].map((f) => idOf(f.geometry) * 2 + (own(f) ? 1 : 0)).sort((i, j) => i - j).join(',');
      let order = MOVES_SEEN.get(key);
      if (!order) {
        const bad = pts.map((ps) => ps.reduce((c, [x, y]) => c + (free(x, y, own) ? 0 : 1), 0));
        order = cands.map((_, i) => i).filter((i) => bad[i] < 3).sort((i, j) => bad[i] - bad[j] || i - j);
        if (MOVES_SEEN.size >= 8000) MOVES_SEEN.clear();
        MOVES_SEEN.set(key, order);
      }
      out['v' + z] = ['center', [0, 0], ...order.flatMap((i) => cands[i])];
      vk += order.map((i) => i.toString(36)).join('') + '.';
    }
    out.vk = vk;
    return out;
  };
}

/** Prepare a snapshot document for a year. Returns the signature of its empire groups.
 *  `prev`: the label places of the map shown before (doc._lbl of that map). While the years run, a power's
 *  name stays where it was as long as that place is still inside the power, so names do not jump about. */
export const prepareDoc = (doc, opts) => runSync(prepareSteps(doc, opts));

/** The same, in slices of a few milliseconds with frames drawn in between (the next map is prepared while a
 *  change is on screen). The document is only half prepared until the promise resolves: do not show it before. */
export const prepareDocAsync = (doc, opts) => runSliced(prepareSteps(doc, opts));

function* prepareSteps(doc, { emp, powers, year, dark, prev = null }) {
  const { groups, sig } = attachGroups(doc, emp, year);
  doc.groups = groups;
  doc.fy = year;          // the year the flags are drawn for (js/flagfill.js)
  const pols = doc.polities;
  const featsOf = new Map();
  for (const f of doc.features) { const k = f.properties.k; if (!featsOf.has(k)) featsOf.set(k, []); featsOf.get(k).push(f); }
  for (const f of doc.features) { const p = pols[f.properties.k]; f.properties.u = p.under && !p.s ? 1 : 0; }
  yield;
  const adj = yield* slotSteps(doc, groups, 7);
  doc.adj = adj;
  const colorOf = (key) => powers[key]?.color || '#c9c1b0';
  const prefs = groups.map((g) => {
    if (g.kind === 'region') return null;
    g.pk = powerKey(g, pols, emp, powers);   // what its colour is remembered by from year to year
    g.iso = modernOf(g.pk);
    g.carea = groupSize(g, pols, emp);
    return fillCandidates(g.pk || g.name, powers[g.pk]?.color, g.iso ? FC.c[g.iso] : null);
  });
  // the order in which the powers choose their colours: by the largest each ever is, the same in every year (by this
  // year's size, two neighbours of about the same size took turns to choose first, and traded colours). Only a
  // power's largest group of the year has its rank; another of its groups (a dependency drawn as a state in its
  // ruler's colour, as Egypt under British occupation) chooses by its own size: with the ruler's rank each chose
  // before France, and the French Empire changed colour whenever one came or went.
  const main = new Map();
  groups.forEach((g, i) => {
    if (g.kind !== 'region' && g.pk && !(main.has(g.pk) && groups[main.get(g.pk)].carea >= g.carea)) main.set(g.pk, i);
  });
  groups.forEach((g, i) => {
    if (g.kind === 'region') return;
    const r = RANKS?.[g.pk];
    g.rk = r != null && main.get(g.pk) === i ? r * 1000 : g.carea;
    // the colour it tries first (data/colorplan.json): the power's planned colour; another group of the power (a
    // kingdom or a dependency drawn apart: the West Franks, Egypt under British occupation) its own, if it has one
    const kept = g.pk && ((main.get(g.pk) !== i && plannedColor(g.pk + '|' + g.name, year)) || plannedColor(g.pk, year));
    if (kept) prefs[i] = [kept, ...prefs[i].filter((c) => c !== kept)];
  });
  const pick = colorGroups(groups, adj, prefs);
  yield;
  doc.powerColor = new Map();
  for (let gi = 0; gi < groups.length; gi++) {
    const g = groups[gi];
    if (gi % 40 === 39) yield;
    if (g.kind === 'region') g.color = REGION_HUES[hash(g.name) % REGION_HUES.length];
    else {
      g.color = pick.get(gi);
      if (g.pk && !doc.powerColor.has(g.pk)) doc.powerColor.set(g.pk, g.color);
    }
    const tg = tones(g.color, g.name, dark);
    for (const k of g.members) {
      const p = pols[k];
      const multi = g.kind === 'empire' && g.members.length > 1;
      const own = g.kind === 'region' ? tones(colorOf(p.p), p.n, dark).under : multi ? tones(g.color, p.n, dark).part : tg.fill;
      p.color = g.kind === 'region' ? tones(g.color, g.name, dark).under : tg.fill;
      for (const f of featsOf.get(k) || []) {
        Object.assign(f.properties, { c: p.color, c2: own, ce: tg.edge, s: g.slot || 0, g: p.g, in: multi ? 1 : 0 });
      }
    }
  }

  yield;
  // the boxes the war layer finds a battle's land by (main.js updateWar), and the names' moves below the land under
  // a point: here, in slices, not as the year shows (a shape's box is worked out once, js/geo.js: a few shapes at a
  // time, for those not seen before)
  for (let i = 0; i < doc.features.length; i++) {
    const f = doc.features[i];
    if (!f._bb) { f._bb = bboxOf([f.geometry]); if (i % 12 === 11) yield; }
  }
  const movesOf = nameMoves(doc);
  yield;
  // ---- labels
  const labels = [], lines = [];
  const placed = new Map();
  const text = (p) => p.ln || p.n;
  const kOf = new Map(pols.map((p, k) => [p, k]));   // a label's polity: the map picks a black or white name from the land under it
  // today's flag after the name of a state, an empire or a part of one (see nowChip)
  const chipOf = (t, n, p) => {
    if (t !== 's' && t !== 'e' && t !== 'p') return {};
    const g = groups[p.g];
    const core = t === 'e' && g ? g.members.map((k) => pols[k]).find((q) => q.core) : null;
    // a state or an empire: the country that holds most of its land (by its power); a part of an empire or a
    // dependency: the country its own land is in now (British India is India and Egypt under British occupation
    // Egypt, not the United Kingdom)
    const iso = t === 'e' ? g?.iso : nowIsoOf(p, g);
    const mf = nowChip(iso, n, core?.n || p.n, year);
    return mf ? { mf } : {};
  };
  // a name that moves aside from a marker (round 46: see nameMoves): an empire's over any of its parts, a state's or
  // a part's over its own land
  const ownOf = (t, p) => {
    const k = kOf.get(p);
    return t === 'e' && groups[p.g] ? (f) => pols[f.properties.k].g === p.g : (f) => f.properties.k === k;
  };
  const moving = [];      // the names whose places are worked out below, in steps
  const point = (t, n, a, p, extra = {}, at = p.l) => {
    const chip = chipOf(t, n, p);
    const f = { type: 'Feature', geometry: { type: 'Point', coordinates: at }, properties: { t, n, a, k: kOf.get(p) ?? -1, ...chip, ...extra } };
    labels.push(f);
    moving.push([f, chip.mf ? nowChipWidth(chip.mf.slice(4)) : 0, p]);
  };
  const big = (t, n, a, p) => {
    const geoms = (featsOf.get(pols.indexOf(p)) || []).map((f) => f.geometry);
    let key = t + '|' + n;
    while (placed.has(key)) key += '+';
    let at = p.l;
    const pv = prev?.get(key);
    let test = null;
    if (pv) {
      test = makeAreaTest(geoms);
      if (test(pv.at[0], pv.at[1])) at = pv.at;
      if (pv.line && at === pv.at && pv.line.every((q) => test(q[0], q[1]))) {
        // the same name along the same line as on the map before
        const lp = { ...pv.props, a, k: kOf.get(p) ?? -1 };
        delete lp.mf;
        lines.push({ type: 'Feature', geometry: { type: 'LineString', coordinates: pv.line }, properties: { ...lp, ...chipOf(t, n, p) } });
        placed.set(key, pv);
        point(t, n, a, p, { zf: pv.props.zf }, at);
        return at;
      }
    }
    const ll = a >= BIG ? labelLine(geoms, at) : null;
    const chars = n.length;
    let zf = 99;
    const props = { t, n, a, k: kOf.get(p) ?? -1, ...chipOf(t, n, p) };
    placed.set(key, { at, line: ll && ll.len >= 6 ? ll.line : null, props });
    if (ll && ll.len >= 6) {
      const pxAt = (z) => (ll.len * 512 * 2 ** z) / 360;
      const font = 13;
      zf = Math.log2((chars * font * 0.72) / (0.62 * pxAt(0)));
      for (let z = 1; z <= 8; z++) props['s' + z] = Math.max(0.06, Math.min(0.45, (0.62 * pxAt(z) - chars * font * 0.62) / (chars * font)));
      props.zf = Math.max(0, Math.round(zf * 10) / 10);
      lines.push({ type: 'Feature', geometry: { type: 'LineString', coordinates: ll.line }, properties: props });
    }
    point(t, n, a, p, { zf: ll && ll.len >= 6 ? props.zf : 99 }, at);
    // a badge goes below the label point: below the compact name, and below the name along the line (which
    // runs through the point, bowed towards the pole) when that is placed instead
    return at;
  };
  for (const g of groups) {
    yield;
    const ms = g.members.map((k) => pols[k]).filter((p) => p.l);
    if (!ms.length) continue;
    if (g.kind === 'state') {
      const p = ms[0];
      g.at = big('s', text(p), p.a, p);
    } else if (g.kind === 'empire') {
      // the empire's name on its largest part, and again on other large parts far away from it
      const sorted = [...ms].sort((a, b) => b.a - a.a);
      const anchors = [];
      for (const p of sorted) {
        if (anchors.length >= 4) break;
        if (!anchors.length || (p.a >= 900000 && anchors.every((q) => Math.hypot(q.l[0] - p.l[0], q.l[1] - p.l[1]) > 42))) anchors.push(p);
      }
      // an empire with one drawn member (its other parts are only listed) keeps that member's own name
      const name = ms.length === 1 ? text(ms[0]) : g.name;
      anchors.forEach((p, i) => { const at = big('e', name, i ? p.a : Math.max(g.area, BIG), p); if (!i) g.at = at; });
      for (const p of ms) point('p', text(p), p.a, p, { zf: 99 });
    } else {
      // a region of peoples: its name at the member nearest the area-weighted middle
      let sx = 0, sy = 0, sa = 0;
      for (const p of ms) { const w = p.a || 1; sx += p.l[0] * w; sy += p.l[1] * w; sa += w; }
      const cx = sx / sa, cy = sy / sa;
      const at = ms.reduce((a, b) => (Math.hypot(b.l[0] - cx, b.l[1] - cy) < Math.hypot(a.l[0] - cx, a.l[1] - cy) ? b : a));
      point('r', g.name, g.area, at, { zf: 99 });
      for (const p of ms) point('u', text(p), p.a, p, { zf: 99 });
    }
  }
  // where each name may move: a large name over detailed land, worked out afresh, takes a few milliseconds
  for (const [f, chip, p] of moving) {
    const q = f.properties;
    const mv = movesOf(q.t, q.n, q.a, f.geometry.coordinates, chip, ownOf(q.t, p));
    if (mv.vk !== undefined) { Object.assign(q, mv); yield; }
  }
  doc.labels = { type: 'FeatureCollection', features: labels };
  doc.labelLines = { type: 'FeatureCollection', features: lines };
  doc._lbl = placed;
  // the signature says when the map must be drawn again: the groups, and what the names say (an empire renamed in a
  // year that keeps the border map of the year before kept its old name on the map: the Habsburg Monarchy in 1804,
  // the Swedish Empire in 1611), and the flags after them
  let nh = 0;
  for (const f of labels) {
    // (and where a name may move: the land round it can change in a year whose groups and names stay)
    const t = f.properties.t + f.properties.n + '|' + (f.properties.mf || '') + (f.properties.vk || '');
    for (let i = 0; i < t.length; i++) nh = (Math.imul(nh, 31) + t.charCodeAt(i)) >>> 0;
  }
  // and the colours (a power's planned colour can change in a year that keeps the groups)
  for (const g of groups) for (let i = 1; i < 7; i++) nh = (Math.imul(nh, 31) + g.color.charCodeAt(i)) >>> 0;
  doc.sig = sig + '|' + dark + '|' + nh.toString(36);
  // the lines of the map (js/outline.js): they depend on the groups only
  if (doc._olSig !== sig) {
    const t0 = performance.now();
    doc.outlines = yield* outlineSteps(doc);
    doc._olSig = sig;
    doc._olMs = Math.round(performance.now() - t0);
  }
  return doc.sig;
}

export { empireName };
