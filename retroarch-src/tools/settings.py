import sys,struct,pickle
sys.path.insert(0,'/home/claude/tools')
from emu import *
W=pickle.load(open('/tmp/walk.pkl','rb'));inv={v:k for k,v in W['syms'].items()}
def dump(path,fn,rec,cap=1200):
    e=Emu2(path);u=e.u;sz=e.alloc(4);u.mem_write(sz,struct.pack('<I',cap))
    r=e.call(fn,0,sz,count=20000000);n=struct.unpack('<I',u.mem_read(sz,4))[0];out=[]
    for i in range(cap):
        b=bytes(u.mem_read(r+i*rec,rec));w=struct.unpack('<%dI'%(rec//4),b)
        if not w[0]:break
        out.append((e.cstr(w[0]),w[1],w[2:]))
    return out,n
if __name__=='__main__':
    N='/home/claude/ra-agsp/retroarch';O='/home/claude/fw/root/usr/bin/retroarch'
    t={'uint':0x6a4054}
    for k in sys.argv[1:]:
        k,a=k.split('=');rec={'bool':16,'uint':20,'float':20,'array':20,'path':20,'int':20,'size':20}[k]
        for rr in (rec,):
            x,_=dump(N,inv['populate_settings_'+k],rr);y,_=dump(O,int(a,16),rr)
        print('==',k,len(x),len(y),x[:2],y[:2]);pickle.dump((x,y),open('/tmp/set_%s.pkl'%k,'wb'))
