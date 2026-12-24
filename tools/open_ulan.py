#!/usr/bin/env python3
"""Births and deaths of artists from the Getty Union List of Artist Names (ULAN, CC0: "This dataset is available
under CC0", https://data.getty.edu/vocabularies/docs/), read from the Getty Vocabularies' public query service
https://data.getty.edu/vocab/sparql with tools/context/fetch_pages.py into DIR as seven result files (JSON):

    sq_births.raw   ?p ?label ?by ?bp   { ?p crm:P98i_was_born ?b ; rdfs:label ?label . ?b crm:P7_took_place_at ?bp ;
                                          crm:P4_has_time-span ?ts . ?ts crm:P82a_begin_of_the_begin ?by }
    sq_deaths.raw   ?p ?label ?dy ?dp   the same with crm:P100i_died_in and crm:P82b_end_of_the_end
    sq_bios.raw     ?p ?bio             the person's preferred biography line (a note of type aat:300460396)
    sq_refs.raw     ?p ?n               how many sources and contributors the entry cites (crm:P67i_is_referred_to_by)
    sq_places.raw   ?pl ?name ?wkt      the places of those births and deaths: name and point
    sq_towns.raw    ?pl                 those of them the Getty types as inhabited places (aat:300008347)
    sq_english.raw  ?pl ?t ?name        the towns' names marked as English (crm:P72_has_language aat:300388277)

    python3 -I tools/open_ulan.py DIR tools/curated/added/open_ulan.json --data data [--report]

The list gives every person a year of birth and death for sorting, estimated where it is not known ("active 1743"
gets a birth year of 1703). So a year is taken only where the entry's own biography line states it: "1837-1888" or
"born 1926" for a birth, "-1888" or "died 1701" for a death, and not after "ca.". The place must be one the Getty
types as an inhabited place (a town, not a country, county or district) and have a point; it is named in English
where the Getty gives an English name ("Moscow" for "Moskva"), else as Natural Earth names the town at that point,
else by the Getty's own name. The line must name a
trade this map has a topic for (painter, sculptor, architect, photographer, poet, composer, film director …).
Left out: a person whose birth or death we already have (the same name within a year); entries citing fewer than
MIN_REFS sources; and, beyond YEAR_CAP births and YEAR_CAP deaths a year, those citing the fewest.
Records are 'tp4b…' (birth) and 'tp4d…' (death) with the entry's number; year only.
"""
import collections
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern                    # noqa: E402
from open_more import key                       # noqa: E402
from places_tgn import PEOPLES                  # noqa: E402

MIN_REFS, YEAR_CAP = 6, 40
SRCN = 'Getty Union List of Artist Names'
TOPIC = (('art', r'paint|sculpt|artist|architect|printmak|engrav|photograph|draftsm|draughtsm|design|illustrat|etcher|'
                 r'lithograph|ceramic|potter|goldsmith|silversmith|miniaturist|calligraph|cartoonist|weaver|carver|'
                 r'medal|mosaic|glass|enamel|cabinetmaker|jewel|collector|dealer|patron|art historian|art critic|'
                 r'curator|muralist|watercolor|caricatur|builder|mason|woodcut|typograph'),
         ('books', r'\bpoet|writer|author|novelist|publisher|printer\b|bookbinder|journalist'),
         ('music', r'composer|musician|singer|pianist'),
         ('screen', r'filmmaker|film director|cinematograph|video artist|animator'),
         ('stage', r'\bactor|actress|playwright|dancer|choreograph|stage designer|scenograph|set designer'))
SUFFIX = {'jr.': 'Jr.', 'sr.': 'Sr.', 'ii': 'II', 'iii': 'III', 'the elder': 'the Elder', 'the younger': 'the Younger',
          'sir': None, 'dame': None, 'lord': None}


def rows(d, n):
    for r in json.load(open(os.path.join(d, f'sq_{n}.raw'), encoding='utf-8'))['results']['bindings']:
        yield {k: v['value'] for k, v in r.items()}


def year(v):
    m = re.match(r'(-?\d+)-\d\d-\d\d', v)
    return int(m.group(1)) if m else None


def natural(label):
    """'Ridley, Matthew White' -> 'Matthew White Ridley'; None for a form that is not a plain name."""
    label = ' '.join(label.split())
    if re.search(r'[\[\]\d;:]', label):
        return None
    parts = [p.strip() for p in label.split(',')]
    if len(parts) == 1:
        return label
    if len(parts) == 2 and parts[0] and parts[1]:
        return f'{parts[1]} {parts[0]}'
    if len(parts) == 3 and parts[2].lower() in SUFFIX:
        suf = SUFFIX[parts[2].lower()]
        return f'{parts[1]} {parts[0]}' + (f' {suf}' if suf else '')
    return None


