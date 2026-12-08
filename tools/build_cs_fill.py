"""Step 2c, after tools/build_cshapes.py: the land the CShapes maps (1886-2019) leave blank, filled as the maps
before 1886 are.

CShapes 2.0 draws the states of the Gleditsch-Ward list and their dependencies, each from the day it was
established, so land in neither is blank on its maps: in 1886 most of inland Africa (the colonial borders were
still to be agreed), the Arabian interior until Saudi Arabia (1932), the Aden Protectorate until 1937, Greenland and
Svalbard throughout. On the Cliopatria maps before 1886 that land is drawn, and the map lost 8 million km² of
Africa and Arabia from 1885 to 1886. Two layers fill it, as tools/build_clio.py does for 3400 BC to 1885:

  - states that Cliopatria (Seshat Global History Databank, CC BY 4.0) has and CShapes lacks, listed in
    tools/curated/cs_fill.json with the map years each is drawn in, the name it is shown under, its colour key and
    its ruler, or the CShapes state it is part of ('part': the app draws it in that state's colour and under its
    name, as Ethiopia's land beyond the CShapes outline in 1886-1896). An entry with 'cs' instead draws CShapes' own
    outline of a unit on a day before a gap in its dates ('cs_date': French West Africa, which CShapes ends on
    7 April 1904 and whose interior it gives to French Sudan and Niger from 1 January 1905) or after its end ('fits':
    the West Bank and Gaza from 1967 and East Timor from 1977, whose neighbours tools/curated/cshapes_keep.json keeps
    in the outlines they had beside them, so the outline is drawn whole, not cut), and one with 'modern'
    today's outline of a country (Natural Earth, data/base/modern.json) where no source draws the land (Svalbard,
    Norway's from 1926: the Svalbard Treaty came into force in August 1925). In each year the part of the state's
    Cliopatria outline (of that year, or of the year the entry names) that no CShapes unit covers is drawn, and
    nothing where CShapes draws a state. The parts are stored like CShapes
    shapes (data/cshapes/fill-N.json, shape ids from 100000, listed in index.json 'chunks') and each year file gets a
    row for each, so that every reader of the year maps sees them; a shape's 'fill' field names its source and the
    app draws these under the CShapes states;
  - peoples and regions of the nearest earlier world sketch map (historical-basemaps, GPL-3.0) where neither the
    CShapes units nor those states cover more than 40% of them, with the corrections of tools/curated/underlay.json
    and underlay_auto.json (the rule of the Cliopatria years). They are listed in the year file's 'under' rows
    ([polity number in the snapshot, name, colour key, ruler, snapshot year, label point]); the outlines are read
    from extracts, data/cshapes/u<snapshot>.json.

Running it again replaces what it wrote before. Usage: python3 tools/build_cs_fill.py [--check] (--check: report
the rows of a few years, write nothing). Afterwards: node tools/build_ranks.mjs, node tools/build_colors.mjs,
python3 tools/event_patch.py, python3 tools/map_patch.py, python3 tools/build_history.py, tools/build_version.py.
"""
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, TOOLS, CACHE, read_json, write_json, log  # noqa: E402
from geo import (simplify_geom, label_point, bbox_of, polygon_area_km2, polys_of, PolyIndex, encode_geom,  # noqa: E402
                 decode_geom, clip_geom)
from build_borders import power_key, PALETTE, CURATED  # noqa: E402
from build_cshapes import year_summary, year_changes, FIRST, LAST  # noqa: E402

BASE = 100000        # shape ids of the filled land (CShapes' own ids are below)
CHUNK = 60           # shapes per file
STEP = 0.02          # degrees: the resolution of the cut along the CShapes borders (about 2 km)
OUT = os.path.join(DATA, 'cshapes')
CURATED_PATH = os.path.join(TOOLS, 'curated', 'cs_fill.json')
UNDER_MIN_KM2 = 5000  # smaller sketch-map territories are islands CShapes draws itself (its coast leaves them out)
UNDER_SKIP = {'antarctica'}   # on the sketch maps of 1945 and 1960 only; not land of the CShapes states' world


def bbox_hit(a, b):
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def keep_parts(g, keep=None, omit=None):
    """The polygons of g wholly inside one of the `keep` boxes (all when none) and inside none of the `omit` boxes."""
    def inside(poly, b):
        return all(b[0] <= x <= b[2] and b[1] <= y <= b[3] for x, y, *_ in poly[0])
    out = [p for p in polys_of(g) if (not keep or any(inside(p, b) for b in keep)) and not any(inside(p, b) for b in omit or [])]
    return {'type': 'MultiPolygon', 'coordinates': out} if out else None


