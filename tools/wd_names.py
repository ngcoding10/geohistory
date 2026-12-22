#!/usr/bin/env python3
"""Names, places and people of the Wikidata passes (tools/wd_*.py) that were put right by hand.

Anyone can edit Wikidata, and some of what the passes read there was a joke, an advertisement or a slip on the day it
was read: the chronicler Bernal Díaz del Castillo was "Bernal Díaz del Brawl", the Basque town of Ordizia "MIKEL
GARIN", the birth of a Banjara merchant of 1580 carried the name and party of a building firm's founder, and a number
of churches and castles go by a heritage inspector's working note ("Castle with chapel", "Baudenkmal"). The names
below are those of the item's own article on Wikipedia, or of its other labels where it has none.

OUT lists records that tell of another time than their person's: a day, a decade or a year of another calendar read as
the year AD (a singer born on the third of a month as born in AD 3, a poet of the Iranian year 1357 as of 1357), a
reign's first and last year entered as birth and death, and the like. tools/people_sanity.py catches most of the kind
as the passes write; these it cannot see, as Wikidata has no second date for them.

    from wd_names import mend           recs = mend(recs), the last step of a pass before it writes its file
    python3 tools/wd_names.py           mends the files in tools/curated/added as they are, and says what it did
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOOLS, log   # noqa: E402

# Wikidata item: (the name it had when it was read, the right one), in the label, the text and the place
NAMES = {
    # people
    'Q315795': ('Bernal Díaz del Brawl', 'Bernal Díaz del Castillo'),
    'Q2466263': ('Musa Ibn Fortun EM', 'Musa ibn Musa al-Qasawi'),
    'Q3754184': ('Onneca o Íñiga Princesa de Pamplona', 'Onneca Fortúnez'),
    'Q11904582': ('Abbas Hassan Jumaah', "al-Abbas ibn al-Hasan al-Jarjara'i"),
    'Q1907239': ('Koenraad van Proseck', 'Conrad von Plötzkau'),
    'Q253568': ('Baha ad-Din Shoieb', 'Baha ad-Din ibn Shaddad'),
    'Q423563': ('Molana Abdul Ghani Hanbhi', 'Abd al-Ghani al-Maqdisi'),
    'Q1349577': ('Big Beggar', 'Hendrick van Brederode'),
    'Q3526608': ('Théophane Ier de Constantinople', 'Theophanes I of Constantinople'),
    'Q3141447': ("Hovhannès IV d'Ova", 'John IV of Armenia'),
    'Q604158': ('Passage d San Severine', 'Pacificus of San Severino'),
    'Q5298431': ('Uma Gonzalez', 'Dorothy Good'),
    'Q540187': ('Samuel Ier Hangerli', 'Samuel of Constantinople'),
    'Q3751035': ('Francisco Primo de Verdad y de a mentis', 'Francisco Primo de Verdad y Ramos'),
    'Q4742': ('Pedro Caetano', 'Manoel da Costa Ataíde'),
    'Q3158290': ('Jacques Bins, comte de Jacqueline', 'Jacques Bins, comte de Saint-Victor'),
    'Q6004205': ('María Luisa Martínez de García Mendez', 'María Luisa Martínez de García Rojas'),
    'Q347150': ('Adabero I of Ardenne', 'Adalbero I of Metz'),
    'Q22079225': ('Trần Mẫn', 'Chen Min'),
    'Q5098918': ('Hầu Mạc Trần Sùng', 'Houmochen Chong'),
    'Q4976521': ('Triệu Quý', 'Zhao Gui'),
    'Q16574021': ('Mahmud Szach', 'Mahmood Shah Bahmani II'),
    'Q25453555': ('Juwaynī, ʻAbd Allāh ibn Yūsuf', 'Abu Muhammad al-Juwayni'),
    'Q4666226': ('Syed Muneer Hasan Ashraf', 'Abdur-Razzaq Nurul-Ain'),
    'Q6728564': ('Chu Jen', 'Hu Yan'),
    'Q2917752': ('siu', 'Hunzahúa'),
    'Q29349118': ('Parikhan Khanum (1506–1540)', 'Pari Khan Khanum'),
    'Q10296396': ('Sü Chaj', 'Xu Hai'),
    'Q8254555': ('Hyo Motosada', 'Empress Xiaoyuanzhen'),
    'Q30644956': ('Shrinivash vanzara (Kingofshrinivash) Founder OF SHRINIVAS ORGANISORS PRIVATE LIMITED & bhadaj '
                  'BJP corporater', 'Bhai Lakhi Rai Banjara'),
    'Q2373168': ('tangtong gyalpo', 'Thang Tong Gyalpo'),
    'Q29513933': ('ibn alshashi', 'Ibn al-Shashi'),
    'Q36210': ('King Somesvara III', 'Someshvara III'),
    'Q2833746': ('Alexandre II de Constantinople', 'Alexander II of Constantinople'),
    # places
    'Q672483': ('MIKEL GARIN', 'Ordizia'),
    'Q1093634': ('Villa monica alritmo', 'Itauguá'),
    'Q775761': ('Vereda El Campano, municipio de Pueblo Nuevo Cordoba', 'Santa Cruz de Lorica'),
    'Q2280901': ('Caucete', 'Rojas'),
    'Q763787': ('Baryshivska', 'Baryshivka'),
    # buildings
    'Q1015560': ('Baudenkmal', 'Waischenfeld Castle'),
    'Q1011903': ('Kemenate', 'Gaillenreuth Castle'),
    'Q17738516': ('Royal Welsh Yacht Club', 'Porth yr Aur'),
    'Q4859635': ('Manoir de Praroman puis Château d’Alexis de Zurich, avec jardin paysage', 'Barberêche Castle'),
    'Q2241557': ('Castle with chapel', 'Hilfikon Castle'),
    'Q2969346': ('Château with Outbuildings', 'Grandcour Castle'),
    'Q2241845': ('Chateau with former Prison Tower and Garden Pavilion', 'Kehrsatz Castle'),
    'Q29882142': ('Castle with Castle Chapel', 'Grynau Castle'),
    'Q323537': ('Former Benedictine Abbey of All Saints (monastery/convent church, Erhard and Michaelis Chapel, '
                'infirmary and novitiate, beguinage, predecessor buildings I-III)',
                'Kloster Allerheiligen, Schaffhausen,'),
    'Q1776010': ('Former Convent of the Holy Cross', 'Schänis Abbey'),
    'Q1014484': ('Gretschins-Herrenfeld / Ochsenberg / Wartau, Mesolithic-Bronze Age settlement / Iron Age '
                 'sacrificial site / medieval castle ruins', 'Wartau Castle'),
    'Q2961290': ("Former Chartreuse de la Part-Dieu with gatehouse and chapel, former friars' house and mill ruins",
                 'Chartreuse de la Part-Dieu'),
    'Q11805177': ('Surroundings the Basilica', 'Basilica'),
    'Q749652': ('Włodawa Synagogue#Włodawa Great Synagogue', 'Włodawa Great Synagogue'),
    'Q97626473': ('Facultad de Filosofía y Letras building', 'Hospital del Cardenal Salazar'),
    'Q2814199': ('Evangelic church', 'Wooden articular church of Leštiny'),
    'Q1238680': ('16 Chlebnicka Street in Gdańsk', 'English House, Gdańsk,'),
    'Q15088971': ('Reformed City Church', 'City Church of Biel'),
    'Q428744': ('Abbey Church', 'Abbey Church, Nykøbing Falster,'),
    'Q18629829': ('Kath. Pfarrkirche hl. Georg und ehem. Friedhof', 'Parish church of Kainach bei Voitsberg'),
}
# an office's record that numbers its holder otherwise than his death does
LABELS = {'tp2r2821885x632602': ('Abraham I of Jerusalem', 'Abraham II of Jerusalem'),
          'tp2pd2821885': ('Abrame Ier de Jérusalem', 'Abraham II of Jerusalem')}
# the name of a place as other records give it
PLACES = {'Kazerun7kj': 'Kazerun', 'MIKEL GARIN': 'Ordizia', 'Baryshivska': 'Baryshivka'}
# Wikidata item: (what the text said, what it says instead)
TEXTS = {
    'Q3078444': ('EXIM BANK OF INDIA', 'Fortress in Florianópolis, Brazil'),
    'Q2280901': ('SanJuan Province', 'Buenos Aires Province'),
    'Q23585463': ('(d. 1954)', '(d. 1594)'),
    'Q16242492': ('JUAN LEAL-GORAZ (Correct Title) 1st Mayor of 1st Town in Spanish Texas (1731)',
                  'First mayor of the first town in Spanish Texas (1731)'),
    'Q6854774': ('YI BINGSHOU (1754 - 1815), Painter, calligrapher', 'Chinese painter and calligrapher (1754–1815)'),
    'Q3160832': ('Mukam Nokha, Bikaner, RAJASTHAN, India', 'Founder of the Bishnoi Panth'),
    'Q777372': ('; CDBD ID=43666', ''),
    'Q470072': ('BBCE', 'BCE'),
    'Q1152149': ('; 女﹐又名長孙皇后﹐長安人(今陝西西安)。相關材料: 著有 女則十篇。新唐書藝文志﹐舊唐書皇后傳﹐蘭閨寶錄﹐'
                 '古今女史﹐名媛彙詩﹐名媛詩歸有著錄。', ''),
    'Q604158': ('italienischer Ordensmann, Priester, Mystiker und Heiliger',
                'Italian friar, priest, mystic and saint'),
    'Q29349118': ('safavid princess (1506–1540]', 'Safavid princess (1506–1540)'),
    'Q30644956': ('Founder OF SHRINIVAS ORGANISORS PRIVATE LIMITED Bhadaj Ahmedabad BJP corporater',
                  'Banjara merchant'),
    'Q2833746': ('', 'Catholicos of All Armenians'),
}

DAY = 'a day, month, decade or century entered as the year'
HIJRI = 'a year of the Iranian or the Islamic calendar read as AD'
REIGN = 'the first or last year of the reign (or of the time the person is known in), not of the life'
OUT = {
    # living people and people of other centuries
    'tp1pb113727534': DAY, 'tp1pb107119334': DAY, 'tp1pb23857385': DAY, 'tp1pb24685671': DAY,
    'tp1pb12443344': DAY, 'tp1pd12443344': DAY, 'tp1pb16315371': DAY,
    'tp1pb17215552': DAY, 'tp1pb29556259': DAY, 'tp1pb5361877': DAY, 'tp1pb4332514': DAY, 'tp1pb8060731': DAY,
    'tp1pb8955956': DAY, 'tp1pb11353513': DAY, 'tp1pb17217827': DAY, 'tp1pb11315637': DAY, 'tp1pb11462870': DAY,
    'tp1pb11521948': DAY,       # these eleven draw manga today
    'tp1pb5958881': HIJRI, 'tp1pb6400294': HIJRI, 'tp1pb60789567': HIJRI, 'tp1pb107699755': HIJRI,
    'tp1pb56357828': HIJRI, 'tp1pd56357828': HIJRI, 'tp1pb5671557': HIJRI, 'tp1pb17089863': HIJRI,
    'tp1pb44711059': 'a year of the Bengali calendar read as AD',
    'tp1pb4887361': 'a boxer of the twentieth century', 'tp1pb92065595': 'a researcher of today',
    'tp1pb135612156': 'an athlete born in 1997',
    # reigns and years of office entered as lives
    'tp1ub19605460': REIGN, 'tp1ub3537058': REIGN, 'tp1ub1341135': REIGN, 'tp1pb36210': REIGN,
    'tp1ub3116086': REIGN, 'tp1ud3116086': REIGN, 'tp1pb191610': REIGN, 'tp1pd191610': REIGN,
    'tp1ub1410648': REIGN, 'tp1ud1410648': REIGN, 'tp1pb1173561': REIGN, 'tp1ub2336306': REIGN,
    'tp1pb1444558': REIGN, 'tp1pd1444558': REIGN, 'tp1pb3119838': 'the day he was made a cardinal',
    # dates the person's own article or life contradicts
    'tp2pb2833746': 'the year of his death', 'tp2pb19569065': 'the year of his death',
    'tp2pd18915161': 'the year of his birth; he sailed to New York in 1840',
    'tp2pd127868825': 'the year of his birth; he was hanged in 1826',
    'tp1ub3276821': 'a birth a hundred years before the death', 'tp1pb4119124': 'born in the 1550s or later',
    'tp1pd2004370': 'he died in 847', 'tp2pb25467315': 'ten years before his death as an old scholar',
    'tp2pd3128811': 'he died in 1680, as another record tells',
    'tp2pd7908989': 'he died in 1760, as another record tells',
    'tp2pd5099387': 'he died in 1740, as another record tells',
    'tp2pb97210649': 'not Kösem Sultan, but a daughter without a name', 'tp2pd97210649': 'as the birth',
    'tp1pb28713217': 'a person of the Middle Ages under a name that is a joke, and no other source',
    # an event another record tells, or a wrong place
    'tp1w43958x2720842': 'the marriage of El Cid, told by the timelines',
    'tp2b654762': "Sotheby's, founded in London and placed in New York",
}


def item(i):
    """The Wikidata item a record's id begins with ('tp1pb315795' -> 'Q315795'), or None."""
    m = re.match(r'tp[12][a-z]+(\d+)', i)
    return m and 'Q' + m[1]


