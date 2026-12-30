import subprocess,re,sys,os
def names(root):
    l=open('/home/claude/cc_line.txt').read().split('\n')[0]
    fl=[x for x in re.sub(r'^.*?zcc','',l).split() if x.startswith(('-D','-I','-std','-m'))]
    src='#include "config.h"\n#include "msg_hash.h"\n';open(root+'/_e.c','w').write(src)
    t=subprocess.run(['/home/claude/bin/zcc',*fl,'-E','-P','_e.c'],cwd=root,capture_output=True,text=True).stdout;os.remove(root+'/_e.c')
    m=re.search(r'enum msg_hash_enums\s*\{(.*?)\}\s*;',t,re.S)
    ns=[re.split(r'\s*=',x.strip())[0] for x in m[1].split(',') if x.strip()]
    ns=[re.match(r'\w+',x)[0] for x in ns if re.match(r'\w+$',x)]
    src+='#include <stdio.h>\nstatic const int v[]={'+','.join(ns)+'};int main(){for(unsigned i=0;i<sizeof(v)/4;i++)printf("%d\\n",v[i]);return 0;}'
    open(root+'/_e.c','w').write(src);subprocess.run(['/home/claude/bin/zcc',*fl,'-w','-o','/tmp/_e','_e.c'],cwd=root,check=True,capture_output=True);os.remove(root+'/_e.c')
    o=subprocess.check_output(['qemu-arm-static','-L','/home/claude/fw/root','/tmp/_e'],text=True).split()
    return dict(zip(ns,map(int,o)))
if __name__=='__main__':
    n=names(sys.argv[1]);print(len(n),max(n.values()));print(list(n.items())[:4],list(n.items())[-2:])
