#!/usr/bin/env python3
"""Places for early events that stand on no map: Wikidata gives them no point, so only the year lists showed them.

    python3 tools/event_places.py [--before 1800] [--report FILE] [--only Q|yp|tp]

writes tools/curated/event_places.json, which tools/event_patch.py (records of the main list and of Wikipedia's year
articles) and tools/place_fix.py (records of tools/curated/added/) put into the data:
{"about": …, "places": [[id, longitude, latitude, country of today, name, 0 exact / 1 near / 2 the middle of a
region], …]}. A place set by hand (event_overrides.json, place_fix.json) goes before it.

Events of the main list ("Battle of Rovine", 1395): the place their English article names, in this order: the point
in its infobox; the first link of the infobox line that says where ("place", "location", "location_signed", "site"),
towns before regions; the place of Wikidata's own statement (P276, P131, P159, P4647 …); a link of the first
paragraphs that stands after "at", "near", "in", "Battle of". Not used: the line of a painting, a book, a coin or
another thing that says where it is kept now; a country as a place.

Lines of the year articles ("In Italy, a second inquiry begins at Fossanova …") and of the lists "YEAR in science",
"YEAR in music": the line is looked up again in the article, and a link counts by the words before it, by the rules of
tools/timeline_places.py: only "at", "in", "near", a battle, a siege, or what is taken, built, founded; where two
places have the same right, or only a country is linked, the line stays without a place.

Texts: Wikipedia (CC BY-SA 4.0), through its documented API. Points: Wikidata (CC0), through its query service, and
Wikipedia for links that lead through a redirect. The answers are cached (tools/cache).
"""
import collections
import glob
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, TOOLS, fetch, log, read_json, sparql   # noqa: E402
from open_data import Modern   # noqa: E402
from timeline_places import API, km, kind_of, links_of, points, right, words   # noqa: E402

OUT = os.path.join(TOOLS, 'curated', 'event_places.json')
ABOUT = ('Places for events before 1800 that had none, read by tools/event_places.py from the infobox, the first '
         'paragraphs or the line of their Wikipedia article and from the statements of Wikidata: [id, longitude, '
         'latitude, country of today, name, 0 exact, 1 near or 2 the middle of a region]. Applied by '
         'tools/event_patch.py and tools/place_fix.py; do not edit by hand (event_overrides.json and place_fix.json '
         'have the places set by hand, and they go before these).')
KEEPS = re.compile(r'\b(?:artwork|painting|book|manuscript|artifact|artefact|coin|document|language|person|royalty|'
                   r'ethnic|galaxy|planet|supernova|instrument|poem|play|opera|musical|song|publication|weapon|'
                   r'philosoph|element|medal|order|military unit|flag|archaeological culture)\b', re.I)
WHERE = ('place', 'location', 'site', 'location_signed', 'locationsigned', 'location signed', 'signed_at', 'place_signed',
         'council_place', 'venue', 'area', 'locations', 'where', 'region', 'headquarters', 'hq_location',
         'location_city', 'epicenter', 'affected', 'areas_affected', 'territory')
CLAIMS = ('P625', 'P276', 'P7153', 'P4647', 'P1071', 'P189', 'P159', 'P740', 'P131', 'P706')


def unplaced(before):
    """The records of the built data before that year without a point."""
    out = []
    for f in sorted(glob.glob(os.path.join(DATA, 'events', '*_*.json'))):
        out += [e for e in read_json(f)['events'] if e['y'] < before and e.get('lo') is None]
    return out


def wikitext(titles, lead):
    """{title: wikitext} of English articles, their lead sections only or whole, redirects followed."""
    out, titles = {}, sorted(titles)
    step = 50 if lead else 25
    for i in range(0, len(titles), step):
        p = {'action': 'query', 'prop': 'revisions', 'rvprop': 'content|ids', 'rvslots': 'main'}
        if lead:
            p['rvsection'] = '0'
        p.update(redirects='1', format='json', formatversion='2', titles='|'.join(titles[i:i + step]))
        q = json.loads(fetch(API + urllib.parse.urlencode(p), timeout=180, min_gap=3, tries=60))['query']
        back = collections.defaultdict(list)
        for m in q.get('normalized', []) + q.get('redirects', []):
            back[m['to']].append(m['from'])
        for page in q['pages']:
            if 'revisions' not in page:
                continue
            names = [page['title']]
            for n in names:
                names += [x for x in back[n] if x not in names]
            for n in names:
                out[n] = page['revisions'][0]['slots']['main'].get('content', '')
    return out


