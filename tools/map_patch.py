"""Bring the search index in line with the yearly maps after a curated change of them (tools/curated/clio_dates.json,
ohm_patches.json), without the full build: tools/build_clio.py makes data/clio again, tools/build_history.py the
ruled-by history, tools/event_patch.py the events and timelines, and this script data/search.json.

- 'polities': [name, years, area, aliases]: the years a name is drawn are those of the yearly maps (Cliopatria and
  CShapes, every year a stored map stands for, consecutive years as [first, last]) and the years of the world sketch
  maps that list it (kept as they are), as tools/build_events.py writes them from tools/cache/names.json.
- 'places': [capital, state, [first, last]]: the first and last of those years.
- A name now drawn on a yearly map that has no row gets one (its largest area on those maps, in 100,000 km², and its
  aliases from tools/curated/names.json); a row whose name is no longer drawn on any map is dropped, with its places.

The full build also makes the flags (tools/build_flags.py), the state context and population (tools/context/), the
empires and the before-and-after lists (tools/build_empires.py, build_succession.py) from Wikidata and the maps;
this script does not.

Usage: python3 tools/map_patch.py [--check]
"""
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, read_json, write_json  # noqa: E402
import names as names_mod  # noqa: E402


def clio_areas():
    """{Cliopatria shape id: area in km²} from the shape files."""
    out = {}
    for f in os.listdir(os.path.join(DATA, 'clio')):
        if f.startswith('b') and f.endswith('.json'):
            for k, v in read_json(os.path.join(DATA, 'clio', f)).items():
                out[int(k)] = v['a']
    return out


def yearly_years():
    """{name: set of years it is drawn on the yearly maps}, every year a stored map stands for, and {name: largest
    area} for the Cliopatria shapes and the filled land of the CShapes years (rows with five fields are sketch-map
    territories, not shapes)."""
    out, area = defaultdict(set), defaultdict(int)
    ci = read_json(os.path.join(DATA, 'clio', 'index.json'))
    shape_a = clio_areas()
    ys = ci['years']
    for i, y in enumerate(ys):
        end = ys[i + 1] - 1 if i + 1 < len(ys) else ci['to']
        for r in read_json(os.path.join(DATA, 'clio', 'years', f'{y}.json'))['rows']:
            out[r[1]].update(range(y, end + 1))
            if len(r) == 4:
                area[r[1]] = max(area[r[1]], shape_a.get(r[0], 0))
    cs = read_json(os.path.join(DATA, 'cshapes', 'index.json'))
    # the land CShapes leaves blank, filled from Cliopatria and other outlines (tools/build_cs_fill.py): shape ids from
    # 100000 in data/cshapes/fill-N.json; some of these states are on no other map (the Mahdist State, Svalbard)
    fill_a = {}
    for c in cs['chunks']:
        if c['f'].startswith('fill-'):
            fill_a.update({int(k): v['a'] for k, v in read_json(os.path.join(DATA, 'cshapes', c['f'])).items()})
    for y in range(cs['from'], cs['to'] + 1):
        yd = read_json(os.path.join(DATA, 'cshapes', 'years', f'{y}.json'))
        for r in yd['rows'] + yd.get('under', []):   # (under: sketch-map territories, tools/build_cs_fill.py)
            out[r[1]].add(y)
        for r in yd['rows']:
            if r[0] in fill_a:
                area[r[1]] = max(area[r[1]], fill_a[r[0]])
    return out, (ci['from'], cs['to']), area


def expand(v):
    out = []
    for x in v:
        out.extend(range(x[0], x[1] + 1) if isinstance(x, list) else [x])
    return out


def compress(years, span):
    """As tools/build_events.py writes them: consecutive years of the yearly maps as [first, last]."""
    rng = []
    for y in years:
        if rng and y == rng[-1][1] + 1 and span[0] <= y - 1 and y <= span[1]:
            rng[-1][1] = y
        else:
            rng.append([y, y])
    return [r[0] if r[0] == r[1] else r for r in rng]


def main(check=False):
    yearly, span, area = yearly_years()
    snaps = {b['y'] for b in read_json(os.path.join(DATA, 'borders', 'index.json'))['snapshots']}
    sp = os.path.join(DATA, 'search.json')
    search = read_json(sp)
    years_of, log = {}, []
    for row in search['polities']:
        old = expand(row[1])
        new = sorted({y for y in old if y in snaps} | yearly.get(row[0], set()))
        years_of[row[0]] = new
        v = compress(new, span)
        if new and v != row[1]:
            log.append(f'polities: {row[0]}: {row[1]} -> {v}')
            row[1] = v
    gone = {row[0] for row in search['polities'] if not years_of[row[0]]}
    for n in sorted(gone):
        log.append(f'polities: {n}: no longer drawn on any map, dropped')
    search['polities'] = [row for row in search['polities'] if row[0] not in gone]
    search['places'] = [row for row in search['places'] if row[1] not in gone]
    for n in sorted(set(area) - set(years_of)):
        new = sorted(yearly[n])
        years_of[n] = new
        row = [n, compress(new, span), round(area[n] / 1e5, 1)] + ([names_mod.aliases(n)] if names_mod.aliases(n) else [])
        log.append(f'polities: {n}: new row {row}')
        search['polities'].append(row)
    search['polities'].sort(key=lambda r: r[0])
    for row in search['places']:
        ys = years_of.get(row[1])
        if ys and row[2] != [ys[0], ys[-1]]:
            log.append(f'places: {row[0]} ({row[1]}): {row[2]} -> {[ys[0], ys[-1]]}')
            row[2] = [ys[0], ys[-1]]
    for line in log:
        print(line)
    if log and not check:
        write_json(sp, search)
    print(f'map_patch: {len(log)} search entr{"y" if len(log) == 1 else "ies"} '
          f'{"to bring in line" if check else "brought in line"} with the maps')
    return len(log)


if __name__ == '__main__':
    main(check='--check' in sys.argv)
