#!/usr/bin/env python3
"""Events picked by hand from public-domain books on the Internet Archive: one text file of picks for each set of
books, tools/curated/annals/NAME.txt, becomes tools/curated/added/NAME.json.

    python3 tools/annals.py NAME [--read] [--out FILE]

The head of a file, up to its first pick, has lines of these kinds:

    ids tp1ia                                 the ids are tp1ia{year}x{n}, n counted within the year
    source ...                                the books, for the "source" of the JSON file
    book C ITEM PAGES.xml 481-561+12          a book: its letter, the scan, and its printed pages; the leaf of the
                                              scan is the printed page + 12 (several stretches with commas)
    also C ITEM PAGES.xml 481-561+10          another scan of it, asked where the first is too poor
    both C                                    or both read word by word: of two readings the better one is taken
                                              (fewer stray marks, words that the book has more often)
    book C ITEM FILE.txt text                 a clean text instead of a scan (Project Gutenberg's): it has no
                                              pages, and its chapters and sections are cited
    head C Chronological table                a running head, left out of the text (several lines for several heads;
                                              "head C *": any first line of a page that is all in capitals)
    margins C D                               books with notes in the margins of their pages, which are left out
    told C Told in ... (1820, {p})            how the text of a record begins; {p} is the page
    cited C J. Crawfurd, ... (1820), {p}      the source's name
    roman C                                   the pages are numbered in Roman figures (an introduction)
    mend C arzz|ariz > arii                   whole words (a pattern) that the scan of a book reads wrongly everywhere
                                              ("mend * ...", "head * ..." and "leave * ...": in all books of the file)
    under C                                   year entries: "under the year 1514" stands in the text by itself
    marks C                                   the marks of the footnotes of a clean text, "[27]", are left out
    notes C                                   and the footnotes, "[Footnote 27: ...]", and the notes at the side
    leave C PATTERN                           whatever else of a clean text is to be left out (a pattern)
    plain C                                   its learned spellings are printed without accents and dots
    small C                                   names that it prints in capitals ("SOLDAIA") get small letters
    arabic C                                  Arabic names: joined over a line's end ("Benu- Julanda"), and without
                                              the apostrophe of the letter ayin ("'Oman"), no quotation mark
    place Malacca = 102.25 2.2 MY             a place: its name in the picks, longitude, latitude, country of today;
                                              "~" before the name: only the nearest known point, or a region's middle

A pick:

    @C 1514 | culture | Malacca               the book, the date, the type and the place ("~" before the place: near)
    Ninachetuen burns himself on a pyre       the label, ours
    "Ninachetuan, a Pagan .. the Portuguese"  the passage, taken from the scan from the first words to the last; "…"
                                              leaves something out, at the end too; "//" only leaps a footnote or
                                              the like; one ".." in each stretch between them. Or in “ ”: a
                                              short retelling of ours, printed as "here in our own words", without
                                              quotation marks
    ! bums > burns                            what the scan reads wrongly, or an old name now felt as an insult
    = words of the book                       (for a passage in “ ”) the words that must stand on the page
    % words for the date                      (%~: the source gives no year, and ours is only a likely one)
    ~ note                                    our note

A date is a year (minus: BC), year-month or year-month-day; "o" before it: a day of the English calendar before
September 1752, turned into ours (Gregorian from 15 October 1582 on).  A line that begins with four spaces goes on
from the one before.  The words must stand on the scanned pages, letters compared without accents, spaces and signs;
the tool stops where they are not found, and the page found is the page cited.  --read prints each text as it will
stand, with the words our texts do not know, for proof-reading.  NAME may also be the path of a file of picks that
stands elsewhere (…/NAME.txt).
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
from ethiopia import find, indexed, leaves, letters, log, running_head, write  # noqa: E402

TOOLS = os.path.dirname(os.path.abspath(__file__))
MONTHS = ('January February March April May June July August September October November December').split()
MONTH = '(?:' + '|'.join(MONTHS) + ')'
# what a clean text has besides its own words: footnotes, notes at the side, and the marks "[27]", "[N75a]", "[AD]"
NOTES = re.compile(r'\[(?:Footnote |Sidenote:)(?:[^\[\]]|\[[^\[\]]*\])*\]')
MARKS = re.compile(r'\[(?:N?\d{1,3}[A-Za-z]?|[A-Z]{1,2})\]')
# English words that may follow an opening quotation mark; before another word in A, E, I, O or U it is an ayin
ENGLISH = '|'.join((
    'Above Accept According Add Admit After Ah Alas All Allow Although Always Am Among An And Another '
    'Answer Any Are Arise As Ask At Away Each Either Enough Enter Even Every Except Excuse If In Indeed '
    'Inform Into Is It Its Of Oh On Once One Only Open Or Order Our Out Over Uncle Under Unless Until Up '
    'Upon Use').split())
AYIN = re.compile(rf"(?<![\w.,;:!?’'])['‘’`]\s?(?!(?:{ENGLISH})\b)(?=[AEIOU][A-Za-zâîû])")
TYPES = ('founding birth culture other death disaster politics invention battle religion violence ruler economy '
         'epidemic state war revolt treaty discovery').split()


# ---- the file of picks
def joined(block):
    """The lines of a block; one that begins with four spaces goes on from the line before."""
    out = []
    for x in block.split('\n'):
        if x.startswith('    '):
            out[-1] += ' ' + x.strip()
        elif x.strip():
            out.append(x.rstrip())
    return out


def head_of(text):
    h = {'ids': '', 'source': '', 'books': collections.defaultdict(list), 'heads': collections.defaultdict(list),
         'told': {}, 'cited': {}, 'under': set(), 'margins': set(), 'roman': set(), 'marks': set(), 'notes': set(),
         'plain': set(), 'small': set(), 'arabic': set(), 'both': set(), 'places': {},
         'mends': collections.defaultdict(list), 'leave': collections.defaultdict(list)}
    for line in joined(text):
        kind, _, rest = line.partition(' ')
        if kind in ('ids', 'source'):
            h[kind] = rest.strip()
        elif kind in ('book', 'also'):
            key, item, name, *spans = rest.split()
            found = [re.fullmatch(r'(\d+)-(\d+)([+-]\d+)', s) for s in ''.join(spans).split(',')]
            h['books'][key].append((item, name, None if spans == ['text'] else
                                    [tuple(int(x) for x in m.groups()) for m in found]))
        elif kind == 'head':
            h['heads'][rest[0]].append('*' if rest[2:].strip() == '*' else letters(rest[2:]))
        elif kind in ('told', 'cited'):
            h[kind][rest[0]] = rest[2:].strip()
        elif kind in ('under', 'margins', 'roman', 'marks', 'notes', 'plain', 'small', 'arabic', 'both'):
            h[kind].update(rest.split())
        elif kind == 'leave':
            h[kind][rest[0]].append(re.compile(rest[2:]))
        elif kind == 'mend':
            wrong, _, right = rest[2:].partition(' > ')
            h['mends'][rest[0]].append((re.compile(rf'(?<![\w’\'])(?:{wrong})(?!\w)'), right.strip()))
        elif kind == 'place':
            name, _, at = rest.partition(' = ')
            lon, lat, *mc = at.split()
            h['places'][name.strip().lstrip('~')] = (float(lon), float(lat), name.strip()[0] == '~',
                                                     mc[0] if mc and mc[0] != '-' else None)
        elif line[0] != '#':
            raise SystemExit(f'unknown line in the head: {line[:70]}')
    for kind in ('heads', 'mends', 'leave'):
        every = h[kind].pop('*', [])
        for key in h['books']:
            h[kind][key] = every + h[kind][key]
    return h


def picks_of(text):
    out = []
    for block in re.split(r'\n\s*\n', text.strip()):
        lines = [x for x in joined(block) if x[0] != '#']
        if not lines:
            continue
        m = re.fullmatch(r'@(\w) (\S+) \| (\w+) \| (~?)(.+)', lines[0])
        if not m or len(lines) < 3 or lines[2][0] not in '"“' or lines[2][-1] not in '"”' or m[3] not in TYPES:
            raise SystemExit(f'badly written pick: {" / ".join(lines)[:160]}')
        o = {'book': m[1], 'date': m[2], 't': m[3], 'near': bool(m[4]), 'place': m[5].strip(), 'label': lines[1],
             'own': lines[2][0] == '“', 'q': lines[2][1:-1], 'when': '', 'about': False, 'find': [], 'fix': [],
             'note': []}
        for x in lines[3:]:
            if x[0] == '%':
                o['about'] = x[1] == '~'
                o['when'] = x[2:].strip()
            elif x[0] == '!':
                a, sep, b = x[2:].partition(' > ')
                if not sep:
                    raise SystemExit(f'badly written correction: {x}')
                o['fix'].append((a, b))
            elif x[0] in '=~':
                x = x[0], x[2:] if x[0] == '=' else x[2].upper() + x[3:] + '.' * (x[-1] not in '.!?')
                o[{'=': 'find', '~': 'note'}[x[0]]].append(x[1])
            else:
                raise SystemExit(f'{o["date"]} {o["label"][:40]}: unknown line {x[:60]}')
        out.append(o)
    return out


def dated(code):
    """(year, month or None, day or None, words for a day of the English calendar)."""
    old = code[0] == 'o'
    m = re.fullmatch(r'(-?\d+)(?:-(\d+))?(?:-(\d+))?', code[1:] if old else code)
    if not m:
        raise SystemExit(f'badly written date: {code}')
    y, mo, d = int(m[1]), int(m[2] or 0) or None, int(m[3] or 0) or None
    if old and d:
        ahead = 11 if (y, mo, d) > (1700, 2, 28) else 10
        n = datetime.date(y, mo, d) + datetime.timedelta(days=ahead)
        return n.year, n.month, n.day, f'on {d} {MONTHS[mo - 1]} {y} in the English calendar of the time'
    return y, mo, d, ''


# ---- the scans
def column(lines):
    """The lines of a page, [(left, right, word)], without the notes that stand in its margins: the text's own edges
    are where the most lines have a word that begins, or ends, at the same place."""
    wide = max((w[1] for x in lines for w in x), default=0)

    def edge(side, at):
        ends = [[w[side] for w in x if at(w[side])] for x in lines]
        count = {k: sum(any(abs(v - k) <= 15 for v in x) for x in ends) for x in ends for k in x}
        best = max(count, key=lambda k: (count[k], -k if side else k), default=None)
        return best if best is not None and count[best] >= 0.35 * len(lines) else None

    left, right = edge(0, lambda v: v < 0.45 * wide), edge(1, lambda v: v > 0.55 * wide)
    return [[w for w in x if not (left is not None and w[0] < left - 25 and w[1] <= left + 25)
             and not (right is not None and w[0] > right + 5)] for x in lines]


def capitals(line):
    a = re.findall(r'[^\W\d_]', re.sub(r'\b[ivxlc]+\b', '', line))
    return len(a) > 3 and sum(c.isupper() for c in a) > 0.8 * len(a)


def page_lines(page, heads, margins=False):
    """The lines of a page without its running head, its number, the printer's marks and, if asked, the margins."""
    lines = [[(int(a), int(b), html.unescape(w)) for a, b, w in
              re.findall(r'<WORD coords="(\d+),\d+,(\d+),\d+[^>]*>(.*?)</WORD>', x, re.S)]
             for x in re.findall(r'<LINE[^>]*>(.*?)</LINE>', page, re.S)]
    lines = [' '.join(w for _, _, w in x) for x in (column(lines) if margins else lines)]
    lines = [x for x in lines if x.strip()]
    for _ in range(3):
        if lines and (len(letters(lines[0])) < 3 or running_head(lines[0], heads)
                      or '*' in heads and capitals(lines[0])):
            lines = lines[1:]
    while lines and (len(letters(lines[-1])) < 3 or lines[-1].startswith('Digitized')
                     or re.fullmatch(r'(?i)\W*vol[. ]+\w{1,4}\W*(\w{1,2}(\W+\w{1,2})?)?\W*', lines[-1])):
        lines = lines[:-1]
    return lines


