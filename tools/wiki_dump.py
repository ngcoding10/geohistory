#!/usr/bin/env python3
"""Read chosen articles out of an English Wikipedia "pages-articles-multistream" dump (dumps.wikimedia.org), without
downloading the whole dump, and write them as pages tools/city_timelines.py and its kin read.

The multistream dump is a set of bz2 files, each a run of independent bz2 streams of 100 pages; its index files
list "offset:page id:title" for every page, the offset being where the page's stream starts in its file. So:

    python3 tools/wiki_dump.py find STATUS.json INDEX_DIR REGEX OUT.json
        STATUS.json is the dump's dumpstatus.json (as tools/context/fetch_pages.py saved it), INDEX_DIR the
        multistream index files it lists (NAME.raw, the address in NAME.meta.json), REGEX a Python regular
        expression a title must match in full. OUT.json lists each title found with its data file and the byte
        range of its stream.
    python3 tools/wiki_dump.py jobs FOUND.json OUT_JOBS.json [--only TITLES.json]
        the fetch_pages.py jobs that fetch those streams, one job a stream ("range": "bytes=A-B");
        --only keeps the titles of a JSON list.
    python3 tools/wiki_dump.py pages FOUND.json STREAMS_DIR OUT_DIR [--prefix tl_] [--table-rows]
        reads each fetched stream, takes the wanted pages out of it (not a redirect) and writes OUT_DIR/NAME.raw,
        the article's wikitext turned into plain HTML (headings, lists, paragraphs, links; templates, tables,
        references and files left out; with --table-rows each row of a table is a list line, its cells joined by
        " – ", as a timeline's "Year | Date | Event" table reads), and NAME.meta.json: status 200, the title, the revision, and as 'final'
        the address of that revision on Wikipedia (https://en.wikipedia.org/w/index.php?title=…&oldid=…), which
        is what a record cites; 'via' is the dump file read and 'cats' the article's categories.

The dump's text is Wikipedia's, under the Creative Commons Attribution-Share-Alike 4.0 License (the dumps' legal
page, https://dumps.wikimedia.org/legal.html). The files are untrusted input: run this with python3 -I, from a
directory that holds no Python files.
"""
import bz2
import html
import json
import os
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET

WIKI = 'https://en.wikipedia.org/w/index.php?title={}&oldid={}'


# ---------------------------------------------------------------- the index

def parts(status):
    """{part number: (index address, data address, data size)} of the multistream dump."""
    files = json.load(open(status, encoding='utf-8'))['jobs']['articlesmultistreamdump']['files']
    idx, dat = {}, {}
    for f, v in files.items():
        m = re.search(r'multistream-index(\d+)\.txt-(p\d+p\d+)\.bz2$', f)
        if m:
            idx[(int(m.group(1)), m.group(2))] = 'https://dumps.wikimedia.org' + v['url']
            continue
        m = re.search(r'multistream(\d+)\.xml-(p\d+p\d+)\.bz2$', f)
        if m:
            dat[(int(m.group(1)), m.group(2))] = ('https://dumps.wikimedia.org' + v['url'], v['size'])
    return {k: (idx[k], dat[k][0], dat[k][1]) for k in idx if k in dat}


