"""Roman inscriptions dated to a year, from the Epigraphic Database Heidelberg (EDH), as events at their find spots.

EDH (https://edh.ub.uni-heidelberg.de) has put its whole database out as open data under CC BY-SA 4.0
(https://edh.ub.uni-heidelberg.de/data/download, the table edh_data_text.csv). Of its 82,450 inscriptions, Latin and
some Greek, most are dated to a span of decades; about 3,500 to one year, by the consuls of the year or by an
emperor's titles (his years of tribunician power, his consulships), some to the day, and about 1,100 to one of two
years (an emperor's year of tribunician power ran from 10 December). This script makes each of those an event at the
place where it was found, with the year, and the day where EDH gives one:

  - building works: "Baths restored at Micia", "Watchtower built near Lauriacum" (EDH's tituli operum, with the
    building and the verb found in the Latin text; "Building inscription at …" when they are not);
  - milestones: "Milestone of Domitian near Anticaria";
  - boundary stones, laws, decrees, letters, pacts of hospitality and patronage: "Letter of Titus found at Munigua";
  - military diplomas: "Military diploma for the army of Upper Pannonia found at Brigetio";
  - dedications to gods: "Altar to Jupiter Optimus Maximus at Aquincum";
  - honours: "Inscription in honour of Hadrian at Italica", "Honorific inscription at Corduba";
  - epitaphs dated to a year, lists, and the rest: "Dated epitaph at Salonae".
An emperor is named in a label only when the text names him and he reigned in the inscription's year (a table of the
emperors to Diocletian, with the Gallic emperors: a milestone of 262 in Spain is of Postumus, not Gallienus); when
two who reigned that year are both named, only co-rulers of the whole year are named together, and none otherwise.
Objects not dated by the text itself are left out: owners' and makers' marks (brick stamps), labels on objects and
acclamations; so are inscriptions EDH gives no point for. Several of one kind, place and year (milestones of one
road) are one event, which says how many there are. The description quotes the beginning of the text as EDH edits
it (abbreviations expanded in round brackets, restorations in square ones); the record links the inscription's
page at EDH. EDH's places are its find spots: an "aus" (brought from) place is not used as the place's name, and
"bei" (near) makes the label say "near".
The records are minor ones (s 1), with the type of their kind: founding for a building built or rebuilt, religion
for dedications, politics for laws, boundaries, diplomas and honours, economy for milestones and private legal
documents, culture for the rest (a restoration, an epitaph: not every dated tomb was made in the year of a death).

Usage: python3 -I tools/edh_inscriptions.py <edh_data_text.csv> <out.json> [--data DATA]
"""
import collections
import csv
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from epica_quakes import MONTH, country_names                    # noqa: E402
from open_data import Modern                                     # noqa: E402

SRCN = 'Epigraphic Database Heidelberg'
PAGE = 'https://edh.ub.uni-heidelberg.de/edh/inschrift/{}'
DS = 'CC BY-SA 4.0'
SOURCE = ('Epigraphic Database Heidelberg (EDH), open data under CC BY-SA 4.0, https://edh.ub.uni-heidelberg.de/data/'
          'download (edh_data_text.csv), as tools/edh_inscriptions.py reads it')

# EDH's kinds of inscription (i_gattung) used here, and the kinds left out
KINDS = {'titoppubpriv': 'building', 'miliarium': 'milestone', 'titterm': 'boundary', 'titiurpub': 'law',
         'titiurpriv': 'private', 'diplmil': 'diploma', 'titsac': 'votive', 'tithon': 'honour', 'elogium': 'honour',
         'titsep': 'epitaph', 'indexlaterc': 'list', 'fasti': 'list', 'brief': 'letter', '': 'other',
         'titreiexpl': 'other', 'titadnun': 'other'}
LEFT_OUT = {'titpossfabr', 'nota', 'titadsig', 'titaccl'}
TYPE = {'building': 'culture', 'milestone': 'economy', 'boundary': 'politics', 'law': 'politics', 'private': 'economy',
        'diploma': 'politics', 'votive': 'religion', 'honour': 'politics', 'epitaph': 'culture', 'list': 'culture',
        'letter': 'politics', 'other': 'culture'}

