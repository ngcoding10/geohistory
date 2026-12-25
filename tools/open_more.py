#!/usr/bin/env python3
"""Records from more open datasets, each fetched with tools/context/fetch_pages.py into DIR:

    python3 -I tools/open_more.py DIR tools/curated/added --data data [--report]

All are files of raw.githubusercontent.com. T = rfordatascience/tidytuesday (a CC0 repository), main/data.

  gnis_names.raw, gnis_history.raw   T/2023/2023-06-27/us_place_names.csv, us_place_history.csv: the populated
                 places of the U.S. Geographic Names Information System (U.S. Geological Survey, public domain)
                 and its history notes -> open_places_us.json ('tpg…'): a town's founding, settlement, platting or
                 incorporation, where a sentence of the note opens with it and gives the year ("Founded in 1882
                 and platted in 1885."). The record quotes the note.
  cesta_a.raw    cestastanford/historical-us-city-populations, data/1790-2010_MASTER.csv ("public domain"): city
                 populations at each census -> open_census_us.json ('tpk…'): the hundred largest places of each
                 census year, and each place's first figure
  tt_museums.raw T/2022/2022-11-22/museums.csv, the Mapping Museums database of UK museums (Birkbeck, University
                 of London; Creative Commons BY) -> open_museums_uk.json ('tpu…'): openings with one known year
  tt_meteor.raw  T/2019/2019-06-11/meteorites.csv, the Meteoritical Society's list as NASA publishes it
                 -> open_meteorites.json ('tpt…'): the witnessed falls
  tt_tornado.raw T/2023/2023-05-16/tornados.csv, NOAA Storm Prediction Center, 1950-2022
                 -> open_tornadoes.json ('tpo…'): those rated 4 or 5, or with five deaths or more
  tate_artists.raw  tategallery/collection, artist_data.csv (CC0) -> open_artists.json ('tpa…'): births and
                 deaths of the artists, at the town the row names
  moma_exh.raw   MuseumofModernArt/exhibitions, MoMAExhibitions1929to1989.csv (CC0) -> open_moma.json ('tpe…'):
                 each exhibition, at the museum (its point is the one the MusicBrainz place
                 aaaa6015-5ece-4e92-b870-01b29346fd1d gives: 40.7616, -73.9776)
  tt_fairs.raw   T/2024/2024-08-13/worlds_fairs.csv, from Wikipedia's list of world expositions
                 -> open_fairs.json ('tpi…')

A record says only what its row gives. One is left out where our events already have the same thing (a founding of
the town in the year, a birth of the name in the year, a meteorite, tornado or exposition near the point). Towns
outside the United States are placed with tools/curated/places_ne.json, our own gazetteer and (last)
tools/curated/places_ror.json, inside the country the row names; a name two towns share is left out unless one is three times the other's size. Records carry 'ds',
the dataset's licence, for the panel's source line.
"""
import calendar
import collections
import csv
import datetime
import hashlib
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import topic_years as T                           # noqa: E402  the gazetteer
from open_data import Modern, date_text, write    # noqa: E402
from places_tgn import PEOPLES                   # noqa: E402

RAW = 'https://raw.githubusercontent.com/'
TT = RAW + 'rfordatascience/tidytuesday/main/data/'
STATES = {'AL': 'Alabama', 'AK': 'Alaska', 'AZ': 'Arizona', 'AR': 'Arkansas', 'CA': 'California', 'CO': 'Colorado',
          'CT': 'Connecticut', 'DE': 'Delaware', 'DC': 'the District of Columbia', 'FL': 'Florida', 'GA': 'Georgia',
          'HI': 'Hawaii', 'ID': 'Idaho', 'IL': 'Illinois', 'IN': 'Indiana', 'IA': 'Iowa', 'KS': 'Kansas',
          'KY': 'Kentucky', 'LA': 'Louisiana', 'ME': 'Maine', 'MD': 'Maryland', 'MA': 'Massachusetts',
          'MI': 'Michigan', 'MN': 'Minnesota', 'MS': 'Mississippi', 'MO': 'Missouri', 'MT': 'Montana',
          'NE': 'Nebraska', 'NV': 'Nevada', 'NH': 'New Hampshire', 'NJ': 'New Jersey', 'NM': 'New Mexico',
          'NY': 'New York', 'NC': 'North Carolina', 'ND': 'North Dakota', 'OH': 'Ohio', 'OK': 'Oklahoma',
          'OR': 'Oregon', 'PA': 'Pennsylvania', 'RI': 'Rhode Island', 'SC': 'South Carolina', 'SD': 'South Dakota',
          'TN': 'Tennessee', 'TX': 'Texas', 'UT': 'Utah', 'VT': 'Vermont', 'VA': 'Virginia', 'WA': 'Washington',
          'WV': 'West Virginia', 'WI': 'Wisconsin', 'WY': 'Wyoming', 'PR': 'Puerto Rico'}
