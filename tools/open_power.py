#!/usr/bin/env python3
"""Large power stations from the Global Power Plant Database (World Resources Institute and partners), fetched
with tools/context/fetch_pages.py into DIR as plants.raw from
https://raw.githubusercontent.com/wri/global-power-plant-database/master/output_database/global_power_plant_database.csv:

    python3 -I tools/open_power.py DIR tools/curated/added/open_power.json --data data [--report]

The database is "under a Creative Commons-Attribution 4.0 (CC BY 4.0) license" (the repository's README).

A record ('tp7…') is a station's commissioning year as the database gives it, at the station's point, with its
fuel, the capacity the database lists and its owner. Only whole years are used (for a station built in
stages the database gives a capacity-weighted average, which is no year at all). To keep recent decades readable
the size asked for rises with time: 300 MW and over to 1989, 500 MW and over in the 1990s, 1,000 MW and over
since 2000; nuclear stations of 100 MW and over are all taken. A station is left out where our events already
name it in that year.
"""
import collections
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern    # noqa: E402

FUEL = {'Hydro': 'hydroelectric', 'Coal': 'coal-fired', 'Gas': 'gas-fired', 'Oil': 'oil-fired', 'Nuclear': 'nuclear',
        'Wind': 'wind', 'Solar': 'solar', 'Geothermal': 'geothermal', 'Biomass': 'biomass', 'Petcoke': 'petcoke-fired',
        'Waste': 'waste-burning'}


def ours(data):
    by = collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if e['y'] >= 1880 and not (e['i'].startswith('tp') and e['i'][:3] not in ('tpc', 'tp1', 'tp2')):
                by[e['y']].append((e['l'] + ' ' + (e.get('d') or '')).lower())
    return by


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern, have = Modern(data), ours(data)
    meta = json.load(open(os.path.join(src, 'plants.meta.json'), encoding='utf-8'))
    recs, dup, part, fuels = [], 0, 0, collections.Counter()
    for r in csv.DictReader(open(os.path.join(src, 'plants.raw'), encoding='utf-8', newline='')):
        if not r['commissioning_year'] or r['primary_fuel'] not in FUEL:
            continue
        yf, cap = float(r['commissioning_year']), float(r['capacity_mw'])
        if yf != int(yf):
            part += cap >= 300
            continue
        y = int(yf)
        need = 300 if y < 1990 else 500 if y < 2000 else 1000
        if cap < (100 if r['primary_fuel'] == 'Nuclear' else need) or not 1880 <= y <= 2026:
            continue
        name = ' '.join(r['name'].split())
        base = re.sub(r'\s+(power (station|plant)|nuclear.*|dam|hydro.*|thermal.*|tpp|npp|hpp|ccgt|gres|tes|aes|ges)$', '',
                      name, flags=re.I).strip().lower()
        if len(base) >= 5 and any(re.search(r'\b' + re.escape(base) + r'\b', t) and
                                  re.search(r'power|dam|nuclear|reactor|plant|station', t) for t in have.get(y, ())):
            dup += 1
            continue
        lo, la = round(float(r['longitude']), 3), round(float(r['latitude']), 3)
        fuel = FUEL[r['primary_fuel']]
        capt = f'{cap:,.0f} MW'
        named = re.search(r'power|plant|station', name, flags=re.I)
        label = f'{name} ({fuel}) commissioned ({capt})' if named else f'{name}: {fuel} power station commissioned ({capt})'
        where = r['country_long']
        if where.startswith(('United ', 'Netherlands', 'Philippines', 'Czech Republic', 'Dominican', 'Democratic')):
            where = 'the ' + where
        text = (f'{name}, a {fuel} power station in {where}, was commissioned in {y}, according to the Global Power '
                f'Plant Database, which lists it at {capt}')
        owner = ' '.join(r['owner'].split())
        if owner and not owner[0].isdigit():
            text += f' and names {owner} as its owner'
        text += '.'
        e = {'i': 'tp7' + r['gppd_idnr'], 'y': y, 't': 'economy', 'l': label,
             's': 2 if cap >= 3000 else 1, 'src': meta['url'], 'srcn': 'Global Power Plant Database (World Resources Institute)',
             'ds': 'CC BY 4.0', 'd': text, 'lo': lo, 'la': la, 'g': ['science']}
        mc = modern.near(lo, la)
        if mc:
            e['mc'] = mc
        fuels[fuel] += 1
        recs.append(e)
    recs.sort(key=lambda e: (e['y'], e['i']))
    doc = {'source': 'Global Power Plant Database, https://github.com/wri/global-power-plant-database (CC BY 4.0), '
                     'as tools/open_power.py reads it', 'events': recs}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'stations;', dup, 'already ours;', part, 'large ones with no whole year;', dict(fuels))
    if '--report' in sys.argv:
        print(sorted(collections.Counter(e['y'] // 10 * 10 for e in recs).items()))
        print(collections.Counter(e.get('mc') for e in recs).most_common(15))
        ids = collections.Counter(e['i'] for e in recs)
        print('duplicate ids', [i for i, k in ids.items() if k > 1])


if __name__ == '__main__':
    main()
