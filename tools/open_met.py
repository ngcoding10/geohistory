#!/usr/bin/env python3
"""Births and deaths of artists from The Metropolitan Museum of Art's Open Access data (CC0), fetched with
tools/context/fetch_pages.py into DIR as met_objects.raw from
https://media.githubusercontent.com/media/metmuseum/openaccess/master/MetObjects.csv (the file the
repository github.com/metmuseum/openaccess keeps in Git LFS):

    python3 -I tools/open_met.py DIR tools/curated/added/open_met.json --data data [--report]

The file is a list of objects; each names its makers with a one-line biography such as
"American, Worcester, Massachusetts 1874–1941 Dublin". From the lines of that shape (nationality, a birthplace,
the two years, a death place) come a birth ('tp5b…') and a death ('tp5d…'), year only, where the place can be
found: a town with its state or country as written; else the town in the country of the nationality; else a
town that is far the largest of its name. Lines with "active", "ca.", "?" or "probably" are not lives with known
dates and are left out, and so is anyone the file never names in a maker's role (artist, designer, engraver,
publisher …). Left out too: a person we already have (our 'bQ…'/'dQ…' records by the Wikidata link
the Museum gives; any birth or death of that name within a year), and makers with fewer than MIN_WORKS objects
unless the Museum marks one of their works a highlight or gives the maker a Wikidata link.
"""
import collections
import csv
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern                    # noqa: E402
from open_more import Towns, key, STATES        # noqa: E402

MIN_WORKS = 3
URL = 'https://media.githubusercontent.com/media/metmuseum/openaccess/master/MetObjects.csv'
SRCN = 'The Metropolitan Museum of Art Open Access'
LINE = re.compile(r'(?P<nat>[^,]+?)(?: \([^)]*\))?, (?:(?:born )?(?P<bp>.+?),? )?(?P<by>\d{4})–(?P<dy>\d{4})(?:,? (?P<dp>.+))?$')
NATION = {'American': 'US', 'French': 'FR', 'British': 'GB', 'Italian': 'IT', 'German': 'DE', 'Dutch': 'NL',
          'Netherlandish': 'NL', 'Flemish': 'BE', 'Belgian': 'BE', 'Spanish': 'ES', 'Austrian': 'AT', 'Swiss': 'CH',
          'Japanese': 'JP', 'Russian': 'RU', 'Swedish': 'SE', 'Danish': 'DK', 'Norwegian': 'NO', 'Irish': 'IE',
          'Scottish': 'GB', 'English': 'GB', 'Welsh': 'GB', 'Polish': 'PL', 'Czech': 'CZ', 'Hungarian': 'HU',
          'Mexican': 'MX', 'Canadian': 'CA', 'Portuguese': 'PT', 'Chinese': 'CN', 'Finnish': 'FI', 'Greek': 'GR',
          'Australian': 'AU', 'Cuban': 'CU', 'Argentine': 'AR', 'Brazilian': 'BR', 'Bohemian': 'CZ'}
BAD = re.compile(r'\b(active|ca\.|circa|probably|possibly|before|after|baptized|buried|documented|recorded|born|died|'
                 r'founded|established|\d)\b|\?', re.I)
ROLE = {'Artist': 'artist', 'Maker': 'maker', 'Designer': 'designer', 'Engraver': 'engraver', 'Publisher': 'publisher',
        'Printer': 'printer', 'Author': 'author', 'Photographer': 'photographer', 'Etcher': 'etcher',
        'Lithographer': 'lithographer', 'Sculptor': 'sculptor', 'Manufacturer': 'manufacturer', 'Architect': 'architect'}
ABBR = {v.lower(): k for k, v in STATES.items()}


