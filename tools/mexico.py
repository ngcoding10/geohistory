#!/usr/bin/env python3
"""Chalco and Mexico, 1261 to 1612: Chimalpahin's annals, from a public-domain book on the Internet Archive.

Domingo Francisco de San Antón Muñón Chimalpahin Quauhtlehuanitzin, born at Amecameca in 1579 of a family that went
back to lords of that town, lived at a church on the edge of Mexico City and wrote, in Nahuatl, the history of his
people from picture books, old annals and what old men had told him.  Read here is the edition of his sixth and
seventh relations with a French translation, Rémi Siméon, "Annales de Domingo Francisco de San Anton Muñon
Chimalpahin Quauhtlehuanitzin" (Paris, 1889).

What is taken is chosen by hand (PICKS, at the end) and written as in tools/ethiopia.py, whose functions are used: a
head with the date, the type and the place, a label, the passage in our English, and after "=" the French words that
it translates, which must stand on the scanned pages.  "%" gives words for the date, "~" our note.

A page has two columns, Nahuatl on the left and French on the right, and notes across the foot.  Only the French
column is searched (columns()).

The years are those of the Mexican calendar, thirteen numbers with four signs in turn (Rabbit, Reed, Flint, House),
which come back after fifty-two years; Siméon prints ours beside them, and named() reckons the name again from ours.
The Mexican year did not begin with ours, so that an event may belong to the January or February after it.  Two solar
eclipses have a day that we reckoned: 13 February 1477 and 8 August 1496, both great at Chalco.  From 1523 on the
days are the church's: Julian, as New Spain counted until October 1583, and after that Gregorian.  An eclipse that the
book puts in 1478 is left out, for none could be seen there in that year.

Labels, places and notes are ours.  The kings bear their usual names in the labels (Moctezuma, Nezahualcoyotl,
Axayacatl); in the passages names are spelt nearly as Chimalpahin spells them.  What stands under a year without a
place is put at Chalco, Amecameca or Mexico, as the story goes, and marked as approximate.

Output tools/curated/added/mexico.json, ids tp1mx{year}x{n}, n counted within the year.

    python3 tools/mexico.py [--out FILE] [--worst]
"""
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ethiopia import indexed, leaves, letters, month_name, picks, records, running_head, write  # noqa: E402

IDS = 'tp1mx'
# item, page file, and the stretch searched: (first printed page, last, leaf - printed page)
SCANS = {'C': [('annalesdedoming00simgoog', 'annalesdedoming00simgoog_djvu.xml', [(1, 314, 49)])]}
HEADS = ('relation', 'chimalpahin', 'septiemerelation', 'sixiemerelation')
TOLD = {'C': 'Recorded in the annals of Chimalpahin of Chalco (French translation from Nahuatl by R. Siméon, 1889, '
             '{p}; English ours)'}
CITED = {'C': 'Chimalpahin, Annales, transl. R. Siméon (1889), {p}'}
SOURCE = ('the annals of Domingo Chimalpahin Quauhtlehuanitzin of Chalco (sixth and seventh relations), transl. '
          'R. Siméon (Paris, 1889), public domain, scanned by the Internet Archive, as tools/mexico.py reads it')

# name: longitude, latitude, whether the spot is only near, modern country
PLACES = {
    'Ajusco': (-99.205, 19.222, 1, 'MX'), 'Amecameca': (-98.766, 19.124, 0, 'MX'),
    'Atlixco': (-98.436, 18.908, 0, 'MX'), 'Ayotzingo': (-98.929, 19.209, 0, 'MX'),
    'Azcapotzalco': (-99.186, 19.487, 0, 'MX'), 'Aztatlán': (-105.42, 22.384, 1, 'MX'),
    'Calixtlahuaca': (-99.689, 19.336, 0, 'MX'), 'Cerro de la Estrella': (-99.09, 19.344, 0, 'MX'),
    'Chalco': (-98.897, 19.265, 0, 'MX'), 'Chapultepec': (-99.182, 19.42, 0, 'MX'),
    'Cholula': (-98.301, 19.057, 0, 'MX'), 'Coixtlahuaca': (-97.324, 17.724, 0, 'MX'),
    'Coyoacan': (-99.162, 19.35, 0, 'MX'), 'Cuernavaca': (-99.234, 18.919, 0, 'MX'),
    'Culhuacan': (-99.109, 19.337, 0, 'MX'), 'Ecatepec': (-99.052, 19.601, 0, 'MX'),
    'Huaquechula': (-98.545, 18.771, 0, 'MX'), 'Huejotzingo': (-98.407, 19.159, 0, 'MX'),
    'Itzamkanac': (-90.837, 18.122, 1, 'MX'), 'Ixtlahuaca': (-99.767, 19.569, 1, 'MX'),
    'Iztapalapa': (-99.093, 19.358, 0, 'MX'), 'Jaltepec': (-97.22, 17.321, 1, 'MX'),
    'Jiquipilco': (-99.608, 19.557, 0, 'MX'), 'Juchipila': (-103.117, 21.409, 0, 'MX'),
    'Mexicaltzingo': (-99.123, 19.358, 0, 'MX'), 'Mexico City': (-99.133, 19.433, 0, 'MX'),
    'Mexico City Metropolitan Cathedral': (-99.133, 19.434, 0, 'MX'), 'Mixquic': (-98.964, 19.225, 0, 'MX'),
    'Orizaba': (-97.1, 18.85, 0, 'MX'), 'Paso de Cortés': (-98.647, 19.087, 0, 'MX'),
    'Popocatépetl': (-98.623, 19.023, 0, 'MX'), 'Sacromonte of Amecameca': (-98.776, 19.127, 0, 'MX'),
    'San Juan de Ulúa': (-96.131, 19.209, 0, 'MX'), 'Santa Fe': (-99.265, 19.357, 1, 'MX'),
    'Tehuantepec': (-95.248, 16.318, 0, 'MX'), 'Templo Mayor': (-99.131, 19.435, 0, 'MX'),
    'Tenango del Aire': (-98.857, 19.158, 0, 'MX'), 'Tenochtitlan': (-99.131, 19.435, 0, 'MX'),
    'Tepeyac': (-99.116, 19.487, 0, 'MX'), 'Texcoco': (-98.883, 19.512, 0, 'MX'),
    'Tizaapan': (-99.19, 19.345, 1, 'MX'), 'Tlacotepec': (-99.671, 19.226, 1, 'MX'),
    'Tlalmanalco': (-98.801, 19.208, 0, 'MX'), 'Tlatelolco': (-99.138, 19.451, 0, 'MX'),
    'Tláhuac': (-99.003, 19.274, 0, 'MX'), 'Tula': (-99.342, 20.056, 0, 'MX'),
    'Tulancingo': (-98.363, 20.086, 0, 'MX'),
}


