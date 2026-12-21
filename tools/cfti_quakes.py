#!/usr/bin/env python3
"""Strong earthquakes of antiquity and the Middle Ages around the Mediterranean from CFTI5Med, the Catalogue of
Strong Earthquakes in Italy (461 BC to 1997) and in the Mediterranean area (760 BC to 1500) (E. Guidoboni, G.
Ferrari, D. Mariotti, A. Comastri, G. Tarabusi, G. Sgattoni and G. Valensise, INGV, 2018; CC BY 4.0), read from
the table of epicentres its authors deposited at PANGAEA:

    https://doi.pangaea.de/10.1594/PANGAEA.896750?format=textfile

    python3 -I tools/cfti_quakes.py cfti5med_epicentres.tab tools/curated/added/cfti_quakes.json --data data

The table gives each earthquake's date, epicentre (computed from the effects, put at the one place with effects,
or at the middle of the region the sources name), the epicentral intensity on the Mercalli-Cancani-Sieberg scale
(Io), a magnitude estimated from the effects, and the number of places with effects. This takes the earthquakes of
the years before 1000, anywhere in the catalogue, and those of 1000 to 1500 of its Mediterranean part outside the
area of EPICA (tools/epica_quakes.py: Europe and the Aegean north of 35°N and west of 32.5°E, from 1000), that is
North Africa, Cyprus, the Levant, eastern Anatolia and the Caucasus, that were heavily damaging or worse at the
epicentre (Io 8 or more) or reached magnitude 6.0. It leaves out those the catalogue marks false or doubtful, and
those our events already have: an earthquake or tsunami within 300 km of the same year and day (a day either side,
where both give one), NOAA's (tools/open_ncei.py) and EPICA's included; before 1000, whose sources' years and days
often differ, any within 300 km of a year either side. Writes 'tp1k…' records, "Earthquake at Nicaea (İznik),
Turkey" (disaster), at the epicentre, the catalogue's area name put into English, with the date, the magnitude, the
intensity and the number of places, linking the earthquake's page in the catalogue. An epicentre put at the middle
of a region is marked as an approximate place. The score is 2, 3 from magnitude 6.5 or Io 10, and 4 from
magnitude 7.
"""
import collections
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern                                   # noqa: E402
from epica_quakes import DEGREE, MONTH, country_names, km      # noqa: E402

PREFIX = 'tp1k'
SRCN = 'CFTI5Med, Catalogue of Strong Earthquakes in Italy and the Mediterranean (Guidoboni and others, INGV, 2018)'
PAGE = 'https://storing.ingv.it/cfti/cfti5/quake.php?{}EN'
DS = 'CC BY 4.0'

