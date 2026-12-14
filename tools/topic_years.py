"""Read Wikipedia's "YEAR in sports", "YEAR in music", "YEAR in film" and like articles (the REST HTML that
tools/context/fetch_pages.py saved) and write the dated entries of their lists as events for
tools/curated/added/ (put into the data by tools/event_patch.py).

usage: python3 -I tools/topic_years.py PAGES_DIR OUT.json --data DATA_DIR [--report]

PAGES_DIR holds NAME.raw / NAME.meta.json pairs, NAME being TOPIC_YEAR (sports_1966, music_1791, ...). The pages are
untrusted input: run this with python3 -I, from a directory that holds no Python files.

What goes in:
  - a list item (not in a table, a navbox or a reference list) in a section that is not about births, deaths,
    releases, awards, references or the like;
  - its text begins with a date ("March 5 –", "5 March:", "March 5–7:", "May 29 – June 1:") or it sits under a
    month heading and begins with a day; an item with no date goes in only in an "Events" section and with a month
    heading, never with the year alone;
  - its text is a sentence of at least five words.
Each becomes a record like those of the year articles (build_events.py): 'd' is the item's own text (Wikipedia,
CC BY-SA), 'wx' 1, 'uv' 1 (the date is the article's, not checked in Wikidata), 'src' the article, 'srcn' its
title, 'g' the topic. The label is the text cut at the first clause.

Where: the item's place is read from its text ("at Wembley Stadium in London", "in Augusta, Georgia") and its links,
and looked up among the places our own events already have (data/events, 'loc'; tools/topic_years.py does not
fetch). A place not found leaves the record at the centre of the country named
('mi' 1, as the build does), or out of the map if none is named.
"""
import html
import html.parser
import json
import os
import re
import sys
import hashlib

TOPIC_OF = {'sports': 'sport', 'music': 'music', 'film': 'screen', 'television': 'screen', 'theatre': 'stage',
            'literature': 'books', 'art': 'art', 'science': 'science'}
TYPE_OF = {'sport': 'other', 'music': 'culture', 'screen': 'culture', 'stage': 'culture', 'books': 'culture',
           'art': 'culture', 'science': 'invention'}
TITLE_OF = {'sports': '{} in sports', 'music': '{} in music', 'film': '{} in film', 'television': '{} in television',
            'theatre': '{} in theatre', 'literature': '{} in literature', 'art': '{} in art', 'science': '{} in science'}
MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october',
          'november', 'december']
MON = '(' + '|'.join(m.capitalize() for m in MONTHS) + ')'
SKIP_SEC = re.compile(r'birth|death|died|obituar|reference|see also|external link|further reading|^notes$|^sources$|'
                      r'bibliograph|footnote|citation', re.I)
EVENT_SEC = re.compile(r'^(events|other events|notable events|events and achievements)$', re.I)
SKIP_TAGS = {'table', 'style', 'script', 'sup', 'figure', 'figcaption'}


