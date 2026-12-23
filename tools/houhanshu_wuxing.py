#!/usr/bin/env python3
"""Disasters of 25 to 220 in China from the treatise of the Five Elements (五行志, volumes 103 to 107 of Wikisource's
punctuated edition, the 志 13 to 17) of the Book of the Later Han (後漢書), placed by the commanderies and counties of
its treatise of the commanderies (郡國志, volumes 109 to 113).  The treatises are Sima Biao's (司馬彪, 續漢書), joined
to Fan Ye's annals; the text is the punctuated one of Wikisource (維基文庫點校本, public domain), read without Liu
Zhao's notes (劉昭注, {{*|…}}), which quote other books, and without the collation notes (校勘記).

What it reads.  The treatise tells of long rains and droughts (五行一), fires (五行二), floods, the cold, hail and
locusts (五行三), earthquakes, the ground's splitting and mountains' falling, winds and crop pests (五行四) and
epidemics (五行五).  A sentence is read as a disaster of the kinds of its volume (KINDS) when the words of its kind
are in it and, for the cold, rains, storms and fires, the harm it did (S.WORDS, as for the Song History, and a fire
that killed); a dated sentence whose harm is told in the undated sentences after it, in its paragraph, takes them
with it, and an undated sentence after it that tells more of the same disaster, with no place of its own (凡百八十
地震), goes into its quote.  Undated sentences of comment (是時…, 京房《易傳》曰…) are not records, nor is a
sentence dated only by its day that comes after one (丙午地震，於是太后乃出巴: the comment telling again of a
quake), and a dated sentence is cut where it turns to comment (CUT).  An undated record quotes the sentence before
it that dates it (永和元年秋七月。偃師蝗。), unless that one made a record of its own.

Dates: the eras of the Later Han (ERAS: one dynasty, no era name twice); one fire the treatise dates only 建武中 is
dated by what it tells (YEAR_HAND), and says so.  The capital is Luoyang, Chang'an in 190-195 and Xu (Xuchang) from
196.

Places: the commanderies and kingdoms of the treatise of the commanderies, at their seats, the first county it lists
(凡縣名先書者，郡所治也), set by hand (SEATS: the seat's place today, as the historical atlases give it); a county
written after its commandery (河東楊, 右扶風雍) or with 縣 (潞縣) at its place by hand (COUNTY_AT), at today's county
of the name within 160 km of the seat (Wikidata) or else at the seat, which the record says; towns, landmarks and
regions the treatise names alone (TOWNS, LANDMARK, REGION: the Han river at Xiangyang, which the record says); the
provinces (司隸、荊、豫、兗、冀部; 冀州) at their middle; and the capital, named or by its palaces (南宮, 德陽殿).
Commanderies' names before a title (山陽王, 漁陽太守, 山陽君) are not places.  The treatise writes most of its
disasters at the capital (京都) or in so many commanderies and kingdoms (郡國十八地震) or provinces (七州蝗):
those it counts but does not name are put at the capital and say so, of any kind (the Book of Jin's tool does so
for a few kinds only), and a count beside named places (京都、郡國四十二地震) is told in the record; a sentence of
the commanderies at large (郡國蝗) is put at the capital as the realm's; one that names no place is left out, but
an earthquake, put at the capital as felt there.

Records: a sentence's sites are clustered (S.clusters: 150 km, an earthquake's 400 km) and each cluster is a record,
which names the others; records of the same year, kind and first place (the capital, or the same count) are folded
into one.  One that one of our events already tells is left out: the same kind and year (or the year before, when
it says 去年) within 150 km, an earthquake's 300 km, 200 km more for a province's middle; and an earthquake told
without a place, of a year of which we have one.

Output: tools/curated/added/houhanshu_wuxing.json, ids tp1d{year}x{n}.  Usage:
    python3 tools/houhanshu_wuxing.py --data data [--out FILE]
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
BOOK = '後漢書 (維基文庫點校本)'
FIVE = ('103', '104', '105', '106', '107')
GEO = ('109', '110', '111', '112', '113')
log = S.log
CJK = r'[\u4e00-\u9fff]'
NUMS = S.NUMS
COUNT = '[一二三四五六七八九十百]'


def title_of(vol):
    return f'{BOOK}/卷{vol}'


def page(vol):
    url = 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title_of(vol).replace(' ', '_')) + '?action=raw'
    raw = fetch(url, cache_key='early|' + title_of(vol), ext='.txt', min_gap=12.0)
    return raw.decode('utf-8') if isinstance(raw, bytes) else raw


def link(vol):
    return 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title_of(vol))


# ---------------------------------------------------------------- eras
ERAS = [('建武中元', 56, 57), ('建武', 25, 56), ('中元', 56, 57), ('永平', 58, 75), ('建初', 76, 84), ('元和', 84, 87),
        ('章和', 87, 88), ('永元', 89, 105), ('元興', 105, 105), ('延平', 106, 106), ('永初', 107, 113),
        ('元初', 114, 120), ('永寧', 120, 121), ('建光', 121, 122), ('延光', 122, 125), ('永建', 126, 132),
        ('陽嘉', 132, 135), ('永和', 136, 141), ('漢安', 142, 144), ('建康', 144, 144), ('永熹', 145, 145),
        ('永憙', 145, 145), ('永嘉', 145, 145), ('本初', 146, 146), ('建和', 147, 149), ('和平', 150, 150),
        ('元嘉', 151, 153), ('永興', 153, 154), ('永壽', 155, 158), ('延熹', 158, 167), ('永康', 167, 167),
        ('建寧', 168, 172), ('熹平', 172, 178), ('光和', 178, 184), ('中平', 184, 189), ('光熹', 189, 189),
        ('昭寧', 189, 189), ('永漢', 189, 189), ('初平', 190, 193), ('興平', 194, 195), ('建安', 196, 220),
        ('延康', 220, 220)]
ERA_EN = {'建武中元': 'Jianwu Zhongyuan', '建武': 'Jianwu', '中元': 'Zhongyuan', '永平': 'Yongping',
          '建初': 'Jianchu', '元和': 'Yuanhe', '章和': 'Zhanghe', '永元': 'Yongyuan', '元興': 'Yuanxing',
          '延平': 'Yanping', '永初': 'Yongchu', '元初': 'Yuanchu', '永寧': 'Yongning', '建光': 'Jianguang',
          '延光': 'Yanguang', '永建': 'Yongjian', '陽嘉': 'Yangjia', '永和': 'Yonghe', '漢安': "Han'an",
          '建康': 'Jiankang', '永熹': 'Yongxi', '永憙': 'Yongxi', '永嘉': 'Yongxi', '本初': 'Benchu',
          '建和': 'Jianhe', '和平': 'Heping', '元嘉': 'Yuanjia', '永興': 'Yongxing', '永壽': 'Yongshou',
          '延熹': 'Yanxi', '永康': 'Yongkang', '建寧': 'Jianning', '熹平': 'Xiping', '光和': 'Guanghe',
          '中平': 'Zhongping', '光熹': 'Guangxi', '昭寧': 'Zhaoning', '永漢': 'Yonghan', '初平': 'Chuping',
          '興平': 'Xingping', '建安': "Jian'an", '延康': 'Yankang'}
BY_NAME = {z: (z, a, b) for z, a, b in ERAS}
ERA_RE = '|'.join(sorted(BY_NAME, key=len, reverse=True))
# the emperors a sentence starts with
RULER_RE = re.compile(r'^(?:世祖|光武帝?|顯宗|明帝|肅宗|章帝|和帝|殤帝|安帝|順帝|沖帝|冲帝|質帝|桓帝|靈帝|獻帝)')


def capital_at(year):
    if 190 <= year <= 195:
        return ("the capital, Chang'an (Xi'an)", 108.88, 34.30)
    if year >= 196:
        return ('the capital, Xu (Xuchang)', 113.97, 34.11)
    return ('the capital, Luoyang', 112.62, 34.72)


# ---------------------------------------------------------------- text
# slips of the edition (巴陵 for 巴郡) and forms the conversion from simplified keeps (云中 for 雲中)
FIX = [('巴陵秦置', '巴郡秦置'), ('云中', '雲中'), ('云陽', '雲陽'), ('郁林', '鬱林'), ('〗〗', '〗'),
       ('上穀', '上谷'), ('牂柯', '牂牁'), ('虣出', '暴出'), ('畱', '留'), ('二十餘裏', '二十餘里')]


def strip_notes(raw):
    """The text without Liu Zhao's notes ({{*|…}}, which nest)."""
    out, i = [], 0
    while i < len(raw):
        if raw.startswith('{{*|', i):
            depth, i = 1, i + 4
            while i < len(raw) and depth:
                if raw.startswith('{{', i):
                    depth, i = depth + 1, i + 2
                elif raw.startswith('}}', i):
                    depth, i = depth - 1, i + 2
                else:
                    i += 1
            continue
        out.append(raw[i])
        i += 1
    return ''.join(out)


