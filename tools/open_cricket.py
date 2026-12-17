#!/usr/bin/env python3
"""International cricket matches from Cricsheet, fetched with tools/context/fetch_pages.py into DIR as
tests_zip.raw, odis_zip.raw and t20s_zip.raw (https://cricsheet.org/downloads/tests_json.zip, …/odis_json.zip
and …/t20s_json.zip):

    python3 -I tools/open_cricket.py DIR tools/curated/added/open_cricket.json --data data [--report]

"Most of the data is covered by the Open Data Commons Attribution License" (https://cricsheet.org/licensing/; the
JSON match files are under it). Each record names Cricsheet and the licence.

A record ('tp8…') is one Test or one-day international: the two sides, the ground and town, the day or days, the
result as the file gives it (winner and margin, draw, tie or no result) and the player of the match. The point is
the town's: the file's city looked up in the countries of the two sides (tools/open_more.py Towns), or, for a
match on neutral ground, the point that other matches at the same ground or in the same city gave (where they
all agree), or a town of that name that our lists have in one country only. Where the file has no city, a town
named in the ground's name is taken ('Adelaide Oval'). A match whose town is not found is left out.

Twenty20 internationals are many (about a thousand a year lately), so they are told by series: one record
('tp8t…') for the matches of one series or tournament played in one town, with the days, the grounds, each
side's wins as counted from the files, and the final where the files mark one.
"""
import collections
import hashlib
import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern, date_text    # noqa: E402
from open_more import Towns, key           # noqa: E402

TEAM = {'Ireland': ['IE', 'GB'], 'Hong Kong': ['HK', 'CN'], 'Jersey': ['JE', 'GB'], 'Guernsey': ['GG', 'GB'],
        'Isle of Man': ['IM', 'GB'], 'Gibraltar': ['GI'], 'Swaziland': ['SZ'], 'St Helena': ['SH'],
        'West Indies': ['JM', 'BB', 'TT', 'GY', 'AG', 'LC', 'GD', 'KN', 'DM', 'VC']}
TOWN = {'Mirpur': 'Dhaka', 'Chattogram': 'Chittagong', 'Bangalore': 'Bengaluru', 'Gqeberha': 'Port Elizabeth', 'Kigali City': 'Kigali',
        "St George's": "Saint George's", 'Dharmasala': 'Dharamsala'}
KIND = {('Test', 'male'): 'Test match', ('Test', 'female'): "women's Test match",
        ('ODI', 'male'): 'one-day international', ('ODI', 'female'): "women's one-day international",
        ('T20', 'male'): 'Twenty20 international', ('T20', 'female'): "women's Twenty20 international"}


