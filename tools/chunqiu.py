#!/usr/bin/env python3
"""Events of the Spring and Autumn Annals (Chunqiu), 722 to 481 BC, from the classic's text on Wikisource.

Our events before 500 BC are the thinnest of all (about 2,900, a quarter of them eclipses), and China's are a few
hundred. The Chunqiu is the chronicle of the state of Lu from the first year of Duke Yin (722 BC) to the fourteenth
of Duke Ai (481 BC), year by year, in about 1,900 short entries written to fixed formulas: "the Marquis of Qi,
Lufu, died", "the people of Ju attacked Qi (杞) and took Moulou", "great floods", "locusts", "the Duke made a
covenant with the Earl of Zheng at Yue". Its years are those every history of the period uses (Duke Yin 1 = 722
BC); its months are those of the Zhou calendar (the first month falls around the winter solstice), so the records
keep the year and give the season and month in words.

    python3 tools/chunqiu.py [--data data]

reads the classic's twelve sections, one for each Duke of Lu (https://zh.wikisource.org/wiki/春秋經, the text in
the public domain; the pages are read as /wiki/TITLE?action=raw, which robots.txt allows, twelve seconds apart, and
kept in tools/cache), and turns the entries of these formulas into events, with the English of the formula:

  - deaths of rulers ("X卒", "天王崩", "公薨"), named by the burial the chronicle records after them ("葬宋穆公":
    the Duke of Song who died is Duke Mu of Song) or, for the rulers whose burial it does not record, by their
    personal name (RULERS, from the Shiji's tables); deaths of the great officers of Lu; murders of rulers;
  - attacks, invasions, sieges, the entry into a capital, the taking of a town, the end of a state ("伐", "侵",
    "圍", "入", "取", "滅"), battles ("戰", "敗績"), covenants ("盟") and the meetings of three states or more;
  - rulers fleeing their state ("出奔") or seized ("執"), states moving their capital ("遷"), the walling of towns;
  - floods, droughts, famines, locusts and other pests, earthquakes, landslides, hail, frost, warm winters without
    ice, fires, comets, a meteor shower and a fall of meteorites, and a few reforms of Lu (the tax on land of 594
    BC, the three armies of 562 BC); eclipses are left out (our eclipses come from a catalogue of all of them).

Each event is put at the capital of the state it concerns, or at the place of a battle or covenant that is known,
and marked approximate: most of the chronicle's towns are not placed. An entry that names no state is Lu's (an
entry that goes on from the one before, "遂伐曹", "and then attacked Cao", keeps its states). The description gives
the year of the Duke of Lu, the season and month, and the entry in Chinese. Names are in pinyin (pypinyin, pip
install pypinyin), with the readings of a few characters set by hand (READING); two states of the same pinyin keep
a tone mark (Qi 齊 and Qǐ 杞, Xu 許 and Xú 徐) and 衛 is Wey, as in English histories. A part of the Wikisource text
is in simplified characters; they are read as the traditional ones (SIMPLIFIED). Left out: an event our events of
that year or the year before or after already have (a battle of the same place, the death or murder of the same
ruler), entries of visits, embassies, marriages, burials, sacrifices and rites, the return of the Duke from a
campaign, and entries whose formula is not one of these.

Writes tools/curated/added/chunqiu.json ('tp1a…').
"""
import collections
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fetch  # noqa: E402

TOOLS = os.path.dirname(os.path.abspath(__file__))
SRC = 'https://zh.wikisource.org/wiki/%E6%98%A5%E7%A7%8B%E7%B6%93'
SOURCE = 'Spring and Autumn Annals (Chunqiu), the text of Wikisource (public domain)'

DUKES = [('隱', 'Yin', 722, 11), ('桓', 'Huan', 711, 18), ('莊', 'Zhuang', 693, 32), ('閔', 'Min', 661, 2),
         ('僖', 'Xi', 659, 33), ('文', 'Wen', 626, 18), ('宣', 'Xuan', 608, 18), ('成', 'Cheng', 590, 18),
         ('襄', 'Xiang', 572, 31), ('昭', 'Zhao', 541, 32), ('定', 'Ding', 509, 15), ('哀', 'Ai', 494, 14)]

# state: (English name, [(from year, capital, lon, lat)] or None) -- capitals of the period, approximate
STATES = {
    '魯': ('Lu', [(-9999, 'Qufu', 116.991, 35.596)]),
    '齊': ('Qi', [(-9999, 'Linzi', 118.350, 36.855)]),
    '晉': ('Jin', [(-9999, 'Jiang', 111.720, 35.710), (-585, 'Xintian', 111.360, 35.620)]),
    '楚': ('Chu', [(-9999, 'Ying', 112.180, 30.430)]),
    '荊': ('Chu', [(-9999, 'Ying', 112.180, 30.430)]),
    '宋': ('Song', [(-9999, 'Shangqiu', 115.650, 34.400)]),
    '衛': ('Wey', [(-9999, 'Chaoge', 114.200, 35.600), (-658, 'Chuqiu', 114.520, 35.570),
                  (-629, 'Diqiu', 115.030, 35.700)]),
    '鄭': ('Zheng', [(-9999, 'Xinzheng', 113.740, 34.400)]),
    '陳': ('Chen', [(-9999, 'Wanqiu', 114.880, 33.730)]),
    '蔡': ('Cai', [(-9999, 'Shangcai', 114.260, 33.260), (-529, 'Xincai', 114.980, 32.750),
                  (-493, 'Zhoulai', 116.780, 32.650)]),
    '曹': ('Cao', [(-9999, 'Taoqiu', 115.570, 35.070)]),
    '秦': ('Qin', [(-9999, 'Yong', 107.390, 34.520)]),
    '吳': ('Wu', [(-9999, 'Gusu', 120.580, 31.300)]),
    '於越': ('Yue', [(-9999, 'Kuaiji', 120.580, 30.000)]),
    '于越': ('Yue', [(-9999, 'Kuaiji', 120.580, 30.000)]),
    '北燕': ('Yan', [(-9999, 'Ji', 116.400, 39.900)]),
    '越': ('Yue', [(-9999, 'Kuaiji', 120.580, 30.000)]),
    '許': ('Xu', [(-9999, 'Xu', 113.850, 34.040), (-576, 'Ye', 113.350, 33.620)]),
    '徐': ('Xú', [(-9999, 'Xu', 118.220, 33.470)]),
    '莒': ('Ju', [(-9999, 'Ju', 118.830, 35.580)]),
    '小邾': ('Lesser Zhu', [(-9999, 'Ni', 117.400, 35.100)]),
    '郳': ('Lesser Zhu', [(-9999, 'Ni', 117.400, 35.100)]),
    '邾': ('Zhu', [(-9999, 'Zhu', 117.000, 35.360)]),
    '杞': ('Qǐ', [(-9999, 'Yongqiu', 114.780, 34.550), (-646, 'Yuanling', 119.200, 36.400)]),
    '紀': ('Ji', [(-9999, 'Ji', 118.790, 36.850)]),
    '滕': ('Teng', [(-9999, 'Teng', 117.170, 35.100)]),
    '薛': ('Xue', [(-9999, 'Xue', 117.250, 34.980)]),
    '郯': ('Tan', [(-9999, 'Tan', 118.350, 34.610)]),
    '譚': ('Tán', [(-9999, 'Tan', 117.450, 36.680)]),
    '鄫': ('Zeng', [(-9999, 'Zeng', 117.800, 34.800)]),
    '燕': ('Yan', [(-9999, 'Ji', 116.400, 39.900)]),
    '虞': ('Yu', [(-9999, 'Yu', 110.960, 34.940)]),
    '虢': ('Guo', [(-9999, 'Shangyang', 111.190, 34.780)]),
    '邢': ('Xing', [(-9999, 'Xingtai', 114.500, 37.070), (-659, 'Yiyi', 115.900, 36.500)]),
    '梁': ('Liang', [(-9999, 'Liang', 110.440, 35.480)]),
    '鄧': ('Deng', [(-9999, 'Deng', 112.100, 32.000)]),
    '隨': ('Sui', [(-9999, 'Sui', 113.370, 31.690)]),
    '息': ('Xi', [(-9999, 'Xi', 114.740, 32.340)]),
    '江': ('Jiang', [(-9999, 'Jiang', 114.400, 32.600)]),
    '黃': ('Huang', [(-9999, 'Huang', 115.050, 32.130)]),
    '弦': ('Xian', [(-9999, 'Xian', 114.900, 32.000)]),
    '沈': ('Shen', [(-9999, 'Shen', 115.250, 33.050)]),
    '頓': ('Dun', [(-9999, 'Dun', 114.600, 33.550)]),
    '胡': ('Hu', [(-9999, 'Hu', 115.810, 32.900)]),
    '六': ('Lu (六)', [(-9999, 'Lu', 116.500, 31.750)]),
    '蓼': ('Liao', [(-9999, 'Liao', 115.650, 32.180)]),
    '舒': ('Shu', [(-9999, 'Shu', 116.950, 31.460)]),
    '巢': ('Chao', [(-9999, 'Chao', 117.870, 31.600)]),
    '鍾離': ('Zhongli', [(-9999, 'Zhongli', 117.560, 32.870)]),
    '州來': ('Zhoulai', [(-9999, 'Zhoulai', 116.720, 32.700)]),
    '庸': ('Yong', [(-9999, 'Yong', 110.230, 32.230)]),
    '夔': ('Kui', [(-9999, 'Kui', 110.980, 30.820)]),
    '巴': ('Ba', [(-9999, 'Ba', 106.550, 29.560)]),
    '遂': ('Sui (遂)', [(-9999, 'Sui', 116.800, 35.880)]),
    '萊': ('Lai', [(-9999, 'Lai', 120.480, 37.640)]),
    '偪陽': ('Biyang', [(-9999, 'Biyang', 117.660, 34.620)]),
    '項': ('Xiang', [(-9999, 'Xiang', 114.900, 33.450)]),
    '戴': ('Dai', [(-9999, 'Dai', 115.150, 34.650)]),
    '蕭': ('Xiao', [(-9999, 'Xiao', 116.940, 34.180)]),
    '宿': ('Su', [(-9999, 'Su', 116.470, 35.930)]),
    '郕': ('Cheng', [(-9999, 'Cheng', 116.600, 35.800)]),
    '牟': ('Mou', [(-9999, 'Mou', 117.680, 36.200)]),
    '溫': ('Wen', [(-9999, 'Wen', 113.080, 34.940)]),
    '滑': ('Hua', [(-9999, 'Hua', 112.800, 34.700)]),
    '鮮虞': ('Xianyu', [(-9999, 'Xianyu', 114.570, 38.150)]),
    '潞': ('Lu (潞)', [(-9999, 'Lu', 113.220, 36.330)]),
    '王': ('Zhou', [(-9999, 'Luoyi', 112.450, 34.680)]),
    '京師': ('Zhou', [(-9999, 'Luoyi', 112.450, 34.680)]),
    '戎': ('the Rong', None),
    '北戎': ('the Northern Rong', None),
    '山戎': ('the Mountain Rong', [(-9999, '', 117.500, 40.300)]),
    '陸渾之戎': ('the Luhun Rong', [(-9999, '', 112.150, 34.150)]),
    '狄': ('the Di', None),
    '赤狄': ('the Red Di', [(-9999, '', 113.100, 36.300)]),
    '白狄': ('the White Di', [(-9999, '', 110.000, 37.000)]),
    '淮夷': ('the Huai Yi', [(-9999, '', 118.500, 33.300)]),
}
STATE_ALT = '|'.join(sorted(STATES, key=len, reverse=True))
PEOPLES = {k for k, v in STATES.items() if v[0].startswith('the ')}
# states whose capital an entry "at X" (于X) means; the other names are also towns of other states
CAPITAL_PLACES = {'魯', '齊', '晉', '楚', '宋', '衛', '鄭', '陳', '蔡', '曹', '秦', '吳', '許', '莒', '邾', '杞',
                  '滕', '薛', '郯', '王', '京師'}
