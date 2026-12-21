#!/usr/bin/env python3
"""Events of Goryeo, 918 to 1392, from the annals of the Goryeo-sa.

Our events had about 150 for Korea between 918 and 1392 besides births and deaths: a few accessions, the best-known
battles and rebellions. The Goryeo-sa (高麗史, History of Goryeo), which Jeong Inji and others compiled for the
kings of Joseon in 1451 from the court records of Goryeo, gives day by day, in its annals (世家, 卷一–四十六), what
the kings and their court did, and in its biographies (列傳) the reigns of U and Chang (卷一百三十三–一百三十七), whom
the compilers did not count as kings: wars and raids, sieges, battles, rebellions, fortresses built, capitals moved,
droughts, floods, locusts, epidemics, famines, earthquakes, comets.

    python3 tools/goryeosa.py [--data data] [--verbose] [--out FILE]

reads these volumes from Wikisource (https://zh.wikisource.org/wiki/高麗史, the text in the public domain; the
pages are read as /wiki/TITLE?action=raw, which robots.txt allows, and kept in tools/cache) and the Sino-Korean
readings of the Unicode Han Database (tools/korean_rr.py) for the names, and writes:

  - the accession of each king (KINGS: the year and the words of the annals that tell it);
  - the sentences of the formulas this tool reads (raids, sieges, fortresses taken, battles, rebellions, fortresses
    built, capitals moved, disasters and comets), and events translated by hand (HAND).

The years are those of the annals: each year of a reign opens with its sexagenary year (○(戊寅)元年 …), so the year AD
is certain; the months are the lunar months of the annals, not converted. It leaves out the embassies and tributes
(several a month), appointments, examinations, amnesties, royal visits and rites, deaths of officials, eclipses and
omens. The disasters of one sentence are one record (大旱，饑 → Drought and famine). The names are the Revised
Romanization of their Sino-Korean readings (Gaegyeong, Gwiju), and the English is this tool's. A place in PLACES
(towns, counties, fortresses and islands whose site is known; the modern name is given where it differs) is put
there and a province (道) at its middle; a raid or battle at a place that is neither is left out, and the rest
(disasters and rebellions the annals give no place for, comets) is put at the capital (Gaegyeong; Ganghwa from 1232
to 1270). Every record is marked approximate. An event our events of that year or the year before or after already
tell (the same king, battle or place; for HAND, the expression given with it) is left out (--data DIR, the data
directory; --verbose prints what is left out and why).

Writes tools/curated/added/goryeosa.json ('tp1n…'), or the file given with --out.
"""
import collections
import io
import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fetch  # noqa: E402
import korean_rr as kr  # noqa: E402
from samguk_sagi import UNIHAN, cnum, page_url, strip_markup  # noqa: E402

TOOLS = os.path.dirname(os.path.abspath(__file__))
BOOK = '高麗史'
VOLS = list(range(1, 47)) + [133, 134, 135, 136, 137]
DIGITS = '一二三四五六七八九'
GZ = [('甲乙丙丁戊己庚辛壬癸'[i % 10] + '子丑寅卯辰巳午未申酉戌亥'[i % 12]) for i in range(60)]
MONTH_RE = r'閏?(?:正|十二|十一|十|[一二三四五六七八九])月'
DAY_RE = '(?:' + '|'.join(GZ) + ')'
NUM_RE = r'(?:元|[一二三四五六七八九十]+)'


def vol_title(n):
    """卷一 … 卷四十六, 卷一百三十三."""
    def small(k):
        t, u = divmod(k, 10)
        return (('' if t == 1 else DIGITS[t - 1]) + '十' if t else '') + (DIGITS[u - 1] if u else '')
    h, r = divmod(n, 100)
    return f'{BOOK}/卷' + (DIGITS[h - 1] + '百' + ('' if r == 0 else ('一' + small(r) if 10 <= r < 20 else
                                                                      small(r))) if h else small(n))


def get(n):
    title = vol_title(n)
    return fetch(page_url(title) + '?action=raw', cache_key='goryeo|' + title, ext='.txt',
                 min_gap=12.0).decode('utf-8')


def gz_year(gz, near):
    """The year AD of a sexagenary year, the nearest to `near`."""
    i = GZ.index(gz)
    base = near - ((near - 4 - i) % 60)
    return min((base, base + 60), key=lambda y: abs(y - near))


# ---------------------------------------------------------------- the kings
# core of the name: (romanized name, year of the accession, words of the annals that tell it, year of the text of
# the introduction of the reign that follows those words (the rest of the year of the accession; None: none)).
KINGS = {
    '太祖': ('Taejo', 918, '卽位于布政殿', None),
    '惠宗': ('Hyejong', 943, '奉遺命卽位', 943),
    '定宗': ('Jeongjong', 945, '群臣奉王卽位', 945),
    '光宗': ('Gwangjong', 949, '受內禪卽位', 949),
    '景宗': ('Gyeongjong', 975, '光宗薨，王卽位', 975),
    '成宗': ('Seongjong', 981, '受內禪卽位', 981),
    '穆宗': ('Mokjong', 997, '十月戊午，受內禪卽位', 997),
    '顯宗': ('Hyeonjong', 1009, '奉迎，卽位於延寵殿', 1009),
    '德宗': ('Deokjong', 1031, '顯宗薨，卽位於重光殿', 1031),
    '靖宗': ('Jeongjong', 1034, '受顧命，卽位于重光殿', 1034),
    '文宗': ('Munjong', 1046, '卽位于柩前', 1046),
    '順宗': ('Sunjong', 1083, '奉遺詔卽位', 1083),
    '宣宗': ('Seonjong', 1083, '服袞冕，卽位於宣政殿', 1083),
    '獻宗': ('Heonjong', 1094, '奉遺命，卽位於重光殿', 1094),
    '肅宗': ('Sukjong', 1095, '庚午，卽位于重光殿', 1095),
    '睿宗': ('Yejong', 1105, '奉遺詔，卽位於重光殿', 1105),
    '仁宗': ('Injong', 1122, '平章事李資謙奉王，卽位于重光殿', 1122),
    '毅宗': ('Uijong', 1146, '受遺詔，卽位於大觀殿', 1146),
    '明宗': ('Myeongjong', 1170, '領兵迎王，卽位于大觀殿', 1170),
    '神宗': ('Sinjong', 1197, '迎王，卽位于大觀殿', 1197),
    '熙宗': ('Huijong', 1204, '受內禪卽位', 1204),
    '康宗': ('Gangjong', 1211, '卽位於康安殿，改名', 1211),
    '高宗': ('Gojong', 1213, '受遺詔，卽位於康安殿', 1213),
    '元宗': ('Wonjong', 1260, None, 1259),
    '忠烈王': ('Chungnyeol', 1274, '服黃袍卽位', 1274),
    '忠宣王': ('Chungseon', 1298, '受內禪，卽位於康安殿', 1298),
    '忠肅王': ('Chungsuk', 1313, '卽位於延慶宮', 1313),
    '忠惠王': ('Chunghye', 1330, '王卽位於康安殿', 1330),
    '忠穆王': ('Chungmok', 1344, '遂令襲位', 1344),
    '忠定王': ('Chungjeong', 1349, None, 1348),
    '恭愍王': ('Gongmin', 1351, '卽位于康安殿', 1351),
    '辛禑': ('U', 1374, '仁任率百官，遂立禑', 1374),
    '辛昌': ('Chang', 1388, '敏修以定妃敎，立昌', 1388),
    '恭讓王': ('Gongyang', 1389, '王卽位于壽昌宮', 1389),
}
# where the words of the accession are not in the introduction: the first words of the introduction from which the
# year of KINGS is told, and the words of the annals of the next year that tell the accession
INTRO_FROM = {'元宗': '六月壬寅，高宗薨', '忠定王': '十二月忠穆王薨', '恭讓王': '辛昌元年十一月丁丑'}
ACCESSION_LATER = {'元宗': '王卽位于康安殿', '忠定王': '卽位'}
BIOGRAPHY_BASE = {'辛禑': 1374, '辛昌': 1388}     # their years are not headed by sexagenary years


def king_of(head):
    """The core of a king's name in a section heading: 顯宗一 → 顯宗, 辛禑五<sub>昌</sub> → 辛禑."""
    h = re.sub(r'<sub>.*?</sub>', '', head).strip()
    h = re.sub(r'[一二三四五六七八九]$', '', h)
    return h if h in KINGS else None


def sentences(p):
    """The sentences of a paragraph, split at 。 outside quotations."""
    out, cur, depth = [], [], 0
    for ch in p:
        cur.append(ch)
        if ch in '「『':
            depth += 1
        elif ch in '」』':
            depth = max(0, depth - 1)
        elif ch == '。' and depth == 0:
            out.append(''.join(cur))
            cur = []
    if ''.join(cur).strip():
        out.append(''.join(cur))
    return [s.strip() for s in out if s.strip()]


LEAD_RE = re.compile(r'^(春|夏|秋|冬)?(' + MONTH_RE + r'|閏月)?(' + DAY_RE + r')?(朔|晦)?[，,]?')


def dated_sentences(log):
    """(vol, king, year, number of the year of the reign, month, sentence) of the annals, in order; month is the month
    of the lunar year (閏 for an intercalary one: 閏三月) or None."""
    prev = 917
    for vol in VOLS:
        text = get(vol)
        king, year, num, intro_open = None, None, None, False
        intro_text = []

        def flush_intro():
            """The sentences of the introduction of a reign after the words that tell the accession."""
            if not intro_text or king is None:
                return
            core = king
            name, _, words, iy = KINGS[core]
            if iy is None:
                return
            body = '\n'.join(intro_text)
            start = INTRO_FROM.get(core) or words
            i = body.find(start) if start else -1
            if i < 0:
                log.append(f'{core}: the introduction does not have {start}')
                return
            body = body[i:]
            month = None
            for p in body.split('\n'):
                for s in sentences(p):
                    m = LEAD_RE.match(s)
                    if re.match(r'^(?:[^，。]{1,4}(?:王|宗))?(?:後)?' + NUM_RE + r'年|^明年', s) and not s.startswith(start):
                        return         # another year: the introduction tells the years before the accession too
                    if m.group(2):
                        month = m.group(2)
                    yield_list.append((vol, core, iy, None, month, s))
            return

        yield_list = []
        for line in text.split('\n'):
            h = re.match(r'^(=+)\s*(.+?)\s*=+\s*$', line)
            if h:
                head = h.group(2)
                k = king_of(head)
                ym = re.match(r'^(後)?(' + NUM_RE + r')年$', head)
                if k:
                    flush_intro()
                    yield from yield_list
                    yield_list = []
                    king, year, num, intro_open, intro_text = k, None, None, True, []
                elif ym and king:
                    if intro_open:
                        flush_intro()
                        yield from yield_list
                        yield_list = []
                        intro_open, intro_text = False, []
                    num = cnum(ym.group(2))
                    year = BIOGRAPHY_BASE[king] + num if king in BIOGRAPHY_BASE else None
                    month = None
                elif head in ('註釋',) or re.search(r'評|贊|論', head):
                    flush_intro()
                    yield from yield_list
                    yield_list = []
                    king, year, intro_open, intro_text = None, None, False, []
                continue
            if king is None:
                continue
            p = strip_markup(line).strip()
            if not p or p.startswith(('{{', '|', '}}', '<')):
                continue
            if intro_open:
                intro_text.append(p)
                continue
            g = re.match(r'^○\((..)\)[、，]?(?:後)?(' + NUM_RE + r')年', p)
            if g:
                if g.group(1) in GZ:
                    year = gz_year(g.group(1), prev + 1)
                num = cnum(g.group(2))
                p = p[g.end():]
                month = None
            if year is None:
                if king in BIOGRAPHY_BASE:
                    year = BIOGRAPHY_BASE[king] + (num or 0)
                else:
                    year = prev + 1
                    log.append(f'vol {vol} {king}: no sexagenary year at {p[:20]}; taken as {year}')
            prev = year
            if king in BIOGRAPHY_BASE:
                p = re.sub(r'^' + NUM_RE + r'年', '', p)
            for s in sentences(p):
                m = LEAD_RE.match(s)
                if m.group(2):
                    month = ('閏' + month.lstrip('閏')) if m.group(2) == '閏月' and month else m.group(2)
                yield vol, king, year, num, month, s
        flush_intro()
        yield from yield_list


