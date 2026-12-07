"""Real HTTP ingress + localhost radio + MATLAB with exact file take handshakes."""
from pathlib import Path
import subprocess
import sys
import time
from controller import HERE, v2
from producer import send
from validate import verify

def test(root):
    images=sorted((HERE.parent/'demo_prep_002/mixed30_final/fixtures').glob('*.jpg'))[:3]
    proc=subprocess.Popen([sys.executable,'-B',HERE/'demo.py',root,'--cycles','3','--max-seconds','120','--camera-wait','60'],
                          stdout=(root.parent/'controller.log').open('x'),stderr=subprocess.STDOUT)
    try:
        count=send(root,images,True,.055)
        assert proc.wait(timeout=180)==0
    finally:
        if proc.poll() is None:
            (root/'STOP_REQUEST.json').touch();proc.wait(timeout=60)
    assert count==3
    proof=verify(root)
    assert proof['jpeg']==proof['maps']==3
    r=v2.load(root/'ingress/RECEIPT.json')
    ready=v2.load(root/'CAMERA_READY.json')
    taken=[v2.load(p) for p in sorted((root/'taken').glob('*.json'))]
    assert [v2.descriptor(p)['sha256'] for p in images]==[t['jpeg_sha256'] for t in taken]
    assert all(ready['issued_ns']<=t['taken_ns']<ready['deadline_ns'] for t in taken)
    frames=[v2.load(p) for p in sorted((root/'ingress').rglob('FRAME.json')) if 'tdm-file-producer' in p.parts]
    assert len(frames)==3 and not list((root/'ingress').rglob('tdm-file-preview/FRAME.json'))
    assert all(ready['issued_ns']<=f['host_received_monotonic_ns']<=t['taken_ns'] for f,t in zip(frames,taken))
    assert all(taken[i]['taken_ns']<=frames[i+1]['host_received_monotonic_ns'] for i in range(2))
    return dict(count=count,ready=ready,sequence=taken,verification=proof,
                formal_submission_ns=[f['host_received_monotonic_ns'] for f in frames],
                preview_queued=False,ingress_receipt=v2.descriptor(root/'ingress/RECEIPT.json'))

if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    root.parent.mkdir(exist_ok=False,parents=True)
    v2.atomic_json(root.parent/'VERIFIED.json',test(root))