class Page(html.parser.HTMLParser):
    """List items of an article, each with the headings it is under, its text and its links."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.heads = {}          # level -> heading text
        self.in_head = None
        self.head_txt = []
        self.skip = 0            # inside a table, a navbox, a reference list
        self.skip_stack = []
        self.li = []             # open list items: [text parts, links, depth]
        self.items = []
        self.link = None
        self.depth = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get('class') or ''
        if tag in ('h2', 'h3', 'h4'):
            self.in_head, self.head_txt = int(tag[1]), []
            return
        skip = tag in SKIP_TAGS or any(c in cls for c in ('navbox', 'reflist', 'references', 'mw-references',
                                                         'hatnote', 'gallery', 'thumb', 'infobox', 'metadata',
                                                         'mw-ref', 'sidebar', 'portal', 'noprint'))
        if tag in ('div', 'table', 'ol', 'ul', 'section', 'span', 'sup', 'style', 'script', 'figure', 'figcaption',
                   'li', 'a', 'b', 'i', 'p', 'dl', 'dd', 'dt', 'small', 'abbr', 'cite', 'link', 'meta', 'img', 'br'):
            pass
        if tag not in ('link', 'meta', 'img', 'br', 'wbr', 'hr', 'input', 'source', 'track', 'area', 'col'):
            self.skip_stack.append(skip)
            if skip:
                self.skip += 1
        if self.skip:
            return
        if tag == 'li':
            self.li.append([[], [], len(self.li)])
        elif tag == 'a' and self.li:
            href = a.get('href') or ''
            m = re.match(r'\./([^#?]+)$', href)
            if m and ':' not in m.group(1):
                self.link = [html.unescape(m.group(1)).replace('_', ' '), []]

    def handle_endtag(self, tag):
        if tag in ('h2', 'h3', 'h4') and self.in_head:
            lvl = self.in_head
            self.heads = {k: v for k, v in self.heads.items() if k < lvl}
            self.heads[lvl] = ' '.join(''.join(self.head_txt).split())
            self.in_head = None
            return
        if tag in ('link', 'meta', 'img', 'br', 'wbr', 'hr', 'input', 'source', 'track', 'area', 'col'):
            return
        was_skip = self.skip_stack.pop() if self.skip_stack else False
        if was_skip:
            self.skip -= 1
            return
        if self.skip:
            return
        if tag == 'a' and self.link and self.li:
            self.li[-1][1].append((self.link[0], ''.join(self.link[1]).strip()))
            self.link = None
        elif tag == 'li' and self.li:
            parts, links, depth = self.li.pop()
            text = ' '.join(''.join(parts).split())
            if self.li and depth > 0:
                # a nested item: its parent's text (a date line) goes before it
                parent = ' '.join(''.join(self.li[-1][0]).split())
                self.items.append({'heads': dict(self.heads), 'text': text, 'parent': parent, 'links': links})
            else:
                self.items.append({'heads': dict(self.heads), 'text': text, 'parent': '', 'links': links})

    def handle_data(self, data):
        if self.in_head:
            self.head_txt.append(data)
            return
        if self.skip or not self.li:
            return
        self.li[-1][0].append(data)
        if self.link is not None:
            self.link[1].append(data)


# the end of a span: "–7", "– June 1", "– 7 June", "– April 12, 2026", "– 18 January 2026"
_END = r'(?:\s*[–-]\s*(?:' + MON + r'\s+\d{1,2}(?:,\s*\d{4})?|\d{1,2}(?:\s+' + MON + r')?(?:,?\s*\d{4})?))?'
_SEP = r'(?:\s*\([^)]*\))?\s*(?:[–:-]|—)\s*(?!\d{1,2}\b)'
DATE_MD = re.compile(r'^(?P<mon>' + MON[1:-1] + r')\s+(?P<day>\d{1,2})' + _END + _SEP + r'(?P<rest>.+)$')
DATE_DM = re.compile(r'^(?P<day>\d{1,2})(?:\s*[–-]\s*\d{1,2})?\s+(?P<mon>' + MON[1:-1] + r')' + _END + _SEP + r'(?P<rest>.+)$')
DAY_ONLY = re.compile(r'^(?P<day>\d{1,2})' + _END + _SEP + r'(?P<rest>.+)$')
MONTH_ONLY = re.compile(r'^(?P<mon>' + MON[1:-1] + r')(?:\s*[–-]\s*' + MON + r')?' + _END + _SEP + r'(?P<rest>.+)$')


HAPPENED = re.compile(r'\b(wins?|won|beats?|beat|defeats?|defeated|dies|died|sets?|broke|breaks|becomes?|became|'
                      r'retains?|retained|clinch(es|ed)?|claims?|claimed|takes?|took|finish(es|ed)|scor(es|ed)|'
                      r'announc(es|ed)|is|was|were|are|has|had|have|holds?|held|opens|opened|clos(es|ed)|'
                      r'premiere[sd]|releas(es|ed)|perform(s|ed)|play(s|ed)|launch(es|ed)|sign(s|ed)|'
                      r'records|recorded)\b'
                      # a winner after the line ("… in Augusta, Georgia – Rory McIlroy")
                      r'|\s–\s(?!(Division|Group|Round|Stage|Leg|Final|Day|Pool|Heat)\b)[A-Z]\S*(\s+\S+){0,5}\.?$')
FRAGMENT = re.compile(r'^(Division|Group|Round|Stage|Leg|Heat|Pool|Day|Week|Race|Event|Match|Game|Men|Women|Mixed|'
                      r'Junior|Senior|Elite|Final|Semi|Quarter|Qualif)\w*\b|^\S+\s+#\d', re.I)


def date_of(text, month_head):
    """(month, day, rest) of an item's text; day 0 when the item gives the month alone."""
    for rx in (DATE_MD, DATE_DM, MONTH_ONLY):
        m = rx.match(text)
        if m:
            g = m.groupdict()
            return MONTHS.index(g['mon'].lower()) + 1, int(g.get('day') or 0), g['rest']
    if month_head:
        m = DAY_ONLY.match(text)
        if m:
            return month_head, int(m.group('day')), m.group('rest')
    return None


