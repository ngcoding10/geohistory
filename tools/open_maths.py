#!/usr/bin/env python3
"""Births and deaths of mathematicians from the MacTutor History of Mathematics Archive (J. J. O'Connor and
E. F. Robertson, University of St Andrews; text under Creative Commons Attribution-ShareAlike 4.0), fetched with
tools/context/fetch_pages.py:

  DIR  mt_chrono.raw  https://mathshistory.st-andrews.ac.uk/Biographies/chronological/  (names and years)
       mt_data.raw    https://mathshistory.st-andrews.ac.uk/Map/data.json               (birthplaces with points)
  BIO  bio_<Name>.raw https://mathshistory.st-andrews.ac.uk/Biographies/<Name>/         (as many as are fetched)

    python3 -I tools/open_maths.py DIR BIO tools/curated/added/open_maths.json --data data [--report]

A birth ('tp6b…') is at the point the archive's birthplace map gives. With the person's page: the date as the
page's "Quick Info" gives it ("about" becomes an approximate date) and the page's one-sentence summary, quoted.
Without the page: the year of the chronological index, from 1500 on only (earlier years there are often
estimates, which only the page says). A death ('tp6d…') needs the page; its place is looked up among the
archive's own birthplaces (same name and country), then in our town lists; one we cannot place is left out.
Left out where our events already have that person's birth or death within a year of it.
"""
import calendar
import collections
import hashlib
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern, date_text      # noqa: E402
from open_more import Towns, key             # noqa: E402

BASE = 'https://mathshistory.st-andrews.ac.uk/'
SRCN = "MacTutor History of Mathematics Archive (O'Connor and Robertson, University of St Andrews)"
DS = 'CC BY-SA 4.0'
MONTH = {m: i for i, m in enumerate(calendar.month_name) if m}


def text(s):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', s)).split())


def date(s):
    """'15 April 1707' / 'about 325 BC' / 'June 1650' -> (y, m, d, about) or None."""
    s = ' '.join(s.split())
    m = re.fullmatch(r'(about |c\. ?|circa )?(?:(\d{1,2}) )?(?:([A-Z][a-z]+) )?(\d{1,4})( BC| AD)?', s)
    if not m or (m.group(3) and m.group(3) not in MONTH):
        return None
    y = int(m.group(4))
    if y == 0:
        return None
    y = -y if m.group(5) == ' BC' else y
    mo = MONTH.get(m.group(3))
    return y, mo, int(m.group(2)) if m.group(2) and mo else None, bool(m.group(1))


def approx(y):
    return f'c. {-y} BC' if y < 0 else f'c. AD {y}' if y < 1000 else f'c. {y}'


def said(dt):
    y, m, d, about = dt
    ys = f'{-y} BC' if y < 0 else str(y)
    if about:
        return f'about {ys}'
    return f'on {date_text(y, m, d)}' if m and d else f'in {calendar.month_name[m]} {ys}' if m else f'in {ys}'


