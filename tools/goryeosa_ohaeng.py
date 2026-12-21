#!/usr/bin/env python3
"""The disasters of the treatise of the Five Elements (五行志) of the Goryeo-sa (高麗史, volumes 53 to 55), 918-1392,
from the text of Wikisource (public domain): floods, and heavy rains that drowned, swept away or brought a hill down;
killing frosts; hail that did harm; droughts; locusts and pests; famines; epidemics; storms that did harm; earthquakes;
landslides; and the eruptions off Jeju of 1002 and 1007.

The treatise lists the omens of the Five Elements by kind, a paragraph to a reign (○顯宗三年三月庚午，慶州地震。
十二月丁丑，慶州地震。四年二月壬午，…); the headings of its kinds on Wikisource (洪水, 雨雹, 旱, 蝗蟲, 饑饉, 病疫,
暴風, 地震…) are the editors'. A record is an entry of a disaster section whose words tell that disaster (a flood:
大水, 水溢, 漂沒…, not the well of 1186 that boiled over; an earthquake: 地震…). Its year is the year of the reign as
the annals (世家) count it, read by tools/goryeosa.py (忠肅王後三年, and the years after it in the paragraph: of the
second reign), its month the lunar month. Its place is the name at the head of the entry (慶州; 金、慶二州 → Geumju
and Gyeongju; 慶尙道安東界 → Andong), or after the weather it begins with (大雨，東京苻仁寺北山… → Gyeongju), or where
the hail or frost fell (雨雹于寧越縣) or the king was (幸白州燈巖寺，地大震), from the gazetteer of tools/goryeosa.py;
an entry that names no place is the capital's (Gaegyeong; Ganghwa in 1232-1270), as the treatise tells what the court
saw, and one that names a place we cannot tell (江南, the south; a county the gazetteer lacks) is left out.

Left out: the omens that are not disasters (colours, strange beasts and plants, rainbows, thunder, snow, fog, dust
rains, fires); at the capital, the droughts the entry tells nothing of but the prayers for rain (the treatise tells the
dry springs of most years by the rites; kept: 大旱, 久旱, rain that did not come for months, and famine or death after
it), and the heavy rains, hail and frosts it tells no harm of (隕霜，不殺草: no harm); anywhere, the winds that did
no harm (a whirlwind at a shrine, a royal parasol broken); the rocks that fell from Songak and the other hills by the
capital, which it tells as omens; and the disasters the annals (tools/goryeosa.py, ids tp1n…) or our other events
already tell (of the annals the same kind in the same year, of our other events a year off too, within 120 km).

Records fold by year, place and kind (the times more and the other places of a year in the description).

Output tools/curated/added/goryeosa_ohaeng.json, ids tp1f{year}x{n}.

    python3 tools/goryeosa_ohaeng.py --data data [--out FILE] [--annals FILE (the annals' records)]
"""
import collections
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import goryeosa as gr  # noqa: E402

TOOLS = os.path.dirname(os.path.abspath(__file__))
VOLS = (53, 54, 55)

