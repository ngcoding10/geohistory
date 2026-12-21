#!/usr/bin/env python3
"""The consuls of Rome, one record a year (509 BC to AD 541), from Wikipedia's "List of Roman consuls" (text
CC BY-SA 4.0), fetched with tools/context/fetch_pages.py as REST HTML into DIR (wp_roman_consuls.raw):

    python3 -I tools/roman_consuls.py DIR tools/curated/added/roman_consuls.json --data data

The Romans named each year after its two consuls, so the list is the year-by-year frame of the Republic and the
Empire. Each year of the list's tables becomes a record ('tp1c…') at Rome under politics: the ordinary consuls in its
label, and in its text the suffect consuls, or the consular tribunes, decemvirs or dictator that the table's row
colours mark (its own key: consular tribunes, decemviri, dictators, emperors and heirs serving as consul). Names are
given as the list writes them, with its abbreviations of first names (L. for Lucius, Cn. for Gnaeus). The years are
the list's: Varronian for the early Republic, as it explains, and marked unverified like the other lines taken from
Wikipedia's lists. The section of eastern consuls after 541 (emperors taking the office) is not read.

Years in which our events already have a consul taking office (the rulers pass takes many from Wikidata's "position
held") are left out, so this fills the other years (about half of the list's 1,045) and no consul is named twice.
Annulled elections stay in the text, and the label then names the consuls who replaced them.
"""
import html
import json
import re
import sys
import os

SRC = 'https://en.wikipedia.org/api/rest_v1/page/html/List_of_Roman_consuls'
ROME = (12.483, 41.893)
KIND = {'#FFFFE0': 'tribunes', '#E0FFFF': 'decemvirs', '#C1FFC1': 'dictator'}


def text(cell):
    cell = re.sub(r'<sup[^>]*>.*?</sup>', '', cell, flags=re.S)
    cell = re.sub(r'<[^>]+>', '', cell)
    return ' '.join(html.unescape(cell).split()).strip()


def sections(doc):
    """(heading, html) of each h2 section."""
    parts = re.split(r'<h2[^>]*>(.*?)</h2>', doc, flags=re.S)
    return [(text(parts[i]), parts[i + 1]) for i in range(1, len(parts) - 1, 2)]


def years(doc):
    out = {}
    for head, body in sections(doc):
        if not re.search(r'century|fall of the Western', head) or 'East alone' in head:
            continue
        bc = 'BC' in head
        year = None
        for tr in re.findall(r'<tr([^>]*)>(.*?)</tr>', body, flags=re.S):
            attrs, row = tr
            color = (re.search(r'bgcolor="([^"]+)"', attrs) or [None, None])[1]
            cells = [text(c) for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row, flags=re.S)]
            if not cells:
                continue
            first = cells[0]
            if re.fullmatch(r'\d+', first):
                year = -int(first) if bc else int(first)
                y = out.setdefault(year, {'ord': [], 'suff': [], 'tribunes': [], 'decemvirs': [], 'dictator': [],
                                          'note': []})
                names = [c for c in cells[1:] if c]
                if KIND.get((color or '').upper()) == 'tribunes' or any(re.match(r'Consular tribunes', c) for c in names):
                    continue                    # the tribunes follow in the next rows
                if any(re.search(r'Decemvirate', c) for c in names):
                    continue
                if any(c.lower().startswith('solitudo') for c in names):
                    y['note'].append('no curule magistrates were elected (solitudo magistratuum)')
                    continue
                if any(c.lower() == 'sine collega' for c in names):
                    y['note'].append('a consul without a colleague (sine collega)')
                y['ord'] = [c for c in names if c.lower() != 'sine collega']
                continue
            if year is None:
                continue
            y = out[year]
            names = [c for c in cells[1:] if c and not re.fullmatch(r'(Consular tribunes.*|.*Decemvirate)', c)]
            if not names:
                if any(re.search(r'Decemvirate', c) for c in cells):
                    y['note'].append('decemvirs ruled in place of consuls')
                continue
            kind = KIND.get((color or '').upper())
            if kind in ('tribunes', 'decemvirs', 'dictator'):
                y[kind] += names
            elif first.startswith('suff') or re.match(r'(\d+\s*)?(id\.\s*)?[A-Z][a-z]{2}\.?\??$', first) or first == '':
                y['suff'] += names
    return out


