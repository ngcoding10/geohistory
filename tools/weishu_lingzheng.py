#!/usr/bin/env python3
"""Disasters of 386 to 550 in north China from the treatise of omens (靈徵志上, 卷一百一十二上) of the Book of Wei
(魏書, by Wei Shou), placed at the provinces (州), garrisons (鎮), commanderies and counties it names.  The text is the
punctuated one of Wikisource (維基文庫點校本, public domain), one page; the seats are set by hand (PROV, GARRISON, UNITS,
COUNTY), after the notes of the treatise of geography (地形志, 卷一百六上中下) where they say where a province sat
(兗州…劉義隆治瑕丘，魏因之; 汾州…治蒲子城。孝昌中陷，移治西河), and from the historical atlases where they do not.

What it reads.  The treatise tells its omens heading by heading (==地震==, ==大風==, ==大水==…), one entry to a
paragraph, in the order of the reigns.  A sentence is read as a disaster of the kinds of its heading (KINDS) as
tools/houhanshu_wuxing.py reads the Book of the Later Han's: the words of its kind and, for winds, frosts, snows,
rains and fires, the harm it did (拔樹, 殺菽, 凍死, 燒三千餘家).  Many entries end with what the omen foretold, dated
on its own (四年十月，蘭陵民桓富反): such a sentence is not a disaster, and the next paragraph takes its date from the
first sentence of the paragraph before, not from the omen's.  Undated sentences of comment (洪範論曰…, 其占曰…,
…之徵也) are not records.

Dates: the eras of the Northern Wei (登國 to 永熙) and of the Eastern Wei (天平 to 武定), with the reigns' names
(高祖太和元年).  The capital is Shengle (Horinger) until 398, Pingcheng (Datong) until 493, Luoyang until 534 and Ye
from the Eastern Wei.

Places.  A province is put at its seat of the time (司州, the capital's province, at the capital; 洛州 at Luoyang
until 493, at Shangluo after and at Luoyang again from 534; 汾州 at Puzi until 525 and at Xihe after; 朔州 at Shengle
until 524 and at Huaishuo after; 東徐州 at Tuancheng until 497; 東雍州 at Pingyang, where the treatise of geography
says it was set up in 443); a province the map cannot place in its year (南豫州; 梁州 before 505) is named in the
record but not mapped.  The treatise writes its provinces in lists (青、齊、光、南青四州; 徐、東徐、兗…七州，平原、
枋頭…四鎮), and names commanderies and counties after their province (司州之潁川、汲郡; 恒州之繁畤、桑乾、靈丘):
those then stand for the province, each at its own seat, or at the province's for the three the map has no seat for
(秀容, 廣業, 仇池).  A province that only reports (兗州上言：「泰山崩…」) gives way to the place it reports.
Garrisons, the commanderies and counties it names, three mountains (恒山, the northern sacred mountain of the time,
above Quyang; 華山; 泰山), Yongning Temple in Luoyang and the northern garrisons at large (北鎮) are set by hand.  A
sentence that names no place but counts provinces or commanderies (州郡二十大水) is put at the capital and says so;
an earthquake that names none is put at the capital as felt there; any other sentence with no place is left out.  A
storm that goes on the next day (甲辰，至於營州，東入於海) is one record with the sentence after.  Records are
clustered, folded and checked against our events as in tools/houhanshu_wuxing.py.

Left out by rule, as in the other treatises: winds, frosts, snows and rains with no harm told (most of the frosts:
四月…霣霜), the omens' sequels, and fires of single buildings, but for the burning of Yongning Temple's nine-storey
pagoda in 534 (永寧寺九層佛圖災), the tallest building of its time, which is kept by hand (KIND_HAND).  Labels name
one place with its seat and more without; five pairs of provinces read alike in English (冀 and 濟 Ji, 瀛 and 營
Ying, 齊 and 岐 Qi, 涇 and 荊 Jing, 涼 and 梁 Liang), so a label without the seat adds the character.

Output: tools/curated/added/weishu_lingzheng.json, ids tp1lw{year}x{n}.  Usage:
    python3 tools/weishu_lingzheng.py --data data [--out FILE]
"""
import collections
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fetch  # noqa: E402
import songshi_wuxing as S  # noqa: E402  (the text helpers, the kinds' words)

TOOLS = os.path.dirname(os.path.abspath(__file__))
BOOK = '魏書 (維基文庫點校本)'
VOL = '卷112上'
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
RULERS = {'太祖': 'daowu', '太宗': 'mingyuan', '世祖': 'taiwu', '恭宗': 'jingmu', '高宗': 'wencheng',
          '顯祖': 'xianwen', '高祖': 'xiaowen', '世宗': 'xuanwu', '肅宗': 'xiaoming', '敬宗': 'xiaozhuang',
          '莊帝': 'xiaozhuang', '前廢帝': 'jiemin', '後廢帝': 'houfei', '出帝': 'xiaowu', '孝靜': 'xiaojing'}
