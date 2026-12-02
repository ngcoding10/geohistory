// Geometry for showing one state advancing into another's land (js/map.js): slices of a shape across a
// direction (the land is taken slice by slice, from the taker's side), and arrows. All work is done in a flat
// Mercator plane in degrees (x = longitude, y = Mercator latitude), which is what the map shows.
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

/** How far along `u` a shape reaches: {lo, hi} of x * u[0] + mercY * u[1] over its outer rings. */
export function extent(geom, u) {
  let lo = Infinity, hi = -Infinity;
  for (const poly of polysOf(geom)) for (const p of poly[0]) {
    const s = p[0] * u[0] + mercY(p[1]) * u[1];
    if (s < lo) lo = s;
    if (s > hi) hi = s;
  }
  return { lo, hi };
}

// one ring cut by the half-plane  sign * (s - at) >= 0  (Sutherland-Hodgman; s = the position along u)
function cutRing(ring, u, at, sign) {
  const out = [];
  const n = ring.length - 1;
  if (n < 3) return null;
  const sOf = (p) => sign * (p[0] * u[0] + mercY(p[1]) * u[1] - at);
  let a = ring[n - 1], sa = sOf(a);
  for (let i = 0; i < n; i++) {
    const b = ring[i], sb = sOf(b);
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

/** A shape cut into `n` slices across `u`, nearest first: [{g: geometry, f: where the slice starts, 0..1}]. */
export function slices(geom, u, n) {
  const { lo, hi } = extent(geom, u);
  const out = [];
  if (!(hi > lo)) return out;
  const pad = (hi - lo) * 0.001;
  for (let i = 0; i < n; i++) {
    const g = slice(geom, u, lo + ((hi - lo) * i) / n - (i ? pad : 1), lo + ((hi - lo) * (i + 1)) / n + (i === n - 1 ? 1 : 0));
    if (g) out.push({ g, f: i / n });
  }
  return out;
}

/** The first `frac` of a shape along `u` (the edge of it nearest the side `u` comes from): {g: its geometry,
 *  front: the line it was cut along, a MultiLineString geometry or null}, or null when there is nothing. */
export function bite(geom, u, frac) {
  const { lo, hi } = extent(geom, u);
  if (!(hi > lo) || frac <= 0) return null;
  const at = lo + (hi - lo) * Math.min(1, frac);
  const g = slice(geom, u, lo - 1, at);
  if (!g) return null;
  // the cut: the edges of the piece that run along the cutting line
  const eps = (hi - lo) * 1e-6 + 1e-9, lines = [];
  const on = (p) => Math.abs(p[0] * u[0] + mercY(p[1]) * u[1] - at) < eps;
  for (const poly of g.coordinates) for (const ring of poly) {
    for (let i = 0; i < ring.length - 1; i++) if (on(ring[i]) && on(ring[i + 1])) lines.push([ring[i], ring[i + 1]]);
  }
  return { g, front: lines.length ? { type: 'MultiLineString', coordinates: lines } : null };
}

/** An arrow from p0 to p1 ([lon, lat]) as a Polygon geometry: a shaft that widens a little into a broad head. */
export function arrow(p0, p1) {
  const x0 = p0[0], y0 = mercY(p0[1]), x1 = p1[0], y1 = mercY(p1[1]);
  const len = Math.hypot(x1 - x0, y1 - y0);
  if (!(len > 0)) return null;
  const ux = (x1 - x0) / len, uy = (y1 - y0) / len, nx = -uy, ny = ux;
  const w = Math.max(0.16, Math.min(1.1, len * 0.065));          // half the shaft's width at the head
  const hl = Math.min(len * 0.45, w * 4.2), hw = w * 2.5;        // the head: length and half width
  const at = (t, off) => [x0 + ux * t + nx * off, unmercY(y0 + uy * t + ny * off)];
  const ring = [at(0, w * 0.45), at(len - hl, w), at(len - hl, hw), at(len, 0), at(len - hl, -hw), at(len - hl, -w), at(0, -w * 0.45)];
  ring.push(ring[0]);
  return { type: 'Polygon', coordinates: [ring] };
}
