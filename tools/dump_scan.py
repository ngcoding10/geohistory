#!/usr/bin/env python3
"""Scan a whole data file of the English Wikipedia "pages-articles-multistream" dump for articles with an infobox
that gives a date (opened, founded, built, …) and a place (coordinates, a location or a city), and write what
tools/dump_places.py needs of each, one JSON line a page.

    python3 -I tools/dump_scan.py DATA_FILE.raw DATA_FILE.meta.json OUT.jsonl

DATA_FILE is one data file of the dump (enwiki-YYYYMMDD-pages-articles-multistreamN.xml-pA-pB.bz2) as
tools/context/fetch_pages.py saves it, its address in the .meta.json. A line holds: the title, the revision, the
infobox's name and its date and place fields (as written, cut at 300 characters; of a record's infobox, an
album's or a song's, where and when it was recorded and when released), the coordinates found
(the infobox's own, or a {{coord}} shown at the title), the article's first paragraph (wikitext, cut at 1,500
characters), its categories and the data file read.

The dump's text is Wikipedia's, under the Creative Commons Attribution-Share-Alike 4.0 License (the dumps' legal
page, https://dumps.wikimedia.org/legal.html). The file is untrusted input: run this with python3 -I, from a
directory that holds no Python files.
"""
import bz2
import html
import json
import re
import sys

DATE_FIELDS = {
    'opened', 'opening', 'opening_date', 'open_date', 'opened_date', 'date_opened', 'inaugurated', 'inauguration',
    'established', 'establishment', 'established_date', 'founded', 'foundation', 'founded_date', 'formed',
    'formation', 'completed', 'completion_date', 'complete', 'built', 'year_built', 'dedicated', 'first_air_date',
    'airdate', 'launch_date', 'launched', 'start_date', 'began', 'groundbreaking', 'broke_ground',
    'construction_start', 'construction_began', 'closed', 'closing_date', 'close', 'closed_date', 'demolished',
    'defunct', 'dissolved', 'disbanded', 'abolished', 'years_active', 'date', 'first', 'first_date',
    'founded_year', 'year_founded', 'built_date', 'yearbuilt', 'year_completed', 'reopened', 'rebuilt',
    'first_issue', 'firstdate', 'publishing_start', 'premiere', 'first_flight', 'introduced', 'origin_date',
}
PLACE_FIELDS = {
    'coordinates', 'coords', 'coord', 'latitude', 'longitude', 'lat', 'long', 'lon', 'lat_d', 'lat_m', 'lat_s',
    'lat_ns', 'long_d', 'long_m', 'long_s', 'long_ew', 'lat_deg', 'lon_deg', 'location', 'city', 'town',
    'origin', 'headquarters', 'hq_location', 'hq_location_city', 'hq_location_country', 'ground', 'venue',
    'place', 'settlement', 'country', 'state', 'address', 'region', 'municipality', 'locale', 'district',
    'prefecture', 'province', 'county', 'home_town', 'hometown', 'arena', 'stadium', 'city_of_license', 'area',
    'location_city', 'location_country', 'nearest_city', 'locmapin', 'map_type',
}
MORE_FIELDS = {'background', 'type', 'architectural_style', 'genre', 'current_tenants', 'tenants', 'owner',
               'operator', 'capacity', 'publisher', 'format', 'name', 'status', 'leagues', 'league', 'sport',
               'building_type', 'museum_type', 'collection', 'architect', 'designation1', 'nrhp_type',
               'classification', 'affiliations', 'style', 'denomination', 'genres', 'network', 'broadcast_area'}
KEEP = DATE_FIELDS | PLACE_FIELDS | MORE_FIELDS
# a settlement's dates come in pairs: established_title1 = Incorporated, established_date1 = 1837
PAIRED = re.compile(r'^(?:established|founded|opened|built)_?(?:title|date)\d*$')


def template_end(t, i):
    """The index just past the template that opens at t[i] ('{{'), or -1."""
    depth, n = 0, len(t)
    while i < n:
        j = t.find('{{', i)
        k = t.find('}}', i)
        if k < 0:
            return -1
        if 0 <= j < k:
            depth += 1
            i = j + 2
        else:
            depth -= 1
            i = k + 2
            if depth == 0:
                return i
    return -1


def split_top(body):
    """A template's body split at its top-level bars (those inside {{…}} or [[…]] kept)."""
    out, cur, d1, d2, i, n = [], [], 0, 0, 0, len(body)
    while i < n:
        two = body[i:i + 2]
        if two == '{{':
            d1 += 1; cur.append(two); i += 2; continue
        if two == '}}' and d1:
            d1 -= 1; cur.append(two); i += 2; continue
        if two == '[[':
            d2 += 1; cur.append(two); i += 2; continue
        if two == ']]' and d2:
            d2 -= 1; cur.append(two); i += 2; continue
        c = body[i]
        if c == '|' and not d1 and not d2:
            out.append(''.join(cur)); cur = []
        else:
            cur.append(c)
        i += 1
    out.append(''.join(cur))
    return out