def resolver(towns):
    """point(text, nationality) -> (lon, lat) for 'Town', 'Town, State' or 'Town, Country', or None."""
    us = collections.defaultdict(list)
    here = os.path.dirname(os.path.abspath(__file__))
    for city, st, lo, la, pop in json.load(open(os.path.join(here, 'curated', 'places_us.json'),
                                                encoding='utf-8'))['places']:
        us[(re.sub(r'^saint ', 'st ', key(city)), st)].append((pop or 0, lo, la))
    for v in us.values():
        v.sort(reverse=True)
    home = {'scotland': 'GB', 'england': 'GB', 'wales': 'GB', 'northern ireland': 'GB', 'holland': 'NL',
            'bohemia': 'CZ', 'usa': 'US'}

    def point(text, nat):
        text = text.strip().rstrip('.')
        if not text or BAD.search(text) or len(text) > 60:
            return None
        bits = [b.strip() for b in text.split(',')]
        town = bits[0]
        k = re.sub(r'^saint ', 'st ', re.sub(r'^st\. ', 'st ', key(town)))
        if len(bits) >= 2:
            tail = bits[-1]
            st = ABBR.get(tail.lower()) or (tail if tail in STATES else None)
            if st:
                k = {'new york': 'new york city', 'brooklyn': 'new york city'}.get(k, k) if st == 'NY' else k
                v = us.get((k, st))
                return (v[0][1], v[0][2]) if v else None
            iso = towns.countries.get(tail) or home.get(tail.lower())
            return towns.point(town, iso) if iso and iso != 'US' else None
        iso = NATION.get(nat)
        if iso == 'US':
            if k in ('new york', 'new york city'):
                v = us.get(('new york city', 'NY'))
                return (v[0][1], v[0][2]) if v else None
            cand = sorted((v[0] + (st,) for (kk, st), v in us.items() if kk == k), reverse=True)
            if cand and (len(cand) == 1 or cand[0][0] >= 5 * cand[1][0]) and cand[0][0] >= 20000:
                return cand[0][1], cand[0][2]
        elif iso:
            pt = towns.point(town, iso)
            if pt:
                return pt
        cand = towns.ne.get(key(town), [])            # far the largest town of the name anywhere
        if cand and cand[0][0] >= 200000 and (len(cand) == 1 or cand[0][0] >= 5 * cand[1][0]):
            return cand[0][1], cand[0][2]
        return None

    return point


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern, towns = Modern(data), Towns(data)
    point = resolver(towns)

    ours, have = set(), collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if re.match(r'-?\d+_-?\d+\.json$', f):
            for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
                if re.match(r'[bd]Q\d+$', e['i']):
                    ours.add(e['i'])
                if e['t'] in ('birth', 'death') and not e['i'].startswith('tp5'):
                    have[(e['t'], e['y'])].append(key(re.sub(r'^(Birth|Death) of ', '', e['l'])))

    def known(kind, y, name):
        k = key(name)
        return any(k == t for yy in (y - 1, y, y + 1) for t in have.get((kind, yy), ()))

    csv.field_size_limit(10 ** 9)
    people = {}
    for row in csv.DictReader(open(os.path.join(src, 'met_objects.raw'), encoding='utf-8-sig', newline='')):
        names, bios = row['Artist Display Name'].split('|'), row['Artist Display Bio'].split('|')
        if len(names) != len(bios):
            continue
        wds, roles = row['Artist Wikidata URL'].split('|'), row['Artist Role'].split('|')
        for i, nm in enumerate(names):
            nm, bio = ' '.join(nm.split()), ' '.join(bios[i].split())
            if not nm or not bio:
                continue
            a = people.setdefault((nm, bio), {'n': 0, 'hl': 0, 'wd': '', 'roles': collections.Counter()})
            a['n'] += 1
            a['hl'] += row['Is Highlight'] == 'True'
            if len(wds) == len(names) and wds[i].strip():
                a['wd'] = wds[i].strip().rsplit('/', 1)[-1]
            if len(roles) == len(names) and roles[i].strip() in ROLE:
                a['roles'][ROLE[roles[i].strip()]] += 1
    recs, stats, seen = [], collections.Counter(), set()
    for (name, bio), a in sorted(people.items(), key=lambda kv: -kv[1]['n']):
        m = LINE.match(bio)
        if not m:
            continue
        if not a['roles']:
            stats['not named as a maker'] += 1        # sitters, subjects, patrons, former attributions
            continue
        if a['n'] < MIN_WORKS and not a['hl'] and not a['wd']:
            stats['fewer works than the minimum'] += 1
            continue
        by, dy, nat = int(m.group('by')), int(m.group('dy')), m.group('nat').strip()
        if not (15 <= dy - by <= 105) or BAD.search(nat) or (name, by) in seen:
            continue
        seen.add((name, by))
        what = a['roles'].most_common(1)[0][0]
        what = f'{nat} {what}' if re.fullmatch(r'[A-Z][a-z]+', nat) else what
        works = f'{a["n"]:,} objects' if a['n'] > 1 else 'one object'
        tag = hashlib.sha1(f'{name}|{by}'.encode()).hexdigest()[:10]
        for kind, y, place, pre, verb, other in (('birth', by, m.group('bp'), 'tp5b', 'was born', f'died in {dy}'),
                                                 ('death', dy, m.group('dp'), 'tp5d', 'died', f'born in {by}')):
            if not place:
                continue
            if (a['wd'] and kind[0] + a['wd'] in ours) or known(kind, y, name):
                stats[kind + ' already ours'] += 1
                continue
            pt = point(place, nat)
            if not pt:
                stats[kind + ' with no town'] += 1
                continue
            e = {'i': pre + tag, 'l': f'{"Birth" if kind == "birth" else "Death"} of {name}', 'y': y, 't': kind,
                 's': 2 if a['hl'] else 1, 'src': URL, 'srcn': SRCN, 'ds': 'CC0',
                 'd': f'{name}, {"an" if what[0] in "AEIOUaeiou" else "a"} {what} with {works} in The Metropolitan '
                      f'Museum of Art\'s open data, {verb} in {place.rstrip(".")} in {y} ({other}), according to the '
                      f'Museum\'s record of the maker.',
                 'lo': round(pt[0], 3), 'la': round(pt[1], 3), 'ap': 1, 'loc': place.split(',')[0], 'g': ['art']}
            mc = modern.near(pt[0], pt[1])
            if mc:
                e['mc'] = mc
            recs.append(e)
            stats[kind] += 1
    recs.sort(key=lambda e: (e['y'], e['i']))
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'source': 'The Metropolitan Museum of Art Open Access (CC0), ' + URL +
                             ', as tools/open_met.py reads it', 'events': recs}, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'records;', dict(stats))
    if '--report' in sys.argv:
        print(sorted(collections.Counter(e['y'] // 100 * 100 for e in recs).items()))
        print(collections.Counter(e.get('mc') for e in recs).most_common(15))
        print('ids unique', len({e['i'] for e in recs}) == len(recs))


if __name__ == '__main__':
    main()
