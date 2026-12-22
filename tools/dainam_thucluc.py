#!/usr/bin/env python3
"""Central and southern Vietnam, 1558-1820, from the Đại Nam thực lục (大南寔錄), the veritable records of the Nguyễn: the
early annals (前編, 12 volumes, of the lords of the South, 1558-1777) and the first reign (正編第一紀, 60 volumes, of Nguyễn
Ánh, later the emperor Gia Long, 1777-1820), the text on Chinese Wikisource (public domain).

An entry is a paragraph.  Its year is that of the last sexagenary name with a year of the reign (戊午元年, 己未二年…) at
the head of a paragraph (壬戌嘉隆元年, 庚子又元年 in the first reign), the years going on from 1558 (1777 for the first
reign); the notes ({{注|…}}, {{annotate|…}}) are taken out.  The one head that is a slip (丙寅八月 for 丙寅八年, 1746)
counts as a year.

The Complete Annals of Đại Việt (toanthu_viet.py) are the North's; this tool takes from the South's record, by hand
(PICKS), the disasters, the lords' successions and moves of court, the walls, wars and battles with the Trịnh, Champa,
Cambodia, Siam and the Tây Sơn, the founding of the prefectures and towns of the South, and a few works and ships.
Each pick names its entry by the year and a phrase that no other entry of the year has (the tool stops when it is not
found exactly once), and gives the English label, the place, the kind and a note where one is needed.  Labels, places
and notes are ours.  A disaster is dropped when our events already tell one of its kind in its year within 150 km
(300 km for an earthquake).

Output tools/curated/added/dainam_thucluc.json, ids tp1pn{year}x{n}.

    python3 tools/dainam_thucluc.py --data data [--out FILE]
"""
import collections
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fetch  # noqa: E402
import kyuyo as K  # noqa: E402  (the quotation, the known-check and its words)

TOOLS = os.path.dirname(os.path.abspath(__file__))
BOOK = '大南寔錄'
IDS = 'tp1pn'
GAN, ZHI = '甲乙丙丁戊己庚辛壬癸', '子丑寅卯辰巳午未申酉戌亥'
PARTS = [('大南寔錄前編', 12, 1558, 'the early annals (前編)', 'early annals'),
         ('大南寔錄正編第一紀', 60, 1777, 'the principal annals, first reign (正編第一紀)', 'first reign')]
YEAR = re.compile('^([' + GAN + '])([' + ZHI + r'])(?:(?:嘉隆|又)?(?:元|[一二三四五六七八九十]+)年|八月，以阮光前)')

# key: (longitude, latitude, 1 when the point only stands for the place, country).  Set by hand from today's places.
PLACES = {
    'Ai Tu': (107.15, 16.80, 1, 'VN'), 'Tra Bat': (107.17, 16.79, 1, 'VN'), 'Phuoc Yen': (107.49, 16.55, 1, 'VN'),
    'Kim Long': (107.557, 16.453, 1, 'VN'), 'Phu Xuan': (107.578, 16.469, 0, 'VN'),
    'Thien Mu': (107.5447, 16.4536, 0, 'VN'), 'Bac Vong': (107.51, 16.57, 1, 'VN'),
    'Thuan An': (107.65, 16.55, 1, 'VN'), 'La Chu': (107.53, 16.49, 1, 'VN'), 'Ngoc Tran': (107.566, 16.42, 1, 'VN'),
    'Hai Van': (108.12, 16.20, 1, 'VN'), 'Quang Dien': (107.47, 16.56, 1, 'VN'),
    'Quang Tri': (107.19, 16.75, 1, 'VN'), 'Cam Lo': (106.98, 16.81, 1, 'VN'), 'Ho Xa': (107.09, 17.04, 1, 'VN'),
    'Dong Hoi': (106.62, 17.47, 0, 'VN'), 'Nhat Le': (106.63, 17.48, 1, 'VN'), 'Truong Duc': (106.62, 17.30, 1, 'VN'),
    'Vo Xa': (106.65, 17.42, 1, 'VN'), 'Bo Chinh': (106.42, 17.75, 1, 'VN'),
    'South Bo Chinh': (106.47, 17.60, 1, 'VN'), 'Ha Trung': (106.30, 18.07, 1, 'VN'),
    'Nam Gioi': (105.93, 18.45, 1, 'VN'), 'Lam River': (105.70, 18.62, 1, 'VN'),
    'Nghe An': (105.692, 18.673, 1, 'VN'), 'Thanh Hoa': (105.776, 19.808, 1, 'VN'),
    'Kien Xuong': (106.42, 20.42, 1, 'VN'), 'Nam Quan': (106.711, 21.977, 0, 'VN'),
    'Hanoi': (105.84, 21.033, 0, 'VN'), 'Da Nang': (108.22, 16.07, 0, 'VN'), 'Quang Nam': (108.25, 15.88, 1, 'VN'),
    'Hoi An': (108.327, 15.877, 0, 'VN'), 'Cam Sa': (108.19, 15.96, 1, 'VN'), 'Quang Ngai': (108.80, 15.12, 1, 'VN'),
    'Tra Khuc': (108.80, 15.14, 1, 'VN'), 'Quy Nhon': (109.10, 13.92, 1, 'VN'), 'Phu Yen': (109.30, 13.09, 1, 'VN'),
    'Thai Khang': (109.13, 12.49, 1, 'VN'), 'Dien Khanh': (109.09, 12.26, 0, 'VN'),
    'Phan Rang': (108.99, 11.57, 1, 'VN'), 'Phan Ri': (108.57, 11.17, 1, 'VN'),
    'Binh Thuan': (108.10, 10.93, 1, 'VN'), 'Mo Xoai': (107.17, 10.50, 1, 'VN'), 'Bien Hoa': (106.82, 10.95, 1, 'VN'),
    'Saigon': (106.70, 10.777, 0, 'VN'), 'My Tho': (106.36, 10.35, 0, 'VN'), 'Vinh Long': (105.97, 10.25, 1, 'VN'),
    'Sa Dec': (105.76, 10.29, 1, 'VN'), 'Chau Doc': (105.13, 10.70, 1, 'VN'), 'Ha Tien': (104.49, 10.38, 0, 'VN'),
    'Con Dao': (106.61, 8.68, 0, 'VN'), 'Phu Quoc': (104.0, 10.22, 1, 'VN'), 'Nam Dinh': (106.17, 20.43, 1, 'VN'),
    'Phu Ly': (105.91, 20.54, 1, 'VN'), 'Van Thanh': (107.54, 16.455, 1, 'VN'),
    'Red River coast': (106.60, 20.60, 1, 'VN'), 'Ly Hoa': (106.52, 17.64, 0, 'VN'),
    'Son Tay': (105.50, 21.14, 1, 'VN'), 'Nui Sap': (105.26, 10.26, 1, 'VN'), 'Ca Mau': (104.85, 9.05, 1, 'VN'),
    'Bong Son': (109.02, 14.43, 1, 'VN'), 'Can Gio': (106.95, 10.41, 1, 'VN'), 'Sa Huynh': (109.07, 14.67, 1, 'VN'),
    'Thai Binh': (106.40, 20.42, 1, 'VN'), 'Bangkok': (100.49, 13.75, 0, 'TH'), 'Manila': (120.98, 14.59, 0, 'PH'),
    'Phnom Penh': (104.92, 11.565, 0, 'KH'), 'Longvek': (104.745, 11.86, 0, 'KH'),
    'Guangzhou': (113.264, 23.129, 0, 'CN'),
}

