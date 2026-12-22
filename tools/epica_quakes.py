#!/usr/bin/env python3
"""Damaging European earthquakes of 1000 to 1899 from EPICA, the European PreInstrumental earthquake CAtalogue
(A. Rovida and A. Antonucci, version 1.1, Istituto Nazionale di Geofisica e Vulcanologia, 2021,
https://doi.org/10.13127/epica.1.1; CC BY 4.0), read from its spreadsheet:

    https://www.emidius.eu/epica/data/EPICA_v1.1.xlsx

    python3 -I tools/epica_quakes.py EPICA_v1.1.xlsx tools/curated/added/epica_quakes.json --data data

EPICA gives the 5,703 earthquakes of moment magnitude (Mw) 4 or more known in Europe, Turkey's west and the seas
around them from 1000 to 1899, each with the epicentral area the study it follows names, the epicentre, the
epicentral intensity (Io, on the European Macroseismic Scale or, in Italy, the Mercalli-Cancani-Sieberg scale) and
Mw. This takes the 706 that were heavily damaging or worse at the epicentre (Io 8 or more) or reached Mw 6.0, and
leaves out one our events already have: an earthquake of the same year (and of the same day, a day either side,
where both give one) within 300 km, NOAA's significant earthquakes (tools/open_ncei.py) included. Writes 'tp2k…'
records, "Earthquake in southern Calabria, Italy" (disaster), at the epicentre, the catalogue's area name put into
English ("Calabria meridionale", "Reatino" for the country around Rieti, "V af Heklu" west of Hekla), with the date,
Mw, the intensity and the number of places whose effects it rests on. The score is 2, 3 from Mw 6.5 or Io 10, and
4 from Mw 7.
"""
import collections
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from open_data import Modern      # noqa: E402

PREFIX = 'tp2k'
SRCN = 'EPICA, European PreInstrumental earthquake CAtalogue, version 1.1 (Rovida and Antonucci, INGV, 2021)'
PAGE = 'https://www.emidius.eu/AHEAD/event/{}'
DS = 'CC BY 4.0'
MONTH = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
         'November', 'December']
# the scales' words for the degrees (EMS-98; MCS reads alike at these degrees)
DEGREE = {4: 'largely observed', 5: 'strong', 6: 'slightly damaging', 7: 'damaging', 8: 'heavily damaging',
          9: 'destructive', 10: 'very destructive', 11: 'devastating', 12: 'completely devastating'}

