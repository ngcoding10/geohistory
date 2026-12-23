#!/usr/bin/env python3
"""The disasters of the treatise of the Five Elements (五行志) of the Yuan History (元史, volumes 50 and 51), 1260-1368,
from the punctuated text of Wikisource (維基文庫點校本, public domain): floods; long rains that did harm; droughts;
famines; locusts and other crop pests; rats that ate the crops; epidemics; storms that did harm; heavy snow and cold;
killing frosts; hail; great fires; earthquakes; landslides; dust storms that killed.

The treatise (Song Lian and others, 1369-1370) lists the omens of the Five Elements under headings (水不潤下, 恆暘,
蝗…). In volume 50 a list runs through the eras of Shizu to Wenzong (中統二年…至順三年), in volume 51 a paragraph is a
list of Shundi's years; KINDS names the lists read and the disaster each tells. A record is a sentence of a list
(split at 。 and at ； before a date) whose words tell that disaster, with some harm for some kinds (the words of the
Song History's tool, songshi_wuxing.WORDS, and for dust: one that killed). Its year is the era's year (至元 is Shizu's,
1264, in volume 50 and Shundi's, 1335, in volume 51), its month the lunar month or the season. A sentence that only
says "again" (又, 亦…) of a list's last record at most three years older is put where that one was; one of the
treatise's comments (按傳云…, 占曰…) is not read.

Its places are the units of the treatise of geography (地理志, 卷五十八–六十三): the routes (路), the superior
prefectures (府), the prefectures (州) and the counties (縣), under their names, the forms the treatise writes them in
(大都 for 大都路, 溧水縣 for 溧水州) and the earlier names it uses for some (OLD: 太原 for 冀寧路, 平陽 for 晉寧路, 南京 for
汴梁路…); the regions and branch secretariats (山東, 陝西, 河南, 遼東…) at their middle (REGION); the capital (京師, 京畿:
Dadu); and a few landmarks (LANDMARK: 白茅口 on the Yellow River, the Liupan mountains, the hunting palace of Liulin…).
A unit's seat is set by hand (YUAN_PREF: the capitals, the steppe, Liaodong, and the units whose Song namesake or
today's unit of the name is another place), else the Song History tool's seat of the prefecture of that name or of
its old name (songshi_wuxing.PREF) where it lies near the unit's parent, else today's unit of the seat county or of
the name near the parent (Wikidata); a prefecture with none of these is put at the seat of the route it is under
(and says so), and the chieftaincies of the south-west and the steppe's units get none. The name is the unit's in
pinyin with today's town (Zhending (Zhengding)). A county is put at today's county of that name near its unit, or at
the seat if it is the seat county, or else at its unit's seat (and says so); of two units or counties of a name, the
one under the unit named before it (汴梁之祥符; 東平須城), else the one nearest the sentence's first place, else the
higher (a route before its prefectures; LESSER: 通州 is Dadu's, 太平路 Dangtu's, 開州 Daming's).

Lists are read out (上都、中都、大名…等路; 淄、萊、洺、磁等州; 汴梁之祥符、原武…七縣; 岷、洮、文、階四州): a unit or a region
written just before a list says where its parts are (江西江、撫、袁、瑞: in Jiangxi), a part that names several units is
the one nearest the list's others (平江 among 杭州、鎮江: 平江路, not Hunan's 平江州), and a part far from all the list's
others is left out (logged). A sentence's places within 150 km of each other make one record, at the first of them
(an earthquake's, within 400 km); places farther apart make records of their own, each naming the others. An
earthquake that names no place is put at the capital, and so is a drought, famine, flood, plague of locusts or
epidemic told of the whole realm (天下, 諸道…); any other sentence must name a place, or it is left out (the Mongol
appanages, 塔察兒部…, and the rivers told alone, 沁水溢, are not places here), and so is a place this tool does not know
(logged).

Left out: the omens that are not disasters, the sentences that tell no harm, and the disasters our other events
already tell (the same kind, the same year, within 150 km; an earthquake within 300 km). Records fold by year, kind
and first place (the other times of a year in the description). Karakorum (和寧路) is marked as in Mongolia and the
Dongning route (東寧路, Pyongyang) as in North Korea.

Output tools/curated/added/yuanshi_wuxing.json, ids tp1z{year}x{n}.

    python3 tools/yuanshi_wuxing.py --data data [--out FILE]
"""
import collections
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fetch  # noqa: E402
import songshi_wuxing as S  # noqa: E402  (the text helpers, the kinds' words, today's units, the Song seats)

S.READING.setdefault('平地', 'Pingdi')

TOOLS = os.path.dirname(os.path.abspath(__file__))
BOOK = '元史 (維基文庫點校本)'
FIVE = ('050', '051')
GEO = ('058', '059', '060', '061', '062', '063')
log = S.log


def title_of(vol):
    return f'{BOOK}/卷{vol}'


def page(vol):
    url = 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title_of(vol).replace(' ', '_')) + '?action=raw'
    raw = fetch(url, cache_key='yuan|' + title_of(vol), ext='.txt', min_gap=12.0)
    return raw.decode('utf-8') if isinstance(raw, bytes) else raw


def link(vol):
    return 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title_of(vol))


# ---------------------------------------------------------------- eras
# the eras, and the reigns before them (太宗五年癸巳: 1233)
ERAS = [('太祖', 1206, 'the reign of Taizu'), ('太宗', 1229, 'the reign of Taizong'),
        ('定宗', 1246, 'the reign of Dingzong'), ('憲宗', 1251, 'the reign of Xianzong'), ('中統', 1260, 'Zhongtong'),
        ('至元', 1264, 'Zhiyuan'), ('元貞', 1295, 'Yuanzhen'), ('大德', 1297, 'Dade'), ('至大', 1308, 'Zhida'),
        ('皇慶', 1312, 'Huangqing'), ('延祐', 1314, 'Yanyou'), ('至治', 1321, 'Zhizhi'), ('泰定', 1324, 'Taiding'),
        ('致和', 1328, 'Zhihe'), ('天順', 1328, 'Tianshun'), ('天曆', 1328, 'Tianli'), ('至順', 1330, 'Zhishun'),
        ('元統', 1333, 'Yuantong'), ('至元', 1335, 'Zhiyuan'), ('至正', 1341, 'Zhizheng')]
STARTS = collections.defaultdict(list)       # era name → its first years (至元: 1264 and 1335)
ERA_EN = {}
ERA_LEN = {}
_seq = sorted({y for _, y, _ in ERAS})
for z, y, e in ERAS:
    STARTS[z].append(y)
    ERA_EN[(z, y)] = e
for z, y, _ in ERAS:
    later = [yy for yy in _seq if yy > y]
    ERA_LEN[(z, y)] = (later[0] - y + 1) if later else 28          # 至正: to 1368
ERA_RE = '|'.join(sorted(STARTS, key=len, reverse=True))
NUMS = S.NUMS


def era_start(z, vol):
    """The first year of era z: 至元 is Shizu's (1264) in volume 50, Shundi's (1335) in volume 51."""
    ys = sorted(STARTS[z])
    return ys[-1] if vol == '051' else ys[0]


# ---------------------------------------------------------------- text
# slips of the edition (金檀 for 金壇)
FIX = [('金檀', '金壇'), ('霸州', '覇州'), ('清澗', '青澗'), ('夏邑', '下邑'), ('黽池', '澠池')]


def clean(raw):
    raw = re.sub(r'<ref[^>/]*/>', '', raw)
    raw = re.sub(r'<ref[^>]*>.*?</ref>', '', raw, flags=re.S)
    raw = re.sub(r'\{\{YL\|([^}|]+)(?:\|[^}]*)?\}\}', r'\1', raw)
    raw = raw.replace('-{', '').replace('}-', '')
    prev = None
    while prev != raw:                                   # notes ({{*|…}}) inside out
        prev = raw
        raw = re.sub(r'\{\{[^{}]*\}\}', '', raw)
    raw = re.sub(r'<[^>]+>', '', raw)
    return marks(raw)


def marks(t):
    """The editors' marks: （濉）〔睢〕 is 睢 (a character struck out, one put in)."""
    t = re.sub(r'（[^（）〔〕\n]*）', '', t).replace('〔', '').replace('〕', '')
    for a, b in FIX:
        t = t.replace(a, b)
    return S.norm(t)


# ---------------------------------------------------------------- the treatise of geography
# the provinces: their middle (lon, lat), how far from it their seats may be (km), and their country today
PROVINCE = {'中書': (115.5, 38.5, 750, 'CN'), '嶺北': (103.0, 47.5, 1300, 'MN'), '遼陽': (124.5, 43.0, 1200, 'CN'),
            '河南江北': (115.5, 32.8, 600, 'CN'), '陝西': (107.5, 35.0, 650, 'CN'), '四川': (105.0, 30.0, 650, 'CN'),
            '甘肅': (101.0, 39.0, 1000, 'CN'), '雲南': (102.0, 25.0, 800, 'CN'), '江浙': (119.5, 28.5, 700, 'CN'),
            '江西': (115.0, 25.5, 650, 'CN'), '湖廣': (111.0, 26.0, 1000, 'CN'), '征東': (127.0, 37.5, 500, 'KR')}
