#!/usr/bin/env python3
"""Records from the infoboxes of Wikipedia's articles on places, buildings, institutions and groups: when a theatre,
a stadium, a museum, a library, a station or a university opened (or was founded, built, completed) and closed,
when a band was formed, when a town was founded or incorporated, when an album or a song was recorded (at the
town of its studio), each at its own place.

    python3 tools/dump_places.py SCAN_DIR OUT.json --data data [--report]

SCAN_DIR holds the lines tools/dump_scan.py wrote from each data file of the English Wikipedia
"pages-articles-multistream" dump (dumps.wikimedia.org; the text is Wikipedia's, CC BY-SA 4.0). A record is made
from an article when:
  - its infobox is of a kind listed in KINDS (a venue, a theatre, a museum, a library, a university, a band, a
    town, …; not a person, a ship, a school or a road);
  - a date field of the infobox gives a year, from 1 to this year, and not as "c.", a decade or a century
    ("opened = {{start date|1971|9|8}}", "established_date1 = 1837"; a band's first year of "years_active");
  - the place is its coordinates (the infobox's, or the {{coord}} shown at the article's title), else the town
    its infobox names (a band's "origin", a company's "founded = 1906 in [[Wabash, Indiana]]"), as our own events
    already place that town (tools/topic_years.py's gazetteer); a country alone is not a place here.
A record's ("Infobox album", "Infobox song") is placed at the town its "studio" (else "recorded") field names, in the
year that field gives first, and tells where and when it was recorded and the year it was released.
The record tells the article's first sentence and the date the infobox gives, and cites the revision read
(https://en.wikipedia.org/w/index.php?title=…&oldid=…). Its kind is 'founding' (an opening, a founding, a
building), 'culture' (a recording) or 'other' (a closing, a demolition); its topics are the kind's (a stadium is sport, a theatre stage,
a cinema screen, a museum art or science, a library books, …) and those its first sentence names. A record is
left out when our events (or the other added records) already have the article in that year.

The id is 'tpw' + year + a hash of the title and the field, so it stays the same while they do;
tools/event_patch.py removes one the file no longer has. OUT.json is split into parts of PART_MB at most
(OUT.json, OUT_2.json, …), one record a line.
"""
import datetime
import glob
import hashlib
import html
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import topic_years as T          # noqa: E402  the gazetteer, place(), clean(), the duplicate checks
import topics as TOP             # noqa: E402  the topic words
import wiki_dump as W            # noqa: E402  wikitext to text
from geo import PolyIndex        # noqa: E402

WIKI = 'https://en.wikipedia.org/w/index.php?title={}&oldid={}'
PART_MB = 30
NEAR = 0.12        # degrees: a point this near a town of our events is told as in it (about 13 km)
YEAR_CAP = 3000     # records a year at most (a recent year's file of events must stay quick to load)
# which go first when a year has more: the places in the topics' filters, then the rest
PRIORITY = ['event', 'theatre', 'cinema', 'venue', 'museum', 'library', 'band', 'album', 'club', 'station_air', 'label', 'press',
            'festival', 'lab', 'garden', 'university', 'building', 'transport', 'park', 'town', 'org']
TODAY = datetime.date.today()