# the catalogue's area names put into English: the whole phrase after "Earthquake", and the place for 'loc'
PLACES = {
    # Italy: the country around a town ("Reatino": the land of Rieti), regions, valleys and mountains
    'Aquilano': ('in the country around L\'Aquila', "L'Aquila"),
    'Castelli dell’Aquilano': ('in the villages around L\'Aquila', "L'Aquila"),
    'Amatriciano': ('in the country around Amatrice', 'Amatrice'),
    'Anconetano': ('in the country around Ancona', 'Ancona'),
    'Asolano': ('in the country around Asolo', 'Asolo'),
    'Bellunese': ('in the country around Belluno', 'Belluno'),
    'Beneventano-Irpinia': ('in the country around Benevento and in Irpinia', 'Benevento'),
    'Bolognese': ('in the country around Bologna', 'Bologna'),
    'Cagliese': ('in the country around Cagli', 'Cagli'),
    'Catanese': ('in the country around Catania', 'Catania'),
    'Cosentino': ('in the country around Cosenza', 'Cosenza'),
    'Crotonese': ('in the country around Crotone', 'Crotone'),
    'Fabrianese': ('in the country around Fabriano', 'Fabriano'),
    'Fiorentino': ('in the country around Florence', 'Florence'),
    'Foggiano': ('in the country around Foggia', 'Foggia'),
    'Messinese': ('in the country around Messina', 'Messina'),
    'Orvietano': ('in the country around Orvieto', 'Orvieto'),
    'Parmense': ('in the country around Parma', 'Parma'),
    'Reatino': ('in the country around Rieti', 'Rieti'),
    'Riminese': ('in the country around Rimini', 'Rimini'),
    'Siracusano': ('in the country around Syracuse', 'Syracuse'),
    'Siracusa': ('at Syracuse', 'Syracuse'),
    'Veronese': ('in the country around Verona', 'Verona'),
    'sub-Appennino Maceratese': ('in the hills of the province of Macerata', 'Macerata'),
    'Appennino bolognese': ('in the Apennines of Bologna', 'Apennines'),
    'Appennino modenese': ('in the Apennines of Modena', 'Apennines'),
    'Appennino romagnolo': ('in the Apennines of Romagna', 'Apennines'),
    'Appennino tosco-emiliano': ('in the Tuscan-Emilian Apennines', 'Apennines'),
    'Appennino umbro': ('in the Umbrian Apennines', 'Apennines'),
    'Appennino umbro-marchigiano': ('in the Apennines of Umbria and the Marche', 'Apennines'),
    'Appennino umbro-reatino': ('in the Apennines of Umbria and Rieti', 'Apennines'),
    'Alpi Apuane': ('in the Apuan Alps', 'Apuan Alps'),
    'Alpi Marittime': ('in the Maritime Alps', 'Maritime Alps'),
    'Alpi orientali': ('in the eastern Alps', 'Alps'),
    'Eastern Alps': ('in the eastern Alps', 'Alps'),
    'Prealpi carniche': ('in the Carnic Prealps', 'Carnic Prealps'),
    'Alta Valnerina': ('in the upper Valnerina', 'Valnerina'),
    'Val Tiberina': ('in the upper Tiber valley', 'Valtiberina'),
    'Vall d\'en Bas-Olot': ('at Olot', 'Olot'),
    'Valle Staffora': ('in the Staffora valley', 'Staffora'),
    'Valle del Clitunno': ('in the Clitunno valley', 'Clitunno'),
    'Valle del Crati': ('in the Crati valley', 'Crati'),
    'Valle del Pellice': ('in the Pellice valley', 'Pellice'),
    'Valle del Taro-Lunigiana': ('in the Taro valley and the Lunigiana', 'Lunigiana'),
    'Valle del Topino': ('in the Topino valley', 'Topino'),
    'Valle dell\'Oglio': ('in the Oglio valley', 'Oglio'),
    'Valle d’Illasi': ('in the Illasi valley', 'Illasi'),
    'Middle Aterno Valley': ('in the middle Aterno valley', 'Aterno'),
    'Colli Albani': ('in the Alban Hills', 'Alban Hills'),
    'Campi Flegrei': ('in the Phlegraean Fields', 'Phlegraean Fields'),
    'Isola d’Ischia': ('on Ischia', 'Ischia'),
    'Sicilia orientale': ('in eastern Sicily', 'Sicily'),
    'Sicilia Settentrionale': ('in northern Sicily', 'Sicily'),
    'Sicilia settentrionale': ('in northern Sicily', 'Sicily'),
    'Sicilia nord-orientale': ('in north-eastern Sicily', 'Sicily'),
    'Calabria centrale': ('in central Calabria', 'Calabria'),
    'Calabria centro-meridionale': ('in south-central Calabria', 'Calabria'),
    'Calabria meridionale': ('in southern Calabria', 'Calabria'),
    'Calabria settentrionale': ('in northern Calabria', 'Calabria'),
    'Basilicata meridionale': ('in southern Basilicata', 'Basilicata'),
    'Marche meridionali': ('in the southern Marche', 'Marche'),
    'Romagna meridionale': ('in southern Romagna', 'Romagna'),
    'Romagna sud-orientale': ('in south-eastern Romagna', 'Romagna'),
    'Toscana settentrionale': ('in northern Tuscany', 'Tuscany'),
    'Umbria meridionale': ('in southern Umbria', 'Umbria'),
    'Liguria occidentale': ('in western Liguria', 'Liguria'),
    'Irpinia-Basilicata': ('in Irpinia and Basilicata', 'Irpinia'),
    'Sorano-Marsica': ('at Sora and in the Marsica', 'Sora'),
    'Barletta-Bisceglie': ('at Barletta and Bisceglie', 'Barletta'),
    'Carinzia': ('in Carinthia', 'Carinthia'),
    'S. M. Ammalati': ('at Santa Maria Ammalati', 'Santa Maria Ammalati'),
    'S. Marco in Lamis': ('at San Marco in Lamis', 'San Marco in Lamis'),
    'Southwestern flank': ('on the south-western flank of Etna', 'Etna'),
    'Lesina': ('at Lesina, Apulia', 'Lesina'),
    # the Iberian peninsula and the Atlantic
    'Andalucia Occidental': ('in western Andalusia', 'Andalusia'),
    'Golfo de Cádiz': ('in the Gulf of Cádiz', 'Gulf of Cádiz'),
    'Mar de Alborán': ('in the Alboran Sea', 'Alboran Sea'),
    'Océano Atlántico': ('in the Atlantic', 'Atlantic'),
    '[Océano Atlántico]': ('in the Atlantic', 'Atlantic'),
    'NW. de Málaga': ('north-west of Málaga', 'Málaga'),
    'SW Cabo San Vicente': ('south-west of Cape St. Vincent', 'Cape St. Vincent'),
    'Offshore Portugal': ('off Portugal', 'Portugal'),
    'Lisboa': ('at Lisbon', 'Lisbon'),
    'Alhama de Almeria': ('at Alhama de Almería', 'Alhama de Almería'),
    'Osor-Amer': ('at Osor and Amer', 'Amer'),
    'RIOJA (LOGRONO-ARNEDO)': ('at Logroño and Arnedo', 'Logroño'),
    # France
    'ALPES NICOISES (COARAZE)': ('at Coaraze', 'Coaraze'),
    'ALPES NICOISES (ROQUEBILLIERE)': ('at Roquebillière', 'Roquebillière'),
    'BIGORRE (BAGNERES-DE-BIGORRE)': ('at Bagnères-de-Bigorre', 'Bagnères-de-Bigorre'),
    'BIGORRE (JUNCALAS)': ('at Juncalas', 'Juncalas'),
    'HAUT-VERDON (CHASTEUIL)': ('at Chasteuil', 'Chasteuil'),
    'HAUTES-VOSGES (REMIREMONT)': ('at Remiremont', 'Remiremont'),
    'LIMAGNE (RIOM)': ('at Riom', 'Riom'),
    'MARAIS BRETON (BOUIN)': ('at Bouin', 'Bouin'),
    'MOYENNE-DURANCE (MANOSQUE)': ('at Manosque', 'Manosque'),
    'HAINAUT (CHARLEROI ?)': ('in Hainaut', 'Hainaut'),
    'Ardenne': ('in the Ardennes', 'Ardennes'),
    # Central and south-eastern Europe
    'Europe Orientale': (None, None),        # central Slovakia: named by the country
    'Mor/Ungarn': ('at Mór', 'Mór'),
    'Komaron': ('at Komárno', 'Komárno'),
    'Pest-Buda': ('at Pest and Buda', 'Buda'),
    'Brig-Naters': ('at Brig and Naters', 'Brig'),
    'Stalden-Visp': ('at Stalden and Visp', 'Visp'),
    'Isperich': ('at Isperih', 'Isperih'),
    'Kjustendil': ('at Kyustendil', 'Kyustendil'),
    '[Vrancea deep]': ('deep under Vrancea', 'Vrancea'),
    '[Keflavik pen.]': ('near Keflavík', 'Keflavík'),
    '[Kefallinia]': ('on Cephalonia', 'Cephalonia'),
    '[Brasov]': ('near Brașov', 'Brașov'),
    '[Central Serbia]': ('in central Serbia', 'Serbia'),
    '[Central Dalmatia]': ('in central Dalmatia', 'Dalmatia'),
    '[Eastern Bosnia]': ('in eastern Bosnia', 'Bosnia'),
    # Albania, Greece and Turkey
    'Argyrocastro': ('at Gjirokastër', 'Gjirokastër'),
    'Chimara': ('at Himarë', 'Himarë'),
    'Durres': ('at Durrës', 'Durrës'),
    'Shkoder': ('at Shkodër', 'Shkodër'),
    'Vlore': ('at Vlorë', 'Vlorë'),
    'Delvino': ('at Delvinë', 'Delvinë'),
    'Delvino?': ('at Delvinë', 'Delvinë'),
    'Konispole': ('at Konispol', 'Konispol'),
    'Jannena': ('at Ioannina', 'Ioannina'),
    'Proussa': ('at Bursa', 'Bursa'),
    'Nicomedea': ('at Nicomedia (İzmit)', 'İzmit'),
    'Redestos': ('at Rodosto (Tekirdağ)', 'Tekirdağ'),
    'Andrianoupoli': ('at Adrianople (Edirne)', 'Edirne'),
    'Dimetoka (Greece) and Edirne': ('at Didymoteicho and Edirne', 'Didymoteicho'),
    'Priguiponisia': ('in the Princes\' Islands', 'Princes\' Islands'),
    'Proeconesos': ('on Proconnesus (Marmara Island)', 'Marmara Island'),
    'Marmara Sea': ('in the Sea of Marmara', 'Sea of Marmara'),
    'Sea of Marmara': ('in the Sea of Marmara', 'Sea of Marmara'),
    'North Aegean': ('in the northern Aegean', 'Aegean Sea'),
    'Maliakos Gulf': ('in the Malian Gulf', 'Malian Gulf'),
    'Western Gulf of Corinth': ('in the western Gulf of Corinth', 'Gulf of Corinth'),
    'W. Peloponnese': ('in the western Peloponnese', 'Peloponnese'),
    'Locris-Central Greece': ('in Locris, central Greece', 'Locris'),
    'Athos': ('at Mount Athos', 'Mount Athos'),
    'Pindos': ('in the Pindus mountains', 'Pindus'),
    'Agrafa': ('in the Agrafa', 'Agrafa'),
    'Galaxidhion': ('at Galaxidi', 'Galaxidi'),
    'Corinthos': ('at Corinth', 'Corinth'),
    '[Corinth]': ('near Corinth', 'Corinth'),
    'Thermopyles': ('at Thermopylae', 'Thermopylae'),
    'Patra': ('at Patras', 'Patras'),
    'Nafpactos': ('at Nafpaktos', 'Nafpaktos'),
    'Navarino': ('at Navarino (Pylos)', 'Pylos'),
    'Philiatra': ('at Filiatra', 'Filiatra'),
    'Heraklio': ('at Heraklion', 'Heraklion'),
    'Hierapetra': ('at Ierapetra', 'Ierapetra'),
    'Midili': ('at Mytilene', 'Mytilene'),
    'Rhodos': ('on Rhodes', 'Rhodes'),
    'Leukada': ('on Lefkada', 'Lefkada'),
    'Syme': ('on Symi', 'Symi'),
    'Chalke': ('on Chalki', 'Chalki'),
    'Melos': ('on Milos', 'Milos'),
    'Thera': ('on Santorini (Thera)', 'Santorini'),
    'Euboea island': ('on Euboea', 'Euboea'),
    'Imroz': ('on Imbros (Gökçeada)', 'Gökçeada'),
    'Bozcaada': ('on Tenedos (Bozcaada)', 'Bozcaada'),
    'Cephalonia-Lixouri': ('at Lixouri, Cephalonia', 'Lixouri'),
    'Tire - Izmir': ('at Tire, near Izmir', 'Tire'),
    'Emet and vicinity': ('at Emet', 'Emet'),
    'Cesme': ('at Çeşme', 'Çeşme'),
    'Foca': ('at Foça', 'Foça'),
    'Soke': ('at Söke', 'Söke'),
    'Kusadasi': ('at Kuşadası', 'Kuşadası'),
    'Kemalpasa': ('at Kemalpaşa', 'Kemalpaşa'),
    'Aydin': ('at Aydın', 'Aydın'),
    'Tavsanlu': ('at Tavşanlı', 'Tavşanlı'),
    'Balikesir': ('at Balıkesir', 'Balıkesir'),
    'Iznik': ('at İznik', 'İznik'),
    'Izmit': ('at İzmit', 'İzmit'),
    'Mugla': ('at Muğla', 'Muğla'),
    'Fethiye, Mugla': ('at Fethiye and Muğla', 'Fethiye'),
    'Dinar-Afyonkarahisar': ('at Dinar and Afyonkarahisar', 'Dinar'),
}
# the modern country of a place the epicentre's point may not fall in (an island off another country's coast, a
# town on a border, a point at sea)
LOC_ISO = {**{p: 'GR' for p in ('Corfu', 'Lefkimi', 'Kos', 'Samos', 'Kokkari', 'Samothrace', 'Rhodes', 'Symi',
                                'Chalki', 'Chios', 'Lesbos', 'Mytilene', 'Myrina', 'Lefkada', 'Zakynthos',
                                'Cephalonia', 'Lixouri', 'Argostoli', 'Crete', 'Heraklion', 'Chania', 'Ierapetra',
                                'Milos', 'Sifnos', 'Kythnos', 'Kythira', 'Hydra', 'Skiathos', 'Euboea', 'Santorini',
                                'Mount Athos', 'Didymoteicho')},
           'Konispol': 'AL', 'Ohrid': 'MK', 'Melilla': 'ES', 'Gökçeada': 'TR', 'Bozcaada': 'TR',
           'Marmara Island': 'TR', "Princes' Islands": 'TR', 'Ischia': 'IT'}
