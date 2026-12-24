#!/usr/bin/env python3
"""The disasters of the treatise of the Five Elements (五行志) of the New Tang History (新唐書, volumes 34 to 36), 618-907,
from the punctuated text of Wikisource (維基文庫點校本, public domain): floods; long rains that did harm; droughts;
famines; locusts and other crop pests; rats that ate the crops; epidemics; storms that did harm; heavy snow and cold;
killing frosts; hail; great fires; earthquakes; landslides.

The treatise (Ouyang Xiu, Song Qi and others, 1060) lists the omens of the Five Elements under headings (水不潤下,
常暘, 蝗…), each a list by the years of the era names (貞觀三年秋，貝、譙、鄆、泗、沂、徐、豪、蘇、隴九州水。). KINDS names the
headings read and the disaster each tells. A record is a sentence of such a list (split at 。 and at ； before a date)
whose words tell that disaster, and for some kinds some harm (the words of the Song History's tool,
songshi_wuxing.WORDS: snow that killed or lay feet deep, rains that broke dykes or spoiled the crops, a storm that tore
up trees…; a fire only when it burned a thousand houses or more, spread, or killed). Its year is the era's year (上元 was
the name of two eras: the one after the years before it), its month the lunar month or the season. A sentence that only
says "again" (又震) is put where the one before it was; one of the treatise's comments (占曰…, …之象也) is not read.

Its places are the prefectures (州, 府, and the commanderies, 郡, as they were called in 742-758) it names, under their
names of the time or of before or after (雍州 and 京兆府 are one), with its lists read out (貝、譙、鄆…九州: nine
prefectures; 陳許, 宋亳: two each); the counties it names, from the county lists of the treatise of geography (新唐書
卷三十七–四十三上), at today's county of the same name near their prefecture's seat (Wikidata) or else at that seat; the
circuits and regions (關中, 河南, 江淮, 山東, 劍南…) at their middle; and the capital (京師: Chang'an, and Luoyang from
904). A prefecture's seat is the seat of the Song prefecture of that name or of its later name (songshi_wuxing.PREF,
set by hand), else today's unit of its seat county or of its name near the middle of its circuit (Wikidata), unless
TANG_PREF sets it by hand; the name is the prefecture's in pinyin with today's town. A sentence's places within 150 km
of each other make one record, at the first of them (an earthquake's, within 400 km); places farther apart make
records of their own. An earthquake that names no place is put at the capital, and so is a drought, famine, flood,
plague of locusts or epidemic told of the whole realm (天下, 諸道…); any other sentence must name a place, or it is left
out, and so is a sentence that names a place this tool does not know (logged).

Left out: the omens that are not disasters, the locusts that did no harm, the smaller fires, and the disasters our
other events already tell (the same kind, the same year, within 150 km). Records fold by year, place and kind (the
other times of a year in the description). Places in today's Vietnam (交州, 愛州, 驩州…) are marked so.

Output tools/curated/added/xintangshu_wuxing.json, ids tp1v{year}x{n}.

    python3 tools/xintangshu_wuxing.py --data data [--out FILE]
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

TOOLS = os.path.dirname(os.path.abspath(__file__))
BOOK = '新唐書 (維基文庫點校本)'
FIVE = ('034', '035', '036')
GEO = ('037', '038', '039', '040', '041', '042', '043上')     # 043下 is the loose-rein prefectures
log = S.log


def title_of(vol):
    return f'{BOOK}/卷{vol}'


def page(vol):
    url = 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title_of(vol).replace(' ', '_')) + '?action=raw'
    raw = fetch(url, cache_key='tang|' + title_of(vol), ext='.txt', min_gap=12.0)
    return raw.decode('utf-8') if isinstance(raw, bytes) else raw


def link(vol):
    return 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title_of(vol))


# ---------------------------------------------------------------- eras
ERAS = [('義寧', 617, 'Yining'), ('武德', 618, 'Wude'), ('貞觀', 627, 'Zhenguan'), ('永徽', 650, 'Yonghui'),
        ('顯慶', 656, 'Xianqing'), ('龍朔', 661, 'Longshuo'), ('麟德', 664, 'Linde'), ('乾封', 666, 'Qianfeng'),
        ('總章', 668, 'Zongzhang'), ('咸亨', 670, 'Xianheng'), ('上元', 674, 'Shangyuan'), ('儀鳳', 676, 'Yifeng'),
        ('調露', 679, 'Tiaolu'), ('永隆', 680, 'Yonglong'), ('開耀', 681, 'Kaiyao'), ('永淳', 682, 'Yongchun'),
        ('弘道', 683, 'Hongdao'), ('嗣聖', 684, 'Sisheng'), ('文明', 684, 'Wenming'), ('光宅', 684, 'Guangzhai'),
        ('垂拱', 685, 'Chuigong'), ('永昌', 689, 'Yongchang'), ('載初', 690, 'Zaichu'), ('天授', 690, 'Tianshou'),
        ('如意', 692, 'Ruyi'), ('長壽', 692, 'Changshou'), ('延載', 694, 'Yanzai'), ('證聖', 695, 'Zhengsheng'),
        ('天冊萬歲', 695, 'Tiance Wansui'), ('萬歲登封', 696, 'Wansui Dengfeng'), ('萬歲通天', 696, 'Wansui Tongtian'),
        ('神功', 697, 'Shengong'), ('聖曆', 698, 'Shengli'), ('久視', 700, 'Jiushi'), ('大足', 701, 'Dazu'),
        ('長安', 701, "Chang'an"), ('神龍', 705, 'Shenlong'), ('景龍', 707, 'Jinglong'), ('唐隆', 710, 'Tanglong'),
        ('景雲', 710, 'Jingyun'), ('太極', 712, 'Taiji'), ('延和', 712, 'Yanhe'), ('先天', 712, 'Xiantian'),
        ('開元', 713, 'Kaiyuan'), ('天寶', 742, 'Tianbao'), ('至德', 756, 'Zhide'), ('乾元', 758, 'Qianyuan'),
        ('上元', 760, 'Shangyuan'), ('寶應', 762, 'Baoying'), ('廣德', 763, 'Guangde'), ('永泰', 765, 'Yongtai'),
        ('大曆', 766, 'Dali'), ('建中', 780, 'Jianzhong'), ('興元', 784, 'Xingyuan'), ('貞元', 785, 'Zhenyuan'),
        ('永貞', 805, 'Yongzhen'), ('元和', 806, 'Yuanhe'), ('長慶', 821, 'Changqing'), ('寶曆', 825, 'Baoli'),
        ('大和', 827, 'Dahe'), ('太和', 827, 'Dahe'), ('開成', 836, 'Kaicheng'), ('會昌', 841, 'Huichang'),
        ('大中', 847, 'Dazhong'), ('咸通', 860, 'Xiantong'), ('乾符', 874, 'Qianfu'), ('廣明', 880, 'Guangming'),
        ('中和', 881, 'Zhonghe'), ('光啟', 885, 'Guangqi'), ('文德', 888, 'Wende'), ('龍紀', 889, 'Longji'),
        ('大順', 890, 'Dashun'), ('景福', 892, 'Jingfu'), ('乾寧', 894, 'Qianning'), ('光化', 898, 'Guanghua'),
        ('天復', 901, 'Tianfu'), ('天祐', 904, 'Tianyou')]
STARTS = collections.defaultdict(list)       # era name → its first years (上元: 674 and 760)
ERA_EN = {}
ERA_LEN = {}
_seq = sorted({(y, z) for z, y, _ in ERAS})
for z, y, e in ERAS:
    STARTS[z].append(y)
    ERA_EN[(z, y)] = e
for z, y, _ in ERAS:
    later = [yy for yy, zz in _seq if yy > y]
    ERA_LEN[(z, y)] = (later[0] - y + 1) if later else 4          # 天祐: to 907
ERA_RE = '|'.join(sorted(STARTS, key=len, reverse=True))
NUMS = S.NUMS


def era_start(z, last):
    """The first year of era z, of the two 上元 the one after the years read before it."""
    ys = sorted(STARTS[z])
    if last is None or len(ys) == 1:
        return ys[0]
    after = [y for y in ys if y >= last - 3]
    return after[0] if after else ys[-1]


# ---------------------------------------------------------------- text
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
    return S.norm(raw).replace('緜', '綿')


def headed(vol):
    """[(heading, [paragraph, …])] of a volume of the treatise: its headings are lines of their own (===蝗=== or 常風。),
    the names the page's notes list."""
    raw = page(vol)
    m = re.search(r"notes\s*=\s*'''([^']*)'''", raw)
    names = set(S.norm(m.group(1)).split()) if m else set()
    out = [('', [])]
    for line in clean(raw).split('\n'):
        line = line.strip().replace('\u3000', '')
        if not line or line.startswith(('|', '{', '}')):
            continue
        h = re.match(r'^=+\s*([^=]+?)\s*=+$', line)
        if h:
            out.append((h.group(1), []))
            continue
        if line.rstrip('。') in names:
            out.append((line.rstrip('。'), []))
            continue
        out[-1][1].append(line)
    return out


