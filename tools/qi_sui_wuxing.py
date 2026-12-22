#!/usr/bin/env python3
"""Disasters of 479 to 618 in China from the treatises of the Five Elements (五行志) of the Book of Southern Qi (南齊書,
卷十九, by Xiao Zixian) and of the Book of Sui (隋書, 卷二十二、二十三), placed at the provinces (州), commanderies,
counties, regions and landmarks they name.  The texts are the punctuated ones of Wikisource (維基文庫點校本,
public domain; Wikisource marks the Book of Sui's volumes as not yet proofread); the seats are set by hand (SOUTH,
EAST, WEST).

What it reads.  The Book of Southern Qi's treatise has no headings: its parts begin with a sentence of the commentary
(貌傳曰…, 火，南方…, 思心傳曰…), which QI_HEADS turns into the heading of what follows.  The Book of Sui's tells
the omens of the Liang, the Chen, the Eastern Wei, the Northern Qi, the Northern Zhou and the Sui; its first volume's
parts begin with a sentence of the 洪範五行傳 or a mark (○旱), its second's with a heading (==常風==).  A sentence is the
state's whose era it names (ERAS: no era name is shared by two of these states), and a sentence with no era goes on
in the era of the paragraph's first sentence, or of the first sentence of the paragraph before.  A sentence is read as
a disaster of its heading's kinds (SECTIONS) as tools/songshu_wuxing.py reads the Book of Song's: the words of its
kind and, for winds, frosts, snows, fires and storm floods, the harm it did.  The comments (是時…之應也) and what an
omen foretold are not records.  Three disasters are told under the omens' headings and are kept by hand (HAND): the
floods of 495 in Jian'an and of 485 in Shangyu after the great birds, and the drought and epidemic of 547-548 in the
Liang's provinces after the child who called himself the demon of drought and plague.  A date of more than one year
(建武二年、三年、四年) is put in the first, and the record says so.

Places.  The south's (SOUTH: the Southern Qi's, the Liang's and the Chen's) and the north's provinces, commanderies,
counties, regions and landmarks: the Eastern Wei's and the Northern Qi's (EAST) and the Northern Zhou's and the Sui's
(WEST), at the seats of the time.  The regions (山東, the plain east of the mountains; 河南; 河北; 關中; 三吳; the
commanderies of Yan, Dai, Qi and Lu) are put at their middles.  A province we cannot place (the Liang's Xu, Yan and Yu
provinces; the Eastern Wei's 絳 and 秦) is named in the description and not put on the map.  The capital (京師, 京都,
建康) is the state's: Jiankang for the Southern Qi, the Liang (Jiangling under Emperor Yuan, 552-554) and the Chen;
Ye for the Eastern Wei and the Northern Qi; Chang'an for the Northern Zhou and the Sui until 582, then Daxing.  A fire
in a palace hall (琬琰殿火) is put at the capital's palace.  An earthquake that names no place is put at the
capital, as felt there; a disaster of the whole realm (天下) is put there with a note; any other sentence with no place
is left out.  Records are clustered, folded and checked against our events as in tools/songshu_wuxing.py.

Output: tools/curated/added/qi_sui_wuxing.json, ids tp1lq{year}x{n} (Southern Qi) and tp1lu{year}x{n} (Sui).  Usage:
    python3 tools/qi_sui_wuxing.py --data data [--out FILE]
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
BOOKS = {'qi': ('南齊書 (維基文庫點校本)', ('19',), 'Book of Southern Qi', '南齊書', 'tp1lq'),
         'sui': ('隋書 (維基文庫點校本)', ('22', '23'), 'Book of Sui', '隋書', 'tp1lu')}
log = S.log
NUMS = S.NUMS
COUNT = '[一二三四五六七八九十百]'


def title_of(book, vol):
    return f'{BOOKS[book][0]}/卷{vol}'


def page(book, vol):
    t = title_of(book, vol)
    url = 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(t.replace(' ', '_')) + '?action=raw'
    raw = fetch(url, cache_key='early|' + t, ext='.txt', min_gap=12.0)
    return raw.decode('utf-8') if isinstance(raw, bytes) else raw


def link(book, vol):
    return 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title_of(book, vol))


# ---------------------------------------------------------------- dates
ERAS = [('song', '泰始', 465, 471, 'Taishi'), ('song', '泰豫', 472, 472, 'Taiyu'), ('song', '元徽', 473, 477, 'Yuanhui'),
        ('song', '昇明', 477, 479, 'Shengming'),
        ('qi', '建元', 479, 482, 'Jianyuan'), ('qi', '永明', 483, 493, 'Yongming'), ('qi', '隆昌', 494, 494, 'Longchang'),
        ('qi', '延興', 494, 494, 'Yanxing'), ('qi', '建武', 494, 498, 'Jianwu'), ('qi', '永泰', 498, 498, 'Yongtai'),
        ('qi', '永元', 499, 501, 'Yongyuan'), ('qi', '中興', 501, 502, 'Zhongxing'),
        ('liang', '天監', 502, 519, 'Tianjian'), ('liang', '普通', 520, 527, 'Putong'),
        ('liang', '大通', 527, 529, 'Datong (大通)'), ('liang', '中大通', 529, 534, 'Zhongdatong (中大通)'),
        ('liang', '大同', 535, 546, 'Datong (大同)'), ('liang', '中大同', 546, 547, 'Zhongdatong (中大同)'),
        ('liang', '太清', 547, 549, 'Taiqing'), ('liang', '大寶', 550, 551, 'Dabao'),
        ('liang', '承聖', 552, 555, 'Chengsheng'), ('liang', '紹泰', 555, 556, 'Shaotai'),
        ('liang', '太平', 556, 557, 'Taiping'),
        ('chen', '永定', 557, 559, 'Yongding'), ('chen', '天嘉', 560, 566, 'Tianjia'),
        ('chen', '天康', 566, 566, 'Tiankang'), ('chen', '光大', 567, 568, 'Guangda'),
        ('chen', '太建', 569, 582, 'Taijian'), ('chen', '至德', 583, 586, 'Zhide'), ('chen', '禎明', 587, 589, 'Zhenming'),
        ('ewei', '天平', 534, 537, 'Tianping'), ('ewei', '元象', 538, 539, 'Yuanxiang'),
        ('ewei', '興和', 539, 542, 'Xinghe'), ('ewei', '武定', 543, 550, 'Wuding'),
        ('nqi', '天保', 550, 559, 'Tianbao'), ('nqi', '乾明', 560, 560, 'Qianming'), ('nqi', '皇建', 560, 561, 'Huangjian'),
        ('nqi', '太寧', 561, 562, 'Taining'), ('nqi', '河清', 562, 565, 'Heqing'), ('nqi', '天統', 565, 569, 'Tiantong'),
        ('nqi', '武平', 570, 576, 'Wuping'), ('nqi', '隆化', 576, 576, 'Longhua'), ('nqi', '承光', 577, 577, 'Chengguang'),
        ('wwei', '大統', 535, 551, 'Datong (大統)'),
        ('zhou', '武成', 559, 560, 'Wucheng'), ('zhou', '保定', 561, 565, 'Baoding'), ('zhou', '天和', 566, 572, 'Tianhe'),
        ('zhou', '建德', 572, 578, 'Jiande'), ('zhou', '宣政', 578, 578, 'Xuanzheng'),
        ('zhou', '大成', 579, 579, 'Dacheng'),
        ('zhou', '大象', 579, 580, 'Daxiang'), ('zhou', '大定', 581, 581, 'Dading'),
        ('sui', '開皇', 581, 600, 'Kaihuang'), ('sui', '仁壽', 601, 604, 'Renshou'), ('sui', '大業', 605, 618, 'Daye'),
        ('sui', '義寧', 617, 618, 'Yining')]
ERA = {z: (st, z, a, b, en) for st, z, a, b, en in ERAS}
ERA_RE = '|'.join(sorted(ERA, key=len, reverse=True))
STATE_EN = {'qi': 'the Southern Qi', 'liang': 'the Liang', 'chen': 'the Chen', 'ewei': 'the Eastern Wei',
            'nqi': 'the Northern Qi', 'wwei': 'the Western Wei', 'zhou': 'the Northern Zhou', 'sui': 'the Sui'}
PREFIX = re.compile(r'^(?P<dyn>東魏|西魏|後魏|北齊|後齊|南齊|北周|後周|梁|陳|齊|周|隋|宋)?'
                    r'(?P<ruler>後主|文宣帝|孝昭帝|武成帝|廢帝|煬帝|高祖|世祖|太祖|簡文帝|武帝|宣帝|靜帝|明帝|文帝|元帝|'
                    r'敬帝|恭帝)?')


def capital(state, year):
    """(label, lon, lat, city) of the state's capital in the year."""
    if state in ('song', 'qi', 'liang', 'chen'):
        if state == 'liang' and 552 <= year <= 554:
            return ('the capital, Jiangling', 112.19, 30.35, 'Jiangling')
        return ('the capital, Jiankang (Nanjing)', 118.78, 32.05, 'Jiankang (Nanjing)')
    if state in ('ewei', 'nqi'):
        return ('the capital, Ye (Linzhang)', 114.36, 36.32, 'Ye (Linzhang)')
    if state in ('wwei', 'zhou') or year < 583:
        return ("the capital, Chang'an (Xi'an)", 108.88, 34.31, "Chang'an (Xi'an)")
    return ("the capital, Daxing (Xi'an)", 108.94, 34.26, "Daxing (Xi'an)")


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
# A province's value None: named, not placed.
SOUTH = {
    'prov': {'揚': ('Yang province (Jiankang, Nanjing)', 118.78, 32.05),
             '青': ('Qing province (Yuzhou, Lianyungang)', 119.30, 34.65),
             '徐': None, '兗': None, '豫': None},
    'units': {'丹陽': ('Danyang (Jiankang, Nanjing)', 118.78, 32.05),
              '吳': ('Wu commandery (Suzhou)', 120.62, 31.32),
              '吳興': ('Wuxing (Wucheng, Huzhou)', 120.09, 30.87),
              '義興': ('Yixing (Yangxian, Yixing)', 119.82, 31.36),
              '晉陵': ('Jinling (Changzhou)', 119.95, 31.78),
              '會稽': ('Kuaiji (Shanyin, Shaoxing)', 120.58, 30.00),
              '豫章': ('Yuzhang (Nanchang)', 115.89, 28.68),
              '建安': ("Jian'an (Jian'ou)", 118.32, 27.03)},
    'towns': {'上虞': ('Shangyu', 120.87, 30.03), '石陽': ('Shiyang county (Luling, Jishui)', 115.14, 27.21),
              '曲江': ('Qujiang county (Shixing, Shaoguan)', 113.60, 24.81), '太末': ('Taimo (Longyou)', 119.17, 29.03),
              '信安': ("Xin'an (Quzhou)", 118.87, 28.94), '豐安': ("Feng'an (Pujiang)", 119.89, 29.45),
              '朐山': ('Qushan (Lianyungang)', 119.20, 34.58)},
    'landmark': {'石頭': ('Shitou, the fort of Jiankang (Nanjing)', 118.74, 32.06, '')},
    'region': {'三吳': ('the Three Wu (Wu, Wuxing, Kuaiji)', 120.30, 30.60,
                       " It names the Three Wu (三吳: the commanderies of Wu, Wuxing and Kuaiji): the map puts it at "
                       "their middle.")},
    'capital': ('京師', '京邑', '京都', '建康')}
