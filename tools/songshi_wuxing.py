#!/usr/bin/env python3
"""The disasters of the treatise of the Five Elements (五行志) of the Song History (宋史, volumes 61 to 67), 960-1279,
from the punctuated text of Wikisource (維基文庫點校本, public domain): floods; heavy snow and cold that killed or froze
the rivers; killing frosts; hail; locusts and other crop pests; epidemics; great fires; heavy rains that did harm; rats
that ate the crops; droughts; famines; storms that did harm; earthquakes; landslides.

The treatise lists the omens of the Five Elements by kind, a paragraph to a reign or so, the years by era name
(建隆三年春，延、寧二州雪盈尺。…). Its kinds have no headings on Wikisource: a kind's list starts where the years go
back to the start of the dynasty, and the lists this tool reads are named in KINDS (volume, list) (the order of
the treatise; a check stops the tool if the lists move). A record is a sentence of such a list (split at 。 and ；)
whose words tell that disaster (a flood: 大水, 河決, 漂, 溺…; an earthquake: 地震, 地動…), and for some kinds some
harm (HARM: snow that killed or lay feet deep, rains that broke dykes, a storm that tore up trees…); a fire only when
it burned a thousand houses or more, or a whole town. Its year is the era's year, its month the lunar month (or the
season).

Its places are the prefectures (州, 府, 軍, 監) it names, under their names of the time or of later (杭州 and 臨安府
are one), with lists read out (江陵、常德、德安府、復、嶽、澧州 → six prefectures); the counties it names (黃岩縣),
from the county lists of the treatise of geography (宋史 卷八十五–九十), at today's county of the same name near
their prefecture's seat (Wikidata) or else at that seat; the circuits and regions (兩浙, 江東, 淮南…), at their
middle; and the capital (京師, 行在: Kaifeng to 1126, then the court's seat: Yangzhou, Hangzhou, Shaoxing, and from
1132 Lin'an, today's Hangzhou). The prefectures' seats are set by hand (PREF: the town the seat was in, at today's
unit of that town, Wikidata), with the prefecture's name in pinyin and today's town. A sentence's places within
150 km of each other make one record, at the first of them (an earthquake's, within 400 km: one shock is felt far);
places farther apart make records of their own. An earthquake that names no place is put at the capital, and so is
a drought, famine, flood, plague of locusts or epidemic that the sentence tells of the whole realm (天下, 諸路,
郡國…: "across the realm"); any other sentence must name a place, or it is left out, and so is a sentence that names
a place this tool does not know (logged). A famine sentence that tells only of the crops lost (亡麥, 無禾) is a
record of failed harvests.

Left out: the omens that are not disasters (the Yellow River running clear, sweet springs, odd births, thunder, fog,
colours, strange beasts and plants), the prayers for rain that tell no drought, the locusts that did no harm (不爲災,
抱草死), and the disasters our other events already tell (the same kind, the same year, within 150 km). Records fold
by year, place and kind (the other times of a year in the description).

Output tools/curated/added/songshi_wuxing.json, ids tp1q{year}x{n}.

    python3 tools/songshi_wuxing.py --data data [--out FILE]
"""
import collections
import io
import json
import math
import os
import re
import sys
import unicodedata
import urllib.parse
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fetch, sparql  # noqa: E402
from samguk_sagi import UNIHAN  # noqa: E402

TOOLS = os.path.dirname(os.path.abspath(__file__))
BOOK = '宋史 (維基文庫點校本)'
FIVE = ('061', '062', '063', '065', '066', '067')   # 064 is all omens (good harvests, phoenixes, lights in the sky)
GEO = ('085', '086', '087', '088', '089', '090')


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def title_of(vol):
    return f'{BOOK}/卷{vol}'


def page(vol):
    url = 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title_of(vol)) + '?action=raw'
    raw = fetch(url, cache_key='song|' + title_of(vol), ext='.txt', min_gap=12.0)
    return raw.decode('utf-8') if isinstance(raw, bytes) else raw


def link(vol):
    return 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title_of(vol))


# ---------------------------------------------------------------- eras
ERAS = [('建隆', 960, 'Jianlong'), ('乾德', 963, 'Qiande'), ('開寶', 968, 'Kaibao'), ('太平興國', 976, 'Taiping Xingguo'),
        ('雍熙', 984, 'Yongxi'), ('端拱', 988, 'Duangong'), ('淳化', 990, 'Chunhua'), ('至道', 995, 'Zhidao'),
        ('咸平', 998, 'Xianping'), ('景德', 1004, 'Jingde'), ('大中祥符', 1008, 'Dazhong Xiangfu'), ('天禧', 1017, 'Tianxi'),
        ('乾興', 1022, 'Qianxing'), ('天聖', 1023, 'Tiansheng'), ('明道', 1032, 'Mingdao'), ('景祐', 1034, 'Jingyou'),
        ('寶元', 1038, 'Baoyuan'), ('康定', 1040, 'Kangding'), ('慶曆', 1041, 'Qingli'), ('皇祐', 1049, 'Huangyou'),
        ('至和', 1054, 'Zhihe'), ('嘉祐', 1056, 'Jiayou'), ('治平', 1064, 'Zhiping'), ('熙寧', 1068, 'Xining'),
        ('元豐', 1078, 'Yuanfeng'), ('元祐', 1086, 'Yuanyou'), ('紹聖', 1094, 'Shaosheng'), ('元符', 1098, 'Yuanfu'),
        ('建中靖國', 1101, 'Jianzhong Jingguo'), ('崇寧', 1102, 'Chongning'), ('大觀', 1107, 'Daguan'),
        ('政和', 1111, 'Zhenghe'), ('重和', 1118, 'Chonghe'), ('宣和', 1119, 'Xuanhe'), ('靖康', 1126, 'Jingkang'),
        ('建炎', 1127, 'Jianyan'), ('紹興', 1131, 'Shaoxing'), ('隆興', 1163, 'Longxing'), ('乾道', 1165, 'Qiandao'),
        ('淳熙', 1174, 'Chunxi'), ('紹熙', 1190, 'Shaoxi'), ('慶元', 1195, 'Qingyuan'), ('嘉泰', 1201, 'Jiatai'),
        ('開禧', 1205, 'Kaixi'), ('嘉定', 1208, 'Jiading'), ('寶慶', 1225, 'Baoqing'), ('紹定', 1228, 'Shaoding'),
        ('端平', 1234, 'Duanping'), ('嘉熙', 1237, 'Jiaxi'), ('淳祐', 1241, 'Chunyou'), ('寶祐', 1253, 'Baoyou'),
        ('開慶', 1259, 'Kaiqing'), ('景定', 1260, 'Jingding'), ('咸淳', 1265, 'Xianchun'), ('德祐', 1275, 'Deyou'),
        ('景炎', 1276, 'Jingyan'), ('祥興', 1278, 'Xiangxing')]
ERA = {z: y for z, y, _ in ERAS}
ERA_EN = {z: e for z, _, e in ERAS}
ERA_LEN = {z: (ERAS[i + 1][1] - y + 1 if i + 1 < len(ERAS) else 2) for i, (z, y, _) in enumerate(ERAS)}
ERA_RE = '|'.join(sorted(ERA, key=len, reverse=True))
NUMS = '一二三四五六七八九十'


def cnum(s):
    if s == '元':
        return 1
    total = cur = 0
    for ch in s:
        if ch == '十':
            total += (cur or 1) * 10
            cur = 0
        else:
            cur = NUMS.index(ch) + 1
    return total + cur


# ---------------------------------------------------------------- text
TRAD = None
# simplified characters that the treatise also uses as they are (台州, 皇后, 云)
KEEP = set('台后余里干谷云斗面冲卷征松胡系只舍朴仆千丑几了才致范姜表占术适咸秋冬出曲御向克合并沈涂准涌游郁志周朱采'
           '家同于折注制蒙奸板累回辟旋')
PREFER = {'尽': '盡', '历': '曆', '复': '復', '发': '發', '获': '獲', '钟': '鐘', '坏': '壞', '叶': '葉', '苏': '蘇'}
# variants of the edition → the forms of the gazetteer below
VAR = {'靑': '青', '淸': '清', '鎭': '鎮', '髙': '高', '甯': '寧', '戸': '戶', '眞': '真', '衞': '衛', '敎': '教',
       '鄕': '鄉', '巻': '卷', '暦': '曆', '産': '產', '黄': '黃', '温': '溫', '嶽': '岳', '舘': '館', '祕': '秘',
       '冦': '寇', '晋': '晉', '庻': '庶', '峯': '峰', '叙': '敘', '敍': '敘', '恊': '協', '徳': '德', '囬': '回',
       '亷': '廉', '査': '查', '湻': '淳', '頴': '潁', '穎': '潁', '彊': '疆', '夀': '壽', '絶': '絕', '虚': '虛',
       '奬': '獎', '脩': '修', '衆': '眾', '槪': '概', '嶲': '巂', '爲': '為', '毁': '毀', '歴': '歷', '呉': '吳',
       '茘': '荔', '掲': '揭', '鷄': '雞', '縁': '緣', '巣': '巢', '渉': '涉', '楡': '榆', '塲': '場', '筦': '莞',
       '觌焉': '鄢', '钜': '鉅', '复': '復'}
# slips of the edition or of the conversion
FIX = [('鹹淳', '咸淳'), ('咸三九年', '咸淳九年'), ('曆亭', '歷亭'), ('余杭', '餘杭'), ('慶曆，六年', '慶曆六年'),
       ('陽谷', '陽穀'), ('于潛', '於潛'), ('魚台縣', '魚臺縣'), ('番昜', '鄱陽'), ('番陽', '鄱陽'), ('諸既', '諸暨'),
       ('範縣', '范縣'), ('里安', '瑞安')]


def load_trad():
    """Simplified → traditional (Unihan kTraditionalVariant), for the two volumes Wikisource has in simplified."""
    global TRAD
    z = zipfile.ZipFile(io.BytesIO(fetch(UNIHAN, cache_key='unihan|zip', ext='.zip', min_gap=2.0)))
    TRAD = {}
    for line in z.read('Unihan_Variants.txt').decode('utf-8').splitlines():
        p = line.split('\t')
        if len(p) == 3 and p[1] == 'kTraditionalVariant':
            src = chr(int(p[0][2:], 16))
            other = [chr(int(x[2:].split('<')[0], 16)) for x in p[2].split()]
            other = [t for t in other if t != src]
            if other and src not in KEEP:
                TRAD[src] = other[0]
    TRAD.update(PREFER)
    return z