def result(info):
    o = info.get('outcome') or {}
    a, b = info['teams']
    if o.get('winner'):
        w = o['winner']
        lost = b if w == a else a
        by = o.get('by') or {}
        how = ''
        if 'runs' in by:
            how = f' by {"an innings and " if by.get("innings") else ""}{by["runs"]} run{"" if by["runs"] == 1 else "s"}'
        elif 'wickets' in by:
            how = f' by {by["wickets"]} wicket{"" if by["wickets"] == 1 else "s"}'
        elif by.get('innings'):
            how = ' by an innings'
        if o.get('method'):
            how += f' ({o["method"]} method)'
        return f'{w} beat {lost}{how}', f'{w} beat {lost}'
    r = o.get('result')
    if r == 'draw':
        return f'{a} and {b} drew', f'{a} v {b}, drawn'
    if r == 'tie':
        return f'{a} and {b} tied', f'{a} v {b}, tied'
    if r == 'no result':
        return f'{a} v {b} ended with no result', f'{a} v {b}, no result'
    return None, None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern, towns = Modern(data), Towns(data)
    world = collections.defaultdict(set)     # a town's name -> the countries that have one
    for (name, cc) in towns.ror:
        world[name].add(cc)

    def place(city, teams):
        c = TOWN.get(city, city)
        for t in teams:
            for iso in TEAM.get(t) or [x for x in (towns.countries.get(t),) if x]:
                pt = towns.point(c, iso)
                if pt:
                    return pt
        ccs = world.get(key(c), ())
        if len(ccs) == 1:
            v = towns.ror[(key(c), next(iter(ccs)))]
            if len(v) == 1 or v[0][0] >= 2 * v[1][0]:
                return v[0][1], v[0][2]
        return None

    def home(city, teams):
        c = TOWN.get(city, city)
        for t in teams:
            for iso in TEAM.get(t) or [x for x in (towns.countries.get(t),) if x]:
                pt = towns.point(c, iso)
                if pt:
                    return pt
        return None

    def in_name(venue, teams):
        """A town of the two sides' countries named in the ground's name: (town, point)."""
        w = venue.replace(',', ' ').split()
        for n in (2, 1):
            for i in range(len(w) - n + 1):
                c = ' '.join(w[i:i + n])
                if c[0].isupper() and c not in ('Cricket', 'Stadium', 'Ground', 'Club', 'Oval', 'Park', 'University'):
                    pt = home(c, teams)
                    if pt:
                        return c, pt
        return None

    # read every match first: the grounds and cities that matches of a home side place
    games, at_venue, at_city = [], collections.defaultdict(set), collections.defaultdict(set)
    odd = 0
    for part in ('tests_zip', 'odis_zip', 't20s_zip'):
        if not os.path.exists(os.path.join(src, part + '.meta.json')):
            continue
        meta = json.load(open(os.path.join(src, part + '.meta.json'), encoding='utf-8'))
        if meta.get('status') != 200:
            continue
        z = zipfile.ZipFile(os.path.join(src, part + '.raw'))
        for name in sorted(z.namelist()):
            if not name.endswith('.json'):
                continue
            info = json.loads(z.read(name))['info']
            kind = KIND.get((info.get('match_type'), info.get('gender')))
            if not kind or len(info.get('teams') or ()) != 2 or not info.get('dates'):
                odd += 1
                continue
            city, venue = info.get('city'), info.get('venue') or ''
            pt = home(city, info['teams']) if city else None
            if not city and venue:
                got = in_name(venue, info['teams'])
                if got:
                    city, pt = got
            if pt:
                at_venue[venue].add(pt)
                at_city[city].add(pt)
            games.append((name, info, kind, city, venue, pt, meta['url']))

    recs, miss, kinds = [], collections.Counter(), collections.Counter()
    series = collections.defaultdict(list)
    for name, info, kind, city, venue, pt, url in games:
        if True:
            if not pt and len(at_venue.get(venue, ())) == 1:
                pt = next(iter(at_venue[venue]))
            if not pt and city and len(at_city.get(city, ())) == 1:
                pt = next(iter(at_city[city]))
            if not pt and city:
                pt = place(city, info['teams'])
            if not pt:
                miss[city or '(no city) ' + venue] += 1
                continue
            if not city:
                city = venue
            if info.get('match_type') == 'T20':
                ev = (info.get('event') or {}).get('name') or '\t' + ' v '.join(sorted(info['teams']))
                series[(ev, kind, city, str(info.get('season') or info['dates'][0][:4]))].append((info, venue, pt, url))
                continue
            res, short = result(info)
            if not res:
                odd += 1
                continue
            d0, d1 = info['dates'][0], info['dates'][-1]
            y, m, dd = int(d0[:4]), int(d0[5:7]), int(d0[8:10])
            when = date_text(y, m, dd) if d0 == d1 else \
                f'{date_text(y, m, dd)} to {date_text(int(d1[:4]), int(d1[5:7]), int(d1[8:10]))}'
            ground = venue if city.lower() in venue.lower() else f'{venue}, {city}' if venue else city
            ev = (info.get('event') or {}).get('name')
            text = f'{res} in a {kind} at {ground}, played {"on" if d0 == d1 else "from"} {when}'
            if ev:
                text += f' ({ev})'
            text += '.'
            pom = info.get('player_of_match') or []
            if pom:
                text += f' Player of the match: {" and ".join(pom)}.'
            text += ' From Cricsheet\'s match file.'
            a, b = info['teams']
            e = {'i': 'tp8' + os.path.basename(name)[:-5], 'y': y, 'm': m, 'dd': dd, 't': 'other',
                 'l': f'Cricket: {short} ({kind.replace(" match", "")}, {city})',
                 's': 1, 'src': url, 'srcn': 'Cricsheet',
                 'ds': 'Open Data Commons Attribution License 1.0', 'd': text, 'lo': round(pt[0], 3),
                 'la': round(pt[1], 3), 'ap': 1, 'loc': city, 'g': ['sport']}
            mc = modern.near(pt[0], pt[1])
            if mc:
                e['mc'] = mc
            kinds[kind] += 1
            recs.append(e)
    for (ev, kind, city, season), ms in series.items():
        ms.sort(key=lambda x: x[0]['dates'][0])
        d0, d1 = ms[0][0]['dates'][0], ms[-1][0]['dates'][-1]
        y, m, dd = int(d0[:4]), int(d0[5:7]), int(d0[8:10])
        when = date_text(y, m, dd) if d0 == d1 else \
            f'{date_text(y, m, dd)} to {date_text(int(d1[:4]), int(d1[5:7]), int(d1[8:10]))}'
        grounds = []
        for _, v, _, _ in ms:
            if v and v not in grounds:
                grounds.append(v)
        where = ' and '.join(grounds[:3]) + (' and other grounds' if len(grounds) > 3 else '')
        where = where if city.lower() in where.lower() else f'{where}, {city}' if where else city
        named = not ev.startswith('\t')
        ev = ev.strip()
        wins, other = collections.Counter(), collections.Counter()
        for info, _, _, _ in ms:
            o = info.get('outcome') or {}
            if o.get('winner'):
                wins[o['winner']] += 1
            else:
                other[o.get('result') or 'no result'] += 1
        if len(ms) == 1:
            res, short = result(ms[0][0])
            if not res:
                continue
            text = f'{res} in a {kind} at {where}, played on {when}' + (f' ({ev})' if named else '') + '.'
            label = f'Cricket: {short} ({kind}, {city})'
        else:
            tally = ', '.join(f'{t} {n}' for t, n in sorted(wins.items(), key=lambda x: (-x[1], x[0])))
            extra = ''.join(f'; {n} {"tied" if k == "tie" else "drawn" if k == "draw" else "with no result"}'
                            for k, n in sorted(other.items()))
            of = f' of the {ev}' if named else f' between {ev.replace(" v ", " and ")}'
            text = (f'{len(ms)} {kind}s{of} were played at {where}, from {when}. '
                    + (f'Wins, as counted from the match files: {tally}{extra}.' if tally else f'{extra[2:].capitalize()}.'))
            fin = [i for i, _, _, _ in ms if str((i.get('event') or {}).get('stage') or '').lower() == 'final']
            if len(fin) == 1:
                fr, _ = result(fin[0])
                fd = fin[0]['dates'][0]
                if fr:
                    text += f' In the final on {date_text(int(fd[:4]), int(fd[5:7]), int(fd[8:10]))}, {fr}.'
            label = (f'Cricket: {ev} at {city} ({len(ms)} {kind}s)' if named
                     else f'Cricket: {ev}, {len(ms)} {kind}s at {city}')
        text += " From Cricsheet's match files."
        pt = ms[0][2]
        e = {'i': 'tp8t' + hashlib.sha1('|'.join((ev, kind, city, season, str(named))).encode()).hexdigest()[:10], 'y': y, 'm': m,
             'dd': dd, 't': 'other', 'l': label, 's': 1, 'src': ms[0][3], 'srcn': 'Cricsheet',
             'ds': 'Open Data Commons Attribution License 1.0', 'd': text, 'lo': round(pt[0], 3), 'la': round(pt[1], 3),
             'ap': 1, 'loc': city, 'g': ['sport']}
        mc = modern.near(pt[0], pt[1])
        if mc:
            e['mc'] = mc
        kinds[kind + ' series'] += 1
        recs.append(e)
    recs.sort(key=lambda e: (e['y'], e['m'], e['dd'], e['i']))
    doc = {'source': 'Cricsheet match files, https://cricsheet.org/downloads/ (Open Data Commons Attribution '
                     'License 1.0), as tools/open_cricket.py reads them', 'events': recs}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'matches;', sum(miss.values()), 'left out for a town not found;', odd, 'not read;', dict(kinds))
    if '--report' in sys.argv:
        print('not found:', miss.most_common(60))
        ids = collections.Counter(e['i'] for e in recs)
        print('duplicate ids', [i for i, k in ids.items() if k > 1])
        print(collections.Counter(e.get('mc') for e in recs).most_common(25))


if __name__ == '__main__':
    main()
