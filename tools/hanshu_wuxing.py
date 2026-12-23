#!/usr/bin/env python3
"""Disasters of 206 BC to AD 23 in China from the treatise of the Five Elements (五行志, 卷二十七) of the Book of Han
(漢書, by Ban Gu), placed by the commanderies and counties of its treatise of geography (地理志, 卷二十八).  The text
is the punctuated one of Wikisource (維基文庫點校本, public domain): one page for the five parts of the treatise
(上, 中之上, 中之下, 下之上, 下之下) and one for the treatise of geography, which Wikisource gives shortened, each
commandery and kingdom with its census and its counties (縣十二：長安，新豐…).

What it reads.  The treatise tells, part by part, of fires (火), floods (水), long rains (貌之不恭), droughts (言之不從),
the cold, hail and locusts (聽之不聰) and winds, earthquakes and landslides (思心之不睿); each part tells first of the
Spring and Autumn Annals (隱公…哀公: we have those from tools/chunqiu.py, and they are left out) and then of the Han.
A sentence is read as a disaster of the kinds of its part (KINDS) as tools/houhanshu_wuxing.py reads the Book of the
Later Han's: the words of its kind and, for the cold, rains, storms and fires, the harm it did; undated sentences of
comment (劉向以為…, 京房易傳曰…, 先是…, 是時…) are not records, and a dated sentence is cut where it turns to comment.

Dates: the Han's first emperors counted the years of their reigns (高后三年; 文帝後三年, the later count of Emperor
Wen; 景帝中六年), and from Emperor Wu (140 BC) they named eras (ERAS: 建元 to 元始, then 居攝, 初始 and Wang Mang's).
Until the calendar of 太初 (104 BC) the Han year began with the tenth month: a date of its tenth or eleventh month,
or of its winter, fell in the year before by our count (惠帝四年十月 is in 192 BC), which the record says.  Years
before Christ are negative.  The capital is Chang'an (Yueyang in 205-201 BC).

Places: the commanderies and kingdoms of the treatise of geography, at the first county it lists, as a rule the seat
(SEATS, set by hand: the same as tools/houhanshu_wuxing.py's where the Later Han kept the seat); a county named after
its commandery at today's county of the name within 160 km, or else at the seat, which the record says; the towns
the treatise names alone (壽春, 薊, 彭城, 藍田: the capitals of the kingdoms of Huainan, Yan and Chu, 淮南王都壽春);
the lands of the kingdoms of Qi and Chu (齊楚地) at their capitals; the Min mountains (岷山, at Mao county); the
kingdom of Wu of 175 BC (吳暴風雨) at its capital, Guangling, by hand (HAND); the capital, the Wei valley (三輔) and
the land east of the passes (關東) at their middles.  A sentence that counts commanderies (郡國十九, 十餘郡) is put at
the capital and says so, or tells the count beside the places it names; one of the realm (天下) is put at the
capital as the realm's; one that names no place is left out, but an earthquake, put at the capital as felt there.
An undated record quotes the sentence before it that dates it (文帝後三年秋，大雨…。藍田山水出…), unless that one
made a record of its own.  Records are clustered, folded and checked against our events as in
tools/houhanshu_wuxing.py.

Output: tools/curated/added/hanshu_wuxing.json, ids tp1i{year}x{n} (tp1im… for years before Christ).  Usage:
    python3 tools/hanshu_wuxing.py --data data [--out FILE]
"""
import collections
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fetch  # noqa: E402
import songshi_wuxing as S  # noqa: E402  (the text helpers, the kinds' words, today's units)

TOOLS = os.path.dirname(os.path.abspath(__file__))
BOOK = '漢書 (維基文庫點校本)'
FIVE = '卷027'
GEO = '卷028'
log = S.log
CJK = r'[\u4e00-\u9fff]'
NUMS = S.NUMS
COUNT = '[一二三四五六七八九十百]'


def title_of(vol):
    return f'{BOOK}/{vol}'


def page(vol):
    url = 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title_of(vol).replace(' ', '_')) + '?action=raw'
    raw = fetch(url, cache_key='early|' + title_of(vol), ext='.txt', min_gap=12.0)
    return raw.decode('utf-8') if isinstance(raw, bytes) else raw


def link(vol):
    return 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title_of(vol))


# ---------------------------------------------------------------- dates
# the emperors who counted the years of their reigns: the first year of each count (後: the later count, 中: the
# middle one) and the years it ran
REGNAL = {'gao': {'': (-206, 12)}, 'hui': {'': (-194, 7)}, 'lu': {'': (-187, 8)},
          'wen': {'': (-179, 16), '後': (-163, 7)}, 'jing': {'': (-156, 7), '中': (-149, 6), '後': (-143, 3)}}
REGNAL_EN = {'gao': 'Emperor Gao', 'hui': 'Emperor Hui', 'lu': 'Empress Lü', 'wen': 'Emperor Wen',
             'jing': 'Emperor Jing'}
RULERS = {'高帝': 'gao', '高祖': 'gao', '高皇帝': 'gao', '惠帝': 'hui', '孝惠': 'hui', '高后': 'lu', '呂后': 'lu',
          '高皇后': 'lu', '呂太后': 'lu', '文帝': 'wen', '孝文': 'wen', '景帝': 'jing', '孝景': 'jing', '武帝': 'wu',
          '孝武': 'wu', '昭帝': 'zhao', '孝昭': 'zhao', '宣帝': 'xuan', '孝宣': 'xuan', '元帝': 'yuan', '孝元': 'yuan',
          '成帝': 'cheng', '孝成': 'cheng', '哀帝': 'ai', '孝哀': 'ai', '平帝': 'ping', '孝平': 'ping', '王莽': 'mang'}