# heading → kind
KINDS = {'常雨': 'rains', '火不炎上': 'fire', '鼠妖': 'rodents', '稼穡不成': 'famine', '常風': 'a storm',
         '臝蟲之孽': 'crop pests', '木火金水沴土': 'earthquake', '山摧': 'landslides', '常暘': 'drought',
         '水不潤下': 'floods', '常寒': 'snow', '蝗': 'locusts', '霜': 'frost', '雹': 'hail', '疫': 'epidemic'}
SECTION = {'常雨': 'the long rains (常雨)', '火不炎上': 'the fires (火不炎上)', '鼠妖': 'the rats (鼠妖)',
           '稼穡不成': 'the failed harvests (稼穡不成)', '常風': 'the winds (常風)', '臝蟲之孽': 'the insects (臝蟲之孽)',
           '木火金水沴土': 'the earth disturbed (木火金水沴土)', '山摧': 'the falling mountains (山摧)',
           '常暘': 'the droughts (常暘)', '水不潤下': 'the floods (水不潤下)', '常寒': 'the cold (常寒)',
           '蝗': 'the locusts (蝗)', '霜': 'the frosts (霜)', '雹': 'the hail (雹)', '疫': 'the epidemics (疫)'}
MONTH = S.MONTH
DATE_TOKEN = (r'(?:(?P<era>' + ERA_RE + r')?(?P<year>元|[' + NUMS + r']+)(?:年|載)|(?P<era2>' + ERA_RE +
              r')(?P<when>初|中|末)|(?P<this>是歲|是年|是月|是日|是夕|是夜|是時|明年|翌日|是春|是夏|是秋|是冬|自是)|(?P<month>' +
              MONTH + r')|(?P<season>[春夏秋冬])(?![^，。、]{0,3}[州府郡縣])|(?P<day>[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]'
              r'(?:朔|晦)?|朔|晦)|(?:初|上|中|下)旬|伏日|夜|晝|日)')
DATE_RE = re.compile(r'^(?:(?:' + DATE_TOKEN + r')、?)+[，、]?')
# the treatise's comments on an omen (占曰…, …之象也), not records
COMMENT = (r'占曰|占為|其占|之象|象也|易傳|傳曰|說者|先儒|天戒|陰陽|陰氣|陽氣|少陰|少陽|近[^，。；]{1,6}也|^又曰|^又云|'
           r'^又占|曰：「')


def clauses(p):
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
    """(vol, heading, kind, era, year, month, sentence, body, dated) of the headings of KINDS."""
    for vol in FIVE:
        for head, paras in headed(vol):
            kind = KINDS.get(head)
            if not kind:
                continue
            era = year = month = None
            last = None
            for p in paras:
                for sent in clauses(p):
                    m = DATE_RE.match(sent)
                    dated = bool(m and m.group(0))
                    if dated:
                        for mm in re.finditer(DATE_TOKEN, m.group(0)):
                            if mm.group('era') or mm.group('era2'):
                                z = mm.group('era') or mm.group('era2')
                                era = (z, era_start(z, last))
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
                        if year:
                            last = year
                    yield vol, head, kind, era, year, month, sent, sent[m.end():] if dated else sent, dated


def year_en(era, y):
    return f'the {S.ordinal(y - era[1] + 1)} year of {ERA_EN[era]} ({y})'


# ---------------------------------------------------------------- places
# the circuits of the treatise of geography: their middle (lon, lat) and how far from it their seats may be (km)
CIRCUIT = {'關內道': (108.5, 36.5, 700), '河南道': (116.0, 35.0, 600), '河東道': (112.3, 37.8, 450),
           '河北道': (116.0, 38.5, 600), '山南東道': (111.5, 31.5, 500), '山南西道': (107.0, 31.5, 450),
           '隴右道': (100.0, 38.0, 1500), '淮南道': (117.5, 31.8, 450), '江南東道': (119.5, 28.5, 600),
           '江南西道': (114.5, 28.0, 600), '黔南道': (108.0, 28.0, 450), '劍南道': (103.5, 30.0, 600),
           '嶺南道': (109.5, 22.5, 1000)}
