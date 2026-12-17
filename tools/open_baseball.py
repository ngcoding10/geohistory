#!/usr/bin/env python3
"""Baseball seasons and championship series from the Lahman Baseball Database (copyright SABR, via donation from
Sean Lahman; Creative Commons Attribution-ShareAlike 3.0 Unported), as the R package 'Lahman' 14.0 carries its
tables. Fetched with tools/context/fetch_pages.py into DIR from
https://raw.githubusercontent.com/cdalzell/Lahman/master/data/ : Teams.RData (l_teams.raw), Parks.RData
(l_parks.raw), HomeGames.RData (l_home.raw), SeriesPost.RData (l_post.raw).

    python3 -I tools/open_baseball.py DIR tools/curated/added/open_baseball.json --data data --lib PYLIB [--report]

PYLIB is a folder with the 'rdata' package (pip install --target PYLIB rdata), which reads the R files.

Records ('tpb…'), each saying only what the rows give:
  - a club's season in the National Association, National League, American Association, Union Association,
    Players' League, Federal League and American League (1871-2025): wins, losses, place, the park of most home
    games with its dates and attendance, at the park's town. Year only. (The Negro leagues' tables, which the
    database has under a separate licence from Seamheads, are not used.)
  - a World Series or League Championship Series: winner, loser and games, at the winner's town. Year only.
    Left out where our events already have a World Series of the year at that town.
Towns come from tools/curated/places_us.json (with the state) and, outside the United States, places_ne.json.
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern, date_text      # noqa: E402
from open_more import Towns, key, STATES     # noqa: E402

BASE = 'https://raw.githubusercontent.com/cdalzell/Lahman/master/data/'
SRCN = 'Lahman Baseball Database (SABR), R package Lahman 14.0'
DS = 'CC BY-SA 3.0'
LEAGUE = {'NA': 'National Association', 'NL': 'National League', 'AL': 'American League',
          'AA': 'American Association', 'UA': 'Union Association', 'PL': "Players' League", 'FL': 'Federal League'}
ORD = {1: 'first', 2: 'second', 3: 'third', 4: 'fourth', 5: 'fifth', 6: 'sixth', 7: 'seventh', 8: 'eighth',
       9: 'ninth', 10: 'tenth', 11: 'eleventh', 12: 'twelfth', 13: 'thirteenth'}
ROUND = {'WS': 'World Series', 'ALCS': 'American League Championship Series',
         'NLCS': 'National League Championship Series'}
COUNTRY = {'CA': 'CA', 'MX': 'MX', 'UK': 'GB', 'PR': 'PR', 'AU': 'AU', 'JP': 'JP', 'South Korea': 'KR'}
CITY = {'new york': ('new york city', 'NY'), 'brooklyn': ('new york city', 'NY'), 'bronx': ('new york city', 'NY'),
        'queens': ('new york city', 'NY'), 'st petersburg': ('st petersburg', 'FL')}


def val(x):
    """A cell's value, or None for R's missing value."""
    try:
        if x is None or x != x:
            return None
    except (TypeError, ValueError):
        pass
    s = str(x)
    return None if s in ('<NA>', 'nan', 'NaT', 'None', '') else x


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
    parks = {p['park.key']: p for p in table('l_parks')}

    def point(park):
        p = parks.get(park)
        if not p or not p.get('city'):
            return None
        city, st, country = p['city'], p.get('state'), p.get('country') or 'US'
        k = re.sub(r'^saint ', 'st ', key(city))
        if country == 'US':
            k2, st2 = CITY.get(k, (k, st))
            v = us.get((k2, st2))
            return (city, STATES.get(st, st), v[0][1], v[0][2]) if v else None
        pt = towns.point(city, COUNTRY.get(country, country))
        return (city, {'CA': 'Canada', 'MX': 'Mexico', 'UK': 'England', 'PR': 'Puerto Rico', 'AU': 'Australia',
                       'JP': 'Japan'}.get(country, country), pt[0], pt[1]) if pt else None

    home = collections.defaultdict(list)
    for h in table('l_home'):
        home[(int(h['year.key']), h['team.key'])].append(h)
    teams, miss = {}, collections.Counter()
    recs = []
    for t in table('l_teams'):
        lg = LEAGUE.get(t['lgID'])
        if not lg or t['W'] is None or t['L'] is None:
            continue
        y, tid, name = int(t['yearID']), t['teamID'], ' '.join(str(t['name']).split())
        hs = sorted(home.get((y, tid), []), key=lambda h: -(h['games'] or 0))
        got = point(hs[0]['park.key']) if hs else None
        if not got:
            miss[name] += 1
            continue
        town, state, lo, la = got
        teams[(y, tid)] = (name, town, state, lo, la)
        w, l = int(t['W']), int(t['L'])
        text = f'The {name} in the {y} season of the {lg}: {w} wins and {l} losses'
        rank = t.get('Rank')
        if rank is not None and int(rank) in ORD:
            text += f', {ORD[int(rank)]} place' + (f' in the {"East" if t["divID"] == "E" else "West" if t["divID"] == "W" else "Central"} division' if t.get('divID') in ('E', 'W', 'C') else '')
        text += '.'
        h = hs[0]
        park = parks[h['park.key']]['park.name']
        a, b = str(h['span.first'])[:10], str(h['span.last'])[:10]
        text += f' The database gives {int(h["games"])} home games at the park it lists as {park}, in {town}, {state}'
        if re.match(r'\d{4}-\d\d-\d\d$', a) and re.match(r'\d{4}-\d\d-\d\d$', b):
            text += f', from {date_text(int(a[:4]), int(a[5:7]), int(a[8:]))} to {date_text(int(b[:4]), int(b[5:7]), int(b[8:]))}'
        att = h.get('attendance')
        if att and int(att) > 0:
            text += f', with {int(att):,} people attending in all'
        text += '.'
        won = [x for x, c in (('the division', 'DivWin'), ('the league pennant', 'LgWin'), ('the World Series', 'WSWin'))
               if t.get(c) == 'Y']
        if won:
            text += ' The club won ' + (won[0] if len(won) == 1 else ', '.join(won[:-1]) + ' and ' + won[-1]) + '.'
        e = {'i': f'tpb{tid}{y}', 'y': y, 't': 'other', 'l': f'Baseball: {name}, {y} season ({w}–{l})',
             's': 2 if t.get('LgWin') == 'Y' else 1, 'src': BASE + 'Teams.RData', 'srcn': SRCN, 'ds': DS, 'd': text,
             'lo': round(lo, 3), 'la': round(la, 3), 'ap': 1, 'loc': town, 'g': ['sport']}
        mc = modern.near(lo, la)
        if mc:
            e['mc'] = mc
        recs.append(e)
    # our World Series events, by year: points
    ours = collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if re.match(r'-?\d+_-?\d+\.json$', f):
            for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
                if e['y'] >= 1880 and e.get('lo') is not None and 'world series' in e['l'].lower() and e['i'][:3] != 'tpb':
                    ours[e['y']].append((e['lo'], e['la']))
    dup = 0
    for s in table('l_post'):
        rd = ROUND.get(s['round'])
        y = int(s['yearID'])
        win, lose = teams.get((y, s['teamIDwinner'])), teams.get((y, s['teamIDloser']))
        if not rd or not win or not lose:
            continue
        name, town, state, lo, la = win
        if s['round'] == 'WS' and any(abs(o[0] - lo) < 0.5 and abs(o[1] - la) < 0.5 for o in ours.get(y, ())):
            dup += 1
            continue
        w, l, ties = int(s['wins']), int(s['losses']), int(s['ties'] or 0)
        text = (f'The {y} {rd}: the {name} beat the {lose[0]}, {w} games to {l}'
                + (f' with {ties} tied' if ties else '') + f'. The record is placed at the winners\' town, {town}, {state}.')
        e = {'i': f'tpb{s["round"]}{y}', 'y': y, 't': 'other', 'l': f'Baseball: {name} win the {y} {rd}',
             's': 3 if s['round'] == 'WS' else 2, 'src': BASE + 'SeriesPost.RData', 'srcn': SRCN, 'ds': DS, 'd': text,
             'lo': round(lo, 3), 'la': round(la, 3), 'ap': 1, 'loc': town, 'g': ['sport']}
        mc = modern.near(lo, la)
        if mc:
            e['mc'] = mc
        recs.append(e)
    recs.sort(key=lambda e: (e['y'], e['i']))
    doc = {'source': SRCN + ', ' + BASE + ' (Creative Commons Attribution-ShareAlike 3.0 Unported), as '
                     'tools/open_baseball.py reads it', 'events': recs}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    n = sum(1 for e in recs if 'season (' in e['l'])
    print(n, 'seasons,', len(recs) - n, 'series;', dup, 'World Series already ours;', sum(miss.values()),
          'seasons without a point:', dict(miss))
    if '--report' in sys.argv:
        ids = collections.Counter(e['i'] for e in recs)
        print('duplicate ids', [k for k, v in ids.items() if v > 1][:5])
        print(collections.Counter(e['loc'] for e in recs).most_common(60))


if __name__ == '__main__':
    main()