def norm(t):
    for a, b in VAR.items():
        if len(a) > 1:
            t = t.replace(a, b)
    return ''.join(VAR.get(c, c) for c in t)


def clean(raw, simplified):
    raw = re.sub(r'\{\{YL\|([^}|]+)\}\}', r'\1', raw)
    raw = raw.replace('-{', '').replace('}-', '')
    raw = re.sub(r'\{\{[^{}]*\}\}', '', raw)
    raw = re.sub(r'<[^>]+>', '', raw)
    if simplified:
        raw = ''.join(TRAD.get(ch, ch) for ch in raw)
    for a, b in FIX:
        raw = raw.replace(a, b)
    return norm(raw)


def paragraphs(vol):
    simplified = vol in ('065', '066')          # Wikisource has these two volumes in simplified characters
    out = []
    for line in clean(page(vol), simplified).split('\n'):
        line = line.strip().replace('\u3000', '')
        if line and not line.startswith(('|', '=', '{', '}')):
            out.append(line)
    return out


def era_at(p):
    m = re.match(r'^(' + ERA_RE + r')(?:，)?(元|[' + NUMS + r']+)?(年|初|中|末)?', p)
    if not m:
        return None
    return ERA[m.group(1)] + (cnum(m.group(2)) if m.group(2) else 1) - 1


# ---------------------------------------------------------------- kinds
# (volume, list) → kind; the lists of a volume are counted from 0 where its years go back to the dynasty's start
KINDS = {('061', 0): 'floods', ('062', 0): 'snow', ('062', 1): 'frost', ('062', 2): 'hail', ('062', 7): 'locusts',
         ('062', 16): 'epidemic', ('062', 17): 'epidemic', ('063', 0): 'fire', ('065', 3): 'rains',
         ('065', 8): 'rodents', ('066', 2): 'drought', ('067', 0): 'famine', ('067', 1): 'a storm', ('067', 2): 'a storm',
         ('067', 4): 'crop pests', ('067', 7): 'earthquake', ('067', 8): 'landslides'}
# kind → (words the sentence must have, words of harm it must have too (None: none needed), words that undo it)
HARM = (r'漂|溺|沒|壞|毀|頹|圮|死|傷|害|殺|損|枯|拔|折|偃|覆|仆|壓|敗|蕩|浸|淹|潰|饑|飢|殍|流徙|流移|乏食|'
        r'決|嚙|齧|陷|摧')
WORDS = {
    'floods': (r'大水|水災|水害|水患|洪水|河決|河溢|河(?:水)?(?:溢|決|漲|徙)|江(?:水)?(?:溢|漲|決|暴漲)|水(?:溢|漲|暴|大至|入|浸|壞|漂|害|'
               r'傷|損|敗|決|圮|毀|溺|為災|潦|深|至)|潮(?:溢|水|入|壞|漂|害|決)|海(?:溢|潮|水溢|水漲|水入|風)|漂|溺|浸|淹|水[，。；、]|'
               r'水$|漲溢|泛溢|泛漲|溢|漲|山水|溪水|霖潦', None, r'河清|水清|醴泉|甘露'),
    'snow': (r'雪|寒|冰|凍', r'凍死|死|傷|損|殺|斃|饑|流民|流徙|折|深[^，。]{0,4}[尺丈]|盈[^，。]{0,3}[尺丈]|[尺丈]餘|江[^，。]{0,3}冰|河[^，。]{0,3}冰|'
             r'海[^，。]{0,3}冰|湖[^，。]{0,3}冰|井[^，。]{0,3}冰|冰[^，。]{0,4}(?:勝|可|合|厚|堅)', None),
    'frost': (r'霜', r'殺|害|傷|損|枯|死|萎|凋', None),
    'hail': (r'雹', None, None),
    'locusts': (r'蝗|蝻|蝝|飛蝗', None, r'不為災|不害|不食|抱草[^，。]{0,3}死|自死|皆死|飛去|赴海|入海|不入境|化為|為鳥所食'),
    'epidemic': (r'疫|癘', None, None),
    'fire': (r'火|災|燔|焚|燬|燼|爇', r'[千萬](?:[^，。；]{0,4})(?:家|區|間|楹|戶|所|舍|椽|座)|(?:家|區|間|楹|戶|舍|屋|室)[^，。；]{0,3}[千萬]|'
             r'殆盡|幾盡|略盡|皆盡|一空|皆燼|俱燼|為燼|延燒|延燔|燔[^，。；]{0,6}(?:城|郭|市|坊|府)|死者|甚眾|無算|不可勝計|'
             r'不知其數', None),
    'rains': (r'雨|霖|潦', r'漂|溺|沒|壞|毀|頹|圮|死|傷|害|損|敗稼|浸|淹|潰|決|崩|漲|溢|水[^，。]{0,3}(?:入|至)|'
              r'饑|飢|流徙', None),
    'rodents': (r'鼠', r'食|害|傷|損', r'妖|象|化為|占'),
    'drought': (r'旱|不雨|亢陽|暵', None, None),
    'famine': (r'饑|飢|乏食|艱食|餓|相食|殍|饉|歲歉|大歉|民流|亡(?:禾|麥|稻|稼)|無(?:禾|麥)', None, None),
    'a storm': (r'風', r'拔|折|發屋|毀|壞|頹|飛瓦|屋瓦|覆|溺|漂|死|傷|害|損|吹|壓|蕩|仆|偃|揭|飄|颶風', r'^(?:黑風|昏霧)'),
    'crop pests': (r'蟲|蝝|螟|虸蚄|蝗|蝻|螽|蟊|蟘', None, r'不為災|不害|不食|自死|皆死|飛去|抱草'),
    'earthquake': (r'地[^，。；]{0,3}(?:震|動|裂|陷)|(?<!雷)震(?:裂|動|壞)|(?<!雷)大震', None, None),
    'landslides': (r'崩|圮|摧|陷|裂|頹|徙|潰', None, None),
}
NOUN = {'floods': 'Floods', 'snow': 'Heavy snow and cold', 'frost': 'Killing frost', 'hail': 'Hail',
        'locusts': 'Locusts', 'epidemic': 'An epidemic', 'fire': 'A great fire', 'rains': 'Heavy rains',
        'rodents': 'Rats ate the crops', 'drought': 'Drought', 'famine': 'Famine', 'a storm': 'A storm',
        'crop pests': 'Crop pests', 'earthquake': 'Earthquake', 'landslides': 'Landslides'}
SECTION = {'floods': 'the floods (水)', 'snow': 'the cold (恆寒)', 'frost': 'the frosts (霜)', 'hail': 'the hail (雹)',
           'locusts': 'the locusts (蝗)', 'epidemic': 'the epidemics (疫)', 'fire': 'the fires (火)',
           'rains': 'the constant rains (恆雨)', 'rodents': 'the rats (鼠)', 'drought': 'the droughts (恆暘)',
           'famine': 'the famines (饑)', 'a storm': 'the winds (恆風)', 'crop pests': 'the crop pests (蝝, 螟)',
           'earthquake': 'the earthquakes (地震)', 'landslides': 'the landslides (山崩)'}

MONTH = r'閏?(?:正|十一|十二|十|[一二三四五六七八九])月|閏月'
DATE_TOKEN = (r'(?:(?P<era>' + ERA_RE + r')?(?P<year>元|[' + NUMS + r']+)年|(?P<era2>' + ERA_RE +
              r')(?P<when>初|中|末)|(?P<this>是歲|是年|是月|是日|是夕|是夜|是時|明年|翌日|是春|是夏|是秋|是冬|自是|又)|(?P<month>' +
              MONTH + r')|(?P<season>[春夏秋冬])(?![^，。、]{0,3}[州府軍監縣])|(?P<day>[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]'
              r'(?:朔|晦)?|朔|晦)|(?:初|上|中|下)旬|夜|晝|日)')
DATE_RE = re.compile(r'^(?:' + DATE_TOKEN + r')+[，、]?')


def lists(vol):
    """The paragraphs of a volume by list: [[paragraph, …], …]."""
    out = [[]]
    last = None
    for p in paragraphs(vol):
        y = era_at(p)
        if y is not None and last is not None and y < last - 3:
            out.append([])
        if y is not None:
            last = y
        out[-1].append(p)
    return out


def clauses(p):
    """A paragraph's sentences: split at 。, and at ； where a date follows (；八月，…), not where the sentence goes on
    (地震；忻州死者萬九千…)."""
    out = []
    for s in re.split(r'(?<=。)', p):
        parts = s.split('；')
        cur = parts[0]
        for x in parts[1:]:
            m = DATE_RE.match(x)
            if m and m.group(0):
                out.append(cur + '；')
                cur = x
            else:
                cur += '；' + x
        out.append(cur)
    return [x.strip() for x in out if x.strip()]


def sentences():
    """(vol, kind, era, year, month, sentence, body) for each sentence of the lists of KINDS; body is the sentence
    without its date. A year the era did not have (建炎七年), or an era's middle or end (熙寧中), is None."""
    for vol in FIVE:
        for n, paras in enumerate(lists(vol)):
            kind = KINDS.get((vol, n))
            if not kind:
                continue
            era = year = month = None
            for p in paras:
                for sent in clauses(p):
                    m = DATE_RE.match(sent)
                    if m:
                        for mm in re.finditer(DATE_TOKEN, m.group(0)):
                            if mm.group('era') or mm.group('era2'):
                                era = mm.group('era') or mm.group('era2')
                                month = None
                            if mm.group('year'):
                                k = cnum(mm.group('year'))
                                year = ERA[era] + k - 1 if era and k <= ERA_LEN[era] else None
                                month = None
                            elif mm.group('era2'):
                                year = ERA[era] if mm.group('when') == '初' else None
                                month = None
                            if mm.group('this') == '明年' and year:
                                year += 1
                                month = None
                            if mm.group('month'):
                                month = mm.group('month')
                            if mm.group('season'):
                                month = mm.group('season')
                    yield vol, kind, era, year, month, sent, sent[m.end():] if m else sent