# ---------------------------------------------------------------- the rules
# the enemies, as the annals name them (the longest first): key, plural noun, adjective
ENEMY = [
    (r'東北女眞|東女眞|西女眞|女眞|東蕃|西蕃|北蕃|蕃賊|蕃兵|蕃船', 'J'),
    (r'東眞', 'DZ'),
    (r'契丹|丹兵|丹賊|丹人', 'K'),
    (r'蒙古兵|蒙古軍|蒙古|蒙兵|蒙軍|蒙賊|達旦|韃靼', 'MO'),
    (r'倭寇|倭賊|倭船|倭奴|倭舶|倭', 'WO'),
    (r'紅頭賊|紅頭軍|紅巾賊|紅巾|紅賊|紅軍', 'RT'),
    (r'哈丹', 'QD'),
    (r'三別抄|珍島賊|耽羅賊', 'SB'),
    (r'甄萱|百濟', 'LB'),
    (r'納哈出', 'NH'),
    (r'海賊', 'PI'),
    (r'草賊|群盜|南賊|山賊|盜賊', 'BD'),
]
ENEMY_RE = '|'.join('(?:' + rx + ')' for rx, _ in ENEMY)
EN = {'J': ('the Jurchen', 'Jurchen'), 'DZ': ('the Dongzhen (Eastern Xia)', 'Dongzhen'),
      'K': ('the Khitan', 'Khitan'), 'MO': ('the Mongols', 'Mongol'), 'WO': ('Japanese pirates', 'Japanese pirate'),
      'RT': ('the Red Turbans', 'Red Turban'), 'QD': ("Qadan's troops", "Qadan's"),
      'SB': ('the Sambyeolcho', 'Sambyeolcho'), 'LB': ('Later Baekje', 'Later Baekje'),
      'NH': ("Naghachu's troops", "Naghachu's"), 'PI': ('pirates', 'pirate'), 'BD': ('bandits', 'bandit')}


def enemy_key(word, y):
    for rx, k in ENEMY:
        if re.fullmatch(rx, word):
            if k == 'K' and word in ('丹兵', '丹賊', '丹人') and 1285 <= y <= 1295:
                return 'QD'
            if k == 'LB' and not (918 <= y <= 936):
                return None
            if k == 'SB' and not (1270 <= y <= 1273):
                return None
            return k
    return None


DIGIT_RE = r'[一二三四五六七八九十百千萬]+餘?'
FORCE_RE = r'(?:(?:兵|軍|賊|船|舶|艦|騎)?(' + DIGIT_RE + r')(艘|騎|人)|兵|軍|賊|船|騎|舶)?'
UNIT_EN = {'艘': 'ships', '騎': 'horsemen', '人': 'men'}
# verbs of a raid: (regular expression, English, English with a singular subject)
VERBS = [
    (r'攻陷|攻破|攻拔|屠陷|陷|拔', 'take', 'takes'),
    (r'攻燒|焚掠|焚劫|焚燒|焚蕩|焚|燒', 'burn', 'burns'),
    (r'屠', 'massacre the people of', 'massacres the people of'),
    (r'寇掠|侵掠|抄掠|摽掠|驅掠|剽掠|搶掠|劫掠|擄掠|掠', 'plunder', 'plunders'),
    (r'圍', 'besiege', 'besieges'),
    (r'來攻|攻', 'attack', 'attacks'),
    (r'入寇|來寇|來侵|侵|寇|犯|闌入|入', 'raid', 'raids'),
]
VERB_RE = '|'.join('(?:' + rx + ')' for rx, _, _ in VERBS)
FAIL_RE = r'不克|不拔|不下|不能克|不能拔|弗克|不能下'
REPULSE_RE = r'大敗之|擊敗之|敗之|擊走之|走之|擊却之|却之|擊破之|大破之|破之|斬[^，。]{0,8}級|殲之|擒之|盡擒|追擊'
LOSS_RE = r'敗績|敗北|死之|戰死|皆沒|盡沒|被害|被殺|被擄|被虜'
DEFEAT_RE = r'敗績|敗北|皆沒|盡沒'           # the troops beaten; else the officers killed or taken
SUFFIXES = '州府郡縣鎭城島浦梁江寺驛倉鄕所界道津館院峴嶺川山渡灘洞串'


def count_en(s):
    from samguk_sagi import number
    n = number(s)
    if n is None:
        return None
    return ('more than ' if '餘' in s else '') + f'{n:,}'


def split_places(obj):
    """The names of the places of an object: 宣、郭二州 → [宣州, 郭州]; 固城、竹枺、巨濟 → three; 平澤、牙州、新平等縣 →
    three; with their province (楊廣道 …) as the first item of the result when they have one."""
    obj = re.sub(r'^(?:于|於)', '', obj)
    if re.search(r'[於于]', obj[1:]):
        obj = re.split(r'[於于]', obj)[-1]
    obj = re.sub(r'(?:而去|而還|而歸|而退)$', '', obj)
    prov = None
    m = re.match(r'^((?:慶尙|全羅|楊廣|忠淸|交州|西海|朔方|江陵|京畿|平壤|楊廣、全羅|全羅、慶尙|慶尙、全羅)道|東界|北界|西北面|東北面|西北界|東北界)', obj)
    if m:
        prov = m.group(1)
        obj = obj[m.end():]
    obj = re.sub(r'(?:等)?(?:處|地|諸州郡|諸郡縣|諸州縣|諸郡|諸州|諸縣|州郡|州縣|郡縣|沿海州郡|沿海州縣|沿海郡縣|沿海|境|界|閒|間)$',
                 '', obj)
    names = []
    for part in re.split(r'[及與幷]', obj):        # 林、韓、瑞三州及… : the 三州 is of the first part only
        m = re.match(r'^(.+?)(?:等)?([一二三四五六七八九十]+)(州|郡|縣|城|島|鎭)$', part)
        m2 = re.match(r'^(.+?)等(州|郡|縣|城|島|鎭)$', part)
        if m and '、' in m.group(1):
            names += [x + m.group(3) if not x.endswith(m.group(3)) else x for x in m.group(1).split('、')]
        elif m2:
            names += [x if x[-1] in SUFFIXES else x + m2.group(2) for x in m2.group(1).split('、')]
        elif part:
            names += [x for x in part.split('、') if x]
    names = [re.sub(r'^(?:其|我)', '', x) for x in names]
    names = [x for x in names if 1 <= len(x) <= 10 and not re.search(r'[人民船艦物戶舍屋穀米之兵軍賊]$', x)
             and not re.search(r'米|穀|石|船|貢|餘郡|諸|濱海|沿海|邊|鄙|侵', x)]
    return prov, names


def clean(s):
    """A sentence without its date and the quotations other than reports (X報：「…」)."""
    s = LEAD_RE.sub('', s, count=1)
    s = re.sub(r'^(?:是月|是日|是歲|翼日|是夜|是夕|是時|至是|於是|又)，?', '', s)
    s = re.sub(r'(?:馳)?報[：:，]?「([^「」]*)」', r'報，\1', s)
    for _ in range(4):
        s = re.sub(r'「[^「」]*」|『[^『』]*』', '', s)
    s = re.sub(r'[「」『』]', '', s)
    s = re.sub(r'(?:[^，。：]{0,12}(?:曰|云)：)+', '', s)
    return s.rstrip('。').strip('，、 ')


def raid(s, y):
    """The raid, siege or attack an enemy makes at the start of a clause of a sentence: (key, verb index, places,
    province, count, unit, the rest of the sentence), or None."""
    for m in re.finditer(r'(?:^|，|報)(' + ENEMY_RE + r')' + FORCE_RE + r'(?:又|復|再|大)?(?:來)?(' + VERB_RE + r')' +
                         r'([^，。]*)', s):
        k = enemy_key(m.group(1), y)
        if not k:
            continue
        before = s[:m.start()]
        if '曰' in before:
            continue
        if before and not re.search(r'報[，：]?$|^[^，]{0,12}報$', before + ('報' if s[m.start()] == '報' else '')):
            if s[m.start()] != '，' or re.search(r'[以命遣令使請欲將聞恐備禦捕防]', before[-6:]):
                continue
        verb = m.group(4)
        vi = next(i for i, (rx, _, _) in enumerate(VERBS) if re.fullmatch(rx, verb))
        prov, places = split_places(m.group(5))
        if not places and not prov:
            continue
        return k, vi, places, prov, m.group(2), m.group(3), s[m.end():]
    return None


SURNAMES = set('金李朴崔鄭姜趙尹張林韓吳申徐權黃安宋柳洪全高文梁孫裵白許劉南沈盧河丁成車具禹朱任羅辛閔兪池陳嚴元蔡千方孔玄'
               '咸卞廉邊呂秋魚都愼石薛宣馬吉延魏表明琴王奇睦鞠印庾慶康楊曹郭奉智太陶芮蘇牟晉景卓皇甫甄門')
SURNAME_EN = {'金': 'Kim', '李': 'Yi', '朴': 'Park', '崔': 'Choe', '鄭': 'Jeong', '姜': 'Gang', '趙': 'Jo', '尹': 'Yun',
              '張': 'Jang', '林': 'Im', '柳': 'Yu', '盧': 'No', '劉': 'Yu', '羅': 'Na', '呂': 'Yeo', '廉': 'Yeom', '梁': 'Yang',
              '吳': 'O', '禹': 'U', '庾': 'Yu', '兪': 'Yu', '印': 'In', '王': 'Wang', '康': 'Gang', '慶': 'Gyeong'}
PERSON_FIX = {'我太祖': 'Yi Seong-gye', '太祖': 'Yi Seong-gye', '我桓祖': 'Yi Ja-chun', '李成桂': 'Yi Seong-gye',
              '姜邯賛': 'Gang Gam-chan', '姜邯贊': 'Gang Gam-chan', '甄萱': 'Gyeon Hwon', '神劒': 'Singeom'}
TITLE_END = ('使', '帥', '戶', '將', '軍', '監', '令', '尉', '官', '諭', '守', '長', '撫', '領', '員', '別抄', '事', '吏')


def person(who):
    """(the hanja, the romanized name) of the person at the end of a subject such as 全羅道都巡問使金鋐 or 將軍高積餘等, or
    None."""
    w = re.sub(r'(?:等|與[^，]*|率[^，]*|領[^，]*|帥[^，]*|以[^，]*|發[^，]*|引[^，]*)$', '', who)
    w = re.sub(r'等$', '', w)
    for k, v in PERSON_FIX.items():
        if w.endswith(k) and (k.startswith('我') or len(k) >= 3):
            return k, v
    for n in (3, 2):
        nm = w[-n:]
        if len(w) >= n and nm[0] in SURNAMES and (len(w) == n or w[:-n].endswith(TITLE_END) or
                                                  re.search(r'(?:道|州|府|郡|縣|鎭|京)$', w[:-n])):
            if nm[:2] == '皇甫':
                continue
            if nm in PERSON_FIX:
                return nm, PERSON_FIX[nm]
            given = '-'.join(kr.hanja_rr(ch, cap=False) for ch in nm[1:])
            sur = SURNAME_EN.get(nm[0]) or kr.hanja_rr(nm[0])
            if given and sur and '--' not in given and not given.startswith('-') and not given.endswith('-'):
                return nm, f'{sur} {given[:1].upper() + given[1:]}'
    return None


