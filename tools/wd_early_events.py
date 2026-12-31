#!/usr/bin/env python3
"""Battles, sieges, revolts, treaties, councils and other events of the years before 1600 that only one or two
Wikipedia editions have, from Wikidata (CC0).

tools/fetch_events.py asks for events (items with a point in time, P585, or a start time, P580) on 3 or more
Wikipedia editions. Wikidata has many more on one or two: a battle of the Sengoku period on the Japanese Wikipedia
only, a siege of the Hundred Years' War on the French one, a synod on the German one (2,323 battles and sieges
before 1600 with a place, against 3,283 on three editions or more). This pass asks for them before 1600 and
classes them as the event pass does:

  A. slice by slice of time, items with a point in time or start time before 1600 on 1 or 2 Wikipedia editions
     that have a point (P625) or a location (P276) with one, with their classes;
  B. the classes walked up "subclass of" to the event pass's roots (tools/fetch_events.py TYPE_ROOTS and
     EXCLUDE_ROOTS): battles, wars, revolts, massacres, treaties, state changes, epidemics, disasters, discoveries,
     religious councils and political events are kept; the generic "event" class and rulers are not;
  C. the details the event pass asks for (English label, description, dates, place, participants, the war it is
     part of), and for an item without an English label its name in a Latin script (tools/wd_early.py).

    python3 tools/wd_early_events.py [--fetch] [--data data]

Writes tools/curated/added/wd_early_events.json ('tp1e…'): each event at its point (else at its location's,
marked approximate), dated as the build dates events (tools/build_events.py: a start time wins over a point in time
when there is an end; a date known only to the century is left out). Left out: items our events already have (by
Wikidata item or English Wikipedia title), an event whose name ("Battle of Sekigahara", "Siege of Rhodes") our
events of that year or the next already name, items without a name in a Latin script, and a date in the future of
the war it is part of by more than twenty years.

    python3 tools/wd_early_events.py --modern [--fetch] [--data data]

does the same for 1600 to 1800, the thinnest years of our events after the passes before 1600 (about 9,500 events
in each half-century, against 15,000 to 17,000 in the 1500s; the event pass takes events of those years only on 3
or more editions), and writes tools/curated/added/wd_modern_events.json ('tp2e…'). The events of the "YEAR in
COUNTRY" articles and city timelines (tools/country_years.py, tools/city_timelines.py) count as ours: an event they
already name is left out.

    python3 tools/wd_early_events.py --century [--fetch] [--data data]

does the same for 1800 to 1900 outside Europe and North America: wd_century_events.json ('tp2h…').
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CACHE, TOOLS, log, qid, short_desc, sparql   # noqa: E402
from fetch_events import xsd                                    # noqa: E402
from wd_names import mend                                       # noqa: E402

RAW = os.path.join(CACHE, 'wd_early_events_raw.json')
OUT, PREFIX, FROM, UNTIL = 'wd_early_events.json', 'tp1e', -10000, 1600
# --modern: the events of 1600 to 1800 on 1 or 2 editions
MODERN = '--modern' in sys.argv
if MODERN:
    RAW = os.path.join(CACHE, 'wd_modern_events_raw.json')
    OUT, PREFIX, FROM, UNTIL = 'wd_modern_events.json', 'tp2e', 1600, 1800
CENTURY = '--century' in sys.argv
if CENTURY:
    RAW = os.path.join(CACHE, 'wd_century_events_raw.json')
    OUT, PREFIX, FROM, UNTIL = 'wd_century_events.json', 'tp2h', 1800, 1900
KEEP = {'battle', 'war', 'revolt', 'violence', 'treaty', 'state', 'epidemic', 'disaster', 'discovery', 'religion',
        'politics'}


def slices():
    out = []

    def span(a, b, step):
        y = a
        while y < b:
            out.append((y, min(b, y + step)))
            y += step
    span(-3000, -500, 500)
    span(-500, 500, 100)
    span(500, 1000, 50)
    span(1000, 1600, 20)
    span(1600, 1900, 5)
    return [(a, b) for a, b in out if FROM <= a < UNTIL]


def cands(a, b):
    q = f'''SELECT ?item ?sl (GROUP_CONCAT(DISTINCT STRAFTER(STR(?c), "entity/")) AS ?cls) WHERE {{
  {{ ?item wdt:P585 ?d }} UNION {{ ?item wdt:P580 ?d }}
  FILTER(?d >= "{xsd(a)}"^^xsd:dateTime && ?d < "{xsd(b)}"^^xsd:dateTime)
  ?item wikibase:sitelinks ?sl . FILTER(?sl >= 1 && ?sl <= 2)
  FILTER EXISTS {{ {{ ?item wdt:P625 ?pt }} UNION {{ ?item wdt:P276 ?l . ?l wdt:P625 ?lpt }} }}
  OPTIONAL {{ ?item wdt:P31 ?c }}
}} GROUP BY ?item ?sl'''
    try:
        return sparql(q)
    except Exception as e:      # noqa: BLE001
        if b - a <= 1:
            log(f'  {a}..{b} failed: {e}; skipped')
            return []
        m = (a + b) // 2 or 1
        log(f'  {a}..{b} failed ({e}); splitting at {m}')
        return cands(a, m) + cands(m, b)


def ours(data):
    """Our events: Wikidata items, English Wikipedia titles, and the words of each year's labels and texts."""
    qids, titles, words = set(), set(), collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if e['i'].startswith(PREFIX):
                continue
            qids.update(re.findall(r'Q\d+', e['i']))
            m = CENTURY and re.match(r'tp[12][a-z](\d+)$', e['i'])
            if m:
                qids.add('Q' + m[1])
            if e.get('w'):
                titles.add(e['w'])
            if FROM - 10 <= e['y'] < UNTIL + 10:
                words[e['y']].append(fold(e['l'] + ' ' + (e.get('d') or '') + ' ' + (e.get('w') or '')))
    return qids, titles, words