# (part: 0 the early annals, 1 the first reign; year; phrase; label; place; kind; options): year, the event's own year
# when the entry tells it later or its lunar day falls in the next Gregorian year; start, end and most, the quotation;
# kind, the disaster for the known-check; note, what to add.
PICKS = [
    (0, 1558, '上初鎮順化', 'Nguyễn Hoàng comes to govern Thuận Hóa and makes his camp at Ái Tử', 'Ai Tu', 'founding', {}),
    (0, 1559, '清乂大水', 'Floods in Thanh Hóa and Nghệ An drive people to the south', 'Thanh Hoa', 'disaster',
     {'kind': 'flood', 'end': '流民多南歸焉。'}),
    (0, 1570, '移營於茶鉢', 'Nguyễn Hoàng gets Quảng Nam too and moves his camp to Trà Bát', 'Tra Bat', 'politics', {}),
    (0, 1572, '賊船盡覆', 'Nguyễn Hoàng destroys a Mạc fleet of sixty ships at Ái Tử', 'Ai Tu', 'battle',
     {'start': '侍女有吳氏', 'most': 260, 'note': 'The entry begins with a dream in which a river goddess advised it.'}),
    (0, 1572, '諸國商舶湊集', 'Merchant ships of many countries gather in the land of Nguyễn Hoàng', 'Ai Tu', 'economy',
     {'start': '是時上在鎮十餘年'}),
    (0, 1585, '西洋國賊帥號顯貴', "The Nguyễn fleet beats the foreign pirate 'Hiển Quý' at Cửa Việt", 'Ai Tu', 'battle',
     {'note': 'Historians take him for the Japanese captain Shirahama Kenki.'}),
    (0, 1593, '斬建、義於陣', 'Nguyễn Hoàng, with 300 ships, crushes the Mạc lords of Sơn Nam', 'Kien Xuong', 'battle', {}),
    (0, 1597, '自此南北復通', 'King Lê Thế Tông meets the envoys of the Ming at the Nam Quan Gate', 'Nam Quan', 'politics',
     {}),
    (0, 1600, '上遷自東都', 'Nguyễn Hoàng leaves the court of Đông Đô for good and sails home to Thuận Hóa', 'Ai Tu',
     'politics', {'start': '時上留東都八年'}),
    (0, 1601, '乃建寺焉', 'Nguyễn Hoàng builds the Thiên Mụ Pagoda', 'Thien Mu', 'religion', {'start': '初建天姥寺時'}),
    (0, 1602, '建鎮營于勤旭', 'Nguyễn Hoàng founds the garrison town of Quảng Nam at Cần Húc', 'Quang Nam', 'founding',
     {'start': '上嘗留意經略其地'}),
    (0, 1608, '乂安以北大旱', 'Drought north of Nghệ An; people flee to the south', 'Nghe An', 'disaster',
     {'kind': 'drought'}),
    (0, 1611, '初置富安府', 'The prefecture of Phú Yên is founded on land taken from Champa', 'Phu Yen', 'founding', {}),
    (0, 1613, '是日上崩', 'Death of Nguyễn Hoàng, the first Nguyễn lord', 'Ai Tu', 'death',
     {'start': '六月庚寅', 'end': '壽八十有九', 'most': 330}),
    (0, 1613, '群臣奉遺命尊為統領水步諸營', 'Nguyễn Phúc Nguyên becomes lord of Thuận Hóa and Quảng Nam', 'Ai Tu', 'ruler',
     {'start': '癸丑夏六月庚寅'}),
    (0, 1620, '洽、澤敗走', 'The princes Hiệp and Trạch rise with the help of the Trịnh and are taken', 'Ai Tu', 'revolt',
     {'start': '洽、澤見謀不濟'}),
    (0, 1621, '六丸土目縱兵過孝江', 'The Nguyễn take Lao raiders in a trap and send them home clothed and fed', 'Cam Lo',
     'battle', {}),
    (0, 1622, '曰哀牢營', 'The camp of Ai Lao is founded at Cam Lộ, the gate to Laos', 'Cam Lo', 'founding', {}),
    (0, 1625, '陶維慈來歸', 'The scholar Đào Duy Từ comes south to serve the Nguyễn', 'Quy Nhon', 'politics',
     {'end': '決意從之', 'note': 'He had been refused at the examinations of the North as the son of an actor.'}),
    (0, 1626, '移營于福安', 'The Nguyễn court moves to Phước Yên', 'Phuoc Yen', 'politics', {}),
    (0, 1627, '兩軍對壘', 'The Trịnh army is beaten at the Nhật Lệ River: the Trịnh–Nguyễn war begins', 'Nhat Le',
     'battle', {}),
    (0, 1629, '立鎮邊營', 'A rising with the Chams in Phú Yên is put down; the Trấn Biên camp is founded', 'Phu Yen',
     'revolt',
     {}),
    (0, 1630, '築長育壘', 'The rampart of Trường Dục is built', 'Truong Duc', 'founding', {'end': '初陶維慈嘗勸上勿輸貢賦於鄭'}),
    (0, 1630, '取南布政州', 'The Nguyễn take southern Bố Chính: the Gianh River becomes the border', 'South Bo Chinh',
     'battle', {}),
    (0, 1631, '日麗壘成', "The great rampart of Đồng Hới, 'the Master's Wall' (Lũy Thầy), is built", 'Dong Hoi',
     'founding',
     {'start': '維慈既至，程功鳩民', 'note': "The Master was Đào Duy Từ."}),
    (0, 1631, '置內礮匠司', 'The Nguyễn set up a cannon foundry with the smiths of Phan Xá and Hoàng Giang', 'Phuoc Yen',
     'invention', {}),
    (0, 1633, '直抵日麗海口', 'The Trịnh attack at Nhật Lệ again and are routed', 'Nhat Le', 'battle', {}),
    (0, 1635, '熙宗孝文皇帝崩，上時三十五', 'Nguyễn Phúc Nguyên dies; his son Phúc Lan becomes lord', 'Phuoc Yen', 'ruler',
     {'start': '乙亥冬十月丁亥', 'most': 100}),
    (0, 1635, '廣南鎮守渶反伏誅', 'Prince Anh rises in Quảng Nam against his brother and is executed', 'Quang Nam', 'revolt',
     {'start': '於是命裴雄良'}),
    (0, 1635, '遷公府于金龍', 'The Nguyễn court moves to Kim Long, by Huế', 'Kim Long', 'founding', {}),
    (0, 1637, '順化大饑', 'Famine in Thuận Hóa', 'Kim Long', 'disaster', {'kind': 'famine'}),
    (0, 1640, '我師克北布政州', "The Trịnh, deceived, kill their own general; the Nguyễn take northern Bố Chính", 'Bo Chinh',
     'battle', {'start': '上用其計', 'end': '鄭墜吾術中矣。”'}),
    (0, 1641, '旱禾穀焦', 'Drought and famine in Thuận Hóa', 'Kim Long', 'disaster', {'kind': 'drought'}),
    (0, 1643, '鄭檮攻中和壘', 'Heat and sickness break the Trịnh siege of the rampart at Nhật Lệ', 'Nhat Le', 'battle', {}),
    (0, 1647, '初開試科', 'The first examinations of the Nguyễn lords are held', 'Kim Long', 'culture', {}),
    (0, 1648, '北走者遇水軍斷截皆溺死', 'The Nguyễn destroy a Trịnh army at Võ Xá and take 30,000 prisoners', 'Vo Xa',
     'battle', {'start': '夜令掌奇阮有進率雄象百餘', 'end': '此舉為武功第一。', 'most': 200}),
    (0, 1648, '散處其兵', '30,000 Trịnh prisoners are settled in the lands from Quảng Nam to Phú Yên', 'Quang Ngai',
     'founding', {'start': '乃放嘉、李等'}),
    (0, 1648, '神宗孝昭皇帝崩，上時二十九', 'Nguyễn Phúc Lan dies; his son Phúc Tần becomes lord', 'Kim Long', 'ruler',
     {'start': '戊子春二月', 'most': 120}),
    (0, 1653, '初置泰康營', 'The Nguyễn take the land of Champa to the Phan Rang River and found Thái Khang', 'Thai Khang',
     'founding', {'start': '乃進兵諭石碑山', 'note': 'It is the province of Khánh Hòa today.'}),
    (0, 1655, '有進、有鎰率水步諸營渡𤅷江', 'The Nguyễn army crosses the Gianh River and takes Hà Trung in Nghệ An', 'Ha Trung',
     'battle', {'start': '庚午，有進、有鎰率水步諸營渡𤅷江'}),
    (0, 1656, '攻鄭將椿', 'The Nguyễn burn the Trịnh fleet at the Nam Giới mouth', 'Nam Gioi', 'battle', {}),
    (0, 1657, '阮有鎰攻同昏壘', 'Nguyễn Hữu Dật takes the fort of Đồng Hôn with the flood of a storm', 'Lam River', 'battle',
     {}),
    (0, 1658, '真臘國王匿螉禛侵邊', 'The Nguyễn take the fort of Mô Xoài and capture the king of Cambodia', 'Mo Xoai',
     'battle',
     {}),
    (0, 1660, '自是乂安七縣復歸北河', 'The Nguyễn army retreats from Nghệ An by night', 'Lam River', 'battle',
     {'start': '於是阮有進遂決歸計', 'most': 260}),
    (0, 1662, '鄭兵糧匱', 'Out of food, the Trịnh give up the siege of the ramparts of Đồng Hới', 'Dong Hoi',
     'battle', {}),
    (0, 1663, '飛沙折屋', 'A gale from the north-west wrecks houses in Thuận Hóa', 'Kim Long', 'disaster',
     {'kind': 'storm'}),
    (0, 1665, '霖雨潦溢', 'Long rains and floods in Thuận Hóa break a dam', 'Kim Long', 'disaster', {'kind': 'flood'}),
    (0, 1666, '胡舍地震', 'Earthquake at Hồ Xá', 'Ho Xa', 'disaster',
     {'kind': 'earthquake', 'start': '丙午十八年春三月'}),
    (0, 1667, '畿內蝗', 'Locusts at the seat of the Nguyễn', 'Kim Long', 'disaster', {'kind': 'locusts'}),
    (0, 1666, '甘露山崩', 'A hillside slides at Cam Lộ', 'Cam Lo', 'disaster', {'kind': 'landslide'}),
    (0, 1668, '大旱，上命禱之', 'Drought in Thuận Hóa', 'Kim Long', 'disaster', {'kind': 'drought'}),
    (0, 1670, '香茶、廣田雨鹹水', 'Salt rain falls on Hương Trà and Quảng Điền', 'Quang Dien', 'other', {}),
    (0, 1670, '延燒七百餘家', 'Fire burns more than 700 houses at the seat of the Nguyễn', 'Kim Long', 'disaster',
     {'kind': 'fire'}),
    (0, 1670, '玉盞山崩', 'Mount Ngọc Trản, by Kim Long, slides', 'Ngoc Tran', 'disaster', {'kind': 'landslide'}),
    (0, 1671, '颶風雨下如注', 'A typhoon floods Thuận Hóa', 'Kim Long', 'disaster', {'kind': 'storm'}),
    (0, 1672, '鄭兵大舉來侵', 'The Trịnh bring 100,000 men against the ramparts of Đồng Hới', 'Dong Hoi', 'war', {}),
    (0, 1672, '則壘已完固不可拔矣', 'The Trịnh assault on Trấn Ninh fails: the last battle of the Trịnh–Nguyễn war',
     'Dong Hoi',
     'battle', {'start': '有鎰急使軍士樹木板為柵', 'most': 200, 'note': 'The Gianh River stayed the border for a century.'}),
    (0, 1673, '颶風壞民廬舍', 'A typhoon wrecks houses and floods Thuận Hóa', 'Kim Long', 'disaster', {'kind': 'storm'}),
    (0, 1674, '夜襲破柴棍', 'A Nguyễn army takes Saigon and Phnom Penh; Cambodia gets two kings', 'Phnom Penh',
     'battle', {}),
    (0, 1674, '秋七月，雨雹', 'Hail in Thuận Hóa', 'Kim Long', 'disaster', {'kind': 'hail'}),
    (0, 1676, '雨潦平地', 'Floods four feet deep in Thuận Hóa', 'Kim Long', 'disaster', {'kind': 'flood'}),
    (0, 1676, '畿內蝗，禾穀損傷', 'Locusts and famine in Thuận Hóa', 'Kim Long', 'disaster', {'kind': 'famine'}),
    (0, 1678, '廣南蝗', 'Locusts in Quảng Nam', 'Quang Nam', 'disaster', {'kind': 'locusts'}),
    (0, 1679, '楊彥迪、副將黃進', 'Three thousand loyalists of the Ming land at Đà Nẵng; they settle Mỹ Tho and Biên Hòa',
     'My Tho', 'founding', {'most': 220}),
    (0, 1679, '大水潦', 'Great floods in Thuận Hóa', 'Kim Long', 'disaster', {'kind': 'flood'}),
    (0, 1679, '海雲山崩', 'A landslide on the Hải Vân Pass', 'Hai Van', 'disaster', {'kind': 'landslide'}),
    (0, 1679, '羅渚山崩', 'A landslide at La Chữ', 'La Chu', 'disaster', {'kind': 'landslide'}),
    (0, 1680, '甘露地陷', 'The ground sinks at Cam Lộ', 'Cam Lo', 'disaster', {'kind': 'landslide'}),
    (0, 1680, '雨鹹水雨灰', 'Salt rain and ash wither the rice of Quảng Trị', 'Quang Tri', 'disaster', {}),
    (0, 1680, '颶風洪水漲溢', 'A typhoon and floods drown people and cattle in Thuận Hóa', 'Kim Long', 'disaster',
     {'kind': 'storm'}),
    (0, 1683, '疫作，軍民死者甚眾', 'An epidemic in Thuận Hóa: many soldiers and people die', 'Kim Long', 'epidemic',
     {'kind': 'epidemic'}),
    (0, 1685, '甘露地震', 'Earthquake at Cam Lộ', 'Cam Lo', 'disaster', {'kind': 'earthquake'}),
    (0, 1685, '大風折木，發屋', 'A storm floods Thuận Hóa', 'Kim Long', 'disaster', {'kind': 'storm'}),
    (0, 1686, '武昌上度地陷', 'The ground sinks at Thượng Độ in Quảng Trị', 'Quang Tri', 'disaster', {'kind': 'landslide'}),
    (0, 1686, '江水竭', 'The Trà Khúc River runs dry', 'Tra Khuc', 'disaster', {'kind': 'drought'}),
    (0, 1687, '太宗孝哲皇帝崩', 'Nguyễn Phúc Tần dies; his son Phúc Thái becomes lord', 'Kim Long', 'ruler',
     {'start': '丁卯春三月丁酉', 'most': 120}),
    (0, 1687, '延燒官民房屋八百餘家', 'Fire burns more than 800 houses at the seat of the Nguyễn', 'Kim Long', 'disaster',
     {'kind': 'fire'}),
    (0, 1687, '移建新府于富春', 'The Nguyễn court moves to Phú Xuân, the site of Huế', 'Phu Xuan', 'founding', {}),
    (0, 1688, '大風雨潦水', 'A storm floods Thuận Hóa', 'Phu Xuan', 'disaster', {'kind': 'storm'}),
    (0, 1688, '龍門副將黃進殺其主將楊彥迪', 'Hoàng Tiến kills his general Dương Ngạn Địch at Mỹ Tho and rises', 'My Tho',
     'revolt', {'end': '縱兵擄掠。'}),
    (0, 1689, '旬餘不雨，上乃命諸船隊競渡', 'Drought in Thuận Hóa; Lord Phúc Thái has the fleets race for rain', 'Phu Xuan',
     'disaster', {'kind': 'drought'}),
    (0, 1691, '英宗孝義皇帝崩', 'Nguyễn Phúc Thái dies; his son Phúc Chu becomes lord', 'Phu Xuan', 'ruler',
     {'start': '辛未春正月甲申', 'most': 120}),
    (0, 1691, '驟雨潦溢', 'Floods in Thuận Hóa', 'Phu Xuan', 'disaster', {'kind': 'flood'}),
    (0, 1693, '擒獲婆爭', 'The Nguyễn take King Bà Tranh; Champa becomes the garrison of Thuận Thành', 'Phan Rang', 'war',
     {}),
    (0, 1694, '改革以來饑饉相仍', 'Famine and sickness in Champa; it gets a prince of its own again', 'Phan Ri', 'disaster',
     {'kind': 'famine'}),
    (0, 1694, '山崩凡五處', 'Cloudburst and landslides at Quảng Điền', 'Quang Dien', 'disaster', {'kind': 'landslide'}),
    (0, 1695, '自稱靈王', "The merchant Linh rises in Quảng Ngãi as the 'Spirit King'", 'Quang Ngai', 'revolt', {}),
    (0, 1697, '初置平順府', 'The prefecture of Bình Thuận is founded', 'Binh Thuan', 'founding', {}),
    (0, 1698, '屋舍人畜流死者甚眾', 'A storm floods Thuận Hóa and drowns many people', 'Phu Xuan', 'disaster',
     {'kind': 'storm'}),
    (0, 1699, '查捕花郎道', 'Christians are hunted in Gia Định and Westerners sent home', 'Saigon', 'religion', {}),
    (0, 1700, '匿秋大驚棄城走', 'Nguyễn Hữu Cảnh takes Phnom Penh; King Chey Chettha IV submits', 'Phnom Penh', 'battle',
     {}),
    (0, 1700, '統率掌奇阮有鏡卒', 'Death of Nguyễn Hữu Cảnh, founder of Gia Định', 'My Tho', 'death',
     {'end': '時年五十一。', 'most': 200}),
    (0, 1702, '如廣東求封', 'The Nguyễn lord asks the Qing at Guangzhou in vain to invest him as a king', 'Guangzhou',
     'politics',
     {}),
    (0, 1702, '延燒六百餘家', 'Fire burns more than 600 houses at the seat of the Nguyễn', 'Phu Xuan', 'disaster',
     {'kind': 'fire'}),
    (0, 1702, '投泊崑崙島', 'Eight English ships come to Côn Đảo and build a fort', 'Con Dao', 'founding', {}),
    (0, 1703, '安烈黨平', 'The Malay soldiers of Côn Đảo burn the English fort by night', 'Con Dao', 'battle',
     {'note': 'English records tell it in 1705.'}),
    (0, 1703, '折木發屋，民多漂死', 'A storm in Thuận Hóa drowns many people', 'Phu Xuan', 'disaster', {'kind': 'storm'}),
    (0, 1704, '延燒萬餘家', 'Fire burns more than 10,000 houses at Phú Xuân', 'Phu Xuan', 'disaster', {'kind': 'fire'}),
    (0, 1705, '匿淹復歸羅壁城', 'Nguyễn Cửu Vân beats a Siamese army and sets Ang Em on the throne of Cambodia', 'Longvek',
     'battle', {'start': '上乃命雲領嘉定水步兵'}),
    (0, 1705, '蝗禾，穀不登', 'Locusts and a failed harvest in Thuận Hóa', 'Phu Xuan', 'disaster', {'kind': 'locusts'}),
    (0, 1706, '民舍多漂沒', 'Long rains flood Thuận Hóa', 'Phu Xuan', 'disaster', {'kind': 'flood'}),
    (0, 1707, '霖雨潦溢', 'Long rains flood Thuận Hóa', 'Phu Xuan', 'disaster', {'kind': 'flood'}),
    (0, 1708, '霖雨潦溢', 'Long rains flood Thuận Hóa', 'Phu Xuan', 'disaster', {'kind': 'flood'}),
    (0, 1709, '廣平安生山崩', 'A mountain of Quảng Bình slides for thirty trượng', 'Dong Hoi', 'disaster',
     {'kind': 'landslide'}),
    (0, 1709, '布政州嘉祿外地震', 'Earthquake in Bố Chính', 'South Bo Chinh', 'disaster', {'kind': 'earthquake'}),
    (0, 1709, '鑄國寶', 'The Nguyễn lord Phúc Chu has a seal of state cast', 'Phu Xuan', 'politics', {}),
    (0, 1710, '鑄天姥寺鐘', 'The great bell of the Thiên Mụ Pagoda is cast', 'Thien Mu', 'culture', {}),
    (0, 1712, '建博望新府', 'The Nguyễn court moves to Bác Vọng', 'Bac Vong', 'politics', {}),
    (0, 1712, '仁魚入邰陽江', 'A whale comes up the river by Huế; it is netted and led back to the sea', 'Thuan An',
     'other',
     {}),
    (0, 1712, '水潦深五六尺', 'Floods five or six feet deep in Thuận Hóa', 'Bac Vong', 'disaster', {'kind': 'flood'}),
    (0, 1713, '蝗盡死', 'Locusts in Thuận Hóa; floods drown them', 'Bac Vong', 'disaster', {'kind': 'locusts'}),
    (0, 1713, '羅渚山崩', 'A storm brings down the hill of La Chữ', 'La Chu', 'disaster', {'kind': 'landslide'}),
    (0, 1714, '重修天姥寺', 'The Thiên Mụ Pagoda is rebuilt in splendour', 'Thien Mu', 'religion', {}),
    (0, 1715, '遂放火燒城中廬舍', 'The Nguyễn take Longvek; the king of Cambodia burns the city and flees', 'Longvek',
     'battle',
     {}),
    (0, 1715, '匿深引暹兵寇河僊', 'The Siamese sack Hà Tiên', 'Ha Tien', 'battle', {}),
    (0, 1715, '升華、歸寧二府地震', 'Earthquake in Thăng Hoa and Quy Nhơn', 'Quy Nhon', 'disaster', {'kind': 'earthquake'}),
    (0, 1725, '顯宗孝明皇帝崩', 'Nguyễn Phúc Chu dies; his son Phúc Chú becomes lord', 'Bac Vong', 'ruler',
     {'start': '乙巳夏四月戊子', 'most': 120}),
    (0, 1725, '盜殺內贊阮科登', 'Nguyễn Khoa Đăng, the upright judge of the Nguyễn, is murdered', 'Quang Tri',
     'violence', {}),
    (0, 1728, '秋九月，大水', 'Great floods in Thuận Hóa', 'Bac Vong', 'disaster', {'kind': 'flood'}),
    (0, 1730, '秋八月，大潦', 'Great floods in Thuận Hóa', 'Bac Vong', 'disaster', {'kind': 'flood'}),
    (0, 1732, '建龍湖營', 'The garrison of Long Hồ, now Vĩnh Long, is founded', 'Vinh Long', 'founding', {}),
    (0, 1732, '海雲山崩', 'A landslide on the Hải Vân Pass', 'Hai Van', 'disaster', {'kind': 'landslide'}),
    (0, 1736, '開招英閣', 'Mạc Thiên Tứ opens the Chiêu Anh Các, a house of poets, at Hà Tiên', 'Ha Tien', 'culture', {}),
    (0, 1736, '秋八月，大潦', 'Great floods in Thuận Hóa', 'Bac Vong', 'disaster', {'kind': 'flood'}),
    (0, 1736, '廣平地震', 'Earthquake in Quảng Bình', 'Dong Hoi', 'disaster', {'kind': 'earthquake'}),
    (0, 1738, '暴風揚沙折木', 'Hail and a gale kill birds and beasts in Thuận Hóa', 'Bac Vong', 'disaster',
     {'kind': 'hail'}),
    (0, 1738, '肅宗孝寧皇帝崩', 'Nguyễn Phúc Chú dies; his son Phúc Khoát becomes lord', 'Bac Vong', 'ruler',
     {'start': '戊午夏四月壬寅', 'most': 120}),
    (0, 1738, '立正府於富春', 'The Nguyễn court moves back to Phú Xuân', 'Phu Xuan', 'founding', {}),
    (0, 1739, '真臘匿盆侵河僊', "Mạc Thiên Tứ beats a Cambodian army at Hà Tiên; his wife leads the soldiers' wives",
     'Ha Tien', 'battle', {}),
    (0, 1744, '上即王位于富春正府', 'Nguyễn Phúc Khoát takes the title of king', 'Phu Xuan', 'politics',
     {'end': '下詔大赦境內'}),
    (0, 1744, '乃改衣服風俗', 'Nguyễn Phúc Khoát changes the dress of his people', 'Phu Xuan', 'culture', {}),
    (0, 1744, '時鎮邊大水', 'A flood splits the island of Tân Triều at Biên Hòa in two', 'Bien Hoa', 'disaster',
     {'kind': 'flood'}),
    (0, 1746, '初鑄白鉛錢', 'The Nguyễn begin to cast coins of zinc', 'Phu Xuan', 'economy', {}),
    (0, 1747, '清商李文光襲鎮邊營', "The merchant Lý Văn Quang, 'King of Đông Phố', attacks Biên Hòa", 'Bien Hoa', 'revolt',
     {}),
    (0, 1748, '初置嘉定驛路', 'The post road of a thousand leagues is laid through Gia Định', 'Bien Hoa', 'economy', {}),
    (0, 1752, '民多餓死者', 'Famine in the land of the Nguyễn', 'Phu Xuan', 'disaster', {'kind': 'famine'}),
    (0, 1755, '遂護崑蠻男女五千人', 'Nguyễn Cư Trinh saves five thousand Chams from a Cambodian army', 'Saigon', 'battle',
     {'start': '乙亥十七年春', 'end': '駐婆丁山下', 'most': 220}),
    (0, 1757, '匿尊乃獻尋楓龍之地', 'Cambodia gives up Tầm Phong Long: Sa Đéc and Châu Đốc become Vietnamese', 'Chau Doc',
     'founding', {}),
    (0, 1765, '世宗孝武皇帝崩', 'Nguyễn Phúc Khoát dies; the boy Phúc Thuần becomes lord under Trương Phúc Loan', 'Phu Xuan',
     'ruler', {'start': '乙酉夏五月甲午', 'most': 160}),
    (0, 1771, '圍河僊鎮', 'King Taksin of Siam takes Hà Tiên', 'Ha Tien', 'battle', {'start': '乃發水步兵二萬', 'most': 200}),
    (0, 1772, '築新華壘', 'The Nguyễn drive the Siamese from Phnom Penh; the Bán Bích wall is built round Saigon',
     'Saigon',
     'founding', {'start': '以真臘栣瀝最為先鋒'}),
    (0, 1773, '西山賊阮文岳作亂', 'The Tây Sơn brothers rise and take Quy Nhơn', 'Quy Nhon', 'revolt', {'end': '百姓為之騷動。'}),
    (0, 1774, '順化大饑', 'Famine in Thuận Hóa: people eat each other', 'Phu Xuan', 'disaster', {'kind': 'famine'}),
    (0, 1774, '鄭兵犯我都城', 'The Trịnh take Phú Xuân; the Nguyễn lord flees by sea', 'Phu Xuan', 'battle',
     {'year': 1775}),
    (0, 1775, '尊室曔、阮久逸從船皆覆沒', "A storm sinks the ships of the lord's generals on the flight to Gia Định", 'Da Nang',
     'disaster', {'kind': 'storm', 'end': '舟獨無恙。'}),
    (0, 1775, '迎戰于錦沙', 'The Trịnh beat the Tây Sơn at Cẩm Sa', 'Cam Sa', 'battle', {}),
    (0, 1775, '會疫作，鄭兵死者太半', 'Sickness kills more than half of the Trịnh army in Quảng Ngãi', 'Quang Ngai', 'epidemic',
     {'kind': 'epidemic'}),
    (0, 1775, '岳使阮文惠掩擊破之', 'Nguyễn Huệ surprises and beats the Nguyễn army in Phú Yên', 'Phu Yen', 'battle', {}),
    (0, 1776, '賊遂據柴棍，遣其將調遣和', 'The Tây Sơn under Nguyễn Lữ take Saigon', 'Saigon', 'battle', {}),
    (0, 1776, '僭稱西山王', 'Nguyễn Nhạc calls himself King of Tây Sơn at Đồ Bàn', 'Quy Nhon', 'politics', {}),
    (0, 1776, '東山道杜清仁大敗西賊于柴棍', 'Đỗ Thanh Nhơn and his Đông Sơn band win Saigon back', 'Saigon', 'battle',
     {'start': '清仁集東山義旅'}),
    (0, 1777, '賊阮文惠據柴棍', 'Nguyễn Huệ takes Saigon for the Tây Sơn', 'Saigon', 'battle', {'most': 200}),
    (1, 1777, '有鱷魚横過舟前',
     'Nguyễn Ánh alone of his house escapes the Tây Sơn; a crocodile keeps his boat from their ships',
     'Ca Mau', 'other', {'start': '秋九月，賊兵追逼', 'end': '遂移蹕于土硃嶼'}),
    (1, 1777, '十二月，進克柴棍', 'Nguyễn Ánh, fifteen years old, wins Saigon back from the Tây Sơn', 'Saigon', 'battle',
     {'year': 1778, 'start': '十一月，襲擊賊調遣和', 'note': 'The twelfth month began on 30 December 1777.'}),
    (1, 1780, '帝即王位', 'Nguyễn Ánh takes the title of king at Saigon', 'Saigon', 'politics', {}),
    (1, 1782, '幔槐死之', 'The Tây Sơn fleet wins at Cần Giờ; the Frenchman Mạn Hòe (Manuel) dies with his ship',
     'Can Gio',
     'battle', {'start': '賊兵至芹蒢海口'}),
    (1, 1782, '我師克復嘉定', 'Châu Văn Tiếp wins Saigon back for Nguyễn Ánh', 'Saigon', 'battle', {}),
    (1, 1783, '圍之三匝', 'A storm wrecks the Tây Sơn fleet that has Nguyễn Ánh trapped at Côn Đảo', 'Con Dao',
     'disaster',
     {'kind': 'storm'}),
    (1, 1783, '與之偕景', 'Nguyễn Ánh sends his son Cảnh, four years old, with the bishop Pigneau to France', 'Phu Quoc',
     'politics', {'start': '帝曰：“古者列國相交'}),
    (1, 1787, '筆須稽人安尊磊', 'A Portuguese envoy offers Nguyễn Ánh in Bangkok fifty ships from Goa', 'Bangkok',
     'politics',
     {}),
    (1, 1789, '皇長子景歸自西洋', 'Prince Cảnh comes back from France with the bishop Pigneau', 'Can Gio', 'politics', {}),
    (1, 1789, '暹羅旱饑', 'Drought and famine in Siam; Gia Định sells it rice', 'Bangkok', 'disaster',
     {'kind': 'famine'}),
    (1, 1790, '是歲米貴民饑', 'Dear rice and hunger in Gia Định', 'Saigon', 'disaster', {'kind': 'famine'}),
    (1, 1791, '大旱，民艱食', 'Drought in Gia Định', 'Saigon', 'disaster', {'kind': 'drought'}),
    (1, 1793, '户部參知阮德晊', "A storm sinks ships of Nguyễn Ánh's fleet on the way back to Gia Định", 'Binh Thuan',
     'disaster', {'kind': 'storm', 'start': '帝還師嘉定'}),
    (1, 1793, '名延慶城', 'Nguyễn Ánh builds the citadel of Diên Khánh', 'Dien Khanh', 'founding', {}),
    (1, 1793, '暹羅民饑', 'Famine in Siam; it buys rice at Rạch Giá', 'Bangkok', 'disaster', {'kind': 'famine'}),
    (1, 1794, '自是遂去順城王號', "The last lord of Champa is executed and his title ends", 'Phan Ri', 'politics',
     {'start': '壬寅，西山入寇'}),
    (1, 1796, '富安以外歲饑', 'Famine north of Phú Yên', 'Quy Nhon', 'disaster', {'kind': 'famine'}),
    (1, 1798, '富安民饑', 'Famine in Phú Yên; the hungry go to Diên Khánh', 'Phu Yen', 'disaster', {'kind': 'famine'}),
    (1, 1799, '改其城爲平定城', 'Nguyễn Ánh takes Quy Nhơn and names it Bình Định', 'Quy Nhon', 'battle',
     {'start': '賊大總管黎文清'}),
    (1, 1799, '賊船多漂没', 'A storm wrecks a Tây Sơn fleet at Sa Huỳnh', 'Sa Huynh', 'disaster', {'kind': 'storm'}),
    (1, 1799, '鎮邊大水', 'A flood carries off more than a thousand houses at Biên Hòa', 'Bien Hoa', 'disaster',
     {'kind': 'flood'}),
    (1, 1800, '河僊饑', 'Famine at Hà Tiên', 'Ha Tien', 'disaster', {'kind': 'famine'}),
    (1, 1800, '平順颶風', 'A typhoon off Bình Thuận drowns more than a hundred sailors', 'Binh Thuan', 'disaster',
     {'kind': 'storm'}),
    (1, 1801, '戊寅，克復舊京', 'Nguyễn Ánh takes back Phú Xuân, the old capital of his house', 'Phu Xuan', 'battle', {}),
    (1, 1801, '平定城圍久食盡', 'Bình Định falls to the Tây Sơn; its defender Võ Tánh burns himself', 'Quy Nhon',
     'battle', {}),
    (1, 1802, '嘉定饑，詔留鎮臣', 'Famine in Gia Định', 'Saigon', 'disaster', {'kind': 'famine'}),
    (1, 1803, '鑄大銅礮九', 'Nine great bronze guns are cast at Huế and named for the seasons and the elements',
     'Phu Xuan',
     'culture', {}),
    (1, 1803, '築昇龍城', 'The citadel of Thăng Long is rebuilt', 'Hanoi', 'founding', {}),
    (1, 1803, '水舍、火舍二國', 'Envoys of the highland Kings of Water and of Fire come to Phú Yên', 'Phu Yen', 'politics',
     {'note': 'The two were the sacred lords of the Jarai.'}),
    (1, 1803, '紅毛遣使來獻方物', 'The English ask for a trading post at Đà Nẵng; Gia Long refuses', 'Da Nang',
     'politics', {}),
    (1, 1803, '初鑄嘉隆通寶錢', 'The first coins of Gia Long are cast', 'Phu Xuan', 'economy', {}),
    (1, 1803, '建國子監督學堂', 'The National Academy is founded at Huế', 'Phu Xuan', 'culture', {}),
    (1, 1803, '北城大水，堤潰', 'The dykes of the Red River break and drown the fields', 'Hanoi', 'disaster',
     {'kind': 'flood'}),
    (1, 1803, '廣南饑，發倉米', 'Famine in Quảng Nam', 'Quang Nam', 'disaster', {'kind': 'famine'}),
    (1, 1803, '布政外州饑', 'Famine in Bố Chính', 'Bo Chinh', 'disaster', {'kind': 'famine'}),
    (1, 1803, '帝以乂安民饑', 'Famine in Nghệ An', 'Nghe An', 'disaster', {'kind': 'famine'}),
    (1, 1803, '廣南、清華有蝗', 'Locusts in Quảng Nam and Thanh Hóa', 'Thanh Hoa', 'disaster', {'kind': 'locusts'}),
    (1, 1804, '呂宋饑', 'Famine on Luzon; it buys rice at Gia Định', 'Manila', 'disaster', {'kind': 'famine'}),
    (1, 1804, '邦交大禮成', 'The envoy of the Qing invests Gia Long at Thăng Long', 'Hanoi', 'politics',
     {'note': 'The seal he brought named the country Việt Nam.'}),
    (1, 1804, '北城大水，堤潰', 'The dykes of the Red River break again', 'Hanoi', 'disaster', {'kind': 'flood'}),
    (1, 1804, '砌築宮城、皇城', 'Gia Long has the palace city of Huế built', 'Phu Xuan', 'founding', {}),
    (1, 1804, '築山南下鎮土城', 'The citadel of Nam Định is built', 'Nam Dinh', 'founding', {}),
    (1, 1804, '平定疫', 'An epidemic in Bình Định', 'Quy Nhon', 'epidemic', {'kind': 'epidemic'}),
    (1, 1804, '清華颶風水溢', 'A typhoon floods Thanh Hóa', 'Thanh Hoa', 'disaster', {'kind': 'storm'}),
    (1, 1804, '東池失火', 'Fire burns more than a hundred houses at Huế', 'Phu Xuan', 'disaster', {'kind': 'fire'}),
    (1, 1805, '癸未，築京城', 'The walls of the citadel of Huế are raised', 'Phu Xuan', 'founding', {}),
    (1, 1805, '山南下真定、武僊二縣疫', 'An epidemic at Chân Định and Vũ Tiên', 'Thai Binh', 'epidemic', {'kind': 'epidemic'}),
    (1, 1805, '久不雨，帝以爲憂', 'Drought from Thanh Hóa to Bình Hòa', 'Phu Xuan', 'disaster', {'kind': 'drought'}),
    (1, 1805, '萬象國長昭阿弩遣使來貢', 'King Anouvong of Vientiane sends tribute to Huế', 'Cam Lo', 'politics', {}),
    (1, 1806, '帝即皇帝位于太和殿', 'Gia Long takes the title of emperor at Huế', 'Phu Xuan', 'politics', {}),
    (1, 1806, '北城大水，堤潰', 'The dykes of the Red River break and wash houses away', 'Hanoi', 'disaster',
     {'kind': 'flood'}),
    (1, 1807, '畿内不雨', 'Drought at Huế', 'Phu Xuan', 'disaster', {'kind': 'drought'}),
    (1, 1807, '北城颶風', 'A typhoon in Bắc Thành, the north', 'Hanoi', 'disaster', {'kind': 'storm'}),
    (1, 1807, '山南下堤潰', 'The dykes break in Sơn Nam Hạ', 'Nam Dinh', 'disaster', {'kind': 'flood'}),
    (1, 1807, '來請封', 'Gia Long invests Ang Chan as king of Cambodia', 'Longvek', 'politics', {}),
    (1, 1807, '初開乂安以北鄉試科', 'The Nguyễn hold their first examinations, for the north; 62 pass', 'Hanoi', 'culture',
     {}),
    (1, 1807, '築京城旗臺', 'The Flag Tower of Huế is built', 'Phu Xuan', 'founding', {}),
    (1, 1807, '圍天長府', 'Rebels besiege Thiên Trường in Sơn Nam Hạ', 'Nam Dinh', 'revolt', {}),
    (1, 1808, '建文廟', 'The Temple of Literature of Huế is built', 'Van Thanh', 'founding', {}),
    (1, 1808, '蘇盧吹羅門搭載', 'An English ship brings 500 shipwrecked Chinese to Đà Nẵng', 'Da Nang', 'other', {}),
    (1, 1808, '畿内雨雹', 'Hail at Huế', 'Phu Xuan', 'disaster', {'kind': 'hail'}),
    (1, 1808, '帝以歲旱民饑', 'Drought and hunger in Nghệ An', 'Nghe An', 'disaster',
     {'kind': 'famine', 'start': '緩乂安民'}),
    (1, 1808, '乂安城外市舖失火', 'Fire burns more than 280 houses outside the citadel of Nghệ An', 'Nghe An', 'disaster',
     {'kind': 'fire'}),
    (1, 1808, '廣平大水', 'Floods drown many people and animals in Quảng Bình', 'Dong Hoi', 'disaster',
     {'kind': 'flood'}),
    (1, 1808, '平和大水', 'Floods in Bình Hòa, now Khánh Hòa', 'Dien Khanh', 'disaster', {'kind': 'flood'}),
    (1, 1809, '廣平饑', 'Famine in Quảng Bình', 'Dong Hoi', 'disaster', {'kind': 'famine'}),
    (1, 1809, '北城颶風', 'A typhoon drives the sea over the coast of Hải Dương and Sơn Nam Hạ', 'Red River coast',
     'disaster',
     {'kind': 'storm'}),
    (1, 1810, '北城民饑', 'Famine in the north after drought and floods', 'Hanoi', 'disaster', {'kind': 'famine'}),
    (1, 1810, '畿内颶風', 'A typhoon floods Huế and sinks ships at Thuận An and Tư Dung', 'Phu Xuan', 'disaster',
     {'kind': 'storm'}),
    (1, 1811, '山南饑', 'Famine in Sơn Nam; the hungry band together to rob', 'Phu Ly', 'disaster', {'kind': 'famine'}),
    (1, 1811, '平順至北城久不雨', 'Drought from Bình Thuận to the north', 'Quy Nhon', 'disaster', {'kind': 'drought'}),
    (1, 1811, '京師颶風', 'A typhoon and a flood eight feet above the usual wreck houses at Huế', 'Phu Xuan', 'disaster',
     {'kind': 'storm'}),
    (1, 1811, '平定、富安大水', 'Floods wash houses away in Bình Định and Phú Yên', 'Phu Yen', 'disaster',
     {'kind': 'flood'}),
    (1, 1812, '以暹兵寇羅壁', 'A Siamese army with Prince Ang Snguon takes Longvek; King Ang Chan flees to Saigon',
     'Longvek', 'war', {}),
    (1, 1812, '廣平雨雹', 'Hail in Quảng Bình', 'Dong Hoi', 'disaster', {'kind': 'hail'}),
    (1, 1812, '平定雨雹', 'Hail in Bình Định', 'Quy Nhon', 'disaster', {'kind': 'hail'}),
    (1, 1812, '天久不雨，帝以爲憂', 'Drought; Gia Long frees prisoners and asks for plain speech', 'Phu Xuan', 'disaster',
     {'kind': 'drought'}),
    (1, 1812, '清華、清平地震', 'Earthquake in Thanh Hóa and Ninh Bình', 'Thanh Hoa', 'disaster', {'kind': 'earthquake'}),
    (1, 1812, '律書成', 'The code of Gia Long is finished: 398 articles in 22 books', 'Phu Xuan', 'politics', {}),
    (1, 1813, '畿内雨雹', 'Hail at Huế', 'Phu Xuan', 'disaster', {'kind': 'hail'}),
    (1, 1813, '乂安地震', 'Earthquake in Nghệ An', 'Nghe An', 'disaster', {'kind': 'earthquake'}),
    (1, 1813, '大發舟師一萬三千餘人', 'Lê Văn Duyệt takes King Ang Chan home to Cambodia with 13,000 men', 'Longvek', 'war',
     {}),
    (1, 1813, '廣義、平定大水', 'Floods drown the rice in Quảng Ngãi and Bình Định', 'Quang Ngai', 'disaster',
     {'kind': 'flood'}),
    (1, 1813, '南榮、盧淹二城成', 'The Vietnamese finish forts at Phnom Penh and Lovea Em and keep a garrison there',
     'Phnom Penh', 'founding', {}),
    (1, 1814, '平定蓬山大潦', 'A great flood and hunger at Bồng Sơn', 'Bong Son', 'disaster', {'kind': 'flood'}),
    (1, 1814, '廣德疫', 'An epidemic at Huế; a house for the sick is opened', 'Phu Xuan', 'epidemic',
     {'kind': 'epidemic'}),
    (1, 1814, '清、乂以北大疫', 'A great epidemic from Nghệ An to the north', 'Thanh Hoa', 'epidemic', {'kind': 'epidemic'}),
    (1, 1814, '清華颶風', 'A typhoon in Thanh Hóa', 'Thanh Hoa', 'disaster', {'kind': 'storm'}),
    (1, 1815, '廣平里和火', 'Fire burns 500 houses at Lý Hòa', 'Ly Hoa', 'disaster', {'kind': 'fire'}),
    (1, 1815, '山西、山南上大水', 'Floods in Sơn Tây and upper Sơn Nam spoil the fields of 214 villages', 'Son Tay',
     'disaster',
     {'kind': 'flood'}),
    (1, 1815, '乂安疫', 'An epidemic in Nghệ An', 'Nghe An', 'epidemic', {'kind': 'epidemic'}),
    (1, 1816, '北城諸鎮久不雨', 'Drought in the north', 'Hanoi', 'disaster', {'kind': 'drought'}),
    (1, 1816, '冊立皇四子爲皇太子', 'Gia Long makes his fourth son, later the emperor Minh Mạng, crown prince', 'Phu Xuan',
     'politics', {'start': '己未，帝御太和殿'}),
    (1, 1816, '富安大水', 'Floods and hunger in Phú Yên', 'Phu Yen', 'disaster', {'kind': 'flood'}),
    (1, 1816, '乂安饑', 'Famine in Nghệ An', 'Nghe An', 'disaster', {'kind': 'famine'}),
    (1, 1816, '甘露、哀牢二道民饑', 'Famine in the hills of Cam Lộ', 'Cam Lo', 'disaster', {'kind': 'famine'}),
    (1, 1816, '延嗣公黎維', 'A plot to make Lê Duy Hoán, the heir of the Lê, emperor is found out', 'Thanh Hoa',
     'revolt', {}),
    (1, 1817, '廣南蝗', 'Locusts in Quảng Nam', 'Quang Nam', 'disaster', {'kind': 'locusts'}),
    (1, 1817, '廣治蝗', 'Locusts in Quảng Trị', 'Quang Tri', 'disaster', {'kind': 'locusts'}),
    (1, 1817, '暹羅使船如清', 'The ship of a Siamese embassy to China is driven into Đà Nẵng by a storm and burns',
     'Da Nang',
     'other', {}),
    (1, 1817, '仰藥而死',
     'Nguyễn Văn Thành, head of the work on the code of laws, takes poison after a charge of treason',
     'Phu Xuan', 'death', {'start': '對獄而出'}),
    (1, 1817, '嘉定牛渚河清', 'The river at Saigon runs clear for twelve days', 'Saigon', 'other', {}),
    (1, 1817, '乂安地震', 'Earthquake in Nghệ An', 'Nghe An', 'disaster', {'kind': 'earthquake'}),
    (1, 1817, '真臘饑', 'Famine in Cambodia; it buys rice in Gia Định', 'Phnom Penh', 'disaster', {'kind': 'famine'}),
    (1, 1817, '浚三溪江', 'The Thoại Hà canal is dug to join Long Xuyên with Rạch Giá', 'Nui Sap', 'founding', {}),
    (1, 1817, '富浪沙船泊于沱㶞', 'A French ship tells the port of Đà Nẵng that France has a king again', 'Da Nang',
     'politics', {}),
    (1, 1818, '砌築京城，命黄公理', 'The walls of Huế are faced with brick and get 24 bastions', 'Phu Xuan', 'founding',
     {}),
    (1, 1818, '乂安潦', 'Floods in Nghệ An', 'Nghe An', 'disaster', {'kind': 'flood'}),
    (1, 1818, '真臘民饑', 'Famine in Cambodia again', 'Phnom Penh', 'disaster', {'kind': 'famine'}),
    (1, 1819, '帝以二鎮歲饑', 'Famine and bands of robbers in Nghệ An and Thanh Hóa; Lê Văn Duyệt is sent', 'Nghe An',
     'disaster', {'kind': 'famine'}),
    (1, 1819, '初築廣義平蠻道長壘', 'The Long Wall of Quảng Ngãi is built against the hill peoples', 'Quang Ngai',
     'founding', {}),
    (1, 1819, '賜名保定河', 'The Bảo Định canal is dug to Mỹ Tho', 'My Tho', 'founding', {}),
    (1, 1819, '賜名永濟河', 'Gia Long orders the Vĩnh Tế canal from Châu Đốc to Hà Tiên', 'Chau Doc', 'founding', {}),
    (1, 1819, '清華以北諸鎮大水', 'Floods from Thanh Hóa to the north', 'Thanh Hoa', 'disaster', {'kind': 'flood'}),
    (1, 1819, '富安天鼓鳴', "A 'drum in the sky' over Phú Yên", 'Phu Yen', 'other',
     {'year': 1820, 'note': 'The compilers add that houses shook from Cù Mông to Đại Lãnh under a clear sky; it may '
                            'have been a bolide or an earthquake. The twelfth month began on 16 January 1820.'}),
    (1, 1819, '帝崩于中和殿', 'Death of Gia Long, the first Nguyễn emperor', 'Phu Xuan', 'death',
     {'year': 1820, 'note': 'The day is 3 February 1820.'}),
]


