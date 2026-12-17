#!/usr/bin/env python3
"""Foundings of universities, institutes, hospitals, libraries, museums and other organisations, from the data dump
of the Research Organization Registry (ROR), fetched with tools/context/fetch_pages.py:

    python3 -I tools/open_ror.py ROR.zip tools/curated/added/open_ror.json --data data [--report]

ROR.zip is https://zenodo.org/records/25205091/files/v2.17-2026-12-14-ror-data.zip (CC0; "Location data in ROR
comes from GeoNames and is licensed under a Creative Commons Attribution 4.0 license"). The zip's JSON is read in
place; nothing is unpacked.

Taken: every record with a year of establishment and a place that is not withdrawn, if
  - the year is before 1900, or
  - the year is before 1950 and it is an education institution or an archive (ROR's type for libraries and
    museums), or
  - the record links an English Wikipedia article.
A company with a parent in the registry ("Amgen (Switzerland)") is left out: such a record carries its parent's
year; the country ROR adds to a company's name is dropped. A record is the organisation's founding in that year, at the point ROR gives for its town. One is left out where
our events already have a founding of the same name in the year near the point. Ids are 'tpr' + the ROR id.
"""
import collections
import datetime
import json
import os
import re
import sys
import urllib.parse
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern          # noqa: E402

SRC = 'https://zenodo.org/records/25205091/files/v2.17-2026-12-14-ror-data.zip'
KIND = {'education': 'an education institution', 'healthcare': 'a healthcare organisation', 'company': 'a company',
        'archive': 'an archive, library or museum', 'facility': 'a research facility',
        'government': 'a government body', 'nonprofit': 'a non-profit organisation', 'funder': 'a funder',
        'other': 'an organisation'}


def our_foundings(data):
    by = collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if e['i'].startswith('tpr') or e.get('lo') is None or e['t'] not in ('founding', 'culture', 'other'):
                continue
            by[e['y']].append((e['lo'], e['la'], e['l'].lower()))
    return by


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern, have = Modern(data), our_foundings(data)
    z = zipfile.ZipFile(src)
    name = [i.filename for i in z.infolist() if i.filename.endswith('.json')][0]
    now = datetime.date.today().year
    recs, dup, kinds = [], 0, collections.Counter()
    for o in json.load(z.open(name)):
        y = o.get('established')
        loc = (o.get('locations') or [{}])[0].get('geonames_details') or {}
        if not isinstance(y, int) or not 1 <= y <= now or o.get('status') == 'withdrawn' or loc.get('lat') is None:
            continue
        types = [t for t in o.get('types', []) if t != 'funder'] or o.get('types', []) or ['other']
        wiki = [l['value'] for l in o.get('links', []) if l.get('type') == 'wikipedia'
                and l.get('value', '').startswith('https://en.wikipedia.org/wiki/')]
        if not (y < 1900 or (y < 1950 and {'education', 'archive'} & set(types)) or wiki):
            continue
        shown = next((n['value'] for n in o['names'] if 'ror_display' in n['types']), None)
        if not shown:
            continue
        if types[0] == 'company' and any(r.get('type') == 'parent' for r in o.get('relationships', [])):
            continue        # a company's branch ("Amgen (Switzerland)") carries its parent's year
        shown_lang = next((n.get('lang') for n in o['names'] if 'ror_display' in n['types']), None)
        eng = next((n['value'] for n in o['names'] if n.get('lang') == 'en' and 'label' in n['types']), None)
        title = ' '.join((eng if eng and shown_lang not in (None, 'en') else shown).split())
        native = ' '.join(shown.split())
        if types[0] == 'company':       # ROR names a company with its country: "Pfizer (United States)"
            title, native = (re.sub(r'\s*\([A-Z][^()]*\)$', '', x) or x for x in (title, native))
        lo, la = round(float(loc['lng']), 3), round(float(loc['lat']), 3)
        low = title.lower()
        if any(abs(a[0] - lo) <= 1.0 and abs(a[1] - la) <= 1.0 and (low in a[2] or native.lower() in a[2])
               for a in have.get(y, ())):
            dup += 1
            continue
        town, country = loc.get('name') or '', loc.get('country_name') or ''
        kind = KIND.get(types[0], 'an organisation')
        place = ', '.join(p for p in (town, country) if p)
        d = f'{title}' + (f' ({native})' if native != title else '') + f', {kind}' + ((' the registry places' if types[0] == 'company' else '') + f' in {place}' if place else '')
        d += f': the Research Organization Registry gives {y} as the year it was established.'
        if o.get('status') == 'inactive':
            d += ' The registry marks it as no longer active.'
        e = {'i': 'tpr' + o['id'].rsplit('/', 1)[-1], 'y': y, 't': 'founding',
             'l': f'{title} founded' + (f' ({town})' if town and town.lower() not in low and types[0] != 'company' else ''),
             's': 3 if y < 1800 and wiki and 'education' in types else 2 if wiki or y < 1800 else 1,
             'src': SRC, 'srcn': 'Research Organization Registry (ROR) data, v2.17', 'ds': 'CC0; places from GeoNames, CC BY 4.0',
             'd': d, 'lo': lo, 'la': la, 'ap': 1}
        if town:
            e['loc'] = town
        mc = modern.near(lo, la) or loc.get('country_code')
        if mc:
            e['mc'] = mc
        if wiki:
            w = urllib.parse.unquote(wiki[0].split('/wiki/', 1)[1]).replace('_', ' ').split('#')[0].strip()
            if w:
                e['w'] = w
        kinds[types[0]] += 1
        recs.append(e)
    recs.sort(key=lambda e: (e['y'], e['i']))
    doc = {'source': 'Research Organization Registry (ROR) data dump v2.17 of 14 December 2026, ' + SRC + ' (CC0; '
                     'location data from GeoNames, CC BY 4.0), as tools/open_ror.py reads it', 'events': recs}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'foundings;', dup, 'already ours;', dict(kinds))
    if '--report' in sys.argv:
        c = collections.Counter(e['y'] // 10 * 10 for e in recs)
        print(sorted(c.items()))


if __name__ == '__main__':
    main()