ERAS = [('登國', 386, 396, 'daowu'), ('皇始', 396, 398, 'daowu'), ('天興', 398, 404, 'daowu'),
        ('天賜', 404, 409, 'daowu'), ('永興', 409, 413, 'mingyuan'), ('神瑞', 414, 416, 'mingyuan'),
        ('泰常', 416, 423, 'mingyuan'), ('始光', 424, 428, 'taiwu'), ('神䴥', 428, 431, 'taiwu'),
        ('神麚', 428, 431, 'taiwu'), ('延和', 432, 434, 'taiwu'), ('太延', 435, 440, 'taiwu'),
        ('太平真君', 440, 451, 'taiwu'), ('真君', 440, 451, 'taiwu'), ('正平', 451, 452, 'taiwu'),
        ('興安', 452, 454, 'wencheng'), ('興光', 454, 455, 'wencheng'), ('太安', 455, 459, 'wencheng'),
        ('和平', 460, 465, 'wencheng'), ('天安', 466, 467, 'xianwen'), ('皇興', 467, 471, 'xianwen'),
        ('延興', 471, 476, 'xiaowen'), ('承明', 476, 476, 'xiaowen'), ('太和', 477, 499, 'xiaowen'),
        ('景明', 500, 503, 'xuanwu'), ('正始', 504, 508, 'xuanwu'), ('永平', 508, 512, 'xuanwu'),
        ('延昌', 512, 515, 'xuanwu'), ('熙平', 516, 518, 'xiaoming'), ('神龜', 518, 520, 'xiaoming'),
        ('正光', 520, 525, 'xiaoming'), ('孝昌', 525, 527, 'xiaoming'), ('武泰', 528, 528, 'xiaoming'),
        ('建義', 528, 528, 'xiaozhuang'), ('永安', 528, 530, 'xiaozhuang'), ('普泰', 531, 532, 'jiemin'),
        ('中興', 531, 532, 'houfei'), ('太昌', 532, 532, 'xiaowu'), ('永熙', 532, 534, 'xiaowu'),
        ('天平', 534, 537, 'xiaojing'), ('元象', 538, 539, 'xiaojing'), ('興和', 539, 542, 'xiaojing'),
        ('武定', 543, 550, 'xiaojing')]
ERA_EN = {'登國': 'Dengguo', '皇始': 'Huangshi', '天興': 'Tianxing', '天賜': 'Tianci', '永興': 'Yongxing',
          '神瑞': 'Shenrui', '泰常': 'Taichang (泰常)', '始光': 'Shiguang', '神䴥': 'Shenjia', '神麚': 'Shenjia',
          '延和': 'Yanhe', '太延': 'Taiyan', '太平真君': 'Taiping Zhenjun', '真君': 'Taiping Zhenjun',
          '正平': 'Zhengping', '興安': "Xing'an", '興光': 'Xingguang', '太安': "Tai'an", '和平': 'Heping',
          '天安': "Tian'an", '皇興': 'Huangxing', '延興': 'Yanxing', '承明': 'Chengming', '太和': 'Taihe',
          '景明': 'Jingming', '正始': 'Zhengshi', '永平': 'Yongping', '延昌': 'Yanchang', '熙平': 'Xiping',
          '神龜': 'Shengui', '正光': 'Zhengguang', '孝昌': 'Xiaochang', '武泰': 'Wutai', '建義': 'Jianyi',
          '永安': "Yong'an", '普泰': 'Putai', '中興': 'Zhongxing', '太昌': 'Taichang (太昌)', '永熙': 'Yongxi',
          '天平': 'Tianping', '元象': 'Yuanxiang', '興和': 'Xinghe', '武定': 'Wuding'}
BY_NAME = {z: (z, a, b, r) for z, a, b, r in ERAS}
ERA_RE = '|'.join(sorted(BY_NAME, key=len, reverse=True))
RULER_RE = '|'.join(sorted(RULERS, key=len, reverse=True))


def capital_at(year, ruler=None):
    if year < 398:
        return ('the capital, Shengle (Horinger)', 111.82, 40.38)
    if year <= 493:
        return ('the capital, Pingcheng (Datong)', 113.30, 40.09)
    if year < 534 or (year == 534 and ruler != 'xiaojing'):
        return ('the capital, Luoyang', 112.62, 34.72)
    return ('the capital, Ye (Linzhang)', 114.37, 36.33)


# ---------------------------------------------------------------- text
def clean(raw):
    raw = re.sub(r'<ref[^>/]*/>', '', raw)
    raw = re.sub(r'<ref[^>]*>.*?</ref>', '', raw, flags=re.S)
    raw = re.sub(r'\{\{YL\|([^}|]+)(?:\|[^}]*)?\}\}', r'\1', raw)
    raw = raw.replace('-{', '').replace('}-', '').replace("'''", '')
    raw = re.sub(r'\[\[(?:[^]|]*\|)?([^]]*)\]\]', r'\1', raw)
    prev = None
    while prev != raw:
        prev = raw
        raw = re.sub(r'\{\{[^{}]*\}\}', '', raw)
    raw = re.sub(r'<[^>]+>', '', raw)
    raw = ''.join(S.TRAD.get(ch, ch) for ch in raw)
    return S.norm(raw)


