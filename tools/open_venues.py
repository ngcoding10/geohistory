#!/usr/bin/env python3
"""Openings of theatres from open lists of venues, each fetched with tools/context/fetch_pages.py:

    python3 -I tools/open_venues.py --westend west_end_theatres.csv tools/curated/added/open_westend.json --data data

  --westend   "London West End Theatres" (A. Williams, Zenodo, https://doi.org/10.5281/zenodo.19913511, CC BY 4.0),
              https://zenodo.org/records/19913511/files/west_end_theatres.csv -> 'tps…': the year the list gives
              for each theatre's opening, at its point. Seats and the notes on current shows are not used.

One is left out where our events already have a founding that names the theatre within about 2 km in the year or
the years next to it.
"""
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern    # noqa: E402


def foundings(data, y0, y1):
    out = []
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if y0 <= e['y'] <= y1 and e.get('lo') is not None and e['i'][:3] != 'tps':
                out.append((e['y'], e['lo'], e['la'], e['l'].lower()))
    return out


def westend(src, out, data):
    modern = Modern(data)
    have = foundings(data, 1600, 2030)
    url = 'https://zenodo.org/records/19913511/files/west_end_theatres.csv'
    recs, dup = [], 0
    for r in csv.DictReader(open(src, encoding='utf-8-sig', newline='')):
        try:
            y, lo, la = int(r['year_opened']), round(float(r['longitude']), 4), round(float(r['latitude']), 4)
        except ValueError:
            continue
        name = ' '.join(r['name'].split())
        core = re.sub(r"\b(theatre|the)\b", '', name.lower()).strip()
        if any(abs(h[0] - y) <= 1 and abs(h[1] - lo) <= 0.02 and abs(h[2] - la) <= 0.02 and core and core in h[3]
               for h in have):
            dup += 1
            continue
        e = {'i': 'tps' + r['theatre_id'], 'y': y, 't': 'founding', 'l': f'{name} opens (London)', 's': 2,
             'src': url, 'srcn': 'London West End Theatres dataset (A. Williams, Zenodo)', 'ds': 'CC BY 4.0',
             'd': f'{name}, in London\'s West End: the London West End Theatres dataset gives {y} as the year it '
                  f'opened' + (f' and places it at postcode {r["postcode"].strip()}.' if r.get('postcode') else '.')
                  + ' The list names each theatre as it is called today.',
             'lo': lo, 'la': la, 'loc': 'London', 'g': ['stage']}
        mc = modern.near(lo, la)
        if mc:
            e['mc'] = mc
        recs.append(e)
    recs.sort(key=lambda e: (e['y'], e['i']))
    doc = {'source': 'London West End Theatres (A. Williams, 2026), ' + url + ' (CC BY 4.0), as tools/open_venues.py '
                     'reads it', 'events': recs}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'theatres;', dup, 'already ours')


def main():
    data = sys.argv[sys.argv.index('--data') + 1]
    if '--westend' in sys.argv:
        i = sys.argv.index('--westend')
        westend(sys.argv[i + 1], sys.argv[i + 2], data)


if __name__ == '__main__':
    main()
