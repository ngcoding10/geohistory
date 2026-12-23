#!/usr/bin/env python3
"""Famines, epidemics and other disasters of Japan, 697 to 887, from the National Histories (六國史).

Our events had about 270 for Japan between 690 and 900 besides foundings, births and deaths (the foundings are some
560 temples, shrines and provinces from Wikidata), and only 31 disasters and epidemics. The five later of the Six
National Histories, the annals the court of Japan kept from 697 to 887 in classical Chinese, tell year by year what
the provinces reported to the court: famines and the relief sent, epidemics and the medicine sent, droughts, locusts,
storms, floods, earthquakes. They are, in order:

  - Shoku Nihongi (續日本紀, 697-791, 40 volumes);
  - Nihon Kōki (日本後紀, 792-833; 10 of its 40 volumes survive, and Wikisource gives the others as they are put
    together again from later books, the Ruijū Kokushi and the Nihon Kiryaku);
  - Shoku Nihon Kōki (續日本後紀, 833-850);
  - Nihon Montoku Tennō Jitsuroku (日本文德天皇實錄, 850-858);
  - Nihon Sandai Jitsuroku (日本三代實錄, 858-887).

    python3 tools/rikkokushi.py [--data data] [--verbose] [--out FILE]

reads them from Chinese Wikisource (https://zh.wikisource.org/wiki/六國史, public domain; read as
/wiki/TITLE?action=raw, which robots.txt allows, and kept in tools/cache) and writes:

  - a record for each province of an entry that tells a disaster there (伊賀伊豆二國疫 → an epidemic in Iga and one
    in Izu), from the formulas of the entries: a list of provinces (or the capital, the Home Provinces, the
    Dazaifu, a circuit, the realm) and then the disaster, a report of the province (越中國言。旱), the relief sent
    first (賑給大倭。伊豆。若狹三國飢疫百姓), or a tax let off for a disaster (免大和國田租并地子。縁旱災也); a report
    that goes from province to province (武藏國去秋水。下野國大風。陸奧國洪水。…) gives a record for each;
  - one record a year for each kind of disaster the annals give without a place (felt or seen at the capital): a
    downpour only when it did damage;
  - some events translated by hand (HAND): accessions, the move to Heijō-kyō, the oracle of Usa, the first gold, the
    risings of the Emishi, the goryō-e of 863, the pirates of Silla at Hakata, the eruptions of Chōkai and Kaimon, the
    burning of the Daigokuden.

The years are those of the era names of the annals (天平七年 is 735), exact; where the text misses the heading of a
year, the order of the months gives it, and a volume without a heading goes on from the year the last one ended in.
The months are those of the lunar calendar, not converted. The same disaster told again in a province in the same
year is one record ("The annals tell of it once more that year"). A province is put at the site of its provincial
capital (kokufu), roughly, a circuit at its middle, and the capital, the Home Provinces and the realm at the capital
of the time (Fujiwara-kyō, Heijō-kyō, Kuni-kyō, Naniwa-kyō, Nagaoka-kyō, Heian-kyō); every record is marked
approximate. Left out: omens and auspicious signs, eclipses, the movements of stars, fires (but the Daigokuden's),
the disasters told in edicts, speeches and prayers, and those told only as something past (免備中國去年租). An event that
our events of the year or the year before or after already tell at the same place is left out (--data DIR; --verbose
prints what is left out and why).

Writes tools/curated/added/rikkokushi.json ('tp1j…'), or the file given with --out.
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fetch  # noqa: E402
from samguk_sagi import page_url  # noqa: E402

BOOKS = [('續日本紀', 'Shoku Nihongi'), ('日本後紀', 'Nihon Kōki'), ('續日本後紀', 'Shoku Nihon Kōki'),
         ('日本文德天皇實錄', 'Montoku Jitsuroku'), ('日本三代實錄', 'Sandai Jitsuroku')]

# era names: the year AD of their first year, and their names in English
ERAS = {'大寶': 701, '慶雲': 704, '和銅': 708, '靈龜': 715, '養老': 717, '神龜': 724, '天平感寶': 749, '天平勝寶': 749,
        '天平寶字': 757, '天平神護': 765, '神護景雲': 767, '天平': 729, '寶龜': 770, '天應': 781, '延曆': 782, '大同': 806,
        '弘仁': 810, '天長': 824, '承和': 834, '嘉祥': 848, '仁壽': 851, '齊衡': 854, '天安': 857, '貞觀': 859,
        '元慶': 877, '仁和': 885, '寬平': 889}
ERA_EN = {'大寶': 'Taihō', '慶雲': 'Keiun', '和銅': 'Wadō', '靈龜': 'Reiki', '養老': 'Yōrō', '神龜': 'Jinki',
          '天平': 'Tenpyō', '天平感寶': 'Tenpyō-kanpō', '天平勝寶': 'Tenpyō-shōhō', '天平寶字': 'Tenpyō-hōji',
          '天平神護': 'Tenpyō-jingo', '神護景雲': 'Jingo-keiun', '寶龜': 'Hōki', '天應': "Ten'ō", '延曆': 'Enryaku',
          '大同': 'Daidō', '弘仁': 'Kōnin', '天長': 'Tenchō', '承和': 'Jōwa', '嘉祥': 'Kashō', '仁壽': 'Ninju',
          '齊衡': 'Saikō', '天安': "Ten'an", '貞觀': 'Jōgan', '元慶': 'Gangyō', '仁和': 'Ninna', '寬平': 'Kanpyō'}
ERA_ALIAS = {'感寶': '天平感寶', '勝寶': '天平勝寶', '寶字': '天平寶字'}
ERA_RE = '(?:' + '|'.join(sorted(list(ERAS) + list(ERA_ALIAS), key=len, reverse=True)) + ')'
NUMC = '元一二三四五六七八九十廿卅'
MONTHS = {'正': 1, '十二': 12, '十一': 11, '十': 10}

# variants of the characters in the text, folded to one form
FOLD = str.maketrans({'宝': '寶', '寳': '寶', '霊': '靈', '亀': '龜', '暦': '曆', '寿': '壽', '斉': '齊', '観': '觀',
                      '内': '內', '総': '總', '蔵': '藏', '騨': '驒', '狭': '狹', '隠': '隱', '芸': '藝', '讃': '讚',
                      '予': '豫', '豊': '豐', '壱': '壹', '対': '對', '摂': '攝', '参': '參', '奥': '奧', '国': '國',
                      '夘': '卯', '摸': '模', '伎': '岐', '歳': '歲', '飮': '飲', '旹': '時', '徳': '德', '飢': '飢',
                      '饑': '飢', '刄': '刃', '嶋': '島', '嶌': '島', '関': '關',
                      '両': '兩', '歧': '岐', '頽': '頹', '圧': '壓', '剋': '剋'})

# The provinces (國): (Hepburn name, lon, lat), at the site of the provincial capital (kokufu), roughly.
PROVINCES = {
    '山背': ('Yamashiro', 135.76, 34.90), '山城': ('Yamashiro', 135.76, 34.90),
    '大和': ('Yamato', 135.79, 34.50), '大倭': ('Yamato', 135.79, 34.50), '大養德': ('Yamato', 135.79, 34.50),
    '河內': ('Kawachi', 135.63, 34.57), '和泉': ('Izumi', 135.45, 34.48), '攝津': ('Settsu', 135.50, 34.68),
    '伊賀': ('Iga', 136.13, 34.77), '伊勢': ('Ise', 136.50, 34.86), '志摩': ('Shima', 136.84, 34.33),
    '尾張': ('Owari', 136.80, 35.24), '參河': ('Mikawa', 137.33, 34.84), '三河': ('Mikawa', 137.33, 34.84),
    '遠江': ('Tōtōmi', 137.85, 34.72), '駿河': ('Suruga', 138.38, 34.97), '伊豆': ('Izu', 138.92, 35.12),
    '甲斐': ('Kai', 138.65, 35.63), '相模': ('Sagami', 139.35, 35.35), '武藏': ('Musashi', 139.48, 35.67),
    '安房': ('Awa (Bōsō)', 139.85, 35.00), '上總': ('Kazusa', 140.10, 35.50), '下總': ('Shimōsa', 139.92, 35.74),
    '常陸': ('Hitachi', 140.32, 36.19), '近江': ('Ōmi', 135.93, 34.98), '美濃': ('Mino', 136.55, 35.37),
    '飛驒': ('Hida', 137.25, 36.15), '信濃': ('Shinano', 138.10, 36.30), '諏方': ('Suwa', 138.11, 36.04),
    '上野': ('Kōzuke', 139.03, 36.38), '下野': ('Shimotsuke', 139.75, 36.40), '陸奧': ('Mutsu', 140.98, 38.31),
    '石城': ('Iwaki', 140.89, 37.05), '石背': ('Iwashiro', 140.36, 37.29), '出羽': ('Dewa', 139.85, 38.93),
    '若狹': ('Wakasa', 135.74, 35.47), '越前': ('Echizen', 136.17, 35.90), '加賀': ('Kaga', 136.45, 36.40),
    '能登': ('Noto', 136.96, 37.04), '越中': ('Etchū', 137.05, 36.76), '越後': ('Echigo', 138.25, 37.12),
    '佐渡': ('Sado', 138.41, 38.00), '丹波': ('Tanba', 135.58, 35.02), '丹後': ('Tango', 135.17, 35.57),
    '但馬': ('Tajima', 134.82, 35.44), '因幡': ('Inaba', 134.27, 35.48), '伯耆': ('Hōki', 133.83, 35.44),
    '出雲': ('Izumo', 133.10, 35.44), '石見': ('Iwami', 132.10, 34.90), '岩見': ('Iwami', 132.10, 34.90),
    '隱岐': ('Oki', 133.32, 36.20),
    '播磨': ('Harima', 134.69, 34.83), '美作': ('Mimasaka', 134.00, 35.07), '備前': ('Bizen', 133.95, 34.68),
    '備中': ('Bitchū', 133.72, 34.68), '備後': ('Bingo', 133.24, 34.56), '安藝': ('Aki', 132.55, 34.40),
    '周防': ('Suō', 131.57, 34.06), '長門': ('Nagato', 130.98, 34.03), '紀伊': ('Kii', 135.20, 34.23),
    '淡路': ('Awaji', 134.79, 34.33), '阿波': ('Awa', 134.50, 34.07), '讚岐': ('Sanuki', 133.93, 34.30),
    '伊豫': ('Iyo', 132.98, 34.07), '土左': ('Tosa', 133.65, 33.60), '土佐': ('Tosa', 133.65, 33.60),
    '筑前': ('Chikuzen', 130.52, 33.52), '筑後': ('Chikugo', 130.53, 33.32), '豐前': ('Buzen', 131.00, 33.71),
    '豐後': ('Bungo', 131.60, 33.23), '肥前': ('Hizen', 130.25, 33.28), '肥後': ('Higo', 130.73, 32.80),
    '日向': ('Hyūga', 131.40, 32.10), '大隅': ('Ōsumi', 130.76, 31.75), '薩摩': ('Satsuma', 130.30, 31.83),
    '薩麻': ('Satsuma', 130.30, 31.83), '壹岐': ('Iki', 129.73, 33.78), '對馬': ('Tsushima', 129.30, 34.20),
    '多褹': ('Tane', 130.98, 30.73), '多島': ('Tane', 130.98, 30.73),
}
# other subjects: (English, lon, lat or None for the capital of the time)
REGIONS = {
    '左右京': ('the capital', None), '左右兩京': ('the capital', None), '京師': ('the capital', None),
    '左京': ('the capital', None), '右京': ('the capital', None), '京中': ('the capital', None),
    '京邑': ('the capital', None), '東西京': ('the capital', None), '東西兩京': ('the capital', None),
    '京畿': ('the capital and the Home Provinces', None), '京畿內': ('the capital and the Home Provinces', None),
    '畿內': ('the Home Provinces (Kinai)', None), '畿內五國': ('the Home Provinces (Kinai)', None),
    '天下諸國': ('many provinces', None), '天下': ('many provinces', None), '諸國': ('many provinces', None),
    '六道諸國': ('many provinces', None), '七道諸國': ('many provinces', None), '京畿七道': ('many provinces', None),
    '四畿內': ('the Home Provinces (Kinai)', None), '畿外': ('many provinces', None),
    '大宰府': ('the Dazaifu (Kyushu)', (130.52, 33.52)), '大宰管內': ('the Dazaifu (Kyushu)', (130.52, 33.52)),
    '大宰所管': ('the Dazaifu (Kyushu)', (130.52, 33.52)), '太宰府': ('the Dazaifu (Kyushu)', (130.52, 33.52)),
    '太宰管內': ('the Dazaifu (Kyushu)', (130.52, 33.52)), '府管內': ('the Dazaifu (Kyushu)', (130.52, 33.52)),
    '東海道': ('the Tōkaidō provinces', (138.20, 35.10)), '東山道': ('the Tōsandō provinces', (138.60, 36.50)),
    '北陸道': ('the Hokurikudō provinces', (137.30, 36.80)), '山陰道': ('the San\'indō provinces', (133.50, 35.40)),
    '山陽道': ('the San\'yōdō provinces', (133.20, 34.55)), '南海道': ('the Nankaidō provinces', (134.10, 33.90)),
    '西海道': ('the Saikaidō provinces (Kyushu)', (130.60, 32.90)),
    '東海': ('the Tōkaidō provinces', (138.20, 35.10)), '東山': ('the Tōsandō provinces', (138.60, 36.50)),
    '北陸': ('the Hokurikudō provinces', (137.30, 36.80)), '山陰': ('the San\'indō provinces', (133.50, 35.40)),
    '山陽': ('the San\'yōdō provinces', (133.20, 34.55)), '南海': ('the Nankaidō provinces', (134.10, 33.90)),
    '西海': ('the Saikaidō provinces (Kyushu)', (130.60, 32.90)), '坂東': ('the Bandō provinces', (139.60, 36.00)),
    '芳野監': ('Yoshino', (135.86, 34.37)), '關東': ('the Kantō provinces', (139.60, 36.00)),
}
PROV_RE = '(?:' + '|'.join(sorted(PROVINCES, key=len, reverse=True)) + ')'
REGION_RE = '(?:' + '|'.join(sorted(REGIONS, key=len, reverse=True)) + ')'
NAME_RE = '(?:' + PROV_RE + '|' + REGION_RE + ')'
SUBJ_RE = (r'(?P<subj>' + NAME_RE + r'(?:國|島|道)?(?:[。、・及并幷]?' + NAME_RE + r'(?:國|島|道)?)*)'
           r'(?:等)?(?:[一二三四五六七八九十廿兩]+箇?)?(?:國|島|諸國|道諸國|道|管內諸國|所部諸國)?(?:等)?(?:國)?[。、，]?')

# disasters: (expression, type, noun, label alone)
NATURE = [
    (r'飢饉|飢荒|飢乏|飢', 'disaster', 'famine', 'Famine'),
    (r'疫瘡|疱瘡|皰瘡|豌豆瘡', 'epidemic', 'smallpox', 'Smallpox'),
    (r'疫癘|疫病|疾疫|疫', 'epidemic', 'epidemic', 'Epidemic'),
    (r'亢旱|炎旱|旱', 'disaster', 'drought', 'Drought'),
    (r'蝗|螟', 'disaster', 'locusts', 'Locusts'),
    (r'大地震|地大震|地震|地動', 'disaster', 'earthquake', 'Earthquake'),
    (r'大水|洪水|水害|水潦|水漲|河水泛溢|河水溢|河溢|水溢', 'disaster', 'floods', 'Floods'),
    (r'暴雨|驟雨', 'disaster', 'heavy rain', 'Heavy rain'),
    (r'霖雨|淫雨', 'disaster', 'long rains', 'Long rains'),
    (r'大風|暴風|颶風|飄風', 'disaster', 'a storm', 'A storm'),
    (r'潮漲|海水漲|海溢|高潮', 'disaster', 'a storm surge', 'A storm surge'),
    (r'山崩|地裂|地陷', 'disaster', 'landslides', 'Landslides'),
    (r'五穀不登|五穀不稔|不登|不稔|不熟|損稼|傷稼', 'disaster', 'crop failure', 'Crop failure'),
    (r'(?:大)?雹', 'disaster', 'hail', 'Hail'),
    (r'隕霜|殞霜|霜(?:害|損|殺)', 'disaster', 'frost', 'Frost'),
]
NATURE_RE = '|'.join('(?:' + rx + ')' for rx, _, _, _ in NATURE)

# the capitals: (from year, English, lon, lat)
CAPITALS = [(694, 'Fujiwara-kyō', 135.81, 34.50), (710, 'Heijō-kyō (Nara)', 135.80, 34.69),
            (740, 'Kuni-kyō', 135.86, 34.76), (744, 'Naniwa-kyō', 135.52, 34.68),
            (745, 'Heijō-kyō (Nara)', 135.80, 34.69), (784, 'Nagaoka-kyō', 135.70, 34.93),
            (794, 'Heian-kyō (Kyoto)', 135.76, 35.01)]


def capital_at(y):
    return [c for c in CAPITALS if c[0] <= y][-1][1:]


def jnum(s):
    """天平廿一 → 21; 卌五 → 45; 元 → 1."""
    if s == '元':
        return 1
    s = s.replace('元', '').replace('廿', '二十').replace('卅', '三十').replace('卌', '四十')
    total, cur = 0, 0
    for ch in s:
        if ch == '十':
            total += (cur or 1) * 10
            cur = 0
        else:
            cur = '一二三四五六七八九'.index(ch) + 1
    return total + cur


def get(title):
    b = fetch(page_url(title) + '?action=raw', cache_key='japan|' + title, ext='.txt', min_gap=12.0)
    return b.decode('utf-8') if isinstance(b, bytes) else b


def volumes(book):
    return re.findall(r'\[\[(' + re.escape(book) + r'/[^|\]]+)', get(book))


def norm(s):
    s = s.translate(FOLD)
    s = re.sub(r'〈[^〈〉]*〉|《[^《》]*》', '', s)        # glosses, readings and notes
    s = re.sub(r'（『[^（）\n]{0,60}?）', '\n', s)      # the Nihon Kōki: where the restored text is taken from
    s = re.sub(r'（[〇一二三四五六七八九]{3,4}）', '', s)  # the year AD of a heading
    s = re.sub(r'（[^（）\n]{0,24}(?:紀略|國史|略記|鈔|抄)[^（）\n]{0,12}）', '\n', s)   # （日本紀略・類聚國史）
    s = s.replace('［', '').replace('］', '')
    s = re.sub(r'\{\{(?:\*|PUA)\|[^{}]*\}\}', '', s)      # the Montoku Jitsuroku: notes and readings
    s = s.replace("'''", '')                          # and its dates in bold
    s = re.sub(r'(?<=[^\x00-\x7f])-(?=[^\x00-\x7f])', '', s)  # 右大臣-正二位臣-藤原朝臣-基經
    s = re.sub(r'[ \t]+', '', s)
    s = s.replace('』', '」')                       # the Nihon Kōki ends its items so
    s = s.replace('■', '').replace('▼', '」').replace('◇', '').replace('　', '')
    return s


GZ = '[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]'     # a day or year of the sixty
YEAR_RE = re.compile(r'^(?:' + GZ + r')?(' + ERA_RE + r')?([' + NUMC + r']+)[年歲](?:歲在)?(?:' + GZ + r')?，?'
                     r'(?=(?:春|夏|秋|冬)?(?:閏)?(?:正|[一二三四五六七八九十]+)月|是歲|是年)')
MONTH_RE = re.compile(r'^(?:是歲。|是年。)?(?:春|夏|秋|冬)?(閏)?(正|十二|十一|十|[一二三四五六七八九])月')


def era_of(name):
    return ERA_ALIAS.get(name, name)


def paragraphs(book, log):
    """(volume title, era, year AD, year of the era, month, paragraph) of a book, in order."""
    state = None
    for t in volumes(book):
        raw = get(t)
        folded = raw.translate(FOLD)
        heads = [h.group(0) for h in [re.search(r'section\s*=[^\n]*', folded)] if h]   # the heading,
        heads.append(folded.lstrip().split('\n', 1)[0])         # or the first line (續日本後紀卷第五」〈起承和三年…),
        heads += [h.group(0) for h in [re.search(r'^[ 　]*起[^\n]*', folded, re.M)] if h]   # or 起嘉祥三年三月，盡六月
        m = None
        for head in heads:
            m = re.search(r'(?:起|自|〈)(' + ERA_RE + r')?([' + NUMC + r']+|丁酉)年', head)
            if m:
                break
        txt = norm(raw)
        if m and m.group(2) == '丁酉':
            era, base, y = None, 697, 697
        elif m and m.group(1):
            era = era_of(m.group(1))
            base = ERAS[era]
            y = base + jnum(m.group(2)) - 1
        elif state:                                    # the year the last volume ended in
            era, base, y = state
            log.append(f'{t}: no first year in the heading; going on from {y}')
        else:                                          # the first year the text names (日本三代實録卷第一)
            era, base, y = None, None, None
        month, last = None, 0
        for para in txt.split('\n'):
            p = para.strip()
            if not p or p.startswith(('{{', '|', '}}', '==', '[[', '*', '<', ':')) or \
                    re.match(r'^[一二三四五六七八九十]+、', p):           # 一、諸國飢饉與遣使賑給
                continue
            ym = YEAR_RE.match(p)
            if y is None and not (ym and ym.group(1)):
                continue
            if ym:
                if ym.group(1):
                    era = era_of(ym.group(1))
                    base = ERAS[era]
                y2 = base + jnum(ym.group(2)) - 1
                if y is not None and y2 < y - 1 and not ym.group(1):             # 續日本後紀卷第十七: 四年 for 十四年 (but 續日本紀
                                                               # 卷第十一 is right to say 三年 where the heading says 四年)
                    log.append(f'{t}: the text says {ym.group(2)}年 of the year {y}; keeping {y}')
                    y2 = y
                if y is not None and not y <= y2 <= y + 1:
                    log.append(f'{t}: the year goes from {y} to {y2} ({p[:20]})')
                y, last = y2, 0
                p = p[ym.end():]
            mm = MONTH_RE.match(p)
            if mm:
                mn = MONTHS.get(mm.group(2)) or '一二三四五六七八九'.index(mm.group(2)) + 1
                if mn < last and not ym:
                    log.append(f'{t}: no heading for the year {y + 1}, which the months show ({p[:20]})')
                    y += 1
                last = mn
                month = (mm.group(1) or '') + mm.group(2)
            yield t, era, y, base, month, p
            state = (era, base, y)
            for cm in re.finditer(r'改(?:[^」]{0,14}?)[爲曰](' + ERA_RE + r')元年|改元(?:爲|曰)?(' + ERA_RE + r')', p):
                e2 = era_of(cm.group(1) or cm.group(2))
                if ERAS[e2] == y:
                    era, base = e2, ERAS[e2]


DAY_RE = (r'^(?:是歲。|是年。)?(?:春|夏|秋|冬)?(?:閏)?(?:(?:正|十二|十一|十|[一二三四五六七八九])月，?)?'
          r'(?:(?:(?:[一二三四五六七八九十廿卅]+日)?[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]'
          r'(?:[一二三四五六七八九十廿卅]+日)?(?:朔|晦)?|[一二三四五六七八九十廿卅]+日)[，。]?)*')


def items(p):
    """The items of the paragraph of a day or days (the text separates them with 」), without their dates
    (七日甲子。 辛卯四日。 十五日。)."""
    for it in p.split('」'):
        it = re.sub(DAY_RE, '', it.strip())
        while True:
            it2 = re.sub(r'^(?:是歲|是年|是月|是日|此日|先是|是夏|是秋|是春|是冬|今年|頃者|比來|于時|春|夏|秋|冬|秋冬|春夏)[。，]?',
                         '', it)
            if it2 == it:
                break
            it = it2
        if it:
            yield it


def subjects(subj):
    """The names of a subject: 伊賀伊豆 → [伊賀, 伊豆]; 播磨。備前。備中 → three."""
    return re.findall(NAME_RE, subj)


def disasters(s):
    """The disasters of the words after a subject: [(type, noun, alone)], in the order of NATURE."""
    out = []
    for rx, typ, noun, alone in NATURE:
        if re.search(rx, s) and not (noun == 'epidemic' and any(o[1] == 'smallpox' for o in out)):
            out.append((typ, noun, alone))
    return out


EDICT_RE = r'詔|勅|曰|奏|宣|表|請|若|如聞|恐|祈|禱|祷|奉幣|讀經|轉讀|祭'


def read_item(it):
    """(names, disasters, the words read) of an item that tells a disaster, or None."""
    m = re.match(r'^(?:遣使(?:者)?，?)?(?:賑給|賑恤|賑貸|振給|振恤|賜銭|賜穀|賜米|給)' + SUBJ_RE +
                 r'(?:遭|患|遇|被)?(?P<what>(?:飢疫|疫飢|飢|疫|洪水|水害|水潦|旱))', it)       # relief first
    if m:
        return subjects(m.group('subj')), disasters(m.group('what')), m.group(0)
    m = re.match(r'^(?:遣使)?(?:免|復|賑給|賑恤|賑贍|賑貸)' + SUBJ_RE + r'(?P<rest>[^。」]{0,24}?)。'
                 r'(?:縁|以|爲|救)?(?P<what>[^。」]{0,12}?)(?:也|。|$)', it)
    if m and m.group('subj') and not re.search(r'去年|前年|往年|去歲', m.group('rest')):
        found = disasters(m.group('what'))
        if found:
            return subjects(m.group('subj')), found, m.group(0)
    m = re.match(r'^(?:遣使)?奉(?:黒毛馬|黒馬|白馬|赤毛馬)(?:及幣)?於?丹生川上[^。」]*。(?:[^。」]*。)?(?P<what>旱|霖雨)也', it)
    if m:                                       # a horse for the rain god of the Niu: drought (black) or rains (white)
        return ['京畿'], disasters(m.group('what')), m.group(0)
    m = re.match(r'^' + SUBJ_RE + r'(?:國司|司)?(?:(?:言|奏言|言上|上言)(?:[：:]「|。)?)?'
                 r'(?:所部[^。」]{0,6}|管內諸國|管內|廓中|部內|境內)?'
                 r'(?:[^。」]{1,8}?郡)?(?:去年|今年|頃者|比來|頻年|頻歲|頻|比年|連年|並|俱|遭|去[^。」]{1,8}?(?:月|日|春|夏|秋|冬)|今月[^。」]{0,4}?日|今月|'
                 r'自[^。]{1,8}至[^。]{1,8})?[。，、]?'
                 r'(?P<what>[^」]{0,16})', it)
    if m and m.group('subj'):
        what = m.group('what')
        head = re.match(r'^(?:民|百姓|人民|穀|稼|苗|五穀|年穀|雷雨|大雨|風雨|雨|頻年|連年|比年|頻|大|多患|多|患|災|有|年)?(?:' +
                        NATURE_RE + ')',
                        what)
        if not head:
            if re.search(r'言(?:上)?(?:。|[：:]「)$', m.group(0)[:len(m.group(0)) - len(what)]) and \
                    all(n in REGIONS for n in subjects(m.group('subj'))):
                return read_item(what + it[m.end():])          # 大宰府言。豐後。日向。大隅等國飢
            return None
        found = disasters(what)
        return subjects(m.group('subj')), found, m.group(0)
    m = re.match(r'^(?:(?:亦|又|夜裏|夜|是夜|此夜|通夜|始|有|天(?=隕)|大(?=旱|疫|飢)|雷電|迅雷|雷雨|雷|大雨|雨降|雨|晝夜|'
                 r'[子丑寅卯辰巳午未申酉戌亥][一二三四]?(?:時|剋|刻)|天寒|甚雨)[、，。]?)*(?P<what>(?:' + NATURE_RE +
                 r')[^。」]{0,6})', it)                                           # no place: the capital
    if m and not re.search(EDICT_RE, it[:12]):
        return ['京師'], disasters(m.group('what')), m.group(0)
    return None


DAMAGE_RE = r'壞|損|倒|仆|漂|溺|流|頹|崩|決|死|溢|害'


def readings(it):
    """The disasters an item tells: [read_item(…)] of the item, and of each later sentence of it that begins with the
    name of a province (武藏國去秋水□。下野國大風。陸奧國洪水。…), unless the item is an edict."""
    out = []
    got = read_item(it)
    if got:
        out.append(got)
    if re.match(r'^(?:詔|勅|敕|制)', it):
        return out
    parts = it.split('。')
    for k in range(1, len(parts)):
        sent = '。'.join(parts[k:])
        if not re.match(NAME_RE, sent):
            continue
        g = read_item(sent)
        if g and g[0] and g[1] and not any(set(g[0]) <= set(o[0]) and {f[1] for f in g[1]} <= {f[1] for f in o[1]}
                                           for o in out):
            out.append(g)
    return out


def label_of(found, where):
    if len(found) == 1:
        return found[0][2] + ' in ' + where
    nouns = [f[1] for f in found]
    phrase = ', '.join(nouns[:-1]) + ' and ' + nouns[-1]
    return phrase[:1].upper() + phrase[1:] + ' in ' + where


# Events the rules do not read, translated by hand: (book, year, words of the entry, type, importance, place (a name
# of PROVINCES or REGIONS, or (English, lon, lat)), a regular expression of the labels of our events that already tell
# it, label).
HAND = [
    ('續日本紀', 707, '天皇即位於大極殿', 'ruler', 2, '京師', r'Genmei',
     'Genmei becomes empress of Japan, after the death of her son Monmu'),
    ('續日本紀', 710, '始遷都于平城', 'politics', 2, '京師', r'Heij[ōo]|capital.*Nara|Nara.*capital',
     'The court moves the capital from Fujiwara-kyō to Heijō-kyō (Nara)'),
    ('續日本紀', 715, '受禪。即位于大極殿', 'ruler', 2, '京師', r'Gensh[ōo]',
     'Genshō becomes empress of Japan when her mother Genmei gives up the throne'),
    ('續日本紀', 720, '修日本紀。至是功成奏上', 'culture', 2, '京師', r'Nihon Shoki|Nihongi',
     'Prince Toneri presents the Nihon Shoki (Chronicles of Japan), in thirty volumes and a genealogy, to the court'),
    ('續日本紀', 743, '爲奉造盧舍那佛像。始開寺地', 'religion', 2, ('Shigaraki', 136.08, 34.88),
     r'Great Buddha|Vairocana|Daibutsu',
     'Emperor Shōmu begins a temple at Shigaraki for a great bronze Buddha (Vairocana), and the monk Gyōki raises '
     'support for it among the people'),
    ('續日本紀', 749, '陸奧國始貢黄金', 'economy', 2, ('Mutsu (Wakuya)', 141.13, 38.54), r'gold',
     'Mutsu province sends the court the first gold found in Japan, for the great Buddha of Tōdai-ji'),
    ('續日本紀', 749, '皇太子受禪即位於大極殿', 'ruler', 2, '京師', r'K[ōo]ken',
     'Kōken becomes empress of Japan when her father Shōmu gives up the throne'),
    ('續日本紀', 769, '令道鏡即皇位', 'politics', 2, '京師', r'D[ōo]ky[ōo]|Kiyomaro',
     'Wake no Kiyomaro brings back from Usa the oracle of Hachiman that a subject may not take the throne, against '
     'the monk Dōkyō, who is said to have sought it'),
    ('續日本紀', 774, '侵桃生城。敗其西郭', 'war', 2, ('Momonoo Castle (Ishinomaki)', 141.25, 38.47),
     r'Momonoo|Thirty-Eight|38 Years',
     'The Emishi of the coast rise, cut the roads and take the western enclosure of Momonoo Castle: the beginning of '
     'the Thirty-Eight Years\' War'),
    ('續日本紀', 780, '伊治公呰麻呂反', 'revolt', 2, ('Iji Castle (Kurihara)', 141.03, 38.74), r'Azamaro|Koreharu',
     'Iji no Azamaro, an Emishi district chief, rebels, kills the inspector Ki no Hirozumi at Iji Castle and sacks '
     'Taga Castle'),
    ('續日本紀', 785, '藤原朝臣種繼被賊射薨', 'violence', 2, '京師',
     r'Tanetsugu.*(?:kill|assassin|shot|murder)|(?:kill|assassin|shot|murder).*Tanetsugu',
     'Fujiwara no Tanetsugu, who is building the new capital at Nagaoka, is shot dead by assassins'),
    ('日本三代實錄', 863, '於神泉苑修御靈會', 'religion', 2, '京師', r'(?i)gory[ōo]-?e\b|shinsen',
     'The court holds a goryō-e in the Shinsen\'en garden of Heian-kyō, rites to calm the angry spirits of six people '
     'who had died in disgrace'),
    ('日本三代實錄', 869, '新羅海賊。乘二艘。來博多津', 'violence', 2, ('Hakata', 130.40, 33.60),
     r'Silla.{0,40}(?:pirat|raid)|Hakata',
     'Pirates from Silla in two ships raid Hakata Bay and carry off the silk and floss sent as tax from Buzen '
     'province'),
    ('日本三代實錄', 871, '去四月八日山上有火', 'disaster', 2, ('Mount Chōkai', 140.05, 39.10), r'Ch[ōo]kai',
     'Mount Chōkai in Dewa erupts: fire on the summit, a roar like thunder, and mudflows down its rivers that kill '
     'the fish'),
    ('日本三代實錄', 874, '開聞神山頂。有火自燒', 'disaster', 2, ('Mount Kaimon', 130.53, 31.18), r'Kaimon',
     'Mount Kaimon in Satsuma erupts: fire on the summit, smoke fills the sky and sand falls like rain'),
    ('日本三代實錄', 876, '大極殿。延燒小安殿', 'disaster', 2, '京師', r'Daigokuden|Great Hall of State',
     'Fire destroys the Daigokuden, the great hall of state of the palace in Heian-kyō, with its two towers and more '
     'than a hundred bays of galleries'),
    ('日本三代實錄', 885, '開聞明神', 'disaster', 2, ('Mount Kaimon', 130.53, 31.18), r'Kaimon',
     'Mount Kaimon in Satsuma erupts again: sand and stones fall like rain and bury the fields, a foot deep in places'),
]


def month_en(month):
    if not month:
        return ''
    leap = month.startswith('閏')
    m = month.lstrip('閏')
    n = MONTHS.get(m) or '一二三四五六七八九'.index(m) + 1
    words = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth', 'eleventh',
             'twelfth'][n - 1]
    return f'the {"intercalary " if leap else ""}{words} month'


def year_en(era, base, y):
    n = y - base + 1
    if not era:
        return f'the year {n} of Emperor Monmu ({y})'
    return f'the year {n} of {ERA_EN[era]} ({y})'


def where_of(name, y):
    """(English, lon, lat, at the capital for want of a place) of a subject."""
    if name in PROVINCES:
        en, lon, lat = PROVINCES[name]
        if en.endswith(')'):                       # Awa (Bōsō) → Awa province (Bōsō)
            base, _, rest = en.partition(' (')
            return f'{base} province ({rest}', lon, lat, False
        return f'{en} province', lon, lat, False
    en, at = REGIONS[name]
    if at:
        return en, at[0], at[1], False
    cap = capital_at(y)
    if en == 'the capital':
        return f'the capital, {cap[0]}', cap[1], cap[2], False
    return en, cap[1], cap[2], True


def loc_of(where):
    """The place name of a record: Sagami (of Sagami province), Heijō-kyō (Nara) (of the capital), Dazaifu."""
    where = re.sub(r'^the capital, ', '', where)
    where = re.sub(r' province(?= \(|$)', '', where)
    return re.sub(r'^the ', '', where).replace(' (Kyushu)', '')


def join_en(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]


def load_known(data, every=False):
    """Our disasters and epidemics of 690-900 in Japan (every kind of event with every): [(year, label, lon, lat)]."""
    out = []
    for f in sorted(os.listdir(os.path.join(data, 'events'))):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []):
            y, lo, la = e.get('y'), e.get('lo'), e.get('la')
            if y is None or lo is None or la is None or not 688 <= y <= 902:
                continue
            if re.match(r'tp1j\d+x\d+$', str(e.get('i', ''))):      # ours, from an earlier run
                continue
            if (e.get('mc') == 'JP' or 'Japan' in e.get('l', '')) and (every or e.get('t') in ('disaster', 'epidemic')):
                out.append((y, e.get('l', ''), lo, la))
    return out


WORDS = {'earthquake': r'earthquake|quake', 'epidemic': r'epidemic|smallpox|disease|plague|measles',
         'famine': r'famine|starv', 'drought': r'drought', 'floods': r'flood|rain', 'a storm': r'storm|typhoon|wind',
         'locusts': r'locust', 'landslides': r'landslide', 'a storm surge': r'surge|tsunami',
         'smallpox': r'smallpox|pox|epidemic', 'long rains': r'rain|flood', 'hail': r'hail', 'frost': r'frost',
         'crop failure': r'crop|harvest|famine', 'heavy rain': r'rain|flood'}


def known_as(r, known):
    """The label of an event of ours that tells this record's disaster, or None: an earthquake of the same year within
    150 km; another disaster of the same kind, the same year or the next or last, that names the province (or
    Kyushu, for the Dazaifu), or any such disaster of Japan when this one is told of many provinces."""
    name = re.sub(r' province.*| provinces.*|^the |, .*', '', r['where'])
    for y, label, lo, la in known:
        if abs(y - r['y']) > (0 if r['nouns'][0] == 'earthquake' else 1):
            continue
        if not any(re.search(WORDS.get(n, n), label, re.I) for n in r['nouns']):
            continue
        if r['nouns'][0] == 'earthquake':
            if y == r['y'] and ((lo - r['lon']) * 0.82) ** 2 + (la - r['lat']) ** 2 < 1.35 ** 2:
                return label
        elif re.search(r'\b' + re.escape(name) + r'\b', label) or ('Kyushu' in r['where'] and 'Kyushu' in label) or \
                r['wide']:                    # all the known events are of Japan
            return label
    return None


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else os.path.join(os.path.dirname(TOOLS_DIR), 'data')
    out_path = args[args.index('--out') + 1] if '--out' in args else os.path.join(TOOLS_DIR, 'curated', 'added',
                                                                                    'rikkokushi.json')
    verbose = '--verbose' in args
    log, recs = [], []
    for book, book_en in BOOKS:
        for t, era, y, base, month, p in paragraphs(book, log):
            for it in items(p):
                for names, found, words in readings(it):
                    if not found or not names:
                        continue
                    if [f[1] for f in found] == ['heavy rain'] and not re.search(DAMAGE_RE, it):
                        continue                       # 雷電暴雨: a thunderstorm, no more
                    seen = []
                    for nm in names:
                        w = where_of(nm, y)
                        if w[0] not in [s[0] for s in seen]:
                            seen.append(w)
                    for w in seen:
                        recs.append(dict(y=y, era=era, base=base, month=month, book=book, book_en=book_en, vol=t,
                                         where=w[0], lon=w[1], lat=w[2], at_capital=w[3], found=found,
                                         nouns=[f[1] for f in found], item=it,
                                         others=[s[0] for s in seen if s is not w], wide=w[0] == 'many provinces'))
    if verbose:
        for line in log:
            print(line, file=sys.stderr)

    # the events translated by hand
    hand_recs = []
    want = {(h[0], h[1]): [] for h in HAND}
    for h in HAND:
        want[(h[0], h[1])].append(h)
    found_hand = set()
    for book, book_en in BOOKS:
        if not any(k[0] == book for k in want):
            continue
        for t, era, y, base, month, p in paragraphs(book, []):
            for h in want.get((book, y), []):
                if h[2] in p and h not in found_hand:
                    found_hand.add(h)
                    it = next((x for x in items(p) if h[2] in x), p)
                    at = h[5]
                    if isinstance(at, tuple):
                        where, lon, lat = at
                    else:
                        where, lon, lat, _ = where_of(at, y)
                    hand_recs.append(dict(y=y, era=era, base=base, month=month, book=book, book_en=book_en, vol=t,
                                          where=where, lon=lon, lat=lat, at_capital=False, found=[], nouns=[],
                                          item=it, others=[], wide=False, again=0, hand=h))
    for h in HAND:
        if h not in found_hand:
            raise SystemExit(f'HAND: {h[0]} {h[1]} does not have {h[2]}')

    # one record for the same disaster told again of a place in a year
    groups, order = {}, []
    for r in recs:
        key = (r['y'], r['where'], tuple(r['nouns']))
        if key in groups:
            groups[key]['again'] += 1
            continue
        r['again'] = 0
        groups[key] = r
        order.append(r)

    known = load_known(data)
    known_all = load_known(data, every=True)
    for r in hand_recs:
        hit = next((lab for y, lab, lo, la in known_all if abs(y - r['y']) <= 1 and re.search(r['hand'][6], lab)), None)
        if hit:
            if verbose:
                print(f'known: {r["y"]} {r["hand"][7]}  <=  {hit}', file=sys.stderr)
            continue
        order.append(r)
    final, dropped = [], 0
    for r in order:
        match = known_as(r, known) if not r.get('hand') else None
        if match:
            dropped += 1
            if verbose:
                print(f'known: {r["y"]} {label_of(r["found"], r["where"])}  <=  {match}', file=sys.stderr)
            continue
        final.append(r)
    print(f'{len(recs)} records of {len(order)} after folding; {dropped} already in our events', file=sys.stderr)

    events = []
    final.sort(key=lambda r: (r['y'], r['book'], r['where']))
    for n, r in enumerate(final, 1):
        label = r['hand'][7] if r.get('hand') else label_of(r['found'], r['where'])
        if r['where'] == 'many provinces':
            label = label.replace(' in many provinces', ' in many provinces of Japan')
        when = month_en(r['month'])
        quote = r['item'].replace('「', '').replace('」', '')
        d = (f'Recorded in the {r["book_en"]} ({r["book"]}), {year_en(r["era"], r["base"], r["y"])}'
             f'{", " + when if when else ""}: 「{quote[:200]}{"…" if len(quote) > 200 else ""}」.')
        if r['others']:
            d += f' The entry names {join_en(r["others"])} too.'
        if r['again']:
            d += f' The annals tell of it {"once" if r["again"] == 1 else str(r["again"]) + " times"} more that year.'
        if r['at_capital']:
            d += ' The map puts it at the capital.'
        if r.get('hand'):
            typ = r['hand'][3]
        else:
            typ = 'epidemic' if {'epidemic', 'smallpox'} & set(r['nouns']) else 'disaster'
        vol_no = re.search(r'卷第(.+)$', r['vol'])
        srcn = f'{r["book_en"]}, volume {jnum(vol_no.group(1))}' if vol_no else r['book_en']
        events.append({'i': f'tp1j{r["y"]}x{n}', 'l': label, 'y': r['y'], 't': typ,
                       's': r['hand'][4] if r.get('hand') else 1, 'src': page_url(r['vol']),
                       'srcn': srcn, 'ds': 'public domain', 'd': d, 'lo': r['lon'], 'la': r['lat'],
                       'loc': loc_of(r['where']),
                       'ap': 1, 'mc': 'JP'})
    obj = {'source': ('the National Histories of Japan (六國史): Shoku Nihongi, Nihon Kōki, Shoku Nihon Kōki, Montoku '
                      'Jitsuroku and Sandai Jitsuroku, the text of Wikisource (public domain), ' + page_url('六國史') +
                      ', as tools/rikkokushi.py reads them'),
           'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    print(f'wrote {len(events)} events to {out_path}: ' +
          ', '.join(f'{k} {v}' for k, v in collections.Counter(e['t'] for e in events).most_common()), file=sys.stderr)


TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))

if __name__ == '__main__':
    main()
