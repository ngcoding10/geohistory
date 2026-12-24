"""Yearly border maps: data/dated for 1886-2019 (tools/dated_units.py), Cliopatria for 3400 BC-1885 (stored at change years). One place to ask "which map
covers this year, and what is on it" for event placement, the audit and the ruled-by history. Years after 2019
show its last map (1 July 2019), as in the app (js/data.js snapshotFor): the newest sketch map, of 2010, is out of date
there (Zaire, no South Sudan)."""
import os
from common import DATA, read_json

_R = {}


def ranges():
    if not _R:
        for src in ('dated', 'clio'):
            p = os.path.join(DATA, src, 'index.json')
            if os.path.exists(p):
                i = read_json(p)
                _R[src] = (i['from'], i['to'])
    return _R


def _last(y):
    """y, or the last dated year for a year after it."""
    cs = ranges().get('dated')
    return cs[1] if cs and y > cs[1] else y


def source(y):
    y = _last(y)
    for src, (a, b) in ranges().items():
        if a <= y <= b:
            return src
    return None


def year_doc(y):
    """[{n, p, s, a, g}] for a year with a yearly map, else None."""
    y = _last(y)
    src = source(y)
    if src == 'dated':
        import build_dated
        return build_dated.year_doc(y)
    if src == 'clio':
        import build_clio
        return build_clio.year_doc(y)
    return None


def map_key(y):
    """A key that is the same for every year sharing one stored map (Cliopatria stores change years only)."""
    y = _last(y)
    src = source(y)
    if src == 'clio':
        import build_clio
        return ('clio', build_clio.stored_year(y, build_clio._cache()[2]))
    return (src, y) if src else None
