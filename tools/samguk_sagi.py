#!/usr/bin/env python3
"""Events of the Three Kingdoms of Korea, AD 300 to 935, from the annals of the Samguk sagi.

Our events had about 280 for Korea between 300 and 935, most of them accessions of kings, births and deaths and
buildings. The Samguk sagi (三國史記, History of the Three Kingdoms), which Kim Busik compiled for the king of Goryeo
in 1145 from the older Korean histories and the Chinese ones, gives year by year, in its annals (本紀), what the
kingdoms of Silla (卷一–十二), Goguryeo (卷十三–二十二) and Baekje (卷二十三–二十八) did: wars and raids, sieges,
battles, fortresses built, capitals moved, rebellions, droughts, floods, locusts, epidemics, famines, frosts,
earthquakes, comets, temples founded.

    python3 tools/samguk_sagi.py [--data data]

reads the annals and the year tables (年表, 卷二十九–三十一) from Wikisource (https://zh.wikisource.org/wiki/三國史記,
the text in the public domain; the pages are read as /wiki/TITLE?action=raw, which robots.txt allows, and kept in
tools/cache; 卷二十八 only exists there as the proofread pages of a scan, Page:三國史記(玉山書院本) 卷第二十八.pdf/1–25)
and the Sino-Korean readings of the Unicode Han Database (tools/korean_rr.py) for the names, and writes:

  - the accession of each king (the year tables give the first year of every reign, so the year N of a king in the
    annals is a year AD; where the annals put a king's death in another year than the tables, the tables are
    followed and the description says so);
  - the clauses of the formulas this tool reads (RULES: raids, attacks, sieges, fortresses taken, battles,
    fortresses built, capitals moved, rebellions, disasters and comets) and a list of others translated by hand
    (HAND).

It begins in AD 300 for Goguryeo (King Micheon), 346 for Baekje (King Geunchogo) and 356 for Silla (King Naemul):
the annals' earlier centuries, with their long reigns, are not taken as history by most historians, and the
earliest kings these annals and the Chinese histories both know are about these. It leaves out eclipses, the
embassies and tributes (several a year), appointments, amnesties, hunts and the omens (white rainbows, strange
births). The disasters of one entry are one record (大水，山崩 → Flood and landslides). The names are the Revised
Romanization of their Sino-Korean readings (Silla, Baekje, Geumseong), the Chinese states, people and places are in
pinyin (pypinyin, pip install pypinyin), and the English is this tool's. A place in PLACES (fortresses, provinces
and towns whose site is known) is put there; anything else at the capital of the kingdom concerned (the one
attacked, for a raid), and every record is marked approximate. The same raid or battle in the annals of two
kingdoms (the same year, kingdoms, month and place) is one record that cites both, and the records of the rules
that tell an event of HAND are folded into it. An event our events of that year or the year before or after
already tell (the same king, battle or place; for HAND, the expression given with it) is left out (--data DIR, the
data directory; --verbose prints what is left out and why).

Writes tools/curated/added/samguk_sagi.json ('tp1g…'), or the file given with --out.
"""
import collections
import io
import json
import os
import re
import sys
import urllib.parse
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fetch  # noqa: E402
import korean_rr as kr  # noqa: E402

TOOLS = os.path.dirname(os.path.abspath(__file__))
BOOK = '三國史記'
WS = 'https://zh.wikisource.org/wiki/'
SCAN28 = 'Page:三國史記(玉山書院本) 卷第二十八.pdf/'
UNIHAN = 'https://www.unicode.org/Public/UCD/latest/ucd/Unihan.zip'
KINGDOMS = {'S': ('Silla', range(3, 13), 356), 'G': ('Goguryeo', range(14, 23), 300),
            'B': ('Baekje', range(24, 29), 346)}
NUM = '一二三四五六七八九'


def page_url(title):
    return WS + urllib.parse.quote(title.replace(' ', '_'), safe='/()')


def get(title):
    return fetch(page_url(title) + '?action=raw', cache_key='samguk|' + title, ext='.txt',
                 min_gap=12.0).decode('utf-8')


def cnum(s):
    """二十三 → 23; 元 → 1."""
    if s == '元':
        return 1
    total, cur = 0, 0
    for ch in s:
        if ch == '十':
            total += (cur or 1) * 10
            cur = 0
        elif ch == '百':
            total += (cur or 1) * 100
            cur = 0
        else:
            cur = NUM.index(ch) + 1
    return total + cur


def strip_markup(s):
    """The text without the wiki markup, notes and editorial templates ({{校|wrong|right}} keeps the right one)."""
    s = s.replace('-{', '').replace('}-', '')
    s = re.sub(r'<ref[^>/]*/>', '', s)
    s = re.sub(r'<ref[^>]*>.*?</ref>', '', s, flags=re.S)
    for _ in range(3):
        s = re.sub(r'\{\{\*\|[^{}]*\}\}', '', s)
        s = re.sub(r'\{\{校\|([^|{}]*)\|([^|{}]*)\}\}', r'\2', s)
        s = re.sub(r'\{\{[^{}]*\}\}', '', s)
    s = re.sub(r"'''?", '', s)
    s = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', s)
    s = re.sub(r'</?(?:u|span|div|small|big|sup|sub)[^>]*>', '', s)
    s = re.sub(r'<pages[^>]*/>', '', s)
    return s


def orig_year_numbers(s):
    """{edited year number: number of the woodblock print} from notes like 八<ref name="九">原本「九」</ref>年."""
    s = s.replace('-{', '').replace('}-', '')
    named = {m.group(1).strip(' "'): m.group(2) for m in
             re.finditer(r'<ref name\s*=\s*"?([^">/]+)"?\s*>原本「([元一二三四五六七八九十]+)」</ref>', s)}
    out = []
    for m in re.finditer(r'(?:^|\n)[\s\u3000]*([元一二三四五六七八九十]+)(<ref[^>]*?(?:/>|>.*?</ref>))年', s, re.S):
        ref = m.group(2)
        o = re.search(r'原本「([元一二三四五六七八九十]+)」', ref)
        if o:
            out.append((m.group(1), o.group(1)))
        else:
            n = re.search(r'name\s*=\s*"?([^">/]+?)"?\s*/?>', ref)
            if n and n.group(1).strip() in named:
                out.append((m.group(1), named[n.group(1).strip()]))
    return out


def annal_text(vol):
    if vol == 28:
        pages = []
        for i in range(1, 26):
            t = get(SCAN28 + str(i))
            t = re.sub(r'<noinclude>.*?</noinclude>', '', t, flags=re.S)
            pages.append(t)
        text = '\n'.join(pages)
        return '== 義慈王 ==\n' + text[text.find('　義慈王'):]
    text = get(f'{BOOK}/卷{vol:02d}')
    i = text.find('{{header')
    if i >= 0:
        depth, j = 0, i
        while j < len(text):
            if text.startswith('{{', j):
                depth += 1
                j += 2
            elif text.startswith('}}', j):
                depth -= 1
                j += 2
                if depth == 0:
                    break
            else:
                j += 1
        text = text[j:]
    return text


KING_SUFFIX = re.compile(r'(?:尼師今|尼斯今|麻立干|大王|王)(?:上|下)?$')
VARIANT = str.maketrans({'炤': '昭', '照': '昭', '祗': '祇', '真': '眞', '羙': '美', '峰': '烽', '盖': '蓋', '乆': '久',
                         '厼': '尒', '沈': '枕', '寳': '寶', '觧': '解', '温': '溫', '咨': '咨'})
KING_ALIAS = {'太宗': '武烈', '太宗武烈': '武烈', '開土': '廣開土', '景泰': '景德', '建武': '榮留', '文咨': '文咨明'}


def king_core(name):
    n = name.strip()
    for _ in range(2):
        n = KING_SUFFIX.sub('', n)
    n = n.translate(VARIANT)
    return KING_ALIAS.get(n, n)


def parse_annals(vol, text):
    """[(king, year number, paragraph, original year number or None)]; year number 0 for a king's first paragraph."""
    origs = dict(orig_year_numbers(text))
    out = []
    king = None
    for para in re.split(r'\n\s*\n|\n(?===)|\n(?=\u3000)', text):
        raw = para
        p = strip_markup(para).strip().lstrip('\u3000').strip()
        m = re.match(r'^==\s*(.+?)\s*==\s*(.*)$', p, re.S)
        if m:
            head = re.sub(r'\s+', '', m.group(1))
            if head in ('註釋', '注釋', '注释', '參考文獻'):
                king = None
                continue
            king = king_core(head)
            p = m.group(2).strip().lstrip('\u3000').strip()
            if not p:
                continue
        p = re.sub(r'\s*\n\s*', '', p)
        if not p or p.startswith('論曰') or re.match(r'^三國史記', p):
            continue
        m = re.match(r'^((?:[一-鿿]{1,4}?)(?:尼師今|尼斯今|麻立干|大王|王))(?:立|，諱|，|。)', p)
        if m and re.search(r'^[^。]{0,20}(?:立|諱)', p) and not re.match(r'^(?:元|[' + NUM + '十]+)年', p):
            k = king_core(m.group(1))
            if k and (king is None or k != king):
                king = k
        m = re.match(r'^(元|[' + NUM + '十]+)年[，、。]?', p)
        if m:
            orig = None
            rm = re.match(r'^[\s\u3000]*([元一二三四五六七八九十]+)<ref', raw.strip('\n'))
            if rm and rm.group(1) in origs:
                orig = cnum(origs[rm.group(1)])
            out.append((king, cnum(m.group(1)), p[m.end():], orig))
        else:
            out.append((king, 0, p, None))
    return out


GZ = [('甲乙丙丁戊己庚辛壬癸'[i % 10] + '子丑寅卯辰巳午未申酉戌亥'[i % 12]) for i in range(60)]


def year_tables():
    """{kingdom: [(king core, first year AD, year of death or None)]} from the year tables, 57 BC to AD 936."""
    rows = []
    for vol in (29, 30, 31):
        s = get(f'{BOOK}/卷{vol}')
        for tr in re.findall(r'<tr>(.*?)</tr>', s, re.S):
            cells = []
            for td in re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S):
                ps = [re.sub(r'<[^>]+>', '', x).replace('&nbsp;', '').strip()
                      for x in re.findall(r'<p>(.*?)</p>', td, re.S)]
                cells.append([x for x in ps if x])
            if cells and cells[0] and cells[0][0] in GZ:
                rows.append(cells)
    y, prev = -57, None
    years = []
    for c in rows:
        gz = c[0][0]
        if prev is not None and GZ.index(gz) != (GZ.index(prev) + 1) % 60:
            raise SystemExit(f'year tables: the sixty-year cycle breaks at {y} ({prev}, {gz})')
        years.append((y, c))
        prev = gz
        y += 1
        if y == 0:
            y = 1
    if years[-1][0] != 936:
        raise SystemExit(f'year tables: they end in {years[-1][0]}, not 936')
    out = {}
    for k, col in (('S', 2), ('G', 3), ('B', 4)):
        reigns = []
        for y, c in years:
            cell = c[col] if len(c) > col else []
            for i, x in enumerate(cell):
                m = re.match(r'^(.+?)薨', x)
                who = m.group(1)[:-1] if m and m.group(1).endswith('王') and len(m.group(1)) > 2 else (m and m.group(1))
                if m and reigns and reigns[-1][2] is None and king_core(who)[:2] == reigns[-1][0][:2]:
                    reigns[-1][2] = y
                m = re.match(r'^(.+?王|.+?尼師今|.+?麻立干)(?:[一-鿿]{0,2})即位', x)
                if not m and i + 1 < len(cell) and cell[i + 1] == '元年':
                    m = re.match(r'^(.+?王)[一-鿿]{0,2}$', x)     # 文武王武 / 元年
                if m:
                    if reigns and reigns[-1][2] is None:
                        reigns[-1][2] = y
                    reigns.append([king_core(m.group(1)), y, None])
        out[k] = reigns
    return out


