"""Read Wikipedia's "YEAR in sports", "YEAR in music", "YEAR in film" and like articles (the REST HTML that
tools/context/fetch_pages.py saved) and write the dated entries of their lists as events for
tools/curated/added/ (put into the data by tools/event_patch.py).

usage: python3 -I tools/topic_years.py PAGES_DIR [PAGES_DIR ...] OUT.json --data DATA_DIR [--report]

A PAGES_DIR holds NAME.raw / NAME.meta.json pairs, NAME being TOPIC_YEAR (sports_1966, music_1791, ...) for the REST
HTML, or articles that tools/wiki_dump.py wrote from the Wikipedia dump (their meta gives the title: "1925 in jazz",
"1890 in baseball", "1850 in poetry"; DUMP_KIND names the topics read and the kind of article each is read as). An
article in two folders is read from the first. The records go to OUT.json, a record to a line, and past 30 MB on to
OUT_2.json, OUT_3.json, …; a year gives at most 1,000 (the articles in turn, the lines placed on the map first,
then the dated ones). A line of a baseball article that names no place is put at the town of the first club it
names ("the Louisville Colonels": Louisville). A crash or collision in an aviation, rail or spaceflight article is a disaster, not science. The pages are
untrusted input: run this with python3 -I, from a directory that holds no Python files.

What goes in:
  - a list item (not in a table, a navbox or a reference list) in a section that is not about births, deaths,
    releases, awards, references or the like;
  - its text begins with a date ("March 5 –", "5 March:", "March 5–7:", "May 29 – June 1:") or it sits under a
    month heading and begins with a day; an item with no date goes in only in an "Events" section and with a month
    heading, never with the year alone;
  - its text is a sentence of at least five words.
  - a line of a list of works (films released, albums, compositions, operas, musicals, musical films, published
    songs) that links the work's own article: a record of the year (with a day only where the line gives one:
    "opened … on January 17"), its text the line after the kind of work ("Film: All About Eve, directed by …");
    and a row of a music article's "Premieres" table (composer, work, date, town). A work in two lists goes in
    once with both topics; one that a dated line of the article already names is left out. A work on a line under
    its maker's name ("Ludwig van Beethoven" / "Symphony No. 1") is read as "maker – work";
  - in a literature article, the new books under Fiction, Children, Drama, Poetry and Non-fiction ("Chinua Achebe –
    No Longer at Ease"), as works; a play is books and theatre;
  - a line of an Awards section ("Nobel Prize in Literature: Saint-John Perse"), for the year;
  - in a science article, a line of a subject section (Biology, Medicine, …) with no date that says what was done
    ("A tungsten halogen lamp bulb is patented by …"), for the year;
  - a row of a table with a date and a name (award ceremonies, festivals, races: "January 5 | 77th Golden Globe
    Awards | … | Beverly Hills, California, U.S."), placed at its town, with its winner where the table gives one;
  - a row of a film article's table of the year's highest-grossing films (rank, title, distributor, gross); a film
    already listed gets its rank added to its line.
Each becomes a record like those of the year articles (build_events.py): 'd' is the item's own text (Wikipedia,
CC BY-SA), 'wx' 1, 'uv' 1 (the date is the article's, not checked in Wikidata), 'src' the article, 'srcn' its
title, 'g' the topic. The label is the text cut at the first clause.

Where: the item's place is read from its text ("at Wembley Stadium in London", "in Augusta, Georgia") and its links,
and looked up among the places our own events already have (data/events, 'loc'; tools/topic_years.py does not
fetch). A place not found leaves the record at the centre of the country named
('mi' 1, as the build does), or out of the map if none is named.
"""
import datetime
import html
import html.parser
import json
import os
import re
import sys
import hashlib
import math

TOPIC_OF = {'sports': 'sport', 'music': 'music', 'film': 'screen', 'television': 'screen', 'theatre': 'stage',
            'literature': 'books', 'art': 'art', 'science': 'science'}
TOPICS_ORDER = ['sport', 'music', 'stage', 'screen', 'books', 'art', 'science']
# the articles of the Wikipedia dump (tools/wiki_dump.py, NAME.meta.json with the title): "YEAR in X" for these X,
# read as the article of the kind given ("1925 in jazz" as a music article, "1890 in baseball" as a sports one)
DUMP_KIND = {'sports': 'sports', 'sport': 'sports', 'baseball': 'sports', 'association football': 'sports',
             'tennis': 'sports', 'golf': 'sports', 'chess': 'sports', 'boxing': 'sports', 'cricket': 'sports',
             'music': 'music', 'jazz': 'music', 'country music': 'music', 'hip hop music': 'music',
             'heavy metal music': 'music', 'rock music': 'music', 'classical music': 'music', 'opera': 'music',
             'film': 'film', 'television': 'television', 'radio': 'television', 'animation': 'film',
             'theatre': 'theatre', 'dance': 'theatre', 'literature': 'literature', 'poetry': 'literature',
             'comics': 'literature', 'art': 'art', 'architecture': 'art', 'photography': 'art', 'the arts': 'art',
             'science': 'science', 'archaeology': 'science', 'paleontology': 'science', 'spaceflight': 'science',
             'aviation': 'science', 'rail transport': 'science'}