ERAS = [('建元', -140, -135, 'wu'), ('元光', -134, -129, 'wu'), ('元朔', -128, -123, 'wu'), ('元狩', -122, -117, 'wu'),
        ('元鼎', -116, -111, 'wu'), ('元封', -110, -105, 'wu'), ('太初', -104, -101, 'wu'), ('天漢', -100, -97, 'wu'),
        ('太始', -96, -93, 'wu'), ('征和', -92, -89, 'wu'), ('後元', -88, -87, 'wu'), ('始元', -86, -80, 'zhao'),
        ('元鳳', -80, -75, 'zhao'), ('元平', -74, -74, 'zhao'), ('本始', -73, -70, 'xuan'), ('地節', -69, -66, 'xuan'),
        ('元康', -65, -61, 'xuan'), ('神爵', -61, -58, 'xuan'), ('五鳳', -57, -54, 'xuan'), ('甘露', -53, -50, 'xuan'),
        ('黃龍', -49, -49, 'xuan'), ('初元', -48, -44, 'yuan'), ('永光', -43, -39, 'yuan'), ('建昭', -38, -34, 'yuan'),
        ('竟寧', -33, -33, 'yuan'), ('建始', -32, -29, 'cheng'), ('河平', -28, -25, 'cheng'),
        ('陽朔', -24, -21, 'cheng'), ('鴻嘉', -20, -17, 'cheng'), ('永始', -16, -13, 'cheng'),
        ('元延', -12, -9, 'cheng'), ('綏和', -8, -7, 'cheng'), ('建平', -6, -3, 'ai'), ('元壽', -2, -1, 'ai'),
        ('元始', 1, 5, 'ping'), ('居攝', 6, 8, 'ying'), ('初始', 8, 8, 'ying'), ('始建國', 9, 13, 'mang'),
        ('天鳳', 14, 19, 'mang'), ('地皇', 20, 23, 'mang')]
ERA_EN = {'建元': 'Jianyuan', '元光': 'Yuanguang', '元朔': 'Yuanshuo', '元狩': 'Yuanshou', '元鼎': 'Yuanding',
          '元封': 'Yuanfeng', '太初': 'Taichu', '天漢': 'Tianhan', '太始': 'Taishi', '征和': 'Zhenghe',
          '後元': 'Houyuan', '始元': 'Shiyuan', '元鳳': 'Yuanfeng', '元平': 'Yuanping', '本始': 'Benshi',
          '地節': 'Dijie', '元康': 'Yuankang', '神爵': 'Shenjue', '五鳳': 'Wufeng', '甘露': 'Ganlu', '黃龍': 'Huanglong',
          '初元': 'Chuyuan', '永光': 'Yongguang', '建昭': 'Jianzhao', '竟寧': 'Jingning', '建始': 'Jianshi',
          '河平': 'Heping', '陽朔': 'Yangshuo', '鴻嘉': 'Hongjia', '永始': 'Yongshi', '元延': 'Yuanyan',
          '綏和': 'Suihe', '建平': 'Jianping', '元壽': 'Yuanshou', '元始': 'Yuanshi', '居攝': 'Jushe',
          '初始': 'Chushi', '始建國': 'Shijianguo', '天鳳': 'Tianfeng', '地皇': 'Dihuang'}
BY_NAME = {z: (z, a, b, r) for z, a, b, r in ERAS}
ERA_RE = '|'.join(sorted(BY_NAME, key=len, reverse=True))
RULER_RE = '|'.join(sorted(RULERS, key=len, reverse=True))
TAICHU = -104           # the calendar of 太初: before it (and in its first year) the year began with the tenth month
# the sentences of the Spring and Autumn Annals and of the states before the Han: no Han year
BEFORE_HAN = re.compile(r'^(?:(?:隱|桓|嚴|莊|閔|僖|釐|文|宣|成|襄|昭|定|哀)公|史記|左氏|春秋|秦|周|魯|晉|宋|衛|鄭|陳|蔡|曹|'
                        r'(?:齊|楚|吳|越|燕|趙|魏|韓)' + '[\u4e00-\u9fff]{1,2}' + r'(?:公|王)[元一二三四五六七八九十]+年)')


def bc(y):
    return f'{-y} BC' if y < 0 else f'AD {y}'


def capital_at(year):
    if -205 <= year <= -201:
        return ("the capital, Yueyang (Xi'an)", 109.20, 34.70)
    return ("the capital, Chang'an (Xi'an)", 108.88, 34.30)


# ---------------------------------------------------------------- text
FIX = []


def clean(raw):
    raw = re.sub(r'<ref[^>/]*/>', '', raw)
    raw = re.sub(r'<ref[^>]*>.*?</ref>', '', raw, flags=re.S)
    raw = re.sub(r'\{\{YL\|([^}|]+)(?:\|[^}]*)?\}\}', r'\1', raw)
    raw = re.sub(r'\{\{-\|([^}]*)\}\}', r'\1', raw)
    raw = raw.replace('-{', '').replace('}-', '').replace("'''", '')
    raw = re.sub(r'\[\[(?:[^]|]*\|)?([^]]*)\]\]', r'\1', raw)
    prev = None
    while prev != raw:
        prev = raw
        raw = re.sub(r'\{\{[^{}]*\}\}', '', raw)
    raw = re.sub(r'<[^>]+>', '', raw)
    raw = ''.join(S.TRAD.get(ch, ch) for ch in raw)
    raw = S.norm(raw)
    for a, b in FIX:
        raw = raw.replace(a, b)
    return raw


# ---------------------------------------------------------------- the treatise of geography
def geography():
    """[{'name', 'clist', 'cstr'}] of the commanderies and kingdoms, their counties in the treatise's order."""
    raw = page(GEO)
    raw = raw[raw.index('==各郡'):raw.index('==論==')]
    units = {}
    for m in re.finditer(r"'''([^']+)'''，([^\n]*)", raw):
        name, rest = m.group(1), m.group(2)
        c = re.search(r'縣' + COUNT + r'+：([^。]*)。', rest)
        if name in units and not c:
            continue                                     # 廣陽國 again, cut short
        clist = [x for x in (c.group(1).split('，') if c else []) if x]
        units[name] = {'name': name, 'clist': [re.sub(r'邑$', '', x) if x == '壽春邑' else x for x in clist]}
    for u in units.values():
        u['cstr'] = ''.join(u['clist'])
    return list(units.values())


