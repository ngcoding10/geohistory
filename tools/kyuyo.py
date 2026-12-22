#!/usr/bin/env python3
"""The Ryukyu kingdom, 1259-1876, from the Kyūyō (球陽記事), its Chinese chronicle (compiled at Shuri from 1743 on and
kept up to 1876), the text on Chinese Wikisource (public domain).

The chronicle tells the kingdom year by year, under the years of its kings.  A volume's entries are its paragraphs
(entries()): the first of a year begins with the year of the reign (二十九年，改修中山世譜。…), the others follow it.
The year of a reign's first year (即位元年) is the Chinese era's, which the text gives beside it (明成化六年庚寅), with
its sexagenary name; for King Shō Nei the name is a slip (乙丑 for 己丑), and the era's year, 1589, is taken (KINGS).

Most entries are appointments, rites and praise of villagers, so what is taken was chosen by hand from all 2,356
entries: the famines, epidemics, storms, floods, droughts, hail, earthquakes, tsunamis, fires and landslides of the
islands, and the events that made the kingdom: its kings, the envoys of China who invested them, its wars and tribute,
the first building of its temples, gates and quarters, the crops and arts that came in, and the foreign ships that
called.  Each entry of PICKS names the entry by its year and a phrase of it that no other entry of the year has (the
tool stops when it is not found exactly once), and gives the English label, the place, the kind, the lunar date with
its Gregorian day when the entry gives one, and a note where the entry needs one: a disaster told years later, a date
that is only an era, a ship we name from its own country's record.  The year of an entry whose lunar day falls in the
next Gregorian year is that next year.  The labels, places and notes are ours.  A disaster is dropped when our events
already tell one of its kind in its year within 150 km (300 km for an earthquake).

Output tools/curated/added/kyuyo.json, ids tp1ry{year}x{n}.

    python3 tools/kyuyo.py --data data [--out FILE]
"""
import collections
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fetch  # noqa: E402
import songshi_wuxing as S  # noqa: E402  (distances)

TOOLS = os.path.dirname(os.path.abspath(__file__))
BOOK = '球陽記事'
IDS = 'tp1ry'
NUMS = ['一', '二', '三', '四', '五', '六', '七', '八', '九', '十', '十一', '十二', '十三', '十四', '十五', '十六', '十七',
        '十八', '十九', '二十', '二十一', '二十二', '二十三', '二十四']
CN = {'元': 1, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}

# The first year (即位元年) of each king's reign and his name.
KINGS = {'舜天王': (1187, 'Shunten'), '舜馬順熙王': (1238, 'Shunbajunki'), '義本王': (1249, 'Gihon'),
         '英祖王': (1260, 'Eiso'), '大成王': (1300, 'Taisei'), '英慈王': (1309, 'Eiji'), '玉城王': (1314, 'Tamagusuku'),
         '西威王': (1337, 'Seii'), '察度王': (1350, 'Satto'), '武寧王': (1396, 'Bunei'), '尚思紹王': (1406, 'Shō Shishō'),
         '尚巴志王': (1422, 'Shō Hashi'), '尚忠王': (1440, 'Shō Chū'), '尚思達王': (1445, 'Shō Shitatsu'),
         '尚金福王': (1450, 'Shō Kinpuku'), '尚泰久王': (1454, 'Shō Taikyū'), '尚德王': (1461, 'Shō Toku'),
         '尚圓王': (1470, 'Shō En'), '尚宣威王': (1477, "Shō Sen'i"), '尚眞王': (1477, 'Shō Shin'),
         '尚清王': (1527, 'Shō Sei'), '尚元王': (1556, 'Shō Gen'), '尚永王': (1573, 'Shō Ei'), '尚寧王': (1589, 'Shō Nei'),
         '尚豐王': (1621, 'Shō Hō'), '尚賢王': (1641, 'Shō Ken'), '尚質王': (1648, 'Shō Shitsu'),
         '尚貞王': (1669, 'Shō Tei'), '尚益王': (1710, 'Shō Eki'), '尚敬王': (1713, 'Shō Kei'),
         '尚穆王': (1752, 'Shō Boku'), '尚溫王': (1795, 'Shō On'), '尚成王': (1803, 'Shō Sei'), '尚灝王': (1804, 'Shō Kō'),
         '尚育王': (1835, 'Shō Iku'), '尚泰王': (1848, 'Shō Tai')}
# The accessions our events do not tell yet, whose year the chronicle gives.
CROWNED = ['英祖王', '大成王', '英慈王', '玉城王', '西威王', '察度王', '尚思紹王', '尚忠王', '尚思達王', '尚金福王',
           '尚泰久王', '尚德王', '尚圓王', '尚宣威王', '尚眞王', '尚元王', '尚永王', '尚豐王', '尚賢王', '尚質王', '尚貞王',
           '尚益王', '尚敬王', '尚穆王', '尚成王', '尚灝王', '尚育王']

# key: (longitude, latitude, 1 when the point only stands for the place).  From Wikidata (CC0), but those set by hand.
PLACES = {
    'Shuri': (127.7195, 26.217, 0), 'Urasoe': (127.7323, 26.2466, 0), 'Naha': (127.6792, 26.2122, 0),
    'Kume village': (127.6758, 26.2174, 0), 'Tomari': (127.687, 26.2234, 0), 'Nakijin': (127.9303, 26.6908, 0),
    'Katsuren': (127.8789, 26.3298, 0), 'Nakagusuku': (127.8014, 26.2839, 0), 'Nanzan': (127.6889, 26.1278, 0),
    'Shureimon': (127.7169, 26.2181, 0), 'Sonohyan': (127.7174, 26.2181, 0), 'Enkaku-ji': (127.7194, 26.2183, 0),
    'Bengadake': (127.729, 26.2145, 1), 'Tsuji': (127.669, 26.218, 1), 'Tsuhako': (127.775, 26.167, 1),
    'Okuyama': (127.675, 26.203, 1), 'Omine': (127.646, 26.195, 1), 'Gima': (127.668, 26.208, 1),
    'Yogi': (127.69, 26.205, 1), 'Haneji': (127.99, 26.62, 1), 'Yagaji': (128.01, 26.66, 1),
    'Miyako': (125.3189, 24.7794, 0), 'Irabu': (125.1908, 24.8317, 0), 'Tarama': (124.7, 24.6578, 0),
    'Ishigaki': (124.1852, 24.3445, 0), 'Sakieda': (124.07, 24.44, 1), 'Hirakubo': (124.31, 24.60, 1),
    'Taketomi': (124.0878, 24.3247, 0), 'Iriomote': (123.81, 24.34, 0), 'Yonaguni': (122.9872, 24.4547, 0),
    'Kume': (126.7708, 26.3544, 0), 'Aguni': (127.2267, 26.5822, 0), 'Iheya': (127.969, 27.0392, 0),
    'Torishima': (128.2264, 27.8742, 0), 'Amami': (129.3667, 28.2833, 0), 'Kikai': (129.97, 28.32, 0),
    'Kunigami': (128.178, 26.7457, 1), 'Ogimi': (128.12, 26.70, 1), 'Motobu': (127.8978, 26.6575, 1),
    'Nago': (127.9776, 26.5916, 1), 'Kawata': (128.16, 26.65, 1), 'Kin': (127.926, 26.4562, 1),
    'Onna': (127.8536, 26.4974, 1), 'Yomitan': (127.76, 26.41, 1), 'Kadena': (127.7553, 26.3616, 1),
    'Chatan': (127.7639, 26.32, 1), 'Awase': (127.83, 26.31, 1), 'Gushikawa': (127.8574, 26.3792, 1),
    'Yonashiro': (127.89, 26.35, 1), 'Hama': (127.95, 26.33, 1), 'Sashiki': (127.7895, 26.1624, 1),
    'Kochinda': (127.7186, 26.1582, 1), 'Tomigusuku': (127.6813, 26.1772, 1), 'Itoman': (127.69, 26.10, 1),
    'Yoza': (127.685, 26.11, 1), 'Nakagami': (127.80, 26.35, 1), 'Ozato': (127.755, 26.17, 1),
    'Haebaru': (127.7285, 26.1911, 1),
    'Noguni': (127.746, 26.37, 1), 'Fuzhou': (119.30, 26.07, 0), 'Min mouth': (119.70, 26.12, 1),
    'Matsu': (119.93, 26.20, 1), 'Dinghai': (119.80, 26.27, 1), 'Guangdong': (114.0, 22.3, 1),
    'Nanjing': (118.796, 32.06, 0),
}

