#!/usr/bin/env python3
"""The ancient Olympic Games, one record per Olympiad, from Wikipedia's "List of ancient Olympic victors" (text
CC BY-SA 4.0), fetched with tools/context/fetch_pages.py as REST HTML into DIR (wp_ancient_olympic_victors):

    python3 -I tools/ancient_olympics.py DIR tools/curated/added/ancient_olympics.json --data data

Each Olympiad the list names a victor of (776 BC to AD 385) becomes a record ('tp1o…') at Olympia in its year, under
the topic sport: the label names the winner of the stadion, whose name the Greeks gave the Olympiad, and the text
lists every victor the table gives for it, with the event, the victor's city and the sources the table names. What the
table leaves open ("Unknown name", "Unknown event", "Unknown location") is told in words or left away. Nothing else is
added: the year is the list's (marked unverified, as for the other lines taken from Wikipedia's lists), and the panel
names the article.
"""
import json
import os
import re
import sys

SRC = 'https://en.wikipedia.org/api/rest_v1/page/html/List_of_ancient_Olympic_victors'
OLYMPIA = (21.630, 37.638)


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def year(t):
    m = re.fullmatch(r'(\d+)\s*BC', t.strip())
    if m:
        return -int(m[1])
    m = re.fullmatch(r'AD\s*(\d+)', t.strip()) or re.fullmatch(r'(\d+)\s*AD', t.strip())
    return int(m[1]) if m else None


def rows(text):
    body = re.split(r'\n## ', text.split('## List', 1)[1])[0]
    out, cur = [], []
    for line in body.split('\n'):
        if line.startswith('| '):
            cur.append(line[2:].strip())
        elif not line.strip() and cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    keep = []
    for r in out:
        if len(r) < 5 or not re.fullmatch(r'\d+\s*§?', r[0]):
            continue
        y = year(r[1])
        if y is None:
            continue
        event, victor, city, src = [c.strip() for c in (r[2:] + [''])[:4]]
        if re.search(r'\d', city):
            # the cell of the victor was empty: a chariot of the city itself, and the source one cell to the left
            victor, city, src = '', victor, city
        if victor == 'No recorded victors':
            continue
        keep.append({'n': int(re.match(r'\d+', r[0])[0]), 'y': y, 'event': event, 'victor': victor,
                     'city': '' if city == 'Unknown location' else city, 'src': src})
    return keep


def event_name(e):
    """'Horse Race' -> 'horse race', "Boys' Boxing" -> "boys' boxing" (the events have no proper names)."""
    e = e.strip().lower()
    return 'event not known' if e == 'unknown event' else e


def person(r, unnamed='an unnamed victor'):
    """The victor of a row with the city: "Krokinas of Larissa" (city "Larisa") needs no second "of"."""
    who, city = r['victor'], r['city']
    if who == 'Oligaithidai (family)':
        return f'the family of the Oligaithidai of {city}'
    if not who:
        return f'the city of {city}'
    who = re.sub(r'^Unknown name$', unnamed, who)
    who = re.sub(r'\b1$', 'I', who)                                     # "Theochrestos 1"
    woman = who.endswith(' (Woman)')
    who = who.removesuffix(' (Woman)')
    if city and not re.search(r' of (Macedon|Larissa)$', who):
        who += f' of {city}'
    return who + (', a woman' if woman else '')


def source(t):
    """The name of a source without the table's remark on its wording, and with its last stop left to the sentence."""
    t = re.sub(r' has (?=["\[]).*$', '', t.strip())
    return re.sub(r' Disputed as fictional$', ' (disputed as fictional)', t).rstrip('. ')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    text = open(os.path.join(src, 'wp_ancient_olympic_victors.txt'), encoding='utf-8').read()
    # an Olympiad by its number; a row whose year is not its Olympiad's (the list has a "186th Olympiad" in 32 BC,
    # the year of the 187th) goes with the number it gives, in that Olympiad's year
    def canon(n):
        y = 4 * (n - 1) - 776
        return y if y < 0 else y + 1
    groups = {}
    for r in rows(text):
        groups.setdefault(r['n'], []).append(r)
    by = {}
    for n, rs in groups.items():
        ys = [r['y'] for r in rs]
        by[(n, canon(n) if canon(n) in ys else ys[0])] = rs
    recs = []
    for (n, y), rs in sorted(by.items(), key=lambda kv: kv[0][1]):
        stad = [r for r in rs if r['event'].lower() == 'stadion' and r['victor'] and r['victor'].lower() != 'unknown']
        when = f'{-y} BC' if y < 0 else f'AD {y}'
        if stad:
            label = f'Olympic Games: {person(stad[0], "an unnamed runner")} wins the stadion'
        else:
            label = f'Olympic Games: the {ordinal(n)} Olympiad'
        parts = []
        for r in rs:
            parts.append(f'{event_name(r["event"])}, {person(r)}')
        parts = [p + (' (named twice)' if parts.count(p) > 1 else '') for p in dict.fromkeys(parts)]
        srcs = []
        for r in rs:
            for s in re.split(r';\s*', r['src']):
                s = source(s)
                if s and s not in srcs:
                    srcs.append(s)
        d = (f'The {ordinal(n)} Olympiad at Olympia, {when}. Known victors, as Wikipedia\'s list of ancient Olympic '
             f'victors gives them: ' + '; '.join(parts) + '.')
        if srcs:
            d += ' Sources it names: ' + '; '.join(srcs) + '.'
        recs.append({'i': f'tp1o{n}', 'l': label, 'y': y, 't': 'other', 's': 2, 'src': SRC,
                     'srcn': 'List of ancient Olympic victors', 'uv': 1, 'wx': 1, 'd': d,
                     'lo': OLYMPIA[0], 'la': OLYMPIA[1], 'mc': 'GR', 'loc': 'Olympia', 'g': ['sport']})
    doc = {'source': "Wikipedia (CC BY-SA 4.0): the article \"List of ancient Olympic victors\", as "
                     "tools/ancient_olympics.py reads it", 'events': recs}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'Olympiads,', sum(len(v) for v in by.values()), 'victors')


if __name__ == '__main__':
    main()