# the seats: the first county the treatise lists, as a rule the seat, at its place today (the historical atlases)
SEATS = {
    '京兆尹': ("Jingzhao (Chang'an, Xi'an)", 108.88, 34.30), '左馮翊': ('Zuopingyi (Gaoling)', 109.08, 34.53),
    '右扶風': ('Youfufeng (Weicheng, Xianyang)', 108.72, 34.36), '弘農郡': ('Hongnong (Lingbao)', 110.89, 34.55),
    '河東郡': ('Hedong (Anyi, Xia county)', 111.17, 35.13), '太原郡': ('Taiyuan', 112.48, 37.72),
    '上黨郡': ('Shangdang (Zhangzi)', 112.88, 36.12), '河內郡': ('Henei (Huai, Wuzhi)', 113.30, 35.05),
    '河南郡': ('Henan (Luoyang)', 112.62, 34.72), '東郡': ('Dong commandery (Puyang)', 115.03, 35.70),
    '陳留郡': ('Chenliu (Kaifeng)', 114.53, 34.70), '潁川郡': ('Yingchuan (Yangdi, Yuzhou)', 113.48, 34.15),
    '汝南郡': ('Runan (Pingyu)', 114.62, 32.96), '南陽郡': ('Nanyang (Wan)', 112.53, 33.00),
    '南郡': ('Nan commandery (Jiangling)', 112.19, 30.35), '江夏郡': ('Jiangxia (Xiling, Wuhan)', 114.80, 30.84),
    '廬江郡': ('Lujiang (Shu)', 117.25, 31.25), '九江郡': ('Jiujiang (Shouchun, Shou county)', 116.78, 32.57),
    '山陽郡': ('Shanyang (Changyi, Juye)', 116.13, 35.30), '濟陰郡': ('Jiyin (Dingtao)', 115.57, 35.07),
    '沛郡': ('Pei commandery (Xiang, Huaibei)', 116.80, 33.95), '魏郡': ('Wei commandery (Ye)', 114.37, 36.33),
    '鉅鹿郡': ('Julu (Pingxiang)', 115.03, 37.06), '常山郡': ('Changshan (Yuanshi)', 114.53, 37.77),
    '清河郡': ('Qinghe (Qingyang, Qinghe county)', 115.67, 37.04), '涿郡': ('Zhuo commandery (Zhuozhou)', 115.97, 39.49),
    '勃海郡': ('Bohai (Fuyang, Cangzhou)', 116.85, 38.30), '平原郡': ('Pingyuan', 116.43, 37.17),
    '千乘郡': ('Qiansheng (Gaoqing)', 117.83, 37.17), '濟南郡': ('Jinan (Dongpingling, Zhangqiu)', 117.43, 36.71),
    '泰山郡': ("Taishan (Fenggao, Tai'an)", 117.23, 36.21), '齊郡': ('Qi commandery (Linzi)', 118.35, 36.87),
    '北海郡': ('Beihai (Yingling, Changle)', 118.83, 36.70), '東萊郡': ('Donglai (Ye, Laizhou)', 119.94, 37.18),
    '琅邪郡': ('Langya (Dongwu, Zhucheng)', 119.40, 36.00), '東海郡': ('Donghai (Tan, Tancheng)', 118.35, 34.61),
    '臨淮郡': ('Linhuai (Xu, Sihong)', 118.40, 33.45), '會稽郡': ('Kuaiji (Wu, Suzhou)', 120.62, 31.31),
    '丹揚郡': ('Danyang (Wanling, Xuancheng)', 118.76, 30.95), '豫章郡': ('Yuzhang (Nanchang)', 115.89, 28.68),
    '桂陽郡': ('Guiyang (Chen, Chenzhou)', 113.02, 25.79), '武陵郡': ('Wuling (Changde)', 111.69, 29.03),
    '零陵郡': ('Lingling (Quanzhou)', 111.07, 25.93), '漢中郡': ('Hanzhong (Xicheng, Ankang)', 109.03, 32.69),
    '廣漢郡': ('Guanghan (Zitong)', 105.17, 31.64), '蜀郡': ('Shu commandery (Chengdu)', 104.07, 30.66),
    '犍為郡': ('Qianwei (Bodao, Yibin)', 104.63, 28.77), '越嶲郡': ('Yuexi (Qiongdu, Xichang)', 102.26, 27.89),
    '益州郡': ('Yizhou commandery (Dianchi, Jinning)', 102.60, 24.67), '牂柯郡': ('Zangke (Fuquan)', 107.52, 26.69),
    '巴郡': ('Ba commandery (Jiangzhou, Chongqing)', 106.58, 29.56), '武都郡': ('Wudu (Xihe)', 105.30, 34.01),
    '隴西郡': ('Longxi (Didao, Lintao)', 103.85, 35.38), '金城郡': ('Jincheng (Yunwu, Minhe)', 102.80, 36.30),
    '天水郡': ('Tianshui (Pingxiang, Tongwei)', 105.24, 35.21), '武威郡': ('Wuwei', 102.64, 37.93),
    '張掖郡': ('Zhangye', 100.45, 38.93), '酒泉郡': ('Jiuquan', 98.50, 39.74), '敦煌郡': ('Dunhuang', 94.66, 40.14),
    '安定郡': ('Anding (Gaoping, Guyuan)', 106.28, 36.01), '上郡': ('Shang commandery (Fushi, Yulin)', 109.73, 38.28),
    '朔方郡': ('Shuofang (Dengkou)', 106.98, 40.45), '五原郡': ('Wuyuan (Jiuyuan, Baotou)', 109.84, 40.58),
    '雲中郡': ('Yunzhong (Togtoh)', 111.19, 40.27), '定襄郡': ('Dingxiang (Chengle, Horinger)', 111.82, 40.38),
    '鴈門郡': ('Yanmen (Shanwu, Youyu)', 112.47, 40.00), '上谷郡': ('Shanggu (Juyang, Huailai)', 115.62, 40.35),
    '漁陽郡': ('Yuyang (Miyun)', 116.85, 40.37), '遼東郡': ('Liaodong (Xiangping, Liaoyang)', 123.17, 41.27),
    '玄菟郡': ('Xuantu', 123.95, 41.88), '樂浪郡': ('Lelang (Pyongyang)', 125.75, 38.98, 'KP'),
    '南海郡': ('Nanhai (Panyu, Guangzhou)', 113.27, 23.13), '鬱林郡': ('Yulin (Bushan, Guiping)', 110.08, 23.39),
    '蒼梧郡': ('Cangwu (Guangxin, Wuzhou)', 111.28, 23.48), '交趾郡': ('Jiaozhi (Bac Ninh)', 106.07, 21.05, 'VN'),
    '合浦郡': ('Hepu (Xuwen)', 110.17, 20.33), '九真郡': ('Jiuzhen (Thanh Hoa)', 105.78, 19.81, 'VN'),
    '趙國': ('Zhao kingdom (Handan)', 114.49, 36.61), '真定國': ('Zhending kingdom (Zhengding)', 114.57, 38.15),
    '中山國': ('Zhongshan (Lunu, Dingzhou)', 115.00, 38.52), '信都國': ('Xindu kingdom (Jizhou)', 115.57, 37.55),
    '河間國': ('Hejian (Lecheng, Xian county)', 116.15, 38.15), '廣陽國': ('Guangyang (Ji, Beijing)', 116.35, 39.89),
    '甾川國': ('Zichuan kingdom (Ju, Shouguang)', 118.80, 36.73), '膠東國': ('Jiaodong (Jimo, Pingdu)', 119.95, 36.78),
    '高密國': ('Gaomi kingdom', 119.75, 36.38), '城陽國': ('Chengyang (Ju county)', 118.83, 35.58),
    '淮陽國': ('Huaiyang kingdom (Chen)', 114.87, 33.73), '東平國': ('Dongping (Wuyan)', 116.30, 35.95),
    '魯國': ('Lu kingdom (Qufu)', 116.99, 35.58), '楚國': ('Chu kingdom (Pengcheng, Xuzhou)', 117.18, 34.26),
    '泗水國': ('Sishui kingdom (Ling, Siyang)', 118.70, 33.72), '廣陵國': ('Guangling kingdom (Yangzhou)', 119.43, 32.40),
    '六安國': ("Liu'an kingdom (Lu'an)", 116.50, 31.75), '長沙國': ('Changsha kingdom (Linxiang)', 112.98, 28.20),
}
ALIAS = {'馮翊': '左馮翊', '扶風': '右扶風'}
# the kingdoms of the first Han emperors the treatise names by their land (齊楚地: the lands of Qi and Chu), at
# their capitals
QI = ('the kingdom of Qi (Linzi)', 118.35, 36.87)
CHU = ('the kingdom of Chu (Pengcheng, Xuzhou)', 117.18, 34.26)
LANDS = {'齊楚地': (QI, CHU), '齊地': (QI,), '楚地': (CHU,)}
REGION = {'三輔': ('the three commanderies of the capital (Sanfu, the Wei valley)', 108.9, 34.4),
          '關東': ('the land east of the passes (Guandong)', 114.5, 35.0)}
