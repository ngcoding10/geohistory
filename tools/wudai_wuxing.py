#!/usr/bin/env python3
"""Disasters of 910 to 958 in China from the treatise of the Five Elements (五行志) of the Old History of the Five
Dynasties (舊五代史, 卷一百四十一, by Xue Juzheng and others, 974), placed at the prefectures (州, 府), counties,
rivers and regions it names.  The text is the punctuated one of Wikisource (維基文庫點校本, public domain), which
Wikisource marks as half proofread.

What it reads.  The treatise is short (about 3,500 characters): a preface and six sections (floods, winds and rains;
earthquakes; insects, fish, birds and beasts; locusts; fires; plants, stones and ice), each a chronology by dynasty
and era.  Its disasters are few enough to be read by hand: RECORDS gives each one's date, its kinds, the places it
names and the words of the text it quotes, and the tool stops if a quote is not in the text as Wikisource gives it
(after FIX).  What is left out, and why, is listed under LEFT.  FIX corrects two errors of the text: 三年四月，棣州
is 二年 (the annals, 卷四十二, put the flood of 鄆州 that it goes on to tell, 十一月壬子, in 長興二年, and the treatise
then tells of 三年七月), and 伊、洛、、澗 lost the 瀍 of Luoyang's four rivers (伊、洛、瀍、澗; the annals, 卷七十八,
lost it too).

Places.  The seats are set by hand (PLACES): the prefectures' from tools/songshi_wuxing.py where they had not moved,
the others from today's units of the old seats on Wikidata (Jinyang, the walled Taiyuan of the time, at its ruins;
Huizhou at Shanfu, as the gazetteer of this history, 卷一百五十, says: 單州本單父縣，梁為輝州).  A region (山東,
河南, 關西) is put at its middle.  The places of one disaster more than 150 km (400 km for an earthquake) from the
first make a record of their own, as in tools/songshu_wuxing.py, which names the others; a record is dropped when
our events already tell a disaster of its kind in its year within 150 km (300 km for an earthquake).

Output: tools/curated/added/wudai_wuxing.json, ids tp1pw{year}x{n}.  Usage:
    python3 tools/wudai_wuxing.py --data data [--out FILE]
"""
import collections
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fetch  # noqa: E402
import songshi_wuxing as S  # noqa: E402  (the text helpers, the kinds' nouns)
import songshu_wuxing as Z  # noqa: E402  (the cleaning of a Wikisource page)

TOOLS = os.path.dirname(os.path.abspath(__file__))
BOOK = '舊五代史 (維基文庫點校本)'
VOL = '141'
IDS = 'tp1pw'
log = S.log


def title():
    return f'{BOOK}/卷{VOL}'


def page():
    url = 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title().replace(' ', '_')) + '?action=raw'
    raw = fetch(url, cache_key='wudai|' + title(), ext='.txt', min_gap=12.0)
    return raw.decode('utf-8') if isinstance(raw, bytes) else raw


def link():
    return 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title())


FIX = [('三年四月，棣州', '二年四月，棣州'), ('伊、洛、、澗', '伊、洛、瀍、澗')]


def text():
    t = Z.clean(page())
    for a, b in FIX:
        if t.count(a) != 1:
            raise SystemExit(f'FIX: {a} is not in the text once')
        t = t.replace(a, b)
    return t


# ---------------------------------------------------------------- dates
# era: (its first year, its name, the dynasty)
ERAS = {'開平': (907, 'Kaiping', 'the Later Liang'), '同光': (923, 'Tongguang', 'the Later Tang'),
        '天成': (926, 'Tiancheng', 'the Later Tang'), '長興': (930, 'Changxing', 'the Later Tang'),
        '天福': (936, 'Tianfu', 'the Later Jin'), '乾祐': (948, 'Qianyou', 'the Later Han'),
        '開運': (944, 'Kaiyun', 'the Later Jin'), '廣順': (951, 'Guangshun', 'the Later Zhou'),
        '顯德': (954, 'Xiande', 'the Later Zhou')}


