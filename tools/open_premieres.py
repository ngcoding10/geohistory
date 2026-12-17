#!/usr/bin/env python3
"""First performances of musical works, and where works were composed, from MusicBrainz's JSON data export
(CC0), fetched with tools/context/fetch_pages.py into DIR (mb_work.raw, mb_place.raw, mb_event.raw and
mb_area.raw: work.tar.xz, place.tar.xz, event.tar.xz and area.tar.xz of
https://data.metabrainz.org/pub/musicbrainz/data/json-dumps/<date>/):

    python3 -I tools/open_premieres.py DIR tools/curated/added/open_premieres.json --data data
            [--cache FILE] [--report]

Taken (a part of a larger work, such as one aria or movement, stands for the whole work, once):
  - a work's premiere ('tpmw…'): the dated "premiere" link of a work to a place, an event or a town. The point is
    the place's own (or its town's), the event's place, or the town; the date is the link's, or the event's;
  - where a work was composed or written ('tpmc…'): the dated "composed at/in" and "written at/in" links of a
    work that names its composer or writer. A link with a span of years is filed under the year it ends.
    From 1950 on only works of a named kind other than songs are taken here.
At most YEAR_CAP premieres and WROTE_CAP other records a year, and ONE_CAP and ONE_WROTE of one composer; works of
a named kind (opera, symphony, …) first. A work with no named person as its composer ([anonymous], [traditional])
has no "composed" record.
A work we already have under the same name in the same year is left out. Only names, kinds, dates and links are
read (the core data, CC0); tags, ratings and annotations are not. --cache keeps the works that have such links in
FILE (the export has three million works) and reads them from there the next time.
"""
import calendar
import collections
import datetime
import hashlib
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern, date_text          # noqa: E402
from open_music import lines, ymd, names, clean  # noqa: E402
from open_musicians import Areas                 # noqa: E402

YEAR_CAP, WROTE_CAP = 80, 40
ONE_CAP, ONE_WROTE = 12, 2          # of one composer in one year
STAGE = ('Opera', 'Ballet', 'Musical', 'Zarzuela', 'Operetta', 'Incidental music', 'Play')
MAKER = ('composer', 'writer', 'lyricist', 'librettist', 'premiere')
WROTE = {'composed at': 'composed', 'composed in': 'composed', 'written at': 'wrote', 'written in': 'wrote'}


def latin(s):
    return all('LATIN' in unicodedata.name(ch, '') for ch in s if ch.isalpha())


def person(a):
    """The name as the entry gives it; one in another script is given by its sort name, turned round."""
    name, sort = clean(a.get('name')), clean(a.get('sort'))
    if latin(name) or not sort or not latin(sort):
        return name
    parts = [p.strip() for p in sort.split(',')]
    return ' '.join(parts[1:] + parts[:1]) if len(parts) == 2 else name


def compact(path):
    """The works that have a link to a place, a town or an event, with the few fields used."""
    for d in lines(path, 'work'):
        rels = d.get('relations') or []
        keep = []
        for r in rels:
            tt = r.get('target-type')
            if tt in ('place', 'area', 'event') and (r.get('type') == 'premiere' or r.get('type') in WROTE):
                keep.append({'tt': tt, 'type': r['type'], 'begin': r.get('begin'), 'end': r.get('end'),
                             'id': (r.get(tt) or {}).get('id')})
        if not keep:
            continue
        arts = [{'type': r['type'], 'name': r['artist'].get('name'), 'sort': r['artist'].get('sort-name'),
                 'credit': r.get('target-credit') or ''}
                for r in rels if r.get('target-type') == 'artist' and r.get('type') in MAKER and r.get('artist')]
        en = [x['name'] for x in sorted(d.get('aliases') or [], key=lambda x: not x.get('primary'))
              if x.get('locale') == 'en']
        up = [{'id': r['work']['id'], 'title': r['work'].get('title'), 'type': r['work'].get('type')}
              for r in rels if r.get('target-type') == 'work' and r.get('type') == 'parts'
              and r.get('direction') == 'backward' and r.get('work')]
        yield {'id': d['id'], 'title': d.get('title'), 'type': d.get('type'), 'en': en[:1], 'rels': keep,
               'arts': arts, 'up': up[:1]}


def when(dt):
    if dt[1] and dt[2]:
        return 'on ' + date_text(*dt)
    return f'in {calendar.month_name[dt[1]]} {dt[0]}' if dt[1] else f'in {dt[0]}'