FIRSTS = {w: n for n, w in enumerate((
    'FIRST SECOND THIRD FOURTH FIFTH SIXTH SEVENTH EIGHTH NINTH TENTH ELEVENTH TWELFTH THIRTEENTH FOURTEENTH '
    'FIFTEENTH SIXTEENTH SEVENTEENTH EIGHTEENTH NINETEENTH').split(), 1)}
TENS = {w: n for n, w in enumerate('TWENTY THIRTY FORTY FIFTY SIXTY SEVENTY EIGHTY NINETY'.split(), 2)}


def in_words(w):
    """The number of a chapter that has it in words: "TWENTY-FIRST" is 21."""
    tens, _, one = w.replace('IETH', 'Y').rpartition('-')
    return str(10 * TENS.get(tens or one, 0) + FIRSTS.get(one, 0))


def chapters(item, name, drops=()):
    """The chapters of a clean text: [(its number in the text, its name, its lines)]; `drops`: patterns of what is to
    be left out."""
    url = f'https://archive.org/download/{item}/{name}'
    b = fetch(url, cache_key=f'archive.org|{item}|{name}', ext='.txt', min_gap=6.0, timeout=180)
    try:
        text = b.decode('utf-8')
    except UnicodeDecodeError:
        text = b.decode('latin-1')
    text = text.replace('\r\n', '\n')
    for x in drops:
        text = x.sub('', text)
    out, at = [(0, 'the beginning', [])], {}
    order = ('volume', 'book', 'chapter', 'section')
    for line in text.split('\n'):
        m = re.match(r'\s*(VOLUME|BOOK|CHAPTER|CHAP|SECTION|SECT)\b\.? *(?:([IVXLC]+|\d+)|THE ([A-Z-]+))\b', line)
        if m:
            kind = {'CHAP': 'chapter', 'SECT': 'section'}.get(m[1], m[1].lower())
            at = {k: v for k, v in at.items() if order.index(k) < order.index(kind)}
            at[kind] = m[2] or in_words(m[3])
            out.append((len(out), ', '.join(f'{k} {at[k]}' for k in order if k in at), []))
        elif re.match(r'\s*APPENDIX\b', line):
            at = {}
            out.append((len(out), 'appendix', []))
        elif line.strip():
            out[-1][2].append(line)
    return out


