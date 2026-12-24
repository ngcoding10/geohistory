#!/usr/bin/env python3
"""Rulers and events of 841 to 207 BC from the year tables of the Shiji.

Our events had a handful for China between 841 BC, the first year of the Gonghe regency and the first sure year of
Chinese history, and 722 BC, when the Spring and Autumn Annals begin (tools/chunqiu.py), and about forty for the
Warring States (476 to 221 BC). Sima Qian's Shiji (Records of the Grand Historian, about 94 BC) has two year tables
for these centuries: the Table of the Twelve Feudal Lords (卷十四, 十二諸侯年表), 841 to 477 BC, with a column for
Zhou and one for each of thirteen states (Lu, Qi, Jin, Qin, Chu, Song, Wey, Chen, Cai, Cao, Zheng, Yan, Wu), and
the Table of the Six States (卷十五, 六國年表), 476 to 207 BC, with columns for Zhou, Qin, Wei, Han, Zhao, Chu, Yan
and Qi. A cell gives the year of the ruler's reign and, in a few words, what that year brought the state.

    python3 tools/shiji_tables.py [--data data]

reads the two tables from Wikisource's punctuated edition of the Shiji (https://zh.wikisource.org/wiki/史記_(維基文庫點校本),
the text in the public domain; the pages are read as /wiki/TITLE?action=raw, which robots.txt allows, and kept in
tools/cache) and writes:

  - the first year (元年) of each ruler: "魯武公敖元年", Duke Wu of Lu begins his reign (825 BC), with his personal
    name in the description; a second first year (後元年) is a return to the throne;
  - for 841 to 723 BC, the events of the cells, translated by hand (EARLY);
  - for 476 to 207 BC, the events of the cells of the formulas this tool reads (attacks, invasions, towns taken,
    battles won, sieges, states conquered, walls built, deaths of rulers, comets, earthquakes, floods, droughts,
    locusts, epidemics, meetings of rulers) and a list of others translated by hand (LATER).

The events of 722 to 477 BC are left to the Spring and Autumn Annals, which the cells of those years repeat, but for
a few the Annals do not have (EXTRA). The Shiji's reigns of the rulers of Wei, Qi and Song in the fourth century BC
are known to be wrong by up to 22 years (the Bamboo Annals, found in a tomb in AD 279, correct them), so their first
years from 450 to 280 BC are left out; the table also lets Viscount Jian of Zhao reign sixty years, so the first year
of Viscount Xiang and the taking of Dai are moved from 457 to 475 BC, where the Shiji's Hereditary House of Zhao puts
them (MOVE); the other years are kept as the Shiji gives them, which modern reconstructions sometimes move by a year
or two. In Qin's column after 403 BC "Jin" (晉) means Wei and is read so. A war is put at the capital of the state
attacked at that time (CAPITALS), a battle or a town taken at its place when known (PLACES), anything else at the
capital of the state concerned, and every record is marked approximate. The same event in several columns is one
record: the attacks on Qi of Zhao, Wei and Han that each column tells ("伐齊，至桑丘") become "Zhao, Wei and Han attack
Qi, reaching Sangqiu", and what a second column adds (the general who led, the number beheaded) goes into the
record kept. An event our events of that year or the year before or after already tell (the same battle place,
ruler or event) is left out.

Writes tools/curated/added/shiji_tables.json ('tp1t…').
"""
import collections
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fetch  # noqa: E402
import chunqiu as cq  # noqa: E402

TOOLS = os.path.dirname(os.path.abspath(__file__))
BOOK = '史記 (維基文庫點校本)'
TABLES = [('卷014', 'Table of the Twelve Feudal Lords', '十二諸侯年表',
           ['周', '魯', '齊', '晉', '秦', '楚', '宋', '衛', '陳', '蔡', '曹', '鄭', '燕', '吳'], 1),
          ('卷015', 'Table of the Six States', '六國年表', ['周', '秦', '魏', '韓', '趙', '楚', '燕', '齊'], 0)]

# state: (English, [(from year, capital, lon, lat)]); the capitals are approximate
CAPITALS = {
    '周': ('Zhou', [(-9999, 'Haojing', 108.770, 34.210), (-770, 'Luoyi', 112.450, 34.680)]),
    '東周': ('Eastern Zhou', [(-9999, 'Gong', 112.980, 34.770)]),
    '西周': ('Western Zhou', [(-9999, 'Wangcheng', 112.450, 34.680)]),
    '秦': ('Qin', [(-9999, 'Quanqiu', 105.170, 34.020), (-762, 'Qian', 106.800, 34.880),
                  (-714, 'Pingyang', 107.250, 34.380), (-677, 'Yong', 107.390, 34.520),
                  (-383, 'Yueyang', 109.230, 34.650), (-350, 'Xianyang', 108.800, 34.380)]),
    '楚': ('Chu', [(-9999, 'Ying', 112.180, 30.430), (-278, 'Chen', 114.880, 33.730),
                  (-253, 'Juyang', 115.620, 33.160), (-241, 'Shouchun', 116.780, 32.580)]),
    '魏': ('Wei', [(-9999, 'Anyi', 111.220, 35.140), (-361, 'Daliang', 114.310, 34.800)]),
    '韓': ('Han', [(-9999, 'Pingyang', 111.520, 36.080), (-403, 'Yangzhai', 113.470, 34.160),
                  (-375, 'Xinzheng', 113.740, 34.400)]),
    '趙': ('Zhao', [(-9999, 'Jinyang', 112.480, 37.720), (-423, 'Zhongmou', 114.200, 35.900),
                  (-386, 'Handan', 114.490, 36.600)]),
    '衛': ('Wey', [(-9999, 'Chaoge', 114.200, 35.600), (-658, 'Chuqiu', 114.520, 35.570),
                  (-629, 'Diqiu', 115.030, 35.700), (-241, 'Yewang', 112.930, 35.090)]),
    '鄭': ('Zheng', [(-9999, 'Zheng', 109.770, 34.510), (-769, 'Xinzheng', 113.740, 34.400)]),
    '中山': ('Zhongshan', [(-9999, 'Lingshou', 114.380, 38.310)]),
    '代': ('Dai', [(-9999, 'Dai', 114.570, 39.840)]),
    '蜀': ('Shu', [(-9999, 'Chengdu', 104.070, 30.660)]),
    '義渠': ('Yiqu', [(-9999, 'Yiqu', 107.900, 35.500)]),
    '綿諸': ('Mianzhu', [(-9999, 'Mianzhu', 105.700, 34.600)]),
    '大荔': ('Dali', [(-9999, 'Dali', 109.950, 34.800)]),
    '晉': ('Jin', [(-9999, 'Yi', 111.720, 35.710), (-585, 'Xintian', 111.360, 35.620)]),
    '曲沃': ('Quwo', [(-9999, 'Quwo', 111.470, 35.640)]),
    '越': ('Yue', [(-9999, 'Kuaiji', 120.580, 30.000)]),
}
for _k in ('魯', '齊', '宋', '陳', '蔡', '曹', '燕', '吳', '杞', '莒', '巴', '薛', '滕', '邾'):
    CAPITALS.setdefault(_k, cq.STATES[_k])
NAMES = {k: v[0] for k, v in CAPITALS.items()}
NAMES.update({'三晉': 'the three Jin states', '翟': 'the Di', '戎': 'the Rong', '犬戎': 'the Quanrong',
              '諸侯': 'the lords', '五國': 'five states', '胡': 'the Hu'})
STATE_ALT = '|'.join(sorted(NAMES, key=len, reverse=True))

# places named in the cells that have a point (battles, capitals, towns taken): name -> (English, lon, lat)
PLACES = {
    '晉陽': ('Jinyang', 112.480, 37.720), '少梁': ('Shaoliang', 110.450, 35.580), '陽狐': ('Yanghu', 110.600, 34.700),
    '桂陵': ('Guiling', 114.650, 35.200), '馬陵': ('Maling', 115.000, 35.700), '伊闕': ('Yique', 112.470, 34.560),
    '長平': ('Changping', 112.900, 35.780), '華陽': ('Huayang', 113.650, 34.550), '邯鄲': ('Handan', 114.490, 36.600),
    '大梁': ('Daliang', 114.310, 34.800), '郢': ('Ying', 112.180, 30.430), '薊': ('Ji', 116.350, 39.880),
    '臨菑': ('Linzi', 118.350, 36.855), '宜陽': ('Yiyang', 112.170, 34.520), '安邑': ('Anyi', 111.220, 35.140),
    '函谷': ('Hangu Pass', 110.870, 34.640), '陳': ('Chen', 114.880, 33.730), '陽翟': ('Yangzhai', 113.470, 34.160),
    '壽春': ('Shouchun', 116.780, 32.580), '櫟陽': ('Yueyang', 109.230, 34.650), '南鄭': ('Nanzheng', 107.030, 33.070),
    '閼與': ('Yuyu', 113.000, 37.050), '上黨': ('Shangdang', 113.100, 36.200), '成皋': ('Chenggao', 113.250, 34.840),
    '滎陽': ('Xingyang', 113.380, 34.790), '鄴': ('Ye', 114.300, 36.330), '平陽': ('Pingyang', 114.400, 36.330),
    '朝歌': ('Zhaoge', 114.200, 35.600), '曲沃': ('Quwo', 111.470, 35.640), '陝': ('Shan', 111.200, 34.770),
    '彭城': ('Pengcheng', 117.180, 34.260), '藺': ('Lin', 111.000, 37.400), '中山': ('Zhongshan', 114.380, 38.310),
    '新鄭': ('Xinzheng', 113.740, 34.400), '濮陽': ('Puyang', 115.030, 35.700), '野王': ('Yewang', 112.930, 35.090),
    '咸陽': ('Xianyang', 108.800, 34.380), '晉陽城': ('Jinyang', 112.480, 37.720), '黃池': ('Huangchi', 114.400, 34.900),
    '徐州': ('Xuzhou (Xue)', 117.250, 34.980), '雍丘': ('Yongqiu', 114.780, 34.550), '陽城': ('Yangcheng', 113.050, 34.450),
    '負黍': ('Fushu', 113.050, 34.400), '酸棗': ('Suanzao', 114.450, 35.150), '溫': ('Wen', 113.080, 34.940),
    '夷陵': ('Yiling', 111.300, 30.700), '竟陵': ('Jingling', 113.100, 30.650), '鉅陽': ('Juyang', 115.620, 33.160),
    '宛': ('Wan', 112.530, 33.000), '穰': ('Rang', 112.080, 32.700), '南陽': ('Nanyang', 113.000, 35.100),
    '太原': ('Taiyuan', 112.480, 37.720), '遼東': ('Liaodong', 122.900, 41.200), '沙丘': ('Shaqiu', 115.050, 37.180),
    '濁澤': ('Zhuoze', 111.000, 35.050), '觀澤': ('Guanze', 115.100, 36.000), '河外': ('the lands beyond the Yellow River', 111.000, 34.800),
}

