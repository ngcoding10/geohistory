#!/usr/bin/env python3
"""Disasters of 1124 to 1233 in north China from the treatise of the Five Elements (五行志) of the History of Jin
(金史, 卷二十三, by Toqto'a and others, 1344), placed at the circuits (路), prefectures (州, 府, 軍), counties, rivers
and regions it names.  The text is the punctuated one of Wikisource (維基文庫點校本, public domain), which Wikisource
does not mark as proofread: FIX corrects the errors we saw in it (髮屋 for 發屋, 日歲 for 是歲, 八月五月 for 八年五月,
七年辛丑 for 七月辛丑, 十餘裏 for 十餘里).  The seats are set by hand (PLACES, from today's units of the old seats on
Wikidata).

What it reads.  The treatise is one chronology, reign by reign (太宗天會二年 … 哀宗天興二年), of omens (dragons,
good harvests, white hares, strange lights) and disasters, with no headings.  A sentence is read as a disaster of
every kind whose words it holds (KINDS, as tools/songshu_wuxing.py reads the Book of Song's, without the places'
names: 扶風 is not a wind), with the harm it did for winds, frosts, snows, rains and fires: an earthquake's sentence
is not also a storm's (陝右黑風晝起…頃之地大震), a storm's or a hail's not also a rain's.  The kinds of one sentence
make one record (Drought and locusts).  A sentence's date goes on to the next, across paragraphs; what is said or
quoted (海陵問司天…曰：「何為地震？」) and the omens (OMEN) are not records, and a record's quote stops where a
saying begins.  The next sentence is added to a record when it tells more of the same harm (戊戌夜，又震…死者凡
二三千人) or the harm of the same day (是日，風、霜損禾皆盡); a record of locusts is dropped when the next sentence
tells they went (一夕大風，蝗皆不見).  Three disasters are told without their place and are kept by hand (HAND): the
storm of 1149 in Lizhou (丁丑，有龍鬥於利州榆林河上。大風壞民居官舍十六七…), and the rains and the drought of 1233
on the emperor's flight from Guide to Caizhou.

Places.  The capital (京師, 京城, 都城, 京畿, 宮中) is Shangjing (Acheng, Harbin) until 1152, Zhongdu (Beijing) from
1153 to 1214 and Kaifeng from 1215.  A fire or a storm that names no place but a hall, a gate or an office (寢殿,
宣陽門, 大悲閣) is put at the capital's palace or at the capital; the gate 承天門 of 1161 is Kaifeng's, where Prince
Hailing held his court that year.  An earthquake that names no place is put at the capital, as felt there; any other
sentence with no place is left out.  A region (河東, 陝西, 山東, the eight circuits south of Zhongdu) is put at its
middle; the Helan circuit (曷懶) at Hamhung; the Yilan circuit (移懶) is named and not placed.  Records are clustered
and checked against our events as in tools/songshu_wuxing.py; records of one kind and year are folded when they are
within 150 km (300 km for earthquakes) of each other.

Output: tools/curated/added/jinshi_wuxing.json, ids tp1pj{year}x{n}.  Usage:
    python3 tools/jinshi_wuxing.py --data data [--out FILE]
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
import songshu_wuxing as Z  # noqa: E402  (the cleaning of a Wikisource page)

TOOLS = os.path.dirname(os.path.abspath(__file__))
BOOK = '金史 (維基文庫點校本)'
VOL = '23'
IDS = 'tp1pj'
log = S.log
NUMS = S.NUMS
COUNT = '[一二三四五六七八九十百]'


def title():
    return f'{BOOK}/卷{VOL}'


def page():
    url = 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title().replace(' ', '_')) + '?action=raw'
    raw = fetch(url, cache_key='jin|' + title(), ext='.txt', min_gap=12.0)
    return raw.decode('utf-8') if isinstance(raw, bytes) else raw


def link():
    return 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title())


# ---------------------------------------------------------------- dates
ERAS = [('收國', 1115, 1116, 'Shouguo'), ('天輔', 1117, 1123, 'Tianfu'), ('天會', 1123, 1137, 'Tianhui'),
        ('天眷', 1138, 1140, 'Tianjuan'), ('皇統', 1141, 1149, 'Huangtong'), ('天德', 1149, 1153, 'Tiande'),
        ('貞元', 1153, 1156, 'Zhenyuan'), ('正隆', 1156, 1161, 'Zhenglong'), ('大定', 1161, 1189, 'Dading'),
        ('明昌', 1190, 1196, 'Mingchang'), ('承安', 1196, 1200, "Cheng'an"), ('泰和', 1201, 1208, 'Taihe'),
        ('大安', 1209, 1212, "Da'an"), ('崇慶', 1212, 1213, 'Chongqing'), ('至寧', 1213, 1213, 'Zhining'),
        ('貞祐', 1213, 1217, 'Zhenyou'), ('興定', 1217, 1222, 'Xingding'), ('元光', 1222, 1223, 'Yuanguang'),
        ('正大', 1224, 1232, 'Zhengda'), ('開興', 1232, 1232, 'Kaixing'), ('天興', 1232, 1234, 'Tianxing')]
ERA = {z: (z, a, b, en) for z, a, b, en in ERAS}
ERA_RE = '|'.join(sorted(ERA, key=len, reverse=True))
PREFIX = re.compile(r'^(?:太祖|太宗|熙宗|海陵|世宗|章宗|衛紹王|宣宗|哀宗)?')
MONTH = S.MONTH
DATE_TOKEN = (r'(?:(?P<era>' + ERA_RE + r')?(?P<year>元|[' + NUMS + r']+)年|'
              r'(?P<this>是歲|是年|是月|是日|是夕|是夜|其明年|明年|翌日|是春|是夏|是秋|是冬|其年|其月|其日)|'
              r'(?P<month>' + MONTH + r')|(?P<season>[春夏秋冬])(?![^，。]{0,6}州)|'
              r'(?P<day>[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥](?:朔|晦)?|朔(?![、州])|晦)|'
              r'(?:初|上|中|下)旬|[一二三四五六七八九十]+日|夜|晝|旦|晨)')
DATE_RE = re.compile(r'^(?:(?:' + DATE_TOKEN + r')[、，]?)+')
YEAR_AHEAD = re.compile(r'，(?=(?:' + ERA_RE + r')?[' + NUMS + r']+年(?:[，、春夏秋冬]|' + MONTH + r'))|'
                        r'，(?=是(?:歲|年|春|夏|秋|冬)，)')


def capital(y):
    """(label, lon, lat, city) of the capital in the year."""
    if y <= 1152:
        return ('the capital, Shangjing (Acheng, Harbin)', 126.965, 45.480, 'Shangjing (Acheng, Harbin)')
    if y <= 1214:
        return ('the capital, Zhongdu (Beijing)', 116.333, 39.867, 'Zhongdu (Beijing)')
    return ('the capital, Kaifeng', 114.34, 34.80, 'Kaifeng')


# ---------------------------------------------------------------- text
# the errors of the Wikisource text: of its conversion from simplified characters (髮屋, 十餘裏, 百余步) and of typing
FIX = [('髮屋', '發屋'), ('日歲，', '是歲，'), ('日冬無雪', '是冬無雪'), ('八月五月甲子', '八年五月甲子'),
       ('七年辛丑，大風雷雨', '七月辛丑，大風雷雨'), ('九月辛丑府', '九月辛丑'), ('長太餘', '長丈餘'),
       ('歧山', '岐山')]
FIX_RE = [(r'(?<=[十百千萬])余(?=[錢步里人家])', '餘'), (r'(?<=[餘十百千])裏', '里')]


def text():
    t = Z.clean(page())
    for a, b in FIX:
        t = t.replace(a, b)
    for a, b in FIX_RE:
        t = re.sub(a, b, t)
    return t


# ---------------------------------------------------------------- places
# name: (English, lon, lat, kind, note).  A prefecture of one character is found only with 州 (衛州; 桓、撫等州); one
# of two (平陽, 鎮戎, 德順) by its name.  None: named, not placed.
PLACES = {
    # the circuits of the Jurchens' homeland
    '曷懶': ('the Helan circuit (Hamhung)', 127.53, 39.92, 'circuit',
            " The Helan circuit (曷懶路) was in the plain of Hamhung, in today's North Korea: the map puts it at "
            "Hamhung."),
    '移懶': None,
    '熙河路': ('the Xihe circuit (Lintao)', 103.86, 35.38, 'circuit',
            " The map puts it at the circuit's seat, Xizhou (Lintao)."),
    # prefectures (州, 府, 軍), at their seats
    '泰': ('Taizhou (Tazicheng, Tailai)', 123.06, 46.61, 'pref', ''),
    '利': ('Lizhou (Dachengzi, Kazuo)', 119.74, 41.12, 'pref', ''),
    '曹': ('Caozhou (Dingtao, Heze)', 115.59, 35.14, 'pref', ''),
    '衛': ('Weizhou (Weihui)', 114.06, 35.40, 'pref', ''),
    '魏': ('Daming', 115.14, 36.29, 'pref', ' 魏 is Daming (大名府), the old Weizhou (魏州).'),
    '清': ('Qingzhou (Qing county)', 116.83, 38.58, 'pref', ''),
    '滄': ('Cangzhou', 116.84, 38.30, 'pref', ''),
    '桓': ('Huanzhou (Plain Blue Banner)', 116.00, 42.24, 'pref', ''),
    '撫': ('Fuzhou (Zhangbei)', 114.71, 41.16, 'pref', ''),
    '單': ('Shanzhou (Shan county)', 116.08, 34.79, 'pref', ''),
    '鄭': ('Zhengzhou', 113.66, 34.75, 'pref', ''),
    '唐': ('Tangzhou (Tanghe)', 112.83, 32.69, 'pref', ''),
    '鄧': ('Dengzhou', 112.08, 32.68, 'pref', ''),
    '蔡': ('Caizhou (Runan)', 114.35, 33.00, 'pref', ''),
    '南京': ('Kaifeng', 114.34, 34.80, 'pref', ' Nanjing (南京, the Southern Capital) is Kaifeng.'),
    '平陽': ('Pingyang (Linfen)', 111.51, 36.08, 'pref', ''),
    '綏德': ('Suide', 110.26, 37.51, 'pref', ''),
    '鳳翔': ('Fengxiang', 107.40, 34.52, 'pref', ''),
    '河南府': ('Henan prefecture (Luoyang)', 112.42, 34.66, 'pref', ''),
    '歸德': ('Guide (Shangqiu)', 115.61, 34.38, 'pref', ''),
    '京兆': ("Jingzhao (Xi'an)", 108.94, 34.26, 'pref', ''),
    '平涼': ('Pingliang', 106.67, 35.54, 'pref', ''),
    '鎮戎': ('Zhenrong (Guyuan)', 106.28, 36.00, 'pref', ''),
    '德順': ('Deshun (Jingning)', 105.73, 35.52, 'pref', ''),
    # counties, at today's county seats
    '浮山': ('Fushan', 111.85, 35.97, 'town', ''),
    '扶風': ('Fufeng', 107.87, 34.36, 'town', ''),
    '岐山': ('Qishan', 107.62, 34.45, 'town', ''),
    '郿縣': ('Mei county', 107.74, 34.27, 'town', ''),
    '陽武': ('Yangwu (Yuanyang)', 113.96, 35.05, 'town', ''),
    '封丘': ('Fengqiu', 114.42, 35.04, 'town', ''),
    '原武': ('Yuanwu (Yuanyang)', 113.78, 35.00, 'town',
           ' The text reads 延州原武縣, but Yuanwu was a county of Zhengzhou: the map puts it at Yuanwu.'),
    '慶都': ('Qingdu (Wangdu)', 115.15, 38.71, 'town', ''),
    # rivers, passes and gates
    '按出滸河': ('the Anchuhu river by Shangjing (Acheng, Harbin)', 126.965, 45.480, 'landmark',
             ' The Anchuhu (按出虎水, the Ashi river) runs by Shangjing, the capital: the map puts it there.'),
    '滹沱': ('the Hutuo river (Zhending, Zhengding)', 114.57, 38.15, 'landmark',
           ' It names the Hutuo river (滹沱): the map puts it at Zhending (Zhengding), on the river.'),
    '盧溝': ('the Lugou river (Yongding) by Zhongdu', 116.21, 39.85, 'landmark',
           ' It names the Lugou river (盧溝, the Yongding): the map puts it where it runs by Zhongdu (Beijing).'),
    '白溝': ('the Baigou river (Baigou, Gaobeidian)', 116.01, 39.11, 'landmark',
           ' It names the Baigou river (白溝): the map puts it at Baigou.'),
    '古北口': ('the Gubeikou pass (Miyun)', 117.16, 40.69, 'landmark', ''),
    '承天門': ('the Chengtian gate of the palace in Kaifeng', 114.34, 34.80, 'landmark',
            ' The Chengtian gate (承天門) was the gate of the palace in Kaifeng, where Prince Hailing held his court '
            'in 1161.'),
    # regions, at their middles
    '中都以南八路': ('the eight circuits south of Zhongdu', 115.50, 36.50, 'region',
               ' It names the eight circuits south of Zhongdu (中都以南八路: the plain of Hebei, Shandong and Henan): '
               'the map puts it at their middle.'),
    '中都南八路': ('the eight circuits south of Zhongdu', 115.50, 36.50, 'region',
              ' It names the eight circuits south of Zhongdu (中都南八路: the plain of Hebei, Shandong and Henan): the '
              'map puts it at their middle.'),
    '中都': ('the Zhongdu circuit (around Beijing)', 116.40, 39.60, 'region',
           ' It names the Zhongdu circuit (中都路, around Beijing): the map puts it at its middle.'),
    '山東': ('Shandong', 117.90, 36.30, 'region',
           ' It names Shandong (山東, the Shandong East and West circuits): the map puts it at its middle.'),
    '河北': ('Hebei', 115.80, 37.80, 'region',
           ' It names Hebei (河北, the Hebei East and West circuits): the map puts it at its middle.'),
    '河朔': ('the lands north of the Yellow River (Hebei)', 115.80, 37.80, 'region',
           ' It names the lands north of the Yellow River (河朔, Hebei): the map puts them at their middle.'),
    '河東': ('Hedong (Shanxi)', 112.30, 37.50, 'region',
           ' It names Hedong (河東, Shanxi: the Hedong North and South circuits): the map puts it at its middle.'),
    '陝西': ('Shaanxi', 108.00, 35.00, 'region',
           " It names Shaanxi (陝西, the Jin's five circuits of the west): the map puts it at its middle."),
    '陝右': ('Shaanxi', 108.00, 35.00, 'region', ' It names Shaanxi (陝右): the map puts it at its middle.'),
    '遼東': ('Liaodong', 123.00, 41.20, 'region',
           ' It names Liaodong (遼東, the Dongjing circuit): the map puts it at its middle.'),
    '南京諸路': ('the Nanjing circuit (Henan)', 114.30, 34.30, 'region',
             ' It names the Nanjing circuit (南京路, Henan, around Kaifeng): the map puts it at its middle.'),
    '河南諸郡': ('Henan (south of the Yellow River)', 114.30, 34.30, 'region',
             ' It names Henan (河南, south of the Yellow River): the map puts it at its middle.'),
    '河南路': ('Henan (south of the Yellow River)', 114.30, 34.30, 'region',
            ' It names Henan (河南路, south of the Yellow River): the map puts it at its middle.'),
    '河南': ('Henan (south of the Yellow River)', 114.30, 34.30, 'region',
           ' It names Henan (河南, south of the Yellow River): the map puts it at its middle.'),
}
CAPITAL = ('京師', '京城', '都城', '京畿', '宮中')
# a hall, a gate, a tower, a temple or an office of the capital (左掖門, not 吹左掖門)
BUILDING = re.compile(r'[^，。；、及延於入吹壞飄毀震在]{1,3}?(?:殿|門|宮|閣|寺|省)|吏部')
BUILT = {'殿': 'a hall of the palace', '宮': 'a hall of the palace', '門': 'a gate of the capital',
         '閣': 'a building of the capital', '寺': 'a temple of the capital', '省': 'an office of the capital',
         '部': 'an office of the capital'}
# lists that leave out 州 (魏、清、滄皆被害), and a prefecture the text names as its region (河南大風，吹府門署)
SCAN_FIX = {'魏、清、滄皆被害': '魏、清、滄州皆被害', '唐、鄧尤甚': '唐、鄧二州尤甚', '河南大風，吹府門署': '河南府大風，吹府門署'}
LABEL_HAND = {'河決李固渡': 'The Yellow River broke its bank at Ligu ford and ran into Caozhou',
              '河決陽武故堤': 'The Yellow River broke its old dyke at Yangwu and flooded Fengqiu',
              '潮白河溢': 'The Chaobai river flooded and carried off the gate of the Gubeikou pass',
              '按出滸河溢': 'The Anchuhu river flooded houses by Shangjing',
              '連夜燔爇': 'Fires broke out at twenty or thirty places a night in Zhongdu (Beijing)',
              '連日暴雨': 'Rains flooded the road from Guide to Caizhou and drowned soldiers'}
NOTE_HAND = {'河決李固渡': ' The ford of Ligu (李固渡) is not placed: the map puts it at Caozhou.',
             '連日暴雨': ' The rains fell on the march from Guide (Shangqiu) to Caizhou (Runan): the map puts it at '
                     'Guide.'}
# (words of the sentence, kinds, place, quote the sentence before)
HAND = [('大風壞民居官舍十六七', ('a storm',), '利', True),        # 丁丑，有龍鬥於利州榆林河上。大風壞民居官舍…
        ('連日暴雨', ('floods',), '歸德', False),                 # 上遷蔡，自發歸德，連日暴雨，平地水數尺，軍士漂沒。
        ('複大旱數月', ('drought',), '蔡', False)]                # 及蔡始晴，複大旱數月。


def alt(words):
    return '|'.join(re.escape(w) for w in sorted(words, key=len, reverse=True))


ONE = [k for k in PLACES if len(k) == 1]
MANY = [k for k in PLACES if len(k) > 1]
PLIST = re.compile(rf'(?P<items>(?:(?:{alt(ONE)})州?、)*(?:{alt(ONE)}))(?:{COUNT}+|等|諸)?州')
SINGLE = re.compile(rf'(?P<w>{alt(MANY + list(CAPITAL))})')
NAMES = re.compile(alt(MANY))


def mask(s):
    """The sentence without its places' names, for its kinds' words (扶風 is not a wind, 鳳翔 not a phoenix)."""
    return NAMES.sub(lambda m: '　' * len(m.group(0)), s)


def site(key, how):
    en, lon, lat, kind, note = PLACES[key]
    how[kind] += 1
    return {'en': en, 'lon': lon, 'lat': lat, 'kind': kind, 'zh': key, 'note': note, 'cc': 'CN'}


def sites_of(body, y, how):
    """([site], [names not placed]) of a sentence's places in year y."""
    for a, b in SCAN_FIX.items():
        body = body.replace(a, b)
    masked = list(body)
    found = []
    for rx, kind in ((SINGLE, 'single'), (PLIST, 'plist')):
        for m in rx.finditer(''.join(masked)):
            found.append((m.start(), kind, m))
            for i in range(m.start(), m.end()):
                masked[i] = '　'
    found.sort(key=lambda f: f[0])
    out, unplaced = [], []
    cap = capital(y)
    for _, kind, m in found:
        keys = re.findall(alt(ONE), m.group('items')) if kind == 'plist' else [m.group('w')]
        for key in keys:
            if key in CAPITAL:
                how['capital'] += 1
                out.append({'en': cap[0], 'lon': cap[1], 'lat': cap[2], 'kind': 'capital', 'zh': key, 'note': '',
                            'cc': 'CN'})
            elif PLACES[key] is None:
                unplaced.append(key)
            else:
                out.append(site(key, how))
    uniq = []
    for s in out:
        if not any(S.km((s['lon'], s['lat']), (x['lon'], x['lat'])) < 8 for x in uniq):
            uniq.append(s)
    uniq.sort(key=lambda s: s['kind'] == 'region')        # a prefecture before its region (平涼 before 陝右)
    return uniq, list(dict.fromkeys(unplaced))


