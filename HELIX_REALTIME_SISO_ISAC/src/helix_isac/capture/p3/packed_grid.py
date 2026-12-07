"""Durable IQ container reader, legacy export, and replay import."""
from contextlib import contextmanager
import os
import hashlib
import json
from pathlib import Path
import tempfile

SIZE=97440
def read(path):return json.loads(path.read_bytes())
def digest(data):return hashlib.sha256(data).hexdigest()
def pin(path):
    data=path.read_bytes()
    return dict(path=str(path.resolve()),size_bytes=len(data),sha256=digest(data))
def verified(path,desc):
    data=path.read_bytes()
    if path.is_symlink() or len(data)!=int(desc['size_bytes']) or digest(data)!=desc['sha256']:
        raise ValueError(f'identity mismatch: {path}')
    return data

class Packed:
    def __init__(self,folder,*,receipt_path=None):
        self.folder=folder
        source=receipt_path if receipt_path is not None else folder/'BURST.json'
        if receipt_path is None and not source.exists():source=folder/'P3_SESSION_RECEIPT.json'
        if receipt_path is not None and (source.parent.resolve()!=folder.resolve() or
                source.name not in ('BURST.json','CAPTURE.ready.json') or source.is_symlink()):
            raise ValueError('invalid capture receipt path')
        self.source=source
        receipt=read(source)
        if source.name=='CAPTURE.ready.json' and (receipt.get('role')!='COMM' or
                receipt.get('comm_persistence')!='P3_COMM_GROUP_V1'):
            raise ValueError('invalid staged COMM capture')
        index=json.loads(verified(folder/'Grid.index.json',receipt['grid_index']))
        if index['schema']!='P3_IQ_PACK_V1':raise ValueError('unknown grid index')
        self.payload=verified(folder/'raw/iq.bin',index['container'])
        self.rows=index['rows']
        if len(self.rows)!=int(receipt['drain_received']) or len(self.payload)!=SIZE*len(self.rows):
            raise ValueError('IQ pack count or length')
        for i,row in enumerate(self.rows):
            raw=row['raw']
            if int(row['ordinal'])!=i or int(raw['offset'])!=i*SIZE or int(raw['size_bytes'])!=SIZE or digest(self.window(i))!=raw['sha256']:
                raise ValueError(f'IQ pack entry {i}')

    def window(self,i):
        if not 0<=i<len(self.rows):raise IndexError(i)
        return self.payload[i*SIZE:(i+1)*SIZE]

    def export(self,target,*,engine=False):
        target.mkdir(parents=True,exist_ok=True)
        rawdir=target/('engine/raw' if engine else 'raw');rawdir.mkdir(parents=True,exist_ok=False)
        (target/self.source.name).write_bytes(self.source.read_bytes())
        for i,entry in enumerate(self.rows):
            path=rawdir/f'Packet_{i}.bin'
            path.write_bytes(self.window(i))
            row=dict(entry,raw=dict(path=str(path.resolve()),size_bytes=SIZE,sha256=entry['raw']['sha256']))
            (target/f'Grid_{i}.json').write_text(json.dumps(row))
        return target

@contextmanager
def legacy_view(folder):
    if not (folder/'Grid.index.json').exists():
        yield folder
        return
    # Export legacy file names for unmodified scientific readers on a RAM filesystem where available.
    shm=Path('/dev/shm')
    size=(folder/'raw/iq.bin').stat().st_size
    free=os.statvfs(shm) if shm.is_dir() else None
    ram=free and os.access(shm,os.W_OK) and free.f_bavail*free.f_frsize>size+1024*1024
    with tempfile.TemporaryDirectory(prefix='tdm-grid-',dir=shm if ram else None) as tmp:
        yield Packed(folder).export(Path(tmp))

def import_legacy(folder,target):
    """Offline format conversion for equivalence tests only; preserve original receipt identity separately."""
    src=folder/'BURST.json'
    if not src.exists():src=folder/'P3_SESSION_RECEIPT.json'
    receipt=read(src)
    (target/'raw').mkdir(parents=True,exist_ok=False)
    container=target/'raw/iq.bin';rows=[]
    with container.open('xb') as f:
        for i in range(int(receipt['drain_received'])):
            row=read(folder/f'Grid_{i}.json')
            data=verified(Path(row['raw']['path']),row['raw'])
            row['raw']=dict(offset=f.tell(),size_bytes=len(data),sha256=digest(data))
            rows.append(row);f.write(data)
    idx=target/'Grid.index.json'
    idx.write_text(json.dumps(dict(schema='P3_IQ_PACK_V1',container=pin(container),rows=rows)))
    (target/src.name).write_text(json.dumps(dict(receipt,grid_index=pin(idx))))


