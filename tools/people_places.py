#!/usr/bin/env python3
"""Births and deaths of the people Wikipedia has articles on, each in the town the article's infobox gives as the
birth or death place.

    python3 tools/people_places.py SCAN_DIR OUT.json --data data [--report]

SCAN_DIR holds the lines tools/dump_people.py wrote from each data file of the English Wikipedia
"pages-articles-multistream" dump (dumps.wikimedia.org; the text is Wikipedia's, CC BY-SA 4.0). A record is made
when the infobox's birth_date (death_date) gives a year, not as "c.", "or" or a range of years, from 1500 to this
year, and its birth_place (death_place) names a town our gazetteer (tools/topic_years.py) places, in the country
or US state the field names with it if it names one ("[[Zvolen]], [[Czechoslovakia]]" is taken as Zvolen alone;
"Victoria, Australia" is not the Victoria in Canada). The record tells the article's short description
("Brazilian racing driver") and the town; its topics are those of the infobox's kind (a football biography is
sport, a musical artist music, …) and of the short description's words. It cites the revision read
(https://en.wikipedia.org/w/index.php?title=…&oldid=…). A person our events (or the other added records) already
have a birth (death) for is left out.

A year has YEAR_CAP of these records at most, so that a year's file stays quick to load: round by round, one
from each town, the towns with the fewest of our events in that decade first, and in a town the people with the
longest articles first.

The id is 'tpp' + year + a hash of the title and the field, so it stays the same while they do;
tools/event_patch.py removes one the file no longer has. OUT.json is split into parts of PART_MB at most.
"""
import glob
import hashlib
import json
import os
import re
import sys
import unicodedata
import urllib.parse
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import topic_years as T          # noqa: E402
import dump_places as P          # noqa: E402  date_in, text_of, place_in, town_of, topics_of

WIKI = P.WIKI
PART_MB = 30
YEAR_CAP = 1500        # (the published site must stay under the 1 GB GitHub Pages serves)
Y0 = 1500

# the infobox kinds that tell a person's field
BOX_TOPICS = [
    (r'(?:football|baseball|basketball|nfl|afl|cfl|ice hockey|rugby|cricket|tennis|golf|boxer|boxing|'
     r'martial artist|mma|wrestler|sportsperson|sports?person|athlete|swimmer|cyclist|figure skater|skier|'
     r'speed skater|racing driver|motorcycle rider|college coach|nba|gymnast|volleyball|handball|'
     r'field hockey|gaelic|hurler|snooker|darts|chess|jockey|equestrian|rower|canoeist|fencer|biathlete|'
     r'bobsledder|luger|sailor \(sport\)|sport|squash|badminton|table tennis|lacrosse|softball|'
     r'bandy|curler|climber|skateboarder|surfer|triathlete|weightlifter|shooter|archer|judoka|'
     r'professional wrestler|bodybuilder|poker|esports)', 'sport'),
    (r'(?:musical artist|classical composer|composer|singer|musician|conductor|rapper)', 'music'),
    (r'(?:actor|actress|film|television|presenter|youtube|comedian|director|screenwriter|animator|'
     r'adult biography)', 'screen'),
    (r'(?:dancer|theatre|theater|ballet|playwright|opera)', 'stage'),
    (r'(?:writer|poet|author|journalist|novelist|comics creator|cartoonist)', 'books'),
    (r'(?:artist|painter|sculptor|architect|photographer|fashion designer|designer)', 'art'),
    (r'(?:scientist|academic|engineer|mathematician|physicist|chemist|astronaut|medical person|'
     r'economist|philosopher|inventor|astronomer|biologist|botanist|zoologist)', 'science'),
]
BOX_RX = [(re.compile(r'^' + rx), g) for rx, g in BOX_TOPICS]
DATE_TPL = re.compile(r'\{\{\s*(?:birth|death)[ _-](?:date|year)(?:[ _]and[ _](?:age|given[ _]years))?\s*'
                      r'(?:\|([^{}]*))?\}\}|\{\{\s*(?:bda|dda|b-da|d-da|dob|dod)\s*\|([^{}]*)\}\}', re.I)


