#!/usr/bin/env python3
"""A table of towns from the places of the Research Organization Registry's data dump (GeoNames names and
coordinates, CC BY 4.0), for placing records of other open datasets that name a town and a country:

    python3 -I tools/places_ror.py ror_zip.raw tools/curated/places_ror.json

Rows: town (GeoNames' name), country code, lon, lat, number of organisations the registry has there (a rough
measure of the town's size, used to choose between towns of one name in a country).
"""
import collections
import json
import sys
import zipfile


def main():
    src, out = sys.argv[1], sys.argv[2]
    z = zipfile.ZipFile(src)
    name = [i.filename for i in z.infolist() if i.filename.endswith('.json')][0]
    seen = collections.Counter()
    pt = {}
    for o in json.load(z.open(name)):
        for loc in o.get('locations') or []:
            g = loc.get('geonames_details') or {}
            if g.get('name') and g.get('country_code') and g.get('lat') is not None and g.get('lng') is not None:
                k = (g['name'], g['country_code'], loc.get('geonames_id'))
                seen[k] += 1
                pt[k] = (round(float(g['lng']), 4), round(float(g['lat']), 4))
    rows = sorted([k[0], k[1], pt[k][0], pt[k][1], n] for k, n in seen.items())
    doc = {'_note': 'Towns of the Research Organization Registry data dump v2.17 '
                    '(https://zenodo.org/records/25205091; names and coordinates from GeoNames, CC BY 4.0), as '
                    'tools/places_ror.py reads it. Rows: town, country code, lon, lat, organisations there.',
           'places': rows}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, separators=(',', ':')).replace('],[', '],\n[') + '\n')
    print(len(rows), 'towns')


if __name__ == '__main__':
    main()