def check_lists(stats):
    """Stop if a list of KINDS is not mostly sentences of its kind (Wikisource's text moved)."""
    for k, (n, hit) in stats.items():
        if n < 5 or hit / n < 0.3:
            raise SystemExit(f'list {k} has {hit} of {n} sentences with the words of {KINDS[k]}: '
                             f'have the lists of the treatise moved? (KINDS)')


def month_en(month):
    if not month:
        return ''
    seasons = {'春': 'in spring', '夏': 'in summer', '秋': 'in autumn', '冬': 'in winter'}
    if month in seasons:
        return seasons[month]
    if month == '閏月':
        return 'the intercalary month'
    leap = month.startswith('閏')
    m = month.lstrip('閏').rstrip('月')
    n = 1 if m == '正' else cnum(m)
    words = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth',
             'eleventh', 'twelfth']
    return ('the intercalary ' if leap else 'the ') + words[n - 1] + ' month'


def ordinal(n):
    words = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth']
    if n <= 10:
        return words[n - 1]
    suf = 'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')
    return f'{n}{suf}'


def year_en(era, y):
    return f'the {ordinal(y - ERA[era] + 1)} year of {ERA_EN[era]} ({y})'


# ---------------------------------------------------------------- places
# The prefectures the sentences name: (English name, lon, lat of the seat). The name is the prefecture's in pinyin,
# with today's town of the seat when it is not the same (楚州 Chuzhou (Huai'an)); the seat is at today's unit of the
# old seat's town (Wikidata), set by hand from the treatise of geography and the gazetteers: the seat of 光州 was
# 定城, today's Huangchuan, though the treatise lists 固始 first.
PREF = {
    '開封府': ('Kaifeng', 114.34, 34.80),
    '淄州': ('Zizhou (Zichuan)', 117.97, 36.64),
    '濟南府': ('Jinan', 116.98, 36.67),
    '青州': ('Qingzhou', 118.48, 36.70),
    '密州': ('Mizhou (Zhucheng)', 119.42, 36.00),
    '沂州': ('Yizhou (Linyi)', 118.35, 35.10),
    '淮陽軍': ('Huaiyang commandery (Xiapi, Suining)', 117.94, 33.90),
    '濰州': ('Weizhou (Weifang)', 119.10, 36.72),
    '登州': ('Dengzhou (Penglai)', 120.73, 37.82),
    '萊州': ('Laizhou', 119.93, 37.18),
    '應天府': ('Yingtian (Shangqiu)', 115.65, 34.43),
    '濮州': ('Puzhou (Juancheng)', 115.50, 35.57),
    '東平府': ('Dongping', 116.30, 35.91),
    '徐州': ('Xuzhou', 117.19, 34.26),
    '單州': ('Shanzhou (Shan county)', 116.08, 34.79),
    '興仁府': ('Xingren (Caozhou, Dingtao)', 115.59, 35.14),
    '濟州': ('Jizhou (Juye)', 116.08, 35.38),
    '襲慶府': ('Xiqing (Yanzhou)', 116.83, 35.55),
    '廣濟軍': ('Guangji commandery (Dingtao)', 115.59, 35.14),
    '拱州': ('Gongzhou (Suixian)', 115.06, 34.43),
    '河南府': ('Henan (Luoyang)', 112.42, 34.66),
    '蔡州': ('Caizhou (Runan)', 114.35, 33.00),
    '滑州': ('Huazhou (Hua county)', 114.52, 35.58),
    '順昌府': ('Shunchang (Fuyang)', 115.80, 32.90),
    '潁昌府': ('Yingchang (Xuchang)', 113.82, 34.02),
    '淮寧府': ('Huaining (Chenzhou, Huaiyang)', 114.87, 33.73),
    '鄭州': ('Zhengzhou', 113.66, 34.75),
    '孟州': ('Mengzhou', 112.78, 34.91),
    '汝州': ('Ruzhou', 112.84, 34.17),
    '信陽軍': ('Xinyang', 114.07, 32.13),
    '金州': ('Jinzhou (Ankang)', 109.02, 32.69),
    '襄陽府': ('Xiangyang', 112.15, 32.06),
    '鄧州': ('Dengzhou', 112.08, 32.68),
    '郢州': ('Yingzhou (Zhongxiang)', 112.58, 31.17),
    '均州': ('Junzhou (Danjiangkou)', 111.51, 32.54),
    '唐州': ('Tangzhou (Tanghe)', 112.83, 32.69),
    '光化軍': ('Guanghua commandery (Laohekou)', 111.67, 32.38),
    '隨州': ('Suizhou', 113.37, 31.72),
    '房州': ('Fangzhou (Fang county)', 110.74, 32.05),
    '紹興府': ('Shaoxing', 120.58, 30.00),
    '鎮江府': ('Zhenjiang', 119.45, 32.21),
    '台州': ('Taizhou (Linhai)', 121.14, 28.85),
    '婺州': ('Wuzhou (Jinhua)', 119.65, 29.11),
    '常州': ('Changzhou', 119.97, 31.81),
    '嘉興府': ('Jiaxing', 120.75, 30.75),
    '平江府': ('Pingjiang (Suzhou)', 120.62, 31.30),
    '臨安府': ("Lin'an (Hangzhou)", 120.17, 30.25),
    '建德府': ('Jiande (Yanzhou, Meicheng)', 119.48, 29.55),
    '溫州': ('Wenzhou', 120.66, 28.00),
    '湖州': ('Huzhou', 120.09, 30.89),
    '衢州': ('Quzhou', 118.88, 28.95),
    '慶元府': ('Qingyuan (Mingzhou, Ningbo)', 121.55, 29.88),
    '處州': ('Chuzhou (Lishui)', 119.92, 28.45),
    '江陰軍': ('Jiangyin', 120.27, 31.91),
    '利州': ('Lizhou (Guangyuan)', 105.84, 32.44),
    '西和州': ('Xihe', 105.30, 34.01),
    '洋州': ('Yangzhou (Yang county)', 107.55, 33.22),
    '沔州': ('Mianzhou (Lueyang)', 106.15, 33.33),
    '隆慶府': ('Longqing (Jianzhou, Jiange)', 105.52, 32.29),
    '閬州': ('Langzhou (Langzhong)', 105.97, 31.58),
    '興元府': ('Xingyuan (Hanzhong)', 107.03, 33.08),
    '大安軍': ("Da'an commandery (Ningqiang)", 106.25, 32.83),
    '龍州': ('Longzhou (Pingwu)', 104.53, 32.41),
    '蓬州': ('Pengzhou (Yingshan)', 106.56, 31.08),
    '巴州': ('Bazhou (Bazhong)', 106.76, 31.86),
    '文州': ('Wenzhou (Wen county)', 104.68, 32.94),
    '涪州': ('Fuzhou (Fuling)', 107.28, 29.66),
    '忠州': ('Zhongzhou (Zhong county)', 108.04, 30.30),
    '重慶府': ('Chongqing', 106.57, 29.56),
    '施州': ('Shizhou (Enshi)', 109.47, 30.29),
    '夔州': ('Kuizhou (Fengjie)', 109.46, 31.02),
    '南平軍': ('Nanping commandery (Nanchuan)', 107.09, 29.16),
    '雲安軍': ("Yun'an commandery (Yunyang)", 108.70, 30.93),
    '大寧監': ('Daning (Wuxi)', 109.62, 31.40),
    '萬州': ('Wanzhou', 108.47, 30.90),
    '梁山軍': ('Liangshan commandery (Liangping)', 107.79, 30.67),
    '紹慶府': ('Shaoqing (Qianzhou, Pengshui)', 108.17, 29.29),
    '開州': ('Kaizhou', 108.40, 31.17),
    '達州': ('Dazhou', 107.50, 31.21),
    '歸州': ('Guizhou (Zigui)', 110.97, 30.82),
    '潮州': ('Chaozhou', 116.63, 23.67),
    '英德府': ('Yingde', 113.40, 24.19),
    '連州': ('Lianzhou', 112.37, 24.79),
    '廣州': ('Guangzhou', 113.26, 23.13),
    '新州': ('Xinzhou (Xinxing)', 112.22, 22.70),
    '封州': ('Fengzhou (Fengkai)', 111.50, 23.44),
    '梅州': ('Meizhou', 116.12, 24.30),
    '循州': ('Xunzhou (Longchuan)', 115.25, 24.10),
    '惠州': ('Huizhou', 114.42, 23.11),
    '韶州': ('Shaozhou (Shaoguan)', 113.59, 24.80),
    '肇慶府': ('Zhaoqing', 112.47, 23.05),
    '德慶府': ('Deqing', 111.78, 23.14),
    '南雄州': ('Nanxiong', 114.31, 25.12),
    '邕州': ('Yongzhou (Nanning)', 108.31, 22.82),
    '昭州': ('Zhaozhou (Pingle)', 110.64, 24.64),
    '賓州': ('Binzhou (Binyang)', 108.32, 22.54),
    '靜江府': ('Jingjiang (Guilin)', 110.28, 25.27),
    '欽州': ('Qinzhou', 108.62, 21.95),
    '象州': ('Xiangzhou (Guangxi)', 109.75, 24.02),
    '雷州': ('Leizhou', 110.08, 20.91),
    '梧州': ('Wuzhou (Guangxi)', 111.32, 23.48),
    '藤州': ('Tengzhou (Teng county)', 110.92, 23.38),
    '橫州': ('Hengzhou', 109.27, 22.69),
    '潯州': ('Xunzhou (Guiping)', 110.08, 23.40),
    '廉州': ('Lianzhou (Hepu)', 109.20, 21.67),
    '高州': ('Gaozhou', 110.85, 21.91),
    '瓊州': ('Qiongzhou (Haikou)', 110.38, 19.98),
    '白州': ('Baizhou (Bobai)', 109.97, 22.28),
    '吉陽軍': ('Jiyang commandery (Yacheng, Sanya)', 109.17, 18.36),
    '慶遠府': ('Qingyuan (Yizhou, Hechi)', 108.58, 24.47),
    '柳州': ('Liuzhou', 109.43, 24.33),
    '容州': ('Rongzhou (Rong county)', 110.55, 22.87),
    '貴州': ('Guizhou (Guigang)', 109.59, 23.11),
    '鬱林州': ('Yulin', 110.15, 22.63),
    '化州': ('Huazhou (Guangdong)', 110.63, 21.65),
    '昌化軍': ('Changhua commandery (Danzhou)', 109.58, 19.50),
    '成都府': ('Chengdu', 104.06, 30.66),
    '綿州': ('Mianzhou (Mianyang)', 104.74, 31.47),
    '嘉定府': ('Jiading (Jiazhou, Leshan)', 103.76, 29.59),
    '石泉軍': ('Shiquan commandery (Beichuan)', 104.46, 31.83),
    '簡州': ('Jianzhou (Jianyang)', 104.55, 30.39),
    '邛州': ('Qiongzhou (Qionglai)', 103.46, 30.41),
    '崇慶府': ('Shuzhou (Chongzhou)', 103.67, 30.64),
    '漢州': ('Hanzhou (Guanghan)', 104.28, 30.98),
    '雅州': ("Yazhou (Ya'an)", 103.00, 29.98),
    '眉州': ('Meizhou (Meishan)', 103.84, 30.06),
    '黎州': ('Lizhou (Hanyuan)', 102.67, 29.35),
    '彭州': ('Pengzhou', 103.94, 30.99),
    '永康軍': ('Yongkang commandery (Dujiangyan)', 103.62, 30.99),
    '威州': ('Weizhou (Li county, Sichuan)', 103.17, 31.44),
    '茂州': ('Maozhou (Mao county)', 103.85, 31.68),
    '陝州': ('Shanzhou (Sanmenxia)', 111.19, 34.77),
    '河中府': ('Hezhong (Puzhou, Yongji)', 110.44, 34.87),
    '鄜州': ('Fuzhou (Fu county)', 109.37, 35.99),
    '延安府': ("Yan'an", 109.49, 36.59),
    '京兆府': ("Jingzhao (Xi'an)", 108.94, 34.26),
    '商州': ('Shangzhou', 109.93, 33.87),
    '寧州': ('Ningzhou (Ning county)', 107.92, 35.50),
    '慶陽府': ('Qingyang (Qingzhou, Qingcheng)', 107.89, 36.00),
    '虢州': ('Guozhou (Lingbao)', 110.88, 34.52),
    '解州': ('Xiezhou (Yuncheng)', 110.99, 35.02),
    '耀州': ('Yaozhou', 108.97, 34.91),
    '同州': ('Tongzhou (Dali)', 109.94, 34.80),
    '保安軍': ("Bao'an commandery (Zhidan)", 108.76, 36.82),
    '華州': ('Huazhou (Weinan)', 109.70, 34.45),
    '邠州': ('Binzhou (Shaanxi)', 108.08, 35.04),
    '坊州': ('Fangzhou (Huangling)', 109.26, 35.58),
    '環州': ('Huanzhou (Huan county)', 107.30, 36.57),
    '丹州': ('Danzhou (Yichuan)', 110.17, 36.05),
    '乾州': ('Qianzhou (Qian county)', 108.24, 34.53),
    '寧國府': ('Ningguo (Xuanzhou, Xuancheng)', 118.75, 30.95),
    '信州': ('Xinzhou (Shangrao)', 117.96, 28.44),
    '太平州': ('Taiping (Dangtu)', 118.49, 31.55),
    '饒州': ('Raozhou (Poyang)', 116.82, 29.24),
    '徽州': ('Huizhou (She county)', 118.42, 29.87),
    '廣德軍': ('Guangde', 119.41, 30.90),
    '池州': ('Chizhou', 117.48, 30.66),
    '建康府': ('Jiankang (Nanjing)', 118.78, 32.06),
    '南康軍': ('Nankang commandery (Lushan)', 116.04, 29.45),
    '隆興府': ('Longxing (Hongzhou, Nanchang)', 115.89, 28.68),
    '吉州': ("Jizhou (Ji'an)", 114.98, 27.12),
    '江州': ('Jiangzhou (Jiujiang)', 116.00, 29.70),
    '贛州': ('Ganzhou', 114.93, 25.83),
    '臨江軍': ('Linjiang commandery (Zhangshu)', 115.54, 28.07),
    '瑞州': ("Ruizhou (Gao'an)", 115.37, 28.42),
    '撫州': ('Fuzhou (Linchuan)', 116.36, 27.98),
    '興國軍': ('Xingguo commandery (Yangxin)', 115.21, 29.84),
    '袁州': ('Yuanzhou (Yichun)', 114.38, 27.80),
    '建昌軍': ('Jianchang commandery (Nancheng)', 116.70, 27.52),
    '南安軍': ("Nan'an commandery (Dayu)", 114.31, 25.44),
    '開德府': ('Kaide (Chanzhou, Puyang)', 115.03, 35.76),
    '雄州': ('Xiongzhou (Xiong county)', 116.20, 39.05),
    '大名府': ('Daming', 115.14, 36.28),
    '滄州': ('Cangzhou', 116.84, 38.30),
    '霸州': ('Bazhou', 116.39, 39.12),
    '博州': ('Bozhou (Liaocheng)', 115.98, 36.45),
    '河間府': ('Hejian', 116.09, 38.45),
    '莫州': ('Mozhou (Renqiu)', 116.10, 38.71),
    '冀州': ('Jizhou (Hebei)', 115.57, 37.55),
    '棣州': ('Dizhou (Huimin)', 117.50, 37.48),
    '清州': ('Qingzhou (Qing county)', 116.83, 38.58),
    '恩州': ('Enzhou (Qinghe)', 115.67, 37.07),
    '濱州': ('Binzhou (Shandong)', 118.01, 37.38),
    '保定軍': ("Baoding commandery (Wen'an)", 116.45, 38.87),
    '德州': ('Dezhou (Lingcheng)', 116.57, 37.33),
    '永靜軍': ('Yongjing commandery (Dongguang)', 116.53, 37.88),
    '永寧軍': ('Yongning commandery (Lixian)', 115.58, 38.49),
    '順安軍': ("Shun'an commandery (Gaoyang)", 115.77, 38.69),
    '信安軍': ("Xin'an commandery (Bazhou)", 116.39, 39.12),
    '保州': ('Baozhou (Baoding)', 115.48, 38.87),
    '衛州': ('Weizhou (Weihui)', 114.06, 35.40),
    '磁州': ('Cizhou (Ci county)', 114.38, 36.36),
    '信德府': ('Xinde (Xingzhou, Xingtai)', 114.47, 37.07),
    '相州': ('Xiangzhou (Anyang)', 114.35, 36.10),
    '懷州': ('Huaizhou (Qinyang)', 112.93, 35.09),
    '洺州': ('Mingzhou (Yongnian)', 114.49, 36.78),
    '真定府': ('Zhending (Zhengding)', 114.56, 38.15),
    '深州': ('Shenzhou', 115.55, 38.00),
    '浚州': ('Xunzhou (Xun county)', 114.54, 35.67),
    '慶源府': ('Qingyuan (Zhaozhou, Zhao county)', 114.77, 37.76),
    '中山府': ('Zhongshan (Dingzhou)', 114.98, 38.52),
    '祁州': ('Qizhou (Anguo)', 115.32, 38.42),
    '安肅軍': ('Ansu commandery (Xushui)', 115.64, 39.02),
    '廣信軍': ('Guangxin commandery (Xushui)', 115.64, 39.02),
    '永定軍': ('Yongding commandery (Shenze)', 115.20, 38.18),
    '代州': ('Daizhou (Dai county)', 112.96, 39.06),
    '太原府': ('Taiyuan', 112.54, 37.87),
    '絳州': ('Jiangzhou (Xinjiang)', 111.22, 35.62),
    '忻州': ('Xinzhou (Shanxi)', 112.72, 38.42),
    '隆德府': ('Longde (Luzhou, Changzhi)', 113.11, 36.20),
    '隰州': ('Xizhou (Xi county)', 110.93, 36.69),
    '嵐州': ('Lanzhou (Lan county)', 111.67, 38.28),
    '石州': ('Shizhou (Lishi)', 111.13, 37.51),
    '寧化軍': ('Ninghua commandery (Ningwu)', 112.30, 39.00),
    '平定軍': ('Pingding', 113.63, 37.80),
    '澤州': ('Zezhou (Jincheng)', 112.85, 35.49),
    '麟州': ('Linzhou (Shenmu)', 110.49, 38.84),
    '府州': ('Fuzhou (Fugu)', 111.06, 39.03),
    '威勝軍': ('Weisheng commandery (Qin county)', 112.69, 36.76),
    '汾州': ('Fenzhou (Fenyang)', 111.78, 37.27),
    '遼州': ('Liaozhou (Zuoquan)', 113.37, 37.08),
    '晉州': ('Jinzhou (Linfen)', 111.51, 36.08),
    '慈州': ('Cizhou (Ji county)', 110.67, 36.10),
    '憲州': ('Xianzhou (Jingle)', 111.93, 38.36),
    '岢嵐軍': ('Kelan commandery', 111.57, 38.70),
    '火山軍': ('Huoshan commandery (Hequ)', 111.14, 39.38),
    '保德軍': ('Baode commandery', 111.08, 39.02),
    '楚州': ("Chuzhou (Huai'an)", 119.14, 33.51),
    '揚州': ('Yangzhou', 119.44, 32.39),
    '泰州': ('Taizhou (Jiangsu)', 119.90, 32.48),
    '泗州': ('Sizhou (Xuyi)', 118.51, 33.00),
    '真州': ('Zhenzhou (Yizheng)', 119.16, 32.27),
    '宿州': ('Suzhou (Anhui)', 116.97, 33.63),
    '亳州': ('Bozhou', 115.77, 33.86),
    '滁州': ('Chuzhou (Anhui)', 118.31, 32.31),
    '高郵軍': ('Gaoyou', 119.44, 32.78),
    '海州': ('Haizhou (Lianyungang)', 119.13, 34.57),
    '通州': ('Tongzhou (Nantong)', 120.89, 31.98),
    '安東州': ('Andong (Lianshui)', 119.27, 33.77),
    '盱眙軍': ('Xuyi commandery', 118.51, 33.00),
    '天長軍': ('Tianchang commandery', 119.00, 32.69),
    # outside the treatise of geography (the north-west lost to the Xi Xia, the Liao's Youzhou) or under other names
    '集州': ('Jizhou (Nanjiang)', 106.84, 32.36),
    '竇州': ('Douzhou (Xinyi)', 110.94, 22.36),
    '隆州': ('Longzhou (Renshou)', 104.14, 30.00),
    '靈州': ('Lingzhou (Lingwu)', 106.33, 38.09),
    '夏州': ('Xiazhou (Tongwan, Jingbian)', 108.85, 37.99),
    '綏州': ('Suizhou (Suide)', 110.26, 37.51),
    '涼州': ('Liangzhou (Wuwei)', 102.64, 37.93),
    '幽州': ('Youzhou (Beijing)', 116.35, 39.88),
    '慶成軍': ('Qingcheng commandery (Ronghe, Wanrong)', 110.55, 35.42),
    '招信軍': ('Zhaoxin commandery (Xuyi)', 118.51, 33.00),
    '和州': ('Hezhou (He county)', 118.30, 31.73),
    '廬州': ('Luzhou (Hefei)', 117.28, 31.86),
    '蘄州': ('Qizhou (Qichun)', 115.43, 30.24),
    '壽春府': ('Shouchun (Shouzhou)', 116.78, 32.58),
    '安慶府': ('Anqing', 117.03, 30.50),
    '舒州': ('Shuzhou (Qianshan)', 116.57, 30.64),
    '濠州': ('Haozhou (Fengyang)', 117.56, 32.87),
    '無爲軍': ('Wuwei commandery', 117.92, 31.30),
    '光州': ('Guangzhou (Huangchuan)', 115.14, 32.15),
    '黃州': ('Huangzhou (Huanggang)', 114.88, 30.44),
    '安豐軍': ('Anfeng commandery (Shou county)', 116.78, 32.58),
    '六安軍': ("Lu'an commandery", 116.51, 31.75),
    '潼川府': ('Tongchuan (Zizhou, Santai)', 105.09, 31.09),
    '普州': ('Puzhou (Anyue)', 105.33, 30.10),
    '資州': ('Zizhou (Zizhong)', 104.84, 29.77),
    '合州': ('Hezhou (Hechuan)', 106.26, 29.99),
    '昌州': ('Changzhou (Dazu)', 105.72, 29.70),
    '榮州': ('Rongzhou (Rong county)', 104.42, 29.45),
    '瀘州': ('Luzhou', 105.44, 28.89),
    '寧西軍': ("Ningxi commandery (Guang'an)", 106.63, 30.47),
    '富順監': ('Fushun', 104.98, 29.18),
    '順慶府': ('Shunqing (Guozhou, Nanchong)', 106.08, 30.80),
    '懷安軍': ("Huai'an commandery (Jintang)", 104.43, 30.86),
    '遂寧府': ('Suining', 105.57, 30.51),
    '渠州': ('Quzhou (Qu county)', 106.97, 30.84),
    '敘州': ('Xuzhou (Rongzhou, Yibin)', 104.64, 28.76),
    '長寧軍': ('Changning commandery', 104.92, 28.58),
    '燕山府': ('Yanshan (Beijing)', 116.38, 39.90),
    '福州': ('Fuzhou', 119.30, 26.08),
    '建寧府': ("Jianning (Jianzhou, Jian'ou)", 118.32, 27.04),
    '興化軍': ('Xinghua commandery (Putian)', 119.01, 25.44),
    '泉州': ('Quanzhou', 118.59, 24.91),
    '南劍州': ('Nanjian (Nanping)', 118.17, 26.64),
    '漳州': ('Zhangzhou', 117.66, 24.51),
    '汀州': ('Tingzhou (Changting)', 116.35, 25.84),
    '邵武軍': ('Shaowu', 117.49, 27.34),
    '階州': ('Jiezhou (Wudu)', 104.93, 33.39),
    '成州': ('Chengzhou (Cheng county)', 105.73, 33.74),
    '鳳州': ('Fengzhou (Feng county)', 106.52, 33.91),
    '秦州': ('Qinzhou (Tianshui)', 105.73, 34.58),
    '鳳翔府': ('Fengxiang', 107.39, 34.52),
    '渭州': ('Weizhou (Pingliang)', 106.68, 35.54),
    '鎮戎軍': ('Zhenrong commandery (Guyuan)', 106.28, 36.01),
    '岷州': ('Minzhou (Min county)', 104.04, 34.44),
    '蘭州': ('Lanzhou', 103.83, 36.06),
    '熙州': ('Xizhou (Lintao)', 103.86, 35.38),
    '涇州': ('Jingzhou (Jingchuan)', 107.36, 35.33),
    '原州': ('Yuanzhou (Zhenyuan)', 107.19, 35.68),
    '隴州': ('Longzhou (Long county)', 106.85, 34.89),
    '德順軍': ('Deshun commandery (Jingning)', 105.73, 35.52),
    '河州': ('Hezhou (Linxia)', 103.22, 35.60),
    '通遠軍': ('Tongyuan commandery (Longxi)', 104.64, 35.01),
    '鞏州': ('Gongzhou (Longxi)', 104.64, 35.01),
    '天水軍': ('Tianshui commandery', 105.73, 34.58),
    '鄂州': ('Ezhou (Wuchang)', 114.31, 30.56),
    '江陵府': ('Jiangling (Jingzhou)', 112.19, 30.35),
    '復州': ('Fuzhou (Tianmen)', 113.17, 30.67),
    '漢陽軍': ('Hanyang', 114.27, 30.55),
    '德安府': ("De'an (Anzhou, Anlu)", 113.68, 31.26),
    '岳州': ('Yuezhou (Yueyang)', 113.12, 29.36),
    '常德府': ('Changde', 111.68, 29.04),
    '荊門軍': ('Jingmen', 112.21, 31.04),
    '辰州': ('Chenzhou (Yuanling)', 110.40, 28.46),
    '澧州': ('Lizhou (Li county)', 111.75, 29.64),
    '沅州': ('Yuanzhou (Zhijiang)', 109.69, 27.44),
    '靖州': ('Jingzhou (Hunan)', 109.70, 26.58),
    '壽昌軍': ('Shouchang commandery (Ezhou)', 114.88, 30.40),
    '峽州': ('Xiazhou (Yichang)', 111.28, 30.71),
    '永州': ('Yongzhou', 111.62, 26.22),
    '潭州': ('Tanzhou (Changsha)', 112.97, 28.20),
    '衡州': ('Hengzhou (Hengyang)', 112.59, 26.90),
    '道州': ('Daozhou (Dao county)', 111.59, 25.52),
    '寶慶府': ('Baoqing (Shaozhou, Shaoyang)', 111.47, 27.24),
    '郴州': ('Chenzhou', 113.03, 25.80),
    '桂陽軍': ('Guiyang commandery', 112.73, 25.75),
    '全州': ('Quanzhou (Quan county)', 111.07, 25.93),
    '武岡軍': ('Wugang', 110.63, 26.73),
    '茶陵軍': ('Chaling commandery', 113.54, 26.79),
}

