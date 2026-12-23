"""One composite graph of fractional residuals and the post-hoc linear difference."""
from common import *
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
def read(f):return list(csv.DictReader((out/(f+'.tsv')).open(),delimiter='\t'))
ink='#142f47';mid='#496079';light='#dce4eb';teal='#007b77';gold='#c3641a';purple='#6f55b4'
@lru_cache(None)
def font(n,b):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n,index=3)
def text(x,y,s,n=24,c=ink,a='mm',b=False):dr.text((x,y),str(s),font=font(n,b),fill=c,anchor=a)
def line(x,y,u,v,c=light,k=2):dr.line([x,y,u,v],fill=c,width=k)
im=Image.new('RGB',(2160,450),'white');dr=ImageDraw.Draw(im)
palette=[teal,gold,purple]
text(18,31,'離最近整數的距離  /  每柱寬 0.05',32,ink,'lm',True)
for j,(label,c) in enumerate(zip(['線纜','OTA','COMM'],palette)):
    x=655+170*j
    dr.rectangle((x,18,x+24,42),fill=c);text(x+36,30,label,24,c,'lm',True)
text(1240,30,'隨機 10%',24,mid,'lm')
line(1190,31,1226,31,mid,3)
data=read('clock_summary')
for j,m in enumerate([1,2,4,8]):
    x=91+j*342
    text(x+142,95,f'{m} 拍',27,ink,'mm',True)
    for v in [0,50,100]:
        y=356-v*2.2
        if j==0:text(x-12,y,str(v)+'%',22,mid,'rm')
        line(x,y,x+290,y)
    for k,name in enumerate(['cable','OTA','COMM']):
        row=next(a for a in data if a['series']==name and int(a['spacing'])==m)
        for i in range(10):
            v=int(row['h'+str(i)])/int(row['n'])
            left=x+i*29+2+k*8
            if v>0:dr.rectangle((left,356-220*v,left+6,356),fill=palette[k])
    for xx in range(x,x+289,14):line(xx,334,xx+7,334,mid,2)
    for t in [0,.25,.5]:text(x+t*580,380,t,22,mid)
text(735,424,'橫軸為候選格距的比例，縱軸為各組占比',23,mid)
line(1450,16,1450,430)
text(1490,31,'WALK − OFF  /  事後探索',31,ink,'lm',True)
p=[r for r in read('profiles') if r['subset']=='odd']
xy=np.array([[float(r['bin']),float(r['walk_minus_off'])] for r in p])
def X(x):return 1550+(x+2)*136
def Y(y):return 354-y*1e4*104
for v in [0,1,2]:
    line(X(-2),Y(v/1e4),X(2),Y(v/1e4));text(X(-2)-14,Y(v/1e4),v,22,mid,'rm')
for v in [-2,-1,0,1,2]:text(X(v),380,v,22,mid)
text(1520,91,'線性功率差 ×10⁴',22,mid,'lm')
dr.rectangle((X(.42),111,X(.52),354),fill='#f8d5a8')
line(X(0),118,X(0),354,mid,2)
dr.line([(X(x),Y(y)) for x,y in xy if abs(x)<=2],fill=teal,width=5)
x,y=xy[xy[:,1].argmax()]
dr.ellipse((X(x)-7,Y(y)-7,X(x)+7,Y(y)+7),fill=ink)
text(X(x)-7,Y(y)-24,'+0.240',24,teal,'rm',True)
text(X(.56),94,'0.42–0.52',24,gold,'lm',True)
text(1820,424,'相對直達路徑的延遲（格）',23,mid)
im.save(out/'summary.png')

