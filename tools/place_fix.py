#!/usr/bin/env python3
"""Records that stand at a namesake of their town, put where their own text says.

The passes find a town by its name, at the point our own events have for that name (tools/topic_years.py, gazetteer
and place). One battle at Sacramento in Kentucky put the Sacramento Kings there, a slip of one digit put 767 events
of Indianapolis into Kentucky, and a town of the United States named with its state took the first of its name within
700 km of the middle of the state: Newark in New Jersey stood in Delaware, Lexington in Kentucky in Tennessee. This
puts them right in memory whenever tools/event_patch.py reads tools/curated/added; the files stay as written:

  - a record listed under 'one' in tools/curated/place_fix.json goes to the place given there: these were read one
    by one, or Wikidata has the person's or the group's birth, death or founding at another town of the name; so does
    one listed in timeline_places.json or people_fix.json beside it, where a tool has read which place is meant. A
    line whose town is no town but a word ("in March", "One Foot in the Grave", "Philippine television") is listed
    there with an empty name and the middle of its list's country, or with no point at all;
  - a record whose label, text or article names its town with a state, a province or a country ("in Perth, Western
    Australia"), and which stands outside it and FAR or more from the town of that name there, goes to that town: the
    largest of the name in tools/curated/places_us.json and places_ne.json, or the one listed under 'towns' in
    place_fix.json;
  - a record at one of the points listed there under 'groups' (the name, the wrong point, the region, the right
    point), whose text names no other region, goes to the right one: what was read of the group says it belongs there,
    or Wikidata has the town, or the quarter of the city, at that place (Dover and Abu Dhabi stood at sea, at the
    point of a battle and of a crash, Harlem and Staten Island in Brooklyn, at the middle of New York City);
  - a place called by its people's name, or by an odd form of its own, takes its usual one ('names' there): the Getty
    list has both "Rome" and "Roman" as English names of the city, and 700 artists were "born in Roman" or "died in
    Roman", others "in Gaunt" or "in Hague, The";
  - a record at 0 degrees north, 0 degrees east has no place: a gap in a table was read as a number;
  - a record without a place goes to the one tools/event_places.py has read in its article (event_places.json);
  - a record at the point of a whole region (a state, province, county, island, sea or former country: 'regions' of
    tools/curated/region_places.json) goes to the town its text names there: first one named with the region ("Golden,
    British Columbia", or a town of places_us.json with its state), then one listed as known alone ("based in
    Sitges"), then a republic or part listed at its capital (marked as a region's middle). One that names no town
    there is marked as standing at a region's middle ('mi'), unless it comes from a pass with points of its own
    (OWNPT) and is not marked as near ('ap').

A record that names its town with two regions stays, and so do those listed under 'stay' (read, and right where they
stand, or no better placed by what a tool has read) and, but for 'one', the catalogues that give a point of their own
(OWN).

    from place_fix import mend          mend(records, files) changes the records and returns what it moved
    from place_fix import found         found(overrides): the places of event_places.json in the form of overrides
    python3 tools/place_fix.py [FILE]   says what it would move, and writes the list to FILE
"""
import collections
import glob
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, TOOLS, log, read_json   # noqa: E402
from modern_patch import today   # noqa: E402
from us_place import us_state   # noqa: E402

FAR = 100           # km: a transmitter or a suburb across the border stands nearer and is right
OWN = ('open_ncei_', 'epica_', 'cfti_', 'edh_', 'reaches_', 'open_places_us', 'wd_')    # these have their own points
OWNPT = ('wd_early_built', 'wd_modern_built', 'wd_early_ends', 'wd_modern_ends', 'wd_early_mentions',
         'wd_early_events', 'wd_modern_events', 'wd_century_built', 'wd_century_mentions', 'wd_century_events', 'country_years', 'open_ror')     # their points are their own...
ALWAYS = ('open_ncei_quakes', 'cfti_quakes', 'open_museums_uk', 'open_music')     # ...and these, even marked as near
NOTAFTER = ('Province|County|District|Governorate|Prefecture|Oblast|Region|State|Strait|Bay|River|Domain|Valley|'
            'Mountains|Island|Township|Sea|Party|Movement|Accords|Agreement|Declaration')