# (year of the entry, phrase, label, place, kind, options): when, the lunar date (month/day); greg, its Gregorian day;
# year, the event's own year when the entry tells it later; start, where the quotation starts; note, what to add.
PICKS = [
    (1259, '讓位英祖', 'Famine and an epidemic in Ryukyu; King Gihon gives up the throne to Eiso', 'Shuri', 'epidemic',
     {'start': '饑饉頻加', 'note': 'Half of the people died of them, the chronicle says.'}),
    (1261, '始築墳墓于浦添', 'The first royal tombs of Ryukyu are built at Urasoe (Urasoe Yōdore)', 'Urasoe',
     'founding', {}),
    (1261, '一僧名禪鑑', 'Zenkan, the first Buddhist monk in Ryukyu, founds Gokuraku-ji at Urasoe', 'Urasoe', 'religion',
     {'year': 1265, 'about': 1, 'note': 'The chronicle sets it in the years Xianchun (1265-1274).'}),
    (1264, '伊比屋等島皆始入貢', 'Kume, Kerama and Iheya send their first tribute to King Eiso', 'Kume', 'politics', {}),
    (1266, '大島等處皆始來朝入貢', 'Amami Ōshima and the islands of the north send their first tribute to King Eiso',
     'Amami', 'politics', {}),
    (1286, '卒擄一百三十人而返', 'A Yuan force lands in Ryukyu and carries off 130 people', 'Naha', 'battle',
     {'year': 1296, 'start': '二十七年', 'ap': 1, 'note': 'The text of the entry says year 27 of King Eiso, but its '
      'table of contents says 37 (1296), in the reign of the emperor Chengzong, whom it names; the Yuan history '
      'dates the raid to 1297, and its Liuqiu may have been Taiwan.'}),
    (1372, '太祖遣行人楊載', "The Ming emperor's envoy Yang Zai comes to Okinawa; King Satto sends the first tribute",
     'Naha', 'politics', {}),
    (1376, '市馬及硫磺', 'The Ming envoy Li Hao buys horses and sulphur in Ryukyu', 'Naha', 'economy', {}),
    (1383, '諭知三山', 'The Ming emperor tells the three kings of Okinawa to end their war', 'Shuri', 'politics', {}),
    (1390, '宮古、八重山始来朝入貢', 'Miyako and Yaeyama send their first tribute to Chūzan', 'Miyako', 'politics', {}),
    (1392, '各遣王子弟入監', 'The first students from Ryukyu enter the Imperial College in Nanjing', 'Nanjing', 'culture',
     {}),
    (1404, '並封武寧為中山王', 'The Ming envoy Shi Zhong invests Bunei as King of Chūzan, the first investiture of Ryukyu',
     'Shuri', 'politics', {'note': 'The chronicle counts it the first of the investitures by China.'}),
    (1404, '暹羅國船隻抵國交易', 'A ship from Siam comes to trade in Ryukyu', 'Naha', 'economy', {}),
    (1410, '佐敷按司巴志起義兵討王罪', 'Hashi, the lord of Sashiki, overthrows King Bunei', 'Shuri', 'war',
     {'year': 1406, 'note': "The entry counts it in Bunei's 15th year, but its own table begins the reign of Hashi's "
      'father, Shō Shishō, in 1406.'}),
    (1414, '謀弑汪應祖', 'King Ōōso of Nanzan is murdered by his brother', 'Nanzan', 'violence', {}),
    (1415, '封他魯每為山南王', 'The Ming envoy Chen Jifang invests Taromai as King of Nanzan', 'Nanzan', 'politics', {}),
    (1416, '往征山北', 'Hashi of Chūzan takes Nakijin Castle; King Hananchi of Hokuzan kills himself', 'Nakijin',
     'battle', {'start': '巴志見北軍出城來'}),
    (1424, '創建下天妃廟', 'The Lower Tenpigū, a shrine of the sea goddess Mazu, is built at Naha', 'Kume village',
     'religion', {}),
    (1425, '封世子巴志為中山王', 'The Ming envoy Chai Shan invests Shō Hashi as King of Chūzan', 'Shuri', 'politics', {}),
    (1428, '榜曰中山', 'The Chūzan Gate is built on the way to Shuri Castle', 'Shuri', 'founding', {}),
    (1430, '賜王尚姓', 'The Ming emperor gives the kings of Ryukyu the surname Shō', 'Shuri', 'politics',
     {'start': '明宣宗遣正使', 'end': '賜王尚姓。'}),
    (1430, '創建大安禪寺', 'The Ming envoy Chai Shan founds the temple Daian-ji in Ryukyu', 'Naha', 'religion',
     {'start': '時柴山損資', 'end': '今不可考。', 'note': 'The chronicle does not know where it stood.', 'ap': 1}),
    (1433, '創建千佛靈閣', 'Chai Shan builds the Pavilion of a Thousand Buddhas in Ryukyu', 'Naha', 'religion',
     {'end': '亦不可考焉。', 'note': 'The chronicle does not know where it stood.', 'ap': 1}),
    (1441, '徃爪哇國', 'A Ryukyu ship sails to Java to buy pepper and sapanwood', 'Naha', 'economy', {}),
    (1451, '築長虹堤', 'The causeway Chōkōtei, with seven bridges, is built between Shuri and Naha', 'Tomari', 'founding',
     {'start': '爰公卿大夫'}),
    (1456, '始鑄天尊廟之鐘', 'King Shō Taikyū has the bell of the Tensonbyō cast at Naha', 'Kume village', 'culture', {}),
    (1457, '新鑄天妃二廟', 'Bells are cast for the two Tenpigū shrines and Manju-ji in Ryukyu', 'Kume village', 'culture',
     {}),
    (1458, '阿摩和利讒害護佐丸', 'Gosamaru, slandered by Amawari, dies at Nakagusuku Castle', 'Nakagusuku', 'violence',
     {'start': '王大驚，特命阿摩和利為大將'}),
    (1458, '夏居數奉旨攻滅阿摩和利', 'Uni-Ufugusuku takes Katsuren Castle and kills Amawari', 'Katsuren', 'battle',
     {'start': '王命夏居數為大將征討勝連'}),
    (1465, '始學造暦', 'Envoys of Ryukyu learn to make calendars in Fujian', 'Fuzhou', 'culture', {}),
    (1466, '王親自率軍征討奇界', 'King Shō Toku conquers Kikai with 2,000 men and 50 ships', 'Kikai', 'battle',
     {'when': '3/5', 'start': '二十八日，至奇界', 'end': '被虜受誅。', 'most': 260,
      'note': 'He sailed from Naha with fifty ships in the second month.'}),
    (1466, '名八幡宮', 'The shrine Asato Hachimangū and the temple Jintoku-ji are founded', 'Tomari', 'religion',
     {'start': '王命輔臣于射鳥處'}),
    (1467, '朝鮮王寄送方冊藏経', 'King Sejo of Joseon sends the Buddhist canon to Ryukyu', 'Naha', 'religion',
     {'note': 'Ryukyu had sent him parrots and peacocks.'}),
    (1469, '國人弑王世子', "The heir of King Shō Toku is killed; the lords choose Kanamaru as king", 'Shuri', 'violence',
     {'note': 'Kanamaru reigned as Shō En, from 1470.'}),
    (1472, '摘囬球人潜居福建', 'China sends home the Ryukyuans who had settled in Fujian', 'Fuzhou', 'politics', {}),
    (1502, '創建一堂于城外沼中', 'The Enkan Pond is dug at Shuri, with a hall for the Korean Buddhist canon', 'Shuri',
     'founding', {'note': 'The hall there today is the Bezaitendō.'}),
    (1503, '徃滿喇加國収買貢物', 'A Ryukyu ship bound for Malacca is wrecked on the coast of Guangdong', 'Guangdong',
     'economy', {}),
    (1508, '始建丹墀石欄及龍柱', 'The stone dragon pillars of Shuri Castle are set up', 'Shuri', 'founding', {}),
    (1509, '始制金銀簪', 'Hairpins of gold and silver mark the ranks of Ryukyu', 'Shuri', 'politics', {}),
    (1519, '創造園比武嶽石門', 'The stone gate of Sonohyan-utaki is built at Shuri', 'Sonohyan', 'founding', {}),
    (1519, '創造冕嶽石垣', 'The sacred grove of Bengadake at Shuri gets its walls and gate', 'Bengadake', 'religion', {}),
    (1522, '痛禁殉死', 'King Shō Shin forbids the killing of followers at burials', 'Shuri', 'politics',
     {'start': '至此聖主發政施仁'}),
    (1524, '始授武富大首里大屋子', 'Nishitō of Taketomi, builder of Sonohyan-utaki, becomes head of Yaeyama', 'Taketomi',
     'politics', {'start': '即擢為建造主取'}),
    (1524, '創建八重山公倉', 'The Kuramoto, the government house of Yaeyama, is founded on Taketomi', 'Taketomi',
     'founding', {'start': '西塘卜地武富島'}),
    (1537, '發兵征大島', 'Shuri sends troops to Amami Ōshima; Yuwan Ōya, slandered, hangs himself', 'Amami', 'war',
     {'start': '官軍上岸'}),
    (1557, '送還中國被掠金神等六名', 'Ryukyu sends home six Chinese carried off by pirates', 'Naha', 'politics', {}),
    (1571, '王統大軍徃征大島', 'King Shō Gen conquers Amami Ōshima with fifty ships', 'Amami', 'war', {}),
    (1579, '守禮之邦', "The gate of Shuri gets the sign 'Land of Courtesy' (Shureimon)", 'Shureimon', 'culture',
     {'start': '由是尚永王命法司'}),
    (1592, '首里西側謝名一族謀叛', 'The Jana family rebels at Shuri and is destroyed', 'Shuri', 'revolt', {}),
    (1597, '創建太平橋', 'The stone bridge Taiheibashi is built at Shuri', 'Shuri', 'founding', {}),
    (1603, '扶桑僧袋中至國', 'The Japanese monk Taichū comes to Naha; the Nembutsu chant begins in Ryukyu', 'Naha',
     'religion', {}),
    (1605, '総官野國自中華帶來蕃薯', 'Noguni Sōkan brings the sweet potato to Okinawa from China', 'Noguni', 'economy',
     {}),
    (1611, '王自薩州回駕本國', 'King Shō Nei comes home after two years held in Satsuma', 'Naha', 'politics', {}),
    (1611, '創建宮古山祥雲寺', 'The temple Shōun-ji is founded on Miyako', 'Miyako', 'religion',
     {'start': '薩州檢察使奉命來臨此島'}),
    (1612, '定十年一貢為例', 'China puts the tribute of Ryukyu at one in ten years after its conquest by Satsuma', 'Naha',
     'politics', {'start': '神宗命福建布司'}),
    (1623, '始製黑糖', 'Gima Shinjō has the first brown sugar of Ryukyu made', 'Gima', 'economy', {}),
    (1633, '屢有大風，五穀不登，民大饑饉', 'Storms, a failed harvest and famine in Ryukyu', 'Shuri', 'disaster', {}),
    (1639, '南蠻之人飄到八重山', "'Southern barbarians' land on Yaeyama and carry off a little girl", 'Ishigaki',
     'violence', {'note': 'In Japan and Ryukyu the word 南蠻 was used of Europeans who came by the south.'}),
    (1644, '始設烽火于各處', 'Beacon fires are set up on the coasts and islands of Ryukyu', 'Naha', 'politics', {}),
    (1650, '編修琉球世鑑', 'Haneji Chōshū writes the first history of Ryukyu, the Chūzan Seikan', 'Shuri', 'culture', {}),
    (1651, '並討還明印', 'The Qing envoy Xie Bizhen asks Ryukyu to give back the Ming seal', 'Naha', 'politics', {}),
    (1663, '悉學白糖、氷糖', 'Ryukyu learns to refine white sugar and rock sugar in Fujian', 'Fuzhou', 'economy', {}),
    (1665, '地震甚大，山岳盡響', 'A great earthquake in Okinawa', 'Shuri', 'disaster', {'kind': 'earthquake'}),
    (1667, '創建久茂地邑', 'The quarter of Kumoji is founded at Naha', 'Naha', 'founding', {'start': '康熙丁未'}),
    (1670, '瓦蓋國殿', 'The palace of Shuri Castle is roofed with tiles', 'Shuri', 'founding', {}),
    (1672, '創建辻、仲島二邑', 'The pleasure quarters of Tsuji and Nakashima are founded at Naha', 'Tsuji', 'founding',
     {'start': '是年，題請王命'}),
    (1673, '賊船十三隻自西南來', "Ryukyu's tribute ship beats off thirteen pirate ships near Dinghai", 'Dinghai',
     'battle', {'when': '3/18', 'greg': '4 May 1673', 'start': '癸丑三月初三日'}),
    (1676, '靖南王遣遊擊陳應昌招之', "Geng Jingzhong's rebels call on Ryukyu to join them; the king refuses", 'Naha',
     'politics', {'start': '是年，靖南王遣遊擊'}),
    (1685, '康熙壬戌，忽逢火災', 'Fire burns the three storehouses of Miyako', 'Miyako', 'disaster',
     {'year': 1682, 'kind': 'fire'}),
    (1687, '海潮漲退三次', 'The sea rises and falls three times by night at Yonashiro, Okinawa', 'Yonashiro', 'disaster',
     {'when': '9/16', 'greg': '21 October 1687', 'kind': 'tsunami',
      'note': 'It was the night after the great earthquake of Peru (20 October 1687).'}),
    (1691, '始賜「向」、「朝」兩字', 'The royal house of Ryukyu takes the surname Shō (向) and names in Chō (朝)', 'Shuri',
     'politics', {}),
    (1693, '康熙癸酉，屢次暴風', 'Storms and a failed harvest at Sashiki', 'Sashiki', 'disaster', {'kind': 'storm'}),
    (1695, '康熙甲戌秋七月間颶風陡作', 'A typhoon and its waves break the dyke of Naha harbour', 'Naha', 'disaster',
     {'year': 1694, 'kind': 'storm'}),
    (1696, '春三月間旱魃肆虐', 'Drought in Okinawa', 'Shuri', 'disaster', {'kind': 'drought'}),
    (1696, '宮古島有大地震', 'A great earthquake on Miyako', 'Miyako', 'disaster',
     {'when': '5/2', 'greg': '1 June 1696', 'kind': 'earthquake'}),
    (1697, '改修中山世譜', 'Sai Taku puts the history of Ryukyu into Chinese, the Chūzan Seifu', 'Kume village', 'culture',
     {}),
    (1702, '八重山之船要解貢米到葉壁山', 'A rice ship of Yaeyama is wrecked at Iheya in a storm', 'Iheya', 'disaster',
     {'when': '8/28', 'greg': '19 October 1702', 'start': '秋八月二十八日', 'kind': 'storm'}),
    (1709, '餓死于道塗者共計三千百九十九名', 'Famine in Okinawa: 3,199 die on the roads', 'Shuri', 'disaster',
     {'start': '本國連年凶荒', 'kind': 'famine'}),
    (1712, '斬處赤田神及夫仁德', "A shamaness of Shuri, called the god of Akata, is beheaded with her husband", 'Shuri',
     'violence', {}),
    (1715, '那霸始出痘', 'Smallpox at Naha', 'Naha', 'epidemic', {'kind': 'epidemic'}),
    (1716, '丙申年，今歸仁、親泊等火殃大起', 'Fire burns the houses of Nakijin and Oyadomari', 'Nakijin', 'disaster',
     {'kind': 'fire', 'start': '後亦丙申年'}),
    (1718, '始以本國故事作戲', 'Tamagusuku Chōkun makes the first plays from Ryukyuan stories (kumi odori)', 'Shuri',
     'culture', {'start': '首里向受祐', 'note': 'His Chinese name was Xiang Shouyou (向受祐).'}),
    (1721, '燒損圓覺寺大殿', 'Fire destroys the great hall of Enkaku-ji at Shuri', 'Enkaku-ji', 'disaster',
     {'when': '1/1', 'greg': '28 January 1721', 'start': '正月初一日', 'kind': 'fire'}),
    (1721, '大雹驟降，草木枝葉', 'Hail at Kawata and Taira', 'Kawata', 'disaster',
     {'when': '8/11', 'greg': '1 October 1721', 'kind': 'hail'}),
    (1723, '衝破橫礁', "A tribute ship of Ryukyu is wrecked on a reef off Fuzhou", 'Min mouth', 'disaster',
     {'year': 1722, 'start': '康熙壬寅，耳目官', 'kind': 'storm'}),
    (1728, '康熙壬寅年已凶荒饑饉', 'Famine at Kochinda', 'Kochinda', 'disaster', {'year': 1722, 'kind': 'famine'}),
    (1729, '雍正乙巳、丙午年間，五穀不登', 'Failed harvests in northern Okinawa; the hungry live on cycads', 'Kunigami',
     'disaster', {'year': 1725, 'kind': 'famine', 'note': 'The years are 1725 and 1726.'}),
    (1726, '大雹于真壁、摩文仁', 'Hail at Makabe and Mabuni', 'Itoman', 'disaster', {'kind': 'hail'}),
    (1726, '大雹于久米仲里郡', 'Hail on Kume Island for two days', 'Kume', 'disaster', {'kind': 'hail'}),
    (1732, '龍過于豐見城間切', 'A whirlwind tears houses apart at Tomigusuku', 'Tomigusuku', 'disaster',
     {'kind': 'storm', 'start': '三月間，忽有龍風'}),
    (1735, '蔡法始教官僚山林之法', "Sai On teaches the officials of Ryukyu to keep its forests", 'Shuri', 'economy', {}),
    (1735, '本年七月間，暴雨忽興', 'Floods on the Haneji River; Sai On gives it a new course', 'Haneji', 'disaster',
     {'start': '至于本年七月間', 'kind': 'flood'}),
    (1738, '犬狗癲症', 'Mad dogs bite many people in Okinawa', 'Nakagami', 'epidemic', {'kind': 'epidemic'}),
    (1740, '遂被捲流而湮死', 'Hail and floods at Shuri: thirteen people drown', 'Shuri', 'disaster',
     {'when': '12/18', 'greg': '3 February 1741', 'year': 1741, 'kind': 'flood', 'start': '冬十二月十八日'}),
    (1744, '國母宮七月十九夜失火', "Fire burns the palace of the king's mother at Shuri", 'Shuri', 'disaster',
     {'when': '7/19', 'greg': '26 August 1744', 'kind': 'fire', 'start': '國母宮七月十九夜失火'}),
    (1754, '濬那霸港', 'The harbour of Naha is dredged', 'Naha', 'economy', {'year': 1755, 'start': '命向聰、毛景文'}),
    (1756, '颶風大作，封舟難以維住', "A typhoon wrecks the ship of the Chinese envoys at Kume Island", 'Kume', 'disaster',
     {'when': '6/24', 'greg': '20 July 1756', 'start': '於二十四日晚間', 'kind': 'storm'}),
    (1756, '冊使建天后宮於姑米島', 'The Chinese envoys, saved from shipwreck, found the Tenkōgū on Kume Island', 'Kume',
     'religion', {}),
    (1758, '不料龍風從北谷郡桑江村', 'A whirlwind carries off a house at Kuwae in Chatan', 'Chatan', 'disaster',
     {'when': '6/28', 'greg': '1 August 1758', 'kind': 'storm', 'start': '不料龍風'}),
    (1760, '城牆內外共五十七處', 'An earthquake throws down the walls of Shuri Castle in 57 places', 'Shuri', 'disaster',
     {'when': '3/29', 'greg': '14 May 1760', 'kind': 'earthquake', 'start': '三月二十九日夜丑時'}),
    (1771, '諸村赤蠅発生', 'Swarms of red flies kill the cattle and horses of Yaeyama', 'Ishigaki', 'disaster', {}),
    (1771, '地震八九次', 'Earthquakes day and night at Haemi and Nakama on Iriomote', 'Iriomote', 'disaster',
     {'start': '自七月十九日至八月初五日', 'note': 'The great tsunami had struck Yaeyama in the third month.'}),
    (1772, '死者共計四千五百六十餘人', 'An epidemic in Okinawa: 4,560 die', 'Yoza', 'epidemic',
     {'start': '比及五月，疫癘漸止', 'kind': 'epidemic', 'note': 'It began in the first month at Yoza in Takamine.'}),
    (1774, '細雨交雪而下', 'Snow falls on Kume Island', 'Kume', 'other',
     {'when': '1/28', 'greg': '10 March 1774', 'start': '二十八日辰刻'}),
    (1778, '有白浮石漂來', 'White pumice drifts ashore on all the islands of Ryukyu', 'Naha', 'other',
     {'start': '本國及久米島', 'note': 'The chronicle does not know where it came from.'}),
    (1782, '喜名村忽起龍風', 'A whirlwind wrecks 55 houses at Kina in Yomitan', 'Yomitan', 'disaster',
     {'when': '4/14', 'greg': '25 May 1782', 'kind': 'storm'}),
    (1787, '乙巳年，本國大饑', 'A great famine in Ryukyu', 'Shuri', 'disaster', {'year': 1785, 'kind': 'famine'}),
    (1791, '潮水異常漲溢泊、那霸、本部郡、大里郡等港', 'A tsunami at Tomari, Naha, Motobu and Yonabaru', 'Tomari',
     'disaster', {'when': '4/11', 'greg': '13 May 1791', 'kind': 'tsunami', 'start': '泊村之港礁涯大鳴兩三次',
                  'note': 'At Yonabaru, on the east coast, the sea rose three jō six shaku, some eleven metres, but '
                  'broke no house.'}),
    (1792, '久米島暴風大起，以敗人家', 'A storm wrecks the houses of Nishime on Kume Island', 'Kume', 'disaster',
     {'when': '4/6', 'greg': '26 April 1792', 'kind': 'storm', 'start': '至其夜亥刻'}),
    (1792, '破壞龍福寺', 'A typhoon destroys the temple Ryūfuku-ji at Urasoe', 'Urasoe', 'disaster',
     {'when': '7/22', 'greg': '8 September 1792', 'kind': 'storm', 'start': '此日大風猛起'}),
    (1794, '有大雨雹，而大小各異', 'Hail over northern Okinawa, Kume, Tonaki and Ie', 'Nago', 'disaster',
     {'kind': 'hail'}),
    (1796, '去丑年大風之時', 'A typhoon floods the fields of Ōgimi', 'Ogimi', 'disaster', {'year': 1793, 'kind': 'storm'}),
    (1799, '似鯖魚者屢次害人', 'A shark kills and maims people in the harbour of Naha', 'Naha', 'other', {}),
    (1800, '上屆甲寅年八月疫癘流行', 'An epidemic at Sakieda on Ishigaki', 'Sakieda', 'epidemic',
     {'year': 1794, 'kind': 'epidemic'}),
    (1801, '申秋赴閩進貢船遇海賊', "Ryukyu's tribute ships fight off pirates near the Matsu Islands", 'Matsu', 'battle',
     {'year': 1800, 'start': '未幾，貢船駕入羅湖洋面之時'}),
    (1801, '與那國島前年五月瘟疫時行', 'An epidemic, a storm and famine on Yonaguni', 'Yonaguni', 'epidemic',
     {'year': 1799, 'kind': 'epidemic', 'note': 'The entry of 1801 calls it the year before last.'}),
    (1804, '柔遠驛樓既自廳堂失火', "Fire burns the Ryukyu embassy's hall at Fuzhou", 'Fuzhou', 'disaster',
     {'when': '1/9', 'greg': '19 February 1804', 'kind': 'fire'}),
    (1805, '雹降南山府十五郡', 'Hail falls on the fifteen districts of southern Okinawa', 'Haebaru', 'disaster',
     {'when': '1/2', 'greg': '1 February 1805', 'kind': 'hail'}),
    (1805, '吹倒沱瀨人屋', 'A storm blows down the houses of Awase', 'Awase', 'disaster',
     {'when': '3/5', 'greg': '4 April 1805', 'kind': 'storm', 'start': '至于午刻'}),
    (1805, '久米山具志川、仲里兩郡風在', 'Hail on Kume Island', 'Kume', 'disaster',
     {'when': '3/5', 'greg': '4 April 1805', 'kind': 'hail'}),
    (1805, '雹降真壁等郡', 'Hail spoils seven tenths of the crops at Makabe', 'Itoman', 'disaster',
     {'when': '12/27', 'greg': '15 February 1806', 'year': 1806, 'kind': 'hail'}),
    (1815, '共聞本國痘瘡流行', 'Smallpox in Okinawa', 'Naha', 'epidemic', {'kind': 'epidemic'}),
    (1815, '雪雹降久米島', 'Snow and hail on Kume Island', 'Kume', 'disaster',
     {'when': '12/10', 'greg': '8 January 1816', 'year': 1816, 'kind': 'hail', 'start': '此日暴風猛起'}),
    (1815, '雪雹降伊平屋島', 'Snow up to two inches deep on Iheya', 'Iheya', 'disaster',
     {'when': '12/9', 'greg': '7 January 1816', 'year': 1816, 'kind': 'hail', 'start': '此日申刻'}),
    (1816, '𠸄咭唎國船二隻漂來本國泊村洋面', 'Two British ships, HMS Alceste and Lyra, anchor off Tomari', 'Tomari', 'other',
     {'when': '7/25', 'greg': '16 September 1816', 'start': '此日，𠸄咭唎國船二隻',
      'note': 'The chronicle does not name them; Captain Basil Hall of the Lyra wrote of the visit.'}),
    (1824, '佐敷郡地崩', 'The hillside of Tsuhako in Sashiki slides, a kilometre long', 'Tsuhako', 'disaster',
     {'when': '5/28', 'greg': '24 June 1824', 'start': '此年自五月二十八日至六月朔日', 'kind': 'landslide'}),
    (1825, '共計三千三百五十八名', 'Famine in Ryukyu: 3,358 die', 'Shuri', 'disaster', {'kind': 'famine'}),
    (1825, '一萬六千五百四十有二', 'A typhoon destroys 16,542 houses in Okinawa; 96 die', 'Gushikawa', 'disaster',
     {'when': '8/14', 'greg': '25 September 1825', 'kind': 'storm', 'start': '此日暴風大作'}),
    (1826, '霖雨暴風', 'Long rains and typhoons in Ryukyu', 'Shuri', 'disaster',
     {'kind': 'storm', 'start': '本年自六月中旬'}),
    (1826, '國頭郡遭近來未有之大雨', 'The worst rains in memory flood Kunigami', 'Kunigami', 'disaster',
     {'when': '9/14', 'greg': '14 October 1826', 'kind': 'flood'}),
    (1827, '在御藏敷屋煮粥濟救', 'Famine in Ryukyu: gruel is cooked for the hungry', 'Shuri', 'disaster',
     {'kind': 'famine'}),
    (1827, '其船上人口共計一百名', 'A British ship of 100 men, HMS Blossom, stays at Naha', 'Naha', 'other',
     {'when': '4/23', 'greg': '18 May 1827', 'start': '本年四月二十三日',
      'note': 'The chronicle does not name it; HMS Blossom, Captain Beechey, was at Naha then.'}),
    (1829, '鳥島有硫磺燃烟', 'The sulphur of Iōtorishima burns for days', 'Torishima', 'disaster',
     {'when': '11/6', 'greg': '1 December 1829', 'start': '自十一月初六日夜'}),
    (1831, '日色帶青，並無光輝', 'The sun turns blue and gives no light over Okinawa', 'Shuri', 'other',
     {'when': '7/13', 'greg': '20 August 1831', 'start': '此日自酉刻至昏',
      'note': 'In that month a blue or green sun was reported in America and Europe too.'}),
    (1832, '內四十名黑人、五名華人', "The East India Company's ship Lord Amherst calls at Naha", 'Naha', 'other',
     {'when': '7/27', 'greg': '22 August 1832', 'start': '其船収到那霸洋面',
      'note': 'The chronicle does not name it; the Lord Amherst was at Naha then, on its voyage along the coast of '
      'China.'}),
    (1832, '吹倒人家共三千二百九十三户', 'A typhoon wrecks 3,293 houses and 990 ships in Okinawa', 'Itoman', 'disaster',
     {'when': '9/10', 'greg': '3 October 1832', 'kind': 'storm', 'start': '是日暴風大起'}),
    (1832, '饑而絕命者共計男女二千四百五十五人', 'Famine and an epidemic in Ryukyu: 3,928 die', 'Shuri', 'disaster',
     {'start': '是年，本國暴風大起', 'kind': 'famine'}),
    (1832, '雹落金武郡', 'Hail at Kin', 'Kin', 'disaster',
     {'when': '9/29', 'greg': '22 October 1832', 'kind': 'hail', 'start': '是日辰時'}),
    (1837, '宮古島從去年五月旱魃為災', 'Drought, a typhoon and famine on Miyako', 'Miyako', 'disaster',
     {'year': 1836, 'start': '宮古島從去年五月', 'kind': 'drought'}),
    (1840, '去冬因有疱瘡流行', 'Smallpox in Okinawa', 'Tomari', 'epidemic', {'year': 1839, 'kind': 'epidemic'}),
    (1840, '漂來北谷郡洋面，衝礁損傷', 'The British transport Indian Oak is wrecked at Chatan', 'Chatan', 'other',
     {'when': '7/17', 'greg': '14 August 1840', 'start': '是年七月十七日',
      'note': 'The chronicle does not name it; two British ships came to fetch its crew.'}),
    (1841, '上屆未年逢癘疫痳疹流行', 'Measles at Hirakubo on Ishigaki', 'Hirakubo', 'epidemic',
     {'year': 1835, 'kind': 'epidemic'}),
    (1847, '久米具志川郡於上屆未年，有痳疹流行', 'Measles on Kume Island', 'Kume', 'epidemic',
     {'year': 1835, 'kind': 'epidemic', 'note': 'It was followed by smallpox and famine in 1840.'}),
    (1842, '數十次地震', 'Dozens of earthquakes on Miyako and Tarama', 'Miyako', 'disaster',
     {'when': '3/5', 'greg': '15 April 1842', 'kind': 'earthquake', 'start': '此年，宮古島起自三月五日'}),
    (1843, '雪降大里、南風原', 'Snow falls on twelve districts of southern Okinawa', 'Haebaru', 'other', {}),
    (1843, '巡查諸國諸島', 'A British survey ship, HMS Samarang, lands on Ishigaki to map Yaeyama', 'Ishigaki', 'discovery',
     {'when': '10/10', 'greg': '1 December 1843', 'start': '據稱「係大英國船隻',
      'note': 'The chronicle does not name it; Captain Edward Belcher surveyed Yaeyama and Miyako with HMS '
      'Samarang.'}),
    (1844, '宮古島連逢無比暴風', 'A typhoon wrecks 2,180 houses on Miyako; nine die', 'Miyako', 'disaster',
     {'when': '7/6', 'greg': '19 August 1844', 'kind': 'storm', 'start': '此年起自七月初六日'}),
    (1844, '北谷郡有雪少降', 'Snow at Chatan and hail in northern Okinawa', 'Kadena', 'disaster',
     {'when': '12/26', 'greg': '2 February 1845', 'year': 1845, 'kind': 'hail', 'start': '此日北谷郡'}),
    (1846, '咈囒哂國舩一隻駛到小祿郡大嶺村洋面', 'The villagers of Ōmine save a French ship from a reef', 'Omine', 'other',
     {'start': '此年五月'}),
    (1847, '宮古島風雨大作，吹倒房屋', 'A gale wrecks the houses of Sawada on Irabu', 'Irabu', 'disaster',
     {'when': '2/3', 'greg': '19 March 1847', 'kind': 'storm', 'start': '此日卯刻下雨'}),
    (1851, '共計八千二百二十四名', 'An epidemic of fever in Okinawa: 8,224 die by the summer of 1852', 'Tomari', 'epidemic',
     {'start': '此年十月而來', 'kind': 'epidemic'}),
    (1852, '共四百五名，要到𠸄咭唎國營成生業', 'Chinese labourers from the ship Robert Bowne are left on Ishigaki', 'Sakieda',
     'violence', {'when': '2/19', 'greg': '8 April 1852', 'start': '稱「我等係福建省',
                  'note': 'They had risen against the captain and the crew at sea; two British ships came to take '
                  'them, and three were shot. The chronicle calls the ship British.'}),
    (1852, '太平山島大風大雨', 'A typhoon wrecks 438 houses on Miyako', 'Miyako', 'disaster',
     {'when': '8/20', 'greg': '3 October 1852', 'kind': 'storm', 'start': '太平山島自是年八月二十日'}),
    (1853, '因宮古島去年以來逢饑饉疫癘', 'Famine and an epidemic on Miyako', 'Miyako', 'disaster',
     {'year': 1852, 'kind': 'famine'}),
    (1853, '朕聞八重山島饑饉荐臻', 'Famine and an epidemic on Yaeyama', 'Ishigaki', 'disaster',
     {'kind': 'famine', 'start': '朕聞八重山島'}),
    (1853, '𠸄人六名上岸活命', 'A British ship is wrecked on Miyako; thirty are saved', 'Miyako', 'disaster',
     {'start': '此年，𠸄船一隻', 'note': 'An American steamer of the squadron then at Naha went to fetch them.'}),
    (1854, '久米島具志川郡風旱為災', 'Fever on Kume Island: more than fifty die', 'Kume', 'epidemic',
     {'year': 1853, 'kind': 'epidemic', 'start': '且自十一月初旬熱病流行'}),
    (1854, '男女身故者共計六百六十餘人', 'An epidemic of fever on Miyako: 660 die', 'Miyako', 'epidemic',
     {'kind': 'epidemic', 'start': '宮古島自六月以至十月'}),
    (1854, '多良間島自閏七月初二日', 'A typhoon and high waves on Tarama', 'Tarama', 'disaster',
     {'kind': 'storm', 'start': '又多良間島', 'when': 'i7/2', 'greg': '25 August 1854'}),
    (1854, '北谷郡野里村自三月中旬起熱病流行', 'An epidemic of fever at Nozato in Chatan', 'Kadena', 'epidemic',
     {'kind': 'epidemic', 'start': '北谷郡野里村自三月中旬'}),
    (1855, '豐見城郡金良、平良兩村旋風大作', 'A whirlwind wrecks the houses of Kanara and Taira', 'Tomigusuku', 'disaster',
     {'kind': 'storm'}),
    (1855, '恩納郡谷茶村旋風大作', 'A whirlwind wrecks the houses of Tancha', 'Onna', 'disaster', {'kind': 'storm'}),
    (1856, '有鷄鴨染疫斃死', 'A plague kills the hens and ducks of four villages at Makabe', 'Itoman', 'epidemic',
     {'start': '真壁郡名城等四村'}),
    (1857, '有雪降，其大如唐豆', 'Snow at Ōzato', 'Ozato', 'other', {'when': '1/5', 'greg': '30 January 1857'}),
    (1857, '宮古島屬多良間島他嘉田洋面', 'A Dutch ship bound for Singapore is wrecked at Tarama', 'Tarama', 'disaster',
     {'when': 'i5/27', 'greg': '18 July 1857', 'start': '此年閏五月二十七日',
      'note': 'The chronicle calls it a ship of 阿蘭國; a Dutch ship from Nagasaki took its 27 people home.'}),
    (1858, '濱村、宜野湾原岩石崩落', 'Heavy rain brings down the cliffs at Hama in Katsuren', 'Hama', 'disaster',
     {'when': '7/2', 'greg': '10 August 1858', 'kind': 'landslide'}),
    (1861, '去年八月初四日大風之時', 'A typhoon damages the tribute ship at Naha', 'Naha', 'disaster',
     {'year': 1860, 'when': '8/4', 'greg': '18 September 1860', 'kind': 'storm'}),
    (1862, '有痳疹流行，賑賜大米', 'Measles in Okinawa', 'Naha', 'epidemic', {'kind': 'epidemic', 'start': '此年，首里'}),
    (1864, '雷震于奧山，焰焇公庫', 'Lightning blows up the powder magazine of Naha', 'Okuyama', 'disaster',
     {'when': '8/10', 'greg': '10 September 1864', 'start': '此日雷震于奧山'}),
    (1865, '遽滿遽退，已及四次', 'The sea rises and falls four times at Kagamiji in Kunigami', 'Kunigami', 'disaster',
     {'when': '2/4', 'greg': '1 March 1865', 'kind': 'tsunami', 'start': '此日國頭郡鏡地'}),
    (1865, '雹降兼城、喜屋武', 'Hail over eleven districts of southern Okinawa', 'Itoman', 'disaster',
     {'kind': 'hail', 'start': '此年各郡寒氣不起'}),
    (1865, '仲里郡島尻村寒氣不起', 'Hail with stones a foot round on Kume Island', 'Kume', 'disaster', {'kind': 'hail'}),
    (1866, '毀破人家二十橺', 'A landslide destroys twenty houses at Shuri', 'Shuri', 'disaster',
     {'kind': 'landslide', 'start': '八月大雨之時，內金城村'}),
    (1867, '鳥島自八月朔日酉時', 'A typhoon washes away the graves of Iōtorishima', 'Torishima', 'disaster',
     {'when': '8/1', 'greg': '29 August 1867', 'kind': 'storm', 'start': '鳥島自八月朔日'}),
    (1868, '廢絕天行疱瘡，續種牛痘', 'Ryukyu gives up smallpox inoculation for the cowpox vaccine', 'Yagaji', 'culture',
     {'note': 'It was tried first at Yagaji.'}),
    (1868, '那霸港潮進退異常', 'The sea rises and falls sixteen or seventeen times in a day at Naha', 'Naha', 'disaster',
     {'when': '6/27', 'greg': '15 August 1868', 'kind': 'tsunami', 'start': '此日那霸港潮',
      'note': 'The earthquake of Arica, whose tsunami crossed the Pacific, was on 13 August 1868.'}),
    (1869, '辨財天女堂遇着囬祿', 'Fire burns the hall of the Enkan Pond at Shuri', 'Shuri', 'disaster',
     {'when': '11/25', 'greg': '27 December 1869', 'kind': 'fire', 'start': '辨財天女堂遇着囬祿'}),
    (1871, '去年暴風三起', 'Three typhoons in a year destroy the crops of Yogi', 'Yogi', 'disaster',
     {'year': 1870, 'kind': 'storm'}),
    (1872, '濱村境內加那良原有山嶺崩落', 'A landslide at Hama in Kunigami buries five people', 'Kunigami', 'disaster',
     {'when': '9/8', 'greg': '9 October 1872', 'kind': 'landslide', 'start': '國頭郡濱村境內加那良原有山嶺崩落'}),
    (1874, '八重山島大風吹起，倒破人家', 'A typhoon brings famine to Yaeyama', 'Ishigaki', 'disaster',
     {'kind': 'storm', 'start': '此年六月，八重山島大風'}),
    (1876, '福建省大雨續降，洪水汜濫', 'Floods at Fuzhou', 'Fuzhou', 'disaster', {'kind': 'flood', 'start': '此年，福建省'}),
]

