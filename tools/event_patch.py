"""Apply the hand corrections of tools/curated/event_overrides.json to the built event data in place, without the
Wikidata caches that tools/build_events.py needs (a fresh checkout does not have them; a full run of
build_events.py applies the same overrides). For each override not yet in the data:
  - the record gets the override's fields and its note ('on', shown with the event as "corrected by hand");
  - a new year moves the record to the event block of that year (data/events/), and the per-year counts and the
    blocks' 'ongoing' lists are brought up to date; its write-up record moves with it (data/writeups/), and its rows
    in the timelines (data/timelines/) and the search list follow;
  - an excerpt write-up is flagged again for whether its text names the event's year ('yd', "dates may differ");
  - when it moves the event in time or space, the state on the map at its point (p, pw: the territory of the map of
    the new year there, else the nearest one within 0.6 degrees) and its US state or colony (c, ci: tools/us_place.py)
    are looked up again, unless the override sets them (an override that moves the point must also set mc, the
    modern country: that needs the Natural Earth map, which only the full build has). A field set to None is removed;
  - the date it corrects is no longer marked doubtful ('dq') unless the event still falls outside the war it is filed
    under, judged by the rule of build_events.py.
Before the overrides, a Wikidata item whose classes gave it the wrong type gets the one its own name and description
give it, as build_events.py does (classify.retype: a school shooting filed as a disaster, a film movement as a revolt,
a pogrom as a war), and a sentence from a year article the type classify.py's rules give it now where a rule
matches (riots that "erupt" were filed as eruptions); its timeline rows and the counts by type follow. A description
is tidied as build_events.py makes it now (common.short_desc: stray spaces and marks; one the build cut at 160
characters, often in the middle of a word, goes back to the last whole word, with an ellipsis), and so is a name
(common.tidy_label: stray spaces, wiki italics marks), with its rows in the timelines and the search index.
After a curated change of the yearly maps, an event takes the state now drawn at its point when its own is no
longer drawn in its year, when a part drawn over a larger shape lies there (curated/clio_dates.json 'over'), or when
its state is a name that curated/clio_parts.json splits or trims in its year (no state where a trimmed part was),
and every event from 1886 on with a point of its own takes the state that the dated maps (tools/dated_units.py) draw
there in its year, so a change of that table reaches the events.
An override with "drop" (and no "set") leaves its event out: the record goes from its event block, with its write-up,
its timeline rows, its search entry and its counts. So does a record dated after the day the script runs, as
build_events.py leaves those out (an election to come, a hypothetical war); one already under way stays.
The timeline rows and search entries of every corrected event, including ones corrected earlier, are checked as well:
a row left under a state it no longer belongs to, or one with an old label or year, is put right (one corrected by
hand before this script existed may have kept one).
The rulers in office (data/rulers/terms.json, and each territory's copy in its timeline) take the corrections of
tools/curated/ruler_map.json "people", as build_events.py writes them: a consort that Wikidata files under the
ruler's own office is left out, and so is an heir's title that it lists as an office, and a woman's term takes the
office's title as she held it.
Overrides already in the data change nothing, so the script can be run again. When the moves make build_events.py
cut the years into other blocks (a block over 900 events is cut into shorter ones: 1948-1950 into 1948-1949 and
1949-1950), the blocks are cut anew in the same way: the events of the blocks that go pass to the new ones in their
order, the new blocks get the 'ongoing' lists the build gives them, and the write-ups and the timeline rows follow
their events.

Usage: python3 tools/event_patch.py [--check]   (--check: report what would change, write nothing)
"""
import copy
import datetime
import gzip
import hashlib
import json
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, DESC_MAX, TOOLS, read_json, tidy_label, tidy_text, write_json  # noqa: E402
from geo import PolyIndex  # noqa: E402
from modern_patch import rules as modern_rules, today as modern_today  # noqa: E402
from line_dates import mend as mend_dates   # noqa: E402
from place_fix import MARKED as region_marked, found as found_places, mend as mend_places  # noqa: E402
import yearly  # noqa: E402
from us_place import shore, us_state  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'context'))
from build_writeups import date_flag  # noqa: E402
from classify import retype, rule_type  # noqa: E402
from ruler_titles import fix_terms, person_fixes  # noqa: E402

# units of the dated maps that were renamed, for the events that name one without a point of their own
RENAMED = {'Reunion': 'Réunion', 'New Caledonia and Dependencies': 'New Caledonia', 'Ethiopian Empire': 'Ethiopia',
           'Herzegovina': 'Bosnia', 'Inini': 'French Guiana', 'Spanish West Africa': 'Spanish Sahara',
           'East Aden Protectorate': 'Aden Protectorate', 'West Irian': 'Indonesia'}

EV = os.path.join(DATA, 'events')
WU = os.path.join(DATA, 'writeups')
TL = os.path.join(DATA, 'timelines')


def added_records():
    """The records of tools/curated/added/*.json ({"source": ..., "events": [record, ...]}), in file order, those at
    a namesake of their town put where they belong (tools/place_fix.py), those of timelines with their dates read in
    full (tools/line_dates.py)."""
    d = os.path.join(TOOLS, 'curated', 'added')
    out, files = [], []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if f.endswith('.json'):
            recs = read_json(os.path.join(d, f))['events']
            out += recs
            files += [f] * len(recs)
    mend_places(out, files)
    mend_dates(out, files)
    # one left out by hand must not push its twin out
    cur = read_json(os.path.join(TOOLS, 'curated', 'event_overrides.json'))['overrides']
    left_out = {o['q'] for o in cur if o.get('drop')}
    keep = [n for n, e in enumerate(out) if e['i'] not in left_out]
    return drop_twins(drop_article_twins([out[n] for n in keep], [files[n] for n in keep]))


def person_key(label):
    """A person's name as a key that two sources share: no accents, no bracketed part, the words in any order."""
    t = re.sub(r'^(Birth|Death) of ', '', label)
    t = re.sub(r'\([^)]*\)', ' ', t)
    t = ''.join(c for c in unicodedata.normalize('NFKD', t) if not unicodedata.combining(c)).lower()
    return ' '.join(sorted(re.findall(r'[a-z0-9]+', t)))


STARTS = re.compile(r'\b(?:founded|established|settled|incorporated|chartered|formed|created|built|begun|completed|'
                    r'consecrated|dedicated|opened|rebuilt|first (?:mentioned|recorded))\b')
ENDS = re.compile(r'\b(?:abandoned|demolished|destroyed|dissolved|abolished|disestablished|suppressed|closed)\b')


def told(e):
    """What a record tells of its article's subject: its birth or death, its start, its end, or the event itself."""
    if e.get('t') in ('birth', 'death'):
        return e['t']
    return 'start' if STARTS.search(e['l']) else 'end' if ENDS.search(e['l']) else 'event'


def drop_article_twins(recs, files):
    """Added records without those that a Wikidata item (wd_*.json) and the infobox of the item's own Wikipedia
    article (people*.json, dump_places*.json) both tell: Marsigli and Marsili, the "Dargah of Zafar Khan Gazi" and
    the "Zafar Khan Ghazi Mosque and Dargah". The article tells that they are one, whatever each calls it. A person is
    born and dies once, whatever years the two give; anything else is told twice when the years are at most one apart.
    The record with the fuller date stays. Of two alike it is, for anything but a person, the one with an end year,
    with topics or exactly placed; else the one of the earlier file. It takes over who took part in a battle and the
    war it belongs to. files: the file of each record."""
    def worse(n):
        r = recs[n]
        more = () if r['t'] in ('birth', 'death') else (not r.get('y2'), not r.get('g'), bool(r.get('ap')))
        return (not r.get('dd'), not r.get('m'), *more, n)
    groups = defaultdict(lambda: {'item': [], 'box': []})
    for n, e in enumerate(recs):
        side = 'item' if files[n].startswith('wd_') else \
            'box' if files[n].startswith(('people', 'dump_places')) else None
        art = side and (e.get('w') or (e.get('srcn') if side == 'box' else None))
        if art:
            groups[(art.replace('_', ' '), told(e))][side].append(n)
    gone = set()
    for (_, what), g in groups.items():
        once = what in ('birth', 'death')
        for a in g['item']:
            for b in g['box']:
                if a in gone or b in gone or not (once or abs(recs[a]['y'] - recs[b]['y']) <= 1):
                    continue
                stays, goes = sorted((a, b), key=worse)
                gone.add(goes)
                recs[stays] = {**{k: recs[goes][k] for k in ('pa', 'po') if recs[goes].get(k)}, **recs[stays]}
    return [e for n, e in enumerate(recs) if n not in gone]