def outcome_en(rest, vi, plural=True):
    """English of what a raid came to, from the rest of its sentence."""
    out, end = [], None
    whole, rest = rest, re.split(r'，(?:又|復)(?:' + VERB_RE + ')', rest)[0]    # not what they did next
    if re.search(FAIL_RE, rest) and vi in (4, 5):
        end = 'but fail to take it' if plural else 'but fails to take it'
    elif re.search(REPULSE_RE, rest):
        end = 'and are beaten off' if plural else 'and is beaten off'
    elif re.search(DEFEAT_RE, rest):
        end = 'and defeat the Goryeo troops' if plural else 'and defeats the Goryeo troops'
    elif re.search(r'被擄|被虜', rest):
        end = 'and take the Goryeo officers there captive' if plural else 'and takes the Goryeo officers there captive'
    elif re.search(LOSS_RE, rest):
        end = 'and kill the Goryeo officers there' if plural else 'and kills the Goryeo officers there'
    m = re.search(r'殺(?:[^，。]{0,6}?)(' + DIGIT_RE + r')(?:人|口)', rest)
    if m and count_en(m.group(1)) and number_of(m.group(1)) >= 10:
        out.append(f'killing {count_en(m.group(1))} people')
    m = re.search(r'(?:擄|虜|掠)(?:[^，。]{0,6}?)(' + DIGIT_RE + r')(?:人|口)', rest)
    if m and count_en(m.group(1)) and number_of(m.group(1)) >= 10:
        out.append(f'carrying off {count_en(m.group(1))} people')
    if end:
        out.append(('' if not out else ',') + ' ' + end)
    if re.search(r'京城戒嚴|京師戒嚴|中外戒嚴', whole):
        out.append('; the capital is put on alert')
    text = ''
    for o in out:
        text += o if o.startswith((';', ',', ' ')) else ', ' + o
    return text


def number_of(s):
    from samguk_sagi import number
    return number(s) or 0


def join_en(xs):
    xs = [x for x in xs if x]
    if len(xs) <= 1:
        return ''.join(xs)
    return ', '.join(xs[:-1]) + ' and ' + xs[-1]


BATTLE_RE = (r'^(?P<who>[^，。]{0,30}?)(?:與(?P<e1>' + ENEMY_RE + r')(?:兵|軍)?(?:大)?戰(?:于|於)?(?P<p1>[^，。]*)'
             r'|(?:擊|邀擊|伏兵擊|追擊|討)(?P<e2>' + ENEMY_RE + r')(?:兵|軍|賊|船)?(?:[^，。于於]{0,8})?(?:于|於)?'
             r'(?P<p2>[^，。]*)|(?:大)?(?:敗|破)(?P<e3>' + ENEMY_RE + r')(?:兵|軍)?(?:于|於)(?P<p3>[^，。]*))')
WIN_RE = r'大敗之|擊敗之|敗之|大破之|擊破之|破之|走之|却之|斬[^，。]{0,10}級|殲之|擒[^，。]{0,8}|獲[^，。]{0,8}|大捷|克之|殺獲'


def battle(s, y):
    """A battle of Goryeo troops with an enemy: (key, who, places, province, won (True, False or None)), or None."""
    for clause in [s]:
        m = re.match(BATTLE_RE, clause)
        if not m or '曰' in m.group('who'):
            continue
        e = m.group('e1') or m.group('e2') or m.group('e3')
        k = enemy_key(e, y)
        if not k or k in ('LB',) and '王' not in m.group('who'):
            if k != 'LB':
                continue
        pl = m.group('p1') or m.group('p2') or m.group('p3') or ''
        pl = re.sub(r'(?:敗績|大敗|敗|大捷)$', '', pl)
        rest = clause[m.end():]
        if m.group('e3'):
            won = True
        elif re.search(LOSS_RE + r'|爲[^，。]{1,6}所敗', clause[m.end('who'):]):
            won = False
        elif re.search(WIN_RE, rest + pl):
            won = True
        else:
            won = None
        prov, places = split_places(pl)
        who = m.group('who')
        pm = re.match(r'^((?:慶尙|全羅|楊廣|忠淸|交州|西海|朔方|江陵|京畿)道|東界|北界|西北面|東北面)', who)
        if pm and not prov:
            prov = pm.group(1)
        return k, who, places, prov, won
    return None


REBEL_RE = (r'^(?P<who>[^，。]{2,16}?)(?:等)?(?P<verb>謀叛|謀逆|謀亂|謀反|作亂|叛|擧兵反|起兵)'
            r'(?P<rest>(?:，|伏誅|棄市|$).*)')
RANK_END = ('居士', '校尉', '軍吏', '大將軍', '將軍', '郞將', '別將', '散員', '隊正', '僧', '奴', '中郞將', '上將軍', '大匡', '佐丞',
            '大相', '元尹', '正匡', '侍中', '平章事', '帥', '守', '使', '令', '官', '監', '長', '主')
PUNISHED_RE = r'伏誅|誅之|斬之|討平|平之|擒之|捕斬|梟首|就擒|皆誅|殺之|討誅'


def rebellion(s, y):
    """(who in English, places, put down) of a rebellion at the start of a sentence, or None."""
    m = re.match(REBEL_RE, s)
    if not m:
        return None
    who = m.group('who')
    if re.search(r'曰|欲|恐|謂|若|將|如|聞|請|以|令|命|使|誣|告|爲|知|疑|罪', who):
        return None
    done = bool(re.search(PUNISHED_RE, m.group('rest')))
    verb = m.group('verb')
    pm = re.match(r'^(?P<pl>[^，。人民]{1,5}?(?:州|府|郡|縣|鎭|京|城|島))(?P<kind>人|民|吏民|軍|卒|賊|將校)?(?P<nm>.*)$', who)
    places = []
    if pm:
        places = [pm.group('pl')]
        rest = pm.group('nm')
        p = person(rest) if rest else None
        if p:
            return p[1], places, done, p[0], verb
        if pm.group('kind') and not rest:
            return ('The people' if pm.group('kind') in ('人', '民', '吏民') else 'The soldiers', places, done, None,
                    verb)
        return None
    who = re.sub(r'，?與[^，。]*$', '', who)
    places = [who[:j] for j in range(len(who) - 2, 1, -1) if who[:j] in PLACES][:1]    # 禿魯江萬戶朴儀
    p = person(who)
    if p and len(who) <= 10:
        return p[1], places, done, p[0], verb
    for r in sorted(RANK_END, key=len, reverse=True):
        if who.endswith(r) or r not in who:
            continue
        nm = who[who.rindex(r) + len(r):]
        if 2 <= len(nm) <= 3 and kr.hanja_rr(nm):
            return kr.hanja_rr(nm), places, done, nm, verb
    return None


def build(s):
    """(what, place) of fortress walls built: 城長州, 築X城, X城成."""
    m = re.match(r'^(?:命[^，。]{0,12})?(?:城|築城|築)([^，。]{1,6}?(?:州|鎭|縣|郡|戍))(?:城)?(?:，|$)', s)
    if m:
        return 'walls', m.group(1)
    m = re.match(r'^([^，。]{1,6}?)城成$', s)
    if m:
        return 'finished', m.group(1)
    return None


def capital(s):
    m = re.match(r'^(?:王)?(遷都|移都|還都|徙都)(?:于|於)?([^，。]{2,4}?)(?:，|$)', s)
    if not m:
        return None
    return m.group(1), m.group(2)


def temple(s):
    m = re.match(r'^(?:王)?(?:創|始創|新創|創建|始建|營)([^，。]{1,5}?寺)(?:，|$)', s) or \
        re.match(r'^([^，。]{1,5}?寺)(?:成|畢|告成)$', s)
    if not m:
        return None
    return m.group(1), s.endswith(('成', '畢'))


WHERE_RE = (r'^(京城|京都|王京|開京|京師|京畿|國[東西南北](?!郡)|(?:[^，。]{1,6}?(?:道|州|府|郡|縣|京|鎭)))'
            r'(?:[^，。]{0,4}?)')
NATURE = [
    (r'地震|地大震|地又震|地[一二三四五六七八九]震|地再震', 'disaster', 'earthquake', 'Earthquake'),
    (r'(?:大)?旱|不雨', 'disaster', 'drought', 'Drought'),
    (r'蝗|螟', 'disaster', 'locusts', 'Locusts'),
    (r'大水|水災|漂沒|水漲|洪水|海溢', 'disaster', 'flood', 'Flood'),
    (r'大疫|疫(?:癘|疾)?(?:大)?(?:行|作|起)|(?:多|民|人)疫死|疫死者|民疫|多疫|疾疫|飢疫|饑疫', 'epidemic', 'epidemic', 'Epidemic'),
    (r'(?:大)?饑|(?:大)?飢|民相食', 'disaster', 'famine', 'Famine'),
    (r'(?:隕|殞|降|早)霜(?:，)?(?:殺|害|傷)|霜(?:雹)?(?:殺|害|傷)', 'disaster', 'killing frost', 'Frost kills the crops'),
    (r'雹(?:[^，。]{0,4})?(?:殺|害|傷)|大雹', 'disaster', 'hail', 'Hail destroys the crops'),
    (r'(?:大|暴)風(?:[^，。]{0,4})?拔(?:木|樹)', 'disaster', 'a storm', 'A storm uproots trees'),
    (r'山崩|地陷|地裂', 'disaster', 'landslides', 'Landslides'),
]
COMET = r'彗星見|彗見|彗星出|有彗|彗孛|星孛|孛于|孛於|孛星見'
NOT_NATURE = r'祈雨|禱雨|雩|以旱|因旱|憫旱|憂旱|爲旱|旱甚|祈晴|日食|日有食|月食|禳|祈|禱|道場|祭'
PROVINCES = ('慶尙', '全羅', '楊廣', '忠淸', '交州', '西海', '朔方', '江陵', '京畿', '平壤')


def nature(s):
    """[(type, noun list, label nouns, where (hanja or None), eat, more (other places are named too))] of the disasters
    of a sentence (one record) and its comet."""
    if re.search(r'曰|報|奏|書|敎|詔|禳|祈|禱|道場|故也|盖以|蓋以|相仍', s):     # speech, rites, reasons
        return []
    out = []
    if re.search(COMET, s):
        out.append(('other', ['comet'], ['A comet is seen'], None, False, False))
    t = re.sub(NOT_NATURE, '', s)
    hits = [(typ, noun, alone) for rx, typ, noun, alone in NATURE if re.search(rx, t)]
    if not hits or len(s) > 40:
        return out
    if 'famine' in [h[1] for h in hits] and re.search(r'賑|發倉|發廩|振', s) and len(hits) == 1:
        pass
    s = LEAD_RE.sub('', s, count=1) or s                     # 六月東北界，蝗: the place after the date
    s = expand_short(s)
    # the subject is at the head of the clause of the first disaster word, with the clauses before it that only name
    # places (慶州、尙州、淸州，安東、密城地震); else at the head of the sentence (東北界，蝗; 定誅奇轍功臣，楊廣、全羅、
    # 慶尙道大旱 is read at 楊廣)
    cl = s.split('，')
    k = next((j for j, c in enumerate(cl) if any(re.search(rx, re.sub(NOT_NATURE, '', c)) for rx, *_ in NATURE)), 0)
    j = k
    while j > 0 and cl[j - 1] and all(x and (x in PROVINCE or place_key(x)) for x in cl[j - 1].split('、')):
        j -= 1
    first = min((m.start() for m in (re.search(rx, cl[k]) for rx, *_ in NATURE) if m), default=len(cl[k]))
    where = head_place('，'.join(cl[j:]))
    subj = '，'.join(cl[j:k] + [cl[k][:first]])
    if not where and k:
        where, subj = head_place(s), cl[0]
    # other places named with it: other provinces with a province (楊廣、全羅、慶尙道), other towns with a town (金、慶二州;
    # 慶州等處十九州); the towns of a province are in it (嶺南道廣平、河濱等十縣)
    more = False
    if where:
        rest = subj.replace(where, '', 1)
        if where in PROVINCE:
            more = any(PROVINCE_SHORT.get(x, x) != where for x in list(PROVINCE) + list(PROVINCE_SHORT) if x in rest)
        else:
            more = bool(re.search(r'[、及與]|等|餘(?:州|郡|縣)|[二三四五六七八九十](?:州|郡|縣)', rest))
    eat = bool(re.search(r'(?:人|民)(?:饑|飢)?相食', s))
    out.append((hits[0][0], [h[1] for h in hits], [h[2] for h in hits], where, eat, more))
    return out


