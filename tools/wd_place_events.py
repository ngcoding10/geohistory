#!/usr/bin/env python3
"""Dated events of places and people before 1600 that Wikidata records as a "significant event" (CC0).

Wikidata gives some items a significant event (P793) with a point in time (P585): a castle slighted or licensed
to be crenellated, an abbey plundered or burned (the Irish church sites, from the annals), a church consecrated or
rebuilt, a town given its town rights, a king crowned at a place (a location qualifier, P276). They are not items
of their own, so the event passes never saw them. This pass asks for the kinds below, before 1600:

  A. every such statement, with the date's precision and calendar, the item's point (or the point of the place
     the statement names), its English label and Wikipedia editions;

    python3 tools/wd_place_events.py [--fetch] [--data data]

Writes tools/curated/added/wd_place_events.json ('tp1s…'): "Coronation of Richard I of England" (Westminster
Abbey, 3 September 1189), "Clonard Abbey plundered" (1048), "Ludgershall Castle slighted", in the year of the event
(a date known only to the century is left out), at the item (or the coronation's place). The houses of Pompeii and
Herculaneum that Wikidata has "destroyed" in AD 79 are left out (the eruption is NOAA's), and so is an event our
events already have (the same item within a year, or a coronation of the same person). The score is 0.4 a
Wikipedia edition of the item, as for the foundings.

    python3 tools/wd_place_events.py --modern [--fetch] [--data data]

does the same for 1600 to 1800 and writes tools/curated/added/wd_modern_place_events.json ('tp2s…').
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CACHE, TOOLS, log, qid, sparql   # noqa: E402
from wd_names import mend                           # noqa: E402

RAW = os.path.join(CACHE, 'wd_place_events_raw.json')
OUT, PREFIX, FROM, UNTIL = 'wd_place_events.json', 'tp1s', None, 1600
# --modern: the same for 1600 to 1800
MODERN = '--modern' in sys.argv
if MODERN:
    RAW = os.path.join(CACHE, 'wd_modern_place_events_raw.json')
    OUT, PREFIX, FROM, UNTIL = 'wd_modern_place_events.json', 'tp2s', 1600, 1800
# kind: (label, type)
KINDS = {'Q209715': ('Coronation of {}', 'politics'), 'Q168983': ('Fire at {}', 'disaster'),
         'Q327541': ('{} burned', 'violence'), 'Q15120872': ('{} struck by lightning', 'disaster'),
         'Q192623': ('{} plundered', 'violence'), 'Q2238935': ('{} slighted', 'other'),
         'Q188055': ('Siege of {}', 'battle'), 'Q6543023': ('Licence to crenellate {}', 'politics'),
         'Q125375': ('{} consecrated', 'religion'), 'Q25640113': ('{} consecrated', 'religion'),
         'Q1370468': ('{} rebuilt', 'founding'), 'Q2478058': ('{} rebuilt', 'founding'),
         'Q28942': ('{} receives town rights', 'politics'), 'Q331483': ('{} demolished', 'other'),
         'Q17781833': ('{} destroyed', 'other'), 'Q906512': ('{} wrecked', 'disaster')}
SAYS = {'Q209715': 'the coronation', 'Q168983': 'a fire', 'Q327541': 'its burning', 'Q15120872': 'a lightning strike',
        'Q192623': 'its plundering', 'Q2238935': 'its slighting (damage done on purpose so that it could not be '
        'defended)', 'Q188055': 'a siege', 'Q6543023': 'the royal licence to fortify it', 'Q125375': 'its consecration',
        'Q25640113': 'its consecration', 'Q1370468': 'its rebuilding', 'Q2478058': 'its rebuilding',
        'Q28942': 'the grant of its town rights', 'Q331483': 'its demolition', 'Q17781833': 'its destruction',
        'Q906512': 'its wreck'}
MONTH = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
         'November', 'December']


def stage_a():
    v = ' '.join('wd:' + k for k in KINDS)
    rows = sparql(f'''SELECT ?item ?ev ?d ?prec ?cal ?loc ?sl (SAMPLE(?p1) AS ?pt) (SAMPLE(?p2) AS ?lpt)
  (SAMPLE(?l) AS ?lab) (SAMPLE(?m) AS ?mul) (SAMPLE(?ll) AS ?loclab) (SAMPLE(?w) AS ?enwiki) (SAMPLE(?ds) AS ?desc) WHERE {{
  VALUES ?ev {{ {v} }}
  ?item p:P793 ?st . ?st ps:P793 ?ev ; pqv:P585 [ wikibase:timeValue ?d ; wikibase:timePrecision ?prec ;
                                                 wikibase:timeCalendarModel ?cal ] .
  FILTER(?d < "{UNTIL}-01-01T00:00:00Z"^^xsd:dateTime{f' && ?d >= "{FROM}-01-01T00:00:00Z"^^xsd:dateTime' if FROM else ''})
  ?st wikibase:rank ?rk . FILTER(?rk != wikibase:DeprecatedRank)
  OPTIONAL {{ ?item wdt:P625 ?p1 }}
  OPTIONAL {{ ?st pq:P276 ?loc . OPTIONAL {{ ?loc wdt:P625 ?p2 }}
             OPTIONAL {{ ?loc rdfs:label ?ll FILTER(LANG(?ll) = "en") }} }}
  OPTIONAL {{ ?item rdfs:label ?l FILTER(LANG(?l) = "en") }} OPTIONAL {{ ?item rdfs:label ?m FILTER(LANG(?m) = "mul") }}
  OPTIONAL {{ ?item schema:description ?ds FILTER(LANG(?ds) = "en") }}
  OPTIONAL {{ ?a schema:about ?item; schema:isPartOf <https://en.wikipedia.org/>; schema:name ?w }}
  ?item wikibase:sitelinks ?sl }} GROUP BY ?item ?ev ?d ?prec ?cal ?loc ?sl''')
    log(f'{len(rows)} significant events ' + (f'of {FROM} to {UNTIL}' if FROM else f'before {UNTIL}'))
    return rows


def ours(data):
    """(item, year) of our events, the items of the passes that add 'tp1b…'/'tp1x…' records included, the names
    in our coronations, and the dates of our accessions of rulers ('rQ…-year': (month, day))."""
    items, crowned, acc = set(), collections.defaultdict(list), {}
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if e['i'].startswith(PREFIX):
                continue
            for q in re.findall(r'Q\d+', e['i']):
                items.add((q, e['y']))
            m = re.match(r'tp[12][bmxe](\d+)$', e['i'])
            if m:
                items.add(('Q' + m[1], e['y']))
            if re.search(r'coronat|crowned', e['l'], re.I):
                crowned[e['y']].append(e['l'].lower())
            m = re.match(r'r(Q\d+)-', e['i'])
            if m:
                acc[(m[1], e['y'])] = (e.get('m'), e.get('dd'))
    return items, crowned, acc


def main():
    data = sys.argv[sys.argv.index('--data') + 1] if '--data' in sys.argv else 'data'
    raw = json.load(open(RAW, encoding='utf-8')) if os.path.exists(RAW) else {}
    if '--fetch' in sys.argv or 'rows' not in raw:
        raw['rows'] = stage_a()
        with open(RAW, 'w', encoding='utf-8') as f:
            json.dump(raw, f)
    from build_events import to_date
    from open_data import Modern
    modern = Modern(data)
    items, crowned, acc = ours(data)
    stats, recs, seen = collections.Counter(), [], set()
    rows = sorted(raw['rows'], key=lambda r: (-int(r['sl']), r['item'], r['d']))
    for r in rows:
        q, ev = qid(r['item']), qid(r['ev'])
        if int(r['prec']) < 8:
            stats['dated only to the century'] += 1
            continue
        dt = to_date(r['d'], r['prec'], qid(r['cal']))
        if not dt:
            continue
        y, m, d, approx = dt
        if y >= UNTIL or (FROM and y < FROM):
            continue
        name = r.get('lab') or r.get('mul') or (re.sub(r' \([^)]*\)$', '', r['enwiki']) if r.get('enwiki') else None)
        if not name or re.fullmatch(r'Q\d+', name):
            stats['no English name'] += 1
            continue
        coronation = ev == 'Q209715'
        pt = (r.get('lpt') or r.get('pt')) if coronation else (r.get('pt') or r.get('lpt'))
        mm = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', pt or '')
        if not mm or (coronation and not r.get('lpt')):
            stats['no place'] += 1
            continue
        if ev == 'Q17781833' and y == 79:
            stats['Pompeii and Herculaneum in 79'] += 1
            continue
        if (q, ev, y) in seen:
            continue
        seen.add((q, ev, y))
        if any((q, y0) in items for y0 in (y - 1, y, y + 1)) and not coronation:
            stats['ours already'] += 1
            continue
        first = re.findall(r'[^\W\d_]+', name)[0].lower()
        if coronation and any(first in t for y0 in (y - 1, y, y + 1) for t in crowned.get(y0, ())):
            stats['ours already'] += 1
            continue
        # a "coronation" on the day of the accession that our events have (a king of Joseon enthroned, Narai of
        # Ayutthaya), or with no day in its year, is the accession; one on another day (Richard I crowned at
        # Westminster two months after his father's death) is an event of its own
        if coronation and (q, y) in acc:
            am, ad = acc[(q, y)]
            if not m or not am or (am == m and (not d or not ad or ad == d)):
                stats['the accession, which our events have'] += 1
                continue
        lo, la = round(float(mm[1]), 3), round(float(mm[2]), 3)
        form, typ = KINDS[ev]
        label = form.format(name[0].upper() + name[1:] if not coronation else name)
        yt = f'{-y} BC' if y < 0 else (f'AD {y}' if y < 1000 else str(y))
        when = (f'{d} {MONTH[m - 1]} {yt}' if m and d else f'{MONTH[m - 1]} {yt}' if m else
                ('about ' if approx else '') + yt)
        desc = (r.get('desc') or '').strip()
        text = (desc[0].upper() + desc[1:]).rstrip('.') + '. ' if desc else ''
        place = r.get('loclab')
        text += f'Wikidata gives {when} as the date of {SAYS[ev]}' + (f', at {place}.' if coronation and place else '.')
        e = {'i': f'{PREFIX}{q[1:]}x{ev[1:]}x{y}'.replace('-', 'm'), 'l': label, 'y': y, 't': typ,
             's': max(1, int(int(r['sl']) * 0.4)), 'src': f'https://www.wikidata.org/wiki/{q}', 'srcn': 'Wikidata',
             'ds': 'CC0', 'd': text, 'lo': lo, 'la': la}
        if m:
            e['m'] = m
            if d:
                e['dd'] = d
        if approx:
            e['ya'] = 1
        mc = modern.near(lo, la)
        if mc:
            e['mc'] = mc
        if r.get('enwiki'):
            e['w'] = r['enwiki']
        if coronation and place:
            e['loc'] = place
        recs.append(e)
        stats[label.replace(name[0].upper() + name[1:], 'X').replace(name, 'X')] += 1
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    recs = mend(recs)
    doc = {'source': 'Wikidata (CC0), https://query.wikidata.org/, as tools/wd_place_events.py reads it',
           'events': recs}
    with open(os.path.join(TOOLS, 'curated', 'added', OUT), 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    log(f'{OUT}: {len(recs)} records; ' + ', '.join(f'{k}: {v}' for k, v in sorted(stats.items())))


if __name__ == '__main__':
    main()
