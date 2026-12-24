"""Today's map at the recognised border (tools/curated/modern_fix.json).

Natural Earth's countries at 1:50m, from which tools/build_borders.py makes data/base/modern.json (the outlines of
today's countries, and the 'today' of a state, a place and an event), draw the line of control: Crimea inside
Russia, the Golan Heights inside Israel. The yearly maps keep Ukraine's and Syria's recognised borders and hatch
the occupation (tools/dated_units.py, tools/curated/occupations.json), so today's map is redrawn the same way:
  - a 'move' rule takes the pieces of a country inside a box to another, joined to its outline along the border they
    share (Crimea to Ukraine, at the Perekop isthmus, the Chonhar peninsula and the Arabat Spit);
  - a 'cut' rule cuts a country along a line and gives the part beyond it to another, whose border there becomes
    the line (the Golan Heights to Syria, along the western edge of Natural Earth's disputed area, simplified).
The patched file lists the rules it has had ('fixed'), so a rule is applied once. An 'area' rule does not redraw
the map: it names a territory that Natural Earth leaves out at 1:50m (Gibraltar, Ceuta, Melilla), so that an event
there, which the nearest country placed in its neighbour, has its own country today.

The borders of the 1:50m map are coarse besides: Basel lies in its France, El Paso in its Mexico. The points near a
border where our events stand, and the country each is in, are listed in tools/curated/modern_towns.json; an event
within REACH of a listed point takes the country of the nearest one, if the coarse map gave it the one listed there.
A row without that second country is the point of a sea (the English Channel): an event there is in no country.
The map leaves out small islands as well (Orkney, the Azores, Patmos), where an event had no country, or that of the
nearest coast: the same file lists them by boxes, and a point takes the country of its box; one outside the boxes that
the coarse map gave no country takes that of the land within SHORE.

apply(fc) redraws a FeatureCollection in place (tools/build_borders.py calls it before it writes the file).
today(mc, lon, lat) is the modern country of an event that Natural Earth's own map gave 'mc', as the redrawn map
has it (tools/build_events.py; tools/event_patch.py for the data as built).

Usage: python3 tools/modern_patch.py [--check]   (patches data/base/modern.json; --check: report, write nothing)
Afterwards: tools/event_patch.py (the 'today' of the events there), tools/build_pages.cjs, tools/build_version.py.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, TOOLS, read_json, write_json  # noqa: E402
from geo import PolyIndex  # noqa: E402

MODERN = os.path.join(DATA, 'base', 'modern.json')


_rules = None


def rules():
    global _rules
    if _rules is None:
        _rules = read_json(os.path.join(TOOLS, 'curated', 'modern_fix.json'))['rules']
    return _rules


def polys(f):
    g = f['geometry']
    return [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']


def set_polys(f, ps):
    f['geometry'] = {'type': 'Polygon', 'coordinates': ps[0]} if len(ps) == 1 else {'type': 'MultiPolygon', 'coordinates': ps}


def feature(fc, iso):
    fs = [f for f in fc['features'] if f['properties']['iso'] == iso]
    if len(fs) != 1:
        raise SystemExit(f'modern_patch: {len(fs)} features for {iso} in the modern map')
    return fs[0]


def in_ring(x, y, r):
    c = False
    j = len(r) - 1
    for i in range(len(r)):
        if (r[i][1] > y) != (r[j][1] > y) and x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]:
            c = not c
        j = i
    return c


def in_feature(f, x, y):
    return any(in_ring(x, y, p[0]) and not any(in_ring(x, y, h) for h in p[1:]) for p in polys(f))


def crossing(a, b, c, d):
    """Where the segments a-b and c-d cross: (t along a-b, u along c-d, point), or None."""
    rx, ry, sx, sy = b[0] - a[0], b[1] - a[1], d[0] - c[0], d[1] - c[1]
    den = rx * sy - ry * sx
    if abs(den) < 1e-12:
        return None
    t = ((c[0] - a[0]) * sy - (c[1] - a[1]) * sx) / den
    u = ((c[0] - a[0]) * ry - (c[1] - a[1]) * rx) / den
    if 0 <= t <= 1 and 0 <= u <= 1:
        return t, u, [a[0] + t * rx, a[1] + t * ry]
    return None


def self_crossings(ring):
    """Pairs of edges (i, j) of a closed ring that cross (edges that share a corner do not count)."""
    v = ring[:-1]
    n = len(v)
    out = []
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            x = crossing(v[i], v[(i + 1) % n], v[j], v[(j + 1) % n])
            if x and 0 < x[0] < 1 and 0 < x[1] < 1:
                out.append((i, j, x[2]))
    return out


def untangle(ring):
    """Take out the small loops where a ring crosses itself (two outlines that overlapped a little where they were
    joined), keeping the larger side of each crossing."""
    for _ in range(50):
        xs = self_crossings(ring)
        if not xs:
            return ring
        i, j, p = xs[0]
        v = ring[:-1]
        n = len(v)
        p = [round(p[0], 2), round(p[1], 2)]
        if j - i <= n - (j - i):
            v = v[:i + 1] + [p] + v[j + 1:]
        else:
            v = [p] + v[i + 1:j + 1]
        ring = v + [v[0]]
    raise SystemExit('modern_patch: a joined outline still crosses itself')


def join(t_ring, m_ring):
    """One ring from two that share a run of corners (in opposite order, as two neighbours' outlines do): the
    longest such run is the border between them, and goes."""
    t, m = t_ring[:-1], m_ring[:-1]
    n, k = len(t), len(m)
    at = {}
    for j, p in enumerate(m):
        at.setdefault(tuple(p), j)
    best = None
    for i, p in enumerate(t):
        j = at.get(tuple(p))
        if j is None:
            continue
        run = 1
        while run < min(n, k) and t[(i + run) % n] == m[(j - run) % k]:
            run += 1
        if run >= 2 and (best is None or run > best[2]):
            best = (i, j, run)
    if not best:
        return None
    i, j, run = best
    a, b = i, (i + run - 1) % n            # the shared run is t[a..b] = m[j], m[j-1], ..., m[c]
    c = (j - run + 1) % k
    ring = [t[(b + s) % n] for s in range((a - b) % n + 1)]          # t from b round to a
    ring += [m[(j + s) % k] for s in range(1, (c - j) % k)]           # m from j+1 round to c-1
    ring.append(ring[0])
    return untangle(ring)


def move(fc, r):
    src, dst = feature(fc, r['from']), feature(fc, r['to'])
    b = r['box']
    inside = lambda p: all(b[0] <= x <= b[2] and b[1] <= y <= b[3] for x, y in p[0])  # noqa: E731
    moving = [p for p in polys(src) if inside(p)]
    if not moving:
        raise SystemExit(f'modern_patch: {r["name"]}: no piece of {r["from"]} inside {b}')
    set_polys(src, [p for p in polys(src) if not inside(p)])
    ds = polys(dst)
    for m in moving:
        for k, d in enumerate(ds):
            ring = join(d[0], m[0])
            if ring:
                ds[k] = [ring] + d[1:] + m[1:]
                break
        else:
            ds.append(m)
    set_polys(dst, ds)
    return [dst]


def cut(fc, r):
    src, dst = feature(fc, r['from']), feature(fc, r['to'])
    line = [list(p) for p in r['line']]
    on = lambda p, q: abs(p[0] - q[0]) < 1e-9 and abs(p[1] - q[1]) < 1e-9  # noqa: E731
    ps = polys(src)
    for k, p in enumerate(ps):
        v = p[0][:-1]
        n = len(v)
        # the line's ends lie on the outline: the edges they are on
        ends = []
        for end in (line[0], line[-1]):
            hit = [i for i in range(n) if abs(dist(end, v[i], v[(i + 1) % n])) < 0.006]
            ends.append(hit[0] if len(hit) == 1 else None)
        if None not in ends:
            break
    else:
        raise SystemExit(f'modern_patch: {r["name"]}: the line does not end on the outline of {r["from"]}')
    i1, i2 = ends
    piece_a = [v[(i2 + 1 + s) % n] for s in range((i1 - i2) % n)] + line              # v[i2+1] .. v[i1], then the line
    piece_b = [v[(i1 + 1 + s) % n] for s in range((i2 - i1) % n)] + line[::-1]        # v[i1+1] .. v[i2], the line back
    keep, give = (piece_a, piece_b) if in_ring(*r['keep'], piece_a + [piece_a[0]]) else (piece_b, piece_a)
    if not in_ring(*r['keep'], keep + [keep[0]]):
        raise SystemExit(f'modern_patch: {r["name"]}: neither part of {r["from"]} holds {r["keep"]}')
    ps[k] = [keep + [keep[0]]] + p[1:]
    set_polys(src, ps)
    # the country across: its border between the two corners becomes the line
    give_ring = give + [give[0]]
    a, b = r['between']
    for k2, q in enumerate(polys(dst)):
        w = q[0][:-1]
        ia = [i for i, x in enumerate(w) if on(x, a)]
        ib = [i for i, x in enumerate(w) if on(x, b)]
        if len(ia) == 1 and len(ib) == 1:
            break
    else:
        raise SystemExit(f'modern_patch: {r["name"]}: {a} and {b} are not corners of {r["to"]}')
    ia, ib, m = ia[0], ib[0], len(w)
    old = [w[(ia + 1 + s) % m] for s in range((ib - ia - 1) % m)]
    for x in old:      # the corners that go must lie on the part given (the line of control)
        if not in_ring(*x, give_ring) and min(abs(dist(x, give[i], give[(i + 1) % len(give)])) for i in range(len(give))) > 0.06:
            raise SystemExit(f'modern_patch: {r["name"]}: {x} of {r["to"]} is not on the line of control')
    path = line[::-1] if math.dist(line[-1], a) < math.dist(line[0], a) else line
    new = [w[(ib + s) % m] for s in range((ia - ib) % m + 1)] + path + [list(x) for x in r.get('after', [])]
    qs = polys(dst)
    qs[k2] = [untangle(new + [new[0]])] + q[1:]
    set_polys(dst, qs)
    return [src, dst]


def dist(p, a, b):
    """Distance in degrees (of latitude) from p to the segment a-b."""
    kx = math.cos(math.radians(p[1]))
    dx, dy = (b[0] - a[0]) * kx, b[1] - a[1]
    px, py = (p[0] - a[0]) * kx, p[1] - a[1]
    dd = dx * dx + dy * dy
    t = 0.0 if dd == 0 else max(0.0, min(1.0, (px * dx + py * dy) / dd))
    return math.hypot(px - t * dx, py - t * dy)


def bbox(f):
    xs = [x for p in polys(f) for r in p for x, _ in r]
    ys = [y for p in polys(f) for r in p for _, y in r]
    return [math.floor(min(xs) * 10) / 10, math.floor(min(ys) * 10) / 10, math.ceil(max(xs) * 10) / 10, math.ceil(max(ys) * 10) / 10]


def apply(fc):
    """Redraw the FeatureCollection fc in place by the rules it has not had yet; the names of those applied."""
    done = []
    for r in rules():
        if r['kind'] == 'area' or r['name'] in fc.get('fixed', []):
            continue
        before = {iso: feature(fc, iso)['properties']['bb'] for iso in (r['from'], r['to'])}
        changed = move(fc, r) if r['kind'] == 'move' else cut(fc, r)
        for f in changed:
            bb = bbox(f)
            old = before[f['properties']['iso']]
            # a country that grows takes in the new land; one that is cut keeps no more than its outline now
            f['properties']['bb'] = ([min(old[0], bb[0]), min(old[1], bb[1]), max(old[2], bb[2]), max(old[3], bb[3])]
                                     if f['properties']['iso'] == r['to'] else
                                     [max(old[0], bb[0]), max(old[1], bb[1]), min(old[2], bb[2]), min(old[3], bb[3])])
        for f in changed:
            for p in polys(f):
                if self_crossings(p[0]):
                    raise SystemExit(f'modern_patch: {r["name"]}: the outline of {f["properties"]["iso"]} crosses itself')
        fc['fixed'] = fc.get('fixed', []) + [r['name']]
        done.append(r['name'])
    return done


_fc = None
REACH = 0.005                       # degrees: about 500 metres, so that a town's other points find the listed one
SHORE = 0.1                         # degrees: about 11 km, for a point off the coast or on an islet
_towns = _boxes = _land = None


def boxed(lon, lat):
    """The country of the small island a point stands on (the boxes of tools/curated/modern_towns.json), or None."""
    global _boxes
    if _boxes is None:
        _boxes = {}                 # by the cells of a degree they reach into
        for b in read_json(os.path.join(TOOLS, 'curated', 'modern_towns.json'))['islands']:
            for i in range(math.floor(b[0]), math.floor(b[2]) + 1):
                for j in range(math.floor(b[1]), math.floor(b[3]) + 1):
                    _boxes.setdefault((i, j), []).append(b)
    for b in _boxes.get((math.floor(lon), math.floor(lat)), ()):
        if b[0] <= lon <= b[2] and b[1] <= lat <= b[3]:
            return b[4]
    return None


def island(lon, lat):
    """The country of a point that the coarse map gave none: that of the small island it stands on, else of the land
    within SHORE; None at sea."""
    global _land
    if boxed(lon, lat):
        return boxed(lon, lat)
    if _land is None:
        _land = PolyIndex([(f['properties']['iso'], f['geometry']) for f in read_json(MODERN)['features']])
    return _land.nearest(lon, lat, SHORE)


def towns():
    """The points of tools/curated/modern_towns.json by the cells of a hundredth of a degree they reach into."""
    global _towns
    if _towns is None:
        _towns = {}
        for p in read_json(os.path.join(TOOLS, 'curated', 'modern_towns.json'))['points']:
            for i in range(math.floor((p[0] - REACH) * 100), math.floor((p[0] + REACH) * 100) + 1):
                for j in range(math.floor((p[1] - REACH) * 100), math.floor((p[1] + REACH) * 100) + 1):
                    _towns.setdefault((i, j), []).append(p)
    return _towns


def near_border(mc, lon, lat):
    """The country of a point near a border that the coarse map gave mc: that of the nearest listed point (None at the
    point of a sea, whose row names no country)."""
    best = None
    for p in towns().get((math.floor(lon * 100), math.floor(lat * 100)), ()):
        d = math.hypot((lon - p[0]) * math.cos(math.radians(lat)), lat - p[1])
        if d <= REACH and (best is None or d < best[0]):
            best = d, p
    return best[1][3] if best and best[1][2] == mc else mc


def today(mc, lon, lat):
    """The modern country of a point that Natural Earth's own map gave mc, on the redrawn map (data/base/modern.json):
    within a rule's box, a point of 'from' that the redrawn map has in 'to', or nearer to 'to' than to what is left of
    'from' (a point off the coast, within 0.8 degrees as tools/build_events.py looks), is in 'to'; within the box of
    an 'area' rule, a point of 'from' is in 'to'. Else the towns near a border (near_border). A point without a
    country may be on an island the map leaves out (island), and one on such an island may have been given the country
    of the nearest coast (Bornholm that of Sweden, Mayotte that of the Comoros): its box says better (boxed)."""
    global _fc
    if lon is None:
        return mc
    if not mc:
        mc = island(lon, lat)
        return near_border(mc, lon, lat) if mc else None
    mc = boxed(lon, lat) or mc
    for r in rules():
        b = r['box']
        if mc != r['from'] or not (b[0] <= lon <= b[2] and b[1] <= lat <= b[3]):
            continue
        if r['kind'] == 'area':
            return r['to']
        if _fc is None:
            _fc = read_json(MODERN)
            missing = [x['name'] for x in rules() if x['kind'] != 'area' and x['name'] not in _fc.get('fixed', [])]
            if missing:
                raise SystemExit(f'modern_patch: data/base/modern.json has not had {", ".join(missing)}: run tools/modern_patch.py')
        src, dst = feature(_fc, r['from']), feature(_fc, r['to'])
        if in_feature(src, lon, lat):
            continue
        if in_feature(dst, lon, lat):
            return r['to']

        def d(f):
            return min(dist((lon, lat), q[i], q[i + 1]) for p in polys(f) for q in p for i in range(len(q) - 1))
        dd = d(dst)
        if dd <= 0.8 and dd < d(src):
            return r['to']
    return near_border(mc, lon, lat)


def main(check=False):
    fc = read_json(MODERN)
    done = apply(fc)
    if not done:
        print('modern_patch: every rule is already in data/base/modern.json')
        return
    for name in done:
        print(f'modern_patch: {name}')
    for r in rules():
        if r['name'] in done:
            for iso in (r['from'], r['to']):
                f = feature(fc, iso)
                print(f'  {iso}: {sum(len(q) for p in polys(f) for q in p)} corners in {len(polys(f))} parts, bb {f["properties"]["bb"]}')
    if not check:
        s = write_json(MODERN, fc)
        print(f'data/base/modern.json: {s // 1024} KB')


if __name__ == '__main__':
    main(check='--check' in sys.argv[1:])
