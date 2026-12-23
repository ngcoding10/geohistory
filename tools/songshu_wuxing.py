#!/usr/bin/env python3
"""Disasters of 420 to 479 in south China from the treatise of the Five Elements (五行志, 卷三十至三十四) of the Book of
Song (宋書, by Shen Yue), placed at the provinces (州), commanderies, counties and landmarks it names.  The text is the
punctuated one of Wikisource (維基文庫點校本, public domain; Wikisource marks these volumes as not yet proofread);
the seats are set by hand (PROV, UNITS, TOWNS, LANDMARK).

What it reads.  The treatise goes on from the Book of the Later Han's: under each heading it tells the omens of Wei,
Wu and the Jin, then those of the Liu Song.  The Wei's, Wu's and the Jin's are the Book of Jin's (we have them from
tools/jinshu_wuxing.py) and are not read; the Song's begin under each heading with a reign of the Song (宋文帝元嘉…)
or one of its eras.  泰始 is both the Jin's era (265-274) and the Song's (465-471): it is the Song's after a sentence of
the Song under its heading, or under the Song's 明帝, and else the Jin's (泰始七年十二月，大雪: 271).  A sentence is
read as a disaster of the kinds of its heading (SECTIONS) as tools/houhanshu_wuxing.py reads the Book of the Later
Han's: the words of its kind and, for winds, frosts, snows, rains and fires, the harm it did.  The sentences that tell
what an omen foretold (七年，右將軍到彥之率師入河) and the comments (是時…之應也) are not records.  A date of two
years (元嘉十九年、二十年) is put in the first, and the record says so.

Places.  The Song's provinces at their seats (雍州 at Xiangyang, 南徐州 at Jingkou, 南兗州 at Guangling, 豫州 at
Shouyang), its commanderies at theirs (淮南 at Yuhu, south of the Yangtze, where it had been moved), counties and
towns (壽陽, 盱眙, 溧陽, 於潛, 桐廬), landmarks (石頭, the fort of Jiankang; the Chuning mausoleum and Mount Zhong),
two regions (東諸郡, the commanderies east of the capital; 揚州諸郡) and the capital, Jiankang (京邑, 京都, 京師).  A
commandery a county is named after (吳郡桐廬縣) gives way to it.  An earthquake that names no place is put at the
capital, as felt there; any other sentence with no place is left out.  Records are clustered, folded and checked
against our events as in tools/houhanshu_wuxing.py.

Output: tools/curated/added/songshu_wuxing.json, ids tp1ls{year}x{n}.  Usage:
    python3 tools/songshu_wuxing.py --data data [--out FILE]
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
BOOK = '宋書 (維基文庫點校本)'
VOLS = ('30', '31', '32', '33', '34')
log = S.log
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


# ---------------------------------------------------------------- dates
SONG_ERAS = [('永初', 420, 422), ('景平', 423, 424), ('元嘉', 424, 453), ('孝建', 454, 456), ('大明', 457, 464),
             ('永光', 465, 465), ('景和', 465, 465), ('泰始', 465, 471), ('泰豫', 472, 472), ('元徽', 473, 477),
             ('昇明', 477, 479)]
ERA_EN = {'永初': 'Yongchu', '景平': 'Jingping', '元嘉': 'Yuanjia', '孝建': 'Xiaojian', '大明': 'Daming',
          '永光': 'Yongguang', '景和': 'Jinghe', '泰始': 'Taishi', '泰豫': 'Taiyu', '元徽': 'Yuanhui',
          '昇明': 'Shengming'}
SONG = {z: (z, a, b) for z, a, b in SONG_ERAS}
VARIANT = {'太始': '泰始', '升明': '昇明', '太豫': '泰豫'}      # 明帝太始二年: the text writes both
SONG.update({v: SONG[z] for v, z in VARIANT.items()})
# the eras of Wei, Shu, Wu and the Jin, read only to know a sentence is not the Song's
OTHER_ERAS = ('黃初 太和 青龍 景初 正始 嘉平 正元 甘露 景元 咸熙 章武 建興 延熙 景耀 炎興 黃武 黃龍 嘉禾 赤烏 太元 神鳳 五鳳 '
              '太平 永安 元興 寶鼎 建衡 鳳皇 天冊 天璽 天紀 咸寧 太康 太熙 永熙 永平 元康 永康 永寧 太安 建武 永興 光熙 '
              '永嘉 太興 大興 永昌 太寧 咸和 咸康 建元 永和 升平 隆和 興寧 咸安 寧康 隆安 義熙 元熙').split()
ERA_RE = '|'.join(sorted(set(SONG) | set(OTHER_ERAS), key=len, reverse=True))
RULER_RE = re.compile(r'^(?P<dyn>宋|晉|魏|吳|蜀|漢)?(?P<ruler>孝武帝|孝武|前廢帝|後廢帝|廢帝|少帝|文帝|明帝|順帝|從帝|'
                      r'武帝|(?<=晉)武|惠帝|懷帝|愍帝|元帝|成帝|康帝|穆帝|哀帝|簡文帝|安帝|恭帝|海西公|齊王|景帝|大帝)?')
CAPITAL_EN = ('the capital, Jiankang (Nanjing)', 118.78, 32.05)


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
PROV = {'揚': ('Yang province (Jiankang, Nanjing)', 118.78, 32.05),
        '南徐': ('South Xu province (Jingkou, Zhenjiang)', 119.45, 32.20),
        '南兗': ('South Yan province (Guangling, Yangzhou)', 119.43, 32.40),
        '豫': ('Yu province (Shouyang, Shou county)', 116.78, 32.57),
        '南豫': ('South Yu province (Gushu, Dangtu)', 118.49, 31.56),
        '雍': ('Yong province (Xiangyang)', 112.14, 32.02),
        '兗': ('Yan province (Xiaqiu, Yanzhou)', 116.83, 35.55),
        '徐': ('Xu province (Pengcheng, Xuzhou)', 117.18, 34.26),
        '青': ('Qing province (Dongyang, Qingzhou)', 118.47, 36.69),
        '冀': ('Ji province (Licheng, Jinan)', 117.02, 36.67),
        '江': ('Jiang province (Xunyang, Jiujiang)', 115.98, 29.70),
        '荊': ('Jing province (Jiangling)', 112.19, 30.35),
        '郢': ('Ying province (Xiakou, Wuhan)', 114.30, 30.55),
        '湘': ('Xiang province (Linxiang, Changsha)', 112.97, 28.20),
        '梁': ('Liang province (Nanzheng, Hanzhong)', 107.03, 33.07),
        '益': ('Yi province (Chengdu)', 104.06, 30.66),
        '廣': ('Guang province (Panyu, Guangzhou)', 113.27, 23.13)}
UNITS = {'丹陽': ('Danyang (Jiankang, Nanjing)', 118.78, 32.05),
         '淮南': ('Huainan (Yuhu, Dangtu)', 118.49, 31.56),
         '吳': ('Wu commandery (Suzhou)', 120.62, 31.32),
         '吳興': ('Wuxing (Wucheng, Huzhou)', 120.09, 30.87),
         '義興': ('Yixing (Yangxian, Yixing)', 119.82, 31.36),
         '會稽': ('Kuaiji (Shanyin, Shaoxing)', 120.58, 30.00),
         '晉陵': ('Jinling (Changzhou)', 119.95, 31.78),
         '魯': ('Lu commandery (Qufu)', 116.99, 35.58)}
TOWNS = {'壽陽': ('Shouyang (Shou county)', 116.78, 32.57), '盱眙': ('Xuyi', 118.52, 33.00),
         '溧陽': ('Liyang', 119.48, 31.42), '於潛': ("Yuqian (Lin'an)", 119.41, 30.22),
         '桐廬': ('Tonglu', 119.69, 29.79), '彭城': ('Pengcheng (Xuzhou)', 117.18, 34.26),
         '京口': ('Jingkou (Zhenjiang)', 119.45, 32.20)}
LANDMARK = {'石頭': ('Shitou, the fort of Jiankang (Nanjing)', 118.74, 32.06, ''),
            '初寧陵': ('the Chuning mausoleum (Nanjing)', 118.93, 32.10,
                    ' The Chuning mausoleum (初寧陵) was the tomb of the Song\'s founder, east of Jiankang.'),
            '鍾山': ('Mount Zhong (Nanjing)', 118.84, 32.07, '')}
REGION = {'東諸郡': ('the eastern commanderies (Wu, Wuxing, Kuaiji)', 120.30, 30.60,
                  " It names the commanderies east of the capital (東諸郡: Wu, Wuxing, Yixing, Kuaiji and their "
                  "neighbours): the map puts it at their middle."),
          '揚州諸郡': ('the commanderies of Yang province', 119.90, 30.80,
                   " It names the commanderies of Yang province (揚州諸郡, the capital's and those east of it): the map "
                   "puts it at their middle.")}
CAPITAL = ('京邑', '京都', '京師')
SEP = '、'
TITLE = r'刺史|太守|內史|王|公|侯|為'
LABEL_HAND = {'風吹初寧陵': 'A storm broke the marker of the Chuning mausoleum and threw down a tower on Mount Zhong'}


def alt(words):
    return '|'.join(re.escape(w) for w in sorted(words, key=len, reverse=True))


class Gazetteer:
    def __init__(self):
        p, u = alt(PROV), alt(UNITS)
        self.plist = re.compile(rf'(?P<items>(?:(?:{p})州?{SEP})*(?:{p}))(?P<n>{COUNT}+)?州(?!諸郡)')
        self.ulist = re.compile(rf'(?P<items>(?:(?:{u})郡?{SEP})*(?:{u}))(?:{COUNT}+郡|郡)')
        singles = [x for x in UNITS if len(x) > 1] + list(TOWNS) + [t + '縣' for t in TOWNS] + list(LANDMARK) + \
            list(REGION) + list(CAPITAL)
        self.single = re.compile(rf'(?P<w>{alt(singles)})')
        self.split_p = re.compile(alt(PROV))
        self.split_u = re.compile(alt(UNITS))
        self.how = collections.Counter()

    def sites(self, body):
        masked = list(body)
        found = []

        def take(rx, kind):
            for m in rx.finditer(''.join(masked)):
                found.append((m.start(), m.end(), kind, m))
                for i in range(m.start(), m.end()):
                    masked[i] = '　'
        take(re.compile(alt(REGION)), 'region')
        take(self.plist, 'plist')
        take(self.ulist, 'ulist')
        take(self.single, 'single')
        found.sort(key=lambda f: f[0])
        out = []
        for idx, (a, e, kind, m) in enumerate(found):
            nxt = found[idx + 1] if idx + 1 < len(found) else None
            qualifies = nxt is not None and nxt[0] == e and nxt[2] == 'single'
            titled = bool(re.match(TITLE, body[e:e + 2]))
            if kind == 'region':
                en, lon, lat, _ = REGION[m.group(0)]
                out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'region', 'zh': m.group(0)})
            elif kind == 'plist':
                if titled or qualifies:
                    continue
                for st in self.split_p.findall(m.group('items')):
                    en, lon, lat = PROV[st]
                    self.how['province'] += 1
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'prov', 'zh': st + '州', 'stem': st})
            elif kind == 'ulist':
                if titled or qualifies:
                    continue                           # 吳郡桐廬縣: the county
                for st in self.split_u.findall(m.group('items')):
                    en, lon, lat = UNITS[st]
                    self.how['commandery'] += 1
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'unit', 'zh': st})
            else:
                w = m.group('w')
                key = w[:-1] if w.endswith('縣') and w[:-1] in TOWNS else w
                if titled:
                    continue
                if key in CAPITAL:
                    en, lon, lat = CAPITAL_EN
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'capital', 'zh': w})
                elif key in LANDMARK:
                    en, lon, lat, _ = LANDMARK[key]
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'landmark', 'zh': key})
                elif key in TOWNS:
                    en, lon, lat = TOWNS[key]
                    self.how['town'] += 1
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'town', 'zh': key})
                elif key in REGION:
                    en, lon, lat, _ = REGION[key]
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'region', 'zh': key})
                else:
                    if qualifies:
                        continue
                    en, lon, lat = UNITS[key]
                    self.how['commandery'] += 1
                    out.append({'en': en, 'lon': lon, 'lat': lat, 'kind': 'unit', 'zh': key})
        uniq = []
        for s in out:
            s['cc'] = 'CN'
            if not any(S.km((s['lon'], s['lat']), (x['lon'], x['lat'])) < 8 for x in uniq):
                uniq.append(s)
        return uniq


# ---------------------------------------------------------------- the sentences
SECTIONS = {'恆雨': (('floods', 'a storm', 'rains'), 'the constant rains (恆雨)'),
            '恆暘': (('drought', 'famine'), 'the droughts (恆暘)'),
            '火不炎上': (('fire',), 'the fires (火不炎上)'),
            '水不潤下': (('floods',), 'the floods (水不潤下)'),
            '恆寒': (('hail', 'snow', 'frost'), 'the cold (恆寒)'),
            '蝗蟲': (('locusts',), 'the locusts (蝗蟲)'),
            '稼穡不成': (('famine',), 'the failed harvests (稼穡不成)'),
            '恆風': (('a storm',), 'the winds (恆風)'),
            '蠃蟲之孽': (('crop pests', 'rodents'), 'the crop pests (蠃蟲之孽)'),
            '地震': (('earthquake',), 'the earthquakes (地震)'),
            '山崩地陷裂': (('landslides',), 'the landslides (山崩地陷裂)'),
            '疾疫': (('epidemic',), 'the epidemics (疾疫)')}
WORDS = dict(S.WORDS)
WORDS['a storm'] = (S.WORDS['a storm'][0], S.WORDS['a storm'][1] + r'|摧|倒|殺', S.WORDS['a storm'][2])
WORDS['landslides'] = (r'山[^，。；]{0,4}(?:崩|頹|裂)|崩[^，。；]{0,2}山|(?:崖|岸)[^，。；]{0,2}(?:崩|隕)|'
                       r'地(?:陷|裂|坼)|地[^，。；]{0,4}(?:陷|裂|坼)', None, r'廟|陵崩|門|墉|齋|柱|如水有影')
WORDS['earthquake'] = (r'地[^，。；]{0,3}震|(?<!雷)震(?:裂|動|壞)|(?<!雷)大震|地[^，。；]{0,5}動', None, None)
NOUN = dict(S.NOUN)
EN_WORDS = dict(S.EN_WORDS)
MONTH = S.MONTH
DATE_TOKEN = (r'(?:(?P<era>' + ERA_RE + r')?(?P<year>元|[' + NUMS + r']+)年|(?P<era2>' + ERA_RE + r')(?P<when>初|中|末)|'
              r'(?P<this>是歲|是年|是月|是日|是夕|是夜|其明年|明年|翌日|是春|是夏|是秋|是冬|其年|其月|其日)|'
              r'(?P<month>' + MONTH + r')|(?P<season>[春夏秋冬])(?![^，。]{0,6}州)|'
              r'(?P<day>[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥](?:朔|晦)?|朔(?![、州])|晦)|'
              r'(?:初|上|中|下)旬|[一二三四五六七八九十]+日|夜|晝|旦)')
DATE_RE = re.compile(r'^(?:(?:' + DATE_TOKEN + r')[、，]?)+')
COMMENT = (r'是時|於時|之應|之罰|之咎|之象|之妖|之徵|徵也|之驗|其應|天戒|天意|若曰|京房|劉向|劉歆|班固|洪範|說曰|傳曰|'
           r'占曰|茲謂|厥|《|『|』|^時|^此|^初|^故|^其後|^後|^然|^蓋|^一曰|^或曰|^及|^至|^先是|以為|識者')
CUT = r'，(?=此|是時|於時|是其|是為|故(?!鄣)|蓋(?!地)|天戒|京房|先是|時)'
REALM = r'天下|四方'


def harmful(kind, body):
    words, harm, undo = WORDS[kind]
    if not re.search(words, body):
        return False
    if undo and re.search(undo, body):
        return False
    return not harm or bool(re.search(harm, body))


def parts():
    """[(volume, heading, paragraph)] of the treatise."""
    out = []
    for vol in VOLS:
        head = None
        for line in clean(page(vol)).split('\n'):
            line = line.strip().lstrip('　 ')
            h = re.match(r'^=+\s*([^=]+?)\s*=+$', line)
            if h:
                head = h.group(1).strip('【】')
                continue
            if line and not line.startswith(('{{', '|', '}}', '__')):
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
        out.append(cur)
    return [x.strip() for x in out if x.strip()]


def sentences():
    """(vol, part, era, year, month, sentence, body, dated, paragraph, told, span) of the treatise, the Song's with
    their year, the others' with None.  A paragraph starts from the date of the first sentence of the paragraph
    before: the omens' sequels (七年，右將軍到彥之率師入河) do not carry their dates on."""
    pid = 0
    last_part = None
    saved = (None, None, None, None)                     # state, era, year, month
    for vol, part, p in parts():
        pid += 1
        if part != last_part:
            saved = (None, None, None, None)
            last_part = part
        state, era, year, month = saved
        after_comment = False
        for n, sent in enumerate(clauses(p)):
            r = RULER_RE.match(sent)
            dyn, ruler = (r.group('dyn'), r.group('ruler')) if r else (None, None)
            rest = sent[r.end():] if r and DATE_RE.match(sent[r.end():]) else sent
            if rest is sent:
                dyn = ruler = None
            m = DATE_RE.match(rest)
            dated = bool(m and m.group(0))
            dayonly = dated and all(t.group('day') or not t.group(0).strip('，、')
                                    for t in re.finditer(DATE_TOKEN, m.group(0)))
            if not dated and (re.search(COMMENT, rest) or after_comment):
                after_comment = True
            elif dated and not dayonly:
                after_comment = False
            span = None
            if dated:
                if dyn == '宋':
                    state = 'song'
                elif dyn:
                    state = 'other'
                years = []
                for mm in re.finditer(DATE_TOKEN, m.group(0)):
                    z = mm.group('era') or mm.group('era2')
                    if z:
                        if SONG.get(z, (None,))[0] == '泰始':
                            song = ruler == '明帝' or (state == 'song' and ruler not in ('武帝', '武'))
                        else:
                            song = z in SONG and dyn in (None, '宋')
                        state = 'song' if song else 'other'
                        era = SONG[z] if song else None
                        month = None
                    if mm.group('year'):
                        k = S.cnum(mm.group('year'))
                        year = era[1] + k - 1 if state == 'song' and era and k <= era[2] - era[1] + 1 else None
                        years.append(year)
                        month = None
                    elif mm.group('era2'):
                        year = era[1] if (state == 'song' and era and mm.group('when') == '初') else None
                        month = None
                    if mm.group('this') in ('明年', '其明年') and year is not None:
                        year += 1
                        month = None
                    if mm.group('month'):
                        month = mm.group('month')
                    if mm.group('season'):
                        month = mm.group('season')
                if len(years) == 2 and '年、' in m.group(0) and None not in years:
                    span = years[1]                     # 元嘉十九年、二十年: the first year, and the record says so
                    year = years[0]
            if n == 0 and not dated:
                year = None                             # an entry starts with its date: else it is not dated
            if n == 0:
                saved = (state, era, year, month)
            yield (vol, part, era, year if state == 'song' else None, month, sent,
                   rest[m.end():] if dated else rest, dated, pid, after_comment and (dayonly or not dated), span)


