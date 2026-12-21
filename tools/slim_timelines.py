"""Write data/tl/, the timelines as the site reads them, from data/timelines/.

data/timelines/ holds a state's (and a modern country's) rows [id, year, label, type, block] for each of its
events, as tools/build_timelines.py writes them and tools/event_patch.py keeps them; the tools read them there
(audit, the patches). The site reads only a timeline's rulers in office and the years that have an event (the
"Nearest years with entries here" list), so data/tl/ keeps those alone: {"rulers", "rulersOf", "years"}, with
the same index.json. data/timelines/ is left out of the published site (_config.yml), which keeps it under the
1 GB that GitHub Pages publishes (the rows are about 180 MB, the years and rulers about 15 MB).

    python3 tools/slim_timelines.py
"""
import json
import os

from common import DATA

SRC = os.path.join(DATA, 'timelines')
OUT = os.path.join(DATA, 'tl')


def slim(doc):
    out = {}
    if doc.get('rulers'):
        out['rulers'] = doc['rulers']
        out['rulersOf'] = doc.get('rulersOf')
    out['years'] = sorted({r[1] for r in doc.get('events') or []})
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    want = set()
    wrote = 0
    for f in sorted(os.listdir(SRC)):
        if not f.endswith('.json'):
            continue
        want.add(f)
        p = os.path.join(SRC, f)
        if f == 'index.json':
            text = open(p, encoding='utf-8').read()
        else:
            with open(p, encoding='utf-8') as fh:
                text = json.dumps(slim(json.load(fh)), ensure_ascii=False, separators=(',', ':'))
        q = os.path.join(OUT, f)
        if os.path.exists(q) and open(q, encoding='utf-8').read() == text:
            continue
        with open(q, 'w', encoding='utf-8') as fh:
            fh.write(text)
        wrote += 1
    gone = [f for f in os.listdir(OUT) if f not in want]
    for f in gone:
        os.remove(os.path.join(OUT, f))
    print(f'tl: {wrote} written, {len(gone)} removed, {len(want)} in all')


if __name__ == '__main__':
    main()
