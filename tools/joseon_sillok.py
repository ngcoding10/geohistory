#!/usr/bin/env python3
"""Disasters of Korea, 1392 to 1800, from the Veritable Records of the Joseon dynasty (朝鮮王朝實錄).

Our events had about 950 for Korea in these four centuries, more than half of them births and deaths, and 17
disasters. The Veritable Records (sillok), compiled by the court historians after each reign, tell day by day what
the court did and what the provinces reported to it: earthquakes, floods, droughts, famines and the relief sent,
epidemics, cattle plague, locusts, hail, frost and storms, with the counties where they struck.

    python3 tools/joseon_sillok.py [--data data] [--verbose] [--out FILE]

reads the year pages of the records of the kings from Taejo to Jeongjo on Chinese Wikisource
(https://zh.wikisource.org/wiki/朝鮮王朝實錄, public domain; read as /wiki/TITLE?action=raw, which robots.txt allows,
and kept in tools/cache): the records of each reign as first compiled, not the revised ones, and for Gwanghaegun the
draft (中草本). It writes:

  - a record for each province an entry names with a disaster (慶尙道大丘、永川、慶山等郡縣地震: an earthquake in
    Gyeongsang province, at Daegu, Yeongcheon and Gyeongsan), for a county named alone (廣州蝗; without its province
    only where the name is one county of Joseon in Wikidata, or one city or county of today: 靈巖等地海溢, but not
    理山, which a township of Gyeongsang shares, nor 東海, the sea) or after the disaster (雨雹于完山), for the relief
    sent to a province (賑豐海道飢), for what a governor reports (慶尙道觀察使馳啓：「龍宮、軍威…大水; 全羅道以道內
    長興等官，初一日雨雹事，狀聞), and for the whole country (中外大疫; 八路大飢); the disasters an entry tells of one
    place are one record (大風大雨，大水山崩: floods, landslides and a storm), and the same disaster told again of a
    place in a year is folded into it ("The records tell of it twice more that year, at …"); cattle plague (牛疫) is
    its own kind, not an epidemic, and frost is 隕霜 or 霜降 (not the solar term, 霜降節);
  - for the capital, the earthquakes, famines and epidemics the records give without a place, and the floods, hail,
    frost, storms and cattle plague that did damage there; not its droughts (the records tell of prayers for rain
    most summers) nor the pests on the pines of its hills.

The years are those of the reigns, checked against the sexagenary year each page opens with; the months and days are
those of the lunar calendar, not converted. A county is put at its seat: one of the former counties of Joseon in
Wikidata (P17 Q28179, P31 Q19953632; with coordinates, CC0) that has the Hangul reading of its name in its province
(and its Hanja, where Wikidata gives them), else its place in the gazetteer of tools/goryeosa.py, else the one city,
county, town or township of today in Wikidata with the reading in the province; a name of the first years of the
dynasty by the later name of the county (完山 → 全州, 慈州 → 慈山). A county that was merged into another often has its
successor's site in Wikidata. A record without a county found is put at its province's middle, the capital's at
Hanseong (Kaesong in 1392-1394 and 1399-1405), the whole country's at the capital; all are marked approximate. Names
are in the Revised Romanization (the readings of the Unicode Han Database).

Left out: omens (rainbows, haloes, stars, strange births), fires, the weather of the capital without damage, the
disasters told in memorials, edicts, orders and speeches or only as the reason for something (以旱禁酒), and what
our events of the year (or the year before or after, but for earthquakes) already tell within about 120 km
(--data DIR; --verbose prints what is left out and why).

Writes tools/curated/added/joseon_sillok.json ('tp1y…'), or the file given with --out.
"""
import collections
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fetch  # noqa: E402
import goryeosa as gr  # noqa: E402
import korean_rr as kr  # noqa: E402

BASE = 'https://zh.wikisource.org/wiki/'
INDEX = '朝鮮王朝實錄'
# the records of the reigns: (page, king, temple name in English, the year AD of the first year of the reign (元年))
REIGNS = [('太祖實錄', '太祖', 'Taejo', 1392), ('定宗實錄', '定宗', 'Jeongjong', 1399),
          ('太宗實錄', '太宗', 'Taejong', 1401), ('世宗實錄', '世宗', 'Sejong', 1419),
          ('文宗實錄', '文宗', 'Munjong', 1451), ('端宗實錄', '端宗', 'Danjong', 1453),
          ('世祖實錄', '世祖', 'Sejo', 1455), ('睿宗實錄', '睿宗', 'Yejong', 1469),
          ('成宗實錄', '成宗', 'Seongjong', 1470), ('燕山君日記', '燕山君', 'Yeonsangun', 1495),
          ('中宗實錄', '中宗', 'Jungjong', 1506), ('仁宗實錄', '仁宗', 'Injong', 1545),
          ('明宗實錄', '明宗', 'Myeongjong', 1546), ('宣祖實錄', '宣祖', 'Seonjo', 1568),
          ('光海君日記 (中草本)', '光海君', 'Gwanghaegun', 1609), ('仁祖實錄', '仁祖', 'Injo', 1623),
          ('孝宗實錄', '孝宗', 'Hyojong', 1650), ('顯宗實錄', '顯宗', 'Hyeonjong', 1660),
          ('肅宗實錄', '肅宗', 'Sukjong', 1675), ('景宗實錄', '景宗', 'Gyeongjong', 1721),
          ('英祖實錄', '英祖', 'Yeongjo', 1725), ('正祖實錄', '正祖', 'Jeongjo', 1777)]
STEMS, BRANCHES = '甲乙丙丁戊己庚辛壬癸', '子丑寅卯辰巳午未申酉戌亥'
NUM = '一二三四五六七八九十'

# the provinces (道) by their names of the time: (English, longitude, latitude of the middle)
PROVINCES = {
    '京畿': ('Gyeonggi province', 127.10, 37.45), '京畿左道': ('Gyeonggi province', 127.30, 37.45),
    '京畿右道': ('Gyeonggi province', 126.80, 37.45),
    '忠淸道': ('Chungcheong province', 127.00, 36.55), '楊廣道': ('Yanggwang province (Chungcheong)', 127.00, 36.70),
    '忠淸左道': ('Chungcheong province', 127.50, 36.70), '忠淸右道': ('Chungcheong province', 126.80, 36.50),
    '全羅道': ('Jeolla province', 127.05, 35.35), '全羅左道': ('Jeolla province', 127.40, 35.20),
    '全羅右道': ('Jeolla province', 126.70, 35.30),
    '慶尙道': ('Gyeongsang province', 128.70, 35.95), '慶尙左道': ('Gyeongsang province', 129.00, 36.00),
    '慶尙右道': ('Gyeongsang province', 128.30, 35.50),
    '江原道': ('Gangwon province', 128.30, 37.65), '江陵道': ('Gangneung province (Gangwon)', 128.60, 37.70),
    '交州道': ('Gyoju province (Gangwon)', 128.00, 37.80), '交州江陵道': ('Gangwon province', 128.30, 37.70),
    '黃海道': ('Hwanghae province', 125.85, 38.35), '豐海道': ('Punghae province (Hwanghae)', 125.85, 38.35),
    '西海道': ('Seohae province (Hwanghae)', 125.85, 38.35),
    '平安道': ('Pyeongan province', 125.95, 39.65), '西北面': ('the Northwestern Frontier (Pyeongan)', 125.95, 39.65),
    '平安南道': ('Pyeongan province', 125.90, 39.30), '平安北道': ('Pyeongan province', 125.40, 40.20),
    '咸鏡道': ('Hamgyeong province', 128.60, 40.70), '東北面': ('the Northeastern Frontier (Hamgyeong)', 127.80, 40.00),
    '永吉道': ('Yeonggil province (Hamgyeong)', 128.60, 40.70), '咸吉道': ('Hamgil province (Hamgyeong)', 128.60, 40.70),
    '永安道': ('Yeongan province (Hamgyeong)', 128.60, 40.70), '咸鏡南道': ('Hamgyeong province', 127.80, 40.00),
    '咸鏡北道': ('Hamgyeong province', 129.60, 41.80), '濟州': ('Jeju', 126.53, 33.50),
}
# the provinces by their literary names, as the later records give them (湖西 → 忠淸道)
for _k, _v in {'湖西': '忠淸道', '湖南': '全羅道', '嶺南': '慶尙道', '嶺東': '江原道', '嶺西': '江原道', '關東': '江原道',
               '關西': '平安道', '關北': '咸鏡道', '北關': '咸鏡道', '海西': '黃海道', '畿甸': '京畿', '畿內': '京畿',
               '畿輔': '京畿', '京圻': '京畿', '圻內': '京畿', '圻甸': '京畿', '北道': '咸鏡道',
               '嶺左': '慶尙左道', '嶺右': '慶尙右道', '嶠南': '慶尙道',
               # the names a province had for some years after a rebellion in one of its towns
               '淸洪道': '忠淸道', '公淸道': '忠淸道', '洪忠道': '忠淸道', '公洪道': '忠淸道', '忠洪道': '忠淸道',
               '洪淸道': '忠淸道',
               '全南道': '全羅道', '光南道': '全羅道', '原襄道': '江原道', '江襄道': '江原道'}.items():
    PROVINCES[_k] = PROVINCES[_v]