def fold(t):
    import unicodedata
    t = ''.join(c for c in unicodedata.normalize('NFKD', t) if not unicodedata.combining(c)).lower()
    return ' '.join(re.findall(r'[a-z0-9]+', t))


NAMED = re.compile(r'^(?:the )?((?:first |second |third |1st |2nd |3rd )?(?:battle|siege|sack|massacre|treaty|peace|'
                   r'council|synod|revolt|rebellion|uprising|capture|fall|raid|conquest) of (?:the )?[a-z0-9 ]+)$')


def named_before(label, y, words):
    """Whether our events of that year (or the one before or after) already name this event."""
    k = fold(label)
    m = NAMED.match(k)
    key = m[1] if m else (k if len(k.split()) >= 3 else None)
    if not key:
        return False
    return any(key in t for yy in (y - 1, y, y + 1) for t in words.get(yy, ()))


# the head words of event names in other languages, put into English when the item has no English label and the
# rest of the name is a proper name after a plain "of" ("Bataille de Montlhéry" -> "Battle of Montlhéry"). Names
# with an article after the head word ("Combat des Trente", "Bataille de la Lys") and Slavic ones, whose place names
# are inflected ("Bitwa pod Grunwaldem"), stay as they are.
HEADS = [(r'(?:Bataille|Batalla|Batalha|Battaglia|Bătălia|Slaget|Slag|Schlacht|Gefecht)', 'Battle'),
         (r'(?:Siège|Sitio|Asedio|Cerco|Assedio|Assédio|Belagerung|Beleg|Belägringen)', 'Siege'),
         (r'(?:Sac|Saco|Sacco)', 'Sack'),
         (r'(?:Traité|Tratado|Trattato|Vertrag|Verdrag|Traktaat)', 'Treaty'),
         (r'(?:Tratado Provisional)', 'Provisional Treaty'),
         (r'(?:Prise|Toma|Presa|Einnahme|Inname)', 'Capture'),
         (r'(?:Oproer|Émeute|Émeutes|Disturbios|Revueltas|Sédition|Sedición)', 'Revolt'),
         (r'(?:Paix|Paz|Pace|Frieden|Friede|Vrede|Freden)', 'Peace'),
         (r'(?:Concile|Concilio|Konzil)', 'Council'),
         (r'(?:Synode|Sínodo|Sinodo)', 'Synod'),
         (r'(?:Révolte|Revuelta|Rivolta|Aufstand|Revolta|Opstand)', 'Revolt'),
         (r'(?:Massacre|Masacre|Massacro|Massaker)', 'Massacre'),
         (r'(?:Corts|Cortes|Corte)', 'Cortes'),
         (r'(?:Kongress|Congrès|Congreso|Congresso)', 'Congress'),
         (r'(?:Concili)', 'Council'),
         (r'(?:Reichstag|Reichsversammlung|Hoftag|Landtag)', 'Diet'),
         (r'(?:Stadsbranden|Stadsbrand|Bybranden|Stadtbrand|Großbrand|Incendie|Incendio|Brand)', 'Fire'),
         (r'(?:Combat|Combate|Combattimento)', 'Combat'),
         (r'(?:Ontzet)', 'Relief'),
         (r'(?:Kruittorenramp)', 'Powder tower explosion'),
         (r'(?:Frana)', 'Landslide'),
         (r'(?:Viaggio|Viaje|Voyage|Reise)', 'Voyage'),
         (r'(?:Convenio|Convention)', 'Convention')]
