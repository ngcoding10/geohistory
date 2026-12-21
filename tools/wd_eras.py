#!/usr/bin/env python3
"""The start of each era name (nengō, niánhào) of Japan, China and Korea, from Wikidata (CC0).

Japanese years were counted in era names that the court proclaimed and changed, from Taika (645) to Reiwa (2019);
Chinese and Korean courts did the same. Our events had one of the 250 Japanese eras (Kyōroku) and a few sentences of
the year articles about Chinese ones. Wikidata has the Japanese eras (Q24706) with their start dates, and 350 era
names of China, Korea and their neighbours (era name Q256408, Chinese era name Q845538, Korean era name Q698350,
Vietnamese era name Q2420465) with a start time.

    python3 tools/wd_eras.py [--data data]

Writes tools/curated/added/wd_eras.json ('tp1j…'): one record per era at the seat of the court that proclaimed it,
under politics. The seat is read from the era's dynasty, as its Wikidata country or English description names it
(Asuka, Nara, Kyoto and Tokyo for Japan, with the eras of the Southern Court of 1336 to 1392 at Yoshino; Chang'an,
Luoyang, Kaifeng, Hangzhou, Nanjing and Beijing for China by dynasty and date; Gyeongju for Silla, and so on); an
era whose dynasty is not named is left out. The text is Wikidata's description and the dates it gives. Eras our
events already have (by Wikidata item or English Wikipedia title) are left out.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOOLS, log, qid, short_desc, sparql   # noqa: E402

CLASSES = ['Q24706', 'Q256408', 'Q845538', 'Q698350', 'Q2420465']
MONTH = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
         'November', 'December']

ASUKA, NANIWA, NARA, KYOTO, TOKYO, YOSHINO = ((135.820, 34.470, 'Asuka'), (135.523, 34.679, 'Naniwa'),
                                              (135.795, 34.691, 'Nara'), (135.768, 35.011, 'Kyoto'),
                                              (139.753, 35.685, 'Tokyo'), (135.860, 34.366, 'Yoshino'))
# the eras of the Southern Court (Yoshino) during the division of the court, 1336 to 1392
SOUTH = {'Engen', 'Kōkoku', 'Shōhei', 'Kentoku', 'Bunchū', 'Tenju', 'Kōwa', 'Genchū'}

CHANGAN, LUOYANG, KAIFENG = (108.940, 34.341, "Chang'an"), (112.454, 34.619, 'Luoyang'), (114.307, 34.797, 'Kaifeng')
HANGZHOU, NANJING, BEIJING = (120.155, 30.274, 'Hangzhou'), (118.797, 32.060, 'Nanjing'), (116.397, 39.907, 'Beijing')
CHENGDU = (104.066, 30.573, 'Chengdu')


def china_seat(dyn, y):
    """The capital of a Chinese dynasty in a year (the seat of the court that proclaimed an era name)."""
    if dyn in ('western han', 'xin'):
        return CHANGAN
    if dyn == 'eastern han':
        return LUOYANG
    if dyn in ('han',):
        return CHANGAN if y < 25 else LUOYANG
    if dyn in ('cao wei', 'wei', 'western jin'):
        return LUOYANG
    if dyn in ('shu han',):
        return CHENGDU
    if dyn in ('eastern wu', 'eastern jin', 'liu song', 'southern qi', 'liang', 'chen'):
        return NANJING
    if dyn == 'wu zetian':
        return LUOYANG
    if dyn == 'tang':
        return LUOYANG if 690 <= y < 705 else CHANGAN
    if dyn == 'later jin' and y > 1500:     # Nurhaci's Later Jin: Hetu Ala, Liaoyang, then Mukden
        return (124.870, 41.680, 'Hetu Ala') if y < 1621 else (123.170, 41.270, 'Liaoyang') if y < 1625 \
            else (123.432, 41.805, 'Mukden')
    if dyn in ('northern song', 'later zhou', 'later jin', 'later han'):
        return KAIFENG
    if dyn == 'song':
        return KAIFENG if y < 1127 else HANGZHOU
    if dyn == 'southern song':
        return HANGZHOU
    if dyn == 'yuan':
        return BEIJING
    if dyn == 'ming':
        return NANJING if y < 1421 else BEIJING
    if dyn == 'qing':
        return BEIJING if y >= 1644 else (123.432, 41.805, 'Mukden')
    if dyn == 'western xia':
        return (106.231, 38.487, 'Xingqing')
    if dyn == 'liao':
        return (119.390, 43.980, 'Shangjing')
    if dyn == 'jin':        # the Jin of 266 to 420 (Luoyang, then Jiankang), or the Jurchen Jin of 1115 to 1234
        if y < 1000:
            return LUOYANG if y < 317 else NANJING
        return (126.960, 45.520, 'Huining') if y < 1153 else BEIJING if y < 1214 else KAIFENG
    if dyn == 'silla':
        return (129.212, 35.856, 'Gyeongju')
    if dyn == 'goryeo':
        return (126.554, 37.971, 'Kaesong')
    if dyn == 'joseon' or dyn == 'korean empire':
        return (126.978, 37.566, 'Seoul')
    if dyn == 'taebong':
        return (127.313, 38.147, 'Cheorwon')
    if dyn == 'balhae':
        return (129.470, 44.350, 'Sanggyeong')
    return None


DYNASTIES = ['western han', 'eastern han', 'shu han', 'cao wei', 'eastern wu', 'western jin', 'eastern jin', 'liu song',
             'southern qi', 'northern song', 'southern song', 'later zhou', 'later jin', 'later han', 'western xia',
             'wu zetian', 'korean empire', 'xin', 'tang', 'song', 'yuan', 'ming', 'qing', 'liao', 'jin', 'silla',
             'goryeo', 'joseon', 'taebong', 'balhae', 'han']


PLAIN = {'western xia', 'wu zetian', 'korean empire', 'silla', 'goryeo', 'joseon', 'taebong', 'balhae'}


def dynasty(country, desc):
    """The dynasty an era name belongs to: its Wikidata country, else a "... dynasty" its description names (or one
    of the realms whose names need no "dynasty": Silla, Balhae, Western Xia ...). "Era name of Yuan Shikai" is not
    the Yuan dynasty."""
    for text, need in ((country.lower(), False), (desc.lower(), True)):
        for d in DYNASTIES:
            tail = r'\s+dynasty' if need and d not in PLAIN else ''
            if re.search(r'\b' + re.escape(d) + tail + r'\b', text):
                return d
    return None


def japan_seat(name, y):
    if 1336 <= y < 1392 and name in SOUTH:
        return YOSHINO
    if y < 650:
        return NANIWA if y >= 645 else ASUKA
    if y < 710:
        return ASUKA
    if y < 784:
        return NARA
    if y < 1912:
        return KYOTO
    return TOKYO


def when(y, m, d):
    yt = f'{-y} BC' if y < 0 else (f'AD {y}' if y < 1000 else str(y))
    if m and d:
        return f'{d} {MONTH[m - 1]} {yt}'
    if m:
        return f'{MONTH[m - 1]} {yt}'
    return yt


def ours(data):
    qids, titles = set(), set()
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if e['i'].startswith('tp1j'):
                continue
            qids.update(re.findall(r'Q\d+', e['i']))
            if e.get('w'):
                titles.add(e['w'])
    return qids, titles


def main():
    data = sys.argv[sys.argv.index('--data') + 1] if '--data' in sys.argv else 'data'
    from build_events import to_date
    from open_data import Modern
    modern = Modern(data)
    vals = ' '.join('wd:' + c for c in CLASSES)
    rows = sparql(f"""SELECT ?i ?cls ?l ?d ?s ?sp ?sc ?e ?ep ?ec ?sl ?enwiki
  (GROUP_CONCAT(DISTINCT ?cL; SEPARATOR="|") AS ?country) WHERE {{
  VALUES ?cls {{ {vals} }} ?i wdt:P31 ?cls .
  ?i p:P580 ?st . ?st psv:P580 ?sv . ?sv wikibase:timeValue ?s ; wikibase:timePrecision ?sp ; wikibase:timeCalendarModel ?sc .
  ?st wikibase:rank ?rk . FILTER(?rk != wikibase:DeprecatedRank)
  ?i wikibase:sitelinks ?sl .
  OPTIONAL {{ ?i p:P582/psv:P582 ?ev . ?ev wikibase:timeValue ?e ; wikibase:timePrecision ?ep ; wikibase:timeCalendarModel ?ec }}
  OPTIONAL {{ ?i rdfs:label ?l FILTER(LANG(?l) = "en") }}
  OPTIONAL {{ ?i schema:description ?d FILTER(LANG(?d) = "en") }}
  OPTIONAL {{ ?w schema:about ?i ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?enwiki }}
  OPTIONAL {{ ?i wdt:P17 ?c . ?c rdfs:label ?cL FILTER(LANG(?cL) = "en") }}
}} GROUP BY ?i ?cls ?l ?d ?s ?sp ?sc ?e ?ep ?ec ?sl ?enwiki""")
    qids, titles = ours(data)
    best = {}
    for r in rows:
        k = qid(r['i'])
        dt = to_date(r['s'], int(r['sp']), qid(r['sc']))
        if not dt:
            continue
        old = best.get(k)
        if old is None or dt < old[1]:
            best[k] = (r, dt)
    stats, recs = {}, []

    def note(k):
        stats[k] = stats.get(k, 0) + 1
    for k, (r, (y, m, d, approx)) in sorted(best.items(), key=lambda kv: kv[1][1]):
        if k in qids or (r.get('enwiki') and r['enwiki'] in titles):
            note('ours already')
            continue
        name = (r.get('l') or '').strip()
        if not name or re.fullmatch(r'Q\d+', name):
            note('no English name')
            continue
        name = re.sub(r'\s*\([^)]*\)', '', name).strip()
        name = re.sub(r'\s+(era|Era|period)$', '', name)
        desc = (r.get('d') or '').strip()
        japan = qid(r['cls']) == 'Q24706' or 'japan' in desc.lower()
        if japan:
            seat = japan_seat(name, y)
            label = f'{name} era begins in Japan'
            what = 'the Southern Court' if seat == YOSHINO else 'the imperial court'
        else:
            dyn = dynasty(r.get('country') or '', desc)
            seat = china_seat(dyn, y) if dyn else None
            if not seat:
                note('no dynasty')
                continue
            realm = {'silla': 'Silla', 'goryeo': 'Goryeo', 'joseon': 'Joseon', 'korean empire': 'the Korean Empire',
                     'taebong': 'Taebong', 'balhae': 'Balhae', 'western xia': 'Western Xia', 'liao': 'the Liao',
                     'jin': 'the Jin', 'wu zetian': 'China (Wu Zetian)'}.get(dyn, f'{dyn.title()} China')
            label = f'{name} era begins in {realm}'
            what = 'its court'
        end = None
        if r.get('e'):
            end = to_date(r['e'], int(r['ep']), qid(r['ec']))
        text = (desc[0].upper() + desc[1:]).rstrip('.') + '.' if desc else ''
        if end and end[0] == y and not m:
            span = f'to {when(y, None, None)}'
        else:
            span = f'from {when(y, m, d)}' + (f' to {when(*end[:3])}' if end else '')
        said = str(abs(y)) in desc
        text += f' Shown at {seat[2]}, the seat of {what} at the time' + ('.' if said else f'; Wikidata dates the era {span}.')
        e = {'i': f'tp1j{k[1:]}', 'l': label, 'y': y, 't': 'politics', 's': max(1, int(r['sl']) // 3),
             'src': f'https://www.wikidata.org/wiki/{k}', 'srcn': 'Wikidata', 'ds': 'CC0', 'd': short_desc(text.strip()),
             'lo': seat[0], 'la': seat[1], 'loc': seat[2]}
        if m:
            e['m'] = m
            if d:
                e['dd'] = d
        if approx:
            e['ya'] = 1
        mc = modern.near(seat[0], seat[1])
        if mc:
            e['mc'] = mc
        if r.get('enwiki'):
            e['w'] = r['enwiki']
        recs.append(e)
        note('Japan' if japan else 'China, Korea and their neighbours')
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    doc = {'source': 'Wikidata (CC0), https://query.wikidata.org/, as tools/wd_eras.py reads it', 'events': recs}
    with open(os.path.join(TOOLS, 'curated', 'added', 'wd_eras.json'), 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    log(f'wd_eras.json: {len(recs)} records; ' + ', '.join(f'{k}: {v}' for k, v in sorted(stats.items())))


if __name__ == '__main__':
    main()