# infobox name (lowercased, as its start) -> (kind of place, topics it always has)
KINDS = [
    (r'(?:stadium|sports venue|arena|racecourse|race ?track|motorsport venue|cricket ground|ballpark|velodrome|'
     r'golf (?:course|club|facility)|ice rink|sports complex|sports facility)', 'venue', ['sport']),
    (r'venue', 'venue', []),
    (r'(?:theatre|theater|opera house|concert hall|music venue|nightclub)', 'theatre', ['stage']),
    (r'(?:cinema|movie theater|film studio)', 'cinema', ['screen']),
    (r'(?:museum|art museum|gallery|art gallery)', 'museum', ['art']),
    (r'library', 'library', ['books']),
    (r'(?:observatory|telescope|planetarium|laboratory|research institute|scientific organization)', 'lab',
     ['science']),
    (r'(?:zoo|aquarium|botanical garden|garden)', 'garden', ['science']),
    (r'(?:university|college|academic|conservatory|music school|art school|seminary|school(?! district))',
     'university', []),
    (r'(?:musical artist|band|orchestra|choir|musical ensemble)', 'band', ['music']),
    (r'(?:album|single|song|ep)', 'album', ['music']),
    (r'(?:football club|sports team|rugby (?:league|union) club|basketball club|ice hockey team|'
     r'gridiron football team|baseball team|sports club|cricket team|sport team)', 'club', ['sport']),
    (r'(?:radio station|tv station|television station|television channel|broadcasting network|radio network)',
     'station_air', ['screen']),
    (r'(?:newspaper|magazine|publisher|publishing company)', 'press', ['books']),
    (r'(?:record label)', 'label', ['music']),
    (r'(?:festival|film festival|music festival|recurring event)', 'festival', []),
    (r'(?:amusement park|theme park|water park|park|historic park|protected area)', 'park', []),
    (r'(?:building|skyscraper|high-rise|tower|hotel|shopping mall|department store|historic building|landmark|'
     r'castle|palace|monument|memorial|lighthouse|historic site|nrhp|mill|power station|nuclear power station|'
     r'hospital|prison|fort|military installation|square|statue|church|religious building|mosque|temple|'
     r'hindu temple|buddhist temple|cathedral|synagogue|monastery|abbey|gurdwara|shrine)', 'building', []),
    (r'(?:bridge|tunnel|dam|canal|station|railway station|metro station|airport|port|rail line|tram network|'
     r'rapid transit|public transit|light rail)', 'transport', []),
    (r'(?:settlement|uk place|australian place|german place|italian comune|french commune|city|town|village|'
     r'municipality|ort|swiss town|indian jurisdiction|u\.s\. county|county)', 'town', []),
    (r'(?:company|brewery|winery|organization|organisation|non-profit|ngo|trade union|political party|'
     r'government agency|airline|bank)', 'org', []),
]
# infoboxes of an event: its kind of event (the record's 't') and topics
EVENTS = [
    (r'(?:military conflict|military operation|battle)', 'battle', []),
    (r'(?:civilian attack|terrorist attack|attack|mass shooting|massacre|mass murder|assassination)', 'violence', []),
    (r'(?:earthquake|storm|hurricane|tropical cyclone|weather event|flood|wildfire|fire|explosion|disaster|'
     r'aircraft occurrence|airliner accident|aviation accident|rail accident|accident|shipwreck|'
     r'eruption|volcanic eruption|tsunami|landslide|avalanche|industrial disaster|mining disaster)', 'disaster', []),
    (r'(?:civil conflict|protest|riot|revolution|uprising|strike|demonstration)', 'revolt', []),
    (r'(?:epidemic|pandemic|disease outbreak|outbreak)', 'epidemic', []),
    (r'(?:football match|sports event|match|race|tournament|bout|boxing match|horse race|olympic event)', 'other',
     ['sport']),
    (r'(?:concert)\b(?! tour)', 'culture', ['music']),
    # a game, a race, a card of bouts, a tournament of one place, a draft (a games' events one by one are not
    # told: "Sambo at the 2018 Asian Games – Men's 52 kg")
    (r'(?:tennis event|tennis tournament year|padel tournament event|wrestling event|professional wrestling event|'
     r'mma event|grand prix race report|grand prix motorcycle race report|nascar race report|'
     r'american championship car race report|v8 supercar race report|superbike race report|world rx event report|'
     r'wec race|speedway grand prix event|isle of man tt races|cycling championships?|xc championships|'
     r'cross country championships|athletics competition|athletics championships|cricket series|'
     r'sports? tournament|sport event|basketball game|ice hockey game|canadian football game|'
     r'rugby league football match|australian rules football match|australian rules football grand final|'
     r'nfl single game|nfl game|nflchamp|super bowl|pro bowl|world bowl|gridiron football single game|'
     r'american football game|mlb all-star game|nba all-star game|wnba all-star game|baseball game|'
     r'world series expanded|baseball championship series|baseball championship tournament|japan series|'
     r'ncaa basketball game|ncaabasketballsinglegame|cricket final|limited overs final|rugby match|'
     r'rugby tournament|mlb home run derby|sports draft|npf draft|ski tour report|sports competition event|'
     r'multi-sport competition event|(?:asian|commonwealth|pan american|southeast asian|sea|world|paralympic|'
     r'universiade) games event|paralympic event|universiade event|judo competition event|swimming event|'
     r'skating event|gaa championship)', 'other', ['sport']),
    (r'(?:halftime show)', 'culture', ['music']),
    (r'(?:golf tournament|cycling race|athletics race|marathon)', 'other', ['sport']),
    (r'(?:beauty pageant)', 'culture', []),
    (r'(?:referendum|election)', 'politics', []),
    (r'(?:public transit accident)', 'disaster', []),
    (r'(?:award|awards|award ceremony|convention|film or theatre festival)', 'culture', []),
    (r'(?:national political convention|leadership election|speech)', 'politics', []),
    (r'(?:aircraft accident|aircraft crash)', 'disaster', []),
    (r'(?:military attack)', 'violence', []),
    (r'(?:event|news event|historical event|conference|summit|treaty)', 'other', []),
]
# an award ceremony's field, from its name
AWARD_TOPICS = [
    (r'Grammy|Billboard|Juno Award|Brit Award|MTV|American Music Award|Country Music|ARIA Music|Echo Award|'
     r'Eurovision|Mercury Prize|Polaris|Soul Train|BET Award|Melon Music|Golden Disc|Mnet', 'music'),
    (r'Tony Award|Olivier Award|Drama Desk|Obie Award|Helpmann', 'stage'),
    (r'Academy Award|Golden Globe|BAFTA|British Academy (?:Film|Television)|Emmy|César|Screen Actors|'
     r'Critics\' Choice|Streamy|Saturn Award|Golden Raspberry|National Film Award|Filmfare|Goya Award|'
     r'David di Donatello|Asian Film Award|Golden Horse|Hong Kong Film Award|Blue Dragon|Japan Academy|'
     r'Independent Spirit|Annie Award|Genie Award|Canadian Screen|AACTA|Kids\' Choice|Teen Choice|'
     r'Logie|Peabody|Zee Cine|IIFA|Screen Award|Star Screen|Nandi Award|SIIMA|Baeksang', 'screen'),
    (r'Hugo Award|Nebula Award|Booker|Pulitzer|National Book|Newbery|Caldecott', 'books'),
]
EVENT_RX = [(re.compile('^' + rx + r'\b', re.I), t, g) for rx, t, g in EVENTS]
KIND_RX = [(re.compile('^' + rx + r'\b', re.I), k, g) for rx, k, g in KINDS]

