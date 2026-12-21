#!/usr/bin/env python3
"""Records from Wikipedia's "YEAR in COUNTRY" articles ("1950 in India", "1890 in Chile", "1985 in the
Philippines"): each dated line of the article's lists, in that country.

    python3 tools/country_years.py PAGES_DIR OUT.json --data data [--also FILE.json ...] [--report]

PAGES_DIR holds the articles as tools/wiki_dump.py writes them from the Wikipedia dump (NAME.raw, NAME.meta.json
with the title, and the revision read as 'final'), or as tools/context/fetch_pages.py saves them.

A line goes in when the article's year is its year and it gives its month ("26 January – The Constitution comes
into force", "May 14: …", a line under a month heading, or a line under a date line); it has five words at least,
and it is not in a section of births, deaths, office-holders (incumbents, governors), references or the like.
Left out too: a line our own events (or the records of the --also files) already tell in that year, by its text,
the article it links first, or most of its longer words.

Where: the first place the line names that our own events already know (as tools/topic_years.py reads places:
"in Salem", "at Calicut", its links), or else a town of the article's country that the line names ("in Kharagpur",
"near Kotagiri", "broadcasting from Calicut") and tools/open_more.py's towns know there; else the country's centre
point, as the build places a record whose town is not known ('mi' 1). A line that names another country and no town
there is left out (it happened abroad). An article about a land that is no single country of
today (Czechoslovakia, Yugoslavia, the Soviet Union, Korea before 1948, Palestine, …) gives only its lines that name
a known town in a country of today.

A year takes at most 1,500 such records (the recent years have hundreds of articles, the year's file of events
must stay quick to load): the year's articles in turn, each giving first its lines placed at a town. A line of a
sports section goes in only at a place it names (a win abroad is not at home), and sections of anniversaries and of
predicted or scheduled events are left out, and so is a line dated after today.

Each record is typed from its words as tools/city_timelines.py types a line, with the topics tools/topics.py reads
in it; 'd' is the line (Wikipedia, CC BY-SA 4.0), 'src' the revision read, 'srcn' the title, 'uv' 1 and 'wx' 1. Its
id is 'tpcy' + year + a hash of the title and the line.
"""
import datetime
import hashlib
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import topic_years as T          # noqa: E402  the page reader, dates, the gazetteer and the duplicate checks
import city_timelines as C       # noqa: E402  the kinds and topics of a line
import open_more                 # noqa: E402  the towns of a country (Natural Earth, ROR, the Getty)

TITLE = re.compile(r'^(?P<y>1\d{3}|20\d{2}) in (?P<c>.+)$')
SKIP = re.compile(r'incumbent|governor|office.?holder|leaders?$|heads? of|monarchs?$|cabinet|ministers?$|'
                  r'holidays?|calendar|^population|statistics|see also|^births?|^deaths?|^born|^died|by month|'
                  r'^notable people|^sources|^further reading|^external|^references|^notes|predicted|scheduled|'
                  r'upcoming|anniversar', re.I)
# a line of a sports section often tells a win abroad: it goes in only at a place it names
SPORT_SEC = re.compile(r'sport|olympic|games|championship|football|soccer|cricket|rugby|athletic|tennis|golf|'
                       r'boxing|racing|cycling|swimming', re.I)
YEAR_CAP = 1500      # records a year at most, taken from the articles in turn (a town named first)
# the names of lands in the titles that are not in our list of today's countries
LANDS = {'England': 'GB', 'Scotland': 'GB', 'Wales': 'GB', 'Northern Ireland': 'GB', 'Great Britain': 'GB',
         'the United Kingdom': 'GB', 'the United States': 'US', 'Persia': 'IR', 'Malaya': 'MY',
         'British Malaya': 'MY', 'Zaire': 'CD', 'the Belgian Congo': 'CD', 'the Congo Free State': 'CD',
         'the Democratic Republic of the Congo': 'CD', 'the Republic of the Congo': 'CG', 'Southern Rhodesia': 'ZW',
         'Rhodesia': 'ZW', 'Ceylon': 'LK', 'Burma': 'MM', 'Siam': 'TH', 'Dahomey': 'BJ', 'Upper Volta': 'BF',
         'the Philippines': 'PH', 'the Netherlands': 'NL', 'the Republic of Ireland': 'IE', 'Ireland': 'IE',
         'the Czech Republic': 'CZ', 'the Central African Republic': 'CF', 'the Dominican Republic': 'DO',
         'the Bahamas': 'BS', 'the Gambia': 'GM', 'the Maldives': 'MV', 'the United Arab Emirates': 'AE',
         'the Faroe Islands': 'FO', 'the Isle of Man': 'IM', 'the British Virgin Islands': 'VG',
         "the People's Republic of China": 'CN', 'Georgia (country)': 'GE', 'Ivory Coast': 'CI',
         'Sao Tome and Principe': 'ST'}
