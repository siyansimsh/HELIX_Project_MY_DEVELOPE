"""Opt-in timing probe for the localhost V3 benchmark, enabled through PYTHONPATH."""
import sys
from pathlib import Path


def install(namespace):
    import atexit
    from collections import defaultdict
    from functools import wraps
    import hashlib
    import json
    import threading
    import time
    from helix_isac import storage
    from helix_isac.communication.camera import CameraIngress
    from helix_isac.durable_payloads import PayloadWriter

    now = time.monotonic_ns
    context = threading.local()
    rows = []
    root = Path(sys.argv[1]).resolve()

    def timed(owner, name, label):
        original = getattr(owner, name)
        @wraps(original)
        def measured(*args, **kwargs):
            totals = getattr(context, 'totals', None)
            if totals is None:
                return original(*args, **kwargs)
            start = now()
            try:
                return original(*args, **kwargs)
            finally:
                totals[label] += now() - start
                totals[label + '_calls'] += 1
        setattr(owner, name, measured)

    timed(namespace['Retention'], 'admit', 'disk_admit')
    timed(namespace['Retention'], 'retire', 'payload_retire')
    timed(PayloadWriter, 'write', 'payload_write')
    timed(storage, 'sha256', 'file_hash_and_read')
    timed(hashlib, 'sha256', 'sha_constructor')
    import helix_isac.communication.camera as camera
    timed(camera, 'atomic_json', 'frame_receipt_write')
    timed(CameraIngress, 'submit', 'inner_submit')
    if hasattr(CameraIngress, '_record_replacement'):
        timed(CameraIngress, '_record_replacement', 'replacement_ledger')

    def outer(name):
        cls = namespace['Camera']
        original = getattr(cls, name)
        @wraps(original)
        def measured(self, *args, **kwargs):
            begin = now()
            totals = context.totals = defaultdict(int)
            try:
                result = original(self, *args, **kwargs)
                if not result:
                    return result
                fid = result.get('frame_id') if isinstance(result, dict) else storage.load(result)['frame_id']
                rows.append(dict(operation=name, wire_id=fid, start_ns=begin, end_ns=now(), **totals))
                return result
            finally:
                context.totals = None
        setattr(cls, name, measured)

    outer('submit')
    outer('take_pending')
    def save():
        if root.is_dir():
            (root/'INGRESS_PROFILE.json').write_text(json.dumps(rows)+'\n')
    atexit.register(save)


def boot(frame, event, arg):
    if event == 'call' and frame.f_code.co_name == 'run' and frame.f_globals.get('__name__')=='__main__':
        sys.setprofile(None)
        install(frame.f_globals)


if sys.argv[0].endswith('/demo_prep_003/demo.py') and '--boot-dir' not in sys.argv:
    sys.setprofile(boot)