SHORT_RE = re.compile(r'(?<![^，。、\s])((?:[^，。、\s]、)+)([^，。、\s])([二三四五六七八九十]?)(州|府|郡|縣)')


def expand_short(s):
    """The names a list shortens written out: 慶、尙、淸州 → 慶州、尙州、淸州; 金、慶二州 → 金州、慶州."""
    return SHORT_RE.sub(lambda m: '、'.join(c + m.group(4) for c in m.group(1).split('、')[:-1] + [m.group(2)]), s)


def head_place(s):
    """The place (a province, or a name PLACES knows) a clause begins with, or None."""
    if re.match(r'^(?:大旱|大水|大疫|大饑|大雹|地震|地大震)', s):
        return None
    if re.match(r'^時?(?:是|此|其)道', s):            # 時是道大饑: the province the sentence before names
        return '是道'
    short = '|'.join(PROVINCE_SHORT)
    m = re.match(r'^(' + short + r')(?:、(?:' + short + r'))+道', s)
    if m and m.group(0) not in PROVINCE:              # 交州、江陵道饑: provinces, not the town of Gyoju
        return PROVINCE_SHORT[m.group(1)]
    prov_re = '|'.join(sorted(PROVINCE, key=len, reverse=True))
    m = re.match(r'^((?:' + prov_re + r')|[^，。、]{1,6}?(?:州|府|郡|縣|京|鎭|界))', s)
    if not m:
        m = next((re.match('(' + s[:j] + ')', s) for j in (4, 3, 2) if s[:j] in PLACES), None)     # 耽羅大饑
    if not m:
        # 楊廣、全羅、慶尙道大旱; 賑慶尙、江陵、全羅道饑; 以慶尙道饑: the first province named
        m = re.match(r'^(?:遣使|命)?(?:賑|以)?((?:' + '|'.join(PROVINCE_SHORT) + r'))(?=[、，]|道)', s)
        if m:
            return PROVINCE_SHORT[m.group(1)]
    if m:
        w = m.group(1)
        if w in PROVINCE and w.endswith('道'):          # 慶尙道安東界: the county the province is followed by
            rest = s[len(w):]
            k = next((rest[:j] for j in (4, 3, 2) if rest[:j] in PLACES), None)
            if not k:
                c = re.match(r'^[^，。、]{1,3}?(?:州|府|郡|縣|鎭|界)', rest)
                k = place_key(c.group(0)) if c else None
            if k and k not in PROVINCE and k not in CAPITAL_NOW + CAPITAL_OLD:
                return k
        if w in PROVINCE or locate([w], None) or w in ('京城', '京都', '京師', '開京', '王京'):
            return '京城' if w == '王京' else w
    return None


def load_unihan():
    z = zipfile.ZipFile(io.BytesIO(fetch(UNIHAN, cache_key='unihan|zip', ext='.zip', min_gap=2.0)))
    kr.load(lines=z.read('Unihan_Readings.txt').decode('utf-8').splitlines())