RELIGIOUS = re.compile(r'^(?:church|religious building|mosque|temple|hindu temple|buddhist temple|cathedral|'
                       r'synagogue|monastery|abbey|gurdwara|shrine)\b', re.I)
# fields that date a beginning, by what they tell (the first a page has is the one read)
OPEN_FIELDS = [
    (('opened', 'opening', 'opening_date', 'open_date', 'opened_date', 'date_opened', 'inaugurated',
      'inauguration'), 'opens'),
    (('first_air_date', 'airdate', 'launch_date', 'launched'), 'goes on the air'),
    (('first_issue', 'publishing_start'), 'first published'),
    (('founded', 'founded_date', 'founded_year', 'year_founded', 'established', 'established_date',
      'establishment', 'foundation', 'formed', 'formation', 'origin_date'), 'founded'),
    (('completed', 'completion_date', 'complete', 'year_completed'), 'completed'),
    (('built', 'year_built', 'yearbuilt', 'built_date'), 'built'),
    (('dedicated',), 'dedicated'),
]
CLOSE_FIELDS = [
    (('closed', 'closing_date', 'close', 'closed_date'), 'closes'),
    (('demolished',), 'demolished'),
    (('defunct', 'dissolved', 'disbanded', 'abolished'), 'dissolved'),
]
# a town's "established_titleN = Incorporated (city)" with its "established_dateN"
SETTLE = [(r'^found', 'founded'), (r'^settl', 'settled'), (r'^incorporat\w*\s*\(?\s*(?:as\s+(?:a\s+)?)?(city|town|'
          r'village|borough)', r'incorporated as a \1'), (r'^incorporat', 'incorporated'), (r'^charter', 'chartered'),
          (r'^establish', 'established'), (r'^city (?:status|rights|charter)', 'becomes a city')]
UNSURE = re.compile(r'\bc\.|circa|\bca\.|century|\d0s\b|\bBC\b|\bBCE\b|\?|unknown|approx|before|after|around|'
                    r'\{\{\s*(?:circa|c\.|floruit|fl\.)', re.I)
MONTHS = T.MONTHS
MON_RX = '(' + '|'.join(m.capitalize() for m in MONTHS) + '|' + '|'.join(m[:3].capitalize() for m in MONTHS) + r')\.?'


def text_of(v):
    """A field's wikitext as plain text."""
    v = re.sub(r'<ref[^>]*/>|<ref[^>]*>.*?</ref>|<ref[^>]*>.*$|<[^>]+>', ' ', v, flags=re.S)   # a ref cut short too
    h = W.to_html(v, {})
    return T.clean(html.unescape(re.sub(r'<[^>]+>', ' ', h)))


def mon_num(s):
    s = s.lower().rstrip('.')
    for i, m in enumerate(MONTHS):
        if m.startswith(s[:3]):
            return i + 1
    return 0


DATE_TPL = re.compile(r'\{\{\s*(?:start[ _]date(?:[ _]and[ _](?:age|years? ago))?|end[ _]date(?:[ _]and[ _]age)?|'
                      r'opening[ _]date|dts|date|birth[ _]date|start[ _]and[ _]end[ _]dates?|film[ _]date|'
                      r'start[ _]date[ _]text)\s*\|([^{}]*)\}\}', re.I)


