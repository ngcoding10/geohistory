"""Cut what a Wikipedia excerpt picked up from beyond the article's prose. The plain text of the CirrusSearch dump
runs a lead on into the reference list, "See also" titles, external links and sister-project and navigation boxes
when the article has no section the splitter could find (tools/context/fetch_cirrus.py), puts a location map's scale
and labels or a sister-project box in front of the lead, and keeps coordinates, "[citation needed]", interlanguage
marks and the labels of pronunciations it dropped ("(French pronunciation:; 8 June 1783"). clean(text, title)
returns the excerpt without them ('' when no prose is left). tools/context/build_writeups.py cleans each lead and
section with it before cutting it to length.

Run on its own, it cleans the excerpts already in data/writeups/ in place (no dump needed): paragraphs left empty
are dropped, an excerpt whose lead is left empty is dropped (the event then has no write-up), the "dates may
differ" mark is worked out again, and data/writeups/index.json is updated. Hand-written write-ups are not touched.

Usage: python3 tools/context/excerpt_clean.py [--check]   (--check: report what would change, write nothing)
"""
import re
import unicodedata
from difflib import SequenceMatcher

# where the prose has certainly ended: a citation's own parts, navigation and sister-project boxes, links
JUNK = re.compile(
    r'\b(?:ISBN|ISSN|OCLC|S2CID|JSTOR|PMID|LCCN|ProQuest)(?=:?\s*[\dX])|\bdoi:\s*10\.|'
    r'\bRetrieved (?:on )?(?:\d|[A-Z][a-z]+ \d)|\bArchived from\b|\bAccessed \d|\barchived from the original\b|'
    r'(?<=, )retrieved (?:on )?(?:\d|[A-Z][a-z]+ \d)|\bSee: (?=\d{4} )|'
    r'\baccessed (?:on )?(?:\d{4}-\d|\d{1,2} [A-Z][a-z]+ \d{4}|[A-Z][a-z]+ \d{1,2}, \d{4})|'
    r'\bpp?\.\s*(?:\d|[xivl]+\b)|\bv t e\b|https?://|\{\{|'
    r'\bWiki(?:quote|source|media Commons|books|voyage|species|news|versity) has\b|'
    r'\bportal\b(?= [A-Z"“]| v t e|$)|\bOne or more of the preceding sentences\b|\bThis article incorporates\b|'
    r'\bExternal links\b|\bFurther reading\b|\bWorks related to\b|\bat Wikisource\b|["“]Archived copy["”]|'
    r'(?:\b\d{1,2}|\?\?)\.? [A-ZÄÖÜ][a-zäöü]+ \d{4}: [^.]{3,150}?(?:\.? Database and Search Engine for)? Direct Democracy\b|\bSee also\b|\(disambiguation\)|\bpp \d|'
    r'\bArchived (?:\d{4}-\d\d-\d\d|\d{1,2} [A-Z][a-z]+ \d{4}|[A-Z][a-z]+ \d{1,2}, \d{4}) at\b|\bat the Wayback Machine\b|'
    r'\bMain articles?: |\bFurther information: |\b\d+(?:\.\d+)?\s?k?m \d+(?:\.\d+)?\s?(?:miles|yds)\b')
# markers inside a citation: the sentence just before one belongs to it (the title, work or publisher)
MID = re.compile(r'ISBN|ISSN|OCLC|S2CID|JSTOR|PMID|LCCN|ProQuest|doi|Retrieved|Archived|Accessed|pp?\.')
# no sentence ends after an initial or a usual abbreviation
NOSPLIT = re.compile(r'(?:\b[A-HJ-UWYZ]|\b[A-Z][a-z]?\.[A-Z]|\b(?:c|ca|fl|r|b|d|St|Ste|Mt|Ft|Dr|Mr|Mrs|Ms|Gen|Col|Lt|Capt|Maj|'
                     r'Adm|Cmdr|Gov|Sen|Rep|Pres|Hon|Rev|Fr|Br|Jr|Sr|No|Nos|vs|etc|ed|eds|trans|vol|vols|pp?|Nat|Natl|'
                     r'Univ|Dept|Inst|Bros|Co|Ltd|Inc|Assoc|Soc|Acad|Hist|Ann|Bull|Proc|Jan|Feb|Mar|Apr|Jun|Jul|Aug|'
                     r'Sep|Sept|Oct|Nov|Dec|approx|est|lit|cf|al|op|cit|ibid|Ch|ch|Fig|fig|Art|art|Sec|sec|pl|sg|Op|op|'
                     r'BWV|K|Hob|i\.e|e\.g|viz|Ph|Mme|Mlle|Messrs|Bd|Bp|Abp|Cdl|Card|Prof|Sgt|Cpl|Pvt|Brig|'
                     r'Lieut|Ens|Mgr|Msgr|Ave|Blvd|Rd|Sq|Pt|Pte|Ltd|Corp|Bros|Mfg|ft|km|mi|lb|oz|hr|min|sec|cm|mm))\.$')
FUNC = set('''a an the and or but nor of in on at to for from with by as into onto upon via per than then
de la le les des du von van der den del della dei degli delle dello di da do dos das y e et und al el il lo
bin ibn bint ben ap ab ad ar ud ul mac fitz zu zur ter ten het op aus im am vom zum mit auf über unter für sur
pour avec dans par en au aux sous entre sobre con por para los las una uno un une ein eine einer'''.split())
VERB = re.compile(
    r"\b(?:is|was|were|are|be|been|being|has|had|have|became|become|becomes|did|does|do|made|makes|took|takes|won|"
    r"wins|lost|led|leads|fell|falls|began|begins|came|comes|went|goes|saw|sees|held|holds|left|met|ran|runs|rose|"
    r"fought|gave|gives|kept|set|sent|built|brought|fled|found|wrote|writes|said|says|sought|grew|knew|laid|paid|"
    r"struck|stood|stands|told|thought|chose|drove|broke|spoke|swore|threw|withdrew|overthrew|lay|lies|remains|"
    r"contains|includes|consists|refers|means|describes|tells|shows|marks|lasts|ends|covers|forms|lives|dies|"
    r"reigns|rules|serves|can|could|would|will|may|might|must|shall|should|got|gets|let|put|bore|born|known|given|"
    r"taken|seen|done|gone|shown|chosen|driven|spoken|sworn|thrown|written|broken|fallen|risen|begun|notes|states|"
    r"argues|claims|regards|considers|suggests|believes|recalls|concludes|observes|exists|stands|remain|lie|"
    r"writing|saying|calling|noting|stating|arguing|describing|claiming|bought|sold|caught|taught|spent|lent|"
    r"meant|dealt|felt|heard|hid|hung|lit|slew|slain|shot|sank|sunk|sang|swam|wept|wound|tore|torn|woke|rode|"
    r"forbade|forgave|froze|drew|drawn|dug|fed|flew|flown|overcame|overran|overtook|rebuilt|retook|spread|"
    r"sprang|stole|stolen|strove|swept|swung|undertook|upheld|withstood|ate|arose|arisen|beat|bent|bound|bred|"
    r"cast|clung|cost|dwelt|grown|hurt|quit|rang|shook|shone|shut|sat|slept|understood|wore|reads|read|hit|hits)\b|"
    r"\b[a-z]{2,}ed\b")
