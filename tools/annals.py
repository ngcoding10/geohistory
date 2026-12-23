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
    head C Chronological table                a running head, left out of the text (several lines for several heads)
    told C Told in ... (1820, {p})            how the text of a record begins; {p} is the page
    cited C J. Crawfurd, ... (1820), {p}      the source's name
    under C                                   year entries: "under the year 1514" stands in the text by itself
    place Malacca = 102.25 2.2 MY             a place: its name in the picks, longitude, latitude, country of today;
                                              "~" before the name: only the nearest known point, or a region's middle

A pick:

    @C 1514 | culture | Malacca               the book, the date, the type and the place ("~" before the place: near)
    Ninachetuen burns himself on a pyre       the label, ours
    "Ninachetuan, a Pagan .. the Portuguese"  the passage, taken from the scan from the first words to the last; "…"
                                              leaves something out, at the end too; "//" only leaps a footnote or
                                              the like. Or in “ ”: our own English of it
    ! bums > burns                            what the scan reads wrongly, or an old name now felt as an insult
    = words of the book                       (for a passage in “ ”) the words that must stand on the page
    % words for the date                      (%~: the source gives no year, and ours is only a likely one)
    ~ note                                    our note

A date is a year (minus: BC), year-month or year-month-day; "o" before it: a day of the English calendar before
September 1752, turned into ours (Gregorian from 15 October 1582 on).  A line that begins with four spaces goes on
from the one before.  The words must stand on the scanned pages, letters compared without accents, spaces and signs;
the tool stops where they are not found, and the page found is the page cited.  --read prints each text as it will
stand, with the words our texts do not know, for proof-reading.
"""
import collections
import datetime
import difflib
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ethiopia import find, indexed, leaves, letters, log, running_head, write  # noqa: E402

TOOLS = os.path.dirname(os.path.abspath(__file__))
MONTHS = ('January February March April May June July August September October November December').split()
MONTH = '(?:' + '|'.join(MONTHS) + ')'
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
         'told': {}, 'cited': {}, 'under': set(), 'places': {}}
    for line in joined(text):
        kind, _, rest = line.partition(' ')
        if kind in ('ids', 'source'):
            h[kind] = rest.strip()
        elif kind in ('book', 'also'):
            key, item, name, spans = rest.split()
            found = [re.fullmatch(r'(\d+)-(\d+)([+-]\d+)', s) for s in spans.split(',')]
            h['books'][key].append((item, name, [tuple(int(x) for x in m.groups()) for m in found]))
        elif kind == 'head':
            h['heads'][rest[0]].append(letters(rest[2:]))
        elif kind in ('told', 'cited'):
            h[kind][rest[0]] = rest[2:].strip()
        elif kind == 'under':
            h['under'].add(rest.strip())
        elif kind == 'place':
            name, _, at = rest.partition(' = ')
            lon, lat, *mc = at.split()
            h['places'][name.strip().lstrip('~')] = (float(lon), float(lat), name.strip()[0] == '~',
                                                     mc[0] if mc and mc[0] != '-' else None)
        elif line[0] != '#':
            raise SystemExit(f'unknown line in the head: {line[:70]}')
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
                o[{'=': 'find', '~': 'note'}[x[0]]].append(x[2:])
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
def page_lines(page, heads):
    """The lines of a page without its running head, its number and the printer's marks."""
    lines = [html.unescape(' '.join(re.findall(r'<WORD[^>]*>(.*?)</WORD>', x, re.S)))
             for x in re.findall(r'<LINE[^>]*>(.*?)</LINE>', page, re.S)]
    lines = [x for x in lines if x.strip()]
    for _ in range(3):
        if lines and (len(letters(lines[0])) < 3 or running_head(lines[0], heads)):
            lines = lines[1:]
    while lines and (len(letters(lines[-1])) < 3 or re.fullmatch(r'(?i)\W*vol[. ]+\w{1,4}\W*(\w \w)?\W*', lines[-1])):
        lines = lines[:-1]
    return lines