UNIT_RE = re.compile(r'^([\u4e00-\u9fff]{1,12}?(?:府路|路|府|州|軍|安撫司))(?=[，。]|$)')
STOP = ('河源附錄', '西北地附錄', '安南郡縣附錄', '邊氓服役', '校勘記')
SEAT_NOTE = r'倚郭|附郭|郭下|治所|州治'
COUNT = '[一二三四五六七八九十]'


def county_names(s):
    """[(county, [note, …])] of a line of counties (大興，{{*|赤。}}　宛平，{{*|赤。…}}　…昌平。{{*|下。}}): the
    names before the first 。 outside the notes, each with the notes after it."""
    notes = []

    def keep(m):
        notes.append(m.group(1))
        return f'⟦{len(notes) - 1}⟧'
    prev = None
    while prev != s:
        prev = s
        s = re.sub(r'\{\{\*\|([^{}]*)\}\}', keep, s)
    s = marks(re.sub(r'\{\{[^{}]*\}\}', '', s))
    body = s.split('。')[0]
    out = []
    for part in re.split(r'[，、\s\u3000]+', body) + [re.match(r'^((?:⟦\d+⟧)*)', s[len(body) + 1:]).group(1)]:
        lead = re.match(r'^((?:⟦\d+⟧)*)(.*)$', part)
        if lead.group(1) and out:
            out[-1][1].extend(notes[int(k)] for k in re.findall(r'⟦(\d+)⟧', lead.group(1)))
        rest = lead.group(2)
        name = re.sub(r'⟦\d+⟧', '', rest)
        if name:
            out.append((name, [notes[int(k)] for k in re.findall(r'⟦(\d+)⟧', rest)]))
    return [(n[0] if len(n) == 2 and n.endswith('縣') else n, ns) for n, ns in out
            if re.fullmatch(r'[\u4e00-\u9fff]{1,4}', n) and not re.search(r'(?:司|院|州|府|路|軍|寨|鎮|場|監|所|闕|處|戶)$', n)]


def geography():
    """[{'name', 'prov', 'parent', 'counties', 'seat', 'head'}] of the treatise of geography: the routes (路), the
    prefectures (府) and subprefectures (州) under them or under a province, and their counties."""
    units = []
    for vol in GEO:
        raw = page(vol)
        raw = re.sub(r'<ref[^>/]*/>', '', raw)
        raw = re.sub(r'<ref[^>]*>.*?</ref>', '', raw, flags=re.S)
        raw = re.sub(r'\{\{YL\|([^}|]+)(?:\|[^}]*)?\}\}', r'\1', raw)
        prov = top = sub = mode = None
        for line in raw.split('\n'):
            line = line.strip()
            h = re.match(r'^(=+)\s*([^=]+?)\s*\1$', line)
            if h:
                name = marks(h.group(2))
                if name in STOP:
                    break
                if name.endswith('省'):
                    prov = re.sub(r'(?:等處|諸路)?行中書省$|省$', '', name)
                    top = sub = mode = None
                continue
            depth = len(line) - len(line.lstrip(':'))
            text = line[depth:].strip()
            plain = clean(text).strip()
            if not plain or not prov:
                continue
            if depth == 3 or re.fullmatch(COUNT + r'*(?:縣|州|府)' + COUNT + '*', plain):
                mode = 'county' if '縣' in plain else 'zhou' if '州' in plain else 'fu'
                continue
            m = UNIT_RE.match(plain)
            if m:
                u = {'name': m.group(1), 'prov': prov, 'parent': top['name'] if depth and top else None,
                     'counties': [], 'notes': {}, 'head': plain, 'vol': vol}
                units.append(u)
                if depth == 0:
                    top, sub, mode = u, None, None
                else:
                    sub = u
                inline = re.search(r'領(?:縣' + COUNT + '+|' + COUNT + r'+縣)[：:](.*)$', text)
                if inline:
                    for c, ns in county_names(inline.group(1)):
                        u['counties'].append(c)
                        u['notes'][c] = ns
                continue
            if depth == 0:
                if top and sub is None:
                    top['head'] += plain           # the head goes on (上都路)
                continue
            owner = sub if sub and (depth == 2 or mode in ('zhou', 'fu')) else top
            if owner is None:
                continue
            for c, ns in county_names(text):
                if c not in owner['counties']:
                    owner['counties'].append(c)
                    owner['notes'][c] = ns
    for u in units:
        seats = [c for c in u['counties'] if any(re.search(SEAT_NOTE, n) for n in u['notes'][c])]
        if not seats:
            seats = [c for c in re.findall(r'治([\u4e00-\u9fff]{1,3}?)(?=[，。；縣]|$)', u['head']) if c in u['counties']]
        u['seat'] = seats[0] if seats else (u['counties'][0] if u['counties'] else None)
    return units



# seats set here: (English name, lon, lat[, country]) of the units of names the Song had not, or had elsewhere
YUAN_PREF = {
    '大都路': ('Dadu (Beijing)', 116.40, 39.91), '上都路': ('Shangdu (Zhenglan Banner)', 116.18, 42.36),
    '興和路': ('Xinghe (Zhangbei)', 114.70, 41.15), '奉元路': ("Fengyuan (Xi'an)", 108.94, 34.26),
    '集慶路': ('Jiqing (Nanjing)', 118.78, 32.05), '大寧路': ('Daning (Ningcheng)', 119.19, 41.60),
    '寧夏府路': ('Ningxia (Yinchuan)', 106.27, 38.47), '鞏昌等處總帥府': ('Gongchang (Longxi)', 104.64, 35.00),
    '松江府': ('Songjiang', 121.23, 31.03), '桂陽路': ('Guiyang', 112.73, 25.75),
    '甘州路': ('Ganzhou (Zhangye)', 100.45, 38.93), '肅州路': ('Suzhou (Jiuquan)', 98.51, 39.74),
    '葭州': ('Jiazhou (Jia county)', 110.49, 38.02), '會州': ('Huizhou (Huining)', 105.05, 35.69),
    '開成州': ('Kaichengzhou (Guyuan)', 106.25, 35.85),
    '覇州': ('Bazhou', 116.39, 39.10), '順州': ('Shunzhou (Shunyi)', 116.65, 40.13),
    '檀州': ('Tanzhou (Miyun)', 116.84, 40.38), '東安州': ("Dong'anzhou (Langfang)", 116.69, 39.51),
    '保安州': ("Bao'anzhou (Zhuolu)", 115.21, 40.38), '桓州': ('Huanzhou (Zhenglan Banner)', 115.98, 42.23),
    '濬州': ('Xunzhou (Xun county)', 114.55, 35.67), '雲內州': ('Yunneizhou (Tumed Left Banner)', 111.13, 40.70),
    '鈞州': ('Junzhou (Yuzhou)', 113.47, 34.16), '和寧路': ('Hening (Karakorum)', 102.84, 47.20, 'MN'),
    '懿州': ('Yizhou (Fuxin)', 121.75, 42.32), '開元路': ('Kaiyuan', 124.04, 42.54),
    '咸平府': ('Xianping (Kaiyuan)', 124.04, 42.54), '東寧路': ('Dongning (Pyongyang)', 125.75, 39.02, 'KP'),
    '昌國州': ('Changguozhou (Zhoushan)', 122.10, 30.02), '思州軍民安撫司': ('Sizhou (Yanhe)', 108.50, 28.56),
    '興中州': ('Xingzhongzhou (Chaoyang)', 120.45, 41.57), '廣寧府路': ('Guangning (Beizhen)', 121.80, 41.60),
    # a name of two units: route/name
    '上都路/興州': ('Xingzhou (Luanping)', 117.33, 40.93), '保定路/安州': ('Anzhou (Anxin)', 115.93, 38.92),
    '大同路/豐州': ('Fengzhou (Hohhot)', 111.83, 40.83),
    '武州': ('Wuzhou (Wuzhai)', 111.84, 38.91), '復州': ('Fuzhou (Wafangdian)', 121.97, 39.62),
    '順寧府': ('Shunning (Xuanhua)', 115.06, 40.61), '建州': ('Jianzhou (Chaoyang)', 120.20, 41.50),
    '蔚州': ('Yuzhou (Yu county)', 114.57, 39.84), '嶧州': ('Yizhou (Yicheng, Zaozhuang)', 117.55, 34.77),
    '雲陽州': ('Yunyangzhou (Yunyang)', 108.70, 30.93),
    # the Song seats of 軍 these routes were, which units of today with their names are not
    '南安路': ("Nan'an (Dayu)", 114.36, 25.40), '南康路': ('Nankang (Xingzi, Lushan)', 116.04, 29.45),
    '興化路': ('Xinghua (Putian)', 119.01, 25.43), '興國路': ('Xingguo (Yangxin)', 115.21, 29.83),
    '荊門州': ('Jingmenzhou (Jingmen)', 112.20, 31.03), '臨江路': ('Linjiang (Zhangshu)', 115.54, 28.06),
    '信陽州': ('Xinyangzhou (Xinyang)', 114.07, 32.13), '嵩州': ('Songzhou (Song county)', 112.08, 34.13),
    '漷州': ('Huozhou (Tongzhou, Beijing)', 116.80, 39.73), '龍慶州': ('Longqingzhou (Yanqing)', 115.97, 40.46),
    '靜寧州': ('Jingningzhou (Jingning)', 105.73, 35.52),
    '真定路/晉州': ('Jinzhou (Hebei)', 115.04, 38.03), '濟寧路/濟州': ('Jizhou (Rencheng, Jining)', 116.59, 35.41),
    '德昌路軍民府/昌州': ('Changzhou (Dechang)', 102.18, 27.40), 'None/金州': ('Jinzhou (Yuzhong)', 104.11, 35.85),
    '興和路/寶昌州': ('Baochangzhou (Taibus)', 115.28, 41.88),
    '威楚開南等路/威遠州': ('Weiyuanzhou (Jinggu)', 100.70, 23.50),
    '湖廣/太平路': ('Taiping (Chongzuo)', 107.36, 22.40), '融州': ("Rongzhou (Rong'an)", 109.40, 25.22),
    '衛輝路/輝州': ('Huizhou (Huixian)', 113.80, 35.46), '冀寧路/崞州': ('Guozhou (Yuanping)', 112.71, 38.73),
    '冀寧路/管州': ('Guanzhou (Jingle)', 111.92, 38.36), '洮州': ('Taozhou (Lintan)', 103.35, 34.69),
    '龍興路/寧州': ('Ningzhou (Xiushui)', 114.55, 29.03), '寧夏府路/應理州': ('Yinglizhou (Zhongwei)', 105.19, 37.51),
    '寧夏府路/鳴沙州': ('Mingshazhou (Zhongning)', 105.70, 37.45),
    # under a route it was not near (肇州, by the Sungari): no seat rather than a wrong one
    '廣寧府路/肇州': None,
    # a homonym of today far from where it was: no seat (its subunits are the chieftains' of Bafan)
    'None/定遠府': None,
}
# the units' names before the treatise of geography's (太原: 冀寧 from 1305), or as the treatise also has them
OLD = {'太原': '冀寧路', '平陽': '晉寧路', '南京': '汴梁路', '建康': '集慶路', '燕京': '大都路', '中都': '大都路',
       '西京': '大同路', '北京': '大寧路', '東京': '遼陽路', '平灤': '永平路', '安西': '奉元路', '京兆': '奉元路',
       '順天': '保定路', '懷孟': '懷慶路', '淄萊': '般陽府路', '隆興': '興和路', '鞏昌': '鞏昌府',
       '江陵': '中興路', '臨川': '撫州路', '蘇州': '平江路', '秀州': '嘉興路', '潭州': '天臨路', '荊州': '中興路',
       '宣德': '順寧府', '開成': '開成州', '洺州': '廣平路', '龍慶': '大都路/龍慶州', '鹽官州': '杭州路/海寧州',
       '邢州': '順德路', '淄州': '般陽府路', '鄂州': '武昌路', '江寧': '集慶路', '潤州': '鎮江路', '明州': '慶元路',
       # 大寧 was 武平 for some years (the earthquake of 1290); 思州 is the chieftaincy's
       '武平': '大寧路', '思州': '思州軍民安撫司', '雲安縣': '雲陽州', '海州': '淮安路/海寧州',
       '昌州': '興和路/寶昌州', '太平州': '太平路', '勝州': '大同路/東勝州', '漣州': '淮安路/安東州',
       '漣水': '淮安路/安東州', '荊門軍': '荊門州',
       '開平': '上都路'}                 # 開平府 till 1263 (開平路興、松、雲三州)
