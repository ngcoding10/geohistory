#!/usr/bin/env python3
"""India from 1494 to 1800 after James Burgess, The Chronology of Modern India (Edinburgh, 1913), public domain:
tools/curated/india_chronology.txt becomes tools/curated/added/india.json.

    python3 tools/india_chronology.py [--check] [--out FILE]

The book is a list of dated entries, two or three lines each, in narrow columns with the years in the margin, and its
scan (the page file of the Internet Archive) misreads its names and figures often.  So the entries were taken from
the scan, cut where one tells of two days or two places, read one by one, corrected, and given a type, a place and a
label by hand; the list is the result, and the place to correct it.  Its lines:

    @ Old Goa | IN | 73.912 | 15.502 | 0      a place: country of today, longitude, latitude, and 0 exact, 1 only the
                                              nearest known point, 2 the middle or the capital of a region
    p. 10                                     the printed page of the entries that follow
    1510.11.10 battle {Old Goa} The ...       a date, a type, the place ({~Old Goa}: only near it) and our label;
        The Portuguese retire till ...        then the book's own words, on lines that begin with four spaces.  What
                                              stands in [ ] is ours; "c. " before the date: the year is only likely

--check reads the pages of the scan and lists the entries whose words do not stand on their page, for the misreadings
that are corrected in the list differ from it too: it says how many words of each entry the scan has not.
"""
import collections
import difflib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from annals import TYPES  # noqa: E402
from ethiopia import leaves, letters, log, write  # noqa: E402

TOOLS = os.path.dirname(os.path.abspath(__file__))
ITEM, PAGES, SHIFT = 'chronologyofmode00burguoft', 'chronologyofmode00burguoft_djvu.xml', 11
SOURCE = ('James Burgess, The Chronology of Modern India for Four Hundred Years from the Close of the Fifteenth '
          'Century, A.D. 1494–1894 (Edinburgh, 1913); public domain, scanned by the Internet Archive, as '
          'tools/india_chronology.py reads it from tools/curated/india_chronology.txt')
ENTRY = re.compile(r'(c\. )?(\d{4})(?:\.(\d\d?)(?:\.(\d\d?))?)? ([a-z]+) \{(~?)([^}]+)\} (.+)')


def entries():
    """The entries of the list: dicts with page, date, type, place, label and text."""
    places, out, page, last = {}, [], None, None
    with open(os.path.join(TOOLS, 'curated', 'india_chronology.txt'), encoding='utf-8') as f:
        lines = f.read().split('\n')
    for n, line in enumerate(lines, 1):
        if line.startswith('    ') and last:
            last['text'] += (' ' if last['text'] else '') + line.strip()
        elif not line.strip() or line[0] == '#':
            continue
        elif line[0] == '@':
            name, cc, lon, lat, flag = (x.strip() for x in line[1:].split('|'))
            places[name] = (float(lon), float(lat), cc if cc != '-' else None, int(flag))
        elif re.fullmatch(r'p\. \d+', line):
            page = int(line[3:])
        else:
            m = ENTRY.fullmatch(line)
            if not m or m[5] not in TYPES or m[7] not in places:
                raise SystemExit(f'line {n}: {line}')
            last = {'about': bool(m[1]), 'y': int(m[2]), 'm': m[3] and int(m[3]), 'dd': m[4] and int(m[4]), 't': m[5],
                    'near': bool(m[6]), 'place': m[7], 'label': m[8], 'page': page, 'text': ''}
            out.append(last)
    return places, out


def record(places, e):
    lon, lat, cc, flag = places[e['place']]
    r = {'y': e['y'], **{k: e[k] for k in ('m', 'dd') if e[k]}, 'l': e['label'], 't': e['t']}
    end = '' if e['text'][-1] in '.!?…' or e['text'][-2:] in ('.’', '.)') else '.'
    r.update(src=f'https://archive.org/details/{ITEM}/page/n{e["page"] + SHIFT}',
             srcn=f'J. Burgess, The Chronology of Modern India (1913), p. {e["page"]}', ds='public domain',
             d=f'Told by James Burgess in his Chronology of Modern India (1913, p. {e["page"]}): “{e["text"]}{end}”',
             lo=lon, la=lat, loc=e['place'])
    if flag == 2:
        r['mi'] = 1
    elif flag or e['near']:
        r['ap'] = 1
    if e['about']:
        r['ya'] = 1
    if cc:
        r['mc'] = cc
    return r


def check(out):
    """How many words of each entry the scan of its page (or of the next one) does not have, even nearly."""
    words = {}
    for no, _, page in leaves(ITEM, PAGES, [(1, 300, SHIFT)]):
        words[no] = {letters(w) for w in re.findall(r'<WORD [^>]*>(.*?)</WORD>', page)} - {''}
    n = collections.Counter()
    for e in out:
        there = words[e['page']] | words.get(e['page'] + 1, set())
        mine = [w for w in map(letters, re.sub(r'\[.*?\]', ' ', e['text']).split()) if len(w) > 3]
        gone = [w for w in mine if w not in there and not difflib.get_close_matches(w, there, 1, 0.75)]
        n[len(gone)] += 1
        if len(gone) > 2 or mine and len(gone) / len(mine) > 0.2:
            log(e['page'], e['y'], e['label'], '|', ' '.join(gone))
    log('words of an entry that the scan has not:', sorted(n.items()))


def main():
    places, out = entries()
    idle = sorted(set(places) - {e['place'] for e in out})
    if idle:
        log('places not used:', ', '.join(idle))
    if '--check' in sys.argv:
        return check(out)
    write([record(places, e) for e in out], 'tp1bi', SOURCE, 'india.json')


if __name__ == '__main__':
    main()