def clean(raw):
    raw = strip_notes(raw)
    raw = re.split(r'==\s*校勘記\s*==', raw)[0]
    raw = re.sub(r'<ref[^>/]*/>', '', raw)
    raw = re.sub(r'<ref[^>]*>.*?</ref>', '', raw, flags=re.S)
    raw = re.sub(r'\{\{YL\|([^}|]+)(?:\|[^}]*)?\}\}', r'\1', raw)
    raw = raw.replace('-{', '').replace('}-', '')
    raw = re.sub(r'\[\[(?:[^]|]*\|)?([^]]*)\]\]', r'\1', raw)
    raw = re.sub(r'\[[0-9A-F_]{1,4}\]', '□', raw)
    prev = None
    while prev != raw:
        prev = raw
        raw = re.sub(r'\{\{[^{}]*\}\}', '', raw)
    raw = re.sub(r'<[^>]+>', '', raw)
    raw = re.sub(r'（[^（）〔〕\n]*）', '', raw).replace('〔', '').replace('〕', '')
    raw = ''.join(S.TRAD.get(ch, ch) for ch in raw)       # the volumes Wikisource gives in simplified (104, 109)
    raw = S.norm(raw)
    for a, b in FIX:
        raw = raw.replace(a, b)
    return raw


# ---------------------------------------------------------------- the treatise of the commanderies
def geography():
    """[{'name', 'prov', 'clist', 'cstr'}] of the commanderies, kingdoms and dependent states of volumes 109 to 113,
    their counties in the treatise's order (the first is the seat).  The volumes are laid out three ways: a heading
    for each commandery with its counties in 〖〗 (109, 111) or before a comma (110, 112), or ◎ before each (113)."""
    units = []
    prov = None
    for vol in GEO:
        for line in clean(page(vol)).split('\n'):
            line = line.strip().lstrip('　 ')
            h = re.match(r'^(=+)\s*([^=]+?)\s*=+$', line)
            if h:
                if len(h.group(1)) == 2:
                    prov = h.group(2).strip()
                else:
                    units.append({'name': h.group(2).strip(), 'prov': prov, 'clist': []})
                continue
            m = re.match(r'^◎\s*(' + CJK + r'{1,5}?(?:屬國|郡(?!屬)|國|尹))', line)
            if m:
                units.append({'name': m.group(1), 'prov': prov, 'clist': []})
                continue
            if not units or re.search(COUNT + r'+城[，。]|雒陽[東西南北]|秦三川郡', line):
                continue                                     # the commandery's own line: its distance and census
            m = re.match(r'^〖([^〗]+)〗', line) or re.match(r'^(' + CJK + r'{1,4})(?:，|$)', line)
            if m:
                c = m.group(1)
                if c == '魯國' and units[-1]['name'] == '魯國':
                    c = '魯'                                 # 魯國，古奄國: the county of Lu
                units[-1]['clist'].append(c)
    for u in units:
        u['cstr'] = ''.join(u['clist'])
    return units


