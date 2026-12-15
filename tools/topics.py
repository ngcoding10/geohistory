"""Topics: tag the events about sport, music, theatre and dance, film/TV/radio, books and the press, art and
architecture, and science and technology, for the app's "Show only" switch.

A topic is read from the event's own words: its name, its one-line description and its Wikipedia title (for a
birth or death, the person's description as Wikidata gives it: "French composer (1842-1912)"). The rules are
the regular expressions below; nothing else is inferred. An event may have several topics (a "pianist and
composer" is music; a "painter, poet and printmaker" is art and books). Wars, battles, rulers, states and
treaties are never tagged: their words ("theatre of war", "Football War") describe something else. An event
that sets its own topics ("g" in tools/curated/event_overrides.json, or a curated event) keeps them.

Writes "g" (a list of topic keys) into data/events/*.json (events and ongoing rows) and data/topics.json:
{topic: {"n": count, "years": [[year, count], ...]}} for the app's "nearby years with ..." links.

Usage: python3 -s tools/topics.py [--check]
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, read_json, write_json  # noqa: E402

TOPICS = ['sport', 'music', 'stage', 'screen', 'books', 'art', 'science']
SKIP_TYPES = {'war', 'battle', 'ruler', 'state', 'treaty', 'revolt'}
PEOPLE = {'birth', 'death'}

W = lambda s: re.compile(r'(?<![\w-])(?:' + s + r')(?![\w-])', re.I)   # noqa: E731

# people: the occupation words of the description
P = {
    'sport': W(r'(?:association )?football(?:er| player)|soccer player|cricketer|baseball player|basketball player|'
               r'tennis player|golfer|rugby (?:union |league )?player|boxer|wrestler|athlete|sprinter|runner|marathoner|'
               r'cyclist|racing driver|racecar driver|jockey|swimmer|gymnast|figure skater|skier|chess (?:player|grandmaster)|'
               r'mountaineer|olympi(?:c|an)[\w ]*|sportsman|sportswoman|sports? (?:executive|official|journalist)|'
               r'(?:football|basketball|baseball|cricket) (?:coach|manager)|ice hockey player|volleyball player|'
               r'handball player|fencer|rower|weightlifter|martial artist|bodybuilder|footballer'),
    'music': W(r'composer|musician|singer(?:-songwriter)?|songwriter|pianist|violinist|cellist|organist|guitarist|'
               r'drummer|bassist|harpsichordist|lutenist|conductor|bandleader|rapper|vocalist|tenor|soprano|baritone|'
               r'mezzo-soprano|contralto|opera singer|music(?:al)? (?:theorist|producer)|musicologist|trumpeter|'
               r'saxophonist|clarinetist|flautist|record producer|DJ|disc jockey|troubadour|minstrel|choreographer and composer'),
    'stage': W(r'playwright|dramatist|stage actor|stage actress|ballet dancer|dancer|choreographer|ballerina|'
               r'theatre (?:director|manager|producer)|theater (?:director|manager|producer)|impresario|comedian|'
               r'circus performer|magician|mime|puppeteer'),
    'screen': W(r'film (?:director|producer|actor|actress|maker)|filmmaker|screenwriter|cinematographer|'
                r'television (?:presenter|host|personality|producer|actor|actress)|TV (?:presenter|host|personality)|'
                r'radio (?:presenter|host|personality)|broadcaster|animator|voice actor|voice actress|YouTuber|'
                r'(?<!stage )actor|(?<!stage )actress'),
    'books': W(r'writer|novelist|poet(?:ess)?|author|essayist|short story writer|journalist|editor|publisher|'
               r'lexicographer|literary critic|children\'s writer|science fiction writer|translator|satirist|'
               r'columnist|librettist|biographer|memoirist|diarist|printer'),
    'art': W(r'painter|sculptor|artist|architect|printmaker|engraver|illustrator|photographer|cartoonist|'
             r'ceramicist|potter|goldsmith|designer|calligrapher|muralist|art historian|art collector|art dealer'),
    'science': W(r'scientist|physicist|chemist|mathematician|astronomer|biologist|botanist|zoologist|geologist|'
                 r'naturalist|inventor|engineer|physician|surgeon|anatomist|geneticist|biochemist|microbiologist|'
                 r'computer scientist|economist|psychologist|neuroscientist|astrophysicist|cosmologist|astronaut|'
                 r'cosmonaut|aviator|aviation pioneer|polymath|statistician|meteorologist|entomologist|pharmacologist'),
}

# other events: words of the name, description and Wikipedia title
E = {
    'sport': W(r'olympics?|olympic games|paralympics?|winter games|summer games|world cup|fifa|uefa|football|soccer|'
               r'cricket|test match|baseball|world series|basketball|nba|tennis|wimbledon|golf|rugby|boxing|'
               r'heavyweight|marathon|grand prix|formula one|tour de france|giro d\'italia|chess championship|'
               r'world chess|super bowl|stadium|athletics|sports?|racecourse|horse race|kentucky derby|epsom derby|'
               r'regatta|boat race|commonwealth games|asian games|pan american games|cycling|ice hockey|stanley cup|'
               r'first ascent|summit of (?:mount )?everest|f\.c\.|football club|grand slam|motor race|'
               r'(?:world|european|national) championships?|copa américa|africa cup of nations|cup final|gymnastics|'
               r'skiing|figure skating|swimming championships|wrestling|sumo|ancient olympic|'
               r'(?:motorcycle|athletic|jockey|yacht|rowing|cricket|golf|baseball|cycling|tennis|hockey|curling|ski) clubs?|'
               r'prize ?fight|bare-?knuckle|horse racing|racehorse|pentathlon|triathlon|decathlon|fencing championships?|'
               r'aquatics championships|canoe (?:slalom|sprint)|judo|weightlifting|water polo|volleyball|handball|speed skating|bobsleigh'),
    'music': W(r'music(?:al)?|composer|symphony|symphonic|opera|operetta|orchestra|philharmonic|concert|album|'
               r'cantata|oratorio|sonata|concerto|requiem|jazz|rock and roll|rock band|pop band|hip hop|blues|'
               r'eurovision|song (?:festival|contest)|record label|gramophone|phonograph|choir|hymn|national anthem|music festival|'
               r'woodstock|beatles|singer|band\'s|string quartet|ballad opera|premiere of [\w ]*(?:symphony|opera|concerto)|'
               r'marching band|brass band|(?-i:pianos?)(?! Orizzontale)|piano factory|records? the (?:charity )?single|(?-i:songs?)'),
    'stage': W(r'theatres?|theaters?|playhouse|opera house|ballet|playwright|stage play|'
               r'(?:first|premiere) (?:performance|staging) of|is first performed|premieres?|broadway|west end|'
               r'circus|vaudeville|kabuki|noh|commedia dell\'arte|pantomime|musical theatre|drama festival|'
               r'(?:play|comedy|tragedy|masque|opera)\b[^.]{0,80}(?:(?:is|was) (?:performed|staged|premiered)|'
               r'(?:first|earliest) (?:recorded |public )?performance)|(?:first|earliest) (?:recorded )?performance of '
               r'[^.]{0,40}(?:play|comedy|tragedy|masque)'),
    'screen': W(r'films?|movies?|cinemas?|motion pictures?|silent film|feature film|academy awards?|oscars?|'
                r'film festival|cannes|hollywood|television|tv (?:series|show|channel|station)|televised|broadcasts?|'
                r'broadcasting|radio (?:station|broadcast|programme|program|network)|bbc|cbs|nbc|abc television|'
                r'animated|animation (?:festival|studio)|cartoon|video game|streaming (?:service|platform)'),
    'books': W(r'novel|novella|poems?|poetry|poet|literature|literary|books?|is published|first published|'
               r'publishes|(?:are|was|were) (?:first )?published|works? published|encyclop(?:a?e|æ)dia|dictionary|newspapers?|magazine|gazette|printing press|printed|'
               r'library|libraries|nobel prize in literature|pulitzer|booker prize|manuscript|chronicle|epic poem|'
               r'press freedom|pamphlets?|treatise|journal(?! of)'),
    'art': W(r'paintings?|painter|frescos?|frescoes|mosaics?|sculptures?|sculptor|statue|art|arts|artist|'
             r'art movement|museum|gallery|architect|architecture|architectural|baroque|renaissance art|'
             r'impressionism|cubism|surrealism|expressionism|gothic art|romanesque|photograph(?:y|s)?|exhibition|'
             r'mona lisa|sistine chapel|louvre|(?-i:Salon) (?:of \d{4}|de Paris)|paris salon'),
    'science': W(r'scientists?|scientific|science|physics|chemistry|mathematics|mathematician|astronomy|astronomer|'
                 r'telescope|microscope|theorem|theory of (?:relativity|evolution|gravit\w*)|vaccines?|vaccination|penicillin|antibiotic|'
                 r'chemical element|element [\w ]*discovered|comet|planet|asteroid|moon landing|satellite|spacecraft|'
                 r'space station|space probe|rocket|spaceflight|apollo \d+|sputnik|computer|internet|world wide web|'
                 r'patent(?:ed|s)?|invents?|invented|invention|steam engine|electricity|telegraph|telephone|'
                 r'nobel prize in (?:physics|chemistry|physiology|medicine)|first flight|aircraft|aeroplane|airplane|'
                 r'experiment|laborator(?:y|ies)|observatory|royal society|academy of sciences|dna|genome|evolution|'
                 r'heliocentric|calculus|surgery|anaesthe(?:tic|sia)|anesthe(?:tic|sia)|x-rays?|radioactivity|'
                 r'nuclear reactor|transistor|smallpox eradicat|nuclear fission|appendectomy|surgeons?|milky way|supernova|nebulae?|galax(?:y|ies)'),
}
# words that make an event's match on these rules wrong
NOT = {
    'stage': W(r'theatre of (?:war|operations|world war [\w ]+)|theater of (?:war|operations|world war [\w ]+)|pacific theatre|european theatre'),
    'art': W(r'state of the art|art of war|martial arts?|arts and crafts'),
    'books': W(r'book of (?:the dead|kells|genesis|exodus|common prayer)|powder magazine|magazine explosion|'
               r'ordinances|genome sequences?'),
    'science': W(r'hitchhiker\'s guide'),
    'sport': W(r'bomb(?:ing|s)?|explodes|explosion|olympic (?:airways|airlines|air|pipeline)|league of nations|holy league|hanseatic league|arab league|delian league|league of'),
}


def person_text(e):
    d = e.get('d') or ''
    return re.sub(r'\([^)]*\)', ' ', d)     # the years in brackets are not occupations


def topics_of(e):
    if e.get('t') in SKIP_TYPES:
        return []
    out = []
    if e.get('t') in PEOPLE:
        s = person_text(e)
        for k in TOPICS:
            if P[k].search(s):
                out.append(k)
        # an actor born before film: the stage
        if 'screen' in out and not re.search(r'film|television|tv|radio|voice|youtube', s, re.I):
            born = e['y'] if e['t'] == 'birth' else e['y'] - 40
            if born < 1880:
                out.remove('screen')
                if 'stage' not in out:
                    out.append('stage')
        return out
    s = ' '.join(x for x in (e.get('l'), e.get('d'), e.get('w')) if x)
    for k in TOPICS:
        if E[k].search(s) and not (k in NOT and NOT[k].search(s)):
            out.append(k)
    if e.get('t') == 'invention' and 'science' not in out:
        out.append('science')
    if e.get('t') == 'violence':
        # an attack is a topic's history only where it struck that topic's event (the Munich Olympics, a stadium)
        out = [k for k in out if k == 'sport' and re.search(r'olympic|stadium|match|football', s, re.I)]
    return out


def main():
    check = '--check' in sys.argv
    years = {k: {} for k in TOPICS}
    seen = {k: set() for k in TOPICS}
    changed_files = 0
    curated = {}
    ovp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'curated', 'event_overrides.json')
    for o in read_json(ovp)['overrides']:
        if 'g' in o.get('set', {}):
            curated[o['q']] = o['set']['g']
    # an event added from one of Wikipedia's "YEAR in music" (sports, film, ...) articles (tools/curated/added/) has
    # that article's topic, and any its own words give
    added = {}
    for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'curated', 'added', '*.json'))):
        for e in read_json(f)['events']:
            if e.get('g'):
                added[e['i']] = e['g']
    for f in sorted(glob.glob(os.path.join(DATA, 'events', '*_*.json'))):
        doc = read_json(f)
        dirty = False
        for part in ('events', 'ongoing'):
            for e in doc.get(part, []):
                g = curated.get(e['i'])
                if g is None:
                    g = topics_of(e)
                    if e['i'] in added:
                        g = [k for k in TOPICS if k in set(g) | set(added[e['i']])]
                if g:
                    if e.get('g') != g:
                        e['g'] = g
                        dirty = True
                elif 'g' in e:
                    del e['g']
                    dirty = True
                if part == 'events':
                    for k in g:
                        if e['i'] not in seen[k]:
                            seen[k].add(e['i'])
                            years[k][e['y']] = years[k].get(e['y'], 0) + 1
        if dirty:
            changed_files += 1
            if not check:
                write_json(f, doc)
    idx = {k: {'n': len(seen[k]), 'years': sorted([y, c] for y, c in years[k].items())} for k in TOPICS}
    for k in TOPICS:
        print(f'{k:8} {idx[k]["n"]:6} events in {len(idx[k]["years"])} years')
    if not check:
        write_json(os.path.join(DATA, 'topics.json'), idx)
    print(f'topics: {changed_files} event file(s) {"would change" if check else "written"}')


if __name__ == '__main__':
    main()
