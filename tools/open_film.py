#!/usr/bin/env python3
"""Films and series shot in a city, from a city's open list of filming locations, fetched with
tools/context/fetch_pages.py:

    python3 -I tools/open_film.py --sf sf_film.csv tools/curated/added/open_film_sf.json --data data

  --sf   "Film Locations in San Francisco" (San Francisco Film Commission, DataSF; Open Data Commons Public Domain
         Dedication and License), https://data.sfgov.org/resource/yitu-d5am.csv?%24limit=50000 -> 'tpz…': one
         record for each title and release year, at the middle of the places the list gives for it (or the city's
         centre where none has a point). It names the director, the first actors and up to six of the places, as
         the rows give them. The list's "fun facts" are not used.
"""
import collections
import csv
import hashlib
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern    # noqa: E402

SF = (-122.4194, 37.7749)       # the middle of the list's own points, rounded: City Hall's neighbourhood


def clean(s):
    return ' '.join((s or '').split())


def names(xs):
    xs = [x for x in dict.fromkeys(clean(x) for x in xs) if x]
    if not xs:
        return ''
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]


def sf(src, out, data):
    modern = Modern(data)
    url = 'https://data.sfgov.org/resource/yitu-d5am.csv?%24limit=50000'
    titles = collections.OrderedDict()
    for r in csv.DictReader(open(src, encoding='utf-8-sig', newline='')):
        t, y = clean(r['title']), clean(r['release_year'])
        if not t or not y.isdigit() or not 1890 <= int(y) <= 2100:
            continue
        titles.setdefault((t, int(y)), []).append(r)
    recs = []
    for (t, y), rows in titles.items():
        pts = []
        for r in rows:
            try:
                lo, la = float(r['longitude']), float(r['latitude'])
            except (ValueError, TypeError):
                continue
            if -123.2 < lo < -122.0 and 37.4 < la < 38.1:
                pts.append((lo, la))
        lo, la = (statistics.median(p[0] for p in pts), statistics.median(p[1] for p in pts)) if pts else SF
        places = [x for x in dict.fromkeys(clean(r['locations']) for r in rows) if x]
        r0 = rows[0]
        text = f'{t} ({y}) is on the San Francisco Film Commission\'s list of productions shot in the city'
        who = names([r0.get('director')])
        if who:
            text += f', directed by {who}'
        cast = names([r0.get('actor_1'), r0.get('actor_2'), r0.get('actor_3')])
        if cast:
            text += f', with {cast}'
        text += '.'
        if places:
            shown = places[:6]
            text += (f' The list gives {len(places)} filming places' if len(places) > 1 else ' The list gives one filming place') \
                + ': ' + '; '.join(shown) + (', and others.' if len(places) > 6 else '.')
        comp = clean(r0.get('production_company'))
        if comp:
            text += f' Production company: {comp}.'
        e = {'i': 'tpz' + hashlib.sha1(f'{t}|{y}'.encode()).hexdigest()[:10], 'y': y, 't': 'culture',
             'l': f'Filmed in San Francisco: {t} ({y})', 's': 2 if y < 1980 else 1, 'src': url,
             'srcn': 'Film Locations in San Francisco (San Francisco Film Commission, DataSF)',
             'ds': 'public domain (PDDL)', 'd': text, 'lo': round(lo, 4), 'la': round(la, 4), 'ap': 1,
             'loc': 'San Francisco', 'g': ['screen']}
        mc = modern.near(lo, la)
        if mc:
            e['mc'] = mc
        recs.append(e)
    recs.sort(key=lambda e: (e['y'], e['i']))
    doc = {'source': 'Film Locations in San Francisco (San Francisco Film Commission, DataSF), ' + url
                     + ' (Open Data Commons Public Domain Dedication and License), as tools/open_film.py reads it',
           'events': recs}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'titles')


def main():
    data = sys.argv[sys.argv.index('--data') + 1]
    if '--sf' in sys.argv:
        i = sys.argv.index('--sf')
        sf(sys.argv[i + 1], sys.argv[i + 2], data)


if __name__ == '__main__':
    main()
