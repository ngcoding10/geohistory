"""Occupations: data/occupations.json from tools/curated/occupations.json.

Checks every row against the yearly maps (the named territory must be on the CShapes map in those years, or
the row must name an older CShapes outline to draw instead), resolves those outlines to a shape file and id,
and compares the years with the Wikidata item of the article the row cites (start and end time, or inception
and dissolution): "verified" when both years agree.

A row may instead carry "ohm": the id of a boundary relation in OpenHistoricalMap (public domain, CC0). Its
outline is fetched once through the Overpass API (cached), simplified, and written to
data/occupation_shapes.json (Manchukuo inside China).

"areas" are the occupied parts of a country: Cliopatria has one outline per calendar year of everything a
power held (the German Empire of 1915 to 1918, Nazi Germany, the Empire of Japan). That outline is cut to the
country as CShapes draws it on 1 July of the year (geo.clip_geom) and written to data/occupations/<id>.json.
Nothing is drawn by hand.

A row with "cs_gain" draws what a CShapes unit gained on a date that most states do not recognise: the polygons of
its outline from that day that lie outside its outline of the day before (Crimea, which CShapes gives to Russia
from 18 March 2014). tools/curated/cshapes_keep.json keeps the recognised border on the map itself; this row
hatches the part in the other state's colour, written to data/occupations/<key>-<label>.json like the parts of
countries above. A row whose "to" is 99991231 has not ended. A row with "cs_loss" draws the land a CShapes unit lost on
a date: its outline of the day before less its outline from that day, in a box (the Golan Heights and Sinai, which
CShapes moves from Syria and Egypt into Israel on 10 June 1967); one with "ne" draws the outline Natural Earth's
countries at 1:50m give a unit that CShapes does not draw (northern Cyprus).

Each part of an "areas" entry ("over") may name, in "clio_years", the year of Cliopatria's outline to cut for a map year (its outline
of 1940 for 1939: Cliopatria gives each calendar year one outline, and the year in which an occupation began may
have none), and in "omit" boxes [west, south, east, north]: the parts of the cut that lie wholly inside one are
left out (land the two sources' borders disagree on, such as British Aden's hinterland, which CShapes draws in
the Ottoman Empire, or land the outline of the year has that was taken only later in it: the south of Palestine
before 31 October 1917). A part may name in "source2" a second article, for what its note says that the first
(its own "source", else its entry's) does not cover; the panel then links both by title. A part that covers its own country's row is left out of the year panel's legend, where that
row stands for it ("quiet"), unless it says "quiet": false: then the part is listed and the country's row is not
(Poland from 1939 to 1941, held in two parts by two occupiers).

--offline: no Wikidata check (each row keeps the "verified" it has in tools/curated/occupations.json) and no
OpenHistoricalMap fetch (its outlines are those data/occupation_shapes.json has already); Cliopatria's file must
be in tools/cache.
"""
import json
import urllib.parse
import os
import re
import sys

from common import DATA, TOOLS, read_json, write_json, sparql, qid, log, fetch
from geo import simplify_geom, polygon_area_km2, polys_of
from link_wikidata import year_of
from build_empires import titles_to_q


from ohm import OVERPASS, ohm_shape   # noqa: F401 (shared with build_clio.py)

OPEN = 99991231   # the "to" of a row that has not ended


def cs_gain(spec, idx):
    """The polygons the CShapes unit spec['cs'] gained on spec['date']: those of its outline from that day whose
    label point is outside its outline of the day before. None when CShapes has no such change."""
    from build_cshapes import day_before
    from geo import decode_geom, label_point, point_in_polys
    d0 = day_before(spec['date'])
    new = old = None
    for c in idx['chunks']:
        for s in read_json(os.path.join(DATA, 'cshapes', c['f'])).values():
            if s['cs'] == spec['cs'] and s['s'] == spec['date']:
                new = decode_geom(s['g'])
            if s['cs'] == spec['cs'] and s['s'] <= d0 <= s['e']:
                old = decode_geom(s['g'])
    if not new or not old:
        return None
    olds = polys_of(old)
    part = [p for p in polys_of(new) if not point_in_polys(*label_point({'type': 'Polygon', 'coordinates': p}), olds)]
    return {'type': 'MultiPolygon', 'coordinates': part} if part else None


