#!/usr/bin/env python3
"""Records from Wikipedia's "YEAR in COUNTRY" articles ("1950 in India", "1890 in Chile", "1985 in the
Philippines") and from the countries' own timelines ("Timeline of Sri Lankan history", "Timeline of Kenya"; the
list NATIONAL names them and their lands): each dated line of the article's lists, in that country.

    python3 tools/country_years.py PAGES_DIR [PAGES_DIR ...] OUT.json --data data [--also FILE.json ...] [--report]

The records go to OUT.json and, past 30 MB, on to OUT_2.json, OUT_3.json, … (the years in order).

Each PAGES_DIR holds articles as tools/wiki_dump.py writes them from the Wikipedia dump (NAME.raw, NAME.meta.json
with the title, and the revision read as 'final'), or as tools/context/fetch_pages.py saves them.

A line goes in when the article's year is its year and it gives its month ("26 January – The Constitution comes
into force", "May 14: …", a line under a month heading, or a line under a date line); it has five words at least,
and it is not in a section of births, deaths, office-holders (incumbents, governors), references or the like.
A line of a country's timeline goes in when it begins with its year ("1957 – March – Ghana becomes independent",
a table row of year and event) or stands under a line of its year alone, as tools/city_timelines.py reads a city's
timeline (four words at least; the month and day when it gives them; not in a section of legends or myths).
Timelines of a part of a country (a state of the United States: "Timeline of Michigan history", "Timeline of
women's suffrage in Iowa"; and REGIONAL: Quebec, Kerala, Sussex, …) are read in the same way, a line with no town
at the part's own point (or left out where we have none), its label naming the part. The timelines of the
history of the United States by period, of LGBTQ history in a country, and of some empires (NATIONAL) are read
as the country's.
A country's year of one topic ("1985 in British television", "2003 in Japanese music", "1990 in Brazilian
football": the lists ADJ and TOPIC) is read as a "YEAR in COUNTRY" article, its records tagged with the topic (a
football year's lines only at a place they name); a line of a section that lists works or channels ("Debuts" /
"BBC", "Albums released") is told with its section ("Debuts, BBC: Grange Hill (1978–2008).") and needs two words
only. These take at most 600 records a year, besides the 1,500 of the other articles.
Left out too: a line our own events (or the records of the --also files) already tell in that year, by its text,
the article it links first, or most of its longer words.

Where: the first place the line names that our own events already know (as tools/topic_years.py reads places:
"in Salem", "at Calicut", its links), or else a town of the article's country that the line names ("in Kharagpur",
"near Kotagiri", "broadcasting from Calicut") and tools/open_more.py's towns know there; else the country's centre
point, as the build places a record whose town is not known ('mi' 1). A line that names another country and no town
there is left out (it happened abroad). An article about a land that is no single country of
today (Czechoslovakia, Yugoslavia, the Soviet Union, Korea before 1948, Palestine, …) gives only its lines that name
a known town in a country of today.

A year takes at most 1,500 such records (the recent years have hundreds of articles, the year's file of events
must stay quick to load): the year's articles in turn, each giving first its lines placed at a town. A line of a
sports section goes in only at a place it names (a win abroad is not at home), and sections of anniversaries and of
predicted or scheduled events are left out, and so is a line dated after today.

Each record is typed from its words as tools/city_timelines.py types a line, with the topics tools/topics.py reads
in it; 'd' is the line (Wikipedia, CC BY-SA 4.0), 'src' the revision read, 'srcn' the title, 'uv' 1 and 'wx' 1. Its
id is 'tpcy' + year + a hash of the title and the line.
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
import city_timelines as C       # noqa: E402  the kinds and topics of a line
import open_more                 # noqa: E402  the towns of a country (Natural Earth, ROR, the Getty)
from topics import TOPICS as TOP_ORDER   # noqa: E402

TITLE = re.compile(r'^(?P<y>1\d{3}|20\d{2}) in (?P<c>.+)$')
SKIP = re.compile(r'incumbent|governor|office.?holder|leaders?$|heads? of|monarchs?$|cabinet|ministers?$|'
                  r'holidays?|calendar|^population|statistics|see also|^births?|^deaths?|^born|^died|by month|'
                  r'^notable people|^sources|^further reading|^external|^references|^notes|predicted|scheduled|'
                  r'upcoming|anniversar|legend|myth', re.I)
# a line of a sports section often tells a win abroad: it goes in only at a place it names
SPORT_SEC = re.compile(r'sport|olympic|games|championship|football|soccer|cricket|rugby|athletic|tennis|golf|'
                       r'boxing|racing|cycling|swimming', re.I)
YEAR_CAP = 1500      # records a year at most, taken from the articles in turn (a town named first)
# the names of lands in the titles that are not in our list of today's countries
LANDS = {'England': 'GB', 'Scotland': 'GB', 'Wales': 'GB', 'Northern Ireland': 'GB', 'Great Britain': 'GB',
         'the United Kingdom': 'GB', 'the United States': 'US', 'Persia': 'IR', 'Malaya': 'MY',
         'British Malaya': 'MY', 'Zaire': 'CD', 'the Belgian Congo': 'CD', 'the Congo Free State': 'CD',
         'the Democratic Republic of the Congo': 'CD', 'the Republic of the Congo': 'CG', 'Southern Rhodesia': 'ZW',
         'Rhodesia': 'ZW', 'Ceylon': 'LK', 'Burma': 'MM', 'Siam': 'TH', 'Dahomey': 'BJ', 'Upper Volta': 'BF',
         'the Philippines': 'PH', 'the Netherlands': 'NL', 'the Republic of Ireland': 'IE', 'Ireland': 'IE',
         'the Czech Republic': 'CZ', 'the Central African Republic': 'CF', 'the Dominican Republic': 'DO',
         'the Bahamas': 'BS', 'the Gambia': 'GM', 'the Maldives': 'MV', 'the United Arab Emirates': 'AE',
         'the Faroe Islands': 'FO', 'the Isle of Man': 'IM', 'the British Virgin Islands': 'VG',
         "the People's Republic of China": 'CN', 'Georgia (country)': 'GE', 'Ivory Coast': 'CI',
         'Sao Tome and Principe': 'ST'}
# the countries' own "Timeline of …" articles, and the land each is about (as a "YEAR in" title names it); the
# timelines of medieval states (Jerusalem, Antioch, the Latin Empire) and of the world's changes are not here
NATIONAL = {
    'Timeline of 19th-century French history': 'France', 'Timeline of Afghan history': 'Afghanistan',
    'Timeline of Albanian history': 'Albania', 'Timeline of Antiguan and Barbudan history': 'Antigua and Barbuda',
    'Timeline of Argentine history': 'Argentina', 'Timeline of Armenian history': 'Armenia',
    'Timeline of Artsakh history': 'Artsakh', 'Timeline of Australian history': 'Australia',
    'Timeline of Austrian history': 'Austria', 'Timeline of Barbadian history': 'Barbados',
    'Timeline of Belgian history': 'Belgium', 'Timeline of Bhutanese history': 'Bhutan',
    'Timeline of Botswana': 'Botswana', 'Timeline of Brazilian history': 'Brazil',
    'Timeline of British history': 'the United Kingdom', 'Timeline of Bulgarian history': 'Bulgaria',
    'Timeline of Burmese history': 'Myanmar', 'Timeline of Burundian history': 'Burundi',
    'Timeline of Cambodian history': 'Cambodia', 'Timeline of Canadian history': 'Canada',
    'Timeline of Catalan history': 'Catalonia', 'Timeline of Champa': 'Vietnam',
    'Timeline of Chilean history': 'Chile', 'Timeline of Chinese history': 'China',
    'Timeline of Colombian history': 'Colombia', 'Timeline of Cuban history': 'Cuba',
    'Timeline of Cypriot history': 'Cyprus', 'Timeline of Danish history': 'Denmark',
    'Timeline of early independent Vietnam': 'Vietnam', 'Timeline of East Timorese history': 'Timor-Leste',
    'Timeline of English history': 'England', 'Timeline of Estonian history': 'Estonia',
    'Timeline of Fijian history': 'Fiji', 'Timeline of Finnish history': 'Finland',
    'Timeline of French history': 'France', 'Timeline of Georgian history': 'Georgia (country)',
    'Timeline of German history': 'Germany', 'Timeline of Ghanaian history': 'Ghana',
    'Timeline of Haitian history': 'Haiti', 'Timeline of Hungarian history': 'Hungary',
    'Timeline of Icelandic history': 'Iceland', 'Timeline of Independence of Finland (1917–1920)': 'Finland',
    'Timeline of Indian history': 'India', 'Timeline of Indonesian history': 'Indonesia',
    'Timeline of Irish history': 'the island of Ireland', 'Timeline of Israeli history': 'Israel',
    'Timeline of Italian history': 'Italy', 'Timeline of Japanese history': 'Japan',
    'Timeline of Kenya': 'Kenya', 'Timeline of Korean history': 'the Korean peninsula',
    'Timeline of Kosovo history': 'Kosovo', 'Timeline of Latvian history': 'Latvia',
    'Timeline of Lebanese history': 'Lebanon', 'Timeline of Malaysian history': 'Malaysia',
    'Timeline of Maltese history': 'Malta', 'Timeline of Mexican history': 'Mexico',
    'Timeline of Nepalese history': 'Nepal', 'Timeline of Nepalese politics': 'Nepal',
    'Timeline of New Zealand history': 'New Zealand', 'Timeline of Pakistani history': 'Pakistan',
    'Timeline of Paraguayan history': 'Paraguay', 'Timeline of Peruvian history': 'Peru',
    'Timeline of Philippine history': 'the Philippines', 'Timeline of Polish history': 'Poland',
    'Timeline of Romanian history': 'Romania', 'Timeline of Russian history': 'Russia',
    'Timeline of Rwandan history': 'Rwanda', 'Timeline of Serbian history': 'Serbia',
    'Timeline of Singaporean history': 'Singapore', 'Timeline of Slovenian history': 'Slovenia',
    'Timeline of South Africa': 'South Africa', 'Timeline of Spanish history': 'Spain',
    'Timeline of Sri Lankan history': 'Sri Lanka', 'Timeline of Sudanese history': 'Sudan',
    'Timeline of Swedish history': 'Sweden', 'Timeline of Swiss history': 'Switzerland',
    'Timeline of Syrian history': 'Syria', 'Timeline of Taiwanese history': 'Taiwan',
    'Timeline of Tajikistani history': 'Tajikistan', 'Timeline of Tanzanian history': 'Tanzania',
    'Timeline of Thai history': 'Thailand', 'Timeline of the history of North Macedonia': 'North Macedonia',
    'Timeline of Tibetan history': 'Tibet', 'Timeline of Tongan history': 'Tonga',
    'Timeline of Vietnamese history': 'Vietnam', 'Timeline of Welsh history': 'Wales',
    'Timeline of Yemeni history': 'Yemen', 'Timeline of Yugoslavia': 'Yugoslavia',
    'Timeline of the Ethiopian Empire': 'Ethiopia', 'Timeline of the German Empire': 'Germany',
    'Timeline of the Sasanian Empire': 'Iran', 'Timeline of the Ottoman Empire': 'Turkey',
    'Timeline of Ottoman Syria history': 'Syria', 'Timeline of Hispania': 'Spain', 'Timeline of Greenland': 'Greenland',
    'Timeline of New Zealand': 'New Zealand', 'Timeline of the Thirteen Colonies': 'the United States',
    'Timeline of pre–United States history': 'the United States'}
# "Timeline of the history of the United States (1790–1819)" and the like, and "Timeline of LGBTQ history in Kenya":
# the land is the country's
NATIONAL_RX = re.compile(r'^Timeline of (?:the history of (?P<us>the United States) \(.+\)|LGBTQ history in (?P<c>.+))$')
# a part of a country, its timeline read as a country's is, its lines with no town at the part's own point:
# a state of the United States ("Timeline of Michigan history", "Timeline of women's suffrage in Iowa"; only
# "Timeline of Washington (state) history" for that state), and these (not "Timeline of Bihar": lines at odds with
# its own other lines, as "House of Windsor is made the new Imperial Royal Family" in 1877)
REGIONAL = {'Timeline of Quebec history': ('Quebec', 'Canada'), 'Timeline of Alberta history': ('Alberta', 'Canada'),
            'Timeline of Ontario history': ('Ontario', 'Canada'), 'Timeline of Manitoba history': ('Manitoba', 'Canada'),
            'Timeline of Maharashtra history': ('Maharashtra', 'India'), 'Timeline of Karnataka': ('Karnataka', 'India'),
            'Timeline of Kerala': ('Kerala', 'India'),
            'Timeline of history of Assam': ('Assam', 'India'), 'Timeline of Sussex history': ('Sussex', 'England'),
            'Timeline of Somerset history': ('Somerset', 'England'),
            'Timeline of County Durham': ('County Durham', 'England'),
            'Timeline of Cornish history': ('Cornwall', 'England'), 'Timeline of Galician history': ('Galicia', 'Spain')}
US_STATE_TL = re.compile(r"^Timeline of (?:women's suffrage in )?(?P<s>.+?)(?: \(state\))?(?: history)?$")


def regional(title, G):
    """(the part, its land) of a timeline of a part of a country, or None."""
    if title in REGIONAL:
        return REGIONAL[title]
    m = US_STATE_TL.match(title)
    if m and m.group('s') in G[3] and (m.group('s') != 'Washington' or '(state)' in title):
        return m.group('s'), 'the United States'
    return None
# "YEAR in British television", "YEAR in Japanese football": a country's year of one topic. The adjective's land
# (as a "YEAR in" title names it; None: only lines at a town) and the topic its lines get
ADJ = {'Australian': 'Australia', 'Norwegian': 'Norway', 'British': 'the United Kingdom', 'Brazilian': 'Brazil',
       'American': 'the United States', 'Japanese': 'Japan', 'Scottish': 'Scotland', 'Swedish': 'Sweden',
       'Canadian': 'Canada', 'Italian': 'Italy', 'Spanish': 'Spain', 'Dutch': 'the Netherlands', 'Irish': 'Ireland',
       'Estonian': 'Estonia', 'German': 'Germany', 'Danish': 'Denmark', 'Belgian': 'Belgium',
       'Soviet': 'the Soviet Union', 'Philippine': 'the Philippines', 'Argentine': 'Argentina', 'French': 'France',
       'South Korean': 'South Korea', 'Portuguese': 'Portugal', 'Ecuadorian': 'Ecuador', 'Paraguayan': 'Paraguay',
       'New Zealand': 'New Zealand', 'South African': 'South Africa', 'Russian': 'Russia', 'Polish': 'Poland',
       'Croatian': 'Croatia', 'Mexican': 'Mexico', 'Pakistani': 'Pakistan', 'Chinese': 'China',
       'Armenian': 'Armenia', 'Malaysian': 'Malaysia', 'Kenyan': 'Kenya', 'Chilean': 'Chile', 'Peruvian': 'Peru',
       'Indian': 'India', 'Albanian': 'Albania', 'Icelandic': 'Iceland', 'Finnish': 'Finland', 'Iraqi': 'Iraq',
       'Turkish': 'Turkey', 'Thai': 'Thailand', 'Indonesian': 'Indonesia', 'Lithuanian': 'Lithuania',
       'Singaporean': 'Singapore', 'Taiwanese': 'Taiwan', 'Maldivian': 'the Maldives', 'Swiss': 'Switzerland',
       'Ukrainian': 'Ukraine', 'Fijian': 'Fiji', 'Bolivian': 'Bolivia', 'Uzbekistani': 'Uzbekistan',
       'Hong Kong': 'Hong Kong', 'Faroese': 'the Faroe Islands', 'Belarusian': 'Belarus', 'Burmese': 'Myanmar',
       'Queensland': None, 'Victorian': None}
TOPIC = {'music': 'music', 'music charts': 'music', 'television': 'screen', 'television network changes': 'screen',
         'radio': 'screen', 'film': 'screen', 'literature': 'books', 'football': 'sport', 'soccer': 'sport',
         'association football': 'sport', 'sport': 'sport', 'sports': 'sport', 'rules football': 'sport'}
TOPICAL = re.compile(r'^(?P<a>' + '|'.join(sorted(map(re.escape, ADJ), key=len, reverse=True)) + r') (?P<t>' +
                     '|'.join(sorted(map(re.escape, TOPIC), key=len, reverse=True)) + r')$')
# a section of such an article that lists works or channels ("Debuts" / "BBC", "Albums released", "Number one
# singles", "Endings", "Launches"): its line, often a title alone, is told with its section ("Debuts, BBC: Grange
# Hill (1978–2008).")
LIST_SEC = re.compile(r'debut|launch|ending|ended|closure|closing|album|single|number.one|release|premiere|'
                      r'programme|program|channel|station|network', re.I)
MONTH_HEAD = re.compile(r'^(?:january|february|march|april|may|june|july|august|september|october|november|'
                        r'december)(?:\s+\d{4})?$', re.I)
PART_MB = 30         # megabytes a file of the output at most
TOPIC_CAP = 600      # records a year at most from these articles, besides the YEAR_CAP of the others
# lands that are no single country of today: only lines that name a known town go in
NO_CENTRE = {'Czechoslovakia', 'Yugoslavia', 'the Soviet Union', 'Palestine', 'Mandatory Palestine',
             'the British Mandate of Palestine', 'the Palestinian territories', 'Ottoman Syria', 'Europe',
             'the European Union', 'Antarctica', 'Artsakh', 'Catalonia', 'Tibet', 'the island of Ireland',
             'the Korean peninsula', 'the American Old West', 'the Vietnam War', 'Somaliland'}


def country_of(name, year, G):
    if name == 'the Republic of China':
        return 'CN' if year < 1949 else 'TW'
    if name == 'Korea':
        return None if year < 1948 else 'KR'
    if name in NO_CENTRE:
        return None
    if name in LANDS:
        return LANDS[name]
    if name in G[1]:
        return G[1][name]
    return False                # not a country: the article is left out


def year_lines(raw, year, today):
    """The dated lines of a "YEAR in COUNTRY" article: (item, year, month, day, line); the month is wanted."""
    for it in T.extract(raw):
        heads = it['heads']
        if any(T.SKIP_SEC.search(v) or SKIP.search(v.strip()) for v in heads.values()):
            continue
        text = T.clean(it['text'])
        mh = T.month_head(heads)
        dt = T.date_of(text, mh)
        if dt is None and it['parent']:
            pdt = T.date_of(T.clean(it['parent']) + ' – x', mh)
            if pdt:
                dt = (pdt[0], pdt[1], text)
        if dt is None and mh:
            dt = (mh, 0, text)
        if dt is None:
            continue
        mo, dd, body = dt
        if (year, mo, dd) > (today.year, today.month, today.day):
            continue                # an event still to come
        yield it, year, mo, dd, body


def timeline_lines(raw, today):
    """The lines of a country's "Timeline of …" article that begin with their year ("1957 – March – Ghana becomes
    independent", a table row "1480 – The king …"), or stand under a line of the year alone, as
    tools/city_timelines.py reads a city's timeline; the month and day when the line gives them."""
    for it in T.extract(raw):
        heads = it['heads']
        if any(T.SKIP_SEC.search(v) or SKIP.search(v.strip()) for v in heads.values()):
            continue
        text = T.clean(it['text'])
        if C.BC_LINE.match(text):
            continue
        mm, y2, sp = C.YEAR_LINE.match(text), None, C.span_of(text)
        if sp:                      # it stands at the first year of its span, and y2 is the last
            year, y2, body = sp
        elif mm:
            year, body = int(mm.group('y')), mm.group('rest')
        elif it['parent']:
            par = T.clean(it['parent'])
            pm, sp = C.YEAR_LINE.match(par) or C.YEAR_ONLY.match(par), C.span_of(par)
            if not pm:
                continue
            year, body = int(pm.group('y')), text
            y2 = sp[1] if sp else None
        else:
            continue
        if year > today.year or re.match(r'c\.\s', text) or re.match(r'^\s*(?:BC|BCE|B\.C\.)\b', body):
            continue
        dt = T.date_of(body, None)
        mo, dd = (dt[0], dt[1]) if dt else (None, 0)
        if dt:
            body = dt[2]
        body = T.clean(body).strip(' –—-:;')
        m2 = re.match(r'^(1\d{3}|20\d{2}|[5-9]\d{2})\s*[–—-]\s+(.+)$', body)
        if m2 and not mm:           # a nested line that carries its own year
            year, y2, body = int(m2.group(1)), None, m2.group(2)
            dt = T.date_of(body, None)
            mo, dd = (dt[0], dt[1]) if dt else (None, 0)
            if dt:
                body = dt[2]
        if year > today.year or (mo and (year, mo, dd) > (today.year, today.month, today.day)):
            continue
        if re.match(r'^\d{3,4}(?:s\b|\s*[:–—-]|\s+[A-Z])', body):
            continue                # a line that begins with another year ("1526: Magadh … come under …")
        yield dict(it, y2=y2), year, mo, dd, body


