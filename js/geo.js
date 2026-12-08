// Point-in-polygon for GeoJSON (Multi)Polygons, with a bounding-box check first.

function inRing(x, y, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const xi = ring[i][0], yi = ring[i][1], xj = ring[j][0], yj = ring[j][1];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi || 1e-12) + xi) inside = !inside;
  }
  return inside;
}

// A ring of many points is tested by the edges in its band of latitude only: its height is cut into bands, each edge
// listed in every band it reaches (worked out on the ring's first test; the shapes are kept and never changed). The
// count of crossings is the same as over all the edges: an edge that crosses the point's latitude is in its band.
const bandsOf = new WeakMap();
function bandIndex(ring) {
  const n = ring.length;
  let s = Infinity, t = -Infinity;
  for (let i = 0; i < n; i++) { const y = ring[i][1]; if (y < s) s = y; if (y > t) t = y; }
  const B = Math.max(1, Math.min(512, n >> 3)), h = (t - s) / B || 1;
  const bands = Array.from({ length: B }, () => []);
  for (let i = 0, j = n - 1; i < n; j = i++) {
    let y0 = ring[i][1], y1 = ring[j][1];
    if (y0 > y1) { const q = y0; y0 = y1; y1 = q; }
    const b1 = Math.min(B - 1, Math.floor((y1 - s) / h));
    for (let b = Math.min(B - 1, Math.floor((y0 - s) / h)); b <= b1; b++) bands[b].push(i);
  }
  return { s, t, h, B, bands };
}
function inRingFast(x, y, ring) {
  const n = ring.length;
  if (n < 64) return inRing(x, y, ring);
  let ix = bandsOf.get(ring);
  if (!ix) bandsOf.set(ring, (ix = bandIndex(ring)));
  if (!(y >= ix.s && y < ix.t)) return false;   // (a crossing edge reaches above the point: below the top)
  const L = ix.bands[Math.min(ix.B - 1, Math.floor((y - ix.s) / ix.h))];
  let inside = false;
  for (let k = 0; k < L.length; k++) {
    const i = L[k], j = i === 0 ? n - 1 : i - 1;
    const xi = ring[i][0], yi = ring[i][1], xj = ring[j][0], yj = ring[j][1];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi || 1e-12) + xi) inside = !inside;
  }
  return inside;
}

function polysOf(g) {
  if (!g) return [];
  return g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : [];
}

// Shapes are shared by the maps of many years (js/data.js keeps them) and never changed: the box and the tester
// of a single shape are worked out once (a map of 1985 and later was prepared over and over while playing, and
// these were a sixth of that work). Callers must not change the boxes they get.
const boxes = new WeakMap(), tests = new WeakMap();
// the box of a ring (outer ring: the box of the polygon)
function ringBox(r) {
  let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity;
  for (let i = 0; i < r.length; i++) {
    const x = r[i][0], y = r[i][1];
    if (x < w) w = x; if (x > e) e = x; if (y < s) s = y; if (y > n) n = y;
  }
  return [w, s, e, n];
}

/** Build a tester for a list of GeoJSON geometries: (lon, lat) => boolean. */
export function makeAreaTest(geoms) {
  const one = geoms.length === 1 && geoms[0] && typeof geoms[0] === 'object' ? geoms[0] : null;
  if (one && tests.has(one)) return tests.get(one);
  const polys = [];
  for (const g of geoms) for (const p of polysOf(g)) polys.push({ p, bb: ringBox(p[0]) });
  const test = (x, y) => {
    for (const { p, bb } of polys) {
      if (x < bb[0] || x > bb[2] || y < bb[1] || y > bb[3]) continue;
      if (!inRingFast(x, y, p[0])) continue;
      let hole = false;
      for (let i = 1; i < p.length && !hole; i++) hole = inRingFast(x, y, p[i]);
      if (!hole) return true;
    }
    return false;
  };
  if (one) tests.set(one, test);
  return test;
}

function geomBox(g) {
  let b = boxes.get(g);
  if (b === undefined) {
    let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity;
    for (const p of polysOf(g)) {
      const [pw, ps, pe, pn] = ringBox(p[0]);
      if (pw < w) w = pw; if (pe > e) e = pe; if (ps < s) s = ps; if (pn > n) n = pn;
    }
    b = w === Infinity ? null : [w, s, e, n];
    boxes.set(g, b);
  }
  return b;
}

export function bboxOf(geoms) {
  if (geoms.length === 1 && geoms[0] && typeof geoms[0] === 'object') return geomBox(geoms[0]);
  let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity;
  for (const g of geoms) {
    if (!g || typeof g !== 'object') continue;
    const b = geomBox(g);
    if (!b) continue;
    if (b[0] < w) w = b[0]; if (b[2] > e) e = b[2]; if (b[1] < s) s = b[1]; if (b[3] > n) n = b[3];
  }
  return w === Infinity ? null : [w, s, e, n];
}
