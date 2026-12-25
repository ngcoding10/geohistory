"""all records of tools/curated/added as they are in the merge, after place_fix.mend -> merge57/recs.pickle: id -> (file, loc, lo, la, mc, 'mi'|'ap'|'', srcn, y, l, d)"""
import sys, glob, json, os, pickle, collections
sys.path.insert(0, '/home/user/geohistory/tools')
import place_fix as PF
files, recs = {}, []
for p in sorted(glob.glob('/home/user/geohistory/tools/curated/added/*.json')):
    d = json.load(open(p, encoding='utf-8'))
    ev = d.get('events') if isinstance(d, dict) else None
    if not ev: continue
    f = os.path.basename(p)[:-5]
    for e in ev: files[e['i']] = f; recs.append(e)
print(len(recs), 'records')
PF.mend(recs, [files[e['i']] for e in recs])      # in place
out = recs
R = {}
for e in out:
    R[e['i']] = (files[e['i']], e.get('loc'), e.get('lo'), e.get('la'), e.get('mc'), 'mi' if e.get('mi') else 'ap' if e.get('ap') else '', e.get('srcn'), e['y'], e['l'], e.get('d') or '')
pickle.dump(R, open('/tmp/claude-0/s/299699872459/scratchpad/merge57/recs.pickle', 'wb'), protocol=4)
print(len(R))