TODAY = datetime.date.today()
YEAR_CAP = 1000      # records a year at most (a recent year's file of events must stay quick to load)
ACCIDENT = re.compile(r'\b(?:crash(?:es|ed)?|collid\w*|collision|derail\w*|explo(?:des|ded|sion)|killing|killed|'
                      r'fatalities|disaster|accident)\b', re.I)
ATTACK = re.compile(r'\b(?:hijack\w*|bomb(?:s|ed|ing)?|shot down|terrorist)\b', re.I)
PART_MB = 30         # megabytes a file of the output at most (OUT.json, OUT_2.json, …)
TYPE_OF = {'sport': 'other', 'music': 'culture', 'screen': 'culture', 'stage': 'culture', 'books': 'culture',
           'art': 'culture', 'science': 'invention'}
TITLE_OF = {'sports': '{} in sports', 'music': '{} in music', 'film': '{} in film', 'television': '{} in television',
            'theatre': '{} in theatre', 'literature': '{} in literature', 'art': '{} in art', 'science': '{} in science'}
MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october',
          'november', 'december']
MON = '(' + '|'.join(m.capitalize() for m in MONTHS) + ')'
SKIP_SEC = re.compile(r'birth|death|died|obituar|anniversar|reference|see also|external link|further reading|^notes$|^sources$|'
                      r'bibliograph|footnote|citation', re.I)
EVENT_SEC = re.compile(r'^(events|other events|notable events|events and achievements)$', re.I)
SKIP_TAGS = {'table', 'style', 'script', 'sup', 'figure', 'figcaption'}

# sections that list works of the year, one to a line: (heading, what each line is, its topics, the title comes
# after the maker's name "Composer – Title")
WORK_SECS = [
    (re.compile(r'^(?:notable |other |selected )?(?:feature )?films?(?: released)?(?: in \d{4})?$|^notable films|'
                r'^films? released', re.I), 'Film', ['screen'], False),
    (re.compile(r'^musical films?$', re.I), 'Musical film', ['music', 'screen'], False),
    (re.compile(r'^albums?(?: released)?$', re.I), 'Album', ['music'], False),
    (re.compile(r'^(?:classical )?compositions$|^new works$', re.I), 'Composition', ['music'], True),
    (re.compile(r'^operas?$', re.I), 'Opera', ['music', 'stage'], True),
    (re.compile(r'^musical theat(?:re|er)$|^musicals$', re.I), 'Musical', ['music', 'stage'], False),
    (re.compile(r'^(?:published )?popular (?:music|songs)$|^published songs$', re.I), 'Song', ['music'], False),
    (re.compile(r'^(?:methods and theory writings|writings on music)$', re.I), 'Writing on music', ['music', 'books'],
     True),
    # "YEAR in literature": New books
    (re.compile(r'^(?:fiction|novels?|new novels?|short stories)$', re.I), 'Book', ['books'], True),
    (re.compile(r'^children(?:\'s)?(?: and young people| literature|\'s books)?$', re.I), "Children's book", ['books'],
     True),
    (re.compile(r'^(?:drama|plays|new plays|new drama)$', re.I), 'Play', ['books', 'stage'], True),
    (re.compile(r'^poetry$', re.I), 'Poetry', ['books'], True),
    (re.compile(r'^(?:non-?fiction|biography and autobiography|history|biography|memoirs?)$', re.I), 'Book',
     ['books'], True),
]
# sections of awards: "Nobel Prize in Literature: Saint-John Perse", one to a line, of the year
AWARD_SEC = re.compile(r'^(?:awards?|awards and honou?rs|prizes|nobel prizes?|honou?rs)$', re.I)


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
        self.ptxt = None
        self.pbold, self.inb = [], 0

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
        if tag == 'p' and not self.li:
            self.ptxt, self.pbold, self.inb = [], [], 0   # a short all-bold paragraph ("England") labels a list
        elif tag == 'b' and self.ptxt is not None and not self.li:
            self.inb += 1
        elif tag == 'li':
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
        if tag == 'b' and self.inb:
            self.inb -= 1
        if tag == 'p' and self.ptxt is not None:
            t = ' '.join(''.join(self.ptxt).split())
            bold = ' '.join(''.join(self.pbold).split())
            self.ptxt = None
            if t and t == bold and len(t) <= 40 and not re.search(r'[.:;!?]$', t):
                self.heads = {k: v for k, v in self.heads.items() if k < 5}
                self.heads[5] = t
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
        if self.skip:
            return
        if not self.li:
            if self.ptxt is not None:
                self.ptxt.append(data)
                if self.inb:
                    self.pbold.append(data)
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
DATE_MD_NS = re.compile(r'^(?P<mon>' + MON[1:-1] + r')\s+(?P<day>\d{1,2})\s+(?=[A-Z])(?P<rest>.+)$')  # "February 13 Max Perutz …"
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
    for rx in (DATE_MD, DATE_DM, MONTH_ONLY, DATE_MD_NS):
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
    t = re.sub(r'\(\s+', '(', re.sub(r'\s+\)', ')', t))
    t = re.sub(r'\s*\[(?:[a-z]{2,3}(?:-[a-z]+)?(?:;\s*)?)+\]', '', t)     # "[pt; de; ru]": the article in other Wikipedias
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
    words = {}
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
                words.setdefault(e['y'], []).append(content_words(e['d'] + ' ' + e['l']))
            if e.get('lo') is None or not e.get('mc'):
                continue
            if e.get('mi'):
                centre[e['mc']][(e['lo'], e['la'])] += 1
            elif e.get('loc'):
                locs[e['loc']][(e['lo'], e['la'], e['mc'])] += 1
                if e['mc'] == 'US' and e.get('c') and e['loc'] != e['c']:
                    # a US town is looked up with its state ("Memphis, Tennessee"), as the build put it in one
                    locs[e['loc'] + ', ' + e['c']][(e['lo'], e['la'], e['mc'])] += 1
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
    return gaz, countries, cpt, us, have, words