# older or later names of the same prefectures: the text's word → the name of PREF
ALIAS = {
    '杭州': '臨安府', '越州': '紹興府', '蘇州': '平江府', '潤州': '鎮江府', '明州': '慶元府', '秀州': '嘉興府',
    '睦州': '建德府', '嚴州': '建德府', '瑞安府': '溫州', '里安府': '溫州',
    '宣州': '寧國府', '歙州': '徽州', '升州': '建康府', '江寧府': '建康府', '洪州': '隆興府', '虔州': '贛州',
    '筠州': '瑞州', '襄州': '襄陽府', '梓州': '潼川府', '鼎州': '常德府', '朗州': '常德府', '安州': '德安府',
    '荊州': '江陵府', '恭州': '重慶府', '渝州': '重慶府', '嘉州': '嘉定府', '蜀州': '崇慶府', '黔州': '紹慶府',
    '英州': '英德府', '康州': '德慶府', '端州': '肇慶府', '桂州': '靜江府', '宜州': '慶遠府', '邵州': '寶慶府',
    '興州': '沔州', '劍州': '隆慶府', '政州': '龍州', '許州': '潁昌府', '陳州': '淮寧府', '潁州': '順昌府',
    '澶州': '開德府', '瀛州': '河間府', '鎮州': '真定府', '定州': '中山府', '鄆州': '東平府', '曹州': '興仁府',
    '兗州': '襲慶府', '宋州': '應天府', '并州': '太原府', '齊州': '濟南府', '潞州': '隆德府', '邢州': '信德府',
    '趙州': '慶源府', '壽州': '壽春府', '貝州': '恩州', '慶州': '慶陽府', '延州': '延安府', '蒲州': '河中府',
    '永興軍': '京兆府', '果州': '順慶府', '遂州': '遂寧府', '戎州': '敘州',
    '廣安軍': '寧西軍', '乾寧軍': '清州', '通利軍': '浚州', '嶽州': '岳州', '同慶府': '成州',
    '漣水軍': '安東州', '咸淳府': '忠州', '紹熙府': '榮州', '崇慶軍': '崇慶府', '建州': '建寧府', '汴京': '開封府',
    '南京': '應天府', '西京': '河南府', '北京': '大名府', '東京': '開封府', '平陽府': '晉州', '南寧軍': '昌化軍',
    '醴州': '乾州', '益州': '成都府', '陵州': '隆州', '仙井監': '隆州', '建安軍': '真州', '朱崖軍': '吉陽軍',
    '桂陽監': '桂陽軍', '利國監': '徐州', '大原府': '太原府', '太平府': '太平州', '澶淵': '開德府',
}
PREF = {norm(k): v for k, v in PREF.items()}
ALIAS = {norm(k): norm(v) for k, v in ALIAS.items()}
# the loose-rein prefectures of the far south-west (羈縻州) that share a name with a prefecture of PREF
LOOSE = ('鎮州', '蘭州', '文州', '隆州', '平州', '從州', '允州', '庭州', '孚州', '溪州', '地州', '那州', '觀州', '兌州')
# counties of today's name that are not the county of the time: put at the seat of their prefecture (the 江油 of
# 龍州 was today's Pingwu; today's Jiangyou is another town)
AT_SEAT = ('江油', '泌陽')
# counties the treatise of geography no longer lists by that name (浚儀 became 祥符 in 1010)
COUNTY_EXTRA = {'浚儀': '開封府', '景城': '河間府', '昭慶': '慶源府'}