def month_head(heads):
    for lvl in sorted(heads, reverse=True):
        h = heads[lvl].lower().strip()
        if h in MONTHS:
            return MONTHS.index(h) + 1
    return None


def clean(t):
    t = re.sub(r'\[\s*(\d+|[a-z]|citation needed|note \d+|nb \d+)\s*\]', '', t)
    t = re.sub(r'\s+([,.;:])', r'\1', t)
    return ' '.join(t.split()).strip(' –-:')


def label_of(t):
    s = re.split(r'(?:(?<=[a-z]{3})|(?<=[0-9)”"\']))\. (?=[A-Z])', t, maxsplit=1)[0].rstrip('.')
    if len(s) > 110:
        cut = s[:110].rsplit(' ', 1)[0]
        s = cut.rstrip(',;:–- ') + '…'
    return s


def norm(t):
    return re.sub(r'[^a-z0-9]+', ' ', t.lower()).strip()[:80]


def gazetteer(data):
    """Places our own events already have: {name: [(lon, lat, iso, n), ...]} (most used first), the country of
    each name of today's countries {name: iso}, the centre point the build gives each country {iso: (lon, lat)}
    and the names of the US states."""
    from collections import Counter, defaultdict
    locs, centre = defaultdict(Counter), defaultdict(Counter)
    have = set()
    ev_dir = os.path.join(data, 'events')
    for f in os.listdir(ev_dir):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(ev_dir, f), encoding='utf-8'))['events']:
            if e['i'].startswith('tp'):
                continue        # a record this script made: not a duplicate of itself, not a place source
            if e.get('w'):
                have.add((e['y'], e['w']))
            if e.get('d'):
                have.add((e['y'], norm(e['d'])))
            if e.get('lo') is None or not e.get('mc'):
                continue
            if e.get('mi'):
                centre[e['mc']][(e['lo'], e['la'])] += 1
            elif e.get('loc'):
                locs[e['loc']][(e['lo'], e['la'], e['mc'])] += 1
    gaz = {}
    for n, c in locs.items():
        by_iso = {}
        for (lo, la, iso), k in c.most_common():
            if iso not in by_iso:
                by_iso[iso] = [lo, la, iso, 0]
            by_iso[iso][3] += k
        gaz[n] = sorted(by_iso.values(), key=lambda r: -r[3])
    countries = {}
    for name, iso, al in json.load(open(os.path.join(data, 'modern_names.json'), encoding='utf-8')):
        for x in [name] + list(al):
            if len(x) > 3 and not x.endswith('.'):
                countries.setdefault(x, iso)
    for x, iso in (('the United States', 'US'), ('United States', 'US'), ('USA', 'US'), ('the United Kingdom', 'GB'),
                   ('UK', 'GB'), ('England', 'GB'), ('Scotland', 'GB'), ('Wales', 'GB'), ('Northern Ireland', 'GB'),
                   ('the Netherlands', 'NL'), ('the Philippines', 'PH'), ('Philippines', 'PH'),
                   ('the Czech Republic', 'CZ'), ('Czech Republic', 'CZ'), ('South Korea', 'KR'), ('Russia', 'RU')):
        countries.setdefault(x, iso)
    cpt = {iso: c.most_common(1)[0][0] for iso, c in centre.items()}
    us = {r[0] for r in json.load(open(os.path.join(data, 'search.json'), encoding='utf-8'))['us']}
    for n in ('European Union', 'Europe', 'Asia', 'Africa', 'North America', 'South America', 'Oceania', 'Americas',
              'Latin America', 'Middle East', 'Scandinavia', 'Caribbean'):
        gaz.pop(n, None)
    return gaz, countries, cpt, us, have