def date_of(v):
    """(year, month, day) of a birth_date or death_date field, or None (a doubtful date: None)."""
    v = re.sub(r'<ref[^>]*/>|<ref[^>]*>.*?</ref>|<ref[^>]*>.*$|<!--.*?-->', ' ', v, flags=re.S)
    if re.search(r'julian|old style|\bO\.S\.|\bor\b|\{\{\s*(?:circa|c\.|floruit|fl\.)|\bc\.|circa|\?|'
                 r'unknown|disputed|uncertain|probably|possibly|\bBC\b|\bBCE\b|century|\d0s\b', v, re.I):
        return None
    m = DATE_TPL.search(v)
    if m:
        a = [x.strip() for x in (m.group(1) or m.group(2) or '').split('|') if '=' not in x and x.strip()]
        # {{death-date and age|21 February 1817|1746}}: the date is written out, and the number after it is the birth
        if a and re.search(r'\d', a[0]) and not re.match(r'^\d+$', a[0]):
            return P.date_in(a[0])
        a = [x for x in a if re.match(r'^\d+$', x)]
        if not a:
            return None
        try:
            y = int(a[0])
            mo = int(a[1]) if len(a) > 1 else 0
            d = int(a[2]) if len(a) > 2 else 0
        except ValueError:
            return None
        return P.check(y, mo, d)
    t = P.text_of(v)
    if len(set(re.findall(r'(?<!\d)(\d{3,4})(?!\d)', t))) > 1:
        return None         # two years ("1890 or 1891", "1890–1891"): not told
    return P.date_in(v)


def topics(p, born=None):
    gs = []
    for b in [p.get('box') or ''] + (p.get('boxes') or []):
        for rx, g in BOX_RX:
            if rx.match(b) and g not in gs:
                gs.append(g)
    sd = p.get('sd') or ''
    for rx, g in SD_RX:
        if rx.search(sd) and g not in gs:
            gs.append(g)
    if born and born < 1880 and 'screen' in gs and not re.search(r'film|cinema|television|silent', sd, re.I):
        gs.remove('screen')     # an actor born before films: the stage
        if 'stage' not in gs:
            gs.append('stage')
    return [g for g in T.TOPICS_ORDER if g in gs]


# first-level divisions whose names are also towns elsewhere ("Cheltenham, Victoria" is not in the US)
REGION_ISO = {
    'Victoria': 'AU', 'New South Wales': 'AU', 'Queensland': 'AU', 'South Australia': 'AU', 'Tasmania': 'AU',
    'Western Australia': 'AU', 'Northern Territory': 'AU', 'Australian Capital Territory': 'AU',
    'Ontario': 'CA', 'Quebec': 'CA', 'Alberta': 'CA', 'British Columbia': 'CA', 'Manitoba': 'CA',
    'Saskatchewan': 'CA', 'Nova Scotia': 'CA', 'New Brunswick': 'CA', 'Newfoundland': 'CA',
    'Newfoundland and Labrador': 'CA', 'Prince Edward Island': 'CA', 'Upper Canada': 'CA', 'Lower Canada': 'CA',
    'England': 'GB', 'Scotland': 'GB', 'Wales': 'GB', 'Northern Ireland': 'GB',
    'Bavaria': 'DE', 'Saxony': 'DE', 'Prussia': 'DE', 'Westphalia': 'DE', 'Hesse': 'DE', 'Baden': 'DE',
    'Württemberg': 'DE', 'Lombardy': 'IT', 'Sicily': 'IT', 'Tuscany': 'IT', 'Piedmont': 'IT', 'Sardinia': 'IT',
    'Catalonia': 'ES', 'Andalusia': 'ES', 'Galicia': None, 'Punjab': None, 'Bengal': None,
    'Maharashtra': 'IN', 'Gujarat': 'IN', 'Tamil Nadu': 'IN', 'Kerala': 'IN', 'Karnataka': 'IN',
    'Uttar Pradesh': 'IN', 'West Bengal': 'IN', 'Bihar': 'IN', 'Rajasthan': 'IN', 'Bombay Presidency': 'IN',
    'Madras Presidency': 'IN', 'Bengal Presidency': 'IN', 'São Paulo': None, 'Minas Gerais': 'BR',
    'Rio Grande do Sul': 'BR', 'Bahia': 'BR', 'Paraná': 'BR', 'Pernambuco': 'BR', 'Jalisco': 'MX',
    'Nuevo León': 'MX', 'Veracruz': None, 'Sichuan': 'CN', 'Guangdong': 'CN', 'Hubei': 'CN', 'Hunan': 'CN',
    'Jiangsu': 'CN', 'Zhejiang': 'CN', 'Shandong': 'CN', 'Fujian': 'CN', 'Heilongjiang': 'CN',
}
HISTORIC = re.compile(r'Empire|Union|SSR|SFR|Republic|Kingdom|slavia|slovakia|[Dd]ynasty|Raj\b|British India|'
                      r'Presidency|Colony|Province|Governorate|Mandate|Territory|Protectorate|Sultanate|Caliphate|'
                      r'Duchy|Principality|Electorate|Confederation|Commonwealth|Prussia|Austria-Hungary|Habsburg|'
                      r'Ottoman|Qing|Ming|Joseon|Tokugawa|Reich|Germany|Burma|Ceylon|Zaire|Rhodesia|Siam|Persia')
