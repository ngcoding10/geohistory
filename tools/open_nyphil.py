#!/usr/bin/env python3
"""Concerts away from New York from the New York Philharmonic's Performance History (New York Philharmonic
Shelby White & Leon Levy Digital Archives; CC0), fetched with tools/context/fetch_pages.py from
https://raw.githubusercontent.com/nyphilarchive/PerformanceHistory/master/Programs/json/complete.json :

    python3 -I tools/open_nyphil.py complete.json tools/curated/added/open_nyphil.json --data data [--report]

A record ('tpy…') is made for each day one of the orchestras the archive documents (the New York Philharmonic, the
New York Symphony, the New/National Symphony Orchestra) played outside the five boroughs of New York City, at the
town the archive names ("Tokyo, JAPAN"; the archive gives countries by their present names). It says what the
programme row gives: orchestra, hall, kind of concert, conductor and the composers played. Towns in the United
States come from tools/curated/places_us.json with their state; others from tools/curated/places_ne.json and our
gazetteer inside the country named. A town that cannot be placed is left out.
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern, date_text    # noqa: E402
from open_more import Towns, key, STATES   # noqa: E402

SRC = 'https://raw.githubusercontent.com/nyphilarchive/PerformanceHistory/master/Programs/json/complete.json'
SRCN = 'New York Philharmonic Performance History'
ORCH = {'New York Philharmonic': 'The New York Philharmonic', 'New York Symphony': 'The New York Symphony',
        'New/National Symphony Orchestra': 'The New/National Symphony Orchestra',
        'Stadium-NY Philharmonic': 'The New York Philharmonic'}
NYC = {'Manhattan, NY', 'Brooklyn, NY', 'Bronx, NY', 'Queens, NY', 'Staten Island, NY'}
COUNTRY = {'GERMANY': ['DE'], 'JAPAN': ['JP'], 'CHINA': ['CN', 'HK', 'MO'], 'ENGLAND': ['GB'], 'ITALY': ['IT'],
           'FRANCE': ['FR'], 'CANADA': ['CA'], 'AUSTRIA': ['AT'], 'BRAZIL': ['BR'], 'SWITZERLAND': ['CH'],
           'USSR': ['RU', 'UA', 'BY', 'GE', 'AM', 'AZ', 'LV', 'LT', 'EE', 'KZ', 'UZ'], 'ARGENTINA': ['AR'],
           'SPAIN': ['ES'], 'KOREA': ['KR'], 'SOUTH KOREA': ['KR'], 'SCOTLAND': ['GB'], 'TAIWAN': ['TW'],
           'BELGIUM': ['BE'], 'NETHERLANDS': ['NL'], 'MEXICO': ['MX'], 'GREECE': ['GR'], 'POLAND': ['PL'],
           'LUXEMBOURG': ['LU'], 'SINGAPORE': ['SG'], 'HUNGARY': ['HU'], 'VENEZUELA': ['VE'], 'CHILE': ['CL'],
           'TURKEY': ['TR'], 'SWEDEN': ['SE'], 'AUSTRALIA': ['AU'], 'DENMARK': ['DK'], 'CANARY ISLANDS': ['ES'],
           'COLOMBIA': ['CO'], 'ECUADOR': ['EC'], 'URUGUAY': ['UY'], 'FINLAND': ['FI'], 'CZECH REPUBLIC': ['CZ'],
           'ISRAEL': ['IL'], 'PORTUGAL': ['PT'], 'DOMINICAN REPUBLIC': ['DO'], 'INDIA (BOMBAY)': ['IN'],
           'INDIA': ['IN'], 'PUERTO RICO': ['PR', 'US'], 'THE PHILIPPINES': ['PH'], 'UNITED ARAB EMIRATES': ['AE'],
           'NEW ZEALAND': ['NZ'], 'IRELAND': ['IE'], 'MONACO': ['MC'], 'PERU': ['PE'], 'BOLIVIA': ['BO'],
           'PARAGUAY': ['PY'], 'LEBANON': ['LB'], 'SERBIA': ['RS'], 'NORWAY': ['NO'], 'THAILAND': ['TH'],
           'INDONESIA': ['ID'], 'MALAYSIA': ['MY'], 'SLOVENIA': ['SI'], 'VIETNAM': ['VN'], 'PANAMA': ['PA'],
           'CROATIA': ['HR'], 'MACAU': ['MO', 'CN'], "DEMOCRATIC PEOPLE'S REPUBLIC OF KOREA": ['KP'],
           'LITHUANIA': ['LT']}
NAMES = {'ENGLAND': 'England', 'SCOTLAND': 'Scotland', 'USSR': 'the Soviet Union', 'KOREA': 'South Korea',
         'THE PHILIPPINES': 'the Philippines', 'NETHERLANDS': 'the Netherlands', 'INDIA (BOMBAY)': 'India',
         'UNITED ARAB EMIRATES': 'the United Arab Emirates', 'CZECH REPUBLIC': 'the Czech Republic',
         'DOMINICAN REPUBLIC': 'the Dominican Republic', 'CANARY ISLANDS': 'the Canary Islands',
         "DEMOCRATIC PEOPLE'S REPUBLIC OF KOREA": 'North Korea'}
STATE_NAME = {v.lower(): k for k, v in STATES.items()}
# the archive's spelling of a place -> the one the town tables have
ALIAS = {'Leningrad, USSR': 'Saint Petersburg, USSR', 'Luzerne, SWITZERLAND': 'Lucerne, SWITZERLAND',
         'Singapore': 'Singapore, SINGAPORE', 'Macau': 'Macau, MACAU', 'Calcutta, INDIA': 'Kolkata, INDIA',
         'Berne, SWITZERLAND': 'Bern, SWITZERLAND', 'Muenster, GERMANY': 'Münster, GERMANY',
         'Luebeck, GERMANY': 'Lübeck, GERMANY', 'Thessalonika, GREECE': 'Thessaloniki, GREECE',
         'Vancouver, BC, CANADA': 'Vancouver, CANADA', 'Turku (Abo), FINLAND': 'Turku, FINLAND',
         'Cagliari, SARDINIA, ITALY': 'Cagliari, ITALY', 'Hollywood, CA': 'Los Angeles, CA'}


def person(n):
    """'Kertesz (Kertész), István' -> 'István Kertész'; 'Weber,  Carl  Maria von' -> 'Carl Maria von Weber'."""
    n = ' '.join(n.split())
    if ',' not in n:
        return n
    last, first = (x.strip() for x in n.split(',', 1))
    m = re.search(r'[\[(]([^)\]]+)[\])]', last)
    if m:
        last = m.group(1).strip()
    first = re.sub(r'\s*[\[(][^)\]]*[\])]', '', first).strip()
    suffix = ''
    if ', ' in first:               # 'Strauss, Johann, II'
        first, suffix = first.split(', ', 1)
    return ' '.join(x for x in (first, last, suffix) if x)


def names(xs, most=5):
    xs = list(dict.fromkeys(xs))
    more = len(xs) > most
    xs = xs[:most]
    if more:
        return ', '.join(xs) + ' and others'
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern, towns = Modern(data), Towns(data)
    us = collections.defaultdict(list)
    here = os.path.dirname(os.path.abspath(__file__))
    for city, st, lo, la, pop in json.load(open(os.path.join(here, 'curated', 'places_us.json'),
                                                encoding='utf-8'))['places']:
        us[(key(city), st)].append((pop or 0, lo, la))
    for v in us.values():
        v.sort(reverse=True)

    def place(loc):
        """-> (town, country as written, lon, lat) or None"""
        if ', ' not in loc:
            return None
        shown = loc.split(', ')[0]
        town, where = (x.strip() for x in ALIAS.get(loc, loc).rsplit(', ', 1))
        st = where if re.match(r'[A-Z]{2}$', where) else STATE_NAME.get(where.lower())
        if st and where.upper() not in COUNTRY:
            k = re.sub(r'^(ft|fort) ', 'fort ', re.sub(r'^(st|saint) ', 'st ', key(town)))
            v = us.get((k, st)) or us.get((k.replace('st ', 'saint ', 1), st)) or us.get((k.replace('fort ', 'ft ', 1), st))
            if v:
                return shown.title() if shown.isupper() else shown, STATES.get(st, st), v[0][1], v[0][2]
            pt = towns.point(town, 'US')
            return (shown, STATES.get(st, st), pt[0], pt[1]) if pt and st in ('PR',) else None
        for iso in COUNTRY.get(where.upper(), ()):
            pt = towns.point(town, iso)
            if pt:
                return shown, NAMES.get(where.upper(), where.title()), pt[0], pt[1]
        return None

    days, miss = {}, collections.Counter()
    for p in json.load(open(src, encoding='utf-8'))['programs']:
        orch = ORCH.get(p.get('orchestra'))
        if not orch:
            continue
        works = [w for w in p.get('works', []) if w.get('composerName') or w.get('workTitle')]
        for c in p.get('concerts', []):
            loc = ' '.join((c.get('Location') or '').split())
            if not loc or loc in NYC or loc.startswith('Online') or not re.match(r'\d{4}-\d\d-\d\d', c.get('Date') or ''):
                continue
            got = place(loc)
            if not got:
                miss[loc] += 1
                continue
            k = (c['Date'][:10], loc)
            d = days.setdefault(k, {'orch': orch, 'got': got, 'venues': [], 'kinds': [], 'cond': [], 'comp': [],
                                    'ids': []})
            d['ids'].append(p['programID'])
            if c.get('Venue'):
                d['venues'].append(' '.join(c['Venue'].split()))
            if c.get('eventType'):
                d['kinds'].append(c['eventType'])
            for w in works:
                for x in (w.get('conductorName') or '').split(';'):
                    if x.strip() and 'not conducted' not in x.lower():
                        d['cond'].append(person(x))
                for x in (w.get('composerName') or '').split(' / '):
                    x = person(x)
                    if x and x.lower() not in ('traditional', 'anonymous', 'unspecified', 'unknown', 'anthem', 'various', 'improvisation'):
                        d['comp'].append(x)
    recs = []
    for (day, loc), d in days.items():
        y, m, dd = int(day[:4]), int(day[5:7]), int(day[8:])
        town, country, lo, la = d['got']
        venue = list(dict.fromkeys(d['venues']))
        kinds = list(dict.fromkeys(d['kinds']))
        tour = any(k.startswith('Tour') for k in kinds)
        text = f'{d["orch"]} played in {town}, {country}, on {date_text(y, m, dd)}' + (', on tour' if tour else '')
        if venue and venue[0].lower() not in ('unknown', 'venue unknown'):
            text += f', at {venue[0]}'
        text += '.'
        if kinds and not tour:
            text += f' The orchestra\'s archive files the concert as “{kinds[0]}”.'
        if d['cond']:
            text += f' Conductor: {names(d["cond"], 3)}.'
        if d['comp']:
            text += f' Music by {names(d["comp"])}.'
        e = {'i': 'tpy' + min(d['ids'], key=lambda x: (len(x), x)) + day.replace('-', '')[2:], 'y': y, 'm': m, 'dd': dd,
             't': 'culture', 'l': f'{d["orch"][4:]} plays in {town}',
             's': 2 if tour and country not in STATES.values() else 1,
             'src': SRC, 'srcn': SRCN, 'ds': 'CC0', 'd': text, 'lo': round(lo, 3), 'la': round(la, 3), 'ap': 1,
             'loc': town, 'g': ['music']}
        mc = modern.near(lo, la)
        if mc:
            e['mc'] = mc
        recs.append(e)
    recs.sort(key=lambda e: (e['y'], e['m'], e['dd'], e['i']))
    doc = {'source': SRCN + ' (New York Philharmonic Shelby White & Leon Levy Digital Archives), ' + SRC
                     + ' (CC0), as tools/open_nyphil.py reads it', 'events': recs}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'concert days;', sum(miss.values()), 'concerts left out for want of a point, in', len(miss),
          'places')
    if '--report' in sys.argv:
        print(miss.most_common(60))
        print(sorted(collections.Counter(e['y'] // 10 * 10 for e in recs).items()))
        ids = collections.Counter(e['i'] for e in recs)
        print('duplicate ids', [k for k, v in ids.items() if v > 1][:5])


if __name__ == '__main__':
    main()