EAST = {
    'prov': {'并': ('Bing province (Jinyang, Taiyuan)', 112.47, 37.72),
             '並': ('Bing province (Jinyang, Taiyuan)', 112.47, 37.72),
             '肆': ('Si province (Jiuyuan, Xinzhou)', 112.73, 38.42),
             '汾': ('Fen province (Xihe, Fenyang)', 111.79, 37.26),
             '建': ('Jian province (Gaodu, Jincheng)', 112.85, 35.49),
             '晉': ('Jin province (Pingyang, Linfen)', 111.52, 36.08),
             '陝': ('Shan province (Shan, Sanmenxia)', 111.20, 34.77),
             '兗': ('Yan province (Xiaqiu, Yanzhou)', 116.83, 35.55),
             '趙': ('Zhao province (Pingji, Zhao county)', 114.78, 37.75),
             '魏': ('Wei (around Ye)', 114.36, 36.32),
             '幽': ('You province (Ji, Beijing)', 116.35, 39.88),
             '絳': None, '秦': None},
    'units': {'廣宗': ('Guangzong commandery (Wei county)', 115.30, 37.00),
              '西河': ('Xihe (Xicheng, Fenyang)', 111.79, 37.26)},
    'towns': {},
    'landmark': {},
    'region': {'山東': ('the lands east of the mountains (山東)', 116.00, 36.50,
                       " It names the lands east of the mountains (山東: the plain of Hebei, Henan and Shandong): the "
                       "map puts it at their middle."),
               '河南': ('the lands south of the Yellow River (河南)', 114.30, 34.40,
                       " It names the lands south of the Yellow River (河南): the map puts it at their middle."),
               '河北': ('the lands north of the Yellow River (河北)', 115.50, 38.00,
                       " It names the lands north of the Yellow River (河北): the map puts it at their middle.")},
    'capital': ('京師', '京都')}
