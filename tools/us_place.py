"""The US state, territory or colony at a point on a date: the rule tools/build_events.py (us_state() and colony()
in main()) uses to fill an event's 'c' (name) and 'ci' (id), for tools that work on the built data without the
build's caches (tools/event_patch.py). Reads data/us/states.json and data/us/colonies.json. Keep the two in step.
"""
import os
from collections import defaultdict

from common import DATA, read_json
from geo import PolyIndex, decode_geom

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