def king_dies(p):
    """Whether a paragraph tells the death of its king (王薨, 遂薨), not of another (聞聖德王薨, 前國王薨)."""
    return bool(re.search(r'(?:^|[，。])(?:王|遂|乃)[^，。「」]{0,6}薨', p))


# Tang era names of the paragraphs after the fall of Goguryeo: first year AD
ERAS = {'顯慶': 656, '龍朔': 661, '麟德': 664, '乾封': 666, '總章': 668, '摠章': 668, '咸亨': 670, '上元': 674,
        '儀鳳': 676, '調露': 679, '永隆': 680, '開耀': 681, '永淳': 682, '垂拱': 685}
# year numbers of the annals that are misprinted: (king, number, words of the paragraph): number
YEAR_FIX = {('寶藏', 10, '唐募河南'): 20}


def gz_year(gz, after):
    """The first year AD from `after` on whose name in the sixty-year cycle is gz (AD 4 was 甲子)."""
    y = after
    while GZ[(y - 4) % 60] != gz:
        y += 1
    return y


def dated_paragraphs(log):
    """[(kingdom, king core, year AD, kind, paragraph, note, volume, year of the reign or None)] of the annals from
    each kingdom's first year; kind is 'first' for the paragraph that opens a reign (whose events after a season or
    month are of the first year), 'year' for one that opens a year, 'more' for one that goes on with the year
    before. The year of the reign is None for a paragraph dated by an era name or the sixty-year cycle."""
    tables = year_tables()
    out = []
    for k, (kname, vols, start) in KINGDOMS.items():
        reigns = {r[0]: r for r in tables[k]}
        king, last_n, last_y, last_num = None, 0, None, None
        missing = []
        for vol in vols:
            for kg, n, p, orig in parse_annals(vol, annal_text(vol)):
                kg = kg or king
                if kg != king:
                    king, last_n, last_y, last_num = kg, 0, None, None
                if kg not in reigns:
                    if kg not in missing:
                        missing.append(kg)
                    continue
                _, first, death = reigns[kg]
                note, kind, num = '', 'year', None
                era = re.match(r'^至?(' + '|'.join(ERAS) + r')(元|[' + NUM + '十]+)年', p)
                gz = re.match(r'^(?:至?[^，。]{0,6}?)(' + '|'.join(GZ) + ')', p)
                if n and n >= last_n:
                    y, num = first + n - 1, n
                    if death and king_dies(p) and y != death:
                        if orig and first + orig - 1 == death:
                            note = f'the year {orig} of the reign in the woodblock print, which Wikisource reads {n}'
                        else:
                            note = (f'the annals have the year {n} of the reign ({y}), the year tables the death of '
                                    f'the king in {death}')
                        log.append(f'{kname} {kg} year {n}: {y} → {death} ({note})')
                        y, num = death, death - first + 1
                    elif death and y > death:
                        log.append(f'{kname} {kg} year {n} = {y} is after the king died ({death}): left out')
                        continue
                    last_n = n
                elif n:
                    fix = next((v for (kk, nn, w), v in YEAR_FIX.items() if kk == kg and nn == n and w in p), None)
                    if fix:
                        y, last_n, num = first + fix - 1, fix, fix
                        note = f'the annals misprint the year {fix} of the reign as {n}'
                    elif gz and last_y:
                        y = gz_year(gz.group(1), last_y)
                    else:
                        log.append(f'{kname} {kg}: year {n} after year {last_n}, left out: {p[:30]}')
                        continue
                elif last_y is None:
                    y, kind, num = first, 'first', 1
                elif era:
                    y = ERAS[era.group(1)] + cnum(era.group(2)) - 1
                elif gz and last_y:
                    y = gz_year(gz.group(1), last_y)
                else:
                    y, kind, num = last_y, 'more', last_num
                last_y, last_num = y, num
                if y < start:
                    continue
                out.append((k, kg, y, kind, p, note, vol, num))
        if missing:
            log.append(f'{kname}: kings not in the year tables (their paragraphs left out): {", ".join(missing)}')
    return out


# ---------------------------------------------------------------- clauses
SEASON = '春夏秋冬'
MONTHS = ['正', '二', '三', '四', '五', '六', '七', '八', '九', '十', '十一', '十二']
MONTH_RE = r'閏?(?:正|十二|十一|十|[一二三四五六七八九])月'
SEASON_EN = {'春': 'spring', '夏': 'summer', '秋': 'autumn', '冬': 'winter'}
ORD = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth', 'eleventh',
       'twelfth']
STEMS = '甲乙丙丁戊己庚辛壬癸'
BRANCHES = '子丑寅卯辰巳午未申酉戌亥'


def month_en(season, month):
    if month:
        leap = month.startswith('閏')
        n = month.strip('閏月')
        k = 1 if n == '正' else cnum(n)
        return ('the intercalary ' if leap else 'the ') + ORD[k - 1] + ' month'
    return 'the ' + SEASON_EN[season] if season else ''


def clauses(p, kind):
    """[(season, month, clause)] of a paragraph, the quoted speech taken out; a paragraph that opens a reign gives
    only the clauses after its first season or month. Stops where the paragraph turns to another year."""
    p = re.sub(r'「[^「」]*(?:「[^「」]*」[^「」]*)*」', '「」', p)
    p = re.sub(r'『[^『』]*』', '『』', p)
    out = []
    season = month = None
    started = kind != 'first'
    for sent in re.split(r'[。！？]', p):
        sent = sent.strip('\u3000 ，、;；:：')
        if not sent:
            continue
        pieces = re.split(r'(?:^|，)(?=(?:[春夏秋冬](?:' + MONTH_RE + r')?|' + MONTH_RE +
                          r')(?:[^，]{0,4}?(?:朔|晦|日))?[，、]?)', sent)
        for piece in pieces:
            piece = piece.strip('\u3000 ，、')
            if not piece:
                continue
            m = re.match(r'^([春夏秋冬])?(' + MONTH_RE + r')?((?:[' + STEMS + '][' + BRANCHES +
                         r'])?(?:朔|晦)?(?:[一二三四五六七八九十]+日)?)[，、]?', piece)
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    season = m.group(1)
                    month = m.group(2)
                else:
                    month = m.group(2)
                piece = piece[m.end():].strip('，、')
                started = True
            if re.match(r'^(?:時，)?(?:' + '|'.join(ERAS) + r')?(?:元|[一二三四五六七八九十]+)年', piece):
                return out
            if started and piece:
                out.append((season, month, piece))
    return out


# ---------------------------------------------------------------- names and places
OWN = {'S': 'Silla', 'G': 'Goguryeo', 'B': 'Baekje'}
POLITY = {'後百濟': 'LB', '高句麗': 'G', '句麗': 'G', '高麗': 'GR', '新羅': 'S', '百濟': 'B', '倭國': 'W', '倭': 'W',
          '靺鞨': 'M', '加耶': 'GY', '伽耶': 'GY', '加良': 'GY', '加羅': 'GY', '大唐': 'T', '唐': 'T', '隋': 'SU',
          '契丹': 'K', '穢貊': 'YE', '穢': 'YE', '濊': 'YE', '渤海': 'BH', '于山國': 'US', '耽羅國': 'TM',
          '耽羅': 'TM', '樂浪': 'LL', '帶方': 'DF', '玄菟': 'XT', '後燕': 'Y', '前燕': 'Y', '北燕': 'Y', '燕': 'Y',
          '魏': 'WEI', '肅愼': 'SS', '扶餘': 'BY', '突厥': 'TU', '泰封': 'TB', '摩震': 'TB'}
SHORT = {'麗': 'G', '羅': 'S', '濟': 'B'}       # 麗兵, 羅人, 唐、羅軍
EN = {'S': 'Silla', 'G': 'Goguryeo', 'B': 'Baekje', 'LB': 'Later Baekje', 'W': 'the Wa', 'M': 'the Mohe',
      'GY': 'Gaya', 'T': 'Tang', 'SU': 'Sui', 'K': 'the Khitan', 'YE': 'the Ye', 'BH': 'Balhae', 'US': 'Usan',
      'TM': 'Tamna', 'LL': 'Lelang', 'DF': 'Daifang', 'XT': 'Xuantu', 'Y': 'Yan', 'WEI': 'Northern Wei',
      'GR': 'Goryeo', 'SS': 'the Sushen', 'BY': 'Buyeo', 'TU': 'the Turks', 'TB': 'Taebong'}
PLURAL = {'W', 'M', 'K', 'YE', 'SS', 'TU'}
POL_ALT = '|'.join(sorted(POLITY, key=len, reverse=True))


def pol_key(name, y):
    k = POLITY.get(name) or SHORT.get(name)
    if k == 'GR' and y < 900:
        k = 'G'
    return k


def pol_en(k, y):
    if k == 'Y':
        return 'Former Yan' if y < 375 else ('Later Yan' if y < 407 else 'Northern Yan')
    return EN[k]


# capitals: kingdom: [(from year, name, lon, lat, modern country)]
CAPITALS = {
    'S': [(0, 'Geumseong', 129.21, 35.84, 'KR')],
    'G': [(0, 'Gungnae', 126.18, 41.13, 'CN'), (427, 'Pyongyang', 125.75, 39.02, 'KP')],
    'B': [(0, 'Wiryeseong', 127.11, 37.52, 'KR'), (475, 'Ungjin', 127.12, 36.46, 'KR'),
          (538, 'Sabi', 126.91, 36.28, 'KR')],
    'GY': [(0, 'Goryeong', 128.26, 35.73, 'KR')],
    'LB': [(0, 'Wansan', 127.15, 35.82, 'KR')],
    'GR': [(0, 'Songak', 126.55, 37.97, 'KP')],
    'T': [(0, "Chang'an", 108.94, 34.26, 'CN')],
    'SU': [(0, 'Daxing', 108.94, 34.26, 'CN')],
    'Y': [(0, 'Longcheng', 120.45, 41.57, 'CN')],
    'WEI': [(0, 'Pingcheng', 113.30, 40.08, 'CN'), (494, 'Luoyang', 112.45, 34.62, 'CN')],
    'K': [(0, 'the land of the Khitan', 119.0, 43.5, 'CN')],
    'LL': [(0, 'Lelang', 125.75, 39.00, 'KP')],
    'DF': [(0, 'Daifang', 125.75, 38.50, 'KP')],
    'XT': [(0, 'Xuantu', 123.95, 41.88, 'CN')],
    'US': [(0, 'Ulleungdo', 130.87, 37.50, 'KR')],
    'TM': [(0, 'Jeju', 126.53, 33.50, 'KR')],
}


def capital(k, y):
    if k not in CAPITALS:
        return None
    return [c for c in CAPITALS[k] if c[0] <= y][-1]