# the Tate's names of countries (each in its own language)
TATE = {'United Kingdom': 'GB', 'United States': 'US', 'France': 'FR', 'Deutschland': 'DE', 'Italia': 'IT',
        'Éire': 'IE', 'Polska': 'PL', 'Canada': 'CA', 'België': 'BE', 'Nederland': 'NL', 'Rossiya': 'RU',
        'Brasil': 'BR', 'Schweiz': 'CH', 'España': 'ES', 'Österreich': 'AT', 'Nihon': 'JP', 'Bharat': 'IN',
        'Australia': 'AU', 'Zhonghua': 'CN', 'South Africa': 'ZA', 'Argentina': 'AR', 'Ukrayina': 'UA',
        'Ceská Republika': 'CZ', "Yisra'el": 'IL', 'México': 'MX', 'România': 'RO', 'Magyarország': 'HU',
        'Sverige': 'SE', 'Portugal': 'PT', 'Îran': 'IR', 'New Zealand': 'NZ', 'Ellás': 'GR', 'Colombia': 'CO',
        'Cuba': 'CU', 'Danmark': 'DK', 'Hrvatska': 'HR', 'Al-Lubnan': 'LB', 'Misr': 'EG', 'Venezuela': 'VE',
        'Türkiye': 'TR', 'Slovenija': 'SI', 'Pakistan': 'PK', 'Chile': 'CL', 'Perú': 'PE', 'Belarus': 'BY',
        'Lietuva': 'LT', 'Norge': 'NO', 'Latvija': 'LV', 'Slovenská Republika': 'SK', "Taehan Min'guk": 'KR',
        'Sri Lanka': 'LK', 'Viet Nam': 'VN', "Al-Jaza'ir": 'DZ', 'Bosna i Hercegovina': 'BA', 'Guyana': 'GY',
        'Bulgaria': 'BG', 'Jamaica': 'JM', 'Singapore': 'SG', 'Indonesia': 'ID', 'Bangladesh': 'BD',
        'Mauritius': 'MU', 'Suriyah': 'SY', 'Suomi': 'FI'}
# the Tate's names of towns, where Natural Earth has the English one
TATE_TOWN = {'Roma': 'Rome', 'Wien': 'Vienna', 'Warszawa': 'Warsaw', 'Milano': 'Milan', 'Moskva': 'Moscow',
             'Lisboa': 'Lisbon', 'Ciudad de México': 'Mexico City', 'Bruxelles': 'Brussels', 'Venezia': 'Venice',
             'München': 'Munich', 'Genève': 'Geneva', 'Firenze': 'Florence', 'Praha': 'Prague', 'Kiyev': 'Kiev',
             'Napoli': 'Naples', 'Torino': 'Turin', 'Köln': 'Cologne', 'Sankt-Peterburg': 'Saint Petersburg',
             'Bucuresti': 'Bucharest', 'Athínai': 'Athens', 'København': 'Copenhagen', 'Genova': 'Genoa',
             'Beograd': 'Belgrade', 'Den Haag': 'The Hague', 'Antwerpen': 'Antwerp', 'Sevilla': 'Seville',
             'Kraków': 'Krakow', 'Zürich': 'Zurich', 'Nürnberg': 'Nuremberg', 'Hannover': 'Hanover'}
VERB = r'(founded|first settled|settled|platted|incorporated|established|laid out|chartered|surveyed|organized)'
YEAR = r'(1[5-9]\d\d|20[01]\d)\b(?!\'?s)'
FIRST = re.compile(r'^(?:(?:The |This )?(?:town|city|village|community|settlement|townsite|borough|place) was |'
                   r'(?:It )?was )?' + VERB + r'((?:(?:,| and|, and) ' + VERB + r')*)'
                   r'(?: as an? [a-z ]{2,25}?)?(?: by [^,.;()]{2,60}?)? in ' + YEAR, re.I)