PUT = set()         # ids the region rule put at a town: no second look moves them
MARKED = set()      # ids marked by the region rule: a hand override that moves one takes the mark away (event_patch)
FOUND = ('timeline_places.json', 'people_fix.json')     # written by tools/timeline_places.py and people_check.py
STATES = {
    'AL': 'Alabama', 'AK': 'Alaska', 'AZ': 'Arizona', 'AR': 'Arkansas', 'CA': 'California', 'CO': 'Colorado',
    'CT': 'Connecticut', 'DE': 'Delaware', 'FL': 'Florida', 'GA': 'Georgia', 'HI': 'Hawaii', 'ID': 'Idaho',
    'IL': 'Illinois', 'IN': 'Indiana', 'IA': 'Iowa', 'KS': 'Kansas', 'KY': 'Kentucky', 'LA': 'Louisiana',
    'ME': 'Maine', 'MD': 'Maryland', 'MA': 'Massachusetts', 'MI': 'Michigan', 'MN': 'Minnesota', 'MS': 'Mississippi',
    'MO': 'Missouri', 'MT': 'Montana', 'NE': 'Nebraska', 'NV': 'Nevada', 'NH': 'New Hampshire', 'NJ': 'New Jersey',
    'NM': 'New Mexico', 'NY': 'New York', 'NC': 'North Carolina', 'ND': 'North Dakota', 'OH': 'Ohio',
    'OK': 'Oklahoma', 'OR': 'Oregon', 'PA': 'Pennsylvania', 'RI': 'Rhode Island', 'SC': 'South Carolina',
    'SD': 'South Dakota', 'TN': 'Tennessee', 'TX': 'Texas', 'UT': 'Utah', 'VT': 'Vermont', 'VA': 'Virginia',
    'WA': 'Washington', 'WV': 'West Virginia', 'WI': 'Wisconsin', 'WY': 'Wyoming'}
PROVINCES = {
    'CA': ('Ontario', 'Quebec', 'British Columbia', 'Alberta', 'Manitoba', 'Saskatchewan', 'Nova Scotia',
           'New Brunswick', 'Newfoundland and Labrador', 'Newfoundland', 'Prince Edward Island', 'Yukon',
           'Northwest Territories', 'Nunavut'),
    'AU': ('New South Wales', 'Victoria', 'Queensland', 'South Australia', 'Western Australia', 'Tasmania',
           'Northern Territory', 'Australian Capital Territory')}
ALSO = {'United States': 'US', 'USA': 'US', 'England': 'GB', 'Scotland': 'GB', 'Wales': 'GB', 'UK': 'GB',
        'Northern Ireland': 'GB', 'Netherlands': 'NL', 'Philippines': 'PH', 'Czech Republic': 'CZ',
        'South Korea': 'KR', 'Russia': 'RU', 'Ireland': 'IE'}

LONGER = re.compile(r'\b(?:North|South|East|West|New|Old|Upper|Lower|Fort|Port|Mount|Lake|San|Santa|St\.|Saint|'
                    r'El|La|Los|Las) $')

_D = {}


def km(a, b):
    dx = abs(a[0] - b[0])
    return math.hypot(min(dx, 360 - dx) * math.cos(math.radians((a[1] + b[1]) / 2)), a[1] - b[1]) * 111.2