TITLE = {'公': 'Duke', '侯': 'Marquis', '伯': 'Earl', '子': 'Viscount', '男': 'Baron'}
# officers of the King of Zhou who head a party (單伯, 宰周公...)
ZHOU_PEOPLE = ('王人', '王子', '天王', '宰周公', '周公', '單伯', '單子', '劉子', '劉夏', '尹子', '尹氏', '祭公',
               '凡伯', '毛伯', '召伯', '宰')

# known places of battles, covenants and meetings: (lon, lat)
PLACES = {
    '城濮': (115.53, 35.56), '邲': (113.55, 34.85), '鞌': (117.00, 36.68), '鄢陵': (114.18, 34.10),
    '鄢': (114.18, 34.10), '泓': (115.30, 34.10), '殽': (111.70, 34.60), '彭衙': (109.60, 35.18),
    '令狐': (110.78, 35.15), '河曲': (110.30, 34.66), '大棘': (115.33, 34.10), '麻隧': (108.84, 34.53),
    '長勺': (117.70, 36.20), '乾時': (118.20, 36.80), '柏舉': (115.03, 31.18), '雞父': (115.65, 32.18),
    '艾陵': (117.60, 36.20), '黃池': (114.42, 35.04), '葵丘': (114.82, 34.82), '踐土': (113.94, 35.05),
    '召陵': (114.05, 33.63), '首止': (115.07, 34.43), '北杏': (116.25, 36.33), '鄄': (115.51, 35.56),
    '柯': (116.00, 36.20), '澶淵': (115.03, 35.76), '戚': (114.98, 35.78), '申': (112.53, 33.00),
    '平丘': (114.42, 35.04), '皋鼬': (113.95, 33.80), '鐵': (115.08, 35.73), '溴梁': (112.60, 35.07),
    '湨梁': (112.60, 35.07), '雞澤': (114.87, 36.92), '柤': (117.90, 34.30), '沙隨': (115.30, 34.45),
    '蜀': (117.10, 36.10), '箕': (112.80, 37.20), '乾谿': (116.20, 33.40), '乾侯': (114.70, 36.40),
    '成周': (112.45, 34.68), '楚丘': (114.52, 35.57), '緣陵': (119.20, 36.40), '長葛': (113.77, 34.22),
    '彭城': (117.19, 34.26), '夷儀': (115.90, 36.50), '帝丘': (115.03, 35.70), '溫': (113.08, 34.94),
    '亳': (113.60, 34.75), '郢': (112.18, 30.43), '槜李': (120.75, 30.75), '晉陽': (112.50, 37.80),
    '朝歌': (114.20, 35.60),
}
# towns that are capitals: (English, state)
CAPITAL_TOWNS = {'郢': ('Ying, the capital of Chu', '楚'), '京師': ('the royal capital', '王'),
                 '成周': ('Chengzhou, the royal capital', '王')}
# English for places whose pinyin is a state's
PLACE_EN = {'戚': 'Qī (in Wey)', '越': 'Yue (a town)', '唐': 'Tang (a town)', '黃': 'Huang (a town)',
            '向': 'Xiang (a town)', '宿': 'Su', '溫': 'Wen'}

# readings set by hand where pypinyin's first reading is not the one of the names of the period
READING = {'單': 'shan', '召': 'shao', '費': 'bi', '樂': 'yue', '父': 'fu', '行': 'xing', '會': 'hui',
           '虢': 'guo', '鄫': 'zeng', '郕': 'cheng', '繻': 'xu', '翬': 'hui', '咺': 'xuan', '般': 'ban',
           '溺': 'ni', '肸': 'xi', '頵': 'jun', '射': 'ye', '洩': 'xie', '萬': 'wan', '員': 'yun',
           '亳': 'bo', '朝': 'zhao', '重': 'chong', '曾': 'zeng', '長': 'chang', '殽': 'xiao', '鞌': 'an',
           '區': 'ou', '尉': 'yu', '石': 'shi', '大': 'da', '叔': 'shu', '仲': 'zhong', '齊': 'qi', '說': 'yue',
           '蔡': 'cai', '羊': 'yang', '舍': 'she', '茅': 'mao', '牟': 'mou', '郳': 'ni', '鄅': 'yu', '裏': 'li',
           '鄭': 'zheng', '臧': 'zang', '藏': 'zang', '解': 'xie', '盾': 'dun', '穿': 'chuan', '偃': 'yan',
           '黶': 'yan', '縠': 'hu', '蒢': 'chu', '蘧': 'qu', '佹': 'gui', '獳': 'nou', '侖': 'lun', '寤': 'wu',
           '皋': 'gao', '杵': 'chu', '臼': 'jiu', '弗': 'fu', '畀': 'bi', '翟': 'di', '莘': 'shen', '鄆': 'yun',
           '鄑': 'zi', '郚': 'wu', '郱': 'ping', '酅': 'xi', '鄣': 'zhang', '鄟': 'zhuan', '鄿': 'qi', '鄋': 'sou',
           '瞞': 'man', '貉': 'mo', '纆': 'mo', '濟': 'ji', '洮': 'tao', '沂': 'yi', '汶': 'wen', '漷': 'kuo',
           '還': 'huan', '柏': 'bo', '彄': 'kou'}