# ---------------------------------------------------------------- kinds
KINDS = ['earthquake', 'floods', 'rains', 'a storm', 'hail', 'snow', 'frost', 'drought', 'famine', 'locusts',
         'crop pests', 'epidemic', 'fire', 'landslides']
WORDS = dict(S.WORDS)
WORDS['earthquake'] = (r'地[^，。；]{0,5}震|地[^，。；]{0,3}動|(?<!雷)震(?:裂|動|壞)|(?<!雷)大震', None, None)
WORDS['rains'] = (r'霖|淫雨|暴雨|大雨|久雨|雨[^，。；]{0,2}不止|潦', S.WORDS['rains'][1], None)
WORDS['a storm'] = (S.WORDS['a storm'][0], S.WORDS['a storm'][1] + r'|摧|倒|殺|墜', S.WORDS['a storm'][2])
WORDS['snow'] = (S.WORDS['snow'][0], S.WORDS['snow'][1] + r'|害', S.WORDS['snow'][2])
WORDS['locusts'] = (S.WORDS['locusts'][0], None, S.WORDS['locusts'][2] + r'|不見')
WORDS['fire'] = (S.WORDS['fire'][0], S.WORDS['fire'][1] + r'|延及|[二三四五六七八九十百千]+處', None)
WORDS['landslides'] = (r'山[^，。；]{0,4}(?:崩|頹|裂)|崩[^，。；]{0,2}山|(?:崖|岸)[^，。；]{0,2}(?:崩|隕)|'
                       r'地(?:陷|裂|坼)|地[^，。；]{0,4}(?:陷|裂|坼)', None, None)
