#!/usr/bin/env python3
"""The dated Roman amphitheatres of the 'roman-amphitheaters' dataset (Sebastian Heath; released into the public
domain with the Unlicense), fetched with tools/context/fetch_pages.py from
https://raw.githubusercontent.com/roman-amphitheaters/roman-amphitheaters/main/roman-amphitheaters.geojson :

    python3 -I tools/open_amph.py amph.raw tools/curated/added/open_amph.json --data data

A record ('tph…') is made for each structure the dataset gives a year of building ('created'); the year is the
dataset's and is marked approximate. One is left out where our events already have an amphitheatre within about
10 km and 30 years. The record says only what the row gives: place, Latin name, period, emperor, seats.
"""
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern    # noqa: E402

SRC = 'https://raw.githubusercontent.com/roman-amphitheaters/roman-amphitheaters/main/roman-amphitheaters.geojson'
SRCN = 'roman-amphitheaters dataset (S. Heath)'
PERIOD = {'republican': 'Republican', 'caesarean': 'Caesarean', 'augustan': 'Augustan',
          'julio-claudian': 'Julio-Claudian', 'neronian': 'Neronian', 'flavian': 'Flavian', 'trajanic': 'Trajanic',
          'hadrianic': 'Hadrianic', 'severan': 'Severan', 'post-severan': 'post-Severan'}


def year_text(y):
    return f'{-y} BC' if y < 0 else f'AD {y}'


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern = Modern(data)
    have = []
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            low = e['l'].lower()
            if -200 <= e['y'] <= 400 and e.get('lo') is not None and e['i'][:3] != 'tph' and e['t'] == 'founding' \
                    and ('amphithea' in low or 'colosseum' in low or 'arena' in low):
                have.append((e['y'], e['lo'], e['la']))
    recs, dup = [], 0
    for f in json.load(open(src, encoding='utf-8'))['features']:
        p = f['properties']
        y = p.get('created')
        if not isinstance(y, int) or y == 0 or not f.get('geometry'):
            continue
        lo, la = round(f['geometry']['coordinates'][0], 3), round(f['geometry']['coordinates'][1], 3)
        if any(abs(h[0] - y) <= 30 and abs(h[1] - lo) <= 0.1 and abs(h[2] - la) <= 0.1 for h in have):
            dup += 1
            continue
        title = ' '.join(p['title'].split()).replace('Amphitheater', 'Amphitheatre')
        latin, country = (p.get('latintoponym') or '').strip(), (p.get('moderncountry') or '').strip()
        text = f'{title}' + (f' (Latin {latin})' if latin and latin.split()[0].lower() not in title.lower() else '')
        if country:
            text += f', in today\'s {country}'
        text += f': the roman-amphitheaters dataset gives about {year_text(y)} for its building'
        per = PERIOD.get(p.get('chronogroup'))
        if per:
            text += f', in its {per} group'
        if p.get('emperor'):
            text += f', under {p["emperor"]}'
        text += '.'
        cap = (p.get('capacity') or {}).get('quantity')
        if isinstance(cap, (int, float)) and cap > 0:
            text += f' It reckons the seats at about {int(round(cap, -2)):,}.'
        if p.get('military'):
            text += ' It marks it as a military amphitheatre.'
        e = {'i': 'tph' + re.sub(r'[^A-Za-z0-9]', '', f['id'])[:40], 'y': y, 't': 'founding',
             'l': f'{title} built', 'dn': 'c. ' + year_text(y), 's': 3 if isinstance(cap, (int, float)) and cap >= 20000 else 2,
             'src': SRC, 'srcn': SRCN, 'ds': 'public domain', 'd': text, 'lo': lo, 'la': la, 'g': ['sport']}
        label = (p.get('label') or '').strip()
        if label:
            e['loc'] = label
        mc = modern.near(lo, la)
        if mc:
            e['mc'] = mc
        wiki = p.get('wikipedia')
        wiki = [wiki] if isinstance(wiki, str) else wiki or []
        en = [w for w in wiki if w.startswith('https://en.wikipedia.org/wiki/')]
        if en:
            e['w'] = urllib.parse.unquote(en[0].split('/wiki/', 1)[1]).replace('_', ' ').split('#')[0].strip()
        recs.append(e)
    recs.sort(key=lambda e: (e['y'], e['i']))
    doc = {'source': SRCN + ', ' + SRC + ' (public domain, the Unlicense), as tools/open_amph.py reads it',
           'events': recs}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'amphitheatres;', dup, 'already ours')


if __name__ == '__main__':
    main()