MORE = re.compile(r'(?:,|\band|;)\s+(?:was\s+|then\s+|later\s+)?' + VERB + r'(?: as an? [a-z ]{2,25}?)? in ' + YEAR,
                  re.I)
MAJOR_VERB = {'founded', 'settled', 'first settled', 'established', 'laid out', 'chartered'}


def key(name):
    t = unicodedata.normalize('NFKD', name)
    return re.sub(r'[^a-z0-9]+', ' ', ''.join(c for c in t if not unicodedata.combining(c)).lower()).strip()


def rows(src, name, enc='utf-8-sig'):
    return list(csv.DictReader(open(os.path.join(src, name + '.raw'), encoding=enc, newline='')))


def url_of(src, name):
    return json.load(open(os.path.join(src, name + '.meta.json'), encoding='utf-8'))['url']


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


class Ours:
    """Our events with a point, by year: (lon, lat, name in small letters, type); and the names of the births and
    deaths of a year."""
    KEEP = ('tpc', 'tp1', 'tp2')      # city timelines and topic pages: Wikipedia's sentences

    def __init__(self, data):
        self.by, self.life = collections.defaultdict(list), collections.defaultdict(set)
        d = os.path.join(data, 'events')
        for f in os.listdir(d):
            if not re.match(r'-?\d+_-?\d+\.json$', f):
                continue
            for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
                if e['i'][:2] == 'tp' and e['i'][:3] not in self.KEEP:
                    continue        # a record of an open dataset (this tool's or another's) is not a duplicate's proof
                if e['t'] in ('birth', 'death'):
                    self.life[(e['t'], e['y'])].add(key(re.sub(r'^(Birth|Death) of ', '', e['l'])))
                if e.get('lo') is not None:
                    self.by[e['y']].append((e['lo'], e['la'], e['l'].lower(), e['t'], e.get('m'), e.get('dd')))

    def near(self, y, lo, la, deg, test):
        return any(abs(a[0] - lo) <= deg and abs(a[1] - la) <= deg and test(a) for a in self.by.get(y, ()))


class Towns:
    """A town of a country: Natural Earth's first, then our gazetteer's; none where two share the name and
    neither is three times the other."""

    def __init__(self, data, G=None):
        G = G or T.gazetteer(data)
        self.gaz, self.countries = G[0], G[1]
        self.ne = collections.defaultdict(list)
        doc = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'curated', 'places_ne.json'),
                             encoding='utf-8'))
        for name, asc, alt, iso, lo, la, pop in doc['places']:
            for n in {key(x) for x in (name, asc, *alt)}:
                self.ne[n].append((pop, lo, la, iso))
        for v in self.ne.values():
            v.sort(reverse=True)
        # the towns of the ROR dump (tools/curated/places_ror.json: GeoNames points), the last resort
        self.ror = collections.defaultdict(list)
        doc = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'curated', 'places_ror.json'),
                             encoding='utf-8'))
        for name, cc, lo, la, n in doc['places']:
            self.ror[(key(name), cc)].append((n, lo, la))
        for v in self.ror.values():
            v.sort(reverse=True)
        # the towns of tools/curated/places_tgn.json (the Getty's place names, CC0): small towns, after the rest
        self.tgn = collections.defaultdict(list)
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'curated', 'places_tgn.json')
        if os.path.exists(p):
            for names, cc, lo, la in json.load(open(p, encoding='utf-8'))['places']:
                for n in {key(x) for x in names if x not in PEOPLES}:      # "Italian, Sienese" is no birthplace
                    self.tgn[(n, cc)].append((lo, la))

    def point(self, city, iso):
        cand = [p for p in self.ne.get(key(city), []) if p[3] == iso]
        if cand:
            if len(cand) > 1 and cand[0][0] < 3 * cand[1][0]:
                return None
            return cand[0][1], cand[0][2]
        if iso == 'US':
            return None
        for r in self.gaz.get(city, []):
            if r[2] == iso:
                return r[0], r[1]
        v = self.ror.get((key(city), iso))
        if v and (len(v) == 1 or v[0][0] >= 2 * v[1][0]):
            return v[0][1], v[0][2]
        v = self.tgn.get((key(city), iso))
        if v and all(abs(a[0] - v[0][0]) < 0.3 and abs(a[1] - v[0][1]) < 0.3 for a in v):    # one town of the name
            return v[0][0], v[0][1]
        return None