def find(status, idx_dir, rx, out):
    rx = re.compile(rx)
    by_url = {}
    for f in os.listdir(idx_dir):
        if f.endswith('.meta.json'):
            meta = json.load(open(os.path.join(idx_dir, f), encoding='utf-8'))
            if meta.get('status') == 200:
                by_url[meta['url']] = os.path.join(idx_dir, f[:-len('.meta.json')] + '.raw')
    found, missing = [], []
    for key, (iurl, durl, size) in sorted(parts(status).items()):
        path = by_url.get(iurl)
        if not path:
            missing.append(iurl)
            continue
        offs, hits = [], []
        with bz2.open(path, 'rt', encoding='utf-8', errors='replace') as fh:
            for line in fh:
                off, pid, title = line.rstrip('\n').split(':', 2)
                off = int(off)
                if not offs or offs[-1] != off:
                    offs.append(off)
                if rx.fullmatch(title):
                    hits.append((title, int(pid), off))
        nxt = {a: b for a, b in zip(offs, offs[1:] + [size])}
        for title, pid, off in hits:
            found.append({'title': title, 'id': pid, 'part': key[0], 'url': durl, 'start': off, 'end': nxt[off] - 1})
    json.dump(found, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(len(found), 'titles;', len({(f['url'], f['start']) for f in found}), 'streams;',
          'index files not read:', len(missing))


def stream_name(f):
    return 's%02d_%d' % (f['part'], f['start'])


def jobs(found, out, only=None):
    found = json.load(open(found, encoding='utf-8'))
    if only is not None:
        found = [f for f in found if f['title'] in only]
    js, seen = [], set()
    for f in found:
        n = stream_name(f)
        if n in seen:
            continue
        seen.add(n)
        js.append({'name': n, 'url': f['url'], 'range': 'bytes=%d-%d' % (f['start'], f['end']), 'timeout': 300})
    json.dump(js, open(out, 'w', encoding='utf-8'), indent=0)
    print(len(js), 'streams to fetch for', len(found), 'titles')


# ---------------------------------------------------------------- wikitext to HTML

INLINE_TEXT = {'nowrap', 'nobr', 'small', 'smaller', 'big', 'em', 'strong', 'sic', 'not a typo', 'linktext',
               'smallcaps', 'sc', 'nobold', 'noitalic', 'lang', 'transl', 'transliteration', 'abbr', 'nihongo',
               'nihongo2', 'nihongo3', 'korean', 'zh', 'script', 'ruby', 'interlanguage link', 'ill', 'ill2',
               'interlanguage link multi', 'convert', 'cvt', 'as of', 'circa', 'c.', 'ca.', 'flag', 'flagcountry',
               'flagu', 'ship', 'hms', 'uss', 'sclass', 'ussr', 'w', 'okina', 'snd', 'spaced ndash', 'spnd', 'ndash',
               'mdash', 'nbsp', 'thinsp', 'shy', '\'', '\'\'', 'ldq', 'rdq', 'formatnum', 'nts', 'ntsh', 'val', 'us$',
               'usd', 'gbp', 'currency', 'inflation', 'frac', 'sfrac', 'fraction', '1/2', 'unbulleted list',
               'plainlist', 'flatlist', 'hlist', 'bulleted list', 'ubl', 'start date', 'birth date', 'death date',
               'dts', 'date', 'midsize', 'resize', 'lang-fr', 'blockquote', 'quote', 'cquote', 'hide', 'clarify'}
DROP_BLOCKS = re.compile(r'<(ref|gallery|timeline|math|syntaxhighlight|source|score|graph|imagemap|templatedata|'
                         r'mapframe|maplink|chem|ce|hiero|poem)\b[^>]*?(?:/>|>.*?</\1\s*>)', re.S | re.I)
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
          'November', 'December']


def _split_args(body):
    """The parts of a template's body at its top-level bars (links inside it keep theirs)."""
    out, cur, depth = [], [], 0
    i = 0
    while i < len(body):
        if body.startswith('[[', i):
            depth += 1
            cur.append('[[')
            i += 2
            continue
        if body.startswith(']]', i) and depth:
            depth -= 1
            cur.append(']]')
            i += 2
            continue
        c = body[i]
        if c == '|' and not depth:
            out.append(''.join(cur))
            cur = []
        else:
            cur.append(c)
        i += 1
    out.append(''.join(cur))
    return out