def an(word):
    return ('an ' if word[:1].lower() in 'aeio' else 'a ') + word


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    cache = sys.argv[sys.argv.index('--cache') + 1] if '--cache' in sys.argv else None
    today = datetime.date.today()
    wurl = json.load(open(os.path.join(src, 'mb_work.meta.json'), encoding='utf-8'))['url']
    base = {'srcn': 'MusicBrainz (musicbrainz.org), data export', 'ds': 'CC0', 'src': wurl, 't': 'culture'}
    if cache and os.path.exists(cache):
        works = [json.loads(x) for x in open(cache, encoding='utf-8')]
    else:
        works = list(compact(os.path.join(src, 'mb_work.raw')))
        if cache:
            with open(cache, 'w', encoding='utf-8') as fh:
                for w in works:
                    fh.write(json.dumps(w, ensure_ascii=False) + '\n')
    modern = Modern(data)
    areas = Areas(src, data)
    ours = collections.defaultdict(set)
    ed = os.path.join(data, 'events')
    for f in os.listdir(ed):
        if re.match(r'-?\d+_-?\d+\.json$', f):
            for e in json.load(open(os.path.join(ed, f), encoding='utf-8'))['events']:
                if e['y'] >= 1400 and not e['i'].startswith(('tpmw', 'tpmc')):
                    ours[e['y']].add(re.sub(r'[^a-z0-9]+', ' ', e['l'].lower()).strip())
    places = {}
    for p in lines(os.path.join(src, 'mb_place.raw'), 'place'):
        c = p.get('coordinates') or {}
        pt = None
        if c.get('longitude') is not None and c.get('latitude') is not None:
            lo, la = round(float(c['longitude']), 3), round(float(c['latitude']), 3)
            if -180 <= lo <= 180 and -90 <= la <= 90 and not (lo == 0 and la == 0):
                pt = (lo, la)
        places[p['id']] = (pt, clean(p['name']), (p.get('area') or {}).get('id'), clean((p.get('area') or {}).get('name')))
    need = {r['id'] for w in works for r in w['rels'] if r['tt'] == 'event'}
    events = {}
    for v in lines(os.path.join(src, 'mb_event.raw'), 'event'):
        if v['id'] in need and not v.get('cancelled'):
            pid = next((r['place']['id'] for r in v.get('relations') or [] if r.get('target-type') == 'place'
                        and r.get('type') == 'held at' and r.get('place')), None)
            aid = next((r['area']['id'] for r in v.get('relations') or [] if r.get('target-type') == 'area'
                        and r.get('type') == 'held in' and r.get('area')), None)
            events[v['id']] = ((v.get('life-span') or {}).get('begin'), ('place', pid) if pid else ('area', aid))

    def spot(tt, tid):
        """(lon, lat, text for 'at/in …', short town name, is a named place) or None."""
        def city(aid, got):
            # a district is named with its town after it: the town is the place to list it under
            parts = got[0].split(', ')
            return parts[1] if areas.a[aid][1] == 'District' and len(parts) > 1 else got[3]
        if tt == 'area':
            got = areas.point(tid)
            return (got[1], got[2], got[0], city(tid, got), False) if got else None
        if tid not in places:
            return None
        pt, pname, aid, aname = places[tid]
        town = areas.point(aid) if aid else None
        if not pt and not town:
            return None
        lo, la = pt or (town[1], town[2])
        tail = town[0] if town else aname
        text = pname if not tail or tail.split(',')[0].lower() in pname.lower() else f'{pname}, {tail}'
        return lo, la, text, (city(aid, town) if town else aname), True

    stats = collections.Counter()
    prem, wrote = collections.defaultdict(list), collections.defaultdict(list)
    byid = {w['id']: w for w in works}
    done = set()
    for w in works:
        title = clean(w.get('title'))
        if not latin(title) and w.get('en'):
            title = clean(w['en'][0])
        typ, whole = w.get('type'), w['id']
        top, hops = w, 0
        while top.get('up') and hops < 4:           # a part stands for the whole work
            u = top['up'][0]
            title, typ, whole = clean(u.get('title')), u.get('type'), u['id']
            hops += 1
            if u['id'] not in byid:
                break
            top = byid[u['id']]
        if whole != w['id'] and whole in byid:
            continue                                  # the whole work has its own entry among these
        if not title or title.startswith('[') or whole in done:
            continue
        done.add(whole)
        by = lambda kind: list(dict.fromkeys(x for x in (person(a) for a in w['arts'] if a['type'] == kind)   # noqa: E731
                                             if x and not x.startswith('[')))
        composers = by('composer') or by('writer')
        gs = ['music', 'stage'] if typ in STAGE else ['music']
        tkey = re.sub(r'[^a-z0-9]+', ' ', title.lower()).strip()
        short = title if len(title) <= 80 else title[:78].rsplit(' ', 1)[0] + '…'
        wid = whole.replace('-', '')[:16]
        rank = (0 if typ and typ != 'Song' else 1, 0 if composers else 1,
                hashlib.sha1(w['id'].encode()).hexdigest())
        # the premiere: the earliest dated one, a named place before a town
        cands = []
        for r in w['rels']:
            if r['type'] != 'premiere':
                continue
            tt, tid, begin = r['tt'], r['id'], r.get('begin')
            if tt == 'event':
                if tid not in events:
                    continue
                begin, (tt, tid) = events[tid]
                if not tid:
                    stats['premiere at an event with no place'] += 1
                    continue
            dt = ymd(begin)
            if not dt:
                stats['premiere with no date'] += 1
                continue
            sp = spot(tt, tid)
            if not sp:
                stats['premiere with no point'] += 1
                continue
            cands.append(((dt[0], dt[1] or 13, dt[2] or 32, 0 if sp[4] else 1), dt, sp))
        if cands:
            _, dt, (lo, la, text, town, named) = min(cands, key=lambda c: c[0])
            if not 1400 <= dt[0] or (dt[0], dt[1] or 1, dt[2] or 1) > (today.year, today.month, today.day):
                stats['premiere out of range'] += 1
            elif len(tkey) >= 8 and any(tkey in t for t in ours[dt[0]]):
                stats['premiere already ours'] += 1
            else:
                d = title + (f', {an(typ.lower())}' if typ else '') + (f' by {names(composers, 4)}' if composers else '')
                d += (', was' if typ else ' was') + f' first performed {"at" if named else "in"} {text} {when(dt)}.'
                lib = [x for x in by('librettist') or by('lyricist') if x not in composers]
                if lib:
                    d += f' Words: {names(lib, 3)}.'
                first = by('premiere')
                if first:
                    d += f' MusicBrainz names as the first performers: {names(first, 5)}.'
                e = dict(base, i='tpmw' + wid, l=f'Premiere: {short}' + (f' ({names(composers, 2)})' if composers else ''),
                         y=dt[0], s=3 if rank[0] == 0 and composers else 2, d=d, lo=lo, la=la, g=gs)
                if dt[1]:
                    e['m'] = dt[1]
                    if dt[2]:
                        e['dd'] = dt[2]
                if town:
                    e['loc'] = town
                prem[dt[0]].append((rank, e, composers[0] if composers else e['i']))
        # where it was composed or written
        if not composers:
            continue
        cands = []
        for r in w['rels']:
            if r['type'] not in WROTE or r['tt'] == 'event':
                continue
            b, e_ = ymd(r.get('begin')), ymd(r.get('end'))
            if not (b or e_):
                continue
            sp = spot(r['tt'], r['id'])
            if not sp:
                stats['composed with no point'] += 1
                continue
            cands.append((e_ or b, b, e_, WROTE[r['type']], sp))
        if cands:
            dt, b, e_, verb, (lo, la, text, town, named) = min(cands, key=lambda c: (c[0][0], c[0][1] or 13, c[0][2] or 32))
            if dt[0] < 1400 or (dt[0], dt[1] or 1, dt[2] or 1) > (today.year, today.month, today.day):
                continue
            if dt[0] >= 1950 and (not typ or typ == 'Song'):
                stats['composed: a song or a work of no named kind from 1950 on'] += 1
                continue
            if len(tkey) >= 8 and any(tkey in t for t in ours[dt[0]]):
                stats['composed already ours'] += 1
                continue
            if b and e_ and b != e_:
                span = (f'between {b[0]} and {e_[0]}' if b[0] != e_[0] else
                        f'from {when(b)[3:]} to {when(e_)[3:]}' if b[1] and e_[1] else when(e_))
            else:
                span = when(dt)
            d = f'{names(composers, 4)} {verb} {title}' + (f', {an(typ.lower())},' if typ else '') + \
                f' {"at" if named else "in"} {text} {span}, by its MusicBrainz entry.'
            e = dict(base, i='tpmc' + wid, l=f'{names(composers, 2)} {"composes" if verb == "composed" else "writes"} {short}',
                     y=dt[0], s=2, d=d, lo=lo, la=la, g=gs)
            if dt[1] and not (b and e_ and b != e_ and b[0] != e_[0]):
                e['m'] = dt[1]
                if dt[2]:
                    e['dd'] = dt[2]
            if town:
                e['loc'] = town
            wrote[dt[0]].append((rank, e, composers[0]))
    recs = []
    for by_year, cap, one, what in ((prem, YEAR_CAP, ONE_CAP, 'premieres'),
                                    (wrote, WROTE_CAP, ONE_WROTE, 'composed or written')):
        for y, rows in by_year.items():
            rows.sort(key=lambda r: r[0])
            n, took = collections.Counter(), 0
            for rank, e, who in rows:
                if took < cap and n[who] < one:
                    n[who] += 1
                    took += 1
                    recs.append(e)
            stats[what] += took
            stats[what + ' over the caps'] += len(rows) - took
    mc_of = {}
    for e in recs:
        k = (round(e['lo'], 1), round(e['la'], 1))
        if k not in mc_of:
            mc_of[k] = modern.near(e['lo'], e['la'])
        if mc_of[k]:
            e['mc'] = mc_of[k]
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    if '--report' in sys.argv:
        dec = collections.Counter(e['y'] // 50 * 50 for e in recs)
        print(sorted(dec.items()))
        for e in recs[:: max(1, len(recs) // 25)]:
            print(e['y'], e.get('m'), e.get('dd'), '|', e['l'], '|', e['d'], '|', e.get('loc'), e.get('mc'), e['g'])
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'source': 'MusicBrainz (musicbrainz.org) JSON data export, CC0, as '
                                       'tools/open_premieres.py reads it', 'events': recs},
                            ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'records;', ', '.join(f'{k} {v}' for k, v in stats.items()))


if __name__ == '__main__':
    main()
