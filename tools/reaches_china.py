#!/usr/bin/env python3
"""Famines, epidemics, locusts, great floods and droughts in China, 1368 to 1911, from the REACHES database.

REACHES (Reconstructed East Asian Climate Historical Encoded Series; Wang, Lin, Liao and others, "Construction of
the REACHES climate database based on historical documents of China", Scientific Data 5, 180288, 2018,
doi:10.1038/sdata.2018.288) codes the records of weather and its effects quoted in Zhang De'er's Compendium of
Chinese Meteorological Records of the Last 3,000 Years (2004, 2013): 148,132 dated records from local gazetteers,
official histories and private notes, 1368 to 1911, each at a county of 1987 (the point of its seat) or, for a
report about a whole province, at the provincial capital. NOAA's World Data Service for Paleoclimatology keeps it
(https://www.ncei.noaa.gov/access/paleo-search/study/23410): free to download, citing the study.

    python3 -I tools/reaches_china.py PATH/noaa-reaches-vol234.xlsx [--data data]

(the workbook is https://www.ncei.noaa.gov/pub/data/paleo/historical/asia/china/reaches/noaa-reaches-vol234.xlsx;
openpyxl reads it). Writes tools/curated/added/reaches_china.json ('tp2c…'):

  - one disaster record per province and year with famine in a county or more, locusts in 2 or more, great floods
    (大水, 洪水 and the other words of the heavy degree, or a heavy magnitude) or a great drought (大旱 …) in 3 or
    more, or a flood from the sea (海溢, 海潮 …): "Famine and locusts in Shandong". The description gives each
    kind with its counties, by today's names, and what the same records add: people eating one another (人相食),
    deaths, flight, the sale of people, relief, abandoned villages;
  - one epidemic record per province and year with an epidemic (瘟疫, 大疫, plague, cholera, smallpox …).
A record that a hazard did not happen (magnitude 8) does not count. The point is the county nearest the middle of
the counties named (an approximate place unless there is one). Province names are today's; county names are those
of Wikidata's items for today's counties at the county's point, matched by name (traditional or simplified
characters) and left out where no name matches.
The database holds what the surviving texts say: there are few local gazetteers before 1500 and in the west, and
one bad year may be reported by many counties or by few.
"""
import collections
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOOLS, sparql                                 # noqa: E402
from open_data import Modern                                     # noqa: E402

OUT = os.path.join(TOOLS, 'curated', 'added', 'reaches_china.json')
SRC = 'https://www.ncei.noaa.gov/access/paleo-search/study/23410'
SRCN = 'REACHES Chinese Historical Climate Database (Wang et al. 2018), at NOAA\'s World Data Service for Paleoclimatology'
DS = 'free to download and use, citing the study'
SOURCE = ('REACHES Chinese Historical Climate Database, Wang et al., Scientific Data 5, 180288 (2018), '
          'doi:10.1038/sdata.2018.288, from NOAA\'s World Data Service for Paleoclimatology (' + SRC + '), '
          'noaa-reaches-vol234.xlsx, as tools/reaches_china.py reads it')

# provinces of 1987 as REACHES names them, in a fixed order (the order gives the ids)
PROVINCES = [('北京市', 'Beijing'), ('天津市', 'Tianjin'), ('河北省', 'Hebei'), ('山西省', 'Shanxi'),
             ('內蒙古自治區', 'Inner Mongolia'), ('遼寧省', 'Liaoning'), ('吉林省', 'Jilin'), ('黑龍江省', 'Heilongjiang'),
             ('上海市', 'Shanghai'), ('江蘇省', 'Jiangsu'), ('浙江省', 'Zhejiang'), ('安徽省', 'Anhui'),
             ('福建省', 'Fujian'), ('江西省', 'Jiangxi'), ('山東省', 'Shandong'), ('河南省', 'Henan'),
             ('湖北省', 'Hubei'), ('湖南省', 'Hunan'), ('廣東省', 'Guangdong'), ('廣西壯族自治區', 'Guangxi'),
             ('海南省', 'Hainan'), ('重慶市', 'Chongqing'), ('四川省', 'Sichuan'), ('貴州省', 'Guizhou'),
             ('雲南省', 'Yunnan'), ('西藏自治區', 'Tibet'), ('陝西省', 'Shaanxi'), ('甘肅省', 'Gansu'),
             ('青海省', 'Qinghai'), ('寧夏回族自治區', 'Ningxia'), ('新疆維吾爾自治區', 'Xinjiang'), ('臺灣省', 'Taiwan')]
