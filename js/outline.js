// The outlines of the states on one map (called by js/prepare.js). Every edge of every state's outline is
// classed by what lies just outside it:
//   'b'  another state: a border, drawn as one solid black line (the same width everywhere, flags or not)
//   'i'  another part of the same empire: a thin grey line, shown only when zoomed in
//   'o'  no state at all (the sea, or land of peoples or unclaimed): a thin dark line, like the coast
// Edges between pieces of the same state get no line. A border is drawn by the pieces on both sides of it (each
// finds the other), and each piece's border lines are cut by the piece across them ('nb', its feature index), so
// that a change can keep each copy as long as either side of it is still drawn (js/map.js show()). The test is a point a little outside the middle of each
// edge, so neighbours whose outlines were simplified apart (or overlap a little) still find each other.
// Each line carries the area of its piece at zoom 0 ('pa', square pixels of a 512-pixel world), so the map can
// leave out the outlines of specks that would be smaller than a few pixels on screen.
import { runSync } from './steps.js';

const EPS = [0.03, 0.1];      // degrees: how far outside an edge to look (again further where nothing was found)
const CELL = 4;               // degrees: the grid the pieces are indexed by

// Shapes are shared by the maps of many years (js/data.js keeps them): the lines of a piece are remembered
// with the pieces around it, and reused while those are the same (the years play without redoing them).
const ids = new WeakMap();
let nextId = 1;
const idOf = (o) => { let v = ids.get(o); if (!v) ids.set(o, (v = nextId++)); return v; };
const memo = new WeakMap();   // piece (its rings array) -> {sig, runs, pa}
export const outlineStats = { pieces: 0, reused: 0 };

const polysOf = (g) => (g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : []);
const mercY = (lat) => { const l = Math.max(-85.05, Math.min(85.05, lat)) * Math.PI / 180; return (0.5 - Math.log(Math.tan(Math.PI / 4 + l / 2)) / (2 * Math.PI)) * 512; };

/** A piece (polygon with its holes) prepared for fast point tests: its edges sorted into horizontal bands. The
 *  bands depend on the shape only: those of the shapes used last are kept (a map is prepared again for each
 *  year it is shown in, and the next year's map shares most of its shapes), up to INDEX_KEEP edges in all. */
const INDEX_KEEP = 600000;
const indexed = new Map();   // the rings of a piece -> its bands; oldest first
let indexedEdges = 0;
function indexPiece(poly, fi, k, g) {
  let ix = indexed.get(poly);
  if (ix) { indexed.delete(poly); indexed.set(poly, ix); }
  else {
    indexed.set(poly, (ix = indexShape(poly)));
    indexedEdges += ix.ne;
    for (const [q, old] of indexed) {
      if (indexedEdges <= INDEX_KEEP || q === poly) break;
      indexed.delete(q);
      indexedEdges -= old.ne;
    }
  }
  return { fi, k, g, poly, bb: ix.bb, bands: ix.bands, bh: ix.bh, nb: ix.nb, ex: ix.ex };
}
function indexShape(poly) {
  let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity, ne = 0;
  for (const r of poly) { ne += r.length - 1; for (const p of r) { if (p[0] < w) w = p[0]; if (p[0] > e) e = p[0]; if (p[1] < s) s = p[1]; if (p[1] > n) n = p[1]; } }
  const nb = Math.max(1, Math.min(256, Math.ceil(ne / 12)));
  const bh = (n - s) / nb || 1;
  const bands = Array.from({ length: nb }, () => []);
  const ex = new Float64Array(ne * 4);
  let j = 0;
  for (const r of poly) {
    for (let i = 0; i < r.length - 1; i++, j++) {
      const a = r[i], b = r[i + 1];
      ex[j * 4] = a[0]; ex[j * 4 + 1] = a[1]; ex[j * 4 + 2] = b[0]; ex[j * 4 + 3] = b[1];
      const b0 = Math.max(0, Math.min(nb - 1, Math.floor((Math.min(a[1], b[1]) - s) / bh)));
      const b1 = Math.max(0, Math.min(nb - 1, Math.floor((Math.max(a[1], b[1]) - s) / bh)));
      for (let q = b0; q <= b1; q++) bands[q].push(j);
    }
  }
  return { bb: [w, s, e, n], bands, bh, nb, ex, ne };
}