def cached_window(pack,ordinal,cache):
    # Legacy MATLAB needs a file. Only its selected window gets a reconstructible cache.
    cache.mkdir(parents=True,exist_ok=True)
    row=pack.rows[ordinal]
    target=cache/(row['raw']['sha256']+'.bin')
    pin=dict(path=str(target),size_bytes=SIZE,sha256=row['raw']['sha256'])
    if not target.exists():
        with tempfile.NamedTemporaryFile(dir=cache,delete=False) as f:
            tmp=Path(f.name)
            try:
                f.write(pack.window(ordinal));f.flush()
                try:os.link(tmp,target)
                except FileExistsError:pass
            finally:tmp.unlink(missing_ok=True)
    from ...storage import checked
    checked(pin,root=cache,size=SIZE)
    return pin

def bind(config,index,cache=None):
    from ...communication.decoder_core import DecodeSource
    from ...communication.encoded import job_transactions
    from ...communication.encoder_session import validate_encoded_job
    from ..contracts import P3_SESSION
    from ...storage import checked, descriptor, load
    root=config.parent
    if cache is None:cache=root/'decoder/w1_cache'
    settings=load(config)
    entry_file=root/'decode_inputs'/f'{index:04d}.json'
    entry=load(entry_file);number=entry['burst']
    folder=root/'p3_run'/f'Burst_{number}'
    receipt=checked(entry['receipt'],root=folder)
    r=load(receipt);cfg=root/'P3_SESSION_CONFIG.json'
    job_path=root/f'JOB_{number}.json';job=load(job_path)
    native_path=folder/'BURST.json'
    if (settings.get('comm_persistence')=='P3_COMM_GROUP_V1' and
            r.get('comm_persistence')=='P3_COMM_GROUP_V1' and receipt==folder/'CAPTURE.ready.json'):
        # The private worker input is retained under this name. A published receipt
        # is a second link to the same immutable inode.
        if native_path.exists() and not native_path.samefile(receipt):
            raise ValueError('COMM publication differs from worker input')
        native_path=folder/'CAPTURE.ready.json'
    if (receipt!=native_path or descriptor(job_path)!=dict(r['job'],size_bytes=int(r['job']['size_bytes']))
            or r['schema']!='P3_TDM_BURST_V2' or int(r['burst'])!=number or job['index']!=number
            or r['run_id']!=load(cfg)['run_id'] or r['run_id']!=settings['run_id'] or r['mode']!=settings['mode']
            or r['config_sha256']!=descriptor(cfg)['sha256'] or job['config_sha256']!=r['config_sha256']
            or r['role']!=job['role'] or r['role']!='COMM' or r['status']!='COMPLETE'
            or any(int(r[key])!=2 for key in ('replay_copies','drain_sent','drain_received'))
            or int(r['done32_after'])-int(r['done32_before'])!=2):
        raise ValueError('camera burst source identity')
    tx=job_transactions(validate_encoded_job(checked(job['encoded'],root=root))['job'])[job['chunk']]
    pack=Packed(folder,receipt_path=receipt)
    for row in pack.rows:
        if (row['capture']['complete']!='true' or int(row['stamp']['lost'])
                or dict(row['tx_waveform'],size_bytes=int(row['tx_waveform']['size_bytes']))!=tx['tx_waveform']
                or job['waveform']!=tx['tx_waveform']):
            raise ValueError('camera grid/capture identity')
    if (int(pack.rows[1]['stamp']['seq'])-int(pack.rows[0]['stamp']['seq']))%2**32!=1:
        raise ValueError('camera stamp sequence')
    raw=cached_window(pack,1,cache)
    return DecodeSource(f"{r['run_id']}_B{number}_G1",P3_SESSION,raw,tx['expected_tb']['sha256'],
                        tx['frame']['jpeg'],tx['frame']['frame_id'],tx['chunk_index']),dict(
        tdm_decode_index=index,tdm_input=descriptor(entry_file),upstream_grid_receipt=descriptor(folder/'Grid.index.json'),
        grid_ordinal=1)