# ---------------------------------------------------------------- places
# the provinces: [(first year, last year, English, lon, lat)], None for a year the map cannot place; the capital's
# province (司州) follows the capital
PROV = {
    '并': [(None, None, 'Bing province (Jinyang, Taiyuan)', 112.47, 37.72)],
    '幽': [(None, None, 'You province (Ji, Beijing)', 116.35, 39.89)],
    '兗': [(None, None, 'Yan province (Xiaqiu, Yanzhou)', 116.83, 35.55)],
    '秦': [(None, None, 'Qin province (Shanggui, Tianshui)', 105.72, 34.58)],
    '雍': [(None, None, "Yong province (Chang'an, Xi'an)", 108.90, 34.30)],
    '平': [(None, None, 'Ping province (Feiru, Lulong)', 118.87, 39.88)],
    '肆': [(None, None, 'Si province (Jiuyuan, Xinzhou)', 112.73, 38.42)],
    '東雍': [(None, None, 'East Yong province (Pingyang, Linfen)', 111.52, 36.08)],
    '營': [(None, None, 'Ying province (Helong, Chaoyang)', 120.45, 41.57)],
    '光': [(None, None, 'Guang province (Ye, Laizhou)', 119.94, 37.18)],
    '涼': [(None, None, 'Liang province (Guzang, Wuwei)', 102.64, 37.93)],
    '恆': [(None, None, 'Heng province (Pingcheng, Datong)', 113.30, 40.09)],     # 恒: the text is read as 恆
    '定': [(None, None, 'Ding province (Lunu, Dingzhou)', 115.00, 38.52)],
    '青': [(None, None, 'Qing province (Dongyang, Qingzhou)', 118.47, 36.69)],
    '相': [(None, None, 'Xiang province (Ye, Linzhang)', 114.37, 36.33)],
    '冀': [(None, None, 'Ji province (Xindu, Jizhou)', 115.57, 37.55)],
    '瀛': [(None, None, 'Ying province (Zhaodujun, Hejian)', 116.10, 38.44)],
    '濟': [(None, None, "Ji province (Qiao'ao, Chiping)", 116.25, 36.58)],
    '華': [(None, None, 'Hua province (Dali)', 109.94, 34.80)],
    '徐': [(None, None, 'Xu province (Pengcheng, Xuzhou)', 117.18, 34.26)],
    '朔': [(None, 524, 'Shuo province (Shengle, Horinger)', 111.82, 40.38),
           (525, None, 'Shuo province (Huaishuo, Guyang)', 110.07, 41.03)],
    '豫': [(None, None, 'Yu province (Xuanhu, Runan)', 114.35, 33.00)],
    '洛': [(None, 493, 'Luo province (Luoyang)', 112.62, 34.72),
           (494, 533, 'Luo province (Shangluo, Shangzhou)', 109.94, 33.87),
           (534, None, 'Luo province (Luoyang)', 112.62, 34.72)],     # 太和十七年改為司州，天平初復
    '河': [(None, None, 'He province (Fuhan, Linxia)', 103.21, 35.60)],
    '岐': [(None, None, 'Qi province (Yongcheng, Fengxiang)', 107.39, 34.52)],
    '梁': [(505, None, 'Liang province (Nanzheng, Hanzhong)', 107.03, 33.07)],
    '東秦': [(None, None, 'East Qin province (Xingcheng, Huangling)', 109.26, 35.58)],
    '南秦': [(None, None, 'South Qin province (Luogu, Xihe)', 105.33, 33.83)],
    '南豫': [],
    '東徐': [(None, 497, 'East Xu province (Tuancheng, Yishui)', 118.63, 35.79),
             (525, None, 'East Xu province (Xiapi, Suining)', 117.97, 34.12)],
    '南青': [(498, None, 'South Qing province (Tuancheng, Yishui)', 118.63, 35.79)],
    '東豫': [(495, None, 'East Yu province (Guangling, Xi county)', 114.73, 32.34)],
    '滄': [(None, None, "Cang province (Rao'an, Yanshan)", 117.15, 38.00)],
    '涇': [(None, None, 'Jing province (Linjing, Zhenyuan)', 107.20, 35.68)],
    '汾': [(None, 525, 'Fen province (Puzi, Xi county)', 110.94, 36.70),
           (526, None, 'Fen province (Xihe, Fenyang)', 111.79, 37.27)],
    '夏': [(None, None, 'Xia province (Tongwan, Jingbian)', 108.85, 37.99)],
    '豳': [(None, None, "Bin province (Ding'an, Ning county)", 107.92, 35.50)],
    '安': [(None, None, 'An province (Fangcheng, Longhua)', 117.73, 41.31)],
    '荊': [(None, 494, 'Jing province (Shangluo, Shangzhou)', 109.94, 33.87),
           (495, None, 'Jing province (Rangcheng, Dengzhou)', 112.08, 32.68)],
    '齊': [(None, None, 'Qi province (Licheng, Jinan)', 117.02, 36.67)],
    '南兗': [(None, None, 'South Yan province (Qiao, Bozhou)', 115.78, 33.87)],
    '揚': [(500, None, 'Yang province (Shouchun, Shou county)', 116.78, 32.57)],
    '殷': [(None, None, "Yin province (Guang'a, Longyao)", 114.77, 37.35)],
    '晉': [(None, None, 'Jin province (Baima, Linfen)', 111.52, 36.08)],
    '建': [(None, None, 'Jian province (Gaodu, Jincheng)', 112.85, 35.50)],
    '懷': [(None, None, 'Huai province (Yewang, Qinyang)', 112.93, 35.09)],
    '陝': [(None, None, 'Shan province (Shan, Sanmenxia)', 111.20, 34.77)],
    '原': [(None, None, 'Yuan province (Gaoping, Guyuan)', 106.28, 36.01)],
    '北豫': [(None, None, 'North Yu province (Hulao, Xingyang)', 113.23, 34.83)],
    '司': 'capital',
}
PROV_NOTE = {
    '司': " Si province (司州) was the province of the capital: the map puts it at the capital of the time.",
    '東雍': (" The treatise of geography says East Yong province was set up at Pingyang in 443 (平陽郡…真君四年"
             "置東雍州): the map puts it there."),
    '汾': " Fen province sat at Puzi until the 520s and at Xihe after (治蒲子城。孝昌中陷，移治西河).",
    '洛': " Luo province was Luoyang's until 493, Shangluo's after, and Luoyang's again from 534.",
    '朔': " Shuo province sat at Shengle until the 520s and at the old Huaishuo garrison after.",
}
GARRISON = {
    '統萬': ('the Tongwan garrison (Jingbian)', 108.85, 37.99), '武川': ('the Wuchuan garrison', 111.45, 41.10),
    '柔玄': ('the Rouxuan garrison (Xinghe)', 113.83, 41.05), '懷朔': ('the Huaishuo garrison (Guyang)', 110.07, 41.03),
    '枹罕': ('the Fuhan garrison (Linxia)', 103.21, 35.60), '吐京': ('the Tujing garrison (Shilou)', 110.83, 37.00),
    '薄骨律': ('the Bogulü garrison (Lingwu)', 106.20, 38.00), '敦煌': ('the Dunhuang garrison', 94.66, 40.14),
    '仇池': ('the Qiuchi garrison (Xihe)', 105.65, 33.80), '平原': ('the Pingyuan garrison', 116.43, 37.17),
    '枋頭': ('the Fangtou garrison (Xun county)', 114.45, 35.62),
    '廣阿': ("the Guang'a garrison (Longyao)", 114.77, 37.35), '臨濟': ('the Linji garrison (Gaoqing)', 117.75, 37.10),
    '靈丘': ('the Lingqiu garrison', 114.23, 39.44), '廣昌': ('the Guangchang garrison (Laiyuan)', 114.69, 39.35),
    '武州': None,
}
# commanderies: (English, lon, lat) at their seats, or the province whose seat the map gives them
UNITS = {
    '河東': ('Hedong (Puban, Yongji)', 110.34, 34.85), '河北': ('Hebei commandery (Dayang, Pinglu)', 111.21, 34.84),
    '正平': ('Zhengping (Xinjiang)', 111.22, 35.61), '平陽': ('Pingyang (Linfen)', 111.52, 36.08),
    '鄉郡': ('Xiang commandery (Wuxiang)', 112.86, 36.84), '建興': ('Jianxing (Gaodu, Jincheng)', 112.85, 35.50),
    '雁門': ('Yanmen (Guangwu, Dai county)', 112.96, 39.07), '東萊': ('Donglai (Ye, Laizhou)', 119.94, 37.18),
    '河內': ('Henei (Yewang, Qinyang)', 112.93, 35.09), '潁川': ('Yingchuan (Changshe, Changge)', 113.77, 34.21),
    '汲郡': ('Ji commandery (Fangtou, Xun county)', 114.45, 35.62),
    '恆農': ('Hengnong (Shan, Sanmenxia)', 111.20, 34.77),
    '秀容': ('Xiurong', '肆'), '廣業': ('Guangye', '南秦'), '仇池郡': ('Qiuchi', '南秦'),
}
COUNTY = {
    '牟平': ('Muping (Fushan, Yantai)', 121.26, 37.50), '山茌': ('Shanchi (Changqing, Jinan)', 116.85, 36.48),
    '隰沃': ('Xiwo (north of Binzhou)', 118.00, 37.50), '繁畤': ('Fanshi', 113.27, 39.19),
    '桑乾': ('Sanggan (Shanyin)', 112.85, 39.45), '靈丘': ('Lingqiu', 114.23, 39.44),
    '禽昌': ('Qinchang (Ji county)', 110.68, 36.10), '襄陵': ('Xiangling (Xiangfen)', 111.42, 35.99),
    '肥如': ('Feiru (Lulong)', 118.87, 39.88), '壽春': ('Shouchun (Shou county)', 116.78, 32.57),
}
LANDMARK = {
    '恆山': ('Mount Heng (Damao Shan, above Quyang)', 114.36, 39.03,
             " It names Mount Heng (恒山), the northern sacred mountain of the time, whose temple was at Quyang: the "
             "map puts it at its peak, Damao Shan."),
    '華山': ('Mount Hua', 110.09, 34.48, ''), '泰山': ('Mount Tai', 117.10, 36.25, ''),
    '永寧寺': ('Yongning Temple (Luoyang)', 112.62, 34.72,
            ' Yongning Temple stood in the inner city of Luoyang: the map puts it at the city.'),
}
REGION = {'北鎮': ('the northern garrisons (the frontier in Inner Mongolia)', 111.5, 41.2)}
CAPITAL = ('京師', '京都', '京邑', '京畿')
# the scan reads these as written here (the quote keeps the treatise's text): a slip of the text (冀、州、相三州: one
# name is lost), and a hailstorm the treatise follows across six provinces
SCAN_FIX = [('冀、州、相三州', '冀、相三州'), ('起自汾州，經并、相、司、兗，至徐州', '汾、并、相、司、兗、徐州')]
SEP = '[、，]'
REPORT = r'上言|表言|表送|奏'
TITLE = r'刺史|治中|長史|主簿|民|人(?!畜)|王|公'
KIND_HAND = {'蝗蟲，京師虸蚄': 'crop pests',      # the locusts have no place: the capital had the armyworms
             '永寧寺九層佛圖災': 'fire'}          # the fire that burned the tallest building of its time
