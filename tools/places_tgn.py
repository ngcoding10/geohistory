#!/usr/bin/env python3
"""A table of towns from the Getty Thesaurus of Geographic Names (CC0), for placing records of other open datasets
that name a town and a country. It holds the towns the Union List of Artist Names uses as places of birth and
death (the result files tools/open_ulan.py reads: sq_places.raw, sq_towns.raw, sq_english.raw), which reach many
small towns of Europe and the Americas that Natural Earth leaves out:

    python3 -I tools/places_tgn.py DIR tools/curated/places_tgn.json --data data

Rows: names (the Getty's own and its English ones), today's country code at the point, lon, lat.
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern                    # noqa: E402


# what the Getty also has as English names of a place: what its people or their school are called ("born in Roman")
PEOPLES = {'Afghan', 'African', 'Algerian', 'Athenian', 'Bolognese', 'Catalan', 'Congolese', 'Estonian',
           'Florentine', 'Mantuan', 'Modenese', 'Neapolitan', 'Paduan', 'Perugian', 'Pisan', 'Roman', 'Sienese',
           'Slovene', 'Theban', 'Torinese', 'Triestan', 'Tyrian', 'Venetian', 'Veronese', 'Viennese'}


def rows(d, n):
    for r in json.load(open(os.path.join(d, f'sq_{n}.raw'), encoding='utf-8'))['results']['bindings']:
        yield {k: v['value'] for k, v in r.items()}


def main():
    src, out = sys.argv[1], sys.argv[2]
    modern = Modern(sys.argv[sys.argv.index('--data') + 1])
    towns = {r['pl'] for r in rows(src, 'towns')}
    eng = collections.defaultdict(list)
    for r in rows(src, 'english'):
        eng[r['pl']].append(r['name'])
    recs = []
    for r in rows(src, 'places'):
        m = re.match(r'POINT\((-?[\d.]+) (-?[\d.]+)\)', r.get('wkt', ''))
        if not m or r['pl'] not in towns:
            continue
        lo, la = float(m.group(1)), float(m.group(2))
        iso = modern.near(lo, la)
        if not iso:
            continue
        names = list(collections.OrderedDict.fromkeys(
            re.sub(r'\s*\([^)]*\)$', '', n)
            for n in [r['name']] + sorted(eng.get(r['pl'], [])) if n not in PEOPLES))
        recs.append([names, iso, round(lo, 4), round(la, 4)])
    recs.sort(key=lambda a: (a[1], a[0][0], a[2]))
    seen, uniq = set(), []
    for a in recs:
        k = (a[0][0], a[1], a[2], a[3])
        if k not in seen:
            seen.add(k)
            uniq.append(a)
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'source': 'Getty Thesaurus of Geographic Names (CC0), https://data.getty.edu/vocab/sparql: '
                             'the towns of births and deaths in the Union List of Artist Names',
                             'places': uniq}, ensure_ascii=False, separators=(',', ':')) + '\n')
    print(len(uniq), 'towns;', collections.Counter(a[1] for a in uniq).most_common(12))


if __name__ == '__main__':
    main()