def year_en(era, y):
    return f'the {S.ordinal(y - era[1] + 1)} year of {ERA_EN[era[0]]} ({y})'


# ---------------------------------------------------------------- records
def read(gaz):
    out = []
    left = collections.Counter()
    order = 0
    rows = list(sentences())
    made = set()
    used = set()
    for i, (vol, part, era, year, month, sent, body, dated, pid, told, span) in enumerate(rows):
        if part not in SECTIONS or i in used:
            continue
        if year is None:
            left['not of the Song (or no year)'] += 1
            continue
        if (not dated and re.search(COMMENT, body)) or told:
            left['a comment of the treatise'] += 1
            continue
        core = re.split(CUT, body)[0]
        kind = next((k for k in SECTIONS[part][0] if harmful(k, core)), None)
        more = []
        for j in range(i + 1, min(i + 3, len(rows))):
            if rows[j][8] != pid or rows[j][7] or re.search(COMMENT, rows[j][6]):
                break
            more.append(j)
        if kind is None and dated:
            for k in SECTIONS[part][0]:            # 壽陽驟雨，有回風雲霧…。當其衝者，室屋樹木摧倒。
                words, harm, undo = WORDS[k]
                if not harm or not re.search(words, core) or (undo and re.search(undo, core)):
                    continue
                for x, j in enumerate(more):
                    if re.search(harm, re.split(CUT, rows[j][6])[0]):
                        kind = k
                        more = more[:x + 1]
                        break
                if kind:
                    break
        elif kind is not None:
            harm = WORDS[kind][1]
            more = [j for j in more[:1] if harm and re.search(harm, re.split(CUT, rows[j][6])[0])]
        if kind is None:
            left['not a disaster (or no harm told)'] += 1
            continue
        if kind is not None and more:
            sent += ''.join(rows[j][5] for j in more)       # 風吹初寧陵隧口左標折。鍾山通天臺新成，飛倒…
            core += '，' + '，'.join(re.split(CUT, rows[j][6])[0] for j in more)
            used.update(more)
        if not dated and i and rows[i - 1][8] == pid and rows[i - 1][7] and (i - 1) not in made:
            sent = rows[i - 1][5] + sent
        sites = gaz.sites(core)
        note = None
        if not sites:
            if kind == 'earthquake':
                sites = [{'en': CAPITAL_EN[0], 'lon': CAPITAL_EN[1], 'lat': CAPITAL_EN[2], 'kind': 'capital',
                          'zh': '', 'cc': 'CN'}]
                note = ('noplace',)
            elif re.search(REALM, core):
                sites = [{'en': CAPITAL_EN[0], 'lon': CAPITAL_EN[1], 'lat': CAPITAL_EN[2], 'kind': 'realm',
                          'zh': '', 'cc': 'CN'}]
                note = ('realm',)
            else:
                left['no place we can tell'] += 1
                log('no place:', year, kind, sent[:40])
                continue
        cs = S.clusters(sites, 400 if kind == 'earthquake' else 150)
        made.add(i)
        for k, c in enumerate(cs):
            order += 1
            out.append({'vol': vol, 'part': part, 'kind': kind, 'era': era, 'y': year, 'month': month, 'sent': sent,
                        'sites': c, 'others': [s for j, cc in enumerate(cs) if j != k for s in cc], 'note': note,
                        'order': order, 'span': span})
    return out, left


