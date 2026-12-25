"""Shared helpers for the data build: polite cached HTTP, JSON writing, paths.

Every network request goes through fetch(): sequential, generic User-Agent, backs off on 429/5xx,
and caches the raw response under tools/cache/ so a rebuild does not hit the network again.
"""
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, 'tools')
CACHE = os.path.join(TOOLS, 'cache')
DATA = os.path.join(ROOT, 'data')
UA = 'historical-map-build/1.0 (non-commercial)'   # generic: no names or contact details in requests
SPARQL = 'https://query.wikidata.org/sparql'

_last = [0.0]


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def cache_path(key, ext=''):
    os.makedirs(CACHE, exist_ok=True)
    h = hashlib.sha1(key.encode()).hexdigest()[:16]
    return os.path.join(CACHE, h + ext)


def fetch(url, data=None, headers=None, cache_key=None, ext='', min_gap=1.0, timeout=120, tries=6, max_wait=None):
    """GET (or POST when data is given) with on-disk cache. Returns bytes."""
    key = cache_key or (url + ('|' + data if data else ''))
    path = cache_path(key, ext)
    if os.path.exists(path):
        with open(path, 'rb') as f:
            return f.read()
    hdrs = {'User-Agent': UA}
    hdrs.update(headers or {})
    delay = 5
    for attempt in range(tries):
        wait = _last[0] + min_gap - time.time()
        if wait > 0:
            time.sleep(wait)
        try:
            req = urllib.request.Request(url, data=data.encode() if data else None, headers=hdrs)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
            _last[0] = time.time()
            tmp = path + '.tmp'
            with open(tmp, 'wb') as f:
                f.write(body)
            os.replace(tmp, path)
            return body
        except urllib.error.HTTPError as e:
            _last[0] = time.time()
            if e.code in (429, 500, 502, 503, 504) and attempt < tries - 1:
                ra = e.headers.get('Retry-After')
                pause = int(ra) if ra and ra.isdigit() else delay
                if max_wait is not None and pause > max_wait:
                    raise
                log(f'  HTTP {e.code}, waiting {pause}s ({url[:60]})')
                time.sleep(pause)
                delay = min(delay * 2, 120)
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            _last[0] = time.time()
            if attempt < tries - 1:
                log(f'  network error {e}, waiting {delay}s')
                time.sleep(delay)
                delay = min(delay * 2, 120)
                continue
            raise
    raise RuntimeError('unreachable')


def sparql(query, cache_key=None):
    """Run a Wikidata SPARQL query (POST), cached. Returns the list of bindings as plain dicts."""
    body = fetch(SPARQL, data=urllib.parse.urlencode({'query': query}),
                 headers={'Accept': 'application/sparql-results+json',
                          'Content-Type': 'application/x-www-form-urlencoded'},
                 cache_key=cache_key or ('sparql|' + query), ext='.json', min_gap=1.0, timeout=90)
    try:
        res = json.loads(body)
    except json.JSONDecodeError:
        # the service sometimes times out mid-answer; never keep a truncated result in the cache
        os.remove(cache_path(cache_key or ('sparql|' + query), '.json'))
        raise RuntimeError('truncated SPARQL result (query timed out)')
    return [{k: v['value'] for k, v in b.items()} for b in res['results']['bindings']]


def qid(uri):
    return uri.rsplit('/', 1)[-1] if uri else None


