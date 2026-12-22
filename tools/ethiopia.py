#!/usr/bin/env python3
"""Ethiopia, 1413-1840: royal chronicles and eyewitnesses, from public-domain books on the Internet Archive.

    B  the short chronicle of the kings, translated by Rene Basset, "Etudes sur l'histoire d'Ethiopie", Journal
       asiatique, 7e serie, vol. 18 (1881), pp. 93-183 and 285-389 (to 1729); N is told by Basset in his notes on it
    P  the reign of Fasilides (1632-1667), translated by Jules Perruchon, Revue semitique 6 (1898), pp. 84-92
    J  James Bruce, Travels to Discover the Source of the Nile, 2nd ed., vol. 4 (1804), who retold the royal annals
       of 1730-1769 and heard the last years from men who had been there
    A  Francisco Alvares, priest of the Portuguese embassy of 1520-1526, translated by Lord Stanley of Alderley,
       "Narrative of the Portuguese Embassy to Abyssinia" (Hakluyt Society, 1881)
    C  Miguel de Castanhoso, one of the 400 men of Cristovao da Gama, translated by R. S. Whiteway, "The Portuguese
       Expedition to Abyssinia in 1541-1543" (Hakluyt Society, 1902)
    W  the royal chronicle of 1769-1840, translated by H. Weld Blundell, "The Royal Chronicle of Abyssinia,
       1769-1840" (Cambridge, 1922)

What is taken is chosen by hand (PICKS, at the end): each block has a head with the source, the date, the type and the
place, a label, the passage (our English of the French, or the words of the English books), and after "=" the French
words of the scan it translates. Those words must stand on the scanned pages (the _djvu.xml files): letters are
compared without accents, spaces and signs, since the scans are poor, and the tool stops when they are not there. The
page found is the page cited. Of the English books the quotation itself is looked for. "%" gives words for a date that
is not a day or a reign year, "~" our note.

Dates are the Ethiopian calendar's, turned into ours here: 13 months, the year of the Incarnation beginning on 29 or
30 August, 7 or 8 years behind ours.  "D31" is year 31 of a reign (KINGS), "=1541" a year of ours set by hand.  A day
gives the day, a month or a reign year only the year (of a reign year the later of the two it touches).  Days before
15 October 1582 are Julian.  Of the 17 weekdays that stand beside a date in the quotations 16 fit (--weekdays); the
other, a Thursday for 7 genbot 1609, is a day off.

In the quotations the old names for some peoples, now felt as insults, are replaced in square brackets.  Names of
people and places have their usual English forms.  Labels, places and notes are ours.

Output tools/curated/added/ethiopia.json, ids tp1et{year}x{n}, n counted within the year.

    python3 tools/ethiopia.py [--out FILE] [--weekdays]
"""
import collections
import datetime
import difflib
import html
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fetch  # noqa: E402

TOOLS = os.path.dirname(os.path.abspath(__file__))
IDS = 'tp1et'

# scan: item, page file, and the stretches searched: (first printed page, last, leaf - printed page)
BASSET = [('in.ernet.dli.2015.317244', '2015.317244.Journal-Asiatique_djvu.xml', [(93, 183, 4), (285, 389, 4)]),
          ('in.gov.ignca.26211', '26211_djvu.xml', [(93, 183, 0), (285, 389, 0)])]
SCANS = {'B': BASSET, 'N': BASSET,
         'P': [('in.ernet.dli.2015.533701', '2015.533701.revue-semitique_djvu.xml', [(84, 92, 6)])],
         'J': [('b22012254_0004', 'b22012254_0004_djvu.xml', [(95, 200, 17)])],
         # (the book has no pages 305 and 306, and in this scan the leaves of 308-321 are out of order)
         'A': [('narrativeofportu00alvarich', 'narrativeofportu00alvarich_djvu.xml',
                [(1, 304, 33), (307, 307, 31), (308, 309, 35), (310, 311, 31), (312, 313, 27), (314, 315, 31),
                 (316, 317, 35), (318, 319, 31), (320, 321, 27), (322, 410, 31)])],
         'C': [('portugueseexpedi00whitrich', 'portugueseexpedi00whitrich_djvu.xml', [(3, 104, 135)])],
         'W': [('royalchronicleof00welduoft', 'royalchronicleof00welduoft_djvu.xml', [(203, 492, 5)])]}
ENGLISH = 'JACW'   # sources whose own words are quoted
TOLD = {'B': 'Recorded in the short chronicle of the kings of Ethiopia (French translation by R. Basset, 1881, {p}; '
             'English ours)',
        'N': 'Told by R. Basset in his notes on the short chronicle of the kings of Ethiopia (1881, {p}; English '
             'ours)',
        'P': 'Recorded in the chronicle of Emperor Fasilides (French translation by J. Perruchon, 1898, {p}; English '
             'ours)',
        'J': 'Told by James Bruce (Travels to Discover the Source of the Nile, 2nd ed., vol. 4, 1804, {p})',
        'A': 'Told by Francisco Álvares, the priest of the Portuguese embassy (transl. Lord Stanley of Alderley, '
             '1881, {p})',
        'C': 'Told by Miguel de Castanhoso, who was there with the Portuguese (transl. R. S. Whiteway, 1902, {p})',
        'W': 'Recorded in the royal chronicle of Ethiopia (transl. H. Weld Blundell, 1922, {p})'}
CITED = {'B': "R. Basset, Études sur l'histoire d'Éthiopie (1881), {p}",
         'N': "R. Basset, Études sur l'histoire d'Éthiopie (1881), {p}",
         'P': 'J. Perruchon, Le règne de Fasiladas (1898), {p}',
         'J': 'J. Bruce, Travels to Discover the Source of the Nile, vol. 4 (1804), {p}',
         'A': 'F. Álvares, Narrative of the Portuguese Embassy to Abyssinia (1881), {p}',
         'C': 'R. S. Whiteway, The Portuguese Expedition to Abyssinia in 1541–1543 (1902), {p}',
         'W': 'H. Weld Blundell, The Royal Chronicle of Abyssinia, 1769–1840 (1922), {p}'}

MONTHS = 'maskaram teqemt hedar tahsas ter yakatit magabit miyazya genbot sane hamle nahase pagumen'.split()
WEEK = 'Monday Tuesday Wednesday Thursday Friday Saturday Sunday'.split()
# reign: name, Ethiopian year before its first
KINGS = {'D': ('Lebna Dengel', 1500), 'G': ('Galawdewos', 1532), 'M': ('Minas', 1551), 'S': ('Sarsa Dengel', 1555),
         'Z': ('Susenyos', 1598), 'F': ('Fasilides', 1624), 'Y': ('Yohannes I', 1659), 'I': ('Iyasu I', 1674),
         'O': ('Yostos', 1703), 'W': ('Dawit III', 1708), 'K': ('Bakaffa', 1713)}

# name: longitude, latitude, whether the spot is only near, modern country
PLACES = {
    'Achefer': (36.95, 11.6, 1, 'ET'), 'Adwa': (38.9, 14.167, 0, 'ET'), 'Agawmeder': (36.9, 10.95, 1, 'ET'),
    'Akkele Guzay': (39.3, 14.85, 1, 'ER'), 'Aksum': (38.72, 14.13, 0, 'ET'),
    'Amba Geshen': (39.318, 11.499, 0, 'ET'), 'Amhara': (39.25, 10.95, 1, 'ET'), 'Angot': (39.6, 12.0, 1, 'ET'),
    'Aringo': (38.0, 11.93, 1, 'ET'), 'Arkiko': (39.45, 15.533, 0, 'ER'), 'Atronsa Maryam': (39.276, 10.756, 0, 'ET'),
    'Ayba': (37.6, 12.75, 1, 'ET'), 'Azazo': (37.431, 12.559, 0, 'ET'), 'Bashilo': (39.1, 11.4, 1, 'ET'),
    'Begemder': (38.0, 11.85, 1, 'ET'), 'Cairo': (31.25, 30.05, 0, 'EG'), 'Daga': (37.313, 11.893, 0, 'ET'),
    'Dambya': (37.3, 12.35, 1, 'ET'), 'Damot': (37.2, 10.5, 1, 'ET'), 'Danqaz': (37.617, 12.466, 0, 'ET'),
    'Dara': (37.5, 11.75, 1, 'ET'), 'Dawunt': (38.95, 11.6, 1, 'ET'), 'Debarwa': (38.833, 15.092, 0, 'ER'),
    'Debre Abbay': (37.983, 13.867, 0, 'ET'), 'Debre Berhan Selassie': (37.482, 12.618, 0, 'ET'),
    'Debre Bizen': (39.083, 15.333, 0, 'ER'), 'Debre Damo': (39.29, 14.374, 0, 'ET'),
    'Debre Libanos': (38.847, 9.712, 0, 'ET'), 'Debre Tabor': (38.017, 11.85, 0, 'ET'),
    'Debre Werq': (38.167, 10.667, 0, 'ET'), 'Dek': (37.267, 11.917, 0, 'ET'), 'Doba': (39.6, 12.65, 1, 'ET'),
    'Ebenat': (38.05, 12.117, 0, 'ET'), 'Enarya': (36.9, 8.2, 1, 'ET'), 'Enderta': (39.5, 13.47, 1, 'ET'),
    'Enfraz': (37.629, 12.258, 0, 'ET'), 'Faggeta': (36.9, 11.05, 1, 'ET'), 'Fatagar': (39.4, 8.9, 1, 'ET'),
    'Galila': (37.27, 12.2, 1, 'ET'), 'Gish Abay': (37.217, 10.983, 0, 'ET'), 'Gojam': (37.6, 10.6, 1, 'ET'),
    'Gondar': (37.467, 12.6, 0, 'ET'), 'Gorgora': (37.3, 12.233, 0, 'ET'), 'Gudru': (37.5, 9.533, 1, 'ET'),
    'Hadiya': (37.75, 7.67, 1, 'ET'), 'Harar': (42.128, 9.311, 0, 'ET'), 'Hayq': (39.697, 11.339, 0, 'ET'),
    'Jarte': (39.67, 13.17, 1, 'ET'), 'Kambata': (37.9, 7.25, 1, 'ET'), 'Kossoge': (37.55, 12.76, 1, 'ET'),
    'Lake Tana': (37.3, 12.0, 1, 'ET'), 'Lalibela': (39.047, 12.036, 0, 'ET'), 'Lamalmo': (37.87, 13.2, 1, 'ET'),
    'Lasta': (39.047, 12.036, 1, 'ET'), 'Libo': (37.783, 12.117, 1, 'ET'), 'Magwina': (36.9, 13.0, 1, 'ET'),
    'Mahdere Maryam': (37.93, 11.72, 1, 'ET'), 'Makana Selasse': (39.3, 10.8, 1, 'ET'),
    'Mareb': (37.6, 14.8, 1, 'ER'), 'Massawa': (39.45, 15.61, 0, 'ER'), 'Metemma': (36.149, 12.961, 0, 'ET'),
    'Modjo': (39.083, 8.65, 1, 'ET'), 'Nefas Mewcha': (38.467, 11.733, 0, 'ET'), 'Rueil': (2.181, 48.877, 0, 'FR'),
    'Santarém': (-8.687, 39.236, 0, 'PT'), 'Sarawe': (38.817, 14.883, 1, 'ER'), 'Semien': (38.2, 13.2, 1, 'ET'),
    'Shewa': (39.0, 9.6, 1, 'ET'), 'Sire': (38.283, 14.1, 1, 'ET'), 'Suakin': (37.33, 19.1, 1, 'SD'),
    'Tadbaba Maryam': (38.753, 11.114, 0, 'ET'), 'Tamben': (39.0, 13.625, 1, 'ET'),
    'Tana Qirqos': (37.491, 11.864, 0, 'ET'), 'Tchaqla Manzo': (37.3, 11.98, 1, 'ET'),
    'Tcherqin': (36.85, 13.12, 1, 'ET'), 'Tigray': (39.0, 13.9, 1, 'ET'), 'Tsadda': (37.45, 12.47, 1, 'ET'),
    'Tsegede': (37.167, 13.5, 1, 'ET'), 'Tulu Amara': (37.2, 10.6, 1, 'ET'), 'Wadla': (38.833, 11.833, 1, 'ET'),
    'Wag': (39.03, 12.63, 1, 'ET'), 'Wagara': (37.7, 12.9, 1, 'ET'), 'Wahni': (37.767, 12.15, 0, 'ET'),
    'Waldebba': (37.9, 13.8, 1, 'ET'), 'Wayna Daga': (37.6, 12.25, 1, 'ET'), 'Wofla': (39.333, 12.5, 1, 'ET'),
    'Wollo': (39.4, 11.1, 1, 'ET'), 'Yebaba': (37.45, 11.35, 1, 'ET'), 'Zata': (39.0, 12.65, 1, 'ET'),
    'Zigam': (36.6, 10.95, 1, 'ET'), 'Zur Amba': (38.35, 11.78, 1, 'ET'),
}


def log(*a):
    print(*a, file=sys.stderr)


# ---- the calendar
def day_number(e, m, d):
    """Julian day number of day d of month m (1-13) in the Ethiopian year e."""
    return 1724220 + 365 * (e - 1) + e // 4 + 30 * (m - 1) + d


def our_date(j):
    """(year, month, day) of a Julian day number: Julian before 15 October 1582, Gregorian from then on."""
    if j >= 2299161:
        x = datetime.date(2000, 1, 1) + datetime.timedelta(j - 2451545)
        return x.year, x.month, x.day
    c = j + 32082
    d = (4 * c + 3) // 1461
    e = c - 1461 * d // 4
    m = (5 * e + 2) // 153
    return d - 4800 + m // 10, m + 3 - 12 * (m // 10), e - (153 * m + 2) // 5 + 1


def month_name(m):
    return ('January February March April May June July August September October November December').split()[m - 1]


def dated(code, words):
    """The date of a pick: (year, month or None, day or None, words for the text)."""
    a = code.split()
    if a[0][0] == '=':
        return int(a[0][1:]), None, None, words
    if re.fullmatch(r'\d{4}-\d\d-\d\d', a[0]):
        y, m, d = map(int, a[0].split('-'))
        return y, m, d, words
    if a[0][0] in KINGS:
        name, zero = KINGS[a[0][0]]
        n = int(a[0][1:])
        y0, m0, _ = our_date(day_number(zero + n, 1, 1))
        y1, m1, _ = our_date(day_number(zero + n + 1, 1, 1) - 1)
        return y1, None, None, words or (f'under year {n} of {name} ({month_name(m0)} {y0} to {month_name(m1)} {y1})')
    e, m = int(a[0]), MONTHS.index(a[1]) + 1
    if len(a) == 3:
        y, mm, d = our_date(day_number(e, m, int(a[2])))
        return y, mm, d, words or f'on {a[2]} {a[1]} {e} of the Ethiopian calendar ({d} {month_name(mm)} {y})'
    y0, m0, _ = our_date(day_number(e, m, 1))
    y1, m1, _ = our_date(day_number(e, m, 30))
    y, _, _ = our_date(day_number(e, m, 15))
    span = f'{month_name(m0)}{f" {y0}" if y0 != y1 else ""} to {month_name(m1)} {y1}'
    return y, None, None, words or f'in {a[1]} {e} of the Ethiopian calendar ({span})'


# ---- the scans
def letters(s):
    s = unicodedata.normalize('NFD', html.unescape(s).lower().replace('œ', 'oe').replace('æ', 'ae'))
    return ''.join(c for c in s if 'a' <= c <= 'z')


HEADS = ('etudessurlhistoiredethiopie', 'octobrenovembredecembre', 'aoutseptembre', 'thesourceofthenile',
         'travelstodiscover', 'lereignedefasiladas', 'revuesemitique', 'portugueseexpeditiontoabyssinia',
         'castanhoso')


def running_head(line, heads):
    a = letters(line)
    return len(a) < 45 and any(difflib.SequenceMatcher(None, a, h, autojunk=False).ratio() > 0.6 for h in heads)


def leaves(item, name, spans):
    """The pages of a scan that lie within the stretches: (printed page, leaf, its part of the page file)."""
    raw = fetch(f'https://archive.org/download/{item}/{name}', cache_key=f'archive.org|{item}|{name}', ext='.xml',
                min_gap=12.0)
    if isinstance(raw, bytes):
        raw = raw.decode('utf-8', 'replace')
    for leaf, page in enumerate(raw.split('<OBJECT ')[1:]):
        no = next((leaf - shift for a, b, shift in spans if a <= leaf - shift <= b), None)
        if no is not None:
            yield no, leaf, page


def indexed(item, found):
    """The letters of the pages in a row, where each page begins [(offset, printed page, leaf)], and where every four
    letters stand.  Taken: [(printed page, leaf, letters)]."""
    text, marks = '', []
    for no, leaf, t in sorted(found):
        marks.append((len(text), no, leaf))
        text += t
    grams = collections.defaultdict(list)
    for i in range(len(text) - 3):
        grams[text[i:i + 4]].append(i)
    return item, text, marks, grams


def scan(item, name, spans, heads=HEADS):
    """One scan of a book with one column."""
    found = []
    for no, leaf, page in leaves(item, name, spans):
        lines = [' '.join(re.findall(r'<WORD[^>]*>(.*?)</WORD>', x, re.S))
                 for x in re.findall(r'<LINE[^>]*>(.*?)</LINE>', page, re.S)]
        if lines and running_head(lines[0], heads):
            lines = lines[1:]
        found.append((no, leaf, letters(''.join(lines))))
    return indexed(item, found)