AUTHOR_DATE = re.compile(r'\((?:c\. )?(?:\d{1,2} )?(?:[A-Z][a-z]+\.? )?(?:\d{1,2}, )?\d{4}[a-z]?\)(?: \[[^\]]*\])?\.$')
PUBLISHER = re.compile(r'\b(?:Press|Publishing|Publishers|Publications|Verlag|Verlagsgesellschaft|Éditions|Presses|Books)\.$')
LANGS = 'English|French|German|Spanish|Italian|Portuguese|Russian|Polish|Dutch|Swedish|Norwegian|Danish|Finnish|Czech|Slovak|Hungarian|Romanian|Bulgarian|Serbian|Croatian|Slovene|Slovenian|Greek|Turkish|Arabic|Persian|Hebrew|Chinese|Japanese|Korean|Vietnamese|Thai|Indonesian|Malay|Hindi|Urdu|Bengali|Tamil|Telugu|Marathi|Lithuanian|Latvian|Estonian|Ukrainian|Belarusian|Georgian|Armenian|Azerbaijani|Kazakh|Kyrgyz|Uzbek|Mongolian|Catalan|Basque|Galician|Icelandic|Latin|Albanian|Macedonian|Bosnian|Irish|Welsh|Afrikaans|Swahili|Amharic|Tagalog|Filipino|Burmese|Khmer|Lao|Nepali|Sinhala|Pashto|Kurdish|Tajik|Turkmen|Tatar|Faroese|Luxembourgish|Maltese'
LANG_END = re.compile(r'\((?:PDF|in (?:' + LANGS + r')(?:(?:,| and) (?:' + LANGS + r'))*)\)\.$')
QEND = re.compile(r'["“](?:[A-Z0-9]|[^\w\s"“”])[^"“”]{0,300}["”][.,]?$')
INTRO = re.compile(r'(?:[,:]|\b(?:that|as|called|named|titled|entitled|reads?|wrote|writes|said|says))\s*["“][^"“”]*["”][.,]?$')
AUTHOR_END = re.compile(r"\b[A-Z][\w'’-]+, (?:[A-Z][\w'’-]*\.? ?){1,3}\.?$")


def has_verb(s):
    return bool(VERB.search(s))


def clause(s):
    """True when this sentence has a verb outside quotes and brackets (or an infinitive, or is a question)."""
    bare = re.sub(r'["“][^"“”]*["”]|\([^()]*\)', '', s).strip()
    return bool(has_verb(bare) or re.search(r'\bto [a-z]{3,}\b', bare) or bare.endswith('?')
                or re.search(r'\b(?:dates|agree|agrees|belongs|depicts|derives|occurs|houses|hosts|features|borders|'
                             r'flows|runs|lies|sits|stretches|remains|serves|uses|follows|precedes|appears|survives)\b', bare))


def citation(s):
    """True when this sentence is plainly part of a citation."""
    s = s.strip()
    if re.match(r'(?:It|He|She|They|We|This|These|There|His|Her|Its|Their)\s+[a-z]', s):
        return False                      # 'It concerns the settlements in "Palestinian territories ..."'
    if re.search(r'["“][^"“”]{8,}["”] \(PDF\)\.$', s) or re.search(r'["“][^"“”]{3,200} \| [^"“”]{3,200}["”][.,]?$', s):
        return True                       # '... Assembly "STATISTICAL REPORT ON GENERAL ELECTION ..." (PDF).'
    if LANG_END.search(s) and ': ' in s and not has_verb(re.sub(r'["“][^"“”]*["”]', '', s.rsplit(': ', 1)[1])):
        return True                       # 'The results were: <see-also title> <Russian title> (in Russian).'
    q = re.match(r'^["“]([^"“”]{2,250})["”](?:[.,]?$|[.,]? \((?:in [A-Z]|PDF)|\. )', s)
    if q and ';' not in q.group(1) and (len(q.group(1).split()) <= 12 or not has_verb(q.group(1))):
        return True                       # '"Title".', '"Title" (in German).'
    bare = re.sub(r'["“][^"“”]*["”]|\[[^\]]*\]', '', s)
    if has_verb(bare):
        return False                      # 'It is also known as ... the First Intercolonial War (in French).'
    if LANG_END.search(s):
        return True
    n = len(s.split())
    return bool((AUTHOR_DATE.search(s) and n <= 16) or PUBLISHER.search(s) or (AUTHOR_END.search(s) and n <= 8)
                or (QEND.search(s) and not INTRO.search(s) and not re.match(r'["“‘]', s)))


def balanced(s):
    return (s.count('"') + s.count('“') + s.count('”')) % 2 == 0 and s.count('(') == s.count(')')


def prose(s):
    """True when this sentence reads as the article's prose rather than a citation, caption or list."""
    s = s.strip()
    words = s.split()
    if len(words) < 3 or re.search(r'\b[A-HJ-UWYZ]\.$', s) or citation(s) or not balanced(s):
        return False
    if (' | ' in s or ' / ' in s) and not has_verb(s):
        return False
    # a lowercase word that is not a particle: titles and names of works have none
    return any(re.fullmatch(r'[a-zà-ÿ][a-zà-ÿ\'’-]{2,}[,;:]?', w) and w.strip(',;:') not in FUNC for w in words)


