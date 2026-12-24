"""The table behind the yearly maps of 1886 to 2019 (tools/build_dated.py): which state or territory held each piece
of land, and from which day.

Written for GeoHistory from general history (the dates are the commonly cited ones: independence days, the days
treaties took effect or land changed hands); the articles on Wikipedia named after each unit give them. No border
dataset with a non-commercial licence is used, here or in the outlines.

The land is cut into regions that never change shape:
  - REGIONS names pieces of today's countries that were once held apart: whole provinces of Natural Earth's
    admin-1 layer (public domain), or the part of a country inside a state's outline in Cliopatria (CC BY 4.0) in a
    given year, a box or a line. What no rule takes stays one region named after the country's code.
  - OWNERS gives each region its holders in order: (first day as yyyymmdd, unit), 0 for "already so in 1886".
  - UNITS gives each unit its name on the map and its ruler (None when it ruled itself), again by first day.
Neighbours therefore share one edge: no gap and no overlap can open between two states.

The map of a year shows 1 July. The rule for contested land is the one the site has always had: a change that most
states do not recognise is not drawn (Crimea, the Golan Heights, the West Bank), and wartime occupations are an
overlay (tools/curated/occupations.json).
"""

# ---------------------------------------------------------------------------------------------------------------
# Selections: ('atoms', names...)            whole provinces of the country
#             ('clio', names, year)          the part inside those Cliopatria outlines in that year
#             ('ohm', key)                   the part inside an outline of tools/curated/ohm_borders.json
#             ('box', w, s, e, n)            the part inside a box
#             ('poly', [[lon, lat], ...])    the part inside a hand-placed polygon
#             ('and', sel, sel...) / ('not', sel)
# Each country's rules are applied in order to the land that is left.
# ---------------------------------------------------------------------------------------------------------------
GE, RU, AH = ('clio', 'German Empire', 1905), ('clio', 'Russian Empire', 1905), ('clio', 'Austria-Hungary', 1908)
OT = ('clio', 'Ottoman Empire', 1909)
PL30 = ('clio', 'Second Polish Republic', 1930)
CS38, RO40 = ('ohm', 'Czechoslovakia 1938'), ('ohm', 'Romania 1940')

REGIONS = {
    # --- Europe ---
    'FRA': [('Alsace-Lorraine', ('atoms', 'Moselle', 'Bas-Rhin', 'Haute-Rhin')),
            ('Guadeloupe', ('atoms', 'Guadeloupe')), ('Martinique', ('atoms', 'Martinique')),
            ('Guiana', ('atoms', 'Guyane française')), ('Reunion', ('atoms', 'La Réunion')), ('Mayotte', ('atoms', 'Mayotte'))],
    'DNK': [('North Schleswig', ('and', ('atoms', 'Syddanmark'), GE))],
    'POL': [('PL ceded 1920', ('and', GE, PL30)), ('PL Danzig', ('poly', [[18.35, 54.45], [18.95, 54.6], [19.62, 54.45], [19.3, 54.17], [18.95, 53.98], [18.75, 54.05], [18.45, 54.2], [18.38, 54.35]])),
            ('PL west and Prussia', GE), ('PL Galicia', AH), ('PL Congress', None)],
    'LTU': [('Memel', ('and', ('box', 20.8, 55.0, 22.5, 56.0), GE)), ('Vilnius', PL30)],
    'BLR': [('BY west', PL30)],
    'UKR': [('UA Uzhhorod', ('and', ('atoms', 'Transcarpathia'), ('not', CS38))), ('Transcarpathia', ('atoms', 'Transcarpathia')), ('Bukovina', ('atoms', 'Chernivtsi')),
            ('UA Galicia', ('atoms', "L'viv", "Ivano-Frankivs'k", "Ternopil'")), ('UA Volhynia', ('atoms', 'Volyn', 'Rivne')),
            ('Budjak', ('and', ('atoms', 'Odessa'), ('clio', 'Kingdom of Romania', 1930)))],
    'MDA': [('Bessarabia', ('clio', 'Kingdom of Romania', 1930)), ('Transnistria', None)],
    'RUS': [('Crimea', ('atoms', 'Crimea', 'Sevastopol', '?RUS+99?')), ('Kaliningrad', ('atoms', 'Kaliningrad')),
            ('South Sakhalin', ('and', ('atoms', 'Sakhalin'), ('box', 141, 45, 145.2, 50))),
            ('Kurils', ('and', ('atoms', 'Sakhalin'), ('box', 145.2, 43, 157, 51.2))),
            ('Tuva', ('atoms', 'Tuva')),
            ('Finnish Karelia', ('and', ('atoms', 'Leningrad', 'Karelia', 'City of St. Petersburg'), ('clio', 'Republic of Finland', 1930))),
            ('Petsamo and Salla', ('and', ('atoms', 'Murmansk'), ('clio', 'Republic of Finland', 1930)))],
    # Munich (the Sudetenland) and the First Vienna Award
    'CZE': [('CZ Sudetenland', ('and', ('box', 12, 48.4, 19, 51.2), ('not', CS38)))],
    'SVK': [('SK south', ('and', ('box', 16.7, 47.6, 22.7, 49.7), ('not', CS38)))],
    'AUT': [('Burgenland', ('atoms', 'Burgenland'))],
    'ITA': [('Trieste A', ('atoms', 'Trieste')), ('South Tyrol and Gorizia', ('atoms', 'Bozen', 'Trento', 'Gorizia'))],
    'SVN': [('Trieste B Slovenia', ('atoms', 'Koper', 'Izola', 'Piran')), ('SI Italian', ('clio', 'Kingdom of Italy', 1927))],
    'HRV': [('Trieste B Croatia', ('box', 13.3, 45.33, 13.9, 45.6)), ('HR Italian', ('and', ('box', 13, 44.4, 14.75, 45.6), ('clio', 'Kingdom of Italy', 1927)))],
    'SRB': [('Vojvodina', AH), ('Sandzak', OT), ],
    'KOS': [], 'MKD': [],
    'MNE': [('ME coast', ('atoms', 'Herceg Novi', 'Kotor', 'Tivat', 'Budva')),
            ('ME north', ('atoms', 'Pljevlja', 'Bijelo Polje', 'Berane', 'Rožaje', 'Plav'))],
    'ROU': [('Northern Transylvania', ('and', ('box', 21.3, 45.6, 26.8, 48.3), ('not', RO40))), ('Transylvania', AH)],
    'BGR': [('South Dobruja', ('atoms', 'Dobrich', 'Silistra')),
            ('BG south', ('and', ('atoms', 'Blagoevgrad', 'Smolyan', 'Kardzhali', 'Haskovo', 'Burgas', 'Pazardzhik'), OT))],
    'GRC': [('GR north and islands', ('and', ('not', ('atoms', 'Notio Aigaio')), ('and', ('not', ('atoms', 'Anatoliki Makedonia kai Thraki')), OT))),
            ('Crete', ('atoms', 'Kriti')),
            ('Western Thrace', ('and', ('atoms', 'Anatoliki Makedonia kai Thraki'), ('box', 24.95, 40, 27, 42))),
            ('GR east Macedonia', ('atoms', 'Anatoliki Makedonia kai Thraki')),
            ('Dodecanese', ('and', ('atoms', 'Notio Aigaio'), ('box', 26.2, 35.2, 29.7, 37.55)))],
    'TUR': [('Hatay', ('atoms', 'Hatay')), ('Kars', ('atoms', 'Kars', 'Ardahan', 'Artvin', 'Iğdir'))],
    # --- the Middle East ---
    # (Natural Earth's provinces count East Jerusalem as Israel; it goes with the West Bank, by the line of 1949)
    'ISR': [('Golan', ('and', ('atoms', 'HaZafon'), ('ne-disputed', 'Golan Heights'))),
            ('East Jerusalem', ('ne-disputed', 'East Jerusalem', 'Mount Scopus'))],
    # east of the Suez Canal: Israel held it from 1967 to 1982 (tools/build_occupations.py hatches it)
    'EGY': [('Sinai', ('poly', [(32.31, 31.6), (32.31, 30.8), (32.3, 30.6), (32.36, 30.4), (32.5, 30.15), (32.57, 29.95), (32.6, 29.8), (33.0, 28.8), (33.9, 27.6), (34.5, 27.6), (35.2, 29.4), (35.0, 29.8), (34.6, 31.6)]))],
    'PSX': [('Gaza', ('atoms', 'Gaza Strip')), ('West Bank', ('atoms', 'West Bank'))],
    'YEM': [('South Yemen', ('atoms', '`Adan', 'Lahij', "Al Dali'", 'Abyan', 'Shabwah', 'Hadramawt', 'Al Mahrah'))],
    # --- Asia ---
    'IND': [('IN Kashmir', ('atoms', 'Jammu and Kashmir', 'Ladakh')), ('Goa', ('atoms', 'Goa', 'Dadra and Nagar Haveli and Daman and Diu')),
            ('Pondicherry', ('atoms', 'Puducherry'))],
    'PAK': [('PK Kashmir', ('atoms', 'Azad Kashmir', 'Northern Areas')), ('Tribal areas', ('atoms', 'F.A.T.A.'))],
    'CHN': [('Tibet', ('atoms', 'Xizang'))],
    'KOR': [('KR north of 38', ('box', 124, 38, 131, 39.5))],
    'PRK': [('KP south of 38', ('box', 123, 36, 131, 38))],
    'KHM': [('KH northwest', ('atoms', 'Batdâmbâng', 'Krong Pailin', 'Bântéay Méanchey', 'Siemréab', 'Otdar Mean Chey', 'Preah Vihéar'))],
    'LAO': [('LA west bank', ('atoms', 'Xaignabouri'))],
    'VNM': [('Cochinchina', ('atoms', 'An Giang', 'Bà Rịa - Vũng Tàu', 'Bình Dương', 'Bình Phước', 'Bạc Liêu', 'Bến Tre', 'Can Tho', 'Cà Mau',
                             'Hau Giang', 'Hồ Chí Minh city', 'Kiên Giang', 'Long An', 'Sóc Trăng', 'Tiền Giang', 'Trà Vinh', 'Tây Ninh', 'Vĩnh Long',
                             'Ðong Tháp', 'Đông Nam Bộ')),
            ('VN south', ('box', 102, 8, 112, 17.0))],
    'MYS': [('Sabah', ('atoms', 'Sabah', 'Labuan')), ('Sarawak', ('atoms', 'Sarawak')),
            ('Penang and Malacca', ('atoms', 'Pulau Pinang', 'Melaka')), ('Perak', ('atoms', 'Perak')),
            ('Selangor', ('atoms', 'Selangor', 'Kuala Lumpur', 'Putrajaya')), ('Negeri Sembilan', ('atoms', 'Negeri Sembilan')),
            ('Pahang', ('atoms', 'Pahang')), ('Johor', ('atoms', 'Johor')),
            ('Northern Malay states', ('atoms', 'Kedah', 'Perlis', 'Kelantan', 'Terengganu'))],
    'IDN': [('West New Guinea', ('atoms', 'Papua', 'Papua Barat')), ('Aceh', ('atoms', 'Aceh')), ('Bali', ('atoms', 'Bali'))],
    'PNG': [('Papua', ('atoms', 'Western', 'Gulf', 'Central', 'National Capital District', 'Milne Bay', 'Northern', 'Southern Highlands'))],
    'SLB': [('SB north', ('atoms', 'Choiseul', 'Isabel'))],
    'UZB': [('UZ Bukhara', ('clio', 'Emirate of Bukhara', 1918)), ('UZ Khiva', ('atoms', 'Khorezm'))],
    'TJK': [('TJ Bukhara', ('clio', 'Emirate of Bukhara', 1918))],
    'TKM': [('TM Bukhara', ('clio', 'Emirate of Bukhara', 1918)), ('TM Khiva', ('atoms', 'Tashauz'))],
    # --- Africa ---
    'MAR': [('MA Sahara', ('box', -18, 20, -8, 27.6668)),
            ('Cape Juby', ('poly', [[-13.4, 27.5], [-8.6, 27.5], [-8.6, 28.45], [-9.6, 28.75], [-10.5, 28.95], [-11.3, 28.85], [-13.4, 28.6]])),
            ('Spanish Morocco', ('poly', [[-6.35, 35.0], [-5.6, 34.93], [-5.0, 34.75], [-4.3, 34.75], [-3.6, 34.85], [-3.1, 34.95], [-2.75, 35.0], [-2.1, 35.1], [-2.3, 35.6], [-5.0, 36.1], [-6.6, 35.9]]))],
    'ZAF': [('Nieuwe Republiek', ('and', ('atoms', 'KwaZulu-Natal'), ('clio', 'Nieuwe Republiek', 1886))),
            ('Zululand', ('and', ('atoms', 'KwaZulu-Natal'), ('clio', 'Zululand', 1884))),
            ('Natal', ('atoms', 'KwaZulu-Natal')), ('Orange Free State', ('atoms', 'Free State')),
            ('Transvaal', ('atoms', 'Gauteng', 'Mpumalanga', 'Limpopo')),
            ('ZA northwest Transvaal', ('and', ('atoms', 'North West'), ('poly', [[25.55, -24.4], [28.5, -24.4], [28.5, -28.5], [25.0, -28.5], [24.85, -27.6], [25.3, -26.9], [25.55, -26.2], [25.75, -25.6]]))),
            ('British Bechuanaland', ('atoms', 'North West')),
            ('ZA Gordonia', ('and', ('atoms', 'Northern Cape'), ('poly', [[19.9, -24.5], [25.5, -24.5], [25.5, -27.95], [23.9, -28.25], [22.6, -28.8], [21.2, -28.55], [20.3, -28.75], [19.9, -28.6]]))),
            ('Cape', None)],
    'MRT': [('MR Hodh', ('atoms', 'Hodh ech Chargui', 'Hodh el Gharbi'))],
    'SDN': [('Darfur', ('atoms', 'North Darfur', 'Southern Darfur', 'Eastern Darfur', 'Central Darfur', 'Western Darfur'))],
    'SOM': [('Jubaland', ('atoms', 'Gedo', 'Jubbada Hoose', 'Jubbada Dhexe'))],
    'KEN': [('KE Nyanza', ('atoms', 'Nyanza', 'Western'))],
    'TZA': [('Zanzibar', ('atoms', 'Kaskazini-Pemba', 'Kaskazini-Unguja', 'Kusini-Pemba', 'Zanzibar South and Central', 'Zanzibar West'))],
    'NGA': [('NG British Cameroons', ('clio', 'German Africa', 1912)),
            ('Lagos', ('atoms', 'Lagos', 'Ogun', 'Oyo', 'Osun', 'Ondo', 'Ekiti')),
            ('NG south', ('atoms', 'Edo', 'Delta', 'Bayelsa', 'Rivers', 'Akwa Ibom', 'Cross River', 'Abia', 'Imo', 'Anambra', 'Enugu', 'Ebonyi')),
            ('NG north', None)],
    'GHA': [('British Togoland', ('clio', 'German Africa', 1912))],
    'CMR': [('CM British Cameroons', ('atoms', 'Nord-Ouest', 'Sud-Ouest'))],
    'GAB': [('GA Neukamerun', ('clio', 'German Africa', 1912))],
    'COG': [('CG Neukamerun', ('clio', 'German Africa', 1912))],
    'CAF': [('CF Neukamerun', ('clio', 'German Africa', 1912))],
    'BFA': [('BF north', ('atoms', 'Yatenga', 'Loroum', 'Zondoma', 'Sourou', 'Kossi', 'Nayala', 'Banwa', 'Soum')),
            ('BF east', ('atoms', 'Oudalan', 'Séno', 'Yagha', 'Gnagna', 'Komondjari', 'Gourma', 'Tapoa', 'Kompienga'))],
    'ZMB': [('ZM northwest', ('atoms', 'Western', 'North-Western', 'Southern', 'Central', 'Lusaka', 'Copperbelt'))],
    # --- the Americas and Oceania ---
    'USA': [('Alaska', ('atoms', 'Alaska')), ('Hawaii', ('atoms', 'Hawaii'))],
    'CAN': [('Newfoundland', ('atoms', 'Newfoundland and Labrador'))],
    'BRA': [('Acre', ('atoms', 'Acre'))],
    'PER': [('Tacna', ('atoms', 'Tacna'))],
    'PRY': [('Chaco', ('atoms', 'Boquerón'))],   # the land south of it was Paraguay's by the award of President Hayes (1878)
    'AUS': [('AU New South Wales', ('atoms', 'New South Wales', 'Australian Capital Territory', 'Jervis Bay Territory', 'Lord Howe Island')),
            ('AU Victoria', ('atoms', 'Victoria')), ('AU Queensland', ('atoms', 'Queensland')), ('AU Tasmania', ('atoms', 'Tasmania', 'Macquarie Island')),
            ('AU Western Australia', ('atoms', 'Western Australia')), ('AU South Australia', None)],
    'NOR': [('Svalbard', ('atoms', 'Svalbard'))],
    'NLD': [('Caribbean Netherlands', ('atoms', 'Bonaire', 'Saba', 'St. Eustatius'))],
}