# section → (kind, words the entry must have, words of harm needed at the capital (None: not needed))
HARM = r'漂|溺|沒|壞|毁|頹|圮|死|傷|害|殺|損|枯|拔|折|偃|飛|覆|仆|壓|大如|大者如|小者如'
SECTIONS = {
    '洪水': ('floods', r'大水|水[^，。]{0,2}(?:溢|漲|湧|涌|深)|漲|溢|漂|溺|洪水|潦|浸|沒', None),
    '大雨': ('floods', r'雨|水|潦', r'漂|溺|沒|壞|毁|頹|圮|死'),
    '霜': ('frost', r'霜', r'殺|害|傷|損|枯|死'),
    '雨雹': ('hail', r'雹|雨冰[^。]{0,8}大如', HARM),
    '旱': ('drought', r'旱|不雨|亢陽|暵', r'大旱|久旱|亢旱|旱甚|旱災|旱暵|自[^。]{0,8}不雨|不雨[^。]{0,4}[至于]|饑|飢|餓|死|相食|赤地'),
    '蝗蟲': ('locusts', r'蝗|螟|蟲', None),
    '螟': ('crop pests', r'螟|蟲', None),
    '饑饉': ('famine', r'饑|飢|餓|食', None),
    '病疫': ('epidemic', r'疫|癘', None),
    '暴風': ('a storm', r'風', r'拔|折(?:木|樹|大木)|發屋|毁|壞|頹|飛瓦|瓦皆飛|屋瓦|飛沙|走石|傷(?:禾|穀|稼|麻)|損禾|偃禾|'
                             r'死|溺|覆|仆|枯'),
    '地震': ('earthquake', r'地震|地動|地大震|地又震', None),
    '火山爆發與山崩': ('landslides', r'山崩|崩|頹', r'壓|死|毁|沒|漂|民家|人家|屋|廬'),
}
# the sections whose harm is needed wherever the entry is (a whirlwind at a shrine is an omen, not a storm)
HARM_EVERYWHERE = ('暴風',)
# harm the entry denies (隕霜，不殺草: frost fell but did not kill the grass)
NO_HARM = r'不(?:殺|傷|害|損|爲災|爲害)[^，。]{0,3}'
# a heavy rain that brought a hill down and drowned no one (大雨，九龍山頹): a landslide
RAIN_SLIDE = r'山[^，。]{0,6}(?:崩|頹)'
WATER_HARM = r'漂|溺|水深|大水|水[^，。]{0,2}(?:溢|漲)'
# the head of an entry that is the weather or the time, with the place in the clause after it (大雨，東京苻仁寺北山…)
WEATHER_HEAD = r'^[大暴驟疾風雨水雷電震雹霖潦夜晝凡二三四日以作]+$'
# hail or frost that fell on a place (雨雹于寧越縣; 雨冰于平州)
FELL_ON = r'^(?:大)?(?:雨|隕)(?:雹|霜|冰|土)于'
# regions too vague to place (江南: the south; 諸道: all the provinces)
VAGUE = r'^(?:諸道|諸州|州郡|州縣|郡縣|列郡|中外|外方|江南|兩界|南方|東南|西南|南道|北道|各道|八道|五道|三道|民間|國中|國內|境內)'
SECTION_EN = {'洪水': 'the floods', '大雨': 'the heavy rains', '霜': 'the frosts', '雨雹': 'the hail',
              '旱': 'the droughts', '蝗蟲': 'the locusts', '螟': 'the pests', '饑饉': 'the famines',
              '病疫': 'the epidemics', '暴風': 'the storms', '地震': 'the earthquakes',
              '火山爆發與山崩': 'the eruptions and landslides'}
LABEL = {'floods': 'Floods', 'frost': 'Frost kills the crops', 'hail': 'Hail', 'drought': 'Drought',
         'locusts': 'Locusts', 'crop pests': 'Pests eat the crops', 'famine': 'Famine', 'epidemic': 'Epidemic',
         'a storm': 'A storm', 'earthquake': 'Earthquake', 'landslides': 'A landslide'}
TYPE = {'epidemic': 'epidemic'}
# words our other events use for each kind
WORDS = {'floods': r'flood|rain|inundat', 'frost': r'frost', 'hail': r'hail', 'drought': r'drought',
         'locusts': r'locust', 'crop pests': r'pest|insect', 'famine': r'famine|starv', 'epidemic': r'epidemic|plague',
         'a storm': r'storm|typhoon|wind', 'earthquake': r'earthquake|quake', 'landslides': r'landslide|eruption'}
# the hills of the capital whose falling rocks the treatise tells as omens
CAPITAL_HILLS = r'松岳|松嶽|九龍山|五冠山|北山|南山|皇城|三角山|鵠嶺|子男山|龍岫山|進鳳山'
# the eruptions off Jeju (耽羅), told by hand
ERUPTIONS = [
    ('耽羅山開四孔', 'An eruption on Jeju (Tamna): four vents open and red water flows', 'eruption'),
    ('瑞山湧出海中', 'A volcanic island rises from the sea off Jeju (Tamna)', 'eruption'),
]
JEJU = (126.53, 33.50)
DATE_RE = re.compile(r'^(?:(?P<king>' + '|'.join(sorted(gr.KINGS, key=len, reverse=True)) + r'))?(?:(?P<later>後)?'
                     r'(?P<num>' + gr.NUM_RE + r')年)?(?P<month>' + gr.MONTH_RE + r')?(?P<day>' + gr.DAY_RE +
                     r')?(?P<lunar>朔|晦)?[，,]?')


def reign_years():
    """{king: {number of the year of the reign: [years AD]}} as the annals count them (two for the two reigns of
    忠肅王 and 忠惠王)."""
    years = collections.defaultdict(lambda: collections.defaultdict(set))
    for vol, king, y, num, month, s in gr.dated_sentences([]):
        if num:
            years[king][num].add(y)
    return years


