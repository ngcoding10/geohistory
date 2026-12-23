#!/usr/bin/env python3
"""Disasters of 978 to 1785 in Vietnam from the Complete Annals of Đại Việt (大越史記全書): the basic annals (本紀,
968 to 1675; by Ngô Sĩ Liên, 1479, carried on by Phạm Công Trứ, 1665, and Lê Hy, 1697) and the continued annals
(續編, 1676 to 1789), in the text of Wikisource (public domain), which Wikisource marks as half proofread.

Dates.  A year of the annals opens with its sexagenary name (戊寅) and the era's year (戊寅太平九年), or, from the
twelfth volume, the year of the common era in brackets ([1460]).  A year is the next one after the year before with
that name; where the name would skip more than five years (a slip of the text, ten times: 1018, 1068, 1255, 1265,
1268, 1288, 1292, 1388, 1395, 1437), the era's year is taken, and a bracket that disagrees with the name (once:
丙辰 [1675], which is 1676) gives way to the nearest year with that name.  A sentence's month is the one it opens with
(春，正月，…), or the one of the sentence before it in its paragraph; a sentence that opens with a day (十一日，…)
keeps the month of the year's last; 是歲 (this year) clears it.

What it reads.  A sentence is a disaster when it tells floods, drought, famine, an epidemic, an earthquake, locusts,
a storm (but a typhoon, 颶) or rains with their harm, hail, a great fire or landslides (KIND, HARM).  Quoted speech
and memorials (「…」) are not read, nor a sentence about a fire set in war (縱火), or an order to guard against floods
or drought (以防水旱) (NOT).  The 443 sentences this gives were read one by one: SKIP leaves out, with the reason, the
47 that are not a disaster of their place and time (a war's storm or hunger, an omen, a law, a disaster told again, a
place we cannot find); FIX gives 24 the year, kinds, places or label their words alone do not (a typhoon told the
next year, a landslide and an earthquake of one sentence at different places, a relief of the famished as a famine).

Places.  The places a sentence names (PLACES: provinces and marches, prefectures, counties, mountains, rivers) are
put by hand at today's units of their old seats on Wikidata.  A sentence that names no place is put at the court:
Hoa Lư (968 to 1009); Thăng Long (Hanoi; 1010 to 1396, 1527 to 1532 and from 1593); Tây Đô, the citadel of the Hồ
(1397 to 1406); Đông Quan (Hanoi), the seat of the Ming (1407 to 1427); Đông Kinh (Hanoi, 1428 to 1526); and
Vạn Lại–Yên Trường in Thọ Xuân, the base of the Lê in Thanh Hóa (1546 to 1592).  In 1533 to 1545, when the Lê court
was in exile in Laos and the annals do not say where a disaster was, a sentence that names no place is left out.
The sentences of one year and kind make one record for each group of places within 100 km of its first (200 km for
an earthquake), which names the others; a sentence joins the year's record of a kind it tells (a drought with famine
and a famine of the same year are one).  A record is dropped when our events already tell a disaster of its kind in
its year within 150 km (300 km for an earthquake).

Output: tools/curated/added/toanthu_viet.json, ids tp1pv{year}x{n}.  Usage:
    python3 tools/toanthu_viet.py --data data [--out FILE]
"""
import collections
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fetch  # noqa: E402
import songshi_wuxing as S  # noqa: E402  (the kinds' nouns and English words, months, distances, clusters, quotes)

TOOLS = os.path.dirname(os.path.abspath(__file__))
BOOK = '大越史記全書'
IDS = 'tp1pv'
NUM = ['一', '二', '三', '四', '五', '六', '七', '八', '九', '十', '十一', '十二', '十三', '十四', '十五', '十六', '十七',
       '十八', '十九']
VOLS = [f'本紀卷之{n}' for n in NUM] + [f'續編卷之{n}' for n in NUM[:5]]
FIRST = 968                                      # the first year of the basic annals (戊辰, the Đinh's first)


def log(*a):
    print(*a, flush=True)


def page(v=''):
    t = BOOK + ('/' + v if v else '')
    url = 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(t) + '?action=raw'
    raw = fetch(url, cache_key='viet|' + t, ext='.txt', min_gap=12.0)
    return raw.decode('utf-8') if isinstance(raw, bytes) else raw


def link(v):
    return 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(BOOK + '/' + v)


def part_of(v):
    """('basic annals' or 'continued annals', the volume's number) of a volume's title."""
    return ('basic annals' if v.startswith('本紀') else 'continued annals'), NUM.index(v[4:]) + 1


# ---------------------------------------------------------------- years
STEMS, BRANCHES = '甲乙丙丁戊己庚辛壬癸', '子丑寅卯辰巳午未申酉戌亥'
GZ = f'[{STEMS}][{BRANCHES}]'
DIGITS = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}