# islands and regions: "on Chios", "in Molise"
ISLANDS = {'Chios', 'Kos', 'Samos', 'Samothrace', 'Skiathos', 'Sifnos', 'Kythnos', 'Kythira', 'Hydra', 'Zakynthos',
           'Corfu', 'Crete', 'Cephalonia', 'Milos', 'Lesbos'}
REGIONS = {'Calabria', 'Basilicata', 'Molise', 'Irpinia', 'Sannio', 'Salento', 'Romagna', 'Gargano', 'Mugello',
           'Garfagnana', 'Maiella', 'Pollino', 'Gran Sasso', 'Valnerina', 'Val di Noto', "Val d'Ambra",
           'Vallo di Diano', 'Algarve', 'Ribagorça', 'Érmellék', 'Macedonia', 'Dalmatia', 'Bulgaria', 'Serbia',
           'Slovenia', 'Romania', 'Kosovo', 'Krajina', 'Vrancea', 'Hungary'}
THE = {'Gargano', 'Mugello', 'Garfagnana', 'Maiella', 'Pollino', 'Gran Sasso', 'Valnerina', 'Val di Noto',
       "Val d'Ambra", 'Vallo di Diano', 'Algarve', 'Érmellék', 'Krajina'}
# the Icelandic catalogue's "V af Heklu", west of Hekla: compass points and the dative of the place
POINT = {'N': 'north', 'S': 'south', 'A': 'east', 'V': 'west'}
DATIVE = {'Heklu': 'Hekla', 'Árnesi': 'Árnes', 'Selfossi': 'Selfoss'}
TWO_COUNTRIES = {'Lesbos, Chios, Izmir', 'Lesbos, Izmir', 'Dimetoka (Greece) and Edirne'}
SEA = re.compile(r'^off |\b(Atlantic|Gulf|Sea|Aegean)\b')
SMALL = {'de', 'di', 'del', 'della', 'des', 'du', 'la', 'le', 'en', 'in', 'am', 'and', 'of', 'e', 'y'}