# ---------------------------------------------------------------- places
# Goryeo names: (modern name, longitude, latitude, country). The sites are those of the
# towns and county seats of today that keep the names, or that the old names became; for a province (道, 界, 面) its
# middle, roughly.
PLACES = {
    # the capitals
    '京城': ('Kaesong', 126.55, 37.97, 'KP'), '開京': ('Kaesong', 126.55, 37.97, 'KP'),
    '松都': ('Kaesong', 126.55, 37.97, 'KP'), '松京': ('Kaesong', 126.55, 37.97, 'KP'),
    '開城': ('Kaesong', 126.55, 37.97, 'KP'), '松嶽': ('Kaesong', 126.55, 37.97, 'KP'),
    '京師': ('Kaesong', 126.55, 37.97, 'KP'), '京都': ('Kaesong', 126.55, 37.97, 'KP'),
    '西京': ('Pyongyang', 125.75, 39.02, 'KP'), '鎬京': ('Pyongyang', 125.75, 39.02, 'KP'),
    '平壤': ('Pyongyang', 125.75, 39.02, 'KP'), '西都': ('Pyongyang', 125.75, 39.02, 'KP'),
    '東京': ('Gyeongju', 129.21, 35.84, 'KR'), '慶州': ('Gyeongju', 129.21, 35.84, 'KR'),
    '雞林': ('Gyeongju', 129.21, 35.84, 'KR'), '雞林府': ('Gyeongju', 129.21, 35.84, 'KR'),
    '南京': ('Seoul', 126.98, 37.57, 'KR'), '漢陽': ('Seoul', 126.98, 37.57, 'KR'),
    '江華': ('Ganghwa', 126.49, 37.75, 'KR'), '江華府': ('Ganghwa', 126.49, 37.75, 'KR'),
    '江都': ('Ganghwa', 126.49, 37.75, 'KR'),
    # the north: the northern frontier (北界, 西北面) and the Khitan and Mongol wars
    '義州': ('Uiju', 124.53, 40.20, 'KP'), '興化鎭': ('Uiju', 124.62, 40.13, 'KP'),
    '龍州': ('Ryongchon', 124.43, 39.98, 'KP'), '靈州': ('Uiju', 124.53, 40.20, 'KP'),
    '鐵州': ('Cholsan', 124.73, 39.77, 'KP'), '宣州': ('Sonchon', 124.92, 39.80, 'KP'),
    '通州': ('Tongrim', 124.88, 39.87, 'KP'), '郭州': ('Kwaksan', 125.08, 39.68, 'KP'),
    '龜州': ('Kusong', 125.24, 39.98, 'KP'), '龜州城': ('Kusong', 125.24, 39.98, 'KP'),
    '泰州': ('Taechon', 125.40, 39.92, 'KP'), '安北府': ('Anju', 125.66, 39.62, 'KP'),
    '安北都護府': ('Anju', 125.66, 39.62, 'KP'), '安州': ('Anju', 125.66, 39.62, 'KP'),
    '咸新鎭': ('Uiju', 124.53, 40.20, 'KP'), '慈州': ('Jasan', 126.03, 39.38, 'KP'),
    '成州': ('Songchon', 126.23, 39.25, 'KP'), '肅州': ('Sukchon', 125.66, 39.41, 'KP'),
    '順州': ('Sunchon', 125.93, 39.43, 'KP'),
    '价州': ('Kaechon', 125.90, 39.70, 'KP'), '龍岡': ('Ryonggang', 125.40, 38.86, 'KP'),
    '龍岡縣': ('Ryonggang', 125.40, 38.86, 'KP'), '龍岡城': ('Ryonggang', 125.40, 38.86, 'KP'),
    '咸從': ('Kangso', 125.46, 38.97, 'KP'), '咸從縣': ('Kangso', 125.46, 38.97, 'KP'),
    '咸從城': ('Kangso', 125.46, 38.97, 'KP'), '三登': ('Kangdong', 126.10, 39.14, 'KP'),
    '三登城': ('Kangdong', 126.10, 39.14, 'KP'), '江東城': ('Kangdong', 126.10, 39.14, 'KP'),
    '黃州': ('Hwangju', 125.77, 38.66, 'KP'), '鳳州': ('Pongsan', 125.97, 38.49, 'KP'),
    '鐵島': ('Hwangju', 125.77, 38.66, 'KP'),
    '海州': ('Haeju', 125.71, 38.04, 'KP'), '安西都護府': ('Haeju', 125.71, 38.04, 'KP'),
    '延安府': ('Yonan', 126.16, 37.91, 'KP'), '白州': ('Paechon', 126.25, 37.98, 'KP'),
    '瓮津縣': ('Ongjin', 125.36, 37.93, 'KP'), '瓮津': ('Ongjin', 125.36, 37.93, 'KP'),
    '長淵縣': ('Changyon', 125.10, 38.25, 'KP'), '安岳': ('Anak', 125.50, 38.51, 'KP'),
    '信州': ('Sinchon', 125.48, 38.35, 'KP'), '豐州': ('Kwail', 125.08, 38.42, 'KP'),
    '文化': ('Sinchon', 125.45, 38.43, 'KP'), '遂安': ('Suan', 126.36, 38.72, 'KP'),
    '谷州': ('Koksan', 126.66, 38.78, 'KP'), '平州': ('Pyongsan', 126.38, 38.33, 'KP'),
    '牛峯縣': ('Kumchon', 126.48, 38.17, 'KP'), '洞州': ('Sohung', 126.20, 38.42, 'KP'),
    '昇天府': ('Kaepung', 126.48, 37.92, 'KP'), '海豐郡': ('Kaepung', 126.55, 37.88, 'KP'),
    '禮成江': ('Yesong River', 126.43, 37.85, 'KP'), '碧瀾渡': ('Yesong River', 126.43, 37.88, 'KP'),
    '長湍': ('Changdan', 126.80, 37.97, 'KP'),
    # the north-east (東界, 東北面)
    '和州': ('Kumya', 127.33, 39.55, 'KP'), '登州': ('Anbyon', 127.53, 39.03, 'KP'),
    '安邊': ('Anbyon', 127.53, 39.03, 'KP'), '安邊府': ('Anbyon', 127.53, 39.03, 'KP'),
    '安邊都護府': ('Anbyon', 127.53, 39.03, 'KP'), '鎭溟': ('Wonsan', 127.44, 39.15, 'KP'),
    '鎭溟城': ('Wonsan', 127.44, 39.15, 'KP'), '鎭溟倉': ('Wonsan', 127.44, 39.15, 'KP'),
    '長州': ('Chongpyong', 127.45, 39.79, 'KP'), '定州': ('Chongpyong', 127.40, 39.75, 'KP'),
    '咸州': ('Hamhung', 127.53, 39.92, 'KP'), '洪原': ('Hongwon', 127.95, 40.03, 'KP'),
    '北靑': ('Pukchong', 128.33, 40.25, 'KP'), '北靑州': ('Pukchong', 128.33, 40.25, 'KP'),
    '端州': ('Tanchon', 128.91, 40.46, 'KP'), '吉州': ('Kilju', 129.33, 40.96, 'KP'),
    '淮陽': ('Hoeyang', 127.62, 38.70, 'KP'), '淮陽府': ('Hoeyang', 127.62, 38.70, 'KP'),
    '交州': ('Hoeyang', 127.62, 38.70, 'KP'), '歙谷縣': ('Tongchon', 127.84, 38.83, 'KP'),
    '禿魯江': ('Kanggye', 126.60, 40.97, 'KP'), '金化縣': ('Gimhwa', 127.43, 38.24, 'KR'),
    '東州': ('Cheorwon', 127.21, 38.20, 'KR'),
    '春州': ('Chuncheon', 127.73, 37.88, 'KR'), '春州城': ('Chuncheon', 127.73, 37.88, 'KR'),
    # the east coast
    '襄州': ('Yangyang', 128.62, 38.08, 'KR'), '江陵': ('Gangneung', 128.90, 37.75, 'KR'),
    '江陵府': ('Gangneung', 128.90, 37.75, 'KR'), '溟州': ('Gangneung', 128.90, 37.75, 'KR'),
    '三陟': ('Samcheok', 129.17, 37.45, 'KR'), '三陟縣': ('Samcheok', 129.17, 37.45, 'KR'),
    '羽溪縣': ('Okgye', 129.05, 37.61, 'KR'), '蔚珍': ('Uljin', 129.40, 36.99, 'KR'),
    '蔚珍縣': ('Uljin', 129.40, 36.99, 'KR'), '平海': ('Pyeonghae', 129.45, 36.73, 'KR'),
    '平海郡': ('Pyeonghae', 129.45, 36.73, 'KR'), '平海府': ('Pyeonghae', 129.45, 36.73, 'KR'),
    '寧海': ('Yeonghae', 129.41, 36.53, 'KR'), '寧海府': ('Yeonghae', 129.41, 36.53, 'KR'),
    '盈德': ('Yeongdeok', 129.37, 36.41, 'KR'), '淸河': ('Cheongha', 129.34, 36.20, 'KR'),
    '淸河縣': ('Cheongha', 129.34, 36.20, 'KR'), '興海郡': ('Heunghae', 129.35, 36.11, 'KR'),
    '迎日': ('Pohang', 129.37, 36.02, 'KR'), '長鬐縣': ('Janggi', 129.48, 35.92, 'KR'),
    '杞溪': ('Gigye', 129.22, 36.06, 'KR'), '安康': ('Angang', 129.22, 35.99, 'KR'),
    '蔚州': ('Ulsan', 129.31, 35.54, 'KR'), '彦陽縣': ('Eonyang', 129.13, 35.56, 'KR'),
    '東萊': ('Dongnae', 129.08, 35.21, 'KR'), '東萊郡': ('Dongnae', 129.08, 35.21, 'KR'),
    '東萊縣': ('Dongnae', 129.08, 35.21, 'KR'), '梁州': ('Yangsan', 129.04, 35.34, 'KR'),
    '梁山縣': ('Yangsan', 129.04, 35.34, 'KR'), '武陵島': ('Ulleungdo', 130.86, 37.50, 'KR'),
    '于山國': ('Ulleungdo', 130.86, 37.50, 'KR'), '芋陵島': ('Ulleungdo', 130.86, 37.50, 'KR'),
    # the south-east (慶尙道)
    '金州': ('Gimhae', 128.88, 35.23, 'KR'), '金海府': ('Gimhae', 128.88, 35.23, 'KR'),
    '金海': ('Gimhae', 128.88, 35.23, 'KR'), '熊神縣': ('Ungcheon', 128.77, 35.10, 'KR'),
    '合浦': ('Masan', 128.57, 35.19, 'KR'), '合浦營': ('Masan', 128.57, 35.19, 'KR'),
    '義昌': ('Changwon', 128.68, 35.23, 'KR'), '會原': ('Masan', 128.57, 35.22, 'KR'),
    '巨濟': ('Geoje', 128.62, 34.88, 'KR'), '巨濟縣': ('Geoje', 128.62, 34.88, 'KR'),
    '固城': ('Goseong (South Gyeongsang)', 128.32, 34.97, 'KR'),
    '固城縣': ('Goseong (South Gyeongsang)', 128.32, 34.97, 'KR'), '泗州': ('Sacheon', 128.08, 35.07, 'KR'),
    '晉州': ('Jinju', 128.08, 35.18, 'KR'), '河東': ('Hadong', 127.75, 35.07, 'KR'),
    '河東郡': ('Hadong', 127.75, 35.07, 'KR'), '南海縣': ('Namhae', 127.89, 34.84, 'KR'),
    '岳陽縣': ('Hadong', 127.70, 35.16, 'KR'), '咸陽': ('Hamyang', 127.73, 35.52, 'KR'),
    '山陰': ('Sancheong', 127.87, 35.41, 'KR'), '丹溪縣': ('Sancheong', 127.99, 35.40, 'KR'),
    '居昌縣': ('Geochang', 127.91, 35.69, 'KR'), '冶爐縣': ('Hapcheon', 128.17, 35.73, 'KR'),
    '密城': ('Miryang', 128.75, 35.50, 'KR'), '密城郡': ('Miryang', 128.75, 35.50, 'KR'),
    '淸道郡': ('Cheongdo', 128.73, 35.65, 'KR'), '慶山': ('Gyeongsan', 128.74, 35.83, 'KR'),
    '大丘': ('Daegu', 128.60, 35.87, 'KR'), '花園': ('Daegu', 128.50, 35.80, 'KR'),
    '永州': ('Yeongcheon', 128.94, 35.97, 'KR'), '新寧': ('Sinnyeong', 128.79, 36.04, 'KR'),
    '義興': ('Gunwi', 128.71, 36.17, 'KR'), '義城': ('Uiseong', 128.70, 36.35, 'KR'),
    '安東': ('Andong', 128.73, 36.57, 'KR'), '安東府': ('Andong', 128.73, 36.57, 'KR'),
    '古昌郡': ('Andong', 128.73, 36.57, 'KR'), '禮安': ('Andong', 128.86, 36.70, 'KR'),
    '榮州': ('Yeongju', 128.62, 36.81, 'KR'), '順興': ('Yeongju', 128.58, 36.92, 'KR'),
    '甫州': ('Yecheon', 128.45, 36.65, 'KR'), '尙州': ('Sangju', 128.16, 36.41, 'KR'),
    '善州': ('Gumi', 128.29, 36.24, 'KR'), '仁同': ('Gumi', 128.42, 36.10, 'KR'),
    '京山': ('Seongju', 128.28, 35.92, 'KR'), '碧珍郡': ('Seongju', 128.28, 35.92, 'KR'),
    '金山': ('Gimcheon', 128.11, 36.14, 'KR'), '知禮': ('Gimcheon', 128.04, 35.99, 'KR'),
    '加恩縣': ('Mungyeong', 128.06, 36.65, 'KR'), '聞慶': ('Mungyeong', 128.19, 36.59, 'KR'),
    '康州': ('Jinju', 128.08, 35.18, 'KR'), '大良城': ('Hapcheon', 128.17, 35.57, 'KR'),
    '大耶城': ('Hapcheon', 128.17, 35.57, 'KR'), '高靈': ('Goryeong', 128.26, 35.73, 'KR'),
    # the south-west (全羅道)
    '全州': ('Jeonju', 127.15, 35.82, 'KR'), '南原': ('Namwon', 127.39, 35.42, 'KR'),
    '雲峯縣': ('Unbong', 127.53, 35.43, 'KR'), '求禮': ('Gurye', 127.46, 35.20, 'KR'),
    '求禮縣': ('Gurye', 127.46, 35.20, 'KR'), '順天': ('Suncheon', 127.49, 34.95, 'KR'),
    '順天府': ('Suncheon', 127.49, 34.95, 'KR'), '樂安': ('Nagan', 127.34, 34.91, 'KR'),
    '樂安郡': ('Nagan', 127.34, 34.91, 'KR'), '光陽': ('Gwangyang', 127.70, 34.94, 'KR'),
    '寶城': ('Boseong', 127.08, 34.77, 'KR'), '寶城郡': ('Boseong', 127.08, 34.77, 'KR'),
    '高興縣': ('Goheung', 127.28, 34.61, 'KR'), '長興': ('Jangheung', 126.91, 34.68, 'KR'),
    '長興府': ('Jangheung', 126.91, 34.68, 'KR'), '耽津': ('Gangjin', 126.77, 34.64, 'KR'),
    '耽津縣': ('Gangjin', 126.77, 34.64, 'KR'), '道康郡': ('Gangjin', 126.75, 34.60, 'KR'),
    '道康縣': ('Gangjin', 126.75, 34.60, 'KR'), '海南縣': ('Haenam', 126.60, 34.57, 'KR'),
    '珍島': ('Jindo', 126.26, 34.49, 'KR'), '羅州': ('Naju', 126.71, 35.02, 'KR'),
    '光州': ('Gwangju', 126.85, 35.16, 'KR'), '海陽': ('Gwangju', 126.85, 35.16, 'KR'),
    '和順縣': ('Hwasun', 126.99, 35.06, 'KR'), '綾城縣': ('Hwasun', 126.98, 34.98, 'KR'),
    '同福縣': ('Hwasun', 127.13, 35.07, 'KR'), '谷城': ('Gokseong', 127.29, 35.28, 'KR'),
    '靈光': ('Yeonggwang', 126.51, 35.28, 'KR'), '咸豐': ('Hampyeong', 126.52, 35.07, 'KR'),
    '長沙': ('Gochang', 126.62, 35.45, 'KR'), '興德': ('Gochang', 126.70, 35.53, 'KR'),
    '古阜': ('Jeongeup', 126.77, 35.68, 'KR'), '井邑縣': ('Jeongeup', 126.86, 35.57, 'KR'),
    '益州': ('Iksan', 126.96, 35.95, 'KR'), '咸悅縣': ('Iksan', 126.97, 36.07, 'KR'),
    '沃溝': ('Gunsan', 126.67, 35.92, 'KR'), '鎭浦': ('Gunsan', 126.70, 36.00, 'KR'),
    '臨陂': ('Gunsan', 126.86, 35.97, 'KR'), '錦州': ('Geumsan', 127.49, 36.11, 'KR'),
    '長水縣': ('Jangsu', 127.52, 35.65, 'KR'), '任實縣': ('Imsil', 127.28, 35.62, 'KR'),
    '茂朱': ('Muju', 127.66, 36.01, 'KR'), '濟州': ('Jeju', 126.53, 33.50, 'KR'),
    '耽羅': ('Jeju', 126.53, 33.50, 'KR'), '乇羅': ('Jeju', 126.53, 33.50, 'KR'),
    # the middle (楊廣道, 忠淸道)
    '公州': ('Gongju', 127.12, 36.46, 'KR'), '扶餘': ('Buyeo', 126.91, 36.28, 'KR'),
    '鴻山': ('Buyeo', 126.77, 36.21, 'KR'), '鴻山縣': ('Buyeo', 126.77, 36.21, 'KR'),
    '林州': ('Buyeo', 126.91, 36.21, 'KR'), '韓州': ('Seocheon', 126.79, 36.11, 'KR'),
    '定山': ('Cheongyang', 126.96, 36.41, 'KR'), '靑陽': ('Cheongyang', 126.80, 36.46, 'KR'),
    '連山': ('Nonsan', 127.10, 36.20, 'KR'), '尼山': ('Nonsan', 127.11, 36.27, 'KR'),
    '懷德': ('Daejeon', 127.43, 36.36, 'KR'), '沃州': ('Okcheon', 127.57, 36.31, 'KR'),
    '靑山': ('Okcheon', 127.80, 36.35, 'KR'), '永同縣': ('Yeongdong', 127.78, 36.17, 'KR'),
    '黃澗縣': ('Yeongdong', 127.91, 36.23, 'KR'), '淸州': ('Cheongju', 127.49, 36.64, 'KR'),
    '忠州': ('Chungju', 127.93, 36.99, 'KR'), '原州': ('Wonju', 127.92, 37.34, 'KR'),
    '堤州': ('Jecheon', 128.19, 37.13, 'KR'), '淸風郡': ('Jecheon', 128.17, 37.00, 'KR'),
    '丹陽': ('Danyang', 128.37, 36.98, 'KR'), '永春縣': ('Danyang', 128.48, 37.07, 'KR'),
    '寧越': ('Yeongwol', 128.46, 37.18, 'KR'), '酒泉': ('Yeongwol', 128.27, 37.27, 'KR'),
    '平昌': ('Pyeongchang', 128.39, 37.37, 'KR'), '橫川': ('Hoengseong', 127.98, 37.49, 'KR'),
    '洪川縣': ('Hongcheon', 127.89, 37.70, 'KR'), '楊口': ('Yanggu', 127.99, 38.11, 'KR'),
    '楊根城': ('Yangpyeong', 127.49, 37.49, 'KR'), '黃驪縣': ('Yeoju', 127.64, 37.30, 'KR'),
    '竹州': ('Anseong', 127.42, 37.06, 'KR'), '廣州': ('Gwangju (Gyeonggi)', 127.21, 37.48, 'KR'),
    '牙州': ('Asan', 126.98, 36.79, 'KR'), '溫水': ('Asan', 127.00, 36.78, 'KR'),
    '溫水郡': ('Asan', 127.00, 36.78, 'KR'), '溫水縣': ('Asan', 127.00, 36.78, 'KR'),
    '天安': ('Cheonan', 127.15, 36.81, 'KR'), '木州': ('Cheonan', 127.21, 36.78, 'KR'),
    '禮山': ('Yesan', 126.85, 36.68, 'KR'), '禮山縣': ('Yesan', 126.85, 36.68, 'KR'),
    '洪州': ('Hongseong', 126.66, 36.60, 'KR'), '結城': ('Hongseong', 126.55, 36.53, 'KR'),
    '瑞州': ('Seosan', 126.45, 36.78, 'KR'), '沔州': ('Dangjin', 126.66, 36.81, 'KR'),
    '新平縣': ('Dangjin', 126.77, 36.88, 'KR'), '保寧縣': ('Boryeong', 126.61, 36.33, 'KR'),
    '報寧縣': ('Boryeong', 126.61, 36.33, 'KR'), '庇仁縣': ('Seocheon', 126.61, 36.14, 'KR'),
    '平澤縣': ('Pyeongtaek', 127.11, 36.99, 'KR'), '水原': ('Suwon', 127.01, 37.27, 'KR'),
    '南陽': ('Hwaseong', 126.82, 37.21, 'KR'), '安山': ('Ansan', 126.83, 37.32, 'KR'),
    '仁州': ('Incheon', 126.70, 37.45, 'KR'), '富平': ('Incheon', 126.72, 37.50, 'KR'),
    '紫燕島': ('Yeongjongdo', 126.51, 37.49, 'KR'), '衿州': ('Seoul', 126.90, 37.46, 'KR'),
    '陽川縣': ('Seoul', 126.86, 37.55, 'KR'), '楊州': ('Yangju', 127.05, 37.79, 'KR'),
    '坡平縣': ('Paju', 126.84, 37.93, 'KR'), '通津': ('Gimpo', 126.60, 37.69, 'KR'),
    '喬桐': ('Gyodong', 126.27, 37.79, 'KR'), '喬桐縣': ('Gyodong', 126.27, 37.79, 'KR'),
    '窄梁': ('Ganghwa', 126.53, 37.68, 'KR'), '甲串': ('Ganghwa', 126.52, 37.73, 'KR'),
    '群山島': ('Gunsan', 126.42, 35.82, 'KR'), '智異山': ('Jirisan', 127.73, 35.34, 'KR'),
    '洪城': ('Hongseong', 126.66, 36.60, 'KR'), '新羅': ('Gyeongju', 129.21, 35.84, 'KR'),
    '杆城': ('Goseong (Gangwon)', 128.47, 38.38, 'KR'), '西江': ('Yesong River', 126.43, 37.88, 'KP'),
    '豐川': ('Kwail', 125.08, 38.42, 'KP'), '餘美縣': ('Haemi', 126.55, 36.71, 'KR'),
    '丑山島': ('Chuksan', 129.45, 36.51, 'KR'), '臨河縣': ('Andong', 128.85, 36.55, 'KR'),
    '椒島': ('Cho Island', 124.86, 38.53, 'KP'), '朗山': ('Iksan', 127.00, 36.06, 'KR'),
    '合德縣': ('Dangjin', 126.78, 36.79, 'KR'), '昌陵': ('Kaesong', 126.50, 37.97, 'KP'),
    '長澤縣': ('Jangheung', 126.95, 34.75, 'KR'), '保寧': ('Boryeong', 126.61, 36.33, 'KR'),
    # of the treatise of the Five Elements (tools/goryeosa_ohaeng.py)
    '江陽': ('Hapcheon', 128.16, 35.57, 'KR'), '漳州': ('Yeoncheon', 127.08, 38.09, 'KR'),
    '文州': ('Munchon', 127.36, 39.26, 'KP'), '麻田': ('Majeon (Yeoncheon)', 126.98, 38.03, 'KR'),
    '積城': ('Jeokseong (Paju)', 126.93, 37.96, 'KR'), '土山': ('Tosan', 126.74, 38.28, 'KP'),
    '平康': ('Pyonggang', 127.29, 38.42, 'KP'), '鹽州': ('Yonan', 126.16, 37.91, 'KP'),
}
# the provinces and frontier circuits, at their middle (roughly)
PROVINCE = {
    '慶尙道': ('Gyeongsang', 128.60, 35.90, 'KR'), '全羅道': ('Jeolla', 127.00, 35.30, 'KR'),
    '楊廣道': ('Yanggwang', 127.20, 37.00, 'KR'), '忠淸道': ('Chungcheong', 127.10, 36.50, 'KR'),
    '交州道': ('Gyoju', 127.90, 37.90, 'KR'), '西海道': ('Seohae', 125.70, 38.40, 'KP'),
    '江陵道': ('Gangneung', 128.90, 37.75, 'KR'), '朔方道': ('Sakbang', 127.50, 39.00, 'KP'),
    '東界': ('Donggye', 127.50, 39.30, 'KP'), '東北面': ('Dongbuk-myeon', 127.50, 39.50, 'KP'),
    '北界': ('Bukgye', 125.50, 39.80, 'KP'), '西北面': ('Seobuk-myeon', 125.50, 39.80, 'KP'),
    '京畿': ('Gyeonggi', 126.55, 37.97, 'KP'), '慶尙全羅道': ('Gyeongsang', 128.00, 35.50, 'KR'),
    '全羅、慶尙道': ('Gyeongsang', 128.00, 35.50, 'KR'), '江陵府屬縣': ('Gangneung', 128.90, 37.75, 'KR'),
    '西北界': ('Bukgye', 125.50, 39.80, 'KP'), '東北界': ('Donggye', 127.50, 39.30, 'KP'),
    '嶺南道': ('Gyeongsang', 128.60, 35.90, 'KR'),
    '西北路': ('Bukgye', 125.50, 39.80, 'KP'), '東北路': ('Donggye', 127.50, 39.30, 'KP'),
}
# a province by the first part of its name, in lists (楊廣、全羅、慶尙道)
PROVINCE_SHORT = {k[:-1]: k for k in PROVINCE if k.endswith('道') and len(k) == 3}
PROVINCE_EN = {'東界': 'the Eastern Frontier (Donggye)', '北界': 'the Northern Frontier (Bukgye)',
               '西北界': 'the Northern Frontier (Bukgye)', '東北界': 'the Eastern Frontier (Donggye)',
               '嶺南道': 'Yeongnam (Gyeongsang province)',
               '西北路': 'the Northern Frontier (Bukgye)', '東北路': 'the Eastern Frontier (Donggye)',
               '東北面': 'the Northeastern Frontier (Dongbungmyeon)', '西北面': 'the Northwestern Frontier (Seobungmyeon)',
               '慶尙全羅道': 'Gyeongsang and Jeolla provinces', '全羅、慶尙道': 'Jeolla and Gyeongsang provinces',
               '江陵府屬縣': 'the counties of Gangneung', '京畿': 'the capital province (Gyeonggi)'}