# places whose site is known (approximately): name in the annals: (English, lon, lat, country[, kingdoms whose
# annals mean it, years])
PLACES = {
    '金城': ('Geumseong', 129.21, 35.84, 'KR', 'S'),
    '月城': ('Wolseong', 129.23, 35.83, 'KR'),
    '明活城': ('Myeonghwal Fortress', 129.27, 35.84, 'KR'),
    '南山城': ('Namsan Fortress', 129.23, 35.77, 'KR', 'S'),
    '富山城': ('Busan Fortress', 129.08, 35.85, 'KR', 'S'),
    '西兄山城': ('Seohyeongsan Fortress', 129.18, 35.85, 'KR'),
    '北兄山城': ('Bukhyeongsan Fortress', 129.22, 36.01, 'KR'),
    '獐山城': ('Jangsan Fortress', 128.74, 35.83, 'KR'),
    '悉直': ('Siljik', 129.17, 37.45, 'KR'), '悉直城': ('Siljik Fortress', 129.17, 37.45, 'KR'),
    '悉直州': ('Siljik', 129.17, 37.45, 'KR'),
    '何瑟羅': ('Haseulla', 128.90, 37.75, 'KR'), '何瑟羅州': ('Haseulla', 128.90, 37.75, 'KR'),
    '何瑟羅城': ('Haseulla Fortress', 128.90, 37.75, 'KR'), '溟州': ('Myeongju', 128.90, 37.75, 'KR'),
    '歃良': ('Sapryang', 129.04, 35.34, 'KR'), '歃良州': ('Sapryang', 129.04, 35.34, 'KR'),
    '歃良城': ('Sapryang Fortress', 129.04, 35.34, 'KR'), '良州': ('Yangju', 129.04, 35.34, 'KR'),
    '沙伐': ('Sabeol', 128.16, 36.41, 'KR'), '沙伐州': ('Sabeol', 128.16, 36.41, 'KR'),
    '沙伐郡': ('Sabeol County', 128.16, 36.41, 'KR'), '尙州': ('Sangju', 128.16, 36.41, 'KR'),
    '甘文州': ('Gammun', 128.08, 36.14, 'KR'),
    '一善': ('Ilseon', 128.30, 36.24, 'KR'), '一善郡': ('Ilseon County', 128.30, 36.24, 'KR'),
    '一善州': ('Ilseon', 128.30, 36.24, 'KR'),
    '三年山城': ('Samnyeonsan Fortress', 127.73, 36.49, 'KR'),
    '管山城': ('Gwansan Fortress', 127.57, 36.30, 'KR'),
    '國原': ('Gugwon', 127.93, 36.97, 'KR'), '國原城': ('Gugwon Fortress', 127.93, 36.97, 'KR'),
    '中原京': ('Jungwon', 127.93, 36.97, 'KR'),
    '北原': ('Bugwon', 127.92, 37.34, 'KR'), '北原京': ('Bugwon', 127.92, 37.34, 'KR'),
    '西原': ('Seowon', 127.49, 36.64, 'KR'), '西原京': ('Seowon', 127.49, 36.64, 'KR'),
    '南原': ('Namwon', 127.39, 35.42, 'KR'), '南原京': ('Namwon', 127.39, 35.42, 'KR'),
    '金官': ('Geumgwan', 128.89, 35.23, 'KR'), '金官國': ('Geumgwan Gaya', 128.89, 35.23, 'KR'),
    '金海': ('Gimhae', 128.89, 35.23, 'KR'),
    '漢山': ('Hansan', 127.19, 37.48, 'KR'), '漢山州': ('Hansan', 127.19, 37.48, 'KR'),
    '南漢山': ('Namhansan', 127.19, 37.48, 'KR'), '南漢山城': ('Namhansan Fortress', 127.19, 37.48, 'KR'),
    '漢州': ('Hanju', 127.19, 37.48, 'KR'),
    '北漢山': ('Bukhansan', 126.98, 37.66, 'KR'), '北漢山城': ('Bukhansan Fortress', 126.98, 37.66, 'KR'),
    '北漢山州': ('Bukhansan', 126.98, 37.66, 'KR'),
    '牛首州': ('Usu', 127.73, 37.88, 'KR'), '牛頭州': ('Udu', 127.73, 37.88, 'KR'),
    '朔州': ('Sakju', 127.73, 37.88, 'KR'),
    '比列忽': ('Biyeolhol', 127.53, 38.99, 'KP'), '比列忽州': ('Biyeolhol', 127.53, 38.99, 'KP'),
    '達句伐': ('Dalgubeol', 128.60, 35.87, 'KR'),
    '菁州': ('Cheongju', 128.08, 35.18, 'KR'), '康州': ('Gangju', 128.08, 35.18, 'KR'),
    '熊川州': ('Ungcheon', 127.12, 36.46, 'KR'), '熊州': ('Ungju', 127.12, 36.46, 'KR'),
    '熊津': ('Ungjin', 127.12, 36.46, 'KR'), '熊津城': ('Ungjin Fortress', 127.12, 36.46, 'KR'),
    '熊川': ('Ungcheon', 127.12, 36.46, 'KR', 'B'),
    '完山': ('Wansan', 127.15, 35.82, 'KR'), '完山州': ('Wansan', 127.15, 35.82, 'KR'),
    '全州': ('Jeonju', 127.15, 35.82, 'KR'),
    '武珍州': ('Mujin', 126.85, 35.16, 'KR'), '武州': ('Muju', 126.85, 35.16, 'KR'),
    '淸海鎭': ('Cheonghae garrison', 126.75, 34.33, 'KR'), '淸海': ('Cheonghae', 126.75, 34.33, 'KR'),
    '穴口鎭': ('Hyeolgu garrison', 126.49, 37.75, 'KR'),
    '黨項城': ('Danghang Fortress', 126.82, 37.21, 'KR'), '唐城': ('Dangseong', 126.82, 37.21, 'KR'),
    '七重城': ('Chiljung Fortress', 126.92, 37.93, 'KR'),
    '大耶城': ('Daeya Fortress', 128.16, 35.57, 'KR'), '大耶州': ('Daeya', 128.16, 35.57, 'KR'),
    '黃山': ('Hwangsan', 127.21, 36.21, 'KR'),
    '伎伐浦': ('Gibeolpo', 126.69, 36.01, 'KR'), '白江': ('the Baek River', 126.75, 36.02, 'KR'),
    '任存城': ('Imjon Fortress', 126.80, 36.60, 'KR'), '加林城': ('Garim Fortress', 126.92, 36.22, 'KR'),
    '泗沘': ('Sabi', 126.91, 36.28, 'KR'), '泗沘城': ('Sabi Fortress', 126.91, 36.28, 'KR'),
    '所夫里': ('Sobuli', 126.91, 36.28, 'KR'), '泗沘河': ('the Sabi River', 126.91, 36.28, 'KR'),
    '漢城': ('Hanseong', 127.11, 37.52, 'KR', 'SB', (0, 475)),
    '慰禮城': ('Wiryeseong', 127.11, 37.52, 'KR'),
    '買肖城': ('Maeso Fortress', 127.05, 37.79, 'KR'),
    '平壤': ('Pyongyang', 125.75, 39.02, 'KP'), '平壤城': ('Pyongyang Fortress', 125.75, 39.02, 'KP'),
    '長安城': ('Jangan Fortress', 125.75, 39.02, 'KP', 'G'),
    '國內城': ('Gungnae Fortress', 126.18, 41.13, 'CN'), '丸都城': ('Hwando Fortress', 126.14, 41.15, 'CN'),
    '丸都': ('Hwando', 126.14, 41.15, 'CN'),
    '遼東城': ('Liaodong Fortress', 123.17, 41.27, 'CN'), '遼東': ('Liaodong', 123.17, 41.27, 'CN'),
    '新城': ('Xincheng', 123.95, 41.88, 'CN', 'G'),
    '白巖城': ('Baegam Fortress', 123.33, 41.30, 'CN'), '安市城': ('Ansi Fortress', 122.75, 40.85, 'CN'),
    '建安城': ('Jianan Fortress', 122.36, 40.40, 'CN'), '卑沙城': ('Bisa Fortress', 121.95, 39.10, 'CN'),
    '玄菟': ('Xuantu', 123.95, 41.88, 'CN'), '玄菟城': ('Xuantu Fortress', 123.95, 41.88, 'CN'),
    '西安平': ("Xi'anping", 124.38, 40.13, 'CN'), '龍城': ('Longcheng', 120.45, 41.57, 'CN'),
    '樂浪': ('Lelang', 125.75, 39.00, 'KP'), '樂浪郡': ('Lelang Commandery', 125.75, 39.00, 'KP'),
    '帶方': ('Daifang', 125.75, 38.50, 'KP'), '帶方郡': ('Daifang Commandery', 125.75, 38.50, 'KP'),
    '卒本': ('Jolbon', 125.36, 41.27, 'CN'),
    '薩水': ('the Sal River', 125.66, 39.62, 'KP', 'G', (600, 700)),
    '對馬島': ('Tsushima', 129.30, 34.40, 'JP'),
    '于山國': ('Usan', 130.87, 37.50, 'KR'), '耽羅': ('Tamna', 126.53, 33.50, 'KR'),
    '耽羅國': ('Tamna', 126.53, 33.50, 'KR'),
    '鐵圓': ('Cheorwon', 127.31, 38.15, 'KR'), '松岳': ('Songak', 126.55, 37.97, 'KP'),
    '松嶽': ('Songak', 126.55, 37.97, 'KP'), '公山': ('Gongsan', 128.70, 35.99, 'KR'),
    '古昌郡': ('Gochang County', 128.73, 36.57, 'KR'), '開城': ('Gaeseong', 126.55, 37.97, 'KP'),
}


def known_place(nm, own, y):
    e = PLACES.get(nm)
    if not e:
        return None
    if len(e) > 4 and own not in e[4]:
        return None
    if len(e) > 5 and not (e[5][0] <= y < e[5][1]):
        return None
    return e


SUFFIX_EN = {'城': ' Fortress', '柵': ' stockade', '鎭': ' garrison', '郡': ' County', '縣': ' County'}


CHINESE = {'T', 'SU', 'Y', 'WEI', 'XT', 'LL', 'DF', 'K'}
_py = None


def pinyin(s):
    """Bailang for 白狼 (pypinyin, pip install pypinyin)."""
    global _py
    if _py is None:
        try:
            from pypinyin import lazy_pinyin
        except ImportError:
            raise SystemExit('samguk_sagi.py needs pypinyin for the Chinese names: pip install pypinyin')
        _py = lazy_pinyin
    r = ''.join(_py(s, v_to_u=True))
    return r[:1].upper() + r[1:]


def place_en(nm, own='S', y=600):
    """English of a place of the kingdom `own` (its annals, or the kingdom it belongs to): Korean names in the Revised
    Romanization, those of the Chinese states in pinyin."""
    e = known_place(nm, own, y)
    if e:
        return e[0]
    if own in CHINESE:
        if nm[-1] in SUFFIX_EN and len(nm) > 1:
            return pinyin(nm[:-1]) + SUFFIX_EN[nm[-1]]
        return pinyin(nm)
    if nm[-1] in SUFFIX_EN and len(nm) > 1:
        rr = kr.hanja_rr(nm[:-1])
        return rr + SUFFIX_EN[nm[-1]] if rr else None
    return kr.hanja_rr(nm) or None


