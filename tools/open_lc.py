#!/usr/bin/env python3
"""Births and deaths of actors, film and theatre people, writers, musicians, artists, scientists and athletes from
the Library of Congress Name Authority File ("The Library of Congress has prepared this linked data system and is
making it available as a public domain data set", https://id.loc.gov/about/).

Two steps. The first reads the bulk files, fetched with tools/context/fetch_pages.py from
https://id.loc.gov/download/ (names.madsrdf.jsonld.gz, 4.6 GB, one record a line; subjects.skosrdf.jsonld.gz and
demographicTerms.skosrdf.jsonld.gz for the names of occupations), and keeps small files in OUT:

    python3 -I tools/open_lc.py --extract lc_names.raw lc_subjects.raw lc_demog.raw OUT

    people.jsonl    persons whose record gives a place of birth or death
    places.jsonl    the file's own place names by number ("n79021394": "Chicago (Ill.)")
    meetings.jsonl, orgs.jsonl   named meetings, and bodies with a founding date (for later use)

The second writes the records:

    python3 -I tools/open_lc.py OUT tools/curated/added/open_lc.json --data data [--report]

Who is taken: a person whose record cites Wikipedia or the Internet Movie Database among its sources (the only
sign of note the file has), with an occupation this map has a topic for, a birth or death date written plainly
(a year, a month or a day; none marked uncertain) that agrees with the dates in the name heading, and a place of
that birth or death that is a town we can find: "Chicago (Ill.)" in tools/curated/places_us.json, "Utrecht
(Netherlands)" among the towns of that country, a district such as "Brooklyn (New York, N.Y.)" at its town.
Left out: a person whose birth or death we already have (the same name within a year), and, beyond YEAR_CAP births
and YEAR_CAP deaths a year for each topic (THIN_CAP for film and television, theatre and sport, which have the
least in the data), the records with the fewest sources and name variants.
Records are 'tp3b…' (birth) and 'tp3d…' (death) with the record's number.

Two more kinds come from the same file. Named events ('tp3m…'): a meeting heading that carries its year and place,
"Olympic Games (23rd : 1984 : Los Angeles, Calif.)", where the name is a festival, an exhibition, a fair or a
sporting event (not a conference) and the place is a town we can find, at most MEET_CAP a year; any meeting whose
record cites Wikipedia (a peace conference, a church council, a march), filed under politics or religion where its
name says so; and science congresses, at most SCI_CAP a year and SCI_TOWN in one town. Foundings
('tp3o…'): a body whose record gives the date it was established and a town as its place, and that is either
of a kind this map has a topic for (a theatre company, a film studio, a publisher, a museum, a musical group, a
sports team …) or cites Wikipedia or has ORG_SOURCES sources; a body under another (a department, a committee) is
left out.

Events ('tp3e…') come from the Library's subject headings (subjects.skosrdf.jsonld.gz, extracted with
--extract-events lc_subjects.raw OUT into OUT/events.jsonl): a heading that names a dated event, its town and its
state or country, "Centralia Massacre, Centralia, Wash., 1919" or "Lens, Battle of, Lens, France, 1917", of one
year or a span of at most SH_SPAN years, filed by the word of its name that says what happened (a battle, a strike,
a massacre, a fire, a trial …; SH_KIND). Left out: a heading with no town (a state or a country only), one whose
town we cannot find, and one we already have (a record of ours near the town within a year whose name has the
longest word of the heading's name or of one of its other names).
"""
import collections
import gzip
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

YEAR_CAP = 30            # births (and deaths) a year for each topic ...
THIN_CAP = 60            # ... and for the topics with the least in the data: film and television, theatre, sport
THIN = ('screen', 'stage', 'sport')
MEET_CAP = 60
MEET = (('sport', r'olympi|\bgames\b|championship|tournament|world cup|\bcup\b|grand prix|marathon|regatta|'
                  r'spartakiad|universiade|\brace\b|derby', None),
        ('screen', r'film|cinema|kino|television|animation', None),
        ('music', r'music|jazz|song|\bopera|eurovision|eisteddfod|choir|choral|piano|folk|blues|rock|organ\b|'
                  r'musik|musique|sängerfest|saengerfest|concours', None),
        ('stage', r'theat|drama|dance|ballet|puppet|circus|mime', None),
        ('books', r'book fair|buchmesse|literary|literature|poetry|poesie|writers|eisteddfod|salon du livre', None),
        ('art', r'exhibition|bienn|trienn|\bsalon\b|\bart\b|\barts\b|sculpture|photograph|architecture|'
                r'design|documenta|kunst|quadrienn|world.s fair|weltausstellung|expo \d|'
                r'exposition (universelle|internationale|coloniale)|'
                r'(international|centennial|world|colonial|universal|industrial) exposition',
         r'materials|technology|engineering|medical|dental|trade'))
MEET_KIND = re.compile(r'festival|exhibition|exposition|world.s fair|\bexpo\b|olympi|\bgames\b|championship|'
                       r'tournament|bienn|trienn|quadrienn|world cup|\bcup\b|eisteddfod|grand prix|marathon|'
                       r'regatta|jamboree|\bfair\b|\bsalon\b|documenta|spartakiad|universiade|festspiele|'
                       r'buchmesse|weltausstellung|sängerfest|saengerfest', re.I)
NOT_MEET = re.compile(r'conference|congress|symposi|workshop|seminar|colloqu|meeting|assembly|convention|synod|'
                      r'council|committee|kongress|tagung|congreso|convegno|forum|summit|session|institute|'
                      r'lecture|trade fair|job fair|science fair|career', re.I)