# The envoys of China who invested the kings: (year, phrase, the first and the second envoy, king).
ENVOYS = [
    (1443, '封尚忠爲中山王', 'Yu Bian', 'Liu Xun', '尚忠王'), (1448, '封世子尚思達', 'Chen Chuan', 'Wan Xiang', '尚思達王'),
    (1452, '封王叔尚金福', 'Chen Mo', 'Dong Shouhong', '尚金福王'), (1456, '封王弟尚泰久', 'Li Bingyi', 'Liu Jian', '尚泰久王'),
    (1463, '封世子尚德', 'Pan Rong', 'Cai Zhe', '尚德王'), (1472, '封尚圓為琉球國中山王', 'Guan Rong', 'Han Wen', '尚圓王'),
    (1479, '封尚眞為中山王', 'Dong Min', 'Zhang Xiang', '尚眞王'), (1534, '封世子尚清', 'Chen Kan', 'Gao Cheng', '尚清王'),
    (1562, '封世子尚元', 'Guo Rulin', 'Li Jichun', '尚元王'), (1579, '封世子尚永', 'Xiao Chongye', 'Xie Jie', '尚永王'),
    (1606, '夏子陽、王士禎等至國', 'Xia Ziyang', 'Wang Shizhen', '尚寧王'),
    (1633, '封世子尚豐', 'Du Sance', 'Yang Lun', '尚豐王'), (1663, '封世子尚質', 'Zhang Xueli', 'Wang Gai', '尚質王'),
    (1683, '封世子尚貞', 'Wang Ji', 'Lin Linchang', '尚貞王'),
    (1719, '冊封使海寶、測量官平安等', 'Haibao', 'Xu Baoguang', '尚敬王'),
    (1756, '全魁、編修周煌充正副使', 'Quan Kui', 'Zhou Huang', '尚穆王'),
    (1800, '趙文楷、副使內閣中書李鼎元', 'Zhao Wenkai', 'Li Dingyuan', '尚溫王'),
    (1808, '封王世孫尚灝為中山王', 'Qi Kun', 'Fei Xizhang', '尚灝王'),
    (1838, '封王世子尚育為中山王', 'Lin Hongnian', 'Gao Renjian', '尚育王'),
    (1866, '封王世子尚泰為中山王', 'Zhao Xin', 'Yu Guangjia', '尚泰王'),
]
ENVOY_START = {1606: '至于是年，神宗遣正使', 1663: '聖祖遣正使兵科副理官張學禮', 1808: '五年戌辰，冊封欽差正使',
               1838: '冊封欽命正使翰林院修撰林鴻年', 1866: '欽命正使翰林院檢討趙新'}