CAPITAL = ('京師', '京都', '長安城')
TOWNS = {'長安': ("Chang'an (Xi'an)", 108.88, 34.30), '雒陽': ('Luoyang', 112.62, 34.72),
         '壽春': ('Shouchun (Shou county)', 116.78, 32.57), '薊': ('Ji (Beijing)', 116.35, 39.89),
         '藍田': ('Lantian', 109.32, 34.15), '彭城': ('Pengcheng (Xuzhou)', 117.18, 34.26)}
COUNTY_AT = {}
LANDMARK = [(r'岷山', ('the Min mountains (Mao county)', 103.85, 31.68))]
LANDMARK_NOTE = {'岷山': ' It names the Min mountains (岷山), where the Min river comes down: the map puts it at Mao '
                       'county, on the river\'s upper course.'}
# a commandery's name before these is a title, not a place
TITLE = r'(?:王(?!都|宮)|公|侯|君|太守|內史|相|刺史|人(?!相食|多|饑|餓))'
# words that look like places and are not: 河南以東 (east of Henan: the count after it says where)
BLANK = [r'河南以東']
# one sentence, by hand: the kingdom of Wu of Liu Bi, whose capital was Guangling (吳暴風雨, 175 BC)
HAND = {'吳暴風雨': ('the kingdom of Wu (its capital, Guangling, Yangzhou)', 119.43, 32.40)}


def km(a, b):
    return S.km(a, b)


