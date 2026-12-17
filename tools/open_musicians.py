#!/usr/bin/env python3
"""Births and deaths of people, and the starts of groups, from MusicBrainz's JSON data export (CC0), fetched with
tools/context/fetch_pages.py: artist.tar.xz (mb_artist.raw, in ADIR), and area.tar.xz, place.tar.xz and
label.tar.xz (mb_area.raw, mb_place.raw, mb_label.raw, in DIR) of https://data.metabrainz.org/pub/musicbrainz/data/json-dumps/<date>/ :

    python3 -I tools/open_musicians.py ADIR DIR tools/curated/added/open_musicians.json --data data
            [--cache FILE] [--report]

Only the core data is read (names, kinds, dates, areas, relationships, disambiguation comments: CC0); tags,
genres, ratings and annotations, which have another licence, are not. --cache keeps the few fields used of each
artist in FILE (the export is 18 GB unpacked) and reads them from there the next time.

Who is taken: artists with a link to a Wikidata item, a begin or end date and a begin or end area that is a town
we can place. To keep a year readable the number of relationships MusicBrainz records for the artist decides:
everyone born before 1900; later people with PERSON_RELS relationships or more; groups with GROUP_RELS or more;
and never more than YEAR_CAP births, deaths or groups in one year (those with the most relationships first).
A birth ('tpmb…') or death ('tpmd…') is left out where we have that person's (our 'bQ…'/'dQ…' records, by the
Wikidata item). A group's start is 'tpmg…'; the start of a record label or music publisher that has a
Wikidata link is 'tpml…'. MusicBrainz also lists people who are not musicians (poets whose
words were set, actors on recordings): a record gets the music topic only where the entry's relationships are a
musician's (composing, performing, conducting, producing, a band), and another topic where the entry's own
comment names the trade.

Where: the area's town, from tools/curated/places_us.json (with the state) or places_ne.json and our gazetteer
(with the country), under its English name in MusicBrainz where it has one; failing those, the middle of the
coordinates MusicBrainz gives the places (venues, studios …) of that area. A district is placed at its town.
An area that is a country, a state or a county is not a place to put a marker, so those are left out.
"""
import collections
import datetime
import json
import os
import re
import statistics
import sys
import tarfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern, date_text                 # noqa: E402
from open_more import Towns, key, STATES                # noqa: E402
from open_music import lines, ymd, names, clean         # noqa: E402

PERSON_RELS, GROUP_RELS, YEAR_CAP = 60, 60, 120
TOWN = ('City', 'Municipality', 'District')
# areas MusicBrainz files as a subdivision or a country that are one city: the town's name in our lists
CITY_AREA = {'Tokyo': 'Tokyo', 'Washington, D.C.': 'Washington', 'Hong Kong': 'Hong Kong', 'Singapore': 'Singapore',
             'İstanbul': 'Istanbul', 'Berlin': 'Berlin', 'Hamburg': 'Hamburg', 'Bremen': 'Bremen', 'Wien': 'Vienna',
             'Moscow': 'Moscow', 'Saint Petersburg': 'Saint Petersburg', 'Beijing': 'Beijing', 'Shanghai': 'Shanghai',
             'Seoul': 'Seoul', 'Jakarta': 'Jakarta', 'Mexico City': 'Mexico City', 'Kyiv': 'Kyiv', 'Praha': 'Prague',
             'Budapest': 'Budapest', 'București': 'Bucharest', 'Oslo': 'Oslo', 'Bangkok': 'Bangkok',
             'London': 'London', 'Greater London': 'London', 'Buenos Aires': 'Buenos Aires', 'Monaco': 'Monaco'}
ALIAS = {'Kingston upon Hull': 'Hull'}
HOME = {'GB-ENG': 'England', 'GB-SCT': 'Scotland', 'GB-WLS': 'Wales', 'GB-NIR': 'Northern Ireland'}
ROLES = (('composer', 'composer'), ('conductor', 'conductor'), ('lyricist', 'lyricist'), ('librettist', 'librettist'),
         ('writer', 'songwriter'), ('producer', 'producer'))
