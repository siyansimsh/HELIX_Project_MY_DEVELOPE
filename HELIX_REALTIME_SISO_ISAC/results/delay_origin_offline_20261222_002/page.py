"""Typeset the same short Markdown report on one A4 page for print inspection."""
from common import *
import re
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
@lru_cache(None)
def font(n,bold=False):
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc',n,index=3)
def clean(t):
    return re.sub(r'\[([^\]]+)\]\([^)]*\)',r'\1',t.replace('**','')).strip()
W,H=2100,2970
l=124;right=W-l
ink='#142f47';lead='#007572';mid='#436078'
def drawpage(n):
    im=Image.new('RGB',(W,H),'white')
    dr=ImageDraw.Draw(im)
    y=98;intro=True
    def text(x,y,v,h=n,c=ink,b=False,a='lm'):
        dr.text((x,y),v,font=font(h,b),fill=c,anchor=a)
    table=0;row=0
    for t in (D/'REPORT.md').read_text().splitlines():
        if not t:continue
        if t.startswith('# '):
            text(l,y+28,t[2:],67,ink,True)
            y+=105
            dr.line((l,y,right,y),lead,6)
            y+=36
        elif t.startswith('## '):
            y+=22;intro=False
            text(l,y+27,t[3:],48,lead,True)
            y+=78;row=0;table+=1
        elif t.startswith('!['):
            a=Image.open(out/'summary.png')
            h=round((right-l)*a.height/a.width)
            im.paste(a.resize((right-l,h),Image.LANCZOS),(l,y));y+=h+21
        elif t.startswith('|'):
            if t.startswith('|---'):continue
            headers=clean(t).strip('|').split('|')
            widths=[.055,.23625,.23625,.23625,.23625] if table==1 else [.18,.12,.35,.35]
            dy=n+26
            dr.rectangle((l,y,right,y+dy-1),fill=ink if row==0 else ('#f0f5f6' if row%2 else '#fafbfc'))
            x=l
            for f,w in zip(headers,widths):
                span=(right-l)*w
                h=n-2
                while dr.textlength(f,font=font(h,row==0))>span-16:h-=1
                text(x+span/2,y+dy/2-1,f,h,'white' if not row else ink,row==0,'mm')
                x+=span
            row+=1;y+=dy
            if row==(5 if table==1 else 4):y+=24
        else:
            s=clean(t)
            f=font(n,intro)
            tokens=re.findall(r'[A-Za-z0-9.−/_+%–,±]+|.',s)
            line=''
            for token in tokens+['\n']:
                if token=='\n' or (dr.textlength(line+token,font=f)>right-l-19 and token not in '。，、）]'):
                    text(l,y+n//2+3,line,n,ink,intro);y+=int(n*1.42)
                    line=''
                line+=token if line else token.lstrip()
            y+=13
    dr.line((l,H-105,right,H-105),'#b1c7cf',3)
    text(l,H-64,'HELIX     /     DELAY ORIGIN     002                                         來源與重跑連結見 REPORT.md',29,mid)
    text(right,H-64,'01   /   01',29,mid,True,'rm')
    return im,y
for size in range(37,27,-1):
    im,y=drawpage(size)
    if y<H-123:break
assert y<H-123
print('body',size,'end',y,'of',H)
loc=D if out.name=='analysis' else out
im.save(loc/'REPORT.pdf',resolution=254.0,quality=94)