ENVOY_NOTE = {1719: 'Two surveyors of the emperor came with them to map the islands.',
              1866: 'They were the last to come.'}

# The droughts for which the king had prayers for rain (雩) said, by year and a phrase of the entry.
RAIN = [(1824, '此年六月以來旱魃施威'), (1835, '此年五月以來旱魃為虐'), (1836, '是年五月以來旱魃為虐'),
        (1839, '是年八月以來旱魃為虐'), (1840, '是年旱魃為災'),
        (1848, '此年自六月下旬旱魃為虐', 'Drought in Okinawa; rain falls on the day set for prayers'),
        (1850, '此年六月以來旱魃為災'),
        (1853, '此年九月以來旱魃為災'), (1854, '此年五月下旬以來，旱魃為災'), (1855, '此年正月下旬以來旱魃為災'),
        (1856, '此年十月以來，旱魃為災'), (1857, '此年旱魃為災，雨澤不降。二月'), (1859, '此年旱魃為災，雨澤不降。十月'),
        (1860, '此年旱魃為災，雨澤不降。七月'), (1862, '自七月十九日以至二十一日'), (1863, '自十二月五日至七日'),
        (1873, '此年逢有旱魃之災')]
WORDS = {'earthquake': r'earthquake|quake', 'tsunami': r'tsunami|earthquake|sea rises',
         'storm': r'typhoon|storm|gale|hurricane', 'flood': r'flood', 'drought': r'drought',
         'famine': r'famine|hunger',
         'epidemic': r'epidemic|smallpox|plague|measles', 'fire': r'fire', 'hail': r'hail|snow',
         'landslide': r'landslide', 'locusts': r'locust'}