PLAYER = {'piano': 'pianist', 'guitar': 'guitarist', 'violin': 'violinist', 'drums (drum set)': 'drummer',
          'organ': 'organist', 'cello': 'cellist', 'trumpet': 'trumpeter', 'saxophone': 'saxophonist',
          'flute': 'flautist', 'bass guitar': 'bassist', 'electric guitar': 'guitarist', 'harp': 'harpist',
          'acoustic guitar': 'guitarist', 'electric bass guitar': 'bassist', 'double bass': 'double bass player',
          'clarinet': 'clarinettist', 'trombone': 'trombonist', 'harpsichord': 'harpsichordist',
          'keyboard': 'keyboard player', 'lute': 'lutenist', 'oboe': 'oboist', 'tenor saxophone': 'saxophonist',
          'alto saxophone': 'saxophonist', 'banjo': 'banjo player', 'accordion': 'accordionist',
          'harmonica': 'harmonica player', 'viola': 'violist', 'percussion': 'percussionist'}
VOICE = ('vocals', 'lead vocals', 'background vocals', 'soprano vocals', 'tenor vocals', 'baritone vocals',
         'bass vocals', 'alto vocals', 'mezzo-soprano vocals', 'contralto vocals', 'bass-baritone vocals',
         'countertenor vocals', 'spoken vocals', 'rap', 'choir vocals', 'additional vocals', 'other vocals')


def compact(path):
    """The fields used of each artist with a Wikidata link, a date and an area."""
    for a in lines(path, 'artist'):
        ls = a.get('life-span') or {}
        if a.get('type') not in ('Person', 'Group', 'Orchestra', 'Choir') or not (ls.get('begin') or ls.get('end')):
            continue
        if not (a.get('begin-area') or a.get('end-area')):
            continue
        rels = a.get('relations') or []
        q = [r['url']['resource'].rsplit('/', 1)[-1] for r in rels if r.get('type') == 'wikidata' and r.get('url')]
        if not q:
            continue
        rt, inst, bands, members = collections.Counter(), collections.Counter(), [], []
        for r in rels:
            tt = r.get('target-type')
            rt[f"{r.get('type')}>{tt}"] += 1
            if r.get('type') in ('instrument', 'vocal', 'member of band'):
                for at in r.get('attributes') or []:
                    inst[at] += 1
                if r.get('type') == 'vocal' and not r.get('attributes'):
                    inst['vocals'] += 1
            if r.get('type') == 'member of band' and tt == 'artist' and r.get('artist'):
                (bands if r.get('direction') == 'forward' else members).append(r['artist']['name'])
        ar = lambda x: {'id': x['id'], 'name': x['name']} if x else None      # noqa: E731
        yield {'id': a['id'], 'name': a['name'], 'sort': a.get('sort-name'), 'type': a['type'],
               'gender': a.get('gender'), 'dis': a.get('disambiguation'), 'b': ls.get('begin'), 'e': ls.get('end'),
               'ended': ls.get('ended'), 'ba': ar(a.get('begin-area')), 'ea': ar(a.get('end-area')),
               'area': ar(a.get('area')), 'cc': a.get('country'), 'q': q, 'nrel': len(rels),
               'rt': dict(rt.most_common(25)), 'inst': dict(inst.most_common(6)), 'bands': bands[:8],
               'members': members[:12], 'nalias': len(a.get('aliases') or [])}


