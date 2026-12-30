#!/usr/bin/env python3
"""fd.py <function|file:pattern> [ctx] - show the difference between the original and rebuilt version of a function, strings resolved.
fd.py -g <file> - list the unmatched functions of a source file with the original address ranges still unexplained near them"""
import sys,pickle,difflib,re,bisect,os
sys.path.insert(0,'/home/claude/tools')
import fdiff,walk
CF='/tmp/bins.pkl'
def load():
    W=pickle.load(open('/tmp/walk.pkl','rb'))
    return W,fdiff.Bin('/home/claude/fw/root/usr/bin/retroarch',False),fdiff.Bin('/home/claude/ra-agsp/retroarch',True)
def names(W):
    r2={}
    for i,a in W['res'].items(): r2[a]=W['syms'].get(W['nst'][i],'?')
    return r2
def txt(B,a,e,nm):
    out=[]
    for x,t,k in walk.normrange(B,a,e):
        s=t
        if k is not None and not isinstance(k,tuple):
            if 'FN' in t:
                n=nm.get(k) or B.plt.get(k) or 'sub_%x'%k; s=t.replace('FN',n)
            else:
                c=B.cstr(k)
                if c is not None: s+='   ; "%s"'%c[:70].replace('\n','\\n')
        out.append(s)
    return out
def region(W,i):
    n=len(W['nst']);j=i-1
    while j>=0 and j not in W['res']: j-=1
    k=i+1
    while k<n and k not in W['res']: k+=1
    lo=W['res'][j]+W['size'][j];hi=W['res'][k] if k<n else None
    return j,k,lo,hi
if __name__=='__main__':
    W,O,N=load();sy=W['syms'];nst=W['nst'];r2=names(W);n2={a:s for a,s in sy.items()}
    if sys.argv[1]=='-g':
        seen=set()
        for i in W['un']:
            f=(W['om'].get(sy.get(nst[i])) or ['?'])[0]
            if f!=sys.argv[2]: continue
            j,k,lo,hi=region(W,i)
            st=[s for s in O.st if lo<=s<hi]
            print('%-60s %6d  orig %x-%x starts %s'%(sy.get(nst[i]),W['size'][i],lo,hi,' '.join('%x'%s for s in st[:12]) if (lo,hi) not in seen else '"'));seen.add((lo,hi))
        sys.exit()
    name=sys.argv[1];i=next(k for k,a in enumerate(nst) if sy.get(a)==name)
    if len(sys.argv)>2: a,e=[int(x,16) for x in sys.argv[2].split('-')]
    else:
        j,k,lo,hi=region(W,i);st=[s for s in O.st if lo<=s<hi]+[hi];
        un=[x for x in range(j+1,k)];p=un.index(i);p=min(p,len(st)-2);a,e=st[p],st[p+1]
    x=txt(N,nst[i],nst[i]+W['size'][i],n2);y=txt(O,a,e,r2)
    print('--- rebuild %s %d insns   +++ original %x-%x %d insns'%(name,len(x),a,e,len(y)))
    print('\n'.join(list(difflib.unified_diff(x,y,lineterm='',n=2))[2:]))
