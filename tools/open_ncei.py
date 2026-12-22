#!/usr/bin/env python3
"""Historical earthquakes, tsunamis and volcanic eruptions from NOAA's National Centers for Environmental Information
(NCEI/WDS Global Historical Hazards databases, U.S. Government work, public domain), read from the answers of the
NCEI Hazard Service API, fetched with tools/context/fetch_pages.py into DIR:

    eq_p1.raw ... eq_pN.raw   https://www.ngdc.noaa.gov/hazel/hazard-service/api/v1/earthquakes?minYear=-2150&maxYear=2025&page=N
    ts_p1.raw ... ts_pN.raw   https://www.ngdc.noaa.gov/hazel/hazard-service/api/v1/tsunamis/events?minYear=-2150&maxYear=2025&page=N
    vo_p1.raw ... vo_pN.raw   https://www.ngdc.noaa.gov/hazel/hazard-service/api/v1/volcanoes?minYear=-4500&maxYear=2025&page=N

    python3 -I tools/open_ncei.py DIR tools/curated/added --data data [--report]

writes, into tools/curated/added/:
  open_ncei_quakes.json   ('tp2q…') the Global Significant Earthquake Database: every earthquake with a point (2150 BC
                          to today). The database lists an earthquake that killed people, did damage of about
                          $1 million or more, reached magnitude 7.5 or intensity X, or raised a tsunami.
  open_ncei_tsunamis.json ('tp2t…') the Global Historical Tsunami Database: definite and probable tsunamis with a
                          point that no earthquake or eruption of these files already tells (that record then says
                          the tsunami followed).
  open_ncei_eruptions.json ('tp2v…') the Significant Volcanic Eruptions Database: every eruption it lists (4360 BC to
                          today), and the gas, mudflows and avalanches at volcanoes that it lists without an eruption.

A record says only what its row gives: the place as the database names it, the date, the magnitude or the Volcanic
Explosivity Index, deaths, injuries, houses destroyed, and the database's coded estimate where it gives no figure
(for example "many deaths: about 101 to 1,000"). The database's dates of antiquity carry no day and are shown as
approximate ('ya'). One is left out where our events already have the same thing: an earthquake (or a tsunami, or an
eruption) of the same year, and of the same day where both give one (a day either side), within about 300 km
(150 km for an eruption).
"""
import collections
import glob
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern      # noqa: E402

BOXES = {}     # modern country -> [west, south, east, north], from data/base/modern.json
SRCN = {'q': 'NCEI/WDS Global Significant Earthquake Database (NOAA National Centers for Environmental Information)',
        't': 'NCEI/WDS Global Historical Tsunami Database (NOAA National Centers for Environmental Information)',
        'v': 'NCEI/WDS Global Significant Volcanic Eruptions Database (NOAA National Centers for Environmental '
             'Information)'}
PAGE = {'q': 'https://www.ngdc.noaa.gov/hazel/view/hazards/earthquake/event-more-info/{}',
        't': 'https://www.ngdc.noaa.gov/hazel/view/hazards/tsunami/event-more-info/{}',
        'v': 'https://www.ngdc.noaa.gov/hazel/view/hazards/volcano/event-more-info/{}'}
DS = 'NOAA NCEI, U.S. Government work, public domain'
MONTH = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
         'November', 'December']
# the databases' coded estimates where no figure is known
DEATHS = {1: 'a few deaths (about 1 to 50)', 2: 'some deaths (about 51 to 100)',
          3: 'many deaths (about 101 to 1,000)', 4: 'very many deaths (over 1,000)'}
DAMAGE = {1: 'limited (under about $1 million)', 2: 'moderate (about $1 to 5 million)',
          3: 'severe (about $5 to 24 million)', 4: 'extreme (about $25 million or more)'}
DAMAGE_OLD = {1: 'limited', 2: 'moderate', 3: 'severe', 4: 'extreme'}


def damage(r):
    """The coded damage; its dollar ranges only from 1900, as they mean little for older events."""
    return (DAMAGE if r['year'] >= 1900 else DAMAGE_OLD)[r['damageAmountOrder']]
HOUSES = {1: 'a few houses destroyed (about 1 to 50)', 2: 'some houses destroyed (about 51 to 100)',
          3: 'many houses destroyed (about 101 to 1,000)', 4: 'very many houses destroyed (over 1,000)'}