def gz(y):
    return STEMS[(y - 4) % 10] + BRANCHES[(y - 4) % 12]


def cnum(s):
    if s == '元':
        return 1
    if s.startswith('十'):
        s = '一' + s
    if '十' in s:
        a, b = s.split('十')
        return DIGITS.get(a, 1) * 10 + (DIGITS[b] if b else 0)
    return DIGITS[s]


NOTE = re.compile(r'\{\{annotate\|[^{}]*\}\}|<sub>[^<]*</sub>|<small>[^<]*</small>|（[^（）]*）|\{\{\*\|[^{}]*\}\}')


def clean(line):
    """A line of the annals without its notes, markup and links."""
    line = NOTE.sub('', line)
    line = re.sub(r"'''|===+|\[\[[^\]|]*\|([^\]]*)\]\]|\[\[([^\]]*)\]\]", lambda m: m.group(1) or m.group(2) or '',
                  line)
    line = re.sub(r'-\{(?:-\{)?([^{}]*)\}-(?:\}-)?', r'\1', line)
    line = re.sub(r'<[^>]+>|\{\{[^{}]*\}\}', '', line)
    return line.replace('|', '').strip()


def years():
    """(volume, year, line) of every line of the annals, the year from the head of the year before it."""
    eras = sorted(set(re.findall(r'^\*\*\*([^{\s]+)\{\{\*\|凡', page(), re.M)), key=len, reverse=True)
    era_re = '|'.join(eras)
    head_ad = re.compile(r"^(?:'''|===)\s*(?P<gz>" + GZ + r")[，,]\s*(?P<rest>[^\[\n]*)\[(?P<ad>\d{3,4})(?:年)?\]")
    head = re.compile(r'^(?P<gz>' + GZ + r')(?:(?P<era>' + era_re + r')?(?P<n>元|[一二三四五六七八九十]+)年|'
                      r'(?=<sub>|\{\{annotate))')
    y, era, start = FIRST - 1, None, {}
    for v in VOLS:
        for line in page(v).split('\n'):
            if line.startswith((':', '{{', '|', '}}')):           # comments, lives, tables
                continue
            m = head_ad.match(line)
            if m:
                ny = int(m.group('ad'))
                if gz(ny) != m.group('gz'):
                    near = [c for c in range(ny - 3, ny + 4) if gz(c) == m.group('gz')]
                    log('the bracket disagrees with the name:', ny, '->', near, v, line[:30])
                    ny = near[0] if near else ny
                y = ny
                em = re.match(r'(' + era_re + r')?(元|[一二三四五六七八九十]+)年', m.group('rest'))
                if em and em.group(1):
                    era = em.group(1)
                    start[era] = y - cnum(em.group(2)) + 1
                yield v, y, line[m.end():]
                continue
            m = head.match(line)
            if m:
                n = cnum(m.group('n')) if m.group('n') else None
                e = m.group('era')
                cand = next(c for c in range(y + 1, y + 61) if gz(c) == m.group('gz'))
                if cand - y <= 5:
                    ny = cand
                else:                                              # a slip in the name: the era's year
                    guess = start[era] + n - 1 if (not e and n and era in start) else None
                    ny = guess if guess and y < guess <= y + 5 else y + 1
                    log('the name skips', cand - y, 'years: put at', ny, v, line[:20])
                if e and n:
                    era = e
                    start[e] = ny - n + 1
                y = ny
                yield v, y, line[m.end():]
                continue
            yield v, y, line


MONTH = re.compile(r'^(?:[春夏秋冬][，,、]?)?(閏)?(正|十[一二]|[一二三四五六七八九十])月')
SEASON = re.compile(r'^([春夏秋冬])[，,、]')
DAY = re.compile(r'^(?:是月|是日|是夜|(?:初|二十|三十|十)?[一二三四五六七八九十]+日)')
THIS_YEAR = re.compile(r'^(?:是歲|是歳|是年)')


def sentences():
    """(volume, year, month or season or None, sentence, the sentence without its quoted speech)."""
    last = (None, None)                     # the year and month of the last sentence that had one
    for v, y, line in years():
        line = clean(line)
        if not line:
            continue
        month, quote = None, 0
        for s in re.split(r'(?<=。)', line):
            s = s.strip()
            if not s:
                continue
            m, sm = MONTH.match(s), SEASON.match(s)
            if m:
                month = (m.group(1) or '') + m.group(2) + '月'
            elif sm:
                month = sm.group(1)
            elif THIS_YEAR.match(s):
                month = None
                last = (y, None)
            elif month is None and DAY.match(s) and last[0] == y:
                month = last[1]
            if month:
                last = (y, month)
            q0 = quote
            quote = max(0, quote + s.count('「') - s.count('」'))
            if q0 > 0:
                body = ''
            elif '「' in s:
                body = re.sub(r'「[^」]*(?:」|$)', '', s)
            else:
                body = s
            yield v, y, month, s, body