def load_known(data):
    """{year: [(label, lon, lat)]} of our disasters in East Asia, 410 to 490 (but ours, tp1ls…)."""
    known = collections.defaultdict(list)
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < 410 or int(m.group(1)) > 490:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []):
            if str(e.get('i', '')).startswith('tp1ls'):
                continue
            y, lo, la = e.get('y'), e.get('lo'), e.get('la')
            if y is None or lo is None or la is None or not 410 <= y <= 490:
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


def names_song(c, most=4):
    if len(c) == 1:
        return short_en(c[0]) if c[0]['kind'] == 'region' else c[0]['en']
    names = [short_en(s) for s in c]
    if len(names) > most:
        return ', '.join(names[:3]) + f', and {len(names) - 3} more'
    if all(s['kind'] == 'prov' for s in c):
        return S.join_en([n[:-len(' province')] for n in names]) + ' provinces'
    return S.join_en(names)


def place_note(s0):
    if s0['kind'] == 'prov':
        return " The map puts it at the province's seat."
    if s0['kind'] == 'unit':
        note = " The map puts it at the commandery's seat."
        if s0['zh'] == '淮南':
            note += ' Huainan commandery had been moved south of the Yangtze, to Yuhu, under the Jin (僑立淮南郡於江南于湖).'
        return note
    if s0['kind'] == 'landmark':
        return LANDMARK[s0['zh']][3]
    if s0['kind'] == 'region':
        return REGION[s0['zh']][3]
    return ''