def scan(item, name, spans, heads, margins=False, drops=()):
    """A scan: ethiopia.indexed() of its letters, its text, and the place in the text of each letter."""
    found, raw, at = [], [], []
    if spans is None:
        pages = chapters(item, name, drops)
    else:
        pages = [(no, leaf, page_lines(page, heads, margins))
                 for no, leaf, page in sorted(leaves(item, name, spans), key=lambda x: x[:2])]
    for (_, _, x), (_, _, y) in zip(pages, pages[1:]) if spans is not None else ():
        # (the first word of the next page, printed under the last line of this one)
        a = re.sub(r'\d', '', letters(x[-1])) if x and len(x[-1].split()) < 4 else ''
        b = re.sub(r'\d', '', letters(y[0]))[:len(a)] if y else ''
        if len(a) > 1 and difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() > 0.7:
            del x[-1]
    for no, leaf, lines in pages:
        text = '\n'.join(lines) + '\n'
        kept = ''
        for c in text:
            low = letters(c)
            at += [len(raw)] * len(low)
            raw.append(c)
            kept += low
        found.append((no, leaf, kept))
    return indexed(item, found), ''.join(raw), at


def place_of(words, s, after=0, until=None):
    """Where the words stand from `after` on: (likeness, first letter, letter after the last), exact if possible."""
    a, text = letters(words), s[0][1]
    until = len(text) if until is None else until
    i = text.find(a, after, until)
    if i >= 0:
        return 1.0, i, i + len(a)
    if until - after < 6000:
        best = (0, 0, 0)
        for k in range(after, max(after + 1, until - len(a) + 4), 2):
            r = difflib.SequenceMatcher(None, a, text[k:k + len(a)], autojunk=False)
            if r.quick_ratio() > best[0]:
                x = r.ratio()
                if x > best[0]:
                    best = (x, k, k + len(a))
        # (to the letter)
        x, k, e = best
        for b in range(max(after, k - 3), k + 4):
            for c in range(e - 4, min(until, e + 4) + 1):
                r = difflib.SequenceMatcher(None, a, text[b:c], autojunk=False).ratio()
                if r > x:
                    x, k, e = r, b, c
        return x, k, e
    i = text.find(a)
    return (1.0, i, i + len(a)) if i >= 0 else find(words, s[0])


