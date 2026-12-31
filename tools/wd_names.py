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

AT holds the places that were put right by hand, one record at a time. Wikidata's editors had linked a namesake
("Montserrat", the island, for a monk of Montserrat abbey; "Sagone" in Samoa for the bishops of Sagone in Corsica), a
language or a people for a place ("Old Norse", "Latin", "Vandals"), a whole continent or ocean, or the item they
linked has another place's coordinates ("Portuguese India" stands at Malacca). They were found by reading every birth
and death outside the country the person's description names, and the places that are no town. The right place is the
one the person's own article on Wikipedia gives, or a work named beside it. WHEN does the same for a few dates.

ENGLISH names in English the events whose item had a name only in the language of its one article ("Defenestracja
wrocławska"); the text keeps that name. SAYS and KIND put a text and a type right.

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
    'Q3771961': ('abu lulu majousi', "Abu Lu'lu'a Firuz"),
    'Q484831': ('(Queen Ansun)'
                '                      Grand Royal Noble Consort Sukbin Choe', 'Royal Noble Consort Sukbin Choe'),
    'Q10919366': ('Jun Wu', 'Wu Jun'),
    'Q11552395': ('Shen, Buhai', 'Shen Buhai'),
    'Q2634383': ('Sun Tzu', 'Sunzi the mathematician'),         # not the general of the Art of War
    'Q15918578': ('Dong', 'Dong You'),
    'Q28698841': ('Kang', 'Lady Kang'),
    'Q6470485': ('Pan', 'Lady Pan'),
    'Q7316961': ('Cheng Mu', 'Noble Consort Chengmu'),
    'Q8251789': ('Qinci', 'Empress Qinci'),
}
# an office's record that numbers its holder otherwise than his death does
LABELS = {'tp2r2821885x632602': ('Abraham I of Jerusalem', 'Abraham II of Jerusalem'),
          'tp2pd2821885': ('Abrame Ier de Jérusalem', 'Abraham II of Jerusalem')}
# the see of Lincoln stood at Dorchester on Thames until 1072 or so
DORCHESTER = ['tp1r%dx3618594' % q for q in (741447, 2826852, 7106445, 5324927, 16146403, 5324924, 7878925, 8039194,
                                             3143224)]
LABELS.update(dict.fromkeys(DORCHESTER, ('Bishop of Lincoln', 'Bishop of Dorchester')))
# the name of a place as other records give it
PLACES = {'Kazerun7kj': 'Kazerun', 'MIKEL GARIN': 'Ordizia', 'Baryshivska': 'Baryshivka', 'Sengs': 'Sennar',
          "People's Republic of China": 'China'}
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
    'Q3771961': ('Persian sasanian soldier, murder of caliph Omar', 'Persian slave who killed the caliph Umar'),
    'Q484831': ('Royal Noble wife of Sukjong of Joseon and Mather of Yeongjo of Joseon',
                'Consort of Sukjong of Joseon and mother of Yeongjo'),
    'Q28030724': ('like indus Jat was the founder of Sikhs ,sardar Hira Singh sindhu like indus Jat Sikhs was'
                  ' the founder who made Mughals in Punjab region in 1748. As soon as…',
                  'Founder of the Nakai Misl in the Punjab'),
    'Q10752313': ('Aboriginal Military', 'Ngäbe chieftain who fought the Spaniards'),
    'Q6119943': ('jakome gonsalves (1676-1742)', 'Priest from Goa, missionary in Ceylon'),
    'Q15918578': ('queen; (1623-1681)', 'Wife of Koxinga and mother of Zheng Jing'),
    'Q28698841': ('queen; lady Lady Kang', 'Wife of Gung Ye, king of Taebong'),
    'Q6470485': ('noblewoman; Song dynasty empress, wife of Song Zhenzong',
                 'First wife of the later Emperor Zhenzong of Song'),
}