LINK = (r"(?:\s+(?:de la|del|della|de|di|da|do|von|bei|am|an der|zu|in|i|bij|vid|ved|van|à|of)\s+|"
        r"\s+d['’])")
ORDINAL = {'premier': 'First', 'première': 'First', 'primo': 'First', 'primer': 'First', 'erster': 'First',
           'erste': 'First', 'second': 'Second', 'seconde': 'Second', 'deuxième': 'Second', 'secondo': 'Second',
           'segundo': 'Second', 'zweiter': 'Second', 'zweite': 'Second', 'troisième': 'Third', 'terzo': 'Third',
           'tercer': 'Third', 'dritter': 'Third', 'dritte': 'Third', 'quatrième': 'Fourth', 'quarto': 'Fourth'}
# the kinds of Sejm, in the French and Polish names of the items ("Sejm extraordinaire de 1654", "Sejm
# konwokacyjny 1632"), and the towns of the Polish names ("Sejm piotrkowski 1548")
SEJM_KIND = [(r'couronnement|koronacyjn|coronation', 'Coronation'), (r'extraordinaire|nadzwyczajn', 'Extraordinary'),
             (r'ordinaire|zwyczajn', 'Ordinary'), (r'électora|elekcyjn', 'Election'),
             (r'convocation|konwokacyjn', 'Convocation'), (r'pacification|pacyfikacyjn', 'Pacification'),
             (r'abdication|abdykacyjn', 'Abdication'), (r'exécution|egzekucyjn', 'Execution'),
             (r'inquisition|inkwizycyjn', 'Inquisition')]
SEJM_TOWN = {'piotrkowski': 'Piotrków', 'krakowski': 'Kraków', 'radomski': 'Radom', 'bydgoski': 'Bydgoszcz',
             'parczewski': 'Parczew', 'lubelski': 'Lublin', 'warszawski': 'Warsaw', 'grodzieński': 'Grodno',
             'Cracovie': 'Kraków', 'Varsovie': 'Warsaw', 'Lublin': 'Lublin', 'Piotrkow': 'Piotrków',
             'Grodno': 'Grodno'}
# German names made of a town's adjective ("Rostocker Stadtbrand von 1677", "Altonaer Vertrag"), and the German
# names of towns that English calls otherwise
GERMAN_HEAD = {'Stadtbrand': 'Fire', 'Vertrag': 'Treaty', 'Frieden': 'Peace', 'Friede': 'Peace',
               'Konvent': 'Convent', 'Reichstag': 'Diet', 'Landtag': 'Diet', 'Blutbad': 'Massacre',
               'Aufstand': 'Revolt'}