def load():
    if _D:
        return _D
    region = {}                                     # its name in a text: (country, state or province)
    for name, iso, also in read_json(os.path.join(DATA, 'modern_names.json')):
        for x in [name] + list(also):
            if len(x) > 3 and not x.endswith('.'):
                region.setdefault(x, (iso, None))
    region.update({x: (iso, None) for x, iso in ALSO.items()})
    region.update({x: (iso, x) for iso, xs in PROVINCES.items() for x in xs})
    region.update({x: ('US', x) for x in STATES.values()})
    names = '|'.join(re.escape(x) for x in sorted(region, key=len, reverse=True))
    towns = collections.defaultdict(list)           # (town, country, state or province): its points, largest first
    cur = os.path.join(TOOLS, 'curated')
    for town, st, lo, la, pop in read_json(os.path.join(cur, 'places_us.json'))['places']:
        if lo or la:
            towns[(town, 'US', STATES.get(st))].append((pop or 0, lo, la))
    for name, plain, other, iso, lo, la, pop in read_json(os.path.join(cur, 'places_ne.json'))['places']:
        for x in {name, plain, *other}:
            towns[(x, iso, None)].append((pop or 0, lo, la))
    fix = read_json(os.path.join(cur, 'place_fix.json'))
    for town, reg, lo, la in fix['towns']:
        towns[(town,) + region[reg]] = [(0, lo, la)]
    groups = {(r[0], r[1], r[2]): r for r in fix['groups']}
    # not "New York City", "Missouri City", "Mississippi River", "Washington D.C."
    after = re.compile(r"(?:[A-Z][\w.’' -]+ (?:County|Parish|Township), )?(" + names +
                       r')(?![\w-])(?! D\.? ?C| City| River)')
    hand, stay = {r[0]: r[1:] for r in fix['one']}, set(fix['stay'])
    one = {}
    for name in FOUND:                              # what the tools found, and then what was corrected by hand
        path = os.path.join(cur, name)
        if os.path.exists(path):
            one.update({r[0]: r[1:] for r in read_json(path)['places'] if r[0] not in stay})
    one.update(hand)
    names = {(old, iso): new for old, iso, new in fix['names']}
    none = {r[0]: r[1:] for r in event_places() if r[0] not in one and r[0] not in stay}
    reg = read_json(os.path.join(cur, 'region_places.json'))
    rpoints = {(n, round(lo, 3), round(la, 3)) for n, lo, la in reg['regions']}
    rtowns = collections.defaultdict(list)          # region: [(town, lon, lat, country, kind)]
    for r, town, lo, la, iso, kind in reg['towns']:
        rtowns[r].append((town, lo, la, iso, kind))
    _D.update(region=region, towns=towns, groups=groups, names=names, one=one, none=none, hand=hand, stay=stay,
              after=after, rpoints=rpoints, rtowns=rtowns)
    return _D


def event_places():
    path = os.path.join(TOOLS, 'curated', 'event_places.json')
    return read_json(path)['places'] if os.path.exists(path) else []


def found(overrides):
    """The places of event_places.json, for records of the main list and the year articles, in the form of overrides
    but without a note: they are read by a tool, not corrected by hand. Not one whose place a hand correction sets,
    or that is left out by hand."""
    hand = {o['q'] for o in overrides if o.get('drop') or 'lo' in (o.get('set') or {})}
    return [{'q': i, 'set': {'lo': lo, 'la': la, 'mc': mc, 'loc': loc, 'ap': 1 if near == 1 else None,
                             'mi': 1 if near == 2 else None}}
            for i, lo, la, mc, loc, near in event_places() if i not in hand]


def named(town, text):
    """The regions a text names the town with: {(country, state or province or None)}, the finer ones if any. Not of
    a name that has another before it ("West Quincy, Missouri")."""
    d, out, at = load(), set(), text.find(town + ', ')
    while at >= 0:
        if at == 0 or not (text[at - 1].isalnum() or text[at - 1] in '-’\'' or LONGER.search(text, 0, at)):
            m = d['after'].match(text, at + len(town) + 2)
            if m:
                out.add(d['region'][m.group(1)])
        at = text.find(town + ', ', at + 1)
    if town in d['region']:                         # "Nevada, Indiana and Mississippi": a list of states
        out = {x for x in out if not x[1]}
    if ('US', 'Georgia') in out and (town, 'US', 'Georgia') not in d['towns'] and (town, 'GE', None) in d['towns']:
        out = out - {('US', 'Georgia')} | {('GE', None)}
    return {x for x in out if x[1]} or out


