#!/usr/bin/env python3
"""Church and city offices of the years before 1600, from Wikidata (CC0): "X becomes Bishop of Y".

The rulers pass (tools/fetch_rulers.py) asks for heads of state and government. The bishops, archbishops,
patriarchs, abbots and abbesses of antiquity and the Middle Ages, and the mayors, sheriffs and governors of cities
and provinces, were not there: before 1600 our events had 22 church offices and 3 Lord Mayors of London, while
Wikidata has some 35,000 such terms. This pass asks Wikidata for them:

  A. the positions held (P39) with a start (P580) before 1600, and which of them are an office of the church (a
     bishop, archbishop, patriarch, abbot or abbess, at any depth of "instance of" or "subclass of") or of a city or
     province (a mayor or a governor, the Sheriffs of London, the Captains Regent of San Marino). Titular,
     auxiliary and coadjutor bishops, bishops-elect and administrators are left out: a titular see has no bishop
     at it, and the others are not its bishop;
  B. every such statement of a person (P31 human) on one or more Wikipedia editions: its start and end, and the
     diocese (P708), the "of" (P642) or the jurisdiction (P1001) it names (else the office's own jurisdiction);
  C. the place of the see, the abbey or the city: the headquarters (P159) or capital (P36) of that jurisdiction,
     else its own point (P625) when it is a diocese, a religious house or a settlement; and the English names.

    python3 tools/wd_offices.py [--fetch] [--data data]

Writes tools/curated/added/wd_offices.json ('tp1r…'): "X becomes Bishop of Y" (religion) or "X becomes Lord Mayor
of London" (politics), in the year the term starts (a date known only to the decade is shown as "c."; one known
only to the century is left out), at the see, abbey or city. A term our events already have (the same person, or
the same name, becoming something within a year) is left out, and so is a person's second term in the same office;
at most 30 a year, the best known first, and 10 in one of today's countries. The score is a fifth of the person's
Wikipedia editions (a birth or a death scores a third): an office is less news than the person, and a pope's
earlier sees ("Julius II becomes Bishop of Mende") should not lead a year.
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CACHE, TOOLS, log, qid, short_desc, sparql   # noqa: E402

RAW = os.path.join(CACHE, 'wd_offices_raw.json')
OUT = 'wd_offices.json'
CAP_YEAR = 30
CAP_COUNTRY = 10
BEFORE = '1600-01-01T00:00:00Z'

CHURCH = {'Q29182': 'Bishop', 'Q49476': 'Archbishop', 'Q171692': 'Patriarch', 'Q103163': 'Abbot', 'Q1646408': 'Abbess'}
CIVIC = {'Q30185': 'Mayor', 'Q132050': 'Governor', 'Q258045': 'Captain Regent', 'Q7495002': 'Sheriff'}
# not the bishop of the see: a titular see has no bishop at it; the others assist, wait or stand in
NOT_HELD = {'Q948657', 'Q50362553', 'Q75178', 'Q4010330', 'Q1993358', 'Q19546'}
NOT_HELD_LABEL = re.compile(r'titular|auxiliary|coadjutor|\belect\b|administrator|emerit|vicar|suffragan|'
                            r'\bdean\b|chapter|canon|archdeacon|chorbishop|cardinal|nuncio|legate|inquisitor', re.I)
# a place of its own: a diocese, a religious house or a settlement (the point of a province is its middle)
OWN_POINT = ['Q665487', 'Q2288631', 'Q44613', 'Q160742', 'Q16970', 'Q486972', 'Q1549591', 'Q515', 'Q3957']


# sees whose seat moved, or that were only a title for part of the time: (until year, place, (lon, lat)), a
# None place leaving the years out (the Latin patriarchs after the crusader states fell were titular)
ALEXANDRIA, CAIRO, ANTIOCH = (29.919, 31.2), (31.236, 30.044), (36.161, 36.202)
SEAT_YEARS = {
    'Pope of the Coptic Orthodox Church': [(1047, 'Alexandria', ALEXANDRIA), (1600, 'Cairo', CAIRO)],
    'Greek Orthodox Patriarch of Antioch': [(1342, 'Antioch', ANTIOCH), (1600, 'Damascus', (36.306, 33.511))],
    'Patriarch of Antioch': [(1342, 'Antioch', ANTIOCH), (1600, None, None)],
    'Catholicos of All Armenians': [(484, 'Vagharshapat', (44.29, 40.162)), (1441, None, None),
                                    (1600, 'Vagharshapat', (44.29, 40.162))],
    'Latin Patriarch of Jerusalem': [(1187, 'Jerusalem', (35.231, 31.778)), (1191, None, None),
                                     (1291, 'Acre', (35.07, 32.927)), (1600, None, None)],
    'Latin Patriarch of Antioch': [(1268, 'Antioch', ANTIOCH), (1600, None, None)],
    'Latin Patriarch of Constantinople': [(1261, 'Constantinople', (28.976, 41.012)), (1600, None, None)],
    'Latin Patriarch of Alexandria': [(1600, None, None)],
    # and four that Wikidata places elsewhere (Coron is Koroni in Messenia, not Koroneia in Boeotia)
    'Lord Lieutenant of Ireland': [(1600, 'Dublin', (-6.26, 53.35))],
    'Bishop of Coron': [(1600, 'Koroni', (21.961, 36.796))],
    'Bishop of Sarlat': [(1600, 'Sarlat', (1.217, 44.89))],
    'Catholicos-Patriarch of All Georgia': [(1600, 'Mtskheta', (44.717, 41.846))],
    'Governor of New France': [(1600, None, None)],     # Quebec, its capital, was founded in 1608
}
# no see to place them at, or a title of later times
DROP_TITLES = {'Primate of Poland', 'Syriac Patriarch of Antioch', 'Archbishop of Munich and Freising', 'Bishop of Meath',
               'Catholicos Patriarch of the Assyrian Church of the East',
               # placed at the capital of an empire (Toledo), or at one the office had only part of the time
               'Governor of Rio de la Plata', 'Governor-General of the Philippines', 'Beylerbey of Yemen',
               'Governor General of the Kingdom of Mallorca', 'Lieutenant General of the Kingdom of Majorca'}
LOC_NAMES = {'Coop of Brussels': 'Brussels', 'Toledo city': 'Toledo', 'Zamora city': 'Zamora'}
# khans that Wikidata files as governors
NOT_GOVERNOR = re.compile(r'^Governor of (the )?(Golden Horde|Chagatai Khanate|Ilkhanate|Karakhanid Khanate)$')


def statements_count():
    rows = sparql(f'''SELECT ?pos (COUNT(?st) AS ?n) WHERE {{
  ?st ps:P39 ?pos ; pq:P580 ?s . FILTER(?s < "{BEFORE}"^^xsd:dateTime) }} GROUP BY ?pos''')
    return {qid(r['pos']): int(r['n']) for r in rows}


def classify(positions):
    """{position: root} for the offices of the church and of cities among the positions."""
    roots = {**CHURCH, **CIVIC}
    rv = ' '.join('wd:' + r for r in roots)
    hits = collections.defaultdict(set)
    pos = sorted(positions)
    for i in range(0, len(pos), 250):
        v = ' '.join('wd:' + p for p in pos[i:i + 250])
        for r in sparql(f'''SELECT DISTINCT ?p ?root WHERE {{ VALUES ?p {{ {v} }} VALUES ?root {{ {rv} }}
  ?p (wdt:P31|wdt:P279)/wdt:P279* ?root . }}'''):
            hits[qid(r['p'])].add(qid(r['root']))
    for p in pos:
        if p in roots:
            hits[p].add(p)
    out = {}
    order = list(CHURCH) + list(CIVIC)     # an archbishop is a bishop too: the narrowest root names the record
    for p, rs in hits.items():
        rs = sorted(rs, key=order.index)
        church = [r for r in rs if r in CHURCH]
        out[p] = (church or rs)[-1] if church else rs[0]
    return out


def statements(positions, counts):
    out = []
    batch, n = [], 0
    groups = []
    for p in sorted(positions, key=lambda p: -counts.get(p, 0)):
        if batch and n + counts.get(p, 0) > 4000:
            groups.append(batch)
            batch, n = [], 0
        batch.append(p)
        n += counts.get(p, 0)
    if batch:
        groups.append(batch)
    for gi, g in enumerate(groups):
        v = ' '.join('wd:' + p for p in g)
        q = f'''SELECT ?person ?pos ?s ?sp ?sc ?e ?ep ?j708 ?j642 ?j1001 ?sl WHERE {{ VALUES ?pos {{ {v} }}
  ?st ps:P39 ?pos . ?person p:P39 ?st . ?person wdt:P31 wd:Q5 .
  ?st pqv:P580 [ wikibase:timeValue ?s; wikibase:timePrecision ?sp; wikibase:timeCalendarModel ?sc ] .
  FILTER(?s < "{BEFORE}"^^xsd:dateTime)
  ?st wikibase:rank ?rk . FILTER(?rk != wikibase:DeprecatedRank)
  OPTIONAL {{ ?st pqv:P582 [ wikibase:timeValue ?e; wikibase:timePrecision ?ep ] }}
  OPTIONAL {{ ?st pq:P708 ?j708 }} OPTIONAL {{ ?st pq:P642 ?j642 }} OPTIONAL {{ ?st pq:P1001 ?j1001 }}
  ?person wikibase:sitelinks ?sl . FILTER(?sl >= 1) }}'''
        try:
            rs = sparql(q)
        except Exception as ex:     # noqa: BLE001
            log(f'  batch {gi} failed ({ex}); one office at a time')
            rs = []
            for p in g:
                try:
                    rs += sparql(q.replace(v, 'wd:' + p))
                except Exception as ex2:    # noqa: BLE001
                    log(f'    {p} failed: {ex2}')
        for r in rs:
            j = item(r.get('j708')) or item(r.get('j642')) or item(r.get('j1001'))
            out.append([qid(r['person']), qid(r['pos']), r['s'], int(r['sp']), qid(r['sc']), r.get('e'),
                        int(r['ep']) if r.get('ep') else None, j, int(r['sl'])])
        log(f'  offices {sum(len(x) for x in groups[:gi + 1])}/{len(positions)}: {len(out)} statements')
    return out


def details(qids):
    """English (or language-neutral) name, description and Wikipedia title."""
    out = {}
    qids = sorted(qids, key=lambda q: int(q[1:]))
    for i in range(0, len(qids), 200):
        v = ' '.join('wd:' + q for q in qids[i:i + 200])
        for r in sparql(f'''SELECT ?x ?l ?m ?d ?w WHERE {{ VALUES ?x {{ {v} }}
  OPTIONAL {{ ?x rdfs:label ?l FILTER(LANG(?l) = "en") }} OPTIONAL {{ ?x rdfs:label ?m FILTER(LANG(?m) = "mul") }}
  OPTIONAL {{ ?x schema:description ?d FILTER(LANG(?d) = "en") }}
  OPTIONAL {{ ?a schema:about ?x; schema:isPartOf <https://en.wikipedia.org/>; schema:name ?w }} }}'''):
            out.setdefault(qid(r['x']), {'label': r.get('l') or r.get('m'), 'desc': r.get('d'), 'enwiki': r.get('w')})
        if i % 4000 == 0:
            log(f'  names {min(i + 200, len(qids))}/{len(qids)}')
    return out


def places(qids):
    """{jurisdiction: {'own': point or None, 'hq': [place, point], 'cap': [place, point], 'up': [office P1001/P2389]}}"""
    out = {}
    qids = sorted(qids, key=lambda q: int(q[1:]))
    ov = ' '.join('wd:' + c for c in OWN_POINT)
    for i in range(0, len(qids), 150):
        v = ' '.join('wd:' + q for q in qids[i:i + 150])
        for r in sparql(f'''SELECT ?x (SAMPLE(?c) AS ?own) (SAMPLE(?h) AS ?hq) (SAMPLE(?hc) AS ?hqpt) (SAMPLE(?k) AS ?cap)
  (SAMPLE(?kc) AS ?cappt) (SAMPLE(?ok) AS ?isplace) (SAMPLE(?j) AS ?jur) WHERE {{ VALUES ?x {{ {v} }}
  OPTIONAL {{ ?x wdt:P625 ?c }}
  OPTIONAL {{ ?x wdt:P159 ?h . ?h wdt:P625 ?hc }}
  OPTIONAL {{ ?x wdt:P36 ?k . ?k wdt:P625 ?kc }}
  OPTIONAL {{ VALUES ?oc {{ {ov} }} ?x wdt:P31/wdt:P279* ?oc . BIND(1 AS ?ok) }}
  OPTIONAL {{ ?x wdt:P1001|wdt:P2389 ?j }} }} GROUP BY ?x'''):
            out[qid(r['x'])] = {'own': r.get('own') if r.get('isplace') else None,
                                'hq': [item(r['hq']), r['hqpt']] if item(r.get('hq')) else None,
                                'cap': [item(r['cap']), r['cappt']] if item(r.get('cap')) else None,
                                'jur': item(r.get('jur'))}
        if i % 3000 == 0:
            log(f'  places {min(i + 150, len(qids))}/{len(qids)}')
    return out


def item(x):
    """A Wikidata item's id, or None for an unknown value (a blank node)."""
    q = qid(x) if x else None
    return q if q and re.fullmatch(r'Q\d+', q) else None