def split(t):
    """Sentences, and the unfinished rest: a sentence ends at . ! ? (and closing quotes or brackets) before a capital,
    a digit, a quote or a bracket, but not after an initial or a usual abbreviation (c., St., Gen., ed.)."""
    out, st = [], 0
    for m in re.finditer(r'[.!?](?:["”’)\]]+)?(?=\s|$)', t):
        nxt = t[m.end():].lstrip()[:1]
        if nxt and not (nxt.isdigit() or nxt in '"“‘([¿¡,;' or (nxt.isalpha() and not nxt.islower())):
            continue
        seg = t[max(st, m.start() - 12):m.start() + 1]
        if t[m.start()] == '.' and NOSPLIT.search(seg) and not re.search(r'\d (?!(?:No|Nos|p|pp|vol|vols|Vol|Op|op|K|BWV|Hob)\.$)[A-Za-z]{1,5}\.$', seg):
            continue                   # but '8.3 Ms.' and '5 km.' end one
        out.append(t[st:m.end()])
        st = m.end()
    merged = []
    for s in out:              # a quotation or a bracket that runs on over a sentence end stays in one piece
        if merged and not balanced(merged[-1]) and balanced(merged[-1] + s) and len(merged[-1]) < 600:
            merged[-1] += s
        else:
            merged.append(s)
    return merged, t[st:]


def trail(sents):
    """The sentences without those at the end that are not prose."""
    sents = list(sents)
    while sents and not prose(sents[-1]):
        sents.pop()
    return ''.join(sents).strip()


def first_junk(t):
    """The first junk marker, past page numbers inside brackets ('(1989, p. 83)')."""
    for m in JUNK.finditer(t):
        if m.group(0).startswith('p') and t.rfind('(', max(0, m.start() - 60), m.start()) > t.rfind(')', 0, m.start()) \
                and ')' in t[m.end():m.end() + 40]:
            continue
        return m
    return None


def cut(t, m):
    """Cut at the junk marker m: back to the start of the citation it is in, then to the last sentence of prose."""
    sents, tail = split(t[:m.start()])
    if not sents:   # 'The ... outside Iraqi Kurdistan and Kirkuk. final election results Archived 12 October 2011 at'
        e = [x.end() for x in re.finditer(r'[.!?](?=\s+[a-z])', t[:m.start()])
             if not NOSPLIT.search(t[max(0, x.end() - 13):x.end()])]
        if e and clause(t[:e[-1]]) and prose(t[:e[-1]]):
            return t[:e[-1]].strip()
    pos = 0
    for k, s in enumerate(sents):    # the citation block starts at its first plain citation (in the 400 characters before)
        if pos >= m.start() - 400 and citation(s):
            return trail(sents[:k])
        pos += len(s)
    if MID.match(m.group(0)) and not tail.strip() and sents and not has_verb(sents[-1]):
        sents.pop()                  # 'Work. Publisher.' just before 'Retrieved', 'ISBN', 'p. 12'
    sents = split(trail(sents))[0]
    while len(sents) > 1 and not clause(sents[-1]):
        sents.pop()                  # a "See also" title or the start of a citation run on to the last sentence
    return ''.join(sents).strip()


def cite_end(t):
    """An excerpt that stops inside the reference list, before any marker: drop from the first of its last three
    sentences that is plainly a citation."""
    sents, tail = split(t)
    if tail.strip():
        return t
    for k in range(max(1, len(sents) - 3), len(sents)):
        if citation(sents[k]):
            if any(prose(x) and clause(x) and not citation(x) for x in sents[k + 1:]):
                return t                  # prose follows: not the reference list
            return trail(sents[:k])
    return t


# where the builder cut a sentence short, taking an abbreviation or initial for its end ('... Cardinal-Deacon of St.')
ABBR_END = re.compile(r'(?:^|(?<=[\s(\[]))(?:[A-HJ-UWYZ]|St|Ste|Mt|Ft|Dr|Mr|Mrs|Ms|Gen|Col|Lt|Capt|Maj|Adm|Cmdr|Gov|'
                      r'Rep|Pres|Hon|Rev|Fr|Prof|Sgt|Brig|Lieut|No|Nos|Vol|vol|pp?|c|ca|fl|vs|i\.e|e\.g|O\.S|N\.S|U\.S)\.$')


# ... or inside a bracket it opened: '(r.', '(lit.', '(Germ.', '(39 Eliz.', '(German: Abwehrschlacht der 6.', '(Spanish:'
OPEN_END = re.compile(r'(?:[(\[]["“]?[\w.-]{1,9}\.|\b(?:lit|transl|abbr|est|no|xx|Eliz|Cha|Hen|Geo|Vict|Will|Edw|Ric|Jac|Car|'
                      r'Diod)\.|\b(?:der|die|das|des|den|dem) \d{1,2}\.|:)$')


def trunc_end(t):
    """An excerpt that ends in a sentence the builder cut short after an abbreviation or an initial ('... made
    Cardinal-Deacon of St.', '... by judge Elbert E.', 'According to the U.S.', '... Bahram V (r.'): without that
    sentence; when it is the only one, cut at the abbreviation or the bracket (' …'). '... the most populous city in
    the U.S.' is a whole sentence."""
    if t.endswith('…') or re.search(r'(?:\d°\s?[NSEW]|\bMrauk U|\bMarquise of O|\bAdèle H)\.$', t):
        return t                  # '... between latitudes 38° and 45° N.', 'the Kingdom of Mrauk U.'
    o = t.rfind('(')
    if o > t.rfind(')') and OPEN_END.search(t[o:]):
        sents, tail = split(t[:o])
        if sents:
            return ''.join(sents).strip()
        return re.sub(r'[\s,;:–-]*$', '', t[:o]) + ' …'
    m = ABBR_END.search(t)
    if not m:
        return t
    sents, tail = split(t)
    if not tail.strip():
        return t
    if m.group(0) == 'U.S.' and clause(tail) and not re.fullmatch(r'\s*According to the U\.S\.', tail) and re.search(
            r'\b(?:in|of|to|with|and|by|from|across|throughout|within|into|for|against|than|outside) the U\.S\.$', tail):
        return t
    if sents:
        return ''.join(sents).strip()
    return re.sub(r'[\s,;:(\[–-]*$', '', t[:m.start()]) + ' …'


# a name with its other names is no sentence: 'The 1928 Winter Olympics, officially known as the II Olympic Winter Games'
NAMED = re.compile(r'\b(?:(?:also|officially|commonly|better|simply|formerly|often|sometimes|usually) )?'
                   r'(?:known|referred to|called|styled|born|nicknamed)\b')
# the end of a sentence cut short inside a bracket: an abbreviation, a Roman numeral or a time ('(German: Spiele der
# VII.', '(5 a.m.', '(prepared by the U.S.', '(... etc.', '(榮德帝姬; b.'), or an exclamation inside a quotation
CUT_IN = re.compile(r'(?:\b[IVXLC]{1,7}|\b[a-z]\.[a-z])\.$')


