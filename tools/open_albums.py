#!/usr/bin/env python3
"""First releases of albums, from MusicBrainz's JSON data export (CC0), fetched with tools/context/fetch_pages.py:
release-group.tar.xz (mb_rg.raw, in DIR), with the artist, area and place files the musicians tool reads
(mb_artist.raw in ADIR; mb_area.raw and mb_place.raw in DIR) of
https://data.metabrainz.org/pub/musicbrainz/data/json-dumps/<date>/ :

    python3 -I tools/open_albums.py ADIR DIR tools/curated/added/open_albums.json --data data
            [--acache FILE] [--cache FILE] [--report]

Taken ('tpma…'): an album (not a compilation, bootleg, demo or mixtape) of one artist that has a Wikidata link and
a first release date. MusicBrainz does not say where an album came out, so the record is placed at the artist's
town, and its text says so: the town of the area MusicBrainz gives for the artist, or else the town where it says
a group was formed. An artist filed only under a country has no record. At most YEAR_CAP albums a year, TOWN_CAP
of one town and ONE_CAP of one artist, those with the most links to other sites first. An album we already have
under the same name in the same year is left out. Only names, kinds, dates and links are read (the core data,
CC0); tags, genres, ratings and annotations are not. --acache is the musicians tool's --cache file; --cache keeps
the albums used in FILE (the export has millions) and reads them from there the next time.
"""
import collections
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern                             # noqa: E402
from open_music import lines, ymd, clean                 # noqa: E402
from open_musicians import Areas, compact as artists     # noqa: E402
from open_premieres import when, latin, person           # noqa: E402

YEAR_CAP, TOWN_CAP, ONE_CAP = 160, 8, 1
KINDS = {(): 'an album', ('Live',): 'a live album', ('Soundtrack',): 'a soundtrack album'}