# {{USA}}, {{FRA}}: a flag and the country's name
COUNTRY_CODES = {'usa': 'United States', 'chn': 'China', 'rus': 'Russia', 'fra': 'France', 'ind': 'India',
                 'ger': 'Germany', 'gbr': 'Great Britain', 'eng': 'England', 'sco': 'Scotland', 'wal': 'Wales',
                 'ita': 'Italy', 'esp': 'Spain', 'jpn': 'Japan', 'aus': 'Australia', 'can': 'Canada',
                 'bra': 'Brazil', 'arg': 'Argentina', 'ned': 'Netherlands', 'swe': 'Sweden', 'nor': 'Norway',
                 'sui': 'Switzerland', 'aut': 'Austria', 'bel': 'Belgium', 'den': 'Denmark', 'fin': 'Finland',
                 'irl': 'Ireland', 'nzl': 'New Zealand', 'rsa': 'South Africa', 'mex': 'Mexico', 'kor': 'South Korea',
                 'pol': 'Poland', 'hun': 'Hungary', 'tch': 'Czechoslovakia', 'cze': 'Czech Republic',
                 'urs': 'Soviet Union', 'frg': 'West Germany', 'gdr': 'East Germany', 'yug': 'Yugoslavia',
                 'por': 'Portugal', 'gre': 'Greece', 'tur': 'Turkey', 'egy': 'Egypt', 'ken': 'Kenya',
                 'eth': 'Ethiopia', 'jam': 'Jamaica', 'cub': 'Cuba', 'chi': 'Chile', 'uru': 'Uruguay',
                 'col': 'Colombia', 'rom': 'Romania', 'rou': 'Romania', 'bul': 'Bulgaria', 'ukr': 'Ukraine'}