def cs_loss(spec, idx):
    """The land the CShapes unit spec['cs'] lost on spec['date']: its outline of the day before less its outline
    from that day (geo.clip_geom, every spec['step'] degrees), only the parts that start inside the box spec['box']
    [west, south, east, north] (where the two outlines run apart elsewhere, a sliver could be left). None when
    CShapes has no such change."""
    from build_cshapes import day_before
    from geo import decode_geom, clip_geom
    d0 = day_before(spec['date'])
    new = old = None
    for c in idx['chunks']:
        for s in read_json(os.path.join(DATA, 'cshapes', c['f'])).values():
            if s['cs'] == spec['cs'] and s['s'] == spec['date']:
                new = decode_geom(s['g'])
            if s['cs'] == spec['cs'] and s['s'] <= d0 <= s['e']:
                old = decode_geom(s['g'])
    if not new or not old:
        return None
    g = clip_geom(old, old, new, step=spec.get('step', 0.02))
    b = spec['box']
    part = [p for p in polys_of(g) if b[0] <= p[0][0][0] <= b[2] and b[1] <= p[0][0][1] <= b[3]] if g else []
    return {'type': 'MultiPolygon', 'coordinates': part} if part else None


def ne_shape(name):
    """The outline Natural Earth's countries at 1:50m (public domain) give the unit named 'name' (ADMIN)."""
    from fetch_sources import NE
    for f in json.loads(fetch(NE + 'ne_50m_admin_0_countries.geojson'))['features']:
        if f['properties'].get('ADMIN') == name:
            return simplify_geom(f['geometry'], 0.005)
    return None