NOUN = dict(S.NOUN)
NOUN['rains'] = 'Heavy rains'
EN_WORDS = dict(S.EN_WORDS)
DAMAGE = r'壞|裂|崩|陷|死|傷|壓|圮|頹|覆|漂|溺|損|毀|害|敗|枯|盡'      # what a sentence that goes on may tell
OMEN = (r'有龍|龍見|龍鬥|龍起|龍曳|蒼龍|金龍|白龍|黃龍|宛轉如龍|鳳凰|麟|芝|嘉禾|瑞麥|甘露|獬豸|白兔|白鵲|白鶉|白雉|'
        r'野蠶|河清|黃河清|河性本濁|清十餘日|雨豆|有光|光復|五色|童謠|佛')
COMMENT = (r'是時|於時|之應|之兆|天戒|若曰|以為|識者|「|」|：|《|^時|^此|^初|^故|^其後|^後|^然|^蓋|^及|^至|^先是|'
           r'^一曰|^或曰')
CUT = r'，(?=此|是時|於時|先是|識者|人以為|[^，。；]*夢)|[^，。；]*(?:曰|奏|言|問)：|「'


def harmful(kind, body):
    words, harm, undo = WORDS[kind]
    if not re.search(words, body):
        return False
    if undo and re.search(undo, body):
        return False
    return not harm or bool(re.search(harm, body))