SIMPLIFIED = dict(zip('晋郑会齐师卫孙来杀华侨归国帅婴许执无单鱼败锜复虚见吴泽叶宫栾离卢迁侧灭随鲂刚绩钟战寝琐筑妇黡厘',
                      '晉鄭會齊師衛孫來殺華僑歸國帥嬰許執無單魚敗錡復虛見吳澤葉宮欒離盧遷側滅隨魴剛績鍾戰寢瑣築婦黶釐'))
# the clans of the period: a name of two characters that begins with one is "Surname Given"
SURNAMES = set('里裏荀孔仇趙華樂向魚慶崔欒郤卻士韓魏范胥先狐屈鬬寧甯孫石游罕駟良高國鮑晏夏蕩皇褚公叔季仲臧孟'
               '陽陳袁鄧薳成蘇祝尹劉單毛召原祭富鍼轅宗囊朝元箕洩')
# the rank by which the chronicle names the ruler of a state: "衛侯" is the ruler of Wey, "衛公孟彄" is not
RANK = {'魯': '公', '宋': '公', '齊': '侯', '晉': '侯', '衛': '侯', '陳': '侯', '蔡': '侯', '鄭': '伯', '曹': '伯',
        '秦': '伯', '薛': '伯', '燕': '伯', '北燕': '伯', '許': '男', '楚': '子', '吳': '子', '莒': '子', '邾': '子'}
POSTHUMOUS = {'隱': 'Yin', '桓': 'Huan', '莊': 'Zhuang', '閔': 'Min', '僖': 'Xi', '釐': 'Xi', '文': 'Wen',
              '宣': 'Xuan', '成': 'Cheng', '襄': 'Xiang', '昭': 'Zhao', '定': 'Ding', '哀': 'Ai', '穆': 'Mu',
              '武': 'Wu', '惠': 'Hui', '靈': 'Ling', '平': 'Ping', '景': 'Jing', '簡': 'Jian', '共': 'Gong',
              '恭': 'Gong', '悼': 'Dao', '懿': 'Yi', '頃': 'Qing', '康': 'Kang', '孝': 'Xiao', '戴': 'Dai',
              '殤': 'Shang', '出': 'Chu', '匡': 'Kuang', '獻': 'Xian', '元': 'Yuan', '聲': 'Sheng', '夷': 'Yi',
              '懷': 'Huai', '厲': 'Li', '幽': 'You', '胡': 'Hu', '德': 'De', '剌': 'La', '貞': 'Zhen',
              '敬': 'Jing', '湣': 'Min', '愍': 'Min', '考': 'Kao', '翼': 'Yi', '躁': 'Zao'}
# the deaths of the Kings of Zhou ("天王崩"), by year
KINGS = {-720: 'Ping', -697: 'Huan', -682: 'Zhuang', -677: 'Xi', -652: 'Hui', -619: 'Xiang', -613: 'Qing',
         -607: 'Kuang', -586: 'Ding', -572: 'Jian', -545: 'Ling', -520: 'Jing'}
# rulers by state and personal name, for the deaths and murders whose burial the chronicle does not record
# (the personal names of the Shiji's "Tables of the Twelve Feudal Lords")
RULERS = {
    ('晉', '佹諸'): 'Duke Xian of Jin', ('晉', '夷吾'): 'Duke Hui of Jin', ('晉', '夷皋'): 'Duke Ling of Jin',
    ('晉', '黑臀'): 'Duke Cheng of Jin', ('晉', '獳'): 'Duke Jing of Jin', ('晉', '州蒲'): 'Duke Li of Jin',
    ('晉', '周'): 'Duke Dao of Jin', ('晉', '彪'): 'Duke Ping of Jin', ('晉', '去疾'): 'Duke Qing of Jin',
    ('晉', '卓'): 'Zhuozi of Jin',
    ('齊', '小白'): 'Duke Huan of Qi', ('齊', '潘'): 'Duke Zhao of Qi', ('齊', '商人'): 'Duke Yi of Qi',
    ('齊', '環'): 'Duke Ling of Qi', ('齊', '光'): 'Duke Zhuang of Qi', ('齊', '杵臼'): 'Duke Jing of Qi',
    ('齊', '壬'): 'Duke Jian of Qi', ('齊', '諸兒'): 'Duke Xiang of Qi',
    ('宋', '與夷'): 'Duke Shang of Song', ('宋', '捷'): 'Duke Min of Song', ('宋', '禦說'): 'Duke Huan of Song',
    ('宋', '茲父'): 'Duke Xiang of Song', ('宋', '王臣'): 'Duke Cheng of Song', ('宋', '杵臼'): 'Duke Zhao of Song',
    ('宋', '成'): 'Duke Ping of Song', ('宋', '佐'): 'Duke Yuan of Song',
    ('陳', '躍'): 'Duke Li of Chen', ('陳', '款'): 'Duke Mu of Chen', ('陳', '朔'): 'Duke Gong of Chen',
    ('陳', '平國'): 'Duke Ling of Chen', ('陳', '溺'): 'Duke Ai of Chen', ('陳', '吳'): 'Duke Hui of Chen',
    ('陳', '柳'): 'Duke Huai of Chen',
    ('衛', '完'): 'Duke Huan of Wey', ('衛', '朔'): 'Duke Hui of Wey', ('衛', '鄭'): 'Duke Cheng of Wey',
    ('衛', '剽'): 'Duke Shang of Wey', ('衛', '衎'): 'Duke Xian of Wey', ('衛', '惡'): 'Duke Xiang of Wey',
    ('衛', '元'): 'Duke Ling of Wey',
    ('鄭', '夷'): 'Duke Ling of Zheng', ('鄭', '捷'): 'Duke Wen of Zheng', ('鄭', '費'): 'Duke Dao of Zheng',
    ('鄭', '侖'): 'Duke Cheng of Zheng', ('鄭', '睔'): 'Duke Cheng of Zheng', ('鄭', '髡頑'): 'Duke Xi of Zheng',
    ('鄭', '嘉'): 'Duke Jian of Zheng', ('鄭', '寧'): 'Duke Ding of Zheng', ('鄭', '蠆'): 'Duke Xian of Zheng',
    ('蔡', '甲午'): 'Duke Zhuang of Cai', ('蔡', '固'): 'Duke Jing of Cai', ('蔡', '般'): 'Duke Ling of Cai',
    ('蔡', '廬'): 'Duke Ping of Cai', ('蔡', '盧'): 'Duke Ping of Cai', ('蔡', '申'): 'Duke Zhao of Cai',
    ('蔡', '東國'): 'Duke Dao of Cai',
    ('曹', '負芻'): 'Duke Cheng of Cao', ('曹', '滕'): 'Duke Wu of Cao', ('曹', '須'): 'Duke Ping of Cao',
    ('曹', '午'): 'Duke Dao of Cao',
    ('秦', '任好'): 'Duke Mu of Qin', ('秦', '罃'): 'Duke Kang of Qin', ('秦', '犖'): 'Duke Kang of Qin',
    ('秦', '稻'): 'Duke Gong of Qin',
    ('楚', '頵'): 'King Cheng of Chu', ('楚', '旅'): 'King Zhuang of Chu', ('楚', '審'): 'King Gong of Chu',
    ('楚', '昭'): 'King Kang of Chu', ('楚', '麇'): 'Jia\'ao of Chu', ('楚', '虔'): 'King Ling of Chu',
    ('楚', '居'): 'King Ping of Chu', ('楚', '軫'): 'King Zhao of Chu',
    ('吳', '乘'): 'Shoumeng of Wu', ('吳', '遏'): 'Zhufan of Wu', ('吳', '餘祭'): 'Yuji of Wu',
    ('吳', '夷末'): 'Yimo of Wu', ('吳', '僚'): 'King Liao of Wu', ('吳', '光'): 'Helü of Wu',
    ('許', '買'): 'Duke Dao of Xu',
}
SEASON = {'春': 'spring', '夏': 'summer', '秋': 'autumn', '冬': 'winter'}
MONTH_WORD = ['', 'first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth',
              'eleventh', 'twelfth', 'intercalary']
