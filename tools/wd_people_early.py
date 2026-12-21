#!/usr/bin/env python3
"""Births and deaths of people of the years before 1600, from Wikidata (CC0).

The people pass of tools/fetch_extra.py asks for people on 40 or more Wikipedia editions, and the build keeps the 12
best known of each year. Before 1400 that left one or two births a year (185 for the whole 13th century) and as
many deaths: the scholars, poets, bishops, nobles and artists of antiquity and the Middle Ages on fewer editions were
not there, and the open datasets added since (the Met, the Getty, the Library of Congress, MusicBrainz) are mostly
modern. This pass asks Wikidata for people born or dead before 1600 on 8 or more editions, with a place of birth or
death that has a point:

  A. slice by slice of time, people (P31 human) with a date of birth (P569) or death (P570) in the slice, its
     precision, calendar and rank, on 8+ editions, and the point of the place of birth (P19) or death (P20);
  B. the English label, description and Wikipedia title, and the place's English label.

    python3 tools/wd_people_early.py [--fetch] [--data data]

Writes tools/curated/added/wd_people_early.json: births ('tp1pb…') and deaths ('tp1pd…'), dated as the build dates
people (a preferred statement first; a date known only to the century is no year of birth or death and is left out;
one known to the decade is shown as "c."), at the place of birth or death. People our events already have (by the
Wikidata item, or the same name within a year) are left out; at most 40 births and 40 deaths a year, the best known
first, and 12 of one of today's countries. People whose description calls them legendary, mythical or fictional are
left out (their dates are tradition, not record), and a description that is only a database number ("CBDB ID=…",
"Peerage person ID=…") or dates is cut to what is left of it.

    python3 tools/wd_people_early.py --thin [--fetch] [--data data]

does the same for the thinnest centuries, before 1000, with the people on 4 to 7 editions, filling each year's caps
only as far as wd_people_early.json leaves room, and writes tools/curated/added/wd_people_thin.json.

    python3 tools/wd_people_early.py --world [--fetch] [--data data]

takes the people of 1000 to 1600 on 4 to 7 editions whose place is outside Europe (at most 24 births and 24 deaths
a year, 8 in one country) and writes tools/curated/added/wd_people_world.json.

    python3 tools/wd_people_early.py --far [--fetch] [--data data]

takes the people before 1600 on 2 or 3 editions whose place is in Africa, South, Southeast or Central Asia, the
Americas or Oceania, the regions our early events have least of (not Europe, the Middle East or East Asia; at most
12 births and 12 deaths a year, 4 in one country), and writes tools/curated/added/wd_people_far.json.

    python3 tools/wd_people_early.py --unplaced [--data data]

takes the people of the first pass whose place of birth or death has no point on Wikidata, or who have none, with
a date known to the year: listed without a place ('tp1ub…', 'tp1ud…'; at most 12 births and 12 deaths a year, the
best known first), in tools/curated/added/wd_people_unplaced.json, unless another event of ours of that year or the
next or last tells of the birth or death ("King Phriapatius of Parthia dies"). Births before AD 1 are left out (the
birth years of the rulers of antiquity are mostly reckoned back from a reign), and deaths before 500 BC are shown as
"c.".

    python3 tools/wd_people_early.py --modern [--fetch] [--data data]

takes the people of 1600 to 1800 on 4 or more editions whose place is outside Europe, where our events of those
years are thinnest (of 47,175, 35,648 are in Europe; China has 350, Japan 422, India 710): at most 24 births and 24
deaths a year, 8 in one of today's countries, the best known first, in tools/curated/added/wd_people_modern.json
('tp2pb…', 'tp2pd…'). (The people pass of tools/fetch_extra.py keeps the 12 best known of each year on 40 editions
or more, most of them European, and the artists, musicians and mathematicians of the open datasets are mostly
European too.)
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CACHE, TOOLS, log, qid, short_desc, sparql   # noqa: E402
from fetch_events import xsd                                    # noqa: E402

RAW = os.path.join(CACHE, 'wd_people_early_raw.json')
OUT = 'wd_people_early.json'
MINSL, MAXSL, UNTIL = 8, None, 1600
CAP_YEAR = 40
CAP_COUNTRY = 12
# --thin: the people of the thinnest centuries (before 1000) on 4 to 7 editions, filling the same caps a year as far
# as wd_people_early.json leaves room (written to wd_people_thin.json)
THIN = '--thin' in sys.argv
FROM = -10000
if THIN:
    RAW = os.path.join(CACHE, 'wd_people_thin_raw.json')
    OUT = 'wd_people_thin.json'
    MINSL, MAXSL, UNTIL = 4, 7, 1000
# --world: the people of 1000 to 1600 on 4 to 7 editions born or dead outside Europe, where the first pass left
# Asia, Africa and the Americas thin (of its 17,948 records of those years, 79% are European; China has 364)
WORLD = '--world' in sys.argv
EUROPE = set('AL AD AT BY BE BA BG HR CY CZ DK EE FI FR DE GR HU IS IE IT LV LI LT LU MT MD MC ME NL MK NO PL PT RO '
             'RU SM RS SK SI ES SE CH UA GB VA XK FO GI IM JE GG AX SJ'.split())
if WORLD:
    RAW = os.path.join(CACHE, 'wd_people_world_raw.json')
    OUT = 'wd_people_world.json'
    MINSL, MAXSL, FROM, UNTIL = 4, 7, 1000, 1600
    CAP_YEAR, CAP_COUNTRY = 24, 8
# --far: the people before 1600 on 2 or 3 editions whose place is in the regions our early events have least of:
# Africa, South, Southeast and Central Asia, the Americas and Oceania (not Europe, the Middle East or East Asia)
FAR = '--far' in sys.argv
MIDDLE_EAST = set('TR SY LB IL PS JO IQ IR SA YE OM AE QA BH KW GE AM AZ'.split())
EAST_ASIA = set('CN TW HK MO JP KR KP MN'.split())
# the boxes the query leaves out to keep its answers small (Europe, and China, Korea and Japan); the countries
# above decide
NOT_FAR = ('(?lat > 43 && ?lon > -25 && ?lon < 45) || (?lat > 37.5 && ?lat <= 43 && ?lon > -10 && ?lon < 30) || '
           '(?lon > 100 && ?lon < 146 && ?lat > 22 && ?lat < 54)')
if FAR:
    RAW = os.path.join(CACHE, 'wd_people_far_raw.json')
    OUT = 'wd_people_far.json'
    MINSL, MAXSL, FROM, UNTIL = 2, 3, -10000, 1600
    CAP_YEAR, CAP_COUNTRY = 12, 4
# --unplaced: the people of the first pass (8 or more editions) whose place of birth or death has no point, or who
# have none, listed without a place (written to wd_people_unplaced.json; the first pass's answers are read)
UNPLACED = '--unplaced' in sys.argv
if UNPLACED:
    OUT = 'wd_people_unplaced.json'
    CAP_YEAR = CAP_COUNTRY = 12
# --modern: the people of 1600 to 1800 on 4 or more editions whose place is outside Europe
MODERN = '--modern' in sys.argv
# the boxes the query leaves out to keep its answers small (Europe north of 43 degrees, and Iberia, Italy and the
# Balkans west of 26 degrees east, which leaves Istanbul and Anatolia in); the countries above decide
NOT_WORLD = '(?lat > 43 && ?lon > -25 && ?lon < 45) || (?lat > 37.5 && ?lat <= 43 && ?lon > -10 && ?lon < 26)'
if MODERN:
    RAW = os.path.join(CACHE, 'wd_people_modern_raw.json')
    OUT = 'wd_people_modern.json'
    MINSL, MAXSL, FROM, UNTIL = 2, None, 1600, 1800
    CAP_YEAR, CAP_COUNTRY = 24, 8
PREFIX = 'tp2p' if MODERN else 'tp1p'


def slices():
    out = []

    def span(a, b, step):
        y = a
        while y < b:
            out.append((y, min(b, y + step)))
            y += step
    span(-3000, -500, 500)
    span(-500, 500, 50)
    span(500, 1000, 25)
    span(1000, 1300, 10)
    span(1300, 1600, 5)
    span(1600, 1800, 2)
    return [(a, b) for a, b in out if FROM <= a < UNTIL]


def rows(prop, place, a, b):
    q = f'''SELECT ?p ?sl ?d ?prec ?cal ?rank (SAMPLE(?pl) AS ?place) (SAMPLE(?pc) AS ?pt) WHERE {{
  ?p p:{prop} ?st . ?st psv:{prop} ?v . ?v wikibase:timeValue ?d ; wikibase:timePrecision ?prec ; wikibase:timeCalendarModel ?cal .
  FILTER(?d >= "{xsd(a)}"^^xsd:dateTime && ?d < "{xsd(b)}"^^xsd:dateTime)
  ?st wikibase:rank ?rank . FILTER(?rank != wikibase:DeprecatedRank)
  ?p wikibase:sitelinks ?sl . FILTER(?sl >= {MINSL}{f' && ?sl <= {MAXSL}' if MAXSL else ''}) ?p wdt:P31 wd:Q5 .
  {f'?p wdt:{place} ?pl . ?pl wdt:P625 ?pc . BIND(geof:longitude(?pc) AS ?lon) BIND(geof:latitude(?pc) AS ?lat) '
   f'FILTER(!({NOT_FAR if FAR else NOT_WORLD}))' if FAR or MODERN else
   f'OPTIONAL {{ ?p wdt:{place} ?pl . ?pl wdt:P625 ?pc }}'}
}} GROUP BY ?p ?sl ?d ?prec ?cal ?rank'''
    try:
        return sparql(q)
    except Exception as e:      # noqa: BLE001
        if b - a <= 1:
            log(f'  {prop} {a}..{b} failed: {e}; skipped')
            return []
        m = (a + b) // 2 or 1
        log(f'  {prop} {a}..{b} failed ({e}); splitting at {m}')
        return rows(prop, place, a, m) + rows(prop, place, m, b)


def stage_a():
    out = {'birth': {}, 'death': {}}
    for kind, prop, place in (('birth', 'P569', 'P19'), ('death', 'P570', 'P20')):
        for a, b in slices():
            rs = rows(prop, place, a, b)
            for r in rs:
                k = qid(r['p'])
                rec = out[kind].setdefault(k, {'sl': int(r['sl']), 'dates': [], 'place': qid(r.get('place')),
                                               'pt': r.get('pt')})
                d = [r['d'], int(r['prec']), qid(r['cal']), 1 if r['rank'].endswith('PreferredRank') else 0]
                if d not in rec['dates']:
                    rec['dates'].append(d)
                if not rec['pt'] and r.get('pt'):
                    rec['pt'], rec['place'] = r['pt'], qid(r.get('place'))
            log(f'{kind} {a}..{b}: {len(rs)} rows -> {len(out[kind])} people')
    return out


def stage_c(qids):
    out = {}
    qids = sorted(qids, key=lambda q: int(q[1:]))
    for i in range(0, len(qids), 150):
        batch = qids[i:i + 150]
        vals = ' '.join('wd:' + q for q in batch)
        q = f"""SELECT ?item ?label ?desc ?enwiki WHERE {{
  VALUES ?item {{ {vals} }}
  OPTIONAL {{ ?item rdfs:label ?label FILTER(LANG(?label) = "en") }}
  OPTIONAL {{ ?item schema:description ?desc FILTER(LANG(?desc) = "en") }}
  OPTIONAL {{ ?enwikiUrl schema:about ?item; schema:isPartOf <https://en.wikipedia.org/>; schema:name ?enwiki }}
}}"""
        try:
            rs = sparql(q)
        except Exception as e:      # noqa: BLE001
            log(f'  details batch {i} failed ({e}); trying smaller batches')
            rs = []
            for j in range(0, len(batch), 25):
                try:
                    rs += sparql(q.replace(vals, ' '.join('wd:' + x for x in batch[j:j + 25])))
                except Exception as e2:     # noqa: BLE001
                    log(f'    sub-batch failed: {e2}')
        for r in rs:
            out.setdefault(qid(r['item']), {'label': r.get('label'), 'desc': r.get('desc'), 'enwiki': r.get('enwiki')})
        if i % 3000 == 0:
            log(f'  details {i + len(batch)}/{len(qids)}')
    return out


LEGEND = re.compile(r'\b(legendary|semi-legendary|mythical|mythological|fictional|fictitious)\b|'
                    r'\bclaimed (extreme )?longevity\b|\blongevity claimant\b', re.I)
DBNUM = re.compile(r'[\s;,.(]*\b(CBDB|Peerage person)\b(\s*ID)?\s*=?\s*\d+\)?', re.I)


def description(t):
    """Wikidata's description without a database number; None when nothing but "person" is left."""
    t = DBNUM.sub('', t or '').strip(' ;,.')
    if not t or re.fullmatch(r'(chin(a|ese) )?person', t, re.I) or t.startswith('person represented in or related'):
        return None     # (the last is a catalogue's stock phrase, cut short)
    if t.startswith('(') and t.endswith(')') and t.count('(') == 1:
        t = t[1:-1].strip()
    # "(1557-1599)", "- 9 Feb 1618": dates only, which the record gives better
    if not re.search(r'[^\W\d_]{3,}', re.sub(r'\b(January|February|March|April|May|June|July|August|September|October|'
                                            r'November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\b\.?', '', t)):
        return None
    return short_desc(t)


TEXTS = collections.defaultdict(list)     # --unplaced: the names of our events by year
DIES = {'birth': re.compile(r'\b(born|birth)\b', re.I),
        'death': re.compile(r'\b(dies|died|death|killed|executed|murdered|assassinated|slain)\b', re.I)}


def told(kind, name, y):
    """An event of ours of the year or the next or last that tells of this birth or death ("King Phriapatius of
    Parthia dies"): a name of one word only when the event's name starts with it."""
    rx = re.compile(r'(^|\W)' + re.escape(name) + r'(\W|$)')
    return any(rx.search(t) and DIES[kind].search(t) and (' ' in name or t.startswith(name))
               for y0 in (y - 1, y, y + 1) for t in TEXTS.get(y0, ()))


def ours(data):
    """Wikidata items of our births and deaths, and the names of our births and deaths with their years."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from event_patch import person_key
    qids, names = set(), collections.defaultdict(list)
    TEXTS.clear()
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if e['i'].startswith(('tp1p', 'tp1u', 'tp2p')):
                continue
            qids.update(re.findall(r'Q\d+', e['i']))
            if UNPLACED and e['y'] < UNTIL + 1:
                TEXTS[e['y']].append(e['l'])
            if e['t'] in ('birth', 'death'):
                names[(e['t'], person_key(e['l']))].append(e['y'])
    return qids, names, person_key


def main():
    data = sys.argv[sys.argv.index('--data') + 1] if '--data' in sys.argv else 'data'
    raw = json.load(open(RAW, encoding='utf-8')) if os.path.exists(RAW) else {}
    if '--fetch' in sys.argv or 'people' not in raw:
        raw['people'] = stage_a()
        with open(RAW, 'w', encoding='utf-8') as f:
            json.dump(raw, f)
    from build_events import to_date
    from open_data import Modern
    modern = Modern(data)
    countries = {n.lower() for name, iso, alts in json.load(open(os.path.join(data, 'modern_names.json'),
                                                                  encoding='utf-8')) for n in [name] + list(alts)}
    qids, names, person_key = ours(data)
    taken = set()       # people the other two passes write (Wikidata's editions change between fetches)
    if WORLD or FAR or UNPLACED:
        for f in ('wd_people_early.json', 'wd_people_thin.json') + (('wd_people_world.json',) if FAR else ()) + (
                ('wd_people_world.json', 'wd_people_far.json') if UNPLACED else ()):
            if not os.path.exists(os.path.join(TOOLS, 'curated', 'added', f)):
                continue
            for e in json.load(open(os.path.join(TOOLS, 'curated', 'added', f), encoding='utf-8'))['events']:
                taken.add('Q' + e['i'][5:])
    picked = {}
    for kind, people in raw['people'].items():
        cand = []
        for q, v in people.items():
            m = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', v.get('pt') or '')
            if q in qids or bool(m) == UNPLACED:
                continue
            dt = None
            for val, prec, cal, pref in sorted(v['dates'], key=lambda r: -r[3]):
                if int(prec) < (9 if UNPLACED else 8):     # without a place, only a known year
                    continue
                dt = to_date(val, prec, cal)
                if dt:
                    break
            if not dt or dt[0] >= UNTIL or dt[0] < FROM:
                continue
            if UNPLACED and kind == 'birth' and dt[0] < 1:
                continue        # the birth years of the rulers of antiquity are mostly reckoned back from a reign
            if UNPLACED and dt[0] < -500:
                dt = dt[:3] + (True,)       # shown as "c."
            cand.append((q, v['sl'], dt, (round(float(m[1]), 3), round(float(m[2]), 3)) if m else None))
        cand.sort(key=lambda r: (-r[1], int(r[0][1:])))
        per_y, per_yc, keep = collections.Counter(), collections.Counter(), []
        if THIN:        # the room the first pass left in each year
            for e in json.load(open(os.path.join(TOOLS, 'curated', 'added', 'wd_people_early.json'),
                                    encoding='utf-8'))['events']:
                if e['t'] == kind:
                    per_y[e['y']] += 1
                    per_yc[(e['y'], e.get('mc'))] += 1
        for q, sl, dt, pt in cand:
            mc = modern.near(*pt) if pt else None
            if UNPLACED and q in taken:
                continue
            if WORLD and (mc in EUROPE or q in taken or (mc is None and -25 <= pt[0] <= 45 and 34 <= pt[1] <= 72)):
                continue        # (an island or a coast of Europe that the country shapes miss)
            if FAR and (mc in EUROPE or mc in MIDDLE_EAST or mc in EAST_ASIA or mc is None or q in taken):
                continue
            if MODERN and (mc in EUROPE or (mc is None and -25 <= pt[0] <= 45 and 34 <= pt[1] <= 72)):
                continue
            if per_y[dt[0]] >= CAP_YEAR or per_yc[(dt[0], mc)] >= CAP_COUNTRY:
                continue
            per_y[dt[0]] += 1
            per_yc[(dt[0], mc)] += 1
            keep.append((q, sl, dt, pt, mc))
        picked[kind] = keep
        log(f"{kind}: {len(cand)} with a year{'' if UNPLACED else ' and a place'}, {len(keep)} kept by the caps")
    places = {raw['people'][k][r[0]]['place'] for k, ks in picked.items() for r in ks} - {None}
    need = sorted(({r[0] for ks in picked.values() for r in ks} | places) - set(raw.get('det', {})))
    if need:
        det = raw.get('det', {})
        det.update(stage_c(need))
        raw['det'] = det
        with open(RAW, 'w', encoding='utf-8') as f:
            json.dump(raw, f)
    recs, stats = [], collections.Counter()
    for kind, keep in picked.items():
        for q, sl, (y, m, d, approx), pt, mc in keep:
            r = raw['det'].get(q) or {}
            name = (r.get('label') or '').strip()
            if not name or re.fullmatch(r'Q\d+', name):
                stats['no English name'] += 1
                continue
            if LEGEND.search(r.get('desc') or ''):
                stats['legendary'] += 1
                continue
            label = f'{"Birth" if kind == "birth" else "Death"} of {name}'
            if any(abs(y0 - y) <= 1 for y0 in names.get((kind, person_key(label)), ())):
                stats['same name'] += 1
                continue
            if UNPLACED and told(kind, name, y):
                stats['told by another event'] += 1
                continue
            e = {'i': f'{"tp1u" if UNPLACED else PREFIX}{kind[0]}{q[1:]}', 'l': label, 'y': y, 't': kind,
                 's': max(1, sl // 3), 'src': f'https://www.wikidata.org/wiki/{q}', 'srcn': 'Wikidata', 'ds': 'CC0'}
            if pt:
                e['lo'], e['la'] = pt
            if m:
                e['m'] = m
                if d:
                    e['dd'] = d
            if approx:
                e['ya'] = 1
            if description(r.get('desc')):
                e['d'] = description(r['desc'])
            if mc:
                e['mc'] = mc
            if r.get('enwiki'):
                e['w'] = r['enwiki']
            pl = (raw['det'].get(raw['people'][kind][q].get('place') or '') or {}).get('label')
            if pl:
                e['loc'] = pl
                if pl.lower() in countries and pt:
                    e['ap'] = 1         # born "in Japan": the point is the country's, not the place's
            recs.append(e)
            stats[kind] += 1
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    doc = {'source': 'Wikidata (CC0), https://query.wikidata.org/, as tools/wd_people_early.py reads it', 'events': recs}
    with open(os.path.join(TOOLS, 'curated', 'added', OUT), 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    log(f'{OUT}: {len(recs)} records; ' + ', '.join(f'{k}: {v}' for k, v in sorted(stats.items())))


if __name__ == '__main__':
    main()
