#!/usr/bin/env python3
"""Disasters of 220 to 420 in China from the treatise of the Five Elements (五行志, volumes 27 to 29) of the Book of
Jin (晉書), in the punctuated text of Wikisource (維基文庫點校本, public domain), placed by the commanderies of its
treatise of geography (地理志, volumes 14 and 15).

The treatise tells the omens of the Five Elements and the Five Matters, and among them the disasters of Wei, Shu and
Wu and of the Jin: fires (火不炎上), failed harvests (稼穡不成), floods (水不潤下), long rains (恆雨), droughts (恆陽),
the cold, frost and hail (恆寒), locusts (蝗蟲), winds (恆風), crop pests (臝蟲之孽), earthquakes (地震) and landslides
(山崩地陷裂), and in a few omens (赤眚, 黃眚, 青祥) an earthquake or a storm.  SECTIONS says which disasters each
section holds, and a sentence is read as one when the words of its kind are in it and, for frost, snow, rains, storms
and fires, the harm it did (S.WORDS, as for the Song History), in it or in the sentences after it that do not turn to
comment (武庫火。…一時蕩盡).  A landslide is a mountain's, a cliff's or a bank's, or the ground's sinking or splitting
that did harm or was measured, not that of a temple, a tomb or a gate.

Dates: an era and its year, or a year of the era last named, a month or a season, 明年; the era names of Wei, Shu,
Wu, the Western and the Eastern Jin (ERAS) repeat (太和 is Wei's 227 and the Jin's 366, 建興 Shu's, Wu's and the
Jin's), and the ruler the sentence names (魏明帝, 孫皓, 海西公: RULERS), or else the state of the sentence before, or
else the order of the years, tells which.  An era's middle (太興中) has no year, and its sentences are left out.
Sentences of comment (是時…之應也, 干寶以為, the quotations of 京房) are not read, nor the comment a sentence turns to
after its record (太行山崩，此魏亡之徵也: CUT).

Places: the commanderies and kingdoms of the treatise of geography, by their names with or without 郡 or 國 (吳郡,
丹陽, 齊國 or 齊郡), at their seats (SEATS, by hand: the seat's place today, as the historical atlases give it), and a
few of the Eastern Jin's (永嘉, 尋陽, 晉陵: EXTRA, ALIAS); their counties named after them (丹陽建鄴, 弘農湖、華陰,
荊州之長沙攸、醴陵) or with 縣 (茶陵縣), at the place by hand (TOWNS), today's county of the name within 160 km of the
seat (Wikidata) or else the seat, which the record says; towns the treatise names alone (壽春, 江陵, 山陰: TOWNS); the
provinces (青、徐、兗、豫四州; 荊徐) and a few regions (江東, 關中, 淮北), at their middle; landmarks (石頭, the Yi and
the Luo, 祁山, 廬山); and the capital (京都, 京師, 畿內, and its arsenal, temple, altars, bridge and imperial way),
which is Luoyang for Wei and the Western Jin (Chang'an in 313-316), Jiankang for the Eastern Jin, Jianye (Wuchang in
221-228 and 265-266) for Wu and Chengdu for Shu.  Princes' and officers' titles (成都王, 會稽太守, 河南尹) are not
places, nor are a few words BLANK names (帝在平陽: where the captive emperor was).  The fire of Guangzhou in 404 is
put where the sentence before it says (HAND).  A sentence's sites are clustered (S.clusters: 150 km, an earthquake's
400 km) and each cluster is a record, which names the others.

A sentence that names no place is left out, but for an earthquake (put at the capital, as felt there), a sentence of
又 that follows a record of its section in the same few years (put at that record's places; not an earthquake's: 地又震
is at the capital), and a drought, famine, flood, locusts or epidemic of the whole realm (天下, 郡國) or of so many
commanderies (郡國十三), put at the capital and said so.  Records of the same year, kind and first place are folded
into one, and one that one of our events already tells (the same kind and year within 150 km, an earthquake's 300 km)
is left out.

Output: tools/curated/added/jinshu_wuxing.json, ids tp1l{year}x{n}.  Usage:
    python3 tools/jinshu_wuxing.py --data data [--out FILE]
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
BOOK = '晉書 (維基文庫點校本)'
FIVE = ('027', '028', '029')
GEO = ('014', '015')
log = S.log
CJK = r'[\u4e00-\u9fff]'


def title_of(vol):
    return f'{BOOK}/卷{vol}'


def page(vol):
    url = 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title_of(vol).replace(' ', '_')) + '?action=raw'
    raw = fetch(url, cache_key='early|' + title_of(vol), ext='.txt', min_gap=12.0)
    return raw.decode('utf-8') if isinstance(raw, bytes) else raw


def link(vol):
    return 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title_of(vol))


# ---------------------------------------------------------------- eras and rulers
# (era, first year, last year, state): wei, shu, wu, wj (the Western Jin), ej (the Eastern Jin), hz (Liu Cong's Han)
ERAS = [('黃初', 220, 226, 'wei'), ('太和', 227, 233, 'wei'), ('青龍', 233, 237, 'wei'), ('景初', 237, 239, 'wei'),
        ('正始', 240, 249, 'wei'), ('嘉平', 249, 254, 'wei'), ('正元', 254, 256, 'wei'), ('甘露', 256, 260, 'wei'),
        ('景元', 260, 264, 'wei'), ('咸熙', 264, 265, 'wei'),
        ('章武', 221, 223, 'shu'), ('建興', 223, 237, 'shu'), ('延熙', 238, 257, 'shu'), ('景耀', 258, 263, 'shu'),
        ('炎興', 263, 263, 'shu'),
        ('黃武', 222, 229, 'wu'), ('黃龍', 229, 231, 'wu'), ('嘉禾', 232, 238, 'wu'), ('赤烏', 238, 251, 'wu'),
        ('太元', 251, 252, 'wu'), ('神鳳', 252, 252, 'wu'), ('建興', 252, 253, 'wu'), ('五鳳', 254, 256, 'wu'),
        ('太平', 256, 258, 'wu'), ('永安', 258, 264, 'wu'), ('元興', 264, 265, 'wu'), ('甘露', 265, 266, 'wu'),
        ('寶鼎', 266, 269, 'wu'), ('建衡', 269, 271, 'wu'), ('鳳凰', 272, 274, 'wu'), ('天冊', 275, 276, 'wu'),
        ('天璽', 276, 276, 'wu'), ('天紀', 277, 280, 'wu'),
        ('泰始', 265, 274, 'wj'), ('咸寧', 275, 280, 'wj'), ('太康', 280, 289, 'wj'), ('太熙', 290, 290, 'wj'),
        ('永熙', 290, 290, 'wj'), ('永平', 291, 291, 'wj'), ('元康', 291, 299, 'wj'), ('永康', 300, 301, 'wj'),
        ('建始', 301, 301, 'wj'), ('永寧', 301, 302, 'wj'), ('太安', 302, 303, 'wj'), ('永安', 304, 304, 'wj'),
        ('建武', 304, 304, 'wj'), ('永興', 304, 306, 'wj'), ('光熙', 306, 306, 'wj'), ('永嘉', 307, 313, 'wj'),
        ('建興', 313, 317, 'wj'),
        ('建元', 315, 316, 'hz'),
        ('建武', 317, 318, 'ej'), ('太興', 318, 321, 'ej'), ('大興', 318, 321, 'ej'), ('永昌', 322, 323, 'ej'),
        ('太寧', 323, 326, 'ej'), ('咸和', 326, 334, 'ej'), ('咸康', 335, 342, 'ej'), ('建元', 343, 344, 'ej'),
        ('永和', 345, 356, 'ej'), ('升平', 357, 361, 'ej'), ('昇平', 357, 361, 'ej'), ('隆和', 362, 363, 'ej'),
        ('興寧', 363, 365, 'ej'), ('太和', 366, 371, 'ej'), ('咸安', 371, 372, 'ej'), ('寧康', 373, 375, 'ej'),
        ('太元', 376, 396, 'ej'), ('隆安', 397, 401, 'ej'), ('元興', 402, 404, 'ej'), ('大亨', 402, 402, 'ej'),
        ('義熙', 405, 418, 'ej'), ('元熙', 419, 420, 'ej')]
ERA_EN = {'黃初': 'Huangchu', '太和': 'Taihe', '青龍': 'Qinglong', '景初': 'Jingchu', '正始': 'Zhengshi',
          '嘉平': 'Jiaping', '正元': 'Zhengyuan', '甘露': 'Ganlu', '景元': 'Jingyuan', '咸熙': 'Xianxi',
          '章武': 'Zhangwu', '建興': 'Jianxing', '延熙': 'Yanxi', '景耀': 'Jingyao', '炎興': 'Yanxing',
          '黃武': 'Huangwu', '黃龍': 'Huanglong', '嘉禾': 'Jiahe', '赤烏': 'Chiwu', '太元': 'Taiyuan',
          '神鳳': 'Shenfeng', '五鳳': 'Wufeng', '太平': 'Taiping', '永安': "Yong'an", '元興': 'Yuanxing',
          '寶鼎': 'Baoding', '建衡': 'Jianheng', '鳳凰': 'Fenghuang', '天冊': 'Tiance', '天璽': 'Tianxi',
          '天紀': 'Tianji', '泰始': 'Taishi', '咸寧': 'Xianning', '太康': 'Taikang', '太熙': 'Taixi',
          '永熙': 'Yongxi', '永平': 'Yongping', '元康': 'Yuankang', '永康': 'Yongkang', '建始': 'Jianshi',
          '永寧': 'Yongning', '太安': "Tai'an", '建武': 'Jianwu', '永興': 'Yongxing', '光熙': 'Guangxi',
          '永嘉': 'Yongjia', '建元': 'Jianyuan', '太興': 'Taixing', '大興': 'Daxing', '永昌': 'Yongchang',
          '太寧': 'Taining', '咸和': 'Xianhe', '咸康': 'Xiankang', '永和': 'Yonghe', '升平': 'Shengping',
          '昇平': 'Shengping', '隆和': 'Longhe', '興寧': 'Xingning', '咸安': "Xian'an", '寧康': 'Ningkang',
          '隆安': "Long'an", '大亨': 'Daheng', '義熙': 'Yixi', '元熙': 'Yuanxi'}
STATE_EN = {'wei': ' of Wei', 'shu': ' of Shu', 'wu': ' of Wu', 'wj': '', 'ej': '', 'hz': ' of Liu Cong (Han Zhao)'}
BY_NAME = collections.defaultdict(list)
for _z, _a, _b, _s in ERAS:
    BY_NAME[_z].append((_z, _a, _b, _s))
ERA_RE = '|'.join(sorted(BY_NAME, key=len, reverse=True))
NUMS = S.NUMS
# the rulers a sentence starts with, and their states (魏明帝 before 明帝: the longest first)
RULERS = {'魏文帝': 'wei', '魏明帝': 'wei', '魏齊王': 'wei', '齊王': 'wei', '高貴鄉公': 'wei', '陳留王': 'wei',
          '魏元帝': 'wei', '蜀劉禪': 'shu', '劉禪': 'shu', '後主': 'shu', '先主': 'shu', '吳孫權': 'wu', '孫權': 'wu',
          '吳孫亮': 'wu', '孫亮': 'wu', '吳孫休': 'wu', '孫休': 'wu', '吳孫皓': 'wu', '孫皓': 'wu', '晉武帝': 'wj',
          '武帝': 'wj', '惠帝': 'wj', '孝惠帝': 'wj', '懷帝': 'wj', '孝懷帝': 'wj', '湣帝': 'wj', '愍帝': 'wj',
          '趙王倫': 'wj', '劉聰偽': 'hz', '元帝': 'ej', '明帝': 'ej', '成帝': 'ej', '康帝': 'ej', '穆帝': 'ej',
          '哀帝': 'ej', '海西公': 'ej', '海西': 'ej', '簡文帝': 'ej', '孝武帝': 'ej', '孝武': 'ej', '安帝': 'ej',
          '恭帝': 'ej'}
RULER_RE = re.compile('^(?:' + '|'.join(sorted(RULERS, key=len, reverse=True)) + ')')


def resolve(z, state, last):
    """The era z: the one of the state named, or else the first that does not end before the year last read."""
    cands = BY_NAME[z]
    if len(cands) == 1:
        return cands[0]
    same = [c for c in cands if c[3] == state]
    if same:
        return same[0]
    later = [c for c in cands if last is None or c[2] >= last - 2]
    return min(later, key=lambda c: c[1]) if later else cands[-1]


def state_of(year, state):
    """The state whose capital a sentence of this year means: the Jin's after 265, unless the sentence is Wu's."""
    if state in ('wu', 'shu', 'hz'):
        return state
    if year >= 317:
        return 'ej'
    if year >= 265:
        return 'wj'
    return 'wei'


def capital_at(year, state):
    st = state_of(year, state)
    if st == 'wu':
        if year <= 228 or 265 <= year <= 266:
            return ('the Wu capital, Wuchang (Ezhou)', 114.89, 30.39)
        return ('the Wu capital, Jianye (Nanjing)', 118.78, 32.05)
    if st == 'shu':
        return ('the Shu capital, Chengdu', 104.07, 30.66)
    if st == 'hz':
        return ('the Han Zhao capital, Pingyang (Linfen)', 111.52, 36.08)
    if st == 'ej':
        return ('the capital, Jiankang (Nanjing)', 118.78, 32.05)
    if st == 'wj' and 313 <= year <= 316:
        return ("the capital, Chang'an (Xi'an)", 108.88, 34.30)
    return ('the capital, Luoyang', 112.62, 34.72)


# ---------------------------------------------------------------- text
# slips of the edition or of its conversion (髮屋 for 發屋, 硃 for 朱, 刑 for 荊)
FIX = [('孝杯帝', '孝懷帝'), ('八月六月，郡國八大水', '八年六月，郡國八大水'), ('刑、揚二州', '荊、揚二州'),
       ('榮陽', '滎陽'), ('上穀', '上谷'), ('硃', '朱'), ('髮屋', '發屋'), ('幷', '并'), ('趙土倫', '趙王倫')]


def clean(raw):
    raw = re.sub(r'<ref[^>/]*/>', '', raw)
    raw = re.sub(r'<ref[^>]*>.*?</ref>', '', raw, flags=re.S)
    raw = re.sub(r'\{\{YL\|([^}|]+)(?:\|[^}]*)?\}\}', r'\1', raw)
    raw = raw.replace('-{', '').replace('}-', '')
    raw = re.sub(r'\[\[(?:[^]|]*\|)?([^]]*)\]\]', r'\1', raw)
    prev = None
    while prev != raw:                                   # notes ({{*|…}}) inside out
        prev = raw
        raw = re.sub(r'\{\{[^{}]*\}\}', '', raw)
    raw = re.sub(r'<[^>]+>', '', raw)
    raw = re.sub(r'（[^（）〔〕\n]*）', '', raw).replace('〔', '').replace('〕', '')
    raw = S.norm(raw)
    for a, b in FIX:
        raw = raw.replace(a, b)
    return raw


# ---------------------------------------------------------------- the treatise of geography
def geography():
    """[{'name', 'prov', 'clist', 'cstr'}] of the commanderies and kingdoms of volumes 14 and 15: their counties as a
    list where the edition separates them (volume 14), and all of them as one string (volume 15 runs them together:
    臨淄西安東安平廣饒昌國)."""
    units = []
    prov = None
    for vol in GEO:
        for line in clean(page(vol)).split('\n'):
            line = line.strip()
            h = re.match(r'^=+\s*([^=]+?)\s*=+$', line)
            if h:
                prov = h.group(1)
                continue
            m = re.match(r"^'''([^']+)'''", line)
            if m:
                units.append({'name': m.group(1), 'prov': prov, 'clist': [], 'cstr': ''})
                continue
            if line.startswith(':') and units:
                parts = [c for c in re.split(r'[　\s]+', line[1:]) if c]
                if len(parts) > 1:
                    units[-1]['clist'] += parts
                units[-1]['cstr'] += ''.join(parts)
    return units


# the Eastern Jin's commanderies the treatise names and volumes 14-15 do not (they list those of about 280)
EXTRA = [{'name': '永嘉郡', 'prov': '揚州', 'clist': [], 'cstr': '永寧安固橫陽松陽樂成'},
         {'name': '尋陽郡', 'prov': '江州', 'clist': [], 'cstr': '柴桑尋陽'},
         {'name': '西陽國', 'prov': '豫州', 'clist': [], 'cstr': '西陽'},
         {'name': '蘭陵郡', 'prov': '徐州', 'clist': [], 'cstr': '蘭陵承合鄉'},
         {'name': '淮陵郡', 'prov': '徐州', 'clist': [], 'cstr': '淮陵司吾徐'},
         {'name': '北海郡', 'prov': '青州', 'clist': [], 'cstr': '平壽下密膠東即墨'},
         {'name': '義興郡', 'prov': '揚州', 'clist': [], 'cstr': '陽羨'}]
ALIAS = {'晉陵': '毗陵郡', '晉陵郡': '毗陵郡', '丹楊': '丹陽郡'}    # 毗陵, renamed in 311; 丹楊 for 丹陽

# the seats: their place today (the historical atlases' seats), by hand
SEATS = {
    '河南郡': ('Henan (Luoyang)', 112.62, 34.72), '滎陽郡': ('Xingyang', 113.40, 34.80),
    '弘農郡': ('Hongnong (Lingbao)', 110.89, 34.55), '上洛郡': ('Shangluo (Shangzhou)', 109.93, 33.87),
    '平陽郡': ('Pingyang (Linfen)', 111.52, 36.08), '河東郡': ('Hedong (Xia county)', 111.17, 35.13),
    '汲郡': ('Ji commandery (Weihui)', 114.06, 35.40), '河內郡': ('Henei (Qinyang)', 112.94, 35.09),
    '廣平郡': ('Guangping (Jize)', 114.97, 36.83), '陽平郡': ('Yangping (Daming)', 115.15, 36.28),
    '魏郡': ('Wei commandery (Ye)', 114.37, 36.33), '頓丘郡': ('Dunqiu (Qingfeng)', 115.10, 35.88),
    '陳留國': ('Chenliu (Kaifeng)', 114.48, 34.85), '濮陽國': ('Puyang', 115.03, 35.70),
    '濟陰郡': ('Jiyin (Dingtao)', 115.57, 35.07), '高平國': ('Gaoping (Jinxiang)', 116.15, 35.20),
    '任城國': ('Rencheng (Jining)', 116.59, 35.41), '東平國': ('Dongping', 116.30, 35.95),
    '濟北國': ('Jibei (Changqing)', 116.73, 36.53), '泰山郡': ("Taishan (Tai'an)", 117.23, 36.21),
    '潁川郡': ('Yingchuan (Xuchang)', 113.95, 34.05), '汝南郡': ('Runan (Xi county)', 114.73, 32.34),
    '襄城郡': ('Xiangcheng', 113.48, 33.85), '汝陰郡': ('Ruyin (Fuyang)', 115.81, 32.89),
    '梁國': ('Liang kingdom (Shangqiu)', 115.62, 34.38), '沛國': ('Pei kingdom (Huaibei)', 116.80, 33.95),
    '譙郡': ('Qiao commandery (Bozhou)', 115.78, 33.87), '魯郡': ('Lu commandery (Qufu)', 116.99, 35.58),
    '弋陽郡': ('Yiyang (Guangshan)', 114.90, 32.05), '安豐郡': ('Anfeng (Huoqiu)', 116.15, 32.30),
    '趙國': ('Zhao kingdom (Gaoyi)', 114.55, 37.55), '鉅鹿國': ('Julu (Ningjin)', 114.85, 37.55),
    '安平國': ('Anping (Jizhou)', 115.57, 37.55), '平原國': ('Pingyuan', 116.43, 37.17),
    '樂陵國': ('Leling (Huimin)', 117.60, 37.55), '勃海郡': ('Bohai (Nanpi)', 116.70, 38.03),
    '章武國': ('Zhangwu (Dacheng)', 116.63, 38.70), '河間國': ('Hejian (Xian county)', 116.15, 38.15),
    '高陽國': ('Gaoyang (Li county)', 115.58, 38.45), '博陵郡': ('Boling (Anping)', 115.52, 38.23),
    '清河國': ('Qinghe', 115.80, 36.95), '中山國': ('Zhongshan (Dingzhou)', 115.00, 38.52),
    '常山郡': ('Changshan (Zhengding)', 114.57, 38.13), '范陽國': ('Fanyang (Zhuozhou)', 115.97, 39.49),
    '燕國': ('Yan kingdom (Beijing)', 116.35, 39.89), '北平郡': ('Beiping (Zunhua)', 118.00, 40.18),
    '上谷郡': ('Shanggu (Huailai)', 115.62, 40.35), '廣寧郡': ('Guangning (Zhuolu)', 115.21, 40.38),
    '代郡': ('Dai commandery (Yu county)', 114.70, 39.87), '遼西郡': ('Liaoxi (Lulong)', 118.95, 39.85),
    '昌黎郡': ('Changli (Yi county)', 121.24, 41.53), '遼東國': ('Liaodong (Liaoyang)', 123.17, 41.27),
    '樂浪郡': ('Lelang (Pyongyang)', 125.75, 38.98, 'KP'), '玄菟郡': ('Xuantu (Fushun)', 123.95, 41.88),
    '帶方郡': ('Daifang (Sariwon)', 125.75, 38.50, 'KP'), '太原國': ('Taiyuan', 112.48, 37.72),
    '上黨郡': ('Shangdang (Lucheng)', 113.22, 36.33), '西河國': ('Xihe (Lishi)', 111.13, 37.52),
    '樂平郡': ('Leping (Xiyang)', 113.70, 37.62), '雁門郡': ('Yanmen (Dai county)', 112.92, 39.05),
    '新興郡': ('Xinxing (Xinzhou)', 112.73, 38.42), '京兆郡': ("Jingzhao (Chang'an, Xi'an)", 108.88, 34.30),
    '馮翊郡': ('Pingyi (Dali)', 109.95, 34.80), '扶風郡': ('Fufeng (Jingyang)', 108.80, 34.55),
    '安定郡': ('Anding (Zhenyuan)', 107.20, 35.68), '北地郡': ('Beidi (Yaozhou)', 108.98, 34.90),
    '始平郡': ('Shiping (Xingping)', 108.49, 34.30), '新平郡': ('Xinping (Binzhou)', 108.08, 35.05),
    '金城郡': ('Jincheng (Yuzhong)', 104.12, 35.85), '西平郡': ('Xiping (Xining)', 101.78, 36.62),
    '武威郡': ('Wuwei', 102.64, 37.93), '張掖郡': ('Zhangye', 100.45, 38.93),
    '西郡': ('Xi commandery (Shandan)', 101.30, 38.65), '酒泉郡': ('Jiuquan', 98.50, 39.74),
    '敦煌郡': ('Dunhuang', 94.66, 40.14), '西海郡': ('Xihai (Ejin)', 101.10, 41.90),
    '隴西郡': ('Longxi', 104.63, 35.00), '南安郡': ("Nan'an (Longxi)", 104.80, 34.90),
    '天水郡': ('Tianshui', 105.72, 34.58), '略陽郡': ('Lüeyang (Maiji)', 105.80, 34.70),
    '武都郡': ('Wudu (Cheng county)', 105.65, 33.75), '陰平郡': ('Yinping (Wen county)', 104.68, 32.95),
    '漢中郡': ('Hanzhong', 107.03, 33.07), '梓潼郡': ('Zitong', 105.17, 31.64),
    '廣漢郡': ('Guanghan (Shehong)', 105.35, 30.80), '新都郡': ('Xindu (Guanghan)', 104.28, 30.98),
    '涪陵郡': ('Fuling (Pengshui)', 108.17, 29.30), '巴郡': ('Ba commandery (Chongqing)', 106.58, 29.56),
    '巴西郡': ('Baxi (Langzhong)', 105.97, 31.58), '巴東郡': ('Badong (Fengjie)', 109.47, 31.02),
    '蜀郡': ('Shu commandery (Chengdu)', 104.07, 30.66), '犍為郡': ('Qianwei (Pengshan)', 103.87, 30.20),
    '汶山郡': ('Wenshan (Mao county)', 103.85, 31.68), '漢嘉郡': ('Hanjia (Lushan)', 102.92, 30.15),
    '江陽郡': ('Jiangyang (Luzhou)', 105.44, 28.87), '朱提郡': ('Zhuti (Zhaotong)', 103.72, 27.34),
    '越巂郡': ('Yuexi (Huili)', 102.25, 26.65), '雲南郡': ('Yunnan (Xiangyun)', 100.60, 25.48),
    '建寧郡': ('Jianning (Qujing)', 103.80, 25.50), '永昌郡': ('Yongchang (Baoshan)', 99.17, 25.12),
    '齊國': ('Qi kingdom (Linzi)', 118.35, 36.87), '濟南郡': ('Jinan', 117.30, 36.70),
    '樂安國': ("Le'an (Gaoqing)", 117.95, 37.05), '城陽郡': ('Chengyang (Ju county)', 118.83, 35.58),
    '東萊國': ('Donglai (Laizhou)', 119.94, 37.18), '長廣郡': ('Changguang (Qingdao)', 120.39, 36.30),
    '北海郡': ('Beihai (Weifang)', 119.05, 36.65), '彭城國': ('Pengcheng (Xuzhou)', 117.18, 34.26),
    '下邳國': ('Xiapi (Pizhou)', 117.95, 34.08), '東海郡': ('Donghai (Tancheng)', 118.35, 34.61),
    '琅邪國': ('Langya (Linyi)', 118.35, 35.10), '東莞郡': ('Dongguan (Yishui)', 118.63, 35.79),
    '廣陵郡': ('Guangling (Yangzhou)', 119.43, 32.40), '臨淮郡': ('Linhuai (Xuyi)', 118.52, 33.00),
    '蘭陵郡': ('Lanling', 117.85, 34.75), '淮陵郡': ('Huailing (Xuyi)', 118.40, 33.10),
    '江夏郡': ('Jiangxia (Yunmeng)', 113.75, 31.02), '南郡': ('Nan commandery (Jiangling)', 112.19, 30.35),
    '襄陽郡': ('Xiangyang', 112.14, 32.02), '南陽國': ('Nanyang', 112.53, 33.00),
    '順陽郡': ('Shunyang (Laohekou)', 111.62, 32.45), '義陽郡': ('Yiyang (Xinye)', 112.36, 32.52),
    '新城郡': ('Xincheng (Fang county)', 110.73, 32.05), '魏興郡': ('Weixing (Ankang)', 109.03, 32.69),
    '上庸郡': ('Shangyong (Zhushan)', 110.25, 32.20), '建平郡': ('Jianping (Wushan)', 109.88, 31.07),
    '宜都郡': ('Yidu (Yichang)', 111.29, 30.70), '南平郡': ("Nanping (Gong'an)", 112.23, 30.06),
    '武陵郡': ('Wuling (Changde)', 111.69, 29.03), '天門郡': ('Tianmen (Cili)', 111.18, 29.43),
    '長沙郡': ('Changsha', 112.98, 28.20), '衡陽郡': ('Hengyang (Xiangtan)', 112.75, 27.75),
    '湘東郡': ('Xiangdong (Hengyang)', 112.62, 26.90), '零陵郡': ('Lingling (Yongzhou)', 111.61, 26.22),
    '邵陵郡': ('Shaoling (Shaoyang)', 111.47, 27.24), '桂陽郡': ('Guiyang (Chenzhou)', 113.02, 25.79),
    '武昌郡': ('Wuchang (Ezhou)', 114.89, 30.39), '安成郡': ('Ancheng (Anfu)', 114.65, 27.35),
    '西陽國': ('Xiyang (Huanggang)', 114.95, 30.50),
    '丹陽郡': ('Danyang (Nanjing)', 118.78, 32.05), '宣城郡': ('Xuancheng', 118.76, 30.95),
    '淮南郡': ('Huainan (Shou county)', 116.79, 32.57), '廬江郡': ('Lujiang', 117.25, 31.25),
    '毗陵郡': ('Piling (Changzhou)', 119.97, 31.81), '吳郡': ('Wu commandery (Suzhou)', 120.62, 31.31),
    '吳興郡': ('Wuxing (Huzhou)', 120.09, 30.89), '會稽郡': ('Kuaiji (Shaoxing)', 120.58, 30.00),
    '東陽郡': ('Dongyang (Jinhua)', 119.65, 29.08), '新安郡': ("Xin'an (Chun'an)", 119.04, 29.61),
    '臨海郡': ('Linhai (Taizhou)', 121.40, 28.75), '建安郡': ("Jian'an (Jian'ou)", 118.32, 27.05),
    '晉安郡': ("Jin'an (Fuzhou)", 119.30, 26.08), '豫章郡': ('Yuzhang (Nanchang)', 115.89, 28.68),
    '臨川郡': ('Linchuan (Fuzhou in Jiangxi)', 116.36, 27.95), '鄱陽郡': ('Poyang', 116.68, 29.00),
    '廬陵郡': ("Luling (Ji'an)", 114.98, 27.10), '南康郡': ('Nankang (Ganzhou)', 114.93, 25.83),
    '永嘉郡': ('Yongjia (Wenzhou)', 120.65, 28.02), '尋陽郡': ('Xunyang (Jiujiang)', 115.98, 29.70),
    '義興郡': ('Yixing', 119.82, 31.36),
    '合浦郡': ('Hepu', 109.20, 21.66), '交趾郡': ('Jiaozhi (Bac Ninh)', 106.07, 21.05, 'VN'),
    '九真郡': ('Jiuzhen (Thanh Hoa)', 105.78, 19.81, 'VN'), '九德郡': ('Jiude (Vinh)', 105.68, 18.67, 'VN'),
    '日南郡': ('Rinan (Hue)', 107.58, 16.46, 'VN'), '南海郡': ('Nanhai (Guangzhou)', 113.27, 23.13),
    '臨賀郡': ('Linhe (Hezhou)', 111.55, 24.42), '始安郡': ("Shi'an (Guilin)", 110.29, 25.27),
    '始興郡': ('Shixing (Shaoguan)', 113.60, 24.81), '蒼梧郡': ('Cangwu (Wuzhou)', 111.28, 23.48),
    '鬱林郡': ('Yulin (Guigang)', 109.60, 23.10), '桂林郡': ('Guilin (Liuzhou)', 109.40, 24.33),
}
# the provinces at their middle (the Eastern Jin's Yang, without Jiang)
PROVINCE = {'司': ('Si province', 112.8, 35.2), '兗': ('Yan province', 116.0, 35.5),
            '豫': ('Yu province', 115.0, 33.5), '冀': ('Ji province', 115.8, 37.8),
            '幽': ('You province', 116.8, 40.0), '平': ('Ping province', 122.5, 41.5),
            '并': ('Bing province', 112.5, 38.0), '雍': ('Yong province', 108.6, 34.6),
            '涼': ('Liang province (Hexi)', 101.5, 38.3), '秦': ('Qin province', 105.3, 34.6),
            '梁': ('Liang province (Hanzhong)', 106.8, 31.6), '益': ('Yi province', 104.0, 30.2),
            '寧': ('Ning province', 102.5, 25.0), '青': ('Qing province', 118.5, 36.8),
            '徐': ('Xu province', 118.0, 34.2), '荊': ('Jing province', 112.3, 29.8),
            '揚': ('Yang province', 119.3, 30.6), '江': ('Jiang province', 115.8, 27.5),
            '湘': ('Xiang province', 112.5, 27.3), '交': ('Jiao province', 105.9, 20.8, 'VN'),
            '廣': ('Guang province', 112.5, 23.3)}
PROV_CH = ''.join(PROVINCE)
# two provinces without 、 (荊徐大水)
PAIRS = ('荊徐', '秦雍', '荊豫', '司兗', '荊揚', '兗豫', '青徐', '幽冀', '梁益', '司冀', '荊湘')
REGION = {'關中': ('Guanzhong (the Wei valley)', 108.9, 34.4), '江東': ('Jiangdong (the lower Yangtze)', 119.5, 31.2),
          '淮北': ('the north of the Huai', 117.5, 33.6), '沔中': ('the middle Han river (Mianzhong)', 112.3, 31.8),
          '三吳': ('the three Wu commanderies', 120.3, 30.6), '吳界': ('the lands of Wu (Suzhou)', 120.62, 31.31),
          '冀方': ('Ji province', 115.8, 37.8), '江西': ('the commanderies of Yang west of the Yangtze', 117.3, 31.7)}
# the capital, and its arsenal, temple, altars, pontoon bridge (大航) and imperial way (御道)
CAPITAL = ('京都', '京師', '京邑', '都下', '畿內', '京城', '武庫', '太廟', '大社', '太社', '北郊', '大航', '御道')
# towns the treatise names without their commandery
TOWNS = {'建鄴': ('Jianye (Nanjing)', 118.78, 32.05), '建業': ('Jianye (Nanjing)', 118.78, 32.05),
         '建康': ('Jiankang (Nanjing)', 118.78, 32.05), '江陵': ('Jiangling (Jingzhou)', 112.19, 30.35),
         '壽春': ('Shouchun (Shou county)', 116.79, 32.57), '成都': ('Chengdu', 104.07, 30.66),
         '長安': ("Chang'an (Xi'an)", 108.88, 34.30), '洛陽': ('Luoyang', 112.62, 34.72),
         '柴桑': ('Chaisang (Jiujiang)', 115.92, 29.65), '上虞': ('Shangyu', 120.87, 30.03),
         '溧陽': ('Liyang', 119.48, 31.42), '海鹽': ('Haiyan', 120.95, 30.52),
         '山陰': ('Shanyin (Shaoxing)', 120.58, 30.00), '余姚': ('Yuyao', 121.15, 30.04),
         '茶陵': ('Chaling', 113.54, 26.79), '鄄城': ('Juancheng', 115.51, 35.56), '句容': ('Jurong', 119.17, 31.95),
         '故鄣': ('Guzhang (Anji)', 119.60, 30.70), '寧國': ('Ningguo', 118.98, 30.63),
         '蕩陰': ('Dangyin (Tangyin)', 114.35, 35.92), '合鄉': ('Hexiang (Tengzhou)', 117.25, 35.00),
         '居庸': ('Juyong (Yanqing)', 115.97, 40.46), '華陰': ('Huayin', 110.08, 34.57),
         '饒安': ("Rao'an (Yanshan)", 117.13, 38.00), '東光': ('Dongguang', 116.54, 37.89),
         '安陵': ('Anling (Wuqiao)', 116.40, 37.75), '襄平': ('Xiangping (Liaoyang)', 123.17, 41.27),
         '西陵': ('Xiling (Yichang)', 111.29, 30.70), '盱眙': ('Xuyi', 118.52, 33.00), '臨淄': ('Linzi', 118.30, 36.82),
         '不其': ('Buqi (Qingdao)', 120.39, 36.30), '梁鄒': ('Liangzou (Zouping)', 117.72, 37.05),
         '臨沂': ('Linyi', 118.38, 35.20), '易城': ('Yicheng (Xiong county)', 116.10, 39.00),
         '北新城': ('Beixincheng (Xushui)', 115.55, 39.00), '醴陵': ('Liling', 113.50, 27.65),
         '龍陽': ('Longyang (Hanshou)', 111.97, 28.90), '臨漳': ('Linzhang (Ye)', 114.37, 36.33),
         '鄴城': ('Ye', 114.37, 36.33), '京口': ('Jingkou (Zhenjiang)', 119.45, 32.20),
         '吳城': ('Wu (Suzhou)', 120.62, 31.31), '堂邑': ('Tangyi (Luhe)', 118.83, 32.35),
         '當陽': ('Dangyang', 111.79, 30.82), '番禺': ('Panyu (Guangzhou)', 113.27, 23.13),
         '成固': ('Chenggu', 107.33, 33.16)}
# landmarks, and names read in one place only (常山崩: the mountain, not the commandery; 沛及蕩陰: 沛國)
LANDMARK = [(r'石頭', ('Shitou, the fort of Jiankang (Nanjing)', 118.74, 32.06)),
            (r'(?:伊|洛)、?(?:伊|洛)', ('the Yi and the Luo at Luoyang', 112.62, 34.68)),
            (r'常山(?=崩)', ('Mount Heng (Changshan)', 114.45, 38.95)), (r'泰山(?=崩)', ('Mount Tai', 117.10, 36.26)),
            (r'太行山', ('the Taihang mountains', 113.5, 36.2)), (r'祁山', ('Qishan (Li county)', 105.17, 34.12)),
            (r'廬山', ('Mount Lu (Lushan)', 116.0, 29.55)), (r'仇池', ('Qiuchi (Xihe)', 105.55, 33.85)),
            (r'浩亹', ('Gaomen (by the Datong river)', 102.85, 36.35)),
            (r'蜀(?=地震)', ('Shu (Sichuan)', 104.3, 30.6)), (r'沛(?=及)', ('Pei kingdom (Huaibei)', 116.80, 33.95)),
            (r'石季龍太武殿', ("the Taiwu hall of Shi Hu's palace at Ye", 114.37, 36.33))]
LANDMARK_REGION = {'the Taihang mountains', 'Shu (Sichuan)'}
# a commandery's name before these is a title (成都王, 會稽太守), not a place
TITLE = r'(?:王|公|侯|尹|太守|內史|刺史|太妃|世子|郡守|人(?!相食|多|饑|餓))'
# words that are not places here: the emperor's whereabouts (帝在平陽), where Huan Xuan fled (敗歸江陵), the storm
# of Hejian beside the frost of five commanderies it does not name (河間暴風寒冰，郡國五隕霜)
BLANK = [r'帝在' + CJK + '{2}', r'敗歸江陵', r'河間暴風寒冰']
# a place the sentence before names: the fire of Guangzhou in 404 (三年，盧循攻略廣州…其十月壬戌夜，火起)
HAND = {'其十月壬戌夜，火起。': ('番禺', '三年，盧循攻略廣州，刺史吳隱之閉城固守。', 'Guangzhou (廣州)')}
STEM_STOP = set()
COUNT = '[一二三四五六七八九十百]'


def km(a, b):
    return S.km(a, b)


class Gazetteer:
    def __init__(self):
        self.today = S.load_units()
        self.units = [u for u in geography() + EXTRA]
        self.how = collections.Counter()
        self.missed = collections.Counter()
        self.keys = collections.defaultdict(list)
        for u in self.units:
            hand = SEATS.get(u['name'])
            if not hand:
                self.missed['unit with no seat: ' + u['name']] += 1
                continue
            u['en'], u['lon'], u['lat'] = hand[:3]
            u['cc'] = hand[3] if len(hand) > 3 else 'CN'
            stem = re.sub(r'(?:郡|國)$', '', u['name'])
            forms = [u['name'], stem + '郡', stem + '國'] + ([stem] if len(stem) >= 2 and stem not in STEM_STOP else [])
            for f in forms:
                if u not in self.keys[f]:
                    self.keys[f].append(u)
        for k, v in ALIAS.items():
            u = next(x for x in self.units if x['name'] == v)
            self.keys[k].append(u)
        words = ([(w, 'capital') for w in CAPITAL] + [(w, 'region') for w in REGION] +
                 [(p + '州', 'province') for p in PROV_CH] + [(k, 'unit') for k in self.keys] +
                 [(t, 'town') for t in TOWNS])
        self.kind_of = {}
        for w, k in words:
            self.kind_of.setdefault(w, k)
        lm = '|'.join(f'(?P<lm{i}>{p})' for i, (p, _) in enumerate(LANDMARK))
        plist = (r'(?P<plist>(?:[' + PROV_CH + r']、)+[' + PROV_CH + r'](?=' + COUNT + r'*州|郡國|' + CJK +
                 r')|' + '|'.join(PAIRS) + r')')
        lit = '|'.join(re.escape(w) for w in sorted(self.kind_of, key=len, reverse=True))
        self.scan = re.compile(lm + '|' + plist + r'|(?P<word>' + lit + r')|(?P<county>' + CJK + r'{1,3}縣)')
        self.blank = re.compile('|'.join(BLANK) + r'|(?:' + ERA_RE + r')(?:' + r'[元' + NUMS + r']+年|初|中|末)')

    # ------------------------------------------------------------ sites
    def site(self, en, lon, lat, kind, zh, cc='CN', **kw):
        return dict({'en': en, 'lon': lon, 'lat': lat, 'kind': kind, 'zh': zh, 'cc': cc}, **kw)

    def unit_site(self, u):
        return self.site(u['en'], u['lon'], u['lat'], 'unit', u['name'], u['cc'], unit=u)

    def has_county(self, u, c, after):
        if c in self.keys and c not in u['clist']:
            return False                                    # a commandery's name (丹陽、宣城)
        if len(c) >= 2:
            return c in u['clist'] or (not u['clist'] and c in u['cstr'])
        if u['clist']:
            return c in u['clist']
        return c in u['cstr'] and after in ('、', '，', '。', '及', '等', '縣', '')

    def county_site(self, u, c):
        short = re.sub(r' \(.*\)$', '', u['en'])
        if c in TOWNS:
            en, lon, lat = TOWNS[c]
            self.how['county: a town by hand'] += 1
            return self.site(en, lon, lat, 'county', c, u['cc'], unit=u, own=True)
        seat = u['clist'][0] if u['clist'] else u['cstr'][:2]
        if c == seat:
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
        return self.site(f'{S.pinyin(c)} county in {short}', u['lon'], u['lat'], 'county', c, u['cc'], unit=u,
                         own=False)

    def counties_after(self, u, text, p):
        """The counties of u written right after it (丹陽建鄴, 弘農湖、華陰, 長沙之攸), and where they end."""
        out = []
        if text[p:p + 1] == '之':
            p += 1
        while True:
            name = None
            for n in (3, 2, 1):
                c = text[p:p + n]
                if len(c) == n and re.fullmatch(CJK + '+', c) and self.has_county(u, c, text[p + n:p + n + 1]):
                    name = c
                    break
            if not name:
                break
            out.append(self.county_site(u, name))
            p += len(name)
            if text[p:p + 1] == '縣':
                p += 1
            if text[p:p + 1] == '、' and any(self.has_county(u, text[p + 1:p + 1 + n], text[p + 1 + n:p + 2 + n])
                                             for n in (3, 2) if re.fullmatch(CJK + '+', text[p + 1:p + 1 + n])):
                p += 1
                continue
            break
        return out, p

    def sites(self, body, year, state):
        text = self.blank.sub(lambda m: '　' * len(m.group(0)), body)
        out = []
        pos = 0
        while True:
            m = self.scan.search(text, pos)
            if not m:
                break
            pos = m.end()
            if m.group('plist'):
                for ch in re.sub(r'、', '', m.group('plist')):
                    en, lon, lat = PROVINCE[ch][:3]
                    out.append(self.site(en, lon, lat, 'province', ch + '州', PROVINCE[ch][3] if len(PROVINCE[ch]) > 3
                                         else 'CN'))
                continue
            lmi = next((i for i in range(len(LANDMARK)) if m.group(f'lm{i}')), None)
            if lmi is not None:
                en, lon, lat = LANDMARK[lmi][1]
                out.append(self.site(en, lon, lat, 'region' if en in LANDMARK_REGION else 'landmark', m.group(0)))
                continue
            if m.group('county'):
                w = m.group('county')[:-1]
                for i in range(len(w)):
                    c = w[i:]
                    us = [u for u in self.units if 'en' in u and (c in u['clist'] or
                                                                  (not u['clist'] and len(c) >= 2 and c in u['cstr']))]
                    if c in TOWNS or us:
                        if c in TOWNS:
                            en, lon, lat = TOWNS[c]
                            out.append(self.site(en, lon, lat, 'county', c, own=True))
                        else:
                            if len(us) > 1:
                                self.missed[f'county of several commanderies: {c}'] += 1
                            out.append(self.county_site(us[0], c))
                        break
                else:
                    if not re.match(r'^(?:等|近海|諸|屬)?[' + NUMS + r']*$', w):
                        self.missed['county not in the gazetteer: ' + w] += 1
                continue
            w = m.group('word')
            if re.match(TITLE, text[pos:pos + 3]) and self.kind_of[w] in ('unit', 'town'):
                continue
            kind = self.kind_of[w]
            if kind == 'capital':
                en, lon, lat = capital_at(year, state)
                out.append(self.site(en, lon, lat, 'capital', w))
            elif kind == 'region':
                en, lon, lat = REGION[w]
                out.append(self.site(en, lon, lat, 'region', w))
            elif kind == 'town':
                en, lon, lat = TOWNS[w]
                out.append(self.site(en, lon, lat, 'county', w, own=True))
            elif kind == 'province':
                nxt = self.scan.search(text, pos)
                gap = text[pos:nxt.start()] if nxt else None
                if nxt and gap in ('', '之') and (nxt.group('word') and self.kind_of[nxt.group('word')] in
                                                   ('unit', 'region', 'town') or nxt.group('county')):
                    continue                              # 荊州之長沙, 揚州江西諸郡: a head
                ch = w[0]
                en, lon, lat = PROVINCE[ch][:3]
                out.append(self.site(en, lon, lat, 'province', w, PROVINCE[ch][3] if len(PROVINCE[ch]) > 3 else 'CN'))
            else:
                u = self.keys[w][0]
                cs, p2 = self.counties_after(u, text, pos)
                if cs:
                    out += cs
                    pos = p2
                    continue
                out.append(self.unit_site(u))
                # its counties after 、 (會稽、余姚), when they are not commanderies' names
                while text[pos:pos + 1] == '、':
                    c = next((text[pos + 1:pos + 1 + n] for n in (3, 2)
                              if re.fullmatch(CJK + '+', text[pos + 1:pos + 1 + n]) and
                              text[pos + 1:pos + 1 + n] not in self.kind_of and
                              self.has_county(u, text[pos + 1:pos + 1 + n], '')), None)
                    if not c:
                        break
                    out.append(self.county_site(u, c))
                    pos += 1 + len(c)
        uniq = []
        for s in out:                       # one place told twice (濤水入石頭，毀大航: Shitou and the capital's bridge)
            if not any(km((s['lon'], s['lat']), (x['lon'], x['lat'])) < 8 for x in uniq):
                uniq.append(s)
        return uniq


# ---------------------------------------------------------------- the sentences
SECTIONS = {'火': (('fire',), 'the fires (火不炎上)'), '土': (('famine',), 'the failed harvests (稼穡不成)'),
            '水': (('floods',), 'the floods (水不潤下)'), '敬用五事': (('rains', 'floods'), 'the constant rains (恆雨)'),
            '言之不從，是謂不乂': (('drought', 'famine', 'epidemic', 'locusts'), 'the droughts (恆陽)'),
            '聽之不聰，是謂不謀': (('hail', 'frost', 'snow'), 'the cold, the frost and the hail (恆寒)'),
            '蝗蟲': (('locusts', 'famine'), 'the locusts (蝗蟲)'), '庶徵恆風': (('a storm',), 'the winds (恆風)'),
            '臝蟲之孽': (('crop pests', 'rodents'), 'the crop pests (臝蟲之孽)'),
            '地震': (('earthquake',), 'the earthquakes (地震)'),
            '山崩地陷裂': (('landslides',), 'the landslides (山崩地陷裂)'),
            '赤眚赤祥': (('earthquake',), 'the red omens (赤眚赤祥)'),
            '黃眚黃祥': (('a storm',), 'the yellow omens (黃眚黃祥)'), '青祥': (('a storm',), 'the green omens (青祥)')}
WORDS = dict(S.WORDS)
WORDS['fire'] = (S.WORDS['fire'][0], S.WORDS['fire'][1] + r'|蕩盡|焚蕩', S.WORDS['fire'][2])
WORDS['floods'] = (S.WORDS['floods'][0], S.WORDS['floods'][1], (S.WORDS['floods'][2] or '') + r'|井')
WORDS['locusts'] = (S.WORDS['locusts'][0] + r'|螽', S.WORDS['locusts'][1], S.WORDS['locusts'][2])
# a wind that blew a man's robe or carriage canopy away is an omen of him (飄風飛其䡟輗蓋), not a storm
WORDS['a storm'] = (S.WORDS['a storm'][0], S.WORDS['a storm'][1], S.WORDS['a storm'][2] + r'|䡟|朝服|幃蓋')
# a landslide: of a mountain or a cliff, or the ground's sinking or splitting that did harm or was measured
WORDS['landslides'] = (r'山[^，。；]{0,4}崩|崩[^，。；]{0,2}山|(?:崖|岸)[^，。；]{0,2}(?:崩|隕)|地(?:陷|裂|坼|墜)|'
                       r'地[^，。；]{0,2}(?:陷|裂|坼)',
                       r'山|崖|岸|死|殺|壞|壓|水出|[廣長方深][^，。；]{0,3}[丈里尺]',
                       r'廟|陵崩|門|墉|齋|柱|馬足|殿前')
NOUN = dict(S.NOUN)
EN_WORDS = dict(S.EN_WORDS)
MONTH = S.MONTH
DATE_TOKEN = (r'(?:(?P<era>' + ERA_RE + r')?(?P<year>元|[' + NUMS + r']+)年|(?P<era2>' + ERA_RE +
              r')(?P<when>初|中|末)|(?P<this>是歲|是年|是月|是日|是夕|是夜|其明年|明年|翌日|是春|是夏|是秋|是冬|其年|其月|'
              r'其日|其(?=閏?(?:正|十一|十二|十|[一二三四五六七八九])月))|(?P<month>' + MONTH +
              r')|(?P<season>[春夏秋冬])(?![^，。、]{0,3}[州郡國縣])|(?P<day>[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]'
              r'(?:朔|晦)?|朔|晦)|(?:初|上|中|下)旬|旬有' + CJK + r'{1,2}日|夜|晝|日)')
DATE_RE = re.compile(r'^(?:(?:' + DATE_TOKEN + r')[、，]?)+')
# a sentence of comment, not of record (undated ones only: a dated one tells a disaster or nothing)
COMMENT = (r'是時|之應|之罰|之咎|之象|之妖|之徵|之異|其應|是應|陰氣|陰勝|陰盛|陽失|天戒|干寶|京房|劉向|劉歆|董仲舒|班固|'
           r'說曰|茲謂|厥|《|「|」|『|』|案|^此|^初|^故|^其後|^後|^然|^蓋|^又，|^一曰|^或曰|^及|^至|^漢|^昔|^春秋|^魯|^周')
# where a dated sentence turns to comment (太行山崩，此魏亡之徵也; 王敦有石頭之變…故旱尤甚也)
CUT = r'，(?=此|是時|是其|是為|故(?!鄣)|蓋|天戒|干寶|京房)'
REALM = r'天下|四方|郡國|州郡|諸州|列郡|闔境'
REALM_KINDS = ('drought', 'famine', 'floods', 'locusts', 'epidemic')


def harmful(kind, body):
    words, harm, undo = WORDS[kind]
    if not re.search(words, body):
        return False
    if undo and re.search(undo, body):
        return False
    return not harm or bool(re.search(harm, body))


def sections(vol):
    """(heading, [paragraphs]) of a volume."""
    out = [(None, [])]
    for line in clean(page(vol)).split('\n'):
        line = line.strip()
        h = re.match(r'^=+\s*([^=]+?)\s*=+$', line)
        if h:
            out.append((h.group(1), []))
        elif line and not line.startswith(('{{', '|', '}}', '__')):
            out[-1][1].append(line)
    return out


def clauses(p):
    out = []
    for s in re.split(r'(?<=。)(?!」)|(?<=。」)', p):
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
    """(vol, section, era, year, month, state, sentence, body, dated, paragraph) of the sections of SECTIONS."""
    pid = 0
    for vol in FIVE:
        for head, paras in sections(vol):
            if head not in SECTIONS:
                continue
            era = year = month = state = None
            for p in paras:
                pid += 1
                for sent in clauses(p):
                    rest = sent
                    r = RULER_RE.match(rest)
                    if r and DATE_RE.match(rest[r.end():]) and re.match(r'(?:' + ERA_RE + r')', rest[r.end():]):
                        state = RULERS[r.group(0)]
                        rest = rest[r.end():]
                    m = DATE_RE.match(rest)
                    dated = bool(m and m.group(0))
                    if dated:
                        for mm in re.finditer(DATE_TOKEN, m.group(0)):
                            z = mm.group('era') or mm.group('era2')
                            if z:
                                era = resolve(z, state, year)
                                if era[3] in ('wei', 'shu', 'wu', 'hz') or state in ('wei', 'shu', 'wu', 'hz', None):
                                    state = era[3]
                                month = None
                            if mm.group('year'):
                                k = S.cnum(mm.group('year'))
                                year = era[1] + k - 1 if era and k <= era[2] - era[1] + 1 else None
                                month = None
                            elif mm.group('era2'):
                                year = era[1] if mm.group('when') == '初' else None
                                month = None
                            if mm.group('this') in ('明年', '其明年') and year:
                                year += 1
                                month = None
                            if mm.group('month'):
                                month = mm.group('month')
                            if mm.group('season'):
                                month = mm.group('season')
                    yield vol, head, era, year, month, state, sent, rest[m.end():] if dated else rest, dated, pid


def year_en(era, y):
    return f'the {S.ordinal(y - era[1] + 1)} year of {ERA_EN[era[0]]}{STATE_EN[era[3]]} ({y})'


# ---------------------------------------------------------------- records
def read(gaz):
    out = []
    left = collections.Counter()
    order = 0
    last = None            # the last record's (section, sites, year, month, era)
    rows = list(sentences())
    used = set()
    for i, (vol, head, era, year, month, state, sent, body, dated, pid) in enumerate(rows):
        if i in used:
            continue
        if not dated and re.search(COMMENT, body):
            left['a comment of the treatise'] += 1
            continue
        core = re.split(CUT, body)[0]
        kinds = SECTIONS[head][0]
        kind = next((k for k in kinds if harmful(k, core)), None)
        if kind is None and dated:
            # the harm the sentences after it tell (武庫火。…一時蕩盡)
            for k in kinds:
                words, harm, undo = WORDS[k]
                if not harm or not re.search(words, core) or (undo and re.search(undo, core)):
                    continue
                more = []
                for j in range(i + 1, min(i + 4, len(rows))):
                    if rows[j][9] != pid or rows[j][8] or re.search(COMMENT, rows[j][7]):
                        break
                    more.append(j)
                    if re.search(harm, re.split(CUT, rows[j][7])[0]):
                        kind = k
                        sent += ''.join(rows[x][6] for x in more)
                        used.update(more)
                        break
                if kind:
                    break
        if kind is None:
            left['not a disaster (or no harm told)'] += 1
            continue
        if year is None:
            left["no year (an era's middle, or a year past its end)"] += 1
            continue
        again = (kind != 'earthquake' and re.match(r'^(?:又|亦|復|皆)|^' + CJK + r'{1,2}又', core) and last and
                 last[0] == head and 0 <= year - last[2] <= 3)       # 地又震: at the capital, as any quake unplaced
        note = None
        hand = next((v for k, v in HAND.items() if sent.startswith(k)), None)
        if hand:
            sites = gaz.sites(hand[0], year, state)
            sent = hand[1] + sent
            note = ('before', hand[2])
        else:
            sites = gaz.sites(core, year, state)
        if not sites:
            cap = capital_at(year, state)
            capsite = [{'en': cap[0], 'lon': cap[1], 'lat': cap[2], 'kind': 'capital', 'zh': '', 'cc': 'CN'}]
            n = re.search(r'郡國(' + COUNT + r'+)', core)
            if again:
                sites = [dict(s) for s in last[1]]
                note = ('again', last[2], last[3], last[4])
            elif kind == 'earthquake':
                sites = capsite
                note = ('noplace', cap[0])
            elif n and kind in REALM_KINDS:
                sites = [dict(capsite[0], kind='count')]
                note = ('count', S.cnum(n.group(1)), cap[0])
            elif re.search(REALM, core) and kind in REALM_KINDS:
                sites = [dict(capsite[0], kind='realm')]
                note = ('realm', cap[0])
            else:
                left['no place we can tell'] += 1
                gaz.missed['no place: ' + core[:24]] += 1
                continue
        last = (head, sites, year, month, era)
        cs = S.clusters(sites, 400 if kind == 'earthquake' else 150)
        for k, c in enumerate(cs):
            order += 1
            out.append({'vol': vol, 'head': head, 'kind': kind, 'era': era, 'y': year, 'month': month, 'sent': sent,
                        'sites': c, 'others': [s for j, cc in enumerate(cs) if j != k for s in cc], 'note': note,
                        'order': order})
    return out, left


def load_known(data):
    """{year: [(label, lon, lat)]} of our disasters and epidemics in East Asia, 215 to 425 (but ours, tp1l…)."""
    known = collections.defaultdict(list)
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < 215 or int(m.group(1)) > 425:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []):
            if re.match(r'tp1l\d+x\d+$', str(e.get('i', ''))):
                continue
            y, lo, la = e.get('y'), e.get('lo'), e.get('la')
            if y is None or lo is None or la is None or not 215 <= y <= 425:
                continue
            if 85 <= lo <= 135 and 15 <= la <= 52 and e.get('t') in ('disaster', 'epidemic'):
                known[y].append((e.get('l', ''), lo, la))
    return known


def known_as(r, known):
    a = (r['sites'][0]['lon'], r['sites'][0]['lat'])
    for label, lo, la in known.get(r['y'], ()):
        most = 300 if r['kind'] == 'earthquake' else 150
        if re.search(EN_WORDS[r['kind']], label, re.I) and km(a, (lo, la)) <= most:
            return label
    return None


def place_note(c, s0):
    if s0['kind'] == 'province':
        return f" It names a province, {s0['en']}: the map puts it at its middle."
    if s0['kind'] == 'region':
        return f" It names a region, {s0['en']}: the map puts it at its middle."
    if s0['kind'] == 'county' and not s0.get('own', True):
        return f" The map puts it at the seat of {s0['unit']['en']}, the commandery it was under."
    if s0['kind'] == 'unit':
        return " The map puts it at the commandery's seat."
    return ''


def record(r, n, folded):
    c = r['sites']
    s0 = c[0]
    when = year_en(r['era'], r['y']) + (', ' + S.month_en(r['month']) if r['month'] else '')
    noun = NOUN[r['kind']]
    if r['kind'] == 'famine' and not re.search(r'饑|飢|乏食|艱食|餓|相食|殍|饉|歉|民流', r['sent']):
        noun = 'Failed harvests'
    note = r['note']
    if s0['kind'] == 'capital' and len(c) == 1:
        label = f"{noun} in {s0['en']}"
    elif s0['kind'] == 'realm':
        label = f"{noun} across the realm"
    elif s0['kind'] == 'count':
        label = f"{noun} in {note[1]} commanderies"
    else:
        label = f"{noun} in {S.names_en(c, 4)}"
    d = (f"Recorded in the Book of Jin (晉書), the treatise of the Five Elements (五行志), among "
         f"{SECTIONS[r['head']][1]}: {when}: {S.quote_of(r['sent'])}.")
    if note and note[0] == 'before':
        d += f" It names no place: the sentence before names {note[1]}, and the map puts it at {s0['en']}."
    elif note and note[0] == 'again':
        d += (f" It names no place: it follows the treatise's record for {S.names_en(c, 4)} "
              f"({year_en(note[3], note[1])}{', ' + S.month_en(note[2]) if note[2] else ''}), and the map puts it "
              f"there.")
    elif note and note[0] == 'noplace':
        d += f" It names no place: the map puts it at {note[1]}."
    elif note and note[0] == 'realm':
        d += f" It tells of the whole realm: the map puts it at {note[1]}."
    elif note and note[0] == 'count':
        d += (f" It names no place, only how many commanderies and kingdoms had it: the map puts it at "
              f"{note[2]}.")
    else:
        d += place_note(c, s0)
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
    return {'i': f"tp1l{r['y']}x{n}", 'l': label, 'y': r['y'],
            't': 'epidemic' if r['kind'] == 'epidemic' else 'disaster',
            's': 1, 'src': link(r['vol']), 'srcn': f"Book of Jin, treatise of the Five Elements (vol. {int(r['vol'])})",
            'ds': 'public domain', 'd': d, 'lo': round(s0['lon'], 3), 'la': round(s0['lat'], 3), 'ap': 1,
            'mc': s0.get('cc') or 'CN'}


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else os.path.join(TOOLS, '..', 'data')
    out_path = args[args.index('--out') + 1] if '--out' in args else os.path.join(TOOLS, 'curated', 'added',
                                                                                 'jinshu_wuxing.json')
    S.load_trad()
    for a, b in S.TRAD.items():
        S.TRAD_BACK.setdefault(b, a)
    gaz = Gazetteer()
    recs, left = read(gaz)
    log('places:', dict(gaz.how))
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
    for k, v in gaz.missed.most_common():
        if not k.startswith('unit with no seat'):
            log(f'missed: {v} × {k}')
    log(f"the treatise of geography: {sum(1 for k in gaz.missed if k.startswith('unit with no seat'))} commanderies "
        f"with no seat (none of them named in the treatise of the Five Elements)")
    for d in dropped:
        log('known:', *d)
    log(f'{len(recs)} records before folding; {len(events)} written; {len(dropped)} already in our events')
    log(' '.join(f'{k}:{v}' for k, v in by.most_common()))
    obj = {'source': ('the Book of Jin (晉書), the treatise of the Five Elements (五行志), the punctuated text of '
                      'Wikisource (public domain), ' + 'https://zh.wikisource.org/wiki/' +
                      urllib.parse.quote(BOOK.replace(' ', '_')) + ', as tools/jinshu_wuxing.py reads it'),
           'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    log('wrote', out_path)


if __name__ == '__main__':
    main()