# the circuits and regions: (English name, lon, lat of the middle)
REGION = {
    '河北東路': ('the Hebei East circuit', 116.3, 37.8), '河北西路': ('the Hebei West circuit', 114.6, 37.8),
    '河北': ('Hebei', 115.8, 37.8), '河東路': ('the Hedong circuit (Shanxi)', 112.3, 37.5),
    '河東': ('Hedong (Shanxi)', 112.3, 37.5), '京東東路': ('the Jingdong East circuit', 119.0, 36.6),
    '京東西路': ('the Jingdong West circuit', 116.5, 35.3), '京東': ('Jingdong (Shandong)', 117.5, 35.8),
    '京西南路': ('the Jingxi South circuit', 112.3, 32.5), '京西北路': ('the Jingxi North circuit', 113.5, 34.2),
    '京西': ('Jingxi (western Henan and northern Hubei)', 113.0, 33.5), '陝西': ('Shaanxi', 108.0, 35.0),
    '河南諸州': ('Henan (south of the Yellow River)', 114.3, 34.3),
    '永興軍路': ('the Yongxingjun circuit', 109.0, 34.8), '陝西路': ('Shaanxi', 108.0, 35.0), '秦鳳路': ('the Qinfeng circuit', 105.5, 34.6),
    '熙河路': ('the Xihe circuit', 103.8, 35.5), '涇原路': ('the Jingyuan circuit', 106.5, 35.5),
    '環慶路': ('the Huanqing circuit', 107.5, 36.2), '鄜延路': ('the Fuyan circuit', 109.5, 36.5),
    '淮南東路': ('the Huainan East circuit', 119.3, 33.0), '淮南西路': ('the Huainan West circuit', 117.0, 32.0),
    '淮南': ('Huainan', 118.0, 32.5), '淮東': ('Huaidong (eastern Huainan)', 119.3, 33.0),
    '淮西': ('Huaixi (western Huainan)', 117.0, 32.0), '兩淮': ('the two Huai circuits', 118.0, 32.5),
    '淮甸': ('the Huai country', 118.5, 32.8), '兩浙': ('Liangzhe', 120.3, 30.0),
    '浙東': ('Zhedong (eastern Zhejiang)', 120.8, 29.3), '浙西': ('Zhexi (northern Zhejiang and southern Jiangsu)', 120.2, 30.9),
    '江南東路': ('the Jiangnan East circuit', 118.0, 30.5), '江南西路': ('the Jiangnan West circuit', 115.8, 27.8),
    '江南': ('Jiangnan', 117.0, 29.5), '江東': ('Jiangdong (southern Anhui and Jiangsu)', 118.0, 30.5),
    '江西': ('Jiangxi', 115.8, 27.8), '江淮': ('the Yangtze and Huai lands', 118.0, 31.5),
    '江浙': ('Jiangnan and Zhejiang', 119.5, 30.5), '荊湖南路': ('the Jinghu South circuit (Hunan)', 112.5, 27.0),
    '荊湖北路': ('the Jinghu North circuit (Hubei)', 112.0, 30.0), '湖南': ('Hunan', 112.5, 27.0),
    '湖北': ('Hubei', 112.0, 30.0), '荊湖': ('Jinghu (Hunan and Hubei)', 112.3, 28.5), '福建': ('Fujian', 118.5, 26.0),
    '廣南東路': ('the Guangnan East circuit (Guangdong)', 113.5, 23.5),
    '廣南西路': ('the Guangnan West circuit (Guangxi)', 109.0, 23.5), '廣南': ('Guangnan', 111.0, 23.5),
    '廣東': ('Guangdong', 113.5, 23.5), '廣西': ('Guangxi', 109.0, 23.5), '四川': ('Sichuan', 104.5, 30.5),
    '川蜀': ('Sichuan', 104.5, 30.5), '西川': ('western Sichuan', 104.0, 30.5), '東川': ('eastern Sichuan', 105.5, 30.2),
    '成都府路': ('the Chengdufu circuit', 104.0, 30.5), '成都路': ('the Chengdufu circuit', 104.0, 30.5),
    '潼川府路': ('the Tongchuanfu circuit', 105.5, 30.2), '潼川路': ('the Tongchuanfu circuit', 105.5, 30.2),
    '利州路': ('the Lizhou circuit', 106.0, 32.5), '利路': ('the Lizhou circuit', 106.0, 32.5),
    '夔州路': ('the Kuizhou circuit', 108.5, 30.0), '夔路': ('the Kuizhou circuit', 108.5, 30.0),
}
# two regions in a word (浙東、西: both halves of Zhejiang)
PAIRS = {'浙東、西': ('浙東', '浙西'), '浙東西': ('浙東', '浙西'), '江東、西': ('江東', '江西'), '江東西': ('江東', '江西'),
         '淮東、西': ('淮東', '淮西'), '淮東西': ('淮東', '淮西'), '京東、西': ('京東', '京西'), '京東西': ('京東', '京西'),
         '湖南、北': ('湖南', '湖北'), '湖南北': ('湖南', '湖北'), '廣東、西': ('廣東', '廣西'), '廣東西': ('廣東', '廣西'),
         '淮、浙': ('淮南', '兩浙'), '江、浙': ('江南', '兩浙'), '江、淮': ('江南', '淮南'), '閩、浙': ('福建', '兩浙'),
         '浙、閩': ('兩浙', '福建'), '淮、甸': ('淮甸',)}
