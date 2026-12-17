#!/usr/bin/env python3
"""Much-cited papers and books of each year, from OpenAlex ("Our complete dataset is free under the CC0 license",
https://raw.githubusercontent.com/ourresearch/openalex-docs/main/README.md), placed at the town of an author's
institution as the Research Organization Registry gives it:

    python3 -I tools/open_openalex.py DIR ROR.zip tools/curated/added/open_openalex.json --data data [--report]

DIR holds the answers of the OpenAlex works API, fetched with tools/context/fetch_pages.py (articles, books and
book chapters, not retracted, most cited first):

  gYEAR.raw     the 100 most-cited works of the year (1900-2025)
  cXXYEAR.raw   the 6 most-cited works of the year with an author at an institution of country XX (1950-2025)

ROR.zip is the registry's data dump (see tools/open_ror.py; CC0, places from GeoNames, CC BY 4.0).

Taken, each year: the GLOBAL_CAP most-cited works of the year, placed at the first author's institution (the
first author with an institution in the registry); and, for each country, the COUNTRY_CAP most-cited works with
an author there that are not already taken, placed at the first institution of that country among the authors,
each with at least MIN_CITED citations. At most TOWN_CAP works a year in one town (the ten most-cited of the
year are always taken). A work with no institution in the registry, or a title that is not one (an index, a
list of contents, an erratum), or a book of conference papers is left out. Ids are 'tpoa' + the OpenAlex work number.
"""
import collections
import html
import json
import os
import re
import sys
import unicodedata
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern          # noqa: E402

GLOBAL_CAP, COUNTRY_CAP, TOWN_CAP, MIN_CITED = 40, 3, 3, 25
SRCN = 'OpenAlex'
DS = 'CC0; places from the Research Organization Registry (CC0) and GeoNames (CC BY 4.0)'
NOT_TITLE = re.compile(r'^(index|contents|table of contents|erratum|errata|corrigendum|editorial|preface|foreword|'
                       r'introduction|book reviews?|reviews?|notes|abstracts?|front matter|back matter|'
                       r'list of .*|in this issue|announcements?|news|correspondence|letters?)\.?$', re.I)
PROCEEDINGS = re.compile(r'\b(proceedings|conference|symposium|workshop|congress)\b', re.I)   # a book of papers
MONTHS = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
          'November', 'December')


def clean(t):
    t = html.unescape(re.sub(r'<[^>]+>', '', t or ''))
    t = ''.join(c for c in t if unicodedata.category(c) != 'So')           # emoji and other pictures
    return ' '.join(t.split()).strip(' .')