# ---------------------------------------------------------------- kinds
KIND = {
    'floods': r'大水|洪水|水災|水潦|潦水|水漲|水溢|水暴|水泛|水[^，。]{0,2}(?:漂|渰|淹|浸)|(?:江|河)[^，。]{0,4}(?:漲|溢|決|决)|'
              r'漲溢|泛溢|泛漲|[決决][^，。]{0,6}堤|堤[^，。]{0,4}[決决潰]',
    'drought': r'(?<![禱祈救])旱(?!田)|不雨|亢陽',
    'famine': r'大饑|大飢|饑饉|飢饉|饑荒|飢荒|凶荒|荒歉|[饑飢]餓|餓死|飢死|饑死|相食|餓莩|饑莩|[饑飢]疫|'
              r'民[^，。]{0,3}[饑飢]|[歲歳][^，。]{0,2}[饑飢]|年[^，。]{0,2}[饑飢]|^[饑飢]|[，。][饑飢][，。]|[饑飢][。，]',
    'epidemic': r'疫|疹痘|瘟',
    'earthquake': r'地[^，。]{0,2}震|地動',
    'locusts': r'蝗|蝻|螟|[蟲虫][^，。]{0,3}(?:食|傷|害|損)',
    'a storm': r'大風|颶|暴風|風雨大作|風[^，。]{0,4}(?:拔|折|壞|覆|飄|吹)',
    'hail': r'雹',
    'fire': r'火災|失火|大火|火起|火燒|延燒',
    'landslides': r'山[^，。]{0,4}崩|地陷|地裂|山裂|石崩',
    'rains': r'淫雨|霖雨|久雨|大雨(?!雹)|雨[^，。]{0,3}不止',
}
HARM = {'a storm': r'拔|折|發屋|毀|壞|頹|覆|溺|漂|死|傷|害|損|仆|倒|飄|蕩|吹|破',     # a storm (but a typhoon, 颶)
        'rains': r'漂|溺|沒|壞|毀|頹|圮|死|傷|害|損|浸|淹|渰|潰|決|决|崩|漲|溢|饑|飢|流'}  # or rains count with harm
NOT = r'縱火|放火|火攻|焚掠|焚城|自焚|以防水|防水旱|以備水旱'


def kinds_of(body):
    """The kinds a sentence tells, in the order it tells them."""
    if not body or re.search(NOT, body):
        return []
    at = {}
    for k, w in KIND.items():
        m = re.search(w, body)
        if m and (k not in HARM or re.search(HARM[k], body) or (k == 'a storm' and '颶' in body)):
            at[k] = m.start()
    return sorted(at, key=lambda k: at[k])


# the sentences that are not a disaster of their place and time, by words of theirs, with the reason
SKIP = {
    '欲攻華閭城': 'a storm that sank an invading fleet (979)',
    '有雲不雨': 'an omen (1053)',
    '暴風覆延章舟': 'a storm that sank one boat (1132)',
    '饑饉荐臻': 'the state of the realm, not of one year (1212)',
    '因大水乘船入朝': 'the flood of the sentence before, told again (1236)',
    '令諸路築堤防水': 'an order to build the dikes (1248)',
    '社𡊨地裂': 'an omen at the altar of the soil (1284)',
    '地裂星流': 'an omen, with falling stars (1269)',
    '報天寺碑折': 'omens before the Mongol invasion (1285)',
    '其江有大雨': 'an omen, the river flowing backwards (1290)',
    '以庚寅、辛卯二年饑人多死故也': 'an edict that recalls the famines of 1290 and 1291 (1292)',
    '負螟': 'a name (1329)',
    '天健山崩': 'a mountain we cannot place (1362)',
    '賊多餓死': 'war (1382)',
    '被風濤折壞': 'a war fleet (1383)',
    '時二山俱崩': 'caves dug for a hidden treasure (1390)',
    '後或遇旱': 'a life (1399)',
    '遭時水潦': 'war (1401)',
    '暑雨疾疫': 'war (1407)',
    '竄林中饑死': 'one man (1408)',
    '海水暴涨': 'a surge of the sea that names no shore (1434)',
    '見有蝗虫發生': 'an order: the locusts are told in the sentence after (1435)',
    '遇大疫死': 'envoys who died in China (1435)',
    '占城入㓂化州': 'war (1445)',
    '命道士禳蝗蟲': 'the locusts of the year, told again (1467)',
    '致祭各神禳蝗': 'the locusts of the year, told again (1467)',
    '瀕海民屋房漂没故也': 'the typhoon of the year, told again (1467)',
    '旱而不禱': 'a rule for officials (1477)',
    '盆蠻眾有户九萬': 'war in Laos (1479)',
    '敕旨刑官': 'a law (1480)',
    '御舟並漂蕩': 'a boat outing (1511)',
    '明决社': 'a name (1512)',
    '引水泛天光舟': 'the building of a palace (1516)',
    '咤賊衆潰': 'war (1519)',
    '因决水入黎𣜃軍': 'war (1519)',
    '天雨蝗虫': 'the emperor in flight: no place (1522)',
    '毎至其地常爲瘟災': 'a tale of a head sent to China, that brought plague wherever it went (1551)',
    '浮海而還，忽遇大風波': 'war (1572)',
    '卓筆山大石崩': 'a mountain we cannot place (1588)',
    '過潭江渡，被風波折破': 'war (1592)',
    '夜常起火燒毀庸坊': 'arson (1597)',
    '龍泉山崩': 'a mountain we cannot place (1633)',
    '清河處河決': 'a region we cannot place (1667)',
    '憲司職掌': 'a law (1674)',
    '地火起於鉢場津': 'a burning gas from the ground, an omen (1732)',
    '命淸華殿廟': 'the famine of the year, told again (1742)',
    '以歳飢暫緩': 'the famine of 1741, recalled (1743)',
}