ALIAS = {'濟南國': '濟南', '馮翊': '左馮翊', '扶風': '右扶風', '天水': '漢陽郡', '牂柯': '牂牁郡'}
# the seats: the first county the treatise lists, at its place today (the historical atlases' seats), by hand
SEATS = {
    '河南尹': ('Henan (Luoyang)', 112.62, 34.72), '河內郡': ('Henei (Wuzhi)', 113.30, 35.05),
    '河東郡': ('Hedong (Xia county)', 111.17, 35.13), '弘農郡': ('Hongnong (Lingbao)', 110.89, 34.55),
    '京兆尹': ("Jingzhao (Chang'an, Xi'an)", 108.88, 34.30), '左馮翊': ('Zuopingyi (Gaoling)', 109.08, 34.53),
    '右扶風': ('Youfufeng (Xingping)', 108.49, 34.30),
    '潁川郡': ('Yingchuan (Yuzhou)', 113.48, 34.15), '汝南郡': ('Runan (Pingyu)', 114.62, 32.96),
    '梁國': ('Liang kingdom (Xiayi)', 116.13, 34.24), '沛國': ('Pei kingdom (Huaibei)', 116.80, 33.95),
    '陳國': ('Chen kingdom (Huaiyang)', 114.87, 33.73), '魯國': ('Lu kingdom (Qufu)', 116.99, 35.58),
    '魏郡': ('Wei commandery (Ye)', 114.37, 36.33), '鉅鹿郡': ('Julu (Ningjin)', 114.92, 37.62),
    '常山國': ('Changshan (Yuanshi)', 114.53, 37.77), '中山國': ('Zhongshan (Dingzhou)', 115.00, 38.52),
    '安平國': ('Anping (Jizhou)', 115.57, 37.55), '河間國': ('Hejian (Xian county)', 116.15, 38.15),
    '清河國': ('Qinghe (Linqing)', 115.80, 36.90), '趙國': ('Zhao kingdom (Handan)', 114.49, 36.61),
    '勃海郡': ('Bohai (Nanpi)', 116.70, 38.03),
    '陳留郡': ('Chenliu (Kaifeng)', 114.53, 34.70), '東郡': ('Dong commandery (Puyang)', 115.03, 35.70),
    '東平國': ('Dongping', 116.30, 35.95), '任城國': ('Rencheng (Jining)', 116.59, 35.41),
    '泰山郡': ("Taishan (Tai'an)", 117.23, 36.21), '濟北國': ('Jibei (Changqing)', 116.73, 36.53),
    '山陽郡': ('Shanyang (Juye)', 116.13, 35.30), '濟陰郡': ('Jiyin (Dingtao)', 115.57, 35.07),
    '東海郡': ('Donghai (Tancheng)', 118.35, 34.61), '琅邪國': ('Langya (Linyi)', 118.35, 35.10),
    '彭城國': ('Pengcheng (Xuzhou)', 117.18, 34.26), '廣陵郡': ('Guangling (Yangzhou)', 119.43, 32.40),
    '下邳國': ('Xiapi (Pizhou)', 117.97, 34.06),
    '濟南': ('Jinan (Zhangqiu)', 117.43, 36.71), '平原郡': ('Pingyuan', 116.43, 37.17),
    '樂安國': ("Le'an (Gaoqing)", 117.83, 37.10), '北海國': ('Beihai (Changle)', 118.80, 36.73),
    '東萊郡': ('Donglai (Longkou)', 120.50, 37.62), '齊國': ('Qi kingdom (Linzi)', 118.35, 36.87),
    '南陽郡': ('Nanyang', 112.53, 33.00), '南郡': ('Nan commandery (Jiangling)', 112.19, 30.35),
    '江夏郡': ('Jiangxia (Xinzhou, Wuhan)', 114.80, 30.84), '零陵郡': ('Lingling (Yongzhou)', 111.61, 26.22),
    '桂陽郡': ('Guiyang (Chenzhou)', 113.02, 25.79), '武陵郡': ('Wuling (Changde)', 111.69, 29.03),
    '長沙郡': ('Changsha', 112.98, 28.20),
    '九江郡': ('Jiujiang (Dingyuan)', 117.55, 32.60), '丹陽郡': ('Danyang (Xuancheng)', 118.76, 30.95),
    '廬江郡': ('Lujiang', 117.25, 31.25), '會稽郡': ('Kuaiji (Shaoxing)', 120.58, 30.00),
    '吳郡': ('Wu commandery (Suzhou)', 120.62, 31.31), '豫章郡': ('Yuzhang (Nanchang)', 115.89, 28.68),
    '漢中郡': ('Hanzhong', 107.03, 33.07), '巴郡': ('Ba commandery (Chongqing)', 106.58, 29.56),
    '廣漢郡': ('Guanghan', 104.28, 30.98), '蜀郡': ('Shu commandery (Chengdu)', 104.07, 30.66),
    '犍為郡': ('Qianwei (Pengshan)', 103.87, 30.20), '牂牁郡': ('Zangke (Fuquan)', 107.52, 26.69),
    '越巂郡': ('Yuexi (Xichang)', 102.26, 27.89), '益州郡': ('Yizhou commandery (Jinning)', 102.60, 24.67),
    '永昌郡': ('Yongchang (Baoshan)', 99.17, 25.12),
    '廣漢屬國': ('the Guanghan dependent state (Wen county)', 104.68, 32.95),
    '蜀郡屬國': ('the Shu dependent state (Lushan)', 102.92, 30.15),
    '犍為屬國': ('the Qianwei dependent state (Zhaotong)', 103.72, 27.34),
    '隴西郡': ('Longxi (Lintao)', 103.85, 35.38), '漢陽郡': ('Hanyang (Gangu)', 105.32, 34.75),
    '武都郡': ('Wudu (Cheng county)', 105.72, 33.75), '金城郡': ('Jincheng (Minhe)', 102.80, 36.30),
    '安定郡': ('Anding (Zhenyuan)', 107.20, 35.68), '北地郡': ('Beidi (Wuzhong)', 106.20, 37.98),
    '武威郡': ('Wuwei', 102.64, 37.93), '張掖郡': ('Zhangye', 100.45, 38.93), '酒泉郡': ('Jiuquan', 98.50, 39.74),
    '敦煌郡': ('Dunhuang', 94.66, 40.14), '張掖居延屬國': ('Juyan (Ejin)', 101.10, 41.90),
    '上黨郡': ('Shangdang (Zhangzi)', 112.88, 36.12), '太原郡': ('Taiyuan', 112.48, 37.72),
    '上郡': ('Shang commandery (Yulin)', 109.73, 38.28), '西河郡': ('Xihe (Lishi)', 111.13, 37.52),
    '五原郡': ('Wuyuan (Baotou)', 109.84, 40.58), '雲中郡': ('Yunzhong (Togtoh)', 111.19, 40.27),
    '定襄郡': ('Dingxiang (Youyu)', 112.47, 40.00), '雁門郡': ('Yanmen (Shuozhou)', 112.70, 39.30),
    '朔方郡': ('Shuofang (Dengkou)', 106.98, 40.45),
    '涿郡': ('Zhuo commandery (Zhuozhou)', 115.97, 39.49), '廣陽郡': ('Guangyang (Beijing)', 116.35, 39.89),
    '代郡': ('Dai commandery (Yanggao)', 113.78, 40.36), '上谷郡': ('Shanggu (Huailai)', 115.62, 40.35),
    '漁陽郡': ('Yuyang (Miyun)', 116.85, 40.37), '右北平郡': ('Youbeiping (Fengrun)', 118.15, 39.83),
    '遼西郡': ('Liaoxi (Yi county)', 121.10, 41.50), '遼東郡': ('Liaodong (Liaoyang)', 123.17, 41.27),
    '玄菟郡': ('Xuantu (Fushun)', 123.95, 41.88), '樂浪郡': ('Lelang (Pyongyang)', 125.75, 38.98, 'KP'),
    '遼東屬國': ('the Liaodong dependent state (Yi county)', 121.24, 41.53),
    '南海郡': ('Nanhai (Guangzhou)', 113.27, 23.13), '蒼梧郡': ('Cangwu (Wuzhou)', 111.28, 23.48),
    '鬱林郡': ('Yulin (Guiping)', 110.08, 23.39), '合浦郡': ('Hepu', 109.20, 21.66),
    '交趾郡': ('Jiaozhi (Bac Ninh)', 106.07, 21.05, 'VN'), '九真郡': ('Jiuzhen (Thanh Hoa)', 105.78, 19.81, 'VN'),
    '日南郡': ('Rinan (Quang Tri)', 107.10, 16.75, 'VN'),
}
# the provinces at their middle (司隸: the capital's province, from Chang'an to Luoyang and the Fen)
PROVINCE = {'司隸': ('the capital province (Sili)', 110.8, 34.8), '豫': ('Yu province', 115.0, 33.6),
            '冀': ('Ji province', 115.3, 37.6), '兗': ('Yan province', 116.0, 35.4),
            '徐': ('Xu province', 118.3, 33.9), '青': ('Qing province', 118.3, 36.8),
            '荊': ('Jing province', 112.3, 29.0), '揚': ('Yang province', 117.8, 29.8),
            '益': ('Yi province', 104.5, 29.0), '涼': ('Liang province', 103.0, 37.0),
            '并': ('Bing province', 111.5, 38.8), '幽': ('You province', 117.5, 40.3),
            '交': ('Jiao province', 108.5, 22.8)}
