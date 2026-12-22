#!/usr/bin/env python3
"""Guatemala, about 1450 to 1560: the Annals of the Cakchiquels, from a public-domain book on the Internet Archive.

A lord of the Xahil family, whose grandfather and father died as king and king's heir in the plague of 1521, wrote
down in his own language, Kaqchikel, what his elders had told him and what he had lived through himself: the wars with
the K'iche', the rising of 1493, the coming of the Spaniards in 1524 and the years of tribute after it.  Read here is
the English translation of D. G. Brinton, "The Annals of the Cakchiquels" (Philadelphia, 1885), with the Kaqchikel
text that faces it.  The older part, on the wanderings from Tulan, is legend and is left out.

What is taken is chosen by hand (PICKS, at the end) and written as in tools/ethiopia.py, whose functions are used: a
head with the date, the type and the place, a label, and the passage, whose words must stand on the scanned English
pages.  "%" gives words for the date, "~" our note.

Dates.  The chronicle counts years of 400 days from "the Revolt" of a day 11 Ah and names the days by the count of 260
(thirteen numbers with twenty names).  day_name() reckons the name of a day of ours by the usual correlation of the
Maya calendars (584283).  It puts the Revolt on 20 May 1493, and fits what the chronicle says itself later on: 1 Can
on Monday 14 October 1555, 1 Tziquin on St James's day 1557, 7 Camey on St Francis's day of that year, a Monday, 3
Hunahpu on a Friday in 1552, and 2 Tihax on the day of the flood of September 1541.  All 61 ends of years bear the
names that this gives.  Older books are two days behind it (12 April 1524 for the coming to Iximche, here 14 April).
Days are Julian.  A name alone comes back after 260 days; where the year of the chronicle holds it twice and nothing
decides, the record has no day.  "1514#20" is 1514, in the 20th year after the Revolt.  Of the counts of days in the
translation three misread the Kaqchikel (it counts in scores); the notes say so.  What happened before 1493 has no
date in the chronicle, and its years are guesses.

Labels, places and notes are ours.  The labels use today's names of the peoples (Kaqchikel, K'iche', Tz'utujil).

Output tools/curated/added/cakchiquels.json, ids tp1kq{year}x{n}, n counted within the year.

    python3 tools/cakchiquels.py [--out FILE] [--worst] [--days]
"""
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ethiopia import log, picks, records, scan, write  # noqa: E402

IDS = 'tp1kq'
# item, page file, and the stretches searched: (first printed page, last, leaf - printed page); the English stands on
# the odd pages up to 187 and on every page from there on; 57 is in the introduction
SCANS = {'A': [('annalsofcakchiqu00darich', 'annalsofcakchiqu00darich_djvu.xml',
                [(57, 57, 5), *((p, p, 5) for p in range(125, 188, 2)), (188, 194, 5)])]}
HEADS = ('annalsofthecakchiquels', 'theannalsofxahila')
TOLD = {'A': 'Recorded in the Annals of the Cakchiquels, written by a lord of the Xahil family (translated by '
             'D. G. Brinton, 1885, {p})'}
CITED = {'A': 'The Annals of the Cakchiquels, transl. D. G. Brinton (1885), {p}'}
SOURCE = ('the Annals of the Cakchiquels, transl. D. G. Brinton (Philadelphia, 1885), public domain, scanned by the '
          'Internet Archive, as tools/cakchiquels.py reads them')

# name: longitude, latitude, whether the spot is only near, modern country
PLACES = {
    'Acalán': (-90.75, 15.85, 1, 'GT'), 'Antigua Guatemala': (-90.733, 14.557, 0, 'GT'),
    'Chichicastenango': (-91.111, 14.944, 0, 'GT'), 'Choloma': (-87.951, 15.613, 1, 'HN'),
    'Ciudad Vieja': (-90.767, 14.523, 0, 'GT'), 'Escuintla': (-90.783, 14.3, 0, 'GT'),
    'Iximche': (-90.996, 14.736, 0, 'GT'), 'Lake Atitlán': (-91.2, 14.7, 0, 'GT'),
    'Mixco Viejo': (-90.664, 14.872, 1, 'GT'), 'Puerto Cortés': (-87.943, 15.851, 1, 'HN'),
    "Q'umarkaj": (-91.172, 15.023, 0, 'GT'), 'Quetzaltenango': (-91.518, 14.835, 0, 'GT'),
    'San Francisco Zapotitlán': (-91.517, 14.583, 1, 'GT'), 'San Juan Comalapa': (-90.883, 14.733, 0, 'GT'),
    'San Martín Jilotepeque': (-90.794, 14.783, 1, 'GT'), 'Santiago Atitlán': (-91.23, 14.639, 0, 'GT'),
    'Sololá': (-91.183, 14.767, 0, 'GT'), 'Volcán de Agua': (-90.743, 14.465, 0, 'GT'),
    'Volcán de Fuego': (-90.881, 14.475, 0, 'GT'),
}
NAMES = ('Ymox Yg Akbal Qat Can Camey Queh Ganel Toh Tzy Batz Ey Ah Itz Tziquin Ahmak Noh Tihax Caok '
         'Hunahpu').split()
MONTHS = ('January February March April May June July August September October November December').split()


def julian_day(y, m, d):
    """The day number of a date in the Julian calendar."""
    a = (14 - m) // 12
    y, m = y + 4800 - a, m + 12 * a - 3
    return d + (153 * m + 2) // 5 + 365 * y + y // 4 - 32083


REVOLT = julian_day(1493, 5, 20)