def pkey(name):
    t = re.sub(r'\([^)]*\)', ' ', name)
    t = ''.join(c for c in unicodedata.normalize('NFKD', t) if not unicodedata.combining(c)).lower()
    return ' '.join(sorted(re.findall(r'[a-z0-9]+', t)))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern = Modern(data)
    here = os.path.dirname(os.path.abspath(__file__))
    # English names of towns: Natural Earth's place within a quarter of a degree that has the Getty's name as one of its
    grid = collections.defaultdict(list)
    for name, asc, alt, iso, lo, la, pop in json.load(open(os.path.join(here, 'curated', 'places_ne.json'),
                                                           encoding='utf-8'))['places']:
        grid[(round(lo * 2), round(la * 2))].append((lo, la, name, {key(x) for x in (name, asc, *alt)}))

    eng = collections.defaultdict(list)
    for r in rows(src, 'english'):
        m = re.search(r'/(\d+)-en$', r['t'])
        eng[r['pl']].append((int(m.group(1)) if m else 0, r['name']))

    def english(pl, nm, lo, la):
        names = [n for _, n in sorted(eng.get(pl, ()), reverse=True) if n not in PEOPLES]
        if names:
            nm = re.sub(r'\s*\([^)]*\)$', '', nm if nm in names else names[0])
            return re.sub(r'^(.+), (The|La|Le|Les)$', r'\2 \1', nm)       # "Hague, The"
        nm = re.sub(r'\s*\([^)]*\)$', '', nm)
        k = key(nm)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for a in grid.get((round(lo * 2) + dx, round(la * 2) + dy), ()):
                    if abs(a[0] - lo) <= 0.25 and abs(a[1] - la) <= 0.25 and k in a[3]:
                        return a[2]
        return nm

    have = collections.defaultdict(set)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if re.match(r'-?\d+_-?\d+\.json$', f):
            for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
                if e['t'] in ('birth', 'death') and not e['i'].startswith('tp4'):
                    have[(e['t'], e['y'])].add(pkey(re.sub(r'^(Birth|Death) of ', '', e['l'])))

    def known(kind, y, name):
        k = pkey(name)
        return any(k in have.get((kind, yy), ()) for yy in (y - 1, y, y + 1))

    towns = {r['pl'] for r in rows(src, 'towns')}
    places = {}
    for r in rows(src, 'places'):
        m = re.match(r'POINT\((-?[\d.]+) (-?[\d.]+)\)', r.get('wkt', ''))
        if m and r['pl'] in towns:
            places[r['pl']] = (r['name'], float(m.group(1)), float(m.group(2)))
    bios = {r['p']: ' '.join(r['bio'].split()) for r in rows(src, 'bios')}
    refs = {r['p']: int(r['n']) for r in rows(src, 'refs')}
    stats = collections.Counter()
    cand = collections.defaultdict(list)
    for kind, file, yk, pk, pre in (('birth', 'births', 'by', 'bp', 'tp4b'), ('death', 'deaths', 'dy', 'dp', 'tp4d')):
        for r in rows(src, file):
            p, y, bio = r['p'], year(r[yk]), bios.get(r['p'], '')
            if y is None or y < 1 or y > 2026:
                stats[kind + ' with no year AD'] += 1
                continue
            if kind == 'birth':
                said = re.search(rf'(?<!ca\. )(?<![\d-]){y}-|\bborn {y}\b', bio)
            else:
                said = re.search(rf'(?<=\d)-{y}\b|\bdied {y}\b', bio)
            if not said:
                stats[kind + ' year not stated in the entry (estimated)'] += 1
                continue
            g = [t for t, pat in TOPIC if re.search(pat, bio.split(', born')[0], re.I)]
            if not g:
                stats[kind + ' of a trade with no topic'] += 1
                continue
            if r[pk] not in places:
                stats[kind + ' not at a town with a point'] += 1
                continue
            name = natural(r['label'])
            if not name or len(name.split()) < 2:
                stats[kind + ' with no plain name'] += 1
                continue
            if refs.get(p, 0) < MIN_REFS:
                stats[kind + ' citing too few sources'] += 1
                continue
            if known(kind, y, name):
                stats[kind + ' already ours'] += 1
                continue
            cand[(kind, y)].append((refs.get(p, 0), p, name, bio, g, r[pk], pre))
    recs = []
    for (kind, y), v in cand.items():
        v.sort(key=lambda a: (-a[0], a[1]))
        stats[kind + ' over the year cap'] += max(0, len(v) - YEAR_CAP)
        seen = set()
        for n, p, name, bio, g, pl, pre in v[:YEAR_CAP]:
            if pkey(name) in seen:
                continue
            seen.add(pkey(name))
            pn, lo, la = places[pl]
            town = english(pl, pn, lo, la)
            uid = p.rsplit('/', 1)[-1]
            e = {'i': pre + uid, 'l': f'{"Birth" if kind == "birth" else "Death"} of {name}', 'y': y, 't': kind,
                 's': 2 if n >= 60 else 1, 'src': 'https://vocab.getty.edu/ulan/' + uid, 'srcn': SRCN, 'ds': 'CC0',
                 'd': f'{name} {"was born" if kind == "birth" else "died"} in {town} in {y}; the Getty Union List of '
                      f'Artist Names has the entry “{bio}”.',
                 'lo': round(lo, 3), 'la': round(la, 3), 'loc': town, 'g': g}
            mc = modern.near(lo, la)
            if mc:
                e['mc'] = mc
            recs.append(e)
            stats[kind] += 1
    recs.sort(key=lambda e: (e['y'], e['i']))
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'source': 'Getty Union List of Artist Names (CC0), https://data.getty.edu/vocab/sparql, '
                             'as tools/open_ulan.py reads it', 'events': recs}, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'records;', dict(stats))
    if '--report' in sys.argv:
        print(sorted(collections.Counter(e['y'] // 100 * 100 for e in recs).items()))
        print(collections.Counter(e.get('mc') for e in recs).most_common(15))
        print(collections.Counter(t for e in recs for t in e['g']).most_common())
        print('ids unique', len({e['i'] for e in recs}) == len(recs))
        import random
        random.seed(5)
        for e in random.sample(recs, 14):
            print(e['y'], e['l'], '|', e['d'], '|', e['lo'], e['la'], e.get('mc'), e['g'])


if __name__ == '__main__':
    main()
