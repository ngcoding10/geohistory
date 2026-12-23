#!/usr/bin/env python3
"""Plague in the towns of Europe and the Mediterranean, 1347 to 1900, from Biraben's inventory (ODbL 1.0).

Jean-Noël Biraben's inventory of plague outbreaks (Les hommes et la peste en France et dans les pays européens et
méditerranéens, 1975 to 1976) lists the years in which plague is recorded in each town. Büntgen and colleagues
digitised and geocoded it (Digitizing historical plague, Clinical Infectious Diseases, 2012; the data on EnviDat by
Ulf Büntgen and Christian Ginzler, doi:10.16904/envidat.181, ODbL with the Database Contents License), and Tristan
Hotham repaired that file
(swapped coordinates, a broken row, repeated rows, five mislocated towns) in The Plague Years (Zenodo, 2026,
doi:10.5281/zenodo.24136717; the data tables under the ODbL 1.0). This pass reads Hotham's outbreaks.csv and
towns.csv: 6,848 town-years in 1,172 towns.

    python3 tools/biraben_plague.py [--data data]

Writes tools/curated/added/biraben_plague.json ('tpbp…'), one record per episode as Hotham counts them, a run of
consecutive years with plague in one town: "Plague at Lyon", under epidemics, from the episode's first year to its
last (y2), at the town's point. A town's first episode, when it starts in 1347 to 1353, is "Black Death at …". Two
spellings of one town ("Epinal" and "EPinal") are merged, and a name is shown with its accents where Wikidata's
label for the place at the point differs from it only in them ("Poznan" becomes Poznań).

Left out:
  - an episode our events have already: a record about plague or the Black Death (not a regional one such as
    "Black Death in Italy", nor a birth, death or reign) in years that meet the episode's, within 3 km of the
    town, or within 30 km if it names the town, such as the Great Plague of London;
  - a town whose name the geocoder probably read as the wrong place: a better known place of the same name lies
    more than 50 km away (on Wikidata, by label or alias, with at least twice the Wikipedia editions of any place
    of that name at the point), as with "Newcastle", put at Newcastle on Clun, and "Reggio", put in Piedmont,
    unless it is in KEEP;
  - the towns in DROP, regions read as villages ("Thüringen", put in Vorarlberg) and parish names put at a
    namesake far from the parish.
Sarlat, put 74 km from Sarlat-la-Canéda where there is no place of that name, is moved to the town (MOVE).
The inventory is a record of surviving documents: France holds 40% of it, eastern Europe is thin, and Moscow and
Constantinople are absent. The records show where plague was written down, not its full extent.
"""
import collections
import csv
import hashlib
import io
import json
import math
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DESC_MAX, TOOLS, fetch, log, qid, short_desc, sparql   # noqa: E402

OUT = 'biraben_plague.json'
ZENODO = 'https://zenodo.org/api/records/24136717/files/{}/content'
SRC = 'https://doi.org/10.5281/zenodo.24136717'
SRCN = "Biraben's inventory of plague outbreaks, digitised by Büntgen et al. (2012) and repaired by Hotham (2026)"

