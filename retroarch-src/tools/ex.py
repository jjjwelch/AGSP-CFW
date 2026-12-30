import sys,pickle,difflib
sys.path.insert(0,'/home/claude/tools')
import fdiff,walk
W=pickle.load(open('/tmp/walk.pkl','rb'));O=fdiff.Bin('/home/claude/fw/root/usr/bin/retroarch',False);N=fdiff.Bin('/home/claude/ra-base/retroarch',True)
res,size,un,gaps=W['res'],W['size'],W['un'],W['gaps']
def where(i):
    # original address right after nearest earlier match
    j=i-1
    while j not in res:j-=1
    return res[j]+size[j],j
if __name__=='__main__':
  k=0
  for i in un:
    nm=W['syms'][W['nst'][i]];f=(W['om'].get(nm) or ['?'])[0]
    if sys.argv[1] in f and (i-1) in res:
        a,_=where(i);x=[t for _,t,_ in walk.normrange(N,N.st[i],N.st[i]+size[i])];y=[t for _,t,_ in walk.normrange(O,a,a+size[i])]
        d=[l for l in difflib.unified_diff(x,y,lineterm='',n=1)]
        print('=====',nm,f,hex(N.st[i]),hex(a),size[i],'difflines',len(d));print('\n'.join(d[2:16]));k+=1
        if k>=int(sys.argv[2]):break
