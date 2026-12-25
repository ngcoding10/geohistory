#!/usr/bin/env python3
"""The dates that the lines of timelines begin with, read in full.

tools/city_timelines.py and tools/country_years.py take the year of a line ("1598–1600 – The Damned Crew is at
large"), and its month and day in the usual forms. When they made the files of tools/curated/added they put a line
with a span of years at the last of them, or left a piece of the span or the day in the text ("1041: Anushtakin is
the governor", "15 Dec – Battle of Tricamarum", "? – The White Tower is completed"). This puts both right in memory
whenever tools/event_patch.py reads the files; they stay as written:

  - a line listed in tools/curated/line_spans.json stands at the first year of its span and ends in the last (found
    by comparing every record with its line in the article), and what the text kept of the span goes;
  - a day or a month at the beginning of the text gives the date; where it names two ("17 August to 22 September"),
    both are kept in brackets at the end;
  - a question mark or a star at the beginning goes.

    from line_dates import mend          mend(records, files) changes the records and returns what it changed
    python3 tools/line_dates.py          says what it would change
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOOLS, log   # noqa: E402
from topic_years import MONTHS, label_of   # noqa: E402

FILES = ('city_timelines', 'country_years')
MON = r'(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?|' \
      r'Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\b\.?'
DAY = r'\d{1,2}(?:st|nd|rd|th)?(?![\d\w])'
TO = r'(?:\s*[–—-]\s*|\s+(?:to|until|and|or)\s+|,\s+)'
END = r'(?P<end>\s*[:;–—-]\s*|[.,]\s+|\s+(?=[A-Z“"\'‘]))'      # what parts the date from the text
FORMS = [re.compile(p + END, re.I if n < 5 else 0) for n, p in enumerate((
    rf'(?P<d>{DAY})\s+(?P<m>{MON})(?:,?\s+(?P<y>\d{{3,4}}))?'
    rf'(?P<to>(?:{TO}(?:{DAY}\s+{MON}|{MON}\s+{DAY}))+(?:,?\s+(?P<y2>\d{{3,4}}))?)?',
    rf'(?P<d>{DAY})(?P<to>{TO}{DAY})\s+(?P<m>{MON})(?:,?\s+(?P<y>\d{{3,4}}))?',
    rf'(?P<m>{MON})\s+(?P<d>{DAY})(?P<to>{TO}{DAY}|{TO}{MON}\s+{DAY})?(?:,?\s+(?P<y>\d{{3,4}}))?',
))]
MONTH = re.compile(rf'(?P<m>{MON})(?P<to>(?:{TO}{MON})+)?\s*[:;,–—-]\s+', re.I)
MARK = re.compile(r'(?:\?\s*[–—:-]|\*+)\s*')
NAMED = re.compile(r'2 June Movement|6th October Bridge|7 October Stadium|October, Lenin')      # no dates
MORE = re.compile(rf'(?:onwards?\b|to\s|{DAY}\s*(?:{MON}|[:;,–—-])|{MON}\s*[:;,–—-])', re.I)     # read by hand


def spans():
    p = os.path.join(TOOLS, 'curated', 'line_spans.json')
    return json.load(open(p, encoding='utf-8'))['spans'] if os.path.exists(p) else {}


def left(text, y, y2):
    """The text without the piece of the span y–y2 that it begins with ("1041: …", "1868 to 1869 – …", "17 …"); the
    years of a name stay ("2015-16 New Year's Eve …")."""
    last = rf'(?:{y2}|{y2 % 100:02d})(?!\d)(?:\s*C\.)?(?:\s*(?:CE|AD|AC)\b)?'
    m = re.match(rf'{y}\s*(?:[–—-]\s*{last}\s*[:;–—-]\s+|to\s+{last}(?:\s*[:;–—-]\s*|\s+))|'
                 rf'{last}(?:\s*[:;–—-]\s*|[.,]?\s+)', text)
    return text[m.end():] if m and len(text[m.end():].split()) > 1 else text


def month(name):
    return next(n for n, m in enumerate(MONTHS, 1) if m.startswith(name.lower().rstrip('.')[:3]))


def whole(words):
    """A date in full words, for the brackets at the end: "Apr–Aug" is "April to August"."""
    t = re.sub(MON, lambda m: MONTHS[month(m[0]) - 1].capitalize(), words, flags=re.I)
    t = re.sub(r'(?<=\d)(?:st|nd|rd|th)\b', '', t)
    return re.sub(r'\s*[–—-]\s*', ' to ', t).strip(' ,:;')


def read(text, year, dated):
    """What the beginning of a text tells: ({field: value}, the text without it, the words for its label), or None."""
    m = MARK.match(text)
    if m:
        more = read(text[m.end():], year, dated)
        return more or ({}, text[m.end():], text[m.end():])
    if dated or NAMED.match(text):
        return None
    for rx in FORMS:
        m = rx.match(text)
        if m:
            g = m.groupdict()
            if (g.get('y') and int(g['y']) != year) or (g.get('y2') and int(g['y2']) != year) or \
                    not 1 <= int(re.match(r'\d+', g['d'])[0]) <= 31:
                return None         # read by hand
            rest = text[m.end():]
            if MORE.match(rest):
                return None
            rest = re.sub(r'^[|?]\s*(?:[–—:-]\s*)?', '', rest)
            bare = rest
            if g.get('to'):
                rest = rest.rstrip('.') + ' (' + whole(re.sub(r'\s+\d{3,4}\b', '', text[:m.start('end')])) + ').'
            return {'m': month(g['m']), 'dd': int(re.match(r'\d+', g['d'])[0])}, rest, bare
    m = MONTH.match(text)
    if m:
        rest = text[m.end():]
        if MORE.match(rest):
            return None
        bare = rest
        if m['to']:
            rest = rest.rstrip('.') + ' (' + whole(m['m'] + m['to']) + ').'
        return {'m': month(m['m'])}, rest, bare
    return None


def mend(recs, files):
    out, table = [], spans()
    for e, f in zip(recs, files):
        if not f.startswith(FILES):
            continue
        was = {k: e.get(k) for k in ('y', 'y2', 'm', 'dd', 'd', 'l')}
        text = rest = e.get('d') or e['l']
        if e['i'] in table:
            e['y'], e['y2'] = table[e['i']]
            rest = left(text, *table[e['i']])
        name, got = rest, read(rest, e['y'], bool(e.get('m')))
        if got and len(got[2].split()) > 1:
            e.update(got[0])
            rest, name = got[1:]
        if rest != text:
            rest, name = rest[0].upper() + rest[1:], name[0].upper() + name[1:]
            town = f' ({e["loc"]})' if e.get('loc') and e['l'].endswith(f' ({e["loc"]})') else ''
            e['l'] = label_of(name).rstrip('.') + town
            if e.get('d'):
                e['d'] = rest
        now = {k: e.get(k) for k in was}
        if now != was:
            out.append((e['i'], {k: (was[k], now[k]) for k in was if was[k] != now[k]}))
    return out


def main():
    d = os.path.join(TOOLS, 'curated', 'added')
    n = 0
    for f in sorted(os.listdir(d)):
        if f.startswith(FILES) and f.endswith('.json'):
            recs = json.load(open(os.path.join(d, f), encoding='utf-8'))['events']
            for i, what in mend(recs, [f] * len(recs)):
                print(i, '; '.join(f'{k}: {a!r} -> {b!r}' for k, (a, b) in what.items()))
                n += 1
    log(f'{n} line(s) with a date read in full')


if __name__ == '__main__':
    main()