def open_tail(t):
    """An excerpt that stops inside a bracket opened in its last sentence, where the dump or the builder cut it
    ('... the Icelandic sagas Heimskringla (by …', '... at 4 a.m. local time (5 a.m.', '... uttered "Vive Montréal!
    Vive le Québec !" ("Long live Montreal!'): cut before the bracket, with ' …', when what is left of the sentence has
    a verb; else without that sentence ('... former state senator (accepted a job in the U.S.'), or nothing at all
    when it was the only one ('Mehmed VI Vahideddin (Ottoman Turkish: ...; Turkish: VI.'). A bracket that opens a
    sentence of its own goes with it ('... 1264. (The spelling ... in various texts.'). Brackets the article itself
    never closed ('Thado (Arakanese: ..., was a king of Arakan from 1645 to 1652.') stay."""
    o = t.rfind('(')
    if o < 0 or t.rfind(')') > o or len(t) - o > 200:
        return t
    inner = t[o + 1:].strip()
    sents, rest = split(inner)
    if sents[:-1] or (sents and rest.strip()):
        return t                      # a sentence ends inside: the article's own open bracket, the text runs on
    head = t[:o]
    sents, rest = split(head)
    if not rest.strip():              # the bracket is a sentence of its own: an aside, which goes
        return ''.join(sents).strip() if sents else t
    if not t.endswith('…'):
        quote = (inner.count('"') + inner.count('“') + inner.count('”')) % 2
        if not ((NOSPLIT.search(inner[-13:]) or CUT_IN.search(inner)) and inner.endswith('.')
                or quote and re.search(r'[!?]$', inner)):
            return t                  # a whole sentence: '... 8,000 men (Giuseppe Marcotti places ... 1,600 horse.'
    return cut_before(sents, rest)


def cut_before(sents, rest):
    """The whole sentences, and the start of the last one with ' …' when it has a verb (see open_tail)."""
    if clause(NAMED.sub('', rest)) or re.match(r'\s*(?:It|He|She|They|We|This|These|There)\s+[a-z]', rest):
        words = rest.rstrip().split(' ')
        while len(words) > 1 and words[-1].strip(',;:–-') in FUNC:
            words.pop()               # '... voivode of Bratslav in the (Polish–Lithuanian ...'
        return re.sub(r'[\s,;:–-]*$', '', ''.join(sents) + ' '.join(words)).strip() + ' …'
    return ''.join(sents).strip()


# abbreviations a quotation is cut after ('Geisel adopted the name "Dr.'), not words such as 'art.' that end one
QABBR = re.compile(r'(?:\b[A-Z]|\b[A-Z][a-z]?\.[A-Z]|\b(?:Dr|Mr|Mrs|Ms|Mme|St|Ste|Mt|Gen|Col|Lt|Capt|Maj|Adm|Gov|Sen|'
                   r'Rep|Pres|Prof|Rev|Fr|Jr|Sr|No|Nos|vs|etc|Co|Inc|Ltd|ca|c|nr))\.$')


def close_quote(t):
    """An excerpt that ends inside a quotation, where the builder cut it after one of its sentences ('... the
    general replied: "What the hell's it look like happened, boy?'): the quotation is closed. One cut after an
    abbreviation inside it ('Geisel adopted the name "Dr.') goes as a cut bracket does (open_tail). A mark that
    opens no quotation ('Hazm Al-"Udain.', '... known as "The Great flood of "99". The rain ...') is left."""
    if t.endswith('…'):
        return t
    if t.count('"') % 2:
        q, close = t.rfind('"'), '"'
    elif t.count('“') == t.count('”') + 1 and t.rfind('“') > t.rfind('”'):
        q, close = t.rfind('“'), '”'
    else:
        return t
    if not ((q == 0 or t[q - 1] in ' ([') and q + 1 < len(t) and (t[q + 1].isalnum() or t[q + 1] in "'‘[(")):
        return t
    inner = t[q + 1:]
    if not re.search(r'[.!?]$', inner) or len(inner) > 600 or (close == '"' and '”' in inner) \
            or re.search(r'[.!?,;:][\'’](?:\s|$)|[\'’][.!?]$', inner):
        return t                      # not a quotation's end, or one closed by another mark ('"ABC Region” of ...')
    if (QABBR.search(inner) or CUT_IN.search(inner) or re.search(r'\b\d{1,2}\.$', inner)) and inner.endswith('.'):
        sents, rest = split(t[:q])
        if not rest.strip():
            return ''.join(sents).strip() if sents else t
        return cut_before(sents, rest)
    return t + close


# words no sentence ends with ('... on 28 October 1859 because', '... was signed on November 18, 1667, between')
NOTLAST = set('''because between while whereas although though if when where after before since until unless whose whom
which who that than including such his her its their our my your this these those be being been is was were are has
had have not also both either neither near during under over against among about around within without toward towards
like whether so very more most less least each every all any some no nor its'''.split())


# a sentence that may well end here: a place or a name after a preposition, or a year
PLACE_END = re.compile(r"\b(?:in|at|of|from|to|on|by|near|during|since|until|as|into|for|with|against|under|over|across|"
                       r"throughout)(?: (?:the|present-day|modern|northern|southern|eastern|western|central))? "
                       r"[A-Z][\w'’-]*(?:,? [A-Z][\w'’-]*){0,3}$|\b\d{3,4}(?:[–-]\d{2,4})?(?: (?:BC|AD|BCE|CE))?$")