# land that is on no map here: Antarctica, bases, uninhabited islands
SKIP = {'ATA', 'ATC', 'ATF', 'ALD', 'CLP', 'CSI', 'HMD', 'IOA', 'IOT', 'PGA', 'SGS', 'UMI', 'NFK', 'PCN', 'BLM', 'MAF', 'SXM', 'CNM', 'WLF', 'SPM'}

UK, FR = 'United Kingdom', 'France'
WW1_END = 19181111

# region (or country code): [(first day, unit), ...]; None = no state recorded
OWNERS = {
    # --- western and northern Europe ---
    'GBR': [(0, 'United Kingdom')], 'IMN': [(0, 'United Kingdom')], 'JEY': [(0, 'United Kingdom')], 'GGY': [(0, 'United Kingdom')], 'GIB': [(0, 'United Kingdom')],
    'IRL': [(0, 'United Kingdom'), (19221206, 'Ireland')],
    'FRA': [(0, 'France')], 'Alsace-Lorraine': [(0, 'Germany'), (19181111, 'France')],
    'MCO': [(0, 'Monaco')], 'AND': [(0, 'Andorra')], 'LIE': [(0, 'Liechtenstein')], 'SMR': [(0, 'San Marino')], 'VAT': [(0, 'Italy'), (19290607, 'Vatican City')],
    'ESP': [(0, 'Spain')], 'PRT': [(0, 'Portugal')], 'BEL': [(0, 'Belgium')], 'NLD': [(0, 'Netherlands')], 'LUX': [(0, 'Luxembourg')], 'CHE': [(0, 'Switzerland')],
    'DNK': [(0, 'Denmark')], 'FRO': [(0, 'Denmark')], 'GRL': [(0, 'Greenland')], 'ISL': [(0, 'Iceland')], 'North Schleswig': [(0, 'Germany'), (19200615, 'Denmark')],
    'NOR': [(0, 'Norway')], 'Svalbard': [(0, None), (19250814, 'Norway')], 'SWE': [(0, 'Sweden')],
    'FIN': [(0, 'Russia'), (19171206, 'Finland')], 'ALD': [(0, 'Russia'), (19171206, 'Finland')],
    'Finnish Karelia': [(0, 'Russia'), (19171206, 'Finland'), (19400313, 'Russia')],
    'Petsamo and Salla': [(0, 'Russia'), (19201014, 'Finland'), (19440919, 'Russia')],
    # --- central Europe ---
    'DEU': [(0, 'Germany')],      # divided 1945-1990 below, by province
    'PL Congress': [(0, 'Russia'), (19181111, 'Poland')],
    'PL Galicia': [(0, 'Austria-Hungary'), (19181111, 'Poland')],
    'PL ceded 1920': [(0, 'Germany'), (19190628, 'Poland')],
    'PL Danzig': [(0, 'Germany'), (19201115, 'Danzig'), (19450605, 'Poland')],
    'PL west and Prussia': [(0, 'Germany'), (19450605, 'Poland')],
    'CZE': [(0, 'Austria-Hungary'), (19181028, 'Czechoslovakia'), (19930101, 'Czech Republic')],
    'SVK': [(0, 'Austria-Hungary'), (19181028, 'Czechoslovakia'), (19930101, 'Slovakia')],
    # ceded under the Munich Agreement and the First Vienna Award; back at the end of the war
    'CZ Sudetenland': [(0, 'Austria-Hungary'), (19181028, 'Czechoslovakia'), (19381001, 'Germany'), (19450508, 'Czechoslovakia'), (19930101, 'Czech Republic')],
    'SK south': [(0, 'Austria-Hungary'), (19181028, 'Czechoslovakia'), (19381102, 'Hungary'), (19450120, 'Czechoslovakia'), (19930101, 'Slovakia')],
    'UA Uzhhorod': [(0, 'Austria-Hungary'), (19181116, 'Hungary'), (19190910, 'Czechoslovakia'), (19381102, 'Hungary'), (19450120, 'Czechoslovakia'), (19450629, 'Russia'), (19911226, 'Ukraine')],
    'Transcarpathia': [(0, 'Austria-Hungary'), (19181116, 'Hungary'), (19190910, 'Czechoslovakia'), (19450629, 'Russia'), (19911226, 'Ukraine')],
    'AUT': [(0, 'Austria-Hungary'), (19181112, 'Austria')], 'Burgenland': [(0, 'Austria-Hungary'), (19181116, 'Hungary'), (19211205, 'Austria')],
    'HUN': [(0, 'Austria-Hungary'), (19181116, 'Hungary')],
    'ITA': [(0, 'Italy')], 'South Tyrol and Gorizia': [(0, 'Austria-Hungary'), (19181104, 'Italy')],
    'Trieste A': [(0, 'Austria-Hungary'), (19181104, 'Italy'), (19470915, 'Trieste'), (19541005, 'Italy')],
    'Trieste B Slovenia': [(0, 'Austria-Hungary'), (19181104, 'Italy'), (19470915, 'Trieste'), (19541005, 'Yugoslavia'), (19911008, 'Slovenia')],
    'Trieste B Croatia': [(0, 'Austria-Hungary'), (19181104, 'Italy'), (19470915, 'Trieste'), (19541005, 'Yugoslavia'), (19911008, 'Croatia')], 'MLT': [(0, 'Malta')],
    'SI Italian': [(0, 'Austria-Hungary'), (19181104, 'Italy'), (19470915, 'Yugoslavia'), (19911008, 'Slovenia')],
    'HR Italian': [(0, 'Austria-Hungary'), (19181104, 'Italy'), (19470915, 'Yugoslavia'), (19911008, 'Croatia')],
    'SVN': [(0, 'Austria-Hungary'), (19181201, 'Yugoslavia'), (19911008, 'Slovenia')],
    'HRV': [(0, 'Austria-Hungary'), (19181201, 'Yugoslavia'), (19911008, 'Croatia')],
    'BIH': [(0, 'Bosnia'), (19081006, 'Austria-Hungary'), (19181201, 'Yugoslavia'), (19920406, 'Bosnia-Herzegovina')],
    # --- the Balkans ---
    'SRB': [(0, 'Serbia'), (19181201, 'Yugoslavia'), (20060603, 'Serbia')],
    'Vojvodina': [(0, 'Austria-Hungary'), (19181125, 'Yugoslavia'), (20060603, 'Serbia')],
    'Sandzak': [(0, 'Ottoman Empire'), (19130530, 'Serbia'), (19181201, 'Yugoslavia'), (20060603, 'Serbia')],
    'KOS': [(0, 'Ottoman Empire'), (19130530, 'Serbia'), (19181201, 'Yugoslavia'), (20060603, 'Serbia'), (20080217, 'Kosovo')],
    'MKD': [(0, 'Ottoman Empire'), (19130530, 'Serbia'), (19181201, 'Yugoslavia'), (19910908, 'North Macedonia')],
    'MNE': [(0, 'Montenegro'), (19181126, 'Yugoslavia'), (20060603, 'Montenegro')],
    'ME coast': [(0, 'Austria-Hungary'), (19181201, 'Yugoslavia'), (20060603, 'Montenegro')],
    'ME north': [(0, 'Ottoman Empire'), (19130530, 'Montenegro'), (19181126, 'Yugoslavia'), (20060603, 'Montenegro')],
    'ALB': [(0, 'Ottoman Empire'), (19121128, 'Albania')],
    'ROU': [(0, 'Romania')], 'Transylvania': [(0, 'Austria-Hungary'), (19181201, 'Romania')], 'Northern Transylvania': [(0, 'Austria-Hungary'), (19181201, 'Romania')],
    'Bukovina': [(0, 'Austria-Hungary'), (19181128, 'Romania'), (19400628, 'Russia'), (19911226, 'Ukraine')],
    'Bessarabia': [(0, 'Russia'), (19180409, 'Romania'), (19400628, 'Russia'), (19911226, 'Moldova')],
    'Transnistria': [(0, 'Russia'), (19911226, 'Moldova')],
    'Budjak': [(0, 'Russia'), (19180409, 'Romania'), (19400628, 'Russia'), (19911226, 'Ukraine')],
    'BGR': [(0, 'Bulgaria')], 'South Dobruja': [(0, 'Bulgaria'), (19130810, 'Romania'), (19400907, 'Bulgaria')],
    'BG south': [(0, 'Ottoman Empire'), (19130530, 'Bulgaria')],
    'GRC': [(0, 'Greece')], 'GR north and islands': [(0, 'Ottoman Empire'), (19130530, 'Greece')], 'GR east Macedonia': [(0, 'Ottoman Empire'), (19130530, 'Greece')],
    'Crete': [(0, 'Ottoman Empire'), (18981209, 'Crete'), (19130530, 'Greece')],
    'Western Thrace': [(0, 'Ottoman Empire'), (19130530, 'Bulgaria'), (19200520, 'Greece')],
    'Dodecanese': [(0, 'Ottoman Empire'), (19120517, 'Italy'), (19470915, 'Greece')],
    'TUR': [(0, 'Ottoman Empire')], 'Hatay': [(0, 'Ottoman Empire'), (19200425, 'Syria'), (19390723, 'Ottoman Empire')],
    'Kars': [(0, 'Russia'), (19180303, 'Ottoman Empire'), (19190419, 'Armenia'), (19201030, 'Ottoman Empire')],
    'CYP': [(0, 'Cyprus')], 'CYN': [(0, 'Cyprus')], 'ESB': [(0, 'Cyprus')], 'WSB': [(0, 'Cyprus')],
    # --- the former Russian Empire ---
    'RUS': [(0, 'Russia')], 'Crimea': [(0, 'Russia'), (19911226, 'Ukraine')], 'Kaliningrad': [(0, 'Germany'), (19450605, 'Russia')],
    'South Sakhalin': [(0, 'Russia'), (19050905, 'South Sakhalin'), (19450902, 'Russia')], 'Kurils': [(0, 'Japan'), (19450902, 'Russia')],
    'Tuva': [(0, 'China'), (19140417, 'Russia'), (19210814, 'Tuva'), (19441011, 'Russia')],
    'EST': [(0, 'Russia'), (19181111, 'Estonia'), (19400617, 'Russia'), (19910906, 'Estonia')],
    'LVA': [(0, 'Russia'), (19181118, 'Latvia'), (19400617, 'Russia'), (19910906, 'Latvia')],
    'LTU': [(0, 'Russia'), (19181111, 'Lithuania'), (19400615, 'Russia'), (19910906, 'Lithuania')],
    'Vilnius': [(0, 'Russia'), (19201009, 'Poland'), (19391010, 'Lithuania'), (19400615, 'Russia'), (19910906, 'Lithuania')],
    'Memel': [(0, 'Germany'), (19230219, 'Lithuania'), (19390323, 'Germany'), (19450605, 'Russia'), (19910906, 'Lithuania')],
    # Poland's east: the border agreed on 27 July 1944, made law by the treaty of 16 August 1945
    'BLR': [(0, 'Russia'), (19911226, 'Belarus')], 'BY west': [(0, 'Russia'), (19210318, 'Poland'), (19440727, 'Russia'), (19911226, 'Belarus')],
    'UKR': [(0, 'Russia'), (19911226, 'Ukraine')], 'UA Volhynia': [(0, 'Russia'), (19210318, 'Poland'), (19440727, 'Russia'), (19911226, 'Ukraine')],
    'UA Galicia': [(0, 'Austria-Hungary'), (19181111, 'Poland'), (19440727, 'Russia'), (19911226, 'Ukraine')],
    'GEO': [(0, 'Russia'), (19180526, 'Georgia'), (19210225, 'Russia'), (19911226, 'Georgia')],
    'ARM': [(0, 'Russia'), (19180528, 'Armenia'), (19201202, 'Russia'), (19911226, 'Armenia')],
    'AZE': [(0, 'Russia'), (19180528, 'Azerbaijan'), (19200428, 'Russia'), (19911226, 'Azerbaijan')],
    'KAZ': [(0, 'Russia'), (19911226, 'Kazakhstan')], 'KAB': [(0, 'Russia'), (19911226, 'Kazakhstan')], 'KGZ': [(0, 'Russia'), (19911226, 'Kyrgyzstan')],
    'UZB': [(0, 'Russia'), (19911226, 'Uzbekistan')], 'UZ Bukhara': [(0, 'Bukhara'), (19200902, 'Russia'), (19911226, 'Uzbekistan')],
    'UZ Khiva': [(0, 'Khiva'), (19200202, 'Russia'), (19911226, 'Uzbekistan')],
    'TJK': [(0, 'Russia'), (19911226, 'Tajikistan')], 'TJ Bukhara': [(0, 'Bukhara'), (19200902, 'Russia'), (19911226, 'Tajikistan')],
    'TKM': [(0, 'Russia'), (19911226, 'Turkmenistan')], 'TM Bukhara': [(0, 'Bukhara'), (19200902, 'Russia'), (19911226, 'Turkmenistan')],
    'TM Khiva': [(0, 'Khiva'), (19200202, 'Russia'), (19911226, 'Turkmenistan')],
    # --- the Middle East ---
    'SYR': [(0, 'Ottoman Empire'), (19200425, 'Syria')], 'LBN': [(0, 'Ottoman Empire'), (19200425, 'Lebanon')], 'Golan': [(0, 'Ottoman Empire'), (19200425, 'Syria')],
    'ISR': [(0, 'Ottoman Empire'), (19200425, 'Palestine'), (19480514, 'Israel')],
    'West Bank': [(0, 'Ottoman Empire'), (19200425, 'Palestine'), (19480514, 'West Bank')], 'East Jerusalem': [(0, 'Ottoman Empire'), (19200425, 'Palestine'), (19480514, 'West Bank')], 'Gaza': [(0, 'Ottoman Empire'), (19200425, 'Palestine'), (19480514, 'Gaza')],
    'JOR': [(0, 'Ottoman Empire'), (19200425, 'Jordan')], 'IRQ': [(0, 'Ottoman Empire'), (19200425, 'Iraq')],
    'KWT': [(0, 'Ottoman Empire'), (18990123, 'Kuwait')], 'BHR': [(0, 'Bahrain')], 'QAT': [(0, 'Ottoman Empire'), (19130729, 'Qatar')],
    'ARE': [(0, 'United Arab Emirates')], 'OMN': [(0, 'Oman')], 'SAU': [(0, 'Arabia'), (19320923, 'Saudi Arabia')],
    'YEM': [(0, 'Ottoman Empire'), (19181030, 'Yemen')], 'South Yemen': [(0, 'South Yemen'), (19900522, 'Yemen')],
    'IRN': [(0, 'Iran')], 'AFG': [(0, 'Afghanistan')],
    # --- South and East Asia ---
    'IND': [(0, 'India')], 'Goa': [(0, 'Goa'), (19611219, 'India')], 'Pondicherry': [(0, 'Pondicherry'), (19541101, 'India')],
    'PAK': [(0, 'India'), (19470815, 'Pakistan')], 'Tribal areas': [(0, 'Afghanistan'), (18931112, 'India'), (19470815, 'Pakistan')], 'BGD': [(0, 'India'), (19470815, 'Pakistan'), (19711216, 'Bangladesh')],
    'IN Kashmir': [(0, 'India'), (19470815, 'Jammu and Kashmir'), (19490101, 'India')], 'KAS': [(0, 'India'), (19470815, 'Jammu and Kashmir'), (19490101, 'India')],
    'PK Kashmir': [(0, 'India'), (19471024, 'Azad Kashmir'), (19490101, 'Pakistan')],
    'MMR': [(0, 'India'), (19370401, 'Burma')], 'LKA': [(0, 'Sri Lanka')], 'MDV': [(0, 'Maldives')], 'NPL': [(0, 'Nepal')], 'BTN': [(0, 'Bhutan')],
    'CHN': [(0, 'China')], 'Tibet': [(0, 'China'), (19130213, 'Tibet'), (19510523, 'China')], 'HKG': [(0, 'Hong Kong'), (19970701, 'China')], 'MAC': [(0, 'Macau'), (19991220, 'China')],
    'MNG': [(0, 'China'), (19210313, 'Mongolia')], 'TWN': [(0, 'China'), (18950417, 'Taiwan'), (19451025, 'China'), (19491207, 'Taiwan')],
    'JPN': [(0, 'Japan')], 'KOR': [(0, 'Korea'), (19450902, 'South Korea')], 'PRK': [(0, 'Korea'), (19450902, 'North Korea')],
    'KR north of 38': [(0, 'Korea'), (19450902, 'North Korea'), (19530727, 'South Korea')], 'KP south of 38': [(0, 'Korea'), (19450902, 'South Korea'), (19530727, 'North Korea')],
    # --- Southeast Asia ---
    'THA': [(0, 'Thailand')], 'KHM': [(0, 'Cambodia')], 'KH northwest': [(0, 'Thailand'), (19070323, 'Cambodia')],
    'LAO': [(0, 'Thailand'), (18931003, 'Laos')], 'LA west bank': [(0, 'Thailand'), (19040213, 'Laos')],
    'VNM': [(0, 'Vietnam'), (19540721, 'North Vietnam'), (19760702, 'Vietnam')],
    'VN south': [(0, 'Vietnam'), (19540721, 'South Vietnam'), (19750430, 'North Vietnam'), (19760702, 'Vietnam')],
    'Cochinchina': [(0, 'Cochinchina'), (19490614, 'Vietnam'), (19540721, 'South Vietnam'), (19750430, 'North Vietnam'), (19760702, 'Vietnam')],
    'Penang and Malacca': [(0, 'Straits Settlements'), (19460401, 'Malaysia')],
    'SGP': [(0, 'Straits Settlements'), (19460401, 'Singapore'), (19630916, 'Malaysia'), (19650809, 'Singapore')],
    'Perak': [(0, 'Perak'), (18960701, 'Federated Malay States'), (19460401, 'Malaysia')],
    'Selangor': [(0, 'Selangor'), (18960701, 'Federated Malay States'), (19460401, 'Malaysia')],
    'Negeri Sembilan': [(0, 'Negeri Sembilan'), (18960701, 'Federated Malay States'), (19460401, 'Malaysia')],
    'Pahang': [(0, 'Pahang'), (18960701, 'Federated Malay States'), (19460401, 'Malaysia')],
    'Johor': [(0, 'Unfederated Malay States'), (19460401, 'Malaysia')],
    'Northern Malay states': [(0, 'Thailand'), (19090709, 'Unfederated Malay States'), (19460401, 'Malaysia')],
    'Sabah': [(0, 'North Borneo'), (19630916, 'Malaysia')], 'Sarawak': [(0, 'Sarawak'), (19630916, 'Malaysia')], 'BRN': [(0, 'Brunei')],
    'IDN': [(0, 'Indonesia')], 'Aceh': [(0, 'Aceh'), (19030110, 'Indonesia')], 'Bali': [(0, 'Bali'), (19080428, 'Indonesia')], 'West New Guinea': [(0, 'Indonesia'), (19491227, 'West New Guinea'), (19630501, 'Indonesia')], 'TLS': [(0, 'East Timor')],
    'PHL': [(0, 'Philippines')],
    # --- North Africa ---
    'MAR': [(0, 'Morocco')], 'Spanish Morocco': [(0, 'Morocco'), (19121127, 'Spanish Morocco'), (19560407, 'Morocco')],
    'Cape Juby': [(0, None), (19160729, 'Cape Juby'), (19580402, 'Morocco')],
    'MA Sahara': [(0, 'Western Sahara')], 'SAH': [(0, 'Western Sahara')],
    'DZA': [(0, 'Algeria')], 'TUN': [(0, 'Tunisia')], 'LBY': [(0, 'Ottoman Empire'), (19121018, 'Libya')], 'EGY': [(0, 'Egypt')], 'Sinai': [(0, 'Egypt')],
    'Saar': [(0, 'Germany'), (19200110, 'Saar'), (19350301, 'Germany'), (19470216, 'Saar'), (19570101, 'Germany')],
    'SDN': [(0, None), (18990119, 'Sudan')], 'Darfur': [(0, None), (18980902, 'Darfur'), (19161106, 'Sudan')], 'SDS': [(0, None), (18990119, 'Sudan'), (20110709, 'South Sudan')],
    # --- West Africa ---
    'MRT': [(0, None), (19030512, 'Mauritania')], 'SEN': [(0, 'Senegal'), (19600620, 'Mali Federation'), (19600820, 'Senegal')],
    'MR Hodh': [(0, 'Mali'), (19440705, 'Mauritania')],
    'MLI': [(0, 'Mali'), (19600620, 'Mali Federation'), (19600820, 'Mali')], 'GMB': [(0, 'Gambia')], 'GIN': [(0, 'Guinea')], 'GNB': [(0, 'Guinea-Bissau')], 'SLE': [(0, 'Sierra Leone')],
    'LBR': [(0, 'Liberia')], 'CIV': [(0, 'Ivory Coast')], 'CPV': [(0, 'Cape Verde')], 'STP': [(0, 'Sao Tome')],
    'BFA': [(0, 'Mali'), (19190301, 'Burkina Faso'), (19330101, 'Ivory Coast'), (19470904, 'Burkina Faso')],
    'BF north': [(0, 'Mali'), (19190301, 'Burkina Faso'), (19330101, 'Mali'), (19470904, 'Burkina Faso')],
    'BF east': [(0, 'Mali'), (19190301, 'Burkina Faso'), (19330101, 'Niger'), (19470904, 'Burkina Faso')],
    'NER': [(0, None), (18990701, 'Niger')], 'GHA': [(0, 'Ghana')], 'British Togoland': [(0, 'German Togoland'), (19200110, 'British Togoland'), (19561213, 'Ghana')],
    'TGO': [(0, 'German Togoland'), (19200110, 'Togo')], 'BEN': [(0, None), (18900101, 'Benin')],
    'Lagos': [(0, 'Lagos'), (19060501, 'Southern Nigeria'), (19140101, 'Nigeria')], 'NG south': [(0, 'Oil Rivers Protectorate'), (19000101, 'Southern Nigeria'), (19140101, 'Nigeria')],
    'NG north': [(0, 'Royal Niger Company'), (19000101, 'Northern Nigeria'), (19140101, 'Nigeria')],
    'NG British Cameroons': [(0, 'Kamerun'), (19190710, 'British Cameroons'), (19610601, 'Nigeria')],
    # --- Central Africa ---
    'CMR': [(0, 'Kamerun'), (19190710, 'Cameroon')], 'CM British Cameroons': [(0, 'Kamerun'), (19190710, 'British Cameroons'), (19611001, 'Cameroon')],
    'GAB': [(0, 'Gabon')], 'COG': [(0, 'Congo')], 'CAF': [(0, None), (18940814, 'Congo'), (19031229, 'Central African Republic')], 'TCD': [(0, None), (19000905, 'Chad')],
    'GA Neukamerun': [(0, 'Gabon'), (19111104, 'Kamerun'), (19160301, 'Gabon')], 'CG Neukamerun': [(0, 'Congo'), (19111104, 'Kamerun'), (19160301, 'Congo')],
    'CF Neukamerun': [(0, 'Congo'), (19031229, 'Central African Republic'), (19111104, 'Kamerun'), (19160301, 'Central African Republic')],
    'GNQ': [(0, 'Equatorial Guinea')], 'COD': [(0, 'DR Congo')], 'RWA': [(0, None), (18900701, 'German East Africa'), (19190628, 'Rwanda-Urundi'), (19620701, 'Rwanda')],
    'BDI': [(0, None), (18900701, 'German East Africa'), (19190628, 'Rwanda-Urundi'), (19620701, 'Burundi')],
    # --- East Africa and the Horn ---
    'ERI': [(0, 'Eritrea'), (19520915, 'Ethiopia'), (19930524, 'Eritrea')], 'ETH': [(0, 'Ethiopia')], 'DJI': [(0, 'Djibouti')],
    'SOL': [(0, 'British Somaliland'), (19600701, 'Somalia')], 'SOM': [(0, None), (18890801, 'Italian Somaliland'), (19600701, 'Somalia')],
    'Jubaland': [(0, None), (18950701, 'Kenya'), (19250629, 'Italian Somaliland'), (19600701, 'Somalia')],
    'KEN': [(0, None), (18880903, 'Kenya')], 'KE Nyanza': [(0, None), (18940618, 'Uganda'), (19020401, 'Kenya')], 'UGA': [(0, None), (18940618, 'Uganda')],
    'TZA': [(0, 'German East Africa'), (19190628, 'Tanzania')], 'Zanzibar': [(0, 'Zanzibar'), (19640426, 'Tanzania')],
    # --- southern Africa ---
    'AGO': [(0, 'Angola')], 'MOZ': [(0, 'Mozambique')], 'MDG': [(0, 'Madagascar')], 'COM': [(0, 'Comoros')], 'Mayotte': [(0, 'Comoros'), (19750706, 'Mayotte')],
    'MUS': [(0, 'Mauritius')], 'SYC': [(0, 'Seychelles')], 'Reunion': [(0, 'Reunion')], 'SHN': [(0, 'Saint Helena')],
    'ZMB': [(0, None), (19000129, 'Northeastern Rhodesia'), (19110817, 'Zambia'), (19530901, 'Federation of Rhodesia and Nyasaland'), (19640101, 'Zambia')],
    'ZM northwest': [(0, None), (18991128, 'Northwestern Rhodesia'), (19110817, 'Zambia'), (19530901, 'Federation of Rhodesia and Nyasaland'), (19640101, 'Zambia')],
    'ZWE': [(0, None), (18900912, 'Zimbabwe'), (19530901, 'Federation of Rhodesia and Nyasaland'), (19640101, 'Zimbabwe')],
    'MWI': [(0, None), (18910514, 'Malawi'), (19530901, 'Federation of Rhodesia and Nyasaland'), (19640101, 'Malawi')],
    'NAM': [(0, 'Namibia')], 'BWA': [(0, 'Botswana')], 'LSO': [(0, 'Lesotho')], 'SWZ': [(0, 'Eswatini')],
    'Nieuwe Republiek': [(0, 'Nieuwe Republiek'), (18880720, 'Transvaal'), (19030127, 'Natal'), (19100531, 'South Africa')],
    'Zululand': [(0, 'Zululand'), (18971230, 'Natal'), (19100531, 'South Africa')], 'Natal': [(0, 'Natal'), (19100531, 'South Africa')],
    'Orange Free State': [(0, 'Orange Free State'), (19100531, 'South Africa')], 'Transvaal': [(0, 'Transvaal'), (19100531, 'South Africa')],
    'ZA northwest Transvaal': [(0, 'Transvaal'), (19100531, 'South Africa')],
    'British Bechuanaland': [(0, 'British Bechuanaland'), (18951116, 'Cape Colony'), (19100531, 'South Africa')],
    'ZA Gordonia': [(0, 'British Bechuanaland'), (18951116, 'Cape Colony'), (19100531, 'South Africa')], 'Cape': [(0, 'Cape Colony'), (19100531, 'South Africa')],
    # --- the Americas ---
    'USA': [(0, 'United States')], 'Alaska': [(0, 'Alaska'), (19590103, 'United States')], 'Hawaii': [(0, 'Hawaii'), (19590821, 'United States')],
    'CAN': [(0, 'Canada')], 'Newfoundland': [(0, 'Newfoundland'), (19490331, 'Canada')], 'BMU': [(0, 'Bermuda')], 'MEX': [(0, 'Mexico')],
    'GTM': [(0, 'Guatemala')], 'BLZ': [(0, 'Belize')], 'HND': [(0, 'Honduras')], 'SLV': [(0, 'El Salvador')], 'NIC': [(0, 'Nicaragua')], 'CRI': [(0, 'Costa Rica')],
    'PAN': [(0, 'Colombia'), (19031103, 'Panama')], 'CUB': [(0, 'Cuba')], 'USG': [(0, 'Cuba')], 'HTI': [(0, 'Haiti')], 'DOM': [(0, 'Dominican Republic')], 'JAM': [(0, 'Jamaica')], 'PRI': [(0, 'Puerto Rico')],
    'BHS': [(0, 'Bahamas')], 'TCA': [(0, 'Turks and Caicos')], 'CYM': [(0, 'Cayman Islands')], 'VIR': [(0, 'Virgin Islands')], 'VGB': [(0, 'British Virgin Islands')], 'AIA': [(0, 'Anguilla')],
    'KNA': [(0, 'Saint Kitts and Nevis')], 'ATG': [(0, 'Antigua and Barbuda')], 'MSR': [(0, 'Montserrat')], 'DMA': [(0, 'Dominica')], 'LCA': [(0, 'Saint Lucia')], 'VCT': [(0, 'Saint Vincent')],
    'GRD': [(0, 'Grenada')], 'BRB': [(0, 'Barbados')], 'TTO': [(0, 'Trinidad and Tobago')], 'ABW': [(0, 'Dutch Antilles'), (19860101, 'Aruba')], 'CUW': [(0, 'Dutch Antilles')], 'Caribbean Netherlands': [(0, 'Dutch Antilles'), (20101010, 'Netherlands')],
    'Guadeloupe': [(0, 'Guadeloupe')], 'Martinique': [(0, 'Martinique')], 'Guiana': [(0, 'French Guiana')],
    'COL': [(0, 'Colombia')], 'VEN': [(0, 'Venezuela')], 'GUY': [(0, 'Guyana')], 'SUR': [(0, 'Suriname')], 'ECU': [(0, 'Ecuador')],
    'PER': [(0, 'Peru')], 'Tacna': [(0, 'Chile'), (19290828, 'Peru')],
    'BOL': [(0, 'Bolivia')], 'BRA': [(0, 'Brazil')], 'Acre': [(0, 'Bolivia'), (19031117, 'Brazil')], 'PRY': [(0, 'Paraguay')], 'Chaco': [(0, 'Bolivia'), (19380721, 'Paraguay')],
    'CHL': [(0, 'Chile')], 'ARG': [(0, 'Argentina')], 'URY': [(0, 'Uruguay')], 'FLK': [(0, 'Falkland Islands')],
    # --- Oceania ---
    'AU New South Wales': [(0, 'New South Wales'), (19010101, 'Australia')], 'AU Victoria': [(0, 'Victoria'), (19010101, 'Australia')], 'AU Queensland': [(0, 'Queensland'), (19010101, 'Australia')],
    'AU Tasmania': [(0, 'Tasmania'), (19010101, 'Australia')], 'AU Western Australia': [(0, 'Western Australia'), (19010101, 'Australia')], 'AU South Australia': [(0, 'South Australia'), (19010101, 'Australia')],
    'NZL': [(0, 'New Zealand')], 'Papua': [(0, 'Papua'), (19490701, 'Papua New Guinea')], 'PNG': [(0, 'New Guinea'), (19490701, 'Papua New Guinea')],
    'SLB': [(0, None), (18930315, 'Solomon Islands')], 'SB north': [(0, 'German Solomon Islands'), (19000216, 'Solomon Islands')],
    'NCL': [(0, 'New Caledonia')], 'VUT': [(0, None), (18870101, 'Vanuatu')], 'FJI': [(0, 'Fiji')], 'PYF': [(0, 'French Polynesia')], 'TON': [(0, 'Tonga')], 'WSM': [(0, 'Samoa')], 'ASM': [(0, 'Samoa'), (19000417, 'American Samoa')],
    'KIR': [(0, None), (18920527, 'Kiribati')], 'TUV': [(0, None), (18920527, 'Kiribati'), (19760101, 'Tuvalu')], 'NRU': [(0, None), (18880416, 'Nauru')], 'MHL': [(0, 'Marshall Islands')],
    'FSM': [(0, 'Spanish East Indies'), (18990630, 'South Seas'), (19861103, 'Micronesia')], 'PLW': [(0, 'Spanish East Indies'), (18990630, 'South Seas'), (19941001, 'Palau')],
    'MNP': [(0, 'Spanish East Indies'), (18990630, 'South Seas'), (19861103, 'Northern Mariana Islands')], 'GUM': [(0, 'Spanish East Indies'), (18981210, 'Guam')],
    'COK': [(0, 'Cook Islands')], 'NIU': [(0, None), (19000101, 'Niue')],
}
# Germany's division, by province: the Soviet zone and East Germany, the rest in the west. Berlin (four sectors) is
# drawn with the land around it.
EAST_GERMANY = ('Brandenburg', 'Mecklenburg-Vorpommern', 'Sachsen', 'Sachsen-Anhalt', 'Thüringen', 'Berlin')
REGIONS['DEU'] = [('DE east', ('atoms',) + EAST_GERMANY), ('Saar', ('atoms', 'Saarland'))]
OWNERS['DEU'] = [(0, 'Germany')]
OWNERS['DE east'] = [(0, 'Germany'), (19450605, 'East Germany'), (19901003, 'Germany')]