def when_en(era, n, month):
    first, name, dyn = ERAS[era]
    s = f'the {S.ordinal(n)} year of {name} of {dyn} ({first + n - 1})'
    if isinstance(month, tuple):
        ms = [S.month_en(m).replace(' month', '') for m in month]
        return s + ', ' + S.join_en(ms[:1] + [m.replace('the ', '') for m in ms[1:]]) + ' months'
    return s + (', ' + S.month_en(month) if month else '')


# ---------------------------------------------------------------- places
# name: (English, lon, lat, note).  The prefectures' seats as tools/songshi_wuxing.py has them, unless they moved.
SEAT = " The map puts it at the prefecture's seat."
PLACES = {
    '宋州': ('Songzhou (Shangqiu)', 115.65, 34.43, SEAT),
    '輝州': ('Huizhou (Shan county)', 116.08, 34.79,
           " Huizhou (輝州) was the Liang's name for Shanfu (單父, Shan county), as the gazetteer of this history "
           "says."),
    '亳州': ('Bozhou (Anhui)', 115.77, 33.86, SEAT),
    '梁': ('Daliang (Kaifeng)', 114.34, 34.80, " 梁 is read here as Daliang (大梁), the Liang's capital (Kaifeng)."),
    '汴州': ('Bianzhou (Kaifeng)', 114.34, 34.80, SEAT),
    '雍丘': ('Yongqiu county (Qi county)', 114.77, 34.55, " The map puts it at the county's seat."),
    '曹州': ('Caozhou (Dingtao)', 115.59, 35.14, SEAT),
    '鄆州': ('Yunzhou (Dongping)', 116.30, 35.91, SEAT),
    '洛陽': ('Luoyang', 112.42, 34.66, ''),
    '鞏縣': ('Gong county (Gongyi)', 112.99, 34.75, " The map puts it at the county's seat."),
    '鄴都': ('Yedu (Weizhou, Daming)', 115.14, 36.28, ' Yedu (鄴都) was the Later Tang\'s name for Weizhou.'),
    '鄜州': ('Fuzhou (Fu county)', 109.37, 35.99, SEAT),
    '棣州': ('Dizhou (Huimin)', 117.50, 37.48, SEAT),
    '申州': ('Shenzhou (Xinyang)', 114.07, 32.13, SEAT),
    '襄州': ('Xiangzhou (Xiangyang)', 112.15, 32.06, SEAT),
    '均州': ('Junzhou (Danjiangkou)', 111.51, 32.54, ''),
    '潁州': ('Yingzhou (Fuyang)', 115.80, 32.90, SEAT),
    '秦州': ('Qinzhou (Tianshui)', 105.73, 34.58, SEAT),
    '夔州': ('Kuizhou (Fengjie)', 109.46, 31.02, SEAT),
    '博平': ('Boping', 116.11, 36.59, " The map puts it at Boping's old seat (Boping, Chiping)."),
    '甘陵': ('Ganling (Beizhou, Qinghe)', 115.67, 37.07, ' Ganling (甘陵) is the old name of Beizhou, at Qinghe.'),
    '滑州': ('Huazhou (Hua county)', 114.52, 35.58, SEAT),
    '濮州': ('Puzhou (Juancheng)', 115.50, 35.57, ''),
    '澶州': ('Chanzhou (Puyang)', 115.03, 35.76, ''),
    '兗州': ('Yanzhou', 116.83, 35.55, ''),
    '原武': ('Yuanwu county', 113.78, 35.00, " The map puts it at the county's old seat (Yuanwu, Yuanyang)."),
    '滎澤': ('Xingze county', 113.53, 34.88, ''),
    '京師': ('the capital, Kaifeng', 114.34, 34.80, ''),
    '鎮州': ('Zhenzhou (Zhengding)', 114.56, 38.15, SEAT),
    '魏州': ('Weizhou (Daming)', 115.14, 36.28, SEAT),
    '博州': ('Bozhou (Liaocheng)', 115.98, 36.45, ''),
    '徐州': ('Xuzhou', 117.19, 34.26, ''),
    '宿州': ('Suzhou (Anhui)', 116.97, 33.63, ''),
    '鄭州': ('Zhengzhou', 113.66, 34.75, SEAT),
    '太原': ('Taiyuan (Jinyang)', 112.471, 37.743,
           " Taiyuan was then the walled city of Jinyang: the map puts it at its ruins, south-west of today's city."),
    '幽州': ('Youzhou (Beijing)', 116.35, 39.88,
           " The map puts it at the prefecture's seat. Youzhou and Yingzhou were the Khitan Liao's by then."),
    '定州': ('Dingzhou', 114.98, 38.52, ''),
    '滄州': ('Cangzhou', 116.84, 38.30, ''),
    '營州': ('Yingzhou (Changli)', 119.16, 39.71, ''),
    '深州': ('Shenzhou (Hebei)', 115.55, 38.00, ''),
    '貝州': ('Beizhou (Qinghe)', 115.67, 37.07, ''),
    '邢州': ('Xingzhou (Xingtai)', 114.47, 37.07, ''),
    '洺州': ('Mingzhou (Yongnian)', 114.49, 36.78, ''),
    '青州': ('Qingzhou', 118.48, 36.70, SEAT),
    '齊州': ('Qizhou (Jinan)', 116.98, 36.67, ''),
    '沂州': ('Yizhou (Linyi)', 118.35, 35.10, SEAT),
    '密州': ('Mizhou (Zhucheng)', 119.42, 36.00, ''),
    '汝州': ('Ruzhou', 112.84, 34.17, SEAT),
    '黎陽': ('Liyang (Xun county)', 114.54, 35.67, " The map puts it at the county's seat."),
    '杭州': ('Hangzhou', 120.17, 30.25, ''),
    '雍州': ("Yongzhou (Chang'an, Xi'an)", 108.94, 34.26, ''),
    '華州': ('Huazhou (Weinan)', 109.70, 34.45, ''),
    '山東': ('Shandong', 116.3, 36.8,
           ' Shandong (山東) is the land east of the mountains: the map puts it at the middle of the plain.'),
    '河南': ('Henan', 114.5, 34.4,
           ' Henan (河南) is the land south of the Yellow River: the map puts it at its middle.'),
    '關西': ('Guanxi', 108.9, 34.4,
           " Guanxi (關西) is the land west of the passes, about Chang'an: the map puts it at its middle."),
}