GERMAN_TOWN = {'Warschau': 'Warsaw', 'Wien': 'Vienna', 'Prag': 'Prague', 'Köln': 'Cologne', 'München': 'Munich',
               'Nürnberg': 'Nuremberg', 'Braunschweig': 'Brunswick', 'Hannover': 'Hanover', 'Lüttich': 'Liège',
               'Mailand': 'Milan', 'Venedig': 'Venice', 'Rom': 'Rome', 'Kopenhagen': 'Copenhagen', 'Brem': 'Bremen',
               'Dresdn': 'Dresden', 'Emd': 'Emden', 'Bautzn': 'Bautzen', 'Cell': 'Celle'}
# Hungarian names made of a town's adjective ("Belényesi csata", "1723-as budai tűzvész")
HUNGARIAN_HEAD = {'csata': 'Battle of {}', 'ostrom': 'Siege of {}', 'tűzvész': 'Fire of {}', 'pestis': 'Plague in {}',
                  'árvíz': 'Flood at {}', 'felkelés': 'Revolt in {}', 'béke': 'Peace of {}'}
SEASON = {'hösten': 'autumn', 'vintern': 'winter', 'våren': 'spring', 'sommaren': 'summer'}


def english(label, y=None, loc=None):
    """An event name of another language with its head word in English ("Schlacht bei Hemmingstedt" -> "Battle of
    Hemmingstedt", "Premier concile de Mâcon" -> "First Council of Mâcon", "Riksdagen 1544" -> "Riksdag of 1544");
    None when it is not one of the plain forms here."""
    m = re.match(r'^Riksdagen (?:(hösten|vintern|våren|sommaren) )?(?:i (\S+) )?(\d{4}(?:[–-]\d{4})?)$', label)
    if m:
        return f'Riksdag of {SEASON[m[1]] + " " if m[1] else ""}{m[3]}' + (f' at {loc or m[2]}' if m[2] else '')
    m = re.match(r'^Mötet i (.+?),? (\d{4})$', label)
    if m:
        return f'Assembly at {m[1]}, {m[2]}'
    m = re.match(r'^Häxprocessen i (.+?)(?: (\d{4}))?$', label)
    if m:
        return f'Witch trial in {GERMAN_TOWN.get(m[1], m[1])}' + (f' ({m[2]})' if m[2] else '')
    m = re.match(r'^[Ss]tormvloed van (\d{4})$', label)
    if m:
        return f'Storm flood of {m[1]}'
    m = re.match(r'^Raz-de-marée aux Pays-Bas en (\d{4})$', label)
    if m:
        return f'Storm flood of {m[1]} in the Low Countries'
    m = re.match(r'^Moord op (.+)$', label)
    if m:
        return f'Murder of {m[1]}'
    m = re.match(r'^(.+) (Muharebesi|Kuşatması)$', label)
    if m:
        return f'{"Battle" if m[2] == "Muharebesi" else "Siege"} of {m[1]}'
    m = re.match(r'^([A-ZÄÖÜ]\w+?)er (' + '|'.join(GERMAN_HEAD) + r')(?: von)?(?: (\d{4}))?$', label)
    if m:
        town = m[1] + 'en' if m[1].endswith('ing') else m[1]      # Memminger -> Memmingen
        return f'{GERMAN_HEAD[m[2]]} of {GERMAN_TOWN.get(town, town)}' + (f' ({m[3]})' if m[3] else '')
    m = re.match(r'^(?:\d{4}-(?:as|es|ös) )?(\w+?)i (' + '|'.join(HUNGARIAN_HEAD) + r')$', label)
    if m:
        town = m[1][0].upper() + m[1][1:]
        town = re.sub(r'halm$', 'halom', town)
        return HUNGARIAN_HEAD[m[2]].format(town)
    m = re.match(r'^Požár (.+?)(?: \(?(\d{4})\)?)?$', label)
    if m:
        town = {'Prahy': 'Prague'}.get(m[1]) or (loc if loc and fold(loc)[:4] == fold(m[1])[:4] else None)
        return f'Fire of {town}' + (f' ({m[2]})' if m[2] else '') if town else None
    if re.match(r'^Sejm\b', label) and not re.search(r'\b(of|at)\b', label):
        year = re.search(r'\b(\d{4}(?:[/–-]\d{4})?)\b', label)
        year = year[1] if year else (str(y) if y else '')
        kind = next((k for pat, k in SEJM_KIND if re.search(pat, label, re.I)), '')
        if kind == 'Coronation':
            return f'Coronation Sejm of {year}'.strip()
        town = next((t for w, t in SEJM_TOWN.items() if re.search(r'\b' + w + r'\b', label)), None)
        if loc and (not town or fold(loc)[:5] == fold(town)[:5]):
            town = loc          # "Piotrków Trybunalski", the place the item gives
        return (f'{kind} Sejm of {year}'.strip() + (f' at {town}' if town else '')).strip()
    first = ''
    m = re.match(r'^(\w+)\s+(.*)$', label)
    if m and m[1].lower() in ORDINAL:
        first, label = ORDINAL[m[1].lower()] + ' ', m[2][0].upper() + m[2][1:]
    for pat, word in HEADS:
        m = re.match(r'^(?:(?:La|Le|El|Il|Die|Der|Das|O|A)\s+)?' + pat + LINK + r'(.+)$', label)
        if m and m[1][0].isupper() and not (' de la ' in label and not label.startswith('Bătălia')):
            return f'{first}{word} of ' + re.sub(r' (\d{4})$', r' (\1)', m[1].strip())
    return None