# the sentences whose year, month, kinds or places are not their words' alone: parts are (kinds, places), the places
# keys of PLACES or 'COURT' (the court of the year)
FIX = {
    '八月以後天嘉寳祐元年，宋嘉泰二年春三月，地震': dict(month='三月'),
    '暴風大雨水，地震': dict(parts=[(['a storm', 'floods', 'earthquake'], None)]),
    '時京城民家常夜失火': dict(label='Fires in the capital, Thăng Long'),
    '地裂七丈': dict(label='The ground split in the capital, Thăng Long'),
    '一方之民，偏受其害': dict(parts=[(['famine'], ['淸華'])],
                         note=' The sentence before tells of the rising of the Lê loyalists in Thanh Hóa that '
                              'brought it.'),
    '前大旱後大水，傘圓': dict(parts=[(['drought', 'floods'], []), (['landslides'], ['傘圓', '三島山'])]),
    '淸華瑞源安定地方地震': dict(parts=[(['earthquake'], ['瑞源', '安定'])]),
    '淸華山崩，乂安東城': dict(parts=[(['landslides'], ['淸華']), (['earthquake'], ['東城', '瓊瑠'])]),
    '去秋颶風大作': dict(year=1775, month='秋', parts=[(['a storm', 'floods'], ['山南', '海陽', '安廣'])],
                     note=' The annals tell it in 1776, when the coast was forgiven its land tax for it.'),
    "先是庚申，辛酉'連年饑荒": dict(year=1740, month=None, parts=[(['famine'], ['海陽'])],
                             note=' The annals tell it in 1748, as of 1740 (庚申) and 1741 (辛酉).'),
    '發山南糴粟十萬，賑海陽饑民': dict(parts=[(['famine'], ['海陽'])]),
    '大赦、以自秋徂冬、天久不雨固也': dict(year=1466, month='秋', parts=[(['drought'], [])],
                               note=' The annals tell it in the first month of 1467, when an amnesty was given for '
                                    'the drought of the autumn and winter before (去年自秋徂冬天久不雨).'),
    '以淸，乂四鎮': dict(parts=[(['floods', 'a storm', 'famine'], ['淸華', '乂安', 'COURT'])]),
    '清，乂二處不雨': dict(parts=[(['drought'], ['淸華', '乂安'])]),
    '淸乂數因歲饑': dict(parts=[(['famine'], ['淸華', '乂安'])]),
    '旱，乂安大餞': dict(parts=[(['drought'], []), (['famine'], ['乂安'])], note=' 大餞 is read as 大饑 (a great famine).'),
    '命淸華留守，發安場庫錢萬緡': dict(parts=[(['famine'], ['淸華'])]),
    '王以淸華水溢荒歉': dict(parts=[(['floods', 'famine'], ['淸華'])]),
    '命陪從阮傚往淸華': dict(parts=[(['famine'], ['淸華'])]),
    '尋復發鎮倉以賑饑民': dict(parts=[(['famine'], [])]),
    '時久旱，粟米騰貴': dict(parts=[(['drought', 'famine'], [])]),
    '出內帑錢，賑給京師饑民': dict(parts=[(['famine'], ['COURT'])]),
    '發粟內帑錢，賑圻內饑民': dict(parts=[(['famine'], ['COURT'])]),
    '二十日、颶風、南策': dict(parts=[(['a storm', 'floods', 'famine'], ['南策', '莢山', '太平府', '建昌', '乂安'])]),
}