PROV = dict(PROVINCES)
PCODE = {p: i for i, (p, _) in enumerate(PROVINCES)}
CITIES = {'Beijing', 'Tianjin', 'Shanghai', 'Chongqing'}      # a city with its counties: "in the Beijing area"
# Taiwan's counties are not in the gazetteer query (it asks for the counties of the People's Republic)
TAIWAN = {'澎湖縣': 'Penghu', '臺南市': 'Tainan', '苗栗縣': 'Miaoli', '嘉義縣': 'Chiayi', '高雄縣': 'Kaohsiung',
          '彰化縣': 'Changhua', '新竹縣': 'Hsinchu', '雲林縣': 'Yunlin', '宜蘭縣': 'Yilan', '臺東市': 'Taitung',
          '臺北市': 'Taipei', '屏東縣': 'Pingtung', '基隆市': 'Keelung'}

# Wikidata's county-level units of China (county, county-level city, district, prefecture-level city, autonomous
# county, banner, former county, directly administered and sub-prefectural cities) with a point
GAZETTEER = '''SELECT ?i ?c ?coord ?en ?zh ?hant ?tw ?hk WHERE {
 VALUES ?c { wd:Q1289426 wd:Q1070990 wd:Q1065118 wd:Q748149 wd:Q1336099 wd:Q806869 wd:Q28739697 wd:Q18657584 wd:Q1044880 }
 ?i wdt:P31 ?c ; wdt:P625 ?coord .
 OPTIONAL { ?i rdfs:label ?en FILTER(LANG(?en) = "en") }
 OPTIONAL { ?i rdfs:label ?zh FILTER(LANG(?zh) = "zh") }
 OPTIONAL { ?i rdfs:label ?hant FILTER(LANG(?hant) = "zh-hant") }
 OPTIONAL { ?i rdfs:label ?tw FILTER(LANG(?tw) = "zh-tw") }
 OPTIONAL { ?i rdfs:label ?hk FILTER(LANG(?hk) = "zh-hk") }
}'''
SUFFIX = re.compile(r'(自治縣|自治县|縣|县|市|區|区|旗|廳|厅|鎮|镇)$')
# traditional characters of county names that the gazetteer's own label pairs do not teach (see Counties)
T2S_MORE = ('灤滦鐘钟鍾钟獻献華华薊蓟晉晋碭砀鄖郧贊赞趙赵廬庐騰腾間间韓韩橫横連连榮荣賓宾賀贺盤盘慶庆離离祿禄龍龙'
            '寧宁鞏巩萬万縣县區区鄒邹陽阳東东長长興兴豐丰灣湾門门樂乐陰阴錦锦臨临潁颍鳳凤懷怀遠远靈灵壽寿歸归瀘泸'
            '嶺岭黃黄濟济澤泽濱滨滄沧蘇苏寶宝雞鸡渾浑蕪芜銅铜圍围場场莊庄衛卫鄉乡會会鎮镇廣广陝陕隴陇塢坞灘滩漢汉'
            '儀仪開开關关歷历陸陆劉刘嶽岳麗丽雲云貴贵義义蘭兰張张獲获鄧邓潛潜濰潍營营葉叶鶴鹤舊旧雙双綏绥遼辽齊齐'
            '嶧峄灃沣渦涡撫抚饒饶隨随蘄蕲監监紹绍諸诸溫温湯汤滎荥鄭郑魯鲁費费範范縉缙臺台滿满夾夹澠渑鄲郸盧卢龔龚'
            '呂吕羅罗屬属軍军')

# what the same records add (category 71, socio-economic), in the order the description gives them
SOCIAL = [('deaths', 'deaths'), ('sale', 'people sold or abandoned'), ('flight', 'flight'),
          ('abandoned', 'villages left empty'), ('relief', 'relief'), ('taxes', 'taxes remitted')]
DISEASES = {'03': 'smallpox', '05': 'malaria', '06': 'dysentery', '07': 'cholera', '09': 'plague'}


def km(lo1, la1, lo2, la2):
    p = math.pi / 180
    a = (math.sin((la2 - la1) * p / 2) ** 2 +
         math.cos(la1 * p) * math.cos(la2 * p) * math.sin((lo2 - lo1) * p / 2) ** 2)
    return 12742 * math.asin(min(1, math.sqrt(a)))