def clean(t):
    t = re.sub(r'<!--.*?-->|<ref[^>/]*/>|<ref[^>]*>.*?</ref>', '', t, flags=re.S | re.I)
    return t


def infobox(t):
    """(its name, {parameter: value}) of the first infobox of a text, and the text after it."""
    m = re.search(r'\{\{\s*(?:Infobox|Info box|Warbox)', t, re.I)
    if not m:
        return '', {}, t
    depth, i, cut, links = 0, m.start(), [], 0
    while i < len(t):
        two = t[i:i + 2]
        if two == '{{':
            depth, i = depth + 1, i + 2
            continue
        if two == '}}':
            depth, i = depth - 1, i + 2
            if depth == 0:
                break
            continue
        if two == '[[':
            links, i = links + 1, i + 2
            continue
        if two == ']]':
            links, i = links - 1, i + 2
            continue
        if t[i] == '|' and depth == 1 and links <= 0:
            cut.append(i)
        i += 1
    box = {}
    for a, b in zip(cut, cut[1:] + [i - 2]):
        k, eq, v = t[a + 1:b].partition('=')
        if eq:
            box.setdefault(k.strip().lower(), v.strip())
    return t[m.start() + 2:cut[0] if cut else i].strip(), box, t[i:]


def coord(t):
    """The point of the first {{coord}} of a text."""
    m = re.search(r'\{\{\s*coord\s*\|([^{}]*)\}\}', t, re.I)
    if not m:
        return None
    a = [x.strip() for x in m.group(1).split('|') if '=' not in x]
    try:
        k = next((i for i, x in enumerate(a) if x.upper() in ('N', 'S')), None)
        if k is None:
            la, lo = float(a[0]), float(a[1])
        else:
            j = next(i for i, x in enumerate(a) if x.upper() in ('E', 'W'))

            def deg(xs):
                return sum(float(x) / 60 ** i for i, x in enumerate(xs) if x)
            la = deg(a[:k]) * (-1 if a[k].upper() == 'S' else 1)
            lo = deg(a[k + 1:j]) * (-1 if a[j].upper() == 'W' else 1)
    except (ValueError, StopIteration, IndexError):
        return None
    return (round(lo, 3), round(la, 3)) if (lo or la) and abs(la) <= 90 and abs(lo) <= 180 else None


def main_list(evs):
    """{id: how the article names the place}: a point, the links of its line, those of the first paragraphs."""
    texts = wikitext({e['w'] for e in evs if e.get('w')}, True)
    got = {}
    for e in evs:
        t = clean(texts.get(e.get('w'), ''))
        if not t:
            continue
        name, box, rest = infobox(t)
        r = {'box': name, 'at': None, 'line': None, 'links': [], 'text': '', 'more': []}
        if box and not KEEPS.search(name):
            for k in WHERE:
                v = box.get(k, '')
                if v and (coord(v) or re.search(r'[A-Za-z]{3}', v)):
                    r['at'], r['line'] = coord(v), re.sub(r'\s+', ' ', links_of(re.sub(r'\{\{coord[^{}]*\}\}', '', v,
                                                                                flags=re.I))[0]).strip()[:200]
                    r['links'] = links_of(v)[1]
                    break
            r['at'] = r['at'] or coord(box.get('coordinates', '') or box.get('coords', ''))
        r['at'] = r['at'] or coord(rest)
        para = [x for x in rest.split('\n') if len(x) > 80 and not re.match(r'\s*[{|!*:=<\[]', x)][:2]
        r['text'], r['more'] = links_of(' '.join(para))
        got[e['i']] = r
    return got