def main():
    argv, args = sys.argv[1:], []
    for i, a in enumerate(argv):
        if not a.startswith('--') and (i == 0 or argv[i - 1] not in ('--data', '--also')):
            args.append(a)
    pages, out = args[:-1], args[-1]
    data = sys.argv[sys.argv.index('--data') + 1]
    report = '--report' in sys.argv
    today = datetime.date.today()
    G = T.gazetteer(data)
    towns = open_more.Towns(data, G)
    # the parts of the United Kingdom: a line with no town at the part's own point, not at London (the UK's)
    REGIONS = {r: tuple(G[0][r][0][:2]) for r in ('England', 'Scotland', 'Wales', 'Northern Ireland') if G[0].get(r)}
    theirs = set()
    for i, a in enumerate(sys.argv):
        if a == '--also':
            for e in json.load(open(sys.argv[i + 1], encoding='utf-8'))['events']:
                theirs.add((e['y'], T.norm(e['d'])))
                G[5].setdefault(e['y'], []).append(T.content_words(e['d'] + ' ' + e['l']))
    recs, seen, per, skipped = [], set(), {}, []
    how = {'place': 0, 'town': 0, 'centre': 0}
    files = [(d, f) for d in pages for f in sorted(os.listdir(d)) if f.endswith('.meta.json')]
    for d, f in files:
        meta = json.load(open(os.path.join(d, f), encoding='utf-8'))
        if meta.get('status') != 200:
            continue
        src = meta.get('final') or meta['url']
        title = meta.get('title') or urllib.parse.unquote(src.rsplit('/', 1)[1]).replace('_', ' ')
        m = TITLE.match(title)
        topic, part = None, None
        if m:
            year, land = int(m.group('y')), m.group('c')
            tm = TOPICAL.match(land)
            if tm:
                land, topic = ADJ[tm.group('a')], TOPIC[tm.group('t')]
                if land is None:
                    land = 'Europe'          # a land of NO_CENTRE: only lines at a town
        elif title in NATIONAL or NATIONAL_RX.match(title):
            nm = NATIONAL_RX.match(title)
            year, land = None, NATIONAL.get(title) or (nm.group('us') or nm.group('c'))
        elif regional(title, G):
            year, (part, land) = None, regional(title, G)
        else:
            continue
        iso = country_of(land, year or 1949, G)
        if iso is False:
            skipped.append(land)
            continue
        name = f[:-len('.meta.json')]
        raw = open(os.path.join(d, name + '.raw'), encoding='utf-8', errors='replace').read()
        short = re.sub(r'^the ', '', land)
        n = 0
        lines = year_lines(raw, year, today) if year else timeline_lines(raw, today)
        for it, year, mo, dd, body in lines:
            heads = it['heads']
            body = T.clean(body).strip(' –—-:;')
            if re.match(r'^(1\d{3}|20\d{2})\s*[–—-]\s', body) or re.search(r'\bc\.\s*$', body):
                continue
            if len(body) > 2 and body[0] in '"“' and body[-1] in '"”':
                body = body[1:-1].strip()
            lst = ''
            if topic:
                secs = [heads[k].strip() for k in sorted(heads) if not MONTH_HEAD.match(heads[k].strip())]
                at = next((i for i, v in enumerate(secs) if LIST_SEC.search(v)), None)
                if at is not None:
                    lst = ', '.join(secs[at:])
            if not body or C.SKIP_LINE.search(body) or len(body.split()) < (2 if lst else 5 if m else 4) or \
                    not re.search(r'[a-z]{3}', body):
                continue
            body = body[0].upper() + body[1:]
            if not body.endswith(('.', '!', '?', '…', '”', '"', ')')):
                body += '.'
            key = (year, T.norm(body))
            if key in seen or key in G[4] or key in theirs:
                continue
            if it['links'] and (year, it['links'][0][0]) in G[4]:
                continue
            if T.same_as_ours(year, body, G):
                continue
            seen.add(key)
            e = {'d': body}
            cands = [mm.group(1).strip() for mm in T.PLACE.finditer(body)] + [lt for lt, _ in it['links']]
            got = T.place(e, it['links'], G, cands)
            town = None
            if iso and not (got == 'place' and e['mc'] == iso):
                # a town of the country the line names: "in Kharagpur", "located in Yubari, Hokkaido",
                # "near Kotagiri", "broadcasting from Calicut"
                named = [mm.group(1) for mm in T.PLACE.finditer(body)]
                # "from X" only where the line names no place with "in" or "at" ("broadcasting from Calicut";
                # not "… from Malabar District killed … in Salem Central Prison")
                for c in named + re.findall(r'\bnear\s+([A-Z][\w\'’\-]+(?:\s+[A-Z][\w\'’\-]+)?)', body) + \
                        ([] if named else re.findall(r'\bfrom\s+([A-Z][\w\'’\-]+(?:\s+[A-Z][\w\'’\-]+)?)', body)):
                    c = re.sub(r'^the\s+', '', c.split(',')[0].strip()).rstrip('.')
                    if c and c not in G[1] and c != land:
                        pt = towns.point(c, iso)
                        if pt:
                            town = (c, pt)
                            break
            if town:
                for k in ('mi',):
                    e.pop(k, None)
                e['lo'], e['la'], e['mc'], e['loc'] = town[1][0], town[1][1], iso, town[0]
                how['town'] += 1
            elif got == 'place':
                how['place'] += 1        # where the line says it happened, in this country or abroad
            elif got == 'country' and e['mc'] != iso:
                continue                 # abroad, no town told
            elif topic == 'sport' or any(SPORT_SEC.search(v) for v in heads.values()):
                continue
            elif iso and part:
                pts = [p for p in G[0].get(part, []) if p[2] == iso]
                if not pts:
                    continue            # a part we have no point for: only its lines at a town
                for k in ('loc', 'ap', 'mi'):
                    e.pop(k, None)
                e['lo'], e['la'] = pts[0][0], pts[0][1]
                e['mc'], e['mi'] = iso, 1
                how['centre'] += 1
            elif iso and (land in REGIONS or iso in G[2]):
                for k in ('loc', 'ap', 'mi'):
                    e.pop(k, None)
                e['lo'], e['la'] = REGIONS[land] if land in REGIONS else G[2][iso]
                e['mc'], e['mi'] = iso, 1
                how['centre'] += 1
            else:
                continue
            gs = C.topics_of(body)
            if topic and topic not in gs:
                gs = [k for k in TOP_ORDER if k in gs or k == topic]
            label = T.label_of(body)
            if part and part.lower() not in body.lower():
                label = label.rstrip('.') + ' (' + part + ')'
            told = lst + ': ' + body if lst else body
            rid = 'tpcy' + str(year) + '-' + hashlib.sha1((title + '|' + body).encode()).hexdigest()[:8]
            rec = {'i': rid, 'l': label, 'y': year, 't': C.kind_of(told, gs), 's': 2, 'src': src,
                   'srcn': title, 'uv': 1, 'wx': 1, 'd': told, 'lo': e['lo'], 'la': e['la'], 'mc': e['mc']}
            # the second date column of a Nepalese table is the Nepali year, 56 or 57 ahead of ours
            if it.get('y2') and not (iso == 'NP' and it['y2'] - year in (56, 57)):
                rec['y2'] = it['y2']
            if mo:
                rec['m'] = mo
            if mo and dd:
                rec['dd'] = dd
            if e.get('mi'):
                rec['mi'] = 1
            else:
                rec['ap'] = 1
                rec['loc'] = e['loc']
            if gs:
                rec['g'] = gs
            if report:
                rec['_sec'] = ' / '.join(heads[k] for k in sorted(heads))
            rec['_rank'] = (0 if not rec.get('mi') else 1, len(recs))
            rec['_page'] = title
            rec['_cap'] = TOPIC_CAP if topic else YEAR_CAP
            recs.append(rec)
            G[5].setdefault(year, []).append(T.content_words(body + ' ' + label))
            n += 1
        per[short] = per.get(short, 0) + n
    # at most YEAR_CAP a year: the articles of the year in turn, each giving its lines placed at a town first
    by_year, kept = {}, []
    for e in recs:
        by_year.setdefault((e['y'], e['_cap']), {}).setdefault(e['_page'], []).append(e)
    capped = 0
    for (y, cap), pages_ in by_year.items():
        queues = [sorted(v, key=lambda e: e['_rank']) for _, v in sorted(pages_.items(), key=lambda kv: len(kv[1]))]
        take, k = [], 0
        while len(take) < cap and any(k < len(q) for q in queues):
            for q in queues:
                if k < len(q) and len(take) < cap:
                    take.append(q[k])
            k += 1
        capped += sum(len(q) for q in queues) - len(take)
        kept += take
    recs = kept
    for e in recs:
        e.pop('_rank', None)
        e.pop('_page', None)
        e.pop('_cap', None)
    print(capped, 'lines over the caps of', YEAR_CAP, 'and', TOPIC_CAP, 'a year left out')
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    source = ('Wikipedia (CC BY-SA 4.0): the "YEAR in COUNTRY" articles and the countries\' timelines, as '
              'tools/country_years.py reads them')
    # a record to a line, and parts of at most PART_MB each (OUT.json, OUT_2.json, …), years in order: GitHub
    # warns of a file over 50 MB
    lines = [json.dumps(e, ensure_ascii=False) for e in recs]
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
        name = out if i == 0 else f'{stem}_{i + 1}.json'
        with open(name, 'w', encoding='utf-8') as fh:
            fh.write('{"source": ' + json.dumps(source, ensure_ascii=False) + ', "events": [\n')
            fh.write(',\n'.join(part) + '\n]}\n')
        print('wrote', name, len(part), 'records')
    print(len(recs), 'records;', how, ';', ', '.join(f'{k} {v}' for k, v in sorted(per.items(), key=lambda kv: -kv[1])))
    if skipped:
        from collections import Counter
        print('not countries:', ', '.join(f'{k} {v}' for k, v in Counter(skipped).most_common(60)))


if __name__ == '__main__':
    main()
