"""Spanish for the sentences of the Spanish site's data/ that are still in English, into a cache for build_es_repo.py.

    pip install ctranslate2 sentencepiece pyyaml
    ct2-opus-mt-converter --model_dir M --output_dir M/ct2 --quantization int8
        (M: opusTCv20210807+bt_transformer-big_2022-03-13.zip of Tatoeba-MT-models/eng-spa, Helsinki-NLP, CC BY 4.0, unpacked)
    python3 -s tools/translate_es.py list CLONE LEFT.json          (what is left, from the clone of geohistory-es)
    python3 -s tools/translate_es.py run LEFT.json CACHE.db M      (about 45 minutes on 4 cores; it goes on where it stopped)
    python3 -s tools/build_es_repo.py CLONE --keep --add CACHE.db

A sentence of a fixed pattern is written by tools/es_rules.py; any other by the model, with names in other scripts masked.
What the model writes is used only if it passes good(): that of build_es_repo.py, and no word in capitals that is
neither in the English sentence nor in WORDS (the words of the Spanish texts the site already had, seen 15 times or more).
"""
import collections, json, os, re, sqlite3, sys, time, unicodedata
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import build_es_repo as B  # noqa: E402
from es_rules import ordinals, rule, roman, title  # noqa: E402

EN = set('the of and in by to an is was from with for on at as his her their which that between against during born died after before who are were it its into over under than'.split())
WORD = re.compile(r"[^\W\d_]{3,}")
plain = lambda w: ''.join(c for c in unicodedata.normalize('NFD', w.lower()) if not unicodedata.combining(c))


ENDS = re.compile(r' (?:founded|built|established|opens|closes|completed)$')


def scan(args):
    name, clone = args
    en = json.load(open(os.path.join(ROOT, 'data', name), encoding='utf-8'))
    es = json.load(open(os.path.join(clone, 'data', name), encoding='utf-8'))
    left, words = {}, collections.Counter()
    for (x, k, _), (y, _k, _l) in zip(B.text_slots(name, en), B.text_slots(name, es)):
        have = set(B.SPLIT.split(y[k]))
        # a short text without one of EN's words: a person's trade ("French presbyter"), a town or building and its verb
        # ("Surabaya Museum founded", which build_es_repo.py has given with the name in English)
        if k == 'd' and y[k] == x[k] and len(x[k]) < 160 and re.search(r'\b[a-z]{4,}', x[k]):
            left.update({s: x.get('s') or 0 for s in B.SPLIT.split(x[k]) if re.search(r'\b[a-z]{4,}', s)})
        if k == 'l' and ENDS.search(x[k]) and y[k] in (x[k], title(x[k], x[k])):
            left[x[k]] = x.get('s') or 0
        for s in B.SPLIT.split(x[k]):
            if s in have and not (k == 'l' and re.match('(Birth|Death) of ', x[k])) and EN & set(re.findall('[a-z]+', s)):
                left[s] = max(left.get(s, 0), x.get('s') or 0)
        if x[k] != y[k]:
            words.update(set(WORD.findall(y[k])))
    return left, words