def num(s):
    try:
        return float(s.strip())
    except ValueError:
        return None


def coord_of(body):
    """{{coord|…}} body → (lat, lon), or None."""
    a = [x.strip() for x in split_top(body)[1:] if '=' not in x]
    hem = [i for i, x in enumerate(a) if x.upper() in ('N', 'S', 'E', 'W')]
    try:
        if len(hem) >= 2:
            i, j = hem[0], hem[1]
            lat = sum(float(x or 0) / 60 ** k for k, x in enumerate(a[:i]))
            lon = sum(float(x or 0) / 60 ** k for k, x in enumerate(a[i + 1:j]))
            if a[i].upper() == 'S':
                lat = -lat
            if a[j].upper() == 'W':
                lon = -lon
        elif len(a) >= 2:
            lat, lon = float(a[0]), float(a[1])
        else:
            return None
    except ValueError:
        return None
    if -90 <= lat <= 90 and -180 <= lon <= 180 and (lat or lon):
        return round(lat, 4), round(lon, 4)
    return None


COORD = re.compile(r'\{\{\s*(?:coord|coordinates)\s*\|', re.I)


def coords_in(t, title_only):
    for m in COORD.finditer(t):
        e = template_end(t, m.start())
        if e < 0:
            continue
        body = t[m.start() + 2:e - 2]
        if title_only and not re.search(r'display\s*=\s*[^|}]*title', body, re.I):
            continue
        c = coord_of(body)
        if c:
            return c
    return None


def dms(f, a, b, c, h):
    try:
        v = float(f.get(a) or 0) + float(f.get(b) or 0) / 60 + float(f.get(c) or 0) / 3600
    except ValueError:
        return None
    return -v if (f.get(h) or '').strip().upper() in ('S', 'W') else v


def box_coords(f):
    for k in ('coordinates', 'coords', 'coord'):
        v = f.get(k) or ''
        if '{{' in v:
            c = coords_in(v, False)
            if c:
                return c
    la, lo = num(f.get('latitude') or f.get('lat') or ''), num(f.get('longitude') or f.get('long') or
                                                             f.get('lon') or '')
    if la is not None and lo is not None and (la or lo) and -90 <= la <= 90 and -180 <= lo <= 180:
        return round(la, 4), round(lo, 4)
    if f.get('lat_d') and (f.get('long_d') or f.get('lon_d')):
        la = dms(f, 'lat_d', 'lat_m', 'lat_s', 'lat_ns')
        lo = dms(f, 'long_d' if f.get('long_d') else 'lon_d', 'long_m', 'long_s', 'long_ew')
        if la is not None and lo is not None and -90 <= la <= 90 and -180 <= lo <= 180:
            return round(la, 4), round(lo, 4)
    return None


INFOBOX = re.compile(r'\{\{\s*Infobox[ _]+([^|\n}<]+)', re.I)


def scan_page(title, rev, text):
    m = INFOBOX.search(text)
    if not m:
        return None
    e = template_end(text, m.start())
    if e < 0:
        return None
    parts = split_top(text[m.start() + 2:e - 2])
    f = {}
    for p in parts[1:]:
        if '=' not in p:
            continue
        k, v = p.split('=', 1)
        k = k.strip().lower().replace(' ', '_')
        v = re.sub(r'<!--.*?-->', '', v, flags=re.S).strip()
        if (k in KEEP or PAIRED.match(k)) and v:
            f[k] = v[:300]
    if re.match(r'(?:album|single|song|ep)\b', m.group(1).strip(), re.I):
        # a record: where and when it was recorded, when released
        g = {}
        for p in parts[1:]:
            if '=' in p:
                k, v = p.split('=', 1)
                k = k.strip().lower()
                v = re.sub(r'<!--.*?-->', '', v, flags=re.S).strip()
                if k in ('recorded', 'released', 'studio', 'artist', 'type', 'label', 'venue', 'name') and v:
                    g[k] = v[:300]
        if not g.get('recorded') or not g.get('released'):
            return None
        f = g
    elif not any(k in DATE_FIELDS or PAIRED.match(k) for k in f):
        return None
    c = box_coords(f) or coords_in(text, True)
    if not c and not any(k in PLACE_FIELDS or k == 'recorded' for k in f):
        return None
    rest = text[e:]
    lead = re.split(r'\n==', rest, maxsplit=1)[0]
    lead = re.sub(r'<!--.*?-->', '', lead, flags=re.S)
    lead = re.sub(r'<ref[^>/]*/>|<ref[^>]*>.*?</ref>', '', lead, flags=re.S)
    # the first paragraph of prose: past the templates, files and tables the lead opens with
    paras = [p.strip() for p in lead.split('\n\n')]
    first = ''
    for p in paras:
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
    out = {'title': title, 'rev': rev, 'box': m.group(1).strip().lower(), 'f': f, 'lead': first[:1500],
           'cats': cats}
    if c:
        out['c'] = c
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
                    if '<ns>0</ns>' not in s or '<redirect' in s or 'Infobox' not in s and 'infobox' not in s:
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