# seats set here: (English name, lon, lat[, country]); the Tang prefectures the Song had not, or had elsewhere
TANG_PREF = {
    '京兆府': ("Jingzhao (Xi'an)", 108.94, 34.26), '雍州': ("Yongzhou (Xi'an)", 108.94, 34.26),
    '河南府': ('Henan (Luoyang)', 112.45, 34.62), '洛州': ('Luozhou (Luoyang)', 112.45, 34.62),
    '東都': ('the eastern capital, Luoyang', 112.45, 34.62), '東京': ('the eastern capital, Luoyang', 112.45, 34.62),
    '神都': ('the divine capital, Luoyang', 112.45, 34.62), '洛陽': ('Luoyang', 112.45, 34.62),
    '北都': ('the northern capital, Taiyuan', 112.48, 37.72), '太原府': ('Taiyuan', 112.48, 37.72),
    '幷州': ('Bingzhou (Taiyuan)', 112.48, 37.72), '太原': ('Taiyuan', 112.48, 37.72),
    '汴州': ('Bianzhou (Kaifeng)', 114.34, 34.80), '宣武': ('Xuanwu (Kaifeng)', 114.34, 34.80),
    '魏州': ('Weizhou (Daming)', 115.15, 36.29), '恆州': ('Hengzhou (Zhengding)', 114.57, 38.15),
    '鎮州': ('Zhenzhou (Zhengding)', 114.57, 38.15), '岐州': ('Qizhou (Fengxiang)', 107.39, 34.52),
    '鳳翔府': ('Fengxiang', 107.39, 34.52), '申州': ('Shenzhou (Xinyang)', 114.07, 32.12),
    '豫州': ('Yuzhou (Runan)', 114.36, 33.01), '蔡州': ('Caizhou (Runan)', 114.36, 33.01),
    '沁州': ('Qinzhou (Qinyuan)', 112.33, 36.50), '涿州': ('Zhuozhou', 115.97, 39.49),
    '薊州': ('Jizhou (Jizhou, Tianjin)', 117.41, 40.05), '檀州': ('Tanzhou (Miyun)', 116.84, 40.38),
    '媯州': ('Guizhou (Huailai)', 115.52, 40.41), '營州': ('Yingzhou (Chaoyang)', 120.45, 41.57),
    '勝州': ('Shengzhou (Jungar)', 111.13, 39.86), '譙州': ('Qiaozhou (Mengcheng)', 116.56, 33.27),
    # 鴻州 (691-701) and 穀州 (618-657) were gone by the time of the treatise of geography
    '鴻州': ('Hongzhou (near Weinan)', 109.47, 34.50), '穀州': ('Guzhou (west of Luoyang)', 112.0, 34.6),
    # and 戴州 (622-643), 觀州 (621-643) and 仙州 (716-738)
    '戴州': ('Daizhou (Chengwu)', 115.89, 34.95), '觀州': ('Guanzhou (near Fucheng)', 116.2, 37.8),
    '仙州': ('Xianzhou (Ye county)', 113.35, 33.62), '隋州': ('Suizhou', 113.37, 31.72),
    # where the Song's prefecture of the name, or today's unit of it, is another place
    '威州': ('Weizhou (Zhongning)', 105.88, 37.43), '泌州': ('Bizhou (Biyang)', 113.32, 32.73),
    '臨州': ('Linzhou (Lintao)', 103.86, 35.38), '疊州': ('Diezhou (Tewo)', 103.22, 34.06),
    '崖州': ('Yazhou (Haikou)', 110.35, 19.98), '振州': ('Zhenzhou (Sanya)', 109.17, 18.36),
    '萬安州': ("Wan'anzhou (Lingshui)", 110.04, 18.50), '循州': ('Xunzhou (Huizhou)', 114.41, 23.11),
    '惠州': ('Huizhou (Ci county)', 114.38, 36.37),
    '恩州': ('Enzhou (Enping)', 112.30, 22.18), '雄州': ('Xiongzhou (Zhongning)', 105.68, 37.49),
    '泉州': ('Quanzhou', 118.59, 24.91), '閩州': ('Minzhou (Fuzhou)', 119.30, 26.08),
    '括州': ('Kuozhou (Lishui)', 119.92, 28.45), '處州': ('Chuzhou (Lishui)', 119.92, 28.45),
    '交州': ('Jiaozhou (Hanoi)', 105.85, 21.03, 'VN'), '驩州': ('Huanzhou (Vinh)', 105.68, 18.67, 'VN'),
    '愛州': ('Aizhou (Thanh Hoa)', 105.78, 19.81, 'VN'), '峯州': ('Fengzhou (Viet Tri)', 105.40, 21.32, 'VN'),
    '安南': ('Annam (Hanoi)', 105.85, 21.03, 'VN'), '振武': ('Zhenwu (Horinger)', 111.82, 40.38),
    '天德': ('Tiande (Urad)', 108.55, 41.05), '靈武': ('Lingwu', 106.34, 38.10),
    '涼州': ('Liangzhou (Wuwei)', 102.64, 37.93), '沙州': ('Shazhou (Dunhuang)', 94.66, 40.14),
    '甘州': ('Ganzhou (Zhangye)', 100.45, 38.93), '肅州': ('Suzhou (Jiuquan)', 98.49, 39.73),
    '瓜州': ('Guazhou', 95.78, 40.52), '伊州': ('Yizhou (Hami)', 93.51, 42.83), '西州': ('Xizhou (Turpan)', 89.19, 42.95),
    '鄯州': ('Shanzhou (Ledu)', 102.40, 36.48), '廓州': ('Kuozhou (Hualong)', 102.26, 36.10),
    '巂州': ('Xizhou (Xichang)', 102.26, 27.89), '維州': ('Weizhou (Li county)', 103.17, 31.44),
    '松州': ('Songzhou (Songpan)', 103.60, 32.64), '叢州': ('Congzhou (Songpan)', 103.60, 32.64),
    '昇州': ('Shengzhou (Nanjing)', 118.78, 32.04), '錦州': ('Jinzhou (Mayang)', 109.80, 27.87),
    '播州': ('Bozhou (Zunyi)', 106.93, 27.72), '思州': ('Sizhou (Yanhe)', 108.50, 28.56),
    '夷州': ('Yizhou (Fenggang)', 107.72, 27.95), '費州': ('Feizhou (Dejiang)', 108.12, 28.26),
    '溪州': ('Xizhou (Yongshun)', 109.85, 28.99), '敍州': ('Xuzhou (Qianyang)', 110.20, 27.33),
    '豐州': ('Fengzhou (Wuyuan)', 108.27, 41.09), '鹽州': ('Yanzhou (Dingbian)', 107.60, 37.58),
    '宥州': ('Youzhou (Otog Front)', 107.48, 38.18), '銀州': ('Yinzhou (Mizhi)', 110.18, 37.76),
    '會州': ('Huizhou (Jingyuan)', 104.68, 36.57), '武州': ('Wuzhou (Xuanhua)', 115.06, 40.61),
    '雲州': ('Yunzhou (Datong)', 113.30, 40.08), '朔州': ('Shuozhou', 112.43, 39.33),
    '蔚州': ('Yuzhou (Lingqiu)', 114.23, 39.44), '易州': ('Yizhou (Yi county)', 115.50, 39.35),
    '平州': ('Pingzhou (Lulong)', 118.87, 39.89), '景州': ('Jingzhou (Fucheng)', 116.15, 37.87),
    # the military governorships the treatise names, at their seat
    '昭義': ('Zhaoyi (Changzhi)', 113.11, 36.20), '天平': ('Tianping (Dongping)', 116.30, 35.91),
    '義成': ('Yicheng (Hua county)', 114.52, 35.58), '忠武': ('Zhongwu (Xuchang)', 113.82, 34.02),
    '武寧': ('Wuning (Xuzhou)', 117.19, 34.26), '平盧': ('Pinglu (Qingzhou)', 118.48, 36.70),
    '成德': ('Chengde (Zhengding)', 114.57, 38.15), '義武': ('Yiwu (Dingzhou)', 114.98, 38.52),
    '盧龍': ('Lulong (Beijing)', 116.35, 39.88), '朔方': ('Shuofang (Lingwu)', 106.34, 38.10),
    '桂管': ('Guiguan (Guilin)', 110.29, 25.27), '容管': ('Rongguan (Rong county)', 110.55, 22.86),
    '邕管': ('Yongguan (Nanning)', 108.32, 22.82),
}
# a name that was another prefecture's before a year: name → [(until year, entry)]
UNTIL = {'泉州': [(711, ('Quanzhou (Fuzhou)', 119.30, 26.08))],
         # 原州 was at Guyuan until Tibet took it in 763, later at Linjing (Zhenyuan), the Song's 原州
         '原州': [(763, ('Yuanzhou (Guyuan)', 106.28, 36.00))]}