# ---------------------------------------------------------------- the records
# (era, its year, month, kinds, places, quotes, label, note): a label of None is made from the kinds and the places
R = collections.namedtuple('R', 'era n month kinds places quotes label note')
RECORDS = [
    R('開平', 4, '十月', ('floods',), ('宋州', '輝州', '亳州', '梁'), ('梁、宋、輝、亳水，詔令本州開倉賑貸',),
      None, None),
    R('同光', 2, '七月', ('a storm',), ('雍丘',), ('汴州雍丘縣大雨風，拔樹傷稼',), None, None),
    R('同光', 2, '七月', ('floods',), ('曹州',), ('曹州大水，平地三尺',), None, None),
    R('同光', 2, '八月', ('floods',), ('鄆州',), ('八月，江南大雨溢漫，河水溢漫流入鄆州界',),
      'Floods in Yunzhou (Dongping)', None),
    R('同光', 3, '七月', ('floods',), ('洛陽', '鞏縣'),
      ('七月，洛水泛漲，壞天津橋，漂近河廬舍，艤舟為渡，覆沒者日有之', '鞏縣河堤破，壞廒倉'),
      'The Luo flooded at Luoyang and broke the Tianjin bridge', ' Luoyang was the capital of the Later Tang.'),
    R('同光', 3, '七月', ('floods',), ('鄴都',), ('鄴都奏，御河漲於石灰窯口，開故河道以分水勢',),
      'The Yu canal rose at Yedu (Daming)', None),
    R('長興', 1, '夏', ('floods',), ('鄜州',), ('鄜州上言，大水入城，居人溺死',), None, None),
    R('長興', 2, '四月', ('floods',), ('棣州',), ('二年四月，棣州上言，水壞其城',), None,
      ' The text has 三年 (the third year): the annals put the flood of Yunzhou that it tells next, in the eleventh '
      'month, in the second.'),
    R('長興', 2, ('四月', '十一月'), ('floods',), ('鄆州',),
      ('是月己巳，鄆州上言，黃河水溢岸，闊三十里，東流', '十一月壬子，鄆州上言，黃河暴漲，漂溺四千餘戶'),
      'The Yellow River flooded at Yunzhou (Dongping)', None),
    R('長興', 2, '五月', ('floods',), ('申州',), ('五月丁亥，申州奏大水，平地深七尺',), None, None),
    R('長興', 2, '五月', ('floods',), ('襄州', '均州'),
      ('是月戊申，襄州上言，漢水溢入城，壞民廬舍，又壞均州郛郭，水深三丈，居民登山避水',),
      'The Han flooded Xiangzhou (Xiangyang) and Junzhou', None),
    R('長興', 2, '五月', ('floods',), ('洛陽',), ('是月甲子，洛水溢，壞民廬舍',),
      'The Luo flooded at Luoyang', ' Luoyang was the capital of the Later Tang.'),
    R('長興', 3, '七月', ('floods',), ('宋州', '亳州', '潁州'), ('三年七月，諸州大水，宋、亳、潁尤甚',), None,
      ' The chief ministers told of famine prices in Songzhou, where the floods were worst.'),
    R('長興', 3, '七月', ('floods',), ('秦州',), ('是月，秦州大水，溺死窯谷內居民三十六人',), None, None),
    R('長興', 3, '七月', ('landslides', 'floods'), ('夔州',), ('夔州赤甲山崩，大水漂溺居人',),
      'A landslide on Mount Chijia and floods in Kuizhou (Fengjie)', None),
    R('天福', 4, '七月', ('floods',), ('洛陽',), ('四年七月，西京大水，伊、洛、瀍、澗皆溢，壞天津橋',),
      'The rivers of Luoyang flooded and broke the Tianjin bridge',
      " Luoyang was the Later Jin's Western Capital. The text has 伊、洛、、澗: the 瀍 is lost."),
    R('天福', 4, '八月', ('floods',), ('博平', '甘陵'), ('八月，河決博平，甘陵大水',),
      'The Yellow River broke its bank at Boping', None),
    R('天福', 6, '九月', ('floods',), ('滑州', '濮州', '澶州', '鄆州', '兗州'),
      ('六年九月，河決於滑州，一概東流。居民登丘冢，為水所隔', '兗州、濮州界皆為水所漂溺',
       '兗州又奏，河水東流，闊七十里'),
      'The Yellow River broke its bank at Huazhou (Hua county)',
      ' The breach was closed in the third month of the next year.'),
    R('開運', 1, '六月', ('floods',), ('原武', '滎澤'), ('開運元年六月，黃河、洛河泛溢堤堰，鄭州原武、滎澤縣界河決',),
      'The Yellow River broke its bank at Yuanwu and Xingze', None),
    R('廣順', 2, '七月', ('a storm', 'floods'), ('京師',),
      ('周廣順二年七月，暴風雨，京師水深二尺，壞墻屋不可勝計。諸州皆奏大雨，所在河渠泛溢害稼',), None, None),
    R('廣順', 3, '六月', ('floods',), ('襄州',), ('襄州漢江漲溢入城，城內水深一丈五尺，倉庫漂盡，居人溺者甚眾',),
      'The Han flooded Xiangzhou (Xiangyang)', None),
    # earthquakes
    R('同光', 2, '十一月', ('earthquake',), ('鎮州',), ('唐同光二年十一月，鎮州地震',), None, None),
    R('同光', 3, '十一月', ('earthquake',), ('魏州', '博州', '徐州', '宿州'), ('三年十一月二十五日夜，魏、博、徐、宿地大震',),
      None, None),
    R('天成', 3, '七月', ('earthquake',), ('鄭州',), ('天成三年七月，鄭州地震',), None, None),
    R('長興', 2, '六月', ('earthquake',), ('太原',), ('長興二年六月，太原地震，自二十五日子時至二十七日申時，二十餘度',),
      'Earthquakes at Taiyuan (Jinyang), more than twenty in three days',
      ' A remonstrance official asked the emperor to send an envoy to console the people.'),
    R('長興', 2, '十一月', ('earthquake',), ('洛陽',), ('十一月，雄武軍士上言，洛陽地震',), 'Earthquake at Luoyang',
      ' Luoyang was the capital of the Later Tang.'),
    R('長興', 3, '八月', ('earthquake',), ('秦州',), ('三年八月，秦州地震',), None, None),
    R('乾祐', 2, '四月', ('earthquake',), ('幽州', '定州', '滄州', '營州', '深州', '貝州'),
      ('漢乾祐二年四月丁丑，幽、定、滄、營、深、貝等州地震，幽、定尤甚',), None, None),
    R('廣順', 3, '十月', ('earthquake',), ('魏州', '邢州', '洺州'), ('周廣順三年十月，魏、邢、洺等州地震數日，凡十餘度，魏州尤甚',),
      None, None),
    # locusts
    R('同光', 3, '九月', ('locusts',), ('鎮州',), ('唐同光三年九月，鎮州奏，飛蝗害稼',), None, None),
    R('天福', 7, '四月', ('locusts',), ('山東', '河南', '關西'), ('晉天福七年四月，山東、河南、關西諸郡蝗害稼',),
      None, None),
    R('天福', 8, '四月', ('locusts', 'drought', 'famine'), ('雍州', '華州'),
      ('至八年四月，天下諸州飛蝗害田，食草木葉皆盡', '華州節度使楊彥詢、雍州節度使趙瑩命百姓捕蝗一斗，以祿粟一斗償之',
       '時蝗旱相繼，人民流移，饑者盈路，關西餓殍尤甚，死者十七八'),
      None, " The locusts were in every prefecture of the realm: the map puts them at Yongzhou and Huazhou, whose "
            "governors paid the people grain for the locusts they caught, west of the passes (關西), where the famine "
            "was worst."),
    R('乾祐', 1, '七月', ('locusts',), ('青州', '鄆州', '兗州', '齊州', '濮州', '沂州', '密州', '邢州', '曹州'),
      ('漢乾祐元年七月，青、鄆、兗、齊、濮、沂、密、邢、曹皆言蝝生',), None, ' 蝝 are young locusts, not yet winged.'),
    # fires
    R('天成', 4, '十一月', ('fire',), ('汝州',), ('唐天成四年十一月，汝州火，燒羽林軍營五百餘間',),
      'A fire burned the Yulin army camp in Ruzhou', None),
    R('長興', 2, '四月', ('fire',), ('汴州',), ('長興二年四月辛丑，汴州封禪寺門扉上然火起，延燒近舍',),
      'A fire at the Fengchan temple in Bianzhou (Kaifeng)', None),
    R('長興', 2, '四月', ('fire',), ('黎陽',), ('是月，衛州奏，黎陽大火',), None, None),
    R('天福', 3, '十一月', ('fire',), ('襄州',), ('晉天福三年十一月，襄州奏，火燒居民千餘家',), None, None),
    R('顯德', 5, '四月', ('fire',), ('杭州',), ('周顯德五年四月，吳越王錢俶奏，十日夜，杭州火，焚燒府署殆盡',),
      'A fire burned the offices of Hangzhou', ' Hangzhou was the capital of Wuyue.'),
]
# left out, for the notes (README): no place, no harm, an omen, or the locusts went without harm
LEFT = ['910 the wind of the eleventh month', '924 the floods of the realm', '925 the rains of four months',
        '926 the decree on the floods about the capital', '931 the lightning on the temple of Confucius in Bianzhou',
        '934 the rains', '936 the wells of Taiyuan', '946 the flood told with the reeds of Taiyuan',
        '953 the epidemic told with the crows of Hebei', '907 the young locusts that birds ate',
        '948 the locusts of Kaifeng that mynas ate', '949 the locusts that turned to butterflies or died in a night',
        '932 the lights in the camp of Huaizhou that burned nothing', 'the omens']


