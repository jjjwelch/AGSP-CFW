import sys,pickle,subprocess,collections,bisect
sys.path.insert(0,'/home/claude/tools')
import fdiff,walk
W=pickle.load(open('/tmp/walk.pkl','rb'));O=fdiff.Bin('/home/claude/fw/root/usr/bin/retroarch',False);N=fdiff.Bin('/home/claude/ra-agsp/retroarch',True)
ds=[]
for l in subprocess.check_output([fdiff.NM,'-nS',N.p],text=True).splitlines():
    a=l.split()
    if len(a)==4 and a[2] in 'bBdDrR' and not a[3].startswith('.L'): ds.append((int(a[0],16),int(a[1],16),a[3]))
st=[d[0] for d in ds];vote=collections.defaultdict(collections.Counter);fv=collections.defaultdict(collections.Counter)
n2=W['syms']
for i,a in W['res'].items():
    x=walk.normrange(N,W['nst'][i],W['nst'][i]+W['size'][i]);y=walk.normrange(O,a,a+W['size'][i])
    for (_,_,k),(_,_,m) in zip(x,y):
        if isinstance(k,int) and isinstance(m,int):
            if k in n2 and O.t0<=m<O.t1: fv[m][n2[k]]+=1
            j=bisect.bisect_right(st,k)-1
            if j>=0 and st[j]<=k<st[j]+max(ds[j][1],1): vote[ds[j][2]][m-(k-st[j])]+=1
f=open('/tmp/names.txt','w');fn={a:W['syms'].get(W['nst'][i],'?') for i,a in W['res'].items()}
for m,c in fv.items():
    if m not in fn: fn[m]=c.most_common(1)[0][0]
for a in O.st:
    n=fn.get(a);f.write('%x%s\n'%(a,' '+n if n and n!='?' else ''))
f.close();g=open('/tmp/datanames.txt','w');k=0
for n,c in vote.items():
    a,v=c.most_common(1)[0]
    g.write('%x %s %d %d\n'%(a,n,v,sum(c.values())));k+=1
g.close();print(len(fn),'functions named (',sum(m not in set(W['res'].values()) for m in fn),'via callers )',k,'globals')
pickle.dump(fn,open('/tmp/fn.pkl','wb'))
