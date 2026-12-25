"""Write the Spanish site (its own repository, ngcoding10/geohistory-es) from this one.

    python3 -s tools/build_es_repo.py OUT CACHE.db          (Spanish events)
    python3 -s tools/build_es_repo.py OUT --english-events  (no data/ at all: every file from the English site)

OUT is a clone of the Spanish repository; everything in it but .git is replaced. CACHE.db is the sqlite table
t(en, es) of machine translations (English sentence -> Spanish) made with the OPUS-MT English-Spanish model.

What goes there:
- the map's code and look (js/, css/, vendor/, fonts/, assets/), copied as they are;
- the Spanish pages of this site's es/ folder at the root (es/index.html -> index.html, es/pages -> pages);
  links to the code point at the copy, links to English pages at the English site;
- data/events/: the event files with their name (l), description (d) and short description (ds) in Spanish,
  sentence by sentence from CACHE.db; a sentence not translated stays English;
- data/writeups/ (paragraphs p and dis), centuries.json, decades.json and changes.json (text), mapnotes.json and
  occupations.json (note, ds), translated the same way;
- nothing else of data/: the page reads the rest (borders, flags, rulers, ...) from the English site, named in
  <meta name="gh-shared-data"> (js/data.js), so the two sites together stay under GitHub Pages' 1 GB limit.
"""
import gzip, json, os, posixpath, re, shutil, sqlite3, sys
from urllib.parse import urljoin, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = 'https://ngcoding10.github.io'
EN, ES = '/geohistory/', '/geohistory-es/'  # Pages paths are case-sensitive: the repository's name exactly
CODE = ('js', 'css', 'vendor', 'fonts', 'assets')
CODE_FILES = ('manifest.webmanifest', 'analytics.js')
TPL = [(re.compile(r'^Birth of (.+)$'), 'Nacimiento de {}'), (re.compile(r'^Death of (.+)$'), 'Muerte de {}')]
OWN = ('events', 'writeups', 'centuries.json', 'decades.json', 'mapnotes.json', 'occupations.json', 'changes.json')
SPLIT = re.compile(r'(?<=[.!?])\s+(?=[A-Z"“(])')


def where(url, src):
    """The new address of a link found in es/<src>: relative inside the Spanish site, absolute to the English."""
    if url.startswith(HOST + EN + 'es/'):
        return HOST + ES + url[len(HOST + EN + 'es/'):]
    if re.match(r'^(#|[a-z]+:|//|\?)', url) or not url:
        return url
    full = urlsplit(urljoin(HOST + EN + 'es/' + src, url))
    path = full.path
    tail = ('?' + full.query if full.query else '') + ('#' + full.fragment if full.fragment else '')
    if path.startswith(EN + 'es/'):
        rest = path[len(EN + 'es/'):]
    elif path.startswith(EN) and (path[len(EN):].split('/')[0] in CODE or path[len(EN):] in CODE_FILES):
        rest = path[len(EN):]
    else:
        return HOST + path + tail
    if url.startswith('/'):
        return ES + rest + tail
    rel = posixpath.relpath(ES + rest, posixpath.dirname(ES + src))
    if rest == '' or rest.endswith('/'):
        rel = './' if rel == '.' else rel + '/'
    return rel + tail


def page(src, text):
    text = text.replace(HOST + EN + 'es/', HOST + ES)
    text = re.sub(r'\b(href|src|action)="([^"]*)"', lambda m: f'{m[1]}="{where(m[2], src)}"', text)
    text = re.sub(r"url\('([^']*)'\)", lambda m: f"url('{where(m[1], src)}')", text)   # inline styles (today's flags)
    text = re.sub(r'<script type="importmap">.*?</script>', lambda m: re.sub(
        r'"(\.{1,2}/[^"]*)"', lambda n: '"' + where(n[1], src) + '"', m[0]), text, flags=re.S)
    return text