def compass(code):
    """'VSV' -> 'west-south-west', 'NA' -> 'north-east'."""
    ws = [POINT[c] for c in code]
    if len(ws) == 3:
        return f'{ws[0]}-{ws[1]}-{ws[2]}'
    return '-'.join(ws)


def title(s):
    """'HERZOGENRATH' -> 'Herzogenrath', 'BAGNERES-DE-BIGORRE' -> 'Bagneres-de-Bigorre'."""
    out = []
    for i, w in enumerate(s.lower().split(' ')):
        parts = w.split('-')
        out.append('-'.join(p if (j or i) and p in SMALL else p[:1].upper() + p[1:] for j, p in enumerate(parts)))
    return ' '.join(out)


def place(ax):
    """(the phrase after 'Earthquake', loc) for an area name, or (None, None) when it names no place."""
    ax = (ax or '').strip()
    if ax in PLACES:
        return PLACES[ax]
    # "82 BALK.REG.": a region code of the catalogue it follows
    if not ax or re.match(r'\d+ balk', ax, re.I):
        return None, None
    m = re.fullmatch(r'([NSAV]{1,3}) af (.+)', ax)
    if m:
        p = DATIVE.get(m[2], m[2])
        return f'{compass(m[1])} of {p}', p
    bracket = ax.startswith('[') and ax.endswith(']')
    name = ax.strip('[]').rstrip('?').strip()
    if name.isupper():
        name = title(name)
    if name in ISLANDS:
        return f'on {name}', name
    if name in REGIONS or re.search(r'\b(Gulf|Sea|Valley|Alps|Peninsula|Mountains)\b', name):
        return f'in {"the " if name in THE else ""}{name}', name
    if re.search(r',| and ', name):
        bits = [b.strip() for b in re.split(r',| and ', name) if b.strip()]
        return 'at ' + ', '.join(bits[:-1]) + ' and ' + bits[-1], bits[0]
    return (f'near {name}' if bracket else f'at {name}'), name