RANKS = ('伊伐飡', '伊飡', '迊飡', '波珍飡', '大阿飡', '阿飡', '一吉飡', '沙飡', '級飡', '大奈麻', '奈麻', '大舍', '舍知',
         '角干', '大角干', '舒弗邯', '上大等', '侍中', '中侍', '兵部令', '上佐平', '佐平', '達率', '恩率', '德率', '扞率',
         '奈率', '大兄', '小兄', '莫離支', '大對盧', '太大兄', '大將軍', '將軍', '大幢', '摠管', '軍主', '城主', '都督',
         '太守', '伊湌', '阿湌', '波珍湌', '大阿湌', '沙湌', '級湌', '蘇判', '王子', '王弟', '太子', '左將', '右將')
SURNAMES = {'金': 'Kim', '朴': 'Park', '昔': 'Seok', '王': 'Wang', '甄': 'Gyeon', '張': 'Jang', '崔': 'Choe',
            '淵': 'Yeon', '乙支': 'Eulji', '扶餘': 'Buyeo', '黑齒': 'Heukchi', '解': 'Hae', '眞': 'Jin', '沙': 'Sa',
            '燕': 'Yeon', '苩': 'Baek'}
PERSON_FIX = {'弓裔': 'Gungye', '甄萱': 'Gyeon Hwon', '王建': 'Wang Geon', '弓福': 'Gungbok', '張保皐': 'Jang Bogo',
              '庾信': 'Kim Yusin', '金庾信': 'Kim Yusin', '春秋': 'Kim Chunchu', '金春秋': 'Kim Chunchu',
              '蓋蘇文': 'Yeon Gaesomun', '堦伯': 'Gyebaek', '階伯': 'Gyebaek', '福信': 'Boksin',
              '異斯夫': 'Isabu', '居柒夫': 'Geochilbu', '乙支文德': 'Eulji Mundeok'}


def person_en(s):
    """The romanized name of a person, his ranks dropped: 伊飡異斯夫 → Isabu, 金武力 → Kim Muryeok."""
    s = s.strip()
    changed = True
    while changed:
        changed = False
        for r in sorted(RANKS, key=len, reverse=True):
            if s.startswith(r) and len(s) > len(r):
                s = s[len(r):]
                changed = True
    if s in PERSON_FIX:
        return PERSON_FIX[s]
    for sur in sorted(SURNAMES, key=len, reverse=True):
        if s.startswith(sur) and 2 <= len(s) - len(sur) + 1 <= 3 and len(s) > len(sur):
            return SURNAMES[sur] + ' ' + kr.hanja_rr(s[len(sur):])
    return kr.hanja_rr(s)


QUEENS = {'善德', '眞德', '眞聖'}


def king_en(core, k):
    return f"{'Queen' if core in QUEENS else 'King'} {kr.hanja_rr(core)} of {OWN[k]}"


# ---------------------------------------------------------------- rules
def number(s):
    """一萬 → 10000, 三千七百 → 3700, 四十餘 → 40 (and more, which the caller tells)."""
    s = s.replace('餘', '')
    total, section, cur = 0, 0, 0
    units = {'十': 10, '百': 100, '千': 1000}
    for ch in s:
        if ch in NUM:
            cur = NUM.index(ch) + 1
        elif ch in units:
            section += (cur or 1) * units[ch]
            cur = 0
        elif ch == '萬':
            total += (section + cur) * 10000
            section = cur = 0
        else:
            return None
    return total + section + cur


def count_en(s):
    n = number(s)
    if n is None:
        return None
    return ('more than ' if '餘' in s else '') + f'{n:,}'


DIRS = {'東': 'eastern', '西': 'western', '南': 'southern', '北': 'northern'}
NUMC = '一二三四五六七八九十百千萬'
PL = POL_ALT + r'|(?:麗|羅|濟)(?=[兵人王軍將])'
REIGNS = {}


def king_at(k, y):
    """The core name of the king of Silla, Goguryeo or Baekje in a year (the one who came to the throne last)."""
    rs = [r for r in REIGNS.get(k, ()) if r[1] <= y]
    return rs[-1][0] if rs else None


def subject(c, own, y, king):
    """(keys, who, rest) of the subject at the start of a clause: 百濟 (['B'], None), 高句麗與靺鞨, 我軍, 王 (the king
    of the annals), 百濟王餘慶 (the king of Baekje then), 百濟將軍允忠 (a general); ([], None, c) for none."""
    m = re.match(r'^(' + PL + r')((?:(?:與|及|、)(?:' + PL + r'))*)(?:連兵|合兵|合軍)?', c)
    if m:
        keys = [pol_key(m.group(1), y)] + [pol_key(x, y) for x in re.findall(PL, m.group(2))]
        keys = [k for k in keys if k]
        rest = c[m.end():]
        who = None
        m2 = re.match(r'^王([^，]{0,3}?)，?(?:親)?(?=帥|率|將|領|擧|引|攻|侵|來|圍|與|伐|襲)', rest)
        if m2 and len(keys) == 1:
            kg = king_at(keys[0], y) if keys[0] in OWN else None
            who = king_en(kg, keys[0]) if kg else (
                'Gyeon Hwon of Later Baekje' if keys[0] == 'LB' else f'the king of {pol_en(keys[0], y)}')
            return keys, who, rest[m2.end():]
        m2 = re.match(r'^(?:大將軍|將軍|左將|右將)([^，、等]{1,4}?)(?:等)?，?(?=帥|率|將|領|擧|引|攻|侵|來|圍|與|伐|襲|拔|陷)', rest)
        if m2 and len(keys) == 1 and keys[0] in OWN and not re.search(PL, m2.group(1)):
            nm = person_en(m2.group(1))
            if nm:
                return keys, f'the {pol_en(keys[0], y)} general {nm}', rest[m2.end():]
        m2 = re.match(r'^(?:殘賊|殘衆|餘衆|故將)', rest)
        if m2 and keys == ['B']:
            return keys, 'the remnants of Baekje\'s army', rest[m2.end():].lstrip('，')
        m2 = re.match(r'^(?:大軍|人|兵|軍|賊|衆|師|國)', rest)
        if m2:
            rest = rest[m2.end():]
        return keys, None, rest.lstrip('，')
    m = re.match(r'^我(?:軍|兵|師)?', c)
    if m:
        return [own], None, c[m.end():].lstrip('，')
    m = re.match(r'^王(?:親)?(?=帥|率|將|領|擧|引|攻|侵|圍|與|伐|襲|出)', c)
    if m:
        return [own], king_en(king, own), c[m.end():]
    m = re.match(r'^(?:王)?(?:遣|命)(?:大將軍|將軍|將)?([^，、等與]{2,6}?)(?:等)?，?(?=領|率|帥|將|侵|攻|伐|襲|擊)', c)
    if m and not re.search(PL, m.group(1)):
        nm = person_en(m.group(1))
        if nm:
            return [own], f'the {OWN[own]} general {nm}', c[m.end():]
    return [], None, c


def names_en(keys, y):
    names = [pol_en(k, y) for k in keys]
    if len(names) == 1:
        return names[0]
    return ', '.join(names[:-1]) + ' and ' + names[-1]


PLURAL_VERB = {'raids': 'raid', 'attacks': 'attack', 'takes': 'take', 'besieges': 'besiege', 'defeats': 'defeat',
               'fails': 'fail', 'withdraws': 'withdraw', 'builds': 'build', 'rebels': 'rebel', 'is': 'are',
               'destroys': 'destroy', 'raids and takes': 'raid and take', 'besieges and takes': 'besiege and take'}


def verb_en(keys, sing, who=None):
    if who:
        return PLURAL_VERB.get(sing, sing) if who.startswith('the remnants') else sing
    plural = len(keys) > 1 or keys[0] in PLURAL
    return PLURAL_VERB.get(sing, sing) if plural else sing


def fort_name(nm, own, y):
    """English of one fortress or district, a province before it taken apart (漢山州晝長城)."""
    m = re.match(r'^(.+?(?:州|郡))(.{1,4}(?:城|柵|鎭))$', nm)
    if m and m.group(1) in PLACES:
        inner = fort_name(m.group(2), own, y)
        return inner and f'{inner} in {place_en(m.group(1), own, y)}'
    m = re.match(r'^(.+?)京城$', nm)
    if m:
        en = place_en(m.group(1), own, y) or place_en(m.group(1) + '京', own, y)
        return en and f'the walls of {en}'
    if len(nm) == 2 and nm[1] == '城' and not known_place(nm, own, y):
        rr = kr.hanja_rr(nm)
        return rr or None
    return place_en(nm, own, y) or None


def forts(o, own, tkey, y):
    """(English, [place names]) of what an attack is aimed at: 獨山城, 茂山、甘勿、洞岑三城, 腰車等一十餘城, 三十三城."""
    o = o.strip('，')
    where, inland = '', False
    m = re.match(r'^(?:國([東西南北])|([東西南北])(?:邊|鄙|境|方))(?=.+(?:城|柵|鎭|郡|縣)$)', o)
    if m:
        where, inland = m.group(1) or m.group(2), bool(m.group(1))
        o = o[m.end():]
    m = re.match(r'^(?:王都|王所都|都城)(.+)$', o)
    if m:
        o = m.group(1)
        where = 'capital'
    en, names = forts_bare(o, own, tkey, y)
    if not en:
        return None, []
    if where == 'capital':
        en = f'{en}, the capital of {pol_en(tkey or own, y)}'
    elif where and inland:
        en = f'{en} in the {DIRS[where][:-3]} of {pol_en(tkey or own, y)}'
    elif where:
        en = f'{en} on the {DIRS[where]} border of {pol_en(tkey or own, y)}'
    return en, names


def forts_bare(o, own, tkey, y):
    m = re.match(r'^([' + NUMC + r']+(?:餘)?)城$', o)
    if m:
        n = count_en(m.group(1))
        return (f'{n} fortresses', []) if n else (None, [])
    m = re.match(r'^(.+?)等([' + NUMC + r']+(?:餘)?)城$', o)
    if m:
        n = count_en(m.group(2))
        first = m.group(1).split('、')[0]
        nm = fort_name(first + ('' if first[-1] in '城柵鎭' else '城'), tkey or own, y)
        if n and nm:
            return f'{n} fortresses ({nm} among them)', [first]
        return None, []
    m = re.match(r'^((?:[^、，]{1,4}、)+[^、，]{1,4})([' + NUMC + r']+)城$', o)
    if m:
        parts = m.group(1).split('、')
        ens = [fort_name(p + ('' if p[-1] == '城' else '城'), tkey or own, y) for p in parts]
        if all(ens) and len(parts) == number(m.group(2)):
            ens = [e.replace(' Fortress', '') for e in ens]
            return 'the fortresses of ' + ', '.join(ens[:-1]) + ' and ' + ens[-1], parts
        return None, []
    m = re.match(r'^((?:[^、，]{1,6}(?:城|柵|鎭)、)+[^、，]{1,6}(?:城|柵|鎭))$', o)
    if m:
        parts = m.group(1).split('、')
        ens = [fort_name(p, tkey or own, y) for p in parts]
        if all(ens):
            return ', '.join(ens[:-1]) + ' and ' + ens[-1], parts
        return None, []
    m = re.match(r'^([^、，]{1,8}?(?:城|柵|鎭|郡|縣|州))$', o)
    if m:
        nm = fort_name(m.group(1), tkey or own, y)
        return (nm, [m.group(1)]) if nm else (None, [])
    return None, []


