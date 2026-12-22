#!/usr/bin/env python3
"""Siam and Burma, 1324 to 1754: the oldest annals of Ayutthaya and what the royal chronicle of Burma tells of its
wars with Siam, Laos and Chiang Mai, from public-domain volumes of the Journal of the Siam Society on the Internet
Archive.

Read here are
  A  the annals of Ayutthaya drawn up in 1680 for King Narai, known by the name of their finder as the Luang Prasoet
     chronicle: O. Frankfurter, "Events in Ayuddhya from Chulasakaraj 686-966" (vol. 6, 1909).  They are short and
     dry, but their days are good;
  J  an inscription of 1681 from Wat Chulamani in Phitsanulok, printed with them;
  C  "Burmese Invasions of Siam, translated from the Hmannan Yazawin Dawgyi" by Nai Thien (vol. 5, 1908), 1547-1570;
  W  "Intercourse between Burma and Siam as recorded in Hmannan Yazawindawgyi" by the same (vol. 8, 1911), 1572-1754.
     The Hmannan Yazawin is the chronicle compiled for the king of Burma from 1829.  Nai Thien retells it, now word
     for word, now shortened and with remarks of his own;
  P  a page of A. P. Phayre's History of Burma, quoted in W.

What is taken is chosen by hand (PICKS, at the end) and written as in tools/ethiopia.py, whose functions are used: a
head with the date, the type and the place, a label, and the passage, whose words must stand on the scanned pages.
"%" gives words for the date, "=" words to look for, "~" our note.  Marks over the letters of names are left out of
the passages, and misprints that hide the sense are mended.

Dates.  Both countries counted by the era of AD 638 ("Chulasakarat"), whose year begins in late March or April:
"1351-3-4@712" is an event of 4 March 1351 that stands under the year 712.  Days are given in the text by the moon,
"Friday the 6th of the 5th waxing moon".  They are turned into ours with the new moons, reckoned, and the year's
beginning by the rule of the Surya Siddhanta; the day of the week decides within three days.  The method gives all
fifteen days that Thailand's Fine Arts Department has worked out for these annals.  Days before 15 October 1582 are
Julian, later ones Gregorian.  Where the month or the weekday does not fit, only the year is given.

Labels, places and notes are ours.  The two chronicles often tell the same war, and not the same way; both are taken.
In the passages from Burma Yodaya is Ayutthaya, Hanthawadi Pegu, Zinme Chiang Mai, Linzin Laos, Mottama Martaban,
Rakaing Arakan, Talaings are Mons, King Kyawdin Nawrata is Bayinnaung, Bra Narit Naresuan and a Maha Upayaza a crown
prince.

Output tools/curated/added/siam.json, ids tp1ay{year}x{n}, n counted within the year.

    python3 tools/siam.py [--out FILE] [--worst] [--days]
"""
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cakchiquels import julian_day  # noqa: E402
from ethiopia import log, picks, records, scan, write  # noqa: E402

IDS = 'tp1ay'
# item, page file, and the stretch searched: (first printed page, last, leaf - printed page)
ANNALS = [('in.ernet.dli.2015.530664', '2015.530664.journal-of_djvu.xml', [(3, 21, 108)]),
          ('in.gov.ignca.26071', '26071_djvu.xml', [(3, 21, 108)])]
LATER = [('in.ernet.dli.2015.530665', '2015.530665.journal-of_djvu.xml', [(1, 119, 50)])]
SCANS = {'A': ANNALS, 'J': ANNALS, 'W': LATER, 'P': LATER,
         'C': [('in.ernet.dli.2015.530662', '2015.530662.journal-of_djvu.xml', [(1, 82, 12)])]}
HEADS = ()
TOLD = {'A': 'Recorded in the annals of Ayutthaya drawn up in 1680 (the Luang Prasoet chronicle, translated by '
             'O. Frankfurter, 1909, {p})',
        'J': 'Recorded in an inscription of 1681 from Wat Chulamani (printed with the annals of Ayutthaya, '
             'translated by O. Frankfurter, 1909, {p})',
        'C': 'Recorded in the Burmese royal chronicle, the Hmannan Yazawin (retold in English by Nai Thien, 1908, '
             '{p})',
        'W': 'Recorded in the Burmese royal chronicle, the Hmannan Yazawin (retold in English by Nai Thien, 1911, '
             '{p})',
        'P': 'Told from the Burmese chronicles by A. P. Phayre (quoted by Nai Thien, 1911, {p})'}
CITED = {'A': 'O. Frankfurter, Events in Ayuddhya (Journal of the Siam Society 6, 1909), {p}',
         'C': 'Nai Thien, Burmese Invasions of Siam (Journal of the Siam Society 5, 1908), {p}',
         'W': 'Nai Thien, Intercourse between Burma and Siam (Journal of the Siam Society 8, 1911), {p}'}
CITED.update(J=CITED['A'], P=CITED['W'])
SOURCE = ('the annals of Ayutthaya (Luang Prasoet chronicle), transl. O. Frankfurter (Journal of the Siam Society 6, '
          '1909), and the Burmese chronicle Hmannan Yazawin on Siam, transl. Nai Thien (the same journal, 5, 1908, '
          'and 8, 1911), public domain, scanned by the Internet Archive, as tools/siam.py reads them')

# name: longitude, latitude, whether the spot is only near, modern country
PLACES = {
    'Ang Thong': (100.45, 14.59, 0, 'TH'), 'Angkor': (103.859, 13.441, 0, 'KH'), 'Ava': (95.98, 21.85, 0, 'MM'),
    'Ayutthaya': (100.567, 14.358, 0, 'TH'), 'Ayutthaya palace': (100.558, 14.358, 0, 'TH'),
    'Bang Lamung': (100.9, 13.05, 0, 'TH'), 'Chiang Mai': (98.99, 18.79, 0, 'TH'),
    'Chiang Saen': (100.084, 20.275, 0, 'TH'), 'Chindwin': (95.1, 22.1, 1, 'MM'), 'Dala': (96.16, 16.76, 0, 'MM'),
    'Jinghong': (100.797, 22.009, 0, 'CN'), 'Kamphaeng Phet': (99.52, 16.48, 0, 'TH'),
    'Kaunghmudaw': (95.94, 21.94, 0, 'MM'), 'Kotte': (79.9, 6.89, 0, 'LK'), 'Lampang': (99.49, 18.29, 0, 'TH'),
    'Lamphun': (99.008, 18.577, 0, 'TH'), 'Longvek': (104.76, 11.86, 0, 'KH'), 'Lopburi': (100.65, 14.8, 0, 'TH'),
    'Luang Prabang': (102.135, 19.89, 0, 'LA'), 'Lumphli': (100.55, 14.375, 1, 'TH'),
    'Malacca': (102.25, 2.19, 0, 'MY'), 'Martaban': (97.6, 16.53, 0, 'MM'), 'Mogaung': (96.94, 25.3, 0, 'MM'),
    'Moulmein': (97.63, 16.49, 0, 'MM'), 'Mueang Hang': (98.7, 19.8, 1, 'MM'),
    'Nakhon Sawan': (100.12, 15.7, 0, 'TH'), 'Nakhon Thai': (100.83, 17.1, 0, 'TH'),
    'Nong Sarai': (100.02, 14.64, 0, 'TH'), 'Pa Mok': (100.44, 14.49, 0, 'TH'), 'Pantanaw': (95.467, 16.983, 0, 'MM'),
    'Pathein': (94.73, 16.78, 0, 'MM'), 'Pegu': (96.48, 17.335, 0, 'MM'), 'Phetchabun': (101.15, 16.42, 0, 'TH'),
    'Phetchaburi': (99.95, 13.11, 0, 'TH'), 'Phichai': (100.09, 17.29, 0, 'TH'),
    'Phitsanulok': (100.264, 16.824, 0, 'TH'), 'Prachin Buri': (101.37, 14.05, 0, 'TH'),
    'Prome': (95.22, 18.82, 0, 'MM'), 'Sakon Nakhon': (104.15, 17.16, 0, 'TH'), 'Salin': (94.66, 20.58, 0, 'MM'),
    'Si Satchanalai': (99.811, 17.429, 0, 'TH'), 'Sittaung': (96.87, 17.46, 0, 'MM'),
    'Sukhothai': (99.703, 17.017, 0, 'TH'), 'Suphan Buri': (100.12, 14.47, 0, 'TH'),
    'Syriam': (96.25, 16.77, 0, 'MM'), 'Tavoy': (98.2, 14.08, 0, 'MM'), 'Tenasserim': (99.01, 12.09, 0, 'MM'),
    'Toungoo': (96.43, 18.94, 0, 'MM'), 'Vientiane': (102.6, 17.97, 0, 'LA'),
    'Wat Chulamani': (100.217, 16.788, 0, 'TH'), 'Wat Mahathat, Ayutthaya': (100.568, 14.357, 0, 'TH'),
    'Wat Maheyong': (100.593, 14.363, 0, 'TH'), 'Wat Na Phra Men': (100.558, 14.363, 0, 'TH'),
    'Wat Phanan Choeng': (100.579, 14.345, 0, 'TH'), 'Wat Phra Ram': (100.562, 14.354, 0, 'TH'),
    'Wat Phra Si Sanphet': (100.559, 14.356, 0, 'TH'), 'Wat Ratchaburana': (100.569, 14.359, 0, 'TH'),
    'Wihan Phra Mongkhon Bophit': (100.558, 14.355, 0, 'TH'),
}
MONTHS = ('January February March April May June July August September October November December').split()
WEEK = 'Monday Tuesday Wednesday Thursday Friday Saturday Sunday'.split()


def dated(code, words):
    """The date of a pick, YEAR[-MONTH-DAY][@year of the era]: (year, month or None, day or None, words)."""
    code, _, era = code.partition('@')
    y, *rest = map(int, code.split('-'))
    ad = int(era or 0) + 638
    span = f'{ad}–{ad + 1}' if ad % 100 == 99 else f'{ad}–{(ad + 1) % 100:02d}'
    under = f'under the year {era} of their era ({span})' if era else ''
    if rest:
        return y, rest[0], rest[1], words or f'{under}, on {rest[1]} {MONTHS[rest[0] - 1]} {y} in our reckoning'
    return y, None, None, words or under or f'under the year {y}'


def weekdays(ps):
    """Every weekday that stands in a passage with a day, against the one we reckon."""
    for o in ps:
        a = [int(x) for x in o['date'].partition('@')[0].split('-')]
        said = [w for w in WEEK if w in o['q']]
        if len(a) == 3 and said:
            y, m, d = a
            j = julian_day(y, m, d) if (y, m, d) < (1582, 10, 15) else date(y, m, d).toordinal() - 1
            log(o['date'], WEEK[j % 7], '| said:', *said)


def main():
    ps = picks(PICKS)
    if '--days' in sys.argv:
        weekdays(ps)
    write(records(ps, SCANS, PLACES, dated, TOLD, CITED, HEADS, scan), IDS, SOURCE, 'siam.json')


