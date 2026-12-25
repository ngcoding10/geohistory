#!/usr/bin/env python3
"""Country-timeline records that stand only at the middle of their country, put at the place their own line links.

tools/country_years.py places a line ("1759 in Great Britain", "Timeline of Welsh history") at a town it names if our
events or its lists of towns know it, else at the centre or the capital of the country ('mi'). Many of those lines
link the place all the same: a battle, a castle, an abbey, an island, a village. This reads the line again in the
revision the record cites and takes the point of the linked article:

    python3 tools/timeline_places.py [--before 1800] [--report FILE]

writes tools/curated/timeline_places.json, which tools/place_fix.py applies as it does its own single corrections:
{"about": …, "places": [[id, longitude, latitude, country, name, 0 exact / 2 the middle of a region], …]}.

The line is the one of the revision that has the record's words. A link counts by what stands before it: "at", "in",
"near", "off", "Battle of", "Siege of", "University of", "captures", "founds"; a link at the head of the line counts
if a verb of founding, building, taking or destroying follows. Not taken: a country or a state ("in France"), a title
("Duke of York", "Bishop of Meath"), a ship, a person's town of origin ("from Cork"), the place somebody sails to, and
a line whose links with equal right are far apart ("the road from Dublin to Cork"). A point outside the record's
country is taken only after "at", "in", "near", "off" or for a battle, siege or treaty.

Texts: Wikipedia (CC BY-SA 4.0), through its documented API. Coordinates: Wikidata (CC0), through its query service,
and Wikipedia for links that lead through a redirect. The answers are cached (tools/cache).
"""
import collections
import glob
import json
import math
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, TOOLS, fetch, log, read_json, sparql   # noqa: E402
from open_data import Modern   # noqa: E402

API = 'https://en.wikipedia.org/w/api.php?'
OUT = os.path.join(TOOLS, 'curated', 'timeline_places.json')
ABOUT = ('Places for the country-timeline records that stood at the middle of their country, read from the links of '
         'their own line by tools/timeline_places.py: [id, longitude, latitude, country, name, 0 exact or 2 the '
         'middle of a region]. Applied by tools/place_fix.py; do not edit by hand (tools/curated/place_fix.json has '
         'the corrections made by hand, and they go before these).')

EVENT = re.compile(r'^(?:First |Second |Third |Fourth )?(?:Battles?|Sieges?|Sack|Treaty|Capture|Raids?|Massacre|'
                   r'Skirmish|Storming|Relief|Burning|Fall|Bombardment|Surrender|Action|Great Fire|Fire|Peace|Truce|'
                   r'Convention|Synod|Council|Diet|Combat|Assault|Attack|Invasion|Conquest|Destruction|Slaughter|'
                   r'Wreck|Convent|Blockade|Naval battle)s? (?:of|on|at|in)\b|\b(?:massacre|mutiny|earthquake|'
                   r'shipwreck|riots?|disaster|explosion)\b', re.I)
SHIP = re.compile(r"^(?:HMS|HMY|RMS|SS|USS|HDMS|HSwMS|HNLMS|MV|French ship|Spanish ship|Dutch ship)\b|\((?:\d{4} )?"
                  r"(?:ship|whaler|sloop|frigate|brig|\w+ ship)\)|\((?:\d{4})\)$")
LOST = re.compile(r'\b(?:wreck|sink|sank|sunk|lost|founder|aground|blown up|explod)', re.I)
NOBLE = re.compile(r'\b(?:duke|duchess|earl|count|countess|marquess|marquis|baron|baroness|viscount|lord|lady|prince|'
                   r'princess|king|queen|emperor|empress|sultan|margrave|landgrave|elector|bishop|archbishop|'
                   r'bishopric|diocese|peerage|sir|title|house|dukedom|earldom|sheikh|emir|khan|raja|rajah|'
                   r'nawab)s? of '
                   r'(?:the )?$', re.I)
