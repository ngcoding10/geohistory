#!/usr/bin/env python3
"""Doubtful dates among the births and deaths that tools/wd_people_early.py takes from Wikidata (CC0).

The people passes ask Wikidata for dates slice by slice of time, so a person whose date of birth was entered wrongly
("3" for an Australian Army Reserve officer, "200" for a Canadian ice hockey player, "1492" for a South Korean actor
born in 1991) is taken as a person of that year. Each record is checked against

  - every date of birth and death Wikidata has for the person (a year known at least to the year): another date of
    the same kind more than 30 years away, or a life that the other kind's dates make shorter than nothing or longer
    than 110 years, is doubt;
  - the years and centuries its description names ("Iranian footballer (born 1998)", "American actress
    (1970-2023)", "3rd century Chinese poet"): a year more than 300 years from all of them, or outside the
    centuries named and their neighbours, read as AD or as of the Hijra, is doubt;
  - words of a later world: ice hockey, television, film, VTuber and the like before 1800, and the people of today's
    states ("American", "Canadian", "Australian", "South Korean") three centuries and more before the state.

    python3 tools/people_sanity.py [--apply] [FILE.json ...]

reports the doubtful records of the given files (by default the people files of tools/curated/added) and, with
--apply, writes the files without them. tools/wd_people_early.py leaves them out as it writes.
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOOLS, log, sparql   # noqa: E402

FILES = ['wd_people_early.json', 'wd_people_thin.json', 'wd_people_world.json', 'wd_people_far.json',
         'wd_people_east.json', 'wd_people_unplaced.json', 'wd_people_modern.json', 'wd_people_europe.json',
         'wd_people_century.json']
MODERN = re.compile(r'ice hockey|footballer|basketball|baseball|VTuber|Twitch|YouTube|streamer|\brapper|television|'
                    r'\bTV\b|\bfilm|voice act|Army Reserve|music producer|record producer|singer-songwriter|K-pop|'
                    r'racing driver|astronaut|cyclist|tennis|volleyball|handball|snooker|esports|influencer|'
                    r'pornographic|stand-up|blogger|podcaster|\bDJ\b|music video|reality show|\bmanga|\banime|'
                    r'cosplay|kickbox|taekwondo|\bORCID\b', re.I)
# the people of today's states, and the year before which the name is no one's (50 years of grace)
STATES = {'American': 1600, 'Canadian': 1600, 'Australian': 1780, 'Brazilian': 1500, 'Argentine': 1530,
          'Argentinian': 1530, 'Chilean': 1540, 'Colombian': 1500, 'Venezuelan': 1500, 'South Korean': 1945,
          'North Korean': 1945, 'Soviet': 1917, 'Israeli': 1900, 'Liberian': 1820, 'Gibraltarian': 1704,
          'New Zealand': 1790, 'Malaysian': 1900, 'Singaporean': 1900}
NATIVE = re.compile(r'Native American|Indigenous|Aboriginal|Mesoamerican|Central American|South American|'
                    r'Latin American|pre-Columbian|Māori|Maori', re.I)
YEARS = re.compile(r'(?:\b(?:born|died|b\.|d\.|c\.|ca\.|fl\.)\s*(?:in\s+)?(\d{3,4})\b)|'
                   r'(?:\b(\d{3,4})\s*[-–]\s*(\d{2,4})\b)|(?:\((\d{4})\))')
CENTURY = re.compile(r'\b(\d{1,2})(?:st|nd|rd|th)[- ]c(?:entury|\.)', re.I)
BC = re.compile(r'\bB\.?C', re.I)


def all_dates(qids):
    """{qid: {'b': {years}, 'd': {years}}}: every date of birth and death known at least to the year."""
    out = collections.defaultdict(lambda: {'b': set(), 'd': set()})
    qids = sorted(set(qids), key=lambda q: int(q[1:]))
    for i in range(0, len(qids), 400):
        chunk = qids[i:i + 400]
        q = '''SELECT ?p ?k ?d WHERE {
  VALUES ?p { %s }
  VALUES (?prop ?psv ?k) { (p:P569 psv:P569 "b") (p:P570 psv:P570 "d") }
  ?p ?prop ?st . ?st ?psv ?v . ?v wikibase:timeValue ?d ; wikibase:timePrecision ?prec . FILTER(?prec >= 9)
  ?st wikibase:rank ?rank . FILTER(?rank != wikibase:DeprecatedRank)
}''' % ' '.join('wd:' + x for x in chunk)
        for r in sparql(q, cache_key=f'people_dates_{chunk[0]}_{chunk[-1]}_{len(chunk)}'):
            m = re.match(r'(-?)0*(\d+)-', r.get('d', ''))
            if m:
                y = int(m[2]) * (-1 if m[1] else 1)
                if y <= 0:
                    y -= 1          # Wikidata counts astronomically (0 is 1 BC); our years have no year 0
                out[r['p'].rsplit('/', 1)[1]][r['k']].add(y)
    return out


def desc_years(desc):
    ys = []
    for m in YEARS.finditer(desc):
        a = m[1] or m[2] or m[4]
        ys.append(int(a))
        if m[3]:
            b = m[3]
            if len(b) < len(m[2]):          # "1670-19": the end in short
                b = m[2][:len(m[2]) - len(b)] + b
            ys.append(int(b))
    return [y for y in ys if 100 <= y <= 2100]


def doubt(kind, y, desc, dates):
    """Why the record (kind 'b' or 'd', year y) is doubtful, or None."""
    desc = desc or ''
    same = (dates or {}).get(kind, set())
    other = (dates or {}).get('d' if kind == 'b' else 'b', set())
    if any(abs(y0 - y) > 30 for y0 in same):
        return 'another date far away'
    if other:
        lo, hi = (y, y + 110) if kind == 'b' else (y - 110, y)
        if not any(lo - 1 <= o <= hi + 1 for o in other):
            return 'a life of less than nothing or more than 110 years'
    if y > 0 and not BC.search(desc):     # (a pharaoh's "(1000–0874)" is BC without saying so)
        ys = desc_years(desc)
        # a year three centuries from every year the description names, read as AD or as of the Hijra ("Founder of
        # the Ziyarid Dynasty (319–323)"), and not the same digits ("Catholic bishop (d. 1954)" for 1594)
        if ys and not any(abs(y0 - y) <= 300 or abs(hijri(y0) - y) <= 110 or sorted(str(y0)) == sorted(str(y))
                          for y0 in ys):
            return 'the years of its description'
        cs = [int(c) for c in CENTURY.findall(desc)]
        if cs and not any((c - 2) * 100 <= y <= (c + 1) * 100 or hijri((c - 1) * 100) - 100 <= y <= hijri(c * 100) + 100
                          for c in cs):
            return 'the century of its description'
    if y < 1800 and MODERN.search(desc):
        return 'words of a later world'
    if not NATIVE.search(desc):
        for name, start in STATES.items():     # (Kim Man-deok, "South Korean businesswoman", was born in 1739)
            if y < start - 300 and re.search(r'(^|[\s(-])' + name + r'\b', desc):
                return 'a people of a later state'
    return None


def hijri(h):
    """The year AD in which the year h of the Hijra falls, about."""
    return round(621.6 + h * 0.970224)


def outside_life(y, dates, from_age=0):
    """Why the year y of a marriage or a term of office is not in the person's life by every date Wikidata has for
    them (before the age of from_age by every date of birth, or after every date of death), or None."""
    born, dead = (dates or {}).get('b', set()), (dates or {}).get('d', set())
    if born and all(y < x + from_age for x in born):
        return 'before the birth' if all(y < x for x in born) else f'before the age of {from_age}'
    if dead and all(y > x + 1 for x in dead):
        return 'after the death'
    return None


def event_doubt(y, people, dates, from_age=0):
    """Why a marriage or a term of office of the year y is doubtful: people is a list of (Wikidata item, description)
    of the people in it; None when it is not."""
    for q, desc in people:
        why = outside_life(y, dates.get(q), from_age)
        if why:
            return why
        desc = desc or ''
        if y > 0 and not BC.search(desc):
            ys = desc_years(desc)
            if ys and not any(abs(y0 - y) <= 300 or abs(hijri(y0) - y) <= 110 or sorted(str(y0)) == sorted(str(y))
                              for y0 in ys):
                return 'the years of a description'
        if y < 1800 and MODERN.search(desc):
            return 'words of a later world'
    return None


def check(records, dates=None):
    """The records without the doubtful ones, and a Counter of the reasons."""
    if dates is None:
        dates = all_dates('Q' + e['i'][5:] for e in records)
    keep, why = [], collections.Counter()
    for e in records:
        r = doubt(e['i'][4], e['y'], e.get('d'), dates.get('Q' + e['i'][5:]))
        if r:
            why[r] += 1
        else:
            keep.append(e)
    return keep, why


def main():
    apply = '--apply' in sys.argv
    files = [a for a in sys.argv[1:] if not a.startswith('--')] or [
        os.path.join(TOOLS, 'curated', 'added', f) for f in FILES]
    docs = {f: json.load(open(f, encoding='utf-8')) for f in files if os.path.exists(f)}
    dates = all_dates('Q' + e['i'][5:] for d in docs.values() for e in d['events'])
    for f, doc in docs.items():
        keep, why = check(doc['events'], dates)
        gone = [e for e in doc['events'] if e not in keep]
        log(f'{os.path.basename(f)}: {len(doc["events"])} -> {len(keep)}; ' +
            ', '.join(f'{k}: {v}' for k, v in why.most_common()))
        for e in gone:
            log(f'   {e["y"]} {e["l"]} | {e.get("loc")} | {e.get("d", "")[:90]} | '
                f'{doubt(e["i"][4], e["y"], e.get("d"), dates.get("Q" + e["i"][5:]))}')
        if apply and gone:
            doc['events'] = keep
            with open(f, 'w', encoding='utf-8') as fh:
                fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')


if __name__ == '__main__':
    main()