# names the geocoder put at the wrong place that the check against Wikidata does not catch (or may not)
DROP = {
    'Thüringen': 'Thuringia, put at the village of Thüringen in Vorarlberg',
    'Spessart': 'the Spessart hills, put at the village of Spessart in the Eifel',
    'Zmudz': 'Samogitia (Żmudź), put at a village near Chełm',
    'Westmoreland': 'Westmorland in England, put in County Kilkenny',
    'Furness': 'Furness in England, put in County Kildare',
    'Podol\'sk': 'Podolia, put at Podolsk near Moscow',
    'Primorsk': 'put on the Gulf of Finland, an unlikely place for a record of 1564',
    'Samborz': 'Sambor (Sambir), put in Lower Silesia',
    'Ragaine': 'Ragnit (Ragainė), put in central Lithuania',
    'Bille': 'not a town; put near Gütersloh',
    'Neumarkt': 'no Neumarkt at the point, near Jüterbog',
    'Overrath': 'Overath near Cologne, put in the Münsterland',
    'Montemor': 'Montemor-o-Novo or Montemor-o-Velho, put in the Algarve',
    'Cahen': 'Caen, put in the Pas-de-Calais',
    'Saint Martin': 'a parish name, put in Cornwall',
    'Saint Mary Hill': 'St Mary-at-Hill in London (1665), put in the Vale of Glamorgan',
    'Saint Nicholas': 'a parish name, put in Pembrokeshire',
    'Saint Katherines': 'St Katharine\'s by the Tower in London, put in Aberdeenshire',
    'Saint Mary\'s': 'a parish name, put in Orkney',
    'Newcastle': 'put at Newcastle on Clun; the inventory has Newcastle upon Tyne as well',
    'Berwick': 'put at Berwick in Sussex; the inventory has Berwick-upon-Tweed as well',
    'Burlington': 'Bridlington, put in Shropshire',
    'Reggio': 'put in Piedmont; the inventory has Reggio nell\'Emilia and Reggio di Calabria as well',
}
# towns the check against Wikidata doubts wrongly
KEEP = {
    'Jaroslaw': 'Jarosław in Poland; the namesake is Yaroslavl',
    'Louth': 'Louth in Lincolnshire, struck in 1631; the namesake is County Louth',
    'Troia': 'Troia in Apulia; the namesake is Troy',
    'Vienne': 'Vienne on the Rhône; the inventory has Vienna as Wien',
}
MOVE = {'Sarlat': (1.217, 44.889, 'Sarlat-la-Canéda; the source point is 74 km away in Corrèze')}
# display names: the modern English name where the inventory gives an old one, a bare one or a misspelling
NAME = {'Gdansk': 'Gdańsk', 'Kraków': 'Kraków', 'Izmir': 'Izmir', 'Bone': 'Annaba', 'Djidjelli': 'Jijel',
        'Tripoli': 'Tripoli', 'Chillon (Château)': 'Chillon Castle', 'Dublin Industrial Estate': 'Dublin',
        'Massa lombarda': 'Massa Lombarda', 'Stratford-Upon-Avon': 'Stratford-upon-Avon', 'Noja': 'Noicattaro',
        'Elblag': 'Elbląg', 'Elk': 'Ełk', 'Gizycko': 'Giżycko', 'Inowroclaw': 'Inowrocław', 'Jaroslaw': 'Jarosław',
        'Jedrzejów': 'Jędrzejów', 'Ketrzyn': 'Kętrzyn', 'Leczyca': 'Łęczyca', 'Lomza': 'Łomża', 'Pinczów': 'Pińczów',
        'Plock': 'Płock', 'Poznan': 'Poznań', 'Pultusk': 'Pułtusk', 'Torun': 'Toruń', 'Wegorzewo': 'Węgorzewo',
        'Wroclaw': 'Wrocław', 'Zmigród': 'Żmigród', 'Klaipeda': 'Klaipėda', 'Aluksne': 'Alūksne', 'Gerona': 'Girona',
        'Játiva': 'Xàtiva', 'El Ferrol': 'Ferrol', 'Villagarcia': 'Vilagarcía de Arousa', 'Villareal': 'Vila-real',
        'San Sebastian': 'San Sebastián', 'Meran': 'Merano', 'Bury St. Edmunds': 'Bury St Edmunds',
        'Saint Albans': 'St Albans', 'Saint Bees': 'St Bees', 'Chalfont Saint Giles': 'Chalfont St Giles',
        'Donhead Saint Mary': 'Donhead St Mary', 'Ogbourne Saint Andrew': 'Ogbourne St Andrew',
        'Alés': 'Alès', 'Brianèon': 'Briançon', 'EPinal': 'Épinal', 'Epinal': 'Épinal', 'Epernay': 'Épernay',
        'Etampes': 'Étampes', 'Sarlat': 'Sarlat-la-Canéda'}