def clean_note(t):
    t = re.sub(r'\s*\([A-Z]{2}-[A-Z]\d+[^)]*\)', '', t)
    return ' '.join(t.split())


def gnis(src, modern, ours):
    places = {}
    for r in rows(src, 'gnis_names'):
        la, lo = num(r['prim_lat_dec']), num(r['prim_long_dec'])
        if la is None or lo is None or (la == 0 and lo == 0):
            continue
        places[r['feature_id']] = (r['feature_name'], r['state_name'], r['county_name'], round(lo, 4), round(la, 4))
    url = url_of(src, 'gnis_history')
    now = datetime.date.today().year
    recs, dup = [], 0
    for r in rows(src, 'gnis_history'):
        if r['history'] in ('', 'NA') or r['feature_id'] not in places:
            continue
        name, state, county, lo, la = places[r['feature_id']]
        note = clean_note(r['history'])
        got = collections.OrderedDict()
        for s in re.split(r'(?<=[.;])\s+', note):
            m = FIRST.match(s)
            if not m:
                continue
            verbs = [m.group(1).lower()] + [v.lower() for v in re.findall(VERB, m.group(2) or '', re.I)]
            got.setdefault(int(m.group(m.lastindex)), []).extend(verbs)
            for m2 in MORE.finditer(s, m.end()):
                got.setdefault(int(m2.group(2)), []).append(m2.group(1).lower())
        if not got:
            continue
        quote = note if len(note) <= 420 else note[:420].rsplit(' ', 1)[0].rstrip(',;:') + ' …'
        where = name + ', ' + state
        if county not in ('', 'NA') and '(' not in county and state != 'Alaska':
            where += f' ({county} {"Parish" if state == "Louisiana" else "County"})'
        for y, verbs in got.items():
            if not 1565 <= y <= now:
                continue
            verbs = list(collections.OrderedDict.fromkeys('settled' if v == 'first settled' else v for v in verbs))
            nk = name.lower()
            if ours.near(y, lo, la, 0.3, lambda a: a[3] == 'founding' and nk in a[2]):
                dup += 1
                continue
            act = verbs[0] if len(verbs) == 1 else ', '.join(verbs[:-1]) + ' and ' + verbs[-1]
            e = {'i': f'tpg{r["feature_id"]}-{y}', 'l': f'{name}, {state}: {act}', 'y': y, 't': 'founding',
                 's': 2 if MAJOR_VERB & set(verbs) else 1, 'src': url,
                 'srcn': 'U.S. Geographic Names Information System (U.S. Geological Survey)', 'ds': 'public domain',
                 'd': f'{where}. The Geographic Names Information System notes of the place: “{quote}”',
                 'lo': lo, 'la': la, 'loc': name}
            mc = modern.near(lo, la)
            if mc:
                e['mc'] = mc
            recs.append(e)
    return recs, dup, places


def ordinal(n):
    return f'{n}{"th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")}'


def census(src, modern):
    url = url_of(src, 'cesta_a')
    years = [str(y) for y in range(1790, 2011, 10)]
    cities = {}
    for r in rows(src, 'cesta_a'):
        la, lo = num(r['LAT']) or num(r['LAT_BING']), num(r['LON']) or num(r['LON_BING'])
        if la is None or lo is None or r['ST'] not in STATES:
            continue
        pops = {int(y): int(float(r[y])) for y in years if num(r[y])}
        k = r['CityST']
        if not pops or (k in cities and max(cities[k][0].values()) >= max(pops.values())):
            continue
        cities[k] = (pops, r['City'], r['ST'], round(lo, 4), round(la, 4), r['Population Source'], r['ID'])
    recs = []
    for y in range(1790, 2011, 10):
        ranked = sorted(((c[0][y], k) for k, c in cities.items() if y in c[0]), reverse=True)
        rank = {k: i + 1 for i, (p, k) in enumerate(ranked)}
        for k, c in cities.items():
            pops, city, st, lo, la, psrc, cid = c
            if y not in pops:
                continue
            first = y == min(pops)
            if rank[k] > 100 and not first:
                continue
            state = STATES[st]
            d = f'{city}, {state} had {pops[y]:,} people in {y}'
            if rank[k] <= 100:
                d += f', the {ordinal(rank[k])} largest' if rank[k] > 1 else ', the largest'
                d += ' of the places in the compilation that year'
            if (y - 10) in pops:
                d += f'; in {y - 10} it had {pops[y - 10]:,}'
            d += '.'
            if first:
                d += ' It is the first figure the compilation has for the place.'
            if psrc:
                d += f' Source of the figures, by the compilation: {psrc}.'
            e = {'i': f'tpk{cid}-{y}', 'l': f'Population of {city}, {state}: {pops[y]:,}', 'y': y, 't': 'other',
                 's': 4 if rank[k] <= 10 else 2 if rank[k] <= 100 else 1, 'src': url,
                 'srcn': 'United States Historical City Populations, 1790–2010 (U.S. Census Bureau and Erik Steiner, '
                         'Spatial History Project, Stanford University)', 'ds': 'public domain',
                 'd': d, 'lo': lo, 'la': la, 'loc': city}
            mc = modern.near(lo, la)
            if mc:
                e['mc'] = mc
            recs.append(e)
    return recs, cities