# whole words that the scans of old print take for others: "tlie" for the, "Avhich" and "M'hich" for which
SLIPS = dict(x.split(':') for x in (
    'tlie:the tiie:the tlic:the thc:the tliat:that tliis:this tliey:they thej:they thcy:they tlieir:their tliem:them '
    'tlien:then tliere:there tliree:three tlirough:through witli:with wliich:which wlio:who wliom:whom liis:his '
    'liim:him hiui:him liad:had liave:have otlier:other otliers:others anotlier:another sliip:ship sliips:ships '
    'nortli:north soutli:south Nortli:North Soutli:South bj:by b3^:by').split())
W_WORDS = set((
    'was were with which who whom whose would where whence when while whilst whole white wind winds without within '
    'water waters watered watering waves went west western westward weather well woman women wood woods wooden '
    'wounded word words work works world war wars wish wished we whether what whatever way ways will want wanted '
    'wore weak weapons wrecked wreck wait waited warm weeks week weighed wide wife wild willing wine winter wonder '
    'worth wrote write written wholly walked').split())


def slip(m):
    w = SLIPS.get(m[0]) or SLIPS.get(m[0].lower(), '').capitalize()
    if not w and m[0][:2] in ('Av', "M'", "V'") and m[0] not in ('Avar', 'Avars') and 'w' + m[0][2:] in W_WORDS:
        w = 'w' + m[0][2:]
    if not w and re.search('[a-z]Av(?:[a-z]|$)|^AV[a-z]', m[0]):                 # (tAvo, doAvn, AVest)
        w = re.sub('^AV', 'W', re.sub('(?<=[a-z])Av', 'w', m[0]))
    return w or m[0]