def unended(t):
    """An excerpt whose last words have no full stop: a list or a sentence the dump cut short ('... as a union
    official. In 1891,', '... the micro-region. Aratuípe Laje São Miguel das Matas Varzedo', 'The results were as
    follows:') is dropped, or marked ' …' when it is the only sentence; a whole sentence that lost only its full stop
    gets one when it ends in a place or a year, else ' …'."""
    t = re.sub(r'(?<=[.!?])\s+[a-z]$', '', t)    # a note's letter after the last sentence ('... assemblies. a')
    if not t or re.search(r'[.!?…]["”’\'»)\]]*$', t):
        return t
    sents, tail = split(t)
    if not sents:     # '... outside Iraqi Kurdistan and Kirkuk. final election results, Niqash, 2009-02-25'
        e = [x.end() for x in re.finditer(r'[.!?](?=\s+[a-z])', t) if not NOSPLIT.search(t[max(0, x.end() - 13):x.end()])]
        if e and clause(t[:e[-1]]) and prose(t[:e[-1]]):
            return t[:e[-1]].strip()
    end = tail.strip()
    if (len(end.split()) >= 5 and clause(end) and balanced(end) and prose(end + '.') and not re.match(r'[—–-]', end)
            and not re.search(r'[:*•]|\s[-–—]\s', end) and not re.search(r'(?:[,;–-]|\b(?:' + '|'.join(sorted(FUNC | NOTLAST)) + r'))$', end, re.I)):
        if PLACE_END.search(end):
            return t.rstrip() + '.'      # '... won 44 seats and formed a Government in Tripura', '... from 1330 to 1336'
        return t.rstrip() + ' …'         # '... Led by General Sam Houston, the Texian Army engaged and defeated'
    if sents:
        return ''.join(sents).strip()
    return re.sub(r'[\s,;:–-]*$', '', t) + ' …'


LEAD_BOX = re.compile(
    r'^(?:[A-Z][\w\'’-]*(?: (?:and|of|the) [A-Z][\w\'’-]*| [A-Z][\w\'’-]*)* portal ?)+(?=[A-Z])|'
    r'^(?:[A-Z][a-z]+ )?Wiki(?:media Commons has media related to|voyage has a travel guide for) [^.]+?\.\s+(?=[A-Z])|'
    r'^See also [^()]{1,80} \(disambiguation\)\s+|^v t e\s+|^\{\{\{1\}\}\}\s*|'
    r'^This (?:page|article) is about [^.]{1,150}\.\s+(?:For [^.]{1,150}, see [^.]{1,150}\.\s+)?(?=[A-Z])|'
    r'^This article contains [^.]{1,120}\.\s+(?:For [^.]{1,200}, see [^.]{1,120}\.\s+){0,3}(?=[A-Z])')
# a sister-project box whose own title runs on into the lead: "Wikinews has related news: <headline> <lead>"
SISTER = re.compile(r'^(?:[A-Z][a-z]+ )?Wiki(?:source|news|quote|books|species|versity) has (?:[^:]{0,90}?: |(?=an? |the |original |related ))')
LEADVERB = re.compile(r' (?:is|was|were|are|has been|had been|refers to|took place|occurred|struck|began)\b')


OPEN = re.compile(r'(?:On|In|During|After|Before|From|Between|At|By|Following|Since|Until|Around|Early|Late|Throughout|Over)$')
DATE = re.compile(r'(?:January|February|March|April|May|June|July|August|September|October|November|December|the\b|early|late|mid|\d)')


def fold(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s.lower()) if not unicodedata.combining(c))


MAPSCALE = re.compile(r'^(?:[^.!?]{0,120}? )?\d+(?:\.\d+)?\s?k?m \d+(?:\.\d+)?\s?(?:miles|yds)\s+|^-\d{3,5} (?=[A-Z])')


def strip_box(t, title):
    """The lead after what a box put in front of it: a sister-project box whose own title runs on into the lead
    ("Wikinews has related news: <headline> <lead>"), or a location map's scale and labels ("120km 75miles Port of
    Tobruk. The siege of Tobruk took place ..."). Before the lead's first verb, outside brackets, and not just after a
    full stop (unless what comes before has no verb), the lead starts at the last date opener or article that follows
    a word other than a particle ('... in Egypt The El Ayyat train collision', '... Hudson River On August 8, 2009,');
    else at the last mention of the article's title that does not follow a particle; else where a name is given twice
    ('Kadashman-Enlil I Kadašman-Enlil I (...)'); else at the last 'After', 'In' ... opener; else at the first capital
    after a lowercase word or a number (after a run of numbers under a map), or at the first capitalised word the text
    has elsewhere in lowercase. A sister box with no such start gives '', a map gives the text after its scale."""
    m = SISTER.match(t)
    mp = None if m else MAPSCALE.match(t)
    if not m and not mp:
        return t
    rest = ('| ' + t[mp.end():]) if mp else t[m.end():]
    ends = [v.start() for v in LEADVERB.finditer(rest[:400])][:3] or [min(len(rest), 400)]
    for end in ends:           # a verb inside the box ('Attack began', 'Van stopped'): try up to the next one
        p = _lead(rest, end, title, t, bool(mp))
        if p is not None:
            return rest[p:] if isinstance(p, int) else p
    return rest[2:] if mp else ''


def _lead(rest, end, title, t, mp):
    """Where the lead starts in rest, looking before position end (see strip_box); None when nowhere."""
    words, depth = [], 0
    for w in re.finditer(r'\S+', rest[:end]):
        words.append((w.start(), w.group(0), depth))
        depth = max(0, depth + w.group(0).count('(') + w.group(0).count('[') - w.group(0).count(')') - w.group(0).count(']'))

    def ok(k):
        if k == 0 or words[k][2]:
            return False
        return not re.search(r'[.!?]["”’)]*$', words[k - 1][1]) or not clause(rest[:words[k][0]])

    def nxt(k):
        return words[k + 1][1] if k + 1 < len(words) else ''

    def solo(k):
        return words[k - 1][1].lower().strip(',;:') not in FUNC

    a = [p for k, (p, w, d) in enumerate(words) if ok(k) and solo(k) and (
        (OPEN.match(w) and DATE.match(nxt(k))) or (w in ('The', 'A', 'An', 'This', 'These') and nxt(k)[:1].isalnum()))]
    if a:
        return a[-1]
    name = re.sub(r'\s*\([^)]*\)$', '', title or '').strip()
    if name:
        c = [x.start() for x in re.finditer(r'(?<![\w-])' + re.escape(name) + r'(?![\w-])', rest[:end])
             if x.start() > 0 and not re.search(r'(?<![\w-])(?:' + '|'.join(sorted(FUNC)) +
                                                r'|known|called|named|titled|launched)\s+$', rest[:x.start()], re.I)]
        if c:
            b = re.search(r'(?:The|A|An) $', rest[:c[-1]])
            return b.start() if b else c[-1]
    br = rest.find('(')
    if 0 < br < end:
        ws = rest[:br].split()
        best = None
        for k in range(1, len(ws)):
            if ws[k][:1].isupper():
                r = SequenceMatcher(None, fold(' '.join(ws[:k])), fold(' '.join(ws[k:]))).ratio()
                if r >= 0.75 and (best is None or r > best[0]):
                    best = (r, k)
        if best:
            return ' '.join(ws[best[1]:]) + ' ' + rest[br:]
    a = [p for k, (p, w, d) in enumerate(words) if ok(k) and solo(k) and OPEN.match(w)]
    if a:
        return a[-1]
    if mp:                     # a map's legend: the last capital after a number that follows a number or a name
        c = [k for k, (p, w, d) in enumerate(words) if ok(k) and w[:1].isupper() and k >= 2
             and re.fullmatch(r'\d{1,2}', words[k - 1][1]) and re.fullmatch(r'\d{1,2}|[A-Z]\S*', words[k - 2][1])]
        if not c:
            return None
        k, tw = c[-1], {x.lower() for x in re.findall(r'\w{4,}', title or '')}
        if (k + 1 < len(words) and words[k + 1][1][:1].isupper() and words[k][1].strip(',.').lower() not in tw
                and any(re.sub(r'\W', '', x[1]).lower() in tw for x in words[k + 1:k + 4])):
            return words[k + 1][0]  # the last label is one word ('1 Pella Cyropolis was', '1 Kolberg Count Alexander')
        return words[k][0]
    for k, (p, w, d) in enumerate(words):
        if ok(k) and w[:1].isupper():
            prev = words[k - 1][1]
            if prev[-1:].isdigit() or (prev[:1].islower() and prev.strip(',;:') not in FUNC):
                return p
    for k, (p, w, d) in enumerate(words):
        if ok(k) and w[:1].isupper() and len(w) > 3 and re.search(r'(?<![\w-])' + re.escape(w.lower()) + r'(?![\w-])', t):
            return p
    return None