def area_of(g):
    return sum(polygon_area_km2(q) for q in polys_of(g)) if g else 0.0


def multi(geoms):
    out = []
    for g in geoms:
        out += polys_of(g)
    return {'type': 'MultiPolygon', 'coordinates': out} if out else None


def load_clio():
    """Cliopatria's polity rows that reach 1886 or later: {name: [(from, to, simplified geometry), ...]}."""
    import build_clio
    src = build_clio.load()
    out = defaultdict(list)
    for f in src['features']:
        p = f['properties']
        if p.get('Type') != 'POLITY' or not f.get('geometry') or p['ToYear'] < FIRST:
            continue
        out[p['Name']].append((p['FromYear'], p['ToYear'], f['geometry'], p.get('Wikipedia') or ''))
    return out


def main(check=False):
    cfg = read_json(CURATED_PATH)
    idx = read_json(os.path.join(OUT, 'index.json'))
    # what an earlier run wrote is taken out first
    for c in [c for c in idx['chunks'] if c['f'].startswith('fill-')]:
        if not check and os.path.exists(os.path.join(OUT, c['f'])):
            os.remove(os.path.join(OUT, c['f']))
    idx['chunks'] = [c for c in idx['chunks'] if not c['f'].startswith('fill-')]
    for f in os.listdir(OUT):
        if f.startswith('u') and f.endswith('.json') and f[1:-5].lstrip('-').isdigit() and not check:
            os.remove(os.path.join(OUT, f))
    cs = {}
    for c in idx['chunks']:
        for sid, s in read_json(os.path.join(OUT, c['f'])).items():
            g = decode_geom(s['g'])
            cs[int(sid)] = {'g': g, 'bb': bbox_of(g), 'a': s['a'], 's': s.get('s'), 'e': s.get('e'), 'cs': s.get('cs')}
    docs = {}
    for y in range(FIRST, LAST + 1):
        d = read_json(os.path.join(OUT, 'years', f'{y}.json'))
        d['rows'] = [r for r in d['rows'] if r[0] < BASE]
        d.pop('under', None)
        d.pop('ux', None)
        docs[y] = d

    # ---- states Cliopatria has and CShapes lacks (curated/cs_fill.json) ----
    clio = load_clio()
    modern = {}            # today's countries by ISO code, read when an entry asks for one
    shapes = []            # filled shapes: {'g', 'a', 'l', 'bb', 'src', 'years'}
    shape_of = {}          # cut key -> index in shapes
    same = {}              # (sources, outline) -> index in shapes
    rows_add = defaultdict(list)
    unused = []
    for e in cfg['rows']:
        names = e['clio'] if isinstance(e.get('clio'), list) else [e.get('clio')]
        for y in range(max(e['from'], FIRST), min(e['to'], LAST) + 1):
            if e.get('cs'):
                # CShapes' own outline of a unit on a day before a gap in its dates (French West Africa in 1904)
                hit = [(sid, v) for sid, v in cs.items() if v['cs'] == e['cs'] and v['s'] <= e['cs_date'] <= v['e']]
                if len(hit) != 1:
                    raise SystemExit(f"cs_fill: {e['name']}: {len(hit)} CShapes outlines of {e['cs']!r} on {e['cs_date']}")
                v = hit[0][1]
                parts = [(e['cs'], v['s'] // 10000, v['e'] // 10000, v['g'])]
            elif e.get('modern'):
                # today's outline of a country (Natural Earth, data/base/modern.json) where no source draws the land
                # (Svalbard, Norway's since the Svalbard Treaty came into force in 1925)
                if not modern:
                    modern.update((f['properties']['iso'], f) for f in read_json(os.path.join(DATA, 'base', 'modern.json'))['features'])
                f = modern.get(e['modern'])
                if f is None:
                    raise SystemExit(f"cs_fill: {e['name']}: no country {e['modern']!r} in data/base/modern.json")
                parts = [(f['properties']['n'], None, None, f['geometry'])]
            else:
                sy = int(e.get('clio_years', {}).get(str(y), y))
                parts = [(n, a, b, g) for n in names for a, b, g, _ in clio.get(n, []) if a <= sy <= b]
                if not parts:
                    raise SystemExit(f"cs_fill: {e['name']} {y}: Cliopatria has no row of {names} for {sy}")
            parts = [(n, a, b, simplify_geom(g, 0.012, 3)) for n, a, b, g in parts]
            if e.get('keep') or e.get('omit'):
                # each polity's polygons inside the boxes: the panel names only the polities that give some
                parts = [(n, a, b, keep_parts(g, e.get('keep'), e.get('omit'))) for n, a, b, g in parts]
                parts = [p for p in parts if p[3] is not None]
            if not parts:
                unused.append((e['name'], y, 'nothing inside its boxes'))
                continue
            src = [(n, a, b) for n, a, b, _ in parts]
            g = multi([g for *_, g in parts])
            gb = bbox_of(g)
            # what is drawn already: the CShapes units of the year and the filled land listed before this entry
            minus_ids = tuple(sorted(r[0] for r in docs[y]['rows'] if bbox_hit(cs[r[0]]['bb'], gb)))
            earlier = tuple(sorted(r[0] for r in rows_add[y] if bbox_hit(shapes[r[0] - BASE]['bb'], gb)))
            key = (tuple(src), json.dumps(e.get('keep')), json.dumps(e.get('omit')), minus_ids, earlier)
            if key not in shape_of:
                if e.get('cs') and e.get('fits'):
                    # CShapes' own outline beside the CShapes units it bordered, kept on the map past its end (the West
                    # Bank and Gaza beside Israel's outline of 1948 to 1967, tools/curated/cshapes_keep.json): the
                    # outlines fit together, and a cut at STEP would fray a strip a few km wide
                    vis = g
                else:
                    minus = multi([cs[i]['g'] for i in minus_ids] + [shapes[i - BASE]['g'] for i in earlier])
                    vis = clip_geom(g, g, minus, step=STEP, decimals=3) if minus else g
                    if vis is not None:
                        # pieces left along a border where the two sources draw it apart are not land CShapes leaves out
                        pcs = [p for p in polys_of(vis) if polygon_area_km2(p) >= e.get('min_piece', 1000)]
                        vis = {'type': 'MultiPolygon', 'coordinates': pcs} if pcs else None
                a = round(area_of(vis))
                if vis is None or a < e.get('min_km2', 3000):
                    shape_of[key] = None
                else:
                    # the same outline in other years (a change elsewhere in the box gives another cut key) is one shape:
                    # consecutive maps with the same rows look the same in the app
                    gk = (tuple(src), json.dumps(encode_geom(vis)))
                    if gk not in same:
                        same[gk] = len(shapes)
                        shapes.append({'g': vis, 'a': a, 'l': label_point(vis), 'bb': [round(v, 1) for v in bbox_of(vis)],
                                       'src': src, 'years': [], 'part': e.get('part'), 'box': bool(e.get('keep') or e.get('omit')),
                                       'cs': bool(e.get('cs')), 'ne': bool(e.get('modern'))})
                    shape_of[key] = same[gk]
            i = shape_of[key]
            if i is None:
                unused.append((e['name'], y, 'covered by CShapes'))
                continue
            shapes[i]['years'].append(y)
            if e.get('part') and not any(r[1] == e['part'] for r in docs[y]['rows']):
                raise SystemExit(f"cs_fill: {e['name']} {y}: no state {e['part']!r} on the CShapes map to draw it with")
            ruler = e.get('ruler')
            # a ruler from the curated list is marked as such (the panel's 'unverified'); one of CShapes' own outlines keeps its ruler
            rows_add[y].append([BASE + i, e['name'], e.get('key') or power_key(e['name']), ruler] + ([1] if ruler and not e.get('cs') else []))
    log(f'cs_fill: {len(shapes)} filled shapes in {sum(1 for y in rows_add if rows_add[y])} years; '
        f'{len(unused)} entry years drawn by CShapes or empty')

    # ---- peoples and regions of the nearest earlier sketch map (the Cliopatria years' underlay rule) ----
    from build_clio import sample_points
    bindex = read_json(os.path.join(DATA, 'borders', 'index.json'))['snapshots']
    ucfg = read_json(os.path.join(TOOLS, 'curated', 'underlay.json'))
    spans = {r['name']: r for r in ucfg['spans']}
    auto_path = os.path.join(TOOLS, 'curated', 'underlay_auto.json')
    if os.path.exists(auto_path):
        for r in read_json(auto_path)['spans']:
            spans.setdefault(r['name'], r)
    renames = defaultdict(list)
    for r in ucfg['rename']:
        renames[r['name']].append(r)
    ucache = {}

    borrow = ucfg.get('borrow', [])

    def underlay(sy):
        if sy not in ucache:
            doc = read_json(os.path.join(DATA, 'borders', f'{sy}.json'))
            geoms = defaultdict(list)
            for f in doc['features']:
                k = f['properties']['k']
                if k >= 0:
                    geoms[k] += polys_of(f['geometry'])
            out = []
            for k, pol in enumerate(doc['polities']):
                if not pol.get('l') or k not in geoms or pol['a'] < UNDER_MIN_KM2 or power_key(pol['n']) in UNDER_SKIP:
                    continue
                g = {'type': 'MultiPolygon', 'coordinates': geoms[k]}
                # a colony or dependency is left out (CShapes draws those) unless a 'borrow' row gives its ruler
                out.append({'k': k, 'n': pol['n'], 'pts': sample_points(g, pol['l']),
                            'ruled': bool(pol.get('s') and pol['s'] != pol['n'])})
            ucache[sy] = (doc, out)
        return ucache[sy]

    def uncovered(row, u, pidx, limit):
        """The row, with a label point outside the states when they cover its own; None when they cover more
        than `limit` of the territory's sample points."""
        hit = [pidx.lookup(x, yy) is not None for x, yy in u['pts']]
        if not hit or sum(hit) > limit * len(hit):
            return None
        if hit[0]:   # the label point is under a state: the uncovered sample point nearest their middle
            free = [p for p, hh in zip(u['pts'], hit) if not hh]
            mx, my = sum(p[0] for p in free) / len(free), sum(p[1] for p in free) / len(free)
            best = min(free, key=lambda p: (p[0] - mx) ** 2 + (p[1] - my) ** 2)
            row = row + [[round(best[0], 2), round(best[1], 2)]]
        return row

    unders = {}
    used_k = defaultdict(set)
    for y in range(FIRST, LAST + 1):
        live = docs[y]['rows'] + rows_add[y]
        pidx = PolyIndex([(r[0], cs[r[0]]['g'] if r[0] < BASE else shapes[r[0] - BASE]['g']) for r in live])
        names = {power_key(r[1]) for r in live}
        sy = max(b['y'] for b in bindex if b['y'] <= y)
        rows = []
        for u in underlay(sy)[1]:
            if u['ruled']:
                continue
            sp = spans.get(u['n'])
            if sp and (y < sp.get('from', -99999) or y > sp.get('to', 99999)):
                continue
            row = [u['k'], u['n'], power_key(u['n']), None, sy]
            for r in renames.get(u['n'], []):
                if r.get('from', -99999) <= y <= r.get('to', 99999):
                    row = [u['k'], r['as'], r.get('key') or power_key(r['as']), r.get('ruler'), sy]
            if power_key(row[1]) in names:
                continue
            row = uncovered(row, u, pidx, 0.4)
            if row is not None:
                rows.append(row)
                used_k[sy].add(u['k'])
        # 'borrow': a people or region the nearest earlier sketch map lacks, from another sketch map for the
        # documented years (80%: what a state covers is hidden under it)
        have = {power_key(r[1]) for r in rows} | names
        for b in borrow:
            if not (b['from'] <= y <= b['to']):
                continue
            u = next((u for u in underlay(b['snap'])[1] if u['n'] == b['name']), None)
            nm = b.get('as', b['name'])
            if u is None or power_key(nm) in have or (u['ruled'] and not b.get('ruler')):
                continue
            row = uncovered([u['k'], nm, b.get('key') or power_key(nm), b.get('ruler'), b['snap']], u, pidx, 0.8)
            if row is not None:
                rows.append(row)
                used_k[b['snap']].add(u['k'])
                have.add(power_key(nm))
        unders[y] = rows
    log(f"cs_fill: sketch-map regions in {sum(1 for r in unders.values() if r)} years "
        f"({sum(len(r) for r in unders.values())} rows, from the maps of {sorted(used_k)})")

    if check:
        def spans_of(ys):
            out, a = [], None
            for y in sorted(ys):
                if a is None or y != b + 1:
                    if a is not None:
                        out.append(f'{a}-{b}' if b > a else f'{a}')
                    a = y
                b = y
            out.append(f'{a}-{b}' if b > a else f'{a}')
            return ','.join(out)
        fy, uy = defaultdict(dict), defaultdict(list)
        for y in range(FIRST, LAST + 1):
            for r in rows_add[y]:
                fy[r[1]][y] = shapes[r[0] - BASE]['a'] // 1000
            for r in unders[y]:
                uy[f'{r[1]} ({r[4]}{", " + r[3] if r[3] else ""})'].append(y)
        for n, d in fy.items():
            print('fill', n, spans_of(d), ' '.join(f'{y}:{a}k' for y, a in d.items()))
        for n, ys in sorted(uy.items(), key=lambda t: t[1][0]):
            print('under', n, spans_of(ys))
        for n, y, why in unused:
            print('  not drawn:', n, y, why)
        return

    # ---- write ----
    powers = read_json(os.path.join(DATA, 'powers.json'))
    total = 0
    recs = {}
    for i, s in enumerate(shapes):
        ys = s['years']
        src = s['src']
        recs[BASE + i] = {'g': encode_geom(s['g']), 'a': s['a'], 'l': s['l'], 'bb': s['bb'], 'cs': '',
                          's': min(ys) * 10000 + 701, 'e': (max(ys) + 1) * 10000 + 630,
                          'fill': {'n': ' and '.join(dict.fromkeys(n for n, _, _ in src))}}
        if s.get('ne'):
            recs[BASE + i]['fill']['ne'] = 1      # today's outline (Natural Earth): no years of its own
        else:
            recs[BASE + i]['fill']['y'] = [min(a for _, a, _ in src), max(b for _, _, b in src)]
        if s.get('part'):
            recs[BASE + i]['fill']['part'] = s['part']
        if s.get('box'):
            recs[BASE + i]['fill']['box'] = 1     # only the polygons inside the entry's boxes (Denmark's Greenland)
        if s.get('cs'):
            recs[BASE + i]['fill']['cs'] = 1      # CShapes' own outline, of the years in 'y'
    ids = sorted(recs)
    for j in range(0, len(ids), CHUNK):
        part = ids[j:j + CHUNK]
        f = f'fill-{j // CHUNK}.json'
        total += write_json(os.path.join(OUT, f), {str(i): recs[i] for i in part})
        idx['chunks'].append({'f': f, 'lo': part[0], 'hi': part[-1]})
    byid = {sid: {'a': v['a']} for sid, v in cs.items()}
    byid.update({sid: {'a': recs[sid]['a']} for sid in recs})
    for sy, ks in used_k.items():
        doc = underlay(sy)[0]
        total += write_json(os.path.join(OUT, f'u{sy}.json'), {
            'year': doc.get('year', sy), 'polities': {str(k): doc['polities'][k] for k in sorted(ks)},
            'features': [f for f in doc['features'] if f['properties']['k'] in ks]})
    prev = None
    added = set()   # colour keys new with this step
    for y in range(FIRST, LAST + 1):
        d = docs[y]
        rows = d['rows'] + rows_add[y]
        rs, largest = year_summary(rows, byid, powers)
        new = {**d, 'rows': rs, 'need': sorted({c['f'] for c in idx['chunks'] for r in rows if c['lo'] <= r[0] <= c['hi']}),
               'largest': largest, 'changes': year_changes(y, rows, prev, byid)}
        if unders[y]:
            new['under'] = unders[y]
            new['ux'] = sorted({r[4] for r in unders[y]})
        prev = rows
        total += write_json(os.path.join(OUT, 'years', f'{y}.json'), new)
        for r in rows_add[y] + unders[y]:
            pk = r[2]
            if pk not in powers or pk in added:
                h = sum(ord(c) * (i + 1) for i, c in enumerate(pk))
                # a row in its own colour names its own power, whatever its status (the West Bank, 'Occupied by Israel')
                powers[pk] = {'name': r[1] if pk == power_key(r[1]) else r[3] or r[1], 'color': CURATED.get(pk) or PALETTE[h % len(PALETTE)],
                              'years': [powers[pk]['years'][0] if pk in added else y, y]}
                added.add(pk)
    write_json(os.path.join(OUT, 'index.json'), idx)
    write_json(os.path.join(DATA, 'powers.json'), powers)
    # names for search and Wikidata linking (tools/map_patch.py keeps data/search.json in step)
    names_path = os.path.join(CACHE, 'names.json')
    if os.path.exists(names_path):
        names = read_json(names_path)
        for y in range(FIRST, LAST + 1):
            for r in rows_add[y] + unders[y]:
                ys = names.setdefault(r[1], [])
                if y not in ys:
                    ys.append(y)
        for ys in names.values():
            ys.sort()
        write_json(names_path, names)
    log(f'cs_fill: {len(recs)} shapes in {len(ids) // CHUNK + 1} files, {total // 1024} KB written')


if __name__ == '__main__':
    main(check='--check' in sys.argv)