ADMIN = re.compile(r'\b(?:Colony|Kingdom|Republic|Empire|Province|Governorate|Protectorate|Dominion|State|Territory|'
                   r'Region|Oblast|Krai|County|District|Prefecture|Duchy|Principality|Sultanate|Emirate|Raj|'
                   r'Voivodeship|Canton|Department|Municipality|Island|Islands|Union|Confederation|Mandate|'
                   r'Presidency|Federation|Commonwealth)\b')
TOWNS = {}          # name -> [(lo, la, iso)]: Natural Earth's populated places and the US census places
US_AT = {}          # (name, state code) -> (lo, la)
STATE_CODE = {}
US_BIG = set()      # US cities known well enough by their name alone
PERSON_CAT = re.compile(r'births$|deaths$|^Living people$|^Possibly living people$|^Year of (?:birth|death)')
REDIR = {}          # a place link's Wikipedia redirect: "Bombay" -> "Mumbai" (tools/place_redirects.py)
MODERN = {}         # today's country names (data/base/modern.json) and a few other names for them -> iso
MODERN_ALSO = {'United States': 'US', 'United States of America': 'US', 'USA': 'US', 'U.S.': 'US', 'UK': 'GB',
               'United Kingdom': 'GB', 'Great Britain': 'GB', 'Britain': 'GB', 'Republic of Ireland': 'IE',
               'Ireland': 'IE', 'Czech Republic': 'CZ', 'Czechia': 'CZ', 'Russia': 'RU', 'South Korea': 'KR',
               'North Korea': 'KP', 'Holland': 'NL', 'the Netherlands': 'NL', 'Netherlands': 'NL',
               'People\'s Republic of China': 'CN', 'Taiwan': 'TW', 'Vietnam': 'VN', 'Iran': 'IR', 'Syria': 'SY',
               'Turkey': 'TR', 'Türkiye': 'TR', 'Bolivia': 'BO', 'Venezuela': 'VE', 'Tanzania': 'TZ', 'Laos': 'LA',
               'Moldova': 'MD', 'Macedonia': 'MK', 'North Macedonia': 'MK', 'Ivory Coast': 'CI', 'Brunei': 'BN',
               'Cape Verde': 'CV', 'Eswatini': 'SZ', 'Swaziland': 'SZ', 'Myanmar': 'MM', 'Burma': 'MM'}


def load_towns(data):
    for f in json.load(open(os.path.join(data, 'base', 'modern.json'), encoding='utf-8'))['features']:
        MODERN[f['properties']['n']] = f['properties']['iso']
    MODERN.update(MODERN_ALSO)
    cur = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'curated')
    for nm, _, _, iso, lo, la, _ in json.load(open(os.path.join(cur, 'places_ne.json'), encoding='utf-8'))['places']:
        TOWNS.setdefault(nm, []).append((lo, la, iso))
    for nm, st, lo, la, _ in json.load(open(os.path.join(cur, 'places_us.json'), encoding='utf-8'))['places']:
        TOWNS.setdefault(nm, []).append((lo, la, 'US'))
        US_AT[(nm, st)] = (lo, la)
    for nm, st, lo, la, pop in json.load(open(os.path.join(cur, 'places_us.json'), encoding='utf-8'))['places']:
        if pop >= 400000 and all(i == 'US' and abs(x - lo) < 1 and abs(y - la) < 1 for x, y, i in TOWNS[nm]):
            US_BIG.add(nm)
    US_BIG.update({'New York City', 'Manhattan', 'Brooklyn', 'Hollywood', 'Washington, D.C.', 'The Bronx',
                   'Queens', 'Staten Island'})
    rp = os.path.join(cur, 'place_redirects.json')
    if os.path.exists(rp):
        REDIR.update(json.load(open(rp, encoding='utf-8'))['redirects'])
        P.REDIR.update(REDIR)
    import open_more
    for k, v in open_more.STATES.items():
        STATE_CODE[v.replace('the ', '')] = k


