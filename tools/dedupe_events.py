"""Take out events that are on the map twice: one happening that two sources gave us, or one source gave twice.

    python3 tools/dedupe_events.py            # list what would go
    python3 tools/dedupe_events.py --write    # take it out of data/events/ and data/timelines/

Two events are one happening only when all of this holds:
  - the same label (accents, capitals and punctuation aside), the same year, and places within about 0.3 degrees;
  - months that do not contradict each other;
  - either descriptions that are the same word for word, or two different sources of which at most one has a record per
    day or per item (see PER_ITEM): a match, concert or attack in the same town the next week is an event of its own.
Kept is the one with the month and day, then the one with a Wikipedia article, then the longer description. Run it before
tools/slim_timelines.py, which counts the years that have an event.
"""
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict

from common import DATA, read_json, write_json

# sources with one record per match, concert, launch, attack, explosion …: the same label again is another event,
# unless the whole description is the same
PER_ITEM = re.compile(r'tp(?:me|y|v|x|8|h)')
TESTS = re.compile(r'tpx')          # two nuclear tests of one day can share every word and still be two tests


def norm(s):
    return re.sub(r'[\W_]+', ' ', (s or '').lower()).strip()


def source(i):
    m = PER_ITEM.match(i)
    return m[0] if m else re.match(r'[A-Za-z]+', i)[0]


def same(a, b):
    if a['i'] == b['i'] or a.get('lo') is None or b.get('lo') is None:
        return False
    if abs(a['lo'] - b['lo']) > .3 or abs(a['la'] - b['la']) > .3:
        return False
    if a.get('m') and b.get('m') and a['m'] != b['m']:
        return False
    sa, sb = source(a['i']), source(b['i'])
    if TESTS.match(sa) or TESTS.match(sb):
        return False
    if a.get('d') and a.get('d') == b.get('d'):
        return True
    return sa != sb and not (PER_ITEM.match(sa) and PER_ITEM.match(sb))


def rank(e):
    return (e['i'][0] == 'Q', bool(e.get('m')), bool(e.get('w')), e.get('s') or 0, len(e.get('d') or ''), e['i'])


def main():
    groups = defaultdict(list)
    docs = {}
    for p in glob.glob(os.path.join(DATA, 'events', '*_*.json')):
        docs[p] = read_json(p)
        for e in docs[p]['events']:
            groups[(norm(e['l']), e['y'])].append(e)
    drop, kinds, shown = {}, Counter(), defaultdict(list)
    for es in groups.values():
        kept = []
        for e in sorted(es, key=rank, reverse=True) if len(es) > 1 else ():
            twin = next((k for k in kept if same(k, e)), None)
            if twin:
                drop[e['i']] = twin['i']
                if e.get('d') and not twin.get('d'):
                    twin['d'] = e['d']
                kind = tuple(sorted((source(e['i']), source(twin['i']))))
                kinds[kind] += 1
                shown[kind].append((twin, e))
            else:
                kept.append(e)
    print(len(drop), 'events are on the map twice')
    for k, n in kinds.most_common():
        a, b = shown[k][len(shown[k]) // 2]
        print(f"{n:5} {'/'.join(k):10} {a['y']} {a['l']}\n        keep: {(a.get('d') or '')[:170]}\n        drop: {(b.get('d') or '')[:170]}")
    if '--write' not in sys.argv:
        return
    index = read_json(os.path.join(DATA, 'events', 'index.json'))
    block = {b['f']: b for b in index['blocks']}
    for p, doc in docs.items():
        gone = [e for e in doc['events'] if e['i'] in drop]
        if gone:
            doc['events'] = [e for e in doc['events'] if e['i'] not in drop]
            write_json(p, doc)
            block[os.path.basename(p)]['n'] -= len(gone)
            for e in gone:
                y = str(e['y'])
                if y in index.get('counts', {}):
                    index['counts'][y] -= 1
    write_json(os.path.join(DATA, 'events', 'index.json'), index)
    from event_patch import meta_delta    # the totals of data/meta.json, as the build counts them
    meta = read_json(os.path.join(DATA, 'meta.json'))
    before = {e['i']: e for es in groups.values() for e in es}
    after = {i: e for i, e in before.items() if i not in drop}
    meta_delta(meta, [(before[i], None) for i in drop], before, after)
    types = Counter(e['t'] for e in after.values())       # counted, not subtracted, so that they cannot drift
    meta['counts']['events'] = len(after)
    meta['counts']['birthsDeaths'] = types['birth'] + types['death']
    meta['eventsByType'] = {t: types[t] for t in meta['eventsByType']}
    with open(os.path.join(DATA, 'meta.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    rows = 0
    for p in glob.glob(os.path.join(DATA, 'timelines', '*.json')):
        doc = read_json(p) if not p.endswith('index.json') else {}
        ev = [r for r in doc.get('events') or [] if r[0] not in drop]
        if len(ev) != len(doc.get('events') or []):
            rows += len(doc['events']) - len(ev)
            doc['events'] = ev
            write_json(p, doc)
    print(rows, 'timeline rows taken out')


if __name__ == '__main__':
    main()
