#!/usr/bin/env python3
"""Towns, buildings and religious houses of the years before 1600, from Wikidata (CC0).

The event passes (tools/fetch_events.py, fetch_famous.py) take buildings and towns only when they are very well
known (60 to 80 Wikipedia editions), and the regional pass (tools/fetch_regions.py) takes the rest only in the thin
regions (the Americas, Oceania, Southeast Asia, Africa south of the Sahara, Central Asia). Europe, the Middle East,
North Africa, South and East Asia before 1600 had none of the founding of a town, a cathedral, an abbey or a castle
below that line, and none of the first written mention of a town. This pass asks Wikidata for them:

  A. candidates, slice by slice of time: items with a point (P625) on 2 or more Wikipedia editions whose inception
     (P571), earliest written record (P1249) or end (P576, "dissolved, abolished or demolished") falls before 1600,
     with the date's precision and calendar;
  B. their classes, walked up "subclass of" to a few roots (settlement, archaeological site, monastery, place of
     worship, fortification, structure, organisation) that say what the record says ("founded", "built", "first
     mentioned");
  C. the English label, description and Wikipedia title, and the place each lies in (P131).

    python3 tools/wd_early.py [--fetch] [--data data] [--report]

--fetch runs the queries (one at a time, through tools/common.py: cached under tools/cache/, so a rerun is quick);
without it the cached answers are read. Writes tools/curated/added/wd_early_built.json ('tp1b…': foundings and
buildings), wd_early_mentions.json ('tp1m…': first written mentions) and wd_early_ends.json ('tp1x…': abbeys
dissolved, castles destroyed, towns abandoned). See the README for the rules.

    python3 tools/wd_early.py --modern [--fetch] [--data data]

does the same for 1600 to 1800, the thinnest years of our events after the passes before 1600 (about 600 foundings
in each half-century of the 1600s, against 3,400 to 4,000 in the 1500s), with the same caps a year, and writes
wd_modern_built.json ('tp2b…'), wd_modern_mentions.json ('tp2m…') and wd_modern_ends.json ('tp2x…'). An item whose
earliest date falls before 1600 is the first pass's.

    python3 tools/wd_early.py --century [--fetch] [--data data]

does the same up to 1900 for Asia, Africa and Latin America, without caps and from 1 edition on: the 19th century,
which no pass had asked for there, and what the passes above left out. Left out are districts and villages since
dissolved, and Japan, whose 11,900 items are mostly the municipalities the laws of 1878 and 1889 set up. The beginnings and the first
mentions only: wd_century_built.json ('tp2y…') and wd_century_mentions.json ('tp2z…').
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CACHE, TOOLS, log, qid, sparql   # noqa: E402
from fetch_events import xsd                        # noqa: E402
from wd_names import mend                           # noqa: E402

RAW = os.path.join(CACHE, 'wd_early_raw.json')
FROM, UNTIL = -10000, 1600
FILES = {'P571': ('wd_early_built.json', 'tp1b'), 'P1249': ('wd_early_mentions.json', 'tp1m'),
         'P576': ('wd_early_ends.json', 'tp1x')}
# --modern: the same for 1600 to 1800
MODERN = '--modern' in sys.argv
if MODERN:
    RAW = os.path.join(CACHE, 'wd_modern_raw.json')
    FROM, UNTIL = 1600, 1800
    FILES = {'P571': ('wd_modern_built.json', 'tp2b'), 'P1249': ('wd_modern_mentions.json', 'tp2m'),
             'P576': ('wd_modern_ends.json', 'tp2x')}
CENTURY = '--century' in sys.argv
if CENTURY:
    RAW = os.path.join(CACHE, 'wd_century_raw.json')
    UNTIL = 1900
    FILES = {'P571': ('wd_century_built.json', 'tp2y'), 'P1249': ('wd_century_mentions.json', 'tp2z')}
FAR_OFF = ('Europe', 'North America', 'Oceania', 'Antarctica', 'Seven seas (open ocean)')
DISSOLVED = re.compile(r'dissolved municip|former (district|municip|village|town)|abolished', re.I)
NOT_THIN = ('(?lat > 43 && ?lon > -25 && ?lon < 45) || (?lat > 37.5 && ?lat <= 43 && ?lon > -10 && ?lon < 26) || '
            '(?lat > 33 && ?lon > -170 && ?lon < -50)')


def slices():
    out = []

    def span(a, b, step):
        y = a
        while y < b:
            out.append((y, min(b, y + step)))
            y += step
    span(-4000, -500, 500)
    span(-500, 500, 100)
    span(500, 1000, 50)
    span(1000, 1200, 20)
    span(1200, 1600, 10)
    span(1600, 1800, 2 if not CENTURY else 10)
    span(1800, 1900, 2)
    return [(a, b) for a, b in out if FROM <= a < UNTIL]


def cands(prop, a, b, minsl=1 if CENTURY else 2):
    thin = f'BIND(geof:longitude(?coord) AS ?lon) BIND(geof:latitude(?coord) AS ?lat) FILTER(!({NOT_THIN}))' if CENTURY else ''
    q = f'''SELECT ?item ?sl ?d ?prec ?cal (SAMPLE(?coord) AS ?pt) (GROUP_CONCAT(DISTINCT STRAFTER(STR(?c), "entity/")) AS ?cls)
WHERE {{
  ?item p:{prop} ?st . ?st psv:{prop} ?v . ?v wikibase:timeValue ?d ; wikibase:timePrecision ?prec ; wikibase:timeCalendarModel ?cal .
  FILTER(?d >= "{xsd(a)}"^^xsd:dateTime && ?d < "{xsd(b)}"^^xsd:dateTime)
  ?st wikibase:rank ?rk . FILTER(?rk != wikibase:DeprecatedRank)
  ?item wikibase:sitelinks ?sl . FILTER(?sl >= {minsl})
  ?item wdt:P625 ?coord . {thin}
  OPTIONAL {{ ?item wdt:P31 ?c }}
}} GROUP BY ?item ?sl ?d ?prec ?cal'''
    try:
        return sparql(q)
    except Exception as e:      # noqa: BLE001
        if b - a <= 1:
            log(f'  {prop} {a}..{b} failed: {e}; skipped')
            return []
        m = (a + b) // 2 or 1
        log(f'  {prop} {a}..{b} failed ({e}); splitting at {m}')
        return cands(prop, a, m, minsl) + cands(prop, m, b, minsl)


def stage_a(props=('P571', 'P1249', 'P576')):
    out = {p: {} for p in props}
    for prop in out:
        for a, b in slices():
            rows = cands(prop, a, b)
            for r in rows:
                k = qid(r['item'])
                rec = out[prop].setdefault(k, {'sl': int(r['sl']), 'pt': r.get('pt'), 'cls': set(), 'dates': []})
                rec['cls'] |= set((r.get('cls') or '').split())
                d = [r['d'], int(r['prec']), qid(r['cal'])]
                if d not in rec['dates']:
                    rec['dates'].append(d)
            log(f'{prop} {a}..{b}: {len(rows)} rows -> {len(out[prop])} items')
    for prop in out:
        for rec in out[prop].values():
            rec['cls'] = sorted(rec['cls'])
    return out


# class roots, in the order they are tried: the first that a candidate's classes reach decides what it is
ROOTS = [('house', ['Q44613', 'Q160742', 'Q2061186']),  # monastery, abbey, religious order
         ('worship', ['Q24398318', 'Q1370598']),        # religious building, structure of worship
         ('fort', ['Q57821', 'Q23413']),                # fortification, castle
         ('town', ['Q486972']),                         # human settlement
         ('org', ['Q43229']),                           # organisation (schools, hospitals, guilds)
         ('built', ['Q811979', 'Q41176', 'Q12280', 'Q16560', 'Q4989906']),   # structure, building, bridge, palace, monument
         ('admin', ['Q56061']),                         # administrative unit (a county, a diocese)
         ('site', ['Q839954'])]                         # archaeological site, when it is nothing of the above
# never: people, states and historical countries, events, works
NEVER = ['Q5', 'Q7275', 'Q3024240', 'Q1190554', 'Q17537576', 'Q6256']
LATIN = ['en', 'mul', 'de', 'fr', 'it', 'es', 'pt', 'nl', 'pl', 'cs', 'sk', 'hu', 'ro', 'hr', 'sl', 'sv', 'da', 'nb', 'fi',
         'ca', 'la', 'et', 'lv', 'lt', 'sq', 'tr', 'id', 'vi']


def stage_b(classes):
    from fetch_famous import ancestors
    roots = sorted({r for _, rs in ROOTS for r in rs} | set(NEVER))
    anc = ancestors(sorted(classes), roots)
    return {c: sorted(v) for c, v in anc.items()}


def stage_c(qids):
    """English label (or the item's own name in a Latin script), English description, English Wikipedia title, and
    the label of the place it lies in (P131, else P276)."""
    out = {}
    qids = sorted(qids, key=lambda q: int(q[1:]))
    langs = ', '.join(f'"{x}"' for x in LATIN)
    for i in range(0, len(qids), 150):
        batch = qids[i:i + 150]
        vals = ' '.join('wd:' + q for q in batch)
        q = f"""SELECT ?item ?desc ?enwiki (GROUP_CONCAT(DISTINCT CONCAT(LANG(?lab), "|", ?lab); SEPARATOR="~") AS ?labels)
  (SAMPLE(?inL) AS ?in) WHERE {{
  VALUES ?item {{ {vals} }}
  OPTIONAL {{ ?item rdfs:label ?lab FILTER(LANG(?lab) IN ({langs})) }}
  OPTIONAL {{ ?item schema:description ?desc FILTER(LANG(?desc) = "en") }}
  OPTIONAL {{ ?enwikiUrl schema:about ?item; schema:isPartOf <https://en.wikipedia.org/>; schema:name ?enwiki }}
  OPTIONAL {{ ?item wdt:P131 ?in0 . ?in0 rdfs:label ?inL FILTER(LANG(?inL) = "en") }}
}} GROUP BY ?item ?desc ?enwiki"""
        try:
            rows = sparql(q)
        except Exception as e:      # noqa: BLE001
            log(f'  details batch {i} failed ({e}); trying smaller batches')
            rows = []
            for j in range(0, len(batch), 25):
                sub = ' '.join('wd:' + x for x in batch[j:j + 25])
                try:
                    rows += sparql(q.replace(vals, sub))
                except Exception as e2:     # noqa: BLE001
                    log(f'    sub-batch failed: {e2}')
        for r in rows:
            k = qid(r['item'])
            if k in out:
                continue
            labs = dict(x.split('|', 1) for x in (r.get('labels') or '').split('~') if '|' in x)
            out[k] = {'labels': labs, 'desc': r.get('desc'), 'enwiki': r.get('enwiki'), 'in': r.get('in')}
        if i % 3000 == 0:
            log(f'  details {i + len(batch)}/{len(qids)}')
    return out


LABEL = {'site': '{} (archaeological site) first used', 'house': '{} founded', 'worship': '{} built',
         'fort': '{} built', 'town': '{} founded', 'org': '{} founded', 'built': '{} built', 'admin': '{} established'}
SAYS = {'site': 'as the date of its beginning', 'house': 'as the date it was founded',
        'worship': 'as the date it was built', 'fort': 'as the date it was built', 'town': 'as the date it was founded',
        'org': 'as the date it was founded', 'built': 'as the date it was built',
        'admin': 'as the date it was established'}
# In these countries a village's "inception" on Wikidata is mostly the year a document first names it: the Romanian
# items cite România Geografică and other lists of first attestations, the Ukrainian and Russian ones were copied
# from their Wikipedias' infoboxes, and of the items that have both dates, 96% of the Slovak ones, 63% of the
# Ukrainian and half of the Russian give the same year for both. A settlement there is "first recorded".
RECORDED = {'RO', 'MD', 'UA', 'BY', 'RU', 'SK'}
# Wikidata has villages of Russia and buildings of Denmark "founded" in AD 2 to 70: centuries or truncated years
# typed as years. Before 800 a place in these countries is kept only with a date marked approximate or when it is
# well known (10 Wikipedia editions or more).
NORTH = {'DK', 'SE', 'NO', 'FI', 'IS', 'RU', 'BY', 'UA', 'PL', 'LT', 'LV', 'EE'}
CAP_YEAR = {'P571': 50, 'P1249': 30, 'P576': 30}     # records a year, the best known first
CAP_COUNTRY = {'P571': 12, 'P1249': 8, 'P576': 8}    # of them in one of today's countries (of the inceptions, 6 towns
                                                     # at most)
# The cap of a year is the world's, and Europe's best-known items fill it: a temple in Japan or a mosque in Iran on
# 2 or 3 Wikipedia editions lost its place to a church in Germany on 5. The regions outside these keep what the cap
# of a year leaves out (the cap of a country still holds); Europe's selection is the same as before.
DENSE = {'Europe', 'North America'} if '--modern' in sys.argv else {'Europe'}
# the end of a thing (P576, "dissolved, abolished or demolished"), by kind, and its type. The kinds are tried in
# another order for an end: a Greek city that is also an archaeological site was abandoned, not dissolved
ENDED = {'site': ('{} abandoned', 'other'), 'house': ('{} dissolved', 'religion'), 'worship': ('{} ends', 'religion'),
         'fort': ('{} abandoned', 'other'), 'town': ('{} ends', 'other'), 'org': ('{} dissolved', 'other'),
         'built': ('{} ends', 'other'), 'admin': ('{} abolished', 'politics')}
END_ORDER = ['house', 'worship', 'fort', 'site', 'town', 'admin', 'org', 'built']
# a church's, a building's or a town's end is kept only when its description says it is gone: Wikidata gives the
# dissolution of a cathedral's priory as the end of the cathedral (Norwich Cathedral 1538, Bath Abbey 1539), which
# stands, and Neuenburg am Rhein an end in 1311
GONE = re.compile(r'\b(former|formerly|ruins?|ruined|destroyed|demolished|lost|no longer|disappeared|ancient|antique|'
                  r'archaeological|old)\b', re.I)
# a building's name that many towns have (a church named for its saint, "Stadtkirche", "Kloster"): the record
# adds the place it lies in
GENERIC = re.compile(r'^(?:\w+(?:kirche|kerk|kyrka|kirke|kirkko|kapelle|kloster|kaple|kostel|kapel)|Kirche|Kloster|'
                     r'Burg|Schloss|Castello|Chiesa|Pieve|Rathaus|Kaple|Kapelle|Fara|Tvrz|Zámek|Hrad)$')
MONTH = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
         'November', 'December']


def kind_of(cls, anc, order=None):
    reach = set()
    allroots = {r for _, rs in ROOTS for r in rs} | set(NEVER)
    for c in cls:
        reach |= set(anc.get(c, []))
        if c in allroots:
            reach.add(c)
    if reach & set(NEVER):
        return None
    roots = dict(ROOTS)
    for k in order or [k for k, _ in ROOTS]:
        if reach & set(roots[k]):
            return k
    return None             # a work, an object, a cave, a mine: nothing a founding date fits


def when(y, m, d, approx, note):
    yt = f'{-y} BC' if y < 0 else (f'AD {y}' if y < 1000 else str(y))
    if note:
        return f'the {note}'
    if m and d:
        return f'{d} {MONTH[m - 1]} {yt}'
    if m:
        return f'{MONTH[m - 1]} {yt}'
    return ('about ' if approx else '') + yt


def label_of(det):
    labs = det['labels']
    for lang in LATIN:
        t = labs.get(lang)
        if t and re.search(r'[A-Za-z]', t) and not re.search(r'[\u0370-\u03ff\u0400-\u04ff\u0590-\u06ff\u3040-\u9fff]', t):
            return t.strip()
    return None


def ours(data):
    """Wikidata items, English Wikipedia titles (with years) and labels (with years) our events already have."""
    qids, titles, names = set(), collections.defaultdict(list), collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            # our own early files ('tp1' and a letter: not the topic articles' 'tp1450-…')
            if (re.match(r'tp1[a-z]', e['i']) if not (MODERN or CENTURY) else e['i'].startswith(tuple(v[1] for v in FILES.values()))):
                continue
            m = CENTURY and re.match(r'tp[12][a-z](\d+)$', e['i'])
            if m:
                qids.add('Q' + m[1])
            qids.update(re.findall(r'Q\d+', e['i']))
            if e.get('w'):
                titles[e['w']].append(e['y'])
            names[core(e['l'])].append(e['y'])
    return qids, titles, names


def core(label):
    t = re.sub(r'\b(is |are |was )?(founded|built|established|first mentioned( in writing)?|first recorded|consecrated|'
               r'completed|dissolved|destroyed|demolished|abandoned|abolished)\b.*$',
               '', label, flags=re.I)
    t = re.sub(r'^(foundation|founding|construction|building) of (the )?', '', t, flags=re.I)
    return ' '.join(re.findall(r'\w+', t.lower()))


def select(raw, have):
    """The candidates to keep, by prop: [(qid, kind, (y, m, d, approx, note), sitelinks, (lon, lat), modern country)]."""
    from build_events import to_date, to_date_coarse
    from open_data import Modern
    modern = Modern(DATA_DIR[0])
    region = json.load(open(os.path.join(DATA_DIR[0], 'meta.json'), encoding='utf-8'))['regionOf']
    qids, titles, names = have
    out = {}
    both = set(raw['cands']['P571']) & set(raw['cands']['P1249'])

    def year(t):
        return int(t.lstrip('+-').split('-')[0]) * (-1 if t.startswith('-') else 1)
    close = {q for q in both
             if abs(year(min(raw['cands']['P571'][q]['dates'])[0]) - year(min(raw['cands']['P1249'][q]['dates'])[0])) <= 10}
    for prop in FILES:
        rows = []
        for q, v in raw['cands'][prop].items():
            if q in qids:
                continue
            k = kind_of(v['cls'], raw['anc'], END_ORDER if prop == 'P576' else None)
            if k is None or ((MODERN or CENTURY) and k == 'site' and prop != 'P576'):
                continue        # (a site "first used" after 1600 is a wreck or a battlefield: not a beginning)
            ds = []
            for val, prec, cal in v['dates']:
                dt = to_date(val, prec, cal)
                if (dt and (0 if int(prec) >= 9 else 1 if int(prec) == 7 else 21) < dt[0] <= 21 and v['sl'] < 25
                        and q not in REAL_YEAR):
                    continue
                if k == 'site' or dt and int(prec) < 8:     # known to the century: its middle, with a note
                    dt = to_date_coarse(val, prec, cal)
                if dt:
                    ds.append(dt + (None,) if len(dt) == 4 else dt)
            if not ds:
                continue
            dt = min(ds)
            if not FROM <= dt[0] < UNTIL:
                continue
            m = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', v.get('pt') or '')
            if not m:
                continue
            lo, la = round(float(m[1]), 3), round(float(m[2]), 3)
            if not (-180 <= lo <= 180 and -90 <= la <= 90):
                continue
            rows.append([q, k, dt, v['sl'], (lo, la)])
        # an item whose inception and first mention fall within ten years of each other gets one record: a town
        # (or a district) its first mention, anything else (a castle, a church) the date it was built or founded
        if prop != 'P576':
            rows = [r for r in rows if not (r[0] in close and (r[1] in ('town', 'admin')) == (prop == 'P571'))]
        rows.sort(key=lambda r: (-r[3], int(r[0][1:])))
        per_y, per_yc, kept, extra = collections.Counter(), collections.Counter(), [], 0
        for r in rows:
            y = r[2][0]
            mc = modern.near(*r[4])
            if CENTURY:
                if mc and mc != 'JP' and region.get(mc, 'Europe') not in FAR_OFF:
                    kept.append(r + [mc])
                continue
            town = prop == 'P571' and r[1] == 'town'
            if per_yc[(y, mc)] >= CAP_COUNTRY[prop] or (town and per_yc[(y, mc, 'town')] >= 6):
                continue
            if per_y[y] >= CAP_YEAR[prop]:
                if not mc or region.get(mc, 'Europe') in DENSE:
                    continue
                extra += 1            # a thin region's, past the cap of the year (see DENSE)
            else:
                per_y[y] += 1
            per_yc[(y, mc)] += 1
            if town:
                per_yc[(y, mc, 'town')] += 1
            kept.append(r + [mc])
        out[prop] = kept
        log(f'{prop}: {len(rows)} candidates with a date and a point, {len(kept)} kept by the caps '
            f'({extra} of them past the cap of the year, outside {" and ".join(sorted(DENSE))})')
    return out


DATA_DIR = ['data']
# A year from 1 to 21 on fewer than 25 editions is nearly always the number of a century that somebody typed as a
# year (a monastery of the 15th century at AD 15, a museum of the 20th at AD 20), and is left out. These are years:
# the Ubiermonument in Cologne, the bridge of Augustus at Rimini, the Roman theatre of Marseille
REAL_YEAR = {'Q23005613', 'Q2063557', 'Q3527841'}


def main():
    if '--data' in sys.argv:
        DATA_DIR[0] = sys.argv[sys.argv.index('--data') + 1]
    raw = json.load(open(RAW, encoding='utf-8')) if os.path.exists(RAW) else {}
    if '--fetch' in sys.argv or 'cands' not in raw:
        raw['cands'] = stage_a(tuple(FILES))
        with open(RAW, 'w', encoding='utf-8') as f:
            json.dump(raw, f)
    c = raw['cands']
    if 'P576' not in c and not CENTURY:         # added after the first run: the ends only, and the classes they bring
        seen = {k for prop in c for v in c[prop].values() for k in v['cls']}
        c['P576'] = stage_a(('P576',))['P576']
        new = {k for v in c['P576'].values() for k in v['cls']} - seen
        if 'anc' in raw and new:
            raw['anc'].update(stage_b(new))
        with open(RAW, 'w', encoding='utf-8') as f:
            json.dump(raw, f)
    log(f"candidates: {len(c['P571'])} with an inception, {len(c['P1249'])} with an earliest written record, "
        f"{len(c.get('P576', {}))} with an end")
    if '--fetch' in sys.argv or 'anc' not in raw:
        classes = {k for prop in c for v in c[prop].values() for k in v['cls']}
        raw['anc'] = stage_b(classes)
        with open(RAW, 'w', encoding='utf-8') as f:
            json.dump(raw, f)
    have = ours(DATA_DIR[0])
    sel = select(raw, have)
    need = sorted({r[0] for rows in sel.values() for r in rows} - set(raw.get('det', {})))
    if need:
        det = raw.get('det', {})
        det.update(stage_c(need))
        raw['det'] = det
        with open(RAW, 'w', encoding='utf-8') as f:
            json.dump(raw, f)
    qids, titles, names = have
    files = FILES
    stats = collections.Counter()
    seen = set()
    for prop, rows in sel.items():
        recs = []
        for q, k, (y, m, d, approx, note), sl, (lo, la), mc in rows:
            det = raw['det'].get(q)
            name = label_of(det) if det else None
            if not name or re.fullmatch(r'Q\d+', name):
                stats['no name'] += 1
                continue
            if det.get('enwiki') and any(abs(y0 - y) <= 10 for y0 in titles.get(det['enwiki'], ())):
                stats['same article'] += 1
                continue
            if GENERIC.match(name) and det.get('in') and det['in'] not in name:
                name = f"{name} ({det['in']})"      # "Marienkirche (Lübeck)": a name many towns have
                stats['a name many places have, with its town'] += 1
            if any(abs(y0 - y) <= 5 for y0 in names.get(core(name), ())):
                stats['same name'] += 1
                continue
            name = name[0].upper() + name[1:]
            if mc in NORTH and 0 < y < 800 and not approx and sl < 10:
                stats['early date in the north'] += 1
                continue
            if (core(name), y) in seen:
                stats['two items, one name'] += 1
                continue
            seen.add((core(name), y))
            recorded = prop == 'P571' and k == 'town' and mc in RECORDED and y >= 1000
            desc = (det.get('desc') or '').strip()
            if CENTURY and DISSOLVED.search(desc):
                stats['dissolved since'] += 1
                continue
            typ = 'founding'
            if prop == 'P576':
                if k in ('worship', 'built') and not GONE.search(desc):
                    stats['end of a building that may stand'] += 1
                    continue
                if k == 'town' and not (GONE.search(desc) or re.search(r'abandon|desert|\bsite\b|\d{3,4} ?[-–] ?\d{3,4}', desc, re.I)):
                    stats['end of a town that may stand'] += 1
                    continue
                form, typ = ENDED[k]
                if k in ('worship', 'built'):
                    form = ('{} destroyed' if re.search(r'destroy', desc, re.I) else
                            '{} demolished' if re.search(r'demolish', desc, re.I) else form)
                elif k == 'org' and re.search(r'\bfamily\b', desc, re.I):
                    form = '{} dies out'            # a noble family is not dissolved
                elif re.search(r'^appellation|\bname of the (current|present)|predecessor of the', desc, re.I):
                    form = '{} ends'                # Muslim Granada was taken, not abandoned
            label = ('{} first recorded' if recorded else LABEL[k] if prop == 'P571' else form if prop == 'P576'
                     else '{} first mentioned in writing').format(name)
            text = (desc[0].upper() + desc[1:]).rstrip('.') + '.' if desc else ''
            place = det.get('in')
            if not desc and place:
                text = f'{name}, in {place}.'
            says = (SAYS[k] if prop == 'P571' else 'as the date of the earliest written record of it' if prop == 'P1249'
                    else 'as the date it ended (dissolved, abolished or demolished)')
            text = (text + ' ' if text else '') + f'Wikidata gives {when(y, m, d, approx, note)} {says}.'
            if recorded:
                text += ' For a place in this region that is usually the year of the earliest document that names it.'
            # a village is on 20 to 30 editions in many countries, most of them stubs that bots wrote in a few
            # wikis: a settlement's score counts the editions beyond 20 (Funchal 110 -> 36, a Slovak village 25 -> 2)
            score = max(1, int((sl - 20) * 0.4)) if k in ('town', 'admin') else max(1, int(sl * 0.4))
            e = {'i': files[prop][1] + q[1:], 'l': label, 'y': y, 't': typ, 's': score,
                 'src': f'https://www.wikidata.org/wiki/{q}', 'srcn': 'Wikidata', 'ds': 'CC0', 'd': text,
                 'lo': lo, 'la': la}
            if m:
                e['m'] = m
                if d:
                    e['dd'] = d
            if approx:
                e['ya'] = 1
            if note:
                e['dn'] = note
            if mc:
                e['mc'] = mc
            loc = name if k in ('town', 'admin') else place
            if loc:
                e['loc'] = loc
            if det.get('enwiki'):
                e['w'] = det['enwiki']
            recs.append(e)
            stats[f'{prop} {k}'] += 1
        recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
        recs = mend(recs)
        doc = {'source': 'Wikidata (CC0), https://query.wikidata.org/, as tools/wd_early.py reads it', 'events': recs}
        with open(os.path.join(TOOLS, 'curated', 'added', files[prop][0]), 'w', encoding='utf-8') as fh:
            fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
        log(f'{files[prop][0]}: {len(recs)} records')
    log(', '.join(f'{k}: {v}' for k, v in sorted(stats.items())))


if __name__ == '__main__':
    main()