def write_json(path, obj, pretty=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        if pretty:
            json.dump(obj, f, ensure_ascii=False, indent=1)
        else:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    return os.path.getsize(path)


def read_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


DESC_MAX = 160   # characters of a description kept in the event data (tools/build_events.py)


# wiki markup that a cut or a table left in a text (strip_markup)
MARKUP = re.compile(r"\[\[|\]\]|\{\{|\}\}|\||<|&(?:[a-z]+|#\d+);|''|[,;]\s*\.(?=\s|$)|,\s?,")
LISTS = r'\{\{\s*(?:hlist|flat ?list|plain ?list|ubl|unbulleted list|collapsible list|bulleted list)\s*\|?'
TAGS = r'</?(?:br|i|b|u|sup|sub|small|big|em|strong|nowiki|span|div|center|cite|abbr|q)\b'
NOTES = r'\{\{\s*(?:efn|refn|note ?tag|note|sfn|cite|better source needed)[^{}|]*\|'
AFTER = r'(?=, and released in \d|\.? The article |\. (?:Died|Born) in |, (?:born|died) in | \([^()]*\)$|\.?$)'


def cut_open(t, m):
    """A text without the link or note that a cut left open at the match m: up to the words added behind it. "The
    article gives it as recorded in DATE at PLACE" had its date and its place cut each by itself: a piece in the date
    ends where the place begins."""
    end = m.start() + re.search(AFTER, t[m.start():]).start()
    said = re.search(r'gives it as recorded in (.*)', t[:m.start()])
    if said and ' at ' not in f' {said.group(1)}':
        at = t.rfind(' at ', m.start(), end)
        end = at if at > 0 else end
    return t[:m.start()].rstrip(' (') + t[end:]


def strip_markup(t):
    """A text without the wiki markup that a cut or a table left in it: links, list and note templates, comments,
    references and tags, the bars of table cells, a comma before the last full stop. An inscription ("EDH HD…") keeps
    its brackets, which are signs of its edition."""
    if not MARKUP.search(t) or 'EDH HD' in t:
        return t
    s = re.sub(r'<!--.*?(?:-->|$)', '', html.unescape(t))
    s = re.sub(r'<ref[^<>]*/>|<ref[^<>]*>.*?</ref>', '', s)
    s = re.sub(r'\s*<r(?:ef?)?(?:\s+n(?:a(?:me?)?)?(?:\s*=\s*"?[^",\s<>]*"?)?)?(?=[\s,.]|$)', '', s)
    s = re.sub(r'(?<=\w)\s*<br\s*/?>\s*(?=\w)', ', ', s)
    s = re.sub(TAGS + r'(?:[^<>]*>|[^<>\s]*(?=\s))', '', s)
    s = re.sub(r'\s*\((?:\[\[|\{\{)(?:floruit|circa)(?=, (?:born|died) in)', '', s)
    # links: [[A|B]] is B, [[A]] is A
    s = re.sub(r'\s*\[\[#[^\[\]|]*\|?\[?[^\[\]]*\]*', '', s)
    s = re.sub(r'\[\[[^\[\]|]*\|\s*([^\[\]|]*\[[^\[\]]*\][^\[\]]*?)\s*\]\]', r'\1', s)   # [[A|B[C] D]]
    s = re.sub(r'\[\[(?:[^\[\]|]*\|)*([^\[\]|]*)\]\]', r'\1', s)
    s = re.sub(r'\[\[[^\[\]|]*\|([^\[\]|]*)\]([^\[\]]*)\]\]', r'\1\2', s)   # [[A|B] C]]
    s = re.sub(r'\[\[[^\[\]|]*\|([^\[\]|]*)\](?=[\s,.;:])', r'\1', s)
    if ']]' in s and '[[' not in s:   # the end of a caption, or of a link, whose beginning is gone
        s = re.sub(r'^[^\]]*\]\]\s+(?=[A-Z])', '', s).replace(']]', '')
    s = re.sub(r'^File:.*(?=The article )', '', s)
    s = re.sub(r'\[\[((?:(?!, and released in)[^\[\]|])*)\|?(?=\.?$)', r'\1', s)
    # templates
    s = re.sub(r'\{\{\s*(?:[ns]|en ?)dash\s*(?:\}\})?', '–', s, flags=re.I)
    s = re.sub(r'\{\{\s*(?:small|nowrap|nobr)\s*\|([^{}]*)(?:\}\})?', r'\1', s, flags=re.I)
    s = re.sub(r'^[\s>]*\}\}\s*', '', s)
    s = re.sub(r'^([^|{}]+)\|[^{}]*\}\}', r'\1', s)
    s = re.sub(r'^[^{}]*\}\}\s+(?=[A-Z])', '', s)
    s = re.sub(NOTES + r'[^{}]*\}\}', '', s, flags=re.I)
    while re.search(NOTES, s, re.I):
        s = cut_open(s, re.search(NOTES, s, re.I))
    m = re.search(LISTS, s, re.I)
    if m:
        rest = re.sub(LISTS, '', s[m.end():], flags=re.I)
        rest = re.sub(r'(?:(?<=^)|(?<=\|))\s*[a-z]+\s*=[^|{}]*\|', '', rest).lstrip(' |*')
        if '}}' not in rest:   # the cut fell into the list: its last entry is a piece of one
            rest = re.sub(r'\s*\|[^|]*?(?=, and released in|\.$)', '…', rest)
        rest = re.sub(r'\s*\|?\s*\}\}?', '', rest)
        s = s[:m.start()] + re.sub(r'\s*(?:\|[\s|]*| \* ?)', ', ', rest)
    s = re.sub(r'\{\{[^{}|]*\|[^{}]*\}\}', '', s)
    while True:
        m = re.search(r'\{\{[^{}|]*\||\{\{\s*[A-Za-z]{0,14}(?=, and released in| at )|\[\[(?=[^\[\]]*$)', s)
        if not m:
            break
        s = cut_open(s, m)
    if '{{' in t:
        s = s.replace('{{', '').replace('}}', '')
    # the bars of table cells
    s = re.sub(r'^\|+\s*(?:\d{3} – )?(?:[–-]\s+)?', '', s)
    s = re.sub(r'(?:\s*–\s*\|)+\s*(?=\.?$|\([^()]*\)$)', ' ', s)
    s = re.sub(r'–\s*\|\s*', '– ', s)
    s = s.replace('(pronounced|', '(pronounced ').replace('(| ', '(')
    s = re.sub(r'^([A-Z]\w+)[^|\[\](){}“"]{2,60}(?<!\s)\|(?=\1\b)', '', s)
    s = re.sub(r"''+([^']+)''+", r'\1', s)
    if s != t:   # what a piece cut away leaves behind: an open bracket, a loose "and"
        s = re.sub(r'\s*\([^()]*(?=, and released in)', '', s)
        s = s.replace(' as recorded in at ', ' as recorded at ')
        s = re.sub(r'(?:,|\s+(?:and|at|in|with|by|the|for|of))+(?=, and released in)', '', s)
        s = re.sub(r'\((\d{4}–(?:\d{4})?)(?=, (?:born|died) in)', r'(\1)', s)
    s = re.sub(r',(?:\s?,)+', ',', s)
    return re.sub(r'[,;]+\s*([.)])(?=[\s,.]|$)', r'\1', s)


def tidy_text(t):
    """A description's spacing and stops made regular: wiki markup left in it taken out (strip_markup); runs of spaces
    (and line breaks) made one; no space before a comma, semicolon, colon, full stop, question or exclamation mark, or
    inside brackets; no stray underscore at the start; a doubled full stop at the end (not an ellipsis) made one."""
    t = re.sub(r'\s+', ' ', strip_markup(t)).strip().lstrip('_').strip()
    t = re.sub(r' +([,;:!?])(?= |$)', r'\1', t)
    t = re.sub(r' +\.(?= |$)', '.', t)
    t = re.sub(r'\( +', '(', t)
    t = re.sub(r' +\)', ')', t)
    return re.sub(r'(?<!\.)\.\.$', '.', t)


def tidy_label(t):
    """An event's name with its spacing made regular as tidy_text does, and wiki italics or bold marks taken out
    ("the ferry ''Pearl''" is "the ferry Pearl")."""
    return tidy_text(re.sub(r"('{2,3})(.+?)\1", r'\2', t))


def cut_words(t, n=DESC_MAX):
    """A text of at most n characters: one that is longer is cut after its last whole word that fits, with "…"
    (not in the middle of a word, and without a comma or an opening bracket left hanging)."""
    if len(t) <= n:
        return t
    cut = t[:n - 1]
    if t[n - 1] != ' ':   # the last word does not end there: back to the space before it
        sp = cut.rfind(' ')
        if sp >= n * 0.6:
            cut = cut[:sp]
    return cut.rstrip(' ,;:–—-(') + '…'


def short_desc(t, n=DESC_MAX):
    """A description for the event data: tidied (tidy_text) and cut after a whole word (cut_words)."""
    return cut_words(tidy_text(t), n)