# of two units of a name, the one a sentence that names no other place does not mean: 通州 alone in the last
# years is the Tongzhou of Dadu, which the court wrote of (Nantong was Zhang Shicheng's); 太平路 alone is the route
# of Dangtu, not the chieftains' route of Guangxi; 開州 is the one of Daming (Puyang), not the one of Kuizhou
LESSER = {'揚州路/通州', '湖廣/太平路', '夔路/開州'}
# counties whose names a unit of today near them has that is another place (保定縣 of 覇州: not Baoding)
NOT_TODAY = {'保定'}
# places that are no unit's (白茅口: where the Yellow River broke through in 1343)
LANDMARK = {'白茅口': ('Baimao on the Yellow River (Cao county)', 115.54, 34.83),
            '六盤山': ('the Liupan mountains', 106.20, 35.65), '柳林': ('the hunting palace of Liulin (Tongzhou)', 116.75, 39.75),
            '天全': ('Tianquan', 102.76, 30.06), '碉門': ('Diaomen (Tianquan)', 102.76, 30.06),
            '雞鳴山': ('Jiming mountain (Xiahuayuan)', 115.27, 40.50)}
CAPITAL = ('京師', '京城', '京畿', '畿內', '近畿', '都城', '大都城')
REGION = {
    '山東': ('Shandong', 117.5, 36.3), '河北': ('Hebei', 115.5, 38.5), '河東': ('Hedong (Shanxi)', 112.3, 37.5),
    '關中': ('Guanzhong', 108.9, 34.5), '陝西': ('Shaanxi', 108.5, 35.5), '四川': ('Sichuan', 104.5, 30.5),
    '雲南': ('Yunnan', 102.0, 25.0), '江浙': ('Jiangzhe (Zhejiang and southern Jiangsu)', 120.0, 30.0),
    '江西': ('Jiangxi', 115.8, 27.8), '湖廣': ('Huguang (Hubei and Hunan)', 112.5, 28.5),
    '兩淮': ('the Huai lands', 118.5, 32.8), '淮東': ('Huaidong', 119.5, 33.0), '淮西': ('Huaixi', 116.5, 32.0),
    '淮南': ('Huainan', 118.0, 32.3), '江南': ('Jiangnan', 117.0, 29.5), '江北': ('Jiangbei', 117.5, 32.5),
    '浙東': ('Zhedong (eastern Zhejiang)', 120.8, 29.3), '浙西': ('Zhexi (northern Zhejiang and southern Jiangsu)', 120.2, 30.9),
    '燕南': ('Yannan (Hebei)', 115.5, 38.5), '河南': ('Henan', 114.3, 34.0), '廣東': ('Guangdong', 113.3, 23.1),
    '廣西': ('Guangxi', 109.0, 23.5), '福建': ('Fujian', 118.5, 26.0), '湖南': ('Hunan', 112.5, 27.0),
    '湖北': ('Hubei', 112.5, 30.5), '甘肅': ('Gansu', 101.0, 39.0), '河西': ('Hexi (the Gansu corridor)', 100.5, 38.5),
    '塞北': ('the lands north of the passes', 115.0, 42.0), '腹裏': ('the Central Region (Hebei, Shandong, Shanxi)', 115.5, 37.5),
    '遼東': ('Liaodong', 123.0, 41.5), '江淮': ('the Yangtze and Huai lands', 118.0, 31.5),
    '荊湖': ('Jinghu (Hubei and Hunan)', 112.5, 29.5), '嶺北': ('Lingbei (Mongolia)', 103.0, 47.5, 'MN'),
    '遼陽省': ('Liaoyang province (Manchuria)', 124.5, 43.0), '嶺南': ('Lingnan', 111.0, 23.5),
}
for _r in list(REGION):
    if len(_r) == 2:
        REGION.setdefault(_r + '省', REGION[_r])
        REGION.setdefault(_r + '行省', REGION[_r])
PAIRS = {'浙東西': ('浙東', '浙西'), '浙東、西': ('浙東', '浙西'), '江東、西': ('江南', '江西'), '兩浙': ('浙東', '浙西'),
         '淮東、西': ('淮東', '淮西'), '江、淮': ('江南', '淮南'), '湖南北': ('湖南', '湖北')}
# words of the treatise that are not the unit of their characters
NOOP = ('州縣', '諸州', '郡縣', '郡國', '州郡', '諸路', '諸郡', '列郡', '屬縣', '諸縣', '屬郡', '各路', '其路', '本路')
# counties' names that are words too, and the bare names of units that are (太平: 天下太平)
BARE_STOP = {'太湖', '太平', '長樂', '安定', '平原', '萬年', '長壽', '新安', '永和', '安樂', '永安', '東陽', '安平', '永寧', '安仁',
             '仁和', '樂平', '大安', '南安', '北海', '東海', '南海', '西河', '天水', '平地', '昌樂', '樂安', '永樂', '和平',
             '清河', '元城', '上元', '來安', '為美', '永年', '豐年', '石舊'}
# what may follow a county named without 縣
BARE_AFTER = r'[、及等縣大暴地山水雨雹霜雪風蝗蝻蟲旱饑飢疫火河江海民人城有又皆尤隕霖淫颶]'
REALM = S.REALM + r'|諸道|天下'
SUFFIX = r'(?:府路|路|府|州|軍|安撫司)$'


def km(a, b):
    return S.km(a, b)


def stem_of(name):
    return re.sub(SUFFIX, '', name)