def intensity(v):
    """'9-10' -> ('9–10', 9); '8' -> ('8', 8); '' -> (None, None)."""
    v = str(v or '').strip()
    m = re.fullmatch(r'(\d+)(?:-(\d+))?', v)
    if not m:
        return None, None
    return (f'{m[1]}–{m[2]}' if m[2] else m[1]), int(m[1])


def km(a, b):
    lo1, la1, lo2, la2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(min(1, math.sqrt(h)))


def ours(data):
    """Our events about earthquakes, by year: [(lon, lat, month, day)]."""
    by = collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if e['i'].startswith(PREFIX) or e.get('lo') is None:
                continue
            words = (e['l'] + ' ' + (e.get('d') or '') + ' ' + (e.get('w') or '')).lower()
            if re.search(r'quake|seism|tremor|terremot|erdbeben|séisme|terremoto', words):
                by[e['y']].append((e['lo'], e['la'], e.get('m'), e.get('dd')))
    return by


def have(by, y, m, d, lo, la):
    for h in by.get(y, ()):
        if km((lo, la), (h[0], h[1])) > 300:
            continue
        if not (m and d and h[2] and h[3]):
            return True
        if h[2] == m and abs(h[3] - d) <= 1 or abs((h[2] * 31 + h[3]) - (m * 31 + d)) <= 2:
            return True
    return False