def content_words(t):
    return set(re.findall(r'[a-z]{5,}', t.lower()))


def same_as_ours(year, text, G):
    """Whether one of our events of the year tells the same thing in other words: most of the line's longer words
    (at least 6 of them) are in it."""
    w = content_words(text)
    if len(w) < 6:
        return False
    return any(len(w & x) >= max(6, 0.6 * min(len(w), len(x))) for x in G[5].get(year, ()))


# "at Wembley Stadium in London", "in Augusta, Georgia", "in Šamorín, Slovakia", "in Germany and Netherlands"
PLACE = re.compile(r'\b(?:in|at)\s+((?:the\s+)?[A-ZÀ-Þ][\w.\'’ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÑÒÓÔÕÖØÙÚÛÜÝàáâãäåæçèéêëìíîïñòóôõöøùúûüýÿšžčćłńśźżőűğışđ\-]*'
                   r'(?:\s+(?:de|del|la|le|of|upon|on|am|im|an|der|di|du)?\s*[A-ZÀ-Þ][\w.\'’\-]*)*'
                   r'(?:,\s*[A-ZÀ-Þ][\w.\'’\-]*(?:\s+[A-ZÀ-Þ][\w.\'’\-]*)*)?)')


# a club of a baseball article by its town and name: "the Louisville Colonels", "St. Louis Browns", "Boston Red Sox"
TEAM = re.compile(r"\b(?:The )?((?:St\. )?[A-Z][a-z]+(?: [A-Z][a-z]+){0,2}) (?:Red |White |Blue )?(?:[A-Z][a-z]+s|Sox)\b")


def team_town(e, G):
    """Put a line of a baseball article that names no place at the town of the first club it names, a town of
    the United States or Canada that our events know ("the Louisville Colonels": Louisville). Returns how."""
    for m in TEAM.finditer(e['d']):
        words = m.group(1).split()
        for k in range(len(words), 0, -1):       # "New York Giants": New York before York
            name = ' '.join(words[:k])
            rows = [r for r in G[0].get(name, []) if r[2] in ('US', 'CA')]
            if rows and name not in G[1]:
                lo, la, mc, _ = max(rows, key=lambda r: r[3])
                e['lo'], e['la'], e['mc'], e['ap'], e['loc'] = lo, la, mc, 1, name
                return 'team'
    return None


