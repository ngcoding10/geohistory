"""Write the Spanish site (its own repository, ngcoding10/geohistory-es) from this one.

    python3 -s tools/build_es_repo.py OUT CACHE.db          (Spanish events)
    python3 -s tools/build_es_repo.py OUT --keep [REF]      (Spanish events, with the translations OUT already has)
    python3 -s tools/build_es_repo.py OUT --keep [REF] --add CACHE.db
                                                            (the same, and what is still English from CACHE.db)
    python3 -s tools/build_es_repo.py OUT --english-events  (no data/ at all: every file from the English site)

OUT is a clone of the Spanish repository; everything in it but .git is replaced. CACHE.db is the sqlite table
t(en, es) of machine translations (English sentence -> Spanish) made with the OPUS-MT English-Spanish model.
It is not in the repository. With it alone, every translation OUT has is thrown away; so use --keep: REF is the commit of this repository whose data/ OUT was last
built from; OUT's README.md names it, so it is only needed if that line is missing. Before anything is replaced, every text of data/ at REF is paired with the
Spanish one in the same place in OUT, and a text that is still the same in English keeps its Spanish word for word.
A text that is new or changed since REF is taken from tools/curated/es_texts.json (English -> Spanish, by hand) or
stays English; the end of the run lists how many, and the first of them. If REF does not fit OUT, nothing is written.
With --add, every sentence that is then still the English one is taken from CACHE.db (tools/translate_es.py makes it,
and checks each sentence); the Spanish that is there already is not touched, but for the names of events that title() of
tools/es_rules.py knows to be wrong.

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
import gc, gzip, io, json, os, posixpath, re, shutil, sqlite3, subprocess, sys, tarfile
from urllib.parse import urljoin, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from es_rules import jobs, ordinals, title  # noqa: E402
HOST = 'https://ngcoding10.github.io'
EN, ES = '/geohistory/', '/geohistory-es/'  # Pages paths are case-sensitive: the repository's name exactly
CODE = ('js', 'css', 'vendor', 'fonts', 'assets')
CODE_FILES = ('manifest.webmanifest', 'analytics.js')
TPL = [(re.compile(r'^Birth of (.+)$'), 'Nacimiento de {}'), (re.compile(r'^Death of (.+)$'), 'Muerte de {}')]
OWN = ('events', 'writeups', 'centuries.json', 'decades.json', 'mapnotes.json', 'occupations.json', 'changes.json')
LISTS = {'centuries.json': ('centuries', ('text',)), 'decades.json': ('decades', ('text',)), 'mapnotes.json': ('notes', ('note',)),
         'occupations.json': ('rows', ('note', 'ds')), 'changes.json': ('changes', ('text',))}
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


def load(name, raw):
    return json.loads(gzip.decompress(raw) if name.endswith('.gz') else raw)


def text_slots(name, doc):
    """Every translated text of a data file, as (holder, key, is it an event's name), in a fixed order."""
    if name.startswith('events/'):
        if name != 'events/index.json':
            for e in doc['events'] + doc.get('ongoing', []):
                yield from ((e, k, k == 'l') for k in ('l', 'd', 'ds') if k in e)
    elif name.startswith('writeups/'):
        if name.endswith('.json.gz'):
            for w in doc.values():
                yield from ((w['p'], i, False) for i in range(len(w.get('p') or [])))
                if w.get('dis'):
                    yield w, 'dis', False
    else:
        k, fields = LISTS[name]
        for r in doc[k]:
            yield from ((r, f, False) for f in fields if isinstance(r.get(f), str))


def git(*args):
    return subprocess.run(['git', '-C', ROOT, *args], check=True, stdout=subprocess.PIPE).stdout


def keeper(out, ref, add=None):
    """es(text, label) from the Spanish texts already in OUT, whose English is data/ at the commit REF."""
    known, stats, left = {}, {'kept': 0, 'by hand': 0, 'left': 0, 'sentences added': 0, 'names put right': 0, 'trades put right': 0}, []
    more = dict(sqlite3.connect(add).execute('select en, es from t where es is not null')) if add else {}
    gc.disable()   # millions of small lists and dictionaries, none of them in cycles: a third of the time
    tar = tarfile.open(fileobj=io.BytesIO(git('archive', '--format=tar', ref, '--', *('data/' + n for n in OWN))))
    names = set()
    for m in tar:
        if not m.isfile():
            continue
        name = m.name[len('data/'):]
        names.add(name)
        try:
            with open(os.path.join(out, 'data', name), 'rb') as fh:
                there = fh.read()
        except FileNotFoundError:
            sys.exit(f'{ref} does not fit {out}: data/{name} is not there. Nothing was changed.')
        if not name.endswith(('.json', '.json.gz')):
            continue
        en, es = load(name, tar.extractfile(m).read()), load(name, there)
        a, b = list(text_slots(name, en)), list(text_slots(name, es))
        pairs = [(x[0][x[1]], y[0][y[1]], x[2]) for x, y in zip(a, b)]
        for x, y in zip(a, b):   # with the texts blanked, the two files must be the same
            x[0][x[1]] = y[0][y[1]] = ''
        if len(a) != len(b) or en != es:
            sys.exit(f'{ref} does not fit {out}: data/{name} differs in more than its texts. Nothing was changed.')
        for s, t, label in pairs:
            if known.setdefault((label, s), t) != t:
                sys.exit(f'{out}: two translations of {s!r} (data/{name}). Nothing was changed.')
    have = {os.path.relpath(os.path.join(d, f), os.path.join(out, 'data')).replace(os.sep, '/')
            for d, _, fs in os.walk(os.path.join(out, 'data')) for f in fs}
    if have != names:
        sys.exit(f'{ref} does not fit {out}: other files in data/ ({sorted(have ^ names)[:5]}). Nothing was changed.')
    hand = json.load(open(os.path.join(ROOT, 'tools', 'curated', 'es_texts.json'), encoding='utf-8'))['texts']

    def es(text, label=False):
        if not isinstance(text, str) or not re.search('[A-Za-z]{2}', text):
            return text
        if text in hand:
            stats['by hand'] += 1
            return hand[text]
        old = known.get((label, text))
        m = label and old in (None, text) and next((f.format(r.match(text)[1]) for r, f in TPL if r.match(text)), None)
        if m:   # "Birth of X"
            stats['kept'] += 1
            return m
        new = added(text, old or text) if more else old or text
        if new != text:
            right = jobs(text, ordinals(new))
            stats['trades put right'] += right != new
            new = right
        if label:
            fixed = title(text, new)
            stats['names put right'] += fixed != new
            new = fixed
        if old is not None:
            stats['kept'] += 1
        elif new == text:
            stats['left'] += 1
            if len(left) < 20:
                left.append(text)
        return new

    def added(text, now):
        """`now` (the Spanish of `text` so far) with its sentences that are still the English ones from CACHE.db."""
        english = {x for x in SPLIT.split(text) if x in more}
        if not english:
            return now
        parts = re.split('(' + SPLIT.pattern + ')', now)
        for i in range(0, len(parts), 2):
            if parts[i] in english:
                parts[i] = more[parts[i]]
                stats['sentences added'] += 1
        return ''.join(parts)
    return es, stats, left


def main(out, db, keep=None, add=None):
    if not os.path.isdir(os.path.join(out, '.git')):
        sys.exit(f'{out} is not a clone')
    if git('status', '--porcelain', '--', 'data'):
        sys.exit('data/ has changes that are not committed: commit them first, so that the Spanish site can name its commit')
    commit = git('log', '-1', '--format=%H', '--', 'data').decode().strip()
    if keep is not None:   # read before OUT is emptied
        named = re.search(r'Data built from commit ([0-9a-f]{40})', open(os.path.join(out, 'README.md'), encoding='utf-8').read())
        if not keep and not named:
            sys.exit(f'{out}/README.md names no commit: give it after --keep')
        if keep and named and git('rev-parse', keep + '^{commit}').decode().strip() != named[1]:
            sys.exit(f'{out}/README.md says its data was built from {named[1]}, not {keep}. Nothing was changed.')
        keep = keep or named[1]
        es, stats, left = keeper(out, keep, add)
    elif db is not None:
        es, stats = translator(db)
        left = []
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
        'OPUS-MT English-Spanish models (Helsinki-NLP, Apache-2.0 and CC BY 4.0); the rest of the data is read from the English site.\n\n'
        + (f'Data built from commit {commit} of ngcoding10/geohistory (`build_es_repo.py --keep` reads this line).\n' if keep or db else ''))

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
                text = text.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n  <meta name="gh-shared-data" content="{EN}data/" data-own="{" ".join(OWN) if keep or db else ""}">', 1)
                assert 'gh-shared-data' in text
            open(dst, 'w', encoding='utf-8').write(text)

    pages = json.load(open(os.path.join(es_dir, 'pages', 'pages.json'), encoding='utf-8'))
    urls = [f'  <url><loc>{HOST}{ES}{f}</loc></url>' for f in ('', 'about.html', 'contact.html', 'privacy.html', 'terms.html', 'sources.html', 'guides/index.html')]
    guides = [f for f in sorted(os.listdir(os.path.join(es_dir, 'guides'))) if f != 'index.html']
    urls += [f'  <url><loc>{HOST}{ES}guides/{f}</loc></url>' for f in guides]
    urls += [f'  <url><loc>{HOST}{ES}pages/index.html</loc></url>']
    urls += [f'  <url><loc>{HOST}{ES}pages/{k}.html</loc><lastmod>{m["built"]}</lastmod></url>' for k, m in sorted(pages.items())]
    open(os.path.join(out, 'sitemap.xml'), 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + '\n'.join(urls) + '\n</urlset>\n')
    open(os.path.join(out, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\nSitemap: {HOST}{ES}sitemap.xml\n')

    if not keep and db is None:
        print('no data/: events in English from the English site')
        return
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
    for f, (k, fields) in LISTS.items():
        doc = json.load(open(os.path.join(ROOT, 'data', f), encoding='utf-8'))
        for r in doc[k]:
            for fld in fields:
                if isinstance(r.get(fld), str):
                    r[fld] = es(r[fld])
        with open(os.path.join(out, 'data', f), 'w', encoding='utf-8') as fh:
            json.dump(doc, fh, ensure_ascii=False, separators=(',', ':'))
    if keep:
        print('texts kept from the Spanish site', stats['kept'], 'translated by hand', stats['by hand'], 'new and still English', stats['left'], 'sentences added', stats['sentences added'], 'names put right', stats['names put right'], 'trades put right', stats['trades put right'])
        for t in left:
            print('  no Spanish for:', t[:200])
        return
    print('sentences in Spanish', stats['done'], 'still English', stats['left'], 'of them refused by the checks', stats['refused'])


if __name__ == '__main__':
    args, add = sys.argv[1:], None
    if '--add' in args:
        i = args.index('--add')
        add = args[i + 1]
        del args[i:i + 2]
        if not os.path.isfile(add) or args[1] != '--keep':
            sys.exit('--add needs a cache file that exists, and --keep')
    if args[1] == '--keep':
        main(args[0], None, args[2] if len(args) > 2 else '', add)
    else:
        main(args[0], None if args[1] == '--english-events' else args[1])