LANGS = {'GBR': ['cy'], 'IRL': ['ga'], 'FRA': ['fr'], 'DEU': ['de'], 'AUT': ['de'], 'CHE': ['de', 'fr', 'it'],
         'ITA': ['it'], 'ESP': ['es', 'ca', 'gl', 'eu'], 'PRT': ['pt'], 'POL': ['pl', 'de'], 'LTU': ['lt', 'pl'],
         'LVA': ['lv', 'de'], 'EST': ['et', 'de'], 'RUS': ['ru'], 'CZE': ['cs', 'de'], 'SVN': ['sl', 'it'],
         'DZA': ['fr'], 'TUN': ['fr'], 'MAR': ['fr'], 'LBY': ['it'], 'EGY': ['fr'], 'LBN': ['fr'], 'TUR': ['tr']}
SMALL = {'upon', 'on', 'of', 'the', 'de', 'del', 'della', 'di', 'la', 'le', 'les', 'sur', 'en', 'an', 'am', 'der',
         'im', 'in', 'y', 'da', 'do', 'dos', 'das', 'e', 'et', 'nell\'Emilia', 'bei', 'lès', 'sous', 'aux'}
PLAGUE = re.compile(r'\b(plague|pestilence|black death|bubonic)\b', re.I)
REGIONAL = re.compile(r'\b(in|across|through|throughout|reaches|spreads (to|in)) (the )?(Italy|France|southern France|'
                      r'England|Britain|Europe|Middle East|Spain|Germany|Scotland|Ireland|Egypt|Syria|Sicily|'
                      r'Scandinavia|Norway|Sweden|Iceland|Russia|Poland)\b', re.I)


def csv_rows(name):
    body = fetch(ZENODO.format(name), cache_key='biraben|' + name, ext='.csv')
    return list(csv.DictReader(io.StringIO(body.decode('utf-8'))))


def km(lo1, la1, lo2, la2):
    p1, p2 = math.radians(la1), math.radians(la2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lo2 - lo1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(min(1, a)))


def fold(t):
    """Lower case without accents, 'St' read as 'Saint', other marks as spaces."""
    t = unicodedata.normalize('NFKD', t.replace('ł', 'l').replace('Ł', 'L'))
    t = ''.join(c for c in t if not unicodedata.combining(c)).lower()
    t = re.sub(r'\bst\.? ', 'saint ', t)
    return re.sub(r'[^a-z]+', ' ', t).strip()


def variants(town):
    """The spellings to look for on Wikidata: the inventory's, its English one, Saint/St and the case of small
    words."""
    names = {town['town']}
    eng = town['town_english']
    if eng:
        names.add(eng)
        m = re.fullmatch(r'(.+?) \((.+)\)', eng)
        if m:
            names |= {m[1], m[2]}
    if town['town'] in NAME:
        names.add(NAME[town['town']])
    out = set()
    for n in names:
        out.add(n)
        out.add(n.replace('-', ' '))
        words = re.split(r'([ -])', n)
        out.add(''.join(w if w in ' -' else (w.lower() if w.lower() in SMALL and i else w[:1].upper() + w[1:])
                        for i, w in enumerate(words)))
        if re.search(r'\bSaint\b', n):
            out.add(re.sub(r'\bSaint\b', 'St', n))
            out.add(re.sub(r'\bSaint\b', 'St.', n))
        if re.search(r'\bSt\. ', n):
            out.add(n.replace('St. ', 'St '))
            out.add(n.replace('St. ', 'Saint '))
    return out


