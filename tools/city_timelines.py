#!/usr/bin/env python3
"""Records from Wikipedia's "Timeline of <city>" articles: each dated line of the article, at the city's point.

    python3 tools/city_timelines.py PAGES_DIR OUT.json --data data [--topics tools/curated/added/topic_pages.json]...
                                    [--report]

PAGES_DIR holds the articles as tools/context/fetch_pages.py saves them (tl_<city>.raw and .meta.json, the address
read in "final"), or as tools/wiki_dump.py writes them from the Wikipedia dump (the title in "title", the revision
read in "final"; a page of the dump goes in only when its categories make it a city's timeline, "Timelines of
cities in India", and the city's point is in that country). A line goes in when its year is told ("1955 – The
Village Voice newspaper begins publication", or a line under a year: "1950" / "May 25: Brooklyn-Battery Tunnel
opens"), with the day where the line gives one.
It is placed at the city: the point our own events already give the city's name ("Chicago"; a US town only as
"Portland, Maine", the name with its state); a city our events do not have yet is read in POINTS_FILE
({"Dallas": [lon, lat, "US"]}, each from a fetched page) or else left out. Left out: population counts, lines of
fewer than four words, a decade or a "c." year, a year after this one, and a line whose article, text or words
are already among our events (or the year-page records of --topics) in that year.

Each record is typed from its words (an epidemic, a fire or a crash, a killing, a founding or an opening, an
election, …) and its topics are those tools/topics.py reads in it. Its id is 'tpc' + year + a hash of the city and
the line, so it stays the same while the line does; tools/event_patch.py removes one the file no longer has.
"""
import datetime
import hashlib
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import topic_years as T          # noqa: E402  the page reader, dates, the gazetteer and the duplicate checks
import topics as TOP             # noqa: E402  the topic words

POINTS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'curated', 'city_points.json')

YEAR_LINE = re.compile(r'^(?P<y>1\d{3}|20\d{2}|[5-9]\d{2})(?!s)(?:\s*\([^)]*\))?\s*(?:[–—:-]|—)\s*(?P<rest>.+)$')
# a span of years: "1598–1600 – The Damned Crew …", "1773-81 A new bridge …"; not "1941 – 11 April: …"
SPAN_LINE = re.compile(r'^(?P<y>1\d{3}|20\d{2}|[5-9]\d{2})(?:\s*(?:CE|AD))?(?P<dash>\s*[–—‒−-]\s*)'
                       r'(?P<y2>\d{4}|\d{3}|\d{2})(?!\d)(?:\s*(?:C\.\s*)?(?:CE|AD)\b)?'
                       r'(?P<end>\s*[–—:;,.-]\s+|\s+(?=[A-Z“"\'‘])|\s*$)(?P<rest>.*)$')
DAY_FIRST = re.compile(r'(?:\d{1,2}\s+)?(?:%s)\b' % '|'.join(T.MONTHS), re.I)
# "1000–800 BCE – Celtic tribes settle …" is no line of AD 1000
BC_LINE = re.compile(r'^\d{1,4}\s*(?:[–—‒−-]\s*\d{1,4}\s*)?(?:BCE?\b|B\.\s?C\.)')
YEAR_ONLY = re.compile(r'^(?P<y>1\d{3}|20\d{2}|[5-9]\d{2})(?:\s*\([^)]*\))?\s*[.:]?\s*$')
# timelines of a city (or a borough of one) that no "Timelines of cities in …" category holds ("Timelines of
# Brussels", "Timelines of New York City", "History of Surat")
TOWNS_TOO = {'Brussels', 'Brooklyn', 'Queens', 'Staten Island', 'Surat'}
YEAR_SP = re.compile(r'^(?P<y>1\d{3}|20\d{2})\s+(?P<rest>[A-Z][a-z].+)$')     # "1824 Oxley discovers Parsons …"
SKIP_LINE = re.compile(r'^(?:population|census|pop\.)\b|^the city(?:\'s)? population (?:is|was|reaches)', re.I)