def own_name(name):
    """A unit's name in pinyin: 汴梁路 → Bianliang, 鄭州 → Zhengzhou, 南陽府 → Nanyang."""
    stem = re.sub(r'(?:總管府|府路|路|府|軍|安撫司)$', '', name)
    if stem.endswith('州'):
        return S.pinyin(stem[:-1]) + 'zhou'
    return S.pinyin(stem)


def plain(label):
    """A label of today without its kind (Huangyan Xian: Huangyan)."""
    return re.sub(r'(?<=\w) (?:Xian|Shi|Qu)$', '', label)


def with_town(own, town):
    return own if not town or own == town else f'{own} ({town})'


def town_of(label):
    m = re.search(r'\(([^()]*)\)\s*$', label)
    return m.group(1).split(',')[-1].strip() if m else label


class Gazetteer:
    def __init__(self):
        self.today = S.load_units()
        for k in [k for k in self.today if '谷' in k]:          # the edition's 穀 for today's 谷 (陽穀: Yanggu)
            self.today.setdefault(k.replace('谷', '穀'), self.today[k])
        self.geo = geography()
        self.how = collections.Counter()
        self.missed = collections.Counter()
        self.prefer = {}                                # (key, where in the sentence) → the unit its list chose
        self.keys = collections.defaultdict(list)       # a name of the text → [unit]
        self.counties = collections.defaultdict(list)   # a county's name → [unit]
        self.subs = collections.defaultdict(list)       # a unit's name → [its subunits]
        byname = {}
        for u in self.geo:
            byname.setdefault(u['name'], u)
        for u in self.geo:                               # the routes first, then the units under them
            u['site'] = None if u['parent'] else self.locate(u, None)
        for u in self.geo:
            if u['parent']:
                par = byname.get(u['parent'])
                u['site'] = self.locate(u, par['site'] if par else None)
                if par:
                    self.subs[par['name']].append(u)
        for u in self.geo:
            par = byname.get(u['parent']) if u['parent'] else None
            if not u['site'] and par and par['site'] and (f"{u['parent']}/{u['name']}" not in YUAN_PREF):
                lab, lo, la, cc = par['site']
                u['site'] = (f"{own_name(u['name'])} in {lab}", lo, la, cc)
                u['approx'] = lab
                self.how['at the seat of the unit it is under'] += 1
        for u in self.geo:
            if not u['site']:
                self.missed['unit with no seat: ' + u['name']] += 1
                continue
            name, stem = u['name'], stem_of(u['name'])
            forms = [name]
            if name.endswith('府路'):
                forms.append(name[:-1])
            if not name.endswith('州') and len(stem) >= 2:
                forms.append(stem)
            for f in forms:
                if u not in self.keys[f]:
                    self.keys[f].append(u)
            for c in u['counties']:
                self.counties[c].append(u)
        for old, new in OLD.items():
            par, _, nm = new.rpartition('/')
            u = next((x for x in self.geo if x['name'] == nm and (not par or x['parent'] == par)), None)
            for k in (old, old + '路') if not old.endswith('州') else (old,):
                if u and u['site'] and u not in self.keys[k] and not (k == old + '路' and self.keys.get(k)):
                    self.keys[k].append(u)
        # counties named without 縣 (宿遷、睢寧): two characters, not a unit's, a region's or a word's
        self.bare = {c for c in self.counties if len(c) == 2 and c not in REGION and c not in CAPITAL and
                     c not in BARE_STOP and c not in self.keys and c + '州' not in self.keys and c not in STARTS}
        words = ([(w, 'pair') for w in PAIRS] + [(w, 'capital') for w in CAPITAL] + [(w, 'noop') for w in NOOP] +
                 [(k, 'unit') for k in self.keys if k not in BARE_STOP] + [(w, 'region') for w in REGION] +
                 [(c + '縣', 'county') for c in self.counties] +
                 # a subprefecture the treatise names as the county it was (溧水縣: 溧水州)
                 [(k[:-1] + '縣', 'unit') for k in self.keys if k.endswith('州') and len(k) > 2])
        self.kind_of = {}
        for w, k in words:
            self.kind_of.setdefault(w, k)
        self.scan_re = re.compile('|'.join(re.escape(w) for w in sorted(self.kind_of, key=len, reverse=True)))

    def locate(self, u, par):
        """(English, lon, lat, country) of a unit's seat; par, the site of the unit it is under."""
        name = u['name']
        prov = PROVINCE[u['prov']]
        cc = prov[3]
        if par:
            ref, most = par[1:3], 400
        else:
            ref, most = prov[:2], prov[2]
        for k in (f"{u['parent']}/{name}", f"{u['prov']}/{name}", name):
            if k in YUAN_PREF and YUAN_PREF[k] is None:
                return None
        hand = (YUAN_PREF.get(f"{u['parent']}/{name}") or YUAN_PREF.get(f"{u['prov']}/{name}") or
                YUAN_PREF.get(name))
        if hand:
            v = hand
            self.how['by hand'] += 1
            return v if len(v) == 4 else v + (cc,)
        stem = stem_of(name)
        own = own_name(name)
        forms = [name] if name.endswith('州') else [stem + '州', stem + '府', stem]
        # and its names of the Tang and the Song (汝寧府，唐蔡州; 保定路…宋升保州), not those it was under (唐隸鄚州)
        head = u['head'][len(name):]
        olds = re.findall(r'(?:唐|宋|五代|後唐|石晉|周)(?:初|末|時)?(?:為|置|改為|改|升為|升|陞|曰|仍為|復為)?'
                          r'([\u4e00-\u9fff]{1,3}?(?:州|府))(?=[，。、；])', head)
        seat = u['seat']
        others = [c for c in u['counties'] if c != seat]

        def fit(t):
            """How many of the unit's other counties have a unit of today near t."""
            return sum(1 for c in others if any(km((t['lon'], t['lat']), (x['lon'], x['lat'])) <= 120
                                                for x in self.today.get(c, [])))

        def today_of(names):
            for n in names:
                hits = [t for t in self.today.get(n, []) if km(ref, (t['lon'], t['lat'])) <= most]
                if hits:
                    return n, max(hits, key=lambda t: (fit(t), -km(ref, (t['lon'], t['lat']))))
            return None, None
        seats = ([seat] + ([seat[:-1]] if seat.endswith('縣') and len(seat) > 2 else [])) if seat else []
        # today's unit of its seat county, where its other counties are near it too, is where its Song seat must be
        n, anchor = today_of(seats)
        if anchor and others and not fit(anchor):
            anchor = None
        for n in forms + [o for o in olds if o not in forms]:
            key = n if n in S.PREF else S.ALIAS.get(n)
            if key in S.PREF:
                lab, lo, la = S.PREF[key]
                if km(ref, (lo, la)) > most or (anchor and km((anchor['lon'], anchor['lat']), (lo, la)) > 150):
                    self.missed[f'Song seat far away: {name} ({key})'] += 1
                    continue
                self.how['the Song seat' if n in forms else 'the Song seat of its old name'] += 1
                return with_town(own, town_of(lab)), lo, la, cc
        n, t = today_of(seats + [name if name.endswith('州') else stem + '州', stem])
        if t:
            self.how["today's unit of its seat or name"] += 1
            return with_town(own, plain(S.en_of_unit(t) or S.pinyin(n))), round(t['lon'], 3), round(t['lat'], 3), cc
        return None

    def county_site(self, c, u, listed=True):
        """(English, lon, lat, country) of county c of unit u: u's seat if c is its seat county (汝陽 of 汝寧府, not
        today's Ruyang), else today's unit of its name near u's seat (90 km from a subprefecture's, 120 from a
        route's, or, for a county the treatise of geography lists under u, 250 if it is the only unit of today of that
        name: 涉縣 of 真定路), else u's seat."""
        lab, lo, la, cc = u['site']
        if u['seat'] in (c, c + '縣') and not u.get('approx'):
            return f'{S.pinyin(c)} county', lo, la, cc, True
        hits = [] if c in NOT_TODAY else sorted(
            self.today.get(c, []) + (self.today.get(c[:-1], []) if c.endswith('縣') and len(c) > 2 else []),
            key=lambda t: km((lo, la), (t['lon'], t['lat'])))
        most = 250 if len(hits) == 1 and listed else 90 if u['parent'] else 120
        if hits and km((lo, la), (hits[0]['lon'], hits[0]['lat'])) <= most:
            t = hits[0]
            return plain(S.en_of_unit(t) or S.pinyin(c)) + ' county', round(t['lon'], 3), round(t['lat'], 3), cc, True
        return (f'{S.pinyin(re.sub("縣$", "", c) if len(c) > 2 else c)} county in {u.get("approx") or lab}', lo, la, cc,
                False)

    def under(self, inner, outer):
        """Whether unit inner is outer or under it."""
        while inner is not None:
            if inner is outer:
                return True
            inner = next((u for u in self.geo if u['name'] == inner['parent']), None) if inner['parent'] else None
        return False

    # ------------------------------------------------------------ the places of a sentence
    def parent_of(self, u):
        return next((x for x in self.geo if x['name'] == u['parent']), None) if u['parent'] else None

    def counties_under(self, u):
        """The counties of unit u and of the units under it: {county: unit}."""
        out = {c: u for c in u['counties']}
        for s in self.subs.get(u['name'], []):
            for c in s['counties']:
                out.setdefault(c, s)
        return out

    def unit_parts(self, p, suffix):
        """The units a part of a list may name (獻 in 獻、莫…四州; 益都 in 益都、濟南…等郡; 平江 in
        杭州、平江…徽州: 平江州 or 平江路): their keys, the likeliest first."""
        forms = [p] if p.endswith(('州', '府', '路')) else []
        forms += [p + '州', p] if suffix == '州' else [p, p + '路', p + '府', p + '州']
        return [f for f in dict.fromkeys(forms) if self.keys.get(f) and len(f) > 1 and f not in BARE_STOP]

    def part(self, p, suffix):
        """(kind, name, the other units it may be) of a part of a list, or None."""
        if suffix == '縣':
            c = p[:-1] if p.endswith('縣') and len(p) > 2 else p
            if c in self.counties:
                return ('county', c, ())
            if p.endswith(('州', '府', '路')) and self.keys.get(p) and p not in BARE_STOP:
                return ('unit', p, ())
            if self.keys.get(c + '州'):                  # 溧水、溧陽等縣: subprefectures that were counties
                return ('unit', c + '州', ())
            return None
        if p in CAPITAL:
            return ('capital', p, ())
        if p in REGION and suffix in ('郡', '路', '處') and not self.keys.get(p):
            return ('region', p, ())
        ks = self.unit_parts(p, suffix)
        if ks:
            return ('unit', ks[0], tuple(ks[1:]))
        if p in REGION:                                  # 河南、淮南、睢、陳…等州
            return ('region', p, ())
        if suffix in ('郡', '路', '府', '處') and len(self.counties.get(p, [])) == 1:   # 大名、益都、定興等路
            return ('county', p, ())
        return None

    def spots(self, key):
        return [u['site'][1:3] for u in self.keys.get(key, []) if u['site']]

    def settle(self, got):
        """Choose among the units a part of a list may be the one nearest the list's other units (平江 among
        杭州、鎮江…: 平江路, not 平江州 in Hunan), and leave out a unit far from all the others (昌國 among
        遼陽、大寧、瀋陽…). got: [(pos, part, head, (kind, name, others) or None)]."""
        def units(x):
            us = []
            for k in (x[1],) + x[2]:
                for u in self.keys.get(k, []):
                    if u['site'] and u not in us:
                        us.append(u)
            return us

        def far(us, pts):
            return min((km(u['site'][1:3], p) for u in us for p in pts), default=None)
        idx = [i for i, g in enumerate(got) if g[3] and g[3][0] == 'unit']
        fixed = {i: units(got[i][3])[0]['site'][1:3] for i in idx
                 if len(units(got[i][3])) == 1 and not units(got[i][3])[0].get('approx')}
        if len(fixed) >= 3:
            for i in list(fixed):
                d = min(km(fixed[i], fixed[j]) for j in fixed if j != i)
                if d > 1000:
                    del fixed[i]
                    self.missed['far from the rest of its list: ' + got[i][3][1]] += 1
                    got[i] = (got[i][0], got[i][1], got[i][2], None)
        out = list(got)
        for i in idx:
            x = got[i][3]
            if x is None or i in fixed:
                continue
            pts = [p for j, p in fixed.items() if j != i]
            # the units of its likeliest name, and those of its other names but the ones with no seat of their own
            # (建昌 among 漳州、南康: 建昌路, not 南康路's 建昌州 put at Nankang)
            us = units(('unit', x[1], ()))
            us += [u for u in units(('unit', '', x[2])) if not u.get('approx') and u not in us]
            if not pts:
                continue
            if us and all(u.get('approx') for u in us) and far(us, pts) > 400:
                # a unit with no seat of its own far from the list's others (岷、洮、文、階: not 思州's 文州)
                self.missed['far from the rest of its list: ' + x[1]] += 1
                out[i] = (got[i][0], got[i][1], got[i][2], None)
                continue
            if len(us) > 1:
                best = min(us, key=lambda u: far([u], pts) + (500 if self.rank(u) == 2 else 0))
                if far([best], pts) > 1000 and len(pts) >= 2:
                    self.missed['far from the rest of its list: ' + x[1]] += 1
                    out[i] = (got[i][0], got[i][1], got[i][2], None)
                    continue
                key = next(k for k in (x[1],) + x[2] if best in self.keys.get(k, []))
                self.prefer[(key, got[i][0])] = best
                out[i] = (got[i][0], got[i][1], got[i][2], ('unit', key, ()))
        return out

    def split_head(self, part, suffix):
        """A part of a list that starts with the unit or region it is in (鎮江金壇, 汴梁陳留): ((kind, name, length),
        (kind, name)), or (None, None)."""
        lead = 2 if part[:2] in ('河決', '河溢', '江溢') else 0
        for j in range(len(part) - 1, lead, -1):         # the longest head first
            h = part[lead:j]
            hk = ('capital' if h in CAPITAL else 'region' if h in REGION else
                  'unit' if self.keys.get(h) and h not in BARE_STOP else None)
            if not hk and len(h) == 1 and part[j:j + 1] == '之' and self.keys.get(h + '州'):
                hk, h = 'unit', h + '州'                         # 鈞之新鄭、密縣
            if hk:
                k = j + 1 if part[j:j + 1] == '之' and len(part) > j + 1 else j     # 汴梁之祥符
                if hk == 'region' and self.keys.get(h) and any(part[k:] in self.counties_under(u)
                                                               for u in self.keys[h]):
                    hk = 'unit'                                 # 河南之孟津、新安…: the route's counties
                got = self.part(part[k:], suffix)
                if not got and hk == 'unit' and any(part[k:] in self.counties_under(u) for u in self.keys[h]):
                    got = ('county', part[k:], ())              # 太原陽曲 in 平陽絳州、太原陽曲…
                if got:
                    return (hk, h, k), got
        if lead:
            got = self.part(part[lead:], suffix)
            if got:
                return ('noop', '', lead), got
        return None, None

    def tokens(self, text):
        self.prefer = {}
        return self.tokens_of(text)

    def tokens_of(self, text):
        """[(start, end, kind, name, head)] of the places a sentence names, in order: kind 'unit' (name: a key of
        the gazetteer), 'county', 'region' or 'capital'; head, the unit named just before (鎮江 in 鎮江金壇、丹徒等縣)."""
        found = []
        blank = list(text)

        def mark(a, b):
            for k in range(a, b):
                blank[k] = '□'
        for w, (lab, lo, la) in LANDMARK.items():
            for m in re.finditer(re.escape(w), text):
                found.append((m.start(), m.end(), 'landmark', w, None))
                mark(m.start(), m.end())
        for w, regs in PAIRS.items():
            for m in re.finditer(re.escape(w), text):
                for r in regs:
                    found.append((m.start(), m.end(), 'region', r, None))
                mark(m.start() - (m.start() > 0 and text[m.start() - 1] == '、'), m.end())
        for m in LIST_RE.finditer(''.join(blank)):
            parts = m.group(1).split('、')
            suffix = m.group(2)
            pos = m.start()
            got = []
            for part in parts:
                x = self.part(part, suffix)
                head = None
                if x is None:
                    head, x = self.split_head(part, suffix)
                got.append((pos, part, head, x))
                pos += len(part) + 1
            if not got[-1][3] and len(parts[-1]) > 2:
                continue
            if sum(1 for g in got if g[3]) < (1 if got[0][2] else 2):
                continue
            # a name of a region and a route (河南) is the region among regions (山東、河南、江淮等郡), else the route
            # (太原、懷孟、河南等路)
            got = [(g[0], g[1], g[2], ('region', g[1], ())) if g[3] and g[3][0] == 'unit' and g[1] in REGION and
                   any(h[3] and h[3][0] == 'region' for h in got if h is not g) else g for g in got]
            got = self.settle(got)
            hu = None
            # the head of the first part is the others' too (大都涿、漷、檀…五州), unless they have their own
            # (平陽絳州、太原陽曲…)
            spread = sum(1 for g in got if g[2]) < 2
            for pos, part, head, x in got:
                if head and head[0] != 'noop':
                    found.append((pos, pos + head[2], head[0], head[1], None))
                    hu = head[1] if head[0] in ('unit', 'region') else None
                elif not spread:
                    hu = None
                if x:
                    found.append((pos + (head[2] if head else 0), pos + len(part), x[0], x[1], hu))
                elif not self.missed.get('far from the rest of its list: ' + (self.unit_parts(part, suffix) or [''])[0]):
                    self.missed['place not in the gazetteer: ' + part + suffix] += 1
            mark(m.start(), m.end())
        # a unit and 之 before its counties, with no 縣 after them (鄭之滎陽、汜水，; 隰之永和，)
        for m in re.finditer(r'(?:^|(?<=[，。；：及、]))([\u4e00-\u9fff]{1,3}?)之((?:[\u4e00-\u9fff]{1,3}、)*'
                             r'[\u4e00-\u9fff]{1,3})(?=[，。；及皆])', ''.join(blank)):
            h = m.group(1)
            key = h if self.keys.get(h) else h + '州' if len(h) == 1 and self.keys.get(h + '州') else None
            if not key:
                continue
            names = m.group(2).split('、')
            held = []
            for n in names:
                c = n[:-1] if n.endswith('縣') and len(n) > 1 else n
                if not any(c in self.counties_under(u) for u in self.keys[key]):
                    break
                held.append((n, c))
            if not held:
                continue
            found.append((m.start(1), m.start(2), 'unit', key, None))      # with its 之: the unit is not a place
            pos = m.start(2)
            for n, c in held:
                found.append((pos, pos + len(n), 'county', c, key))
                pos += len(n) + 1
            mark(m.start(1), pos - 1)
        # bare lists of one-character names (隴、陝蝗), after a region too (江西江、撫、袁、瑞，: in Jiangxi)
        for m in re.finditer(r'((?:[\u4e00-\u9fff]、)+[\u4e00-\u9fff])'
                             r'(?=[及等大暴地山雨雹霜雪風蝗蝻蟲旱饑飢疫火民人城有又皆尤隕霖淫颶，。；])', ''.join(blank)):
            before = text[max(0, m.start() - 2):m.start()]
            reg = before if before in REGION else None
            if not (m.start() == 0 or text[m.start() - 1] in '，。；：及、' or reg):
                continue
            names = [x + '州' for x in m.group(1).split('、')]
            if all(self.keys.get(n) for n in names):
                for n in names:
                    found.append((m.start(), m.end(), 'unit', n, reg))
                mark(m.start(), m.end())
        rest = ''.join(blank)
        for m in self.scan_re.finditer(rest):
            w = m.group(0)
            k = self.kind_of[w]
            if k == 'noop':
                continue
            if k == 'pair':
                for r in PAIRS[w]:
                    found.append((m.start(), m.end(), 'region', r, None))
            elif k == 'county':
                found.append((m.start(), m.end(), 'county', w[:-1], None))
            elif k == 'unit' and w not in self.keys:
                found.append((m.start(), m.end(), 'unit', w[:-1] + '州', None))
            else:
                found.append((m.start(), m.end(), k, w, None))
            mark(m.start(), m.end())
        rest = ''.join(blank)
        # counties named without 縣 just after their unit (鳳翔麟遊, 睢州襄邑)
        for t in sorted(found):
            if t[2] != 'unit':
                continue
            at = t[1] + 1 if text[t[1]:t[1] + 1] == '之' else t[1]          # 冀寧之交城
            for u in self.keys[t[3]]:
                hit = next((c for c in sorted(self.counties_under(u), key=len, reverse=True)
                            if len(c) > 1 and rest.startswith(c, at)), None)
                if hit:
                    found.append((at, at + len(hit), 'county', hit, t[3]))
                    mark(at, at + len(hit))
                    rest = ''.join(blank)
                    break
        # and the counties named without 縣 elsewhere (宿遷、睢寧; 河決濟陰)
        for m in re.finditer(r'(?:^|(?<=[，。；：及、□決]))([\u4e00-\u9fff]{2})(?=' + BARE_AFTER + '|' + COUNT +
                             r'+縣|(?<=決..)[，。])', rest):
            if m.group(1) in self.bare:
                found.append((m.start(), m.end(), 'county', m.group(1), None))
        found.sort(key=lambda t: (t[0], t[1]))
        return found

    def rank(self, u):
        """0 for a route or a unit under a province, 1 for one under a route, 2 for one of the tribes' and
        chieftains' (安撫司, 宣慰司, 軍民府…), whose names other units also have (思州's 福州 and 永州); and the
        units LESSER names below their namesakes (通州 alone: the Tongzhou of Dadu, the capital)."""
        if f"{u['parent']}/{u['name']}" in LESSER or f"{u['prov']}/{u['name']}" in LESSER:
            return 2
        par = self.parent_of(u)
        if par is None:
            return 2 if re.search(r'安撫司|宣慰|軍民|萬戶|甸', u['name']) or u['prov'] == '雲南' else 0
        return 2 if re.search(r'安撫司|宣慰|軍民|萬戶|甸', par['name']) or u['prov'] == '雲南' else 1

    def pick(self, cands, heads, first, nxt=None):
        """One of the units of a name: the one under a unit named just before it, or holding the place named just
        after it (開州濮陽縣), else the one nearest the sentence's first place (within 300 km), else the only one
        that is not a chieftain's."""
        if len(cands) == 1:
            return cands[0]
        got = [u for u in cands if any(self.under(u, h) for h in heads)]
        if not got and nxt:
            got = [u for u in cands if self.holds(u, nxt)]
        if len(got) >= 1:
            return got[0]
        if first:
            near = sorted((u for u in cands if km((first['lon'], first['lat']), u['site'][1:3]) <= 300),
                          key=lambda u: (self.rank(u), km((first['lon'], first['lat']), u['site'][1:3])))
            if near:
                return near[0]
        best = min(self.rank(u) for u in cands)
        top = [u for u in cands if self.rank(u) == best]
        return top[0] if len(top) == 1 else None

    def holds(self, u, tok):
        """Whether the place of token tok (a unit's or a county's name) is under unit u."""
        if tok[2] == 'unit':
            return any(self.under(x, u) and x is not u for x in self.keys.get(tok[3], []))
        if tok[2] == 'county':
            return tok[3] in self.counties_under(u)
        return False

    def sites(self, text, y):
        toks = self.tokens(text)
        out = []
        first = None
        chosen = {}                # token index → the unit chosen for it
        skip = set()

        def units_of(tok):
            return self.keys.get(tok[3], []) if tok[2] == 'unit' else self.counties.get(tok[3], [])
        for i, (a, b, kind, name, head) in enumerate(toks):
            nxt = toks[i + 1] if i + 1 < len(toks) else None
            if nxt and text[toks[i][1]:nxt[0]] == '之':
                nxt = (toks[i][1],) + tuple(nxt[1:])      # 濮州之鄄城: as if 濮州鄄城
            prev = toks[i - 1] if i else None
            if i in skip:
                continue
            if kind == 'unit' and name in REGION:
                v = REGION[name]
                if (nxt and nxt[0] == b and nxt[2] in ('unit', 'county') and
                        not any(self.holds(u, nxt) for u in self.keys[name])):
                    continue                                   # 河南許州: 河南 is the province of 許州
                if ((prev and prev[2] == 'region' and text[prev[1]:a] == '、') or
                        (nxt and nxt[2] == 'region' and text[b:nxt[0]] == '、')):
                    kind = 'region'                            # 山東、河南、江淮: the region, not the route
            if kind == 'landmark':
                lab, lo, la = LANDMARK[name]
                s = {'en': lab, 'lon': lo, 'lat': la, 'kind': 'landmark', 'zh': name, 'cc': 'CN'}
            elif kind == 'region':
                v = REGION[name]
                if (prev and prev[1] == a and prev[2] == 'unit') or text[b:b + 1] == '縣':
                    continue                                   # 臨安河西縣: a county, not the Gansu corridor
                if nxt and nxt[0] in (b, b + (text[b:b + 1] == '之')) and nxt[2] in ('unit', 'county'):
                    if any(o['site'] and km(v[1:3], o['site'][1:3]) <= 800 for o in units_of(nxt)):
                        continue                               # 浙東婺州: the region of the unit after it
                    skip.add(i + 1)                            # 遼東和州: not 和州 by the Yangzi
                s = {'en': v[0], 'lon': v[1], 'lat': v[2], 'kind': 'region', 'zh': name, 'cc': v[3] if len(v) > 3 else 'CN'}
            elif kind == 'capital':
                s = {'en': CAPITAL_AT[0], 'lon': CAPITAL_AT[1], 'lat': CAPITAL_AT[2], 'kind': 'capital', 'zh': name,
                     'cc': 'CN'}
            elif kind == 'unit':
                heads = list(self.keys.get(head, [])) if head and head not in REGION else []
                within = (REGION[head] if head in REGION else
                          REGION[prev[3]] if prev and prev[2] == 'region' and text[prev[1]:a] in ('', '之') else None)
                if prev and prev[1] == a and prev[2] == 'unit' and (i - 1) in chosen:
                    heads.append(chosen[i - 1])
                cands = self.keys[name]
                if within:                                     # 江西瑞州: 瑞州路, not 大寧路's 瑞州
                    cands = [u for u in cands if km(within[1:3], u['site'][1:3]) <= 800] or cands
                u = self.prefer.get((name, a)) or self.pick(cands, heads, first, nxt if nxt and nxt[0] == b else None)
                if u is None:
                    self.missed['unit of several places: ' + name] += 1
                    continue
                if heads and not any(self.under(u, h) for h in heads) and all(
                        h['site'] and km(h['site'][1:3], u['site'][1:3]) > 600 for h in heads):
                    self.missed['far from the unit named before it: ' + name] += 1
                    continue
                chosen[i] = u
                # a unit just before one under it (建康溧陽州, 大名路長垣、東明二縣) is where that one is
                if nxt and nxt[0] == b and nxt[2] in ('unit', 'county') and self.holds(u, nxt):
                    continue
                lab, lo, la, cc = u['site']
                s = {'en': lab, 'lon': lo, 'lat': la, 'kind': 'unit', 'zh': name, 'cc': cc, 'unit': u}
            else:
                owners = self.counties.get(name, [])
                # the head is the route, not the region, where the sentence reads it so (河南之孟津、新安…)
                head_unit = bool(head) and any(t[3] == head and t[2] == 'unit' for t in toks)
                if head in REGION and not head_unit:           # 河南杞、封丘…五縣: the counties in Henan
                    v = REGION[head]
                    owners = [o for o in owners if km(v[1:3], o['site'][1:3]) <= 800] or owners
                hu = []
                if head and (head not in REGION or head_unit):
                    hu = [chosen[j] for j in chosen if toks[j][3] == head] or self.keys.get(head, [])
                elif not head and prev and prev[1] == a and prev[2] == 'unit' and (i - 1) in chosen:
                    hu = [chosen[i - 1]]
                pick = [o for o in owners if any(self.under(o, h) for h in hu)]
                if not pick and hu and len(owners) == 1 and (hu[0].get('approx') or
                                                             stem_of(hu[0]['name'])[0] == stem_of(owners[0]['name'])[0]):
                    # the unit before it is likely written for the county's own (順州邢臺、沙河二縣: 順德路's; 東昌須城:
                    # 東平路's), or has no seat of its own (輝州龍山縣: 利州's, of 大寧路)
                    pick = owners
                if not pick and hu:
                    # a county the treatise of geography does not give under the unit named before it (永平石城縣;
                    # 常州宜興縣, which was 宜興州 by then)
                    sub = next((x for x in self.keys.get(name + '州', []) if self.under(x, hu[0])), None)
                    if sub:
                        lab, lo, la, cc = sub['site']
                        s = {'en': lab, 'lon': lo, 'lat': la, 'kind': 'unit', 'zh': name + '州', 'cc': cc, 'unit': sub}
                    else:
                        en, lo, la, cc, own = self.county_site(name, hu[0], listed=False)
                        s = {'en': en, 'lon': lo, 'lat': la, 'kind': 'county', 'zh': name + '縣', 'cc': cc,
                             'unit': hu[0], 'own': own}
                    if any(o['kind'] == 'unit' and o['unit'] is hu[0] for o in out):
                        out[:] = [o for o in out if not (o['kind'] == 'unit' and o['unit'] is hu[0])]
                    if first is None:
                        first = s
                    out.append(s)
                    continue
                if not pick and first:
                    near = [o for o in owners if km((first['lon'], first['lat']), o['site'][1:3]) <= 300]
                    pick = sorted(near, key=lambda o: km((first['lon'], first['lat']), o['site'][1:3]))[:1]
                if not pick:
                    best = [o for o in owners if self.rank(o) == min(self.rank(x) for x in owners)] if owners else []
                    if len(best) != 1:
                        self.missed['county of several units: ' + name] += 1
                        continue
                    if first and km((first['lon'], first['lat']), best[0]['site'][1:3]) > 1000:
                        self.missed['county far from the first place: ' + name] += 1   # 宣平、仁壽、白登
                        continue
                    pick = best
                o = pick[0]
                en, lo, la, cc, own = self.county_site(name, o)
                s = {'en': en, 'lon': lo, 'lat': la, 'kind': 'county', 'zh': name + '縣', 'cc': cc, 'unit': o,
                     'own': own}
            if first is None:
                first = s
            if not any(o['zh'] == s['zh'] or (o['lon'], o['lat'], o['kind']) == (s['lon'], s['lat'], s['kind'])
                       for o in out):
                out.append(s)
        return out


