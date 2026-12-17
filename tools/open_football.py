#!/usr/bin/env python3
"""Records of men's international football matches, from the CC0 dataset "international_results"
(https://github.com/martj42/international_results: results.csv and shootouts.csv).

    python3 -I tools/open_football.py RESULTS.csv SHOOTOUTS.csv tools/curated/added/football_intl.json --data data

Taken: every match to 1949, and from 1950 the matches of the final tournaments in MAJOR (the dataset has some
fifty thousand matches; the friendlies and qualifiers of later years are left out). Each record tells the two
teams, the score, the competition, the town and the country as the dataset gives them, and who won the penalty
shoot-out where shootouts.csv has one. The dataset names a team by its present name ("Russia" for the Soviet
Union's team); a record uses the name of the time where the dataset's own "country" column gives it: the country
of most of the team's home matches (not on neutral ground) within four years, when that is a name no country has
today, or "Ireland" for the team now called Northern Ireland.

A match is placed at its town: the point our own events give the town in that country, else the town of that name
and country in tools/curated/places_ne.json (Natural Earth, public domain); a town neither has is left out. Id:
'tpf' + the date + a hash of the two teams; tools/event_patch.py removes one the file no longer has.

With --women (and '-' for the shoot-outs file) it reads the women's results of the same author's
womens-international-results (the Unlicense) into ids 'tpw…': every match to 1999, then the final tournaments.
"""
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
import topic_years as T          # noqa: E402  the gazetteer

SRC = 'https://raw.githubusercontent.com/martj42/international_results/master/results.csv'
SRCN = 'International football results from 1872 (github.com/martj42/international_results)'
MAJOR = {'FIFA World Cup', 'UEFA Euro', 'Copa América', 'African Cup of Nations', 'AFC Asian Cup', 'Gold Cup',
         'CONCACAF Championship', 'Oceania Nations Cup', 'Confederations Cup', 'British Home Championship'}
ALL_TO = 1949
RANK = {'FIFA World Cup': 6, 'UEFA Euro': 5, 'Copa América': 5, 'African Cup of Nations': 5, 'AFC Asian Cup': 5,
        'Gold Cup': 4, 'CONCACAF Championship': 4, 'Oceania Nations Cup': 4, 'Confederations Cup': 4}
# the dataset's names of countries of the time that are one country today
OLD = {'Republic of Ireland': 'IE', 'Éire': 'IE', 'Irish Free State': 'IE', 'German DR': 'DE', 'Saarland': 'DE',
       'Swaziland': 'SZ', 'Malaya': 'MY', 'Dutch Guyana': 'SR', 'DR Congo': 'CD', 'Zaïre': 'CD',
       'Congo-Kinshasa': 'CD', 'Vietnam Republic': 'VN', 'North Vietnam': 'VN', 'Burma': 'MM',
       'British Guiana': 'GY', 'Western Samoa': 'WS', 'Tanganyika': 'TZ', 'Zanzibar': 'TZ', 'Upper Volta': 'BF',
       'Southern Rhodesia': 'ZW', 'Dahomey': 'BJ', 'Northern Rhodesia': 'ZM', 'Ceylon': 'LK', 'Gold Coast': 'GH',
       'Yemen AR': 'YE', 'Yemen DPR': 'YE'}
# the women's matches (https://github.com/martj42/womens-international-results, results.csv; the Unlicense):
# every match to 1999, and from 2000 the final tournaments in W_MAJOR
W_SRC = 'https://raw.githubusercontent.com/martj42/womens-international-results/master/results.csv'
W_SRCN = "Women's international football results (github.com/martj42/womens-international-results)"
W_MAJOR = {'FIFA World Cup', 'Olympic Games', 'UEFA Euro', 'Copa América', 'AFC Championship', 'AFC Asian Cup',
           'African Championship', 'Africa Cup of Nations', 'CONCACAF Championship', 'OFC Championship'}
W_ALL_TO = 1999
W_RANK = {'FIFA World Cup': 6, 'Olympic Games': 5, 'UEFA Euro': 5}
US_ALIAS = {'washington d c': ('washington', 'DC'), 'new york': ('new york city', 'NY')}
RENAME_OK = {('Northern Ireland', 'Ireland')}
# the dataset's short forms, written out
SHOWN = {'German DR': 'East Germany', 'Vietnam Republic': 'South Vietnam', 'Yemen DPR': 'South Yemen',
         'Yemen AR': 'North Yemen'}