def target(o, own, y):
    """(target key, English, [place names], rest) of the object of a raid or attack."""
    tkey = None
    if o.startswith('我'):
        tkey, o = own, o[1:]
    else:
        m = re.match(r'^(' + POL_ALT + r')', o)
        if m:
            tkey, o = pol_key(m.group(1), y), o[m.end():]
    o2, _, rest = o.partition('，')
    o2 = o2.strip()
    if o2 in ('郡', '郡縣') and tkey in ('LL', 'DF', 'XT'):
        return tkey, f'the {pol_en(tkey, y)} Commandery', [], rest
    m = re.match(r'^國?([東西南北])(?:邊|境|鄙|界|部|方)(?:州郡|部落|邊戶)?$', o2)
    if m:
        tk = tkey or own
        return tk, f'the {DIRS[m.group(1)]} border of {pol_en(tk, y)}', [], rest
    if o2 in ('', '邊', '境', '疆埸', '封疆', '邊境', '邊邑', '邊戶', '封場', '疆'):
        tk = tkey or (own if o2 else None)
        if not tk:
            return None, None, [], rest
        return tk, (pol_en(tk, y) if not o2 or tkey else f'the border of {pol_en(tk, y)}'), [], rest
    en, names = forts(o2, own, tkey, y)
    if not en:
        return None, None, [], rest
    tk = tkey or own
    first = names[0] if names else None
    if first and first[-1] not in '城柵鎭郡縣州':
        first += '城'
    if ' border of ' not in en and 'capital of' not in en and not en.endswith(' of ' + pol_en(tk, y)):
        en = f'{en} of {pol_en(tk, y)}' if not en.endswith(')') else en.replace(' (', f' of {pol_en(tk, y)} (', 1)
    return tk, en, names, rest


FAIL_RE = r'^(?:不克|弗克|不下|不能克|不拔|無功|不能拔|竟無功)(而)?(歸|還|退|去)?'
TAKE_V = r'(?:攻陷|攻拔|攻取|攻破|攻下|襲取|襲破|陷|拔|取|下)'
ATTACK_V = r'(?:侵攻|攻|襲|伐|討|擊)'
RAID_V = r'(?:侵軼|侵掠|入寇|侵|寇|犯)'


def outcome(rest, keys, who, own, y, tk=None):
    """(English for what follows a raid or attack, whether it says the place was taken, [names of the places it says
    were taken])."""
    out, names = '', []
    r = rest
    m = re.match(FAIL_RE, r)
    if m:
        if m.group(2):
            return f', but {verb_en(keys, "fails", who)} and {verb_en(keys, "withdraws", who)}', False, []
        return ', without success', False, []
    m = re.match(r'^([' + NUMC + r']+)日(?:而)?不解', r)
    if m and number(m.group(1)):
        out += f' for {number(m.group(1))} days'
        r = r[m.end():].lstrip('，')
    m = re.match(r'^(?:遂)?(?:陷|拔|滅|屠|克|下|降)之', r)
    taken = bool(m)
    if m:
        r = r[m.end():].lstrip('，')
    m = re.match(r'^(?:遂|乘勝)?(?:攻)?(?:取|陷|拔|下)([' + NUMC + r']+(?:餘)?)(城|郡)', r)
    if m and count_en(m.group(1)):
        what = 'fortresses' if m.group(2) == '城' else 'districts'
        out += f' and {verb_en(keys, "takes", who)} {count_en(m.group(1))} {what}'
        r = r[m.end():].lstrip('，')
    else:
        m = re.match(r'^(?:遂)?(?:攻)?(?:陷|拔|取|下|破)([^，]+?(?:城|柵))', r)
        if m:
            en, names = forts(m.group(1), own, tk, y)
            if en:
                out += f' and {verb_en(keys, "takes", who)} {en}'
                r = r[m.end():].lstrip('，')
    m = re.match(r'^(?:虜|掠|奪掠|虜獲|俘獲|掠取|虜得)(?:男女|生口|民口|人)?([' + NUMC + r']+(?:餘)?)(?:人|口|戶)?', r)
    if m and count_en(m.group(1)):
        out += f', carrying off {count_en(m.group(1))} {"households" if r[m.end() - 1:m.end()] == "戶" else "people"}'
        r = r[m.end():]
    elif re.match(r'^(?:掠(?:取)?生口|虜掠)', r):
        out += ', carrying off captives'
    if not taken and not out.startswith(' and'):
        m = re.search(r'(?:大)?(?:擊破|擊敗|擊走|敗|破)之(?:於|于)([^，]{1,6}?)(?:之原|之南|之北|之東|之西|下|北|南)?(?:，|$)', r)
        if m:
            pl = fort_name(m.group(1), own, y)
            out += f' and {verb_en(keys, "is", who)} defeated' + (f' at {pl}' if pl else '')
        elif re.search(r'(?:大)?(?:擊破|擊敗|擊走|敗|破)之', r):
            out += f' and {verb_en(keys, "is", who)} defeated'
    return out, taken, names


def war(c, own, y, king, carry=None):
    """(type, label, [place names], key of the side attacked, subject keys) of a raid, attack, siege or fortress
    taken, or None. carry: the subject of the clause before, for 又侵南邊."""
    c = re.sub(r'^[東西南北](?=侵|伐|討)', '', c)
    keys, who, rest = subject(c, own, y, king)
    if not keys:
        m = re.match(r'^(?:出師|發兵|擧兵|出兵|興師)，?', c)
        if m:
            keys, rest = [own], c[m.end():]
        elif re.match(r'^又', c) and carry:
            keys, who, rest = carry[0], carry[1], c[1:]
        elif re.match(r'^(?:來)?' + RAID_V + '|^' + TAKE_V + '|^(?:攻|圍|襲|侵)', c):
            keys, rest = (carry[0], c) if (carry and re.match(r'^(?:陷|拔)', c)) else ([own], c)
            if carry and re.match(r'^(?:陷|拔)', c):
                who = carry[1]
        else:
            return None
    troops = ''
    m = re.match(r'^(?:大擧兵|(?:帥|率|將|領|擧|引)(?:[^，]{0,8}?)(?:兵|師|騎|軍|衆|卒|甲士)([' + NUMC + r']+(?:餘)?)?(?:人)?)，?'
                 r'(?:出[^，]{0,4}，|來，)?', rest)
    if m:
        if m.groups()[0] and count_en(m.group(1)):
            troops = f' with {count_en(m.group(1))} troops'
        rest = rest[m.end():]
    rest = re.sub(r'^(?:乘虚|乘勝|乘其間|乘間)，?', '', rest)
    m = re.match(r'^(?:來|進|復|又|遂|乃|潛師|親)?(?P<v>' + TAKE_V + r'|圍|' + ATTACK_V + '|' + RAID_V + r')(?P<o>.*)$', rest)
    if not m:
        return None
    v, o = m.group('v'), m.group('o')
    days = ''
    md = re.search(r'([' + NUMC + r']+)日(?:而?不解)?$', o.partition('，')[0])
    if v == '圍' and md:
        n = number(md.group(1))
        o = o[:md.start()] + o[md.end():]
        days = f' for {n} days' if n and n > 1 else ''
    tk, ten, places, after = target(o, own, y)
    if not ten or tk in keys:
        return None
    if who and who.startswith('the remnants') and tk == own:
        ten = ten.replace(f' of {pol_en(own, y)}', '')
    if not after and o.partition('，')[2] == '' and '，' in c[len(c) - len(o):]:
        after = ''
    subj = who or names_en(keys, y)
    if v == '圍':
        sing = 'besieges'
    elif re.match(TAKE_V + '$', v):
        sing = 'takes'
    elif re.match(RAID_V + '$', v):
        sing = 'raids'
    else:
        sing = 'attacks'
    out, taken, more = outcome(after, keys, who, own, y, tk)
    places = places + more
    if sing == 'takes' and out.startswith(', '):
        if 'but' in out or 'without' in out:
            return None
    if taken:
        sing = {'besieges': 'besieges and takes', 'raids': 'raids and takes'}.get(sing, 'takes')
    sep = ',' if ten.endswith(OWN.get(tk, '')) and 'capital of' in ten and (troops or days or out) else ''
    label = f'{subj} {verb_en(keys, sing, who)} {ten}{sep}{troops}{days}{out}'
    return 'war', label[0].upper() + label[1:], places, tk, (keys, who)


BATTLE_WIN = r'(?:大克|克之|大敗之|敗之|破之|大破之|擊破之|擊敗之|走之|殺獲|斬|勝之|大勝)'
BATTLE_LOSS = r'(?:敗績|不克|不利|敗北|不捷|我軍敗|失利|大敗(?!之)|爲[^，]{1,4}所敗|為[^，]{1,4}所敗)'


def battle(c, own, y, king):
    keys, who, rest = subject(c, own, y, king)
    if not keys:
        m = re.match(r'^(?:將軍)?([^，與]{2,6}?)(?:等)?(?=與)', c)
        if m and not re.search(PL, m.group(1)):
            nm = person_en(m.group(1))
            if not nm:
                return None
            keys, rest, who = [own], c[m.end():], f'the {OWN[own]} general {nm}'
        elif c.startswith('與'):
            keys, rest = [own], c
        else:
            return None
    m = re.match(r'^(?:與|及)(' + PL + r')(?:人|兵|軍|賊|衆|王)?，?(?:合|交|大|再)?戰(?:於|于)?([^，]{0,8}?)(?:之)?'
                 r'(?:原|上|下|北|南|東|西|外|城下|城外)?(?:，(.*))?$', rest)
    if not m:
        return None
    other = pol_key(m.group(1), y)
    if not other or other in keys:
        return None
    pl = m.group(2) or ''
    res = m.group(3) or ''
    a = who or names_en(keys, y)
    b = pol_en(other, y)
    plen = fort_name(pl, own, y) if pl else ''
    if pl and not plen:
        return None
    win = re.match(r'^(?:[^，]{0,6}，)?' + BATTLE_WIN, res)
    loss = re.match(r'^(?:[^，]{0,6}，)?' + BATTLE_LOSS, res)
    head = f'Battle of {plen}: ' if plen else ''
    if win and not loss:
        label = f'{head}{a} {verb_en(keys, "defeats", who)} {b}'
    elif loss and not win:
        label = f'{head}{b} {verb_en([other], "defeats")} {a}'
    elif plen:
        label = f'Battle of {plen} between {a} and {b}'
    else:
        return None
    return 'battle', label[0].upper() + label[1:], [pl] if pl else [], own, (keys + [other], who)


