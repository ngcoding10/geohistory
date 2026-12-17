#!/usr/bin/env python3
"""Central solar eclipses from NASA's Five Millennium Catalog of Solar Eclipses, fetched with
tools/context/fetch_pages.py into DIR from https://eclipse.gsfc.nasa.gov/SEcat5/SE1701-1800.html and the other
century pages (-1999 to 2100), saved as se_*.raw:

    python3 -I tools/open_eclipse.py DIR tools/curated/added/open_eclipses.json --data data [--report]

"Permission is freely granted to reproduce this data when accompanied by an acknowledgment: 'Eclipse Predictions
by Fred Espenak (NASA's GSFC)'" (the catalogue's pages); each record carries the acknowledgment.

A record ('tpd…') is made for each total, annular or hybrid eclipse up to today whose point of greatest eclipse
(the catalogue's latitude and longitude, whole degrees) lies on land of today's map. It gives the kind, the date
(Julian calendar before 15 October 1582, as the catalogue has it), the point, and the duration and path width
where the row has them. The catalogue's years are astronomical (0 is 1 BC, -99 is 100 BC).
"""
import collections
import datetime
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern, date_text    # noqa: E402

MONTHS = {m: i for i, m in enumerate(('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov',
                                      'Dec'), 1)}
KIND = {'T': 'Total', 'A': 'Annular', 'H': 'Hybrid'}
ROW = re.compile(r'^\s*(\d{5})\s+(-?\d{4}) ([A-Z][a-z]{2}) (\d\d)\s+\d\d:\d\d:\d\d\s+-?\d+\s+-?\d+\s+\d+\s+'
                 r'([TAHP])\S*\s+\S+\s+-?[\d.]+\s+[\d.]+\s+(\d+)([NS])\s+(\d+)([EW])\s+\d+\s+(\d+|-)?\s*(\d\dm\d\ds)?')
ACK = "Eclipse Predictions by Fred Espenak (NASA's GSFC)"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern = Modern(data)
    today = datetime.date.today()
    recs, seen, kinds, sea = [], set(), collections.Counter(), 0
    for f in sorted(os.listdir(src)):
        if not re.match(r'se_m?\d+\.raw$', f):
            continue
        meta = json.load(open(os.path.join(src, f[:-4] + '.meta.json'), encoding='utf-8'))
        if meta.get('status') != 200:
            continue
        for line in open(os.path.join(src, f), encoding='utf-8', errors='replace'):
            m = ROW.match(html.unescape(re.sub(r'<[^>]+>', '', line)))
            if not m or m.group(1) in seen:
                continue
            seen.add(m.group(1))
            cat, ay, mon, dd, kind, la, ns, lo, ew, width, dur = m.groups()
            if kind not in KIND or mon not in MONTHS:
                continue
            ay, mo, dd = int(ay), MONTHS[mon], int(dd)
            y = ay if ay > 0 else ay - 1
            if (ay, mo, dd) > (today.year, today.month, today.day):
                continue
            la, lo = int(la) * (1 if ns == 'N' else -1), int(lo) * (1 if ew == 'E' else -1)
            mc = modern.iso(lo, la)
            if not mc:
                sea += 1
                continue
            when = f'{dd} {["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][mo]} ' + (f'{-y} BC' if y < 0 else str(y))
            point = f'{abs(la)}°{"N" if la >= 0 else "S"} {abs(lo)}°{"E" if lo >= 0 else "W"}'
            what = KIND[kind].lower()
            text = (f'{KIND[kind]} solar eclipse of {when}: NASA\'s Five Millennium Catalog of Solar Eclipses puts the '
                    f'point of greatest eclipse at {point}')
            if dur:
                mins, secs = int(dur[:2]), int(dur[3:5])
                text += (f', where the {"total" if kind == "T" else "annular" if kind == "A" else "central"} phase '
                         f'lasted {mins} min {secs} s')
            if width and width != '-':
                text += f'; the path was {int(width)} km wide there'
            text += '. The eclipse was seen along a long path, of which this is one point.'
            if (ay, mo, dd) < (1582, 10, 15):
                text += ' The date is in the Julian calendar.'
            e = {'i': 'tpd' + cat, 'y': y, 'm': mo, 'dd': dd, 't': 'other',
                 'l': f'{KIND[kind]} solar eclipse, greatest at {point}',
                 's': 2 if kind == 'T' and dur and int(dur[:2]) >= 4 else 1, 'src': meta['url'],
                 'srcn': 'Five Millennium Catalog of Solar Eclipses',
                 'ds': ACK, 'd': text, 'lo': lo, 'la': la, 'mc': mc,
                 'g': ['science']}
            kinds[what] += 1
            recs.append(e)
    recs.sort(key=lambda e: (e['y'], e['m'], e['dd'], e['i']))
    doc = {'source': "NASA's Five Millennium Catalog of Solar Eclipses, https://eclipse.gsfc.nasa.gov/SEcat5/ ("
                     + ACK + '), as tools/open_eclipse.py reads it', 'events': recs}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'eclipses on land;', sea, 'with the point at sea;', len(seen), 'catalogue rows;', dict(kinds))
    if '--report' in sys.argv:
        print(sorted(collections.Counter(e['y'] // 500 * 500 for e in recs).items()))


if __name__ == '__main__':
    main()
