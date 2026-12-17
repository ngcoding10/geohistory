#!/usr/bin/env python3
"""Club football seasons from the public-domain football.csv season files (https://footballcsv.github.io/) and
the openfootball club list, fetched with tools/context/fetch_pages.py into DIR:

    python3 -I tools/open_clubs.py DIR tools/curated/added/open_clubs.json --data data [--report]

  CODE_YEAR.raw     https://raw.githubusercontent.com/footballcsv/REPO/master/1990s/1992-93/CODE.csv, the results of
                    one division's season ("Round,Date,Team 1,FT,Team 2"); CODE_YEAR is e.g. eng.1_1992. REPO and
                    the division's name are in LEAGUE below, as the repositories' README files give them.
  clubs_XX.raw      https://raw.githubusercontent.com/openfootball/clubs/master/europe/…/XX.clubs.txt: each club
                    with its names and its town ("Arsenal FC, 1886, @ Emirates Stadium, London (Highbury)").

A record ('tpj…') is one club's season in one division: matches, wins, draws, losses and goals, counted from the
file's results, dated by the club's last match in the file and placed at the town the club list gives (towns from
tools/curated/places_ne.json, our gazetteer and tools/curated/places_ror.json). Places in
the table and titles are not stated: the files do not give them, and the rules for points changed over the years.
A club the list does not have, or whose town cannot be placed inside the country, is left out and reported.
"""
import collections
import csv
import datetime
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern, date_text              # noqa: E402
from open_more import Towns, key, TATE_TOWN          # noqa: E402

RAW = 'https://raw.githubusercontent.com/'
# code: (repository, division as the README names it, country of the club list, lists of clubs)
LEAGUE = {'eng.1': ('england', 'the English Premier League', ['eng', 'wal']),
          'eng.2': ('england', 'the second division of the English league', ['eng', 'wal']),
          'eng.3': ('england', 'the third division of the English league', ['eng', 'wal']),
          'eng.4': ('england', 'the fourth division of the English league', ['eng', 'wal']),
          'de.1': ('deutschland', 'the German Bundesliga', ['de']),
          'de.2': ('deutschland', 'the German 2. Bundesliga', ['de']),
          'es.1': ('espana', 'the Spanish Primera División', ['es'])}
ISO = {'eng': ['GB'], 'wal': ['GB'], 'de': ['DE'], 'es': ['ES']}
TOWN = dict(TATE_TOWN, **{'Mönchengladbach': 'Monchengladbach', 'Frankfurt am Main': 'Frankfurt',
                          'Frankfurt/Main': 'Frankfurt', 'Freiburg im Breisgau': 'Freiburg',
                          'Palma de Mallorca': 'Palma', 'La Coruña': 'A Coruña', 'San Sebastián': 'San Sebastian',
                          'Offenbach am Main': 'Offenbach', 'Gerona': 'Girona'})
MONTHS = {m: i for i, m in enumerate(('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov',
                                      'Dec'), 1)}


def norm(name):
    return key(re.sub(r'\[[a-z]{2}\]', '', name))


def clubs(path):
    """{normalised name: (the club's name, town)}"""
    out, cur = {}, None
    for line in open(path, encoding='utf-8'):
        line = line.split('#')[0].rstrip()
        if not line.strip() or line.lstrip().startswith('='):
            continue
        if line.lstrip().startswith('|'):
            if cur:
                for a in line.split('|'):
                    if a.strip():
                        out.setdefault(norm(a), cur)
            continue
        if line[0] in ' \t' or re.match(r'\s*[ivx]+\)', line):      # an address, or a reserve side
            if re.match(r'\s*[ivx]+\)', line):
                cur = None
            continue
        parts = [p.strip() for p in line.split(',')]
        if len(parts) < 2:
            cur = None
            continue
        town = re.sub(r'\s*\(.*$', '', parts[-1].split('›')[0]).strip()
        if not town or town.startswith('@') or re.match(r'\d{4}$', town):
            cur = None
            continue
        cur = (parts[0], town)
        out.setdefault(norm(parts[0]), cur)
    return out