def key(name):
    """A town's name without its accents, hyphens and capitals ("Port of Spain" is "Port-of-Spain")."""
    t = unicodedata.normalize('NFKD', name)
    return re.sub(r'[^a-z0-9]+', ' ', ''.join(c for c in t if not unicodedata.combining(c)).lower()).strip()


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    res, shoot, out = args[0], args[1], args[2]
    women = '--women' in sys.argv
    major, all_to, rank = (W_MAJOR, W_ALL_TO, W_RANK) if women else (MAJOR, ALL_TO, RANK)
    src, srcn, pre = (W_SRC, W_SRCN, 'tpw') if women else (SRC, SRCN, 'tpf')
    game = "Women's football" if women else 'Football'
    data = sys.argv[sys.argv.index('--data') + 1]
    G = T.gazetteer(data)
    gaz, countries = G[0], G[1]
    isos = set(countries.values())
    ne = collections.defaultdict(list)
    doc = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'curated', 'places_ne.json'),
                         encoding='utf-8'))
    for name, asc, alt, iso, lo, la, pop in doc['places']:
        for n in {key(x) for x in (name, asc, *alt)}:
            ne[n].append((pop, lo, la, iso))
    for v in ne.values():
        v.sort(reverse=True)
    rows = [r for r in csv.DictReader(open(res, encoding='utf-8', newline='')) if r['home_score'] not in ('', 'NA')]
    pens = {} if shoot == '-' else {(r['date'], r['home_team'], r['away_team']): r['winner']
                                    for r in csv.DictReader(open(shoot, encoding='utf-8', newline=''))}
    # the name of the time: the country of the team's home matches
    home = collections.defaultdict(list)
    for r in rows:
        if r['neutral'] == 'FALSE':
            home[r['home_team']].append((int(r['date'][:4]), r['country']))

    def name_then(team, year):
        c = collections.Counter(n for y, n in home.get(team, ()) if abs(y - year) <= 4)
        if not c:
            return SHOWN.get(team, team)
        n, k = c.most_common(1)[0]
        if n == team or k < 2 or k < 0.6 * sum(c.values()):
            return SHOWN.get(team, team)
        if (team, n) in RENAME_OK or (n not in countries and n not in OLD) or \
                (n in OLD and OLD[n] == (countries.get(team) or OLD.get(team))):
            return SHOWN.get(n, n)
        return SHOWN.get(team, team)

    # a US town the rules below leave out: the city of the census table (tools/curated/places_us.json), where the
    # name is one city's, or one city is four times the next (or the two are neighbours: Kansas City)
    us = collections.defaultdict(list)
    for name, st, lo, la, pop in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'curated',
                                                             'places_us.json'), encoding='utf-8'))['places']:
        us[re.sub(r'^saint ', 'st ', key(name))].append((pop, lo, la, st))
    for v in us.values():
        v.sort(reverse=True)

    def us_point(city):
        k = re.sub(r'^saint ', 'st ', key(city))
        k, st = US_ALIAS.get(k, (k, None))
        v = [p for p in us.get(k, []) if st is None or p[3] == st]
        if v and (len(v) == 1 or v[0][0] >= 4 * v[1][0]
                  or (abs(v[0][1] - v[1][1]) < 0.3 and abs(v[0][2] - v[1][2]) < 0.3)):
            return v[0][1], v[0][2], 'US'
        return None

    # the last resort outside the United States: the towns of the ROR dump (tools/curated/places_ror.json), where
    # the name is one town's in the country or one town has twice the next one's organisations
    ror = collections.defaultdict(list)
    for name, cc, lo, la, n in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'curated',
                                                           'places_ror.json'), encoding='utf-8'))['places']:
        ror[(key(name), cc)].append((n, lo, la))
    for v in ror.values():
        v.sort(reverse=True)

    def point(city, country, year):
        pt = point0(city, country, year)
        iso = countries.get(country) or OLD.get(country)
        if pt is None and iso == 'US':
            pt = us_point(city)
        elif pt is None and iso and not (country == 'Germany' and 1938 <= year <= 1945):
            v = ror.get((key(city), iso))
            if v and (len(v) == 1 or v[0][0] >= 2 * v[1][0]):
                pt = (v[0][1], v[0][2], iso)
        return pt

    def point0(city, country, year):
        iso = countries.get(country) or OLD.get(country)
        ok = {iso} if iso else None
        if country == 'Ireland' and year < 1922:
            ok = {'IE', 'GB'}       # all Ireland before partition: the town tells
        elif country == 'Germany' and 1938 <= year <= 1945:
            ok = {'DE', 'AT'}       # Germany with Austria
        # Natural Earth's town first (our events' point of a name may be a state's or a region's); two towns of
        # the name in the country: only one at least three times the other's size ("Pasadena" is not told apart)
        cand = [p for p in ne.get(key(city), []) if ok is None or p[3] in ok]
        if cand and (ok is not None or len({p[3] for p in cand}) == 1) and cand[0][3] in isos:
            if len(cand) > 1 and cand[0][0] < 3 * cand[1][0]:
                return None
            if cand[0][3] == 'US' and not any(r[2] == 'US' and abs(r[0] - cand[0][1]) < 0.6 and
                                              abs(r[1] - cand[0][2]) < 0.5 for r in gaz.get(city, [])):
                # a US town is one of many of its name and the dataset does not give the state: taken only
                # where our own events put the name at the same place ("Pasadena" is in Texas for Natural Earth)
                return None
            return cand[0][1], cand[0][2], cand[0][3]
        if ok == {'US'}:
            return None
        for r in gaz.get(city, []):
            if ok is None or r[2] in ok:
                if ok is None and len({x[2] for x in gaz[city]}) > 1:
                    break
                return r[0], r[1], r[2]
        return None

    today = datetime.date.today().isoformat()
    recs, miss, seen = [], collections.Counter(), set()
    for r in rows:
        y, mo, dd = (int(x) for x in r['date'].split('-'))
        if r['date'] > today or not (y <= all_to or r['tournament'] in major):
            continue
        pt = point(r['city'], r['country'], y)
        if pt is None:
            miss[(r['city'], r['country'])] += 1
            continue
        h, a = name_then(r['home_team'], y), name_then(r['away_team'], y)
        hs, as_ = int(float(r['home_score'])), int(float(r['away_score']))
        comp = r['tournament']
        friendly = comp == 'Friendly'
        label = f'{game}: {h} {hs}–{as_} {a}' + ('' if friendly else f' ({comp})')
        d = (f'{"Women" + chr(39) + "s i" if women else "I"}nternational football{" friendly" if friendly else ""}: {h} {hs}–{as_} {a}'
             + ('' if friendly else f', {comp}') + f', played in {r["city"]}, {SHOWN.get(r["country"], r["country"])}'
             + (' (neutral ground)' if r['neutral'] == 'TRUE' else '') + '.')
        w = pens.get((r['date'], r['home_team'], r['away_team']))
        if w:
            d += f' {name_then(w, y)} won the penalty shoot-out.'
        rid = pre + r['date'].replace('-', '') + '-' + hashlib.sha1(
            (r['home_team'] + '|' + r['away_team']).encode()).hexdigest()[:6]
        if rid in seen:
            continue
        seen.add(rid)
        recs.append({'i': rid, 'l': label, 'y': y, 'm': mo, 'dd': dd, 't': 'other', 's': rank.get(comp, 3 if comp in major else 2),
                     'src': src, 'srcn': srcn, 'ds': 'public domain' if women else 'public domain, CC0', 'd': d, 'lo': pt[0], 'la': pt[1],
                     'mc': pt[2], 'ap': 1, 'loc': r['city'], 'g': ['sport']})
    recs.sort(key=lambda e: (e['y'], e['m'], e['dd'], e['i']))
    doc = {'source': ("womens-international-results (https://github.com/martj42/womens-international-results), the "
                      'Unlicense (public domain): results.csv, as tools/open_football.py --women reads it') if women
           else ('international_results (https://github.com/martj42/international_results), CC0 1.0: '
                 'results.csv and shootouts.csv, as tools/open_football.py reads them'), 'events': recs}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'records;', sum(miss.values()), 'matches left out for want of a point, in', len(miss), 'towns')
    if '--report' in sys.argv:
        print(miss.most_common(60))


if __name__ == '__main__':
    main()