class Gazetteer:
    def __init__(self):
        self.today = S.load_units()
        self.units = geography()
        self.how = collections.Counter()
        self.missed = collections.Counter()
        self.keys = collections.defaultdict(list)
        self.by_name = {u['name']: u for u in self.units}
        for u in self.units:
            hand = SEATS.get(u['name'])
            if not hand:
                self.missed['unit with no seat: ' + u['name']] += 1
                continue
            u['en'], u['lon'], u['lat'] = hand[:3]
            u['cc'] = hand[3] if len(hand) > 3 else 'CN'
            stem = re.sub(r'(?:郡|國|尹)$', '', u['name'])
            forms = [u['name']] + ([stem + '郡', stem + '國', stem] if len(stem) >= 2 else [])
            for f in forms:
                if u not in self.keys[f]:
                    self.keys[f].append(u)
        for k, v in ALIAS.items():
            self.keys[k].append(self.by_name[v])
        words = ([(w, 'capital') for w in CAPITAL] + [(w, 'region') for w in REGION] + [(w, 'land') for w in LANDS] +
                 [(k, 'unit') for k in self.keys] + [(t, 'town') for t in TOWNS])
        self.kind_of = {}
        for w, k in words:
            self.kind_of.setdefault(w, k)
        lm = '|'.join(f'(?P<lm{i}>{p})' for i, (p, _) in enumerate(LANDMARK))
        lit = '|'.join(re.escape(w) for w in sorted(self.kind_of, key=len, reverse=True))
        self.scan = re.compile(lm + r'|(?P<word>' + lit + r')|(?P<county>' + CJK + r'{1,3}縣)')
        self.blank = re.compile('|'.join(BLANK + [r'(?:' + ERA_RE + r')(?:' + r'[元' + NUMS + r']+年|初|中|末)']))

    def site(self, en, lon, lat, kind, zh, cc='CN', **kw):
        return dict({'en': en, 'lon': lon, 'lat': lat, 'kind': kind, 'zh': zh, 'cc': cc}, **kw)

    def unit_site(self, u):
        return self.site(u['en'], u['lon'], u['lat'], 'unit', u['name'], u['cc'], unit=u)

    def has_county(self, u, c):
        if c in self.keys and c not in u['clist']:
            return False
        return c in u['clist']

    def county_site(self, u, c):
        short = re.sub(r' \(.*\)$', '', u['en'])
        if c in COUNTY_AT:
            en, lon, lat = COUNTY_AT[c]
            self.how['county: a town by hand'] += 1
            return self.site(en, lon, lat, 'county', c, u['cc'], unit=u, own=True)
        if c == u['clist'][0]:
            self.how["county: the commandery's seat"] += 1
            return self.site(f'{S.pinyin(c)} county in {short}', u['lon'], u['lat'], 'county', c, u['cc'], unit=u,
                             own=True)
        near = [t for t in self.today.get(c, []) if km((t['lon'], t['lat']), (u['lon'], u['lat'])) <= 160]
        if near:
            t = min(near, key=lambda t: km((t['lon'], t['lat']), (u['lon'], u['lat'])))
            self.how['county: a county of today'] += 1
            return self.site(f'{S.pinyin(c)} county in {short}', t['lon'], t['lat'], 'county', c, u['cc'], unit=u,
                             own=True)
        self.how["county: at the commandery's seat"] += 1
        self.missed['county at its seat: ' + u['name'] + c] += 1
        return self.site(f'{S.pinyin(c)} county in {short}', u['lon'], u['lat'], 'county', c, u['cc'], unit=u,
                         own=False)

    def counties_after(self, u, text, p):
        out = []
        while True:
            name = None
            for n in (3, 2, 1):
                c = text[p:p + n]
                if len(c) == n and re.fullmatch(CJK + '+', c) and self.has_county(u, c) and (n > 1 or c in COUNTY_AT):
                    name = c
                    break
            if not name:
                break
            out.append(self.county_site(u, name))
            p += len(name)
            if text[p:p + 1] == '縣':
                p += 1
            if text[p:p + 1] == '、' and any(self.has_county(u, text[p + 1:p + 1 + n]) for n in (3, 2)
                                             if re.fullmatch(CJK + '+', text[p + 1:p + 1 + n])):
                p += 1
                continue
            break
        return out, p

    def sites(self, body, year):
        for k, (en, lon, lat) in HAND.items():
            if k in body:
                return [self.site(en, lon, lat, 'hand', k)]
        text = self.blank.sub(lambda m: '　' * len(m.group(0)), body)
        out = []
        pos = 0
        while True:
            m = self.scan.search(text, pos)
            if not m:
                break
            pos = m.end()
            lmi = next((i for i in range(len(LANDMARK)) if m.group(f'lm{i}')), None)
            if lmi is not None:
                en, lon, lat = LANDMARK[lmi][1]
                if out and out[-1]['kind'] == 'unit' and out[-1].get('end') == m.start():
                    out.pop()                                   # 蜀郡岷山: the mountain of the commandery
                out.append(self.site(en, lon, lat, 'landmark', m.group(0)))
                continue
            if m.group('county'):
                w = m.group('county')[:-1]
                for i in range(len(w)):
                    c = w[i:]
                    us = [u for u in self.units if 'en' in u and c in u['clist']]
                    if c in TOWNS or us:
                        if c in TOWNS:
                            en, lon, lat = TOWNS[c]
                            out.append(self.site(en, lon, lat, 'county', c, own=True))
                        else:
                            out.append(self.county_site(us[0], c))
                        break
                else:
                    self.missed['county not in the gazetteer: ' + w] += 1
                continue
            w = m.group('word')
            if re.match(TITLE, text[pos:pos + 2]) and self.kind_of[w] in ('unit', 'town'):
                continue
            kind = self.kind_of[w]
            if kind == 'capital':
                en, lon, lat = capital_at(year)
                out.append(self.site(en, lon, lat, 'capital', w))
            elif kind == 'region':
                en, lon, lat = REGION[w]
                out.append(self.site(en, lon, lat, 'region', w))
            elif kind == 'town':
                en, lon, lat = TOWNS[w]
                out.append(self.site(en, lon, lat, 'county', w, own=True))
            elif kind == 'land':
                for en, lon, lat in LANDS[w]:
                    out.append(self.site(en, lon, lat, 'land', w))
            else:
                u = self.keys[w][0]
                cs, p2 = self.counties_after(u, text, pos)
                if cs:
                    out += cs
                    pos = p2
                    continue
                out.append(dict(self.unit_site(u), end=pos))
        uniq = []
        for s in out:
            if not any(km((s['lon'], s['lat']), (x['lon'], x['lat'])) < 8 for x in uniq):
                uniq.append(s)
        return uniq


# ---------------------------------------------------------------- the sentences
# the parts of the treatise (its headings) and the disasters each tells
KINDS = {'火': (('fire',), 'the fires (火不炎上)'), '水': (('floods',), 'the floods (水不潤下)'),
         '貌之不恭': (('rains', 'snow'), 'the long rains (貌之不恭: 恆雨)'),
         '言之不從': (('drought',), 'the droughts (言之不從: 恆陽)'),
         '聽之不聰': (('snow', 'frost', 'hail', 'locusts', 'crop pests'), 'the cold, the hail and the locusts (聽之不聰)'),
         '思心之不睿': (('a storm', 'earthquake', 'landslides', 'crop pests'),
                    'the winds, the earthquakes and the landslides (思心之不睿)')}
WORDS = dict(S.WORDS)
WORDS['fire'] = (S.WORDS['fire'][0], S.WORDS['fire'][1] + r'|[百千萬][^，。；]{0,6}家|燒殺|焚燒|殺人',
                 S.WORDS['fire'][2])