# short forms of the names in lists (忠淸、慶尙道饑): the name before 道
SHORT = {k[:-1]: k for k in PROVINCES if k.endswith('道') and len(k) == 3}
PROV_RE = '(?:' + '|'.join(sorted(PROVINCES, key=len, reverse=True)) + ')'
PROV_ANY = '(?:' + '|'.join(sorted(list(PROVINCES) + list(SHORT), key=len, reverse=True)) + ')'   # 忠淸道 or 忠淸
SITES = dict(gr.PLACES)
SITES['六鎭'] = ('the Six Garrisons', 129.60, 42.40, 'KP')     # 會寧, 鍾城, 穩城, 慶源, 慶興, 富寧
CAPITAL_WORDS = ('京城', '京師', '京中', '都城', '漢城', '京都', '城中', '都中', '城內', '都下')

NATURE = [
    (r'海溢|海水溢|海水漲|海嘯|潮水漲溢|潮水溢|潮水漲|潮漲|潮溢', 'a storm surge'),
    (r'地大震|地震|地動', 'earthquake'),
    (r'大饑|饑饉|飢饉|饑|飢', 'famine'),
    (r'(?:農)?牛[^，。、]{0,3}(?:疫|疾|瘟|癘)|疫斃牛|牛[^，。、]{0,2}疫斃', 'cattle plague'),   # 牛疫: before 疫
    (r'痘瘡|痘疫|天行斑瘡', 'smallpox'),
    (r'疫癘|癘疫|厲疫|瘟疫|疾疫|疫疾|癘疾|疫', 'epidemic'),
    (r'亢旱|大旱|旱災|旱(?![田路畓])', 'drought'),        # not 旱田 (dry fields), 旱路 (the road by land)
    (r'蝗蟲|蝗', 'locusts'),
    (r'螟|蟲災|蟲損|蟲害|蟲食(?:禾|穀|苗|稼|麥|豆|菽|粟|黍|稻)', 'crop pests'),
    (r'大水|洪水|水災|水漲|漲溢|水溢|(?<![圻坼裂])水湧', 'floods'),
    (r'山崩', 'landslides'),
    (r'雨雹|大雹|雹', 'hail'),
    (r'隕霜|霜災|殺霜|早霜|(?:連夜|夜|早|大|嚴)?霜降(?![節日後前時之祭])', 'frost'),
    (r'大風|暴風|颶風|風災|狂風', 'a storm'),
]
NATURE_RE = '|'.join('(?:' + rx + ')' for rx, _ in NATURE)
NATURE_ORDER = [(n, k) for k, (_, n) in enumerate(NATURE)]
DAMAGE_RE = r'壞|損|傷|殺|死|頹|倒|仆|折|拔|漂|溺|沒|大如|慘'


def get(title):
    raw = fetch(BASE + urllib.parse.quote(title) + '?action=raw', cache_key='joseon|' + title, ext='.txt',
                min_gap=12.0)
    return raw.decode('utf-8') if isinstance(raw, bytes) else raw


def cnum(s):
    """二十一 → 21."""
    if s == '元':
        return 1
    total, cur = 0, 0
    for ch in s:
        if ch == '十':
            total += (cur or 1) * 10
            cur = 0
        else:
            cur = NUM.index(ch) + 1
    return total + cur


def year_pages(reign):
    idx = get(INDEX + '/' + reign)
    return [x for x in re.findall(r'\[\[/([^|\]]+)', idx) if re.match(r'^(?:卽位年|元年|[' + NUM + r']+年)$', x)]


def year_of(reign_base, word, raw):
    """The year AD of a page: the reign's year, checked against (and set by) the sexagenary year in its heading."""
    n = 0 if word == '卽位年' else cnum(word[:-1])
    y = reign_base + n - 1
    m = re.search(r'section\s*=\s*[（(]([' + STEMS + '])([' + BRANCHES + '])[）)]', raw)
    if not m:
        return y, False
    for d in (0, -1, 1, -2, 2):
        yy = y + d
        if STEMS[(yy - 4) % 10] == m.group(1) and BRANCHES[(yy - 4) % 12] == m.group(2):
            return yy, d == 0
    return y, False


def clean(raw):
    raw = re.sub(r'\{\{quote\|.*?\}\}', '', raw, flags=re.S)             # memorials, edicts, letters
    raw = re.sub(r'<ref[^>]*>.*?</ref>|<ref[^>]*/>', '', raw, flags=re.S)
    # notes and the historians' comments (史臣曰), which can hold another template
    raw = re.sub(r'\{\{\*\|(?:[^{}]|\{\{[^{}]*\}\})*\}\}', '', raw)
    raw = re.sub(r'\{\{校\|[^|{}]*\|([^|{}]*)\}\}', r'\1', raw)            # corrections: the corrected text
    raw = re.sub(r'\{\{[參参!]\|([^|{}]*)(?:\|[^{}]*)?\}\}', r'\1', raw)      # characters supplied, rare ones
    raw = re.sub(r'\{\{\?\|[^{}]*\}\}', '□', raw)
    raw = raw.replace('-{', '').replace('}-', '')
    raw = re.sub(r'<[^>]+>', '', raw)
    return raw


def entries(raw):
    """(month, day, leap, text) of the entries (○) of a year page, under their day headings (===4月12日===)."""
    month = day = None
    leap = False
    for line in clean(raw).split('\n'):
        line = line.strip()
        m = re.match(r'^===\s*(閏)?(\d+)月(\d+)日\s*===', line)
        if m:
            leap, month, day = bool(m.group(1)), int(m.group(2)), int(m.group(3))
            continue
        if not line.startswith('○'):
            continue
        text = re.sub(r'^○(?:[' + STEMS + '][' + BRANCHES + r'](?:朔|晦)?[，,])?', '', line)
        yield month, day, leap, text


def disasters(s):
    """The disasters some words tell, in the order of NATURE; the words of each taken out before the next is looked
    for (潮水漲溢 is a storm surge, not a flood too)."""
    out = []
    for rx, noun in NATURE:
        m = re.search(rx, s)
        if m:
            s = s[:m.start()] + '\u3000' + s[m.end():]
            if noun not in out and not (noun == 'epidemic' and 'smallpox' in out):
                out.append(noun)
    return out


