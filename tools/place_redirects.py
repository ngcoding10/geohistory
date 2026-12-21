"""The Wikipedia redirects of the places our dump records name: "[[Bombay]]" is a redirect to "Mumbai",
"[[Leningrad]]" to "Saint Petersburg", "[[Poona]]" to "Pune", "[[Pune, Maharashtra]]" to "Pune".

A birth_place field gives the town as the article it links to, often under the town's name of that time; our
gazetteer has the town under today's article title. This reads the dump's redirect table (which page redirects to
which title) and its multistream index (each page's id and title), both from the same dump as the scans
(https://dumps.wikimedia.org/enwiki/20261201/, fetched with tools/context/fetch_pages.py), and keeps the
redirects of the links that the scans' place fields make (tools/dump_people.py's birth_place and death_place,
tools/dump_scan.py's location fields). tools/people_places.py reads a link through them.

    python3 tools/place_redirects.py REDIRECT.sql.gz INDEX.txt.bz2 PEOPLE_SCAN_DIR PLACES_SCAN_DIR OUT.json

Output: {"source": ..., "redirects": {link title: target title}} (titles with spaces; a target's #section left
out).
"""
import glob
import gzip
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dump_places as P      # noqa: E402  links_of, TOWN_FIELDS

PEOPLE_FIELDS = ('birth_place', 'death_place', 'birthplace', 'deathplace', 'place_of_birth', 'place_of_death')
ROW = re.compile(r"\((\d+),(-?\d+),'((?:[^'\\]|\\.)*)','((?:[^'\\]|\\.)*)','((?:[^'\\]|\\.)*)'\)")


def unesc(s):
    return re.sub(r'\\(.)', r'\1', s)


def norm_title(t):
    t = t.replace('_', ' ').strip()
    return t[:1].upper() + t[1:] if t else t


def main():
    red, idx, people_dir, places_dir, out = sys.argv[1:6]
    # the links the place fields make
    want = set()
    for d, fields in ((people_dir, PEOPLE_FIELDS), (places_dir, P.TOWN_FIELDS + ('venue', 'stadium', 'arena',
                                                                                    'studio', 'recorded'))):
        for p in sorted(glob.glob(os.path.join(d, '*.jsonl'))):
            with open(p, encoding='utf-8') as fh:
                for line in fh:
                    r = json.loads(line)
                    f = r.get('f') or {}
                    for k in fields:
                        v = f.get(k)
                        if isinstance(v, str) and '[[' in v:
                            for t, _ in P.links_of(v):
                                want.add(norm_title(t.split('#')[0]))
    print('links', len(want), flush=True)
    # their page ids
    ids = {}
    # (bzcat: Python's bz2 stops early in this file of many streams)
    with subprocess.Popen(['bzcat', idx], stdout=subprocess.PIPE, text=True, encoding='utf-8') as pr:
        for line in pr.stdout:
            parts = line.rstrip('\n').split(':', 2)
            if len(parts) == 3 and parts[2] in want:
                ids[int(parts[1])] = parts[2]
    print('pages', len(ids), flush=True)
    # the redirects among them
    out_map = {}
    with gzip.open(red, 'rt', encoding='utf-8', errors='replace') as fh:
        for line in fh:
            for m in ROW.finditer(line):
                pid, ns = int(m.group(1)), int(m.group(2))
                if ns == 0 and pid in ids and not m.group(4):
                    tgt = norm_title(unesc(m.group(3)))
                    if tgt and tgt != ids[pid]:
                        out_map[ids[pid]] = tgt
    print('redirects', len(out_map), flush=True)
    doc = {'source': 'Wikipedia (CC BY-SA 4.0): the redirect table and the multistream index of the 20261201 dump, '
                     'https://dumps.wikimedia.org/enwiki/20261201/ (enwiki-20261201-redirect.sql.gz, '
                     'enwiki-20261201-pages-articles-multistream-index.txt.bz2), as tools/place_redirects.py reads '
                     'them: the redirects of the links in the place fields of the dump records',
           'redirects': dict(sorted(out_map.items()))}
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False, separators=(',', ':'))
        fh.write('\n')


if __name__ == '__main__':
    main()
