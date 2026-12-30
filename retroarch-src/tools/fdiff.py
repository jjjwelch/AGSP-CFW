#!/usr/bin/env python3
"""Match functions of the stripped original RetroArch binary against a rebuild with symbols.
fdiff.py <original> <rebuild> -> JSON with, per rebuild/original function, its counterpart and whether the code is identical."""
import subprocess,re,sys,bisect,struct,json,difflib,os,pickle,hashlib
OD='arm-linux-gnueabihf-objdump';NM='arm-linux-gnueabihf-nm';RE='arm-linux-gnueabihf-readelf'
def secs(p):
    r={}
    for l in subprocess.check_output([RE,'-SW',p],text=True).splitlines():
        m=re.match(r'\s*\[\s*\d+\]\s+(\S+)\s+\S+\s+([0-9a-f]{8})\s+([0-9a-f]{6})\s+([0-9a-f]{6})',l)
        if m: r[m[1]]=(int(m[2],16),int(m[3],16),int(m[4],16))
    return r
class Bin:
    def __init__(s,p,syms):
        s.p=p;s.d=open(p,'rb').read();s.S=secs(p);s.syms={}
        t=s.S['.text'];s.t0,s.t1=t[0],t[0]+t[2]
        q=p
        if syms: q='/tmp/stripped_'+hashlib.md5(p.encode()).hexdigest()[:8];subprocess.check_call(['arm-linux-gnueabihf-strip','-o',q,p])
        ls=subprocess.check_output([OD,'-d','--no-show-raw-insn','-j','.text',q],text=True).splitlines()
        s.ins={}
        for l in ls:
            m=re.match(r'\s*([0-9a-f]+):\t(.*)$',l)
            if m: s.ins[int(m[1],16)]=re.sub(r'\s*[@;].*','',m[2]).replace('\t',' ').strip()
        st=set()
        if syms:
            for l in subprocess.check_output([NM,'-n',p],text=True).splitlines():
                a=l.split()
                if len(a)==3 and a[1] in 'tTwW' and not a[2].startswith('$'):
                    v=int(a[0],16)&~1
                    if s.t0<=v<s.t1: st.add(v);s.syms.setdefault(v,a[2])
        else:
            for l in subprocess.check_output([RE,'-uW',p],text=True,stderr=subprocess.DEVNULL).splitlines():
                m=re.match(r'0x([0-9a-f]+)',l)
                if m and s.t0<=int(m[1],16)<s.t1: st.add(int(m[1],16))
            for a,i in s.ins.items():
                m=re.match(r'bl(?:eq|ne)? ([0-9a-f]+)',i)
                if m and s.t0<=int(m[1],16)<s.t1: st.add(int(m[1],16))
        s.st=sorted(st);s.plt=s.pltnames()
    def pltnames(s):
        r={};rel=[l.split() for l in subprocess.check_output([RE,'-rW',s.p],text=True).splitlines() if 'JUMP_SLOT' in l]
        got={int(x[0],16):x[4].split('@')[0] for x in rel}
        for l in subprocess.check_output([OD,'-d','-j','.plt',s.p],text=True).splitlines():
            m=re.match(r'\s*([0-9a-f]+):.*ldr\tpc, \[ip.*[@;] 0x([0-9a-f]+)',l)
        a,o,n=s.S['.plt'];adr=a+32;g=sorted(got)
        for i,k in enumerate(g): r[a+32+16*i]=got[k]
        return r
    def w(s,a):
        for n,(v,o,z) in s.S.items():
            if v<=a<v+z and n!='.bss': return struct.unpack_from('<I',s.d,o+a-v)[0]
    def cstr(s,a):
        for n in ('.rodata',):
            v,o,z=s.S[n]
            if v<=a<v+z:
                e=s.d.find(b'\0',o+a-v);b=s.d[o+a-v:e]
                if 0<len(b)<400 and all(c>=32 or c in(9,10,13) for c in b): return b.decode('utf8','replace')
    def func(s,i):
        a=s.st[i];e=s.st[i+1] if i+1<len(s.st) else s.t1
        return a,e
    def norm(s,i):
        """returns list of tokens; address-dependent things replaced"""
        a,e=s.func(i);lits={};reg={};out=[];x=a
        ins=s.ins
        while x<e:
            t=ins.get(x)
            if t is None: x+=4;continue
            m=re.search(r'\[pc, #(-?\d+)\]',t)
            if m and t.startswith('ldr'):
                L=x+8+int(m[1])
                if a<=L<e: lits[L]=1
            x+=4
        x=a
        while x<e:
            if x in lits: x+=4;continue
            t=ins.get(x,'?')
            m=re.match(r'(ldr\w*) (\w+), \[pc, #(-?\d+)\]$',t)
            if m:
                reg[m[2]]=s.w(x+8+int(m[3]));v=reg[m[2]]
                out.append((x,'%s %s, LIT'%(m[1],m[2]),None));k=len(out)-1;reg['@'+m[2]]=k;x+=4;continue
            m=re.match(r'(add|ldr|str)\w* (\w+), \[?pc, (\w+)\]?$',t)
            if m and m[3] in reg:
                tgt=(reg[m[3]]+x+8)&0xffffffff if reg[m[3]] is not None else None
                out.append((x,t,tgt));x+=4;continue
            m=re.match(r'(b\w*) ([0-9a-f]+)\b',t)
            if m and not t.startswith('bic') and not t.startswith('bfc') and re.match(r'^(b|bl)(eq|ne|cs|cc|mi|pl|vs|vc|hi|ls|ge|lt|gt|le|hs|lo)?$',m[1]):
                T=int(m[2],16)
                if a<=T<e: out.append((x,'%s L%+d'%(m[1],0),('rel',T-a)))
                else: out.append((x,'%s FN'%m[1],T))
                x+=4;continue
            out.append((x,t,None));x+=4
        return out
def key(n): return hashlib.md5('\n'.join(t for _,t,_ in n).encode()).hexdigest()
if __name__=='__main__':
    O=Bin(sys.argv[1],False);N=Bin(sys.argv[2],True)
    # split original also at rebuild-like boundaries is not possible; use exidx+bl starts
    kn=[key(N.norm(i)) for i in range(len(N.st))];ko=[key(O.norm(i)) for i in range(len(O.st))]
    pickle.dump((O.st,ko,N.st,kn,N.syms),open('/tmp/keys.pkl','wb'))
    print(len(O.st),len(N.st))