# Emperors to 476: (name, first year, last year, the words of his names as the cleaned text has them: nominative,
# dative or ablative, genitive). Years are those of the reign as Augustus; the Gallic emperors are here as well.
# Names shared by two emperors (Antoninus; Valentinian, Theodosius) tell them apart only by the year.
EMPERORS = [
    ('Augustus', -27, 14, r'\baugust(us|o|i)\b'),
    ('Tiberius', 14, 37, r'\btiberi(us|o|i)? caesar|\btiberi(us|o|i)\b'),
    ('Caligula', 37, 41, r'\b(caius|caio|cai|gaius|gaio|gai) caesar'),
    ('Claudius', 41, 54, r'\btiberi(us|o|i) claudi(us|o|i)\b'),
    ('Nero', 54, 68, r'\bnero(ni|ne|nis)?\b'),
    ('Galba', 68, 69, r'\bgalb(a|ae)\b'),
    ('Otho', 69, 69, r'\botho(ni|ne|nis)?\b'),
    ('Vitellius', 69, 69, r'\bvitelli(us|o|i)\b'),
    ('Vespasian', 69, 79, r'(?<!titus caesar )(?<!tito caesare )(?<!titi caesaris )\bvespasian(us|o|i)\b'),
    ('Titus', 79, 81, r'\btit(us|o|i) caesar|\bimperator(e|i|is)? tit(us|o|i)\b'),
    ('Domitian', 81, 96, r'\bdomitian(us|o|i)\b'),
    ('Nerva', 96, 98, r'\bnerv(a|ae)\b'),
    ('Trajan', 98, 117, r'\btraian(us|o|i)\b'),
    ('Hadrian', 117, 138, r'\bhadrian(us|o|i)\b'),
    ('Antoninus Pius', 138, 161, r'\bantonin(us|o|i)\b'),
    ('Marcus Aurelius', 161, 180, r'\bantonin(us|o|i)\b'),
    ('Lucius Verus', 161, 169, r'\baureli(us|o|i) ver(us|o|i)\b|\bluci(us|o|i) ver(us|o|i)\b'),
    ('Commodus', 177, 192, r'\bcommod(us|o|i)\b'),
    ('Pertinax', 193, 193, r'\bhelvi(us|o|i) pertina'),
    ('Didius Julianus', 193, 193, r'\bdidi(us|o|i)\b'),
    ('Septimius Severus', 193, 211, r'\bseptimi(us|o|i)\b'),
    ('Pescennius Niger', 193, 194, r'\bpescenni'),
    ('Clodius Albinus', 195, 197, r'\bclodi(us|o|i) albin'),
    ('Caracalla', 198, 217, r'\bantonin(us|o|i)\b'),
    ('Geta', 209, 211, r'\bget(a|ae)\b'),
    ('Macrinus', 217, 218, r'\bmacrin(us|o|i)\b'),
    ('Elagabalus', 218, 222, r'\bantonin(us|o|i)\b'),
    ('Severus Alexander', 222, 235, r'\balexand(er|ro|ri)\b'),
    ('Maximinus Thrax', 235, 238, r'\bmaximin(us|o|i)\b'),
    ('Gordian I', 238, 238, r'\bgordian(us|o|i)\b'),
    ('Gordian III', 238, 244, r'\bgordian(us|o|i)\b'),
    ('Pupienus', 238, 238, r'\bpupien(us|o|i)\b'),
    ('Balbinus', 238, 238, r'\bcaeli(us|o|i) balbin'),
    ('Philip the Arab', 244, 249, r'\bphilipp(us|o|i)\b'),
    ('Decius', 249, 251, r'\bdeci(us|o|i)\b'),
    ('Trebonianus Gallus', 251, 253, r'\bgall(us|o|i)\b'),
    ('Volusianus', 251, 253, r'\bvolusian(us|o|i)\b'),
    ('Aemilian', 253, 253, r'\baemilian(us|o|i)\b'),
    ('Valerian', 253, 260, r'\bvalerian(us|o|i)\b'),
    ('Gallienus', 253, 268, r'\bgallien(us|o|i)\b'),
    ('Postumus', 260, 269, r'\bpostum(us|o|i)\b'),
    ('Claudius Gothicus', 268, 270, r'\baureli(us|o|i) claudi(us|o|i)\b'),
    ('Victorinus', 269, 271, r'\bvictorin(us|o|i)\b'),
    ('Quintillus', 270, 270, r'\bquintill(us|o|i)\b'),
    ('Aurelian', 270, 275, r'\baurelian(us|o|i)\b'),
    ('Tetricus', 271, 274, r'\btetric(us|o|i)\b'),
    ('Tacitus', 275, 276, r'\btacit(us|o|i)\b'),
    ('Florian', 276, 276, r'\bflorian(us|o|i)\b'),
    ('Probus', 276, 282, r'\baureli(us|o|i) prob(us|o|i)\b|\bimperator(e|i|is)? (caesar(e|i|is)? )?(marcus |marco |marci )?'
                         r'prob(us|o|i)\b'),
    ('Carus', 282, 283, r'\baureli(us|o|i) car(us|o|i)\b'),
    ('Carinus', 283, 285, r'\b[ck]arin(us|o|i)\b'),
    ('Numerian', 283, 284, r'\bnumerian(us|o|i)\b'),
    ('Diocletian', 284, 305, r'\bdiocletian(us|o|i)\b'),
    ('Maximian', 286, 305, r'\bvaleri(us|o|i) maximian(us|o|i)\b'),
    ('Constantius I', 305, 306, r'\bconstanti(us|o|i)\b'),
    ('Galerius', 305, 311, r'\bgaleri(us|o|i)\b'),
    ('Maxentius', 306, 312, r'\bmaxenti(us|o|i)\b'),
    ('Constantine the Great', 306, 337, r'\bconstantin(us|o|i)\b'),
    ('Licinius', 308, 324, r'\blicini(us|o|i)\b'),
    ('Maximinus Daia', 310, 313, r'\bmaximin(us|o|i)\b'),
    ('Constantine II', 337, 340, r'\bconstantin(us|o|i)\b'),
    ('Constans', 337, 350, r'\bconstan(s|ti|tis)\b'),
    ('Constantius II', 337, 361, r'\bconstanti(us|o|i)\b'),
    ('Magnentius', 350, 353, r'\bmagnenti(us|o|i)\b'),
    ('Julian', 360, 363, r'\biulian(us|o|i)\b'),
    ('Jovian', 363, 364, r'\biovian(us|o|i)\b'),
    ('Valentinian I', 364, 375, r'\bvalentinian(us|o|i)\b'),
    ('Valens', 364, 378, r'\bvalen(s|ti|tis)\b'),
    ('Gratian', 367, 383, r'\bgratian(us|o|i)\b'),
    ('Valentinian II', 375, 392, r'\bvalentinian(us|o|i)\b'),
    ('Theodosius I', 379, 395, r'\btheodosi(us|o|i)\b'),
    ('Magnus Maximus', 383, 388, r'\bmagn(us|o|i) maxim(us|o|i)\b'),
    ('Arcadius', 383, 408, r'\barcadi(us|o|i)\b'),
    ('Honorius', 393, 423, r'\bhonori(us|o|i)\b'),
    ('Theodosius II', 402, 450, r'\btheodosi(us|o|i)\b'),
    ('Valentinian III', 425, 455, r'\bvalentinian(us|o|i)\b'),
]
EMPERORS = [(n, a, b, re.compile(r)) for n, a, b, r in EMPERORS]
# emperors who ruled together through the whole of these years: a text of such a year may name them together
CO_RULE = [('Marcus Aurelius', 'Lucius Verus', 162, 168), ('Marcus Aurelius', 'Commodus', 178, 179),
           ('Septimius Severus', 'Caracalla', 198, 210), ('Septimius Severus', 'Geta', 210, 210),
           ('Caracalla', 'Geta', 210, 210), ('Trebonianus Gallus', 'Volusianus', 252, 252),
           ('Valerian', 'Gallienus', 254, 259), ('Diocletian', 'Maximian', 286, 304), ('Carinus', 'Numerian', 284, 284),
           ('Constantine the Great', 'Licinius', 313, 323), ('Galerius', 'Licinius', 309, 310),
           ('Constantine the Great', 'Galerius', 309, 310), ('Constantius II', 'Constans', 338, 349),
           ('Constantine II', 'Constans', 338, 339), ('Constantine II', 'Constantius II', 338, 339),
           ('Valentinian I', 'Valens', 364, 374), ('Valentinian I', 'Gratian', 368, 374), ('Valens', 'Gratian', 368, 377),
           ('Valens', 'Valentinian II', 376, 377), ('Gratian', 'Valentinian II', 376, 382),
           ('Theodosius I', 'Gratian', 379, 382), ('Theodosius I', 'Valentinian II', 379, 391),
           ('Theodosius I', 'Arcadius', 384, 394), ('Arcadius', 'Valentinian II', 384, 391),
           ('Arcadius', 'Honorius', 394, 407), ('Theodosius I', 'Honorius', 394, 394),
           ('Honorius', 'Theodosius II', 403, 422), ('Arcadius', 'Theodosius II', 403, 407),
           ('Theodosius II', 'Valentinian III', 426, 449)]