def kinds_of(core):
    ks = [k for k in KINDS if harmful(k, core)]
    if 'earthquake' in ks:
        ks = [k for k in ks if k not in ('a storm', 'landslides', 'rains')]   # the quake's harm, not the wind's
    if any(k in ks for k in ('floods', 'a storm', 'hail')):
        ks = [k for k in ks if k != 'rains']
    if 'locusts' in ks:
        ks = [k for k in ks if k != 'crop pests']
    return ks


# ---------------------------------------------------------------- sentences
def clauses(p):
    out = []
    for s in re.split(r'(?<=。)(?!」)|(?<=。」)', p):
        cur = s
        while True:                     # 是歲四月…，是春，河朔人相食: a new date after a comma, once something is told
            cut = None
            for m in YEAR_AHEAD.finditer(cur):
                head = PREFIX.sub('', cur[:m.start()], count=1)
                d = DATE_RE.match(head)
                if not d or len(head) > len(d.group(0).rstrip('，、')):
                    cut = m.start()
                    break
            if cut is None:
                break
            out.append(cur[:cut])
            cur = cur[cut + 1:]
        out.append(cur)
    return [x.strip() for x in out if x.strip()]


Row = collections.namedtuple('Row', 'era year month sent body dated dayonly pid told')


def sentences():
    """The treatise's sentences, dated: a sentence's date goes on to the next, across paragraphs; a paragraph that
    does not start with a date (the omens of the founders) is not dated."""
    era = year = month = None
    pid = 0
    for line in text().split('\n'):
        line = line.strip().lstrip('　 ')
        if not line or line.startswith(('{{', '|', '}}', '__', '=')):
            continue
        pid += 1
        after_comment = False
        for n, sent in enumerate(clauses(line)):
            rest = sent[PREFIX.match(sent).end():]
            if not DATE_RE.match(rest):
                rest = sent
            m = DATE_RE.match(rest)
            dated = bool(m and m.group(0))
            dayonly = dated and all(t.group('day') or t.group('this') in ('是日', '是夜', '是夕')
                                    or not t.group(0).strip('，、') for t in re.finditer(DATE_TOKEN, m.group(0)))
            told = after_comment and (dayonly or not dated)       # within what was said or quoted before
            if dated and not dayonly:
                after_comment = False
            if told or (not dated and re.search(COMMENT, rest)) or re.search(r'「|」', sent):
                after_comment = True                    # …占者曰：「…」: what follows the saying is told of it
            if dated:
                for mm in re.finditer(DATE_TOKEN, m.group(0)):
                    if mm.group('era'):
                        era = ERA[mm.group('era')]
                    if mm.group('year'):
                        k = S.cnum(mm.group('year'))
                        year = era[1] + k - 1 if era and k <= era[2] - era[1] + 1 else None
                        month = None
                    t = mm.group('this')
                    if t in ('明年', '其明年') and year is not None:
                        year += 1
                        month = None
                    elif t in ('是歲', '是年', '其年'):
                        month = None
                    elif t in ('是春', '是夏', '是秋', '是冬'):
                        month = t[1]
                    if mm.group('month'):
                        month = mm.group('month')
                    if mm.group('season'):
                        month = mm.group('season')
            elif n == 0:
                era = year = month = None       # 太祖之生也…: the founders' omens, not dated
            body = rest[m.end():] if dated else rest
            yield Row(era, year, month, sent, body, dated, dayonly, pid, told)


