"""Rule 9 audit of the hand-written write-ups: every cited source is checked with fetch_pages.verdict() (robots.txt
and Content-Signal, cached in ~/.cache/geohistory/fetch/robots/ for a week), and each entry citing a refused source is listed with
the claims that rest on refused sources alone and the number of usable sources it keeps.

Usage: python3 tools/context/writeup_sources.py [--json OUT.json] [--all]
  --all   also list entries in tools/curated/writeups/held.json (left out by default: they are not served)
Exit status 1 when a served entry cites a refused source.
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from common import TOOLS, read_json  # noqa: E402
from fetch_pages import verdict  # noqa: E402

D = os.path.join(TOOLS, 'curated', 'writeups')


def main():
    a = sys.argv[1:]
    held = set(read_json(os.path.join(D, 'held.json')).get('ids', [])) if os.path.exists(os.path.join(D, 'held.json')) else set()
    cache, out = {}, {}
    for f in sorted(glob.glob(os.path.join(D, 't1', '*.json'))):
        for k, v in read_json(f).items():
            if k in held and '--all' not in a:
                continue
            bad = []
            for s in v['sources']:
                if s['url'] not in cache:
                    cache[s['url']] = verdict(s['url'])
                ok, why = cache[s['url']]
                if not ok:
                    bad.append((s, why))
            if not bad:
                continue
            good = [s for s in v['sources'] if all(s is not b for b, _ in bad)]
            only = sorted({c for b, _ in bad for c in b['supports']} - {c for s in good for c in s['supports']})
            out[k] = {'file': os.path.basename(f), 'title': v['title'], 'y': v['y'], 'held': k in held,
                      'refused': [{'url': b['url'], 'why': why} for b, why in bad],
                      'claims_resting_only_on_them': {str(c): v['claims'][c - 1] for c in only},
                      'usable_sources_left': len(good)}
    for k, w in out.items():
        print(f'{k} ({w["file"]}{", held" if w["held"] else ""}) {w["title"]}: {len(w["refused"])} refused source(s), '
              f'{len(w["claims_resting_only_on_them"])} claim(s) resting on them alone, {w["usable_sources_left"]} usable left')
        for r in w['refused']:
            print(f'    {r["url"]}  ({r["why"]})')
    served = [k for k, w in out.items() if not w['held']]
    print(f'{len(out)} entr{"y" if len(out) == 1 else "ies"} cite a refused source ({len(served)} served); '
          f'{len(cache)} source URLs checked')
    if '--json' in a:
        with open(a[a.index('--json') + 1], 'w') as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
    sys.exit(1 if served else 0)


if __name__ == '__main__':
    main()