STOP = set('命遣以於于之其而則自不是時曰啓言者也乎焉所謂爲與令使請上王臣民人百姓等內中外諸各列沿亦又皆並及大小多少甚且仍'
           '地或如度再雷電雨風聲澤')
NUMS = '一二三四五六七八九十百'
# characters of the words a list of places may begin with that no county of two characters the gazetteers do not know
# has (監司, 失農, 近因, 未免, 賑恤, 稍稔, 雨後, 本月, 忽夜)
STOP2 = set('監司失農因未免僅賑恤給救卽遇被災潦忽稍稔後年本月夜前此該可死亡傷')
LIST_END = (r'(?:郡縣|州縣|州郡|郡邑|州府郡縣|列邑|各邑|諸邑|各官|諸官|列郡|諸郡|諸縣|山郡|海邑|'
            r'等(?:[' + NUMS + r'數]+餘?)?(?:郡縣|州郡|州縣|州府郡縣|各官|各邑|諸邑|官|邑|處|地|道|州|郡|縣|鎭|浦|島)?|'
            r'(?<=[^之地]{2})地|一境|全境|兩(?:邑|官|郡|縣|處|鎭)|'
            r'(?<=[郡縣府州牧邑])內|'
            r'(?:諸|各|列|沿海|沿邊|沿江)(?:邑|官|郡|縣|郡縣|州縣|處|浦)|(?:沿海|沿邊|沿江)?[' + NUMS +
            r'數]+餘?(?:郡縣|州縣|州郡|州府郡縣|邑|官|處|州|郡|縣)|之境|境內|地方|之地)$')
# names of several provinces, or of the whole country (put at the capital)
GROUPS = {'三南': ['忠淸道', '全羅道', '慶尙道'], '兩南': ['全羅道', '慶尙道'], '兩西': ['黃海道', '平安道'],
          '兩湖': ['忠淸道', '全羅道'], '嶺湖': ['慶尙道', '全羅道'], '湖嶺': ['全羅道', '慶尙道'], '畿湖': ['京畿', '忠淸道'],
          '兩界': ['平安道', '咸鏡道'], '下三道': ['忠淸道', '全羅道', '慶尙道']}
# the seas (東海大風: the East Sea, not the city of Donghae)
SEAS = ('東海', '西海', '北海', '南海', '大海', '海中', '海上', '海邊', '江中', '江上')
COUNTRY_WORDS = ('中外', '八道', '八路', '諸道', '各道', '京外', '外方', '京中外方', '中外各道')


def is_county(tok, prov=None):
    """Whether a word of a list may be a county's name: one the gazetteers know in the province (大丘, 三陟), or two to
    five characters that are not words of a sentence (命, 以, 大…) nor a count (十四州)."""
    if not 2 <= len(tok) <= 5 or re.fullmatch('[' + NUMS + r']+餘?(?:州|郡|縣|邑|官|處|鎭)?', tok):
        return False
    if (set(tok) & STOP or re.search('[' + NUMS + ']', tok)) and not known_strict(tok, prov):
        return False
    return True


def split_subject(subj, ctx=None):
    """[(province or None, [counties])] of a list of places (全羅道茂長縣、咸吉道文川郡 → [(全羅道, [茂長縣]),
    (咸吉道, [文川郡])]; 忠淸、慶尙道 → [(忠淸道, []), (慶尙道, [])]; 中外 → [('全國', [])]), or None if it is not
    one. ctx: the province the words are of (a governor's report), for the names without one."""
    subj = re.sub(r'^(?:上)?(?:以|因)', '', subj)
    subj = re.sub(r'(?:牒)?呈內?$', '', subj)          # 渭原呈; 安邊、文川、高原等官呈: the counties that sent word
    subj = re.sub(r'(?:之)?(?:民人|人民|百姓|居民)$', '', subj)       # 慶尙道各邑民人
    marked = bool(re.search(r'等[^、,及與]{0,4}$', subj))           # 靈巖等地: a list of places, by its words
    subj = re.sub(r'(?:界|地面|地境|境)$', '', re.sub(LIST_END, '', subj))
    if not subj:
        return None
    if subj in COUNTRY_WORDS:
        return [('全國', [])]
    if subj in CAPITAL_WORDS:
        return [('京城', [])]
    both = re.split(r'[、,及與]', subj)
    if len(both) > 1 and all(x in COUNTRY_WORDS + CAPITAL_WORDS for x in both):
        return [('全國', [])] if any(x in COUNTRY_WORDS for x in both) else [('京城', [])]     # 京師及八路
    out, cur = [], None
    subj = re.sub(r'(?:^|(?<=[、,及與]))[^、,及與]{2}(?:府|州|牧)(?=[^、,及與]{2}(?:縣|郡)(?:$|[、,及與]))', '', subj)   # 南原府長水縣
    parts = re.split(r'[、,及與]', subj)
    if not all(parts):
        return None
    toks = []                                         # 全羅道茂長縣 | 咸吉道文川郡; 咸鏡北道 whole (not 咸鏡 | 北道)
    for x in parts:
        bits = re.split('(' + PROV_RE + ')', x)
        toks += [bits[0]] if bits[0] else []
        toks += [bits[k] + bits[k + 1] for k in range(1, len(bits), 2)]
    for tok in toks:
        tok = re.sub(LIST_END, '', tok)
        m = re.match('(' + PROV_RE + ')', tok)
        if m:
            cur = (m.group(1), [])
            out.append(cur)
            rest = re.sub(r'^(?:內|管內|境內|所屬|道內)', '', tok[m.end():])
            rest = re.sub(LIST_END, '', rest)
            if rest:
                cur[1].append(rest)
        elif tok in SHORT and not (ctx and SHORT[tok] != ctx and
                                   PROVINCE_KO.get(SHORT[tok][:2]) == PROVINCE_KO.get(ctx[:2])):
            cur = (SHORT[tok], [])                    # (春川、江陵、平昌 of 江原道: the town of Gangneung)
            out.append(cur)
        elif tok in GROUPS:
            out += [(p, []) for p in GROUPS[tok]]
            cur = None
        elif tok in CAPITAL_WORDS and not (ctx and PROVINCE_KO.get(ctx[:2]) == '함경도'):
            # 京城、京畿、忠淸…地震: the capital (but 京城 of a report of Hamgyong is its county of Gyeongseong)
            out.append(('京城', []))
            cur = None
        elif tok:
            if cur is None:
                cur = (None, [])
                out.append(cur)
            cur[1].append(tok)
    for p, cs in out:
        listed = len(cs) >= 2 and any(known_county(c, p or ctx) for c in cs)
        for c in cs:
            if not is_county(c, p or ctx):
                return None
            # a name not in the gazetteers: a county's name of two characters, or one that says it is a county, in a
            # province; without a province, not sure it is a place
            if p is None and ctx:
                # a name in a governor's report: one the gazetteers know in the province, or one that says it is a
                # county (not 失農, 近因, 夏月)
                if not (known_county(c, ctx) or site_key(ALIAS.get(c, c)) or
                        len(c) >= 3 and re.search(r'(?:郡|縣|府|牧)$', c) or len(c) == 2 and listed):
                    return None
            elif p is None:
                # without a province: a name of the gazetteer of the Goryeo-sa, one that says it is a county and is known,
                # or one of a list of names that are all known (延安、長淵、白川、平山大雨雹)
                if not (site_key(ALIAS.get(c, c)) or re.search(r'(?:州|府|郡|縣|牧)$', c) and known_county(c) or
                        len(cs) >= 2 and all(known_county(x) for x in cs) or
                        (marked or len(cs) == 1) and len(c) == 2 and not set(c) & (STOP | STOP2) and
                        c not in SEAS and
                        (county_province(c) and known_county(c, KO_PROVINCE.get(county_province(c))) or
                         one_county_now(c))):
                    return None               # 鍾城大水; 靈巖等地: the one county of Joseon of the name
            elif not known_county(c, p) and not (len(c) == 2 and (listed or heard_of(c) or not set(c) & STOP2) or
                                                 re.search(r'(?:郡|縣|府|牧)$', c)):
                return None
    if not ctx:                                       # 鍾城大水 → 咸鏡道 鍾城
        out = [(KO_PROVINCE.get(county_province(cs[0])) if p is None and len(cs) == 1 and len(cs[0]) == 2 and
                not known_strict(cs[0], None) and not site_key(ALIAS.get(cs[0], cs[0])) else p, cs) for p, cs in out]
        out = [(p if p else None, cs) for p, cs in out]
    return out