def _template(body, unknown):
    a = _split_args(body)
    name = a[0].strip().replace('_', ' ')
    low = name.lower()
    if low.startswith('template:'):
        low = low[9:]
    if ':' in low:                                  # a parser function: {{formatnum:1,234}}, {{#if:…}}
        fn, _, rest = name.partition(':')
        return rest if fn.strip().lower() in ('formatnum', 'lc', 'uc', 'lcfirst', 'ucfirst') else ''
    pos = [x.strip() for x in a[1:] if '=' not in x.split('[[')[0]]
    named = {x.split('=', 1)[0].strip(): x.split('=', 1)[1].strip() for x in a[1:] if '=' in x.split('[[')[0]}
    if low in ('snd', 'spaced ndash', 'spnd'):
        return ' – '
    if low == 'ndash':
        return '–'
    if low == 'mdash':
        return '—'
    if low in ('nbsp', 'thinsp'):
        return ' '
    if low in ('shy', 'zwsp', 'wbr'):
        return ''
    if low in ('*', '•', 'dot', 'middot'):
        return ' · '
    if low == 'okina':
        return 'ʻ'
    if low in ('ldq',):
        return '“'
    if low in ('rdq',):
        return '”'
    if low in ('circa', 'c.', 'ca.'):
        return 'c. ' + (pos[0] if pos else '')
    if low in ('convert', 'cvt'):
        if len(pos) >= 2:
            unit = pos[2] if len(pos) >= 3 and pos[1] in ('-', 'to', 'and', '–') else pos[1]
            if len(pos) >= 3 and pos[1] in ('-', 'to', 'and', '–'):
                dash = pos[1] if pos[1] != '-' else '–'
                return f'{pos[0]} {dash} {pos[2]} {pos[3] if len(pos) > 3 else ""}'.strip()
            return f'{pos[0]} {unit}'
        return ''
    if low in ('as of',):
        return 'As of ' + ' '.join(pos[:3])
    if low in ('flag', 'flagcountry', 'flagu'):
        return pos[0] if pos else ''
    if low in ('hms', 'uss', 'rms', 'sms', 'hmcs', 'hmas', 'hmnzs', 'hmt', 'ss', 'usns', 'usrc', 'usat', 'hnlms',
               'ins', 'jds', 'mv', 'rmmv'):    # {{USS|Dallas|SSN-700}}: USS Dallas (SSN-700)
        return (low.upper() + ' ' + (pos[0] if pos else '') + (f' ({pos[1]})' if len(pos) > 1 and pos[1] else ''))
    if low == 'ship':                               # {{ship|USS|Dallas|SSN-700}}
        return ' '.join(pos[:2]) + (f' ({pos[2]})' if len(pos) > 2 and pos[2] else '')
    if low == 'sclass':
        return (pos[0] + '-class') if pos else ''
    if low in ('lang', 'transl', 'transliteration'):
        return pos[-1] if pos else ''
    if low.startswith('lang-'):
        return pos[0] if pos else ''
    if low in ('ill', 'ill2', 'illm', 'interlanguage link', 'interlanguage link multi'):
        if pos:
            shown = named.get('lt') or pos[0]
            return f'[[{pos[0]}|{shown}]]'
        return ''
    if low in ('frac', 'sfrac', 'fraction'):
        return '/'.join(pos) if len(pos) <= 2 else f'{pos[0]} {pos[1]}/{pos[2]}'
    if low == '1/2':
        return '½'
    if low in ('us$', 'usd'):
        return 'US$' + (pos[0] if pos else '')
    if low in ('gbp',):
        return '£' + (pos[0] if pos else '')
    if low in ('inflation',):
        return ''
    if low == 'sortname':                           # {{sortname|Roger|Federer}}: Roger Federer, linked
        if len(pos) >= 2:
            shown = f'{pos[0]} {pos[1]}'
            if 'nolink' in named or (len(pos) > 2 and pos[2] == 'nolink'):
                return shown
            return f'[[{pos[2] if len(pos) > 2 and pos[2] else shown}|{shown}]]'
        return ''
    if low in ('sort', 'sortkey'):                  # {{sort|key|shown}}
        return pos[1] if len(pos) > 1 else (pos[0] if pos else '')
    if low in ('fb', 'fbu', 'fbw', 'fbwu', 'fb-rt', 'fbu-rt', 'fbw-rt'):   # a football team: {{fb|ENG}} England
        return COUNTRY_CODES.get(pos[0].lower(), pos[0]) if pos else ''
    if low == 'by':                                 # {{by|1990}}: the year
        return pos[0] if pos else ''
    if low in COUNTRY_CODES and name.isupper():     # {{USA}}: the flag and the name
        return COUNTRY_CODES[low]
    if low in ('start date', 'birth date', 'death date', 'dts', 'date', 'date table sorting', 'dtsort'):
        pos = [str(MONTHS.index(p.capitalize()) + 1) if p.capitalize() in MONTHS else p for p in pos]
        nums = [p for p in pos if re.fullmatch(r'\d{1,4}', p)]
        if len(nums) >= 3 and 1 <= int(nums[1]) <= 12:
            return f'{MONTHS[int(nums[1]) - 1]} {int(nums[2])}, {nums[0]}'
        if len(nums) == 2 and 1 <= int(nums[1]) <= 12:
            return f'{MONTHS[int(nums[1]) - 1]} {nums[0]}'
        return ' '.join(pos[:1])
    if low in ('unbulleted list', 'plainlist', 'flatlist', 'hlist', 'bulleted list', 'ubl'):
        return ', '.join(p for p in pos if p)
    if low in ('blockquote', 'quote', 'cquote'):
        return (named.get('text') or (pos[0] if pos else '')).replace('\n', ' ')
    if low in ('nihongo', 'nihongo2', 'nihongo3', 'korean', 'zh'):
        return pos[0] if pos else ''
    if low in INLINE_TEXT:
        return pos[0] if pos else ''
    unknown[low] = unknown.get(low, 0) + 1
    return ''


def _templates(t, unknown):
    rx = re.compile(r'\{\{([^{}]*)\}\}')
    for _ in range(40):
        n = rx.subn(lambda m: _template(m.group(1), unknown), t)
        t = n[0]
        if not n[1]:
            break
    return t