DATED = re.compile(r'\b(January|February|March|April|May|June|July|August|September|October|November|December|'
                   r'(Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\.|until|after|from|before|East only|West only)')


def short(name):
    """A consul's name for the label: without 'East:' or 'West:' before it and without the dates in brackets after
    it (the text keeps both)."""
    name = re.sub(r'^(East|West)\s*:\s*|^\(a\)\s*', '', name)
    name = re.sub(r'\s*\(([^()]*)\)', lambda m: '' if DATED.search(m.group(1)) else m.group(0), name)
    return name.strip()


def join(names):
    return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]


def have(data):
    """Years in which our events already name a consul taking office (the rulers pass takes consuls from Wikidata's
    'position held'): those years are left out here, so that no consul appears twice."""
    out = set()
    d = os.path.join(data, 'events')
    for f in os.listdir(d):
        if not re.match(r'-?\d+_-?\d+\.json$', f):
            continue
        for e in json.load(open(os.path.join(d, f), encoding='utf-8'))['events']:
            if not e['i'].startswith('tp1c') and re.search(r'\bRoman consul\b', e['l']):
                out.add(e['y'])
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    src, out = args[0], args[1]
    data = sys.argv[sys.argv.index('--data') + 1] if '--data' in sys.argv else 'data'
    doc = open(os.path.join(src, 'wp_roman_consuls.raw'), encoding='utf-8').read()
    skip = have(data)
    recs = []
    for y, v in sorted(years(doc).items()):
        if y in skip:
            continue
        when = f'{-y} BC' if y < 0 else f'AD {y}'
        bits = []
        if v['ord']:
            # Consuls whose election was annulled stay in the text; the label names those who held the office.
            names = [short(n) for n in v['ord'] if 'invalidated' not in n] or [short(n) for n in v['suff'][:2]]
            if len(names) == 1 and names[0].startswith('Dictator:'):
                name = names[0].replace('Dictator:', '').replace('(fictitious year)', '').strip()
                label = f'Dictator year at Rome: {name}'
                bits.append(f'Wikipedia\'s list of Roman consuls gives no consuls for {when}, only the dictator '
                            f'{name}, and marks it as a fictitious year: one of the four "dictator years" that only '
                            f'the Varronian chronology has.')
            else:
                label = f'Roman consuls: {join(names)}' if len(names) > 1 else f'Roman consul: {names[0]}'
                bits.append(f'The consuls of {when}, as Wikipedia\'s list of Roman consuls gives them: '
                            f'{join(v["ord"])}.')
        elif v['tribunes']:
            names = [short(n) for n in v['tribunes']]
            label = f'Consular tribunes at Rome: {join(names) if len(names) <= 2 else ", ".join(names[:2]) + " and others"}'
        elif v['decemvirs']:
            label = 'Decemvirs govern Rome'
        else:
            continue
        if v['tribunes']:
            bits.append(f'Consular tribunes in place of consuls, as the list gives them: {join(v["tribunes"])}.')
        if v['decemvirs']:
            bits.append(f'Decemvirs: {join(v["decemvirs"])}.')
        if v['suff']:
            bits.append(f'Later in the year (suffect consuls and others the list gives): {join(v["suff"])}.')
        if v['dictator']:
            bits.append(f'Dictator: {join(v["dictator"])}.')
        for n in v['note']:
            bits.append(n[0].upper() + n[1:] + '.')
        recs.append({'i': f'tp1c{"m" if y < 0 else ""}{abs(y)}', 'l': label, 'y': y, 't': 'politics', 's': 2,
                     'src': SRC, 'srcn': 'List of Roman consuls', 'uv': 1, 'wx': 1, 'd': ' '.join(bits),
                     'lo': ROME[0], 'la': ROME[1], 'mc': 'IT', 'loc': 'Rome'})
    doc = {'source': 'Wikipedia (CC BY-SA 4.0): the article "List of Roman consuls", as tools/roman_consuls.py reads it',
           'events': recs}
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print(len(recs), 'years')


if __name__ == '__main__':
    main()