def year_of(years, king, num, later):
    """The year AD of the year `num` of a reign (of the second reign with later), from the annals' count; or by the
    nearest year the annals count, for the few years they have no entries for."""
    ys = sorted(years[king].get(num, ()))
    if ys and (not later or len(ys) > 1):
        return ys[-1] if later else ys[0]
    pairs = [(n, max(v) if later else min(v)) for n, v in years[king].items() if not later or len(v) > 1]
    if not pairs:
        return None
    n, y = min(pairs, key=lambda p: abs(p[0] - num))
    return y + num - n


def items(text, log):
    """(section, king, num, later, month, text of the entry) of the disaster sections of a volume."""
    section = None
    for line in text.split('\n'):
        h = re.match(r'^====\s*(.+?)\s*====\s*$', line)
        if h:
            section = h.group(1)
            continue
        if re.match(r'^==', line):
            section = None
            continue
        if section not in SECTIONS or not line.startswith('○'):
            continue
        p = gr.strip_markup(re.sub(r'<ref[^>]*>.*?</ref>|<ref[^>]*/>', '', line[1:]))
        king, num, later, month, cur = None, None, False, None, None
        for s in gr.sentences(p):
            m = DATE_RE.match(s)
            if m.group('king'):
                king = m.group('king')
            if m.group('num'):                        # 忠惠王後二年…。四年四月: still of the second reign
                num, month = gr.cnum(m.group('num')) if m.group('num') != '元' else 1, None
                later = bool(m.group('later')) or (later and not m.group('king'))
            if m.group('month'):
                month = m.group('month')
            if m.group(0) and (m.group('num') or m.group('month') or m.group('day')):
                if cur:
                    yield cur
                if king is None or num is None:
                    log.append(f'{section}: no reign or year for {s[:30]}')
                    cur = None
                    continue
                cur = [section, king, num, later, month, s]
            elif cur:
                cur[5] += s                           # the rest of the entry (王以爲不祥，聚僧誦經，以禳之。)
        if cur:
            yield cur


def place_of(s, y):
    """(where (hanja, or None for the capital, or '?' for a place we cannot tell), other places named) at the head of
    an entry."""
    s = DATE_RE.sub('', s, count=1)
    s = re.sub(r'^(?:是月|是日|是歲|是夜|夜|又|亦|至是)，?', '', s)
    s = re.sub(r'^幸(?=[^，。]{1,4}(?:州|府|郡|縣))', '', s)    # 幸白州燈巖寺，地大震: where the king was
    s = re.sub(r'^自[^，。]{1,6}，?至于?[^，。]{1,6}，', '', s)    # 自三月，至七月，淸州以南大旱
    f = re.match(FELL_ON, s)
    if f:                                             # 雨雹于東、漳二州
        s = s[f.end():]
    s = gr.expand_short(s)
    w = gr.head_place(s)
    if not w and not f:                               # 大雨，東京苻仁寺北山，大水湧出
        cl = s.split('，')
        if len(cl) > 1 and re.match(WEATHER_HEAD, cl[0]):
            s = '，'.join(cl[1:])
            w = gr.head_place(s)
    if w == '是道':
        return '?', False                             # "this province": of a sentence the treatise does not have
    if not w:
        if re.match(r'^[^，。、]{1,4}?(?:州|府|郡|縣|鎭)', s) or re.match(VAGUE, s):
            return '?', False                         # a town we do not know (江陽郡 before it was added), or 江南
        return None, False
    rest = s[s.find(w) + len(w):] if w in s else s
    if w in gr.PROVINCE:                              # other provinces (楊廣、全羅、慶尙道)
        more = any(x in rest[:20] for x in list(gr.PROVINCE) + list(gr.PROVINCE_SHORT)
                   if gr.PROVINCE_SHORT.get(x, x) != w)
    else:                                             # other towns (金州、慶州; 慶州等處十九州; 京城及東京;
        clause = re.split('[，。]', rest)[0]          # 淸州以南), not other words (鹽州旱、饑)
        more = bool(re.search(r'等|諸|以南|以北|以東|以西', clause[:12])) or any(
            gr.place_key(x) or re.search(r'(?:州|府|郡|縣|鎭|道|界|城)$', x) for x in re.split('[、及與]', clause)[1:] if x)
    if w in ('松嶽', '松岳') or w in gr.CAPITAL_OLD:   # Gaegyeong by its name or its hill
        return (None if not 1232 <= y <= 1270 else '開京'), more
    return (None if w in gr.CAPITAL_NOW else w), more


