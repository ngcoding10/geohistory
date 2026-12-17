#!/usr/bin/env python3
"""Records from four open datasets, each fetched with tools/context/fetch_pages.py into DIR:

    python3 -I tools/open_data.py DIR tools/curated/added --data data [--report]

  usgs_a.raw, usgs_b.raw   USGS earthquake catalog (U.S. Geological Survey, public domain), magnitude 6.5 and
                           over from 1900: https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&…
                           -> open_quakes.json ('tpq…'): magnitude 7 and over, and 6.5 and over on land
  gcat_launch.raw, gcat_sites.raw   GCAT, J. McDowell's General Catalog of Artificial Space Objects (CC BY 4.0):
                           https://planet4589.org/space/gcat/tsv/launch/launch.tsv and …/tables/sites.tsv
                           -> open_launches.json ('tpl…'): every orbital launch attempt, at its launch site
  nobel_a/b/c.raw          the Nobel Prize API (CC0): https://api.nobelprize.org/2.1/laureates
                           -> open_nobel.json ('tpn…'): each prize of a laureate, at the town of the laureate's
                           affiliation at the time (a prize with no affiliation is left out)
  nuke.raw                 nuclear explosions 1945-1998 as SIPRI lists them, from the CC0 repository
                           rfordatascience/tidytuesday (data/2019/2019-08-20/nuclear_explosions.csv)
                           -> open_nuclear.json ('tpx…'): every test (the two bombs dropped on Japan are left out)

A record says only what its row gives. One is left out where our events already have the same thing: an event of
the same day (a day either side for the earthquakes, whose times are UTC) within about 300 km that is an
earthquake / names the flight / is a nuclear test. The modern country is the one of data/base/modern.json at the
point (none at sea). Records carry 'ds', the dataset's licence, for the panel's source line.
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import point_in_polys, polys_of          # noqa: E402

MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


class Modern:
    def __init__(self, data):
        self.rows = [(f['properties']['bb'], f['properties']['iso'], polys_of(f['geometry']))
                     for f in json.load(open(os.path.join(data, 'base', 'modern.json'), encoding='utf-8'))['features']]

    def iso(self, lo, la):
        for bb, iso, polys in self.rows:
            if bb[0] <= lo <= bb[2] and bb[1] <= la <= bb[3] and point_in_polys(lo, la, polys):
                return iso
        return None

    def near(self, lo, la):
        """The country at the point, or the one within about 30 km of it (a town on the coast falls in the sea of
        the simplified map)."""
        got = self.iso(lo, la)
        for r in (0.1, 0.2, 0.3):
            if got:
                break
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                got = self.iso(lo + dx * r, la + dy * r)
                if got:
                    break
        return got


def ours(data):
    """Our events with a day and a point, by date: [(lon, lat, words of the name and description, type)]."""
    by = collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if e['y'] < 1900 or e['i'][:3] in ('tpq', 'tpl', 'tpn', 'tpx') or e.get('lo') is None or not e.get('m'):
                continue
            by[(e['y'], e['m'], e.get('dd') or 0)].append((e['lo'], e['la'], (e['l'] + ' ' + (e.get('d') or '')).lower(),
                                                           e['t']))
    return by


def near(a, lo, la, deg=3.0):
    return abs(a[0] - lo) <= deg and abs(a[1] - la) <= deg


def date_text(y, m, d):
    return f'{d} {calendar.month_name[m]} {y}'


def write(out, name, source, recs):
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    with open(os.path.join(out, name), 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'source': source, 'events': recs}, ensure_ascii=False, indent=1) + '\n')


def quakes(src, modern, have):
    recs, dup, seen = [], 0, set()
    for part in ('usgs_a', 'usgs_b'):
        url = json.load(open(os.path.join(src, part + '.meta.json'), encoding='utf-8'))['url']
        for r in csv.DictReader(open(os.path.join(src, part + '.raw'), encoding='utf-8', newline='')):
            if r['type'] != 'earthquake' or not r['mag'] or r['id'] in seen:
                continue
            seen.add(r['id'])
            mag = float(r['mag'])
            lo, la = round(float(r['longitude']), 3), round(float(r['latitude']), 3)
            y, m, d = int(r['time'][:4]), int(r['time'][5:7]), int(r['time'][8:10])
            mc = modern.iso(lo, la)
            if mag < 7.0 and not mc:
                continue
            day = datetime.date(y, m, d)
            if any(near(a, lo, la) and (a[3] == 'disaster' or 'earthquake' in a[2])
                   for k in (-1, 0, 1) for a in have.get(((day + datetime.timedelta(k)).year,
                                                          (day + datetime.timedelta(k)).month,
                                                          (day + datetime.timedelta(k)).day), ())):
                dup += 1
                continue
            place = ' '.join((r['place'] or '').split())
            mt = f'{mag:.1f}'
            label = f'Earthquake of magnitude {mt}' + (f': {place}' if place else '')
            depth = f', {round(float(r["depth"]))} km deep' if r['depth'] not in ('', None) else ''
            desc = (f'An earthquake of magnitude {mt}{depth}, on {date_text(y, m, d)} (UTC)'
                    + (f'. The catalog gives its place as: {place}.' if place else '.'))
            e = {'i': 'tpq' + r['id'][:24], 'l': label, 'y': y, 'm': m, 'dd': d, 't': 'disaster',
                 's': 2 if mag < 7 else 3 if mag < 7.5 else 5 if mag < 8 else 8 if mag < 8.5 else 12,
                 'src': url, 'srcn': 'USGS Earthquake Catalog', 'ds': 'U.S. Geological Survey, public domain',
                 'd': desc, 'lo': lo, 'la': la}
            if mc:
                e['mc'] = mc
            recs.append(e)
    return recs, dup


def tsv(path):
    rows = [ln.rstrip('\n').split('\t') for ln in open(path, encoding='utf-8')]
    head = [h.strip().lstrip('#') for h in rows[0]]
    return [dict(zip(head, [c.strip() for c in r])) for r in rows[1:] if not r[0].startswith('#')]


def launches(src, modern, have):
    sites = {r['Site']: r for r in tsv(os.path.join(src, 'gcat_sites.raw'))}
    url = json.load(open(os.path.join(src, 'gcat_launch.meta.json'), encoding='utf-8'))['url']
    recs, dup, nosite = [], 0, collections.Counter()
    for r in tsv(os.path.join(src, 'gcat_launch.raw')):
        if r['LaunchCode'] not in ('OS', 'OF'):
            continue
        m = re.match(r'(\d{4}) (\w{3})\s+(\d+)', r['Launch_Date'])
        st = sites.get(r['Launch_Site'])
        if not m or not st or st['Longitude'] in ('-', '') or st['Latitude'] in ('-', ''):
            nosite[r['Launch_Site']] += 1
            continue
        y, mo, d = int(m.group(1)), MONTHS.index(m.group(2)) + 1, int(m.group(3))
        lo, la = round(float(st['Longitude']), 3), round(float(st['Latitude']), 3)
        flight = re.sub(r'^-\s+', '', ' '.join(r['Flight'].split())) or None
        if flight == '-':
            flight = None
        if flight and any(near(a, lo, la) and re.sub(r'[^a-z0-9]', '', flight.lower()) in re.sub(r'[^a-z0-9]', '', a[2])
                          for a in have.get((y, mo, d), ())) and len(re.sub(r'[^a-z0-9]', '', flight.lower())) >= 5:
            dup += 1
            continue
        short = st['ShortEName'] if st['ShortEName'] not in ('-', '') else st['ShortName']
        full = (st['UName'] if st['UName'] not in ('-', '') else st['Name']).strip(' ,')
        if short and short.lower() not in full.lower():
            full += f' ({short})'
        ok = r['LaunchCode'] == 'OS'
        label = (f'Orbital launch{"" if ok else " failure"}: ' + (f'{flight} on ' if flight else '') + r['LV_Type']
                 + f' ({short})')
        desc = (f'{r["LV_Type"]} was launched from {full} on {date_text(y, mo, d)} (UTC)'
                + (f', carrying {flight}' if flight else '')
                + ('; it reached orbit.' if ok else '; the launch failed to reach orbit.'))
        e = {'i': 'tpl' + re.sub(r'[^A-Za-z0-9]', '', r['Launch_Tag']), 'l': label, 'y': y, 'm': mo, 'dd': d,
             't': 'other', 's': 2, 'src': url, 'srcn': 'GCAT, General Catalog of Artificial Space Objects '
             '(J. McDowell, planet4589.org/space/gcat)', 'ds': 'CC BY 4.0', 'd': desc, 'lo': lo, 'la': la,
             'loc': short, 'g': ['science']}
        mc = modern.near(lo, la)
        if mc:
            e['mc'] = mc
        recs.append(e)
    return recs, dup, nosite


FIELD = {'Physics': 'science', 'Chemistry': 'science', 'Physiology or Medicine': 'science',
         'Economic Sciences': 'science', 'Literature': 'books'}


def nobel(src, modern):
    recs, none = [], 0
    for part in ('nobel_a', 'nobel_b', 'nobel_c'):
        url = json.load(open(os.path.join(src, part + '.meta.json'), encoding='utf-8'))['url']
        for p in json.load(open(os.path.join(src, part + '.raw'), encoding='utf-8'))['laureates']:
            name = (p.get('knownName') or p.get('orgName') or {}).get('en')
            for z in p.get('nobelPrizes', []):
                cat = (z.get('category') or {}).get('en')
                full = (z.get('categoryFullName') or {}).get('en')
                af = next((a for a in z.get('affiliations', []) if (a.get('cityNow') or {}).get('latitude')
                           and (a.get('name') or {}).get('en')), None)
                if not name or not cat or not full or not af or z.get('prizeStatus') not in (None, 'received'):
                    none += 1
                    continue
                y = int(z['awardYear'])
                lo, la = round(float(af['cityNow']['longitude']), 3), round(float(af['cityNow']['latitude']), 3)
                city = (af.get('city') or af.get('cityNow') or {}).get('en')
                country = (af.get('country') or {}).get('en')
                where = af['name']['en'] + (f', {city}' if city else '') + (f', {country}' if country else '')
                mot = ' '.join(((z.get('motivation') or {}).get('en') or '').split()).strip('"“” ')
                share = z.get('portion')
                full = re.sub(r'^The ', '', full)
                desc = (f'{name}, at {where}, was awarded the {y} {full}'
                        + ('' if share in (None, '1') else f' (a {share} share)')
                        + (f' "{mot}".' if mot else '.'))
                e = {'i': f'tpn{y}-{p["id"]}-' + hashlib.sha1(cat.encode()).hexdigest()[:4],
                     'l': f'Nobel Prize in {cat}: {name}' if cat != 'Economic Sciences' else
                          f'Prize in Economic Sciences: {name}', 'y': y, 't': 'other', 's': 4,
                     'src': url, 'srcn': 'the Nobel Prize API (api.nobelprize.org)', 'ds': 'CC0',
                     'd': desc, 'lo': lo, 'la': la, 'ap': 1, 'g': [FIELD.get(cat, 'science')]}
                if city:
                    e['loc'] = city
                da = z.get('dateAwarded')
                if da and da[:4] == str(y):
                    e['m'], e['dd'] = int(da[5:7]), int(da[8:10])
                mc = modern.near(lo, la)
                if mc:
                    e['mc'] = mc
                recs.append(e)
    return recs, none


WHO = {'USA': 'The United States', 'USSR': 'The Soviet Union', 'FRANCE': 'France', 'UK': 'The United Kingdom',
       'CHINA': 'China', 'INDIA': 'India', 'PAKIST': 'Pakistan'}
HOW = {'TOWER': 'on a tower', 'AIRDROP': 'dropped from an aircraft', 'UG': 'underground',
       'SHAFT': 'in an underground shaft', 'TUNNEL': 'in an underground tunnel',
       'GALLERY': 'in an underground tunnel', 'ATMOSPH': 'in the atmosphere', 'BALLOON': 'from a balloon',
       'ROCKET': 'on a rocket', 'BARGE': 'on a barge', 'SURFACE': 'on the surface', 'UW': 'underwater'}
WHY = {'PNE': 'a peaceful nuclear explosion', 'WR': 'part of a weapons development programme',
       'WE': 'a test of the effects of a nuclear explosion'}


def nuclear(src, modern, have):
    url = json.load(open(os.path.join(src, 'nuke.meta.json'), encoding='utf-8'))['url']
    recs, dup, seen = [], 0, set()
    for r in csv.DictReader(open(os.path.join(src, 'nuke.raw'), encoding='utf-8', newline='')):
        if r['purpose'] == 'COMBAT' or r['country'] not in WHO or len(r['date_long']) != 8:
            continue
        y, m, d = int(r['date_long'][:4]), int(r['date_long'][4:6]), int(r['date_long'][6:])
        try:
            datetime.date(y, m, d)
            lo, la = round(float(r['longitude']), 3), round(float(r['latitude']), 3)
        except ValueError:
            continue
        if any(near(a, lo, la) and re.search(r'nuclear|atomic|hydrogen bomb|thermonuclear', a[2])
               for a in have.get((y, m, d), ())):
            dup += 1
            continue
        name = r['name'].strip()
        name = name.title() if name and name != 'NA' and re.search(r'[A-Z]{3}', name) else None
        region = r['region'].strip()
        region = region.title() if re.fullmatch(r'[A-Z]{5,}', region) else None
        lower, upper = r['yield_lower'], r['yield_upper']
        try:
            a, b = float(lower), float(upper)
            yt = (f'about {b:g} kilotons of TNT' if a == b else f'{a:g} to {b:g} kilotons of TNT') if b > 0 else None
        except ValueError:
            b, yt = 0, None
        who = WHO[r['country']]
        label = 'Nuclear test' + (f' "{name}"' if name else '') + f' ({who.replace("The ", "")})'
        desc = (f'{who} exploded a nuclear device' + (f', "{name}",' if name else '')
                + (f' at {region}' if region else '') + f' on {date_text(y, m, d)}'
                + (f', {HOW[r["type"]]}' if r['type'] in HOW else '') + '.'
                + (f' Yield: {yt}.' if yt else '')
                + (f' It was {WHY[r["purpose"]]}.' if r['purpose'] in WHY else ''))
        rid = 'tpx' + r['id_no']
        while rid in seen:          # the list gives two explosions one number now and then
            rid += 'b'
        seen.add(rid)
        e = {'i': rid, 'l': label, 'y': y, 'm': m, 'dd': d, 't': 'other',
             's': 2 if b < 1000 else 5, 'src': url,
             'srcn': 'Nuclear explosions 1945–1998, as SIPRI lists them (rfordatascience/tidytuesday)',
             'ds': 'CC0 repository', 'd': desc, 'lo': lo, 'la': la, 'g': ['science']}
        if region:
            e['loc'] = region
        mc = modern.iso(lo, la)
        if mc:
            e['mc'] = mc
        recs.append(e)
    return recs, dup


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern, have = Modern(data), ours(data)
    today = datetime.date.today()
    q, qd = quakes(src, modern, have)
    la_, ld, nosite = launches(src, modern, have)
    n, nn = nobel(src, modern)
    x, xd = nuclear(src, modern, have)
    for name, source, recs in (
            ('open_quakes.json', 'USGS Earthquake Catalog (U.S. Geological Survey, public domain), as '
                                 'tools/open_data.py reads it', q),
            ('open_launches.json', 'GCAT (J. McDowell, planet4589.org/space/gcat), CC BY 4.0, as tools/open_data.py '
                                   'reads it', la_),
            ('open_nobel.json', 'the Nobel Prize API (api.nobelprize.org), CC0, as tools/open_data.py reads it', n),
            ('open_nuclear.json', 'Nuclear explosions 1945–1998 as SIPRI lists them, from the CC0 repository '
                                  'rfordatascience/tidytuesday, as tools/open_data.py reads it', x)):
        recs[:] = [e for e in recs if (e['y'], e.get('m') or 1, e.get('dd') or 1) <= (today.year, today.month, today.day)]
        ids = collections.Counter(e['i'] for e in recs)
        assert max(ids.values()) == 1, [i for i, k in ids.items() if k > 1][:5]
        write(out, name, source, recs)
    print(f'{len(q)} earthquakes ({qd} already ours); {len(la_)} launches ({ld} already ours, '
          f'{sum(nosite.values())} with no site point); {len(n)} Nobel prizes ({nn} with no affiliation); '
          f'{len(x)} nuclear tests ({xd} already ours)')
    if '--report' in sys.argv:
        print(nosite.most_common(10))


if __name__ == '__main__':
    main()