# "at Wembley Stadium in London", "in Augusta, Georgia", "in Šamorín, Slovakia", "in Germany and Netherlands"
PLACE = re.compile(r'\b(?:in|at)\s+((?:the\s+)?[A-ZÀ-Þ][\w.\'’ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÑÒÓÔÕÖØÙÚÛÜÝàáâãäåæçèéêëìíîïñòóôõöøùúûüýÿšžčćłńśźżőűğışđ\-]*'
                   r'(?:\s+(?:de|del|la|le|of|upon|on|am|im|an|der|di|du)?\s*[A-ZÀ-Þ][\w.\'’\-]*)*'
                   r'(?:,\s*[A-ZÀ-Þ][\w.\'’\-]*(?:\s+[A-ZÀ-Þ][\w.\'’\-]*)*)?)')


def place(e, links, G):
    """Put a record at the first place named in its text (or its links) that GAZ knows; else at the centre of the
    first country named (mi); else nowhere. Returns how it was placed."""
    gaz, countries, cpt, us, _ = G
    text = e['d']
    cands = [m.group(1).strip() for m in PLACE.finditer(text)]
    cands += [t for t, _ in links]
    # a place named as where something came from ("relocated from Seattle") is not where it happened
    cands = [c for c in cands if not re.search(r'\bfrom\s+(?:the\s+)?' + re.escape(c.split(',')[0]), text)]
    first_country = None
    for c in cands:
        c = re.sub(r'^the\s+', '', c) if c.startswith('the ') and c not in countries else c
        parts = [x.strip() for x in c.split(',')]
        city, region = parts[0], (parts[1] if len(parts) > 1 else None)
        if region and region in countries:
            iso = countries[region]
        elif region and region in us:
            iso = 'US'
        else:
            iso = None
        # a town of the US is taken only with its state ("Augusta, Georgia"): the same name is often a town in
        # another state; else the state's own point. A town named without its country only where our events
        # give the name one place (in one country, or two-thirds of the uses at least).
        names = ([c] if region else []) + ([city] if region not in us else
                                          [region] if region not in ('New York', 'Washington') else [])
        for name in names:
            rows = gaz.get(name)
            if not rows:
                continue
            if iso is None and name == city and name not in countries:
                tot = sum(r[3] for r in rows)
                if len(rows) > 1 and rows[0][3] < 2 * tot / 3:
                    continue
            rows = [r for r in rows if iso is None or r[2] == iso]
            if not rows:
                continue
            if name in countries and not region:
                break               # a country's name: placed at its centre below
            lo, la, mc, _ = rows[0]
            e['lo'], e['la'], e['mc'], e['ap'], e['loc'] = lo, la, mc, 1, name
            return 'place'
        for name in (city, region):
            if name and name in countries and first_country is None:
                first_country = countries[name]
            elif name in us and first_country is None:
                first_country = 'US'
    if first_country and first_country in cpt:
        lo, la = cpt[first_country]
        e['lo'], e['la'], e['mc'], e['mi'] = lo, la, first_country, 1
        return 'country'
    return None