LEAD = (r'^(?:朔[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]|是月|是日|是夜|是時|是歲|是夕|是朝|是年|自是|時|夜|晝|今|又|亦|且|仍|初|曉|朝|夕|日中|午時|未時|申時|酉時|'
        r'[子丑寅卯辰巳午未申酉戌亥]時)?[，,]?')
WEATHER_CH = '雷電震霹靂迅風暴大小雨雪雹霧陰晦冷寒熱烈霆霾黃黑赤白氣日月星天暈珥虹霓疾驟急甚猛作霖盲如注傾'
WEATHER = '^(?:四方|天中|[東西南北]方)?有?[' + WEATHER_CH + '下交動光閃爍聲]+$'
HEAD_END = (r'(?:民|人民|百姓|居民|軍民|人物|飢民|大|始|多|頗|皆|亦|又|復|告|尤|最|甚|連|仍|有|[春夏秋冬]月?|一樣|同時|一時|'
            r'同日|俱|並|竝|被|竝被|俱被|皆被|失農|因|近因|遂|以致|致|連?[' + NUMS + r']+(?:度|日|次)|連日|連夜|終日|竟日|'
            r'川渠|溪澗|溪川|江水|川水|河水|溪水|山水|雨水|[^、，]{1,2}江)+$')   # not 水 alone: 長水, 三水; 洪淸道錦江
# words before a disaster that say it did not come, or may (未免飢饉, 恐致飢饉, 若有水災), not 未時
NOT_YET = r'未免|不免|恐|將至|將有|若|如有|無|不至|未(?!時)|慮|備|年前|前年|去年|昨年|往年|上年|曾'   # and a past year's
# a date or an hour (去五月二十七日申時, 今月初六日, 閏三月十六日夜, 至十二月初二日) or a direction (自東至西)
DATE1 = (r'(?:去|今|本|同|前|當|是|至|自)?(?:年)?(?:閏)?(?:[正一二三四五六七八九十]+月|今月|本月|同月|是月|前月)?'
         r'(?:初?[一二三四五六七八九十卄廿]+日|晦日?|初日|朔日?|望日?|是日)?'
         r'(?:(?:[子丑寅卯辰巳午未申酉戌亥]時(?:[量末初])?|夜半?|晝|朝|夕|曉|午後|日中|黃?昏|初昏|人定|'
         r'[一二三四五]+更)[、]?){0,3}'
         r'(?:量|頃|許|末|初|爲始|始|至|間|以後|以來)?(?:不止|不絶|不霽|乃止|而止|方止)?')
DATE = '(?:' + DATE1 + '){1,2}'           # 自三月至五月, 自昏至曉
DIRECTION = r'自[東西南北]+方?(?:至|向|而)[東西南北]+方?'
WEATHER_TAIL = r'(?:[大暴迅狂疾驟甚以而且]?[風雨雷電雪氷霜])+$'     # 開城府大雷電以風 → 開城府


def strip_date(h):
    """A clause without the date or hour it begins with (今月初六日陜川 → 陜川), only where that names a month, a day or
    an hour (not 同福, 今)."""
    m = re.match(DATE, h)
    h = h[m.end():] if m and re.search('[月日時更夜昏曉]', m.group(0)) else h
    m = re.search('(?:' + DATE + ')$', h)                # 咸鏡道自八月二十六日
    return h[:m.start()] if m and m.start() and re.search('[月日時更夜昏曉]', m.group(0)) else h


def clause_reads(sentence, lead_ok, prov=None):
    """([(subjects, nouns, words)], the province last named) of the clauses of a sentence: a list of places and its
    disaster (慶尙道大丘、永川等郡縣地震), or a disaster alone, which the first clause of an entry puts at the capital
    (地震; 雨雹，大如雀卵). prov: the province of a governor's report, or of the sentences before."""
    out, pending, ctx, fresh = [], None, prov, False
    # 以咸鏡饑、京圻旱也: two clauses
    sentence = re.sub('(' + NATURE_RE + ')([^，；;、]{0,4})、(?=' + PROV_ANY + ')', r'\1\2，', sentence)
    for clause in re.split('[，；;]', sentence):
        m = re.search(NATURE_RE, clause)
        if not m:
            if re.fullmatch(DATE, clause) or re.fullmatch(DIRECTION, clause):
                continue                              # 振威、水原等官，閏三月十六日夜，雨雹交下
            head = re.sub(WEATHER_TAIL, '', strip_date(re.sub(LEAD, '', clause)))
            sub = split_subject(head, ctx) if head else None
            if sub:
                if ctx:
                    sub = [(ctx if p is None and all(known_county(c, ctx) or not known_county(c) for c in cs) else p, cs)
                           for p, cs in sub]
                pending = (sub, clause)
                fresh = head == strip_date(re.sub(LEAD, '', clause))       # only places (not 全羅道光州雷電)
                ctx = next((p for p, cs in reversed(sub) if p not in (None, '京城', '全國')), ctx)
            elif not re.match(WEATHER, head or '雨'):
                lead_ok = fresh = False               # (平安道泰川縣，連日霜降，日氣甚寒，早穀枯死，又有蟲災)
                if len(head) <= 3 or re.search('等|、', head):
                    pending = None                    # a town the rules do not know (白川，雷動雨雹): not the one before
            continue
        head = strip_date(re.sub(LEAD, '', clause[:m.start()]))
        head = re.sub(HEAD_END, '', head)
        if re.match(WEATHER, head or ''):
            head = ''
        head = re.sub(WEATHER_TAIL, '', head.rstrip('、及與'))
        head = re.sub(HEAD_END, '', head)
        what = clause[m.start():]
        nouns = disasters(what[:8])
        if not nouns or re.search(NOT_YET, clause[:m.start()]):
            continue
        tail = re.split(DAMAGE_RE + r'|大如|如|凡|深|厚|[' + NUMS + r']', clause[m.end():])[0]
        # a place after the disaster: 雨雹于南原, 隕霜于咸州, 雨雹驪興郡 (not 雨雹交下)
        tail_ok = re.match(r'^(?:于|於)', tail) or re.search(PROV_RE, tail) or re.search(r'(?:州|郡|縣|府|牧)$', tail)
        tail_sub = split_subject(re.sub(r'^(?:于|於)', '', tail), ctx) if tail_ok and not head else None
        sub = split_subject(head, ctx) if head else None
        if sub:
            if ctx:
                sub = [(ctx if p is None and all(known_county(c, ctx) or not known_county(c) for c in cs) else p, cs)
                       for p, cs in sub]
            if fresh and pending and not {p for p, _ in pending[0] + sub} & {'全國'}:
                # 京畿楊州，全羅道寶城雨雹: hail in both; 全羅道珍山、錦山，龍潭、沃溝雨雹: one list
                both = [(p, list(cs)) for p, cs in pending[0]]
                for p, cs in sub:
                    same = next((x for x in both if x[0] == p), None)
                    if same:
                        same[1].extend(c for c in cs if c not in same[1])
                    else:
                        both.append((p, list(cs)))
                sub = [(p, cs) for p, cs in both]
            out.append((sub, nouns, clause))
            pending = (sub, clause)
            ctx = next((p for p, cs in reversed(sub) if p not in (None, '京城', '全國')), ctx)
        elif head and (not pending or re.search(r'(?:州|府|郡|縣|牧|鎭|道|浦|島|城)$', head)):
            pass                                      # a place the rules do not know
        elif head:
            out.append((pending[0], nouns, pending[1] + '，' + clause))     # 山水漲溢; 樹木折拔: words, not a place
        elif tail_sub:
            out.append((tail_sub, nouns, clause))
        elif tail_ok and tail:
            pass                                      # 雨雹于 a place not found: not the capital's
        elif pending:
            out.append((pending[0], nouns, pending[1] + '，' + clause))
        elif lead_ok:
            out.append(([('京城', [])], nouns, clause))
        lead_ok = fresh = False
    return out, ctx