class Areas:
    def __init__(self, src, data):
        self.a = {}
        for a in lines(os.path.join(src, 'mb_area.raw'), 'area'):
            en = [x['name'] for x in a.get('aliases') or [] if x.get('locale') == 'en' and x.get('primary')]
            other = [x['name'] for x in a.get('aliases') or [] if x.get('locale') == 'en' and not x.get('primary')]
            up = [r['area']['id'] for r in a.get('relations') or []
                  if r.get('type') == 'part of' and r.get('direction') == 'backward' and r.get('area')]
            self.a[a['id']] = (clean(a['name']), a.get('type'), (a.get('iso-3166-1-codes') or [None])[0],
                               (a.get('iso-3166-2-codes') or [None])[0], up, [clean(x) for x in en + other])
        pts = collections.defaultdict(list)
        for p in lines(os.path.join(src, 'mb_place.raw'), 'place'):
            c = p.get('coordinates') or {}
            if c.get('longitude') is None or c.get('latitude') is None or not p.get('area'):
                continue
            lo, la = float(c['longitude']), float(c['latitude'])
            if -180 <= lo <= 180 and -90 <= la <= 90 and not (lo == 0 and la == 0):
                pts[p['area']['id']].append((lo, la))
        self.mid = {}
        for k, v in pts.items():
            lo, la = statistics.median(x[0] for x in v), statistics.median(x[1] for x in v)
            if all(abs(x[0] - lo) < 0.5 and abs(x[1] - la) < 0.5 for x in v):     # one town, not a region
                self.mid[k] = (lo, la)
        self.towns = Towns(data)
        self.us = collections.defaultdict(list)
        here = os.path.dirname(os.path.abspath(__file__))
        for city, st, lo, la, pop in json.load(open(os.path.join(here, 'curated', 'places_us.json'),
                                                    encoding='utf-8'))['places']:
            self.us[(re.sub(r'^saint ', 'st ', key(city)), st)].append((pop or 0, lo, la))
        for v in self.us.values():
            v.sort(reverse=True)
        self.cname = {}
        for a in self.a.values():
            if a[1] == 'Country' and a[2]:
                self.cname[a[2]] = a[0]
        self.memo = {}

    def above(self, aid):
        """(country code, subdivision code, the town a district is part of) from the areas above this one."""
        iso = sub = town = home = None
        seen, todo = set(), [aid]
        while todo:
            x = todo.pop(0)
            if x in seen or x not in self.a:
                continue
            seen.add(x)
            name, typ, i1, i2, up, en = self.a[x]
            iso = iso or i1
            sub = sub or i2
            home = home or (i2 if i2 in HOME else None)
            if x != aid and typ in ('City', 'Municipality') and not town:
                town = x
            todo.extend(up)
        return iso, home or sub, town

    def point(self, aid):
        """(text for 'in …', lon, lat, short name) or None."""
        if aid not in self.memo:
            self.memo[aid] = self._point(aid)
        return self.memo[aid]

    def _point(self, aid):
        if aid not in self.a:
            return None
        name, typ, i1, i2, up, en = self.a[aid]
        iso, sub, town = self.above(aid)
        if not iso:
            return None
        shown = en[0] if en else name
        if typ not in TOWN:
            if name not in CITY_AREA or typ not in ('Subdivision', 'Country'):
                return None
            tries = [(aid, [CITY_AREA[name]])]
        else:
            tries = [(aid, [shown, name] + en + ([ALIAS[name]] if name in ALIAS else []))]
        if typ == 'District' and not town:
            # a borough of a city that MusicBrainz files as a subdivision (London, Tokyo, Berlin …)
            town = next((u for u in up if u in self.a and self.a[u][0] in CITY_AREA
                         and self.a[u][1] == 'Subdivision'), None)
            if not town:
                return None
            t = self.a[town]
            tries.append((town, [CITY_AREA[t[0]]]))
        elif typ == 'District':
            t = self.a[town]
            tries.append((town, [t[5][0] if t[5] else t[0], t[0]] + t[5]))
        got = None
        for which, ns in tries:
            for n in dict.fromkeys(ns):
                if iso == 'US' and sub and sub.startswith('US-'):
                    k = re.sub(r'^saint ', 'st ', key(n))
                    k = {'new york': 'new york city'}.get(k, k) if sub == 'US-NY' else k
                    k = 'washington' if sub == 'US-DC' else k
                    v = self.us.get((k, sub[3:]))
                    got = (v[0][1], v[0][2]) if v else None
                else:
                    got = self.towns.point(n, iso)
                if got:
                    break
            got = got or self.mid.get(which)
            if got:
                break
        if not got:
            return None
        if typ == 'District' and town:
            t = self.a[town]
            shown = f'{shown}, {CITY_AREA.get(t[0]) or (t[5][0] if t[5] else t[0])}'
        if iso == 'US' and sub == 'US-DC':
            tail = ''
        elif iso == 'US' and sub and sub.startswith('US-') and sub[3:] in STATES:
            tail = STATES[sub[3:]]
        elif sub in HOME:
            tail = HOME[sub]
        else:
            tail = self.cname.get(iso, '')
            if tail.startswith(('United ', 'Netherlands', 'Philippines', 'Czech Republic', 'Bahamas')):
                tail = 'the ' + tail
        text = shown if not tail or key(tail) in key(shown) else f'{shown}, {tail}'
        return text, round(got[0], 3), round(got[1], 3), shown.split(',')[0]


