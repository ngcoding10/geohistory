// Geometry for showing one state advancing into another's land (js/map.js): the land taken cut into thin slices
// across the direction of advance (taken slice by slice from the taker's side), the cut between each slice and the
// next (the moving front, drawn as a border line), the piece's own outline cut into the same bands and sorted into
// the edges towards the taker (they disappear as the taker advances) and the rest, and arrows of several lengths
// (one is shown at a time, growing with the front). All of it is computed once per change, so the animation itself
// only switches feature states. Work is done in a flat Mercator plane in degrees (x = longitude, y = Mercator
// latitude), which is what the map shows.
import { runSync } from './steps.js';

const R2D = 180 / Math.PI;
export const mercY = (lat) => R2D * Math.log(Math.tan(Math.PI / 4 + (Math.max(-84, Math.min(84, lat)) * Math.PI) / 360));
export const unmercY = (y) => 2 * R2D * Math.atan(Math.exp(y / R2D)) - 90;

const polysOf = (g) => (g?.type === 'Polygon' ? [g.coordinates] : g?.type === 'MultiPolygon' ? g.coordinates : []);

/** The unit direction from a to b ([lon, lat]) in the Mercator plane, and their distance there: {u: [x, y], len}. */
export function direction(a, b) {
  const dx = b[0] - a[0], dy = mercY(b[1]) - mercY(a[1]);
  const len = Math.hypot(dx, dy);
  return { u: len ? [dx / len, dy / len] : [1, 0], len };
}

const sOf = (p, u) => p[0] * u[0] + mercY(p[1]) * u[1];

/** How far along `u` a shape reaches: {lo, hi} over its outer rings. */
export function extent(geom, u) {
  let lo = Infinity, hi = -Infinity;
  for (const poly of polysOf(geom)) for (const p of poly[0]) {
    const s = sOf(p, u);
    if (s < lo) lo = s;
    if (s > hi) hi = s;
  }
  return { lo, hi };
}

// one ring cut by the half-plane  sign * (s - at) >= 0  (Sutherland-Hodgman). The point where an edge crosses the
// line is found in the Mercator plane and placed by the same fraction along the edge in longitude and latitude, as
// cutEdges() does, so the slices, their outlines and the fronts meet exactly.
function cutRing(ring, u, at, sign) {
  const out = [];
  const n = ring.length - 1;
  if (n < 3) return null;
  const f = (p) => sign * (sOf(p, u) - at);
  let a = ring[n - 1], sa = f(a);
  for (let i = 0; i < n; i++) {
    const b = ring[i], sb = f(b);
    if (sb >= 0) {
      if (sa < 0) { const t = sa / (sa - sb); out.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]); }
      out.push(b);
    } else if (sa >= 0) { const t = sa / (sa - sb); out.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]); }
    a = b; sa = sb;
  }
  if (out.length < 3) return null;
  out.push(out[0]);
  return out;
}

/** The part of a shape between the positions s0 and s1 along `u`: a MultiPolygon geometry, or null if empty. */
export function slice(geom, u, s0, s1) {
  const polys = [];
  for (const poly of polysOf(geom)) {
    const rings = [];
    for (let r = 0; r < poly.length; r++) {
      let ring = cutRing(poly[r], u, s0, 1);
      if (ring) ring = cutRing(ring, u, s1, -1);
      if (ring) rings.push(ring); else if (r === 0) break;   // no outer ring here: its holes go too
    }
    if (rings.length) polys.push(rings);
  }
  return polys.length ? { type: 'MultiPolygon', coordinates: polys } : null;
}

/** A fast point-in-shape test for a (Multi)Polygon: its edges sorted into horizontal bands. (lon, lat) -> boolean. */
export function areaIndex(geom) {
  const parts = [];
  for (const poly of polysOf(geom)) {
    let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity, ne = 0;
    for (const r of poly) { ne += r.length - 1; for (const p of r) { if (p[0] < w) w = p[0]; if (p[0] > e) e = p[0]; if (p[1] < s) s = p[1]; if (p[1] > n) n = p[1]; } }
    if (!(ne > 2)) continue;
    const nb = Math.max(1, Math.min(512, Math.ceil(ne / 10)));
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
    parts.push({ bb: [w, s, e, n], bands, bh, nb, ex });
  }
  return (x, y) => {
    for (const pc of parts) {
      const [w, s, e, n] = pc.bb;
      if (x < w || x > e || y < s || y > n) continue;
      const band = pc.bands[Math.max(0, Math.min(pc.nb - 1, Math.floor((y - s) / pc.bh)))];
      const ex = pc.ex;
      let c = false;
      for (const j of band) {
        const x1 = ex[j * 4], y1 = ex[j * 4 + 1], x2 = ex[j * 4 + 2], y2 = ex[j * 4 + 3];
        if ((y1 > y) !== (y2 > y) && x < x1 + ((y - y1) * (x2 - x1)) / (y2 - y1)) c = !c;
      }
      if (c) return true;
    }
    return false;
  };
}

const EPS = [0.03, 0.1];   // degrees: how far outside an edge to look for the taker (again further if not found)

/** Everything the map draws while `geom` is taken from the side `u` comes from, in `n` bands nearest first:
 *  { lo, hi,
 *    slices: [geometry | null]            the land of each band,
 *    fronts: [geometry | null]            the cut between band j and band j + 1 (n - 1 of them),
 *    take:   [geometry | null]            the piece's outline in band j where the taker lies beyond it,
 *    keep:   [geometry | null] }          the rest of its outline in band j (other states, the sea).
 *  `inside`: (lon, lat) -> boolean on the piece itself; `taker`: (lon, lat) -> boolean on the taker's land after
 *  the change (which includes the piece). */