def year(m):
    return re.sub('[iIl]', '1', re.sub('[Oo]', '0', m[0].replace(' ', '')))


def figures(x):
    """Years and days that a scan breaks up: "15 14", "i 540", "i6ii", "April nth", "i8th", "August ist"."""
    x = re.sub(r'\b[1iIl] ?[4-8] ?[\dOoiIl] ?[\dOoiIl]\b(?![,.]?\d)', year, x)
    x = re.sub(r'\b(?:nth|iith|i ith|1 1th|1 ith)\b', '11th', re.sub(r'\b1[Oo]th\b', '10th', x))
    x = re.sub(rf'({MONTH} |\bthe )[1iIl][Oo0]th\b|\b[1iIl][Oo0]th(?= (?:of )?{MONTH})',
               lambda m: (m[1] or '') + '10th', x)
    x = re.sub(r'\b[iIl]([2-9])th\b', r'1\1th', re.sub(r'\b([23]?)[iIl]st\b', r'\g<1>1st', x))
    return x


def tidy(x):
    """A passage of the scan as running text."""
    # (old print repeats the quotation mark at the beginning of every line)
    x = re.sub(r"\n\s*['‘’\"“”*«»•♦]{1,2}\s+(?=\w)", '\n', x)
    x = re.sub(r'(\w)[-¬]\s*\n\s*(?=[a-zà-ÿ])', r'\1', x)
    x = re.sub(r'\s+', ' ', x)
    x = re.sub(r'[*^•■§|_~<>{}\\†‡®©]+', '', x)
    x = re.sub(r'\s*(?:[—–]\s*-|-\s*[—–]|[—–]|--+)\s*', '—', x)
    x = x.replace('.—', '. ').replace('“', '‘').replace('”', '’').replace('"', "'")
    x = re.sub(r'\s+([,.;:!?)’])', r'\1', x)
    x = re.sub(r"(?<=\s)' ([^']{1,90}?) ?'(?=[\s,.;:!?)]|$)", r"'\1'", x)       # (' fleet ': the marks stand apart)
    x = re.sub(r"(?<=\s)' (?=\w)", "'", x)
    x = re.sub(r'(?<![^\s(—])‘ (?=\w)', '‘', x)
    x = re.sub(r'(?<=[a-z,;:.)])- (?=[A-Za-z])', ' ', x)                         # (the number of a footnote)
    x = re.sub(r"\b[A-Za-z][A-Za-z']*(?:3\^)?", slip, x)
    return figures(re.sub(r'\s+', ' ', x).strip())