WEST = {
    'prov': {'并': ('Bing province (Jinyang, Taiyuan)', 112.47, 37.72),
             '岐': ('Qi province (Yong, Fengxiang)', 107.39, 34.52),
             '雍': ("Yong province (Daxing, Xi'an)", 108.94, 34.26),
             '秦': ('Qin province (Shanggui, Tianshui)', 105.72, 34.58),
             '隴': ('Long province (Qianyuan, Long county)', 106.85, 34.89),
             '梁': ('Liang (梁) province (Nanzheng, Hanzhong)', 107.03, 33.07),
             '涼': ('Liang (涼) province (Guzang, Wuwei)', 102.64, 37.93),
             '幽': ('You province (Ji, Beijing)', 116.35, 39.88)},
    'units': {'西河': ('Xihe (Xicheng, Fenyang)', 111.79, 37.26)},
    'towns': {},
    'landmark': {'砥柱': ('Dizhu, the gorge of the Yellow River (Sanmenxia)', 111.35, 34.83,
                         ' Dizhu (砥柱) is the rock in the Yellow River at Sanmenxia.')},
    'region': {'山東': EAST['region']['山東'], '河南': EAST['region']['河南'], '河北': EAST['region']['河北'],
               '關中': ('the land within the passes (Guanzhong)', 108.60, 34.40,
                       " It names the land within the passes (關中, the Wei valley): the map puts it at its middle."),
               '燕': ('the commanderies of Yan (around Beijing)', 116.20, 39.70,
                     " It names the commanderies of the old land of Yan (燕, around Beijing): the map puts it at "
                     "their middle."),
               '代': ('the commanderies of Dai (around Yanmen)', 112.96, 39.07,
                     " It names the commanderies of the old land of Dai (代, north Shanxi): the map puts it at their "
                     "middle."),
               '齊': ('the commanderies of Qi (around Jinan)', 117.50, 36.60,
                     " It names the commanderies of the old land of Qi (齊, north Shandong): the map puts it at their "
                     "middle."),
               '魯': ('the commanderies of Lu (around Qufu)', 116.99, 35.58,
                     " It names the commanderies of the old land of Lu (魯, south Shandong): the map puts it at their "
                     "middle.")},
    'capital': ('京師', '京都')}
TABLES = {'qi': SOUTH, 'liang': SOUTH, 'chen': SOUTH, 'ewei': EAST, 'nqi': EAST, 'wwei': WEST, 'zhou': WEST,
          'sui': WEST}
OLD_LANDS = '燕代齊魯'                                    # only in a list: 燕、代、齊、魯諸郡
PROV_NOTE = {('SOUTH', '青'): " The Liang's Qing province was at Yuzhou (郁洲), by Lianyungang, where the south had set "
                             "it up after it lost Shandong in 469.",
             ('EAST', '魏'): " The Northern Qi had no Wei province: the map puts 魏 at Ye, the old Wei commandery."}
SCAN_FIX = {'並、晉已西五州': '並、晉二州已西五州', '秦、隴壓死': '秦、隴二州壓死', '岐、雍地震': '岐、雍二州地震'}
SEP = '、'
TITLE = r'刺史|太守|內史|王|公|侯|為'
LABEL_HAND = {'西河地陷': 'The ground sank and burned in Xihe',
              '忽為回風所飄': 'A whirlwind in Xihe threw a man, his mule and a cart into the air'}
