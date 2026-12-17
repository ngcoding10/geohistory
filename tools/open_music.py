#!/usr/bin/env python3
"""Records from MusicBrainz's JSON data export (CC0), fetched with tools/context/fetch_pages.py into DIR
(mb_place.raw and mb_event.raw: place.tar.xz and event.tar.xz of
https://data.metabrainz.org/pub/musicbrainz/data/json-dumps/<date>/):

    python3 -I tools/open_music.py DIR tools/curated/added/open_music.json --data data [--report]

Taken, each at the coordinates MusicBrainz gives the place (one without coordinates is left out):
  - the start of a venue, concert hall or theatre, club, arena, stadium, amphitheatre, festival stage, studio or
    pressing plant that has a start date from 1500 on ('tpmp…', a founding);
  - festivals, award ceremonies, competitions and stage performances with a date ('tpme…'), at most FEST_CAP a
    year (those with the most performers named first);
  - concerts with a date, at most CONCERT_CAP a year and TOWN_CAP in one town: taken performer by performer in
    turn (each one's first concert of the year, then each one's second, …), so a year is not one tour.
A cancelled event is left out, and so is a part of another event (one day or one stage of a festival). Only names, types, dates, places and performers are read (the core data, CC0); tags,
ratings and annotations are not. Text says what the entry gives: who performed, where, when.
"""
import collections
import datetime
import hashlib
import json
import os
import re
import sys
import tarfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern, date_text          # noqa: E402

CONCERT_CAP, FEST_CAP, TOWN_CAP = 900, 300, 12      # a year; TOWN_CAP: concerts of one town in a year
KIND = {'Venue': ('a venue', ['music']), 'Concert hall / Theatre': ('a concert hall or theatre', ['music', 'stage']),
        'Club': ('a club', ['music']), 'Indoor arena': ('an indoor arena', ['music', 'sport']),
        'Stadium': ('a stadium', ['sport', 'music']), 'Amphitheatre': ('an amphitheatre', ['music', 'stage']),
        'Festival stage': ('a festival stage', ['music']), 'Studio': ('a recording studio', ['music']),
        'Pressing plant': ('a record pressing plant', ['music'])}
EVKIND = {'Festival': ('Festival', 'a festival', ['music'], 3),
          'Award ceremony': ('Award ceremony', 'an award ceremony', ['music'], 3),
          'Competition': ('Competition', 'a competition', ['music'], 3),
          'Stage performance': ('Stage performance', 'a stage performance', ['stage', 'music'], 2)}


def lines(path, name):
    t = tarfile.open(path, 'r|xz')
    for m in t:
        if m.name == 'mbdump/' + name:
            for line in t.extractfile(m):
                yield json.loads(line)


def ymd(s):
    """'1979-05-27' / '1979-05' / '1979' -> (y, m or None, d or None); None when it is not a date."""
    m = re.fullmatch(r'(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?', s or '')
    if not m:
        return None
    y, mo, d = int(m.group(1)), m.group(2) and int(m.group(2)), m.group(3) and int(m.group(3))
    try:
        datetime.date(y, mo or 1, d or 1)
    except ValueError:
        return None
    return y, mo, d


def names(xs, n=6):
    xs = list(dict.fromkeys(x for x in xs if x))
    more = len(xs) - n
    xs = xs[:n]
    if not xs:
        return ''
    s = xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]
    return s if more <= 0 else ', '.join(xs) + f' and {more} more'