SPEECH = r'曰|啓|上疏|上言|傳旨|敎|下敎|書|議|奏|請|問|對|謂|諭'
RELIEF = r'賑恤|賑濟|賑給|賑貸|賑'


def read(text):
    """[(subjects, nouns, words)] of the disasters an entry tells, or []."""
    # the governor's report: 慶尙道觀察使啓：「龍宮、軍威…大水; 平安監司金睟書狀：「渭原呈，去五月二十七日申時…雨雹交下;
    # 京畿、江原監司書狀; 開城留守書狀; 忠淸道馳報，地震
    m = re.match(r'^(?:[^，。：「]{1,8}?據)?(?P<prov>' + PROV_ANY + '(?:、' + PROV_ANY + r')*)(?:都)?(?:觀察使|監司|'
                 r'按廉使|都觀察使|都節制使|兵馬節度使|水軍節度使|兵使|水使|巡察使|御史|暗行御史|敬差官|都巡問使|賑恤使|'
                 r'巡撫使|安撫使|體察使|災傷敬差官|監賑御史|都巡察使)[^，。：「]{0,10}?[，,]?(?:書狀|狀啓|馳啓|啓本|啓聞|書啓|'
                 r'馳報|狀聞|啓|報|上言|上疏)(?:啓|云)?(?:曰)?[：:，。]?「?(?P<rest>[^。」]*)', text) \
        or re.match(r'^(?P<prov>' + PROV_RE + r')(?:馳報|馳啓|狀啓|書狀|啓聞|狀聞|啓(?=[：:]))[：:，。]?「?(?P<rest>[^。」]*)',
                    text) \
        or re.match(r'^(?P<prov>' + PROV_RE + r')以(?P<rest>[^。」]{2,80}?)事[，,]?(?:狀聞|啓聞|馳啓|狀啓|書啓|馳報)', text) \
        or re.match(r'^(?P<city>開城|松都|江華|水原|廣州)(?:府)?(?:留守|府尹|府使)[^，。：「]{0,6}?(?:書狀|狀啓|馳啓|啓本|'
                    r'啓聞|馳報|啓)(?:曰)?[：:，。]?「?(?P<rest>[^。」]*)', text)
    if m:
        if m.groupdict().get('city'):
            provs, ctx = [('京畿', [m.group('city')])], '京畿'
        else:
            provs = [(SHORT.get(x, x), []) for x in m.group('prov').split('、')]
            ctx = provs[0][0] if len(provs) == 1 else None
        rest = re.sub(r'^(?:道內|本道|臣道|境內|畿內|畿甸)', '', m.group('rest'))
        got = []
        for subs, nouns, words in clause_reads(rest, False, ctx)[0]:
            if subs in ([('京城', [])], [('全國', [])]):
                continue
            if any(p is None for p, cs in subs) and len(provs) > 1:
                continue                              # counties of which of the provinces?
            got.append(([(p or ctx, cs) for p, cs in subs], nouns, words))
        if not got:
            # 本道大水 / 道內飢; 慶尙監司書狀，七月二十四日，雨下如注，黃山江水漲溢成海: the province, by the first disaster
            # the report tells (not one it says did not come: 無, 不至, 未)
            for clause in re.split('[，；;]', rest):
                d = re.search(NATURE_RE, clause)
                if d and not re.search(r'無|不至|未|免|非|勿|否|恐|若|如有|將', clause[:d.start()]):
                    nouns = disasters(clause[d.start():d.start() + 8])
                    if nouns:
                        got.append((provs, nouns, clause))
                    break
        return got
    m = re.match(r'^(?P<prov>' + PROV_ANY + r')(?:諸邑|各邑|列邑)?設賑', text)
    if m:                                             # 關北設賑: relief set up, for a famine
        return [([(SHORT.get(m.group('prov'), m.group('prov')), [])], ['famine'], m.group(0))]
    # relief and remission: 賑豐海道飢, 上命發倉，賑東北面饑, 遣…，賑西北面饑, 賑蔚珍、三陟民飢, 蠲慶尙道水災郡縣貢賦
    m = re.match(r'^(?:上)?(?:命|遣[^，。]{1,16}?|以[^，。]{1,12}|發[^，。]{1,8}?|命發倉)?[，,]?(?:發倉)?(?:' + RELIEF +
                 r')(?P<subj>[^，。]{2,30}?)(?:之)?(?:民)?(?P<what>飢|饑)', text) \
        or re.match(r'^(?:上)?(?:命)?(?:蠲|免|除|減|復)(?P<subj>' + PROV_RE + r'[^，。]{0,24}?)(?:之)?(?:民)?'
                    r'(?P<what>(?:' + NATURE_RE + r'))', text)
    if m:
        sub = split_subject(m.group('subj'))
        nouns = disasters(m.group('what'))
        return [(sub, nouns, m.group(0))] if sub and nouns else []
    first = re.search(NATURE_RE, text)
    if not first or re.search(SPEECH, text[:first.start()]):
        return []                                     # speeches, memorials and orders
    text = re.sub(r'「[^」]*」', '', text)
    got, lead, ctx = [], True, None
    for sentence in text.split('。'):
        # the province of the sentences before, for the towns of a sentence without one (黃海道瓮津，雨雹交作。信川，
        # 雷電間作，雨雹交下)
        res, ctx = clause_reads(sentence, lead or (len(sentence) <= 16 and bool(re.match(NATURE_RE, sentence))), ctx)
        got += res
        lead = lead and bool(re.match(WEATHER, sentence or '雨'))
    return got


# the counties of Joseon, from Wikidata: the former administrative units of Joseon (P17 Q28179, P31 Q19953632)
# with coordinates, by the province and the Hangul of their names (조선시대 경상도의 옛 군 → 경상도)
COUNTY_QUERY = """SELECT ?item ?ko ?kod ?coord WHERE {
  ?item wdt:P17 wd:Q28179; wdt:P31 wd:Q19953632; wdt:P625 ?coord.
  OPTIONAL { ?item rdfs:label ?ko FILTER(lang(?ko) = "ko") }
  OPTIONAL { ?item schema:description ?kod FILTER(lang(?kod) = "ko") }
}"""
PROVINCE_KO = {'京畿': '경기도', '忠淸': '충청도', '楊廣': '충청도', '全羅': '전라도', '濟州': '전라도', '慶尙': '경상도',
               '江原': '강원도', '江陵': '강원도', '交州': '강원도', '黃海': '황해도', '豐海': '황해도', '西海': '황해도',
               '平安': '평안도', '西北': '평안도', '咸鏡': '함경도', '東北': '함경도', '永吉': '함경도', '咸吉': '함경도',
               '永安': '함경도', '湖西': '충청도', '湖南': '전라도', '嶺南': '경상도', '嶺東': '강원도', '嶺西': '강원도',
               '關東': '강원도', '關西': '평안도', '關北': '함경도', '北關': '함경도', '海西': '황해도', '畿甸': '경기도',
               '畿內': '경기도', '畿輔': '경기도', '嶺左': '경상도', '嶺右': '경상도', '嶠南': '경상도'}