# the catalogue's area names put into English: the whole phrase after "Earthquake", and the place for 'loc'
PLACES = {
    # the Levant, Egypt and North Africa
    'Afamiyah': ('at Apamea', 'Apamea'),
    'Al-Karak': ('near Kerak', 'Kerak'),
    'Al-Ladhiqiya': ('at Latakia', 'Latakia'),
    'Al-Marqab': ('at Marqab Castle', 'Marqab'),
    'Gabala': ('at Gabala (Jableh)', 'Jableh'),
    'Tudmur': ('at Palmyra (Tadmur)', 'Palmyra'),
    'Tripolis': ('at Tripoli', 'Tripoli'),
    'Sedot Yam': ('at Caesarea Maritima', 'Caesarea'),
    "â'Akko": ('at Acre', 'Acre'),
    'Elat': ('at Eilat', 'Eilat'),
    'Palestine [Jerusalem]': ('at Jerusalem', 'Jerusalem'),
    "Israeliâ'Palest. area": ('in Palestine', 'Palestine'),
    'Palestine, Syria': ('in Palestine and Syria', 'Palestine'),
    "Syriaâ'Cyprus": ('in Syria and Cyprus', 'Syria'),
    "Syriaâ'Lebanon": ('in Syria and Lebanon', 'Syria'),
    'Mesopotamia': ('in Mesopotamia', 'Mesopotamia'),
    'Mesopotamia, Syria': ('in Mesopotamia', 'Mesopotamia'),
    'Lebanon': ('in Lebanon', 'Lebanon'),
    'Egypt': ('in Egypt', 'Egypt'),
    'Libya': ('in Libya', 'Libya'),
    'Shahhat': ('at Cyrene (Shahhat)', 'Shahhat'),
    # Anatolia and Thrace
    'Asia minor': ('in Asia Minor', 'Asia Minor'),
    'European Turkey': ('in Thrace', 'Thrace'),
    'south-east. Turkey': ('in south-eastern Turkey', 'Turkey'),
    'Turkey, Syria': ('in Turkey and Syria', 'Turkey'),
    "Turkeyâ'Syria": ('in Turkey and Syria', 'Turkey'),
    'Cilicia': ('in Cilicia', 'Cilicia'),
    'Galatia': ('in Galatia', 'Galatia'),
    'Isauria': ('in Isauria', 'Isauria'),
    'Hesat region': ('in the Hesat region', 'Hesat'),
    'Istanbul': ('at Constantinople', 'Istanbul'),
    'Istanbul area': ('near Constantinople', 'Istanbul'),
    'MakrikÃ¶y': ('at Hebdomon (Bakırköy)', 'Bakırköy'),
    'YesilkÃ¶y/KÃ¼Ã§Ã¼k Ã?ekmece': ('at Yeşilköy and Küçükçekmece', 'Küçükçekmece'),
    'Izmir': ('at Smyrna (İzmir)', 'İzmir'),
    'Smyrna': ('at Smyrna (İzmir)', 'İzmir'),
    'Izmit': ('at Nicomedia (İzmit)', 'İzmit'),
    'Iznik': ('at Nicaea (İznik)', 'İznik'),
    'Bergama': ('at Pergamon (Bergama)', 'Bergama'),
    'Geyre': ('at Aphrodisias (Geyre)', 'Aphrodisias'),
    'Pamukkale': ('at Hierapolis (Pamukkale)', 'Pamukkale'),
    'Demre': ('at Myra (Demre)', 'Demre'),
    'Tekirova': ('at Phaselis (Tekirova)', 'Tekirova'),
    'Dinar': ('at Apamea Kibotos (Dinar)', 'Dinar'),
    'Niksar': ('at Neocaesarea (Niksar)', 'Niksar'),
    'Amasia': ('at Amasya', 'Amasya'),
    'Maras': ('at Maraş (Kahramanmaraş)', 'Kahramanmaraş'),
    'Aliaga': ('at Aliağa', 'Aliağa'),
    'Aydin': ('at Aydın', 'Aydın'),
    'Aysehoca': ('at Ayşehoca', 'Ayşehoca'),
    'Balkiz (n. Erdek)': ('at Balkız, near Erdek', 'Erdek'),
    'Diyarbakir': ('at Amida (Diyarbakır)', 'Diyarbakır'),
    'Ercis': ('at Erciş', 'Erciş'),
    'Manisa, Sart': ('at Manisa and Sardis', 'Manisa'),
    'Marmara (island)': ('on Marmara Island', 'Marmara Island'),
    'Sea of Marmara': ('in the Sea of Marmara', 'Sea of Marmara'),
    'Tekirdag': ('at Tekirdağ', 'Tekirdağ'),
    'Yakapinar': ('at Yakapınar', 'Yakapınar'),
    'Yaygin': ('at Yaygın', 'Yaygın'),
    'SÃ¼rÃ¼Ã§': ('at Suruç', 'Suruç'),
    'IslÃ¢hiye': ('at İslahiye', 'İslahiye'),
    'Ã?ankiri': ('at Çankırı', 'Çankırı'),
    'Ã?agilham': ('near Elbistan', 'Elbistan'),
    'Tolotapâ': ("at Tolotap'", "Tolotap'"),
    # the Caucasus and Iran
    'Artasat': ('at Artashat', 'Artashat'),
    "Vajoc' Jor": ('in Vayots Dzor', 'Vayots Dzor'),
    'Mshakavankâ': ("at Mshakavank'", "Mshakavank'"),
    'Ganca': ('at Ganja', 'Ganja'),
    # Greece, the islands and the Balkans
    'Aegium': ('at Aegium (Aigio)', 'Aigio'),
    'Edhessa': ('at Edessa', 'Edessa'),
    'Galaxidhion': ('at Galaxidi', 'Galaxidi'),
    'Iraklion': ('at Heraklion', 'Heraklion'),
    'Mitylene': ('at Mytilene', 'Mytilene'),
    'Nafpactos': ('at Nafpaktos', 'Nafpaktos'),
    'Kiparissi': ('at Kyparissi', 'Kyparissi'),
    'W. Peloponnese': ('in the western Peloponnese', 'Peloponnese'),
    'Gulf of Corinth': ('in the Gulf of Corinth', 'Gulf of Corinth'),
    'Greece': ('in Greece', 'Greece'),
    'Creta-Gortyna': ('at Gortyna, Crete', 'Gortyna'),
    'Gortyna': ('at Gortyna, Crete', 'Gortyna'),
    'Crete': ('on Crete', 'Crete'),
    'Crete  (the island of)': ('on Crete', 'Crete'),
    'Crete island': ('on Crete', 'Crete'),
    'Rhodes': ('on Rhodes', 'Rhodes'),
    'Rhodes (the island of)': ('on Rhodes', 'Rhodes'),
    'Cos (the island of)': ('on Kos', 'Kos'),
    'Kos island': ('on Kos', 'Kos'),
    'Chios island': ('on Chios', 'Chios'),
    'Cephalonia isl.': ('on Cephalonia', 'Cephalonia'),
    'Corfu': ('on Corfu', 'Corfu'),
    'Euboea': ('on Euboea', 'Euboea'),
    'Euboea island': ('on Euboea', 'Euboea'),
    'Cyprus': ('on Cyprus', 'Cyprus'),
    'Cyprus island': ('on Cyprus', 'Cyprus'),
    'Ammochostos': ('at Famagusta', 'Famagusta'),
    'DurrÃ«s': ('at Durrës', 'Durrës'),
    # Spain
    'Caldés Malavella': ('at Caldes de Malavella', 'Caldes de Malavella'),
    'PuigcerdÃ': ('at Puigcerdà', 'Puigcerdà'),
    'Catalonia': ('in Catalonia', 'Catalonia'),
    'Centr.Pyrenees': ('in the central Pyrenees', 'Pyrenees'),
    'Cordoba': ('at Córdoba', 'Córdoba'),
    # Italy before 1000
    'Roma': ('at Rome', 'Rome'),
    'Area vesuviana': ('around Vesuvius', 'Vesuvius'),
    'Pompei (NA)': ('at Pompeii', 'Pompeii'),
    'Potentia (MC)': ('at Potentia (Porto Recanati)', 'Porto Recanati'),
    'Classe (RA)-Ravenna': ('at Classe and Ravenna', 'Ravenna'),
    'Modena-Reggio Emilia': ('at Modena and Reggio Emilia', 'Modena'),
    'Stretto di Messina': ('in the Strait of Messina', 'Strait of Messina'),
    'Etruria': ('in Etruria', 'Etruria'),
    'Picenum': ('in Picenum', 'Picenum'),
    'Sabina': ('in the Sabina', 'Sabina'),
    'Sannio': ('in Samnium', 'Samnium'),
    'Irpinia': ('in Irpinia', 'Irpinia'),
    'Italia centrale': ('in central Italy', 'Italy'),
}
# the modern country of a place the epicentre's point may not fall in
LOC_ISO = {**{p: 'GR' for p in ('Crete', 'Gortyna', 'Heraklion', 'Rhodes', 'Kos', 'Chios', 'Cephalonia', 'Corfu',
                                'Euboea', 'Mytilene')},
           **{p: 'CY' for p in ('Cyprus', 'Famagusta', 'Paphos')},
           'Kerak': 'JO', 'Marmara Island': 'TR', 'Acre': 'IL', 'Caesarea': 'IL', 'Latakia': 'SY', 'Eilat': 'IL'}