def drop_twins(recs):
    """Added records without the births and deaths that two open datasets both give (a painter in the Tate's list
    and in the Met's, a composer in MusicBrainz and in MacTutor): the same name within a year of each other. The
    one with the fuller date stays; of two alike, the one of the earlier file."""
    groups = defaultdict(list)
    for n, e in enumerate(recs):
        if e.get('t') in ('birth', 'death'):
            k = person_key(e['l'])
            if len(k.split()) > 1:
                groups[(e['t'], k)].append(n)
    gone = set()
    for ns in groups.values():
        if len(ns) < 2:
            continue
        ns.sort(key=lambda n: (not recs[n].get('dd'), not recs[n].get('m'), n))
        kept = []
        for n in ns:
            if any(abs(recs[n]['y'] - recs[k]['y']) <= 1 for k in kept):
                gone.add(n)
            else:
                kept.append(n)
    return [e for n, e in enumerate(recs) if n not in gone]


def sort_key(e):
    return (e['y'], e.get('m') or 0, e.get('dd') or 0, -e['s'])


def tidy_desc(t):
    """A description of the built data as build_events.py makes it now from the full text (common.short_desc): spaces
    and stray marks tidied, and a longer text cut at a word with an ellipsis. The build used to keep the first DESC_MAX
    characters, so a description of exactly that length that does not end a sentence or a bracket was cut there, often
    in the middle of a word: it goes back to the last whole word, as short_desc cuts the full text."""
    new = tidy_text(t)
    if len(t) != DESC_MAX or re.search(r'[.!?…)\]"\'”’]$', t):
        return new
    cut = new[:DESC_MAX - 1]
    if not t.endswith(' '):
        sp = cut.rfind(' ')
        if sp >= DESC_MAX * 0.6:
            cut = cut[:sp]
    return cut.rstrip(' ,;:–—-(') + '…'


def cut_blocks(per_year):
    """The year ranges of the event blocks, as build_events.py cuts them."""
    def count(a, b):
        return sum(n for y, n in per_year.items() if a <= y < b)
    blocks = [(-200000, -10000)]
    for a, b, opts in [(-10000, -1000, [9000, 1000, 500, 100]), (-1000, 1000, [500, 100, 50]),
                       (1000, 2100, [100, 50, 25, 10, 5, 2, 1])]:
        y = a
        while y < b:
            for o in opts:
                if (y - a) % o == 0 and o <= (b - y) and (count(y, y + o) <= 900 or o == opts[-1]):
                    blocks.append((y, y + o))
                    y += o
                    break
            else:
                blocks.append((y, y + opts[-1]))
                y += opts[-1]
    return blocks


_SNAP = {}
_BINDEX = None


def snap(y):
    """(index, polities) of the map build_events.py places an event of year y on."""
    global _BINDEX
    if yearly.source(y):
        key = yearly.map_key(y)
        if key not in _SNAP:
            pols = yearly.year_doc(y)
            _SNAP[key] = (PolyIndex([(k, p['g']) for k, p in enumerate(pols)]), pols)
        return _SNAP[key]
    if _BINDEX is None:
        _BINDEX = read_json(os.path.join(DATA, 'borders', 'index.json'))['snapshots']
    best = None
    for s in _BINDEX:
        if s['y'] <= y:
            best = s['y']
    if best is None:
        return None
    if best not in _SNAP:
        doc = read_json(os.path.join(DATA, 'borders', f'{best}.json'))
        _SNAP[best] = (PolyIndex([(f['properties']['k'], f['geometry']) for f in doc['features'] if f['properties']['k'] >= 0]),
                       doc['polities'])
    return _SNAP[best]


def territory(lon, lat, y):
    si = snap(y)
    if not si:
        return None
    k = si[0].lookup(lon, lat)
    if k is None:
        k = si[0].nearest(lon, lat, 0.6)
    return si[1][k] if k is not None else None


def nearest_states(pols, pts, reach=0.6):
    """territory() for many points of one map: for each, the number of the state that contains it (the first listed),
    else of the one nearest within `reach` degrees, else None."""
    import shapely
    from shapely.geometry import shape
    gs = [shapely.make_valid(shape(p['g'])) for p in pols]
    tree, ps = shapely.STRtree(gs), shapely.points(pts)
    out = [None] * len(pts)
    for i, k in zip(*(a.tolist() for a in tree.query(ps, predicate='intersects'))):
        if out[i] is None or k < out[i]:
            out[i] = k
    left = [i for i, k in enumerate(out) if k is None]
    if left:
        for j, k in zip(*(a.tolist() for a in tree.query_nearest(ps[left], max_distance=reach, all_matches=False))):
            out[left[j]] = k
    return out


def replace(e, new):
    """Bring dict e to the content of dict new, keeping the order of e's keys (new keys go last)."""
    for k in list(e):
        if k not in new:
            del e[k]
    for k, v in new.items():
        e[k] = v


def apply_override(e, o):
    """An override as build_events.py applies it: its fields replace the record's (None removes a field) and its note
    goes in 'on'. When it moves the event in time or space, the state on the map at the event's point in the new year
    (p, pw) and the US state or colony there on the new date (c, ci) follow, unless the override sets them itself."""
    fix = o['set']
    moved = any(k in fix and fix[k] != e.get(k) for k in ('y', 'm', 'dd', 'lo', 'la'))
    e.update(fix)
    for k, v in fix.items():
        if v is None:
            del e[k]
    if o.get('note'):       # none: a place read by tools/event_places.py
        e['on'] = o['note']
    if e['i'] in region_marked and 'mi' not in fix and any(k in fix and fix[k] is not None for k in ('lo', 'la')):
        e.pop('mi', None)   # marked at a region's middle by tools/place_fix.py, put at a point of its own by hand
    if not moved or e.get('lo') is None:
        return
    if 'p' not in fix:
        t = territory(e['lo'], e['la'], e['y'])
        if t:
            e['p'], e['pw'] = t['n'], t['p']
        else:
            e.pop('p', None)
            e.pop('pw', None)
    if 'c' not in fix:
        st = us_state(e['y'], e.get('m'), e.get('dd'), e['lo'], e['la'])
        if st:
            e['c'], e['ci'] = st
        else:
            e.pop('c', None)
            e.pop('ci', None)


def war_rule(e, by_id):
    """build_events.py's rule for an event dated outside the war it is filed under (applied after the overrides)."""
    par = by_id.get(e.get('pq'))
    e.pop('dq', None)
    if not par or par['t'] != 'war' or not par.get('y2') or par['y'] - 1 <= e['y'] <= par['y2'] + 1:
        return
    years_in_name = set(re.findall(r'(?<!\d)(\d{3,4})(?!\d)', e['l'] + ' ' + e.get('w', '')))
    gap = min(abs(e['y'] - par['y']), abs(e['y'] - par['y2']))
    e2 = e.get('y2') or e['y']
    if str(abs(e['y'])) in years_in_name or (e['y'] < par['y'] and e2 > par['y2']):
        del e['po'], e['pq']
    elif e['y'] < par['y'] <= e2:
        pass
    elif gap > 20:
        del e['po'], e['pq']
        e['dq'] = 1
    else:
        e['dq'] = 1


ERAS = [('before 3000 BC', -10**6, -3000), ('3000 BC to 500 BC', -3000, -500), ('500 BC to AD 500', -500, 500),
        ('500 to 1500', 500, 1500), ('1500 to 1800', 1500, 1800), ('1800 to 1900', 1800, 1900), ('1900 to today', 1900, 3000)]
