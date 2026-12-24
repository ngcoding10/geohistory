"""Step 3b: Wikidata links for units of the dated maps (tools/dated_units.py) that tools/link_wikidata.py leaves
unlinked, because their English label is not exactly the name on the map ("Danzig", "Cretan State") or their class is
not one it accepts. tools/curated/dated_links.json names the English Wikipedia article of each; its Wikidata item gives
the description, years and capital, as link_wikidata.py writes them to data/entities.json. A name that already has a
link keeps it.

Usage: python3 tools/link_dated.py [--check]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, TOOLS, log, qid, read_json, sparql, write_json  # noqa: E402
from build_empires import titles_to_q  # noqa: E402
from link_wikidata import year_of  # noqa: E402


def main(check=False):
    links = read_json(os.path.join(TOOLS, 'curated', 'dated_links.json'))['links']
    path = os.path.join(DATA, 'entities.json')
    ents = read_json(path)
    want = {n: t for n, t in links.items() if not (ents.get(n) or {}).get('q')}
    t2q = titles_to_q(want.values())
    missing = sorted(f'{n} ({t})' for n, t in want.items() if t not in t2q)
    if missing:
        log('link_dated: no Wikidata item for', ', '.join(missing))
    qs = sorted({t2q[t] for t in want.values() if t in t2q})
    info = {}
    if qs:
        q = ('SELECT ?x ?d ?a ?b ?c WHERE { VALUES ?x { %s } OPTIONAL { ?x schema:description ?d FILTER(LANG(?d) = "en") } '
             'OPTIONAL { ?x wdt:P571 ?a } OPTIONAL { ?x wdt:P576 ?b } OPTIONAL { ?x wdt:P36 ?k . ?k rdfs:label ?c FILTER(LANG(?c) = "en") } }')
        for r in sparql(q % ' '.join('wd:' + x for x in qs)):
            e = info.setdefault(qid(r['x']), {})
            if r.get('d'):
                e.setdefault('d', r['d'])
            for k, v, pick in (('from', year_of(r.get('a')), min), ('to', year_of(r.get('b')), max)):
                if v is not None:
                    e[k] = pick(v, e[k]) if k in e else v
            if r.get('c'):
                e.setdefault('cap', r['c'])
    first = {}
    for y in range(1886, 2020):
        for r in read_json(os.path.join(DATA, 'dated', 'years', f'{y}.json'))['rows']:
            first.setdefault(r[1], y)
    n = 0
    for name, t in want.items():
        if t in t2q:
            e = dict(info.get(t2q[t], {}))
            if e.get('from') is not None and first.get(name, 9999) < e['from'] - 50:
                e['mod'] = e.pop('from')   # today's state, on the map long before it: a date of its own, as in link_wikidata.py
            ents[name] = {'q': t2q[t], **{k: e[k] for k in ('d', 'from', 'mod', 'to', 'cap') if k in e}, 'w': t}
            n += 1
            log(' ', name, ents[name])
    if n and not check:
        write_json(path, dict(sorted(ents.items())))
    log(f'link_dated: {n} names linked')


if __name__ == '__main__':
    main('--check' in sys.argv)