SCI_CAP, SCI_TOWN = 40, 3     # science congresses a year, and in one town in a year
SCI = re.compile(r'mathemat|physic|chemi|astronom|biolog|genetic|medic|surg|patholog|geolog|oceanograph|'
                 r'meteorolog|engineer|comput|informatic|electron|nuclear|quantum|crystallograph|zoolog|botan|'
                 r'ecolog|neuro|pharmac|statistic|aeronaut|astronaut|optic|laser|semiconductor|polymer|'
                 r'thermodynam|seismolog|virolog|immunolog|cardiol|oncolog|radiolog|psycholog|scien', re.I)
NOT_SCI = re.compile(r'business|marketing|management|trade|bank|account|\btax|\blaw\b|legal|education|teach|'
                     r'library|librar|social science|political science|veterinar|nursing', re.I)
CONF = re.compile(r'conference|congress|symposi|colloqu|workshop|seminar|meeting|kongress|tagung|congreso|'
                  r'convegno|congr[eè]s', re.I)
CHURCH = re.compile(r'synod|sobor|ecumenical|church council|concilium|\bcouncil of\b', re.I)
PUBLIC = re.compile(r'conference|congress|convention|assembly|summit|march\b|rally|negotiation|treaty|peace', re.I)
ORG_SOURCES = 5      # a body that matches no topic is taken when it cites Wikipedia or has this many sources
ORG = (('music', r'musical group|rock group|choir|chamber music|gospel group|vocal group|early-music|orchestra|'
                 r'conservator|record label|music publisher|string quartet|\bbands?\b|opera compan|jazz|'
                 r'sound recording', None),
       ('screen', r'motion picture|television|radio station|radio broadcasting|film|animation studio', None),
       ('stage', r'theatrical compan|theater|theatre|dance compan|ballet compan|opera compan|circus|puppet', None),
       ('books', r'publisher|publishing|small press|printer|librar|bookseller|newspaper|periodical', r'music'),
       ('art', r'museum|art galler|architectural firm|art center|art school|artist|photograph', None),
       ('science', r'research institute|observator|laborator|scientific societ|botanical garden|\bzoo', None),
       ('sport', r'\bteams?\b|sports club|athletic club|football club|soccer|baseball|basketball|hockey|'
                 r'cricket club|rugby|olympic committee|racetrack|stadium', None))
SRCN = 'Library of Congress Name Authority File'
SH_SRCN = 'Library of Congress Subject Headings'
# events in the subject headings: "Centralia Massacre, Centralia, Wash., 1919", "Cambrai, Battle of, Cambrai, France,
# 1918"; the year (or a span of at most SH_SPAN years) ends the heading, the town and its state or country before it
SH_YEAR = re.compile(r'(\d{3,4})(?:-(\d{2,4}))?$')
SH_SPAN = 3
SH_INVERTED = re.compile(r'(?:\d+(?:st|nd|rd|th) )?(?:Battle|Siege|Sack|Raid|Capture|Bombardment|Burning|Storming|'
                         r'Relief|Fall|Massacre|Destruction|Occupation|Defense|Defence|Evacuation)(?: of| on| at)$')
# (type, words of the name), the first that matches; a heading that matches none is left out
SH_KIND = (('battle', r'Battle|Siege|Sack|Raid|Capture|Bombardment|Storming|Relief|Landing|Assault|Ambush|Skirmish|'
                      r'Engagement|Defen[cs]e|Fall'),
           ('war', r'Campaign|Expedition|Invasion|Operation|Occupation|War'),
           ('epidemic', r'Epidemic|Plague|Outbreak'),
           ('disaster', r'Earthquakes?|Floods?|Fire|Disaster|Explosion|Collapse|Crash|Accident|Shipwreck|Wreck|'
                        r'Hurricane|Typhoon|Cyclone|Tornado|Eruption|Tsunami|Avalanche|Landslide|Blizzard|Storm|'
                        r'Famine|Sinking|Derailment|Spill|Leak|Burning|Destruction'),
           ('violence', r'Massacre|Shooting|Shootings|Bombings?|Lynching|Murders?|Assassination|Attacks?|Pogrom|'
                        r'Killings|Hijacking|Kidnapping|Hostage'),
           ('revolt', r'Rebellion|Revolt|Uprising|Mutiny|Insurrection|Revolution|Coup|Putsch|Rising|Riots?|'
                      r'Strikes?|Lockout|Demonstrations?|Protests?|March|Sit-in|Boycott|Occupation'),
           ('politics', r'Trials?|Affair|Conspiracy|Scandal|Crisis|Referendum|Election|Purge'),
           ('religion', r'Disputation|Colloquy|Synod|Council'))
SH_WEAK = (('other', r'Incident'),)          # taken only when no other word of the name says what happened
SH_NOT = re.compile(r'\b(period|era|dynasty|reign|age)\b', re.I)
SH_TOPIC = (('stage', r'theat|opera house|circus|music hall|vaudeville'), ('screen', r'cinema|movie|film\b'),
            ('sport', r'stadium|olympic|football|soccer|baseball|racetrack|speedway|grand prix'),
            ('music', r'concert|music festival|nightclub'))
MONTHS = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
          'November', 'December')
