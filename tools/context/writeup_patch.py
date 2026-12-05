"""Put the hand-written write-ups (tools/curated/writeups/t1/*.json) into the gzipped event blocks of
data/writeups/ in place, without rebuilding the Wikipedia excerpts (tools/context/build_writeups.py needs the
CirrusSearch dump in tools/cache/, which a fresh checkout does not have). Each t1 entry replaces whatever that
event's block held for it (an excerpt or nothing), in the same record format as build_writeups.py writes.
Blocks that do not change stay byte-identical. Updates data/writeups/index.json (counts and sizes).

Entries listed in tools/curated/writeups/held.json are left out (kept back until the reason given there is dealt
with), and a hand-written record already in the data for a held id is taken out (the event then shows no write-up
until it is released).

Usage: python3 tools/context/writeup_patch.py [--check]   (--check: report what would change, write nothing)
"""
import glob
import gzip
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from common import DATA, TOOLS, read_json, write_json  # noqa: E402

DEST = os.path.join(DATA, 'writeups')


def record(w):
    return {'k': 1, 'p': w['paras'], 's': [[s['title'], s['url'], s['publisher'], s['accessed']] for s in w['sources']],
            'dis': w.get('disagree'), 'chk': w.get('checked')}


def main(check=False):
    t1 = {}
    for f in sorted(glob.glob(os.path.join(TOOLS, 'curated', 'writeups', 't1', '*.json'))):
        t1.update(read_json(f))
    hp = os.path.join(TOOLS, 'curated', 'writeups', 'held.json')
    held = set(read_json(hp).get('ids', [])) if os.path.exists(hp) else set()
    t1 = {k: v for k, v in t1.items() if k not in held}
    blocks = read_json(os.path.join(DATA, 'events', 'index.json'))['blocks']
    idx = read_json(os.path.join(DEST, 'index.json')) if os.path.exists(os.path.join(DEST, 'index.json')) else {}
    changed, added, mismatch = [], 0, []
    removed = 0
    for b in blocks:
        events = read_json(os.path.join(DATA, 'events', b['f']))['events']
        mine = {e['i']: e for e in events if e['i'] in t1}
        pulled = [e['i'] for e in events if e['i'] in held]
        if not mine and not pulled:
            continue
        name = b['f'].replace('.json', '.json.gz')
        path = os.path.join(DEST, name)
        out = json.loads(gzip.decompress(open(path, 'rb').read())) if os.path.exists(path) else {}
        before = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
        for i in pulled:
            if out.get(i, {}).get('k') == 1:
                del out[i]
                removed += 1
        for i, e in mine.items():
            w = t1[i]
            if w['y'] != e['y']:
                mismatch.append(f'{i} {w["y"]} vs {e["y"]}')
                continue
            if out.get(i, {}).get('k') != 1:
                added += 1
            out[i] = record(w)
        raw = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
        if raw == before:
            continue
        changed.append(name)
        if check:
            continue
        gz = gzip.compress(raw.encode(), compresslevel=9, mtime=0)
        with open(path, 'wb') as g:
            g.write(gz)
        idx[b['f']] = {'n': len(out), 'kb': len(gz) // 1024}
    if not check and changed:
        write_json(os.path.join(DEST, 'index.json'), idx)
    if not check:   # the count the Sources dialog gives
        cnt = os.path.join(DEST, 'count.json')
        if not os.path.exists(cnt) or read_json(cnt).get('t1') != len(t1):
            write_json(cnt, {'t1': len(t1)})
    print(f'write-ups: {len(t1)} hand-written ({len(held)} held back, {removed} of them taken out of the data), {added} newly put in, {len(changed)} block(s) {"would change" if check else "changed"}'
          + (f'; left out (year differs from the event record): {", ".join(mismatch)}' if mismatch else ''))


if __name__ == '__main__':
    main(check='--check' in sys.argv)
