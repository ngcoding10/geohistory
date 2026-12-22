"""Step 2c: the yearly border maps of 1886 to 2019 (data/dated/), as of 1 July of each year.

Who held which land, and from which day, is the table of tools/dated_units.py, written for GeoHistory. The outlines
come from sources that allow any use, commercial too:
  - Natural Earth's provinces and countries at 1:10m (public domain): coasts, today's borders, and every historical
    border that follows a province;
  - Cliopatria (CC BY 4.0): the borders that no longer exist (the German, Austro-Hungarian, Russian and Ottoman
    empires, Poland of 1921, the Boer states, the steps of the scramble for Africa).
A few lines of 1938 to 1941 are OpenHistoricalMap's (CC0, tools/curated/ohm_borders.json).
The land is cut once into regions; a state's outline is the union of its regions on that day, so neighbours share
one edge. Each distinct outline is stored once (data/dated/shapes-N.json) and a year is a short list of them.

A line taken from Cliopatria is some kilometres from the true one (measured against today's borders: 4 km in the
middle, 12 km at worst nine times in ten); pieces thinner than that along another border are given to the
neighbour they belong to, not drawn.

Needs shapely 2.1 or later (pip install shapely). Writes data/dated/index.json, shapes-N.json, years/<year>.json and
tools/curated/dated_parts.json (the outlines tools/build_occupations.py and tools/modern_patch.py use), and adds to
data/powers.json. Afterwards: tools/build_dated_fill.py (states and peoples on land no row covers).
year_doc(year) is used by tools/yearly.py. Usage: python3 tools/build_dated.py [--check]
"""
import datetime
import io
import json
import os
import sys
import zipfile
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CACHE, DATA, TOOLS, fetch, log, read_json, write_json  # noqa: E402
from geo import bbox_of, decode_geom, encode_geom, label_point, polygon_area_km2, polys_of  # noqa: E402

FIRST, LAST = 1886, 2019
CHUNK = 90
OUT = os.path.join(DATA, 'dated')
SIMPLIFY = 0.022        # degrees (coverage_simplify: about the size of the detail dropped)
# borders where two kilometres matter keep more of their detail: the line of 1949 runs through Jerusalem
FINE = {('ISR', 'West Bank'): 0.002, ('ISR', 'East Jerusalem'): 0.002}
THIN = 0.13             # degrees: a cut-off piece narrower than this along a border is the sources' difference
GRID = 0.0005


def dint(y, m, d):
    return y * 10000 + m * 100 + d