def find(words, s, near=None):
    """Where the words stand in a scan: (likeness 0-1, offset of the first letter, offset after the last)."""
    a = letters(words)
    _, text, _, grams = s
    votes = collections.Counter()
    for i in range(len(a) - 3):
        for k in grams.get(a[i:i + 4], ()):
            votes[(k - i) // 12] += 1
    best = (0, 0, 0)
    for v, _ in votes.most_common(12):
        lo = max(0, v * 12 - 14)
        window = text[lo:lo + len(a) + 40]
        blocks = [b for b in difflib.SequenceMatcher(None, a, window, autojunk=False).get_matching_blocks()
                  if b.size > 1]
        if not blocks:
            continue
        b0, b1 = blocks[0], blocks[-1]
        i, k = lo + max(0, b0.b - b0.a), lo + min(len(window), b1.b + b1.size + (len(a) - b1.a - b1.size))
        r = difflib.SequenceMatcher(None, a, text[i:k], autojunk=False).ratio()
        if r > best[0]:
            best = (r, i, k)
    return best


def pages(marks, i, k):
    first = [m for m in marks if m[0] <= i][-1]
    last = [m for m in marks if m[0] < max(k, i + 1)][-1]
    return first, last


# ---- the picks
def picks(text):
    """The blocks of the text as dicts.  A line that begins with four spaces goes on from the one before."""
    out = []
    for block in text.strip().split('\n\n'):
        lines = []
        for x in block.split('\n'):
            if x.startswith('    '):
                lines[-1] += ' ' + x.strip()
            else:
                lines.append(x)
        head, label, quote, *rest = lines
        m = re.fullmatch(r'@([A-Z]) (.+?) \| (\w+) \| (~?)(.+)', head)
        if not m or not quote.startswith('“') or not quote.endswith('”'):
            raise SystemExit(f'badly written pick: {head} / {quote[:60]}')
        o = {'src': m[1], 'date': m[2], 't': m[3], 'near': bool(m[4]), 'place': m[5], 'label': label, 'q': quote,
             'when': '', 'about': False, 'find': [], 'note': []}
        for x in rest:
            k = {'%': 'when', '=': 'find', '~': 'note'}[x[0]]
            if k == 'when':
                o['about'] = x[1] == '~'     # (%~: the source gives no year, and ours is only a likely one)
                o[k] = x[2:].strip()
            else:
                o[k].append(x[2:])
        if o['src'] in ENGLISH and not o['find']:
            o['find'] = [x.replace('[Oromo]', 'Galla') for x in re.split(r'…|\[[^\]]*\](?<!\[Oromo\])', quote)]
            o['find'] = [x for x in o['find'] if len(letters(x)) > 11]
        out.append(o)
    return out


def weekdays(ps):
    """Every weekday that stands in a quotation beside a date, against the one we reckon."""
    for o in ps:
        a = o['date'].split()
        if len(a) == 3 and a[0].isdigit():
            j = day_number(int(a[0]), MONTHS.index(a[1]) + 1, int(a[2]))
            said = [w for w in WEEK if w in o['q']]
            if said:
                log(o['date'], WEEK[j % 7], '| said:', *said)


def records(ps, scans, places, date, told, cited, heads=HEADS, scan=scan):
    """The records of the picks, each with the likeness of its worst passage.  Stops when a passage is not found."""
    read, faults, recs = {}, [], []
    for o in ps:
        key = o['src']
        for x in scans[key]:
            if x[0] not in read:
                read[x[0]] = scan(*x, heads)
        got = []
        for words in o['find']:
            hits = [(find(words, read[x[0]]), x[0]) for x in scans[key][:1]]
            if hits[0][0][0] < 0.86 and len(scans[key]) > 1:
                hits.append((find(words, read[scans[key][1][0]]), scans[key][1][0]))
            (r, i, k), item = max(hits)
            if r < 0.76:
                faults.append(f'{o["date"]} {o["label"][:40]}: not found ({r:.2f}): {words[:70]}')
                continue
            a, b = pages(read[item][2], i, k)
            got.append((a[1], b[1], r))
        if not got:
            continue
        p0, p1 = min(g[0] for g in got), max(g[1] for g in got)
        if p1 - p0 > 2:
            faults.append(f'{o["date"]} {o["label"][:40]}: its words stand on pages {got}')
        y, m, d, when = date(o['date'], o['when'])
        lon, lat, near, mc = places[o['place']]
        p = f'p. {p0}' if p0 == p1 else f'pp. {p0}–{p1}'
        text = told[key].format(p=p) + (f', {when}' if when else '') + ': ' + o['q']
        text = ' '.join([text] + o['note'])
        item, _, spans = scans[key][0]
        leaf = next(p0 + shift for a, b, shift in spans if a <= p0 <= b)
        r = {'y': y}
        if d:
            r.update(m=m, dd=d)
        r.update(l=o['label'], t=o['t'], src=f'https://archive.org/details/{item}/page/n{leaf}',
                 srcn=cited[key].format(p=p), ds='public domain', d=text, lo=lon, la=lat)
        if near or o['near']:
            r['ap'] = 1
        if o['about']:
            r['ya'] = 1
        r['mc'] = mc
        recs.append((r, min(g[2] for g in got)))
    if faults:
        raise SystemExit('\n'.join(faults))
    if '--worst' in sys.argv:
        for r, x in sorted(recs, key=lambda a: a[1])[:25]:
            log(f'{x:.2f}', r['y'], r['srcn'][-12:], r['l'])
    return [r for r, _ in recs]


def write(recs, ids, source, name):
    """Numbers the records within their years and writes them to curated/added/NAME, or to the file after --out."""
    path = os.path.join(TOOLS, 'curated', 'added', name)
    if '--out' in sys.argv:
        path = sys.argv[sys.argv.index('--out') + 1]
    recs.sort(key=lambda r: (r['y'], r.get('m', 13), r.get('dd', 0)))   # (without a day: at the end of its year)
    count, events = collections.Counter(), []
    for r in recs:
        count[r['y']] += 1
        e = {'i': f'{ids}{r["y"]}x{count[r["y"]]}', 'l': r['l'], 'y': r['y']}
        e.update({k: r[k] for k in ('m', 'dd') if k in r})
        e.update({'t': r['t'], 's': 1})
        e.update({k: r[k] for k in r if k not in e})
        events.append(e)
    log(f'{len(events)} records, {events[0]["y"]} to {events[-1]["y"]}')
    log(' '.join(f'{k}:{v}' for k, v in collections.Counter(e['t'] for e in events).most_common()))
    with open(path, 'w', encoding='utf-8') as f:
        f.write(json.dumps({'source': source, 'events': events}, ensure_ascii=False, indent=1) + '\n')
    log('wrote', path)


SOURCE = ('the short chronicle of the kings of Ethiopia, transl. R. Basset (Journal asiatique, 1881); the chronicle '
          'of Fasilides, transl. J. Perruchon (Revue sémitique, 1898); J. Bruce, Travels to Discover the Source of '
          'the Nile, 2nd ed., vol. 4 (1804); F. Álvares, transl. Lord Stanley of Alderley (1881); M. de Castanhoso, '
          'transl. R. S. Whiteway (1902); the royal chronicle of 1769–1840, transl. H. Weld Blundell (1922); all '
          'public domain, scanned by the Internet Archive, as tools/ethiopia.py reads them')


def main():
    ps = picks(PICKS)
    if '--weekdays' in sys.argv:
        return weekdays(ps)
    write(records(ps, SCANS, PLACES, dated, TOLD, CITED), IDS, SOURCE, 'ethiopia.json')


# @source date | type | place (~: only near); label; “passage”; % words for the date (%~: the year is a likely one);
# = words of the scan; ~ note
PICKS = '''
@B 1406 teqemt 9 | death | Daga
Emperor Dawit I is killed by the kick of a horse
“In his reign the wood of the cross of Christ was brought; there were rejoicings … They say that this prince was
    killed by the kick of a horse. The monument of this accident still stands in our time at Genbaru, on the island of
    Daga.”
= sous son règne on apporta le bois de la croix du Christ
= On dit que ce prince fut tué d'un coup de pied de cheval
~ The chronicle gives only the day, 9 teqemt; 1413 is the year usually given. Daga is an island of Lake Tana.

@B =1424 | culture | ~Kossoge
Ethiopia completes its thirteenth great cycle of 532 years since the Creation
“In the tenth year of his reign the 13th cycle was completed.”
% in the reign of Yeshaq
= Dans la dixième année de son règne fut accompli
~ After 532 years the Easter tables begin again. Thirteen such cycles make 6,916 years, and by Ethiopian reckoning
    that many had passed since the Creation in August 1424.

@B =1429 | war | ~Kossoge
Emperor Yeshaq makes war on the Beta Israel of Wagara and builds churches there
“This prince went to Wagara, on campaign against Reta-Ashur, of the [Beta Israel] of Maraba; he dismissed twenty-four
    judges because they had risen against him during that campaign. In his time many churches were built in the
    provinces of Dambya and Wagara. At Kossoge is the one he called Yeshaq-Dabr.”
%~ in the reign of Yeshaq
= en expédition contre Réta-Achour des Falachâs de Marabâ
= est celle qu'il appela Yëshaq-Dabr
~ The chronicle gives no year: the entry is put at the end of the reign (1414–1429). The Beta Israel are the Jews of
    Ethiopia.

@B =1478 | culture | Atronsa Maryam
A European paints Mary and Christ for the emperor, and the people are angry
“He had the image of Mary and that of Jesus Christ painted by a Frank; the people of Ethiopia were angered by it. The
    picture stayed at Atronsa-Maryam until the third year of the reign of Tewoflos, when the [Oromo] came and
    destroyed the paintings”
%~ in the reign of Baeda Maryam
= Il fit peindre l'image de Marie et celle de Jésus-Christ par un Franc
= jusqu'à la troisième année du règne du prince Téouoflos
~ The chronicle gives no year: the entry is put at the end of the reign (1468–1478). Bruce's annals call the painter
    Branca Leone and give the reason: his Mary carried the child on her left arm, the hand held in little honour.

@B 1486 genbot 12 | death | ~Debre Werq
Emperor Eskender is killed by an arrow
“They say that he was killed by an arrow shot by Maya, the keeper of the standard. His death came on 12 genbot. He was
    buried at Dabra-Warq.”
= On dit qu'il fut tué d'un coup de flèche par Mâyâ
~ The chronicle gives only the day; 1494 is the year usually given. Others take Maya for the name of a people of
    archers on whom he was making war.

@B 1500 nahase 7 | death | Amba Geshen
Emperor Na'od dies as the world, by Ethiopian reckoning, completes 7,000 years
“It was he who composed the Portrait of Our Lady Mary. He died on 7 nahase, when 7,000 years were completed. He was
    buried at Geshe, the Amba-Nagast.”
= Il mourut le 7 de nahasé, alors que 7,000 ans étaient accomplis
~ Ethiopia counted 5,500 years from the Creation to Christ, so that its year 1500 was the world's 7,000th.

@B D19 | war | ~Harar
Degalhan raids Adal, and Ahmad Gragn takes back the captives and the booty
“Degalhan, the general of his army, went into the land of the Adals, plundered their goods and led their wives into
    captivity. Then Gragn pursued him and took back the prisoners and the booty.”
= Dégalhan général de son armée alla dans le pays des Adals
= Grân le poursuivit et reprit les prisonniers et le butin
~ It is the first the chronicle hears of Imam Ahmad ibn Ibrahim, whom Ethiopians call Gragn, the left-handed.

@B 1523 hamle 24 | disaster | Debre Libanos
Debre Libanos, the great monastery of Shewa, is burned
“Then Mohammed made himself master of Shewa. On 24 hamle he burned Dabra-Libanos.”
= Ensuite Mohammed s'empara du Châouâ
= il brûla Dabra-Libânos
~ Mohammed is Ahmad Gragn, the imam of Adal.

@B 1524 hedar 7 | violence | Makana Selasse
Ahmad Gragn burns the royal churches of Amhara
“On 7 hedar Gragn burned Makana-Selase, Dabra-Nagwadgwad and Atronsa-Maryam; on the 12th he set fire to
    Ganata-Giyorgis”
= Grân brûla Makâna-Sëlâsé
= il incendia Ganata-Giyorgis
~ These were the burial churches of the emperors, full of gold and silk. Makana Selasse means the Seat of the Trinity.

@B 1524 tahsas 7 | violence | Hayq
Ahmad Gragn plunders the monastery of Hayq
“on 7 tahsas he plundered Hayq, the scene of the martyrdom of Estifanos. Then he went to his own country and stayed
    there a year.”
= il pilla Haïq
= Ensuite, il alla dans son pays et y resta une année
~ The monastery of St Stephen (Estifanos) stands on a peninsula of Lake Hayq.

@B 1526 ter 11 | other | Aksum
Hunted from province to province, Emperor Lebna Dengel keeps Epiphany at Aksum
“He left in the month of tahsas, made his way by Salamt and came to Aksum, where he kept the feast of the Epiphany. He
    went away from it through Sagade. Gragn set out in pursuit”
= arriva à Aksoum où il célébra la fête de l'Épiphanie
= Grân se mit à sa poursuite

@B 1526 ter 23 | violence | Waldebba
Ahmad Gragn burns the sanctuary of Abba Samuel
“Gragn set out in pursuit, burned the sanctuary of Abba Samuel on 23 ter, then went into Mazaga, where he met the
    Makaters, who welcomed him”
= brûla le sanctuaire d'Abbâ Sâmouèl
~ We take it for the monastery of Samuel of Waldebba, in the hot lowlands by the Takkaze.

@B 1526 yakatit 22 | battle | ~Dara
Ahmad Gragn catches up with the emperor's army by the Blue Nile
“The king set out for Dara, pursued by the Muslims; the meeting took place near the river Abbay, on 22 yakatit. There
    died the Aqabe-Sa'at Nagada Iyasus, his son Be'ese-Egzi'abher, the Qan-Geta Wasange and many others.”
= Le roi partit pour le Darâ poursuivi par les musulmans
= Là moururent le Aqâbé-Sa'at
~ The Abbay is the Blue Nile. The Aqabe Sa'at, the keeper of the hours, was the highest churchman at court.

@B 1526 sane 27 | battle | ~Sarawe
Addole, a general of Ahmad Gragn, is killed in Sarawe
“In the same year, on 27 sane, died Adole, by the hand of Tasfa-Le'ul, who was himself killed by Abbas in the month of
    hamle; many people of Sarawe perished too.”
= mourut Adolé, de la main de Tasfâ-Lë'oul
= beaucoup de gens du Sarâoué périrent également
~ Abbas was the Muslim governor of the province.

@B D27 | violence | Aksum
Aksum is burned in the war with Ahmad Gragn
“Aksum was burned, as were Hallelo, Bankol, Lagaso, Dabra-Karbe and many other places.”
= Aksoum fut brûlé ainsi que Hallélo
= et beaucoup d'autres endroits
~ With it went the old cathedral of Mary of Zion, where the emperors were crowned.

@B 1527 miyazya 12 | war | ~Wagara
Ahmad Gragn's men take the Semien, Dambya and Begemder, and settle there
“they attacked Saul, son of Tasfa-Iyasus, and beat him on 12 miyazya. … The infidels seized Samen, Dambya and Begemder
    and settled there.”
= ils attaquèrent Saoul (Saül), fils de Tasfâ-Iyasous
= Les infidèles s'emparèrent du Samèn du Dambyâ et du Bégamdër

@B D28 | war | ~Gojam
Ahmad Gragn's army ravages Gojam and massacres the people of Sarawe
“the enemy entered the province of Gojam, where he killed many people. He went down into Sarawe, whose inhabitants he
    massacred and wiped out.”
= l'ennemi entra dans la province de Gojâm où il tua beaucoup de monde
= dont il massacra et extermina les habitants

@B 1529 magabit 23 | violence | Galila
The island monastery of Galila, on Lake Tana, is burned
“In that same year Galila, in the middle of an island, was burned on 23 magabit.”
= Cette même année, Galilâ, au milieu d'une île, fut brûlé

@B D31 | politics | ~Dambya
Ahmad Gragn asks for the emperor's daughter, and is refused
“Give me your daughter for a wife, and let us make friendship: if you do not do as I tell you, there is no one with
    whom you can take refuge.” The king had envoys answer: “I will not give her to you, for you are an infidel; it is
    better to fall into the power of the Lord than into yours”
= Donne-moi ta fille pour femme, et faisons amitié
= il vaut mieux tomber au pouvoir du Seigneur qu'au tien

@B 1531 miyazya 7 | battle | ~Wag
In Holy Week the emperor's court is cut down and his men are taken
“On 7 miyazya, the Wednesday of the Passion, there perished the Azaj Takla-Giyorgis, the Azaj Amha-Mika'el … and many
    others; Gideon, Yodit, the king's daughter-in-law, and a great number of soldiers were taken, with countless
    booty.”
= Le 7 de miyazyâ, le mercredi de la Passion
= un grand nombre de soldats furent pris ainsi qu'un butin innombrable

@B 1531 miyazya 11 | religion | ~Wag
In the middle of the war Ethiopia quarrels over the date of Easter
“At that time the people of Ethiopia split into parties over Easter, after many excommunications: some said that
    Easter fell on 18 miyazya, but those who knew the law of the Lord and carried out its commands kept … Easter on
    the 11th.”
= le peuple éthiopien se divisa en partis à propos de la Pâque
= les uns disaient que la Pâque tombait le 18 de miyazyâ

@B 1531 miyazya 12 | death | ~Wag
Fiqtor, the emperor's eldest son, is killed
“At this time the king had a great sorrow: his eldest son Fiqtor fell on 12 miyazya. He was killed by Garad Esman, as
    were those who were with him”
= le roi éprouva une grande douleur
= Il fut tué par Garâd Ésmân

@B 1531 genbot 25 | battle | Zata
Prince Minas is taken prisoner at Zata, and many Christians are sold as slaves
“Then a Muslim named Emar attacked the king on 25 genbot; the son of Lebna-Dengel who was called Minas was taken. …
    Many were sold as slaves. … This happened in the land of Wag, at the place called Zata.”
= Ensuite un musulman appelé Emar attaqua le roi
= Beaucoup furent vendus comme esclaves
~ Minas lived to be ransomed, and became emperor in 1559.

@B 1531 hamle 14 | other | ~Sire
Driven from his last mountain, the emperor wades across the Takkaze on foot
“He was driven from it by Iyoram, the chief of the country, helped by a Muslim, on 14 hamle. On that day he was the
    object of a great miracle of the Lord: he crossed the Takkaze on foot … and stayed for the rainy season at Tahr, a
    high and lofty amba of Sire.”
= Il en fut chassé par Iyorâm, chef du pays, aidé par un musulman
= il fut l'objet d'un grand miracle du Seigneur
~ In July the Takkaze is usually in flood.

@B 1532 maskaram 27 | battle | ~Sire
Emperor Lebna Dengel wins a fight at last and kills Ahmadin
“In the thirty-second year of his reign God gave victory to the king, who killed Ahmadin on 27 maskaram. Emar then
    pursued him and, they say, received a mortal blow; but he did not die of it”
= Dieu donna la victoire au roi, qui tua Ahmadin

@B 1532 tahsas 1 | violence | ~Sire
The last churches of Sire are burned
“the Muslim went down into Sire, where he destroyed what was left of the churches: he burned Matbabila on the first of
    tahsas and wiped out Guttfan on the 15th. Many monks died there.”
= le musulman descendit dans le Siré où il détruisit ce qui restait d'églises
= Là moururent beaucoup de moines

@B 1532 yakatit 17 | violence | ~Sire
A nameless poor man stabs Emar, the emperor's pursuer, in his bed
“When the Lord wished to show his strength, he sent a poor man whose name is unknown. He went to Emar as he lay with
    his wife, ran him through above the navel and slashed him with many blows … not with the lance, not with the
    sword, but simply with the two-edged dagger”
= il envoya un pauvre dont le nom est inconnu
= mais simplement par le poignard à deux tranchants

@B 1532 yakatit | violence | Amba Geshen
Amba Geshen, the mountain of the royal princes, falls and its treasure is carried off
“Geshe, the Amba-Nagast, was destroyed and ravaged. They found there much gold and robes of silk, from the treasures
    of the ancient kings … so that gold became as common as stones, and robes of silk as leaves. … The Israelites who
    lived there were put to the sword”
= Gëché Ambâ-Nagast fut détruit et ravagé
= l'or devint aussi commun que les pierres
~ The Israelites are the princes of the line of Solomon, who were kept on this mountain, away from the throne.

@B 1533 maskaram 5 | death | Debre Damo
Emperor Lebna Dengel dies after thirteen years of losing war
“In the year of Matthew our king Lebna-Dengel died, on 5 maskaram, and he slept with his fathers after a reign of
    thirty-two years and thirty-two days. He was buried at Damo, in the convent of Abba Aragawi.”
= mourut notre roi Lëbna-Dëngël, le 5 de maskaram
= Il fut enseveli à Dâmo, dans le couvent d'Abbâ Aragâoui

@B 1533 tahsas 11 | battle | ~Semien
Galawdewos, the boy emperor, wins his first battle
“He gave them battle on 11 tahsas, killed a great number of them and terrified them like a dreadful lion … He had not
    learned the science of war; he had never been in a fight before that day.”
= Il leur livra bataille le 11 de tahsâs, en tua un grand nombre
= il n'avait jamais assisté à un combat avant ce jour
~ The chronicle names the place Burkayo-Makada; we have not found it.

@B G1 | violence | ~Tamben
Galawdewos kills Yonatan the renegade, who governed Tamben
“He stayed in their midst for three months, until he had killed Yonatan the renegade, son of Henok, the governor of
    Tamben; he took the gifts and presents his kingdom needed, then left that place, crossed the Takkaze”
= jusqu'à ce qu'il tuât Yonâtân le renégat
= gouverneur du Tambèn

@B =1541 | battle | ~Semien
Galawdewos fights Garad Esman at Salf, and his enemies marvel at him
“They met at Salf and gave each other battle; the enemies said: ‘We have never seen or known anyone so strong, or so
    brave, as this young man who does not fear death, though he has not many men with him.’”
% after Easter in his first year
= Ils se rencontrèrent à Salf et se livrèrent bataille
= ce jeune homme qui ne craint pas la mort

@B =1541 | other | Debarwa
The Portuguese under Cristóvão da Gama pass the rainy season at Debarwa
“In this year came the Franks, from the land of Bertegwal; their captain was Dengestobu … They passed the rainy season
    at Debarwa, and Gragn at Darasge”
% in the first year of Galawdewos
= Cette année arrivèrent les Francs qui venaient du pays de Bërtëguâl
= Ils passèrent l'hiver à Dëbârouâ
~ Dengestobu is Dom Christovão; Bertegwal is Portugal.

@B 1535 hedar 13 | battle | ~Wagara
Galawdewos and the last of the Portuguese beat the Muslims in Wagara
“on the 13th they gave battle in Wagara and killed Sidi Mahamad, Esman and Talila; the rest of the enemies scattered
    like smoke”
= ils livrèrent bataille à Ouagarâ et tuèrent Sidi Mahamad
= le reste des ennemis se dissipa comme de la fumée

@B 1535 hedar 19 | violence | ~Dambya
Galawdewos burns the Moors' houses at Darasge
“On the 19th Galawdewos … set fire to the dwellings of the Moors, plundered their goods and went back to Shewada,
    where he stayed for two months.”
= incendia les demeures des Maures, pilla leurs biens

@B 1545 ter 19 | other | ~Tadbaba Maryam
The sun goes dark over Ethiopia
“In the thirteenth year the sun was darkened, and the Azaj Germa died.”
= La treizième année, le soleil s'obscurcit et Azâj Germa mourut
~ The eclipse of 14 January 1553 fits: in the early morning it hid nine tenths of the sun in the Ethiopian highlands.

@N =1553 | culture | ~Debre Libanos
Enbaqom puts "Barlaam and Josaphat", the Buddha's story in Christian dress, into Ge'ez
“In 1553 a certain Enbaqom translated, from the Arabic version of Barsauma ben Abu'l-Faraj, the religious romance
    known by the name of Barlaam and Josaphat … St Yoasaf … is none other than the Buddha Sakyamuni.”
= un certain Enbaqom traduisit sur la version arabe de Barsauma
= le roman religieux connu sous le nom de Barlaam et Josaphat
~ Enbaqom was an Arab merchant from Yemen who was baptised in Ethiopia and became abbot of Debre Libanos.

@N =1555 | religion | ~Tadbaba Maryam
Emperor Galawdewos answers the Jesuits with a confession of his own faith
“To answer the attacks which the missionaries made on the Church of Alexandria, the king wrote the treatise known as
    the Confession of King Claudius, in which he clears his fellow believers of the charge of keeping Jewish
    practices.”
= le roi écrivit le traité connu sous le nom de Confession du roi Claudius
= de l'accusation de se livrer à des pratiques juives
~ Claudius is the Latin form of Galawdewos.

@B =1559 | culture | Tadbaba Maryam
Azaj Gera and Azaj Raguel give Ethiopian church music its written notes
“In the time of Galawdewos there appeared the Azaj Gera and the Azaj Raguel, priests learned in music. They began to
    bring in the use of notes in church song, and they taught the priests of Tadbaba-Maryam, which this prince had had
    built.”
%~ in the reign of Galawdewos
= apparurent Azâj Géra et Azâj Râgouèl, prêtres instruits dans la musique
= l'usage de la notation dans le chant ecclésiastique
~ The chronicle gives no year: the entry is put at the end of the reign (1540–1559).

@B =1560 | disaster | Harar
Three years without rain follow the death of Emperor Galawdewos
“the Muslims pierced him with many sword-strokes and cut off his head, which they carried into Adal and set on a post.
    For three years it did not rain. Then merchants brought back that severed head and carried it to the land of
    Ensaqya (Antioch); it was laid in the tomb of Saint Claudius”
% after Easter 1559
= Pendant trois ans, il ne plut pas
= elle fut déposée dans le tombeau de saint Galâoudéouos
~ The drought is put in its first full year.

@B M1 | war | ~Semien
Emperor Minas makes war on Radai, king of the Beta Israel
“In the first year of his reign he went into the land of Samen and made war on Rade'et the [Beta Israel].”
= il alla dans le pays de Samèn et fit la guerre contre Radëèt
~ The Beta Israel, the Jews of Ethiopia, then had princes of their own in the Semien mountains.

@N =1561 | death | ~Lamalmo
Tazkaro, crowned by rebels against his uncle Minas, is thrown from a cliff
“they were beaten by Minas in person in the plains of Wagara, and Tazkaro, taken prisoner, was hurled from the top of
    a peak of the Lamalmon range.”
% on the second year of Minas (August 1560 to August 1561)
= battus par Minâs en personne dans les plaines du Ouagarâ
= fut précipité du haut d'un pic de la chaîne du Lamalmon

@B M3 | battle | ~Enderta
Emperor Minas fights Zemur Pasha and his Turks
“In the third year he gave battle to the Turk Zemur Pasha and marched against the Debas.”
= il livra bataille au Turk Zëmour-bâchâ
~ The Turks held Massawa and had been called in by a rebel governor. Basset believes that the king won, and that the
    Jesuits, who hated him, reported the opposite.

@B S1 | revolt | ~Shewa
The army deserts the thirteen-year-old emperor Sarsa Dengel for his cousin Hamalmal
“When he began to reign he was thirteen years and six months old. In that same year the troops rebelled in league with
    the Muslims, carried off the riches of the camp and joined the Abeto Hamalmal, son of Romana-Warq, a daughter of
    King Na'od.”
= il était âgé de treize ans et six mois
= enlevèrent les richesses du camp et se joignirent à Abéto Hamalmâl

@B S4 | revolt | ~Damot
Sarsa Dengel beats his governor of Damot, Fasil
“The third year, Fasil went to the prince, who made him governor of Damot. The fourth year he attacked Sarsa-Dengel,
    who beat him.”
= Fâsil alla trouver le prince qui l'établit gouverneur du Dâmot
= il attaqua Sartsa-Dëngël qui le battit

@B S5 | death | ~Tadbaba Maryam
Queen Sabla Wangel, who had led the Portuguese to her son's army, dies
“In the fifth year the king made war on the pasha; then died Queen Sabla-Wangel, the mother of the king.”
= alors mourut Ité Sabla-Ouangèl, mère du roi
~ She was the widow of Lebna Dengel, and really the grandmother of the reigning king.

@B S15 | battle | ~Modjo
Sarsa Dengel beats the Borana Oromo in the valley of the Modjo
“In the fifteenth year he came to blows with the Borans in the valley of Modjo and beat them; then he came back to
    Dambya, met the Abatis and exterminated them without sparing a single one.”
= il en vint aux mains avec les Borans dans la vallée de Madjo
= les extermina sans en excepter un seul

@B S17 | war | ~Semien
Sarsa Dengel captures Radai, king of the Beta Israel
“In the seventeenth year he went to the province of Samen, took Rade'et prisoner and moved him to the land of Wadj.”
= fit prisonnier Radëèt et le transporta dans la terre de Ouadj

@B S19 | war | ~Semien
Sarsa Dengel makes war on Kalef, Radai's successor
“In the nineteenth year he gave battle to Kalef, the [Beta Israel] of Samen, beat him, then laid waste the land of
    Bad.”
= il livra bataille à Kâlèf
= puis dévasta le pays de Bad

@N S20 | culture | Debre Libanos
Salik of Debre Libanos puts the monk Nikon's great handbook for Christians into Ge'ez
“In the following year of this prince's reign (the twentieth), the religious encyclopaedia of the monk Nikon … was
    translated from Arabic into Ge'ez by a certain Salik. This work is a collection of precepts borrowed from the
    Fathers of the Church on various subjects”
= l'encyclopédie religieuse du moine Nikon
= fut traduite d'arabe en gheez par un certain Salik

@B S20 | politics | ~Enarya
Enarya, in the far south-west, pays Sarsa Dengel a great tribute of gold
“In this same year he went to Enarya, drew from it a considerable tribute in gold and spent the rainy season at
    Kushnai.”
= il alla dans l'Ènâryâ, en tira un tribut d'or considérable

@B S20 | disaster | ~Enarya
Gunpowder kills the emperor's brother, his wife and his sons
“That year the king's brother, Abadir, died, with his sons and his wife, for having set fire to gunpowder.”
= mourut, avec ses fils et sa femme, pour avoir mis le feu à de la poudre

@B 1579 ter 24 | battle | ~Wagara
Gushen, lord of the Beta Israel, falls in battle with Sarsa Dengel
“In the twenty-fourth year he made an expedition into Samen, attacked Gushen the [Beta Israel] and killed him on 24
    ter.”
= attaqua Gouchn le Falâchâ et le tua
~ Bruce says that four thousand of his people fell with him in the plains of Wagara.

@B 1586 maskaram | disaster | ~Ayba
An earthquake shakes Ethiopia
“The thirty-first year, maskaram began on a Wednesday (the time of the gospel of Mark) … In that month there was an
    earthquake, and Queen Menitchale died.”
= En ce mois il y eut un tremblement de terre et Ité Menitchâlé mourut
~ It is put at Ayba, in Wagara, the king's town in the year before.

@N =1602 | culture | ~Gondar
The Chronicle of John of Nikiu is put into Ge'ez, the only language in which it survives
“Under Yaqob the deacon Gabriel the Egyptian, son of John of Qalyub, translated from Arabic into Ge'ez, by order of
    the Ras Atanasios and of Queen Maryam-Sena, the Chronicle of John, bishop of Nikiu.”
% in the reign of Yaqob
= le diacre Gabriel l'Egyptien, fils de Jean de Qalioub, traduisit de l'arabe en gheez
~ The bishop had lived through the Arab conquest of Egypt in the 640s, and his is the nearest account of it. The
    translators dated their work to 1602.

@B 1600 sane 20 | death | ~Gojam
Za Sellase, who boasted that he would kill three kings, is killed himself
“At this time the rebel Za-Selase died, on 20 sane.”
= A cette époque mourut le révolté Za-Sëlâsé
~ Basset tells the story in a note: when drunk he said that he was foretold to kill three kings, that two were dead
    and the third would not escape. He was banished, broke out, plundered Gojam and fell in an ambush of the Tulama
    Oromo; his head was shown on a lance at the royal camp.

@B Z5 | epidemic | ~Achefer
A scourge called Mantita strikes Ethiopia
“In the fifth year there was a scourge whose name was Mantita; then began the ruin of Atchafar … by the hand of
    Seltan-Sagad.”
= il y eut un fléau dont le nom était Mântità
= alors commença la ruine d'Atchafar
~ Seltan Sagad is Emperor Susenyos. Basset thinks that the word may mean an epidemic or a burning wind that ruins the
    crops.

@B Z6 | politics | Gorgora
Emperor Susenyos makes Gorgora, on Lake Tana, his seat
“In the sixth year he set up his residence at Gorgora and ravaged Dora.”
= il établit sa résidence à Gorgorâ

@B Z7 | religion | ~Achefer
Ethiopia begins to dispute whether Christ has one nature or two
“he stayed at Atchafar, where he passed the rainy season. Then began the discussions on the two natures.”
= Alors commencèrent les discussions sur les deux natures
~ The Jesuits at court taught two natures, as Rome does; the Church of Ethiopia, like that of Alexandria, teaches one.

@N =1613 | discovery | ~Kambata
A Jesuit and an Ethiopian envoy try to reach the Indian Ocean overland, and are stopped at Alaba
“To avoid the Turks of Massawa and Zeila, they were ordered to reach by land the town of Malindi, a Portuguese
    possession, through the land of the [Oromo] and the Zanj. They got as far as Alaba, after passing by Enarya,
    Zinjero and Kambata; but the Muslim ruler of this last country held them captive”
= reçurent l'ordre de gagner par terre la ville de Mélinde
= Ils pénétrèrent jusque dans l'Alaba
~ They were Father Antonio Fernandes and Fequr Egzi'e, sent by Susenyos to the Pope and the King of Spain.

@B Z9 | violence | ~Semien
A false Yaqob is handed over by the Beta Israel and crucified
“In the ninth year he set out for Samen and gave battle to the [Beta Israel]: he beat them, took Takluy the rebel and
    had him put on the cross.”
= pritTaklouï le révolté et le fit mettre en croix
~ Basset adds, after Bruce, that the man claimed to be the lost emperor Yaqob, and that Gideon, king of the Beta
    Israel, gave him up to have peace.

@B 1609 genbot 7 | battle | Tsadda
Abuna Simon, head of the Ethiopian Church, dies in the revolt against the Jesuits
“Seltan-Sagad and the dejazmach Yolyos gave them battle at Sadda. Yolyos died, as did the abuna Sem'on and Abba
    Diyosqoros, on 7 genbot, a Thursday.”
= livrèrent bataille à Saddâ
= Yolyos mourut ainsi que l'abouna Sëm'on
~ The chronicle hides what happened: Yolyos, the king's own son-in-law, had risen for the old faith, and the abuna,
    who had excommunicated the king, was with him. By our count the day was a Friday.

@B Z12 | politics | Danqaz
Emperor Susenyos moves his seat to Danqaz
“In the twelfth year the king set up his residence at Danqaz and went to Habata.”
= le roi établit sa résidence à Danqaz et se rendit à Habatâ
~ Danqaz lies in the hills east of the later Gondar.

@N =1618 | discovery | Gish Abay
Pedro Páez, a Jesuit, comes to the springs of the Blue Nile
“It was during this expedition that the Portuguese Jesuit discovered the sources of the Abbay or Blue Nile, in the
    territory of Sakala. We know that Bruce, who visited these sources at the end of the eighteenth century, sought to
    give himself the honour of this discovery by passing over the name of his forerunner in silence.”
% in the year 1618
= le jésuite portugais découvrit les sources de
= en passant sous silence le nom de son devancier
~ Páez was born in Spain; the people of Sakala had of course always known the springs.

@B Z13 | battle | ~Begemder
Emperor Susenyos falls on Oromo raiders at Mashalamya
“learning of the attack of the [Oromo] of Begemder, he came in all haste, fell on them at Mashalamya, killed a
    considerable number of them and spared only a few”
= il accourut en toute hâte, fondit sur eux à Machalamyâ

@B Z14 | revolt | ~Angot
Yona'el, governor of Begemder, rises against the Franks' faith
“In the fourteenth year the prince went into the land of Angot to attack Yona'el, who had been dejazmach of Begemder.
    Like Yolyos, he had revolted because of the Franks.”
= le prince alla dans le pays d'Angot pour attaquer Yonâèl
= il s'était révolté à cause des Francs
~ The Franks are the Portuguese Jesuits and their converts.

@B Z16 | death | Danqaz
An Oromo chief kills the rebel Yona'el and brings the proof to the emperor
“he ravaged Amhara and Anaza, gave battle to the Walo and Utchale [Oromo], beat them … the [Oromo] Arka-Negus (friend
    of the king) killed Yona'el, whose private parts he carried to Danqaz.”
= il ravagea l'Amharâ et l'Anâza, livra bataille aux Gâllâs Oualos et Outhialés
= tua Yonâèl dont il porta les parties
~ Basset notes that it is the first time these annals mention this custom, common later.

@B Z17 | religion | ~Wag
Many die in Wag in the quarrel over the Franks' faith
“This year the people perished in Wag because of the Franks.”
= les gens périrent dans le Ouag à cause des Francs

@B Z19 | battle | ~Semien
Gideon, king of the Beta Israel, is killed in battle with Emperor Susenyos
“In the nineteenth year he passed into Samen, gave battle to the [Beta Israel] and killed Gideon.”
= livra bataille aux Falâchâs et tua Gédéouon

@B Z19 | revolt | ~Shewa
Gabriel, who rules Shewa against the Franks' faith, is killed
“At this time took place the arrival of Afonsu (Alfonso) the patriarch, and the rebel Qebryal (Gabriel), who reigned
    in Shewa, perished because of the Franks.”
= l'arrivée d'Afonsou (Alfonse) le patriarche
= qui régnait dans le Châouâ, périt à cause des Francs
~ The patriarch is Afonso Mendes, sent by the Pope.

@B Z20 | revolt | ~Semien
The pretender Za Manfas Qedus falls among the Beta Israel
“Then the prince went into Samen, attacked the [Beta Israel] and killed Za-Manfas-Qedus the rebel, son of the Abeto
    Arzo.”
= le prince se rendit dans le Samèn, attaqua les Falâchâs et tua Za-Manfas Qëdous
~ The patriarch Mendes, who was there, wrote that the man was brought to court in chains on 1 June 1626, after two
    hundred heads of leading Beta Israel.

@B Z21 | battle | ~Damot
Oromo horsemen turn back by surprise and kill Buko, the governor of Damot
“At this moment the [Oromo] killed the dejazmach Buko.”
= les Gâllâs tuèrent le dadjazmâtch Bouko
~ Basset adds, after Bruce, that they had ridden off as if to raid Enarya, that Buko dismissed his troops, and that
    they then came back.

@N 1628-12-12 | revolt | ~Tigray
Takla Giyorgis rises for the old faith in Tigray; he is beaten, and hanged with his sister
“on 12 December 1628 he beat the enemies, thanks to a panic … Takla-Giyorgis … took back his abjuration and was hanged
    with his sister Adero, who had encouraged him in his undertaking. The ladies of the court and the queen herself
    interceded for her, but in vain.”
= il vainquit les ennemis grâce à une panique
= fut pendu avec sa sœur Adero
~ He was the king's son-in-law and governor of Tigray, and had burned the missionaries' rosaries, crosses and missals.

@B 1621 maskaram 25 | death | ~Danqaz
Yamana Ab dies, his tongue cut out for the old faith
“In the twenty-third year died the Abetohun Yamana-Ab, who had his tongue cut out because of Christ, on 25 maskaram;
    the king did not leave his residence.”
= qui eut la langue coupée à cause du Christ

@B Z24 | revolt | ~Danqaz
Sartsa Krestos, who wanted to crown Prince Fasil, is executed with eight others
“In the twenty-fourth year he went into Lasta, which he ravaged. At the same time Abala-Krestos and the dejazmach
    Sartsa-Kesos, with eight of his partisans, were put to death.”
= il alla dans le Lâstâ qu'il ravagea
= avec huit de ses partisans furent mis à mort
~ Basset adds that he had proclaimed the king's son emperor, and that the prince himself marched against him and took
    him.

@B 1624 sane 3 | battle | Wayna Daga
Emperor Susenyos beats his own people at Wayna Daga, and his son begs him to give up the Franks' faith
“Lord king, see how everything is laid waste and troubled by this faith of the Franks, which we do not know, of which
    we have never heard, and which is not in the books of our fathers.” … “on Monday the 3rd Prince Seltan-Sagad gave
    battle at Wayna-Daga … the king exterminated his numerous troops”
= vois comme tout est désolé et troublé par cette croyance des Francs
= livra bataille à Ouaïnâ-Dagâ
~ The enemy were the peasants of Lasta under Malke'a Krestos.

@B 1624 sane 5 | religion | ~Danqaz
"I am weak, I am ill": Emperor Susenyos restores the old faith and hands his son the crown
“‘Let this faith be restored, and let my son Fasil reign. As for me, I am weak; I have committed faults, I am ill.’
    This happened on 5 sane; others say the 21st.”
= Que cette croyance soit rétablie et que mon fils Fâsil règne
= Pour moi je suis faible; j'ai commis des fautes, je suis malade
~ The faith is that of Alexandria. Susenyos died, still a Catholic, three months later.

@N =1632 | culture | ~Gondar
Ethiopia sings that its sheep have escaped "the hyenas of the West"
“Behold, the sheep of Ethiopia have escaped / From the hyenas of the West, thanks to the teaching of the apostle Mark
    / And of Cyril, pillars of the Church of Alexandria. / Rejoice, rejoice and sing Alleluia, / Ethiopia has escaped
    from the hyenas of the West.”
% on the end of the Catholic years
= Voici que les brebis d'Ethiopie ont échappé
= Réjouissez-vous, réjouissez-vous et chantez Alléluia
~ It was the people's song on the return to the old faith, printed by Hiob Ludolf in Germany in 1681.

@N =1638 | death | Rueil
Zaga Christ, who says he is the son of an Ethiopian emperor, dies near Paris
“His imposing air and his cleverness won him a good welcome from Louis XIII and his court. He died in 1638, of a
    pleurisy according to some, of his debauches according to others. It is for him that they made the well-known
    epitaph: ‘Here lies the king of Ethiopia, the original or the copy.’”
= le firent bien accueillir de Louis XIII et de la cour
= L'original ou la copie
~ He claimed to be a son of Yaqob, the emperor whom Susenyos had overthrown in 1607.

@P F1 | death | ~Semien
Se'ela Krestos, the Catholics' champion and the old emperor's brother, is hanged on a cedar
“he deported the ras Se'ela-Krestos first to Shewada, then to the lowland of Abaro-Amba. There they hanged him on a
    cedar, and he died.”
= il déporta le ras Se'ela-Krestos d'abord dans le Shewada
= on le pendit à un cèdre et il mourut

@P F1 | religion | ~Libo
A false patriarch ordains priests, and the Catholic one is sent away
“This year came the patriarch whose name was Rezeq; he consecrated the altar and conferred the diaconate and the
    priesthood. But he was a false patriarch. The Frank Afonsu went back to his country.”
= il consacra l'autel, et conféra le diaconat et la prêtrise
= Le Franc Afonsu retourna dans son pays
~ Afonsu is Afonso Mendes, the Latin patriarch.

@P F2 | epidemic | ~Dambya
An epidemic called Fangel sweeps Ethiopia in the rainy season
“and spent the rainy season at Dokit, and during the rainy season there was a scourge that they call Fangel.”
= pendant l'hiver il y eut un fléau qu'on appelle Fangel
~ Perruchon translates cholera, after an Amharic dictionary of his own day; what the disease was is not known.

@P 1627 hamle 12 | revolt | ~Libo
A rebel sits down on the emperor's throne with a candlestick for a crown, and is killed
“The rebel put on his head a candlestick, which he took for the crown, and all the men and the women of low degree
    welcomed him, dancing and singing: ‘Now the sun that was hidden has appeared.’ … The rebel Malke'a-Krestos
    perished by the hand of Qozmos, a soldier of the Abeto Galawdewos, and his army was wiped out.”
= Le rebelle mit sur sa tête un chandelier
= Maintenant le soleil qui était caché est apparu
~ He led the people of Lasta, who had fought the old emperor for their faith. Emperor Fasilides had fled the palace,
    taking the real crown with him.

@P F6 | war | ~Lasta
Emperor Fasilides' army starves in Lasta, and men eat their shoes and their shields
“The troops were tried by hunger and cold, to the point that several ate their shoes and their shields. Donkey meat
    was sold along with beef in the markets at that time.”
= au point que plusieurs mangèrent leurs chaussures et leurs boucliers
= On vendait de la viande d'âne en même temps que de la viande de boeuf

@P 1639 hedar 23 | politics | ~Gondar
Emperor Fasilides has his brother Galawdewos chained and exiled
“On 23 hedar, a Thursday, the Abeto Galawdewos was seized, put in chains and exiled.”
= un jeudi, 'Abeto Galawdewos fut pris, enchaîné et exilé

@P F15 | religion | Daga
Emperor Fasilides walks over the island of Dek on foot and promises its people a church
“Then he entered the island of Daga, went over the whole territory of Daq on foot, without bringing a mule or a horse
    there, and promised the inhabitants to build them a church at Daga.”
= parcourut à pied tout le territoire de Daq, sans y amener une mule ni un cheval
~ Daga and Dek are islands in the middle of Lake Tana.

@P F17 | religion | ~Gondar
Two rival bishops arrive from Egypt, one sent for by the emperor, one by his jailed brother
“Abba Yohannes, who had come by the Dankali, was not named metropolitan. He was exiled to Sarka because he had been
    sent for by the Abeto Galawdewos … As for Abba Mika'el, who had come by Sennar, he was made bishop, because he had
    been sent for by the king.”
= arrivèrent deux évêques, Abba Mika'el et Abba Yohannes
= il fut établi évêque, parce qu'il avait été mandé par le roi

@P F21 | disaster | ~Gondar
A great famine called Kabab strikes Ethiopia
“At this time there was a great famine called Kabab.”
= A cette époque, il y eut une grande famine appelée Kabab

@P F21 | religion | Daga
Emperor Fasilides carries the altar of St Stephen to the island of Daga on his own head
“at this time he had the sanctuary of Daga built; it was built in three years. The king placed there the altar of
    Stephen, which he brought on his head … He gave the land of Zebed in fief to the priests”
= il fit construire le sanctuaire de Daga; il fut construit en trois ans
= Le roi y plaça l'autel d'Etienne, qu'il apporta sur sa tête

@P F23 | religion | ~Aringo
A synod at Aringo debates the anointing of Christ
“he carried the war into Lasta, then left it again, spent Lent at Aringo and gathered a synod there on the question of
    the anointing.”
= passa le carême à 'Aringo et y rassembla un synode à cause de la question de l'onction
~ What the Holy Spirit's anointing did to Christ divided the Church of Ethiopia into parties for more than two hundred
    years.

@P F26 | violence | ~Magwina
The monastery of Magwina is destroyed and its monks are killed
“At this time took place the destruction of Magwina; several monks died, among them the abuna Amha-Giyorgis, and were
    martyrs.”
= eut lieu la destruction de Maguina; plusieurs moines moururent

@P F28 | revolt | ~Aringo
The rebel lord of Lasta gives himself up in chains, and is given the emperor's daughter
“This Lake came of himself, in chains and stripped of his clothes. The king gave him for wife his daughter named the
    Wezaro Tawklya, who had no child.”
= Ce Lake vint de lui-même, enchaîné et dépouillé de ses vêtements
~ He was the son of Malke'a Krestos, who had taken the throne for a moment in 1635.

@P F30 | battle | ~Begemder
Raiders of the Waro Menu Oromo are destroyed in Begemder
“Then he sent the dejazmach Mahdara-Krestos into Begemder, to protect that province against the Waro-Menu [Oromo], of
    whose march he had heard; he made war on them and killed them to the last man.”
= pour protéger cette province contre les Gallas Waro-Menu
= il leur fit la guerre et les tua jusqu'au dernier

@P F33 | other | ~Gondar
Ethiopia sees a comet
“At this time a star showed a sign like a tail.”
= une étoile montra un signe semblable à une queue
~ The great comet of the winter of 1664–65 was seen all over the world, and a second one came in the spring.

@P F34 | religion | ~Aringo
Emperor Fasilides has the Catholics' books burned
“The thirty-fourth year … he spent the summer at Aringo and had the books of the Franks burned.”
= fit brûler les livres des Francs

@P F34 | disaster | ~Gondar
A famine called Samsem strikes Ethiopia
“There was a famine that they called Samsem.”
= Il y eut une famine qu'on appela Samsem

@P 1660 teqemt 10 | death | ~Azazo
Emperor Fasilides, builder of Gondar's castle, dies
“In the thirty-sixth year of his reign King Fasiladas died and went into the world of his fathers. He was buried at
    Azazo; then his body was dug up, carried to the island of Daga, whose church he had restored, and laid there.”
= le roi Fasiladas mourut et alla dans le monde de ses pères
= on le transporta à l'île de Daga
~ Basset's manuscript gives the day, 10 teqemt.

@B Y3 | politics | Gondar
Emperor Yohannes I orders the Muslims to live apart from the Christians
“The third year, he ordered the Muslims to withdraw from among the Christians.”
= il ordonna aux musulmans de se retirer du milieu des chrétiens
~ Gondar's Muslims, mostly traders and weavers, lived from then on in a quarter of their own below the town.

@B Y5 | religion | ~Gondar
The head of the Church, Abuna Krestodolu, is jailed, and Sinoda takes his place
“The fifth year, the king had the abuna Krestodolu imprisoned and replaced him by the abuna Sinoda”
= le roi fit emprisonner l'abouna Krëstodolou et le remplaça par l'abouna Sinodâ

@B 1673 tahsas | politics | ~Gojam
Prince Iyasu flees from his father by night, across the Blue Nile
“the Abeto Iyasu, his son, left during the night, crossed the river Abbay and stayed in the house of his sister; the
    dejazmach Asrat pursued him as far as the river, but did not reach him. In the month of genbot the Abeto Iyasu,
    after making oaths and promises, was reconciled with his father.”
= partit pendant la nuit, passa le fleuve Abâoui et demeura dans la maison de sa sœur
= se réconcilia avec son père

@B 1674 teqemt 10 | religion | ~Gondar
A synod sides with the party of the Union and excommunicates its opponent
“the king held a synod in which Abba Niqolawos disputed with Abba Akala-Krestos and quoted arguments drawn from the
    scriptures, to prove that it was by its union with the Word that the body (of the Messiah) had become a precious
    substance. He beat his opponent, published a manifesto proclaiming this opinion and excommunicated Abba
    Akala-Krestos.”
= pour prouver que c'était par son union avec le Verbe
= Il vainquit son adversaire, publia un manifeste

@B 1674 hamle 15 | death | Gondar
Emperor Yohannes I dies
“The Abeto Iyasu fled a second time and was stopped near the river Baqlo. The prince went to Gondar and fell ill; he
    died on 15 hamle and was buried at Sadda.”
= Abéto Iyâsou s'enfuit une seconde fois
= il mourut le 15 de hamlé et fut enterré à Saddâ

@B 1675 tahsas | politics | Wahni
Emperor Iyasu I brings the imprisoned princes down from Mount Wahni for a feast
“the king went to Wahni, where he had the princes, sons of the kings, come down … He gave them a feast at the foot of
    the mountain and gladdened them with dishes and drinks. They blessed him, saying: ‘May the Lord not let the
    kingship leave your family, for ever; in other days your father, Prince Yohannes, made us suffer hunger and
    nakedness for fifteen years.’”
= Il leur donna un festin au pied de la montagne
= nous fit souffrir de la faim et de la nudité pendant quinze ans
~ Every male of the royal family but the emperor's own sons was kept on this rock, so that none could claim the
    throne.

@B I4 | revolt | ~Gondar
A general and an abbot proclaim a rival emperor, Yeshaq, who is soon caught
“the dejazmach Wale revolted with Abba-Tabdan, the superior of Gwandj … and they proclaimed king a rebel called
    Yeshaq. At this news an immense royal army marched … and seized the pretender.”
= le dadjazmâtch Oualé se révolta avec Abbâ-Tabdân
= proclamèrent roi un rebelle appelé Yëshaq

@B I5 | religion | ~Gondar
Thirty-seven doctors excommunicate the party of the Anointing
“there was a synod made up of thirty-seven doctors, the abuna, the Etchege, the king and the magistrates; they
    strengthened the faith by excommunicating those who said that the Son of God was known by the anointing of the
    Holy Spirit.”
= composé de trente-sept docteurs, de l'abouna, de l'Ethiagé, du roi et des magistrats
~ The Etchege was the head of Ethiopia's monks.

@B I6 | religion | ~Yebaba
Monks who will not debate at the synod of Yebaba are chained and exiled
“The partisans of Abba-Tabdan … said: ‘First send us back to our convent, for we have been persecuted.’ The Ras
    Anstasyos grew angry with them and replied: ‘Answer what you are asked.’ They refused and were excommunicated …
    The king had them put in chains, exiled them and went to Gondar.”
= D'abord renvoie-nous à notre couvent, car nous avons été persécutés
= Le roi les fit enchaîner, les exila et alla à Gondar

@B I7 | violence | ~Gondar
A great lady of Gondar is killed by her servant as she prays in church
“came the death of Yemrais, wife of the Ras Anstasyos and daughter of the dejazmach Darao, in this way: her servant
    Gabr killed her without reason with his sword, while she was praying in the church of the Trinity. This Gabr was
    condemned and executed.”
= tandis qu'elle priait dans l'église de la Trinité
= Ce Gabr fut condamné et exécuté

@B =1689 | other | ~Gondar
Ethiopia sees a comet
“The eighth year (1689), the time of the gospel of Mark, a star with a tail was seen.”
% in the eighth year of Iyasu I
= on aperçut une étoile à queue
~ It must be the southern comet of December 1689.

@B I8 | death | ~Gondar
The emperor's mother dies "the Egyptian death"
“his mother, the Itege Subla-Wangel, daughter of the Abeto Gabra-Masqal, died of the Egyptian death. The prince came
    back, wept for her and had her carried to the island of Mesraha, with the ceremonial of queens.”
= mourut de la mort égyptienne
= la fit transporter dans l'île de Mësrâhâ
~ The chronicle uses the words again of a treasurer in 1703, “for he was made to drink poison”.

@B 1683 ter 9 | politics | ~Aringo
Emperor Iyasu I forbids girls to ride on saddled mules, carry lances and go to war
“On 9 ter he had a proclamation published by which young girls were forbidden to ride on mules with a saddle … he
    forbade them to carry lances and to take part in expeditions, in imitation of men.”
= il était défendu aux jeunes filles de monter sur des mules avec une selle
= il leur interdit de porter des lances et de prendre part aux expéditions

@B I9 | religion | Aksum
Emperor Iyasu I opens the Ark of Zion at Aksum with his own hand
“he left for Aksum, where he received communion on a Sunday. The next day he went into the sanctuary and opened with
    his hand the ark of Zion, which the priests could do only with many keys.”
= où il reçut la communion un dimanche
= ouvrit de sa main l'arche de Syon

@B 1684 genbot 11 | war | ~Zigam
Emperor Iyasu I beats the Zigam Agaw and fines them two thousand oxen
“he came among the Zigams on 11 genbot; towards three o'clock he sent his vanguard against them, took booty and killed
    many enemies. He pardoned the survivors and gave them back what he had taken from them, but by a proclamation he
    laid on them a fine of two thousand oxen, on top of their former tribute.”
= Il pardonna aux survivants et leur rendit ce qu'il leur avait pris
= il leur imposa une amende de deux mille boeufs

@B 1685 ter | war | ~Mareb
Emperor Iyasu I holds the river Mareb until the people of its hills die of thirst
“He left not one survivor, came back to Tsaada-Amba on the bank of the river Mareb, and held its valley for three
    days, until the greater part of the [people of the lowlands] had perished of thirst, for the people of Tsaada-Amba
    have no other water than that of the Mareb.”
= Il ne laissa pas un survivant, revint à Tsaâdâ-Ambâ
= eût péri de soif, car les gens de Tsaâda-Ambâ n'ont d'autre eau que celle du Marab

@B 1685 yakatit 5 | politics | Aksum
The daughters of Zion welcome Emperor Iyasu I to Aksum with songs
“On 5 yakatit the king came to Aksum on horseback … The priests of Aksum also went to meet him, and so did the
    daughters of Zion, with shouts of joy and songs, and they brought him the Law, as is the royal custom set by the
    rule of Zion from Menilek until now.”
= le roi arriva à cheval à Aksoum
= ainsi que les filles de Syon avec des acclamations et des chants

@B 1685 yakatit 12 | politics | Massawa
Emperor Iyasu I cuts off Massawa's food until its lord gives back stolen goods
“‘Publish this proclamation in your lands: let no one go to carry to Massawa either honey, or butter, or wheat.’ They
    obeyed. When the naib Musa saw that no more provisions were brought, by order of the king, he left Massawa on 12
    yakatit, went to find Iyasu, who was then at Aksum, and brought him the things that he had taken from Murad”
= que personne n'aille porter à Masouâ ni miel, ni beurre, ni blé
= il partit de Masouâ le 12 de yakâtit

@B I11 | culture | Debre Berhan Selassie
Great bells, a gift of the Dutch, wake all Gondar
“It was this Murad who brought the great bells of Dabra-Berhan, whose sound is heard as far as Dambya and Kossoge and
    which wake the whole capital: it was a present sent to Iyasu by the king of Holland”
= Ce fut ce Mourâd qui apporta les grandes cloches de Dabra-Bërhân
= c'était un présent envoyé à Iyâsou par le roi de Hollande
~ Murad was an Armenian or Syrian trader who served three emperors as their envoy to the Dutch in Java. Holland had no
    king: the bells will have come from its East India Company.

@B 1685 yakatit | politics | Aksum
A general once cut down alive from the gallows is condemned to death again, and pardoned
“under the reign of Yohannes, the judges had condemned him to death, for a crime committed in Enfraz, and had hanged
    him from a tree. King Yohannes showed himself merciful and had him at once taken down from his gibbet and called
    back to life.”
= l'avaient pendu à un arbre
= le fit aussitôt détacher de son gibet et rappeler à la vie
~ This was the dejazmach Galawdewos, who had blown the retreat and left the drums and the men of Tigray to the enemy.
    Iyasu only took his offices from him.

@B 1685 sane 27 | disaster | Wahni
Lightning kills Prince Qeladj on Mount Wahni, the prison of the royal princes
“On 27 sane the lightning killed, at Wahni, the Abeto Qeladj, brother of King Iyasu. … He was buried in the island of
    Mesraha.”
= la foudre tua, à Ouahni, Abéto Qëladj, frère du roi Iyâsou

@B 1685 hamle 26 | religion | Gondar
A letter from the patriarch of Alexandria puts down one head of the Ethiopian Church and sets up another
“all the magistrates and the priests gathered in the king's palace, opened the seal of the patriarch and read his
    letter, which ran thus: ‘We have ordained Abba Marqos and we have deposed Abba Sinoda.’ The king said: ‘Let it be
    done according to the will of the patriarch.’”
= Nous avons ordonné Abbâ Mârqos et nous avons destitué Abbâ Sinodâ
= Qu'il soit fait selon la volonté du patriarche

@B 1686 tahsas 1 | religion | ~Magwina
The abbot of Magwina slips away by night to Egypt with twelve disciples
“Abba Eda-Krestos, of Magwina, disappeared. He left on a night when he was in the house of the Abeto Surahe-Krestos …
    and went to Egypt, taking with him twelve monks, his disciples. The monks pursued him as far as Waldebba, but they
    did not reach him and came back with sadness.”
= alla en Egypte, emmenant avec lui douze moines ses disciples
= mais ils ne l'atteignirent pas et revinrent avec tristesse

@B 1686 ter 26 | founding | Debre Berhan Selassie
Emperor Iyasu I carries the ark into his new church, Debre Berhan Selassie, on his own head
“On 26 ter, a Sunday, the king consecrated the ark of the Holy Trinity, and followed it as far as Dabra-Berhan … The
    kettledrums were set on camels. Iyasu, having gone as far as the door of the porch of the church, came down from
    his horse, carried the ark on his head into the sanctuary, and there it was consecrated by Abba Marqos the
    patriarch”
= Les timbales étaient placées sur des chameaux
= porta l'arche sur sa tête jusque dans le sanctuaire

@B 1686 hamle 7 | culture | Debre Berhan Selassie
Gondar keeps the feast of the Trinity at Debre Berhan for the first time
“On 7 hamle they began to celebrate the feast of the Trinity at Dabra-Berhan.”
= on commença à célébrer la fête de la Trinité à Dabra-Bërhân

@B I12 | epidemic | ~Gondar
A violent epidemic called Tananqe breaks out in Ethiopia
“This year there appeared a very violent scourge called Tananqe.”
= Cette année apparut un fléau très violent appelé Tânânqé

@B I14 | war | ~Damot
Emperor Iyasu I rides to Damot in secret, dressed as a simple officer
“Iyasu went to Damot in secret and in the guise of a simple officer, when he learned of the coming of the [Oromo];
    but, not having met them, he came back to Gondar”
= alla dans le Dâmot en secret et sous l'apparence d'un simple officier

@B I14 | religion | Tadbaba Maryam
Emperor Iyasu I greets the bones of five emperors at Tadbaba Maryam and leaves the church his robe
“in visiting the sanctuary he greeted the bones of the princes Tewodros, Yeshaq, Andryas, his son, Galawdewos and
    Minas. The next day he gave his royal robe, which charmed the eyes, to the church of Tadbaba-Maryam”
= il salua les ossements des princes Téouodros, Yëshaq
= il donna son vêtement royal, qui charmait les yeux

@B 1689 teqemt 7 | politics | ~Gondar
Emperor Iyasu I threatens the monks of Debre Libanos to make them give up a refugee
“‘Bring Giyorgis here, and if he escapes from your hands, know that I shall make war on you, that I shall fight you,
    and that the pact which has existed from Yekuno-Amlak until now will be destroyed.’ After deliberating, they
    handed their prisoner over to the prince”
= Amenez ici Giyorgis, et s'il s'échappe de vos mains
= le pacte qui a existé depuis Yëkouno-Amlâk jusqu'à présent sera détruit
~ Emperor Yekuno Amlak, who took the throne in 1270, was said to have promised the abbots of Debre Libanos a third of
    the kingdom for their help.

@B 1689 ter 12 | war | ~Gondar
General Basle lets a captured emir slip away, and the young men of Gondar laugh at him
“the soldiers said to Basle: ‘Let us kill the emir; what is the good of keeping him prisoner?’ He refused their
    proposal … Abderbacha left with him the next day, then he fled into his own country. … The whole capital held him
    for a fool, and the young men made fun of him.”
= Tuons l'émir ; à quoi bon le garder prisonnier
= Toute la capitale le considéra comme un sot, et les jeunes gens se moquèrent de lui
~ The emir ruled Balaw, in the lowlands to the west.

@B 1690 miyazya 28 | violence | ~Aringo
A conspirator caught by moonlight in the palace of Aringo is handed over and hanged
“they had found him, by the light of the moon, in the palace of Aringo, where he was deliberating … the king had
    Pawlos shut up … then he handed him over to the men of Satuni … who took him away and hanged him in their town of
    Bure.”
= à la clarté de la lune, dans le palais d'Aringo
= le pendirent dans leur ville de Bouré

@B 1690 sane | violence | ~Gojam
Emperor Iyasu I wipes out the Dangesh to avenge his grandfather's lost army
“the king set out alone from Aringo and ravaged the land of the Dangesh; it was they who had beaten the Abeto
    Be'ela-Krestos, killed the men of Zaga and of Batro, and left no survivor of the troops of Alam-Sagad. Iyasu
    exterminated them and spared none.”
= ravagea le pays des Dângech ; c'étaient eux qui avaient vaincu
= Iyâsou les extermina et n'en épargna aucun
~ Alam Sagad is Emperor Fasilides, whose men had died there in 1652.

@B 1691 hedar | economy | ~Gondar
Emperor Iyasu I fixes the tolls on salt, to stop the robbing of merchants
“They told him the story of the oppression of the merchants. … Iyasu said: ‘Out of five mules that carry salt, let
    there be one bar of salt … and whoever levies a tax on a load will see his house plundered.’ The king had this
    decision written in the book of the chronicle … so that it might last from generation to generation.”
= Ils lui racontèrent l'histoire de l'oppression des marchands
= Que sur cinq mules qui portent du sel, il y ait une pièce de sel
~ Bars of salt from the Danakil desert were the small money of Ethiopia.

@B I17 | other | Debre Libanos
Emperor Iyasu I grieves over the ruins of Debre Libanos
“The prince then went to Dabra-Libanos, the burial place of Takla-Haymanot. When he saw the devastation done by Gragn,
    he was grieved by it”
= Lorsqu'il vit la dévastation de Grâñ, il en fut affligé
~ The monastery had been burned in 1531, and Oromo now lived around it.

@B 1691 hamle 7 | culture | Debre Berhan Selassie
Emperor Iyasu I takes an ornament worth 150 ounces of gold from his neck and gives it to the priests
“on 7 hamle he went up to Dabra-Berhan to celebrate the feast of the Trinity, after the custom of the kingdom, and
    gave the priests ornaments that he took off his neck. The value of this finery was a hundred and fifty ounces (of
    gold).”
= donna aux prêtres des ornements qu'il ôta de son cou
= La valeur de cette parure était de cent cinquante onces

@B 1692 hedar | disaster | ~Begemder
Hunger and bitter cold strike the imperial army at Dabra Garza
“At this time the Ras Fares made an expedition to Dabra-Garza with the royal troops. Then there came a famine and a
    violent cold: it was impossible for anyone to hold the reins or to set a foot in a stirrup, because of the extreme
    cold.”
= Alors il arriva une famine et un froid violents
= à cause de l'excès du froid

@B 1692 miyazya 29 | battle | ~Gudru
The Gudru Oromo beat Emperor Iyasu I, and the chronicle's own author falls
“among the king's soldiers who perished on that day there was … the Azaj Hawarya-Kesos, who wrote the history of King
    Iyasu down to this time. When he fell, he had the royal ring on his finger. Then a scribe who was under his
    orders, called Abba-Kefle, went to the place where the Azaj Hawarya-Kesos had fallen and took away the royal
    seal.”
= arrivèrent dans un défilé et exterminèrent les Boursâs et les Thiafantâs
= Lorsqu'il succomba, il avait au doigt l'anneau royal

@B I19 | epidemic | ~Gondar
An epidemic called Gudru breaks out in the rainy season
“That same rainy season there broke out a scourge called Gudru.”
= Le même hiver, éclata un fléau appelé Goudrou
~ It bears the name of the Oromo who had beaten the emperor the year before.

@B 1694 nahase 3 | death | Tana Qirqos
Abba Sebhat La-Ab, the poet of the Trinity, dies, and the emperor sails with his body to Lake Tana
“On 3 nahase died Abba Sebhat-La-Ab, a monk of Tana, the author of the Image of the Holy Trinity, at Dabra-Berhan. The
    king grieved, for he loved him much; he went with him as far as Tana, to the island of Saint Qirqos, where they
    buried him.”
= auteur de l'image de la sainte Trinité, à Dabra-Bërhân
= Le roi s'affligea, car il l'aimait beaucoup

@B 1696 maskaram 1 | disaster | Gondar
A hurricane on New Year's Day throws down houses at Gondar and kills more than thirty people
“there were great troubles among the population of Gondar, because of a violent hurricane that they called taro, which
    threw down the dwellings of the inhabitants of the capital and that of the king, destroyed the tower of Jan-Taqal
    and killed many of those who had taken refuge there, to the number of thirty and more”
= à cause d'un ouragan violent qu'on appela taro
= détruisit la tour de Jân-Taqal et fit périr beaucoup de ceux qui s'y étaient réfugiés
~ Later books tell of an earthquake that ruined the castle in 1704; it may be the same event.

@B 1696 magabit 10 | battle | ~Tulu Amara
Emperor Iyasu I's muskets beat the Mecha Oromo at Tulu Amara, and their champion Dilamo falls
“The royal army stood firm and made the dreadful noise of Abderbacha's musketry heard. Many valiant warriors of the
    Mecha fell under the blows of lance and gun, and in front of them all, Dilamo. … The height of this Dilamo was
    lofty, and his breadth very great.”
= L'armée royale tint ferme et fit entendre le bruit de la mousqueterie
= La hauteur de ce Dilâmo était élevée, et sa largeur très grande

@B I22 | discovery | ~Enarya
Emperor Iyasu I crosses the Gibe to Enarya and is given a brown leopard
“Iyasu, after accomplishing these exploits and ravaging all the districts of the Gibe and the land of Teqwer, came as
    far as Enarya, whose church and market he visited. After receiving from the sovereign of that country presents
    that consisted of a brown leopard and of horses, he set out again.”
= arriva jusqu'à l'Enâryâ dont il visita l'église et le marché
= des présents consistant en un léopard brun et en chevaux
~ He was the last emperor of Gondar to go so far south.

@B =1706 | politics | Dek
Sick and deserted, Emperor Iyasu I gives up his throne: "the kingdom of heaven is preferable"
“he fell ill and withdrew, saying: ‘I recognise that the will of the Lord is to make Takla-Haymanot reign; for me, the
    kingdom of heaven is preferable.’ … He himself went to Daq”
% in the spring after his son Takla Haymanot had been crowned against him
= Je reconnais que la volonté du Seigneur est de faire régner Takla-Hâïmânot
= Lui-même alla à Daq
~ Daq, or Dek, is the great island of Lake Tana.

@B =1706 | epidemic | ~Dambya
A deadly cough breaks out in the young emperor's camp at Bartcha
“the new king left Bartcha, for a dangerous cough reigned there. Many people fell ill, and there were some who died of
    it.”
% in the first spring of Takla Haymanot I
= car une toux dangereuse y régnait
= il y en eut qui en moururent

@B =1706 | religion | ~Aringo
"Can faith be restored by proclamation, like a fief?" The young emperor refuses Gojam's exiled monks
“‘We have been in exile for twenty-four years.’ Takla-Haymanot answered them: ‘Is it possible to restore your faith by
    a proclamation, like an inheritance or a fief? Only, if you wish, I will grant you a synod.’”
% in the first spring of Takla Haymanot I
= Nous avons été en exil pendant vingt-quatre ans
= Est-il possible de rétablir votre foi par une proclamation

@B 1698 miyazya | battle | ~Aringo
Ras Fares, the young emperor's man, destroys the army of Anore, governor of Gojam
“In the month of miyazya the soldiers of the Ras Fares and those of the dejazmach Anore gave each other battle at
    Ne'usa-Meknyat, the same as Dorho of Tsabaya. The troops of the second were beaten; his two sons fell and he
    himself perished at Aringo.”
= les soldats du Ras Fârès et ceux du dadjazmâtch Anoré se livrèrent bataille
= ses deux fils succombèrent

@B 1699 teqemt 5 | violence | Tchaqla Manzo
Iyasu I, the great emperor of Gondar, is murdered on an island of Lake Tana by his son's men
“‘If we spare him, the men of Anore will bring him out and take him to Gojam, where he will reign: let us decide what
    will be best for us.’ Having spoken thus, on 5 teqemt, they first wounded Iyasu with a gunshot; then Dermen ran
    him through, and they burned him.”
= ils blessèrent d'abord Iyâsou d'un coup de fusil
= Dërmën le perça (de son épée), et ils le brûlèrent

@B 1699 genbot 30 | disaster | Debre Berhan Selassie
Lightning burns the church of Debre Berhan at Gondar
“On 30 genbot, a Sunday, the lightning set fire to Dabra-Berhan.”
= un dimanche, la foudre incendia Dabra-Bërhân
~ The church of today, with its ceiling of painted angels, was built in its place later in the century.

@B 1700 maskaram | revolt | Gondar
A usurper, Amda Seyon, has himself crowned in the palace of Gondar
“the people of Gojam gathered at Yebaba, proclaimed king a usurper named Amda-Seyon and troubled the whole country. …
    having come to the palace, he carried out the ceremonies of the coronation and made appointments and dismissals”
= proclamèrent roi un usurpateur du nom de Amda-Syon
= accomplit les cérémonies du couronnement

@B 1700 maskaram 21 | battle | ~Yebaba
The usurper Amda Seyon is beaten at Gajaro Meda, and monks fall in the front rank
“On 21 maskaram, a Friday, the feast of the commemoration of Our Lady (Mary), they fought a great battle at
    Gajaro-Meda. The victory stayed with Dermen. In the front rank fell the monks of Gojam, excommunicated under the
    reigns of Fasil and of Iyasu”
= ils se livrèrent une grande bataille à Gajiaro-Médâ
= Au premier rang succombèrent les moines du Gojâm

@B 1700 sane 25 | violence | ~Agawmeder
Emperor Takla Haymanot I is murdered while hunting buffalo
“He went hunting and killed a buffalo. The conspirators marvelled and said: ‘If we leave him, he will go back to
    Gondar and have us all killed without sparing us: come, let us kill him here.’ … they ran the king through with a
    sword, threw him from his mule, and so too his squire, named Giyorgis, whom they killed with him.”
= Si nous le laissons, il reviendra à Gondar et nous fera tous périr
= le renversèrent de son mulet ainsi que son écuyer
~ Two years before, he had let his own father be murdered.

@B 1700 hamle | religion | ~Enfraz
Emperor Tewoflos proclaims a disputed doctrine by edict, and the monks protest
“‘You are changing religion by your edict, like an inheritance and a fief, without the consent of the synod.’ He
    answered them: ‘I do not hate you, but I adopt the opinion of Gojam.’”
= Tu altères la religion par ton édit
= je ne vous hais pas, mais j'adopte l'opinion du Gojâm
~ Gojam held that the anointing by the Holy Spirit made Christ the Son of God.

@B 1701 teqemt 5 | violence | Gondar
Two years to the day after Iyasu I's murder, Queen Malakotawit and the killers are executed
“They hanged Malakotawit and her brother Pawlos on a gibbet; as for Dermen and Gabarma-Kassa, the murderers of
    Takla-Haymanot, they were run through with a pike, and Elhat-Tasfa and the two Muslim musketeers who had murdered
    Iyasu … were killed with gunshots and cutlasses. On that day the king celebrated his brother's feast with
    kettledrums at Dabra-Berhan, and gave a banquet”
= On pendit à un gibet Malakotâouit et son frère Pâoulos
= En ce jour, le roi célébra la fête de son frère avec des timbales

@B =1709 | epidemic | ~Gondar
A violent epidemic strikes Ethiopia in the rainy season
“That rainy season a violent scourge appeared.”
% in the first year of Tewoflos
= Cet hiver apparut un fléau violent

@B 1702 hedar 24 | founding | ~Gondar
Emperor Tewoflos dedicates a church in a dismissed minister's palace and calls it Noah's Ark
“On 24 hedar he dedicated the sanctuary of the three hundred and sixteen orthodox fathers (of the council of Nicaea)
    in the palace of the Beht-Wadad Basle, and called it Hamara-Noh (Noah's ark).”
= il fit la dédicace du sanctuaire des trois cent seize pères orthodoxes

@B 1702 hamle 20 | revolt | Ebenat
The pretender Nabahna Yohannes loses his nose and ears, and is let go
“he convicted them of having proclaimed king a rebel called Nabahna Yohannes. He was taken the next day in the land of
    Ebnat as he fled; they cut off his nose and his ears and let him go.”
= il les convainquit en effet d'avoir proclamé roi un rebelle
= on lui coupa le nez et les oreilles et on le laissa aller

@B 1703 miyazya 2 | battle | ~Yebaba
Emperor Tewoflos beats the rebel Tige and his Oromo allies at Yebaba
“The Basos and Liban soldiers were beaten … The usurper vanished and was not found again; Tige fled with his two sons,
    but they were met by a peasant of Waramit who stopped them and carried their heads to Yebaba.”
= Les soldats Bâsos et Libâns furent vaincus
= ils furent rencontrés par un paysan de Ouarâmit

@B =1711 | violence | ~Yebaba
Emperor Tewoflos burns a church with more than five hundred Oromo inside
“There was near this town a church called Dabra-Maom, where more than five hundred [Oromo] took refuge. The king,
    having learned of it, ordered it to be set on fire, saying: ‘I shall have a new one built,’ and burned it. All
    those who had sought a refuge there perished in the flames, and not one escaped to carry the news.”
% after the battle of Yebaba in April 1711
= une église appelée Dabra-Maom où se réfugièrent plus de cinq cents Gâllâs
= Tous ceux qui y avaient cherché un refuge périrent dans les flammes

@B 1703 nahase 19 | violence | Atronsa Maryam
Oromo raiders destroy Atronsa Maryam and throw an emperor's bones into the abyss
“the [Oromo] came and destroyed the paintings of Atronsa-Maryam, killed its priests and led away into captivity all
    the men and all the women. As for this picture and the coffin that held the bones of King Baeda-Maryam, the
    [Oromo] threw them down into the abyss, on 19 nahase, a Sunday.”
= tuèrent ses prêtres et emmenèrent en captivité tous les hommes et toutes les femmes
= les précipitèrent dans l'abîme

@B 1704 teqemt 5 | death | Gondar
Emperor Tewoflos dies five years to the day after his brother Iyasu's murder
“On 5 teqemt, a Wednesday, King Tewoflos died, and was buried at Sadda. The length of his reign was three years and
    three months.”
= mourut le roi Téouoflos, qui fut enterré à Saddâ

@B 1704 sane | violence | Gondar
Emperor Yostos blinds six officials, the very men who had made him king
“In the month of sane he had six officials imprisoned in the house of the dejazmach Asme … and had their eyes torn
    out. … It was they who had formerly proclaimed him king and who were now working to depose him.”
= et leur fit arracher les yeux
= C'étaient eux qui auparavant l'avaient proclamé roi

@B O3 | founding | ~Gondar
Emperor Yostos has a church of the Nativity built at Gondar
“then he came back to Gondar to have a church built in honour of the Nativity.”
= il revint à Gondar pour faire construire une église en l'honneur de la Nativité

@B O4 | other | ~Tcherqin
An elephant kills the treasurer Yared on the emperor's hunt
“Yostos went in person to Yebaba, and from there to Tchenqin to hunt. An elephant killed the Badjerond Yared, who was
    carried away and buried at Qaha.”
= Un éléphant tua le Badjërond Yârèd

@B 1708 yakatit 3 | violence | Gondar
Palace guards kill six grandees beside the sick emperor and proclaim Dawit, Iyasu's son
“the soldiers took their lances and ran six of them through … There was tumult, and during the night the guards made
    this proclamation: ‘Let our king Dawit reign, the son of our king Iyasu.’ This happened on 3 yakatit, a Sunday.”
= les soldats prirent leurs lances, et en percèrent six
= Que règne notre roi Dâouit, fils de notre roi Iyâsou

@B 1708 yakatit | revolt | Wahni
Fifty princes break out of the royal prison on Mount Wahni
“‘In other days Yostos made us suffer want; there are some among us whose eyes he tore out after seizing the throne,
    our inheritance. If his son reigns after him, he will not spare us and will put us to death’ … Fifty prisoners
    escaped.”
= Autrefois Yostos nous a fait souffrir du dënûment
= Cinquante prisonniers s'évadèrent

@B 1708 yakatit 13 | death | Gondar
The dying usurper Yostos is asked why he reigned
“‘Why have you reigned? Who are you?’ Yostos, gravely ill and lying in his dwelling … answered: ‘Yes, I have reigned
    without having rights to the throne, for I am only the son of the dejazmach Delba-Iyasus: only grant me time.’ He
    died on Wednesday, 13 yakatit. The causes of his death are obscure; the Lord knows whether they cut off his foot,
    whether they strangled him, or whether he succumbed to his illness.”
= Pourquoi as-tu régné? Qui es-tu
= accordez-moi seulement du temps

@B 1708 magabit 10 | politics | Wahni
Prince Bakaffa, a runaway, is caught and put back on Mount Wahni
“King Dawit, having learned that Bakaffa was in the land of Wasatan … sent [men] who seized the Abeto Bakaffa, brought
    him back to Wahni and made him go up there.”
= s'emparèrent d'Abéto Bakâfâ, l'amenèrent à Ouahni et l'y firent monter
~ Five years later he was emperor.

@B W2 | epidemic | ~Gondar
Smallpox kills many children in Ethiopia
“That same year there was an epidemic of smallpox; many children succumbed, as did the Wezaro Walata-Rufa'el”
= il y eut une épidémie de petite vérole

@B 1713 hedar 7 | religion | ~Gondar
A new head of the Church, Abuna Krestodolu, comes to Ethiopia from Egypt
“The fifth year of his reign, the time of the gospel of Matthew, on 7 hedar, came the abuna Krestodolu
    (Christodulos).”
= arriva l'Abouna Krëstodolou
~ The abuna was always an Egyptian monk, sent by the patriarch of Alexandria.

@B 1713 miyazya 3 | violence | Gondar
Oromo guards kill more than a hundred monks at Gondar for singing that their side had won
“The people of Dabra-Libanos, having heard it, cried: ‘Let us praise the Lord.’ The sound of their songs rang out like
    the noise of an army … Then the Jawi [Oromo] came. They forced their way in and killed the monks of Magwina, of
    Azazo and of all the hermitages. … Those who perished on that day at the hands of the Jawi were to the number of
    100 and more.”
= Le son de leurs chants retentit comme le bruit d'une armée
= Ils y pénétrèrent de force et tuèrent les moines de Maguinâ
~ The quarrel was over how Christ was anointed. The next day the emperor forced the abuna to declare for the other
    side.

@B 1713 miyazya 10 | violence | Gondar
General Lata leaps the palace walls to escape arrest, and is caught and blinded
“He escaped captivity only by climbing over the walls, after wounding a servant of the Ras Giyorgis. Lightly hit
    himself in the shoulder, he took refuge in all haste in his house; he was brought before the court and judged, and
    his eyes were torn out”
= Celui-ci n'évita la captivité qu'en franchissant les murailles
= on le fit comparaître en justice, il fut jugé

@B 1713 genbot 12 | violence | Gondar
Three men are executed for poisoning Emperor Dawit III, who dies the same day
“On 12 genbot they condemned to death the Badjerond Kucho, Kidane Qamis the cupbearer, and a Muslim who was keeper of
    the medicines: the dogs devoured them on the square, for they had been convicted of having given the king poison …
    That day, a Sunday, Dawit expired at the sixth hour.”
= les chiens les dévorèrent sur la place
= avoir donné au roi du poison pour qu'il tombât malade et mourût

@B 1713 genbot 13 | politics | Gondar
The palace guards shout for Bakaffa, a prisoner on Mount Wahni, and Gondar joins in
“The guards who filled the porch of the palace separated from them and made this proclamation: ‘Let our king Bakaffa
    reign, the son of our king Iyasu.’ There was great joy among the troops of Gondar. All the officials went out with
    the people towards the royal dwelling, forsaking the Ras Giyorgis”
= Que règne notre roi Bakâfâ, fils de notre roi Iyâsou
= abandonnant le Ras Giyorgis

@B =1721 | religion | ~Magwina
The monks of Magwina turn away the fallen minister who had let their brothers be killed
“The monks of the convent received him in a tent and refused to welcome him because of his treacherous conduct, for
    they said: ‘He is an enemy of our blood, who killed the monks our brothers, who stripped our father
    Za-Walda-Maryam of his clothes … because of the faith.’”
% soon after Bakaffa came to the throne in May 1721
= Les moines du couvent le reçurent dans une tente
= C'est un ennemi de notre sang, qui a tué les religieux nos frères

@B 1714 hedar 13 | founding | ~Gondar
Emperor Bakaffa turns his exiled sister's house into a church of Saint Raphael
“On 13 hedar he consecrated the sanctuary of Saint Rufa'el in the dwelling of the Wezaro Walata-Rufa'el. He chose
    learned men among the priests, and set at their head Abba Demetros.”
= il fit la consécration du sanctuaire de saint Roufâèl

@B 1714 magabit 21 | violence | ~Aringo
Emperor Bakaffa has a foot cut off his young rival, Prince Na'od, who dies of it
“On 21 magabit the prince had the foot cut off the Abeto Na'od, son of Prince Takla-Haymanot. They made him undergo
    this operation and he died of it.”
= fit couper le pied à Abéto Nâ'od
~ In 1708 Na'od, then four years old, had been carried along with the crown when his father was murdered. A maimed man
    could not reign.

@B 1715 ter | revolt | ~Damot
Emperor Bakaffa puts down a revolt of the Jawi Oromo and pardons them
“he went to Aringo and from there to Damot, where the Jawi had revolted against him. … They attacked them and took
    from them countless booty. The enemies made their submission, the king pardoned them and returned to Yebaba.”
= où les Djâouis s'étaient révoltés contre lui
= Les ennemis firent leur soumission, le roi leur pardonna

@B 1715 sane | violence | ~Gondar
Emperor Bakaffa has his plotting palace guards killed
“There he killed the guards who had plotted against the prince. On 7 sane the troops called Kanisot perished at Anso,
    by means of the Elmanas and the Densas; for these guards were extremely perverse and troubled the world by their
    insolence.”
= il tua les gardes qui avaient conspiré contre le prince
= ces gardes étaient extrêmement pervers et troublaient le monde par leur insolence

@B 1716 teqemt 12 | death | Gondar
Emperor Bakaffa's new queen falls ill on her wedding night and never recovers
“She went to the royal palace and passed the evening there without taking food or drinking wine at the dinner; she did
    not enjoy her happiness, for that same night she fell gravely ill, died on 30 teqemt and was buried at
    Dabra-Berhan.”
= elle ne jouit pas de son bonheur, car cette même nuit, elle tomba gravement malade

@B 1716 sane | revolt | Gondar
A pretender named Hezqyas is caught, and "blood runs like water" in the square of Gondar
“‘Whose son are you, and with whom have you taken counsel?’ He answered: ‘I am the son of Prince Ya'qob; my name is
    Hezqyas and I have come to reign over my inheritance.’ In the hands of this rebel there was a letter in which were
    written the names of the people who held for him. … On 21 sane they cut off his hand and he died. … The blood ran
    like water on the public square.”
= De qui es-tu fils? et avec qui as-tu tenu conseil
= Le sang coula comme de l'eau sur la place publique

@B 1717 teqemt 4 | battle | ~Begemder
The rebel Ras Amha Iyasus is killed at bay in a cave
“they surrounded Amha-Iyasus while he was hiding in a cave … On 4 teqemt, Amha-Iyasus fell with a great number of his
    partisans. He had killed many men before perishing in the cave. The next day the king went on horseback with some
    courtiers to visit the grotto.”
= Il avait tué beaucoup d'hommes avant de périr dans la caverne
= le roi se rendit à cheval avec quelques courtisans pour visiter la grotte

@B 1717 teqemt 22 | battle | Lasta
The men of Lasta beat Emperor Bakaffa's army, and its general flees dressed in a sheepskin
“As for the standard-bearer Yohannes, he was cut to pieces by the troops of Lasta, who took him for Mamoyo. That man
    fled, changed his mount and put on a sheepskin. The king, having learned it, was grieved … The magistrates said to
    him: ‘Do not go there, O king, for the road is not safe. The former princes, your ancestors … could not get in
    there.’”
= Celui-ci s'enfuit, changea de monture et se revêtit d'une peau de mouton
= N'y va pas, ô roi, car le chemin est peu sûr

@B 1718 teqemt 28 | war | Lasta
Emperor Bakaffa invades Lasta and wins back royal annals and drums lost a century before
“Gubala sent back the treasure, many oxen, the annals and the kettledrums that had been taken earlier from the hands
    of Adabo-Za-Maryam under the reign of Prince Susenyos”
= les annales (አብነት) et les timbales qui avaient été enlevées auparavant

@B 1718 yakatit | other | ~Tcherqin
Emperor Bakaffa kills a rhinoceros on a hunt
“The prince went to Tcherqin to hunt, killed a rhinoceros and came back to his capital.”
= tua un rhinocéros et revint dans sa capitale

@B 1718 magabit 19 | politics | Gondar
Gubala, the unbeaten lord of Lasta, comes to Gondar and is pardoned with rich gifts
“he had Gubala come, who begged his mercy with his two sons; he gave him an estate, made him fine presents, and his
    sons too, and sent him in safety to his country, Emakina.”
= il fit venir Goubâlâ qui implora sa miséricorde avec ses deux fils

@B 1718 genbot 14 | disaster | ~Gondar
Fire destroys the old church of Saint Michael
“On 14 genbot a fire consumed the church of Saint Mika'el, which had existed for a long time.”
= un incendie consuma l'église de Saint-Mikâèl

@B 1720 maskaram 6 | other | Gondar
The sun goes dark at Gondar in mid-morning, and the stars come out
“On the 6th, at the third hour … the sun was darkened and the stars were visible. All the people were troubled and
    prayed, then the light appeared as before.”
= le soleil s'obscurcit et les étoiles furent visibles
= Tout le peuple fut troublé et pria
~ An eclipse did pass over Ethiopia on that very day; by our reckoning it hid 95 parts in 100 of the sun's breadth at
    Gondar.

@B 1720 teqemt 7 | politics | Gondar
Emperor Bakaffa, thought dead, rides out of his palace to surprise his plotting ministers
“The king having stayed a long time in his palace without being seen by anyone, the great were uneasy and said: ‘The
    prince is ill, he is dead.’ … On 7 teqemt, Bakaffa went out on horseback, to go to Dabra-Berhan, followed from
    afar by all the officials … he granted them their pardon and added: ‘Go each to your house, since you have seen
    me.’”
= Le prince est malade, il est mort
= Allez chacun dans votre maison, puisque vous m'avez vu
~ Bruce was told that the emperor had shut himself up on purpose, to learn who was loyal.

@B 1720 teqemt 11 | violence | Gondar
The minister Kucho, who had armed his men while the emperor was thought dead, is executed with his friends
“Kucho answered: ‘I made ready for war because they said to me: “The Ras Tasfa-Iyasus and the Beht-Wadad Sekut will
    put you in chains.”’ … On 11 teqemt, a Monday, they brought Kucho onto the square with his two partisans … Their
    bodies were left on the square … They were devoured by the wild beasts and had no burial.”
= J'ai préparé la guerre parce qu'on me disait
= Ils furent dévorés par les bêtes sauvages et ne reçurent pas la sépulture

@B 1721 magabit | politics | Gondar
At a rebel's trial, Emperor Bakaffa first has to settle who speaks before whom among his judges
“‘From the reign of Prince Fasil down to that of Adyam-Sagad, the Azaj judged above the secretaries. By order of
    Prince Adyam-Sagad, the secretaries have judged above the Azaj.’ The king, having heard this decision, pronounced:
    ‘Let it be as before …’ The rebel Elfyos was hanged on the square.”
= les Azâj ont jugé au-dessus des secrétaires
= Le rebelle Ëlfyos fut pendu sur la place
~ Elfyos was the lord of Lasta whose country the Jawi had burned in 1725. Adyam Sagad is Iyasu I.

@B 1722 teqemt 14 | violence | Gondar
A man said to be a son of Iyasu I loses his right hand, and lives
“‘What do you think of the matter of Takle, son of Kesosawit? For formerly he was at odds with the bacha Retu, who
    swore that this Takle was the son of Adyam-Sagad. As for me, I imprisoned him at Tcherqin.’ They judged, each
    according to his rank, and his right hand was cut off by order of the king … He did not die of it.”
= Que pensez-vous de l'affaire de Taklé
= on lui coupa la main droite par ordre du roi

@J =1730 | politics | Gondar
A boy is crowned emperor at Gondar, and his mother is crowned beside him
“when this last had anointed him with oil, Mammo placed the crown upon his head; upon which the whole assembly, his
    mother only excepted, fell down and paid him homage … On a separate throne, on his right hand, sat the queen
    mother. She, too, was crowned, though not anointed”
% at the start of the reign of Iyasu II
~ They were Iyasu II, about seven years old, and Mentewab, who ruled for him and stayed at the centre of power for
    decades.

@J 1734-12-08 | revolt | Gondar
Rebels beat a drum before the palace of Gondar and proclaim a new emperor, Hezekias
“On the 8th of December 1734, being joined by their followers from without, they all rendezvoused upon the river
    Kahha, below the town. … they resolved to proclaim one of the princes upon the mountain Wechne, named Hezekias,
    king. For this purpose, furnished with a kettle-drum, they marched in three divisions, by three different ways, to
    the palace”
~ Mount Wechne, or Wahni, was the prison of the emperor's male relations. Some modern lists put this revolt in 1736.

@J 1734-12-25 | war | Gondar
Gondar burns night after night as rebels besiege the boy emperor's palace
“Gondar looked like a town that had been taken by an enemy, and battles were every day fought in the streets, with no
    decisive advantage to either party. Some part of the town was on fire every night; nobody knew for what reason,
    nor what was the quarter that was next to be burnt.”
~ On 25 December the rebels burned the emperor's new house in the town, and the night after two halls of the palace
    and the church of Saint Raphael.

@J 1735-01-20 | battle | ~Wagara
General Waragna makes his Oromo horsemen fight on foot, and saves the throne
“Waragna ordered all his [Oromo], the men of Maitsha, Elmana, and Densa, to leave their horses, and charge the enemy
    on foot. This confident step, unknown and unpractised by [Oromo] before, had the desired effect.”
~ The battle was at Fenter. The pretender Hezekias was hurt in the leg, knocked off his horse with a stone and taken;
    the boy emperor and his mother sent him back to his mountain unharmed.

@J =1735 | politics | Gondar
A man says he is the dead Emperor Bakaffa come back; he loses a leg and dies
“He said he was the old king Bacuffa; that he had given it out that he was dead, for political reasons, and was come
    again to claim his crown and kingdom. Never was resurrection so little wished for as this”
% not long after the revolt of Hezekias
~ Bakaffa had shut himself up once before, and let his court think him dead.

@J 1738-08-15 | other | Gondar
A great eclipse of the sun sets prophets foretelling the emperor's death
“there happened a total eclipse of the sun, which very much affected the minds of the weaker sort of people. The
    dreamers and prophets were everywhere let loose, full of the lying spirit which possessed them, to foretel that
    the death of the king, and the downfal of his government were at hand”
~ Bruce gives the year 1736, but by our reckoning the only great eclipse seen from Gondar in those years came on 15
    August 1738; it hid 87 parts in 100 of the sun's breadth there.

@J =1743 | culture | Gondar
Goldsmiths who fled from Smyrna line a room of the palace with ivory and Venetian mirrors
“The skirting, which in our country is generally of wood, was finished with ivory four feet from the ground. Over this
    were three rows of mirrors from Venice, all joined together, and fixed in frames of copper, or cornices gilt with
    gold.”
%~ in the years of peace before the war of 1744 with Sennar
~ The ceiling, a mosaic of painted cane, was the work of the Beta Israel, the Jews of Ethiopia. Bruce saw the last of
    the mirrors broken in 1771.

@J =1743 | culture | Gondar
A satire on a roll of parchment mocks "The Expeditions of Iyasu the Little"
“These expeditions, though enumerated in a large sheet of parchment, were confined to a very few miles; from Gondar to
    Kahha, from Kahha to Koscam, from Koscam to Azazo, from Azazo to Gondar”
%~ before the war of 1744 with Sennar
~ Bruce says that the mockery stung Iyasu II into marching on Sennar, where he lost an army. Kahha, Koscam and Azazo
    were his country houses.

@J =1744 | economy | Gondar
Gondar ransoms its captured crown of thorns and speaking crucifix for 8,000 ounces of gold
“Ras Welled de l'Oul's army, consisting of 18,000 of their fellow-citizens, was lying dead upon the Dender. It was no
    matter; they had got the speaking crucifix, but had paid 8000 ounces of gold for it.”
% after the defeat in Sennar
~ The Dender is the river Dindar in Sudan. The crown of thorns was a painting of Christ, carried with the army.

@J =1745 | religion | Massawa
Monks smuggle the new head of the Ethiopian Church out of Massawa by night
“Janni concerted the affair with the monks of the monastery of Bizan; two of whom conducted the Abuna by night out of
    the island of Masuah, and landed him safely in their monastery in the wilderness, with the myron, or consecrated
    oil, in one hand, and his missal, or liturgy, in the other.”
% in the spring
~ The governor of Massawa was holding the abuna, an Egyptian monk, for a ransom that Iyasu II would not pay. Bruce's
    dates for these years may be a year or two out.

@J =1745 | revolt | ~Adwa
Mikael Sehul, the rebel lord of Tigray, gives himself up with a stone on his head
“He then descended the mountain, carrying, as is the custom of the country for vanquished rebels, a stone upon his
    head, as confessing himself guilty of a capital crime.”
% on the eve of 27 December
~ Iyasu II wanted him killed; his generals begged for his life. In 1769 he had Iyasu's son killed and made and unmade
    emperors. Bruce's dates for these years may be a year or two out.

@J =1746 | disaster | ~Gondar
Locusts eat Ethiopia bare
“a plague of locusts fell upon the country, and consumed every green thing, so that a famine seemed inevitable,
    because, contrary to their custom, they had attached themselves chiefly to the grain.”
% at the end of the year in which Mikael Sehul was beaten
~ Bruce's dates for these years may be a year or two out.

@J =1764 | politics | Gondar
The deposed king of Sennar, who once beat Ethiopia, kisses the ground before its emperor
“where, in a manner unbecoming a sovereign, and which the successor of Joas would not have permitted, he kissed the
    ground, and declared himself a vassal of Abyssinia. The king assigned him a large revenue, and put him in
    possession of the government of Ras el Feel, upon the frontier of Sennaar”
~ He was Badi IV, overthrown after a reign of more than thirty years; others put his fall in 1762. Lured back to
    Sudan, he was murdered.

@J =1768 | battle | ~Begemder
Maryam Barya, governor of Begemder, destroys the Oromo of the emperor's uncle at the well of Fernay
“The moment the king's troops turned their backs, the trumpets from Mariam Barea's army forbade the pursuit; while the
    rest of the Begemder horse, who knew the intention of their general, surrounded the Edjow, and cut them to pieces,
    though valiantly fighting to the last man.”
%~ in the last years of Iyoas I
~ Bruce gives no year; the entry is put in 1768, before Mikael Sehul came to Gondar. Hearing that the emperor's uncle
    was dead, Maryam Barya cried that Mikael and all the army of Tigray would march against him.

@J =1768 | politics | Gondar
Ras Mikael Sehul marches on Gondar with 26,000 men and cuts off its water
“He took post at every entrance into the town, and every place commanding those entrances, as if he intended to
    besiege it. … All Gondar passed an anxious night, fearing a general massacre in the morning”
%~ in the last years of Iyoas I
~ Emperor Iyoas I had called him in as ras, the head of the government. Bruce gives no year; the entry is put in 1768.

@J =1768 | politics | Gondar
Ras Mikael leaves bread, water and gold in Gondar's market for days, and nobody dares touch them
“Ras Michael, at his rising from council, ordered a loaf of bread, a brulhe of water, and an ounce of gold, all
    articles portable enough, to be exposed in the market-place, upon the head of a drum, without any apparent
    watching.”
%~ in the last years of Iyoas I
~ Water was short, and there was famine in the town. Mikael had hanged more than sixty of his own plundering soldiers
    on the day he came. Bruce gives no year; the entry is put in 1768.

@J =1769 | violence | ~Lasta
The emperor's jester kills the old Zagwe prince of Lasta, whose line had kept the peace for five hundred years
“fell unawares upon the innocent old man, whose attendants, secure, as they thought, under public faith, and accoutred
    for parade and not for defence, became an easy sacrifice, the prince being the first killed by Allo Fasil's own
    hand.”
% on the march to the battle of Nefas Musa
~ The Zagwe had ruled Ethiopia until 1270. Mikael Sehul had the murderer's head cut off and given to the prince's son.
    Bruce gives no year; the campaign ended in the spring of 1769.

@J =1769 | battle | ~Nefas Mewcha
Maryam Barya is beaten at Nefas Mewcha, crying for one man to stay and see him die
“Mariam Barea himself was wounded in endeavouring to stop them, and hurried away, in spite of his inclination, crying
    out in great agony, ‘Is there not one in my army, that will stay and see me die like the son of Kasmati Ayo?’”
% before the battle of Azazo in April 1769
~ The Oromo with whom he took refuge handed him over, and the emperor let an uncle cut his throat. Bruce gives no
    year; the campaign ended in the spring of 1769.

@J =1769 | politics | ~Nefas Mewcha
Maryam Barya's widow, Princess Esther, marries old Mikael Sehul before his army, to be revenged
“sent for a priest, and ordered separate tents to be pitched for Ozoro Esther, and her household. All this was
    performed quickly; then meeting her with the priest, he was married to her at the door of his own tent, in the
    midst of the acclamations of his whole army.”
% within days of the battle of Nefas Mewcha
~ She was a daughter of Empress Mentewab, and a friend of Bruce, who had the story at Gondar.

@J 1769-04-22 | battle | Azazo
Ras Mikael's muskets beat Fasil of Damot at Azazo
“The [Oromo], who had come from the other side of the Nile, were very much terrified at Michael's fire-arms, which
    contained what they called the zibib, or grape, meaning thereby the ball.”
~ Horsemen of the emperor's own guard were taken among Fasil's men: Iyoas I had been fighting against his own
    minister. Within weeks he was murdered.

@J =1769 | politics | Gondar
Emperor Yohannes II, old and one-handed, weeps, hides and will not go to war
“he wept, hid himself, turned monk, demanded to be sent again to Wechne; but absolutely refused marching with the
    army.”
% between May and November
= he wept, hid himself, turned monk, demanded to be sent
= again to Wechne; but absolutely refused marching with the army
~ To those who said that a maimed man could not reign, Ras Mikael answered: “What is it that a king has to do with his
    hands?” Bruce says that Mikael had him poisoned at breakfast after less than six months.

@C =1541 | politics | Debarwa
Queen Sabla Wangel rides into the Portuguese camp under a canopy of silk
“she was all covered to the ground with silk, with a large flowing cloak … and some men bore a silk canopy … that
    covered her and the mule to the ground, with an opening in front for her to see through.”
% in the rainy season of 1541
~ She was the widow of Emperor Lebna Dengel and mother of the young Galawdewos. She had come down from Debre Damo, a
    mountain that is climbed by rope, with about thirty women and fifty men.

@C =1541 | violence | Debarwa
Cristóvão da Gama has two of Ahmad Gragn's spies torn apart by carts
“we took two spies of the King of Zeila, who were among us, clothed like Abyssinians; from them we learned where the
    enemy was … When D. Christovão had learned this from them, he ordered them to be pulled to pieces by the carts: at
    which sentence the Abyssinians were terrified”
% in the rainy season of 1541
~ “The King of Zeila” is Ahmad Gragn.

@C 1541-12-15 | war | Debarwa
Four hundred Portuguese march from Debarwa to save the Ethiopian empire
“On December 15th, 1541, when the winter had ended, and all preparations were completed, we began to march with the
    Queen and her women and attendants, and two hundred Abyssinians, who helped us to convey the baggage and
    transport.”
~ “Winter” is the rainy season. Where the oxen could not drag the carts with the guns, the men carried them “on our
    shoulders”.

@C 1541-12-25 | religion | Akkele Guzay
Queen Sabla Wangel slips out of her tent to watch the Portuguese at midnight Mass
“she was so delighted to see them and our Mass that, to get a better view, she and one of her ladies, both muffled,
    left the tent so secretly that her own servants did not miss her”
~ The army kept Christmas on a mountain eight days' march from Debarwa. There were bagpipes, kettledrums, flutes and
    trumpets.

@C =1542 | politics | Jarte
Ahmad Gragn sends the Portuguese a monk's cowl, and gets tweezers and a mirror back
“he sent him a friar's cowl and a rosary of beads, making us all out friars … tweezers for the eyebrows, and a very
    large looking-glass — making him out a woman.”
% in the first days of April 1542
= With this he sent him a friar's cowl and a rosary of beads, making us all out friars
= and a very large looking-glass — making him out a woman. The slave carried this message, but it did not please the
    Moor
~ When he had won, in August, Ahmad Gragn had da Gama's eyebrows and lashes pulled out with those tweezers.

@C 1542-04-04 | battle | Jarte
After the battle Queen Sabla Wangel binds up the wounded with her own head-cloths
“she and her women went about binding up the wounded with their own head-gear, and weeping with pleasure at the great
    mercy our Lord God had done them that day, for truly she had found herself in great fear and tribulation.”
~ It was the first of two battles in twelve days. Eleven Portuguese were dead and over fifty wounded.

@C 1542-04-16 | battle | Jarte
Burning powder scares the horses, and Ahmad Gragn loses the second battle of Jarte
“By the will of our Lord, at this time, a little powder accidentally caught fire in the part where we were weakest. …
    the horses were so frightened that they bolted over the plain with their riders.”
~ Ahmad Gragn, wounded in the first battle, was carried to this one on a bed. The fire killed two Portuguese and
    burned eight.

@C =1542 | battle | Wofla
The Portuguese are beaten at Wofla, and a wounded man blows himself up with the victors
“He raised himself and crept on all fours, with a lighted match that lay handy, and went to where the powder was, and
    fired it. The house blew up, none escaping”
% at the end of August 1542
~ More than forty wounded lay in the queen's house, where the powder was kept, and the Turks had begun to kill them.
    Castanhoso puts the battle on 28 August, the Ethiopian chronicle on the 31st; his translator thinks it was the
    29th.

@C =1542 | politics | Semien
Emperor Galawdewos comes to the last 120 Portuguese on the Mountain of the Jews
“Ten days later, the Preste arrived, bringing very few people; so few that, had not D. Christovão captured the hill,
    it would have been impossible for us to have joined him, or for the kingdom to have been restored.”
% in the autumn of 1542
~ “The Preste” is Prester John, as the Portuguese called the emperor. The mountain, in the Semien, was a stronghold of
    the Beta Israel, the Ethiopian Jews. The Portuguese made gunpowder there, since it had saltpetre and sulphur.

@C 1543-02-06 | war | Semien
With their wounds still open, 120 Portuguese set out to avenge Cristóvão da Gama
“we began our march on Shrove Tuesday, February 6th, 1543, with eight thousand footmen with bows and bucklers, and
    five hundred horse, all very fine and well-found men, and one hundred and twenty Portuguese, some maimed, with
    wounds still open”

@C =1543 | violence | Wayna Daga
Hidden Turks shoot the emperor's best captain under a flag of truce
“two horsemen, with a white flag, rode to the edge of the small stream, and called for the Captain of the camp by
    name. … while the Moors were feigning some tale, the Turks all fired their matchlocks at him; when they saw him
    fall over his saddlebow, they turned and went off at full gallop.”
% in February 1543
~ His name was Azmach Keflo. His men were so shaken that the emperor had to fight before his army melted away.

@C 1543-02-21 | violence | Wayna Daga
Ahmad Gragn's head is stuck on a spear and shown all over Ethiopia
“He ordered that the head of the late King of Zeila should be set on a spear, and carried round and shown in all his
    country, in order that the people might know that he was indeed dead who had wrought them such evils. It was first
    taken to the Queen”
~ Ahmad Gragn was shot that day in the battle of Wayna Daga, and his army fled.

@C =1543 | religion | Wofla
A tree that fell the day da Gama died is said to stand up again when Ahmad Gragn falls
“that very day the tree raised itself, planted its roots in the earth whence they had been drawn, and at the same
    moment threw out green leaves.”
% of the day of the victory, 21 February 1543
~ A legend, told of a monastery that is not named. It is put here where da Gama fought his last battle. A healing
    spring was said to rise where his blood was spilt.

@C =1543 | violence | Dambya
Portuguese stab a turncoat lord in his tent, though the emperor has promised him safety
“they understood by this that he would not be very annoyed if they did kill him; consequently, two or three men went
    to his tent and poignarded him. His death did not annoy the Preste.”
% in the weeks after the victory of February 1543
~ The Ethiopian chronicle names him: Yoram, who had hunted Emperor Lebna Dengel across the Takkaze in 1539.

@C 1543-03-25 | religion | Dambya
Ethiopia keeps its first Easter in peace, with more wax candles than all Portugal has
“On the day of the resurrection there was a very solemn procession, with many wax candles, and very large ones, so
    many, that truly I say there are more wax candles collected there than there could be in all Portugal. None should
    be astonished at this, for there is an immense quantity of honey.”
~ The emperor and his army kept the feast by Lake Tana, a month after the end of the war with Ahmad Gragn.

@C =1543 | discovery | Dambya
A Portuguese soldier describes the hippopotamuses of Lake Tana
“they are as large as big horses, and of the fashion and colour of elephants; their heads are exceedingly broad, with
    very wide mouths … truly a man of ordinary stature, standing on the lower jaw, would not touch the upper with his
    head”
% in the spring of 1543

@C =1543 | religion | Dambya
Six hundred monks mourn Cristóvão da Gama, and six thousand poor are fed and clothed
“the Preste celebrated a great funeral, for there came for the solemnity more than six hundred friars, and several
    tents were pitched on the plain. … there collected over six thousand persons, and for all he ordered food and
    raiment.”
% at the end of August 1543, a year after his death

@C 1543-09-13 | religion | Dambya
On the eve of the feast of the Cross fires burn all night round the emperor's house
“All the chief lords visit him on this night, with a parade of their estate and worth. Each by himself parades around
    the Preste's house, they on horseback and their followers on foot, with many lighted torches”
~ After the lords came the people, two hundred at a time, and then the women, singing, with candles in their hands.
    The feast, Meskel, is still kept with great fires.

@C =1543 | culture | Lalibela
The emperor's Portuguese soldiers marvel at Lalibela, twelve churches cut from the rock
“Each church was formed from one stone, excavated on the inside with a pick; like ours are, with two lofty naves and
    pillars, and vaulted, all from a single rock, with no other piece of any kind”
% in October 1543
~ They were told that the king who made them found three cubits cut every morning for each one his men had cut by day,
    and that when two of Ahmad Gragn's horsemen tried to ride in, their horses burst at the door.

@C 1544-02-16 | other | Massawa
Fifty Portuguese find one small boat at Massawa, and turn back into Ethiopia for good
“They took leave of each other with many good wishes; … and, it concluded, they turned with sobs, and, mounting their
    horses and mules, rode inland towards where the Preste was”
= They and those in the foist took leave of each other with many good wishes
= it concluded, they turned with sobs, and, mounting their horses and mules, rode inland towards where the Preste was
~ Castanhoso, whose wounded arm would not heal, sailed with the emperor's letter to the king of Portugal, and wrote
    the story down.

@A 1487-05-07 | politics | Santarém
King João II secretly sends two men to find Prester John and the land of cinnamon
“that he and another companion, who was named Afonso de Payva, should both go to discover and learn about Prester
    John, and where cinnamon is to be found, and the other spices which from those parts went to Venice through the
    countries of the Moors”
~ The other was Pêro da Covilhã, who told the story to Álvares in Ethiopia thirty-three years later. They had a map,
    four hundred ducats and, for a disguise, a load of honey.

@A =1490 | discovery | Cairo
In Cairo two Jews find the king's lost spy, who sends word that ships can reach India
“he had been in the cities of Cananor, Calicut, and Goa, all on the coast, and to this they could navigate by their
    coast and the seas of Guinea, coming to make the coast of Sofala”
%~ about 1490
~ Pêro da Covilhã had come back from India, and heard that his companion was dead. The shoemaker Josef of Lamego took
    his report to Portugal; whether it arrived is not known. Covilhã went on to Hormuz, Mecca, Medina and Sinai, and
    then to Ethiopia, which he was never allowed to leave.

@A =1517 | battle | Fatagar
A monk with half a tongue kills Mahfuz of Adal in single combat and cuts off his head
“Mahfuz came out to speak to the Christians, asking if there was among them any knight who was willing to fight with
    him to the death. A friar of the name of Gabri-Andreas came forth for this purpose, and he killed Mahfuz, and cut
    off his head.”
% in July 1517, if it was on the day the Portuguese burned Zeila, as he was told
~ Emperor Na'od had had the end of the monk's tongue cut off “because he talked a great deal”. Mahfuz had told his
    king to flee when he saw the red tents: the emperor himself was there. Other books put the battle in 1516.

@A 1520-04-12 | religion | Massawa
Monks come down to the Portuguese ships at Massawa: their books foretold them, they say
“they had prophecies written in their books, which said that Christians were to come to this port, and that they would
    open a well in it, and that when this well was opened there would be no more Moors there.”
~ They came from Debre Bizen, a monastery on a mountain in sight of the sea.

@A 1520-04-13 | religion | Massawa
The Portuguese say Mass in the chief mosque of Massawa and name it after Saint Mary
“he ordered mass to be said in the principal mosque, in honour of the five wounds, as it was Friday. At the end of the
    mass the Captain General said that the mosque should be named St. Mary of the Conception”
~ The Muslims of the island had fled to the mainland before the fleet came in.

@A 1520-04-30 | politics | Arkiko
The first Portuguese embassy to Ethiopia sets out, with a map of the world and an organ
“first, a gold sword with a rich hilt, four pieces of tapestry, some rich cuirasses, a helmet and two swivel guns,
    four chambers, some balls, two barrels of powder, a map of the world, some organs.”
~ Rodrigo de Lima led it; Francisco Álvares, its priest, wrote this account. A better present had been lost on the
    way. They stayed six years.

@A 1520-05-23 | death | Debre Bizen
Matthew, Ethiopia's ambassador to Portugal, dies on the way home, after ten years abroad
“at the end of the three days he died, on the 23rd of May 1520; and he made his will in the Portuguese language … and
    also in the Abyssinian language by a friar of the said monastery.”
~ Queen Eleni had sent him out, and he had gone by India to Lisbon. The monks of Debre Bizen buried him.

@A =1520 | disaster | Doba
Under a clear sky a wall of water as high as a lance sweeps away the embassy's baggage
“we saw water coming, of the height of a lance (without any doubt), and quite straight and square … This river brought
    down stones as big as barrels of twelve almudes, and from the noise made by these stones it seemed that the earth
    was being overwhelmed, and that the heavens were falling.”
% at the end of August 1520
~ There had been only thunder, far off in the mountains. A man of the country climbed a willow and saved their silver
    chalice.

@A =1520 | discovery | Lalibela
Francisco Álvares sees Lalibela's rock churches, and swears by God that it is all true
“It wearied me to write more of these works, because it seems to me that they will not believe me if I write more, and
    because as to what I have already written they may accuse me of untruth, therefore I swear by God, in whose power
    I am, that all that is written is the truth”
% in September 1520
~ His is the first description of the churches by a European.

@A =1520 | violence | Amba Geshen
Villagers stone the Portuguese at night, below the mountain where the princes are kept
“if any of you were to pass inside this door, there would be nothing for it but to cut off his feet and his hands, and
    put out his eyes, and leave him lying there … we are the guardians of this door.”
% in September 1520
~ So said a guard who hid Álvares from the stones in his garden, and showed him the way up in the morning. All the
    emperor's male relations had to live on the mountain, so that none could rise against him.

@A 1520-10-20 | politics | Shewa
Twenty thousand people and four chained lions receive the Portuguese in the emperor's camp
“there were four captive lions where we had to pass, and in fact passed. These lions were bound with great chains.”
= they would exceed twenty thousand persons
= there were four captive lions where we had to pass, and in fact passed. These lions were bound with great chains
~ That day they saw only his tents. They had to wait a month to see the emperor.

@A 1520-11-20 | politics | Shewa
Emperor Lebna Dengel lets the Portuguese see his face, a blue veil lifted now and then
“there we saw Prester John sitting on a platform of six steps very richly adorned. He had on his head a high crown of
    gold and silver … and a silver cross in his hand; there was a piece of blue tafetan before his face which covered
    his mouth and beard, and from time to time they lowered it and the whole of his face appeared, and again they
    raised it.”
~ He was about twenty-three. Álvares writes that it was a Tuesday, and that the next day was the 20th; the Tuesday was
    the 20th.

@A 1520-12-03 | culture | Shewa
At wrestling the emperor's page breaks a Portuguese leg on Sunday and an arm on Monday
“Ayras Diz entered first to wrestle with the man who broke the painter's leg, and he broke his arm, so he at once
    returned to our tent with his broken arm. Estevan Palharte did not wrestle, because he found himself alone and was
    afraid.”
~ The emperor sent the painter, Lázaro de Andrade, a robe of rich brocade for his broken leg.

@A 1520-12-29 | culture | Amhara
The emperor shows the Portuguese a church painted all over by a Venetian
“It is a large church, with all the walls painted with pictures of subjects and very good stories, well proportioned,
    made by a Venetian whom I mentioned before, named Nicolas Brancaliam, and his name is on these pictures, and the
    people here call him Marcoreos.”
~ Niccolò Brancaleon had come to Ethiopia about forty years earlier and was never allowed to go home. The church was
    Saint George's, where the emperor's grandfather was buried.

@A 1521-01-01 | religion | Makana Selasse
A sea of crosses: twenty thousand monks and priests receive the emperor at Makana Selasse
“The people could not be reckoned, the crosses were innumerable, clergy and friars exceeding twenty thousand divided
    into bands … There would be among this clergy fully a hundred mitres, that is high caps; and there were here
    sixty-four umbrellas”
~ The church of the Trinity was new, and no Mass had yet been said in it. Ahmad Gragn burned it ten years later.

@A 1521-01-06 | religion | Makana Selasse
On a night of sharp frost the Ethiopian court is baptised once more in a tank of water
“all this night till dawn a great number of priests never ceased chaunting over the said tank, saying that they were
    blessing the water, and about midnight, a little earlier or later, they began the baptism. They say, and I believe
    that such is the truth, that the first person baptized is the Prester”
~ The old priest who baptised them stood in the water to his shoulders, “quite dead of cold”. Álvares told the emperor
    that once in a life was enough. The feast, Timkat, is still the greatest of the Ethiopian year.

@A 1521-01-08 | religion | Makana Selasse
Abuna Marqos, the old Egyptian bishop, makes 2,357 men priests in one day
“he gave the communion to these priests, who were two thousand three hundred and fifty seven, all mass priests”
~ He was the only bishop in Ethiopia, and men came to him from every province. Each had to read two or three words and
    was stamped on the right arm.

@A 1521-01-15 | religion | Makana Selasse
With loud weeping the bones of Emperor Na'od are carried into the church his son finished
“All the people also were covered with black cloths, and wept and uttered loud cries … They said this so dolefully,
    that we, standing where we were, all wept.”
~ He had been dead for twelve years. Queen Eleni walked in the procession under a black parasol, and two men held up
    the old bishop.

@A =1523 | disaster | Debarwa
Locusts turn the sun yellow over Debarwa; a Portuguese priest reads them an excommunication
“they spread over a width of eight leagues … it called upon and invoked the birds of the air and the animals of the
    earth, and the stones and tempests to disperse and break and devour their bodies.”
%~ in about 1523, when he had been three years in the country
= for they spread over a width of eight leagues, according to what we learned later
= invoked the birds of the air and the animals of the earth, and the stones and tempests to disperse and break and
    devour their bodies
~ A storm of rain and hail then killed them, and they lay two ells deep along the river. Some neighbours called the
    Portuguese holy, and others called them sorcerers.

@A =1523 | politics | Shewa
Ethiopia's emperor shuts all shops for three days: the king of Portugal is dead
“In that hour proclamations were made that all the shops should be shut where bread and wine and other merchandise
    were sold, and also that all the offices should be closed; and this shutting up lasted three days”
% in April 1523
~ King Manuel had been dead for sixteen months. The Portuguese shaved their heads and put on black, as was the custom
    of the country. The camp's place is not known.

@A =1523 | politics | Shewa
For years the head of Mahfuz, who raided Ethiopia every Lent, is danced round the camp
“every Saturday and Sunday and days of observance, the common people and boys and girls made great festivity with it,
    and at this day it is about the Court, and it seems to me that it will be there for ever, so enamoured are they of
    it.”
%~ as he saw it in the years 1520 to 1526
~ Mahfuz of Adal came during the great fast, when people were too weak to fight. He did so for some twenty-five years,
    until a monk killed him in single combat about 1517.

@A =1524 | politics | Shewa
Three thousand horses and three thousand mules: Gojam's tribute takes ten days to go by
“three thousand mules, three thousand horses, and three thousand basutos — these are some cloths which the great
    people have upon their beds … They also said that they brought thirty thousand ouquias of gold”
% towards the end of 1524, eight or nine months after the death of Queen Eleni
~ Other books have her die in 1522. Most of the horses were poor nags, “not worth two drachms”, and few were good. The
    gold went by on three covered trays. Where the camp stood is not told.

@A =1524 | violence | Shewa
The emperor flogs his chief justice, who let a runaway husband of his sister turn monk
“Reckoning this time, I have seen the Chief Justice flogged three times, and after that, two days later, return to his
    office, because they do not hold it to be a dishonour; rather they say the king is fond of him, because he
    remembers him”
% in the second half of 1524
~ The man had gone back to his first wife, and then into a monastery. He and the old abbot who had taken him in were
    flogged too, and he was sent back to the emperor's sister.

@A =1524 | politics | Shewa
The queen of Muslim Hadiya rides to the emperor's camp to ask for help against a rebel
“She was dressed twice that day, once at the hour of prime, and the other time at hour of vespers: both dresses were
    of brocade and velvet and Moorish shirts from India.”
% towards the end of 1524
~ Her husband's brother was taking the kingdom. She came with fifty nobles on mules under a black canopy. Her sister
    had once been sent to marry the emperor, who refused her for her two long front teeth.

@A =1525 | war | Hadiya
Lebna Dengel marches to Muslim Hadiya to put its king back on the throne
“as soon as the Prester had entered the Kingdom of Adea all the people came in, obeying him as their sovereign … it
    was a very fruitful kingdom, very wooded, so much so that they could not travel without cutting trees and making
    roads.”
% early in 1525
= as soon as the Prester had entered the Kingdom of Adea all the people came in, obeying him as their sovereign
= it was a very fruitful kingdom, very wooded, so much so that they could not travel without cutting trees and making
    roads
~ Some Portuguese and Genoese went with him and told Álvares of it. The king's own people had run from him to the
    mountains.

@A =1524 | religion | Debre Libanos
A monk who was born a Muslim becomes abbot of Debre Libanos, the first of all monasteries
“when he was in his sect he heard a revelation, which said to him: You are not following the path; go to the Abima
    Marcos, who is head of the priests of Ethiopia, and he will teach you another path.”
%~ at some time between 1520 and 1526
~ Álvares calls him Jacob, and says that he learned Portuguese and wrote out the Creed in Latin. He is probably
    Enbaqom, a merchant from Yemen, whom Ethiopia honours as a scholar.

@A =1524 | politics | Shewa
The greatest lord of Ethiopia, his own chain in his hand, asks a foreign priest to pray for him
“Father, pray to God for me, for I shall die of this. … the restraint under which he was consisted of a very slender
    chain a fathom long, just like a chain for holding dogs, and a small thin ring at the wrist, and he carried the
    chain itself in his hand”
% at the end of 1524
~ He had just brought in the tribute of Gojam. The emperor had both of his chief ministers and the governor of Tigray
    arrested in one day. The governor was left on a cold mountain in Damot, where he starved. People said that all
    this came of the death of old Queen Eleni.

@A =1525 | violence | Suakin
Robbers fall on 336 monks and nuns walking to Jerusalem; only fifteen are left
“they took all the pilgrims, and killed the old men, and made captives of the young ones, and sold them; and of 348
    friars there did not escape more than fifteen. These did the pilgrimage”
%~ in one of the years from 1521 to 1525
~ They had set out from Debarwa soon after Epiphany, with three tent churches on camels, and were attacked past
    Suakin. After this no caravan of pilgrims went from Ethiopia. The number is given once as 336 and once as 348.

@A =1526 | violence | Shewa
A monk and two hundred guards are flogged for a letter from the captive princes
“They flogged this friar every two days, and they also flogged these men, distributing them in two parties. … The
    wretched friar said that it was sixteen years since he had come out of the mountain, and that they had then given
    him that letter”
%~ at some time between 1520 and 1526
~ One guard died under it, and it went on for two weeks. The princes were shut up on Amba Geshen, and no word from
    them might reach the court.

@A 1526-04-28 | politics | Massawa
After six years the Portuguese embassy sails from Massawa, with an envoy of Ethiopia aboard
“he replied that by no means would he return without us, because he would order him to be thrown to the lions.”
~ Messengers had come galloping, a week before, to call them back to court with promises of gold. The envoy, Saga
    Za'ab, was thinking of what the emperor would do to him. The ships sailed on 28 April.

@W =1766 | other | ~Waldebba
A boy of thirteen slips away from home and kills two elephants
“he went into the midst of the herd of Elephants and let fly his spear at one and killed one … he shot at another
    Elephant, and killed him”
% when he was thirteen (he was born in January 1753)
~ His elder brother had killed one, and he was jealous of the songs. Khaylu Eshete grew up to be one of the great
    lords of the land and had this chronicle written.

@W 1762 hedar 16 | battle | ~Faggeta
One ball of lead wins the battle of Faggeta, while Ras Mikael plays chess
“His victory was not through a multitude of soldiers and of lances, but by a ball of lead which brought down a
    horseman on a white horse; and when they saw the cavalier fall, all the enemy fled … while this terrible slaughter
    was being enacted Ras Mika'el played at chess, according to his custom.”
~ The chronicle counts more than 10,000 dead; Fasil of Damot got away. James Bruce, who puts the battle on 9 December,
    heard who had fired the shot: Walda Gabriel, a steward, drunk and playing the fool. The horsemen fled with the
    shout “Zibib Ali!”; zibib, grape, was the Oromo word for a bullet.

@W 1762 ter | war | ~Gojam
Ras Mikael burns the land of Qolala from one end to the other
“Ras Mika'el, a midday fire that cools not, set fire to the land of Qolala … Those that were afar, seeing the smoke of
    the fire, said, ‘Beware, beware of Qualala, because from henceforth there will be nothing but thorns and brambles,
    and no man will traverse it.’”

@W 1762 yakatit 25 | culture | Azazo
Monks sing of the general who rolls lead into balls and hurls them at the enemy
“The high General Mika'el who rolls up lead in balls for a gun, and hurls them on the face of the enemy.”
~ They had come to sing for the young emperor, who sent them on: “Go first to my father and my chief, who has made me
    King”.

@W 1762 sane 7 | politics | Gondar
Old Empress Mentewab will not choose a new emperor for the rebels
“I do not desire that that should be done, because I should be answerable for their crime”
~ Ras Mikael had left Gondar for Tigray with the emperor five days before, and the lords of Amhara and Begemder had
    come in behind him.

@W 1762 sane 25 | culture | Adwa
Ras Mikael begins to feast the emperor and his army at Adwa, for three months and two days
“those that daily slaughtered bullocks and sheep reposed not a single day, nor did any other work, neither did their
    dogs go to drink at the river, for they drank and saturated themselves with the blood of the slaughtered beasts.”

@W =1770 | violence | Gondar
Abba Salama, the high churchman who spoke evil of the emperor, is hanged before the palace
“condemned them to death because the Abba Salama had disturbed the whole world, and had spoken evil of the Negus. Then
    they were crucified, Abba Salama and Germa Tseyon.”
% when the court came back to Gondar in the last days of 1770
~ James Bruce, who was in the town, writes that he was “immediately hanged, in the garment of a priest, on a tree at
    the door of the king's palace” (vol. 4, p. 467). The Ethiopic verb means both to hang and to crucify.

@W =1771 | battle | ~Tsadda
Weeks of fighting at Sarbakusa end the power of Ras Mikael, the maker of emperors
“There they fought for fifteen days and thence they marched towards Daguasa: there they fought for thirty days and
    there was a great battle … After this Ras Mika'el was defeated and entered Gondar: then he was captured and
    brought by Wand Bawasan to his province”
% in the spring of 1771
~ James Bruce, who was there, calls the place Serbraxos. Mikael was sent home to Tigray after a year and governed it
    until he died.

@W =1775 | culture | ~Gondar
The royal chronicles, burnt with the palace, are gathered again from monasteries and islands
“we have collected it with pains and care from all the monasteries and islands and the houses of the Azaj … Dajazmach
    Goshu, Chief of the Captains, collected all the books of the Kings which perished when the Royal Palace was burnt
    through the anger of Ras Mika'el”
%~ without a date, some time in the 1770s

@W 1769 miyazya 7 | religion | ~Waldebba
Emperor Takla Haymanot II leaves his throne to live as a hermit
“he preferred the kingdom of heaven, for he hated the kingdom of earth … whereupon his name was changed and he
    received the name of Abba Takla Haymanot of Waldebba.”
% on 7 miyazya 1769 of the Ethiopian calendar by the book's table of kings (13 April 1777)
~ He died there before the rainy season was over.

@W 1770 tahsas 2 | death | ~Gondar
Wand Bewossen, who once took Ras Mikael prisoner, dies of a fall from his horse
“Dajazmach Wand Bawasan fell from his horse and received fractures (lit. was broken) at Ashawa and died and was buried
    in accordance with his orders.”

@W =1779 | battle | ~Begemder
Emperor Salomon II and his crown are captured together at the battle of Sabisa Bar
“there Ras Khaylu was defeated and Negus Salomon was captured, and the crown of the kingdom with the fillet of his
    head, and all the regalia of the crown”
% soon after Easter, as we reckon that of 1779
~ The victor, Kenfu Adam of Damot, chose the next emperor.

@W 1771 sane | violence | Wahni
A prince is starved until he comes down from the prison mountain of the royal family
“He tormented him with hunger and thirst and with much contumely made him our Negus Takla Giyorgis descend. He did not
    make him descend with a good but an evil object; yet God changed the counsel of death and made it a counsel of
    rejoicing”
~ Some weeks later the men of Damot and Mecha would obey nobody else, and Kenfu Adam had to make him emperor. The book
    prints 1778, but the year of the world 7271 is 1779.

@W 1773 ter 24 | war | ~Tsegede
A rebel in flight leaves tusks, rhinoceros horns, war drums, honey and wine behind
“Here were found the goods of the rebels: many elephant tusks and rhinoceros horns, cushions, cooking pots and iron
    braziers and carpets, and iron basins, tents, war drums, honey, butter and wine.”
~ The rebel was Gadlu, whom the emperor hunted through the hills of the north-west that winter.

@W 1773 yakatit 27 | violence | ~Waldebba
A rebel gives a robe to the man who killed an old hermit of Waldebba
“Gadlu's men killed an old monk, one of the monks of Waldebba in Dalshaha, and this one they impaled … Gadlu, who was
    much elated and gave a robe to the man who had killed him”

@W 1773 yakatit 30 | politics | ~Waldebba
Arabs from the Sudan, elephant trainers and lion tamers among them, bring a white camel
“some of these train elephants to work and tame lions … Adris joined the King with many Arabs, who presented the Negus
    with a white camel”
~ The emperor gave Idris back his old lands five days later.

@W 1773 magabit 6 | religion | ~Waldebba
A fire in the emperor's camp stops before the picture of Christ, the chronicle says
“A fire broke out in the camp and burnt the habitations of many. When it reached the spot of the picture of the
    Kuer'ata Re'su, the fire subsided.”
~ The Kwer'ata Re'esu, Christ with the crown of thorns, went to war with the emperors. An Englishman took it at
    Maqdala in 1868.

@W 1773 miyazya 8 | disaster | ~Waldebba
Rain and hail bring down many houses on Easter Eve
“The same day a violent rain fell with hail; so great that many houses were ruined.”
~ On Easter Day the emperor “refused to eat”: Kenfu Adam, a rebel by now, was stopping his supplies.

@W 1773 genbot 18 | battle | ~Libo
Kenfu Adam, who made and unmade emperors, is beaten at Maryam Weha
“yesterday there was a great battle at Maryam Weha, and Dajazmach Bagatu has defeated Kenfu Adam and Efrem”
~ A deserter brought the news to the emperor's camp the next night. The day was the feast of the Ascension.

@W 1774 sane 18 | disaster | ~Damot
The Blue Nile in flood drowns the animals of the emperor's army
“arrived at the River Abay, and found it in flood (full) and many animals were drowned.”
~ On the same march the troops killed and robbed Oromo farmers; the emperor “was much grieved” and had it cried that
    the booty must be given back.

@W 1774 hamle | violence | Gondar
A “merciful and kind-hearted” emperor has two rebels blinded instead of killed
“the Negus meted out punishment to Kenfu Adam and Adera Khaylu, and he put out their eyes having mercifully remitted
    their death sentence. For he was a merciful and kind-hearted man.”

@W 1775 yakatit 7 | religion | ~Wollo
“Whoso desires, let him be a Christian”: the emperor forces no one in Wollo to be baptised
“Whoso desires, let him be a Christian. Whoso desires not, let him remain as his Father was … if anyone killed a
    [Oromo], without a lawful sentence, he would execute severe vengeance on him.”
~ Manasho, a Muslim chief of Wollo, had given himself up but did not want to change his faith.

@W 1775 yakatit 13 | culture | ~Wollo
A pearl that once was on the crown of the emperors comes back as a gift
“Dajazmach Lubo arrived bringing two pearls, one that was placed on the crowns of the Negus's in former times”

@W 1775 magabit 5 | battle | ~Wollo
Emperor Takla Giyorgis storms the hill of Legot and burns it
“we could not estimate the numbers that were killed of the pagans, they were as many as the stars of the heavens, and
    sands of the sea … Who is he who with the power of the flame of fire has fought with the Wechale?”
~ The Wechale were an Oromo people of Wollo. The emperor had gone to war, the chronicle says, because Christians were
    sold as slaves there.

@W 1775 magabit 11 | other | ~Bashilo
The moon turns the colour of blood over the emperor's camp
“on the same night the moon was the colour of blood. Now that (portent) signified the submission of rebel and powerful
    chiefs.”
~ The date is right: on the night of 18 March 1783 the moon was totally eclipsed, at its darkest about midnight in
    Ethiopia.

@W 1775 magabit 14 | disaster | ~Dawunt
Men and animals of the emperor's army sink in a bog on the way home from Wollo
“many men and animals were suffocated in the morass.”

@W =1784 | battle | ~Begemder
Takla Giyorgis loses the battle of Afarwanat, and with it his throne
“a battle took place there, the Negus was defeated and fled, and went to Ambasal.”
% shortly before 18 February 1784
~ On that day the winners made Iyasu III emperor. Takla Giyorgis was to come back again and again.

@W =1787 | war | ~Begemder
The lord of Tigray joins the emperor's army with cannon that nobody there understands
“terrible cannon that it would be hard to describe. For there was no man who understood it”
%~ about 1787
~ Walda Gabriel was the son of Ras Mikael. “The craft of foreigners brought weapons of war”, says the chronicle.

@W 1780 miyazya 18 | battle | ~Begemder
Ras Ali of Yejju wins the battle of Madab and takes two rival emperors prisoner
“when Ras 'Ali saw their great army, he shouted out saying, ‘I am a Jawi — I am a Jawi. Look at me, my boys.’ …
    Dajazmach Walda Gabre'el was killed … he was discovered by his dress.”
% on Maundy Thursday 1788 (24 April)
~ The two were Iyasu III and Ba'eda Maryam, both set up against Takla Giyorgis. The dead man was the lord of Tigray.

@W =1789 | disaster | ~Begemder
Famine in all the provinces: a lord settles the hungry in his villages as guards
“there was a famine over all the provinces, there came over to him many needy people in their great distress, whom he
    settled in his villages as guards.”
% in the year of Matthew, 1781 of the Ethiopian calendar (September 1788 to September 1789)
~ The lord was Khaylu Eshete, whose deeds this part of the chronicle praises.

@W =1790 | violence | ~Damot
A woman is hanged on a tree with her crime written below her, and seven more after her
“First of all a woman was crucified on a tree, and her crime [written] below, and behind her were crucified seven
    enemies like her, who also perished for their crimes.”
% in the rainy season of 1790
~ An officer of the court did it “to show his power and as a warning”. The Ethiopic verb means both to hang and to
    crucify.

@W =1790 | violence | ~Tigray
Men of Tigray lay a trap with a cannon for their lord Walda Selassie
“As for Dajazmach Walda Sellase the men of Tigre laid a trap to kill him with a cannon.”
% in the rainy season of 1790
~ He lived, and was the strongest man in the north until he died in 1816.

@W =1792 | battle | ~Wollo
Ras Aligaz loses his whole army in a fog
“there was a fog so that men could not be distinguished from men, master from servant, friend from friend. At that
    time Ras Aligaz was defeated and all his men perished”
% about the beginning of 1792
~ His people asked him how he could do what none of their fathers had done. He answered: “Are spears always pointed?”

@W =1792 | religion | Gondar
The bishop forbids all Ethiopia to serve the Oromo lords, but has to make peace with them
“Do not serve or mingle with the [Oromo] for we have no part or lot (with them) (otherwise) we curse you by the power
    of Peter and Paul”
% in the first half of 1792
~ The lords of Yejju, Oromo by descent, now governed in the emperors' name. The men of Gondar came out to fight, were
    beaten, and made it up, “for there was no help for it”.

@W 1784 nahase | politics | ~Lasta
Emperor Takla Giyorgis leaves his mountain prison after two years and eight months
“so that he might be set free after two years and eight months … That indeed was like our Lord when he came down from
    the Mount, and his disciples and many people came out to meet Him.”
~ He had been shut up on Emkina “on the plea that none should know his affairs”.

@W 1785 maskaram 22 | battle | ~Nefas Mewcha
Walda Gabriel of Begemder is beaten near Chachaho when his rearguard deserts him
“there was a great battle and Gerazmach Walda Gabre'el was defeated and the cause of his defeat was that Wale who was
    on his rear deserted him.”

@W =1794 | violence | Gondar
A house of the emperor's is burnt in Gondar; the bishop and the abbot part the fighters
“he set fire to the Royal Takal (hut) and broke down the Negus' wall, but he was unable to stop the rush of the
    violent attack of the Negus' retainers with guns and spears … at that moment the Abun and the Echage came out of
    their houses, and put them apart”
% late in 1794 or early in 1795

@W 1787 miyazya 9 | violence | Gondar
A nobleman is speared at the bishop's house in a quarrel about a woman
“Abeto Gabra Abib, the son of Dajazmach Nacho Chelqin was killed by a spear on the house of the Abun, about an affair
    of a woman.”

@W 1787 sane | war | ~Semien
The guns of Walda Selassie break open the mountain strongholds of Semien
“he split the darkness of the mountains (convents) with a multitude of guns whose roar was heard like lightning bolts
    and thunder … And they found people chained in those convents, so they set them free”
~ The chronicle names Hay, Tazan, Saganat and Batal, untouched “since the days of the Negus Ishaq” (1414–1429).

@W 1787 sane 30 | death | ~Gojam
Ras Khaylu of Gojam dies, and his effigy is carried with banner and drums
“Ras Khaylu died suddenly on the 30th of Sane, the nourisher of the whole world. And the Negus hearing of this wept
    with his army, and caused an effigy to be made (to be borne) with banner and drums.”

@W 1788 teqemt 8 | battle | ~Wadla
The men of Lasta and the Oromo beat Ras Walda Gabriel and sell prisoners as slaves
“In the fight Ras Walda Gabre'el was beaten and victory declared for the Lasta men and the [Oromo] … some were sold
    (as slaves) others were killed, others were fettered, and others made good their escape.”

@W 1788 genbot 25 | other | ~Gondar
Dust rains from the sky, as nobody in Ethiopia had seen before
“it rained dust (ashes) such as had not been heard or seen in the land of Etyopiya, and as for other countries we do
    not know if it rains so”
~ We do not know whether it was dust of the desert or the ash of a volcano. The writer thought of a prophecy of thirty
    angels who cast down ashes with their wings.

@W 1788 nahase 7 | other | ~Lake Tana
A lord clings to a capsized reed boat on Lake Tana for two days and a night
“when they were upset he clung on to its keel for two days and a night, naked, while the waves of the lake dashed over
    him”
~ The monk who was with Khaylu Eshete drowned. After three days the wind drove him on to an island.

@W 1789 maskaram | disaster | ~Gondar
Locusts lay waste many districts of Ethiopia
“when King of Kings Solomon was at Gondar, locusts came and destroyed many districts.”

@W 1789 miyazya 24 | religion | ~Mahdere Maryam
Ras Aligaz is put in chains in the sanctuary of Mahdere Maryam, whatever the monks say
“There has been no man chained in our land since King of Kings Sartsa Dengel to this day; wilt thou break through the
    (customs) decrees of our fathers and our Kings … But he refused for his heart was hard”
~ Sarsa Dengel had died two hundred years before.

@W 1789 hamle 10 | war | Gondar
Aserat plunders Gondar and puts the emperor to flight
“he knocked down the walls of the house and burnt the property of the Negus Takla Giyorgis … And again he put Negus
    Solomon to flight, and sacked Gondar.”

@W 1789 nahase | disaster | ~Begemder
A famine kills more people than can be counted
“at that time there was a famine, and more men perished than could be numbered.”

@W 1790 tahsas 30 | politics | Gondar
Gondar comes out dancing to meet its old emperor Takla Giyorgis
“men of the city, pedlars and singing girls of Islam and Gondar issued forth to his reception, dancing, and all the
    priests made festival with canticles and psalms.”

@W 1790 yakatit 3 | politics | Gondar
The emperor seats Salomon, his rival of last year, beside him on the throne
“seated him — King of Kings Solomon — on the throne beside himself, and there were great rejoicings”

@W 1790 pagumen 1 | violence | ~Gondar
Soldiers of the rebel Wahedu kill Muslims and pedlars at Gondar and burn the town
“let loose the soldiery in Qaha and many men of Islam and pedlars were killed, as well as of the King's retainers …
    burning down the city of the Negus, just as his brother Ras Aserat had burnt the Gates of the Negus”

@W 1791 maskaram 18 | war | Gondar
Gondar is set on fire at its four corners
“he set fire to the Negus' city in four corners, but the Negus restrained himself”
~ Two days later there was a battle in the town “for three hours to the setting of the sun”, and the rebel Wahedu had
    to go.

@W 1791 yakatit | economy | ~Wagara
The lord of Tigray brings the emperor robes, gold and carpets, and gets four years' taxes
“100 catapults and many precious robes, that caught the eye, 200 dinars of gold, and many carpets … I have given to
    Walda Sellase the revenue of Tigre for four years because he came to my assistance”
~ (“Catapults” is the translator's word.)

@W 1791 miyazya | culture | Gondar
The emperor feeds all Gondar for three days at Easter, with 200 oxen
“they slaughtered 200 bullocks in Adababay and he gave every man in the city to eat”

@W 1791 hamle 15 | battle | ~Wagara
Two Rases fall in one battle, Walda Gabriel by a shot and Mared by a spear
“There was a great slaughter on the 15th Hamle, on Saturday, for a space of three hours, Ras Walda Gabre'el was killed
    the first of all by a gunshot and spears; then Ras Mare'ed was killed by a spear wound while fighting most
    valiantly.”
~ Mared of Gojam was 27. Power went to Gugsa of Yejju, who kept it until 1825.

@W 1791 nahase 13 | disaster | ~Gondar
An earthquake is felt at cockcrow
“On the 13th of Nahase, on Saturday, at cock crow, there was an earthquake.”

@W 1792 tahsas | politics | Gondar
The bishop scolds a Muslim lord, who answers him gently and well
“Wherefore hast thou come here, thou who art nothing but a heathen … his discourse was gentle and his tongue eloquent”
~ The lord was Amade, an ally of Gugsa's.

@W 1792 miyazya 2 | other | ~Gondar
The moon is eclipsed at nightfall
“There was an eclipse of the moon, and that month Dajazmach Zawede sent presents of horses”
% in miyazya 1792 of the Ethiopian calendar, without the day
~ It must be the eclipse of 9 April 1800. Just after sunset at Gondar more than half of the moon was hidden.

@W 1792 genbot 22 | religion | ~Zur Amba
Liban, son of Amade, lays waste three monasteries and kills many of their monks
“laying waste three sanctuaries; their names were Saga, Zuraamba, and Goraf, and after massacring a great number of
    monks”

@W 1792 sane 27 | religion | ~Gondar
A soldier's spear is thrust into the picture of Mary in the church of Ledata
“desecrated the image (picture) of Our Lady Maryam by a spear of an attendant of Gugsa”
~ Emperor Yostos (1711–1716) had built the church.

@W 1792 hamle | disaster | ~Gondar
Violent rains kill men and oxen of the emperor's army by the Angareb
“there were violent rains and many men perished as well as bullocks.”
~ Defeat, hunger and a dying of the horses followed. It was the last campaign of Takla Giyorgis as emperor.

@W 1793 magabit 6 | violence | ~Gojam
Attacked in his sleep, Zawede of Gojam tears the guns and spears from the traitors' hands
“during the hours of slumber, riflemen played traitors to Dajazmach Zawede, all unconscious, since he was in his
    house; but he bore himself valiantly … he snatched away the guns and spears from their hands, and came in triumph
    and joy back to his house.”

@W =1801 | politics | Gondar
A chronicler weeps for the throne, “a worthless flower that children pluck”
“How is it that the kingdom is the image of a worthless flower that children pluck in the autumn rains? I indeed
    lament as I ponder over the kingdom, for I was present in that day, in its trial and tribulation.”
% at the change of emperors in 1801
~ That September one former emperor was a hermit and three were kept in chains, each by another lord.

@W 1794 sane 24 | disaster | ~Gondar
An earthquake is felt in Ethiopia
“on the 24th of the month, there was an earthquake.”

@W 1794 hamle 27 | battle | ~Agawmeder
Left alone on the field, Zawede of Gojam frightens the victors away and frees his men
“Dajazmach Zawede was left by himself … when the Agaw men saw Dajazmach Zawede, they exclaimed ‘Zawede Yentegua’
    openly. They fled from before his face.”
~ In the language of the Agaw the shout meant “Zawede has come”.

@W 1795 teqemt | religion | Gondar
The bishop closes the churches of all Ethiopia
“Abba Yosab, Patriarch of Ethiopia, excommunicated all Christians, so that they could not celebrate the Eucharist, or
    pray in the churches.”
~ The lords were to obey the kings and “do justice to the widows and the children”. After two months nobody had done
    so, and he gave up.

@W 1803-08-17 | other | ~Gondar
The sun is eclipsed on an August morning
“On the 20th of this month there was an eclipse of the moon.”
% under nahase 1795 of the Ethiopian calendar (August to September 1803)
~ The moon was not eclipsed that summer, but the sun was, on 17 August: at Gondar two thirds of it were hidden in the
    middle of the morning. The day and the word “moon” must be slips.

@W 1796 maskaram 1 | death | Gondar
Abuna Yosab dies, and people tell of a light that came down on his grave at midnight
“a light descended in the middle of the night on his grave, I indeed was not in the habitations but those who were
    there in them related it to me, as they saw and heard it.”
~ Yosab, an Egyptian like all heads of the Ethiopian church, had come to Gondar in June 1770.

@W =1803 | religion | Gondar
The dead bishop's teaching is turned round: who believes in two births of Christ must go
“no one may remain who professes the double Birth, only those that profess the triple Birth may remain in the land of
    Gugsa.”
% in the autumn of 1803
~ The church was split over whether Christ was born twice, of the Father and of Mary, or a third time of the Holy
    Spirit. Yosab had cursed the men of the three births.

@W 1796 miyazya | religion | ~Begemder
A hundred pieces of gold are given to fetch a new bishop from Egypt
“brought 100 (pieces) of gold for the sake of his friend the Patriarch and gave it to Abba Robe'am whom the monks of
    the convent of Ewostatewos (Eustathios) had chosen, that he might go back to Egypt to bring back a Patriarch”

@W =1806 | politics | ~Gojam
Told to send his wife, Zawede of Gojam weeps, and his enemies go home
“Send me your wife, Princess Denqenash, daughter of Ras Khaylu … So saying his eyes shed tears like water in the rain.
    Through that shedding of tears all his enemies were dispersed.”
%~ about 1806
~ Later Gugsa took 300 dinars of gold for her, and kept both the gold and the princess.

@W =1807 | violence | ~Gojam
Gugsa lays waste the land of the Gafat
“Dajazmach Gugsa surrounded the land of Gafat and devastated it, and all the men of Gafat perished.”
%~ about 1807
~ The Gafat, by the bend of the Blue Nile, had a language of their own, which has since died out.

@W 1801 yakatit 20 | battle | ~Gondar
Betrayed by his allies, Zawede of Gojam is beaten and gets away on foot and by boat
“in the evening of Saturday the Gojamese betrayed him … Dajazmach Zawede escaped on foot to his village and came to
    the house of Demetros Khaylu and he sent him by boat to Mecha”
~ In the end he was handed over to Gugsa and died in prison.

@W 1810 tahsas 12 | death | ~Aksum
Takla Giyorgis, six times emperor of Ethiopia, dies in exile and is buried at Aksum
“Takla Giyorgis having preceded him on the 12th Takhsas. The latter was buried at Axum.”
~ “Him” is Emperor Egwala Seyon, who died on 3 June 1818.

@W =1820 | religion | Gondar
Abuna Qerlos loses a debate on the nature of Christ and is driven out of Gondar
“Abuna Qerlos was expelled; he was vanquished in a matter of Faith, when he professed, ‘His Son by Unction,’ and he
    went away to Tigre”
% in the year of John, 1812 of the Ethiopian calendar (September 1819 to September 1820)

@W 1817 genbot 16 | death | Debre Tabor
Ras Gugsa of Yejju, who ruled in the emperors' name for 27 years, is buried
“Ras Gugsa died at Debra Tabor and was buried 16th of Genbot on a Monday, and the period of his dominion was 27
    years.”

@W 1818 tahsas 29 | battle | ~Gondar
An army before Gondar is cut off from the river and flees on Christmas Day
“they shut him out from the water of the (river) Angareb, as it is written, ‘Shutting out water is the beginning of
    strife.’ And on the 29th Takhsas on the Day of the Nativity of Our Lord, Dajazmach Khaylu took to flight in fear
    and trembling”
~ Khaylu Maryam of Semien had wanted to put Ba'eda Maryam on the throne. He died a few months later, “sick from
    poison”.

@W =1831 | battle | Debre Abbay
Ras Marye is shot dead at Debre Abbay; his prisoner Sabagadis of Tigray is speared next day
“Dajazmach Sabe Gadis was taken and remained one day and was put to death with spears before sentence (had been given)
    … The thirsting men drank of this water and fell ill of the disease called fatsant”
% in February 1831
~ In the great heat a cloudburst had mixed with the blood on the field. One manuscript has 1829; the usual date is 14
    February 1831.

@W =1831 | disaster | ~Lasta
Starving on the march home, soldiers sell their horses for bread or a bowl of milk
“some of his troops died of fatigue and hunger; there were some who sold their horses for bread, others for a bowl of
    milk.”
% in the spring of 1831
~ Ras Dori let nobody rob the poor: who took a bowl of milk by force had to give his horse for it. Dori died in June.

@W =1832 | religion | ~Wollo
Lightning strikes among the guests of a Muslim lord who feasts in a church
“While they were there eating and drinking, a thunderbolt fell and terrified them, even as it had terrified Paul.”
%~ about 1832
~ Amade of Wollo had burnt churches, the chronicle says, and turned others into mosques.

@W 1824 magabit 10 | politics | Gondar
An emperor who rides to war like a king of old is driven from the throne
“he betook him to riding on horseback and to go on campaigns. Ras Ali heard that he did all these things”
% by the book's table of kings on 10 magabit 1824 of the Ethiopian calendar (18 March 1832)
~ Iyasu IV had reigned since 1830. The lords wanted emperors who did nothing.

@W =1833 | violence | Gondar
A pretender blows a horn, “I am the King whose name is Theodore”, and loses his head
“I am the King whose name is Theodore … killed him with blows of his sabre, cut off his head and stuck it on a tree in
    Adababay.”
%~ about 1833
~ An old prophecy promised a king Theodore who would bring peace to the world. In 1855 another man took the name,
    Tewodros II.

@W =1837 | battle | Metemma
Kenfu of Dambya kills the garrison that Egypt has put into Metemma
“The numbers of the Turks were 400. He gave battle to them and he slaughtered them and the inhabitants of Matemma.”
%~ about 1837
~ The Franks, says the chronicle, then warned Muhammad Ali of Egypt: “If the Christians are molested, we shall no
    longer be friends with you.”

@W =1839 | death | ~Dambya
Kenfu of Dambya, who beat the Egyptians, dies, and nobody grieves
“When he died none of his followers showed any grief, although they divided amongst them his riches.”
%~ about 1839

@W =1840 | economy | Gondar
A warlord buys up the harvest and lets no grain into Gondar
“he bought up the crops and forbad the introduction of cereals into the city.”
%~ about 1840
~ Berru of Gojam did it because the clergy had not paid him. They complained to Ras Ali, who sent him home.

@W 1832 nahase 24 | disaster | Gondar
Soldiers eat up all the food in Gondar, and many people starve
“the soldiers broke into all the houses and ate up all that the inhabitants of the city had to eat. There was a great
    famine and many people perished of hunger.”
~ Empress Manan had taken the town the day before and made her husband emperor. Here the chronicle ends.
'''


if __name__ == '__main__':
    main()