def julian_date(j):
    """The date in the Julian calendar, in words."""
    d = datetime.date.fromordinal(j - 1721425)   # (Gregorian; ten days ahead from March 1500 on, nine before it)
    for back in (10, 9):
        e = d - datetime.timedelta(days=back)
        if julian_day(e.year, e.month, e.day) == j:
            return f'{e.day} {MONTHS[e.month - 1]} {e.year}'
    raise SystemExit(f'no Julian date for day {j}')


def day_name(j):
    """The name of a day in the count of 260: number and sign."""
    d = j - 584283
    return f'{(d + 3) % 13 + 1} {NAMES[(d + 19) % 20]}'


def ordinal(n):
    return f'{n}{"th" if n % 100 in (11, 12, 13) else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")}'


def dated(code, words):
    """The date of a pick: (year, month or None, day or None, words for the text)."""
    code, _, nth = code.partition('#')
    y, *rest = map(int, code.split('-'))
    if rest:
        j = julian_day(y, *rest)
        return y, rest[0], rest[1], words or f'on the day {day_name(j)} ({julian_date(j)})'
    if nth:
        a, b = REVOLT + 400 * (int(nth) - 1), REVOLT + 400 * int(nth)
        if not julian_date(a)[-4:] <= str(y) <= julian_date(b)[-4:]:
            raise SystemExit(f'{y} does not lie in the {ordinal(int(nth))} year after the Revolt')
        words = words or f'in the {ordinal(int(nth))} year after the Revolt, {julian_date(a)} to {julian_date(b)}'
    if not words:
        raise SystemExit(f'{code}: words are needed for a date without a day')
    return y, None, None, words


def day_names(ps):
    """Every day whose reckoned name does not stand in the passage or in the words for the date."""
    for o in ps:
        a = o['date'].split('#')[0].split('-')
        if len(a) == 3:
            name = day_name(julian_day(*map(int, a)))
            n, sign = name.split()
            if not re.search(rf'\b{n}(st|nd|rd|th)? {sign[:3]}', o['q']):
                log(o['date'], name, 'does not stand in:', o['q'][:90])


def main():
    ps = picks(PICKS)
    if '--days' in sys.argv:
        day_names(ps)
    write(records(ps, SCANS, PLACES, dated, TOLD, CITED, HEADS, scan), IDS, SOURCE, 'cakchiquels.json')


