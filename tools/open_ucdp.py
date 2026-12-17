#!/usr/bin/env python3
"""Records of organised violence from the UCDP Georeferenced Event Dataset (GED) Global, version 26.1
(Uppsala Conflict Data Program, Uppsala University; CC BY 4.0), fetched with tools/context/fetch_pages.py from
https://ucdp.uu.se/downloads/ged/ged261-csv.zip :

    python3 -I tools/open_ucdp.py ged_zip.raw tools/curated/added/open_ucdp.json --data data [--report]

To cite, as the download page asks: Davies, Pettersson and Öberg, "Organized violence 1989–2025, and violent
political protests", Journal of Peace Research, 2026; Sundberg and Melander, "Introducing the UCDP Georeferenced
Event Dataset", Journal of Peace Research 50(4), 2013.

An event is taken where the dataset's best estimate is 25 deaths or more, its place is known to the town or to
within about 25 km of it (where_prec 1 or 2), and its days fall inside one month. A record ('tpv…') says only what
the row gives, and says that the figures are the programme's estimates. One is left out where our events already
have a battle or an act of violence within about 30 km in the same month (and, where both give a day, within two
days). 'battle' is fighting between two armed sides (the dataset's state-based and non-state violence); 'violence'
is its one-sided violence against civilians.
"""
import collections
import csv
import io
import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern, date_text    # noqa: E402
import calendar                            # noqa: E402

SRC = 'https://ucdp.uu.se/downloads/ged/ged261-csv.zip'
SRCN = 'UCDP Georeferenced Event Dataset (GED) Global, version 26.1'
FIGHT = {'war', 'battle', 'violence', 'revolt'}


def ours(data):
    by = collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if e['y'] >= 1989 and e['t'] in FIGHT and e.get('lo') is not None and e.get('m') and e['i'][:3] != 'tpv':
                by[(e['y'], e['m'])].append((e['lo'], e['la'], e.get('dd')))
    return by


def clean(s):
    return ' '.join((s or '').split()).replace(' ,', ',')


def side(s):
    """'Government of Russia (Soviet Union)' -> 'the Government of Russia (Soviet Union)'."""
    s = clean(s)
    return 'the ' + s if s.startswith('Government of') else s


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern, have = Modern(data), ours(data)
    z = zipfile.ZipFile(src)
    fh = io.TextIOWrapper(z.open(z.namelist()[0]), encoding='utf-8', newline='')
    recs, dup, skipped = [], 0, collections.Counter()
    for r in csv.DictReader(fh):
        try:
            best, low, high = int(r['best']), int(r['low']), int(r['high'])
            lo, la = round(float(r['longitude']), 3), round(float(r['latitude']), 3)
        except ValueError:
            continue
        if best < 25 or r['where_prec'] not in ('1', '2'):
            continue
        a, b = r['date_start'][:10], r['date_end'][:10]
        if not re.match(r'\d{4}-\d\d-\d\d$', a) or not re.match(r'\d{4}-\d\d-\d\d$', b):
            continue
        y, m, d1 = int(a[:4]), int(a[5:7]), int(a[8:])
        if a[:7] != b[:7]:
            skipped['longer than a month'] += 1
            continue
        day = d1 if a == b else None
        if any(abs(o[0] - lo) <= 0.3 and abs(o[1] - la) <= 0.3 and (day is None or o[2] is None or abs(o[2] - day) <= 2)
               for o in have.get((y, m), ())):
            dup += 1
            continue
        place = clean(r['where_coordinates'])
        if not place:
            continue
        country = re.sub(r'\s*\([^)]*\)$', '', clean(r['country']))
        place = clean(re.sub(r'\s*\(near\)', '', place))
        adm = clean(r['adm_1'])
        at = ('at ' if r['where_prec'] == '1' else 'at or near ') + place
        if adm and adm.lower() not in place.lower():
            at += ', ' + adm
        if country and country.lower() not in at.lower():
            at += ', ' + country
        last = int(b[8:])
        when = ('on ' + date_text(y, m, day) if day else f'in {calendar.month_name[m]} {y}'
                if d1 == 1 and last == calendar.monthrange(y, m)[1]
                else f'between {d1} and {last} {calendar.month_name[m]} {y}')
        sa, sb = side(r['side_a']), side(r['side_b'])
        kind = r['type_of_violence']
        if kind == '3':
            t = 'violence'
            label = f'Killings of civilians at {place}'
            d = f'The Uppsala Conflict Data Program records one-sided violence by {sa} against civilians {at}, {when}.'
        else:
            t = 'battle'
            label = f'Fighting at {place}: {clean(r["side_a"])} – {clean(r["side_b"])}'
            d = (f'The Uppsala Conflict Data Program records fighting between {sa} and {sb} {at}, {when}'
                 + (', a conflict between armed groups that are not states' if kind == '2' else '') + '.')
        if len(label) > 110:
            label = 'Fighting at ' + place
        est = f' Its best estimate is {best:,} deaths'
        if low != best or high != best:
            est += f' (between {low:,} and {high:,})'
        try:
            civ = int(r['deaths_civilians'])
        except ValueError:
            civ = 0
        if kind != '3' and civ:
            est += f', {civ:,} of them civilians' if civ > 1 else ', one of them a civilian'
        d += est + '.'
        name = clean(r['conflict_name'])
        if name and ' - ' not in name:      # not just the two sides again
            d += f' The programme files it under “{name}”.'
        e = {'i': 'tpv' + r['id'], 'y': y, 'm': m, 't': t, 'l': label,
             's': 3 if best >= 1000 else 2 if best >= 100 else 1,
             'src': SRC, 'srcn': SRCN, 'ds': 'CC BY 4.0', 'd': d, 'lo': lo, 'la': la,
             'ap': 1 if r['where_prec'] == '1' else 2, 'loc': place}
        if day:
            e['dd'] = day
        mc = modern.near(lo, la)
        if mc:
            e['mc'] = mc
        recs.append(e)
    recs.sort(key=lambda e: (e['y'], e['m'], e.get('dd') or 0, e['i']))
    doc = {'source': SRCN + ', ' + SRC + ' (Uppsala Conflict Data Program, CC BY 4.0), as tools/open_ucdp.py reads it',
           'events': recs}
    with open(out, 'w', encoding='utf-8') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'events;', dup, 'already ours;', dict(skipped))
    if '--report' in sys.argv:
        print(sorted(collections.Counter(e['y'] for e in recs).items()))
        print(collections.Counter(e['t'] for e in recs), collections.Counter(e['s'] for e in recs))
        print(collections.Counter(e.get('mc') for e in recs).most_common(25))


if __name__ == '__main__':
    main()
