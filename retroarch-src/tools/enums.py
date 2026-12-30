import sys,difflib,pickle,re
sys.path.insert(0,'/home/claude/tools')
from emu import *
def dump(path,lblfn,tblld,n):
    e=Emu(path);u=e.u
    lit=struct.unpack('<I',u.mem_read(tblld+0x14+8-0,4))[0]   # ldrls r0,[pc,#20]
    pc=tblld+8+8                                              # addls r0,pc,r0 two insns later
    tbl=(lit+pc)&0xffffffff
    vals=[e.cstr(x) for x in struct.unpack('<%dI'%(n+1),u.mem_read(tbl,4*(n+1)))]
    lbl=[]
    nullv=None
    for i in range(n+1):
        if 538<=i<=538+94: lbl.append('<hotkey%d>'%(i-538));continue
        try: r=e.call(lblfn,i,count=300); lbl.append(e.cstr(r))
        except UcError as x: lbl.append('ERR')
    return lbl,vals
B=dump('/home/claude/ra-base/retroarch',0x65d800,0x65d7e0,6522);T=dump('/home/claude/fw/root/usr/bin/retroarch',0x65ab00,0x65aae0,6619)
pickle.dump((B,T),open('/tmp/enums.pkl','wb'))
print(B[0][640:650],B[1][3000:3006]);print(T[0][640:650],T[1][3000:3006]);print(sum(x=='ERR' for x in B[0]+T[0]))