DOING = re.compile(r'\b(?:found|founds|founded|establish\w*|build|builds|built|rebuil\w+|open|opens|opened|captur\w+|'
                   r'besieg\w+|sack\w*|burn\w*|burnt|destroy\w*|conquer\w*|occup\w+|attack\w*|seiz\w+|take|'
                   r'takes|took|'
                   r'taken|reach\w*|enter\w*|visit\w*|discover\w*|settl\w+|storm\w*|raid\w*|plunder\w*|consecrat\w+|'
                   r'complet\w+|restor\w+|fortif\w+|surrender\w*|reliev\w+|defend\w*|explor\w+|invad\w+|sight\w*|'
                   r'devastat\w+|ravag\w+|incorporat\w+|charter\w*|demolish\w*|retak\w+|retook|recaptur\w+|pillag\w+|'
                   r'attacks on|raid on|assault on|landing at|landing on) (?:the |a |an |by |on )?(?:(?:city|'
                   r'town|village|'
                   r'port|fort|fortress|castle|island|isle|abbey|church|monastery|settlement|colony) of )?$', re.I)
AFTER = re.compile(r"^(?:[^.;]{0,40}?)\b(?:is|was|are|were|has been|gets?|receives?|becomes?|became|opens?|"
                   r"opened|falls?|"
                   r"fell|surrenders?|burns?|burned|collapses?|erupts?|erupted|founded|established|built|completed|"
                   r"destroyed|captured|conquered|consecrated|chartered|incorporated|sacked|dissolved|begins?|"
                   r"closes?)\b",
                   re.I)
THING = (r"(?:battles?|siege|treaty|peace|sack|capture|fall|relief|burning|destruction|founding|foundation|building|"
         r"construction|convention|synod|council|diet|parliament|city|town|village|borough|port|harbou?r|island|"
         r"isle|castle|palace|church|abbey|monastery|priory|cathedral|university|college|school|walls?|gates?|"
         r"people|citizens|inhabitants|surrender|occupation|blockade|bombardment|consecration|opening|mayor|"
         r"provost|garrison|fort|fortress|parish|streets?|outskirts|coasts?|shores?|vicinity|valley|mouth|"
         r"neighbou?rhood|massacre|settlement|colony|bay|house|court|assizes|bank|north|south|east|west|market)")
OF = re.compile(r'\b' + THING + r' (?:of|at|in|near|on) (?:the )?$', re.I)
AT = re.compile(r'\b(at|near|in|off|outside|inside|around|within|above|below|beside|overlooking) (?:the |a |an )?'
                r'(?:(?:nearby|present-day|modern|what is now|old|new|royal|great|parish church of|city of|town of|'
                r'village of|port of|island of|isle of|coast of|bay of|castle of|palace of|church of) )*$', re.I)
FROM = re.compile(r'\bfrom (?:the )?$', re.I)
LEAVE = re.compile(r'\b(?:sail\w*|leav\w+|left|depart\w*|flee\w*|fled|escap\w+|embark\w*|launched|expel\w*|driven) '
                   r'(?:\w+ ){0,2}from (?:the )?$|\b(?:leaves?|left|departs?|quits?) (?:the )?$', re.I)
TO = re.compile(r'\b(?:arriv\w+|land\w*|mov\w+|retreat\w*|withdr\w+|brought|return\w*|march\w*|lands|transferred|'
                r'come|comes|came|goes|go|went|flee\w*|fled) (?:\w+ ){0,2}(?:to|into|on|onto|for|towards|'
                r'upon) (?:the )?$',
                re.I)
LANDS = re.compile(r'^(?:Kingdom|Duchy|Grand Duchy|County|Republic|Empire|Principality|Province|Crown|Colony|'
                   r'Dominion|'
                   r'Prince-Bishopric|Prince-bishopric|Archbishopric|Electorate|Margraviate|Landgraviate|Vilayet|'
                   r'Eyalet|Viceroyalty|Captaincy General|Diocese|Archdiocese|Roman Catholic)\b.* of |'
                   r'\b(?:Empire|Dynasty|dynasty|Republic|Kingdom|kingdom|Confederation|Sultanate|Khanate|Caliphate|'
                   r'Company|Navy|Army|Regiment|people|language|League|Commonwealth)$')