def site(w, y):
    """(English, lon, lat, country) of a place of an entry, or the capital's for None."""
    if w is None:
        name, lon, lat, cc, _ = gr.capital_at(y)
        return gr.place_name('京城', y), lon, lat, cc
    if w in gr.PROVINCE:
        p = gr.PROVINCE[w]
        return gr.prov_en(w), p[1], p[2], p[3]
    hit = gr.locate([w], None)
    if not hit:
        return None
    return gr.place_name(w, y), hit[1], hit[2], hit[3]


def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[1], a[0], b[1], b[0]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def load_known(data, annals):
    """[(year, label, lon, lat)] of our events in Korea 900-1400: the annals' (tp1n), as tools/goryeosa.py writes them,
    and the others of data/ (not ours of an earlier run, tp1f)."""
    known = []
    if annals and os.path.exists(annals):
        with open(annals, encoding='utf-8') as f:
            known += [(e['y'], e['l'], e['lo'], e['la'], True) for e in json.load(f)['events']]
    if not data:
        return known
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < 900 or int(m.group(1)) > 1400:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []) + block.get('ongoing', []):
            i = str(e.get('i', ''))
            if re.match(r'tp1[fn]\d+x\d+$', i) or e.get('la') is None or e.get('lo') is None:
                continue
            if 900 <= (e.get('y') or 0) <= 1400 and gr.KOREA[0] <= e['la'] <= gr.KOREA[1] and \
                    gr.KOREA[2] <= e['lo'] <= gr.KOREA[3]:
                known.append((e['y'], e.get('l', ''), e['lo'], e['la'], False))
    return known


def known_as(r, known):
    """The label of a record of ours that tells the same: of the annals, the same kind in the same year (they count the
    years as the treatise does); of our other events, a year off too (but not for earthquakes); within 120 km."""
    for y, lab, lo, la, annals in known:
        if abs(y - r['y']) <= (0 if annals or r['kind'] == 'earthquake' else 1) and \
                re.search(WORDS[r['kind']], lab, re.I) and km((lo, la), (r['lon'], r['lat'])) <= 120:
            return lab
    return None


ORDINALS = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth', 'eleventh',
            'twelfth', 'thirteenth', 'fourteenth', 'fifteenth', 'sixteenth', 'seventeenth', 'eighteenth', 'nineteenth',
            'twentieth']


def ordinal(n):
    if n <= 20:
        return ORDINALS[n - 1]
    return f'{n}{"th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")}'


def month_num(m):
    """The order of a lunar month (閏三月 after 三月), 0 for none."""
    if not m:
        return 0
    n = m.lstrip('閏').rstrip('月')
    return (1 if n == '正' else gr.cnum(n)) + (0.5 if m.startswith('閏') else 0)