def year_en(era, y):
    return f'the {S.ordinal(y - era[1] + 1)} year of {era[3]} ({y})'


# ---------------------------------------------------------------- records
def core_of(body):
    return re.split(CUT, body)[0]


def read(how):
    out = []
    left = collections.Counter()
    rows = list(sentences())
    made, used = set(), set()
    order = 0
    for i, r in enumerate(rows):
        if i in used or r.year is None:
            continue
        hand = next((h for h in HAND if h[0] in r.sent), None)
        quote = r.sent
        core = core_of(r.body)
        month = r.month if r.dated else None
        if hand:
            kinds, sites = list(hand[1]), [site(hand[2], how)]
            unplaced = []
            if hand[3]:
                quote = rows[i - 1].sent + quote
                month = r.month
        else:
            if re.search(OMEN, mask(core)):
                continue
            if (not r.dated and re.search(COMMENT, r.body)) or r.told or not core:
                if kinds_of(mask(core)):
                    left['a comment of the treatise or what was said'] += 1
                continue
            kinds = kinds_of(mask(core))
            if not kinds:
                continue
            if '「' in r.body[len(core):]:              # 是日，大風飄端門瓦…占者曰：「…」: not what was said
                quote = r.sent[:len(r.sent) - len(r.body)] + core.rstrip('，、') + '…'
            j = i + 1
            if j < len(rows) and rows[j].pid == r.pid and not rows[j].dated and \
                    re.search(WORDS[kinds[0]][2] or '^$', rows[j].body) and kinds[0] in ('locusts', 'crop pests'):
                left['undone by the next sentence (蝗皆不見)'] += 1
                used.add(j)
                continue
            if not r.dated and i and rows[i - 1].pid == r.pid and rows[i - 1].dated and (i - 1) not in made:
                quote = rows[i - 1].sent + quote        # the sentence that dates it
                month = rows[i - 1].month
            nxt = rows[j] if j < len(rows) else None
            if nxt and nxt.pid == r.pid and (not nxt.dated or nxt.dayonly) and not nxt.told and \
                    not re.search(COMMENT + '|' + OMEN, mask(nxt.body)) and re.search(DAMAGE, core_of(nxt.body)):
                more = core_of(nxt.body)
                own = sites_of(more, r.year, collections.Counter())[0]
                if not own or set(kinds_of(mask(more))) <= set(kinds):
                    quote += nxt.sent                   # 戊戌夜，又震…死者凡二三千人; 是日，風、霜損禾皆盡
                    core += '，' + more
                    used.add(j)
            sites, unplaced = sites_of(core, r.year, how)
            cap = capital(r.year)
            b = BUILDING.search(core)
            if not sites and any(k in ('fire', 'a storm') for k in kinds) and b:
                palace = b.group(0)[-1] in '殿宮'
                sites = [{'en': ('the palace in ' + cap[3]) if palace else cap[0], 'lon': cap[1], 'lat': cap[2],
                          'kind': 'palace' if palace else 'building', 'zh': b.group(0), 'note': '', 'cc': 'CN'}]
                how['palace' if palace else 'building'] += 1
            if not sites:
                if kinds[0] == 'earthquake':
                    sites = [{'en': cap[0], 'lon': cap[1], 'lat': cap[2], 'kind': 'noplace', 'zh': '', 'note': '',
                              'cc': 'CN'}]
                    how['earthquake at the capital'] += 1
                else:
                    left['no place we can tell'] += 1
                    log('no place:', r.year, kinds, r.sent[:50])
                    continue
        cs = S.clusters(sites, 400 if kinds[0] == 'earthquake' else 150)
        made.add(i)
        for k, c in enumerate(cs):
            order += 1
            out.append({'kinds': kinds, 'kind': kinds[0], 'era': r.era, 'y': r.year, 'month': month, 'sent': quote,
                        'sites': c, 'others': [s for jj, cc in enumerate(cs) if jj != k for s in cc],
                        'unplaced': unplaced, 'order': order})
    return out, left