def extract(raw):
    p = Page()
    p.feed(raw)
    return p.items


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    pages, out = args[0], args[1]
    G = gazetteer(sys.argv[sys.argv.index('--data') + 1]) if '--data' in sys.argv else None
    how = {}
    report = '--report' in sys.argv
    recs, seen = [], set()
    for f in sorted(os.listdir(pages)):
        if not f.endswith('.meta.json'):
            continue
        meta = json.load(open(os.path.join(pages, f), encoding='utf-8'))
        if meta.get('status') != 200:
            continue
        name = f[:-len('.meta.json')]
        kind, year = name.rsplit('_', 1)
        if kind not in TOPIC_OF:
            continue
        year = int(year)
        g = TOPIC_OF[kind]
        title = TITLE_OF[kind].format(year)
        src = meta.get('final') or meta['url']        # the address the article was read from
        raw = open(os.path.join(pages, name + '.raw'), encoding='utf-8', errors='replace').read()
        for it in extract(raw):
            heads = it['heads']
            sec = ' / '.join(heads[k] for k in sorted(heads))
            if any(SKIP_SEC.search(heads[k]) for k in heads if heads[k].lower() not in MONTHS):
                continue
            text = clean(it['text'])
            mh = month_head(heads)
            dt = date_of(text, mh)
            if it['parent']:
                continue        # a line under a dated item (its winners, its results): the item goes in
            if dt is None:
                if not (mh and any(EVENT_SEC.match(heads[k]) for k in heads)):
                    continue
                dt = (mh, 0, text)
            m, d, body = dt
            body = clean(body)
            if len(body.split()) < 5 or not re.search(r'[a-z]{3}', body):
                continue
            body = body[0].upper() + body[1:]
            # a calendar line ("2020 Boston Marathon in Boston") says when and where an event was to be held; in
            # 2020 and 2021 many were called off, and the line does not say so: those years keep only lines that
            # tell what happened. A line that names a cancellation or a postponement is left out.
            if re.search(r'cancel|postpone|called off|suspended|abandoned', body, re.I):
                continue
            if 2020 <= year <= 2021 and not HAPPENED.search(body):
                continue
            # a line of a list under an event ("Division II – Group A in Zagreb") does not say what it is part of
            if FRAGMENT.match(body) and not HAPPENED.search(body):
                continue
            if not it['links']:
                continue        # a line that links no article is mostly a fragment or a note
            # the same thing among our events already (its article, in the same year)
            if G and ((it['links'] and (year, it['links'][0][0]) in G[4]) or (year, norm(body)) in G[4]):
                continue
            if not body.endswith(('.', '!', '?', '…', '”', '"')):
                body += '.'
            key = (year, body.lower())
            if key in seen:
                continue
            seen.add(key)
            rid = 'tp' + str(year) + '-' + hashlib.sha1((g + '|' + body).encode()).hexdigest()[:8]
            e = {'i': rid, 'l': label_of(body), 'y': year, 't': TYPE_OF[g], 's': 2, 'src': src, 'srcn': title,
                 'uv': 1, 'wx': 1, 'd': body, 'g': [g]}
            if m:
                e['m'] = m
                if d:
                    e['dd'] = d
            if G:
                k = place(e, it['links'], G)
                how[k] = how.get(k, 0) + 1
            if report:
                e['_sec'] = sec
            recs.append(e)
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    doc = {'source': 'Wikipedia (CC BY-SA 4.0): the "YEAR in sports", "YEAR in music" and like articles, as '
                     'tools/topic_years.py reads them', 'events': recs}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    if report:
        from collections import Counter
        c = Counter((r['src'].rsplit('/', 1)[1]) for r in recs)
        for k, n in sorted(c.items()):
            print(n, k)
        print(len(recs), 'records; placed:', how)


if __name__ == '__main__':
    main()