def scan(item, name, spans, heads):
    """A scan: ethiopia.indexed() of its letters, its text, and the place in the text of each letter."""
    found, raw, at = [], [], []
    for no, leaf, page in sorted(leaves(item, name, spans), key=lambda x: x[:2]):
        text = '\n'.join(page_lines(page, heads)) + '\n'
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
    x = re.sub(r'(\w)[-¬]\s*\n\s*(?=[a-zà-ÿ])', r'\1', x)
    x = re.sub(r'\s+', ' ', x)
    x = re.sub(r'[*^•■§|_~<>{}\\†‡®©]+', '', x)
    x = re.sub(r'\s*(?:[—–]\s*-|-\s*[—–]|[—–]|--+)\s*', '—', x)
    x = x.replace('.—', '. ').replace('“', '‘').replace('”', '’').replace('"', "'")
    x = re.sub(r'\s+([,.;:!?)’])', r'\1', x)
    x = re.sub(r"(?<=\s)' ([^']{1,90}?) ?'(?=[\s,.;:!?)]|$)", r"'\1'", x)       # (' fleet ': the marks stand apart)
    x = re.sub(r"(?<=\s)' (?=\w)", "'", x)
    x = re.sub(r'(?<=[a-z,;:.)])- (?=[A-Za-z])', ' ', x)                         # (the number of a footnote)
    return figures(re.sub(r'\s+', ' ', x).strip())


def passage(o, scans, after):
    """The text of a pick, its pages and likeness, and where it begins; looked for from `after` on."""
    parts, places, start = [], [], None
    segs, joints = (o['find'], []) if o['own'] else (re.split(r'…|//', o['q']), re.findall(r'…|//', o['q']))
    for seg in segs[:-1] if o['q'].endswith('…') and not o['own'] else segs:
        first, dots, last = seg.strip().partition(' .. ')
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
        raw, at = s[1], s[2]
        begin, end = at[i], at[k - 1] + 1
        while begin and raw[begin - 1].isalnum():
            begin -= 1
        while end < len(raw) and raw[end].isalnum():      # (whole words, whatever the scan makes of them)
            end += 1
        if re.search(r'\d\W*$', last or first):           # (a number at the end, which has no letters to look for)
            m = re.match(r'[\s(,]*[\dIlOoi][\dIlOoiS ]{0,5}(?:,\d{3})*\b', raw[end:end + 20])
            end += m.end() if m else 0
        while end < len(raw) and raw[end] in '.,;!?)’”':
            end += 1
        parts.append(tidy(raw[begin:end]))
        marks = s[0][2]
        places.append(([m for m in marks if m[0] <= i][-1], [m for m in marks if m[0] < max(k, i + 1)][-1], r, s))
        if s is scans[0]:
            after = i
            start = i if start is None else start
    text = o['q'] if o['own'] else parts[0]
    for joint, x in zip(joints, parts[1:] + ['']):
        text += (' … ' if joint == '…' else ' ') + x if not o['own'] else ''
    text = text.strip()
    for a, b in o['fix']:
        if a not in text:
            raise LookupError(f'{o["date"]} {o["label"][:50]}: nothing to correct: {a} | in: {text}')
        text = text.replace(a, b)
    if not o['own']:
        cut = text.endswith('…')
        text = text.rstrip(' ,;:…-—')
        text = text[0].upper() + text[1:] + (' …' if cut else '' if re.search(r"[.!?]['’)]?$", text) else '.')
    return text, places, start


def records(h, ps):
    read, faults, recs, last = {}, [], [], collections.Counter()
    for o in ps:
        key = o['book']
        if key not in read:
            read[key] = [scan(*x, h['heads'][key]) for x in h['books'][key]]
        try:
            text, at, start = passage(o, read[key], last[key])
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
        p = f'p. {p0}' if p0 == p1 else f'pp. {p0}–{p1}'
        told = ' '.join([h['told'][key].format(p=p) + (f', {when}' if when else '') + f': “{text}”'] + o['note'])
        item, leaf = h['books'][key][0][0], at[0][0][2] if at[0][3] is read[key][0] else None
        if leaf is None:
            leaf = next(p0 + shift for a, b, shift in h['books'][key][0][2] if a <= p0 <= b)
        r = {'y': y}
        if m and d:
            r.update(m=m, dd=d)
        elif m:
            r.update(m=m)
        r.update(l=o['label'], t=o['t'], src=f'https://archive.org/details/{item}/page/n{leaf}',
                 srcn=h['cited'][key].format(p=p), ds='public domain', d=told, lo=lon, la=lat)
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
    with open(os.path.join(TOOLS, 'curated', 'annals', name + '.txt'), encoding='utf-8') as f:
        text = f.read()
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