def reign_en(king, num, later, y):
    name = gr.KINGS[king][0]
    who = name if king in gr.BIOGRAPHY_BASE else f'King {name}'
    return f'the {ordinal(num)} year of {"the second reign of " if later else ""}{who} ({y})'


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else None
    out_path = (args[args.index('--out') + 1] if '--out' in args
                else os.path.join(TOOLS, 'curated', 'added', 'goryeosa_ohaeng.json'))
    annals = (args[args.index('--annals') + 1] if '--annals' in args
              else os.path.join(TOOLS, 'curated', 'added', 'goryeosa.json'))
    gr.load_unihan()
    years = reign_years()
    log, recs = [], []
    for vol in VOLS:
        for section, king, num, later, month, s in items(gr.get(vol), log):
            kind, words, harm = SECTIONS[section]
            y = year_of(years, king, num, later)
            if y is None:
                log.append(f'{king} {num}: no year')
                continue
            body = DATE_RE.sub('', s, count=1)
            hand = next((h for h in ERUPTIONS if h[0] in s), None)
            if hand:
                recs.append(dict(y=y, kind='eruption', label=hand[1], section=section, king=king, num=num,
                                 later=later, month=month, text=s, where='耽羅', more=False, en='Jeju (Tamna)',
                                 lon=JEJU[0], lat=JEJU[1], cc='KR'))
                continue
            if section == '火山爆發與山崩' and re.search(r'水[湧涌]|漂沒', body):
                kind, words, harm = 'floods', r'水', None   # 廣州渡迷寺山頂，水湧，漂沒人家
            if section in ('大雨', '洪水') and re.search(RAIN_SLIDE, body) and not re.search(WATER_HARM, body):
                kind, words = 'landslides', RAIN_SLIDE   # 大雨，九龍山頹
            if not re.search(words, body):
                log.append(f'{section}: not of its kind: {s[:40]}')
                continue
            w, more = place_of(s, y)
            if w == '?':
                log.append(f'{section}: no place we can tell: {s[:40]}')
                continue
            harmed = harm and re.search(harm, re.sub(NO_HARM, '', body))
            if harm and not harmed and (w is None or section in HARM_EVERYWHERE):
                log.append(f'{section}: no harm told{" at the capital" if w is None else ""}: {s[:40]}')
                continue
            if kind == 'landslides' and section == '火山爆發與山崩' and \
                    (w is None or re.search(CAPITAL_HILLS, body[:12])) and not re.search(harm, body):
                continue                              # rocks fallen from the hills of the capital: omens
            at = site(w, y)
            if not at:
                log.append(f'{section}: no site for {w}: {s[:40]}')
                continue
            label = None
            if kind == 'landslides' and section in ('大雨', '洪水') and '雨' in body:
                label = f'Heavy rains and a landslide in {at[0]}'
            recs.append(dict(y=y, kind=kind, label=label, section=section, king=king, num=num, later=later,
                             month=month, text=s, where=w, more=more, en=at[0], lon=at[1], lat=at[2], cc=at[3]))
    # fold by year, place and kind
    groups, order = {}, []
    for r in recs:
        key = (r['y'], r['en'], r['kind'])
        if key in groups:
            g = groups[key]
            g['again'] += 1
            g['more'] = g['more'] or r['more']
        else:
            groups[key] = dict(r, again=0)
            order.append(key)
    known = load_known(data, annals)
    final, dropped = [], collections.Counter()
    for key in order:
        r = groups[key]
        if r['kind'] != 'eruption' and known_as(r, known):
            dropped[r['kind']] += 1
            continue
        final.append(r)
    final.sort(key=lambda r: (r['y'], month_num(r['month'])))
    events = []
    for n, r in enumerate(final, 1):
        when = gr.month_en(r['month'])
        d = (f'Recorded in the Goryeo-sa (高麗史), the treatise of the Five Elements (五行志), under '
             f'{SECTION_EN[r["section"]]} ({r["section"]}): {reign_en(r["king"], r["num"], r["later"], r["y"])}'
             f'{", " + when if when else ""}: 「{gr.quote(r["text"])}」.')
        if r['again']:
            d += f' The treatise tells of it {"once" if r["again"] == 1 else str(r["again"]) + " times"} more that year.'
        if r['where'] is None and not r['more']:
            d += f' It names no place: the map puts it at {gr.capital_at(r["y"])[0]}, the capital then.'
        elif r['where'] in gr.PROVINCE:
            d += ' The map puts it at the middle of the province.'
        label = r['label'] or (f'{LABEL[r["kind"]]} in {r["en"]}' + (' and elsewhere' if r['more'] else ''))
        events.append({'i': f'tp1f{r["y"]}x{n}', 'l': label, 'y': r['y'], 't': TYPE.get(r['kind'], 'disaster'),
                       's': 1, 'src': gr.page_url(gr.vol_title(VOL_OF[r['section']])),
                       'srcn': 'Goryeo-sa, treatise of the Five Elements', 'ds': 'public domain', 'd': d,
                       'lo': r['lon'], 'la': r['lat'], 'ap': 1, 'mc': r['cc']})
    obj = {'source': ('the treatise of the Five Elements (五行志) of the Goryeo-sa (高麗史), volumes 53-55, the text of '
                      'Wikisource (public domain), as tools/goryeosa_ohaeng.py reads it'), 'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    if '--verbose' in args:
        print('\n'.join(log), file=sys.stderr)
    print(f'{len(recs)} entries, {len(order)} after folding, {sum(dropped.values())} already in our events '
          f'({dict(dropped)}); wrote {len(events)} events to {out_path}: '
          f'{dict(collections.Counter(e["l"].split(" in ")[0] for e in events).most_common())}', file=sys.stderr)


VOL_OF = {s: (53 if s in ('洪水', '霜', '雨雹') else 54 if s in ('大雨', '旱', '蝗蟲') else 55) for s in SECTIONS}

if __name__ == '__main__':
    main()
