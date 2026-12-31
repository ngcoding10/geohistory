"""Spanish by rule for the sentences of data/ that follow a fixed pattern (concerts, births and deaths of MusicBrainz,
"Recorded in the <annals>", ...). The names, titles and quotations inside them stay exactly as they are, which the
translation model does not manage. rule(sentence) gives the Spanish, or None when no pattern fits.
Used by tools/translate_es.py before the model."""
import re

MONTHS = dict(zip('January February March April May June July August September October November December'.split(),
                  'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()))
MON = '|'.join(MONTHS)
ONES = 'first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth'.split()
ORD = {w: i + 1 for i, w in enumerate(ONES)}
for i, t in enumerate(('twent', 'thirt', 'fort', 'fift', 'sixt', 'sevent')):
    ORD[t + 'ieth'] = 20 + 10 * i
    ORD.update({f'{t}y-{w}': 20 + 10 * i + n + 1 for n, w in enumerate(ONES[:9])})
ORDS = '|'.join(sorted(ORD, key=len, reverse=True)) + r'|\d+(?:st|nd|rd|th)'
num = lambda w: ORD[w] if w in ORD else int(re.match(r'\d+', w)[0])
MES = [None, 'primer', 'segundo', 'tercer', 'cuarto', 'quinto', 'sexto', 'séptimo', 'octavo', 'noveno', 'décimo', 'undécimo', 'duodécimo']


def roman(n):
    out = ''
    for v, r in ((10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')):
        out += r * (n // v)
        n %= v
    return out


dots = lambda n: re.sub(r'(?<=\d),(?=\d{3})', '.', n)
of = lambda x: ('de ' + x)
D = rf'(?:\d{{1,2}} (?:{MON}) \d{{1,4}}|(?:{MON}) \d{{1,4}}|\d{{3,4}})'


def date(d, art=True):
    """'4 January 1997' -> 'el 4 de enero de 1997'; 'May 1997' -> 'en mayo de 1997'; '1997' -> 'en 1997'."""
    p = d.split()
    if len(p) == 3:
        return ('el ' if art else '') + f'{p[0]} de {MONTHS[p[1]]} de {p[2]}'
    return ('en ' if art else '') + (f'{MONTHS[p[0]]} de {p[1]}' if len(p) == 2 else p[0])


def names(s):
    """A list of names: 'A, B and C' -> 'A, B y C'; '... and 4 more' -> '... y 4 más'."""
    s = re.sub(r' and (\d+) (?:more|others)$', r' y \1 más', s)
    if ' más' in s[-5:]:
        return s
    m = re.search(r', [^,]+ and ([^,]+)$', s)
    return s[:m.start(1) - 5] + ' ' + ('e ' if re.match(r'[IÍ]|Hi', m[1]) else 'y ') + m[1] if m else s


def two(s):
    """names(), and also 'A and B' (only where it is a list for certain: a duo's own name can hold "and")."""
    return re.sub(r' and ', ' y ', s) if ',' not in s and s.count(' and ') == 1 else names(s)


# places whose Spanish name differs, for the "in <place>" of a rule
PLACES = {'London': 'Londres', 'Rome': 'Roma', 'New York City': 'Nueva York', 'New York': 'Nueva York', 'Saint Petersburg': 'San Petersburgo', 'St. Petersburg': 'San Petersburgo',
          'Moscow': 'Moscú', 'Vienna': 'Viena', 'Venice': 'Venecia', 'Florence': 'Florencia', 'Milan': 'Milán', 'Naples': 'Nápoles', 'Paris': 'París', 'Berlin': 'Berlín', 'Munich': 'Múnich',
          'Cologne': 'Colonia', 'Hamburg': 'Hamburgo', 'Prague': 'Praga', 'Warsaw': 'Varsovia', 'Copenhagen': 'Copenhague', 'Stockholm': 'Estocolmo', 'Athens': 'Atenas', 'Istanbul': 'Estambul',
          'Geneva': 'Ginebra', 'Zürich': 'Zúrich', 'Basel': 'Basilea', 'Antwerp': 'Amberes', 'Brussels': 'Bruselas', 'Ghent': 'Gante', 'Bruges': 'Brujas', 'The Hague': 'La Haya', 'Lisbon': 'Lisboa',
          'Seville': 'Sevilla', 'Turin': 'Turín', 'Genoa': 'Génova', 'Bologna': 'Bolonia', 'Edinburgh': 'Edimburgo', 'Dresden': 'Dresde', 'Nuremberg': 'Núremberg', 'Leipzig': 'Leipzig',
          'Philadelphia': 'Filadelfia', 'Tokyo': 'Tokio', 'Beijing': 'Pekín', 'Seoul': 'Seúl', 'Havana': 'La Habana', 'Mexico City': 'Ciudad de México', 'Tbilisi': 'Tiflis', 'Ho Chi Minh City': 'Ciudad Ho Chi Minh',
          'England': 'Inglaterra', 'Scotland': 'Escocia', 'Wales': 'Gales', 'Ireland': 'Irlanda', 'Germany': 'Alemania', 'France': 'Francia', 'Spain': 'España', 'Italy': 'Italia', 'Belgium': 'Bélgica',
          'Netherlands': 'Países Bajos', 'Russia': 'Rusia', 'Ukraine': 'Ucrania', 'Poland': 'Polonia', 'Japan': 'Japón', 'South Korea': 'Corea del Sur', 'Czechia': 'Chequia', 'Czech Republic': 'República Checa',
          'Switzerland': 'Suiza', 'Sweden': 'Suecia', 'Norway': 'Noruega', 'Denmark': 'Dinamarca', 'Finland': 'Finlandia', 'Hungary': 'Hungría', 'Greece': 'Grecia', 'Turkey': 'Turquía', 'Croatia': 'Croacia',
          'United States': 'Estados Unidos', 'USA': 'Estados Unidos', 'United Kingdom': 'Reino Unido', 'Brazil': 'Brasil', 'Mexico': 'México', 'Canada': 'Canadá', 'Lithuania': 'Lituania', 'Latvia': 'Letonia',
          'Belarus': 'Bielorrusia', 'Romania': 'Rumanía', 'Slovakia': 'Eslovaquia', 'Slovenia': 'Eslovenia', 'Egypt': 'Egipto', 'Iran': 'Irán', 'Iraq': 'Irak', 'Syria': 'Siria', 'Sudan': 'Sudán', 'South Sudan': 'Sudán del Sur',
          'Afghanistan': 'Afganistán', 'Philippines': 'Filipinas', 'Kazakstan': 'Kazajistán', 'Kazakhstan': 'Kazajistán', 'Uzbekistan': 'Uzbekistán', 'Azerbaijan': 'Azerbaiyán',
          'California': 'California', 'Pennsylvania': 'Pensilvania', 'Louisiana': 'Luisiana', 'North Carolina': 'Carolina del Norte', 'South Carolina': 'Carolina del Sur', 'North Dakota': 'Dakota del Norte',
          'South Dakota': 'Dakota del Sur', 'West Virginia': 'Virginia Occidental', 'Mississippi': 'Misisipi', 'Missouri': 'Misuri', 'Hawaii': 'Hawái', 'New Mexico': 'Nuevo México', 'Texas': 'Texas'}


def place(s):
    out = []
    for x in s.split(', '):
        m = re.fullmatch(r'(.+) (province|Province|governorate|state|region|county)', x)
        out.append(f'{dict(province="provincia", governorate="gobernación", state="estado", region="región", county="condado")[m[2].lower()]} de {m[1]}' if m else PLACES.get(x, x))
    return ', '.join(out)


# ---- the heads of "Recorded in the ...": an ordered list of replacements; what is left in English refuses the rule
BOOKS = {'the Song History': 'la Historia de Song', 'the Yuan History': 'la Historia de Yuan', 'the New Tang History': 'la Nueva historia de Tang',
         'the History of Jin': 'la Historia de Jin', 'the Old History of the Five Dynasties': 'la Antigua historia de las Cinco Dinastías',
         'the Spring and Autumn Annals': 'los Anales de primavera y otoño', 'the Shiji': 'el Shiji', 'the Goryeo-sa': 'el Goryeo-sa', 'the Samguk sagi': 'el Samguk sagi',
         'the Complete Annals of Đại Việt': 'los Anales completos de Đại Việt', 'the Đại Nam thực lục': 'el Đại Nam thực lục', 'the Shoku Nihongi': 'el Shoku Nihongi',
         'the Kyūyō': 'el Kyūyō', 'the Sandai Jitsuroku': 'el Sandai Jitsuroku', 'the Nihon Kōki': 'el Nihon Kōki', 'the Shoku Nihon Kōki': 'el Shoku Nihon Kōki',
         'the Montoku Jitsuroku': 'el Montoku Jitsuroku', 'the Book of the Later Han': 'el Libro de los Han posteriores', 'the Burmese royal chronicle': 'la crónica real birmana'}
THINGS = {'earthquakes': 'los terremotos', 'landslides': 'los desprendimientos de tierra', 'winds': 'los vientos', 'great winds': 'los grandes vientos', 'crop pests': 'las plagas de los cultivos',
          'floods': 'las inundaciones', 'hail': 'el granizo', 'famines': 'las hambrunas', 'locusts': 'las langostas', 'droughts': 'las sequías', 'fires': 'los incendios',
          'earth disturbed': 'la tierra alterada', 'storms': 'las tormentas', 'cold': 'el frío', 'frost': 'la helada', 'frosts': 'las heladas', 'constant rains': 'las lluvias constantes',
          'long rains': 'las lluvias largas', 'trees': 'los árboles', 'epidemics': 'las epidemias', 'failed harvests': 'las malas cosechas', 'insects': 'los insectos', 'falls of mountains': 'los derrumbes de montañas', 'snow': 'la nieve',
          'thunder': 'los truenos', 'fog': 'la niebla'}
SEAS = {'spring': 'primavera', 'summer': 'verano', 'autumn': 'otoño', 'winter': 'invierno'}


def things(s):
    parts = re.split(r', (?:and )?(?:the )?| and (?:the )?', re.sub(r'^the ', '', s))
    if not all(p in THINGS for p in parts):
        return None
    es = [THINGS[p] for p in parts]
    return es[0] if len(es) == 1 else ', '.join(es[:-1]) + ' y ' + es[-1]


def recorded(s):
    masks = []

    def hide(m):
        masks.append(m[0])
        return f'\x01{len(masks) - 1}\x02'
    # quotations, then brackets, then anything in Chinese characters
    t = re.sub(r'「.*」|“.*”', hide, s, flags=re.S)
    t = re.sub(r' the draft\)', ' borrador)', t)
    t = re.sub(r'\([^()]*\)', hide, t)
    t = re.sub(r'[㐀-鿿豈-﫿][^A-Za-z\x01]*', hide, t)
    m = re.match(r'Recorded in (.*?)(?=[ ,:]*(?:\x01|, |: |$))', t)
    b = m[1]
    k = re.fullmatch(r'the (Veritable|Daily) Records of (King )?(.+)', b)
    if k:
        es = f'los Anales verídicos del rey {k[3]}' if k[1] == 'Veritable' else f'los Diarios de {k[3]}'
    elif b in BOOKS:
        es = BOOKS[b]
    elif re.fullmatch(r'the Book of (Jin|Wei|Sui|Song|Han|Southern Qi|Tang)', b):
        es = 'el Libro de ' + b[12:].replace('Southern Qi', 'Qi del Sur')
    else:
        return None
    r = t[m.end():]
    bad = []

    def th(mm):
        x = things(mm[2])
        if x is None:
            bad.append(mm[0])
            return mm[0]
        return {'in its list of': 'en su lista de', 'under': 'en el apartado de', 'among': 'entre'}[mm[1]] + ' ' + x + mm[3]
    N = f'({ORDS})'
    for a, z in [
            (r'\b(in its list of|under|among) ((?:the )?[a-z][a-z ,]*?)( \x01|:|$)', th),
            (r'the treatise of the Five Elements', 'el tratado de los Cinco Elementos'), (r'the treatise of omens', 'el tratado de los presagios'),
            (r'Table of the Six States', 'Tabla de los Seis Estados'), (r'Table of the Twelve Feudal Lords', 'Tabla de los Doce Señores feudales'),
            (r'in the column of', 'en la columna de'), (r'(\d+) BC\b', r'\1 a. C.'),
            (r'the chronicle of the Ryukyu kingdom', 'la crónica del reino de Ryukyu'),
            (r'the veritable records of the Nguyễn, the early annals', 'los anales verídicos de los Nguyễn, los anales primeros'),
            (rf'the veritable records of the Nguyễn, the principal annals, {N} reign', lambda x: f'los anales verídicos de los Nguyễn, los anales principales, {num(x[1])}.º reinado'),
            (r'the basic annals', 'los anales básicos'), (r'the continued annals', 'los anales continuados'),
            (r'the biography of ([A-Z]\w*)', r'la biografía de \1'), (r'the annals of King', 'los anales del rey'), (r'the annals of', 'los anales de'), (r'\bannals of', 'anales de'),
            (r'the year of (?:his|her) accession', 'el año de su ascenso al trono'),
            (rf'the {N} year of (?:his|her) reign', lambda x: f'el año {num(x[1])} de su reinado'), (r'(?:the )?year (\d+) of (?:his|her) reign', r'el año \1 de su reinado'),
            (r'(?:his|her) year (\d+)', r'su año \1'), (rf'(?:the )?\b{N} year of (King|Queen|Duke|Emperor) ', lambda x: f'el año {num(x[1])} {dict(King="del rey", Queen="de la reina", Duke="del duque", Emperor="del emperador")[x[2]]} '),
            (r'(?:the )?year (\d+) of (King|Queen|Duke|Emperor) ', lambda x: f'el año {x[1]} {dict(King="del rey", Queen="de la reina", Duke="del duque", Emperor="del emperador")[x[2]]} '),
            (rf'(?:the )?\b{N} year of ', lambda x: f'el año {num(x[1])} de '), (r'(?:the )?year (\d+) of ', r'el año \1 de '),
            (r'(vol\. \d+): told in ', r'\1: contado en '), (r'(?:the )?intercalary month', 'el mes intercalar'), (rf'the intercalary {N} month', lambda x: f'el {MES[num(x[1])]} mes intercalar'), (rf'(?:the )?\b{N} month\b', lambda x: f'el {MES[num(x[1])]} mes'),
            (rf'(?:the )?\b{N} day\b', lambda x: f'el día {num(x[1])}'), (r'\bday (\d+)', r'el día \1'),
            (r'\b(?:in )?(?:the )?(spring|summer|autumn|winter)\b', lambda x: 'en ' + SEAS[x[1]]),
            (r'\bof the (Later|Former|Southern|Northern|Eastern|Western) ([A-Z]\w+)', lambda x: f'de los {x[2]} ' + dict(Later='posteriores', Former='anteriores', Southern='del Sur', Northern='del Norte', Eastern='orientales', Western='occidentales')[x[1]]),
            (r'\bof the ([A-Z]\w+)', r'de los \1'), (r'\bof\b', 'de')]:
        r = re.sub(a, z, r)
    if bad or re.search(r"\b(the|of|and|under|among|in|year|month|day|his|her|with|from|to|at|by|reign|King|Queen|Duke)\b", re.sub(r'\ben\b', '', r)):
        return None
    out = 'Registrado en ' + es + r
    for i in reversed(range(len(masks))):
        out = out.replace(f'\x01{i}\x02', masks[i])
    return out


# ---- whole sentences
RULES = [
    (r'Concert: (.+) at (.+)', lambda m: f'Concierto: {names(m[1])} en {m[2]}'),
    (rf'(.+) performed at (.+) on ({D})(?: \((["“].+["”])\))?\.', lambda m: f'Actuación de {names(m[1])} en {m[2]} {date(m[3])}' + (f' ({m[4]})' if m[4] else '') + '.'),
    (r'(Performers|Members it names): (.+)\.', lambda m: ('Intérpretes: ' if m[1] == 'Performers' else 'Miembros que nombra: ') + two(m[2]) + '.'),
    (r'MusicBrainz lists (?:him|her|them) as a member of (.+)\.', lambda m: f'Según MusicBrainz, es miembro de {two(m[1])}.'),
    (rf'(.+), a festival held at (.+), ({D})(?: to ({D}))?\.', lambda m: f'{m[1]}, festival celebrado en {m[2]}, ' + (f'del {date(m[3], False)} al {date(m[4], False)}.' if m[4] and len(m[3].split()) == len(m[4].split()) == 3 else None if m[4] else f'{date(m[3], False)}.')),
    (rf'(.+), a venue in (.+): MusicBrainz dates its start to ({D})\.', lambda m: f'{m[1]}, recinto de {place(m[2])}: MusicBrainz fecha su comienzo {date(m[3])}.'),
    (rf'([^()]+(?: \([^()]*[^\x00-ɏ][^()]*\))?) (was born|died) in ([^()]+?) (?:in|on) ({D})(, according to MusicBrainz)?(?:; (died|born) in (\d+))?\.',
     lambda m: f'{m[1]} {"nació" if m[2] != "died" else "murió"} en {place(m[3])} {date(m[4])}{", según MusicBrainz" if m[5] else ""}' + (f'; {"murió" if m[6] == "died" else "nació"} en {m[7]}' if m[6] else '') + '.'),
    (r'(.+), (?:a|an) [\w -]+ artist with (\d+) objects? in The Metropolitan Museum of Art\'s open data, (was born|died) in (.+) in (\d+) \((born|died) in (\d+)\), according to the Museum\'s record of the maker\.',
     lambda m: f'{m[1]}, artista con {m[2]} {"objeto" if m[2] == "1" else "objetos"} en los datos abiertos del Museo Metropolitano de Arte, {"murió" if m[3] == "died" else "nació"} en {place(m[4])} en {m[5]} ({"murió" if m[6] == "died" else "nació"} en {m[7]}), según la ficha del autor en el museo.'),
    (r'(.+) (?:is a county (?:located )?in|is a county of) the U\.S\. state of (.+)\.', lambda m: f'{m[1]} es un condado del estado estadounidense de {PLACES.get(m[2], m[2])}.'),
    (rf'(.+) was launched from (.+) on ({D}) \(UTC\), carrying (.+); it reached orbit\.', lambda m: f'{m[1]} fue lanzado desde {place(m[2])} {date(m[3])} (UTC) con {names(m[4])} a bordo; alcanzó la órbita.'),
    (r'(.+) had ([\d,]+) people in (\d+), the (\d+)(?:st|nd|rd|th) largest of the places in the compilation that year; in (\d+) it had ([\d,]+)\.',
     lambda m: f'{m[1]} tenía {dots(m[2])} habitantes en {m[3]}, el {m[4]}.º lugar más poblado de la recopilación de ese año; en {m[5]} tenía {dots(m[6])}.'),
    (r'(.+) played (\d+) matches in the (.+) season of the (first|second|third|fourth|fifth) division of the English league: (\d+) wins?, (\d+) draws? and (\d+) loss(?:es)?, with (\d+) goals scored and (\d+) conceded, as counted from the season\'s results file\.',
     lambda m: f'{m[1]} jugó {m[2]} partidos en la temporada {m[3]} de la {dict(first="primera", second="segunda", third="tercera", fourth="cuarta", fifth="quinta")[m[4]]} división de la liga inglesa: {m[5]} victorias, {m[6]} empates y {m[7]} derrotas, con {m[8]} goles a favor y {m[9]} en contra, según el archivo de resultados de la temporada.'),
    (rf'An earthquake of magnitude ([\d.]+), (\d+) km deep, on ({D}) \(UTC\)\.', lambda m: f'Terremoto de magnitud {m[1].replace(".", ",")}, a {m[2]} km de profundidad, {date(m[3])} (UTC).'),
    (r'(.+) becomes lord of the (.+) Domain', lambda m: f'{m[1]} se convierte en señor del dominio de {m[2]}'),
    (r'(.+) first mentioned in writing', lambda m: f'Primera mención escrita de {m[1]}'),
    (rf'(.+) published the paper (“.+”) in (.+) \(({D})\)\.', lambda m: f'{names(re.sub(r" and others$", " y otros", m[1]))} publicaron el artículo {m[2]} en {m[3]} ({date(m[4], False)}).'),
    (r'(.+) is a ward of (.+), Vietnam\.', lambda m: f'{m[1]} es un distrito urbano (phường) de {place(m[2])}, Vietnam.'),
    (r'(.+) is a commune in (.+) province, Vietnam\.', lambda m: f'{m[1]} es una comuna de la provincia de {m[2]}, Vietnam.'),
    (rf'(\d+) (women\'s )?(Twenty20 internationals|one-day internationals|Test matches) of the (.+) were played at (.+), from ({D}) to ({D})\.',
     lambda m: f'Entre {date(m[6]).replace("en ", "")} y {date(m[7]).replace("en ", "")} se jugaron en {m[5]} {m[1]} partidos internacionales {"femeninos " if m[2] else ""}{ {"T": "Twenty20", "o": "de un día", "e": "Test"}["e" if m[3][:4] == "Test" else m[3][0]]} de {m[4]}.'),
    (rf'The Uppsala Conflict Data Program records fighting between (.+) and (.+) at (.+), on ({D})\.', lambda m: f'El Uppsala Conflict Data Program registra combates entre {re.sub("^the Government of (.+)", lambda x: "el Gobierno de " + place(x[1]), m[1])} y {m[2]} en {place(re.sub(" town\\b", "", re.sub("^or near ", "", m[3])))}{" o cerca de allí" if m[3][:8] == "or near " else ""}, {date(m[4])}.'),
    (rf'OpenAlex counted (\d+) citations? of it in ((?:{MON}) \d+) and gives (.+) as the institutions? of one of its authors\.', lambda m: f'OpenAlex contaba {m[1]} citas de este artículo {date(m[2])} e indica {m[3]} como institución de uno de sus autores.'),
    (r'Cricket: (.+) at (.+) \((\d+) (women\'s )?(Twenty20 internationals?|one-day internationals?|Tests?|Test matches)\)',
     lambda m: f'Críquet: {re.sub(" tour of ", " de gira por ", m[1])} en {m[2]} ({m[3]} {"partido" if m[3] == "1" else "partidos"} {"femeninos " if m[4] and m[3] != "1" else "femenino " if m[4] else ""}{"Twenty20" if m[5][:2] == "Tw" else "Test" if m[5][:4] == "Test" else "de un día"})'),
    (rf'The database gives (\d+) home games at the park it lists as (.+), in (.+), from ({D}) to ({D}), with ([\d,]+) people attending in all\.',
     lambda m: f'La base de datos cuenta {m[1]} partidos en casa en el estadio que llama {m[2]}, en {place(m[3])}, del {date(m[4], False)} al {date(m[5], False)}, con {dots(m[6])} asistentes en total.'),
]
RULES = [(re.compile(a, re.S), z) for a, z in RULES]
# what a name must not hold for a rule to be safe: a second clause of English
CLAUSE = re.compile(r'\b(was|were|which|who|that|where|when|after|before|during)\b')


def rule(s):
    if s.startswith('Recorded in '):
        return recorded(s)
    for r, f in RULES:
        m = r.fullmatch(s)
        if m:
            if m.lastindex and m[1] and CLAUSE.search(m[1]) and not re.match('Concert|Performers|Members', s):
                return None
            try:
                return f(m).replace('(Vietnamese: ', '(en vietnamita: ').replace(' en en ', ' en ')
            except (KeyError, TypeError):
                return None
    return None


# Names of events that are a name and a fixed word ("Gatchina first mentioned in writing"), which the first model often read
# as something the place did ("Gatchina mencionó por primera vez por escrito", "X fundó") or left without its verb.
TITLES = [   # (the English word, what the Spanish then must look like to be wrong, the Spanish for it)
    ('first mentioned in writing', r'(.+?),? (?:se |fue |es )?mencion(?:ó|ad[oa]s?|a|an|aron)(?: por)?(?: primera vez)?(?: (?:por|en)(?: la)? (?:escrito|escritura|escritos))', 'Primera mención escrita de '),
    ('founded', r'(.+) fundó|Fundación (?!de |del )(.+)', 'Fundación de '),
    ('built', r'(.+) construyó|Edificio (.+)', 'Construcción de '),
    ('established', r'(.+) estableció', 'Creación de '),
    ('dissolved', r'(.+) disolvió', 'Disolución de '),
    ('ends', r'(?:Fines|Finales|Los extremos) de (.+)', 'Fin de '),
    ('completed', None, 'Finalización de '), ('formed', None, 'Formación de '), ('opens', None, 'Apertura de '), ('closes', None, 'Cierre de '),
    ('incorporated', None, 'Constitución de '),
]
TITLES = [(w, re.compile('(.+) ' + w), re.compile(bad) if bad else None, es) for w, bad, es in TITLES]
NOT_NAME = re.compile(r'\b(?:is|are|was|were|be|been|being|has|have|had|and|newly|re|officially|which|that|who|when|after|formally|first|again)$', re.I)


def title(en, es):
    """The Spanish name `es` of the event `en`, put right if it is one of those."""
    for word, form, bad, new in TITLES:
        m = form.fullmatch(en)
        if not m:
            continue
        name = m[1]
        if NOT_NAME.search(name) or CLAUSE.search(name) or not (name[0].isupper() or name[0].isdigit()):
            return es
        if es in (en, name):   # not translated, or the word lost
            who = re.sub('^The ', '', name)
        else:
            b = bad and bad.fullmatch(es)
            if not b and word.startswith('first') and not re.search('menci|escrit', es):
                return new + es
            if not b or (b[1] or '').endswith(' se') or (word in ('founded', 'built') and b.lastindex == 2 and (b[2] != name or es == name)):
                return es
            who = b[1] or b[2]
        a = re.match(r'(El|La|Los|Las) ', who)   # "El monasterio de X": del monasterio de X; but La Paz keeps its La
        a = a if a and not name.startswith(a[0]) else None
        who = a[1].lower() + who[len(a[1]):] if a else who
        return (new + who).replace(' de el ', ' del ', 1) if who.startswith('el ') else new + who
    return es


def ordinals(t):
    """Spanish ordinals as Spanish writes them: "del 19no siglo" is "del siglo XIX", "15o Festival" "15.º Festival"."""
    t = re.sub(r'\b(\d{1,2})(?:no|vo|mo|to|er|ro|do|th|st|nd|rd|o|º|°)\.? siglo\b', lambda m: 'siglo ' + roman(int(m[1])), t)
    return re.sub(r'\b(\d+)o(?= [A-ZÁÉÍÓÚ]| aniversario| señor)', r'\1.º', t)


# Trades the model took for things: a conductor for a driver ("conductor"), a coach for a bus ("autocar"), a printer for a
# machine, a ruler for a measure, a bishop for the piece of chess, a drawer for one of a desk, a hurler for a pitcher.
JOBS = [   # (the English word, English that means the thing after all, the wrong Spanish word, the right one, does it change gender)
    (r'[Cc]onductors?', r'\b(?:trains?|bus|trams?|rail\w*|lightning|semi-?conductors?|super-?conductors?|electric\w*|streetcars?|heat|copper|underground|metro|subway|ticket|cable|wire)\b',
     r'\b([Cc])onductor(a|es|as)?\b', lambda m: ('D' if m[1] == 'C' else 'd') + 'irector' + (m[2] or '') + ' de orquesta', False),
    (r'coach', r'\b(?:stage|mail|bus|motor|railway|rail|passengers?|horses?|crash\w*|collision|driver|tour|carriage|wagon|drawn|station|express|royal|state)\b',
     r'\b([Aa])utocar\b', lambda m: ('E' if m[1] == 'A' else 'e') + 'ntrenador', False),
    (r'printer', r'\b(?:3D|laser|inkjet|computer|printing press|machine|HP|dot matrix)\b', r'\b([Ii])mpresora\b', lambda m: m[1] + 'mpresor', True),
    (r'ruler', r'\b(?:rules?|measur\w+|slide)\b', r'\b([Rr])egla\b', lambda m: ('G' if m[1] == 'R' else 'g') + 'obernante', True),
    (r'bishops?', r'\bchess\b', r'\b([Aa])lfil(es)?\b', lambda m: ('O' if m[1] == 'A' else 'o') + 'bispo' + ('s' if m[2] else ''), False),
    (r'drawer', r'\b(?:file|chest|desk|cabinet|furniture|drawers)\b', r'\b([Cc])aj[oó]n\b', lambda m: ('D' if m[1] == 'C' else 'd') + 'ibujante', False),
    (r'Irish hurler', r'\bbaseball\b', r'\b([Ll])anzador\b', lambda m: ('J' if m[1] == 'L' else 'j') + 'ugador de hurling', False),
]
JOBS = [(re.compile(rf'\b{a}\b'), re.compile(b, re.I), re.compile(c), d, e) for a, b, c, d, e in JOBS]
PEOPLE = r'(?:[a-záéíóúñü]+-)?(?:alemana|francesa|inglesa|holandesa|danesa|escocesa|irlandesa|portuguesa|japonesa|[a-záéíóúñü]*(?:ana|ina|eña|aca|ica|uca|enia|ola|ara|arda|ega|ena|ota|eca|sarda|sueca|suiza|rusa|turca|belga))'


def jobs(en, es):
    """The Spanish text `es` of `en` with these trades put right."""
    for word, thing, bad, good_, gender in JOBS:
        if not bad.search(es) or not word.search(en) or thing.search(en):
            continue
        if gender:   # "una impresora británica" -> "un impresor británico"
            def man(m):
                w = re.sub(r'esa\b', 'és', m[2].replace('alemana', 'alemán'))
                return m[1] + (w if w.endswith(('án', 'és', 'belga')) else w[:-1] + 'o')
            es = re.sub(rf'({bad.pattern} )({PEOPLE})\b'.replace('([Ii])', '[Ii]').replace('([Rr])', '[Rr]'), man, es)
            es = re.sub(rf'\b([Uu])na (?={bad.pattern})', r'\1n ', es)
            es = re.sub(rf'\bla (?={bad.pattern})', 'el ', es)
            es = re.sub(rf'\bLa (?={bad.pattern})', 'El ', es)
        es = bad.sub(good_, es)
    return es
