"""Witchcraft accusations in Scotland, 1563 to 1736: the Survey of Scottish Witchcraft as Wikidata holds it.

The Survey of Scottish Witchcraft (Julian Goodare, Lauren Martin, Joyce Miller and Louise Yeoman, University of
Edinburgh, 2003) lists the people known to have been accused of witchcraft in Scotland under the Witchcraft Act of
1563, to its repeal in 1736. In 2019 the University of Edinburgh put every one of them on Wikidata (CC0), with the
Survey's reference (P4478), the place they lived (P551, with the point that project found for it), the steps of their
case as significant events (P793: the witchcraft investigation, with its date as point in time or start time;
arrests, confessions, torture) and, where the Survey records an execution, capital punishment as manner of death
(P1196). The Survey itself is under the University's terms; the Wikidata statements are CC0.

This script groups the accused by the place they lived and the year their case began (the earliest date of their
witchcraft investigation; of another recorded step of the case when it has none) and writes one record for each
place and year ('tp2j…', under violence, like the witch trials already in our events): "Witchcraft investigation of
Isobel Gowdie at Auldearn" for one person, "12 people accused of witchcraft at Dalkeith" for more, with the date the
first case began (the day where the Survey gives one), the names (up to eight), how many were women, and how many the
Survey records as executed. The Survey has the outcome of only some cases: a case it records no execution for may
still have ended in one, and the text says "recorded as executed". Bigger groups weigh more (s 1, 2 from 5 people, 3
from 20). One accused of the people files (a death record of a well-known accused) is not repeated: such a person's
case still counts in its group. Left out: people with no place with a point (79) or no date (17).

Usage: python3 tools/wd_witch_trials.py OUT.json [--data DATA]
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import sparql                                   # noqa: E402
from epica_quakes import MONTH                              # noqa: E402

SRCN = 'Survey of Scottish Witchcraft, as Wikidata holds it'
FEMALE, MALE = 'Q6581072', 'Q6581097'
QUERY = '''SELECT ?p ?pLabel ?id ?sex ?res ?resLabel ?coord ?ev ?evLabel ?d ?prec ?start ?mod ?modLabel ?dod WHERE {
  ?p wdt:P4478 ?id .
  OPTIONAL { ?p wdt:P21 ?sex }
  OPTIONAL { ?p wdt:P551 ?res . OPTIONAL { ?res wdt:P625 ?coord } }
  OPTIONAL { ?p p:P793 ?st . ?st ps:P793 ?ev .
             OPTIONAL { ?st pqv:P585 [ wikibase:timeValue ?d ; wikibase:timePrecision ?prec ] }
             OPTIONAL { ?st pq:P580 ?start } }
  OPTIONAL { ?p wdt:P1196 ?mod }
  OPTIONAL { ?p wdt:P570 ?dod }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". } }'''


def q(uri):
    return uri.rsplit('/', 1)[-1] if uri else None


def when(d, prec):
    """'20 March 1607', 'March 1607' or '1607'."""
    y, m, dd = int(d[:4]), int(d[5:7]), int(d[8:10])
    if prec >= 11:
        return f'{dd} {MONTH[m - 1]} {y}'
    if prec == 10:
        return f'{MONTH[m - 1]} {y}'
    return str(y)


def names(ps, n=8):
    out = [p['name'] for p in ps[:n]]
    if len(ps) > n:
        out.append(f'{len(ps) - n} others')
    return out[0] if len(out) == 1 else ', '.join(out[:-1]) + ' and ' + out[-1]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = args[0]
    data = sys.argv[sys.argv.index('--data') + 1] if '--data' in sys.argv else 'data'
    rows = sparql(QUERY, 'witch_trials_v1')
    people = {}
    for x in rows:
        k = q(x['p'])
        p = people.setdefault(k, {'q': k, 'name': x.get('pLabel') or k, 'id': x['id'], 'sex': q(x.get('sex')),
                                  'res': set(), 'inv': set(), 'other': set(), 'executed': False})
        if x.get('coord'):
            m = re.match(r'Point\(([-\d.]+) ([-\d.]+)\)', x['coord'])
            if m:
                p['res'].add((q(x['res']), x.get('resLabel') or q(x['res']), float(m.group(1)), float(m.group(2))))
        if x.get('modLabel') == 'capital punishment':
            p['executed'] = True
        if x.get('d'):
            d = (x['d'], int(x.get('prec') or 9))
        elif x.get('start'):
            d = (x['start'], 9)          # a start time: its precision is not asked for; the year is sure
        else:
            continue
        (p['inv'] if (x.get('evLabel') or '').startswith('witchcraft investigation') else p['other']).add(d)
    # the accused the people files already have (a death record names the Wikidata item)
    ours = set()
    for f in os.listdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'curated', 'added')):
        if f.startswith('wd_people') and f.endswith('.json'):
            for e in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'curated', 'added', f),
                                    encoding='utf-8'))['events']:
                m = re.match(r'tp[12]p[bd](\d+)$', e['i'])
                if m:
                    ours.add('Q' + m.group(1))
    stats = collections.Counter()
    groups = collections.defaultdict(list)
    for p in people.values():
        if not p['res']:
            stats['left out: no place with a point'] += 1
            continue
        ds = sorted(p['inv']) or sorted(p['other'])
        if not ds:
            stats['left out: no date'] += 1
            continue
        # the earliest date; of two on one day, the more precise
        d = min(ds, key=lambda t: (t[0][:10], -t[1]))
        p['date'] = d
        res = sorted(p['res'])[0]
        groups[(res[0], int(d[0][:4]))].append((p, res))
        stats['accused kept'] += 1
        if p['executed']:
            stats['recorded as executed'] += 1
        if p['q'] in ours:
            stats['in the people files already (counted in its group)'] += 1
    recs = []
    for (rq, y), members in groups.items():
        members.sort(key=lambda t: (t[0]['date'][0], t[0]['name']))
        ps = [t[0] for t in members]
        _, place, lo, la = members[0][1]
        first = ps[0]['date']
        n = len(ps)
        women = sum(1 for p in ps if p['sex'] == FEMALE)
        men = sum(1 for p in ps if p['sex'] == MALE)
        executed = [p for p in ps if p['executed']]
        if n == 1:
            p = ps[0]
            if p['q'] in ours:
                stats['left out: one accused the people files have'] += 1
                continue
            who = {FEMALE: 'a woman', MALE: 'a man'}.get(p['sex'], 'a person')
            label = f'Witchcraft investigation of {p["name"]} at {place}'
            text = (f'{p["name"]}, {who} living at {place}, is recorded as accused of witchcraft, the case beginning '
                    f'{"on " if first[1] >= 11 else "in "}{when(*first)}' +
                    ('; the Survey records the execution' if p['executed'] else '') +
                    f'. Survey of Scottish Witchcraft {p["id"]}.')
            src = f'https://www.wikidata.org/wiki/{p["q"]}'
        else:
            label = f'{n} people accused of witchcraft at {place}'
            sexes = ', '.join(x for x in (f'{women} wom{"a" if women == 1 else "e"}n' if women else '',
                                          f'{men} m{"a" if men == 1 else "e"}n' if men else '') if x)
            begun = (f', the first case beginning {"on " if first[1] >= 11 else "in "}{when(*first)}'
                     if first[1] >= 10 else '')
            text = (f'{n} people living at {place}' + (f' ({sexes})' if sexes else '') +
                    f' are recorded as accused of witchcraft in {y}{begun}: {names(ps)}.' +
                    (f' The Survey records the execution of {len(executed)}.' if executed else ''))
            src = f'https://www.wikidata.org/wiki/{ps[0]["q"]}'
        rec = {'i': f'tp2j{rq[1:]}y{y}', 'l': label, 'y': y, 't': 'violence',
               's': 1 + (n >= 5) + (n >= 20), 'src': src, 'srcn': SRCN, 'ds': 'CC0', 'd': text,
               'lo': round(lo, 4), 'la': round(la, 4), 'loc': place, 'mc': 'GB'}
        if first[1] >= 10:
            rec['m'] = int(first[0][5:7])
            if first[1] >= 11:
                rec['dd'] = int(first[0][8:10])
        recs.append(rec)
        stats['records: one person' if n == 1 else 'records: a group'] += 1
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    with open(out, 'w', encoding='utf-8') as f:
        f.write(json.dumps({'source': 'Wikidata (CC0): the accused of the Survey of Scottish Witchcraft (Goodare, '
                                      'Martin, Miller and Yeoman, University of Edinburgh, 2003), as the University '
                                      'put them on Wikidata in 2019, as tools/wd_witch_trials.py reads them',
                            'events': recs}, ensure_ascii=False, indent=1) + '\n')
    for k, v in sorted(stats.items()):
        print(f'{k}: {v}')
    print(f'{len(recs)} records written to {out}')


if __name__ == '__main__':
    main()