# Until these years the ruler of the land here did not hold all of it: the unit is cut to the ruler's outline in
# Cliopatria (the scramble for Africa), and what lies outside is drawn as the states and peoples who lived there
# (tools/build_dated_fill.py). unit: (Cliopatria names, last year cut)
_GB = ('British Africa', 'British Gold Coast', 'British Colonial Empire', 'British Cape Colony', 'Colony of Natal', 'British Empire')
_FR, _DE, _PT, _IT, _BE = ('French Africa',), ('German Africa',), ('Kingdom of Portugal',), ('Italian Africa',), ('Belgian Congo',)
MASKS = {
    'Algeria': (_FR, 1910), 'Senegal': (_FR, 1899), 'Mali': (_FR, 1899), 'Mauritania': (_FR, 1911), 'Guinea': (_FR, 1899), 'Ivory Coast': (_FR, 1899), 'Benin': (_FR, 1899),
    'Niger': (_FR, 1911), 'Chad': (_FR, 1911), 'Central African Republic': (_FR, 1911), 'Djibouti': (_FR, 1889),
    'Ghana': (_GB, 1896), 'Lagos': (_GB, 1899), 'Oil Rivers Protectorate': (_GB, 1899), 'Royal Niger Company': (_GB, 1899), 'Northern Nigeria': (_GB, 1902), 'Sierra Leone': (_GB, 1895), 'Gambia': (_GB, 1889),
    'Kenya': (_GB, 1899), 'Uganda': (_GB, 1899), 'British Somaliland': (_GB, 1889), 'Botswana': (_GB, 1889), 'Northwestern Rhodesia': (_GB, 1899), 'Zimbabwe': (_GB, 1894),
    'Kamerun': (_DE, 1904), 'German Togoland': (_DE, 1894), 'Namibia': (_DE, 1889), 'German East Africa': (_DE, 1889),
    'Angola': (_PT, 1890), 'Mozambique': (_PT, 1890), 'Guinea-Bissau': (_PT, 1889), 'Eritrea': (_IT, 1889), 'Italian Somaliland': (_IT, 1911), 'DR Congo': (_BE, 1897),
    'Ethiopia': (('Ethiopian Empire',), 1897),
}
# regions whose outlines tools/build_occupations.py and tools/modern_patch.py use on their own (written to
# tools/curated/dated_parts.json)
PARTS = ('Crimea', 'Golan', 'Sinai', 'Transcarpathia', 'Northern Transylvania')
# a unit whose ruler's outline Cliopatria has only from a later year is cut to that year's outline before it
MASK_FROM = {'DR Congo': 1890, 'Eritrea': 1890, 'Italian Somaliland': 1890}