def gazetteer(towns):
    """Wikidata items with a point whose label or alias is one of the towns' spellings: {spelling: {(q, lo, la,
    sitelinks)}}."""
    lits = sorted({(v, lang) for t in towns for v in variants(t)
                   for lang in ['en', 'mul'] + LANGS.get(t['country_iso3'], [])})
    out = collections.defaultdict(set)
    for i in range(0, len(lits), 300):
        vals = ' '.join(json.dumps(v, ensure_ascii=False) + '@' + lang for v, lang in lits[i:i + 300])
        for r in sparql(f'''SELECT ?n ?x ?c ?sl WHERE {{ VALUES ?n {{ {vals} }}
  {{ ?x rdfs:label ?n }} UNION {{ ?x skos:altLabel ?n }}
  ?x wdt:P625 ?c ; wikibase:sitelinks ?sl . }}'''):
            m = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', r['c'])
            if m:
                out[r['n']].add((qid(r['x']), float(m[1]), float(m[2]), int(r['sl'])))
    return out


def labels(qids):
    """English labels of the given items."""
    out = {}
    qids = sorted(qids, key=lambda q: int(q[1:]))
    for i in range(0, len(qids), 300):
        v = ' '.join('wd:' + q for q in qids[i:i + 300])
        for r in sparql(f'SELECT ?x ?l WHERE {{ VALUES ?x {{ {v} }} ?x rdfs:label ?l FILTER(LANG(?l) = "en") }}'):
            out[qid(r['x'])] = r['l']
    return out


def candidates(t, gaz):
    lo, la = float(t['lon']), float(t['lat'])
    cands = {c for v in variants(t) for c in gaz.get(v, ())}
    return [(km(lo, la, c[1], c[2]),) + c for c in cands if -30 <= c[1] <= 60 and 20 <= c[2] <= 72]


def doubtful(t, cands):
    """(editions of the place at the point, editions of the better known namesake, its id, km), or None."""
    near = max((c[4] for c in cands if c[0] <= 25), default=0)
    far = max(((c[4], c) for c in cands if c[0] > 50), default=(0, None))
    if far[0] >= 20 and far[0] >= 2 * max(near, 5):
        return near, far[0], far[1][1], round(far[1][0])
    return None


def ours(data):
    """Records about plague our events have (not this file's): [(y, y2, lo, la, folded text)]."""
    out = []
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m[2]) < 1340 or int(m[1]) > 1905:
            continue
        doc = json.load(open(os.path.join(d, f), encoding='utf-8'))
        for e in doc['events'] + doc.get('ongoing', []):
            if e['i'].startswith('tpbp') or e.get('lo') is None or e.get('t') in ('ruler', 'birth', 'death'):
                continue
            if re.search(r'\bdancing\b', e['l'], re.I) or REGIONAL.search(e['l']):
                continue
            if PLAGUE.search(e['l']) or (e.get('t') == 'epidemic' and PLAGUE.search(e.get('d') or '')):
                out.append((e['y'], e.get('y2') or e['y'], e['lo'], e['la'], ' ' + fold(e['l'] + ' ' + (e.get('d') or '')) + ' '))
    return out


def episodes(years):
    runs = []
    for y in sorted(years):
        if runs and y == runs[-1][-1] + 1:
            runs[-1].append(y)
        else:
            runs.append([y])
    return runs