LABEL_HAND = {'永寧寺九層佛圖災': 'The nine-storey pagoda of Yongning Temple in Luoyang burned'}


def alt(words):
    return '|'.join(re.escape(w) for w in sorted(words, key=len, reverse=True))


class Gazetteer:
    def __init__(self):
        p, g = alt(PROV), alt(GARRISON)
        lead = r'(?:^|(?<=[，、。；：「及經至自於起]))'
        self.plist = re.compile(lead + rf'(?P<items>(?:(?:{p})州?{SEP}?)*(?:{p}))(?P<n>{COUNT}+)?州')
        # a list of two or more provinces written without 州 (青、齊、徐、兗大風)
        self.plist2 = re.compile(lead + rf'(?P<items>(?:{p})(?:、(?:{p}))+)(?=[大暴霣雨地蝗疫])')
        self.glist = re.compile(rf'(?P<items>(?:(?:{g}){SEP}?)*(?:{g}))(?:{COUNT}+)?鎮')
        singles = list(UNITS) + [u + '郡' for u in UNITS if not u.endswith('郡')] + list(COUNTY) + \
            [c + '縣' for c in COUNTY] + list(LANDMARK) + list(REGION) + list(CAPITAL) + ['敦煌']
        self.single = re.compile(rf'(?P<w>{alt(singles)})')
        self.split_p = re.compile(alt(PROV))
        self.split_g = re.compile(alt(GARRISON))
        self.blank = re.compile(r'(?:' + ERA_RE + r')(?:[元' + NUMS + r']+年|初|中|末)')
        self.how = collections.Counter()
        self.missed = collections.Counter()

    def prov_site(self, stem, year, ruler):
        if PROV[stem] == 'capital':
            en, lon, lat = capital_at(year, ruler)
            city = re.sub(r' \((.*)\)$', r', \1', en.split(', ', 1)[1])
            return {'en': f"the capital's province (around {city})", 'lon': lon, 'lat': lat, 'kind': 'prov',
                    'zh': stem + '州', 'stem': stem}
        for first, last, en, lon, lat in PROV[stem]:
            if (first is None or year >= first) and (last is None or year <= last):
                return {'en': en, 'lon': lon, 'lat': lat, 'kind': 'prov', 'zh': stem + '州', 'stem': stem}
        return None

    def sites(self, body, year, ruler):
        text = body
        for a, b in SCAN_FIX:
            text = text.replace(a, b)
        text = self.blank.sub(lambda m: '　' * len(m.group(0)), text)
        found = []                                    # (start, end, [sites or None-with-name])
        masked = list(text)

        def take(rx, kind):
            for m in rx.finditer(''.join(masked)):
                found.append((m.start(), m.end(), kind, m))
                for i in range(m.start(), m.end()):
                    masked[i] = '　'
        take(self.plist, 'plist')
        take(self.glist, 'glist')
        take(self.plist2, 'plist2')
        take(self.single, 'single')
        found.sort(key=lambda f: f[0])
        out, unplaced = [], []
        for idx, (a, e, kind, m) in enumerate(found):
            after = text[e:e + 2]
            nxt = found[idx + 1] if idx + 1 < len(found) else None
            qualifies = after[:1] == '之' or (nxt is not None and nxt[0] == e and nxt[2] in ('single', 'glist'))
            reporter = bool(re.match(REPORT, text[e:e + 3]))
            titled = bool(re.match(TITLE, text[e:e + 2]))
            if kind in ('plist', 'plist2'):
                stems = self.split_p.findall(m.group('items'))
                if qualifies:
                    stems = stems[:-1]                 # 司州之潁川: the commanderies stand for their province
                if titled and len(stems) == 1:
                    continue
                for st in stems:
                    s = self.prov_site(st, year, ruler)
                    if s is None:
                        unplaced.append(st + '州')
                        self.missed[f'province not placed in {year}: {st}州'] += 1
                        continue
                    s['reporter'] = reporter
                    self.how['province'] += 1
                    out.append(s)
            elif kind == 'glist':
                for st in self.split_g.findall(m.group('items')):
                    hand = GARRISON[st]
                    if hand is None:
                        unplaced.append(st + '鎮')
                        self.missed['garrison not placed: ' + st] += 1
                        continue
                    self.how['garrison'] += 1
                    out.append({'en': hand[0], 'lon': hand[1], 'lat': hand[2], 'kind': 'garrison', 'zh': st + '鎮'})
            else:
                w = m.group('w')
                key = w[:-1] if w.endswith(('郡', '縣')) and w[:-1] in UNITS | COUNTY.keys() else w
                if key in CAPITAL:
                    en, lon, lat = capital_at(year, ruler)
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'capital', 'zh': w})
                elif key in REGION:
                    en, lon, lat = REGION[key]
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'region', 'zh': w})
                elif key in LANDMARK:
                    en, lon, lat, _ = LANDMARK[key]
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'landmark', 'zh': key})
                elif key == '敦煌':
                    en, lon, lat = GARRISON['敦煌']
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'garrison', 'zh': w})
                elif key in COUNTY:
                    if qualifies and after[:1] == '之':
                        continue                       # 平陽之禽昌 is a commandery: 平陽 is in UNITS
                    en, lon, lat = COUNTY[key]
                    self.how['county'] += 1
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'county', 'zh': key})
                else:
                    if qualifies:
                        continue                       # 平陽之禽昌、襄陵二縣; 東萊之牟平
                    hand = UNITS[key]
                    if len(hand) == 2:
                        s = self.prov_site(hand[1], year, ruler)
                        self.how['commandery at its province'] += 1
                        out.append({'en': f"{hand[0]} commandery in {s['en']}", 'lon': s['lon'], 'lat': s['lat'],
                                    'kind': 'unit', 'zh': key, 'own': False, 'prov': s['en'], 'names': [hand[0]]})
                    else:
                        self.how['commandery'] += 1
                        out.append({'en': hand[0], 'lon': hand[1], 'lat': hand[2], 'kind': 'unit', 'zh': key,
                                    'reporter': reporter})
        if any(s.get('reporter') for s in out) and not all(s.get('reporter') for s in out):
            out = [s for s in out if not s.get('reporter')]
        uniq = []
        for s in out:
            s['cc'] = 'CN'
            same = next((x for x in uniq if S.km((s['lon'], s['lat']), (x['lon'], x['lat'])) < 8), None)
            if same is None:
                uniq.append(s)
            elif s.get('own') is False and same.get('own') is False and s['prov'] == same['prov']:
                same['names'] += s['names']                                     # 南秦州廣業、仇池郡
                same['en'] = f"the {S.join_en(same['names'])} commanderies in {same['prov']}"
        return uniq, unplaced