def seats(names_):
    """{name: [[item, sitelinks, point, label]]}: the items of that English name that have a point (a town of
    France is a "commune", which Wikidata does not always make a settlement; the caller keeps those near the place
    the office names)."""
    out = {n: [] for n in names_}
    names_ = sorted(names_)
    for i in range(0, len(names_), 80):
        v = ' '.join('"' + n.replace('\\', '').replace('"', '') + '"@en' for n in names_[i:i + 80])
        try:
            rs = sparql(f'''SELECT ?name ?x ?sl ?pt WHERE {{ VALUES ?name {{ {v} }}
  ?x rdfs:label ?name ; wdt:P625 ?pt ; wikibase:sitelinks ?sl . FILTER(?sl >= 3) }}''')
        except Exception as ex:     # noqa: BLE001
            log(f'  seats batch {i} failed: {ex}')
            continue
        for r in rs:
            out.setdefault(r['name'], [])
            x = [qid(r['x']), int(r['sl']), r['pt'], r['name']]
            if x not in out[r['name']]:
                out[r['name']].append(x)
    return out


def norm(t):
    import unicodedata
    t = ''.join(c for c in unicodedata.normalize('NFKD', t or '') if not unicodedata.combining(c)).lower()
    return ' '.join(re.findall(r'[a-z0-9]+', t))