# ---------------------------------------------------------------- places
# name: (English, lon, lat, the note of where the map puts it)
PLACES = {
    '乂安': ('Nghệ An', 105.692, 18.673, ' The map puts Nghệ An at Vinh, its seat today.'),
    '淸華': ('Thanh Hóa', 105.776, 19.808, ' The map puts Thanh Hóa at its city of today.'),
    '快州': ('Khoái Châu', 105.975, 20.821, ''),
    '順安': ('Thuận An (Thuận Thành)', 106.075, 21.041, ''),
    '茶鄕': ('Mount Thánh Chủ (Kim Thành)', 106.510, 20.962, ''),
    '諒山': ('Lạng Sơn', 106.758, 21.848, ''),
    '南策': ('Nam Sách', 106.334, 20.990, ''),
    '宣光': ('Tuyên Quang', 105.216, 21.828, ''),
    '歸化': ('Quy Hóa', 104.906, 21.733, ' The map puts the march of Quy Hóa at Yên Bái.'),
    '嘉興': ('Gia Hưng', 104.752, 20.922, ' The map puts the march of Gia Hưng at Mộc Châu.'),
    '沱江': ('Đà Giang', 103.450, 22.391, ' The map puts the march of Đà Giang (the upper Black River) at Lai Châu.'),
    '國威': ('Quốc Oai', 105.615, 20.973, ''),
    '三帯': ('Tam Đái (Vĩnh Tường)', 105.497, 21.244, ''),
    '莢山': ('Giáp Sơn (Kinh Môn)', 106.554, 20.989, ''),
    '峽山': ('Giáp Sơn (Kinh Môn)', 106.554, 20.989, ''),
    '荊門': ('Kinh Môn', 106.554, 20.989, ''),
    '太平府': ('Thái Bình', 106.336, 20.447, ''),
    '建昌': ('Kiến Xương', 106.443, 20.390, ''),
    '北道': ('Kinh Bắc (Bắc Ninh)', 106.076, 21.186, ''),
    '京北': ('Kinh Bắc (Bắc Ninh)', 106.076, 21.186, ''),
    '靑威': ('Thanh Oai', 105.785, 20.858, ''),
    '傘圓': ('Mount Tản Viên (Ba Vì)', 105.368, 21.072, ''),
    '三島山': ('Mount Tam Đảo', 105.583, 21.533, ''),
    '海陽': ('Hải Dương', 106.331, 20.940, ''),
    '東潮': ('Đông Triều', 106.510, 21.084, ''),
    '安豐': ('An Phong (Yên Phong)', 105.994, 21.207, ''),
    '僊遊': ('Tiên Du', 106.040, 21.122, ''),
    '東岸': ('Đông Ngàn (Từ Sơn)', 105.956, 21.116, ''),
    '西都': ('Tây Đô', 105.605, 20.078, ''),
    '萬賴': ('Vạn Lại (Thọ Xuân)', 105.473, 19.973, ''),
    '安場': ('Yên Trường (Thọ Xuân)', 105.473, 19.973, ''),
    '瑞源': ('Thụy Nguyên (Thiệu Hóa)', 105.667, 19.917, ''),
    '安定': ('Yên Định', 105.653, 19.970, ''),
    '山西': ('Sơn Tây', 105.504, 21.139, ''),
    '山南下': ('lower Sơn Nam (Nam Định)', 106.168, 20.420, ''),
    '山南': ('Sơn Nam', 106.057, 20.641, ' The map puts Sơn Nam at Phố Hiến (Hưng Yên), its seat.'),
    '靑池': ('Thanh Trì', 105.844, 20.945, ''),
    '清潭': ('Thanh Trì', 105.844, 20.945, ''),
    '永福縣': ('Vĩnh Phúc (Vĩnh Lộc)', 105.614, 20.061, ''),
    '常信': ('Thường Tín', 105.873, 20.845, ''),
    '歩頭': ('Bộ Đầu (Thường Tín)', 105.873, 20.845, ''),
    '輞川': ('Võng Xuyên (Phúc Thọ)', 105.592, 21.125, ''),
    '高平': ('Cao Bằng', 106.250, 22.673, ''),
    '安山': ('Yên Sơn (Quốc Oai)', 105.615, 20.973, ''),
    '石室': ('Thạch Thất', 105.569, 21.030, ''),
    '白通': ('Bạch Thông', 105.833, 22.258, ''),
    '藍京西湖': ('Lam Kinh', 105.407, 19.930, ''),
    '東城': ('Đông Thành (Yên Thành)', 105.417, 19.000, ''),
    '瓊瑠': ('Quỳnh Lưu', 105.667, 19.167, ''),
    '三江': ('Tam Giang (Việt Trì)', 105.395, 21.314, ''),
    '底江': ('the Đáy river', 105.912, 20.545, ' The map puts the Đáy river at Phủ Lý, on its middle course.'),
    '安廣': ('An Quảng (Quảng Yên)', 106.802, 20.940, ''),
    '順化': ('Thuận Hóa (Huế)', 107.576, 16.456, ''),
}
ON = {'茶鄕', '傘圓', '三島山', '底江'}                     # a disaster on a mountain or a river
SAME = {'清華': '淸華', '清化': '淸華', '淸化': '淸華', '青威': '靑威', '青池': '靑池'}   # other spellings
HANOI = ['珥河', '瀘江', '蘇瀝江', '蘇歷江', '西湖', '大羅城', '安華坊', '金皷坊', '機舍坊', '巨靈', '麗天宮', '麗天宫',
         '賞春宮', '賞春宫']                                     # of Thăng Long, wherever the court was