READING = {'櫟': 'yue', '閼': 'yu', '阿': 'e', '甄': 'juan', '澮': 'kuai', '黽': 'mian', '陝': 'shan', '朝': 'zhao',
           '繁': 'fan', '鄗': 'hao', '番': 'pan', '樗': 'chu', '蚡': 'fen', '冒': 'mao', '郟': 'jia', '堵': 'du',
           '谡': 'su', '亹': 'wei', '鸱': 'chi', '睔': 'gun', '衎': 'kan', '蠆': 'chai', '敖': 'ao', '僚': 'liao',
           '餘': 'yu', '祭': 'zhai', '昧': 'mei', '燬': 'hui', '湦': 'sheng', '冉': 'ran', '齕': 'he', '齮': 'yi',
           '毐': 'ai', '嫪': 'lao', '賁': 'ben', '翦': 'jian', '驁': 'ao', '涓': 'juan', '卬': 'ang', '軻': 'ke',
           '單': 'shan', '樂': 'yue', '藺': 'lin', '奢': 'she', '括': 'kuo', '頗': 'po', '歇': 'xie', '角': 'jue',
           '他': 'tuo', '鄱': 'po', '都': 'du'}
cq.READING.update(READING)
# English for some objects of the cells
PLACE_EN = {'長城': 'the Long Wall', '汾旁': 'the banks of the Fen', '太行': 'the Taihang Mountains',
            '州': 'Zhou (a town)', '南方越地': 'the lands of the Yue in the south', '河外': 'the lands beyond the Yellow River',
            '兩周閒': 'the land between the two Zhou', '上郡': 'the Upper Commandery', '河西地': 'the lands west of the Yellow River',
            '黃觉': 'Huangji'}
# the Battle of Maling of 341 BC; the Maling of 369 BC is another place, in Han
AMBIGUOUS = {'馬陵': -341}

# the posthumous names the tables use, besides the Chunqiu's
cq.POSTHUMOUS.update({'考': 'Kao', '烈': 'Lie', '威': 'Wei', '慎': 'Shen', '靚': 'Jing', '湣': 'Min', '安': 'An',
                      '躁': 'Zao', '肅': 'Su', '敬': 'Jing', '休': 'Xiu', '辟': 'Bi', '嗣': 'Si', '易': 'Yi',
                      '寧': 'Ning', '真': 'Zhen', '戲': 'Xi', '殤': 'Shang', '鄂': 'E', '小': 'Xiao', '出': 'Chu',
                      '赧': 'Nan', '元': 'Yuan', '偃': 'Yan', '懷': 'Huai', '繻': 'Xu', '聲': 'Sheng',
                      '鄭': 'Zheng', '靖': 'Jing', '靜': 'Jing', '顯': 'Xian'})
RANK = {'公': 'Duke', '侯': 'Marquis', '伯': 'Earl', '子': 'Viscount', '男': 'Baron', '王': 'King', '君': 'Lord'}
RANK_AFTER = {'公': 'Duke', '侯': 'Marquis', '伯': 'Earl', '王': 'King', '君': 'Lord'}
# rulers whose names are not "posthumous name + rank" (Chu's early rulers, the kings of Wu, a few others)
SPECIAL_RULERS = {
    '共和': None, '因其': None, '初更': None,
    '熊嚴': 'Xiong Yan of Chu', '熊霜': 'Xiong Shuang of Chu', '熊徇': 'Xiong Xun of Chu', '熊鄂': 'Xiong E of Chu',
    '若敖': "Ruo'ao of Chu", '霄敖': "Xiao'ao of Chu", '蚡冒': 'Fenmao of Chu', '堵敖谡': "Du'ao of Chu",
    '熊郟敖': "Jia'ao of Chu", '晉殤叔': 'Shangshu of Jin', '晉小子': 'Marquis Xiaozi of Jin',
    '秦出子': 'Chuzi of Qin', '衛黔牟': 'Qianmou of Wey', '鄭子亹': 'Ziwei of Zheng', '鄭子嬰': 'Ziying of Zheng',
    '齊晏孺子': 'Yan Ruzi of Qi', '宋剔成': 'Ticheng of Song', '吳壽夢': 'Shoumeng of Wu',
    '吳諸樊': 'Zhufan of Wu', '吳餘祭': 'Yuji of Wu', '吳餘昧': 'Yumei of Wu', '吳僚': 'King Liao of Wu',
    '吳闔閭': 'King Helü of Wu', '吳王夫差': 'King Fuchai of Wu', '韓武子': 'Viscount Wu of Han',
    '趙桓子': 'Viscount Huan of Zhao', '始皇帝': 'Ying Zheng, King of Qin (later the First Emperor)',
    '二世': 'Huhai, the Second Emperor of Qin', '齊威王因': 'King Wei of Qi',
}
# first years the formula does not give: (year, column) -> ruler
FIRST_YEAR_FIX = {(-457, '趙'): 'Viscount Xiang of Zhao', (-422, '韓'): 'Duke Xu of Zheng'}
# hand-translated events that also cover what the other columns of the year say: (attacker, attacked), None for any
LATER_COVERS = {(-318, '秦'): {(None, '秦')}, (-224, '周'): {('秦', '楚')}, (-223, '周'): {('秦', '楚')},
                (-225, '周'): {('秦', '魏')}, (-222, '周'): {('秦', '燕'), ('秦', '代')}, (-221, '周'): {('秦', '齊')},
                (-228, '周'): {('秦', '趙')}, (-230, '周'): {('秦', '韓')}, (-284, '燕'): {(None, '齊')},
                (-284, '齊'): {(None, '齊')}, (-260, '秦'): {('秦', '趙')}, (-293, '秦'): {('秦', '韓'), ('秦', '魏')},
                (-273, '秦'): {('秦', '魏'), ('秦', '趙')}, (-278, '秦'): {('秦', '楚')}, (-353, '齊'): {('齊', '魏')},
                (-341, '魏'): {('齊', '魏')}, (-257, '秦'): {('秦', '趙'), (None, '秦')}, (-247, '魏'): {(None, '秦')},
                (-298, '魏'): {(None, '秦')}, (-241, '周'): {(None, '秦')}, (-453, '趙'): {(None, '晉'), ('晉', None)},
                (-376, '魏'): {(None, '晉')}, (-375, '韓'): {('韓', '鄭')}, (-286, '齊'): {('齊', '宋')},
                (-249, '楚'): {('楚', '魯')}, (-316, '秦'): {('秦', '蜀')}, (-295, '趙'): {(None, '中山')},
                (-354, '趙'): {('魏', '趙')}, (-353, '趙'): {('魏', '趙')}, (-332, '趙'): {('齊', '趙'), ('魏', '趙')},
                (-226, '燕'): {('秦', '燕')}, (-278, '楚'): {('秦', '楚')}, (-313, '秦'): {('秦', '趙')},
                (-235, '周'): {(None, '楚')}}
# cells the table puts in a year that the Shiji itself (the hereditary house of the state) and modern chronologies
# put in another: (year, column) -> (year, note)
MOVE = {(-457, '趙'): (-475, 'The table puts this in 457 BC, as it lets Viscount Jian of Zhao reign sixty years; '
                            'the Hereditary House of Zhao in the Shiji, and modern chronologies, put it in 475 BC.')}
# sentences left out: the same event as a hand-translated one in another column
SKIP = set()
# the Shiji's first years known to be wrong (see the docstring): state, from, to
WRONG_REIGNS = [('魏', -450, -280), ('齊', -410, -280), ('宋', -400, -280)]

NUM = '一二三四五六七八九十百'
ORDINAL_TABLE = {}


def log(*a):
    print(*a, file=sys.stderr)


# ---------------------------------------------------------------- the text
def page(sub):
    title = f'{BOOK}/{sub}'
    url = 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title.replace(' ', '_')) + '?action=raw'
    return fetch(url, cache_key='shiji|' + title, ext='.txt', min_gap=12.0).decode('utf-8')


def rows(text, ncols, skip):
    """[(year, [cell per column])] of a year table; a cell spanning columns (colspan) is given to each."""
    text = text[text.find('{|'):]
    out = []
    for r in text.split('\n|-')[1:]:
        cells = []
        for line in r.split('\n'):
            if line.startswith('|}'):
                break
            if line.startswith('|') and not line.startswith('|-'):
                cells.append(line[1:])
            elif cells and line and not line.startswith('!'):
                cells[-1] += line
        if not cells:
            continue
        m = re.match(r'\[\[w:前(\d+)年\|(\d+)\]\]', cells[0])
        if not m:
            continue
        vals = []
        for c in cells[1:]:
            mm = re.match(r'colspan="(\d+)"\|(.*)$', c)
            vals += [mm.group(2)] * int(mm.group(1)) if mm else [c]
        vals = vals[skip:]
        if len(vals) != ncols:
            log('row of', -int(m.group(1)), 'has', len(vals), 'cells')
            continue
        out.append((-int(m.group(1)), [v.strip() for v in vals]))
    return out


# ---------------------------------------------------------------- names
def py(s):
    syl = cq.pinyin(s)
    out = syl[0] if syl else ''
    for x in syl[1:]:
        out += ("'" if x[:1] in 'aeo' else '') + x
    return out.capitalize()


def person(s):
    return PEOPLE.get(s) or cq.name(s)


def place(s, st=None):
    """English for a place: "宜陽" Yiyang; "韓宜陽" Yiyang in Han; "中都、西陽" Zhongdu and Xiyang."""
    s = s.strip()
    if s in PLACE_EN:
        return PLACE_EN[s]
    if s in PLACES:
        return PLACES[s][0]
    parts = [x for x in re.split(r'[、及]', s) if x]
    m = re.match(r'^(' + STATE_ALT + r')(.+)$', s)
    if m and m.group(1) in CAPITALS and len(re.split(r'[、及]', m.group(2))[0]) >= 2 \
            and not re.match(r'^(王|君|人|師|兵|軍)', m.group(2)):
        return f'{place(m.group(2))} in {NAMES[m.group(1)]}'
    m = re.match(r'^(.+?)([' + NUM + r']+)城$', s)
    if m:
        return f'{place(m.group(1))} and {cq.cnum(m.group(2))} other towns'
    if len(parts) == 1 and s.endswith('城') and s[:-1] in PLACES:
        return PLACES[s[:-1]][0]
    if len(parts) == 1 and len(s) >= 3 and s[-1] in '南北東西':
        return f'{ {"南": "south", "北": "north", "東": "east", "西": "west"}[s[-1]]} of {place(s[:-1])}'
    if len(parts) > 1:
        ens = [place(x) for x in parts]
        return ', '.join(ens[:-1]) + ' and ' + ens[-1]
    if s in PLACES:
        return PLACES[s][0]
    if s in NAMES:
        return NAMES[s]
    en = py(s)
    if en in NAMES.values():
        en += ' (a town)'           # 鄢 Yan, not the state of Yan
    return en


def towns(s):
    """"兩城" two towns, "城大小六十一" sixty-one towns, "列城九" nine towns, "十城" ten towns."""
    m = re.match(r'^都鄙([' + NUM + r']+)$', s)
    if m:
        return f'{cq.cnum(m.group(1))} border towns'
    m = re.match(r'^(?:列城|城大小)?([' + NUM + '兩]+)(?:城|邑)?$', s)
    if not m or not (s.endswith('城') or s.endswith('邑') or s.startswith('列城') or s.startswith('城大小')):
        return None
    n = 2 if m.group(1) == '兩' else cq.cnum(m.group(1))
    return f'{n} towns'


