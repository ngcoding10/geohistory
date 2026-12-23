"""Lords of the domains of Edo Japan, 1600 to 1871, from Wikidata (CC0).

Our events of East Asia were thinnest from 1600 to 1800 (406 for the whole 18th century, against 14,872 for
Europe), and the offices passes found almost nothing there: a Japanese domain's lord is no bishop, mayor or governor
in Wikidata's classes. Wikidata has an item for the lordship of each domain of the Edo period ("加賀藩主", lord of
the Kaga Domain: a subclass of kinsei daimyō, Q24887524), its holders' terms as positions held (P39) with a start
time, often an end time, an ordinal (P1545) and the lord replaced (P1365), and the domain it heads (P2389), with
the domain's point, headquarters (P159: its castle or jin'ya) or seat (P36).

This script asks for every such term and writes one record ('tp2d…', politics) for each term that starts from 1600
to 1871, when the domains were abolished: "Maeda Tsunanori becomes lord of the Kaga Domain", at the domain's castle
or seat (or its own point), with the person's description, the ordinal, the lord replaced and the year the term
ended. A term of one person in one domain is told once; a lord moved to another domain (a kunigae) has a record
for each. Left out: a term with no English name for the person or the domain, a domain with no point, a date known
only to the century, and a term that starts before the holder's birth or after their death by every date Wikidata
has for them (tools/people_sanity.py). The score is 1, 2 for a lord on 10 Wikipedia editions or more, 3 on 25.
Dates are as Wikidata gives them: those of the Edo period were reckoned in the Japanese calendar, and a day or month
converted from it may be off.

Usage: python3 tools/wd_daimyo.py [OUT.json] [--data DATA]
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOOLS, sparql                            # noqa: E402
from epica_quakes import MONTH                              # noqa: E402
from people_sanity import all_dates, event_doubt            # noqa: E402

CLASS = 'Q24887524'     # kinsei daimyō
PREFIX = 'tp2d'
UNTIL = 1872            # the domains were abolished in 1871
SRCN = 'Wikidata'
TERMS = '''SELECT ?st ?p ?pos ?s ?sp ?sc ?e ?ep ?ord ?prev ?dom WHERE {
  ?pos wdt:P279 wd:%s .
  ?p p:P39 ?st . ?st ps:P39 ?pos ; wikibase:rank ?rank . FILTER(?rank != wikibase:DeprecatedRank)
  ?st pqv:P580 [ wikibase:timeValue ?s; wikibase:timePrecision ?sp; wikibase:timeCalendarModel ?sc ] .
  OPTIONAL { ?st pqv:P582 [ wikibase:timeValue ?e; wikibase:timePrecision ?ep ] }
  OPTIONAL { ?st pq:P1545 ?ord }
  OPTIONAL { ?st pq:P1365 ?prev }
  OPTIONAL { ?pos wdt:P2389 ?dom }
}''' % CLASS
DETAILS = '''SELECT ?i ?en ?desc ?sl ?enwiki ?c ?hq ?hqen ?hqc ?cap ?capen ?capc ?in ?inen ?inc WHERE {
  VALUES ?i { %s }
  OPTIONAL { ?i rdfs:label ?en FILTER(LANG(?en) = "en") }
  OPTIONAL { ?i schema:description ?desc FILTER(LANG(?desc) = "en") }
  OPTIONAL { ?i wikibase:sitelinks ?sl }
  OPTIONAL { ?enwiki schema:about ?i ; schema:isPartOf <https://en.wikipedia.org/> }
  OPTIONAL { ?i wdt:P625 ?c }
  OPTIONAL { ?i wdt:P159 ?hq . ?hq wdt:P625 ?hqc . OPTIONAL { ?hq rdfs:label ?hqen FILTER(LANG(?hqen) = "en") } }
  OPTIONAL { ?i wdt:P36 ?cap . ?cap wdt:P625 ?capc . OPTIONAL { ?cap rdfs:label ?capen FILTER(LANG(?capen) = "en") } }
  OPTIONAL { ?i wdt:P131 ?in . ?in wdt:P625 ?inc . OPTIONAL { ?in rdfs:label ?inen FILTER(LANG(?inen) = "en") } }
}'''


def q(uri):
    return uri.rsplit('/', 1)[-1] if uri else None


def point(wkt):
    m = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', wkt or '')
    return (round(float(m.group(1)), 4), round(float(m.group(2)), 4)) if m else None


def details(qids, key='daimyo'):
    out = {}
    qids = sorted(qids, key=lambda x: int(x[1:]))
    for k in range(0, len(qids), 250):
        part = qids[k:k + 250]
        rows = sparql(DETAILS % ' '.join('wd:' + x for x in part), f'{key}_details_v2_{k}_{len(part)}_{part[0]}')
        for x in rows:
            i = q(x['i'])
            r = out.setdefault(i, {'en': None, 'desc': None, 'sl': 0, 'enwiki': None, 'pt': None, 'seat': None,
                                   'in': None})
            r['en'] = r['en'] or x.get('en')
            r['desc'] = r['desc'] or x.get('desc')
            r['sl'] = max(r['sl'], int(x.get('sl') or 0))
            if x.get('enwiki') and not r['enwiki']:
                r['enwiki'] = re.sub(r'^https://en\.wikipedia\.org/wiki/', '', x['enwiki'])
            r['pt'] = r['pt'] or point(x.get('c'))
            # the castle or jin'ya first, then the seat; one with an English name
            for key, name in (('hqc', 'hqen'), ('capc', 'capen')):
                if x.get(key) and x.get(name) and not r['seat']:
                    r['seat'] = (x[name], point(x[key]))
            # where Wikidata puts a domain with no point of its own: a town or a province, so an approximate place
            if x.get('inc') and x.get('inen') and not r['in']:
                r['in'] = (x['inen'], point(x['inc']))
    return out


def when(y, m, d):
    if m and d:
        return f'{d} {MONTH[m - 1]} {y}'
    if m:
        return f'{MONTH[m - 1]} {y}'
    return str(y)


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def main():
    argv = sys.argv[1:]
    if '--data' in argv:
        del argv[argv.index('--data'):argv.index('--data') + 2]
    args = [a for a in argv if not a.startswith('--')]
    out = args[0] if args else os.path.join(TOOLS, 'curated', 'added', 'wd_daimyo.json')
    data = sys.argv[sys.argv.index('--data') + 1] if '--data' in sys.argv else 'data'
    from build_events import to_date
    from open_data import Modern
    from wd_people_early import description
    modern = Modern(data)
    stats = collections.Counter()
    terms = {}
    for x in sparql(TERMS, 'daimyo_terms_v1'):
        st = x['st']
        t = terms.setdefault(st, {'p': q(x['p']), 'pos': q(x['pos']), 's': (x['s'], x['sp'], q(x['sc'])),
                                  'e': (x.get('e'), x.get('ep')), 'ord': set(), 'prev': set(), 'dom': set()})
        if x.get('ord'):
            t['ord'].add(x['ord'])
        if x.get('prev'):
            t['prev'].add(q(x['prev']))
        if x.get('dom'):
            t['dom'].add(q(x['dom']))
    stats['terms with a start'] = len(terms)
    need = {t['p'] for t in terms.values()} | {d for t in terms.values() for d in t['dom']} | \
           {p for t in terms.values() for p in t['prev']}
    det = details(need)
    # our events that already tell of a lord's succession: "<name> becomes ..." within a year
    told = collections.defaultdict(set)
    ev_dir = os.path.join(data, 'events')
    for f in os.listdir(ev_dir):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(ev_dir, f), encoding='utf-8'))['events']:
            if e['i'].startswith(PREFIX) or not (1590 <= e['y'] <= UNTIL):
                continue
            m = re.match(r'^(.+?) (?:becomes|succeeds|inherits)\b', e['l'])
            if m:
                told[m.group(1).lower()].add(e['y'])
    cand = []
    for st, t in terms.items():
        dt = to_date(*t['s'])
        if not dt or dt[3]:
            stats['left out: a start known only to the decade or century'] += 1
            continue
        y, m, d, _ = dt
        if not (1600 <= y < UNTIL):
            stats['left out: before 1600 or after 1871'] += 1
            continue
        doms = sorted(t['dom'], key=lambda x: int(x[1:]))
        dom = doms[0] if doms else None
        p, dd = det.get(t['p']) or {}, det.get(dom) or {}
        name = (p.get('en') or '').strip()
        if not name or re.fullmatch(r'Q\d+', name):
            stats['left out: no English name for the lord'] += 1
            continue
        dname = (dd.get('en') or '').strip()
        if not dom or not dname:
            stats['left out: no domain with an English name'] += 1
            continue
        seat, approx = dd.get('seat'), False
        pt = (seat and seat[1]) or dd.get('pt')
        if not pt and dd.get('in'):
            seat, approx = dd['in'], True
            pt = seat[1]
            stats['placed at the town or province the domain is in (approximate)'] += 1
        if not pt:
            stats['left out: a domain with no point'] += 1
            continue
        cand.append((y, m, d, st, t, name, p, dom, dname, dd, seat, pt, approx))
    cand.sort(key=lambda c: (c[0], c[1] or 0, c[2] or 0, c[3]))
    seen, recs = set(), []
    for y, m, d, st, t, name, p, dom, dname, dd, seat, pt, approx in cand:
        if (t['p'], dom) in seen:
            stats['left out: a second term in the same domain'] += 1
            continue
        seen.add((t['p'], dom))
        if any(abs(y0 - y) <= 1 for y0 in told.get(name.lower(), ())):
            stats['left out: our events tell it already'] += 1
            continue
        title = dname if dname.lower().startswith('the ') else f'the {dname}'
        ords = sorted(o for o in t['ord'] if o.isdigit())
        nth = f'the {ordinal(int(ords[0]))} lord' if len(ords) == 1 else 'lord'
        prev = [det.get(x, {}).get('en') for x in sorted(t['prev'], key=lambda x: int(x[1:]))]
        prev = [x for x in prev if x and not re.fullmatch(r'Q\d+', x)]
        end = None
        if t['e'][0] and t['e'][1] and int(t['e'][1]) >= 9:
            e_ = to_date(t['e'][0], t['e'][1], t['s'][2])
            end = e_ and e_[0]
        # "([松平信直] daimyo of the middle Edo period ...)", "(15 May 1820 - certain 30 Nov 1889)"
        desc = description(re.sub(r'\[[^\]]*\]\s*|\bcertain\b', '', p.get('desc') or '')) or ''
        text = name + (f' ({desc})' if desc else '') + \
            f' becomes {nth} of {title}' + (f', {"in" if approx else "at"} {seat[0]}' if seat else '') + \
            (f', succeeding {" and ".join(prev[:2])}' if prev else '') + \
            (f', on {when(y, m, d)}' if m and d else (f', in {when(y, m, d)}' if m else '')) + '.'
        if end and end >= y:
            text += f' The term ended in {end}.' if end > y else ' The term ended within the year.'
        sl = p.get('sl') or 0
        ev = {'i': f'{PREFIX}{t["p"][1:]}x{dom[1:]}', 'l': f'{name} becomes lord of {title}', 'y': y, 't': 'politics',
              's': 1 + (sl >= 10) + (sl >= 25), 'src': f'https://www.wikidata.org/wiki/{t["p"]}', 'srcn': SRCN,
              'ds': 'CC0', 'd': text, 'lo': pt[0], 'la': pt[1], 'loc': seat[0] if seat else dname}
        if m:
            ev['m'] = m
            if d:
                ev['dd'] = d
        mc = modern.near(*pt)
        if mc:
            ev['mc'] = mc
        if approx:
            ev['ap'] = 1
        if p.get('enwiki'):
            ev['w'] = p['enwiki']
        ev['_q'], ev['_desc'] = t['p'], desc
        recs.append(ev)
    # a term before the holder's birth or after their death by every date Wikidata has for them is a wrong year
    dates = all_dates({e['_q'] for e in recs})
    kept = []
    for e in recs:
        why = event_doubt(e['y'], [(e['_q'], e['_desc'])], dates)
        if why:
            stats[f'left out: outside the life ({why})'] += 1
            continue
        del e['_q'], e['_desc']
        kept.append(e)
        stats['records'] += 1
    kept.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    doc = {'source': 'Wikidata (CC0), https://query.wikidata.org/, as tools/wd_daimyo.py reads it', 'events': kept}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    for k, v in sorted(stats.items()):
        print(f'{k}: {v}')
    print(f'{len(kept)} records written to {out}')


if __name__ == '__main__':
    main()