DAY = 'a day, month, decade or century entered as the year'
HIJRI = 'a year of the Iranian or the Islamic calendar read as AD'
REIGN = 'the first or last year of the reign (or of the time the person is known in), not of the life'
OUT = {
    # of 1800 to 1900 (--century)
    'tp2h2727871': 'the Basi Revolt, told already',
    'tp2h19491429': 'the Boundary treaty of 1881, told already',
    'tp2h19491431': 'the Boundary Treaty of 1866, told already',
    'tp2h1401086': 'the Koszta Affair, told already',
    'tp2h114450530': 'told by the main list (September 1840)',
    'tp2h16565647': 'told as the Battle of Tampico',
    'tp2h130118609': 'told as the Chincha Islands War',
    'tp2h135741996': 'a grouping of 127 years, not an event of 1800',
    'tp2h55196779': 'a subject over many years, not an event of 1815',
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
    'tp2pd19560300': 'Cyilima II Rujugira of Rwanda, whom tp2pd3008646 has under the later chronology',
    'tp1pb2732545': 'born "in Latin", the language; nothing is known of his birth',
    'tp1pd1232954': 'the death at sea of Jordan of Saxony, for whom he was taken once',
    'tp2pd23011255': 'she was born in 1717 and died at Murcia in 1775, not at Rio de Janeiro in 1783',
    'tp1pb377799': 'born in New Spain in 1549, he would have led the conquest of Manila at 21',
    'tp1pb3619006': 'born at Constantinople, which none of her biographies bears out',
    'tp1pb645888': 'the place of his death (Avignon)', 'tp1pb77853': 'the place of his death (Antioch)',
    'tp1pb6215492': 'the place of his death (Salvador)',
    'tp1pb16482861': 'born "in Darien in 1485", before any Spaniard had seen it',
    'tp1pb1232954': 'the birthplace of Jordan of Saxony, for whom he was taken once',
    'tp1e119691996': 'told by the timelines (55 BC)', 'tp1e2866963': 'told by the timelines (8 January 1354)',
    'tp1e60836405': 'told by the timelines (1 August 1589)', 'tp1e104176885': 'told by the timeline of Frankfurt',
    'tp2e142084277': 'told by the timelines (10 October 1631)', 'tp2e12377147': 'told by the timeline of Tallinn',
    'tp2e125619061': 'told by the timeline of Paris (30 May 1770)',
    'tp2e137187459': 'told by the timelines (the Duff at Tahiti, 5 March 1797)',
    'tp1e136296680': "told by Biraben's list of plague years",
    'tp1e6086402': 'told by the timelines (Mendaña at Santa Isabel, 7 February 1568)',
    'tp2e20035135': 'told by the main list (Q7837280)', 'tp2e124635369': 'told by the timelines (15 September 1716)',
    'tp1r4020378x3618594': 'he was Bishop of Winchester, as another record tells',
    'tp1r741447x23774082': 'his see was at Dorchester, as another record tells',
    'tp2e120863434': 'a carnival custom of the Middle Ages, not an event of 1650',
    # tradition and legend
    'tp1pb4460484': 'the year 2814 BC of tradition; he lived in the eighth century AD or so',
    'tp1pb2668205': 'a seer of legend', 'tp1pb1050613': 'she most likely never lived',
    'tp1b2722759': 'a fort of 1726', 'tp1b204956': 'the first people in the area, not the town',
    'tp1b24937462': 'a village; nothing bears the date out', 'tp1b68286': 'the lake dwellings, not the village',
}