# ---------------------------------------------------------------- the sentences
KINDS = {'地震': (('earthquake',), 'the earthquakes (地震)'),
         '山崩': (('landslides',), 'the falls of mountains (山崩)'),
         '大風': (('a storm', 'hail'), 'the great winds (大風)'),
         '大水': (('floods', 'rains'), 'the floods (大水)'),
         '雨雹': (('hail',), 'the hail (雨雹)'),
         '雪': (('snow',), 'the snows (雪)'),
         '霜': (('frost',), 'the frosts (霜)'),
         '火不炎上': (('fire',), 'the fires (火不炎上)'),
         '人痾': (('epidemic',), 'the ills of men (人痾)'),
         '蝗蟲螟': (('locusts', 'crop pests'), 'the locusts and crop pests (蝗蟲螟)')}
WORDS = dict(S.WORDS)
WORDS['fire'] = (S.WORDS['fire'][0], S.WORDS['fire'][1] + r'|[百千萬][^，。；]{0,6}家|燒殺|焚燒|殺人',
                 S.WORDS['fire'][2])
WORDS['floods'] = (S.WORDS['floods'][0] + r'|水[^，。；]?出|水流', S.WORDS['floods'][1],
                   (S.WORDS['floods'][2] or '') + r'|井|變色|赤如血|水清|河清')