# the classes Wikidata gives an article's subject
TOWN = re.compile(r'\b(?:city|town|village|municipality|commune|comune|settlement|borough|hamlet|capital|port|'
                  r'locality|'
                  r'seat|castle|church|building|monastery|abbey|fortress|fort|site|palace|cathedral|battle|siege|'
                  r'neighbou?rhood|suburb|quarter|urban|metropolis|polis|place)\b', re.I)
COUNTRY = re.compile(r'(?:^| \| )(?:(?:sovereign|nation|island|former sovereign) state|(?:historical |former |'
                     r'island |'
                     r'landlocked |constituent |transcontinental )?country(?: of the United Kingdom)?|'
                     r'(?:colonial )?empire|'
                     r'kingdom|nation|continent|supercontinent|historical unrecognized state|'
                     r'state with limited recognition|dynasty|ethnic group|people)(?= \| |$)', re.I)
REGION = re.compile(r'\b(?:state|province|region|prefecture|governorate|oblast|krai|department|district|canton|'
                    r'territory|territorial entity|colony|archipelago|island group|group of islands|sea|ocean|'
                    r'gulf|bay|'
                    r'strait|channel|peninsula|mountain range|mountains|river|watercourse|stream|lake|valley|'
                    r'desert|plain|'
                    r'plateau|forest|march|duchy|county|shire|landgraviate|principality|electorate|viceroyalty|'
                    r'voivodeship|subcontinent|diocese|administrative division|principal area|island)s?\b', re.I)
SPEECH = re.compile(r'\blanguage\b', re.I)        # Wikidata gives languages a point too


def revision(e):
    """The number of the revision a record cites ("@1388638289", "…/w/index.php?oldid=1388638289")."""
    return re.sub(r'\D.*$', '', re.split(r'[@=]', e['src'])[-1])


def words(t):
    return re.findall(r'[a-z]{4,}|\d{2,}', t.lower())


def links_of(line):
    """The plain text of a line of wikitext and its links: [(article, shown, start, end)]."""
    line = re.sub(r'<ref[^>/]*/>|<ref[^>]*>.*?</ref>|<!--.*?-->', '', line, flags=re.S)
    line = re.sub(r'\{\{(?:flagicon|flag icon|cn|citation needed|fact|efn|sfn|anchor|see also)[^{}]*\}\}', '', line,
                  flags=re.I)
    line = re.sub(r"'{2,}|<[^>]+>", '', line).replace('&nbsp;', ' ').replace('&ndash;', '–')
    out, links, at = '', [], 0
    for m in re.finditer(r'\[\[([^\[\]|]+)(?:\|([^\[\]]*))?\]\]', line):
        out += re.sub(r'[{}|]', ' ', line[at:m.start()])
        at = m.end()
        target = m.group(1).split('#')[0].strip().replace('_', ' ')
        shown = (m.group(2) or m.group(1)).strip()
        if ':' in target and re.match(r'^:?(?:File|Image|Category|[a-z]{2,3}|Wikipedia|s|wikt)\s*:', target):
            continue
        links.append((target[:1].upper() + target[1:], shown, len(out), len(out) + len(shown)))
        out += shown
    return out + re.sub(r'[{}|]', ' ', line[at:]), links


def texts(revs):
    """{revision: its wikitext}."""
    got = {}
    revs = sorted(revs)
    for i in range(0, len(revs), 20):
        u = API + urllib.parse.urlencode(dict(action='query', prop='revisions', revids='|'.join(revs[i:i + 20]),
                                              rvprop='ids|content', rvslots='main', format='json'))
        q = json.loads(fetch(u, timeout=180, min_gap=3, tries=40))['query']
        for p in q.get('pages', {}).values():
            for r in p.get('revisions', []):
                got[str(r['revid'])] = r['slots']['main'].get('*', '')
    return got


def kind_of(kinds):
    """What Wikidata's classes say of a place: 'country', 'region' (of a river, a county or a sea a point says little)
    or None for a town, a building, a battle."""
    said = ' | '.join(kinds)
    if TOWN.search(said):
        return None
    return 'country' if COUNTRY.search(said) else 'region' if REGION.search(said) else None


