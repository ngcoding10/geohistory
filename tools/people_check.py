#!/usr/bin/env python3
"""Births and deaths that stand at a namesake of their town, put at the town the article's own infobox links.

tools/people_places.py takes the first name of an infobox's birth_place or death_place and looks it up in our lists of
towns; where the field says nothing we understand, it takes the only one of the name we know ("[[Ivanhoe, Victoria]]",
a suburb of Melbourne, became Ivanhoe in New South Wales, 700 km away). This looks at every such record again:

    python3 tools/people_check.py [--report FILE]

1. Wikidata is asked for the person's place of birth (P19) and of death (P20) with its coordinates. A record within
   FAR of one of them stays: two sources agree.
2. Of the others, and of those Wikidata says nothing about, the infobox is read again in the revision the record
   cites, and Wikipedia is asked for the point of the article the field links under the town's name. If that is FAR or
   more from ours, the record goes there: the link says which of the towns of that name was meant.
3. A field that names the town without a link goes to Wikidata's place, if that has the same name and lies in the
   country (or the state of the United States) the field names, and ours does not.

It writes tools/curated/people_fix.json, which tools/place_fix.py applies: {"about": …, "places": [[id, longitude,
latitude, country, name or null, 0 exact / 1 the nearest known point / 2 the middle of a region], …]}. The corrections
made by hand in tools/curated/place_fix.json go before these, and a record listed there under 'one' is not looked at.

Places: Wikidata (CC0) through its query service, Wikipedia (CC BY-SA 4.0) through its documented API. The answers
about people are kept in tools/cache/people_wd.json, so that a second run asks only for the new ones.
"""
import collections
import glob
import json
import math
import os
import re
import sys
import unicodedata
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import place_fix   # noqa: E402
from common import DATA, TOOLS, fetch, log, qid, read_json, sparql   # noqa: E402
from open_data import Modern   # noqa: E402
from timeline_places import API, links_of, points, revision   # noqa: E402
from us_place import us_state   # noqa: E402

FAR = 100           # km, as in place_fix.py: a suburb, a district or the parish next door are not a namesake
OUT = os.path.join(TOOLS, 'curated', 'people_fix.json')
KNOWN = os.path.join(TOOLS, 'cache', 'people_wd.json')
ABOUT = ('Births and deaths of tools/people_places.py that stood at a namesake of their town, at the place the '
         'infobox links, found by tools/people_check.py: [id, longitude, latitude, country, name or null, 0 exact / '
         '1 near / 2 the middle of a region]. Applied by tools/place_fix.py; do not edit by hand '
         '(tools/curated/place_fix.json has the corrections made by hand, and they go before these).')
FIELD = {'birth': r'birth[_ ]?place|place[_ ]?of[_ ]?birth|birth[_ ]?city',
         'death': r'death[_ ]?place|place[_ ]?of[_ ]?death|death[_ ]?city'}
WIDE = ('country', 'state', 'adm1st', 'adm2nd', 'region')


def plain(s):
    s = unicodedata.normalize('NFD', s or '')
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower()
    return re.sub(r'[^a-z]+', ' ', s).strip()


def km(a, b):
    dx = abs(a[0] - b[0])
    return math.hypot(min(dx, 360 - dx) * math.cos(math.radians((a[1] + b[1]) / 2)), a[1] - b[1]) * 111.2


# ---- what Wikidata says
def ask(titles, known):
    """Adds {title: {'b': [[name, lon, lat]], 'd': […]}} for the titles, {} for one Wikidata has nothing about."""
    def esc(t):
        return t.replace('\\', '\\\\').replace('"', '\\"')
    try:
        rows = sparql('SELECT ?t ?p ?k ?o ?l ?c WHERE { VALUES ?t { ' + ' '.join(f'"{esc(t)}"@en' for t in titles) +
                      ' } ?a schema:name ?t ; schema:isPartOf <https://en.wikipedia.org/> ; schema:about ?p . '
                      '{ ?p wdt:P19 ?o . BIND("b" AS ?k) } UNION { ?p wdt:P20 ?o . BIND("d" AS ?k) } '
                      'OPTIONAL { ?o wdt:P625 ?c } OPTIONAL { ?o rdfs:label ?l . FILTER(LANG(?l) = "en") } }')
    except Exception as err:   # an odd title, or too much for the time a query has: in halves
        if len(titles) < 20:
            log(f'  no answer about {len(titles)} articles: {str(err)[:80]}')
            return
        half = len(titles) // 2
        ask(titles[:half], known)
        ask(titles[half:], known)
        return
    for t in titles:
        known[t] = {}
    for b in rows:
        m = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', b.get('c', ''))
        row = [b.get('l') or qid(b['o']), *(round(float(x), 4) for x in (m.groups() if m else ()))]
        seen = known.setdefault(b['t'], {}).setdefault(b['k'], [])
        if row not in seen:
            seen.append(row)


def wikidata(titles):
    known = read_json(KNOWN) if os.path.exists(KNOWN) else {}
    new = sorted(t for t in titles if t not in known)
    for i in range(0, len(new), 300):
        ask(new[i:i + 300], known)
        if i % 6000 == 0 or i + 300 >= len(new):
            log(f'  Wikidata: {min(i + 300, len(new))} of {len(new)} articles')
            with open(KNOWN, 'w', encoding='utf-8') as f:
                json.dump(known, f, ensure_ascii=False)
    return known