export const sweepParts = (geom, u, n, inside, taker) => runSync(sweepSteps(geom, u, n, inside, taker));

/** sweepParts as a generator that yields now and then (js/steps.js), for working a change out in slices. */
export function* sweepSteps(geom, u, n, inside, taker) {
  const { lo, hi } = extent(geom, u);
  const out = { lo, hi, slices: [], fronts: [], take: [], keep: [] };
  if (!(hi > lo)) return out;
  const d = (hi - lo) / n;
  const at = (j) => lo + d * j;            // the start of band j
  for (let j = 0; j < n; j++) {
    out.slices.push(slice(geom, u, j ? at(j) : lo - 1, j < n - 1 ? at(j + 1) : hi + 1));
    if (j % 4 === 3) yield;
  }
  yield;
  // the fronts: the edges of each slice that lie on its far cut and inside the piece (Sutherland-Hodgman joins the
  // parts of a concave piece with zero-width bridges along the cut; those lie outside it and are left out)
  for (let j = 0; j < n - 1; j++) {
    const g = out.slices[j], cut = at(j + 1), eps = (hi - lo) * 1e-7 + 1e-10, segs = [];
    if (g) {
      for (const poly of g.coordinates) for (const ring of poly) {
        for (let i = 0; i < ring.length - 1; i++) {
          const a = ring[i], b = ring[i + 1];
          if (Math.abs(sOf(a, u) - cut) > eps || Math.abs(sOf(b, u) - cut) > eps) continue;
          if (a[0] === b[0] && a[1] === b[1]) continue;
          if (inside((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)) segs.push([a, b]);
        }
      }
    }
    out.fronts.push(segs.length ? { type: 'MultiLineString', coordinates: joinSegs(segs) } : null);
  }
  // the outline, cut into the bands and sorted by what lies beyond each edge
  const take = Array.from({ length: n }, () => []), keep = Array.from({ length: n }, () => []);
  const band = (s) => Math.max(0, Math.min(n - 1, Math.floor((s - lo) / d)));
  for (const poly of polysOf(geom)) {
    yield;
    poly.forEach((ring, ri) => {
      let sa = 0;
      for (let i = 0; i < ring.length - 1; i++) sa += ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1];
      const left = (ri === 0) === (sa > 0);
      let cur = null, cj = -1, cc = null;
      const flush = () => { if (cur && cur.length > 1) (cc ? take : keep)[cj].push(cur); cur = null; };
      for (let i = 0; i < ring.length - 1; i++) {
        const a = ring[i], b = ring[i + 1];
        // what lies beyond this edge: a point a little outside its middle
        const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
        const cos = Math.max(0.05, Math.cos((my * Math.PI) / 180));
        const dx = (b[0] - a[0]) * cos, dy = b[1] - a[1], len = Math.hypot(dx, dy);
        let isTaker = false;
        if (len) {
          const nx = (left ? dy : -dy) / len, ny = (left ? -dx : dx) / len;
          for (const e of EPS) { if (taker(mx + (nx * e) / cos, my + ny * e) && !inside(mx + (nx * e) / cos, my + ny * e)) { isTaker = true; break; } }
        }
        // the edge, cut where it crosses from one band into the next
        const sa2 = sOf(a, u), sb2 = sOf(b, u);
        const ja = band(sa2), jb = band(sb2);
        const pts = [[a, ja]];
        if (ja !== jb) {
          const step = jb > ja ? 1 : -1;
          for (let j = ja; j !== jb; j += step) {
            const cut = at(step > 0 ? j + 1 : j);
            const t = (sa2 - cut) / (sa2 - sb2);
            pts.push([[a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], j + step]);
          }
        }
        pts.push([b, jb]);
        for (let k = 0; k < pts.length - 1; k++) {
          const [p, j0] = pts[k], [q] = pts[k + 1];
          const j = k === 0 ? j0 : pts[k][1];
          if (!cur || cj !== j || cc !== isTaker) { flush(); cur = [p]; cj = j; cc = isTaker; }
          cur.push(q);
        }
      }
      flush();
    });
  }
  const ml = (lines) => (lines.length ? { type: 'MultiLineString', coordinates: lines } : null);
  out.take = take.map(ml);
  out.keep = keep.map(ml);
  return out;
}

// segments [[a, b], ...] joined into polylines where they meet end to start
function joinSegs(segs) {
  const lines = [];
  for (const [a, b] of segs) {
    const last = lines[lines.length - 1];
    if (last) { const e = last[last.length - 1]; if (e[0] === a[0] && e[1] === a[1]) { last.push(b); continue; } }
    lines.push([a, b]);
  }
  return lines;
}

/** An arrow from p0 to p1 ([lon, lat]) as a Polygon geometry: a shaft that widens a little into a broad head.
 *  `w`: half the shaft's width at the head (Mercator degrees); by default from the arrow's length. */
export function arrow(p0, p1, w = null) {
  const x0 = p0[0], y0 = mercY(p0[1]), x1 = p1[0], y1 = mercY(p1[1]);
  const len = Math.hypot(x1 - x0, y1 - y0);
  if (!(len > 0)) return null;
  const ux = (x1 - x0) / len, uy = (y1 - y0) / len, nx = -uy, ny = ux;
  w ??= Math.max(0.16, Math.min(1.1, len * 0.065));
  const hl = Math.min(len * 0.55, w * 4.2), hw = w * 2.5;        // the head: length and half width
  const at = (t, off) => [x0 + ux * t + nx * off, unmercY(y0 + uy * t + ny * off)];
  const ring = [at(0, w * 0.45), at(len - hl, w), at(len - hl, hw), at(len, 0), at(len - hl, -hw), at(len - hl, -w), at(0, -w * 0.45)];
  ring.push(ring[0]);
  return { type: 'Polygon', coordinates: [ring] };
}