AGENT = {'A': 'avalanches', 'E': 'lightning', 'F': 'floods', 'G': 'gas', 'I': 'indirect causes', 'L': 'lava flows',
         'M': 'mudflows (lahars)', 'm': 'later mudflows (lahars)', 'P': 'pyroclastic flows', 'S': 'earthquakes',
         'T': 'falling ash and rock (tephra)', 'W': 'waves (tsunami)'}
# what the database lists at a volcano without an eruption (its field "eruption" is false), by its agents
QUIET = {'G': 'Volcanic gas', 'm': 'Mudflow', 'A': 'Avalanche', 'S': 'Earthquake', 'W': 'Tsunami',
         'A,F': 'Avalanche and flood', 'W,A': 'Avalanche and waves'}
# of those, the ones another record tells: Lake Taupo's waves of 1846 and 1910, Tangiwai 1953, Otaki 1984, Mount
# Parker 1995, the earthquakes of 1857, 1994 and off Torishima (Sumisujima)
TOLD = {4906, 6268, 6269, 6270, 6424, 6473, 7537, 7538, 7539, 7540, 7541, 7573}
CAUSE = {1: 'an earthquake', 2: 'perhaps an earthquake', 3: 'an earthquake and a landslide',
         4: 'a volcano and an earthquake', 5: 'a volcano, an earthquake and a landslide', 6: 'a volcanic eruption',
         7: 'a volcano and a landslide', 8: 'a landslide', 9: 'the weather (a meteotsunami)', 10: 'an explosion',
         11: 'the tide'}
SMALL = {'of', 'the', 'and', 'de', 'di', 'da', 'del', 'della', 'dei', 'do', 'dos', 'das', 'du', 'des', 'la', 'le',
         'les', 'el', 'y', 'e', 'van', 'von', 'der', 'den', 'near', 'off', 'in', 'on', 'at', 'to'}
DIRS = {'CENTRAL': 'central', 'NORTHERN': 'northern', 'SOUTHERN': 'southern', 'EASTERN': 'eastern',
        'WESTERN': 'western', 'NORTH': 'northern', 'SOUTH': 'southern', 'EAST': 'eastern', 'WEST': 'western',
        'N': 'northern', 'S': 'southern', 'E': 'eastern', 'W': 'western', 'NE': 'north-eastern',
        'NW': 'north-western', 'SE': 'south-eastern', 'SW': 'south-western', 'NORTHEAST': 'north-eastern',
        'NORTHWEST': 'north-western', 'SOUTHEAST': 'south-eastern', 'SOUTHWEST': 'south-western',
        'N CENTRAL': 'north-central', 'S CENTRAL': 'south-central', 'E CENTRAL': 'east-central',
        'W CENTRAL': 'west-central'}
# the same at the head of a name: 'NE OF DARWIN', 'S. LUZON', 'S COAST'
SIDE = {'N': 'north', 'S': 'south', 'E': 'east', 'W': 'west', 'NE': 'north-east', 'NW': 'north-west',
        'SE': 'south-east', 'SW': 'south-west', 'NNE': 'north-north-east', 'NNW': 'north-north-west',
        'SSE': 'south-south-east', 'SSW': 'south-south-west', 'ENE': 'east-north-east', 'ESE': 'east-south-east',
        'WNW': 'west-north-west', 'WSW': 'west-south-west'}
STATE = {'AK': 'Alaska', 'BC': 'British Columbia', 'CA': 'California', 'HI': 'Hawaii', 'MI': 'Michigan',
         'NY': 'New York', 'OR': 'Oregon', 'WA': 'Washington'}
# names the databases misspell or shorten beyond a rule, by the row's text; a whole row, by its id
NAME = {'BRITIAN': 'Britain', 'S HIGHLANDS': 'Southern Highlands', 'N SANTANDER': 'Norte de Santander',
        'CHIOS (E SPORADES)': 'Chios (eastern Sporades)',
        'S. CHINA SEA': 'South China Sea', 'E. CHINA SEA': 'East China Sea', 'S. GERMANO': 'San Germano',
        'N. MARIANA ISLANDS': 'Northern Mariana Islands', 'NEAR ISLANDS': 'Near Islands', 'SW TABLAS': 'Tablas',
        'NW. HONSHU I. (SADO)': 'north-western Honshu Island (Sado)', 'IN (LAKE MICHIGAN)': 'Indiana (Lake Michigan)',
        'OFF COAST SW AVALON PENINSULA': 'off the south-west coast of the Avalon Peninsula',
        'OFF COAST CENTRAL': 'off the coast of central Chile'}