def columns(item, name, spans, heads):
    """One scan of this book: the letters of the French column alone."""
    found = []
    for no, leaf, page in leaves(item, name, spans):
        lines = []   # (left edge, height on the page, right edge, [(left, right, word)])
        for x in re.findall(r'<LINE[^>]*>(.*?)</LINE>', page, re.S):
            ws = [([int(n) for n in c.split(',')[:4]], html.unescape(w))
                  for c, w in re.findall(r'<WORD[^>]*coords="([\d,]+)"[^>]*>(.*?)</WORD>', x, re.S)]
            if ws:
                lines.append((min(c[0] for c, _ in ws), min(c[3] for c, _ in ws), max(c[2] for c, _ in ws),
                              [(c[0], c[2], w) for c, w in ws]))
        if not lines:
            found.append((no, leaf, ''))
            continue
        lines.sort(key=lambda a: a[1])
        # the gap between the columns: the widest strip near the middle that the fewest words cross
        over = {x: 0 for x in range(1200, 2200, 10)}
        for *_, ws in lines:
            for a, b, _ in ws:
                for x in range(max(1200, a // 10 * 10), min(2200, b + 1), 10):
                    over[x] += 1
        fewest, strips = min(over.values()), []
        for x in sorted(over):
            if over[x] == fewest:
                if strips and strips[-1][1] == x - 10:
                    strips[-1][1] = x
                else:
                    strips.append([x, x])
        g0, g1 = max(strips, key=lambda a: a[1] - a[0])
        middle = (g0 + g1) / 2
        # the notes begin with the first line that runs over the gap below the last line of the right column
        last = max([h for a, h, b, _ in lines if a > middle and b - a > 250], default=0)
        notes = min([h for a, h, b, ws in lines if a < g0 - 300 and b > g1 + 300 and len(ws) > 4 and h > last + 20
                     and not re.search(r'xih|a[ñn]os', ' '.join(w for *_, w in ws))], default=10 ** 9)
        french = [' '.join(w for a, _, w in ws if a > middle) for _, h, _, ws in lines if h < notes - 10]
        french = [x for i, x in enumerate(french) if i > 2 or not running_head(x, heads)]
        found.append((no, leaf, letters(''.join(french))))
    return indexed(item, found)


def named(y):
    """The Mexican name of a year of ours: 1519 was 1 Reed."""
    return f'{(y - 1519) % 13 + 1} {["Reed", "Flint", "House", "Rabbit"][(y - 1519) % 4]}'


def dated(code, words):
    """The date of a pick: (year, month or None, day or None, words for the text)."""
    y, *rest = map(int, code.split('-'))
    said = f'under the year {named(y)} ({y})'
    if len(rest) == 2:
        return y, rest[0], rest[1], words or f'{said}, on {rest[1]} {month_name(rest[0])}'
    return y, None, None, words or said + (f', in {month_name(rest[0])}' if rest else '')


def main():
    write(records(picks(PICKS), SCANS, PLACES, dated, TOLD, CITED, HEADS, columns), IDS, SOURCE, 'mexico.json')


# @C date | type | place (~: only near); label; “passage”; % words for the date; = words of the scan; ~ note
PICKS = '''
@C 1261 | violence | ~Amecameca
Chichimecs on the move storm a temple of soothsayers near Chalco and burn their diviner's gear
“They went and attacked their temple at Tlacapan; the fight ended at once and they never came back; they burned all
    the things of their soothsayer.”
= allèrent attaquer leur temple à Tlacapan ; la lutte prit aussitôt fin et ils ne retournèrent plus ; ils brûlèrent
    tous les objets de leur devin
~ The soothsayers were the Xochmeca and the Cocolca, who had settled there before them.

@C 1262 | other | ~Amecameca
The wandering Chichimecs wound a ‘red tiger’ on the hunt and lay it on a bed of straw
“The Chichimecs went hunting and wounded the red tiger; at once they put the tiger on a bed of straw.”
= les Chichimèques allèrent à la chasse et blessèrent le tigre rouge ; aussitôt ils mirent le tigre sur un lit de
    paille
~ A jaguar or a puma. The place was named after it.

@C 1269 | founding | Amecameca
Two Chichimec chiefs light a fire on the hill of Amaqueme, where Amecameca will stand
“The Chichimecs arrived on the hill of Amaqueme, where Atonaltzin and Tliltecatzin lit a fire.”
= les Chichimèques arrivèrent sur le mont Amaquémé, où Atonaltzin et Tliltécatzin allumèrent du feu
~ In 1368 the chronicler, who came from the town, counts a hundred years since its beginning.

@C 1274 | other | ~Tula
Over the sea on turtle shells, then through snow: the ancestors of Chalco come to Tula
“They crossed the great sea again, hurried to visit Acihuatlmichintlaco, made use of big shells and turtle shells and
    travelled over the sea. … There it snowed on them; they stayed in this place for a year, in the year 3 Rabbit,
    1274.”
= ils traversèrent de nouveau la grande mer, se hâtèrent d'aller visiter Acihuatlmichintlaco et firent usage de grands
    coquillages, de carapaces de tortue et parcoururent la mer
= où il neigea sur eux ; ils séjournèrent dans cet endroit pendant un an, en l'année 3 lapin
~ The legend of the Tlacochcalca, who then lived at Tula for twenty-one years.

@C 1299 | battle | Chapultepec
Attacked from four sides at Chapultepec, the Mexica lose their first king
“The Mexica were skilfully surrounded and overpowered at Chapultepec, when they were attacked at four points and their
    first sovereign, Huitzilihuitl the Elder, was taken by the Culhua and led to Culhuacan, where they put him to
    death.”
= furent enveloppés et soumis adroitement les Mexicains à Chapultépec, lorsqu'ils furent attaqués sur quatre points et
    que leur premier souverain, Huitzilihuitl, l'ancien, fut pris par les Culhuas et conduit à Culhuacan où ils le
    mirent à mort
~ They had been at Chapultepec for twenty years.

@C 1299 | politics | ~Tizaapan
Driven to Tizaapan, the Mexica bind up their years a fifth time and choose Tenoch to lead them
“It was there that they made the fifth binding of the years. … It was from this year 2 Reed on that the Mexica chose
    Tenochtzin at Tizaapan Culhuacan as military chief, that is, as general of them all.”
= C'est là qu'ils firent la cinquième ligature des années
= Ce fut dès cette dite année 2 roseau que les Mexicains élurent à Tiçaapan Culhuacan Tenochtzin chef militaire,
    c'est-à-dire généralissime
~ Every fifty-two years the years were “bound” and a new fire was lit. Tenochtitlan bears the name of Tenoch.

@C 1307 | death | ~Huaquechula
The new lord of Amaquemecan dies while fasting, before his first year is out
“But he governed only one year; he died while fasting at Quauhquechollan; it was at the end of the year 10 Reed that
    he breathed his last.”
= Mais il ne gouverna qu'une seule année ; il mourut en jeûnant à Quauhquechollan ; ce fut à la fin de l'année 10
    roseau qu'il expira
~ He was Acxitzin, a son of the founder Atonaltzin. A brother followed him.

@C 1307 | politics | Culhuacan
King Coxcoxtli of Culhuacan dies, and with him the kingship: only a captaincy is left
“The noble Coxcoxtli died, who was sovereign of Culhuacan; he had governed for twenty-seven years; there the
    sovereignty of Culhuacan ended, which was then only a captaincy.”
= mourut le noble Coxcoxtli qui était souverain de Culhuacan ; il avait gouverné durant vingt-sept ans ; là finit la
    souveraineté de Culhuacan, qui ne fut qu'une capitainerie

@C 1307 | religion | ~Chalco
The Tlacochcalca set up a block for human sacrifice and a stone wheel for captives
“The Tlacochcalca set up the techcatl and the temalacatl that served them to sacrifice the prisoners at Xinpacoyan or
    Xalticpac.”
= les Tlacochcalcas établirent le techcatl et le temalacatl qui leur servaient à immoler les prisonniers à Xinpacoyan
    ou Xalticpac
~ On the techcatl the victim was stretched out; to the temalacatl a captive was tied to fight for his life.

@C 1323 | violence | Chalco
A great man is cut to pieces at Chalco, ‘nobody knows for what reason’
“There a great man, Chalchiuhtlatonac, was cut to pieces, nobody knows for what reason.”
= là fut mis en morceaux un grand personnage Chalchiuhtlatonac, on ne sait pour quel motif
~ In the same year his people, the Tlacochcalca, raised a temple to Tezcatlipoca there.

@C 1323 | war | ~Mexicaltzingo
The lords of Chalco drive the Mexica out of Tizaapan, weapons in hand, after twenty-five years
“They went and pursued, weapons in hand, the Mexica Aztecs of Culhuacan Tizaapan, where they had been for twenty-five
    years; … at once these went and settled at Mexicatzinco.”
= ils allèrent poursuivre les armes à la main les Mexicains Aztèques de Culhuacan-Tiçaapan où ils étaient depuis
    vingt-cinq ans
= aussitôt ils allèrent s'établir à Mexicatzinco
~ Two years later they founded Tenochtitlan.

@C 1324 | war | Chalco
Two peoples of Chalco begin the war of flowers
“In this year the war of flowers was undertaken by the Chalca Acxoteca and the Tlacochcalca; they waged it happily.”
= En cette dite année, fut entreprise la guerre des fleurs par les Chalcas Acxotèques et les Tlacochcalcas ; ils la
    firent heureusement
~ Battles by agreement, to try out warriors and to win captives for the gods.

@C 1335 | disaster | Chalco
A fourth year without rain at Chalco, except on one people's fields: even their god is afraid
“It was the fourth year in which it did not rain among the Chalca; but people say that, while they were without rain,
    it rained only on the lands of the Tlacochcalca … the famine had lasted four years, so that the devil Tezcatlipoca
    was frightened by it.”
= C'est la quatrième année durant laquelle il ne plut pas chez les Chalcas ; mais on dit que pendant qu'ils furent
    sans pluie, il ne plut que sur les terres des Tlacochcalcas
= la famine avait duré quatre ans au point que le diable Tezcatlipoca en fut effrayé
~ Tezcatlipoca was the god of the Tlacochcalca; the chronicler, a Christian, calls him the devil.

@C 1336 | religion | ~Amecameca
The Chalca fetch their neighbours' god Tezcatlipoca, who travels in a small cage
“Then all the Chalca went to take the devil and called him; they drew him along, went with him at once and took him
    out of a small cage.”
= tous les Chalcas allèrent prendre et appelèrent le diable ; ils l'entraînèrent, l'accompagnèrent aussitôt et le
    tirèrent d'une petite cage
~ The prince of Amaquemecan who came out to meet the god was made a high lord for it.

@C 1340 | ruler | Amecameca
Princess Xiuhtoztzin takes over at Tzacualtitlan Tenanco: ‘nobody reigned then’
“Nobody reigned then, for the princess Xiuhtoztzin was installed … she was a daughter of the monarch Cuahuitzatzin.”
= Alors nul ne régna, car fut installée la princesse Xiuhtoztzin
= elle était fille du monarque Cuahuitzatzin
~ Tenanco was one of the lordships of Amaquemecan. She held it until her death in 1348, and her son after her.

@C 1347 | disaster | Popocatépetl
Popocatépetl smokes, for the first time that the people of Chalco can remember
“It was then too that the Tlacochcalca Chalca saw for the first time the mountain smoke that is today called
    Popocatépetl and was once called Xalliquehuac; … but in the old days it did not stay long without an eruption.”
= C'est alors aussi que pour la première fois les Tlacochcalcas Chalcas virent fumer la montagne nommée aujourd'hui
    Popocatépetl, qui autrefois était appelée Xalliquéhuac
= mais anciennement elle ne restait pas longtemps sans faire éruption
~ The new name means “smoking mountain”.

@C 1351 | religion | Tenochtitlan
Tenochtitlan binds up its years for the first time: old men drill the new fire before all
“For the first time the old Mexica called Tenochca made the binding of the years in the lagoon at Tenochtitlan; it was
    there that the old men lit fire with the fire drill; in the place where they took the new fire they were
    surrounded by the people.”
= pour la première fois les anciens Mexicains appelés Ténochcas firent la ligature des années dans la lagune à
    Ténochtitlan, c'est là que les anciens allumèrent du feu avec le tlecuahuitl ; dans le lieu où ils prirent le feu
    nouveau, ils étaient entourés des gens du peuple

@C 1363 | death | Tenochtitlan
Tenoch dies after sixty-five years at the head of the Mexica, who see Popocatépetl smoke
“In this year 1 Reed Tenochtzin died at Mexico Tenochtitlan; … he had commanded for sixty-five years. Then also the
    Mexica saw Popocatépetl smoke for the first time.”
= En cette dite année 1 roseau, mourut Ténochtzin à Mexico-Ténochtitlan
= qu'il avait commandé pendant soixante-cinq ans. Alors aussi les Mexicains virent pour la première fois fumer le
    Popocatepetl
~ Other counts put his death in 1375 or 1376. For three years after it, says the chronicle, nobody governed the city.

@C 1367 | battle | ~Iztapalapa
The lord of Amaquemecan leads Chalco to war and dies on his rich banner and shield
“One day Cacamatzin subdued a league of land, then he went back to Techichco, where the Tepaneca reached him,
    fighting. … He was taken and killed; he died on his rich banner and his shield set with precious metal.”
= Un jour Cacamatzin soumit une lieue de pays, puis il retourna audit Techixco où les Tépanèques l'atteignirent en
    combattant
= il fut pris et tué ; il mourut sur son riche drapeau et son bouclier garni de métal précieux

@C 1376 | war | Chalco
In the war of flowers the lords who catch each other let go again: only the vassals die
“When the Mexican lords had caught up with the Chalca, they left them and went back home to Mexico. In the same way,
    when the chiefs of the Chalca had caught up with the Mexicans, they left them and went back home to Chalco. It was
    only the vassals who perished.”
= Lorsque les seigneurs Mexicains avaient atteint les Chalcas, ils les laissaient et retournaient chez eux à México
= Ce n'était que les vassaux seuls qui périssaient

@C 1398 | birth | Tenochtitlan
One father, two mothers, one morning: Tlacaelel is born before sunrise, Moctezuma I after it
“Moteuczoma the Elder … came into the world at the moment when the sun was already up … and Tlacaeleltzin was born in
    the morning at the moment when, as we say, the sun was about to rise, so that he was the elder.”
= qui vint au monde au moment où le soleil était déjà élevé
= Tlacaelleltzin qui naquit le matin au moment où, comme nous disons, le soleil allait se lever, de sorte qu'il fut
    l'aîné
~ Their father was king Huitzilihuitl. Moctezuma became king in 1440 and Tlacaelel his great counsellor.

@C 1403 | violence | Tláhuac
The Mexica beat the people of Mizquic and Cuitlahuac with sticks and sink their boats
“The Mexica struck the people of Mizquic and of Cuitlahuac on the head, punished them with the stick and shipwrecked
    them in the lagoon called Tlatatacco … and yet the people of Mizquic and Cuitlahuac did not die of it.”
= les Mexicains frappèrent à la tête, châtièrent avec le bâton des Mizquicas et des Cuitlahuacas, ils les firent
    naufrager dans la lagune appelée Tlatatacco
= cependant les Mizquicas et les Cuitlahuacas n'en moururent pas
~ It frightened the Chalca so much that some of them moved south for eight years.

@C 1407 | politics | Tenochtitlan
Slandered by the stewards of the maize, the lords of Chalco are to die by Mexico's order
“The stewards deceived king Huitzilihuitl when they talked with him, for they accused the chiefs of the Chalca. … At
    once [he and his captains] sent commissioners to order the Mexica to put the chiefs of Chalco to death.”
= les intendants trompèrent dans leur entretien le roi Huitzilihuitl, car ils accusèrent les chefs chalcas
= ils envoyèrent aussitôt des commissaires pour ordonner aux Mexicains de mettre à mort les chefs de Chalco

@C 1407 | politics | Chalco
‘Shall I wait here for death?’: warned in time, one lord of Chalco after the other flees
“Toteociteuctli, the first of the lords, heard that they were going to kill them. He said: ‘Has not my kinsman still a
    little land? Shall I wait here for death?’ And so he went and took refuge in the place named Totomihuacan.”
= Toteociteuhctli, le premier des seigneurs, apprit qu'on allait les tuer, il dit : Mon parent n'a-t-il pas encore un
    peu de terre ? Attendrai-je ici la mort ? De sorte qu'il alla se réfugier dans le lieu nommé Totomihuacan
~ The Mexica looked for them everywhere in vain, and put the stewards who had slandered them in their places.

@C 1410 | politics | Coyoacan
Coyoacan gets its first king, fetched from Azcapotzalco: Maxtla, a son of old Tezozomoc
“The people of Coyoacan went to ask his father for him, so that he might be the sovereign of them all; so this
    kingship began, for nobody had been king before, and the people of Coyoacan had only had a principal chief.”
= les Cuyohuaques allèrent le demander à son père, pour qu'il fût le souverain de tous les Cuyohuaques ; ainsi
    commença cette royauté, car nul d'abord n'avait été roi et les Cuyohuaques n'avaient eu qu'un chef principal

@C 1410 | politics | ~Tenochtitlan
The towns of Anahuac threaten war over the lords of Chalco, and the king of Mexico gives way
“When Huitzilihuitl and Itzcohuatzin had heard the people of Anahuac say that they would come and make war, they were
    both extremely frightened and said: ‘We do not know where the lords of Chalco have gone, but people came and
    deceived us … let these boors who came to deceive us be put to death.’”
= lorsque Huitzilihuitl et Itzcohuatzin eurent entendu les Anahuacas disant qu'ils iraient faire la guerre, ils furent
    l'un et l'autre extrêmement effrayés et dirent : Nous ne savons pas où sont allés les seigneurs de Chalco, mais
    ils sont venus nous tromper
= que ces manants, qui sont venus nous tromper, soient mis à mort
~ The stewards who had slandered the lords were killed, and even the babies of their families in the cradle.

@C 1413 | violence | ~Amecameca
After twenty-six years a lord of Amaquemecan is murdered and dies ‘horribly’
“In this year, 12 House, 1413, Ecatzin was murdered; he perished horribly; he had governed Tecuanipan for twenty-six
    years.”
= mourut assassiné Ecatzin, il périt affreusement ; il avait gouverné Técuanipan durant vingt-six ans
~ Tecuanipan was one of the lordships of Amaquemecan.

@C 1415 | war | Chalco
The war of flowers turns deadly: the lords of Mexico and Chalco no longer let each other go
“Then the war of Atenco took place, which was a furious and murderous war; there the war of flowers ended; the Mexican
    lords no longer let go the Chalca whom they caught … there ended this war of flowers, which had lasted forty
    years.”
= Alors eut lieu la guerre d'Atenco, qui fut aussi une guerre furieuse et meurtrière ; là finit la guerre des fleurs,
    les seigneurs mexicains ne laissaient plus les Chalcas qu'ils atteignaient
= là finit ladite guerre des fleurs qui avait duré quarante ans

@C 1418 | violence | Chalco
A king is killed on the ball court, ‘perhaps because he had won or because he had lost’
“He was playing ball in the consecrated place when all the players killed him, perhaps because he had won or because
    he had lost; the old Tlacochcalca have mentioned nothing of it.”
= il jouait à la balle dans le lieu consacré lorsque tous les joueurs le tuèrent parce que peut-être il avait gagné ou
    qu'il avait perdu ; les anciens Tlacochcalcas n'en ont rien mentionné
~ He was Teciuhtzin, for six years lord of Opochhuacan in Chalco.

@C 1418 | violence | Texcoco
From a tree the young Nezahualcoyotl watches his father, the king of Texcoco, being killed
“Nezahualcoyotzin Acolmiztli took refuge on the trunk of a tree and so saw his father Ixtlilxochitzin murdered by the
    Chalca and the Tepaneca.”
= se réfugia sur le tronc d'un arbre et vit ainsi son père Ixtlilxochitzin assassiné par les Chalcas et les Tépanèques
~ The order came from Tezozomoc, the old king of Azcapotzalco.

@C 1418 | politics | Amecameca
‘The renouncer’: an elder brother steps back from the throne of Tenanco for the younger
“His elder brother Chimalpahintzin the Elder should have reigned, but that did not happen; he withdrew, so that he was
    called Chimalpahintzin the Elder, the renouncer, and it was to his younger brother, Cuauhtlehuanitzin, that the
    kingship was given.”
= son frère aîné Chimalpahintzin, l'ancien, aurait dû régner, mais cela n'eut pas lieu ; il se retira, de sorte qu'il
    s'appela Chimalpahintzin, l'ancien, le renonciateur, et c'est à son dit jeune frère, Cuauhtléhuanitzin, que fut
    donnée la royauté
~ The chronicler, born in 1579, bore the names of both: Chimalpahin Cuauhtlehuanitzin.

@C 1426 | ruler | Azcapotzalco
Old Tezozomoc of Azcapotzalco dies after sixty years, and Maxtla kills to be king the sooner
“Tezozomoctli the Elder died, sovereign of Azcapotzalco, who had governed for sixty years; … [Maxtlaton] did not fear
    to have people killed so as to be installed more quickly.”
= mourut Téçoçomoctli, l'ancien, souverain d'Azcaputzalco, qui avait gouverné durant soixante ans
= il ne craignit pas de faire périr des gens pour être plus vite installé
~ Maxtla had been king of Coyoacan and left that town to his own son.

@C 1427 | violence | Tlatelolco
The king of Tlatelolco is hanged and his skull smashed, and war with the Tepaneca begins
“They hanged him and smashed his head with blows of a stick; it was again the Tepaneca of Tlacopan who killed him.
    Because of them the war broke out that took place between the Mexica and the Tepaneca.”
= On le pendit et on lui fracassa la tête à coups de bâton ; ce sont aussi les Tépanèques Tlacopanèques qui le
    tuèrent. C'est à cause d'eux qu'éclata la guerre qui eut lieu entre les Mexicains et les Tépanèques
~ He was Tlacateotzin. The year before the Tepaneca had murdered Chimalpopoca, the young king of Tenochtitlan.

@C 1428 | politics | Chalco
A lord of Chalco lets the captive princes of Mexico escape death, and their guards die for them
“But the Mexican princes escaped; it was Cuateotzin, … sovereign of Itzcahuacan, who freed them and took them out of
    prison. … The guards of the prison paid for them and were killed in the presence of the twenty-five lords.”
= mais les princes mexicains s'échappèrent ; ce fut Cuatéotzin, tlatquic, souverain d'Itzcahuacan-Tlacochcalco-Atenco,
    qui les délivra et les tira de prison
= gardiens de la prison, payèrent pour eux et furent tués en présence des vingt-cinq seigneurs
~ One of them was Moctezuma, who became king of Mexico twelve years later and made war on Chalco.

@C 1428 | ruler | Ecatepec
A baby still in the cradle is made king of Ecatepec
“Then also Chimalpilli the Elder was installed as sovereign of Ecatepec; he was still in the cradle when he was
    installed.”
= fut installé Chimalpilli, l'ancien, comme souverain d'Ecatepec ; il était encore au berceau quand il fut installé

@C 1429 | war | Azcapotzalco
The Mexica will not listen to excuses, destroy Azcapotzalco and share out its land
“The Mexica took up arms, the Tepaneca went to make their excuses; the Mexica did not want to listen to them, so that
    the town was destroyed and the Mexica divided the land of Azcapotzalco among themselves.”
= les Mexicains s'armèrent, les Tépanèques allèrent s'excuser ; les Mexicains ne voulurent pas les écouter, de sorte
    que la ville fut détruite et que les Mexicains se partagèrent la terre d'Azcaputzalco

@C 1429 | politics | Amecameca
King Maxtla begs all the lords of Chalco for help against Mexico, and they refuse it
“He went to gather the chiefs of all the towns and urged them to help him in the war against the Mexica Tenochca. But
    the chiefs of the Chalca let him know that they did not want to lend him help.”
= il alla rassembler les chefs de toutes les villes et les excita à l'aider dans la guerre contre les
    Mexicains-Ténochcas. Mais les chefs chalcas lui firent savoir qu'ils ne voulaient pas lui prêter du secours

@C 1430 | war | ~Ajusco
Moctezuma catches the great soothsayer of the Otomi, and king Maxtla weeps over it
“Moteuczoma Ilhuicaminatzin took the great soothsayer of the Otomi, and Maxtlaton wept over it.”
= Moteuhcçoma Ilhuicaminatzin prit le grand devin des Otomis, et Maxtlaton en pleura
~ Before that Maxtla had won a fight at Axochco, now Ajusco. In the same year the Mexica subdued Xochimilco.

@C 1431 | death | Coyoacan
King Maxtla steals into the ball court by night with sorcerers and is never seen again
“Maxtlaton was extremely distressed, went at once into the ball court, stole away in the night and went with the
    sorcerers. … King Maxtlaton died in the ball court, so that he was never seen again.”
= Maxtlaton s'affligea extrêmement, alla aussitôt dans le jeu de balle, se déroba dans la nuit et accompagna les
    sorciers
= Le roi Maxtlaton mourut dans le jeu de balle, de sorte qu'on ne le revit plus

@C 1431 | politics | Tenochtitlan
Back from Coyoacan as victors, the captains of Mexico give one another titles
“After their triumph at Coyoacan the Mexican lords came back, the great men put themselves at the head of affairs and
    at once gave themselves titles.”
= Après avoir triomphé à Cuyohuacan, les seigneurs mexicains revinrent, les grands se mirent à la tête des affaires et
    s'attribuèrent aussitôt des titres
~ Tlacaelel, Moctezuma and two others became the four assessors of king Itzcoatl; seventeen more got a title for
    bravery.

@C 1431 | battle | Texcoco
A war of half a day: the Mexica beat Texcoco, and it is over by mealtime
“The struggle lasted only half a day and stopped at the moment of eating; the people of Texcoco went home; it was
    Nezahualcoyotzin who caused their defeat, and it was the Mexica Tenochca who won.”
= la lutte ne dura que la moitié d'une journée et cessa au moment de manger ; les Tetzcucans rentrèrent chez eux ; ce
    fut Néçahualcoyotzin qui causa leur défaite, et ce furent les Mexicains-Ténochcas qui l'emportèrent
~ In the same year Nezahualcoyotl, thirty years old, became king of Texcoco.

@C 1431 | battle | Tlatelolco
Tenochtitlan beats its neighbour Tlatelolco for the first time
“The Mexica beat the Tlatelolca, who were governed at that moment by Quauhtlahtohuatzin; the Tlatelolca were beaten
    then for the first time; it was the Tenochca who triumphed.”
= les Mexicains vainquirent les Tlatilulcas qui étaient en ce moment gouvernés par Quauhtlahtohuatzin ; les
    Tlatilulcas furent alors battus pour la première fois ; ce furent les Ténochcas qui triomphèrent

@C 1432 | war | Mixquic
The Mexica wipe out the warriors of Quauhquechollan and destroy Mizquic on the lake
“The Mexica beat the people of Quauhquechollan, so well that these disappeared in the fight. Then also the Mexica beat
    the people of Mizquic and destroyed them; that happened under Itzcohuatzin.”
= les Mexicains vainquirent les Quauhquecholtèques, si bien que ceux-ci disparurent dans la lutte. Alors aussi les
    Mexicains vainquirent les gens de Mizquic et les détruisirent ; cela se passa sous Itzcohuatzin
~ The next year it was the turn of Cuitlahuac, now Tláhuac.

@C 1439 | war | Cuernavaca
Beaten by the Mexica, Cuauhnahuac carries tribute to king Itzcoatl's house for a year
“The people of Quauhnahuac fell, beaten by the Mexica; after their defeat they carried tribute for a year to the
    dwelling of Itzcohuatzin, sovereign of Tenochtitlan.”
= tombèrent les Quauhnahuacas, vaincus par les Mexicains ; après leur défaite, ils portèrent pendant un an des tributs
    à la demeure d'Itzcohuatzin

@C 1440 | politics | Chalco
Prince Moctezuma stays with the lords of Chalco, in case Mexico should lose its war
“Prince Moteuczoma the Elder … came here so as not to be at Tenochtitlan in case the Mexica should succumb, and at the
    same time so that [the lords of Chalco] should carry the engines of war to overthrow the Tepaneca.”
= vint ici pour ne pas être à Ténochtitlan, dans le cas où les Mexicains viendraient à succomber
= transportassent les engins de guerre pour renverser les Tépanèques

@C 1440 | death | Tenochtitlan
King Itzcoatl dies, a king's son by a seller of herbs who made Mexico great
“His mother had come to Azcapotzalco Quauhcaltitlan as a simple seller of edible herbs, and although her son was
    illegitimate, he was none the less the mighty Itzcohuatzin.”
= sa mère était venue à Azcaputzalco-Quauhcaltitlan simple marchande d'herbes comestibles, et quoique son fils fût
    illégitime, il n'en fut pas moins le puissant Itzcohuatzin
~ He had reigned for fourteen years. The chronicle gives the greater part in his wars to his nephew Tlacaelel, who
    “never sought to be mighty in the city of Tenochtitlan”.

@C 1443 | violence | Chalco
The lord of Opochhuacan is butchered in his palace, perhaps for his friendship with Mexico
“Totequixtzin was killed, massacred in his palace … it is not well known for what reason; perhaps it is because he had
    made friends with Moteuczoma the Elder, … king of Mexico, and with Nezahualcoyotzin.”
= fut tué, massacré dans son palais Totéquixtzin
= on ne sait pas bien pour quel motif ; c'est que peut-être il avait lié amitié avec Moteuhcçoma, l'ancien,
    Ilhuicaminatzin, roi de México, et avec Néçahualcoyotzin

@C 1443 | politics | Amecameca
A rich commoner marries a princess and is made king; the true heirs are beaten to death
“He was only a great lord and by no means a prince, but he was very rich, and because of his riches he had been
    brought into the palace by two princes of Atlauhtlan. … They were put to death with clubs.”
= il n'était que grand seigneur et nullement prince, mais il était très riche, et à cause de ses richesses il avait
    été introduit dans le palais par deux princes d'Atlauhtlan
= on les fit mourir en les assommant
~ The two dead were the very princes who had brought him in, sons of the last king. Atlauhtlan was a lordship of
    Amaquemecan.

@C 1444 | violence | Chalco
Burned out of his palace, bound and beaten: a lord of Chalco is killed, for what nobody knows
“They set fire to his palace and drove him out of it; they bound his hands and feet and struck him on the belly until
    his entrails came out. … It is not well known what [he and another] had done.”
= on mit le feu à son palais et on l'en fit sortir ; on lui lia les mains et les pieds, on le frappa sur le ventre, au
    point que ses entrailles sortirent
= on ne sait pas bien ce qu'ils avaient fait
~ He was Cuateotl, who in 1428 had let the captive princes of Mexico escape. The chronicle knows the names of the
    murderers: Tohto, Quecholmitl and Huahua.

@C 1446 | disaster | ~Tenochtitlan
Locusts come down on the Valley of Mexico and eat up all the fruits of the earth
“Locusts fell, which did great damage; there was want, they ate all the fruits of the earth.”
= tombèrent des sauterelles qui firent des ravages ; il y eut disette, elles mangèrent tous les fruits de la terre

@C 1446 | war | Chalco
Mexico wants stones from Chalco for its god's temple, and the great war begins
“Already then Moteuczomatzin the Elder … had asked for stones, so that the Mexica might soon raise a temple to their
    god Huitzilopochtli at Tepehualpan. That is why the lords of Chalco became angry.”
= avaient demandé des pierres afin que les Mexicains élevassent bientôt un temple à leur dieu Huitzilopochtli à
    Tépéhualpan. C'est pour cela que les seigneurs de Chalco s'irritèrent
~ Chalco held out for nineteen years.

@C 1450 | disaster | ~Chalco
Hard frost kills the crops of the Valley of Mexico, and five years of hunger begin
“Then it froze extremely, so that there was want for five years, and in this first year there was nothing to eat.”
= il gela extrêmement, de sorte qu'il y eut disette durant cinq ans et que cette première année-là il n'y eut rien à
    manger

@C 1450 | war | ~Tulancingo
King Nezahualcoyotl of Texcoco subdues Tulancingo
“Nezahualcoyotzin Acolmiztli, king of Texcoco Acolhuacan, beat the people of Tulantzinco, who became his vassals.”
= roi de Tetzcuco-Acolhuacan, vainquit les habitants de Tullantzinco, qui devinrent ses vassaux

@C 1451 | disaster | Chalco
In the second year of hunger wild beasts and vultures eat people at Chalco
“Then there also appeared at Chalco wild beasts and vultures that devoured people; so that everywhere, in the towns,
    in the woods, in the fields, young men and girls died; their flesh, which had become like old skin, was full of
    wrinkles; the famine was extreme.”
= alors aussi parurent à Chalco des bêtes féroces et des zopilotes qui dévorèrent des personnes ; de sorte que
    partout, dans les villes, dans les bois, dans les campagnes moururent des jeunes gens, des jeunes filles ; leur
    chair devenue semblable à une vieille peau était pleine de rides ; la famine fut extrême

@C 1454 | disaster | Tenochtitlan
The year One Rabbit: starving Mexicans sell themselves, and Totonacs buy them for maize
“For four years there was nothing to eat anywhere in the country, so that the old Mexicans sold themselves, and two
    parts of them, they say, gave themselves into bondage. That is why the Totonacs above all came to buy Mexicans
    with maize.”
= partout dans le pays durant quatre ans il n'y eut rien à manger, de sorte que les anciens Mexicains se vendirent, et
    que deux parties, dit-on, se donnèrent en servitude. C'est pour cela que les Totonaques principalement vinrent
    acheter des Mexicains avec du maïs
~ People lay down in holes and died, and the vultures ate them, for there was nobody to bury them.

@C 1454 | invention | Chapultepec
Nezahualcoyotl has the aqueduct from Chapultepec begun, to bring water to Tenochtitlan
“Then the people of Texcoco also came to begin the building of the aqueduct at Chapultepec. It was Nezahualcoyotzin,
    sovereign of Acolhuacan, who gave the order to make it, so that the water might reach Mexico Tenochtitlan and
    serve his uncle, king Moteuczoma.”
= Alors aussi les Tetzcucans vinrent commencer la construction de l'aqueduc à Chapultépec. Ce fut Néçahualcoyotzin,
    souverain d'Acolhuacan, qui donna l'ordre de le faire, pour que l'eau arrivât à Mexico-Ténochtitlan et servît à
    son oncle le roi Moteuhcçoma

@C 1455 | religion | ~Cerro de la Estrella
The Mexica bind up their years for the eighth time since Aztlan, near Iztapalapa
“It was for the eighth time that the old Mexica Chichimecs tied their years again since they had left their home of
    Aztlan; it was on the Huixachtecatl, the mountain of Itztapallapan, that the fire was made.”
= c'était pour la huitième fois que les anciens Mexicains Chichimèques renouaient leurs années depuis qu'ils avaient
    quitté leur demeure d'Aztlan ; ce fut sur le Huixachtecatl, montagne d'Itztapallapan, que se fit le feu
~ That year it rained much, and there was food in plenty again.

@C 1456 | epidemic | ~Chalco
Food in great plenty at last, but the plague rages, and mice eat up a great deal
“Then there was a very great plenty of food, and the plague raged extremely. … Then also the mice devoured many
    things, there were very many of them.”
= il y eut une très grande abondance de vivres, et la peste sévit extrêmement
= Alors aussi les souris dévorèrent beaucoup de choses, il y en avait extrêmement
~ Which disease it was the chronicle does not say.

@C 1456 | war | Amecameca
The Mexica reach the entrance of Amecameca but cannot force their way in
“Then also the Mexica went to subdue the country of Panohuayan and carried the war to the entrance of Amaquemecan
    Chalco; they went back at once to Panohuayan, for they had not been able to get into the town of Amaquemecan.”
= Alors aussi les Mexicains allèrent soumettre le pays de Panohuayan et portèrent la guerre jusqu'à l'entrée
    d'Amaquémécan-Chalco ; ils retournèrent de suite à Panohuayan n'ayant pas pu pénétrer dans la ville d'Amaquemecan

@C 1457 | religion | ~Chalco
In the middle of the war the god Tezcatlipoca appears among the agaves
“There appeared among the magueys the devil who was called Tezcatlipoca; he was the god of the Tlacochcalca,
    Nonohualca and Teotlixca, whom he accompanied to war.”
= parut au milieu des magueys le diable qu'on appelait Tezcatlipoca ; c'était le dieu des
    Tlacochcalcas-Nonohualcas-Téotlixcas qu'il accompagnait à la guerre

@C 1458 | war | Coixtlahuaca
Moctezuma I conquers Coixtlahuaca in the Mixteca, and a stone wheel is set up for the captives
“The Mexica set up the temalacatl on which they were to sacrifice the captives. Then Moteuczoma the Elder … conquered
    Cohuayxtlahuacan; he subdued also the people of Tepozcolollan.”
= les Mexicains établirent le temalacatl sur lequel ils devaient immoler les captifs. Alors Moteuhcçoma, l'ancien,
    Ilhuicaminatzin conquit Cohuayxtlahuacan ; il soumit aussi alors les habitants de Tepozcolollan

@C 1458 | religion | Amecameca
Two princes of Amaquemecan whip themselves with rods and do penance in the war against Mexico
“The princes of Amaquemecan, Aocuantzin the Elder … and Cohuaçacatzin … struck themselves with rods and did penance.”
= les princes d'Amaquémécan, Aocuantzin, l'ancien, seigneur des Chichimèques, et Cohuaçacatzin, teohuateuhctli, se
    frappèrent de verges et firent pénitence

@C 1459 | violence | Amecameca
Lords of Tlalmanalco are cut into five pieces each at the temple on the hill of Amaqueme
“Five or six lords of Tlalmanalco were maimed; of the body of each of them five pieces were made by cutting the
    joints; they cut through their necks, both arms at the elbows and the legs at the knees; it was on the hill
    Amaqueme, where the temple was, that this took place.”
= On mutila cinq ou six seigneurs de Tlalmanalco, du corps de chacun d'eux on fit cinq morceaux, en coupant les
    articulations, on leur trancha le cou, les deux bras aux coudes et les jambes aux genoux ; c'est bien sur le mont
    Amaquémé où était le temple
~ They had dealt with Moctezuma behind the back of the other lords of Chalco. Their leader fled to Mexico.

@C 1462 | violence | Amecameca
Eight lords of Mexico are captured by the chiefs of Amaquemecan and killed in their town
“The chiefs of Amaquemecan took prisoner some Mexican lords … who were killed at Amaquemecan Chalco. The war of Chalco
    goes on; all the Mexicans take part in it.”
= les chefs Amaquémèques firent prisonniers des seigneurs mexicains
= qui furent tués à Amaquémécan-Chalco. La guerre de Chalco continue ; tous les Mexicains y prennent part

@C 1464 | war | Amecameca
For the first time the Mexica come up the hill of Amaqueme and shoot arrows at the god's house
“For the first time the Mexica went up on the hill Amaqueme and shot arrows at the dwelling of the devil whom the old
    Amaquemeque Chalca worshipped.”
= pour la première fois les Mexicains allèrent sur le mont Amaquémé et lancèrent des flèches contre la demeure du
    diable qu'adoraient les anciens Amaquémèques-Chalcas

@C 1464 | disaster | ~Chalco
Drought and burning heat at Chalco: nobody sows, and the wind throws down great trees
“Then there was also an extreme drought, there was burning heat, nothing was sown, and the wind made great trees
    fall.”
= Alors aussi il y eut une extrême sécheresse, il fit des chaleurs ardentes, on ne sema pas, et le vent fit tomber de
    grands arbres

@C 1465 | war | Amecameca
Chalco falls after nineteen years of war: attacked at sunrise, ‘our friends’ by mealtime
“Then the Mexica attacked us by ourselves, the inhabitants of Amaquemecan, at sunrise, and hardly at the hour of the
    meal the Mexica had become our friends.”
= Alors les Mexicains nous attaquèrent en particulier nous, habitants d'Amaquémécan, au lever du soleil, et, à peine à
    l'heure du manger, les Mexicains étaient devenus nos amis
~ The lords of Chalco had fled over the mountains to Huexotzinco. The chronicler writes “us”: it was his town.

@C 1466 | invention | Chapultepec
After thirteen years of work the water of Chapultepec flows into Mexico
“The water of Chapultepec came to Mexico; the people of Texcoco led it there by order of Nezahualcoyotzin; the
    aqueduct had been finished after thirteen years of work.”
= arriva à México l'eau de Chapultepec, les Tetzcucans l'y conduisirent sur l'ordre de Néçahualcoyotzin ; l'aqueduc
    avait été terminé au bout de treize ans de travail

@C 1467 | culture | Templo Mayor
The Mexica take up again the building of the great temple of Huitzilopochtli
“Then began the resumption of the works of building the dwelling of the devil Huitzilopochtli, which the Mexica
    Tenochca raised.”
= commença la reprise des travaux de construction de la demeure du diable Huitzilopochtli, qu'élevèrent les
    Mexicains-Ténochcas

@C 1468 | death | Tenochtitlan
King Moctezuma I dies after 29 years; Axayacatl is chosen before his two elder brothers
“Moteuczoma the Elder … died, who had governed Tenochtitlan for twenty-nine years; … [he had named] Axayacatl before
    his two elder brothers Tizocic and Ahuitzotl, because he was a great warrior and a famous captain.”
= mourut Moteuhcçoma, l'ancien, Ilhuicaminatzin Chalchiuhtlatonac, qui avait gouverné Ténochtitlan durant vingt-neuf
    ans
= Axayacatl, avant ses deux frères aînés Tiçocic et Ahuitzotl, parce qu'il était grand guerrier et illustre capitaine
~ Both brothers became kings after him.

@C 1469 | violence | Tlatelolco
The king of Tlatelolco dines on his own envoys: Tenochtitlan has them cooked and invites him
“They went at once to invite king Moquihuix and some other Tlatelolca to a feast, who also came and ate their
    ambassadors, not knowing that the Tenochca had had them killed.”
= Aussitôt ils allèrent convier à un festin le roi Moquihuix et quelques autres Tlatilulcas qui eux aussi vinrent
    manger leurs ambassadeurs, ignorant que les Ténochcas les eussent fait mourir
~ Moquihuix had sent them to raise Chalco against Tenochtitlan, but the lords of Chalco bound them and handed them
    over. King Axayacatl himself beat the drum at the feast. Four years later he took Tlatelolco.

@C 1473 | violence | Tlatelolco
Tlatelolco has lost its last king, and the names of its two sentries are carved to its shame
“King Axayacatzin had the names of Tepecoca and Teconal carved because they were sentries; they were pointed out to
    their descendants, so that these should not forget that the Tlatelolca had perished miserably.”
= Le monarque Axayacatzin fit inscrire les noms de Tépécoca et de Téconal parce qu'ils étaient des sentinelles ; ils
    furent désignés à leurs descendants pour que ceux-ci n'oubliassent pas que les Tlatilulcas avaient péri
    misérablement
~ Tlatelolco had no king of its own any more.

@C 1474 | battle | ~Ixtlahuaca
King Axayacatl is caught by the Mazahua, and the lord of Teotihuacan tears him free
“In the fight king Axayacatzin was taken and made a prisoner; but he was helped and set free by Quetzalmamalitzin,
    sovereign of Teotihuacan; he went and tore him from the hands of the enemy and saved him.”
= dans la lutte, le monarque Axayacatzin fut pris et fait prisonnier ; mais qu'il fut secouru et délivré par
    Quetzalmamalitzin, souverain de Teotihuacan ; il alla l'arracher aux mains de l'ennemi et le sauva
~ Chimalpahin found this in “another old book of annals”.

@C 1475 | politics | Tlatelolco
Beaten Tlatelolco gets a governor with a king's power, but without the crown
“They began to install the tlacochcalcatl Itzquauhtzin as governor general, and not as king; the diadem was not put on
    him, but he had the power of a sovereign.”
= on commença à installer le tlacochcalcatl Itzquauhtzin, comme gouverneur général, et non comme roi ; on ne lui mit
    point le diadème, mais il avait le pouvoir d'un souverain
~ He was still in office when the Spaniards came, who killed him in 1520.

@C 1476 | violence | Amecameca
Insulted by his drunken brother before the elders, a prince of Amaquemecan strikes him dead
“Toyaotzin murdered him because his brother, being drunk, had insulted him in the presence of the old lords. … That is
    why nobody got drunk then, although the ancients were idolaters; but they were extremely afraid of drunkenness.”
= ledit Toyaotzin l'assassina, parce qu'étant ivre son frère l'avait insulté en présence des anciens seigneurs
= C'est pour cela qu'alors personne ne s'enivrait, bien que les anciens fussent idolâtres ; mais ils redoutaient
    extrêmement l'ivresse
~ The dead man, Cahualtzin, was thirty-two years old and the elder of the two.

@C 1477-02-13 | other | Amecameca
Stars by day over Chalco: the sun is almost wholly dark, and people are terrified
“Then there was also an almost total eclipse of the sun; the stars were perfectly visible, and people were extremely
    frightened.”
% under the year 10 Flint, which began in 1476
= Alors aussi il y eut éclipse de soleil presque totale ; les étoiles furent parfaitement visibles et l'on eut
    extrêmement peur
~ The day is reckoned by us: on 13 February 1477 nine tenths of the sun were hidden at Chalco.

@C 1478 | battle | Jiquipilco
King Axayacatl is struck in the thigh among the agaves; only his hunchback pays with his life
“Axayacatzin was wounded in the thigh by a man named Tlilcuetzpal, a simple inhabitant, who discovered Axayacatzin in
    a place covered with magueys. … He struck the hunchback, who alone died.”
= Axayacatzin fut blessé à la cuisse par le nommé Tlilcuetzpal, simple habitant, qui découvrit Axayacatzin en un lieu
    couvert de maguey
= frappa le bossu qui seul mourut
~ The Mexica took the town all the same: 6,020 of its people died, says the chronicle, and ten thousand were captured.

@C 1479 | disaster | ~Chalco
An earthquake brings down houses, walls and many mountainsides in the Valley of Mexico
“The earth shook, the houses and the walls fell down, and many mountains too.”
= la terre trembla, les maisons, les murs s'écroulèrent, ainsi que beaucoup de montagnes

@C 1479 | culture | Tenochtitlan
A drummer fails, a singer of Amaquemecan takes over, and king Axayacatl comes out and dances
“When he heard with what marvellous talent the said Quecholcohuatzin played and led the music, he was satisfied,
    enchanted; he rose at once, went out of his house, leaving his wives, and went straight to join the dance.”
= lorsqu'il entendit avec quel talent merveilleux le dit Quecholcohuatzin jouait et conduisait la musique, il fut
    satisfait, enchanté, il se leva aussitôt, sortit immédiatement de chez lui, laissant ses femmes et alla de suite
    se mêler au bal
~ Conquered Chalco was singing at court for the first time. Its “women's war song” was the work of the noble
    Quiyauhtzin.

@C 1479 | culture | Tenochtitlan
‘Have me burned here’: the singer of Chalco fears death and is made the king's own musician
“He at once kissed the ground, threw himself down and said: ‘Noble sovereign, have me burned here, I am your humble
    vassal.’ … ‘Women,’ [said the king], ‘let your hearts rejoice, for it is Quecholcohuatl who made me dance.’”
= il baisa aussitôt la terre, se prosterna et dit : Noble souverain, fais-moi brûler ici, je suis ton humble vassal
= que votre cœur se réjouisse, femmes, puisque c'est Quecholcohuatl qui m'a fait danser
~ He came out with a fine robe, splendid sandals and a load of cloaks and cacao. After the conquest he was called Don
    Jerónimo.

@C 1480 | war | Orizaba
Nezahualpilli of Texcoco takes Ahuilizapan, now Orizaba, and captures its prince
“Nezahualpilli Acamapichtli, sovereign of Texcoco Acolhuacan, went to seize Ahuilizapan; he took prisoner the prince
    who reigned at Ahuilizapan.”
= souverain de Tetzcuco-Acolhuacan, alla s'emparer d'Ahuiliçapan ; il fit prisonnier le prince qui régnait à
    Ahuiliçapan

@C 1480 | battle | ~Tlacotepec
King Axayacatl falls on Tlacotepec by night and catches three enemies himself
“King Axayacatzin surprised by night the people of Tlacotepec Matlatzinco; he attacked them while they were warming
    themselves and took three of his enemies … the second was a woman; he held one with his right hand and the other
    with his left.”
= le roi Axayacatzin surprit de nuit les habitants de Tlacotépec-Matlatzinco ; il les attaqua pendant qu'ils se
    chauffaient et prit trois de ses ennemis
= le second était une femme ; il tenait l'un de la main droite et l'autre de la main gauche
~ All the while he carried a drum, “and besides it was quite dark”.

@C 1481 | death | Tenochtitlan
King Axayacatl dies before he can eat the harvest of the fields that he took from Amaquemecan
“Axayacatzin had gone to sow, in the country of Amaquemecan Chalco, the places called Xocoyoltepec and Oztoticpac; but
    it was not he who ate the harvest, it was Tizocicatzin.”
= Axayacatzin était allé ensemencer, dans le pays d'Amaquémécan-Chalco, les lieux appelés Xocoyoltépec et Oztoticpac ;
    mais ce ne fut pas lui qui mangea la récolte, ce fut Tiçocicatzin
~ His elder brother Tizoc followed him. Axayacatl had reigned for thirteen years and left nineteen children.

@C 1482 | economy | ~Popocatépetl
To raise the great temple higher, king Tizoc fetches timber from the slope of Popocatépetl
“For the first time king Tizocicatzin supplied himself with wood from the Chalca, and it was in the forest which is on
    the side of Popocatepetl, at the place named Xochiquiyauhco, that he went to take it.”
= pour la première fois le monarque Tiçocicatzin s'approvisionna de bois chez les Chalcas, et c'est dans la forêt qui
    est sur le flanc du Popocatepetl, au lieu nommé Xochiquiyauhco, qu'il alla en prendre

@C 1483 | war | Atlixco
The people of Cuauhnahuac raid Atlixco on their own account, and many of them die
“The people of Quauhnahuac went to ravage Atlixco, many died there fighting; this war of Atlixco was only the private
    business of the people of Quauhnahuac.”
= les Quauhnahuacas allèrent ravager Atlixco, beaucoup y moururent en combattant ; cette guerre d'Atlixco ne fut que
    le fait particulier des Quauhnahuacas

@C 1484 | war | Calixtlahuaca
The lord of Calixtlahuaca sets fire to the temple of his own town and comes to Mexico
“It was the lords of Mexico Tenochtitlan who sent him, when they went to take the town of the Callixtlahuaca, and he
    himself set fire to their temple.”
= Ce sont les seigneurs de Mexico-Ténochtitlan qui l'envoyèrent, lorsqu'on alla prendre la ville des Callixtlahuaques,
    et lui-même mit le feu à leur temple
~ He was Chimalteuctli and spent four years in Mexico. A burning temple stands for a conquered town in the picture
    books.

@C 1484 | battle | Huejotzingo
Drum against drum: Nezahualpilli of Texcoco captures the prince of Huexotzinco
“The said Nezahualpilli Acamapichtli carried a precious drum with his arms. Huehuetzin, prince of Huexotzinco, also
    had with his arms a very rich drum when he was taken prisoner.”
= Ledit Néçahualpilli Acamapichtli portait avec ses armes un tambour précieux. Huéhuetzin, prince de Huexotzinco,
    avait aussi avec ses armes un tambour fort riche lorsqu'il fut fait prisonnier

@C 1486 | politics | Chalco
After twenty-two years without kings, Tizoc gives Chalco its royal houses back, and dies
“But Tizocicatzin, sovereign of Tenochtitlan, remembered the kingship that had been established in the whole country
    of Chalco, sought out the princes of the country [and] called the rightful lords. … After the departure of the
    chiefs of Chalco Tizocicatzin died.”
= Mais Tiçocicatzin, souverain de Ténochtitlan, se souvint de la royauté qui était établie dans tout le pays de
    Chalco, rechercha les princes du pays, appela les seigneurs légitimes
= après le départ des chefs de Chalco, mourut Tiçocicatzin
~ His youngest brother Ahuitzotl followed him.

@C 1487 | violence | Templo Mayor
The great temple is opened, and the chronicle counts 80,600 captives killed for it
“There were in all sixteen thousand Zapotecs, twenty-four thousand Tlapanecs, sixteen thousand Huexotzinca and
    twenty-four thousand six hundred Tziuhcohuaca; they were killed and given as an offering to the idol that
    represents Huitzilopochtli.”
= il y avait en tout seize mille Zapotèques, vingt-quatre mille Tlapanèques, seize mille Huexotzincas et vingt-quatre
    mille six cents Tziuhcohuacas ; ils furent tués et donnés en offrande à l'idole représentant Huitzilopochtli
~ Historians today take such figures for a great exaggeration.

@C 1488 | disaster | Chalco
Locusts eat the maize at Chalco and rise in clouds to the top of Popocatépetl
“Then also locusts ate the stalks of the maize at Chalco. They formed now light clouds, now thick ones; as the
    ancients have said, they rose to the top of Popocatepetl.”
= Alors aussi des sauterelles mangèrent les tiges de maïs à Chalco. Elles formaient tantôt des nuages légers, tantôt
    des nuées épaisses ; ainsi que l'ont dit les anciens, elles s'élevèrent au sommet du Popocatepetl

@C 1489 | religion | ~Tenochtitlan
Between five victories a spirit of the night shows itself to the Mexica
“That year Ahuitzotzin triumphed in five places. Then also the devil showed himself whom the ancients called
    Moyohuallitohuatzin.”
= cette année-là, Ahuitzotzin triompha en cinq endroits. Alors aussi se montra le diable que les anciens appelaient
    Moyohuallitohuatzin

@C 1490 | disaster | Tenochtitlan
Hail falls on Mexico and kills all the fish of the lake
“Hail fell at Mexico; all the fish died, and the various creatures of the waters too.”
= il tomba de la grêle à México ; tous les poissons moururent ainsi que les divers habitants des eaux

@C 1490 | war | Cuernavaca
The king of Texcoco gives his prisoners to Ahuitzotl, and they are sacrificed at Cuauhnahuac
“Nezahualpilli … went to fight the people of Totollapan, all the Huexotzinca and the Çoçolteca; he gave the prisoners
    to king Ahuitzotzin, and it was at Quauhnahuac that they were sacrificed in the dwelling of the devil.”
= alla combattre les Totollapanèques, tous les Huexotzincas et les Çoçoltèques ; il donna les prisonniers au monarque
    Ahuitzotzin, et c'est à Quauhnahuac qu'ils furent sacrifiés dans la demeure du diable

@C 1492 | disaster | Amecameca
A mountain falls, and a great mass of water comes out of it and floods Amecameca
“The mountain called Ixmatlatepetl fell down; a great quantity of water came out of it, which flooded the town of
    Amaquemecan Chalco. Then also wild beasts appeared in very great number, which devoured many young children.”
= tomba le mont appelé Ixmatlatépetl ; il en sortit une grande quantité d'eau qui inonda la ville
    d'Amaquémécan-Chalco. Alors aussi parurent en très grand nombre des bêtes féroces qui dévorèrent beaucoup de
    jeunes enfants

@C 1495 | battle | Huejotzingo
Tlacahuepan, a son of king Axayacatl and general of Mexico, falls before Huexotzinco
“Then also Tlacahuepantzin, general of all, prince of Tenochtitlan, went to his death fighting before Huexotzinco; he
    was a son of king Axayacatzin.”
= Alors aussi alla mourir, en combattant devant Huexotzinco, Tlacahuepantzin, généralissime, prince de Ténochtitlan ;
    il était fils du monarque Axayacatzin
~ Moctezuma II was his half-brother. In the same year many warriors of Texcoco died before Tliliuhquitepec.

@C 1496-08-08 | other | ~Chalco
Full night in the afternoon: an eclipse of the sun shows the stars over the Valley of Mexico
“There was then a total eclipse of the sun, it became completely night, and the stars were seen perfectly.”
% under the year 4 Flint (1496)
= Il y eut alors éclipse totale de soleil, il fit complètement nuit, et les étoiles se virent parfaitement
~ The day is reckoned by us: on 8 August 1496 all but a thin crescent of the sun was hidden at Chalco.

@C 1496 | disaster | ~Chalco
The earth shakes hard and splits all over in the year of the great eclipse
“Then also the earth shook, the shocks were very strong and the ground cracked entirely.”
= Alors aussi la terre trembla, les secousses furent très fortes et le sol se crevassa entièrement

@C 1497 | war | Tehuantepec
Tehuantepec and the Amaxteca fall to king Ahuitzotl's armies
“The people of Xochitlan, the Amaxteca and the people of Tecuantepec succumbed.”
= succombèrent les habitants de Xochitlan, les Amaxtèques et les gens de Técuantépec

@C 1499 | violence | Amecameca
Toltecatl of Huexotzinco makes war on his own temple priests, flees to his uncles and is killed
“Toltecatl hastened to order war against the keepers of the idols; … he fell at once into the hands of his uncles; …
    these killed Toltecatl and all the nobles and common people who had gone with him to Amaquemecan.”
= Toltecatl se hâta d'ordonner la guerre contre les gardiens des idoles
= il tomba aussitôt entre les mains de ses oncles
= ceux-ci tuèrent Toltecatl ainsi que tous les nobles et gens du peuple qui l'avaient accompagné à Amaquemecan

@C 1499 | violence | Coyoacan
The lord of Coyoacan warns king Ahuitzotl that the new water will do harm, and is hanged for it
“At once Ahuitzotzin became so furious that he had Tzotzomatzin put to death by hanging for having spoken sincerely;
    then right away the flood of water was led to Mexico.”
= Aussitôt Ahuitzotzin devint furieux au point qu'il fit mourir Tzotzomatzin en le pendant, pour avoir parlé
    sincèrement ; puis tout aussitôt on conduisit à México la crue d'eau
~ The lord of Huitzilopochco had told the king that his neighbour only mocked him and wanted to keep the water.

@C 1499 | disaster | Tenochtitlan
The water that Ahuitzotl wanted floods Mexico; now the man who had advised it is hanged too
“[It] was extremely strong and spread so much that it flooded Mexico, and people had to flee. When Ahuitzotzin saw
    Mexico flooded, he was again full of rage and ordered the death of Huitzillatzin, who was also hanged. … So two
    sovereigns were put to death because of the flood.”
= fut extrêmement forte et se répandit tellement qu'elle inonda México, et que l'on dut fuir. Dès qu'Ahuitzotzin vit
    México inondé, il devint de nouveau plein de colère et ordonna la mort de Huitzillatzin, qui fut aussi pendu
= Ainsi deux souverains furent mis à mort à cause de la crue d'eau
~ Chalco had to bring boats, stakes and stones.

@C 1500 | war | ~Jaltepec
Xaltepec, beaten for the second time, is destroyed and its people are massacred
“The Mexica massacred the people of Xaltepec; beaten for the second time, the people of Xaltepec were completely
    destroyed.”
= les Mexicains massacrèrent les Xaltépèques ; vaincus pour la seconde fois, les Xaltépèques furent complètement
    détruits

@C 1503 | battle | Atlixco
Two princes of Mexico, one of them the new king's brother and general, die before Atlixco
“Huitzilihuitzin and Macuilmalinaltzin, the tlacateccatl, died in the war; it was before Atlixco that these princes of
    Tenochtitlan went to perish.”
= moururent à la guerre Huitzilihuitzin et Macuilmalinaltzin, tlacateccatl ; c'est devant Atlixco qu'allèrent périr
    ces princes de Ténochtitlan
~ In the same year there was a great drought.

@C 1504 | economy | Tenochtitlan
Merchants of Mexico travel to the coast and sell talking parrots
“Then the trade of Mexico began; the Mexican merchants went to Anahuac and there sold talking parrots.”
= commença le commerce de México ; les marchands mexicains allaient dans l'Anahuac et y vendaient des perroquets
    parleurs
~ Anahuac, “near the water”, means the coast here.

@C 1507 | religion | Cerro de la Estrella
The last new fire: the Mexica bind up their years and sacrifice hundreds of captives
“The binding of our years took place on the Huixachtecatl, where the fire was lit; … it was on mount Huixachtecatl at
    Itztapallapan that the fire was made and that prisoners from Tecoçauhtepec were sacrificed, then Çoçolteca
    prisoners, two hundred in number.”
= eut lieu la ligature de nos années sur le Huixachtécatl où fut allumé le feu
= c'est bien sur le mont Huixachtécatl à Itztapallapan qu'on fit le feu, et que furent immolés des prisonniers
    Técoçauhtépèques, puis des prisonniers Çoçoltèques au nombre de deux cents
~ Moctezuma and Nezahualpilli gave twenty prisoners each. It was the ninth binding since Aztlan. From all sides people
    came running to fetch the new fire.

@C 1509 | politics | Tenochtitlan
Four men of Chalco denounce their princes to Moctezuma: shields, feathers and gleaming houses
“Noble monarch, dear lord, Itzcahua … and his son Necuametl no longer care about you; already they are giving out arms
    and shields; their clothes are trimmed with feathers; their houses are of stone, plastered and all shining; what
    are they planning?”
= Noble monarque, cher seigneur, Itzcahua, tlatquic, et son fils Necuametl ne font plus de cas de toi ; déjà ils
    distribuent des armes, des boucliers ; leurs habits sont garnis de plumes ; leurs demeures sont en pierre,
    enduites et toutes brillantes ; que méditent-ils ?
~ Moctezuma did not kill them. He took their land and gave the son a daughter of his in marriage.

@C 1509 | other | ~Amecameca
A terrible sign: a dark cloud stands up in the sky like a whirlwind
“A frightening prodigy showed itself in the sky; an extremely dark cloud rose like a whirlwind up to the middle of the
    sky and was seen from every point of the world.”
= un prodige effrayant se manifesta dans le ciel ; un nuage extrêmement sombre s'éleva comme un tourbillon de vent
    jusqu'au milieu du ciel et fut vu de tous les points du monde

@C 1510 | other | Tenochtitlan
A glow like a flame in the sky frightens the Mexica, ten years before the Spaniards come
“A brightness rose like a cloud; it was seen from every point of the earth; it enveloped the Mexica, and everywhere
    people were extremely frightened by this flame, which rose like the rainbow.”
= une clarté s'éleva comme un nuage ; de tous les points de la terre on l'aperçut ; elle enveloppait les Mexicains, et
    partout on fut extrêmement effrayé de cette flamme qui s'élevait comme l'arc-en-ciel
~ Later it counted as the first of the omens of the conquest.

@C 1511 | battle | Huejotzingo
The young king of Amaquemecan falls before Huexotzinco at twenty, and is eaten
“There died, fighting before Huexotzinco, Aocuantzin, lord of the Chichimecs, and also one named Xollotzin; … they
    were eaten.”
= mourut, en combattant devant Huexotzinco, Aocuantzin, seigneur des Chichimèques, ainsi que le nommé Xollotzin,
    teotlatlauhqui ; on les mangea
~ Moctezuma gave the kingship to his son, a child in the cradle.

@C 1512 | politics | Tenochtitlan
Fleeing a war of Tlaxcala and Cholula, the people of Huexotzinco take shelter in Mexico
“The Huexotzinca went to Mexico; they fled the war that the Tlaxcalteca and the Chololteca were waging on each other;
    the Huexotzinca spent four years at Mexico Tenochtitlan and in all the country.”
= se rendirent à México les Huexotzincas ; ils fuyaient la guerre que se faisaient les Tlaxcaltèques et les
    Chololtèques ; les Huexotzincas passèrent quatre ans à México-Ténochtitlan et dans tout le pays
~ Until then they had been Mexico's enemies. They went hungry there, and by 1518 the two were at war again.

@C 1515 | death | Texcoco
Nezahualpilli, king of Texcoco for forty-four years, dies, and for a year nobody follows him
“Nezahualpilli Acamapichtli, sovereign of Acolhuacan Texcoco, died; he had governed for forty-four years. After his
    death there was a year of interregnum at Texcoco.”
= mourut Néçahualpilli Acamapichtli, souverain d'Acolhuacan-Tetzcuco ; il avait gouverné durant quarante-quatre ans.
    Après sa mort, il y eut un an d'interrègne à Tetzcuco

@C 1519-11 | politics | Amecameca
Three lords of Amaquemecan receive Cortés, one not yet nine years old; two others hide
“Two other chiefs did not show themselves: Yotzintli the Elder, king of Tzacualtitlan Tenanco, who hid, and
    Miccacalcatl Tlaltetecuintzin, … king of Tecuanipan, who took refuge in Mexico and did not receive the Spaniards
    at Amaquemecan.”
% under the year 1 Reed (1519), in November
= Deux autres chefs ne se montrèrent pas : Yotzintli l'ancien, roi de Tzacualtitlan-Ténanco, qui se cacha, et
    Miccacalcatl Tlaltétécuintzin, seigneur des Chichimèques, roi de Tecuanipan, qui se réfugia à México et ne reçut
    pas les Espagnols dans Amaquémécan
~ The first took his wives beyond mount Xoyac, says another part of the book; a lord went to meet Cortés with two
    precious banners.

@C 1519-11 | politics | ~Paso de Cortés
Between the two volcanoes the lords of Chalco have Cortés met with gold
“On the order of the chiefs people went to receive him at Quauhichcac, between Iztactepetl and Popocatepetl, where
    gold was presented to the captain general Fernando Cortés.”
% under the year 1 Reed (1519), in November
= sur l'ordre des chefs, on alla le recevoir à Quauhichcac, entre l'Iztactépetl et le Popocatepetl, où l'on présenta
    de l'or au capitaine général Fernand Cortés
~ The pass is called Paso de Cortés today.

@C 1520 | epidemic | Tlalmanalco
Smallpox kills the kings of Chalco one after the other, father and son at Tlalmanalco
“Then also two sovereigns of Tlalmanalco died: Itzcahuatzin, … king of Itzcahuacan, who had governed for thirty-five
    years, and his son named Necuametzin, … son-in-law of Moteuczomatzin; … they too were carried off by smallpox.”
= Alors aussi moururent deux souverains de Tlalmanalco : Itzcahuatzin, tlatquic, roi d'Itzcahuacan, qui avait gouverné
    durant trente-cinq ans, et son fils nommé Nécuametzin
= ils furent aussi emportés par la variole

@C 1520-06 | violence | Tenochtitlan
In this chronicle the Spaniards strangle Moctezuma and two more lords, then flee by night
“In the month of Tecuilhuitontli the Spaniards killed Moteuczoma by strangling him and took to flight during the
    night; they hastened also to kill Cacamatzin, king of Texcoco, and Itzquauhtzin, … governor of Tlatelolco; all
    three were strangled by the Spaniards.”
% under the year 2 Flint (1520), in the month of Tecuilhuitontli
= les Espagnols tuèrent Moteuhcçoma en l'étranglant et prirent la fuite pendant la nuit ; ils se hâtèrent aussi de
    tuer Cacamatzin, roi de Tetzcuco, et Itzquauhtzin, généralissime, gouverneur de Tlatilulco ; tous les trois furent
    étranglés par les Espagnols
~ Spanish writers say that Moctezuma died from a stone thrown by his own people.

@C 1521-08-13 | war | Tlatelolco
‘We succumbed at last’: after ninety days Mexico falls, and Chalco's lords fought for Cortés
“After ninety days of struggle we succumbed at last in the month of Tlaxochimaco. Then the monarch Quauhtemoctzin was
    taken, on the day 1 Serpent. … In the conquest of Mexico the general in chief Fernando Cortés had the lords and
    the subjects of Chalco as helpers.”
% under the year 3 House (1521), on St Hippolytus's day
= Après quatre-vingt-dix jours de lutte, nous succombâmes enfin au mois de tlaxochimaco. On prit alors le monarque
    Quauhtémoctzin, le jour 1 serpent
= Dans la conquête de México, le général en chef Fernand Cortés eut pour auxiliaires les seigneurs et les sujets
    chalcas
~ A noble of Amaquemecan, Tecuanxayacatzin, joined the fight too.

@C 1521 | politics | Coyoacan
Five princes of Mexico are led to Coyoacan in chains; only Panitzin goes without irons
“Captain Fernando Cortés deposed all five of them, had them chained and led to Coyoacan; Panitzin alone was not
    chained.”
= Le capitaine Fernand Cortés les déposa tous les cinq, les fit enchaîner et conduire à Cuyohuacan ; Panitzin seul ne
    fut pas enchaîné
~ They had been called together after eight bars of metal had disappeared from the palace.

@C 1521 | politics | Coyoacan
‘I have neither land nor field’: Mexico's beaten lords answer Cortés; he frees their vassals
“I am a Mexican, I have neither land nor field; I simply came in among the Tepaneca, the Xochimilca, the Acolhua and
    the Chalca, who have fields and lands; it was by fighting that I commanded the others.”
= je suis Mexicain, je n'ai ni terre, ni champ, je me suis simplement introduit parmi les Tépanèques, les Xochimilcas,
    les Acolhuas et les Chalcas, qui ont des champs, des terres ; c'est en combattant que j'ai commandé aux autres
= maintenant ils cessent de combattre, vous ne leur obéirez plus, reprenez les terres
~ To the towns he sent word: “You will obey them no longer; take back the lands.” His words were translated by
    Gerónimo de Aguilar and Malintzin.

@C 1521 | violence | Amecameca
Two young princes of Amaquemecan are secretly murdered: they had no gold to give
“They were murdered secretly; gold had been demanded of them, and they had presented none.”
= on les assassina secrètement ; on leur avait réclamé de l'or et ils n'en avaient point présenté
~ The killers were two brothers who had fought for the Spaniards and soon ruled the town.

@C 1522 | other | Tenochtitlan
The Mexica go home: the houses stand, and the women have looked after everything
“The Mexica returned to Tenochtitlan and went back into their dwellings; everything there was in order, the houses
    were intact, their wives had managed the goods, and their young children had been brought up.”
= les Mexicains retournèrent à Ténochtitlan et rentrèrent dans leurs demeures ; tout y était en ordre, les maisons
    étaient intactes, leurs femmes avaient régi les biens, et leurs jeunes enfants étaient élevés

@C 1524 | religion | Mexico City
Twelve Franciscans come to Mexico and begin to preach from Texcoco to Tlaxcala
“The twelve Franciscan monks arrived, who went directly to the great city of Mexico Tenochtitlan. … Hardly had they
    arrived when the apostolate began at once, and the Father set about preaching at Mexico, at Texcoco, at
    Huexotzinco and at Tlaxcallan.”
= arrivèrent les douze moines franciscains qui se rendirent directement à la grande cité de Mexico-Ténochtitlan
= A peine arrivés, l'apostolat commença tout aussitôt, et le Père se mit à prêcher à México, à Tetzcuco, à Huexotzinco
    et à Tlaxcallan

@C 1525-02 | violence | ~Itzamkanac
Cuauhtemoc is hanged from a ceiba tree, a cross in his hands and irons on his feet
“The Spaniards hanged him from a ceiba; he died in some sort as a Christian; a cross was put into his hands, iron
    chains bound his feet and held him fastened to the tree.”
% under the year 6 Flint (1524)
= les Espagnols le pendirent à un fromager ; il mourut en quelque sorte chrétiennement, on lui mit dans les mains une
    croix, des chaînes de fer lui liaient les pieds et le tenaient attaché à l'arbre
~ The kings of Tlacopan and Texcoco were hanged with him. Other sources give the day, 28 February 1525.

@C 1525 | religion | Amecameca
At daybreak the friars burn the temples of Amaquemecan, Tlalmanalco and Tenanco
“The Father of the Franciscans came to burn the teocalli of Amaquemecan, of Tlalmanalco and of Tenanco; he set fire to
    these dwellings of the devil, which were all destroyed, devoured by the flames at sunrise.”
= le Père des franciscains vint brûler les teocalli d'Amaquémécan, de Tlalmanalco et de Ténanco ; il incendia ces
    demeures du diable, qui furent toutes détruites, dévorées par les flammes au lever du jour
~ In the same year people there were baptized for the first time.

@C 1529 | invention | Chapultepec
An aqueduct is built straight from Chapultepec to Mexico
“It was then that the aqueduct was built that goes directly from Chapultepec to Mexico.”
= C'est alors que fut construit l'aqueduc allant directement de Chapultépec à México

@C 1529 | religion | Amecameca
Of all his wives the king of Amaquemecan may keep only one, and he chooses his brother's widow
“So he left them all and chose only the one who was after his own heart, that is to say his sister-in-law, to marry
    her religiously.”
= Il les laissa donc toutes et ne choisit que celle qui était selon son cœur, c'est-à-dire sa belle-sœur, pour
    l'épouser religieusement
~ The twelve Franciscans made the princes send their wives away. Bishop Zumárraga had to give leave for this marriage.

@C 1530 | religion | Amecameca
A Spaniard punishes two lords near Amaquemecan for idolatry and looks for their treasure
“The said Almonte, to punish the people, searched out their riches, because they served the demons in their worship.”
= ledit Almonte, pour châtier les gens, rechercha leurs richesses parce qu'ils servaient les démons dans leur culte

@C 1530 | battle | ~Aztatlán
On Guzmán's march the governor of Mexico is wounded by a Chichimec while bathing, and dies
“Don Andrés Motelchiuhtzin … died in the place called Aztatlan; he was bathing when he was wounded by a Chichimec.”
= Don Andrés Motelchiuhtzin, juge interprète, mourut dans le lieu appelé Aztatlan ; il se baignait lorsqu'il fut
    blessé par un Chichimèque
~ He was no noble by birth, but a steward and a great soldier. The lords of all the towns had to go with Nuño de
    Guzmán.

@C 1531 | religion | Sacromonte of Amecameca
Hermit friar Martín de Valencia calls the hummingbirds, and they come down on his head
“As soon as dawn appeared, he withdrew and went to rest under an oak, where he called the hummingbirds, which came
    down on his head and on his shoulders.”
= Dès que l'aube paraissait, il se retirait et allait se reposer sous un chêne où il appelait les oiseaux-mouches qui
    descendaient sur sa tête, sur ses épaules
~ He did penance at night among the rocks of the little hill of Amaqueme, and in the mornings taught children to read.

@C 1531 | politics | Mexico City
The new president lowers the taxes and gives Mexica constables the staff of justice
“President Don Sebastián Ramírez, a priest, the new governor, arrived at Mexico, who began to lower the taxes and
    organized justice perfectly at Mexico; he was the first who gave the staff of justice and set up constables chosen
    among the Mexica alone.”
= arriva à México le président Don Sebastian Ramírez, prêtre, nouveau gouverneur, qui commença à diminuer les impôts
    et organisa parfaitement la justice à México ; c'est lui qui, le premier, donna la baguette de justice et qui
    établit des alguazils choisis parmi les Mexicains seuls

@C 1531 | epidemic | ~Chalco
The pox comes back and kills the small children
“Then also smallpox broke out, which spread and made the small children die.”
= Alors aussi éclata la variole qui se répandit et fit mourir les petits enfants
~ Historians think of measles. In 1532 it carried off even old people at Tlalmanalco and in all Mexico.

@C 1531 | other | ~Mexico City
A comet appears and, says the chronicle, can be seen for two years
“Then also a comet appeared, which was visible for two years, at the end of which it ceased to shine.”
= Alors aussi parut une comète, qui fut visible pendant deux ans, au bout desquels elle cessa de briller
~ Halley's comet came in 1531; other bright comets followed in 1532 and 1533.

@C 1533 | culture | Tlatelolco
The end of the world is played on a stage at Tlatelolco, and the Mexica marvel
“Then also a performance of the end of the world was given at Santiago Tlatelolco; the Mexica were extremely
    astonished and filled with wonder.”
= Alors aussi fut donnée à Santiago de Tlatilulco-Mexico une représentation de la fin du monde ; les Mexicains furent
    extrêmement étonnés et émerveillés
~ It was one of the first church plays of New Spain.

@C 1533 | founding | Tlalmanalco
The church of San Luis at Tlalmanalco is finished with the hands of its neighbour towns
“Then was finished at Tlalmanalco the church of St Louis, bishop, which the people of Amaquemecan, the Xochimilca
    Chimalhuaque and the Tenanca Texocpalca had built.”
= alors fut achevée à Tlalmanalco, l'église de S. Louis, évêque, qu'avaient construite les Amaquémèques, les
    Xochimilcas-Chimalhuaques et les Ténancas-Texocpalcas

@C 1533 | death | Ayotzingo
Dying friar Martín de Valencia is lifted out of the boat again and dies at the water's edge
“At Ayotzinco he was put into a boat, and as soon as he had been laid in it people saw that he was about to breathe
    his last; … he died there at the water's edge like a simple believer.”
= A Ayotzinco, on le mit dans une embarcation et dès qu'on l'y eut installé on s'aperçut qu'il allait rendre le
    dernier soupir
= il mourut là sur le bord de l'eau comme un simple fidèle
~ He was the head of the twelve Franciscans. Other sources put his death in 1534.

@C 1534 | religion | ~Mexico City
Throughout New Spain the temples and the images of the gods are pulled down
“Everywhere in New Spain the temples were overthrown and the images of the idols that the ancients, our ancestors,
    worshipped.”
= on renversa partout dans la Nouvelle-Espagne les temples et les images des idoles qu'adoraient les anciens nos
    ancêtres
~ Sixteen years had passed since the Spaniards came, the chronicler reckons.

@C 1534 | politics | Mexico City
‘To shut their mouths’, the president gives three claimants from Chalco a strip of land
“To shut their mouths, to force them to be silent and to send no more claims, he gave them the land called
    Çacamoltetelco, which was fifteen hundred varas long and a hundred varas wide.”
= Pour leur fermer la bouche, pour les forcer à se taire et à ne plus adresser de réclamations, il leur donna le pays
    appelé Çacamoltételco, qui avait quinze cents varas de long et cent varas de large

@C 1535 | politics | Mexico City
Antonio de Mendoza arrives as the first viceroy of New Spain
“Don Antonio de Mendoza arrived, who was the first viceroy of Mexico and of all New Spain; he organized justice
    perfectly well at Mexico.”
= arriva Don Antonio de Mendoza qui fut le premier vice-roi de México et de toute la Nouvelle-Espagne ; il organisa
    parfaitement bien la justice à México

@C 1537 | religion | Amecameca
‘People covered in rags’: a prince mocks his brother's Franciscans, and the friars go away
“What are the monks of my elder brother, Don Tomás Quetzalmaçatl? People covered in rags, cripples; let him go and see
    my Dominican friars, who are honoured and have proper hands; they are not maimed, and they wear shoes on their
    feet.”
= Que sont les moines de mon frère aîné, Don Thomas Quetzalmaçatl ? des gens couverts de haillons, des boiteux ; qu'il
    aille voir mes religieux dominicains, qui sont honorés et qui ont des mains convenables ; ils ne sont pas
    estropiés et portent des chaussures à leurs pieds
~ God punished him for it later, says the chronicler: the prince lost his rule and sat in the royal prison.

@C 1537 | revolt | Mexico City
Africans in Mexico are said to plan a war; they are seized, judged and scattered
“Then also the Blacks wanted to make war; they were seized at once, judged and scattered for the first time.”
= Alors aussi les nègres voulaient faire la guerre ; on s'empara d'eux aussitôt, on les jugea et les dispersa pour la
    première fois
~ It happened under viceroy Mendoza. In the same year silver coins appeared.

@C 1538 | politics | Mexico City
A nephew of Moctezuma is fetched from Ecatepec to be the first governor of Tenochtitlan
“Then also Don Diego de Alvarado Huanitzin was installed, who was the first governor of Tenochtitlan; he was installed
    by the supreme chief Don Antonio de Mendoza, viceroy.”
= Alors aussi fut installé Don Diego de Alvarado Huanitzin, qui fut le premier gouverneur de Ténochtitlan ; il fut
    installé par le chef suprême Don Antonio de Mendoza, vice-roi

@C 1539 | religion | Mexico City
Don Carlos of Texcoco is burned at bishop Zumárraga's order for keeping the old gods
“It was by order of Don Fray Juan de Zumárraga, first bishop of Mexico, that Don Carlos was burned; … he worshipped
    the demons who had long been the object of the devotion of the ancients; it is said that he had gathered them and
    set them up around his garden.”
= ce fut sur l'ordre de Don Fr. Juan de Zumarraga, premier évêque de México, que fut brûlé Don Carlos
= il adorait les démons qui depuis longtemps étaient l'objet de la dévotion des anciens ; on dit qu'il les avait
    rassemblés et disposés autour de son jardin
~ He was a son of king Nezahualpilli.

@C 1539 | war | ~Mexico City
Men of Chalco and Mexico set out to conquer a new country
“Then also the Chalca and the Tenochca set out to go and subdue the inhabitants of the new Tlalpan.”
= Alors aussi partirent les Chalcas et les Ténochcas pour aller soumettre les habitants du nouveau Tlalpan
~ The Nahuatl words may simply mean “new land”: perhaps Cíbola in the north, which Coronado went to seek in 1540.

@C 1539 | other | ~Chalco
The old men of Chalco note a comet
“Then also, according to what the old Chalca mentioned, a comet appeared.”
= Alors aussi, d'après ce qu'ont mentionné les anciens Chalcas, parut une comète

@C 1540 | politics | Amecameca
Lords of Amaquemecan flee from the ‘cruel king’ whom they had accused in secret
“It was Don Juan de Sandoval Tecuanxayacatzin who made them flee, because they had written secretly about him and had
    accused him of being a cruel king.”
= ce fut Don Juan de Sandoval Tecuanxayacatzin qui les fit fuir, parce qu'ils avaient écrit secrètement sur son compte
    et qu'ils l'avaient accusé d'être un roi cruel
~ The next year the people of Teopan rose against him.

@C 1541 | war | Juchipila
All the towns must march with the viceroy against Tenamaztli, king of Xochipillan
“Don Antonio de Mendoza, viceroy, set out, who went to subdue the Xochipilteca, whose king was then named Tenamaztli.
    The inhabitants of the various towns of our country took part in the expedition.”
= partit Don Antonio de Mendoza, vice-roi, qui alla soumettre les Xochipiltèques, dont le roi d'alors se nommait
    Ténamaztli. Les habitants des diverses villes de notre pays prirent part à l'expédition
= les prisonniers furent esclaves durant dix ans
~ It is the Mixtón war. The prisoners were slaves for ten years.

@C 1542 | economy | Mexico City
Copper coins are struck in Mexico
“Then the cuarto appeared, a copper coin that had been struck at Mexico.”
= Alors parut le cuarto, monnaie de cuivre, que l'on avait frappé à México
~ Few wanted them: Spanish writers tell that people threw them into the lake.

@C 1543 | disaster | ~Chalco
Dust and drought destroy the crops, and nothing is left to eat until it rains on St John's day
“Dust rose up, which caused the famine; the crops were dried up, and there was nothing to eat; on the day of St John
    the Baptist it rained.”
= s'éleva de la poussière qui causa la famine ; les moissons furent desséchées, et il n'y eut rien pour manger ; le
    jour de saint Jean-Baptiste il plut

@C 1545 | epidemic | Chalco
Blood runs from mouth, eyes and nose; so many die that dogs eat people at Chalco
“There was mortality; blood ran from the mouth, from the eyes, the nose and the bowels; very many nobles perished, men
    and women, and common people too. Then dogs and jackals ate people at Chalco.”
= il y eut mortalité ; le sang coulait par la bouche, par les yeux, le nez et le fondement ; il périt extrêmement de
    nobles, hommes et femmes, ainsi que des gens du peuple. Alors les chiens et les chacals mangèrent des personnes à
    Chalco
~ The jackals of the translation are coyotes.

@C 1546 | politics | Amecameca
A judge from Xochimilco comes to part the quarrelling brothers and to look into their pedigree
“He came to maintain the division of the country into three principal states, and to search out the genealogy of the
    princes.”
= il vint maintenir la division du pays en trois États principaux, et rechercher la généalogie des princes

@C 1550 | violence | ~Mexico City
Strife with Spaniards ends with their heads on a pole
“Then there was strife with the Spaniards; their throats were cut, and their heads were set on a pole.”
= Alors on fut en lutte avec les Espagnols, on leur coupa le cou, et leur tête fut plantée à un poteau
~ The chronicle does not say who they were.

@C 1550-11 | culture | Cholula
Men of Chalco dance and sing their war song before the new viceroy at Cholula
“The people of Amaquemecan went to receive him at Cholollan; the Chalca alone danced and let their war song be heard,
    when they went to meet the viceroy.”
= Les Amaquémèques allèrent le recevoir à Chollolan ; les Chalcas seuls dansèrent et firent entendre leur chant
    guerrier, quand ils allèrent à la rencontre du vice-roi
~ Luis de Velasco entered Mexico in November. Malignant quinsies killed people in the same year.

@C 1552 | disaster | Amecameca
Water floods Amaquemecan, and frightened people climb their hill
“There was so much water that it damaged the town of Amaquemecan Chalco; the quantity was so great that people were
    extremely frightened and took refuge on the hill of Amaqueme.”
= il y eut tant d'eau qu'elle endommagea la ville d'Amaquémécan-Chalco ; la quantité fut si grande que l'on fut
    extrêmement effrayé et que l'on se réfugia sur la colline d'Amaquémé

@C 1554-08-15 | religion | Amecameca
On the feast of the Assumption the first mass is said in the great new church of Amaquemecan
“People went to the new church on the day of the feast of the Assumption, and mass was said there for the first time.”
= on se rendit à la nouvelle église, le jour de la fête de l'Assomption, et l'on y dit pour la première fois la messe
~ It was begun in 1547 and finished in 1562.

@C 1555-09-17 | disaster | Mexico City
Rain floods Mexico and houses fall; the people build a wall around their city
“On the 17th of the month of September it began to rain so much that many people of Mexico were flooded, their houses
    fell down; some, being altogether in the water, left their houses. Then, in the month of December, the building of
    the ring wall was begun.”
= le 17 du mois de septembre, il commença à pleuvoir au point que beaucoup de gens de México furent inondés, leurs
    maisons s'écroulèrent ; quelques-uns, étant tout à fait dans l'eau, abandonnèrent leurs maisons. Alors fut
    commencée, au mois de décembre, la construction du mur d'enceinte
~ The dyke was finished within a year.

@C 1555-11-20 | violence | Amecameca
The king of Tecuanipan secretly kills his wife, eighteen months after the wedding
“Don Juan Baptista Toyaotzin, king of Tecuanipan, secretly killed his wife, who was named Doña Juana, a noble lady of
    Cuitlahuac.”
= Don Juan Baptista Toyaotzin, roi de Técuanipan, tua secrètement sa femme qui se nommait Doña Juana, noble dame de
    Cuitlahuac
~ That 20 November was a Wednesday. He was in prison for ten years, and then he was made a king again.

@C 1556 | religion | Tepeyac
This chronicle puts the apparition of Our Lady of Guadalupe at Tepeyac in 1556
“Then also the apparition of our worthy mother Saint Mary of Guadalupe took place, at Tepeyacac.”
= Alors aussi eut lieu l'apparition de notre digne mère sainte Marie de Guadalupe, à Tépéyacac
~ The famous legend, printed in 1648 and 1649, tells of December 1531.

@C 1559 | culture | ~Mexico City
Fifty-two years after the last new fire, the old count of years is full once more
“Then, according to the expression of the ancients, the binding of our years took place.”
= Alors, suivant l'expression des anciens, eut lieu la ligature de nos années

@C 1559-11-30 | culture | Mexico City
Four native banners go before the mourners for Charles V, that of Tenochtitlan first
“They set out from the palace and went to San José in ranks and with four banners or flags, which were carried by us,
    the natives; the first flag, which was at the head, was the flag of Mexico Tenochtitlan.”
% under the year 2 Reed (1559), on St Andrew's day
= On partit du palais et l'on se rendit à S.-Joseph en rang et avec quatre bannières ou drapeaux qui furent portés par
    nous les indigènes ; le premier drapeau qui était en tête était le drapeau de Mexico-Ténochtitlan
~ Those of Tlacopan, Texcoco and Tlaxcala followed.

@C 1562 | founding | Mexico City Metropolitan Cathedral
For the new cathedral of Mexico a cross is laid in the trench ‘as in a tomb’
“A procession was made, and a cross was carried, which was laid in the trench as in a tomb and which was sealed with
    stone and lime.”
= on fit une procession et l'on porta une croix que l'on déposa dans le fossé comme dans un tombeau et qui fut scellée
    avec de la pierre et de la chaux
~ Archbishop Montúfar consecrated the place, and viceroy Velasco was there.

@C 1563 | violence | Amecameca
Tecuanxayacatzin hangs people of Teopan, is held at Mexico on bail, and runs away
“Then also Don Juan de Sandoval Tecuanxayacatzin … attacked the inhabitants of Teopan and hanged them; … [he] was only
    kept on bail, and so he fled.”
= attaqua les habitants de Téopan et les pendit
= Técuanxayacatzin était seulement gardé sous caution, aussi s'enfuit-il

@C 1563 | epidemic | ~Amecameca
A lung sickness kills great numbers of lords and commoners
“When he died, pleurisy reigned, which struck and destroyed a very great number of subjects and of lords.”
= Lorsqu'il mourut régnait la pleurésie, qui frappa et détruisit un très grand nombre de sujets et de seigneurs
~ The dead man was Tlacaeleltzin, the lord of Itztlacoçauhcan Amaquemecan.

@C 1564 | revolt | Mexico City
Men and women throw stones at the palace of San Juan: they will not pay the new tax
“Then the Mexica, men and women, threw stones against the palace of San Juan; they did not want to pay tribute, they
    were furious and said so openly.”
= Alors les Mexicains, hommes et femmes, jetèrent des pierres contre le palais de S.-Jean ; ils ne voulaient pas payer
    de tribut, ils étaient furieux et le disaient ouvertement
~ Inspector Valderrama had fixed what each had to pay. At Tlatelolco the alcaldes were stoned on 11 October.

@C 1564-09-13 | discovery | Mexico City
Miguel López de Legazpi leaves Mexico ‘for China’; he will win the Philippines for Spain
“Then also people set out for China, on Wednesday the 13th of the month of September. At that moment captain Miguel
    López de Legaspi set out; he went with those who travelled to China for the first time.”
= Alors aussi on partit pour la Chine, le mercredi, 13 du mois de septembre. A ce moment partit le capitaine Miguel
    López de Lecaspi ; il accompagna ceux qui pour la première fois se rendirent en Chine
~ His ships sailed from the Pacific coast in November.

@C 1564-11-01 | other | ~Chalco
The governor of Tenanco, jailed for keeping a concubine, breaks out on All Saints' Day
“[He] escaped from the prison where he had been shut up as guilty of concubinage, Don Joseph del Castillo
    Ehcaxoxouhqui, … governor of Tzacualtitlan Tenanco Amaquemecan Chalco; … it was on the day of the feast of All
    Saints that he took to flight.”
= s'échappa de prison, où il avait été enfermé comme coupable de concubinage, Don Joseph del Castillo Ehcaxoxouhqui,
    juge assesseur, gouverneur de Tzacualtitlan-Tenanco-Amaquemecan-Chalco
= ce fut le jour de la fête de la Toussaint qu'il prit la fuite

@C 1565-12-27 | death | Mexico City
The last governor from Tenochtitlan's royal house dies, mocked by his people for the tax
“This name of Nanacacipac was a nickname which the Mexica had given him out of contempt, because he had let a tribute
    be laid on the Mexica and had offered no resistance. … [He] was the last of the princes of the Mexica Tenochca.”
= Ce nom de Nanacacipac était un surnom que les Mexicains lui avaient donné par mépris, parce qu'il avait laissé
    imposer un tribut aux Mexicains et qu'il n'avait fait aucune opposition
= fut le dernier des princes Mexicains-Ténochcas
~ He was a grandson of king Ahuitzotl. After him, says the chronicler, came strangers and mestizos.

@C 1566-08-03 | violence | Mexico City
Two brothers Ávila lose their heads at seven in the evening for a plot; Cortés's son is spared
“At seven o'clock in the evening the heads of the lords Alonso Davila Alvarado and his younger brother Gil González
    Davila Alvarado were cut off; they had been in prison for only nineteen days; it was found that they had wanted to
    rebel and to make war.”
% under the year 9 Rabbit (1566), on a Saturday, “4 August”
= à sept heures du soir, on trancha la tête aux seigneurs Alonso Davila Alvarado et à son jeune frère Gil González
    Davila Alvarado ; ils n'étaient restés en prison que dix-neuf jours ; on constata qu'ils avaient voulu se révolter
    et faire la guerre
~ The Saturday was 3 August.

@C 1568-01-09 | violence | Mexico City
Judge Muñoz has two brothers Quesada beheaded, and Sotelo the next morning
“On Friday the 9th of the month of January two Spaniards were beheaded at Mexico, named Don Pedro de Quesada and his
    elder brother Don Baltasar de Quesada. … It was the licentiate Muñoz who had pronounced their sentence.”
= Le vendredi, 9 du mois de janvier, on décapita à México deux Espagnols nommés, Don Pedro de Quesada et son frère
    aîné Don Baltasar de Quesada
= c'est le licencié Muñoz qui avait prononcé leur condamnation
~ It was still about the plot of 1566.

@C 1568 | battle | San Juan de Ulúa
‘Don Juan de Acles’, general of the English, comes: it is John Hawkins, and Mexico is in uproar
“Then also came Don Juan de Acles, who was general of the English. Then a rising took place at Mexico.”
= Alors aussi vint Don Juan de Acles, qui était général des Anglais. Alors un soulèvement eut lieu à México
~ His ships fought the Spanish fleet off Veracruz in September.

@C 1569-06-07 | politics | Mexico City
Twenty-eight men of Tenochtitlan go to prison because they will not help to raise the tax
“On the 7th of the month of June twenty-eight inhabitants of Tenochtitlan were shut up in the prison of the court,
    because they had not willingly lent themselves to the raising of the tax at Mexico.”
= Le 7 du mois de juin, vingt-huit habitants ténochcas furent enfermés dans la prison de la cour, parce qu'ils ne
    s'étaient pas prêtés de bonne grâce au prélèvement de l'impôt à México
~ In August their alcaldes followed them, also because of the tax.

@C 1570 | economy | Mexico City
Tenochtitlan's whole tribute is gathered for the king of Spain: 9,577 pesos
“Then also all the tax of Mexico Tenochtitlan was brought together, nine thousand five hundred and seventy-seven pesos
    and four tomines in all, … as due to our great monarch, who holds his residence in Spain.”
= Alors aussi fut réuni tout l'impôt de Mexico-Ténochtitlan, comprenant en tout neuf mille cinq cent soixante-dix-sept
    pesos et quatre tomines
= comme revenant à notre grand monarque qui tient sa résidence en Espagne
~ Married couples of Chalco paid seven and a half tomines and two measures of maize.

@C 1570 | other | Tenango del Aire
After 106 years the people of Tenanco go home to the town that Moctezuma I drove them from
“Then also people went again to the town of Tenanco; after a stay of a hundred and six years … they came back to the
    seat of the old town of Tenanco Texocpalco; it had been left when Moteuczoma the Elder … had subdued us, the
    Chalca.”
= Alors aussi on se rendit de nouveau à la ville de Tenanco ; après avoir séjourné durant cent six ans
= on revint dans la résidence de l'ancienne ville de Ténanco-Texocpalco ; on l'avait quittée lorsque Moteuhcçoma
    l'ancien

@C 1571-11-02 | religion | Mexico City
Inquisitor Pedro Moya de Contreras arrives and sets up the Inquisition in Mexico
“On Friday the 2nd of the month of November Don Pedro Moya de Contreras arrived, inquisitor and great judge, who
    established the Inquisition at Mexico; he was sent by the Holy Father and the king of Spain.”
= Le vendredi, 2 du mois de novembre, arriva Don Pedro Moya de Contreras, inquisiteur et grand justicier, qui établit
    l'inquisition à México ; il était envoyé par le Saint-Père et le roi d'Espagne

@C 1572-04-20 | religion | Mexico City
Pedro de Gante, the singing master who twice refused to be archbishop, is buried
“He was a master of singing at Mexico; he was buried on Sunday the 20th of the month of April … but twice our dear
    Father Fray Pedro de Gante refused to comply with the emperor's will.”
= était maître de chant à México ; on l'enterra, le dimanche, 20 du mois d'avril
= mais deux fois notre cher Père Fray Pedro de Gante refusa de se conformer à la volonté de l'empereur

@C 1572 | religion | Mexico City
The first Jesuits come to Mexico under Father Pedro Sánchez
“In the said year, on the 23rd of the month of June, there set out from Spain, sent by our great monarch Philip II to
    go to New Spain, fourteen monks of the Company of Jesus.”
= En cette dite année, le 23 du mois de juin, partirent d'Espagne, envoyés par notre grand monarque Philippe II pour
    se rendre dans la Nouvelle-Espagne, quatorze moines de la Compagnie de Jésus

@C 1572 | other | ~Amecameca
A star ‘all in flames’: Tycho Brahe's new star is seen in Mexico too
“Then also there appeared a star in the direction of Acolhuacan, all in flames.”
= Alors aussi parut une étoile du côté d'Acolhuacan, tout enflammée
~ It must be the supernova that blazed up in November 1572. Acolhuacan is the country of Texcoco, to the north.

@C 1576 | epidemic | Amecameca
The great pestilence: blood runs from mouth and nose, no remedy helps, and hunger follows
“The blood came out without effort by the mouth and by the nose and brought on death; there was no remedy, and so a
    very great number of common people died in the whole of New Spain. … We were dying of hunger here.”
= le sang sortait sans effort par la bouche, par le nez et entraînait la mort ; il n'y avait point de remède, aussi un
    très grand nombre de gens du peuple moururent dans toute la Nouvelle-Espagne
= nous mourions ici de faim
~ The sickness began in August and was worst in September. It is the second great cocoliztli.

@C 1576-10 | disaster | Amecameca
In the middle of the pestilence frost comes night after night, for six weeks
“Then it froze for fifteen days of the said month of September, and this went on during the 31 days of the month of
    October; the mortality reigned at the same time.”
= Alors il gela pendant quinze jours dudit mois de septembre et cela continua pendant les 31 jours du mois d'octobre ;
    la mortalité régnait en même temps

@C 1576-11 | epidemic | Coyoacan
Three thousand people of Coyoacan die of the pestilence
“Then three thousand people of Coyoacan died, carried off by the plague and pleurisy; during the thirty days of the
    month of November that the evil reigned there was mortality, and during the whole month of December too.”
= Alors moururent trois mille Cuyohuaques emportés par la peste et la pleurésie ; pendant les trente jours du mois de
    novembre que régna le mal, il y eut mortalité, ainsi que durant tout le mois de décembre
~ Its lord, Don Lorenzo de Guzmán, had died of it, and the brother who followed him died soon after.

@C 1577-04 | epidemic | ~Mexico City
The pestilence ends after eight months; it has killed the natives and spared the Spaniards
“In the whole of New Spain common people and people of colour died; there were only a few victims among the
    Spaniards.”
= dans toute la Nouvelle-Espagne moururent des gens du peuple et des gens de couleur ; il n'y eut que quelques
    victimes parmi les Espagnols

@C 1577-11 | other | ~Amecameca
A comet ‘like a road’ hangs in the west, so bright that people are terrified
“A comet appeared in the month of November, which shone and looked like a road; it threw a dazzling light and showed
    itself on the side of the sunset; people were extremely frightened.”
= parut, au mois de novembre, une comète qui brillait et ressemblait à un chemin ; elle jetait une lumière éclatante
    et se montrait du côté du couchant ; on était extrêmement effrayé
~ It is the great comet that Tycho Brahe measured in Denmark. In December it vanished.

@C 1578 | religion | Mexico City
Mexico decks its streets for a procession with bones of St Peter and many other relics
“People went to the metropolitan church, where the relics were laid down, the bones of St Peter, apostle, and many
    other relics and bones of saints. … We adorned with much care the streets of Mexico through which the procession
    passed.”
= on se rendit à l'église métropolitaine où furent déposés les reliques, les ossements de saint Pierre, apôtre, ainsi
    que beaucoup d'autres reliques et ossements de saints
= nous ornâmes avec beaucoup de soin les rues de México par où passa la procession
~ They came from Rome, a gift of the pope to the Jesuits of Mexico.

@C 1579 | epidemic | Mexico City
The nosebleed sickness comes back to Mexico and kills many common people
“Then also the epidemic raged again at Mexico, the blood came out by the nose, and many of the common people died.”
= Alors aussi l'épidémie sévit de nouveau à México, le sang sortait par le nez, et beaucoup de gens du peuple
    moururent

@C 1580-10-09 | other | ~Mexico City
A comet shines in the west, bright enough to be seen from everywhere
“On Sunday the 9th of the month of October a comet appeared again and shone, which was seen from every side, so great
    was its brightness; it stood on the side of the sunset.”
= le dimanche, 9 du mois d'octobre, parut de nouveau et brilla une comète, que l'on aperçut de toutes parts, tellement
    sa clarté était grande ; elle était placée du côté du couchant

@C 1582-05 | disaster | Sacromonte of Amecameca
An earthquake brings down the little church on the hill of Amaquemecan
“There was a great earthquake; the little church of Santa Cruz, which was on the height of Amaqueme, fell down in the
    month of May.”
= Alors eut lieu un grand tremblement de terre ; la petite église de Santa-Cruz, qui était sur la hauteur d'Amaquémé,
    s'écroula, au mois de mai

@C 1583-06-20 | religion | Sacromonte of Amecameca
The hermit friar's cave on the hill of Amaquemecan is made a holy sepulchre
“On the 20th of the month of June the holy sepulchre was made in a wonderful way in the rock at the top of mount
    Amaqueme; … at the very place where the great saint Fray Martín de Valencia buried himself and lived in retreat.”
= le 20 du mois de juin, fut fait d'une façon merveilleuse le saint sépulcre dans le rocher au sommet du mont Amaquémé
= à l'endroit même où s'ensevelit et vécut dans la retraite le grand saint Fray Martin de Valencia
~ It is the shrine of the Sacromonte, still a place of pilgrimage.

@C 1583 | religion | Mexico City
The crucifix found at Totolapan is carried into Mexico; all the friars go out to meet it
“Then also the holy crucifix that had been discovered at San Guillermo Totollapan was brought to Mexico. … It was to
    the slaughterhouse of Xolloco that all the friars came to receive it.”
= Alors aussi on transporta à México le saint crucifix qui avait été découvert à San-Guillermo Totollapan
= C'est à l'abattoir de Xolloco que vinrent le recevoir tous les religieux
~ It was two days after Palm Sunday.

@C 1585-01-15 | disaster | Mexico City Metropolitan Cathedral
Part of the choir of Mexico's cathedral falls just before the bishops' council
“On Monday, 15 January, a part of the choir of the metropolitan church fell, where the Council was to take place.”
= Le lundi, 15 janvier, tomba une partie du chœur de l'église métropolitaine, où devait avoir lieu le Concile
~ That 15 January was a Tuesday.

@C 1585 | religion | Mexico City
Six bishops in mitres walk through Mexico for the provincial council
“The bishops came from all sides and gathered here. … Six bishops and all the monks took part in the procession.”
= Les évêques vinrent de tous côtés et se rassemblèrent ici
= Six évêques et tous les religieux prirent part à la procession
~ The council sat from 20 January to 18 October. The bishop of Guatemala had come too.

@C 1588 | politics | Amecameca
A Spanish judge jails the king of Tecuanipan, and the parish priest is sent away as well
“This judge had Don Esteban de la Cruz de Mendoza, lord of the Chichimecs, sovereign of Tecuanipan, imprisoned. … Then
    also our dear Father Fray Juan Páez, vicar, was sent away.”
= Ce juge fit incarcérer Don Estevan de la Cruz de Mendoza, seigneur des Chichimèques, souverain de Tecuanipan
= Alors aussi on renvoya notre cher Père Fray Juan Paez, vicaire
~ He had ruled for thirteen years.

@C 1589 | religion | Santa Fe
A hermit from Madrid does such hard penance near Mexico that he dies of it
“There he gave himself up to penance and laid so many practices on himself that he died; he had hardly arrived from
    Spain, from Madrid.”
= Là il se livra à la pénitence et s'imposa tant de pratiques qu'il mourut ; il arrivait à peine d'Espagne, de Madrid
~ His name was Diego López. He had settled two leagues from Mexico on 22 May.

@C 1590-02-24 | religion | Mexico City
The Inquisition dresses many Spaniards in yellow for their penance
“There was a sentence that forced many Spaniards to do penance, and by virtue of which the condemned were covered with
    sanbenitos or yellow garments.”
= il y eut une sentence qui obligea beaucoup d'Espagnols à faire pénitence et en vertu de laquelle on recouvrit les
    condamnés de sanbenitos ou vêtements jaunes
~ Governor Luis de Carvajal of Nuevo León and his family, accused of keeping Jewish customs, were among them.

@C 1590-10-14 | religion | Mexico City
After a last mass the old church of San Francisco, the first friars' church, is pulled down
“When the Spaniards had heard the mass, the old church of San Francisco at once began to fall down.”
= lorsque les Espagnols eurent entendu la messe, aussitôt commença à s'écrouler l'ancienne église de San Francisco
~ It had served the twelve first Franciscans. A chapel stood ready for a new one.

@C 1591-04-12 | religion | Mexico City
On Good Friday the Mexica brothers of La Soledad carry their first procession through Mexico
“On Good Friday, the 12th of the month of April, the new brotherhood called de la Soledad was born at Mexico; … the
    Mexican brothers belonging to our well-beloved mother of Solitude made a procession.”
= le Vendredi-Saint, 12 du mois d'avril, prit naissance à México la nouvelle confrérie nommée de la Soledad
= les confrères Mexicains appartenant à notre bien-aimée mère de la Soledad firent une procession
~ Its officers were taken from the Mexica “and not from the Spaniards”.

@C 1592 | epidemic | Amecameca
Influenza kills many small children at Amaquemecan
“Then there were many young children who died of the influenza.”
= Alors il y eut beaucoup de jeunes enfants qui moururent de la grippe
~ In the same year a second tribute of four reals was asked of everyone.

@C 1602 | economy | Amecameca
Ten nets of maize for seven years: the maize tax of Amaquemecan was never higher
“In this year ten nets (or measures) of maize were paid for seven years; the judge Francisco de Zaragoza took seven
    reals from each. … Our tax of maize then reached its height.”
= En cette année, on paya dix filets (ou mesures) de maïs pour sept ans ; le juge Francisco de Zaragoza prit à chacun
    sept réaux
= notre impôt de maïs fut alors porté au comble

@C 1604 | disaster | ~Amecameca
Young maize withers everywhere; measles, quinsy and dysentery are very bad
“Then also the new stalks of the maize dried up everywhere, and the measles was extremely severe, and so were the
    quinsy and the flux.”
= Alors aussi les tiges nouvelles de maïs se desséchèrent partout, et la rougeole fut extrêmement grave, ainsi que
    l'esquinancie et la diarrhée

@C 1606 | epidemic | ~Amecameca
A year of many deaths: sickness does not leave the country
“There was great mortality, the diseases were permanent.”
= Il y eut grande mortalité, les maladies étaient en permanence

@C 1610-01 | disaster | Amecameca
Snow fills the streets, a storm fells trees and rocks, and horses, oxen and sheep die
“Everywhere a great quantity of snow fell in the streets, which did not happen every year; and at the end of January a
    very violent wind blew, which threw down trees everywhere and overturned rocks; the horses and the oxen died
    because of the snow, and the sheep too.”
= partout tomba dans les rues une grande quantité de neige, ce qui n'arrivait pas chaque année ; et à la fin de
    janvier, il fit un vent très violent qui abattit partout les arbres et renversa des rochers ; les chevaux, les
    bœufs moururent à cause de la neige, ainsi que les moutons

@C 1612-04-29 | culture | Tlalmanalco
Nobles, lords and great ladies in mourning go to Tlalmanalco for the queen who died in Spain
“Everybody went to Tlalmanalco, all put on mourning, nobles, lords and great ladies.”
= Tout le monde se rendit à Tlalmanalco, tous prirent le deuil, nobles, seigneurs et grandes dames
~ Queen Margaret of Austria had died in October 1611.
'''


if __name__ == '__main__':
    main()