WORDS['locusts'] = (S.WORDS['locusts'][0] + r'|螽', S.WORDS['locusts'][1], S.WORDS['locusts'][2])
WORDS['snow'] = (S.WORDS['snow'][0], S.WORDS['snow'][1] + r'|相食|厚[^，。]{0,4}[尺丈]|[數' + NUMS + r']+尺',
                 S.WORDS['snow'][2])
WORDS['a storm'] = (S.WORDS['a storm'][0], S.WORDS['a storm'][1] + r'|殺|倒', S.WORDS['a storm'][2])
WORDS['landslides'] = (r'山[^，。；]{0,4}(?:崩|頹|判解|裂)|崩[^，。；]{0,2}山|(?:崖|岸)[^，。；]{0,2}(?:崩|隕)|'
                       r'地(?:陷|裂|坼|墜)|地[^，。；]{0,4}(?:陷|裂|坼)', None, r'廟|陵崩|門|墉|齋|柱|馬足|殿前')
WORDS['earthquake'] = (r'地[^，。；]{0,3}震|(?<!雷)震(?:裂|動|壞)|(?<!雷)大震|地[^，。；]{0,5}動', None, None)
NOUN = dict(S.NOUN)
EN_WORDS = dict(S.EN_WORDS)
MONTH = S.MONTH
DATE_TOKEN = (r'(?:(?P<ruler>' + RULER_RE + r')?(?P<era>' + ERA_RE + r')?(?P<year>元|[' + NUMS + r']+)年|'
              r'(?P<ruler2>' + RULER_RE + r')?(?P<era2>' + ERA_RE + r')(?P<when>初|中|末)|'
              r'(?P<this>是歲|是年|是月|是日|是夕|是夜|其明年|明年|翌日|是春|是夏|是秋|是冬|其年|其月|其日)|'
              r'(?P<month>' + MONTH + r')|(?P<lost>□月)|(?P<season>[春夏秋冬])(?![^，。]{0,6}州)|'
              r'(?P<day>[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥](?:朔|晦)?|朔(?![、州])|晦)|'
              r'(?:初|上|中|下)旬|夜|晝|旦|[子丑寅卯辰巳午未申酉戌亥]時)')
DATE_RE = re.compile(r'^(?:(?:' + DATE_TOKEN + r')[、，及]?)+')
COMMENT = (r'是時|於時|之應|之罰|之咎|之象|之妖|之徵|徵也|之驗|其應|天戒|天意|若曰|京房|劉向|劉歆|班固|洪範|說曰|傳曰|'
           r'之所也|陰盛|陽黜|'
           r'占曰|瑞圖|茲謂|厥|《|『|』|^時|^此|^初|^故|^其後|^後|^然|^蓋|^一曰|^或曰|^及|^至|^到|以為|識者')
CUT = r'，(?=此|是時|於時|是其|是為|故(?!鄣)|蓋(?!地)|天戒|京房|先是|時[^，。]{0,8}(?:專|秉|攝|用事|寵|臨朝))'
REALM = r'天下|四方'


def harmful(kind, body):
    words, harm, undo = WORDS[kind]
    if not re.search(words, body):
        return False
    if undo and re.search(undo, body):
        return False
    return not harm or bool(re.search(harm, body))


def parts():
    """[(heading, paragraph)] of the treatise."""
    out = []
    head = None
    for line in clean(page(VOL)).split('\n'):
        line = line.strip().lstrip('　 ')
        h = re.match(r'^=+\s*([^=]+?)\s*=+$', line)
        if h:
            head = h.group(1)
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


def wei_year(era, k):
    if not era:
        return None
    y = era[1] + k - 1
    return y if y <= era[2] else None


def sentences():
    """(part, when, year, month, sentence, body, dated, paragraph, told) of the treatise; when: (ruler, era, the year
    of the era).  A paragraph starts from the date of the first sentence of the paragraph before: the omens' sequels
    (四年十月，蘭陵民桓富反) do not carry their dates on."""
    pid = 0
    saved = (None, None, None, None, None)         # ruler, era, year, month, k
    last_part = None
    for part, p in parts():
        pid += 1
        if part != last_part:
            saved = (None, None, None, None, None)
            last_part = part
        ruler, era, year, month, k = saved
        after_comment = False
        for n, sent in enumerate(clauses(p)):
            rest = sent
            m = DATE_RE.match(rest)
            dated = bool(m and m.group(0))
            dayonly = dated and all(t.group('day') or not t.group(0).strip('，、')
                                    for t in re.finditer(DATE_TOKEN, m.group(0)))
            if not dated and (re.search(COMMENT, rest) or after_comment):
                after_comment = True                   # 其占曰：山岳配天…。山岳崩，諸侯有亡者。
            elif dated and not dayonly:
                after_comment = False
            if dated:
                for mm in re.finditer(DATE_TOKEN, m.group(0)):
                    r = mm.group('ruler') or mm.group('ruler2')
                    if r:
                        ruler, era = RULERS[r], None
                    z = mm.group('era') or mm.group('era2')
                    if z:
                        era = BY_NAME[z]
                        ruler = era[3]
                    if mm.group('year'):
                        k = S.cnum(mm.group('year'))
                        year = wei_year(era, k)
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
                    if mm.group('lost'):
                        month = None
                    if mm.group('season'):
                        month = mm.group('season')
            if n == 0:
                saved = (ruler, era, year, month, k)
            yield (part, (ruler, era, k), year, month, sent, rest[m.end():] if dated else rest, dated, pid,
                   after_comment and (dayonly or not dated))