def points(titles):
    """{title: (longitude, latitude, type, country, size, title it leads to)} of the articles that have a point: asked
    of Wikidata, and of Wikipedia itself only for the titles that are no article there (redirects)."""
    out, titles, seen = {}, sorted(titles), set()

    def ask(ts):
        try:
            rows = sparql('SELECT ?t ?c ?k WHERE { VALUES ?t { ' + ' '.join(
                '"' + t.replace('\\', '\\\\').replace('"', '\\"') + '"@en' for t in ts) +
                ' } ?a schema:name ?t ; schema:isPartOf <https://en.wikipedia.org/> ; schema:about ?q . '
                'OPTIONAL { ?q wdt:P625 ?c } '
                'OPTIONAL { ?q wdt:P31 ?x . ?x rdfs:label ?k . FILTER(LANG(?k) = "en") } }')
        except Exception as err:                    # an odd title, or too much for the time a query has: in halves
            if len(ts) < 10:
                log(f'  no answer about {len(ts)} articles: {str(err)[:80]}')
                return
            ask(ts[:len(ts) // 2])
            ask(ts[len(ts) // 2:])
            return
        kinds, at = collections.defaultdict(list), {}
        for r in rows:
            seen.add(r['t'])
            m = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', r.get('c', ''))
            if m:
                at.setdefault(r['t'], (round(float(m.group(1)), 3), round(float(m.group(2)), 3)))
            if r.get('k'):
                kinds[r['t']].append(r['k'])
        for t, (lo, la) in at.items():
            if (lo or la) and not any(SPEECH.search(k) for k in kinds[t]):
                out[t] = (lo, la, kind_of(kinds[t]), None, None, t)

    for i in range(0, len(titles), 200):
        ask(titles[i:i + 200])
    rest = [t for t in titles if t not in seen]
    log(f'  Wikidata has {len(seen)} of {len(titles)} articles; Wikipedia is asked for {len(rest)}')
    led = {}
    for i in range(0, len(rest), 50):
        u = API + urllib.parse.urlencode(dict(action='query', prop='coordinates', titles='|'.join(rest[i:i + 50]),
                                              redirects=1, coprop='type|country|region|dim', colimit='500',
                                              coprimary='primary', format='json'))
        q = json.loads(fetch(u, min_gap=3, tries=30))['query']
        lead = {}
        for x in q.get('normalized', []) + q.get('redirects', []):
            lead[x['from']] = x['to']
        page = {p['title']: p for p in q.get('pages', {}).values()}
        for t in rest[i:i + 50]:
            s, n = t, 0
            while s in lead and n < 4:
                s, n = lead[s], n + 1
            c = (page.get(s, {}).get('coordinates') or [None])[0]
            if c and (c['lat'] or c['lon']):
                out[t] = (round(c['lon'], 3), round(c['lat'], 3), c.get('type'), c.get('country'), c.get('dim'), s)
            if s != t and s in page:
                led[t] = s
    more = sorted(set(led.values()) - seen)         # what a redirect leads to: Wikidata says of what kind it is
    for i in range(0, len(more), 200):
        ask(more[i:i + 200])
    for t, s in led.items():
        if s in out:
            out[t] = out[s]
        elif s in seen and t in out and SPEECH.search(s):
            del out[t]
    return out


def km(a, b):
    dx = abs(a[0] - b[0])
    return math.hypot(min(dx, 360 - dx) * math.cos(math.radians((a[1] + b[1]) / 2)), a[1] - b[1]) * 111.2


def right(text, link, point):
    """How much a link says where the line happened: 4 at/near/in, or a battle; 3 what was taken, built, founded;
    2 the place left; 1 the place gone to; 0 nothing."""
    target, shown, a, b = link
    title = point[5]
    before, after = text[:a], text[b:]
    if point[2] in ('country', 'state') or LANDS.search(title) or NOBLE.search(before):
        return 0
    if SHIP.search(title):
        return 4 if LOST.search(text) else 0
    if EVENT.search(title):
        return 4
    if AT.search(before):
        return 4
    if FROM.search(before):
        return 2 if LEAVE.search(before) else 0
    if OF.search(before) or DOING.search(before):
        return 3
    if LEAVE.search(before):
        return 2
    if TO.search(before):
        return 1
    if not re.search(r'[a-z]{3}', re.sub(r'^\W*(?:\d+|January|February|March|April|May|June|July|August|September|'
                                         r'October|November|December|The|A|An|In|Around|About|circa|c)\b', '',
                                         before.replace('The ', ''))[-60:] if len(before) < 40 else 'xxx') \
            and AFTER.search(after):
        return 3
    return 0


def main():
    argv = sys.argv[1:]
    before = int(argv[argv.index('--before') + 1]) if '--before' in argv else 1800
    recs = []
    for f in sorted(glob.glob(os.path.join(TOOLS, 'curated', 'added', '*.json'))):
        recs += [e for e in read_json(f)['events'] if e['i'].startswith('tpcy') and e.get('mi') and e['y'] < before]
    log(f'{len(recs)} records at the middle of a country before {before}')
    raw = texts({revision(e) for e in recs})
    lines = {}
    for rev, t in raw.items():
        rows = [links_of(x) for x in re.split(r'\n|(?<=\|)\|(?=\s)', t) if '[[' in x]
        lines[rev] = [(p, ls, set(words(p))) for p, ls in rows if ls]
    found, lost = [], 0
    for e in recs:
        w = set(words(e['d']))
        best, n = None, 0
        for p, ls, have in lines.get(revision(e), []):
            k = len(w & have)
            if k > n and k >= 0.75 * len(w):
                best, n = (p, ls), k
        if not best:
            lost += 1
            continue
        said = re.sub(r'[^a-z0-9]+', ' ', e['d'].lower())
        ls = [x for x in best[1] if re.sub(r'[^a-z0-9]+', ' ', x[1].lower()).strip() in said]
        if ls:
            found.append((e, best[0], ls))
    log(f'{lost} records whose line was not found or links nothing; {len(found)} with links')
    pts = points({x[0] for _, _, ls in found for x in ls})
    modern = Modern(DATA)
    out, how, rep = [], collections.Counter(), []
    for e, text, ls in found:
        got = [(right(text, x, pts[x[0]]), x) for x in ls if x[0] in pts]
        top = max((r for r, _ in got), default=0)
        if top < 2:
            how['nothing' if got else 'no link with a point'] += 1
            rep.append(('-', e, None, text))
            continue
        same = [x for r, x in got if r == top]
        p = pts[same[0][0]]
        if any(km(p, pts[x[0]]) > 60 for x in same[1:]):
            # "in the parish of X near Y": the first; two towns with equal right: none
            how['two places'] += 1
            rep.append(('T', e, None, text))
            continue
        lo, la, kind, iso, dim, name = p
        mc = modern.near(lo, la) or None
        if mc != e['mc'] and top < 4:
            how['abroad, unsure'] += 1
            rep.append(('?', e, p, text))
            continue
        wide = kind in ('adm1st', 'adm2nd', 'region') or float(dim or 0) > 90000
        name = re.sub(r' \([^()]*\)$', '', name)
        if km(p, (e['lo'], e['la'])) < 3:
            how['stands there already'] += 1
        how['placed'] += 1
        out.append([e['i'], lo, la, mc, name, 2 if wide else 0])
        rep.append((str(top), e, p, text))
    log(', '.join(f'{v} {k}' for k, v in how.most_common()))
    out.sort()
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('{\n "about": ' + json.dumps(ABOUT) + ',\n "places": [\n  ' +
                ',\n  '.join(json.dumps(r, ensure_ascii=False) for r in out) + '\n ]\n}\n')
    if '--report' in argv:
        with open(argv[argv.index('--report') + 1], 'w', encoding='utf-8') as f:
            for k, e, p, text in rep:
                at = f'{p[5]} {p[2]}' if p else ''
                f.write(f"{k} | {e['i'][4:]} | {e['mc']} | {at} | {e['d'][:230]}\n")


if __name__ == '__main__':
    main()