# A machine translation is used only if it passes these checks; otherwise the sentence stays English. They catch the
# model's known faults: empty output or ⁇ (characters it cannot read, such as Chinese or Japanese names), a phrase
# repeated over and over, output far longer than the sentence, numbers added, dropped or changed (years, scores),
# and a name in letters outside Latin dropped or garbled (Đồng Hới, Quảng Bình).
REP = re.compile(r'(\b\w+(?:\s+\w+){0,3}|[^\w\s])(?:[\s,;.-]*\1){3,}', re.I)
NUM = re.compile(r'\d+(?:[.,]\d{3})*(?:[.,]\d+)?')


def nums(s):
    return sorted(re.sub(r'[.,]', '', n) for n in NUM.findall(s))


def good(en, es):
    if not es or not es.strip() or '⁇' in es or len(es) > 2 * len(en) + 20:
        return False
    if REP.search(es) and not REP.search(en):
        return False
    if nums(en) != nums(es):
        return False
    return all(w in es for w in re.findall(r'\w+', en) if any(c.isalpha() and ord(c) > 0x17F for c in w))


def translator(db):
    con = sqlite3.connect(db)
    tr = dict(con.execute('select en, es from t'))
    stats = {'done': 0, 'left': 0, 'refused': 0}

    def es(text, label=False):
        if not isinstance(text, str) or not re.search('[A-Za-z]{2}', text):
            return text
        if label:
            for r, f in TPL:
                m = r.match(text)
                if m:
                    stats['done'] += 1
                    return f.format(m[1])
        out = []
        for s in SPLIT.split(text):
            t = tr.get(s)
            if t and '–' in s:
                t = re.sub(r'(?<=\d)-(?=\d)', '–', t)   # the model writes ranges 1857-1858; keep the dash of the original
            if t and not good(s, t):
                t = None
                stats['refused'] += 1
            stats['done' if t else 'left'] += 1
            out.append(t or s)
        return ' '.join(out)
    return es, stats