def record(r, n, folded):
    c = r['sites']
    s0 = c[0]
    when = year_en(r['era'], r['y']) + (', ' + S.month_en(r['month']) if r['month'] else '')
    hand = next((LABEL_HAND[h] for h in LABEL_HAND if h in r['sent']), None)
    noun = NOUN[r['kind']]
    if r['kind'] == 'drought' and re.search(r'飢|饑', r['sent']):
        noun = 'Drought and famine'
    note = r['note']
    if hand:
        label = hand
    elif s0['kind'] == 'realm':
        label = f'{noun} across the realm'
    elif s0['kind'] == 'landmark':
        label = f'{noun} at {names_song(c)}' if r['kind'] != 'floods' else f'{noun} in {names_song(c)}'
    else:
        label = f'{noun} in {names_song(c)}'
    d = (f"Recorded in the Book of Song (宋書), the treatise of the Five Elements (五行志), among "
         f"{SECTIONS[r['part']][1]}: {when}: {S.quote_of(r['sent'])}.")
    if r['span']:
        d += f" It tells of {r['y']} and {r['span']}: the map puts it in {r['y']}."
    if note and note[0] == 'noplace':
        d += f" It names no place: the map puts it at {CAPITAL_EN[0]}."
    elif note and note[0] == 'realm':
        d += f" It tells of the whole realm: the map puts it at {CAPITAL_EN[0]}."
    else:
        d += place_note(s0)
    if len(c) > 1:
        d += ' The places named here: ' + S.join_en([s['en'] for s in c]) + '.'
    if r['others']:
        d += ' It names ' + S.join_en([s['en'] for s in r['others']]) + ' too.'
    if folded:
        times = len(folded)
        months = list(dict.fromkeys(S.month_en(f['month']) for f in folded if f['month']))
        d += (' The treatise tells of it ' + ('once more' if times == 1 else f'{times} more times') + ' that year' +
              (' (' + ', '.join(months) + ')' if months else '') + '.')
    return {'i': f"tp1ls{r['y']}x{n}", 'l': label, 'y': r['y'],
            't': 'epidemic' if r['kind'] == 'epidemic' else 'disaster', 's': 1, 'src': link(r['vol']),
            'srcn': f"Book of Song, treatise of the Five Elements (vol. {int(r['vol'])})", 'ds': 'public domain',
            'd': d, 'lo': round(s0['lon'], 3), 'la': round(s0['lat'], 3), 'ap': 1, 'mc': s0.get('cc') or 'CN'}


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else os.path.join(TOOLS, '..', 'data')
    out_path = args[args.index('--out') + 1] if '--out' in args else os.path.join(TOOLS, 'curated', 'added',
                                                                                 'songshu_wuxing.json')
    S.load_trad()
    gaz = Gazetteer()
    recs, left = read(gaz)
    log('places:', dict(gaz.how))
    groups = collections.OrderedDict()
    for r in recs:
        groups.setdefault((r['y'], r['kind'], r['sites'][0]['en']), []).append(r)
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
    for d in dropped:
        log('known:', *d)
    log(f'{len(recs)} records before folding; {len(events)} written; {len(dropped)} already in our events')
    log(' '.join(f'{k}:{v}' for k, v in by.most_common()))
    obj = {'source': ('the Book of Song (宋書), the treatise of the Five Elements (五行志), the punctuated text of '
                      'Wikisource (public domain), https://zh.wikisource.org/wiki/' +
                      urllib.parse.quote(BOOK.replace(' ', '_')) + ', as tools/songshu_wuxing.py reads it'),
           'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    log('wrote', out_path)


if __name__ == '__main__':
    main()