def museums(src, modern):
    url = url_of(src, 'tt_museums')
    now = datetime.date.today().year
    recs = []
    for r in rows(src, 'tt_museums'):
        a, _, b = r['Year_opened'].partition(':')
        la, lo = num(r['Latitude']), num(r['Longitude'])
        name, town = r['Name_of_museum'].strip(), r['Village,_Town_or_City'].strip()
        if not a.isdigit() or a != b or not 1500 <= int(a) <= now or la is None or lo is None or name in ('', 'NA'):
            continue
        y = int(a)
        subj = ', '.join(p.replace('_', ' ').lower() for p in r['Subject_Matter'].split('-') if p and p != 'NA')
        d = f'{name}, a museum' + (f' in {town}' if town not in ('', 'NA') else '') + (f' (subject: {subj})' if subj else '')
        d += f', opened in {y}'
        ca, _, cb = r['Year_closed'].partition(':')
        if ca.isdigit() and ca == cb and y <= int(ca) <= now:
            d += f' and closed in {ca}'
        d += ', by the Mapping Museums database of museums in the United Kingdom.'
        e = {'i': 'tpu' + re.sub(r'[^A-Za-z0-9]', '', r['museum_id']), 'y': y, 't': 'founding', 's': 2, 'src': url,
             'l': f'{name} opens' + (f' ({town})' if town not in ('', 'NA') and town.lower() not in name.lower() else ''),
             'srcn': 'Mapping Museums database (Birkbeck, University of London; www.mappingmuseums.org)',
             'ds': 'Creative Commons BY', 'd': d, 'lo': round(lo, 4), 'la': round(la, 4)}
        if town not in ('', 'NA'):
            e['loc'] = town
        if r['Subject_Matter'].startswith('Arts'):
            e['g'] = ['art']
        mc = modern.near(e['lo'], e['la'])
        if mc:
            e['mc'] = mc
        recs.append(e)
    return recs


def meteorites(src, modern, ours):
    url = url_of(src, 'tt_meteor')
    recs, dup = [], 0
    for r in rows(src, 'tt_meteor'):
        y, la, lo = num(r['year']), num(r['lat']), num(r['long'])
        if r['fall'] != 'Fell' or y is None or la is None or lo is None or (la == 0 and lo == 0) or y > 2013:
            continue
        y = int(y)
        if ours.near(y, lo, la, 3.0, lambda a: re.search(r'\bmeteor(ite)?s?\b', a[2])):
            dup += 1
            continue
        g = num(r['mass'])
        mass = '' if not g else f', {g / 1000:,.1f} kg'.replace('.0 kg', ' kg') if g >= 1000 else f', {g:g} g'
        e = {'i': 'tpt' + r['id'], 'l': f'Meteorite fall: {r["name"]}', 'y': y, 't': 'other',
             's': 3 if g and g >= 100000 else 2, 'src': url,
             'srcn': "Meteorite Landings (The Meteoritical Society's list, published by NASA)", 'ds': 'CC0 repository',
             'd': f'The {r["name"]} meteorite (class {r["class"]}{mass}) fell in {y}: the list records it as a fall '
                  'that was seen, and gives this point for it.',
             'lo': round(lo, 3), 'la': round(la, 3), 'g': ['science']}
        mc = modern.iso(e['lo'], e['la'])
        if mc:
            e['mc'] = mc
        recs.append(e)
    return recs, dup