PART = r'(?:(?![及等諸])[\u4e00-\u9fff])'
LIST_RE = re.compile(r'((?:' + PART + r'{1,6}、)+' + PART + r'{1,6}?)(?:' + COUNT + r'+|諸|等|數)?(?:有' + COUNT +
                     r'+)?(州|府|郡|縣|路|處)')
CAPITAL_AT = ('the capital, Dadu (Beijing)', 116.40, 39.91)


# ---------------------------------------------------------------- the treatise of the Five Elements
def lists(vol):
    """The treatise's lists of a volume, each [paragraph, …]: in volume 50 a list is a run of paragraphs, a reign's
    eras each, that starts where the eras start over (霜: 中統二年… after 水: …至順三年); in volume 51 a paragraph is a
    list of its own, of all Shundi's years. Paragraphs that are not of a list (the introductions of the elements,
    五行，一曰水…) end a list."""
    order = {}
    for i, (z, y, _) in enumerate(ERAS):
        order.setdefault((z, y), i)
    out = []
    last = None
    for line in clean(page(vol)).split('\n'):
        line = line.strip().replace('\u3000', '')
        if not line or line.startswith(('|', '{', '}', '__')):
            continue
        h = re.match(r'^=+\s*([^=]+?)\s*=+$', line)
        if h:
            last = None
            if h.group(1) == '校勘記':
                break
            continue
        m = re.match(r'^(' + ERA_RE + ')', line)
        if not m:
            last = None
            continue
        o = order[(m.group(1), era_start(m.group(1), vol))]
        if vol == '051' or last is None or o <= last:
            out.append([])
        out[-1].append(line)
        last = o
    return out