def place(e, links, G, cands=None):
    """Put a record at the first place named in its text (or its links) that GAZ knows; else at the centre of the
    first country named (mi); else nowhere. Returns how it was placed."""
    gaz, countries, cpt, us = G[:4]
    text = e['d']
    if cands is None:
        cands = [m.group(1).strip() for m in PLACE.finditer(text)]
        cands += [t for t, _ in links]
    # a place named as where something came from ("relocated from Seattle") is not where it happened
    cands = [c for c in cands if not re.search(r'\bfrom\s+(?:the\s+)?' + re.escape(c.split(',')[0]), text)]
    first_country = None
    for c in cands:
        c = re.split(r'(?<![A-Z][a-z])(?<![A-Z])\.\s', c)[0].rstrip('.,;: ')     # "in Canton, Ohio. Of the teams": the sentence ends
        c = re.sub(r'^the\s+', '', c) if c.startswith('the ') and c not in countries else c
        parts = [x.strip() for x in c.split(',')]
        city, region = parts[0], (parts[1] if len(parts) > 1 else None)
        # "Atlanta, Georgia": the US state where the town is one of our US places, not the country
        us_town = region in us and any(r[2] == 'US' for r in gaz.get(city, []))
        if region in us and region in countries and not us_town and \
                not any(r[2] == countries[region] for r in gaz.get(city, [])):
            continue        # "Cumberland, Georgia" with neither known: the state or the country, not told
        if region and region in countries and not us_town:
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
        st = [r for r in gaz.get(region, []) if r[2] == 'US'] if iso == 'US' else []
        if st and city in gaz:
            # a US town our events have without its state: taken where its point is near that state's
            slo, sla = st[0][0], st[0][1]
            near = [r for r in gaz[city] if r[2] == 'US' and abs(r[0] - slo) * math.cos(math.radians(sla)) * 111
                    + abs(r[1] - sla) * 111 < 700]
            if near:
                lo, la, mc, _ = near[0]
                e['lo'], e['la'], e['mc'], e['ap'], e['loc'] = lo, la, mc, 1, city
                return 'place'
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


EARLY_SPORTS = 1880      # "YEAR in sports" articles before this are short lists where every line counts

LIT_ONLY = {'Book', "Children's book", 'Play', 'Poetry'}


def work_sec(heads, page_kind=None):
    """The WORK_SECS entry of the innermost heading that names a list of works, if any (the sections of new books
    only in a literature article: "History" or "Drama" means something else elsewhere)."""
    for lvl in sorted(heads, reverse=True):
        for rx, kind, topics, maker_first in WORK_SECS:
            if rx.match(heads[lvl].strip()) and (kind not in LIT_ONLY or page_kind in ('literature', 'theatre')):
                return kind, topics, maker_first
    return None


COUNTRY_TAG = re.compile(r'\((?:[^()]*?,\s*)?(?P<c>[A-Z][\w. ]+?)\)\s*\.?$')
ON_DATE = re.compile(r'\b(?:on|premiered|opened|released)\s+(?:on\s+)?' + MON + r'\s+(\d{1,2})\b')


def work_line(it, text, ws):
    """(title, link of the work, body, date (m, d) or None, place names) of a line of a list of works, or None."""
    kind, topics, maker_first = ws
    if maker_first:
        m = re.match(r'^(?P<maker>[^–—:]+?)\s+[–—:-]\s+(?P<title>.+)$', text)
        if not m:
            return None
        title = re.split(r'\s*[,(]', m.group('title'), maxsplit=1)[0].strip()
        maker = m.group('maker').strip()
    else:
        t = text.lstrip('"“')
        title = re.split(r'["”]|,|\s[–—-]\s|\s\(|\sstarring\b|\sdirected\b', t, maxsplit=1)[0].strip()
        maker = None
    if not title or len(title) > 90:
        return None
    # the work's own article: a link whose text is the title
    link = next((lt for lt, txt in it['links'] if txt.strip('"“” ') == title), None)
    if link is None:
        return None
    if kind == 'Album' and re.search(r'\s[–—-]\s*' + re.escape(title) + r'\s*$', text):
        return None         # an album named after its artist: the link is to the artist
    dt = None
    m = ON_DATE.search(text)
    if m:
        dt = (MONTHS.index(m.group(1).lower()) + 1, int(m.group(2)))
    places = []
    if re.search(r'\bBroadway\b', text):
        places.append('New York City')
    if re.search(r'\b(?:London|West End) production\b', text):
        places.append('London')
    m = COUNTRY_TAG.search(text)
    if m:
        c = m.group('c').strip()
        places.append({'U.S.': 'United States', 'US': 'United States', 'USA': 'United States', 'GB': 'United Kingdom',
                       'UK': 'United Kingdom', 'U.K.': 'United Kingdom'}.get(c, c))
    return title, link, maker, dt, places