class Counties:
    """English names for REACHES's counties: Wikidata's county at the point whose name is the county's."""

    def __init__(self):
        rows = sparql(GAZETTEER, 'reaches_counties_v1')
        # traditional characters to simplified, learnt from the labels themselves: a pair counts where it is what
        # most of the labels with the character have (a typo such as 连洲市 for 连州市 does not make 州 into 洲)
        seen = collections.defaultdict(collections.Counter)
        for x in rows:
            for k in ('hant', 'tw', 'hk'):
                a, b = x.get(k), x.get('zh')
                if a and b and len(a) == len(b):
                    for ca, cb in zip(a, b):
                        seen[ca][cb] += 1
        self.t2s = {}
        for ca, got in seen.items():
            cb, n = got.most_common(1)[0]
            if cb != ca and n >= 2 and n >= 0.6 * sum(got.values()):
                self.t2s[ca] = cb
        for i in range(0, len(T2S_MORE), 2):
            self.t2s.setdefault(T2S_MORE[i], T2S_MORE[i + 1])
        self.items = {}
        for x in rows:
            m = re.match(r'Point\(([-\d.]+) ([-\d.]+)\)', x['coord'])
            if not m or not x.get('en'):
                continue
            g = self.items.setdefault(x['i'], {'lo': float(m.group(1)), 'la': float(m.group(2)), 'names': set(),
                                               'en': x['en']})
            for k in ('zh', 'hant', 'tw', 'hk'):
                if x.get(k):
                    g['names'] |= {x[k], self.simp(x[k])}
        self.memo = {}
        self.stats = collections.Counter()

    def simp(self, s):
        return ''.join(self.t2s.get(ch, ch) for ch in s)

    def core(self, s):
        s = self.simp(s)
        while len(s) > 1 and SUFFIX.search(s):      # 沙县区 -> 沙
            s = SUFFIX.sub('', s)
        return s

    def name(self, city, lo, la):
        key = (city, lo, la)
        if key not in self.memo:
            self.memo[key] = self.find(city, lo, la)
            self.stats['county named: ' + (self.memo[key][1] if self.memo[key] else 'no')] += 1
        return self.memo[key] and self.memo[key][0]

    def find(self, city, lo, la):
        if city in TAIWAN:
            return TAIWAN[city], 'Taiwan list'
        near = sorted((km(lo, la, g['lo'], g['la']), q) for q, g in self.items.items()
                      if abs(g['la'] - la) < 1 and abs(g['lo'] - lo) < 1.3)
        s, c = self.simp(city), self.core(city)
        trunc = len(city) == 4 and not SUFFIX.search(city)        # REACHES cuts long names to four characters
        for d, q in near:
            if d > 60:
                break
            if city in self.items[q]['names'] or s in self.items[q]['names']:
                return short(self.items[q]['en']), 'same name'
        for d, q in near:
            if d > 40:
                break
            if any(c == self.core(n) or (trunc and self.simp(n).startswith(s)) for n in self.items[q]['names']):
                return short(self.items[q]['en']), 'same name without its suffix'
        if len(c) == 1:                  # a county become a city or district of its old prefecture: 通縣 -> 通州区
            for d, q in near:
                if d > 20:
                    break
                if any(self.core(n) == c + '州' for n in self.items[q]['names']):
                    return short(self.items[q]['en']), 'renamed X州'
        return None


def short(en):
    """'Jinggu Dai and Yi Autonomous County' -> 'Jinggu'; 'Anxiang County' -> 'Anxiang'."""
    en = re.sub(r'\s*[(,].*$', '', en)          # 'Fuyang County (Zhejiang)', 'Ningjin County, Hebei'
    if 'Autonomous' in en:
        return en.split()[0]
    return re.sub(r'\s+(County|District|City|Banner|Prefecture|Subdistrict)$', '', en)


def kinds_of(code):
    """(kind, great) for a hazard code, ('social', sub) for category 71, or None."""
    if not re.fullmatch(r'\d{9}', code):
        return None
    main, sub, voc, mag = code[:2], code[2:4], int(code[4:7]), code[7]
    if mag == '8':                     # a record that it did not happen
        return None
    heavy = 300 <= voc < 400 or mag in '25'
    if main == '35':
        return ('cannibal' if sub == '02' else 'famine'), heavy or sub == '02'
    if main == '34':
        return 'epidemic', heavy
    if main == '32' and sub == '01':
        return 'locusts', heavy
    if main == '31' and sub == '21':
        return 'seaflood', heavy
    if main == '31' and sub in ('00', '01', '31', '51') and heavy:
        return 'flood', True
    if main == '30' and sub in ('00', '01') and heavy:
        return 'drought', True
    if main == '71':                   # what the record adds: deaths, flight, the sale of people, relief ...
        token = {'10': 'deaths', '12': 'sale', '03': 'flight', '16': 'abandoned'}.get(sub)
        if sub == '01':                # official measures: relief, loans and fixed prices, remitted taxes
            token = {101: 'relief', 103: 'relief', 104: 'relief', 106: 'relief', 102: 'taxes'}.get(voc)
        return ('social', token) if token else None
    return None