ORD = ['', '1st', '2nd', '3rd'] + [f'{i}th' for i in range(4, 21)] + ['21st', '22nd', '23rd'] + \
      [f'{i}th' for i in range(24, 31)] + ['31st', '32nd', '33rd']

NUM = {'元': 1, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}
STEMS = '甲乙丙丁戊己庚辛壬癸'
BRANCHES = '子丑寅卯辰巳午未申酉戌亥'
D1 = '元一二三四五六七八九十'
NUMC = D1 + '有'
TIME = re.compile(r'^(?:([' + D1 + '][' + NUMC + r']*)(?:年|(?=[春夏秋冬]))|(春|夏|秋|冬)|(王)(?=[正二三四五六七八九十閏])|'
                  r'(閏月|正月|是月|[' + D1 + '][' + NUMC + r']*(?:月|(?=[' + STEMS + '][' + BRANCHES + '])))|'
                  r'([' + STEMS + '][' + BRANCHES + r'])|(朔|晦|夜中|夜))[，,]?')
VERBISH = set('執伐侵圍入滅取救使來如至自歸會盟戰敗遷城殺弑奔葬卒薨崩次遇納送逆獲以帥圍遂')


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def cnum(s):
    s = s.replace('有', '')
    if s == '元':
        return 1
    if '十' in s:
        a, b = s.split('十')
        return (NUM[a] if a else 1) * 10 + (NUM[b] if b else 0)
    return NUM[s]


def pages():
    out = []
    for duke, en, start, n in DUKES:
        title = '春秋經/' + duke + '公'
        url = 'https://zh.wikisource.org/wiki/' + urllib.parse.quote(title) + '?action=raw'
        body = fetch(url, cache_key='chunqiu|' + title, ext='.txt', min_gap=12.0)
        out.append((duke, en, start, n, body.decode('utf-8')))
    return out


def entries(texts):
    """[(duke, English duke, Lu year, BC year (negative), season, month, text)] from the twelve sections."""
    out = []
    for duke, en, start, n, raw in texts:
        raw = re.sub(r'\{\{header2.*?\}\}', '', raw, flags=re.S)
        raw = re.sub(r'==[^=\n]*==', '\n', raw)
        raw = re.sub(r'\{\{[^{}]*\}\}', '', raw)
        raw = raw.replace('__TOC__', '')
        for a, b in (('秂', '年'), ('萅', '春'), ('亖', '四'), ('弒', '弑'), ('於', '于'), ('\u3000', ''),
                     ('\t', ''), ('----', ''), ('複', '復'), ('髙', '高')):
            raw = raw.replace(a, b)
        raw = ''.join(SIMPLIFIED.get(ch, ch) for ch in raw)
        year = season = month = None
        for sent in re.split(r'[。\n]+', raw):
            s = sent.strip()
            while s:
                m = TIME.match(s)
                if not m or m.end() == 0:
                    break
                if m.group(1):
                    y = cnum(m.group(1))
                    if y != (year or 0) + 1:
                        raise SystemExit(f'years out of order in Duke {en}: {year} then {y} ({s[:20]})')
                    year, season, month = y, None, None
                elif m.group(2):
                    season, month = m.group(2), None
                elif m.group(4):
                    g = m.group(4)
                    if g == '閏月':
                        month = 13
                    elif g == '正月':
                        month = 1
                    elif g != '是月':
                        month = cnum(g[:-1] if g.endswith('月') else g)
                s = s[m.end():]
            if not s or year is None:
                continue
            out.append((duke, en, year, -(start - year + 1), season, month, s))
        if year != n:
            raise SystemExit(f'Duke {en}: {year} years read, {n} expected')
    return out


# ---------------------------------------------------------------- romanization
_py = None


def pinyin(s):
    global _py
    if _py is None:
        try:
            from pypinyin import lazy_pinyin
        except ImportError:
            raise SystemExit('chunqiu.py needs pypinyin: pip install pypinyin')
        _py = lambda ch: lazy_pinyin(ch, v_to_u=True)
    return [READING.get(ch) or _py(ch)[0] for ch in s]


CLANS = {'公子': 'Prince', '王子': 'Prince', '世子': 'the heir', '公孫': 'Gongsun', '叔孫': 'Shusun',
         '季孫': 'Jisun', '仲孫': 'Zhongsun', '臧孫': 'Zangsun', '叔仲': 'Shuzhong', '子叔': 'Zishu',
         '北宮': 'Beigong', '南宮': 'Nangong', '東門': 'Dongmen', '羊舌': 'Yangshe', '中行': 'Zhonghang',
         '司馬': 'Sima', '司城': 'Sicheng', '公孟': 'Gongmeng', '世叔': 'Shishu'}


def name(s):
    """A personal name in pinyin: "Prince Yishi", "Jisun Yiru", "Zhao Dun", "Zhouxu"."""
    if not s:
        return ''
    m = re.match(r'^(公|侯|伯|子|男)?之(弟|兄|子)(.+)$', s)
    if m:
        rel = {'弟': 'brother', '兄': 'elder brother', '子': 'son'}[m.group(2)]
        return f'{name(m.group(3))}, {rel} of the ruler'
    if len(s) >= 3 and s[:2] in CLANS:
        return CLANS[s[:2]] + ' ' + ''.join(pinyin(s[2:])).capitalize()
    syl = pinyin(s)
    if len(s) >= 2 and s[0] in SURNAMES:
        return syl[0].capitalize() + ' ' + ''.join(syl[1:]).capitalize()
    return ''.join(syl).capitalize()


def names(s):
    parts = [name(x) for x in re.split(r'[、及暨]', s) if x]
    return parts[0] if len(parts) == 1 else ', '.join(parts[:-1]) + ' and ' + parts[-1]


def place_name(s):
    if s in PLACE_EN:
        return PLACE_EN[s]
    if '及' in s:
        return ' and '.join(place_name(x) for x in s.split('及') if x)
    m = re.match(r'^(.+?)(東|西|南|北)?田$', s)
    if m:
        side = {'東': 'east', '西': 'west', '南': 'south', '北': 'north'}.get(m.group(2) or '')
        return f'the fields {side} of the {place_name(m.group(1))}' if side else f'the fields of {place_name(m.group(1))}'
    return ' and '.join(''.join(pinyin(x)).capitalize() for x in s.split('及') if x)


# ---------------------------------------------------------------- parties
def state_of(s):
    """(state key, rest) for a party such as 齊侯, 宋人, 晉趙鞅, 楚子昭; (None, s) when no state leads it."""
    m = re.match(r'(' + STATE_ALT + ')', s)
    if m:
        k = m.group(1)
        return {'荊': '楚', '郳': '小邾', '京師': '王'}.get(k, k), s[m.end():]
    return None, s


def parties(s, prev=None):
    """The states of a list of parties, or None when a part is not a party: the Duke, "我" and the great officers
    of Lu are Lu; "諸侯" (the lords) and an omitted subject after "遂" are the states of the entry before."""
    out = []
    s = s.replace('以', '、')
    for p in re.split(r'[、，及]', s):
        p = p.strip()
        if p.startswith('遂'):
            p = p[1:]
            if not p and prev:
                out += [x for x in prev if x not in out]
                continue
        p = re.sub(r'(帥師|之師|師)$', '', p) if p not in ('師',) else p
        if not p:
            continue
        if p in ('諸侯', '諸侯之大夫', '諸侯之師'):
            if prev:
                out += [x for x in prev if x not in out]
            continue
        if p in ('公', '我', '師', '我師') or p.startswith('公'):
            st = '魯'
        elif p.startswith(ZHOU_PEOPLE):
            st = '王'
        else:
            st, rest = state_of(p)
            if st is None:
                if len(p) > 4 or set(p) & VERBISH:
                    return None
                st = '魯'          # a great officer of Lu: the chronicle does not name his state
        if st not in out:
            out.append(st)
    return out or None