def date_in(v):
    """(year, month, day) a field's value gives first, or None (a doubtful date: None)."""
    v = re.sub(r'<ref[^>]*/>|<ref[^>]*>.*?</ref>|<ref[^>]*>.*$|<!--.*?-->', ' ', v, flags=re.S)
    if UNSURE.search(v):
        return None
    m = DATE_TPL.search(v)
    if m:
        a = [x.strip() for x in m.group(1).split('|') if '=' not in x and x.strip()]
        try:
            y = int(a[0])
            mo = int(a[1]) if len(a) > 1 and a[1].isdigit() else (mon_num(a[1]) if len(a) > 1 else 0)
            d = int(a[2]) if len(a) > 2 and a[2].isdigit() else 0
            if m.start() == 0 or not re.search(r'\b\d{3,4}\b', v[:m.start()]):
                return check(y, mo, d)
        except (ValueError, IndexError):
            pass
    t = text_of(v)
    # a range in one year: its first day ("1 July – 18 November 1916", "July 1 – November 18, 1916",
    # "March–April 1965")
    m = re.search(r'\b(\d{1,2})\s+' + MON_RX + r'\s*[–—-]\s*\d{1,2}\s+' + MON_RX + r',?\s+(\d{3,4})\b', t)
    if m:
        return check(int(m.group(4)), mon_num(m.group(2)), int(m.group(1)))
    m = re.search(r'\b' + MON_RX + r'\s+(\d{1,2})\s*[–—-]\s*' + MON_RX + r'\s+\d{1,2},?\s+(\d{3,4})\b', t)
    if m:
        return check(int(m.group(4)), mon_num(m.group(1)), int(m.group(2)))
    m = re.search(r'\b(\d{1,2})\s*[–—-]\s*\d{1,2}\s+' + MON_RX + r',?\s+(\d{3,4})\b', t)     # "26–29 November 2008"
    if m:
        return check(int(m.group(3)), mon_num(m.group(2)), int(m.group(1)))
    m = re.search(r'\b' + MON_RX + r'\s+(\d{1,2})\s*[–—-]\s*\d{1,2},?\s+(\d{3,4})\b', t)     # "November 26–29, 2008"
    if m:
        return check(int(m.group(3)), mon_num(m.group(1)), int(m.group(2)))
    m = re.search(r'\b' + MON_RX + r'\s*[–—-]\s*' + MON_RX + r',?\s+(\d{3,4})\b', t)
    if m:
        return check(int(m.group(3)), mon_num(m.group(1)), 0)
    for rx, order in ((r'\b' + MON_RX + r'\s+(\d{1,2}),?\s+(\d{3,4})\b', 'mdy'),
                      (r'\b(\d{1,2})\s+' + MON_RX + r',?\s+(\d{3,4})\b', 'dmy'),
                      (r'\b' + MON_RX + r',?\s+(\d{3,4})\b', 'my'),
                      (r'\b(\d{4})-(\d{2})-(\d{2})\b', 'iso'),
                      (r'(?<![\d/.-])(\d{3,4})(?![\d/.-]|\s*(?:km|m\b|ft|seats|people|%))', 'y')):
        m = re.search(rx, t)
        if not m:
            continue
        # the first date of the value only: a later one ("rebuilt 1923") is not the opening
        y4 = re.search(r'(?<!\d)\d{3,4}(?!\d)', t)
        if y4 and y4.start() < m.start() and order != 'y':
            continue
        g = m.groups()
        if order == 'mdy':
            return check(int(g[2]), mon_num(g[0]), int(g[1]))
        if order == 'dmy':
            return check(int(g[2]), mon_num(g[1]), int(g[0]))
        if order == 'my':
            return check(int(g[1]), mon_num(g[0]), 0)
        if order == 'iso':
            return check(int(g[0]), int(g[1]), int(g[2]))
        return check(int(g[0]), 0, 0)
    return None


def check(y, mo, d):
    if not (1 <= y <= TODAY.year) or not (0 <= mo <= 12) or not (0 <= d <= 31) or (d and not mo):
        return None
    if mo and d:
        try:
            if datetime.date(y, mo, d) > TODAY:
                return None
        except ValueError:
            return None
    return y, mo, d


def kind_of(box):
    for rx, t, g in EVENT_RX:
        if rx.match(box):
            return 'event', list(g)
    for rx, k, g in KIND_RX:
        if rx.match(box):
            return k, list(g)
    return None, []


def topics_of(text):
    return [k for k in TOP.TOPICS if TOP.E[k].search(text) and not (k in TOP.NOT and TOP.NOT[k].search(text))]


def first_sentence(lead):
    t = re.sub(r'\b(vs?)\.(?=\s)', r'\1', text_of(lead))       # "dos Santos vs. Tuivasa" goes on
    t = re.sub(r'\(\s*[;,]?\s*\)|\(\s*[;,][^()]*\)', '', t)     # what is left of a pronunciation or another name
    t = re.sub(r'\s+([,.;:])', r'\1', ' '.join(t.split()))
    m = re.match(r'(.{30,400}?(?:(?<=[a-z]{2})|(?<=[0-9)”"\']))\.)(?=\s+[A-Z]|$)', t)
    s = m.group(1) if m else ''
    return s if s and not s.startswith(('|', '{', '}', '!')) and len(s.split()) >= 5 else ''


def short_name(title):
    return re.sub(r'\s*\([^)]*\)$', '', title)


def links_of(v):
    return [(x.split('|')[0].strip(), (x.split('|')[-1]).strip()) for x in re.findall(r'\[\[([^\]]+)\]\]', v)
            if ':' not in x.split('|')[0]]


TOWN_FIELDS = ('city', 'town', 'location_city', 'location', 'origin', 'settlement', 'municipality', 'locale',
               'home_town', 'hometown', 'place', 'city_of_license', 'hq_location_city', 'address')


REDIR = {}      # Wikipedia redirects of place links (tools/place_redirects.py), read in main()


def town_of(f, G):
    """The town an infobox names (a link or the text of a field), as our gazetteer has it: (name, lo, la, iso)."""
    for k in TOWN_FIELDS:
        v = f.get(k)
        if not v:
            continue
        cands = []
        for t, _ in links_of(v):
            # a link that is a redirect: the article it leads to first ("[[Bombay]]": Mumbai)
            r = REDIR.get(t.split('#')[0].replace('_', ' ').strip()[:1].upper() + t.split('#')[0].replace('_', ' ').strip()[1:])
            cands += [r, t] if r else [t]
        txt = text_of(v)
        cands.append(txt)
        cands.append(txt.split(',')[0].strip())
        for c in cands:
            c = c.strip()
            if not c or c in G[1]:
                continue
            e = {'d': c}
            if T.place(e, [], G, [c]) == 'place' and (e.get('loc') or c) not in G[3] and \
                    (e.get('loc') or c) not in G[1]:
                got = e.get('loc') or c, e['lo'], e['la'], e['mc']
                if ', ' in c:
                    # "Chelsea, London": a district the gazetteer has only elsewhere; the town after it holds it
                    rest = c.split(', ', 1)[1]
                    e2 = {'d': rest}
                    if rest not in G[1] and rest not in G[3] and T.place(e2, [], G, [rest]) == 'place' and \
                            (abs(e2['lo'] - got[1]) > 1 or abs(e2['la'] - got[2]) > 1):
                        return e2.get('loc') or rest, e2['lo'], e2['la'], e2['mc']
                return got
    return None