# @SOURCE date@era | type | place (~: only near); label; “passage”; % words for the date (%~: the year is a likely one);
# = words of the scan; ~ note
PICKS = '''
@C 1547 | war | Tavoy
Siam seizes Tavoy while the Burmese king is away in Arakan, and is driven out again
“Taking advantage of Mintara Shweti's absence in Arakan, the King of Siam sent Thamein Kanburi and Thamein Dawtaka
    with 200 elephants, 1,000 horse, and 60,000 men to capture Tavoy. On the arrival of the Siamese troops, the
    Governor showed only a shadow of resistance and then fled to Ye. … The expedition was quite successful, the
    Burmese following the Siamese forces well into Siamese territory.”
%~ about 1547
~ Mintara Shweti is King Tabinshwehti. The war of Burma and Siam that began here went on, with pauses, for three
    centuries.

@C 1548@910 | war | Martaban
A Burmese army crosses the Salween to Siam on a bridge of boats, the king's elephant on a raft
“At Martaban a bridge of boats was constructed from Martaban to Moulmein and the whole army of horse and men crossed
    over it. The elephants were taken higher up the river where it was narrow and fordable for them, with the
    exception of the happy creature that conveyed His Majesty, which was carried across by means of a big raft.”
~ The army had left Pegu on 14 October 1548.

@C 1549@910 | battle | ~Suphan Buri
Burmese riders feign flight and lure the Siamese into an ambush; two princes are caught
“The cavalry pretended a retreat so as to entice the defenders to follow up and fall into a snare. The plan succeeded
    entirely, and the whole of those who were too eager in their pursuit fell into the hands of Bayin Naung who closed
    in from the left. … Among those captured were the son and the brother of the King of Siam.”
~ The place, Yazathein, is not known; it lay on the way from Kanchanaburi to Ayutthaya. Siam's own annals have the
    princes captured later, on the retreat.

@C 1549@910 | war | Ayutthaya
Water and foreign gunners keep the Burmese out of Ayutthaya; they leave after a month
“was unable to take the city owing to its commanding position, surrounded as it was by water, and also to the strong
    defence made, in which the artillery served by Kala Panthays (foreigners) played an important part in keeping the
    invaders off at a safe distance.”
~ Portuguese gunners served on both sides in this war.

@C 1549@910 | battle | ~Kamphaeng Phet
A Siamese general is caught because his elephant will not come out of a lake
“the former fled with his elephant, but on the way the animal took to a lake from which it was found impossible to get
    it away. The Burmese in hot pursuit found the retreating general in that sorry plight and so surrounded the lake.
    Oya Lagun Einma got off the obstinate beast and tried to escape on foot but was captured together with the animal
    which was responsible for the final disaster.”
~ He was the king of Siam's son-in-law.

@C 1549@910 | battle | ~Kamphaeng Phet
A boy of thirteen fights the Siamese at the side of his father Bayinnaung
“Special notice is made of the bravery displayed by Bayin Naung's son Zeya Thiha, then only a boy of 13, who fought by
    the side of his father.”
~ The boy became King Nanda, under whom Siam was lost to Burma.

@C 1550-4-30@912 | violence | ~Pantanaw
King Tabinshwehti goes out to catch a white elephant that does not exist, and is murdered
“the assassination of Mintara Shweti which took place at about 3 a. m. on Wednesday the 1st. of waxing Kason 912 (A.
    D. 1550.) while he was on his way to capture a white elephant, the finding of which was falsely reported to him as
    an artifice to allure him away from the capital and from those who were faithful to him.”
% in the Burmese year 912, on 30 April 1550 by the usual reckoning
~ The usual day is two weeks after the ‘1st of waxing’, which may be a slip. The murderers were Mon nobles; other
    accounts name Pantanaw in the delta as the place.

@C 1558@920 | war | Chiang Mai
The king of Chiang Mai asks if his city is a mat to be rolled up, and has to yield
“Is my city only a piece of mat so that they can simply roll it up and take it? The auxiliaries from my fifty seven
    provinces have not yet arrived, and as soon as they are here I shall give the enemy a battle outside the city.”
% in the spring of 1558
~ When half the city was taken he came out to King Bayinnaung with silk, musk and amber and begged for his life.
    Chiang Mai was under Burma, with breaks, for two hundred years.

@C 1558@920 | culture | Pegu
Painters, goldsmiths, perfumers and cooks of Chiang Mai are made to settle at Pegu
“having sent whole families of skilled artisans and handicraftsmen, such as painters, lathe workers, gold and
    silversmiths, blacksmiths, bronze workers, masons, lacquer workers, dyers, embroiderers, perfumers and also men
    skilled in the training and care of elephants and ponies, as well as those skilled in the culinary art, to
    Hanthawaddy and made them settle down there.”
~ Hanthawaddy is Pegu. The Burmese still call lacquerware yun, by their name for the people of Chiang Mai.

@C 1558@920 | religion | Chiang Mai
Monks from Pegu bring Chiang Mai the parts of the scriptures it lacks
“he sent learned Buddhist priests from Hanthawaddy with portions of the Tripitaka which were found wanting in the
    collections at Chiengmai.”

@C 1558@920 | war | Chiang Saen
The king of Laos comes to win back Chiang Mai, but flees when his general is beaten
“The King of Linzin, hearing of the fall of Turaing fled to Linzin. The chiefs of Bre, Anan, Zinthane, and Zinkaung
    also fled from their towns to Linzin, taking their families with them.”
% at the end of the year 920 of the Burmese era (1558–59)
~ The king was Setthathirath, who had once reigned at Chiang Mai. Of the towns, Anan is Nan and Zinthane Chiang Saen,
    where he had been waiting.

@C 1563@925 | politics | Ayutthaya
Asked for a white elephant, the king of Siam replies that they come to virtuous kings
“he sent a message asking for one white elephant. His Siamese Majesty sent an evasive and somewhat sarcastic reply to
    the effect that if the King of Burma practised the ten kingly virtues, a white elephant would be given.”
~ King Bayinnaung took it for an insult and marched.

@C 1563@925 | war | Kamphaeng Phet
Siam is to be ‘a bird clipped of its wings’: the Burmese first take the northern towns
“After the capture of Kamanpaik, Binnya Dala advised King Kyawdin Nawrata to send columns to capture Thaukkate,
    Peikthalauk, Thuwannalauk, Pitse, and Taninthari, for then, he said, the Siamese King would be ‘like a bird
    clipped of its wings.’”
~ The towns are Kamphaeng Phet, Sukhothai, Phitsanulok, Sawankhalok, Phichai and Tenasserim.

@C 1564-2-7@925 | battle | Lumphli
The Burmese storm the Siamese camp at Lumphli and capture three ships
“The assault was successful and the camp fell into the hands of the Burmese on Monday the 11th. of waning Tabodwe 925
    (A. D. 1564.) The King of Siam and his son and brother took to horse and quickly retreated to the capital. It is
    said that three ships were captured on the fall of Lonkali.”
~ The ships were probably manned by Portuguese.

@C 1564-2-18@925 | treaty | Ayutthaya
The beaten king of Siam is carried into the victor's camp in a chair; his heir must walk
“The Siamese Sovereign, on alighting from the elephant at the entrance to the camp, was received by two chief nobles
    on the personal staff of the Burmese Sovereign and was carried in a royal sedan chair to the place assigned. The
    same honour was not accorded to the Crown Prince who was received by two other Burmese nobles, he having to walk
    up to his place.”
~ King Chakkraphat had to give up the throne and follow the victor to Pegu.

@C 1565@926 | violence | Jinghong
The lord of Chiang Rung kills the man who brings the ultimatum, and loses his town
“After five marches, the commander sent a written ultimatum to the governor of Zinron either to surrender or to fight.
    In the free and easy manner of showing defiance in those days, the governor very promptly put to death the
    unfortunate carrier of the ultimatum. This angered the King of Prome and he marched day and night to Zinron, and
    on arrival there immediately attacked and took the town.”
~ Chiang Rung is Jinghong on the Mekong, now in China.

@C 1565@927 | revolt | Pegu
Shan prisoners settled round Pegu rise in their thousands and threaten the capital
“all the Shan prisoners of war brought over from their native land and made to settle down in the country round about
    Hanthawaddy rose in rebellion and chose one among them as leader. They gradually increased, numbering between
    twenty and thirty thousand, and plundered and pillaged the villages and helpless people.”
~ They burnt temples, monasteries and the king's pavilion by the river while he was at Chiang Mai.

@C 1565@927 | religion | Dala
Burmese, Mon and Thai monks save ten thousand rebels whom the king would burn alive
“It was King Kyawdin Nawrata's intention to burn the whole lot alive together with their wives who were also arrested
    after enquiry. He was however dissuaded from this dreadful deed of wholesale slaughter by the intercession of
    Burmese, Mon, and Yun learned priests, and only about 70 of the ringleaders were executed.”
~ The rebels had been beaten at Dala, across the river from today's Yangon.

@C 1565@927 | battle | Vientiane
Pinned to his elephant by a spear, the king of Ava breaks into Vientiane
“a well directed spear hurled (evidently with great force) from the ramparts of the town struck him in the right
    thigh. The spear pierced through the thigh and penetrated three inches into the elephant's side. Yet so eager was
    he in his work that he did not even trouble to pull the spear out, but simply cut the handle off and left the
    spear-head in the wound.”
~ He had the wound seen to only when the town had fallen, just before sundown.

@C 1565@927 | battle | ~Sakon Nakhon
“Are we not men?” Laos's first minister offers battle and dies in single combat
“It is a great disgrace that our country should be overrun and plundered at pleasure by these strangers. Are we to
    submit calmly to this? Are we not men? We shall sacrifice our life's blood in the defence of our country and let
    Destiny decide our fate. … The victor followed up, and when sufficiently close behind, his mahout let fly a spear
    which struck and killed Linzin's patriot then and there.”
~ The place is called Naunghan, twelve marches from Vientiane: perhaps the great lake of Nong Han at Sakon Nakhon. The
    victor was the king of Ava, whose elephant was the stronger.

@C 1565@927 | politics | Pegu
Three queens, twenty concubines and a brother of the king of Laos are led to Pegu
“The fair captives were ordered to be removed to the women's apartments and there maintained according to their rank.
    The brother who was then only sixteen years of age was not degraded in any way but allowed to reside in
    Hanthawaddy in a style befitting his rank.”
% in October 1565
~ One of the queens was a daughter of the king of Siam. The Burmese later made the brother king of Laos.

@C 1568@929 | culture | Pegu
King Bayinnaung enters his new city and palace; four captive kings may live in white houses
“The new city and the new palace commenced about two years ago having been completed, His Majesty entered the new city
    in state and assumed possession of the new palace … These four were accorded the privilege of living in
    double-roofed houses painted white, a privilege granted only to those of royal descent.”
% in the spring of 1568
~ The four were the fallen kings of Ava, Siam and Chiang Mai and the lord of Mobye.

@C 1568@930 | disaster | Pegu
So many people come to the new capital that grain runs short
“Soon after the occupation of the new city a scarcity followed owing to the great influx of people to the capital, and
    the price of grain went up to 500 ticals weight of copper for a basket of paddy.”
~ A tical was some 16 g, so the basket, about 36 litres, cost eight kilos of copper.

@C 1568@930 | religion | Pegu
Monks put out the fire in which the king is burning his beaten soldiers, and lead them away
“he confined them in a big temporary enclosure and set fire to it intending to burn them alive. They were however
    saved by the united action of the Burmese, Mon and Yun priests who put the fire out, released the bonds, and
    escorted the whole miserable company to the sacred precincts of their monasteries.”
~ The troops had been sent to Laos to fetch grain and had come back with nothing.

@C 1568@930 | politics | Ayutthaya
The captive king of Siam comes home as a pilgrim monk and throws off the robe
“The old King of Siam who had come to Yodaya ostensibly on a pilgrimage, abandoned his yellow robes soon after his
    arrival in his capital, and again interested himself in the affairs of the state.”
~ Yodaya is Ayutthaya, and the king Chakkraphat. Siam's own annals do not say that he had been at Pegu.

@C 1568@930 | battle | Phitsanulok
Siam and Laos send a burning raft down the river against Phitsanulok, in vain
“They had logs cut in the upper reaches of the river, and a raft about 300 fathoms long was made. On it they put
    quantity of dried wood and other inflammable material, and just about dawn they set fire to the material, and sent
    the flaming raft adrift from above the town. … About 1,000 picked men, who were commissioned to put out the fire
    on the raft and kill the men in charge of it, also did their work well.”
~ The lord of Phitsanulok, though a Siamese prince, held the town for the Burmese.

@C 1569@931 | war | Ayutthaya
Besieging Ayutthaya, the Burmese take cover behind their own dead
“At each assault on the city, every brigade that took part in it lost at least 300 or 400 men and the Burmese
    historian says that sometimes the losses were so great that the storming forces used the dead bodies of their
    comrades as shelter from the fire of the defenders.”
% in the first months of 1569

@C 1569-4-15@931 | death | Ayutthaya
The old king of Siam dies in the siege; there is no time for rites, and he is embalmed
“the old King of Siam who had most probably been the life and spirit of the courageous defence died on Friday the 2nd
    of waxing Kason Chula Sakkaraj 931 (A. D. 1569). … There was no time then to perform the usual obsequies, which
    were therefore kept in abeyance, and the body was embalmed (lit: stuffed with mercury).”

@C 1569@931 | politics | Ayutthaya
Siam's new king sends his best general to the enemy in chains, as the man to blame for the war
“With the message was sent Oya Ram in heavy chains. On receipt of the message King Kyawdin Nawrata said nothing, but
    with a knowledge of human nature with which he was endowed to a large measure, he ordered the release of Oya Ram.”
% in the spring of 1569
~ The Burmese won the man over, and he served them well.

@C 1569@931 | battle | ~Lopburi
A forged letter lures the king of Laos, coming to Ayutthaya's help, into a trap
“sending Oya Ram to the King of Linzin with a forged message purporting to be from the King of Siam appealing for an
    immediate march to the capital; and when the unsuspecting King drew near, to surround and surprise him. … This
    skilful manoeuvre and the subsequent vigorous attack on the divided forces, already crippled by the division,
    caused their utter discomfiture”
% in the spring of 1569

@C 1569@931 | other | ~Lopburi
Rain spoils the fireworks with which the king of Laos meant to destroy a whole army
“the fireworks that had been prepared by him which were to have been discharged by specially devised machinery and
    which would have destroyed an army over a million strong, had been all rendered useless by a heavy shower of rain
    the day previous to the battle.”
% in the spring of 1569
~ So he wrote to the king of Burma, promising to come and submit in the morning; by then he was gone.

@C 1569@931 | violence | Ayutthaya
An old general, the son who weeps for him and the slave who covers them are all put to death
“Then the slave of Baya Kamani seeing the corpses of his two masters, father and son, lying side by side not only
    unhonoured and unmourned but even without a covering of some kind to shield them from the gaze of the public, came
    forward and spread a piece of cloth over them. The enraged Monarch coming to know of the slave's action which
    exasperated him the more, at once ordered the death of the slave.”
% in the summer of 1569
~ The general had drawn his sword on officers who drove his men too hard against the walls of Ayutthaya.

@C 1569-8-2@931 | war | Ayutthaya
Ayutthaya falls: a nobleman let in as a runaway in chains opens it to the Burmese
“on the night appointed, that part of the city mentioned in the message was assaulted; the defence, of course, was
    feeble and the Burmese forces entered the city … Thus on Tuesday the 4th. of waning Wagaung Chula Sakkaraj 931 (A.
    D. 1569.) did the capital of Siam fall into the hands of the Burmese a second time, through the treachery of one
    of her own sons.”
~ Siam's annals put the fall on a Sunday. The traitor, called Aukbya Setki here, is the Phraya Chakri of Siamese
    tradition.

@C 1569@931 | violence | Ayutthaya
Every man of the 54 Burmese brigades carries loot out of Ayutthaya
“The city was given up to plunder and the Burmese historian was particular enough to record that there was not a
    single one in the whole of the fifty four brigades who did not obtain one or two coolie loads of loot in the form
    of gold, silver, wearing apparel etc.”
% in August 1569

@C 1569@931 | religion | ~Angkor
The king of Burma gives Cambodia silver to mend its ruined temples, probably at Angkor
“During this period, the King of Lawaik sent a nobleman with presents to King Kyawdin Nawrata and besought His Burman
    Majesty's assistance in furtherance of works for the support of Buddhism. The Burmese King made a donation of
    thirty viss of silver tical pieces (equal to 3000 ticals) for the repairs of old ruined pagodas and phra-chedis in
    Lagun Lon.”
% in the autumn of 1569
~ Thirty viss are nearly 50 kg. Lagun Lon, the ‘great city’, is probably Angkor, as the translator says.

@C 1570@931 | war | Vientiane
Facing Vientiane, the Burmese army builds five hundred boats in three weeks
“The whole army was kept at the work day and night with the result that in three weeks three hundred big war boats and
    two hundred royal barges were finished. Some of the war boats were painted with vermilion and some of the royal
    barges were gilded.”
% early in 1570
~ They were built on the bank of the Mekong opposite the city.

@C 1570@931 | battle | Vientiane
The Burmese beat the Lao fleet, make a bridge of boats and enter Vientiane unopposed
“King Kyawdin Nawrata then used the war boats to form a bridge across the Me Kaung river and crossed over with the
    whole force he had. The King of Linzin, not daring to oppose the crossing or able to withstand a siege, took to
    flight with his army to find shelter in the woods; and His Burman Majesty entered Maing-San and occupied it
    without resistance.”
% early in 1570

@C 1570@931 | disaster | ~Vientiane
Hunting the king of Laos through the forest, Burmese soldiers live on grass
“King Kyawdin Nawrata saw a Shan private, belonging to the picked body-guard regiment, pull out thatch grass and
    devour it. On His Burman Majesty enquiring the reason of his action, the Shan private told his Sovereign that he
    had been obliged to eat grass because he had not had any meal for the last three days and the hunger from which he
    had been suffering had been very great.”
% in the spring of 1570
~ When they found the king's camp, he had gone in the night. They turned home without him.

@A 1324@686 | religion | Wat Phanan Choeng
The great seated Buddha of Wat Phanan Choeng is set up, 26 years before Ayutthaya is founded
“In the Chula era 686, the year of the rat, the Buddha statue in the temple Phaneng Chong was first erected.”
~ It still sits there, 19 m high, on the river bank south-east of the old city.

@A 1351-3-4@712 | founding | Ayutthaya
Ayutthaya is founded on a Friday morning at six minutes to ten
“In the Chula era 712, the year of the tiger, on (Friday the sixth of the waxing fifth month), at 9.54 a.m., the
    foundation of Ayuddhya was laid.”
~ The city was the capital of Siam until the Burmese burnt it in 1767.

@A 1369@731 | ruler | Wat Phra Ram
King Ramathibodi, the founder of Ayutthaya, dies; his son Ramesuan follows
“In the Chula era 731, the year of the cock, the foundation of Wat Phra Ram was laid. At that time the King Phra
    Ramadhipati died, and he was followed in the Government by his son Somdet Phra (Rame)suan.”
~ Wat Phra Ram is said to stand where the king was cremated.

@A 1370@732 | ruler | Ayutthaya
Borommarachathirat comes from Suphan Buri and takes the throne of Ayutthaya
“However in 732, the year of the dog, the Somdet Phra Paramarajadhiraj came from Suphanpuri and took the sceptre in
    Ayuddhya, and he appointed Phra Ramesuen to the Government of Lophburi.”
~ For forty years the houses of Lopburi and Suphan Buri were to dispute the throne.

@A 1371@733 | war | ~Sukhothai
The king of Ayutthaya goes north and takes all the towns there
“In 733, the year of the pig, the Somdet Phra Paramarajadhiraj proceeded to the North and conquered all cities.”
~ The north was the old kingdom of Sukhothai; it was not subdued for good until later.

@A 1373@735 | battle | Kamphaeng Phet
The chief of Chakangrao comes out against Ayutthaya's army and is killed
“In 735, the year of the bull, the King proceeded to Chakan(grao), and the (Phya) Sai Keo and Phya Kham Heng, the
    chiefs of Chakangrao, offered resistance. He had Phya Sai Keo executed, whilst Phya Kham Heng and his army fled
    and were able to reach the city. The King with his army then returned.”
~ Chakangrao is usually taken to be Kamphaeng Phet.

@A 1374@736 | founding | Wat Mahathat, Ayutthaya
The king and a high priest found the great relic temple of Ayutthaya, Wat Mahathat
“In 736, the year of the tiger, the King Phra Paramaraja(dhiraj) and the High Priest Dharmakalyana laid the foundation
    of the Sriratnamahadhatu, to the east of the Palace, at the height of 1 sen and 3 wahs up to the window.”
~ One sen and three wa are about 46 m. The tower fell in 1911.

@A 1375@737 | battle | Phitsanulok
Ayutthaya takes Phitsanulok and carries off its chief and many of its people
“In the year 737, the year of the rabbit, the king took the city of Phitsnulok and he made Khun Sam Keo, the chief, a
    prisoner, and many people left at that time.”
~ In a newer translation the many people are households led away by the army.

@A 1376@738 | battle | Kamphaeng Phet
Two northern chiefs join against Ayutthaya; one loses heart, and both are beaten
“In 738, the year of the dragon, the King conquered the city of (Chakangrao). At that time Phya Kham Heng and Thao
    Phadong conspired to resist the army of the King, but could not do so, and Thao Phadong disbanded his army and
    fled. The King followed them with his army and defeated them. At that time many of the chiefs and officials were
    made prisoners.”

@A 1378@740 | war | Kamphaeng Phet
The king of Sukhothai fights at Chakangrao, sees that he cannot win and pays homage
“In (740), the year of the horse, the King again conquered Chakangrao, and at that time Mahadharmaraja [of Chiengmai]
    tried to resist the King's army, but as he saw he could not do so, he paid homage.”
~ The words in brackets are the translator's and wrong: Mahathammaracha was king of Sukhothai.

@A 1386@748 | war | Lampang
An army cannot take Lampang, but a letter to its chief can
“In 748, the year of the tiger, the King conquered Chiengmai but he could not take Müang Nakhon Lamphang: he then had
    a letter addressed to Mün Nagara, the chief of Nakhon Lamphang, who thereupon paid homage to him and the King's
    army returned.”
~ By a newer translation the king only set out to take Chiang Mai.

@A 1388@750 | ruler | Ayutthaya
Thong Lan is king of Ayutthaya for seven days, then Ramesuan has him put to death
“In 750, the year of the dragon, the King conquered Chakangrao. At that time the Paramarajadhiraj fell very ill, and
    returning he died on the way. The Chao Thong Lan, his son, assumed the sceptre of Ayuddhya for seven days. Then,
    however, Phra Ramesuan came with an army from Lophburi and assumed the sceptre at Ayuddhya, and he ordered the
    execution of Chao Thong Lan.”
~ Ramesuan had been king once before, in 1369–70.

@A 1409@771 | ruler | Ayutthaya
A minister flees the king's anger, seizes Ayutthaya and gives the throne to Intharacha
“In 771, the year of the bull, Somdet Phra Ram was incensed against the Minister's conduct and tried to arrest him.
    The Minister, however, was able to escape, and he stopped on the opposite bank at Padagucham. This Prince Minister
    then approached Somdet Phra (Indr)araja, the chief of Suphan, offering him the sceptre of Ayuddhya. When Somdet
    Phra Indraraja arrived, the Minister raised an army, and plundered and conquered Ayuddhya. He then invited his
    Majesty Phra Indraraja to assume the sceptre and he appointed Somdet Phraya Ram chief of Padagucham.”
~ So the fallen king got the little town across the water, by the moat of the Chams, to live on.

@A 1419@781 | politics | Nakhon Sawan
The king of Sukhothai dies and the north is in unrest; Ayutthaya's king goes up to settle it
“In 781, the year of the pig, a report was spread that the Phra Mahadharmarajadhiraj [of Chiengmai] was dead and that
    all northern cities were in a state of unrest. His Majesty proceeded to Müang Phra Bang, and at that time the
    chief of the city and Phraya Ram paid homage.”
~ The dead king was Sukhothai's, not Chiang Mai's as the translator has it. In a newer translation those who paid
    homage are Ban Mueang and Ram, the rivals for his throne.

@A 1424@786 | ruler | Wat Ratchaburana
Two brothers fight for the throne on elephants and both die; the third becomes king
“In 786, the year of the dragon, Phra Indraraja fell ill and died. At that time his eldest and second sons (Chao Ai
    Phraya and Chao Yi Phraya) fought each other on elephants on the bridge Pa Than and both died in the fight. Then
    the third son assumed the crown in Ayuddhya and took the name of the Paramarajadhiraj.”
~ Pa Than was the charcoal market.

@A 1424@786 | founding | Wat Ratchaburana
Borommarachathirat II builds two shrines for his dead brothers, and Wat Ratchaburana
“He built two shrines in memory of his brothers at the place where they had fought and died at Pa Than. In the same
    year he erected Wat Rajbuna.”
~ In 1957 looters broke into the crypt of the great tower and found a hoard of royal gold.

@A 1431@793 | war | Angkor
Ayutthaya conquers Angkor, sets a prince over it and carries off its images
“In 793, the year of the pig, the Somdet Paramaraja conquered (Nakhon Luang,) and he then appointed his son Phra
    Nakhon Indr to hold sway over it. At that time the King ordered Phraya Keo and Phraya Thai to bring all images to
    Ayuddhya.”
~ Khmer bronzes now at the Mahamuni temple in Mandalay are thought to be among them: taken on to Pegu in 1569, to
    Arakan about 1600 and to Upper Burma in 1784.

@A 1438@800 | founding | Wat Maheyong
Wat Maheyong is built outside Ayutthaya in memory of the king's accession
“In 800, the year of the horse, the Somdet Phra Paramarajadhiraj built the temple Maheyong in memory of his accession”

@A 1438@800 | religion | Phitsanulok
Blood is seen running from the eyes of the Buddha Chinnarat at Phitsanulok
“Somdet Phra Ramesuan, his Royal son, proceeded to Phitsnulok, and it was then noticed that blood flowed from the eyes
    of the Buddha Jinaraj.”
~ The prince came to rule the north, where Sukhothai's own line of kings had ended. The bronze is among the most
    revered in Thailand.

@A 1440@802 | disaster | Ayutthaya palace
Fire in the royal palace of Ayutthaya, and another the year after
“In 802, the year of the monkey, a fire broke out in the Rajmandira. In 803, the year of the cock, a fire broke out in
    the palace Trimukh.”

@A 1442@804 | war | Chiang Mai
Ayutthaya marches on Chiang Mai, but the king falls ill and turns back
“In 804, the year of the dog, Somdet Paramarajadhiraj went on an expedition to Chiengmai, but he could not conquer the
    city as he fell ill, and he returned with his army.”

@A 1444@806 | war | ~Angkor
The king puts down warring parties and brings home 120,000 prisoners
“In 806, the year of the rat, the King suppressed the contending factions, and erected a camp at Pathai Khasem, and
    after having made 120,000 prisoners of war, the army returned.”
~ Where Pathai Khasem lay is not known. Another old chronicle, as a newer edition says, tells of parties among the
    Khmer who would not have Siam's rule, so the record stands near Angkor.

@A 1448@810 | ruler | Ayutthaya
Prince Ramesuan becomes King Borommatrailokkanat of Ayutthaya
“In 810, the year of the dragon, Somdet Phra Paramarajadhiraj died and he was succeeded by his son Phra Ramesuan, who
    took the name of Somdet Phra Paramatrailok.”
~ Trailok, as he is called for short, reigned forty years. His laws gave every subject a rank counted in rice land.

@A 1451@813 | war | Sukhothai
Chiang Mai takes Chakangrao but fails before Sukhothai
“In 813, the year of the goat, the King [of Chiengmai] conquered Chakangrao and wanted to take Sukhothai, but as he
    could not conquer the city he returned with the army.”
~ The king was Tilokkarat; his wars with Trailok of Ayutthaya lasted over twenty years.

@A 1454@816 | epidemic | Ayutthaya
Many people die in an epidemic, probably of smallpox
“In 816, the year of the dog, many people died from a pernicious fever.”
~ A newer edition takes the Siamese word for smallpox.

@A 1455@817 | war | Malacca
Ayutthaya sends an army against Malacca
“In 817, the year of the pig, the King prepared an army to conquer Malaka, [the Malay peninsula.]”
~ The Malay Annals also tell of Siamese attacks in these years, and that they were beaten off.

@A 1457@819 | disaster | Ayutthaya
Rice is at famine prices: a cartload costs 250 ticals of silver
“In 819, the year of the bull, rice was at famine prices amounting to 800 cowries, equal to one fuang, for one
    measure, and a cartload was sold at 250 ticals.”
~ A tical was some 15 g of silver, so the cartload cost nearly four kilos.

@A 1458@820 | religion | Ayutthaya
Five hundred statues are cast, one for each former life of the Buddha
“In 820, the year of the tiger, religious festivities were held and 500 statues of the Bodhisat showing his 500 births
    were cast.”

@A 1460@822 | revolt | Si Satchanalai
The lord of Chaliang rebels and goes over to Chiang Mai with all his people
“In 822, the year of the dragon, plays were performed and large gifts were bestowed on the Buddhist Priests, the
    Brahmins and the hermits, as an inauguration of the Buddha statues. At that time Phraya Salieng created a
    rebellion and went with all his retainers to the Maharaj [of Chiengmai.]”
~ Chaliang is the oldest part of Si Satchanalai, known for its pottery.

@A 1461@823 | war | Kamphaeng Phet
The rebel leads Chiang Mai's army against Phitsanulok and Kamphaeng Phet, in vain
“In 823, the year of the snake, Phraya Salieng led the army of the King of Chiengmai to conquer Phitsnulok, but as the
    expedition was not successful, he went on a roving expedition to Kamphengphet. As he was not able to conquer the
    city within seven days, the Maharaj returned with his army to Chiengmai.”

@A 1462@824 | politics | Nakhon Thai
The people of Nakhon Thai move away to Nan and are fetched back by a minister
“In 824, the year of the horse, the Chief of Nakhon Thai with all his followers emigrated to Nan; then the Phraya
    Kralahom received orders to bring them back. He also went with his army to Sukhothai, which city was reduced to
    submission as of old.”
~ In a country with more land than hands, kings fought over people rather than fields.

@A 1463@825 | politics | Phitsanulok
King Trailok moves his court north to Phitsanulok; a son rules in Ayutthaya
“In 825, the year of the goat, the Somdet Phra Paramatrailok reigned in Phitsnulok, whilst the king under the name of
    Somdet Paramaraj reigned in Ayuddhya.”
~ He stayed there, near the front against Chiang Mai, until he died in 1488.

@A 1463@825 | battle | Sukhothai
Elephant battle near Sukhothai: a prince beset by four elephants is shot in the face
“At that time the Maharaj [of Chiengmai] sent his son on an expedition for the conquest of Sukhothai. … his army
    encountered the army of Mün Nakhon and he entered on a fight on elephants with him. At that time there were great
    disturbances and the Laosian soldiers surrounded with four elephants the royal elephant. Somdet Phra Indraraja was
    wounded in the face by a bullet and then the army of the Maharaj returned.”
~ By a newer translation it was King Tilokkarat himself who came, not his son, and a chronicle of Chiang Mai has the
    shot come from a blowpipe.

@J 1464@826 | founding | Wat Chulamani
King Trailok builds Wat Chulamani at Phitsanulok, to become a monk there
“In the year of the monkey, 826, during the reign of His Majesty Phra Ramadhibodi Sri Parama Trailokanarth, He ordered
    the temple Chulamani to be built with a view of entering it as a priest. At that time there were three Sovereign
    Kings, viz:—Phraya Lan Chang, the Maharaj Phraya Chiengmai and Phraya Hongsavadi who as an act of piety presented
    gifts.”
~ The three kings are those of Laos, Chiang Mai and Pegu, though Chiang Mai was at war with him.

@J 1465@827 | religion | Wat Chulamani
King Trailok becomes a monk for eight months, and 2,348 men with him
“In the year of the cock, 827, on Thursday the 14th day of the 8th waxing moon, His Majesty Phra Ramadhibodi Sri
    Paramatrailokanarth entered the priesthood … he arrayed himself in priestly garments and at the same time 2,348
    persons entered the priesthood with him. His Majesty remained in the priesthood for 8 months and 15 days.”

@A 1471@833 | culture | ~Phitsanulok
A white elephant is caught, the first in the annals of Ayutthaya
“In 833, the year of the rabbit, a white elephant was procured.”
~ White elephants were a sign of a righteous king; a century later two wars were blamed on them.

@A 1474@836 | war | Si Satchanalai
King Trailok wins back Chaliang, lost to Chiang Mai fourteen years before
“In 836, the year of the horse, the King conquered Salieng.”

@A 1475@837 | treaty | Chiang Mai
Chiang Mai asks Ayutthaya for peace
“In 837, the year of the goat, the Maharaj of Chiengmai asked for relations of friendship to be established.”

@A 1477@839 | founding | Nakhon Thai
Nakhon Thai is founded, or built anew
“In 839, the year of the cock, the foundation of Nakhon Thai was laid.”
~ The town is named already in 1462; perhaps its walls are meant.

@A 1480@842 | politics | Luang Prabang
The king of Lan Xang dies, and Ayutthaya gives its consent to his heir
“In 842, the year of the rat, Phraya Lan-Chang died and the royal consent was given for the appointment of Phraya
    Sai-Khao as prince of Lan-Chang.”
~ Vietnamese armies had just overrun Lan Xang, the kingdom of the Lao.

@A 1482@844 | culture | Phitsanulok
King Trailok has the tale of the Great Birth put into Siamese verse at a feast of fifteen days
“In 844, the year of the tiger, festivities were held for 15 days for the inauguration of the Phra Sri Ratna Mahadhatu
    [and the King composed the Mahajati.]”
~ The poem, the Mahachat Kham Luang, tells of the Buddha's last life but one, as the generous Prince Vessantara; it is
    one of the oldest long poems of Siam.

@A 1488@850 | war | Tavoy
Ayutthaya takes Tavoy amid omens: a calf with eight feet, six chicks from three eggs
“In 850, the year of the monkey, the Somdet Phra Paramarajadhiraj proceeded to the conquest of Thavai, and whilst the
    city was being taken many strange events happened. A calf was born with eight feet; from one egg a chicken was
    hatched with four feet; from three eggs six chickens were hatched; the rice was sprouting into leaf.”
~ Tavoy, now Dawei in Burma, gave Siam a port on the Bay of Bengal.

@A 1488@850 | death | Phitsanulok
King Trailok dies at Phitsanulok after forty years on the throne
“and the same year Somdet Phra Paramatrailok died [in Phitsnulok.]”

@A 1490@852 | founding | Phichai
The walls of Phichai are begun
“In 852, the year of the dog, the foundation of the walls of Bichai was laid.”

@A 1491@853 | ruler | Ayutthaya
Ramathibodi II becomes king of Ayutthaya
“In 853, the year of the pig, the Somdet Phra Paramarajadhiraj died and was succeeded by Phra Jethadhiraj, his elder
    brother, in Ayuddhya, and he took the name of Phra Ramadhibodi.”
~ In his reign, which lasted 38 years, the first Portuguese came to Siam. Others make him the younger brother.

@A 1492@854 | founding | Wat Phra Si Sanphet
The first great chedis of the royal temple rise over the ashes of two kings
“In 854, the year of the rat, he erected a shrine to the memory of Phra Paramatrailok and Somdet Phra
    Paramarajadhiraj.”
~ They are taken to be two of the three tall spires in a row that have become the emblem of Ayutthaya.

@A 1496@858 | culture | Ayutthaya palace
The king marks his 25th year with a show of the churning of the ocean
“In 858, the year of the dragon, the King conformed to the five Buddhist Commandments, and he ordered the old plays to
    be performed.”
~ So the old translation; a newer one reads a rite for his twenty-fifth birthday and the churning of the ocean, a show
    of gods and demons in which some see the beginning of the masked play, the khon.

@A 1499@861 | founding | Wat Phra Si Sanphet
The great hall of the royal temple of Ayutthaya is built
“In 861, the year of the goat, he built the Vihara of Wat Sri Sanphet.”

@A 1500-4-5@862 | culture | Wat Phra Si Sanphet
The casting of a standing Buddha 16 m high begins at Ayutthaya
“In 862, the year of the monkey, he gave orders for the casting of the Phra Sri Sanphet. It was commenced on Sunday
    the 8th of the waxing 6th month … The dimensions were from the feet to the crest 8 wahs and the face was 4 sok
    long and three sok wide, the breast 11 sok.”

@A 1503-6-2@865 | religion | Wat Phra Si Sanphet
The great Buddha of the royal temple is dedicated, covered with 286 catties of gold
“in 865, the year of the pig, on Friday the 11th of the waxing eight month the statue was dedicated. … The metal used
    weighed 53,000 catties, the gold for covering the statue weighed 286 catties, the gold was of a fineness in front
    of seven and behind of six.”
~ At 1.2 kg to the catty that is some 64 tonnes of bronze and 340 kg of gold. The Burmese took the gold in 1767.

@A 1515-9-25@877 | war | Lampang
The king marches on Lampang at ‘the thieves' propitious hour’ and takes it
“In 877, the year of the pig, on Tuesday the 15th of the 11th waxing moon, in the morning, at the auspicious moment of
    8.20 a.m. the King proceeded to Na(khon) Lam(phang), which he conquered. … the thieves' propitious hour, the
    moment apt for beginning valiant deeds.”
~ The last words are the translator's footnote on the name of the hour.

@A 1518@880 | culture | Ayutthaya
Siam's first book on the art of war is written, and the whole people is counted
“In 880, the year of the tiger, the King dedicated the Buddha Statue of Phra Sri Sanpet to commemorate his reign; the
    art of war was composed for the first time and he made a (census) of the whole population.”
~ The Portuguese, masters of Malacca since 1511, had begun to trade with Siam.

@A 1524@886 | violence | Ayutthaya
Anonymous letters go round in Ayutthaya, and many nobles are put to death
“In 886, the year of the monkey, the large right (tusk) of the elephant Chao Phraya Prab was broken. (Many anonymous
    letters) were written and many nobles were executed.”

@A 1525@887 | disaster | Ayutthaya
The water fails, the rice is lost and the earth quakes; next year food is dear
“In 887, the year of the cock, … there were also many earthquakes and many portents occurred. In the commencement of
    the year 888, the year of the dog, rice was sold at the rate of 3 measures for one fuang equal to 800 cowries; a
    cartload was sold at 104 ticals.”
= there were also many earthquakes and many portents occurred. In the commencement of the year 888, the year of the
    dog, rice was sold
~ The manuscript used here has a gap; a copy made in 1774 fills it: water was scarce and the rice was ruined.

@A 1526@888 | politics | Phitsanulok
The heir to the throne is made second king and sent to rule Phitsanulok
“The Royal son Buddhangkur was raised to the position of Uparaj, and he was to govern Phitsnulok.”

@A 1529@891 | other | Ayutthaya
A strange white band is seen across the sky from the south-west to the north-west
“In 891, the year of the bull, a strange white appearance in the sky was seen stretching from the South-West to the
    North-West.”
~ A newer translation has something like a white rainbow. Some have thought of Halley's comet, but that came only in
    1531.

@A 1529-10-10@891 | death | Ayutthaya palace
King Ramathibodi II of Ayutthaya dies in the night after an audience
“On Sunday the 8th of the 12th waxing moon the Somdet Phra Ramathibodi proceeded to the audience hall in the Palace,
    and he died the same night. The Somdet Phra Adit succeeded in the Government of Ayuddhya, and took the name of
    Somdet Phra Paramaraja No Buddhangkur.”

@A 1533@895 | ruler | Ayutthaya
The king dies after four years and leaves the throne to a small child
“In 895, the year of the snake, Somdet Phra Buddhangkur died and his son succeeded him.”
~ The boy, Ratsada, was about five years old.

@A 1534@896 | violence | Ayutthaya
The child king Ratsada is done away with, and Chairacha takes the throne
“In 896, the year of the horse, an accident befell the youthful king and then the Kingdom was handed over to Phra
    Jayarajadhiraj.”
~ That ‘an accident befell’ a king is how these annals say that he was killed.

@A 1538@900 | founding | Wihan Phra Mongkhon Bophit
Ground is levelled at Ayutthaya for Wat Chi Chiang, its Buddha and its chedi
“In 900, the year of the dog, in the sixth month the ground was levelled for Wat Chi-Chieng, and a Buddha statue and a
    cheti were erected.”
~ The statue is thought to be the Phra Mongkhon Bophit, one of the largest bronze Buddhas of Thailand.

@A 1538@900 | war | ~Moulmein
King Chairacha marches to Chiang Kran, by later tradition the first war with the Burmese
“In the eleventh month the King proceeded to Chiengkrai and Chiengkran.”
~ Chiang Kran is thought to be a Mon district near Moulmein, now Mawlamyine. The annals name no enemy.

@A 1539-2-26@900 | disaster | ~Ayutthaya
A storm in the evening wrecks the royal barges
“on the 9th of the waxing 4th month, about 9 p.m., a violent storm arose and the heads of the Royal boats were
    damaged, and the bow of the boat Om Keo Sen Müang was broken and the boat Krai Keo was destroyed.”
~ The text does not say where the boats lay.

@A 1539@900 | violence | Kamphaeng Phet
The lord of Kamphaeng Phet is put to death as a traitor
“When the king arrived at Kampengphet he found that Phraya Narayana was a traitor, so he arrested and executed him
    there.”

@A 1545-5-13@907 | war | Chiang Mai
King Chairacha sets out for Chiang Mai with the lord of Phitsanulok in the van
“In 907, the year of the snake, on Wednesday the 4th of the seventh waxing moon the King Somdet Phra Jayarajadhiraj
    proceeded to Chiengmai; he made Phraya Phitsnulok commander of the vanguard and established his headquarters at
    Bang Ban. … On Sunday the 4th of the 9th waxing moon the army of the King left Chiengmai.”
~ The army turned for home on 12 July. Chiang Mai, torn by feuds, had a queen, Chiraprapha, who met the king with
    gifts, as her own country's chronicle tells.

@A 1546-1-6@907 | disaster | Ayutthaya
Fire burns in Ayutthaya for three days and takes 10,050 houses
“In Ayuddhya a large fire had broken out on Wednesday the 4th of the 3rd waxing moon, and it lasted for three days
    before it could be extinguished. According to official records 10,050 houses were burnt down.”

@A 1546-2-2@907 | battle | Lamphun
King Chairacha comes back with a second army and takes Lamphun
“On Tuesday the 3rd of the 4th waxing moon he conquered Muang Lamphun Jai.”

@A 1546-2-12@907 | other | Chiang Mai
Blood is seen on the doors of houses and temples, and the army before Chiang Mai goes home
“On Friday the 13th of the 4th waxing moon there was a strange portent, as blood was seen on the doors of all places,
    houses and temples inside and outside the town. On Monday the 15th of the 4th waning moon the King left Chiengmai
    with his army and returned to Ayuddhya.”
~ The army left on 1 March without having taken the town.

@A 1546@908 | ruler | Ayutthaya
King Chairacha dies; his young son Yotfa follows him, and the earth quakes
“In 908, the year of the horse, on the 6th month Somdet Phra Jayarajadhiraj died, and his son Somdet Phra Yot Fa
    succeeded him in Ayuddhya. At that time there was an earthquake.”
~ The Portuguese adventurer Mendes Pinto tells that a queen poisoned him.

@A 1548-3-17@910 | other | Ayutthaya
Omens at court: tusks break, an elephant sounds like a conch, a palace gate groans
“In 910, the year of the monkey, on Saturday the fifth of the 5th waxing moon the King witnessed an elephant fight and
    the tusks of the elephant Phraya Fai were broken in three pieces. After two days the chief elephant Phraya
    Chaddanta uttered a noise like that produced by the sounding of a conch-shell. Furthermore there issued sounds
    from the Patu Bhaijant foreboding an event.”
~ Twelve weeks later, on 10 June, the boy king Yotfa was killed.

@A 1548@910 | ruler | Ayutthaya
The usurper and the queen are killed after 42 days; Chakkraphat becomes king
“The Khun Jinaraj took over the Government for 42 days, but an accident befell both him and one of the King's wives
    named Sri Sudachandr. Somdet Phra Thienrajadhiraj assumed the throne and took the name of Somdet Phra Maha
    Chakraphan.”
~ Forty-two days after the boy king's death on 10 June it was 22 July 1548. Sri Sudachan was the boy's mother, and
    Khun Chinnarat her lover, a palace guard, as later chronicles tell.

@A 1549@910 | battle | Ayutthaya
The queen and her daughter ride elephants into battle against the Burmese and are killed
“After he had been on the throne for seven months the King of Pegu, Pang Sevaki, appeared with his army before
    Ayuddhya in the 4th month. When Somdet Maha Chakraphan proceeded to fight the Peguan army, the King's wife and
    daughter accompanied him riding on elephants. In the fight the vanguard was defeated and in the King's army great
    confusion reigned. The Queen and her daughter fought with the enemies and they were killed seated on the
    elephants.”
~ She is Queen Suriyothai, a heroine of Thailand. Her day is given as 3 February, a Sunday, the sixth of the waxing
    moon.

@A 1549@910 | war | Kamphaeng Phet
Two captive princes are given back to Siam for two famous war elephants
“Phra Mahadharmarajadhiraj and the King's son Phra Ramesuan were taken to Pegu by the army, and the elephants Phraya
    Prap and Phraya Nuphab were forwarded to Kampengphet for the King of Pegu, and then he allowed Phra
    Mahadharmarajadhiraj and Somdet Phra Ramesuan to return to Ayuddhya.”
~ The Burmese chronicle tells of two white elephants besides, and of a yearly tribute of thirty war elephants, 300
    ticals of silver and the customs of Tenasserim.

@A 1549-12-28@911 | culture | Tenasserim
A white elephant is caught in the woods of Tenasserim
“In 911, in the year of the cock, on Saturday the 10th of the 2nd waxing moon a male white elephant was taken in the
    field of Tenasserim. It was about four soks high and received the name of Paccai-nagendr.”
~ Four sok are two metres.

@A 1549@911 | founding | Ayutthaya
After the first Burmese siege Ayutthaya begins to build city walls
“At that time the first foundations for the walls of Ayuddhya were laid.”

@A 1552@914 | invention | Ayutthaya
Siam's transport boats are rebuilt as war boats with animal heads
“In 914, the year of the rat, the armed transport boats were changed into war boats, and the figures of the animals at
    the head of the boats were also changed.”
~ The royal barges of Thailand go back to such boats.

@A 1554@916 | culture | Bang Lamung
King Chakkraphat hunts at Bang Lamung on the gulf: sixty wild elephants are caught
“In 916, the year of the tiger, the King proceeded to the Elephant enclosure at Bang Lamung, when in all 60 male and
    female elephants were caught. Furthermore in the 12th month a male white elephant was caught in the forest near
    Kanchanaburi. It was over four soks high and received the name of Phra Gajendradrodom.”
~ Bang Lamung lies next to today's Pattaya.

@A 1555-6-10@917 | culture | ~Phetchaburi
One more white elephant is caught, near Phetchaburi
“In 917, the year of the rabbit, on Monday the 7th of the 7th waning moon a white elephant was caught in the
    neighbourhood of Bejrpuri. It was 4 soks 1 khüb high, and received the name of Phra Keo Song Batr.”
~ King Chakkraphat came to be known as the lord of the white elephants, and the king of Burma asked him for a share.

@A 1556@918 | war | ~Longvek
An army sent against Cambodia loses its fleet to a storm, and its commander
“In 918, the year of the dragon, in the 12th month an army was prepared to proceed to Lavek. The Phraya Ong Savankalok
    was chief of the King's army with 3(0,000) men, … At that time a great storm arose and the boats were not in time
    to proceed with the army. … At that time Phraya Ong Savankalok died, and also many elephants, horses and
    soldiers.”
~ Lavek is Longvek, then the capital of Cambodia.

@A 1558-2-20@919 | disaster | Ayutthaya palace
A great fire in the royal palace of Ayutthaya
“In 919, the year of snake, on Sunday, 1st of the 4th waxing month, a large fire broke out in the palace.”

@A 1558@919 | culture | Ayutthaya palace
A feast of sevenfold gifts, with a silver stand for the white elephant
“In the 4th month the feast of the seven-fold great gifts took place; the King had made for the white elephant a
    silver stand with four feet worth 1,600 ticals and he bestowed seven lady attendants and seven carriages drawn by
    horses.”

@A 1561-7-11@923 | revolt | Ayutthaya palace
Prince Si Sin leaves his monastery, storms the palace two days early and is killed
“Phra Sri Sin thereupon raised people and arrived in the Capital on Thursday, the 14th of the 8th waning moon in the
    evening. On the morning of the wan phra, Phra Sri Sin entered the palace, where he died. When the complicity of
    the Phra Sangkharat at Pa Keo became known, he also was executed.”
~ The abbot of Pa Kaeo had chosen the hour for him, on Saturday 12 July; but a noble in the plot was to be executed
    before then, and so he struck on the Friday. He was a brother of the boy king killed in 1548.

@A 1564-1-2@925 | war | Phitsanulok
The king of Pegu takes Phitsanulok; rice runs out and many die of fever
“In 925, the year of the pig, Niphatr the King of Pegu raised an army in the 12th month. On Sunday, the 5th of the 2nd
    waning month, he conquered Phitsnulok. At that time there was a famine of rice and it was sold at the rate of 3
    measures for one tical; many people also died of fever.”
~ The king is Bayinnaung.

@A 1564@925 | treaty | Wat Na Phra Men
Two kings swear peace before Ayutthaya; Siam gives a prince and four white elephants
“Then the King of Ayuddhya asked for relations of friendship to be established, and the two Kings thereupon swore the
    oath of fidelity at Wat Phra Meru. The King of Pegu then asked that the King's son and four white elephants be
    sent to Pegu.”
~ The Burmese chronicle dates the meeting to 18 February; by it King Chakkraphat had to give up his throne as well and
    go to Pegu, and Siam to pay thirty war elephants a year. The temple still stands across the old moat from the
    palace.

@A 1564@925 | revolt | Ayutthaya palace
The raja of Patani, come to help Siam, makes for the palace and is driven off by the townsmen
“At that time the Sultan Phraya Tani assisted the King of Pegu, he being a traitor; he wanted his followers to enter
    the palace and he rode on the white elephant and stood in front of the parade ground. … Thereupon the inhabitants
    of the capital, raising an alarm, fought the men of the Sultan of Tani and many of his people were killed. Phraya
    Tani was able to escape in a junk.”
~ The raja was Muzaffar Shah of Patani, on the Malay Peninsula. Later chronicles have him come as a vassal called to
    Siam's help.

@A 1564@926 | violence | ~Phetchabun
A princess on her way to marry the king of Lan Xang is kidnapped and taken to Pegu
“In 926, the year of the rat, the King of Lan Chang invited the Princess Phra Keo Fa to return to Ayuddhya, saying
    that he had asked for the Princess Deva Krasatr, and the latter was then sent to him. When the King of Pegu heard
    of these things he placed soldiers waiting in ambush, and Princess Deva Krasatr was kidnapped and presented to the
    King of Pegu.”
~ As Princess Thep Krasattri had been ill, her sister had been sent to Laos in her place. The ambush was on the road
    through Phetchabun, as later chronicles tell.

@A 1568-11-19@930 | war | Lumphli
The army of Pegu camps before Ayutthaya again; King Chakkraphat dies in the siege
“In 930, the year of the dragon, in the 12th month, the King of Pegu proceeded from Pegu, and on Friday the 1st of the
    1st waxing moon arrived before Ayuddhya, where he established his camp at Lom Phli. Whilst the enemy was
    surrounding Ayuddhya the King Somdet Phra Mahachakraphan fell ill and died.”
~ The Burmese chronicle has him die on Friday 15 April 1569.

@A 1569@930 | violence | Wat Phra Ram
In the middle of the siege King Mahin has the prince who leads the defence executed
“At that time the Royal son Phra Mahindradhiraj was negligent in defending the city, but Prince Sri Saova took it upon
    himself to defend the city. When this became known to Somdet Phra Mahindradhiraj, he did not trust this Prince,
    and so he made him prisoner and had him executed at Wat Phra Ram.”
~ The prince was his own brother.

@A 1569-10-14@931 | ruler | Ayutthaya
Maha Thammaracha is crowned king of Ayutthaya by grace of the Burmese
“On Friday the 6th day of the 12th waxing moon the Somdet Mahadharmarajadhiraj was crowned by right of conquest in
    Ayuddhya. When the King of Pegu returned to Pegu, he took with him the Somdet Phra Mahindradhiraj.”
~ These annals have the city fall about six o'clock on a Sunday, 24 July or 7 August, as the moon is read; the Burmese
    have Tuesday 2 August.

@A 1570@932 | war | Ayutthaya
The king of Cambodia attacks the beaten city and is driven off; the river runs very high
“In 932, the year of the horse, Phraya Lavek raised an army to proceed to Ayuddhya. He established his headquarters at
    the place Sam Vihar. Fighting took place and the inhabitants of the capital came out to fight, and Phraya
    Champadhiraj was killed on his elephant. Thereupon the Phraya Lavek retired. In this year there was very high
    water in Ayuddhya.”

@A 1571@933 | politics | Phitsanulok
Prince Naresuan, about sixteen, is sent to rule Phitsanulok
“In 933, the year of the goat, there was very little water. The Somdet Phra Narayana proceeded to reign in
    Phitsnulok.”
~ He had grown up as a hostage at Pegu. These annals call him Narayana, that is Vishnu.

@A 1574@936 | other | Phitsanulok
A year of high water; Prince Naresuan falls ill, probably with smallpox
“In 936, the year of the dog, the water was very high. The King's son was suffering from a pernicious fever.”
~ By later chronicles he was then on the march with his father to help the Burmese against Laos, and was sent home.

@A 1575-11-12@937 | battle | Wat Phanan Choeng
Cambodian war boats come up to Ayutthaya and are beaten off
“In 937, the year of the pig, Phraya Lavek came with war boats to Ayuddhya. On Saturday the 10th of the first waxing
    moon the people from Lavek established themselves at Phaneng Xong; in the battle which ensued the Cambodians were
    unable to offer effective resistance, and their army returned. Many people from Pak Tai were then made prisoners.”
~ Pak Tai is the south; the boats seem to have carried people off on their way home.

@A 1578@940 | war | Phetchaburi
Phetchaburi holds out against the Cambodians
“In 940, the year of the tiger, Phraya Lavek raised an army to conquer Bejrapuri, but could not do so. The people from
    Lavek then returned. At that time the Phraya Chin Chantu escaped from Lavek, and took refuge in Ayuddhya;
    afterwards he, however, ran away and returned to Lavek.”
~ Later chronicles make Chin Chantu a Chinese in Cambodia's service who came to spy, and was hunted down the river by
    Prince Naresuan.

@A 1580@942 | founding | Ayutthaya
The walls of Ayutthaya are pulled down and built anew along the river
“In 942, the year of the dragon, the walls of Ayuddha were pulled down and were re-erected near the river bank.”

@A 1581@943 | revolt | Lopburi
A man who has studied magic raises a revolt at Lopburi and is shot by a foreigner
“In 943, the year of the snake, Yana Prajien studied occult science and thought of a conspiracy and found many
    followers. He came to Lophburi and established his camp at Hua Tri. He was shot and killed by an alien.”

@A 1581@943 | other | Ayutthaya
Pegu and its vassal Siam disagree whether the year has an extra month
“In that year a letter was received from Pegu stating that in the year of the snake there would be no leap year. In
    Siam there was, however, a leap year.”
~ The calendar was a king's affair: to follow Pegu's was a sign of obedience. From then on the two stood a month
    apart, as the full moon of King Bayinnaung's death that autumn shows.

@A 1582@943 | war | Phetchaburi
The Cambodians come again and take Phetchaburi
“In the third month Phraya Lavek raised an army to take the city of Bejrapuri and the city was conquered at that
    time.”
~ The third month of the year 943 fell in January and February 1582.

@A 1582@944 | war | ~Prachin Buri
The Cambodians carry off people from Siam's eastern border
“In 944, the year of the horse, the Phraya Lavek raised an army and he made prisoners of the people living near the
    Eastern frontier.”

@A 1583@945 | disaster | Ayutthaya
Fire starts at a minister's house and burns the palace and the south of Ayutthaya
“In 945, the year of the goat, a fire broke out starting from the residence of the Kalahom to the royal palace, and it
    spread towards the whole south of the city.”

@A 1584-3-29@946 | other | Phitsanulok
Naresuan's elephant loses a tusk and the soothsayers forbid the war, but he sets out
“On Thursday the 3rd of the waning fifth month the chief elephant Svasti Mongol and the chief elephant Keo Chakraratna
    were fighting with each other, and the left tusk of the elephant Svasti Mongol got loose. On this the soothsayers
    forbade the preparations for a war. His Majesty, however, had given orders for the execution of the preparations
    and he started on the campaign.”
~ He was called to help the king of Pegu against Ava.

@A 1584-4-4@946 | disaster | Kamphaeng Phet
The earth quakes on the day Naresuan's army camps at Kamphaeng Phet
“On Wednesday the 9th of the 5th waning moon the King established his army at Wat Yom, south of Kampengphet. On that
    day there was an earthquake and he sent his army to Kreng, and from there the King's army returned to Ayuddhya.”
~ It was at Kreng, a Mon town, that he broke with Pegu, as later chronicles tell.

@A 1584-9-12@946 | disaster | Phitsanulok
The river at Phitsanulok rises a metre and a half above its banks
“In Phitsnulok on Wednesday the 8th of the 10th waxing moon marvellous events happened, inasmuch as the Menam Sai in
    Phitsnulok rose over the banks of the river for three soks.”

@A 1584@946 | other | Phitsanulok
A figure with an elephant's trunk is seen in a temple, and locusts darken the sun
“Furthermore an apparition of a female form resembling an elephant was seen; it had the appearance of a trunk of an
    elephant; the ears were large and it was seen sitting at the temple Prasad in Phitsnulok. A large elephant was
    standing on the lawn and it suddenly died. Furthermore many locusts were seen rising in the air so that the sun
    was obscured by them.”

@A 1584@946 | politics | Phitsanulok
The people of all the northern towns are moved down to Ayutthaya
“In the same year the populations from the Northern provinces were transferred to Ayuddhya.”
~ Siam had thrown off Pegu's rule, and the Burmese were to find the north empty.

@A 1585-1-2@946 | battle | ~Ayutthaya
The first army sent by Pegu to win Siam back is beaten
“In the same year the King of Pegu sent Prince Savathi and Phraya Phasim with an army to Ayuddhya, and on Wednesday
    the 2nd of the 2nd waxing moon at 2.5 p.m. the King established the army at the place Sam Khanon. At that time the
    army of the King of Pegu was defeated and fled. At that time a horse was born with one head but with two bodies.”
~ Savathi is Tharrawaddy, the king of Pegu's brother, who ruled at Chiang Mai; Phasim is Bassein.

@A 1586-4-17@947 | battle | ~Ang Thong
Under a ring round the sun Naresuan beats the king of Chiang Mai north of Ayutthaya
“on Thursday the 14th of the 5th waning moon the King on the male elephant Mangaladvib had all elephants and horses
    drawn up in line near the bank of the river. The sun protected him with a halo, and the rays were protecting the
    elephants. At that time the army of King Savathi which was established at Saket was defeated.”
~ The prince, still heir to the throne, is here called king.

@A 1586-12-11@948 | war | Ayutthaya
King Nanda of Pegu camps before Ayutthaya with his whole army
“In 948, the year of the dog, on Monday the 8th of the 12th waning moon, the King of Pegu Ngachisayang proceeded to
    the capital. On Thursday the 2nd of the 2nd waxing moon he arrived before the Capital and established his camp at
    Khanon Pak Khu.”
~ The siege lasted about five months.

@A 1587-2-16@948 | battle | Ayutthaya
Sword in hand Naresuan drives the besiegers back to their camp
“On Monday the 10th of the 4th waxing moon the King attacked the enemies, who were then defeated, and he drove them
    back, armed with a sword, towards their camp.”
~ Later chronicles have him climb the stockade with his sword between his teeth.

@A 1587-3-3@948 | battle | Lumphli
From an ambush at Lumphli Naresuan fights on horseback and kills many himself
“On Tuesday the 10th of the 4th waning moon the King established his camp in an ambush at Lomphli, and entered into a
    battle with the enemy. The battle was carried on with great courage, the King fought on horseback, and many
    soldiers were killed by his own sword.”

@A 1587-5-14@948 | battle | ~Ayutthaya
Guns mounted on junks drive the king of Pegu out of his camp before Ayutthaya
“On Thursday the 8th of the 7th waxing moon he put guns on the junks and bombarded the camp of the King of Pegu, who
    could not resist and retired to Pa-mok Yai.”

@A 1587@948 | war | ~Ayutthaya
The Burmese go home, and Naresuan chases off the Cambodians who had come to plunder
“The king of Pegu then disbanded his army and retired, when Phraya Lavek established himself at Bang Sai. At that time
    the King collected his whole army at Bang Kradan … and from there he proceeded to Lavek. At that time the King
    captured many elephants and horses, and many people were made prisoners.”

@A 1588-11-14@950 | disaster | Ayutthaya
Earthquake at Ayutthaya
“In 950, the year of the rat, on Monday the 8th of the 12th waning moon there was an earthquake.”

@A 1589@951 | disaster | Ayutthaya
Rice at famine prices: ten tamlung a cartload, sold only under the king's seal
“In 951, the year of the bull, rice was at famine prices and was sold at the rate of 10 tamlung for a cartload, which
    had to show the official seal of the Phraya Narayana.”
~ Ten tamlung are forty ticals, some 600 g of silver. In a newer translation it was the coins that had to bear the
    seal.

@A 1589-12-29@951 | disaster | Ayutthaya
Another earthquake at Ayutthaya
“On Friday the 7th of the 2nd waning moon there was an earthquake.”

@A 1590@952 | ruler | Ayutthaya
King Maha Thammaracha dies, and his son Naresuan becomes king
“In 952, the year of the tiger, on Sunday the 13th of the 8th waning moon, Somdet Phra Vriddharaj died.”
~ The year had two eighth months, so the day was 1 or 29 July. Our data has the 29th.

@A 1590@952 | battle | ~Suphan Buri
A Burmese army comes by way of Kanchanaburi; the lord of Bassein is taken prisoner
“on Tuesday the 2nd of the 12th waning moon the Mahauparaj raised troops and came by way of Kanchanaburi. At that time
    Phraya Phasim was made prisoner at Takhe Samphan.”
~ The army of the crown prince of Burma set out on 13 November. Later chronicles name Suphan Buri as the scene.

@A 1593-1-13@954 | religion | ~Pa Mok
Relics of the Buddha are seen hovering at dawn over Naresuan's road to battle
“on Wednesday the 12th of the 2nd waxing moon, at 8.54 a.m., the King proceeded on land. About dawn on the 12th day
    the relics of the Buddha were seen to be floating in the way the King took.”

@A 1593-1-18@954 | battle | Nong Sarai
Naresuan kills the crown prince of Burma in single combat on elephants
“On Monday the 2nd of the 2nd waning moon, at 11.18, the King rode on his chief elephant Phraya Jayanubhab and fought
    with the Mahauparaj at Nong Sarai. That was not done exactly at the auspicious moment. Whilst the elephant fight
    was going on with the Mahauparaj, the King Phra Narayana was slightly wounded in the right arm. Further the
    Mahauparaj came out riding on his elephant and his hat fell off; but he was able to put it on again, and then he
    died on his elephant.”
~ Thailand keeps 18 January as its Armed Forces Day. The Burmese chronicle says that a gunshot killed the prince.

@A 1593-8-30@955 | violence | Ayutthaya
On the day the king enters his new palace, about a hundred Mons are burnt in his anger
“In 955, the year of the snake, on Monday the 5th of the 10th waxing moon the King inaugurated his palace. He was at
    that time angry with the Peguans, and about 100 of them were burnt.”

@A 1593-12-31@955 | war | Ayutthaya
Naresuan sets out to conquer Cambodia
“On Friday the 10th of the 2nd waxing moon, at 9.36, the King proceeded to the conquest of Lavek and established his
    headquarters at Bang Khuet. On Sunday the first of the 10th waxing moon Phraya Sri Suphan was made prisoner.”
~ In a newer translation the prisoner was taken on the first day of the waning moon of the fourth month, 6 March 1594.
    He was the Cambodian king's brother and was later king himself.

@A 1594@956 | war | ~Sittaung
Naresuan carries the war into Burma, as far as the Sittaung
“In 956, the year of the horse, the King raised an army and proceeded to Satong.”

@A 1596-3-25@957 | war | Pegu
Naresuan cannot take Pegu and turns home
“On Sunday the 3rd of the 1st waxing moon in the year of the goat 957, the King proceeded to Hongsa. … On Monday the
    13th of the fourth waning moon, at 12 midday, as he could not conquer Hongsa, the King's army returned.”
~ He had set out on 3 December 1595. The Burmese chronicle puts the siege a year earlier.

@A 1597-1-23@958 | disaster | ~Ayutthaya
Three days of rain in the middle of the dry season
“On Thursday the 6th of the 3rd waxing moon rain was falling for three days constantly, as if it were the rainy
    season.”

@A 1599-9-30@961 | war | Ayutthaya
Naresuan leaves for Toungoo as Saturn passes from the Virgin into the Scales
“On Thursday the 11th day of the 11th waxing moon, at 8.48 a.m., in 961, in the year of the pig, the King proceeded
    with an army to Tong U, and celebrated the ceremony of consecrating the arms at Lomphli, and established his army
    at Wat Tan. In the 11th month, when the sun was standing between Virgo and Libra.”
~ Where this translation has the sun, a newer one has Saturn; by our reckoning Saturn did pass from Virgo into Libra,
    as the Siamese count the signs, in the last days of that September.

@A 1600-5-3@961 | war | Toungoo
After two months before Toungoo hunger drives Naresuan's army home
“on Wednesday the 10th of the 4th waxing moon, the King reached Tong U, and he established his army about 30 sen from
    Tong U. After the army had been there for two months, a famine broke out and many people died for want of food. On
    Wednesday the 6th of the 6th waning moon the army of the King returned to Ayuddhya.”

@A 1601-6-30@963 | other | Ayutthaya
An eclipse of the sun is seen at Ayutthaya
“In 963, the year of the bull, in the seventh month there was an eclipse of the sun.”
~ By our reckoning it was the eclipse of the morning of 30 June 1601, when a third of the sun's breadth was hidden
    about half past eight.

@A 1601@963 | religion | Ayutthaya
Statues of Shiva and Vishnu are carried through Ayutthaya
“In that year statues of Siva and Narayana were received, and on one and the same day homage was paid to the four
    statues [of the Brahmanic gods] by being carried in procession.”

@A 1603@965 | war | Longvek
A Siamese army under the king's brother takes Cambodia
“in 965, the year of the rabbit, the army of the Vanguard was able to take Cambodia.”
~ The Vanguard, or Front Palace, was the title of the second king, Ekathotsarot.

@A 1605-1-6@966 | war | Pa Mok
Naresuan leaves on his last campaign, as Saturn enters the Archer; here the annals end
“In 966, the year of the dragon, on Thursday the 6th of the 2nd waning moon the King proceeded from Pa Mok by water
    and performed the ceremony of consecrating the arms at the place Ekaraj and established his army at Phra Lo. That
    day was very warm and it was one when Saturn was proceeding one degree to the sign of Sagittarius. At that time
    the King made a journey and arrived at the capital city at Thung Don Keo.”
~ It was the 3rd day of the waning moon, not the 6th, as the weekday shows. By our reckoning Saturn had indeed just
    entered Sagittarius, as the Siamese count the signs. The king died on the way in April 1605.

@A 1680-4-10@1042 | culture | Ayutthaya
King Narai orders the old records of Ayutthaya to be brought together in one history
“In the year of the monkey, Chulasak 1042, on Wednesday the 12th of the 5th waxing moon, His Majesty was pleased to
    give orders to produce the records formerly written by Phra (Hora) and such other records as could be found in the
    Library and also the Phongsavadan and to incorporate all in this ‘History’ and to copy and arrange them according
    to dates up to the present time.”
~ So these annals came to be. The manuscript was found in a private house in 1907.

@J 1681@1043 | religion | Wat Chulamani
King Narai sends Wat Chulamani a cloth with the Buddha's footprint, to be cut in stone
“Hluang Siddhi, the Royal Page, received His Majesty's command, and Hmün Rajsanghakari got written instructions and
    cloth to be given to the Phra Guru Dharmatrailokanarth … the head priest of Wat Chulamani, for making an
    impression of the footprint, which according to His Majesty's orders should be kept in Wat Chulamani as an object
    of worship”

@W 1573@934 | death | ~Kamphaeng Phet
Burma's best general dies in exile in Siam, banished for one campaign that failed
“King Kyawdin Nawrata was very angry with Binnya Dala. He was not even permitted to return to Hanthawadi but was given
    five attendants and made to reside at a place called Zanet in Siamese territory … Poor Binnya Dala did not long
    survive to enjoy the kindly interest taken in him by the King of Yodaya, as he died about a month after his
    arrival at Kaman-paik.”
~ Zanet was unhealthy, and the king of Ayutthaya took pity on him. He had counselled Bayinnaung in all his wars, and
    had failed to set a king of Burma's choice over Laos. A Mon by birth, he also wrote the story of King Razadarit in
    Burmese.

@W 1573@935 | culture | Pegu
The lord of Nan sends the king of Burma a white elephant
“the arrival at Hanthawadi of a white elephant from Anan (Muang Nan) on Wednesday the 7th. of waning Thadingyut, Chula
    Sakkaraj 935, (October A. D. 1573)”

@W 1574@936 | violence | ~Vientiane
The king of Laos has thirty doubtful nobles shot with cannon and leaves his capital
“he surrounded over thirty dissentient and probably disaffected nobles with forty elephants and some troops, and
    killed them with shot and shell from an artillery fire. After this deed of heartless execution he left the town of
    Linzin.”
~ He was a general, Sen Soulintha, who had taken the throne after King Setthathirath's death; the Burmese were on
    their way.

@W 1574@936 | politics | ~Vientiane
Notices at every crossroads tell the Lao that the Burmese have only come to bring them a king
“at every crossing of roads His Burman Majesty had written proclamations posted up. In the proclamations he declared
    that the object of his invasion of Linzin was, not to destroy Linzin and lay waste the country, but to put Uparit
    on the throne, who was a lineal descendant of the royal house of Linzin.”
~ Uparit had been a captive at Pegu since 1565.

@W 1575@937 | politics | Vientiane
“You should love your subjects”: Burma gives Laos a king, and Pegu's weights and measures
“Because I look upon you, Uparit, as one of my own sons, I have come here myself to place you on the throne of Linzin.
    If you love me, you should love your subjects; and if you would promote my interests, you should have at heart the
    welfare and prosperity of your subjects. … Before leaving, King Kyawdin Nawrata fixed the weights and measures and
    made them the same as those in use in Hanthawadi.”
% in the spring of 1575

@W 1576@938 | war | ~Mogaung
Snow in the passes ends the king of Burma's hunt for the lord of Mogaung
“it was found impossible for the pursuers to proceed without very great hardship in a mountainous country where the
    passes were blocked with snow drifts and the mists and fog did not clear up till noon.”
% in the first months of 1576

@W 1576-7-16@938 | religion | Pathein
A ship from Ceylon brings the king of Burma a tooth of the Buddha
“there arrived at the port of Pathein (Eng. Bassein) on Monday the 3rd of waning second Wazo 938 (A. D. 1576), two
    vessels despatched by King Dhammapala of Theingo island (Ceylon), one conveying the tooth relic of Buddha, and the
    other, presents for the King of Burma.”
~ Portuguese writers call it a fraud: at Goa in 1561 what was held to be the tooth had been ground to dust, though the
    king of Pegu offered a great sum for it.

@W 1576@938 | war | ~Kotte
Burma sends Ceylon 2,500 picked men, who overawe the island by eating raw meat
“a force of 2500 men chosen for their valour, daring, fierceness and invulnerability from such weapons as swords,
    spears, and arrows. … This small force sailed in five vessels and simply overawed the people of Ceylon by
    simulating great ferocity by devouring raw meat and displaying feats of skill with the weapons of war.”
= a force of 2500 men chosen for their valour, daring, fierceness and invulnerability
= This small force sailed in five vessels and simply overawed the people of Ceylon by simulating great ferocity by
= devouring raw meat and displaying feats of skill with the weapons of war
~ The king who had sent the tooth had asked for help against his rivals.

@W 1579@940 | death | Chiang Mai
The queen who ruled Chiang Mai for the Burmese dies; a Burmese prince takes her place
“She must have continued to reign till the year 940 (A. D. 1578), when on Wednesday the 5th of waxing Tabodwe
    (February) she died.”
% about the turn of 1578 to 1579
~ She was the last of the old royal line.

@W 1579@941 | politics | Pegu
Before eleven abbots King Bayinnaung gives his two sons a ring each, so that they keep peace
“His Majesty then took off two rings from his finger and gave one each to his two sons, enjoining them to wear them
    always as mementoes, and saying that in future when external foes or internal enemies threatened them, or tried to
    sow discord between them, to look at the ring and recollect the injunction he had given on that occasion.”
% in the spring of 1579
~ The elder was to be king of Burma, the younger was going to rule Chiang Mai. Twenty years later he had fallen away
    from his brother.

@W 1581@942 | religion | Pegu
Copies of the whole Buddhist scriptures go out from Pegu to all the empire, and to Ceylon
“King Kyawdin Nawrata had several copies of the ‘Tripitaka,’ and the commentaries, made by priests learned in the
    Buddhist Scriptures, and a copy each was sent to the following places … A copy of the ‘Tripitaka’ together with
    the commentaries was also sent to Ceylon.”
~ Ayutthaya, Chiang Mai, Laos and Cambodia were among the places.

@W 1581-10-10@943 | death | Pegu
King Bayinnaung of Burma dies: pagodas glow, boats go in the streets and it rains jewels
“When he was about to die, the Mahazedi pagoda, built by him, and the Kyaikko pagoda sent out an effulgence, so great
    a flood arose that boats could be used within the city, a rain of precious stones fell at a place called Depathwe,
    the mountains gave off vapour and dew fell heavily.”
~ He left 97 children and an empire from Manipur to Laos that fell apart within twenty years.

@W 1583 | politics | Pegu
A prince's wife sends her father at Ava a blood-stained cloth, and it comes to war
“the lady's forehead collided with the edge of the couch, drawing blood. She took the incident to heart, carefully
    packed and sealed the cloth with which she wiped away the blood and sent it to her father at Ava, together with a
    letter.”
%~ about 1583
~ Her husband, the crown prince of Burma, preferred another wife. Her father, the king of Ava, rose against King
    Nanda.

@W 1584@946 | battle | Ava
Two kings fight it out in person at Ava; the loser flees toward China and dies on the way
“there was no battle between the opposing armies, but a personal encounter between His Majesty of Hanthawadi and the
    King of Ava, in which the latter was worsted, and obliged to flee to Chinese territory with a following of about
    2,000 men. The unfortunate king fell ill on the way and died at a place called Kanti.”

@W 1584@946 | politics | ~Pegu
Called to help against Ava, Naresuan marches on Pegu itself and goes home with captives
“instead of proceeding in the direction of Ava, he veered round towards Hanthawadi. The Maha Upayaza sent word to him
    to march on to Ava, but he persisted in his march on to Hanthawadi. … He broke up camp and returned by way of
    Mottama, capturing and taking away with him many men from the towns to the East of Hanthawadi.”
~ From then on Siam was independent again.

@W 1586@948 | battle | ~Ayutthaya
Naresuan sees at a glance which wing of the Burmese is weak, and breaks their army there
“he discerned in an instant that the position of the right wing of the enemy was strong, and that of the left, weak.
    Like a skilful general and an experienced fighter, he concentrated his attack first on the weak point of the
    Burmese, the left wing, which was entirely put to rout.”
% in the summer of 1586
~ The Burmese chronicle does not stint its praise of the enemy.

@W 1587@948 | war | Ayutthaya
Before Ayutthaya the Burmese run out of food sooner than the city, and go home
“After a siege of about five months, instead of the besieged being compelled to surrender for want of provisions, the
    besiegers found they had run short of provisions. Moreover, sickness, more dreadful than any human foe, visited
    the Burmese army and claimed many victims.”
% in the spring of 1587

@W 1590@952 | battle | ~Suphan Buri
Naresuan hides sixty elephants in the woods and lures a Burmese army into the trap
“He placed the weak portion of his army on the road to Lagun to act as a decoy, while he himself with sixty nobles and
    sixty of his best elephants lay in ambush in the forest close by. … The Siamese forces which acted as decoy
    retreated followed by the unsuspecting Burmese, when at the right moment, Bra Narit came out from the ambuscade
    and fought the enemy fiercely. The Burmese were put to utter rout.”
% in the winter of 1590–91
~ Lagun is here a town near Suphan Buri, not Lampang, which the book calls so too: Siam's annals have the army come by
    Kanchanaburi.

@W 1591@953 | culture | Pegu
Pegu pulls down its gates and towers and builds new ones after those of Ayutthaya
“In the same year the King of Hanthawadi ordered all the gates, battlements, and towers of the city to be demolished,
    and to be rebuilt on the model of those round the city of Yodaya.”

@W 1593@954 | battle | ~Nong Sarai
The Burmese tell the duel otherwise: a mad elephant and a gunshot kill their crown prince
“the elephant, instead of charging the enemy, turned round on the elephant ridden by the Maha Upayaza and charged it
    so vigorously that the Maha Upayaza had to fight very hard to resist the onslaught of the almost maddened animal.
    … At the same time, a shot from one of the guns of the enemy killed the Maha Upayaza, but he was held up by the
    rider behind him, while the elephant was made to lean against a tree, and it was thus prevented from falling
    down.”
~ In Siam's annals King Naresuan kills him in single combat, on 18 January. The Burmese have the battle just outside
    Ayutthaya.

@W 1593@954 | death | Pegu
Burma's crown prince comes home dead, filled with quicksilver, in a coffin of mango wood
“a quantity of quick-silver was poured into the dead body of the Maha Upayaza which was then put into a coffin made of
    the wood of the mango tree. The whole army returned carrying the corpse of their commander-in-chief”
% in March 1593

@W 1593@955 | violence | Pegu
The king of Burma has Mons put to death on suspicion; many flee to Siam and Arakan
“His Majesty's suspicions and fears being aroused against all the Talaings, he caused many of them to be arrested and
    put to death. … many migrated to Rakaing, Yodaya, and Zinme.”
% at the end of 1593
~ Talaings is the old Burmese name for the Mons. A Mon governor had rebelled.

@W 1594@956 | revolt | Moulmein
Moulmein rises and with Siam's help beats a Burmese army; a commander is punished to death
“This force was defeated by the Talaings who were supported by the Siamese, and was obliged to retreat. The King of
    Toungoo was severely reprimanded, while Thiri Damathawka, one of the brigade commanders, was so severely punished
    that he died in consequence.”

@W 1595@957 | war | Pegu
Naresuan lifts the siege of Pegu on New Year's day and leads many Mons away to Siam
“therefore raised the siege on the day of Thingyan (Songkran) in the month of Tagu (April), and returned by way of
    Mottama, taking away with him many Talaings (Mons) from the districts lying on the east of the Burmese capital.”
~ Siam's annals put the siege a year later, in the winter of 1595–96.

@W 1596@958 | disaster | Pegu
Rats in vast numbers come from the west and eat up the grain of Pegu; rice grows dear
“Hanthawadi was visited by an immense number of rats that came over from the west. Minye-Kyawzwa got his men to kill
    them, but it was beyond their power to destroy them all, and the rodents that escaped destruction caused such a
    devastation among the granaries and stores of grain that, within a month, food stuff became very scarce, and the
    price of rice rose to one hundred pieces of copper per basket.”
~ The book prints 1586 beside the Burmese year, a slip.

@W 1597@958 | war | Syriam
The fleet of Arakan, over 500 war boats, takes Syriam, the port of Pegu
“in Tabaung 958 (March A. D. 1597) the eldest son of the King of Rakaing arrived at Than-lyin (Syriam) with over 500
    war vessels. Than-lyin was captured and occupied by the Arakanese army.”

@W 1599-12-19@961 | ruler | Pegu
Left even by his heir, the king of Burma gives up Pegu and asks only to pray in peace
“he offered to abdicate the throne, asking only that he might be permitted to live in peace, observing religious
    practices and duties. The King of Toungoo accordingly took possession of the throne of Hanthawadi, and ascended it
    as supreme king, on Sunday the 4th of waxing Pyatho 961”

@W 1600@961 | disaster | Pegu
The Arakanese burn the golden palace and the monasteries of Pegu
“on the approach of the Siamese, they consigned to the flames all the big and splendid buildings, edifices and
    monasteries, starting with the golden palace itself.”
% early in 1600
~ They were allies of the new lord of Pegu, the king of Toungoo, who had gone home.

@W 1600@961 | war | Toungoo
Naresuan asks for the captive king of Burma, to worship him “like a Buddha”; Toungoo refuses
“he had come, not with the intention of fighting His Majesty of Toungoo, but with the object of asking for the person
    of His Majesty the late King of Hanthawadi, as he was desirous of worshipping him like a Buddha. The King of
    Toungoo sent a reply very much in the same style, saying that it was not only His Majesty of Yodaya who was
    desirous of worshipping His Majesty of Hanthawadi like a Buddha, but that he also was equally desirous of paying
    the same sort of homage to his brother, and for that reason he had brought him to Toungoo.”
% in the spring of 1600

@W 1600@962 | war | Toungoo
The Siamese drain the moat of Toungoo by a channel that long keeps their name
“He cut a channel from the moat and drained the water in it, into the Paung-laung river. The Burmese historians said
    that the channel was known as the Yodaya channel, up to the time of their compiling the history.”
% in the spring of 1600
~ The siege was lifted on 6 May by this book, on 3 May by Siam's own annals.

@W 1600@962 | violence | Toungoo
The captive king of Burma is secretly put to death by the prince of Toungoo, a poet
“did not long survive his fall and abdication, being secretly put to death by the machinations of Nat-Shin-Naung, on
    the 10th. of waning Tazaungmon 962 (November A. D. 1600).”
~ The dead king was Nanda. Natshinnaung's verses are still read in Burma; he was put to death himself at Syriam in
    1613.

@W 1597 | violence | Prome
To escape his servant's knife the king of Prome leaps from his barge and drowns
“An attempt to assassinate the King of Prome was made by one of his personal attendants, while he was about to start
    for Ava, and in trying to get away from his assassins, he jumped from his royal barge into the river and was
    drowned.”
%~ about 1597

@W 1605@966 | death | ~Mueang Hang
Naresuan of Siam falls ill and dies on the march against Ava
“King Bra Narit of Yodaya marched an army of twenty brigades, via Zinme, to invade Ava; but owing to the power of the
    Burmese Monarch, the King of Yodaya fell ill suddenly, and died at Maing-Hin, a provincial town of Zinme.”
~ Maing-Hin is Mueang Hang, on today's border of Burma and Thailand. The day is usually given as 25 April 1605.

@W 1603@965 | war | Syriam
A Portuguese captain holds Arakan's crown prince until the king addresses him as a king
“In his message, the King of Arakan addressed Nga-zin-ga as his subject (lit: slave), and this was objected to by the
    foreigner who demanded to be addressed as an independent king, and made the compliance of his demand as the
    condition of the release of his prisoner.”
~ Nga-zin-ga is Filipe de Brito, whom Arakan had sent to hold Syriam with three ships and 2,000 men.

@W 1607 | religion | Syriam
De Brito strips the Buddhas of Lower Burma, melts them down and sells the gold leaf
“He removed the precious stones with which the images were adorned, melted down the gold and the silver, and beat them
    into leaves which he sold to traders calling at the ports.”
%~ in the years about 1607

@W 1612@974 | war | Toungoo
De Brito's Portuguese plunder and burn Toungoo and carry off its king
“The ‘kalas’ stayed about ten days in Toungoo, during which time they plundered and pillaged to their hearts' content,
    and reduced to ashes the palaces and many other buildings. They then returned to Than-lyin with their booty,
    taking with them the unfortunate King of Toungoo.”
% in August 1612

@W 1613@974 | war | Syriam
Red-pepper water and boiling wax keep the Burmese out of Syriam, until a mine opens it
“the storming parties were always foiled in their attempts by the defenders pouring down red-pepper water and
    (boiling) wax of the dammer bee, in addition to using fire arms. … men were sent into the mine to haul the base of
    the wooden palisades by ropes, and by this means three posts were laid low, and a breach effected.”
% in the spring of 1613

@W 1613@974 | violence | Syriam
De Brito is impaled before his own house; his Portuguese are sent to live at Ava
“ordered to be impaled in front of his own house, and to be exposed to the view of the public. The principal reason
    given for his execution and the mode of carrying it out, was that he was heretic and a sacrilegious despoiler of
    pagodas. … men and women of Nga-zin-ga's nationality, including his own kith and kin, were sent up to Ava and made
    to reside there.”
% in the spring of 1613
~ They were four to five hundred; their descendants, the Bayingyi, still live in villages of Upper Burma.

@W 1614@976 | war | ~Chiang Mai
Felled trees bar the king of Burma's road to Chiang Mai; hill people show him a way
“His march was so slow on account of big trees and bamboos felled across the way to impede his advance, that he had to
    enlist the services of the hill Lawas to show him the way.”

@W 1614@976 | war | Lampang
Sixty bullock loads of rice save a starving Burmese army before Lampang
“Fortunately for the starving army, the governor of Anan arrived a few days later to tender his submission, bringing
    with him sixty bullock loads of rice.”
~ For this the lord of Nan was made ruler of Chiang Mai.

@W 1628@990 | violence | ~Pegu
Threatened with being fried alive, a prince murders his father, the king of Burma
“he simply frightened his son by threatening that he would be fried alive. The terrified prince thought his father
    really meant what he said, and consequently planned the assassination to escape a dreadful death.”
% in the summer of 1628
~ The son had been too close to one of his father's concubines. The king is remembered as Anaukpetlun, ‘the King who
    passed away on the west side’.

@P 1620 | politics | Pegu
Anyone wronged may strike the bell at the palace gate of Pegu, and the king will hear
“A handsome bell was cast and hung at the palace gate, on which was an inscription in the Burmese and Talaing
    languages, exhorting complainants to strike the bell and the king would hear their cry.”
%~ in the years about 1620
= A handsome bell was cast and hung at the palace gate
= exhorting complainants to strike the bell and the king would hear their cry
~ The king was Anaukpetlun; the book gives no year.

@W 1629 | violence | Pegu
The son who killed the king of Burma is put to death by his uncle
“He went to Hanthawadi, and on arrival, ordered the execution of Minye Deikba, saying that a parricide deserved no
    considerate treatment.”
% in 1629

@W 1648-8-27@1010 | death | Kaunghmudaw
King Thalun dies before his great white pagoda is finished, as had been foretold
“enshrined in it an image of Buddha cast in pure gold, equal to his own weight. It was predicted that he would not
    live to finish the pagoda, and the prediction proved true, as he died on Thursday the 10th of waxing Tawthalin
    1010 (September 1648 A. D.), before the ‘ti’ (umbrella) was put on the pagoda.”

@W 1661@1022 | disaster | Ava
Soldiers starve at Ava while the king's concubines sell rice at exorbitant prices
“The unpaid levies from the outlying provinces, summoned to Ava for the defence of the capital, found it impossible to
    maintain themselves, when rice was sold at exorbitant rates by the King's concubines. Many were actually
    starving.”
% in 1660 and 1661
~ The enemy were followers of the last Ming emperor of China, who had fled to Burma. The army made the king's brother
    king.

@W 1661@1023 | violence | ~Chindwin
The deposed king of Burma, his queen, son and grandson are drowned in the Chindwin
“On the advice of his ministers, the King sanctioned the execution of his deposed brother, his chief queen, son and
    grandson, by drowning them in the Chindwin river.”

@W 1663@1025 | battle | ~Martaban
A Siamese prince is killed on the march to Martaban, his gold-decked elephant taken
“He was killed in the fight, and the elephant on which he met his death was captured, together with its golden
    trappings.”
~ The chronicle calls him Binnya Win, the crown prince. King Narai of Siam is not otherwise known to have had a son.

@W 1664@1026 | war | Chiang Mai
The people of Chiang Mai camp in the jungle and wear the Siamese garrison down
“The inhabitants did not attempt to regain the city, but remained in camp out in the jungle. They, however, kept on
    harassing foraging parties of the Siamese, and killing whosoever fell into their hands. … They therefore returned
    to Yodaya, taking away whatever was valuable, found in the city.”
% in 1663 and 1664

@W 1680@1041 | revolt | Salin
Siamese settled at Salin in Upper Burma rise in revolt
“A number of Siamese had been made to settle down in the town of Salin. In Tabaung 1041 (March 1680), they rose in
    revolt and a force had to be sent from the capital to suppress the rising.”

@W 1695@1057 | politics | Ava
A Siamese nobleman enters Burma's service with a hundred men and five elephants
“A Siamese nobleman of the name of Thalawut, together with about one hundred men and five elephants, arrived at the
    Burmese capital in Wagaung 1057 (August 1695), and requested to be taken into the service of the Burmese King.”

@W 1710@1071 | politics | Ava
A Lao nobleman brings a thousand men and twenty elephants into Burma's service
“a nobleman from Linzin arrived at Ava with about 1000 men and 20 elephants, and requested to enter the service of the
    Burmese King.”
% about January 1710
~ The book prints ‘Jan. 1709’ beside the Burmese year, a slip.

@W 1727@1089 | revolt | Chiang Mai
Chiang Mai rises against Burma's taxes, kills the governor and elects a king of its own
“the people of Zinme rose in rebellion, and killed the Burmese governor and officers of the garrison, on account of
    the oppressive taxes and tolls levied by these officials; they elected a man by the name of Kanan Deikba as their
    King.”
~ The book prints 1725 beside the Burmese year, a slip.

@W 1728@1089 | violence | ~Chiang Mai
Bribed officers, to be punished with molten silver down the throat, take poison
“he sent a small force to punish the offenders, by pouring molten silver down their throats. The officers became aware
    of their fate, and they committed suicide by taking poison.”
%~ about 1728
~ They had won Chiang Mai back for Burma and left it again for money.

@W 1731@1093 | battle | ~Chiang Mai
Chiang Mai beats a Burmese army in a defile; monks save its officers from execution
“the Burmese army being entirely defeated and put to rout, when attacked, in a narrow defile, by the forces from
    Zinme. The Burmese monarch was highly incensed and ordered the wholesale execution of all the officers. This order
    was, however, commuted, on the intercession of Buddhist priests, to one of degradation and banishment to an
    unhealthy place.”

@W 1730 | other | Ava
A Siamese doctor makes a sandbank rise by magic and saves the river bank of Ava
“the north-east corner of the city of Ava had been gradually wearing away by the erosion of the river. By the
    employment of cabalistic squares and ‘mantras,’ a Siamese doctor caused a sandbank to appear opposite the place
    where the bank of the river was being encroached upon, and thereby diverted the current, and prevented further
    erosion.”
%~ about 1730
~ The chronicle gives no year; it stands between 1727 and 1733.

@W 1739@1101 | revolt | Pegu
The governor of Pegu makes himself king at the feast for his daughter's ear-boring
“on the pretence of giving a feast in honour of the ear-boring ceremony of his daughter, he assembled a number of
    officials and non-officials. He then compelled the assembled people, to take the oath of allegiance to him, and
    those who refused to take the oath were put to death.”
~ His own officers soon killed him.

@W 1746@1108 | politics | Ava
A Siamese embassy brings many presents to Ava; the chronicle does not say what it wanted
“In the year 1108 (A. D. 1746), an embassy from Yodaya arrived at Ava, bringing many presents from the King of Yodaya.
    … nothing is mentioned of the contents of the letter, the objects of the embassy, and the effect it had on the
    relations of the two countries.”

@W 1747@1109 | politics | Sittaung
The king of Pegu goes elephant hunting and never comes home
“he thought that if he were to return to the capital, he would be ‘like a fish caught in a net.’ The nobles begged and
    implored him to return, but he stood firm. At last, taking with him about 300 men, 100 horse, and 10 elephants, he
    went away to Zinme.”
~ In Siam he was put in chains and sent to China; after long wanderings he ended his days at Chiang Mai.

@W 1747@1109 | ruler | Pegu
An elephant keeper is made king of Pegu under threat of death
“Binnya Dala, at first, refused to accept the high honour conferred on him by his companions, and it was only on the
    threat of forfeit of his life, that he consented to be king. … this Binnya Dala had come from Zinme, as an
    elephant keeper, with the elephants taken away thence to Ava.”
~ He was the last king of the Mons.

@W 1752@1113 | war | Ava
Ava falls to the Mons of Pegu, its defenders too starved to hold their weapons
“The defenders were so feeble and weak, owing to starvation, that many of them were not able even to keep hold of
    their weapons. The Burmese king and his family were captured, and the town was given up to plunder.”
% in March 1752

@W 1754@1116 | violence | Pegu
The last king of the old Burmese line is drowned at Pegu with some of his children
“on the pretext that he had planned a conspiracy, in company with some of his old Burmese officials and attendants, he
    and some of his children were drowned in the river.”
~ By then a village headman, Alaungpaya, was winning Burma back from the Mons.
'''


if __name__ == '__main__':
    main()