# ---------------------------------------------------------------- output
def load_known(data):
    """{year: [(label, lon, lat)]} of our disasters in East Asia, 880 to 990 (but this tool's)."""
    known = collections.defaultdict(list)
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < 880 or int(m.group(1)) > 990:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []):
            if str(e.get('i', '')).startswith(IDS):
                continue
            y, lo, la = e.get('y'), e.get('lo'), e.get('la')
            if y is None or lo is None or la is None or not 880 <= y <= 990:
                continue
            if 85 <= lo <= 135 and 15 <= la <= 52 and e.get('t') in ('disaster', 'epidemic'):
                known[y].append((e.get('l', ''), lo, la))
    return known


def known_as(kind, y, site, known):
    most = 300 if kind == 'earthquake' else 150
    for label, lo, la in known.get(y, ()):
        if re.search(S.EN_WORDS[kind], label, re.I) and S.km((site['lon'], site['lat']), (lo, la)) <= most:
            return label
    return None


def noun_of(kinds):
    nouns = [S.NOUN[k] for k in kinds]
    if len(nouns) == 1:
        return nouns[0]
    return ', '.join([nouns[0]] + [n.lower() for n in nouns[1:-1]]) + ' and ' + nouns[-1].lower()


def short_en(s):
    return re.sub(r' \([^()]*\)$', '', s['en'])