PLACE = {10078: ('at Saint Helena', 'Saint Helena', 'Saint Helena')}    # "UNITED KINGDOM: BRITIAN", at the island
ABBR = {'E.': 'East', 'W.': 'West', 'N.': 'North', 'S.': 'South', 'ST.': 'St.', 'MT.': 'Mount', 'MT': 'Mount',
        'IS.': 'Island', 'IS': 'Islands'}
COUNTRY = {'USA': 'United States', 'USA TERRITORY': 'United States', 'UK': 'United Kingdom',
           'BOSNIA-HERZEGOVINA': 'Bosnia and Herzegovina', 'MYANMAR (BURMA)': 'Myanmar', 'CONGO': 'DR Congo',
           'DEMOCRATIC REPUBLIC OF THE CONGO': 'DR Congo', 'CONGO, DRC': 'DR Congo',
           'MICRONESIA, FED. STATES OF': 'Federated States of Micronesia', 'SOLOMON ISLAND': 'Solomon Islands'}
# (the databases' 'CONGO' is the Democratic Republic of the Congo: Bukavu, Goma, Kalemie)
ISO = {'USA': 'US', 'USA TERRITORY': 'US', 'UK': 'GB', 'RUSSIA': 'RU', 'SOUTH KOREA': 'KR', 'NORTH KOREA': 'KP',
       'TAIWAN': 'TW', 'IRAN': 'IR', 'SYRIA': 'SY', 'TURKEY': 'TR', 'VIETNAM': 'VN', 'LAOS': 'LA', 'BOLIVIA': 'BO',
       'VENEZUELA': 'VE', 'TANZANIA': 'TZ', 'MOLDOVA': 'MD', 'NORTH MACEDONIA': 'MK', 'MACEDONIA': 'MK',
       'CZECH REPUBLIC': 'CZ', 'PALESTINE': 'PS', 'MICRONESIA, FED. STATES OF': 'FM', 'BRUNEI': 'BN',
       'EAST TIMOR': 'TL', 'TIMOR-LESTE': 'TL', 'BOSNIA-HERZEGOVINA': 'BA', 'MYANMAR (BURMA)': 'MM', 'CONGO': 'CD'}


def word(w, first):
    if w.upper() in ABBR:
        return ABBR[w.upper()]
    lw = w.lower()
    if not first and lw in SMALL:
        return lw
    out = []
    for part in re.split(r'(-|\'|\(|/)', lw):
        out.append(part[:1].upper() + part[1:] if part not in ('-', "'", '(', '/') else part)
    t = ''.join(out)
    # roman numerals and 'Mc' names
    if re.fullmatch(r'(?i)[ivx]+', w) and len(w) <= 4:
        t = w.upper()
    return t


def nice(s):
    """'ANTAKYA (ANTIOCH)' -> 'Antakya (Antioch)'; 'NEAR EAST COAST OF KAMCHATKA' -> 'near East Coast of Kamchatka'."""
    s = ' '.join(s.replace(',', ', ').split()).strip(' ,;:')
    ws = s.split(' ')
    return ' '.join(word(w, i == 0) for i, w in enumerate(ws)).replace(' ,', ',')