def state_en(k):
    return NAMES.get(k, k)


def capital(k, y):
    caps = CAPITALS.get(k, (None, None))[1]
    if not caps:
        return None
    best = caps[0]
    for c in caps:
        if y >= c[0]:
            best = c
    return best


# ---------------------------------------------------------------- first years
def accession(s, col, y):
    """(label, personal name or '') for a cell part "…元年", or None."""
    m = re.match(r'^(.*?)(後)?元年', s)
    if not m:
        return None
    body, again = m.group(1).rstrip('。，'), bool(m.group(2))
    if body.endswith('立'):
        body = body[:-1]
    st = col
    k = re.match(r'^(' + STATE_ALT + ')', body)
    for c in [body, col + body] + ([body[len(k.group(1)):]] if k else []):
        if c in SPECIAL_RULERS:
            who = SPECIAL_RULERS[c]
            if who is None:
                return None
            return (who, '', k.group(1) if k and k.group(1) in CAPITALS else col)
    if k and len(body) > len(k.group(1)):
        st, body = k.group(1), body[len(k.group(1)):]
    if st == '周' and body.startswith('周'):
        body = body[1:]
    m = re.match(r'^([^公侯伯子男王君]{1,2})(公|侯|伯|子|王|君)(.{0,3})$', body)
    if m and all(ch in cq.POSTHUMOUS for ch in m.group(1)):
        post = ''.join(cq.POSTHUMOUS[ch] for ch in m.group(1))
        if len(m.group(1)) == 2:
            post = cq.POSTHUMOUS[m.group(1)[0]] + cq.POSTHUMOUS[m.group(1)[1]].lower()
        title = f'{RANK[m.group(2)]} {post} of {state_en(st)}'
        return (title, py(m.group(3)) if m.group(3) else '', st)
    m = re.match(r'^(公|侯|伯|王|君)(.{1,3})$', body)
    if m:
        return (f'{py(m.group(2))}, {RANK_AFTER[m.group(1)]} of {state_en(st)}', '', st)
    log('first year not read:', y, col, s)
    return None


def wrong_reign(st, y):
    return any(st == k and a <= y <= b for k, a, b in WRONG_REIGNS)


# ---------------------------------------------------------------- events of 841 to 723 BC (and a few later)
# (year, column): [(type, label, state for the place or (lon, lat, place name), importance)]
EARLY = {
    (-841, '周'): [('politics', 'The Gonghe regency begins in Zhou: King Li has fled to Zhi and the great '
                                'ministers govern together', '周', 3)],
    (-828, '周'): [('ruler', 'King Xuan of Zhou comes to the throne, and the Gonghe regency ends', '周', 2)],
    (-805, '晉'): [('war', 'Jin attacks Tiao; birth of Chou, the heir of Jin (later Marquis Wen)', '晉', 1)],
    (-802, '晉'): [('war', 'Jin fights at Qianmu; birth of Chengshi, younger brother of the heir of Jin', '晉', 1)],
    (-800, '宋'): [('death', 'Death of Duke Hui of Song', '宋', 1)],
    (-796, '魯'): [('politics', 'King Xuan of Zhou puts Boyu of Lu to death and makes his brother Cheng ruler of Lu '
                                '(Duke Xiao)', '魯', 2)],
    (-785, '晉'): [('death', 'Death of Marquis Mu of Jin; his brother Shangshu seizes the throne and the heir Chou '
                             'flees', '晉', 2)],
    (-781, '晉'): [('violence', 'Chou kills Shangshu of Jin and becomes Marquis Wen of Jin', '晉', 2)],
    (-780, '周'): [('disaster', 'Earthquake in the land of the three rivers of Zhou (the Jing, Wei and Luo)', '周', 2)],
    (-779, '周'): [('politics', 'King You of Zhou takes Bao Si as his consort', '周', 1)],
    (-771, '周'): [('violence', 'King You of Zhou is killed by the Quanrong: the end of the Western Zhou', '周', 3)],
    (-771, '秦'): [('state', 'Qin is ranked among the feudal lords for the first time (Duke Xiang of Qin)', '秦', 2)],
    (-771, '鄭'): [('death', 'Duke Huan of Zheng is killed by the Quanrong with King You of Zhou', '鄭', 1)],
    (-770, '周'): [('state', 'King Ping of Zhou moves the capital east to Luoyi: the Eastern Zhou begins', '周', 3)],
    (-770, '秦'): [('religion', 'Qin sets up the Western Altar (Xizhi) to sacrifice to the White Emperor', '秦', 1)],
    (-766, '秦'): [('death', 'Duke Xiang of Qin dies at Mount Qi on a campaign against the Rong', '秦', 1)],
    (-757, '鄭'): [('birth', 'Birth of Wusheng, later Duke Zhuang of Zheng', '鄭', 1)],
    (-756, '秦'): [('religion', 'Qin builds the Fu Altar (Fuzhi)', '秦', 1)],
    (-754, '鄭'): [('birth', 'Birth of Duan of Zheng, younger brother of Wusheng', '鄭', 1)],
    (-747, '秦'): [('religion', 'Qin founds the shrine of the Chen Treasure (Chenbao)', '秦', 1)],
    (-745, '陳'): [('death', 'Death of Duke Wen of Chen', '陳', 1)],
    (-745, '晉'): [('politics', 'Marquis Zhao of Jin gives Quwo, a town larger than his capital, to his uncle '
                                'Chengshi', '曲沃', 2)],
    (-740, '楚'): [('ruler', 'King Wu of Chu comes to the throne', '楚', 2)],
    (-739, '晉'): [('violence', 'Pan Fu murders Marquis Zhao of Jin but fails to bring in Chengshi of Quwo; '
                                'Marquis Xiao takes the throne', '晉', 2)],
    (-733, '衛'): [('politics', 'Zhouxu, brother of Duke Huan of Wey, is dismissed and flees', '衛', 1)],
    (-731, '晉'): [('death', 'Death of Chengshi, Huanshu of Quwo; his son Zhuangbo succeeds him', '曲沃', 1)],
    (-729, '宋'): [('death', 'Death of Duke Xuan of Song, who leaves the throne to his brother He (Duke Mu)', '宋', 1)],
    (-724, '晉'): [('violence', 'Zhuangbo of Quwo murders Marquis Xiao of Jin; the people of Jin make his son Que '
                                'ruler (Marquis E)', '晉', 2)],
    (-806, '鄭'): [('founding', 'Duke Huan of Zheng, brother of King Xuan of Zhou, is given the fief of Zheng', '鄭', 2)],
}
# a few events of 722 to 477 BC that the Spring and Autumn Annals do not tell
EXTRA = {
    (-689, '楚'): [('state', 'King Wen of Chu makes Ying his capital', '楚', 2)],
    (-697, '秦'): [('war', 'Qin attacks Peng', '秦', 1)],
    (-678, '晉'): [('state', 'Duke Wu of Quwo takes Jin and is made its ruler by the King of Zhou', '晉', 2)],
    (-621, '秦'): [('death', 'Death of Duke Mu of Qin: 177 people are buried with him', '秦', 2)],
    (-613, '魯'): [('other', 'A comet enters the Northern Dipper', '魯', 1)],
}


# ---------------------------------------------------------------- events of 476 to 207 BC
PEOPLE = {'白起': 'Bai Qi', '王翦': 'Wang Jian', '王賁': 'Wang Ben', '蒙驁': 'Meng Ao', '蒙武': 'Meng Wu',
          '蒙恬': 'Meng Tian', '桓齮': 'Huan Yi', '王齕': 'Wang He', '王齮': 'Wang Yi', '樗里子': 'Chuli Ji',
          '樗里疾': 'Chuli Ji', '司馬錯': 'Sima Cuo', '衛鞅': 'Shang Yang', '商君': 'Shang Yang', '商鞅': 'Shang Yang',
          '公孫鞅': 'Shang Yang', '張儀': 'Zhang Yi', '章邯': 'Zhang Han', '趙奢': 'Zhao She', '廉頗': 'Lian Po',
          '趙括': 'Zhao Kuo', '田單': 'Tian Dan', '藺相如': 'Lin Xiangru', '公子無忌': 'Wuji, Lord Xinling',
          '無忌': 'Wuji, Lord Xinling', '信陵君': 'Lord Xinling', '春申君': 'Lord Chunshen', '黃歇': 'Huang Xie',
          '平原君': 'Lord Pingyuan', '孟嘗君': 'Lord Mengchang', '薛文': 'Tian Wen', '呂不韋': 'Lü Buwei',
          '嫪毐': 'Lao Ai', '荊軻': 'Jing Ke', '太子丹': 'Dan, the heir of Yan', '李園': 'Li Yuan',
          '項燕': 'Xiang Yan', '魏冉': 'Wei Ran', '穰侯魏冉': 'Wei Ran', '申不害': 'Shen Buhai', '樓緩': 'Lou Huan',
          '任鄙': 'Ren Bi', '芒卯': 'Mang Mao', '暴鳶': 'Bao Yuan', '龐涓': 'Pang Juan', '田忌': 'Tian Ji',
          '犀首': 'Xishou', '甘茂': 'Gan Mao', '鄒忌': 'Zou Ji', '知伯': 'Zhi Bo', '智伯': 'Zhi Bo',
          '晉知伯瑤': 'Zhi Bo Yao of Jin', '庶長': 'the general', '左庶長': 'the general', '公子擊': 'Prince Ji',
          '魏桓子': 'Viscount Huan of Wei', '韓康子': 'Viscount Kang of Han', '襄子': 'Viscount Xiang of Zhao',
          '章蟜': 'Zhang Jiao', '公子桑': 'Prince Sang', '庶長章': 'the general Zhang', '尉斯離': 'Commandant Si Li',
          '客卿錯': 'Sima Cuo', '秦尉錯': 'Sima Cuo', '內史騰': 'the governor Teng', '趙高': 'Zhao Gao',
          '劇辛': 'Ju Xin', '栗腹': 'Li Fu', '扈輒': 'Hu Zhe', '景缺': 'Jing Que', '唐眛': 'Tang Mei',
          '屈饨': 'Qu Gai', '申差': 'Shen Cha', '趙莊': 'Zhao Zhuang', '英': 'Ying'}

VERB = {'伐': ('attacks', 'attack'), '擊': ('attacks', 'attack'), '攻': ('attacks', 'attack'),
        '侵': ('invades', 'invade'), '襲': ('falls upon', 'fall upon'), '圍': ('besieges', 'besiege'),
        '拔': ('takes', 'take'), '取': ('takes', 'take'), '滅': ('conquers', 'conquer'), '救': ('relieves', 'relieve'),
        '破': ('defeats', 'defeat'), '敗': ('defeats', 'defeat'), '虜': ('captures', 'capture')}

NATURE = [
    (r'^彗星(?:復)?見', 'other', 'A comet is seen', 1),
    (r'^地(?:大)?動', 'disaster', 'Earthquake', 2),
    (r'^大水', 'disaster', 'Great flood', 1),
    (r'^(?:大)?旱', 'disaster', 'Drought', 1),
    (r'^.{0,3}蝗', 'disaster', 'Locusts', 1),
    (r'^民大疫', 'epidemic', 'Great epidemic', 2),
    (r'^(?:大)?饑', 'disaster', 'Famine', 1),
    (r'^.{1,3}山崩', 'disaster', 'A mountain collapses', 1),
]

