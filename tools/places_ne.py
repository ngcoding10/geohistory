#!/usr/bin/env python3
"""tools/curated/places_ne.json: the towns of Natural Earth's populated places (public domain), for placing records
that name a town our own events do not have yet.

    python3 -I tools/places_ne.py NE_PLACES.geojson tools/curated/places_ne.json

NE_PLACES.geojson is ne_10m_populated_places_simple.geojson as fetched from
https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_populated_places_simple.geojson
Rows: [name, ascii name, other names, modern country code, lon, lat, population]. The country code is Natural
Earth's iso_a2, or ours for the three it leaves without one (Kosovo XK, Somaliland SOL, Northern Cyprus CYN).
"""
import json
import sys

NO_ISO = {'Kosovo': 'XK', 'Somaliland': 'SOL', 'Northern Cyprus': 'CYN'}


def main():
    src, out = sys.argv[1], sys.argv[2]
    rows = []
    for f in json.load(open(src, encoding='utf-8'))['features']:
        p = f['properties']
        iso = p.get('iso_a2')
        if not iso or iso == '-99':
            iso = NO_ISO.get(p.get('adm0name'))
        if not iso or not p.get('name'):
            continue
        lo, la = f['geometry']['coordinates'][:2]
        alt = [a.strip() for a in (p.get('namealt') or '').split('|') if a.strip()]
        rows.append([p['name'], p.get('nameascii') or p['name'], alt, iso, round(lo, 3), round(la, 3),
                     int(p.get('pop_max') or 0)])
    rows.sort(key=lambda r: (r[3], r[0], -r[6]))
    doc = {'_note': 'Natural Earth populated places, 1:10m (public domain), from https://raw.githubusercontent.com/'
                    'nvkelso/natural-earth-vector/master/geojson/ne_10m_populated_places_simple.geojson, as '
                    'tools/places_ne.py reads it. Rows: name, ascii name, other names, modern country code, lon, '
                    'lat, population.', 'places': rows}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write('{\n "_note": ' + json.dumps(doc['_note']) + ',\n "places": [\n' +
                 ',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in rows) + '\n ]\n}\n')
    print(len(rows), 'places')


if __name__ == '__main__':
    main()