NOTE_HAND = {'禎明三年六月丁巳': ' The Chen fell in the first month of 589 (禎明三年正月), so the year may be wrong in the '
                             'text.'}
# (words in the sentence, kind, place, the next sentence tells it): disasters told under the omens' headings
HAND = [('有大鳥集建安', 'floods', '建安', True),                 # 建武二年，有大鳥集建安…。其年，郡大水。
        ('大鳥集會稽上虞', 'floods', '上虞', True),               # 三年，大鳥集會稽上虞。其年，縣大水。
        ('自是旱疫者二年', 'epidemic', '揚州、徐州、兗州、豫州', False)]  # 梁太清元年 … 自是旱疫者二年，揚、徐、兗、豫尤甚。


def alt(words):
    return '|'.join(re.escape(w) for w in sorted(words, key=len, reverse=True))


def table_name(t):
    return 'SOUTH' if t is SOUTH else 'EAST' if t is EAST else 'WEST'


class Gazetteer:
    def __init__(self, t):
        self.t = t
        p, u = alt(t['prov']), alt(t['units'])
        self.plist = re.compile(rf'(?P<items>(?:(?:{p})州?{SEP})*(?:{p}))(?P<n>{COUNT}+|等諸|諸)?州')
        self.ulist = re.compile(rf'(?P<items>(?:(?:{u})郡?{SEP})*(?:{u}))(?:{COUNT}+郡|郡)')
        regions = [r for r in t['region'] if r not in OLD_LANDS]
        self.region = re.compile(alt(regions)) if regions else None
        self.old = re.compile(rf'[{OLD_LANDS}](?:、[{OLD_LANDS}])+(?:緣邊)?諸郡') if any(
            r in OLD_LANDS for r in t['region']) else None
        singles = [x for x in t['units'] if len(x) > 1] + list(t['towns']) + [w + '縣' for w in t['towns']] + \
            list(t['landmark']) + list(t['capital'])
        self.single = re.compile(rf'(?P<w>{alt(singles)})')
        self.split_p = re.compile(p)
        self.split_u = re.compile(u)

    def sites(self, body, cap, how):
        """([site], [names not placed]) of a sentence's places; cap is the state's capital."""
        t = self.t
        for a, b in SCAN_FIX.items():
            body = body.replace(a, b)
        masked = list(body)
        found = []

        def take(rx, kind):
            if rx is None:
                return
            for m in rx.finditer(''.join(masked)):
                found.append((m.start(), m.end(), kind, m))
                for i in range(m.start(), m.end()):
                    masked[i] = '　'
        take(self.old, 'old')
        take(self.region, 'region')
        take(self.plist, 'plist')
        take(self.ulist, 'ulist')
        take(self.single, 'single')
        found.sort(key=lambda f: f[0])
        out, unplaced = [], []
        for idx, (a, e, kind, m) in enumerate(found):
            nxt = found[idx + 1] if idx + 1 < len(found) else None
            qualifies = nxt is not None and nxt[0] == e and nxt[2] == 'single'
            titled = bool(re.match(TITLE, body[e:e + 2]))
            if kind == 'old':
                for ch in re.findall(rf'[{OLD_LANDS}]', m.group(0)):
                    en, lon, lat, _ = t['region'][ch]
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'region', 'zh': ch})
            elif kind == 'region':
                en, lon, lat, _ = t['region'][m.group(0)]
                out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'region', 'zh': m.group(0)})
            elif kind == 'plist':
                if titled or qualifies:
                    continue
                for st in self.split_p.findall(m.group('items')):
                    if t['prov'][st] is None:
                        unplaced.append(st)
                        continue
                    en, lon, lat = t['prov'][st]
                    how['province'] += 1
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'prov', 'zh': st + '州', 'stem': st,
                                'note': PROV_NOTE.get((table_name(t), st), '')})
            elif kind == 'ulist':
                if titled or qualifies:
                    continue
                for st in self.split_u.findall(m.group('items')):
                    en, lon, lat = t['units'][st]
                    how['commandery'] += 1
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'unit', 'zh': st})
            else:
                w = m.group('w')
                key = w[:-1] if w.endswith('縣') and w[:-1] in t['towns'] else w
                if titled:
                    continue
                if key in t['capital']:
                    out.append({'en': cap[0], 'lon': cap[1], 'lat': cap[2], 'kind': 'capital', 'zh': w})
                elif key in t['landmark']:
                    en, lon, lat, _ = t['landmark'][key]
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'landmark', 'zh': key})
                elif key in t['towns']:
                    en, lon, lat = t['towns'][key]
                    how['county'] += 1
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'town', 'zh': key})
                else:
                    if qualifies:
                        continue                       # 會稽上虞: the county
                    en, lon, lat = t['units'][key]
                    how['commandery'] += 1
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'unit', 'zh': key})
        uniq = []
        for s in out:
            s['cc'] = 'CN'
            if not any(S.km((s['lon'], s['lat']), (x['lon'], x['lat'])) < 8 for x in uniq):
                uniq.append(s)
        return uniq, list(dict.fromkeys(unplaced))