SELF_BR = 'Self-ruling; Britain controlled its foreign relations from 1879 to 1919'
SELF_BT = 'Self-ruling; its foreign relations were guided by British India from 1910 and by India from 1949'
TRUST = 'United States (United Nations trust territory)'

# unit: [(first day, name on the map, ruler or None, colour key or None = the ruler's)]
UNITS = {
    'United Kingdom': [(0, 'United Kingdom', None)], 'Ireland': [(0, 'Irish Free State', None), (19371229, 'Ireland', None)],
    'France': [(0, 'France', None)], 'Monaco': [(0, 'Monaco', None)], 'Andorra': [(0, 'Andorra', None)], 'Liechtenstein': [(0, 'Liechtenstein', None)], 'San Marino': [(0, 'San Marino', None)],
    'Vatican City': [(0, 'Vatican City', None)], 'Spain': [(0, 'Spain', None)], 'Portugal': [(0, 'Portugal', None)], 'Belgium': [(0, 'Belgium', None)], 'Netherlands': [(0, 'Netherlands', None)],
    'Luxembourg': [(0, 'Luxembourg', None)], 'Switzerland': [(0, 'Switzerland', None)], 'Denmark': [(0, 'Denmark', None)], 'Greenland': [(0, 'Greenland', 'Denmark')],
    'Iceland': [(0, 'Iceland', 'Denmark'), (19181201, 'Iceland', 'Kingdom of Iceland, in personal union with Denmark (1918 to 1944)', 'iceland'), (19440617, 'Iceland', None)],
    'Norway': [(0, 'Norway', 'Sweden (a union of the two crowns, 1814 to 1905)', 'sweden'), (19050607, 'Norway', None)], 'Sweden': [(0, 'Sweden', None)], 'Finland': [(0, 'Finland', None)],
    'Germany': [(0, 'German Empire', None), (19181109, 'Germany', None),
                (19450605, 'Germany (Western zones)', 'United States, United Kingdom and France (occupation zones)', 'germany'),
                (19490523, 'West Germany', 'United States, United Kingdom and France (occupation zones)', 'germany'), (19490921, 'West Germany', None), (19901003, 'Germany', None)],
    'East Germany': [(0, 'Germany (Soviet zone)', 'Soviet Union'), (19491007, 'East Germany', None)],
    'Saar': [(0, 'Territory of the Saar Basin', 'League of Nations (governing commission, 1920 to 1935)', 'territory of the saar basin'), (19470216, 'Saar Protectorate', 'France')],
    'Trieste': [(0, 'Free Territory of Trieste', 'Under Allied military administration (United States and United Kingdom in the north, Yugoslavia in the south)', 'free territory of trieste')],
    'Danzig': [(0, 'Danzig', 'Free city under the protection of the League of Nations', 'danzig')],
    'Poland': [(0, 'Poland', None)], 'Czechoslovakia': [(0, 'Czechoslovakia', None)], 'Czech Republic': [(0, 'Czech Republic', None)], 'Slovakia': [(0, 'Slovakia', None)],
    'Austria-Hungary': [(0, 'Austria-Hungary', None)], 'Austria': [(0, 'Austria', None)], 'Hungary': [(0, 'Hungary', None)], 'Italy': [(0, 'Italy', None)],
    'Malta': [(0, 'Malta', UK), (19640921, 'Malta', None)], 'Slovenia': [(0, 'Slovenia', None)], 'Croatia': [(0, 'Croatia', None)],
    'Bosnia': [(0, 'Bosnia', 'Austria-Hungary (administered from 1878; nominally Ottoman until 1908)', 'austria')], 'Bosnia-Herzegovina': [(0, 'Bosnia-Herzegovina', None)],
    'Serbia': [(0, 'Serbia', None), (19151124, 'Serbia', 'Austria-Hungary and Bulgaria (occupation, 1915 to 1918)', 'austria'), (19181101, 'Serbia', None)],
    'Yugoslavia': [(0, 'Kingdom of Serbs, Croats and Slovenes', None), (19291003, 'Yugoslavia', None), (20030204, 'Serbia and Montenegro', None)],
    'Kosovo': [(0, 'Kosovo', None)], 'North Macedonia': [(0, 'Macedonia', None), (20190212, 'North Macedonia', None)],
    'Montenegro': [(0, 'Montenegro', None), (19160125, 'Montenegro', 'Austria-Hungary (occupation, 1916 to 1918)', 'austria'), (19181101, 'Montenegro', None)],
    'Albania': [(0, 'Albania', None)], 'Romania': [(0, 'Romania', None)], 'Bulgaria': [(0, 'Bulgaria', None)], 'Greece': [(0, 'Greece', None)],
    'Crete': [(0, 'Cretan State', 'Autonomous under the Ottoman Empire, protected by the great powers (1898 to 1913)', 'cretan state')],
    'Ottoman Empire': [(0, 'Ottoman Empire', None), (19221101, 'Turkey', None)],
    'Cyprus': [(0, 'Cyprus', 'United Kingdom (administered from 1878; nominally Ottoman until 1914)', 'britain'), (19141105, 'Cyprus', UK), (19600816, 'Cyprus', None)],
    'Russia': [(0, 'Russian Empire', None), (19171107, 'Russia', None), (19221230, 'Soviet Union', None), (19911226, 'Russia', None)],
    'South Sakhalin': [(0, 'Southern Sakhalin Island', 'Japan')], 'Tuva': [(0, 'Tannu Tuva', None)],
    'Estonia': [(0, 'Estonia', None)], 'Latvia': [(0, 'Latvia', None)], 'Lithuania': [(0, 'Lithuania', None)], 'Belarus': [(0, 'Belarus', None)], 'Ukraine': [(0, 'Ukraine', None)], 'Moldova': [(0, 'Moldova', None)],
    'Georgia': [(0, 'Georgia', None)], 'Armenia': [(0, 'Armenia', None)], 'Azerbaijan': [(0, 'Azerbaijan', None)], 'Kazakhstan': [(0, 'Kazakhstan', None)], 'Kyrgyzstan': [(0, 'Kyrgyzstan', None)],
    'Uzbekistan': [(0, 'Uzbekistan', None)], 'Tajikistan': [(0, 'Tajikistan', None)], 'Turkmenistan': [(0, 'Turkmenistan', None)],
    'Bukhara': [(0, 'Emirate of Bukhara', 'Russian Empire'), (19180303, 'Emirate of Bukhara', 'Self-ruling after the Russian Revolution; taken by the Red Army in 1920', 'emirate of bukhara')],
    'Khiva': [(0, 'Khanate of Khiva', 'Russian Empire'), (19180303, 'Khanate of Khiva', 'Self-ruling after the Russian Revolution; taken by the Red Army in 1920', 'khanate of khiva')],
    'Syria': [(0, 'Syria', FR), (19460417, 'Syria', None)], 'Lebanon': [(0, 'Lebanon', FR), (19431122, 'Lebanon', None)], 'Palestine': [(0, 'Palestine', UK)], 'Israel': [(0, 'Israel', None)],
    'West Bank': [(0, 'West Bank', 'Jordan'), (19670610, 'West Bank', 'Occupied by Israel', 'west bank')], 'Gaza': [(0, 'Gaza', 'Egypt'), (19670610, 'Gaza', 'Occupied by Israel', 'gaza')],
    'Jordan': [(0, 'Transjordan', UK), (19460525, 'Jordan', None)], 'Iraq': [(0, 'Iraq', UK), (19321003, 'Iraq', None)], 'Kuwait': [(0, 'Kuwait', UK), (19610619, 'Kuwait', None)],
    'Bahrain': [(0, 'Bahrain', UK), (19710815, 'Bahrain', None)], 'Qatar': [(0, 'Qatar', None), (19161103, 'Qatar', UK), (19710903, 'Qatar', None)],
    'United Arab Emirates': [(0, 'Trucial States', UK), (19711202, 'United Arab Emirates', None)], 'Oman': [(0, 'Oman', None)], 'Saudi Arabia': [(0, 'Saudi Arabia', None)],
    'Yemen': [(0, 'North Yemen', None), (19900522, 'Yemen', None)],
    'South Yemen': [(0, 'Aden Protectorate', UK), (19620404, 'Federation of South Arabia', UK), (19671130, 'South Yemen', None)],
    'Iran': [(0, 'Persia', None), (19350321, 'Iran', None)], 'Afghanistan': [(0, 'Afghanistan', SELF_BR, 'afghanistan'), (19190808, 'Afghanistan', None)],
    'India': [(0, 'India', UK), (19470815, 'India', None)], 'Goa': [(0, 'Portuguese India', 'Portugal')], 'Pondicherry': [(0, 'French India', FR)],
    'Pakistan': [(0, 'Pakistan', None)], 'Bangladesh': [(0, 'Bangladesh', None)],
    'Jammu and Kashmir': [(0, 'Jammu and Kashmir', 'Disputed between India and Pakistan', 'jammu and kashmir')], 'Azad Kashmir': [(0, 'Azad Kashmir', 'Disputed between India and Pakistan', 'azad kashmir')],
    'Burma': [(0, 'Burma', UK), (19480104, 'Burma', None), (19890618, 'Myanmar', None)], 'Sri Lanka': [(0, 'Ceylon', UK), (19480204, 'Ceylon', None), (19720522, 'Sri Lanka', None)],
    'Maldives': [(0, 'Maldives', UK), (19650726, 'Maldives', None)], 'Nepal': [(0, 'Nepal', None)], 'Bhutan': [(0, 'Bhutan', None), (19100108, 'Bhutan', SELF_BT, 'bhutan'), (19490808, 'Bhutan', None)],
    'China': [(0, 'China', None)], 'Tibet': [(0, 'Tibet', None)], 'Hong Kong': [(0, 'Hong Kong', UK)], 'Macau': [(0, 'Macau', 'Portugal')], 'Mongolia': [(0, 'Mongolia', None)],
    'Taiwan': [(0, 'Taiwan', 'Japan'), (19451025, 'Taiwan', None)], 'Japan': [(0, 'Japan', None)], 'Korea': [(0, 'Korea', None), (19100829, 'Korea', 'Japan')],
    'South Korea': [(0, 'Korea (US zone)', 'United States'), (19480815, 'South Korea', None)], 'North Korea': [(0, 'Korea (Soviet zone)', 'Soviet Union'), (19480909, 'North Korea', None)],
    'Thailand': [(0, 'Siam', None), (19390624, 'Thailand', None)], 'Cambodia': [(0, 'Cambodia', FR), (19531109, 'Cambodia', None)], 'Laos': [(0, 'Laos', FR), (19531022, 'Laos', None)],
    'Vietnam': [(0, 'Vietnam', FR), (19760702, 'Vietnam', None)], 'Cochinchina': [(0, 'Cochinchina', FR)], 'North Vietnam': [(0, 'North Vietnam', None)], 'South Vietnam': [(0, 'South Vietnam', None)],
    'Straits Settlements': [(0, 'Straits Settlements', UK)], 'Singapore': [(0, 'Singapore', UK), (19630916, 'Singapore', None)], 'Perak': [(0, 'Perak', UK)], 'Selangor': [(0, 'Selangor', UK)],
    'Negeri Sembilan': [(0, 'Negeri Sembilan', UK)], 'Pahang': [(0, 'Pahang Kingdom', None), (18881001, 'Pahang', UK)], 'Federated Malay States': [(0, 'Federated Malay States', UK)],
    'Unfederated Malay States': [(0, 'Unfederated Malay States', UK)], 'Malaysia': [(0, 'Malaya', UK), (19570831, 'Malaya', None), (19630916, 'Malaysia', None)],
    'North Borneo': [(0, 'North Borneo', UK)], 'Sarawak': [(0, 'Kingdom of Sarawak', None), (18880614, 'Sarawak', UK)], 'Brunei': [(0, 'Sultanate of Brunei', None), (18880917, 'Brunei', UK), (19840101, 'Brunei', None)],
    'Indonesia': [(0, 'Dutch East Indies', 'Netherlands'), (19450817, 'Indonesia', None)], 'West New Guinea': [(0, 'Dutch New Guinea', 'Netherlands'), (19621001, 'West New Guinea', 'United Nations (temporary administration)', 'west new guinea')],
    'Aceh': [(0, 'Sultanate of Aceh', None)], 'Bali': [(0, 'Balinese Kingdom', None)],
    'East Timor': [(0, 'East Timor', 'Portugal'), (19751207, 'East Timor', 'Occupied by Indonesia', 'east timor'), (19991025, 'East Timor', 'United Nations (transitional administration)', 'east timor'), (20020520, 'East Timor', None)],
    'Philippines': [(0, 'Philippines', 'Spain'), (18981210, 'Philippines', 'United States'), (19460704, 'Philippines', None)],
    'Morocco': [(0, 'Morocco', None), (19120330, 'Morocco', FR), (19560302, 'Morocco', None)], 'Spanish Morocco': [(0, 'Spanish Morocco', 'Spain')],
    'Cape Juby': [(0, 'Southern zone of Spanish Morocco', 'Spain')],
    'Western Sahara': [(0, 'Spanish Sahara', 'Spain'), (19760226, 'Western Sahara', 'Disputed: most of it held by Morocco, the rest by the Sahrawi Republic', 'western sahara')],
    'Algeria': [(0, 'Algeria', FR), (19620705, 'Algeria', None)], 'Tunisia': [(0, 'Tunisia', FR), (19560320, 'Tunisia', None)],
    'Libya': [(0, 'Libya', 'Italy'), (19430204, 'Libya', 'United Kingdom and France (military administration)', 'britain'), (19511224, 'Libya', None)],
    'Egypt': [(0, 'Egypt', 'United Kingdom (occupied from 1882; nominally Ottoman until 1914)', 'britain'), (19220228, 'Egypt', None)],
    'Sudan': [(0, 'Anglo-Egyptian Sudan', 'United Kingdom and Egypt (condominium)', 'britain'), (19560101, 'Sudan', None)], 'Darfur': [(0, 'Sultanate of Darfur', None)], 'South Sudan': [(0, 'South Sudan', None)],
    'Mauritania': [(0, 'Mauritania', FR), (19601128, 'Mauritania', None)], 'Senegal': [(0, 'Senegal', FR), (19600820, 'Senegal', None)], 'Mali Federation': [(0, 'Mali Federation', None)],
    'Mali': [(0, 'French Sudan', FR), (19600820, 'Mali', None)], 'Gambia': [(0, 'Gambia', UK), (19650218, 'Gambia', None)], 'Guinea': [(0, 'French Guinea', FR), (19581002, 'Guinea', None)],
    'Guinea-Bissau': [(0, 'Portuguese Guinea', 'Portugal'), (19740910, 'Guinea-Bissau', None)], 'Sierra Leone': [(0, 'Sierra Leone', UK), (19610427, 'Sierra Leone', None)], 'Liberia': [(0, 'Liberia', None)],
    'Ivory Coast': [(0, 'Ivory Coast', FR), (19600807, 'Ivory Coast', None), (19851001, "Côte d'Ivoire", None)], 'Cape Verde': [(0, 'Cape Verde', 'Portugal'), (19750705, 'Cape Verde', None)],
    'Sao Tome': [(0, 'São Tomé and Príncipe', 'Portugal'), (19750712, 'São Tomé and Príncipe', None)],
    'Burkina Faso': [(0, 'Upper Volta', FR), (19600805, 'Upper Volta', None), (19840804, 'Burkina Faso', None)], 'Niger': [(0, 'Niger', FR), (19600803, 'Niger', None)],
    'Ghana': [(0, 'Gold Coast', UK), (19570306, 'Ghana', None)], 'British Togoland': [(0, 'British Togoland', UK)],
    'German Togoland': [(0, 'German Togoland', 'German Empire'), (19140826, 'German Togoland', 'United Kingdom and France (occupation)', 'britain')],
    'Togo': [(0, 'French Togoland', FR), (19600427, 'Togo', None)], 'Benin': [(0, 'Dahomey', FR), (19600801, 'Dahomey', None), (19751130, 'Benin', None)],
    'Lagos': [(0, 'Lagos', UK)], 'Oil Rivers Protectorate': [(0, 'Oil Rivers Protectorate', UK), (18930513, 'Niger Coast Protectorate', UK)], 'Royal Niger Company': [(0, 'Royal Niger Company', UK)],
    'Southern Nigeria': [(0, 'Southern Nigeria', UK)], 'Northern Nigeria': [(0, 'Northern Nigeria', UK)], 'Nigeria': [(0, 'Nigeria', UK), (19601001, 'Nigeria', None)],
    'British Cameroons': [(0, 'British Cameroons', UK)], 'Kamerun': [(0, 'Kamerun', 'German Empire'), (19160301, 'Kamerun', 'France and United Kingdom (occupation)', 'france')],
    'Cameroon': [(0, 'French Cameroons', FR), (19600101, 'Cameroon', None)], 'Gabon': [(0, 'Gabon', FR), (19600817, 'Gabon', None)],
    'Congo': [(0, 'French Congo', FR), (19031229, 'Middle Congo', FR), (19600815, 'Congo (Brazzaville)', None)],
    'Central African Republic': [(0, 'Ubangi-Shari', FR), (19581201, 'Central African Republic', FR), (19600813, 'Central African Republic', None)], 'Chad': [(0, 'Chad', FR), (19600811, 'Chad', None)],
    'Equatorial Guinea': [(0, 'Spanish Guinea', 'Spain'), (19681012, 'Equatorial Guinea', None)],
    'DR Congo': [(0, 'Congo Free State', 'Leopold II of Belgium (Congo Free State)', 'belgium'), (19081115, 'Belgian Congo', 'Belgium'), (19600630, 'Congo (Léopoldville)', None), (19711027, 'Zaire', None), (19970517, 'DR Congo', None)],
    'Rwanda-Urundi': [(0, 'Rwanda-Urundi', 'Belgium')], 'Rwanda': [(0, 'Rwanda', None)], 'Burundi': [(0, 'Burundi', None)],
    'Eritrea': [(0, 'Eritrea', 'Italy'), (19410405, 'Eritrea', 'United Kingdom (military administration)', 'britain'), (19520915, 'Eritrea', None)], 'Ethiopia': [(0, 'Ethiopia', None)],
    'Djibouti': [(0, 'French Somaliland', FR), (19670705, 'Afars and Issas', FR), (19770627, 'Djibouti', None)], 'British Somaliland': [(0, 'British Somaliland', UK), (19600626, 'State of Somaliland', None)],
    'Italian Somaliland': [(0, 'Italian Somaliland', 'Italy'), (19410225, 'Italian Somaliland', 'United Kingdom (military administration)', 'britain'), (19500401, 'Italian Somaliland', 'Italy (United Nations trust territory)', 'italy')],
    'Somalia': [(0, 'Somalia', None)], 'Kenya': [(0, 'British East Africa', UK), (19200723, 'Kenya', UK), (19631212, 'Kenya', None)], 'Uganda': [(0, 'Uganda', UK), (19621009, 'Uganda', None)],
    'German East Africa': [(0, 'German East Africa', 'German Empire')], 'Tanzania': [(0, 'Tanganyika', UK), (19611209, 'Tanganyika', None), (19640426, 'Tanzania', None)],
    'Zanzibar': [(0, 'Sultanate of Zanzibar', None), (18900701, 'Zanzibar', UK), (19631210, 'Zanzibar', None)],
    'Angola': [(0, 'Angola', 'Portugal'), (19751111, 'Angola', None)], 'Mozambique': [(0, 'Mozambique', 'Portugal'), (19750625, 'Mozambique', None)],
    'Madagascar': [(0, 'Madagascar', None), (18960806, 'Madagascar', FR), (19600626, 'Madagascar', None)], 'Comoros': [(0, 'Comoros', FR), (19750706, 'Comoros', None)], 'Mayotte': [(0, 'Mayotte', FR)],
    'Mauritius': [(0, 'Mauritius', UK), (19680312, 'Mauritius', None)], 'Seychelles': [(0, 'Seychelles', UK), (19760629, 'Seychelles', None)], 'Reunion': [(0, 'Réunion', FR)], 'Saint Helena': [(0, 'Saint Helena', UK)],
    'Northeastern Rhodesia': [(0, 'Northeastern Rhodesia', UK)], 'Northwestern Rhodesia': [(0, 'Northwestern Rhodesia', UK)], 'Zambia': [(0, 'Northern Rhodesia', UK), (19641024, 'Zambia', None)],
    'Federation of Rhodesia and Nyasaland': [(0, 'Federation of Rhodesia and Nyasaland', UK)],
    'Zimbabwe': [(0, 'Southern Rhodesia', UK), (19651111, 'Rhodesia', None), (19800418, 'Zimbabwe', None)], 'Malawi': [(0, 'Nyasaland', UK), (19640706, 'Malawi', None)],
    'Namibia': [(0, 'German South West Africa', 'German Empire'), (19150709, 'South West Africa', 'South Africa'), (19900321, 'Namibia', None)],
    'Botswana': [(0, 'Bechuanaland', UK), (19660930, 'Botswana', None)], 'Lesotho': [(0, 'Basutoland', UK), (19661004, 'Lesotho', None)],
    'Eswatini': [(0, 'Swaziland', None), (18950219, 'Swaziland', 'Transvaal'), (19020531, 'Swaziland', UK), (19680906, 'Swaziland', None), (20180419, 'Eswatini', None)],
    'Nieuwe Republiek': [(0, 'Nieuwe Republiek', None)],
    'Zululand': [(0, 'Zululand', None), (18870509, 'Zululand', UK)], 'Natal': [(0, 'Natal', UK)], 'Orange Free State': [(0, 'Orange Free State', None), (19020531, 'Orange River Colony', UK)],
    'Transvaal': [(0, 'Transvaal', None), (19020531, 'Transvaal', UK)], 'British Bechuanaland': [(0, 'British Bechuanaland', UK)], 'Cape Colony': [(0, 'Cape Colony', UK)], 'South Africa': [(0, 'South Africa', None)],
    'United States': [(0, 'United States of America', None)], 'Alaska': [(0, 'Alaska', 'United States')],
    'Hawaii': [(0, 'Kingdom of Hawaiʻi', None), (18930117, 'Provisional Government of Hawaii', None, 'republic of hawaii'), (18940704, 'Republic of Hawaii', None), (18980812, 'Hawaii', 'United States')],
    'Canada': [(0, 'Canada', None)], 'Newfoundland': [(0, 'Newfoundland', UK)], 'Bermuda': [(0, 'Bermuda', UK)], 'Mexico': [(0, 'Mexico', None)], 'Guatemala': [(0, 'Guatemala', None)],
    'Belize': [(0, 'British Honduras', UK), (19730601, 'Belize', UK), (19810921, 'Belize', None)], 'Honduras': [(0, 'Honduras', None)], 'El Salvador': [(0, 'El Salvador', None)], 'Nicaragua': [(0, 'Nicaragua', None)],
    'Costa Rica': [(0, 'Costa Rica', None)], 'Panama': [(0, 'Panama', None)], 'Cuba': [(0, 'Cuba', 'Spain'), (18981210, 'Cuba', 'United States'), (19020520, 'Cuba', None)],
    'Haiti': [(0, 'Haiti', None), (19150728, 'Haiti', 'United States (occupation, 1915 to 1934)', 'usa'), (19340815, 'Haiti', None)], 'Dominican Republic': [(0, 'Dominican Republic', None)],
    'Jamaica': [(0, 'Jamaica', UK), (19620806, 'Jamaica', None)], 'Puerto Rico': [(0, 'Puerto Rico', 'Spain'), (18981210, 'Puerto Rico', 'United States')], 'Bahamas': [(0, 'Bahamas', UK), (19730710, 'Bahamas', None)],
    'Turks and Caicos': [(0, 'Turks and Caicos Islands', UK)], 'Cayman Islands': [(0, 'Cayman Islands', UK)], 'Virgin Islands': [(0, 'Danish West Indies', 'Denmark'), (19170331, 'United States Virgin Islands', 'United States')],
    'British Virgin Islands': [(0, 'British Virgin Islands', UK)], 'Anguilla': [(0, 'Anguilla', UK)], 'Montserrat': [(0, 'Montserrat', UK)],
    'Saint Kitts and Nevis': [(0, 'Saint Kitts and Nevis', UK), (19830919, 'Saint Kitts and Nevis', None)], 'Antigua and Barbuda': [(0, 'Antigua and Barbuda', UK), (19811101, 'Antigua and Barbuda', None)],
    'Dominica': [(0, 'Dominica', UK), (19781103, 'Dominica', None)], 'Saint Lucia': [(0, 'Saint Lucia', UK), (19790222, 'Saint Lucia', None)], 'Saint Vincent': [(0, 'Saint Vincent and the Grenadines', UK), (19791027, 'Saint Vincent and the Grenadines', None)],
    'Grenada': [(0, 'Grenada', UK), (19740207, 'Grenada', None)], 'Barbados': [(0, 'Barbados', UK), (19661130, 'Barbados', None)], 'Trinidad and Tobago': [(0, 'Trinidad and Tobago', UK), (19620831, 'Trinidad and Tobago', None)],
    'Dutch Antilles': [(0, 'Curaçao and Dependencies', 'Netherlands'), (19541215, 'Netherlands Antilles', 'Netherlands'), (20101010, 'Curaçao', 'Netherlands')], 'Aruba': [(0, 'Aruba', 'Netherlands')],
    'Guadeloupe': [(0, 'Guadeloupe', FR)], 'Martinique': [(0, 'Martinique', FR)], 'French Guiana': [(0, 'French Guiana', FR)],
    'Colombia': [(0, 'Colombia', None)], 'Venezuela': [(0, 'Venezuela', None)], 'Guyana': [(0, 'British Guiana', UK), (19660526, 'Guyana', None)], 'Suriname': [(0, 'Surinam', 'Netherlands'), (19751125, 'Suriname', None)],
    'Ecuador': [(0, 'Ecuador', None)], 'Peru': [(0, 'Peru', None)], 'Bolivia': [(0, 'Bolivia', None)], 'Brazil': [(0, 'Brazil', None)], 'Paraguay': [(0, 'Paraguay', None)], 'Chile': [(0, 'Chile', None)],
    'Argentina': [(0, 'Argentina', None)], 'Uruguay': [(0, 'Uruguay', None)], 'Falkland Islands': [(0, 'Falkland Islands', UK)],
    'New South Wales': [(0, 'New South Wales', UK)], 'Victoria': [(0, 'Victoria', UK)], 'Queensland': [(0, 'Queensland', UK)], 'Tasmania': [(0, 'Tasmania', UK)], 'Western Australia': [(0, 'Western Australia', UK)],
    'South Australia': [(0, 'South Australia', UK)], 'Australia': [(0, 'Australia', None)], 'New Zealand': [(0, 'New Zealand', UK), (19070926, 'New Zealand', None)],
    'Papua': [(0, 'British New Guinea', UK), (19060901, 'Papua', 'Australia')], 'New Guinea': [(0, 'German New Guinea', 'German Empire'), (19140917, 'New Guinea', 'Australia')],
    'Papua New Guinea': [(0, 'Papua New Guinea', 'Australia'), (19750916, 'Papua New Guinea', None)], 'German Solomon Islands': [(0, 'German Solomon Islands', 'German Empire')],
    'Solomon Islands': [(0, 'Solomon Islands', UK), (19780707, 'Solomon Islands', None)], 'New Caledonia': [(0, 'New Caledonia', FR)],
    'Vanuatu': [(0, 'New Hebrides', 'United Kingdom and France (joint rule)', 'britain'), (19800730, 'Vanuatu', None)], 'Fiji': [(0, 'Fiji', UK), (19701010, 'Fiji', None)], 'French Polynesia': [(0, 'French Polynesia', FR)],
    'Tonga': [(0, 'Tonga', None), (19000518, 'Tonga', UK), (19700604, 'Tonga', None)],
    'Samoa': [(0, 'Samoa', None), (19000301, 'German Samoa', 'German Empire'), (19140829, 'Western Samoa', 'New Zealand'), (19620101, 'Samoa', None)], 'American Samoa': [(0, 'American Samoa', 'United States')],
    'Kiribati': [(0, 'Gilbert and Ellice Islands', UK), (19760101, 'Gilbert Islands', UK), (19790712, 'Kiribati', None)], 'Tuvalu': [(0, 'Tuvalu', UK), (19781001, 'Tuvalu', None)],
    'Nauru': [(0, 'Nauru', 'German Empire'), (19141106, 'Nauru', 'Australia'), (19680131, 'Nauru', None)],
    'Marshall Islands': [(0, 'Marshall Islands', 'German Empire'), (19140929, 'Marshall Islands', 'Japan'), (19440206, 'Marshall Islands', TRUST, 'usa'), (19861021, 'Marshall Islands', None)],
    'Spanish East Indies': [(0, 'Caroline and Mariana Islands', 'Spain')],
    'South Seas': [(0, 'Caroline and Mariana Islands', 'German Empire'), (19141021, 'South Seas Mandate', 'Japan'), (19440715, 'Trust Territory of the Pacific Islands', TRUST, 'usa')],
    'Micronesia': [(0, 'Micronesia', None)], 'Palau': [(0, 'Palau', None)], 'Northern Mariana Islands': [(0, 'Northern Mariana Islands', 'United States')], 'Guam': [(0, 'Guam', 'United States')],
    'Cook Islands': [(0, 'Cook Islands', None), (18881027, 'Cook Islands', UK), (19010611, 'Cook Islands', 'New Zealand')], 'Niue': [(0, 'Niue', 'New Zealand')],
}

# Arabia before the Kingdom of Saudi Arabia (1932): the land of today's kingdom is shared out each year as Cliopatria
# draws its states then. Cliopatria name: (name shown, or names by first year; colour key or None; unit it joins or None)
ARABIA = {
    'Ottoman Empire': (None, None, 'Ottoman Empire'),
    'Emirate of Nejd': (((1880, 'Emirate of Nejd'), (1891, 'Emirate of Jabal Shammar')), None, None), 'Emirate of Jabal Shammar': ('Emirate of Jabal Shammar', None, None),
    'Third Saudi State': (((1902, 'Emirate of Riyadh'), (1922, 'Sultanate of Nejd')), 'saudi arabia', None),
    'Kingdom of Hejaz': ('Kingdom of Hejaz', None, None), 'Emirate of Asir': ('Emirate of Asir', None, None),
    'Kingdom of Hejaz and Nejd': ('Kingdom of Hejaz and Nejd', 'saudi arabia', None),
}
