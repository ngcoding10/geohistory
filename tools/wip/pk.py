"""prints the ids of twin.json records whose place and text match: pk.py 'LOC|CC|regex' ..."""
import json, pickle, sys, re
D='/tmp/claude-0/s/299699872459/scratchpad/merge57/'
R=pickle.load(open(D+'recs.pickle','rb'))
import collections
by=collections.defaultdict(list)
for i,r in R.items(): by[r[1]].append(i)
W=int(sys.argv[1])
for a in sys.argv[2:]:
    l,cc,rx=a.split('|',2)
    for i in by[l]:
        r=R[i]
        if (cc=='*' or r[4]==cc) and re.search(rx,(r[8] or '')+' '+(r[9] or '')):
            print(i,r[0],r[4],r[2],r[3],r[7],r[5],'|',r[8][:80],'|',(r[9] or '')[:W].replace('\n',' '),'|',r[6][:60] if r[6] else '')