# ---------------------------------------------------------------- the treatises' parts
SECTIONS = {'恆雨': (('floods', 'a storm'), 'the constant rains (常雨)'),
            '大雨雪': (('snow',), 'the great snows (大雨雪)'),
            '雨雹': (('hail',), 'the hail (雨雹)'),
            '火不炎上': (('fire',), 'the fires (火不炎上)'),
            '水不潤下': (('floods',), 'the floods (水不潤下)'),
            '稼穡不成': (('famine',), 'the failed harvests (稼穡不成)'),
            '恆暘': (('drought', 'famine'), 'the droughts (常暘)'),
            '恆寒': (('frost', 'snow', 'hail'), 'the cold (寒)'),
            '蝗蟲': (('locusts',), 'the locusts (蟲妖)'),
            '恆風': (('a storm', 'earthquake'), 'the winds (常風)'),
            '山崩': (('landslides',), 'the landslides (山崩)'),
            '地震': (('earthquake',), 'the earthquakes (地震)'),
            '沴土': (('earthquake', 'landslides'), 'the disorders of the earth (木金水火沴土)')}
OMENS = 'the omens'
PART_EN = {'羽蟲之孽': 'the omens of the feathered creatures (羽蟲之孽)',
           '裸蟲之孽': 'the omens of the naked creatures (裸蟲之孽)'}
# the Book of Southern Qi: the sentence of the commentary a part begins with, and the part's heading
QI_HEADS = [('木傳曰', '木'), ('貌傳曰', '恆雨'), ('傳曰：「大雨雪', '大雨雪'), ('傳曰：「雷於天地', '雷'),
            ('傳曰：「雨雹', '雨雹'), ('貌傳又曰', '服妖'), ('火，南方', '火不炎上'), ('傳又曰：「犯上者', '草妖'),
            ('劉歆視傳', '羽蟲之孽'), ('傳曰：「維水沴火', '赤眚'), ('思心傳曰', '恆風'), ('傳又曰：「山之於地', '山崩'),
            ('傳又曰：「雷電所擊', '雷電'), ('傳又曰：「土氣亂者', '地震'), ('金者，西方', '金'),
            ('言傳曰：「言易之道', '恆暘'), ('言傳曰：「下既悲苦', '詩妖'), ('言傳曰：「言氣傷', '白眚'),
            ('水，北方', '水不潤下'), ('傳曰：「極陰氣動', '魚孽'), ('聽傳曰', '鼓妖'), ('傳曰：「皇之不極', '常陰'),
            ('傳曰：「易曰', '馬禍'), ('京房易傳曰', '人痾'), ('贊曰', '贊')]
# the Book of Sui: its first volume's parts begin with the 洪範五行傳 or a mark (○旱), its second's with a heading
SUI_INTRO = [('《洪範五行傳》曰：「木者', '木'), ('《洪範五行傳》曰：「金者', '金'),
             ('《洪範五行傳》曰：「火者', '火不炎上'), ('《洪範五行傳》曰：「水者', '水不潤下'),
             ('《洪範五行傳》曰：「土者', '稼穡不成'), ('《洪範五行傳》曰：「貌之不恭', '貌'),
             ('《洪範五行傳》曰：「言之不從', '言'), ('《洪範五行傳》曰：「視之不明', '視'),
             ('《洪範五行傳》曰：「聽之不聰', '聽'), ('《洪範五行傳》曰：「思心不容', '思心'),
             ('《洪範五行傳》曰：「皇之不極', '皇極')]
SUI_MARK = {'常雨水': '恆雨', '大雨雪': '大雨雪', '大雨雹': '雨雹', '旱': '恆暘', '寒': '恆寒', '蟲妖': '蝗蟲',
            '常風': '恆風', '木金水火沴土': '沴土'}

WORDS = dict(S.WORDS)
WORDS['floods'] = (S.WORDS['floods'][0] + r'|水雨(?:傷|害|損)', None, S.WORDS['floods'][2])
WORDS['a storm'] = (S.WORDS['a storm'][0], S.WORDS['a storm'][1] + r'|摧|倒|殺|濤[^，。；]{0,2}入', S.WORDS['a storm'][2])
WORDS['fire'] = (S.WORDS['fire'][0], S.WORDS['fire'][1] + r'|[千萬][^，。；]{0,4}閒', None)
WORDS['snow'] = (S.WORDS['snow'][0], S.WORDS['snow'][1] + r'|害', S.WORDS['snow'][2])     # 青州雪，害苗稼
DAMAGE = r'壞|裂|崩|陷|死|傷|壓|圮|頹|覆|漂|溺'           # what the sentence after an earthquake or a flood may tell
WORDS['landslides'] = (r'山[^，。；]{0,4}(?:崩|頹|裂)|崩[^，。；]{0,2}山|(?:崖|岸)[^，。；]{0,2}(?:崩|隕)|'
                       r'地(?:陷|裂|坼)|地[^，。；]{0,4}(?:陷|裂|坼)', None, r'廟|陵崩|門|墉|齋|如水有影')
WORDS['earthquake'] = (r'地[^，。；]{0,5}震|地[^，。；]{0,3}動|(?<!雷)震(?:裂|動|壞)|(?<!雷)大震', None, None)
NOUN = dict(S.NOUN)
EN_WORDS = dict(S.EN_WORDS)
MONTH = S.MONTH
DATE_TOKEN = (r'(?:(?P<era>' + ERA_RE + r')?(?P<year>元|[' + NUMS + r']+)年|(?P<era2>' + ERA_RE + r')(?P<when>初|中|末)|'
              r'(?P<this>是歲|是年|是月|是日|是夕|是夜|其明年|明年|翌日|是春|是夏|是秋|是冬|其年|其月|其日)|'
              r'(?P<month>' + MONTH + r')|(?P<season>[春夏秋冬])(?![^，。]{0,6}州)|'
              r'(?P<day>[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥](?:朔|晦)?|朔(?![、州])|晦)|'
              r'(?:初|上|中|下)旬|[一二三四五六七八九十]+日|夜|晝|旦)')
