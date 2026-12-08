from pathlib import Path
import sys,io,json,hashlib
from PIL import Image
R=Path('/home/lab609/HELIX_Project_My_Develope')
sys.path.insert(0,str(R))
from tools.helix_isac_demo.framing import FrameAssembler, pack_frame_tbs, validated_fragment_payload, HEADER_SIZE
from scripts import helix_p0_protocol as p0
W=Path(__file__).resolve().parent
im=Image.new('RGB',(160,90),(60,90,120));b=io.BytesIO();im.save(b,format='JPEG',quality=65);tiny=b.getvalue()
rows=[]
for tb in (2688,5379):
 cap=p0.payload_capacity_for(tb)-HEADER_SIZE
 for size in (cap,cap+1,2*cap,2*cap+1,4*cap):
    n=size-len(tiny);assert 4<=n<65536
    jpeg=tiny[:2]+b'\xff\xfe'+(n-2).to_bytes(2,'big')+bytes(n-4)+tiny[2:]
    assert len(jpeg)==size;Image.open(io.BytesIO(jpeg)).load()
    blocks=pack_frame_tbs(10001,20,jpeg,tb_size=tb); assert len(blocks)==(size+cap-1)//cap and all(len(q)==tb for q in blocks)
    a=FrameAssembler(payload_capacity=p0.payload_capacity_for(tb))
    ff=None
    for i,block in enumerate(reversed(blocks)):
        ff=a.ingest(validated_fragment_payload(block,tb_size=tb),now_ns=i+1)
        assert (ff is not None)==(i+1==len(blocks))
    assert ff.jpeg==jpeg
    rows.append(dict(tb=tb,cap=cap,jpeg_bytes=size,chunks=len(blocks),jpeg_sha256=hashlib.sha256(jpeg).hexdigest(),reverse_order_reassembled_exact=True))
(W/'framing.json').write_text(json.dumps(rows,indent=2))
print([(r['jpeg_bytes'],r['chunks']) for r in rows])
