"""Render only measured data, no graph smoothing. Use PIL to avoid external caches."""
import gate as g
from gate import sys,np,DIR,P,csv
import PIL
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
assert len(sys.argv)==2 and P(sys.argv[1]).name==sys.argv[1]
d=DIR/sys.argv[1]
def read(name):return list(csv.DictReader((d/name).open(),delimiter='\t'))
B=read('bursts.tsv');W=read('windows.tsv')
ink='#152c43';slate='#485f74';teal='#007e79';amber='#b75b20';grey='#dce4ec';blue='#315eaf'
@lru_cache(None)
def font(size,bold):
    path='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc'
    return ImageFont.truetype(path,size,index=3)
def canvas(w,h):
    global im,draw
    im=Image.new('RGB',(w,h),'white');draw=ImageDraw.Draw(im)
def label(x,y,t,n=22,c=ink,align='mm',bold=False):
    draw.text((x,y),str(t),font=font(n,bold),fill=c,anchor=align)
def line(a,b,c=grey,w=2):draw.line([a,b],c,width=w)
def circle(x,y,r,c):draw.ellipse((x-r,y-r,x+r,y+r),fill=c)
def save(name):im.save(d/name)
def gradient(v):
    colors=np.array([[13,23,57],[36,61,120],[31,112,150],[30,163,158],[123,205,150],[232,226,104],[255,170,62],[255,94,54]])
    r=np.clip((v+72)/32,0,1)*7
    return tuple(int(np.interp(r,np.arange(8),a)) for a in colors.T)
rd=np.load(d/'rd.npz')
names=['OFF','WALK','OFF_r3']
def maps(part,name):
    canvas(1840,1350)
    label(68,55,'直達峰對齊後的非零 Doppler',42,ink,'lm',True)
    label(68,115,('奇數窗留出評估   /   32 點，隔窗取樣' if part=='odd' else '全 64 窗對照   /   含估計原點的偶數窗')+'      ·      只畫中央 ±12 格及 ±8 個 Doppler 格      ·      灰帶為 0 Hz',25,slate,'lm')
    label(155,188,'Hz',23,slate)
    for j,(s,count) in enumerate(zip(names,[113,116,116])):
        x=196+542*j
        label(x+249,184,f'{s}     n = {count}',28,ink,'mm',True)
        for i,m in enumerate(['integer','fractional']):
            z=rd[s+'_'+part+'_'+m]
            y=222+i*475
            if j==0:
                label(53,y+190,['整數','小數'][i],26,teal,'mm',True)
                label(53,y+224,'對齊',21,slate)
            for u in range(-8,9):
                yy=y+(8-u)*24
                for k in range(-12,13):
                    xx=x+(k+12)*20
                    fill=gradient(10*np.log10(z[len(z)//2+u,12+k])) if u else '#e6edf1'
                    draw.rectangle((xx,yy,xx+19,yy+23),fill=fill)
                if j==0 and u%2==0:label(x-12,yy+11,f'{u*31.0237849:.0f}',20,slate,'rm')
            for k in [-10,-5,0,5,10]:
                xx=x+(k+12)*20+10
                line((xx,y+408),(xx,y+415),ink)
                label(xx,y+431,f'{k*2.871575:.1f}' if k else '0',20,ink)
            draw.polygon([(x+242,y-10),(x+258,y-10),(x+250,y-1)],fill=teal)
    label(1000,1180,'相對直達路徑的等效單站距離  cΔτ/2  (m)',26,ink,'mm',True)
    label(197,1245,'共同色階    dBc',24,ink,'lm',True)
    for i in range(1057):line((482+i,1230),(482+i,1261),gradient(-72+32*i/1056),1)
    for k in range(9):label(482+132*k,1286,str(-72+4*k),21,slate)
    save(name)
maps('odd','rd_odd.png');maps('full','rd_full.png')
canvas(1730,1170)
label(66,58,'原點在 burst 之間移動，窗內偏移較小',41,ink,'lm',True)
label(66,122,'每個點為一個 burst 的小數峰位，依場內序號排列。相鄰場次分開計算。',25,slate,'lm')
for j,(name,color) in enumerate(zip(names,[blue,amber,teal])):
    a=[float(r['peak_f']) for r in B if r['group']==name]
    x=112+j*546
    label(x+222,198,name,29,color,'mm',True)
    for k in range(0,11,2):
        y=530-28*k;line((x,y),(x+447,y))
        if j==0:label(x-15,y,k,20,slate,'rm')
    for k in [1,30,60,90,120]:label(x+(k-1)*447/119,555,k,20,slate)
    for i,v in enumerate(a):circle(x+i*447/119,530-28*v,4,color)
label(58,200,'格',22,slate)
label(870,594,'burst 序號',21,slate)
line((65,636),(1660,636))
label(66,702,'OTA 奇數窗的絕對殘差累積分布',32,ink,'lm',True)
for v in [0,.25,.5,.75,1]:
    y=1028-v*255;line((145,y),(1190,y));label(122,y,f'{100*v:.0f}%',20,slate,'rm')
for k,t in enumerate(['0.00001','0.0001','0.001','0.01','0.1','1','10']):
    x=145+k*1045/6;line((x,773),(x,1028));label(x,1056,t,21,slate)
for j,(field,c,t) in enumerate([('raw',slate,'未對齊'),('integer',amber,'整數對齊'),('fractional',teal,'小數對齊')]):
    a=sorted(abs(float(r[field])) for r in W if r['group'] in names and r['split']=='odd')
    xx=145+np.clip(np.log10(a)+5,0,6)*1045/6
    yy=1028-255*np.arange(1,len(a)+1)/len(a)
    draw.line(list(zip(xx,yy)),fill=c,width=4)
    y=811+j*78
    line((1265,y),(1314,y),c,6);label(1330,y,t,25,c,'lm',True)
    label(1330,y+31,f'中位數  {np.median(a):.6f} 格',20,slate,'lm')
label(667,1110,'絕對殘差（格，對數軸）   ·   n = 11,507',23,ink)
save('origin.png')
print('figures saved',PIL.__version__)