COORD = re.compile(
    r'\s*\(?\d{1,3}°(?:\s?\d{1,2}(?:\.\d+)?′)?(?:\s?\d{1,2}(?:\.\d+)?″)?\s?[NS]\s+\d{1,3}°(?:\s?\d{1,2}(?:\.\d+)?′)?(?:\s?\d{1,2}(?:\.\d+)?″)?\s?[EW]'
    r'(?:﻿?\s*/\s*﻿?-?\d+(?:\.\d+)?°\s?[NS]\s+-?\d+(?:\.\d+)?°\s?[EW])?'
    r'(?:﻿?\s*/\s*-?\d+(?:\.\d+)?;\s*-?\d+(?:\.\d+)?)?(?:\s*\([^)]{1,40}\))?\)?﻿?')
COORD_DEC = re.compile(r'\s*-?\d+(?:\.\d+)?°[NS]\s+-?\d+(?:\.\d+)?°[EW]﻿?\s*/\s*-?\d+(?:\.\d+)?;\s*-?\d+(?:\.\d+)?﻿?')
LOC_ONLY = re.compile(r'(?:^|(?<=[.!?] ))(?:It|Its [\w ]{1,30}?|The [\w ]{1,40}?) (?:is|was|are|were|stands|stood|lies|lay)'
                      r'(?: (?:located|situated|found))?(?: at| in)?(?: (?:the )?coordinates)?\s*\x00\s*'
                      r'(?:, while [^.!?\x00]{0,60}?\x00\s*)?[.;]\s*')
LOC_EPI = re.compile(r',? and (?:its|the) (?:epicent(?:er|re)|hypocent(?:er|re)) was (?:located )?(?:approximately )?at\s*\x00\s*,\s*'
                     r'with a depth of [^.,;]*')
LOC_COP = re.compile(r'\b(is|was|are|were) (?:(?:located|situated) )?(?:approximately )?(?:at|on)\s*\x00\s*,\s*(?:and\s+)?'
                     r'(?=(?:at|about|approximately|on|in|near|some)\b)')
LOC_AT = re.compile(r',?\s*(?:(?:located|situated) )?(?:approximately )?(?:at|on)(?: (?:the )?coordinates)?\s*\x00')
INLINE = re.compile(r'(?<![A-Z]\. )\[\d{1,3}\]|\[(?:citation needed|clarification needed|unreliable source\?|dead link|failed verification|'
                    r'better source needed|page needed|when\?|who\?|which\?|where\?|why\?|according to whom\?|by whom\?|'
                    r'original research\?|dubious[^\]]{0,30}|not in citation given|verification needed|relevant\? – discuss|'
                    r'update|needs update|circular reference|non-primary source needed|permanent dead link|excessive citations|'
                    r'not verified in body|not in body|further explanation needed|pronunciation\?|full citation needed|'
                    r'need quotation to verify|self-published source|vague|contradictory|ambiguous|unreliable source|'
                    r'page range too broad|as of\?|broken anchor|chronology citation needed|example needed|close paraphrasing|'
                    r'undue weight\? – discuss|what language is this\?|tone|'
                    r'[a-z][^\[\]]{0,40}?(?:needed|source|discuss|discussion|verify|verification)\??|'
                    r'[a-z]|[A-Z]|note \d+|nb \d+|[a-z]{2,3}(?:-[a-z]+)?)\]')
# a pronunciation in the International Phonetic Alphabet: between slashes ("Stockholm (/ˈstɒkhoʊ(l)m/) is"), with its
# label ("UK:", "US also") and the respelling that may follow it ("/ˌvæsku də ˈɡɑːmə/ VAS-koo də GA(H)M-ə", "(PLAW-tyne)"),
# or in square brackets after a name or a language ("French: [ɡijom dy fa(j)i]"). A transcription has letters of
# its own (stress and length marks, schwa, ...) and no digits; what is left of its brackets goes below
IPA_MARK = 'ˈˌːəɪʊɒɔɑʃʒθðŋɡɛʌɜɐɹʔɲʎɾʁχɕʑɣβɸɨʉ'
_RC = r'(?:[A-Za-zəɪʊ\u2060-]|\([A-Za-zəɪʊ\u2060-]*\))'     # a respelling's letter, or a part in brackets: ba(h)d
# a respelling's word (NEB-yuu-kəd-NEZ-ər, (T)SEL-yay, YASH(-ee), or all in brackets: (PLAW-tyne)), not a label ("US:")
_RESP = rf'(?:\({_RC}*[A-Z]{{2,}}{_RC}*\)|{_RC}*[A-Z]{{2,}}{_RC}*)(?![:\w(])'
_SLASHED = rf'/(?=[^/]*[{IPA_MARK}])[^/\d\s*][^/\d]{{0,80}}?/(?=[\s,;)])'   # /ˈstɒkhoʊ(l)m/, not /*ja-maB-də̂/ or 3/4
IPA_SLASH = re.compile(
    r'\s*(?P<lab>\b(?:UK|US|British|American|Australian|Canadian|Irish|Scottish|locally|commonly|traditionally|also)\b'
    rf'(?:\s+also)?:?\s*)?(?<![\w/])(?P<ipa>{_SLASHED}(?:\s+or\s+{_SLASHED})*)'
    rf'(?:\s+{_RESP}(?:\s+(?:[a-zəɪʊ]{{1,4}}\s+)*{_RESP})*(?:,\s*(?=\S*-)-?\u2060?\s*{_RESP}(?:\s+{_RESP})*)*)?')