# (volume, list) → the kinds its sentences may tell, the first whose words a sentence has (a list of the frosts tells
# of the snows too), and what the list is of
KINDS = {('050', 0): (('floods',), 'the floods'), ('050', 2): (('frost', 'snow'), 'the frosts'),
         ('050', 3): (('hail', 'a storm'), 'the hail'), ('050', 5): (('fire',), 'the fires'),
         ('050', 10): (('a storm',), 'the trees'), ('050', 11): (('crop pests',), 'the insects on the mulberries'),
         ('050', 12): (('rains',), 'the constant rains'), ('050', 13): (('landslides',), 'the metals and stones'),
         ('050', 14): (('drought',), 'the droughts'), ('050', 15): (('locusts',), 'the locusts'),
         ('050', 18): (('famine',), 'the famines'), ('050', 19): (('epidemic',), 'the epidemics'),
         ('050', 20): (('a storm',), 'the winds'), ('050', 21): (('crop pests',), 'the insects'),
         ('050', 23): (('dust',), 'the rains of dust'), ('050', 24): (('earthquake', 'landslides'), 'the earthquakes'),
         ('051', 0): (('floods',), 'the floods'), ('051', 2): (('frost', 'snow'), 'the frosts and snows'),
         ('051', 3): (('hail', 'a storm'), 'the hail'), ('051', 6): (('floods', 'a storm'), 'the dragons and floods'),
         ('051', 10): (('fire',), 'the fires'), ('051', 18): (('rains',), 'the constant rains'),
         ('051', 21): (('rodents',), 'the rats'), ('051', 23): (('landslides',), 'the stones'),
         ('051', 24): (('drought',), 'the droughts'), ('051', 27): (('locusts',), 'the locusts'),
         ('051', 30): (('famine',), 'the famines'), ('051', 31): (('epidemic',), 'the epidemics'),
         ('051', 32): (('a storm',), 'the winds'), ('051', 33): (('crop pests',), 'the insects'),
         ('051', 35): (('dust',), 'the rains of dust'), ('051', 36): (('earthquake', 'landslides'), 'the earthquakes')}