WORDS['floods'] = (S.WORDS['floods'][0] + r'|水[^，。；]?出|水流', S.WORDS['floods'][1],
                   (S.WORDS['floods'][2] or '') + r'|井|變色|赤如血|水清|河清')
WORDS['locusts'] = (S.WORDS['locusts'][0] + r'|螽', S.WORDS['locusts'][1], S.WORDS['locusts'][2])
WORDS['snow'] = (S.WORDS['snow'][0], S.WORDS['snow'][1] + r'|相食|厚[^，。]{0,4}[尺丈]', S.WORDS['snow'][2])
WORDS['landslides'] = (r'山[^，。；]{0,4}(?:崩|頹|判解|裂)|崩[^，。；]{0,2}山|(?:崖|岸)[^，。；]{0,2}(?:崩|隕)|'
                       r'地(?:陷|裂|坼|墜)|地[^，。；]{0,4}(?:陷|裂|坼)|山[^，。；]{0,10}發水',
                       None, r'廟|陵崩|門|墉|齋|柱|馬足|殿前')
WORDS['earthquake'] = (r'地[^，。；]{0,3}震|(?<!雷)震(?:裂|動|壞)|(?<!雷)大震|地[^，。；]{0,5}動', None, None)
NOUN = dict(S.NOUN)
EN_WORDS = dict(S.EN_WORDS)
MONTH = S.MONTH
DATE_TOKEN = (r'(?:(?P<ruler>' + RULER_RE + r')?(?:(?P<era>' + ERA_RE + r')|(?P<sub>中|後))?(?P<year>元|[' + NUMS +
              r']+)年|(?P<ruler2>' + RULER_RE + r')?(?P<era2>' + ERA_RE + r')(?P<when>初|中|末)|'
              r'(?P<this>是歲|是年|是月|是日|是夕|是夜|其明年|明年|翌日|是春|是夏|是秋|是冬|其年|其月|其日|'
              r'其(?=閏?(?:正|十一|十二|十|[一二三四五六七八九])月))|(?P<month>' + MONTH +
              r')|(?P<season>[春夏秋冬])(?![^，。、]{0,3}[州郡國縣])|(?P<day>[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]'
              r'(?:朔|晦)?|朔|晦)|(?:初|上|中|下)旬|夜|晝|旦|日(?!南))')
DATE_RE = re.compile(r'^(?:(?:' + DATE_TOKEN + r')[、，及]?)+')
COMMENT = (r'是時|之應|之罰|之咎|之象|之妖|之徵|之異|其應|是應|陰氣|陰勝|陰盛|陽失|天戒|京房|劉向|劉歆|董仲舒|谷永|杜鄴|'
           r'夏侯|班固|說曰|傳曰|經曰|對曰|若曰|易傳|占曰|天意|先是|是後|後遂|茲謂|厥|《|「|」|『|』|^時|^此|^初|^故|'
           r'^其後|^後|^然|^蓋|^一曰|^或曰|^及|^至|^到|以為')
CUT = (r'，(?=此|是時|是其|是為|故(?!鄣)|蓋|天戒|京房|劉向|董仲舒|先是|時[^，。]{0,8}(?:專|秉|攝|用事|寵)|[后後][' + NUMS +
       r']+(?:年|歲))')
REALM = r'天下|四方|郡國(?!' + COUNT + ')'


def harmful(kind, body):
    words, harm, undo = WORDS[kind]
    if not re.search(words, body):
        return False
    if undo and re.search(undo, body):
        return False
    return not harm or bool(re.search(harm, body))


def parts():
    """[(heading, paragraph)] of the treatise, each paragraph under the nearest heading of its part."""
    out = []
    head = None
    for line in clean(page(FIVE)).split('\n'):
        line = line.strip().lstrip('　 ')
        h = re.match(r'^=+\s*([^=]+?)\s*=+$', line)
        if h:
            name = h.group(1)
            if name in KINDS or len(re.match(r'^=+', line).group(0)) <= 3:
                head = name
            continue
        if line and not line.startswith(('{{', '|', '}}', '__')):
            out.append((head, line))
    return out


def clauses(p):
    out = []
    for s in re.split(r'(?<=。)(?!」)|(?<=。」)', p):
        bits = s.split('；')
        cur = bits[0]
        for x in bits[1:]:
            m = DATE_RE.match(x)
            if m and m.group(0):
                out.append(cur + '；')
                cur = x
            else:
                cur += '；' + x
        out.append(cur)
    return [x.strip() for x in out if x.strip()]


def han_year(ruler, era, sub, k):
    if era:
        y = era[1] + k - 1
        return y if y <= era[2] else None
    if ruler in REGNAL and (sub or '') in REGNAL[ruler]:
        first, n = REGNAL[ruler][sub or '']
        return first + k - 1 if k <= n else None
    return None


def sentences():
    """(part, when, year, month, sentence, body, dated, paragraph, comment) of the treatise; when: (ruler, era, sub,
    the year of the count) for the year's name."""
    pid = 0
    ruler = era = sub = year = month = k = None
    last_part = None
    for part, p in parts():
        pid += 1
        if part != last_part:
            ruler = era = sub = year = month = k = None
            last_part = part
        after_comment = False
        for sent in clauses(p):
            rest = sent
            if BEFORE_HAN.match(rest):
                ruler = era = sub = year = month = k = None          # the Spring and Autumn, the states before Han
            m = DATE_RE.match(rest)
            dated = bool(m and m.group(0))
            if not dated and re.match('(?:' + RULER_RE + ')時', rest):
                ruler = era = sub = year = month = k = None          # 昭帝時: no year
            dayonly = dated and all(t.group('day') or not t.group(0).strip('，、')
                                    for t in re.finditer(DATE_TOKEN, m.group(0)))
            if not dated and re.search(COMMENT, rest):
                after_comment = True
            elif dated and not dayonly:
                after_comment = False
            if dated:
                for mm in re.finditer(DATE_TOKEN, m.group(0)):
                    r = mm.group('ruler') or mm.group('ruler2')
                    if r:
                        ruler, era, sub = RULERS[r], None, ''
                    z = mm.group('era') or mm.group('era2')
                    if z:
                        era = BY_NAME[z]
                        ruler = era[3]
                        sub = ''
                    if mm.group('year'):
                        if mm.group('sub') is not None:
                            sub = mm.group('sub')
                        elif r and not z:
                            sub = ''
                        k = S.cnum(mm.group('year'))
                        year = han_year(ruler, era, sub, k)
                        month = None
                    elif mm.group('era2'):
                        year = era[1] if mm.group('when') == '初' else None
                        month = None
                    if mm.group('this') in ('明年', '其明年') and year is not None:
                        year += 1
                        k = (k or 0) + 1
                        month = None
                    if mm.group('month'):
                        month = mm.group('month')
                    if mm.group('season'):
                        month = mm.group('season')
            when = (ruler, era, sub, k)
            yield (part, when, year, month, sent, rest[m.end():] if dated else rest, dated, pid,
                   dayonly and after_comment)


