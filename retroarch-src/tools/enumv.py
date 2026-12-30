import re,subprocess,sys,os
def vals(inc,enum,root='/home/claude/ra-agsp'):
    l=open('/home/claude/cc_line.txt').read().split('\n')[0]
    import shlex;fl=[x for x in shlex.split(re.sub(r'^.*?zcc','',l)) if x.startswith(('-D','-I','-std','-m'))]
    src=''.join('#include "%s"\n'%i for i in ['config.h']+inc);p=root+'/_e.c';open(p,'w').write(src)
    t=subprocess.run(['/home/claude/bin/zcc',*fl,'-E','-P','_e.c'],cwd=root,capture_output=True,text=True).stdout
    m=re.search(r'enum\s+'+enum+r'\s*\{(.*?)\}',t,re.S);ns=[re.match(r'\w+',x.strip())[0] for x in m[1].split(',') if x.strip()]
    src+='#include <stdio.h>\nstatic const int v[]={'+','.join(ns)+'};int main(){for(unsigned i=0;i<sizeof(v)/4;i++)printf("%d\\n",v[i]);return 0;}'
    open(p,'w').write(src);r=subprocess.run(['/home/claude/bin/zcc',*fl,'-w','-o','/tmp/_e','_e.c'],cwd=root,capture_output=True,text=True);os.remove(p)
    if r.returncode: print(r.stderr[:800])
    o=subprocess.run(['qemu-arm-static','-L','/home/claude/fw/root','/tmp/_e'],capture_output=True,text=True).stdout.split();return list(zip(ns,map(int,o)))
if __name__=='__main__':
    v=vals(sys.argv[1].split(','),sys.argv[2]);a,b=map(int,sys.argv[3].split('-'));print(sys.argv[2],[x for x in v if a<=x[1]<=b])