IPA_BRACKET = re.compile(rf'\s*\[(?=[^\]]*[{IPA_MARK}])[^\]\[\d]{{1,60}}\]')


def _ipa(m):
    """A pronunciation goes; a sound of three letters or fewer named in the text ('a stress on /ə/') stays unless it
    follows a bracket or a label, as a pronunciation does ('Shah (/ʃɑː/ SHAH)')."""
    if not m.group('lab') and len(m.group('ipa')) <= 5 and not m.string[:m.start()].endswith('('):
        return m.group(0)
    return ''


# what the page shows round its text and the dump keeps as text: the note above an article in a script that may not
# render (its first sentence, "This article contains Burmese text.", goes with the box before the lead), a template's
# note that it may be merged, a chart's legend (Brandenburg's Ämter: "Development of Population since 1875 within the
# Current Boundaries (Blue Line: ..."), the date a template writes before a date ("((1683-09-25)25 September 1683"),
# the label of a pronunciation the dump left out ("Cieszanów (pronounced is a town") and an audio link's "listen"
NOTICE = re.compile(r'(?:^|(?<=[.!?] ))(?:This article contains [^.]{1,80}\. )?Without proper rendering support, you may '
                    r'see question marks, boxes,? or other symbols(?: instead of [^.]{1,60})?\.(?:\s+|$)')
MERGE = re.compile(r'‹\s*The template [^›]{1,60}? is being considered for (?:merging|deletion)\.\s*›\s*')
CHART = re.compile(r'\s*Development of Population since \d{4} within the Current Boundaries.*$')
DATE_TPL = re.compile(r'\(\d{3,4}-(?:\d{2}|[A-Z][a-z]+)-\d{2}\)\s?(?=[\d(A-Z])')
PRON = re.compile(r'\s*\((?:[A-Z][\w-]+ )?(?:pronunciation:|pronounced)(?=\s+(?:is|was|are|were)\b)'   # '(pronounced is a'
                  r'|\((?:[A-Z][\w-]+ )?pronunciation:\s+(?=\()'                              # '(French pronunciation: (Battle of'
                  r'|\s*\((?:[A-Z][\w-]+ )?pronunciation:\s*(?=[^()]*[A-Z]{2})(?:[a-zəA-Z-]|\([a-zə]+\)|\s)+\)')  # '(Spanish pronunciation: noo-EV-ə)'
MONTHS = 'January|February|March|April|May|June|July|August|September|October|November|December'


def scrub(t):
    t = MERGE.sub('', NOTICE.sub('', t))
    t2 = CHART.sub('', t)
    if t2 != t:      # (and the list of the Amt's municipalities before it, which has no full stop)
        t = t2 if re.search(r'[.!?]$', t2) else t2[:max(t2.rfind('. '), 0) + 1]
    t = PRON.sub('', DATE_TPL.sub('', t))
    t = re.sub(r'(?<=\w) listen(?= \()', '', t)    # 'Johan Anthoniszoon van Riebeeck listen (21 April 1619'
    # a list of links to each election: 'A number of local elections took place in Mexico during 2005: Governor, five
    # mayors, and 21 (15+6) local deputies See: 2005 Baja California Sur state election Governor, ...'
    t = re.sub(r':\s[^:]{0,80}?\.?\s+See: \d{4} .*$', '.', t)
    if t.count('(') == t.count(')') + 1:        # 'Maria Mitchell ((August 1, 1818', 'Battle of Morat ((French:'
        t = re.sub(rf'\(\((?=(?:{MONTHS}) \d|[A-Z][a-z]+: )', '(', t, count=1)
    return t