def build(c, own, y):
    m = re.match(r'^(?:王)?(?:親)?(?:命[^，]{0,10}，|徵[^，]{0,24}，|發[^，]{0,16}，)?(增|新|始|改)?築(.+)$', c)
    if not m or m.group(1) == '改':
        return None
    verb = 'enlarges' if m.group(1) == '增' else 'builds'
    o = m.group(2).partition('，')[0]
    if o.startswith('城於') or o.startswith('城于'):
        pl = o[2:]
        en = place_en(pl, own, y)
        if not en:
            return None
        return 'founding', f'{OWN[own]} builds a fortress at {en}', [pl], own, None
    m2 = re.match(r'^國([東西南北])(.*?)([' + NUMC + r']+)城$', o)
    if m2:
        n = number(m2.group(3))
        inner = ''
        if m2.group(2):
            first = fort_name(m2.group(2).rstrip('等') + '城', own, y)
            if not first:
                return None
            inner = f' ({first} among them)'
        side = DIRS[m2.group(1)].replace('ern', '')
        return 'founding', f'{OWN[own]} builds {n} fortresses{inner} in the {side} of the kingdom', [], own, None
    m2 = re.match(r'^(.+?州)(?:都督)?管[内內](?:諸)?城$', o)
    if m2 and known_place(m2.group(1), own, y):
        return ('founding', f'{OWN[own]} builds fortresses throughout {place_en(m2.group(1), own, y)} province',
                [m2.group(1)], own, None)
    if not re.search(r'(?:城|柵|鎭)$', o) or re.search(r'宮|室|池|堤|臺|壇|廟|塔|寺|舍|都督|管[内內]|諸', o):
        return None
    if o.startswith('城'):
        return None
    m3 = re.match(r'^((?:[^、]{1,4}、)+[^、]{1,4})等城$', o)
    if m3:
        parts = m3.group(1).split('、')
        ens = [fort_name(p + '城', own, y) for p in parts]
        if not all(ens):
            return None
        ens = [e.replace(' Fortress', '') for e in ens]
        return 'founding', f'{OWN[own]} builds the fortresses of {", ".join(ens[:-1])} and {ens[-1]}', parts, own, None
    en, names = forts(o, own, own, y)
    if not en:
        return None
    return 'founding', f'{OWN[own]} {verb} {en}', names, own, None


def capital_move(c, own, y, king):
    m = re.match(r'^(?:王)?(移都|遷都|移居)(?:於|于)?([^，]{1,6})$', c)
    if not m:
        return None
    en = place_en(m.group(2), own, y)
    if not en:
        return None
    if m.group(1) == '移居':
        return 'politics', f'{king_en(king, own)} moves his residence to {en}', [m.group(2)], own, None
    return 'state', f'{OWN[own]} moves its capital to {en}', [m.group(2)], own, None


WHERE_RE = r'^(?:又|是月，)?(京都|王都|京師|國[東西南北](?!郡)|(?:[東西南北]邊)?([^，]{1,4}?(?:郡|州|縣|城)))'
# (pattern, type, noun, label when alone) in the order the label names them
NATURE = [
    (r'地震|地大震|又震$', 'disaster', 'earthquake', 'Earthquake'),
    (r'旱|不雨', 'disaster', 'drought', 'Drought'),
    (r'蝗', 'disaster', 'locusts', 'Locusts'),
    (r'^(?:大水|水災)|大水|漂沒|水漲', 'disaster', 'flood', 'Flood'),
    (r'疫', 'epidemic', 'epidemic', 'Epidemic'),
    (r'饑|飢', 'disaster', 'famine', 'Famine'),
    (r'(?:隕|殞|降|早)霜(?:，)?(?:殺|害|傷)|霜(?:雹)?(?:殺|害|傷)', 'disaster', 'killing frost', 'Frost kills the crops'),
    (r'雹', 'disaster', 'hail', 'Hail'),
    (r'(?:大|暴)風(?:[^，]{0,4})?拔(?:木|樹)', 'disaster', 'a storm', 'A storm uproots trees'),
    (r'山崩|地陷', 'disaster', 'landslides', 'Landslides'),
]
COMET = r'彗星|星孛|孛星|孛于|孛於'


def nature(c, own, y):
    """[(type, label, [place names], key, None)] of the disaster and the comet of a clause: one record for all the
    disasters of a clause (大水，山崩 → Flood and landslides)."""
    if re.search(r'日有食|日食|月食|「|」', c):
        return []
    out = []
    if re.search(COMET, c):
        out.append(('other', f'A comet is seen in {OWN[own]}', [], own, None))
    hits = [(typ, noun, alone) for rx, typ, noun, alone in NATURE if re.search(rx, c)]
    if not hits:
        return out
    where, pls = None, []
    m = re.match(WHERE_RE, c)
    if m:
        if m.group(1) in ('京都', '王都', '京師'):
            where = 'the capital of ' + OWN[own]
        elif m.group(2):
            en = known_place(m.group(2), own, y) and place_en(m.group(2), own, y)
            if en:
                where, pls = f'{en} ({OWN[own]})', [m.group(2)]
        else:
            where = f'the {DIRS[m.group(1)[1]].replace("ern", "")} of {OWN[own]}'
    elif re.search(r'京都|王都', c):
        where = 'the capital of ' + OWN[own]
    where = where or OWN[own]
    nouns = [n for _, n, _ in hits]
    if '霜雹' in c and 'hail' in nouns and 'killing frost' in nouns:
        hits = [h for h in hits if h[1] != 'hail']
        hits = [(t, 'killing frost and hail', 'Frost and hail kill the crops') if n == 'killing frost' else (t, n, a)
                for t, n, a in hits]
    if len(hits) == 1:
        label = f'{hits[0][2]} in {where}'
    else:
        nouns = [n for _, n, _ in hits]
        phrase = ', '.join(nouns[:-1]) + (', ' if any(' and ' in n for n in nouns) else ' and ') + nouns[-1]
        label = f'{phrase[0].upper() + phrase[1:]} in {where}'
    if re.search(r'(?:人|民)(?:饑|飢)?相食', c):
        label += '; people eat one another'
    out.append((hits[0][0], label, pls, own, None))
    return out


def rebellion(c, own, y):
    m = re.match(r'^((?:' + POL_ALT + r')|[^，]{2,12}?)(?:謀)?(?:叛|反)(?:，(.*))?$', c)
    if not m:
        return None
    who = m.group(1)
    rest = m.group(2) or ''
    if who in POLITY:
        k = pol_key(who, y)
        if not k or k == own:
            return None
        return 'revolt', f'{pol_en(k, y)} {verb_en([k], "rebels")} against {OWN[own]}', [], own, ([k], None)
    if re.search(r'唐|隋|魏|節度|刺史|' + POL_ALT, who):
        return None
    pm = re.match(r'^([^，]{1,3}?(?:州|郡|縣|城))', who)
    where = ''
    if pm:
        where = place_en(pm.group(1), own, y)
        who = who[pm.end():]
    for r in sorted(RANKS, key=len, reverse=True):
        if who.startswith(r):
            who = who[len(r):]
            break
    bare = who[1:] if who[:1] in SURNAMES else who
    if not (1 <= len(bare) <= 2) or '與' in who or '、' in who or '等' in who:
        return None
    nm = person_en(who)
    if not nm:
        return None
    end = ' and is put down' if re.search(r'伏誅|誅之|討平|平之|擊殺|討誅|斬', rest) else ''
    label = f'{nm}{", of " + where + "," if where else ""} rebels against {king_en(king_at(own, y), own)}{end}'
    return 'revolt', label, [pm.group(1)] if pm else [], own, None


def temple(c, own, y):
    m = re.match(r'^(?:王)?(?:創|始創|新創|創建|始建|起)([^，]{1,5}?寺)$', c) or \
        re.match(r'^([^，]{1,5}?寺)(?:成|畢)$', c)
    if not m:
        return None
    nm = kr.hanja_rr(m.group(1)[:-1])
    if not nm:
        return None
    if c.endswith('成') or c.endswith('畢'):
        return 'religion', f'The temple of {nm}sa is finished ({OWN[own]})', [], own, None
    return 'religion', f'{OWN[own]} founds the temple of {nm}sa', [], own, None


