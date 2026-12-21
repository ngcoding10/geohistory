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
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CACHE, TOOLS, log, qid, short_desc, sparql   # noqa: E402
from fetch_events import xsd                                    # noqa: E402

RAW = os.path.join(CACHE, 'wd_early_events_raw.json')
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
    return out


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
            if e['i'].startswith('tp1e'):
                continue
            qids.update(re.findall(r'Q\d+', e['i']))
            if e.get('w'):
                titles.add(e['w'])
            if e['y'] < 1610:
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
         (r'(?:Traité|Tratado|Trattato|Vertrag|Verdrag)', 'Treaty'),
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
         (r'(?:Stadsbrand|Stadtbrand|Großbrand|Incendie|Incendio|Brand)', 'Fire')]
LINK = r"(?:\s+(?:de la|de|di|da|do|von|bei|am|an der|zu|in|bij|vid|ved|van|à|of)\s+|\s+d['’])"
ORDINAL = {'premier': 'First', 'première': 'First', 'primo': 'First', 'primer': 'First', 'erster': 'First',
           'erste': 'First', 'second': 'Second', 'seconde': 'Second', 'deuxième': 'Second', 'secondo': 'Second',
           'segundo': 'Second', 'zweiter': 'Second', 'zweite': 'Second', 'troisième': 'Third', 'terzo': 'Third',
           'tercer': 'Third', 'dritter': 'Third', 'dritte': 'Third', 'quatrième': 'Fourth', 'quarto': 'Fourth'}


def english(label, y=None, loc=None):
    """An event name of another language with its head word in English ("Schlacht bei Hemmingstedt" -> "Battle of
    Hemmingstedt", "Premier concile de Mâcon" -> "First Council of Mâcon", "Riksdagen 1544" -> "Riksdag of 1544");
    None when it is not one of the plain forms here."""
    m = re.match(r'^Riksdagen (\d{4})$', label)
    if m:
        return f'Riksdag of {m[1]}'
    m = re.match(r'^Mötet i (.+?),? (\d{4})$', label)
    if m:
        return f'Assembly at {m[1]}, {m[2]}'
    if re.match(r'^Sejm\b', label) and not re.search(r'\b(of|at)\b', label):
        year = re.search(r'\b(\d{4})\b', label)
        year = year[1] if year else (str(y) if y else '')
        if re.search(r'couronnement|koronacyjn|coronation', label, re.I):
            return f'Coronation Sejm of {year}'.strip()
        return (f'Sejm of {year}' + (f' at {loc}' if loc else '')).strip()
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


# earthquakes, tsunamis, eruptions and storm floods: NOAA's catalogues (tools/open_ncei.py) have them
HAZARD = re.compile(r'erdbeben|terremot|sismo|seism|séisme|earthquake|quake|tsunami|raz-de-marée|vulkan|volcan|'
                    r'eruption|éruption|erupción|stormvloed|sturmflut', re.I)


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
    typed = {}
    stats = collections.Counter()
    for k, v in raw['cands'].items():
        if k in qids:
            stats['ours already'] += 1
            continue
        t = classify(v['cls'], anc)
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
    from build_events import good_label, narrow_locs, parse_point, pick_main, split_pairs, to_date
    from classify import military_strike
    from open_data import Modern
    from wd_early import label_of
    modern = Modern(data)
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
        for prop, val, prec, cal in split_pairs(r.get('dates'), 4):
            dt = to_date(val, prec, cal)
            if dt:
                dates[prop].append((int(prec), dt))
        main, more_ends = pick_main(dates)
        if not main:
            stats['no year'] += 1
            continue
        y, m, d, approx = main
        if y >= 1600:
            continue
        if year_clash(y, r.get('desc'), label):
            stats['date against its own description or name'] += 1
            continue
        if HAZARD.search(label + ' ' + (r.get('desc') or '')):
            stats['earthquake, eruption or flood (NOAA has them)'] += 1
            continue
        locs0, _ = narrow_locs(split_pairs(r.get('locs'), 2))
        label = english(label, y, locs0[0][1] if locs0 else None) or label
        if r.get('enwiki') in titles:
            stats['same article'] += 1
            continue
        if named_before(label, y, words):
            stats['named already'] += 1
            continue
        e = {'i': f'tp1e{k[1:]}', 'l': label, 'y': y, 't': t, 's': raw['cands'][k]['sl'],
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
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    doc = {'source': 'Wikidata (CC0), https://query.wikidata.org/, as tools/wd_early_events.py reads it', 'events': recs}
    with open(os.path.join(TOOLS, 'curated', 'added', 'wd_early_events.json'), 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    log(f'wd_early_events.json: {len(recs)} records; ' + ', '.join(f'{k}: {v}' for k, v in sorted(stats.items())))


if __name__ == '__main__':
    main()