def a_town(name, lo, la, mc):
    """Is this one of the towns of the lists (by its name, or a point near one of them), not a region?"""
    nm = name.split(',')[0]
    if ADMIN.search(nm):
        return False
    if any(i == mc and abs(x - lo) < 0.5 and abs(y - la) < 0.5 for x, y, i in TOWNS.get(nm, ())):
        return True
    return False


NEAR_GRID = {}


def near_town(lo, la, mc):
    """A town of the lists within 0.1 degrees of the point, in the same country (a town our gazetteer has under
    another spelling)."""
    if not NEAR_GRID:
        for nm, ps in TOWNS.items():
            for x, y, i in ps:
                NEAR_GRID.setdefault((int(x // 1), int(y // 1)), []).append((x, y, i))
    for gx in (int(lo // 1) - 1, int(lo // 1), int(lo // 1) + 1):
        for gy in (int(la // 1) - 1, int(la // 1), int(la // 1) + 1):
            for x, y, i in NEAR_GRID.get((gx, gy), ()):
                if i == mc and abs(x - lo) < 0.1 and abs(y - la) < 0.1:
                    return True
    return False


def us_town(pieces, links):
    """"[[Albany, Missouri]]", "Wilmington, Delaware": the census place in that state, or None."""
    for c in links[:1] + [', '.join(pieces[:2])]:
        m = re.match(r'^(.+?),\s*([A-Z][A-Za-z. ]+?)(?:\s*\(.*\))?$', c or '')
        if m and m.group(2).strip() in STATE_CODE:
            nm, st = m.group(1).strip(), STATE_CODE[m.group(2).strip()]
            nm = re.sub(r'^Hollywood, Los Angeles$', 'Los Angeles', nm)
            if (nm, st) in US_AT:
                lo, la = US_AT[(nm, st)]
                return nm, lo, la, 'US'
            for suf in (' City', ' Township', ' Village', ' Town'):
                if (nm + suf, st) in US_AT:
                    lo, la = US_AT[(nm + suf, st)]
                    return nm, lo, la, 'US'
            return False        # a town in that state the census list has not: not placed
    return None


def plain(t):
    return ''.join(c for c in unicodedata.normalize('NFKD', T.norm(t)) if not unicodedata.combining(c))


def rd_key(t):
    t = t.split('#')[0].replace('_', ' ').strip()
    return t[:1].upper() + t[1:]


def town(v, G, said=None):
    """The town a birth_place/death_place field names first ("[[Zvolen]], [[Czechoslovakia]]": Zvolen), checked
    against the country, US state or region the field names after it; None when the first piece is not a town
    our gazetteer places ("[[Yingcheng|Yingcheng County]], [[Hubei]]" is not taken as Hubei). A link is read
    through its Wikipedia redirect ("[[Bombay]]" is the article Mumbai, "[[Leningrad]]" Saint Petersburg); the
    name the field gives then goes in said['as'] (a dict the caller passes)."""
    t = P.text_of(v)
    pieces = [x.strip() for x in re.split(r'[,()\n;*]|\bnow\b|\btoday\b|\bpresent-day\b|<br', t) if x.strip()]
    pieces = [x for x in pieces if not re.match(r'^(?:in|near|at|then|the|modern|present|U\.?S\.?A?\.?)$', x, re.I)]
    if not pieces or pieces[0] in G[1] or pieces[0] in G[3]:
        return None
    first = pieces[0]
    lk = P.links_of(v)
    redirected = bool(lk) and rd_key(lk[0][0]) in REDIR
    lk = [(REDIR.get(rd_key(t), t), d) for t, d in lk]
    links = [x for x, _ in lk]
    u = us_town(pieces, links)
    if u is False:
        return None
    if u:
        return u
    # the countries, US states and regions the field names after the town
    rest = pieces[1:] + [x.split(', ', 1)[1] for x in links[:1] if ', ' in x]
    # (a former state's name, "Czechoslovakia", "Russian Empire", says nothing here: its land is in several)
    isos = {MODERN[x] for x in rest if x in MODERN and x not in G[3]}
    isos |= {REGION_ISO[x] for x in rest if REGION_ISO.get(x)}
    if any(x in G[3] for x in rest if x not in G[1] and x not in REGION_ISO) or \
            re.search(r'\bU\.?S\.?A?\b|United States', t):
        isos.add('US')
    got = None
    # the first link, when it is the first piece (its target names the town in full: "Heidelberg, Victoria")
    by_link = bool(lk) and (P.text_of(lk[0][1]) == first or P.text_of(lk[0][1]).split(',')[0].strip() == first
                            or lk[0][0].split(' (')[0].split(',')[0] == first)
    if by_link:
        got = P.town_of({'location': '[[' + lk[0][0] + ']]'}, G)
    if not got:
        nxt = pieces[1] if len(pieces) > 1 else None
        got = P.place_in(first + (', ' + nxt if nxt else ''), G)
        if got and T.norm(got[0].split(',')[0]) not in T.norm(first) and T.norm(first) not in T.norm(got[0]):
            got = None      # the place found is the one named after the first ("Hubei")
    # else (or where the town found is in another country than the field names) a town of the lists our events
    # have not named yet ("[[Belo Horizonte]], [[Minas Gerais]], Brazil", "[[Perth]], [[Western Australia]]"):
    # the one of that name in the country the field names, else the only one of that name
    # (a link read through a redirect names its town as the article does: "[[Breslau]], Germany" is Wrocław, in
    # Poland today, so the country the field names is not checked)
    via_redirect = bool(got) and redirected and by_link and \
        plain(got[0].split(',')[0]) == plain(lk[0][0].split(' (')[0].split(',')[0])
    if not got or isos and got[3] not in isos and not via_redirect:
        got = None
        nm0 = lk[0][0].split(' (')[0].split(',')[0] if lk else ''
        for nm in ([nm0] if nm0 == first or by_link and redirected else []) + [first]:
            c = [x for x in TOWNS.get(nm, ()) if not isos or x[2] in isos]
            if len(c) == 1 or c and len({(round(x[0]), round(x[1])) for x in c}) == 1:
                got = nm, c[0][0], c[0][1], c[0][2]
                break
    if not got:
        return None
    name, lo, la, mc = got
    if T.norm(name.split(',')[0]) in {T.norm(x) for x in G[1]} or name in G[3]:
        return None
    if mc == 'US' and 'US' not in isos and name.split(',')[0] not in US_BIG:
        return None     # a US town named without its state or the country ("[[Lasalle (Gard)]]" is in France)
    if not a_town(name, lo, la, mc) and not near_town(lo, la, mc):
        return None
    if isos and mc not in isos and not via_redirect:
        return None
    a, b = plain(first), plain(name.split(',')[0])
    if redirected and by_link and said is not None and not (a.startswith(b) or b.startswith(a)):
        said['as'] = first      # "Bombay (Mumbai)", not "Frankfurt am Main (Frankfurt)" or "Zürich (Zurich)"
    # a region named after it ("Heidelberg, Victoria"): where our gazetteer has that name, it is in the same country
    # (the disambiguation of its link, or the piece after it unless that is a former state: "[[Kyiv]], [[Soviet
    # Union]]" is not checked against the point our events give the Soviet Union)
    regions = [x.split(', ', 1)[1] for x in links[:1] if ', ' in x] + \
        [x for x in pieces[1:2] if not HISTORIC.search(x)]
    for x in regions:
        if x in G[1] or x in G[3] or x in REGION_ISO or x in MODERN or len(x) < 3:
            continue
        rs = G[0].get(x) or []
        if rs and not any(r[2] == mc for r in rs):
            return None
    return name, lo, la, mc


SD_TOPICS = [
    (r'footballer|\bplayer\b|athlete|sprinter|runner|boxer|wrestler|cyclist|swimmer|jockey|cricketer|golfer|'
     r'racing driver|coach\b|skier|skater|gymnast|rower|fencer|sportsperson|sportsman|sportswoman|olympian|'
     r'\bpitcher\b|outfielder|infielder|catcher|quarterback|linebacker|goalkeeper|referee|umpire|'
     r'mountaineer|climber|chess', 'sport'),
    (r'singer|musician|composer|rapper|songwriter|pianist|guitarist|drummer|bassist|violinist|cellist|'
     r'organist|conductor|band\b|disc jockey|\bDJ\b|record producer|vocalist|saxophonist|trumpeter', 'music'),
    (r'\bactor|actress|film director|filmmaker|screenwriter|television|cinematographer|film producer|'
     r'broadcaster|presenter|animator|comedian|youtuber', 'screen'),
    (r'dancer|choreographer|playwright|dramatist|stage|theatre|theater|ballet|opera singer|circus|magician',
     'stage'),
    (r'writer|novelist|poet|journalist|author|essayist|editor|publisher|cartoonist|lyricist|biographer',
     'books'),
    (r'painter|sculptor|architect|photographer|(?<!martial )\bartist|illustrator|fashion designer|'
     r'graphic designer|costume designer|printmaker', 'art'),
    (r'scientist|physicist|chemist|biologist|mathematician|engineer|astronomer|botanist|zoologist|geologist|'
     r'physician|surgeon|inventor|astronaut|economist|psychologist|neuroscientist|computer scientist|'
     r'geneticist|naturalist|archaeologist|anthropologist|meteorologist|statistician', 'science'),
]
SD_RX = [(re.compile(rx, re.I), g) for rx, g in SD_TOPICS]


def short_desc(sd):
    """"American television personality (born 1987)" → "American television personality"."""
    sd = re.sub(r'\s*\((?:born|b\.|died|d\.|c\.|fl\.)?\s*[^()]*\d{3,4}[^()]*\)\s*$', '', sd or '').strip()
    sd = re.sub(r'\s*,?\s*(?:born|died)\s+\d{3,4}$', '', sd).strip(' ,;')
    if not sd or sd.lower() in ('none', 'living people') or len(sd) < 4:
        return ''
    return sd[0].upper() + sd[1:]


def main():
    args = [a for i, a in enumerate(sys.argv[1:]) if not a.startswith('--') and sys.argv[i] != '--data']
    scan_dir, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    report = '--report' in sys.argv
    G = T.gazetteer(data)
    load_towns(data)
    # the people our events and the other added records already have a birth (death) for
    have = set()
    added = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'curated', 'added')
    out_base = os.path.basename(out)[:-5]

    def note(e):
        if e.get('t') in ('birth', 'death'):
            nm = re.sub(r'^(?:Birth|Death) of\s+', '', e['l'])
            have.add((e['t'], T.norm(nm)))
            if e.get('w'):
                have.add((e['t'], T.norm(e['w'])))
                have.add((e['t'], T.norm(P.short_name(e['w']))))
    for p in sorted(glob.glob(os.path.join(added, '*.json'))):
        b = os.path.basename(p)[:-5]
        if b == out_base or re.match(re.escape(out_base) + r'_\d+$', b):
            continue
        for e in json.load(open(p, encoding='utf-8'))['events']:
            note(e)
    dens = Counter()
    ev_dir = os.path.join(data, 'events')
    for fn in os.listdir(ev_dir):
        if re.match(r'-?\d+_-?\d+\.json$', fn):
            for e in json.load(open(os.path.join(ev_dir, fn), encoding='utf-8'))['events']:
                if not e['i'].startswith('tpp'):
                    note(e)
                    if e.get('lo') is not None:
                        dens[(e['y'] // 10, int(e['lo'] // 1), int(e['la'] // 1))] += 1
    stats = Counter()
    recs, seen = [], set()
    for fp in sorted(glob.glob(os.path.join(scan_dir, '*.jsonl'))):
        for line in open(fp, encoding='utf-8'):
            try:
                p = json.loads(line)
            except ValueError:
                continue
            title, f = p['title'], p['f']
            if re.match(r'^(?:List|Lists|Timeline|History|Murder|Death|Killing|Disappearance|Assassination|'
                        r'Execution|Shooting|Kidnapping|Abduction|Lynching) of ', title) or title in seen:
                continue
            seen.add(title)
            # a person's article is in a births or deaths category ("Jaffe reaction", a chemical test, has its
            # discoverer's infobox; "Lumière brothers" two people)
            if not any(PERSON_CAT.search(c) for c in p.get('cats') or []):
                stats['not a person'] += 1
                continue
            name = P.short_name(title)
            if len(name.split()) > 8:
                stats['not a name'] += 1
                continue
            bd = date_of(f['birth_date']) if f.get('birth_date') else None
            gs = topics(p, bd[0] if bd else None)
            sd = short_desc(p.get('sd') or '')
            q = urllib.parse.quote(title.replace(' ', '_'), safe='')
            src = WIKI.format(q, p['rev'])
            born = None
            for t, dk, pks in (('birth', 'birth_date', ('birth_place', 'birth_city')),
                               ('death', 'death_date', ('death_place', 'death_city'))):
                dv = f.get(dk)
                pv = next((f[k] for k in pks if f.get(k)), None)
                if not dv or not pv:
                    continue
                d = date_of(dv)
                if not d or d[0] < Y0:
                    stats[t + ': no date'] += 1
                    continue
                if t == 'birth':
                    born = d[0]
                elif born and (d[0] < born or d[0] - born > 120):
                    stats['death: years do not agree'] += 1
                    continue
                if (t, T.norm(name)) in have or (t, T.norm(title)) in have:
                    stats[t + ': have it'] += 1
                    continue
                said = {}
                tw = town(pv, G, said)
                if not tw:
                    stats[t + ': no town'] += 1
                    continue
                loc, lo, la, mc = tw
                loc = loc.split(',')[0] if ', ' in loc and loc.split(', ')[1] not in G[3] else loc
                y, mo, dd = d
                what = 'born' if t == 'birth' else 'died'
                where = loc.split(',')[0]
                if said.get('as'):
                    where = f'{said["as"]} ({where})'     # "born in Bombay (Mumbai)"
                if sd:
                    d_txt = f'{sd}, {what} in {where}.'
                else:
                    sent = P.first_sentence(p.get('lead') or '')
                    if not sent or not any(w in sent.lower() for w in re.findall(r'\w{3,}', name.lower())):
                        stats['no description'] += 1
                        continue
                    d_txt = f'{sent} {what.capitalize()} in {where}.'
                rid = 'tpp' + str(y) + '-' + hashlib.sha1((title + '|' + dk).encode()).hexdigest()[:10]
                e = {'i': rid, 'l': f'{"Birth" if t == "birth" else "Death"} of {name}', 'y': y, 't': t, 's': 2,
                     'src': src, 'srcn': title, 'uv': 1, 'wx': 1, 'd': d_txt, 'w': title,
                     'lo': round(lo, 4), 'la': round(la, 4), 'mc': mc, 'ap': 1, 'loc': loc}
                if gs:
                    e['g'] = gs
                if mo:
                    e['m'] = mo
                    if dd:
                        e['dd'] = dd
                e['_n'] = p.get('n') or 0
                if report:
                    e['_box'] = p.get('box')
                    e['_pv'] = pv[:120]
                recs.append(e)
                stats[t] += 1
    by_year = {}
    for e in recs:
        by_year.setdefault(e['y'], []).append(e)
    kept = []
    for y, rs in by_year.items():
        if len(rs) <= YEAR_CAP:
            kept += rs
            continue
        towns = {}
        for e in sorted(rs, key=lambda e: (-e['_n'], e['i'])):
            towns.setdefault((e['mc'], e['loc']), []).append(e)
        def dn(k):
            e = towns[k][0]
            return dens[(y // 10, int(e['lo'] // 1), int(e['la'] // 1))]
        order = sorted(towns, key=lambda k: (dn(k), -towns[k][0]['_n'], k))
        take, rnd = [], 0
        while len(take) < YEAR_CAP:
            got = False
            for k in order:
                if rnd < len(towns[k]):
                    take.append(towns[k][rnd])
                    got = True
                    if len(take) >= YEAR_CAP:
                        break
            if not got:
                break
            rnd += 1
        stats['over the year cap'] += len(rs) - len(take)
        kept += take
    for e in kept:
        e.pop('_n', None)
    recs = sorted(kept, key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    src_note = ('Wikipedia (CC BY-SA 4.0): the birth and death dates and places in the infoboxes of articles on '
                'people, with each article\'s short description, as tools/people_places.py reads them from the dump')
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
    tc = Counter(g for e in recs for g in e.get('g', []))
    print(len(recs), 'records in', len(parts), 'parts;', dict(Counter(e['t'] for e in recs)), dict(tc))
    print('left out:', dict(stats))


if __name__ == '__main__':
    main()