def plain(x):
    """Learned spellings in plain letters: "`Umar Shaikh Mīrzā" is Umar Shaikh Mirza."""
    x = ''.join(c for c in unicodedata.normalize('NFD', x) if not unicodedata.combining(c))
    return unicodedata.normalize('NFC', x).replace('`', '')


def small(x):
    """Names in capitals in small letters: "the SEA OF CHIN" is the Sea of Chin (but not "Book IV.")."""
    return re.sub(r"\b(?![MDCLXVI]+\b)[A-Z]{2,}\b",
                  lambda m: m[0].lower() if m[0] in ('AND', 'IN', 'OF', 'THE') else m[0].capitalize(), x)


def arabic(x):
    """Names of the scan: "Benu- Julanda" is one name, and the apostrophe of "'Oman" opens no quotation."""
    return AYIN.sub('', re.sub(r"(?<=\w)-\s+(?=['‘’`]?\s?[A-Z])", '-', x)).replace('-T-', "-'l-")


def closed(x):
    """A passage that ends within a quotation of the book gets the mark that closes it; one that begins within it
    loses that mark."""
    last = [m for m in re.finditer(r"(?:^|(?<=[\s(—]))(?:'(?!(?:tis|twas|em)\b)|‘)(?=\w)", x, re.I)][-1:]
    if last and not re.search(r"['’](?!\w)", x[last[0].end():]):
        x += "'" if last[0][0] == "'" else '’'
    elif not last and not re.search(r"‘|(?:^|[\s(—\[])'", x):
        x = re.sub(r"(?<=[.,;!?])['’]$", '', x)
    return x


def printed(s, i, k, last):
    """The letters i to k of a scan as they are printed, with the marks behind them; `last`: the last words asked."""
    raw, at = s[1], s[2]
    begin, end = at[i], at[k - 1] + 1
    while begin and raw[begin - 1].isalnum():
        begin -= 1
    while end < len(raw) and raw[end].isalnum():          # (whole words, whatever the scan makes of them)
        end += 1
    if re.search(r'\d\W*$', last):                        # (a number at the end, which has no letters to look for)
        m = re.match(r'[\s(,]*[\dIlOoi][\dIlOoiS ]{0,5}(?:,\d{3})*\b', raw[end:end + 20])
        end += m.end() if m else 0
    while end < len(raw) and raw[end] in '.,;!?)’”':
        end += 1
    return raw[begin:end]


SMALL = set(('a an and as at by for from he his if in into it its of on or our that the their to we which who '
             'with').split())


def cost(w, then):
    """How odd the marks of a word look: 0 for a word as it is printed; `then` is the word that follows."""
    core = w.strip('.,;:!?()')
    n = 3 * len(re.sub(r"[\w\s.,;:!?()'‘’&£—–-]", '', core)) + 2 * len(re.findall(r'[^\W\d_a-zA-Z]', w))
    n += 2 * len(re.findall(r"(?<!\w)['‘’-]|['‘’-](?!\w)|(?<=\w)[‘!?;:](?=\w)|(?<=[a-z])[.,](?=\w)|(?<=\d)[a-z]",
                            core))
    n += len(re.findall(r'[.,;:!?]{2,}', w)) + (w[-1:] in '.!?' and then[:1].islower() and '.' not in core)
    return n + (w[-1:] == ':') / 2 + (core.lower() in SMALL and w[-1:] in '.,;:!?' and w != core)