# ---- what the infobox says
def fields(recs):
    """{id: the wikitext of the birth_place or death_place of the article, in the revision the record cites}."""
    want = collections.defaultdict(list)
    for e in recs:
        want[revision(e)].append(e)
    out, revs = {}, sorted(want)
    for i in range(0, len(revs), 50):
        u = API + urllib.parse.urlencode(dict(action='query', prop='revisions', revids='|'.join(revs[i:i + 50]),
                                              rvprop='ids|content', rvslots='main', rvsection=0, format='json'))
        for p in json.loads(fetch(u, timeout=180, min_gap=3, tries=40))['query'].get('pages', {}).values():
            for r in p.get('revisions', []):
                text = r['slots']['main'].get('*', '')
                for e in want[str(r['revid'])]:
                    said = [m.group(1).strip() for m in re.finditer(
                        r'\n?\|\s*(?:' + FIELD[e['t']] + r')\s*=((?:\[\[[^\[\]]*\]\]|\{\{[^{}]*\}\}|[^\n|])*)', text,
                        re.I)]
                    out[e['i']] = max(said, key=len, default='')
        if i % 2000 == 0:
            log(f'  infoboxes: {min(i + 50, len(revs))} of {len(revs)} revisions')
    return out


def town_link(e, links):
    """The link that carries the town's name: [[Ivanhoe, Victoria]], [[Ivanhoe, Victoria|Ivanhoe]]."""
    town = plain(e['loc'].split(',')[0])
    for x in links:
        names = {plain(re.sub(r' \([^()]*\)$', '', n).split(',')[0]) for n in x[:2]}
        if town in names:
            return x
    for x in links:                                 # "Kingston upon Hull" for Hull, "Jilin City" for Jilin
        if any(town and (n.startswith(town + ' ') or n.endswith(' ' + town)) for n in map(plain, x[:2])):
            return x
    return None


def lies(point, regions, modern):
    """If a point lies in one of the regions a text names: {(country, state or province or None)}."""
    iso = modern.near(*point)
    return any(iso == c and (c != 'US' or not part or (us_state(2000, 1, 1, *point) or (None,))[0] == part)
               for c, part in regions)


def main():
    argv = sys.argv[1:]
    d = place_fix.load()
    d['one'] = d['hand']                            # not our own result of the last time
    recs, files = [], []
    for f in sorted(glob.glob(os.path.join(TOOLS, 'curated', 'added', 'people*.json'))):
        rows = [e for e in read_json(f)['events'] if e.get('loc') and not e.get('mi')]
        recs += rows
        files += [os.path.basename(f)] * len(rows)
    place_fix.mend(recs, files)                     # what its other rules put right
    recs = [e for e in recs if e['i'] not in d['hand']]
    known = wikidata({e['w'] for e in recs})
    n, todo = collections.Counter(), []
    for e in recs:
        said = [x for x in known.get(e['w'], {}).get(e['t'][0], []) if len(x) == 3]
        if said and min(km((e['lo'], e['la']), x[1:]) for x in said) < FAR:
            n['Wikidata agrees'] += 1
        else:
            todo.append((e, said))
    log(f"{len(recs)} records; {n['Wikidata agrees']} within {FAR} km of Wikidata's place; {len(todo)} to look at")
    box = fields([e for e, _ in todo])
    read = {i: links_of(re.sub(r'<br ?/?>|\n', ', ', t)) for i, t in box.items()}
    link = {e['i']: town_link(e, read[e['i']][1]) for e, _ in todo if e['i'] in read}
    pts = points({x[0] for x in link.values() if x})
    modern = Modern(DATA)
    out, rep = [], []
    for e, said in todo:
        at, x = (e['lo'], e['la']), link.get(e['i'])
        text = read.get(e['i'], ('',))[0]
        p = pts.get(x[0]) if x else None
        wd = min(said, key=lambda y: km(at, y[1:]), default=None)
        row = None
        if p:
            if km(at, p) < FAR:
                how = 'the link agrees with us'
            elif p[2] in ('country', 'state') or p[2] in WIDE and not wd:
                how = 'the link is a region'
            else:
                near = min((km(p, y[1:]) for y in said), default=None)
                how = 'moved: link' + ('' if near is None else ' and Wikidata' if near < FAR else ', not Wikidata')
                name = x[1].split(',')[0].strip()
                row = [e['i'], p[0], p[1], modern.near(p[0], p[1]) or None,
                       name if plain(name) != plain(e['loc']) else None, 2 if p[2] in WIDE else 0]
        elif wd and plain(wd[0]).split(' ')[:1] == plain(e['loc']).split(' ')[:1]:
            regions = place_fix.named(e['loc'].split(',')[0], text)
            if regions and lies(wd[1:], regions, modern) and not lies(at, regions, modern):
                how = 'moved: the name and Wikidata'
                row = [e['i'], round(wd[1], 3), round(wd[2], 3), modern.near(*wd[1:]) or None, None, 0]
            else:
                how = 'same name in Wikidata, far away, no link'
        else:
            how = 'nothing in Wikidata, no link' if not wd else 'other name in Wikidata, no link'
        n[how] += 1
        if row:
            out.append(row)
        rep.append((how, e, wd, p, text))
    for k, v in n.most_common():
        log(f'{v:7} {k}')
    out.sort()
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('{\n "about": ' + json.dumps(ABOUT) + ',\n "places": [\n  ' +
                ',\n  '.join(json.dumps(r, ensure_ascii=False) for r in out) + '\n ]\n}\n')
    if '--report' in argv:
        with open(argv[argv.index('--report') + 1], 'w', encoding='utf-8') as f:
            for how, e, wd, p, text in rep:
                at = f"{e['loc']} {e['mc']} {e['lo']} {e['la']}"
                f.write(' | '.join((how, e['i'][3:], e['t'], e['w'], at, str(p and [*p[:3], p[5]]), str(wd),
                                    e.get('d') or '', text[:120])) + '\n')


if __name__ == '__main__':
    main()