def town_in(town, iso, part, point):
    """The town of that name in the country, and in the state or province if one is named: the point, or None."""
    d = load()
    rows = d['towns'].get((town, iso, part))
    if not rows:
        rows = d['towns'].get((town, iso, None), [])
        if iso == 'US' and part:
            rows = [r for r in rows if (us_state(2000, 1, 1, r[1], r[2]) or (None,))[0] == part]
        elif part and len({(round(r[1]), round(r[2])) for r in rows}) > 1:
            rows = []                               # two of the name in Canada: the file does not say which is where
    if not rows or min(km(point, r[1:]) for r in rows) < FAR:
        return None
    return max(rows)[1:]


def right_place(e):
    """(longitude, latitude, country) where a record belongs that stands at a namesake of its town, else None."""
    d = load()
    town, point = e['loc'].split(',')[0], (e['lo'], e['la'])
    text = ' | '.join(str(e.get(k) or '') for k in ('l', 'd', 'w', 'srcn'))
    regions = named(town, text) if town + ', ' in text else set()
    if len(regions) > 1:
        return None
    if regions:
        iso, part = next(iter(regions))
        there = town_in(town, iso, part, point)
        if there:
            here = today(e.get('mc'), *point)
            inside = here == iso and (iso != 'US' or not part or
                                      (us_state(2000, 1, 1, *point) or (None,))[0] == part)
            if not inside or part and iso != 'US':  # a town of the name in another province of the same country
                g = d['groups'].get((e['loc'], *there))     # the gazetteer's own point may be one of the wrong ones
                return (g[4], g[5], iso) if g else (*there, iso)
    g = d['groups'].get((e['loc'], e['lo'], e['la']))
    if g and (not regions or regions <= {d['region'][g[3]], (d['region'][g[3]][0], None)}):
        return g[4], g[5], d['region'][g[3]][0]
    return None


def _re(x):
    return r'(?<![\w-])' + re.escape(x) + r'(?![\w-])'


def in_region(e):
    """For a record at the point of a whole region: (lon, lat, country, town, flag) of the town its text names there,
    False if it names none, None if the record does not stand at a region's point."""
    d = load()
    reg = e['loc']
    if (reg, round(e['lo'], 3), round(e['la'], 3)) not in d['rpoints']:
        return None
    text = re.sub(r' \([^()]*\)$', '', e['l']) + ' | ' + (e.get('d') or '').split(' The article gives it')[0]
    R = _re(reg)[len(r'(?<![\w-])'):]
    found = []                                      # (step, position, town row)
    for t in d['rtowns'].get(reg, ()):
        T = _re(t[0])
        m = re.search(T + ', ' + R, text)
        if m:
            found.append((0, m.start(), t))
        elif t[4] == 1 or t[4] == 2:
            m = (re.search(r'\b(?:based|located|founded|headquartered|situated|established|formed|built|held|opened|'
                           r'from) (?:in|near|at) (?:the (?:city|town|village) of )?' + T, text) or
                 re.search(r'\b(?:the (?:city|town|village) of|club from) ' + T, text) or
                 re.search(r'\b(?:in|near|at) ' + T + r'(?! (?:' + NOTAFTER + r')\b)', text))
            if m:
                found.append((1 if t[4] == 1 else 2, m.start(), t))
    if not found and reg in STATES.values():         # "Golden, Colorado": the towns of the state in places_us.json
        for m in re.finditer(r"([A-Z][\w.'’-]*(?: [A-Z][\w.'’-]*){0,3}), " + R, text):
            words = m.group(1).split(' ')
            for k in range(len(words)):
                rows = d['towns'].get((' '.join(words[k:]), 'US', reg))
                if rows:
                    _, lo, la = max(rows)
                    found.append((0, m.start(), (' '.join(words[k:]), lo, la, 'US', 0)))
                    break
    if not found:
        return False
    step, _, (town, lo, la, iso, kind) = min(found, key=lambda x: (x[0], x[1]))
    return lo, la, iso, town, 2 if kind == 2 else 1