REIGN = {n: (a, b) for n, a, b, _ in EMPERORS}

DEITIES = [
    (r'\bdolichen', 'Jupiter Dolichenus'), (r'\bheliopolitan', 'Jupiter Heliopolitanus'),
    (r'\biovi optimo maximo\b', 'Jupiter Optimus Maximus'), (r'\biovi\b', 'Jupiter'),
    (r'\biunoni reginae\b', 'Juno Regina'), (r'\biunoni\b', 'Juno'), (r'\bminervae\b', 'Minerva'),
    (r'\bmarti\b', 'Mars'), (r'\bmercurio\b', 'Mercury'), (r'\bapollini\b', 'Apollo'), (r'\bdianae\b', 'Diana'),
    (r'\bherculi\b', 'Hercules'), (r'\bsilvano\b', 'Silvanus'), (r'\bfortunae\b', 'Fortuna'),
    (r'\bvictoriae\b', 'Victoria'), (r'\bgenio loci\b', 'the Genius of the place'),
    (r'\bgenio\b(?! loci)', 'a Genius (guardian spirit)'), (r'\bmatribus\b|\bmatronis\b', 'the Mother Goddesses'),
    (r'\bnymphis\b', 'the Nymphs'), (r'\baesculapio\b', 'Aesculapius'), (r'\bhygiae\b', 'Hygieia'),
    (r'\blibero patri\b|\bliberi patri\b', 'Liber Pater'), (r'\bneptuno\b', 'Neptune'),
    (r'\bvolcano\b|\bvulcano\b', 'Vulcan'), (r'\bveneri\b', 'Venus'), (r'\bcereri\b', 'Ceres'),
    (r'\bisidi\b', 'Isis'), (r'\bsarapi\b|\bserapi\b', 'Serapis'), (r'\bmithr(ae|a)\b', 'Mithras'),
    (r'\bsoli invicto\b', 'Sol Invictus'), (r'\bdeo invicto\b', 'the Unconquered God (Mithras or Sol)'),
    (r'\baufani', 'the Aufanian Mothers'), (r'\beponae\b', 'Epona'), (r'\bnemesi\b', 'Nemesis'),
    (r'\bdi(i)?s deabusque\b', 'all the gods and goddesses'),
    (r'\bnumini(bus)? august', 'the divine power of the emperor'), (r'\bdanuvio\b', 'the Danube'),
    (r'\brheno\b', 'the Rhine'), (r'\bterrae matri\b', 'Mother Earth'), (r'\bcampestribus\b', 'the Campestres'),
    (r'\bbellonae\b', 'Bellona'), (r'\bsaturno\b', 'Saturn'), (r'\bcaelesti\b', 'Caelestis'),
    (r'\bmagnae matri\b|\bmatri deum\b', 'the Great Mother (Cybele)'), (r'\bdeae syriae\b', 'the Syrian Goddess'),
    (r'\blaribus\b', 'the Lares'), (r'\bconcordiae\b', 'Concordia'), (r'\bsaluti\b', 'Salus'),
]
DEITIES = [(re.compile(r), n) for r, n in DEITIES]