PROV_CH = ''.join(k for k in PROVINCE if len(k) == 1)
REGION = {'三輔': ('the three commanderies of the capital (Sanfu, the Wei valley)', 108.9, 34.4),
          '關中': ('Guanzhong (the Wei valley)', 108.9, 34.4)}
CAPITAL = ('京都', '京師', '京邑', '京城', '畿內', '都下',
           '南宮', '北宮', '德陽', '嘉德', '掖庭', '武庫', '雲臺', '云台')   # and the palaces of Luoyang
# towns the treatise names alone
TOWNS = {'雒陽': ('Luoyang', 112.62, 34.72), '長安': ("Chang'an (Xi'an)", 108.88, 34.30),
         '偃師': ('Yanshi', 112.79, 34.73), '緱氏': ('Goushi (Yanshi)', 112.79, 34.62),
         '望都': ('Wangdu', 115.15, 38.70), '蒲陰': ('Puyin (Shunping)', 115.13, 38.83)}
# counties the treatise names after their commandery, by hand (the single characters are never read alone)
COUNTY_AT = {'表氏': ('Biaoshi (Gaotai)', 99.60, 39.45), '易陽': ('Yiyang (Yongnian)', 114.55, 36.78),
             '秭歸': ('Zigui', 110.98, 30.83), '雍': ('Yong (Fengxiang)', 107.39, 34.52),
             '垣': ('Yuan (Yuanqu)', 111.67, 35.30), '楊': ('Yang (Hongtong)', 111.67, 36.25),
             '新城': ('Xincheng (Yichuan)', 112.43, 34.42), '閬中': ('Langzhong', 105.97, 31.58),
             '梓潼': ('Zitong', 105.17, 31.64), '朐': ('Qu (Lianyungang)', 119.13, 34.57),
             '雲陽': ('Yunyang (Chunhua)', 108.58, 34.80), '博': ("Bo (Tai'an)", 117.10, 36.15),
             '泫氏': ('Xuanshi (Gaoping)', 112.92, 35.80), '阿陽': ('Ayang (Jingning)', 105.73, 35.52),
             '成固': ('Chenggu', 107.33, 33.16), '雒陽': ('Luoyang', 112.62, 34.72),
             '潞': ('Lu county (Tongzhou, Beijing)', 116.66, 39.90), '濟陽': ('Jiyang (Lankao)', 114.85, 34.80)}
