#!/usr/bin/env python3
"""Works dated to one year, with the city the record gives, from The Metropolitan Museum of Art's Open Access
data (CC0), fetched with tools/context/fetch_pages.py into DIR as met_objects.raw (see tools/open_met.py):

    python3 -I tools/open_met_works.py DIR tools/curated/added/open_met_works.json --data data [--report]

Taken ('tp5o…'): an object whose begin and end years are the same and whose date reads as that one year
("1783", "dated 1460", not "ca. 1580" or "1425–1450"), with a city the town lookup of tools/open_met.py can place
(the first city named; none with "probably" or "possibly"). Musical instruments are filed under music, books
under books, the rest under art. Copies of one work (same title, maker, year and city) count once. At most
YEAR_CAP a year, CITY_CAP of one city and MAKER_CAP of one maker in a year; the Museum's highlights and
timeline works first. The text gives what the record gives: title, kind, makers (not a sitter, subject or dedicatee), city, date,
department.
"""
import collections
import csv
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern                          # noqa: E402
from open_more import Towns, key                      # noqa: E402
from open_met import resolver, URL, SRCN              # noqa: E402

YEAR_CAP, CITY_CAP, MAKER_CAP = 40, 8, 3
DATE = re.compile(r'(?:dated |published )?(\d{3,4})', re.I)
NOT_MAKER = {'sitter', 'subject', 'subject of book', 'dedicatee', 'patron', 'collector', 'former attribution',
             'retailer', 'purveyor', 'source', 'photo source', 'patentee'}
NOT_CITY = re.compile(r'\b(probably|possibly|likely|perhaps|or|near|region|area|district|province)\b|\?', re.I)


def plain(s):
    """One-spaced text without the combining half marks some romanizations carry (t︠s︡)."""
    return ' '.join(re.sub('[\ufe20-\ufe2f]', '', s or '').split())


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern, towns = Modern(data), Towns(data)
    point = resolver(towns)
    csv.field_size_limit(10 ** 9)
    stats, pool, seen = collections.Counter(), collections.defaultdict(list), set()
    for row in csv.DictReader(open(os.path.join(src, 'met_objects.raw'), encoding='utf-8-sig', newline='')):
        b, e = row['Object Begin Date'].strip(), row['Object End Date'].strip()
        city = plain(row['City'].split('|')[0].split(':')[0]).rstrip('.,;')
        if b != e or not city:
            continue
        m = DATE.fullmatch(' '.join(row['Object Date'].split()))
        if not m or m.group(1) != b:
            stats['date not one plain year'] += 1
            continue
        y = int(b)
        if NOT_CITY.search(city) or len(city) > 40:
            stats['city uncertain'] += 1
            continue
        country = row['Country'].split('|')[0].strip()
        state = row['State'].split('|')[0].strip()
        nat = row['Artist Nationality'].split('|')[0].strip()
        pt = None
        for text in ([f'{city}, {state}'] if state else []) + ([f'{city}, {country}'] if country else []) + [city]:
            pt = point(text, nat)
            if pt:
                break
        if not pt:
            stats['city not found'] += 1
            continue
        title = plain(row['Title'])
        kind = plain(row['Object Name'].split('|')[0])
        names, roles = row['Artist Display Name'].split('|'), row['Artist Role'].split('|')
        if len(roles) != len(names):
            roles = [''] * len(names)
        makers = list(dict.fromkeys(plain(n) for n, r in zip(names, roles)
                                    if n.strip() and r.strip().lower() not in NOT_MAKER))
        if not title and not kind:
            continue
        sig = (key(title), key(makers[0]) if makers else '', y, key(city))
        if sig in seen:
            stats['copy of a work already taken'] += 1
            continue
        seen.add(sig)
        dep = row['Department']
        low = (kind + ' ' + row['Classification']).lower()
        g = ['music'] if dep == 'Musical Instruments' else ['books'] if dep == 'The Libraries' or re.search(r'\bbooks?\b', low) else ['art']
        name = title or kind
        if len(name) > 90:
            name = name[:88].rsplit(' ', 1)[0] + '…'
        by = (makers[0] if len(makers) == 1 else f'{makers[0]} and others') if makers else ''
        made = row['Geography Type'].split('|')[0].strip().lower()
        where = city + (f', {state}' if state else f', {country}' if country and country.lower() not in city.lower() else '')
        d = name + (f' ({kind.lower()})' if kind and kind.lower() != name.lower() else '')
        if makers:
            d += ' by ' + (', '.join(makers[:4]) + (f' and {len(makers) - 4} more' if len(makers) > 4 else ''))
        d += (f': made in {where} in {y}' if made == 'made in' else f'; The Metropolitan Museum of Art records it at {where} in {y}')
        d += f' (object date “{" ".join(row["Object Date"].split())}”, {dep}).'
        hl = row['Is Highlight'] == 'True' or row['Is Timeline Work'] == 'True'
        rec = {'i': 'tp5o' + row['Object ID'].strip(), 'l': f'{name}' + (f' by {by}' if by else '') + f' ({city})',
               'y': y, 't': 'culture', 's': 2 if hl else 1, 'd': d, 'lo': round(pt[0], 3), 'la': round(pt[1], 3),
               'loc': city, 'g': g, 'src': URL, 'srcn': SRCN, 'ds': 'CC0'}
        rank = (0 if hl else 1, 0 if makers else 1, hashlib.sha1(row['Object ID'].encode()).hexdigest())
        pool[y].append((rank, key(city), key(makers[0]) if makers else rec['i'], rec))
    recs = []
    for y, rows in pool.items():
        rows.sort(key=lambda r: r[0])
        c, mk, took = collections.Counter(), collections.Counter(), 0
        for rank, ck, mkey, rec in rows:
            if took < YEAR_CAP and c[ck] < CITY_CAP and mk[mkey] < MAKER_CAP:
                c[ck] += 1
                mk[mkey] += 1
                took += 1
                recs.append(rec)
        stats['works'] += took
        stats['over the caps'] += len(rows) - took
    mc_of = {}
    for r in recs:
        k = (round(r['lo'], 1), round(r['la'], 1))
        if k not in mc_of:
            mc_of[k] = modern.near(r['lo'], r['la'])
        if mc_of[k]:
            r['mc'] = mc_of[k]
    ids = collections.Counter(r['i'] for r in recs)
    recs = [r for r in recs if ids[r['i']] == 1]
    recs.sort(key=lambda r: (r['y'], r['i']))
    if '--report' in sys.argv:
        print(collections.Counter(tuple(r['g']) for r in recs))
        print(collections.Counter(r['loc'] for r in recs).most_common(20))
        for r in recs[:: max(1, len(recs) // 25)]:
            print(r['y'], '|', r['l'], '|', r['d'], '|', r.get('mc'), r['g'])
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'source': 'The Metropolitan Museum of Art Open Access (CC0), as tools/open_met_works.py '
                                       'reads it', 'events': recs}, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'records;', ', '.join(f'{k} {v}' for k, v in stats.items()))


if __name__ == '__main__':
    main()