GRID_ERAS = [(-10**6, -500, 'before 500 BC'), (-500, 500, '500 BC-AD 500'), (500, 1000, '500-1000'), (1000, 1500, '1000-1500'),
             (1500, 1700, '1500-1700'), (1700, 1800, '1700s'), (1800, 1900, '1800s'), (1900, 3000, '1900-today')]
OUTSIDE = {'kept': 'outsideWar:kept (started earlier, overlaps the war)',
           'kept, doubtful': 'outsideWar:kept, date marked doubtful (within 20 years)',
           'detached, doubtful': 'outsideWar:detached and date marked doubtful (more than 20 years off)'}


def outside_war(e, by_id):
    """How build_events.py counted an event filed under a war it is dated outside of, as far as the record still
    shows it (an event detached because its name carries its year, or because it outlasts the war, shows nothing)."""
    par = by_id.get(e.get('pq'))
    if par and par['t'] == 'war' and par.get('y2') and not par['y'] - 1 <= e['y'] <= par['y2'] + 1:
        return OUTSIDE['kept, doubtful' if e.get('dq') else 'kept']
    if e.get('dq') and not e.get('pq'):
        return OUTSIDE['detached, doubtful']
    return None


def meta_delta(meta, pairs, by_id_before, by_id_after):
    """Bring the counts that build_events.py writes to data/meta.json in line with corrected records: pairs of
    (record before, record after). The region of each modern country is meta['regionOf'] (the build writes it);
    returns the ids whose region-by-era cell could not be recounted without it."""
    c, cons, grid = meta['counts'], meta['consistency'], meta['eventsByRegionEra']
    region_of = meta.get('regionOf')
    unknown = []

    def add(d, k, n, drop_zero=False):
        d[k] = d.get(k, 0) + n
        if drop_zero and d[k] == 0:
            del d[k]

    for before, e in pairs:
        if before is not None and e is not None and before['t'] != e['t']:   # a record filed under another type
            # the build's counts have no 'invention' (merge_discoveries.py marks those after the build counted them,
            # under their first type): a record moved to or from it moves no count
            if before['t'] in meta['eventsByType'] and e['t'] in meta['eventsByType']:
                add(meta['eventsByType'], before['t'], -1)
                add(meta['eventsByType'], e['t'], 1)
        for rec, n, ids in ((before, -1, by_id_before), (e, 1, by_id_after)):
            if rec is None:     # a record left out (or added)
                continue
            add(meta['eventsByEra'], next(lab for lab, a, b in ERAS if a <= rec['y'] < b), n)
            add(c, 'withCoordinates', n * (rec.get('lo') is not None))
            add(c, 'coordinatesFromLocation', n * bool(rec.get('ap')))
            add(c, 'placedInModernCountry', n * bool(rec.get('mc')))
            # 'mi' with a parent: placed in the parent event's country (the build's last fallback)
            add(cons, 'placedByParent', n * bool(rec.get('mi') and rec.get('pq')))
            k = outside_war(rec, ids)
            if k:
                add(cons, k, n)
                add(cons, 'outsideWar', n)
        if region_of is None:
            unknown.append((e or before)['i'])
            continue
        for rec, n in ((before, -1), (e, 1)):
            if rec is None or rec['t'] in ('birth', 'death'):
                continue
            rg = region_of.get(rec.get('mc'), 'unplaced')
            era = next(lab for a, b, lab in GRID_ERAS if a <= rec['y'] < b)
            add(grid.setdefault(rg, {}), era, n, drop_zero=True)
    return unknown


WIKI_REV = re.compile(r'https://en\.wikipedia\.org/w/index\.php\?title=([^&]+)&oldid=(\d+)$')


def compact_src(evs):
    """A source that is a revision of the Wikipedia article the record names (srcn) is kept as '@' and the
    revision's id; js/main.js puts the link together again (about 50 MB less to publish)."""
    import urllib.parse
    for e in evs:
        m = WIKI_REV.match(e.get('src') or '')
        if m and e.get('srcn') and urllib.parse.quote(e['srcn'].replace(' ', '_'), safe='') == m.group(1):
            e['src'] = '@' + m.group(2)