# earthquakes our events have under another year: the Sparta earthquake, 469 BC here and 464 BC in ours
SAME = {'M1008'}
# no country after these: they name more than one, or a country already
NO_SUFFIX = {'in Palestine and Syria', 'in Syria and Cyprus', 'in Syria and Lebanon', 'in Turkey and Syria',
             'in south-eastern Turkey', 'in Asia Minor', 'in central Italy'}
SEA = re.compile(r'\b(Gulf|Sea|Strait)\b')
# names whose letters the table lost, as they are quoted (None: not quoted)
DISPLAY = {"Israeliâ'Palest. area": 'Israeli–Palest. area', "Syriaâ'Cyprus": 'Syria–Cyprus',
           "Syriaâ'Lebanon": 'Syria–Lebanon', "Turkeyâ'Syria": 'Turkey–Syria', "â'Akko": '‘Akko',
           'Mshakavankâ': 'Mshakavank’', 'Tolotapâ': 'Tolotap’', 'PuigcerdÃ': 'Puigcerdà',
           'YesilkÃ¶y/KÃ¼Ã§Ã¼k Ã?ekmece': 'Yesilköy/Küçük Çekmece', 'Ã?ankiri': 'Çankiri',
           'Ã?agilham': None}


def fix(s):
    """Repair the table's doubly encoded names ('DurrÃ«s' -> 'Durrës') where that can be done."""
    try:
        return s.encode('cp1252').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s