# sentences translated by hand: (year, column, the sentence's first characters) -> (type, label, importance)
LATER = {
    (-475, '秦', '蜀人來賂'): ('politics', 'The people of Shu bring gifts to Qin', 1),
    (-474, '齊', '越人始來'): ('politics', 'Envoys of Yue come to Qi for the first time', 1),
    (-470, '魏', '衛出公飲'): ('politics', 'Duke Chu of Wey, attacked by his great officers, flees to Song', 1),
    (-461, '秦', '塹阿旁'): ('founding', 'Qin digs a moat along the river bank', 1),
    (-457, '趙', '襄子'): ('violence', 'Viscount Xiang of Zhao kills the King of Dai and takes Dai', 2),
    (-454, '趙', '與智伯分范'): ('politics', 'Zhao, Han and Wei share out the lands of the Fan and Zhonghang clans '
                                        'with Zhi Bo', 1),
    (-453, '趙', '襄子敗智伯晉陽'): ('battle', 'Battle of Jinyang: Zhao, Han and Wei defeat Zhi Bo and share out his '
                                             'lands', 3),
    (-445, '楚', '滅杞'): ('state', 'Chu conquers the state of Qǐ', 2),
    (-444, '秦', '伐義渠'): ('war', 'Qin attacks Yiqu and captures its king', 1),
    (-441, '秦', '南鄭反'): ('revolt', 'Nanzheng rebels against Qin', 1),
    (-430, '秦', '義渠伐秦'): ('war', 'Yiqu attacks Qin and reaches the north bank of the Wei', 1),
    (-425, '秦', '庶長晁殺懷公'): ('violence', 'The general Chao kills Duke Huai of Qin; his grandson Duke Ling is made '
                                         'ruler', 2),
    (-423, '韓', '韓殺之'): ('violence', 'Han kills Duke You of Zheng', 1),
    (-422, '秦', '作上下畤'): ('religion', 'Qin builds the Upper and Lower Altars', 1),
    (-420, '魏', '魏誅晉幽公'): ('violence', 'Wei puts Duke You of Jin to death and makes his brother Zhi ruler', 2),
    (-417, '秦', '城塹河瀕'): ('religion', 'Qin walls the bank of the Yellow River and, for the first time, gives a '
                                       'bride to the river god', 1),
    (-414, '趙', '中山武公初立'): ('ruler', 'Duke Wu of Zhongshan comes to the throne', 1),
    (-409, '秦', '初令吏帶劍'): ('politics', 'Qin allows its officials to wear swords for the first time', 1),
    (-408, '秦', '塹洛'): ('economy', 'Qin digs a moat along the Luo, walls Chongquan and taxes grain for the first '
                                  'time', 2),
    (-405, '齊', '田會以廩丘反'): ('revolt', 'Tian Hui rebels against Qi, holding Linqiu', 1),
    (-403, '楚', '魏、韓、趙始列為諸侯'): ('state', 'Wei, Han and Zhao are recognised as states by the King of Zhou: '
                                               'the partition of Jin', 3),
    (-403, '周', '九鼎震'): ('other', 'The Nine Tripods of Zhou shake', 1),
    (-402, '楚', '盜殺聲王'): ('violence', 'Bandits kill King Sheng of Chu', 2),
    (-399, '魏', '虢山崩'): ('disaster', 'Mount Guo collapses and blocks the Yellow River', 2),
    (-397, '韓', '三月，盜殺韓相俠累'): ('violence', 'Assassins kill Xia Lei, chancellor of Han', 2),
    (-396, '韓', '鄭相子陽之徒殺其君繻公'): ('violence', 'The followers of the late chancellor Ziyang kill Duke Xu of '
                                                     'Zheng', 1),
    (-386, '齊', '田常曾孫田和始列為諸侯'): ('state', 'Tian He is recognised as ruler of Qi; Duke Kang of Qi is moved to '
                                                   'the coast', 2),
    (-386, '趙', '武公子朝作亂'): ('revolt', 'Prince Chao of Zhao rebels and flees to Wei', 1),
    (-385, '秦', '庶長改迎靈公太子'): ('ruler', 'The general Gai brings in the son of Duke Ling as Duke Xian of Qin and '
                                             'kills Duke Chu', 2),
    (-383, '秦', '城櫟陽'): ('state', 'Qin walls Yueyang and makes it its capital', 2),
    (-379, '齊', '康公卒'): ('state', 'Death of Duke Kang of Qi: the house of Jiang ends and the Tian take all of Qi', 2),
    (-379, '秦', '初縣蒲'): ('politics', 'Qin makes Pu, Lantian and Shanmingshi counties', 1),
    (-376, '魏', '魏、韓、趙滅晉'): ('state', 'Wei, Han and Zhao end the state of Jin and share out its last lands', 3),
    (-375, '韓', '滅鄭'): ('state', 'Han conquers the state of Zheng', 3),
    (-374, '秦', '縣櫟陽'): ('politics', 'Qin makes Yueyang a county', 1),
    (-371, '韓', '韓嚴殺其君'): ('violence', 'Han Yan kills Marquis Ai of Han', 2),
    (-369, '秦', '民大疫'): ('epidemic', 'Great epidemic in Qin', 2),
    (-368, '秦', '櫟陽雨金'): ('other', 'It rains gold at Yueyang from the fourth to the eighth month', 1),
    (-364, '秦', '章蟜與晉戰石門'): ('battle', 'Battle of Shimen: Qin defeats Wei and beheads 60,000; the King of Zhou '
                                           'congratulates Qin', 2),
    (-362, '秦', '與魏戰少梁'): ('battle', 'Battle of Shaoliang: Qin defeats Wei and captures its heir', 2),
    (-360, '秦', '天子致胙'): ('politics', 'The King of Zhou sends sacrificial meat to Qin', 1),
    (-359, '魏', '星晝墮'): ('other', 'A star falls by day with a noise in Wei', 1),
    (-357, '齊', '封鄒忌為成侯'): ('politics', 'Zou Ji is made Lord Cheng in Qi', 1),
    (-355, '齊', '與魏會田於郊'): ('treaty', 'The rulers of Qi and Wei meet to hunt in the outskirts', 1),
    (-354, '趙', '魏圍我邯鄲'): ('war', 'Wei besieges Handan, the capital of Zhao', 2),
    (-353, '齊', '敗魏桂陵'): ('battle', 'Battle of Guiling: Qi defeats Wei', 3),
    (-353, '趙', '魏拔邯鄲'): ('war', 'Wei takes Handan, the capital of Zhao', 2),
    (-352, '秦', '衛公孫鞅為大良造'): ('politics', 'Shang Yang becomes Daliangzao, the highest minister of Qin, and '
                                             'takes Anyi from Wei', 2),
    (-352, '魏', '諸侯圍我襄陵'): ('war', 'The lords besiege Xiangling in Wei; Wei builds a long wall', 1),
    (-351, '魏', '歸趙邯鄲'): ('treaty', 'Wei gives Handan back to Zhao; covenant on the Zhang River', 2),
    (-351, '韓', '申不害相'): ('politics', 'Shen Buhai becomes chancellor of Han', 2),
    (-350, '秦', '初聚小邑為三十一縣'): ('politics', "Shang Yang's reforms: Qin joins its villages into 31 counties and "
                                               'opens the field boundaries', 3),
    (-349, '韓', '韓姬弒其君悼公'): ('violence', 'Han Ji murders his ruler, Duke Dao', 1),
    (-348, '秦', '初為賦'): ('economy', 'Qin levies a poll tax for the first time', 2),
    (-343, '秦', '天子致伯'): ('politics', 'The King of Zhou names Duke Xiao of Qin hegemon (ba)', 2),
    (-342, '秦', '諸侯畢賀'): ('politics', 'The lords all congratulate Qin; Qin assembles the lords at Ze', 2),
    (-341, '魏', '齊虜我太子申'): ('battle', 'Battle of Maling: Qi captures Shen, the heir of Wei, and kills the '
                                          'general Pang Juan', 3),
    (-340, '秦', '封大良造商鞅'): ('politics', 'Shang Yang is given the fief of Shang', 2),
    (-340, '魏', '秦商君伐我'): ('war', 'Shang Yang of Qin attacks Wei and captures Prince Ang', 2),
    (-338, '秦', '孝公薨'): ('death', 'Death of Duke Xiao of Qin; Shang Yang rebels and is killed', 3),
    (-337, '韓', '申不害卒'): ('death', 'Death of Shen Buhai', 1),
    (-336, '秦', '行錢'): ('economy', 'Qin issues coins for the first time', 2),
    (-336, '魏', '孟子來'): ('culture', 'Mencius comes to the court of Wei and speaks to King Hui of benevolence, not '
                                     'profit', 2),
    (-334, '魏', '與諸侯會徐州'): ('treaty', 'The rulers of Wei and Qi meet at Xuzhou and recognise each other as kings', 2),
    (-333, '秦', '陰晉人犀首為大良造'): ('politics', 'Gongsun Yan (Xishou) of Yinjin becomes Daliangzao of Qin', 1),
    (-333, '韓', '高門成'): ('death', 'Death of Marquis Zhao of Han as his High Gate is finished', 1),
    (-332, '趙', '齊、魏伐我'): ('war', 'Qi and Wei attack Zhao; Zhao breaks the Yellow River dykes to flood them', 2),
    (-330, '秦', '魏入河西地于秦'): ('treaty', 'Wei gives up its lands west of the Yellow River to Qin', 2),
    (-328, '秦', '張儀相'): ('politics', 'Zhang Yi becomes chancellor of Qin; Wei gives up its Upper Commandery', 2),
    (-325, '秦', '四月戊午'): ('ruler', 'The ruler of Qin (King Huiwen) takes the title of king', 3),
    (-323, '韓', '君為王'): ('ruler', 'The ruler of Han takes the title of king', 2),
    (-323, '燕', '君為王'): ('ruler', 'The ruler of Yan takes the title of king', 2),
    (-322, '秦', '張儀免相'): ('politics', 'Zhang Yi leaves the chancellorship of Qin for that of Wei', 1),
    (-321, '齊', '封田嬰於薛'): ('politics', 'Tian Ying is given the fief of Xue', 1),
    (-318, '秦', '五國共擊秦'): ('war', 'Five states attack Qin together and fail', 3),
    (-318, '齊', '宋自立為王'): ('ruler', 'The ruler of Song takes the title of king', 2),
    (-316, '秦', '擊蜀'): ('state', 'Qin conquers Shu', 3),
    (-316, '燕', '君讓其臣子之國'): ('ruler', 'King Kuai of Yan gives his throne to his minister Zizhi', 2),
    (-314, '燕', '君噲及太子相子之皆死'): ('violence', 'King Kuai of Yan, the heir and Zizhi all die in the civil war '
                                                'of Yan', 2),
    (-313, '秦', '樗里子擊藺陽'): ('war', 'Chuli Ji of Qin takes Lin from Zhao and captures its general Zhao Zhuang', 2),
    (-311, '秦', '蜀相殺蜀侯'): ('violence', 'The chancellor of Shu kills the Marquis of Shu', 1),
    (-309, '秦', '初置丞相'): ('politics', 'Qin creates the office of chancellor (chengxiang): Chuli Ji and Gan Mao', 2),
    (-309, '魏', '張儀死'): ('death', 'Death of Zhang Yi', 2),
    (-307, '趙', '初胡服'): ('politics', 'King Wuling of Zhao adopts the dress of the Hu horsemen for his army', 3),
    (-307, '秦', '拔宜陽城'): ('war', 'Qin takes Yiyang from Han, beheading 60,000', 2),
    (-301, '秦', '蜀反'): ('revolt', 'Shu rebels; Sima Cuo kills its governor and restores order', 1),
    (-299, '秦', '楚王來'): ('politics', 'King Huai of Chu comes to Qin and is held there', 3),
    (-298, '魏', '與齊、韓共擊秦于函谷'): ('war', 'Wei, Qi and Han attack Qin at the Hangu Pass', 2),
    (-298, '趙', '以公子勝為相'): ('politics', 'Prince Sheng becomes chancellor of Zhao as Lord Pingyuan', 1),
    (-296, '楚', '懷王卒于秦'): ('death', 'Death of King Huai of Chu, a prisoner in Qin', 2),
    (-295, '趙', '圍殺主父'): ('violence', 'The former king of Zhao, Wuling, is besieged and starved to death; Zhao, '
                                       'Qi and Yan conquer Zhongshan', 3),
    (-293, '秦', '白起擊伊闕'): ('battle', 'Battle of Yique: Bai Qi of Qin defeats Han and Wei, beheading 240,000', 3),
    (-288, '秦', '十月為帝'): ('ruler', 'The kings of Qin and Qi call themselves emperors (di) and give the title up '
                                      'again', 2),
    (-286, '齊', '齊滅宋'): ('state', 'Qi conquers the state of Song', 3),
    (-284, '燕', '與秦、三晉擊齊'): ('war', 'Yan, Qin and the three Jin states defeat Qi; Yan takes Linzi', 3),
    (-284, '齊', '五國共擊湣王'): ('war', 'Five states attack King Min of Qi, who flees to Ju', 2),
    (-279, '趙', '與秦會黽池'): ('treaty', 'The kings of Zhao and Qin meet at Mianchi; Lin Xiangru goes with the king of '
                                         'Zhao', 2),
    (-278, '秦', '白起擊楚'): ('war', 'Bai Qi of Qin takes Ying, the capital of Chu, and makes it the Southern '
                                       'Commandery', 3),
    (-278, '楚', '秦拔我郢'): ('state', 'The King of Chu flees to Chen after Qin takes Ying and burns Yiling', 2),
    (-277, '秦', '白起封為武安君'): ('politics', 'Bai Qi is made Lord Wu\'an', 1),
    (-276, '魏', '封弟公子無忌為信陵君'): ('politics', 'Prince Wuji of Wei is made Lord Xinling', 1),
    (-273, '秦', '白起擊魏華陽軍'): ('battle', 'Battle of Huayang: Bai Qi of Qin defeats Wei and Zhao, beheading '
                                            '150,000', 3),
    (-270, '趙', '秦攻韓閼與'): ('battle', 'Battle of Yuyu: Zhao She of Zhao defeats Qin', 2),
    (-265, '秦', '宣太后薨'): ('death', 'Death of the Queen Dowager Xuan of Qin', 2),
    (-262, '楚', '黃歇為相'): ('politics', 'Huang Xie (Lord Chunshen) becomes chancellor of Chu', 1),
    (-261, '趙', '使廉頗拒秦於長平'): ('war', 'Lian Po holds Changping against Qin', 2),
    (-260, '秦', '白起破趙長平'): ('battle', 'Battle of Changping: Bai Qi of Qin defeats Zhao and kills 450,000 of its '
                                           'soldiers', 3),
    (-257, '秦', '王齕、鄭安平圍邯鄲'): ('battle', 'Siege of Handan: Qin is driven off by Wei and Chu', 3),
    (-256, '周', '赧王卒'): ('death', 'Death of King Nan of Zhou, the last king of Zhou', 3),
    (-255, '秦', '取西周'): ('state', 'Qin takes the Western Zhou', 2),
    (-249, '楚', '楚滅魯'): ('state', 'Chu ends the state of Lu', 3),
    (-249, '秦', '呂不韋相'): ('politics', 'Lü Buwei becomes chancellor of Qin', 2),
    (-249, '秦', '取東周'): ('state', 'Qin takes the Eastern Zhou', 2),
    (-247, '魏', '無忌率五國兵敗秦軍河外'): ('battle', 'Lord Xinling leads five states and defeats Qin beyond the '
                                                     'Yellow River', 2),
    (-246, '周', '擊取晉陽'): ('war', 'Qin takes Jinyang in Zhao', 2),
    (-243, '周', '七月'): ('disaster', 'Locusts cover the land', 2),
    (-241, '楚', '王東徙壽春'): ('state', 'Chu moves its capital to Shouchun and names it Ying', 2),
    (-241, '周', '五國共擊秦'): ('war', 'Five states attack Qin together', 2),
    (-238, '周', '嫪毐為亂'): ('revolt', 'Lao Ai rebels in Qin and is put down', 2),
    (-238, '楚', '李園殺春申君'): ('violence', 'Li Yuan kills Lord Chunshen of Chu', 2),
    (-237, '周', '相國呂不韋免'): ('politics', 'Lü Buwei is dismissed as chancellor of Qin', 2),
    (-235, '周', '呂不韋卒'): ('death', 'Death of Lü Buwei', 2),
    (-235, '周', '發四郡兵助魏擊楚'): ('war', 'Qin sends the troops of four commanderies to help Wei attack Chu', 1),
    (-233, '周', '韓使非來'): ('death', 'Han Fei comes to Qin as an envoy of Han and is put to death there', 2),
    (-230, '周', '內史騰擊得韓王安'): ('state', 'Qin conquers Han and makes it the Yingchuan Commandery', 3),
    (-228, '周', '王翦拔趙'): ('state', 'Wang Jian of Qin takes Handan and captures King Qian of Zhao; Prince Jia makes '
                                     'himself King of Dai', 3),
    (-227, '周', '燕太子使荊軻刺王'): ('violence', 'Jing Ke, sent by Dan, the heir of Yan, fails to kill the King of Qin', 3),
    (-226, '燕', '秦拔我薊'): ('war', 'Qin takes Ji, the capital of Yan, and captures Dan, the heir of Yan', 2),
    (-226, '燕', '王徙遼東'): ('state', 'The King of Yan moves to Liaodong', 2),
    (-225, '周', '王賁擊魏'): ('state', 'Wang Ben of Qin conquers Wei and captures its king, Jia', 3),
    (-224, '周', '王翦、蒙武擊破楚軍'): ('battle', 'Wang Jian and Meng Wu of Qin defeat Chu and kill its general Xiang Yan', 2),
    (-223, '周', '王翦、蒙武破楚'): ('state', 'Qin conquers Chu and captures its king, Fuchu', 3),
    (-222, '周', '王賁擊燕'): ('state', 'Wang Ben of Qin conquers Yan and Dai', 3),
    (-221, '周', '王賁擊齊'): ('state', 'Qin conquers Qi and unites China: the King of Qin takes the title of emperor', 3),
    (-220, '周', '更命河為'): ('politics', 'The First Emperor divides the empire into 36 commanderies and unifies the '
                                       'script', 3),
    (-219, '周', '為阿房宮'): ('founding', 'The First Emperor builds the Epang Palace and the imperial roads', 2),
    (-214, '周', '遣諸逋亡及賈人贅婿略取陸梁'): ('war', 'Qin conquers the south (Guilin, Nanhai and Xiang '
                                                       'commanderies) and builds the Long Wall on the Yellow River', 3),
    (-212, '周', '為直道'): ('founding', 'Qin builds the Straight Road from Jiuyuan to Ganquan', 2),
    (-210, '周', '十月'): ('death', 'Death of the First Emperor at Shaqiu; Huhai becomes the Second Emperor', 3),
    (-209, '周', '其九月'): ('revolt', 'The commanderies and counties rise against Qin', 3),
    (-207, '周', '趙高反'): ('state', 'Zhao Gao forces the Second Emperor to kill himself; Ziying kills Zhao Gao and '
                                    'surrenders to the rebels: the end of Qin', 3),
}
# places of the hand-translated sentences, when not the capital of their column: (year, column) for all the
# sentences of a cell, or (year, column, first characters) for one
LATER_PLACE = {(-453, '趙'): '晉陽', (-353, '齊'): '桂陵', (-341, '魏'): '馬陵', (-293, '秦'): '伊闕',
               (-273, '秦'): '華陽', (-270, '趙'): '閼與', (-260, '秦'): '長平', (-261, '趙'): '長平',
               (-257, '秦'): '邯鄲', (-354, '趙'): '邯鄲', (-353, '趙'): '邯鄲', (-298, '魏'): '函谷',
               (-247, '魏'): '河外', (-210, '周'): '沙丘', (-226, '燕', '秦拔我薊'): '薊', (-278, '秦'): '郢',
               (-226, '燕', '王徙遼東'): '遼東', (-279, '趙'): '黽池', (-334, '魏'): '徐州', (-284, '燕'): '臨菑',
               (-241, '楚'): '壽春', (-249, '秦', '取東周'): '鞏', (-255, '秦'): '王城',
               (-470, '魏'): '衛', (-403, '楚'): '周', (-396, '韓'): '鄭', (-423, '韓', '韓殺之'): '鄭',
               (-311, '秦'): '蜀', (-301, '秦'): '蜀', (-316, '秦', '擊蜀'): '蜀', (-445, '楚'): '杞',
               (-249, '楚'): '魯', (-313, '秦'): '藺', (-364, '秦'): '石門', (-230, '周'): '韓',
               (-225, '周'): '大梁', (-224, '周'): '楚', (-223, '周'): '楚', (-222, '周'): '遼東', (-286, '齊'): '宋',
               (-376, '魏'): '晉', (-307, '秦'): '宜陽',
               (-221, '周'): '咸陽', (-220, '周'): '咸陽', (-219, '周'): '咸陽', (-207, '周'): '咸陽',
               (-209, '周'): '咸陽', (-227, '周'): '咸陽', (-212, '周'): '咸陽', (-214, '周'): '咸陽'}