def clean(s):
    return ' '.join((s or '').replace('‐', '-').split())


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern = Modern(data)
    today = datetime.date.today()
    purl = json.load(open(os.path.join(src, 'mb_place.meta.json'), encoding='utf-8'))['url']
    eurl = json.load(open(os.path.join(src, 'mb_event.meta.json'), encoding='utf-8'))['url']
    base = {'srcn': 'MusicBrainz (musicbrainz.org), data export', 'ds': 'CC0'}
    ours = collections.defaultdict(set)        # the names of our events of a year, to leave out what we have
    ed = os.path.join(data, 'events')
    for f in os.listdir(ed):
        if re.match(r'-?\d+_-?\d+\.json$', f):
            for e in json.load(open(os.path.join(ed, f), encoding='utf-8'))['events']:
                if e['y'] >= 1500 and not e['i'].startswith('tpm'):
                    ours[e['y']].add(re.sub(r'[^a-z0-9]+', ' ', e['l'].lower()).strip())
    mc_of = {}

    def mc(lo, la):
        k = (round(lo, 1), round(la, 1))
        if k not in mc_of:
            mc_of[k] = modern.near(lo, la)
        return mc_of[k]

    recs, places, stats = [], {}, collections.Counter()
    for p in lines(os.path.join(src, 'mb_place.raw'), 'place'):
        c = p.get('coordinates') or {}
        if c.get('longitude') is None or c.get('latitude') is None:
            continue
        lo, la = round(float(c['longitude']), 3), round(float(c['latitude']), 3)
        if not (-180 <= lo <= 180 and -90 <= la <= 90) or (lo == 0 and la == 0):
            continue
        area = clean((p.get('area') or {}).get('name'))
        name = clean(p['name'])
        places[p['id']] = (lo, la, name, area)
        dt = ymd((p.get('life-span') or {}).get('begin'))
        if not dt or dt[0] < 1500 or p.get('type') not in KIND or not name or (dt[0], dt[1] or 1, dt[2] or 1) > \
                (today.year, today.month, today.day):
            continue
        key = re.sub(r'[^a-z0-9]+', ' ', name.lower()).strip()
        if any(key and key in t for t in ours[dt[0]]) and len(key) >= 8:
            stats['place already ours'] += 1
            continue
        what, gs = KIND[p['type']]
        e = dict(base, i='tpmp' + p['id'].replace('-', '')[:16], l=f'{name} opens' + (f' ({area})' if area and area.lower() not in name.lower() else ''),
                 y=dt[0], t='founding', s=2, src=purl,
                 d=f'{name}, {what}' + (f' in {area}' if area else '') + f': MusicBrainz dates its start to '
                   + (date_text(*dt) if dt[1] and dt[2] else str(dt[0])) + '.',
                 lo=lo, la=la, g=gs)
        if dt[1] and dt[2]:
            e['m'], e['dd'] = dt[1], dt[2]
        if area:
            e['loc'] = area
        recs.append(e)
        stats['places'] += 1

    fests, concerts = collections.defaultdict(list), collections.defaultdict(lambda: collections.defaultdict(list))
    for v in lines(os.path.join(src, 'mb_event.raw'), 'event'):
        dt = ymd((v.get('life-span') or {}).get('begin'))
        if not dt or dt[0] < 1700 or v.get('cancelled') or \
                (dt[0], dt[1] or 1, dt[2] or 1) > (today.year, today.month, today.day):
            continue
        rel = v.get('relations', [])
        if any(r.get('target-type') == 'event' and r.get('type') == 'parts' and r.get('direction') == 'backward'
               for r in rel):
            continue            # one day or one stage of a festival that has its own entry
        pl = next((places[r['place']['id']] for r in rel if r.get('target-type') == 'place' and
                   r.get('type') == 'held at' and r['place']['id'] in places), None)
        if not pl:
            continue

        def who(kind):
            return [clean(r.get('target-credit') or r['artist']['name']) for r in rel
                    if r.get('target-type') == 'artist' and r.get('type') == kind]
        main_, support, guest = who('main performer'), who('support act'), who('guest performer')
        lo, la, pname, area = pl
        name = clean(v.get('name'))
        named = name and not re.match(r'\[|\d{4}-\d{2}', name)
        where = pname + (f', {area}' if area and area.lower() not in pname.lower() else '')
        when = date_text(*dt) if dt[1] and dt[2] else str(dt[0])
        end = ymd((v.get('life-span') or {}).get('end'))
        if end and dt[1] and dt[2] and end[1] and end[2] and end != dt:
            when = f'{date_text(*dt)} to {date_text(*end)}'
        e = dict(base, y=dt[0], src=eurl, lo=lo, la=la)
        if dt[1] and dt[2]:
            e['m'], e['dd'] = dt[1], dt[2]
        if area:
            e['loc'] = area
        t = v.get('type')
        if t in EVKIND:
            if not named:
                continue
            tag, what, gs, s = EVKIND[t]
            e.update(i='tpme' + v['id'].replace('-', '')[:16], l=f'{name} ({tag.lower()})' if tag.lower() not in name.lower() else name,
                     t='culture', s=s, g=gs,
                     d=f'{name}, {what} held at {where}, {when}.' + (f' Performers: {names(main_, 8)}.' if main_ else ''))
            fests[dt[0]].append((-len(main_), dt[1] or 0, dt[2] or 0, e['i'], e))
        elif t == 'Concert' and main_ and dt[1] and dt[2]:
            e.update(i='tpme' + v['id'].replace('-', '')[:16], l=f'Concert: {names(main_, 3)} at {pname}', t='culture', s=2,
                     g=['music'],
                     d=f'{names(main_)} performed at {where} on {when}'
                       + (f' ("{name}")' if named and name.lower() not in (pname.lower(), main_[0].lower()) else '') + '.'
                       + (f' Support: {names(support, 4)}.' if support else '')
                       + (f' Guests: {names(guest, 4)}.' if guest else ''))
            concerts[dt[0]][main_[0]].append((dt[1], dt[2], e['i'], e))
    for y, rows in fests.items():
        rows.sort(key=lambda r: r[:4])
        recs += [r[4] for r in rows[:FEST_CAP]]
        stats['festivals and the like'] += min(len(rows), FEST_CAP)
        stats['festivals over the cap'] += max(0, len(rows) - FEST_CAP)
    for y, by in concerts.items():
        order = sorted(by, key=lambda n: hashlib.sha1(f'{y}|{n}'.encode()).hexdigest())
        for rows in by.values():
            rows.sort(key=lambda r: r[:3])
        took, k, town = 0, 0, collections.Counter()
        while took < CONCERT_CAP and any(len(by[n]) > k for n in order):
            for n in order:
                if len(by[n]) > k and took < CONCERT_CAP:
                    e = by[n][k][3]
                    t = e.get('loc') or (round(e['lo'], 1), round(e['la'], 1))
                    if town[t] < TOWN_CAP:
                        town[t] += 1
                        recs.append(e)
                        took += 1
            k += 1
        stats['concerts'] += took
        stats['concerts over the cap'] += sum(len(r) for r in by.values()) - took
    ids = collections.Counter(e['i'] for e in recs)
    recs = [e for e in recs if ids[e['i']] == 1]
    for e in recs:
        m = mc(e['lo'], e['la'])
        if m:
            e['mc'] = m
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'source': 'MusicBrainz (musicbrainz.org) JSON data export, CC0, as tools/open_music.py '
                                       'reads it', 'events': recs}, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'records;', ', '.join(f'{k} {v}' for k, v in stats.items()))


if __name__ == '__main__':
    main()