def tornadoes(src, modern, ours, places):
    url = url_of(src, 'tt_tornado')
    grid = collections.defaultdict(list)
    for name, state, county, lo, la in places.values():
        grid[(round(lo * 5), round(la * 5))].append((lo, la, name, state))
    groups = collections.OrderedDict()
    for r in rows(src, 'tt_tornado'):
        k = (r['date'], r['om']) if r['ns'] != '1' else (r['date'], r['om'], r['st'], r['slat'], r['slon'])
        groups.setdefault(k, []).append(r)
    recs, dup = [], 0
    for k, g in groups.items():
        r = max(g, key=lambda x: (num(x['len']) or 0, int(x['fat'])))
        fat, inj = max(int(x['fat']) for x in g), max(int(x['inj']) for x in g)
        mag = int(r['mag']) if r['mag'].isdigit() else None
        if not ((mag or 0) >= 4 or fat >= 5):
            continue
        sts = list(collections.OrderedDict.fromkeys(x['st'] for x in g))
        if any(s not in STATES for s in sts):
            continue
        lo, la = num(r['slon']), num(r['slat'])
        if lo is None or la is None or (lo == 0 and la == 0):
            continue
        y, m, dd = (int(x) for x in r['date'].split('-'))
        day = datetime.date(y, m, dd)
        if any(ours.near(t.year, lo, la, 3.0, lambda a, t=t: 'tornado' in a[2] and (a[4], a[5]) == (t.month, t.day))
               for t in (day - datetime.timedelta(1), day, day + datetime.timedelta(1))):
            dup += 1
            continue
        scale = ('EF' if y >= 2007 else 'F') + (str(mag) if mag is not None else '')
        where = STATES[sts[0]] if len(sts) == 1 else ', '.join(STATES[s] for s in sts[:-1]) + ' and ' + STATES[sts[-1]]
        best = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for p in grid.get((round(lo * 5) + dx, round(la * 5) + dy), ()):
                    dist = ((p[0] - lo) * 0.78) ** 2 + (p[1] - la) ** 2
                    if dist < 0.01 and (best is None or dist < best[0]):
                        best = (dist, p[2], p[3])
        label = (f'{scale} tornado' if mag is not None else 'Tornado') + f' in {where}' + (f': {fat} killed' if fat else '')
        d = ('A tornado' + (f' rated {scale}' if mag is not None else '') + f' in {where} on {date_text(y, m, dd)}'
             + (f'; its track began near {best[1]}, {best[2]}' if best else ''))
        if fat or inj:
            d += f'. It killed {fat} and injured {inj}' if fat else f'. It injured {inj}'
        ln = num(r['len'])
        if ln:
            d += f'. The track was {ln:g} mile{"" if ln == 1 else "s"} ({ln * 1.609:.0f} km) long'
        d += ". From the records of NOAA's Storm Prediction Center."
        e = {'i': 'tpo' + r['date'].replace('-', '') + '-' + hashlib.sha1('|'.join(map(str, k)).encode()).hexdigest()[:6],
             'l': label, 'y': y, 'm': m, 'dd': dd, 't': 'disaster',
             's': 6 if fat >= 50 else 4 if fat >= 20 or mag == 5 else 3 if fat >= 5 else 2, 'src': url,
             'srcn': 'Storm Prediction Center tornado records, 1950–2022 (NOAA)', 'ds': 'CC0 repository',
             'd': d, 'lo': round(lo, 3), 'la': round(la, 3)}
        mc = modern.near(e['lo'], e['la'])
        if mc:
            e['mc'] = mc
        recs.append(e)
    return recs, dup