def country_names(data):
    out = {}
    for name, iso, _ in json.load(open(os.path.join(data, 'modern_names.json'), encoding='utf-8')):
        out.setdefault(iso, name)
    return out


def main():
    import openpyxl
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1] if '--data' in sys.argv else 'data'
    rows = list(openpyxl.load_workbook(src, read_only=True)['EPICA'].iter_rows(values_only=True))
    head = rows[0]
    rows = [dict(zip(head, r)) for r in rows[1:] if r and r[0]]
    modern = Modern(data)
    names = country_names(data)
    by = ours(data)
    stats, recs = collections.Counter(), []
    for r in rows:
        io_text, io = intensity(r['Io'])
        mw = r['Mw']
        if not ((io or 0) >= 8 or (mw or 0) >= 6.0):
            continue
        stats['heavily damaging or Mw 6'] += 1
        y, m, d = int(r['Year']), r['Mo'], r['Da']
        lo, la = round(float(r['Lon']), 3), round(float(r['Lat']), 3)
        if have(by, y, m, d, lo, la):
            stats['ours already'] += 1
            continue
        phrase, loc = place(r['Ax'])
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
        if not phrase and mc == 'RO' and 26.3 <= lo <= 27.0 and 45.4 <= la <= 46.0:
            # the deep earthquakes under the bend of the Carpathians, which EPICA leaves unnamed
            phrase, loc = 'in Vrancea', 'Vrancea'
            stats['Vrancea'] += 1
        if not phrase:
            if not cname:
                stats['no place'] += 1
                continue
            phrase, loc = f'in {cname}', cname
            stats['named by the country'] += 1
        elif cname and cname.lower() not in phrase.lower() and not SEA.search(phrase) and \
                (r['Ax'] or '').strip() not in TWO_COUNTRIES:
            # no country after a sea, or after places in two countries ("at Lesbos, Chios and Izmir")
            phrase = f'{phrase}, {cname}'
        when = f'on {d} {MONTH[m - 1]} {y}' if m and d else f'in {MONTH[m - 1]} {y}' if m else f'in {y}'
        bits = []
        if mw:
            bits.append(f'moment magnitude about {mw:.1f}')
        if io_text:
            bits.append(f'intensity {io_text} at the epicentre ({DEGREE.get(io, "")}' +
                        (f' to {DEGREE[io + 1]}' if '–' in io_text and io + 1 in DEGREE else '') + ')')
        text = f'An earthquake {when} {phrase}'
        text += (': ' + ' and '.join(bits)) if bits else ''
        n = r['NMDP'] or 0
        if n > 1 and bits:
            text += f', as EPICA estimates {"them" if len(bits) > 1 else "it"} from its effects at {n:,} places.'
        else:
            text += '.'
        raw = (r['Ax'] or '').strip()
        if raw and raw.strip('[]') not in phrase:
            text += f' EPICA names the epicentral area “{raw}”.'
        s = 4 if (mw or 0) >= 7 else 3 if (mw or 0) >= 6.5 or (io or 0) >= 10 else 2
        e = {'i': PREFIX + re.sub(r'\D', '', str(r['EqID'])), 'l': f'Earthquake {phrase}', 'y': y, 't': 'disaster',
             's': s, 'src': PAGE.format(r['EqID']), 'srcn': SRCN, 'ds': DS, 'd': text, 'lo': lo, 'la': la}
        if m:
            e['m'] = m
            if d:
                e['dd'] = d
        if loc:
            e['loc'] = loc
        if mc:
            e['mc'] = mc
        recs.append(e)
        stats['kept'] += 1
    # two shocks of one day within 50 km ("near Keflavík" twice on 27 February 1899): the stronger one
    mw = {PREFIX + re.sub(r'\D', '', str(r['EqID'])): r['Mw'] or 0 for r in rows}
    drop = set()
    for a in recs:
        for b in recs:
            if a is not b and a.get('dd') and (a['y'], a.get('m'), a['dd']) == (b['y'], b.get('m'), b.get('dd')) \
                    and km((a['lo'], a['la']), (b['lo'], b['la'])) <= 50 \
                    and (mw[b['i']], a['i']) > (mw[a['i']], b['i']):
                drop.add(a['i'])
    recs = [e for e in recs if e['i'] not in drop]
    stats['kept'] -= len(drop)
    stats['a second shock of the same day and place'] += len(drop)
    ids = collections.Counter(e['i'] for e in recs)
    assert not [i for i, c in ids.items() if c > 1], 'duplicate ids'
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    src_line = ('EPICA, the European PreInstrumental earthquake CAtalogue 1000-1899, version 1.1: Rovida A., '
                'Antonucci A. (2021), Istituto Nazionale di Geofisica e Vulcanologia (INGV), '
                'https://doi.org/10.13127/epica.1.1 (CC BY 4.0), as tools/epica_quakes.py reads its spreadsheet')
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'source': src_line, 'events': recs}, ensure_ascii=False, indent=1) + '\n')
    print(f'{os.path.basename(out)}: {len(recs)} records; ' + ', '.join(f'{k}: {v}' for k, v in sorted(stats.items())))
    if '--report' in sys.argv:
        for e in recs[::max(1, len(recs) // 40)]:
            print(e['y'], e['l'], '|', e['d'])


if __name__ == '__main__':
    main()
