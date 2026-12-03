"""Compare complete archived TX vectors, freshly elaborated kernel and simulation inputs."""
from pathlib import Path
import hashlib
import json
import re
import sys

HERE=Path(__file__).resolve().parents[3]
out=Path(sys.argv[1])
result=[]
for n in (16,64):
    parent=HERE/f'results/p3pdu_tx{n}_001'
    fresh=out/f'tx{n}_host'
    def work(run):
        text=(run/'run.log').read_text()
        m=re.search(r'-testplusarg QUALIFY=(\d+).*?-tclbatch \{(.*?)/run.tcl\}',text)
        assert int(m[1])==n
        return Path(m[2])
    before,after=work(parent),work(fresh)
    equal={}
    auxiliary={}
    for name in ['grid.hex','run.tcl','FIR_UPSAMPLE_X8.mif']+[
            'xsim.dir/p3p_replay/'+k for k in ('xsimk','xsim.mem','xsim.reloc','xsim.rtti','xsim.svtype','xsim.type')]:
        a=(before/name).read_bytes()
        b=(after/name).read_bytes()
        if a==b:
            equal[name]=hashlib.sha256(a).hexdigest()
        elif Path(name).name in ('xsim.mem','xsim.rtti','xsim.type'):
            auxiliary[name]=dict(parent=hashlib.sha256(a).hexdigest(),fresh=hashlib.sha256(b).hexdigest())
        else:
            raise ValueError(name)
    parent_receipt=json.loads((parent/'RECEIPT.json').read_text())
    assert parent_receipt['status']=='PASS' and parent_receipt['dac_words']==n*123776
    ref=HERE/'results/p3pdu_golden_001/dac_reference.bin'
    golden=ref.read_bytes()
    size=123776*8
    with (before/'dac.hex').open() as f:
        for i in range(n):
            raw=bytes.fromhex(''.join(f.readline().strip() for _ in range(123776)))
            k=min(i,2)
            assert raw==golden[k*size:(k+1)*size]
            assert hashlib.sha256(raw).hexdigest()==parent_receipt['dac_frame_sha256'][i]
        assert not f.read(1)
    # Output may still be growing. Compare only complete fresh lines.
    with (before/'dac.hex').open('rb') as f, (after/'dac.hex').open('rb') as g:
        chunk=g.read()
        boundary=chunk.rfind(b'\n')+1
        assert boundary and f.read(boundary)==chunk[:boundary]
    result.append(dict(n=n,status='ARCHIVED_FULL_VECTOR_AND_FRESH_PREFIX_CHECKED',equal_sha256=equal,
             nonidentical_snapshot_metadata=auxiliary,
             archived_words_compared=n*123776,fresh_prefix_words=chunk[:boundary].count(b'\n'),
             archived_receipt=str(parent/'RECEIPT.json'),fresh_run_dir=str(fresh)))
(out/'TX_IDENTITY.json').write_text(json.dumps(result,indent=2)+'\n')
