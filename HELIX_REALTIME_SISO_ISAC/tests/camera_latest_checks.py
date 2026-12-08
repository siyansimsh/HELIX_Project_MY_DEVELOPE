"""Check the volatile V3 handoff, per-source IDs, durable evidence and fault behavior."""
import hashlib
import io
import json
import random
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

from PIL import Image
project = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(project/'src'), str(project.parent)]
from helix_isac.communication.camera import CameraIngress
from helix_isac.storage import checked, load


def image(color):
    data = io.BytesIO()
    Image.new('RGB', (160, 90), color).save(data, 'JPEG')
    return data.getvalue()


def run(root):
    cam = CameraIngress(root/'spool')
    ledger = root/'REPLACED.jsonl'
    cam.enable_latest(ledger)
    a, b = 'camera-source-a', 'camera-source-b'

    def send(source, number, content):
        cam.last_accept_ns = 0  # deterministic sequencing in place of waiting for the rate limiter
        return cam.submit(content, source_id=source, frame_id=number,
                          camera_unix_ns=number, camera_performance_ms=0)

    old = send(a, 1, image('blue'))
    data = io.BytesIO()
    noise = random.Random(17).randbytes(224*126*3)
    Image.frombytes('RGB', (224,126), noise).save(data, 'JPEG', quality=10)
    two_tb = data.getvalue()
    assert 2544 < len(two_tb) <= 5088
    latest = send(b, 1, two_tb)
    assert not list(cam.root.glob('*/*/FRAME.json'))
    captured = cam.claim_pending()
    send(a, 2, image('green'))
    # An incoming frame while the worker seals its claim cannot replace that claim.
    assert len(cam.pending) == 1 and captured['frame_id'] == latest['frame_id']
    persisted = load(cam.persist_claim(captured))
    assert checked(persisted['jpeg']).read_bytes() == two_tb
    assert len(persisted['transport_blocks']) == 2
    assert all(checked(pin).stat().st_size for pin in persisted['transport_blocks'])
    row, = [json.loads(line) for line in ledger.read_text().splitlines()]
    assert row['frame_id'] == old['frame_id'] and row['jpeg_sha256'] == hashlib.sha256(image('blue')).hexdigest()
    assert row['replaced_ns'] >= row['host_received_monotonic_ns'] and not (cam.root/a/f'{1:016d}').exists()
    assert cam.finish_latest()['frame_id'] == 3

    with patch.object(cam, '_record_replacement', side_effect=OSError('ledger write failure')):
        try: send(a, 3, image('black'))
        except OSError: pass
        else: raise AssertionError('ledger failure hidden')
    assert cam.accepted == 3 and cam.pending[0]['frame_id'] == 3
    with patch.object(cam.writer, 'write', side_effect=OSError('fsync failure')):
        try: cam.take_pending()
        except OSError: pass
        else: raise AssertionError('failed encoder claim returned a receipt')
    assert not list((cam.root/a).glob('*/FRAME.json'))
    ordinary = CameraIngress(root/'ordinary')
    ordinary.submit(image('red'), source_id=a, frame_id=1, camera_unix_ns=1, camera_performance_ms=0)
    assert (ordinary.root/a/f'{1:016d}'/'FRAME.json').is_file()
    assert ordinary.take_pending().is_file()


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as base:
        run(Path(base))
    print('PASS latest slot, source IDs, claim isolation, SHA and TB pins, write failures, eager compatibility')
