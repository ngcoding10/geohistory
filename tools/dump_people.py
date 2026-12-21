"""People in a Wikipedia multistream dump file: where and when each was born and died, from the article's infobox.

  python3 -I tools/dump_people.py DATA_FILE.raw DATA_FILE.meta.json OUT.jsonl

DATA_FILE is one enwiki-YYYYMMDD-pages-articles-multistreamN.xml-….bz2 file from dumps.wikimedia.org, fetched with
tools/context/fetch_pages.py (META is its .meta.json; the URL it gives is kept in each line as 'via').  Each line of
OUT is one article (namespace 0, not a redirect) whose infobox has a birth or death date and a birth or death place:
  {title, rev, box, f: {birth_date, birth_place, death_date, death_place, occupation, …}, sd: short description,
   lead: first sentence(s), cats: categories, n: article length, via}
tools/people_places.py turns these into births and deaths placed in towns.
"""
import bz2
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dump_scan import template_end, split_top  # noqa: E402

FIELDS = {'birth_date', 'birth_place', 'death_date', 'death_place', 'occupation', 'occupations', 'known_for',
          'nationality', 'sport', 'position', 'genre', 'genres', 'instrument', 'instruments', 'profession',
          'field', 'fields', 'office', 'title', 'party', 'years_active', 'label', 'module', 'name',
          'birthdate', 'birthplace', 'deathdate', 'deathplace', 'placeofbirth', 'placeofdeath', 'dateofbirth',
          'dateofdeath', 'birth_city', 'death_city', 'birth_country', 'death_country', 'cityofbirth',
          'countryofbirth', 'medaltemplates', 'clubs1', 'team', 'currentclub', 'league'}
INFOBOX = re.compile(r'\{\{\s*Infobox[ _]+([^|\n}<]+)', re.I)
SHORT = re.compile(r'\{\{\s*Short description\s*\|\s*([^}|]*)', re.I)
ALIAS = {'birthdate': 'birth_date', 'dateofbirth': 'birth_date', 'birthplace': 'birth_place',
         'placeofbirth': 'birth_place', 'cityofbirth': 'birth_city', 'deathdate': 'death_date',
         'dateofdeath': 'death_date', 'deathplace': 'death_place', 'placeofdeath': 'death_place'}


def box_fields(text, start):
    e = template_end(text, start)
    if e < 0:
        return None, -1
    f = {}
    for p in split_top(text[start + 2:e - 2])[1:]:
        if '=' not in p:
            continue
        k, v = p.split('=', 1)
        k = k.strip().lower().replace(' ', '_')
        k = ALIAS.get(k, k)
        v = re.sub(r'<!--.*?-->', '', v, flags=re.S).strip()
        if k in FIELDS and v and k not in f:
            f[k] = v[:400] if k != 'medaltemplates' else v[:200]
    return f, e


def scan_page(title, rev, text):
    box, f, end = None, None, -1
    for m in list(INFOBOX.finditer(text))[:4]:
        g, e = box_fields(text, m.start())
        if g and ('birth_date' in g or 'death_date' in g):
            box, f, end = m.group(1).strip().lower(), g, e
            break
    if not f:
        return None
    if not any(f.get(k) for k in ('birth_place', 'death_place', 'birth_city', 'death_city')):
        return None
    # infoboxes nested in this one's module= field (Infobox person + module Infobox musical artist) or later
    # ones (a footballer's box after a short Infobox person) can name the occupation
    boxes = [x.group(1).strip().lower() for x in INFOBOX.finditer(text)][:6]
    sd = SHORT.search(text[:3000])
    rest = text[end:]
    lead = re.split(r'\n==', rest, maxsplit=1)[0]
    lead = re.sub(r'<!--.*?-->', '', lead, flags=re.S)
    lead = re.sub(r'<ref[^>/]*/>|<ref[^>]*>.*?</ref>|<ref[^>]*>.*$', '', lead, flags=re.S)
    first = ''
    for p in (p.strip() for p in lead.split('\n\n')):
        q = p
        while q.startswith(('{{', '[[File:', '[[Image:', '{|')):
            if q.startswith('{{'):
                k = template_end(q, 0)
            elif q.startswith('{|'):
                k = q.find('|}') + 2 if '|}' in q else -1
            else:
                k = q.find(']]\n') + 2 if ']]\n' in q else -1
            if k <= 0:
                q = ''
                break
            q = q[k:].lstrip()
        if len(q) > 40 and "'''" in q[:400] or len(q) > 80:
            first = q
            break
    cats = [x.strip() for x in re.findall(r'\[\[\s*Category\s*:\s*([^\]|]+)', text, re.I)][:40]
    out = {'title': title, 'rev': rev, 'box': box, 'boxes': boxes, 'f': f, 'lead': first[:600], 'cats': cats,
           'n': len(text)}
    if sd:
        out['sd'] = sd.group(1).strip()[:200]
    return out


def main():
    path, meta_p, out = sys.argv[1], sys.argv[2], sys.argv[3]
    via = json.load(open(meta_p, encoding='utf-8'))['url']
    n = kept = 0
    buf = ''
    with bz2.open(path, 'rb') as fh, open(out, 'w', encoding='utf-8') as wo:
        while True:
            chunk = fh.read(1 << 24)
            if chunk:
                buf += chunk.decode('utf-8', errors='replace')
            last = buf.rfind('</page>')
            if last >= 0:
                block, buf = buf[:last + 7], buf[last + 7:]
                for pg in re.finditer(r'<page>(.*?)</page>', block, re.S):
                    s = pg.group(1)
                    n += 1
                    if '<ns>0</ns>' not in s or '<redirect' in s or ('birth_date' not in s and 'death_date' not in s
                                                                      and 'birthdate' not in s.lower()
                                                                      and 'dateofbirth' not in s.lower()):
                        continue
                    tm = re.search(r'<title>(.*?)</title>', s)
                    rm = re.search(r'<revision>\s*<id>(\d+)</id>', s)
                    xm = re.search(r'<text[^>]*>(.*?)</text>', s, re.S)
                    if not (tm and rm and xm):
                        continue
                    rec = scan_page(html.unescape(tm.group(1)), int(rm.group(1)), html.unescape(xm.group(1)))
                    if rec:
                        rec['via'] = via
                        wo.write(json.dumps(rec, ensure_ascii=False) + '\n')
                        kept += 1
            if not chunk:
                break
    print(n, 'pages;', kept, 'kept', flush=True)


if __name__ == '__main__':
    main()
