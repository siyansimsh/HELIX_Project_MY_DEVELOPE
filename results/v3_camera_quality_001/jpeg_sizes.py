from pathlib import Path
import io,json,hashlib
from PIL import Image,ImageOps,features
W=Path(__file__).resolve().parent
D=Path('/usr/local/MATLAB/R2025b/toolbox')
qs=[80,65,50,36,24,13,6,1]
files=[D/'images/imdata/lighthouse.png',D/'images/imdata/westconcordaerial.png',D/'matlab/matlab_images/png/peppers.png',D/'images/imdata/peacock.jpg']
caps=[('Q1',2544),('Q2',5088),('M1',5235),('Q4',10176),('M2',10470),('M4',20940)]
rows=[];sources=[]
for f in files:
 with Image.open(f) as im:
    im=im.convert('RGB');sources.append(dict(name=f.name,size=im.size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
    for res in [(160,90),(224,126),(320,180),(448,252)]:
        if im.width<res[0] or im.height<res[1]:continue
        a=ImageOps.fit(im,res,method=Image.LANCZOS)
        z={}
        for q in qs:
            b=io.BytesIO();a.save(b,format='JPEG',quality=q,subsampling=2,optimize=False,progressive=False)
            z[q]=len(b.getvalue())
        rows.append(dict(name=f.name,res=res,bytes_by_quality=z,highest_quality_fitting={m:next((q for q in qs if z[q]<=cap),None) for m,cap in caps}))
report=dict(pillow=Image.__version__,jpeg_codec=features.version_codec('jpg'),method='4 local reference photographs (not phone); center crop 16:9, Lanczos; libjpeg 4:2:0 standard table; search integer quality levels used by phone UI. Browser encoder sizes can differ.',sources=sources,rows=rows)
(W/'jpeg_sizes.json').write_text(json.dumps(report,indent=2))
for res,name in [((160,90),'Q1'),((224,126),'Q2'),((224,126),'M1'),((320,180),'Q4'),((320,180),'M2'),((448,252),'M4')]:
 print(name,res,[(i['name'],i['highest_quality_fitting'][name],i['bytes_by_quality'].get(65)) for i in rows if i['res']==res])