COURT = ['京師', '京城', '京邑', '王府', '端門', '敬天殿', '內城', '朝堂', '圻內', '奉天', '東市', '大興門', '會僊']
HANOI_AT = (105.840, 21.033)                                    # the imperial citadel of Thăng Long

# (first year, last year, short name, the label's words, where the map puts it, lon, lat)
COURTS = [
    (968, 1009, 'Hoa Lư', 'in the capital, Hoa Lư', 'Hoa Lư, the capital then', 105.954, 20.255),
    (1010, 1396, 'Thăng Long', 'in the capital, Thăng Long', 'Thăng Long (Hanoi), the capital then') + HANOI_AT,
    (1397, 1406, 'Tây Đô', 'in the capital, Tây Đô', 'Tây Đô, the citadel of the Hồ and their capital',
     105.605, 20.078),
    (1407, 1427, 'Đông Quan', 'at Đông Quan (Hanoi)', 'Đông Quan (Hanoi), the seat of the Ming then') + HANOI_AT,
    (1428, 1526, 'Đông Kinh', 'in the capital, Đông Kinh', 'Đông Kinh (Hanoi), the capital then') + HANOI_AT,
    (1527, 1532, 'Thăng Long', 'in the capital, Thăng Long', 'Thăng Long (Hanoi), the capital of the Mạc then')
    + HANOI_AT,
    (1546, 1592, 'Vạn Lại–Yên Trường', 'at the Lê court, Vạn Lại–Yên Trường',
     'Vạn Lại–Yên Trường (Thọ Xuân), the base of the Lê in Thanh Hóa then', 105.473, 19.973),
    (1593, 1789, 'Thăng Long', 'in the capital, Thăng Long', 'Thăng Long (Hanoi), the capital then') + HANOI_AT,
]


def court(y):
    """The site of the court in year y, or None (1533 to 1545)."""
    for a, b, short, words, where, lon, lat in COURTS:
        if a <= y <= b:
            return {'en': short, 'short': short, 'words': words, 'where': where, 'lon': lon, 'lat': lat,
                    'note': '', 'court': True}
    return None


def site(name, y):
    if name == 'COURT':
        return court(y)
    en, lon, lat, note = PLACES[name]
    return {'en': en, 'short': re.sub(r' \([^()]*\)$', '', en), 'lon': lon, 'lat': lat, 'note': note,
            'court': False, 'on': name in ON}


NAMES = sorted(list(PLACES) + list(SAME) + HANOI + COURT, key=len, reverse=True)


def places_of(body, y):
    """The sites a sentence names, in its order: a place of Thăng Long is the court's while it was there."""
    taken, found = set(), []
    for n in NAMES:
        for m in re.finditer(re.escape(n), body):
            if taken & set(range(m.start(), m.end())):
                continue
            taken |= set(range(m.start(), m.end()))
            found.append((m.start(), n))
    sites = []
    for _, n in sorted(found):
        if n in COURT:
            s = court(y)
        elif n in HANOI:
            s = court(y)
            if not s or (s['lon'], s['lat']) != HANOI_AT:
                s = {'en': 'Thăng Long (Hanoi)', 'short': 'Thăng Long', 'lon': HANOI_AT[0], 'lat': HANOI_AT[1],
                     'note': '', 'court': False}
        else:
            s = site(SAME.get(n, n), y)
        if s and all(s['en'] != t['en'] for t in sites):
            sites.append(s)
    return sites


