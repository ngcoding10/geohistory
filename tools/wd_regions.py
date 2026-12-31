#!/usr/bin/env python3
"""Births, deaths and marriages of the Wikidata passes whose place is a region and not a town.

For many people Wikidata knows only the country, the province, the county or the island where they were born or died
("Normandy", "Mikawa Province", "Kingdom of Hungary", "Atlantic Ocean"), and gives that place one point: its centre
or its capital. On the map such a record looks as exact as one at a town. The passes mark it ('mi' 1), and the site
says under it that it stands at the centre or capital of a country or region and that the exact place is not recorded.

A place is a region when one of its kinds on Wikidata (P31) is the kind of a region (REGION) and none is that of a
town, a building or a site (TOWN): Rhodes, an island and a town, stays as it is. One of less than 100 square km
(P2046) stays too, as a point on a small island or in a city's district is as good as one in a town; but not a state,
a valley or a mountain range (STATE), whose area there is then a slip ("Ilkhanate", 3.75).

    from wd_regions import mark         mark(recs, {record id: Wikidata item of its place}), as a pass writes them
    python3 tools/wd_regions.py         marks the files in tools/curated/added as they are, with the places the
                                        passes left in tools/cache; answers of Wikidata are kept there too
"""
import hashlib
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CACHE, TOOLS, log, qid, sparql   # noqa: E402

REGION = re.compile(
    r"\b(archipelago|area|barony|bay|caliphate|canton|captainc(?:y|ies)|coast|colony|commonwealth|confederation|"
    r"continent|country|count(?:y|ies)|department|dependenc(?:y|ies)|desert|district|division|dominion|duchy|"
    r"dynasty|earldom|emirate|empire|eyalet|geographic|geographical|governorate|group|gulf|headland|highland|"
    r"island|khanate|kingdom|lake|lands?|landscape|lordship|march|mountain range|oblast|ocean|peninsula|plain|"
    r"plateau|polity|possession|prefecture|principality|provinces?|realm|region|regional unit|republic|river|"
    r"sanjak|satrapy|sea|shire|state|strait|sub-?continent|sultanate|territor(?:y|ies)|theme|valley|viceroyalty|"
    r"vilayet|voivodeship)\b", re.I)
TOWN = re.compile(
    r"\b(abbey|archaeological|area of london|bridge|building|cadastral|camp|capital|castle|cathedral|cave|cemetery|"
    r"census-designated|cent(?:er|re)|church|citadel|cities|city|college|colonia|commune|community|comune|convent|"
    r"district of the united kingdom|estate|farm|fort|fortress|garden|hamlet|hermitage|hill|hospital|house|library|"
    r"locality|manor|market|mausoleum|metropolis|(?<!non-)metropolitan|mission|monastery|mosque|municipality|"
    r"museum|neighbou?rhood|oasis|pagoda|palace|parish|park|plantation|polis|populated|port|priory|prison|quarter|"
    r"residence|resort|ruins|school|seat|(?<!human )settlement|shrine|site|square|station|street|suburb|temple|"
    r"tomb|tower|town|university|urban|villa|village|ward)\b", re.I)
STATE = re.compile(r'\b(historical country|colony|empire|eyalet|khanate|kingdom|mountain range|valley)\b', re.I)
SMALL = 100     # square km
PART = 400

PEOPLE = ('early', 'thin', 'world', 'far', 'east', 'modern', 'europe', 'century')
MARRIAGES = {'wd_marriages.json': 'wd_marriages_raw.json', 'wd_modern_marriages.json': 'wd_modern_marriages_raw.json'}


def ask(what, query, places):
    """The rows of a query put about the places, PART of them at a time."""
    qs = sorted(places, key=lambda q: int(q[1:]))
    for k in range(0, len(qs), PART):
        vals = ' '.join('wd:' + q for q in qs[k:k + PART])
        key = hashlib.sha1(vals.encode()).hexdigest()[:16]
        yield from sparql(query.replace('PLACES', f'VALUES ?p {{ {vals} }}'), cache_key=f'wd place {what} {key}')


def wide(places):
    """Those of the places (Wikidata items) that are a region."""
    kinds, area = {}, {}
    for r in ask('kinds', 'SELECT ?p ?c ?cl WHERE { PLACES ?p wdt:P31 ?c . '
                 'OPTIONAL { ?c rdfs:label ?cl . FILTER(lang(?cl) = "en") } }', {p for p in places if p}):
        kinds.setdefault(qid(r['p']), []).append(r.get('cl') or '')
    first = {q for q, ks in kinds.items() if any(map(REGION.search, ks)) and not any(map(TOWN.search, ks))}
    for r in ask('areas', 'SELECT ?p (MAX(?a) AS ?m) WHERE { PLACES '
                 '?p p:P2046/psn:P2046/wikibase:quantityAmount ?a . } GROUP BY ?p', first):
        area[qid(r['p'])] = float(r['m']) / 1e6
    return {q for q in first if area.get(q, SMALL) >= SMALL or any(STATE.search(c) for c in kinds[q])}


def mark(records, place_of):
    """Mark the records whose place is a region, and no other; returns how many."""
    found, n = wide(place_of.values()), Counter()
    for e in records:
        if e.get('lo') is None or not place_of.get(e['i']):
            continue
        was = 'exact' if not e.get('ap') and not e.get('mi') else 'approximate'
        e.pop('ap', None)
        e.pop('mi', None)
        if place_of[e['i']] in found:
            e['mi'] = 1
            n[f'at a region, {was} before'] += 1
        elif was != 'exact':
            n['at a town of a country\'s name'] += 1
    return n


def people_places(name, records):
    with open(os.path.join(CACHE, f'wd_people_{name}_raw.json'), encoding='utf-8') as fh:
        people = json.load(fh)['people']
    return {e['i']: people[e['t']].get('Q' + re.search(r'\d+$', e['i'])[0], {}).get('place') for e in records}


def marriage_places(raw, records):
    with open(os.path.join(CACHE, raw), encoding='utf-8') as fh:
        rows = json.load(fh)['rows']
    of = {frozenset(r[:2]): r[5] for r in rows}
    return {e['i']: of.get(frozenset('Q' + q for q in re.search(r'(\d+)x(\d+)$', e['i']).groups())) for e in records}


def main():
    from wd_names import AT
    from wd_people_early import NAMESAKE
    for f in [f'wd_people_{n}.json' for n in PEOPLE] + list(MARRIAGES):
        path = os.path.join(TOOLS, 'curated', 'added', f)
        with open(path, encoding='utf-8') as fh:
            doc = json.load(fh)
        recs = doc['events']
        of = marriage_places(MARRIAGES[f], recs) if f in MARRIAGES else people_places(f[10:-5], recs)
        # a place put right by hand has its mark there
        of = {i: p for i, p in of.items() if (i[4:5], 'Q' + re.search(r'\d+$', i)[0]) not in NAMESAKE and i not in AT}
        n = mark(recs, of)
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
        log(f'{f}: {len(recs)} records; ' + ', '.join(f'{k}: {v}' for k, v in n.items()))


if __name__ == '__main__':
    main()