def premieres(raw):
    """Rows of the "Premieres" tables of a music article: dicts of composer, work, date, place, performers, links."""
    out = []
    for sm in re.finditer(r'<h[234][^>]*>\s*Premieres\s*</h[234]>(.*?)(?=<h[234])', raw, re.S):
        for tm in re.finditer(r'<table[^>]*>(.*?)</table>', sm.group(1), re.S):
            rows = re.findall(r'<tr[^>]*>(.*?)</tr>', tm.group(1), re.S)
            if not rows:
                continue
            head = [norm(html.unescape(re.sub(r'<[^>]+>', '', c))) for c in re.findall(r'<th[^>]*>(.*?)</th>', rows[0], re.S)]
            for r in rows[1:]:
                cells = re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)
                if len(cells) != len(head):
                    continue
                row = {}
                links = []
                for h, c in zip(head, cells):
                    c = re.sub(r'<sup.*?</sup>', '', c, flags=re.S)
                    for href, txt in re.findall(r'<a[^>]*href="\./([^"#?]+)"[^>]*>(.*?)</a>', c, re.S):
                        if ':' not in href:
                            links.append((html.unescape(href).replace('_', ' '), html.unescape(re.sub(r'<[^>]+>', '', txt))))
                    row[h] = clean(html.unescape(re.sub(r'<[^>]+>', '', c)))
                row['links'] = links
                out.append(row)
    return out


HEAD_RX = re.compile(r'<h([234])[^>]*>(.*?)</h\1>', re.S)


def _cell(c):
    c = re.sub(r'<sup.*?</sup>', '', c, flags=re.S)
    c = re.sub(r'<br\s*/?>', ' ', c)
    links = [(html.unescape(h).replace('_', ' '), clean(html.unescape(re.sub(r'<[^>]+>', '', t))))
             for h, t in re.findall(r'<a[^>]*href="\./([^"#?]+)"[^>]*>(.*?)</a>', c, re.S) if ':' not in h]
    return clean(html.unescape(re.sub(r'<[^>]+>', ' ', c))), links