# the buildings of building inscriptions (accusative and the like: the thing made, not a title such as curator viae)
BUILT = [
    (r'\bbalne(um|a|as)\b|\bbaline(um|a|as)\b|\bthermas\b', 'baths'), (r'\bamphitheatr(um|i)\b', 'amphitheatre'),
    (r'\btheatr(um)\b', 'theatre'), (r'\btempl(um)\b|\baedem\b', 'temple'), (r'\bporticu(s|m)\b', 'portico'),
    (r'\bbasilic(am)\b', 'basilica'), (r'\barcum\b|\bianum\b', 'arch'), (r'\bmur(um|os)\b|\bmoenia\b', 'walls'),
    (r'\bportam\b', 'gate'), (r'\bportas\b', 'gates'), (r'\bturrem\b', 'tower'), (r'\bturres\b', 'towers'), (r'\bburg(um)\b', 'watchtower'),
    (r'\bcastell(um)\b|\bcastra\b|\bpraesidi(um)\b', 'fort'), (r'\bpraetorium\b', 'praetorium'),
    (r'\bprincipi(a|is)\b', 'headquarters building'), (r'\bhorre(um|a)\b', 'granary'),
    (r'\baquae ?duct\w*|\bduct(um|us) aquae\b|\baqu(am|as) (\w+ )?(perduxit|adduxit|induxit|perducendam)', 'aqueduct'),
    (r'\bnymphae(um)\b|\bfont(em|es)\b|\blac(um|us)\b', 'fountain'), (r'\bpont(em|es)\b', 'bridge'),
    (r'\bmontibus excisis\b', 'road cut through the mountains'), (r'\bvi(am|as)\b', 'road'),
    (r'\bmacell(um)\b', 'market'), (r'\bcuri(am)\b', 'council house'), (r'\bschol(am)\b', 'clubhouse (schola)'),
    (r'\bcapitoli(um)\b', 'Capitolium'), (r'\bspelae(um)\b|\bmithrae(um)\b', 'Mithraeum'),
    (r'\becclesi(am|a)\b', 'church'), (r'\bsign(um|a)\b|\bstatu(am|as)\b|\bsimulacr(um|a)\b', 'statue'),
    (r'\bar(am|as)\b', 'altar'), (r'\btribunal\b', 'tribunal'), (r'\bfoss(am|as)\b|\bcanal(em|es)\b', 'canal'),
    (r'\bhorologi(um)\b', 'sundial'), (r'\bexedr(am|as)\b', 'exedra'),
]
BUILT = [(re.compile(r), n) for r, n in BUILT]
RESTORED = re.compile(r'\b(restitu|refec|renov|reparav|reformav|instaurav|vetustate|redintegr)\w*')
MADE = re.compile(r'\b(fecit|fecerunt|faciend\w*|aedificav\w*|exstru\w*|extru\w*|constitu\w*|fundamentis|'
                  r'perfec\w*|constru\w*|posuit|posuerunt|munivit|instruxit|fieri iussit)\b')
DEDICATED = re.compile(r'\bdedica\w*')
HONOURS_EMPEROR = re.compile(r'(pro salute )?(imperatori|imperatoribus|divo|domino nostro|dominis nostris|'
                             r'(tiberio )?caesari)\b')

LAW = [(r'\bsenatus consult', 'Decree of the Senate'), (r'\bhospiti(um|o)\b', 'Pact of hospitality'),
       (r'\bpatron(um|o) (\w+ )?coopta|\btabula patronatus\b', 'Pact of patronage'),
       (r'\bsalutem dic(it|unt)\b', 'Letter'), (r'\bedict(um|o)\b|\bedicit\b', 'Edict'),
       (r'\bdecret(um|o|a)\b|\bdecreverunt\b|\bplacuit\b', 'Decree'),
       (r'\bsententi(am|a)\b|\biudicav\w*', 'Judgement')]
LAW = [(re.compile(r), n) for r, n in LAW]
A_LAW = {'Decree of the Senate': 'A decree of the Senate', 'Pact of hospitality': 'A pact of hospitality',
         'Pact of patronage': 'A pact of patronage', 'Letter': 'A letter', 'Edict': 'An edict', 'Decree': 'A decree',
         'Judgement': 'A judgement', 'Public document': 'A public document',
         'Private legal document': 'A private legal document'}

PROVINCES = {'pannonia superiore': 'Upper Pannonia', 'pannonia inferiore': 'Lower Pannonia', 'pannonia': 'Pannonia',
             'moesia superiore': 'Upper Moesia', 'moesia inferiore': 'Lower Moesia', 'moesia': 'Moesia',
             'germania superiore': 'Upper Germany', 'germania inferiore': 'Lower Germany',
             'dacia superiore': 'Upper Dacia', 'dacia inferiore': 'Lower Dacia', 'dacia porolissensi':
             'Dacia Porolissensis', 'dacia': 'Dacia', 'raetia': 'Raetia', 'norico': 'Noricum', 'britannia': 'Britain',
             'syria palaestina': 'Syria Palaestina', 'syria': 'Syria', 'iudaea': 'Judaea', 'thracia': 'Thrace',
             'mauretania caesariensi': 'Mauretania Caesariensis', 'mauretania tingitana': 'Mauretania Tingitana',
             'cappadocia': 'Cappadocia', 'aegypto': 'Egypt', 'arabia': 'Arabia', 'dalmatia': 'Dalmatia',
             'lycia et pamphylia': 'Lycia and Pamphylia', 'sardinia': 'Sardinia', 'africa': 'Africa',
             'galatia': 'Galatia', 'cilicia': 'Cilicia', 'macedonia': 'Macedonia', 'germania': 'Germany',
             'mauretania': 'Mauretania', 'dacia apulensi': 'Dacia Apulensis', 'dacia malvensi': 'Dacia Malvensis'}
