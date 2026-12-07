"""Seal one verified MATLAB rolling generation before advertising the COMM event."""
import hashlib
import io
import os
from pathlib import Path
import zipfile
from controller import atomic_bytes, checked, descriptor, load


def seal(decoder,index,root):
    slot=index%decoder.slot_count
    state=decoder.slot_state[slot]
    commit=checked(state['commit'])
    record=load(commit)
    if record['ordinal']!=index or record['done_sha256']!=state['done']['sha256']:
        raise ValueError('decoder commit generation')
    ack=decoder.ack_path(index)
    acknowledgement=load(ack)
    if acknowledgement['commit']!=state['commit'] or acknowledgement['request_sha256']!=state['request']['sha256']:
        raise ValueError('decoder ACK identity')
    payloads={**record['payload_inventory'],'COMMIT.json':state['commit'],
              'ACK.json':descriptor(ack),'REQUEST.json':state['request']}
    data=io.BytesIO()
    with zipfile.ZipFile(data,'w',compression=zipfile.ZIP_STORED) as archive:
        for name,pin in payloads.items():
            path=Path(pin['path'])
            if name!='REQUEST.json' and path!=decoder.slot_root(index)/name:
                raise ValueError('unexpected decoder archive path')
            content=path.read_bytes()
            if len(content)!=pin['size_bytes'] or hashlib.sha256(content).hexdigest()!=pin['sha256']:
                raise ValueError('decoder payload changed: '+name)
            archive.writestr(name,content)
    if not root.exists():
        root.mkdir()
        fd=os.open(root.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
    out=root/f'{index:04d}.zip'
    atomic_bytes(out,data.getvalue())
    return descriptor(out)
