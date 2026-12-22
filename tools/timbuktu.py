#!/usr/bin/env python3
"""Timbuktu and Songhay up to 1656: the Tarikh es-Sudan, from a public-domain book on the Internet Archive.

Abderrahman es-Sa'di (born at Timbuktu in 1596) was a notary, the imam of a mosque at Jenne and at last secretary to
the pashas of Timbuktu, and wrote the history of his country in Arabic.  Read here is the French translation, O.
Houdas, "Tarikh es-Soudan" (Paris, 1900).  He tells of the kings of Mali and Songhay from older books and from what
old men had told him, of the Moroccan conquest of 1591 and its pashas from people who had been there, and from about
1629 on much that he saw himself.

What is taken is chosen by hand (PICKS, at the end) and written as in tools/ethiopia.py, whose functions are used: a
head with the date, the type and the place, a label, the passage in our English, and after "=" the French words that
it translates, which must stand on the scanned pages.  "%" gives words for the date, "~" our note.

Dates are those of the Hijra, turned into ours by the tabular calendar: Julian before 15 October 1582.  A month began
when the new moon was seen, so that a day we reckon may be one or two out.  Where the chronicle names the weekday we
take the nearest day that bears it (--weekdays shows how far off).  "1008 qada 5 thu" is such a day, "eve" the evening
before, "885 jumada2" a month and "937" a year, of which we take the year of ours in which its middle falls; "=1592"
is a year of ours set by hand.

From 1496 to 1530 the chronicle counts "the second, the third year of the century".  It counts from 901 of the Hijra,
as a weekday shows: the 10th of Dhu 'l-Hijja of the 35th year was a Sunday, and that is 15 August 1529, 935 of the
Hijra.  The translator counted from 900.  Dates with a star are therefore a year later here than in his book.  Other
slips of the book in turning dates into ours are put right silently.

Labels, places and notes are ours.  Many towns of the chronicle are not on our maps: those are set near the place
where the story puts them, and marked as approximate.

Output tools/curated/added/timbuktu.json, ids tp1tb{year}x{n}, n counted within the year.

    python3 tools/timbuktu.py [--out FILE] [--weekdays] [--worst]
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ethiopia import WEEK, log, month_name, our_date, picks, records, write  # noqa: E402

IDS = 'tp1tb'
# item, page file, and the stretch searched: (first printed page, last, leaf - printed page)
SCANS = {'S': [('tarikhessoudanpa00sadauoft', 'tarikhessoudanpa00sadauoft_djvu.xml', [(1, 489, 29)])]}
HEADS = ('histoiredusoudan', 'introduction') + tuple(
    'chapitre' + x for x in 'premier deuxieme troisieme quatrieme cinquieme sixieme septieme huitieme neuvieme '
    'dixieme onzieme douzieme treizieme quatorzieme quinzieme seizieme dixseptieme dixhuitieme dixneuvieme vingtieme '
    'vingtetunieme vingtdeuxieme vingttroisieme vingtquatrieme vingtcinquieme vingtsixieme vingtseptieme '
    'vingthuitieme vingtneuvieme trentieme trenteetunieme trentedeuxieme trentetroisieme trentequatrieme '
    'trentecinquieme trentesixieme trenteseptieme trentehuitieme'.split())
TOLD = {'S': "Recorded in the Tarikh es-Sudan, the chronicle of Es-Sa'di of Timbuktu (French translation by O. "
             'Houdas, 1900, {p}; English ours)'}
CITED = {'S': "Es-Sa'di, Tarikh es-Soudan, transl. O. Houdas (1900), {p}"}
SOURCE = ("the Tarikh es-Sudan of Abderrahman es-Sa'di of Timbuktu, transl. O. Houdas (Paris, 1900), public domain, "
          'scanned by the Internet Archive, as tools/timbuktu.py reads it')

MONTHS = 'muharram safar rabi1 rabi2 jumada1 jumada2 rajab shaban ramadan shawwal qada hijja'.split()
NAMES = ['Muharram', 'Safar', "Rabi' I", "Rabi' II", 'Jumada I', 'Jumada II', 'Rajab', "Sha'ban", 'Ramadan',
         'Shawwal', "Dhu 'l-Qa'da", "Dhu 'l-Hijja"]

# name: longitude, latitude, whether the spot is only near, modern country
PLACES = {
    'Arafat': (39.984, 21.355, 0, 'SA'), 'Araouane': (-3.528, 18.905, 0, 'ML'), 'Azrou': (-5.222, 33.436, 1, 'MA'),
    'Aïr': (7.988, 16.974, 1, 'NE'), 'Bamba': (-1.405, 17.035, 0, 'ML'),
    'Bandiagara': (-3.611, 14.35, 1, 'ML'), 'Borgu': (3.208, 9.933, 1, 'BJ'), 'Bussa': (4.6, 10.317, 1, 'NG'),
    'Dendi': (3.447, 11.888, 1, 'NE'), 'Dia': (-4.957, 14.352, 0, 'ML'), 'Djenné': (-4.55, 13.9, 0, 'ML'),
    'Dra': (-5.838, 30.332, 1, 'MA'), 'El-Hamdiya': (-8.0, 16.5, 1, 'MR'), "Fada N'gourma": (0.367, 12.05, 1, 'BF'),
    'Gao': (-0.05, 16.267, 0, 'ML'), 'Gourma': (0.3, 14.3, 1, 'BF'), 'Hombori': (-1.698, 15.279, 0, 'ML'),
    'Kabara': (-2.985, 16.707, 0, 'ML'), "Kanba'a": (-4.35, 14.25, 1, 'ML'), 'Katsina': (7.601, 12.989, 0, 'NG'),
    'Kebbi': (4.899, 13.088, 1, 'NG'), 'Kobi': (-3.783, 15.394, 1, 'ML'), 'Kominé': (-5.872, 13.661, 1, 'ML'),
    'Koukiya': (0.76, 15.349, 0, 'ML'), 'Lake Debo': (-4.196, 15.344, 1, 'ML'),
    'Marrakesh': (-7.981, 31.629, 0, 'MA'), 'Masina': (-4.918, 14.456, 1, 'ML'), 'Mecca': (39.823, 21.422, 0, 'SA'),
    'Niani': (-8.383, 11.383, 1, 'GN'), 'Oued Saoura': (-2.169, 30.132, 1, 'DZ'),
    'Ras el-Ma': (-4.46, 16.606, 0, 'ML'), 'Red Sea road': (35.48, 27.68, 1, 'SA'),
    'Sibila': (-5.878, 13.777, 1, 'ML'), 'Taghaza': (-5.0, 23.6, 1, 'ML'),
    'Timbuktu': (-3.007, 16.773, 0, 'ML'), 'Tindirma': (-3.633, 16.133, 0, 'ML'), 'Tondibi': (-0.23, 16.65, 1, 'ML'),
    'Touat': (-0.294, 27.874, 1, 'DZ'), 'Wadan': (-11.62, 20.932, 1, 'MR'), 'Walata': (-7.024, 17.298, 0, 'MR'),
    'Yatenga': (-2.417, 13.583, 1, 'BF'), 'Zalen': (-9.55, 14.9, 1, 'ML'),
}


def day_number(y, m, d):
    """Julian day number of day d of month m (1-12) in the year y of the Hijra, by the tabular calendar."""
    return d + (59 * (m - 1) + 1) // 2 + (y - 1) * 354 + (3 + 11 * y) // 30 + 1948439


def reckoned(a):
    """(Julian day number, days it was moved to fit the weekday) of a day like ['1008', 'qada', '5', 'thu']."""
    j = day_number(int(a[0]), MONTHS.index(a[1]) + 1, int(a[2]))
    if a[3:] == ['eve']:
        return j - 1, 0
    if a[3:]:
        k = [w[:3].lower() for w in WEEK].index(a[3])
        move = min(range(-3, 4), key=lambda n: ((j + n) % 7 != k, abs(n)))
        return j + move, move
    return j, 0


def dated(code, words):
    """The date of a pick: (year, month or None, day or None, words for the text)."""
    late = '; the translator reckons a year less' if code.endswith('*') else ''
    a = code.rstrip('*').split()
    if re.fullmatch(r'=\d{4}-\d\d-\d\d', a[0]):
        y, m, d = map(int, a[0][1:].split('-'))
        return y, m, d, words
    if a[0][0] == '=':
        return int(a[0][1:]), None, None, words
    e = int(a[0])
    m = MONTHS.index(a[1]) + 1 if len(a) > 1 else 0
    if len(a) > 2:
        j, _ = reckoned(a)
        y, mm, d = our_date(j)
        said = f'{a[2]} {NAMES[m - 1]} {e}'
        ours = f'{"" if a[3:] else "about "}{d} {month_name(mm)} {y}{late}'
        if a[3:] == ['eve']:
            return y, mm, d, words or f'on the evening before {said} ({ours})'
        return y, mm, d, words or f'on {WEEK[j % 7] + ", " if a[3:] else ""}{said} ({ours})'
    j0, j1 = (day_number(e, m, 1), day_number(e, m + 1, 1) - 1) if m else (day_number(e, 1, 1),
                                                                          day_number(e + 1, 1, 1) - 1)
    (y0, m0, _), (y1, m1, _), (y, _, _) = our_date(j0), our_date(j1), our_date((j0 + j1) // 2)
    span = f'{month_name(m0)}{f" {y0}" if y0 != y1 else ""} to {month_name(m1)} {y1}{late}'
    if m:
        return y, None, None, words or f'in {NAMES[m - 1]} {e} ({span})'
    return y, None, None, words or f'under the year {e} of the Hijra ({span})'


def weekdays(ps):
    """The days with a weekday, and by how much each had to be moved to fit it."""
    for o in ps:
        a = o['date'].rstrip('*').split()
        if len(a) == 4 and a[3] != 'eve':
            j, move = reckoned(a)
            log(' '.join(a), WEEK[j % 7], '%d-%02d-%02d' % our_date(j), f'moved {move:+d}' if move else 'fits')


def main():
    ps = picks(PICKS)
    if '--weekdays' in sys.argv:
        return weekdays(ps)
    write(records(ps, SCANS, PLACES, dated, TOLD, CITED, HEADS), IDS, SOURCE, 'timbuktu.json')


# @S date | type | place (~: only near); label; “passage”; % words for the date (%~: the year is a likely one);
# = words of the scan; ~ note
PICKS = '''
@S 400 | religion | ~Koukiya
A king of the Songhay, Zâ Kosoi, takes up Islam of his own free will
“Zâ Kosoi … came next and was converted to Islam. For that he was called Moslem-dam, words that mean in the language
    of the country: he who took up Islam willingly, without being forced to it.”
= A cette occasion on l'appela Moslem-dam, expression signifiant dans la langue du pays qui a embrassé l'islamisme
    volontairement sans y être contraint
~ The first of his line, people told, was a stranger from Yemen in rags, who harpooned the fish with a ring in its
    nose that the Songhay worshipped.

@S =1200 | religion | Djenné
The king of Jenne turns Muslim before 4,200 scholars and pulls down his palace for a mosque
“He gave the order to gather all the learned men who were then in the land of the town; their number came to four
    thousand two hundred. He gave up paganism in their presence”
%~ “towards the end of the sixth century” of the Hijra (about 1200)
= il donna l'ordre de rassembler tous les ulémas
= qui étaient alors sur le territoire de la ville ; leur nombre s'éleva à quatre mille deux cents. Il abjura le
    paganisme en leur présence
~ He had them pray for three things: that whoever came to Jenne poor should find plenty there and forget his old home,
    that it should hold more strangers than natives, and that visiting merchants should lose patience and sell cheap.
    The prayers were heard, says the chronicle, as everybody could still see in its own time.

@S =1325 | religion | Gao
On his way home from Mecca Mansa Musa builds a mosque at Gao, as at every Friday halt
“On his return the prince passed through Songhay and had a mosque with a mihrab built outside the town of Gao, where
    he said the Friday prayer. This mosque still exists today.”
% of the way back from the pilgrimage of 1324
= A son retour, le prince passa par le Songhai et fit bâtir, en dehors de la ville de Kâgho, une mosquée avec mihrâb
    où il fit la prière du vendredi. Cette mosquée existe encore aujourd'hui.
~ The chronicle itself puts the pilgrimage a century too late. The Songhay had submitted to Mali while he was away.

@S =1325 | war | Timbuktu
Mansa Musa of Mali makes himself master of Timbuktu and builds a palace there
“He took this town and was the first sovereign to make himself its master. He set up there a man to stand for his
    authority, and had the royal palace built that is called Ma'dougou”
% of the way back from the pilgrimage of 1324
= il s'empara de cette ville et fut le premier souverain qui s'en rendit maître. Il y installa un représentant de son
    autorité et fit construire le palais royal, appelé Ma'-dougou
~ In the time of the chronicle the butchers had their stalls on the site of the palace.

@S =1337 | war | Timbuktu
The king of the Mossi sacks and burns Timbuktu, and the garrison of Mali runs away
“Seized with fright, the men of Mali took to flight and left Timbuktu to the attackers. The sultan of the Mossi then
    entered the town, sacked it, burned it, ruined it, and when he had put to death all those he could reach and taken
    all the riches he found, he went back to his country.”
%~ without a date, under one of the kings after Mansa Musa
= Saisis d'effroi, les gens de Melli prirent la fuite et abandonnèrent Tombouctou aux assaillants. Le sultan du Mossi
    pénétra alors dans la ville, la saccagea, l'incendia, la ruina
~ We put it at about 1337, because the men of Mali came back and then, says the chronicle, ruled for a hundred years
    from 737 (1336 to 1337).

@S 837 | war | Timbuktu
Mali cannot defend Timbuktu against the Tuareg, and leaves it to their sultan Akil
“They say that a prince who is not able to defend his states does not deserve to reign there; and so the men of Mali
    had to give up the land and go back to their country. Akil then took Timbuktu and stayed its master for forty
    years.”
= On dit qu'un prince qui n'est pas en état de défendre ses Etats ne mérite pas d'y régner; aussi les gens de Melli
    durent-ils abandonner la contrée et retourner dans leur pays. Akil s'empara alors de Tombouctou et en demeura le
    maître durant quarante ans.
~ The Tuareg went on living in tents and moving with their herds, and left the town to a governor.

@S 868 | death | Timbuktu
The lord of Timbuktu dreams that the sun sets and the moon goes out: his saint dies, then he
“One night it seemed to him that he saw the sun set and the moon vanish at once after it. He told his dream to Sidi
    Yahya, who said to him: ‘If you will not be frightened I shall explain it to you. … I am going to die, and you
    will die a little after me.’”
= Durant une certaine nuit, il lui sembla voir le soleil se coucher et la lune disparaître immédiatement après. Il
    raconta son rêve à Sidi Yahya
= je vais mourir et tu mourras peu après moi
~ The governor, Muhammad Naddi, had built the saint a mosque, and both lie buried in it. It still bears Sidi Yahya's
    name.

@S =1468 | politics | Timbuktu
The slighted governor of Timbuktu sends Sonni Ali a shoe, as a pledge to hand him the town
“He sent a messenger in secret to Sonni Ali to urge him to come to Timbuktu, promising to hand over this town to him …
    As a proof that he spoke in good faith the messenger gave him one of the governor's shoes.”
% not long before January 1469
= dépêcha en secret un messager au Sonni-'Ali pour l'engager à venir à Tombouctou
= Le messager remit comme preuves de la sincérité de ses dires une des chaussures du gouverneur
~ The Tuareg sultan Akil had given the third of the taxes that was the governor's due to his own men: “Who is the lord
    of Timbuktu? What does that mean? What is he good for?”

@S =1469 | politics | Timbuktu
Bearded scholars of Timbuktu tremble at their first camels as they flee from Sonni Ali
“On the day they left, grown men with full beards were seen to tremble with fright when they had to get on a camel,
    and then to fall to the ground as soon as the animal rose.”
% when Sonni Ali came to Timbuktu, on 4 or 5 Rajab 873 (18 or 19 January 1469; the translation has 1468)
= Le jour du départ, on vit des hommes d âge mûr, tout barbus, trembler de frayeur quand il s'agissait d'enfourcher un
    chameau, et tomber ensuite à terre aussitôt que l'animal se relevait.
~ As children they had not been allowed to play. When they were back from Walata they gave their own children time for
    games. Sultan Akil had brought a thousand camels for the flight. The five-year-old Mahmud, later cadi of the town
    for half a century, was carried on a slave's shoulders.

@S =1470 | violence | ~Kabara
Sonni Ali has thirty scholars' daughters killed because they cannot walk on to his port
“One day he gave the order to bring him thirty virgins, daughters of learned men, to make them his concubines. He was
    then at the port of Kabara and wanted these girls to come on foot. So they set out, leaving the women's rooms for
    the first time.”
%~ of the first years after he took Timbuktu
= Un jour il donna l'ordre de lui amener, pour en faire ses concubines, trente vierges, filles de savants. Il se
    trouvait alors au port de Kabara et voulut que ces jeunes filles fissent la route à pied.
~ The place where they stopped was called “the threshold of the virgins' fate”. The chronicle, written by scholars of
    Timbuktu, hates Sonni Ali.

@S 875 | violence | ~Timbuktu
Scholars who flee from Timbuktu are overtaken at Tajit, and the best of them are killed
“The prince sent the lord of Timbuktu, El-Mokhtar, son of Muhammad Naddi, in pursuit of the fugitives. He caught up
    with them at Ta'djit, where there was a fight in which the most eminent among them met their death.”
= Le prince envoya le Tombouctou-Koï, El-Mokhtâr-Mohammed-ben-Naddi, à la poursuite des fuyards. Celui-ci les rattrapa
    à Ta'djit où eut lieu un combat dans lequel les plus éminents d'entre eux trouvèrent la mort.
~ Until this year, says the chronicle, Sonni Ali went on killing and humbling the scholars.

@S =1471 | violence | ~Timbuktu
Thirty starving fugitives dream of supper in paradise, and Sonni Ali's horsemen find them
“One of them soon woke up and said to his companions: ‘I have just seen all of us in a dream, breaking our fast this
    very night in paradise.’ He had hardly said these words when horsemen came … and put them all to death.”
%~ without a date, among the persecutions up to about 1471
= L'un d'eux s'éveilla bientôt et dit à ses compagnons : Je viens de nous voir tous en songe rompant notre jeune cette
    nuit même dans le paradis
~ They were the leading men of Alfa Konko, asleep under a tree. Yet Sonni Ali also said: “Without the scholars there
    would be neither charm nor pleasure in this world.”

@S =1473 | war | Djenné
After seven years Jenne gives in to Sonni Ali, who finds that he has been fighting a boy
“When he saw that it was quite a young man, the Sonni, who had taken him by the hand and made him sit down beside him
    on his carpet, cried: ‘What! It is against a child that this fight has lasted so long!’”
%~ without a date; other books put it at about 1473
= En voyant un tout jeune homme, le Sonni, qui l'avait pris par la main et fait asseoir auprès de lui sur son tapis,
    s'écria
~ Hunger had decided it. The siege had lasted seven years, seven months and seven days, people said, the last seven
    for his wedding with the young king's mother. Jenne kept the harness of the horse that fetched her, and its kings
    went on sitting on one carpet with those of Songhay.

@S 885 jumada2 | war | Walata
The king of the Mossi besieges Walata in the desert for a month and makes it give him a bride
“The siege had lasted a month. He demanded of the inhabitants that they give him a wife, and he married the daughter
    of the eminent lord Anda-Naddi Ali”
= le siège avait duré un mois. Il exigea des habitants qu'on lui donnât une femme et il épousa la fille de l'éminent
    seyyid Anda-Naddi-'Ali
~ He took their families away as captives too, but the men of Walata went after him, fought and freed them. He kept
    the bride, until Askia Muhammad defeated him and married her in his turn.

@S =1483 | war | ~Ras el-Ma
Sonni Ali digs a canal into the desert so that his boats can reach Walata
“Then the prince Sonni Ali undertook to dig a canal from Ras el-Ma, to get to Walata by water. He put all his strength
    into this work and spent the greatest energy on it”
%~ of the time before his victory over the Mossi in 1483
= le prince Sonni-'Ali entreprit de creuser un canal à partir de Ras-el-ma pour arriver par eau jusqu'à Biro. Il
    déploya pour cette œuvre tous ses efforts
~ Walata lies some 300 km away. He was at work when he heard that the king of the Mossi was marching against him, and
    the canal was never finished: “Thus God spared the people of Walata the misfortune that threatened them.”

@S 888 | battle | ~Kobi
Sonni Ali leaves his canal, beats the king of the Mossi and chases him over his own border
“The battle was joined at this place, and Sonni Ali, the victor, put the king of the Mossi to flight and pursued him
    to the border of his states, into whose land he pushed on.”
= La bataille s'engagea en cet endroit et Sonni-'Ali vainqueur mit en fuite le roi du Mossi et le poursuivit jusqu'à
    la limite de ses États sur le territoire desquels il pénétra.
~ It was fought at Djiniki-To'oi, near Kobi, south of the Niger.

@S 892 | religion | Arafat
On the hill of Arafat a scholar curses Sonni Ali before the pilgrims
“The name of Sonni Ali was spoken at Arafat in the presence of the jurist Abd el-Jebbar Koko, and Abd el-Jebbar called
    down curses on him. From that moment the power of the prince shrank, and soon it came to an end.”
= on prononça le nom de Sonni-'Ali à Arafa et Abd-el-Djebbâr fit des imprécations contre lui. A partir de ce moment la
    puissance du prince décrût et bientôt prit fin.
~ The pilgrims stand on Arafat on the ninth day of the last month, which was in November 1487. He died five years
    later.

@S 893 | politics | Timbuktu
Many people of Timbuktu leave their town and live at Hawki for five years
“It was in the course of this year that the people of Timbuktu went into Hawki, where they stayed for five years.”
= Ce fut au cours de cette année que les gens de Tombouctou entrèrent à Hauki où ils demeurèrent cinq ans.
~ They came back when Sonni Ali was dead.

@S 898 muharram 15 | death | ~Gourma
Sonni Ali drowns in a torrent, and his sons fill his body with honey to keep it
“His children had his belly opened, took out the entrails and filled the hollow with honey, so that the body should
    not rot. But some hold that God laid this on him as a punishment for the tyranny he had shown towards the people
    all his life.”
= Ses enfants lui firent ouvrir le ventre, en retirèrent les entrailles et remplirent la cavité de miel afin que le
    corps ne se corrompît pas.
~ He was on his way home from a war in Gourma, south of the Niger, when a stream called Koui carried him off. He had
    made Songhay an empire in twenty-eight years.

@S 898 jumada1 | politics | Gao
‘He is not!’ cry the old king's daughters, and the usurper makes the cry his title: Askia
“When they heard this news the daughters of Sonni Ali had cried out: ‘Askia’, an expression that in their tongue means
    ‘he is not’. When this was told to Muhammad, he commanded that he should be given no other surname than this word”
= les filles de Sonni-'Ali s'étaient écriées : Askia, expression qui, dans leur langue, signifie : il ne l'est pas
~ He had been one of Sonni Ali's chief generals and had just beaten his son at Ankogho, near Gao. All kings of Songhay
    after him were called Askia.

@S 899 | war | Dia
The new Askia's brother Omar takes the town of Zagha, today Dia, for Songhay
“At the end of the year 899, Askia Muhammad took Zagha through his brother, the governor Omar Komzagho”
= Askia-Mohammed s'empara de Zâgha par l'intermédiaire de son frère le Kourmina-Fàri, Amar-Komzâgho

@S 902 safar* | religion | Gao
Askia Muhammad sets out for Mecca with 1,500 men and 300,000 pieces of gold
“The prince had taken with him a body of troops of 1,500 men: 500 horsemen and 1,000 foot. … The money he had taken
    came to 300,000 pieces of gold. This sum had been fetched from the preacher Omar and was part of the treasure that
    Sonni Ali had put in his care.”
= Le prince avait emmené avec lui un corps de troupes de 1.500 hommes : 500 cavaliers et 1.000 fantassins.
= Les fonds qu'il avait emportés s'élevaient à 300.000 pièces d'or.
~ He gave a third of it as alms to the holy cities, and bought a garden at Medina for the pilgrims of his country.

@S =1497 | religion | ~Red Sea road
A desert wind dries up the Askia's water on the way to Mecca, and a saint prays for rain
“Between Mecca and Cairo the simoom blew with such violence that the store of water dried up completely. They were on
    the point of dying of heat and thirst.”
% of the pilgrimage of 1496 to 1498
= Entre La Mecque et Le Caire, le simoun souffla avec une telle violence que la provision d'eau s'évapora
    complètement. On était sur le point de mourir de chaleur et de soif.
~ The Askia asked the saint Salih Djaura to beg for water in the Prophet's name. He pushed the messenger away: that
    name was too high for earthly things. Then he prayed to God alone, and it rained.

@S =1497 | politics | Mecca
The caliph puts a cap and a turban on Askia Muhammad and makes him his deputy for Songhay
“The caliph granted his wish, bidding him give up his power for three days and come to him on the fourth day. … the
    caliph declared Askia Muhammad his lieutenant, setting a cap and a turban on his head”
% of the pilgrimage of 1496 to 1498
= Le khalife acquiesça à son désir, en l'invitant à se dessaisir de son autorité pendant trois jours et à venir
    ensuite le trouver le quatrième jour.
= le khalife déclara Askia-Mohammed son lieutenant en lui plaçant sur la tête un bonnet et un turban
~ The caliphs of the house of Abbas had no land any more and lived at Cairo; the chronicle has the two meet in the
    holy cities.

@S 904* | religion | ~Yatenga
The Mossi king asks his dead forefathers: rather war to the last man than Islam
“Never will I accept such a thing for you. On the contrary, you must fight until you or they have fallen to the last
    man.”
= Jamais je n'accepterai pour vous pareille chose. Vous devez, au contraire, lutter jusqu'à ce que vous ou eux ayez
    succombé jusqu'au dernier.
~ An old man who came out in the temple said so, when Askia Muhammad had sent a saint to call king Nasere to Islam.
    Alone with the saint he owned to being the devil. The Askia then made his holy war: he killed, laid waste the
    fields and led the children away.

@S 904 | politics | Timbuktu
Mahmud ben Omar becomes cadi of Timbuktu, and will judge the town for fifty years
“He gave good justice in all things, showing himself firm in favour of the right and threatening towards those who
    were in the wrong.”
= Il rendit bonne justice en toutes choses, se montrant énergique en faveur du droit et menaçant envers ceux qui
    avaient tort.
~ He was thirty-five. As a child he had been carried out of the town on a slave's back when Sonni Ali came. Of his
    three sons who were cadis after him, one was led away to Morocco in chains.

@S 906* | war | ~Aïr
Askia Muhammad marches into the Aïr mountains and brings Tildza under his rule
“In the course of the sixth year he undertook an expedition against Ayar and forced Tildza to come under his
    authority.”
= il entreprit une expédition contre Ayar et obligea Tildza à entrer sous son autorité

@S 907* | war | ~Zalen
Askia Muhammad plunders the king of Mali's palace and takes his household away as captives
“The prince went in person to attack Qama Fiti Qalli; he defeated him, sacked the town, plundered the palace of the
    sultan of Mali and led his family into captivity.”
= Le prince alla en personne attaquer Qâma-Fiti-Qalli; il le vainquit, saccagea la ville, pilla le palais du sultan de
    Melli et emmena sa famille en captivité.
~ One of the captives, Maryam Dabo, became the mother of the later Askia Ismail.

@S 911* | war | ~Borgu
The Askia leads the bravest men of the old dynasty into war in Borgu, to be rid of them
“All those men whom you have just seen fall would have made our life in Songhay hard if they had stayed with us. …
    That is why I brought them here, so that their number might be cut down and we might be freed of them.”
= tous ces gens que tu viens de voir succomber nous auraient rendu la vie difficile au Songhaï s'ils étaient restés
    avec nous
= c'est pourquoi je les ai amenés ici afin qu'ils fussent décimés et que nous fussions débarrassés d'eux
~ His brother Omar had wept at the sight of the dead: “So you want the ruin of Songhay?” “These words,” says the
    chronicle, “calmed his despair.”

@S 916 shaban 27* | religion | Timbuktu
Home from Mecca, the cadi of Timbuktu leads the prayer again the same day
“At the hour of the noon prayer, on the very day he arrived, he went to the mosque and led the prayer there.”
% of the cadi Mahmud, who came back to Gao on 27 Sha'ban 916 (29 November 1510; the translator reckons a year less)
    and then went on home
= à l'heure du dohor, le jour même de son arrivée, il allait à la mosquée et y présidait la prière
~ He had left his posts to an uncle and to another judge. The second kept his for ten years, and Mahmud said nothing.

@S =1514 | war | Katsina
Askia Muhammad makes war on Katsina in Hausaland
“At the end of the nineteenth year the prince made an expedition to Katsina; he came back from it in the month of
    Rabi' I of the twentieth year.”
% of the turn of the years 919 and 920 (February to May 1514; the translator reckons a year less)
= A la fin de la dix-neuvième année
= fit une expédition au Kachena ; il en revint au mois de rebi' I

@S =1516 | revolt | ~Kebbi
Kanta helps the Askia take Agadez, gets no share of the booty, and makes Kebbi free of him
“‘Where then is our share of the booty? We have not seen it yet. Why do you not ask for it?’ He answered them: ‘I have
    asked for it, and … was assured that if I went on asking for it I should be treated as a rebel.’”
% of the years 921 and 922 (1515 to 1516; the translator reckons a year less)
= Où donc est notre part du butin? Nous ne l'avons pas encore vue; pourquoi ne la réclames-tu pas?
= si je persistais à la réclamer, je serais traité en rebelle
~ “Join me, and then I will ask.” “Well, we shall be treated as rebels like you.” “Thank you, that is all I wanted of
    you.” The Askia never got Kebbi back.

@S 931* | politics | Gao
The Askia's nephew rides up to the palace of Gao with his drum beating, and none dares burst it
“When Bella heard of all this talk he swore in his turn that he would burst the backside of anyone who should want to
    burst his drum. Then he went to Gao with the drum beating before him.”
= il jura à son tour de crever le derrière de quiconque voudrait crever son tambour. Puis il se rendit à Kâgho faisant
    battre le tambour devant lui.
~ Near the town every drum but the king's had to fall silent. His elder brothers and cousins, jealous of his new rank,
    had sworn to burst it.

@S 934* | politics | Gao
The Askia is blind and only his adviser knows; the heir threatens the man, and he flees
“At the end of his reign Askia Muhammad became blind, but nobody knew it, for Ali Folen was always near him and never
    left him.”
= A la fin de son règne, Askia-El-Hâdj-Mohammed devint aveugle, mais personne ne le sut, car Ali-Folen était sans
    cesse près de lui et ne le quittait jamais.
~ The heir, Musa, complained that his father did nothing without this man.

@S 935* | revolt | Koukiya
Sent to calm the rebel princes, the Askia's brother Yahya is cut down and stripped by them
“O Ismail, I knew well that you alone were able to do such a thing, for you are one of those who help to bring
    families together.”
= je savais bien que tu étais le seul capable de faire pareille chose, car tu es un de ceux qui favorisent les
    rapprochements des familles
~ So said Yahya, dying, to the one nephew who laid a cloth over him. At the Feast of the Sacrifice, a Sunday, says the
    chronicle, Musa then took the throne from his blind father before the prayer. That was 15 August 1529, not 1528,
    as many books have it.

@S 936* | politics | ~Timbuktu
The cadi of Timbuktu sits down with his back to the new Askia, who has robbed his father
“‘Why do you turn your back on me?’ ‘Because,’ answered Mahmud, ‘I do not want to find myself face to face with
    someone who has stripped the Prince of the Faithful of his power.’”
= Pourquoi me tournes-tu le dos? Parce que, répondit Mahmoud, je ne veux point me trouver face à face avec quelqu'un
    qui a dépouillé le prince des Croyants de son pouvoir.
~ He had come to make peace between Askia Musa and his brothers. Musa lifted a curtain and showed him poisoned
    javelins: “Here is the sun; the shade is you. When they have suffered they will take refuge with you, and then I
    will forgive them.”

@S 936* | battle | ~Kabara
Askia Musa beats his brothers near Kabara, and very many die on both sides
“In the course of this battle a great number of people perished on both sides”
= Au cours de cette bataille un grand nombre de personnes périrent des deux côtés
~ Two of the best fighters had left his brother Uthman for him beforehand. Uthman, who had been ready to submit until
    his singer's song made him furious, fled, and lived at a place called Tomni until he died twenty-seven years
    later.

@S 936* | violence | Timbuktu
With all the cadi's books on his head a prince begs for his life, and the Askia kills him
“Then Bella took all the books that he had by him and put them on his head, crying: ‘I place myself under the
    protection of these books.’”
= prenant tous les livres qu'il avait auprès de lui, Bella les mit sur sa tête en s'écriant : Je me place sous la
    sauvegarde de ces livres
~ This was the prince who had ridden up to the palace with his drum beating. He went to Askia Musa and told him that
    he would never call him Askia, nor put dust on his head for him, nor ride behind him. Two others, cousins of one
    another, were thrown into a deep pit and buried alive.

@S =1530 | religion | ~Djenné
A saint lifts his hands to curse Askia Musa, who sees two lions on the man's shoulders
“It was to hold back two lions that stood on his shoulders and stretched their paws towards me with their jaws wide
    open. Never have I seen lions of such a size, with such teeth and such claws.”
%~ of Askia Musa's march home after the battle, about 1530
= c'était pour repousser deux lions qui, placés sur ses épaules, tendaient leurs pattes vers moi
= Jamais je n'ai vu lions de pareille taille et ayant telles dents et telles griffes.
~ The saint had asked in vain for the lives of two lords who had joined the rebels only because they were forced.

@S 937 shaban 24 wed | death | ~Gao
Hit by a javelin, Askia Musa does not even turn round; next day his brothers kill him
“The Bara-Koi suddenly saw the javelin planted in the prince's shoulder and the blood running from his wound; as for
    the prince, he had not even turned round and gave no sign of having been hit by the least thing, so strong and
    cool he was.”
= le Bara-Koï vit tout à coup le javelot planté dans l'épaule du prince et le sang couler de sa blessure; quant au
    prince, il ne s'était même pas retourné
~ He pulled out the iron, burned the wound and swore that blood would flow in streams next day. It was his own. He had
    put so many of his brothers to death that the others banded together to save their lives.

@S 937 shaban 24 wed | ruler | ~Gao
Back from killing the Askia, a prince finds his cousin already seated under the royal canopy
“Who is that under the canopy? I am not a man to break a tree with my head so that another may eat its fruit.”
= Qui donc est sous le dais? Je ne suis pas homme à briser un arbre avec ma tête pour qu'un autre en mange les fruits
~ A javelin in the back drove him off, and the harbour master cut off his head with a sickle and brought it to the new
    king, Muhammad Benkan. The new king thanked him, waited a while, and had him killed as well.

@S =1534 | battle | ~Kebbi
Askia Benkan runs from Kanta on an officer's shoulders and dreads what Timbuktu will say
“This defeat that I have just suffered, and all the pains it causes me, vex me less than what the people of Timbuktu
    will say when they hear the news, above all what certain malcontents who gather behind the mosque of Sankore will
    say to one another.”
%~ of one of the years 1531 to 1537
= Cette défaite que je viens de subir et toutes les peines qu'elle m'occassionne m'irritent moins que ce que vont dire
    les gens de Tombouctou quand ils en apprendront la nouvelle
~ He had been a student there and could name them. From that time on, says the chronicle, no Askia marched against
    Kanta of Kebbi.

@S =1535 | battle | ~Gourma
The enemy is at hand, but the Askia's general finishes his game of chess first
“What does this mean? The pagans are close to us, and this man says nothing before he has ended his game.”
%~ of one of the years 1531 to 1537
= Qu'est-ce que cela signifie ? les païens sont près de nous et cet homme ne dit rien avant d'avoir terminé sa partie.
~ So cried the messenger. The general, Dankolko, beat the pagans of Gourma all the same. The Askia, who feared him,
    soon found him a post far away.

@S =1536 | politics | ~Gao
On his prison island old Askia Muhammad begs his son to free him from mosquitoes and frogs
“O Heaven! How can an arm like this one let the mosquitoes eat me up and the frogs jump on me, when that is what
    disgusts me most in the world?”
%~ of the time of Askia Benkan, not long before 1537
= comment un bras comme celui-ci laisse-t-il les moustiques me dévorer et les grenouilles sauter sur moi, alors que
    c'est cela qui me répugne le plus au monde
~ He had taken hold of the arm of Ismail, who had come at night. He told him which of his eunuchs kept gold for him,
    to buy men with in secret. The island was Kankaka, just west of Gao.

@S =1537 | politics | Gao
An informer is painted red, black and white and led through Gao on a donkey's foal
“The whole gathering then seized the guilty man; his body was dyed red, black and white; then he was made to mount a
    donkey's foal and was led through the whole town, while before him was cried aloud: ‘Here is the reward that every
    informer deserves!’”
% of the last months of Askia Benkan
= toute l'assemblée saisit le coupable ; on lui teignit le corps en rouge, en noir et en blanc ; puis on le fit monter
    sur un ânon et on le promena par toute la ville
~ He had told the Askia, his friend, that the people were tired of him. The Askia let it slip before the whole court,
    and had to give the name.

@S 943 qada | politics | ~Gao
Askia Benkan is overthrown in the very village where he had been made king
“‘If you succeed you will be a Dendi-Fari; if not, you will be Mar Tomzo.’ By that he meant: ‘dismissed’.”
= Si tu réussis, tu seras un Dendi-Fâri ; sinon tu seras Mâr-Tomzo. Il entendait dire révoqué
~ Mar Tomzo went off to war with these words, put the courtiers who watched him in irons, and came back to depose the
    king. Ismail, the old Askia's son, was made king. At the singer's cry he bled, and said that it was because he had
    broken his oath on the Koran.

@S =1537 | politics | ~Timbuktu
‘I have not become a robber’: the fallen Askia eats only what his messenger gives him
“‘Everything in the boat belongs to you, take what you want of it.’ ‘It is mine no longer today,’ he answered; ‘I have
    not become a robber, a highwayman, and I ask you only for what belongs to you.’”
% of his flight in the spring of 1537
= Tout ce qui est dans l'embarcation t'appartient, prends-en ce que tu voudras.
= je ne suis pas devenu un voleur, un coupeur de route, et je ne te demande que de ce qui t'appartient
~ The boat came from Jenne full of good things, among them the kola nuts that he loved and had been without for two
    days. At the end of the night he reached the cadi's house in Timbuktu and found the son of the house reading law
    on the roof by moonlight. He ended his days, blind, in Mali's land.

@S =1538-03-02 | death | Gao
Askia Muhammad, the greatest king of Songhay, dies nine years after his son dethroned him
“On Saturday evening, the eve of the breaking of the fast of this year, Askia Muhammad died (God be merciful to him,
    forgive him and favour him with his grace!).”
% on the eve of the feast that ends Ramadan 944 (2 March 1538)
= Le samedi soir, veille de la rupture du jeûne (2 mars 1538) de cette année, Askia-El-Hâdj-Mohammed mourut
~ His son Ismail had brought him home from the island the year before. He had taken the throne in 1493.

@S =1539 | economy | Gao
So many captives come out of Gourma that a slave costs 300 cowries at Gao
“Bakabula, who had killed nine hundred of their horsemen, was killed in his turn with all the infidels he had with
    him; his camp was plundered, and the booty was such that a slave was then sold at Gao for 300 cowries.”
%~ of the reign of Askia Ismail (1537 to 1539)
= Bakaboula, qui leur avait tué neuf cents cavaliers, fut tué à son tour ainsi que tous les infidèles qu'il avait avec
    lui ; son camp fut pillé et le butin fut tel qu'un esclave à Kâgho se vendit alors 300 cauries.

@S =1540 | violence | Walata
Askia Ishaq pays a man thirty heifers to murder a rival, and has him killed on his way home
“He sent a Zaghrani to Walata to kill the Kormina-Fari Uthman, and promised for this murder thirty cows of which none
    should yet have calved.”
% of the beginning of his reign (from December 1539)
= il expédia un Zaghrâni à Biro pour tuer le Kormina-Fâri Otsmân et promit pour ce meurtre trente vaches dont aucune
    n'aurait encore vêlé
~ The murderer was paid to the last heifer first. Ishaq, says the chronicle, killed whomever he suspected of the
    slightest will to resist him.

@S 949 | religion | Djenné
No prayer in Jenne until the dung heap by the mosque is gone, orders Askia Ishaq
“‘Throw all this out!’ he cried. And the Friday prayer was not said before his servants had cleared away all this
    filth; afterwards it seemed that there had never been the least trace of it”
%~ of his march home from Ta'ba, about 1542
= Qu'on jette tout cela dehors! » s'écria-t-il. Et la prière du vendredi ne fut pas faite avant que ses serviteurs
    n'eussent enlevé toutes ces immondices
~ He then questioned the town's judge, and the man beside him answered every time, too fast. When the judge died the
    Askia needed no advice: “that short, fat, black schoolmaster” knew very well that he was a judge.

@S =1544 | politics | ~Wadan
A governor who sold free men is sold himself, and leaps into the well when a trader knows him
“‘Why do you sell free men? Are you not afraid that the same may happen to you in your turn?’ … ‘How could it be that
    I should be sold?’”
%~ without a date, of the reign of Askia Ishaq (1539 to 1549)
= Pourquoi vends-tu des hommes libres? ne crains-tu pas qu'à ton tour pareil sort ne t arrive?
= Comment se pourrait-il que je fusse vendu
~ The first to speak is the cadi of Timbuktu. The governor, Ali Kochiya, had wanted to murder the Askia and had to
    flee alone. Put in irons, he was watering a garden when an Arab who used to bring him horses looked at him hard
    and said his name. The land, printed as “Ouadaï”, is probably Wadan in the Sahara.

@S 952 | war | ~Niani
Songhay's soldiers use the king of Mali's palace as their latrine for seven days
“When the inhabitants of Mali came back into their town they were greatly surprised to see the state of the sultan's
    dwelling, and at the same time they were astonished at the great number of the people of Songhay, at their
    baseness and their stupidity.”
= quand ils entrèrent dans leur ville ils éprouvèrent une vive surprise en voyant dans quel état était la demeure du
    sultan
~ The order was given in the camp by Daoud, the Askia's brother. By the seventh day the huge palace was full. Which of
    Mali's seats the town was is not said.

@S =1546 | war | ~Dra
Asked for his salt mines, the Askia has 2,000 Tuareg plunder a Moroccan market, killing nobody
“The Ahmed who has listened to this advice can hardly be the present emperor of Morocco, and as for the Ishaq who will
    listen to it, that is not me; that Ishaq is still to be born.”
%~ without a date, of the reign of Askia Ishaq (1539 to 1549)
= quant à l' Ishâq qui l'écoutera ce n'est pas moi ; cet Ishâq-là est encore à naître
~ The Tuareg fell on the market of the Beni Asbih on the Draa as soon as it was set up, carried everything off and, as
    they had been told, killed nobody. The mines were those of Taghaza.

@S 955 ramadan 16 eve | death | Timbuktu
Mahmud, the cadi who judged Timbuktu for fifty years, dies
“There died … the sheikh of Islam, the father of blessings, the jurist, the cadi Mahmud ben Omar (God be merciful to
    him and, for his sake, kind to us in this world and the next!).”
= mourut, ainsi qu'il a été dit précédemment, le cheikh-el-islâm, le père des bénédictions, le jurisconsulte, le cadi
    Mahmoud-ben-'Omar
~ His son, forty-five years old, became cadi after him.

@S 956 | culture | ~Tindirma
A wizard calls up a rival's double in a tub of water and stabs it; the rival dies
“‘Bokar!’ … ‘Come to me.’ At once, by the almighty power of God, a being came out of the water whose looks and marks
    were those of Bokar. The scholar put irons on the feet of this being, pierced it with a lance and cried: ‘Go!’”
% as the reign of Askia Ishaq drew to its end (1549)
= sortit de l'eau un être dont l'aspect et signalement répondaient à ceux de Bokar. Le savant mit des fers aux pieds
    de cet être le perça d'une lance et s'écria : « Va-t'en! »
~ Daoud, who was to be the next Askia, had told the man that he feared the popular prince Bokar. Where it happened is
    not said; we put it at Tindirma, Daoud's seat.

@S 956 | economy | Timbuktu
Askia Ishaq dies, having squeezed 70,000 pieces of gold out of Timbuktu's merchants
“The agent charged with these exactions was Mahmud Yaza, brother of El-Amin Yaza; both had once been singers. This
    Mahmud went to and fro between Timbuktu and Gao without end.”
= L'agent chargé de ces exactions était MahmoudYaza, frère de El-Amin-Yaza, qui tous deux étaient d'anciens chanteurs.
    Ce Mahmoud faisait constamment la navette entre Tombouctou et Kâgho.
~ Each had to give what the agent asked for, and while the Askia lived no one dared to complain.

@S 956 safar 25 sun | ruler | Koukiya
Daoud becomes Askia of Songhay, and will reign for thirty-three years
“Daoud was proclaimed sovereign on Sunday, 25 of the month of Safar of the year just named, in the town of Koukiya.”
= Daoud fut proclamé souverain le dimanche*, 25 du mois de safar de l'année qui vient d'être indiquée (24 mars 1549),
    dans la ville de Koukiya
~ Songhay was at its richest under him.

@S =1549 | violence | ~Gao
Only one officer did his whole duty, says the new Askia, and has that very man killed
“This Mousa was a man gifted in the highest degree with daring, bravery and energy. So Askia Daoud looked for a way to
    rid himself of him by surprise.”
% of the first months of his reign
= Mousa, était un homme doué au plus haut degré d'audace, de bravoure et d'énergie. Aussi Askia-Daoud chercha-t-il le
    moyen de s'en débarrasser par surprise.
~ The officer had sent Daoud home from the old Askia's sickbed: “Who gave you the order to do this?” Daoud praised him
    for it before all the others, and set his own nephew on him, who threw the javelin.

@S =1550 | politics | Gao
The Askia says that God told him whom to appoint, and a courtier gives him the lie
“Does a prince need to dissemble? By God! It is not the Most High who put this choice into your mind; you made it by
    yourself.”
%~ without a date, of the first years of his reign
= Est-ce qu'un prince a besoin de dissimuler? Par Dieu! ce n'est pas le Très-Haut qui t'a suggéré ce choix, c'est de
    toi-même que tu l'as fait.
~ The man who said it had been promised the post. He strewed earth before the king, as custom asked, and went back to
    his place. When it fell vacant again he was given it.

@S 957 | culture | Gao
Askia Daoud brings singers home from the west and gives them a quarter of their own in Gao
“There he made war on the Fondoko Djadji Toumane, and from this expedition brought back singers and a great number of
    singing women, called Mabi; he settled them at Gao in a quarter of their own”
% “at the end of the year 957” (end of 1550)
= ramena de cette expédition des chanteurs et un grand nombre de chanteuses dites Mdbi il les installa à Kâgho dans un
    quartier spécial

@S 958 | epidemic | ~Tindirma
A sickness kills very many people in the district of Korzo
“It was during that year that in the district of Korzo there was an epidemic that claimed a very great number of
    victims.”
= ce fut durant cette année-là qu'eut lieu, dans le district de Korzo, une maladie épidémique^ qui fit un très grand
    nombre de victimes
~ The Askia had just come back to Tindirma. Where Korzo lay is not said.

@S 960 | treaty | ~Kebbi
Songhay and Kebbi make peace
“In the year 959 a conflict broke out between Askia Daoud and Kanta, sultan of Lika; a treaty of peace ended it in
    960.”
= un conflit éclata entre Askia-Daoud et Kanta, sultan de Lîka; un traité de paix y mit fin en 960
~ Lika, or Leka, was a seat of the kings of Kebbi, which had broken away from Songhay in 1516.

@S 961 | battle | ~Katsina
24 Songhay horsemen fight 400 of Katsina, who heal the nine wounded and send them home
“Such men, gifted with such great valour and such courage, do not deserve to die.”
= De pareils hommes, doués d'une si grande vaillance et d'un tel courage, ne méritent point de mourir.
~ Fifteen had fallen, their leader among them. The people of Katsina, says the chronicle, always spoke of them as a
    model.

@S 963 | war | ~Bussa
Askia Daoud lays Bussa waste, and many people drown in the river there
“Askia Daoud led an expedition against Bousa, which he ruined completely; a great number of people perished in the
    waters at this place.”
= Askia-Daoud dirigea une expédition contre Bousa qu'il ruina complètement; un grand nombre de personnes périront dans
    les eaux en cet endroit

@S 964 | violence | Taghaza
The Sultan of Morocco has Songhay's governor and Tuareg salt carriers killed at Taghaza
“He had been killed by the Filali Ez-Zobeiri … on the order of Mulay Muhammad ech-Cheikh the Great, sultan of
    Marrakesh. At the same time as he, Tuareg who were carrying salt had been slaughtered”
= sur l'ordre de Moulay Mohammed- Ech-Cheikh-El-Kebîr'*, sultan de Merrâkech. En même temps que lui on avait massacré
    des Touareg qui transportaient du sel
~ The Tuareg who got away told the Askia that they did not mean to stop carrying salt. They knew of another bed,
    “Taghaza of the gazelles”, and began to dig there in that very year.

@S 966 | politics | ~Niani
The Askia marries a princess of Mali, who brings even her cooking pots in gold
“All the things of her household were of gold: dishes, jugs, mortar, pestle and so on. She stayed in Songhay to the
    end of her days and died in that country.”
= Tous les ustensiles de son ménage étaient en or : plats, cruches, mortier, pilon, etc. Elle resta au Songhaï jusqu'à
    la fin de ses jours et mourut dans ce pays.
~ Nara was the daughter of the sultan of Mali, whose general Askia Daoud had just beaten.

@S 966 | politics | Djenné
Scolded over the Bambara, Jenne's governor answers the Askia with his own father's words
“He who will not keep from making expeditions into the Hadjar and into the forest of Koubo has no other aim than to
    thin out his troops or to destroy them.”
% of the summer of 1559
= Celui-là qui ne s'abstiendra « pas de faire des expéditions dans le Hadjar ^ et dans la forêt « de Koubo, c'est
    qu'il n'a d'autre dessein que de décimer a ses troupes ou de les anéantir
~ The governor had once been the runner who girded the old Askia's horse. The Askia had laid his hand on his head in
    anger: “We set you over a district and you do not watch over it; the Bambara are here now in very great number.”

@S 968 ramadan 9 | death | ~Kebbi
Kanta of Kebbi, whom Songhay never beat, dies
“The sultan of Liki, Muhammad Kanta, died in this year, on the 9th of the month of Ramadan; his successor was his son
    Ahmed”
= Mohammed-Kanta, mourut cette année-là, le 9 du mois de ramadan (25 mai 1561) ; il eut pour successeur son fils Ahmed
~ Other books put the death of the first Kanta decades earlier; this may be a son or grandson who bore the same title.

@S 969 | war | ~Yatenga
The king of the Mossi leaves his land with his whole army before Askia Daoud
“Askia Daoud … for the second time made an expedition against the Mossi, whose chief left the country with all his
    troops.”
= pour la seconde fois fit une expédition contre le Mossi dont le chef abandonna le pays avec toutes ses troupes

@S 971 | war | ~Hombori
A Songhay army marches through the desert, and only its general knows where to
“What! It is you who want to unveil the secrets of the prince! I will never give way to the arrogance that you all
    show.”
% of the months before the troops came home to Gao in July or August 1564
= c'est toi qui veux dévoiler les secrets du prince! Jamais je ne céderai devant l'arrogance que vous manifestez tous.
~ The general had not even told the Askia's own son. They came down from the mountain on Bani, who had not thought it
    possible at that time of year, and he fell with all his men. Where he lived is not said; we put it at Hombori.

@S 977 rajab 15 | culture | Timbuktu
The great mosque of Timbuktu is torn down and built anew
“The pulling down of the old walls was finished on Sunday, the 15th of the month of Dhu 'l-Hijja, and the work of
    rebuilding began on Tuesday, the 17th of the same month.”
% of the work begun on 15 Rajab 977 (24 December 1569) and finished in the next year
= Mja (21 mai 1570) et les travaux de réédification
~ The cadi El-Aqib paid for it. This is the Djinguereber mosque, whose clay still stands. The Askia, passing through,
    gave all he had on him, and sent four thousand beams from Gao: “What is left to do, I take upon myself.”

@S 978 | war | ~El-Hamdiya
Askia Daoud marches against the Arabs of the west with 24,000 Tuareg
“The size of the contingent that each of them was bound to supply when the prince called on them to take part in an
    expedition was fixed at 12,000 men.”
= Le chiffre du contingent que chacun d'eux était tenu de fournir lorsque le prince les appelait à prendre part à une
    expédition était fixé à 12.000 hommes.
~ The two Tuareg sultans rode with him; one of them was his son-in-law. The land, El-Hamdiya, lay at the western end
    of the empire; we do not know exactly where.

@S 985 shaban 25 | other | Timbuktu
The great comet of 1577 is seen at Timbuktu
“A comet appeared on Thursday evening, the twenty-fifth night of the month of Sha'ban”
= une comète apparut le jeudi soir, vingt-cinquième nuit du mois de cha'aban (7 novembre 1 577)
~ That was six days before Tycho Brahe first saw it on his island in Denmark.

@S =1578 | economy | Taghaza
Morocco's new Sultan asks for a year of the Askia's salt mines and sends 10,000 pieces of gold
“Askia Daoud was quite surprised by this mark of attention and by this generosity, and it was the cause of the
    friendship that joined the two princes.”
%~ of the time after Ahmad al-Mansur came to the throne (in August 1578)
= Askia-Daoud fut tout surpris de cette marque d'attention et de cette générosité, et cela fut la cause de l'amitié
    qui unit les deux princes.
~ When Daoud died the Sultan wore mourning and received his court's condolences. Eight years later he sent an army to
    take the salt mines, and in 1591 all of Songhay.

@S 986 muharram 12 | culture | Timbuktu
Work starts on the mosque of Sankore, where Timbuktu's scholars teach
“On Thursday, the 12th of the month of Muharram of the year 986, the cadi El-Aqib began the work of restoring the
    mosque of Sankore.”
= le cadi El-'Aqib commença les travaux de restauration de la mosquée de Sankoré
~ It was the fourth of the town's mosques that he restored.

@S 986 | war | ~Bandiagara
‘Wicked slave is what you should call me’: a general will not storm the mountain cliffs
“‘O runaway slave, so you are afraid of nobody!’ ‘You are mistaken in your choice of words,’ replied Yasi, ‘wicked
    slave is what you should call me. Well, yes, so I am.’”
% of about the winter of 1578 to 1579
= Tu te trompes dans le choix des épithètes, réphqua Yâsî, c'est méchant esclave qu'il fautme dire ; eh! bien, oui, il
    en est effectivement ainsi.
~ The Askia had charged him not to put the men in danger; the Askia's son wanted to climb. The people of “Mount Domma”
    had withstood Sonni Ali and Askia Muhammad too. We put it at the cliffs of Bandiagara.

@S 990 | epidemic | Timbuktu
A terrible plague kills very many people at Timbuktu
“It was in the year 990 that there was at Timbuktu a terrible plague, which killed a great number of persons.”
= qu'eut lieu à Tombouctou une terrible peste qui fit périr un grand nombre de personnes

@S 990 | war | ~Masina
Robbers from Masina plunder one of the Askia's boats, and his son takes revenge on the innocent
“He laid the country waste in a terrible way, putting to death a number of eminent scholars and holy men who, after
    their death, worked astonishing wonders.”
% of the first half of 1582
= il ravagea le pays d'une manière terrible, faisant périr nom bre de lettrés distingués et de saints personnages qui,
    après leur mort, occasionnèrent d'étonnants prodiges
~ No boat of the Askia had ever been attacked before. Daoud heard of the campaign only afterwards. He “completely
    disapproved of his conduct”, and died soon after.

@S 990 rajab | death | ~Tondibi
Askia Daoud dies on his farm at Tondibi and is brought home to Gao by boat
“His children, all grown up, were on this estate at the moment of his death. His body, made ready for the funeral, was
    carried to Gao in a boat”
= Ses enfants, tous grands, étaient dans cette propriété au moment de sa mort. Son corps, paré pour les funérailles,
    fut transporté dans une embarcation jusqu'à Kâgho
~ Nine years later the empire was lost in a battle at the same place.

@S 990 rajab | ruler | Gao
El-Hadj becomes Askia; only fate, he says, forces him to sit on the throne
“If fate did not force me to sit on this throne today, I should never have sat on it.”
% of the summer of 1582
= Si le sort ne me contraignait pas de m'asseoir sur ce trône aujourd'hui, jamais je ne m'y serais assis.
~ He was the bravest of Daoud's many sons, but had sores that kept him from riding to war, and he never led a
    campaign.

@S 991 rajab 11 sun | death | Timbuktu
El-Aqib, the cadi who rebuilt the mosques of Timbuktu, dies
“He had made fairness reign in his whole country, to such a point that in no other land was he known to have a rival
    in this.”
= 11 avait fait régner l'équité dans tout son pays à un tel point que, dans aucune autre contrée, on ne lui connut
    d'émulé sous ce rapport

@S 992 rabi1 | revolt | Gao
A prince enters Gao in armour, with trumpets and drums, and is handed over by his own brothers
“He arrived at Gao … he had put on a coat of mail and had trumpets, kettle drummers and so on go before him. Askia
    El-Hadj was greatly frightened when he heard this noise, for he was ill and unable to act.”
= il avait revêtu une cuirasse et se faisait précéder par des trompettes, des timbaliers, etc. Askia-El-Hàdj fut fort
    effrayé en entendant ce bruit, car il était malade et incapable d'agir.
~ The Askia, a judge of horses, looked at the rebel's mount: “My brother El-Hadi only dared to revolt because he had
    this horse.” Then he had it led to his own stables.

@S 993 muharram 29 | politics | Timbuktu
Warned that an ignorant man will judge if he refuses, a scholar weeps and becomes cadi
“When he read this letter Abu Hafs began to weep, and decided to accept the office of cadi”
% of the last day of Muharram 993 (about 1 February 1585)
= En lisant cette lettre, Abou-Hafs se mit à pleurer et se décida à accepter les fonctions de cadi
~ He had refused two or three times, and the town had been without a cadi for a year and a half. The letter told him
    that he would answer before God for every sentence an ignorant judge gave. He was Omar, the last of the three sons
    of the great Mahmud in this office.

@S =1585 | war | ~Wadan
An army of 20,000 that Morocco sent against the Niger towns melts away from hunger and thirst
“This news caused the greatest fright among the people; but soon God thinned out this army, which, tried by hunger and
    thirst, scattered in all directions.”
%~ without a date, of the years before 1586
= Cette nouvelle causa le plus grand effroi parmi la population ; mais bientôt Dieu décima cette armée qui, éprouvée
    parla faim et la soif, s'éparpilla de tous côtés.
~ It had been sent toward Wadan, to take every town on the river as far as Timbuktu. Shortly before, a Moroccan
    embassy had brought fine presents to Gao, but was really there to spy, says the chronicle; it got twice as much in
    return, eighty eunuchs among it.

@S 994 shawwal | economy | Taghaza
Songhay forbids anybody to fetch salt from Taghaza, and men dig for it elsewhere
“It was made known that nobody was to go to Taghaza, and that whoever should go there would risk losing all his
    goods.”
= on fit savoir que personne ne devait aller à Teghâzza et que quiconque s'y rendrait s'exposerait à perdre tous ses
    biens
~ Two hundred Moroccan soldiers had come to seize the place and found it empty. Salt was then found at Taoudenni,
    which has supplied Timbuktu ever since.

@S 995 muharram 4 | revolt | Gao
Askia El-Hadj is deposed by his brothers and dies a few days later
“A few days after this Askia El-Hadj died, after he had held the sovereign power for four years and five months.”
= Peu de jours après cela, Askia-El-Hâdj mourait, après avoir
= exercé l'autorité souveraine pendant quatre ans et cinq mois
~ They fetched his brother Mohammed Bano to be king. In prison another brother cried: “It is the greatest fool of
    those our father begot who has been made sultan. El-Hadj put none of his brothers to death.” The new king had him
    killed.

@S 996 rabi2 7 eve | violence | ~Kabara
The harbour master of Timbuktu's port is killed as a tyrant, and civil war begins in Songhay
“By this event, which took place at Kabara on Saturday evening … God delivered the Muslims from the exactions of this
    man.”
= Dieu délivra les musulmans des exactions de cet homme
~ The killer, a son of Askia Daoud, took everything in the house, called his brother Salah to the throne, killed him
    too when he wanted his share, and marched on Gao with the whole west of the empire.

@S 996 jumada1 12 sat | death | ~Gao
Askia Mohammed Bano dies in armour in the noon heat, on his way to meet the rebels
“According to another account Mohammed Bano died of his stoutness, for he was extremely fat. Now it was exceedingly
    hot on that day, and he had set out in an iron breastplate.”
= Selon une autre version, Mohammed-Bâno aurait succombé à l'obésité, car il était extrêmement gras. Or il faisait une
    chaleur excessive ce jour-là et il s'était mis en route revêtu d'une cuirasse de fer.
~ Others said that it was rage: his lower lip was bitten through. His whole reign, says the chronicle, was nothing but
    calamity and famine.

@S 996 jumada1 13 sun | ruler | Gao
Ishaq II becomes the last Askia of a free Songhay
“On the day after this, Sunday … Askia Ishaq, son of Askia Daoud, was proclaimed sultan.”
% of the day after his brother's death (Sunday, 10 April 1588)
= le dimanche, 13 de djomada P' de Tannée 996(18 avril 1588), Askia-Ishâq, fils de AskiaDaond, fut proclamé sultan
~ Timbuktu backed the rebel: it locked up the new Askia's messenger and beat drums on the roofs.

@S 996 jumada1 18 fri | battle | ~Gao
Askia Ishaq II beats the western army near Gao, and his horsemen come down on it like locusts
“Then came the troop of the Tuareg, then all the Askia's cavalry, and all of them fell upon the camp like a cloud of
    locusts.”
= Alors arriva le corps des Touareg, puis toute la cavalerie de l'Askia, et tous fondirent sur le camp comme une nuée
    de sauterelles.
~ A young nephew's javelin glanced off the rebel's helmet. “What, my son, you throw the iron at me?” “None of us, if
    the Askia had given him the post you hold, would have done otherwise than fill it faithfully.” The words, says the
    chronicle, broke his heart. Many who had fought for him were later whipped to death.

@S =1588 | violence | Gao
A slanderer outlawed by the crier flees into the mosque and wants his pardon cried out too
“‘Since it has been publicly announced that I was outside the law, I ask that it be made known in the same way that I
    have been pardoned.’ … At these words the Askia could not help bursting out laughing”
% of the punishments after the battle of April 1588
= Puisqu'on a annoncé publiquement que j étais hors la loi, je demande qu'on fasse savoir de la même façon que j'ai
    obtenu mon pardon.
= A ces mots, l'Askia ne put s'empêcher de partir d'un grand éclat de rire
~ Of this thin man, Said Mara, the Askia said that he could be seated at his ease on the tip of a stick, but that if
    he stung a stone with his tongue he would go through it. Another who had joined the revolt was sewn into an ox
    hide and buried alive.

@S 998 safar | politics | Gao
Morocco claims the salt of Taghaza, and the Askia answers with javelins and two iron shoes
“He answered in violent and insulting words, and together with his answer sent javelins and two iron shoes.”
% of the letters that reached Gao in December 1589 or January 1590
= il répondit en termes violents et injurieux et envoya en même temps que sa réponse des javelots et deux chaussures
    de fer
~ The writer of the chronicle saw the Sultan's letter himself. A man banished to the salt mines had escaped to
    Marrakesh and told the Sultan how weak Songhay was.

@S =1400 | founding | ~Masina
Maghan quarrels with his brother the king over a widow, rides off, and founds Masina
“The next day they went on their way, driving the oxen before them, and so came to a hill called Masina, in the
    territory of the Baghena-Fari.”
%~ without a date in the chronicle; others put it at about 1400
= Le lendemain, ils poursuivirent leur marche, chassant devant eux les bœufs et arrivèrent ainsi à une colline appelée
    Mâsina et située sur le territoire du Bâghena-Fâri
~ He had two or five horsemen with him and some men on foot; the oxen were strays that had stopped at their fire.
    Fulani came to join him from all sides, and his house ruled Masina for four hundred years.

@S =1590 | disaster | ~Azrou
Snow on the road from Fez costs many of the Sultan of Morocco's men their hands and feet
“The snow was so plentiful during this journey that he nearly perished on the way; a great number of his people lost
    their hands or their feet from the cold”
% of the winter of 1589 to 1590
= La neige fut si abondante au cours de ce voyage
~ He was on the way home to Marrakesh, where he decided on the war against Songhay.

@S 999 muharram | war | Marrakesh
3,000 soldiers with muskets leave Marrakesh to conquer the land of gold beyond the Sahara
“3,000 men at arms, horsemen as well as foot, accompanied by double the number of followers of every kind, workmen of
    various crafts, physicians and so on. The pasha Djouder was put at the head of this expedition”
= 000 hommes d'armes, tant cavaliers que fantassins, accompagnés d'un nombre double de suivants de toute sorte,
    ouvriers de divers genres, médecins, etc
~ Djouder “was short and had blue eyes”. He was a Spaniard by birth, and many of his men were Andalusians and converts
    from Europe. The march took four months.

@S 999 muharram 2 wed | culture | Timbuktu
On the day the army leaves Marrakesh, a scholar of Timbuktu foretells it to his pupils
“By God! By God! By God! You will hear this year a thing that you have never heard, and see what you have never seen.”
= vous allez entendre cette année une chose que vous n'avez jamais entendue, et voir ce que vous n'avez jamais vu
~ His pupils told it afterwards of Abu Zayd Abd ar-Rahman, who had the second sight.

@S 999 jumada1 17 tue | battle | ~Tondibi
At Tondibi the Askia's footmen sit down on their shields and wait to be killed
“When the army was beaten they threw their shields on the ground and squatted on these seats, awaiting the arrival of
    Djouder's troops, who slaughtered them in this posture without their making any resistance, and that because they
    were not to flee in case of a rout.”
= ils jetèrent leurs boucliers sur le sol et s'accroupirent sur ces sortes de sièges, attendant l'arrivée des troupes
    de Djouber qui les massacrèrent dans cette attitude
~ The chronicle gives the Askia 12,500 horsemen and 30,000 on foot, beaten “in the twinkling of an eye”. The soldiers
    took the gold bracelets from the arms of the dead.

@S 999 jumada1 | disaster | ~Gao
Fleeing Gao, crowds push into the boats, and many people drown in the Niger
“It was amid cries and shouting that they began with great trouble to cross the River in boats. In the crush that
    followed many people fell into the River and perished there”
% of the days after the battle of Tondibi
= Dans la bousculade qui se produisit beaucoup de gens tombèrent dans le Fleuve et y périrent
~ The Askia had sent word to the people of Gao and Timbuktu to leave their towns and cross to the other bank.

@S 999 jumada2 | politics | Gao
The conquerors find Gao empty, and the Askia's palace poorer than a donkey driver's house
“The house of the head of the donkey drivers in Morocco was worth more than the palace of the Askia that he had
    visited.”
% of the pasha's report from Gao, spring 1591
= que la maison du chef des âniers au Maroc valait mieux que le palais de l'Askia qu'il avait visité
~ Only an old preacher, students and merchants had stayed. The Askia offered 100,000 pieces of gold and a thousand
    slaves if the army would go home. For passing this on, Djouder lost his command.

@S 999 shaban 6 thu | politics | Timbuktu
The Moroccans clear the richest quarter of Timbuktu to build their fortress there
“They went through the town in every direction and saw that the most thriving quarter was that of the people of
    Ghadames. So they chose it to set up the casbah, whose building they began after having driven a number of persons
    of the quarter from their houses.”
= ils parcoururent la ville dans tous les sens et reconnurent que le quartier le plus florissant était celui des
    Ghadamésiens
~ The cadi was given a scarlet cloak. “Sensible people foresaw nothing good from all this.”

@S =1591 | violence | ~Djenné
‘Everything changed at that moment’: the empire falls, and robbery spreads along the Niger
“Everything changed at that moment: danger took the place of security, misery that of wealth; trouble, disasters and
    violence followed upon peace. Everywhere people devoured one another”
% of the year of the conquest
= le trouble, les calamités et la violence succédèrent à la tranquillité. Partout les gens s' entre-dé vorèrent
~ Until then, says the chronicle, the Askias' orders had been obeyed from Dendi to Taghaza. The country round Jenne
    suffered worst, from Bambara raiders.

@S 999 shawwal 26 fri | politics | Timbuktu
A new pasha comes with an officer's death sentence, but the pardon has got there first
“This second letter, with the pardon, was written, and it reached the caid Ahmed ben el-Haddad before the first.”
= Cette seconde lettre contenant le pardon fut écrite et elle parvint au caïd Ahmed-ben-El-Haddâd avant la première
~ His crime was to have spoken of peace. He gave a dinner, and that evening his guests stood between him and the
    pasha. Djouder was dismissed.

@S 999 qada 3 fri | invention | Timbuktu
Every ferry is gone, so the pasha builds a boat out of Timbuktu's trees and house doors
“The great trees that stood within the city were cut down and made into planks, then all the great leaves of the doors
    of the houses were torn off, and by putting the whole together they built two boats.”
= On coupa donc les grands arbres qui se trouvaient dans l'enceinte de la cité, on les transforma en planches, puis on
    arracha tous les grands vantaux
~ The harbour master had taken the boats away when he fled. The first was launched on this day, the second two weeks
    later.

@S 999 hijja 21 thu | battle | Timbuktu
Timbuktu's old governor swears to storm the casbah and is shot under its walls
“People of Timbuktu, this head is that of a governor of your town. Whoever of you does not keep quiet will suffer the
    same fate as this governor.”
= cette tête est celle d'un mondzo de votre ville. Quiconque d'entre vous ne se tiendra pas tranquille subira un sort
    pareil à celui de ce mondzo
~ He had sworn to go in by the gate of Kabara and out by the gate of the market. His head was carried round on a pole
    with a crier behind it. After that the soldiers struck at anyone they met, and the town rose.

@S 999 hijja 25 mon | battle | ~Bamba
The Askia is beaten a second time, near Bamba on the Niger
“The two enemies met at Banba, on Monday, 25 of the aforesaid month, and the battle was joined near the hill of
    Zenzen. Beaten again by the pasha Mahmud, Askia Ishaq fled in complete rout.”
= Les deux adversaires se rencontrèrent à Banba, le lundi, 25 du mois précité (14 octobre 1591), et la bataille
    s'engagea près de la colline de Zenzen

@S 1000 muharram 14 fri | violence | Timbuktu
Tuareg come to help the besieged garrison and set Timbuktu on fire
“These Tuareg set the town on fire on Friday, the 14th of the month named above, and they began again the next day. It
    was a terrible day for the inhabitants of Timbuktu.”
= Ces Touareg mirent le feu à la ville, le vendredi, 14 du mois ci-dessus indiqué, et ils recommencèrent le lendemain
~ The cadi had only wanted to have it cried that people should be on their guard. His usher, “the greatest rogue of
    that time”, made it a call to fight. The Tuareg chief had been brought up in the cadi's house; the cadi cursed
    him, and in 1597 he was killed in his tent by the least of his enemies.

@S 1000 rabi1 12 | treaty | Timbuktu
On the night of the Prophet's birthday the Moroccans make peace with the people of Timbuktu
“It was a great joy for everybody. All those who had fled the town came back to it”
= Ce fut une grande joie pour tout le monde. Tous ceux qui avaient fui la ville y rentrèrent
~ The officer sent to do it had orders to settle things “even if he had to kill them to the last man”. He was clever,
    and did it without. Then he fell on the Zaghrani, who had helped the rising, and sold their women and children at
    Timbuktu for 200 to 400 cowries each.

@S =1592 | politics | ~Fada N'gourma
Askia Ishaq II and his chiefs part in tears; the people he flees to kill him
“The prince asked their pardon and they for their part begged his mercy; then he began to weep and all burst into
    tears. It was the last meeting that he had with them.”
% of the first months of 1592
= Le prince leur demanda pardon et eux de leur côté implorèrent sa clémence, puis il se mit à pleurer et tous
    fondirent en larmes.
~ They had just taken from him all the signs of kingship and made his brother Askia. He went to the Gourma, against
    whom he had led an army the year before.

@S =1592 | violence | Gao
Asked to dinner by the pasha, the new Askia and his men are seized and crushed under a wall
“Hardly had they begun to eat when the prince was seized, and those who had gone with him into the tent of the pasha
    Mahmud”
% of the first months of 1592
= A peine avait-on commencé de manger qu'on se saisit du prince et de ceux qui avaient pénétré avec lu
~ They had come to swear loyalty and had even sent the hungry army grain. Eighteen of them were locked in a room of
    the palace at Gao, which was then pulled down on them. One prince, with twelve sabre wounds, swam the Niger and
    got away.

@S =1592 | politics | Timbuktu
Called a traitor, the Askia's old secretary calls God to witness that he was deceived himself
“He alone was a traitor, and he betrayed me at the same time as he betrayed Mohammed Kagho. Soon we shall all find
    ourselves in the presence of God most high, and at that meeting the truth will come to light.”
%~ told later of the secretary, who had gone to live at Timbuktu
= Lui seul a été un traître et il m'a trahi en même temps qu'il trahissait Mohammed-Kâgho. Bientôt nous nous
    retrouverons tous en présence du Dieu très-haut
~ He had advised the Askia to trust the pasha's oath.

@S =1592 | disaster | ~Koukiya
The conquering army is so hungry that it eats its pack animals
“At this moment want made itself felt in the army of the pasha, and it came to eating the beasts of burden.”
% of the first months of 1592
= A ce moment la disette se fit sentir dans l'armée du pacha et l'on en vint à manger les bêtes de somme
~ The new Askia had all the millet cut that was ripe on the Hausa side and sent it to them. He was seized soon after.

@S =1593 | battle | ~Dendi
After a battle in Dendi the pasha has the belts of his own dead untied: they are full of gold
“All these belts were full of minted dinars, every one of which the pasha Mahmud took for himself.”
% of the two years' war in Dendi (1592 to 1593)
= Toutes ces ceintures étaient pleines de dinars frappés* que le pacha Mahmoud s'appropria en totalité
~ The chronicler had it from “someone in whom I have every confidence”. The war went badly. The water gave the men
    dysentery, all the horses died, and Askia Nuh was never beaten there.

@S =1592 | politics | Djenné
The cadi of Jenne is walled into a house and gets his food through a skylight
“They then shut him up as a punishment in a house whose door was stopped up, leaving no other opening than a skylight,
    through which water and food were passed to the prisoner.”
% of the first months of 1592
= dont on boucha la porte, ne laissant d'autre ouverture qu'une lucarne par laquelle on passait au prisonnier l'eau et
    la nourriture
~ The charge was false, says the chronicle. Rebels broke the house down soon after and let him go. He had read the
    Quran by day and night, and people told a miracle of him.

@S =1592 | revolt | Djenné
Rebels ride up to Jenne's mosque and swear that no one shall pray until there is an Askia again
“They came on horseback before the door, their weapons in their hands, swearing that nobody should pray until an Askia
    had been proclaimed”
% of a Friday in the first months of 1592
= ils se présentèrent à cheval devant la porte, leurs armes à la main et jurant que personne ne prierait tant qu'on
    n'aurait pas proclamé un askia
~ It lasted till sunset. Then the elders said: wait until we hear who has won, the pasha or the Askia. They had sworn
    on the Quran, to be let into the town, that they only came to submit to Morocco.

@S =1592 | battle | ~Djenné
A javelin splits the Moroccan commander's boat end to end, and the crew mends it in mid-river
“The boat split from prow to stern, but in the twinkling of an eye the boatmen, while staying on the River, repaired
    this damage and kept the vessel balanced.”
% of the pursuit of the rebels of Jenne, 1592
= l'embarcation se fendit de proue en poupe, mais, en un clin d'oeil, les mariniers, tout en restant sur le Fleuve,
    réparèrent cette avarie
~ That was at Tira. The rebels were beaten there. Boats on the Niger were sewn together from planks.

@S =1592 | violence | ~Ras el-Ma
Tuareg kill the whole garrison of 71 in the new fort at Ras el-Ma
“On their arrival at Ras el-Ma the Tuareg had killed Ben Daoud and all the soldiers he had with him, who had built the
    casbah that was in this place.”
% of 1592
= les Touareg avaient tué Ben-Daoud et tous les soldats qu'il avait avec lui et qui avaient construit la casbah qui se
    trouvait en cet endroit

@S =1592 | battle | ~Timbuktu
Timbuktu has one horse left when 500 spare ones come out of the desert just in time
“There was then at Timbuktu only a single horse, it was his. So he was in great anguish when he received the news that
    the caid Ali er-Rachedi had arrived … at a day's march from Timbuktu.”
% of 1592
= Il n'y avait alors à Tombouctou qu'un seul cheval, c'était le sien
~ The new force had 1,500 men on foot, 500 horsemen and 500 horses without riders. In the battle the Tuareg chief
    struck at the commander; a soldier put his shield between them, and the sword cut through the shield and one of
    his fingers.

@S 1001 muharram 9 thu | violence | Timbuktu
Two men of the Prophet's family are mutilated in the market, and a red dust darkens the sky
“Right after this execution the sky had suddenly darkened, and a red dust had filled the air.”
= Aussitôt après cette exécution le ciel s'était tout à coup obscurci et une poussière rouge avait envahi l'atmosphère
~ The pasha had ordered their death from Dendi. The hangman's hand, says the chronicle, stayed withered until he died.

@S =1593 | violence | ~Ras el-Ma
The pasha avenges the garrison on the desert Sanhaja and kills nearly all of them
“The pasha then suddenly attacked the Sanhaja and made such a carnage of them that everybody imagined that not a
    single Sanhaja was left in this whole country.”
% of the time before October 1593
= fit un tel carnage que tout le monde s'imagina qu'il ne restait plus dans toute cette contrée un seul Senhadji

@S 1002 muharram | violence | Timbuktu
All houses but the scholars' will be searched, says the crier; Timbuktu hides its goods there
“At this announcement the whole population hastened to carry all its wealth to the houses of the jurists to leave it
    there in trust.”
% of the days before 18 October 1593
= la population entière se hâta de transporter toutes ses richesses dans les maisons des jurisconsultes pour les y
    mettre en dépôt
~ That was the real aim of the measure, says the chronicle. A few days later the pasha seized the scholars and took
    everything out of their houses.

@S 1002 muharram 24 wed | violence | Timbuktu
Timbuktu's scholars are shut in the Sankore mosque and arrested; fourteen prisoners are killed
“When everybody was gathered in the mosque the doors were closed, then all present were made to leave except for the
    jurists, their friends and their followers.”
= quand tout le monde fut réuni dans la mosquée, on ferma les portes, puis on fit sortir tous les assistants à
    l'exception des jurisconsultes, de leurs amis et de leurs suivants
~ They had been called to swear loyalty. On the way to the casbah one man seized a soldier's sword, and the guards cut
    down his group: scholars, a cobbler, two tailors. The famous writer Ahmad Baba was among those arrested. Of all
    the riches found in the houses the Sultan was sent 100,000 pieces of gold.

@S =1593 | battle | ~Dendi
A besieged Moroccan fort in Dendi is saved by boat, through a hole broken in its river wall
“With his boats he went in by way of the River as far as behind the casbah, whose walls were pulled down on that side,
    which let a boat come close.”
% of the end of 1593
= Avec ses embarcations il pénétra par la voie du Fleuve jusque derrière la casbah dont on démolit les murs de ce
    côté, ce qui permit à une embarcation de s'approcher
~ This was the fort of Kolen, whose place we do not know. Its commander became pasha, and years later knew the boatman
    again.

@S =1593 | politics | Taghaza
‘Mulay Ahmed has deceived me and has deceived you’: a pardon meets the news of the arrests
“Mulay Ahmed has deceived me and has deceived you.”
% of the autumn of 1593
= Maulay Ahmed m'a trompé et vous a trompés.
~ Envoys of Timbuktu's cadi had been guests at the Sultan's court for a year and were bringing home a letter of
    pardon. All the while he had given secret orders to seize the scholars. The officer who travelled with them
    learned it at Taghaza and told one of them to flee.

@S 1002 safar | politics | Timbuktu
A Christian prince's son comes to Timbuktu as a Moroccan officer, enriched by his own ransom
“All this belongs to you, it is your lawful property.”
= Tout ceci t'appartient, c'est ta propriété légitime.
~ He had fled to the Sultan of Morocco from his brothers, who were jealous of his mother, their father's favourite,
    and had turned Muslim. When his father sent great sums to buy him back, the Sultan handed him the money. The
    chronicle does not say which prince.

@S 1002 jumada2 25 sat | violence | Timbuktu
The scholars of Timbuktu and their families are led off in chains across the Sahara
“They left, then, forming a numerous troop in which fathers, children, grandsons, men and women were heaped together
    pell-mell.”
= formant une troupe nombreuse où figuraient pères, enfants, petitsfils, hommes et femmes entassés pêle-mêle
~ On the way an officer kicked a holy man who was washing for prayer, to make him mount. The holy man finished
    washing. A little later the officer's camel threw him, and he broke his back.

@S 1002 ramadan 1 | politics | Marrakesh
Brought to Marrakesh in chains, the cadi of Timbuktu curses the city
“O my God! As they have tormented us and driven us out of our country, torment them in your turn, and make them have
    to leave their homeland!”
= ainsi qu'ils nous ont tourmentés et fait sortir de notre pays, tourmente-les à ton tour et fais qu'ils soient
    obligés de quitter leur patrie!
~ Nine years later came plague and civil war, and the chronicle sees the curse fulfilled.

@S =1594 | culture | Marrakesh
A Christian captive who never smiled bursts out laughing at Timbuktu's veiled scholars
“How should I not rejoice, … now that our hopes about this city are going to be fulfilled? For we know from our
    chronicles that Marrakesh will be ruined when the veiled men enter it.”
% of the day the scholars came to Marrakesh
= nous savons par nos chroniques que Merrâkech sera ruiné lorsque

@S =1594 | politics | Timbuktu
‘The Sultan? Here he is!’ says the pasha of Timbuktu, and draws his sword
“If anyone declared in his presence that he wished to serve the Sultan, he at once drew his sword partly out of its
    sheath, saying: ‘The Sultan, here he is!’”
% of what the Sultan was told in 1594
= il tirait aussitôt son sabre en partie du fourreau en disant : « Le sultan, le voici ! »
~ “What,” cried the Sultan, “I should owe my victories in the Sudan only to the sword of this wretch!” He sent a man
    to put him to death in disgrace.

@S =1595 | economy | ~Dra
20,000 pieces of Timbuktu's gold are found buried in a garden in Morocco
“It was only then that the gold was discovered which he had stolen and buried.”
%~ after the thief had died in prison; without a date
= ce fut alors seulement que l'on découvrit l'or qu'il avait volé et enfoui
~ The treasurer of Timbuktu had put it in his own garden on the Draa and blamed the pasha for all the losses.

@S =1595 | battle | ~Hombori
His killer on the way, the pasha climbs a cliff at night into the arrows of its people
“Toward the end of the night the pasha set out to meet the heathens, taking with him forty Moroccan soldiers and ten
    mulattoes of the inhabitants of Timbuktu. The rest of the army knew nothing of this departure”
% of the turn of the year 1594 to 1595
= Vers la fin de la nuit, le pacha partit à la rencontre des païens, emmenant avec lui quarante soldats marocains et
    dix mulâtres des habitants de Tombouctou
~ The Sultan's own son had warned him. His head went to the Askia, who sent it on to the king of Kebbi; there it stood
    on a pole in the market of Lika for a long time.

@S 1003 shawwal | war | ~Hombori
The Moroccans beat Askia Nuh and carry off his whole people, down to the singers
“Askia Nuh had to abandon the whole population he had with him, and the caid Mansur led it all into captivity, men and
    women, young and old, singing men and singing women.”
= Askia-Nouh dut abandonner toute la population qu'il avait avec lui, et le caïd Mansour l'emmena tout entière en
    captivité, hommes et femmes, jeunes et vieux, chanteurs et chanteuses
~ They were put under an Askia of the Moroccans' own at Timbuktu. The free Askias lived on in Dendi, farther down the
    Niger.

@S 1004 ramadan 21 sun | politics | Marrakesh
The scholars of Timbuktu are set free after two years in Marrakesh
“The hearts of all Muslims filled with joy at this news. May God make of this trial the atonement of their sins!”
= Les cœurs de tous les musulmans se remplirent de joie à cette nouvelle.
~ They had to stay in the city. The great scholar Ahmad Baba was allowed home only in 1608; most of the others died
    there.

@S 1005 rabi1 17 fri | death | Timbuktu
Mansur, the just caid, dies in camp at Timbuktu, and Djouder is suspected of poison
“He was a blessed man, just, who had great authority over his troops; he kept the petty tyrants and the outcasts from
    oppressing the Muslims.”
= C'était un homme béni, juste, ayant une grand(i autorité sur ses troupes; il empêcha les tyranneaux et les déclassés
    d'opprimer les musulmans
~ The two had quarrelled over the command, and the Sultan had split it between them. The next commander, who had spent
    twelve years in the Sultan's prison, died in the field in 1598, by poison too, it was said.

@S 1006 hijja 1 | violence | ~Kabara
Sent ahead to rest, a sick Moroccan general is strangled in the port of Timbuktu
“Strangled in the village of Kabara by these messengers … El-Mostafa died, and his body, carried into the town, was
    buried there on the first night of the month of Dhu 'l-Hijja”
= tranglé dans le village de Kabara par ces émissaires
~ He had disputed the command of the troops with Djouder.

@S =1598 | discovery | ~Djenné
An officer hit by a poisoned arrow smokes tobacco, vomits up the poison and smokes ever after
“The caid, who was suffering from this wound, having begun to smoke tobacco, was seized with vomiting, which rid him
    completely of the poison and made sure of his recovery.”
%~ of about 1598
= s'étant mis à fumer du tabac fut pris de vomissements qui le débarrassèrent complètement du poison et assurèrent sa
    guérison
~ That was at Chininkou on the Niger, among the earliest mentions of smoking in West Africa. In the same fight a
    Moroccan trooper made a brave ally take his horse: “All the good that I could do on horseback I could do just as
    well on foot.”

@S =1598 | disaster | ~Araouane
500 Andalusian soldiers take another way through the desert and all die
“The others, who had gone in another direction, lost their way and all perished.”
%~ of about 1595 to 1598
= les autres, qui s'étaient dirigés d'un autre côté, s'égarèrent et périrent tous
~ They were half of a force of a thousand. The other half, converts from Christian Europe, took the right way through
    the Azawad and came through safely.

@S 1007 ramadan | battle | Djenné
Two enemies overtake the fleeing king of Mali, take off their caps to him and wish him speed
“Now you must quicken your pace, so as not to be overtaken by the enemy; for if they should overtake you and recognise
    you, they would treat you in the most unworthy way.”
% of the end of Ramadan 1007 (April 1599)
= il vous faut accélérer votre marche, afin de ne pas être atteint par l'ennemi, sinon, si l'on vous atteignait et
    vous reconnaissait, on vous traiterait de la plus indigne façon.
~ This was after the battle before Jenne, Mali's last try to win back the Niger towns.

@S =1450 | disaster | Timbuktu
A scholar of Timbuktu promises paradise to whoever gives the hungry 1,000 pieces of gold
“‘Whoever will give 1,000 mithqals in alms, I undertake to get him paradise.’ It was then that the generous man in
    question gave this sum, which was shared out among the poor.”
%~ without a date, about the middle of the fifteenth century, when there was a famine
= Quiconque fera l'aumône de 1000 mitsqals, je me charge de lui procurer le paradis
~ Later, people told, the scholar, Muhammad al-Kabari, was addressed by somebody in a dream: “In future make no more
    promises in our name.”

@S =1570 | religion | Timbuktu
Workmen at the great mosque of Timbuktu find a saint's body whole in its shroud
“When the cadi El-Aqib restored the old mosque the tomb was pulled down, for nobody knew that it was there. The body
    was found absolutely whole, and so was the shroud that wrapped it.”
% of the rebuilding of 1569 and 1570
= On retrouva le corps absolument intact ainsi que le linceul qui l'enveloppait
~ A scholar covered it with his cloak while a new grave was dug. In life the man had had a nickname at Walata, because
    he made as if he did not hear the words that he did not like.

@S =1583 | politics | Gao
The lord of Masina, brought in chains, is offered his throne again and will not have it
“‘If you leave me free to choose, well, I shall tell you that I want it no more.’ ‘And what do you want then?’ asked
    the prince. ‘To stay here with you,’ he replied, ‘and to serve you.’”
% of the reign of Askia El-Hadj, before July 1583
= Si vous me laissez libre de choisir, eh! bien je vous dirai que je n'en veux plus
= Rester ici auprès de vous, répliqua-t-il, et vous servir
~ His enemies had said that he had sworn never to let his head pass under the Askia's palace gate. The Askia gave him
    ten horses, many slaves and a house, and another man got Masina.

@S =1587 | revolt | Gao
A prince sounds his trumpets at night to be made king, and nobody comes
“When Nuh, who had come to the meeting place, had had his trumpets sounded and saw nobody, he took to flight.”
% of the reign of Askia Mohammed Bano, before March 1588
= quand Nouh, venu au rendez-vous, eut fait sonner ses trompettes et qu'il ne vit personne, il prit la fuite
~ The plot had been betrayed, and nobody had told him. He was shut up in Dendi. A few years later he was the Askia who
    fought the Moroccans there.

@S =1588 | politics | ~Kabara
Set free and given a horse, a loyal man rides to warn the Askia, a fetter still on his foot
“At once Marenfa, who still had one of the rings of his chains on his foot, mounted his horse and fled to Gao, where
    he told the Askia what had happened to him.”
% of March 1588
= ayant encore au pied un des anneaux de ses chaînes, enfourcha son cheval et s'enfuit à Kagho
~ He had come to Timbuktu to ask guests to his wedding with the Askia's daughter. To the rebels he said that he would
    follow nobody else “as long as a single one of his fingers can still stir”.

@S =1592 | politics | Djenné
A rich merchant flees Jenne by boat, and his brother bribes the pursuers' boatman to go slowly
“El-Hadj Bokar at once sent for the Fenfa and promised him money to slow down his boat, so as to leave his brother
    time to reach a safe place. The Fenfa accepted this proposal.”
% of the first months of 1592
= Bokar manda aussitôt le Fenfa chez lui et lui promit de l'argent pour qu'il ralentît la marche de son bateau
~ The rebels wanted to arrest all merchants who held with the Moroccans. A man to whom he had done much good told the
    pursuers which way he had gone; another sent them home with a lie about Moroccan soldiers.

@S 1003 muharram 1 thu | death | Marrakesh
The dead cadi of Timbuktu has a sealed letter handed to the Sultan: ‘You are an oppressor’
“You are an oppressor and I am oppressed; soon the oppressor will meet the oppressed again in the presence of God, the
    just judge.”
% of the cadi Omar, who died in his Moroccan exile on 1 Muharram 1003 (15 September 1594)
= oppresseur et je suis un opprimé ; prochainement l'oppresseur se retrouvera
~ He had given it to a friend, to be delivered some time after his death. The Sultan, people told, was sorry for what
    he had done.

@S =1599 | politics | ~Dendi
A new Askia hears children playing at night, takes it for a revolt and runs from his throne
“One night he heard the voices of children who were playing, and imagined that it was the people of Songhay rising
    against him. At once he left the town and fled.”
%~ without a date, about 1599
= Une certaine nuit il entendit les voix d'enfants qui jouaient et s'imagina
~ This was in Dendi, where the free part of Songhay lived on. Shortly before he had led its best troops against his
    own brother, the Askia before him.

@S 1008 qada 5 thu | politics | Timbuktu
The new pasha has a caid's fine clothes torn off him in the audience hall, and chains put on
“After his fine clothes had been torn he was loaded with heavy chains and very weighty bonds, and was sent in this
    state to the sultan of Morocco.”
= après qu'on lui eut déchiré ses beaux vêtements, on le chargea de lourdes chaînes et de liens très pesants
~ The Sultan had told pasha Seliman to treat this man, El-Mostafa, with special contempt.

@S =1600 | politics | Timbuktu
The pasha lies awake every night, and no soldier may sleep in Timbuktu
“Any man of the army who stayed in the town after sunset was sure to get for it whatever beating God had decreed that
    he should get. The pasha spent all his nights awake, watching over both the camp and the town”
%~ of pasha Seliman, who governed from 1600 to 1604
= Tout individu de l'armée qui restait dans la ville après le coucher du soleil recevait à coup sûr pour ce fait telle
    bastonnade
= Le pacha passa toutes ses nuits en éveil, surveillant à la fois et le camp et la ville
~ He found out that the treasurer was robbing the treasury and had taken three hundred young girls for himself, though
    they were too weak even to work as maids.

@S 1011 shaban 3 thu | other | Timbuktu
The Niger's flood reaches Ma'doko, a mark that the chronicler of Timbuktu notes again and again
“In the night of Thursday, the 3rd of the month of Sha'ban …, the flood of the River reached Ma'doko”
= la crue du Fleuve atteignit Ma'doko; c'était le 7 du mois de janvier
~ Ma'doko seems to be the site of Mansa Musa's old palace in the town. The water came there again in December 1603 and
    1605, November 1616, December 1617, January 1619 and December 1646 and 1653.

@S =1603 | epidemic | Marrakesh
Plague nearly empties Marrakesh; the mosque of prosperity is called the mosque of ruin
“The sickness, which spread and lasted a long time, nearly made the whole population die, young people and old.”
%~ without a date, about the last years of Sultan Ahmad al-Mansur, who died in 1603
= La maladie, qui se répandit et persista pendant longtemps, faillit faire périr toute la population, jeunes gens et
    vieillards
~ He had begun the great mosque to a marvellous plan and died before it was finished. In Arabic the two names differ
    by one letter, el-Hana and el-Fana, and the square of Marrakesh is still called Jemaa el-Fna. The chronicle sees
    in all this the punishment for what had been done to the scholars of Timbuktu.

@S =1603 | war | ~Timbuktu
23,000 of his best soldiers the Sultan has sent across the Sahara, and 500 have come home
“All that, added Mulay Zidan, was done at a pure loss, and all these men perished in the Sudan, except about five
    hundred men who came back to Marrakesh and who died in that town.”
%~ of the years from 1590 to 1603, as the next Sultan told the scholar Ahmad Baba
= a été fait en pure perte et tous ces hommes ont péri au Soudan', sauf environ cinq cents hommes
~ It stood so in a register that his father, the old Sultan, had shown him. Many of the soldiers must have settled on
    the Niger with their families: their children, the Arma, kept the power at Timbuktu.

@S =1604 | politics | Timbuktu
The Sultan of Morocco is dead, and the pasha of Timbuktu keeps it secret for a whole year
“Pasha Seliman, who had received the news of it, hid it from everybody during a whole year”
% of the year after the death of Sultan Ahmad al-Mansur in August 1603
= qui en avait reçu la nouvelle, la cacha à tout le monde durant une année entière

@S =1606 | violence | Ras el-Ma
Two Tuareg throw their javelins at each other at Ras el-Ma, and both die
“Abu Bekr ben el-Ghandas, the Tuareg, was killed at Ras el-Ma by a Tuareg of the tribe of the Kel Amini, into whose
    mouth he had thrown his javelin and who threw his own at him in his turn. They both died.”
% of the middle of December 1606
= à qui il avait lancé son javelot dans la bouche et qui lui lança à son tour son javelot. Ils moururent tous deux

@S 1017 muharram 9 wed | violence | Timbuktu
‘Like a dog that barks at you’: the pasha throws the man no bone and has him killed
“Mo'allem Seliman is like a dog that barks at you; if you throw him a bone he will rush at it and think no more of you
    while he gnaws it.”
= est comme un chien qui aboie contre toi ; si tu lui jettes un os, il se précipitera dessus et ne pensera plus à toi
    pendant qu'il le rongera
~ That was caid Mami's advice, and he went on: “But if Ali comes here, he will seek nothing but to take the place you
    hold.” The pasha sent for caid Ali, who had the man cut down at his own door, and four and a half years later took
    the pasha's place.

@S =1608 | economy | ~Masina
6,000 cows buy peace for a frightened Fulani lord, 2,000 of them for the red cap of his office
“These 6,000 cows were handed over at one time and very quickly.”
% of the summer or autumn of 1608
= Ces 6000 vaches furent remises en une seule fois et très rapidement
~ He had fled to the king of Masina, who paid a third of them for him. The cap meant that the Moroccans had appointed
    him anew.

@S =1608 | economy | Marrakesh
A usurper opens the royal granaries to hungry Marrakesh and is called the man with the barley
“He had all the foodstuffs given out to them that had been put in store in the royal granaries. That is why he was
    surnamed Bou ech-Cha'ir”
%~ without a date; others put it in 1608
= il leur fit distribuer toutes les denrées comestibles qui avaient été mises en réserve dans les greniers royaux
~ Mulay Abu Hassun had held the town for about forty days when Mulay Zidan came, killed him and took the throne.

@S =1609 | battle | ~Lake Debo
A clatter drives a whole army into a lake; then comes the sweetest sound it ever heard
“What had frightened the Moroccans most in this encounter was the noise made by the shields beating against the legs
    of the horses as these galloped.”
% of a battle in the first ten days of Rabi' I 1018 (June 1609)
= c'était le bruit que produisaient les boucliers battant sur les jambes des chevaux quand ceux-ci galopaient
= jamais bruit plus suave ne charma jamais leurs oreilles, c'était le salut après l'angoisse
~ They stood in the water up to their thighs. The sweet sound was the clarinets of caid Ali, who came over the lake to
    help them. They had been fighting the army of Dendi, the free part of Songhay.

@S =1609 | politics | Timbuktu
Back from the lake, the soldiers bully Timbuktu until no two people dare to talk together
“The Moroccans showed themselves like bundles of thorns or like fierce tigers towards the inhabitants of the town;
    they broke up all gatherings, and for a long time one no longer saw two people dare to come together to talk.”
% of the summer of 1609
= Les Marocains se montrèrent tels que des fagots d'épines ou que des tigres féroces
~ Even the singers who praise the Prophet in the month of his birth were not allowed to go on into the night, as they
    always had.

@S 1018 rabi1 11 sat | battle | ~Kanba'a
A blind lord keeps asking after the champion on his roof: while he lives, all is well
“‘As long as he is alive,’ he said, ‘the Arabs can do nothing against us.’ Now here a man came to tell him that the
    Bara-Koi had been hit by a bullet and had died at that very moment.”
= Tant qu'il sera vivant, disait-il, les Arabes (Marocains) ne pourront rien contre nous
~ “Now,” cried the blind man, “the Moroccans will reach their aims.” Soon they broke down his door, killed many and
    plundered the town of Kouba'a, all but the quarter of the pagans. The whole country round Jenne had risen.

@S 1019 muharram 10 | revolt | ~Oued Saoura
A preacher raises the flag of revolt against the Sultan of Morocco on the edge of the desert
“Rabbles of all kinds of people listened to the voice of the agitator, who marched on Marrakesh to attack Mulay Zidan,
    after having first written him many messages both in prose and in verse”
= Des ramassis de gens de toute sorte écoutèrent la voix de l'agitateur qui marcha contre Merrâkech pour attaquer
    Maulay Zîdân
~ He was Ahmed ben Abdallah es-Saouri, better known as Abu Mahalli. He reproached the Sultan with his sins against the
    faith, took Marrakesh and held it until 1613.

@S =1610 | religion | Timbuktu
Timbuktu cures its toothache with earth from a saint's tomb
“The earth of his mausoleum works against toothache, when it is laid on an aching tooth. They assure that the trial of
    it has always been made with success.”
% under 1 September 1610, when the saint's son died
= La terre de son mausolée est efficace pour le mal de dents, quand on l'applique sur une dent malade
~ Of the same man, the jurist Ibrahim, people told that the wall of the Sankore mosque opened for him when he went
    there to pray at night.

@S =1612 | economy | Timbuktu
The furniture of the Sultan's plundered palace in Marrakesh is sold at Timbuktu
“A great number of these things were brought to the town of Timbuktu to be sold there by merchants. Everybody wanted
    to buy some of these things and to have them in his possession.”
%~ without a date; the rebels took Marrakesh in 1612
= Un grand nombre de ces objets furent apportés dans la ville de Tombouctou pour y être vendus par des commerçants
~ Some of it ended in the house of the very scholars whose homes the Sultan's pasha had plundered in 1593.

@S =1612 | war | ~Bamba
Two armies face each other and go home; gold is found among one dead general's clothes
“Gold was found among his clothes, which nobody had known him to own before, and so the suspicions against him were
    strengthened.”
% of the spring or summer of 1612
= On trouva parmi ses bardes de l'or, dont personne ne lui connaissait la possession auparavant
~ Caid Ali, it was said, had bribed the general of Dendi. His Askia charged him with it before the court; he went
    home, drank a poisoned water and died. “I have never seen two nations lose their power at the same time, except
    these two,” said the Moroccans' own Askia of that day.

@S 1021 shaban 15 wed | politics | Timbuktu
A fallen pasha to the next: you have opened a door by which you will go out as you came in
“You have just opened a door by which you will go out in the same way as you came in by it.”
= Vous venez d'ouvrir une porte par laquelle vous sortirez de la même
~ Caid Ali had just taken his office and ridden round the whole town. Mahmud Lonko, the fallen man, was the last pasha
    sent from Marrakesh, and died soon after, by poison, it was said. Ali was tortured to death in 1618.

@S =1613 | politics | Timbuktu
Timbuktu and Jenne swear loyalty to a rebel in Marrakesh, who is dead six months later
“Six months had gone by since this event when the news came of the resistance offered by Seyyid Yahya es-Soussi, of
    the success that he had won over es-Saouri, whom he had killed”
%~ without a date, of 1613 or soon after
= Six mois s'étaient écoulés depuis cet événement lorsque l'on reçut la nouvelle de la résistance opposée par Seyyid
    Yahya-Es-Soussi
~ Gao had stayed true to the Sultan. Jenne blamed Timbuktu for making it break its oath for nothing, and Timbuktu,
    frightened, swore the old oath once more.

@S =1613 | battle | Marrakesh
The rebel who drove out the Sultan is beaten, and children of Marrakesh play with his head
“Es-Saouri was beaten and killed. The inhabitants of Marrakesh cut off his head, and their children amused themselves
    with it as with a toy.”
% in the first ten days of Ramadan 1022 (15 to 24 October 1613)
= Les habitants de Merràkech lui tranchèrent la tête et leurs enfants s'en amusèrent comme d'un jouet
~ He is the man better known as Abu Mahalli.

@S =1615 | disaster | ~Dendi
In a famine the Askia of Dendi feeds his poor: eight cattle a day and the milk of 1,000 cows
“Each day he had eight head of cattle slaughtered, four in the morning and four in the evening, and gave out the meat
    together with 200,000 cowries.”
%~ without a date, of the reign of Askia El-Amin (about 1611 to 1618)
= Chaque jour il égorgeait huit têtes de bétail
~ The famine lasted six months. “He was a blessed prince”, says the chronicle, “who brought his people luck.”

@S 1024 rabi1 22 | other | Timbuktu
A white raven comes to Timbuktu; two months later children catch it and kill it
“There came to Timbuktu a white raven … and everybody could see it with his own eyes until Wednesday, the 28th of the
    month of Jumada I …. On that day the children got hold of it and killed it.”
= il arriva à Tombouctou un corbeau blanc; on l'aperçut pour la première fois le 22 du mois de rebi'
= Ce jour-là les enfants s'en emparèrent et le tuèrent
~ That was on 24 June.

@S 1025 qada 10 sun | disaster | Timbuktu
The greatest flood of the Niger in living memory drowns fields, animals and people
“All the fields were flooded and the harvest was damaged. In the region to the west, in the direction of Jenne, a
    number of men and animals perished, carried away by the waters.”
= Tous les champs de culture furent submergés et les récoltes endommagées
~ The old men had never seen such a flood nor known anybody who had. The day is the one on which the water reached
    Ma'doko at Timbuktu.

@S =1617 | disaster | Timbuktu
The rain fails, and in the famine at Timbuktu people eat the dead; then the plague comes
“A great number of people succumbed to the famine, and the want was such that corpses of beasts of burden and of human
    beings were eaten.”
% of a dearth that lasted two years
= la disette fut telle qu'on mangea des cadavres de bêtes de somme et d'êtres humains
~ For some fourteen days people had prayed for rain under a clear sky, and a few drops had fallen. They sold their
    furniture and their pots. Of the hungry whom the famine had spared the plague killed many.

@S 1027 safar 22 sun | disaster | Timbuktu
Thunder rolls in the east, Timbuktu's market flees, trees bend and reptiles leave their holes
“He then felt the ground stir and saw the trees bend and the reptiles come out of their dens; then, as the stir
    ceased, the trees took up their normal position again and the reptiles went back to their holes.”
= Il sentit alors le sol s'agiter et vit les arbres se pencher et les reptiles sortir de leurs repaires
~ A colleague told the chronicler so, who had been sitting under a tree a day's march from the town. Some took the
    noise for an earthquake, and it may have been one.

@S =1618 | violence | Timbuktu
Pasha Ali is tortured to death over the money he took from the treasury
“He then put the pasha to a torture so violent that he died of it on the spot.”
% at the end of March or in April 1618
= il soumit ensuite le pacha à une torture si violente que celui-ci en mourut incontinent
~ On 27 March a new pasha had come from Morocco with some four hundred soldiers and the Sultan's orders.

@S =1618 | economy | Timbuktu
After the famine a kind pasha lets the people off a tithe for a year
“This measure brought immense relief to all the Muslims.”
% of the second half of 1618
= Cette mesure causa un immense soulagement à tous les musulmans
~ The government of pasha Haddou, says the chronicle, was like a bright star. It lasted seven months, until he died.

@S =1618 | other | Timbuktu
A comet is seen at Timbuktu, at dawn at first and in the end high in the evening sky
“At first it rose on the horizon at the moment of dawn, then, climbing little by little, it reached the middle of the
    sky between sunset and night. At last it disappeared.”
% from the first ten days of Shawwal 1027 (21 to 30 September 1618) on
= Tout d'abord elle se leva sur l'horizon au moment de l'aurore
~ Three comets were seen in Europe between August 1618 and January 1619, the last of them the great one that stood
    over the beginning of the Thirty Years' War.

@S =1619 | violence | Timbuktu
The pasha's nephew plans to kill him, but the pasha is quicker with a cup of poison
“Told of this plan, the pasha got in first and made his nephew drink a violent poison that killed him on the spot.”
%~ of about 1619
= le pacha prit les devants et fit boire à son neveu un poison violent qui le tua sur-le-champ
~ He had just put this nephew at the head of the Marrakesh regiment.

@S 1031 rabi1 15 thu | violence | Timbuktu
A caid is shot in the mosque at the night prayer, as he bows down behind the imam
“He was placed behind the imam during the second rak'a when, at the moment he prostrated himself, he was hit by a
    bullet fired by a man of Massa of the suite of the pasha Muhammad el-Massi.”
= au moment où il se prosternait, il fut atteint d'une balle tirée par un homme de Massa
~ He was Hammou, who had put the pasha in prison. The chiefs of the army had the pasha and his deputy killed at once,
    and next day their heads hung in the market.

@S 1032 shawwal 25 wed | battle | Kabara
A caid who wants to be pasha fights the garrison of Timbuktu at its port, and has to go home
“In this fight there perished on both sides all those whose hour of death God had fixed for this moment.”
= Dans ce combat périrent des deux côtés tous ceux dont Dieu avait fixé à ce moment l'heure
~ Caid Abdallah had come from Bamba. Scholars and men of the Prophet's family had tried in vain to make peace.

@S =1628 | death | Djenné
A gold-mounted sabre comes with biting words from the pasha, and the caid weeps and dies
“‘Nobody deserves to have this sabre but you, who love the goods of this world so much.’ At these words Ibrahim burst
    into tears and wished to die: ‘These words,’ he said, ‘are an insult and a bitter mockery.’”
% of about the end of 1628
= Nul ne mérite d'avoir ce sabre si ce n'est toi qui aimes tant les biens de ce monde
= Ces paroles, dit-il, sont une injure et une amère dérision
~ By the law school of the country only women might wear gold, the translator explains: the gift called him a woman.
    He made his wish at a saint's grave.

@S =1629 | violence | Timbuktu
‘O my mother!’ cries the treasurer of Timbuktu on the market place as his head falls
“At the moment when his head was cut off Muhammad cried: ‘O my mother!’; then he died and his body was hung up.”
% on 7 Jumada I 1038 (2 January 1629); the chronicle's Saturday does not fit that day
= Au moment où sa tête fut tranchée, Mohammed cria
~ The Sultan had ordered it by letter, because he had tortured caid Yousef and wanted to kill him. Yousef sat on his
    horse beside him: “Think of nothing but God at this moment, for all that is left to you is to accept your fate.”

@S =1629 | politics | ~Masina
‘Now we shall all fear you, since you yourself fear the pasha,’ a herald tells his king
“‘I greatly feared the pasha Ali.’ Then the Konboma took the floor and said: ‘Now we shall all fear you, since you
    yourself fear the pasha.’”
% of July 1629
= Maintenant nous te redouterons tous du moment que toi-même tu redoutes le pacha
~ The chronicler Es-Sa'di was there, on his first visit to a friend, the judge of Masina. The king gave him ten cows,
    “although it is not their custom to give presents, so dear are the goods of this world in their eyes”.

@S 1039 muharram 30 mon | battle | Timbuktu
A desert chief attacks Timbuktu and falls; his hand is sent to Gao, his slave's head to Jenne
“The body of Omar was brought on a camel and hung up on the market the same day; his hand was sent to the town of Gao
    and the head of his slave was dispatched to Jenne.”
= Le corps de 'Omar fut apporté sur un chameau et
~ Soon after, his father came with his other sons, pitched his black tents on the hill west of the town, fought for a
    while and went home to Walata.

@S =1629 | treaty | ~Koukiya
The pasha makes peace with the free Askia of Dendi and gets a bride from his family
“From that moment the best relations of trust, friendship and cordiality were set up between the Askia and the pasha,
    and they lasted all the time that the latter stayed in power.”
%~ of the time after October 1629
= les meilleures relations de confiance, d'amitié et de cordialité s'établirent entre l'askia et le pacha
~ The two sides had been at war on and off since 1591. The bride came by boat. The pasha had just built a mosque at
    Timbuktu and called it el-Hana, like the Sultan's in Marrakesh.

@S =1631 | religion | ~Touat
The pasha of Timbuktu sets out for Mecca against all advice, and robbers turn him back
“The pasha had to give his attackers a considerable sum of money to have his life spared, but they let the simple
    pilgrims go on with their journey”
% of a journey begun on 14 Safar 1041 (11 September 1631)
= pacha dut donner à ses agresseurs une somme d'argent considérable pour obtenir d'avoir la vie sauve
~ All the scholars of Timbuktu had met him in the Sankore mosque to give him their reasons against it, and he had
    turned a deaf ear. By February he was back.

@S =1632 | battle | ~Gao
Gao beats the pasha in the twinkling of an eye and takes his treasure boat with his wife on it
“The victors seized the boat that carried his treasure, and his wife, who was on board. The pasha was greatly grieved
    by this last circumstance.”
% of May or June 1632
= Les vainqueurs s'emparèrent de la barque qui portait son trésor et de sa femme
~ Gao had refused him fifty men for his journey to Mecca. He got his wife back by a peace, and at once armed again to
    wipe the town out.

@S 1041 hijja 14 thu | revolt | Djenné
The fetters of a prisoner at Jenne are taken off him and put on his gaoler
“Then, when they had set him free, they took the irons off his feet to put them on those of Muhammad ben Moumen.”
= Puis ayant mis celui-ci en liberté, ils lui ôtèrent les fers des pieds pour les mettre à ce
~ The pasha's letter had been so polite that the garrison knew he was weak, and rose. The chronicler Es-Sa'di had to
    list the goods of both men as a notary, and found the second lying just as the first had lain: “Praise be to him
    who … in less time than it takes to cast a glance delivers the afflicted from their sufferings!”

@S 1042 muharram 6 thu | violence | Timbuktu
Pasha Ali is beheaded in the stables of the casbah and dragged by the feet through Timbuktu
“The corpse of the former pasha was dragged by the feet through the streets of the town as far as the market, where it
    was hung up.”
= Le cadavre de l'ancien pacha fut traîné par les pieds à travers les rues de la ville jusqu'au marché où il fut
    suspendu
~ His troops had mutinied on the river while he rode along the bank to a new war on Gao. An Arab chief would not help
    him to flee, and brought him to the cadi to beg for his life.

@S 1042 jumada1 13 thu | violence | Djenné
The head of Jenne's king is set on a beam in the market, and the whole country rises
“This refinement of cruelty made a bad impression and seemed to the eyes of the Sudanese an abominable innovation. So
    they rose at once and put themselves in a state of revolt.”
= Ce raffinement de cruauté produisit une fâcheuse impression et parut aux yeux des Soudaniens comme une abominable
    innovation
~ They swore that they would kill all the whites of the government in Jenne if the man who did it was not handed over,
    but do the others no harm. The town lived in fear, for four months as the chronicle has it, until a new caid
    calmed the country with presents and kind words.

@S =1634 | politics | Djenné
The king of Masina rides to the wall of Jenne at night and lays his hand on it, to keep an oath
“He went as far as the wall of the citadel, on which he laid his hand so as to carry out his oath.”
% of April 1634
= alla jusqu'au mur de la citadelle sur lequel il posa la main afin de mettre à exécution son serment
~ Hammedi-Amina was after a runaway master of his horses and the cousin who had taken him in. He rode through that
    man's house without getting off his horse, touched the wall and went home. The chronicler had been asked to make
    peace between them.

@S =1634 | politics | Djenné
‘But this is the ruin of the country!’: the sergeants make their pasha leave Jenne
“They cried out: ‘But this is the ruin of the country!’ … ‘We must leave at once,’ replied the sergeants [to the
    pasha], ‘for the population of this town could not bear it if we put off our departure. If such is not your
    intention, it is that of the Sultan and his troops.’”
% of June 1634
= s'écrièrent : Mais c'est la ruine du pays
= Il faut que nous partions incontinent, répliquèrent les bâchoud, car la population de cette ville ne saurait
    supporter que nous retardions notre départ
~ He had camped before the town and squeezed its people, who denounced one another. The chronicler's one brother lost
    200 mithqals of gold, the other was banished. The pasha fell ill on the day he left, and died within three months.

@S =1636 | politics | ~Dendi
A prince of Dendi wins the throne with Moroccan soldiers and sends them home with insults
“Then he sent the soldiers home, insulting them and letting himself go in his speech to abusive and coarse words.”
%~ of the government of pasha Said (1635 to 1637)
= Puis il renvoya les soldats en les insultant et en se laissant aller dans son discours à des paroles injurieuses et
    grossières
~ The brother whom he drove out, Daoud, had been Askia since 1618, and “not a day went by without his having somebody
    put to death”. In 1639 the next pasha came to pay back the insults.

@S =1637 | politics | Djenné
A caid is so greedy that all merchants leave Jenne, and the chronicler loses his post as imam
“He went so far that all the merchants left Jenne and went to settle in the town of Bina. He removed me violently and
    unjustly from my office of imam”
%~ of the time before March 1637
= Il fit si bien que tous les négociants quittèrent Dienné et allèrent s'établir dans la ville de
~ At Timbuktu the cadi sat him down beside him on his own bed: the caid, he said, had become “a cheat, an informer and
    an envious man”. He was dismissed in April, and in 1639 drowned in the Niger by the pasha's order.

@S =1639 | disaster | Djenné
A famine such as nobody has ever seen begins at Jenne: a woman eats her own child
“It reached such strength that a woman ate her own child. God alone knows the number of people who died of hunger.”
% from February 1639 on
= Elle atteignit une intensité si grande qu'une femme mangea son propre enfant. Dieu seul sait le nombre de gens qui
    périrent de faim.
~ People were so weak that they buried the dead where they had fallen, in the houses and in the streets, without
    washing them or saying a prayer. The hunger spread over all the country and lasted about three years.

@S =1639 | violence | ~Timbuktu
The pasha has a treasurer thrown into the Niger three days after dismissing him
“He was thrown into the River at a place called Bourobindi, and so died three days after his dismissal.”
% of the end of April or the beginning of May 1639
= Il fut jeté dans le Fleuve à un endroit appelé
~ In the same days pasha Masoud had the dismissed caid of Jenne killed and his body thrown into the river, and in June
    the man who had been caid there before him was drowned.

@S =1639 | war | ~Dendi
The pasha storms the capital of Dendi and makes an Askia, who falls as soon as he is gone
“But hardly had the pasha left when the people of Songhay came back into their town, deposed Muhammad ould Anas … and
    gave the power to Daoud”
% of the summer of 1639
= à peine le pacha fut-il parti, que les gens du Songhaï rentrèrent dans leur ville, déposèrent Mohammed
~ Only at Bamba had he told his troops where he was leading them. The town was Loulami. He carried off the beaten
    Askia's wives and children and shared the children out among the chiefs of the Niger country.

@S 1052 hijja 9 sun | revolt | Djenné
Jenne rises against the pasha on the day the pilgrims stand on Arafat
“They laid hands on all the goods that the pasha had in their town and used them to pay wages and hand out food.”
= Ils mirent la main sur tous les biens que le pacha avait dans leur ville et s'en servirent pour payer des
    appointements et distribuer des vivres
~ They locked up his messengers and closed the road to Timbuktu. In April they sent two boats there, so that the
    capital should do the same.

@S =1643 | revolt | Timbuktu
Men climb over the walls of the casbah at night to leave their pasha, and the rest arrest him
“A number of people of the casbah came to join them there during the night, after they had got away over the walls of
    this citadel.”
% of the last ten days of April 1643
= Nombre de gens de la casbah vinrent les rejoindre là pendant la nuit après s'être échappés en passant par-dessus les
    murs de cette citadelle
~ Pasha Masoud had ridden out, spent a night in the forest without finding a way, and come back. In his palace they
    found jewels worth 400 mithqals and nothing else. Had he stayed in office to the end of the month, he swore,
    everybody would have seen how poor he was.

@S =1643 | disaster | ~Lake Debo
News of an army makes the herdsmen of Masina flee, and many die of thirst on the way
“Nothing was heard but weeping and cries; no one waited for his neighbour, and each went off without caring for the
    others.”
% of the end of May 1643
= On n'entendait que des pleurs et des cris; personne n'attendait son voisin et chacun partait sans se soucier des
    autres
= Nombre de personnes périrent de soif ce jour-là
~ The chronicler had brought the news to a friend's camp himself, and fled with them. The tents were left standing
    with all that was in them. The army was after somebody else and never came.

@S =1643 | birth | ~Kominé
On a journey to fetch grain the chronicler Es-Sa'di has a daughter born to him, Zeineb
“In the night of Sunday, the 15th of this month …, after the second night prayer, one of my wives, Tinen, brought into
    the world, in this town, a daughter, whom I named Zeineb.”
% at the end of August 1643
= Tinen, mit au monde, dans cette ville, une fille, que je nommai
~ The harvest had not begun, and so he had to wait. The child died a year and a half later on the road home to Jenne,
    and he buried her the same day: “God have mercy on her and bring us together again on the day of Resurrection”.

@S 1053 hijja 6 mon | death | ~Sibila
For washing and praying over his dead host the chronicler is given two slaves and a turban
“As soon as these prayers were ended, and before the burial had taken place, the children of the dead man made me a
    present of two slaves and a muslin turban, all by way of reward in the name of the deceased.”
= les enfants du défunt me firent cadeau de deux esclaves et d'un turban de mousseline
~ “Such is the custom among them.” The dead man, the jurist Abu Bekr, had also left him his daughter Halima to marry.
    The wedding was in March.

@S 1054 rabi1 23 mon | battle | ~Masina
Rain parts two armies in Masina; they wait out the night, and in the morning the pasha wins
“The fray was terrible and stubborn when the rain, coming on at this moment, parted the fighters.”
= la mêlée était terrible et acharnée quand la pluie survenant à ce moment sépara les combattants
~ On the first day the men of Masina had ridden round the enemy and plundered his baggage. The second day was a
    Monday; the book prints another date, which does not fit its own weekdays.

@S 1054 jumada1 7 tue | politics | ~Dia
Whoever goes to a sultan loses his freedom, the hunted king of Masina warns his neighbours
“Those whom you are going to see are sultans; now whoever takes a step towards a sultan ceases by that very act to be
    independent and to enjoy his freedom of action.”
= quiconque fait une démarche auprès d'un sultan cesse par
= cela même d'être indépendant et de jouir de sa liberté
~ The chronicler travelled in their boats. They went on to the pasha's army all the same, and on his advice told its
    officers every word.

@S 1054 rajab 15 sat | battle | ~Masina
The king of Masina beats and kills the rival whom the pasha had put in his place
“Hammedi-Fatima took to flight, but he was overtaken and killed. Hammedi-Amina took the power again, and nobody dared
    to dispute it with him.”
= prit la fuite, mais il fut rejoint et tué. Hammedi-Amina reprit le pouvoir
~ The dead man had been king for two months.

@S =1645 | war | ~Sibila
The Bambara pull Chibla down stone by stone, all but the mosque and the chronicler's house
“The pagans had destroyed everything stone by stone, except the mosque and the house in which I used to live (Heaven
    be praised for having spared us the attack of these impious people).”
% of March 1645
= les païens avaient tout détruit pierre par pierre, sauf la mosquée et la maison dans laquelle j'habitais
~ He had left the town with his family on 20 February. In this country the Bambara kingdom of Segou grew up soon
    after.

@S 1055 shaban 28 thu | treaty | ~Masina
Masina gets its peace: the king keeps his mother and brother at home and sends his judge
“It was impossible for the mother and the brother of the Fondoko to go to the pasha.”
= il était impossible à la mère et au frère du Fondoko de se rendre auprès du pacha
~ The pasha had asked for all three. He took the judge alone, received him well and accepted the terms.

@S 1056 rabi2 4 sun | politics | Timbuktu
The chronicler Es-Sa'di becomes secretary to the pasha of Timbuktu
“He bade me welcome, received me with much regard and raised me to the rank of katib.”
= accueillit avec beaucoup d'égards et m'éleva au rang de
~ He was nearly fifty. “I ask God the Most High for forgiveness, well-being, health and protection in matters of
    religion”, he adds.

@S 1056 shawwal 1 sat | politics | Timbuktu
On the morning of the feast after Ramadan the pasha is deposed, just before the prayer
“So it was the latter who was pasha at the moment when the service for the feast of the breaking of the fast was
    held.”
= Ce fui donc ce dernier qui fut pacha au moment où l'on procéda à l'office de la fête de la Rupture du jeûne
~ His colleagues had plotted against him for two years. The new man, Ahmed, kept the office for three months and eight
    days.

@S 1057 jumada1 16 thu | war | ~Hombori
Horsemen of Timbuktu carry their saddles on their heads as their horses die on the march
“Everybody was worn out; a great number of horses had stayed behind on the way, and all the horsemen who had had the
    strength for it had carried their saddles on their heads, the others having abandoned them.”
= un grand nombre de chevaux étaient restés en route et tous les cavaliers qui en avaient eu la force
~ The pasha had led them south of the Niger in the hottest time of the year: “all his men imagined that he wanted to
    make them die”. Next day the water hole they had been told of was dry. They had given up hope when they came on a
    pool of rain water. The chronicler was among them.

@S 1057 jumada1 28 tue | other | Timbuktu
The sun is eclipsed over Timbuktu, and the cadi says that there is no time left for the prayer
“On that day there was an eclipse of the sun at Timbuktu. A student told me that, seeing that the faithful did not
    gather to say the prayer of the eclipse, he brought the matter before the cadi”
= Ce jour-là il y eut une éclipse de soleil à Tombouctou
~ The date is right. By our reckoning seven tenths of the sun's breadth were hidden at Timbuktu about half past ten in
    the morning of 2 July.

@S =1647 | other | Timbuktu
At nightfall a thick smoke wraps all of Timbuktu, and nobody can find the fire
“All the houses were visited and searched one after the other, in the thought that there was a fire; but no trace of
    it was found.”
% of about July 1647
= une sorte de fumée épaisse immense qui enveloppa toutes les maisons de la ville
~ “The inhabitants were very frightened at this sight.” We do not know what it was; it may have been dust.

@S =1647 | economy | ~Hombori
A hungry army sells its mules, donkeys, rings and waistcoats for a little grain at Hombori
“Before leaving, the soldiers had sold to the people of Hombori their mules, their donkeys, their rings … and other
    things besides, against small quantities of grain”
% of July 1647
= les soldats avaient vendu aux gens de Honbori leurs mules, leurs ânes, leurs bagues
~ Of the horses that were left many broke down on the way back to the Niger, and their riders came to its bank on
    foot.

@S 1057 rajab 2 sat | culture | ~Timbuktu
‘God forgive me all the lying words’: the chronicler writes the pasha's report of his war
“God forgive me all the lying words that I put into it. Here, by the way, is the whole text”
= Dieu me pardonne tout ce que j'y ai mis de paroles mensongères
~ Of a man who had hidden in a cave high on a cliff and got away, the letter says that “the lions and the eagles of
    our army” went in after him, grinding their teeth with rage. The chronicle first tells of the campaign as it was,
    and then copies the letter out in full.

@S =1649 | violence | ~Timbuktu
A desert sheikh is murdered at the feast and buried in the stables without a prayer
“He was buried in the stables, without the least prayer and without his body having been washed.”
% in the middle of December 1649, at the feast of sacrifice
= fut enfoui dans les écuries, sans la moindre prière et sans que son corps eût été lavé
~ Pasha Yahya had ordered it. It turned the hearts of all the Arabs and all the Tuareg away from him, says the
    chronicle; when he offered them safety two years later they did not even answer.

@S 1061 shawwal 30 mon | politics | Timbuktu
Pasha Yahya is deposed after three years that seemed to last thirty
“He held his office for three years and some days, but it seemed that they lasted thirty years, so painful and baneful
    was his reign.”
= il sembla qu'elles durèrent trente ans, tant son règne fut pénible et néfaste
~ The chronicler had to go on two campaigns with him. The man, he writes, had nothing but bad to say of scholars, of
    the Prophet's family and of all people of rank.

@S 1062 safar 22 fri | other | Timbuktu
The Niger's flood comes late and stops short of the point it always reaches, a thing unheard of
“It was an astonishing thing that had not been seen yet and of which nobody had ever heard tell as having happened
    before”
= Ce fut là une chose étonnante qu'on n'avait pas vue encore et dont on n'avait jamais entendu parler

@S =1653 | other | Timbuktu
A doctor from Morocco operates on a cataract at Timbuktu, and the blind man sees
“The doctor performed the operation, and God willed that my brother should be rid of his ailment and pass from
    darkness to light.”
% of March 1653 or soon after
= Le médecin pratiqua l'opération et Dieu voulut que mon frère fût délivré de son mal et qu'il passât des ténèbres à
    la lumière
~ The patient was the chronicler's own brother, who had come from Jenne for it by boat and stayed three months. The
    doctor, Ibrahim of the Sous, got thirty-three and a third mithqals of gold out of the pasha's own pocket.

@S 1063 hijja 5 tue | culture | Timbuktu
Es-Sa'di finishes his history of Songhay, the Tarikh es-Sudan
“Here, thanks to God and to his kind help, ends this collection, which was completed on Tuesday, the 5th of the sacred
    month of Dhu 'l-Hijja”
= se termine ce recueil qui a été achevé à la date du mardi
~ It is one of the two great chronicles of the empires on the Niger. He took it up once more for the years 1654 to
    1656. Our records of Timbuktu and Songhay are taken from it.

@S =1654 | war | ~Djenné
The king of Jenne holds three new forts against the Moroccans through eight battles
“They had given battle to the Djinni-Koi Bokar eight different times, by night and by day, without gaining the least
    advantage”
% of the winter of 1653 to 1654
= ils avaient livré bataille au DjinniKoï Bokar à huit reprises différentes, la nuit et le jour, sans obtenir le
    moindre avantage
~ He let the king of Masina ask for peace and then refused it, blocked the roads, and raised the country until the
    Moroccans had nobody who obeyed them, “neither to the right, nor to the left, nor in front, nor behind”.

@S =1654 | battle | Timbuktu
Two halves of one regiment fight each other before Timbuktu, almost to the last man
“A fight took place in which they nearly perished all to the last man.”
% of September 1654
= un combat eut lieu où ils faillirent périr tous jusqu'au dernier
~ It was over a general whom one half had brought along from Jenne against orders. That half settled on an island in
    the river.

@S =1655 | violence | ~Djenné
Rebels plunder a salt boat on the Niger and kill five of the men on board
“Three of them came from the land of the Draa, one from the Touat, and the fifth was a slave of people of Timbuktu.”
% of April 1655
= trois d'entre elles étaient originaires du pays de Draa, une du Touât et la cinquième, était un esclave des gens de
    Tombouctou
~ So far the trade in salt reached: the Draa and the Touat lie on the other side of the Sahara.

@S 1065 rajab 9 sat | politics | Timbuktu
Sent to calm mutineers, an officer is seized by them and made pasha against his will
“They took him and invested him against his will with the office of pasha.”
= ils le prirent et l'investirent contre son gré des fonctions de pacha
~ Eighty men had been ordered to go and help Jenne. At the port they fell out, because they thought that their chiefs
    did not want the journey, and the whole garrison took their side.

@S =1655 | politics | ~Timbuktu
Tuareg from south of the Niger come to live near Timbuktu, in fear of their own brothers
“The true cause that had made them leave their country at this moment was the fear that they had of their brothers,
    the Aoulimmiden Tuareg.”
% of the summer of 1655
= la véritable cause qui leur avait fait quitter leur pays à ce moment, c'était la crainte
~ They came with their wives, their children and their herds. Their chiefs told the pasha that they longed to live
    near Timbuktu.

@S 1066 safar 9 wed | death | Timbuktu
The last of Timbuktu's great teachers dies, and with him ‘this generation of scholars’
“He was the last of the sheikhs and masters whom death has taken from us, and with him the disappearance of this
    generation of scholars is complete.”
= Il fut le dernier des cheikhs et des maîtres que la mort nous a enlevés et avec lui s'est achevée la disparition de
    cette génération de savants
~ He was the jurist Muhammad Baghayogho, of a family that had taught at Timbuktu for generations.

@S =1656 | battle | ~Kanba'a
Thirty musketeers hold a town against the king of Jenne, who loses three hundred men
“God gave the victory to the lieutenant-general and to Sorya, who put the Djinni-Koi to flight, and his band of
    wretched rebels too”
% of about the beginning of March 1656
= Dieu donna la victoire au lieutenant-général et à Soryâ qui mirent en fuite le Djinni-Koï
~ The town was Kanba'a, on the way to Jenne, perhaps the same as the Kouba'a sacked in 1609. With this news, which
    came to Timbuktu on 12 March, the chronicle ends.
'''


if __name__ == '__main__':
    main()