def names_of(c, most=4):
    if len(c) == 1:
        return c[0]['en']
    names = [short_en(s) for s in c]
    if len(names) > most:
        return ', '.join(names[:3]) + f', and {len(names) - 3} more'
    return S.join_en(names)


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else os.path.join(TOOLS, '..', 'data')
    out_path = args[args.index('--out') + 1] if '--out' in args else os.path.join(TOOLS, 'curated', 'added',
                                                                                 'wudai_wuxing.json')
    S.load_trad()
    t = text()
    known = load_known(data)
    events, dropped = [], []
    by = collections.Counter()
    for r in sorted(RECORDS, key=lambda r: ERAS[r.era][0] + r.n - 1):
        for q in r.quotes:
            if t.count(q) != 1:
                raise SystemExit(f'not in the text once: {q}')
        y = ERAS[r.era][0] + r.n - 1
        sites = [dict(zip(('zh', 'en', 'lon', 'lat', 'note'), (k,) + PLACES[k])) for k in r.places]
        cs = S.clusters(sites, 400 if r.kinds[0] == 'earthquake' else 150)
        for j, c in enumerate(cs):
            hit = known_as(r.kinds[0], y, c[0], known)
            if hit:
                dropped.append((y, r.kinds[0], c[0]['en'], hit))
                continue
            label = r.label if r.label and j == 0 else f'{noun_of(r.kinds)} in {names_of(c)}'
            d = (f'Recorded in the Old History of the Five Dynasties (舊五代史), the treatise of the Five Elements '
                 f'(五行志): {when_en(r.era, r.n, r.month)}: ' + ' … '.join(S.quote_of(q) for q in r.quotes) + '.')
            d += c[0]['note'] + ''.join(dict.fromkeys(                  # where it is put, then what the others are
                s['note'] for s in c[1:] if s['note'] and s['note'] != c[0]['note']
                and not s['note'].startswith(' The map puts it')))
            if len(c) > 1:
                d += ' The places named here: ' + S.join_en([s['en'] for s in c]) + '.'
            others = [s['en'] for k, cc in enumerate(cs) if k != j for s in cc]
            if others:
                d += ' It names ' + S.join_en(others) + ' too.'
            d += r.note or ''
            n = len(events) + 1
            events.append({'i': f'{IDS}{y}x{n}', 'l': label, 'y': y, 't': 'disaster', 's': 1, 'src': link(),
                           'srcn': f'Old History of the Five Dynasties, treatise of the Five Elements (vol. {VOL})',
                           'ds': 'public domain', 'd': d, 'lo': round(c[0]['lon'], 3), 'la': round(c[0]['lat'], 3),
                           'ap': 1, 'mc': 'CN'})
            by[r.kinds[0]] += 1
    for d in dropped:
        log('known:', *d)
    log(f'{len(RECORDS)} disasters; {len(events)} records written; {len(dropped)} already in our events')
    log(' '.join(f'{k}:{v}' for k, v in by.most_common()))
    obj = {'source': ('the Old History of the Five Dynasties (舊五代史), the treatise of the Five Elements (五行志), '
                      'the punctuated text of Wikisource (public domain), ' + link() + ', as tools/wudai_wuxing.py '
                      'reads it'),
           'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    log('wrote', out_path)


if __name__ == '__main__':
    main()