CAPITAL = ('京師', '京城', '都城', '行都', '行在', '畿內', '京畿', '畿縣', '近畿', '都下', '都民', '輦下', '闕下', '國門')
# words that hold a prefecture's name but are not that prefecture (the river 浙江 is not 江州)
NOOP = ('浙江', '江州縣', '州縣', '諸州', '諸軍', '列郡', '郡縣')


def capital_at(y):
    """The capital or the court's seat in year y: (name, lon, lat)."""
    if y <= 1126:
        return 'the capital, Kaifeng', PREF['開封府'][1], PREF['開封府'][2]
    if y <= 1128:
        return 'the court at Yangzhou', PREF['揚州'][1], PREF['揚州'][2]
    if y == 1129:
        return 'the court at Hangzhou', PREF['臨安府'][1], PREF['臨安府'][2]
    if y <= 1131:
        return 'the court at Shaoxing', PREF['紹興府'][1], PREF['紹興府'][2]
    return "the capital, Lin'an (Hangzhou)", PREF['臨安府'][1], PREF['臨安府'][2]


def km(a, b):
    la1, la2 = math.radians(a[1]), math.radians(b[1])
    d = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(math.radians(b[0] - a[0]) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(d))


# ---------------------------------------------------------------- counties
GRADE = r'(?:望|緊|上|中|下|赤|畿|次赤|次畿|中下|同下)'


def county_lists():
    """[(prefecture, circuit, [county, …])] of the treatise of geography: a county's line is its name and grade
    (永嘉，緊。…); a prefecture's own line comes first and is not a county."""
    out = []
    circuit = None
    for vol in GEO:
        cur = None
        for line in clean(page(vol), False).split('\n'):
            line = line.strip().replace('\u3000', '')
            m = re.match(r'^(=+)\s*([^=]+?)\s*\1$', line)
            if m:
                name = m.group(2).strip()
                if re.search(r'(州|府|軍|監)$', name) and not name.endswith('路'):
                    cur = (ALIAS.get(name, name), circuit, [])
                    if not (circuit == '廣南西路' and name in LOOSE):
                        out.append(cur)
                else:
                    if name.endswith('路'):
                        circuit = name
                    cur = None
                continue
            if cur is None or not line:
                continue
            # 縣六：須城，望。陽穀，望。…; 永嘉，緊。; 進賢。崇寧二年，以南昌縣進賢鎮陞為縣。
            names = [mm.group(1) for mm in re.finditer(r'縣[一二三四五六七八九十]+[：:]([^，。；：、]{1,4})[，。]', line)]
            mm = re.match(r'^([^，。、；：（]{1,4})[，。]' + GRADE, line)
            if mm:
                names.append(mm.group(1))
            names += [mm.group(1) for mm in re.finditer(r'。([^，。、；：（]{1,4})[，。]' + GRADE + r'(?=[，。]|$)', line)]
            mm = re.match(r'^([^，。、；：（\d]{2,4})。(?=[^。]*(?:為縣|置縣|陞縣|復縣))', line)
            if mm and not re.search(r'[砦寨堡關城鎮監]$', mm.group(1)):
                names.append(mm.group(1))
            for c in names:
                if c != cur[0] and not re.search(r'(州|府|軍|監|路)$', c) and c not in cur[2]:
                    cur[2].append(c)
    return out


UNITS_Q = '''SELECT ?item ?zh ?hans ?hant ?en ?coord WHERE {
  VALUES ?cls { wd:Q1070990 wd:Q1065118 wd:Q1289426 wd:Q748149 wd:Q28739697 wd:Q1336099 }
  ?item wdt:P31 ?cls ; wdt:P625 ?coord .
  OPTIONAL { ?item rdfs:label ?zh FILTER(lang(?zh) = "zh") }
  OPTIONAL { ?item rdfs:label ?hans FILTER(lang(?hans) = "zh-hans") }
  OPTIONAL { ?item rdfs:label ?hant FILTER(lang(?hant) = "zh-hant") }
  OPTIONAL { ?item rdfs:label ?en FILTER(lang(?en) = "en") }
}'''
SUF = r'(?:自治县|自治縣|县|縣|区|區|市|旗)$'


def load_units():
    """{stem: [unit]} of China's counties, districts and cities, today's and former (Wikidata): a unit is
    {'en', 'lon', 'lat'}; its stem is its Chinese name without 縣, 區, 市 (臨海市 → 臨海), in traditional characters."""
    units = {}
    for r in sparql(UNITS_Q, cache_key='songgaz|cn-units-2'):
        q = r['item'].rsplit('/', 1)[-1]
        m = re.match(r'Point\(([-\d.]+) ([-\d.]+)\)', r['coord'])
        if not m:
            continue
        u = units.setdefault(q, {'q': q, 'labels': set(), 'en': r.get('en'), 'lon': float(m.group(1)),
                                 'lat': float(m.group(2))})
        for k in ('zh', 'hans', 'hant'):
            if r.get(k):
                u['labels'].add(r[k])
    index = collections.defaultdict(list)
    for u in units.values():
        stems = set()
        for lab in u['labels']:
            for x in (lab, ''.join(TRAD.get(c, c) for c in lab)):
                stems.add(re.sub(SUF, '', norm(x)))
        for s in stems:
            if s:
                index[s].append(u)
    return index