def prov_en(prov):
    return PROVINCE_EN.get(prov) or f'{PROVINCE[prov][0]} province'


CAPITAL_NOW = ('京城', '京都', '京師', '王京')      # the capital of the time (Ganghwa in 1232-1270)
CAPITAL_OLD = ('開京', '松都', '松京')             # Gaegyeong by its name
PLACE_READING = {'金化': 'Gimhwa', '金海': 'Gimhae', '金浦': 'Gimpo', '金堤': 'Gimje', '金山': 'Gimsan',
                 '智異山': 'Jirisan'}           # names read otherwise than their characters


def place_name(nm, y=None):
    """English of a Goryeo place name: the Revised Romanization, without 府, 郡 and 縣 (金州 → Geumju, 順天府 →
    Suncheon, 龜州城 → Guju Fortress), and the modern name after it where it differs (Geumju (Gimhae)); the
    capital by its year."""
    key = place_key(nm)
    for c in (nm, key):
        if c in CAPITAL_NOW + CAPITAL_OLD:
            if y and 1232 <= y <= 1270:
                return 'the capital, Ganghwa' if c in CAPITAL_NOW else 'Gaegyeong, the old capital'
            return 'the capital, Gaegyeong'
    if key and key != nm and len(nm) > len(key) + 1 and not re.fullmatch(re.escape(key) + r'(?:城|山城|府|郡|縣)', nm):
        nm = key
    core = re.sub(r'(?:府|郡|縣)$', '', nm) if len(nm) > 2 else nm
    suffix = ''
    if core.endswith('山城') and len(core) > 3:
        core, suffix = core[:-2], ' Mountain Fortress'
    elif core.endswith('城') and len(core) > 2:
        core, suffix = core[:-1], ' Fortress'
    rr = PLACE_READING.get(core) or kr.hanja_rr(core)
    if not rr:
        return None
    en = rr + suffix
    hit = PLACES.get(nm) or (PLACES.get(key) if key else None)
    if hit and hit[0]:                                # 江陽郡 → Gangyang (Hapcheon); 麻田 → Majeon (Yeoncheon)
        base, _, note = hit[0].partition(' (')
        note = note[:-1] if note.endswith(')') else note
        if norm(base) != norm(rr):
            en += f' ({base}, {note})' if note else f' ({base})'
        elif note:
            en += f' ({note})'
    return en


def norm(s):
    return re.sub(r'[^a-z]', '', s.lower())


def locate(names, prov):
    """(English, lon, lat, country, the name placed) of the first of some place names whose site is known (or of a
    known place its name begins or ends with: 晉州岳陽縣, 金州管內熊神縣勿島), else of the province, else None."""
    for nm in names:
        hit = place_key(nm)
        if hit:
            return PLACES[hit] + (hit,)
    if prov and prov in PROVINCE:
        return PROVINCE[prov] + (prov,)
    return None


def place_key(nm):
    """The name of PLACES a place name is, or begins or ends with (晉州岳陽縣 → 岳陽縣, 喬桐甲山倉 → 喬桐, 西京城 →
    西京), or None."""
    if nm in PLACES:
        return nm
    for x in (re.sub(r'(?:山城|城|府|郡|縣)$', '', nm), nm + '縣', nm + '郡'):
        if x in PLACES:
            return x
    parts = [x for x in re.split(r'(?<=[州府郡縣鎭島])|管內', nm) if x]
    for x in reversed(parts):
        if x in PLACES:
            return x
    for j in range(len(nm) - 1, 1, -1):
        for x in (nm[:j], re.sub(r'(?:府|郡|縣)$', '', nm[:j])):
            if x in PLACES:
                return x
    return None


def capital_at(y):
    if 1232 <= y <= 1270:
        return ('Ganghwa', 126.49, 37.75, 'KR', '江華')
    return ('Kaesong', 126.55, 37.97, 'KP', '開京')


def month_en(month):
    if not month:
        return ''
    leap = month.startswith('閏')
    n = month.lstrip('閏').rstrip('月')
    n = 1 if n == '正' else cnum(n)
    ords = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth',
            'eleventh', 'twelfth']
    return f'the {"intercalary " if leap else ""}{ords[n - 1]} month'


def reign_en(king, num, y):
    name = KINGS[king][0]
    if king in BIOGRAPHY_BASE:
        return (f'the biography of {name} ({king}), {"the year of his accession" if not num else f"his year {num}"} '
                f'({y})')
    if num:
        return f'the annals of King {name} ({king}世家), the year {num} of his reign ({y})'
    return f'the annals of King {name} ({king}世家), the year of his accession ({y})'


def quote(s):
    s = re.sub(r'<[^>]*>', '', s)
    return s if len(s) <= 300 else s[:300] + '…'


def piece(sent, words):
    """The sentence of a run of sentences (a quotation the text leaves open runs on) that has some words, or the
    whole run when no one sentence has them."""
    for p in re.split(r'(?<=。)', sent):
        p = p.lstrip('」』 ')
        if words in p:
            return p
    return sent


