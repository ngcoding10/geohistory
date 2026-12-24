#!/usr/bin/env python3
"""Novgorod and its neighbours, 1015 to 1471: the Chronicle of Novgorod, from a public-domain book on the Internet
Archive.

Novgorod, the northern trading town that hired its princes and sent them away again, had a chronicle kept year by year
at the archbishop's court: fires, floods, famines and plagues, the town assembly and its riots, wars with Swedes,
Germans, Lithuanians and Karelians, the Mongols from afar, and Moscow drawing near.  Read here is the English
translation by Robert Michell and Nevill Forbes, "The Chronicle of Novgorod 1016-1471" (London, Royal Historical
Society, Camden Third Series 25, 1914).  Its last part, on 1471, was written in Moscow and speaks for Ivan III.

What is taken is chosen by hand (PICKS, at the end) and written as in tools/ethiopia.py, whose functions are used: a
head with the date, the type and the place, a label, and the passage, whose words must stand on the scanned pages;
where a passage runs over the foot of a page with its footnotes, "=" lines give the parts to look for.  "%" gives
words for the date, "~" our note.

Dates.  The years of the chronicle begin on 1 March, and the book turns them into ours by taking 5508 away, so what it
tells of January and February, or of the end of a winter, belongs mostly to our next year.  In some stretches the
chronicle runs a year ahead, once two.  "1294@1293" is an event of 1294 that stands under the book's A.D. 1293; the
year is ours, from weekdays, feasts and eclipses in the text and from the other sources known to us.  Of the days that
come with a weekday nearly all fit (--days lists them); where one does not, the note says so.  Of the twelve eclipses
of the sun taken in, reckoned for Novgorod, ten fall on the day of the text; that of 1187 is five days off, that of
1270 a year and three days.  Feasts are turned into days with the calendar of the Eastern Church.

Labels, places and notes are ours.  The translation has slips, and the notes name those we saw.  Its older names are
kept in the passages: Pleskov is Pskov, Yurev is Tartu (Dorpat), Tsargrad Constantinople, Nemtsy are Germans and in
the north also Swedes, a Vladyka is an archbishop, a Posadnik a mayor, a Veche the town assembly.

Output tools/curated/added/novgorod.json, ids tp1nv{year}x{n}, n counted within the year.

    python3 tools/novgorod.py [--out FILE] [--worst] [--days]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cakchiquels import julian_day  # noqa: E402
from ethiopia import log, picks, records, scan, write  # noqa: E402

IDS = 'tp1nv'
# item, page file, and the stretch searched: (first printed page, last, leaf - printed page)
SCANS = {'A': [('chronicleofnovgo00michrich', 'chronicleofnovgo00michrich_djvu.xml', [(1, 220, 51)])]}
HEADS = ('thechronicleofnovgorod',)
TOLD = {'A': 'Recorded in the Chronicle of Novgorod (translated by R. Michell and N. Forbes, 1914, {p})'}
CITED = {'A': 'The Chronicle of Novgorod, transl. R. Michell and N. Forbes (1914), {p}'}
SOURCE = ('the Chronicle of Novgorod, transl. R. Michell and N. Forbes (London, 1914), public domain, scanned by the '
          'Internet Archive, as tools/novgorod.py reads it')

# name: longitude, latitude, whether the spot is only near, modern country
PLACES = {
    'Belozersk': (37.783, 60.033, 0, 'RU'), 'Beryozovo': (65.042, 63.938, 1, 'RU'),
    'Bryansk': (34.367, 53.242, 0, 'RU'), 'Cēsis': (25.275, 57.313, 0, 'LV'),
    'Chernihiv': (31.295, 51.494, 0, 'UA'), 'Constantinople': (28.97, 41.01, 0, 'TR'),
    'Demyansk': (32.467, 57.65, 0, 'RU'), 'Gaujiena': (26.4, 57.517, 0, 'LV'),
    'Gorodishche': (31.299, 58.494, 0, 'RU'), 'Gulf of Finland': (28.5, 59.95, 1, 'RU'),
    'Häme': (24.46, 61.004, 0, 'FI'), 'Izborsk': (27.861, 57.709, 0, 'RU'), 'Kalka': (37.496, 47.251, 1, 'UA'),
    'Kamno': (28.211, 57.803, 0, 'RU'), 'Kholmogory': (41.65, 64.225, 0, 'RU'), 'Khutyn': (31.395, 58.587, 0, 'RU'),
    'Kingisepp': (28.6, 59.367, 0, 'RU'), 'Koporye': (29.032, 59.709, 0, 'RU'),
    'Korostyn': (30.989, 58.188, 0, 'RU'), 'Kulikovo Field': (38.671, 53.608, 0, 'RU'),
    'Kurkijoki': (29.881, 61.3, 0, 'RU'), 'Kurmysh': (46.089, 55.831, 0, 'RU'), 'Kyiv': (30.524, 50.45, 0, 'UA'),
    'Lake Ilmen': (31.283, 58.267, 0, 'RU'), 'Lake Peipus': (27.51, 58.23, 1, 'RU'),
    'Lake Seliger': (33.083, 57.189, 0, 'RU'), 'Landskrona': (30.407, 59.944, 0, 'RU'),
    'Liubech': (30.66, 51.704, 0, 'UA'), 'Lovat': (31.3, 57.6, 1, 'RU'), 'Moscow': (37.617, 55.751, 0, 'RU'),
    'Narva': (28.201, 59.379, 0, 'EE'), 'Nizhny Novgorod': (44.008, 56.327, 0, 'RU'),
    'Novgorod': (31.276, 58.521, 0, 'RU'), 'Novgorod market side': (31.287, 58.519, 0, 'RU'),
    'Nyonoksa': (39.192, 64.621, 0, 'RU'), 'Olonets': (32.967, 60.983, 0, 'RU'), 'Oreshek': (31.039, 59.954, 0, 'RU'),
    'Otepää': (26.498, 58.057, 0, 'EE'), 'Pechora': (57.117, 65.117, 1, 'RU'),
    'Pereslavl-Zalessky': (38.856, 56.738, 0, 'RU'), 'Polotsk': (28.8, 55.483, 0, 'BY'),
    'Porkhov': (29.55, 57.767, 0, 'RU'), 'Priozersk': (30.129, 61.039, 0, 'RU'), 'Pskov': (28.333, 57.817, 0, 'RU'),
    'Rakvere': (26.361, 59.351, 0, 'EE'), 'Roskilde': (12.08, 55.64, 0, 'DK'), 'Sarai': (47.452, 47.169, 1, 'RU'),
    'Shilenga': (42.849, 63.457, 1, 'RU'), 'Shimsk': (30.715, 58.21, 0, 'RU'), 'Smolensk': (32.045, 54.783, 0, 'RU'),
    'Soltsy': (30.317, 58.117, 0, 'RU'), 'St Sophia, Novgorod': (31.277, 58.522, 0, 'RU'),
    'Staraya Ladoga': (32.296, 59.999, 0, 'RU'), 'Staraya Russa': (31.35, 57.983, 0, 'RU'),
    'Staraya Ryazan': (40.424, 54.403, 0, 'RU'), 'Suzdal': (40.449, 56.421, 0, 'RU'),
    'Tallinn': (24.745, 59.437, 0, 'EE'), 'Tartu': (26.72, 58.38, 0, 'EE'), 'Torzhok': (34.967, 57.033, 0, 'RU'),
    'Turku': (22.267, 60.452, 0, 'FI'), 'Tver': (35.922, 56.858, 0, 'RU'), 'Ust-Izhora': (30.605, 59.804, 0, 'RU'),
    'Usvyaty': (30.756, 55.749, 0, 'RU'), 'Valdai': (33.295, 57.987, 0, 'RU'),
    'Vastseliina': (27.282, 57.732, 0, 'EE'), 'Velikiye Luki': (30.517, 56.35, 0, 'RU'),
    'Veliky Ustyug': (46.304, 60.759, 0, 'RU'), 'Visby': (18.3, 57.64, 0, 'SE'),
    'Vladimir': (40.406, 56.129, 0, 'RU'), 'Vorskla': (34.122, 48.904, 1, 'UA'),
    'Vyborg': (28.729, 60.716, 0, 'RU'), 'Yaroslavl': (39.893, 57.626, 0, 'RU'),
    'Yuryev-Polsky': (39.683, 56.5, 0, 'RU'), 'Šiauliai': (23.317, 55.928, 0, 'LT'),
}
MONTHS = ('January February March April May June July August September October November December').split()
WEEK = 'Monday Tuesday Wednesday Thursday Friday Saturday Sunday'.split()


def dated(code, words):
    """The date of a pick, YEAR[-MONTH-DAY][@the chronicle's year]: (year, month or None, day or None, words)."""
    code, _, book = code.partition('@')
    y, *rest = map(int, code.split('-'))
    under = f'under A.D. {book or y}'
    if rest:
        day = f'{rest[1]} {MONTHS[rest[0] - 1]} {y}'
        return y, rest[0], rest[1], words or (f'{under}, on {day} in our reckoning' if book else f'on {day}')
    return y, None, None, words or under


def weekdays(ps):
    """Every weekday that stands in a passage with a day, against the one we reckon."""
    for o in ps:
        a = o['date'].partition('@')[0].split('-')
        said = [w for w in WEEK if w in o['q']]
        if len(a) == 3 and said:
            log(o['date'], WEEK[julian_day(*map(int, a)) % 7], '| said:', *said)


def main():
    ps = picks(PICKS)
    if '--days' in sys.argv:
        weekdays(ps)
    write(records(ps, SCANS, PLACES, dated, TOLD, CITED, HEADS, scan), IDS, SOURCE, 'novgorod.json')


# @A date | type | place (~: only near); label; “passage”; % words for the date; = words of the scan; ~ note
PICKS = '''
@A 1015@1016 | violence | Novgorod
Men of Novgorod kill Prince Yaroslav's Varangians in the night, and he takes revenge
“the Varangians began to commit violence against the wives of the townsmen. The men of Novgorod said: ‘We cannot look
    upon this violence,’ and they gathered by night, and fell upon and killed the Varangians in Poromon's Court …
    Yaroslav was wroth with the townsfolk, and gathered a thousand soldiers in Slavno, and by craft falling on those
    who had killed the Varangians, he killed them”
~ The same night his sister sent word from Kyiv that their father was dead and his brothers slain, and he had to ask
    the townsmen for help. Vladimir died in July 1015.

@A 1016 | battle | Liubech
Yaroslav crosses the Dnieper by night, his men marked by kerchiefs, and beats Svyatopolk
“Yaroslav said to his Druzhina: ‘Put a mark on you, wind your heads in kerchiefs.’ And there was a terrible fight, and
    before dawn they conquered Svyatopolk, and Svyatopolk fled to the Pecheneg people.”
~ The Druzhina are a prince's own men. A friend in the other camp had let him know that it was well supplied with mead
    and that he should strike in the evening.

@A 1028 | other | ~Kyiv
A sign like a serpent is seen in the sky over Rus'
“There appeared a sign in the sky like a serpent.”
~ The chronicle names no place. Such signs were comets, great meteors or northern lights.

@A 1045 | disaster | St Sophia, Novgorod
The wooden church of St Sophia at Novgorod burns down, and one of stone is begun
“St. Sophia was burnt down, on a Saturday, after the early morning service, in the third hour, on March 15. The same
    year St. Sophia at Novgorod was founded by Knyaz Volodimir.”
~ 15 March was a Friday in 1045 and a Saturday in 1046. Another text of the chronicle has the fire on 4 March 1049, a
    Saturday, when the stone church was almost finished, and gives the old one thirteen tops. The stone church still
    stands.

@A 1066@1065 | other | ~Novgorod
A great star appears in the west, probably Halley's comet
“Vseslav began to make war; and in the west there appeared a great star.”
~ Halley's comet was seen in Europe in April and May 1066, so we put the star in that year.

@A 1066 | battle | Novgorod
Vseslav of Polotsk takes Novgorod and carries off the bells of St Sophia
“Vseslav came and took Novgorod, with the women and children; and he took down the bells from St. Sophia — Oh great
    was the distress at that time! — and he took down the church lustres.”

@A 1069-10-23 | battle | Novgorod
Prince Gleb and the men of Novgorod beat Vseslav and his Votes outside the town
“on October 23, the day of the Lord's brother, St. James, a Friday, at the sixth hour of the day, Vse . . . again came
    to Novgorod; and the men of Novgorod drew up their forces against them, near the Zverinets on the Kzeml; and God
    helped Knyaz Gleb with the men of Novgorod. Oh! great was the slaughter among the Vod people, and a countless
    number of them fell”
~ Vseslav of Polotsk himself was let go. The Vod, or Votes, are a Finnic people south of the Gulf of Finland.

@A 1092 | other | Polotsk
Unseen riders haunt the streets of Polotsk, and people who go out are struck dead
“A panic came over the people of Polotsk, so that it was impossible to walk in the streets, because it was as if there
    was a quantity of soldiers and as if one could see horses' hoofs; and if anyone went out of his house, he would be
    suddenly and unaccountably killed.”
~ The chronicle of Kyiv tells the same at more length. Some take it for the memory of an epidemic.

@A 1095-8-28 | disaster | ~Kyiv
Locusts come to Rus'
“The same year locusts came to Russia on August 28.”
~ “Russia” is here the country round Kyiv, whose own chronicle has them on the same day.

@A 1097 | disaster | Novgorod
Both sides of Novgorod burn within three days, the citadel too
“the other side was burnt and two days later the Detinets-gorod was burnt down; and they killed the Knyaz's servants.”
% in the spring, under A.D. 1097
~ The other side is the one with the market, across the river; the Detinets is the citadel.

@A 1115 | disaster | Novgorod
All the horses of Prince Mstislav and his men die at Novgorod
“In Novgorod all Mstislav's horses and those of his Druzhina died.”

@A 1115-4-28 | religion | Novgorod
The foreign merchant Voi founds a church of St Theodore at Novgorod
“on April 28, the foreign merchant, Voi, laid the foundation of a church to St. Theodore of Tyre.”

@A 1116 | founding | Staraya Ladoga
The mayor Paul founds a fortress of stone at Ladoga, and Novgorod's citadel is enlarged
“That same year, Mstislav laid the foundations of a larger planned Novgorod (larger than the first). That same year,
    Paul, Posadnik of Ladoga, laid the foundations of the town of Ladoga in stone.”

@A 1117-5-14 | disaster | St Sophia, Novgorod
Lightning strikes the choir of St Sophia at Novgorod during evening service
“one of the chanters, a clerk, was struck by the thunder, and the whole choir with the people fell prone, the people
    remaining alive; and in the evening there was a sign in the moon.”
~ An eclipse of the moon could be seen there a month later, in the night of 15 to 16 June, and none in May.

@A 1118 | politics | Kyiv
Vladimir Monomakh has all the boyars of Novgorod sworn at Kyiv and keeps some of them there
“Volodimir with Mstislav brought all the Boyars of Novgorod to Kiev and led them to the honourable Cross, and then
    dismissed them to their houses, retaining others by him, being wroth with those because they had plundered
    Danislav and Nozdrich, and with the Sotski Stavro”
~ The translation goes on that “he drowned all of them”; the word in the chronicle (zatochi) means that he banished
    them. Stavr, a captain of a hundred, is thought to be the Stavr Godinovich of the folk songs.

@A 1123 | war | ~Häme
Vsevolod of Novgorod beats the Yem in Lent, on a march so hard that bread costs a nogata
“Vsevolod and the men of Novgorod during the Great Fast went against the Yem people and defeated them; but the march
    was terrible; [a loaf of] bread cost one nogata.”
~ The Yem are the Tavastians of southern Finland (Häme). Twenty nogatas made a grivna of silver.

@A 1124-8-11 | other | Novgorod
The sun goes out over Novgorod, and stars are seen by day
“On the 11th day of August before evening service the sun began to decrease and it totally perished; oh, there was
    great terror and darkness! there were stars and the moon; then it began to re-appear and came out quickly in full;
    then all the city rejoiced.”
~ By our reckoning the eclipse was total at Novgorod in the early afternoon.

@A 1125 | disaster | Novgorod
Thunder and hail wreck houses at Novgorod and drown herds in the Volkhov
“there was a great storm with thunder and hail; it rent houses and it rent tiles off shrines; it drowned droves of
    cattle in the Volkhov, and others they hardly saved alive.”

@A 1127 | disaster | Novgorod
Snow lies at Novgorod to the end of April, and autumn frost kills the corn
“The same year the water was high in the Volkhov and snow lay until James's day. And in the autumn the frost killed
    all the corn and the winter crop; and there was famine throughout the winter”
~ James's day is 30 April.

@A 1128 | disaster | Novgorod
Famine at Novgorod: people eat lime leaves and bark and give their children to merchants
“This year it was cruel; one osminka of rye cost a grivna; the people ate lime tree leaves, birch bark, pounded wood
    pulp mixed with husks and straw; some ate buttercups, moss, horse flesh; and thus many dropping down from hunger,
    their corpses were in the streets, in the market place, and on the roads, and everywhere. … fathers and mothers
    would put their children into boats in gift to merchants, or else put them to death; and others dispersed over
    foreign lands.”

@A 1130 | disaster | ~Visby
Seven boats of Novgorod men coming home from Gotland sink with their goods
“This year coming from beyond sea from the Goths, seven boats sank; they themselves all sank and their goods; but some
    escaped, though naked, and came from Donia in health.”
~ The Goths are the people of Gotland, and Donia is Denmark. It is one of the oldest notices of Novgorod's trade over
    the Baltic.

@A 1132-1-23@1131 | battle | ~Tartu
Many good men of Novgorod are killed by the Estonians at Klin
“Vsevolod went against the Chud people, and there happened a great calamity; they did to death many good men of
    Novgorod at Klin on Saturday, January 23.”
~ The Chud are the Estonians. Where Klin lay is not known.

@A 1132 | revolt | Novgorod
Novgorod rises and drives out Prince Vsevolod, then thinks again and fetches him back
“there was a great rising amongst the people. And the men of Pleskov and of Ladoga came to Novgorod, and drove out
    Knyaz Vsevolod from the town; and then again, having taken counsel they brought him back from the Mouths”
~ He had sworn to die at Novgorod and had then taken the throne of Pereyaslav. Pleskov is Pskov.

@A 1134-2-9@1133 | battle | Tartu
Prince Vsevolod of Novgorod takes Dorpat (Tartu) from the Estonians
“Vsevolod with the men of Novgorod went against the Chud people and took the town of Gyurgev on the anniversary of St.
    Nikifor, the 9th day of February.”

@A 1134-8-4 | disaster | Novgorod market side
The market side of Novgorod burns, with ten churches
“the business side caught fire, from the Carpenters' brook to the end of Kholm, as it had caught fire before; and ten
    honourable churches were destroyed by fire, on August 4.”

@A 1134 | violence | ~Roskilde
Men of Novgorod are cut down in Denmark
“The same year they cut to pieces some men of Novgorod beyond the Sea in Donia”
~ Denmark was then at war with itself. The place is not named.

@A 1136-5-28 | revolt | St Sophia, Novgorod
Novgorod locks up its prince with wife and children and draws up a list of his faults
“they confined him in the Court of the Bishop, together with wife and children and mother-in-law, on May 28, and
    guards with arms guarded him day and night, thirty men daily … And they made these his faults: I. He has no care
    for the serfs; II. Why didst thou wish to take thy seat in Pereyaslavl? III. Thou didst ride away from the troop
    in front of all”
~ Prince Vsevolod was let go on 15 July. From then on the town hired and dismissed its princes.

@A 1136 | politics | Novgorod
Bishop Nifont will not marry Novgorod's new prince, and someone shoots at him
“Svyatoslav Olgovits married in Novgorod and was wedded by his own priests in the Church of St. Nicholas; and Nifont
    did not … let priests or monks [go to the wedding] saying: ‘It behoves him not to take her [to wife].’ The same
    year the favourites of Vsevolod shot at the Knyaz; but he remained alive.”

@A 1137 | politics | Pskov
Pskov keeps its prince and fells trees across the roads against Novgorod's army
“the men of Pleskov did not submit to them, nor did they drive out the Knyaz from them, but they had guarded
    themselves and barricaded all the ways by felling trees, and Knyaz and people having taken counsel on the way,
    they turned back at Dubrovna, and also having said: ‘Let us not spill blood with our brothers; rather let God
    settle by his providence.’”
~ Pskov had taken in Vsevolod, whom Novgorod had driven out. He died there that winter.

@A 1138-4-23 | other | Novgorod
False alarm: the whole town of Novgorod marches out against nobody
“on the 23rd of that month the people took alarm: for they had falsely said that Svyatoslav was outside the town with
    the men of Pleskov; and the whole town went out to Silnishche and it was nothing at all”
~ They had driven Prince Svyatoslav out six days before.

@A 1140-3-20 | other | Novgorod
The sun shrinks to a crescent over Novgorod
“On March 20 there was a sign in the sun; only so much of it remained as there is in a moon of four days; but it
    filled out again before setting.”
~ The same eclipse was total in England.

@A 1141-4-1 | other | Novgorod
Six rings stand about the sun over Novgorod nearly all day
“On April 1 there was a very marvellous sign in the sky; six circles, three close about the sun, and three other large
    ones outside the sun, and stood nearly all day.”
~ Rings of this kind are light broken in ice crystals high in the air.

@A 1141 | violence | Novgorod
Novgorod throws its runaway mayor Yakun from the bridge, and he wades ashore
“they nearly did him to death, having stripped him naked, as his mother bore him, and they threw him down from the
    bridge; but God saved him, he waded to the bank, and they beat him no more, but took from him 1,000 grivnas, and
    from his brother 100 grivnas”
~ He had fled by night with Prince Svyatoslav. The brothers were sent to the Estonians with their hands chained to
    their necks.

@A 1142 | battle | ~Staraya Ladoga
Four hundred men of Ladoga wipe out a raid of the Yem
“The same year came the Yem people, and made war on the Novgorod province; 400 of the men of Ladoga defeated them, and
    did not let one escape.”
~ The Yem are the Tavastians of southern Finland.

@A 1142 | battle | Gulf of Finland
A Swedish prince and a bishop with sixty boats fall on three merchant ships
“a Knyaz of the Svei with a Bishop in sixty boats attacked merchants who were coming from over sea in three boats; and
    they fought, they accomplished nothing, and they separated three of their boats, and they killed one hundred and
    fifty of them.”
~ The Svei are the Swedes. The place is not named.

@A 1143 | disaster | Novgorod
Ice from Lake Ilmen breaks the great bridge of Novgorod
“the lake froze in the night, and the wind broke up [the ice] and carried it into the Volkhov, and it broke the
    bridge, it carried away four piles, never heard of more.”
% in the wet autumn of 1143

@A 1144 | culture | Novgorod
The writer of the Novgorod chronicle notes that Bishop Nifont made him a priest
“The same year the holy Vladyka Nifont appointed me priest.”
~ He is thought to be Herman Voyata, priest of St James's church, who died in 1188 after 45 years there.

@A 1145 | disaster | Novgorod
Two weeks of heat “like burning sparks”, then rain till winter, spoil the harvest at Novgorod
“There were two whole weeks of great heat, like burning sparks, before harvest; then came rain, so that we saw not a
    clear day till winter; and a great quantity of corn and hay they were unable to harvest; and that autumn the water
    was higher than three years before”

@A 1148-6-27 | disaster | Novgorod
Lightning sets fire to a convent church at Novgorod
“There was rain with hail on June 27, a Sunday; and thunder set fire to the Church of the Holy Mother of God in the
    monastery of Zverinets.”

@A 1149@1148 | war | ~Yaroslavl
Novgorod and Kyiv lay waste the Volga as far as Yaroslavl and take 7,000 captives
“they made much war on Gyurgi's people, and took six small towns on the Volga, they laid waste as far as Yaroslavl,
    and took 7,000 heads (captives), and turned back for the bad roads.”
% under A.D. 1148, in the winter that followed
~ Gyurgi is Yuri Dolgoruky, prince of Rostov and Suzdal.

@A 1150@1149 | battle | ~Koporye
Five hundred men of Novgorod and the Votes destroy an army of the Yem
“the Yem people came with armed force against the Vod people, several thousand; and the men of Novgorod having heard,
    about 500 of them went with the Vod people against them, and did not let a man escape. The same night there was a
    sign in the moon: the whole of it perished, during early morning service it filled out again, in February.”
% under A.D. 1149, at the end of the winter
~ The eclipse was perhaps that of 15 March 1150, which was total there before dawn; there was none in February.

@A 1152-4-23 | disaster | Novgorod market side
Fire destroys the market of Novgorod, with eight churches “and a ninth, the Varangian one”
“the Church of St. Michael in the middle of the market place took fire, and there was much damage; the whole market
    place was burnt, and the houses up to the stream, and hitherwards to Slavno, and eight churches were burnt down,
    and a ninth, the Varangian one.”
~ The Varangian church belonged to the merchants from Gotland.

@A 1156 | politics | St Sophia, Novgorod
The people of Novgorod choose a bishop for themselves, the abbot Arkadi
“The same year the whole town of people gathered together, and decided to appoint as Bishop for themselves, Arkadi, a
    man chosen of God; and the whole people went and took him out of the monastery of the Holy Mother of God”
~ Until then the bishops had been sent from Kyiv. From now on the town chose them, later by drawing lots.

@A 1157 | revolt | Novgorod
Novgorod splits over its prince, and armed men hold the bridge and the gates
“they rose against Knyaz Mstislav Gyurgevits, and began to drive him out of Novgorod; but the Mercantile Half stood up
    in arms for him; and brother quarrelled with brother, they seized the bridge over the Volkhov, and guards took
    their stand at the town gates, and [so did] the others on the other side; and they were within a little of
    shedding blood between them.”
~ He fled by night when two rival princes came in.

@A 1157-11-7 | disaster | Novgorod
Hail larger than apples falls on Novgorod in a night of thunder
“The same autumn it was very terrible: thunder and lightning, and hail in size larger than apples, at 5 of the night,
    on November 7.”

@A 1158 | epidemic | Novgorod
People, horses and cattle die at Novgorod, and the stench fills the town
“there was great mortality in the people, for our sins, and a quantity of horses died, so that it was not possible to
    walk to the market place through the town, nor along the dike, nor out to the fields, for the stench; horned
    cattle also died.”

@A 1161 | disaster | Novgorod
Drought, frost and a winter of rain bring want to Novgorod
“the sky stood clear all summer and all the corn was scorched, and in the autumn frost killed all the spring corn. But
    furthermore for our sins the evil did not stop there, but again in the winter the whole winter stood with heat and
    rain, and there was thunder … Oh, there was great distress in the people and want!”

@A 1167 | culture | Novgorod
Sadko, the rich merchant of the folk songs, founds a stone church at Novgorod
“The same spring Sedko Sitinits founded the stone Church of the Holy Martyrs Boris and Gleb”
~ In the songs Sadko plays the gusli at the bottom of the sea. Whether he is this man is not certain.

@A 1167 | war | Velikiye Luki
A prince whom Novgorod has turned out burns Torzhok, and his brothers burn Luki
“he burned Novi-torg, and the men of Novi-torg retired to Novgorod; and he did much damage to their houses, and laid
    waste their villages. And his brother Roman and Mstislav burned Luki; and the people of Luki took precautions and
    retired, some into the town, and others to Pleskov.”
~ Svyatoslav had told Novgorod that he no longer wished to be its prince. The town killed its mayor Zakhari, who was
    thought to be on his side.

@A 1169 | battle | ~Belozersk
Four hundred tribute-gatherers of Novgorod beat 7,000 men of Suzdal beyond the portage
“they fought with them, there were 400 men of Novgorod, and 7,000 of Suzhdal; and God helped the men of Novgorod, and
    1,300 of them fell, and of the men of Novgorod 15 men”
~ “Beyond the Volok”, the portage, is the far north-east, about the Onega and the Northern Dvina. The numbers are
    Novgorod's own.

@A 1170-2-25@1169 | battle | Novgorod
Novgorod breaks the army of Suzdal and sells its captives at two nogatas a head
“the men of Novgorod defeated them, by the power of the Cross and of the Holy Mother of God and by the prayers of the
    faithful Vladyka Ilya, on the 25th of the month of February, the day of the holy Bishop Tarasi, some they cut
    down, and others they took, and the rest of them escaped with difficulty, and they bought men of Suzhdal at 2
    nogatas.”
~ A year later a loaf of bread cost as much. Legend and icons made the victory a miracle of the Virgin.

@A 1177 | religion | Smolensk
Two blinded princes are said to see again in a church near Smolensk
“And the two blind [men], being led with rotting eyes, when they reached Smolensk they came to Smyadino into the
    Church of the Holy Martyrs Boris and Gleb; and there forthwith the Grace of God and of our Holy Sovereign Lady the
    Mother of God and of the newly manifested holy Martyrs Boris and Gleb descended on them and there they saw
    clearly.”
~ Mstislav and Yaropolk had been blinded at Vladimir under their uncle Vsevolod. Some think that the blinding had only
    been a show.

@A 1179 | war | ~Gaujiena
Prince Mstislav of Novgorod burns the Estonian land of Ochela, and its people flee to the sea
“in the winter Mstislav went with the men of Novgorod against the Chud people to Ochela, and set fire to their whole
    land; they themselves fled to the sea, but even there plenty of them fell.”
~ Ochela is taken for Adzele, the country round Gaujiena in the north-east of Latvia.

@A 1181@1180 | war | ~Tver
The princes of Kyiv and Novgorod burn every town on the upper Volga
“they met on the Volga at the mouth of the Tver, and laid waste all the Volga, and set fire to all the towns”
% under A.D. 1180, in the winter
~ They were at war with Vsevolod of Vladimir and turned back about 40 versts short of Pereslavl.

@A 1181-6-3 | disaster | Novgorod market side
Lightning burns the Varangian church in the market of Novgorod
“On the 3rd of the month of June the Varangian church in the market-place was set fire to by thunder at 10 of the day,
    after evening service”
~ It was the church of the merchants from Gotland, St Olaf's.

@A 1181 | battle | Torzhok
Torzhok holds out for five weeks, eats horseflesh, gives in and is burnt
“they besieged the town, and sat [there] five weeks, and they became exhausted in the town: because there was no food
    for them, others of them ate even horse-flesh; and they shot at Knyaz Yaropolk in the town, and there was great
    distress among them; and the men of Novi-torg surrendered, and he led away Yaropolk with him, having fettered
    [him], and all the men of Novi-torg with wives and children, and set fire to the town”
~ The besieger was Vsevolod of Vladimir.

@A 1185-5-1 | other | Novgorod
The sun goes dark over Novgorod at evening bell, and the stars come out
“On the 1st day of May, at the 10th hour of the day, at evening bell, the sun grew dark, for an hour or more, and
    there were the stars; then it shone out again, and we were glad.”
~ It is the eclipse that Prince Igor sees on his way to the steppe in the Lay of Igor's Campaign.

@A 1186 | politics | Novgorod
A man who calls himself the Greek emperor Alexios, son of Manuel, comes to Novgorod
“The same year the Greek Tsar Aleksa Manuilovits came to Novgorod.”
~ The boy emperor Alexios II, son of Manuel, had been murdered at Constantinople in 1183. The guest was an impostor,
    or a kinsman of the same name.

@A 1187 | disaster | Novgorod
Lightning strikes a procession at Novgorod, and two men die
“there was very terrible thunder and lightning; [the people] having come with crosses from St. Sophia to St. Michael's
    and singing nine hymns, the thunder and lightning struck and all the people fell, and the church caught fire, but
    by the mercy of God and by the prayers of St. Michael, there was no harm in the church; but two men were dead.”

@A 1187 | revolt | Pechora
Novgorod's tribute-gatherers are killed in the far north, about a hundred men
“the tax-gatherers in the Pechera and Yugra country were done to death in Pechera, and others beyond the Volok and
    about a hundred men of the notables fell.”
~ Yugra lay on both sides of the northern Urals. Its people, forebears of the Khanty and Mansi, paid in furs.

@A 1187-9-4 | other | Novgorod
The midday sun turns into a thin moon over Novgorod
“there was a sign in the sun at mid-day; it was like the moon, and grew dim, but after a little time it filled and
    shone out again, on September 9.”
% under A.D. 1187
~ The eclipse was on 4 September, five days before the date in the text.

@A 1188-10-13 | death | Pskov
Herman Voyata, a priest who probably wrote part of the Novgorod chronicle, dies at Pskov
“Herman, called Voyata, servant of God, priest of St. Yakov's, died, having served 45 years in St. Yakov's in
    meekness, humility and fear of God. … and having reached Pleskov he fell ill and the Vladyka shore him into the
    schema and he died on the 13th of October”
= Herman, called Voyata, servant of God, priest of St. Yakov's, died, having served 45 years
= in meekness, humility and fear of God
= having reached Pleskov he fell ill and the Vladyka shore him into the schema and he died on the 13th of October

@A 1188 | economy | Novgorod
Novgorod lets no one sail and sends off the Varangians without peace, after its men are robbed
“the men of Novgorod were plundered by the Varangians in Gothland and by the Nemtsy, in Khoruzhk and in Novi-torg, and
    in the spring they let no man of their own go beyond sea from Novgorod, and gave no envoy to the Varangians, but
    they sent them away without peace.”
~ The Nemtsy are the Germans. Some take the last two names for towns in Sweden.

@A 1190 | battle | ~Pskov
Pskov catches seven boats of Estonians on the lake and lets no one escape
“the men of Pleskov did to death [some] Chud people of the coast; for they had come in seven boats and went over by
    the portage into the lake round [avoiding] the rapids, and the men of Pleskov struck upon them and did not let a
    man escape, and the boats they brought into the town of Pleskov.”

@A 1191 | war | ~Häme
Novgorod and the Karelians sail against the Yem and burn their land
“The men of Novgorod went in sailing vessels with the Korel people against the Yem people, and made war on their land
    and burned it, and cut to pieces the cattle.”

@A 1192@1191 | battle | Tartu
Prince Yaroslav of Novgorod takes Dorpat (Tartu) in the winter
“Knyaz Yaroslav with the men of Novgorod, of Pleskov and of his own province went against the Chud people, took the
    town of Gyurgev, burned their country, and brought countless plunder; and themselves all came back well to
    Novgorod.”
% under A.D. 1191, in the winter
~ The next summer his men burned Otepää too.

@A 1193-12-6 | battle | ~Beryozovo
The people of Yugra lure Novgorod's army with talk of silver and sables and destroy it
“the Yugra people used to send out to them saying with deceit thus, that: ‘We are gathering silver and sables, and
    other precious goods; do not ruin your serfs and your tribute,’ while deceiving them and gathering troops … And
    when they were exhausted by hunger, for they had stood six weeks listening to their deceit, on the Festival of St.
    Nicholas, having issued from the town they cut them all up. And there was woe and misery to those who remained
    alive; for there were 80 men left.”
% under A.D. 1193, on St Nicholas's day (6 December)
~ The leaders had been asked into the town and killed two days earlier. Yugra lay about the northern Urals and the
    lower Ob.

@A 1194 | disaster | Novgorod
Fires start unseen every day at Novgorod, and people live out in the fields
“every day it would start unseen at six and more places, and people dared not feed in their houses, but lived a-field;
    and then the Gorodishche took fire. The same year Ladoga took fire before Novgorod, and then, too, Russa took
    fire; and in the Lyudin end ten courts took fire; and thus wonders continued from All Saints up to Our Lady's
    Day.”
~ That is from the Sunday after Pentecost to the middle of August.

@A 1196 | culture | Novgorod
The Greek Petrovits paints a church over a gate of Novgorod
“The same year Vladyka Marturi painted the church of the Holy Mother of God at the gate; the painter was a Greek,
    Petrovits.”

@A 1196 | politics | Novgorod
The princes of Rus' leave Novgorod free to take what prince it likes
“they took peace between each other, and all the Knyazes set Novgorod at liberty: where it pleased them, there they
    might take to themselves a Knyaz.”

@A 1199-8-24 | death | Lake Seliger
Archbishop Martyrius of Novgorod dies on Lake Seliger, on the way to Vladimir
“when they were on Lake Seregeri the servant of God, Vladyka Marturi of Novgorod, died, on August 24, the day of the
    holy Apostle Barfolomei; and they brought him and laid him in the porch of St. Sophia.”

@A 1200 | battle | Lovat
Novgorod beats Lithuanian raiders by the Lovat and lists its own fifteen dead
“killed 80 men of the Lithuanians, and of the men of Novgorod 15 [were killed]: Raguila Prokopinits, with his brother
    Olksa, Gyurgi Sbyshkinits, Ratimir Nezhatinits, Strashko the silversmith's weight tester, Vnezd Yahinits, young
    Luka Miroshkin, Mikita Lazorevits, Zhiroshka Ogasovits, Osip the usher, Roman Pokt, and four other men”

@A 1201 | treaty | Novgorod
The Varangians come overland to Novgorod to ask for peace, and get it
“in the autumn the Varangians came by land for peace; and they gave them peace at all their will.”

@A 1203 | disaster | Novgorod
All the horses die in Novgorod and its villages
“The same year for our sins all the horses died in Novgorod and in the villages so that it was not possible to go
    anywhere for the stench.”

@A 1203-1-1 | battle | Kyiv
Prince Rurik and the Cumans sack Kyiv; foreign merchants locked in churches buy their lives
“whomever their hands reached, whether monk or nun, priest or priest's wife, these they led off to the heathen; and
    all foreign merchants and foreigners of every country shut themselves up in the churches, and they granted them
    their lives; but their merchandise they divided with them by halves; but everything in the monasteries and in all
    the churches, all valuables and ornaments and ikons the pagans tore off and carried away into their own land; and
    they set fire to the town.”
~ The heathen are the Polovets people, or Cumans.

@A 1204 | war | Constantinople
The Franks' sack of Constantinople as Novgorod heard it: forty barrels of gold under an altar
“they stripped the service copy of the Gospels and the Honourable Crosses, and priceless ikons, and under the altar
    cloth they found hidden forty barrels of pure gold; and in the chambers, walls, and repositories of vessels no
    knowing how much gold and silver, beyond number, and priceless vessels. All this I have mentioned [was] in St.
    Sophia alone … And so perished the empire of the God-protected Kostyantingrad and the Greek land in the quarrel of
    Tsars; and the Franks rule it.”
% under A.D. 1204, after the capture of the city in April
~ The long tale in the chronicle seems to come from someone who was there.

@A 1207-3-17@1208 | violence | Novgorod
The mayor's brother has Oleksa Sbyslavich killed, and an icon at Novgorod is seen to weep
“Boris Miroshkinits ordered Oleks Sbyslavits to be killed in Yaroslav's court; and they killed him guiltless, on
    Saturday, March 17, St. Alexis' Day. And the next morning the Holy Mother of God wept in the Church of St. Yakov
    in the Nerev end.”
~ 17 March was a Saturday in 1207, not in 1208: the chronicle is a year ahead here.

@A 1207@1209 | revolt | Novgorod
Novgorod plunders the houses of its mayor Dmitri and his kin, and “many grew rich from this”
“they went to plunder their courts, and set fire to Miroshkin's court and Dmitri's, appropriating their effects, sold
    all their villages and servants, sought out their treasures, and took of them without number, and the rest they
    divided so that each got some, at three grivnas throughout the whole town, and took everything. God alone knows
    how much any took secretly, and many grew rich from this”
~ They were charged with raising unlawful taxes. The chronicle stands two years ahead here: the war against Ryazan,
    from which the men had just come home, was in the autumn of 1207.

@A 1210 | politics | Torzhok
“I bow down to St. Sophia”: Mstislav the Bold seizes Torzhok and offers himself to Novgorod
“he sent to Novgorod: ‘I bow down to St. Sophia and to the tomb of my father and to all the men of Novgorod; I have
    come to you having heard of the violence [done you] by the Knyaz; and I am sorry for my patrimony.’ Having heard
    this the men of Novgorod sent for him with great honour: ‘Come, Knyaz, to the throne.’”
% under A.D. 1210, in the winter

@A 1211 | disaster | Novgorod
Fire destroys 4,300 houses and fifteen churches at Novgorod
“in the absence of the Knyaz and of the men of Novgorod there was a great fire in Novgorod; it broke out in Radyatin
    Street, and 4,300 houses were burnt down, and fifteen churches.”

@A 1211 | religion | Khutyn
A pilgrim brings Novgorod the measure of the Lord's tomb from Constantinople and turns monk
“Dobrynya Yadreikovits had come from Tsargrad and brought with him the [measure of the] Lord's tomb, and had himself
    shorn at Khutin at the Holy Saviour's [monastery]; and by the will of God Knyaz Mstislav and all the people of
    Novgorod came to love him, and they sent him to Russia to get himself appointed”
= Dobrynya Yadreikovits had come from Tsargrad and brought with him
= by the will of God Knyaz Mstislav and all the people of Novgorod came to love him, and they sent him to Russia to
    get himself appointed
~ As Anthony he became archbishop of Novgorod. He wrote a pilgrim's book on the churches and relics of Constantinople
    as he had seen them in 1200, before the sack.

@A 1213 | war | Pskov
Lithuanians burn Pskov while its people are out on the lake
“In Peter's Fast, the godless Lithuanians came out against Pleskov, and set fire to it; for the people of Pleskov at
    that time had driven out Knyaz Volodimir from amongst them, and were on the lake; they did much harm and went
    away.”
~ St Peter's fast is in June.

@A 1214 | other | Novgorod
Thunder in winter and “a flying snake” over Novgorod
“On February 1, on Quinquagesima Sunday, there was thunder after morning service, and all heard it; and then at the
    same time they saw a flying snake.”
~ Probably a great meteor. The day does not fit the year: 1 February 1214 was a Saturday, and the Sunday was the 9th.

@A 1214 | politics | Smolensk
Novgorod's army quarrels with Smolensk on the march and votes whether to follow its prince
“there arose a dispute between the men of Novgorod and the men of Smolensk, and the men of Novgorod killed a man of
    Smolensk and would not go after their Knyaz. … And Posadnik Tverdislav said: ‘Brothers! as our fathers and
    grandfathers laboured for the Russian Land, we, too, will go after our Knyaz.’”
% under A.D. 1214, in June
~ They were marching on Kyiv with Mstislav the Bold, and overtook him.

@A 1215 | disaster | Novgorod
A prince holds the corn at Torzhok, and Novgorod starves
“The Knyaz seized all the corn in Torzhok, and would not let one cart-load into the city … people ate pine bark and
    lime tree leaves and moss. O brothers, then was the trouble; they gave their children into slavery. They dug a
    public grave and filled it full. O, there was trouble! corpses in the market-place, corpses in the street, corpses
    in the fields; the dogs could not eat up the men! The Vod people all died; the rest were scattered.”
~ Prince Yaroslav, father of Alexander Nevsky, had quarrelled with the town. Frost had killed the corn everywhere but
    round Torzhok.

@A 1216@1215 | politics | Torzhok
Prince Yaroslav puts more than 2,000 men of Novgorod in chains
“having seized all the men and merchants and put them in chains sent them to his various towns, and distributed their
    merchandise and horses; and there were of all the men of Novgorod over 2,000. … And Knyaz Mstislav made a Veche in
    Yaroslav's Court: ‘Let us go,’ he said, ‘and recover our men, your brothers, and our districts. Novi-torg shall
    not be Novgorod, nor shall Novgorod be Torzhok. But where St. Sophia is there is Novgorod. God is in the many; but
    God and justice are also in the few.’”
% under A.D. 1215, in February 1216
~ The Veche is the assembly of the town.

@A 1216-4-21 | battle | ~Yuryev-Polsky
Novgorod's men throw off their boots and run barefoot into the battle of Lipitsa
“the men of Novgorod said: ‘Knyaz, we do not want to die on horse-back, but as our fathers fought at the [river]
    Kalaksha on foot.’ And Knyaz Mstislav was glad at this; and the men of Novgorod having dismounted from their
    horses, and thrown off their breeches ran forward barefoot, having thrown off their boots. … O great was the
    victory, countless the number, my brethren; numberless the number of killed so that the mind of man cannot imagine
    it.”
~ They beat the princes Yaroslav and Yuri. Yaroslav fled home and had his captives from Novgorod thrown into a pit.

@A 1217 | battle | Otepää
Novgorod's men run from their council to the baggage and drive the Germans into Otepää
“they [the Chud people] unexpectedly attacked the baggage, and the men of Novgorod ran from their Veche to the
    baggage, and having taken up their arms, beat them off the baggage. And the Nemtsy fled to the town, and the men
    of Novgorod killed two Voyevodas and took a third with their hands; and they took 700 horses, and returned all
    well.”
~ The Nemtsy are the Germans, who had come to help the Estonians, and the Voyevodas are commanders.

@A 1217-5-31 | disaster | Novgorod market side
People who fled into the stone churches of Novgorod burn there with their goods
“on May 31, a bakery caught fire in the middle of the morning, at Ivan Yarishevits's; by midday the whole side was
    burnt as far as the fishery, not a house was left; and all who had fled into the stone churches with their goods
    were all burnt there themselves together with their goods. And in the Varangian church all the countless Varangian
    merchandise was burnt; fifteen churches were burnt”

@A 1217-7-20@1218 | violence | ~Staraya Ryazan
Gleb of Ryazan asks six princes, his kin, to a feast and has them killed in the tent
“all six Knyazes, each with his Boyars and courtiers came into their tent. … When they began to drink and make merry,
    then immediately the cursed Gleb and his brother having drawn their swords, began to slaughter first the Knyazes,
    then the Boyars and a quantity of the courtiers … These righteous Knyazes of Ryazan met their end on July 20, the
    day of the holy prophet, Ilya”
~ The other chronicles have the murder in 1217.

@A 1218 | violence | Novgorod
The two sides of Novgorod fight at the gates and in boats, and ten men die
“they raised the bridge and the men of the other side crossed in boats and came up in force. … When there should have
    been war against the pagans, then they began to fight each other. And they killed a Prussian man, and another man
    of the people of the [Lyudin] end, and of those of the other side [they killed] Ivan Dushiltsevits, Matei's
    brother, and Kosnyatin Prokopinits, of the Nerev quarter, and six others, and many of both sides were wounded.”
% on 27 January, under A.D. 1218
~ The year may be 1219 in our reckoning. A Prussian man is one from the Prussian Street.

@A 1218 | politics | Novgorod
“This is our Posadnik”: Novgorod does not let its prince dismiss a mayor without fault
“the men of Novgorod said: ‘Is the fault his?’ And he answered: ‘No.’ … And the men of Novgorod answered: ‘Knyaz! as
    he is without blame, and thou didst kiss the Cross to us not to deprive a man without blame, therefore, we bow
    down to thee, but this is our Posadnik, and we will not give in to this.’ And there was peace.”
~ The mayor was Tverdislav. It happened in the week after the fight between the two sides of the town.

@A 1219 | religion | Novgorod
Novgorod has two archbishops at once and sends both to the Metropolitan to choose
“Knyaz and men of Novgorod said to Mitrofan and to Anton: ‘Go to the Metropolitan; that whom he send us, that one be
    our Vladyka.’”
~ Mitrofan came back as archbishop in March 1220.

@A 1220 | politics | Novgorod
The sick mayor Tverdislav is driven out on a sledge, and his party stands round him in arms
“And Tverdislav was sick and they drove him out on a sledge to [the church of] Boris and Gleb and the Prussians and
    people of the Lyudin end, and from the outskirts, gathered round him and took stand round him in battle order
    forming themselves in five troops.”
~ Prince Vsevolod had come with all his men to kill him, and gave way when he saw them.

@A 1221@1222 | war | Cēsis
Novgorod and the Lithuanians attack Wenden (Cēsis) and do not take it
“The men of Novgorod went with Svyatoslav to Kes, and the Lithuanians also came to their help; and they made much war,
    but did not take the town.”
~ Henry of Livonia, who tells the same from the other side, has it in 1221.

@A 1223 | battle | Tallinn
Prince Yaroslav lays Estonia waste, takes much gold and fails before Reval (Tallinn)
“Knyaz Yaroslav came from his brother and went with all the province to Kolyvan, and conquered the whole Chud land,
    and brought back countless plunder, but did not take the town; they took much gold, and returned all well.”

@A 1223-5-31@1224 | battle | Kalka
Unknown tribes destroy the princes of Rus' and dine on top of the captives
“for our sins, unknown tribes came, whom no one exactly knows, who they are, nor whence they came out, nor what their
    language is, nor of what race they are, nor what their faith is; but they call them Tartars … And having taken the
    Knyazes they suffocated them having put them under boards, and themselves took seat on the top to have dinner.”
% under A.D. 1224, on the battle on the Kalka of 31 May 1223
~ They were the Mongols under Jebe and Subutai. One man in ten came home, says the chronicle.

@A 1224 | politics | Torzhok
“I have watered my horses in the Tvertsa”: Yuri of Vladimir threatens Novgorod from Torzhok
“‘if you do not give them up, I have watered my horses in the Tvertsa and I will water them in the Volkhov too.’ … ‘We
    greet thee, Knyaz, but we do not give up our own brothers, and do not thou shed blood; otherwise, thine is the
    sword, but ours are the heads.’”
~ He wanted seven of their chief men. The town threw up a wall, and in the end he took money.

@A 1226@1225 | battle | Usvyaty
Yaroslav overtakes 7,000 Lithuanian raiders by a lake and wins back their plunder
“there were 7,000 of them, and they killed many merchants and they occupied the whole district of Toropets … And Knyaz
    Yaroslav overtook them on [lake] Vosvyat and turned on them; and thus with the help of God and St. Sophia they
    recovered all the plunder and killed 2,000 of them themselves, and the rest of them fled asunder.”
% under A.D. 1225, in the winter

@A 1227 | violence | Novgorod
Novgorod burns four people as sorcerers; “but God knows”, says the chronicler
“they burned four sorcerers, they thought they were practising sorcery, but God knows, and they burned them in
    Yaroslav's Court.”

@A 1228 | battle | ~Olonets
The Yem raid the shores of Lake Ladoga, kill their captives and are hunted down in the woods
“having slaughtered all their captives, themselves fled into the forest on foot having cast the boats adrift. Many of
    them fell there, and they burned their boats. … And the Izhora people who had stayed behind, met them as they
    fled, and there killed a great many of them.”
~ The Yem are the Tavastians of southern Finland. The Izhora and the Karelians were Novgorod's allies.

@A 1228 | politics | Pskov
Pskov shuts its gates to Prince Yaroslav, who is said to be bringing fetters
“The people of Pleskov hearing that the Knyaz was coming to them, shut themselves up in the town and would not let him
    come to them. … For the report had got abroad in Pleskov that he was bringing fetters, intending to put their
    biggest men into fetters.”
~ He said that he had only stuffs and fruit in his chests. Pskov had made its own peace with Riga and would not march
    against it.

@A 1228 | revolt | Novgorod
Blamed for a warm, wet autumn, the archbishop of Novgorod is pushed out like a miscreant
“they made a Veche in Yaroslav's Court and went to the Vladyka's Court, saying: ‘It is warm so long because he took
    away Vladyka Anton to Khutin and himself took his seat, having given reward to the Knyaz.’ And pushing him through
    the gates, they drove him out like a miscreant, God barely saved him from death”
~ It had rained from the middle of August to December, and no hay could be brought in.

@A 1228-12-8 | disaster | Novgorod
Ice carries off the bridge of Novgorod and so parts two crowds ready to fight
“a south wind drove it up and having broken [the ice] carried it into the Volkhov, tore away nine stays of the great
    bridge, and carried down eight by night to the Pitba stream on St. Nicholas Day, and the ninth it carried away on
    December 8, St. Potapi Day. For God wished not to see bloodshed among brothers”

@A 1229 | politics | Novgorod
Prince Mikhail frees runaway peasants of Novgorod from taxes for five years
“he kissed the Cross on the whole liberty of Novgorod and on all the charters of Yaroslav, and he granted the serfs
    freedom not to pay taxes for five years, who ever had fled to other folk's land”

@A 1229 | religion | St Sophia, Novgorod
Novgorod draws lots for its archbishop, and a young prince fetches the name from the altar
“‘Let us cast three lots, whom God will give us.’ And having written out the names they laid them on the holy table
    and sent out the young Knyaz Rostislav from the Vladyka's council chamber. God chose him a servant and shepherd of
    the speaking sheep in Novgorod and in all its province, and Spiridon was drawn”

@A 1230-5-3 | disaster | Novgorod
The earth shakes at Novgorod while people are at dinner
“The earth quaked on a Friday in the fifth week after Easter during dinner, and some had already dined. And this,
    brethren, was not for good, but for evil”
% under A.D. 1230
~ Other chronicles have it on 3 May, a Friday. The shock came from the Carpathians and cracked churches at Kyiv.

@A 1230-5-14 | other | Novgorod
The morning sun shrinks to a crescent over Novgorod
“on May 14, St. Sidor Day, on Tuesday, in the middle of the morning the sun grew dark and became like a moon of the
    fifth night; and it filled out again and we godless ones were glad.”

@A 1230-9-14 | disaster | Novgorod
Frost kills the corn of Novgorod, and one grave takes 3,030 of the starved
“On [the Day of] the Exaltation of the Honourable Cross, a frost killed the crops throughout our district and from
    that there arose great misery. … He put a common grave by the Church of the Holy Apostles in Prussian Street and
    engaged a good and gentle man by name Stanila to carry the dead on horses wherever he went about the town and so
    continuously he dragged them every day; and he filled it up to the top; there were 3,030 in it.”
~ The grave was made by Archbishop Spiridon in the winter that followed.

@A 1231@1230 | disaster | Novgorod
Famine drives some at Novgorod to eat the dead, and to kill the living for food
“some of the common people killed the living and ate them; others cutting up dead flesh and corpses ate them; others
    ate horseflesh, dogs and cats; but to those found in such acts they did thus — some they burned with fire, others
    they cut to pieces, and others they hanged. Some fed on moss, snails, pine-bark, lime-bark, lime and elm-tree
    leaves, and whatever each could think of.”
% under A.D. 1230, in the spring after the frost

@A 1231 | disaster | Novgorod
A fire at Novgorod crosses the river and seems “to burn on the water”
“the fire was so fierce that it seemed to burn on the water, passing over the Volkhov in the sight of all; and several
    people were drowned in the Volkhov.”

@A 1231 | economy | Novgorod
Germans bring corn over the sea to starving Novgorod
“He did His mercy quickly. The Nemtsy came from beyond sea with corn and with flour, and they did much good, for this
    town was already near its end.”

@A 1233-6-10 | death | Novgorod
Alexander Nevsky's elder brother dies at Novgorod as his wedding is made ready
“Knyaz Fedor, the eldest son of Yaroslav, died, on June 10, and he was laid in the monastery of St. Georgi; he was
    still young. And who would not pity him? The wedding was arranged; the mead was brewed, the bride was brought, the
    Knyazes invited. And in place of merriment there was weeping and grieving for our sins.”

@A 1234 | battle | ~Tartu
The Germans of Dorpat break through the ice of the Emajõgi as Novgorod pursues them
“they drove them down to the river, and several of the best Nemtsy fell there; and when the Nemtsy were crossing the
    river Omovyzh they broke through and many were drowned”
~ Prince Yaroslav led the men of Novgorod. His son Alexander won on the ice of Lake Peipus eight years later.

@A 1234 | battle | Staraya Russa
Lithuanians break into Staraya Russa and strip its monastery
“the Lithuanians drove the men of Russa nearly as far as the market place … and here they killed several of the
    Lithuanians, and four of the men of Russa: the priest Petrila, Paul Obradits, and two other men. And they pillaged
    the whole monastery of St. Saviour, and the whole church they stripped, the images and the altar, and four monks
    they killed, and retired to Klin.”

@A 1236-9-22@1237 | battle | ~Šiauliai
Two hundred men of Pskov go with the Germans to Saule, and one in ten comes home
“the men of Pleskov from themselves sent a help of 200 men, and they went against the godless Lithuanians; and thus
    for our sins they were defeated by the godless pagans, and each tenth man came back to his home.”
% under A.D. 1237, on the battle of Saule of 22 September 1236
~ The defeat broke the Order of the Sword-Brothers in Livonia.

@A 1237@1238 | politics | ~Staraya Ryazan
The Mongols send a sorceress and two men to Ryazan to ask a tenth of everything
“they sent their emissaries to the Knyazes of Ryazan, a sorceress and two men with her, demanding from them one-tenth
    of everything: of men and Knyazes and horses — of everything one-tenth. … And the Knyazes said to them: ‘Only when
    none of us remain then all will be yours.’”
% under A.D. 1238, on the winter of 1237
~ Ryazan fell on 21 December 1237.

@A 1238 | war | ~Valdai
The Mongols turn back a hundred versts short of Novgorod
“the accursed godless ones then pushed on from Torzhok by the road of Seregeri right up to Ignati's cross, cutting
    down everybody like grass, to within 100 versts of Novgorod.”
% under A.D. 1238, after the fall of Torzhok on 5 March
~ The chronicler thanks God and St Sophia; the spring thaw is the usual explanation. The place is not known exactly.

@A 1240-7-15 | battle | Ust-Izhora
The Swedes beaten on the Neva bury their dead in a pit and sail before Monday's dawn
“having loaded two vessels with their best men got away first to sea; and the rest of them having dug a pit they threw
    into it without number; and many others were wounded; and the same night without waiting for the light of Monday
    they went away in shame. And of the men of Novgorod and Ladoga there fell there Kostyantin Lugotinits, Gyuryata
    Pineshchinich, Namest, Drochilo son of Nezdilo the tanner, twenty men in all with the men of Ladoga, or less, God
    knows.”
~ It is the oldest account of the victory that gave Alexander Nevsky his name. The day was a Sunday.

@A 1240 | battle | Izborsk
The Germans take Izborsk, burn the outskirts of Pskov and get the town through traitors
“pursuing the men of Pleskov, killed many of them and others they caught with their hands. And having driven them up
    under the town, they burned the whole place, and there was much damage, churches, honourable ikons, books and
    Gospels were burnt … But the children of good men they took as hostages, and went away and so they were without
    peace. For the men of Pleskov had made treachery with the Nemtsy”

@A 1241@1240 | war | Koporye
The Germans tax the Votes, build a fort at Koporye and rob merchants near Novgorod
“the Nemtsy came against the Vod people with the Chud people, and ravaged them, and laid tribute upon them, and made a
    fort in the village of Koporya. Nor was this the only evil: but they also took Tesov and pushed to within thirty
    versts of Novgorod, attacking merchants”
% under A.D. 1240, in the winter

@A 1241 | battle | Koporye
Alexander Nevsky takes Koporye from the Germans and hangs Votes and Estonians who served them
“Knyaz Olexander went with the men of Novgorod, and of Ladoga, and with the Korel and Izhera people against the town
    of Koporya, against the Nemtsy; and took the town and brought some Nemtsy to Novgorod and let others go free; but
    the Vod and Chud traitors he hanged.”

@A 1242-4-5 | battle | ~Lake Peipus
The Battle on the Ice as Novgorod told it: 400 Germans dead and fifty led home
“the Nemtsy and Chud men rode at them driving themselves like a wedge through their army … And the Nemtsy fell there
    and the Chud men gave shoulder, and pursuing them fought with them on the ice, seven versts short of the Subol
    shore. And there fell of the Chud men a countless number; and of the Nemtsy 400, and fifty they took with their
    hands and brought to Novgorod.”
~ The German rhymed chronicle of Livonia speaks of twenty knights dead and six taken.

@A 1243-5-18 | religion | Pskov
An icon drips balm for twelve days over the grave of a murdered princess at Pskov
“there appeared a sign in the monastery Church of St. Ioan in Pleskov, from the image of the Holy Redeemer over the
    tomb of the Knyaginya of Yaroslav Volodimirovich, who was killed by her stepson at Medvezhya Golova; there came
    ointment from the ikon for twelve days, it filled four wax cups”
~ Medvezhya Golova, “Bear's Head”, is Otepää.

@A 1246@1245 | death | ~Sarai
Mikhail of Chernihiv will not bow to the idols in Batu's camp and is beheaded
“Then taking off his mantle Mikhail threw it to them, saying to them: ‘Receive the glory of this world if you desire
    it.’ … And those who stood by said: ‘Mikhail, the executioners are coming from the Tsar to kill you; bow, and you
    will live.’ And Mikhail and Fedor answered as with one mouth: ‘We will not bow, and will not listen to you, for
    the sake of the glory of this world’”
~ Other sources put it on 20 September 1246. Fedor was his general. The Russian Church counts both as saints.

@A 1251 | disaster | Novgorod
Rain takes the crops and the great bridge of Novgorod, and frost the rest
“Heavy rains came the same year and took away all the ploughed fields and crops and hay; and the water carried away
    the large bridge over the Volkhov, and in the autumn a frost struck the crops, but a remnant was preserved.”

@A 1253 | war | Pskov
The Germans burn the outskirts of Pskov, and Novgorod lays waste their land beyond the Narova
“the Nemtsy came to Pleskov and burned the town, but the men of Pleskov killed many of them. … the men of Novgorod
    having come to Novgorod, and having armed and prepared themselves, went beyond the Narova and laid waste their
    district; and the Korel people also did much harm to their districts.”

@A 1255 | revolt | Novgorod
The lesser men of Novgorod swear to stand “in life or death” against Alexander Nevsky
“the lesser men kissed the cross how that all should stand in life or death for the rights of Novgorod, for their
    patrimony. And among the greater men there was an evil counsel, how to overcome the lesser and to bring in the
    Knyaz on their own terms.”
~ They had driven out his son Vasili. In the end they changed their mayor, and Alexander entered the town.

@A 1256 | war | ~Narva
Swedes, Finns and Germans begin a fort on the Narova and flee when Novgorod arms
“There came Svei and the Yem and Sum people, and Didman with his province, and a quantity of armed men, and they began
    to make a town on the Narova. … And they, accursed ones, having heard, fled beyond the sea.”
~ Didman is Dietrich of Kiwel, a knight of Danish Estonia.

@A 1257@1256 | war | ~Häme
Alexander Nevsky marches against the Yem in winter without telling where he is going
“the road was bad, so that they saw neither day nor night, and it was perdition to many of those on foot, but God
    spared the men of Novgorod.”
% under A.D. 1256, in the winter
~ The Yem are the Tavastians of southern Finland, whom the Swedes had conquered shortly before.

@A 1257 | politics | Novgorod
News that the Mongols want customs and a tithe troubles Novgorod the whole year
“Evil news came from Russia, that the Tartars desired the tamga and tithe on Novgorod; and the people were agitated
    the whole year. … And Knyaz Olexander drove his son out of Pleskov and sent him to the Low Country, and punished
    Alexander and his company. He cut off the noses of some, and took out the eyes of others”
~ Alexander Nevsky was on the side of the Mongol envoys, his son Vasili against them.

@A 1259 | politics | Novgorod
Mongol officials ride through Novgorod and write down its houses
“And the common people would not give their numbers for tribute but said: ‘Let us die honourably for St. Sophia and
    for the angelic houses.’ … And the accursed ones began to ride through the streets, writing down the Christian
    houses”
% under A.D. 1259, in the winter
~ Novgorod had never been taken by the Mongols, but paid them from now on. The angelic houses are the churches.

@A 1261-11-8 | disaster | Novgorod
Two fires in two days burn eighty big houses at Novgorod
“on November 8, the Feast of St. Michael, the Church of St. Vasili and thirty big houses were burnt down, and on the
    morrow the Church of St. Dmitri in Slavkov Street was burnt down, and fifty big houses.”

@A 1262 | battle | Tartu
Novgorod and its allies storm Dorpat, a town “of three walls”
“The town of Yurev was strong, of three walls, and a quantity of people in it of all kinds; and they had constructed
    strong defences … by the aid of God it was taken by single assault, and many of the people of that town were
    killed, others were taken alive, and others were burnt by fire, and their wives and children; and they took
    countless booty and captives”
% under A.D. 1262, in the autumn
~ They took the town and not the bishop's castle, as the German rhymed chronicle has it.

@A 1265 | religion | Pskov
Three hundred Lithuanians flee to Pskov with wives and children and are baptized
“Then about 300 Lithuanians escaped into Pleskov with their wives and children, and Knyaz Svyatoslav with the priests
    and people of Pleskov baptized them; and the men of Novgorod wanted to slay them”
~ They fled from the war that followed the murder of King Mindaugas. Prince Yaroslav kept Novgorod from killing them.

@A 1266 | battle | ~Polotsk
Dovmont, a Lithuanian made prince by Pskov, drives his countrymen into the Dvina
“The men of Pleskov set as their Knyaz, Dovmont, Knyaz of Lithuania. … the men of Pleskov engaged them, and God helped
    Knyaz Dovmont with the men of Pleskov and they slew a great quantity of them, others they drowned in the river;
    only Knyaz Gerden alone escaped with a small Druzhina.”
~ Dovmont, or Daumantas, had fled to Pskov, and led it for 33 years. Gerden was a prince of Polotsk or its
    neighbourhood.

@A 1267-5-23 | disaster | Novgorod
A quarter of Novgorod burns in an hour, with the goods in the boats on the river
“the whole of the Nerev quarter was burnt down. Alas, my brothers! the fire was so fierce, that the flames went over
    the water, and much good merchandise was burnt in the boats on the Volkhov, and several heads were burnt; in a
    single hour everything was burnt. And many from that grew rich, but many others were made beggars.”

@A 1268 | violence | ~Rakvere
Novgorod's engineer floods a cave full of Estonians to drive them out
“they came upon an impenetrable cave into which a large number of Chud people had clambered, and it was impossible to
    take them, and they stood (before it) three days. Then the expert with the ram cunningly turned the water on to
    them, and the Chud people ran away of themselves, and they slew them”
% under A.D. 1268, on the march that began on 23 January

@A 1268-2-18 | battle | Rakvere
Battle of Wesenberg (Rakvere): horses cannot find a way for the corpses
“God helped Knyaz Dmitri and the men of Novgorod on February 18, on the Saturday before Quinquagesima, the Day of the
    Holy Father Leo; and they pursued them fighting them, as far as the town, for seven versts along the three roads,
    so that not even a horse could make its way for the corpses.”
~ The town and its castle were not taken, and the Germans claimed the victory too.

@A 1269 | battle | Pskov
The Germans besiege Pskov for ten days and flee over the river before Novgorod's army
“The Nemtsy came in great force to Pleskov in All Saints week and attacked the town and did not effect anything, but
    suffered great hurt and stood ten days. And the men of Novgorod with Knyaz Yuri pursued them, they went off some
    on horseback and others in boats, in haste”

@A 1270 | politics | Gorodishche
“Why hast thou taken up the Volkhov with snarers of wild ducks?” Novgorod charges its prince
“sent to the Knyaz in the Gorodishche having written out a document with all his faults: ‘Why hast thou taken up the
    Volkhov with snarers of wild ducks, and taken up the fields with catchers of hares? Why hast thou taken Olex
    Mortkinich's homestead? Why hast thou taken silver from Mikifor Manushkinich and Roman Boldyzhevich and
    Varfolomei? And another thing, why dost thou send away from us the foreigners who dwell among us?’”
~ The prince was Yaroslav, brother of Alexander Nevsky. The town armed great and small, and the quarrel ended in a
    treaty.

@A 1270-3-23@1271 | other | Novgorod
The sun grows dark in Lent over Novgorod
“The sun grew dark on Wednesday morning in the fifth week of Lent, and then again filled out and we rejoiced.”
% under A.D. 1271
~ The eclipse was on 23 March 1270, a Sunday, so that the chronicle is out by a year and by three days.

@A 1275 | disaster | Novgorod market side
Fire breaks out by the German court and burns the market of Novgorod
“A fire broke out by night in the Knyaz's Court next to the court of the Nemtsy, and the market place was burnt,
    hitherwards and up to Slavno and hitherwards as far as Rogatitsa Street: seven wooden churches were burnt down and
    four stone churches were damaged by fire”
~ The court of the Germans is St Peter's Court, the station of the Hanseatic merchants.

@A 1276-5-9 | disaster | St Sophia, Novgorod
A wall of St Sophia at Novgorod falls down at midday
“The wall of St. Sophia fell to its foundation, at the Nerev end, at mid-day on May 9.”
~ It may have been the wall of the citadel beside the church.

@A 1284-9-9 | battle | Oreshek
Novgorod waits at the source of the Neva and destroys Trunda's tax raid on the Karelians
“the Nemetski Voyevoda Trunda entered lake Ladoga up the Neva in sailing vessels and boats with an armed force,
    intending to take tribute from the Korel people. And the men of Novgorod with Posadnik Smen and with the men of
    Ladoga going out halted at the mouth of the Neva, and having waited, killed them, and the rest ran away, on
    September 9”
~ He was probably a Swede; the chronicle calls them all Nemtsy. The “mouth” is the end of the river at the lake.

@A 1287 | revolt | Novgorod
All Novgorod marches on its mayor's house, and the archbishop hides him in St Sophia
“all Novgorod rose against him without just cause, they went out against him from all the quarters, like a strong
    army, every man armed, in great strength, a pitiful sight! and thus they went against his house and took his whole
    house with uproar. Semeon fled to the Vladyka and the Vladyka led him into St. Sophia; and thus God preserved him;
    and on the morrow they came together in love.”

@A 1290 | revolt | Novgorod
Novgorod rings two assemblies together and burns the Prussian Street for a murder
“they killed Samoila Ratshinich in the Vladyka's Court after morning service, at the entrance to the Church of the
    Nativity of Christ. And the men of Novgorod rang together a Veche at St. Sophia and at St. Nikola, assembled in
    haste, took the Prussian Street, and plundered their houses and set fire to the whole street”
% under A.D. 1290, in Lent
~ The Prussian Street was the quarter of the great boyars on the western side.

@A 1291 | disaster | Novgorod
The horses of Novgorod die, and frost takes the crops
“the Lord sent His punishment for our sins: the horses all died in Novgorod, and but few were left. The same year a
    frost attacked the crops throughout the whole of the Novgorod district.”

@A 1291 | violence | Novgorod
Novgorod throws two plunderers of the market from the bridge
“rioters plundered the market, and the next day the men of Novgorod held a Veche and hurled two rioters from the
    bridge.”

@A 1292 | battle | ~Ust-Izhora
Eight hundred Swedes raid the Karelians and the Ingrians and are killed by them
“the Svei, 800 of them, came in arms to ravage, 400 went against the Korel, and 400 against the Izhera people; and the
    Izhera people killed them, and the Korel people killed theirs, and others they took with their hands.”

@A 1293 | war | Vladimir
A Mongol army under Duden lays waste Vladimir, Moscow and other towns
“the Tsar sent his brother Duden with a numerous army against Dmitri. Oh, great was the harm done to Christians! they
    seized unoffending towns; Volodimir, Moscow, Dmitrov, Volok, and other towns, they laid waste the whole land.”
~ Prince Andrei had asked the khan for the army against his brother Dmitri. Novgorod sent Duden presents and was
    spared.

@A 1294@1293 | battle | Vyborg
A thaw floods the camp of Novgorod's men before the new Swedish castle of Vyborg
“they fought hard on Tuesday in the sixth week of Lent, and they shot the good man Ivan Klekachevich from the town,
    and many were wounded. The same night for our sins a thaw set in; water covered all the land; round the town was
    flooded, and there was no fodder for the horses. They retired, and came back all well, except for the wounded”
% under A.D. 1293, in the Lent of 1294
~ The Swedes had founded the castle in 1293.

@A 1294 | battle | ~Narva
Novgorod burns a fort that a knight of Estonia has put up on its side of the Narova
“Titmanovich secretly put up a fort on this side of the Narova, and the men of Novgorod went and burned it down, and
    they took and burned down his big village.”
~ The name means son of Dietrich. A Dietrich, lord in Estonia, had tried the same in 1256.

@A 1295 | battle | Priozersk
Novgorod destroys a Swedish fort in Karelia, kills its captain Sig and lets no man escape
“The Svei under their leader, Sig, put up a town in the Korel land, but the men of Novgorod went and plundered it, and
    killed Sig and let no man escape.”
~ It stood where Priozersk, the Kexholm of the Swedes, is now. The Swedish Erik's Chronicle calls the captain Sigge
    Lake.

@A 1299@1298 | battle | Pskov
Germans burn Pskov and kill the monks of its monasteries; Prince Dovmont drives them away
“In the winter the Nemtsy overran the country of Pleskov and did much harm; the town was burnt down, and in the
    monasteries they slew all the monks. And the men of Pleskov with Knyaz Dovmont, fortified by God and the Holy
    Mother of God, drove them away, giving them no little hurt.”
% under A.D. 1298, in the winter
~ What burned was the town outside the walls. It was early in March 1299 by the chronicle of Pskov. Dovmont died in
    that spring after thirty-three years as prince of Pskov.

@A 1299-4-18 | disaster | Novgorod market side
Fire in a hurricane on Easter Eve takes the great bridge and many churches of Novgorod
“On Great Saturday, April 18, a fire broke out at 1 at night, in the Varangian Street, and for our sins a great evil
    happened; a storm arose with a hurricane, and soon the fire grew so strong that all, taking what little they
    could, ran out of their houses … The fire leapt from the court of the Nemtsy to the Nerev quarter. … and the fire
    took the Great Bridge.”
~ Bad men plundered even the goods laid up in the churches, says the chronicle, and killed or let burn the watchmen
    there. Twelve churches burned on the market side and ten in the Nerev quarter across the river.

@A 1300 | founding | Landskrona
The Swedes build Landskrona, “Crown of the land”, on the Neva with a master sent by the pope
“they brought masters from their own land, and they brought a special master from great Rome from the Pope, and they
    established a town at the mouth of the river Okhta on the Neva and strengthened it with indescribable strength,
    and placed battering rams within it. And the accursed ones boasted, calling it the ‘Crown of the land.’”
~ Saint Petersburg stands there now.

@A 1301-5-18 | battle | Landskrona
Novgorod and Grand Prince Andrei storm Landskrona on the Neva and burn it
“came up to the town on May 18, the Day of St. Patriki, on the Friday before the Descent of the Holy Ghost, and they
    strove mightily. … that fortress came to nothing, for their pride … The town was taken; some they beat to death
    and slew, and having bound others they led them out of the town, and they fired the town and sacked it.”
~ In 1301 the Friday before Pentecost was 19 May, and so was the day of St Patrick of Prusa.

@A 1302 | founding | Novgorod
Novgorod founds a stone wall and makes peace with Denmark over the sea
“They founded a stone wall at Novgorod. … The same year they sent envoys beyond sea to the Danish land, and they
    brought them back having concluded a peace.”
~ The Danes held the north of Estonia.

@A 1303 | disaster | Novgorod
A winter without snow makes corn dear at Novgorod
“The winter of the same year was a warm winter; there was no snow all through the winter. The people could not get
    corn, and prices were very high, great hardship and distress for the people.”
~ Without snow there was no road for sledges.

@A 1311 | war | Häme
Novgorod crosses the sea and burns the town of Häme up to its castle on a high rock
“they reached the town of Vanai and they took the town and burned it. And the Nemtsy fell back into the Detinets: for
    the place was very strong and firm, on a high rock, not having access from any side. And they sent with greeting,
    asking for peace, but the men of Novgorod did not grant peace, and they stood three days and three nights, wasting
    the district. They burned the large villages, laid waste all the cornfields, and did not leave a single horn of
    cattle”
~ Vanai is usually taken for Häme castle at Hämeenlinna; the Detinets is the inner fort, the Nemtsy here the Swedes.

@A 1311-7-16 | disaster | Novgorod market side
Three fires in two months burn Novgorod, and looters rob the burnt-out
“The same spring, on May 19, a fire broke out at night in Yanev Street, and forty less three houses were burnt and
    seven people. Then in the night of June 28 Glebov's house in Rozvazha Street caught fire, and the Nerev quarter
    was burnt … And wicked and bad men having no fear of God, seeing peoples' ruin, plundered other men's property.
    Then on July 16 a fire broke out at night in the Ilya Street, and here likewise was a fierce conflagration with a
    high wind, and crashing noise; the market place was burnt”
% on 19 May, 28 June and 16 July 1311

@A 1312 | politics | Torzhok
Prince Mikhail of Tver stops the corn at Torzhok until Novgorod makes peace
“Knyaz Mikhail armed himself against Novgorod, and withdrew his lieutenants and cut off the corn from Novgorod, and he
    occupied Torzhok and Bezhitsy and the entire district. And in the spring, when the roads were bad, the Vladyka
    David went to Tver and concluded a peace; the Knyaz opened the gates and sent his lieutenants into Novgorod.”
~ Novgorod lived on corn from the south-east, which came through Torzhok.

@A 1314 | revolt | Priozersk
Karelians kill the Russians in their town and let the Swedes in; Novgorod takes it back
“The Korel people killed the townsmen in the Korel town who were Russian and brought in Nemtsy to themselves. And the
    men of Novgorod with the lieutenant Fedor went against them, and the Korel people surrendered, and the men of
    Novgorod killed the Nemtsy and the Korel traitors.”

@A 1314 | violence | Pskov
Bread is dear, storehouses are looted at Pskov, and the town kills about fifty of the looters
“Bread was dear in Novgorod in the same winter; in Pleskov bad men took to looting in the villages and the houses in
    the town and storehouses in the town; and the men of Pleskov killed about fifty of them; and then it became
    quiet.”
% under A.D. 1314, in the winter

@A 1316-2-10@1315 | battle | Torzhok
Mikhail of Tver and a Mongol force beat Novgorod at Torzhok and sell their captives
“for both forces having met there was a terrible slaughter, and no little evil was done … Knyaz Mikhail summoned to
    him Knyaz Afanasi and the Boyars of Novgorod, and seized them, and sent them as hostages to Tver; and the rest of
    the men in the town he began to sell for as much as each would fetch, and he took away all their arms and
    belongings. The battle was on February 10, the day of the Holy Martyr Kharlampi.”

@A 1316 | war | ~Novgorod
The army of Tver loses its way in the swamps near Novgorod and eats its horses and shields
“in the retreat they lost the way among the lakes and swamps, and began to die of hunger. They even ate horse flesh,
    and others tearing off the leather of their shields ate it. They burned and threw away their belongings and arms
    and came back on foot to their homes”
~ Prince Mikhail had marched on the town and turned back when he saw it armed.

@A 1316 | violence | Novgorod
Novgorod throws a man from the bridge as a traitor; “but God knows”, says the chronicler
“they seized Ignat Besk and beat him at a Veche, and then threw him from the bridge into the Volkhov, for they thought
    he had held traitorous communication with Mikhail; but God knows.”
~ The Veche was the assembly of the town.

@A 1318 | war | ~Turku
Novgorod sails over the sea and takes the bishop's town near Turku
“When the river was high the men of Novgorod went to war over sea, and ravaged much and took Lyuderev the town of the
    Sum Knyaz and Bishop and returned to Novgorod all well.”
~ The Sum are the Finns proper. In histories of Finland this raid robs Turku and burns the bishop's castle of
    Kuusisto.

@A 1321-6-26 | other | Novgorod
The morning sun grows “like a moon of five nights” over Novgorod
“on June 26, there was a sign in the sun before morning service; the sky being clear, the sun suddenly grew dark for
    about an hour, and was like a moon of five nights; and there was darkness as on a winter night; and it filled out
    gradually and we were glad.”
~ By our reckoning the moon hid nineteen twentieths of the sun.

@A 1322 | battle | Vyborg
Novgorod batters Vyborg with six rams for a month and does not take it
“they beat at it with six rams, for it was strong; and they killed many Nemtsy in the town and hanged others, and
    others they led away to the Low Country. And having laid siege to it for a month they attacked it, and did not
    take it, but for our sins several good men fell.”

@A 1323 | treaty | Oreshek
Novgorod builds a town on an island of the Neva and makes “an everlasting peace” with Sweden
“established a town at the mouth of the Neva on Orekhov island; and great ambassadors from the king of the Svei having
    come there, they concluded an everlasting peace with the Knyaz and with Novgorod, on the old terms.”
= established a town at the mouth of the Neva on Orekhov island; and great ambassadors from the
= king of the Svei having come there, they concluded an everlasting peace with the Knyaz and with Novgorod
~ The island lies where the Neva leaves Lake Ladoga. The peace of Orekhov, or Nöteborg, drew the first border between
    Sweden and Novgorod.

@A 1324 | battle | Veliky Ustyug
Ustyug robs Novgorod's men on their way from Yugra, and Novgorod storms the town
“the people of Ustyug quarrelled with the men of Novgorod; they captured the men of Novgorod who had gone to the Yugra
    country, and robbed them. … The men of Novgorod with Knyaz Yuri went beyond the Volok and took Ustyug by assault,
    and came to the Dvina and there the Knyazes of Ustyug sent envoys to the Knyaz and people of Novgorod, and
    concluded a treaty of peace on the old terms.”
~ Yugra, by the northern Urals and the Ob, paid Novgorod tribute in furs.

@A 1327 | war | Tver
A Mongol army takes Tver and wastes the land; Novgorod is spared for 2,000 in silver
“The same winter a very great force of Tartars came, and they took Tver and Kashin and the Novi-torg district, and to
    put it simply, laid waste all the Russian Land, God and St. Sophia preserved Novgorod alone … And the Tartars sent
    envoys to Novgorod, and the men of Novgorod gave them 2,000 in silver”
% under A.D. 1327, in the winter
~ On 15 August Tver had risen and killed the khan's envoy Shevkal with his men.

@A 1328 | disaster | Tartu
Dorpat burns with all its churches; the chronicle counts 2,530 Germans and four Russians dead
“Yurev of the Nemtsy was burnt down, with all its churches, and the houses of stone crumbled and fell; and 2,000 and
    500 and thirty Nemtsy perished in the fire, and four Russians.”

@A 1331 | violence | ~Chernihiv
Prince Fedor of Kyiv and a Mongol officer waylay the archbishop of Novgorod
“as he approached Chernigov, there Knyaz Fedor of Kiev at the prompting of the devil set upon him murderously with a
    Baskak and fifty men. And the men of Novgorod were aware in time and halted to defend themselves; only by a little
    was it not a disaster for them, and the Knyaz was disgraced and rode away, though he did not escape punishment
    from God: his horses all died.”
% in September 1331
~ Archbishop Vasili was on his way home from Volhynia, where he had been ordained. A baskak was the khan's officer
    over a town or land.

@A 1331-11-30 | other | Novgorod
The sun is darkened over Novgorod on St Andrew's day
“on November 30, the day of the Apostle St. Andrew, there was a darkening of the sun lasting from one to three.”
~ Hours were counted from sunrise. By our reckoning the sun rose that day with most of its disk hidden.

@A 1333 | politics | Pereslavl-Zalessky
Novgorod offers Ivan Kalita 500 roubles to give up his claims, and he does not listen
“the men of Novgorod sent Vladyka Vasili to the Veliki Knyaz Ivan with a request, and he came to him to Pereyaslavl
    with Terenti Danilovits and Danil Mashkovits and they offered him five hundred roubles if he would renounce his
    privileges, according to the kissing of the Cross; and the Vladyka requested him much, that he would take peace,
    and he did not listen.”
~ Ivan I of Moscow, called Kalita, “moneybag”, had asked more tribute of Novgorod than was its custom.

@A 1333 | politics | Novgorod
A Lithuanian prince swears to Novgorod “as for one man” and gets its border towns
“he arrived at Novgorod, wishing to worship, in the month of October; and they received him with honour, and he kissed
    the Cross to Great Novgorod as for one man. And they gave him Ladoga, and Orekhov, the Korel town and the Korel
    land and half Koporya for patrimony”
% in October 1333
~ He was Narimantas, baptized Gleb, a son of Grand Duke Gediminas.

@A 1335 | disaster | Novgorod
Ice breaks the bridge between two armed crowds at Novgorod, “in punishment or in mercy”
“ice and snow drifted into the Volkhov, carrying away fifteen stays of the great bridge; God knows whether this was in
    punishment or in mercy. God did not allow any bloodshed among the brethren: the people stood on either side of the
    Volkhov having taken up arms against each other at the prompting of the devil, but God guarded [against it] and
    they united in love”

@A 1336 | culture | St Sophia, Novgorod
Archbishop Vasili hangs gilded doors in St Sophia at Novgorod
“The same year the God-loving Vladyka Vasili fenced St. Sophia with a new fence and put up gilded brass doors in St.
    Sophia.”
~ The doors, copper with pictures drawn in gold, still exist: Ivan the Terrible is said to have carried them off, and
    they hang in the cathedral of Alexandrov.

@A 1336 | disaster | Pskov
Pskov burns down, every house within the wall
“The same year Pleskov was entirely burnt down; all the houses within the wall, and the churches.”

@A 1337 | revolt | Novgorod
The common people of Novgorod shut an abbot up in a church and watch it night and day
“the common people rose against the Archimandrite Esif, and they held a Veche, shut Esif in the Church of St. Nikola,
    and the rioters sat round the church night and day keeping watch on him.”
~ The archimandrite was the head of all the monasteries of Novgorod.

@A 1337 | disaster | Moscow
All Moscow burns, and rain then floods what people have saved
“The same year the whole of Moscow was burnt down; and then there came heavy rain and flooded everything; both in the
    cellars and in the squares wherever anything had been carried out.”

@A 1337 | violence | ~Priozersk
Karelians call in the Swedes and kill the merchants of Novgorod and Ladoga among them
“The same winter the Korel people having fetched the Nemtsy, killed many Russians of Novgorod and of Ladoga, who were
    trading amongst them, and all the Christians who lived amongst them, and they themselves fled into the town of the
    Nemtsy”
% under A.D. 1337, in the winter
~ The town of the Nemtsy is Vyborg.

@A 1338 | disaster | Novgorod
The Volkhov stands higher than ever before and takes ten piers of Novgorod's bridge
“The water was big in the Volkhov as it never had been before, three weeks after Easter Day on Wednesday, and it
    carried away ten stays of the great bridge; at the same time it carried away the bridge over the stream Zhilotug,
    and much harm was done.”
~ Easter was on 12 April.

@A 1338-5-4 | culture | Novgorod
A Greek painter, Isaia, begins to paint a church of the archbishop at Novgorod
“The same year Vladyka Vasili ordered the Church of the Entrance of Our Lord Jesus Christ into Jerusalem to be painted
    by Isaia a Greek, with others, on May 4, the Day of the Holy Martyr Selivan; they began to paint it the same day.”

@A 1338 | treaty | Vyborg
Vyborg offers Novgorod peace: its captain had made war “of his own mind”
“The same winter they sent envoys to Novgorod from the Nemetski town Viborg from Voyevoda Petrik concerning peace,
    saying: ‘The Knyaz of the Svei knows not that a rupture had occurred with Novgorod; but the Voyevoda Smen had done
    it of his own mind.’ … and they returned with a peace, having concluded a peace on the terms agreed upon with the
    Veliki Knyaz Yuri on the Neva”
% under A.D. 1338, in the winter
~ The terms on the Neva are those of the peace of 1323.

@A 1339-8-13 | religion | Novgorod
An icon weeps at Novgorod, and two wax cups are set under its eyes
“on August 13, there was a sign from the ikon of the Holy Mother of God in St. Lazar at evening service; tears as it
    were flowed from both its eyes, and two wax cups were placed under it; the next morning the whole town learning
    about this, they and the Igumens and priests and readers in their gowns went with crosses to see it.”

@A 1339-10-29 | violence | ~Sarai
Öz Beg Khan lures Prince Alexander of Tver to the Horde and has him and his son killed
“the pagan Tartars killed Knyaz Olexander and his son Fedor in the Horde. For Tsar Ozbyak had summoned him with
    deceit, intending to kill him, saying thus: ‘The Tsar desires to make thee a grant.’”
~ Alexander had led Tver in the rising of 1327. The Horde moved about; we put the event near its capital on the lower
    Volga.

@A 1340-6-7 | disaster | Novgorod
Novgorod burns on both banks, and people think the end of all things has come
“so great and fierce was the fire, with storm and gale, that they thought it was the end [of all things]; the fire
    went burning over the water, and many people were drowned in the Volkhov; and the fire threw itself across the
    Volkhov to the other side, and there by evening service time the whole of that side rapidly burned”
~ The chronicle calls the day a Tuesday; 7 June 1340 was a Wednesday.

@A 1340 | disaster | Smolensk
All Smolensk burns in one August night
“The whole of Smolensk was burnt down in the same year, in the night of the Transfiguration.”
% in the night of the Transfiguration (6 August) 1340

@A 1340 | revolt | Torzhok
The common people of Torzhok put on armour and turn Novgorod's men out of the town
“the common people rose against the Boyars crying out: ‘Why did you call in the men of Novgorod, and they have seized
    the Knyaz's men, and we shall perish for that,’ And putting on their armour they broke by force into the houses
    and took away from the captains the Knyaz's lieutenants and the collectors with their wives, and turned the men of
    Novgorod out of the town.”
~ Grand Prince Simeon of Moscow had sent collectors to Torzhok; Novgorod's men had put them in fetters.

@A 1340-12-6 | violence | Bryansk
The people of Bryansk kill their prince on St Nicholas's day; the Metropolitan cannot calm them
“on December 6, Nikola Day, the people of Bryansk killed Knyaz Gleb Svyatoslavich; at the same time the Metropolitan
    was there and he could not calm them, till he came out from the Church of St. Nikola.”

@A 1341 | culture | Novgorod
A young prince of Tver is sent to Novgorod “to be taught reading and writing”
“The same winter the young Knyaz Mikhail Olexandrovich came from Tver to Novgorod to the Vladyka, his god-father, to
    be taught reading and writing.”
% under A.D. 1341, in the winter
~ The boy, about eight years old, became Prince Mikhail of Tver, who burned Novgorod's town Torzhok in 1372.

@A 1341 | religion | Novgorod
The Metropolitan visits Novgorod with so many people that feeding them is a burden
“The same winter the Metropolitan Feognast, a Greek by birth, came to Novgorod with many people; the feeding and the
    gifts weighed heavily on the Vladyka and the monasteries.”
% under A.D. 1341, in the winter

@A 1342 | culture | St Sophia, Novgorod
A master from Moscow casts a big bell for St Sophia at Novgorod
“The same year Vladyka Vasili ordered a big bell to be cast for St. Sophia, and brought masters from Moscow, a good
    man named Boris.”

@A 1342 | politics | Pskov
Pskov gives itself to Lithuania and has a son of Algirdas baptized
“The same year the men of Pleskov gave themselves over to Lithuania, renouncing Novgorod, and the Veliki Knyaz. They
    fetched into their midst Knyaz Olgerd from Lithuania, son of Gedimin, with the Lithuanians; they had first turned
    out Olexander Vsevolodits. And Olgerd had his son baptised in the name of Andrei”
~ Andrei became prince of Pskov, and later of Polotsk; he fell on the Vorskla in 1399.

@A 1342 | disaster | Novgorod
After a fire the people of Novgorod dare not sleep in the town and live in fields and boats
“And the people took fright, and dared not dwell in the town, but over the fields, others settled on the
    water-meadows, others along the banks, in boats. And the whole town was to be seen in motion; the people wandered
    about for a week and longer; people endured much harm and loss at the hands of miscreants who fear not God.”

@A 1342 | war | ~Kholmogory
Luka, a boyar of Novgorod, takes the Northern Dvina with a band of adventurers and is killed
“Luka Valfromeyev not listening to Novgorod and the blessing of the Metropolitan and the Vladyka collected a party of
    peasant adventurers and went to the Dvina beyond the Volok, and put up the fort of Orlitsk; and gathering a number
    of the Yem people, he took by assault all the country beyond the Volok and the villages along the Dvina. And at
    the same time his son Ontsifor went off to the Volga, and Luka going out to fight with a party of 200, was killed
    by the people beyond the Volok”
~ Birch-bark letters of his son Ontsifor and of later members of the family have been dug up at Novgorod.

@A 1343 | battle | ~Otepää
Pskov raids Estonia for eight days; in the battle one mayor falls and another runs
“the men of Pleskov ravaged eight days and eight nights, and it happened on lake Ostrechno on the day of the Descent
    of the Holy Spirit, the Nemtsy came upon them and arrayed a force against the men of Pleskov. … And of the men of
    Pleskov, they killed Posadnik Korman, Olufer and other Boyars. … And Posadnik Danila of Pleskov cut off his armour
    and ran.”
% at Pentecost (1 June) 1343
~ The Posadnik was a town's mayor. That spring the Estonians had risen against their German and Danish lords.

@A 1343@1344 | revolt | ~Tallinn
Estonians kill 300 of their lords and then 14,000 of them are killed, as Novgorod heard it
“The Chud people attacked the Boyars of their country in the Kolyvan district and in the Rugodiv district, killing 300
    of them; then the men of Velnevik, with the men of Yurev rose against them and killed fourteen thousand of the
    Chud people, and the rest fled to the Island country”
~ This is the rising of St George's night, 23 April 1343. Kolyvan is Tallinn, Rugodiv Narva, Velnevik Viljandi, and
    the Island country Saaremaa.

@A 1345-11-8 | disaster | Novgorod
Ice carries off the bridge of Novgorod just as the whole assembly has crossed it
“The same year a southerly wind arose, with snow, and drove the ice into the Volkhov, and carried away seven stays,
    the Posadnik had only just had time to cross to the Commercial Side at mid-day, with the whole of the Veche, on
    the day of the Archistrategos Michael.”

@A 1346 | war | ~Shimsk
“He called me a hound”: Algirdas of Lithuania marches on Novgorod over an insult
“The same year the Lithuanian Knyaz Olgerd came with his brother Knyazes and with all the Lithuanian land, and halted
    in the Shelon country at the mouth of the Pshaga river, calling to the men of Novgorod: ‘I wish to meet you; your
    Posadnik Ostafi Dvoryaninits had abused me, he called me a hound.’ And he took Shelon and Luga by assault … And
    the men of Novgorod rode out against him to Luga, and having returned to the town, they summoned a Veche, and
    killed Posadnik Dvoryaninits at the Veche saying: ‘It is owing to thee that they have taken our district.’”

@A 1348 | religion | Novgorod
King Magnus of Sweden offers Novgorod a debate on faith: the loser shall take the winner's
“Magnush, King of the Svei, sent to the men of Novgorod saying: ‘Send your philosophers to a conference, and I will
    send my own philosophers, that they may discuss about faith; they will ascertain whose faith is the better; if
    your faith is the better, then I will go into your faith, but if our faith is the better, you will go into our
    faith’”
~ Novgorod told him to take it up with the Patriarch at Constantinople, from whom it had its faith.

@A 1348-8-6 | battle | Oreshek
King Magnus takes Orekhov on the Neva, keeps ten boyars and lets the others go
“In the meanwhile King Magnush captured the town of Orekhovets on Transfiguration Day, and he seized Avraam and Kuzma
    with eight other Boyars, and let all the others go out of the town, and himself went away from it, leaving a force
    behind in Orekhovets.”

@A 1349-2-24@1348 | battle | Oreshek
Novgorod takes Orekhov back from the Swedes at dawn after a siege of half a year
“on the dawn of Tuesday in Passion Week they took the town by the grace of God … on Tuesday, the day of Commemoration
    of the discovery of the sacred and honourable Head of Ioan the Forerunner, and they slew the Nemtsy and took
    others alive, and set their brothers of Novgorod, Yakov Khotov and Olexander Borisovich in Orekhov.”
~ The day of the Baptist's head is 24 February, in 1349 the Tuesday of the first week of Lent, so “Passion Week” is a
    slip.

@A 1351-3-21@1350 | war | Vyborg
Novgorod burns the town of Vyborg and lays waste the country round it
“and came to the town of Viborg on Monday the 21st day of March, and burned the whole of the town. On the next day the
    Nemtsy came out of the town and the men of Novgorod fell on them, and the Nemtsy fled into the town, and there
    they killed several Nemtsy, and ravaged and burned the district near the town and killed many Nemtsy, both women
    and children, and took others alive”
~ The Swedish prisoners of Orekhov were then exchanged at Dorpat for the boyars whom King Magnus had carried off.

@A 1352-7-3 | epidemic | ~Porkhov
The archbishop of Novgorod blesses plague-stricken Pskov and dies on the way home
“There was a very great plague in Pleskov. … And the Vladyka heard their prayer and went and blessed the people of
    Pleskov, and on his way back to Novgorod going from Pleskov he was seized with a severe illness, and died at the
    Uza river on the 3rd day of July, Tuesday”
~ The Uza is a small river near Porkhov.

@A 1352 | epidemic | Novgorod
Plague at Novgorod: “a man would spit blood and after three days he was dead”
“a countless number of good people died then. These were the symptoms of that death: a man would spit blood and after
    three days he was dead. But this death did not visit Novgorod alone; I believe it passed over the face of all the
    land; and whom ever God commanded, that man died”
% from August 1352 to Easter 1353
~ This was the Black Death. The translation has it begin on “Lady Day”; the Russian text means the Assumption, 15
    August.

@A 1354 | religion | St Sophia, Novgorod
Envoys bring Novgorod's archbishop vestments and a gold seal from Constantinople
“The same year the envoys of Vladyka Moisei of Novgorod returned from Tsargrad and brought with them vestments
    ornamented with crosses and documents, with bestowal of great favour from the Tsar and from the Patriarch, and a
    gold seal. Ivan Kantakuzin was then the Greek Tsar”
~ The emperor John VI Kantakouzenos resigned in December of that year.

@A 1359 | religion | St Sophia, Novgorod
Novgorod asks its old archbishop for a successor; he says choose, and the town draws lots
“‘Choose a man for yourselves, whomever God gives you.’ And having deliberated much, the Posadnik and the Tysyatski,
    and all Novgorod and the Igumens and priests decided not to make choice of any man for themselves but decided to
    take advice from God … and they placed three lots on the altar in St. Sophia, declaring: ‘Whomsoever God and St.
    Sophia, the Wisdom of God may desire, to have as servant at his altar, his lot will he leave on His altar.’”
~ The lot of the monk Alexei stayed on the altar.

@A 1359 | revolt | Novgorod
Two sides of Novgorod face each other in arms for three days until an old archbishop speaks
“And they stood opposite to each other for three days, for the Slavno men had dismantled the bridge. And Vladyka
    Moisei came out from the monastery taking with him Olexei, and the Archimandrite and the Igumens, and blessed
    them, saying: ‘My children, do not cause strife among yourselves, exultation to the pagans, and devastation to the
    sacred churches and this place; engage not in battle.’ And they accepted his word, and dispersed”

@A 1360 | epidemic | Pskov
Plague at Pskov is said to end when the archbishop walks round the town with crosses
“The same year there was a great plague in Pleskov, and the men of Pleskov sent envoys to the Vladyka with prayer and
    beating of the forehead … And the Vladyka went and blessed them; and went round the town of Pskov with crosses and
    performed three liturgies and returned to Novgorod; and thenceforward the men of Pleskov were better deserving of
    God's mercy, and the plague ceased.”

@A 1360 | disaster | Priozersk
The Karelian town of Novgorod burns, and its people keep “only their souls”
“The same year the Korel town was burnt unexpectedly, and much harm was done to life and property; and the people of
    the town had only their souls left.”

@A 1360-11-23 | other | Novgorod
The moon stands in a clear sky over Novgorod “as if covered with a dark covering”
“The same year, in Philip's Fast, there was a sign in the moon; it appeared in the clear sky as if covered with a dark
    covering.”
~ The chronicle gives no day. Philip's Fast begins on 15 November, and by our reckoning the moon was wholly eclipsed
    soon after rising on the 23rd.

@A 1361@1360 | other | Novgorod
“A fiery dawn” climbs the sky over Novgorod in Lent, perhaps northern lights
“That spring, during Lent [it was] as though a fiery dawn appeared from the east ascending over the sky.”
% under A.D. 1360, in Lent

@A 1366 | violence | ~Nizhny Novgorod
Young men of Novgorod raid the Volga without leave and rob the merchants of Moscow
“Young men with the captains Esif Valfromiyevich, Vasili Fedorovich and Olexander Obakunovich, went off to the Volga
    without the word of Novgorod. … the Veliki Knyaz Dmitri Ivanovich was angry and broke off peace with the men of
    Novgorod saying thus: ‘Why did you go to the Volga and rob many of my merchants?’”
~ Such river pirates were called ushkuiniki after their boats. Other chronicles tell of merchants robbed at Nizhny
    Novgorod.

@A 1367 | war | Pskov
Germans ford the river and burn the town round the fort of Pskov while its leaders are away
“a force of Nemtsy and men of Velnev came and ravaged about Izborsk, all the Pleskov district as far as the Great
    river, and having forded the Great river they came to the town of Pleskov and burned the town around the fort and
    did much damage, and then retired, suffering no harm, because neither Knyaz Alexander nor the Posadnik Lenti, nor
    any other good men were in the town at that time”

@A 1368-5-12 | disaster | Novgorod
Fire takes the whole citadel of Novgorod and harms St Sophia
“On May 12, the day of the Holy Martyr Epifani, there was a bad fire in Novgorod; the whole Detinets-gorod was burnt,
    also the Vladyka's Court, and the Church of St. Sophia was partially burnt, and of the Nerev quarter half the
    streets up to Danislav Street, and all the Carpenters' quarter”

@A 1372 | war | Torzhok
Mikhail of Tver burns Torzhok, and “five pits” are filled with the dead
“And Knyaz Mikhail came with a force to Torzhok, and burned the whole town, and the Christians suffered great
    distress: some were burnt with fire in their houses with their property, others took refuge in St. Saviour's, and
    were there suffocated … And they filled five pits with dead bodies of the killed, drowned and burnt; and others
    were burnt so that nothing was left, and others drowned without being heard of, and floated down the river
    Tvertsa.”
~ Mikhail had learned to read and write at Novgorod as a boy.

@A 1373 | disaster | Novgorod
The Volkhov flows backwards for seven days at Novgorod
“The same year the Volkhov flowed back for seven days.”
~ It did so again in 1376. When rivers below the town are in flood, they can press the Volkhov back towards Lake
    Ilmen.

@A 1375-7-29 | other | Novgorod
The sun rises eclipsed over Novgorod on a Sunday
“There was a sign in the sun on the 29th day of July, a Sunday, the day of the holy Martyr Kalinnik.”

@A 1375 | war | Tver
Dmitri of Moscow besieges Tver with the forces of all the princes, and Tver gives in
“The same year the Veliki Knyaz Dmitri Ivanovich with all the Knyazes and with all the forces of Russia went against
    Knyaz Mikhail of Tver; and they stood near Tver four weeks and occupied the whole district, burned the town and
    took away to different parts a very great many captives; and they had raised stockades around the town of Tver,
    and thrown two bridges across the Volga.”
~ Novgorod's men came to help within three days. Mikhail had burned their town Torzhok in 1372.

@A 1376 | religion | Novgorod
Churchmen from Mount Sinai and Jerusalem come to Novgorod to ask for alms
“The same spring the Metropolitan Mark from the Holy Mother of God, from Mount Sinai, arrived in Novgorod, seeking
    charity. After a while the Archimandrite Vnifanti from St. Michael came from Jerusalem also asking for charity.”

@A 1380-9-8 | battle | Kulikovo Field
Kulikovo as Novgorod told it: Moscow's raw men take fright and some run, but the rest win
“the Moscovites, of whom many were inexperienced, were frightened and in despair of their lives at sight of the great
    numbers of Tartars, others turned to flight … And both forces immediately met, and there was a fierce battle for a
    long time, and God terrified the sons of Hagar with an invisible might, and they turned their shoulders to wounds,
    and they were routed by the Christians”

@A 1382 | battle | Moscow
Tokhtamysh burns Moscow, and Dmitri, the victor of Kulikovo, withdraws with his family
“he took Moscow town and burned it; also Pereyaslavl, Kolomno, Serpukhov, Dmitrov, Volodimir and Yurev. And the Veliki
    Knyaz seeing the enormous number of godless Tartars did not take stand against them; but retired to Kostroma with
    his wife and children”

@A 1382 | disaster | Novgorod market side
A new stone church at Novgorod is consecrated and crumbles to pieces a few days later
“The same year they completed the stone Church of St. Dmitri in Slavkov Street, and Vladyka Alexei consecrated it with
    the Igumens and priests and the choir of St. Sophia; and in a few days it crumbled to pieces.”

@A 1384 | revolt | Novgorod
Two armed assemblies break up the bridge of Novgorod in a quarrel over a Lithuanian prince
“And the Slavno people sided with the Knyaz and they held a Veche in Yaroslav's Court, while another Veche met at St.
    Sophia; and both were in arms as for battle, and they dismantled the great bridge; but God and St. Sophia
    preserved us from civil war.”
~ Orekhov and the Karelian town had complained of Prince Patrikas, Narimantas's son. He lost them and got two other
    towns.

@A 1384 | disaster | Novgorod
Darkness lies over Novgorod for days, and birds fall to the ground and into the water
“The same year there was a darkness for many days and nights, and birds could not see whither to fly, and kept falling
    to the ground and into the water, and people dared not go on the lakes or on the rivers; and there was grief and
    trouble amongst Christians.”
~ It was perhaps the smoke of burning woods and bogs, as in 1430.

@A 1385 | disaster | Pskov
All Pskov burns down but the church of the Trinity
“The town of Pskov was entirely burnt down; the church of the Holy Trinity was alone preserved by God.”

@A 1385-6-14 | disaster | Novgorod market side
The whole market side of Novgorod burns with seventy people, and one church is spared
“the whole of the Commercial Side of Novgorod was burnt down and all the churches, God preserved only that of the Holy
    Mother of God in the Mikhalitsa [Street], through the prayers of the Holy Mother of God. And seventy persons were
    burnt; for the fire was very fierce.”

@A 1386-1-1@1385 | other | Novgorod
The sun is darkened over Novgorod on St Basil's day
“In the winter of the same year, on January 1, there was a sign in the sun, on the day of the Holy Father Vasili.”
~ By our reckoning the moon hid more than four fifths of the sun.

@A 1386 | war | Novgorod
Dmitri of Moscow marches on Novgorod for its river pirates and takes 8,000 roubles
“The same winter the Veliki Knyaz Dmitri came to Novgorod with an army and with his brother Knyaz Volodimir, being
    angered against Novgorod on account of the Volga men. … for the guilty, for the Volga men the Veliki Knyaz took
    8,000 roubles from Novgorod.”
% under A.D. 1386, in the winter

@A 1387 | founding | Porkhov
Novgorod builds the fortress of Porkhov in stone
“The same year Vladyka Alexei blessed all Novgorod to build up a town of stone at Porkhov; and the men of Novgorod
    sent Ivan Fedorovich and Fatian Esifovich, and they built the town of Porkhov in stone.”
~ Its walls and towers still stand.

@A 1388-10-26 | disaster | Novgorod
Ice breaks the great bridge of Novgorod, and three quarters rise against the mayor
“The same autumn at midnight of October 26, a southerly wind arose and drove the ice from the lake into the Volkhov,
    which broke away nine stays of the great bridge. … three of the quarters of the St. Sophia side rose against
    Posadnik Esif Zakharinich, and summoning a Veche at St. Sophia, they went like a large army, every one armed, to
    his dwelling, and took his house and demolished his rooms.”
~ The other bank took the mayor's side, and there was no peace for two weeks.

@A 1389 | epidemic | Pskov
A plague that swells the glands is at Pskov in spring
“And in that spring there was a great plague in Pskov, the symptoms being in the glands. Vladyka Ivan went in the same
    spring to Pskov, and through his prayers the plague ceased in Pskov”

@A 1390 | epidemic | Novgorod
Plague at Novgorod: a swelling, three days, death; and a church put up “in a single day”
“And this was the symptom in people: a swelling would appear, and having lived three days [the man] would die. Then
    they erected a church to St. Afanasi in a single day, and Vladyka Ioan, Vladyka of Novgorod, consecrated it”
~ A church built and hallowed in one day was a vow against plague.

@A 1391-6-5 | disaster | Novgorod
Two fires in June burn Novgorod on both banks and kill fourteen people
“There was a fire, and it went from Borkova Street up to the [stream] Gzen, and on the other side of the river from
    Mikitin Street to Rodokovitsi [street]; eight wooden churches were completely and three stone churches partially
    burnt, and fourteen men, women and children perished on June 5, the day of the holy Martyr Dorofei. On the 21st of
    the same month, the day of the holy Martyr Ulyan, a fire broke out in Prussian Street”

@A 1391 | treaty | Novgorod market side
The Hanseatic towns make peace with Novgorod and rebuild their court after seven years
“the envoys of the Nemtsy came from over sea from the town of Lubek, from the Goth coast, from Riga, Yurev, Kolyvan,
    and from many other towns; then they took peace with the Nemtsy. The same winter the same envoys of the Nemtsy
    came to Novgorod, and took their merchandise; and kissed the Cross, and began to build their court anew, because
    for seven years there had been no stable peace.”
% under A.D. 1391, in the winter
~ The talks were held at Izborsk in the autumn. The peace is named after Johann Niebur, envoy of Lübeck.

@A 1392 | violence | ~Oreshek
Pirates from over the sea rob the villages of the Neva almost up to Orekhov
“The same year some Nemtsy pirates came from over sea into the Neva, taking the villages on both sides of the river to
    within five versts of the town of Oreshek. And Knyaz Simeon with the townsmen coming upon them, killed some and
    scattered others and brought captive interpreters to Novgorod”
~ A verst is about a kilometre.

@A 1393 | war | Torzhok
Moscow and Novgorod take each other's towns over who shall judge the church of Novgorod
“the Veliki Knyaz took from Novgorod the neighbouring town of Torzhok and its districts, Volok-Lamsk, and Vologda, and
    ravaged many districts. And the men of Novgorod took the town of Ustyug, Ustyuzhna, and many other districts from
    the Veliki Knyaz, and there was much bloodshed at that time on both sides.”
~ Novgorod had sworn not to let itself be summoned before the Metropolitan at Moscow.

@A 1395 | battle | Kingisepp
Swedes come up to Novgorod's new fort of Yam and are chased away
“Nemtsy Svea came to the new town of Yam and retired; and Knyaz Kostyantin with the townsmen killed some of them; the
    rest took to flight.”
~ Yam, now Kingisepp, was built in stone in 1384.

@A 1396 | war | ~Kurkijoki
Swedes raid the Karelian villages by Lake Ladoga and burn a church
“the Nemtsy came to the Korel country, and ravaged the Kyur and the Kyulola villages, and burned the church; and Knyaz
    Kostyantin pursued them with the Korel people and captured the native interpreters and sent them to Novgorod.”
~ Kyur is Kurkijoki.

@A 1396 | religion | Novgorod
Wine seems to flow from an icon at Novgorod
“There was a sign from the image of the Holy Sovereign Lady in St. Eupati's in Shcherkova Street: wine appeared to
    flow from the ikon.”

@A 1397 | politics | ~Kholmogory
Moscow talks the people of the Northern Dvina into leaving Novgorod
“‘That you should give allegiance to the Veliki Knyaz and leave Novgorod; and the Veliki Knyaz will defend you against
    Novgorod and will stand up for you.’ And the men of the Dvina, Ivan Mikitin, the Boyars of the Dvina, and all the
    people of the Dvina gave their allegiance to the Veliki Knyaz and kissed the Cross to the Veliki Knyaz”
~ To kiss the cross was to swear.

@A 1398 | battle | ~Kholmogory
Novgorod wins back the Northern Dvina and fines it 2,000 roubles and 3,000 horses
“and coming to Orlets town they stood before it four weeks, and set up battering rams, and invested the town, and
    began to batter with them. And the Dvina men came from out of the town and began to beat with their foreheads with
    lamentation … and from the people of the Dvina, for their defection and their fault, the Voyevodas and all the
    soldiers of Novgorod took 2,000 roubles, and 3,000 horses”
~ Orlets was a stone fort a little above Kholmogory. The leader of the revolt, Ivan Mikitin, was thrown from the
    bridge at Novgorod.

@A 1399 | disaster | Novgorod market side
Fire “with a hurricane” burns the market side of Novgorod and twenty-two stone churches
“the Carpenters' quarter was burnt up to the Fedor stream; and the whole Slavno quarter was burnt, and twenty-two
    stone churches were partially burnt … and how many persons were burnt God knows, and some were drowned in the
    Volkhov … So fierce was the fire, with a hurricane, that it swept burning over the water.”

@A 1399-8-5 | battle | ~Vorskla
Vytautas of Lithuania will not give up the fugitive Tokhtamysh and is crushed on the Vorskla
“‘Deliver to me our fugitive Tsar Takhtomysh; and whatsoever he may have about him, that is thine.’ And Knyaz Vitovt
    having heard this replied to the Tsar's envoy: ‘I will not deliver up Tsar Takhtomysh; but I wish to meet the
    Tsar.’ … there was such a fierce battle as had never been between Lithuania and the Tartars.”
~ The chronicle has 5 August; other sources have 12 August, the date now used.

@A 1399-10-29 | other | Novgorod
“The form of a scythe”: a great eclipse leaves a crescent of the sun over Novgorod
“The same autumn there was a darkening of the sun; and there was darkness, and the sun disappeared, and the form of a
    scythe appeared in the sky, and then the sun appeared emitting blood-red rays with smoke, in the month of October,
    on the day of the holy Martyr Anastasia.”

@A 1401-6-29 | war | ~Kholmogory
Anfal, a turncoat of the Northern Dvina, seizes it for Moscow and hangs Novgorod's people
“Anfal Mikitin and Gerasim Rostriga with a force of the Veliki Knyaz came against the Dvina beyond the Volok; and took
    all the Dvina country by assault by surprise, on St. Peter's Day, hanged some of the Christians and slew others,
    and took their cattle and their belongings.”
~ Both had led the defection of 1397; Anfal had escaped on the way to his trial at Novgorod.

@A 1402 | other | Novgorod
A comet with a bright tail stands in the west all through March
“There was a sign in the sky, a tailed star, having a bright ray in the west, which lasted all the month of March.”
% in March 1402
~ All Europe saw this comet, for a time even by day.

@A 1403-8-16 | disaster | Novgorod market side
Fire burns the market side of Novgorod but spares the prince's quay and the Gotland merchants
“the entire Slavno quarter, and fifteen stone churches were partially burnt; the fire occurred on August 16, the Day
    of the Holy Effigy; but the Knyaz quay and the Gothic Court did not catch fire.”
~ The Gothic Court was the yard of the merchants of Gotland.

@A 1406 | disaster | Pskov
Pskov burns down but for its citadel and Dovmont's wall
“The town of Pskov was burnt down on the Day of the [Descent of the] Holy Ghost; only Dovmont's wall and the Krom did
    not burn.”
% at Pentecost (30 May) 1406

@A 1406 | battle | ~Vastseliina
Pskov's men beat the Germans near Neuhausen and chase them for fifteen versts
“The same winter the men of Pskov went to ravage the country of the Nemtsy under the leadership of Knyaz Danilo
    Alexandrovich, lieutenant of the Veliki Knyaz, and the Nemtsy met them beyond Novogrodek. And they fought there,
    and God helped Knyaz Danilo and the men of Pskov against the pagan Nemtsy, and they pursued them fighting fifteen
    versts”
% under A.D. 1406, in the winter
~ Novogrodek, Neuhausen in German, is Vastseliina in Estonia.

@A 1407-6-6 | disaster | St Sophia, Novgorod
Fire burns out St Sophia at Novgorod and harms eighteen more churches
“On the 6th day of June a great calamity befell: the Nerev quarter was burnt as far as the town wall, and St. Sophia
    was entirely burnt, and the Vladyka's Court and Lyudgoshcha Street, and twelve churches of stone were partially
    burnt and six of wood were burnt down.”

@A 1407 | battle | Kamno
Three mayors of Pskov fall in a battle with the Germans near the town
“The Nemtsy entered the Pskov country and camped at Komen, short of Pskov. And the men of Pskov coming out of the town
    attacked them, but the Nemtsy defeated the men of Pskov and killed three Posadniks of Pskov: Ephrem Kortats,
    Elentei Lubka, Penkrat, and many others fell on both sides.”
~ We take Komen for the village of Kamno west of Pskov, where other accounts have the battle; the translators thought
    of a town called Kamen.

@A 1408-11-23 | war | Moscow
Edigei camps before Moscow, takes 3,000 roubles and has people cut down “like grass”
“Edegei, father-in-law of Shadebeg the Tartar Tsar, went with a great force to war against Moscow on November 23 … And
    they ravaged as far as Klin, to the boundaries of Tver, cutting down Christians all the time like grass; and took
    from the town of Moscow a ransom of three thousand roubles; and on leaving the Russian Land they took the town of
    Ryazan.”

@A 1409-11-30 | religion | Novgorod
Monks near Novgorod hear a noise in the dome of their church for two days and two nights
“on the 30th day of November, the Day of the Holy Apostle Andrew, there was a terrifying wonder in the Church of St.
    Mikhail at Skovorodka: there was a noise in the dome; and the priests and monks of St. Mikhail heard this noise
    for two days and two nights.”
= on the 30th day of November, the Day of the Holy Apostle Andrew, there was a terrifying wonder in the Church
= the priests and monks of St. Mikhail heard this noise for two days and two nights

@A 1410 | war | Vladimir
A dispossessed prince sacks Vladimir, and Tatars strip the gold-topped cathedral
“The same year Knyaz Danilei Borisovich, whose old patrimony was Nizhni Novgorod, seized the capital city of
    Volodimir, taking its people captive, and burning it; and the Tartars stripped the gold-topped Church of the Holy
    Mother of God.”
~ Moscow had taken Nizhny Novgorod from his family in 1392.

@A 1410 | economy | Novgorod
Novgorod gives up its old fur money, the kunas, for Lithuanian and Swedish coin
“The same year the men of Novgorod began to trade among themselves in lopatses and Lithuanian groshes and Nemetski
    artugs, doing away with kunas”
= The same year the men of Novgorod began to trade among
= Lithuanian groshes and Nemetski artugs, doing away with kunas
~ Kunas were squirrel skins, say the translators, though the word means a marten; lopatses were the skins of
    squirrels' foreheads, and the artug was a Swedish copper coin.

@A 1411-3-26 | war | Vyborg
Swedes take a Karelian fort of Novgorod, which burns the outwork of Vyborg in return
“The Svei having come to make war took the Novgorod town of Tiversk; the men of Novgorod went quickly against the Svei
    only three days after this news … and killed many Svei and captured others, and took and burned an outwork of
    Viborg on March 26 … And the Nemtsy at Viborg killed only one man: Paul of Nutna Street.”

@A 1411 | war | ~Kholmogory
Novgorod's mayor on the Dvina leads a raid on the Norwegians of the far north
“By order from Novgorod the Posadnik of the Dvina, Voyevoda Yakov Stepanovits went from the country beyond the Volok
    to make war against the Murman people, and ravaged their country.”
~ Murman was the Russian name for the Norwegians and their coast.

@A 1412 | politics | Novgorod
Poland and Lithuania break with Novgorod for calling them pagans and sheltering their enemy
“your people have upbraided us, dishonoured us, and put us to shame, calling us pagans; and above all, you have
    received our enemy Fedor, the son of Yuri Svyatoslavich. … And Knyaz Fedor said to the men of Novgorod: ‘Do not be
    at enmity with Vitovt on my account’; and he went off to the Nemtsy.”
% under A.D. 1412, on 2 January
~ The challenge came from King Jagiełło, Vytautas and Lengvenis. In our years it may be January 1412 or 1413. Fedor
    was a prince of Smolensk, which Vytautas had taken.

@A 1415-6-7 | other | Novgorod
The sun is almost wholly covered over Novgorod
“there was a sign in the sun on June 7.”
= there was a sign in the sun on June 7. Posadnik Fedosi Obakunovich died
~ By our reckoning the moon hid nineteen twentieths of the sun.

@A 1417 | war | ~Kholmogory
Raiders from Vyatka burn Kholmogory by surprise; Novgorod's men chase them and rob Ustyug
“went from Vyatka secretly in boats to the country beyond the Volok; they ravaged Borok, a district of the sons of
    Ivan Vasilievich, and also took and burnt the districts of Yemtsa and Kolmogory … with men from the country beyond
    the Volok pursued the robbers and pillaged Ustyug.”

@A 1417 | epidemic | Novgorod
Plague strikes at Novgorod “as if with a lance”, and many houses stand closed and empty
“the deaths increased so in towns and villages that the living had barely time to make the dead tidy for burial; so
    many died every day, that they had not time to bury them; and many houses were closed unoccupied. First of all it
    would hit one as if with a lance, choking, and then a swelling would appear, or spitting of blood with shivering,
    and fire would burn one in all the joints of the body”
~ It lasted from summer into winter and reached Ladoga, Russa, Porkhov, Pskov, Tver, Dmitrov and Torzhok.

@A 1417 | religion | Novgorod
In the plague Novgorod drags logs from the forest and builds a church in one day
“the Christians on horseback and afoot drew logs from the forest and built a church to St. Anastasia which was
    consecrated the same day by the Vladyka Simeon who performed a holy liturgy … And the people of Novi-torg put up a
    church to St. Afanasi likewise in a single day”

@A 1418 | violence | Novgorod
A crowd throws a boyar from Novgorod's bridge; a fisherman saves him and loses his house
“they led him from the Veche and hurled him from the bridge. And a certain man of the people, Lichko's son, wishing
    him well, caught him up into his boat; but the people, enraged against that fisherman, plundered his house.”
% in April 1418
~ One Stepanko had seized the boyar and cried out to the people for help against “this miscreant”.

@A 1418 | revolt | Novgorod
The archbishop walks onto the bridge between two armed crowds and ends Novgorod's civil war
“the whole town trembled at this terrible storm and great rebellion and a dread fell on the people on both sides. …
    And on reaching the middle of the bridge the prelate raised the life-giving Cross and began to bless both sides.
    And those who looked at the honourable Cross wept. … and there was peace in the town.”
~ It had begun when the boyar thrown from the bridge took his revenge, and the people sacked the boyars' houses.

@A 1419-4-9 | disaster | Novgorod
Lightning strikes churches at evening service in Novgorod: people are killed, deaf and dumb
“the water from the springs ran like a strong river; lightning flashed, and there was terrible thunder, and it killed
    the watchman Andrei in the Church of the Holy Mother of God by the town gates; the chain of the candelabra from
    the ceiling of the cupola was all torn … but below the churches in the gateway two men were killed, others fell
    down as dead, and others were struck deaf; some lost their legs, and others were struck dumb”
= the water from the springs ran like a strong river
= there was terrible thunder, and it killed the watchman Andrei in the Church of the Holy Mother of God
= but below the churches in the gateway two men were killed, others fell down as dead
= deaf; some lost their legs, and others were struck dumb
~ 9 April was Palm Sunday.

@A 1419-5-1 | disaster | Novgorod market side
Fire burns two quarters and twenty-four churches of Novgorod
“On May 1 the Slavno and Carpenters' quarters as far as the Fedor stream were burnt down; twenty-four churches were
    burnt … a large quantity of the property of the Christians was burnt, and many people were drowned in the Volkhov
    and many were burnt.”

@A 1419 | war | ~Nyonoksa
Five hundred Norwegians raid the White Sea coast, burn three churches and lose two boats
“The same year the Murman people to the number of 500 men coming in vessels and boats made war on the Korel villages
    in [the district of] Arzuga and on the villages of the country beyond the Volok … they burned three churches and
    slew Christians and monks. But the men from beyond the Volok destroyed two boats of the Murman people; the others
    escaped out to sea.”

@A 1420 | economy | Novgorod
Novgorod begins to trade in its own silver coin and sells the Swedish coin to the Germans
“The men of Novgorod began to trade with silver coins, and sold the artugs to the Nemtsy, having traded with them nine
    years.”

@A 1420 | treaty | ~Narva
Novgorod and the Livonian Order make “perpetual peace” on the river Narova
“And they met the Master at Narova and took perpetual peace on the old terms, as it was under the Veliki Knyaz
    Alexander Yaroslavich.”
~ That is Alexander Nevsky, 180 years before.

@A 1421 | disaster | Novgorod
A flood takes the great bridge of Novgorod, and services are held on raised platforms
“The same year the water was big in the Volkhov; and washed away the great bridge, also the Neredich and the Zhilotug
    bridges. … service in the churches was performed only on raised platforms, and in the different quarters it washed
    away dwellings with all their stores; and it was so great that it poured out through the town gates”

@A 1421-5-19 | disaster | Novgorod
“Purple rain” with stones and hail falls on Novgorod in a night of thunder
“there was a great storm by night in the skies; clouds came up from the south, and in the north thunder and fiery
    lightning came from the skies with frightful noise, and purple rain fell with stones and hail.”

@A 1422@1421 | epidemic | Novgorod
Two years of famine and plague fill three public graves at Novgorod
“During these two years there were great famine and plague, and three public graves were filled with the dead, one
    behind the altar in St. Sophia and two by the Nativity in the field.”
% under A.D. 1421, for that year and the next

@A 1424 | economy | Pskov
Pskov strikes its own money, and coin comes into use in all the Russian lands
“The same year they minted money in Pskov, and began to trade with coin throughout all the Russian Land.”

@A 1424 | epidemic | Novgorod
Plague with swellings and spitting of blood is at Novgorod and in Karelia
“There was a plague in the Korel Land. The same year there was a plague with glands and with spitting of blood in
    Novgorod.”

@A 1425 | war | Veliky Ustyug
Novgorod marches on Ustyug and makes it pay for a raid in squirrel skins and sables
“The same year the people of Ustyug ravaged the country beyond the Volok, and the men of Novgorod went to war against
    them to Ustyug and took a ransom on that place of fifty squirrel skins and six forties of sable.”
~ Fifty skins would be next to nothing beside 240 sables; the number was surely much larger, perhaps fifty thousand.

@A 1428 | war | Porkhov
Vytautas of Lithuania comes to Porkhov with an army and leaves with 11,000 in silver
“Knyaz Vitovt came to Porkhov with an armed force and the men of Porkhov agreed [to pay] for themselves 5,000 of
    silver; and then Vladyka Eufemi went to Porkhov with Novgorod envoys and paid Vitovt another 5,000 of silver and a
    sixth thousand for captives.”

@A 1430 | disaster | ~Novgorod
Soil and forests burn round Novgorod, and the smoke kills birds and fish
“The same autumn the water was exceeding low; the soil and the forests burned, and very much smoke, some times people
    could not see each other, and fishes and birds died from that smoke; the fish stank of the smoke, for two years.”

@A 1433 | culture | Novgorod
Masters from over the sea build Novgorod's archbishop a palace with thirty doors
“The same year the most reverend Vladyka-elect Eufemi built himself a house in his court and it had thirty doors; and
    Nemetski masters from oversea made it with masters of Novgorod.”
~ This is the Palace of Facets, still standing in the citadel.

@A 1435 | disaster | Novgorod
A new church of the archbishop of Novgorod collapses the moment its builders leave
“In that autumn they completed that church; but the masters only just left the church and in that instant it
    collapsed.”

@A 1436 | violence | Moscow
Vasily II of Moscow has his cousin and rival Vasily blinded
“Knyaz Vasili Yurievich was blinded by Knyaz Vasili Vasilievich in Moscow.”
~ The blinded prince was from then on called Vasily the Squint. Vasily II was blinded in his turn in 1446.

@A 1436 | invention | Novgorod
A clock that strikes is put up over the archbishop's palace at Novgorod
“The same year Vladyka Eufemi, Vladyka of Novgorod, again finished the Church of St. Ioan Zlatoust and he put up a
    sounding clock over his palace.”

@A 1436 | disaster | Novgorod
Frost takes the crops of all Novgorod's land, and ice seven piers of its bridge
“The same autumn by God's sufferance a frost struck the crops during harvest throughout the entire Novgorod province;
    and in the same autumn the water was big, and on a frosty night the ice carried away seven stays of the great
    bridge”

@A 1437 | disaster | Novgorod
The spring flood undermines the citadel of Novgorod, and wall and belfry fall
“The same spring the water washed away the wall of the Detinets and the earth from the wall slipped down and the stone
    wall fell together with the belfry [undermined] by the Volkhov.”
= the water washed away the wall of the Detinets and the earth from the wall slipped down and the stone wall fell

@A 1437-10-9 | religion | Novgorod
Metropolitan Isidore, on his way to the council of Ferrara and Florence, is at Novgorod
“That autumn on October 9 the Metropolitan Sidor the Greek arrived from Moscow in Novgorod; and the Vladyka, and the
    Posadniks and the Boyars and the merchants and all Great Novgorod honoured him; and in the winter the Metropolitan
    went to Pskov on his way to Tsargrad.”
~ The chronicle has him travel to Constantinople; he went by Riga and Germany to Italy, where he signed the union with
    Rome in 1439.

@A 1439 | religion | St Sophia, Novgorod
Novgorod finds the body of the archbishop under whom it had beaten off Suzdal
“The same year the body of the Vladyka Ioan was found, in whose time the men of Suzdal had been before Novgorod.”
~ That was in 1170. He is venerated as St John of Novgorod.

@A 1441 | treaty | Demyansk
Vasily II lays waste Novgorod's lands and is bought off with 8,000 roubles
“In the winter the Veliki Knyaz Vasili Vasilievich of Moscow turned his wrath on Novgorod the Great; he sent a
    declaration of war and ravaged many Novgorod districts. And the men of Novgorod sent out Vladyka Eufemi with
    Boyars and men of property who fell in with him in Dereva near the town of Demyan, and concluded peace with him on
    the old terms, and gave him 8,000 roubles.”

@A 1441@1442 | religion | Moscow
Isidore names the pope in the service at Moscow; the Grand Prince does not “wish to hear it”
“hearing him in the service cite the Pope of Rome and not the Patriarch of Tsargrad, and many other things not
    according to the custom of the Russian Land, the Veliki Knyaz said: ‘Under our brethren, the Veliki Knyazes of the
    Russian Land, this has never been, and I do not wish to hear it.’ And he ordered the Metropolitan to live in a
    monastery and ordered warders to guard him; but he escaped to Tver and thence to Lithuania.”
~ He had come back from the council of Florence in March 1441. From 1448 the Russian bishops chose their head without
    Constantinople.

@A 1442-5-11 | violence | Novgorod
After three great fires men of Novgorod burn or drown those they take for fire-raisers
“some people in their distress at those great conflagrations seized some men, saying to them in the confusion of their
    fury: ‘Ye walk secretly and do not show yourselves to men and set fire to the town and destroy people.’ And some
    of them they burned, and others they cast from the bridge. But God knows, who tests the hearts of men, whether
    that is true that was said.”
% after the fires of 4 and 11 May 1442 and a third soon after

@A 1444 | battle | Kingisepp
The Livonian Order's guns fire on Novgorod's fort of Yam for five days in vain
“The same year the Nemtsy with the Master and all his forces came to Yam town and bombarded it with guns for five
    days; they also plundered and burnt the Vod lands and those along the Izhera and the Neva.”

@A 1444 | disaster | Novgorod
Horses die in such numbers that Novgorod's army turns back from the Narova
“at that very time the horses began to die in great numbers in the town and in the districts, so the men of Novgorod
    returned and did not go beyond the Narova.”

@A 1445 | disaster | Novgorod
After ten years of dear bread people at Novgorod sell themselves to traders for food
“Bread was dear in Novgorod, and not only this year but during ten whole years … only crying and sobbing were to be
    heard in the streets and market place, and many people fell down dead from hunger, children before their parents,
    fathers and mothers before their children; and many dispersed, some to Lithuania, others passed over to Latinism,
    and others to the Besermeny and to the Jews, giving themselves to the traders for bread.”
~ The Besermeny are Muslims.

@A 1445 | politics | Novgorod
“No grace in us, nor justice”: a chronicler judges the rulers of Novgorod
“At the same time there was no law or justice in Novgorod; calumniators arose and turned obligations and accounts and
    oaths to falsehood; and began to rob in the town and in the villages and districts … There was much confiscation,
    frequent demands for money, throughout the districts, with weeping and anguish and with outcries and curses on all
    sides against our seniors and our town: because there was no grace in us, nor justice.”

@A 1445 | battle | ~Beryozovo
The Yugra promise tribute, then storm the fort of Novgorod's raiders and kill over eighty
“And the Yugra people succeeded in deceiving them, saying thus: ‘We will pay you tribute, and we will count our
    numbers and show you our camps, settlements and islands and natural boundaries.’ At the same time they collected
    and attacked Vasili's fortress, killing many good men, Boyars' sons, and eighty other brave men.”
~ Three thousand men had gone out from the Dvina and taken captives with wives and children. The Yugra are the Khanty
    and Mansi of the Urals and the lower Ob; the place is not named.

@A 1445 | battle | Nyonoksa
Norwegians raid Nyonoksa; the Dvina men kill their leaders and send forty men to Novgorod
“The same year the Murman Svei came in force by surprise to the Dvina beyond the Volok, to Nenoksa, plundering and
    burning, killing people and making many captives. And the people of the Dvina having heard, came up quickly, slew
    some and sent about forty to Novgorod, putting to death their Voyevodas Ivor and Peter and a third one; a few
    others jumping into their boats escaped.”

@A 1445-4-21 | disaster | Suzdal
Tombs burn inside the cathedral of Suzdal, and the next day it collapses
“on April 20, the eve of the Wednesday of the fourth week after Easter, in the presence of the Veliki Knyaz Vasili
    Vasilievich and of Avram, Bishop of Suzdal: the tombs of the Saints began suddenly to burn inside and to fall to
    pieces; and on the morrow, the very day of middle term, the Cathedral Church of the Holy Mother of God collapsed.”
% on 20 and 21 April 1445

@A 1445 | disaster | Moscow
Moscow, full of people fleeing from the Tatars, burns inside its walls with 700 of them
“six days afterwards, when from all sides the remainder of the people had hastened into Moscow with all their
    possessions, the inside of the town of Moscow took fire: and was entirely burnt, and about seven hundred
    Christians perished and all the property was burnt, and the cupola of the Cathedral Church of St. Mikhail fell in”
% in July 1445
~ The Tatars had beaten and captured Vasily II near Suzdal on 7 July.

@A 1445-8-22 | war | Torzhok
Boris of Tver empties Torzhok and carts off forty loads of goods
“on August 22, Knyaz Boris of Tver sent his Voyevodas against Torzhok, and drove out the remainder of the people to
    rob them, others he destroyed, and from others he exacted ransom. He took away to Tver forty cartloads of goods
    and belongings of people of Moscow, of Novgorod and of Novi-torg; other cartloads of goods were lost in the
    river.”

@A 1445@1446 | politics | ~Kurmysh
The khan lets Vasily II go for 200,000 roubles “and what else, God knows, and they”
“Tsar Mahmed let the Veliki Knyaz Vasili return to the Russian Land, taking a ransom of two hundred thousand roubles;
    and what else, God knows, and they.”
~ He was set free in October 1445, by other accounts at Kurmysh on the Sura.

@A 1446-1-3 | disaster | ~Novgorod
A January cloudburst by Novgorod leaves wheat and rye in fields and woods, to general wonder
“on January 3, there were heavy clouds with rain, and wheat and rye and corn were beaten down altogether, both in the
    fields, and in the forests, all round the town for five versts from the Volkhovets [river], and as far as the Msta
    river, for fifteen versts. The people bore into the town whatever they could gather up; and the townspeople
    collected to see this curious marvel, whence and how it came.”
~ The translators think of beaten-down winter crops. But no corn stands in the woods, so it seems that grain fell with
    the rain, perhaps lifted by a whirlwind.

@A 1446 | economy | Novgorod
Novgorod quarrels over bad silver, and five minters recast the coins
“That same year the people began to find fault with the silver coinage, till all the men of Novgorod looked one at the
    other; there was tumult and rebellion and animosity amongst them. And the Posadnik and the Tysyatski and all
    Novgorod appointed five minters, and they began to re-mould the old coins and to mint new coins of the same value”

@A 1471 | politics | Novgorod
Moscow's story: Marfa Boretskaya plots to rule Novgorod with a Lithuanian husband
“On his persuasion she intended to marry a Lithuanian Boyar, to become Queen, meaning to bring him to Great Novgorod
    and to rule with him under the suzerainty of the King over the whole of the Novgorod region.”
~ The account of 1471 at the end of the book was written in Moscow and takes the side of Ivan III. The King is Casimir
    IV of Poland and Lithuania; “his” is of the prince Mikhail Olelkovich of Kiev, whom Novgorod had taken in.

@A 1471 | disaster | ~Novgorod
No rain falls from May to September, and Moscow's army rides over Novgorod's dried-up swamps
“not a drop of rain had fallen during the summer, from the month of May to the month of September the land was dry and
    the heat of the sun had dried up all the swamps. The troops of the Veliki Knyaz found no impediments and could
    ride in every direction over the country, driving the cattle over dried ground”

@A 1471-7-14 | battle | ~Soltsy
Moscow's horsemen ride into the Shelon, rout Novgorod and find a treaty with Poland
“the troops of the Veliki Knyaz precipitated themselves into the river on their horses … chased the wicked men of
    Novgorod twenty poprishche killing many and taking others alive, while others were drowned in their boats in the
    Shelon river. … And searching in the transport they found a writing which was the draft of an agreement between
    Novgorod and the king.”
= the troops of the Veliki Knyaz precipitated themselves into the river on their horses
= killing many and taking others alive, while others were drowned in their boats in the Shelon river
= searching in the transport they found a writing which was the draft of an agreement between Novgorod and the king
~ So Moscow told it. A poprishche is here about a verst, a kilometre.

@A 1471 | violence | Staraya Russa
Ivan III has the mayor Dmitri Boretsky and three other leaders of Novgorod beheaded
“he ordered them to execution by the sword, the chief Posadniks, among whom was Dmitri the eldest son of the charming
    Marfa, the town Posadnik … together with these Vasili Seleznev Guba, Kiprian Arzubiev and Ieremia were also
    beheaded for their conspiracy and crime in seeking to take to Latinism.”
= he ordered them to execution by the sword, the chief Posadniks, among whom was Dmitri the eldest son
= were also beheaded for their conspiracy and crime in seeking to take to Latinism
% in July 1471
~ The place is from other accounts, which have 24 July. This one adds that Marfa too was to be beheaded, but she lived
    on and was carried off to Moscow in 1478.

@A 1471 | battle | ~Shilenga
Moscow's men beat Novgorod on the Dvina; the wounded prince is carried off in a boat
“so were the men of Novgorod overcome with fatigue and staggered in battle that they could not move their hands or
    turn their heads; that their Knyaz was wounded by an arrow and was taken away in a boat by his men, being barely
    alive, and that the towns on the Dvina had been burned and demolished.”
% in the summer of 1471
~ The prince was Vasili Shuiski. Other accounts name the river Shilenga and 27 July.

@A 1471 | treaty | Korostyn
Ivan III makes peace with Novgorod and frees his captives without ransom
“commanded that all the captives should be freed without ransom. He put a termination to the war and to plunder; and
    as to taxes and tribute, he settled them all in writing, on oath”
% in August 1471
~ The place is from other accounts. Novgorod gave up its treaty with Poland and paid a great sum; Ivan ended its
    freedom in 1478.

@A 1471 | disaster | Lake Ilmen
Boats full of people going home sink in a storm on Lake Ilmen; 7,000 are said to drown
“When their numerous big vessels reached the middle of the lake, a storm with a hurricane of wind broke suddenly upon
    them, and tore their sails … broke up their barges and all their big vessels in the middle of that frightful lake.
    … It was heard afterwards that the number of drowned in the lake was 7,000.”
% after the peace of August 1471
~ They had sheltered from the war in Novgorod. The Moscow writer sees God's punishment in it.
'''


if __name__ == '__main__':
    main()