# topic, the occupations it takes, the occupations it does not
TOPIC = (('screen', r'\bactor|actress|motion picture|television|screenwrit|scriptwrit|cinematograph|\banimators?\b|'
                    r'\bfilm|radio |radio$|broadcaster|comedian|newscaster|stunt',
          r'cultural animator'),
         ('stage', r'dramatist|theatrical|dancer|choreograph|theat|playwright|librettist|circus|ballet|puppeteer|'
                   r'magician|\bopera\b|comedian|\bmimes?\b|\bstage|acrobat|clown|entertainer',
          r'motion picture theater'),
         ('music', r'composer|singer|musician|pianist|conductor|lyricist|guitarist|organist|violinist|arranger|'
                   r'drummer|saxophon|sound recording|soprano|tenor|bariton|cellist|trumpet|songwriter|bassist|'
                   r'flutist|disc jockey|rapper|music|bandleader|harp|clarinet|trombon|percussion|vocalist|'
                   r'banjo|fiddle|accordion|mezzo|contralto|oboist|instrument|sound engineer|'
                   r'(keyboard|horn|flute|harmonica|cornet|oboe|synthesizer|viola?|recorder|ukulele|bandoneon|lute|'
                   r'bagpipe|sitar|mandolin|tuba|bassoon|piccolo|zither|dulcimer|theorbo|gamba) player', None),
         ('books', r'author|poet|novelist|journalist|writer|editor|translator|essayist|publisher|biographer|'
                   r'librarian|bookseller|columnist|satirist|printer|lexicograph|storyteller|humorist|diarist',
          r'motion picture|film|television|screen|radio|song|music|script|hymn'),
         ('art', r'artist|painter|illustrator|photographer|architect|sculptor|cartoonist|designer|printmaker|'
                 r'art historian|potter|engraver|etcher|calligrapher|lithographer|ceramic|goldsmith|silversmith|'
                 r'muralist|weaver|glass|art museum curator|art dealer|art critic',
          r'martial|makeup|artists\' model|game design|naval architect'),
         ('science', r'mathematician|physicist|chemist|botanist|engineer|geologist|astronom|biologist|zoologist|'
                     r'physician|scientist|inventor|astronaut|naturalist|surgeon|entomolog|ornitholog|paleontolog|'
                     r'meteorolog|geneticist|explorer|geograph|cartograph|anatomist|pharmac|neurolog|ecologist|'
                     r'oceanograph|aerospace|programmer|statistician|biochem|microbiolog|physiolog|seismolog|'
                     r'astrophys|bacteriolog|pathologist|aviator|air pilot|nurse|dentist|veterinar|psychiatrist',
          r'(political|social|policy|library|information) scientist|sound engineer|recording engineer'),
         ('sport', r'athlete|(soccer|baseball|football|basketball|chess|cricket|hockey|tennis|rugby|golf|volleyball|'
                   r'handball|polo|lacrosse|badminton|squash|softball|snooker|billiard|curling|bowls) player|'
                   r'(football|basketball|soccer|baseball|hockey|rugby|skating|tennis|swimming|track|cricket|'
                   r'gymnastics|boxing|wrestling|volleyball) coach|coaches \(athletics\)|boxer|golfer|\brunner|'
                   r'swimmer|skater|cyclist|wrestler|olympic|mountaineer|racing|\bjockey|gymnast|skier|\bsport|'
                   r'umpire|fencer|\brower|martial|sprinter|quarterback|pitchers? \(|referee|surfer|climber|'
                   r'equestrian|weight lifter|bodybuilder|\barcher|hurdler|triathl|motorcyclist|footballer|'
                   r'cricketer|yachts|sumo|judo|karate',
          r'disc jockey'))
# the Library's abbreviations of the states, as its place names write them
LC_STATE = {'Ala.': 'AL', 'Alaska': 'AK', 'Ariz.': 'AZ', 'Ark.': 'AR', 'Calif.': 'CA', 'Colo.': 'CO', 'Conn.': 'CT',
            'Del.': 'DE', 'D.C.': 'DC', 'Fla.': 'FL', 'Ga.': 'GA', 'Hawaii': 'HI', 'Idaho': 'ID', 'Ill.': 'IL',
            'Ind.': 'IN', 'Iowa': 'IA', 'Kan.': 'KS', 'Ky.': 'KY', 'La.': 'LA', 'Me.': 'ME', 'Md.': 'MD',
            'Mass.': 'MA', 'Mich.': 'MI', 'Minn.': 'MN', 'Miss.': 'MS', 'Mo.': 'MO', 'Mont.': 'MT', 'Neb.': 'NE',
            'Nev.': 'NV', 'N.H.': 'NH', 'N.J.': 'NJ', 'N.M.': 'NM', 'N.Y.': 'NY', 'N.C.': 'NC', 'N.D.': 'ND',
            'Ohio': 'OH', 'Okla.': 'OK', 'Or.': 'OR', 'Pa.': 'PA', 'R.I.': 'RI', 'S.C.': 'SC', 'S.D.': 'SD',
            'Tenn.': 'TN', 'Tex.': 'TX', 'Utah': 'UT', 'Vt.': 'VT', 'Va.': 'VA', 'Wash.': 'WA', 'W. Va.': 'WV',
            'Wis.': 'WI', 'Wyo.': 'WY'}
# parts of countries the Library names in place of the country, and names our list of countries does not have
LC_LAND = {'England': 'GB', 'Scotland': 'GB', 'Wales': 'GB', 'Northern Ireland': 'GB', 'Russia': 'RU',
           'Russia (Federation)': 'RU', 'Korea (South)': 'KR', 'Korea (North)': 'KP', 'Czech Republic': 'CZ',
           'Ont.': 'CA', 'Québec': 'CA', 'B.C.': 'CA', 'Alta.': 'CA', 'Man.': 'CA', 'Sask.': 'CA', 'N.S.': 'CA',
           'N.B.': 'CA', 'N.L.': 'CA', 'P.E.I.': 'CA', 'N.S.W.': 'AU', 'Vic.': 'AU', 'Qld.': 'AU', 'W.A.': 'AU',
           'S. Aust.': 'AU', 'Tas.': 'AU', 'A.C.T.': 'AU', 'N.Z.': 'NZ', 'Burma': 'MM', 'Ivory Coast': 'CI',
           'Congo (Democratic Republic)': 'CD', 'Congo (Brazzaville)': 'CG', 'Bosnia and Herzegovina': 'BA',
           'Macedonia (Republic)': 'MK', 'North Macedonia': 'MK', 'Turkey': 'TR', 'Türkiye': 'TR', 'China': 'CN',
           'Taiwan': 'TW', 'Georgia (Republic)': 'GE', 'Ireland': 'IE', 'Netherlands': 'NL', 'P.R.': 'PR',
           'Korea': 'KR', 'R.S.F.S.R.': 'RU', 'S.A.': 'AU', 'N.T.': 'AU', 'Yukon': 'CA', 'N.W.T.': 'CA'}