# record id: (longitude, latitude, place, country of today, mark): 'ap' a place near the right one, 'mi' a region
AFRICA = (10.331, 36.855, 'Africa', 'TN', 'mi')                     # the Roman and the Vandal province
INDIA = (73.883, 15.443, 'Portuguese India', 'IN', 'mi')
SAGONE = (8.693, 42.112, 'Sagone', 'FR', 'ap')                      # in ruins by then; its bishops lived at Vico
DOMINGUE = (-72.333, 19.1, 'Saint-Domingue', 'HT', 'mi')
OTUKEN = (102.659, 47.431, 'Ötüken', 'MN', 'ap')                    # the seat of the khagans before Ordu-Baliq
NORWAY = (10.683, 59.933, 'Norway', 'NO', 'mi')
ICELAND = (-19.0, 65.0, 'Iceland', 'IS', 'mi')
SOMEWHERE = (15.0, 0.0, 'Africa', None, 'mi')
AT = {
    # births
    'tp1pb427129': (0.071, 51.266, 'Westerham', 'GB', None),        # John Frith: not Westerham in Bavaria
    'tp1pb6507845': (106.17, 21.06, 'Đông Cứu', 'VN', None),        # Lê Văn Thịnh, of Gia Bình
    'tp2pb301626': (5.781, 46.256, 'Belleydoux', 'FR', None),       # Gabriel Taborin: not Lima
    'tp2pb6821255': (-77.204, 39.288, 'Damascus, Maryland', 'US', None),    # Meshach Browning
    'tp1pb446642': (35.47, 31.05, 'Mahoza', 'JO', 'ap'),            # Babatha: not al-Mahuza (Ctesiphon)
    'tp1pb5374636': (119.17, 34.57, 'Haizhou', 'CN', None),         # Empress Xiaozhuangrui: not Hải Châu
    'tp1pb6743293': (127.24, 39.54, 'Yeongheung', 'KP', None),      # Queen Sinui: not Vĩnh Hưng
    'tp2pb773658': DOMINGUE, 'tp2pb3078585': DOMINGUE, 'tp2pb3130413': DOMINGUE, 'tp2pb36910134': DOMINGUE,
    'tp2pb469571': (15.45, 52.15, 'Hammer', 'PL', 'ap'),            # Anna Louisa Karsch: near Schwiebus
    'tp2pb12066351': (-0.55, 53.25, 'Lincoln', 'GB', None),         # Thomas Pownall: not England, Arkansas
    'tp1pb10942390': (110.91, 23.37, 'Teng County', 'CN', None),    # Qisong: not Taiping in Perak
    'tp1pb283993': (119.96, 30.05, 'Fuchun', 'CN', 'ap'),           # Lady Sun: her family's home, not Phú Xuân
    'tp2pb484831': (127.0, 37.583, 'Hanseong', 'KR', 'ap'),         # Sukbin Choe
    'tp2pb588880': (18.796, 49.225, 'Teplička nad Váhom', 'SK', 'ap'),      # Ferenc Wesselényi: not Teplice
    'tp2pb67777': (11.97, 51.483, 'Halle (Saale)', 'DE', None),     # Elisabeth Sophie of Saxe-Altenburg
    'tp1pb1367604': NORWAY, 'tp1pb262187': NORWAY, 'tp1pb31860': NORWAY, 'tp1pb2020625': NORWAY,
    'tp1pb2472709': NORWAY, 'tp1pb29351': NORWAY, 'tp1pb4806359': NORWAY, 'tp1pb1776423': NORWAY,
    'tp1pb5493526': NORWAY, 'tp1pb725230': ICELAND, 'tp1pb3481588': ICELAND,
    'tp1pb3121005': (11.109, 59.284, 'Sarpsborg', 'NO', None),      # Wulfhild of Norway: not Borg in Lofoten
    'tp1pb4998760': (71.717, 40.472, 'Margilan', 'UZ', None),       # Burhan al-Din al-Marghinani
    'tp2pb11818204': (105.62, 19.13, 'Thuận Nghĩa', 'VN', None),    # Peter Vũ Đăng Khoa: not Shanghai
    'tp2pb113802917': (-100.39, 20.593, 'Querétaro', 'MX', None),   # Francisca de los Ángeles
    'tp2pb6119943': (73.895, 15.525, 'Divar', 'IN', None),          # Jacome Gonsalves: not Divari in Iran
    'tp2pb108718448': (78.02, 27.18, 'Agra', 'IN', None),           # Hur-ul-Nisa Begum: Akbarabad was Agra
    'tp1pb1451726': AFRICA, 'tp1pb708247': AFRICA,
    'tp2pb61993971': SOMEWHERE, 'tp2pb3381321': SOMEWHERE, 'tp2pb7018854': SOMEWHERE, 'tp2pb59850604': SOMEWHERE,
    'tp2pb543034': (-75.0, 40.2, 'Lenape country', 'US', 'mi'),     # Tamanend
    'tp2pb885741': (-82.9, 40.0, 'Ohio Country', 'US', 'mi'),       # Blue Jacket
    # deaths
    'tp1pd27337': (16.372, 48.208, 'Vienna', 'AT', None),           # Christoph Rudolff: not Taiwan
    'tp2pd514460': (7.626, 51.962, 'Münster', 'DE', None),          # the 3rd Duke of Marlborough: not Munster
    'tp1pd69434': (9.67, 45.695, 'Bergamo', 'IT', None),            # Conrad I of Merania fell there
    'tp1pd1060357': (12.515, 38.017, 'Trapani', 'IT', None),        # William II of Athens
    'tp1pd679266': (4.104, 47.423, 'Rouvray', 'FR', None),          # the 2nd Earl of March, in Burgundy
    'tp1pd237900': (1.763, 50.464, 'Montreuil-sur-Mer', 'FR', None),        # Marie of Boulogne
    'tp1pd1363300': (0.472, 49.323, 'Les Préaux', 'FR', None),      # Waleran de Beaumont, in the abbey there
    'tp1pd1185861': (28.976, 41.012, 'Constantinople', 'TR', None),         # George the Hagiorite
    'tp2pd3300136': (-3.1, 51.019, 'Taunton', 'GB', None),          # Joseph Alleine
    'tp1pd3953722': (10.331, 36.855, 'Vandal Kingdom', 'TN', 'mi'),         # Sebastianus
    'tp1pd4251208': (38.783, 55.083, 'Kolomna', 'RU', None),        # Kölgen fell in the battle there
    'tp2pd2966572': (-59.553, 13.17, 'Barbados', 'BB', 'mi'),       # Christopher Codrington: not Barbuda
    'tp2pd8351314': (-7.101, 38.686, 'Olivenza', 'ES', None),       # Cosmander: not Olivença in Bahia
    'tp2pd900319': (-105.667, 26.928, 'Hidalgo del Parral', 'MX', None),    # Vélez de Escalante: not Chile
    'tp2pd28744732': (1.838, 41.593, 'Montserrat Abbey', 'ES', None),       # Benet Soler
    'tp2pd3027429': (-5.995, 37.389, 'Seville', 'ES', None),        # Diego Ortiz de Zúñiga
    'tp1pd6003966': (28.976, 41.012, 'Constantinople', 'TR', None),         # Şehzade Abdullah, Süleyman's son
    'tp2pd2379386': (-69.886, 44.767, 'Norridgewock', 'US', None),          # Sébastien Rale, killed in the raid
    'tp2pd336630': (-86.443, 43.957, 'Ludington', 'US', 'ap'),      # Jacques Marquette: not Michigan Center
    'tp1pd27841643': SAGONE, 'tp1pd26997491': SAGONE, 'tp2pd25999372': SAGONE, 'tp2pd27656240': SAGONE,
    'tp2pd26246989': SAGONE,
    'tp2pd174866': (81.0, 7.0, 'Dutch Ceylon', 'LK', 'mi'),         # Adriaan van der Stel
    'tp2pd5163880': (81.1, 6.73, 'Randeniwela', 'LK', 'ap'),        # Constantino de Sá fell there
    'tp1pd4852617': INDIA, 'tp2pd5444980': INDIA, 'tp2pd611558': INDIA,
    'tp1pd11960101': (73.883, 15.443, 'Goa', 'IN', None),           # Baltasar Gago
    'tp2pd7267006': (90.394, 23.729, 'Dhaka', 'BD', 'ap'),          # Qasim Khan Juvayni, governor of Bengal
    'tp1pd7795353': (5.0, 5.8, 'Kingdom of Benin', 'NG', 'ap'),     # Thomas Wyndham: not today's Benin
    'tp2pd446375': (-72.101, 41.354, 'New London', 'US', 'ap'),     # Sarah Kemble Knight, buried there
    'tp2pd468419': (-73.88, -41.8, 'Puerto Inglés', 'CL', 'ap'),    # Hendrik Brouwer
    'tp1pd1710458': (-72.994, -36.739, 'Concepción', 'CL', None),   # Juan Ladrillero; the town lay at Penco
    'tp2pd5110283': (111.22, 35.62, 'Jiangzhou', 'CN', 'ap'),       # Christian Herdtrich, superior there
    'tp1pd13582379': (-3.186, 48.473, 'Bourbriac', 'FR', None),     # Saint Briac
    'tp2pd2405577': (21.011, 52.23, 'Warsaw', 'PL', None),          # Sigismund Casimir Vasa: not Nevers
    'tp2pd7192063': (-88.06, 44.449, 'Saint-François-Xavier mission', 'US', 'ap'),     # Pierre Bailloquet
    'tp2pd11219391': (-3.703, 40.417, 'Madrid', 'ES', None),        # Juan Bautista de Poza (Backer-Sommervogel)
    'tp2pd501660': (-0.054, 51.501, 'Rotherhithe', 'GB', 'ap'),     # Christopher Jones, buried there
    'tp1pd551279': (7.705, 48.321, 'Rhinau', 'FR', 'ap'),           # Hartmann of Habsburg, drowned in the Rhine
    'tp1pd482105': (62.11, 32.37, 'Drangiana', 'AF', 'mi'),         # Amyntas, soon after his trial there
    'tp1pd10268868': (-6.0, 32.0, 'Morocco', 'MA', 'mi'),           # Duarte de Albuquerque Coelho
    'tp2pd3008646': (29.87, -1.94, 'Kingdom of Rwanda', 'RW', 'mi'),        # Cyilima II Rujugira
    'tp1pd550616': AFRICA, 'tp1pd366394': AFRICA, 'tp1pd1154373': AFRICA, 'tp1pd11948158': AFRICA,
    'tp1pd4069400': (10.331, 36.855, 'Vandal Kingdom', 'TN', 'mi'),         # Arcadius, martyr
    'tp1pd11943248': (7.75, 36.95, 'Hippo Regius', 'DZ', 'ap'),     # Damasippus, lost with Scipio's fleet
    'tp1pd2859362': (6.612, 36.367, 'Numidia', 'DZ', 'mi'),         # Arabio
    'tp1pd723477': (6.612, 36.367, 'Cirta', 'DZ', None),            # Publius Sittius
    'tp1pd2840668': (7.933, 36.267, 'Thagaste', 'DZ', 'ap'),        # Alypius, its bishop
    'tp2pd5312603': (31.35, 1.43, 'Bunyoro', 'UG', 'mi'),           # Duhaga
    'tp1pd980581': (31.24, 30.04, 'Cairo', 'EG', 'ap'),             # Afonso de Paiva
    'tp1pd1330091': (75.248, 42.748, 'Balasagun', 'KG', 'ap'),      # Yelü Dashi
    'tp2pd543034': (-75.0, 40.2, 'Lenape country', 'US', 'mi'),     # Tamanend
    'tp2pd12024858': (-74.0, -9.5, 'Ucayali River', 'PE', 'ap'),    # Heinrich Wenzeslaus Richter
    'tp1pd1291562': (-98.844, 19.692, 'Teotihuacan', 'MX', 'ap'),   # Spearthrower Owl; no text names a place
    'tp1pd558670': (102.84, 47.197, 'Karakorum', 'MN', 'ap'),       # Kaidu: not the Karakoram mountains
    'tp1pd10752313': (-80.519, 8.333, 'Natá', 'PA', 'ap'),          # Urracá: not Guna in India
    'tp1pd378235': (-86.617, 12.399, 'León Viejo', 'NI', None),     # Pedrarias Dávila: not Grecia, Costa Rica
    'tp1pd330893': (41.25, 37.13, 'Mount Izla', 'TR', 'ap'),        # Abraham of Kashkar, in his monastery there
    'tp1pd6380577': (31.755, -0.335, 'Nyendo', 'UG', 'ap'),         # Kayima fell fighting its chief at Sunga
    'tp1pd7203': (108.709, 34.33, 'Xianyang', 'CN', None),          # Ziying: not Xiangyang
    'tp2pd6932382': (79.019, 28.788, 'Rampur', 'IN', 'ap'),         # its Nawab: not Dungarpur in Rajasthan
    'tp1pd2586994': OTUKEN, 'tp1pd2512659': OTUKEN, 'tp1pd154894': OTUKEN, 'tp1pd171682': OTUKEN,
    'tp1pd1014687': OTUKEN,
    # at sea
    'tp1pd545606': (-68.0, 18.2, 'Sea off Hispaniola', None, 'ap'),         # Francisco de Bobadilla
    'tp1pd1671878': (-17.95, 28.65, 'Sea off La Palma', None, 'ap'),        # Inácio de Azevedo
    'tp1pd6233263': (-9.5, 51.4, 'Sea off Cape Clear', None, 'ap'),         # John FitzAlan
    'tp1pd603740': (-2.2, 57.7, 'Pitsligo Bay', 'GB', 'ap'),        # Richard Chancellor
    'tp2pd376529': (-70.6, 42.55, 'Sea off Gloucester, Massachusetts', None, 'ap'),    # Josiah Quincy II
    'tp2pd7025068': (-58.0, 13.2, 'Sea off Barbados', None, 'ap'),          # Nicholas Biddle
    'tp1pd551463': (13.1, 45.64, 'Mouth of the Tagliamento', 'IT', 'ap'),   # Henry V of Carinthia drowned there
    'tp2pd2898553': None,           # Bernard Romans died aboard ship on the way home, not in Borneo
    'tp2pd5442049': (144.79, 13.44, 'Guam', 'GU', 'mi'),            # Felipe Sonsong
    'tp1pb580706': (2.19, 36.607, 'Mauretania Caesariensis', 'DZ', 'mi'),       # its capital; the point was at sea
    'tp1b734505': (2.19, 36.607, 'Mauretania Caesariensis', 'DZ', 'mi'),
    # marriages, and events
    'tp1w68666x1083877': (9.73, 50.996, 'Rotenburg an der Fulda', 'DE', None),        # not Rothenburg in Lusatia
    'tp1w41919x273072': (14.647, 52.588, 'Küstrin', 'PL', None),
    'tp2e107176267': (73.883, 15.443, 'Portuguese India', 'IN', 'ap'),
    'tp1e20101654': (-71.08, 19.888, 'La Isabela', 'DO', 'ap'),     # Roldán was its alcalde
    'tp2e109065540': (12.931, 49.888, 'Kokašice', 'CZ', None),      # longitude and latitude were changed about
    'tp2s278087x906512x1790': (18.43, -33.9, 'Table Bay', 'ZA', 'ap'),      # the point was the iceberg's
}
AT.update(dict.fromkeys(DORCHESTER, (-1.166, 51.643, 'Dorchester on Thames', 'GB', None)))
# record id: the year, month and day
WHEN = {'tp2pd468419': (1643, 8, 7),            # Hendrik Brouwer
        'tp1pd1710458': (1559, None, None),     # Juan Ladrillero
        'tp1pb4998760': (1135, None, None),     # al-Marghinani: the usual date
        'tp1pd378235': (1531, 3, 6),            # Pedrarias Dávila
        'tp1pd4251208': (1238, 1, None),        # Kölgen: the battle of Kolomna
        'tp1b734505': (42, None, None),         # Mauretania Caesariensis, not about 100
        'tp1e20101654': (1497, None, None)}     # Roldán rose while Columbus was away