def compass(names, ctx):
    """The names of a row, nicely written, with the points of the compass in words: 'S. LUZON' is 'southern Luzon',
    'NE OF DARWIN' 'north-east of Darwin', 'OFF S COAST' 'off the south coast of ' the country. A part of the country
    that stands before its towns ('S, MESSINIA, BERGA') is left out, and a state's letters are written out."""
    while len(names) > 1 and names[0].upper().rstrip('.') in DIRS and names[1].upper().rstrip('.') not in DIRS:
        names = names[1:]
    if re.search(r'(?i)\bof$', names[0]):
        names = [f'{names[0]} {names[1] if len(names) > 1 else ctx}'] + names[2:]
    out = []
    for n in names:
        t = NAME.get(n.upper()) or STATE.get(n.upper())
        coast = re.match(r'(?i)(near |off )?(?:the )?([a-z]+\.? )?coast(?: (of|near) (.+)| ([^(]+))?$', n)
        m = re.match(r'(?i)(near |off )?([NSEW]{1,3})\.? (.+)$', n)
        side = (coast[2] or '').strip().upper().rstrip('.') if coast else m[2].upper() if m else None
        near = ((coast or m)[1] or '').lower() if coast or m else ''
        if t:
            if n.upper() in STATE and (t == ctx or out and t in out[-1]):
                continue
        elif coast and (side in SIDE or side in DIRS or not side) and (near or side in SIDE):
            side = SIDE.get(side) or {'NORTHWEST': 'north-west', 'NORTHEAST': 'north-east', 'SOUTHWEST': 'south-west',
                                      'SOUTHEAST': 'south-east'}.get(side) or side.lower()
            t = f'{near}the ' + (f'{side} ' if side else '') + f'coast {(coast[3] or "of").lower()} ' + \
                (nice(coast[4] or coast[5]) if coast[4] or coast[5] else ctx)
        elif side in SIDE and m and m[3].lower().startswith('of '):
            t = f'{near}{SIDE[side]} of {nice(m[3][3:])}'
        elif side in SIDE and m:
            t = f'{near}{DIRS.get(side, SIDE[side])} {nice(m[3])}'
        else:
            t = nice(re.sub(r' I\.?$', ' ISLAND', n))
            t = re.sub(r'\((N|S|E|W|Ne|Nw|Se|Sw) (?=\w{4})', lambda k: f'({SIDE[k[1].upper()]} of ', t)
            t = re.sub(r'^(Near|Off) ', lambda k: k[0].lower(), t)
        out.append(t)
    return out


def segments(name):
    return [x.strip() for x in re.split(r'[:;]', name or '') if x.strip()]


def place_label(name, country, row=None):
    """(label words after 'Earthquake', the place as a phrase for the text, loc)."""
    if row in PLACE:
        return PLACE[row]
    segs = segments(name)
    if not segs:
        c = nice(COUNTRY.get(country, country or ''))
        return (f'in {c}' if c else '', c, c)
    ctx = nice(COUNTRY.get(segs[0], segs[0]))
    if len(segs) == 1:
        if segs[0] not in COUNTRY:
            ctx = ', '.join(compass([x.strip() for x in segs[0].split(',') if x.strip()], ''))
        lead = re.match(r'(near|off|north|south|east|west)\S* (of )?', ctx)
        if lead and (lead[1] in ('near', 'off') or lead[2]):
            return ctx, ctx, ctx
        return f'in {ctx}', ctx, ctx
    spec = segs[-1]
    if spec.upper() in DIRS:
        mid = nice(segs[-2]) if len(segs) > 2 else ctx
        phrase = f'{DIRS[spec.upper()]} {mid}' + (f', {ctx}' if len(segs) > 2 else '')
        return f'in {phrase}', phrase, mid
    names = [x.strip() for x in spec.split(',') if x.strip()]
    if not names:
        return f'in {ctx}', ctx, ctx
    if all(x.upper().rstrip('.') in DIRS for x in names):
        phrase = ' and '.join(DIRS[x.upper().rstrip('.')] for x in names) + ' ' + ctx
        return f'in {phrase}', phrase, ctx
    names = compass(names, ctx)
    first_ = names[0]
    side = re.match(r'(north|south|east|west)\S* (of )?', first_)
    lead = '' if re.match(r'(near|off) ', first_) or side and side[2] else 'on ' if first_.startswith('the ') else \
        'in ' if side else 'at '
    if lead == 'at ' and re.search(r'(?i)\b(province|provinces|region|state|coast|island|islands|sea|gulf|valley|prefecture|'
                 r'district|department|county|area|peninsula|mountains|highlands|basin|strait|bay)\b', first_):
        lead = 'in '
    more = ''
    if len(names) == 2:
        more = f' and {names[1]}'
    elif len(names) > 2:
        more = f', {names[1]} and other places'
    label = f'{lead}{first_}{more}, {ctx}' if ctx.lower() not in first_.lower() else f'{lead}{first_}{more}'
    phrase = ', '.join(names) + (f', {ctx}' if ctx.lower() not in first_.lower() else '')
    return label, phrase, first_


def where_words(label, phrase):
    """'at Antakya (Antioch) (Turkey)', 'in Greece', 'off Kamchatka (Russia)': the preposition the label chose."""
    m = re.match(r'(in|at|on) ', label)
    return (m[0] if m else '') + phrase


def num(n):
    return f'{int(n):,}' if float(n).is_integer() else f'{n:,}'


def houses(n):
    return f'{num(n)} house{"" if n == 1 else "s"} destroyed'