def _split_top(s, sep):
    """s split at sep where it is outside {{ }} and [[ ]]."""
    out, cur, depth, i = [], [], 0, 0
    while i < len(s):
        two = s[i:i + 2]
        if two in ('{{', '[['):
            depth += 1
            cur.append(two)
            i += 2
            continue
        if two in ('}}', ']]') and depth:
            depth -= 1
            cur.append(two)
            i += 2
            continue
        if not depth and s.startswith(sep, i):
            out.append(''.join(cur))
            cur = []
            i += len(sep)
            continue
        cur.append(s[i])
        i += 1
    out.append(''.join(cur))
    return out


def _cell(c):
    """(content, rowspan) of a table cell: 'style="…" rowspan=2 | 1957' gives ('1957', 2)."""
    parts = _split_top(c, '|')
    attrs, body = (parts[0], '|'.join(parts[1:])) if len(parts) > 1 and '=' in parts[0] else ('', c)
    m = re.search(r'rowspan\s*=\s*"?(\d+)', attrs)
    return body.strip(), int(m.group(1)) if m else 1


def _tables(t, rows=False):
    """Leave out tables; with rows, write each row of a table as a list line, its cells joined by " – " (a
    cell that spans rows ("1957" over three rows) is repeated on each), rows of header cells alone left out."""
    out, depth = [], 0
    row, carry, header = None, {}, False

    def end_row():
        nonlocal row
        if row is not None and rows and not header:
            cells, col, k = [], 0, 0
            while k < len(row) or col in carry:
                if col in carry:
                    txt, left = carry[col]
                    cells.append(txt)
                    if left <= 1:
                        del carry[col]
                    else:
                        carry[col] = (txt, left - 1)
                else:
                    txt, span = row[k]
                    k += 1
                    cells.append(txt)
                    if span > 1:
                        carry[col] = (txt, span - 1)
                col += 1
            cells = [' '.join(x.split()) for x in cells]
            cells = [x for x in cells if x and x not in ('-', '–', '—')]
            if cells:
                out.append('* ' + ' – '.join(cells))
        row = None

    for line in t.split('\n'):
        s = line.lstrip()
        if s.startswith('{|'):
            depth += 1
            if depth == 1:
                row, carry, header = None, {}, False
            continue
        if not depth:
            out.append(line)
            continue
        if s.startswith('|}'):
            if depth == 1:
                end_row()
            depth -= 1
            continue
        if depth > 1:
            continue
        if s.startswith('|-'):
            end_row()
            row, header = [], True                  # a header row until a data cell comes
            continue
        if s.startswith('|+'):
            continue
        if s.startswith('!'):                       # header cells: a header row, or a row's own heading cell
            if row is None:
                row, header = [], True
            for c in _split_top(s[1:].replace('!!', '||'), '||'):
                row.append(_cell(c))
            continue
        if s.startswith('|'):
            if row is None:
                row = []
            header = False
            for c in _split_top(s[1:], '||'):
                row.append(_cell(c))
            continue
        if row:                                     # a cell's text goes on over more lines
            txt, span = row[-1]
            row[-1] = (txt + ' ' + s, span)
    return '\n'.join(out)


def _drop_bracketed(t, opener):
    """Leave out [[File:…]] and the like, links in their captions with them."""
    # searched in t itself: t.lower() is not always as long as t ("İ" lowers to two characters)
    rx = re.compile(r'\[\[\s*(?:' + '|'.join(re.escape(o) for o in opener) + ')', re.I)
    out, i = [], 0
    while True:
        m = rx.search(t, i)
        j = m.start() if m else -1
        if j < 0:
            out.append(t[i:])
            break
        out.append(t[i:j])
        depth, k = 0, j
        while k < len(t):
            if t.startswith('[[', k):
                depth += 1
                k += 2
            elif t.startswith(']]', k):
                depth -= 1
                k += 2
                if not depth:
                    break
            else:
                k += 1
        i = k
    return ''.join(out)


LINK = re.compile(r'\[\[([^\[\]|]+)(?:\|([^\[\]]*))?\]\]([a-z]*)')


