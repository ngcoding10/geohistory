"""Grand viziers, grand admirals and chief eunuchs of the Ottoman court, and the Peshwas of the Marathas, before 1800,
from Wikidata (CC0).

The rulers pass takes heads of state, and the offices passes take the church and the offices of a city or province:
the ministers of an empire fall between them. Our events told of an Ottoman grand vizier's appointment only where a
year article did ("In an invasion of Persia, Ottoman Empire Grand Vizier Gazi Hüsrev Pasha routs the Persians"). This
script asks Wikidata for the terms (P39, with a start time) of a few offices of the kind, those with more than a
handful of dated terms before 1800, and writes one record for each term ('tp2o…', politics), at the seat of the court
in that year: the grand viziers of the Ottoman Empire (from 1320; under the general "grand vizier" item only for a
subject of the Ottoman Empire) at Söğüt, Bursa from 1326, Edirne from 1365 and Constantinople from 1453; the Kapudan
Pashas, the grand admirals of the fleet, at Gallipoli and at the arsenal of Constantinople from 1515; the Kizlar
Aghas, the chief black eunuchs of the imperial harem (from 1574), at the palace of Topkapı; and the Peshwas, the chief
ministers of the Maratha Empire, at Satara and at Pune from 1728. A person's second term in an office is told too
(grand viziers were often dismissed and recalled), but not a second statement of the same term; a term our events
tell already (the person named in an event of the year or the next or last, other than a birth or death, or in the
office among the rulers of that year) is left out, and so is a term that starts before the holder's birth or after
their death by every date Wikidata has for them (tools/people_sanity.py). The score is 2 for a grand vizier or a
Peshwa, 1 for the others (2 on 10 Wikipedia editions or more).

Usage: python3 tools/wd_court_offices.py [OUT.json] [--data DATA]
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOOLS, sparql                            # noqa: E402
from people_sanity import all_dates, event_doubt            # noqa: E402
from wd_daimyo import details, ordinal, q, when             # noqa: E402

PREFIX = 'tp2o'
UNTIL = 1800
OTTOMAN = 'Q12560'
CAPITAL = [(1326, 'Söğüt', (30.183, 40.017)), (1365, 'Bursa', (29.061, 40.183)),
           (1453, 'Edirne', (26.555, 41.677)), (9999, 'Constantinople', (28.976, 41.008))]
# office: (label title, what it was, score, [(until year, seat, point)], only for subjects of the Ottoman Empire)
OFFICES = {
    'Q15063567': ('Ottoman Grand Vizier', 'the chief minister of the Ottoman sultan', 2, CAPITAL, False),
    'Q18811': ('Ottoman Grand Vizier', 'the chief minister of the Ottoman sultan', 2, CAPITAL, True),
    'Q1068364': ('Kapudan Pasha', 'the grand admiral of the Ottoman fleet', 1,
                 [(1515, 'Gallipoli', (26.671, 40.408)), (9999, 'Constantinople', (28.963, 41.035))], False),
    'Q16896780': ('Kizlar Agha', 'the chief black eunuch of the Ottoman imperial harem, at the palace of Topkapı', 1,
                  [(9999, 'Constantinople', (28.983, 41.011))], False),
    'Q1816155': ('Peshwa', 'the chief minister of the Maratha Empire', 2,
                 [(1728, 'Satara', (74.000, 17.680)), (9999, 'Pune', (73.856, 18.520))], False),
}
NOT_A_PERSON = re.compile(r'^(office|position|post)\b|\b(established|created|vacant)\b|^(none|unknown)$', re.I)
TERMS = '''SELECT ?st ?p ?pos ?s ?sp ?sc ?e ?ep ?ord ?prev ?subject WHERE {
  VALUES ?pos { %s }
  ?p p:P39 ?st . ?st ps:P39 ?pos ; wikibase:rank ?rank . FILTER(?rank != wikibase:DeprecatedRank)
  ?st pqv:P580 [ wikibase:timeValue ?s; wikibase:timePrecision ?sp; wikibase:timeCalendarModel ?sc ] .
  OPTIONAL { ?st pqv:P582 [ wikibase:timeValue ?e; wikibase:timePrecision ?ep ] }
  OPTIONAL { ?st pq:P1545 ?ord }
  OPTIONAL { ?st pq:P1365 ?prev }
  OPTIONAL { ?p wdt:P27 ?subject . FILTER(?subject = wd:%s) }
}''' % (' '.join('wd:' + k for k in OFFICES), OTTOMAN)


def main():
    argv = sys.argv[1:]
    if '--data' in argv:
        del argv[argv.index('--data'):argv.index('--data') + 2]
    args = [a for a in argv if not a.startswith('--')]
    out = args[0] if args else os.path.join(TOOLS, 'curated', 'added', 'wd_court_offices.json')
    data = sys.argv[sys.argv.index('--data') + 1] if '--data' in sys.argv else 'data'
    from build_events import to_date
    from open_data import Modern
    from wd_people_early import description
    modern = Modern(data)
    stats = collections.Counter()
    terms = {}
    for x in sparql(TERMS, 'court_offices_terms_v1'):
        t = terms.setdefault(x['st'], {'p': q(x['p']), 'pos': q(x['pos']), 's': (x['s'], x['sp'], q(x['sc'])),
                                       'e': (x.get('e'), x.get('ep')), 'ord': set(), 'prev': set(), 'subject': False})
        if x.get('ord'):
            t['ord'].add(x['ord'])
        if x.get('prev'):
            t['prev'].add(q(x['prev']))
        if x.get('subject'):
            t['subject'] = True
    stats['terms with a start'] = len(terms)
    det = details({t['p'] for t in terms.values()} | {p for t in terms.values() for p in t['prev']}, 'court')
    # our events of those years that name a person, other than births and deaths, and the accessions of the rulers
    # pass by the person's item (it has grand viziers too, named "Pasha" where the item's label here says "Paşa")
    named, ruled = collections.defaultdict(list), collections.defaultdict(list)
    ev_dir = os.path.join(data, 'events')
    for f in os.listdir(ev_dir):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(1)) > UNTIL or int(m.group(2)) < 1300:
            continue
        for e in json.load(open(os.path.join(ev_dir, f), encoding='utf-8'))['events']:
            if e['i'].startswith(PREFIX) or e['t'] in ('birth', 'death') or not (1300 <= e['y'] <= UNTIL):
                continue
            named[e['y']].append(e['l'] + ' ' + (e.get('d') or '')[:200])
            m = re.match(r'r(Q\d+)-', e['i'])
            if m:
                ruled[(m[1], e['y'])].append(e['l'].lower())
    cand = []
    for st, t in terms.items():
        title, what, score, seats, only_subjects = OFFICES[t['pos']]
        if only_subjects and not t['subject']:
            stats['left out: a grand vizier of another state'] += 1
            continue
        dt = to_date(*t['s'])
        if not dt or dt[3]:
            stats['left out: a start known only to the decade or century'] += 1
            continue
        y, m, d, _ = dt
        if y >= UNTIL:
            stats['left out: from 1800'] += 1
            continue
        p = det.get(t['p']) or {}
        name = (p.get('en') or '').strip()
        if not name or re.fullmatch(r'Q\d+', name):
            stats['left out: no English name'] += 1
            continue
        seat, pt = next((s_, p_) for until, s_, p_ in seats if y < until)
        cand.append((y, m, d, st, t, name, p, title, what, score, seat, pt))
    cand.sort(key=lambda c: (c[0], c[1] or 0, c[2] or 0, c[3]))
    seen, recs = set(), []
    for y, m, d, st, t, name, p, title, what, score, seat, pt in cand:
        if (t['p'], title, y) in seen:
            stats['left out: the same term twice'] += 1
            continue
        seen.add((t['p'], title, y))
        rx = re.compile(r'(^|\W)' + re.escape(name) + r'(\W|$)')
        if any(rx.search(txt) for y0 in (y - 1, y, y + 1) for txt in named.get(y0, ())) or \
                any(title.lower().replace('ottoman ', '') in txt for txt in ruled.get((t['p'], y), ())):
            stats['left out: our events tell it already'] += 1
            continue
        ords = sorted(o for o in t['ord'] if o.isdigit())
        prev = [det.get(x, {}).get('en') for x in sorted(t['prev'], key=lambda x: int(x[1:]))]
        prev = [x for x in prev if x and not re.fullmatch(r'Q\d+', x) and not NOT_A_PERSON.search(x)]
        end = None
        if t['e'][0] and t['e'][1] and int(t['e'][1]) >= 9:
            e_ = to_date(t['e'][0], t['e'][1], t['s'][2])
            end = e_ and e_[0]
        desc = description(p.get('desc')) or ''
        if title.lower().replace('ottoman ', '') in desc.lower():
            desc = ''           # "Kapudan Pasha", "Ottoman grand vizier": the title again
        text = name + (f' ({desc})' if desc else '') + ' becomes ' + \
            (f'the {ordinal(int(ords[0]))} {title}' if len(ords) == 1 else title) + f', {what}' + \
            (f', succeeding {" and ".join(prev[:2])}' if prev else '') + \
            (f', on {when(y, m, d)}' if m and d else (f', in {when(y, m, d)}' if m else '')) + '.'
        if end and end >= y:
            text += f' The term ended in {end}.' if end > y else ' The term ended within the year.'
        sl = p.get('sl') or 0
        ev = {'i': f'{PREFIX}{t["p"][1:]}x{t["pos"][1:]}y{y}', 'l': f'{name} becomes {title}', 'y': y,
              't': 'politics', 's': max(score, 1 + (sl >= 10)), 'src': f'https://www.wikidata.org/wiki/{t["p"]}',
              'srcn': 'Wikidata', 'ds': 'CC0', 'd': text, 'lo': pt[0], 'la': pt[1], 'loc': seat}
        if m:
            ev['m'] = m
            if d:
                ev['dd'] = d
        mc = modern.near(*pt)
        if mc:
            ev['mc'] = mc
        if p.get('enwiki'):
            ev['w'] = p['enwiki']
        ev['_q'], ev['_desc'] = t['p'], desc
        recs.append(ev)
    dates = all_dates({e['_q'] for e in recs})
    kept = []
    for e in recs:
        why = event_doubt(e['y'], [(e['_q'], e['_desc'])], dates)
        if why:
            stats[f'left out: outside the life ({why})'] += 1
            continue
        del e['_q'], e['_desc']
        kept.append(e)
        stats['records: ' + e['l'].split(' becomes ')[-1]] += 1
    kept.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    doc = {'source': 'Wikidata (CC0), https://query.wikidata.org/, as tools/wd_court_offices.py reads it', 'events': kept}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    for k, v in sorted(stats.items()):
        print(f'{k}: {v}')
    print(f'{len(kept)} records written to {out}')


if __name__ == '__main__':
    main()