# ---------------------------------------------------------------- hand
# Events the rules do not read (narrative, or more than a clause), translated by hand. Each is (annals, year, words of
# the annals of that year that tell it, type, importance, place (a name of PLACES, a kingdom whose capital it was,
# or (English, lon, lat, country)), the kingdoms in it, a regular expression of the labels of our events that
# already tell it, label). Records of the rules of the same year between the same kingdoms at the same place are
# folded into these.
HAND = [
    ('G', 342, '發美川王墓…毁丸都城而還', 'war', 2, '丸都城', 'Y G', r'Hwando|Murong Huang',
     'Former Yan, under Murong Huang, sacks Hwando, the capital of Goguryeo, takes the body of King Micheon from his '
     'tomb and carries off the king\'s mother and more than 50,000 people'),
    ('G', 371, '為流矢所中', 'battle', 2, '平壤城', 'B G', r'Gogugwon.*(?:arrow|kill|battle)|Pyongyang',
     'King Gogugwon of Goguryeo is killed by an arrow defending Pyongyang Fortress against King Geunchogo of Baekje'),
    ('G', 372, '送佛像、經文', 'religion', 2, 'G', 'G', r'Buddhis|Sundo',
     'Buddhism reaches Goguryeo: Fu Jian of Former Qin sends the monk Sundo with images of the Buddha and sutras'),
    ('G', 373, '始頒律令', 'politics', 1, 'G', 'G', r'\blaws?\b|code',
     'Goguryeo issues its first code of laws'),
    ('B', 384, '佛法始於此', 'religion', 2, 'B', 'B', r'Marananta|Buddhis',
     'Buddhism reaches Baekje: King Chimnyu receives the monk Marananta, come from Jin'),
    ('S', 433, '百濟遣使請和，從之', 'treaty', 1, 'S', 'B S', r'alliance|peace',
     'Baekje asks Silla for peace, and Silla agrees'),
    ('G', 475, '殺其王扶餘慶', 'war', 3, '漢城', 'G B', r'Hanseong|Gaero|Wiryeseong',
     'King Jangsu of Goguryeo takes Hanseong, the capital of Baekje, kills King Gaero and carries off 8,000 people'),
    ('G', 494, '扶餘王及妻孥，以國來降', 'state', 1, 'G', 'BY G', r'Buyeo',
     'The king of Buyeo, with his wife and children, surrenders his kingdom to Goguryeo'),
    ('S', 503, '謹上號新羅國王', 'politics', 1, 'S', 'S', r'\bname\b|title',
     'Silla fixes its name as Silla, and its ruler takes the title of king (wang)'),
    ('S', 505, '王親定國内州郡縣…始於此', 'politics', 1, '悉直州', 'S', r'Isabu|provinces',
     'Silla divides the kingdom into provinces, commanderies and counties and makes Isabu military governor of '
     'Siljik, the first of that title'),
    ('S', 512, '于山國歸服', 'war', 1, '于山國', 'S US', r'Usan|Ulleung',
     'Usan (Ulleungdo) submits to Silla, after Isabu threatens to loose wooden lions on it'),
    ('S', 520, '頒示律令', 'politics', 1, 'S', 'S', r'\blaws?\b|code',
     'Silla issues a code of laws and fixes the court robes of its officials'),
    ('S', 528, '肇行佛法', 'religion', 2, 'S', 'S', r'Buddhis|Ichadon|Yeomchok',
     'Silla adopts Buddhism'),
    ('S', 532, '以國帑寶物來降', 'state', 2, '金官國', 'GY S', r'Geumgwan|Gimhae|Guhae',
     'Kim Guhae, the last king of Geumgwan Gaya, surrenders his kingdom to Silla with his queen and three sons'),
    ('S', 545, '俾之修撰', 'culture', 1, 'S', 'S', r'history|Guksa',
     'Geochilbu and other scholars are set to write a national history (Guksa) of Silla'),
    ('S', 553, '改爲佛寺，賜號曰皇龍', 'religion', 1, ('Hwangnyongsa', 129.234, 35.829, 'KR'), 'S', r'Hwangnyong',
     'Silla turns a new palace, where a yellow dragon had been seen, into the temple of Hwangnyongsa'),
    ('S', 553, '取百濟東北鄙，置新州', 'war', 2, ('Sinju', 127.19, 37.48, 'KR'), 'S B', r'Han River|Sinju|changed hands',
     'Silla takes the north-east of Baekje (the lower Han River) and makes it the province of Sinju, under Kim '
     'Muryeok'),
    ('S', 554, '來攻管山城…匹馬無反者', 'battle', 3, '管山城', 'B GY S', r'Gwansan|Okcheon',
     'Battle of Gwansan Fortress: Silla defeats Baekje and Gaya and kills King Seong of Baekje, four of his ministers '
     'and 29,600 of his men'),
    ('S', 562, '加耶叛…一時盡降', 'war', 2, 'GY', 'S GY', r'Gaya',
     'Silla puts down Gaya: the 5,000 horsemen of Sadaham break in by its gate, and the fortress surrenders to '
     'Isabu'),
    ('S', 576, '始奉源花…名花郞以奉之', 'culture', 1, 'S', 'S', r'[Hh]warang|[Ww]onhwa',
     'Silla institutes the wonhwa, from which come the hwarang, its corps of young nobles'),
    ('G', 642, '蓋蘇文弑王', 'politics', 2, 'G', 'G', r'Gaesomun|Kaesomun|Yeongnyu',
     'Yeon Gaesomun kills King Yeongnyu of Goguryeo and puts Bojang on the throne'),
    ('S', 647, '因謀叛擧兵', 'revolt', 2, 'S', 'S', r'Bidam',
     'Bidam and Yeomjong rise against Queen Seondeok of Silla, saying that a woman cannot rule; they fail, and '
     'Bidam is put to death with thirty others'),
    ('S', 660, '階伯死之', 'battle', 3, '黃山', 'S B', r'Hwangsan',
     'Battle of Hwangsan: the Silla army of Kim Yusin, beaten four times, defeats the Baekje general Gyebaek, who '
     'falls'),
    ('B', 660, '王及太子孝與諸城皆降', 'war', 3, 'B', 'T S B', r'Baekje (?:ends|falls|is conquered)|[Ff]all of '
     r'(?:Sabi|Baekje)|Uija',
     'Fall of Baekje: King Uija, his sons and the fortresses surrender to the Tang general Su Dingfang; the king, 88 '
     'officials and 12,807 people are taken to Tang'),
    ('B', 660, '據周留城叛', 'revolt', 2, 'B', 'B T', r'Boksin|Buyeo Pung|restor',
     'Boksin, a nephew of King Mu, and the monk Dochim rise against Tang at Juryu Fortress to restore Baekje, and '
     'make Prince Pung, a hostage in Wa, its king'),
    ('B', 663, '遇倭人白江口', 'battle', 3, '白江', 'T S W B', r'Baekgang|Hakusuki|Baek River|Paekch',
     'Battle of the Baek River: the Tang fleet of Liu Rengui defeats the Wa four times at the mouth of the Baek '
     'River and burns 400 of their ships; Prince Pung flees'),
    ('G', 668, '王藏遣泉男産', 'war', 3, '平壤城', 'T S G', r'Goguryeo (?:ends|falls|is conquered)|Pyongyang',
     'Fall of Goguryeo: Tang and Silla besiege Pyongyang for a month, and King Bojang surrenders'),
    ('G', 670, '劒牟岑欲興復國家', 'revolt', 2, '平壤城', 'G T', r'Geom Mojam|Kŏm Mojam|Anseung|Ansun',
     'Geom Mojam rises against Tang to restore Goguryeo, and makes Ansun, a grandson of King Bojang, its ruler'),
    ('S', 672, '追至石門戰之，我兵敗績', 'battle', 2, ('Seongmun', 126.2, 38.4, 'KP'), 'T S', r'Seongmun|Sŏngmun',
     'Battle of Seongmun: the Tang army of Gao Kan, pursued by Silla, turns on it and defeats it; seven Silla '
     'commanders fall'),
    ('S', 675, '屯買肖城，我軍撃走之', 'battle', 3, '買肖城', 'T S', r'Maeso',
     'Battle of Maeso Fortress: Silla drives off the Tang army of Li Jinxing, said to be 200,000 strong, and takes '
     '30,380 horses'),
    ('S', 676, '與薛仁貴戰於所夫里州伎伐浦', 'battle', 3, '伎伐浦', 'T S', r'Gibeolpo|Kibŏlpo',
     'Battle of Gibeolpo: the Silla fleet of Sideuk, beaten at first, wins 22 fights against the Tang fleet of Xue '
     'Rengui and kills more than 4,000'),
    ('S', 682, '立國學', 'culture', 1, 'S', 'S', r'Gukhak|academy',
     'Silla founds the national academy (Gukhak)'),
    ('S', 685, '始備九州…置南原小京', 'politics', 1, 'S', 'S', r'nine provinces|Namwon|Seowon',
     'Silla completes its nine provinces and sets up the secondary capitals of Seowon and Namwon'),
    ('S', 768, '大恭與弟阿飡大廉叛…誅九族', 'revolt', 2, 'S', 'S', r'Daegong',
     'Daegong and his brother Daeryeom rebel and besiege the palace of King Hyegong of Silla for 33 days; the king\'s '
     'army puts them down and kills their kin to the ninth degree'),
    ('S', 780, '王與后妃爲亂兵所害', 'politics', 2, 'S', 'S', r'Hyegong',
     'Kim Yangsang and Kim Gyeongsin put down the revolt of Jijeong, and King Hyegong of Silla and his queens are '
     'killed in the fighting'),
    ('S', 788, '始定讀書三品以出身', 'culture', 1, 'S', 'S', r'[Dd]okseo|examination',
     'Silla sets up a reading examination in three grades (dokseo sampum) for entry into office'),
    ('S', 822, '國號長安', 'revolt', 2, '熊川州', 'S', r'Heonchang|Hŏnch',
     'Kim Heonchang, governor of Ungcheon, rebels against King Heondeok of Silla and proclaims the state of Jangan; '
     'the royal armies besiege him and he kills himself'),
    ('S', 828, '淸海大使弓福…以卒萬人鎭淸海', 'founding', 2, '淸海鎭', 'S', r'Cheonghae|Jang Bogo|Chang Pogo',
     'Jang Bogo (Gungbok), back from Tang, sets up the Cheonghae garrison with 10,000 men'),
    ('S', 846, '據鎭叛', 'revolt', 2, '淸海鎭', 'S', r'Jang Bogo|Chang Pogo|Gungbok',
     'Jang Bogo (Gungbok) rebels at Cheonghae, angry that King Munseong of Silla would not take his daughter as '
     'queen; Yeom Jang, sent by the king, kills him'),
    ('S', 889, '王發使督促…據沙伐州叛', 'revolt', 2, '沙伐州', 'S', r'Wonjong|Aeno',
     'Wonjong and Aeno rebel in Sabeol province, as robbers rise all over Silla when the court presses the provinces '
     'for the taxes they no longer pay'),
    ('S', 892, '自稱後百濟', 'state', 2, '武州', 'LB S', r'Later Baekje|Hubaekje|Gyeon Hwon|Kyŏn',
     'Gyeon Hwon, a rebel of Wansan, takes the province and calls his state Later Baekje; the districts south-east '
     'of Muju submit to him'),
    ('S', 901, '弓裔稱王', 'state', 2, '松岳', 'S', r'Gungye|Gung Ye|Kungye|Taebong|Later Goguryeo',
     'Gungye proclaims himself king (of Later Goguryeo)'),
    ('S', 904, '弓裔設百官…國號摩震', 'state', 1, '松岳', 'S', r'Majin',
     'Gungye names his state Majin and gives it a government on the model of Silla\'s'),
    ('S', 911, '弓裔改國號泰封', 'state', 1, '鐵圓', 'S', r'renam|Taebong (?:founded|is named)',
     'Gungye renames his state Taebong'),
    ('S', 918, '太祖卽位', 'state', 3, '鐵圓', 'S', r'Goryeo|Wang Geon|Wang Kon',
     'Gungye\'s men turn against him and make Wang Geon king; Gungye flees and is killed'),
    ('S', 927, '掩入王京…是爲敬順王', 'war', 3, 'S', 'LB S', r'Gyeongae|Kyŏngae|Gyeongsun',
     'Gyeon Hwon of Later Baekje storms the capital of Silla, forces King Gyeongae to kill himself and puts King '
     'Gyeongsun on the throne'),
    ('G', 598, '隋文帝聞而大怒…死者十八九', 'war', 2, '遼東', 'SU G', r'\bSui\b',
     'Emperor Wen of Sui sends 300,000 men against Goguryeo under Yang Liang; floods, hunger, disease and a storm at '
     'sea wreck the expedition'),
    ('G', 645, '帝至安市城，進兵攻之', 'war', 3, '安市城', 'T G', r'Ansi|Anshi',
     'Emperor Taizong of Tang besieges Ansi Fortress of Goguryeo'),
]
# the Baekje annals of 660 go on, in one paragraph, to the years after the fall: the rules stop there
CUT = {('B', 660): '定方以所俘見上'}
FALL = {'G': 668, 'B': 660}
KOREA = (33.0, 44.5, 119.0, 132.0)          # lat, lat, lon, lon of the region whose events are compared
ANNALS = {'S': '新羅本紀', 'G': '高句麗本紀', 'B': '百濟本紀'}
WARLIKE = {'war', 'battle', 'revolt', 'violence', 'state'}
NATURE_WORDS = {'earthquake': r'earthquake', 'drought': r'drought', 'locust': r'locust', 'flood': r'flood',
                'epidemic': r'epidemic|plague|pestilence', 'famine': r'famine', 'frost': r'frost', 'hail': r'hail',
                'storm': r'storm', 'landslide': r'landslide', 'comet': r'comet'}


def norm(s):
    return re.sub(r'[^a-z]', '', s.lower())


def locate(names, k, y):
    """(English, lon, lat, country) of the first of some place names whose site is known, or of the town or province
    whose name begins one (漢山州晝長城, 西原京城, 南原城); None for none."""
    for nm in names:
        e = known_place(nm, k, y)
        if e:
            return e[:4]
        for j in range(len(nm) - 1, 1, -1):
            e = known_place(nm[:j], k, y)
            if e:
                return e[:4]
    return None


def place_of(at, k, y):
    """(English, lon, lat, country) of a place of PLACES, a kingdom's capital, or a tuple."""
    if isinstance(at, tuple):
        return at
    if at in CAPITALS:
        c = capital(at, y)
        return (c[1], c[2], c[3], c[4])
    return PLACES[at][:4]


def reign_words(k, kg, num, y):
    if k in FALL and y > FALL[k]:
        return f'its account of the years after the fall of {OWN[k]} ({y})'
    name = king_en(kg, k)
    if num:
        return f'the year {num} of {name} ({y})'
    return f'the reign of {name} ({y})'


def months(season, month):
    """(first, last) month of the lunar year of a season or month."""
    if month:
        n = month.strip('閏月')
        n = 1 if n == '正' else cnum(n)
        return (n, n)
    if season:
        i = SEASON.index(season)
        return (3 * i + 1, 3 * i + 3)
    return (1, 12)


def quote(c):
    return re.sub(r'「」|『』', '…', c)


def load_known(data):
    """{year: [(label, type)]} of our events in and around Korea, 290 to 945."""
    known = collections.defaultdict(list)
    if not data:
        return known
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < 290 or int(m.group(1)) > 945:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []) + block.get('ongoing', []):
            if re.match(r'tp1g\d+x\d+$', str(e.get('i', ''))):     # ours, from an earlier run
                continue
            y, la, lo = e.get('y'), e.get('la'), e.get('lo')
            if y is None or not (290 <= y <= 945) or la is None or lo is None:
                continue
            if KOREA[0] <= la <= KOREA[1] and KOREA[2] <= lo <= KOREA[3]:
                known[y].append((e.get('l', ''), e.get('t', '')))
    return known