def load_known(data):
    """{year: [(label, lon, lat)]} of our disasters in East Asia, 1100 to 1250 (but this tool's)."""
    known = collections.defaultdict(list)
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < 1100 or int(m.group(1)) > 1250:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []):
            if str(e.get('i', '')).startswith(IDS):
                continue
            y, lo, la = e.get('y'), e.get('lo'), e.get('la')
            if y is None or lo is None or la is None or not 1100 <= y <= 1250:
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
    if s['kind'] in ('capital', 'noplace'):
        return 'the capital'
    return re.sub(r' \([^()]*\)$', '', s['en'])


def names_of(c, most=4):
    if len(c) == 1:
        return c[0]['en']
    names = [short_en(s) for s in c]
    if len(names) > most:
        return ', '.join(names[:3]) + f', and {len(names) - 3} more'
    return S.join_en(names)


def noun_of(kinds):
    nouns = [NOUN[k] for k in kinds]
    return S.join_en([nouns[0]] + [n[0].lower() + n[1:] for n in nouns[1:]]).replace(', and', ' and') \
        if len(nouns) < 3 else ', '.join([nouns[0]] + [n.lower() for n in nouns[1:-1]]) + ' and ' + nouns[-1].lower()


def place_note(s0):
    if s0['kind'] == 'pref':
        return " The map puts it at the prefecture's seat." + s0['note']
    if s0['kind'] in ('palace', 'building'):
        return f" It names {BUILT[s0['zh'][-1]]} ({s0['zh']}): the map puts it at the capital."
    if s0['kind'] == 'noplace':
        return f" It names no place: the map puts it at {s0['en']}."
    return s0['note']