def role(a):
    """What the entry's relationships say the person does, or its own comment."""
    if a.get('dis'):
        return clean(a['dis'])
    rt = collections.Counter()
    for k, n in (a.get('rt') or {}).items():
        rt[k.split('>')[0]] += n
    out = [word for rel, word in ROLES if rt.get(rel, 0) >= 3][:2]
    inst = a.get('inst') or {}
    if sum(n for k, n in inst.items() if k in VOICE) >= 3 and 'singer' not in out:
        out.append('singer')
    top = [k for k, n in sorted(inst.items(), key=lambda kv: -kv[1]) if k in PLAYER and n >= 3]
    if top and len(out) < 3:
        out.append(PLAYER[top[0]])
    out = out[:3]
    return out[0] if len(out) == 1 else ', '.join(out[:-1]) + ' and ' + out[-1] if out else ''


MUSIC = ('composer', 'conductor', 'vocal', 'instrument', 'performer', 'member of band', 'arranger', 'producer',
         'main performer', 'remixer', 'lyricist', 'writer', 'librettist', 'orchestrator', 'mix', 'recording',
         'instrument arranger', 'vocal arranger', 'chorus master', 'concertmaster', 'guest performer', 'support act')
WORDS = (('screen', r'\b(actor|actress|film|director|filmmaker|television|tv|screenwriter|comedian)\b'),
         ('books', r'\b(poet|novelist|author|writer|playwright|dramatist|journalist|philosopher)\b'),
         ('stage', r'\b(playwright|dramatist|dancer|choreographer|ballet|theatre|theater)\b'),
         ('art', r'\b(painter|sculptor|illustrator|photographer|architect)\b'),
         ('science', r'\b(scientist|physicist|chemist|mathematician|astronomer|biologist|inventor)\b'),
         ('sport', r'\b(footballer|athlete|boxer|wrestler|cricketer|basketball|baseball|tennis)\b'))


def topics(a):
    """Music where the entry's relationships are a musician's; other topics where its own comment names them."""
    kinds = {k.split('>')[0] for k in (a.get('rt') or {})}
    g = ['music'] if a['type'] != 'Person' or kinds & set(MUSIC) else []
    dis = (a.get('dis') or '').lower()
    for t, pat in WORDS:
        if re.search(pat, dis) and t not in g:
            g.append(t)
    return g


