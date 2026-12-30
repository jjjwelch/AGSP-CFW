import sys,re,collections,difflib
sys.path.insert(0,'/home/claude/tools')
import fd,walk,fdiff
W,O,N=fd.load();P=collections.defaultdict(collections.Counter)
num=re.compile(r'#(-?\d+)')
for i in W['un']:
    nm=W['syms'].get(W['nst'][i]);j,k,lo,hi=fd.region(W,i);x=[t for _,t,_ in walk.normrange(N,N.st[i],N.st[i]+W['size'][i])]
    best=None
    for s in [lo]+[s for s in O.st if lo<s<hi]:
        nx=min([q for q in O.st if q>s]+[hi]);y=[t for _,t,_ in walk.normrange(O,s,nx)]
        r=difflib.SequenceMatcher(None,[num.sub('#',t) for t in x],[num.sub('#',t) for t in y],autojunk=False)
        if len(x)>1500: continue
        q=r.ratio()
        if best is None or q>best[0]:best=(q,r,y)
    if not best or best[0]<.8:continue
    for t,i1,i2,j1,j2 in best[1].get_opcodes():
        if t=='equal':
            for a,b in zip(x[i1:i2],best[2][j1:j2]):
                if a!=b:
                    m,n=num.search(a),num.search(b)
                    if a.startswith(('mov','cmp','sub','add','movw')) and '[' not in a: P[(int(m[1]),int(n[1]))][nm]+=1
for (a,b),c in sorted(P.items()):
    if b-a and (a>80): print(a,b,b-a,dict(c.most_common(3)))