# ---------------------------------------------------------------- records
def excerpt(s, body, kinds):
    """The sentence to a speech or memorial (「) that follows its disaster; or, for a long one, the clauses from the
    first that tells the disaster, to 150 characters; with … where it is cut."""
    if '「' in s:
        q = s.index('「')
        if q > 0 and any(re.search(KIND[k], s[:q]) for k in kinds):
            return s[:q].rstrip('，、：') + '…'
    if len(s) <= 120:
        return s
    hits = [m.start() for k in kinds for m in [re.search(KIND[k], s)] if m]
    at = min(hits) if hits else 0
    a = max(s.rfind('，', 0, at), s.rfind('。', 0, at), s.rfind('、', 0, at)) + 1
    b = min(len(s), a + 150)
    if '「' in s[a:b]:
        b = s.index('「', a)
    elif b < len(s):
        cut = max(s.rfind('，', a, b), s.rfind('、', a, b)) + 1
        b = cut if cut > a + 20 else b
    q = s[a:b].rstrip('，、：')
    return ('…' if a > 0 else '') + q + ('…' if b < len(s) else '')


def units():
    """The disasters of the sentences: dicts of volume, year, month, sentence, quote, kinds, sites, named, note."""
    out, skipped, fixed = [], collections.Counter(), collections.Counter()
    for v, y, month, s, body in sentences():
        fix = [k for k in FIX if k in s]
        ks = kinds_of(body)
        if not ks and not fix:
            continue
        skip = [k for k in SKIP if k in s]
        if skip:
            skipped[skip[0]] += 1
            continue
        fx = FIX[fix[0]] if fix else {}
        if fix:
            fixed[fix[0]] += 1
        yy, mm = fx.get('year', y), fx.get('month', month)
        for kinds, names in fx.get('parts') or [(ks, None)]:
            if names is None:
                sites, named = places_of(body, yy), True
                kinds = kinds if fx.get('parts') else ks
            else:
                sites, named = [site(n, yy) for n in names], True
            if not sites:
                c = court(yy)
                if not c:
                    log('no place, and no court to put it at:', yy, s[:40])
                    continue
                sites, named = [dict(c, loose=True)], False
            out.append({'v': v, 'y': yy, 'month': mm, 's': s, 'quote': excerpt(s, body, kinds), 'kinds': kinds,
                        'sites': sites, 'named': named, 'note': fx.get('note', ''), 'label': fx.get('label')})
    for k in SKIP:
        if skipped[k] != 1:
            raise SystemExit(f'SKIP: {k} left out {skipped[k]} sentences, not one')
    for k in FIX:
        if fixed[k] != 1:
            raise SystemExit(f'FIX: {k} is in {fixed[k]} sentences, not one')
    return out


def load_known(data):
    """{year: [(label, lon, lat)]} of our disasters in and near Vietnam, 960 to 1800 (but this tool's)."""
    known = collections.defaultdict(list)
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < 960 or int(m.group(1)) > 1800:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []):
            if str(e.get('i', '')).startswith(IDS):
                continue
            y, lo, la = e.get('y'), e.get('lo'), e.get('la')
            if y is None or lo is None or la is None or not 960 <= y <= 1800:
                continue
            if 100 <= lo <= 112 and 8 <= la <= 25 and e.get('t') in ('disaster', 'epidemic'):
                known[y].append((e.get('l', ''), lo, la))
    return known


def known_as(kind, y, s, known):
    most = 300 if kind == 'earthquake' else 150
    for label, lo, la in known.get(y, ()):
        if re.search(S.EN_WORDS[kind], label, re.I) and S.km((s['lon'], s['lat']), (lo, la)) <= most:
            return label
    return None


def noun_of(kinds):
    nouns = [S.NOUN[k] for k in kinds]
    if len(nouns) == 1:
        return nouns[0]
    nouns = nouns[:1] + ['an earthquake' if n == 'Earthquake' else n for n in nouns[1:]]
    return ', '.join([nouns[0]] + [n.lower() for n in nouns[1:-1]]) + ' and ' + nouns[-1].lower()


def label_of(kinds, c):
    if len(c) == 1 and c[0]['court']:
        return f"{noun_of(kinds)} {c[0]['words']}"
    prep = 'on' if all(s.get('on') for s in c) else 'in'
    if len(c) == 1:
        return f"{noun_of(kinds)} {prep} {c[0]['en']}"
    names = [s['short'] for s in c]
    if len(names) > 4:
        return f"{noun_of(kinds)} {prep} {', '.join(names[:3])}, and {len(names) - 3} more"
    return f'{noun_of(kinds)} {prep} {S.join_en(names)}'