def en_of_unit(u):
    """Today's unit's English name without its kind (Linhai City → Linhai)."""
    en = re.sub(r'\s+(?:Autonomous County|County|District|City|Prefecture|Banner)$', '', u.get('en') or '')
    return en if re.match(r"^[A-Za-zĀ-ž' -]+$", en) else None


READING = {'會稽': 'Kuaiji', '單父': 'Shanfu', '樂清': 'Yueqing', '番禺': 'Panyu', '鉛山': 'Yanshan', '解': 'Xie',
           '莘': 'Shen', '歙': 'She', '樂陵': 'Laoling', '泌陽': 'Biyang', '犍為': 'Qianwei', '六合': 'Luhe',
           '涉': 'She', '繁畤': 'Fanshi', '鄠': 'Hu', '盩厔': 'Zhouzhi', '郃陽': 'Heyang', '大庾': 'Dayu',
           '費': 'Fei', '長': 'Chang', '重': 'Chong', '朝': 'Chao', '洞': 'Dong',
           # the readings of place names where Unihan gives another first (中都, 單州, 蔚州, 東阿)
           '都': 'Du', '單': 'Shan', '蔚': 'Yu', '泊': 'Bo', '薄': 'Bo', '東阿': "Dong'e"}
MANDARIN = None


def pinyin(s):
    """A place's name in pinyin without tones, from Unihan's readings (kMandarin), a few names by hand."""
    global MANDARIN
    if s in READING:
        return READING[s]
    if MANDARIN is None:
        z = zipfile.ZipFile(io.BytesIO(fetch(UNIHAN, cache_key='unihan|zip', ext='.zip', min_gap=2.0)))
        MANDARIN = {}
        for line in z.read('Unihan_Readings.txt').decode('utf-8').splitlines():
            p = line.split('\t')
            if len(p) == 3 and p[1] == 'kMandarin':
                r = unicodedata.normalize('NFD', p[2].split()[0])
                r = ''.join(c for c in r if c not in '\u0300\u0301\u0304\u030c')
                MANDARIN[chr(int(p[0][2:], 16))] = unicodedata.normalize('NFC', r)
    out = ''
    for c in s:
        syl = (READING.get(c) or MANDARIN.get(c) or MANDARIN.get(TRAD_BACK.get(c, c), '?')).lower()
        out += ("'" if out and syl[:1] in 'aeo' else '') + syl
    return out.capitalize()


TRAD_BACK = {}


class Gazetteer:
    """The prefectures, counties, regions and capital words of the sentences, with their places."""

    def __init__(self):
        self.units = load_units()
        self.counties = collections.defaultdict(list)       # county → [(prefecture, circuit)]
        for pref, circuit, cs in county_lists():
            for c in cs:
                self.counties[c].append((pref, circuit))
        for c, pref in COUNTY_EXTRA.items():
            self.counties[c].append((pref, None))
        names = [n for n in list(PREF) + list(ALIAS)]
        words = ([(w, 'pair') for w in PAIRS] + [(w, 'region') for w in REGION] + [(w, 'capital') for w in CAPITAL] +
                 [(w, 'noop') for w in NOOP] + [(n, 'pref') for n in names] +
                 [(c + '縣', 'county') for c in self.counties])
        self.kind_of = {}
        for w, k in words:
            self.kind_of.setdefault(w, k)
        self.scan_re = re.compile('|'.join(re.escape(w) for w in sorted(self.kind_of, key=len, reverse=True)))
        self.list_re = re.compile(r'((?:[\u4e00-\u9fff]{1,4}、)+[\u4e00-\u9fff]{1,4}?)(?:[二三四五六七八九十]+|諸|等|數)?'
                                  r'(州|府|軍|監|縣)')
        self.missed = collections.Counter()

    def pref_of(self, name):
        name = ALIAS.get(name, name)
        return name if name in PREF else None

    def list_items(self, parts, suffix):
        """The places of a list (江陵、常德、德安府 → 江陵府, 常德府, 德安府), each (kind, key) or None, and where in
        the first part its name starts (壞江陵 → 1)."""
        out = []
        off = 0
        for i, part in enumerate(parts):
            cands = [(0, part)] if i else [(j, part[j:]) for j in range(len(part))]
            got = None
            for j, p in cands:
                if suffix == '縣':
                    if p in self.counties:
                        got = ('county', p)
                    elif p.endswith('縣') and p[:-1] in self.counties:
                        got = ('county', p[:-1])
                else:
                    for n in ([p] if p.endswith(('州', '府', '軍', '監')) else []) + [p + suffix, p + '州', p + '府', p + '軍']:
                        if self.pref_of(n):
                            got = ('pref', self.pref_of(n))
                            break
                if got:
                    if i == 0:
                        off = j
                    break
            out.append(got)
        return out, off

    def tokens(self, text):
        """The places a sentence names, in order: [(position, kind, key)], kind 'pref', 'county', 'region', 'capital'."""
        found = []
        blank = list(text)
        for m in self.list_re.finditer(text):
            parts = m.group(1).split('、')
            items, off = self.list_items(parts, m.group(2))
            if sum(1 for x in items if x) < 2 or not items[-1]:
                continue
            if not items[0]:
                off = len(parts[0]) + 1
            for x in items:
                if x:
                    found.append((m.start() + off, x[0], x[1]))
            for k in range(m.start() + off, m.end()):
                blank[k] = '□'
        for m in re.finditer(r'(?:^|(?<=[，。；：及]))((?:[\u4e00-\u9fff]、)+[\u4e00-\u9fff])(?![\u4e00-\u9fff]?[、州府軍監縣])',
                             ''.join(blank)):
            stems = m.group(1).split('、')
            got = [self.pref_of(x + '州') for x in stems]
            if all(got):
                for x in got:
                    found.append((m.start(), 'pref', x))
                for k in range(m.start(), m.end()):
                    blank[k] = '□'
        rest = ''.join(blank)
        for m in self.scan_re.finditer(rest):
            w = m.group(0)
            k = self.kind_of[w]
            if k == 'noop':
                continue
            if k == 'pair':
                for r in PAIRS[w]:
                    found.append((m.start(), 'region', r))
            elif k == 'pref':
                found.append((m.start(), 'pref', self.pref_of(w)))
            elif k == 'county':
                found.append((m.start(), 'county', w[:-1]))
            else:
                found.append((m.start(), k, w))
        found.sort(key=lambda t: t[0])
        return found

    def county_site(self, c, prefs_named, near):
        """Where a county of the sentence was: (English name, lon, lat, prefecture) or None. Of counties of one name the
        one whose prefecture the sentence names, else the one nearest the sentence's other places, else the only one."""
        cands = self.counties.get(c, [])
        if not cands:
            return None
        pick = [x for x in cands if x[0] in prefs_named]
        if not pick and near:
            ok = [x for x in cands if x[0] in PREF and km(near, PREF[x[0]][1:]) < 300]
            pick = sorted(ok, key=lambda x: km(near, PREF[x[0]][1:]))[:1]
        if not pick:
            if len(cands) > 1:
                self.missed['county of several prefectures: ' + c] += 1
                return None
            pick = cands
        pref, circuit = pick[0]
        seat = PREF[pref][1:] if pref in PREF else None
        mid = seat or (REGION.get(circuit) or REGION.get((circuit or '')[:2]) or (None, None, None))[1:]
        if mid[0] is None:
            self.missed['county of an unknown prefecture: ' + c] += 1
            return None
        hits = sorted(self.units.get(c, []) if c not in AT_SEAT else [], key=lambda u: km(mid, (u['lon'], u['lat'])))
        if hits and km(mid, (hits[0]['lon'], hits[0]['lat'])) < (120 if seat else 250):
            u = hits[0]
            return (en_of_unit(u) or pinyin(c)) + ' county', round(u['lon'], 3), round(u['lat'], 3), pref
        if seat:
            return f'{pinyin(c)} county in {PREF[pref][0]}', seat[0], seat[1], pref
        self.missed['county not found: ' + c] += 1
        return None

    def sites(self, text, y):
        """The places of a sentence: [{'en', 'lon', 'lat', 'kind', 'zh', 'pref'}], a county's prefecture dropped when
        the county follows it (台州黃岩縣 → Huangyan)."""
        toks = self.tokens(text)
        prefs_named = {k for _, kind, k in toks if kind == 'pref'}
        # the prefectures of the counties of one prefecture only help place those of several (長樂、福清二縣)
        prefs_named |= {self.counties[k][0][0] for _, kind, k in toks
                        if kind == 'county' and len(self.counties.get(k, [])) == 1}
        out = []
        first = None
        for pos, kind, key in toks:
            if kind == 'pref':
                lab, lo, la = PREF[key]
                s = {'en': lab, 'lon': lo, 'lat': la, 'kind': 'pref', 'zh': key, 'pref': key, 'pos': pos}
            elif kind == 'region':
                lab, lo, la = REGION[key]
                s = {'en': lab, 'lon': lo, 'lat': la, 'kind': 'region', 'zh': key, 'pref': None, 'pos': pos}
            elif kind == 'capital':
                lab, lo, la = capital_at(y)
                s = {'en': lab, 'lon': lo, 'lat': la, 'kind': 'capital', 'zh': key, 'pref': None, 'pos': pos}
            else:
                near = (first['lon'], first['lat']) if first else None
                got = self.county_site(key, prefs_named, near)
                if not got:
                    continue
                s = {'en': got[0], 'lon': got[1], 'lat': got[2], 'kind': 'county', 'zh': key + '縣', 'pref': got[3],
                     'pos': pos}
                # the county's prefecture just before it is the same place, told more closely
                if out and out[-1]['kind'] == 'pref' and out[-1]['pref'] == got[3] and pos - out[-1]['pos'] <= len(out[-1]['zh']) + 1:
                    out.pop()
            if first is None:
                first = s
            if not any(o['zh'] == s['zh'] or o['kind'] == s['kind'] == 'capital' for o in out):
                out.append(s)
        return out