def log(*a):
    print(*a, file=sys.stderr)


def cnum(s):
    if '十' in s:
        a, b = s.split('十', 1)
        return (CN[a] if a else 1) * 10 + (CN[b] if b else 0)
    return CN[s]


def link(v):
    return 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(BOOK + '/卷之' + v)


def page(v):
    t = f'{BOOK}/卷之{v}'
    url = 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(t) + '?action=raw'
    raw = fetch(url, cache_key='ryukyu|' + t, ext='.txt', min_gap=12.0)
    return raw.decode('utf-8') if isinstance(raw, bytes) else raw


def clean(s):
    """The text of a paragraph without its notes, references and markup."""
    s = re.sub(r'<ref[^>]*/>|<ref[^>]*>.*?</ref>', '', s, flags=re.S)
    s = re.sub(r'\{\{校\|([^|}]*)\|([^}]*)\}\}', r'\2', s)
    s = re.sub(r'\{\{書\|([^}]*)\}\}', r'\1', s)
    s = re.sub(r'\{\{(?:small|\*)\|((?:[^{}]|\{[^{}]*\})*)\}\}', '', s)
    s = re.sub(r'\{\{[^{}]*\}\}', '', s)
    s = re.sub(r"'''?|\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r'\1', s)
    return s.replace('　', '').strip()


def entries():
    """The chronicle's paragraphs: (volume, king, year or None, text, the note of a reign's first year)."""
    out, king, year = [], None, None
    for v in NUMS:
        raw = page(v)
        i = raw.find('==目錄==')
        body = raw[raw.find('\n==', i + 6):] if i >= 0 else raw
        for line in body.split('\n'):
            line = line.strip()
            h = re.match(r'^==+\s*([^=]+?)\s*==+$', line)
            if h:
                name = h.group(1)
                if name in KINGS or name in ('國初', '天孫氏'):
                    if name != king:
                        year = None
                    king = name
                elif name not in ('目錄',):
                    king = None
                continue
            if king is None or not line or line.startswith(('{{', '*', '#', '[[', '|', '}}')):
                continue
            gloss = ''
            m = re.match(r'^(?:即位)?(元|[一二三四五六七八九十]+)年', line)
            if m and king in KINGS:
                year = KINGS[king][0] + cnum(m.group(1)) - 1
                if line.startswith('即位元年'):
                    g = re.search(r'\{\{\*\|((?:[^{}]|\{\{[^{}]*\}\})*)\}\}', line)
                    gloss = re.sub(r'\{\{校\|([^|}]*)\|([^}]*)\}\}', r'\2', g.group(1)) if g else ''
                    gloss = re.sub(r'<ref.*', '', gloss).strip()
            out.append((v, king, year, clean(line), gloss))
    return out


def check_kings(es):
    """The era year beside each reign's first year must agree with KINGS (but Shō Nei's name of the year)."""
    seen = {}
    for v, king, year, s, gloss in es:
        if gloss and s.startswith('即位元年'):
            seen[king] = gloss
    for king, (y, en) in KINGS.items():
        m = re.search(r'([甲乙丙丁戊己庚辛壬癸])([子丑寅卯辰巳午未申酉戌亥])', seen.get(king, ''))
        if m:
            g, z = '甲乙丙丁戊己庚辛壬癸'.index(m.group(1)), '子丑寅卯辰巳午未申酉戌亥'.index(m.group(2))
            if ((y - 4) % 10, (y - 4) % 12) != (g, z):
                log(f'{king}: {seen[king]} is not {y}')


def find(es, y, key):
    hits = [e for e in es if e[2] == y and key in e[3]]
    if len(hits) != 1:
        raise SystemExit(f'{y} {key}: found in {len(hits)} entries')
    return hits[0]


def quote(s, start, most=160, end=None):
    """From the clause that holds start: whole sentences to `most` characters or to `end`, with … where it is cut."""
    i = s.index(start)
    a = max(s.rfind('。', 0, i), s.rfind('；', 0, i)) + 1
    a = i if a < i - 60 else a
    while s[a:a + 1] in ('」', '』', '”'):
        a += 1
    b = s.index(end, i) + len(end) if end else len(s)
    if b - a > most:
        cut = [m.end() for m in re.finditer('[。；！？]', s[a:a + most])]
        b = a + cut[-1] if cut else a + most
    q = s[a:b].strip().replace('「', '『').replace('」', '』')
    return ('…' if a > 0 else '') + q + ('…' if b < len(s) and not q.endswith('…') else '')


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def date_of(o):
    """'the 9th month, 16th day (21 October 1687)' of when and greg."""
    if 'when' not in o:
        return ''
    leap = 'leap ' if o['when'].startswith('i') else ''
    m, d = o['when'].lstrip('i').split('/')
    text = f'the {leap}{ordinal(int(m))} month, {ordinal(int(d))} day'
    return f', {text}' + (f' ({o["greg"]})' if 'greg' in o else '')


def describe(e, o, start):
    v, king, year, s, gloss = e
    en = KINGS[king][1]
    n = year - KINGS[king][0] + 1
    d = (f'Recorded in the Kyūyō (球陽), the chronicle of the Ryukyu kingdom, vol. {NUMS.index(v) + 1}: '
         f'{"told in " if o.get("year", year) < year else ""}year {n} of King {en} ({year}){date_of(o)}: '
         f'「{quote(s, start, o.get("most", 160), o.get("end"))}」.')
    if o.get('note'):
        d += ' ' + o['note']
    return d


def load_known(data):
    """{year: [(label, lon, lat)]} of our disasters in and near Ryukyu and Fujian (but this tool's)."""
    known = collections.defaultdict(list)
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < 1250 or int(m.group(1)) > 1880:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []):
            if str(e.get('i', '')).startswith(IDS):
                continue
            y, lo, la = e.get('y'), e.get('lo'), e.get('la')
            if y is None or lo is None or la is None or not 1250 <= y <= 1880:
                continue
            if 117 <= lo <= 132 and 22 <= la <= 31 and e.get('t') in ('disaster', 'epidemic'):
                known[y].append((e.get('l', ''), lo, la))
    return known