def statements(ids):
    """{id: [(property, name, (longitude, latitude), classes)]} of Wikidata's statements that name a place."""
    out, ids = collections.defaultdict(list), sorted(ids)
    for i in range(0, len(ids), 150):
        rows = sparql('SELECT ?e ?p ?n ?c (GROUP_CONCAT(DISTINCT ?k; separator="|") AS ?ks) WHERE { VALUES ?e { '
                      + ' '.join('wd:' + q for q in ids[i:i + 150]) + ' } VALUES ?p { '
                      + ' '.join('wdt:' + p for p in CLAIMS[1:]) + ' } ?e ?p ?l . ?l wdt:P625 ?c . '
                      'OPTIONAL { ?l rdfs:label ?n . FILTER(LANG(?n) = "en") } '
                      'OPTIONAL { ?l wdt:P31 ?x . ?x rdfs:label ?k . FILTER(LANG(?k) = "en") } } GROUP BY ?e ?p ?n ?c')
        for r in rows:
            m = re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)', r.get('c', ''))
            if m and r.get('n'):
                out[r['e'].rsplit('/', 1)[-1]].append((r['p'].rsplit('/', 1)[-1], r['n'], (
                    round(float(m.group(1)), 3), round(float(m.group(2)), 3)), r.get('ks', '').split('|')))
    for v in out.values():
        v.sort(key=lambda x: CLAIMS.index(x[0]))
    return out


def wide(p):
    return p[2] in ('adm1st', 'adm2nd', 'region') or float(p[4] or 0) > 90000


def bare(title):
    return re.sub(r' \([^()]*\)$', '', title)


def in_box(r, pts):
    """The place of the infobox line: (point, name, 0 exact / 1 near / 2 region, how)."""
    line = r['line'] or ''
    near = bool(re.search(r'\b(?:near|off|outside|between|vicinity|close to|north|south|east|west)\b', line, re.I))
    ls = [x for x in r['links'] if x[0] in pts and pts[x[0]][2] not in ('country', 'state')]
    town = next((x for x in ls if not wide(pts[x[0]])), None)
    if r['at']:
        name = bare(pts[town[0]][5]) if town and km(pts[town[0]], r['at']) < 40 else \
            re.sub(r'\s*[,;(].*$', '', line)[:60] or None
        return r['at'], name, 0, 'point'
    if town:
        return pts[town[0]][:2], bare(pts[town[0]][5]), 1 if near else 0, 'line'
    if ls:
        return pts[ls[0][0]][:2], bare(pts[ls[0][0]][5]), 2, 'line'
    return None


def in_text(r, pts, least=4):
    """The place the first paragraphs name after "at", "near", "Battle of" …, if they name only one."""
    got = [(right(r['text'], x, pts[x[0]]), x) for x in r['more'] if x[0] in pts]
    top = [x for g, x in got if g >= least]
    if not top:
        return None
    p = pts[top[0][0]]
    if any(km(p, pts[x[0]]) > 80 for x in top[1:3]):
        return None
    near = bool(re.search(r'\b(?:near|off|outside)\b[^.]{0,20}$', r['text'][:top[0][2]], re.I))
    return p[:2], bare(p[5]), 2 if wide(p) else 1 if near else 0, 'text'


def lines_of(evs, page):
    """{id: (the text of its line, its links)}: the line of the article it was taken from."""
    raw = wikitext({page(e) for e in evs}, False)
    lines = {}
    for t, x in raw.items():
        rows = [links_of(y) for y in re.split(r'\n', clean(x)) if '[[' in y]
        lines[t] = [(p, ls, set(words(p))) for p, ls in rows if ls]
    out = {}
    for e in evs:
        said = e.get('d') or e['l']
        w, best, n = set(words(said)), None, 0
        for p, ls, have in lines.get(page(e), []):
            k = len(w & have)
            if k > n and k >= 0.8 * len(w):
                best, n = (p, ls), k
        if best:
            flat = re.sub(r'[^a-z0-9]+', ' ', said.lower())
            ls = [x for x in best[1] if re.sub(r'[^a-z0-9]+', ' ', x[1].lower()).strip() in flat]
            if ls:
                out[e['i']] = (best[0], ls)
    return out