def _inline(t, links):
    """A line's text with its links as markers \x01N\x02 (the shown text) and markup left out."""
    t = re.sub(r'<br\s*/?>', ' ', t, flags=re.I)
    t = re.sub(r'</?[a-zA-Z][^<>]*>', '', t)
    t = html.unescape(t)

    def lk(m):
        target, shown, trail = m.group(1).strip(), m.group(2), m.group(3)
        if target.startswith(':'):
            target = target[1:]
            if re.match(r'[a-z\-]{2,12}:', target):
                return (shown if shown is not None else target.split(':', 1)[1]) + trail
        shown = (shown if shown not in (None, '') else target.split('#')[0]) + trail
        if ':' in target.split('#')[0] and re.match(r'[A-Za-z ]+:', target):
            return shown
        target = target.split('#')[0].strip()
        if not target:
            return shown
        links.append((target[0].upper() + target[1:], shown))
        return f'\x01{len(links) - 1}\x02{shown}\x03'
    t = LINK.sub(lk, t)
    t = re.sub(r'\[(?:https?:)?//[^\s\]]+\s+([^\]]*)\]', r'\1', t)
    t = re.sub(r'\[(?:https?:)?//[^\s\]]+\]', '', t)
    t = re.sub(r"'{2,}", '', t)
    return t


def _html_line(t, links):
    out = html.escape(t, quote=False)

    def a(m):
        target = links[int(m.group(1))][0]
        return '<a href="./' + html.escape(target.replace(' ', '_'), quote=True) + '">' + m.group(2) + '</a>'
    out = re.sub(r'\x01(\d+)\x02(.*?)\x03', a, out)
    return out.replace('\x01', '').replace('\x02', '').replace('\x03', '')


def to_html(text, unknown, rows=False):
    t = re.sub(r'<!--.*?(?:-->|$)', '', text, flags=re.S)
    t = DROP_BLOCKS.sub('', t)
    t = re.sub(r'<ref\b[^>]*/>', '', t, flags=re.I)
    t = re.sub(r'</?nowiki\s*/?>', '', t, flags=re.I)
    t = re.sub(r'__[A-Z]+__', '', t)
    t = _tables(t, rows)
    t = _templates(t, unknown)
    t = _tables(t)                                  # a table a template held
    t = _drop_bracketed(t, ('file:', 'image:', 'category:', 'media:'))
    out, open_lists = ['<html><body>'], 0
    para = []

    def flush_para():
        if para:
            links = []
            s = ' '.join(_inline(p, links) for p in para)
            if s.strip():
                out.append('<p>' + _html_line(s.strip(), links) + '</p>')
            para.clear()

    def close_lists(to):
        nonlocal open_lists
        while open_lists > to:
            out.append('</li></ul>')
            open_lists -= 1

    for line in t.split('\n'):
        s = line.rstrip()
        m = re.match(r'^(={2,6})\s*(.+?)\s*\1\s*$', s)
        if m:
            flush_para()
            close_lists(0)
            lvl = min(len(m.group(1)), 4)
            links = []
            out.append(f'<h{lvl}>' + html.escape(re.sub(r'\x01\d+\x02|\x03', '', _inline(m.group(2), links)))
                       + f'</h{lvl}>')
            continue
        m = re.match(r'^([*#:;]+)\s*(.*)$', s)
        if m and not s.startswith(';') or (m and len(m.group(1)) > 1):
            flush_para()
            depth = len(m.group(1))
            body = m.group(2)
            if m.group(1)[-1] == ';' and ':' in body:
                body = body.replace(':', ' –', 1)
            if depth > open_lists:
                while open_lists < depth:
                    out.append('<ul><li>')
                    open_lists += 1
            else:
                close_lists(depth)
                out.append('</li><li>')
            links = []
            out.append(_html_line(_inline(body, links).strip(), links))
            continue
        if m:                                       # ";1950": a term line, read as a bold label
            flush_para()
            close_lists(0)
            links = []
            out.append('<p><b>' + _html_line(_inline(m.group(2), links).strip(), links) + '</b></p>')
            continue
        if not s.strip():
            flush_para()
            close_lists(0)
            continue
        close_lists(0)
        para.append(s)
    flush_para()
    close_lists(0)
    out.append('</body></html>')
    return '\n'.join(out)