# landmarks: the Luo at Luoyang, Mount Tai (岱山), the Han river (漢水: at Xiangyang, on its middle course, where
# its floods did the most harm; the record says so)
LANDMARK = [(r'雒水', ('the Luo river at Luoyang', 112.62, 34.68)), (r'岱山', ('Mount Tai', 117.10, 36.26)),
            (r'漢水', ('the Han river', 112.14, 32.02))]
RIVER_NOTE = {'漢水': ' It names the Han river: the map puts it at Xiangyang, on its middle course.'}
LANDMARK_REGION = set()
# a commandery's name before these is a title (山陽王, 泰山太守, 山陽君), not a place
TITLE = r'(?:王|公|侯|君|尹(?!錄)|太守|內史|刺史|太妃|世子|郡守|人(?!相食|多|饑|餓))'
BLANK = []
# a sentence the treatise dates only by its era's middle, dated by what it tells (the sentence before it with it)
YEAR_HAND = {'書至，明日潞縣火': (26, '建武', 'in the Jianwu era (建武中)',
                              " It gives no year, only the Jianwu era: Peng Chong (彭寵), the governor of Yuyang it "
                              "names, was summoned and rose against the emperor in its second year (26).")}


def km(a, b):
    return S.km(a, b)


class Gazetteer:
    def __init__(self):
        self.today = S.load_units()
        self.units = geography()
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
            stem = re.sub(r'(?:郡|國|尹)$', '', u['name'])
            forms = [u['name']] + ([stem + '郡', stem + '國', stem] if len(stem) >= 2 and '屬國' not in u['name']
                                   else [])
            for f in forms:
                if u not in self.keys[f]:
                    self.keys[f].append(u)
        for k, v in ALIAS.items():
            u = next(x for x in self.units if x['name'] == v)
            self.keys[k].append(u)
        words = ([(w, 'capital') for w in CAPITAL] + [(w, 'region') for w in REGION] +
                 [(p + '州', 'province') for p in PROV_CH] + [(p + '部', 'province') for p in PROV_CH] +
                 [('司隸', 'province')] + [(k, 'unit') for k in self.keys] + [(t, 'town') for t in TOWNS])
        self.kind_of = {}
        for w, k in words:
            self.kind_of.setdefault(w, k)
        lm = '|'.join(f'(?P<lm{i}>{p})' for i, (p, _) in enumerate(LANDMARK))
        one = r'(?:司隸|[' + PROV_CH + r'])'
        plist = r'(?P<plist>' + one + r'(?:、' + one + r')+(?=' + COUNT + r'?(?:州|部)))'
        lit = '|'.join(re.escape(w) for w in sorted(self.kind_of, key=len, reverse=True))
        self.scan = re.compile(lm + '|' + plist + r'|(?P<word>' + lit + r')|(?P<county>' + CJK + r'{1,3}縣)')
        self.blank = re.compile('|'.join(BLANK + [r'(?:' + ERA_RE + r')(?:' + r'[元' + NUMS + r']+年|初|中|末)']))

    def site(self, en, lon, lat, kind, zh, cc='CN', **kw):
        return dict({'en': en, 'lon': lon, 'lat': lat, 'kind': kind, 'zh': zh, 'cc': cc}, **kw)

    def unit_site(self, u):
        return self.site(u['en'], u['lon'], u['lat'], 'unit', u['name'], u['cc'], unit=u)

    def has_county(self, u, c):
        if c in self.keys and c not in u['clist']:
            return False                                    # a commandery's name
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
        """The counties of u written right after it (河東楊, 酒泉表氏, 陳留濟陽、長垣), and where they end."""
        out = []
        while True:
            name = None
            for n in (3, 2, 1):
                c = text[p:p + n]
                if len(c) == n and re.fullmatch(CJK + '+', c) and self.has_county(u, c):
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
        text = self.blank.sub(lambda m: '　' * len(m.group(0)), body)
        out = []
        pos = 0
        while True:
            m = self.scan.search(text, pos)
            if not m:
                break
            pos = m.end()
            if m.group('plist'):
                for p in re.split('、', m.group('plist')):
                    en, lon, lat = PROVINCE[p][:3]
                    out.append(self.site(en, lon, lat, 'province', p if p == '司隸' else p + '州'))
                continue
            lmi = next((i for i in range(len(LANDMARK)) if m.group(f'lm{i}')), None)
            if lmi is not None:
                en, lon, lat = LANDMARK[lmi][1]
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
                            if len(us) > 1:
                                self.missed[f'county of several commanderies: {c}'] += 1
                            out.append(self.county_site(us[0], c))
                        break
                else:
                    self.missed['county not in the gazetteer: ' + w] += 1
                continue
            w = m.group('word')
            if re.match(TITLE, text[pos:pos + 3]) and self.kind_of[w] in ('unit', 'town'):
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
            elif kind == 'province':
                nxt = self.scan.search(text, pos)
                gap = text[pos:nxt.start()] if nxt else None
                if nxt and gap in ('', '之') and nxt.group('word') and self.kind_of[nxt.group('word')] in (
                        'unit', 'region', 'town'):
                    continue                                  # a head: 荊州之長沙
                p = '司隸' if w == '司隸' else w[0]
                en, lon, lat = PROVINCE[p][:3]
                out.append(self.site(en, lon, lat, 'province', w))
            else:
                u = self.keys[w][0]
                cs, p2 = self.counties_after(u, text, pos)
                if cs:
                    out += cs
                    pos = p2
                    continue
                out.append(self.unit_site(u))
        uniq = []
        for s in out:
            if not any(km((s['lon'], s['lat']), (x['lon'], x['lat'])) < 8 for x in uniq):
                uniq.append(s)
        return uniq


