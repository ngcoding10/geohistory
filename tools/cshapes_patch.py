"""Apply tools/curated/cshapes_keep.json and cshapes_early.json to the CShapes year maps already in
data/cshapes/years/, without the CShapes source that tools/build_cshapes.py needs (a fresh checkout does not have it;
a full run applies the same rules).

Keep rules (changes most states do not recognise, drawn as an overlay instead: tools/build_occupations.py): from a
rule's date, up to its 'to', every row of the unit takes the shape id of the outline it had on the day before, and
that shape's record in data/cshapes/shapes-N.json gets 'kept', the date of the change (the panel says so). Rows
whose ruler is from tools/curated/dependency_owners.json (marked 1) take the owner of the rule that now applies
(the build's lookup, by CShapes name and then display name, on 1 July). Rows of land the map no longer draws in a
unit (the West Bank and Gaza after 10 June 1967) come from tools/curated/cs_fill.json: run tools/build_cs_fill.py
after this.

Early rules: in a rule's year the units it lists are drawn as on the rule's date: each row keeps its name, colour and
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
from common import DATA, TOOLS, read_json, write_json  # noqa: E402
from build_cshapes import early_rules, early_field, keep_rules, year_summary, year_changes, FIRST, LAST  # noqa: E402
from build_borders import power_key  # noqa: E402

YEARS = os.path.join(DATA, 'cshapes', 'years')
BASE = 100000   # the filled land's shape ids (tools/build_cs_fill.py); CShapes' own are below


def owner_of(rules, cs, name, date):
    """(colour key, ruler) of a unit from the first rule of tools/curated/dependency_owners.json that applies on
    `date`, as tools/build_cshapes.py looks it up; None when none does."""
    for r in rules.get(cs, []) + (rules.get(name, []) if name != cs else []):
        if r.get('from', 0) <= date <= r.get('until', 99991231):
            if r.get('self'):
                pk = power_key(name)
            elif r.get('key'):
                pk = r['key']
            else:
                pk = power_key(r['owner']) if r['owner'] != 'Leopold II of Belgium (Congo Free State)' else 'belgium'
            return pk, r['owner']
    return None


def keep_pass(idx, byid, doc, check):
    """The keep rules and curated owners on every year's rows (see above). Returns the years whose rows changed."""
    keep = keep_rules([s for s in byid.values() if s['id'] < BASE])
    kept_from = {}
    for old, new in keep.items():
        kept_from[new] = min(kept_from.get(new, 99999999), byid[old]['s'])
    for c in idx['chunks']:
        path = os.path.join(DATA, 'cshapes', c['f'])
        chunk = read_json(path)
        moved = []
        for sid, s in chunk.items():
            if int(sid) >= BASE or s.get('kept') == kept_from.get(int(sid)):
                continue
            moved.append(f"{s['cs']} (shape {sid}): kept {s.get('kept')} -> {kept_from.get(int(sid))}")
            if kept_from.get(int(sid)):
                s['kept'] = kept_from[int(sid)]
            else:
                s.pop('kept', None)
            byid[int(sid)]['kept'] = s.get('kept')
        if moved:
            print(f"{c['f']}: " + '; '.join(moved))
            if not check:
                write_json(path, chunk)
    owners = {}
    for r in read_json(os.path.join(TOOLS, 'curated', 'dependency_owners.json'))['rules']:
        owners.setdefault(r['name'], []).append(r)
    changed = set()
    for y in range(FIRST, LAST + 1):
        d = doc(y)
        if d is None:
            continue
        rows = []
        for r in d['rows']:
            if r[0] < BASE and r[0] in keep:
                r = [keep[r[0]]] + r[1:]
            if r[0] < BASE and len(r) > 4 and r[4] == 1:
                got = owner_of(owners, byid[r[0]]['cs'], r[1], y * 10000 + 701)
                if got is None:
                    print(f'cshapes_patch: note: {y}: {r[1]!r} has a curated ruler but no rule applies now; run the full build')
                elif (r[2], r[3]) != got:
                    r = [r[0], r[1], got[0], got[1]] + r[4:]
            rows.append(r)
        if rows != d['rows']:
            d['rows'] = rows
            changed.add(y)
    return changed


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

    kept_years = keep_pass(idx, byid, doc, check)

    rows_of = {}
    for y, (rule, swap) in sorted(early_rules([v for v in byid.values() if v['id'] < BASE]).items()):
        d = doc(y)
        if d is None:
            sys.exit(f'cshapes_patch: no map for {y} in data/cshapes/years/')
        back = {new: old for old, new in swap.items()}
        rows = []
        for r in d['rows']:
            sid = r[0]
            if sid in swap:
                r = [swap[sid]] + r[1:]
            elif sid < BASE and sid not in back and not (byid[sid]['s'] <= y * 10000 + 701 <= byid[sid]['e'] or byid[sid].get('kept')):
                print(f'cshapes_patch: note: {y}: row {r[1]!r} (shape {sid}) is not dated to 1 July')
            rows.append(r)
        missing = [new for new in swap.values() if new not in {r[0] for r in rows}]
        if missing:
            sys.exit(f'cshapes_patch: {y}: no row for the outlines of shapes {sorted(back[m] for m in missing)}')
        rows_of[y] = (rows, rule, swap)

    def final_rows(y):
        return rows_of[y][0] if y in rows_of else (doc(y) or {}).get('rows')

    changed = []
    todo = sorted(set(rows_of) | kept_years)
    for y in todo:
        d = doc(y)
        rows = final_rows(y)
        # the order the build makes the rows in (by the shape id of 1 July) does not matter: the names are distinct
        names = [r[1] for r in rows]
        if len(set(names)) != len(names):
            sys.exit(f'cshapes_patch: {y}: a name is drawn twice; run the full build')
        prev = final_rows(y - 1)
        rs, largest = year_summary(rows, byid, powers)
        need = sorted({c['f'] for c in idx['chunks'] for r in rows if c['lo'] <= r[0] <= c['hi']})
        new = {**d, 'rows': rs, 'need': need, 'largest': largest,
               'changes': year_changes(y, rows, prev, byid) if prev else d['changes']}
        if y in rows_of:
            new['early'] = early_field(*rows_of[y][1:])
        changed.append((y, new))
        nxt = doc(y + 1)
        if nxt is not None and y + 1 not in todo:
            ch = year_changes(y + 1, nxt['rows'], rows, byid)
            if ch != nxt['changes']:
                changed.append((y + 1, {**nxt, 'changes': ch}))
    n = 0
    for y, new in changed:
        old = read_json(os.path.join(YEARS, f'{y}.json'))
        if new == old:
            continue
        n += 1
        diff = [k for k in new if new.get(k) != old.get(k)]
        moved = [f'{a[1]}: shape {a[0]} -> {b[0]}' for a in old['rows'] for b in new['rows'] if a[1] == b[1] and a[0] != b[0]]
        owner = [f'{a[1]}: {a[2]}/{a[3]} -> {b[2]}/{b[3]}' for a in old['rows'] for b in new['rows'] if a[1] == b[1] and a[2:4] != b[2:4]]
        print(f'{y}: {", ".join(diff)}' + (f' ({"; ".join(moved + owner)})' if moved or owner else ''))
        if not check:
            write_json(os.path.join(YEARS, f'{y}.json'), new)
    if not n:
        print('cshapes_patch: nothing to change')


if __name__ == '__main__':
    main(check='--check' in sys.argv)