FLEETS = [(r'\bclasse praetoria misenensi\b|\bclasse misenensi\b', 'the fleet at Misenum'),
          (r'\bclasse praetoria ravennate\b|\bclasse ravennate\b', 'the fleet at Ravenna'),
          (r'\bcohortibus praetoriis\b|\bpraetorio\b \w+ cohortibus', 'the Praetorian Guard'),
          (r'\bequitibus qui inter singulares\b', 'the emperor\'s horse guard')]
FLEETS = [(re.compile(r), n) for r, n in FLEETS]

ENGLISH = {'Roma': 'Rome', 'Athenae': 'Athens', 'Carthago': 'Carthage', 'Antiochia': 'Antioch',
           'Hierosolyma': 'Jerusalem', 'Constantinopolis': 'Constantinople', 'Corinthus': 'Corinth',
           'Neapolis (Campania)': 'Naples'}
# what EDH writes behind a name: an island, a valley, "used again there"
GERMAN = {'Insel': 'island', 'insula': 'island', 'Umgebung': '', 'Fluss': 'river', 'Tal': 'valley',
          'sekundär verwendet': ''}
NEAR = re.compile(r',\s*(bei|inter|zwischen|(süd|nord)?(öst|west)lich( von)?|(süd|nord)lich( von)?)\s*\??$')
BETWEEN = re.compile(r',\s*(inter|zwischen)\s*\??$')

# Points of the database that are wrong (inscriptions of Thebes and Pella in Syria, of Ptolemais in the Aegean, a town
# of Jaén in Galicia) or rounded into the sea: number of the inscription: longitude, latitude (Wikidata, CC0), and 1
# where the stone was found near the town whose point this is.
POINTS = {
    1007: (-6.821, 34.007),        # Sala: Chellah by Rabat
    1149: (-1.703, 38.512, 1),     # on the road from Cartagena to Chinchilla (the stone is at Albacete): Hellín
    2412: (34.706, 40.12),         # Çomar, today Yeşilyurt, by Alaca
    2432: (-3.468, 37.792),        # Albanchez de Mágina, once Albánchez de Úbeda
    2974: (-5.775, 36.09),         # Baelo Claudia
    4466: (13.848, 41.154),        # Sinuessa
    12033: (-3.193, 43.331, 1),    # Las Muñecas by Castro Urdiales: Otañes, where the stone stands
    18137: (20.951, 32.709),       # Ptolemais (Tolmeita)
    18544: (32.57, 36.11),         # Charadrus
    25362: (9.182, 36.726, 1),     # Vaga (Béja)
    31207: (5.523, 34.637),        # Gemellae
    31513: (5.706, 35.225, 1),     # Calceus Herculis (El Kantara)
    31516: (5.706, 35.225),
    37039: (28.489, 38.575),       # Maionia (Gökçeören)
    39648: (6.639, 36.627),        # Celtianis: El-Meraba by Beni Oulbane
    39649: (6.639, 36.627),
    39653: (6.639, 36.627),
    41268: (-3.315, 38.184),       # Navas de San Juan
    41688: (6.639, 36.627),
    41693: (6.639, 36.627),
    43927: (28.064, 37.313),       # Stratonicea
    44140: (30.837, 30.435),       # Terenouthis (Kom Abu Billo)
    44141: (30.837, 30.435),
    50026: (34.122, 44.428),       # Charax
    51482: (35.922, 36.124),       # Seleucia Pieria
    51511: (21.967, 32.9, 1),      # Apollonia (Marsa Susa)
    52560: (27.256, 37.385),       # Didyma
    55594: (-5.9, 34.999),         # Oppidum Novum (Ksar el-Kebir)
    55630: (35.733, 31.267, 1),    # Rabba
    55972: (35.617, 32.45),        # Pella
    55973: (35.617, 32.45),
    58325: (23.318, 38.321),       # Thebes
    58337: (22.133, 37.4),         # Megalopolis
    64195: (22.133, 37.4),
}
APAMEA = 47967, 52981, 53009, 53019, 53020, 53021, 53022, 53023, 53024, 53025
POINTS.update((n, (36.4, 35.417)) for n in APAMEA)      # they stand at the Euphrates
# ... and countries: Naissus in Bulgaria, Maionia in Greece, Mérida in Portugal, Jericho and Beirut in Syria
LANDS = {31629: 'JO', 35937: 'RS', 37039: 'TR', 46546: 'ES', 48622: 'PS', 51851: 'LB'}
# "Izra?": the point and the place where the stone is kept are Azraq; Apamea is not Hama, but lies in its province
FOUND = {31629: 'Qasr el-Azraq'}
FOUND.update((n, "Qal'at al-Madiq") for n in APAMEA)


def cleaned(t):
    """EDH's edited text as plain words for the rules: alternatives (after '#') and corrections (<a=N>: a) as
    read, brackets and editorial marks gone, lower case."""
    t = re.sub(r'#\S*', '', t)
    t = re.sub(r'<([^<>=]*)=[^<>]*>', r'\1', t)
    t = re.sub(r'\{[^{}]*\}', '', t)
    t = re.sub(r'\[-+\]|-{2,}|[&$=+*]', ' ', t)          # lost text, editorial marks
    t = re.sub(r'\s/+\s', ' ', t)                        # a line ends between words ...
    t = re.sub(r'/+', '', t)                             # ... or in a word: Iuno/ni
    t = re.sub(r'\((\?|!)\)', '', t)                     # (!), (?)
    t = re.sub(r'[()\[\]<>!?]', '', t)                   # I(ovi), [Iuno]n(i): the letters stay in their word
    return re.sub(r'\s+', ' ', t).strip().lower()