# ---------------------------------------------------------------- the streams

def pages(found, streams, out_dir, prefix, rows=False):
    found = json.load(open(found, encoding='utf-8'))
    want = {}
    for f in found:
        want.setdefault(stream_name(f), {})[f['title']] = f
    os.makedirs(out_dir, exist_ok=True)
    unknown, n, red, miss = {}, 0, 0, 0
    for sname, titles in sorted(want.items()):
        meta_p = os.path.join(streams, sname + '.meta.json')
        if not os.path.exists(meta_p):
            miss += len(titles)
            continue
        meta = json.load(open(meta_p, encoding='utf-8'))
        if meta.get('status') not in (200, 206):
            miss += len(titles)
            continue
        raw = open(os.path.join(streams, sname + '.raw'), 'rb').read()
        try:
            xml = bz2.decompress(raw).decode('utf-8', errors='replace')
        except (OSError, ValueError, EOFError):
            print('bad stream', sname)
            miss += len(titles)
            continue
        if '<!DOCTYPE' in xml or '<!ENTITY' in xml:
            print('stream with a DTD left out', sname)
            continue
        # each <page> on its own: a file's first stream starts with the dump's header, its last ends the document
        for chunk in re.findall(r'<page>.*?</page>', xml, re.S):
            m = re.search(r'<title>(.*?)</title>', chunk)
            if not m or html.unescape(m.group(1)) not in titles:
                continue
            try:
                pg = ET.fromstring(chunk)
            except ET.ParseError:
                print('bad page in', sname)
                continue
            title = pg.findtext('title') or ''
            if title not in titles or pg.findtext('ns') != '0':
                continue
            if pg.find('redirect') is not None:
                red += 1
                continue
            rev = pg.find('revision')
            rid = rev.findtext('id')
            text = rev.findtext('text') or ''
            name = prefix + re.sub(r'[^a-z0-9]+', '_', title.lower()).strip('_')[:120]
            q = urllib.parse.quote(title.replace(' ', '_'), safe='')
            meta = {'name': name, 'url': meta['url'], 'via': meta['url'], 'range': meta.get('range'),
                    'final': WIKI.format(q, rid), 'title': title, 'rev': int(rid), 'status': 200,
                    'cats': [c.strip() for c in re.findall(r'\[\[\s*Category\s*:\s*([^\]|]+)', text, re.I)],
                    'time': meta.get('time'), 'note': 'read from the Wikipedia dump (CC BY-SA 4.0)'}
            with open(os.path.join(out_dir, name + '.raw'), 'w', encoding='utf-8') as fh:
                fh.write(to_html(text, unknown, rows))
            with open(os.path.join(out_dir, name + '.meta.json'), 'w', encoding='utf-8') as fh:
                json.dump(meta, fh, ensure_ascii=False, indent=1)
            n += 1
    print(n, 'pages written;', red, 'redirects;', miss, 'not fetched')
    top = sorted(unknown.items(), key=lambda kv: -kv[1])[:40]
    print('templates left out:', ', '.join(f'{k} {v}' for k, v in top))


def main():
    a = sys.argv[1:]
    if a and a[0] == 'find':
        find(a[1], a[2], a[3], a[4])
    elif a and a[0] == 'jobs':
        only = None
        if '--only' in a:
            only = set(json.load(open(a[a.index('--only') + 1], encoding='utf-8')))
        jobs(a[1], a[2], only)
    elif a and a[0] == 'pages':
        prefix = a[a.index('--prefix') + 1] if '--prefix' in a else ''
        pages(a[1], a[2], a[3], prefix, '--table-rows' in a)
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == '__main__':
    main()