# @A date | type | place (~: only near); label; “passage”; % words for the date (%~: the year is a likely one);
# = words of the scan; ~ note
PICKS = '''
@A 1450 | war | Q'umarkaj
King Quikab of the K'iche' and his Kaqchikel captains bring the highlands under their rule
“Truly many were the cities and peoples who submitted to them, and over whom they had triumphed with the king Qikab
    and all the warriors. For this great monarch inspired terror throughout the seven nations, and his warriors
    carried war in all directions”
%~ without a date
~ Quikab is usually put between about 1425 and 1475. The chronicle goes on to name more than thirty towns that he
    took.

@A 1469 | revolt | Q'umarkaj
King Quikab's two sons turn against him, and he gives up his power to the K'iche' people
“Thus Tatayac and Ahitza were opposed to their father, for they coveted the royal power, and desired the precious
    stones, the metals, the slaves and people of their father. … He gave up the power of the rulers to the people and
    divided with them his royal rights.”
%~ without a date, shortly before the founding of Iximche
~ The year is a guess: Iximche is usually said to have been founded about 1470.

@A 1470 | politics | Q'umarkaj
A Kaqchikel bread-seller beats off a K'iche' guard, and the quarrel parts the two peoples
“This woman had come to sell bread in the town of Gumarcah, and one of the guards of the Quiche prince had tried to
    take the bread from her by force; the woman had refused to give up the bread to the guard, and the man was driven
    away with a stick by the woman.”
%~ without a date, shortly before the founding of Iximche
~ The K'iche' asked for her death, and the Kaqchikel captains would not hand her over. Her name was Nimapam Xcacauh.

@A 1470 | founding | Iximche
Warned by old King Quikab, the Kaqchikel leave Chiavar and found Iximche
“Abandon this city to the revolted populace. Let your words no more be heard, my children. Go to where you can
    establish yourselves, to Iximche, on the Ratzamut. Build there houses and a city … It was on the 13th day of the
    month Yg that they abandoned the town of Chiavar”
%~ without a year
= Abandon this city to the revolted populace. Let your words no more be heard, my children. Go to where you can
    establish yourselves
= imche, on the Ratzamut. Build there houses and a city
= they abandoned the town of Chiavar, when our ancestors were forced to leave Chiavar and Tzupitagah
~ Usually put about 1470. Chiavar lay near today's Chichicastenango. “13 Yg” is a name in the count of 260 days, not a
    month.

@A 1472 | war | ~Chichicastenango
The Kaqchikel take two K'iche' strongholds in the first war between the two peoples
“Soon after the Quiches were established, two of their strongholds were seized by our ancestors; Qizqab having been
    killed by our ancestors at Xechituh, the Quiches abandoned Chakihya and Xivanul.”
%~ without a date, soon after the founding of Iximche
~ The year is a guess. The chronicle says that Chakihya is now called Santo Tomás, which is Chichicastenango.

@A 1490 | disaster | Iximche
A great cold kills the maize at Iximche, and famine follows
“At that time there occurred a great famine, brought about by great cold, which had destroyed the harvests in the
    month Uchum, and the harvests were lost through this cold.”
%~ without a date, some years before the Revolt of 1493
~ The year is a guess. A fugitive took the news to the K'iche', who made ready to attack.

@A 1491 | battle | Iximche
The K'iche' host is routed before Iximche, and its two kings are taken with their god
“The Quiches were routed in all directions, not one fought, they were put to flight and delivered over to death, and
    no one could count their slain. A great number of them were taken prisoners, together with the kings Tepepul and
    Iztayul, who delivered up their god.”
%~ on a day 10 Tzy, without a year
~ The year is a guess: the battle came after the famine and before the Revolt of 1493. The god was the image of
    Tohohil, which they had brought along.

@A 1492 | violence | Iximche
Ychal, king of the Akahals, is called to Iximche and slain as he enters the council
“His face was sorrowful as he entered the city of Iximche, where they were consulting of his death. … At his arrival
    he was called to the council, but no sooner was he entered than he was slain, and his brave companions with him.”
%~ on a day 10 Noh, without a year
~ The year is a guess, between the great battle and the Revolt of 1493. The Akahals, kin of the Kaqchikel, lived east
    of Iximche.

@A 1492 | battle | ~Iximche
Caoke makes thirteen sorties in thirteen days before his stronghold of Paraxtunya falls
“But Caoke was brave, and, far from yielding, thirteen times he descended from his town and for thirteen days
    endeavored to save his life. Finally the town of Paraxtunya having been assaulted, it was captured by our
    ancestors Oxlahuh tzy and Cablahuh Tihax”
%~ without a date
~ The year is a guess, shortly before the Revolt of 1493. Where Paraxtunya lay we do not know; its chief was an ally
    of the Tz'utujil of Lake Atitlán.

@A 1493 | politics | Iximche
A quarrel over trampled harvests at Iximche grows into civil war
“A question of land was the real cause of the struggle, when the Akahals strove with the Tukuches, because the
    harvests of the Akahals had been destroyed by the Tukuches.”
% shortly before the Revolt of 20 May 1493
~ The Tukuche chief Cay Hunahpu wanted the Akahals put to death; the two kings refused, and he rose against them.

@A 1493-5-20 | revolt | Iximche
The Tukuches rise at Iximche and are wiped out, the day from which the Kaqchikel count time
“When the dawn appeared on the day 11th Ah, the Tukuches began on the opposite side from the city, and the drums and
    trumpets of the chief Cay Hunahpu were heard. … Then began a general attack on the Tukuches; they were cut to
    pieces at once; no one resisted; the rout was complete; men, women and children were given up to slaughter. The
    chief Cay Hunahpu was slain”
~ From this “Revolt” the chronicle reckons its years, of 400 days each. Our day comes from its name.

@A 1493-5-20 | war | Iximche
Four women fight in the battle at the bridge of Iximche, and their images are set up after it
“There were four women who had armed themselves with lances and bows, and taken part in the battle, fully equal to
    four young men. The arrows launched by these heroines struck the very mat of Chucuybatzin. … The chiefs of the
    battle afterwards set up the images of these women before the buildings of the Zotzils and the Xahils”
% on the day of the Revolt, 11 Ah (20 May 1493)
~ Chucuybatzin led the rebels. Brinton says that an earlier translator read this passage very differently.

@A 1493-12-12 | battle | ~Chichicastenango
Fugitive Tukuches beat the K'iche' near Chiavar
“these Tukuches removed to Chiavar and put to death the Quiches, who yielded in a battle at a place named Yaxontzui,
    on the day 9th Caok.”
~ Brinton writes “thirty-one days after the revolt”; the Kaqchikel text beside it speaks of the eleventh score of
    days, and 9 Caok was the 206th day.

@A 1494-3-28 | violence | Iximche
Cinahitoh, a hero of the day of the Revolt, is put to death for wanting to rule alone
“Cinahitoh wished to exercise the power alone, above the chieftains, therefore Cinahitoh was condemned by all the
    chiefs, and his death was carried into effect in the city on the day 11th Can.”
~ Brinton writes “the 36th day after the revolt”; the Kaqchikel text has the sixteenth score of days, and 11 Can was
    the 312th day.

@A 1494-6-14 | violence | Iximche
The chief orator Ahmoxnay is hanged at Iximche for stopping the ruler's messengers
“One year less ten days after the revolt was hanged the chief orator Ahmoxnay on the day 11th Akbal. This chief
    perished because he had stopped the messengers of the ruler.”
~ A year of this count has 400 days.

@A 1495-7-12 | battle | ~Lake Atitlán
The Tz'utujil of Lake Atitlán are beaten at Zakcab, and two of their rulers are slain
“It was not much less than two years after the defeat of the Tukuches, when the Tzutuhils were defeated at Zakcab on
    the day 1st Ahmak. The Tzutuhils were cut to pieces and their rulers Nahtihay and Ahqibihay were slain.”

@A 1497#4 | revolt | Q'umarkaj
A revolt breaks out among the K'iche', and the exiled Tukuches join it
“On the day 3 Queh there was a revolt in Quiche. The Tukuches went to take part, and joined in the revolt in Quiche.”
~ 3 Queh came twice in that year, on 15 September 1496 and on 2 June 1497.

@A 1498#5 | violence | ~Mixco Viejo
The Kaqchikel take Mixco and kill its people, who had wanted to be free of them
“During the fifth year those of Mixco were put to death; being tributaries of the king Cablahuh Tihax, they wished to
    make themselves independent. On the day 7 Camey, the town of Mixco was taken and its inhabitants slain by the
    chiefs.”
~ 7 Camey came twice in that year, on 18 December 1497 and on 4 September 1498. Mixco was a town of the Poqomam; we
    put it at the ruins now called Mixco Viejo.

@A 1498#5 | violence | ~San Martín Jilotepeque
Mexican traders at Xivico are put to death for siding with an enemy of the Kaqchikel
“At the same time were put to death the Yaquis of Xivico, because they had taken part with the king Vookaok”
~ Brinton explains the Yaquis as Aztec merchants. Where Xivico lay we do not know.

@A 1498-11-4 | battle | Iximche
The Akahals and their king are cut to pieces before Iximche for wanting to be free
“Six days were wanting to complete five years from the revolt when the Akahals were cut in pieces before the town,
    with their king, because they wished to be independent of the town.”
% six days before the end of the fifth year after the Revolt (4 November 1498)

@A 1501#8 | battle | ~Lake Atitlán
The Tz'utujil are slaughtered by the men of Xeynup and Xepalica
“In the eighth year after the revolt, the Tzutuhils were defeated by those of Xeynup and Xepalica; they were
    slaughtered, Zakbin and Ahmak having perished in the action on the day 13 Ahmak.”
~ 13 Ahmak came twice in that year, on 10 February and on 28 October 1501.

@A 1504-4-20 | politics | Iximche
King Oxlahuh Tzii makes all the seven nations come to Iximche
“Twelve days were lacking to complete the tenth year after the revolt when the Cakchiquels put on their shields on
    account of the king our ancestor, Oxlahuh tzy; for truly he showed great power in making all the seven nations
    come to Iximche, which he did on the day 8 Imox.”

@A 1508#14 | death | Iximche
Princess Vooqueh, who had married a son of the great K'iche' king Quikab, dies
“On the day 13 Tziquin died the princess Vooqueh who had married Lahuh Tihax, son of Qikab.”
~ 13 Tziquin came twice in that year, on 17 August 1507 and on 3 May 1508.

@A 1508-7-23 | death | Iximche
King Oxlahuh Tzii of the Kaqchikel dies, and all four tribes accept his son Hunyg
“Little was lacking to complete the fourteenth year after the Revolt when the king our ancestor Oxlahuh tzy also died.
    … Truly this king had made himself feared by his power … Hunyg was the name of his first son, and he obtained the
    power when the king Oxlahuh tzy his father died, and all four of the tribes gave their consent”
~ Brinton prints the day as 13 Ahmak; the Kaqchikel text beside it has 3 Ahmak, which does fall near the end of that
    year.

@A 1509#15 | death | Iximche
King Cablahuh Tihax of Iximche dies, and his son Lahuh Noh follows him
“Then died the king Cablahuh Tihax; this king died on the day 4 Ey. … Then began also to reign the king Lahuh Noh,
    eldest son of the king Cablahuh Tihax.”
~ 4 Ey came twice in that year, on 4 February and on 22 October 1509. The Kaqchikel always had two kings, of two
    families.

@A 1510-7-6 | politics | Iximche
A great embassy from King Moctezuma of Mexico reaches Iximche
“The Yaquis arrived on the day 1 Toh, sent by the king Modeczumatzin, king of the Mexicans. … And we ourselves saw
    these Yaquis of Culuacan when they arrived; and they came in old times in great number, these Yaquis, O my
    children”
~ The writer, then a child, speaks of himself here for the first time.

@A 1511-5-21 | war | Q'umarkaj
The Kaqchikel break into the K'iche' country, and the war begins afresh
“During the year the war broke out afresh with the Quiches. On the day 8 Ganel Quiche was entered and taken when Hunyg
    our ancestor was ruling”

@A 1513-3-22 | other | Iximche
Great flights of doves pass over Iximche and frighten the people
“During this year the beasts and doves came out of the forests, and on the day 3 Caok the doves passed over the city
    of Iximche, and truly it was terrifying to see the beasts.”

@A 1513-7-3 | disaster | Iximche
Locusts pass over Iximche, a hundred days after the doves
“One hundred days after the doves had been seen to come from the woods, the locusts came. It was on the day 2 Yg that
    they passed over the city, and really it was terrifying to see them pass.”

@A 1514-1-3 | disaster | Iximche
Iximche burns while King Hunyg is away on the other side of the river
“on the day 4 Camey the city was injured by fire. The king Hunyg was at the time absent on the other side of the
    river; our fathers and ancestors were also absent. But when the city burned, we saw it all, we, my children.”
~ Brinton adds that nine persons died; the Kaqchikel words can also mean nine score days, which is the time since the
    locusts.

@A 1514#20 | battle | ~Iximche
The Kaqchikel destroy a K'iche' force by the river of the Tzotzils
“the Quiche men were destroyed near the river of the Tzotzils, by our ancestors; a great number of other principal men
    were conquered when this war occurred.”

@A 1515#20 | battle | ~Iximche
Beaten again at Mukche, K'iche' nobles are taken, and many are put to death slowly
“The Quiches were again beaten and suffered loss at Mukche, because they entered there. A great number of their
    principal counselors and nobles were lost; many were put to death slowly, and many were taken prisoners by our
    ancestors.”

@A 1517-1-29 | war | ~Iximche
Kings Hunyg and Lahuh Noh occupy the fortress of Cakhay with all the seven nations
“On the day 8 Ganel the fortress was occupied and truly the chiefs made their great power felt. All those of the seven
    nations came with Hunyg and Lahuh Noh, to make war”

@A 1518#23 | battle | ~Iximche
The K'iche' are beaten once more, and Yaxonkik, a prince's son, is slain
“During this year the Quiches were again defeated by our fathers and ancestors. The battle was gained by the arms and
    the bravery of those of Cokolahay, whose divisions met face to face the leader of the Quiches and his warriors.
    There was slain Yaxonkik son of the Prince Ahpoptuh.”

@A 1520#25 | epidemic | Iximche
A plague with coughing and bleeding breaks out among the Kaqchikel
“In the course of the fifth year the pestilence began, O my children. First there was a cough, then the blood was
    corrupted, and the urine became yellow. The number of deaths at this time was truly terrible.”
~ The fifth year of the second score. Probably one of the diseases brought over the ocean, perhaps smallpox; it came
    before the Spaniards did.

@A 1521-3-14 | war | Escuintla
As the plague spreads, the Kaqchikel carry war to Panatacat on the Pacific side
“On the day 5 Ah war was carried to Panatacat by our ancestor, and then began the spread of the pestilence. Truly the
    number of deaths among the people was terrible”
~ Panatacat was the Kaqchikel name of Escuintla.

@A 1521-4-16 | death | Iximche
King Hunyg dies in the plague at Iximche, and two days later his eldest son
“on the day 14 Camey died the king Hunyg, your grandfather. But two days afterward died our father, the Counselor
    Balam, one of the ancients, O my children.”
~ Day numbers stop at 13, and the Kaqchikel text beside it has 12 Camey. The writer was Balam's son.

@A 1521#26 | epidemic | Iximche
Half the people of Iximche flee to the ravines from the plague, and the dead lie unburied
“the stench was such that men died of it alone. Then perished our fathers and ancestors. Half the people threw
    themselves into the ravines, and the dogs and foxes lived on the bodies of the men. … Thus did we become poor, O
    my children, and thus did we survive, being but a little child”

@A 1521-8-13 | ruler | Iximche
Cahi Imox and Belehe Qat are chosen kings of the Kaqchikel
“A hundred days after the death of the kings Hunyg and Lahuh Noh, there were elected as kings Cahi Ymox and Belehe
    Qat, on the day 1 Can.”
~ By our reckoning it was the very day on which Tenochtitlan fell to Cortés.

@A 1521-9-4 | revolt | Santiago Atitlán
Two Tz'utujil rulers are driven out by a rising and ask for soldiers at Iximche
“Twenty days after the chiefs began to rule there was an insurrection against the Ahtziquinahay. It occurred on the
    day 10 Queh, and the chiefs Ahtziquinahay and Qicihay went to Iximche on account of the revolt, coming to raise
    soldiers.”

@A 1521-9-18 | war | ~Santiago Atitlán
Kaqchikel warriors crush the Tz'utujil rebels and take the town of Xepoyom
“Twelve of the Tzutuhil villages were destroyed by the Tzotzil Tukuches on the day 11 Ymox and the Tzutuhils were
    slain. Very many were taken prisoners. Therefore the Tzutuhils in fear of death were made to give up their
    treasures and the town of Xepoyom was taken.”
~ The Kaqchikel may mean the twelfth day after the rising, and not twelve villages.

@A 1521-11-7 | battle | ~Lake Atitlán
The two kings' men do slaughter at the rock of Lakam, by Lake Atitlán
“On the day 9 Batz there was slaughter at the rock of Lakam at Chitulul. Not many warriors took part. Only the men of
    Belehe qat and Cahi Ymox were engaged.”

@A 1522-5-24 | culture | Iximche
A year after the plague, the young writer of the Kaqchikel annals takes a wife
“In this year we married your mother, O my children, one year after the death of your grandfather. We took her to wife
    on the day 12 Toh.”

@A 1523#28 | war | Q'umarkaj
The war between the K'iche' and the Kaqchikel comes to an end
“During this year the Quiche war ceased”
~ The Kaqchikel text goes on, as we read it, that it ceased in its eleventh year; it had begun in 1511.

@A 1524-2-22 | battle | ~San Francisco Zapotitlán
The Spaniards under Pedro de Alvarado destroy a K'iche' force at Xetulul
“On the day 1 Ganel the Quiches were destroyed by the Castilians. Tunatiuh Avilantaro, as he was called, conquered all
    the towns. Their countenances were previously unknown and the people rendered homage to sticks and stones.”
~ Tunatiuh, the Sun, was the Mexicans' name for Alvarado. Older books put 1 Ganel on 20 February.

@A 1524-3-9 | violence | Q'umarkaj
Alvarado burns the kings of the K'iche' alive
“On the day 4 Qat three chiefs, the king and the next in rank were burned alive by Tunatiuh, nor was the heart of
    Tunatiuh satisfied with war.”
~ Older books put 4 Qat on 7 March.

@A 1524 | war | Iximche
The Kaqchikel send Alvarado 400 men against the K'iche'; the rest of the warriors refuse to go
“Immediately the words of Tunatiuh were published, and 400 men went forth to the slaughter of the Quiches; but they
    were only those of the city, the other warriors refusing to obey the chiefs.”
% between 9 March and 14 April 1524
~ Alvarado himself wrote of 4,000 men.

@A 1524-4-14 | politics | Iximche
The Spaniards come to Iximche as guests, and the Kaqchikel chiefs take them for gods
“It was on the day 1 Hunahpu when the Castilians arrived at Iximche with their chief, Tunatiuh. … There was no
    fighting and Tunatiuh rejoiced when he entered Iximche. Thus did the Castilians enter of yore, O my children; but
    it was a fearful thing when they entered; their faces were strange, and the chiefs took them for gods.”
~ Often given as 12 April. Our day comes from the name 1 Hunahpu, reckoned so that the church feasts named later in
    the chronicle fit.

@A 1524-4-20 | battle | Santiago Atitlán
Spaniards and Kaqchikel conquer the Tz'utujil of Lake Atitlán
“Only five days after, Tunatiuh went forth from the capital. Then the Tzutuhils were conquered by the Castilians. It
    was the day 7 Camey that the Tzutuhils were destroyed by the Castilians.”

@A 1524-5-11 | battle | Escuintla
Alvarado and his Mexican allies destroy the people of Panatacat on the way to Cuzcatlán
“Twenty-five days afterwards Tunatiuh went forth from the capital to Cuzcatan going there to destroy Atacat. On the
    day 2 Queh, Atacat was slain by the Castilians, with all his warriors. There went with Tunatiuh all his Mexicans
    to this battle.”
~ Panatacat was the Kaqchikel name of Escuintla.

@A 1524-7-23 | war | Iximche
Alvarado is back at Iximche from Cuzcatlán, and is given a chief's daughter
“On the day 10 Hunahpu he returned from Cuzcatan. He had been absent only 40 days to make the conquest at Cuzcatan
    when he returned to the capital. Then Tunatiuh asked for a daughter of one of the chiefs, and she was given to
    Tunatiuh by the chiefs.”
~ Two days later, on St James's day, he founded the first Spanish town of Santiago at Iximche.

@A 1524 | violence | Iximche
Alvarado demands the Kaqchikel's gold and cuts the ornaments from three chiefs' ears
“If you do not bring me the precious metal in all your towns, choose then, for I shall burn you alive and hang you …
    Then Tunatiuh cut from three of them the gold ornaments they wore in their ears. The chiefs suffered keenly from
    this violence, and wept before him.”
% between 23 July and 28 August 1524

@A 1524-8-28 | revolt | Iximche
At the word of a man who calls himself the lightning, the Kaqchikel desert Iximche
“I am the lightning; I will destroy the Castilians. … The day 7 Ahmak was that of the going forth. They deserted the
    city of Iximche on account of the priest of the Demon, and the chiefs left it. … Tunatiuh shall die, said they.”

@A 1524-9-7 | war | Iximche
Alvarado opens war on the Kaqchikel, who scatter in the forests
“Ten days after we had left the city, war was begun by Tunatiuh. On the day 4 Camey began our destruction. Then began
    our misery. We scattered in the forests; all our towns were taken, O my children; we were slaughtered by
    Tunatiuh.”

@A 1524#29 | war | ~Iximche
The Kaqchikel dig pitfalls against the Spaniards' horses
“They made trenches, they dug pitfalls, that the horses might be killed, and war was waged by their men. Many men of
    the Castilians were slain, and many horses killed in the pitfalls.”

@A 1525#30 | war | ~Iximche
With fresh troops the Spaniards break the strength of the Kaqchikel
“But the Castilians having received aid in this tenth year at Xepau, carried on the war with such vigor that they
    destroyed the forces of the nation.”
~ Where Xepau lay we do not know.

@A 1526-2-9 | war | Iximche
Alvarado sets fire to deserted Iximche, as the Kaqchikel tell it
“On the day 4 Camey, two years less six months after the beginning of the war, he set fire to the capital and
    returned.”
~ Others blame a band of Spanish deserters for the fire.

@A 1527-3-29 | war | San Juan Comalapa
The Spaniards come to Chiixot, and the killing of the Kaqchikel begins again
“On the day 1 Caok our slaughter by the Castilians began. They fought with the nation and persisted in war. Death
    ravaged us again, but the whole country continued to refuse tribute.”
~ Chiixot is today's Comalapa.

@A 1527#32 | founding | Ciudad Vieja
The Spaniards settle at Bulbuxya, where their capital of Santiago will stand until 1541
“Then Bulbuxya was occupied by the Castilians. During this year the war was continued, but the whole country refused
    the tribute”
~ Bulbuxya is Almolonga, now Ciudad Vieja; the city was laid out there on 22 November 1527.

@A 1528-1-14 | economy | Sololá
At Tzololá the Kaqchikel begin to pay tribute, and a son is born to the chronicler that day
“Three hundred days after Chiixot was taken, began the payment of tribute to the Captain by Chinta Queh. It was here
    at Tzolola, on the day 6 Tzi, that the tribute began. … Thou wert born, O my son, on that day, 6 Tzi, on which the
    tribute began. Deep, indeed, were the sufferings we underwent to escape from the wars”

@A 1530-5-10 | politics | Ciudad Vieja
After more than five years in the forest, the two Kaqchikel kings come before Alvarado
“many chiefs, all the fathers of the chiefs and their sons, and a multitude of people accompanied the chiefs. On the
    day 8 Noh they reached Panchoy. Then Tunatiuh rejoiced with the chiefs, when their faces were seen again before
    Tunatiuh.”
~ Brinton gives them “eighty-six days” in the woods; from the flight of 1524 to the day before this there are in truth
    five years of 400 days and 80 days.

@A 1531#35 | economy | Ciudad Vieja
Alvarado demands 500 men and 500 women for the gold washings, and as many to build his city
“there were demanded as tribute five hundred men and five hundred women to go to the gold washings; all the people
    were busy seeking gold. Five hundred men and five hundred women were also demanded by Tunatiuh to aid in building
    Pangan for his princely residence. All that, yes, all that, we ourselves witnessed, O my children.”

@A 1532-9-26 | death | ~Iximche
Belehe Qat, king of the Kaqchikel, dies while washing gold for the Spaniards
“He died on the 7th Queh, when employed in washing for gold and silver. As soon as he was dead Tunatiuh set to work to
    appoint his successor.”

@A 1533 | ruler | ~Iximche
The Kaqchikel princes are made to seat Don Jorge, Alvarado's choice, on the throne
“Three hundred and forty days after the death of Belehe Qat the princes were forced to place Don Jorge in possession
    of the throne.”
% about 1 September 1533

@A 1534#38 | politics | Iximche
King Cahi Imox withdraws to old Iximche, for even he has to pay tribute
“In the course of this year the king Cahi Ymox Ahpozotzil withdrew and went to inhabit the capital. He intended to
    separate from the others, because the tribute had been imposed on all the chiefs, even on the king himself”

@A 1536 | war | Choloma
On his way to Spain, Alvarado destroys the people of Choloma in Honduras
“During this year Tunatiuh departed for Castile, making new conquests on his road. Thus he destroyed those of
    Tzutzumpan and of Choloma; and many other towns were destroyed by Tunatiuh.”
% in the 39th year after the Revolt, which ended on 4 February 1536
~ Spanish sources have him in Honduras in the summer of 1536.

@A 1536 | disaster | Volcán de Agua
The mountain Hunahpu, the Volcán de Agua, is seen to tremble
“I saw Hunahpu tremble a little while before the prince Mantunalo arrived here.”
% shortly before 18 May 1536

@A 1536-5-18 | politics | Ciudad Vieja
Judge Alonso de Maldonado arrives, and burnings, hangings and gold washing stop
“on the 11th Noh, Prince Mantunalo arrived. The prince Mantunalo arrived to relieve the nation from its sufferings;
    the washing for gold and silver promptly ceased, and the tribute of young men and women ceased; the burnings alive
    and the hangings ceased”

@A 1539-5-2 | violence | ~Puerto Cortés
Back from Spain, Alvarado kills the Kaqchikel lord Caok with his sword
“the prince Tunatiuh arrived, landing at Porto Cavayo. When Tunatiuh came back from Castile with the position of
    commander, each of us went before him to receive him, O my children. It was then that he killed with his sword the
    Ah-tzib Caok on account of his lineage; it was on the day 11 Ahmak that he killed the Ah-tzib.”
~ Porto Cavayo is Puerto de Caballos, now Puerto Cortés, where he had landed on 4 April. The title Ah-tzib means
    scribe.

@A 1540-5-28 | violence | Ciudad Vieja
Alvarado hangs Cahi Imox, the last of the two kings who had received him at Iximche
“Two hundred and sixty days after his return, Tunatiuh hanged the king Ahpozotzil Cahi Ymox, on the day 13 Ganel. They
    hanged with him Quixavit Caok, by order of Tunatiuh.”

@A 1541-3-1 | violence | ~Iximche
The lord Chuvy Tziquinu is seized on the road and hanged, with seventeen other chiefs
“They hanged him on the day 4 Can at Paxaya. They seized him on the road and executed him secretly. Seventeen other
    chiefs were hanged at the same time.”
~ He had angered Alvarado.

@A 1541 | death | ~Iximche
News reaches the Kaqchikel that Alvarado has met his death at Juchipila in Mexico
“One hundred days after the prince Chicbal had been hanged, came the news that Tunatiuh had met his death at
    Xuchipillan.”
% in the summer of 1541
~ He died on 4 July 1541 after a fall under a horse in the Mixtón war. Chicbal, a lord, had been hanged on a day 4 Ig.

@A 1541-9-10 | disaster | Ciudad Vieja
Water bursts from the mountain Hunahpu and destroys the Spaniards' capital
“On the day 2 Tihax the waters burst from the mountain Hunahpu, rushing out from the interior of the mountain, and
    enveloped the Castilians in destruction. The wife of Tunatiuh was then drowned.”
~ In the night of 10 to 11 September. Hunahpu is the Volcán de Agua; Alvarado's widow was Beatriz de la Cueva.

@A 1542-2-10 | religion | ~Iximche
Two Dominican friars come from Mexico and begin to teach the Kaqchikel in their own tongue
“They arrived from Mexico on the day 12 Batz, and we began to receive instruction from our fathers of St. Dominic.
    Then also appeared the Doctrina in our language. Our fathers, Brother Pedro and Brother Juan were the first who
    taught us the word of God.”
~ They were Pedro de Angulo and Juan de Torres.

@A 1545#48 | religion | ~Iximche
Dominicans and Franciscans among the Kaqchikel part ways over the ashes of Ash Wednesday
“In the course of the year our fathers of St. Dominic separated from those of St. Francis, on account of ashes; the
    latter went away.”
~ Ash Wednesday fell on 18 February in 1545.

@A 1547-10-30 | founding | ~Sololá
The Kaqchikel are fetched from caves and ravines and settled in towns
“then they commenced to gather together the houses in groups, by order of the ruler, Juan Roser, and the people came
    forth from their caves and ravines. On the day 7 Caok the capital was repeopled, and we were there with all the
    tribes.”
~ Juan Rogel was a judge of the royal court. Sololá counts this day as that of its founding.

@A 1549#52 | politics | Antigua Guatemala
President Cerrato frees the Indian slaves of Guatemala and halves the tribute
“When he arrived he condemned the Castilians; he set free the slaves and prisoners of the Castilians, diminished by
    one-half the imposts, put an end to forced labor, and obliged the Castilians to pay all for their work, little or
    great.”

@A 1552-3-31 | disaster | Volcán de Fuego
Fire appears in the mountain Chigag, the Volcán de Fuego
“Eighty days after the death of the Ahtzib, there was an eruption of the mountain Chigag; it was on the day 9 Ah that
    the fire appeared in the mountain.”

@A 1552-12-23 | culture | ~Iximche
An iron bell sent by the emperor in Castile reaches the Kaqchikel
“During this year arrived the iron bell; it came from the emperor of Castile; it reached us on the day 3 Hunahpu,
    which was on a Friday.”
~ 23 December 1552, which the day name gives, was indeed a Friday.

@A 1553 | violence | Antigua Guatemala
Judge Ramírez breaks open the church door at Santiago and goes for the bishop
“Twenty days after the arrival of the iron bell, the licentiate Ramirez tried to kill the prince bishop at Pangan, the
    governor Cerrado being present. The door of the church was forced by Ramirez. This took place on a day 2 Can, on a
    Thursday.”
% in January 1553
~ The twentieth day was Thursday 12 January; 2 Can was Tuesday 17 January. The bishop was Francisco Marroquín.

@A 1553 | religion | Quetzaltenango
Franciscans and Dominicans come to blows over Quetzaltenango
“all our fathers of St. Francis and St. Dominic came to blows in their turn at Xelahub, the former having tried to
    wrest Xelahub from the Dominicans.”
% about June 1553, 160 days after the quarrel at Santiago

@A 1554-7-1 | disaster | ~Iximche
Locusts pass over the whole country of the Kaqchikel
“In the course of this year the locusts (grasshoppers) reappeared. It was on the day 12 Tziquin, the day after the
    Visitation, that the grasshoppers came. They passed over all parts of the country, and we saw them with you, my
    children.”
~ By our reckoning 12 Tziquin was the day before the Visitation (2 July), not after it.

@A 1555-1-2 | politics | Antigua Guatemala
A new president, Doctor Quesada, arrives in Guatemala from Mexico
“it was on a day 2 Hunahpu that that ruler arrived here, coming from Mexico. They were celebrating the feast of the
    circumcision.”
~ The feast is on 1 January.

@A 1555 | death | Antigua Guatemala
President Cerrato, who had freed the slaves, dies; “he did what was right”, says a Kaqchikel
“When the Doctor Quexata had almost arrived, the President Cerrado died. … But the ruler Cerrado condemned (the
    Castilians), for he did what was right.”
% in 1555
~ Usually put in May 1555, some months after Quesada's coming.

@A 1555-10-14 | death | ~Iximche
The Kaqchikel lord Don Francisco Ahpozotzil dies
“About the same time died the chief Don Francisco Ahpozotzil; it was on the day 1 Can, a Monday, the 14th day of the
    month October, that he died.”
~ This date, given in both calendars, ties the Kaqchikel count to ours.

@A 1555 | violence | ~Acalán
Friar Domingo de Vico is tortured and killed by the people of Acalán
“Forty days after the death of the chief Don Francisco, died our Father Fray Domingo de Vico in Acalan. Truly, with
    great tortures was he put to death by the tribe.”
% late in November 1555
~ Acalán lay in the forests north-west of Cobán.

@A 1555 | religion | Antigua Guatemala
Friar Francisco de la Parra, who gave the Maya tongues new letters, is exiled
“Twenty days after the death of our father in Acalan, Father Fray Francisco de la Para was exiled by the bishop and
    the ruler Ramirez. This took place on Easter day.”
% in December 1555
~ Twenty days after Vico's death it was near Christmas; Spanish has one word, Pascua, for both feasts. This chronicle
    is written with Parra's letters.

@A 1557-7-25 | politics | Antigua Guatemala
On St James's day, Santiago de Guatemala rejoices at the accession of King Philip II
“the day of Sanctiago at Pangan occurred on the day 1 Tziquin. On that day the Castilians at Pangan had great
    rejoicings, because on that day was inaugurated as supreme monarch over in Castile the Emperor Don Peliphe.”
~ The day name and the feast agree. Philip had ruled Spain since January 1556.

@A 1557-10-4 | economy | Antigua Guatemala
Kaqchikel nobles must pay tribute too, but the taxes in maize and fowls are cut
“He imposed a tribute on members of the nobility among the people. … The maize tax was reduced and that of roast
    fowls, and none of the chiefs could steal anything from the surplus. This order of Ramirez was promulgated on the
    day of St. Francis, a Monday, the day 7 Camey.”

@A 1557-11-1 | religion | ~Iximche
The book of Christian doctrine is published among the Kaqchikel, but many refuse it
“Twenty days after the promulgation of the order of Ramirez, the Book of the Doctrina was published, on the day of
    Saints, a Monday; but many would not accept the Doctrina, but refused it.”
% on All Saints' day (1 November 1557)

@A 1557 | politics | ~Iximche
The Kaqchikel have elected mayors for the first time
“The Alcaldes in the year 1557 were Don Juan Juarez and Don Francisco Pez. … These were the first Alcaldes, and with
    them began the elections.”
% in 1557
~ The last sentence is a note by a later writer.

@A 1559-1-13 | war | Antigua Guatemala
Ramírez marches from Guatemala against the Lacandons
“In the course of the year an incursion was made to destroy the Lacantuns. It was on the day 5 Ey that the ruler
    Ramirez sallied forth as general, and Don Martin went also as general, twenty days before the close of the third
    cycle.”
~ The close of the third score of years after the Revolt of 1493.

@A 1559-9-2 | politics | Antigua Guatemala
A new president, Núñez de Landecho, arrives in Guatemala
“When we were in the eleventh month of the year, a President Royal arrived, on the day 3 Qat.”
~ The chronicle does not name him; he was Juan Núñez de Landecho.

@A 1560-1-1 | epidemic | ~Iximche
Fever and nosebleeds strike the Kaqchikel, and the chronicler himself falls ill
“The people were seized with a chill and then a fever; blood issued from the nose; there was a cough, and the throat
    and nose were swollen, both in the lesser and the greater pestilence. … These maladies began, O my children, on
    the day of the Circumcision, a Monday, and as I was writing, we also were attacked with the disease.”
% on the feast of the Circumcision (1 January 1560)

@A 1560 | epidemic | ~Iximche
“My mother, my father, my brother and my sister died this year”: plague among the Kaqchikel
“Twenty days before the Feast of the Nativity my mother died; soon after, my late father was carried off … while they
    were burying my mother; my father took medicine but once before we buried him. The pest continued to rage for
    seven days after Easter; my mother, my father, my brother and my sister died this year.”
% under the year 1560
~ These are the words of the next writer, the first one's son as Brinton thinks; his introduction quotes them.
'''


if __name__ == '__main__':
    main()