def year_page(e):
    if e['i'].startswith('yp'):
        return urllib.parse.unquote(e['src'].rsplit('/', 1)[-1]).replace('_', ' ')
    return e['srcn']


def main():
    argv = sys.argv[1:]
    before = int(argv[argv.index('--before') + 1]) if '--before' in argv else 1800
    only = argv[argv.index('--only') + 1] if '--only' in argv else ''
    evs = [e for e in unplaced(before) if e['i'].startswith(only)]
    log(f'{len(evs)} events before {before} without a place')
    modern, out, how, rep = Modern(DATA), {}, collections.Counter(), []

    def take(e, at, name, flag, by):
        mc = modern.near(*at) or None
        # ("mi" without a point: the country is that of the war the event is filed under, not its own)
        if e.get('mc') and not e.get('mi') and mc and mc != e['mc'] and by not in ('point', 'P625'):
            how[f'{by}: not in the country it has'] += 1
            rep.append(f'?? {e["i"]} {e["y"]} {e["l"][:70]} | {e["mc"]} | {name} {at} {mc} {by}')
            return False
        out[e['i']] = [at[0], at[1], mc, name, flag]
        how[by] += 1
        rep.append(f'{by} {e["i"]} {e["y"]} {e["l"][:70]} | {name} {at} {mc} {flag}')
        return True

    big = [e for e in evs if re.match(r'Q\d', e['i'])]
    if big:
        art, said = main_list(big), statements({e['i'] for e in big})
        pts = points({x[0] for r in art.values() for x in r['links'] + r['more']})
        for e in big:
            r = art.get(e['i'])
            p = in_box(r, pts) if r else None
            if p and take(e, *p):
                continue
            done = False
            for prop, name, at, kinds in said.get(e['i'], []):
                k = kind_of(kinds)
                if k != 'country':
                    done = take(e, at, name, 2 if k == 'region' else 0, prop)
                    break
            if done:
                continue
            p = in_text(r, pts) if r else None
            if not (p and take(e, *p)):
                how['main list: none'] += 1
                rep.append(f'-- {e["i"]} {e["y"]} {e["l"][:70]} | {(r or {}).get("line")} | {e.get("w")}')
    small = [e for e in evs if e['i'].startswith('yp') or e.get('srcn') and re.match(r'tp\d', e['i'])
             and re.match(r'-?\d+ (?:BC )?in ', e['srcn'])]
    if small:
        rows = lines_of(small, year_page)
        log(f'{len(rows)} of {len(small)} lines found again, with links')
        pts = points({x[0] for _, ls in rows.values() for x in ls})
        for e in small:
            if e['i'] not in rows:
                how['lines: none'] += 1
                continue
            text, ls = rows[e['i']]
            got = [(right(text, x, pts[x[0]]), x) for x in ls if x[0] in pts]
            top = max((g for g, _ in got), default=0)
            same = [x for g, x in got if g == top]
            if top < 3 or any(km(pts[same[0][0]], pts[x[0]]) > 60 for x in same[1:]):
                how['lines: unsure'] += 1
                rep.append(f'-- {e["i"]} {e["y"]} {text[:160]} | {[(g, x[0]) for g, x in got]}')
                continue
            p = pts[same[0][0]]
            near = bool(re.search(r'\b(?:near|off|outside)\b[^.]{0,20}$', text[:same[0][2]], re.I))
            take(e, p[:2], bare(p[5]), 2 if wide(p) else 1 if near else 0, f'line {top}')
    log(', '.join(f'{v} {k}' for k, v in how.most_common()))
    if '--report' in argv:
        with open(argv[argv.index('--report') + 1], 'w', encoding='utf-8') as f:
            f.write('\n'.join(rep) + '\n')
    if only:
        return
    rows = [[i, *r] for i, r in sorted(out.items())]
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('{\n "about": ' + json.dumps(ABOUT) + ',\n "places": [\n  ' +
                ',\n  '.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n ]\n}\n')
    log(f'{len(rows)} places written')


if __name__ == '__main__':
    main()