def tables(raw):
    """The tables of an article that are not in a navbox: (headings, header cells, rows of (text, links) cells)."""
    out = []
    heads = {}
    pos = 0
    marks = [(m.start(), 'h', m) for m in HEAD_RX.finditer(raw)] + \
            [(m.start(), 't', m) for m in re.finditer(r'<table(?P<attrs>[^>]*)>(?P<body>.*?)</table>', raw, re.S)]
    for _, kind, m in sorted(marks, key=lambda x: x[0]):
        if kind == 'h':
            lvl = int(m.group(1))
            heads = {k: v for k, v in heads.items() if k < lvl}
            heads[lvl] = clean(html.unescape(re.sub(r'<[^>]+>', '', m.group(2))))
            continue
        if re.search(r'navbox|infobox|sidebar|metadata|reflist', m.group('attrs')):
            continue
        rows = re.findall(r'<tr[^>]*>(.*?)</tr>', m.group('body'), re.S)
        if len(rows) < 2:
            continue
        head = [norm(_cell(c)[0]) for c in re.findall(r'<th[^>]*>(.*?)</th>', rows[0], re.S)]
        body = []
        for r in rows[1:]:
            cells = [_cell(c) for c in re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', r, re.S)]
            if len(cells) == len(head):
                body.append(cells)
        out.append((dict(heads), head, body))
    return out


def col(head, *names):
    for n in names:
        for k, h in enumerate(head):
            if h == n or h.startswith(n + ' '):
                return k
    return None


def table_date(t):
    """(month, day) of a table's date cell ("January 5", "5 January", "January 23–February 2"), or None."""
    m = re.match(MON + r'\s+(\d{1,2})\b', t) or re.match(r'(\d{1,2})\s+' + MON + r'\b', t)
    if not m:
        m2 = re.match(r'(\d{4})-(\d{2})-(\d{2})', t)
        return (int(m2.group(2)), int(m2.group(3)), int(m2.group(1))) if m2 else None
    if m.group(1).isdigit():
        return MONTHS.index(m.group(2).lower()) + 1, int(m.group(1)), None
    return MONTHS.index(m.group(1).lower()) + 1, int(m.group(2)), None


def extract(raw):
    p = Page()
    p.feed(raw)
    return p.items


def main():
    argv, args = sys.argv[1:], []
    for i, a in enumerate(argv):
        if not a.startswith('--') and (i == 0 or argv[i - 1] != '--data'):
            args.append(a)
    dirs, out = args[:-1], args[-1]
    G = gazetteer(sys.argv[sys.argv.index('--data') + 1]) if '--data' in sys.argv else None
    how = {}
    report = '--report' in sys.argv
    recs, seen = [], set()
    ev_links = set()        # (year, article) of the dated lines' links: a work among them is not listed again
    work_seen = {}          # (year, article) of the works taken: a work in two lists (or two articles) goes in once
    titles = set()          # an article in two of the folders is read from the first
    for pages, f in [(d, f) for d in dirs for f in sorted(os.listdir(d))]:
        if not f.endswith('.meta.json'):
            continue
        meta = json.load(open(os.path.join(pages, f), encoding='utf-8'))
        if meta.get('status') != 200:
            continue
        name = f[:-len('.meta.json')]
        tm = re.match(r'^(\d{1,4}) in (.+)$', meta.get('title') or '')
        if tm:                  # an article of the dump
            if tm.group(2) not in DUMP_KIND:
                continue
            kind, year, title = DUMP_KIND[tm.group(2)], int(tm.group(1)), meta['title']
            phrase = tm.group(2)
        else:
            kind, year = name.rsplit('_', 1)
            if kind not in TOPIC_OF:
                continue
            year, phrase = int(year), kind
            title = TITLE_OF[kind].format(year)
        if title in titles or year > TODAY.year:
            continue                # read already, or a year still to come
        titles.add(title)
        g = TOPIC_OF[kind]
        src = meta.get('final') or meta['url']        # the address the article was read from
        raw = open(os.path.join(pages, name + '.raw'), encoding='utf-8', errors='replace').read()
        def add(body, m, d, gs, label, links, cands=None, sec=''):
            if G and not re.match(r'(Film|Musical film|Album|Composition|Opera|Musical|Song|Book|Children\'s book|'
                                  r'Play|Poetry|Writing on music): ', body) and same_as_ours(year, body, G):
                return None
            if (year, m or 0, d or 0) > (TODAY.year, TODAY.month, TODAY.day):
                return None         # an event still to come
            if not body.endswith(('.', '!', '?', '…', '”', '"')):
                body += '.'
            key = (year, body.lower())
            if key in seen:
                return
            seen.add(key)
            rid = 'tp' + str(year) + '-' + hashlib.sha1((gs[0] + '|' + body).encode()).hexdigest()[:8]
            e = {'i': rid, 'l': label, 'y': year, 't': TYPE_OF[gs[0]], 's': 2, 'src': src, 'srcn': title,
                 'uv': 1, 'wx': 1, 'd': body, 'g': gs}
            if phrase in ('aviation', 'rail transport', 'spaceflight') and (ACCIDENT.search(body) or
                                                                           ATTACK.search(body)):
                e['t'] = 'violence' if ATTACK.search(body) else 'disaster'   # not a work of technology
                e['g'] = [k for k in gs if k != 'science']
                if not e['g']:
                    del e['g']
            if m:
                e['m'] = m
                if d:
                    e['dd'] = d
            if G:
                k = place(e, links, G, cands)
                if k is None and phrase == 'baseball':
                    k = team_town(e, G)
                how[k] = how.get(k, 0) + 1
            if report:
                e['_sec'] = sec
            recs.append(e)
            return e

        # the "Premieres" tables of a music article: a work, its date and its town
        if kind == 'music':
            for r in premieres(raw):
                comp, work = r.get('composer', ''), r.get('composition') or r.get('work', '')
                when = re.match(r'(\d{4})-(\d{2})-(\d{2})$', r.get('date', ''))
                if not comp or not work or not when or int(when.group(1)) != year:
                    continue
                link = next((lt for lt, txt in r['links'] if txt.strip() and txt.strip() in work), None)
                if link is None or (G and (year, link) in G[4]) or (year, link) in work_seen:
                    continue
                work_seen[(year, link)] = None
                comp = re.sub(r'\s*\([^)]*\)', '', comp).strip()
                if ',' in comp and comp.count(',') == 1:
                    last, first = [x.strip() for x in comp.split(',')]
                    comp = first + ' ' + last
                where = r.get('location', '')
                body = 'Premiere of ' + comp + "'s " + work + (', ' + where if where else '')
                if r.get('performers'):
                    body += ' (' + r['performers'] + ')'
                cands = [where] + [x.strip() for x in where.split(',')] if where else []
                work_seen[(year, link)] = add(body, int(when.group(2)), int(when.group(3)), ['music'],
                                              label_of(work + ' (' + comp + ')'), r['links'], cands, 'Premieres')
        for it in extract(raw):
            heads = it['heads']
            sec = ' / '.join(heads[k] for k in sorted(heads))
            if any(SKIP_SEC.search(heads[k]) for k in heads if heads[k].lower() not in MONTHS):
                continue
            text = clean(it['text'])
            mh = month_head(heads)
            dt = date_of(text, mh)
            if it['parent'] and not (dt is None and (work_sec(heads, kind) or (0, 0, False))[2]):
                continue        # a line under a dated item (its winners, its results): the item goes in
            ws = work_sec(heads, kind) if dt is None else None
            if ws and it['parent']:
                # a work on a line under its maker ("Ludwig van Beethoven" / "Symphony No. 1")
                par = clean(it['parent'])
                if not (ws[2] and 1 <= len(par.split()) <= 6 and not re.search(r'\d|[–—:]', par)):
                    continue
                text = par + ' – ' + text
            if ws:
                w = work_line(it, text, ws)
                if not w:
                    continue
                wtitle, link, maker, wdt, places = w
                if G and (year, link) in G[4]:
                    continue
                kname, gs, _ = ws
                if (year, link) in work_seen:
                    # the same work in another list (a film among the musical films): it has both topics
                    prev = work_seen[(year, link)]
                    if prev is not None:
                        prev['g'] = [k for k in TOPICS_ORDER if k in set(prev['g']) | set(gs)]
                    continue
                work_seen[(year, link)] = None
                label = wtitle + ' (' + (maker if maker else kname.lower()) + ')'
                body = kname + ': ' + text
                work_seen[(year, link)] = add(body, wdt[0] if wdt else None, wdt[1] if wdt else 0, gs,
                                              label_of(label), it['links'], places, sec)
                continue
            if dt is None and not it['parent'] and any(AWARD_SEC.match(heads[k].strip()) for k in heads):
                # an award of the year: "Nobel Prize in Literature: Saint-John Perse"
                if it['links'] and re.search(r'\S\s*[:–—-]\s+\S', text) and 3 <= len(text.split()) <= 40:
                    named = re.search(r'award|prize|medal|trophy|honou?r|athlete of the year|of the year',
                                      re.split(r'\s*[:–—]\s', text, maxsplit=1)[0], re.I)
                    add(text if named else 'Award: ' + text, None, 0, [g], label_of(text), it['links'], [], sec)
                continue
            if dt is None and kind == 'science' and not it['parent'] and it['links'] and len(text.split()) >= 8 \
                    and HAPPENED.search(text) and not (G and (year, norm(text)) in G[4]):
                # a line of a subject section of a science article that tells what was done that year, with no day
                add(text[0].upper() + text[1:], None, 0, [g], label_of(text), it['links'], None, sec)
                continue
            if kind == 'sports' and year < EARLY_SPORTS and not it['parent']:
                # an early sports article is short, and every line of it counts: a dated line or a plain sentence
                # ("Tom Johnson retained his English championship"), and a result under the sport and a bold
                # country label ("England" / "The Derby – Rhadamanthus"). The country label places it when the
                # line names no place.
                sport = next((heads[k] for k in sorted(heads) if k < 5), '')
                where = heads.get(5, '')
                if re.match(r'(other )?(events|results|champions|winners|notes?)$', where, re.I):
                    where = ''
                body = clean(dt[2]) if dt else text
                words = len(body.split())
                if re.search(r'cancel|postpone|called off|abandoned', body, re.I) or not re.search(r'[a-z]{3}', body):
                    continue
                if not dt and re.search(r'\s[–—-]\s', body) and it['links'] and words <= 15:
                    body = (sport + (' (' + where + ')' if where else '') + ': ' if sport else '') + body
                elif words < 5 or (not dt and not HAPPENED.search(body)):
                    continue
                body = body[0].upper() + body[1:]
                if G and ((it['links'] and not dt and (year, it['links'][0][0]) in G[4]) or (year, norm(body)) in G[4]):
                    continue
                cands = [mm.group(1).strip() for mm in PLACE.finditer(body)] + [t for t, _ in it['links']] + \
                    ([where] if where else [])
                ev_links.update((year, lt) for lt, _ in it['links'])
                add(body, dt[0] if dt else None, dt[1] if dt else 0, [g], label_of(body), it['links'], cands, sec)
                continue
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
            ev_links.update((year, lt) for lt, _ in it['links'])
            add(body, m, d, [g], label_of(body if body.endswith(('.', '!', '?', '…', '”', '"')) else body + '.'),
                it['links'], None, sec)
        # tables: dated rows (award ceremonies, festivals, tournaments: date, name, place) and the year's
        # highest-grossing films
        for theads, head, rows in tables(raw):
            if any(SKIP_SEC.search(v) for v in theads.values()) or any(v == 'Premieres' for v in theads.values()):
                continue
            tsec = ' / '.join(theads[k] for k in sorted(theads))
            dc, ec = col(head, 'date', 'dates'), col(head, 'event', 'tournament', 'competition', 'ceremony',
                                                    'festival', 'race', 'championship', 'championships')
            lc, wc = col(head, 'location', 'venue', 'host city', 'city', 'place', 'site'), \
                col(head, 'winner', 'winners', 'champion', 'champions')
            rc, tc = col(head, 'rank'), col(head, 'title', 'film')
            gc, dist = col(head, 'worldwide gross', 'gross', 'domestic rentals', 'rentals', 'box office'), \
                col(head, 'distributor', 'studio')
            if dc is not None and ec is not None:
                for row in rows:
                    dtext = row[dc][0]
                    if re.search(r'cancel|postpone|called off|suspended|abandoned', ' '.join(c[0] for c in row), re.I):
                        continue
                    td = table_date(dtext)
                    if not td or (td[2] and td[2] != year):
                        continue
                    ev, links = row[ec]
                    link = next((lt for lt, tx in links if tx == ev), links[0][0] if links else None)
                    if not ev or link is None or (G and (year, link) in G[4]) or (year, link) in ev_links \
                            or (year, link) in work_seen:
                        continue
                    where = row[lc][0] if lc is not None else ''
                    body = ev + (', ' + where if where else '')
                    if wc is not None and row[wc][0]:
                        body += ' – ' + row[wc][0]
                    parts = [x.strip() for x in where.split(',') if x.strip()]
                    cands = ([', '.join(parts[:2])] if len(parts) > 1 else []) + parts
                    work_seen[(year, link)] = add(body, td[0], td[1], [g], label_of(ev), links, cands, tsec)
            elif kind == 'film' and rc is not None and tc is not None and gc is not None:
                for row in rows:
                    ttl, links = row[tc]
                    link = next((lt for lt, tx in links if tx == ttl), None)
                    if not ttl or link is None or (G and (year, link) in G[4]):
                        continue
                    what = theads[max(theads)] if theads else 'Highest-grossing films'
                    what = what[0].lower() + what[1:]
                    extra = ', '.join(x for x in ((row[dist][0] if dist is not None else ''), row[gc][0]) if x)
                    rank = 'No. ' + row[rc][0] + ' of the ' + what + ' of ' + str(year) + \
                        (' (' + extra + ')' if extra else '')
                    if (year, link) in work_seen:
                        prev = work_seen[(year, link)]
                        if prev is not None and rank not in prev['d']:
                            prev['d'] = prev['d'].rstrip('.') + '. ' + rank + '.'
                        continue
                    body = 'Film: ' + ttl + ', ' + rank
                    work_seen[(year, link)] = add(body, None, 0, ['screen'], label_of(ttl + ' (film)'), links, [],
                                                  tsec)
    drop = {id(e) for k, e in work_seen.items() if e is not None and k in ev_links}
    recs = [e for e in recs if id(e) not in drop]
    # at most YEAR_CAP a year: the articles in turn, each giving first its lines on the map, then its dated ones
    by_year, kept, capped = {}, [], 0
    for n, e in enumerate(recs):
        by_year.setdefault(e['y'], {}).setdefault(e['srcn'], []).append((0 if 'lo' in e else 1, 0 if e.get('m') else 1,
                                                                          n, e))
    for y, arts in by_year.items():
        queues = [sorted(v, key=lambda t: t[:3]) for _, v in sorted(arts.items(), key=lambda kv: len(kv[1]))]
        take, k = [], 0
        while len(take) < YEAR_CAP and any(k < len(q) for q in queues):
            for q in queues:
                if k < len(q) and len(take) < YEAR_CAP:
                    take.append(q[k][3])
            k += 1
        capped += sum(len(q) for q in queues) - len(take)
        kept += take
    recs = kept
    print(capped, 'lines over the cap of', YEAR_CAP, 'a year left out')
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    doc = {'source': 'Wikipedia (CC BY-SA 4.0): the "YEAR in sports", "YEAR in music" and like articles, as '
                     'tools/topic_years.py reads them', 'events': recs}
    lines = [json.dumps(e, ensure_ascii=False) for e in recs]     # a record to a line, in parts of PART_MB
    parts, cur, size = [], [], 0
    for ln in lines:
        if cur and size + len(ln.encode()) > PART_MB * 1e6:
            parts.append(cur)
            cur, size = [], 0
        cur.append(ln)
        size += len(ln.encode()) + 2
    parts.append(cur)
    stem = out[:-len('.json')] if out.endswith('.json') else out
    for i, part in enumerate(parts):
        with open(out if i == 0 else f'{stem}_{i + 1}.json', 'w', encoding='utf-8') as fh:
            fh.write('{"source": ' + json.dumps(doc['source'], ensure_ascii=False) + ', "events": [\n')
            fh.write(',\n'.join(part) + '\n]}\n')
    if report:
        from collections import Counter
        c = Counter((r['src'].rsplit('/', 1)[1]) for r in recs)
        for k, n in sorted(c.items()):
            print(n, k)
        print(len(recs), 'records; placed:', how)


if __name__ == '__main__':
    main()
