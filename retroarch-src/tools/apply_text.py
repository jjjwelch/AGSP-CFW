import sys,re,pickle
sys.path.insert(0,'/home/claude/tools')
from names import names
R='/home/claude/ra-agsp/'
B,T=pickle.load(open('/tmp/enums.pkl','rb'));ops,_=pickle.load(open('/tmp/ops.pkl','rb'));nv=names('/home/claude/ra-base')
m={}
for t,i1,i2,j1,j2 in ops:
    if i2-i1==j2-j1:
        for k in range(i2-i1):m[i1+k]=j1+k
def esc(s): return s.replace('\\','\\\\').replace('"','\\"').replace('\n','\\n').replace('\t','\\t')
src=open(R+'intl/msg_hash_us.h',encoding='utf8').read();n=0;miss=[]
for name,v in nv.items():
    if v not in m: continue
    o,w=B[1][v],T[1][m[v]]
    if o==w or w=='null': 
        if o!=w: miss.append((name,o,w))
        continue
    pat=re.compile(r'(MSG_HASH\(\s*(?:/\*.*?\*/\s*)?'+re.escape(name)+r'\s*,\s*)((?:"(?:[^"\\]|\\.)*"|\s|[A-Z_]+(?=\s))+?)(\s*\))',re.S)
    q=pat.findall(src)
    if not q: miss.append((name,o,w));continue
    src=pat.sub(lambda x:x[1]+'"'+esc(w)+'"'+x[3],src);n+=1
print('changed strings',n,'missed',len(miss));print(miss[:20])
# new entries
new={'LIGHT_MODE':1629,'GPU_BOOST':1632,'BT_PAIR':1635,'BT_FORGET':1638,'BT_OFF':1641,'NETCFG_SETTINGS':1644,'DATETIME_SETTINGS':1647,'NETCFG_STATUS':1650,'NETCFG_CONNTYPE':1653,'NETCFG_MODE':1656,'NETCFG_IP':1659,'NETCFG_MASK':1662,'NETCFG_GW':1665,'NETCFG_DNS':1668,'NETCFG_FTP':1671,'NETCFG_APPLY':1674,'DT_YEAR':1677,'DT_MONTH':1680,'DT_DAY':1683,'DT_HOUR':1686,'DT_MINUTE':1689,'DT_AMPM':1692,'DT_CLOCKFMT':1695,'DT_TZ':1698,'DT_AUTOSYNC':1701,'DT_SYNCNOW':1704,'OD_COMMANDER':4775,'RUMBLE_TEST':4778,'PLAYLIST_MANAGER_ICON':5352,'DELETE_SCREENSHOT':5510,'VIEW_SCREENSHOT':5513}
us='\n/* ---- Atari GameStation Pro ---- */\n';lbl=us
for k,j in new.items():
    assert T[1][j+2]!='null',k
    if T[0][j]!='null': lbl+='MSG_HASH(\n   MENU_ENUM_LABEL_%s,\n   "%s"\n   )\n'%(k,esc(T[0][j]))
    else: print('no label:',k)
    if T[1][j+1]!='null': us+='MSG_HASH(\n   MENU_ENUM_SUBLABEL_%s,\n   "%s"\n   )\n'%(k,esc(T[1][j+1]))
    us+='MSG_HASH(\n   MENU_ENUM_LABEL_VALUE_%s,\n   "%s"\n   )\n'%(k,esc(T[1][j+2]))
us+='MSG_HASH(\n   MENU_ENUM_LABEL_VALUE_XMB_MENU_COLOR_THEME_TRUE_GREEN,\n   "True Green"\n   )\n'
for k,j in {'DEFERRED_DROPDOWN_BOX_LIST_PLAYLIST_ICON':2990,'DEFERRED_NETCFG_SETTINGS_LIST':3113,'DEFERRED_DATETIME_SETTINGS_LIST':3114}.items(): lbl+='MSG_HASH(\n   MENU_ENUM_LABEL_%s,\n   "%s"\n   )\n'%(k,T[0][j])
open(R+'intl/msg_hash_us.h','w',encoding='utf8').write(src.rstrip('\n')+'\n'+us)
p=R+'intl/msg_hash_lbl.h';s=open(p,encoding='utf8').read();open(p,'w',encoding='utf8').write(s.rstrip('\n')+'\n'+lbl)
p=R+'msg_hash.h';s=open(p).read()
def ins(after,txt):
    global s
    assert s.count(after)==1,(after,s.count(after));s=s.replace(after,after+txt)
def bef(b,txt):
    global s
    assert s.count(b)==1,(b,s.count(b));s=s.replace(b,txt+b)
ins('   MENU_ENUM_LABEL_VALUE_XMB_MENU_COLOR_THEME_GRAY_LIGHT,\n','   MENU_ENUM_LABEL_VALUE_XMB_MENU_COLOR_THEME_TRUE_GREEN,\n')
bef('   MENU_LABEL(CRT_SWITCH_RESOLUTION),\n',''.join('   MENU_LABEL(%s),\n'%k for k in list(new)[:26]))
bef('   MENU_ENUM_LABEL_DEFERRED_DROPDOWN_BOX_LIST_PLAYLIST_RIGHT_THUMBNAIL_MODE,\n','   MENU_ENUM_LABEL_DEFERRED_DROPDOWN_BOX_LIST_PLAYLIST_ICON,\n')
ins('   MENU_ENUM_LABEL_DEFERRED_NETWORK_SETTINGS_LIST,\n','   MENU_ENUM_LABEL_DEFERRED_NETCFG_SETTINGS_LIST,\n   MENU_ENUM_LABEL_DEFERRED_DATETIME_SETTINGS_LIST,\n')
bef('   MENU_LABEL(SHUTDOWN),\n','   MENU_LABEL(OD_COMMANDER),\n   MENU_LABEL(RUMBLE_TEST),\n')
ins('   MENU_ENUM_LABEL_VALUE_PLAYLIST_MANAGER_LABEL_DISPLAY_MODE,\n' if '   MENU_ENUM_LABEL_VALUE_PLAYLIST_MANAGER_LABEL_DISPLAY_MODE,\n' in s else '   MENU_LABEL(PLAYLIST_MANAGER_LABEL_DISPLAY_MODE),\n','   MENU_LABEL(PLAYLIST_MANAGER_ICON),\n')
ins('   MENU_LABEL(DELETE_ENTRY),\n','   MENU_LABEL(DELETE_SCREENSHOT),\n   MENU_LABEL(VIEW_SCREENSHOT),\n')
open(p,'w').write(s)