def main(offline=False):
    path = os.path.join(TOOLS, 'curated', 'occupations.json')
    if offline:
        stored = read_json(os.path.join(DATA, 'occupation_shapes.json'))
        ohm_of = lambda rel: (stored[str(rel)]['g'], None)   # noqa: E731  (minus_ohm must be a row's relation too)
    else:
        ohm_of = ohm_shape
    cur = read_json(path)
    idx = read_json(os.path.join(DATA, 'cshapes', 'index.json'))
    names = {}
    for y in range(idx['from'], idx['to'] + 1):
        names[y] = {r[1] for r in read_json(os.path.join(DATA, 'cshapes', 'years', f'{y}.json'))['rows']}
    shapes = {}
    for c in idx['chunks']:
        for sid, s in read_json(os.path.join(DATA, 'cshapes', c['f'])).items():
            shapes.setdefault(s['cs'], []).append((s['s'], s['e'], c['f'], int(sid)))
    titles = [re.sub('_', ' ', r['source'].rsplit('/wiki/', 1)[-1]) for r in cur['rows']]
    dates = {}
    t2q = {}
    try:
        if offline:
            raise RuntimeError('offline')
        t2q = titles_to_q(titles)
        qs = sorted(set(t2q.values()))
        for i in range(0, len(qs), 100):
            vals = ' '.join('wd:' + q for q in qs[i:i + 100])
            for r in sparql('SELECT ?x ?a ?b WHERE { VALUES ?x { %s } OPTIONAL { ?x wdt:P580|wdt:P571 ?a } OPTIONAL { ?x wdt:P582|wdt:P576 ?b } }' % vals):
                d = dates.setdefault(qid(r['x']), [set(), set()])
                if r.get('a'):
                    d[0].add(year_of(r['a']))
                if r.get('b'):
                    d[1].add(year_of(r['b']))
    except Exception as ex:
        if offline:
            log('  offline: each row keeps its curated "verified"')
        else:
            log('  Wikidata not reachable, occupations stay unverified:', ex)
        t2q = {}
    out = []
    missing = []
    ohm = {}
    gains = {}
    for r, t in zip(cur['rows'], titles):
        if not offline:
            d = dates.get(t2q.get(t))
            r['verified'] = bool(d and r['from'] // 10000 in d[0] and (r['to'] // 10000 in d[1] if r['to'] != OPEN else not d[1]))
        r['verified'] = bool(r.get('verified'))
        ya, yb = max(r['from'] // 10000, idx['from']), min(r['to'] // 10000, idx['to'])
        on_map = sorted({n for y in range(ya, yb + 1) for n in r['names'] if n in names[y]})
        row = {'label': r['label'], 'n': on_map, 'in': r.get('within', []), 'covers': r.get('covers', []), 'by': r['by'], 'key': r['key'], 'from': r['from'], 'to': r['to'], 'kind': r['kind'],
               'note': r['note'], 'src': r['source'], 'v': r['verified']}
        if r.get('shape'):
            hit = [s for s in shapes.get(r['shape']['cs'], []) if s[0] <= r['shape']['date'] <= s[1]]
            if hit:
                row['shape'] = {'f': hit[0][2], 'id': hit[0][3]}
        if r.get('ohm') and offline:
            if str(r['ohm']) in stored:   # (checked against the row when it was fetched)
                ohm[str(r['ohm'])] = stored[str(r['ohm'])]
                row['shape'] = {'src': 'ohm', 'id': str(r['ohm'])}
                row['n'] = []
            else:
                log('  offline: no stored OpenHistoricalMap outline for', r['label'])
        elif r.get('ohm'):
            g, info = ohm_shape(r['ohm'])
            # the relation's own years must contain the row's years (a row may end earlier: see its note)
            ya_, yb_ = int(info['start'][:4]), int(info['end'][:4])
            if g and ya_ <= r['from'] // 10000 and r['to'] // 10000 <= yb_:
                ohm[str(r['ohm'])] = {'g': g, 'n': info['name'], 'km2': info['km2']}
                row['shape'] = {'src': 'ohm', 'id': str(r['ohm'])}
                row['n'] = []   # drawn from its own outline, never by re-tinting a whole country
            else:
                log('  OpenHistoricalMap relation does not fit the row:', r['label'], info)
        if r.get('cs_gain'):
            g = cs_gain(r['cs_gain'], idx)
            if g:
                sid = r['key'] + '-' + re.sub(r'[^a-z0-9]+', '-', r['label'].lower()).strip('-')
                gains[sid] = {'g': g, 'km2': round(sum(polygon_area_km2(q) for q in polys_of(g))),
                              'from': f"CShapes 2.0, {r['cs_gain']['cs']} from {r['cs_gain']['date']}, less its outline of the day before", 'cut': None}
                row['shape'] = {'src': 'area', 'id': sid}
                row['n'] = []
            else:
                log('  CShapes has no such change:', r['label'], r['cs_gain'])
        if r.get('cs_loss') or r.get('ne'):
            g = cs_loss(r['cs_loss'], idx) if r.get('cs_loss') else ne_shape(r['ne'])
            if g:
                sid = r['key'] + '-' + re.sub(r'[^a-z0-9]+', '-', r['label'].lower()).strip('-')
                src = (f"CShapes 2.0, {r['cs_loss']['cs']} on the day before {r['cs_loss']['date']}, less its outline from that day" if r.get('cs_loss')
                       else f"Natural Earth 1:50m, {r['ne']}")
                gains[sid] = {'g': g, 'km2': round(sum(polygon_area_km2(q) for q in polys_of(g))), 'from': src, 'cut': None}
                row['shape'] = {'src': 'area', 'id': sid}
                row['n'] = []
            else:
                log('  no outline for:', r['label'], r.get('cs_loss') or r.get('ne'))
        if not on_map and 'shape' not in row:
            missing.append(r['label'])
            continue
        out.append(row)
    # the occupied part of a country, from Cliopatria's yearly outline of the occupier cut to the country
    import build_clio
    import yearly
    from geo import clip_geom
    odir = os.path.join(DATA, 'occupations')
    os.makedirs(odir, exist_ok=True)
    for f in os.listdir(odir):
        os.remove(os.path.join(odir, f))
    for sid, doc in gains.items():
        write_json(os.path.join(odir, sid + '.json'), doc)
    clio = None
    n_area = 0
    written = set(gains)
    for ar in cur.get('areas', []):
        if clio is None:
            clio = build_clio.load()['features']
        minus = ohm_of(ar['minus_ohm'])[0] if ar.get('minus_ohm') else None
        prow = sorted((f['properties']['FromYear'], f['properties']['ToYear'], f['geometry']) for f in clio
                      if f['properties']['Name'] == ar['clio'] and f['properties'].get('Type') == 'POLITY' and f.get('geometry'))
        for ov in ar['over']:
            for y in range(max(ov['from'] // 10000, idx['from']), min(ov['to'] // 10000, idx['to']) + 1):
                cy = ov.get('clio_years', {}).get(str(y), y)   # the year of Cliopatria's outline cut for this map year
                pg = next((g for a, b, g in prow if a <= cy <= b), None)
                vic = next((p for p in yearly.year_doc(y) if p['n'] in [ov['name']] + ov.get('alt', [])), None)
                if pg is None or vic is None:
                    continue
                g = clip_geom(pg, vic['g'], minus)
                if g and ov.get('omit'):   # parts the two sources' borders disagree on, each wholly inside a box [w, s, e, n]
                    keep = [q for q in polys_of(g) if not any(all(b[0] <= x <= b[2] and b[1] <= y <= b[3] for x, y, *_ in q[0]) for b in ov['omit'])]
                    g = {'type': 'MultiPolygon', 'coordinates': keep} if keep else None
                km2 = round(sum(polygon_area_km2(q) for q in polys_of(g))) if g else 0
                if km2 < ov.get('min_km2', 15000):
                    continue   # nothing held inside that country in Cliopatria's outline of the year (slivers where the two sources' borders differ)
                sid = f"{ar['key']}-{vic['n'].lower().replace(' ', '-').replace('(', '').replace(')', '')}-{y}"
                while sid in written:   # two parts of one year (an "over" that ends within the year and the next that starts)
                    sid += 'b'
                written.add(sid)
                write_json(os.path.join(odir, sid + '.json'), {'g': g, 'km2': km2, 'from': f"Cliopatria, {ar['clio']} {cy}", 'cut': f"CShapes, {vic['n']} on 1 July {y}"})
                out.append({'label': ov['label'], 'n': [], 'in': [vic['n']], 'covers': ov.get('covers', []), 'quiet': ov.get('quiet', vic['n'] in ov.get('covers', [])),
                            'by': ar['by'], 'key': ar['key'], 'from': max(ov['from'], y * 10000 + 101), 'to': min(ov['to'], y * 10000 + 1231),
                            'kind': ar['kind'], 'note': ov['note'], 'src': ov.get('source') or ar['source'],
                            **({'src2': ov['source2']} if ov.get('source2') else {}), 'v': False,
                            'ds': 'Cliopatria, ' + f'{km2:,}'.replace(',', ' ') + ' km²', 'km2': km2, 'shape': {'src': 'area', 'id': sid},
                            **({'oy': cy} if cy != y else {})})   # the year of the outline, when not the row's own
                n_area += 1
    write_json(path, cur, pretty=True)
    write_json(os.path.join(DATA, 'occupations.json'), {'rows': out})
    write_json(os.path.join(DATA, 'occupation_shapes.json'), ohm)
    log(f'occupations: {len(out)} rows on the maps ({sum(r["v"] for r in out)} verified, {n_area} parts of countries from Cliopatria); not on any map and left out: {missing}')


if __name__ == '__main__':
    main(offline='--offline' in sys.argv)