COUNTIES = collections.defaultdict(list)      # (province in Hangul, Hangul of the name) → [(lon, lat, Hanja, qid)]
UNIT_SUFFIX = r'(?:대도호부|도호부|부|목|군|현)$'


def load_counties():
    from common import sparql
    for b in sparql(COUNTY_QUERY, cache_key='kgaz|joseon-counties-1'):
        m = re.match(r'Point\(([-\d.]+) ([-\d.]+)\)', b.get('coord', ''))
        prov = re.match(r'조선시대 (\S+도)의', b.get('kod', ''))
        if not m or not prov or not b.get('ko'):
            continue
        hanja = re.search(r'\(([\u4e00-\u9fff]+)', b.get('kod', ''))
        name = re.sub(UNIT_SUFFIX, '', b['ko']) if len(b['ko']) > 2 else b['ko']
        COUNTIES[(prov.group(1), name)].append((round(float(m.group(1)), 3), round(float(m.group(2)), 3),
                                                 hanja.group(1) if hanja else None, b['item'].rsplit('/', 1)[-1]))


UNIT_QUERY = """SELECT ?item ?ko ?coord ?type WHERE {
  VALUES ?type { wd:Q29045252 wd:Q17143371 wd:Q482821 wd:Q28659128 wd:Q18534049 wd:Q24024848 wd:Q483515 wd:Q490329 }
  ?item wdt:P31 ?type; wdt:P625 ?coord; rdfs:label ?ko FILTER(lang(?ko) = "ko")
}"""
UNITS = collections.defaultdict(list)          # Hangul of the name → [(rank, lon, lat, qid)]: today's cities and
UNIT_RANK = {'Q29045252': 0, 'Q17143371': 0, 'Q482821': 0, 'Q28659128': 0, 'Q18534049': 0,   # counties, towns (읍),
             'Q24024848': 1, 'Q483515': 1, 'Q490329': 2}                                  # townships (면), dong
# names of the first years of Joseon that were changed (the county of today's name is the same place, or the larger
# part of it)
ALIAS = {'完山': '全州', '雞林': '慶州', '基川': '豐基', '安陰': '安義', '茂豐': '茂朱', '益州': '益山', '永州': '永川',
         '義昌': '昌原', '海珍': '海南', '昆南': '昆陽', '茂珍': '光州', '甲州': '甲山', '端州': '端川', '文州': '文川',
         '信州': '信川', '豐州': '豐川', '鳳州': '鳳山', '春州': '春川', '襄州': '襄陽', '沃州': '沃川', '錦州': '錦山',
         '慈州': '慈山', '順州': '順川', '德州': '德川', '价州': '价川', '博州': '博川', '泰州': '泰川', '嘉州': '嘉山',
         '郭州': '郭山', '宣州': '宣川', '龍州': '龍川', '鐵州': '鐵山', '麟州': '麟山', '殷州': '殷山', '成州': '成川',
         '理州': '理山', '咸州': '咸興'}


def load_units():
    from common import sparql
    for b in sparql(UNIT_QUERY, cache_key='kgaz|korea-units-1'):
        m = re.match(r'Point\(([-\d.]+) ([-\d.]+)\)', b.get('coord', ''))
        name = re.sub(r'(?:광역시|특별시|시|군|읍|면|동)$', '', b['ko'])
        if m and len(name) >= 2 and re.fullmatch('[가-힣]+', name):
            UNITS[name].append((UNIT_RANK[b['type'].rsplit('/', 1)[-1]], round(float(m.group(1)), 3),
                                round(float(m.group(2)), 3), b['item'].rsplit('/', 1)[-1]))


def hangul(core):
    """The Hangul readings a name in Chinese characters may have: as the characters read, by the initial-sound rule
    (礪山 → 여산), with ㄹ read ㄴ after the first syllable (昌寧 → 창녕), and 金 read 김 (金浦 → 김포)."""
    syls = kr.syllables(core)
    if not syls or None in syls or len(syls) > 4:
        return []
    I_R, I_N = kr.I_R, kr.I_N
    opts = []
    for k, (i, v, f) in enumerate(syls):
        o = [(i, v, f)]
        if k == 0:
            o.append(kr.initial_rule((i, v, f)))
        elif i == I_R:
            o.append((I_N, v, f))                     # 昌寧 → 창녕
        opts.append(list(dict.fromkeys(o)))
    out = ['']
    for o in opts:
        out = [x + chr(0xAC00 + i * 588 + v * 28 + f) for x in out for i, v, f in o]
    if '金' in core:
        out += [x.replace('금', '김') for x in out]
    return list(dict.fromkeys(out))


def near(a, b, deg):
    return ((a[0] - b[0]) * 0.8) ** 2 + (a[1] - b[1]) ** 2 <= deg ** 2


# the provinces of Joseon, roughly (longitude, latitude from and to), with a margin
BOX = {'경기도': (126.0, 127.9, 36.85, 38.4), '충청도': (125.9, 128.5, 35.95, 37.25), '전라도': (125.0, 127.95, 33.0, 36.2),
       '경상도': (127.55, 129.6, 34.5, 37.15), '강원도': (127.0, 129.5, 36.95, 39.3), '황해도': (124.6, 126.9, 37.6, 39.0),
       '평안도': (124.2, 127.6, 38.6, 41.4), '함경도': (126.9, 130.9, 38.8, 43.1)}


def in_province(site, pk):
    b = BOX.get(pk)
    return not b or (b[0] <= site[0] <= b[1] and b[2] <= site[1] <= b[3])


def one(hits):
    """The site of some sites that are all the same (within 15 km or so), else None."""
    hits = list(dict.fromkeys(hits))
    if hits and all(near(h, hits[0], 0.15) for h in hits):
        return hits[0]
    return None


def site_of(c, prov):
    """(lon, lat, country, the name of today, if another) of a county by its name and its province, or None: the one
    county of Joseon of the province with the name's reading in Wikidata (and its Hanja, where Wikidata gives it);
    else the place of the name in the gazetteer of tools/goryeosa.py, if in the province; else the one city, county,
    town or township of today with the name's reading in the province; else the one county of Joseon with it."""
    core = re.sub(r'(?:大都護府|都護府|府|牧|郡|縣)$', '', c) if len(c) > 2 else c
    alias = ALIAS.get(core)
    now = county_en(alias) if alias else None
    core = alias or core
    reads = hangul(core)
    pk = PROVINCE_KO.get(prov[:2]) if prov else None
    if pk:
        hits = [x for r in reads for x in COUNTIES.get((pk, r), []) if x[2] in (None, core)]
        if hits:
            x = one(hits)
            return (x[0], x[1], country_at(x[0], x[1]), now) if x else None
    k = site_key(alias or c)
    if k and in_province(SITES[k][1:3], pk):
        x = SITES[k]
        return x[1], x[2], x[3], now
    for rank in ((0, 1, 2) if pk else (0, 1)):
        hits = [x[1:3] for r in reads for x in UNITS.get(r, []) if x[0] == rank and in_province(x[1:3], pk)]
        if hits:
            x = one(hits)
            return (x[0], x[1], country_at(x[0], x[1]), now) if x else None
    hits = [x for r in reads for (pv, nm), sites in COUNTIES.items() if nm == r for x in sites
            if x[2] in (None, core) and in_province(x, pk)]
    x = one(hits)
    return (x[0], x[1], country_at(x[0], x[1]), now) if x else None


def country_at(lon, lat):
    """KP north of the line of the armistice of 1953 (roughly), else KR."""
    return 'KP' if lat > 37.75 + max(0.0, min(lon, 128.4) - 126.1) * 0.37 else 'KR'