def near(known, y):
    return [x for yy in (y - 1, y, y + 1) for x in known.get(yy, ())]


def known_as(r, known):
    """The label of one of our events that tells a record already, or None."""
    lab, t, y = r['l'], r['t'], r['y']
    if r.get('dup'):
        return next((l for l, _ in near(known, y) if re.search(r['dup'], l)), None)
    if t == 'ruler':
        nm = norm(r['king'])
        return next((l for l, tt in near(known, y) if nm in norm(l) and (
            tt == 'ruler' or re.search(r'king|queen|ruler|throne|reign|crown|ascend|succe', l, re.I))), None)
    if t in ('disaster', 'epidemic', 'other'):
        words = [w for k, w in NATURE_WORDS.items() if k in lab.lower()]
        return next((l for l, _ in known.get(y, ()) if any(re.search(w, l, re.I) for w in words)), None)
    keys = [re.sub(r' (?:Fortress|County|stockade|garrison|Commandery)$', '', w).lower() for w in r.get('pl_en', [])]
    keys = [k for k in keys if len(k) >= 4]
    for l, tt in near(known, y):
        if any(re.search(r'\b' + re.escape(k), l.lower()) for k in keys) and (
                tt in WARLIKE or tt == t or t in ('founding', 'religion')):
            return l
    return None


def fold(recs):
    """Groups of the records that tell one event: a hand-translated one and the records of the rules of its year
    between the same kingdoms (at its place, when they name one), or the same fight in the annals of two kingdoms.
    The head of a group is the hand-translated record, or the one with the longest label."""
    def pn(r):
        return {re.sub(r'(?:城|柵|鎭)$', '', x) for x in r['places']}
    uniq, seen = [], set()
    for r in recs:
        if (r['k'], r['y'], r['l']) not in seen:
            seen.add((r['k'], r['y'], r['l']))
            uniq.append(r)
    groups = [[r] for r in uniq if r['prio'] == 2]
    for r in (r for r in uniq if r['prio'] == 1):
        home = None
        if r['t'] in ('war', 'battle', 'revolt', 'state') and r['sides']:
            for grp in groups:
                q = grp[0]
                if q['y'] != r['y'] or q['t'] == 'ruler':
                    continue
                fights = r['t'] in ('war', 'battle') and q['t'] in ('war', 'battle')
                if q['prio'] == 2:
                    ok = (r['sides'] <= q['sides'] and ((fights and len(q['sides']) >= 2) or r['t'] == q['t'] or
                                                        (r['t'] == 'revolt' and q['t'] == 'war'))
                          and (not r['places'] or pn(r) & pn(q)))
                else:
                    ok = (fights and r['sides'] == q['sides'] and len(r['sides']) >= 2
                          and (pn(r) & pn(q) or (r['k'] != q['k'] and (not r['places'] or not q['places']))))
                if ok and q['mon'][0] <= r['mon'][1] and r['mon'][0] <= q['mon'][1]:
                    home = grp
                    break
        if home:
            home.append(r)
        else:
            groups.append([r])
    out = []
    for grp in groups:
        grp.sort(key=lambda r: (-r['prio'], -len(r['l'])))
        grp[0]['also'] = grp[1:]
        out.append(grp[0])
    return out


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else None
    out_path = (args[args.index('--out') + 1] if '--out' in args
                else os.path.join(TOOLS, 'curated', 'added', 'samguk_sagi.json'))
    verbose = '--verbose' in args
    z = zipfile.ZipFile(io.BytesIO(fetch(UNIHAN, cache_key='unihan|zip', ext='.zip', min_gap=2.0)))
    kr.load(lines=z.read('Unihan_Readings.txt').decode('utf-8').splitlines())
    REIGNS.update(year_tables())
    log = []
    paras = dated_paragraphs(log)
    for x in log:
        print(x, file=sys.stderr)
    recs = []
    hand_words = collections.defaultdict(list)
    for k, y, words, *_ in HAND:
        hand_words[k].extend(words.split('…'))

    # the accessions
    opening = {}
    for k, kg, y, kind, p, note, vol, num in paras:
        if kind == 'first':
            opening[(k, kg)] = (p, vol)
    for k, (kname, _, start) in KINGDOMS.items():
        for core, first, _ in REIGNS[k]:
            if not (start <= first <= 935) or (k, core) not in opening:
                continue
            p, vol = opening[(k, core)]
            intro = quote(p.split('。')[0])
            queen = core in QUEENS
            title = 'Queen' if queen else 'King'
            name = kr.hanja_rr(core)
            d = (f'The year tables (年表) of the Samguk sagi (三國史記) make {first} the first year of {title} {name} '
                 f'({core}王) of {kname}, and the annals of {kname} ({ANNALS[k]}) open the reign: 「{intro}」.')
            recs.append(dict(k=k, y=first, t='ruler', s=2, l=f'{title} {name} of {kname} begins '
                             f'{"her" if queen else "his"} reign', d=d, king=name, vol=vol, at=k, prio=1,
                             sides=frozenset(), places=[], mon=(1, 12)))

    # the rules
    carry, last = None, None
    for k, kg, y, kind, p, note, vol, num in paras:
        if (k, y) in CUT and CUT[(k, y)] in p:
            p = p[:p.index(CUT[(k, y)])]
        for season, month, c in clauses(p, kind):
            if (k, y) != last:
                carry = None
            last = (k, y)
            if any(w in c or c in w for w in hand_words[k]):
                continue
            c = re.sub(r'^(?:是日|是月|[一二三四五六七八九十]+日)，', '', c)
            found = None
            for f in (lambda: war(c, k, y, kg, carry), lambda: battle(c, k, y, kg), lambda: build(c, k, y),
                      lambda: capital_move(c, k, y, kg), lambda: rebellion(c, k, y), lambda: temple(c, k, y)):
                found = f()
                if found:
                    break
            if found and found[0] == 'war':
                carry = found[4]
            for t, label, places, tk, subj in ([found] if found else nature(c, k, y)):
                when = '' if re.search(MONTH_RE, c) else month_en(season, month)
                cite = f'{reign_words(k, kg, num, y)}{", " + when if when else ""}: 「{quote(c)}」'
                d = f'Recorded in the Samguk sagi (三國史記), annals of {OWN[k]} ({ANNALS[k]}), {cite}.'
                if note:
                    d += f' Dated {y}: {note}.'
                mon = months(season, month) if when else (1, 12)
                if t == 'battle':
                    sides = frozenset(subj[0])
                else:
                    sides = frozenset((subj[0] if subj else []) + ([tk] if tk else []))
                recs.append(dict(k=k, y=y, t=t, s=1, l=label, d=d, vol=vol, at=tk or k, places=places, prio=1,
                                 sides=sides, cite=cite, mon=mon))

    # the hand-translated events
    for k, y, words, t, s, at, sides, dup, label in HAND:
        w1, _, w2 = words.partition('…')
        w2 = w2 or w1
        hit = [(kg, num, p, vol, yy) for kk, kg, yy, kind, p, note, vol, num in paras
               if kk == k and w1 in p and w2 in p[p.index(w1):] and (yy == y or (k, yy) in CUT)]
        if not hit:
            raise SystemExit(f'HAND: the annals of {OWN[k]} of {y} do not have {words}')
        kg, num, p, vol, py = hit[0]
        i = p.index(w1)
        j = p.index(w2, i) + len(w2)
        cut = CUT.get((k, py))
        when = ''
        if py == y and not (cut and cut in p and p.index(cut) < i):
            m = list(re.finditer(r'([春夏秋冬])?(' + MONTH_RE + ')', p[:i]))
            if m:
                when = month_en(m[-1].group(1), m[-1].group(2))
            reign = reign_words(k, kg, num, y)
        else:
            reign = f'its account of the years after the fall of {OWN[k]} ({y})'
        a = p.rfind('。', 0, i) + 1
        b = p.find('。', j)
        b = len(p) if b < 0 else b
        q = p[a:b].strip('\u3000 ')
        if b - a > 200:
            e1 = p.find('。', i)
            a2 = p.rfind('。', 0, j - 1) + 1
            q = p[a:e1].strip('\u3000 ') + '…' + p[a2:b].strip('\u3000 ') if e1 < a2 else q
        d = (f'Recorded in the Samguk sagi (三國史記), annals of {OWN[k]} ({ANNALS[k]}), {reign}'
             f'{", " + when if when else ""}: 「{quote(q)}」.')
        places = [at] if isinstance(at, str) and at not in CAPITALS else []
        recs.append(dict(k=k, y=y, t=t, s=s, l=label, d=d, vol=vol, at=at, places=places, prio=2,
                         sides=frozenset(sides.split()), dup=dup, mon=(1, 12)))

    kept = fold(recs)

    # our events
    known = load_known(data)
    final, dropped = [], collections.Counter()
    for r in kept:
        r['pl_en'] = [x for x in (place_en(p, r['k'], r['y']) for p in r['places']) if x]
        match = known_as(r, known)
        if match:
            dropped[r['t']] += 1
            if verbose:
                print(f'known: {r["y"]} {r["l"]}  <=  {match}', file=sys.stderr)
            continue
        final.append(r)
    print(f'{len(recs)} records, {len(kept)} after folding twins, {len(final)} not in our events '
          f'(left out as known: {dict(dropped)})', file=sys.stderr)

    events = []
    final.sort(key=lambda r: (r['y'], 'SGB'.index(r['k']), -r['prio']))
    for n, r in enumerate(final, 1):
        if r['prio'] == 2:
            spot = place_of(r['at'], r['k'], r['y'])
        else:
            spot = locate(r['places'], r['k'], r['y']) if r['places'] else None
        en, lon, lat, cc = spot or place_of(r['at'], r['k'], r['y'])
        d = r['d']
        told = set()
        for q in r.get('also', []):
            if q['k'] != r['k'] and q['k'] not in told:
                told.add(q['k'])
                d += f' The annals of {OWN[q["k"]]} ({ANNALS[q["k"]]}) tell it too, {q["cite"]}.'
        if r['places'] and not spot:
            d += f' The map puts it at {en}, for want of the site.'
        events.append({'i': f'tp1g{r["y"]}x{n}', 'l': r['l'], 'y': r['y'], 't': r['t'], 's': r['s'],
                       'src': page_url(f'{BOOK}/卷{r["vol"]:02d}'), 'srcn': f'Samguk sagi, annals of {OWN[r["k"]]}',
                       'ds': 'public domain', 'd': d, 'lo': lon, 'la': lat, 'loc': en, 'ap': 1, 'mc': cc})
    obj = {'source': ('Samguk sagi (三國史記), the annals (本紀) and year tables (年表), the text of Wikisource (public '
                      'domain), ' + page_url(BOOK) + ', with the Korean readings of the Unicode Han Database (Unihan), '
                      'as tools/samguk_sagi.py reads them'), 'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    print(f'wrote {len(events)} events to {out_path}', file=sys.stderr)
    if kr.MISSING:
        print('characters without a Korean reading: ' + ''.join(sorted(kr.MISSING)), file=sys.stderr)


if __name__ == '__main__':
    main()