PLACES.update({'鞏': ('Gong', 112.980, 34.770), '王城': ('Wangcheng (Luoyang)', 112.450, 34.680),
               '石門': ('Shimen', 110.900, 35.000), '焦': ('Jiao', 111.200, 34.780), '蒲陽': ('Puyang', 110.950, 36.690),
               '重丘': ('Chongqiu', 113.600, 33.300)})
PLACES.setdefault('黽池', ('Mianchi', 111.760, 34.770))


def sentences(cell):
    """The sentences of a cell, without the year of the reign it begins with (三十七十月 is year 37, tenth month)."""
    s = re.sub(r'（[^）]*）', '', cell).strip()
    if not s.startswith('二世'):
        s = re.sub(r'^(?:[一二三四五六七八九]?十)?[一二三四五六七八九]?', '', s)
    s = s.lstrip('。')
    return [x for x in re.split(r'。+', s) if x.strip()]


def cell_text(cell):
    s = re.sub(r'（[^）]*）', '', cell).strip()
    if not s.startswith('二世'):
        s = re.sub(r'^(?:[一二三四五六七八九]?十)?[一二三四五六七八九]?', '', s)
    return s.lstrip('。').rstrip('。')


PERSON_STATE = {'知伯': '晉', '智伯': '晉', '晉知伯瑤': '晉', '暴鳶': '韓', '春申君': '楚', '田單': '齊'}


