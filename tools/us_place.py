"""The US state, territory or colony at a point on a date: the rule tools/build_events.py (us_state() and colony()
in main()) uses to fill an event's 'c' (name) and 'ci' (id), for tools that work on the built data without the
build's caches (tools/event_patch.py). Reads data/us/states.json and data/us/colonies.json. Keep the two in step.

shore() is for the events that stand just off a state's outline, which the simplified maps draw a little inside the
coast and the great rivers (New York at the tip of Manhattan, Charleston, Santa Barbara): tools/event_patch.py gives
them the state whose shore it is.
"""
import math
import os
import re
from collections import defaultdict

from common import DATA, TOOLS, read_json
from geo import PolyIndex, _seg_d2, decode_geom

SHORE = 8.0       # km from a state's outline within which a point still belongs to it (as geo.near_index())
CLEAR = 2.0       # km by which the next state must be farther away, unless the text or the town's name decides

_S = {}


def _load():
    if _S:
        return _S
    us = read_json(os.path.join(DATA, 'us', 'states.json'))['features']
    by_name = {}
    for f in us:
        p = f['properties']
        if p['id'].endswith('_state'):
            by_name.setdefault(p['n'], p['id'])
    versions = defaultdict(list)    # coarse index by year for speed
    for f in us:
        p = f['properties']
        for yy in range(p['s'] // 10000, p['e'] // 10000 + 1):
            versions[yy].append(f)
    col = read_json(os.path.join(DATA, 'us', 'colonies.json'))
    for f in col['features']:   # rings are stored encoded (build_colonies.py)
        f['geometry'] = decode_geom(f['geometry'])
    _S.update(by_name=by_name, versions=versions, col=col, us_pi={}, col_pi={})
    return _S


def colony(y, m, d, lon, lat):
    s = _load()
    col = s['col']
    date = y * 10000 + (m or 7) * 100 + (d or 1)
    cands = [f for f in col['features'] if f['properties']['s'] <= date <= f['properties']['e']]
    key = tuple(sorted(id(f) for f in cands))
    if key not in s['col_pi']:
        s['col_pi'][key] = PolyIndex([(f['properties']['st'], f['geometry']) for f in cands], cell=2.0)
    st = s['col_pi'][key].lookup(lon, lat)
    if not st:
        return None
    st = 'MA' if st == 'ME' else st
    return col['states'].get(st, st), st.lower() + '_state'


def us_state(y, m, d, lon, lat):
    """(name, id) of the colony (1607 to 2 September 1783) or US state or territory (1763 to 2000) at the point,
    else None."""
    if 1607 <= y and y * 10000 + (m or 7) * 100 + (d or 1) < 17830903:
        if -90 < lon < -60 and 25 < lat < 50:
            return colony(y, m, d, lon, lat)
        return None
    if y < 1763 or y > 2000:
        return None
    s = _load()
    date = y * 10000 + (m or 7) * 100 + (d or 1)
    cands = [f for f in s['versions'].get(y, []) if f['properties']['s'] <= date <= f['properties']['e']]
    key = tuple(sorted(id(f) for f in cands))
    if key not in s['us_pi']:
        s['us_pi'][key] = PolyIndex([(f['properties'], f['geometry']) for f in cands], cell=2.0)
    p = s['us_pi'][key].lookup(lon, lat)
    if not p:
        return None
    name = p['n']
    if p.get('approx') and p['id'] in s['by_name'].values():
        name = next(n for n, i in s['by_name'].items() if i == p['id'])
    return name, p['id']


def _within(index, x, y, km):
    """[(km, key)] of the shapes of a PolyIndex that pass within `km` of a point, the nearest first."""
    kx, deg = math.cos(math.radians(y)), km / 111.2
    pad, c, best = deg / kx, index.cell, {}
    for gx in range(math.floor((x - pad) / c), math.floor((x + pad) / c) + 1):
        for gy in range(math.floor((y - deg) / c), math.floor((y + deg) / c) + 1):
            for i in index.grid.get((gx, gy), ()):
                _, polys, bb = index.items[i]
                if i in best or x < bb[0] - pad or x > bb[2] + pad or y < bb[1] - deg or y > bb[3] + deg:
                    continue
                best[i] = min((_seg_d2(x, y, a[0], a[1], b[0], b[1], kx) for poly in polys for ring in poly
                               for a, b in zip(ring, ring[1:])), default=999)
    return [(math.sqrt(d) * 111.2, index.items[i][0]) for d, i in sorted((d, i) for i, d in best.items())
            if d <= deg * deg]


def _town(name, lon, lat):
    """The state (its code, 'ny') of the town of that name within 25 km (tools/curated/places_us.json), or None."""
    if 'towns' not in _S:
        _S['towns'] = defaultdict(list)
        for town, state, x, y, *_ in read_json(os.path.join(TOOLS, 'curated', 'places_us.json'))['places']:
            _S['towns'][town].append((state.lower(), x, y))
    near = [(math.hypot((x - lon) * math.cos(math.radians(lat)), y - lat) * 111.2, state)
            for state, x, y in _S['towns'].get(name, ())]
    return min(near)[1] if near and min(near)[0] <= 25 else None


def _off(y, m, d, lon, lat):
    """[(km, name, id)] of the states, territories or colonies of a date within SHORE km of a point that none of
    them holds, the nearest first."""
    s = _load()
    date = y * 10000 + (m or 7) * 100 + (d or 1)
    colonial = date < 17830903
    if colonial:
        shapes = [f for f in s['col']['features'] if f['properties']['s'] <= date <= f['properties']['e']]
    else:
        shapes = [f for f in s['versions'].get(y, []) if f['properties']['s'] <= date <= f['properties']['e']]
    index = s['col_pi' if colonial else 'us_pi'].get(tuple(sorted(id(f) for f in shapes)))   # made by us_state()
    out = {}
    for km, key in _within(index, lon, lat, SHORE) if index else ():
        if colonial:
            st = 'MA' if key == 'ME' else key
            what = s['col']['states'].get(st, st), st.lower() + '_state'
        else:
            what = key['n'], key['id']
            if key.get('approx') and key['id'] in s['by_name'].values():
                what = next(n for n, i in s['by_name'].items() if i == key['id']), key['id']
        out.setdefault(what, km)
    return [(km, *what) for what, km in out.items()]


def shore(e):
    """(name, id) of the state, territory or colony off whose outline an event of the USA stands, else None.

    Of those within SHORE km, the one of the town it is placed at ('loc': New York, New York Harbor), or for a
    building ('tpw…': 'loc' is only the nearest town) the one that its text names; else the nearest, if the next one
    is CLEAR km farther away or the text names only that one. None where today's outlines know better: the point
    lies in another state, or nearer to one that the older map does not reach (Tybee Island in Georgia)."""
    y, m, d, lon, lat, building = e['y'], e.get('m'), e.get('dd'), e['lo'], e['la'], e['i'].startswith('tpw')
    if not 1607 <= y <= 2000 or us_state(y, m, d, lon, lat):
        return None
    ways = _off(y, m, d, lon, lat)
    if not ways:
        return None
    same = lambda a, b: a[:2] == b[:2] or (a[:2], b[:2]) == ('ma', 'me')       # Maine before 1820
    now = us_state(2000, 1, 1, lon, lat)
    today = [(0, *now)] if now else _off(2000, 1, 1, lon, lat)
    if today and not any(same(w[2], today[0][2]) for w in ways) and (now or ways[0][0] > today[0][0] + 1):
        return None           # the older map draws the other bank only
    if now:
        ways = [w for w in ways if same(w[2], now[1])]
    text = re.sub(r'\b(Lake Michigan|Delaware (Bay|River)|Washington( County)?(?!,| [ST]))\b', '',
                  e['l'] + '. ' + (e.get('d') or ''))
    base = {i[:2]: n for n, i in _S['by_name'].items()} | {'dc': 'District of Columbia'}     # 'ny' -> 'New York'
    said = {c for c, n in base.items() if re.search(r'(?<!West )\b' + n + r'\b', text)}
    if 'me' in said and y < 1820:
        said.add('ma')
    loc = '' if building else e.get('loc') or ''
    town = loc and (_town(loc, lon, lat) or next((c for c, n in base.items() if (loc + ' ').startswith(n + ' ')),
                                                 None))
    at = [w for w in ways if town and same(w[2], town)]
    named = [w for w in ways if w[2][:2] in said]
    if at:
        pick = at[0]
    elif town and any(same(t[2], town) for t in today):
        pick = ways[0] if not ways[0][2].endswith('_state') else None          # the Mexican Cession for California
    elif len(named) == 1 and (building or (len(ways) > 1 and ways[1][0] < ways[0][0] + CLEAR)):
        pick = named[0]
    elif len(ways) == 1 or ways[1][0] >= ways[0][0] + CLEAR:
        pick = ways[0]
    else:
        pick = None
    if pick and building and said and pick[2][:2] not in said and pick[2].endswith('_state'):
        return None           # the text is about a place in another state
    return pick and pick[1:]