def year_text(y):
    return f'{-y} BC' if y < 0 else (f'AD {y}' if y < 1000 else str(y))


def date_text(r):
    y, m, d = r.get('year'), r.get('month'), r.get('day')
    if m and d:
        return f'on {d} {MONTH[m - 1]} {year_text(y)}'
    if m:
        return f'in {MONTH[m - 1]} {year_text(y)}'
    return f'in {year_text(y)}'


def deaths_phrase(r, total=True):
    """The deaths as the database gives them, with whether they include those of the tsunami or eruption it set off."""
    n = r.get('deaths')
    nt = r.get('deathsTotal')
    if n is not None:
        t = f'{num(n)} {"death" if n == 1 else "deaths"}'
        if total and nt is not None and nt > n:
            t += f' ({num(nt)} with those of the tsunami or other events it set off)'
        return t
    if nt is not None:
        return f'{num(nt)} {"death" if nt == 1 else "deaths"} (with those of the events it set off)'
    code = r.get('deathsAmountOrder') or (r.get('deathsAmountOrderTotal') if total else None)
    return DEATHS.get(code)


def score(r, base_mag=None, vei=None):
    n = r.get('deathsTotal') or r.get('deaths') or 0
    s = 12 if n >= 100000 else 8 if n >= 10000 else 5 if n >= 1000 else 3 if n >= 100 else 2
    if not n:
        code = r.get('deathsAmountOrderTotal') or r.get('deathsAmountOrder') or 0
        s = 4 if code >= 4 else 3 if code == 3 else 2
    if base_mag and base_mag >= 8:
        s = max(s, 4)
    if vei is not None:
        s = max(s, 10 if vei >= 7 else 6 if vei >= 6 else 4 if vei >= 5 else 2)
    return s


def km(a, b):
    """Distance in km between (lon, lat) points."""
    lo1, la1, lo2, la2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(min(1, math.sqrt(h)))


def ours(data):
    """Our events about earthquakes, tsunamis and eruptions, by year: [(lon, lat, month, day, words, type)]."""
    by = collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if e['i'].startswith('tp2') or e.get('lo') is None:
                continue
            words = (e['l'] + ' ' + (e.get('d') or '') + ' ' + (e.get('w') or '')).lower()
            if not re.search(r'quake|seism|tsunami|tidal wave|erupt|volcan', words) and e['t'] != 'disaster':
                continue
            by[e['y']].append((e['lo'], e['la'], e.get('m'), e.get('dd'), words, e['t']))
    return by


def same_day(r, h):
    m, d = r.get('month'), r.get('day')
    if not (m and d and h[2] and h[3]):
        return True       # a year only on one side: the year is enough
    if h[2] == m:
        return abs(h[3] - d) <= 1
    return abs((h[2] * 31 + h[3]) - (m * 31 + d)) <= 2   # across a month's end


def have(by, r, kinds, dist):
    lo, la = r['longitude'], r['latitude']
    for h in by.get(r['year'], ()):
        if not re.search(kinds, h[4]):
            continue
        if km((lo, la), (h[0], h[1])) <= dist and same_day(r, h):
            return True
    return False


def load(src, pre):
    rows = {}
    for f in sorted(glob.glob(os.path.join(src, pre + '_p*.raw')), key=lambda p: int(re.search(r'_p(\d+)', p)[1])):
        for it in json.load(open(f, encoding='utf-8'))['items']:
            rows[it['id']] = it
    return rows


def far_off(modern, iso_names, r, lo, la):
    """True when the row's point lies on land in another country, more than 3 degrees outside the box of the country
    the row names (a slip in the source: two rows of antiquity put Rome and Lake Vico on Crete). A point at sea
    (the source of a tsunami, an island far from its country's mainland) is kept."""
    c = (r.get('country') or '').upper()
    iso = ISO.get(c) or iso_names.get(c.lower())
    bb = BOXES.get(iso)
    if not bb or bb[0] - 3 <= lo <= bb[2] + 3 and bb[1] - 3 <= la <= bb[3] + 3:
        return False
    at = modern.iso(lo, la)
    return bool(at) and at != iso


def mc_of(modern, iso_names, r, lo, la):
    mc = modern.near(lo, la)
    if mc:
        return mc
    c = (r.get('country') or '').upper()
    return ISO.get(c) or iso_names.get(c.lower())