def site_key(c):
    """The name in the gazetteer of tools/goryeosa.py of a county name: itself, or without (or with) 府, 郡, 縣 or 牧
    (淸州牧 → 淸州)."""
    if not c or c in ('京城', '京師', '京都', '開京', '松都', '王京', '松京', '松嶽'):
        return None
    for x in (c, re.sub(r'(?:大都護府|都護府|府|牧|郡|縣)$', '', c), c + '縣', c + '郡'):
        if x in SITES:
            return x
    return None


def known_strict(c, prov):
    """Whether a name is a county's in the gazetteer of tools/goryeosa.py or among the counties of Joseon of the
    province in Wikidata (not only a place of today)."""
    core = re.sub(r'(?:大都護府|都護府|府|牧|郡|縣)$', '', c) if len(c) > 2 else c
    core = ALIAS.get(core, core)
    if site_key(core):
        return True
    pk = PROVINCE_KO.get(prov[:2]) if prov else None
    return bool(pk and any(COUNTIES.get((pk, r)) for r in hangul(core)))


def known_county(c, prov=None):
    return site_of(c, prov) is not None


def county_province(c):
    """The province of the one county of Joseon whose name has the reading of a name (鍾城 → 함경도), or None if no
    county or the counties of more than one province have it."""
    if not COUNTY_PROVS:
        for pv, nm in COUNTIES:
            COUNTY_PROVS[nm].add(pv)
    provs = set().union(*[COUNTY_PROVS.get(r, set()) for r in hangul(ALIAS.get(c, c))] or [set()])
    return next(iter(provs)) if len(provs) == 1 else None


COUNTY_PROVS = collections.defaultdict(set)


def one_county_now(c):
    """Whether one city or county of today, and no other, has the reading of a name (碧潼 → 벽동군); not a township
    (理山 is not 이산면 of Yeongju)."""
    hits = [x[1:3] for r in hangul(ALIAS.get(c, c)) for x in UNITS.get(r, []) if x[0] == 0]
    return bool(hits) and all(near(h, hits[0], 0.25) for h in hits)     # 영암군 and 영암읍: one place
KO_PROVINCE = {'경기도': '京畿', '충청도': '忠淸道', '전라도': '全羅道', '경상도': '慶尙道', '강원도': '江原道', '황해도': '黃海道',
               '평안도': '平安道', '함경도': '咸鏡道'}


def heard_of(c):
    """Whether some county of Joseon or some place of today has the name's reading (or the gazetteer of the Goryeo-sa
    the name), wherever it is."""
    if site_key(ALIAS.get(c, c)):
        return True
    if not COUNTY_NAMES:
        COUNTY_NAMES.update(nm for _, nm in COUNTIES)
    core = re.sub(r'(?:大都護府|都護府|府|牧|郡|縣)$', '', c) if len(c) > 2 else c
    return any(r in UNITS or r in COUNTY_NAMES for r in hangul(ALIAS.get(core, core)))


COUNTY_NAMES = set()


MAJOR = {'earthquake', 'famine', 'epidemic', 'smallpox', 'landslides', 'a storm surge'}


def capital_worthy(nouns, words, text):
    """Whether a disaster of the capital (or of the whole country) is one to tell: an earthquake, a famine or an
    epidemic, or a flood, hail, frost, a storm or cattle plague that did damage (not the streams of the city running
    over); not a drought (the records tell of the prayers for rain of most summers), nor pests on the pines of the
    hills."""
    if set(nouns) & MAJOR:
        return True
    if set(nouns) <= {'drought', 'crop pests', 'locusts'}:
        return False
    key = words.split('，')[-1][:3]
    sent = next((x for x in text.split('。') if key in x), text[:60])
    return bool(re.search(DAMAGE_RE, sent))


def capital_at(y):
    if y <= 1394 or 1399 <= y <= 1405:
        return 'the capital, Kaesong', 126.55, 37.97, 'KP'
    return 'the capital, Hanseong (Seoul)', 126.98, 37.57, 'KR'


EN_FIX = {'開城': 'Kaesong', '平壤': 'Pyongyang', '六鎭': 'the Six Garrisons (Yukjin)'}


def county_en(c):
    core = re.sub(r'(?:大都護府|都護府|府|牧|郡|縣)$', '', c) if len(c) > 2 else c
    return EN_FIX.get(core) or gr.PLACE_READING.get(core) or kr.hanja_rr(core) or c


def where_of(prov, cs, y):
    """(English of the place, lon, lat, country, the counties in English, the county it is put at) of a record."""
    if prov == '京城':
        return capital_at(y) + ([], None)
    if prov == '全國':
        return ('across Korea',) + capital_at(y)[1:] + ([], None)
    names = [county_en(c) for c in cs]
    for c, en in zip(cs, names):
        site = site_of(c, prov)
        if site:
            at = en + (f' ({site[3]})' if site[3] else '')
            if prov:
                return PROVINCES[prov][0], site[0], site[1], site[2], names, at
            return at, site[0], site[1], site[2], names[1:], at
    if prov:
        p = PROVINCES[prov]
        return p[0], p[1], p[2], country_at(p[1], p[2]), names, None
    return None


LABEL = {'earthquake': 'Earthquake', 'famine': 'Famine', 'smallpox': 'Smallpox', 'epidemic': 'Epidemic',
         'drought': 'Drought', 'locusts': 'Locusts', 'crop pests': 'Crop pests', 'floods': 'Floods',
         'landslides': 'Landslides', 'cattle plague': 'Cattle plague',
         'a storm surge': 'A storm surge', 'hail': 'Hail', 'frost': 'Frost', 'a storm': 'A storm'}
TYPE = {'smallpox': 'epidemic', 'epidemic': 'epidemic'}


def label_of(nouns, where):
    phrase = nouns[0] if len(nouns) == 1 else ', '.join(nouns[:-1]) + ' and ' + nouns[-1]
    phrase = LABEL.get(phrase, phrase[:1].upper() + phrase[1:])
    return f'{phrase} {where}' if where.startswith('across') else f'{phrase} in {where}'


def join_en(xs):
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]


MONTHS = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth', 'eleventh',
          'twelfth']


def quote_of(text, words):
    """The words of an entry to quote for a record: all of a short entry, else the sentence its words are in, or 200
    characters of that around them (the entries that tell the weather of many towns are long)."""
    t = text.replace('「', '').replace('」', '')
    key = re.split('[，、]', words)[0][:6] if words else ''
    i = t.find(key) if key else -1
    if len(t) <= 200 or i < 0:
        return t[:200] + ('…' if len(t) > 200 else '')
    a = t.rfind('。', 0, i) + 1
    b = t.find('。', i)
    b = len(t) if b < 0 else b + 1
    if b - a > 200:
        a = max(a, i - 60)
        b = min(len(t), a + 200)
    return ('…' if a > 0 else '') + t[a:b] + ('…' if b < len(t) else '')


def when_en(month, day, leap):
    if not month:
        return ''
    return f'the {"intercalary " if leap else ""}{MONTHS[month - 1]} month, day {day}'


ORDINALS = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth', 'eleventh',
            'twelfth', 'thirteenth', 'fourteenth', 'fifteenth', 'sixteenth', 'seventeenth', 'eighteenth', 'nineteenth',
            'twentieth']
TIMES = {1: 'once', 2: 'twice'}


def ordinal(n):
    if n <= 20:
        return ORDINALS[n - 1]
    return f'{n}{"th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")}'


def book_en(r):
    """The Veritable Records of King Sejong (世宗實錄); the Daily Records of Yeonsangun (燕山君日記), a king deposed."""
    if r['king'].endswith('君'):
        draft = ', the draft' if '中草本' in r['title'] else ''
        return f'the Daily Records of {r["king_en"]} ({r["king"]}日記{draft})'
    return f'the Veritable Records of King {r["king_en"]} ({r["king"]}實錄)'