# the words of a dust storm that killed (諸王薛徹都部雨土七晝夜，沒死牛畜), with the Song History's for the rest
WORDS = dict(S.WORDS, dust=(r'雨土|雨沙|霾|黃霧', r'死|斃|沒|傷|害|損|壓', None))
NOUN = dict(S.NOUN, dust='A dust storm')
EN_WORDS = dict(S.EN_WORDS, dust=r'dust|sand')
MONTH = S.MONTH
DATE_TOKEN = (r'(?:(?P<era>' + ERA_RE + r')?(?P<year>元|[' + NUMS + r']+)年|(?P<era2>' + ERA_RE +
              r')(?P<when>初|中|末)|(?P<this>是歲|是年|是月|是日|是夕|是夜|是時|明年|翌日|是春|是夏|是秋|是冬|自是)|(?P<month>' +
              MONTH + r')|(?P<season>[春夏秋冬])(?![^，。、]{0,3}[州府路縣])|(?P<day>[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]'
              r'(?:朔|晦)?|朔|晦)|(?:初|上|中|下)旬|夜|晝|日)')
DATE_RE = re.compile(r'^(?:(?:' + DATE_TOKEN + r')、?)+[，、]?')
COMMENT = r'按傳云|傳曰|唐志云|漢志云|民謠|童謠|占曰|之象|象也'


def harmful(kind, body):
    words, harm, undo = WORDS[kind]
    if not re.search(words, body):
        return False
    if undo and re.search(undo, body):
        return False
    return not harm or bool(re.search(harm, body))