# ---------------------------------------------------------------- the sentences
# the disasters each volume tells, in the order they are tried
KINDS = {'103': (('rains', 'drought'), 'the long rains and the droughts (五行一: 淫雨, 旱)'),
         '104': (('fire',), 'the fires (五行二: 災火)'),
         '105': (('floods', 'hail', 'snow', 'frost', 'locusts'),
                 'the floods, the cold, the hail and the locusts (五行三)'),
         '106': (('earthquake', 'landslides', 'a storm', 'crop pests'),
                 'the earthquakes, the landslides, the winds and the crop pests (五行四)'),
         '107': (('epidemic',), 'the epidemics (五行五: 疫)')}
WORDS = dict(S.WORDS)
WORDS['fire'] = (S.WORDS['fire'][0], S.WORDS['fire'][1] + r'|[百千萬][^，。；]{0,6}家|燒殺|焚燒|殺人',
                 S.WORDS['fire'][2])
WORDS['floods'] = (S.WORDS['floods'][0] + r'|水[^，。；]?出|水流', S.WORDS['floods'][1],
                   (S.WORDS['floods'][2] or '') + r'|井|變色|赤如血|水清|河清')
WORDS['locusts'] = (S.WORDS['locusts'][0] + r'|螽', S.WORDS['locusts'][1], S.WORDS['locusts'][2])
WORDS['a storm'] = (S.WORDS['a storm'][0], S.WORDS['a storm'][1], S.WORDS['a storm'][2])
# a landslide: of a mountain or a cliff, or the ground's sinking or splitting
WORDS['landslides'] = (r'山[^，。；]{0,4}(?:崩|頹|判解|裂)|崩[^，。；]{0,2}山|(?:崖|岸)[^，。；]{0,2}(?:崩|隕)|'
                       r'地(?:陷|裂|坼|墜)|地[^，。；]{0,4}(?:陷|裂|坼)',
                       None, r'廟|陵崩|門|墉|齋|柱|馬足|殿前')
# an earthquake: the ground shook or moved (地八十餘動: eighty times); its splitting or sinking alone is the
# treatise's 地陷, read with the landslides
WORDS['earthquake'] = (r'地[^，。；]{0,3}震|(?<!雷)震(?:裂|動|壞)|(?<!雷)大震|地[^，。；]{0,5}動', None, None)
NOUN = dict(S.NOUN)
EN_WORDS = dict(S.EN_WORDS)
MONTH = S.MONTH
DATE_TOKEN = (r'(?:(?P<era>' + ERA_RE + r')?(?P<year>元|[' + NUMS + r']+)年|(?P<era2>' + ERA_RE +
              r')(?P<when>初|中|末)|(?P<this>是歲|是年|是月|是日|是夕|是夜|其明年|明年|翌日|是春|是夏|是秋|是冬|其年|其月|'
              r'其日|其(?=閏?(?:正|十一|十二|十|[一二三四五六七八九])月))|(?P<month>' + MONTH +
              r')|(?P<season>[春夏秋冬])(?![^，。、]{0,3}[州郡國縣])|(?P<day>[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]'
              r'(?:朔|晦)?|朔|晦)|(?:初|上|中|下)旬|夜|晝|日(?!南))')
DATE_RE = re.compile(r'^(?:(?:' + DATE_TOKEN + r')[、，]?)+')
# a sentence of comment, not of record (undated ones only: a dated one tells a disaster or nothing)
COMMENT = (r'是時|之應|之罰|之咎|之象|之妖|之徵|之異|其應|是應|陰氣|陰勝|陰盛|陽失|天戒|京房|劉向|劉歆|董仲舒|班固|'
           r'儒說|李固|蔡邕|襄楷|對曰|若曰|易傳|占曰|天意|先是|是後|後遂|說曰|茲謂|厥|《|「|」|『|』|案|^時|^此|^初|^故|'
           r'^其後|^後|^然|^蓋|^又，|^一曰|^或曰|^及|^至|^到|^漢|^昔|^春秋|^魯|^周')
# where a dated sentence turns to comment (是時…, 此…之象也)
CUT = (r'，(?=此|是時|是其|是為|故(?!鄣)|蓋|天戒|京房|先是|時[^，。]{0,8}(?:專|秉|攝|用事|寵)|[后後][' + NUMS +
       r']+年)')
REALM = r'天下|四方|州郡|諸州|列郡|郡國(?!' + COUNT + ')'


def harmful(kind, body):
    words, harm, undo = WORDS[kind]
    if not re.search(words, body):
        return False
    if undo and re.search(undo, body):
        return False
    return not harm or bool(re.search(harm, body))