def known_as(kind, y, lon, lat, known):
    most = 300 if kind in ('earthquake', 'tsunami') else 150
    for label, lo, la in known.get(y, ()):
        if re.search(WORDS[kind], label, re.I) and S.km((lon, lat), (lo, la)) <= most:
            return label
    return None


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else os.path.join(TOOLS, '..', 'data')
    out_path = args[args.index('--out') + 1] if '--out' in args else os.path.join(TOOLS, 'curated', 'added',
                                                                                 'kyuyo.json')
    es = entries()
    check_kings(es)
    known = load_known(data)
    recs, dropped = [], []

    def add(y, label, place, t, src_vol, d, ap=0, about=0):
        lon, lat, near = PLACES[place]
        r = {'y': y, 'l': label, 't': t, 'lo': lon, 'la': lat, 'src': link(src_vol),
             'srcn': f'Kyūyō, vol. {NUMS.index(src_vol) + 1}', 'ds': 'public domain', 'd': d,
             'mc': 'CN' if lon < 120.5 else 'JP'}
        if ap or near:
            r['ap'] = 1
        if about:
            r['ya'] = 1
        recs.append(r)

    for king in CROWNED:
        y, en = KINGS[king]
        hits = [e for e in es if e[1] == king and e[3].startswith('即位元年')]
        v, gloss = hits[0][0], hits[0][4]
        realm = 'Chūzan' if 1320 < y < 1429 else 'Ryukyu'     # three kingdoms from Tamagusuku's reign
        d = (f'Recorded in the Kyūyō (球陽), the chronicle of the Ryukyu kingdom, vol. {NUMS.index(v) + 1}: {king}: '
             f"「即位元年{'（' + gloss + '）' if gloss else ''}」. The chronicle counts {y} as his first year.")
        add(y, f'{en} becomes King of {realm}', 'Shuri', 'ruler', v, d)
    for y, key, a, b, king in ENVOYS:
        e = find(es, y, key)
        en = KINGS[king][1]
        o = {'note': ENVOY_NOTE.get(y, '')}
        add(y, f'Chinese envoys {a} and {b} invest {en} as King of Ryukyu', 'Shuri', 'politics', e[0],
            describe(e, o, ENVOY_START.get(y, key)))
    for y, key, *label in RAIN:
        e = find(es, y, key)
        add(y, (label or ['Drought in Okinawa; the king has prayers said for rain'])[0], 'Shuri', 'disaster', e[0],
            describe(e, {}, key))
    for y, key, label, place, t, o in PICKS:
        e = find(es, y, key)
        lon, lat, near = PLACES[place]
        yy = o.get('year', y)
        if o.get('kind'):
            hit = known_as(o['kind'], yy, lon, lat, known)
            if hit:
                dropped.append((yy, label, hit))
                continue
        add(yy, label, place, t, e[0], describe(e, o, o.get('start', key)), o.get('ap', 0), o.get('about', 0))
    recs.sort(key=lambda r: r['y'])
    events = []
    for r in recs:
        events.append({'i': f'{IDS}{r["y"]}x{len(events) + 1}', 'l': r['l'], 'y': r['y'], 't': r['t'], 's': 1,
                       'src': r['src'], 'srcn': r['srcn'], 'ds': r['ds'], 'd': r['d'], 'lo': r['lo'], 'la': r['la']})
        for k in ('ap', 'ya', 'mc'):
            if k in r:
                events[-1][k] = r[k]
    for x in dropped:
        log('known:', *x)
    log(f'{len(events)} records written, {events[0]["y"]} to {events[-1]["y"]}; {len(dropped)} already in our events')
    log(' '.join(f'{k}:{v}' for k, v in collections.Counter(e['t'] for e in events).most_common()))
    obj = {'source': ('the Kyūyō (球陽記事), the Chinese chronicle of the Ryukyu kingdom, the text of Wikisource (public '
                      'domain), https://zh.wikisource.org/wiki/' + urllib.parse.quote(BOOK) +
                      ', as tools/kyuyo.py reads it'),
           'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    log('wrote', out_path)


if __name__ == '__main__':
    main()