def clauses(p):
    out = []
    for s in re.split(r'(?<=。)(?!」)|(?<=。」)', p):          # 長老云：「…也。」至正二年…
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
    """(vol, list, kinds, era, year, month, sentence, body, dated) of the lists of KINDS."""
    for vol in FIVE:
        for i, paras in enumerate(lists(vol)):
            if (vol, i) not in KINDS:
                continue
            kinds = KINDS[(vol, i)][0]
            for p in paras:
                era = year = month = None
                for sent in clauses(p):
                    m = DATE_RE.match(sent)
                    dated = bool(m and m.group(0))
                    if dated:
                        for mm in re.finditer(DATE_TOKEN, m.group(0)):
                            if mm.group('era') or mm.group('era2'):
                                z = mm.group('era') or mm.group('era2')
                                era = (z, era_start(z, vol))
                                month = None
                            if mm.group('year'):
                                k = S.cnum(mm.group('year'))
                                year = era[1] + k - 1 if era and k <= ERA_LEN[era] else None
                                month = None
                            elif mm.group('era2'):
                                year = era[1] if mm.group('when') == '初' else None
                                month = None
                            if mm.group('this') == '明年' and year:
                                year += 1
                                month = None
                            if mm.group('month'):
                                month = mm.group('month')
                            if mm.group('season'):
                                month = mm.group('season')
                    yield vol, i, kinds, era, year, month, sent, sent[m.end():] if dated else sent, dated


def year_en(era, y):
    return f'the {S.ordinal(y - era[1] + 1)} year of {ERA_EN[era]} ({y})'


# ---------------------------------------------------------------- records
def read(gaz):
    out = []
    left = collections.Counter()
    order = 0
    last = None            # the last record's (list, sites, year, month)
    for vol, li, kinds, era, year, month, sent, body, dated in sentences():
        if not dated and re.search(COMMENT, body):
            left['a comment of the treatise'] += 1                # 按傳云：「陽伏而不能出…」
            continue
        kind = next((k for k in kinds if harmful(k, body)), None)
        again = (re.match(r'^(?:又|亦|復|皆)', body) and last and last[0] == (vol, li) and year and
                 0 <= year - last[2] <= 3)
        if kind is None:
            left['not a disaster (or no harm told)'] += 1
            continue
        if year is None:
            left['no year'] += 1
            continue
        sites = gaz.sites(body, year)
        note = None
        if not sites:
            unknown = [w for w in re.findall(r'[\u4e00-\u9fff]{1,3}(?:州|府|路|縣)', body)
                       if not re.search(r'(?:諸|等|數|屬|[一二三四五六七八九十])(?:州|府|路|縣)$', w)]
            if again and not unknown:
                sites = [dict(s) for s in last[1]]
                note = ('again', last[2], last[3])
            elif kind == 'earthquake' and not unknown:
                sites = [{'en': CAPITAL_AT[0], 'lon': CAPITAL_AT[1], 'lat': CAPITAL_AT[2], 'kind': 'capital', 'zh': '',
                          'cc': 'CN'}]
                note = ('noplace',)
            elif re.search(REALM, body) and kind in ('drought', 'famine', 'floods', 'locusts', 'epidemic') and not unknown:
                sites = [{'en': CAPITAL_AT[0], 'lon': CAPITAL_AT[1], 'lat': CAPITAL_AT[2], 'kind': 'realm', 'zh': '',
                          'cc': 'CN'}]
                note = ('realm',)
            else:
                left['no place we can tell'] += 1
                for w in unknown:
                    gaz.missed['place not in the gazetteer: ' + w] += 1
                if not unknown:
                    gaz.missed['no place: ' + body[:30]] += 1
                continue
        last = ((vol, li), sites, year, month)
        cs = S.clusters(sites, 400 if kind == 'earthquake' else 150)
        for i, c in enumerate(cs):
            order += 1
            out.append({'vol': vol, 'list': li, 'kind': kind, 'era': era, 'y': year, 'month': month, 'sent': sent,
                        'sites': c, 'others': [s for j, cc in enumerate(cs) if j != i for s in cc], 'note': note,
                        'order': order})
    return out, left


def load_known(data):
    """{year: [(label, lon, lat)]} of our disasters and epidemics in China, Mongolia and Korea, 1255 to 1375 (but
    ours, tp1z…)."""
    known = collections.defaultdict(list)
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < 1255 or int(m.group(1)) > 1375:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []):
            if re.match(r'tp1z\d+x\d+$', str(e.get('i', ''))):
                continue
            y, lo, la = e.get('y'), e.get('lo'), e.get('la')
            if y is None or lo is None or la is None or not 1255 <= y <= 1375:
                continue
            if 85 <= lo <= 135 and 15 <= la <= 52 and e.get('t') in ('disaster', 'epidemic'):
                known[y].append((e.get('l', ''), lo, la))
    return known


def known_as(r, known):
    a = (r['sites'][0]['lon'], r['sites'][0]['lat'])
    for label, lo, la in known.get(r['y'], ()):
        if re.search(EN_WORDS[r['kind']], label, re.I) and km(a, (lo, la)) <= (300 if r['kind'] == 'earthquake' else 150):
            return label
    return None


def place_note(c, s0):
    if s0['kind'] == 'region':
        return f" It names a region, {s0['en']}: the map puts it at its middle."
    if s0['kind'] == 'county' and not s0.get('own', True):
        return f" The map puts it at the seat of {s0['unit']['site'][0]}."
    if s0['kind'] == 'unit' and s0['unit'].get('approx'):
        return f" The map puts it at the seat of {s0['unit']['approx']}, the unit it was under."
    if len(c) > 1:
        return f" The map puts it at {s0['en']}."
    return ''


def record(r, n, folded):
    c = r['sites']
    s0 = c[0]
    when = year_en(r['era'], r['y']) + (', ' + S.month_en(r['month']) if r['month'] else '')
    noun = NOUN[r['kind']]
    if r['kind'] == 'famine' and not re.search(r'饑|飢|乏食|艱食|餓|相食|殍|饉|歉|民流', r['sent']):
        noun = 'Failed harvests'
    if s0['kind'] == 'capital' and len(c) == 1:
        label = f"{noun} in {s0['en']}"
    elif s0['kind'] == 'realm':
        label = f"{noun} across the realm"
    else:
        label = f"{noun} in {S.names_en(c, 4)}"
    d = (f"Recorded in the Yuan History (元史), the treatise of the Five Elements (五行志), in its list of "
         f"{KINDS[(r['vol'], r['list'])][1]}: {when}: {S.quote_of(r['sent'])}.")
    note = r['note']
    if note and note[0] == 'again':
        d += (f" It names no place: it follows the treatise's record for {S.names_en(c, 4)} ({note[1]}"
              f"{', ' + S.month_en(note[2]) if note[2] else ''}), and the map puts it there.")
    elif note and note[0] == 'noplace':
        d += " It names no place: the map puts it at the capital, Dadu (Beijing)."
    elif note and note[0] == 'realm':
        d += " It tells of the whole realm: the map puts it at the capital, Dadu (Beijing)."
    else:
        d += place_note(c, s0)
    if len(c) > 4:
        d += ' The places named here: ' + S.join_en([s['en'] for s in c]) + '.'
    if r['others']:
        d += (' It names ' + S.join_en([s['en'] for s in r['others'][:6]]) + (' and more' if len(r['others']) > 6 else '')
              + ' too.')
    if folded:
        times = len(folded)
        d += (' The treatise tells of it ' + ('once more' if times == 1 else f'{times} more times') + ' that year' +
              (' (' + ', '.join(sorted({S.month_en(f['month']) for f in folded if f['month']})) + ')'
               if any(f['month'] for f in folded) else '') + '.')
    return {'i': f"tp1z{r['y']}x{n}", 'l': label, 'y': r['y'], 't': 'epidemic' if r['kind'] == 'epidemic' else 'disaster',
            's': 1, 'src': link(r['vol']), 'srcn': f"Yuan History, treatise of the Five Elements (vol. {int(r['vol'])})",
            'ds': 'public domain', 'd': d, 'lo': round(s0['lon'], 3), 'la': round(s0['lat'], 3), 'ap': 1,
            'mc': s0.get('cc') or 'CN'}


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else os.path.join(TOOLS, '..', 'data')
    out_path = args[args.index('--out') + 1] if '--out' in args else os.path.join(TOOLS, 'curated', 'added',
                                                                                 'yuanshi_wuxing.json')
    S.load_trad()
    for a, b in S.TRAD.items():
        S.TRAD_BACK.setdefault(b, a)
    gaz = Gazetteer()
    log('seats:', dict(gaz.how))
    recs, left = read(gaz)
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
        if not k.startswith(('unit with no seat', 'Song seat far away')):
            log(f'missed: {v} × {k}')
    log(f"the treatise of geography: {sum(1 for k in gaz.missed if k.startswith('unit with no seat'))} units with no "
        f"seat (the chieftaincies' and the steppe's, most of them)")
    for d in dropped:
        log('known:', *d)
    log(f'{len(recs)} records before folding; {len(events)} written; {len(dropped)} already in our events')
    log(' '.join(f'{k}:{v}' for k, v in by.most_common()))
    obj = {'source': ('the Yuan History (元史), the treatise of the Five Elements (五行志), the punctuated text of '
                      'Wikisource (public domain), ' + 'https://zh.wikisource.org/wiki/' +
                      urllib.parse.quote(BOOK.replace(' ', '_')) + ', as tools/yuanshi_wuxing.py reads it'),
           'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    log('wrote', out_path)


if __name__ == '__main__':
    main()