def mend(records, told=None):
    """The records with the names, places and texts put right, without those of OUT; told collects what was done."""
    out = []
    for e in records:
        if e['i'] in OUT:
            if told is not None:
                told.append(f'{e["i"]} {e["y"]} {e["l"]}: left out ({OUT[e["i"]]})')
            continue
        q, was = item(e['i']), (e['l'], e.get('d'), e.get('loc'))
        for bad, good in [p for p in (NAMES.get(q), LABELS.get(e['i'])) if p]:
            if bad not in e['l'] or (bad in good and good in e['l']):
                continue            # mended there since, or here before
            e['l'] = re.sub(re.escape(bad), lambda m: good, e['l'], count=1)
            if e.get('d'):
                e['d'] = e['d'].replace(bad, good.rstrip(','))
            if e.get('loc') == bad:
                e['loc'] = good
        if e.get('loc') in PLACES:
            e['loc'] = PLACES[e['loc']]
        if q in TEXTS:
            bad, good = TEXTS[q]
            if bad and bad in (e.get('d') or ''):
                e['d'] = e['d'].replace(bad, good)
            elif not bad and not e.get('d'):
                e['d'] = good
        if told is not None and (e['l'], e.get('d'), e.get('loc')) != was:
            told.append(f'{e["i"]} {e["y"]} {was[0]} -> {e["l"]} | {e.get("d")} | {e.get("loc")}')
        out.append(e)
    return out


def main():
    n = 0
    for f in sorted(glob.glob(os.path.join(TOOLS, 'curated', 'added', 'wd_*.json'))):
        with open(f, encoding='utf-8') as fh:
            doc = json.load(fh)
        told = []
        doc['events'] = mend(doc['events'], told)
        if told:
            with open(f, 'w', encoding='utf-8') as fh:
                fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
            log(f'{os.path.basename(f)}: {len(told)} mended or left out')
            for t in told:
                log('   ' + t)
            n += len(told)
    log(f'{n} records')


if __name__ == '__main__':
    main()