DATE_RE = re.compile(r'^(?:(?:' + DATE_TOKEN + r')[、，]?)+')
YEAR_AHEAD = re.compile(r'，(?=(?:' + ERA_RE + r')?[' + NUMS + r']+年(?:[，、春夏秋冬]|' + MONTH + r'))')
COMMENT = (r'是時|於時|之應|之罰|之咎|之象|之妖|之徵|徵也|之驗|其應|天戒|天誡|天意|若曰|京房|劉向|劉歆|班固|揚雄|洪範|'
           r'說曰|傳曰|占曰|占同|同占|茲謂|厥|《|『|』|^時|^此|^初|^故|^其後|^後|^然|^蓋|^一曰|^或曰|^及|^至|^先是|'
           r'以為|識者|^近|^曰')
CUT = r'，(?=此|是時|於時|是其|是為|故(?!鄣)|蓋(?!地)|天戒|天誡|京房|先是|時(?!加))'
REALM = r'天下|四方'


def harmful(kind, body):
    words, harm, undo = WORDS[kind]
    if not re.search(words, body):
        return False
    if undo and re.search(undo, body):
        return False
    return not harm or bool(re.search(harm, body))


def parts(book):
    """[(volume, heading, paragraph)] of a book's treatise."""
    out = []
    for vol in BOOKS[book][1]:
        head = None
        for line in clean(page(book, vol)).split('\n'):
            line = line.strip().lstrip('　 ')
            if not line or line.startswith(('{{', '|', '}}', '__')):
                continue
            if line.startswith('=') and '校勘記' in line:
                break
            h = re.match(r'^=+\s*([^=]+?)\s*=+$', line)
            if h:
                head = SUI_MARK.get(h.group(1).strip('【】'), h.group(1).strip('【】'))
                continue
            if line.startswith('○'):
                head = SUI_MARK.get(line[1:].strip(), line[1:].strip())
                continue
            intro = QI_HEADS if book == 'qi' else SUI_INTRO
            hit = next((p for w, p in intro if line.startswith(w)), None)
            if hit:
                head = hit
                continue
            out.append((vol, head, line))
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
        # 九年，山東又蝗，十年，幽州大蝗: a new year after a comma, once the clause has told something
        while True:
            cut = None
            for m in YEAR_AHEAD.finditer(cur):
                head = cur[:m.start()]
                d = DATE_RE.match(PREFIX.sub('', head, count=1))
                if not d or len(PREFIX.sub('', head, count=1)) > len(d.group(0).rstrip('，、')):
                    cut = m.start()
                    break
            if cut is None:
                break
            out.append(cur[:cut])
            cur = cur[cut + 1:]
        out.append(cur)
    return [x.strip() for x in out if x.strip()]


def sentences(book):
    """(vol, part, state, era, year, month, sentence, body, dated, paragraph, told, span) of a book's treatise: the
    year is None for a sentence we cannot date, or one of the Song.  A paragraph starts from the date of the first
    sentence of the paragraph before: what an omen foretold does not carry its date on."""
    pid = 0
    last_part = None
    saved = (None, None, None, None)                     # state, era, year, month
    for vol, part, p in parts(book):
        pid += 1
        if part != last_part:
            saved = (None, None, None, None)
            last_part = part
        state, era, year, month = saved
        after_comment = False
        for n, sent in enumerate(clauses(p)):
            r = PREFIX.match(sent)
            rest = sent[r.end():] if r.group(0) and DATE_RE.match(sent[r.end():]) else sent
            m = DATE_RE.match(rest)
            dated = bool(m and m.group(0))
            dayonly = dated and all(t.group('day') or not t.group(0).strip('，、')
                                    for t in re.finditer(DATE_TOKEN, m.group(0)))
            if not dated and (re.search(COMMENT, rest) or after_comment):
                after_comment = True
            elif '」' in sent and '「' not in sent:
                after_comment = True                    # 春雨，有小兵。」: the end of a quoted saying
            elif dated and not dayonly:
                after_comment = False
            span = []
            if dated:
                years = []
                for mm in re.finditer(DATE_TOKEN, m.group(0)):
                    z = mm.group('era') or mm.group('era2')
                    if z:
                        state, era = ERA[z][0], ERA[z]
                        month = None
                    if mm.group('year'):
                        k = S.cnum(mm.group('year'))
                        year = era[2] + k - 1 if era and k <= era[3] - era[2] + 1 else None
                        years.append(year)
                        month = None
                    elif mm.group('era2'):
                        year = era[2] if mm.group('when') == '初' else None
                        month = None
                    if mm.group('this') in ('明年', '其明年') and year is not None:
                        year += 1
                        month = None
                    if mm.group('month'):
                        month = mm.group('month')
                    if mm.group('season'):
                        month = mm.group('season')
                if len(years) > 1 and None not in years:
                    year, span = years[0], years[1:]    # 建武二年、三年、四年: the first year, and the record says so
            if n == 0 and not dated:
                year = None                             # an entry starts with its date: else it is not dated
            if n == 0:
                saved = (state, era, year, month)
            yield (vol, part, state, era, year if state != 'song' else None, month, sent,
                   rest[m.end():] if dated else rest, dated, pid, after_comment and (dayonly or not dated), span)


def year_en(era, y):
    return f'the {S.ordinal(y - era[2] + 1)} year of {era[4]} ({y})'