def year_clash(y, desc, label=''):
    """Whether the description (or the name) names years and none of them is within ten of the date ("1895 coal
    mine accident" dated 189 on Wikidata, "Disturbios en Tiflis de 2024" dated before 1600)."""
    for text in (desc or '', label or ''):
        ys = [int(x) for x in re.findall(r'(?<![\d.])(\d{3,4})(?![\d.])', text) if 100 <= int(x) <= 2100]
        if ys and not any(abs(abs(y) - v) <= 10 for v in ys):
            return True
    return False


# an item that is a place (a former parish, a hamlet) dated by a start time
PLACE = re.compile(r'^(former )?(parish|commune|hamlet|village|municipality|human settlement|currency)\b|'
                   r'\b(hamlet|commune|parish|village|municipality) (in|of)\b', re.I)
# earthquakes, tsunamis and eruptions: NOAA's catalogues (tools/open_ncei.py) have them. Storm floods, which they do
# not have, are kept, even when a description calls one a "storm surge or tsunami" (the North Sea flood of 1014)
HAZARD = re.compile(r'erdbeben|terremot|sismo|seism|séisme|earthquake|quake|tsunami|raz-de-marée|vulkan|volcan|'
                    r'eruption|éruption|erupción', re.I)
FLOOD = re.compile(r'\bflood|stormvloed|sturmflut|raz-de-marée|storm surge', re.I)