def plain(s):
    """Without accents, for comparing: 'Yakapınar' -> 'yakapinar'."""
    s = unicodedata.normalize('NFKD', s.replace('ı', 'i'))
    return ''.join(c for c in s if not unicodedata.combining(c)).lower()


def place(raw):
    """(the phrase after 'Earthquake', loc) for an area name."""
    if raw in PLACES:
        return PLACES[raw]
    name = fix(raw).strip()
    name = re.sub(r'\s*\([A-Z]{2}\)', '', name).strip()             # "Spoleto (PG)": the province
    if name.endswith('?'):
        name = name.rstrip('?').strip()
        return f'near {name}', name
    m = re.fullmatch(r'(.+?) area', name)
    if m:
        return f'near {m[1]}', m[1]
    return f'at {name}', name


def year_text(y):
    return f'{-y} BC' if y < 0 else (f'AD {y}' if y < 1000 else str(y))


def ours(data):
    """Our events about earthquakes and tsunamis, by year: [(lon, lat, month, day)]."""
    by = collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if e['i'].startswith(PREFIX) or e.get('lo') is None:
                continue
            words = (e['l'] + ' ' + (e.get('d') or '') + ' ' + (e.get('w') or '')).lower()
            if re.search(r'quake|seism|tremor|terremot|erdbeben|séisme|terremoto|tsunami', words):
                by[e['y']].append((e['lo'], e['la'], e.get('m'), e.get('dd')))
    return by