# lands that are no single country of today: only lines that name a known town go in
NO_CENTRE = {'Czechoslovakia', 'Yugoslavia', 'the Soviet Union', 'Palestine', 'Mandatory Palestine',
             'the British Mandate of Palestine', 'the Palestinian territories', 'Ottoman Syria', 'Europe',
             'the European Union', 'Antarctica', 'the American Old West', 'the Vietnam War', 'Somaliland'}


def country_of(name, year, G):
    if name == 'the Republic of China':
        return 'CN' if year < 1949 else 'TW'
    if name == 'Korea':
        return None if year < 1948 else 'KR'
    if name in NO_CENTRE:
        return None
    if name in LANDS:
        return LANDS[name]
    if name in G[1]:
        return G[1][name]
    return False                # not a country: the article is left out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    pages, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1]
    report = '--report' in sys.argv
    today = datetime.date.today()
    G = T.gazetteer(data)
    towns = open_more.Towns(data, G)
    # the parts of the United Kingdom: a line with no town at the part's own point, not at London (the UK's)
    REGIONS = {r: tuple(G[0][r][0][:2]) for r in ('England', 'Scotland', 'Wales', 'Northern Ireland') if G[0].get(r)}
    theirs = set()
    for i, a in enumerate(sys.argv):
        if a == '--also':
            for e in json.load(open(sys.argv[i + 1], encoding='utf-8'))['events']:
                theirs.add((e['y'], T.norm(e['d'])))
                G[5].setdefault(e['y'], []).append(T.content_words(e['d'] + ' ' + e['l']))
    recs, seen, per, skipped = [], set(), {}, []
    how = {'place': 0, 'town': 0, 'centre': 0}
    for f in sorted(os.listdir(pages)):
        if not f.endswith('.meta.json'):
            continue
        meta = json.load(open(os.path.join(pages, f), encoding='utf-8'))
        if meta.get('status') != 200:
            continue
        src = meta.get('final') or meta['url']
        title = meta.get('title') or urllib.parse.unquote(src.rsplit('/', 1)[1]).replace('_', ' ')
        m = TITLE.match(title)
        if not m:
            continue
        year, land = int(m.group('y')), m.group('c')
        iso = country_of(land, year, G)
        if iso is False:
            skipped.append(land)
            continue
        name = f[:-len('.meta.json')]
        raw = open(os.path.join(pages, name + '.raw'), encoding='utf-8', errors='replace').read()
        short = re.sub(r'^the ', '', land)
        n = 0
        for it in T.extract(raw):
            heads = it['heads']
            if any(T.SKIP_SEC.search(v) or SKIP.search(v.strip()) for v in heads.values()):
                continue
            text = T.clean(it['text'])
            mh = T.month_head(heads)
            dt = T.date_of(text, mh)
            if dt is None and it['parent']:
                pdt = T.date_of(T.clean(it['parent']) + ' – x', mh)
                if pdt:
                    dt = (pdt[0], pdt[1], text)
            if dt is None and mh:
                dt = (mh, 0, text)
            if dt is None:
                continue
            mo, dd, body = dt
            if (year, mo, dd) > (today.year, today.month, today.day):
                continue                # an event still to come
            body = T.clean(body).strip(' –—-:;')
            if re.match(r'^(1\d{3}|20\d{2})\s*[–—-]\s', body) or re.search(r'\bc\.\s*$', body):
                continue
            if not body or len(body.split()) < 5 or not re.search(r'[a-z]{3}', body):
                continue
            body = body[0].upper() + body[1:]
            if not body.endswith(('.', '!', '?', '…', '”', '"', ')')):
                body += '.'
            key = (year, T.norm(body))
            if key in seen or key in G[4] or key in theirs:
                continue
            if it['links'] and (year, it['links'][0][0]) in G[4]:
                continue
            if T.same_as_ours(year, body, G):
                continue
            seen.add(key)
            e = {'d': body}
            cands = [mm.group(1).strip() for mm in T.PLACE.finditer(body)] + [lt for lt, _ in it['links']]
            got = T.place(e, it['links'], G, cands)
            town = None
            if iso and not (got == 'place' and e['mc'] == iso):
                # a town of the country the line names: "in Kharagpur", "located in Yubari, Hokkaido",
                # "near Kotagiri", "broadcasting from Calicut"
                named = [mm.group(1) for mm in T.PLACE.finditer(body)]
                # "from X" only where the line names no place with "in" or "at" ("broadcasting from Calicut";
                # not "… from Malabar District killed … in Salem Central Prison")
                for c in named + re.findall(r'\bnear\s+([A-Z][\w\'’\-]+(?:\s+[A-Z][\w\'’\-]+)?)', body) + \
                        ([] if named else re.findall(r'\bfrom\s+([A-Z][\w\'’\-]+(?:\s+[A-Z][\w\'’\-]+)?)', body)):
                    c = re.sub(r'^the\s+', '', c.split(',')[0].strip()).rstrip('.')
                    if c and c not in G[1] and c != land:
                        pt = towns.point(c, iso)
                        if pt:
                            town = (c, pt)
                            break
            if town:
                for k in ('mi',):
                    e.pop(k, None)
                e['lo'], e['la'], e['mc'], e['loc'] = town[1][0], town[1][1], iso, town[0]
                how['town'] += 1
            elif got == 'place':
                how['place'] += 1        # where the line says it happened, in this country or abroad
            elif got == 'country' and e['mc'] != iso:
                continue                 # abroad, no town told
            elif any(SPORT_SEC.search(v) for v in heads.values()):
                continue
            elif iso and (land in REGIONS or iso in G[2]):
                for k in ('loc', 'ap', 'mi'):
                    e.pop(k, None)
                e['lo'], e['la'] = REGIONS[land] if land in REGIONS else G[2][iso]
                e['mc'], e['mi'] = iso, 1
                how['centre'] += 1
            else:
                continue
            gs = C.topics_of(body)
            label = T.label_of(body)
            rid = 'tpcy' + str(year) + '-' + hashlib.sha1((title + '|' + body).encode()).hexdigest()[:8]
            rec = {'i': rid, 'l': label, 'y': year, 'm': mo, 't': C.kind_of(body, gs), 's': 2, 'src': src,
                   'srcn': title, 'uv': 1, 'wx': 1, 'd': body, 'lo': e['lo'], 'la': e['la'], 'mc': e['mc']}
            if dd:
                rec['dd'] = dd
            if e.get('mi'):
                rec['mi'] = 1
            else:
                rec['ap'] = 1
                rec['loc'] = e['loc']
            if gs:
                rec['g'] = gs
            if report:
                rec['_sec'] = ' / '.join(heads[k] for k in sorted(heads))
            rec['_rank'] = (0 if not rec.get('mi') else 1, len(recs))
            rec['_page'] = title
            recs.append(rec)
            G[5].setdefault(year, []).append(T.content_words(body + ' ' + label))
            n += 1
        per[short] = per.get(short, 0) + n
    # at most YEAR_CAP a year: the articles of the year in turn, each giving its lines placed at a town first
    by_year, kept = {}, []
    for e in recs:
        by_year.setdefault(e['y'], {}).setdefault(e['_page'], []).append(e)
    capped = 0
    for y, pages_ in by_year.items():
        queues = [sorted(v, key=lambda e: e['_rank']) for _, v in sorted(pages_.items(), key=lambda kv: len(kv[1]))]
        take, k = [], 0
        while len(take) < YEAR_CAP and any(k < len(q) for q in queues):
            for q in queues:
                if k < len(q) and len(take) < YEAR_CAP:
                    take.append(q[k])
            k += 1
        capped += sum(len(q) for q in queues) - len(take)
        kept += take
    recs = kept
    for e in recs:
        e.pop('_rank', None)
        e.pop('_page', None)
    print(capped, 'lines over the cap of', YEAR_CAP, 'a year left out')
    recs.sort(key=lambda e: (e['y'], e.get('m') or 0, e.get('dd') or 0, e['i']))
    doc = {'source': 'Wikipedia (CC BY-SA 4.0): the "YEAR in COUNTRY" articles, as tools/country_years.py reads '
                     'them', 'events': recs}
    with open(out, 'w', encoding='utf-8') as fh:      # a record to a line: the file stays small and diffs well
        fh.write('{"source": ' + json.dumps(doc['source'], ensure_ascii=False) + ', "events": [\n')
        fh.write(',\n'.join(json.dumps(e, ensure_ascii=False) for e in recs) + '\n]}\n')
    print(len(recs), 'records;', how, ';', ', '.join(f'{k} {v}' for k, v in sorted(per.items(), key=lambda kv: -kv[1])))
    if skipped:
        from collections import Counter
        print('not countries:', ', '.join(f'{k} {v}' for k, v in Counter(skipped).most_common(60)))


if __name__ == '__main__':
    main()