def records(us):
    """One record for each year, kind and group of places within 100 km (200 for an earthquake) of the group's
    first: a sentence joins the year's first group whose kinds have its first kind, or whose first kind it tells
    (a drought and famine, and a famine of the same year, are one record), and the group's first kind is the
    record's."""
    groups = collections.defaultdict(list)                 # (year, first kind) → units
    kinds_of_group = {}
    for n, u in enumerate(us):
        u['n'] = n
        key = next((k for k in groups if k[0] == u['y'] and (u['kinds'][0] in kinds_of_group[k] or
                                                               k[1] in u['kinds'])), (u['y'], u['kinds'][0]))
        groups[key].append(u)
        kinds_of_group[key] = list(dict.fromkeys(kinds_of_group.get(key, []) + u['kinds']))
    out = []
    for (y, kind), g in sorted(groups.items()):
        sites = []                               # unique sites, each with the units that name it
        for u in g:
            for s in u['sites']:
                same = next((t for t in sites if t['en'] == s['en']), None)
                if same:
                    same['units'].append(u['n'])
                    same['loose'] = same.get('loose') and s.get('loose')
                else:
                    sites.append(dict(s, units=[u['n']]))
        cs = S.clusters(sites, 200 if kind == 'earthquake' else 100)
        for j, c in enumerate(cs):
            ns = sorted({n for s in c for n in s['units']})
            mine = [us[n] for n in ns]
            kinds = list(dict.fromkeys(k for u in mine for k in u['kinds']))
            others = [s['en'] for k, cc in enumerate(cs) if k != j for s in cc if set(s['units']) & set(ns)]
            label = mine[0]['label'] if len(mine) == 1 else None          # a fix's label, for its sentence alone
            out.append({'y': y, 'kind': kind, 'kinds': kinds, 'sites': c, 'units': mine, 'others': others,
                        'label': label})
    return out


def describe(r):
    v = r['units'][0]['v']
    part, n = part_of(v)
    items = []
    for u in r['units']:
        items.append((S.month_en(u['month']) + ': ' if u['month'] else '') + S.quote_of(u['quote']))
    d = (f'Recorded in the Complete Annals of Đại Việt (大越史記全書), the {part} ({v}): {r["y"]} ({gz(r["y"])}), '
         + '; '.join(items) + '.')
    d += ''.join(dict.fromkeys(s['note'] for s in r['sites'] if s['note']))
    d += ''.join(dict.fromkeys(u['note'] for u in r['units'] if u['note']))
    named = [s['en'] for s in r['sites'] if not s.get('loose')]
    if len(named) > 1:
        d += ' The places named here: ' + S.join_en(named) + '.'
    if r['others']:
        d += ' It names ' + S.join_en(list(dict.fromkeys(r['others']))) + ' too.'
    loose = [u for u in r['units'] if not u['named']]
    if loose:
        where = court(r['y'])['where']
        if len(r['units']) == 1:
            d += f' It names no place: the map puts it at {where}.'
        else:
            d += f' Where an entry names no place, the map puts it at {where}.'
    return d, part, n, v


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else os.path.join(TOOLS, '..', 'data')
    out_path = args[args.index('--out') + 1] if '--out' in args else os.path.join(TOOLS, 'curated', 'added',
                                                                                 'toanthu_viet.json')
    us = units()
    known = load_known(data)
    events, dropped, by = [], [], collections.Counter()
    for r in records(us):
        c0 = r['sites'][0]
        hit = known_as(r['kind'], r['y'], c0, known)
        if hit:
            dropped.append((r['y'], r['kind'], c0['en'], hit))
            continue
        d, part, n, v = describe(r)
        events.append({'i': f'{IDS}{r["y"]}x{len(events) + 1}', 'l': r['label'] or label_of(r['kinds'], r['sites']),
                       'y': r['y'], 't': 'epidemic' if r['kind'] == 'epidemic' else 'disaster', 's': 1,
                       'src': link(v),
                       'srcn': f'Complete Annals of Đại Việt, {part} (vol. {n})', 'ds': 'public domain', 'd': d,
                       'lo': round(c0['lon'], 3), 'la': round(c0['lat'], 3), 'ap': 1, 'mc': 'VN'})
        by[r['kind']] += 1
    for x in dropped:
        log('known:', *x)
    ys = [e['y'] for e in events]
    log(f'{len(us)} disasters of sentences; {len(events)} records written, {min(ys)} to {max(ys)}; '
        f'{len(dropped)} already in our events')
    log(' '.join(f'{k}:{v}' for k, v in by.most_common()))
    obj = {'source': ('the Complete Annals of Đại Việt (大越史記全書), the basic and the continued annals (本紀, 續編), '
                      'the text of Wikisource (public domain), ' + 'https://zh.wikisource.org/wiki/' +
                      urllib.parse.quote(BOOK) + ', as tools/toanthu_viet.py reads it'),
           'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    log('wrote', out_path)


if __name__ == '__main__':
    main()