KINDS = [
    ('economy', r'(?:stock market|wall street) crash|panic of \d{4}|financial panic'),
    ('epidemic', r'epidemic|pandemic|cholera|yellow fever|smallpox|plague|influenza|outbreak'),
    ('revolt', r'insurrection|uprising|revolt|rebellion|barricades|insurgents?|revolution (?:begins|breaks out)'),
    ('violence', r'riots?|murder(?:s|ed)?|massacre|bomb(?:s|ing|ed)?|shooting|shots|shot (?:dead|and killed)|'
                 r'assassinat\w*|'
                 r'lynch(?:ed|ing|ings)|lynch mob|terrorist'),
    ('disaster', r'burn(?:ed|s|t)? down|fires?(?! (?:department|station|company|companies|engine|insurance|brigade|wardens?|house|'
                 r'commissioner|chief|fighters?|shots))|blaze|flood(?:s|ing)?|earthquake|hurricane|tornado|storm|blizzard|crash(?:es)?|'
                 r'derail\w*|collapse[sd]?|explosion|shipwreck|sinks|famine'),
    ('war', r'siege|besieged|invade[sd]|occupied by|captured by|battle of'),
    ('religion', r'church|cathedral|synagogue|mosque|temple|diocese|archdiocese|bishop|congregation|parish|'
                 r'monastery|convent|abbey'),
    ('founding', r'founded|established|opens|opened|built|incorporated|begins publication|in business|formed|'
                 r'organized|chartered|constructed|completed|inaugurated|dedicated|launched|created|erected'),
    ('politics', r'elected|mayor|governor|appointed|council|election|annexed|charter|law|ordinance|act|'
                 r'parliament|municipal|vote[sd]?|referendum|capital'),
    ('economy', r'strikes?|bank|(?<!in )exchange|stock|railway|railroad|subway|metro|tram\w*|streetcar|bridge|tunnel|'
                r'harbou?r|port|canal|airport|company|factory|market|trade|industry|department store'),
]
KIND_RX = [(k, re.compile(r'\b(?:' + rx + r')\b', re.I)) for k, rx in KINDS]
CULTURE = {'music', 'stage', 'screen', 'books', 'art'}


def topics_of(text):
    out = []
    for k in TOP.TOPICS:
        if TOP.E[k].search(text) and not (k in TOP.NOT and TOP.NOT[k].search(text)):
            out.append(k)
    return out


def kind_of(text, gs):
    for k, rx in KIND_RX[:6]:      # a crash of the market, an epidemic, a revolt, a killing, a disaster, a siege
        if rx.search(text):
            return k
    if 'sport' in gs:
        return 'other'
    if CULTURE & set(gs):
        return 'culture'
    if 'science' in gs:
        return 'invention'
    for k, rx in KIND_RX[6:]:
        if rx.search(text):
            return k
    return 'other'


def lines_of(raw):
    """Each item of the page with its text; a table's cell that holds a whole list ("Roman Empire – * 6 CE: … * 86:
    …", as the dump's table rows read) gives each of its dated lines."""
    for it in T.extract(raw):
        text = T.clean(it['text'])
        if re.search(r'(?:^|\s)\*\s+\d{1,4}\b', text):
            for piece in re.split(r'(?:^|\s)\*\s+', text)[1:]:
                m = re.match(r'^(\d{3,4})(?:\s*(?:CE|AD))?\s*:\s*(.+)$', piece.strip())
                if m:
                    yield dict(it, parent=None), m.group(1) + ' – ' + m.group(2)
            continue
        yield it, text


def span_of(text):
    """(first year, last year, text) of a line that begins with a span of years, or None. The last year may be told
    short ("1773-81"): then the dash has no spaces, or a dash or colon parts the span from the text, so that
    "1964 – 24 Hours …" and "1912 – 14 – 15 April – …" are no spans."""
    m = SPAN_LINE.match(text)
    if not m:
        return None
    y, short = int(m.group('y')), m.group('y2')
    if len(short) == 2 and m.group('dash') != m.group('dash').strip() and \
            (not m.group('end').strip() or DAY_FIRST.match(m.group('rest'))):
        return None
    y2 = int(m.group('y')[:-2] + short) if len(short) == 2 else int(short)
    return (y, y2, m.group('rest')) if y < y2 <= min(y + 900, datetime.date.today().year) else None


def city_point(city, G, points):
    if city in points:
        lo, la, iso = points[city]
        return lo, la, iso
    e = {'d': city}
    if T.place(e, [], G, [city]) == 'place' and (',' not in city or e.get('loc') == city or
                                                 e.get('loc') == city.split(',')[0]):
        return e['lo'], e['la'], e['mc']
    return None


