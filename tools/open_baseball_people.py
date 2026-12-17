#!/usr/bin/env python3
"""Births and deaths of baseball's best-known people, and the Hall of Fame's yearly elections, from the Lahman
Baseball Database (copyright SABR, via donation from Sean Lahman; Creative Commons Attribution-ShareAlike 3.0
Unported), as the R package 'Lahman' 14.0 carries its tables. Fetched with tools/context/fetch_pages.py into DIR
from https://raw.githubusercontent.com/cdalzell/Lahman/master/data/ : People.RData (l_people.raw),
HallOfFame.RData (l_hof.raw), AllstarFull.RData (l_allstar.raw), AwardsPlayers.RData (l_awards.raw).

    python3 -I tools/open_baseball_people.py DIR tools/curated/added/open_baseball_people.json --data data --lib PYLIB

Who is taken: everyone the Hall of Fame table marks as inducted, the winners of a Most Valuable Player award, a
Cy Young Award or a Triple Crown, and players named to the American or National League's All-Star side in five
or more seasons (the Negro leagues' rows, which have their own licence, are not counted). A birth
('tpbb…') or death ('tpbd…') needs the day and a town we can place (tools/curated/places_us.json with the state;
places_ne.json elsewhere), and is left out where our events already have that person's birth or death in the
year. A year's elections to the Hall of Fame are one record ('tpbh…') at Cooperstown, New York (its point from
tools/curated/places_ror.json).
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern, date_text      # noqa: E402
from open_more import Towns, key, STATES     # noqa: E402
from open_baseball import val, BASE, SRCN, DS, CITY   # noqa: E402

COUNTRY = {'USA': 'US', 'CAN': 'CA', 'D.R.': 'DO', 'P.R.': 'PR', 'Venezuela': 'VE', 'Cuba': 'CU', 'Mexico': 'MX',
           'Japan': 'JP', 'Panama': 'PA', 'Colombia': 'CO', 'Nicaragua': 'NI', 'Curacao': 'CW', 'South Korea': 'KR',
           'Australia': 'AU', 'United Kingdom': 'GB', 'Germany': 'DE', 'Ireland': 'IE', 'Netherlands': 'NL',
           'Taiwan': 'TW', 'Jamaica': 'JM', 'Aruba': 'AW', 'Bahamas': 'BS', 'Italy': 'IT', 'France': 'FR'}
NAME = {'USA': None, 'CAN': 'Canada', 'D.R.': 'the Dominican Republic', 'P.R.': 'Puerto Rico',
        'Curacao': 'Curaçao', 'United Kingdom': 'the United Kingdom', 'Netherlands': 'the Netherlands',
        'Bahamas': 'the Bahamas'}
PRIZE = {'Most Valuable Player': 'a Most Valuable Player award', 'Cy Young Award': 'a Cy Young Award',
         'Triple Crown': 'a batting Triple Crown', 'Pitching Triple Crown': 'a pitching Triple Crown'}
ROLE = {'Player': 'player', 'Manager': 'manager', 'Pioneer/Executive': 'pioneer or executive', 'Umpire': 'umpire'}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    sys.path.insert(0, sys.argv[sys.argv.index('--lib') + 1])
    import rdata

    def table(name):
        df = list(rdata.conversion.convert(rdata.parser.parse_file(os.path.join(src, name + '.raw'))).values())[0]
        return [{str(k): val(v) for k, v in row.items()} for row in df.to_dict('records')]

    modern, towns = Modern(data), Towns(data)
    us = collections.defaultdict(list)
    here = os.path.dirname(os.path.abspath(__file__))
    for city, st, lo, la, pop in json.load(open(os.path.join(here, 'curated', 'places_us.json'),
                                                encoding='utf-8'))['places']:
        us[(re.sub(r'^saint ', 'st ', key(city)), st)].append((pop or 0, lo, la))
    for v in us.values():
        v.sort(reverse=True)
    have = collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if re.match(r'-?\d+_-?\d+\.json$', f):
            for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
                if e['t'] in ('birth', 'death') and e['y'] >= 1800 and not e['i'].startswith('tpb'):
                    have[(e['t'], e['y'])].append(key(e['l']))

    hof, why = {}, collections.defaultdict(list)
    for h in table('l_hof'):
        if h['inducted'] == 'Y':
            hof[h['playerID']] = (int(h['yearID']), ROLE.get(h['category'], 'figure'))
    for a in table('l_awards'):
        if a['awardID'] in PRIZE and PRIZE[a['awardID']] not in why[a['playerID']]:
            why[a['playerID']].append(PRIZE[a['awardID']])
    stars = collections.defaultdict(set)
    for a in table('l_allstar'):
        if a['lgID'] not in ('AL', 'NL'):       # the Negro leagues' rows have their own licence
            continue
        stars[a['playerID']].add(int(a['yearID']))

    def place(city, st, country):
        if not city or not country:
            return None
        if country == 'USA':
            k = re.sub(r'^saint ', 'st ', key(city))
            k, st2 = CITY.get(k, (k, st)) if st == 'NY' or k == 'st petersburg' else (k, st)
            v = us.get((k, st2))
            return (f'{city}, {STATES.get(st, st)}', v[0][1], v[0][2]) if v else None
        iso = COUNTRY.get(country)
        pt = towns.point(city, iso) if iso else None
        return (f'{city}, {NAME.get(country, country)}', pt[0], pt[1]) if pt else None

    recs, people, miss, dup = [], {}, collections.Counter(), 0
    url = BASE + 'People.RData'
    for p in table('l_people'):
        pid = p['playerID']
        n = len(stars.get(pid, ()))
        if pid not in hof and not why.get(pid) and n < 5:
            continue
        name = ' '.join(f'{p["nameFirst"] or ""} {p["nameLast"] or ""}'.split())
        people[pid] = name
        if pid in hof:
            what = f'a baseball {hof[pid][1]} elected to the Hall of Fame in {hof[pid][0]}'
        else:
            bits = list(why.get(pid, []))
            if n >= 5:
                bits.append(f'an All-Star in {n} seasons')
            what = 'a baseball player, ' + ('winner of ' if why.get(pid) else '') + ' and '.join(bits)
        years = ''
        if p.get('debut') and p.get('finalGame'):
            y1, y2 = str(p['debut'])[:4], str(p['finalGame'])[:4]
            if y1.isdigit() and y2.isdigit():
                years = f' He played in the major leagues from {y1} to {y2}.' if y1 != y2 else \
                    f' He played in the major leagues in {y1}.'
        for kind, verb, pre in (('birth', 'was born', 'tpbb'), ('death', 'died', 'tpbd')):
            y, m, dd = (p.get(kind + x) for x in ('Year', 'Month', 'Day'))
            if not (y and m and dd):
                continue
            y, m, dd = int(y), int(m), int(dd)
            got = place(p.get(kind + 'City'), p.get(kind + 'State'), p.get(kind + 'Country'))
            if not got:
                miss[f'{p.get(kind + "City")}, {p.get(kind + "State") or p.get(kind + "Country")}'] += 1
                continue
            k = key(name)
            if any(k in t for t in have.get((kind, y), ())):
                dup += 1
                continue
            where, lo, la = got
            e = {'i': pre + pid, 'l': f'{"Birth" if kind == "birth" else "Death"} of {name}', 'y': y, 'm': m, 'dd': dd,
                 't': kind, 's': 2 if pid in hof else 1, 'src': url, 'srcn': SRCN, 'ds': DS,
                 'd': f'{name}, {what}, {verb} in {where} on {date_text(y, m, dd)}.{years}',
                 'lo': round(lo, 3), 'la': round(la, 3), 'ap': 1, 'loc': where.split(',')[0], 'g': ['sport']}
            mc = modern.near(lo, la)
            if mc:
                e['mc'] = mc
            recs.append(e)

    byyear = collections.defaultdict(list)
    for pid, (y, role) in hof.items():
        if pid in people:
            byyear[y].append(people[pid])
    v = [(0, lo, la) for name, cc, lo, la, n in json.load(open(os.path.join(here, 'curated', 'places_ror.json'),
                                                              encoding='utf-8'))['places']
         if name == 'Cooperstown' and cc == 'US']
    for y, names in sorted(byyear.items()):
        if not v:
            break
        names.sort(key=lambda n: n.split()[-1])
        text = names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]
        recs.append({'i': f'tpbh{y}', 'l': f'Baseball Hall of Fame: class of {y}', 'y': y, 't': 'other', 's': 1,
                     'src': BASE + 'HallOfFame.RData', 'srcn': SRCN, 'ds': DS,
                     'd': f'Elected to the National Baseball Hall of Fame in {y}, by the database\'s table: {text}. '
                          f'The Hall of Fame is in Cooperstown, New York.',
                     'lo': round(v[0][1], 3), 'la': round(v[0][2], 3), 'ap': 1, 'loc': 'Cooperstown', 'g': ['sport'],
                     'mc': 'US'})
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'source': 'Lahman Baseball Database (SABR; CC BY-SA 3.0), ' + BASE +
                             ', as tools/open_baseball_people.py reads it', 'events': recs}, ensure_ascii=False, indent=1) + '\n')
    c = collections.Counter(e['i'][:4] for e in recs)
    print(len(people), 'people;', dict(c), ';', dup, 'already ours;', sum(miss.values()), 'with no town:',
          miss.most_common(12))
    print(sorted(collections.Counter(e['y'] // 20 * 20 for e in recs).items()))


if __name__ == '__main__':
    main()