def subj_of(s, col):
    """(state key, person label or None, rest of the clause, explicit, [state keys]) for the subject a clause
    starts with; "秦、韓、魏、齊敗我" has four."""
    m = re.match(r'^((?:' + STATE_ALT + r')(?:、(?:' + STATE_ALT + r'))+)(?=[伐擊攻侵圍敗破救共])', s)
    if m:
        sts = m.group(1).split('、')
        return sts[0], None, s[m.end():], True, sts
    st, who, explicit = col, None, False
    m = re.match(r'^(' + STATE_ALT + r')(?:人|師|兵)?', s)
    if m and not re.match(r'^(' + STATE_ALT + r')(王|君|公|侯|伯)', s) and s[m.end():m.end() + 1] != '城':
        st, s, explicit = m.group(1), s[m.end():], True
    for p in sorted(PEOPLE, key=len, reverse=True):
        if s.startswith(p):
            who, s = PEOPLE[p], s[len(p):]
            if p in PERSON_STATE:
                st, explicit = PERSON_STATE[p], True
            break
    return st, who, s, explicit, [st]


def number(s):
    """萬 and 千: 斬首三萬 30,000, 斬首七千 7,000."""
    m = re.match(r'^([' + NUM + r']+)(萬|千)$', s)
    if not m:
        return None
    return cq.cnum(m.group(1)) * (10000 if m.group(2) == '萬' else 1000)


def parts_of(o):
    return [x for x in re.split(r'[、及]', o) if x]


def obj_en(o, col):
    """(English, target state key or None, place keys) of the object of a verb."""
    if o in ('我', '我軍', '我師', '我兵'):
        return state_en(col), col, set()
    if o.startswith('我'):
        n = towns(o[1:])
        if n:
            return f'{n} of {state_en(col)}', col, set()
        return f'{place(o[1:])} in {state_en(col)}', col, set(parts_of(o[1:]))
    ps = parts_of(o)
    if len(ps) > 1 and all(re.match(r'^(' + STATE_ALT + r')$', x) or x in PLACES for x in ps):
        ens = [state_en(x) if x in NAMES else PLACES[x][0] for x in ps]
        tk = next((x for x in ps if x in NAMES), None)
        return ', '.join(ens[:-1]) + ' and ' + ens[-1], tk, {x for x in ps if x not in NAMES}
    if re.match(r'^(' + STATE_ALT + r')$', o):
        return state_en(o), o, set()
    n = towns(o)
    if n:
        return n, None, set()
    m = re.match(r'^(' + STATE_ALT + r')(.+)$', o)
    if m and m.group(1) in CAPITALS and o not in PLACES and len(m.group(2)) >= 2:
        n = towns(m.group(2))
        if n:
            return f'{n} of {state_en(m.group(1))}', m.group(1), set()
        return place(o), m.group(1), set(parts_of(m.group(2)))
    return place(o), None, set(parts_of(o))


FAIL = ('不勝', '不拔', '不克', '弗克', '未拔而解')


def ruler_en(o):
    """"惠王" King Hui, or None."""
    m = re.match(r'^(.{1,2})(王|公|侯)$', o)
    if m and all(ch in cq.POSTHUMOUS for ch in m.group(1)):
        return f'{RANK[m.group(2)]} ' + ''.join(cq.POSTHUMOUS[ch] for ch in m.group(1)).capitalize()
    return None


def follow(c, col, plural, tgt=None):
    """(English, place keys) for a clause that goes on from the one before, or None. tgt is the state attacked."""
    v3 = (lambda a, b: b if plural else a)
    mm = re.match(r'^(?:虜|得|取|執)(?:(' + STATE_ALT + r')|其|我)?將(?:軍)?(.{0,3})$', c)
    if mm:
        who = f'the general {person(mm.group(2))}' if mm.group(2) else 'a general'
        of = f' of {state_en(mm.group(1))}' if mm.group(1) and not mm.group(2) else ''
        return f', and {v3("captures", "capture")} {who}{of}', set()
    mm = re.match(r'^(?:取|拔|得)(.+)$', c)
    if mm and not re.search(r'[之其以為而]', mm.group(1)):
        t2, _, ks = obj_en(mm.group(1), col)
        if tgt and t2[0].isdigit():
            t2 += f' of {state_en(tgt)}'
        return f', and {v3("takes", "take")} {t2}', ks
    mm = re.match(r'^(?:至|到)(.+)$', c)
    if mm and len(mm.group(1)) <= 4:
        return f', reaching {place(mm.group(1))}', set(parts_of(mm.group(1)))
    mm = re.match(r'^斬首(.+)$', c)
    if mm and number(mm.group(1)):
        return f', beheading {number(mm.group(1)):,}', set()
    mm = re.match(r'^圍(.{1,2}[王公侯])$', c)
    if mm and ruler_en(mm.group(1)):
        return f', and {v3("besieges", "besiege")} {ruler_en(mm.group(1))}', set()
    mm = re.match(r'^(毀|圍|築|城)(.{1,6})$', c)
    if mm:
        v = {'毀': ('destroys', 'destroy'), '圍': ('besieges', 'besiege'), '築': ('fortifies', 'fortify'),
             '城': ('walls', 'wall')}[mm.group(1)]
        return f', and {v3(*v)} {place(mm.group(2))}', set(parts_of(mm.group(2)))
    if c in ('降之',):
        return ', which surrenders', set()
    if c in ('破之',):
        return f', and {v3("defeats", "defeat")} it', set()
    if c in FAIL or c == '敗焉':
        return ', without success', set()
    if c in ('我不利', '不利'):
        return f', and {v3("loses", "lose")}', set()
    mm = re.match(r'^執(' + STATE_ALT + r')君$', c)
    if mm:
        return f', and {v3("seizes", "seize")} the ruler of {state_en(mm.group(1))}', set()
    mm = re.match(r'^為(' + STATE_ALT + r')所敗$', c)
    if mm:
        return f', but {"are" if plural else "is"} defeated by {state_en(mm.group(1))}', set()
    mm = re.match(r'^(' + STATE_ALT + r')(?:破|敗)我(?:軍|師)?$', c)
    if mm:
        return f', but {state_en(mm.group(1))} defeats {state_en(col)}', set()
    mm = re.match(r'^殺(.{2,3})$', c)
    if mm and (mm.group(1) in PEOPLE or not re.search(r'[之其我]', mm.group(1))):
        return f', and {v3("kills", "kill")} {person(mm.group(1))}', set()
    return None


PLURAL = ('三晉', '五國', '諸侯', '翟', '戎', '犬戎', '胡')


def states_list(s):
    """['韓', '趙'] for "韓、趙", or None."""
    xs = re.split(r'[、及]', s)
    return xs if all(re.match(r'^(' + STATE_ALT + r')$', x) for x in xs) else None


def and_list(xs):
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]


def rule(sent, col, y, carry=None):
    """A candidate record (dict) for a sentence of the formulas this tool reads, or None. carry is (subject,
    state attacked) of the sentence before in the cell, for a sentence that leaves them out ("秦擊我。取城大小六十一")."""
    for pat, typ, lab, s in NATURE:
        if re.match(pat, sent):
            return dict(typ=typ, label=f'{lab} in {state_en(col)}', imp=s, subj=None, tgt=None, keys=set(), plc=None)
    if re.match(r'^日(、月)?蝕', sent):
        return None
    if col == '秦' and y >= -403:
        # in Qin's column after the partition of Jin, "Jin" is Wei (not in Jinyang, Linjin, Yinjin)
        sent = re.sub(r'(?<![臨陰])晉(?!陽)', '魏', sent)
    clauses = [c for c in sent.split('，') if c]
    first = clauses[0]
    # deaths of rulers: 晉定公卒, 簡王卒, 襄子卒
    m = re.match(r'^(' + STATE_ALT + r')?(.{1,2})(公|侯|伯|王|君|子)(卒|薨|崩)$', first)
    if m and all(ch in cq.POSTHUMOUS for ch in m.group(2)):
        st = m.group(1) or col
        post = ''.join(cq.POSTHUMOUS[ch] for ch in m.group(2))
        if len(m.group(2)) == 2:
            post = cq.POSTHUMOUS[m.group(2)[0]] + cq.POSTHUMOUS[m.group(2)[1]].lower()
        return dict(typ='death', label=f'Death of {RANK[m.group(3)]} {post} of {state_en(st)}',
                    imp=2 if m.group(3) == '王' else 1, subj=None, tgt=st, keys=set(), plc=None)
    st, who, rest, explicit, sts0 = subj_of(first, col)
    carry_tgt = None
    if not explicit and not who and carry and re.match(r'^(取|拔|得)', rest):
        st, carry_tgt = carry
        sts0 = [st]
    subj = f'{who} of {state_en(st)}' if who and not who.startswith('the general') else state_en(st)
    plural = st in PLURAL
    if len(sts0) > 1:
        subj, plural = and_list([state_en(x) for x in sts0]), True
    r = rule_body(sent, col, y, clauses, st, who, rest, subj, plural, carry_tgt)
    if r is not None and r.get('subj') is not None:
        r.setdefault('subjs', set(sts0))
    return r


