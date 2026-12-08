"""Apply tools/curated/cshapes_early.json to the CShapes year maps already in data/cshapes/years/, without the
CShapes source that tools/build_cshapes.py needs (a fresh checkout does not have it; a full run applies the same
rules). In a rule's year the units it lists are drawn as on the rule's date: each row keeps its name, colour and
ruler and takes the shape id of that date. The year file's rows are sorted by area again, and its 15 largest powers,
the shape files it needs, its list of changes since the year before and its 'early' note (the panel explains it)
are written again, as is the next year's list of changes. tools/build_cshapes.early_rules checks that the rule lists
every unit whose outline changes between 1 July and its date, so the outlines still fit together.

A rule already applied changes nothing, so the script can be run again. Afterwards: tools/build_ranks.mjs (the
powers' sizes), tools/build_colors.mjs (the colours they keep from year to year), tools/event_patch.py (events under
the listed units take the state now drawn at their point) and tools/build_version.py.

Usage: python3 tools/cshapes_patch.py [--check]   (--check: report what would change, write nothing)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, read_json, write_json  # noqa: E402
from build_cshapes import early_rules, early_field, year_summary, year_changes  # noqa: E402

YEARS = os.path.join(DATA, 'cshapes', 'years')


def main(check=False):
    idx = read_json(os.path.join(DATA, 'cshapes', 'index.json'))
    byid = {}
    for c in idx['chunks']:
        for sid, s in read_json(os.path.join(DATA, 'cshapes', c['f'])).items():
            byid[int(sid)] = {'id': int(sid), 'cs': s['cs'], 's': s['s'], 'e': s['e'], 'a': s['a'], 'kept': s.get('kept')}
    powers = read_json(os.path.join(DATA, 'powers.json'))
    docs = {}

    def doc(y):
        if y not in docs:
            p = os.path.join(YEARS, f'{y}.json')
            docs[y] = read_json(p) if os.path.exists(p) else None
        return docs[y]

    rows_of = {}
    for y, (rule, swap) in sorted(early_rules(list(byid.values())).items()):
        d = doc(y)
        if d is None:
            sys.exit(f'cshapes_patch: no map for {y} in data/cshapes/years/')
        back = {new: old for old, new in swap.items()}
        rows = []
        for r in d['rows']:
            sid = r[0]
            if sid in swap:
                r = [swap[sid]] + r[1:]
            elif sid not in back and not (byid[sid]['s'] <= y * 10000 + 701 <= byid[sid]['e'] or byid[sid].get('kept')):
                print(f'cshapes_patch: note: {y}: row {r[1]!r} (shape {sid}) is not dated to 1 July')
            rows.append(r)
        missing = [new for new in swap.values() if new not in {r[0] for r in rows}]
        if missing:
            sys.exit(f'cshapes_patch: {y}: no row for the outlines of shapes {sorted(back[m] for m in missing)}')
        rows_of[y] = (rows, rule, swap)

    changed = []
    for y, (rows, rule, swap) in rows_of.items():
        d = doc(y)
        # the order the build makes the rows in (by the shape id of 1 July) does not matter: the names are distinct
        names = [r[1] for r in rows]
        if len(set(names)) != len(names):
            sys.exit(f'cshapes_patch: {y}: a name is drawn twice; run the full build')
        prev = rows_of[y - 1][0] if y - 1 in rows_of else (doc(y - 1) or {}).get('rows')
        rs, largest = year_summary(rows, byid, powers)
        need = sorted({c['f'] for c in idx['chunks'] for r in rows if c['lo'] <= r[0] <= c['hi']})
        new = {**d, 'rows': rs, 'need': need, 'largest': largest,
               'changes': year_changes(y, rows, prev, byid) if prev else d['changes'],
               'early': early_field(rule, swap)}
        if new != d:
            changed.append((y, new))
        nxt = doc(y + 1)
        if nxt is not None and y + 1 not in rows_of:
            ch = year_changes(y + 1, nxt['rows'], rows, byid)
            if ch != nxt['changes']:
                changed.append((y + 1, {**nxt, 'changes': ch}))
    for y, new in changed:
        old = doc(y)
        diff = [k for k in new if new.get(k) != old.get(k)]
        moved = [f'{a[1]}: shape {a[0]} -> {b[0]}' for a in old['rows'] for b in new['rows'] if a[1] == b[1] and a[0] != b[0]]
        print(f'{y}: {", ".join(diff)}' + (f' ({"; ".join(moved)})' if moved else ''))
        if not check:
            write_json(os.path.join(YEARS, f'{y}.json'), new)
    if not changed:
        print('cshapes_patch: nothing to change')


if __name__ == '__main__':
    main(check='--check' in sys.argv)
