#!/usr/bin/env python3
"""Landfalls of tropical storms and hurricanes from HURDAT2, the U.S. National Hurricane Center's best-track
database, fetched with tools/context/fetch_pages.py into DIR as atl.raw (Atlantic, from 1851) and nepac.raw
(north-east and north-central Pacific, from 1949) from https://www.nhc.noaa.gov/data/hurdat/:

    python3 -I tools/open_hurricanes.py DIR tools/curated/added/open_hurricanes.json --data data [--report]

"The information on National Weather Service (NWS) Web pages are in the public domain, unless specifically noted
otherwise" (https://www.weather.gov/disclaimer, which the data page links to).

A record ('tp9…') is one row the database marks as a landfall ('L') of a system that is then a hurricane, a
tropical storm or a subtropical storm: the day (UTC), the point to a tenth of a degree, the highest sustained wind
in knots and the lowest central pressure where the row has one. Nothing else is said: no category, damage or
deaths. A landfall is left out where our events already have that named storm in that year, or (for a storm with
no name) a hurricane or storm event of ours within about 300 km in the same month.
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern, date_text    # noqa: E402

KIND = {'HU': 'hurricane', 'TS': 'tropical storm', 'SS': 'subtropical storm'}
BASIN = {'atl': 'Atlantic', 'nepac': 'north-east and north-central Pacific'}


def ours(data):
    """Our own events (not the added datasets'): {year: [(month, lon, lat, text)]}"""
    by = collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if e['y'] < 1851 or (e['i'].startswith('tp') and e['i'][:3] not in ('tpc', 'tp1', 'tp2')):
                continue
            text = (e['l'] + ' ' + (e.get('d') or '')).lower()
            if re.search(r'\b(hurricane|tropical storm|cyclone)\b', text):
                by[e['y']].append((e.get('m') or 0, e.get('lo'), e.get('la'), text))
    return by


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern, have = Modern(data), ours(data)
    recs, dup, kinds, sea = [], 0, collections.Counter(), 0
    for part in ('atl', 'nepac'):
        raw = os.path.join(src, part + '.raw')
        if not os.path.exists(raw):
            continue
        meta = json.load(open(os.path.join(src, part + '.meta.json'), encoding='utf-8'))
        if meta.get('status') != 200:
            continue
        sid = name = None
        n = collections.Counter()
        for line in open(raw, encoding='utf-8', errors='replace'):
            c = [x.strip() for x in line.split(',')]
            if re.match(r'[A-Z]{2}\d{6}$', c[0]):
                sid, name = c[0], c[1]
                continue
            if len(c) < 8 or c[2] != 'L' or c[3] not in KIND or not re.match(r'\d{8}$', c[0]):
                continue
            y, m, dd = int(c[0][:4]), int(c[0][4:6]), int(c[0][6:8])
            la = float(c[4][:-1]) * (1 if c[4][-1] == 'N' else -1)
            lo = float(c[5][:-1]) * (-1 if c[5][-1] == 'W' else 1)
            if lo < -180:
                lo += 360
            wind, pres = int(c[6]), int(c[7])
            named = name not in ('UNNAMED', '')
            nm = name.title() if named else None
            if named and any(re.search(r'\b' + re.escape(nm.lower()) + r'\b', t[3]) for t in have.get(y, ())):
                dup += 1
                continue
            if not named and any(t[0] == m and t[1] is not None and abs(t[1] - lo) <= 3 and abs(t[2] - la) <= 3
                                 for t in have.get(y, ())):
                dup += 1
                continue
            mc = modern.near(lo, la)
            if not mc:
                sea += 1
            kind = KIND[c[3]]
            what = (f'{kind.capitalize()} {nm}' if named else f'An unnamed {kind}')
            point = f'{abs(la):.1f}°{"N" if la >= 0 else "S"} {abs(lo):.1f}°{"E" if lo >= 0 else "W"}'
            n[sid] += 1
            text = (f'{what} made landfall at {point} on {date_text(y, m, dd)} (UTC), as the U.S. National Hurricane '
                    f"Center's best-track database of the {BASIN[part]} (HURDAT2) records it (storm {sid})")
            if wind > 0:
                text += f', with highest sustained winds of {wind} knots (about {round(wind * 1.852 / 5) * 5} km/h)'
            if pres > 0:
                text += f' and a lowest central pressure of {pres} millibars' if wind > 0 else \
                        f', with a lowest central pressure of {pres} millibars'
            text += '.'
            e = {'i': f'tp9{sid}{chr(96 + n[sid])}', 'y': y, 'm': m, 'dd': dd, 't': 'disaster',
                 'l': (f'{kind.capitalize()} {nm} makes landfall' if named
                       else f'{kind.capitalize()} makes landfall at {point}'),
                 's': 2 if wind >= 100 else 1, 'src': meta['url'],
                 'srcn': 'HURDAT2 best-track database (U.S. National Hurricane Center)', 'ds': 'public domain',
                 'd': text, 'lo': round(lo, 2), 'la': round(la, 2)}
            if mc:
                e['mc'] = mc
            kinds[kind] += 1
            recs.append(e)
    recs.sort(key=lambda e: (e['y'], e['m'], e['dd'], e['i']))
    doc = {'source': "HURDAT2, the U.S. National Hurricane Center's best-track database, "
                     'https://www.nhc.noaa.gov/data/hurdat/ (public domain), as tools/open_hurricanes.py reads it',
           'events': recs}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'landfalls;', dup, 'already ours;', sea, 'with no country at the point;', dict(kinds))
    if '--report' in sys.argv:
        print(sorted(collections.Counter(e['y'] // 25 * 25 for e in recs).items()))
        print(collections.Counter(e.get('mc') for e in recs).most_common(12))
        ids = collections.Counter(e['i'] for e in recs)
        print('duplicate ids', [i for i, k in ids.items() if k > 1])


if __name__ == '__main__':
    main()
