"""pts.py IN.txt OUT.json: checks points from memory against Wikidata: for each line KEY | names | CC | lon lat the item
of one of the names in that country nearest the expected point (within 80 km), best of several by articles"""
import sys, json, re, math
sys.path.insert(0, '/home/user/geohistory/tools')
import common
rows = []
for l in open(sys.argv[1], encoding='utf-8'):
    if l.strip() and not l.startswith('#'):
        k, n, cc, p = [x.strip() for x in l.split('|')]
        lo, la = map(float, p.split())
        rows.append((k, n.split('/'), cc, lo, la))
def km(a, b): return math.hypot((a[0] - b[0]) * math.cos(math.radians((a[1] + b[1]) / 2)), a[1] - b[1]) * 111.2
names = sorted({n for r in rows for n in r[1]})
got = {}
for k in range(0, len(names), 25):
    v = ' '.join(f'{json.dumps(n, ensure_ascii=False)}@{l}' for n in names[k:k + 25] for l in ('en', 'mul', 'ceb', 'es', 'fr', 'de'))
    q = ('SELECT ?l ?i ?c ?n ?kl WHERE { VALUES ?l { %s } ?i rdfs:label|skos:altLabel ?l ; wdt:P625 ?c ; wikibase:sitelinks ?n . '
         'OPTIONAL { ?i wdt:P31 ?t . ?t rdfs:label ?kl . FILTER(lang(?kl)="en") } }' % v)
    for b in common.sparql(q):
        m = re.search(r'Point\(([-\d.]+) ([-\d.]+)\)', b.get('c') or '')
        if m:
            d = got.setdefault(b['l'], {}).setdefault(b['i'].rsplit('/', 1)[-1], [float(m.group(1)), float(m.group(2)), int(b.get('n') or 0), set()])
            if b.get('kl'): d[3].add(b['kl'])
out = {}
for k, ns, cc, lo, la in rows:
    c = [(km((lo, la), (x[0], x[1])), -x[2], q, x, n) for n in ns for q, x in got.get(n, {}).items()]
    near = [x for x in c if x[0] < 80]
    if not near:
        far = sorted(c)[:1]
        print('--', k, ns, cc, lo, la, 'nothing near', [(round(f[0]), f[2]) for f in far]); continue
    close = min(y[0] for y in near) <= 12
    near.sort(key=lambda x: (x[0] > 12, x[1]) if close else (x[0], x[1]))
    d, s, q, x, n = near[0]
    out[k] = [round(x[0], 3), round(x[1], 3), cc, q]
    more = '; '.join(f"{y[2]} {round(y[3][0],3)} {round(y[3][1],3)} {-y[1]} {'/'.join(sorted(y[3][3]))[:24]}" for y in near[1:3])
    print(k, '|', n, q, out[k][:2], f'{d:.1f} km', -s, '; '.join(sorted(x[3]))[:46], '||', more[:120])
json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, indent=0)
print(len(rows), len(out))