def better(x, y, seen):
    """Of two scans' readings of a passage one text: word by word the one with the usual marks, and, where the letters
    differ, the one whose words the book has more often (`seen`); what only one of them has stays if it is words."""
    x, y = x.split(' '), y.split(' ')
    key, out = [[letters(w) for w in t] for t in (x, y)], []

    def worth(t):
        """How well a book knows the rarest word of a reading; figures within a word and broken words are no words."""
        return min((0 if re.search(r"[A-Za-z]\d|\d[A-Za-z](?<!\ds)(?<!\dt)(?<!\dn)(?<!\dr)|-['‘’]?$", w)
                    or len(letters(w)) == 1 and w.strip('.,;:!?()') not in 'aAIO' else seen[letters(w)]
                    for w in t if letters(w)), default=0)

    for op, a, b, c, d in difflib.SequenceMatcher(None, *key, autojunk=False).get_opcodes():
        p, q = x[a:b], y[c:d]
        if op == 'equal':
            out += [v if cost(v, (y[c + n + 1:c + n + 2] or [''])[0]) < cost(w, (x[a + n + 1:a + n + 2] or [''])[0])
                    else w for n, (w, v) in enumerate(zip(p, q))]
        elif p and q:
            out += q if worth(q) > worth(p) else p
        elif worth(p or q) > 4 and not re.fullmatch(r'ad\d{3,4}', ''.join(letters(w) for w in p or q)):
            out += p or q                                 # (but no date from the margin)
    return ' '.join(out)


def passage(o, scans, after, mends=(), spelt=(), names=str, seen=None):
    """The text of a pick, its pages and likeness, and where it begins; looked for from `after` on.  `seen`: how often
    the book has a word, if its two scans are to be read together."""
    parts, places, start = [], [], None
    segs, joints = (o['find'], []) if o['own'] else (re.split(r'…|//', o['q']), re.findall(r'…|//', o['q']))
    for seg in segs[:-1] if o['q'].endswith('…') and not o['own'] else segs:
        first, dots, last = seg.strip().partition(' .. ')
        if ' .. ' in last:
            raise LookupError(f'{o["date"]} {o["label"][:50]}: two gaps in one stretch: {seg[:80]}')
        best = None
        for s in scans:
            a = place_of(first, s, after)
            if a[0] < 0.8:
                a = max(a, place_of(first, s, 0))
            b = place_of(last, s, a[2], min(len(s[0][1]), a[2] + 2600)) if dots else a
            r = min(a[0], b[0])
            if best is None or r > best[0] + 0.02:
                best = r, a[1], b[2], s
            if r > 0.9:
                break
        r, i, k, s = best
        if r < 0.76:
            raise LookupError(f'{o["date"]} {o["label"][:50]}: not found ({r:.2f}): {seg[:80]}')
        text = tidy(names(printed(s, i, k, last or first)))
        for t in scans if seen else ():
            if t is not s:
                a = place_of(first, t, 0)
                b = place_of(last, t, a[2], min(len(t[0][1]), a[2] + 2600)) if dots else a
                if min(a[0], b[0]) > 0.85:
                    text = better(text, tidy(names(printed(t, a[1], b[2], last or first))), seen)
        parts.append(text)
        marks = s[0][2]
        places.append(([m for m in marks if m[0] <= i][-1], [m for m in marks if m[0] < max(k, i + 1)][-1], r, s))
        if s is scans[0]:
            after = i
            start = i if start is None else start
    text = o['q'] if o['own'] else parts[0]
    for joint, x in zip(joints, parts[1:] + ['']):
        text = (closed(text) + ' … ' if joint == '…' else text + ' ') + x
    text = text.strip()
    for change in spelt:
        text = change(text)
    for a, b in [] if o['own'] else mends:
        text = a.sub(b, text)
    for a, b in o['fix']:
        if a not in text:
            raise LookupError(f'{o["date"]} {o["label"][:50]}: nothing to correct: {a} | in: {text}')
        text = text.replace(a, b)
    if not o['own']:
        cut = text.endswith('…')
        text = closed(text.rstrip(' ,;:…-—'))
        text = text[0].upper() + text[1:] + (' …' if cut else '' if re.search(r"[.!?]['’)]?$", text) else '.')
    return text, places, start


def roman(n):
    out = ''
    for v, x in zip((100, 90, 50, 40, 10, 9, 5, 4, 1), 'c xc l xl x ix v iv i'.split()):
        while n >= v:
            out, n = out + x, n - v
    return out