def have(by, y, m, d, lo, la):
    """An earthquake (or tsunami) of ours within 300 km of the same date. Before 1000 the sources' years and days
    often differ, so any of a year either side counts; from 1000 the same year, and the same day (a day either side)
    where both give one."""
    for y0 in ((y - 1, y, y + 1) if y < 1000 else (y,)):
        for h in by.get(y0, ()):
            if km((lo, la), (h[0], h[1])) > 300:
                continue
            if y < 1000 or not (m and d and h[2] and h[3]):
                return True
            if h[2] == m and abs(h[3] - d) <= 1 or abs((h[2] * 31 + h[3]) - (m * 31 + d)) <= 2:
                return True
    return False


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1] if '--data' in sys.argv else 'data'
    text = open(src, encoding='utf-8', errors='replace').read()
    lines = text[text.index('*/') + 2:].strip('\n').splitlines()
    rows = [r.split('\t') for r in lines[1:] if r.strip()]
    modern = Modern(data)
    names = country_names(data)
    by = ours(data)
    stats, recs = collections.Counter(), []
    for r in rows:
        r += [''] * (20 - len(r))
        code, y, mo, da = r[0].strip(), int(r[3]), r[4].strip(), r[5].strip()
        la, lo = num(r[9]), num(r[10])
        raw, kind, io, mag, nobs, note, area = r[11].strip(), r[13].strip(), num(r[14]), num(r[15]), r[16], \
            r[18].strip(), r[19].strip()
        if not (y < 1000 or (area == 'MED' and y <= 1500)):
            continue
        if note in ('F', 'D'):
            stats['false or doubtful'] += 1
            continue
        if not ((io or 0) >= 8 or (mag or 0) >= 6.0) or lo is None or la is None:
            continue
        stats['heavily damaging or magnitude 6'] += 1
        if y >= 1000 and la is not None and lo is not None and la >= 35 and lo <= 32.5:
            # EPICA's area (Europe and the Aegean from 35°N, west of 32.5°E) is EPICA's from 1000
            stats["in EPICA's area from 1000"] += 1
            continue
        m = int(mo) if mo.isdigit() else None
        d = int(da) if da.isdigit() and m else None
        lo, la = round(lo, 3), round(la, 3)
        if code in SAME or have(by, y, m, d, lo, la):
            stats['ours already'] += 1
            continue
        phrase, loc = place(raw)
        mc = LOC_ISO.get(loc) or modern.near(lo, la)
        if not mc:
            for step in (0.5, 1.0, 1.5):
                for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                    mc = modern.iso(lo + dx * step, la + dy * step)
                    if mc:
                        break
                if mc:
                    break
        cname = names.get(mc, '')
        if cname and cname.lower() not in phrase.lower() and not SEA.search(phrase) and phrase not in NO_SUFFIX:
            phrase = f'{phrase}, {cname}'
        when = f'on {d} {MONTH[m - 1]} {year_text(y)}' if m and d else \
            f'in {MONTH[m - 1]} {year_text(y)}' if m else f'in {year_text(y)}'
        bits = []
        if mag:
            bits.append(f'magnitude about {mag:.1f}')
        if io:
            whole = int(io)
            words = DEGREE.get(whole, '') + (f' to {DEGREE[whole + 1]}' if io != whole and whole + 1 in DEGREE else '')
            bits.append(f'intensity {io:g} at the epicentre ({words})')
        body = f'An earthquake {when} {phrase}'
        body += (': ' + ' and '.join(bits)) if bits else ''
        n = int(nobs) if nobs.strip().isdigit() else 0
        if bits and n:
            them = 'them' if len(bits) > 1 else 'it'
            where = f'{n:,} places' if n > 1 else 'one place'
            body += f', as CFTI5Med estimates {them} from its effects at {where}.'
        else:
            body += '.'
        shown = DISPLAY.get(raw, fix(raw))
        if raw and shown and plain(re.sub(r'\s*\([A-Z]{2}\)|\s+area$|\?$', '', shown).strip()) not in plain(phrase):
            body += f' CFTI5Med names the area “{shown}”.'
        s = 4 if (mag or 0) >= 7 else 3 if (mag or 0) >= 6.5 or (io or 0) >= 10 else 2
        e = {'i': PREFIX + code.lower(), 'l': f'Earthquake {phrase}', 'y': y, 't': 'disaster', 's': s,
             'src': PAGE.format(code), 'srcn': SRCN, 'ds': DS, 'd': body, 'lo': lo, 'la': la}
        if m:
            e['m'] = m
            if d:
                e['dd'] = d
        if loc:
            e['loc'] = loc
        if mc:
            e['mc'] = mc
        if kind == 'Region, area' or phrase.startswith('in '):
            e['ap'] = 1
        recs.append(e)
        stats['kept'] += 1
    ids = collections.Counter(e['i'] for e in recs)
    assert not [i for i, c in ids.items() if c > 1], 'duplicate ids'
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    src_line = ('CFTI5Med, Catalogue of Strong Earthquakes in Italy (461 BC-1997) and in the Mediterranean area '
                '(760 BC-1500): Guidoboni E., Ferrari G., Mariotti D., Comastri A., Tarabusi G., Sgattoni G., '
                'Valensise G. (2018), INGV, https://doi.org/10.6092/ingv.it-cfti5, epicentre table at '
                'https://doi.org/10.1594/PANGAEA.896750 (CC BY 4.0), as tools/cfti_quakes.py reads it')
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'source': src_line, 'events': recs}, ensure_ascii=False, indent=1) + '\n')
    print(f'{os.path.basename(out)}: {len(recs)} records; ' + ', '.join(f'{k}: {v}' for k, v in sorted(stats.items())))
    if '--report' in sys.argv:
        for e in recs:
            print(e['y'], e['l'], '|', e['d'])


if __name__ == '__main__':
    main()