def main():
    data = sys.argv[sys.argv.index('--data') + 1] if '--data' in sys.argv else 'data'
    from open_data import Modern
    rows = csv_rows('outbreaks.csv')
    towns = sorted(csv_rows('towns.csv'), key=lambda t: t['town'])
    first = {r['town']: r for r in csv_rows('black_death_first_wave.csv')}
    years = collections.defaultdict(set)
    for r in rows:
        years[r['town']].add(int(r['year']))
    gaz = gazetteer(towns)
    cands = {t['town']: candidates(t, gaz) for t in towns}
    names = labels({c[1] for cs in cands.values() for c in cs if c[0] <= 25})
    stats = collections.Counter()
    places = []        # [shown, lo, la, towns, years]
    for t in towns:
        name = t['town']
        doubt = doubtful(t, cands[name])
        if name in DROP or (doubt and name not in KEEP and name not in MOVE):
            if doubt and name not in DROP:
                log(f'  left out: {name}: {doubt[0]} editions at the point, {doubt[1]} for {doubt[2]} {doubt[3]} km away')
            stats['towns left out (place doubtful)'] += 1
            stats['episodes left out (place doubtful)'] += len(episodes(years[name]))
            continue
        lo, la = (MOVE[name][0], MOVE[name][1]) if name in MOVE else (float(t['lon']), float(t['lat']))
        shown = NAME.get(name) or re.sub(r' \(.*\)$', '', t['town_english'])
        if not shown:
            # the label of the place at the point, when it is the inventory's name with accents ("Poznań")
            near = sorted((c for c in cands[name] if c[0] <= 25 and fold(names.get(c[1], '')) == fold(name)),
                          key=lambda c: -c[4])
            shown = re.sub(r' \(.*\)$', '', names[near[0][1]]) if near else name
        same = [p for p in places if p[0] == shown and km(lo, la, p[1], p[2]) <= 5]
        if same:
            same[0][3].append(name)
            same[0][4] |= years[name]
            stats['spellings merged'] += 1
            continue
        places.append([shown, lo, la, [name], set(years[name]), t['country_iso3']])
    have = ours(data)
    modern = Modern(data)
    recs = []
    for shown, lo, la, tnames, yrs, iso in places:
        lo, la = round(lo, 3), round(la, 3)
        key = hashlib.md5(f'{tnames[0]}|{iso}'.encode()).hexdigest()[:6]
        mc = modern.near(lo, la)
        runs = episodes(yrs)
        all_years = sorted(yrs)
        spoken = {' ' + fold(n) + ' ' for n in [shown] + tnames}
        for k, run in enumerate(runs):
            y, y2 = run[0], run[-1]
            if any(ey <= y2 and ey2 >= y and (km(lo, la, elo, ela) <= 3 or (
                    km(lo, la, elo, ela) <= 30 and any(s in text for s in spoken)))
                   for ey, ey2, elo, ela, text in have):
                stats['episodes ours already'] += 1
                continue
            black = k == 0 and y <= 1353
            when = f'in {y}' if y == y2 else f'in {y} and {y2}' if y2 == y + 1 else f'in each year from {y} to {y2}'
            if black:
                far = (first.get(tnames[0]) or {}).get('km_from_messina') or ''
                parts = [f'The Black Death is recorded at {shown} {when}',
                         f' ({int(far):,} km from Messina, where it landed in 1347)' if far not in ('', '0') else '',
                         '.', f' Plague is recorded there in {len(all_years)} years to {all_years[-1]}.'
                         if len(runs) > 1 else '']
            else:
                parts = [f'Plague is recorded at {shown} {when}', '',
                         f'; the inventory has plague there in {len(all_years)} years from {all_years[0]} to '
                         f'{all_years[-1]}.' if len(runs) > 1 else '.', '']
            # the distance, then the town's other years, give way when the text would be cut
            text = ''.join(parts)
            if len(text) > DESC_MAX:
                text = ''.join(parts[:1] + parts[2:])
            if len(text) > DESC_MAX:
                text = parts[0] + '.'
            e = {'i': f'tpbp{y}x{key}', 'l': f'{"Black Death" if black else "Plague"} at {shown}', 'y': y,
                 't': 'epidemic', 's': 2 if black else 1, 'src': SRC, 'srcn': SRCN, 'ds': 'ODbL 1.0',
                 'd': short_desc(text), 'lo': lo, 'la': la, 'loc': shown}
            if y2 > y:
                e['y2'] = y2
            if mc:
                e['mc'] = mc
            recs.append(e)
            stats['Black Death' if black else 'plague'] += 1
    recs.sort(key=lambda e: (e['y'], e['i']))
    assert len({e['i'] for e in recs}) == len(recs)
    doc = {'source': f'{SRCN}, {SRC} (Open Database License 1.0), as tools/biraben_plague.py reads it',
           'events': recs}
    with open(os.path.join(TOOLS, 'curated', 'added', OUT), 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    log(f'{OUT}: {len(recs)} records in {len(places)} towns; '
        + ', '.join(f'{k}: {v}' for k, v in sorted(stats.items())))


if __name__ == '__main__':
    main()