# words of the treatise that are not the prefecture of their characters
NOOP = ('太原倉', '官河', '州縣', '諸州', '列郡', '郡縣', '郡國', '州郡', '旁州', '諸道', '八州', '九州', '等道州', '諸道州', '道州縣')
CAPITAL = ('京師', '京城', '上都', '西京', '都城', '京畿', '畿內', '畿輔', '長安', '都下',
           # the palace and the offices of Chang'an
           '含元殿', '宣政', '太廟', '禁中', '延喜門', '景風門', '光化門', '金吾', '興慶宮', '大明宮', '左藏庫', '苑中')
REGION = {
    '關內': ('Guannei (Shaanxi)', 108.5, 35.5), '關中': ('Guanzhong', 108.9, 34.5), '關輔': ('Guanzhong', 108.9, 34.5),
    '三輔': ('Guanzhong', 108.9, 34.5), '河南': ('Henan', 115.5, 34.8), '河北': ('Hebei', 115.8, 38.0),
    '河朔': ('Hebei', 115.8, 38.3), '河東': ('Hedong (Shanxi)', 112.3, 37.5), '河西': ('Hexi (the Gansu corridor)', 100.5, 38.5),
    '隴右': ('Longyou (Gansu)', 104.0, 35.5), '山東': ('the lands east of the mountains', 116.0, 36.0),
    '關東': ('the lands east of the passes', 115.0, 35.0), '山南東': ('Shannan East', 112.0, 31.8),
    '山南西': ('Shannan West', 107.0, 32.3), '山南': ('Shannan', 110.0, 31.5), '江淮': ('the Yangtze and Huai lands', 118.0, 31.5),
    '淮南': ('Huainan', 118.0, 32.3), '淮海': ('the lands by the Huai and the sea', 119.0, 33.5), '江南': ('Jiangnan', 117.0, 29.5),
    '江東': ('Jiangdong', 119.0, 31.0), '淮西': ('Huaixi', 114.6, 32.8), '江西': ('Jiangxi', 115.8, 27.8), '江左': ('Jiangzuo (the lower Yangtze)', 119.0, 31.5),
    '浙東': ('Zhedong (eastern Zhejiang)', 120.8, 29.3), '浙西': ('Zhexi (northern Zhejiang and southern Jiangsu)', 120.2, 30.9),
    '江浙': ('Jiangnan and Zhejiang', 119.5, 30.5), '湖南': ('Hunan', 112.5, 27.0), '荊南': ('Jingnan (Jiangling)', 112.2, 30.3),
    '嶺南': ('Lingnan', 111.0, 23.5), '廣南': ('Lingnan', 111.0, 23.5), '劍南': ('Jiannan (Sichuan)', 104.0, 30.5),
    '黔中': ('Qianzhong', 108.0, 28.0), '黔南': ('Qiannan', 107.5, 27.5), '福建': ('Fujian', 118.5, 26.0),
    '東川': ('eastern Sichuan', 105.5, 30.2), '西川': ('western Sichuan', 104.0, 30.5), '北邊': ('the northern frontier', 110.0, 40.5),
    '吳': ('Wu (southern Jiangsu)', 120.0, 31.0), '楚': ('Chu (Hubei and Hunan)', 113.0, 30.0),
    '巴': ('Ba (eastern Sichuan)', 107.5, 30.5), '蜀': ('Shu (Sichuan)', 104.0, 30.7),
}
PAIRS = {'浙東、西': ('浙東', '浙西'), '浙東西': ('浙東', '浙西'), '山南東西': ('山南東', '山南西'), '山南東、西': ('山南東', '山南西'),
         '吳、楚、巴、蜀': ('吳', '楚', '巴', '蜀'), '江、淮': ('江南', '淮南'), '兩浙': ('浙東', '浙西')}
# names of the treatise that the treatise of geography does not give (豪州, the old form of 濠州)
ALIAS = {'豪州': '濠州', '唐州': '泌州', '廣陵': '揚州', '磁州': '惠州'}
# prefectures whose seat neither the Song's prefecture nor today's units give, and we do not set by hand
NO_SEAT = {'恭州', '巒州', '古州'}
# counties of the treatise under a name they no longer had in the treatise of geography (新豐, 昭應 from 747)
OLD_COUNTY = {'新豐': '京兆府'}
# counties' names that are words too
BARE_STOP = {'太平', '神山', '永樂', '長樂', '安定', '平原', '大同', '萬年', '長壽', '新安', '永和', '安樂', '永安', '東陽',
             '安平', '平陽', '武功', '大寧', '長平', '咸寧', '萬安', '永寧', '安仁', '仁和', '清化', '和平', '樂平', '大安',
             '長道', '南安', '北海', '東海', '南海', '西河', '武安', '安業', '天水', '正平', '昌樂', '樂安', '安陸', '始安',
             '孝義'}
# what may follow a county named without 縣
BARE_AFTER = r'[、及等縣大暴地山水雨雹霜雪風蝗旱饑飢疫火河江海民人城有又皆橋尤]'
# rivers: a bare list of these (伊、洛及支川皆溢) is not of prefectures, but one with a name that is no river's
# is (鄜、坊水)
RIVERS = set('伊洛瀍澗穀灞滻渭涇汾漳淄沂泗汴江漢淮河濟湘沅澧資沔洮')
RIVER_AFTER = r'^(?:及[^，。；]{0,4})?[^，。；]{0,3}(?:溢|漲|決|竭|涸|暴|水|流|清)'
REALM = S.REALM + r'|諸道'
# the rivers of the two capitals: a flood of theirs that names no place is put at their city
RIVER = {'洛': '東都', '伊': '東都', '瀍': '東都', '澗': '東都', '穀': '東都', '灞': '京師', '滻': '京師', '渭': '京師', '澧': '澧州', '浙江': '杭州'}
TANG_PREF = {S.norm(k): v for k, v in TANG_PREF.items()}
REGION = {S.norm(k): v for k, v in REGION.items()}
ALIAS = {S.norm(k): S.norm(v) for k, v in ALIAS.items()}