# ---------------------------------------------------------------- records
REALM = r'諸路|天下|四方|郡國|所在|州郡|諸州|列郡'


def harmful(kind, sent, body):
    words, harm, undo = WORDS[kind]
    if not re.search(words, body):
        return False
    if undo and re.search(undo, body):
        return False
    if harm and not re.search(harm, body):
        return False
    return True


def clusters(sites, radius=150):
    """Sites within radius km of a cluster's first site join it (an earthquake's, 400 km: one shock felt far)."""
    out = []
    for s in sites:
        for c in out:
            if km((c[0]['lon'], c[0]['lat']), (s['lon'], s['lat'])) <= radius:
                c.append(s)
                break
        else:
            out.append([s])
    return out


def join_en(xs):
    if len(xs) <= 1:
        return ''.join(xs)
    if len(xs) == 2:
        return f'{xs[0]} and {xs[1]}'
    return ', '.join(xs[:-1]) + ', and ' + xs[-1]


def names_en(c, most=3):
    """The names of a cluster's places for a label: all of them, or the first three and how many more when there are
    more than most (the Song's records have most 3, as they went into our events; the New Tang History's 4, so that
    four places are named in full rather than as three 'and 1 more')."""
    if len(c) == 1 and c[0]['kind'] != 'region':
        return c[0]['en']
    names = ['the capital' if s['kind'] == 'capital' else re.sub(r' \(.*\)$', '', s['en']) if s['kind'] == 'region' else
             re.sub(r' county in .*$', ' county', s['en']) for s in c]
    if len(names) > most:
        return ', '.join(names[:3]) + f', and {len(names) - 3} more'
    return join_en(names)


def quote_of(sent):
    s = sent if len(sent) <= 300 else sent[:300] + '…'
    return '「' + s.replace('「', '『').replace('」', '』') + '」'      # a quote within: 號『聖米』


def read(gaz):
    """The records: dicts of year, kind, the sentence, its sites and its other clusters."""
    stats = collections.defaultdict(lambda: [0, 0])
    out = []
    left = collections.Counter()
    order = 0
    last = None
    for vol, kind, era, year, month, sent, body in sentences():
        n = next(k for k, v in KINDS.items() if v == kind and k[0] == vol)
        stats[n][0] += 1
        if re.search(WORDS[kind][0], body):
            stats[n][1] += 1
        likewise = last == (vol, kind) and re.search(r'亦如之|亦然|亦[^，。；]{0,2}(?:水|旱|蝗|饑|疫|震|雹)', body)
        if not (harmful(kind, sent, body) or likewise):
            left['not a disaster (or no harm told)'] += 1
            last = None
            continue
        last = (vol, kind)
        if year is None:
            left['no year (an era\'s middle or end, or a year the era did not have)'] += 1
            continue
        sites = gaz.sites(body, year)
        note = None
        if not sites:
            unknown = [w for w in re.findall(r'[\u4e00-\u9fff]{1,2}(?:州|府|軍|監|縣)(?![^，。；]{0,2}(?:縣|州))', body)
                       if not re.search(r'(?:諸|等|數|[一二三四五六七八九十]|^[州府軍郡縣])(?:州|府|軍|監|縣)$', w)]
            if kind == 'earthquake' and not unknown:
                lab, lo, la = capital_at(year)
                sites = [{'en': lab, 'lon': lo, 'lat': la, 'kind': 'capital', 'zh': '', 'pref': None, 'pos': 0}]
                note = 'noplace'
            elif re.search(REALM, body) and kind in ('drought', 'famine', 'floods', 'locusts', 'epidemic') and not unknown:
                lab, lo, la = capital_at(year)
                sites = [{'en': lab, 'lon': lo, 'lat': la, 'kind': 'realm', 'zh': '', 'pref': None, 'pos': 0}]
                note = 'realm'
            else:
                left['no place we can tell'] += 1
                for w in unknown:
                    gaz.missed['place not in the gazetteer: ' + w] += 1
                continue
        cs = clusters(sites, 400 if kind == 'earthquake' else 150)
        for i, c in enumerate(cs):
            order += 1
            out.append({'vol': vol, 'kind': kind, 'era': era, 'y': year, 'month': month, 'sent': sent, 'sites': c,
                        'others': [s for j, cc in enumerate(cs) if j != i for s in cc], 'note': note, 'order': order})
    check_lists(stats)
    return out, left


def load_known(data):
    """{year: [(label, lon, lat)]} of our disasters and epidemics in China, 955 to 1285 (but ours, tp1q…)."""
    known = collections.defaultdict(list)
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < 955 or int(m.group(1)) > 1285:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []):
            if re.match(r'tp1q\d+x\d+$', str(e.get('i', ''))):
                continue
            y, lo, la = e.get('y'), e.get('lo'), e.get('la')
            if y is None or lo is None or la is None or not 955 <= y <= 1285:
                continue
            if 97 <= lo <= 125 and 18 <= la <= 45 and e.get('t') in ('disaster', 'epidemic'):
                known[y].append((e.get('l', ''), lo, la))
    return known


EN_WORDS = {'floods': r'flood', 'snow': r'snow|cold|blizzard', 'frost': r'frost', 'hail': r'hail',
            'locusts': r'locust', 'epidemic': r'epidemic|plague|pestilence|disease', 'fire': r'fire|burn',
            'rains': r'rain|flood', 'rodents': r'rat|rodent', 'drought': r'drought', 'famine': r'famine|starv',
            'a storm': r'storm|typhoon|wind|gale', 'crop pests': r'pest|insect|locust', 'earthquake': r'earthquake|quake',
            'landslides': r'landslide|rockfall'}


def known_as(r, known):
    """One of our events that tells this record's disaster: the same kind, the same year, within 150 km."""
    a = (r['sites'][0]['lon'], r['sites'][0]['lat'])
    for label, lo, la in known.get(r['y'], ()):
        if re.search(EN_WORDS[r['kind']], label, re.I) and km(a, (lo, la)) <= 150:
            return label
    return None


def record(r, n, folded):
    c = r['sites']
    s0 = c[0]
    when = year_en(r['era'], r['y']) + (', ' + month_en(r['month']) if r['month'] else '')
    noun = NOUN[r['kind']]
    if r['kind'] == 'famine' and not re.search(r'饑|飢|乏食|艱食|餓|相食|殍|饉|歉|民流', r['sent']):
        noun = 'Failed harvests'
    if s0['kind'] == 'capital' and len(c) == 1:
        label = f"{noun} in {s0['en']}"
    elif s0['kind'] == 'realm':
        label = f"{noun} across the realm"
    else:
        label = f"{noun} in {names_en(c)}"
    d = (f"Recorded in the Song History (宋史), the treatise of the Five Elements (五行志), under {SECTION[r['kind']]}: "
         f"{when}: {quote_of(r['sent'])}.")
    if r['note'] == 'noplace':
        d += f" It names no place: the map puts it at {s0['en'].replace('the capital, ', '')}, the capital then."
    elif r['note'] == 'realm':
        d += f" It tells of the whole realm: the map puts it at {s0['en'].replace('the capital, ', '')}, the capital then."
    elif s0['kind'] == 'region':
        d += f" It names a region, {s0['en']}: the map puts it at its middle."
    elif len(c) > 1:
        d += f" The map puts it at {s0['en']}."
    elif s0['kind'] == 'county' and ' county in ' in s0['en']:
        d += f" The map puts it at the seat of its prefecture."
    if len(c) > 3:
        d += ' The places named here: ' + join_en([s['en'] for s in c]) + '.'
    if r['others']:
        d += ' It names ' + join_en([s['en'] for s in r['others'][:6]]) + (' and more' if len(r['others']) > 6 else '') + ' too.'
    if folded:
        times = len(folded)
        d += (' The treatise tells of it ' + ('once more' if times == 1 else f'{times} more times') + ' that year' +
              (' (' + ', '.join(sorted({month_en(f['month']) for f in folded if f['month']},
                                       key=lambda x: x)) + ')' if any(f['month'] for f in folded) else '') + '.')
    return {'i': f"tp1q{r['y']}x{n}", 'l': label, 'y': r['y'], 't': 'epidemic' if r['kind'] == 'epidemic' else 'disaster',
            's': 1, 'src': link(r['vol']), 'srcn': f"Song History, treatise of the Five Elements (vol. {int(r['vol'])})",
            'ds': 'public domain', 'd': d, 'lo': round(s0['lon'], 3), 'la': round(s0['lat'], 3), 'ap': 1, 'mc': 'CN'}


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else os.path.join(TOOLS, '..', 'data')
    out_path = args[args.index('--out') + 1] if '--out' in args else os.path.join(TOOLS, 'curated', 'added',
                                                                                 'songshi_wuxing.json')
    load_trad()
    for a, b in TRAD.items():
        TRAD_BACK.setdefault(b, a)
    gaz = Gazetteer()
    recs, left = read(gaz)
    # fold: the same year, kind and first place
    groups = collections.OrderedDict()
    for r in recs:
        groups.setdefault((r['y'], r['kind'], r['sites'][0]['zh'] or r['sites'][0]['en']), []).append(r)
    known = load_known(data)
    events = []
    n = 0
    dropped = []
    by = collections.Counter()
    for key, rs in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[1][0]['order'])):
        r = rs[0]
        hit = known_as(r, known)
        if hit:
            dropped.append((r['y'], r['kind'], r['sites'][0]['en'], hit))
            continue
        n += 1
        events.append(record(r, n, rs[1:]))
        by[r['kind']] += 1
    for k, v in left.most_common():
        log(f'left out: {v} sentences: {k}')
    for k, v in gaz.missed.most_common(40):
        log(f'missed: {v} × {k}')
    for d in dropped:
        log('known:', *d)
    log(f'{len(recs)} records before folding; {len(events)} written; {len(dropped)} already in our events')
    log(' '.join(f'{k}:{v}' for k, v in by.most_common()))
    obj = {'source': ('the Song History (宋史), the treatise of the Five Elements (五行志), the punctuated text of '
                      'Wikisource (public domain), ' + 'https://zh.wikisource.org/wiki/' +
                      urllib.parse.quote(BOOK.replace(' ', '_')) + ', as tools/songshi_wuxing.py reads it'),
           'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    log('wrote', out_path)


if __name__ == '__main__':
    main()