CITY = {('New York', 'NY'): 'New York City', ('Washington', 'DC'): 'Washington'}


def lst(v):
    return v if isinstance(v, list) else ([] if v is None else [v])


def first_str(v):
    for a in lst(v):
        if isinstance(a, str):
            return a
        if isinstance(a, dict) and isinstance(a.get('@value'), str) and not a.get('@language'):
            return a['@value']
    return None


def extract(names, subjects, demog, out):
    os.makedirs(out, exist_ok=True)
    lab = {}
    for path in (subjects, demog):
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            for line in f:
                try:
                    g = json.loads(line)['@graph']
                except Exception:
                    continue
                for x in g:
                    i = x.get('@id', '')
                    if i.startswith('http://id.loc.gov/authorities/') and 'skos:prefLabel' in x:
                        p = lst(x['skos:prefLabel'])[0]
                        lab[i] = p['@value'] if isinstance(p, dict) else p
    files = {k: open(os.path.join(out, k + '.jsonl'), 'w', encoding='utf-8')
             for k in ('people', 'orgs', 'meetings', 'places')}
    keys = ('birthPlace', 'deathPlace', 'establishDate', 'ConferenceName', 'madsrdf:Geographic')
    n = kept = 0
    with gzip.open(names, 'rt', encoding='utf-8') as f:
        for line in f:
            n += 1
            if n % 1000000 == 0:
                print(n, kept, flush=True)
            if not any(k in line for k in keys):
                continue
            try:
                g = json.loads(line)['@graph']
            except Exception:
                continue
            by = {x.get('@id'): x for x in g if isinstance(x, dict)}

            def name_of(node, inner=None, depth=0):
                """the label of a node, of the node it points to, or of the heading it names by number"""
                if isinstance(node, str):
                    return node
                if not isinstance(node, dict) or depth > 3:
                    return None
                i = node.get('@id', '')
                if i.startswith('_:') and len(node) == 1:
                    node = by.get(i, node)
                if inner and inner in node:
                    return name_of(lst(node[inner])[0], None, depth + 1)
                v = node.get('rdfs:label') or node.get('madsrdf:authoritativeLabel')
                if v:
                    return first_str(v)
                i = node.get('@id', '')
                return lab.get(i) or (i if i.startswith('http') else None)

            def refs(v, inner=None):
                return [r for r in (name_of(a, inner) for a in lst(v)) if r]

            def date(v):
                a = lst(v)[0] if v else None
                return a.get('@value') if isinstance(a, dict) else a

            auth = rwo = None
            for x in g:
                t = lst(x.get('@type'))
                if 'madsrdf:Authority' in t and auth is None and \
                        str(x.get('@id', '')).startswith('http://id.loc.gov/authorities/names/'):
                    auth = x
                elif 'madsrdf:RWO' in t and rwo is None:
                    rwo = x
            if auth is None:
                continue
            t = lst(auth.get('@type'))
            label = first_str(auth.get('madsrdf:authoritativeLabel'))
            ident = auth['@id'].rsplit('/', 1)[-1]
            if 'madsrdf:Geographic' in t:
                files['places'].write(json.dumps({'id': ident, 'l': label}, ensure_ascii=False) + '\n')
                continue
            srcs = lst(auth.get('madsrdf:hasSource'))
            cites = ' | '.join(str(by.get(s.get('@id'), {}).get('madsrdf:citationSource', ''))
                               for s in srcs if isinstance(s, dict))
            r = rwo or {}
            row = {'id': ident, 'l': label, 'ns': len(srcs), 'nv': len(lst(auth.get('madsrdf:hasVariant'))),
                   'wiki': 'ikipedia' in cites, 'imdb': 'IMDb' in cites or 'nternet movie' in cites.lower(),
                   'mk': first_str(auth.get('bflc:marcKey')),
                   'occ': refs(r.get('madsrdf:occupation'), 'madsrdf:occupation'),
                   'foa': refs(r.get('madsrdf:fieldOfActivity'), 'madsrdf:fieldOfActivity'),
                   'loc': refs(r.get('madsrdf:associatedLocale')), 'desc': refs(r.get('madsrdf:entityDescriptor'))}
            if 'madsrdf:PersonalName' in t:
                if not (r.get('madsrdf:birthPlace') or r.get('madsrdf:deathPlace')):
                    continue
                row.update(bd=date(r.get('madsrdf:birthDate')), dd=date(r.get('madsrdf:deathDate')),
                           bp=refs(r.get('madsrdf:birthPlace')), dp=refs(r.get('madsrdf:deathPlace')))
                files['people'].write(json.dumps(row, ensure_ascii=False) + '\n')
            elif 'madsrdf:CorporateName' in t:
                if not r.get('madsrdf:establishDate'):
                    continue
                row.update(ed=date(r.get('madsrdf:establishDate')), td=date(r.get('madsrdf:terminateDate')))
                files['orgs'].write(json.dumps(row, ensure_ascii=False) + '\n')
            elif 'madsrdf:ConferenceName' in t:
                row.update(ed=date(r.get('madsrdf:establishDate')), sd=date(r.get('madsrdf:activityStartDate')))
                files['meetings'].write(json.dumps(row, ensure_ascii=False) + '\n')
            else:
                continue
            kept += 1
    for fh in files.values():
        fh.close()
    print('done', n, kept, flush=True)