def capital_at(y):
    if y >= 904:
        return 'the capital, Luoyang', 112.45, 34.62
    return "the capital, Chang'an (Xi'an)", 108.94, 34.26


def short_name(name):
    """A prefecture's name in pinyin: 貝州 → Beizhou, 京兆府 → Jingzhao, 睢陽郡 → Suiyang."""
    stem = re.sub(r'(府|郡)$', '', name)
    if stem.endswith('州'):
        return S.pinyin(stem[:-1]) + 'zhou'
    return S.pinyin(stem)


def town_of(label):
    """The town of today in a Song label: 'Kaide (Chanzhou, Puyang)' → Puyang; 'Yangzhou' → Yangzhou."""
    m = re.search(r'\(([^()]*)\)\s*$', label)
    return m.group(1).split(',')[-1].strip() if m else label


def geography():
    """[{'name', 'jun', 'old', 'circuit', 'counties', 'seat'}] of the treatise of geography."""
    out = []
    circuit = None
    for vol in GEO:
        cur = None
        for line in clean(page(vol)).split('\n'):
            line = line.strip()
            h = re.match(r'^(=+)\s*([^=]+?)\s*\1$', line)
            if h:
                name = h.group(2).strip()
                if name.endswith('道'):
                    circuit, cur = name, None
                elif re.search(r'(州|府)$', name) and '都護' not in name:
                    cur = {'name': name, 'circuit': circuit, 'text': ''}
                    out.append(cur)
                else:
                    cur = None
                continue
            if cur is not None and line:
                cur['text'] += line
    for p in out:
        t = p['text']
        m = re.match(r'^' + re.escape(p['name']) + r'，?([\u4e00-\u9fff]{1,4}郡)', t)
        p['jun'] = m.group(1) if m else None
        head = re.split(r'土貢|厥貢|戶[一二三四五六七八九十百千萬]', t)[0]
        old = []
        for o in re.findall(r'本(?!隸)([\u4e00-\u9fff]{1,3}(?:州|郡))', head):
            two = re.fullmatch(r'([\u4e00-\u9fff]{1,2}州)([\u4e00-\u9fff]{1,2}郡)', o)
            old += [two.group(1), two.group(2)] if two else [o]
        p['old'] = [o for o in old if o != p['name']]
        m = re.search(r'縣[一二三四五六七八九十]+[。：:](.*)$', t)
        p['counties'] = [c for c in re.split(r'[，。]', m.group(1)) if c and len(c) <= 4] if m else []
        seats = [s for s in re.findall(r'治([\u4e00-\u9fff]{1,3}?)(?=[，。；縣]|$)', head) if s in p['counties']]
        p['seat'] = seats[-1] if seats else (p['counties'][0] if p['counties'] else None)
        del p['text']
    return out