def magnitude(r):
    for k, what in (('eqMagMw', 'moment magnitude'), ('eqMagMs', 'surface-wave magnitude'),
                    ('eqMagMb', 'body-wave magnitude'), ('eqMagMl', 'local magnitude')):
        if r.get(k) is not None:
            return r[k], what
    if r.get('eqMagnitude') is not None:
        return r['eqMagnitude'], 'magnitude'
    return None, None


def quake_records(rows, ts_by_eq, by, modern, iso_names, out_dup):
    recs = {}
    for r in rows.values():
        if r.get('latitude') is None or r.get('longitude') is None or not r.get('year'):
            continue
        if have(by, r, r'quake|seism|tsunami|tidal wave', 300):
            out_dup['q'] += 1
            continue
        lo, la = round(r['longitude'], 3), round(r['latitude'], 3)
        if far_off(modern, iso_names, r, lo, la):
            out_dup['far'] += 1
            continue
        label, phrase, loc = place_label(r.get('locationName'), r.get('country'), r['id'])
        mag, what = magnitude(r)
        bits = []
        if mag is not None:
            bits.append(f'{what} {mag:.1f}' if r['year'] >= 1900 else f'{what} {mag:.1f} (estimated)')
        if r.get('intensity'):
            bits.append(f'intensity {r["intensity"]} on the Modified Mercalli scale')
        if r.get('eqDepth') is not None:
            bits.append(f'{num(r["eqDepth"])} km deep')
        text = f'An earthquake {date_text(r)} {where_words(label, phrase)}'
        text += (': ' + ', '.join(bits) + '.') if bits else '.'
        harm = []
        dp = deaths_phrase(r)
        if dp:
            harm.append(dp)
        if r.get('injuries') is not None:
            harm.append(f'{num(r["injuries"])} injured')
        if r.get('housesDestroyed') is not None:
            harm.append(houses(r['housesDestroyed']))
        elif r.get('housesDestroyedAmountOrder'):
            harm.append(HOUSES[r['housesDestroyedAmountOrder']])
        if harm:
            text += ' The database records ' + ', '.join(harm[:-1]) + (' and ' if len(harm) > 1 else '') + harm[-1] + '.'
        if r.get('damageMillionsDollars') is not None and r['year'] >= 1900:
            text += f' Damage: about ${num(r["damageMillionsDollars"])} million (in the dollars of the time).'
        elif r.get('damageAmountOrder'):
            text += f' It rates the damage as {damage(r)}.'
        ts = ts_by_eq.get(r['id'])
        if ts:
            hgt = f', with waves up to {num(ts["maxWaterHeight"])} m' if ts.get('maxWaterHeight') else ''
            text += f' It raised a tsunami{hgt}.'
        e = {'i': f'tp2q{r["id"]}', 'l': f'Earthquake {label}', 'y': r['year'], 't': 'disaster',
             's': score(r, mag), 'src': PAGE['q'].format(r['id']), 'srcn': SRCN['q'], 'ds': DS, 'd': text,
             'lo': lo, 'la': la}
        if r.get('month'):
            e['m'] = r['month']
            if r.get('day'):
                e['dd'] = r['day']
        elif r['year'] < 0:
            e['ya'] = 1
        if loc:
            e['loc'] = loc
        mc = mc_of(modern, iso_names, r, lo, la)
        if mc:
            e['mc'] = mc
        recs[r['id']] = e
    return recs


