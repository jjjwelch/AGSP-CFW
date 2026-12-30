#!/usr/bin/env python3
import sys,re,pickle,collections,subprocess,glob,os
sys.path.insert(0,'/home/claude/tools')
import fdiff
def objmap(root):
    r=collections.defaultdict(list)
    for o in glob.glob(root+'/obj-unix/release/**/*.o',recursive=True):
        for l in subprocess.run([fdiff.NM,o],capture_output=True,text=True).stdout.splitlines():
            a=l.split()
            if len(a)==3 and a[1] in 'tTwW': r[a[2]].append(os.path.relpath(o,root+'/obj-unix/release')[:-2])
    return r
class Rng(fdiff.Bin): pass
def normrange(B,a,e):
    st=B.st; B.st=[a,e]; r=B.norm(0); B.st=st; return r
def run(orig,new,root):
    O=fdiff.Bin(orig,False);N=fdiff.Bin(new,True)
    nk=[N.norm(i) for i in range(len(N.st))];nt=['\n'.join(t for _,t,_ in x) for x in nk]
    size=[N.func(i)[1]-N.func(i)[0] for i in range(len(N.st))]
    for i in range(len(N.st)):   # drop alignment padding after the last instruction
        a=N.st[i]
        while size[i]>4 and N.ins.get(a+size[i]-4) in ('nop {0}','ldrble sp, [r4], #1236'): size[i]-=4
        nt[i]='\n'.join(t for _,t,_ in normrange(N,a,a+size[i]))
    # index of distinctive functions in the original by normalised body
    byk=collections.defaultdict(list)
    for i in range(len(O.st)): byk['\n'.join(t for _,t,_ in O.norm(i))].append(O.st[i])
    match={}  # new idx -> orig addr
    cur=O.t0;i=0;n=len(N.st)
    def same(i,a): return a+size[i]<=O.t1 and '\n'.join(t for _,t,_ in normrange(O,a,a+size[i]))==nt[i]
    cnt=collections.Counter(nt)
    # anchors: unique in both
    anc=[(i,byk[nt[i]][0]) for i in range(n) if cnt[nt[i]]==1 and len(byk.get(nt[i],()))==1 and len(nk[i])>=8]
    # longest increasing subsequence on orig addr
    import bisect
    tails=[];idx=[];prev={}
    for i,a in anc:
        p=bisect.bisect_left(tails,a)
        if p==len(tails): tails.append(a);idx.append((i,a))
        else: tails[p]=a;idx[p]=(i,a)
        prev[(i,a)]=idx[p-1] if p else None
    c=idx[-1];ch=[]
    while c: ch.append(c);c=prev[c]
    ch.reverse()
    for i,a in ch: match[i]=a
    # extend forward and backward from anchors
    for i,a in ch:
        j=i+1;b=a+size[i]
        while j<n and j not in match and same(j,b): match[j]=b;b+=size[j];j+=1
        j=i-1;b=a
        while j>=0 and j not in match and same(j,b-size[j]): b-=size[j];match[j]=b;j-=1
    # inside remaining gaps, exact match at any known start
    ms=sorted(match)
    res=dict(match)
    for x,y in zip(ms,ms[1:]):
        if y==x+1: continue
        lo=match[x]+size[x];hi=match[y]
        cand=[lo]+[s for s in O.st if lo<s<hi]
        for j in range(x+1,y):
            for c in cand:
                if same(j,c): res[j]=c;cand=[k for k in cand if k>=c+size[j]] or [];cand.insert(0,c+size[j]);break
    # leftover regions of the original
    used=sorted((res[i],res[i]+size[i],i) for i in res)
    gaps=[];p=O.t0
    for a,e,i in used:
        if a>p: gaps.append((p,a))
        p=max(p,e)
    if p<O.t1: gaps.append((p,O.t1))
    om=objmap(root)
    un=[i for i in range(n) if i not in res]
    pickle.dump(dict(res=res,size=size,nst=N.st,syms=N.syms,gaps=gaps,un=un,om=dict(om),ost=O.st),open('/tmp/walk.pkl','wb'))
    ub=sum(size[i] for i in un);gb=sum(e-a for a,e in gaps)
    print('rebuild funcs %d, identical %d, unmatched %d (%d bytes); original bytes unexplained %d of %d in %d gaps'%(n,len(res),len(un),ub,gb,O.t1-O.t0,len(gaps)))
    c=collections.Counter();b=collections.Counter()
    for i in un:
        s=N.syms.get(N.st[i],'?');f=(om.get(s) or ['?'])[0];c[f]+=1;b[f]+=size[i]
    for f,k in sorted(b.items(),key=lambda x:-x[1])[:70]: print('%6d B %4d  %s'%(k,c[f],f))
if __name__=='__main__': run(sys.argv[1],sys.argv[2],sys.argv[3])