class Gazetteer:
    def __init__(self):
        self.units = S.load_units()
        self.pref = {}               # name → (English, lon, lat, country)
        self.alias = {}              # name → the prefecture's name in the treatise of geography
        self.counties = collections.defaultdict(list)
        self.missed = collections.Counter()
        self.how = collections.Counter()
        geo = geography()
        for p in geo:
            got = self.seat_of(p)
            if not got:
                self.missed['prefecture with no seat: ' + p['name']] += 1
                continue
            if p['name'] in self.pref:
                self.missed[f"two prefectures of one name: {p['name']} ({p['circuit']}: left out)"] += 1
                continue
            self.pref[p['name']] = got
            for c in p['counties']:
                self.counties[c].append((p['name'], p['circuit']))
        for c, pref in OLD_COUNTY.items():
            if pref in self.pref and c not in self.counties:
                self.counties[c].append((pref, None))
        for p in geo:                # the commanderies' and the earlier names, where no prefecture has the name
            if p['name'] not in self.pref:
                continue
            for o in ([p['jun']] if p['jun'] else []) + p['old']:
                if o not in self.pref and o not in self.alias:
                    self.alias[o] = p['name']
        for k, v in TANG_PREF.items():
            self.pref[k] = v if len(v) == 4 else v + ('CN',)
        for k, v in ALIAS.items():
            self.alias.setdefault(k, v)
        for name in list(self.pref):         # 成都 is 成都府
            stem = name[:-1]
            if (name.endswith('府') and len(stem) >= 2 and stem not in REGION and stem not in STARTS and
                    stem not in CAPITAL and stem not in self.pref and stem not in self.alias):
                self.alias[stem] = name
        # counties named without 縣 (定襄地震, 新豐、渭南大雨): two characters, not an era's, a region's or a word's
        self.bare = {c for c in self.counties if len(c) == 2 and c not in STARTS and c not in REGION and
                     c not in CAPITAL and c not in BARE_STOP and not self.pref_of(c) and not self.pref_of(c + '州')}
        names = list(self.pref) + list(self.alias)
        words = ([(w, 'pair') for w in PAIRS] + [(w, 'capital') for w in CAPITAL] +
                 [(w, 'noop') for w in NOOP] + [(n, 'pref') for n in names] +
                 [(w, 'region') for w in REGION if len(w) > 1] + [(c + '縣', 'county') for c in self.counties])
        self.kind_of = {}
        for w, k in words:
            self.kind_of.setdefault(w, k)
        self.scan_re = re.compile('|'.join(re.escape(w) for w in sorted(self.kind_of, key=len, reverse=True)))
        self.list_re = re.compile(r'((?:[\u4e00-\u9fff]{1,4}、)+[\u4e00-\u9fff]{1,4}?)(?:[二三四五六七八九十]+|諸|等|數)?'
                                  r'(州|府|郡|縣)')

    def seat_of(self, p):
        """(English, lon, lat, country) of a prefecture of the treatise of geography."""
        name = p['name']
        if name in NO_SEAT:
            return None
        if name in TANG_PREF:
            v = TANG_PREF[name]
            self.how['by hand'] += 1
            return v if len(v) == 4 else v + ('CN',)
        mid = CIRCUIT.get(p['circuit'])
        for n in [name] + p['old']:
            key = n if n in S.PREF else S.ALIAS.get(n)
            if key in S.PREF:
                lab, lo, la = S.PREF[key]
                if mid and S.km(mid[:2], (lo, la)) > mid[2]:
                    self.missed[f'Song seat far from the circuit: {name} ({key})'] += 1
                    continue
                own = short_name(name)
                town = town_of(lab)
                self.how['the Song seat'] += 1
                return (own if own == town else f'{own} ({town})'), lo, la, 'CN'
        for n in ([p['seat']] if p['seat'] else []) + [name]:
            stem = re.sub(r'州$', '', n) if n == name else n
            hits = [u for u in self.units.get(n, []) + (self.units.get(stem, []) if stem != n else [])
                    if mid and S.km(mid[:2], (u['lon'], u['lat'])) <= mid[2]]
            if hits:
                u = min(hits, key=lambda u: S.km(mid[:2], (u['lon'], u['lat'])))
                town = S.en_of_unit(u) or S.pinyin(n)
                own = short_name(name)
                self.how['today\'s unit of its seat or name'] += 1
                return (own if own == town else f'{own} ({town})'), round(u['lon'], 3), round(u['lat'], 3), 'CN'
        return None

    def pref_of(self, name):
        """The name as a key of the gazetteer (a prefecture's own name, or one of its other names), or None."""
        if name in self.pref or self.alias.get(name) in self.pref:
            return name
        return None

    def canon(self, key):
        return key if key in self.pref else self.alias[key]

    def entry(self, key, y):
        """(English, lon, lat, country) of a name in year y: another name of a prefecture is put at its seat, under
        its own name (睢陽郡 → Suiyang (Shangqiu))."""
        for until, v in UNTIL.get(key, ()):
            if y < until:
                return v + ('CN',)
        if key in self.pref:
            return self.pref[key]
        lab, lo, la, cc = self.pref[self.alias[key]]
        own, town = short_name(key), town_of(lab)
        return (own if own == town else f'{own} ({town})'), lo, la, cc

    def near(self, keys, most=300):
        """Whether the prefectures of a name run together lie within most km of each other."""
        at = [self.pref[self.canon(k)][1:3] for k in keys]
        return all(S.km(a, b) <= most for i, a in enumerate(at) for b in at[i + 1:])

    def part_items(self, p, suffix):
        """The places of one part of a list: [(kind, key)] (魏博 → 魏州, 博州; 京師 → the capital), or None."""
        if suffix == '縣':
            if p in self.counties:
                return [('county', p)]
            if p.endswith('縣') and p[:-1] in self.counties:
                return [('county', p[:-1])]
            return None
        if self.pref_of(p):
            return [('pref', p)]
        if p in REGION and len(p) > 1:         # 河南及陳、許二州: the region, not 河南府
            return [('region', p)]
        for n in [p + suffix, p + '州', p + '府']:
            if self.pref_of(n):
                return [('pref', n)]
        if p in CAPITAL:
            return [('capital', p)]
        # in a list that ends in 州 two names run together may be farther apart (汴揚等州: 汴州 and 揚州)
        if 2 <= len(p) <= 4 and all(self.pref_of(ch + '州') for ch in p) and (len(p) > 2 or
                                                                              self.near([ch + '州' for ch in p], 800)):
            return [('pref', ch + '州') for ch in p]
        if '及' in p.strip('及'):
            got = [self.part_items(x, suffix) for x in p.split('及')]
            if all(got):
                return [y for x in got for y in x]
        if p in self.bare:
            return [('county', p)]
        return None

    def list_items(self, parts, suffix):
        """The places of a list's parts, each a list of (kind, key) or None, and where in the first part its name
        starts (壞江陵 → 1)."""
        out = []
        off = 0
        for i, part in enumerate(parts):
            got = None
            if i == 0:
                # a region or the capital before the list's first name (河南陳、許、蔡等州, 京畿雍、同、絳等州)
                head = next((w for w in sorted(list(REGION) + list(CAPITAL), key=len, reverse=True)
                             if len(w) > 1 and part.startswith(w) and len(part) > len(w)), None)
                if head:
                    got = self.part_items(part[len(head):], suffix)
                    off = len(head) if got else 0
            if got is None:
                got = self.part_items(part, suffix)
            if got is None and i == 0:
                for j in range(1, len(part)):
                    got = self.part_items(part[j:], suffix)
                    if got:
                        off = j
                        break
            out.append(got)
        return out, off

    def tokens(self, text):
        found = []
        # a region and a count of its prefectures (河北州二十二) is not a prefecture (河北州)
        text = re.sub(r'(?<=[南北東西內右中輔畿])(?=(?:州|郡)(?:[一二三四五六七八九十百]|諸|數))', '，', text)
        blank = list(text)
        for w, regs in PAIRS.items():
            for m in re.finditer(re.escape(w), text):
                for r in regs:
                    found.append((m.start(), 'region', r))
                for k in range(m.start() - (m.start() > 0 and text[m.start() - 1] == '、'), m.end()):
                    blank[k] = '□'          # and the mark before it (宣、歙、兩浙疫)
        for m in self.list_re.finditer(''.join(blank)):
            parts = m.group(1).split('、')
            items, off = self.list_items(parts, m.group(2))
            if sum(1 for x in items if x) < 2 or not (items[-1] or len(parts[-1]) <= 2):
                continue
            if not items[0]:
                off = len(parts[0]) + 1
            for j, (part, x) in enumerate(zip(parts, items)):
                if not x and (j or len(part) <= 2):
                    self.missed['place not in the gazetteer: ' + part + m.group(2)] += 1
            for x in items:
                for kind, key in (x or ()):
                    found.append((m.start() + off, kind, key))
            # a region or the capital before the first name is where the prefectures are, not a place of its own
            for k in range(m.start() + (0 if items[0] else off), m.end()):
                blank[k] = '□'
        # bare lists of one-character names (蒲、陝地震), not of rivers (伊、洛及支川皆溢)
        for m in re.finditer(r'(?:^|(?<=[，。；：及、]))((?:[\u4e00-\u9fff]、)+[\u4e00-\u9fff])(?![\u4e00-\u9fff]?[、州府郡縣])',
                             ''.join(blank)):
            if re.match(RIVER_AFTER, text[m.end():]) and all(x in RIVERS for x in m.group(1).split('、')):
                continue
            got = [self.pref_of(x + '州') for x in m.group(1).split('、')]
            if all(got):
                for x in got:
                    found.append((m.start(), 'pref', x))
                for k in range(m.start(), m.end()):
                    blank[k] = '□'
        # names run together (陳許州, 鄂岳陳許等州, 陝華同等州)
        for m in re.finditer(r'(?:^|(?<=[，。；：及、]))([\u4e00-\u9fff]{2,9})(?:等)?州', ''.join(blank)):
            w = m.group(1)
            if self.pref_of(w + '州') or w in REGION or w in CAPITAL:
                continue
            head = next((r for r in sorted(REGION, key=len, reverse=True) if len(r) > 1 and w.startswith(r)), '')
            got = [self.pref_of(x + '州') for x in w[len(head):]]
            if got and all(got) and (len(got) > 2 or self.near(got)):
                for x in got:
                    found.append((m.start() + len(head), 'pref', x))
                for k in range(m.start(), m.end()):
                    blank[k] = '□'
        # two prefectures in two characters (滄景, 淄青: the names of military governorships)
        for m in re.finditer(r'(?:^|(?<=[，。；：及、]))([\u4e00-\u9fff]{2})(?=[、，及等]|' + BARE_AFTER + ')',
                             ''.join(blank)):
            w = m.group(1)
            if (w in REGION or w in CAPITAL or w in STARTS or w in self.bare or self.pref_of(w) or self.pref_of(w + '州')
                    or w in self.counties):
                continue
            got = [self.pref_of(x + '州') for x in w]
            if all(got) and self.near(got):
                for x in got:
                    found.append((m.start(), 'pref', x))
                for k in range(m.start(), m.end()):
                    blank[k] = '□'
        # counties named without 縣
        for m in re.finditer(r'(?:^|(?<=[，。；：及、]))([\u4e00-\u9fff]{2})(?=' + BARE_AFTER + ')', ''.join(blank)):
            if m.group(1) in self.bare:
                found.append((m.start(), 'county', m.group(1)))
                for k in range(m.start(), m.end()):
                    blank[k] = '□'
        rest = ''.join(blank)
        for m in self.scan_re.finditer(rest):
            w = m.group(0)
            k = self.kind_of[w]
            if k == 'noop' or (k == 'region' and rest[m.end():m.end() + 1] == '縣'):    # 陝州之河北縣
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
        cands = self.counties.get(c, [])
        if not cands:
            return None
        pick = [x for x in cands if x[0] in prefs_named]
        if not pick and near:
            ok = [x for x in cands if S.km(near, self.pref[x[0]][1:3]) < 300]
            pick = sorted(ok, key=lambda x: S.km(near, self.pref[x[0]][1:3]))[:1]
        if not pick:
            if len(cands) > 1:
                self.missed['county of several prefectures: ' + c] += 1
                return None
            pick = cands
        pref = pick[0][0]
        lab, lo, la, cc = self.pref[pref]
        hits = sorted(self.units.get(c, []), key=lambda u: S.km((lo, la), (u['lon'], u['lat'])))
        if hits and S.km((lo, la), (hits[0]['lon'], hits[0]['lat'])) < 120:
            u = hits[0]
            return (S.en_of_unit(u) or S.pinyin(c)) + ' county', round(u['lon'], 3), round(u['lat'], 3), pref, cc
        return f'{S.pinyin(c)} county in {lab}', lo, la, pref, cc

    def sites(self, text, y):
        toks = self.tokens(text)
        prefs_named = {self.canon(k) for _, kind, k in toks if kind == 'pref'}
        prefs_named |= {self.counties[k][0][0] for _, kind, k in toks
                        if kind == 'county' and len(self.counties.get(k, [])) == 1}
        out = []
        first = None
        for pos, kind, key in toks:
            if kind == 'pref':
                lab, lo, la, cc = self.entry(key, y)
                s = {'en': lab, 'lon': lo, 'lat': la, 'kind': 'pref', 'zh': key, 'pref': self.canon(key), 'pos': pos,
                     'cc': cc}
            elif kind == 'region':
                lab, lo, la = REGION[key]
                s = {'en': lab, 'lon': lo, 'lat': la, 'kind': 'region', 'zh': key, 'pref': None, 'pos': pos, 'cc': 'CN'}
            elif kind == 'capital':
                lab, lo, la = capital_at(y)
                s = {'en': lab, 'lon': lo, 'lat': la, 'kind': 'capital', 'zh': key, 'pref': None, 'pos': pos, 'cc': 'CN'}
            else:
                near = (first['lon'], first['lat']) if first else None
                got = self.county_site(key, prefs_named, near)
                if not got:
                    continue
                s = {'en': got[0], 'lon': got[1], 'lat': got[2], 'kind': 'county', 'zh': key + '縣', 'pref': got[3],
                     'pos': pos, 'cc': got[4]}
                if out and out[-1]['kind'] == 'pref' and out[-1]['pref'] == got[3] and pos - out[-1]['pos'] <= len(out[-1]['zh']) + 1:
                    out.pop()
            if first is None:
                first = s
            if not any(o['zh'] == s['zh'] or o['kind'] == s['kind'] == 'capital' or
                       (o['lon'], o['lat'], o['kind']) == (s['lon'], s['lat'], s['kind']) for o in out):
                out.append(s)
        return out