# record id: its name in English
ENGLISH = {
    # of 1800 to 1900 (--century)
    'tp2h19491454': 'Capitulation of Whitelocke at Buenos Aires',
    'tp2h19738241': 'Capitulation of Tuntang',
    'tp2h19491468': 'Treaty between Buenos Aires and Paraguay (1811)',
    'tp2h19491440': 'Truce between Buenos Aires and Viceroy Elío (1811)',
    'tp2h19491464': 'Treaty between Chile and the United Provinces on the expedition to Peru (1819)',
    'tp2h137655995': 'Novales mutiny',
    'tp2h5753778': 'Carta de Mayo, the liberal charter of San Juan',
    'tp2h5707820': 'General Assembly of the Deputies of the Provinces of Upper Peru',
    'tp2h6108935': 'Battle of Rinconada del Pocito (1825)',
    'tp2h137527932': 'Dutch expedition to Tanete (1825)',
    'tp2h11442335': 'Tenpō sōdō, a revolt of the Tenpō years',
    'tp2h5742734': 'Campaigns of Corrientes against Rosas',
    'tp2h130241548': 'Expedition of the Iron Gates, Algeria',
    'tp2h20089718': 'French occupation of Médéa',
    'tp2h19491304': 'Provisional boundary treaty between Corrientes and Paraguay (1841)',
    'tp2h1443533': 'Rufus River massacre',
    'tp2h5785519': 'Convention of Chinandega',
    'tp2h6057086': 'Pact of El Jocote',
    'tp2h19491325': 'Treaty of 1843 between Corrientes and Entre Ríos',
    'tp2h96966351': 'Smoke-out of the Ouled Riah in the Dahra caves',
    'tp2h132603024': 'Herrera–da Ponte Ribeiro Treaty',
    'tp2h11450731': 'Ansei no Naki Ikki, the wailing revolt at Kanazawa',
    'tp2h19491434': 'Treaty of limits and river navigation between Venezuela and Brazil (1859)',
    'tp2h11273958': 'Dondon-yake, the great fire of Kyoto',
    'tp2h130216063': 'Treaty between Spain and China (1864)',
    'tp2h134513300': 'Hidden Christians reveal themselves at Ōura Church, Nagasaki',
    'tp2h6151898': 'Castro–Valenzuela Treaty',
    'tp2h6107211': 'Revolution of the Colorados (1866)',
    'tp2h56316881': 'Treaty of friendship, commerce and navigation between Spain and Japan (1868)',
    'tp2h5914880': 'Burning of Guáimaro',
    'tp2h9067173': 'Jordanist rebellion in Entre Ríos',
    'tp2h19491367': 'Boundary treaty between Argentina and Paraguay (1876)',
    'tp2h19915196': 'Fire of Ancud (1879)',
    'tp2h3285886': 'Tunis protest of 1885',
    'tp2h5550330': 'Uprising of 18 October 1891 in Paraguay',
    'tp2h134602598': 'Anhatomirim island massacre',
    'tp2h10541909': 'Redfern rail accident (1894)',
    'tp2h124014940': 'Swedish expedition to the Strait of Magellan',
    'tp2h28688691': 'Crackdown on the hidden Christians of Amakusa (1805)',
    'tp2h17217765': 'Crackdown on the hidden Christians of Urakami (1842)',
    'tp2h17227785': 'Crackdown on the hidden Christians of Urakami (1856)',
    'tp1e20102537': 'Council of Huesca', 'tp1e104807811': 'Baptism of fourteen Bohemian dukes at Regensburg',
    'tp1e20103848': 'Synods of Toulouges',
    'tp1e95978668': 'Duke Godfrey the Hunchback of Lower Lorraine is stabbed in a latrine at Vlaardingen',
    'tp1e117260944': 'Massacre of the Jews of Mainz (1096)', 'tp1e6107286': 'Revolts of the burghers of Sahagún',
    'tp1e141368521': 'Cortes of Cervera (1202)', 'tp1e3817459': 'Winter campaign to Reval, the “cold campaign”',
    'tp1e14744205': 'Floods of 1248 in the Netherlands',
    'tp1e126895287': "Feud of the brothers in Sweden's royal house",
    'tp1e3541390': 'Truce of Avignon (1365)', 'tp1e115605366': 'Ottoman–Byzantine war (1366)',
    'tp1e1795882': "Uprising of the weavers of Cologne", 'tp1e1304284': 'Public peace of Eger (Cheb)',
    'tp1e9203241': 'Defenestration of Wrocław', 'tp1e141582787': 'Defeat of the Chods',
    'tp1e2338949': "Third St Elizabeth's flood", 'tp1e60840178': 'Massacre of the Chiavelli, lords of Fabriano',
    'tp1e16698862': 'Smolensk uprising', 'tp1e126182847': 'Trial of Pierre Chavaz',
    'tp1e11457496': 'Kanshō uprising', 'tp1e109023418': 'Riots at Mechelen (1467)',
    'tp1e1717027': 'Rostock Cathedral Feud', 'tp1e141265830': 'Peace of Košice',
    'tp1e5748549': 'Capitulation of Alfacar', 'tp1e20101654': "Roldán's rebellion against the Columbus brothers",
    'tp1e114222493': 'War of the Katzenelnbogen Succession',
    'tp1e1570372': 'Storming of the charterhouse of Ittingen',
    'tp1e110980378': 'Great fire of Görlitz (1525)', 'tp1e108076400': 'Uprising of the clothmakers of Görlitz',
    'tp1e3115010': 'Grande Rebeyne, a grain riot at Lyon', 'tp1e134616122': 'First Mass in Peru',
    'tp1e114839803': 'Explosion of the Zandpoort at Mechelen',
    'tp1e11996524': 'Journey of the Bohemian nobility to Genoa', 'tp1e3187018': 'Day of the Handkerchiefs at Angers',
    'tp1e97190564': 'Epidemic of catarrh at Barcelona (1562)', 'tp1e140285985': 'First naval battle off Bornholm',
    'tp1e6086402': 'First Spanish expedition to the Solomon Islands', 'tp1e23042713': 'Plague of 1571 at Tallinn',
    'tp1e1243810': 'First free assembly of the States of Holland', 'tp1e2577609': 'Explosion at Rheinberg',
    'tp2e2272356': 'Attack on Sluis (1606)', 'tp2e17772917': 'Shipwreck of the Swedish fleet off Latvia',
    'tp2e6107888': "St Polycarp's flood at Salamanca", 'tp2e109464603': 'Clash at Teplá',
    'tp2e28701238': 'Council of the Orthodox Church at Kyiv (1640)', 'tp2e59534825': "Women's riot at Culemborg",
    'tp2e20035135': 'Treaty of Vienna (1656)', 'tp2e18293795': 'Riot at Kauhajoki (1658)',
    'tp2e3458314': 'Revolt of the clog-wearers of Sologne', 'tp2e123739805': 'Battle of Chashniki (1664)',
    'tp2e3588264': 'Riots of 14 February 1659 at Aix-en-Provence', 'tp2e109065540': 'Battle of Ovčí vrch',
    'tp2e16360969': 'Albanian Council at Mërqi', 'tp2e124635369': 'Slave uprising on Curaçao (1716)',
    'tp2e138339789': 'Treaty of Warsaw (1716)', 'tp2e134620249': 'Treaty of peace between France and Algiers (1719)',
    'tp2e121070193': 'Party strife in Zug (Harten- und Lindenhandel)',
    'tp2e124214725': 'Regulation of 1738 for Corsica signed at Fontainebleau',
    'tp2e28097400': 'Clash at Kadaň (1742)', 'tp2e108731010': 'Clash at Staňkov',
    'tp2e55517337': 'Pogrom at Česká Lípa', 'tp2e124478024': 'Slave uprising on Curaçao (1750)',
    'tp2e107247367': 'Fire of Karlovy Vary (1759)',
    'tp2e11418507': 'A member of the Korean embassy is murdered at Osaka (Tōjin-goroshi)',
    'tp2e109315591': 'Treaty between Spain and Morocco (1767)', 'tp2e2744398': 'Waffle riot at Coevorden',
    'tp2e108864994': 'Peasant revolt on the estate of Lesonice',
    'tp2e101247347': 'Riots over burials at Novi Sad, Vršac and Sombor',
    'tp2e11489054': 'Crowds walk around the imperial palace at Kyoto to pray (Gosho sendo mairi)',
    'tp2e3588246': 'Riots at Lyon against the city toll', 'tp2e3588261': 'Paris riots of 12 and 13 July 1789',
    'tp2e109017080': 'Bomb attack at Senlis', 'tp2e3588263': 'Riots of 10 May 1790 at Montauban',
    'tp2e10682368': 'Student riot at Lund (1793)', 'tp2e113839959': 'Massacre of Parc-Soubise',
    'tp2e3297499': "Massacre at the Château d'Aux", 'tp2e3536923': 'Treaty of La Mabilais',
    'tp2e108332949': 'Revolts in Val Camonica',
}
# record id: its text
SAYS = {
    'tp1b734505': 'Province of the Roman Empire in northwest Africa, made of the eastern part of the kingdom of '
                  'Mauretania under Claudius, about AD 42 (Wikidata gives about AD 100).',
    'tp1r3143224x3618594': 'Norman monk of Fécamp; the see was moved to Lincoln in his time.',
    'tp2s278087x906512x1790': 'Fifth-rate frigate of 1784, a store ship on its way to Australia. It hit an iceberg '
                              'in December 1789, was brought back to the Cape in nine weeks and run aground; a '
                              'storm drove it onto the beach of Table Bay on 12 April 1790.',
}
# record id: its type
KIND = {'tp1e95978668': 'violence', 'tp1e11996524': 'politics', 'tp2e16360969': 'religion'}


