import pickle,difflib,sys,json
sys.path.insert(0,'/home/claude/tools')
from names import names
B,T=pickle.load(open('/tmp/enums.pkl','rb'));nm={v:k for k,v in names('/home/claude/ra-base').items()}
g=lambda x:x if x is None else x.replace('Content','Game').replace('content','game')
a=[(l,g(v)) for l,v in zip(*B)];b=[(l,g(v)) for l,v in zip(*T)]
sm=difflib.SequenceMatcher(None,a,b,autojunk=False);ops=sm.get_opcodes()
pickle.dump((ops,nm),open('/tmp/ops.pkl','wb'))
for t,i1,i2,j1,j2 in ops:
    if t=='equal':continue
    print('##',t,i1,i2,j1,j2,'after',nm.get(i1-1),'before',nm.get(i2))
    for i in range(i1,i2):print('  -',nm.get(i),'|',B[0][i],'|',(B[1][i] or '')[:110])
    for j in range(j1,j2):print('  +',j,T[0][j],'|',(T[1][j] or '')[:140])