def place_in(v, G):
    """A town in the pieces of a field's text ("Westbeach Recorders, Los Angeles, California", "(New York, New
    York)"): a piece with the next one as its state or country, else alone."""
    t = text_of(v)
    pieces = [x.strip() for x in re.split(r'[,()\n;*]|\s[–-]\s', t) if x.strip()]
    def one(c):
        if c in G[1] or c in G[3] or len(c) < 3:
            return None
        e = {'d': c}
        if T.place(e, [], G, [c]) == 'place' and (e.get('loc') or c) not in G[3] and (e.get('loc') or c) not in G[1]:
            return e.get('loc') or c, e['lo'], e['la'], e['mc']
        return None
    for i, x in enumerate(pieces):
        nxt = pieces[i + 1] if i + 1 < len(pieces) else None
        got = (one(x + ', ' + nxt) if nxt else None) or one(x)
        if got:
            # "Chelsea, London": a district the gazetteer has only elsewhere; the town after it holds it
            after = one(nxt) if nxt else None
            if after and (abs(after[1] - got[1]) > 1 or abs(after[2] - got[2]) > 1):
                return after
            return got
    return None


def founded_place(v, G):
    """A company's "founded = 1906 in [[Wabash, Indiana]]": the town it names after the date."""
    for t, _ in links_of(v):
        if t in G[1] or t in G[3]:
            continue
        e = {'d': t}
        if T.place(e, [], G, [t]) == 'place' and (e.get('loc') or t) not in G[3]:
            return e.get('loc') or t, e['lo'], e['la'], e['mc']
    return None