def records(rows):
    """The records of the rules: dicts with y, t, s, l, names (place names), prov, vol, king, num, month, sent."""
    out = []
    for n, (vol, king, y, num, month, sent) in enumerate(rows):
        c = clean(sent)
        if not c or len(c) > 160:
            continue
        base = dict(y=y, vol=vol, king=king, num=num, month=month, sent=sent, s=1, prov=None, names=[])
        r = raid(c, y)
        if r:
            k, vi, names, prov, cnt, unit, rest = r
            single = k == 'LB'
            if '甄萱' in c[:4]:
                subj, single = 'Gyeon Hwon of Later Baekje', True
            elif cnt and unit and count_en(cnt) and number_of(cnt) >= 2:
                subj = f'{count_en(cnt)} {EN[k][1]} {UNIT_EN[unit]}'
                single = False
            else:
                subj = EN[k][0]
            verb = VERBS[vi][2 if single else 1]
            pl = [place_name(n, y) for n in names]
            pl = [x for x in pl if x]
            where = join_en(pl) if pl else (prov_en(prov) if prov in PROVINCE else '')
            if not where:
                continue
            outcome = outcome_en(rest, vi, not single)
            if re.search(r', (?:Gaegyeong|Ganghwa|the old capital)$', where) and outcome.startswith((' and', ' but')):
                where += ','
            label = f'{subj[:1].upper() + subj[1:]} {verb} {where}{outcome}'
            out.append(dict(base, t='war', l=label, names=names, prov=prov, enemy=k))
            continue
        b = battle(c, y)
        if b:
            k, who, names, prov, won = b
            pr = person(who)
            under = f' under {pr[1]}' if pr else ''
            pl = [x for x in (place_name(n, y) for n in names) if x]
            at = f' at {join_en(pl)}' if pl else (f' in {prov_en(prov)}' if prov in PROVINCE else '')
            if won is True:
                label = f'Goryeo troops{under} defeat {EN[k][0]}{at}'
            elif won is False:
                label = f'{EN[k][0][:1].upper() + EN[k][0][1:]} defeat the Goryeo troops{under}{at}'
            else:
                label = f'Goryeo troops{under} fight {EN[k][0]}{at}'
            out.append(dict(base, t='battle', l=label, names=names, prov=prov, enemy=k))
            continue
        rb = rebellion(c, y)
        if rb:
            who_en, names, done, _, verb = rb
            pl = [x for x in (place_name(n, y) for n in names) if x]
            act = ('plots rebellion' if verb.startswith('謀') else 'rebels' if verb == '叛' else 'rises in rebellion')
            label = f'{who_en}{" of " + pl[0] if pl and not who_en.startswith("The") else ""} {act}'
            if who_en.startswith('The'):
                label = f'{who_en} of {pl[0] if pl else "Goryeo"} rebel'
            if done:
                label += ' and is put to death' if not who_en.startswith('The') else ' and are put down'
            out.append(dict(base, t='revolt', l=label, names=names))
            continue
        bd = build(c)
        if bd:
            kind, nm = bd
            en = place_name(nm, y)
            if en:
                label = f'Goryeo builds the walls of {en}' if kind == 'walls' else f'The walls of {en} are finished'
                out.append(dict(base, t='founding', l=label, names=[nm]))
            continue
        cp = capital(c)
        if cp:
            verb, nm = cp
            en = place_name(nm, y)
            if en:
                label = (f'The court of Goryeo returns to {en}' if verb == '還都' else
                         f'Goryeo moves its capital to {en}')
                out.append(dict(base, t='politics', l=label, names=[nm], s=2))
            continue
        tp = temple(c)
        if tp:
            nm, done = tp
            core = re.sub(r'^(?:重修|西京)', '', nm)[:-1]
            en = kr.hanja_rr(core)
            if en:
                where = ['西京'] if nm.startswith('西京') else []
                label = (f'The temple of {en}sa is finished' if done else f'Goryeo founds the temple of {en}sa')
                if nm.startswith('重修'):
                    label = f'The temple of {en}sa is rebuilt'
                out.append(dict(base, t='religion', l=label, names=where))
            continue
        for typ, nouns, alones, where, eat, more in nature(c):
            if where == '是道':
                before = rows[n - 1][5] if n else ''
                hits = sorted((before.rfind(k), PROVINCE_SHORT.get(k, k)) for k in list(PROVINCE) + list(PROVINCE_SHORT)
                              if k in before and PROVINCE_SHORT.get(k, k) in PROVINCE)
                if not hits:
                    continue                    # the province is not known: no record rather than one at the capital
                where = ref = hits[-1][1]
            else:
                ref = None
            pl = place_name(where, y) if where else None
            if where in PROVINCE:
                pl = prov_en(where)
            at = f' in {pl}' if pl else ' in Goryeo'
            if pl and more:
                at += ' and elsewhere'
            if len(nouns) == 1:
                label = alones[0] + at
            else:
                phrase = ', '.join(nouns[:-1]) + ' and ' + nouns[-1]
                label = phrase[:1].upper() + phrase[1:] + at
            if eat:
                label += '; people eat one another'
            out.append(dict(base, t=typ, l=label, names=[where] if where and where not in PROVINCE else [],
                            prov=where if where in PROVINCE else None, nouns=nouns, ref=ref))
    return out


def fold_repeats(recs):
    """One record for a disaster or comet told several times in a year at one place (a drought of several months)."""
    groups, order = {}, []
    for r in recs:
        if r['t'] in ('disaster', 'epidemic') or (r['t'] == 'other' and 'comet' in r['l']):
            key = (r['y'], r['l'])
            if key in groups:
                groups[key]['again'].append(r)
                continue
            r['again'] = []
            groups[key] = r
        order.append(r)
    return order


KOREA = (33.0, 43.5, 124.0, 131.0)
WARLIKE = {'war', 'battle', 'revolt', 'violence', 'state'}
NATURE_WORDS = {'earthquake': r'earthquake', 'drought': r'drought', 'locust': r'locust', 'flood': r'flood',
                'epidemic': r'epidemic|plague|pestilence', 'famine': r'famine', 'frost': r'frost', 'hail': r'hail',
                'storm': r'storm', 'landslide': r'landslide', 'comet': r'comet'}


def load_known(data):
    """{year: [(label, type)]} of our events in and around Korea, 900 to 1400 (comets anywhere)."""
    known = collections.defaultdict(list)
    if not data:
        return known
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < 900 or int(m.group(1)) > 1400:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []) + block.get('ongoing', []):
            if re.match(r'tp1n\d+x\d+$', str(e.get('i', ''))):     # ours, from an earlier run
                continue
            y, la, lo = e.get('y'), e.get('la'), e.get('lo')
            if y is None or not (900 <= y <= 1400):
                continue
            lab = e.get('l', '')
            if re.search(r'comet', lab, re.I) or (la is not None and lo is not None and
                                                  KOREA[0] <= la <= KOREA[1] and KOREA[2] <= lo <= KOREA[3]):
                known[y].append((lab, e.get('t', '')))
    return known


def near(known, y):
    return [x for yy in (y - 1, y, y + 1) for x in known.get(yy, ())]


def known_as(r, known):
    """The label of one of our events that tells a record already, or None."""
    lab, t, y = r['l'], r['t'], r['y']
    if r.get('dup'):
        return next((l for l, _ in near(known, y) if re.search(r['dup'], l)), None)
    if t == 'ruler':
        nm = norm(r['name'])
        return next((l for l, tt in near(known, y) if re.search(r'\b' + re.escape(r['name']) + r'\b', l) and (
            tt == 'ruler' or re.search(r'king|ruler|throne|reign|crown|ascend|succe', l, re.I))), None) \
            if len(nm) > 1 else None
    if t in ('disaster', 'epidemic', 'other'):
        words = [w for k, w in NATURE_WORDS.items() if k in lab.lower()]
        return next((l for l, _ in known.get(y, ()) if any(re.search(w, l, re.I) for w in words) and
                     (t != 'other' or 'comet' in l.lower()) and (t == 'other' or not re.search(
                         r'Japan|Kyushu|China|Liao|Song|Jin\b', l))), None)
    keys = [re.sub(r' \(.*\)$| Fortress$| Mountain Fortress$', '', w).lower() for w in r.get('pl_en', [])]
    keys = [k for k in keys if len(k) >= 4]
    for l, tt in near(known, y):
        if any(re.search(r'\b' + re.escape(k), l.lower()) for k in keys) and (
                tt in WARLIKE or tt == t or t in ('founding', 'religion')):
            return l
    return None


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else None
    out_path = (args[args.index('--out') + 1] if '--out' in args
                else os.path.join(TOOLS, 'curated', 'added', 'goryeosa.json'))
    verbose = '--verbose' in args
    load_unihan()
    log = []
    rows = list(dated_sentences(log))
    for x in log:
        print(x, file=sys.stderr)

    # the accessions
    recs = []
    for core, (name, y, words, iy) in KINGS.items():
        if core == '太祖':
            continue
        cand = [r for r in rows if r[1] == core]
        if core in ACCESSION_LATER:
            hit = next((r for r in cand if r[2] == y and ACCESSION_LATER[core] in r[5]), None)
        else:
            hit = next((r for r in cand if words in r[5]), None)
        if not hit:
            raise SystemExit(f'{core}: the annals do not tell the accession ({words})')
        vol, _, hy, num, month, sent = hit
        sent = piece(sent, ACCESSION_LATER.get(core) or words)
        when = month_en(month)
        d = (f'Recorded in the Goryeo-sa (高麗史), {reign_en(core, num if hy == y and num else None, y)}'
             f'{", " + when if when else ""}: 「{quote(sent)}」.')
        recs.append(dict(y=y, t='ruler', s=2, l=f'{name} becomes king of Goryeo', d=d, vol=vol, king=core, name=name,
                         names=[], prov=None, hand=True))

    hand_words = collections.defaultdict(list)
    for h in HAND:
        hand_words[h[0]].extend(h[1].split('…'))
    rule_rows = [r for r in rows if not any(w in r[5] for w in hand_words[r[2]])]
    for r in fold_repeats(records(rule_rows)):
        ps = [p.lstrip('」』 ') for p in re.split(r'(?<=。)|(?<=」)', r['sent'])]
        ps = [p for p in ps if p.strip('」』 ')]
        if len(ps) > 1:
            for p in ps:
                if any(x['l'] == r['l'] for x in records([(r['vol'], r['king'], r['y'], r['num'], r['month'], p)])):
                    r['sent'] = p
                    break
        when = month_en(r['month'])
        d = (f'Recorded in the Goryeo-sa (高麗史), {reign_en(r["king"], r["num"], r["y"])}'
             f'{", " + when if when else ""}: 「{quote(r["sent"])}」.')
        if r.get('ref'):
            d += f' "This province" (是道) is {prov_en(r["ref"])} ({r["ref"]}), which the sentence before names.'
        if r.get('again'):
            n = len(r['again'])
            d += f' The annals tell of it {"once" if n == 1 else f"{n} times"} more that year.'
        r['d'] = d
        recs.append(r)

    # the hand-translated events
    for y, words, t, s, at, dup, label in HAND:
        w1, _, w2 = words.partition('…')
        w2 = w2 or w1
        hit = [r for r in rows if r[2] == y and w1 in r[5]]
        if not hit:
            raise SystemExit(f'HAND: the annals of {y} do not have {w1}')
        vol, king, _, num, month, sent = hit[0]
        i = rows.index(hit[0])
        sent = piece(sent, w1)
        text = sent
        if w2 not in sent:
            j = next((k for k in range(i, min(i + 30, len(rows))) if w2 in rows[k][5]), None)
            if j is None:
                raise SystemExit(f'HAND: the annals of {y} do not have {w2} after {w1}')
            text = sent + '…' + rows[j][5]
        when = month_en(month)
        d = (f'Recorded in the Goryeo-sa (高麗史), {reign_en(king, num, y)}{", " + when if when else ""}: '
             f'「{quote(text)}」.')
        if at is None:
            d += f' The map puts it at {capital_at(y)[0]}, the capital then.'
        rec = dict(y=y, t=t, s=s, l=label, d=d, vol=vol, king=king, names=[at] if isinstance(at, str) else [],
                   prov=None, dup=dup, hand=True)
        if isinstance(at, tuple):
            rec['fixed'] = at + (at[0],)
        recs.append(rec)

    known = load_known(data)
    final, dropped, unplaced = [], collections.Counter(), 0
    for r in recs:
        spot = r.get('fixed') or (locate(r['names'], r.get('prov')) if (r['names'] or r.get('prov')) else None)
        if spot and spot[4] in CAPITAL_NOW and 1232 <= r['y'] <= 1270:
            spot = capital_at(r['y'])
        r['pl_en'] = [x for x in (place_name(n, r['y']) for n in r['names']) if x]
        if r['t'] in ('war', 'battle') and not spot and not r.get('hand'):
            unplaced += 1
            if verbose:
                print(f'no site: {r["y"]} {r["l"]}', file=sys.stderr)
            continue
        match = known_as(r, known)
        if match:
            dropped[r['t']] += 1
            if verbose:
                print(f'known: {r["y"]} {r["l"]}  <=  {match}', file=sys.stderr)
            continue
        r['spot'] = spot
        final.append(r)
    print(f'{len(recs)} records; {unplaced} raids and battles left out for want of a site; {len(final)} not in our '
          f'events (left out as known: {dict(dropped)})', file=sys.stderr)

    events = []
    final.sort(key=lambda r: (r['y'], 0 if r['t'] == 'ruler' else 1))
    for n, r in enumerate(final, 1):
        d = r['d']
        spot = r['spot']
        if not spot:
            spot = capital_at(r['y'])
            if r['names']:
                d += f' The map puts it at {spot[0]}, for want of the site.'
            elif not r.get('hand'):
                d += f' The annals name no place; the map puts it at {spot[0]}, the capital then.'
        en, lon, lat, cc, _ = spot
        king = r['king']
        srcn = (f'Goryeo-sa, biography of {KINGS[king][0]}' if king in BIOGRAPHY_BASE else
                f'Goryeo-sa, annals of King {KINGS[king][0]}')
        events.append({'i': f'tp1n{r["y"]}x{n}', 'l': r['l'], 'y': r['y'], 't': r['t'], 's': r['s'],
                       'src': page_url(vol_title(r['vol'])), 'srcn': srcn, 'ds': 'public domain', 'd': d,
                       'lo': lon, 'la': lat, 'loc': en, 'ap': 1, 'mc': cc})
    obj = {'source': ('Goryeo-sa (高麗史), the annals (世家) and the biographies of U and Chang (列傳 卷一百三十三–'
                      '一百三十七), the text of Wikisource (public domain), ' + page_url(BOOK) + ', with the Korean '
                      'readings of the Unicode Han Database (Unihan), as tools/goryeosa.py reads them'),
           'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    print(f'wrote {len(events)} events to {out_path}: ' +
          ', '.join(f'{k} {v}' for k, v in collections.Counter(e['t'] for e in events).most_common()), file=sys.stderr)
    if kr.MISSING:
        print('characters without a Korean reading: ' + ''.join(sorted(kr.MISSING)), file=sys.stderr)