def seat_of(title):
    """"Bishop of Kildare and Leighlin" -> "Kildare"; "Sheriff of the City of London" -> "City of London"."""
    t = re.sub(r'^.*? of (?:the )?', '', title, count=1)
    return re.split(r' and |,|–| \(', t)[0].strip()


def km(a, b):
    import math
    dx = (a[0] - b[0]) * math.cos(math.radians((a[1] + b[1]) / 2))
    return 111.2 * math.hypot(dx, a[1] - b[1])


def point(p):
    m = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', p or '')
    return (round(float(m[1]), 3), round(float(m[2]), 3)) if m else None


SEE = re.compile(r'^(?:(?:Roman |Latin |Greek |Ancient |Former |Old |Catholic |Orthodox |Titular )+)?(?:the )?'
                 r'(Arch)?(?:diocese|eparchy|archeparchy|see|bishopric|episcopal see|prince-bishopric)\s+of\s+(.+)$', re.I)


def tidy_title(t):
    """"Roman Catholic Bishop of Verdun" -> "Bishop of Verdun"; "Bishop of the Roman Catholic Diocese of Girona" ->
    "Bishop of Girona"; "archbishop of Sens" -> "Archbishop of Sens"."""
    t = re.sub(r'\s*\([^)]*\)$', '', t.strip())
    t = re.sub(r'^(?:Roman )?Cat?holic\s+', '', t, flags=re.I)     # "Roman Caholic Bishop of Bologna" too
    m = re.match(r'^((?:Arch)?bishop|Patriarch|Abbot|Abbess)s?\s+of\s+(?:the\s+)?(?:(?:Roman |Ancient |Catholic |Former |Latin )+)?'
                 r'(?:Arch)?(?:diocese|eparchy|see|bishopric)\s+of\s+(.+)$', t, re.I)
    if m:
        t = f'{m[1]} of {m[2]}'
    t = re.sub(r'^(Bishop|Archbishop|Abbot|Abbess)(?:s|es) of ', r'\1 of ', t)
    t = re.sub(r',\s*(Scotland|England|Ireland|Wales|Portugal|Spain|France|Italy|Germany|México|Mexico|historical)\b.*$',
               '', t)
    t = TITLE_FIX.get(t, t)
    return t[:1].upper() + t[1:]