def shown(t, n=120):
    """The beginning of the text as EDH edits it, for the description: alternatives and corrections as read, the
    markers of lost lines and of the end gone, cut after a word."""
    t = re.sub(r'#\S*', '', t)
    t = re.sub(r'<([^<>=]*)=[^<>]*>', r'\1', t)
    t = re.sub(r'\$\]\s*|\s*&\s*$|\[-{6}\]\s*/?\s*', '', t)
    t = re.sub(r'\s+', ' ', t).strip(' /')
    if len(t) <= n:
        return t
    cut = t[:n]
    sp = cut.rfind(' ')
    return (cut[:sp] if sp > n * 0.6 else cut).rstrip(' /,;:') + ' …'


def emperors(text, y):
    """The emperors who reigned in year y whose names the cleaned text has; [] when none, or when two are named who
    did not rule the whole year together."""
    hit = [n for n, a, b, rx in EMPERORS if a <= y <= b and rx.search(text)]
    if len(hit) <= 1:
        return hit
    pairs = {(p, q) for p, q, a, b in CO_RULE if a <= y <= b}
    pairs |= {(q, p) for p, q in pairs}
    # Antoninus is in the names of several emperors: in a year of two who bear it, the text cannot tell them apart
    if all((p, q) in pairs for i, p in enumerate(hit) for q in hit[i + 1:]):
        return hit
    return []


def works(text, strict=False):
    """(the building or buildings, the verb) a building inscription records, or None. strict (for an inscription
    EDH files under another kind): a building that is not a statue, an altar or a road, and a verb."""
    things = sorted(((m.start(), -len(n), n) for rx, n in BUILT for m in [rx.search(text)] if m))
    seen = []
    for _, _, n in things:
        if n not in seen:
            seen.append(n)
    if not seen:
        return None
    if seen[0] == 'road cut through the mountains':
        return seen[0], ''
    # the verb that comes first: a text recut later (the Colosseum's, restored under Theodosius II) keeps its own
    verbs = sorted((m.start(), v) for rx, v in ((RESTORED, 'restored'), (MADE, 'built'), (DEDICATED, 'dedicated'))
                   for m in [rx.search(text)] if m)
    verb = verbs[0][1] if verbs else None
    if verb == 'restored' and re.search(r'\bfundamentis\b|\ba solo\b', text):
        verb = 'rebuilt'
    if not verb or (strict and (seen[0] in ('statue', 'altar', 'road') or verb == 'dedicated')):
        return None
    if verb == 'built' and seen[0] in ('statue', 'altar'):
        verb = 'set up'
    return joined(seen[:2]), verb


def joined(names):
    return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]


def plain(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if not unicodedata.combining(c))


def tidy(s):
    """(the name without EDH's German words behind it, 'near' it?, uncertain?, 'brought from' it?, territory)."""
    s, territory = s.strip().lstrip('`').replace('Ã¶', 'ö'), None
    m = re.fullmatch(r'(.*?),\s*bei\s*\((Civitas [^()]*)\)', s)
    if m:                                        # "Alta Ripa, bei (Civitas Nemetum)"
        s, territory = m.group(1) + ', bei', m.group(2)
    s = re.sub(r'^(.*?),\s*bei\s*(\([^()]*\))(\??)$', r'\1 \2, bei\3', s)      # "Gerze, bei (Kôm el Kharâba)?"
    unsure = '?' in s
    moved = bool(re.search(r',\s*aus\s*\??$', s))
    s = re.sub(r',\s*aus\s*\??$', '', s)
    near = bool(NEAR.search(s))
    s = re.sub(r'\s*\?\s*', ' ', NEAR.sub('', s)).strip()
    for de, en in GERMAN.items():
        s = re.sub(r',\s*' + de + r'$', (' (' + en + ')') if en else '', s)
    return s, near, unsure, moved, territory


def today(modern):
    """The modern name; "Roma, Ostia" is the city and then the place in it: Ostia, Roma."""
    m, near, _, moved, _ = tidy(modern)
    if ',' in m:
        m = ', '.join(reversed([p.strip() for p in m.split(',')]))
    return m, near or moved


def pair(s):
    """Two names of EDH's "A - B, inter" (a stone found on the road between them), or None."""
    parts = s.split(' - ')
    if len(parts) != 2 or not BETWEEN.search(s):
        return None
    return parts