def record(r, n, folded):
    c = r['sites']
    s0 = c[0]
    when = year_en(r['era'], r['y']) + (', ' + S.month_en(r['month']) if r['month'] else '')
    hand = next((LABEL_HAND[h] for h in LABEL_HAND if h in r['sent']), None)
    noun = noun_of(r['kinds'])
    if hand:
        label = hand
    elif s0['kind'] in ('palace', 'landmark'):
        label = f'{noun} at {names_of(c)}'
    else:
        label = f'{noun} in {names_of(c)}'
    d = (f"Recorded in the History of Jin (金史), the treatise of the Five Elements (五行志): {when}: "
         f"{S.quote_of(r['sent'])}.")
    d += next((NOTE_HAND[h] for h in NOTE_HAND if h in r['sent']), None) or place_note(s0)
    if len(c) > 1:
        d += ' The places named here: ' + S.join_en([s['en'] for s in c]) + '.'
    if r['others']:
        d += ' It names ' + S.join_en([s['en'] for s in r['others']]) + ' too.'
    if r['unplaced']:
        d += (' It names ' + S.join_en([u + '路' for u in r['unplaced']]) + ' too, which the map does not place: we '
              'do not know where it was.')
    if folded:
        times = len(folded)
        months = list(dict.fromkeys(S.month_en(f['month']) for f in folded if f['month']))
        d += (' The treatise tells of it ' + ('once more' if times == 1 else f'{times} more times') + ' that year' +
              (' (' + ', '.join(months) + ')' if months else '') + '.')
    return {'i': f"{IDS}{r['y']}x{n}", 'l': label, 'y': r['y'],
            't': 'epidemic' if r['kind'] == 'epidemic' else 'disaster', 's': 1, 'src': link(),
            'srcn': f'History of Jin, treatise of the Five Elements (vol. {VOL})', 'ds': 'public domain',
            'd': d, 'lo': round(s0['lon'], 3), 'la': round(s0['lat'], 3), 'ap': 1, 'mc': 'CN'}


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else os.path.join(TOOLS, '..', 'data')
    out_path = args[args.index('--out') + 1] if '--out' in args else os.path.join(TOOLS, 'curated', 'added',
                                                                                 'jinshi_wuxing.json')
    S.load_trad()
    how = collections.Counter()
    known = load_known(data)
    recs, left = read(how)
    groups = []                                     # one kind, one year, within 150 km (300 km for earthquakes)
    for r in recs:
        most = 300 if r['kind'] == 'earthquake' else 150
        g = next((g for g in groups if g[0]['y'] == r['y'] and g[0]['kind'] == r['kind'] and
                  S.km((g[0]['sites'][0]['lon'], g[0]['sites'][0]['lat']),
                       (r['sites'][0]['lon'], r['sites'][0]['lat'])) <= most), None)
        if g is None:
            groups.append([r])
        else:
            g.append(r)
    events, dropped = [], []
    by = collections.Counter()
    n = 0
    for rs in sorted(groups, key=lambda g: (g[0]['y'], g[0]['order'])):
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
    for d in dropped:
        log('known:', *d)
    log(f'{len(recs)} records before folding; {n} written; {len(dropped)} already in our events')
    log(' '.join(f'{k}:{v}' for k, v in by.most_common()))
    log('places:', dict(how))
    obj = {'source': ('the History of Jin (金史), the treatise of the Five Elements (五行志), the punctuated text of '
                      'Wikisource (public domain), ' + link() + ', as tools/jinshi_wuxing.py reads it'),
           'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    log('wrote', out_path)


if __name__ == '__main__':
    main()