def clean(text, title=None, section=False):
    """The excerpt without what came from beyond the prose; '' when no prose is left. title: the article's title
    (finds where a lead starts after a box); section: the text is a section's (a "Background: " or "Aftermath: "
    paragraph is one too), which is dropped when it lost its first words (a name in a template)."""
    pre = ''
    m = re.match(r'^(Background|Aftermath): ', text)
    if m:
        pre, text = m.group(0), text[m.end():]
    t = COORD_DEC.sub('\x00', COORD.sub('\x00', text))
    t = LOC_ONLY.sub('', t)             # 'It is located at <coordinates>.'
    t = LOC_EPI.sub('', t)              # ', and its epicenter was at <coordinates>, with a depth of 40 km'
    t = LOC_COP.sub(r'\1 ', t)          # 'Its epicenter was located at <coordinates>, at a depth of 30 km'
    t = LOC_AT.sub('', t).replace('\x00', '')   # '..., 297 km east of Jakarta, at <coordinates>.'
    t = scrub(INLINE.sub('', t))
    t = re.sub(r'\[\[(?:[^\]|]*\|)?([^\]|]*)\]\]', r'\1', t).replace('[[', '')   # '[[Kingdom of Hungary |Hungary]]'
    t = re.sub(r'^\|\s*[a-z_]+\s*=\s*(?:[a-z_]+\s*=\s*)*', '', t)              # '|campaignbox = campaignbox = The Battle'
    t = re.sub(r'^([A-Z][^,()]{2,60}?) pronunciation(?=, )', r'\1', t)            # 'San Nicolás de los Garza pronunciation, sometimes'
    t = re.sub(r'[,;]?\s*IPA:\s*\[[^\]]{1,60}\]', '', t)   # '(Russian: Тверь, IPA: [tvʲerʲ])'
    t = IPA_BRACKET.sub('', IPA_SLASH.sub(_ipa, t))   # 'Stockholm (/ˈstɒkhoʊ(l)m/) is', 'French: [ɡijom dy fa(j)i]'
    t = re.sub(r'\{\{efn\|[^(]*', ' ', t)
    t = re.sub(r',\s*pronounced\)\s+(?=\d)', '; ', t)      # 'Vespasianus, pronounced) 17 November 9 AD – 23 June 79)'
    t = re.sub(r',?\s*\bpronounced\s*(?=[;)])', '', t)      # 'in Welsh as Buddug, pronounced)'
    t = re.sub(r'\s*\b(?:[A-Z][\w-]+ ){0,3}[A-Z][\w-]+: or(?=[;)])|(?<=[\w.])\s+or(?=\))', '', t)  # '(Spanish: or)', 'PSOE or)', not 'Candide: or, The Optimist'
    for _ in range(3):    # 'Polish: Troki Polish:;' takes two
        t2 = re.sub(r'\s*(?:(?:[A-Z][\w-]+ ){0,3}(?:[A-Z][\w-]+|pronunciation)|local pronunciation|short|listen):\s*(?=[;),])', '', t)
        if t2 == t:
            break
        t = t2
    # 'Latin American Spanish:;' where the name or its sound was a template
    t = re.sub(r'\s*([;,])(?:\s*[;,])+', r'\1', t)             # ';;' and ',;' left behind
    t = re.sub(r'\(\s*[;,]\s*', '(', t)
    t = re.sub(r'\s*[;,]\s*\)', ')', t)
    t = re.sub(r'\s*\(\s*\)', '', t)                           # an empty pair of brackets, after pronunciations
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'(?<=\S) \)', ')', re.sub(r'\( (?=\S)', '(', t))   # '(Romanian: București )'
    t = re.sub(r'(?<=[\w)\]"”’]) +([.,;:!?])(?=\s|$)', r'\1', t)  # 'Salduie .' where an interlanguage mark was
    t = re.sub(r'[;,:]\s*(?=\.(?:\s|$))', '', t)               # 'local time;.'
    t = re.sub(r'(?<=[^\s.])\.\.(?=\s|$)', '.', t)              # 'the Azekah Inscription.. The battle' (not an ellipsis)
    t = re.sub(r'([)\]]);\s+(?=(?:was|is|were|are)\b)', r'\1 ', t)  # '(1868 – 1929); was' after a label went
    t = strip_box(t, title)
    for _ in range(3):
        t2 = LEAD_BOX.sub('', t)
        if t2 == t:
            break
        t = t2
    t = re.sub(r'^\[[^\]]{20,400}\]\s*', '', t)              # an editor's note opening a section
    t = re.sub(r'^((?:[A-Z][\w\'’-]+ ){1,3})\1(?:[\w\'’ -]{0,40} )?(?:\([A-Z][\w ]+\) )?(?=(?:The|A|An|On|In|During|After)\b)',
               '', t)                                       # 'Gippsland Gippsland (Australia) The Gippsland massacres'
    name = re.sub(r'\s*\([^)]*\)$', '', title or '').strip()
    if name and ' ' not in name and t.startswith(name + ' ' + name + ' '):
        t = t[len(name) + 1:]                               # 'Hamazi Hamazi or Khamazi (Sumerian: ...)'
    t = re.sub(r'^(?:[,;:]|\}\})\s+', '', t)                 # ', The Battle of Lubusz', '}} Banten invasions'
    t = re.sub(r'^(the|baron|count|king|queen|prince|princess|emperor|sultan|saint|sir|lord|duke) (?=[A-Z])',
               lambda m: m.group(1).capitalize() + ' ', t)  # 'the Battle of Lorca (1042) was'
    for _ in range(5):            # each cut can leave a new end to look at
        t0 = t
        t = close_quote(open_tail(trunc_end(t)))
        m = first_junk(t)
        if m:
            t = cut(t, m)
        elif not t.endswith('…'):
            for _ in range(3):    # a list of honours: '... Finland (1969). Empire of Iran: Commemorative Medal ...'
                t2 = cite_end(t)
                if t2 == t:
                    break
                t = t2
        t = unended(t)
        if t == t0:
            break
    if not t or ((pre or section) and not (t[0].isupper() or t[0].isdigit() or t[0] in '"“(‘\'¿¡#')):
        return ''                        # nothing left, or a section that lost its first words (a name in a template)
    return pre + t


def main(check=False):
    import gzip
    import json
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from common import DATA, read_json, write_json
    from build_writeups import date_flag
    dest = os.path.join(DATA, 'writeups')
    idx = read_json(os.path.join(dest, 'index.json'))
    n_par = n_drop = n_emptied = n_yd = 0
    changed = []
    for b in read_json(os.path.join(DATA, 'events', 'index.json'))['blocks']:
        path = os.path.join(dest, b['f'].replace('.json', '.json.gz'))
        if not os.path.exists(path):
            continue
        raw0 = gzip.decompress(open(path, 'rb').read())
        out = json.loads(raw0)
        events = {e['i']: e for e in read_json(os.path.join(DATA, 'events', b['f']))['events']}
        for i in list(out):
            r = out[i]
            if r.get('k') == 1:
                continue
            paras = r['p'] if isinstance(r['p'], list) else [r['p']]
            new = [clean(t, r['s'][0][0], section=k > 0) for k, t in enumerate(paras)]
            if new == paras:
                continue
            n_par += sum(1 for x, y in zip(paras, new) if x != y)
            n_emptied += sum(1 for k, y in enumerate(new) if k and not y)
            if not new[0]:
                del out[i]
                n_drop += 1
                continue
            r['p'] = [y for y in new if y]
            yd = i in events and date_flag(' '.join(r['p']), events[i])
            if bool(r.get('yd')) != bool(yd):
                n_yd += 1
            if yd:
                r['yd'] = 1
            else:
                r.pop('yd', None)
        raw = json.dumps(out, ensure_ascii=False, separators=(',', ':')).encode()
        if raw == raw0:
            continue
        changed.append(os.path.basename(path))
        if check:
            continue
        if out:
            gz = gzip.compress(raw, compresslevel=9, mtime=0)
            with open(path, 'wb') as g:
                g.write(gz)
            idx[b['f']] = {'n': len(out), 'kb': len(gz) // 1024}
        else:
            os.remove(path)
            idx.pop(b['f'], None)
    if changed and not check:
        write_json(os.path.join(dest, 'index.json'), idx)
    print(f'excerpts: {n_par} paragraph(s) cleaned, {n_emptied} section(s) left empty and dropped, '
          f'{n_drop} excerpt(s) dropped (no prose left in the lead), {n_yd} "dates may differ" mark(s) changed; '
          f'{len(changed)} block(s) {"would change" if check else "changed"}')


if __name__ == '__main__':
    import sys
    main(check='--check' in sys.argv)
