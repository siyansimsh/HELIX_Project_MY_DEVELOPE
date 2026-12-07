"""Project classic pcap file bytes for snaplen 128 without capturing any traffic."""
import json
from pathlib import Path
import struct

root=Path(__file__).resolve().parent
source=Path('../p3_lab_20261207_P3PDUA_boot1/session.pcap')
with (root/source).open('rb') as stream:
    assert stream.read(24)[:4]==bytes.fromhex('d4c3b2a1')
    frames=0
    original=short=24
    while header:=stream.read(16):
        _,_,cap,wire=struct.unpack('<IIII',header)
        assert cap<=wire
        original+=16+cap
        short+=16+min(cap,128)
        stream.seek(cap,1);frames+=1
    assert stream.tell()==(root/source).stat().st_size
result=dict(source=str(source),original_bytes=original,header_only_bytes=short,snaplen=128,
            frames=frames,reduction_fraction=1-short/original)
(root/'SNAPLEN.json').write_text(json.dumps(result,indent=2)+'\n')