def day_before(d):
    t = datetime.date(d // 10000, d // 100 % 100, d % 100) - datetime.timedelta(days=1)
    return dint(t.year, t.month, t.day)


# ---- sources ----------------------------------------------------------------------------------------------------
def load_sources():
    import shapely
    from shapely.geometry import shape
    from fetch_sources import CLIO, NE
    atoms = defaultdict(list)
    for f in json.loads(fetch(NE + 'ne_10m_admin_1_states_provinces.geojson', timeout=600))['features']:
        p = f['properties']
        atoms[p['adm0_a3']].append((p['name'] or '?' + p['adm1_code'], shapely.make_valid(shape(f['geometry']))))
    disputed = {f['properties']['BRK_NAME']: shapely.make_valid(shape(f['geometry']))
                for f in json.loads(fetch(NE + 'ne_10m_admin_0_disputed_areas.geojson'))['features']}
    z = zipfile.ZipFile(io.BytesIO(fetch(CLIO, ext='.zip', timeout=900)))
    name = next(n for n in z.namelist() if n.endswith('.geojson') and 'MACOSX' not in n)
    clio = defaultdict(list)
    for f in json.loads(z.read(name))['features']:
        p = f['properties']
        if p.get('Type') == 'POLITY' and f.get('geometry') and p['ToYear'] >= 1880:
            clio[p['Name']].append((p['FromYear'], p['ToYear'], f['geometry']))
    return atoms, disputed, clio


class Cuts:
    """Turns the selections of dated_units.REGIONS into polygons."""

    def __init__(self, atoms, disputed, clio):
        self.atoms, self.disputed, self.clio, self._c = atoms, disputed, clio, {}

    def clio_shape(self, names, year, must=True):
        import shapely
        from shapely.geometry import shape
        names = (names,) if isinstance(names, str) else tuple(names)
        key = (names, year)
        if key not in self._c:
            gs = [shapely.make_valid(shape(g)) for n in names for a, b, g in self.clio.get(n, []) if a <= year <= b]
            if must and not gs:
                raise SystemExit(f'dated: Cliopatria has no {names} in {year}')
            self._c[key] = shapely.union_all(gs) if gs else shapely.Polygon()
        return self._c[key]

    def period(self, names, year):
        """The first and last year the Cliopatria outlines of these names stay as they are in `year`."""
        spans = [(a, b) for n in names for a, b, _ in self.clio.get(n, []) if a <= year <= b]
        return (max(a for a, _ in spans), min(b for _, b in spans)) if spans else (year, year)

    def poly(self, sel, country):
        import shapely
        k = sel[0]
        if k == 'atoms':
            got = [g for n, g in self.atoms[country] if n in sel[1:]]
            miss = set(sel[1:]) - {n for n, _ in self.atoms[country]}
            if miss:
                raise SystemExit(f'dated: {country} has no province {sorted(miss)}')
            return shapely.union_all(got)
        if k == 'clio':
            return self.clio_shape(sel[1], sel[2])
        if k == 'box':
            return shapely.box(*sel[1:])
        if k == 'poly':
            return shapely.Polygon(sel[1])
        if k == 'ne-disputed':
            return shapely.union_all([self.disputed[n] for n in sel[1:]])
        if k == 'ohm':
            from shapely.geometry import shape
            return shapely.make_valid(shape(decode_geom(read_json(os.path.join(TOOLS, 'curated', 'ohm_borders.json'))['shapes'][sel[1]]['g'])))
        if k == 'and':
            out = self.poly(sel[1], country)
            for s in sel[2:]:
                out = out.difference(self.poly(s[1], country)) if s[0] == 'not' else out.intersection(self.poly(s, country))
            return out
        raise SystemExit(f'dated: unknown selection {k}')


def flat(sel):
    """('and', ('not', a), b) reads better in the table than it cuts: put the positive selections first."""
    if sel and sel[0] == 'and':
        parts = [flat(s) for s in sel[1:]]
        return ('and', *[s for s in parts if s[0] != 'not'], *[s for s in parts if s[0] == 'not'])
    if sel and sel[0] == 'not':
        return ('not', flat(sel[1]))
    return sel


def exact(sel):
    """Whether a selection follows provinces, boxes and lines only (nothing to clean along its edge)."""
    return sel is None or sel[0] in ('atoms', 'box', 'poly', 'ne-disputed') or sel[0] in ('and', 'not') and all(exact(s) for s in sel[1:])


def pieces(g):
    return [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > 0] if not g.is_empty else []


def is_thin(p):
    return p.buffer(-THIN / 2).area < 0.12 * p.area


def share_out(whole, parts):
    """Cut `whole` into the labelled parts [(label, polygon, clean)] in order; the last label takes the rest. Pieces
    that are thin or tiny, of a part cut along a Cliopatria line or of the rest beside one, go to the neighbour with
    the longest shared edge."""
    import shapely
    left, got = whole, []
    rough = any(c for _, _, c in parts)
    for label, poly, clean in parts:
        if poly is None:
            inside, left = left, shapely.Polygon()
        else:
            inside, left = left.intersection(poly), left.difference(poly)
        got += [[label, p, clean or (poly is None and rough)] for p in pieces(inside)]
    cores, loose = [], []
    for label, p, clean in got:
        coastal_island = p.distance(shapely.union_all([q for _, q, _ in got if q is not p])) > 0 if clean and len(got) > 1 else True
        (loose if clean and not coastal_island and is_thin(p) else cores).append([label, p])
    for label, p in sorted(loose, key=lambda t: -t[1].area):
        best = max(cores, key=lambda c: (p.boundary.intersection(c[1].buffer(1e-7)).length, -p.distance(c[1])), default=None)
        if best is None:
            cores.append([label, p])
        else:
            cores.append([best[0], p])
    out = defaultdict(list)
    for label, p in cores:
        out[label].append(p)
    return {k: shapely.union_all(v) for k, v in out.items()}


def build_regions(t, cuts):
    """{region: polygon}, a coverage: neighbours share every vertex of their common border."""
    import numpy as np
    import shapely
    out = {}
    for c in sorted(cuts.atoms):
        if c in t.SKIP:
            continue
        whole = shapely.union_all([g for _, g in cuts.atoms[c]])
        rules = [(n, flat(s)) if s else (n, None) for n, s in t.REGIONS.get(c, [])]
        parts = [(n, cuts.poly(s, c) if s else None, not exact(s)) for n, s in rules]
        if not parts or parts[-1][1] is not None:
            parts.append((c, None, False))
        for label, g in share_out(whole, parts).items():
            # small islands are dropped where the territory has more than that
            ps = sorted(pieces(g), key=lambda p: -p.area)
            big = sum(p.area for p in ps) > 0.3
            km2 = [p.area * 12365 * max(0.05, np.cos(np.radians(p.centroid.y))) for p in ps]
            keep = [p for i, (p, a) in enumerate(zip(ps, km2)) if i == 0 or a >= (15 if big else 2)]
            out[label] = shapely.MultiPolygon(keep)
    names = sorted(out)
    lines = shapely.union_all([out[n].boundary for n in names], grid_size=GRID)
    faces = pieces(shapely.polygonize([lines]))
    tree = shapely.STRtree([out[n] for n in names])
    pts = [f.representative_point() for f in faces]
    owner = {}
    for i, j in zip(*tree.query(pts, predicate='within')):
        owner.setdefault(int(i), int(j))
    by = defaultdict(list)
    for i, f in enumerate(faces):
        if i in owner:
            by[names[owner[i]]].append(f)
    names = sorted(by)
    geoms = np.array([shapely.union_all(by[n]) for n in names])
    bad = shapely.coverage_invalid_edges(geoms)
    nbad = sum(not b.is_empty for b in bad)
    simple = shapely.coverage_simplify(geoms, SIMPLIFY)
    log(f'dated: {len(names)} regions, {nbad} with an edge that does not match, '
        f'{shapely.get_num_coordinates(geoms).sum()} -> {shapely.get_num_coordinates(simple).sum()} points')
    out = dict(zip(names, simple))
    full = dict(zip(names, geoms))
    for (a, b), tol in FINE.items():
        out[a], out[b] = redraw_line(out[a], out[b], full[a], full[b], tol)
    return out


def redraw_line(a, b, full_a, full_b, tol):
    """Two simplified neighbours with the line between them drawn again from the full outlines, in finer detail."""
    import shapely
    fine = shapely.simplify(shapely.line_merge(shapely.intersection(full_a.boundary, full_b.boundary)), tol)
    rest = shapely.difference(shapely.union(a.boundary, b.boundary), shapely.intersection(a.boundary, b.boundary))
    faces = pieces(shapely.polygonize([shapely.union_all([rest, fine], grid_size=GRID)]))
    both = ([], [])
    for f in faces:
        inside = [shapely.area(shapely.intersection(f, g)) for g in (full_a, full_b)]
        if max(inside) > 0.5 * f.area:
            both[inside.index(max(inside))].append(f)
    new = [shapely.union_all(ps) for ps in both]
    for full, g in zip((full_a, full_b), new):
        if abs(g.area - full.area) > 0.03 * full.area:
            raise SystemExit(f'dated: a redrawn line changed an area too much ({full.area:.4f} -> {g.area:.4f})')
    return new


def to_geojson(g):
    """A shapely polygon as rounded GeoJSON, without rings that rounding closes up."""
    out = []
    for p in pieces(g):
        rings = []
        for r in [p.exterior, *p.interiors]:
            pts = []
            for x, y in r.coords:
                q = [round(x, 3), round(y, 3)]
                if not pts or pts[-1] != q:
                    pts.append(q)
            if len(pts) >= 4:
                rings.append(pts)
            elif r is p.exterior:
                break
        if rings:
            out.append(rings)
    return {'type': 'MultiPolygon', 'coordinates': out} if out else None


# ---- the table --------------------------------------------------------------------------------------------------
def at(rows, day):
    """The row in force on a day, and the day the next one starts (or None)."""
    cur, nxt = None, None
    for r in rows:
        if r[0] <= day:
            cur = r
        else:
            nxt = r[0]
            break
    return cur, nxt


def build():
    import shapely
    from shapely.geometry import shape as sshape
    from build_borders import CURATED, PALETTE, power_key
    import dated_units as t
    atoms, disputed, clio = load_sources()
    cuts = Cuts(atoms, disputed, clio)
    regions = build_regions(t, cuts)
    missing = sorted(set(regions) - set(t.OWNERS))
    if missing:
        raise SystemExit(f'dated: no owner given for {missing}')
    gone = sorted(set(t.OWNERS) - set(regions) - t.SKIP)
    if gone:
        log(f'dated: owners given for land that is on no map: {gone}')

    def key_of(name, ruler, key):
        return key or (power_key(ruler) if ruler else power_key(name))

    shapes, index, years = [], {}, {}

    def shape_id(gkey, geom, cs, s, e, extra=None):
        k = (gkey, s, e)
        if k not in index:
            g = to_geojson(geom)
            if g is None:
                return None
            index[k] = len(shapes)
            shapes.append({'id': len(shapes), 'cs': cs, 'g': g, 'a': round(sum(polygon_area_km2(q) for q in polys_of(g))),
                           'l': label_point(g), 'bb': [round(v, 1) for v in bbox_of(g)], 's': s, 'e': e, **(extra or {})})
        return index[k]

    unions, masked, arabia = {}, {}, {}

    def cut_to(base, mask):
        """The part of an outline inside its ruler's Cliopatria outline (whole when that is nearly all of it)."""
        inside = base.intersection(mask)
        if inside.area >= 0.93 * base.area:
            return base
        parts = share_out(base, [('in', mask, True), ('out', None, True)])
        return parts.get('in', shapely.Polygon())

    for y in range(FIRST, LAST + 1):
        day = dint(y, 7, 1)
        held, since, until = defaultdict(list), {}, {}
        for r in regions:
            cur, nxt = at(t.OWNERS[r], day)
            if cur[1] is None:
                continue
            held[cur[1]].append(r)
        extra_ottoman = None
        rows = []
        if 'Arabia' in held:
            held.pop('Arabia')
            base = regions['SAU']
            names = [n for n in t.ARABIA if any(a <= y <= b for a, b, _ in clio.get(n, []))]
            span = cuts.period(names, y)
            if span not in arabia:
                got = share_out(base, [(n, cuts.clio_shape(n, y), True) for n in names] + [('rest', None, True)])
                rest = got.pop('rest', None)
                # land none of them has (the border with Yemen and Oman, the Empty Quarter) goes to the nearest
                for p in pieces(rest) if rest is not None else []:
                    n = min(got, key=lambda n: (-p.boundary.intersection(got[n].buffer(0.02)).length, got[n].distance(p)))
                    got[n] = got[n].union(p.buffer(1e-6)).intersection(base)
                arabia[span] = got
            for n, g in arabia[span].items():
                shown, key, unit = t.ARABIA[n]
                if isinstance(shown, tuple):
                    shown = [v for a, v in shown if a <= y][-1]
                if unit:
                    extra_ottoman = (span, g)
                    continue
                sid = shape_id(('arabia', n, span, shown), g, shown, dint(max(span[0], 1880), 1, 1), dint(span[1], 12, 31), {'ap': 1})
                same = next((r for r in rows if r[1] == shown), None)
                if same:   # two of Cliopatria's outlines under one name in this year (Nejd in Rashidi hands, 1891 to 1894)
                    a, b_ = shapes[same[0]], shapes[sid]
                    both = shapely.union_all([shapely.make_valid(sshape(a['g'])), shapely.make_valid(sshape(b_['g'])).buffer(1e-6)])
                    same[0] = shape_id(('arabia', shown, span), both, shown, max(a['s'], b_['s']), min(a['e'], b_['e']), {'ap': 1})
                    continue
                rows.append([sid, shown, key or power_key(shown), None])
        for unit, rs in held.items():
            rs = frozenset(rs)
            # the days these borders held: back and forward to the nearest day on which the unit's regions change
            changes = sorted({d for r in regions for i, (d, u) in enumerate(t.OWNERS[r])
                              if d and (u == unit or i and t.OWNERS[r][i - 1][1] == unit)})
            s = max((d for d in changes if d <= day), default=0)
            e = min((d for d in changes if d > day), default=0)
            s, e = s or 18000101, day_before(e) if e else 99991231
            if rs not in unions:
                unions[rs] = shapely.coverage_union_all([regions[r] for r in sorted(rs)])
            g, gkey, extra = unions[rs], rs, None
            if unit in t.MASKS and y <= t.MASKS[unit][1]:
                names = t.MASKS[unit][0]
                my = max(y, t.MASK_FROM.get(unit, y))
                span = cuts.period(names, my)
                mk = (rs, unit, span)
                if mk not in masked:
                    masked[mk] = cut_to(g, cuts.clio_shape(names, my, must=False))
                if masked[mk] is not g:
                    g, gkey, extra = masked[mk], mk, {'ap': 1}
                    s, e = max(s, dint(span[0], 1, 1)) if my == y else s, min(e, dint(span[1], 12, 31))
            if unit == 'Ottoman Empire' and extra_ottoman:
                gkey = (rs, 'arabia', extra_ottoman[0])
                if gkey not in unions:
                    unions[gkey] = shapely.union_all([g, extra_ottoman[1].buffer(1e-6)])
                g, extra = unions[gkey], {'ap': 1}
                s, e = max(s, dint(max(extra_ottoman[0][0], 1880), 1, 1)), min(e, dint(extra_ottoman[0][1], 12, 31))
            if g.is_empty or sum(p.area for p in pieces(g)) * 12365 < 1200 and unit in t.MASKS and extra:
                continue
            (_, name, ruler, *key), _ = at(t.UNITS[unit], day)
            sid = shape_id(gkey, g, unit, s, e, extra)
            if sid is None:
                continue
            rows.append([sid, name, key_of(name, ruler, key[0] if key else None), ruler] + ([1] if ruler else []))
        years[y] = rows

    # shapes in order of their first day, as the files are grouped
    drawn = {r[0] for rows in years.values() for r in rows}
    order = sorted((s for s in shapes if s['id'] in drawn), key=lambda s: (min(y for y in years for r in years[y] if r[0] == s['id']), s['s'], s['cs']))
    new = {s['id']: i for i, s in enumerate(order)}
    for s in order:
        s['id'] = new[s['id']]
    for y in years:
        years[y] = [[new[r[0]], *r[1:]] for r in years[y]]
    powers = read_json(os.path.join(DATA, 'powers.json'))
    for rows in years.values():
        for _, name, pk, *_ in rows:
            if pk not in powers:
                h = sum(ord(c) * (i + 1) for i, c in enumerate(pk))
                powers[pk] = {'name': name, 'color': CURATED.get(pk) or PALETTE[h % len(PALETTE)], 'years': [FIRST, LAST]}
    parts = {n: encode_geom(to_geojson(regions[n])) for n in t.PARTS}
    return order, years, powers, parts


# ---- reading it back ----------------------------------------------------------------------------------------------
_C = {}


def _cache():
    if not _C:
        idx = read_json(os.path.join(OUT, 'index.json'))
        shapes = []
        for c in idx['chunks']:
            for sid, s in read_json(os.path.join(OUT, c['f'])).items():
                shapes.append({'id': int(sid), 'a': s['a'], 'g': decode_geom(s['g'])})
        years, under = {}, {}
        for y in range(idx['from'], idx['to'] + 1):
            d = read_json(os.path.join(OUT, 'years', f'{y}.json'))
            years[y] = d['rows']
            under[y] = d.get('under', [])
        _C['v'] = (shapes, years)
        _C['u'] = under
    return _C['v']


def year_doc(y):
    """Assembled polity table + geometries for one year (used for event placement). The sketch-map regions that
    tools/build_dated_fill.py draws on land no state covers come after the states (a point lookup takes the first hit)."""
    shapes, years = _cache()
    byid = _C.setdefault('byid', {s['id']: s for s in shapes})
    pols = [{'n': name, 'p': pk, 's': ruler, 'a': byid[sid]['a'], 'g': byid[sid]['g']} for sid, name, pk, ruler, *_ in years[y]]
    if _C['u'].get(y):
        import build_clio
        for k, name, pk, ruler, sy, *_ in _C['u'][y]:
            g, a = build_clio.under_geom(sy, k)
            pols.append({'n': name, 'p': pk, 's': ruler, 'a': a, 'g': g, 'u': sy})
    return pols


def year_summary(rows, byid, powers):
    """(rows largest first, the 15 largest powers) of a year's map, as its year file lists them."""
    parea, pcount, pname = defaultdict(float), Counter(), {}
    for sid, name, pk, ruler, *_ in rows:
        parea[pk] += byid[sid]['a']
        pcount[pk] += 1
        if not ruler:
            pname[pk] = name
    largest = [{'p': k, 'name': pname.get(k) or powers.get(k, {}).get('name', k), 'a': round(a), 'n': pcount[k]}
               for k, a in sorted(parea.items(), key=lambda x: -x[1])[:15]]
    return sorted(rows, key=lambda r: -byid[r[0]]['a']), largest


def year_changes(y, rows, prev_rows, byid):
    """What a year's map changes since the year before: the names that appear and the names gone (largest first,
    the first 12 of each) and the units whose ruler changes. None for the first year."""
    if prev_rows is None:
        return None
    names = {r[1]: byid[r[0]]['a'] for r in rows}
    prev = {r[1]: byid[r[0]]['a'] for r in prev_rows}
    prev_rulers = {r[1]: bool(r[3]) for r in prev_rows}
    ap = sorted((n for n in names if n not in prev), key=lambda n: -names[n])
    gone = sorted((n for n in prev if n not in names), key=lambda n: -prev[n])
    ruler_changes = sorted(f'{r[1]}: now {r[3] or "independent"}' for r in rows
                           if r[1] in prev_rulers and prev_rulers[r[1]] != bool(r[3]))
    return {'since': y - 1, 'appeared': ap[:12], 'gone': gone[:12], 'nAppeared': len(ap), 'nGone': len(gone),
            'ruler': ruler_changes[:12]}


def main(check=False):
    shapes, years, powers, parts = build()
    if check:
        for y in (1886, 1914, 1938, 1960, 2019):
            print(y, len(years[y]), 'units')
        return
    os.makedirs(os.path.join(OUT, 'years'), exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith('.json'):
            os.remove(os.path.join(OUT, f))
    chunks, total = [], 0
    for i in range(0, len(shapes), CHUNK):
        part = shapes[i:i + CHUNK]
        f = f'shapes-{i // CHUNK}.json'
        total += write_json(os.path.join(OUT, f), {
            str(s['id']): {'g': encode_geom(s['g']), **{k: s[k] for k in ('a', 'l', 'bb', 'cs', 's', 'e', 'ap') if k in s}} for s in part})
        chunks.append({'f': f, 'lo': part[0]['id'], 'hi': part[-1]['id']})
    prev, byid = None, {s['id']: s for s in shapes}
    for y, rows in years.items():
        rows_sorted, largest = year_summary(rows, byid, powers)
        need = sorted({c['f'] for c in chunks for r in rows if c['lo'] <= r[0] <= c['hi']})
        total += write_json(os.path.join(OUT, 'years', f'{y}.json'),
                            {'year': y, 'date': f'{y}-07-01', 'rows': rows_sorted, 'need': need, 'largest': largest,
                             'changes': year_changes(y, rows, prev, byid)})
        prev = rows
    write_json(os.path.join(OUT, 'index.json'), {'from': FIRST, 'to': LAST, 'chunks': chunks, 'shapes': len(shapes)})
    write_json(os.path.join(DATA, 'powers.json'), powers)
    write_json(os.path.join(TOOLS, 'curated', 'dated_parts.json'), parts)
    names_path = os.path.join(CACHE, 'names.json')
    if os.path.exists(names_path):   # names for search and Wikidata linking (the full build; else tools/map_patch.py)
        names = read_json(names_path)
        for y, rows in years.items():
            for r in rows:
                names[r[1]] = sorted(set(names.get(r[1], [])) | {y})
        write_json(names_path, names)
    log(f'dated: {len(shapes)} outlines in {len(chunks)} files, {LAST - FIRST + 1} years, {total // 1024} KB')


if __name__ == '__main__':
    main('--check' in sys.argv)