def paragraphs(vol):
    out = []
    for line in clean(page(vol)).split('\n'):
        line = line.strip().lstrip('　 ')
        if line and not line.startswith(('{{', '|', '}}', '__', '=')):
            out.append(line)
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
    """(vol, era, year, month, sentence, body, dated, paragraph, comment) of the volumes; comment: a sentence
    dated only by its day that comes after a comment in its paragraph (丙午地震，於是太后乃出巴：the comment tells
    again of the earthquake of 丙午)."""
    pid = 0
    for vol in FIVE:
        era = year = month = None
        for p in paragraphs(vol):
            pid += 1
            after_comment = False
            for sent in clauses(p):
                rest = sent
                r = RULER_RE.match(rest)
                if r and DATE_RE.match(rest[r.end():]):
                    rest = rest[r.end():]
                m = DATE_RE.match(rest)
                dated = bool(m and m.group(0))
                dayonly = dated and all(t.group('day') or not t.group(0).strip('，、')
                                        for t in re.finditer(DATE_TOKEN, m.group(0)))
                if not dated and re.search(COMMENT, rest):
                    after_comment = True
                elif dated and not dayonly:
                    after_comment = False
                if dated:
                    for mm in re.finditer(DATE_TOKEN, m.group(0)):
                        z = mm.group('era') or mm.group('era2')
                        if z:
                            era = BY_NAME[z]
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
                yield (vol, era, year, month, sent, rest[m.end():] if dated else rest, dated, pid,
                       dayonly and after_comment)


def year_en(era, y):
    return f'the {S.ordinal(y - era[1] + 1)} year of {ERA_EN[era[0]]} ({y})'


# ---------------------------------------------------------------- records
def counted(core):
    """('commanderies'|'provinces'|'of the province', n) of a sentence that counts where it struck."""
    m = re.search(r'州部郡(' + COUNT + r'+)', core)
    if m:
        return ('of the province', S.cnum(m.group(1)))
    m = re.search(r'郡國(' + COUNT + r'+)|(?<![州部])郡(' + COUNT + r'+)', core)
    if m:
        return ('commanderies', S.cnum(m.group(1) or m.group(2)))
    m = re.search(r'(?<![、' + PROV_CH + r'])(' + COUNT + r'+)州', core)
    if m:
        return ('provinces', S.cnum(m.group(1)))
    return None


def read(gaz):
    out = []
    left = collections.Counter()
    order = 0
    rows = list(sentences())
    used = set()
    made = set()                    # the sentences that made a record
    for i, (vol, era, year, month, sent, body, dated, pid, told) in enumerate(rows):
        if i in used:
            continue
        if (not dated and re.search(COMMENT, body)) or told:
            left['a comment of the treatise'] += 1
            continue
        core = re.split(CUT, body)[0]
        kinds = KINDS[vol][0]
        kind = next((k for k in kinds if harmful(k, core)), None)
        if kind is None and dated:
            # the harm the sentences after it tell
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
                        used.update(more)
                        break
                if kind:
                    break
        if kind is None:
            left['not a disaster (or no harm told)'] += 1
            continue
        yhand = next((h for k, h in YEAR_HAND.items() if k in sent), None)
        if year is None and yhand:
            year, era = yhand[0], BY_NAME[yhand[1]]
        if year is None:
            left["no year (an era's middle, or a year past its end)"] += 1
            continue
        # what the sentence after it tells of the same disaster, with no place or date of its own
        # (涼州部郡六，地震。從去年九月以來至四月，凡百八十地震，山谷坼裂…)
        j = i + 1
        if (j < len(rows) and rows[j][7] == pid and not rows[j][6] and not re.search(COMMENT, rows[j][5]) and
                harmful(kind, rows[j][5]) and not gaz.sites(rows[j][5], year)):
            sent += rows[j][4]
            used.add(j)
        if not dated and i and rows[i - 1][7] == pid and rows[i - 1][6] and (i - 1) not in used | made:
            sent = rows[i - 1][4] + sent                 # 永和元年秋七月。偃師蝗。: the sentence that dates it
        sites = gaz.sites(core, year)
        cnt = counted(core)
        note = None
        if not sites:
            cap = capital_at(year)
            capsite = {'en': cap[0], 'lon': cap[1], 'lat': cap[2], 'kind': 'capital', 'zh': '', 'cc': 'CN'}
            if cnt and cnt[0] != 'of the province':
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
            out.append({'vol': vol, 'kind': kind, 'era': era, 'y': year, 'month': month, 'sent': sent, 'sites': c,
                        'others': [s for j, cc in enumerate(cs) if j != k for s in cc], 'note': note,
                        'order': order, 'yhand': yhand})
    return out, left


def load_known(data):
    """{year: [(label, lon, lat)]} of our disasters and epidemics in East Asia, 20 to 225 (but ours, tp1d…)."""
    known = collections.defaultdict(list)
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < 20 or int(m.group(1)) > 225:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []):
            if re.match(r'tp1d\d+x\d+$', str(e.get('i', ''))):
                continue
            y, lo, la = e.get('y'), e.get('lo'), e.get('la')
            if y is None or lo is None or la is None or not 20 <= y <= 225:
                continue
            if 85 <= lo <= 135 and 15 <= la <= 52 and e.get('t') in ('disaster', 'epidemic'):
                known[y].append((e.get('l', ''), lo, la))
    return known


def known_as(r, known):
    a = (r['sites'][0]['lon'], r['sites'][0]['lat'])
    years = (r['y'], r['y'] - 1) if '去年' in r['sent'] else (r['y'],)   # 從去年九月以來: since last year's 9th month
    for label, lo, la in (k for y in years for k in known.get(y, ())):
        if r['note'] and r['note'][0] == 'noplace' and re.search(EN_WORDS['earthquake'], label, re.I):
            return label                    # an earthquake told without a place, and one we have of that year
        most = (300 if r['kind'] == 'earthquake' else 150) + (200 if r['sites'][0]['kind'] == 'province' else 0)
        if re.search(EN_WORDS[r['kind']], label, re.I) and km(a, (lo, la)) <= most:
            return label
    return None