def place(antik, modern):
    """(name of the place, the words 'at NAME' for the label, the find spot in words for the description)."""
    antik, modern = (antik or '').strip(), (modern or '').strip()
    road, now = pair(antik), pair(modern)
    if road:
        road = [ENGLISH.get(a, a) for a in (tidy(a)[0] for a in road)]
        if road[0] == road[1]:                   # "Aquincum, bei - Aquincum, inter": near Aquincum
            antik, road = antik.split(' - ')[0], None
    if now:
        now = [today(m)[0] for m in now]
    antik, modern = antik.split(' - ')[0].strip(), modern.split(' - ')[0].strip()
    m, m_near = today(modern) if modern else ('', False)
    if road or (now and not antik) or (now and tidy(antik)[3]):
        a, b = road or now
        at = where = f'between {a} and {b}'
        if road and now:
            where += f" (between today's {now[0]} and {now[1]})"
        elif road and m:
            where += f', {"near" if m_near else "at"} {m}'
        elif antik:
            where += f', brought there from {tidy(antik)[0]}'
        return m or a, at, where
    territory = None
    if re.fullmatch(r'\(.*\)', antik):
        territory, antik = antik[1:-1], ''
    a, a_near, a_unsure, moved, inside = tidy(antik) if antik else ('', False, False, False, None)
    territory = territory or inside
    a0, a = a, ENGLISH.get(a, a)
    use_a = a and not moved and not a_unsure
    name = a if use_a else (m or a)
    near = (a_near if use_a else m_near) if name else False
    if not name:
        return None, None, None
    words = name
    if use_a and now:
        words += f" (between today's {now[0]} and {now[1]})"
    elif use_a and m and plain(m.split(',')[0][:4]) not in (plain(a[:4]), plain(a0[:4])):
        words += f" (near today's {m})" if m_near and not near else f' (today {m})'
    if name == a and not use_a:
        words += ' (the place is uncertain)' if a_unsure else ' (where it was brought from)'
    elif moved and a:
        words += f', {"perhaps " if a_unsure else ""}brought there from {a}'
    elif a_unsure and a:
        words += f', perhaps {"near " if a_near else ""}ancient {a}'
    if territory:
        words += f', in the territory of the {territory}'
    how = 'near ' if near else 'at '
    if name.endswith(' (island)'):               # "Samothracia, insula"
        name = name[:-9]
        words, how = words.replace(' (island)', ''), 'on the island of '
    return name, how + name, how + words


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1] if '--data' in sys.argv else 'data'
    modern = Modern(data)
    names = country_names(data)
    csv.field_size_limit(10 ** 8)
    stats = collections.Counter()
    groups = collections.OrderedDict()
    with open(src, encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            a, e = r['dat_jahr_a'].strip(), r['dat_jahr_e'].strip()
            if not a:
                continue
            y = int(a)
            y2 = int(e) if e else None
            if y2 is not None and y2 - y != 1:
                continue
            stats['dated to a year' if y2 is None else 'dated to one of two years'] += 1
            g = r['i_gattung'].strip().rstrip('?')
            if g in LEFT_OUT:
                stats['left out: an owner\'s or maker\'s mark, label or acclamation'] += 1
                continue
            kind = KINDS.get(g)
            if kind is None:
                stats[f'left out: kind {g}'] += 1
                continue
            if y > 700:
                stats['left out: dated after 700 (a modern copy)'] += 1
                continue
            try:
                la, lo = (float(x) for x in r['koordinaten1'].split(','))
            except ValueError:
                stats['left out: no point'] += 1
                continue
            hd = int(r['hd_nr'][2:])
            name, at, where = place(r['fo_antik'], FOUND.get(hd, r['fo_modern']))
            if not name:
                stats['left out: no place name'] += 1
                continue
            text = cleaned(r['atext'])
            lo, la = POINTS.get(hd, (lo, la))[:2]
            emp = emperors(text, y) if y <= 476 else []
            noun = (r['denkmaltyp'] or '').rstrip('?')
            label = what = None
            built = False
            if kind == 'milestone':
                label = (f'Milestone of {joined(emp)} ' if emp else 'Milestone ') + at
                what = 'A milestone'
            elif kind == 'building' or (kind in ('other', 'votive', 'honour') and works(text, strict=True)):
                found = works(text, strict=kind != 'building')
                if found:
                    thing, verb = found
                    built = verb in ('built', 'rebuilt')
                    label = f'{thing[0].upper() + thing[1:]} {verb + " " if verb else ""}{at}'
                    if emp:
                        label += f' under {joined(emp)}'
                    what = f'A building inscription that records the {thing}' + (f' {verb}' if verb else '')
                else:
                    label = (f'Building inscription of {joined(emp)} ' if emp else 'Building inscription ') + at
                    what = 'A building inscription'
                if kind != 'votive':          # (a temple of a god stays a dedication: religion)
                    kind = 'building'
            elif kind == 'boundary':
                if re.search(r'\bripa|\bripam\b|\balvei', text) and name == 'Rome':
                    label = 'Boundary stone of the banks of the Tiber at Rome'
                elif re.search(r'\bpomeri', text):
                    label = f'Boundary stone of the pomerium {at}'
                else:
                    label = (f'Boundary stone of {joined(emp)} ' if emp else 'Boundary stone ') + at
                what = 'A boundary stone'
            elif kind in ('law', 'private', 'letter'):
                found = [n for rx, n in LAW if rx.search(text)]
                k = found[0] if found else ('Letter' if kind == 'letter' else 'Private legal document'
                                            if kind == 'private' else 'Public document')
                if k == 'Letter' and emp:
                    label = f'Letter of {joined(emp)} found {at}'
                    what = f'A letter of {joined(emp)}'
                else:
                    label = f'{k} {at}'
                    what = A_LAW[k]
            elif kind == 'diploma':
                army = next((n for rx, n in FLEETS if rx.search(text)), None)
                if not army:
                    m = re.search(r'\bsunt in ((\w+)( (superiore|inferiore|caesariensi|tingitana|porolissensi|'
                                  r'palaestina|et pamphylia|apulensi|malvensi))?)\b', text)
                    if m and m.group(1) in PROVINCES:
                        army = 'the army of ' + PROVINCES[m.group(1)]
                    elif m and m.group(2) in PROVINCES:
                        army = 'the army of ' + PROVINCES[m.group(2)]
                label = f'Military diploma for {army} found {at}' if army else f'Military diploma found {at}'
                what = ('A military diploma: the bronze copy of an imperial grant of rights (Roman citizenship, '
                        'lawful marriage) to soldiers discharged' + (f' from {army}' if army else ''))
            elif kind == 'votive':
                gods = sorted(((m.start(), -len(n), n) for rx, n in DEITIES for m in [rx.search(text)] if m))
                seen = []
                for _, _, n in gods:
                    if n not in seen and not any(n in s or s in n for s in seen):
                        seen.append(n)
                if 'Jupiter Optimus Maximus' in seen and ('Jupiter Dolichenus' in seen
                                                          or 'Jupiter Heliopolitanus' in seen):
                    seen.remove('Jupiter Optimus Maximus')
                obj = 'Altar' if noun == 'Altar' else 'Dedication'
                if seen:
                    label = f'{obj} to {joined(seen[:2])} {at}'
                    what = f'{"An altar" if obj == "Altar" else "A dedication"} to {joined(seen[:3])}'
                else:
                    label = f'Votive {"altar" if obj == "Altar" else "inscription"} {at}'
                    what = 'A votive inscription'
            elif kind == 'honour':
                # in honour of an emperor: the text opens with him (in the dative), not with a son or a wife of his
                if emp and HONOURS_EMPEROR.match(text):
                    obj = 'Statue base' if noun in ('Statuenbasis', 'Basis') else 'Inscription'
                    label = f'{obj} in honour of {joined(emp)} {at}'
                    what = f'{"A statue base" if obj == "Statue base" else "An inscription"} in honour of {joined(emp)}'
                else:
                    label = f'Honorific inscription {at}'
                    what = 'An honorific inscription'
            elif kind == 'epitaph':
                label = f'Dated epitaph {at}'
                what = 'An epitaph'
            elif kind == 'list':
                label = f'Dated list or record {at}'
                what = 'An inscribed list or record'
            else:
                gods = [n for rx, n in DEITIES if rx.search(text)]
                if gods and re.search(r'\bvotum\b|\bex voto\b|\bvoto\b|\bposuit\b|\bsacrum\b', text):
                    label = f'Dedication to {gods[0]} {at}'
                    what = f'A dedication to {gods[0]}'
                    kind = 'votive'
                elif emp:
                    label = f'Inscription naming {joined(emp)} {at}'
                    what = f'An inscription naming {joined(emp)}'
                else:
                    label = f'Dated inscription {at}'
                    what = 'An inscription'
            if y2 is not None:
                when = f'{y} or {y2}' if y > 0 else f'{-y} or {-y2} BC'
            else:
                m, dd = r['dat_monat'].strip(), r['dat_tag'].strip()
                when = (f'{int(dd)} ' if dd.isdigit() and m.isdigit() else '') + \
                       (f'{MONTH[int(m) - 1]} ' if m.isdigit() and 1 <= int(m) <= 12 else '') + \
                       (str(y) if y > 0 else f'{-y} BC')
            iso = r['land'].strip().upper()
            iso = LANDS.get(hd) or {'RKS': 'XK'}.get(iso, iso)
            if not re.fullmatch(r'[A-Z]{2}', iso) or iso not in names:
                iso = modern.near(lo, la)
            country = names.get(iso)
            ems = ''.join(f'; {n} reigned {a}–{b}' if a > 0 else f'; {n} reigned {-a} BC–AD {b}'
                          for n in emp for a, b in [REIGN[n]])
            body = (f'{what}, dated {when}, found {where}' + (f', {country}' if country else '') +
                    (f' ({ems[2:]})' if ems else '') + f'. EDH {r["hd_nr"]}: “{shown(r["atext"])}”')
            rec = {'i': 'tp1h' + str(int(r['hd_nr'][2:])), 'l': label, 'y': y, 't': 'founding' if built else TYPE[kind],
                   's': 1,
                   'src': PAGE.format(r['hd_nr']), 'srcn': SRCN, 'ds': DS, 'd': body,
                   'lo': round(lo, 4), 'la': round(la, 4), 'loc': name}
            if y2 is not None:
                rec['ya'] = 1
            else:
                m, dd = r['dat_monat'].strip(), r['dat_tag'].strip()
                if m.isdigit() and 1 <= int(m) <= 12:
                    rec['m'] = int(m)
                    if dd.isdigit():
                        rec['dd'] = int(dd)
            if iso:
                rec['mc'] = iso
            if len(POINTS.get(hd, ())) == 3:
                rec['ap'] = 1
            key = (label, y, rec.get('ya'), round(lo, 2), round(la, 2))
            groups.setdefault(key, []).append(rec)
            stats[f'kept: {kind}'] += 1
    recs = []
    for key, rs in groups.items():
        rec = rs[0]
        if len(rs) > 1:
            rec['d'] = rec['d'].replace('. EDH ', f'; one of {len(rs)} such inscriptions of the year there. EDH ', 1)
            stats['merged with another of the same kind, place and year'] += len(rs) - 1
        recs.append(rec)
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    with open(out, 'w', encoding='utf-8') as f:
        f.write(json.dumps({'source': SOURCE, 'events': recs}, ensure_ascii=False, indent=1) + '\n')
    for k, v in sorted(stats.items()):
        print(f'{k}: {v}')
    print(f'{len(recs)} records written to {out}')


if __name__ == '__main__':
    main()