def main():
    args = [a for i, a in enumerate(sys.argv[1:]) if not a.startswith('--') and sys.argv[i] != '--data']
    scan_dir, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    report = '--report' in sys.argv
    G = T.gazetteer(data)
    import people_places as PP
    PP.load_towns(data)
    REDIR.update(PP.REDIR)

    def cat_town(cats):
        """The town the article's categories put it in ("Schools in Pune", "Companies based in Kano"), when they
        name one town only (a country, a US state, a district or a province named so is not a town)."""
        found = {}
        for c in cats:
            m = re.match(r'^[A-Z][^()]*? (?:in|based in) ([^()]+?)(?: \([^)]*\))?$', c)
            if not m:
                continue
            x = m.group(1).strip()
            if not x or x[0].isdigit() or x in G[1] or x in G[3] or PP.ADMIN.search(x) or \
                    re.search(r'\b(?:district|county|province|state|region|division|governorate|prefecture|'
                              r'oblast|krai|area|metropolitan|island|valley|coast|world|century)\b', x, re.I):
                continue
            tw = PP.town('[[' + x + ']]', G)
            if tw:
                found.setdefault((round(tw[1]), round(tw[2])), tw)
        return next(iter(found.values())) if len(found) == 1 else None
    mod = json.load(open(os.path.join(data, 'base', 'modern.json'), encoding='utf-8'))
    mod_index = PolyIndex([(f['properties']['iso'], f['geometry']) for f in mod['features']])
    # the other added records: an article they already tell in a year is not told again
    theirs = set()
    added = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'curated', 'added')
    out_base = os.path.basename(out)[:-5]
    for p in sorted(glob.glob(os.path.join(added, '*.json'))):
        b = os.path.basename(p)[:-5]
        if b == out_base or re.match(re.escape(out_base) + r'_\d+$', b):
            continue
        for e in json.load(open(p, encoding='utf-8'))['events']:
            nm = re.sub(r'\s+(?:opens|founded|formed|established|completed|built|closes|is founded|'
                        r'is established)\b.*$', '', e['l'])
            theirs.add((e['y'], T.norm(nm)))
            if e.get('w'):
                theirs.add((e['y'], T.norm(e['w'])))
    # and our events' own names ("Battle of the Somme")
    for fn in os.listdir(os.path.join(data, 'events')):
        if re.match(r'-?\d+_-?\d+\.json$', fn):
            for e in json.load(open(os.path.join(data, 'events', fn), encoding='utf-8'))['events']:
                if not e['i'].startswith('tpw'):
                    theirs.add((e['y'], T.norm(e['l'])))
    from collections import Counter
    # the towns of Natural Earth's populated places and of the US census table (tools/curated/places_ne.json,
    # places_us.json), for a point the infobox names no town for: the nearest within NEAR degrees
    grid = {}
    cur = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'curated')
    for nm, _, _, iso, lo_, la_, _ in json.load(open(os.path.join(cur, 'places_ne.json'), encoding='utf-8'))['places']:
        grid.setdefault((int(lo_ // 1), int(la_ // 1)), []).append((lo_, la_, iso, nm))
    for nm, st, lo_, la_, pop in json.load(open(os.path.join(cur, 'places_us.json'), encoding='utf-8'))['places']:
        if pop >= 10000:
            grid.setdefault((int(lo_ // 1), int(la_ // 1)), []).append((lo_, la_, 'US', nm))

    def near_town(lo, la, mc):
        best, bn = NEAR * NEAR, None
        for gx in (int(lo // 1) - 1, int(lo // 1), int(lo // 1) + 1):
            for gy in (int(la // 1) - 1, int(la // 1), int(la // 1) + 1):
                for x, y, iso, nm in grid.get((gx, gy), ()):
                    d = (x - lo) ** 2 + (y - la) ** 2
                    if iso == mc and d < best:
                        best, bn = d, nm
        return bn
    stats, per_kind = Counter(), Counter()
    recs, seen = [], set()
    files = sorted(glob.glob(os.path.join(scan_dir, '*.jsonl')))
    for fp in files:
        for line in open(fp, encoding='utf-8'):
            try:
                p = json.loads(line)
            except ValueError:
                continue
            kind, gs0 = kind_of(p['box'])
            if not kind:
                stats['kind not taken'] += 1
                continue
            f = p['f']
            title = p['title']
            if re.match(r'^(?:List|Lists|Timeline|History) of ', title):
                continue
            if kind == 'town' and re.search(r'\b(?:District|Raion|Subdistrict|Tehsil|Mandal|Block|Ward)$',
                                            short_name(title)):
                stats['district'] += 1      # an administrative district's creation is not told
                continue
            if kind == 'band' and p['box'].startswith('musical artist') and \
                    'group' not in (f.get('background') or '').lower():
                stats['solo artist'] += 1
                continue
            events = []
            if kind == 'event':
                if ' – ' in title and re.search(r' at the \d{4} ', title):
                    stats['one event of games'] += 1
                    continue
                dv = f.get('date') or f.get('start_date') or f.get('first') or ''
                d = date_in(dv)
                if not d and not re.search(r'(?<!\d)\d{3,4}(?!\d)', text_of(dv)):
                    # "date = July 7" in "2002 Molson Indy Toronto": the year the title gives
                    ty = re.match(r'^(\d{4})(?:\s|–)', title)
                    if ty and re.search(MON_RX, text_of(dv)):
                        dv = text_of(dv) + ' ' + ty.group(1)
                        d = date_in(dv)
                yrs = {int(x) for x in re.findall(r'(?<!\d)(\d{4})(?!\d)', text_of(dv))}
                if not d or len(yrs) > 1 and max(yrs) - min(yrs) > 1:
                    stats['no date' if not d else 'event of years'] += 1      # a war is not told at one point
                    continue
                ev_t = next(t for rx, t, g in EVENT_RX if rx.match(p['box']))
                if re.match(r'(?:golf tournament|cycling race|athletics race|marathon)\b', p['box']) and \
                        not re.match(r'^\d{4}\s', title):
                    stats['a race held every year'] += 1      # "Riga Marathon": the race, not one year's race
                    continue
                if ev_t == 'other' and not gs0:     # an "Infobox event" that its name tells the kind of
                    if re.search(r'disaster|crash|derail\w*|explosion|fire|flood|earthquake|collapse|sinking',
                                 title, re.I):
                        ev_t = 'disaster'
                    elif re.search(r'massacre|shooting|bombing|attack|killing|murder|assassination|lynching',
                                   title, re.I):
                        ev_t = 'violence'
                events.append(('', 'date', d, ev_t))
            elif kind == 'album':
                # a record: where it was recorded (the town of its studio, else of the "recorded" field), when
                rec = f.get('recorded') or ''
                d = date_in(rec)
                if not d:
                    stats['no date'] += 1
                    continue
                y = d[0]
                months = re.findall(MON_RX, text_of(rec))
                mo = d[1] if len(set(months)) == 1 and re.search(r'(?<!\d)%d(?!\d)' % y, text_of(rec)) and \
                    len(re.findall(r'(?<!\d)\d{4}(?!\d)', text_of(rec))) == 1 else 0
                dd = d[2] if mo and not re.search(r'[–-]', text_of(rec)) else 0
                tw = None
                for k in ('studio', 'venue', 'recorded'):
                    if f.get(k):
                        tw = town_of({'location': f[k]}, G) or place_in(f[k], G)
                        if tw:
                            break
                if not tw:
                    stats['no place'] += 1
                    continue
                artist = re.sub(r'\s*\([^)]*\)', '', text_of(f.get('artist') or '')).strip(' ,;*')
                events.append(('recorded', 'recorded', (y, mo, dd), 'culture'))
            elif kind == 'town':
                for i in ['', '1', '2', '3', '4']:
                    tt, dv = f.get('established_title' + i), f.get('established_date' + i)
                    if not (tt and dv):
                        continue
                    tt = text_of(tt).lower()
                    for rx, verb in SETTLE:
                        m = re.match(rx, tt)
                        if m:
                            d = date_in(dv)
                            if d:
                                events.append((m.expand(verb) if '\\' in verb else verb, 'established_date' + i, d,
                                               'founding'))
                            break
                    if events:
                        break
                # a date whose title is told but not one of SETTLE ("First mentioned") is not a founding; an
                # administrative district's creation is not told
                if not events and not any(k.startswith('established_title') for k in f):
                    for keys, verb in OPEN_FIELDS:
                        if verb in ('founded',):
                            for k in keys:
                                if f.get(k):
                                    d = date_in(f[k])
                                    if d:
                                        events.append(('founded', k, d, 'founding'))
                                    break
            else:
                for keys, verb in OPEN_FIELDS:
                    k = next((k for k in keys if f.get(k)), None)
                    if not k:
                        continue
                    d = date_in(f[k])
                    if d:
                        if kind == 'band' and verb == 'founded':
                            verb = 'formed'
                        events.append((verb, k, d, 'religion' if RELIGIOUS.match(p['box']) else 'founding'))
                        break
                if kind == 'band' and not events and f.get('years_active'):
                    d = date_in(f['years_active'])
                    if d:
                        events.append(('formed', 'years_active', d, 'founding'))
                for keys, verb in CLOSE_FIELDS:
                    k = next((k for k in keys if f.get(k)), None)
                    if not k or re.match(r'^\s*(?:no|n/?a|present|active|—|-)\s*$', text_of(f[k]), re.I):
                        continue
                    d = date_in(f[k])
                    if d and (not events or d[0] >= events[0][2][0]):
                        if kind == 'band':
                            verb = 'disbanded'
                        events.append((verb, k, d, 'other'))
                        break
            if not events:
                stats['no date'] += 1
                continue
            # the place
            loc = None
            if kind == 'album':
                loc, lo, la, mc = tw
            elif 'c' in p:
                la, lo = p['c']
                mc = mod_index.nearest(lo, la, 0.8)
                if not mc:
                    stats['point at sea'] += 1
                    continue
                tw = town_of(f, G)
                if tw and abs(tw[1] - lo) < 1.0 and abs(tw[2] - la) < 1.0:
                    loc = tw[0]
                else:
                    loc = near_town(lo, la, mc)
            else:
                tw = None
                if kind == 'org':
                    fv = next((f[k] for k in ('founded', 'foundation', 'formation') if f.get(k)), '')
                    tw = founded_place(fv, G)
                elif kind in ('band', 'club', 'station_air', 'press', 'label', 'festival', 'university', 'venue',
                              'theatre', 'museum', 'library', 'cinema', 'building', 'event'):
                    if kind == 'event':
                        # an event: the town its city (location, venue, …) field names first, checked against
                        # the country, US state or region it names after it ("[[Brooklyn, Michigan]]" is not New
                        # York's Brooklyn, "[[Durango, Colorado]]" not Mexico's; tools/people_places.py town())
                        tw = None
                        for k in ('city', 'location', 'location_city', 'venue', 'stadium', 'arena', 'place'):
                            if f.get(k):
                                tw = PP.town(f[k], G)
                                if tw:
                                    break
                    else:
                        tw = town_of(f, G)
                if not tw and kind not in ('town',):
                    # the town its categories name ("Sports venues in Kano")
                    tw = cat_town(p.get('cats') or [])
                    if tw:
                        stats['placed by its categories'] += 1
                if not tw:
                    stats['no place'] += 1
                    continue
                loc, lo, la, mc = tw
            sent = first_sentence(p.get('lead') or '')
            name = short_name(title)
            if sent.startswith((',', '(')):
                sent = name + sent       # a name in another script left out: ", commonly referred to as …"
            # the sentence is about the article's subject: it names it (a word of the title at least)
            words = [w for w in re.findall(r'\w{4,}', name.lower()) if w not in ('city', 'town', 'county')]
            if not sent or (words and not any(w in sent.lower() for w in words)):
                stats['no first sentence'] += 1
                continue
            gs = list(gs0)
            # the topics the sentence gives what the place is ("… is a nightclub and music venue in …"), not
            # those of what it is near ("… a mosque close to Arsenal Football Club's stadium")
            m = re.search(r'\b(?:is|was|are|were)\s+(?:(?:a|an|the|one of the)\s+)?((?:\S+\s+){0,7}\S+)', sent)
            # (an accident, an attack or a battle: no topic from its words, "a Lockheed aircraft")
            words = m.group(1) if m and not (kind == 'event' and events[0][3] not in ('other', 'culture')) else ''
            if kind == 'event' and events[0][3] == 'culture' and not gs0:
                words += ' ' + name      # an award ceremony: the "Grammy Awards", the "Academy Awards" of its name
                for rx, g in AWARD_TOPICS:
                    if re.search(rx, name) and g not in gs:
                        gs.append(g)
            for g in topics_of(words):
                if g not in gs:
                    gs.append(g)
            if kind == 'museum' and re.search(r'science|natural history|technology|aviation|railway|transport|'
                                              r'space|maritime|nature', sent, re.I) and 'science' not in gs:
                gs.append('science')
                if 'art' in gs and not re.search(r'\bart\b|arts\b', sent, re.I):
                    gs.remove('art')
            if kind == 'theatre' and re.search(r'cinema|movie theat|film', sent, re.I) and 'screen' not in gs:
                gs.append('screen')
            if kind == 'venue' and not gs:
                gs = ['sport'] if re.search(r'stadium|arena|ballpark|field|ground|racecourse|sport', sent, re.I) \
                    else []
            gs = [g for g in T.TOPICS_ORDER if g in gs]
            q = urllib.parse.quote(title.replace(' ', '_'), safe='')
            src = WIKI.format(q, p['rev'])
            for verb, field, (y, mo, dd), t in events:
                key = (y, T.norm(name))
                if key in seen or key in theirs or (y, title) in G[4] or (y, T.norm(title)) in theirs:
                    stats['have it'] += 1
                    continue
                seen.add(key)
                when = (f'{dd} {MONTHS[mo - 1].capitalize()} {y}' if dd else
                        f'{MONTHS[mo - 1].capitalize()} {y}' if mo else str(y))
                what = {'opens': 'opened', 'goes on the air': 'first went on the air',
                        'first published': 'first published', 'closes': 'closed'}.get(verb, verb)
                d = f'{sent} The article gives it as {what} in {when}.' if not dd else \
                    f'{sent} The article gives it as {what} on {when}.'
                label = f'{name} {verb}'
                if kind == 'event':
                    label = name
                    d = f'{sent} The article dates it to {when}.'
                    if (y - 1, T.norm(name)) in theirs or (y + 1, T.norm(name)) in theirs:
                        stats['have it'] += 1
                        continue
                if T.same_as_ours(y, d, G):
                    stats['same as ours'] += 1
                    continue
                if kind == 'album':
                    label = f'Recording: {name}' + (f' ({artist})' if artist and artist not in name else '')
                    rd = date_in(f.get('released') or '')
                    d = (f'{sent} The article gives it as recorded in {text_of(f["recorded"])} at '
                         f'{text_of(f.get("studio") or f.get("venue") or loc)}'
                         + (f', and released in {rd[0]}.' if rd else '.'))
                    d = re.sub(r'\s+', ' ', d)
                if loc and T.norm(loc.split(',')[0]) not in T.norm(label):
                    label += f' ({loc.split(",")[0]})'
                rid = 'tpw' + str(y) + '-' + hashlib.sha1((title + '|' + field).encode()).hexdigest()[:10]
                e = {'i': rid, 'l': label, 'y': y, 't': t, 's': 2, 'src': src, 'srcn': title, 'uv': 1, 'wx': 1,
                     'd': d, 'lo': round(lo, 4), 'la': round(la, 4), 'mc': mc, 'ap': 1}
                if loc:
                    e['loc'] = loc.split(',')[0] if ', ' in loc and loc.split(', ')[1] not in G[3] else loc
                if gs:
                    e['g'] = gs
                if mo:
                    e['m'] = mo
                    if dd:
                        e['dd'] = dd
                e['_k'] = kind
                if report:
                    e['_box'] = p['box']
                    e['_f'] = field
                recs.append(e)
                per_kind[kind] += 1
    # a year with more than YEAR_CAP: round by round, one record from each place (a cell of one degree), the
    # places with the fewest of our events in that decade first, so that the thin places are filled first
    dens = Counter()
    ev_dir = os.path.join(data, 'events')
    for fn in os.listdir(ev_dir):
        if re.match(r'-?\d+_-?\d+\.json$', fn):
            for e in json.load(open(os.path.join(ev_dir, fn), encoding='utf-8'))['events']:
                if e.get('lo') is not None and not e['i'].startswith('tpw'):
                    dens[(e['y'] // 10, int(e['lo'] // 1), int(e['la'] // 1))] += 1
    by_year = {}
    for e in recs:
        by_year.setdefault(e['y'], []).append(e)
    kept = []
    for y, rs in by_year.items():
        if len(rs) <= YEAR_CAP:
            kept += rs
            continue
        cells = {}
        for e in sorted(rs, key=lambda e: (PRIORITY.index(e.pop('_k')), e['i'])):
            cells.setdefault((y // 10, int(e['lo'] // 1), int(e['la'] // 1)), []).append(e)
        order = sorted(cells, key=lambda c: (dens[c], c))
        take, rnd = [], 0
        while len(take) < YEAR_CAP:
            got = False
            for c in order:
                if rnd < len(cells[c]):
                    take.append(cells[c][rnd])
                    got = True
                    if len(take) >= YEAR_CAP:
                        break
            if not got:
                break
            rnd += 1
        stats['over the year cap'] += len(rs) - len(take)
        kept += take
    for e in kept:
        e.pop('_k', None)
    recs = kept
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    src_note = ('Wikipedia (CC BY-SA 4.0): the infoboxes of articles on places, buildings, institutions and groups '
                '(the dates they opened, were founded or closed), as tools/dump_places.py reads them from the dump')
    parts, cur, size = [], [], 0
    for e in recs:
        s = json.dumps(e, ensure_ascii=False)
        if cur and size + len(s.encode()) > PART_MB * 1e6:
            parts.append(cur)
            cur, size = [], 0
        cur.append(s)
        size += len(s.encode()) + 2
    parts.append(cur)
    for i, lines in enumerate(parts):
        p = out if i == 0 else out[:-5] + f'_{i + 1}.json'
        with open(p, 'w', encoding='utf-8') as fh:
            fh.write('{"source": ' + json.dumps(src_note) + ', "events": [\n' + ',\n'.join(lines) + '\n]}\n')
    for i in range(len(parts), 20):
        p = out[:-5] + f'_{i + 1}.json'
        if os.path.exists(p):
            os.remove(p)
    print(len(recs), 'records in', len(parts), 'parts;', dict(per_kind))
    print('left out:', dict(stats))


if __name__ == '__main__':
    main()