def put(e, lo, la, mc, loc, near):
    """Puts a record at the place set by hand, under its name if one is given; an empty name takes the old one away,
    no point the whole place. False if it stands there already."""
    before, old = dict(e), e.get('loc')
    if lo is None:
        for k in ('lo', 'la', 'mc'):
            e.pop(k, None)
    else:
        e['lo'], e['la'], e['mc'] = lo, la, mc
    if loc:
        if old and loc != old:
            e['l'] = e['l'].replace(f'({old})', f'({loc})')
        e['loc'] = loc
    elif old and loc == '':
        e['l'] = e['l'].replace(f' ({old})', '')
        del e['loc']
    e.pop('mi', None)
    e.pop('ap', None)
    if near:
        e['ap' if near == 1 else 'mi'] = 1
    return e != before


def rename(e):
    """Calls a place by its usual name that has its people's or an odd one ("born in Roman"); True if it did."""
    old = e.get('loc')
    new = load()['names'].get((old, e.get('mc')))
    if not new:
        return False
    e['loc'], e['l'] = new, e['l'].replace(f'({old})', f'({new})')
    if e.get('d'):
        e['d'] = re.sub(rf'\b(born|died) in {re.escape(old)}\b', rf'\1 in {new}', e['d'])
    return True


def mend(recs, files):
    """Puts the records right in place; returns [(record, its file, old point, new point)]."""
    d, moved = load(), []
    for e, f in zip(recs, files):
        old, n = (e.get('lo'), e.get('la'), e.get('mc')), len(moved)
        renamed = rename(e)
        if e['i'] in d['one']:
            if put(e, *d['one'][e['i']]):
                moved.append((e, f, old, (e.get('lo'), e.get('la'), e.get('mc'))))
        elif old[0] is None and e['i'] in d['none']:
            put(e, *d['none'][e['i']])
            moved.append((e, f, old, (e['lo'], e['la'], e['mc'])))
        elif old[:2] == (0, 0):
            for k in ('lo', 'la', 'mc', 'ap', 'mi'):
                e.pop(k, None)
            moved.append((e, f, old, (None, None, None)))
        elif e.get('loc') and old[0] is not None and not (e.get('mi') or f.startswith(OWN) or e['i'] in d['stay'] or
                                                          e['i'] in PUT):
            p = right_place(e)
            if p:
                e['lo'], e['la'], e['mc'] = p
                moved.append((e, f, old, p))
        if e.get('loc') and e.get('lo') is not None and not e.get('mi') and \
                e['i'] not in d['stay'] and e['i'] not in d['one'] and \
                not (f.startswith(ALWAYS) or f.startswith(OWNPT) and not e.get('ap')):
            p = in_region(e)
            if p:
                put(e, *p)
                PUT.add(e['i'])
                if len(moved) > n:                  # put at the region's point by the rule above, now at its town
                    moved.pop()
                moved.append((e, f, old, (e['lo'], e['la'], e['mc'])))
            elif p is False:
                e.pop('ap', None)
                e['mi'] = 1
                MARKED.add(e['i'])
        if renamed and len(moved) == n:
            moved.append((e, f, old, old))
    return moved


def main(argv):
    if argv and os.path.abspath(argv[0]).startswith(os.path.join(TOOLS, 'curated') + os.sep):
        raise SystemExit(f'the list would be written over {argv[0]}: name another file')
    recs, files = [], []
    for f in sorted(glob.glob(os.path.join(TOOLS, 'curated', 'added', '*.json'))):
        rows = read_json(f)['events']
        recs += rows
        files += [os.path.basename(f)] * len(rows)
    moved = mend(recs, files)
    log(f'{len(moved)} of {len(recs)} records moved; a second look moves {len(mend(recs, files))}')
    n = collections.Counter((e.get('loc'), *old, *new) for e, _, old, new in moved)
    for (loc, lo, la, mc, lo2, la2, mc2), k in n.most_common(None if argv else 40):
        if not argv:
            print(f'{k:5} {loc}: {lo}, {la} {mc} -> {lo2}, {la2} {mc2}')
    if argv:
        with open(argv[0], 'w', encoding='utf-8') as out:
            for e, f, old, new in moved:
                row = [e['i'], f, e.get('loc'), old, new, e['y'], e['l'], e.get('d')]
                out.write(json.dumps(row, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main(sys.argv[1:])