def year_en(when, y):
    ruler, era, k = when
    return f'the {S.ordinal(k)} year of {ERA_EN[era[0]]} ({y})'


# ---------------------------------------------------------------- records
def counted(core):
    m = re.search(r'州郡(' + COUNT + r'+)', core)
    if m:
        return ('provinces and commanderies', S.cnum(m.group(1)), False)
    m = re.search(r'河南、北(' + COUNT + r'+)州', core)
    if m:
        return ('provinces south and north of the Yellow River', S.cnum(m.group(1)), False)
    m = re.search(r'河南(' + COUNT + r'+)州', core)
    if m:
        return ('provinces south of the Yellow River', S.cnum(m.group(1)), False)
    return None


def read(gaz):
    out = []
    left = collections.Counter()
    order = 0
    rows = list(sentences())
    used = set()
    made = set()
    for i, (part, when, year, month, sent, body, dated, pid, told) in enumerate(rows):
        if i in used or part not in KINDS:
            continue
        if (not dated and re.search(COMMENT, body)) or told:
            left['a comment of the treatise'] += 1
            continue
        core = re.split(CUT, body)[0]
        kinds = KINDS[part][0]
        kind = next((KIND_HAND[h] for h in KIND_HAND if h in core), None) or \
            next((k for k in kinds if harmful(k, core)), None)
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
            left['no year'] += 1
            continue
        nxt = rows[i + 1] if i + 1 < len(rows) else None
        if nxt and nxt[7] == pid and re.match(r'^[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]，至', nxt[4]):
            sent += nxt[4]                             # 有黑風…起於柔玄鎮…。甲辰，至於營州，東入於海。
            core += '，' + nxt[5]
            used.add(i + 1)
        if not dated and i and rows[i - 1][7] == pid and rows[i - 1][6] and (i - 1) not in used | made:
            sent = rows[i - 1][4] + sent
        ruler = when[0]
        sites, unplaced = gaz.sites(core, year, ruler)
        cnt = counted(core)
        note = None
        cap = capital_at(year, ruler)
        capsite = {'en': cap[0], 'lon': cap[1], 'lat': cap[2], 'kind': 'capital', 'zh': '', 'cc': 'CN'}
        if not sites:
            if cnt:
                sites = [dict(capsite, kind='count')]
                note = ('count', cnt, cap[0])
            elif kind == 'earthquake' and not unplaced:
                sites = [capsite]
                note = ('noplace', cap[0])
            elif re.search(REALM, core):
                sites = [dict(capsite, kind='realm')]
                note = ('realm', cap[0])
            else:
                left['no place we can tell' + (' (only provinces the map cannot place)' if unplaced else '')] += 1
                gaz.missed['no place: ' + core[:24]] += 1
                continue
        elif cnt:
            note = ('plus', cnt)
        elif re.search(REALM, core):
            note = ('realmplus',)
        cs = S.clusters(sites, 400 if kind == 'earthquake' else 150)
        made.add(i)
        for k, c in enumerate(cs):
            order += 1
            out.append({'part': part, 'kind': kind, 'when': when, 'y': year, 'month': month, 'sent': sent,
                        'sites': c, 'others': [s for j, cc in enumerate(cs) if j != k for s in cc],
                        'unplaced': unplaced, 'note': note, 'order': order})
    return out, left


def load_known(data):
    """{year: [(label, lon, lat)]} of our disasters in East Asia, 380 to 560 (but ours, tp1lw…)."""
    known = collections.defaultdict(list)
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < 380 or int(m.group(1)) > 560:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []):
            if str(e.get('i', '')).startswith('tp1lw'):
                continue
            y, lo, la = e.get('y'), e.get('lo'), e.get('la')
            if y is None or lo is None or la is None or not 380 <= y <= 560:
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
        if re.search(EN_WORDS[r['kind']], label, re.I) and S.km(a, (lo, la)) <= most:
            return label
    return None


def count_en(cnt):
    return f"{'more than ' if cnt[2] else ''}{cnt[1]} {cnt[0]}"


HOMOPHONE = set('冀濟瀛營齊岐涇荊涼梁')     # Ji, Ying, Qi, Jing and Liang provinces: two each; the label adds the character


def short_en(s, bare=False):
    """A place's name without its seat (Qing province; Ji province (冀)); bare: a province's name alone (Ji (冀))."""
    if s['kind'] == 'capital':
        return 'the capital'
    name = re.sub(r' \([^()]*(?:\([^()]*\)[^()]*)?\)$', '', s['en'])
    if s['kind'] != 'prov' or s['stem'] == '司':
        return name
    base = name[:-len(' province')]
    tag = f" ({s['stem']})" if s['stem'] in HOMOPHONE else ''
    return base + tag if bare else f'{base} province{tag}'


def names_wei(c, most=4):
    """The names of a cluster's places for a label: one place with its seat; more without (Qing, Qi, Guang, and South
    Qing provinces; Hedong, Zhengping, and Pingyang), the first three and how many more past four."""
    if len(c) == 1:
        return short_en(c[0]) if c[0]['kind'] == 'region' else c[0]['en']
    names = [short_en(s) for s in c]
    if len(names) > most:
        return ', '.join(names[:3]) + f', and {len(names) - 3} more'
    if all(s['kind'] == 'prov' and s['stem'] != '司' for s in c):
        return S.join_en([short_en(s, bare=True) for s in c]) + ' provinces'
    if all(s['kind'] == 'garrison' for s in c):
        return 'the ' + S.join_en([n[len('the '):-len(' garrison')] for n in names]) + ' garrisons'
    return S.join_en(names)