def when(dt):
    y, m, d = dt
    return f'on {date_text(y, m, d)}' if m and d else f'in {datetime.date(y, m, 1).strftime("%B")} {y}' if m else f'in {y}'


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    adir, src, out = args[0], args[1], args[2]
    data = sys.argv[sys.argv.index('--data') + 1]
    cache = sys.argv[sys.argv.index('--cache') + 1] if '--cache' in sys.argv else None
    if cache and os.path.exists(cache):
        arts = (json.loads(x) for x in open(cache, encoding='utf-8'))
    else:
        arts = list(compact(os.path.join(adir, 'mb_artist.raw')))
        if cache:
            with open(cache, 'w', encoding='utf-8') as fh:
                for a in arts:
                    fh.write(json.dumps(a, ensure_ascii=False) + '\n')
    url = json.load(open(os.path.join(adir, 'mb_artist.meta.json'), encoding='utf-8'))['url']
    base = {'srcn': 'MusicBrainz (musicbrainz.org), data export', 'ds': 'CC0', 'src': url}
    modern, areas = Modern(data), Areas(src, data)
    today = datetime.date.today()
    ours = set()
    ed = os.path.join(data, 'events')
    for f in os.listdir(ed):
        if re.match(r'-?\d+_-?\d+\.json$', f):
            for e in json.load(open(os.path.join(ed, f), encoding='utf-8'))['events']:
                if re.match(r'[bd]Q\d+$', e['i']):
                    ours.add(e['i'])
    mc_of = {}

    def mc(lo, la):
        k = (round(lo, 1), round(la, 1))
        if k not in mc_of:
            mc_of[k] = modern.near(lo, la)
        return mc_of[k]

    pool = collections.defaultdict(list)       # (kind, year) -> [(rels, record)]
    stats, seen, noplace = collections.Counter(), set(), collections.Counter()
    for a in sorted(arts, key=lambda a: -a['nrel']):
        name = clean(a['name'])
        if not re.search(r'[A-Za-zÀ-ɏ]', name) and re.search(r'[A-Za-z]', a.get('sort') or ''):
            # a name in another script: the Latin sort name, turned from 'Family, Given' to 'Given Family'
            latin = clean(a['sort'])
            if a['type'] == 'Person' and latin.count(',') == 1:
                latin = ' '.join(x.strip() for x in reversed(latin.split(',')))
            name = f'{latin} ({name})'
        b, e = ymd(a.get('b')), ymd(a.get('e'))
        if b and (b[0], b[1] or 1, b[2] or 1) > (today.year, today.month, today.day):
            b = None
        if e and ((e[0], e[1] or 1, e[2] or 1) > (today.year, today.month, today.day) or (b and e[0] < b[0])):
            e = None
        q = a['q'][0]
        if not name or not re.fullmatch(r'Q\d+', q):
            continue
        person = a['type'] == 'Person'
        if person and b and e and e[0] - b[0] > 110:
            stats['dates more than 110 years apart'] += 1
            continue
        what = role(a)
        jobs = []
        if person:
            if b and a.get('ba') and (b[0] < 1900 or a['nrel'] >= PERSON_RELS):
                jobs.append(('birth', b, a['ba'], 'tpmb', 'b' + q))
            if e and a.get('ea') and ((b and b[0] < 1900) or e[0] < 1960 or a['nrel'] >= PERSON_RELS):
                jobs.append(('death', e, a['ea'], 'tpmd', 'd' + q))
        elif b and a.get('ba') and (b[0] < 1900 or a['nrel'] >= GROUP_RELS):
            jobs.append(('group', b, a['ba'], 'tpmg', None))
        for kind, dt, area, pre, oid in jobs:
            if oid and oid in ours:
                stats[kind + ' already ours'] += 1
                continue
            if (kind, q) in seen:
                continue
            pt = areas.point(area['id'])
            if not pt:
                stats[kind + ' with no town'] += 1
                noplace[area['name']] += 1
                continue
            seen.add((kind, q))
            where, lo, la, short = pt
            wtext = f' ({what})' if what else ''
            if kind == 'birth':
                label = f'Birth of {name}'
                text = f'{name}{wtext} was born in {where} {when(dt)}, according to MusicBrainz'
                text += f'; died in {e[0]}.' if e else '.'
                typ = 'birth'
            elif kind == 'death':
                label = f'Death of {name}'
                text = f'{name}{wtext} died in {where} {when(dt)}, according to MusicBrainz'
                text += f'; born in {b[0]}.' if b else '.'
                typ = 'death'
            else:
                noun = {'Group': 'group', 'Orchestra': 'orchestra', 'Choir': 'choir'}[a['type']]
                verb = 'formed' if noun == 'group' else 'founded'
                label = f'{name} {verb} ({short})'
                text = f'{name}{wtext}, a {noun} in MusicBrainz, was {verb} in {where} {when(dt)}.'
                mem = names([clean(x) for x in a.get('members') or []], 6)
                if mem:
                    text += f' Members it names: {mem}.'
                typ = 'culture'
            if kind != 'group':
                bands = names([clean(x) for x in a.get('bands') or []], 3)
                if bands:
                    text += f' MusicBrainz lists {"her" if a.get("gender") == "Female" else "him" if a.get("gender") == "Male" else "them"} as a member of {bands}.'
            rec = dict(base, i=pre + a['id'].replace('-', '')[:16], l=label, y=dt[0], t=typ,
                       s=2 if a['nrel'] >= 400 else 1, d=text, lo=lo, la=la, ap=1, loc=short)
            g = topics(a)
            if g:
                rec['g'] = g
            if dt[1]:
                rec['m'] = dt[1]
                if dt[2]:
                    rec['dd'] = dt[2]
            c = mc(lo, la)
            if c:
                rec['mc'] = c
            pool[(kind, dt[0])].append((a['nrel'], rec))
    # record labels and music publishers with a start date and a town ('tpml…')
    lf = os.path.join(src, 'mb_label.raw')
    kinds = {'Original Production': 'a label', 'Production': 'a label', 'Imprint': 'a label imprint',
             'Publisher': 'a publisher', 'Holding': 'a holding company of labels', 'Manufacturer': 'a manufacturer',
             'Distributor': 'a distributor', 'Reissue Production': 'a reissue label',
             'Broadcaster': 'a broadcaster', None: 'a label'}
    lurl = json.load(open(os.path.join(src, 'mb_label.meta.json'), encoding='utf-8'))['url'] if os.path.exists(lf) else ''
    for a in (lines(lf, 'label') if os.path.exists(lf) else ()):
        dt = ymd((a.get('life-span') or {}).get('begin'))
        rels = a.get('relations') or []
        if not dt or not a.get('area') or a.get('type') not in kinds or dt[0] < 1400 or \
                (dt[0], dt[1] or 1, dt[2] or 1) > (today.year, today.month, today.day) or \
                not any(r.get('type') == 'wikidata' for r in rels):
            continue
        pt = areas.point(a['area']['id'])
        if not pt:
            stats['label with no town'] += 1
            continue
        where, lo, la, short = pt
        name, noun = clean(a['name']), kinds[a.get('type')]
        dis = clean(a.get('disambiguation') or '')
        rec = dict(base, src=lurl, i='tpml' + a['id'].replace('-', '')[:16], l=f'{name} founded ({short})', y=dt[0],
                   t='founding', s=1, lo=lo, la=la, ap=1, loc=short, g=['music'],
                   d=f'{name}' + (f' ({dis})' if dis else '') + f', which MusicBrainz lists as {noun}, started in {where} '
                     f'{when(dt)}.')
        if dt[1]:
            rec['m'] = dt[1]
            if dt[2]:
                rec['dd'] = dt[2]
        c = mc(lo, la)
        if c:
            rec['mc'] = c
        pool[('label', dt[0])].append((len(rels), rec))
    recs = []
    for (kind, y), v in pool.items():
        v.sort(key=lambda x: -x[0])
        stats[kind + ' over the year cap'] += max(0, len(v) - YEAR_CAP)
        recs.extend(r for n, r in v[:YEAR_CAP])
    ids = collections.Counter(r['i'] for r in recs)
    recs = [r for r in recs if ids[r['i']] == 1]
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'source': 'MusicBrainz JSON data export (CC0), ' + url +
                             ', as tools/open_musicians.py reads it', 'events': recs}, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'records;', dict(collections.Counter(r['i'][:4] for r in recs)), dict(stats))
    if '--report' in sys.argv:
        era = collections.Counter((r['i'][3], r['y'] // 100 * 100 if r['y'] < 1900 else r['y'] // 20 * 20) for r in recs)
        print(sorted(era.items()))
        print('no town:', noplace.most_common(40))
        print('largest years:', collections.Counter(r['y'] for r in recs).most_common(5))
        print(collections.Counter(r.get('mc') for r in recs).most_common(20))


if __name__ == '__main__':
    main()