def year_en(when, y):
    ruler, era, sub, k = when
    if era:
        return f'the {S.ordinal(k)} year of {ERA_EN[era[0]]} ({bc(y)})'
    count = {'後': 'the later count of ', '中': 'the middle count of '}.get(sub or '', '')
    return f'the {S.ordinal(k)} year of {count}{REGNAL_EN[ruler]} ({bc(y)})'


def julian(y, month):
    """The year by our count of a Han date: before the calendar of 太初 the year began with the tenth month."""
    if y <= TAICHU and month in ('十月', '十一月', '冬'):
        return y - 1
    return y


# ---------------------------------------------------------------- records
def counted(core):
    m = re.search(r'郡國(' + COUNT + r'+)(餘)?|(?<![州部])郡(' + COUNT + r'+)(餘)?|(' + COUNT + r'+)(餘)?郡(?!國)', core)
    if m:
        n = m.group(1) or m.group(3) or m.group(5)
        more = bool(m.group(2) or m.group(4) or m.group(6))
        return ('commanderies', S.cnum(n), more)
    return None


def read(gaz):
    out = []
    left = collections.Counter()
    order = 0
    rows = list(sentences())
    used = set()
    made = set()                    # the sentences that made a record
    for i, (part, when, year, month, sent, body, dated, pid, told) in enumerate(rows):
        if i in used or part not in KINDS:
            continue
        if (not dated and re.search(COMMENT, body)) or told:
            left['a comment of the treatise'] += 1
            continue
        core = re.split(CUT, body)[0]
        kinds = KINDS[part][0]
        kind = next((k for k in kinds if harmful(k, core)), None)
        if kind is None and dated:
            for k in kinds:
                words, harm, undo = WORDS[k]
                if not harm or not re.search(words, core) or (undo and re.search(undo, core)):
                    continue
                more = []
                for j in range(i + 1, min(i + 4, len(rows))):
                    if rows[j][7] != pid or rows[j][6] or re.search(COMMENT, rows[j][5]):
                        break
                    more.append(j)
                    if re.search(harm, re.split(CUT, rows[j][5])[0]):
                        kind = k
                        sent += ''.join(rows[x][4] for x in more)
                        core += ''.join(re.split(CUT, rows[x][5])[0] for x in more)
                        used.update(more)
                        break
                if kind:
                    break
        if kind is None:
            left['not a disaster (or no harm told)'] += 1
            continue
        if year is None:
            left['no Han year (the Spring and Autumn, the states before the Han, or 昭帝時)'] += 1
            continue
        if not dated and i and rows[i - 1][7] == pid and rows[i - 1][6] and (i - 1) not in used | made:
            sent = rows[i - 1][4] + sent                 # 文帝後三年秋，大雨…。藍田山水出…: the sentence that dates it
        y = julian(year, month)
        sites = gaz.sites(core, y)
        cnt = counted(core)
        note = None
        if not sites:
            cap = capital_at(y)
            capsite = {'en': cap[0], 'lon': cap[1], 'lat': cap[2], 'kind': 'capital', 'zh': '', 'cc': 'CN'}
            if cnt:
                sites = [dict(capsite, kind='count')]
                note = ('count', cnt, cap[0])
            elif kind == 'earthquake':
                sites = [capsite]
                note = ('noplace', cap[0])
            elif re.search(REALM, core):
                sites = [dict(capsite, kind='realm')]
                note = ('realm', cap[0])
            else:
                left['no place we can tell'] += 1
                gaz.missed['no place: ' + core[:24]] += 1
                continue
        elif cnt:
            note = ('plus', cnt)
        cs = S.clusters(sites, 400 if kind == 'earthquake' else 150)
        made.add(i)
        for k, c in enumerate(cs):
            order += 1
            out.append({'part': part, 'kind': kind, 'when': when, 'y': y, 'civil': year, 'month': month,
                        'sent': sent, 'sites': c, 'others': [s for j, cc in enumerate(cs) if j != k for s in cc],
                        'note': note, 'order': order})
    return out, left


def load_known(data):
    """{year: [(label, lon, lat)]} of our disasters in East Asia, 215 BC to AD 30 (but ours, tp1i…)."""
    known = collections.defaultdict(list)
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < -215 or int(m.group(1)) > 30:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []):
            if re.match(r'tp1im?\d+x\d+$', str(e.get('i', ''))):
                continue
            y, lo, la = e.get('y'), e.get('lo'), e.get('la')
            if y is None or lo is None or la is None or not -215 <= y <= 30:
                continue
            if 85 <= lo <= 135 and 15 <= la <= 52 and e.get('t') in ('disaster', 'epidemic'):
                known[y].append((e.get('l', ''), lo, la))
    return known


def known_as(r, known):
    a = (r['sites'][0]['lon'], r['sites'][0]['lat'])
    for label, lo, la in known.get(r['y'], ()):
        if r['note'] and r['note'][0] == 'noplace' and re.search(EN_WORDS['earthquake'], label, re.I):
            return label
        most = 300 if r['kind'] == 'earthquake' else 150
        if re.search(EN_WORDS[r['kind']], label, re.I) and km(a, (lo, la)) <= most:
            return label
    return None