# ---------------------------------------------------------------- records
def read(gaz):
    out = []
    left = collections.Counter()
    order = 0
    last = None            # the last record's (heading, sites, year, month)
    for vol, head, kind, era, year, month, sent, body, dated in sentences():
        if not dated and re.search(COMMENT, body):
            left['a comment of the treatise'] += 1
            continue
        again = (re.match(r'^(?:又|亦|復|皆)', body) and last and last[0] == head and year and
                 0 <= year - last[2] <= 5)
        likewise = again and re.search(r'^(?:又|亦|復|皆)[^，。；]{0,3}(?:如之|然|震|水|旱|蝗|饑|疫|雹|霜|雪|雨|風|火|災)', body)
        if not (S.harmful(kind, sent, body) or likewise):
            left['not a disaster (or no harm told)'] += 1
            if dated:
                last = None
            continue
        if year is None:
            left["no year (an era's middle or end, or a year the era did not have)"] += 1
            continue
        sites = gaz.sites(body, year)
        note = None
        if not sites:
            unknown = [w for w in re.findall(r'[\u4e00-\u9fff]{1,2}(?:州|府|郡|縣)(?![^，。；]{0,2}(?:縣|州))', body)
                       if not re.search(r'(?:諸|等|數|旁|[一二三四五六七八九十]|^[州府郡縣])(?:州|府|郡|縣)$', w)
                       and w[:-1] not in REGION and w[:-1] not in ('天下', '諸道', '道')]
            # the words just before those of the disaster, if any, must not be a place (定襄地震)
            m = re.search(S.WORDS[kind][0], body)
            lead = re.split(r'[，；。：]', body[:m.start()])[-1] if m else ''
            if lead and not re.fullmatch(r'(?:是|夜|晝|日|大|又|亦|復|皆|自|至|而|則|時|天下|天|地|暴|甚|久|連|陰|霖|雨|始|'
                                         r'春|夏|秋|冬|歲|頻|屢|比|累|仍|俄|既|乃|因|隕|螟|所在|諸道|四方)+', lead):
                unknown.append(lead)
            rivers = re.findall(r'(?:^|(?<=[，；、及]))(浙江(?=溢|水)|[洛伊瀍澗穀灞滻渭澧](?=水|、|及))', body)
            if again and not unknown:
                sites = [dict(s) for s in last[1]]
                note = ('again', last[2], last[3])
            elif kind in ('floods', 'rains') and rivers and all(r in RIVER for r in rivers):
                at = RIVER[rivers[0]]
                if at == '京師':
                    lab, lo, la = capital_at(year)
                    sites = [{'en': lab, 'lon': lo, 'lat': la, 'kind': 'capital', 'zh': at, 'pref': None, 'pos': 0,
                              'cc': 'CN'}]
                else:
                    lab, lo, la, cc = gaz.entry(at, year)
                    sites = [{'en': lab, 'lon': lo, 'lat': la, 'kind': 'pref', 'zh': at, 'pref': at, 'pos': 0, 'cc': cc}]
                note = ('river', tuple(dict.fromkeys(rivers)))
            elif kind == 'earthquake' and not unknown:
                lab, lo, la = capital_at(year)
                sites = [{'en': lab, 'lon': lo, 'lat': la, 'kind': 'capital', 'zh': '', 'pref': None, 'pos': 0, 'cc': 'CN'}]
                note = ('noplace',)
            elif re.search(REALM, body) and kind in ('drought', 'famine', 'floods', 'locusts', 'epidemic') and not unknown:
                lab, lo, la = capital_at(year)
                sites = [{'en': lab, 'lon': lo, 'lat': la, 'kind': 'realm', 'zh': '', 'pref': None, 'pos': 0, 'cc': 'CN'}]
                note = ('realm',)
            else:
                left['no place we can tell'] += 1
                for w in unknown:
                    gaz.missed['place not in the gazetteer: ' + w] += 1
                if dated:
                    last = None
                continue
        last = (head, sites, year, month)
        cs = S.clusters(sites, 400 if kind == 'earthquake' else 150)
        for i, c in enumerate(cs):
            order += 1
            out.append({'vol': vol, 'head': head, 'kind': kind, 'era': era, 'y': year, 'month': month, 'sent': sent,
                        'sites': c, 'others': [s for j, cc in enumerate(cs) if j != i for s in cc], 'note': note,
                        'order': order})
    return out, left