def en_state(k):
    return STATES[k][0]


def en_list(keys):
    nms = list(dict.fromkeys(en_state(k) for k in keys))
    if len(nms) == 1:
        return nms[0]
    if len(nms) > 5:
        return ', '.join(nms[:4]) + f' and {len(nms) - 4} other states'
    return ', '.join(nms[:-1]) + ' and ' + nms[-1]


def verb(keys, sing, plur):
    return plur if len(set(en_state(k) for k in keys)) > 1 or keys[0] in PEOPLES else sing


def capital(k, y):
    caps = STATES.get(k, (None, None))[1]
    if not caps:
        return None
    best = caps[0]
    for c in caps:
        if y >= c[0]:
            best = c
    return best


def placeable(*keys):
    for k in keys:
        if k and STATES.get(k, (None, None))[1]:
            return k
    return '魯'


def target(obj):
    """(English, state key for the place) of the object of a verb: a state, a town of a state, Lu ("我")."""
    obj = re.sub(r'^于', '', obj)
    obj = re.sub(r'(之師|師)$', '', obj)
    if obj.startswith('我'):
        return 'Lu', '魯'
    if obj in CAPITAL_TOWNS:
        return CAPITAL_TOWNS[obj]
    st, rest = state_of(obj)
    if st is None:
        return place_name(obj), None
    rest = re.sub(r'^(人|侯|公|伯|子|男)', '', rest)
    if rest and set(rest) & set('納以歸殺執取伐侵圍入滅于'):
        rest = ''
    if rest and st in PEOPLES:
        return f'{place_name(rest)} of {en_state(st)}', st
    if rest and (st not in CAPITAL_PLACES or len(rest) < 2):
        return place_name(obj), None
    if rest:
        return f'{place_name(rest)} in {en_state(st)}', st
    return en_state(st), st


# ---------------------------------------------------------------- the formulas
FIELD = r'[^，、]+?'


def burial_names(ents):
    """{state key: [(BC year of the burial, posthumous name)]} from "葬宋穆公", "葬我君僖公", "葬桓王"."""
    out = collections.defaultdict(list)
    for duke, en, ly, y, season, month, t in ents:
        for part in t.split('，'):
            m = re.match(r'^葬(我君)?(' + STATE_ALT + r')?(.)(公|侯|伯|子|男|王)$', part)
            if not m:
                continue
            st = '魯' if m.group(1) else (state_of(m.group(2))[0] if m.group(2) else ('王' if m.group(4) == '王'
                                                                                     else None))
            if st is None or m.group(3) not in POSTHUMOUS:
                continue
            title = 'King' if m.group(4) == '王' else 'Duke'
            out[st].append((y, f'{title} {POSTHUMOUS[m.group(3)]} of {"Zhou" if st == "王" else en_state(st)}'))
    return out


def ruler_name(st, personal, y, burials):
    """The ruler of state st who died in year y with that personal name: RULERS, else the next burial of that
    state within two years."""
    if (st, personal) in RULERS:
        return RULERS[(st, personal)]
    for by, nm in burials.get(st, ()):
        if y <= by <= y + 2:
            return nm
    return None


SPECIAL = [
    ('鄭伯克段于鄢', 'war', 'The Earl of Zheng defeats his brother Duan at Yan', '鄭', '鄢', 3),
    ('戎伐凡伯于楚丘', 'violence', 'The Rong seize the Earl of Fan, an envoy of Zhou, at Chuqiu', '衛', '楚丘', 1),
    ('執宋公以伐宋', 'politics', 'Chu seizes the Duke of Song at the meeting of Yu and attacks Song', '宋', None, 3),
    ('紀侯大去其國', 'state', 'The Marquis of Ji leaves his state for good: Ji falls to Qi', '紀', None, 2),
    ('齊人殲于遂', 'violence', 'The garrison of Qi is wiped out at Sui', '遂', None, 1),
    ('成周宣榭火', 'disaster', 'Fire at the Xuan hall of Chengzhou, the capital of Zhou', '王', '成周', 2),
    ('楚屈完來盟于師，盟于召陵', 'treaty', 'Covenant of Shaoling between Chu and the allied lords led by Qi', '楚',
     '召陵', 3),
    ('初稅畝', 'economy', 'Lu taxes land by its area for the first time', '魯', None, 3),
    ('作丘甲', 'economy', 'Lu levies armour by the qiu (a unit of land)', '魯', None, 2),
    ('用田賦', 'economy', 'Lu levies its military tax by the field', '魯', None, 2),
    ('作三軍', 'politics', 'Lu forms three armies', '魯', None, 2),
    ('舍中軍', 'politics', 'Lu gives up its middle army', '魯', None, 1),
    ('西狩獲麟', 'culture', 'A qilin is caught in a hunt in the west: the Spring and Autumn Annals end', '魯', None, 3),
    ('星隕如雨', 'other', 'Stars fall like rain over Lu (a meteor shower)', '魯', None, 3),
    ('隕石于宋五', 'other', 'Five meteorites fall in Song', '宋', None, 3),
    ('六鷁退飛', 'other', 'Six fish hawks fly backwards over the capital of Song', '宋', None, 1),
    ('有星孛入于北斗', 'other', 'A comet enters the Big Dipper', '魯', None, 3),
    ('有星孛于大辰', 'other', 'A comet appears by the Great Fire star (Antares)', '魯', None, 2),
    ('有星孛于東方', 'other', 'A comet appears in the east', '魯', None, 2),
    ('有星孛', 'other', 'A comet appears', '魯', None, 2),
    ('沙鹿崩', 'disaster', 'Landslide at Mount Shalu in Jin', '晉', None, 2),
    ('梁山崩', 'disaster', 'Mount Liang collapses (landslide) in Jin', '晉', None, 2),
    ('大無麥、禾', 'disaster', 'Lu loses its wheat and millet: the harvest fails', '魯', None, 2),
    ('無麥、苗', 'disaster', 'Lu loses its wheat and young grain', '魯', None, 2),
    ('大無麥苗', 'disaster', 'Lu loses its wheat and young grain', '魯', None, 2),
    ('無麥苗', 'disaster', 'Lu loses its wheat and young grain', '魯', None, 2),
    ('大有年', 'economy', 'A great harvest in Lu', '魯', None, 1),
    ('有年', 'economy', 'A good harvest in Lu', '魯', None, 1),
    ('新作南門', 'founding', 'Lu builds a new south gate for its capital', '魯', None, 1),
    ('新作雉門及兩觀', 'founding', 'Lu rebuilds the Pheasant Gate and its two towers', '魯', None, 1),
    ('梁亡', 'state', 'The state of Liang comes to its end', '梁', None, 2),
    ('天王出居于鄭', 'politics', 'The King of Zhou leaves his capital to live in Zheng', '鄭', None, 2),
    ('城成周', 'founding', 'The lords build the walls of Chengzhou, the capital of Zhou', '王', '成周', 2),
]
NATURE = [
    (r'^大水$', 'disaster', 'Great floods in Lu', 2),
    (r'^大旱$', 'disaster', 'Great drought in Lu', 2),
    (r'^旱$', 'disaster', 'Drought in Lu', 1),
    (r'^(?:自.+)?不雨(?:，?至于.+)?$', 'disaster', 'Drought in Lu: no rain for months', 1),
    (r'^大饑$', 'disaster', 'Great famine in Lu', 2),
    (r'^饑$', 'disaster', 'Famine in Lu', 2),
    (r'^螽$', 'disaster', 'Locusts in Lu', 1),
    (r'^蝝生$', 'disaster', 'Young locusts hatch in Lu', 1),
    (r'^螟$', 'disaster', 'Crop-eating caterpillars (ming) in Lu', 1),
    (r'^有蜚$', 'disaster', 'Plague of fei insects in Lu', 1),
    (r'^有蜮$', 'disaster', 'Plague of yu insects in Lu', 1),
    (r'^多麋$', 'other', 'Many elk in Lu', 1),
    (r'^地震$', 'disaster', 'Earthquake in Lu', 3),
    (r'^大雨雹$', 'disaster', 'Great hailstorm in Lu', 1),
    (r'^雨雹$', 'disaster', 'Hailstorm in Lu', 1),
    (r'^大雨雪$', 'disaster', 'Great snowfall in Lu', 1),
    (r'^大雨，?震電$', 'disaster', 'Great rain, thunder and lightning in Lu', 1),
    (r'^雨木冰$', 'disaster', 'Ice coats the trees in Lu (an ice storm)', 1),
    (r'^無冰$', 'other', 'No ice in Lu: a warm winter', 1),
    (r'^隕霜不殺草', 'other', 'Frost falls in Lu but does not kill the grass', 1),
    (r'^隕霜殺菽$', 'disaster', 'Frost kills the beans in Lu', 1),
    (r'^李梅實$', 'other', 'Plums and apricots bear fruit in winter in Lu', 1),
]
SKIP = ('至自', '不盟', '乞盟', '弗及盟', '逃歸', '來盟', '來奔', '來聘', '來朝', '來會', '如', '葬', '逆', '歸于',
        '來歸', '致', '雩', '郊', '禘', '烝', '嘗', '朝于', '救')