def extract_events(subjects, out):
    """the subject headings that name a dated event (no subdivision) -> OUT/events.jsonl"""
    n = 0
    with gzip.open(subjects, 'rt', encoding='utf-8') as f, \
            open(os.path.join(out, 'events.jsonl'), 'w', encoding='utf-8') as fh:
        for line in f:
            try:
                g = json.loads(line)['@graph']
            except Exception:
                continue
            for x in g:
                i = str(x.get('@id', ''))
                if not i.startswith('http://id.loc.gov/authorities/subjects/') or 'skos:prefLabel' not in x:
                    continue
                p = lst(x['skos:prefLabel'])[0]
                label = p.get('@value') if isinstance(p, dict) else p
                if not isinstance(label, str) or '--' in label or not SH_YEAR.search(label) or ', ' not in label:
                    continue
                alt = [a.get('@value') if isinstance(a, dict) else a for a in lst(x.get('skos:altLabel'))]
                fh.write(json.dumps({'id': i.rsplit('/', 1)[-1], 'l': label,
                                     'alt': [a for a in alt if isinstance(a, str)]}, ensure_ascii=False) + '\n')
                n += 1
    print('events', n, flush=True)


def plain(t):
    """a heading without the combining half marks of the Library's romanisation (t︠s︡ -> ts), which few fonts
    draw"""
    return re.sub('[\ufe20-\ufe2f]', '', t) if isinstance(t, str) else t


def pkey(name):
    t = re.sub(r'\([^)]*\)', ' ', name)
    t = ''.join(c for c in unicodedata.normalize('NFKD', t) if not unicodedata.combining(c)).lower()
    return ' '.join(sorted(re.findall(r'[a-z0-9]+', t)))


def person_name(mk):
    """('First Last', (birth year, death year) as the heading gives them) from a heading's MARC key
    '1001 $aThomson, J. Edgar$q(John Edgar),$d1808-1874'; None for a king, a saint or a name with a title."""
    if not mk or not mk.startswith('100') or '$a' not in mk:
        return None
    sub = collections.defaultdict(list)
    for code, val in re.findall(r'\$(\w)([^$]*)', mk):
        sub[code].append(val.strip().rstrip(',').strip())
    if set(sub) - set('aqd') or len(sub['a']) != 1:
        return None
    a = sub['a'][0].rstrip('.') if re.search(r'\b[A-Z][a-z]+\.$', sub['a'][0]) is None else sub['a'][0]
    parts = [p.strip() for p in a.split(',')]
    if len(parts) == 2 and all(parts):
        name = f'{parts[1]} {parts[0]}'
    elif len(parts) == 1 and len(parts[0].split()) > 1:
        name = parts[0]
    else:
        return None
    if re.search(r'[\d\[\]]', name):
        return None
    m = re.match(r'(\d{4})?-(\d{4})?$', sub['d'][0]) if sub['d'] else None
    return name, ((int(m.group(1)) if m.group(1) else None, int(m.group(2)) if m.group(2) else None) if m else None)