def find(clone, out):
    left, words = {}, collections.Counter()
    names = ['events/' + f for f in sorted(os.listdir(os.path.join(ROOT, 'data', 'events'))) if f != 'index.json']
    with ProcessPoolExecutor() as ex:
        for a, w in ex.map(scan, [(n, clone) for n in names], chunksize=8):
            left.update(a)
            words.update(w)
    json.dump({'left': sorted(left), 'words': sorted(w for w, n in words.items() if n >= 15)}, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
    print(len(left), 'sentences still in English')


FAR = r'[^\s\u0000-\u024f\u1e00-\u1eff\u2000-\u20cf\u2100-\u214f\u0300-\u036f\u02b0-\u02ff]'   # letters the model cannot read
FOR = re.compile(rf'「[^」]*」|『[^』]*』|{FAR}+(?:[\s・·,、。]*{FAR}+)*')
KEYS = 'ABCDEFGHJK'


def mask(s):
    got = []

    def f(m):
        if len(got) == len(KEYS):
            return m[0]
        got.append(m[0])
        return 'XQ' + KEYS[len(got) - 1]
    return FOR.sub(f, s), got


def numbers(s, t):
    """The English sentence with its centuries as Spanish writes them, so that the numbers can be compared."""
    for m in re.finditer(r'\b(\d{1,2})(?:st|nd|rd|th)(?=[ -](?:(?:and|to|or|early|late|mid) .{0,12})?(?:century|centuries)\b)', s):
        if re.search(rf'\b{roman(int(m[1]))}\b', t):
            s = s.replace(m[0], '', 1)
    return s


def tidy(s, t):
    """The end of the Spanish sentence as the English one has it: a "…" or a closing bracket the model dropped or changed."""
    t = ordinals(t)
    if s.endswith('…'):
        t = re.sub(r'[\s.…]+$', '', t) + ('.…' if s.endswith('.…') else '…')
    if s.endswith(')') and s.count('(') == s.count(')') and t.count('(') == t.count(')') + 1:
        t += ')'
    return t


def good(s, t, words):
    level = s.count('(') != s.count(')') or t.count('(') == t.count(')')   # brackets in pairs stay in pairs
    return level and B.good(numbers(s, t), t) and ok_words(s, t, words)


def ok_words(s, t, words):
    have = {plain(w) for w in WORD.findall(s)}
    return all(plain(w) in have or w in words or w.lower() in words for w in WORD.findall(t) if w[0].isupper())


def run(left, db, model):
    import ctranslate2, sentencepiece
    d = json.load(open(left, encoding='utf-8'))
    words = set(d['words'])
    con = sqlite3.connect(db)
    con.execute('create table if not exists t(en text primary key, es text)')   # es null: refused, stays English
    done = {r[0] for r in con.execute('select en from t')}
    todo = [s for s in d['left'] if s not in done]
    ruled = [(s, r) for s, r in ((s, rule(s)) for s in todo) if r]
    con.executemany('insert or replace into t values (?, ?)', ruled)
    con.commit()
    got = {s for s, _ in ruled}
    todo = sorted((s for s in todo if s not in got), key=len)
    now = [(s, t, tidy(s, t)) for s, t in con.execute('select en, es from t where es is not null').fetchall()]   # those of an older run
    con.executemany('update t set es = ? where en = ?', [(n if n == t or good(s, n, words) else None, s) for s, t, n in now
                                                         if n != t or s.count('(') == s.count(')') and t.count('(') != t.count(')')])
    con.commit()
    print('by rule', len(ruled), 'for the model', len(todo), flush=True)
    src, tgt = (sentencepiece.SentencePieceProcessor(os.path.join(model, f + '.spm')) for f in ('source', 'target'))
    tr = ctranslate2.Translator(os.path.join(model, 'ct2'), 'cpu', compute_type='int8', inter_threads=os.cpu_count(), intra_threads=1)
    refused, t0 = 0, time.time()
    for i in range(0, len(todo), 1024):
        part = todo[i:i + 1024]
        ms = [mask(s) for s in part]
        toks = [src.encode(unicodedata.normalize('NFKC', m), out_type=str) + ['</s>'] for m, _ in ms]
        rows = []
        for s, (m, names), r in zip(part, ms, tr.translate_batch(toks, beam_size=3, num_hypotheses=3, max_batch_size=3000, batch_type='tokens', max_decoding_length=400)):
            es = None
            for h in r.hypotheses:   # the first of its three that passes
                t = tgt.decode(h).strip()
                fits = all(t.count('XQ' + k) == m.count('XQ' + k) for k in KEYS[:len(names)])
                for k, n in zip(KEYS, names):
                    t = t.replace('XQ' + k, n)
                t = re.sub(r'(?<=\d)-(?=\d)', '–', t) if '–' in s else t
                t = re.sub(r'\b\d{1,3}(?:,\d{3})+\b', lambda x: x[0].replace(',', '.'), t)
                t = re.sub(r'^Grabado en ', 'Registrado en ', t) if s.startswith('Recorded in ') else t
                t = tidy(s, t)
                if fits and t != s and 'XQ' not in t and good(s, t, words):
                    es = t
                    break
            refused += es is None
            rows.append((s, es))
        con.executemany('insert or replace into t values (?, ?)', rows)
        con.commit()
        print(i + len(part), 'of', len(todo), 'refused', refused, int(time.time() - t0), 's', flush=True)


if __name__ == '__main__':
    find(*sys.argv[2:4]) if sys.argv[1] == 'list' else run(*sys.argv[2:5])