def main():
    args = [a for i, a in enumerate(sys.argv[1:])
            if not a.startswith('--') and sys.argv[i] not in ('--data', '--topics')]
    pages, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    G = T.gazetteer(data)
    report = '--report' in sys.argv
    points = json.load(open(POINTS_FILE, encoding='utf-8')) if os.path.exists(POINTS_FILE) else {}
    # the year-page records (tools/topic_years.py): the same line is not put in twice
    theirs = set()
    tops = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == '--topics']    # given once a file
    for tp in tops:
        for e in json.load(open(tp, encoding='utf-8'))['events']:
            theirs.add((e['y'], T.norm(e['d'])))
            G[5].setdefault(e['y'], []).append(T.content_words(e['d'] + ' ' + e['l']))
    this_year = datetime.date.today().year
    recs, seen, unplaced, per = [], set(), [], {}
    not_city, elsewhere = [], []
    for f in sorted(os.listdir(pages)):
        if not f.endswith('.meta.json'):
            continue
        meta = json.load(open(os.path.join(pages, f), encoding='utf-8'))
        if meta.get('status') != 200:
            continue
        name = f[:-len('.meta.json')]
        src = meta.get('final') or meta['url']
        # a page read from the dump (tools/wiki_dump.py) gives its title; its 'final' is the revision read
        title = meta.get('title') or urllib.parse.unquote(src.rsplit('/', 1)[1]).replace('_', ' ')
        if not title.startswith('Timeline of '):
            continue
        city = re.sub(r' history$', '', title[len('Timeline of '):])
        cats = meta.get('cats')
        if cats is not None:
            # a page from the dump: a city's timeline only ("Timelines of cities in India"), and the point found
            # must be in the country its categories give (not a town of the same name elsewhere)
            if not any(c.startswith('Timelines of cities in ') or c in ('Timelines of capitals', 'Megacity timelines')
                       for c in cats) and city not in TOWNS_TOO:
                not_city.append(city)
                continue
        pt = city_point(city, G, points)
        if pt is None:
            unplaced.append(city)
            continue
        if cats:
            isos = set()
            for c in cats:
                if c.startswith('Timelines of cities in '):
                    x = c[len('Timelines of cities in '):]
                    x = x if x in G[1] or x in G[3] else re.sub(r'^the ', '', x)
                    if x in G[3]:
                        isos.add('US')
                    elif x in G[1]:
                        isos.add(G[1][x])
                    elif 'the ' + x in G[1]:
                        isos.add(G[1]['the ' + x])
            if isos and pt[2] not in isos:
                elsewhere.append(f'{city} ({pt[2]}, not {"/".join(sorted(isos))})')
                continue
        short = city if city.endswith('D.C.') else city.split(',')[0]
        raw = open(os.path.join(pages, name + '.raw'), encoding='utf-8', errors='replace').read()
        n = 0
        for it, text in lines_of(raw):
            heads = it['heads']
            if any(T.SKIP_SEC.search(v) for v in heads.values()):
                continue
            if BC_LINE.match(text):
                continue
            m, y2, sp = YEAR_LINE.match(text) or YEAR_SP.match(text), None, span_of(text)
            if sp:                      # it stands at the first year of its span, and y2 is the last
                year, y2, body = sp
            elif m:
                year, body = int(m.group('y')), m.group('rest')
            elif it['parent']:
                par = T.clean(it['parent'])
                pm, sp = YEAR_LINE.match(par) or YEAR_ONLY.match(par), span_of(par)
                if not pm:
                    continue
                year, body = int(pm.group('y')), text
                y2 = sp[1] if sp else None
            else:
                continue
            if year > this_year or re.match(r'c\.\s', text):
                continue
            dt = T.date_of(body, None)
            mo, dd = (dt[0], dt[1]) if dt else (None, 0)
            if dt:
                body = dt[2]
            body = T.clean(body).strip(' –—-:;')
            m2 = re.match(r'^(1\d{3}|20\d{2}|[5-9]\d{2})\s*[–—-]\s+(.+)$', body)
            if m2 and not m:            # a nested line that carries its own year ("1362 – Boccaccio …")
                year, y2 = int(m2.group(1)), None
                body = m2.group(2)
            if len(body) > 2 and body[0] in '"“' and body[-1] in '"”':
                body = body[1:-1].strip()
            if not body or SKIP_LINE.search(body) or len(body.split()) < 4 or not re.search(r'[a-z]{3}', body):
                continue
            body = body[0].upper() + body[1:]
            if not body.endswith(('.', '!', '?', '…', '”', '"')):
                body += '.'
            key = (year, T.norm(body))
            if key in seen or key in G[4] or key in theirs:
                continue
            if it['links'] and (year, it['links'][0][0]) in G[4]:
                continue
            if T.same_as_ours(year, body, G):
                continue
            lab = (city, T.norm(T.label_of(body))[:60])
            if (lab, year - 1) in seen or (lab, year + 1) in seen:
                continue                # some timelines repeat an entry under the next year
            seen.add((lab, year))
            seen.add(key)
            gs = topics_of(body)
            label = T.label_of(body)
            if short.lower() not in body.lower():
                label = label.rstrip('.') + ' (' + short + ')'
            rid = 'tpc' + str(year) + '-' + hashlib.sha1((city + '|' + body).encode()).hexdigest()[:8]
            e = {'i': rid, 'l': label, 'y': year, 't': kind_of(body, gs), 's': 2, 'src': src, 'srcn': title,
                 'uv': 1, 'wx': 1, 'd': body, 'lo': pt[0], 'la': pt[1], 'mc': pt[2], 'ap': 1, 'loc': short}
            if y2:
                e['y2'] = y2
            if gs:
                e['g'] = gs
            if mo:
                e['m'] = mo
                if dd:
                    e['dd'] = dd
            if report:
                e['_sec'] = ' / '.join(heads[k] for k in sorted(heads))
            recs.append(e)
            n += 1
        per[city] = n
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    doc = {'source': 'Wikipedia (CC BY-SA 4.0): the "Timeline of <city>" articles, as tools/city_timelines.py '
                     'reads them', 'events': recs}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'records;', ', '.join(f'{k} {v}' for k, v in per.items()))
    if unplaced:
        print('no point for:', ', '.join(unplaced))
    if not_city:
        print('not a city\'s timeline:', ', '.join(not_city))
    if elsewhere:
        print('point in another country:', ', '.join(elsewhere))


if __name__ == '__main__':
    main()