def main():
    if '--extract-events' in sys.argv:
        a = sys.argv[sys.argv.index('--extract-events') + 1:]
        return extract_events(a[0], a[1])
    if '--extract' in sys.argv:
        a = sys.argv[sys.argv.index('--extract') + 1:]
        return extract(a[0], a[1], a[2], a[3])
    from open_data import Modern
    from open_more import Towns, key
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    modern, towns = Modern(data), Towns(data)
    here = os.path.dirname(os.path.abspath(__file__))
    us = collections.defaultdict(list)
    for city, st, lo, la, pop in json.load(open(os.path.join(here, 'curated', 'places_us.json'),
                                                encoding='utf-8'))['places']:
        us[(re.sub(r'^saint ', 'st ', key(city)), st)].append((pop or 0, lo, la))
    for v in us.values():
        v.sort(reverse=True)
    lands = dict(towns.countries)
    lands.update(LC_LAND)
    place_name = {}
    for line in open(os.path.join(src, 'places.jsonl'), encoding='utf-8'):
        r = json.loads(line)
        if isinstance(r['l'], str):
            place_name[r['id']] = r['l']

    def town_in(city, land):
        """(lon, lat, the land as written out) of a town in a state or country as the Library writes it"""
        city = re.sub(r'\s*\([^)]*\)$', '', city).strip()
        if land in LC_STATE:
            st = LC_STATE[land]
            v = us.get((re.sub(r'^saint ', 'st ', key(CITY.get((city, st), city))), st))
            return (v[0][1], v[0][2]) if v else None
        iso = lands.get(land)
        if not iso or iso == 'US':
            return None
        return towns.point(city, iso)

    def point(text):
        """(lon, lat, display name) of 'Chicago (Ill.)', 'Bar-le-Duc, France', 'Brooklyn (New York, N.Y.)'"""
        text = ' '.join(plain(text).split())
        m = re.match(r'(.+?) \((.+)\)$', text)
        if m:
            head, qual = m.group(1), m.group(2)
        elif ',' in text:
            head, qual = text.split(',', 1)[0].strip(), text.split(',', 1)[1].strip()
        else:
            return None
        if qual in LC_STATE or qual in lands:
            pt = town_in(head, qual)
            return (pt[0], pt[1], head) if pt else None
        if ',' in qual:                      # a district of a town, or a town with its county: 'New York, N.Y.'
            inner, land = [x.strip() for x in qual.rsplit(',', 1)]
            if land in LC_STATE or land in lands:
                pt = town_in(head, land)                 # 'Banbury (Oxfordshire, England)'
                if pt:
                    return pt[0], pt[1], head
                pt = town_in(inner, land)                # 'Brooklyn (New York, N.Y.)'
                if pt:
                    return pt[0], pt[1], f'{head}, {inner}'
        return None

    have = collections.defaultdict(set)
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if re.match(r'-?\d+_-?\d+\.json$', f):
            for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
                if e['t'] in ('birth', 'death') and not e['i'].startswith('tp3'):
                    have[(e['t'], e['y'])].add(pkey(re.sub(r'^(Birth|Death) of ', '', e['l'])))

    def known(kind, y, name):
        k = pkey(name)
        return any(k in have.get((kind, yy), ()) for yy in (y - 1, y, y + 1))

    stats = collections.Counter()
    cand = collections.defaultdict(list)
    for line in open(os.path.join(src, 'people.jsonl'), encoding='utf-8'):
        r = json.loads(line)
        if not (r['wiki'] or r['imdb']):
            continue
        r['mk'] = plain(r.get('mk'))
        occ = [plain(o) for o in r['occ'] if not o.startswith(('http', '_:'))]
        occ = list(collections.OrderedDict.fromkeys(o[0].upper() + o[1:] for o in occ if o))
        g = [t for t, pat, no in TOPIC
             if any(re.search(pat, o, re.I) and not (no and re.search(no, o, re.I)) for o in occ)]
        if not g:
            stats['no occupation with a topic'] += 1
            continue
        nm = person_name(r['mk'])
        if not nm:
            stats['no plain name'] += 1
            continue
        name, life = nm
        for kind, dk, pk, pre, li in (('birth', 'bd', 'bp', 'tp3b', 0), ('death', 'dd', 'dp', 'tp3d', 1)):
            if not r.get(pk):
                continue
            m = re.match(r'(\d{4})(?:-(\d\d))?(?:-(\d\d))?$', str(r.get(dk) or ''))
            if not m:
                stats[kind + ' with no plain date'] += 1
                continue
            y, mo, dd = int(m.group(1)), int(m.group(2) or 0), int(m.group(3) or 0)
            if y < 1 or y > 2026 or mo > 12 or dd > 31 or (life and life[li] not in (None, y)):
                stats[kind + ' date unlike the heading\'s'] += 1
                continue
            text = r[pk][0]
            if text.startswith('http'):
                text = place_name.get(text.rsplit('/', 1)[-1])
            pt = point(text) if text else None
            if not pt:
                stats[kind + ' with no town'] += 1
                continue
            if known(kind, y, name):
                stats[kind + ' already ours'] += 1
                continue
            cand[(kind, y)].append((r['ns'] + r['nv'], r['id'], name, occ, g, pt, mo, dd, pre))
    recs = []
    for (kind, y), v in cand.items():
        v.sort(key=lambda a: (-a[0], a[1]))
        seen, room = set(), collections.Counter()
        for n, ident, name, occ, g, pt, mo, dd, pre in v:
            if pkey(name) in seen:
                continue
            free = [t for t in g if room[t] < (THIN_CAP if t in THIN else YEAR_CAP)]
            if not free:
                stats[kind + ' over the year cap'] += 1
                continue
            room[free[0]] += 1
            seen.add(pkey(name))
            when = f'on {dd} {MONTHS[mo - 1]} {y}' if mo and dd else f'in {MONTHS[mo - 1]} {y}' if mo else f'in {y}'
            e = {'i': pre + ident, 'l': f'{"Birth" if kind == "birth" else "Death"} of {name}', 'y': y, 't': kind,
                 's': 2 if n >= 25 else 1, 'src': f'https://id.loc.gov/authorities/names/{ident}.html', 'srcn': SRCN,
                 'ds': 'public domain',
                 'd': f'{name} {"was born" if kind == "birth" else "died"} in {pt[2]} {when}. The Library of '
                      f'Congress name authority file gives the occupation{"s" if len(occ) > 1 else ""}: '
                      f'{"; ".join(occ[:5])}.',
                 'lo': round(pt[0], 3), 'la': round(pt[1], 3), 'loc': pt[2], 'g': g}
            if mo:
                e['m'] = mo
            if mo and dd:
                e['dd'] = dd
            mc = modern.near(pt[0], pt[1])
            if mc:
                e['mc'] = mc
            recs.append(e)
            stats[kind] += 1
    # ---- named events: 'Olympic Games (23rd : 1984 : Los Angeles, Calif.)'
    ours = collections.defaultdict(list)
    for f in os.listdir(d):
        if re.match(r'-?\d+_-?\d+\.json$', f):
            for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
                if e.get('lo') is not None and not e['i'].startswith('tp3'):
                    ours[e['y']].append((e['lo'], e['la'], e['l'].lower()))

    def have_near(y, lo, la, word, deg=1.5):
        return any(abs(a[0] - lo) <= deg and abs(a[1] - la) <= deg and word in a[2] for a in ours.get(y, ()))

    def sub(mk):
        got = collections.defaultdict(list)
        for code, val in re.findall(r'\$(\w)([^$]*)', mk or ''):
            got[code].append(val.strip())
        return got

    mcand = collections.defaultdict(list)
    for line in open(os.path.join(src, 'meetings.jsonl'), encoding='utf-8'):
        r = json.loads(line)
        mk, head = plain(r.get('mk')) or '', plain(r.get('l'))
        if not mk.startswith('111') or not isinstance(head, str):
            continue
        sf = sub(mk)
        if set(sf) - set('andc') or not (sf['a'] and sf['d'] and sf['c']):
            continue
        name = re.sub(r'\s*\((Exhibition|Festival|Event|Competition|Fair)\)$', '', sf['a'][0].strip(' .,:('))
        name = name.replace('--', '–')          # the Library writes a dash as two hyphens
        my = re.search(r'(?<!\d)(1[0-9]{3}|20[0-2][0-9])(?!\d)', sf['d'][0])
        if not name or not my:
            continue
        g = [t for t, pat, no in MEET if re.search(pat, name, re.I) and not (no and re.search(no, name, re.I))]
        if MEET_KIND.search(name) and not NOT_MEET.search(name):
            cls = 'k'                       # a festival, an exhibition, a fair, a games …
            if not g:
                stats['event of no topic'] += 1
                continue
        elif r.get('wiki'):
            cls = 'w'                       # any meeting the record ties to a Wikipedia article
        elif CONF.search(name) and SCI.search(name) and not NOT_SCI.search(name):
            cls, g = 's', ['science']       # a science congress
        else:
            continue
        if cls != 'k' and SCI.search(name) and not NOT_SCI.search(name) and 'science' not in g:
            g = g + ['science']
        y = int(my.group(1))
        where = re.sub(r'\)\.?$', '', sf['c'][0]).split(';')[0].strip()
        pt = point(where)
        if not pt:
            stats['event with no town'] += 1
            continue
        word = max(re.findall(r'[a-zà-ÿ]+', name.lower()), key=len)
        if have_near(y, pt[0], pt[1], word):
            stats['event already ours'] += 1
            continue
        num = re.sub(r'[^0-9A-Za-z ]', '', sf['n'][0]).strip() if sf['n'] else ''
        mcand[(y, cls)].append((r['ns'] + r['nv'] + 3 * r['wiki'], r['id'], name, num, head, g, pt, where))
    for (y, cls), v in mcand.items():
        v.sort(key=lambda a: (-a[0], a[1]))
        cap = {'k': MEET_CAP, 's': SCI_CAP}.get(cls, len(v))
        seen, town, took = set(), collections.Counter(), 0
        for n, ident, name, num, head, g, pt, where in v:
            if took >= cap:
                stats[f'event over the year cap ({cls})'] += 1
                continue
            if (pkey(name), round(pt[0]), round(pt[1])) in seen:
                continue
            if cls == 's' and town[pt[2]] >= SCI_TOWN:
                continue
            seen.add((pkey(name), round(pt[0]), round(pt[1])))
            town[pt[2]] += 1
            took += 1
            stats[f'event ({cls})'] += 1
            if cls == 'w' and CHURCH.search(name):
                t = 'religion'
            elif cls == 'w' and PUBLIC.search(name) and 'science' not in g:
                t = 'politics'
            elif cls == 'k' and g != ['sport']:
                t = 'culture'
            elif cls == 'w' and g and g != ['sport'] and 'science' not in g:
                t = 'culture'
            else:
                t = 'other'
            label = name + (f' ({num})' if num and not num.isdigit() else '')
            if len(label) > 100:
                label = label[:98].rsplit(' ', 1)[0] + '…'
            e = {'i': 'tp3m' + ident, 'l': label, 'y': y, 't': t, 's': 2 if cls == 'w' else 1,
                 'src': f'https://id.loc.gov/authorities/names/{ident}.html', 'srcn': SRCN, 'ds': 'public domain',
                 'd': f'Held in {where} in {y}. The Library of Congress name authority file has the heading '
                      f'“{head}”.',
                 'lo': round(pt[0], 3), 'la': round(pt[1], 3), 'loc': pt[2]}
            if g:
                e['g'] = g
            mc = modern.near(pt[0], pt[1])
            if mc:
                e['mc'] = mc
            recs.append(e)
            stats['event'] += 1

    # ---- events of the subject headings: 'Centralia Massacre, Centralia, Wash., 1919'
    ev_path = os.path.join(src, 'events.jsonl')
    sh_seen = set()
    for line in (open(ev_path, encoding='utf-8') if os.path.exists(ev_path) else ()):
        r = json.loads(line)
        head = ' '.join(plain(r['l']).split())
        parts = head.split(', ')
        my = SH_YEAR.match(parts[-1])
        if not my or len(parts) < 3:
            continue
        y0 = int(my.group(1))
        if my.group(2):
            y1 = my.group(2)
            y1 = int(str(y0)[:len(str(y0)) - len(y1)] + y1)
            if not 0 <= y1 - y0 <= SH_SPAN:
                stats['heading over a span of years'] += 1
                continue
        if y0 > 2026:
            continue
        if SH_INVERTED.match(parts[1]):
            name, places = f'{parts[1]} {parts[0]}', parts[2:-1]
        else:
            name, places = parts[0], parts[1:-1]
        if SH_NOT.search(name):
            continue
        best = None
        for kinds in (SH_KIND, SH_WEAK):
            for t, pat in kinds:
                for m in re.finditer(r'\b(?:' + pat + r')\b', name):
                    if best is None or m.end() > best[0]:
                        best = (m.end(), t)
            if best:
                break
        if best is None:
            stats['heading of no kind'] += 1
            continue
        t = best[1]
        if len(places) < 2:
            stats['heading with no town'] += 1
            continue
        where = ', '.join(places)
        pt = point(where)
        if not pt:
            stats['heading with a town we cannot find'] += 1
            continue
        alt = []
        for a in r.get('alt') or []:
            a = ' '.join(plain(a).split())
            if '--' in a:
                continue
            a = re.sub(r', [^,]*\d{3,4}(?:-\d{2,4})?$', '', a)          # the year
            for p in reversed(places):                                    # the place, as the heading has it
                a = re.sub(r', ' + re.escape(p) + r'$', '', a)
            if a and a != name and a not in alt and a != parts[0]:
                alt.append(a)
        # already ours: a record of ours that year or the next or last, near the town, has the longest word of the
        # name or of one of its other names
        common = ('battle', 'siege', 'massacre', 'strike', 'disaster', 'trial', 'riot', 'riots', 'raid', 'bombing',
                  'incident', 'operation', 'uprising', 'rebellion')
        words = {max([w for w in re.findall(r'[a-zà-ÿ]+', n.lower()) if w not in common and len(w) > 3] or [''],
                     key=len) for n in [name] + alt} - {''}
        if not words or any(have_near(yy, pt[0], pt[1], w) for yy in (y0 - 1, y0, y0 + 1) for w in words) \
                or (pkey(name), y0) in sh_seen:
            stats['heading already ours'] += 1
            continue
        sh_seen.add((pkey(name), y0))
        g = [k for k, pat in SH_TOPIC if re.search(pat, name, re.I)]
        when = parts[-1]
        label = f'{name} ({pt[2]})' if pt[2].lower() not in name.lower() else name
        d = (f'{name}: an event at {where} in {when.replace("-", "–")}, as the Library of Congress subject heading '
             f'“{head}” names it.')
        if alt:
            d += ' The heading also records it as ' + '; '.join(f'“{a}”' for a in alt[:3]) + '.'
        e = {'i': 'tp3e' + r['id'], 'l': label, 'y': y0, 't': t, 's': 1,
             'src': f'https://id.loc.gov/authorities/subjects/{r["id"]}.html', 'srcn': SH_SRCN,
             'ds': 'public domain', 'd': d, 'lo': round(pt[0], 3), 'la': round(pt[1], 3), 'loc': pt[2]}
        if g:
            e['g'] = g
        mc = modern.near(pt[0], pt[1])
        if mc:
            e['mc'] = mc
        recs.append(e)
        stats['subject heading event'] += 1

    # ---- foundings: a body with the date it was established and a town
    oseen = set()
    for line in open(os.path.join(src, 'orgs.jsonl'), encoding='utf-8'):
        r = json.loads(line)
        mk, head = plain(r.get('mk')) or '', plain(r.get('l'))
        if not mk.startswith('110') or not isinstance(head, str):
            continue
        sf = sub(mk)
        if set(sf) - set('a') or len(sf['a']) != 1:
            continue                                  # a body under another body
        m = re.match(r'(\d{4})(?:-(\d\d))?(?:-(\d\d))?$', str(r.get('ed') or ''))
        if not m:
            continue
        y, mo, dd = int(m.group(1)), int(m.group(2) or 0), int(m.group(3) or 0)
        if y < 1 or y > 2026 or mo > 12 or dd > 31:
            continue
        kinds = [plain(k) for k in r['desc'] + r['foa'] if not k.startswith(('http', '_:'))]
        qual = re.search(r'\(([^()]*)\)$', head)
        text = ' ; '.join(kinds + ([qual.group(1)] if qual else []))
        g = [t for t, pat, no in ORG if re.search(pat, text, re.I) and not (no and re.search(no, text, re.I))]
        if not g and not (r.get('wiki') or (r.get('ns') or 0) >= ORG_SOURCES):
            stats['body of no topic, with few sources'] += 1
            continue
        pt = where = None
        for loc in r['loc']:
            where = place_name.get(loc.rsplit('/', 1)[-1]) if loc.startswith('http') else loc
            pt = point(where) if where else None
            if pt:
                break
        if not pt:
            stats['body with no town'] += 1
            continue
        name = re.sub(r'\s*\([^()]*\)$', '', head).strip().replace('--', '–')
        word = max(re.findall(r'[a-zà-ÿ0-9]+', name.lower()) or [''], key=len)
        if not word or have_near(y, pt[0], pt[1], word) or (pkey(name), y) in oseen:
            stats['body already ours'] += 1
            continue
        oseen.add((pkey(name), y))
        when = f'on {dd} {MONTHS[mo - 1]} {y}' if mo and dd else f'in {MONTHS[mo - 1]} {y}' if mo else f'in {y}'
        e = {'i': 'tp3o' + r['id'], 'l': f'{name} founded ({pt[2]})', 'y': y, 't': 'founding', 's': 1,
             'src': f'https://id.loc.gov/authorities/names/{r["id"]}.html', 'srcn': SRCN, 'ds': 'public domain',
             'd': f'{name} was established {when}, in {pt[2]}, as the Library of Congress name authority file '
                  f'records' + (f' (it files the body under: {"; ".join(kinds[:4])})' if kinds else '') + '.',
             'lo': round(pt[0], 3), 'la': round(pt[1], 3), 'loc': pt[2]}
        if g:
            e['g'] = g
        if mo:
            e['m'] = mo
        if mo and dd:
            e['dd'] = dd
        mc = modern.near(pt[0], pt[1])
        if mc:
            e['mc'] = mc
        recs.append(e)
        stats['founding'] += 1

    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps({'source': 'Library of Congress Name Authority File and Subject Headings (public '
                             'domain), https://id.loc.gov/download/, as tools/open_lc.py reads them', 'events': recs},
                            ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'records;', dict(stats))
    print(collections.Counter(e['i'][:4] for e in recs).most_common())
    if '--report' in sys.argv:
        print(sorted(collections.Counter(e['y'] // 100 * 100 for e in recs).items()))
        print(collections.Counter(e.get('mc') for e in recs).most_common(15))
        print(collections.Counter(t for e in recs for t in e['g']).most_common())
        print('ids unique', len({e['i'] for e in recs}) == len(recs))
        import random
        random.seed(5)
        for e in random.sample([e for e in recs if e['i'][3] == 'm'], 12) + random.sample([e for e in recs if e['i'][3] == 'o'], 12) + random.sample(recs, 4):
            print(e['y'], e.get('m'), e.get('dd'), e['l'], '|', e['d'], '|', e['lo'], e['la'], e.get('mc'), e['g'])


if __name__ == '__main__':
    main()