# sees Wikidata names as they were joined in modern times
TITLE_FIX = {'Archbishop of Albi, Castres and Lavaur': 'Bishop of Albi',
             'Bishop of Pamiers, Couserans and Mirepoix': 'Bishop of Pamiers',
             'Bishop of Digne-les-Bains, Riez and Sisteron': 'Bishop of Digne',
             'Bishop of Volodymyr (Włodzimierz) and Brėst': 'Bishop of Volodymyr'}


def title_from(root, jur_label):
    """The title of a general office ("diocesan bishop", "abbot", "mayor") held of the place a statement names."""
    if not jur_label:
        return None
    m = SEE.match(jur_label)
    if m and root in ('Q29182', 'Q49476'):
        return tidy_title(f'{"Archbishop" if m[1] or root == "Q49476" else "Bishop"} of {m[2]}')
    jur = re.sub(r'\s*\([^)]*\)$', '', jur_label).strip()
    if root in ('Q29182', 'Q49476') and re.search(r'diocese|eparchy|\bsee\b', jur, re.I):
        return None     # "Diocese of X and Y in the Z": no title to make of it
    return tidy_title(f'{CHURCH.get(root) or CIVIC.get(root)} of {jur}')


def ours(data):
    """(person, year) and (name, year) of the terms our events have ("X becomes …")."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from event_patch import person_key
    by_q, by_name = set(), set()
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if e['i'].startswith('tp1r') or ' becomes ' not in e['l']:
                continue
            for q in re.findall(r'Q\d+', e['i']):
                by_q.add((q, e['y']))
            by_name.add((person_key(e['l'].split(' becomes ')[0]), e['y']))
    return by_q, by_name, person_key


def main():
    data = sys.argv[sys.argv.index('--data') + 1] if '--data' in sys.argv else 'data'
    raw = json.load(open(RAW, encoding='utf-8')) if os.path.exists(RAW) else {}
    fetch = '--fetch' in sys.argv
    if fetch or 'counts' not in raw:
        raw['counts'] = statements_count()
        log(f'{len(raw["counts"])} offices with a term before 1600')
    if fetch or 'roots' not in raw:
        raw['roots'] = classify(raw['counts'])
        log(f'{len(raw["roots"])} of them of the church or of a city')
    if fetch or 'names' not in raw:
        raw['names'] = details(list(raw['roots']))
    keep = {p: r for p, r in raw['roots'].items()
            if p not in NOT_HELD and not NOT_HELD_LABEL.search((raw['names'].get(p) or {}).get('label') or '')}
    if fetch or 'terms' not in raw:
        raw['terms'] = statements(keep, raw['counts'])
        with open(RAW, 'w', encoding='utf-8') as f:
            json.dump(raw, f)
    if fetch or 'places' not in raw:
        jur = {t[7] for t in raw['terms'] if t[7]} | set(keep)
        raw['places'] = places(jur)
        up = {v['jur'] for v in raw['places'].values() if v.get('jur')} - set(raw['places'])
        raw['places'].update(places(up))
        with open(RAW, 'w', encoding='utf-8') as f:
            json.dump(raw, f)
    need = ({t[0] for t in raw['terms']} | {t[7] for t in raw['terms'] if t[7]}
            | {v['jur'] for v in raw['places'].values() if v.get('jur')}
            | {x[0] for v in raw['places'].values() for x in (v.get('hq'), v.get('cap')) if x}) - set(raw['names'])
    if need:
        raw['names'].update(details(need))
        with open(RAW, 'w', encoding='utf-8') as f:
            json.dump(raw, f)

    from build_events import to_date
    from open_data import Modern
    from wd_people_early import LEGEND, description
    modern = Modern(data)
    by_q, by_name, person_key = ours(data)
    names, pl = raw['names'], raw['places']

    def options(j, civic):
        """The places a jurisdiction offers, [(point, name)], in the order to try them. The headquarters a church
        office has on Wikidata is often its seat of today (the bishops of Basel at Solothurn, of Gurk at Klagenfurt)
        and that of a city office its town hall; the Holy See is no bishop's see but Rome's."""
        v = pl.get(j) or {}
        own = [(point(v['own']), (names.get(j) or {}).get('label'))] if v.get('own') and point(v['own']) else []
        hq, cap = [], []
        for k, lst in (('hq', hq), ('cap', cap)):
            if v.get(k) and point(v[k][1]):
                lst.append((point(v[k][1]), (names.get(v[k][0]) or {}).get('label')))
        out = own + cap if civic else hq + cap + own
        return [o for o in out if not re.search(r'Vatican|Holy See', o[1] or '')]

    def place(title, opts, civic=False):
        """The place whose name the title gives (not a diocese's own point, which can be the middle of its land);
        else the best known item of that name (on 10 editions or more: "Ireland" is also a hamlet in Bedfordshire)
        within 250 km of the place the office names; else a diocese of that name;
        else the place the office names."""
        seat = norm(seat_of(title))

        def named(o):
            return bool(o[1] and seat) and (seat in norm(o[1]) or norm(o[1]) in norm(title))

        def diocese(o):
            return re.search(r'diocese|\bsee\b|eparchy|bishopric|patriarchate', o[1] or '', re.I)
        for o in opts:
            if named(o) and not diocese(o):
                return o
        # a governor's title names a province ("Governor of New France"), whose point is its middle
        near = [] if civic else [c for c in raw['seats'].get(seat_of(title)) or [] if point(c[2]) and
                c[1] >= 10 and (km(point(c[2]), opts[0][0]) <= 250 if opts else c[1] >= 20)]
        if near:
            c = max(near, key=lambda c: c[1])
            return point(c[2]), c[3]
        for o in opts:
            if named(o):
                return o
        return opts[0] if opts else (None, None)

    stats = collections.Counter()
    pending = []
    for person, pos, s, sp, sc, e, ep, j, sl in raw['terms']:
        if pos not in keep:
            continue
        root = keep[pos]
        civic = root in CIVIC
        if sp < 8:
            stats['dated only to the century'] += 1
            continue
        dt = to_date(s, sp, sc)
        if not dt:
            stats['no date'] += 1
            continue
        own_j = (pl.get(pos) or {}).get('jur')
        own_opts = options(own_j, civic) if own_j else []
        if own_opts:    # "Bishop of Verdun": the office names its see
            opts, jur = own_opts, own_j
            title = tidy_title((names.get(pos) or {}).get('label') or '')
        elif j:         # "diocesan bishop" of the diocese the statement names
            opts, jur = options(j, civic), j
            title = title_from(root, (names.get(j) or {}).get('label'))
            if not opts:
                stats['no place'] += 1
                continue
        else:
            stats['no see or city'] += 1
            continue
        if not title or re.search(r'\bQ\d+\b', title) or ' of ' not in title:
            stats['no title'] += 1
            continue
        if title in DROP_TITLES or NOT_GOVERNOR.match(title):
            stats['no see, or not the office'] += 1
            continue
        title = re.sub(r'\s+', ' ', title).strip()
        pending.append((person, pos, root, title, dt, e, ep, sc, opts, jur, sl, bool(own_opts)))
    need = {seat_of(p[3]) for p in pending} - set(raw.get('seats', {}))
    if need:
        raw.setdefault('seats', {}).update(seats(need))
        with open(RAW, 'w', encoding='utf-8') as f:
            json.dump(raw, f)
    cand = []
    for person, pos, root, title, dt, e, ep, sc, opts, jur, sl, own in pending:
        if title in SEAT_YEARS:
            pt, loc = next(((p_, l_) for until, l_, p_ in SEAT_YEARS[title] if dt[0] < until), (None, None))
            if not pt:
                stats['a title only, then'] += 1
                continue
        else:
            pt, loc = place(title, opts, root in CIVIC)
        if not pt:
            stats['no place'] += 1
            continue
        end = to_date(e, ep, sc) if e and ep and ep >= 9 else None
        cand.append((person, pos, root, title, dt, end, pt, loc, jur, sl, own))
    # the office's own title ("Patriarch of Aquileia") before one made from the statement's diocese ("Patriarch of
    # Patriarchate of Aquileia"), then the shorter
    cand.sort(key=lambda c: (-c[9], c[4][0], int(c[0][1:]), not c[10], len(c[3])))
    seen, per_y, per_yc, recs = set(), collections.Counter(), collections.Counter(), []
    first = {}      # (person, see): the year of the first term kept there
    for person, pos, root, title, (y, m, d, approx), end, (lo, la), loc, jur, sl, own in cand:
        r = names.get(person) or {}
        name = (r.get('label') or (re.sub(r' \([^)]*\)$', '', r['enwiki']) if r.get('enwiki') else '') or '').strip()
        if not name or re.fullmatch(r'Q\d+', name):
            stats['no English name'] += 1
            continue
        if (person, title.lower()) in seen:
            stats['second term'] += 1
            continue
        seen.add((person, title.lower()))
        # one term under two titles at one see within a year ("Patriarch of Aquileia" and "Patriarch of Patriarchate
        # of Aquileia", "Bishop of Courland" and "Bishop of Curland") is one record; two offices there years apart
        # (Sheriff of the City of London, then Lord Mayor) are two
        again = (person, jur) in first
        if again and abs(first[(person, jur)] - y) <= 1:
            stats['one term under a second title'] += 1
            continue
        if any((person, y0) in by_q for y0 in (y - 1, y, y + 1)) or \
                any((person_key(name), y0) in by_name for y0 in (y - 1, y, y + 1)):
            stats['ours already'] += 1
            continue
        if LEGEND.search(r.get('desc') or ''):
            stats['legendary'] += 1
            continue
        mc = modern.near(lo, la)
        if per_y[y] >= CAP_YEAR or per_yc[(y, mc)] >= CAP_COUNTRY:
            stats['over the caps'] += 1
            continue
        per_y[y] += 1
        per_yc[(y, mc)] += 1
        first.setdefault((person, jur), y)
        ev = {'i': f'tp1r{person[1:]}x{jur[1:]}' + (f'x{pos[1:]}' if again else ''), 'l': f'{name} becomes {title}', 'y': y,
              't': 'religion' if root in CHURCH else 'politics', 's': max(1, sl // 5),
              'src': f'https://www.wikidata.org/wiki/{person}', 'srcn': 'Wikidata', 'ds': 'CC0', 'lo': lo, 'la': la}
        if m:
            ev['m'] = m
            if d:
                ev['dd'] = d
        if approx:
            ev['ya'] = 1
        text = description(r.get('desc'))
        if end and end[0] > y:
            text = f'{text}; in office until {end[0]}' if text else f'{title} until {end[0]}'
        if text:
            ev['d'] = short_desc(text)
        if mc:
            ev['mc'] = mc
        if r.get('enwiki'):
            ev['w'] = r['enwiki']
        if loc and not re.fullmatch(r'Q\d+', loc):
            ev['loc'] = LOC_NAMES.get(loc, loc)
        recs.append(ev)
        stats['religion' if root in CHURCH else 'politics'] += 1
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    doc = {'source': 'Wikidata (CC0), https://query.wikidata.org/, as tools/wd_offices.py reads it', 'events': recs}
    with open(os.path.join(TOOLS, 'curated', 'added', OUT), 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    log(f'{OUT}: {len(recs)} records of {len(cand)} terms with a place; '
        + ', '.join(f'{k}: {v}' for k, v in sorted(stats.items())))


if __name__ == '__main__':
    main()