def load_known(data):
    """{year: [(label, lon, lat)]} of our disasters and epidemics in China and northern Vietnam, 610 to 915 (but
    ours, tp1v…)."""
    known = collections.defaultdict(list)
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < 610 or int(m.group(1)) > 915:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []):
            if re.match(r'tp1v\d+x\d+$', str(e.get('i', ''))):
                continue
            y, lo, la = e.get('y'), e.get('lo'), e.get('la')
            if y is None or lo is None or la is None or not 610 <= y <= 915:
                continue
            if 80 <= lo <= 125 and 15 <= la <= 45 and e.get('t') in ('disaster', 'epidemic'):
                known[y].append((e.get('l', ''), lo, la))
    return known


def known_as(r, known):
    a = (r['sites'][0]['lon'], r['sites'][0]['lat'])
    for label, lo, la in known.get(r['y'], ()):
        if re.search(S.EN_WORDS[r['kind']], label, re.I) and S.km(a, (lo, la)) <= 150:
            return label
    return None


def record(r, n, folded):
    c = r['sites']
    s0 = c[0]
    when = year_en(r['era'], r['y']) + (', ' + S.month_en(r['month']) if r['month'] else '')
    noun = S.NOUN[r['kind']]
    if r['kind'] == 'famine' and not re.search(r'饑|飢|乏食|艱食|餓|相食|殍|饉|歉|民流', r['sent']):
        noun = 'Failed harvests'
    if s0['kind'] == 'capital' and len(c) == 1:
        label = f"{noun} in {s0['en']}"
    elif s0['kind'] == 'realm':
        label = f"{noun} across the realm"
    else:
        label = f"{noun} in {S.names_en(c, 4)}"
    d = (f"Recorded in the New Tang History (新唐書), the treatise of the Five Elements (五行志), under "
         f"{SECTION[r['head']]}: {when}: {S.quote_of(r['sent'])}.")
    note = r['note']
    if note and note[0] == 'again':
        d += (f" It names no place: it follows the treatise's record for {S.names_en(c, 4)} ({note[1]}"
              f"{', ' + S.month_en(note[2]) if note[2] else ''}), and the map puts it there.")
    elif note and note[0] == 'river':
        d += (f" It names no place but the river{'s' if len(note[1]) > 1 else ''} {'、'.join(note[1])} of the city: "
              f"the map puts it at {s0['en'].replace('the capital, ', '')}.")
    elif note and note[0] == 'noplace':
        d += f" It names no place: the map puts it at {s0['en'].replace('the capital, ', '')}, the capital then."
    elif note and note[0] == 'realm':
        d += f" It tells of the whole realm: the map puts it at {s0['en'].replace('the capital, ', '')}, the capital then."
    elif s0['kind'] == 'region':
        d += f" It names a region, {s0['en']}: the map puts it at its middle."
    elif len(c) > 1:
        d += f" The map puts it at {s0['en']}."
    elif s0['kind'] == 'county' and ' county in ' in s0['en']:
        d += " The map puts it at the seat of its prefecture."
    if len(c) > 3:
        d += ' The places named here: ' + S.join_en([s['en'] for s in c]) + '.'
    if r['others']:
        d += (' It names ' + S.join_en([s['en'] for s in r['others'][:6]]) + (' and more' if len(r['others']) > 6 else '')
              + ' too.')
    if folded:
        times = len(folded)
        d += (' The treatise tells of it ' + ('once more' if times == 1 else f'{times} more times') + ' that year' +
              (' (' + ', '.join(sorted({S.month_en(f['month']) for f in folded if f['month']})) + ')'
               if any(f['month'] for f in folded) else '') + '.')
    return {'i': f"tp1v{r['y']}x{n}", 'l': label, 'y': r['y'], 't': 'epidemic' if r['kind'] == 'epidemic' else 'disaster',
            's': 1, 'src': link(r['vol']), 'srcn': f"New Tang History, treatise of the Five Elements (vol. {int(r['vol'])})",
            'ds': 'public domain', 'd': d, 'lo': round(s0['lon'], 3), 'la': round(s0['lat'], 3), 'ap': 1,
            'mc': s0.get('cc') or 'CN'}


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else os.path.join(TOOLS, '..', 'data')
    out_path = args[args.index('--out') + 1] if '--out' in args else os.path.join(TOOLS, 'curated', 'added',
                                                                                 'xintangshu_wuxing.json')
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
    own = collections.defaultdict(list)
    for k, v in gaz.missed.most_common():
        why = k.split(':')[0]
        if why in ('prefecture with no seat', 'Song seat far from the circuit'):
            own[why].append(k.split(': ', 1)[1])
        else:
            log(f'missed: {v} × {k}')
    for why, names in own.items():
        log(f'the treatise of geography: {len(names)} × {why}: ' + ', '.join(names))
    for d in dropped:
        log('known:', *d)
    log(f'{len(recs)} records before folding; {len(events)} written; {len(dropped)} already in our events')
    log(' '.join(f'{k}:{v}' for k, v in by.most_common()))
    obj = {'source': ('the New Tang History (新唐書), the treatise of the Five Elements (五行志), the punctuated text of '
                      'Wikisource (public domain), ' + 'https://zh.wikisource.org/wiki/' +
                      urllib.parse.quote(BOOK.replace(' ', '_')) + ', as tools/xintangshu_wuxing.py reads it'),
           'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    log('wrote', out_path)


if __name__ == '__main__':
    main()