def count_en(cnt):
    return f"{'more than ' if cnt[2] else ''}{cnt[1]} commanderies"


def ground_noun(text):
    if re.search(r'山[^，。；]{0,10}發水', text):
        return 'Mountains burst with water'
    if re.search(r'山[^，。；]{0,4}(?:崩|頹|判解)|崩[^，。；]{0,2}山|(?:崖|岸)[^，。；]{0,2}(?:崩|隕)', text):
        return 'Landslides'
    return 'The ground sank' if '陷' in text else 'The ground split'


def place_note(s0):
    if s0['kind'] == 'region':
        return f" It names a region, {s0['en']}: the map puts it at its middle."
    if s0['kind'] == 'county' and not s0.get('own', True):
        return f" The map puts it at the seat of {s0['unit']['en']}, the commandery it was under."
    if s0['kind'] == 'unit':
        return (f" The map puts it at the {'kingdom' if s0['zh'].endswith('國') else 'commandery'}'s seat, the "
                f"first county the treatise of geography lists.")
    if s0['kind'] == 'landmark':
        return LANDMARK_NOTE.get(s0['zh'], '')
    if s0['kind'] == 'land':
        return f" It names the lands of the kingdoms ({s0['zh']}): the map puts each at its capital."
    if s0['kind'] == 'hand':
        return f" The map puts it at {s0['en']}."
    return ''


def record(r, n, folded):
    c = r['sites']
    s0 = c[0]
    when = year_en(r['when'], r['civil']) + (', ' + S.month_en(r['month']) if r['month'] else '')
    if r['y'] != r['civil']:
        when += (f" (which fell in {bc(r['y'])}: until 104 BC the Han year began with the tenth month)")
    noun = (ground_noun(r['sent']) if r['kind'] == 'landslides' else
            'Great cold' if r['kind'] == 'snow' and '雪' not in r['sent'] else
            'A deadly fire' if r['kind'] == 'fire' and re.search('殺|死', r['sent']) else NOUN[r['kind']])
    note = r['note']
    if s0['kind'] == 'capital' and note and note[0] == 'plus':
        label = f"{noun} in {s0['en'].split(', ', 1)[1]}, the capital, and {count_en(note[1])}"
    elif s0['kind'] == 'count':
        label = f"{noun} in {count_en(note[1])}"
    elif s0['kind'] == 'realm':
        label = f"{noun} across the realm"
    elif s0['kind'] == 'capital' and len(c) == 1:
        label = f"{noun} in {s0['en']}"
    else:
        label = f"{noun} in {S.names_en(c, 4)}"
        if note and note[0] == 'plus':
            label += f" and {count_en(note[1])}"
    d = (f"Recorded in the Book of Han (漢書), the treatise of the Five Elements (五行志), among "
         f"{KINDS[r['part']][1]}: {when}: {S.quote_of(r['sent'])}.")
    if note and note[0] == 'noplace':
        d += f" It names no place: the map puts it at {note[1]}."
    elif note and note[0] == 'realm':
        d += f" It tells of the whole realm: the map puts it at {note[1]}."
    elif note and note[0] == 'count':
        d += f" It names no place, only how many commanderies had it: the map puts it at {note[2]}."
    else:
        d += place_note(s0)
        if note and note[0] == 'plus':
            d += f" It counts {count_en(note[1])} besides, but does not name them."
    if len(c) > 4:
        d += ' The places named here: ' + S.join_en([s['en'] for s in c]) + '.'
    if r['others']:
        d += (' It names ' + S.join_en([s['en'] for s in r['others'][:6]]) +
              (' and more' if len(r['others']) > 6 else '') + ' too.')
    if folded:
        times = len(folded)
        d += (' The treatise tells of it ' + ('once more' if times == 1 else f'{times} more times') + ' that year' +
              (' (' + ', '.join(sorted({S.month_en(f['month']) for f in folded if f['month']})) + ')'
               if any(f['month'] for f in folded) else '') + '.')
    yid = f"m{-r['y']}" if r['y'] < 0 else str(r['y'])
    return {'i': f"tp1i{yid}x{n}", 'l': label, 'y': r['y'],
            't': 'epidemic' if r['kind'] == 'epidemic' else 'disaster', 's': 1, 'src': link(FIVE),
            'srcn': 'Book of Han, treatise of the Five Elements (vol. 27)', 'ds': 'public domain', 'd': d,
            'lo': round(s0['lon'], 3), 'la': round(s0['lat'], 3), 'ap': 1, 'mc': s0.get('cc') or 'CN'}


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else os.path.join(TOOLS, '..', 'data')
    out_path = args[args.index('--out') + 1] if '--out' in args else os.path.join(TOOLS, 'curated', 'added',
                                                                                 'hanshu_wuxing.json')
    S.load_trad()
    for a, b in S.TRAD.items():
        S.TRAD_BACK.setdefault(b, a)
    gaz = Gazetteer()
    recs, left = read(gaz)
    log('places:', dict(gaz.how))
    groups = collections.OrderedDict()
    for r in recs:
        s0 = r['sites'][0]
        where = (f"{s0['en']}|{r['note'][1]}" if s0['kind'] == 'count' else
                 s0['en'] if s0['kind'] in ('capital', 'realm', 'land', 'hand') else s0['zh'])
        groups.setdefault((r['y'], r['kind'], where), []).append(r)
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
    for k, v in gaz.missed.most_common():
        log(f'missed: {v} × {k}')
    for d in dropped:
        log('known:', *d)
    log(f'{len(recs)} records before folding; {len(events)} written; {len(dropped)} already in our events')
    log(' '.join(f'{k}:{v}' for k, v in by.most_common()))
    obj = {'source': ('the Book of Han (漢書), the treatise of the Five Elements (五行志), the punctuated text of '
                      'Wikisource (public domain), ' + 'https://zh.wikisource.org/wiki/' +
                      urllib.parse.quote(BOOK.replace(' ', '_')) + ', as tools/hanshu_wuxing.py reads it'),
           'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    log('wrote', out_path)


if __name__ == '__main__':
    main()