# ---------------------------------------------------------------- records
def read(book, how):
    out = []
    left = collections.Counter()
    order = 0
    rows = list(sentences(book))
    made = set()
    used = set()
    gaz = {name: Gazetteer(t) for name, t in (('SOUTH', SOUTH), ('EAST', EAST), ('WEST', WEST))}
    for i, (vol, part, state, era, year, month, sent, body, dated, pid, told, span) in enumerate(rows):
        if i in used:
            continue
        hand = next((h for h in HAND if h[0] in sent), None) if year is not None else None
        if part not in SECTIONS and not hand:
            continue
        if year is None:
            left['not dated to a year (or of the Song)'] += 1
            continue
        quote = sent
        if hand:
            kind, core = hand[1], hand[2]
            if hand[3] and i + 1 < len(rows) and rows[i + 1][9] == pid:
                quote += rows[i + 1][6]
                used.add(i + 1)
            if not dated:
                first = next(j for j in range(i, -1, -1) if rows[j][9] == pid and (j == 0 or rows[j - 1][9] != pid))
                quote = rows[first][6] + '…' + quote
            if re.search(r'([' + NUMS + r'])年', sent) and '者二年' in sent:
                span = [year + 1]                       # 自是旱疫者二年
        else:
            if (not dated and re.search(COMMENT, body)) or told:
                left['a comment of the treatise'] += 1
                continue
            core = re.split(CUT, body)[0]
            kind = next((k for k in SECTIONS[part][0] if harmful(k, core)), None)
            if kind is None:
                left['not a disaster (or no harm told)'] += 1
                continue
            if not dated and i and rows[i - 1][9] == pid and rows[i - 1][8] and (i - 1) not in made:
                quote = rows[i - 1][6] + quote
            j = i + 1                                   # 涼州地頻震。城郭多壞，地裂出泉。
            if j < len(rows) and rows[j][9] == pid and not rows[j][8] and not rows[j][10] and \
                    not re.search(COMMENT, rows[j][7]) and re.search(WORDS[kind][1] or DAMAGE, rows[j][7]) and \
                    not any(harmful(k, rows[j][7]) for k in SECTIONS[part][0]
                            if k != kind and (kind, k) != ('earthquake', 'landslides')):
                quote += rows[j][6]
                core += '，' + re.split(CUT, rows[j][7])[0]
                used.add(j)
        t = TABLES[state]
        cap = capital(state, year)
        sites, unplaced = gaz[table_name(t)].sites(core, cap, how)
        note = None
        if not sites and kind == 'fire' and re.search(r'宮|殿', core):
            sites = [{'en': 'the palace in ' + cap[3], 'lon': cap[1], 'lat': cap[2], 'kind': 'palace', 'zh': '',
                      'cc': 'CN'}]
        if not sites:
            if kind == 'earthquake':
                sites = [{'en': cap[0], 'lon': cap[1], 'lat': cap[2], 'kind': 'capital', 'zh': '', 'cc': 'CN'}]
                note = ('noplace', cap[0])
            elif re.search(REALM, core):
                sites = [{'en': cap[0], 'lon': cap[1], 'lat': cap[2], 'kind': 'realm', 'zh': '', 'cc': 'CN'}]
                note = ('realm', cap[0])
            else:
                left['no place we can tell'] += 1
                log('no place:', year, kind, sent[:40])
                continue
        cs = S.clusters(sites, 400 if kind == 'earthquake' else 150)
        made.add(i)
        for k, c in enumerate(cs):
            order += 1
            out.append({'book': book, 'vol': vol, 'part': part, 'state': state, 'kind': kind, 'era': era, 'y': year,
                        'month': month, 'sent': quote, 'sites': c,
                        'others': [s for j, cc in enumerate(cs) if j != k for s in cc], 'unplaced': unplaced,
                        'note': note, 'order': order, 'span': span})
    return out, left


def load_known(data, ours):
    """{year: [(label, lon, lat)]} of our disasters in East Asia, 470 to 630 (but this tool's)."""
    known = collections.defaultdict(list)
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < 470 or int(m.group(1)) > 630:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []):
            if str(e.get('i', '')).startswith(ours):
                continue
            y, lo, la = e.get('y'), e.get('lo'), e.get('la')
            if y is None or lo is None or la is None or not 470 <= y <= 630:
                continue
            if 85 <= lo <= 135 and 15 <= la <= 52 and e.get('t') in ('disaster', 'epidemic'):
                known[y].append((e.get('l', ''), lo, la))
    return known


def known_as(r, known):
    a = (r['sites'][0]['lon'], r['sites'][0]['lat'])
    for label, lo, la in known.get(r['y'], ()):
        most = 300 if r['kind'] == 'earthquake' else 150
        if re.search(EN_WORDS[r['kind']], label, re.I) and S.km(a, (lo, la)) <= most:
            return label
    return None


def short_en(s):
    if s['kind'] == 'capital':
        return 'the capital'
    return re.sub(r' \([^()]*\)$', '', s['en'])


def names_of(c, most=4):
    if len(c) == 1:
        return short_en(c[0]) if c[0]['kind'] == 'region' else c[0]['en']
    names = [short_en(s) for s in c]
    if len(names) > most:
        return ', '.join(names[:3]) + f', and {len(names) - 3} more'
    if all(s['kind'] == 'prov' for s in c):
        return S.join_en([n[:-len(' province')] if n.endswith(' province') else n for n in names]) + ' provinces'
    return S.join_en(names)