def classify(e, burials, prev, prev_war=None):
    """[(type, label, state key for the place, place key or None, importance, states)] for one entry; prev is the
    list of states of the entry before (for "遂" and "諸侯")."""
    duke, en, ly, y, season, month, t = e
    t = t.strip('，')
    for key, typ, label, st, pk, s in SPECIAL:
        if t.startswith(key):
            return [(typ, label, st, pk, s, [st])]
    for pat, typ, label, s in NATURE:
        if re.match(pat, t):
            return [(typ, label, '魯', None, s, ['魯'])]
    if t == '公即位':
        return [('ruler', f'Duke {en} of Lu begins his reign', '魯', None, 2, ['魯'])]
    # fires: 宋災 / 宋、衛、陳、鄭災 / 齊大災 / 新宮災 / 桓宮、僖宮災
    m = re.match(r'^((?:' + STATE_ALT + r')(?:、(?:' + STATE_ALT + r'))*)大?災$', t)
    if m:
        sts = [state_of(x)[0] for x in m.group(1).split('、')]
        return [('disaster', f'{"Great fire" if "大災" in t else "Fire"} in {en_list(sts)}', sts[0], None, 2, sts)]
    if re.match(r'^.{1,6}災$', t):
        what = {'御廩': 'the ducal granary', '西宮': 'the West Palace', '新宮': 'the new temple (of Duke Xuan)',
                '桓宮、僖宮': 'the temples of Duke Huan and Duke Xi', '亳社': 'the Bo altar (the altar of the soil of Shang)',
                }.get(t[:-1], 'a palace or temple')
        return [('disaster', f'Fire in {what} at Qufu, the capital of Lu', '魯', None, 1, ['魯'])]
    # deaths
    if t == '天王崩':
        k = KINGS.get(y)
        return [('death', f'Death of King {k} of Zhou' if k else 'Death of the King of Zhou', '王', None, 3, ['王'])]
    m = re.match(r'^公薨(?:于(.+))?$', t)
    if m:
        where = m.group(1) or ''
        return [('death', f'Death of Duke {en} of Lu', '齊' if where == '齊' else '魯',
                 where if where in PLACES else None, 3, ['魯'])]
    m = re.match(r'^(' + STATE_ALT + r')(公|侯|伯|子|男)([^卒，]{0,3})卒(?:于(.+))?$', t)
    if m:
        st, title, personal = state_of(m.group(1))[0], m.group(2), m.group(3)
        if st in PEOPLES or personal.endswith(('姬', '姜')):
            return []
        if st == '王':
            return [('death', f'Death of Prince {name(personal)} of Zhou' if title == '子' else
                     f'Death of the {TITLE[title]} of Zhou', '王', None, 1, ['王'])]
        nm = ruler_name(st, personal, y, burials)
        label = f'Death of {nm}' if nm else f'Death of the {TITLE[title]} of {en_state(st)}' + \
            (f' ({name(personal)})' if personal else '')
        return [('death', label, st, None, 2, [st])]
    m = re.match(r'^(公子|公孫|叔孫|季孫|仲孫|臧孫|叔仲|叔|仲|季|臧|孟)([^卒，]{1,3})卒$', t)
    if m and not m.group(2).endswith(('姬', '姜', '氏')) and m.group(2) != '子':
        return [('death', f'Death of {name(m.group(1) + m.group(2))}, a great officer of Lu', '魯', None, 1, ['魯'])]
    # murders of rulers
    m = re.match(r'^(' + STATE_ALT + r')?([^，]*?)弑其君(之子)?([^，于及]*)(及其大夫([^，于]+))?(?:于(.+))?$', t)
    if m:
        st = state_of(m.group(1))[0] if m.group(1) else '魯'
        who, heir, victim, also = m.group(2), m.group(3), m.group(4), m.group(6)
        if who in ('', '人'):
            subj, plural = f'The people of {en_state(st)}', True
        elif who == '盜':
            subj, plural = 'Bandits', True
        elif who.startswith('世子') and len(who) > 2:
            subj, plural = f'{name(who[2:])}, heir of {en_state(st)},', False
        else:
            subj, plural = name(who), False
        if heir:
            obj = f'the heir of {en_state(st)}' + (f', {name(victim)}' if victim else '')
        else:
            nm = ruler_name(st, victim, y, burials)
            obj = nm or (f'the ruler of {en_state(st)}' + (f', {name(victim)}' if victim else ''))
        if also:
            obj += f' and the great officer {names(also)}'
        pk = m.group(7) if (m.group(7) or '') in PLACES else None
        return [('violence', f'{subj} murder{"" if plural else "s"} {obj}', st, pk, 2, [st])]
    m = re.match(r'^盜殺(' + STATE_ALT + r')(公|侯|伯|子|男)之(兄|弟)([^，]+)$', t)
    if m:
        st = state_of(m.group(1))[0]
        rel = 'elder brother' if m.group(3) == '兄' else 'brother'
        return [('violence', f'Bandits kill {name(m.group(4))}, {rel} of the {TITLE[m.group(2)]} of {en_state(st)}',
                 st, None, 1, [st])]
    m = re.match(r'^(.+?)殺(' + STATE_ALT + r')(公|侯|伯|子|男)([^，之]{0,3})$', t)
    if m and m.group(1) in ('盜', '楚人', '楚子', '齊人', '晉人'):
        st = state_of(m.group(2))[0]
        nm = ruler_name(st, m.group(4), y, burials)
        who = 'Bandits' if m.group(1) == '盜' else en_state(state_of(m.group(1))[0])
        return [('violence', f'{who} kill{"" if who == "Bandits" else "s"} '
                             f'{nm or "the " + TITLE[m.group(3)] + " of " + en_state(st)}', st, None, 2, [st])]
    m = re.match(r'^(' + STATE_ALT + r')(?:人|公|侯|伯|子)?殺其(大夫|世子)([^，]+)$', t)
    if m:
        st = state_of(m.group(1))[0]
        what = 'its heir' if m.group(2) == '世子' else 'its great officer' if '、' not in m.group(3) and '及' not in \
            m.group(3) else 'its great officers'
        return [('violence', f'{en_state(st)} puts to death {what} {names(m.group(3))}', st, None,
                 2 if m.group(2) == '世子' else 1, [st])]
    # revolts: 衛孫林父入于戚以叛
    m = re.match(r'^(' + STATE_ALT + r')(.+?)(?:自(?:' + STATE_ALT + r'))?入于(' + FIELD + r')以叛$', t)
    if m:
        st = state_of(m.group(1))[0]
        who = m.group(2)
        many = bool(re.search(r'[、及]', who))
        return [('revolt', f'{names(who)} of {en_state(st)} rebel{"" if many else "s"}, holding {target(m.group(3))[0]}',
                 st, m.group(3) if m.group(3) in PLACES else None, 2, [st])]
    if any(k in t for k in SKIP):
        return []
    # battles
    m = re.match(r'^(.+?)及(.+?)戰(?:于(' + FIELD + r'))?，(.+?)(?:師)?敗績$', t)
    if m:
        a, b, loser = parties(m.group(1), prev), parties(m.group(2), prev), parties(m.group(4), prev)
        if a and b and loser:
            pl = m.group(3)
            win = [x for x in a + b if x not in loser] or a
            if pl:
                label = f'Battle of {place_name(pl)}: {en_list(win)} {verb(win, "defeats", "defeat")} {en_list(loser)}'
            else:
                label = f'{en_list(win)} {verb(win, "defeats", "defeat")} {en_list(loser)} in battle'
            return [('battle', label, placeable(loser[0], win[0]), pl if pl in PLACES else None, 3, a + b)]
    m = re.match(r'^(.+?)及(.+?)戰于(' + FIELD + r')$', t)
    if m:
        a, b, pl = parties(m.group(1), prev), parties(m.group(2), prev), m.group(3)
        if a and b:
            return [('battle', f'Battle of {place_name(pl)} between {en_list(a)} and {en_list(b)}',
                     placeable(b[0], a[0]), pl if pl in PLACES else None, 3, a + b)]
    m = re.match(r'^(.+?)敗(.+?)(?:師)?于(' + FIELD + r')$', t)
    if m and '敗績' not in t:
        a, b, pl = parties(m.group(1), prev), parties(m.group(2), prev), m.group(3)
        if a and b:
            return [('battle', f'Battle of {place_name(pl)}: {en_list(a)} {verb(a, "defeats", "defeat")} {en_list(b)}',
                     placeable(b[0], a[0]), pl if pl in PLACES else None, 3, a + b)]
    # covenants and meetings
    m = re.match(r'^(.*?)(同)?盟(?:于(' + FIELD + r'))?$', t)
    if m and m.group(1):
        subj = m.group(1).split('，')[-1] if '，' in m.group(1) and '遂' in m.group(1) else m.group(1)
        subj = re.sub(r'^遂', '', subj)
        subj = re.sub(r'^(及|會)', '公及', subj)
        if subj.strip('，') in ('諸侯', ''):
            sts = prev or []
            lords = True
        else:
            sts = parties(subj.replace('會', '、'), prev)
            lords = False
        if not sts or (len(sts) == 1 and not lords):
            return []
        pl = m.group(3)
        at = ''
        st = sts[0]
        if pl:
            ps = state_of(pl)[0] if pl in STATES else None
            if ps and pl in CAPITAL_PLACES:
                at, st = f' at {en_state(ps)}', ps
            else:
                at = f' at {place_name(pl)}'
        who = f'of the lords ({en_list(sts)})' if lords and sts else f'of {en_list(sts)}'
        joint = 'Joint covenant' if m.group(2) else 'Covenant'
        return [('treaty', f'{joint} {who}{at}', placeable(st, *sts), pl if pl in PLACES else None,
                 2 if len(sts) >= 4 else 1, sts)]
    m = re.match(r'^(.+?)會(.+?)于(' + FIELD + r')$', t)
    if m and '伐' not in t and '侵' not in t:
        sts = parties(m.group(1) + '、' + m.group(2), prev)
        if sts and len(sts) >= 3:
            pl = m.group(3)
            ps = state_of(pl)[0] if pl in CAPITAL_PLACES else None
            return [('politics', f'Meeting of {en_list(sts)} at {en_state(ps) if ps else place_name(pl)}',
                     placeable(ps, *sts), pl if pl in PLACES else None, 2 if len(sts) >= 5 else 1, sts)]
        return []
    m = re.match(r'^(.+?)取(' + STATE_ALT + r')師于(' + FIELD + r')$', t)
    if m:
        a = parties(m.group(1), prev)
        b = state_of(m.group(2))[0]
        if a:
            return [('battle', f'{en_list(a)} {verb(a, "captures", "capture")} the army of {en_state(b)} at '
                               f'{place_name(m.group(3))}', placeable(b, *a), None, 2, a + [b])]
    # wars: attack, invade, besiege, enter, take, destroy
    VERBS = {'伐': ('attacks', 'attack'), '侵': ('invades', 'invade'), '圍': ('besieges', 'besiege'),
             '入': ('enters', 'enter'), '滅': ('destroys', 'destroy'), '取': ('takes', 'take'),
             '襲': ('falls upon', 'fall upon')}
    clauses = t.split('，')
    m = re.match(r'^(.*)(伐|侵|圍|入|滅|襲|取)(' + FIELD + r')$', clauses[0])
    if m:
        v, obj = m.group(2), m.group(3)
        if (v == '入' and obj.startswith('于')) or obj.endswith('之') or '殺' in obj or '歸' in obj:
            return []
        subj = m.group(1)
        obj = re.sub(r'^于', '', obj)
        if '于' in obj:
            obj = obj.split('于')[0]
        if v == '取' and (set(obj) & set('鼎寶俘器') or (len(obj) > 3 and '田' not in obj)):
            return []
        tname, tst = target(obj)
        if subj == '':
            sts = prev_war[0] if prev_war and tst and prev_war[1] == tst else ['魯']
        elif subj == '遂':
            sts = prev
        else:
            sts = parties(subj.replace('會', '、'), prev)
        if not sts or (tst and sts == [tst]):
            return []
        if sts == ['魯'] and tst == '魯':
            who = re.sub(r'(帥師|之師|師)$', '', subj)
            if not who:
                return []
            sts_label = name(who)
        else:
            sts_label = None
        if v == '滅':
            whole = tst and not re.sub(r'^(人|侯|公|伯|子|男)', '', state_of(obj)[1])
            label = f'{en_list(sts)} {verb(sts, "conquers", "conquer")} {"the state of " if whole else ""}{tname}'
            typ, s = 'state', 3 if whole else 2
        elif sts_label:
            label = f'{sts_label} {VERBS[v][0]} {tname}'
            typ, s = 'war', 1
        else:
            label = f'{en_list(sts)} {verb(sts, *VERBS[v])} {tname}'
            typ, s = 'war', (2 if v in ('圍', '入', '滅') or len(sts) >= 3 else 1)
        for c in clauses[1:]:
            mm = re.match(r'^遂?(伐|侵|圍|入|取|滅)(' + FIELD + r')$', c)
            if mm and not mm.group(2).endswith('之'):
                o = mm.group(2)
                tn = 'its outer walls' if o in ('其郛',) else target(o)[0]
                label += f', and {verb(sts, *VERBS[mm.group(1)])} {tn}'
            elif (re.match(r'^(.+?)(伐|侵|圍|入|取|滅)(' + FIELD + r')$', c)
                  and re.match(r'^(.+?)(伐|侵|圍|入|取|滅)', c).group(1) == subj and not c.endswith('之')):
                mm = re.match(r'^(.+?)(伐|侵|圍|入|取|滅)(' + FIELD + r')$', c)
                label += f', and {verb(sts, *VERBS[mm.group(2)])} {target(mm.group(3))[0]}'
            elif re.match(r'^(' + STATE_ALT + r')潰$', c):
                label += f'; {en_state(state_of(c)[0])} is routed'
            elif re.match(r'^(' + STATE_ALT + r')降于', c):
                label += f'; {en_state(state_of(c)[0])} surrenders'
        return [(typ, label, placeable(tst, *sts), obj if obj in PLACES else None, s, sts, tst)]
    # flights, seizures and moves
    m = re.match(r'^(' + STATE_ALT + r')([^，]*?)出奔(' + STATE_ALT + r')$', t)
    if m:
        st, who, to = state_of(m.group(1))[0], m.group(2), state_of(m.group(3))[0]
        who = re.sub(r'自[^、及暨]{1,3}$', '', who)
        mm = re.match(r'^(公|侯|伯|子|男)([^子孫之].{0,2})?$', who)
        if mm and RANK.get(st, mm.group(1)) != mm.group(1):
            mm = None
        def kin(w, sep):
            rel = {'弟': 'brother', '兄': 'elder brother', '子': 'son'}[w[2]]
            o, c = sep
            return f'{name(w[3:])}{o}{rel} of the {TITLE[w[0]]} of {en_state(st)}{c}'
        if re.search(r'[、及暨]', who):
            parts = [x for x in re.split(r'[、及暨]', who) if x]
            if re.match(r'^(公|侯|伯|子|男)之(弟|兄|子)', parts[0]):
                rest = [name(x) for x in parts[1:]]
                label = (kin(parts[0], (' (', ')')) + (', ' if len(rest) > 1 else ' and ') + ', '.join(rest[:-1])
                         + (' and ' if len(rest) > 1 else '') + rest[-1])
            else:
                label = f'{names(who)} of {en_state(st)}'
            s = 1
        elif mm:
            label = f'the {TITLE[mm.group(1)]} of {en_state(st)}' + (f' ({name(mm.group(2))})' if mm.group(2) else '')
            s = 2
        elif who.startswith('世子'):
            label = (f'{name(who[2:])}, heir of {en_state(st)},' if who[2:] else f'the heir of {en_state(st)}')
            s = 2
        elif re.match(r'^(公|侯|伯|子|男)之(弟|兄|子)', who):
            label = kin(who, (', ', ','))
            s = 1
        elif who.endswith('氏') and len(who) == 2:
            label = f'the {name(who[0])} family of {en_state(st)}'
            s = 1
        elif who:
            label = f'{name(who)} of {en_state(st)}'
            s = 1
        else:
            return []
        return [('politics', f'Flight of {label} to {en_state(to)}', st, None, s, [st])]
    m = re.match(r'^(.+?)執(' + STATE_ALT + r')(公|侯|伯|子|男)([^，以歸于]{0,3})', t)
    if m:
        sts = parties(m.group(1), prev)
        st = state_of(m.group(2))[0]
        if sts:
            return [('politics', f'{en_list(sts)} {verb(sts, "seizes", "seize")} the {TITLE[m.group(3)]} of '
                                 f'{en_state(st)}', placeable(st, *sts), None, 2, sts)]
    m = re.match(r'^(' + STATE_ALT + r')遷于(' + FIELD + r')$', t)
    if m:
        st = state_of(m.group(1))[0]
        return [('state', f'{en_state(st)} moves its capital to {place_name(m.group(2))}', st,
                 m.group(2) if m.group(2) in PLACES else None, 2, [st])]
    m = re.match(r'^(.+?)(?:人|師)遷(' + STATE_ALT + r')$', t)
    if m:
        sts = parties(m.group(1), prev)
        st = state_of(m.group(2))[0]
        if sts:
            return [('state', f'{en_list(sts)} {verb(sts, "deports", "deport")} the people of {en_state(st)}',
                     placeable(st), None, 2, sts)]
    m = re.match(r'^(' + STATE_ALT + r')人立([^，]+)$', t)
    if m:
        st = state_of(m.group(1))[0]
        return [('ruler', f'The people of {en_state(st)} make {name(m.group(2))} their ruler', st, None, 1, [st])]
    # walls
    m = re.match(r'^(?:(.*?)帥師)?城(' + FIELD + r')$', t)
    if m and re.match(r'^(東|西|南|北|中)?郛$', m.group(2)):
        side = {'東': 'eastern ', '西': 'western ', '南': 'southern ', '北': 'northern '}.get(m.group(2)[0], '')
        return [('founding', f'The {side}outer wall of Qufu, the capital of Lu, is built', '魯', None, 1, ['魯'])]
    if m and m.group(2).endswith('郛') and len(m.group(2)) == 2:
        return [('founding', f'Outer walls built at {place_name(m.group(2)[0])}', '魯', None, 1, ['魯'])]
    if m and '濮' not in m.group(2):
        towns = m.group(2)
        pk = towns.split('及')[0] if towns.split('及')[0] in PLACES else None
        return [('founding', f'Walls built at {place_name(towns)}', '魯', pk, 1, ['魯'])]
    m = re.match(r'^諸侯城(' + FIELD + r')$', t)
    if m:
        pk = m.group(1) if m.group(1) in PLACES else None
        return [('founding', f'The lords build the walls of {place_name(m.group(1))}', '魯', pk, 1, prev or ['魯'])]
    m = re.match(r'^築(' + FIELD + r')$', t)
    if m and len(m.group(1)) <= 3 and not set(m.group(1)) & set('于台臺館囿'):
        return [('founding', f'Walls built at {place_name(m.group(1))}', '魯', None, 1, ['魯'])]
    return []