def rule_body(sent, col, y, clauses, st, who, rest, subj, plural, carry_tgt):
    v3 = (lambda a, b: b if plural else a)
    # a general defeated: 秦敗我將軍英, 秦破我將項燕
    m = re.match(r'^(?:敗|破)我(?:軍)?將(?:軍)?(.{1,3}?)(?:(?:于|於)(.{1,3}))?$', rest)
    if m:
        plc = m.group(2)
        return dict(typ='battle', label=(f'Battle of {place(plc)}: ' if plc else '') +
                    f'{subj} {v3("defeats", "defeat")} {state_en(col)} and its general {person(m.group(1))}',
                    imp=2, subj=st, tgt=col, keys={col} | ({plc} if plc else set()), plc=plc)
    # battles: 敗X(于)Y, X敗我(于)Y, 敗X師
    m = re.match(r'^(敗|破)(我|(?:' + STATE_ALT + r')(?:、(?:' + STATE_ALT + r'))*)(軍|師|兵)?(?:于|於)?(.{0,3})$', rest)
    if m and not towns(m.group(4)) and not (m.group(4) and m.group(4)[0] in '之其'):
        sts = states_list(m.group(2))
        if sts and len(sts) > 1:
            tgt, tk = and_list([state_en(x) for x in sts]), sts[0]
        else:
            tgt, tk, _ = obj_en(m.group(2), col)
        plc = m.group(4) or None
        label = (f'Battle of {place(plc)}: ' if plc else '') + f'{subj} {v3("defeats", "defeat")} {tgt}'
        keys = {k for k in (plc, tk) if k} | set(sts or [])
        for c in clauses[1:]:
            f = follow(c, col, plural, tk)
            if f:
                label += f[0]
                keys |= f[1]
        return dict(typ='battle', label=label, imp=2, subj=st, tgt=tk, keys=keys, plc=plc, tgt_en=tgt)
    # battles: 與X戰(于)Y, 與X、Z戰
    m = re.match(r'^與((?:' + STATE_ALT + r')(?:、(?:' + STATE_ALT + r'))*)戰(?:于|於)?(.{0,3})$', rest)
    if m and states_list(m.group(1)):
        sts = states_list(m.group(1))
        plc = m.group(2) or None
        label = (f'Battle of {place(plc)}: ' if plc else '') + \
            f'{subj} {v3("fights", "fight")} {and_list([state_en(x) for x in sts])}'
        keys = set(sts) | ({plc} if plc else set())
        for c in clauses[1:]:
            f = follow(c, col, plural, sts[0])
            if f:
                label += f[0]
                keys |= f[1]
        return dict(typ='battle', label=label, imp=2, subj=st, tgt=sts[0], keys=keys, plc=plc,
                    tgt_en=and_list([state_en(x) for x in sts]))
    # joint wars: 與X、Y擊Z
    m = re.match(r'^與((?:' + STATE_ALT + r')(?:、(?:' + STATE_ALT + r'))*)(?:共)?(伐|擊|攻)(.+)$', rest)
    if m and states_list(m.group(1)) and not who:
        allies = [state_en(st)] + [state_en(x) for x in states_list(m.group(1))]
        r = rule(m.group(2) + m.group(3) + ('，' + '，'.join(clauses[1:]) if clauses[1:] else ''), col, y)
        if r and r['typ'] == 'war' and r['label'].startswith(state_en(col) + ' '):
            verb = VERB[m.group(2)][1]
            body = r['label'][len(state_en(col)) + 1:].split(' ', 1)[1]
            for a_, b_ in ((', and takes ', ', and take '), (', and captures ', ', and capture '),
                           (', and kills ', ', and kill '), (', but is ', ', but are ')):
                body = body.replace(a_, b_)
            r['label'] = f'{and_list(allies)} {verb} {body}'
            r['subjs'] = {st} | set(states_list(m.group(1)))
            r['subj'] = st
            return r
    # wars: 伐X, X伐我, 拔X, 取X, 圍X, 滅X, 擊X, 侵X, 救X; 伐取X, 伐入X, 伐到X, 擊守X
    m = re.match(r'^(?:來)?(伐|擊|攻|侵|襲|圍|拔|取|滅|救)(取|入|到|至|守)?(.+)$', rest)
    if m and not (st == col and m.group(3) == '我'):
        v, v2, o = m.group(1), m.group(2), m.group(3)
        tail = ''
        for f in FAIL:
            if o.endswith(f):
                o, tail = o[:-len(f)], ', without success'
        m2 = re.match(r'^(' + STATE_ALT + r'|我)(?:于|於)(.{1,3})$', o)
        at = None
        if m2:
            o, at = m2.group(1), m2.group(2)
        m3 = re.match(r'^(' + STATE_ALT + r')(取|至|到)(.{1,4})$', o)
        if m3 and not v2:
            o, v2, at = m3.group(1), m3.group(2), m3.group(3)
        if not o or re.search(r'[之其以為而]', o) or len(o) > 8:
            return None
        tgt, tk, keys = obj_en(o, col)
        if tk == st and not o.startswith('我') and v != '救':
            return None
        if tk is None and carry_tgt:
            tk = carry_tgt
            if tgt[0].isdigit():
                tgt += f' of {state_en(tk)}'
            else:
                tgt += f' in {state_en(tk)}'
        elif tk is None and st != col and col in CAPITALS and not towns(o):
            # in the column of the state attacked, a town without its state is that state's
            tk, tgt = col, f'{tgt} in {state_en(col)}'
        verb = VERB[v][1] if plural else VERB[v][0]
        if v2 in ('入',):
            label = f'{subj} {verb} {state_en(col)}, entering {place(o)}'
            tk, keys = col, set(parts_of(o))
        elif v2 in ('到', '至') and not at:
            label = f'{subj} {verb} {state_en(col)}, reaching {place(o)}'
            tk, keys = col, set(parts_of(o))
        elif v2 == '守':
            label = f'{subj} {verb} and {v3("occupies", "occupy")} {tgt}'
        elif v2 == '取' and not at:
            label = f'{subj} {verb} and {v3("takes", "take")} {tgt}'
        else:
            label = f'{subj} {verb} {tgt}'
            if at and v2 in ('取',):
                label += f', and {v3("takes", "take")} {place(at)}'
                keys |= set(parts_of(at))
            elif at and v2 in ('至', '到'):
                label += f', reaching {place(at)}'
                keys |= set(parts_of(at))
            elif at:
                label += f' at {place(at)}'
                keys |= set(parts_of(at))
        label += tail
        typ, s = ('state', 3) if v == '滅' else ('war', 2 if v in ('拔', '圍') else 1)
        for c in clauses[1:]:
            f = follow(c, col, plural, tk)
            if f:
                label += f[0]
                keys |= f[1]
                if 'beheading' in f[0]:
                    s = max(s, 2)
        keys = {k[:-1] if k.endswith('城') and k[:-1] in PLACES else k for k in keys}
        plc = next((k for k in [o, o[1:], o[:-1]] + sorted(keys) if k in PLACES and AMBIGUOUS.get(k, y) == y), None)
        return dict(typ=typ, label=label, imp=s, subj=st, tgt=tk, keys=keys | ({tk} if tk else set()), plc=plc,
                    verb=v)
    # walls: 城X
    m = re.match(r'^城(.{1,4})$', rest)
    if m and not towns(m.group(1)):
        return dict(typ='founding', label=f'{state_en(st)} walls {place(m.group(1))}', imp=1, subj=st, tgt=None,
                    keys=set(parts_of(m.group(1))), plc=m.group(1))
    # meetings: 與X會Y
    m = re.match(r'^與(.{1,8}?)(?:王|君)?會(?:于|於)?(.{1,3})$', rest)
    if m and states_list(m.group(1)):
        allst = [state_en(st)] + [state_en(x) for x in states_list(m.group(1))]
        pl = place(m.group(2))
        prep = '' if re.match(r'^(south|north|east|west) of ', pl) else 'in ' if pl.startswith('the ') else 'at '
        return dict(typ='treaty', label=f'Meeting of {and_list(allst)} {prep}{pl}',
                    imp=1, subj=st, tgt=None, keys={m.group(2)}, plc=m.group(2))
    # capital moves
    m = re.match(r'^(?:王)?(?:東)?(?:徙|遷)(?:都)?(?:于|於)?(.{2,3})$', rest)
    if m and not who and '封' not in rest:
        return dict(typ='state', label=f'{state_en(st)} moves its capital to {place(m.group(1))}', imp=2, subj=st,
                    tgt=None, keys={m.group(1)}, plc=m.group(1))
    return None


def tidy(label):
    """"Qi attacks Jin, and destroys Huangcheng, and besieges Yanghu": Qi attacks Jin, destroys Huangcheng and
    besieges Yanghu; "Qi attacks Lu, and takes Dou": Qi attacks Lu and takes Dou."""
    parts = label.split(', and ')
    if len(parts) == 2 and ', ' not in parts[0].split(': ')[-1]:
        return parts[0] + ' and ' + parts[1]
    if len(parts) > 2:
        return ', '.join(parts[:-1]) + ' and ' + parts[-1]
    return label


# ---------------------------------------------------------------- dedupe against our events
def told_index(data):
    out = collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        a, b = (int(x) for x in f[:-5].split('_'))
        if b < -850 or a > -200:
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if str(e.get('i', '')).startswith('tp1t'):
                continue
            out[e['y']].append(e['l'].lower())
    return out


STOP = {'qin', 'wei', 'han', 'zhao', 'chu', 'yan', 'qi', 'zhou', 'song', 'lu', 'wey', 'jin', 'zheng', 'cai', 'chen',
        'cao', 'wu', 'yue', 'the', 'and', 'of', 'king', 'duke', 'marquis', 'earl', 'lord', 'viscount', 'death',
        'battle', 'begins', 'his', 'reign', 'attacks', 'takes', 'defeats', 'a', 'in', 'at', 'to', 'is', 'by'}


def keys_of(label):
    lab = label.lower()
    keys = []
    m = re.match(r'battle of ([a-z]+)', lab)
    if m:
        keys.append(f'battle of {m.group(1)}')
        keys.append(m.group(1))
    m = re.search(r'((?:duke|king|marquis|earl|viscount|lord) [a-z]+ of [a-z]+)', lab)
    if m:
        keys.append(m.group(1))
    for w in re.findall(r'\b[a-z][a-z\']{4,}\b', lab):
        if w in ('changping', 'maling', 'guiling', 'yique', 'handan', 'jinyang', 'zhengguo', 'mencius',
                 'shang yang', 'huayang', 'epang', 'gonghe'):
            keys.append(w)
    if 'shang yang' in lab:
        keys.append('shang yang')
    return keys


WARLIKE = r'battle|attack|siege|besieg|takes|defeat|captur|war\b|invade|falls upon|conquer'


def already(known, label, y, kind, own=None):
    """The label of one of our events of the year (or the year before or after) that tells the same, or None; own
    holds the labels this tool has kept so far, compared within the year only."""
    lab = label.lower()
    if own and any(l == lab for l in own.get(y, ())):
        return lab
    for yy in (y - 1, y, y + 1):
        for l in known.get(yy, ()):
            if l == lab:
                return l
    keys = keys_of(label)
    if kind == 'ruler':
        m = re.match(r'^(.+?) (begins his reign|returns to the throne|comes to the throne)', lab)
        name = m.group(1) if m else lab
        keys = [name] if (' of ' in name and len(name) > 8) else []
    for k in keys:
        for yy in (y - 1, y, y + 1):
            for l in list(known.get(yy, ())) + (list(own.get(yy, ())) if own and yy == y else []):
                if k not in l:
                    continue
                if kind == 'ruler' and not re.search(r'becomes|begins|accession|throne|succeeds|reign', l):
                    continue
                if kind in ('war', 'battle') and not re.search(WARLIKE, l):
                    continue
                return l
    return None


# ---------------------------------------------------------------- main
def mentioned(text):
    """The states and places a sentence names."""
    out = set()
    for k in NAMES:
        if k in text:
            out.add(k)
    for k in PLACES:
        if k in text:
            out.add(k)
    return out


USED = set()
DEBUG = bool(os.environ.get('SHIJI_DEBUG'))