def load_known(data):
    """{year: [(label, lon, lat)]} of our disasters and epidemics in and around Korea, 1390 to 1802."""
    known = collections.defaultdict(list)
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < 1390 or int(m.group(1)) > 1802:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []):
            if re.match(r'tp1y\d+x\d+$', str(e.get('i', ''))):        # ours, from an earlier run
                continue
            y, lo, la = e.get('y'), e.get('lo'), e.get('la')
            if y is None or lo is None or la is None or not 1390 <= y <= 1802:
                continue
            if 124 <= lo <= 131 and 33 <= la <= 43 and e.get('t') in ('disaster', 'epidemic'):
                known[y].append((e.get('l', ''), lo, la))
    return known


WORDS = {'earthquake': r'earthquake|quake', 'famine': r'famine|starv', 'smallpox': r'smallpox|pox|epidemic',
         'epidemic': r'epidemic|plague|disease|pestilence', 'drought': r'drought', 'locusts': r'locust',
         'crop pests': r'pest|insect|locust',
         'floods': r'flood', 'landslides': r'landslide', 'a storm surge': r'surge|tsunami', 'hail': r'hail',
         'frost': r'frost', 'a storm': r'storm|typhoon|wind', 'cattle plague': r'cattle|rinderpest|murrain'}


def known_as(r, known):
    """The label of one of our events that tells this record's disaster: the same kind, the same year (or the next or
    last, but for earthquakes), within 120 km."""
    for dy in ((0,) if r['nouns'][0] == 'earthquake' else (0, -1, 1)):
        for label, lo, la in known.get(r['y'] + dy, ()):
            if not any(re.search(WORDS[n], label, re.I) for n in r['nouns']):
                continue
            if ((lo - r['lon']) * 0.8) ** 2 + (la - r['lat']) ** 2 < 1.1 ** 2:
                return label
    return None


def main():
    args = sys.argv[1:]
    tools = os.path.dirname(os.path.abspath(__file__))
    data = args[args.index('--data') + 1] if '--data' in args else os.path.join(os.path.dirname(tools), 'data')
    out_path = args[args.index('--out') + 1] if '--out' in args else os.path.join(tools, 'curated', 'added',
                                                                                    'joseon_sillok.json')
    verbose = '--verbose' in args
    gr.load_unihan()
    load_counties()
    load_units()
    recs, log = [], []
    for reign, king, king_en, base in REIGNS:
        for word in year_pages(reign):
            title = INDEX + '/' + reign + '/' + word
            raw = get(title)
            y, ok = year_of(base, word, raw)
            if not ok:
                log.append(f'{title}: the year {y} by the sexagenary year')
            if y > 1800:
                continue
            n_word = '卽位年' if word == '卽位年' else word
            for month, day, leap, text in entries(raw):
                for subs, nouns, words in read(text):
                    if not nouns:
                        continue
                    for prov, cs in subs:
                        w = where_of(prov, cs, y)
                        if not w:
                            continue
                        if prov in ('京城', '全國') and not capital_worthy(nouns, words, text):
                            continue                  # the weather of the capital: 雨雹。 隕霜。 大風。 旱。
                        last = recs[-1] if recs else None
                        if last and last['text'] == text and last['title'] == title and last['where'] == w[0] \
                                and (last['lon'], last['lat']) == (w[1], w[2]) and last['prov'] == prov:
                            last['nouns'] = [n for n, _ in NATURE_ORDER if n in set(last['nouns']) | set(nouns)]
                            continue
                        recs.append(dict(y=y, king=king, king_en=king_en, word=n_word, title=title, month=month,
                                         day=day, leap=leap, where=w[0], lon=w[1], lat=w[2], cc=w[3], counties=w[4],
                                         at=w[5], prov=prov, nouns=nouns, text=text, words=words))
    if verbose:
        print('\n'.join(log), file=sys.stderr)

    groups, order = {}, []
    for r in recs:
        key = (r['y'], r['where'], tuple(r['nouns']))
        if key in groups:
            g = groups[key]
            g['again'] += 1
            for c in r['counties']:
                if c not in g['more']:
                    g['more'].append(c)
            continue
        r['again'], r['more'] = 0, []
        groups[key] = r
        order.append(r)

    known = load_known(data)
    final = []
    for r in order:
        hit = known_as(r, known)
        if hit:
            if verbose:
                print(f'known: {r["y"]} {label_of(r["nouns"], r["where"])}  <=  {hit}', file=sys.stderr)
            continue
        final.append(r)
    print(f'{len(recs)} records of {len(order)} after folding; {len(order) - len(final)} already in our events',
          file=sys.stderr)

    events = []
    final.sort(key=lambda r: (r['y'], r['month'] or 0, r['day'] or 0))
    for n, r in enumerate(final, 1):
        reign_year = ('the year of his accession' if r['word'] == '卽位年' else
                      f'the {ordinal(cnum(r["word"][:-1]))} year of his reign')
        when = when_en(r['month'], r['day'], r['leap'])
        d = (f'Recorded in {book_en(r)}, {reign_year} ({r["y"]}){", " + when if when else ""}: '
             f'「{quote_of(r["text"], r["words"])}」.')
        if r['counties'] and r['prov'] is None:
            d += f' It names {join_en(r["counties"][:12])}{" and others" if len(r["counties"]) > 12 else ""} too.'
        elif r['counties'] and r['prov'] != '京城':
            d += f' The places named: {join_en(r["counties"][:12])}{" and others" if len(r["counties"]) > 12 else ""}.'
        if r['again']:
            d += (f' The records tell of it {TIMES.get(r["again"], str(r["again"]) + " times")} more that year'
                  + (f', at {join_en(r["more"][:8])}{" and others" if len(r["more"]) > 8 else ""}' if r['more'] else '')
                  + '.')
        if r['prov'] == '京城' and re.search('|'.join(CAPITAL_WORDS), r['words'] or ''):
            d += ' The map puts it at the capital.'
        elif r['prov'] == '京城':
            d += ' The records name no place; the map puts it at the capital.'
        elif r['prov'] == '全國':
            d += ' The records tell it of the whole country; the map puts it at the capital.'
        elif r['at']:
            d += f' The map puts it at {r["at"]}.'
        elif r['prov'] == '濟州':
            d += ' The map puts it at Jeju.'
        else:
            d += ' The map puts it at the middle of the province.'
        events.append({'i': f'tp1y{r["y"]}x{n}', 'l': label_of(r['nouns'], r['where']), 'y': r['y'],
                       't': TYPE.get(r['nouns'][0], 'disaster'), 's': 1,
                       'src': BASE + urllib.parse.quote(r['title']), 'srcn': f'Joseon Sillok, {r["king_en"]} '
                       + ('year of accession' if r['word'] == '卽位年' else f'year {cnum(r["word"][:-1])}'),
                       'ds': 'public domain', 'd': d, 'lo': r['lon'], 'la': r['lat'], 'ap': 1, 'mc': r['cc']})
    obj = {'source': ('the Veritable Records of the Joseon dynasty (朝鮮王朝實錄), the text of Wikisource (public '
                      'domain), ' + BASE + urllib.parse.quote(INDEX) + ', as tools/joseon_sillok.py reads it'),
           'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    print(f'wrote {len(events)} events to {out_path}: ' +
          ', '.join(f'{k} {v}' for k, v in collections.Counter(e['l'].split(' in ')[0] for e in events).most_common()),
          file=sys.stderr)
    if kr.MISSING:
        print('characters without a Korean reading: ' + ''.join(sorted(kr.MISSING)), file=sys.stderr)


if __name__ == '__main__':
    main()