def records(h, ps):
    read, faults, recs, last, seen = {}, [], [], collections.Counter(), collections.Counter()
    for key in h['both']:
        read[key] = [scan(*x, h['heads'][key], key in h['margins']) for x in h['books'][key]]
        seen.update(letters(w) for s in read[key] for w in tidy(s[1]).split(' '))
    for o in ps:
        key = o['book']
        if key not in read:
            drops = [NOTES] * (key in h['notes']) + [MARKS] * (key in h['marks']) + h['leave'][key]
            read[key] = [scan(*x, h['heads'][key], key in h['margins'], drops) for x in h['books'][key]]
        try:
            spelt = [plain] * (key in h['plain']) + [small] * (key in h['small'])
            text, at, start = passage(o, read[key], last[key], h['mends'][key], spelt,
                                      arabic if key in h['arabic'] else str, seen if key in h['both'] else None)
        except LookupError as e:
            faults.append(str(e))
            continue
        if start is not None:
            last[key] = start
        if o['place'] not in h['places']:
            faults.append(f'{o["date"]} {o["label"][:50]}: no place {o["place"]}')
            continue
        lon, lat, near, mc = h['places'][o['place']]
        y, m, d, words = dated(o['date'])
        when = o['when'] or words or (f'under the year {y}' if key in h['under'] else '')
        p0, p1 = min(a[0][1] for a in at), max(a[1][1] for a in at)
        shown = roman if key in h['roman'] else str
        p = f'p. {shown(p0)}' if p0 == p1 else f'pp. {shown(p0)}–{shown(p1)}'
        if h['books'][key][0][2] is None:
            p = at[0][0][2]
        said = f'; here in our own words: {text}' if o['own'] else f': “{text}”'
        told = ' '.join([h['told'][key].format(p=p) + (f', {when}' if when else '') + said] + o['note'])
        item, leaf = h['books'][key][0][0], at[0][0][2] if at[0][3] is read[key][0] else None
        src = f'https://archive.org/details/{item}/page/n{leaf}'
        if h['books'][key][0][2] is None:
            src = f'https://archive.org/stream/{item}/{h["books"][key][0][1]}'
        elif leaf is None:
            leaf = next(p0 + shift for a, b, shift in h['books'][key][0][2] if a <= p0 <= b)
            src = f'https://archive.org/details/{item}/page/n{leaf}'
        r = {'y': y}
        if m and d:
            r.update(m=m, dd=d)
        elif m:
            r.update(m=m)
        r.update(l=o['label'], t=o['t'], src=src, srcn=h['cited'][key].format(p=p), ds='public domain', d=told,
                 lo=lon, la=lat)
        if near or o['near']:
            r['ap'] = 1
        if o['about']:
            r['ya'] = 1
        if mc:
            r['mc'] = mc
        recs.append((r, min(a[2] for a in at), text))
    if faults:
        raise SystemExit('\n'.join(faults) + f'\n{len(faults)} faults')
    return recs


def main():
    name = next(a for a in sys.argv[1:] if a[0] != '-')
    path = name if name.endswith('.txt') else os.path.join(TOOLS, 'curated', 'annals', name + '.txt')
    with open(path, encoding='utf-8') as f:
        text = f.read()
    name = os.path.splitext(os.path.basename(path))[0]
    i = text.index('\n@') + 1
    h, ps = head_of(text[:i]), picks_of(text[i:])
    recs = records(h, ps)
    if '--read' in sys.argv:
        known = set()
        if os.environ.get('LEXICON'):
            with open(os.environ['LEXICON'], encoding='utf-8') as f:
                known = set(json.load(f))
        for r, x, q in recs:
            odd = [w for w in re.findall(r"\b[a-z]{2,}\b", q) if known and w not in known]
            log(r['y'], r.get('m', ''), r.get('dd', ''), f'[{x:.2f}]', r['l'], '|', q,
                '| ??? ' + ' '.join(odd) if odd else '')
    write([r for r, _, _ in recs], h['ids'], h['source'], name + '.json')


if __name__ == '__main__':
    main()