def place_note(s0):
    if s0['kind'] == 'prov':
        return " The map puts it at the province's seat." + s0.get('note', '')
    if s0['kind'] == 'unit':
        return " The map puts it at the commandery's seat."
    if s0['kind'] == 'landmark':
        for t in (SOUTH, EAST, WEST):
            if s0['zh'] in t['landmark']:
                return t['landmark'][s0['zh']][3]
    if s0['kind'] == 'region':
        for t in (SOUTH, EAST, WEST):
            if s0['zh'] in t['region']:
                return t['region'][s0['zh']][3]
    if s0['kind'] == 'palace':
        return ' It names a hall of the palace: the map puts it at the capital.'
    return ''


def span_en(y, span):
    ys = [y] + span
    if len(ys) == 2:
        return f'{ys[0]} and {ys[1]}'
    return ', '.join(str(x) for x in ys[:-1]) + f' and {ys[-1]}'


def record(r, n, folded):
    c = r['sites']
    s0 = c[0]
    book_en, book_zh = BOOKS[r['book']][2], BOOKS[r['book']][3]
    when = year_en(r['era'], r['y']) + (', ' + S.month_en(r['month']) if r['month'] else '')
    hand = next((LABEL_HAND[h] for h in LABEL_HAND if h in r['sent']), None)
    noun = NOUN[r['kind']]
    if r['kind'] == 'drought' and re.search(r'飢|饑|餓', r['sent']):
        noun = 'Drought and famine'
    if r['kind'] == 'epidemic' and '旱疫' in r['sent']:
        noun = 'Drought and epidemic'
    note = r['note']
    if hand:
        label = hand
    elif s0['kind'] == 'realm':
        label = f'{noun} across the realm'
    elif s0['kind'] == 'landmark':
        label = f'{noun} at {names_of(c)}' if r['kind'] != 'floods' else f'{noun} in {names_of(c)}'
    else:
        label = f'{noun} in {names_of(c)}'
    section = SECTIONS[r['part']][1] if r['part'] in SECTIONS else PART_EN.get(r['part'], OMENS)
    under = f", under {STATE_EN[r['state']]}" if r['book'] == 'sui' else ''
    d = (f"Recorded in the {book_en} ({book_zh}), the treatise of the Five Elements (五行志), among {section}{under}: "
         f"{when}: {S.quote_of(r['sent'])}.")
    if r['span']:
        d += f" It tells of {span_en(r['y'], r['span'])}: the map puts it in {r['y']}."
    if note and note[0] == 'noplace':
        d += f" It names no place: the map puts it at {note[1]}."
    elif note and note[0] == 'realm':
        d += f" It tells of the whole realm: the map puts it at {note[1]}."
    else:
        d += place_note(s0)
    d += next((NOTE_HAND[h] for h in NOTE_HAND if h in r['sent']), '')
    if len(c) > 1:
        d += ' The places named here: ' + S.join_en([s['en'] for s in c]) + '.'
    if r['others']:
        d += ' It names ' + S.join_en([s['en'] for s in r['others']]) + ' too.'
    if r['unplaced']:
        d += (' It names ' + S.join_en([u + '州' for u in r['unplaced']]) + ' too, which the map does not place: we '
              'do not know their seats at the time.')
    if folded:
        times = len(folded)
        months = list(dict.fromkeys(S.month_en(f['month']) for f in folded if f['month']))
        d += (' The treatise tells of it ' + ('once more' if times == 1 else f'{times} more times') + ' that year' +
              (' (' + ', '.join(months) + ')' if months else '') + '.')
    vol = r['vol']
    return {'i': f"{BOOKS[r['book']][4]}{r['y']}x{n}", 'l': label, 'y': r['y'],
            't': 'epidemic' if r['kind'] == 'epidemic' else 'disaster', 's': 1, 'src': link(r['book'], vol),
            'srcn': f"{book_en}, treatise of the Five Elements (vol. {int(vol)})", 'ds': 'public domain',
            'd': d, 'lo': round(s0['lon'], 3), 'la': round(s0['lat'], 3), 'ap': 1, 'mc': s0.get('cc') or 'CN'}


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else os.path.join(TOOLS, '..', 'data')
    out_path = args[args.index('--out') + 1] if '--out' in args else os.path.join(TOOLS, 'curated', 'added',
                                                                                 'qi_sui_wuxing.json')
    S.load_trad()
    how = collections.Counter()
    known = load_known(data, ('tp1lq', 'tp1lu'))
    events = []
    for book in BOOKS:
        recs, left = read(book, how)
        groups = collections.OrderedDict()
        for r in recs:
            groups.setdefault((r['y'], r['kind'], r['sites'][0]['en']), []).append(r)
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
        log(f'== {BOOKS[book][2]}')
        for k, v in left.most_common():
            log(f'left out: {v} sentences: {k}')
        for d in dropped:
            log('known:', *d)
        log(f'{len(recs)} records before folding; {n} written; {len(dropped)} already in our events')
        log(' '.join(f'{k}:{v}' for k, v in by.most_common()))
    log('places:', dict(how))
    obj = {'source': ('the Book of Southern Qi (南齊書) and the Book of Sui (隋書), the treatises of the Five Elements '
                      '(五行志), the punctuated texts of Wikisource (public domain), https://zh.wikisource.org/wiki/' +
                      urllib.parse.quote(BOOKS['qi'][0].replace(' ', '_')) + ' and https://zh.wikisource.org/wiki/' +
                      urllib.parse.quote(BOOKS['sui'][0].replace(' ', '_')) +
                      ', as tools/qi_sui_wuxing.py reads them'),
           'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    log('wrote', out_path)


if __name__ == '__main__':
    main()