def place_note(c, s0):
    if s0['kind'] == 'landmark' and s0['zh'] in RIVER_NOTE:
        return RIVER_NOTE[s0['zh']]
    if s0['kind'] == 'province':
        return f" It names a province, {s0['en']}: the map puts it at its middle."
    if s0['kind'] == 'region':
        return f" It names a region, {s0['en']}: the map puts it at its middle."
    if s0['kind'] == 'county' and not s0.get('own', True):
        return f" The map puts it at the seat of {s0['unit']['en']}, the commandery it was under."
    if s0['kind'] == 'unit':
        return " The map puts it at the commandery's seat."
    return ''


def ground_noun(text):
    """The landslides' label: a mountain's or a bank's fall, or else the ground's sinking or splitting."""
    if re.search(r'山[^，。；]{0,4}(?:崩|頹|判解)|崩[^，。；]{0,2}山|(?:崖|岸)[^，。；]{0,2}(?:崩|隕)', text):
        return 'Landslides'
    return 'The ground sank' if '陷' in text else 'The ground split'


def count_en(cnt):
    what, n = cnt
    return f"{n} {'provinces' if what == 'provinces' else 'commanderies'}"


def record(r, n, folded):
    c = r['sites']
    s0 = c[0]
    when = (r['yhand'][2] if r.get('yhand') else
            year_en(r['era'], r['y']) + (', ' + S.month_en(r['month']) if r['month'] else ''))
    noun = (ground_noun(r['sent']) if r['kind'] == 'landslides' else
            'Great cold' if r['kind'] == 'snow' and '雪' not in r['sent'] else
            'A deadly fire' if r['kind'] == 'fire' and re.search('殺|死', r['sent']) else NOUN[r['kind']])
    note = r['note']
    if s0['kind'] == 'capital' and note and note[0] == 'plus' and note[1][0] != 'of the province':
        label = f"{noun} in {s0['en'].split(', ', 1)[1]}, the capital, and {count_en(note[1])}"
    elif s0['kind'] == 'count':
        label = f"{noun} in {count_en(note[1])}"
    elif s0['kind'] == 'realm':
        label = f"{noun} across the realm"
    elif s0['kind'] == 'capital' and len(c) == 1:
        label = f"{noun} in {s0['en']}"
    elif s0['kind'] == 'landmark' and r['kind'] == 'floods' and len(c) == 1:
        label = f"{noun} of {s0['en']}"                      # Floods of the Han river
    else:
        label = f"{noun} in {S.names_en(c, 4)}"
    if note and note[0] == 'plus' and note[1][0] != 'of the province' and s0['kind'] != 'capital':
        label += f" and {count_en(note[1])}"
    d = (f"Recorded in the Book of the Later Han (後漢書), the treatise of the Five Elements (五行志), among "
         f"{KINDS[r['vol']][1]}: {when}: {S.quote_of(r['sent'])}.")
    if note and note[0] == 'noplace':
        d += f" It names no place: the map puts it at {note[1]}."
    elif note and note[0] == 'realm':
        d += f" It tells of the whole realm: the map puts it at {note[1]}."
    elif note and note[0] == 'count':
        d += (f" It names no place, only how many "
              f"{'provinces' if note[1][0] == 'provinces' else 'commanderies and kingdoms'} had it: the map puts it "
              f"at {note[2]}.")
    else:
        d += place_note(c, s0)
        if note and note[0] == 'plus':
            if note[1][0] == 'of the province':
                d += f" It says {note[1][1]} of the province's commanderies had it, but not which."
            else:
                d += (f" It counts {note[1][1]} " +
                      ('provinces' if note[1][0] == 'provinces' else 'commanderies and kingdoms') +
                      " besides, but does not name them.")
    if r.get('yhand'):
        d += r['yhand'][3]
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
    return {'i': f"tp1d{r['y']}x{n}", 'l': label, 'y': r['y'],
            't': 'epidemic' if r['kind'] == 'epidemic' else 'disaster', 's': 1, 'src': link(r['vol']),
            'srcn': f"Book of the Later Han, treatise of the Five Elements (vol. {int(r['vol'])})",
            'ds': 'public domain', 'd': d, 'lo': round(s0['lon'], 3), 'la': round(s0['lat'], 3), 'ap': 1,
            'mc': s0.get('cc') or 'CN'}


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else os.path.join(TOOLS, '..', 'data')
    out_path = args[args.index('--out') + 1] if '--out' in args else os.path.join(TOOLS, 'curated', 'added',
                                                                                 'houhanshu_wuxing.json')
    S.load_trad()
    for a, b in S.TRAD.items():
        S.TRAD_BACK.setdefault(b, a)
    gaz = Gazetteer()
    recs, left = read(gaz)
    log('places:', dict(gaz.how))
    groups = collections.OrderedDict()
    for r in recs:
        s0 = r['sites'][0]                 # the capital told twice is one place; so many commanderies are not
        where = (f"{s0['en']}|{r['note'][1]}" if s0['kind'] == 'count' else
                 s0['en'] if s0['kind'] in ('capital', 'realm') else s0['zh'])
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
    obj = {'source': ('the Book of the Later Han (後漢書), the treatise of the Five Elements (五行志), the punctuated '
                      'text of Wikisource (public domain), ' + 'https://zh.wikisource.org/wiki/' +
                      urllib.parse.quote(BOOK.replace(' ', '_')) + ', as tools/houhanshu_wuxing.py reads it'),
           'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    log('wrote', out_path)


if __name__ == '__main__':
    main()
