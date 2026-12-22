#!/usr/bin/env python3
"""Marriages of the years before 1600 at the place they were made, from Wikidata (CC0).

Our events had some 340 marriages before 1600, nearly all from the English Wikipedia year articles. Wikidata has
the spouses (P26) of a few thousand people of those centuries with the start of the marriage (P580), and for about
one in fourteen of them the place of the marriage (P2842: Poitiers Cathedral, the Palace of Placentia). This pass
asks for those:

  A. every spouse statement with a start before 1600 and a place of marriage, with the date's precision and
     calendar, the place's point (or that of the place it lies in), and both spouses' Wikipedia editions;
  B. the English names and descriptions of the spouses and the place.

    python3 tools/wd_marriages.py [--fetch] [--data data]

Writes tools/curated/added/wd_marriages.json ('tp1w…'): "Marriage of Henry II of England and Eleanor of Aquitaine",
under other events, in the year the marriage starts (a date known only to the decade or century is left out), at
the place of the marriage, the better known spouse first. A statement made from both sides gives one record. A
marriage our events already have (both names in a marriage of the same year or the next) is left out, and so is
one of two people without an English name. A marriage before one spouse was 2 or after one died, by every date of
birth and death Wikidata has for them, is a wrong year and left out (tools/people_sanity.py). The score is a quarter
of the better known spouse's Wikipedia editions.

    python3 tools/wd_marriages.py --modern [--fetch] [--data data]

does the same for 1600 to 1800 and writes tools/curated/added/wd_modern_marriages.json ('tp2w…'), keeping only
the marriages of which one spouse is on 8 or more editions: of the 1,583 with a place, most are the marriages of
burghers and minor nobles of Germany, Sweden and the Netherlands that a parish register gives.
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CACHE, TOOLS, log, qid, short_desc, sparql   # noqa: E402
from people_sanity import all_dates, event_doubt                # noqa: E402
from wd_names import mend                                       # noqa: E402
from wd_regions import mark                                       # noqa: E402

RAW = os.path.join(CACHE, 'wd_marriages_raw.json')
OUT, PREFIX, FROM, UNTIL = 'wd_marriages.json', 'tp1w', None, 1600
# --modern: the same for 1600 to 1800
MODERN = '--modern' in sys.argv
if MODERN:
    RAW = os.path.join(CACHE, 'wd_modern_marriages_raw.json')
    OUT, PREFIX, FROM, UNTIL = 'wd_modern_marriages.json', 'tp2w', 1600, 1800


def stage_a():
    when = f'?s < "{UNTIL}-01-01T00:00:00Z"^^xsd:dateTime' + (
        f' && ?s >= "{FROM}-01-01T00:00:00Z"^^xsd:dateTime' if FROM else '')
    rows = sparql('''SELECT ?a ?b ?s ?sp ?sc ?pl (SAMPLE(?p1) AS ?pt) (SAMPLE(?p2) AS ?upt) ?sla ?slb WHERE {
  ?a p:P26 ?st . ?st ps:P26 ?b ; pq:P2842 ?pl .
  ?st pqv:P580 [ wikibase:timeValue ?s; wikibase:timePrecision ?sp; wikibase:timeCalendarModel ?sc ] .
  FILTER(''' + when + ''')
  ?st wikibase:rank ?rk . FILTER(?rk != wikibase:DeprecatedRank)
  OPTIONAL { ?pl wdt:P625 ?p1 } OPTIONAL { ?pl wdt:P131 ?up . ?up wdt:P625 ?p2 }
  ?a wikibase:sitelinks ?sla . ?b wikibase:sitelinks ?slb .
} GROUP BY ?a ?b ?s ?sp ?sc ?pl ?sla ?slb''')
    out = []
    for r in rows:
        if not re.fullmatch(r'Q\d+', qid(r['pl']) or '') or not re.fullmatch(r'Q\d+', qid(r['b']) or ''):
            continue
        out.append([qid(r['a']), qid(r['b']), r['s'], int(r['sp']), qid(r['sc']), qid(r['pl']),
                    r.get('pt') or r.get('upt'), int(r['sla']), int(r['slb'])])
    log(f'{len(out)} spouse statements with a place of marriage')
    return out


def stage_b(qids):
    out = {}
    qids = sorted(qids, key=lambda q: int(q[1:]))
    for i in range(0, len(qids), 200):
        v = ' '.join('wd:' + q for q in qids[i:i + 200])
        for r in sparql(f'''SELECT ?x ?l ?m ?d ?w WHERE {{ VALUES ?x {{ {v} }}
  OPTIONAL {{ ?x rdfs:label ?l FILTER(LANG(?l) = "en") }} OPTIONAL {{ ?x rdfs:label ?m FILTER(LANG(?m) = "mul") }}
  OPTIONAL {{ ?x schema:description ?d FILTER(LANG(?d) = "en") }}
  OPTIONAL {{ ?a schema:about ?x; schema:isPartOf <https://en.wikipedia.org/>; schema:name ?w }} }}'''):
            out.setdefault(qid(r['x']), {'label': r.get('l') or r.get('m'), 'desc': r.get('d'), 'enwiki': r.get('w')})
    return out


def ours(data):
    """Marriages our events have: (year, label words)."""
    out = collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if e['i'].startswith(PREFIX):
                continue
            if re.search(r'\bmarr(y|ies|ied|iage)\b|\bwed(s|ding)?\b', e['l'], re.I):
                out[e['y']].append(e['l'])
    return out


def first_word(name):
    w = re.findall(r'[^\W\d_]+', name or '')
    return w[0].lower() if w else ''


def main():
    data = sys.argv[sys.argv.index('--data') + 1] if '--data' in sys.argv else 'data'
    raw = json.load(open(RAW, encoding='utf-8')) if os.path.exists(RAW) else {}
    if '--fetch' in sys.argv or 'rows' not in raw:
        raw['rows'] = stage_a()
    need = ({r[0] for r in raw['rows']} | {r[1] for r in raw['rows']} | {r[5] for r in raw['rows']}) \
        - set(raw.get('names', {}))
    if need:
        raw.setdefault('names', {}).update(stage_b(need))
    with open(RAW, 'w', encoding='utf-8') as f:
        json.dump(raw, f)

    from build_events import to_date
    from open_data import Modern
    from wd_people_early import LEGEND, description
    modern = Modern(data)
    have = ours(data)
    names = raw['names']
    stats = collections.Counter()
    best = {}
    for a, b, s, sp, sc, pl, pt, sla, slb in raw['rows']:
        if sp < 9:
            stats['dated only to the decade or century'] += 1
            continue
        dt = to_date(s, sp, sc)
        m = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', pt or '')
        if dt and (dt[0] >= UNTIL or (FROM and dt[0] < FROM)):
            continue
        if not dt or not m:
            stats['no date or no place'] += 1
            continue
        key = tuple(sorted((a, b)))
        rec = (dt, (round(float(m[1]), 3), round(float(m[2]), 3)), pl, {a: sla, b: slb})
        # the two sides of one marriage can differ in precision: the fuller date wins
        if key not in best or (dt[1], dt[2]) > (best[key][0][1], best[key][0][2]):
            best[key] = rec
    # every date of birth and death Wikidata has for the spouses: a marriage before one was 2, or after one died
    # ("Marriage of Samuel Koechlin and Élisabeth Hofer" in 175, for 1750), is a wrong year (tools/people_sanity.py)
    dates = all_dates(q for k in best for q in k)
    recs, place_of = [], {}
    for (a, b), ((y, mo, d, approx), (lo, la), pl, sls) in best.items():
        na, nb = (names.get(a) or {}), (names.get(b) or {})
        if not na.get('label') or not nb.get('label') or re.fullmatch(r'Q\d+', na['label'] + nb['label']):
            stats['no English name'] += 1
            continue
        if re.search(r'\b(wife|husband|daughter|son|widow) of\b', na['label'] + ' ' + nb['label'], re.I):
            stats['a spouse without a name'] += 1      # "first wife of Ibn Battuta"
            continue
        if LEGEND.search((na.get('desc') or '') + ' ' + (nb.get('desc') or '')):
            stats['legendary'] += 1
            continue
        why = event_doubt(y, [(a, na.get('desc')), (b, nb.get('desc'))], dates, from_age=2)
        if why:
            stats[f'outside a life ({why})'] += 1
            continue
        if MODERN and max(sls.values()) < 8:
            stats['both spouses on fewer than 8 editions'] += 1
            continue
        if sls[b] > sls[a] or (sls[b] == sls[a] and int(b[1:]) < int(a[1:])):
            a, b, na, nb = b, a, nb, na
        wa, wb = first_word(na['label']), first_word(nb['label'])
        if any(wa in t.lower() and wb in t.lower() for y0 in (y - 1, y, y + 1) for t in have.get(y0, ())):
            stats['ours already'] += 1
            continue
        place = (names.get(pl) or {}).get('label')
        label = f'Marriage of {na["label"]} and {nb["label"]}'
        da, db = description(na.get('desc')), description(nb.get('desc'))
        text = f'{na["label"]}{f" ({da})" if da else ""} marries {nb["label"]}{f" ({db})" if db else ""}'
        text += f' at {place}.' if place and not re.fullmatch(r'Q\d+', place) else '.'
        e = {'i': f'{PREFIX}{a[1:]}x{b[1:]}', 'l': label, 'y': y, 't': 'other', 's': max(1, max(sls.values()) // 4),
             'src': f'https://www.wikidata.org/wiki/{a}', 'srcn': 'Wikidata', 'ds': 'CC0', 'd': short_desc(text),
             'lo': lo, 'la': la}
        if mo:
            e['m'] = mo
            if d:
                e['dd'] = d
        if approx:
            e['ya'] = 1
        mc = modern.near(lo, la)
        if mc:
            e['mc'] = mc
        if na.get('enwiki'):
            e['w'] = na['enwiki']
        if place and not re.fullmatch(r'Q\d+', place):
            e['loc'] = place
        place_of[e['i']] = pl
        recs.append(e)
        stats['kept'] += 1
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    stats.update(mark(recs, place_of))
    recs = mend(recs)
    doc = {'source': 'Wikidata (CC0), https://query.wikidata.org/, as tools/wd_marriages.py reads it', 'events': recs}
    with open(os.path.join(TOOLS, 'curated', 'added', OUT), 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    log(f'{OUT}: {len(recs)} records of {len(best)} marriages; ' + ', '.join(f'{k}: {v}' for k, v in sorted(stats.items())))


if __name__ == '__main__':
    main()