def tidy(t):
    """A text of Wikidata's without a word set twice ("Building in in Antwerp") and with an open year of birth
    written out ("Ottoman admiral (15..–1578)")."""
    t = re.sub(r'\b(an|artist|consul|from|in|painter|poet|sect|American|Raion) \1\b', r'\1', t)
    return re.sub(r'\(1\d\.\.[–-](\d{4})\)', r'(died \1)', t)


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
        shape = ('l', 'd', 'loc', 'y', 'm', 'dd', 'lo', 'la', 'mc', 'ap', 'mi', 't')
        q, was = item(e['i']), [e.get(k) for k in shape]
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
        if e.get('d'):
            e['d'] = tidy(e['d'])
        if e['i'] in ENGLISH and e['l'] != ENGLISH[e['i']]:
            said = (e.get('d') or '').rstrip('.')
            e['d'] = (said + '. ' if said not in ('', 'event') else '') + f'Wikidata has it as “{e["l"]}”.'
            e['l'] = ENGLISH[e['i']]
        if e['i'] in SAYS:
            e['d'] = SAYS[e['i']]
        if e['i'] in KIND:
            e['t'] = KIND[e['i']]
        put = {}
        if e['i'] in AT and AT[e['i']] is None:
            put = dict.fromkeys(('lo', 'la', 'loc', 'mc', 'ap', 'mi'))
        elif e['i'] in AT:
            put = dict(zip(('lo', 'la', 'loc', 'mc'), AT[e['i']]))
            if e.get('loc') and (e.get('d') or '').endswith(f' at {e["loc"]}.'):
                e['d'] = e['d'][:-len(e['loc']) - 1] + put['loc'] + '.'        # a marriage names its place
            put.update({k: 1 if AT[e['i']][4] == k else None for k in ('ap', 'mi')})
        if e['i'] in WHEN:
            put.update(zip(('y', 'm', 'dd'), WHEN[e['i']]))
        for k, v in put.items():
            if v is None:
                e.pop(k, None)
            else:
                e[k] = v
        now = [e.get(k) for k in shape]
        if told is not None and now != was:
            told.append(f'{e["i"]} {was[3]} {was[0]}: ' +
                        ', '.join(f'{k} {a} -> {b}' for k, a, b in zip(shape, was, now) if a != b))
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