def page(path):
    t = open(path, encoding='utf-8', errors='replace').read()
    i = t.find('<h3>Quick Info</h3>')
    if i < 0:
        return None
    j = t.find('<h3>Biography</h3>', i)
    box = t[i:j if j > 0 else i + 4000]
    out = {}
    for k in ('Born', 'Died'):
        m = re.search(r'<dt>' + k + r'</dt>\s*<dd>(.*?)</dd>', box, flags=re.S)
        if m:
            parts = re.split(r'<br\s*/?>', m.group(1), maxsplit=1)
            out[k] = (text(parts[0]), text(parts[1]) if len(parts) > 1 else '',
                      (re.search(r'Map/#([^"]+)"', m.group(1)) or [None, None])[1])
    m = re.search(r'<dt>Summary</dt>\s*<dd>(.*?)</dd>', box, flags=re.S)
    out['Summary'] = text(m.group(1)) if m else ''
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, bio, out = args[0], args[1], args[2]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern, towns = Modern(data), Towns(data)
    have = collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if re.match(r'-?\d+_-?\d+\.json$', f):
            for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
                if e['t'] in ('birth', 'death') and not e['i'].startswith('tp6'):
                    have[(e['t'], e['y'])].append(key(re.sub(r'^(Birth|Death) of ', '', e['l'])))

    def ours(kind, y, name):
        k = key(name)
        return any(k == t or (len(k) > 9 and (k in t or t in k) and len(t) > 9)
                   for yy in (y - 1, y, y + 1) for t in have.get((kind, yy), ()))

    places, born_at, by_name = {}, {}, {}
    for p in json.load(open(os.path.join(src, 'mt_data.raw'), encoding='utf-8')):
        lo, la = float(p['longitude']), float(p['latitude'])
        country = p['country'] if isinstance(p['country'], str) else ''
        places[p['id']] = (p['name'], country, lo, la)
        by_name[(key(p['name']), key(country))] = (lo, la)
        for x in p['people']:
            born_at[x['url'].rstrip('/').rsplit('/', 1)[-1]] = (p['id'], x.get('near') or '')
    index = re.findall(r'<li>\s*\(([^)]*)\)\s*<a href="\.\./([^/"]+)/">([^<]+)</a>',
                       open(os.path.join(src, 'mt_chrono.raw'), encoding='utf-8').read())
    recs, stats, seen = [], collections.Counter(), set()
    for yrs, slug, name in index:
        if slug in seen:
            continue
        seen.add(slug)
        name = text(name)
        tag = hashlib.sha1(slug.encode()).hexdigest()[:10]
        f = os.path.join(bio, 'bio_' + slug.replace("'", '_') + '.raw')
        pg = page(f) if os.path.exists(f) else None
        url = BASE + 'Biographies/' + slug.replace("'", '%27') + '/' if pg else BASE + 'Map/data.json'
        quote = f' The archive\'s summary: "{pg["Summary"]}"' if pg and 20 < len(pg['Summary']) < 500 else ''
        # the birth
        dt = where = None
        if pg and pg.get('Born'):
            dt = date(pg['Born'][0])
            where = pg['Born'][1]
        elif not pg:
            m = re.match(r'(\d{4}) - ', yrs)
            if m and int(m.group(1)) >= 1500:
                dt = (int(m.group(1)), None, None, False)
        spot = born_at.get(slug)
        if dt and spot and spot[0] in places:
            pname, country, lo, la = places[spot[0]]
            where = where or ', '.join(x for x in (spot[1] and spot[1] + ', near ' + pname or pname, country) if x)
            if ours('birth', dt[0], name):
                stats['birth already ours'] += 1
            else:
                e = {'i': 'tp6b' + tag, 'l': f'Birth of {name}', 'y': dt[0], 't': 'birth', 's': 1, 'src': url,
                     'srcn': SRCN, 'ds': DS, 'd': f'{name} was born in {where} {said(dt)}, according to the MacTutor archive.{quote}',
                     'lo': round(lo, 3), 'la': round(la, 3), 'loc': pname, 'g': ['science']}
                if dt[1]:
                    e['m'] = dt[1]
                    if dt[2]:
                        e['dd'] = dt[2]
                if dt[3]:
                    e['dn'] = approx(dt[0])
                mc = modern.near(lo, la)
                if mc:
                    e['mc'] = mc
                recs.append(e)
                stats['birth' + (' (index year)' if not pg else '')] += 1
        elif dt:
            stats['birth with no point'] += 1
        # the death
        if pg and pg.get('Died') and pg['Died'][1]:
            dt, where = date(pg['Died'][0]), pg['Died'][1]
            bits = [x.strip() for x in re.sub(r'\s*\([^)]*\)', '', where).split(',')]
            pt = by_name.get((key(bits[0]), key(bits[-1]))) if len(bits) >= 2 else None
            if not pt and len(bits) >= 2:
                iso = towns.countries.get(bits[-1]) or ('US' if bits[-1] == 'USA' else None)
                pt = towns.point(bits[0], iso) if iso and iso != 'US' else None
            if not dt:
                stats['death with no date'] += 1
            elif not pt:
                stats['death with no point'] += 1
            elif ours('death', dt[0], name):
                stats['death already ours'] += 1
            else:
                e = {'i': 'tp6d' + tag, 'l': f'Death of {name}', 'y': dt[0], 't': 'death', 's': 1, 'src': url,
                     'srcn': SRCN, 'ds': DS, 'd': f'{name} died in {where} {said(dt)}, according to the MacTutor archive.{quote}',
                     'lo': round(pt[0], 3), 'la': round(pt[1], 3), 'loc': bits[0], 'ap': 1, 'g': ['science']}
                if dt[1]:
                    e['m'] = dt[1]
                    if dt[2]:
                        e['dd'] = dt[2]
                if dt[3]:
                    e['dn'] = approx(dt[0])
                mc = modern.near(pt[0], pt[1])
                if mc:
                    e['mc'] = mc
                recs.append(e)
                stats['death'] += 1
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'source': 'MacTutor History of Mathematics Archive, ' + BASE + ' (CC BY-SA 4.0), as '
                             'tools/open_maths.py reads it', 'events': recs}, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'records;', dict(stats))
    if '--report' in sys.argv:
        print(sorted(collections.Counter(e['y'] // 100 * 100 for e in recs).items()))
        print(len({e['i'] for e in recs}) == len(recs))


if __name__ == '__main__':
    main()