def log(*a):
    print(*a, file=sys.stderr)


def link(part, n):
    return 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(f'{BOOK}/{PARTS[part][0]}/卷{n:02d}')


def page(part, n):
    t = f'{BOOK}/{PARTS[part][0]}/卷{n:02d}'
    raw = fetch('https://zh.wikisource.org/wiki/' + urllib.parse.quote(t) + '?action=raw', cache_key='viet|' + t,
                ext='.txt', min_gap=12.0)
    return raw.decode('utf-8') if isinstance(raw, bytes) else raw


def clean(s):
    """The text without its notes, references and markup."""
    s = re.sub(r'<ref[^>]*/>|<ref[^>]*>.*?</ref>|</?onlyinclude>|</?noinclude>', '', s, flags=re.S)
    for _ in range(4):
        s = re.sub(r'\{\{(?:注|註|annotate|Annotate|\*)\|(?:[^{}]|\{[^{}]*\})*\}\}', '', s)
    s = re.sub(r'\{\{[^{}|]*\|([^{}|]*)\}\}', r'\1', s)
    s = re.sub(r'\{\{[^{}]*\}\}', '', s)
    s = re.sub(r"'''?|\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r'\1', s)
    return s.replace('　', '').strip()


def gz(y):
    return GAN[(y - 4) % 10] + ZHI[(y - 4) % 12]


def entries(part):
    """The paragraphs of a part: (volume, year, text)."""
    last = PARTS[part][2]
    for n in range(1, PARTS[part][1] + 1):
        for line in clean(page(part, n)).split('\n'):
            line = line.strip()
            if not line or line.startswith(('{', '|', '}', '[[', '==', '大南寔錄')):
                continue
            m = YEAR.match(line)
            if m:
                y = next(y for y in range(last, last + 61) if gz(y) == m.group(1) + m.group(2))
                if y > last + 3:
                    log('a jump in the years:', PARTS[part][0], n, last, '->', y, line[:30])
                last = y
            yield n, last, line


def load_known(data):
    """{year: [(label, lon, lat)]} of our disasters in and near Vietnam (but this tool's)."""
    known = collections.defaultdict(list)
    for f in os.listdir(os.path.join(data, 'events')):
        m = re.match(r'(-?\d+)_(-?\d+)\.json$', f)
        if not m or int(m.group(2)) < 1550 or int(m.group(1)) > 1820:
            continue
        with open(os.path.join(data, 'events', f), encoding='utf-8') as fh:
            block = json.load(fh)
        for e in block.get('events', []):
            y, lo, la = e.get('y'), e.get('lo'), e.get('la')
            if str(e.get('i', '')).startswith(IDS) or None in (y, lo, la) or not 1550 <= y <= 1820:
                continue
            if 100 <= lo <= 114 and 7 <= la <= 25 and e.get('t') in ('disaster', 'epidemic'):
                known[y].append((e.get('l', ''), lo, la))
    return known


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else os.path.join(TOOLS, '..', 'data')
    out_path = args[args.index('--out') + 1] if '--out' in args else os.path.join(TOOLS, 'curated', 'added',
                                                                                 'dainam_thucluc.json')
    texts = [collections.defaultdict(list), collections.defaultdict(list)]
    used = {p for p, *_ in PICKS}
    for part in used:
        for n, y, s in entries(part):
            texts[part][y].append((n, s))
    known = load_known(data)
    recs, dropped = [], []
    for part, y, key, label, place, t, o in PICKS:
        hits = [(n, s) for n, s in texts[part][y] if key in s]
        if len(hits) != 1:
            raise SystemExit(f'{y} {key}: found in {len(hits)} entries')
        n, s = hits[0]
        lon, lat, near, mc = PLACES[place]
        yy = o.get('year', y)
        if o.get('kind') and o['kind'] in K.WORDS:
            hit = K.known_as(o['kind'], yy, lon, lat, known)
            if hit:
                dropped.append((yy, label, hit))
                continue
        q = K.quote(s, o.get('start', key), o.get('most', 160), o.get('end'))
        d = (f'Recorded in the Đại Nam thực lục (大南寔錄), the veritable records of the Nguyễn, {PARTS[part][3]}, '
             f'vol. {n}: {y} ({gz(y)}): 「{q}」.')
        if o.get('note'):
            d += ' ' + o['note']
        r = {'y': yy, 'l': label, 't': t, 'src': link(part, n),
             'srcn': f'Đại Nam thực lục, {PARTS[part][4]} (vol. {n})', 'ds': 'public domain',
     'd': d, 'lo': lon, 'la': lat}
        if near:
            r['ap'] = 1
        r['mc'] = mc
        recs.append(r)
    recs.sort(key=lambda r: r['y'])
    events = [dict({'i': f'{IDS}{r["y"]}x{i + 1}', 'l': r['l'], 'y': r['y'], 't': r['t'], 's': 1},
                   **{k: r[k] for k in r if k not in ('l', 'y', 't')}) for i, r in enumerate(recs)]
    for x in dropped:
        log('known:', *x)
    log(f'{len(events)} records written, {events[0]["y"]} to {events[-1]["y"]}; {len(dropped)} already in our events')
    log(' '.join(f'{k}:{v}' for k, v in collections.Counter(e['t'] for e in events).most_common()))
    obj = {'source': ('the Đại Nam thực lục (大南寔錄), the veritable records of the Nguyễn, early annals and first '
                      'reign, the text of Wikisource (public domain), https://zh.wikisource.org/wiki/' +
                      urllib.parse.quote(BOOK) + ', as tools/dainam_thucluc.py reads it'),
           'events': events}
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    log('wrote', out_path)


if __name__ == '__main__':
    main()