def ror_places(path):
    """{ror id: (lon, lat, town, country code)}"""
    z = zipfile.ZipFile(path)
    name = [i.filename for i in z.infolist() if i.filename.endswith('.json')][0]
    out = {}
    for o in json.load(z.open(name)):
        loc = (o.get('locations') or [{}])[0].get('geonames_details') or {}
        if loc.get('lat') is None or o.get('status') == 'withdrawn':
            continue
        out[o['id']] = (round(float(loc['lng']), 3), round(float(loc['lat']), 3), loc.get('name') or '',
                        loc.get('country_code') or '')
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, rorzip, out = args[0], args[1], args[2]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern, ror = Modern(data), ror_places(rorzip)
    stats = collections.Counter()
    glob = collections.defaultdict(list)          # year -> [(work, url)] most cited first
    by_country = collections.defaultdict(list)    # (year, cc) -> [(work, url)]
    for f in sorted(os.listdir(src)):
        m = re.match(r'(?:g|c([A-Z]{2}))(\d{4})\.raw$', f)
        if not m:
            continue
        meta = json.load(open(os.path.join(src, f[:-4] + '.meta.json'), encoding='utf-8'))
        if meta.get('status') != 200:
            continue
        try:
            res = json.load(open(os.path.join(src, f), encoding='utf-8'))['results']
        except Exception:
            stats['unreadable answer'] += 1
            continue
        y = int(m.group(2))
        rows = [(w, meta['url']) for w in res if w.get('publication_year') == y]
        if m.group(1):
            by_country[(y, m.group(1))] = rows
        else:
            glob[y] = rows

    def where(w, cc=None):
        """(institution, (lon, lat, town, cc), first author?) of the work's first author, or of its first author
        at an institution of country cc"""
        for k, a in enumerate(w.get('authorships') or []):
            for inst in a.get('institutions') or []:
                if cc and inst.get('country_code') != cc:
                    continue
                p = ror.get(inst.get('ror') or '')
                if p:
                    return clean(inst.get('display_name')), p, k == 0
        return None

    recs, taken = [], set()
    years = sorted(set(glob) | {y for y, _ in by_country})
    for y in years:
        town = collections.Counter()
        picks = [(w, url, None, i) for i, (w, url) in enumerate(glob.get(y, [])[:GLOBAL_CAP])]
        for (yy, cc), rows in sorted(by_country.items()):
            if yy == y:
                n = 0
                for w, url in rows:
                    if n >= COUNTRY_CAP:
                        break
                    if w['id'] in {p[0]['id'] for p in picks}:
                        continue
                    picks.append((w, url, cc, 99))
                    n += 1
        for w, url, cc, rank in picks:
            if w['id'] in taken:
                continue
            title = clean(w.get('title'))
            if len(title) > 12 and title.upper() == title:           # a title in capitals: sentence case
                title = title[0] + title[1:].lower()
            n = w.get('cited_by_count') or 0
            if not title or len(title) < 8 or NOT_TITLE.match(title) or \
                    (w.get('type') == 'book' and PROCEEDINGS.search(title)):
                stats['not a title'] += 1
                continue
            if n < MIN_CITED:
                stats['few citations'] += 1
                continue
            got = where(w, cc)
            if not got:
                stats['no institution in the registry'] += 1
                continue
            inst, (lo, la, tname, icc), first = got
            if rank >= 10 and town[(tname, icc)] >= TOWN_CAP:
                stats['over the town cap'] += 1
                continue
            town[(tname, icc)] += 1
            taken.add(w['id'])
            names = [clean((a.get('author') or {}).get('display_name')) for a in w.get('authorships') or []]
            names = [x for x in names if x]
            who = ', '.join(names[:3]) + (' and others' if len(names) > 3 else '') if names else 'Its authors'
            venue = clean(((w.get('primary_location') or {}).get('source') or {}).get('display_name'))
            pd = str(w.get('publication_date') or '')
            mo = int(pd[5:7]) if re.match(r'\d{4}-\d\d-\d\d$', pd) and pd[5:] != '01-01' else 0
            when = f'{MONTHS[mo - 1]} {y}' if mo else str(y)
            kind = 'book' if w.get('type') == 'book' else 'paper'
            dom = (((w.get('primary_topic') or {}).get('domain')) or {}).get('display_name') or ''
            d = (f'{who} published the {kind} “{title}”' + (f' in {venue}' if venue and kind == 'paper' else '')
                 + f' ({when}). OpenAlex counted {n:,} citations of it in December 2026 and gives {inst}'
                 + (f' ({tname})' if tname and tname.lower() not in inst.lower() else '')
                 + (' as the first author’s institution.' if first and not cc else ' as the institution of one of '
                    'its authors.'))
            short = title if len(title) <= 90 else title[:88].rsplit(' ', 1)[0] + '…'
            e = {'i': 'tpoa' + w['id'].rsplit('/', 1)[-1].lstrip('W'), 'y': y,
                 't': 'other' if dom == 'Social Sciences' else 'invention',
                 'l': f'{kind.capitalize()}: {short}', 's': 2 if rank < 10 else 1,
                 'src': url, 'srcn': SRCN, 'ds': DS, 'd': d, 'lo': lo, 'la': la, 'ap': 1, 'g': ['science']}
            if mo:
                e['m'] = mo
            if tname:
                e['loc'] = tname
            mc = modern.near(lo, la) or icc
            if mc:
                e['mc'] = mc
            recs.append(e)
            stats['work' + (' (country)' if cc else '')] += 1
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e['i']))
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'source': 'OpenAlex works API (CC0), https://api.openalex.org/works, and the Research '
                             'Organization Registry data dump, as tools/open_openalex.py reads them',
                             'events': recs}, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'records;', dict(stats))
    if '--report' in sys.argv:
        c = collections.Counter(e.get('mc') for e in recs)
        print(c.most_common(40))
        dec = collections.Counter(e['y'] // 10 * 10 for e in recs)
        print(sorted(dec.items()))


if __name__ == '__main__':
    main()