def told_index(data):
    """{year: [lower-cased labels]} of our events from 730 to 470 BC (not this pass's)."""
    out = collections.defaultdict(list)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        a, b = (int(x) for x in f[:-5].split('_'))
        if b < -730 or a > -470:
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if str(e.get('i', '')).startswith('tp1a'):
                continue
            out[e['y']].append(e['l'].lower())
    return out


def already(known, label, y):
    """An event of that year, the year before or after with the same battle place or the same dead ruler."""
    lab = label.lower()
    keys = []
    m = re.match(r'battle of ([a-z]+)', lab)
    if m:
        keys.append(f'battle of {m.group(1)}')
    m = re.search(r'((?:duke|king|marquis|earl) \w+ of \w+)', lab)
    if m and (lab.startswith('death of') or ' murder' in lab or ' kill' in lab):
        keys.append(m.group(1))
    if lab.startswith('duke') and 'begins his reign' in lab:
        keys.append(lab.split(' begins')[0])
    m = re.match(r'(?:meeting|covenant|joint covenant) .*?\bat ([a-z]{4,})\b', lab)
    if m and m.group(1) not in ('song', 'zheng', 'chen', 'wey'):
        keys.append(m.group(1))
    for k in keys:
        for yy in (y - 1, y, y + 1):
            if any(k in l for l in known.get(yy, ())):
                return True
    return False