function inside(pc, x, y) {
  const [w, s, e, n] = pc.bb;
  if (x < w || x > e || y < s || y > n) return false;
  const band = pc.bands[Math.max(0, Math.min(pc.nb - 1, Math.floor((y - s) / pc.bh)))];
  const ex = pc.ex;
  let c = false;
  for (const j of band) {
    const x1 = ex[j * 4], y1 = ex[j * 4 + 1], x2 = ex[j * 4 + 2], y2 = ex[j * 4 + 3];
    if ((y1 > y) !== (y2 > y) && x < x1 + ((y - y1) * (x2 - x1)) / (y2 - y1)) c = !c;
  }
  return c;
}

/** Line features for the outlines of the states of a prepared document (features need properties k, u, g). */
export const buildOutlines = (doc) => runSync(outlineSteps(doc));

/** The same as buildOutlines, as a generator that yields after each piece (js/steps.js). */
export function* outlineSteps(doc) {
  const pieces = [];
  let work = 0;
  for (let fi = 0; fi < doc.features.length; fi++) {
    const p = doc.features[fi].properties;
    if (p.u === 1 || !(p.k >= 0)) continue;
    for (const poly of polysOf(doc.features[fi].geometry)) {
      if (!(poly[0]?.length > 3)) continue;
      if (!indexed.has(poly)) for (const r of poly) work += r.length;   // (a shape indexed before costs nothing)
      pieces.push(indexPiece(poly, fi, p.k, p.g));
      if (work > 5000) { work = 0; yield; }
    }
  }
  const grid = new Map();
  const cellKey = (cx, cy) => cx * 1000 + cy;
  pieces.forEach((pc, i) => {
    const [w, s, e, n] = pc.bb;
    for (let cx = Math.floor(w / CELL); cx <= Math.floor(e / CELL); cx++) {
      for (let cy = Math.floor(s / CELL); cy <= Math.floor(n / CELL); cy++) {
        const key = cellKey(cx, cy);
        let l = grid.get(key);
        if (!l) grid.set(key, (l = []));
        l.push(i);
      }
    }
  });
  // the feature index of each piece's shape, for the border lines' 'nb'
  const fiOf = new Map(pieces.map((pc) => [idOf(pc.poly), pc.fi]));
  // what is at a point, seen from the piece `self`: 'b' and the id of the shape there (a border), 'i', 'x' (the same
  // state) or null (nothing)
  const what = (self, x, y) => {
    if (x > 180) x -= 360; else if (x < -180) x += 360;
    const l = grid.get(cellKey(Math.floor(x / CELL), Math.floor(y / CELL)));
    if (!l) return null;
    let res = null;
    for (const i of l) {
      const pc = pieces[i];
      if (!inside(pc, x, y)) continue;
      if (pc.k === self.k) { res ||= 'x'; continue; }
      if (pc.g === self.g && self.g != null) { res = 'i'; continue; }
      return 'b' + idOf(pc.poly);
    }
    return res;
  };
  const out = [];
  // a piece's lines as features: its borders one per piece across them, its inner and open edges one each
  const emit = (runs, pk, pa, fi) => {
    for (const [pid, lines] of runs.b) out.push({ type: 'Feature', geometry: { type: 'MultiLineString', coordinates: lines }, properties: { ol: 1, e: 'b', k: -2, pk, pa, fi, nb: fiOf.get(pid) ?? -1 } });
    for (const e of ['i', 'o']) {
      if (runs[e].length) out.push({ type: 'Feature', geometry: { type: 'MultiLineString', coordinates: runs[e] }, properties: { ol: 1, e, k: -2, pk, pa, fi } });
    }
  };
  // the features again, in the same order as the pieces were indexed
  let pi = 0, fi = -1;
  for (const f of doc.features) {
    const p = f.properties;
    fi++;
    if (p.u === 1 || !(p.k >= 0)) continue;
    for (const poly of polysOf(f.geometry)) {
      if (!(poly[0]?.length > 3)) continue;
      const self = pieces[pi++];
      yield;
      // the pieces around this one, and how they relate to it: the lines are the same while these are
      const [w0, s0, e0, n0] = self.bb, pad = EPS[1] + 0.01;
      const padX = pad / Math.max(0.05, Math.cos((Math.max(Math.abs(s0), Math.abs(n0)) * Math.PI) / 180));
      const near = new Set();
      const gather = (w, e) => {
        for (let cx = Math.floor(w / CELL); cx <= Math.floor(e / CELL); cx++) {
          for (let cy = Math.floor((s0 - pad) / CELL); cy <= Math.floor((n0 + pad) / CELL); cy++) {
            for (const j of grid.get(cellKey(cx, cy)) || []) near.add(j);
          }
        }
      };
      gather(w0 - padX, e0 + padX);
      // a piece at the date line looks across it (what() wraps its points): the pieces just across count too
      const wrapE = e0 + padX > 180 ? e0 + padX - 360 : null, wrapW = w0 - padX < -180 ? w0 - padX + 360 : null;
      if (wrapE != null) gather(-180, wrapE);
      if (wrapW != null) gather(wrapW, 180);
      const sig = [];
      for (const j of near) {
        const o = pieces[j];
        if (o === self || o.bb[1] > n0 + pad || o.bb[3] < s0 - pad) continue;
        const across = (wrapE != null && o.bb[0] <= wrapE) || (wrapW != null && o.bb[2] >= wrapW);
        if (!across && (o.bb[0] > e0 + padX || o.bb[2] < w0 - padX)) continue;
        sig.push(idOf(o.poly) + (o.k === self.k ? 'x' : o.g === self.g && self.g != null ? 'i' : 'b'));
      }
      const key = sig.sort().join(',');
      outlineStats.pieces++;
      const known = memo.get(poly);
      if (known && known.sig === key) {
        outlineStats.reused++;
        emit(known.runs, p.k, known.pa, fi);
        continue;
      }
      // the piece's area at zoom 0, in square pixels (Mercator)
      let pa = 0;
      const r0 = poly[0];
      for (let i = 0; i < r0.length - 1; i++) {
        const x1 = (r0[i][0] + 180) / 360 * 512, y1 = mercY(r0[i][1]), x2 = (r0[i + 1][0] + 180) / 360 * 512, y2 = mercY(r0[i + 1][1]);
        pa += x1 * y2 - x2 * y1;
      }
      pa = Math.round(Math.abs(pa / 2) * 1000) / 1000;
      const runs = { b: new Map(), i: [], o: [] };   // (b: the id of the shape across -> its lines)
      const add = (c, line) => {
        if (c === 'x') return;
        if (c[0] !== 'b') { runs[c].push(line); return; }
        const pid = +c.slice(1);
        const l = runs.b.get(pid);
        if (l) l.push(line); else runs.b.set(pid, [line]);
      };
      for (let ri = 0; ri < poly.length; ri++) {
        const ring = poly[ri];
        // which side of the ring is inside the piece: the left for a counter-clockwise outer ring
        let sa = 0;
        for (let i = 0; i < ring.length - 1; i++) sa += ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1];
        const left = (ri === 0) === (sa > 0);
        const cls = [];
        for (let i = 0; i < ring.length - 1; i++) {
          if (i % 200 === 199) yield;
          const a = ring[i], b = ring[i + 1];
          const mxp = (a[0] + b[0]) / 2, myp = (a[1] + b[1]) / 2;
          const cos = Math.max(0.05, Math.cos((myp * Math.PI) / 180));
          const dx = (b[0] - a[0]) * cos, dy = b[1] - a[1];
          const len = Math.hypot(dx, dy);
          if (!len) { cls.push(i ? cls[i - 1] : 'x'); continue; }
          // the outward normal: to the right of the direction of travel when the inside is on the left
          const nx = (left ? dy : -dy) / len, ny = (left ? -dx : dx) / len;
          let c = null;
          for (const eps of EPS) {
            c = what(self, mxp + (nx * eps) / cos, myp + ny * eps);
            if (c) break;
          }
          cls.push(c || 'o');
        }
        // runs of edges of one class, as lines (a run through the ring's start is joined up)
        const n = cls.length;
        if (!n) continue;
        let start = 0;
        if (cls.every((c) => c === cls[0])) {
          add(cls[0], ring);
          continue;
        }
        while (cls[start] === cls[(start - 1 + n) % n]) start++;
        let cur = [ring[start]], cc = cls[start];
        for (let s = 0; s < n; s++) {
          const i = (start + s) % n;
          if (cls[i] !== cc) {
            if (cur.length > 1) add(cc, cur);
            cur = [ring[i]]; cc = cls[i];
          }
          cur.push(ring[i + 1]);
        }
        if (cur.length > 1) add(cc, cur);
      }
      memo.set(poly, { sig: key, runs, pa });
      emit(runs, p.k, pa, fi);
    }
  }
  return out;
}
