# pair every unmatched rebuild function with its most similar original candidate; list unpaired original functions as new
import sys,re,difflib,pickle,collections
sys.path.insert(0,'/home/claude/tools')
import fd,walk
W,O,N=fd.load();num=re.compile(r'#-?\d+|\b(r\d+|sl|fp|ip|lr|[sd]\d+)\b');mn=lambda t:t.split(' ')[0]
taken=set();P={};cov=[(a,a+W['size'][i]) for i,a in W['res'].items()];cs=set(W['res'].values())
groups=collections.defaultdict(list)
for i in W['un']: groups[fd.region(W,i)[2:]].append(i)
new=[]
for (lo,hi),un in groups.items():
    st=[s for s in O.st if lo<=s<hi and s not in cs]
    if lo not in st and lo<hi and lo not in cs: st=[lo]+st
    B={}
    for s in st:
        nx=min([q for q in O.st if q>s]+[hi]);B[s]=[mn(t) for _,t,_ in walk.normrange(O,s,nx)]
    sc=[]
    for i in un:
        x=[mn(t) for _,t,_ in walk.normrange(N,N.st[i],N.st[i]+W['size'][i])]
        for s in st:
            y=B[s]
            if min(len(x),len(y))*4<max(len(x),len(y)):continue
            m=difflib.SequenceMatcher(None,x,y,autojunk=False)
            r=m.ratio() if len(x)*len(y)<4e6 else m.quick_ratio()*.9
            sc.append((r,i,s))
    ui=set();us=set()
    for r,i,s in sorted(sc,reverse=True):
        if i in ui or s in us or r<.45:continue
        ui.add(i);us.add(s);P[i]=(s,r)
    new+=[s for s in st if s not in us]
for a,b in W['gaps']:   # regions with only new functions
    for s in O.st:
        if a<=s<b and s not in cs and s not in [q for q,_ in P.values()] and s not in new:new.append(s)
sy=W['syms']
pickle.dump((P,sorted(new)),open('/tmp/pairs.pkl','wb'))
nx=lambda s:min([q for q in O.st if q>s]+[O.t1])
print(len(P),'pairs',len(new),'new functions,',sum(nx(s)-s for s in new),'bytes');print('no counterpart:',[sy.get(N.st[i]) for i in W['un'] if i not in P])
for s in sorted(new):print('%x:%d'%(s,nx(s)-s),end=' ')
open('/tmp/dec_o.txt','w').write('\n'.join('%x'%s for s in sorted({s for s,_ in P.values()}|set(new))));open('/tmp/dec_n.txt','w').write('\n'.join('%x'%N.st[i] for i in P))