def artists(src, modern, ours, towns):
    url = url_of(src, 'tate_artists')
    now = datetime.date.today().year
    recs, miss, dup = [], collections.Counter(), 0
    for r in rows(src, 'tate_artists'):
        name = r['name'].strip()
        if r['gender'] not in ('Male', 'Female') or name.count(',') > 1 or '(' in name or 'School' in name:
            continue
        if ',' in name:
            sur, fore = (p.strip() for p in name.split(','))
            name = f'{fore} {sur}'
        for kind, word, yk, pk in (('birth', 'Birth', 'yearOfBirth', 'placeOfBirth'),
                                   ('death', 'Death', 'yearOfDeath', 'placeOfDeath')):
            if not r[yk].isdigit() or r[pk].count(',') != 1:
                continue
            y = int(r[yk])
            city, country = (p.strip() for p in r[pk].split(','))
            iso = TATE.get(country)
            if not 1000 <= y <= now or not iso:
                continue
            if key(name) in ours.life[(kind, y)]:
                dup += 1
                continue
            pt = towns.point(TATE_TOWN.get(city, city), iso)
            if pt is None:
                miss[r[pk]] += 1
                continue
            other = r['yearOfDeath'] if kind == 'birth' else r['yearOfBirth']
            d = (f'{name}, an artist with work in the Tate collection, '
                 + ('was born' if kind == 'birth' else 'died') + f' in {TATE_TOWN.get(city, city)} in {y}'
                 + (f' ({"died" if kind == "birth" else "born"} {other})' if other.isdigit() else '') + '.')
            recs.append({'i': f'tpa{kind[0]}{r["id"]}', 'l': f'{word} of {name}', 'y': y, 't': kind, 's': 2,
                         'src': url, 'srcn': "Tate collection metadata (github.com/tategallery/collection)",
                         'ds': 'CC0', 'd': d, 'lo': round(pt[0], 3), 'la': round(pt[1], 3), 'mc': iso, 'ap': 1,
                         'loc': TATE_TOWN.get(city, city), 'g': ['art']})
    return recs, miss, dup


def moma(src):
    url = url_of(src, 'moma_exh')
    ex = collections.OrderedDict()
    for r in rows(src, 'moma_exh', 'cp1252'):
        x = ex.setdefault(r['ExhibitionID'], {'r': r, 'cur': [], 'art': []})
        who = ' '.join(r['DisplayName'].split())
        if who and r['ExhibitionRole'] == 'Curator' and who not in x['cur']:
            x['cur'].append(who)
        elif who and r['ExhibitionRole'] == 'Artist' and who not in x['art']:
            x['art'].append(who)
    recs = []
    for xid, x in ex.items():
        r = x['r']
        title = ' '.join(r['ExhibitionTitle'].split())
        try:
            m, dd, y = (int(p) for p in r['ExhibitionBeginDate'].split('/'))
            datetime.date(y, m, dd)
        except ValueError:
            continue
        if not title or not xid:
            continue
        d = f'“{title}”' + (f', exhibition no. {r["ExhibitionNumber"]}' if r['ExhibitionNumber'] else ', an exhibition')
        d += f' of the Museum of Modern Art, New York, opened on {date_text(y, m, dd)}'
        try:
            m2, d2, y2 = (int(p) for p in r['ExhibitionEndDate'].split('/'))
            if datetime.date(y2, m2, d2) > datetime.date(y, m, dd):
                d += f' and ran to {date_text(y2, m2, d2)}'
        except ValueError:
            pass
        d += '.'
        if x['cur']:
            d += f' Curator{"s" if len(x["cur"]) > 1 else ""}: {", ".join(x["cur"][:4])}.'
        if x['art']:
            n = len(x['art'])
            d += ' Artists the index lists: ' + ', '.join(x['art'][:6]) + (f' and {n - 6} more' if n > 6 else '') + '.'
        short = title if len(title) <= 90 else title[:90].rsplit(' ', 1)[0].rstrip(',;:') + ' …'
        recs.append({'i': 'tpe' + re.sub(r'[^A-Za-z0-9]', '', xid), 'l': f'MoMA exhibition: {short}', 'y': y, 'm': m,
                     'dd': dd, 't': 'culture', 's': 2, 'src': url,
                     'srcn': 'MoMA exhibitions 1929–1989 (github.com/MuseumofModernArt/exhibitions)', 'ds': 'CC0',
                     'd': d, 'lo': -73.9776, 'la': 40.7616, 'mc': 'US', 'loc': 'New York City', 'g': ['art']})
    return recs