def compact(path):
    for d in lines(path, 'release-group'):
        if d.get('primary-type') != 'Album' or tuple(d.get('secondary-types') or []) not in KINDS:
            continue
        rels = d.get('relations') or []
        if not any(r.get('type') == 'wikidata' for r in rels) or not d.get('first-release-date'):
            continue
        ac = d.get('artist-credit') or []
        if len(ac) != 1 or not ac[0].get('artist'):
            continue
        a = ac[0]['artist']
        en = [x['name'] for x in sorted(d.get('aliases') or [], key=lambda x: not x.get('primary'))
              if x.get('locale') == 'en']
        yield {'id': d['id'], 'title': d.get('title'), 'date': d['first-release-date'],
               'sec': d.get('secondary-types') or [], 'aid': a['id'], 'aname': ac[0].get('name') or a.get('name'),
               'asort': a.get('sort-name'), 'en': en[:1],
               'nurl': sum(1 for r in rels if r.get('target-type') == 'url')}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    adir, src, out = args[0], args[1], args[2]
    opt = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None      # noqa: E731
    data, acache, cache = opt('--data'), opt('--acache'), opt('--cache')
    today = datetime.date.today()
    if acache and os.path.exists(acache):
        arts = (json.loads(x) for x in open(acache, encoding='utf-8'))
    else:
        arts = artists(os.path.join(adir, 'mb_artist.raw'))
    home = {a['id']: (a.get('type'), a.get('area'), a.get('ba')) for a in arts}
    if cache and os.path.exists(cache):
        rgs = [json.loads(x) for x in open(cache, encoding='utf-8')]
    else:
        rgs = list(compact(os.path.join(src, 'mb_rg.raw')))
        if cache:
            with open(cache, 'w', encoding='utf-8') as fh:
                for g in rgs:
                    fh.write(json.dumps(g, ensure_ascii=False) + '\n')
    url = json.load(open(os.path.join(src, 'mb_rg.meta.json'), encoding='utf-8'))['url']
    base = {'srcn': 'MusicBrainz (musicbrainz.org), data export', 'ds': 'CC0', 'src': url, 't': 'culture',
            'g': ['music'], 's': 2}
    modern, areas = Modern(data), Areas(src, data)
    ours = collections.defaultdict(set)
    ed = os.path.join(data, 'events')
    for f in os.listdir(ed):
        if re.match(r'-?\d+_-?\d+\.json$', f):
            for e in json.load(open(os.path.join(ed, f), encoding='utf-8'))['events']:
                if e['y'] >= 1900 and not e['i'].startswith('tpma'):
                    ours[e['y']].add(re.sub(r'[^a-z0-9]+', ' ', e['l'].lower()).strip())
    stats, pool = collections.Counter(), collections.defaultdict(list)
    for g in rgs:
        dt = ymd(g['date'])
        if not dt or dt[0] < 1900 or (dt[0], dt[1] or 1, dt[2] or 1) > (today.year, today.month, today.day):
            stats['no usable date'] += 1
            continue
        if g['aid'] not in home:
            stats['artist not among those with a Wikidata link, a date and an area'] += 1
            continue
        typ, area, ba = home[g['aid']]
        got = why = None
        if area:
            got = areas.point(area['id'])
            why = 'the area MusicBrainz gives for {a}'
        if not got and ba and typ != 'Person':
            got = areas.point(ba['id'])
            why = 'where MusicBrainz says {a} was formed'
        if not got:
            stats['artist with no town'] += 1
            continue
        title = clean(g.get('title'))
        if not latin(title) and g.get('en'):
            title = clean(g['en'][0])
        artist = person({'name': g['aname'], 'sort': g.get('asort')})
        if not title or not artist or artist.startswith('['):
            continue
        tkey = re.sub(r'[^a-z0-9]+', ' ', title.lower()).strip()
        if len(tkey) >= 8 and any(tkey in t for t in ours[dt[0]]):
            stats['already ours'] += 1
            continue
        text, lo, la, town = got
        parts = text.split(', ')
        if areas.a[(area if 'gives' in why else ba)['id']][1] == 'District' and len(parts) > 1:
            town = parts[1]
        short = title if len(title) <= 80 else title[:78].rsplit(' ', 1)[0] + '…'
        e = dict(base, i='tpma' + g['id'].replace('-', '')[:16], l=f'Album: {short} ({artist})', y=dt[0],
                 d=f'{title}, {KINDS[tuple(g["sec"])]} by {artist}, was first released {when(dt)}. MusicBrainz does '
                   f'not say where an album came out: the record is placed at {text}, '
                   + why.format(a=artist) + '.',
                 lo=lo, la=la, loc=town)
        if dt[1]:
            e['m'] = dt[1]
            if dt[2]:
                e['dd'] = dt[2]
        pool[dt[0]].append((-g['nurl'], g['id'], g['aid'], e))
    recs = []
    for y, rows in pool.items():
        rows.sort(key=lambda r: r[:2])
        one, town, took = collections.Counter(), collections.Counter(), 0
        for _, _, aid, e in rows:
            k = (round(e['lo'], 1), round(e['la'], 1))
            if took < YEAR_CAP and one[aid] < ONE_CAP and town[k] < TOWN_CAP:
                one[aid] += 1
                town[k] += 1
                took += 1
                recs.append(e)
        stats['albums'] += took
        stats['over the caps'] += len(rows) - took
    mc_of = {}
    for e in recs:
        k = (round(e['lo'], 1), round(e['la'], 1))
        if k not in mc_of:
            mc_of[k] = modern.near(e['lo'], e['la'])
        if mc_of[k]:
            e['mc'] = mc_of[k]
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    if '--report' in sys.argv:
        print(sorted(collections.Counter(e['y'] // 10 * 10 for e in recs).items()))
        print(collections.Counter(e['loc'] for e in recs).most_common(20))
        for e in recs[:: max(1, len(recs) // 22)]:
            print(e['y'], e.get('m'), e.get('dd'), '|', e['l'], '|', e['d'], '|', e.get('loc'), e.get('mc'))
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'source': 'MusicBrainz (musicbrainz.org) JSON data export, CC0, as '
                                       'tools/open_albums.py reads it', 'events': recs},
                            ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'records;', ', '.join(f'{k} {v}' for k, v in stats.items()))


if __name__ == '__main__':
    main()