def candidates(y, cells, cols, en_table, stats):
    """The candidate records of a year of a table, before they are compared."""
    out = []
    for ci, (col, cell) in enumerate(zip(cols, cells)):
        if ci and cell == cells[ci - 1]:
            continue            # a cell spanning columns (Zhou and Qin from 246 BC, all from 220 BC) is read once
        ecol = '秦' if col == '周' and y >= -246 else col
        text = cell_text(cell)
        sents = sentences(cell)
        base = dict(y=y, col=ecol, text=text, personal='', plc=None)
        # first years
        for i, sn in enumerate(sents):
            if '元年' not in sn:
                continue
            if (y, col) in FIRST_YEAR_FIX:
                acc = (FIRST_YEAR_FIX[(y, col)], '', ecol)
            else:
                prev = sents[i - 1] if i and sents[i - 1].endswith('立') else ''
                acc = accession(prev + sn if sn.startswith('元年') else sn, ecol, y)
            if not acc:
                continue
            who, personal, st = acc
            if wrong_reign(st, y):
                stats["first year left out (the Shiji's reigns of Wei, Qi and Song)"] += 1
                continue
            lab = who + (',' if ', ' in who else '') + (' returns to the throne' if '後元年' in sn
                                                        else ' begins his reign')
            imp = 2 if (' King ' in f' {who} ' or 'Emperor' in who or st in ('周', '秦', '楚', '晉', '齊')) else 1
            out.append(dict(base, typ='ruler', label=lab, imp=imp, st=st, personal=personal, prio=1, subj=st,
                            tgt=st, keys=set(), covers=set()))
        if y <= -723:
            for typ, lab, st, imp in EARLY.get((y, col), []):
                out.append(dict(base, typ=typ, label=lab, imp=imp, st=st, prio=2, subj=st, tgt=None, keys=set(),
                                covers=set()))
            continue
        if y < -476:
            for typ, lab, st, imp in EXTRA.get((y, col), []):
                out.append(dict(base, typ=typ, label=lab, imp=imp, st=st, prio=2, subj=st, tgt=None, keys=set(),
                                covers=set()))
            continue
        carry = None
        for sn in sents:
            if any(y == a and col == b and sn.startswith(c) for a, b, c in SKIP):
                stats['sentences left out (told in another column)'] += 1
                continue
            hand = next(((key, v) for key, v in LATER.items()
                         if key[0] == y and key[1] in (col, ecol) and sn.startswith(key[2])), None)
            if hand:
                key, (typ, lab, imp) = hand
                start = key[2]
                USED.add(key)
                plc = LATER_PLACE.get((y, col, start)) or LATER_PLACE.get((y, col)) or LATER_PLACE.get((y, ecol))
                ment = {k for k in mentioned(sn) if k in PLACES}
                st = ecol
                if plc in CAPITALS and plc not in PLACES:
                    st, plc = plc, None
                elif not plc and len(ment) == 1:
                    plc = next(iter(ment))
                out.append(dict(base, typ=typ, label=lab, imp=imp, st=st, plc=plc, prio=2, subj=ecol, tgt=None,
                                keys=ment, covers=LATER_COVERS.get((y, col), set())))
                continue
            if '元年' in sn:
                continue
            r = rule(sn, ecol, y, carry)
            if r:
                st = r['tgt'] if r['typ'] == 'death' else (r.get('subj') or ecol)
                if r['typ'] in ('war', 'battle', 'state') and r.get('tgt') in CAPITALS and r.get('verb') != '救':
                    st = r['tgt']           # a war is put at the capital of the state attacked
                elif r['typ'] in ('war', 'battle', 'state') and r.get('verb') == '救' and r.get('tgt') in CAPITALS:
                    st = r['tgt']
                out.append(dict(base, st=st if st in CAPITALS else ecol, prio=0, covers=set(), **r))
                if r.get('subj'):
                    carry = (r['subj'], r.get('tgt'))
            else:
                stats['sentences left out (no formula of ours)'] += 1
    return out


def score(c):
    """How much a label tells: what was taken or conquered, who was killed or captured, the beheaded, numbers."""
    lab = c['label']
    return sum(1 for p in (r'\b(takes?|conquers?)\b', r'\b(kills?|captures?)\b', r'\bbeheading\b', r'\d',
                           r'\bgeneral\b') if re.search(p, lab))


def merge(a, b):
    """Put into a (kept) what b (the same event in another column) adds: the general who led, the beheaded, a
    second state defeated in the same battle."""
    if not a.get('subj') or a.get('subj') != b.get('subj'):
        return
    st = state_en(a['subj'])
    m = re.match(r'^(.+?) of ' + re.escape(st) + ' ', b['label'])
    if m and not b['label'].startswith('Battle') and a['label'].startswith(st + ' '):
        a['label'] = f'{m.group(1)} of {st}' + a['label'][len(st):]
    m = re.search(r', beheading [\d,]+', b['label'])
    if m and 'beheading' not in a['label']:
        a['label'] += m.group(0)
    if ' and its general ' in b['label'] and 'general' not in a['label'] and b['label'].startswith(st + ' ') \
            and a['label'].startswith(st + ' attacks '):
        m = re.search(r', beheading [\d,]+', a['label'])
        a['label'] = b['label'] + (m.group(0) if m else '')
    if a['typ'] == b['typ'] == 'battle' and a.get('plc') == b.get('plc') and a.get('tgt_en') and b.get('tgt_en') \
            and f' defeats {a["tgt_en"]}' in a['label']:
        ta, tb = re.split(r', | and ', a['tgt_en']), re.split(r', | and ', b['tgt_en'])
        more = [x for x in tb if x not in ta]
        if more:
            a['label'] = a['label'].replace(f' defeats {a["tgt_en"]}', f' defeats {and_list(ta + more)}', 1)
            a['tgt_en'] = and_list(ta + more)


def same_event(a, b):
    """Whether candidate b (of lower rank) tells what a tells."""
    if a['label'].lower() == b['label'].lower():
        return True
    sa, sb = a.get('subjs') or {a.get('subj')}, b.get('subjs') or {b.get('subj')}
    if b['prio'] == 0 and a['prio'] == 2:
        for x, t in a['covers']:
            if (x is None or x in sb) and (t is None or b.get('tgt') == t):
                return True
        if sa & sb and a['keys'] & b['keys']:
            return True
    if b['prio'] == 0 and a['prio'] == 0 and b['typ'] in ('war', 'battle', 'state') \
            and a['typ'] in ('war', 'battle', 'state'):
        if sa & sb - {None} and a['keys'] & b['keys']:
            return True
    if a['typ'] == b['typ'] == 'death' and a.get('tgt') == b.get('tgt') and a['label'] == b['label']:
        return True
    if b['typ'] not in ('ruler', 'death') and b.get('plc') and (b['typ'] == a['typ'] or a['prio'] == 2) \
            and b['typ'] in ('battle', 'treaty') and (b['plc'] == a.get('plc') or b['plc'] in a['keys']):
        return True
    return False


def joint(kept):
    """"Zhao attacks Qi, reaching Sangqiu", "Wei attacks Qi, reaching Sangqiu" and "Han attacks Qi, reaching
    Sangqiu" in three columns: Zhao, Wei and Han attack Qi, reaching Sangqiu."""
    base = {'attacks': 'attack', 'invades': 'invade', 'besieges': 'besiege', 'relieves': 'relieve'}
    base.update({v: v for v in base.values()})
    names = set(NAMES.values())
    out, groups = [], collections.OrderedDict()
    for c in kept:
        m = re.match(r'^(.+?) (attacks?|invades?|besieges?|relieves?) ([^,]+(?:, reaching [^,]+)?)$', c['label']) \
            if c['prio'] == 0 and c['typ'] == 'war' else None
        subs = re.split(r', | and ', m.group(1)) if m else []
        if m and all(x in names for x in subs):
            g = groups.setdefault((base[m.group(2)], m.group(3)), [])
            g.append((c, subs))
        else:
            out.append(c)
    for (verb, body), cs in groups.items():
        c = cs[0][0]
        subs = []
        for _, xs in cs:
            subs += [x for x in xs if x not in subs]
        if len(cs) > 1 and len(subs) > 1:
            c['label'] = f'{and_list(subs)} {verb} {body}'
        out.append(c)
    return out


def main():
    data = 'data'
    if '--data' in sys.argv:
        data = sys.argv[sys.argv.index('--data') + 1]
    known = told_index(data)
    recs, stats, rulers, own = [], collections.Counter(), {}, collections.defaultdict(list)
    for sub, en_table, zh_table, cols, skip in TABLES:
        src = 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(f'{BOOK}/{sub}'.replace(' ', '_'))
        table = rows(page(sub), len(cols), skip)
        log(en_table, len(table), 'rows')
        for y, cells in table:
            cands = candidates(y, cells, cols, en_table, stats)
            cands.sort(key=lambda c: (-c['prio'], -score(c), -len(c['keys']), -len(c['label'])))
            kept = []
            for c in cands:
                c['label'] = c['label'][0].upper() + c['label'][1:]
                twin = next((k for k in kept if same_event(k, c)), None)
                if twin:
                    if twin['prio'] == 0 and c['prio'] == 0:
                        merge(twin, c)
                    stats['the same event in another column'] += 1
                    if DEBUG:
                        log('same as', y, repr(twin['label']), '<-', repr(c['label']))
                    continue
                if c['typ'] == 'ruler' and any(rulers.get((yy, c['label'].lower())) for yy in (y - 1, y + 1)):
                    stats['the same event in another column'] += 1
                    continue
                c['y'], c['note'] = MOVE.get((y, c['col']), (y, ''))
                told = already(known, c['label'], c['y'], c['typ'], own)
                if told:
                    stats['already told'] += 1
                    if DEBUG:
                        log('told', y, repr(told), '<-', repr(c['label']))
                    continue
                kept.append(c)
                if c['typ'] == 'ruler':
                    rulers[(y, c['label'].lower())] = True
            kept = joint(kept)
            for c in kept:
                c['label'] = tidy(c['label'])
                own[c['y']].append(c['label'].lower())
                d = (f'Recorded in the Shiji, {en_table} ({zh_table}), {-y} BC, in the column of '
                     f'{state_en(c["col"])}: {c["text"]}.')
                if c['personal']:
                    d += f' Personal name: {c["personal"]}.'
                if c['note']:
                    d += ' ' + c['note']
                rec = {'i': f'tp1t{-y}x{len(recs)}', 'l': c['label'], 'y': c['y'], 't': c['typ'], 's': c['imp'],
                       'src': src, 'srcn': f'Shiji, {en_table}', 'ds': 'public domain', 'd': d}
                plc = c.get('plc')
                if plc and plc in PLACES and AMBIGUOUS.get(plc, y) == y:
                    nm, lo, la = PLACES[plc]
                    rec.update({'lo': lo, 'la': la, 'loc': nm})
                else:
                    st = c['st'] if c['st'] in CAPITALS else c['col']
                    cap = capital(st, y)
                    if cap:
                        rec.update({'lo': cap[2], 'la': cap[3], 'loc': f'{state_en(st)} ({cap[1]})'})
                rec['ap'] = 1
                rec['mc'] = 'CN'
                recs.append(rec)
                stats[c['typ']] += 1
    with open(os.path.join(TOOLS, 'curated', 'added', 'shiji_tables.json'), 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'source': 'Shiji, the year tables (卷十四, 卷十五), the text of Wikisource (public domain), '
                                       f'https://zh.wikisource.org/wiki/{urllib.parse.quote(BOOK.replace(" ", "_"))}, '
                                       'as tools/shiji_tables.py reads it',
                             'events': recs}, ensure_ascii=False, indent=1) + '\n')
    log(f'shiji_tables.json: {len(recs)} records; ' + ', '.join(f'{k}: {v}' for k, v in sorted(stats.items())))
    for key in sorted(set(LATER) - USED):
        log('hand translation not used:', key)


if __name__ == '__main__':
    main()