def main(out, db):
    if not os.path.isdir(os.path.join(out, '.git')):
        sys.exit(f'{out} is not a clone')
    for name in os.listdir(out):
        if name != '.git':
            p = os.path.join(out, name)
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    for d in CODE:
        shutil.copytree(os.path.join(ROOT, d), os.path.join(out, d))
    for f in CODE_FILES:
        shutil.copy(os.path.join(ROOT, f), out)
    open(os.path.join(out, '.nojekyll'), 'w').close()
    open(os.path.join(out, 'README.md'), 'w', encoding='utf-8').write(
        '# GeoHistory en español\n\nLa versión en español de [GeoHistory](https://ngcoding10.github.io/geohistory/): '
        'https://ngcoding10.github.io/geohistory-es/\n\nThis repository is generated: do not edit it by hand. It is '
        'written by `tools/build_es_repo.py` in [ngcoding10/geohistory](https://github.com/ngcoding10/geohistory), '
        'which explains what is here. The event texts in `data/events/` are machine-translated from English with the '
        'OPUS-MT English-Spanish model (Helsinki-NLP, Apache-2.0); the rest of the data is read from the English site.\n')

    es_dir = os.path.join(ROOT, 'es')
    for dirpath, _, files in os.walk(es_dir):
        for f in files:
            src = os.path.relpath(os.path.join(dirpath, f), es_dir).replace(os.sep, '/')
            dst = os.path.join(out, src)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if not f.endswith('.html'):
                shutil.copy(os.path.join(dirpath, f), dst)
                continue
            text = open(os.path.join(dirpath, f), encoding='utf-8').read()
            if src == '404.html':
                text = text.replace(EN + 'es/', ES)
                text = text.replace("location.pathname.indexOf('/geohistory/') === 0 ? '/geohistory/' : '/'",
                                    f"location.pathname.indexOf('{ES}') === 0 ? '{ES}' : '/'")
                text = text.replace("var es = base + 'es/';", "var es = base;")
                text = text.replace("a.href = base + a.getAttribute('data-root');",
                                    f"a.href = '{HOST}{EN}' + a.getAttribute('data-root');")
                text = text.replace('href="/geohistory/"', f'href="{HOST}{EN}"')
            else:
                text = page(src, text)
            if src == 'index.html':
                text = text.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n  <meta name="gh-shared-data" content="{EN}data/" data-own="{"" if db is None else " ".join(OWN)}">', 1)
                assert 'gh-shared-data' in text
            open(dst, 'w', encoding='utf-8').write(text)

    pages = json.load(open(os.path.join(es_dir, 'pages', 'pages.json'), encoding='utf-8'))
    urls = [f'  <url><loc>{HOST}{ES}{f}</loc></url>' for f in ('', 'about.html', 'contact.html', 'privacy.html', 'terms.html')]
    urls += [f'  <url><loc>{HOST}{ES}pages/index.html</loc></url>']
    urls += [f'  <url><loc>{HOST}{ES}pages/{k}.html</loc><lastmod>{m["built"]}</lastmod></url>' for k, m in sorted(pages.items())]
    open(os.path.join(out, 'sitemap.xml'), 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + '\n'.join(urls) + '\n</urlset>\n')
    open(os.path.join(out, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\nSitemap: {HOST}{ES}sitemap.xml\n')

    if db is None:
        print('no data/: events in English from the English site')
        return
    es, stats = translator(db)
    ev_in, ev_out = os.path.join(ROOT, 'data', 'events'), os.path.join(out, 'data', 'events')
    os.makedirs(ev_out)
    for f in sorted(os.listdir(ev_in)):
        doc = json.load(open(os.path.join(ev_in, f), encoding='utf-8'))
        if f != 'index.json':
            for e in doc['events'] + doc.get('ongoing', []):
                for k in ('l', 'd', 'ds'):
                    if k in e:
                        e[k] = es(e[k], label=(k == 'l'))
        with open(os.path.join(ev_out, f), 'w', encoding='utf-8') as fh:
            json.dump(doc, fh, ensure_ascii=False, separators=(',', ':'))
    wu_in, wu_out = os.path.join(ROOT, 'data', 'writeups'), os.path.join(out, 'data', 'writeups')
    os.makedirs(wu_out)
    for f in sorted(os.listdir(wu_in)):
        if not f.endswith('.json.gz'):
            shutil.copy(os.path.join(wu_in, f), wu_out)
            continue
        doc = json.loads(gzip.decompress(open(os.path.join(wu_in, f), 'rb').read()))
        for w in doc.values():
            if w.get('p'):
                w['p'] = [es(t) for t in w['p']]
            if w.get('dis'):
                w['dis'] = es(w['dis'])
        with open(os.path.join(wu_out, f), 'wb') as fh:
            fh.write(gzip.compress(json.dumps(doc, ensure_ascii=False, separators=(',', ':')).encode(), mtime=0))
    for f, k, fields in (('centuries.json', 'centuries', ('text',)), ('decades.json', 'decades', ('text',)),
                         ('mapnotes.json', 'notes', ('note',)), ('occupations.json', 'rows', ('note', 'ds')),
                         ('changes.json', 'changes', ('text',))):
        doc = json.load(open(os.path.join(ROOT, 'data', f), encoding='utf-8'))
        for r in doc[k]:
            for fld in fields:
                if isinstance(r.get(fld), str):
                    r[fld] = es(r[fld])
        with open(os.path.join(out, 'data', f), 'w', encoding='utf-8') as fh:
            json.dump(doc, fh, ensure_ascii=False, separators=(',', ':'))
    print('sentences in Spanish', stats['done'], 'still English', stats['left'], 'of them refused by the checks', stats['refused'])


if __name__ == '__main__':
    main(sys.argv[1], None if sys.argv[2] == '--english-events' else sys.argv[2])