def eruption_records(rows, ts_by_vo, by, modern, iso_names, out_dup):
    recs = {}
    for r in rows.values():
        if r.get('latitude') is None or not r.get('year') or not r.get('name'):
            continue
        if r['id'] in TOLD:
            out_dup['v'] += 1
            continue
        name = ' '.join(nice(x) for x in reversed(r['name'].split(',')))      # 'Ruiz, Nevado del'
        name = re.sub(r'^Soufriere (St\. Vincent|Guadeloupe)$', r'Soufriere (\1)', name)
        if have(by, r, r'erupt|volcan|' + re.escape(r['name'].lower().split(',')[0].strip()), 150):
            out_dup['v'] += 1
            continue
        lo, la = round(r['longitude'], 3), round(r['latitude'], 3)
        land = 'Grenada' if name.startswith("Kick 'Em") else r.get('country') or ''        # not the Netherlands
        where = COUNTRY.get(land.upper()) or nice(land)
        region = re.sub(r'-.*$', '', r.get('location') or '')
        region = '' if region == 'US' else {'W Indies': 'West Indies', 'SE Asia': 'South-East Asia',
                                            'Indian O': 'Indian Ocean'}.get(region) or nice(region)
        if region and where and region.lower() != where.lower() and where.lower() not in region.lower():
            where = f'{region}, {where}'
        kind = (r.get('morphology') or '').strip().lower().replace('volcanoes', 'volcano').replace('rows', 'row')
        where = re.sub(r'^(?=(United States|Philippines|West Indies|Indian Ocean|Red Sea|Banda Sea|Azores|'
                       r'Alaska Peninsula|[A-Z][\w ]+ Islands)\b)', 'the ', where)
        quiet = None
        if not r.get('eruption'):
            quiet = QUIET.get((r.get('agent') or '').split(',S')[0].replace('S,', '')) or \
                ('Death' if r.get('deaths') == 1 else 'Deaths')
        text = (f'{quiet} at {name}' if quiet else f'An eruption of {name}') + (f', a {kind}' if kind else '') + \
            (f' in {where}' if where else '') + f', {date_text(r)}'
        if r.get('vei') is not None:
            text += f': Volcanic Explosivity Index {r["vei"]}'
        text += '.'
        if quiet:
            text += ' The database lists it with the volcanic eruptions, but says that there was none.'
        harm = []
        dp = deaths_phrase(r)
        if dp:
            harm.append(dp)
        if r.get('injuries') is not None:
            harm.append(f'{num(r["injuries"])} injured')
        if r.get('housesDestroyed') is not None:
            harm.append(houses(r['housesDestroyed']))
        elif r.get('housesDestroyedAmountOrder'):
            harm.append(HOUSES[r['housesDestroyedAmountOrder']])
        if harm:
            text += ' The database records ' + ', '.join(harm[:-1]) + (' and ' if len(harm) > 1 else '') + harm[-1] + '.'
        ag = [AGENT[a.strip()] for a in (r.get('agent') or '').split(',') if a.strip() in AGENT]
        if ag and (r.get('deaths') or r.get('deathsTotal') or r.get('deathsAmountOrder')):
            text += f' It gives the cause{"s" if len(ag) > 1 else ""} of death as ' + ', '.join(ag[:-1]) + \
                (' and ' if len(ag) > 1 else '') + ag[-1] + '.'
        if r.get('damageAmountOrder') and not r.get('damageMillionsDollars'):
            text += f' It rates the damage as {damage(r)}.'
        ts = ts_by_vo.get(r['id'])
        if ts:
            hgt = f', with waves up to {num(ts["maxWaterHeight"])} m' if ts.get('maxWaterHeight') else ''
            text += f' It raised a tsunami{hgt}.'
        e = {'i': f'tp2v{r["id"]}', 'l': f'{quiet} at {name}' if quiet else f'Eruption of {name}', 'y': r['year'], 't': 'disaster',
             's': score(r, vei=r.get('vei')), 'src': PAGE['v'].format(r['id']), 'srcn': SRCN['v'], 'ds': DS,
             'd': text, 'lo': lo, 'la': la, 'loc': name}
        if r.get('month'):
            e['m'] = r['month']
            if r.get('day'):
                e['dd'] = r['day']
        elif r['year'] < 0:
            e['ya'] = 1
        mc = mc_of(modern, iso_names, r, lo, la)
        if mc:
            e['mc'] = mc
        recs[r['id']] = e
    return recs


