"""Rule 9 audit of the hand-written write-ups: every cited source, and the page named in 'checked' as the source of the
re-check, is checked with fetch_pages.verdict() (robots.txt and Content-Signal, cached in
~/.cache/geohistory/fetch/robots/ for a week). Each entry citing a refused page is listed with the claims that rest on
refused pages alone, the number of usable sources it keeps, a re-check made against a refused page, and the places
where its text names a refused source's publisher (paragraphs, claims, 'disagree', the re-check note).

Usage: python3 tools/context/writeup_sources.py [--json OUT.json] [--all]
  --all   also list entries in tools/curated/writeups/held.json (left out by default: they are not served)
Exit status 1 when a served entry cites a refused source.
"""
import glob
import json
import os
import re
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
            ch = v.get('checked') if isinstance(v.get('checked'), dict) else {}
            by = ch.get('by')
            chk_bad = []
            for u in (by if isinstance(by, list) else [by]):
                if isinstance(u, str) and u.startswith('http'):
                    if u not in cache:
                        cache[u] = verdict(u)
                    if not cache[u][0]:
                        chk_bad.append({'url': u, 'why': cache[u][1]})
            if not bad and not chk_bad:
                continue
            names = set()
            for b, _ in bad:
                for part in re.split(r'[(),;]| and ', b.get('publisher') or ''):
                    part = part.strip()
                    if len(part) >= 4 and not part.lower().startswith(('cc ', 'wikipedia')):
                        names.add(part)
            texts = {'paras': ' '.join(v['paras']), 'claims': ' '.join(v['claims']), 'disagree': v.get('disagree') or '',
                     'checked': ch.get('result') or ''}
            named = sorted({f'{where}: {n}' for where, t in texts.items() for n in names if n.lower() in t.lower()})
            good = [s for s in v['sources'] if all(s is not b for b, _ in bad)]
            only = sorted({c for b, _ in bad for c in b['supports']} - {c for s in good for c in s['supports']})
            out[k] = {'file': os.path.basename(f), 'title': v['title'], 'y': v['y'], 'held': k in held,
                      'refused': [{'url': b['url'], 'why': why} for b, why in bad],
                      'claims_resting_only_on_them': {str(c): v['claims'][c - 1] for c in only},
                      'usable_sources_left': len(good), 'checked_against_refused': chk_bad, 'names_refused': named}
    for k, w in out.items():
        print(f'{k} ({w["file"]}{", held" if w["held"] else ""}) {w["title"]}: {len(w["refused"])} refused source(s), '
              f'{len(w["claims_resting_only_on_them"])} claim(s) resting on them alone, {w["usable_sources_left"]} usable left'
              + (', re-checked against a refused page' if w['checked_against_refused'] else '')
              + (f', names them in {", ".join(w["names_refused"])}' if w['names_refused'] else ''))
        for r in w['refused'] + w['checked_against_refused']:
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