def ranked(got):
    """The diseases the places of a record name, the most reported first, then by name."""
    ill = collections.Counter(d for v in got.values() for d in v['disease'])
    return sorted(ill.items(), key=lambda kv: (-kv[1], kv[0]))


def medoid(points):
    return min(points, key=lambda p: (sum(km(p[0], p[1], q[0], q[1]) for q in points), p))


def counted(n, one='county', many='counties'):
    return f'{n} {one if n == 1 else many}'


def listed(names, total):
    names = names[:5]
    if not names:
        return ''
    rest = total - len(names)
    if rest > 0:
        return ', '.join(names) + f' and {rest} other{"s" if rest > 1 else ""}'
    return ', '.join(names[:-1]) + (' and ' if len(names) > 1 else '') + names[-1]


def main():
    import openpyxl
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src = args[0]
    out = args[1] if len(args) > 1 else OUT
    data = sys.argv[sys.argv.index('--data') + 1] if '--data' in sys.argv else 'data'
    modern = Modern(data)
    counties = Counties()
    stats = collections.Counter()
    ws = openpyxl.load_workbook(src, read_only=True)['Data']
    hdr = None
    # (province, year) -> kind -> place -> {'great': bool, 'social': set, 'texts': set, 'dates': set, 'disease': set}
    years = collections.defaultdict(lambda: collections.defaultdict(dict))
    for row in ws.iter_rows(values_only=True):
        if hdr is None:
            if row and row[0] == 'new_ID' and row[1] == 'record_ID':
                hdr = {h: i for i, h in enumerate(row) if h}
            continue
        if row[0] is None:
            continue
        stats['records read'] += 1
        prov = row[hdr['place_provin']]
        try:
            y = int(row[hdr['year_greg_st']])
            lo, la = round(float(row[hdr['place_longit']]), 4), round(float(row[hdr['place_latitu']]), 4)
        except (TypeError, ValueError):
            stats['left out: no year or no point'] += 1
            continue
        if prov not in PROV or not (1368 <= y <= 1911):
            stats['left out: no province or year outside 1368 to 1911'] += 1
            continue
        city = row[hdr['place_city']]
        city = None if city in (None, -9999, '-9999') else str(city)
        found, social = [], set()
        for code in str(row[hdr['event_code']]).split(';'):
            code = code.strip()
            k = kinds_of(code)
            if not k:
                continue
            if k[0] == 'social':
                social.add(k[1])
            else:
                found.append((k[0], k[1], code[2:4]))
        if not found:
            continue
        m, dd = row[hdr['mon_greg_st']], row[hdr['date_greg_st']]
        date = (int(m) if str(m).lstrip('-').isdigit() and 1 <= int(m) <= 12 else None,
                int(dd) if str(dd).lstrip('-').isdigit() and 1 <= int(dd) <= 31 else None)
        text = re.sub(r'》.*', '》', str(row[hdr['source']] or '')).strip()
        for kind, great, sub in found:
            stats[f'kept: {kind}'] += 1
            place = years[(prov, y)][kind].setdefault((city, lo, la), {'great': False, 'social': set(), 'texts': set(),
                                                                      'dates': set(), 'disease': set()})
            place['great'] |= bool(great)
            place['social'] |= social
            place['texts'].add(text)
            place['dates'].add(date)
            if kind == 'epidemic' and sub in DISEASES:
                place['disease'].add(DISEASES[sub])
    recs = []
    for (prov, y), kinds in sorted(years.items(), key=lambda kv: (kv[0][1], PCODE[kv[0][0]])):
        pname = PROV[prov]
        famine = set(kinds.get('famine', {})) | set(kinds.get('cannibal', {}))
        n = {k: len(v) for k, v in kinds.items()}
        n['famine'] = len(famine)
        disaster = (n['famine'] >= 1 or n.get('locusts', 0) >= 2 or n.get('flood', 0) >= 3 or
                    n.get('drought', 0) >= 3 or n.get('seaflood', 0) >= 1)
        if disaster:
            recs.append(record(prov, pname, y, {k: v for k, v in kinds.items() if k != 'epidemic'}, famine, counties,
                               modern, stats))
        if n.get('epidemic'):
            recs.append(record(prov, pname, y, {'epidemic': kinds['epidemic']}, set(), counties, modern, stats))
    recs = [r for r in recs if r]
    with open(out, 'w', encoding='utf-8') as f:
        f.write(json.dumps({'source': SOURCE, 'events': recs}, ensure_ascii=False, indent=1) + '\n')
    stats.update(counties.stats)
    for k, v in sorted(stats.items()):
        print(f'{k}: {v}')
    print(f'{len(recs)} records written to {out}')


