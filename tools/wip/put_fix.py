"""put_fix.py FILE.json: adds rows {id: [lon, lat, cc, name, flag]} to 'one' of tools/curated/place_fix.json, in the file's own layout"""
import json, sys, re
P = '/home/user/geohistory/tools/curated/place_fix.json'
s = open(P, encoding='utf-8').read(); d = json.loads(s)
have = {r[0] for r in d['one']}
new = [[i, *v] for i, v in json.load(open(sys.argv[1])).items() if i not in have]
last = json.dumps(d['one'][-1], ensure_ascii=False)
assert s.count(last) == 1, last
s = s.replace(last, last + ',\n  ' + ',\n  '.join(json.dumps(r, ensure_ascii=False) for r in sorted(new))) if new else s
d2 = json.loads(s); assert len(d2['one']) == len(d['one']) + len(new) and {k: v for k, v in d2.items() if k != 'one'} == {k: v for k, v in d.items() if k != 'one'}
open(P, 'w', encoding='utf-8').write(s)
print(len(new), 'added,', len(d2['one']), 'in all; longest line', max(len(l) for l in s.split('\n')))
