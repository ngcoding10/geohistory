#!/usr/bin/env python3
"""Completions of large dams from the Global Dam Tracker (Zhang and Gu, Scientific Data, 2023; CC BY 4.0,
https://zenodo.org/records/7616852), fetched with tools/context/fetch_pages.py into DIR as gdat_zip.raw
(GDAT_data_v1.zip):

    python3 -I tools/open_dams.py DIR tools/curated/added/open_dams.json --data data [--report]

One record ('tp0…' with the database's feature number) for a dam with a whole completion year, a name and a
point: before 1900 every dam 15 m high or more; later those 60 m high or more, or with 200 MW of generating
capacity, or holding 1,000 million cubic metres; at most YEAR_CAP a year, the highest first. A dam is left out
where we already have a dam or a power station of its name in that year nearby.
"""
import collections
import json
import os
import re
import struct
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern                    # noqa: E402

YEAR_CAP = 25
URL = 'https://zenodo.org/records/7616852'
SRCN = 'Global Dam Tracker (Zhang and Gu, 2023)'


def table(zpath, member):
    z = zipfile.ZipFile(zpath)
    with z.open(member) as f:
        h = f.read(32)
        n, hl, rl = struct.unpack('<IHH', h[4:12])
        d = f.read(hl - 32)
        fields = []
        for i in range(0, len(d) - 1, 32):
            b = d[i:i + 32]
            if b[0] == 0x0d:
                break
            fields.append((b[:11].split(b'\0')[0].decode(), b[16]))
        for _ in range(n):
            r = f.read(rl)
            if len(r) < rl:
                break
            o, rec = 1, {}
            for name, size in fields:
                rec[name] = r[o:o + size].decode('utf-8', 'replace').strip()
                o += size
            yield rec


def num(v):
    try:
        return float(v)
    except ValueError:
        return None


def nice(name):
    name = ' '.join(name.split())
    if name.isupper():
        name = ' '.join(w if re.fullmatch(r'[IVX]+', w) else w.capitalize() for w in name.split())
        name = re.sub(r"(?<=[-'])([a-z])", lambda m: m.group(1).upper(), name)
    return name


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern = Modern(data)
    ours = collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if re.match(r'-?\d+_-?\d+\.json$', f):
            for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
                if e.get('lo') is not None and not e['i'].startswith('tp0'):
                    ours[e['y']].append((e['lo'], e['la'], e['l'].lower()))
    stats = collections.Counter()
    cand = collections.defaultdict(list)
    for r in table(os.path.join(src, 'gdat_zip.raw'), 'GDAT_data_v1/data/GDAT_v1_dams.dbf'):
        name = nice(r['Dam_Name'])
        m = re.fullmatch(r'(1[0-9]{3}|20[0-2][0-9])(\.0+)?', r['Year_Fin'])
        la, lo = num(r['Lat']), num(r['Long'])
        if not name or not m or la is None or lo is None or not (-90 <= la <= 90 and -180 <= lo <= 180):
            stats['no name, year or point'] += 1
            continue
        y = int(m.group(1))
        h, cap, vol = num(r['Height']), num(r['Capac']), num(r['Volume_Max'])
        big = (h or 0) >= 60 or (cap or 0) >= 200 or (vol or 0) >= 1000
        if not (big or (y < 1900 and (h or 0) >= 15)):
            stats['smaller dams'] += 1
            continue
        if re.search(r'\d{3,}|unnamed|unknown', name, re.I):
            stats['no proper name'] += 1
            continue
        word = max(re.findall(r'[a-zà-ÿ]+', name.lower()) or [''], key=len)
        if len(word) > 3 and any(abs(a[0] - lo) <= 0.5 and abs(a[1] - la) <= 0.5 and word in a[2]
                                 for yy in (y - 1, y, y + 1) for a in ours.get(yy, ())):
            stats['already ours'] += 1
            continue
        cand[y].append(((h or 0), (cap or 0), r['Feature_ID'], name, r, lo, la, h, cap, vol))
    recs = []
    for y, v in cand.items():
        v.sort(key=lambda a: (-a[0], -a[1], a[2]))
        stats['over the year cap'] += max(0, len(v) - YEAR_CAP)
        for _, _, fid, name, r, lo, la, h, cap, vol in v[:YEAR_CAP]:
            full = name if re.search(r'\b(dam|barrage|weir|dyke|dike|reservoir|represa|presa|barragem|staudamm|'
                                     r'talsperre|diga)\b', name, re.I) else name + ' Dam'
            facts = []
            if h:
                facts.append(f'{h:g} m high')
            if cap:
                facts.append(f'{cap:,.0f} MW')
            if vol and vol >= 1:
                facts.append(f'holding {vol:,.0f} million cubic metres')
            where = ', '.join(x for x in (nice(r['Admin1']), nice(r['Admin0'])) if x)
            river = nice(r['River'])
            purpose = '' if re.search(r'specified|other|^$', r['Main_P'], re.I) else r['Main_P']
            e = {'i': 'tp0' + fid, 'l': f'{full} completed', 'y': y, 't': 'economy',
                 's': 2 if (h or 0) >= 150 or (cap or 0) >= 2000 else 1, 'src': URL, 'srcn': SRCN, 'ds': 'CC BY 4.0',
                 'd': f'{full}' + (f' ({", ".join(facts)})' if facts else '') +
                      (f' on the {river}' if river and not re.search(r'\d', river) else '') +
                      (f' in {where}' if where else '') + f' was completed in {y}, according to the Global Dam '
                      f'Tracker' + (f'; its main purpose is given as {purpose.lower()}' if purpose else '') + '.',
                 'lo': round(lo, 3), 'la': round(la, 3), 'g': ['science']}
            mc = modern.near(lo, la)
            if mc:
                e['mc'] = mc
            recs.append(e)
    recs.sort(key=lambda e: (e['y'], e['i']))
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'source': 'Global Dam Tracker (Zhang and Gu, Scientific Data, 2023; CC BY 4.0), ' + URL +
                             ', as tools/open_dams.py reads it', 'events': recs}, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'dams;', dict(stats))
    if '--report' in sys.argv:
        print(sorted(collections.Counter(e['y'] // 50 * 50 for e in recs).items()))
        print(collections.Counter(e.get('mc') for e in recs).most_common(12))
        import random
        random.seed(3)
        for e in random.sample(recs, 8):
            print(e['y'], e['l'], '|', e['d'], '|', e['lo'], e['la'])


if __name__ == '__main__':
    main()