WORDS = {'famine': ('famine', 'famine'), 'locusts': ('locusts', 'locusts'), 'flood': ('great flood', 'great floods'),
         'drought': ('great drought', 'great drought'), 'seaflood': ('flood from the sea', 'floods from the sea'),
         'epidemic': ('epidemic', 'epidemic')}


def record(prov, pname, y, kinds, famine, counties, modern, stats):
    epidemic = 'epidemic' in kinds
    places = {}                       # every place of the record -> its entry for each kind
    parts = []
    order = ['epidemic'] if epidemic else ['famine', 'locusts', 'flood', 'drought', 'seaflood']
    for kind in order:
        if kind == 'famine':
            got = {}
            for k in ('famine', 'cannibal'):
                for p, v in kinds.get(k, {}).items():
                    e = got.setdefault(p, {'great': False, 'social': set(), 'texts': set(), 'dates': set(),
                                           'cannibal': False, 'disease': set()})
                    e['great'] |= v['great']
                    e['social'] |= v['social']
                    e['texts'] |= v['texts']
                    e['dates'] |= v['dates']
                    e['cannibal'] = e['cannibal'] or k == 'cannibal'
        else:
            got = kinds.get(kind, {})
        if got:
            parts.append((kind, got))
            for p, v in got.items():
                places.setdefault(p, []).append((kind, v))
    if not parts:
        return None
    named = {p: (counties.name(p[0], p[1], p[2]) if p[0] else None) for p in places}
    whole = [p for p in places if p[0] is None]        # a report for the whole province (or the city itself)
    pts = sorted((p[1], p[2]) for p in places)
    lo, la = medoid(pts)
    one = len(places) == 1
    # the label: the kinds with the most places (famine first on a tie), at most two
    big = sorted(parts, key=lambda kv: (-len(kv[1]), order.index(kv[0])))
    shown = [kv for kv in big if kv[0] in ('famine', 'epidemic') or len(kv[1]) >= {'locusts': 2, 'flood': 3,
             'drought': 3, 'seaflood': 1}[kv[0]]] or big
    words = []
    for kind, got in shown[:2]:
        many = len(got) > 1
        if kind == 'famine':
            great = sum(1 for v in got.values() if v['great'] or v['cannibal'])
            words.append('great famine' if great >= max(1, len(got) / 2) and (great >= 2 or one) else 'famine')
        elif kind == 'epidemic':
            ill = ranked(got)
            # a disease names the record where it is the one most reported, in half its places or more
            if ill and ill[0][1] * 2 >= len(got) and (len(ill) == 1 or ill[1][1] < ill[0][1]):
                words.append(ill[0][0])
            else:
                great = sum(1 for v in got.values() if v['great'])
                words.append('great epidemic' if great >= max(1, len(got) / 2) and (great >= 2 or one) else 'epidemic')
        elif kind == 'locusts':
            words.append('locusts' if len(shown) > 1 else 'locust plague')
        else:
            words.append(WORDS[kind][1 if many else 0])
    what = ' and '.join(words)
    what = what[0].upper() + what[1:]
    if one:
        p = next(iter(places))
        if p[0] is None:
            where = f'at {pname}' if pname in CITIES else f'in {pname}'
        elif named[p]:
            where = f'at {named[p]}' + ('' if named[p] == pname else f', {pname}')
        else:
            where = f'in the {pname} area' if pname in CITIES else f'in {pname}'
    else:
        where = f'in the {pname} area' if pname in CITIES else f'in {pname}'
    label = f'{what} {where}'
    # the description: "Gansu, 1667: famine in 4 counties (Linxia, Longxi ...), with flight in 3; great drought in
    # 3 counties (...). From 7 local gazetteers and histories (REACHES); county names are today's."
    def part(kind, got, names_max):
        nc = len(got)
        noun = WORDS[kind][1 if nc > 1 else 0]
        if one and kind in ('famine', 'epidemic'):
            v = next(iter(got.values()))
            if v['great'] or v.get('cannibal'):
                noun = 'great ' + noun
        if kind == 'epidemic':
            ill = ranked(got)
            if ill:
                noun += ' (' + ', '.join(d + (f' in {c}' if nc > 1 else '') for d, c in ill) + ')'
        if one:
            s = noun
        else:
            wholes = sum(1 for p in got if p[0] is None)
            nco = nc - wholes
            names = sorted({named[p] for p in got if named[p]})
            s = noun + (f' in {counted(nco)}' if nco else '')
            if names and names_max:
                s += f' ({listed(names[:names_max], nco)})' if len(names) > names_max else f' ({listed(names, nco)})'
            if wholes:
                s += (f' and at {pname}' if pname in CITIES else ' and in a report for the province') if nco else \
                    (f' at {pname}' if pname in CITIES else ' in a report for the province')
            great = sum(1 for p, v in got.items() if p[0] is not None and (v['great'] or v.get('cannibal')))
            if kind in ('famine', 'epidemic') and great:
                s += f', great in {great}'
        if kind in ('famine', 'epidemic'):
            extra = []
            if kind == 'famine':
                c = sum(1 for v in got.values() if v['cannibal'])
                if c:
                    extra.append('people eating one another' + ('' if one else f' in {c}'))
            for tok, words_ in SOCIAL:
                c = sum(1 for v in got.values() if tok in v['social'])
                if c:
                    extra.append(words_ + ('' if one else f' in {c}'))
            extra = extra[:4]
            if extra:
                s += ', with ' + ', '.join(extra[:-1]) + (' and ' if len(extra) > 1 else '') + extra[-1]
        return s
    main_kinds = [k for k, _ in shown[:2]]
    if one:
        p = next(iter(places))
        head = (f'{named[p]}, {pname}, {y}: ' if named[p] and named[p] != pname else
                (f'{pname}, {y}: ' if p[0] is None and pname in CITIES else
                 (f'{pname} (a report for the province), {y}: ' if p[0] is None else
                  f'A county of {pname}, {y}: ')))
        texts = sorted({t for kind, v in places[p] for t in v['texts'] if t})
        tail = (' Source: ' + texts[0] + (f' and {len(texts) - 1} more' if len(texts) > 1 else '') + ' (REACHES).'
                if texts else ' (REACHES).')
    else:
        head = f'{pname}, {y}: '
        ntexts = len({t for v in places.values() for _, e in v for t in e['texts'] if t})
        books = 'one local gazetteer or history' if ntexts == 1 else f'{ntexts} local gazetteers and histories'
        tail = f' From {books} (REACHES); county names are today\'s.'
    for cut in ((5, 2), (3, 1), (2, 0), (0, 0)):
        bits = [part(kind, got, cut[0] if kind in main_kinds else cut[1]) for kind, got in parts]
        body = head + '; '.join(bits) + '.' + tail
        if len(body) <= 360:
            break
    nplaces = len(places)
    cannibal = any(e.get('cannibal') for v in places.values() for _, e in v)
    s = 1 + (nplaces >= 10 or cannibal) + (nplaces >= 25)
    kind_code = 'e' if epidemic else 'f'
    rec = {'i': f'tp2c{PCODE[prov]:02d}{y}{kind_code}', 'l': label, 'y': y, 't': 'epidemic' if epidemic else 'disaster',
           's': s, 'src': SRC, 'srcn': SRCN, 'ds': DS, 'd': body, 'lo': lo, 'la': la,
           'loc': (named[next(iter(places))] or pname) if one else pname}
    if not one:
        rec['ap'] = 1
    else:
        dates = {dt for _, v in places[next(iter(places))] for dt in v['dates']}
        if len(dates) == 1:
            m, dd = next(iter(dates))
            if m:
                rec['m'] = m
                if dd:
                    rec['dd'] = dd
    iso = modern.near(lo, la)
    if iso:
        rec['mc'] = iso
    stats['records: epidemic' if epidemic else 'records: disaster'] += 1
    stats[f'records with {"one place" if one else "several places"}'] += 1
    return rec


if __name__ == '__main__':
    main()
