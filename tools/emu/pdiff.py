import sys
from PIL import Image,ImageChops
d='/home/claude/fw/aroot/tmp/ra/'
tiles=[]
for n in sys.argv[1:]:
    a=Image.open(d+'old_%s.ppm'%n);b=Image.open(d+'new_%s.ppm'%n);x=ImageChops.difference(a,b).convert('L')
    h=x.histogram();print(n,'changed pixels',sum(h[1:]),'max diff',max(i for i,v in enumerate(h) if v),'bbox',x.getbbox());tiles+=[a.resize((640,360)),b.resize((640,360))]
o=Image.new('RGB',(1280,360*(len(tiles)//2)))
for i,t in enumerate(tiles): o.paste(t,((i%2)*640,(i//2)*360))
o.save('/home/claude/fw/vis.png')