def tsunami_records(rows, told, by, modern, iso_names, out_dup):
    recs = {}
    for r in rows.values():
        if r['id'] in told or (r.get('eventValidity') or 0) < 3 or r.get('latitude') is None \
                or r.get('longitude') is None or not r.get('year'):
            continue
        if have(by, r, r'tsunami|tidal wave|quake|erupt|volcan', 300):
            out_dup['t'] += 1
            continue
        lo, la = round(r['longitude'], 3), round(r['latitude'], 3)
        if far_off(modern, iso_names, r, lo, la):
            out_dup['far'] += 1
            continue
        label, phrase, loc = place_label(r.get('locationName'), r.get('country'))
        sure = 'definite' if r['eventValidity'] == 4 else 'probable'
        text = f'A tsunami {date_text(r)} {where_words(label, phrase)}'
        cause = CAUSE.get(r.get('causeCode'))
        text += f', which the database rates as {sure}' + (f' and caused by {cause}' if cause else '') + '.'
        if r.get('maxWaterHeight'):
            text += f' Waves up to {num(r["maxWaterHeight"])} m.'
        harm = []
        dp = deaths_phrase(r)
        if dp:
            harm.append(dp)
        if r.get('housesDestroyed') is not None:
            harm.append(houses(r['housesDestroyed']))
        elif r.get('housesDestroyedAmountOrder'):
            harm.append(HOUSES[r['housesDestroyedAmountOrder']])
        if harm:
            text += ' The database records ' + ', '.join(harm[:-1]) + (' and ' if len(harm) > 1 else '') + harm[-1] + '.'
        if r.get('damageAmountOrder'):
            text += f' It rates the damage as {damage(r)}.'
        e = {'i': f'tp2t{r["id"]}', 'l': f'Tsunami {label}', 'y': r['year'], 't': 'disaster', 's': score(r),
             'src': PAGE['t'].format(r['id']), 'srcn': SRCN['t'], 'ds': DS, 'd': text, 'lo': lo, 'la': la}
        if r.get('month'):
            e['m'] = r['month']
            if r.get('day'):
                e['dd'] = r['day']
        elif r['year'] < 0:
            e['ya'] = 1
        if loc:
            e['loc'] = loc
        mc = mc_of(modern, iso_names, r, lo, la)
        if mc:
            e['mc'] = mc
        recs[r['id']] = e
    return recs


def write(out, name, kind, recs):
    recs = sorted(recs, key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    doc = {'source': SRCN[kind] + ', ' + PAGE[kind].split('/view/')[0] + '/ (' + DS + '), as tools/open_ncei.py reads '
           'the answers of its Hazard Service API', 'events': recs}
    with open(os.path.join(out, name), 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern = Modern(data)
    for bb, iso, _ in modern.rows:
        b = BOXES.get(iso)
        BOXES[iso] = bb if not b else [min(b[0], bb[0]), min(b[1], bb[1]), max(b[2], bb[2]), max(b[3], bb[3])]
    iso_names = {}
    for name, iso, alts in json.load(open(os.path.join(data, 'modern_names.json'), encoding='utf-8')):
        for n in [name] + list(alts):
            iso_names[n.lower()] = iso
    by = ours(data)
    eq, ts, vo = load(src, 'eq'), load(src, 'ts'), load(src, 'vo')
    # year 0 does not exist in these databases' reckoning (1 BC is -1); a row with no year is left out
    for rows in (eq, ts, vo):
        for k in [k for k, r in rows.items() if not r.get('year')]:
            del rows[k]
    dup = collections.Counter()
    ts_ok = {k: r for k, r in ts.items() if (r.get('eventValidity') or 0) >= 3}
    ts_by_eq = {r['earthquakeEventId']: r for r in ts_ok.values() if r.get('earthquakeEventId') in eq}
    ts_by_vo = {r['volcanoEventId']: r for r in ts_ok.values() if r.get('volcanoEventId') in vo}
    q = quake_records(eq, ts_by_eq, by, modern, iso_names, dup)
    v = eruption_records(vo, ts_by_vo, by, modern, iso_names, dup)
    # a tsunami goes in on its own only when no earthquake or eruption of the databases tells it: one whose
    # earthquake or eruption we have already (ours or these files') is told there
    told = {r['id'] for r in ts_ok.values() if r.get('earthquakeEventId') in eq or r.get('volcanoEventId') in vo}
    t = tsunami_records(ts, told, by, modern, iso_names, dup)
    write(out, 'open_ncei_quakes.json', 'q', list(q.values()))
    write(out, 'open_ncei_tsunamis.json', 't', list(t.values()))
    write(out, 'open_ncei_eruptions.json', 'v', list(v.values()))
    print(f'{len(q)} earthquakes ({dup["q"]} already ours), {len(t)} tsunamis ({dup["t"]} already ours), '
          f'{len(v)} eruptions ({dup["v"]} already ours); {dup["far"]} left out with a point far from the '
          f'country they name')
    if '--report' in sys.argv:
        allr = list(q.values()) + list(t.values()) + list(v.values())
        per = collections.Counter((e['y'] // 100) * 100 for e in allr)
        print(sorted(per.items())[:60])
        for e in allr[::max(1, len(allr) // 25)]:
            print(e['y'], e['l'], '|', e['d'][:240])


if __name__ == '__main__':
    main()