def ground_noun(text):
    if re.search(r'山[^，。；]{0,4}(?:崩|頹|判解)|崩[^，。；]{0,2}山|(?:崖|岸)[^，。；]{0,2}(?:崩|隕)', text):
        return 'Landslides'
    return 'The ground sank' if '陷' in text else 'The ground split'


def place_note(s0):
    if s0['kind'] == 'prov' and s0['stem'] == '司':
        return PROV_NOTE['司']
    if s0['kind'] == 'prov':
        return " The map puts it at the province's seat." + PROV_NOTE.get(s0['stem'], '')
    if s0['kind'] == 'garrison':
        return ' The map puts it at the garrison (鎮).'
    if s0['kind'] == 'unit' and s0.get('own') is False:
        return f" The map puts it at the seat of its province, {s0['prov']}."
    if s0['kind'] == 'unit':
        return " The map puts it at the commandery's seat."
    if s0['kind'] == 'landmark':
        return LANDMARK[s0['zh']][3]
    if s0['kind'] == 'region':
        return f" It names a region, {s0['en']}: the map puts it at its middle."
    return ''


def record(r, n, folded):
    c = r['sites']
    s0 = c[0]
    when = year_en(r['when'], r['y']) + (', ' + S.month_en(r['month']) if r['month'] else '')
    hand = next((LABEL_HAND[h] for h in LABEL_HAND if h in r['sent']), None)
    noun = (ground_noun(r['sent']) if r['kind'] == 'landslides' else
            'Great cold' if r['kind'] == 'snow' and '雪' not in r['sent'] else
            'A deadly fire' if r['kind'] == 'fire' and re.search('殺|死', r['sent']) else NOUN[r['kind']])
    note = r['note']
    if hand:
        label = hand
    elif s0['kind'] == 'capital' and note and note[0] == 'plus':
        label = f"{noun} in {s0['en'].split(', ', 1)[1]}, the capital, and {count_en(note[1])}"
    elif s0['kind'] == 'capital' and note and note[0] == 'realmplus':
        label = f"{noun} in {s0['en'].split(', ', 1)[1]}, the capital, and across the realm"
    elif s0['kind'] == 'count':
        label = f"{noun} in {count_en(note[1])}"
    elif s0['kind'] == 'realm':
        label = f"{noun} across the realm"
    elif s0['kind'] == 'landmark' and r['kind'] == 'landslides':
        label = f"{noun} on {names_wei(c)}"
    else:
        label = f"{noun} in {names_wei(c)}"
        if note and note[0] == 'plus':
            label += f" and {count_en(note[1])}"
    d = (f"Recorded in the Book of Wei (魏書), the treatise of omens (靈徵志), among {KINDS[r['part']][1]}: {when}: "
         f"{S.quote_of(r['sent'])}.")
    if note and note[0] == 'noplace':
        d += f" It names no place: the map puts it at {note[1]}."
    elif note and note[0] == 'realm':
        d += f" It tells of the whole realm: the map puts it at {note[1]}."
    elif note and note[0] == 'count':
        d += f" It names no place, only how many {note[1][0]} had it: the map puts it at {note[2]}."
    else:
        d += place_note(s0)
        if note and note[0] == 'plus':
            d += f" It counts {count_en(note[1])} besides, but does not name them."
        if note and note[0] == 'realmplus':
            d += ' It tells of the realm besides (四方).'
    if len(c) > 1:
        d += ' The places named here: ' + S.join_en([s['en'] for s in c]) + '.'
    if r['others']:
        d += (' It names ' + S.join_en([s['en'] for s in r['others'][:6]]) +
              (' and more' if len(r['others']) > 6 else '') + ' too.')
    if r['unplaced']:
        d += f" It names {S.join_en(sorted(set(r['unplaced'])))} as well, which the map does not place."
    if folded:
        times = len(folded)
        months = list(dict.fromkeys(S.month_en(f['month']) for f in folded if f['month']))
        d += (' The treatise tells of it ' + ('once more' if times == 1 else f'{times} more times') + ' that year' +
              (' (' + ', '.join(months) + ')' if months else '') + '.')
    return {'i': f"tp1lw{r['y']}x{n}", 'l': label, 'y': r['y'],
            't': 'epidemic' if r['kind'] == 'epidemic' else 'disaster', 's': 1, 'src': link(VOL),
            'srcn': 'Book of Wei, treatise of omens (vol. 112A)', 'ds': 'public domain', 'd': d,
            'lo': round(s0['lon'], 3), 'la': round(s0['lat'], 3), 'ap': 1, 'mc': s0.get('cc') or 'CN'}


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else os.path.join(TOOLS, '..', 'data')
    out_path = args[args.index('--out') + 1] if '--out' in args else os.path.join(TOOLS, 'curated', 'added',
                                                                                 'weishu_lingzheng.json')
    S.load_trad()
    for a, b in S.TRAD.items():
        S.TRAD_BACK.setdefault(b, a)
    gaz = Gazetteer()
    recs, left = read(gaz)
    log('places:', dict(gaz.how))
    groups = collections.OrderedDict()
    for r in recs:
        s0 = r['sites'][0]
        where = (f"{s0['en']}|{r['note'][1]}" if s0['kind'] == 'count' else s0['en'])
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
    obj = {'source': ('the Book of Wei (魏書), the treatise of omens (靈徵志), the punctuated text of Wikisource '
                      '(public domain), ' + 'https://zh.wikisource.org/wiki/' +
                      urllib.parse.quote(BOOK.replace(' ', '_')) + ', as tools/weishu_lingzheng.py reads it'),
           'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    log('wrote', out_path)


if __name__ == '__main__':
    main()