def main():
    args = sys.argv[1:]
    data = args[args.index('--data') + 1] if '--data' in args else 'data'
    ents = entries(pages())
    log(f'{len(ents)} entries in {len({(e[0], e[2]) for e in ents})} years')
    burials = burial_names(ents)
    known = told_index(data)
    recs = []
    stats = collections.Counter()
    seen = set()
    prev = prev_war = None
    prev_year = None
    for idx, e in enumerate(ents):
        duke, en, ly, y, season, month, t = e
        if y != prev_year:
            prev, prev_war, prev_year = None, None, y
        res = classify(e, burials, prev, prev_war)
        if not res:
            stats['left out (no formula of ours)'] += 1
            continue
        for typ, label, st, pk, s, sts, *tgt in res:
            if typ in ('war', 'battle', 'treaty', 'politics', 'state') and len(sts) >= 2:
                prev = sts
            prev_war = (sts, tgt[0]) if tgt else None
            if already(known, label, y):
                stats['already told'] += 1
                continue
            if (y, label) in seen:
                stats['the same label twice in a year'] += 1
                continue
            seen.add((y, label))
            when = f'{ORD[ly]} year of Duke {en} of Lu'
            if season:
                when += f', {SEASON[season]}'
            if month:
                when += f', {MONTH_WORD[month]} month' if month != 13 else ', intercalary month'
            rec = {'i': f'tp1a{-y}x{idx}', 'l': label[0].upper() + label[1:], 'y': y, 't': typ, 's': s, 'src': SRC,
                   'srcn': 'Spring and Autumn Annals (Chunqiu)', 'ds': 'public domain',
                   'd': f'Recorded in the Spring and Autumn Annals, {when}: {t}.'}
            if pk:
                rec['lo'], rec['la'] = PLACES[pk]
                rec['loc'] = place_name(pk)
            else:
                cap = capital(st, y)
                rec['lo'], rec['la'] = cap[2], cap[3]
                rec['loc'] = en_state(st) + (f' ({cap[1]})' if cap[1] and cap[1] != en_state(st) else '')
            rec['ap'] = 1
            rec['mc'] = 'CN'
            recs.append(rec)
            stats[typ] += 1
    doc = {'source': SOURCE + ', ' + SRC + ', as tools/chunqiu.py reads it', 'events': recs}
    with open(os.path.join(TOOLS, 'curated', 'added', 'chunqiu.json'), 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    log(f'chunqiu.json: {len(recs)} records; ' + ', '.join(f'{k}: {v}' for k, v in sorted(stats.items())))


if __name__ == '__main__':
    main()