def fairs(src, modern, ours, towns):
    url = url_of(src, 'tt_fairs')
    recs, miss, dup = [], [], 0
    for r in rows(src, 'tt_fairs'):
        iso = towns.countries.get(r['country'])
        pt = towns.point(r['city'], iso) if iso else None
        if pt is None:
            miss.append((r['city'], r['country']))
            continue
        y, m = int(r['start_year']), int(r['start_month'])
        if ours.near(y, pt[0], pt[1], 1.5, lambda a: re.search(r"expo|exhibition|world's fair|centennial", a[2])):
            dup += 1
            continue
        name = ' '.join(r['name_of_exposition'].split())
        d = (f'{name} ({r["category"]}) in {r["city"]}, {r["country"]}, from {calendar.month_name[m]} {y} to '
             f'{calendar.month_name[int(r["end_month"])]} {r["end_year"]}')
        if r['theme'] not in ('', 'NA'):
            d += f'; theme: {r["theme"]}'
        v = num(r['visitors'])
        if v:
            d += f'; {v:g} million visitors'
        d += ". From Wikipedia's list of world expositions, as the dataset copied it."
        recs.append({'i': f'tpi{y}-' + hashlib.sha1((name + r['city']).encode()).hexdigest()[:6],
                     'l': f'{name} opens ({r["city"]})' if r['city'].lower() not in name.lower() else f'{name} opens',
                     'y': y, 'm': m, 't': 'culture', 's': 4, 'src': url,
                     'srcn': "World's fairs (from Wikipedia's list of world expositions)",
                     'ds': 'Wikipedia text, CC BY-SA 4.0', 'd': d, 'lo': round(pt[0], 3), 'la': round(pt[1], 3),
                     'mc': iso, 'ap': 1, 'loc': r['city']})
    return recs, miss, dup


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    report = '--report' in sys.argv
    modern, ours, towns = Modern(data), Ours(data), Towns(data)

    recs, dup, places = gnis(src, modern, ours)
    write(out, 'open_places_us.json', 'U.S. Geographic Names Information System, populated places and their history '
          'notes (U.S. Geological Survey, public domain), from ' + TT + '2023/2023-06-27/, as tools/open_more.py '
          'reads them', recs)
    print(len(recs), 'town foundings;', dup, 'already ours')

    recs, cities = census(src, modern)
    write(out, 'open_census_us.json', 'United States Historical City Populations, 1790-2010 (U.S. Census Bureau and '
          'Erik Steiner, Spatial History Project, Center for Spatial and Textual Analysis, Stanford University), '
          'github.com/cestastanford/historical-us-city-populations, as tools/open_more.py reads it', recs)
    print(len(recs), 'city populations of', len(cities), 'places')

    recs = museums(src, modern)
    write(out, 'open_museums_uk.json', 'Mapping Museums database (Birkbeck, University of London), Creative Commons '
          'BY: data downloaded from the Mapping Museums website at www.mappingmuseums.org, accessed on 2022-11-22, '
          'as ' + TT + '2022/2022-11-22/museums.csv has it', recs)
    print(len(recs), 'museum openings')

    recs, dup = meteorites(src, modern, ours)
    write(out, 'open_meteorites.json', "Meteorite Landings, the Meteoritical Society's list as NASA publishes it, "
          'from the CC0 repository rfordatascience/tidytuesday (data/2019/2019-06-11/meteorites.csv)', recs)
    print(len(recs), 'meteorite falls;', dup, 'already ours')

    recs, dup = tornadoes(src, modern, ours, places)
    write(out, 'open_tornadoes.json', "NOAA Storm Prediction Center tornado records 1950-2022, from the CC0 "
          'repository rfordatascience/tidytuesday (data/2023/2023-05-16/tornados.csv)', recs)
    print(len(recs), 'tornadoes;', dup, 'already ours')

    recs, miss, dup = artists(src, modern, ours, towns)
    write(out, 'open_artists.json', 'Tate collection metadata (github.com/tategallery/collection, CC0): '
          'artist_data.csv, as tools/open_more.py reads it', recs)
    print(len(recs), 'artists\' births and deaths;', dup, 'already ours;', sum(miss.values()), 'with no point')
    if report:
        print(miss.most_common(40))

    recs = moma(src)
    write(out, 'open_moma.json', 'The Museum of Modern Art exhibition index 1929-1989 '
          '(github.com/MuseumofModernArt/exhibitions, CC0), as tools/open_more.py reads it', recs)
    print(len(recs), 'MoMA exhibitions')

    recs, miss, dup = fairs(src, modern, ours, towns)
    write(out, 'open_fairs.json', "World's fairs, scraped from Wikipedia's list of world expositions (CC BY-SA 4.0), "
          'from rfordatascience/tidytuesday (data/2024/2024-08-13/worlds_fairs.csv)', recs)
    print(len(recs), "world's fairs;", dup, 'already ours;', len(miss), 'with no point', miss if report else '')


if __name__ == '__main__':
    main()