def main():
    data = sys.argv[sys.argv.index('--data') + 1] if '--data' in sys.argv else 'data'
    qids, titles, words = ours(data)        # read first: the fetching below takes a while
    raw = json.load(open(RAW, encoding='utf-8')) if os.path.exists(RAW) else {}
    if '--fetch' in sys.argv or 'cands' not in raw:
        out = {}
        for a, b in slices():
            rows = cands(a, b)
            for r in rows:
                k = qid(r['item'])
                rec = out.setdefault(k, {'sl': int(r['sl']), 'cls': []})
                rec['cls'] = sorted(set(rec['cls']) | set((r.get('cls') or '').split()))
            log(f'{a}..{b}: {len(rows)} rows -> {len(out)} items')
        raw['cands'] = out
        with open(RAW, 'w', encoding='utf-8') as f:
            json.dump(raw, f)
    from fetch_events import class_ancestors, classify, details
    if '--fetch' in sys.argv or 'anc' not in raw:
        classes = {c for v in raw['cands'].values() for c in v['cls']}
        raw['anc'] = {c: sorted(v) for c, v in class_ancestors(classes).items()}
        with open(RAW, 'w', encoding='utf-8') as f:
            json.dump(raw, f)
    anc = {c: set(v) for c, v in raw['anc'].items()}
    typed, recurring = {}, set()
    stats = collections.Counter()
    for k, v in raw['cands'].items():
        if k in qids:
            stats['ours already'] += 1
            continue
        t = classify(v['cls'], anc)
        roots = set(v['cls']).union(*(anc.get(c, set()) for c in v['cls']))
        if t == 'politics' and 'Q17537576' in roots:
            stats['a work, not an event'] += 1         # a song, a currency, a statue ("Stryper Wyfke")
            continue
        if t in ('politics', 'religion') and 'Q15275719' in roots and 'Q43229' not in roots:
            recurring.add(k)        # "Holy Week in Ateca", left out below unless its name has a year
        if 'Q132821' in roots and t in ('disaster', 'battle', 'war'):
            t = 'violence'                              # a murder
        if t not in KEEP:
            stats[f'class {t}'] += 1
            continue
        typed[k] = t
    need = sorted(set(typed) - set(raw.get('det', {})))
    if need:
        det = raw.get('det', {})
        det.update(details(need))
        raw['det'] = det
        with open(RAW, 'w', encoding='utf-8') as f:
            json.dump(raw, f)
    need = sorted(k for k in typed if not (raw['det'].get(k) or {}).get('label') and k not in raw.get('names', {}))
    if need:
        from wd_early import stage_c
        names = raw.get('names', {})
        for k, r in stage_c(need).items():
            names[k] = r['labels']
        for k in need:
            names.setdefault(k, {})
        raw['names'] = names
        with open(RAW, 'w', encoding='utf-8') as f:
            json.dump(raw, f)
    from build_events import (century_note, good_label, narrow_locs, parse_point, parse_time, pick_main, split_pairs,
                              to_date)
    from classify import military_strike
    from open_data import Modern
    from wd_early import label_of
    modern = Modern(data)
    region = json.load(open(os.path.join(data, 'meta.json'), encoding='utf-8'))['regionOf']
    recs = []
    for k, t in sorted(typed.items(), key=lambda kv: int(kv[0][1:])):
        r = raw['det'].get(k)
        if not r:
            stats['no details'] += 1
            continue
        label = (r.get('label') or '').strip()
        if not good_label(label):
            label = label_of({'labels': raw.get('names', {}).get(k, {})}) or ''
            if good_label(label):
                stats['named in another language'] += 1
        if not good_label(label):
            stats['no name in a Latin script'] += 1
            continue
        label = label[0].upper() + label[1:]
        dates = collections.defaultdict(list)
        century = {}
        for prop, val, prec, cal in split_pairs(r.get('dates'), 4):
            dt = to_date(val, prec, cal)
            if dt and int(prec) == 7:       # known to the century: its middle, with a note
                y, note = century_note(parse_time(val)[0], 7)
                dt = (y, 0, 0, 1)
                century[y] = note
            if dt:
                dates[prop].append((int(prec), dt))
        main, more_ends = pick_main(dates)
        if not main:
            stats['no year'] += 1
            continue
        y, m, d, approx = main
        if y >= UNTIL or y < FROM:
            continue
        if year_clash(y, r.get('desc'), label):
            stats['date against its own description or name'] += 1
            continue
        if HAZARD.search(label + ' ' + (r.get('desc') or '')) and not FLOOD.search(label):
            stats['earthquake, tsunami or eruption (NOAA has them)'] += 1
            continue
        locs0, _ = narrow_locs(split_pairs(r.get('locs'), 2))
        label = english(label, y, locs0[0][1] if locs0 else None) or label
        # a date in another language after the name: "Treaty of Westminster (julio de 1654)" -> "(1654)"
        m2 = re.search(r' \(((?:[^\W\d_]+ )+)(\d{4})\)$', label)
        if m2 and not re.search(r'\b(January|February|March|April|May|June|July|August|September|October|November|'
                                r'December|of|and|the)\b', m2[1]):
            label = label[:m2.start()] + f' ({m2[2]})'
        if y < 400 and re.search(r'\bOlympi(ad|c Games)\b', label):
            stats['ancient Olympic Games (tools/ancient_olympics.py has them)'] += 1
            continue
        if k in recurring and not re.search(r'\d', label):
            stats['a recurring event'] += 1
            continue
        if PLACE.search(r.get('desc') or ''):
            stats['a place, not an event'] += 1         # "Bothoa, former parish in Côtes-d'Armor"
            continue
        if r.get('enwiki') in titles:
            stats['same article'] += 1
            continue
        if named_before(label, y, words):
            stats['named already'] += 1
            continue
        e = {'i': f'{PREFIX}{k[1:]}', 'l': label, 'y': y, 't': t, 's': raw['cands'][k]['sl'],
             'src': f'https://www.wikidata.org/wiki/{k}', 'srcn': 'Wikidata', 'ds': 'CC0'}
        if m:
            e['m'] = m
            if d:
                e['dd'] = d
        if approx:
            e['ya'] = 1
        ends = [dt[0] for _, dt in dates['P582']] + more_ends
        if ends and max(ends) > y:
            e['y2'] = max(ends)
        if approx and y in century:
            e['dn'] = century[y] + (f' to {century[e["y2"]]}' if e.get('y2') in century else '')
        if r.get('desc'):
            e['d'] = short_desc(r['desc'])
        if r.get('enwiki'):
            e['w'] = r['enwiki']
        pt = parse_point(r.get('coord'))
        locs, wide = narrow_locs(split_pairs(r.get('locs'), 2))
        if locs:
            e['loc'] = locs[0][1]
        if not pt:
            for bits in locs:
                if len(bits) >= 3 and parse_point(bits[2]):
                    pt = parse_point(bits[2])
                    e['ap'] = 1
                    break
        if not pt:
            stats['no point'] += 1
            continue
        e['lo'], e['la'] = pt
        mc = modern.near(*pt)
        if CENTURY and (not mc or region.get(mc, 'Europe') in ('Europe', 'North America')):
            stats['in Europe, North America or at sea'] += 1
            continue
        if mc:
            e['mc'] = mc
        parts = split_pairs(r.get('parts'))
        if parts:
            e['pa'] = [p[1] for p in parts[:6]]
        pof = split_pairs(r.get('partof'))
        if pof:
            e['po'] = pof[0][1]
        low = label.lower()
        # the event pass's fixes of type slips: a riot or a mutiny classed as a battle is a revolt
        if t in ('war', 'battle') and (any(w in low for w in ('riot', 'uprising', 'revolt', 'rebellion', 'insurrection',
                                                              'mutiny', 'protest'))
                                       or 'strike' in low and not military_strike(label, e.get('d') or '')):
            e['t'] = 'revolt'
        if e['t'] in ('war', 'battle', 'revolt') and any(w in low for w in ('massacre', 'genocide', 'pogrom')):
            e['t'] = 'violence'
        recs.append(e)
        stats[e['t']] += 1
    # two items of one event in a year ("Tratado Provisional de Lisboa" and "... del 7 de mayo de 1681"): the
    # shorter name stays, and of two with the same name, the better known
    recs.sort(key=lambda e: (e['y'], len(e['l']), -e['s'], e['i']))
    kept = []
    for e in recs:
        k = fold(e['l'])
        if any(fold(x['l']) == k or (k.startswith(fold(x['l']) + ' ') and x['t'] == e['t'] and
                                      not k[len(fold(x['l'])) + 1].isdigit())
               for x in kept[-60:] if x['y'] == e['y']):
            stats['two items, one event'] += 1
            stats[e['t']] -= 1
            continue
        kept.append(e)
    recs = kept
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    recs = mend(recs)
    doc = {'source': 'Wikidata (CC0), https://query.wikidata.org/, as tools/wd_early_events.py reads it', 'events': recs}
    with open(os.path.join(TOOLS, 'curated', 'added', OUT), 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    log(f'{OUT}: {len(recs)} records; ' + ', '.join(f'{k}: {v}' for k, v in sorted(stats.items())))


if __name__ == '__main__':
    main()