def day(s):
    """'Sat Aug 15 1992' or '1992-08-15' -> date"""
    s = s.strip()
    m = re.match(r'(\d{4})-(\d\d)-(\d\d)$', s)
    if m:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.match(r'(?:\w{3}\s+)?(\w{3})\s+(\d{1,2})\s+(\d{4})$', s)
    if m and m.group(1) in MONTHS:
        return datetime.date(int(m.group(3)), MONTHS[m.group(1)], int(m.group(2)))
    return None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern, towns = Modern(data), Towns(data)
    ror = collections.defaultdict(list)       # towns of tools/curated/places_ror.json, the largest first
    here = os.path.dirname(os.path.abspath(__file__))
    for name, cc, lo, la, n in json.load(open(os.path.join(here, 'curated', 'places_ror.json'),
                                              encoding='utf-8'))['places']:
        ror[(key(name), cc)].append((n, lo, la))
    for v in ror.values():
        v.sort(reverse=True)

    def place(town, iso):
        t = TOWN.get(town, town)
        pt = towns.point(t, iso)
        if not pt:
            v = ror.get((key(t), iso)) or ror.get((key(t.replace(' upon ', ' on ')), iso))
            pt = (v[0][1], v[0][2]) if v else None
        return pt

    lists = {}
    for f in os.listdir(src):
        m = re.match(r'clubs_([a-z]+)\.raw$', f)
        if m and json.load(open(os.path.join(src, f[:-4] + '.meta.json')))['status'] == 200:
            lists[m.group(1)] = clubs(os.path.join(src, f))
    recs, miss, noplace, seasons = [], collections.Counter(), collections.Counter(), 0
    for f in sorted(os.listdir(src)):
        m = re.match(r'((?:eng|de|es)\.\d)_(\d{4})\.raw$', f)
        if not m or m.group(1) not in LEAGUE:
            continue
        meta = json.load(open(os.path.join(src, f[:-4] + '.meta.json'), encoding='utf-8'))
        if meta.get('status') != 200:
            continue
        code, y0 = m.group(1), int(m.group(2))
        repo, division, cl = LEAGUE[code]
        tab = collections.defaultdict(lambda: {'p': 0, 'w': 0, 'd': 0, 'l': 0, 'gf': 0, 'ga': 0, 'last': None})
        for r in csv.DictReader(open(os.path.join(src, f), encoding='utf-8-sig', newline='')):
            r = {(k or '').strip(): (v or '').strip() for k, v in r.items()}
            sc = re.match(r'(\d+)\s*-\s*(\d+)$', r.get('FT', ''))
            dt = day(r.get('Date', ''))
            if not sc or not dt or not r.get('Team 1') or not r.get('Team 2'):
                continue
            a, b = int(sc.group(1)), int(sc.group(2))
            for team, gf, ga in ((r['Team 1'], a, b), (r['Team 2'], b, a)):
                t = tab[team]
                t['p'] += 1
                t['gf'] += gf
                t['ga'] += ga
                t['w' if gf > ga else 'd' if gf == ga else 'l'] += 1
                t['last'] = max(t['last'], dt) if t['last'] else dt
        if not tab:
            continue
        seasons += 1
        label_season = f'{y0}–{str(y0 + 1)[2:]}'
        for team, t in tab.items():
            if t['p'] < 10:
                continue
            got = next((lists[c][norm(team)] for c in cl if c in lists and norm(team) in lists[c]), None)
            if not got:
                miss[team] += 1
                continue
            name, town = got
            pt = None
            for c in cl:
                for iso in ISO[c]:
                    pt = pt or place(town, iso)
            if not pt:
                noplace[f'{name} ({town})'] += 1
                continue
            d = t['last']
            wdl = [f'{t[k]} {one if t[k] == 1 else many}' for k, one, many in
                   (('w', 'win', 'wins'), ('d', 'draw', 'draws'), ('l', 'loss', 'losses'))]
            text = (f'{team} played {t["p"]} matches in the {label_season} season of {division}: {wdl[0]}, '
                    f'{wdl[1]} and {wdl[2]}, with {t["gf"]} goals scored and {t["ga"]} conceded, as counted '
                    f'from the season\'s results file. Its last match in the file was on '
                    f'{date_text(d.year, d.month, d.day)}. The openfootball club list places the club in {town}.')
            e = {'i': f'tpj{code.replace(".", "")}{y0}' + hashlib.sha1(team.encode()).hexdigest()[:6], 'y': d.year,
                 'm': d.month, 'dd': d.day, 't': 'other',
                 'l': f'Football: {team}, {label_season} season ({", ".join(wdl)})',
                 's': 1, 'src': meta['url'], 'srcn': 'football.csv league results and the openfootball club list',
                 'ds': 'public domain', 'd': text, 'lo': round(pt[0], 3), 'la': round(pt[1], 3), 'ap': 1, 'loc': town,
                 'g': ['sport']}
            mc = modern.near(pt[0], pt[1])
            if mc:
                e['mc'] = mc
            recs.append(e)
    recs.sort(key=lambda e: (e['y'], e['m'], e['dd'], e['i']))
    doc = {'source': 'football.csv season files (' + RAW + 'footballcsv/…, public domain) and the openfootball club '
                     'list (' + RAW + 'openfootball/clubs/master/, public domain), as tools/open_clubs.py reads them',
           'events': recs}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'club seasons from', seasons, 'season files;', sum(miss.values()), 'left out for a club not on the '
          'list,', sum(noplace.values()), 'for a town without a point')
    if '--report' in sys.argv:
        print('not on the list:', miss.most_common(40))
        print('no point:', noplace.most_common(40))
        ids = collections.Counter(e['i'] for e in recs)
        print('duplicate ids', [k for k, v in ids.items() if v > 1][:5])


if __name__ == '__main__':
    main()
