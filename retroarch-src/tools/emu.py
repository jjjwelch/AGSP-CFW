import struct,sys
sys.path.insert(0,'/home/claude/tools')
from unicorn import *; from unicorn.arm_const import *
import subprocess,re
class Emu:
    def __init__(s,path):
        d=open(path,'rb').read();s.u=u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
        u.mem_map(0,0x1000000);phoff=struct.unpack_from('<I',d,28)[0];n=struct.unpack_from('<H',d,44)[0]
        for i in range(n):
            t,o,v,p,f,m=struct.unpack_from('<6I',d,phoff+32*i)[:6]
            if t==1:u.mem_write(v,d[o:o+f])
        u.mem_map(0x20000000,0x1000000);u.mem_map(0x30000000,0x1000);s.ret=0x30000000
        # enable vfp
        v=u.reg_read(UC_ARM_REG_C1_C0_2);u.reg_write(UC_ARM_REG_C1_C0_2,v|(0xf<<20));u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
    def call(s,a,*args,count=200000):
        u=s.u
        for r,v in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3),args):u.reg_write(r,v&0xffffffff)
        u.reg_write(UC_ARM_REG_SP,0x20800000);u.reg_write(UC_ARM_REG_LR,s.ret)
        u.emu_start(a,s.ret,count=count);return u.reg_read(UC_ARM_REG_R0)
    def cstr(s,a):
        if not 0x10000<=a<0xfffff0:return None
        b=bytes(s.u.mem_read(a,4096));return b[:b.find(b'\0')].decode('utf8','replace')
class Emu2(Emu):
    """with PLT stubs"""
    def __init__(s,path):
        super().__init__(path);sys.path.insert(0,'/home/claude/tools');import fdiff
        s.B=fdiff.Bin.__new__(fdiff.Bin);s.B.p=path;s.B.S=fdiff.secs(path);s.plt=fdiff.Bin.pltnames(s.B)
        s.heap=0x40000000;s.u.mem_map(s.heap,0x1000000);s.hp=s.heap;s.log=[]
        a,o,n=s.B.S['.plt'];s.u.hook_add(UC_HOOK_CODE,s._h,begin=a,end=a+n)
    def alloc(s,n): r=s.hp;s.hp+=(n+15)&~15;return r
    def _h(s,u,a,sz,ud):
        n=s.plt.get(a)
        if not n:return
        R=[u.reg_read(x) for x in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)];r=0
        if n in('malloc',):r=s.alloc(R[0])
        elif n=='calloc':r=s.alloc(R[0]*R[1])
        elif n=='realloc':
            r=s.alloc(R[1]); 
            if R[0]:u.mem_write(r,bytes(u.mem_read(R[0],R[1])))
        elif n=='strcmp':
            x,y=s.cstr2(R[0]),s.cstr2(R[1]);r=0 if x==y else 1
        elif n in s.hooks: r=s.hooks[n](s,R)
        else:s.log.append(n)
        u.reg_write(UC_ARM_REG_R0,(r or 0)&0xffffffff);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    hooks={}
    def cstr2(s,a):
        b=b''
        while True:
            c=bytes(s.u.mem_read(a,1))
            if c==b'\0' or len(b)>5000:return b
            b+=c;a+=1