# Events the rules do not read (narrative, or more than a sentence), translated by hand: (year, words of the annals of
# that year that tell it (the first … the last), type, importance, place (a name of PLACES, a tuple (English, lon,
# lat, country), or None for the capital of the time), a regular expression of the labels of our events that already
# tell it, label). The sentences of these words are not read by the rules.
HAND = [
    (919, '定都于松嶽之陽', 'politics', 2, '開京', r'Songak|capital.*(?:Kaesong|Gaegyeong)|(?:Kaesong|Gaegyeong).*capital',
     'Taejo makes the south side of Mount Songak (Gaegyeong, now Kaesong) the capital of Goryeo and builds its '
     'palaces'),
    (958, '始置科擧', 'politics', 2, '開京', r'examination|gwageo',
     'Goryeo holds its first civil service examination (gwageo), set by the Hanlin scholar Shuang Ji'),
    (1011, '契丹主入京城', 'war', 2, '開京', r'Khitan.*(?:capital|Kaesong|Gaegyeong)|Kaesong|Gaegyeong',
     'The Khitan emperor enters Gaegyeong and burns the royal ancestral shrine, the palaces and the houses of the '
     'people'),
    (1019, '丹兵過龜州', 'battle', 2, '龜州', r'Gwiju|Kwiju|Kuju|Guju',
     'Battle of Gwiju: Gang Gam-chan crushes the Khitan army as it passes Guju; only a few thousand of it get home'),
    (1029, '開京羅城成', 'founding', 2, '開京', r'outer wall|Naseong|walls of (?:Kaesong|Gaegyeong)',
     'The outer walls of Gaegyeong are finished, twenty-one years after they were begun'),
    (1067, '興王寺成', 'religion', 2, '開京', r'Heungwang',
     'The temple of Heungwangsa, of 2,800 bays, is finished by Gaegyeong after twelve years of building'),
    (1107, '尹瓘擊女眞，大破之', 'war', 2, '咸州', r'Yun Gwan|Jurchen',
     'Yun Gwan defeats the Jurchen and walls four towns on the land he takes from them, the first of the Nine '
     'Fortresses'),
    (1109, '弘正等始自吉州', 'war', 1, '吉州', r'[Nn]ine [Ff]ortresses|Yun Gwan',
     'Goryeo gives the Nine Fortresses back to the Jurchen and takes their arms and stores away, from Gilju first'),
    (1126, '壬戌，焚宮闕', 'revolt', 2, '開京', r'Yi Ja-?gyeom|Cheok Jun',
     'Yi Ja-gyeom and Cheok Jun-gyeong crush a plot of King Injong\'s men against them, burn the palace of '
     'Gaegyeong and take the king into their keeping'),
    (1135, '以西京反', 'revolt', 2, '西京', r'Myocheong|Myo Cheong',
     'The monk Myocheong and Yu Cham rise in rebellion at Seogyeong (Pyongyang)'),
    (1136, '金富軾會諸軍，攻西京', 'battle', 2, '西京', r'Myocheong|Kim Bu-?sik|Seogyeong',
     'Kim Bu-sik takes Seogyeong (Pyongyang) and ends the rising of Myocheong; Jo Gwang burns himself to death'),
    (1219, '合兵，圍江東城', 'battle', 2, '江東城', r'Gangdong|Kangdong',
     'Goryeo troops under Jo Chung and Kim Chwi-ryeo, with Mongol and Dongzhen troops, besiege Gangdong Fortress, '
     'and the Khitan invaders in it surrender'),
    (1232, '入御江華客館', 'politics', 2, '江華', r'(?:capital|court).*Ganghwa|Ganghwa.*(?:capital|court)',
     'King Gojong and the court of Goryeo move to Ganghwa Island to hold out against the Mongols'),
    (1232, '西京人聞之曰', 'revolt', 1, '西京', r'Seogyeong|Pyongyang',
     'The people of Seogyeong (Pyongyang) rebel, fearing that the Mongols will destroy their city as they '
     'destroyed Pyeongju'),
    (1238, '燒黃龍寺塔', 'war', 2, '東京', r'Hwangnyong',
     'The Mongols reach Donggyeong (Gyeongju) and burn the nine-storey pagoda of Hwangnyongsa'),
    (1254, '無慮二十萬六千八百餘人', 'war', 2, None, r'206,?800',
     'In this year the Mongols carry off more than 206,800 people from Goryeo and kill more than can be counted'),
    (1258, '誅崔竩', 'violence', 2, '江華', r'Choe ?Ui',
     'Yu Gyeong and Kim Jun kill Choe Ui and give power back to the king, ending the rule of the Choe house'),
    (1258, '蒙古置雙城摠管府于和州', 'state', 2, '和州', r'Ssangseong|Ssangsong',
     'The Mongols set up the Ssangseong commandery at Hwaju (now Kumya) to rule the north-east of Goryeo'),
    (1270, '王還舊京', 'politics', 2, '開京', r'(?:return|back).*(?:Gaegyeong|Kaesong)',
     'King Wonjong returns to Gaegyeong; the court leaves Ganghwa after thirty-eight years'),
    (1270, '領三別抄叛', 'revolt', 2, '江華', r'Sambyeolcho',
     'Bae Jung-son and the Sambyeolcho rise against the peace with the Mongols and make Wang On, Marquis Seunghwa, '
     'their king'),
    (1270, '三別抄入據珍島', 'war', 1, '珍島', r'Jindo',
     'The Sambyeolcho seize Jindo Island and raid the counties around it'),
    (1273, '金方慶與忻都、茶丘等', 'battle', 2, '耽羅', r'Sambyeolcho|Tamna',
     'Kim Bang-gyeong, Xindu and Hong Da-gu land on Tamna (Jeju) with 160 ships and more than 10,000 men and crush '
     'the last of the Sambyeolcho'),
    (1290, '哈丹兵數萬，陷和、登二州', 'war', 2, '和州', r'Qadan|Kadan|Hadan',
     'Qadan, a Mongol prince in revolt against the Yuan, invades Goryeo with tens of thousands of men and takes Hwaju '
     'and Deungju'),
    (1290, '王避兵于江華', 'politics', 1, '江華', r'Ganghwa',
     'King Chungnyeol takes refuge on Ganghwa from the army of Qadan'),
    (1356, '謀反伏誅，親黨皆逃', 'violence', 2, '開京', r'Gi Cheol|Ki Chol',
     'King Gongmin has Gi Cheol, brother of the Yuan empress, Gwon Gyeom and No Chaek put to death for plotting '
     'against him'),
    (1356, '東北面兵馬使柳仁雨陷雙城', 'war', 2, '和州', r'Ssangseong|Ssangsong',
     'Yu In-u takes Ssangseong: Goryeo recovers the north-east from the Mongol commandery that had held it since 1258'),
    (1359, '丁亥，賊陷西京', 'war', 2, '西京', r'Seogyeong|Pyongyang',
     'The Red Turbans take Seogyeong (Pyongyang)'),
    (1361, '王及公主奉太后南狩', 'politics', 1, '開京', r'(?:flee|flight).*(?:Andong|south)',
     'As the Red Turbans draw near, King Gongmin, the queen and the queen mother flee south across the Imjin'),
    (1362, '奮擊先登，大破之', 'battle', 2, '開京', r'(?:recaptur|retak|regain|liberat).*(?:capital|Kaesong|Gaegyeong)',
     'Goryeo generals with 200,000 men take Gaegyeong back from the Red Turbans; Yi Seong-gye is first over the '
     'walls, and the annals count more than 100,000 of the enemy killed'),
    (1364, '崔濡以元兵一萬，奉德興君', 'war', 2, '義州', r'Deokheung|Choe Yu',
     'Choe Yu crosses the Yalu with 10,000 Yuan troops to put Deokheung-gun on the throne of Goryeo, and besieges '
     'Uiju'),
    (1370, '進襲遼城，急攻拔之', 'war', 2, ('Liaoyang', 123.17, 41.27, 'CN'), r'Liaoyang|Liaodong|Dongnyeong',
     'Yi Seong-gye and Ji Yong-su cross the Yalu on a bridge of boats and take the city of Liaoyang'),
    (1383, '我太祖大破胡拔都于吉州', 'battle', 2, '吉州', r'Hu Badu|Kilju|Gilju',
     'Yi Seong-gye defeats the raiders of Hu Badu at Gilju'),
    (1392, '殺守侍中鄭夢周', 'violence', 2, '開京', r'Jeong Mong-?ju|Chong Mong-?ju',
     'Jo Yeong-gyu and others kill the chancellor Jeong Mong-ju at Gaegyeong'),
]


if __name__ == '__main__':
    if '--dump' in sys.argv:
        lg = []
        for row in dated_sentences(lg):
            print(*row)
    else:
        main()
