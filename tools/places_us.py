#!/usr/bin/env python3
"""tools/curated/places_us.json: the cities of "United States Historical City Populations, 1790-2010" (U.S. Census
Bureau and Erik Steiner, Spatial History Project, Stanford University; the repository calls the data public domain),
for placing records that name a US town without its state.

    python3 -I tools/places_us.py 1790-2010_MASTER.csv tools/curated/places_us.json

The CSV is https://raw.githubusercontent.com/cestastanford/historical-us-city-populations/master/data/1790-2010_MASTER.csv
Rows: [city, state, lon, lat, the largest population of any census]. A city listed twice keeps its larger row.
"""
import csv
import json
import sys


def main():
    src, out = sys.argv[1], sys.argv[2]
    best = {}
    for r in csv.DictReader(open(src, encoding='utf-8-sig', newline='')):
        try:
            la, lo = float(r['LAT'] or r['LAT_BING']), float(r['LON'] or r['LON_BING'])
            top = max(int(float(r[str(y)] or 0)) for y in range(1790, 2011, 10))
        except ValueError:
            continue
        k = (r['City'].strip(), r['ST'].strip())
        if top and k[0] and (k not in best or best[k][4] < top):
            best[k] = [k[0], k[1], round(lo, 3), round(la, 3), top]
    rows = sorted(best.values(), key=lambda r: (r[1], r[0]))
    note = ('United States Historical City Populations, 1790-2010 (U.S. Census Bureau and Erik Steiner, Spatial '
            'History Project, Center for Spatial and Textual Analysis, Stanford University), from https://raw.'
            'githubusercontent.com/cestastanford/historical-us-city-populations/master/data/1790-2010_MASTER.csv, as '
            'tools/places_us.py reads it. Rows: city, state, lon, lat, largest census population.')
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write('{\n "_note": ' + json.dumps(note) + ',\n "places": [\n' +
                 ',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in rows) + '\n ]\n}\n')
    print(len(rows), 'places')


if __name__ == '__main__':
    main()