def main(check=False):
    overrides = read_json(os.path.join(TOOLS, 'curated', 'event_overrides.json'))['overrides']
    drops = [o for o in overrides if o.get('drop')]
    placed = found_places(overrides)   # read by tools/event_places.py: they go before the corrections by hand
    overrides = [o for o in overrides if not o.get('drop')]
    index = read_json(os.path.join(EV, 'index.json'))
    blocks = {b['f']: read_json(os.path.join(EV, b['f'])) for b in index['blocks']}
    raw0 = {f: json.dumps(d, ensure_ascii=False, separators=(',', ':')) for f, d in blocks.items()}
    where, by_id = {}, {}
    for f, d in blocks.items():
        for e in d['events']:
            where[e['i']] = f
            by_id[e['i']] = e
    # the per-year counts as the build wrote them (they also count events beyond the last block, e.g. a year 2200)
    per_year0 = Counter({int(y): n for y, n in index['counts'].items()})
    cut0 = cut_blocks(per_year0)
    built = [(b['a'], b['b']) for b in index['blocks']]
    if [ab for ab in cut0 if any(ab == x for x in built)] != built:
        sys.exit('event_patch: the event blocks in data/events/ are not the ones build_events.py would cut; run the full build')

    changed, moved, log = [], [], []
    meta_pairs = []   # (record before, record after) in the order the changes were made, for data/meta.json
    # types the Wikidata classes got wrong, as build_events.py gives them now (classify.retype), before the overrides
    # as there: a school shooting filed as a disaster, a film movement as a revolt, a pogrom as a war
    # and a sentence from a year article gets the type classify.py's rules give it now, where a rule matches (the
    # build falls back on the article's section heading where none does, which the data does not keep), unless an
    # override sets it by hand
    first = {}        # id -> the record before that, for one an override changes too
    by_hand = {o['q'] for o in overrides}
    typed_by_hand = {o['q'] for o in overrides if o.get('drop') or 't' in (o.get('set') or {})}
    for e in by_id.values():
        if e['i'] in typed_by_hand:
            continue          # its hand correction sets the type (or leaves it out), and wins
        t, why = retype(e), 'by its own name and description'
        if not t and e['i'] not in by_hand and e['i'][:2] in ('yp', 'wp'):
            t = rule_type(e.get('d') or e['l']) if e['i'].startswith('yp') else rule_type(e.get('d') or '', e['l'])
            t, why = (t if t != e['t'] else None), "by its sentence, as classify.py's rules give it now"
        if t:
            first[e['i']] = copy.deepcopy(e)
            e['t'] = t
            meta_pairs.append((first[e['i']], copy.deepcopy(e)))
            log.append(f'{e["i"]} {e["l"]}: t {first[e["i"]]["t"]!r} -> {t!r} ({why})')
    # the modern country at an event's point where today's map keeps the recognised border and Natural Earth's own
    # map does not (curated/modern_fix.json, tools/modern_patch.py: Crimea in Ukraine, the Golan Heights in Syria),
    # as build_events.py places it now; one set by hand wins (an override that moves a point sets it). Before the
    # states below: an event after 2019 takes the state drawn at its point when it is in its modern country
    mc_by_hand = {o['q'] for o in placed + overrides if 'mc' in o['set']}
    redrawn = Counter()

    def set_mc(e, mc, why):
        before = copy.deepcopy(e)
        if e['i'] not in {x['i'] for _, x in changed}:
            first.setdefault(e['i'], before)
        if mc:
            e['mc'] = mc
        else:                       # the point of a sea (curated/modern_towns.json)
            e.pop('mc', None)
        meta_pairs.append((before, copy.deepcopy(e)))
        redrawn[(before.get('mc'), mc)] += 1
        log.append(f'{e["i"]} {e["l"]}: mc {before.get("mc")!r} -> {mc!r} ({why})')

    for e in by_id.values():
        if e['i'] in mc_by_hand or e.get('lo') is None:
            continue
        mc = modern_today(e.get('mc'), e['lo'], e['la'])
        if mc != e.get('mc'):
            set_mc(e, mc, "today's map at the recognised border")
    # the state at an event's point, after a change of the maps, as build_events.py places it: a point on a part
    # that the map draws over a larger shape belongs to that part (yearly.year_doc lists those first: Scotland,
    # which Cliopatria draws inside the Kingdom of England from 1609 to 1706, curated/clio_dates.json 'over'),
    # and an event whose state is no longer drawn in its year (a name the curated corrections change, 'as') takes
    # the state drawn there now. So does one under a name that curated/clio_parts.json splits or trims in its year
    # (Dutch Brazil drawn out of New Netherland, the Comoros left out of French India): it takes the part drawn at
    # its point, or no state where none is drawn. Foundings and endings name their own state, drawn or not (one
    # under a split name that is not its own is placed again); a state set by hand wins.
    placed_by_hand = {o['q'] for o in overrides if 'p' in o['set']}
    parts_rules = [r for r in read_json(os.path.join(TOOLS, 'curated', 'clio_parts.json'))['rows'] if r.get('parts')]
    def set_state(e, n, key):
        """The state (p) and its colour key (pw) of an event, None for no state."""
        if (e.get('p'), e.get('pw')) == (n, key):
            return
        before = copy.deepcopy(e)
        first.setdefault(e['i'], before)
        if n:
            e['p'], e['pw'] = n, key
        else:
            e.pop('p', None)
            e.pop('pw', None)
        meta_pairs.append((before, copy.deepcopy(e)))
        if before.get('p') != n:
            replaced[(before.get('p'), n)] += 1

    def split_names(y):
        return {n for r in parts_rules if r['from'] <= y <= r['to'] for n in [r['name']] + [pt.get('as', r['name']) for pt in r['parts']]}

    # the dated maps (1886 to today): every event with a point of its own takes the state drawn there now, or none
    # where none is drawn within 0.6 degrees, as build_events.py places it. Foundings and endings name their own
    # state, a ruler the state of the office, and an event placed by its country ('mi') that country's state: these
    # keep it while it is on the map of the year, under its present name (RENAMED)
    dated_from = yearly.ranges()['dated'][0]
    replaced = Counter()
    drawn_in = {}

    def drawn_names(y):
        key = yearly.map_key(y)
        if key not in drawn_in:
            drawn_in[key] = {q['n']: q['p'] for q in reversed(yearly.year_doc(y))}
        return drawn_in[key]

    groups = defaultdict(list)
    for e in by_id.values():
        if e['y'] < dated_from or e['i'] in placed_by_hand:
            continue
        # Jerusalem from 1948 keeps the state it has: the maps draw the line of 1949 through the city too coarsely to
        # tell its west from its east
        in_jerusalem = e['y'] >= 1948 and 35.16 <= (e.get('lo') or 0) <= 35.27 and 31.71 <= e['la'] <= 31.86
        named = e['i'][0] in 'rfx' or e.get('mi') or e.get('lo') is None or (in_jerusalem and e.get('p'))
        if not named:
            groups[yearly.map_key(e['y'])].append(e)
        elif e.get('p'):
            here = drawn_names(e['y'])
            n = e['p'] if e['p'] in here else RENAMED.get(e['p'], e['p'])
            if n in here:
                set_state(e, n, here[n])
            elif n != e['p'] and e['i'][0] not in 'fx':
                set_state(e, n, e.get('pw'))
            elif e.get('lo') is not None and e['i'][0] not in 'rfx':
                groups[yearly.map_key(e['y'])].append(e)
    for (_, y), evs_ in groups.items():
        pols = yearly.year_doc(y)
        for e, k in zip(evs_, nearest_states(pols, [(e['lo'], e['la']) for e in evs_])):
            t = pols[k] if k is not None else {}
            set_state(e, t.get('n'), t.get('p'))
    if replaced:
        log.append(f'states of {sum(replaced.values())} events looked up again on the dated maps; the most common changes: '
                   + ', '.join(f'{a} -> {b}: {n}' for (a, b), n in replaced.most_common(60)))

    for e in by_id.values():
        if e['i'] in placed_by_hand or e.get('lo') is None or not e.get('p') or e['y'] >= dated_from:
            continue
        cut = e['p'] in split_names(e['y']) and not (e['i'][0] in 'fx' and e['p'] in e['l'])
        if e['i'][0] in 'fx' and not cut:
            continue
        si = snap(e['y'])
        if not si:
            continue
        drawn = {p['n'] for p in si[1]}
        if e['p'] in drawn and not cut and not any(p.get('o', 0) > 0 for p in si[1]):
            continue
        t = territory(e['lo'], e['la'], e['y'])
        if cut:
            if (t['n'] if t else None) == e['p'] or (t and not t.get('p')):
                continue
        elif not t or t['n'] == e['p'] or not t.get('p') or (e['p'] in drawn and not t.get('o', 0) > 0):
            continue
        before = copy.deepcopy(e)
        first.setdefault(e['i'], before)
        if t:
            e['p'], e['pw'] = t['n'], t['p']
        else:
            del e['p']
            e.pop('pw', None)
        meta_pairs.append((before, copy.deepcopy(e)))
        log.append(f'{e["i"]} {e["l"]}: p {before["p"]!r} -> {e.get("p")!r} (the state at its point on the map of {e["y"]})')
    # descriptions and names as build_events.py makes them now (tidy_desc, common.tidy_label), the copies in the
    # blocks' 'ongoing' lists too; one that an override sets is left to the override. A name's rows in the timelines
    # and its search entry follow (below)
    d_by_hand = {o['q'] for o in overrides if 'd' in o['set']}
    l_by_hand = {o['q'] for o in overrides if 'l' in o['set']}
    tidied, cut_back, renamed = set(), set(), set()
    for d in blocks.values():
        for e in d['events'] + d['ongoing']:
            t = e.get('d')
            if t and e['i'] not in d_by_hand and tidy_desc(t) != t:
                e['d'] = tidy_desc(t)
                tidied.add(e['i'])
                if e['d'].endswith('…') and not t.endswith('…'):
                    cut_back.add(e['i'])
            if e['i'] not in l_by_hand and tidy_label(e['l']) != e['l']:
                log.append(f'{e["i"]}: name {e["l"]!r} -> {tidy_label(e["l"])!r} (spacing, wiki marks)')
                e['l'] = tidy_label(e['l'])
                renamed.add(e['i'])
    if tidied:
        log.append(f'descriptions tidied: {len(tidied)}, of which {len(cut_back)} cut in the middle of a word were taken '
                   'back to the last whole word')
    for o in placed + overrides:
        e = by_id.get(o['q'])
        if e is None:
            if o.get('note'):
                log.append(f'{o["q"]}: not in the data (left out by the build?)')
            continue
        fix = o['set']
        if 'p' in fix and 'pw' not in fix:
            sys.exit(f'event_patch: {o["q"]}: an override that sets p must set pw too')
        if ('lo' in fix or 'la' in fix) and 'mc' not in fix:
            sys.exit(f'event_patch: {o["q"]}: an override that moves the point must set mc (the modern country) too')
        new = copy.deepcopy(e)
        apply_override(new, o)
        if new == e:
            continue
        if new['y'] != e['y'] and new.get('lo') is None and new.get('p'):
            si = snap(new['y'])
            if si and new['p'] not in {p['n'] for p in si[1]}:
                log.append(f'{e["i"]}: note: {new["p"]} is not on the map of {new["y"]} (set p and pw in the override)')
        war_rule(new, by_id)
        if new['y'] != e['y'] or new.get('y2') != e.get('y2'):
            for c in by_id.values():   # events filed under a war whose dates changed
                if c.get('pq') == e['i'] and c is not e:
                    c0 = copy.deepcopy(c)
                    war_rule(c, {**by_id, e['i']: new})
                    if c != c0:
                        meta_pairs.append((c0, copy.deepcopy(c)))
                        log.append(f'  {c["i"]} {c["l"]} (filed under it): ' + ', '.join(
                            f'{k} {c0.get(k)!r} -> {c.get(k)!r}' for k in sorted(set(c0) | set(c)) if c0.get(k) != c.get(k)))
        before = copy.deepcopy(e)
        replace(e, new)
        changed.append((first.pop(e['i'], before), e))
        meta_pairs.append((before, copy.deepcopy(e)))
        if e['y'] != before['y']:
            moved.append(e['i'])
        log.append(f'{e["i"]} {e["l"]}: ' + ', '.join(f'{k} {before.get(k)!r} -> {e.get(k)!r}' for k in sorted(set(before) | set(e))
                                                       if k != 'on' and before.get(k) != e.get(k)))
    # an event without a point of its own, placed by the war it is filed under ('mi'), takes that war's modern
    # country again, as the build gives it (after the overrides: one may set the war's)
    for e in by_id.values():
        if not e.get('mi') or e.get('lo') is not None or e['i'] in mc_by_hand:
            continue
        par, hops = by_id.get(e.get('pq')), 0
        while par is not None and not par.get('mc') and hops < 3:
            par, hops = by_id.get(par.get('pq')), hops + 1
        if par is not None and par.get('mc') and par['mc'] != e['mc'] and (par['mc'], e['mc']) in {
                (r['to'], r['from']) for r in modern_rules()}:
            set_mc(e, par['mc'], f'the country of {par["i"]}, the war it is filed under')
    if redrawn:
        moves = sorted(redrawn.items(), key=lambda x: (str(x[0][0]), str(x[0][1])))      # some had no country
        log.append("today's map at the recognised border: " + ', '.join(f'{a} -> {b}: {n}' for (a, b), n in moves))
    changed += [(b, by_id[i]) for i, b in first.items()]
    # records left out by hand
    removed = []
    dropped = {o['q'] for o in drops}
    for o in drops:
        e = by_id.get(o['q'])
        if e is None:
            continue
        # events filed under it that stay would point at a record that is gone (those left out with it do not)
        if any(c.get('pq') == e['i'] and c['i'] not in dropped for c in by_id.values()):
            sys.exit(f'event_patch: {o["q"]}: other events are filed under it; leave it out with a full build')
        removed.append(e)
        meta_pairs.append((copy.deepcopy(e), None))
        log.append(f'{e["i"]} {e["l"]}: left out')
    # records dated after today: build_events.py leaves them out (an election to come is not history yet, nor is a
    # hypothetical war), but data built before it had that rule kept some; an event under way (begun, with an end to
    # come) stays
    today = datetime.date.today()
    for e in list(by_id.values()):
        if e in removed or (e['y'], e.get('m') or 0, e.get('dd') or 0) <= (today.year, today.month, today.day):
            continue
        if any(c.get('pq') == e['i'] for c in by_id.values()):
            sys.exit(f'event_patch: {e["i"]}: dated after today, but other events are filed under it; run the full build')
        removed.append(e)
        meta_pairs.append((copy.deepcopy(e), None))
        log.append(f'{e["i"]} {e["l"]} ({e["y"]}): left out, dated after today')
    # a record tools/topic_years.py added before ('tp…') that its file no longer has (the script now reads that
    # line otherwise, or leaves it out) goes
    in_files = {e0['i'] for e0 in added_records()}
    for e in list(by_id.values()):
        if e['i'].startswith('tp') and e['i'] not in in_files and e not in removed:
            removed.append(e)
            meta_pairs.append((copy.deepcopy(e), None))
            log.append(f'{e["i"]} {e["l"]} ({e["y"]}): left out, no longer in tools/curated/added/')
    gone = {e['i'] for e in removed}
    changed = [(b, e) for b, e in changed if e['i'] not in gone]
    # records added by hand (tools/curated/added/*.json: sentences from Wikipedia's "YEAR in sports", "YEAR in
    # music" and like articles, tools/topic_years.py): one not in the data yet goes in, with the state on the map at
    # its point in its year and the modern country there at the recognised border, and with its corrections by hand
    # (one that dedupe_events.py takes out comes in again here each time)
    added = []
    fixes = defaultdict(list)
    for o in placed + overrides:
        fixes[o['q']].append(o)
    for e0 in added_records():
        if e0['i'] in by_id or e0['i'] in dropped:
            continue
        on = {**e0, **{k: v for o in fixes.get(e0['i'], ()) for k, v in o['set'].items()}}
        if (on['y'], on.get('m') or 0, on.get('dd') or 0) > (today.year, today.month, today.day):
            continue
        e = dict(e0)
        e['l'] = tidy_label(e['l'])
        if e.get('d'):
            e['d'] = tidy_desc(e['d'])
        mc = modern_today(e.get('mc'), e.get('lo'), e.get('la'))
        if mc:
            e['mc'] = mc
        else:
            e.pop('mc', None)
        if e.get('lo') is not None and not e.get('p'):
            t = territory(e['lo'], e['la'], e['y'])
            if t:
                e['p'], e['pw'] = t['n'], t['p']
            st = us_state(e['y'], e.get('m'), e.get('dd'), e['lo'], e['la'])
            if st:
                e['c'], e['ci'] = st
        for o in fixes.get(e['i'], ()):
            apply_override(e, o)
        by_id[e['i']] = e
        added.append(e)
        meta_pairs.append((None, copy.deepcopy(e)))
    if added:
        log.append(f'{len(added)} record(s) added from tools/curated/added/')
    # one added earlier takes what its file now gives (tools/topic_years.py reads its article better as it improves):
    # its name, type, date, place, text and rank, and who took part; but what an override sets stays
    added_ids = {e['i'] for e in added}
    by_hand = defaultdict(set)
    for o in placed + overrides:
        by_hand[o['q']] |= set(o['set'])
    for e0 in added_records():
        cur = by_id.get(e0['i'])
        if cur is None or e0['i'] in added_ids:
            continue
        now = {k: e0.get(k) for k in ('t', 'y', 'm', 'dd', 'y2', 'ya', 'dn', 'lo', 'la', 'mc', 'loc', 'ap', 'mi',
                                      'pa', 'po')}
        now['l'] = tidy_label(e0['l'])
        now['mc'] = modern_today(now['mc'], now['lo'], now['la'])
        if e0.get('d'):
            now['d'] = tidy_desc(e0['d'])
        if e0.get('s') is not None:
            now['s'] = e0['s']
        new = dict(cur)
        for k, v in now.items():
            if k in by_hand.get(e0['i'], ()):
                continue
            if v is None:
                new.pop(k, None)
            else:
                new[k] = v
        if new == cur:
            continue
        if any(new.get(k) != cur.get(k) for k in ('y', 'm', 'dd', 'lo', 'la')):
            for k in ('p', 'pw', 'c', 'ci'):
                new.pop(k, None)
            if new.get('lo') is not None:
                t = territory(new['lo'], new['la'], new['y'])
                if t:
                    new['p'], new['pw'] = t['n'], t['p']
                st = us_state(new['y'], new.get('m'), new.get('dd'), new['lo'], new['la'])
                if st:
                    new['c'], new['ci'] = st
        before = copy.deepcopy(cur)
        replace(cur, new)
        changed.append((first.pop(cur['i'], before), cur))
        meta_pairs.append((before, copy.deepcopy(cur)))
        if before['l'] != cur['l']:
            log.append(f'{cur["i"]}: name {before["l"]!r} -> {cur["l"]!r}')
        if before['t'] != cur['t']:
            log.append(f'{cur["i"]} {cur["l"]}: t {before["t"]!r} -> {cur["t"]!r} (as its file gives it)')
        if any(before.get(k) != cur.get(k) for k in ('y', 'm', 'dd')):
            log.append(f'{cur["i"]} {cur["l"]}: date now {[cur.get(k) for k in ("y", "m", "dd")]}, was '
                       f'{[before.get(k) for k in ("y", "m", "dd")]}')
        if before.get('d') != cur.get('d'):
            log.append(f'{cur["i"]} {cur["l"]}: text now {cur["d"]!r}')
        if before.get('lo') != cur.get('lo') or before.get('loc') != cur.get('loc'):
            log.append(f'{cur["i"]} {cur["l"]}: placed again, {before.get("loc") or before.get("mc")} -> '
                       f'{cur.get("loc") or cur.get("mc")}')
    for e in removed:
        del by_id[e['i']]
        blocks[where[e['i']]]['events'] = [x for x in blocks[where[e['i']]]['events'] if x is not e]
    # events corrected earlier: their timeline rows and search entries are checked too (one patched by hand may still
    # show the old label or year there)
    done = {e['i'] for _, e in changed} | added_ids
    synced = [(e, e) for e in {o['q']: by_id[o['q']] for o in overrides if o['q'] in by_id}.values() if e['i'] not in done]

    # blocks: the same cut as before, or stop
    per_year = per_year0.copy()
    for before, e in changed:
        per_year[before['y']] -= 1
        per_year[e['y']] += 1
    for e in removed:
        per_year[e['y']] -= 1
    for e in added:
        per_year[e['y']] += 1
    # (a count beyond the last block, of a year to come, goes too: the build would leave that record out now)
    per_year = Counter({y: n for y, n in per_year.items() if n > 0 and y <= today.year})
    cut = cut_blocks(per_year)
    fname = {ab: f'{ab[0]}_{ab[1]}.json' for ab in cut}
    # with these years build_events.py cuts some years into other blocks (one over 900 events into shorter ones): the
    # blocks that go hand their events to the new ones, in their order, each by the year it had before its correction
    # (a corrected one then moves to its new place below, as from any block). Both cuts run over the same span, so
    # the blocks that go cover the years of the new ones.
    recut_new = [ab for ab in cut if ab not in set(cut0)]
    recut_old = [f'{a}_{b}.json' for a, b in cut0 if (a, b) not in fname]
    recut_files = set(recut_old)

    def repoint(rows):
        """Timeline rows [id, year, label, type, block], each naming the block its event is in now if its block was cut
        anew."""
        return [[*r[:4], where.get(r[0]) or block_of(r[1]), *r[5:]] if r[4] in recut_files else r for r in rows]
    if recut_new:
        year0 = {}
        for before, e in changed:
            year0.setdefault(e['i'], before['y'])
        year0.update({e['i']: e['y'] for e in removed})

        def new_block(y):
            for a, b in recut_new:
                if a <= y < b:
                    return fname[(a, b)]
            sys.exit(f'event_patch: the blocks cut anew have no place for the year {y}')

        for a, b in recut_new:
            blocks[fname[(a, b)]] = {'a': a, 'b': b, 'events': [], 'ongoing': []}
        for f in recut_old:
            for e in blocks[f]['events']:
                blocks[new_block(year0.get(e['i'], e['y']))]['events'].append(e)
            blocks[f]['events'] = []
        for i, f in list(where.items()):
            if f in recut_old:
                where[i] = new_block(year0[i] if i in year0 else by_id[i]['y'])
        log.append('event blocks cut anew, as build_events.py cuts them with these years: ' + ', '.join(recut_old)
                   + ' -> ' + ', '.join(fname[ab] for ab in recut_new))

    def block_of(y):
        for a, b in cut:
            if a <= y < b:
                return fname[(a, b)]
        sys.exit(f'event_patch: no block for the year {y}')

    for e in added:
        dst = block_of(e['y'])
        if dst not in blocks:
            a, b = (int(x) for x in re.match(r'(-?\d+)_(-?\d+)\.json', dst).groups())
            blocks[dst] = {'a': a, 'b': b, 'events': [], 'ongoing': []}
        lst, k = blocks[dst]['events'], 0
        while k < len(lst) and sort_key(lst[k]) <= sort_key(e):
            k += 1
        lst.insert(k, e)
        where[e['i']] = dst
    # a corrected record goes to its place in the block of its year (other blocks keep their order: later build steps,
    # tools/context/merge_discoveries.py, add events without sorting them in)
    for before, e in changed:
        if sort_key(before) == sort_key(e):
            continue
        src, dst = where[e['i']], block_of(e['y'])
        blocks[src]['events'] = [x for x in blocks[src]['events'] if x is not e]
        if dst not in blocks:
            a, b = (int(x) for x in re.match(r'(-?\d+)_(-?\d+)\.json', dst).groups())
            blocks[dst] = {'a': a, 'b': b, 'events': [], 'ongoing': []}
        lst, k = blocks[dst]['events'], 0
        while k < len(lst) and sort_key(lst[k]) <= sort_key(e):
            k += 1
        lst.insert(k, e)
        where[e['i']] = dst
    # 'ongoing': long events that started before a block and run into it (the 60 most notable), as the build makes them
    order = [b for b in cut if fname[b] in blocks]
    evs = [e for ab in order for e in blocks[fname[ab]]['events']]
    evs.sort(key=sort_key)
    long_events = [e for e in evs if e.get('y2') and e['y2'] > e['y'] and e['s'] >= 8]
    touched = {b['i'] for b, _ in changed} | gone | {e['i'] for e in added}
    surprise = []
    for ab in order:
        d = blocks[fname[ab]]
        ong = sorted([e for e in long_events if e['y'] < ab[0] and e['y2'] >= ab[0]], key=lambda e: -e['s'])[:60]
        if ab in recut_new:
            # a block cut anew: the list as the build makes it
            d['ongoing'] = ong
            continue
        ids, ids0 = [x['i'] for x in ong], [x['i'] for x in d['ongoing']]
        if not touched & (set(ids) | set(ids0)):
            if ids != ids0:
                surprise.append(fname[ab])
            continue
        # the corrected records go in; the other entries stay as they are
        kept = {x['i']: x for x in d['ongoing']}
        d['ongoing'] = [x if x['i'] in touched or x['i'] not in kept else kept[x['i']] for x in ong]
    if surprise:
        sys.exit(f'event_patch: the ongoing lists of {", ".join(surprise[:5])} differ from the build\'s rule; run the full build')

    # an event of the USA just off a state's outline, which the maps draw a little inside the coast and the great
    # rivers (New York at the tip of Manhattan, Charleston), takes the state whose shore it is
    c_by_hand = {o['q'] for o in overrides if 'c' in o['set']}
    ashore = Counter()
    for d in blocks.values():
        for e in d['events'] + d['ongoing']:
            if e.get('mc') == 'US' and e.get('lo') is not None and not e.get('c') and e['i'] not in c_by_hand:
                st = shore(e)
                if st:
                    e['c'], e['ci'] = st
                    ashore[st[0]] += 1
    if ashore:
        log.append(f'the state whose shore they stand off, for {sum(ashore.values())} events of the USA: '
                   + ', '.join(f'{n} {k}' for n, k in ashore.most_common()))

    # write-ups move with their event
    wi = read_json(os.path.join(WU, 'index.json'))
    gz = {}

    def wu(f):
        if f not in gz:
            p = os.path.join(WU, f.replace('.json', '.json.gz'))
            gz[f] = [json.loads(gzip.decompress(open(p, 'rb').read())) if os.path.exists(p) else {}, False]
        return gz[f]

    # the write-ups of the events of a block cut anew go with them (to the block of the year each had before its
    # correction; a corrected one then moves on with its event below); one whose event is not in the data goes, as
    # tools/context/build_writeups.py writes none for it
    orphan_wu = []
    for f in recut_old:
        w0 = wu(f)
        for i, r in w0[0].items():
            if i in where:
                w1 = wu(where[i] if i not in year0 else new_block(year0[i]))
                w1[0][i] = r
                w1[1] = True
            else:
                orphan_wu.append(i)
        w0[0], w0[1] = {}, True
    if orphan_wu:
        log.append(f'write-ups of {len(orphan_wu)} record(s) not in the data left out: {", ".join(orphan_wu[:5])}')
    for e in removed:
        w = wu(where[e['i']])
        if w[0].pop(e['i'], None) is not None:
            w[1] = True
    for before, e in changed:
        old_f, new_f = block_of(before['y']), where[e['i']]
        if old_f != new_f:
            w0 = wu(old_f)
            if e['i'] in w0[0]:
                w1 = wu(new_f)
                w1[0][e['i']] = w0[0].pop(e['i'])
                w0[1] = w1[1] = True
        # an event that no longer links a Wikipedia article (an override removed 'w') loses the excerpt of that
        # article, as in a full build (tools/context/build_writeups.py); a write-up written for GeoHistory stays
        w = wu(new_f)
        r = w[0].get(e['i'])
        if r and r.get('k') != 1 and before.get('w') and not e.get('w'):
            del w[0][e['i']]
            w[1] = True
            continue
        # an excerpt that does not name the event's year is flagged 'yd' (tools/context/build_writeups.py)
        if r and r.get('k') != 1 and (before['y'], before.get('y2')) != (e['y'], e.get('y2')):
            flag = date_flag(' '.join(r['p']), e)
            if bool(r.get('yd')) != flag:
                if flag:
                    r['yd'] = 1
                else:
                    r.pop('yd', None)
                w[1] = True

    # timelines: rows [id, year, label, type, block] under the state's name and under 'iso:' + modern country
    ti = read_json(os.path.join(TL, 'index.json'))
    ruled = read_json(os.path.join(DATA, 'history', 'ruledby.json'))
    tdocs = {}

    def tl(key):
        if key not in tdocs:
            f = ti.get(key)
            tdocs[key] = [f, read_json(os.path.join(TL, f)) if f else None, False]
        return tdocs[key]

    # where the corrected events have rows now (a correction made by hand earlier may have left one behind)
    ids = {e['i'] for _, e in changed + synced} | gone | renamed | {e['i'] for e in added}
    file_key = {f: k for k, f in ti.items()}
    # (every row's id read and looked up: one pattern of all the ids is slow once they are many thousands)
    pat = re.compile(r'\["((?:[^"\\]|\\.)*)",')
    found = defaultdict(set)
    for f in os.listdir(TL):
        if f != 'index.json' and f in file_key:
            with open(os.path.join(TL, f), encoding='utf-8') as fh:
                for i in set(pat.findall(fh.read())) & ids:
                    found[i].add(file_key[f])

    tl_note, resynced = [], set()
    gone_by_key = {}
    for i in sorted(gone):
        for k in found[i]:
            gone_by_key.setdefault(k, set()).add(i)
    for k, ids in gone_by_key.items():
        t = tl(k)
        rows = [r for r in t[1]['events'] if r[0] not in ids]
        if rows != t[1]['events']:
            t[1]['events'] = rows
            t[1]['wars'] = [r for r in rows if r[3] == 'war'][:80]
            t[2] = True
    pending = {}
    for before, e in changed + synced + [(copy.deepcopy(e), e) for e in added]:
        if e['t'] in ('birth', 'death'):
            new_keys = set()
        else:
            new_keys = {k for k in ([e.get('p')] if e.get('p') else []) + (['iso:' + e['mc']] if e.get('mc') else [])}
        old_keys = found[e['i']] | {k for k in ([before.get('p')] if before.get('p') else [])
                                    + (['iso:' + before['mc']] if before.get('mc') else [])}
        row = [e['i'], e['y'], e['l'], e['t'], where[e['i']]]
        for k in old_keys | new_keys:
            t = tl(k)
            if t[1] is None:
                if k in new_keys and not k.startswith('iso:') and k in ruled:
                    t[0] = None
                    t[1] = {'name': k, 'ruledBy': ruled[k] or [], 'events': [], 'wars': []}
                elif k in new_keys:
                    if before is not e:
                        tl_note.append(f'{e["i"]}: no timeline for {k}')
                    continue
                else:
                    continue
            # the changes of a timeline are gathered and made at once below (one record at a time, a country's
            # timeline of tens of thousands of rows was sorted again for each of its new records)
            pend = pending.setdefault(k, ({}, {}, []))
            pend[0][e['i']] = True
            pend[1].pop(e['i'], None)
            if k in new_keys:
                pend[1][e['i']] = row
            if before is e:
                pend[2].append(e['i'])
    for k, (gone_ids, new_rows, synced_ids) in pending.items():
        t = tl(k)
        old = t[1]['events']
        rows = [r for r in old if r[0] not in gone_ids] + list(new_rows.values())
        rows.sort(key=lambda r: (r[1], r[2]))
        if rows != old:
            # (rows that differ only in naming the new block of a block cut anew were not out of line)
            if synced_ids:
                mine_old, mine_new = {}, {}
                for r in old:
                    mine_old.setdefault(r[0], []).append(r)
                for r in rows:
                    mine_new.setdefault(r[0], []).append(r)
                for i in synced_ids:
                    if repoint(mine_old.get(i, [])) != repoint(mine_new.get(i, [])):
                        resynced.add(i)
            t[1]['events'] = rows
            t[1]['wars'] = [r for r in rows if r[3] == 'war'][:80]
            t[2] = True
    # a tidied name: the rows it already has in the timelines take it (in their year, in the order of the names)
    for i in sorted(renamed - gone):
        for k in found[i]:
            t = tl(k)
            rows = sorted(([r[0], r[1], by_id[i]['l'], *r[3:]] if r[0] == i else r for r in t[1]['events']),
                          key=lambda r: (r[1], r[2]))
            if rows != t[1]['events']:
                t[1]['events'] = rows
                t[1]['wars'] = [r for r in rows if r[3] == 'war'][:80]
                t[2] = True
    # a block cut anew: the rows of its events name the block each is in now
    if recut_old:
        pat_f = re.compile('|'.join(re.escape(json.dumps(f)) for f in recut_old))
        for f in sorted(os.listdir(TL)):
            if f == 'index.json' or f not in file_key:
                continue
            with open(os.path.join(TL, f), encoding='utf-8') as fh:
                if not pat_f.search(fh.read()):
                    continue
            t = tl(file_key[f])
            for lst in (t[1]['events'], t[1].get('wars') or []):
                for r in lst:
                    if r[4] in recut_files:
                        r[4] = where.get(r[0]) or block_of(r[1])
                        t[2] = True
    # who held each territory: a territory's timeline gives its runs from data/history/ruledby.json, as
    # tools/build_timelines.py writes them (tools/build_history.py makes them again after a change of the maps)
    ruled_changed = []
    for key in sorted(ti):
        if key.startswith('iso:') or key not in ruled:
            continue
        t = tl(key)
        if t[1] is not None and t[1].get('ruledBy') != (ruled[key] or []):
            t[1]['ruledBy'] = ruled[key] or []
            t[2] = True
            ruled_changed.append(key)
    if ruled_changed:
        log.append(f'timelines: who held the territory brought in line with data/history/ruledby.json for '
                   f'{len(ruled_changed)}: {", ".join(ruled_changed[:12])}{" ..." if len(ruled_changed) > 12 else ""}')
    # the rulers in office: tools/curated/ruler_map.json "people" corrects Wikidata's offices person by person, as
    # build_events.py writes data/rulers/terms.json, and tools/build_timelines.py copies a territory's terms into its
    # timeline ("rulers")
    people = person_fixes(read_json(os.path.join(TOOLS, 'curated', 'ruler_map.json')))
    terms_p = os.path.join(DATA, 'rulers', 'terms.json')
    terms = read_json(terms_p)
    terms_fixed, rulers_fixed = [], []
    for doc in terms.values():
        lst = fix_terms(doc['terms'], people)
        if lst != doc['terms']:
            doc['terms'] = lst
            terms_fixed.append(doc['n'])
    if people:
        pat_p = re.compile(r'"(' + '|'.join(sorted({re.escape(q) for q, _ in people})) + r')"')
        for f in sorted(os.listdir(TL)):
            if f == 'index.json' or f not in file_key:
                continue
            with open(os.path.join(TL, f), encoding='utf-8') as fh:
                raw = fh.read()
            if '"rulers"' not in raw or not pat_p.search(raw):
                continue
            t = tl(file_key[f])
            lst = fix_terms(t[1].get('rulers') or [], people)
            if lst != (t[1].get('rulers') or []):
                t[1]['rulers'] = lst
                t[2] = True
                rulers_fixed.append(file_key[f])
    if terms_fixed:
        log.append(f'data/rulers/terms.json: terms corrected by hand (curated/ruler_map.json "people") for '
                   f'{len(terms_fixed)}: {", ".join(sorted(terms_fixed)[:12])}{" ..." if len(terms_fixed) > 12 else ""}')
    if rulers_fixed:
        log.append(f'timelines: rulers in office brought in line with data/rulers/terms.json for {len(rulers_fixed)}: '
                   f'{", ".join(rulers_fixed[:12])}{" ..." if len(rulers_fixed) > 12 else ""}')

    # the search list: [label, id, year, '', score, aliases]
    sp = os.path.join(DATA, 'search.json')
    search = read_json(sp)
    s_changed = False
    if gone:
        kept = [r for r in search['events'] if r[1] not in gone]
        if len(kept) != len(search['events']):
            search['events'] = kept
            s_changed = True
    for e in added:
        if e['s'] >= 8:     # as build_events.py lists them
            search['events'].append([e['l'], e['i'], e['y'], '', e['s']])
            s_changed = True
    s_rows = defaultdict(list)
    for r in search['events']:
        s_rows[r[1]].append(r)
    for before, e in changed + synced:
        for r in s_rows.get(e['i'], ()):
            if r[0] != e['l'] or r[2] != e['y']:
                r[0], r[2] = e['l'], e['y']
                s_changed = True
                if before is e:
                    resynced.add(e['i'])
    for r in search['events']:
        if r[1] in renamed and r[1] in by_id and r[0] != by_id[r[1]]['l']:
            r[0] = by_id[r[1]]['l']
            s_changed = True
    log += [f'{i} {by_id[i]["l"]}: timeline rows or search entry brought in line with the event' for i in sorted(resynced)]
    # data/meta.json: the counts the build makes (events by era and region, placement, events outside their war, hand
    # corrections) follow the changed records
    meta_p = os.path.join(DATA, 'meta.json')
    meta = read_json(meta_p)
    meta0 = copy.deepcopy(meta)
    by_id_before = dict(by_id)
    for b, _ in reversed(meta_pairs):
        if b is None:
            continue          # an added record: none before
        by_id_before[b['i']] = b      # the earliest state of each changed record
    no_region = meta_delta(meta, meta_pairs, by_id_before, by_id)
    for e in added:
        meta['counts']['events'] += 1
        if e['t'] in meta['eventsByType']:
            meta['eventsByType'][e['t']] += 1
        if e['t'] in ('birth', 'death'):
            meta['counts']['birthsDeaths'] += 1
    for e in removed:
        meta['counts']['events'] -= 1
        if e['t'] in meta['eventsByType']:     # not 'invention' (see meta_delta)
            meta['eventsByType'][e['t']] -= 1
        if e['t'] in ('birth', 'death'):
            meta['counts']['birthsDeaths'] -= 1
    meta['consistency']['handCorrections'] = sum(1 for o in overrides if o['q'] in by_id)
    if drops:
        meta['consistency']['leftOutByHand'] = len(drops)
    meta['consistency'] = dict(sorted(meta['consistency'].items()))
    if no_region:
        log.append(f'note: data/meta.json has no regionOf table, so the region-by-era counts of {", ".join(no_region)} '
                   'were not moved (a full build recounts them)')
    meta_diff = [f'{k}: {meta0[k]!r} -> {meta[k]!r}' if not isinstance(meta[k], dict) else
                 f'{k}.{kk}: {meta0[k].get(kk)!r} -> {meta[k].get(kk)!r}'
                 for k in meta for kk in (meta[k] if isinstance(meta[k], dict) else [None])
                 if (meta[k].get(kk) if kk is not None else meta[k]) != (meta0.get(k, {}).get(kk) if kk is not None else meta0.get(k))]
    if not changed and not removed and not added and not resynced and not ruled_changed and not terms_fixed and not rulers_fixed and \
            not meta_diff and not tidied and not renamed and not ashore and \
            {str(y): n for y, n in sorted(per_year.items())} == index['counts']:
        print('event_patch: every override is already in the data')
        return
    log += ['data/meta.json ' + d for d in meta_diff]

    for line in log + tl_note:
        print(line)
    out_blocks = [{'a': ab[0], 'b': ab[1], 'f': fname[ab], 'n': len(blocks[fname[ab]]['events'])}
                  for ab in cut if fname[ab] in blocks and blocks[fname[ab]]['events']]
    counts = {str(y): n for y, n in sorted(per_year.items())}
    wrote = []
    if not check:
        for f, d in blocks.items():
            if not d['events']:
                if os.path.exists(os.path.join(EV, f)):
                    os.remove(os.path.join(EV, f))
                    wrote.append(f'-{f}')
                continue
            compact_src(d['events'])
            raw = json.dumps(d, ensure_ascii=False, separators=(',', ':'))
            if raw != raw0.get(f):
                write_json(os.path.join(EV, f), d)
                wrote.append(f)
        if out_blocks != index['blocks'] or counts != index['counts']:
            write_json(os.path.join(EV, 'index.json'), {'blocks': out_blocks, 'counts': counts})
            wrote.append('events/index.json')
        for f, (d, dirty) in gz.items():
            if not dirty:
                continue
            p = os.path.join(WU, f.replace('.json', '.json.gz'))
            if not d:
                if os.path.exists(p):
                    os.remove(p)
                wi.pop(f, None)
            else:
                g = gzip.compress(json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode(), compresslevel=9, mtime=0)
                with open(p, 'wb') as fh:
                    fh.write(g)
                wi[f] = {'n': len(d), 'kb': len(g) // 1024}
            wrote.append('writeups/' + f.replace('.json', '.json.gz'))
        if any(dirty for _, dirty in gz.values()):
            if recut_new:
                # in the order of the blocks, as tools/context/build_writeups.py writes it
                pos = {fname[ab]: k for k, ab in enumerate(cut)}
                wi = dict(sorted(wi.items(), key=lambda kv: pos.get(kv[0], len(pos))))
            write_json(os.path.join(WU, 'index.json'), wi)
        for key, (f, doc, dirty) in tdocs.items():
            if not dirty:
                continue
            if not doc['events'] and not doc.get('rulers') and not doc['ruledBy']:
                if f:
                    os.remove(os.path.join(TL, f))
                    ti.pop(key, None)
                continue
            if not f:
                s = re.sub(r'[^a-z0-9]+', '-', key.lower()).strip('-')[:40] or 'x'
                f = f'{s}-{hashlib.sha1(key.encode()).hexdigest()[:6]}.json'
                ti[key] = f
            write_json(os.path.join(TL, f), doc)
            wrote.append('timelines/' + f)
        if any(t[2] for t in tdocs.values()):
            write_json(os.path.join(TL, 'index.json'), ti)
        if s_changed:
            write_json(sp, search)
            wrote.append('search.json')
        if terms_fixed:
            write_json(terms_p, terms)
            wrote.append('rulers/terms.json')
        if meta_diff:
            write_json(meta_p, meta, pretty=True)
            wrote.append('meta.json')
    print(f'event_patch: {len(changed)} event(s) corrected, {len(moved)} moved to another year'
          + (f', {len(removed)} left out' if removed else '')
          + (f', {len(added)} added' if added else '')
          + (f', {len(tidied)} description(s) tidied' if tidied else '')
          + (f', {len(renamed)} name(s) tidied' if renamed else '')
          + (f', {len(resynced)} brought in line in timelines or search' if resynced else '') + '; '
          + (f'{len(wrote)} file(s) written' if not check else 'nothing written (--check)'))
    if added and not check:
        print('now run dedupe_events.py --write: a curated event it had left out as a double is added again here')


if __name__ == '__main__':
    main(check='--check' in sys.argv)
