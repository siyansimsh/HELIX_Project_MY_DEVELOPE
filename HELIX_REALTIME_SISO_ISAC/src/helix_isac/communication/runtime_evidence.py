"""Bounded proof export for rolling jobs inside the existing <=12-grid runtime.

Original IPC bytes are archived without rewriting their old slot paths. Only
explicitly rebased raw/TB/DMRS/JPEG products become replay inputs. Large channel
MAT files remain subject to hot-slot retention.
"""
from copy import deepcopy
from pathlib import Path
from ..capture.runtime import validate_session,validate_grid
from ..storage import PROJECT,atomic_json,checked,descriptor,load,json_bytes
from ..durable_payloads import PayloadWriter


class RuntimeEvidence:
    def __init__(self,root,session_pin,config_pin):
        self.root=Path(root);self.session_pin=session_pin;self.config_pin=config_pin
        self.session=validate_session(checked(session_pin));self.limit=self.session['max_grids']
        self.pins=[];self.entries=[];self.rows=[];self.bytes=0
        (self.root/'observations').mkdir(exist_ok=False)

    def job_root(self,index):return self.root/f'observations/JOB_{index:03d}'

    def capture(self,index,slot,entry,row,request,controller_events):
        if index!=len(self.pins) or not 0<=index<self.limit:raise ValueError('compact observation order/budget rejected')
        base=self.job_root(index);done_pin=descriptor(slot/'DONE.json');done=load(checked(done_pin))
        origins=dict(request=request,job=descriptor(slot/'JOB.json'),done=done_pin,ack=descriptor(slot/'ACK.json'),
            commit=descriptor(slot/'COMMIT.json'),owner=descriptor(slot/'SLOT_OWNER.json'),events=done['events'],
            dmrs_export=done['dmrs_export'],backend_summary=done['backend_summary'])
        content={f'original/{name}.json':checked(pin).read_bytes() for name,pin in origins.items()}
        content.update({'archive/raw/Packet_0.bin':checked(entry['raw'],size=97440).read_bytes(),
            'archive/manifest.json':checked(entry['archive_manifest']).read_bytes(),
            'analysis/summary.json':checked(entry['analysis_summary']).read_bytes(),
            'analysis/dmrs/Packet_0_dmrs.mat':checked(entry['dmrs']).read_bytes()})
        packet=load(checked(done['backend_summary']))['packets'][0]
        if packet.get('decoded_tb'):
            pin=packet['decoded_tb'];content['analysis/decoded_tbs/Attempt_0.tb']=checked(pin,Path(done['backend_summary']['path']).parent,size=2688).read_bytes()
        if entry.get('jpeg'):content['frame.jpg']=checked(entry['jpeg']).read_bytes()
        dmrs=deepcopy(load(checked(done['dmrs_export'])));dmrs['rows'][0]['product']=str(base/'analysis/dmrs/Packet_0_dmrs.mat')
        content['analysis/DMRS_EXPORT.json']=json_bytes(dmrs)
        size=sum(map(len,content.values()))
        if size>448*1024:raise ValueError('compact product byte budget exceeded')
        writer=PayloadWriter(base,anchor=PROJECT/'results');writer.write([(base/name,data) for name,data in content.items()])
        files={name:descriptor(base/name) for name in content}
        rebased=deepcopy(entry)
        for key,name in [('raw','archive/raw/Packet_0.bin'),('archive_manifest','archive/manifest.json'),
            ('analysis_summary','analysis/summary.json'),('dmrs','analysis/dmrs/Packet_0_dmrs.mat'),('dmrs_export','analysis/DMRS_EXPORT.json')]:rebased[key]=files[name]
        if entry.get('jpeg'):rebased['jpeg']=files['frame.jpg']
        witness=dict(schema='HELIX_ROLLING_COMPACT_OBSERVATION_V1',decode_root=str(self.root),ordinal=index,
            runtime_session=self.session_pin,worker_config=self.config_pin,source_entry=entry,entry=rebased,result=row,
            originals={name:dict(observed=pin,copy=files[f'original/{name}.json']) for name,pin in origins.items()},
            files=files,controller_events=controller_events,
            retention=dict(raw_tb_dmrs_jpeg='RETAINED_FOR_THIS_FINITE_CAPTURE',channel_mat='HOT_SLOT_ONLY_NOT_EXPORTED'),
            hardware_accessed=False,rf_operations=0)
        size+=len(json_bytes(witness))
        if size+16384>512*1024:raise ValueError('compact proof leaves insufficient bounded release capacity')
        atomic_json(base/'WITNESS.json',witness);validate_witness(base/'WITNESS.json',self.root)
        self.pins.append(descriptor(base/'WITNESS.json'));self.entries.append(rebased);self.rows.append(dict(row));self.bytes+=size

    def ack_pin(self,index):
        if not 0<=index<len(self.pins):raise ValueError('credit requires an exported observation')
        return load(checked(self.pins[index]))['originals']['ack']['copy']

    def release(self,index,pin):
        base=self.job_root(index)
        if not (base/'WITNESS.json').exists():raise ValueError('release preceded compact proof')
        writer=PayloadWriter(base,anchor=PROJECT/'results');writer.write([(base/'CONSUMED.json',checked(pin).read_bytes())])
        atomic_json(base/'RELEASE.json',dict(ordinal=index,observed=pin,copy=descriptor(base/'CONSUMED.json')))
        self.bytes+=(base/'CONSUMED.json').stat().st_size+(base/'RELEASE.json').stat().st_size
        if sum(p.stat().st_size for p in base.rglob('*') if p.is_file())>512*1024:raise ValueError('compact released observation exceeds byte budget')

    def reconcile(self,capture_path,rows):
        from ..capture.native import validate_input
        if capture_path is None:raise ValueError('rolling runtime END requires reconciled native capture')
        capture=validate_input(Path(capture_path))
        if capture['source_documents'].get('runtime_session')!=self.session_pin or len(capture['inputs'])!=len(self.pins) or list(rows)!=self.rows:
            raise ValueError('rolling final capture/observations belong to a different batch/count')
        run=Path(capture['source_documents']['native_config']['path']).parent
        for index,row in enumerate(rows):
            credit=load(run/f'CREDIT_{index}.json')
            if credit.get('decode_job_id')!=row['decode_job_id'] or credit.get('raw_sha256')!=row['raw_sha256'] or credit.get('decoder_ack')!=self.ack_pin(index):
                raise ValueError('rolling credit does not bind archived actual ACK')
        return capture

    def finalize(self,capture_path,session):
        self.reconcile(capture_path,session.rows)
        releases=[descriptor(self.job_root(i)/'RELEASE.json') for i in range(len(self.pins))]
        index=dict(schema='HELIX_ROLLING_COMPACT_INDEX_V1',decode_root=str(self.root),runtime_session=self.session_pin,
            worker_config=self.config_pin,capture_input=descriptor(Path(capture_path)),observations=self.pins,releases=releases,
            rolling_stream=descriptor(self.root/'STREAM_RECEIPT.json'),worker_exit=descriptor(self.root/'WORKER_EXIT.json'),
            proof_bytes=self.bytes,max_proof_bytes=self.limit*512*1024,hardware_accessed=False,rf_operations=0)
        atomic_json(self.root/'COMPACT_INDEX.json',index)
        manifest=dict(schema='HELIX_DECODED_STREAM_V1',mode=session.mode,hardware_accessed=False,rf_operations=0,
            entries=self.entries,capture_input=index['capture_input'],runtime_session=self.session_pin,
            rolling_evidence=descriptor(self.root/'COMPACT_INDEX.json'))
        validate_index(manifest,self.root);atomic_json(self.root/'REPLAY_MANIFEST.json',manifest)
        expected={validate_grid(checked(self.session_pin),i)['expected_frame_id'] for i in range(len(self.pins))}
        completed={row['frame_id'] for row in self.rows if row['frame_state']=='COMPLETE'}
        missing=sorted(expected-completed)
        status='COMPLETE_WITH_CRC_GAPS' if session.crc_gap_count else ('COMPLETE_WITH_FRAME_GAPS' if missing else 'PASS')
        atomic_json(self.root/'DECODE_RECEIPT.json',dict(status=status,scope='rolling runtime decode with bounded retained raw/TB/DMRS/JPEG proof; channel MAT retired separately',
            source_kind=session.mode,decoder_initializations=1,jobs=len(self.pins),completed_jobs=self.rows,
            distinct_source_captures=len(self.pins),distinct_historical_acquisitions=0,
            frame_assembly=session.delivery.assembler.stats(),frame_gaps=list(session.delivery.gaps),expected_frame_ids=sorted(expected),missing_frame_ids=missing,
            admission=dict(max_in_flight=session.max_in_flight,peak_in_flight=session.peak_in_flight,raw_staged_after_ready=True,
                prebound_source_count=0,runtime_admitted_source_count=len(self.pins),job_capacity=self.limit),
            worker_exit=index['worker_exit'],source_identity=descriptor(self.root/'SOURCE_IDENTITY.json'),rolling_stream=index['rolling_stream'],
            rolling_evidence=descriptor(self.root/'COMPACT_INDEX.json'),reference_payload_used_for_decoding=False,hardware_accessed=False,rf_operations=0))
        return self.root/'DECODE_RECEIPT.json'


def validate_witness(path,root):
    path=Path(path).resolve(strict=True);root=Path(root).resolve(strict=True);w=load(path);i=w['ordinal']
    base=root/f'observations/JOB_{i:03d}'
    if type(i) is not int or not 0<=i<12 or path!=base/'WITNESS.json' or w.get('schema')!='HELIX_ROLLING_COMPACT_OBSERVATION_V1' or w.get('decode_root')!=str(root) or w.get('hardware_accessed') is not False or w.get('rf_operations')!=0:
        raise ValueError('compact witness root/ordinal/scope mismatch')
    cfg_path=checked(w['worker_config']);cfg=load(cfg_path)
    if cfg_path!=root/'WORKER_CONFIG.json' or cfg.get('root')!=str(root) or cfg.get('contract')!='HELIX_ROLLING_DECODER_WORKER_V1' or type(cfg.get('slot_count')) is not int or not 2<=cfg['slot_count']<=4:raise ValueError('compact worker config belongs to a different decoder')
    session=validate_session(checked(w['runtime_session']));grid=validate_grid(checked(w['runtime_session']),i)
    slot=root/f'jobs/SLOT_{i%cfg["slot_count"]:02d}';output=slot/'analysis/split7_2x';objects={}
    for name,item in w['originals'].items():
        copy=checked(item['copy'],base)
        if copy!=base/f'original/{name}.json' or item['observed']['sha256']!=item['copy']['sha256'] or item['observed']['size_bytes']!=item['copy']['size_bytes']:raise ValueError('archived IPC differs from original observation')
        objects[name]=load(copy)
    files=w['files']
    for name,pin in files.items():
        if checked(pin,base)!=base/name:raise ValueError('compact product path mismatch')
    request,job,done,ack,commit,owner=[objects[name] for name in ['request','job','done','ack','commit','owner']]
    def original(name,target):
        pin=w['originals'][name]['observed']
        if pin['path']!=str(target):raise ValueError('original IPC path does not bind its slot')
        return pin
    req=original('request',root/f'ipc/REQUEST_{i%cfg["slot_count"]:02d}.json');jp=original('job',slot/'JOB.json')
    dp=original('done',slot/'DONE.json');cp=original('commit',slot/'COMMIT.json');original('ack',slot/'ACK.json');original('owner',slot/'SLOT_OWNER.json')
    identity=f'{cfg["session_id"]}_J{i:016d}'
    if owner!=dict(schema='HELIX_ROLLING_SLOT_OWNER_V1',session_id=cfg['session_id'],ordinal=i,slot=i%cfg['slot_count'],config_sha256=w['worker_config']['sha256']):raise ValueError('compact slot ownership mismatch')
    if request.get('schema')!='HELIX_ROLLING_REQUEST_V1' or request.get('ordinal')!=i or request.get('session_id')!=cfg['session_id'] or request.get('slot')!=i%cfg['slot_count'] or request.get('config_sha256')!=w['worker_config']['sha256'] or request.get('job')!=jp:raise ValueError('compact request identity mismatch')
    if job.get('contract')!='HELIX_HOST_JOB_V1' or job.get('operation')!='decode' or job.get('ordinal')!=i or job.get('job_id')!=f'JOB_{i:016d}' or job.get('output')!=str(output) or job.get('profile_id')!=session['profile']['id'] or job.get('phy')!=session['profile']['phy'] or job.get('public_dir')!=session['profile']['public_dir'] or job.get('inputs')!=[dict(index=0,attempt_id=identity,path=str(output/'receiver/Grid_0.bin'),sha256=grid['raw']['sha256'])]:raise ValueError('compact JOB differs from native source/PHY')
    if done.get('ordinal')!=i or done.get('job_id')!=job['job_id'] or done.get('status') not in ['JOB_DECODE_PASS','JOB_CRC_FAIL']:raise ValueError('compact DONE identity mismatch')
    for key,target in [('backend_summary',output/'backend_summary.json'),('events',output/'PERSISTENT_EVENTS.json'),('dmrs_export',output/'DMRS_EXPORT.json')]:
        if done[key]!=original(key,target):raise ValueError('compact DONE products differ from archived products')
    row=w['result'];source=w['source_entry']
    if commit.get('schema')!='HELIX_ROLLING_COMMIT_V1' or commit.get('ordinal')!=i or commit.get('config_sha256')!=w['worker_config']['sha256'] or commit.get('request_sha256')!=req['sha256'] or commit.get('done_sha256')!=dp['sha256'] or commit.get('entry')!=source or commit.get('result')!=row:raise ValueError('compact COMMIT identity mismatch')
    if ack!=dict(ordinal=i,job_id=job['job_id'],done_sha256=dp['sha256'],decision='ACCEPT' if row['crc_pass'] else 'RECORD_CRC_GAP',request_sha256=req['sha256'],commit=cp):raise ValueError('compact ACK differs from actual commit')
    if row['ordinal']!=i or row['decode_job_id']!=identity or row['source_capture_id']!=grid['capture_id'] or row['raw_sha256']!=grid['raw']['sha256'] or row['crc_pass']!=(done['status']=='JOB_DECODE_PASS'):raise ValueError('compact row/native identity mismatch')
    manifest=load(checked(files['archive/manifest.json']));summary=load(checked(files['analysis/summary.json']));backend=objects['backend_summary']
    if backend.get('reference_payload_used_for_decoding') is not False or summary['packets']!=backend['packets'] or manifest['source_documents']!={'runtime_session':w['runtime_session']} or manifest.get('runtime_transaction')!=grid['runtime_transaction'] or manifest.get('upstream_grid_receipt')!=grid['grid_receipt']:raise ValueError('compact source/decode provenance mismatch')
    rebased=deepcopy(source)
    for key,name in [('raw','archive/raw/Packet_0.bin'),('archive_manifest','archive/manifest.json'),('analysis_summary','analysis/summary.json'),('dmrs','analysis/dmrs/Packet_0_dmrs.mat'),('dmrs_export','analysis/DMRS_EXPORT.json')]:
        if key!='dmrs_export' and source[key]['sha256']!=files[name]['sha256']:raise ValueError('compact product bytes differ from accepted source')
        rebased[key]=files[name]
    if source.get('jpeg'):
        if source['jpeg']['sha256']!=files['frame.jpg']['sha256']:raise ValueError('compact JPEG differs from received JPEG')
        rebased['jpeg']=files['frame.jpg']
    if w['entry']!=rebased:raise ValueError('compact entry rebase changed identity')
    export=deepcopy(objects['dmrs_export']);export['rows'][0]['product']=str(base/'analysis/dmrs/Packet_0_dmrs.mat')
    if export!=load(checked(files['analysis/DMRS_EXPORT.json'])):raise ValueError('compact DMRS rebase changed numeric/source fields')
    events=w['controller_events']
    if [e['event'] for e in events]!=['JOB_PUBLISHED','JOB_VALIDATED_AND_ACKED'] or any(e['ordinal']!=i for e in events) or events[1]['host_monotonic_ns']<events[0]['host_monotonic_ns']:
        raise ValueError('compact controller timing denominator/clock mismatch')
    return w


def validate_index(manifest,root):
    root=Path(root).resolve();index_path=checked(manifest['rolling_evidence']);index=load(index_path)
    if index_path!=root/'COMPACT_INDEX.json' or index.get('schema')!='HELIX_ROLLING_COMPACT_INDEX_V1' or index.get('decode_root')!=str(root) or index.get('runtime_session')!=manifest.get('runtime_session') or index.get('capture_input')!=manifest.get('capture_input'):raise ValueError('compact replay belongs to another batch')
    session=validate_session(checked(index['runtime_session']));pins=index['observations']
    from ..capture.native import validate_input
    capture=validate_input(checked(index['capture_input']))
    if capture['source_documents'].get('runtime_session')!=index['runtime_session'] or len(capture['inputs'])!=len(pins):raise ValueError('compact capture has a different session/count')
    run=Path(session['source_documents']['native_config']['path']).parent
    if not 1<=len(pins)<=session['max_grids'] or len(index['releases'])!=len(pins) or index['proof_bytes']>index['max_proof_bytes'] or index['max_proof_bytes']!=session['max_grids']*512*1024:raise ValueError('compact replay bounds mismatch')
    previous_request=previous_commit='';entries=[];proof_bytes=0
    for i,pin in enumerate(pins):
        w=validate_witness(checked(pin),root)
        if w['ordinal']!=i or w['worker_config']!=index['worker_config'] or w['runtime_session']!=index['runtime_session']:raise ValueError('compact replay observation order/config mismatch')
        req=load(checked(w['originals']['request']['copy']));commit=load(checked(w['originals']['commit']['copy']))
        if req['previous_request_sha256']!=previous_request or commit['previous_commit_sha256']!=previous_commit:raise ValueError('compact request/commit chain mismatch')
        previous_request=w['originals']['request']['observed']['sha256'];previous_commit=w['originals']['commit']['observed']['sha256']
        release=load(checked(index['releases'][i]));copy=checked(release['copy'],root/f'observations/JOB_{i:03d}')
        if checked(index['releases'][i])!=root/f'observations/JOB_{i:03d}/RELEASE.json' or copy!=root/f'observations/JOB_{i:03d}/CONSUMED.json' or release['ordinal']!=i or release['observed']['sha256']!=release['copy']['sha256'] or release['observed']['size_bytes']!=release['copy']['size_bytes']:raise ValueError('compact release bytes mismatch')
        consumed=load(copy);cfg=load(checked(index['worker_config']))
        if consumed!=dict(status='SLOT_RELEASED',ordinal=i,slot=i%cfg['slot_count'],config_sha256=index['worker_config']['sha256'],
            request_sha256=previous_request,done_sha256=w['originals']['done']['observed']['sha256'],
            ack_sha256=w['originals']['ack']['observed']['sha256'],commit_sha256=previous_commit):raise ValueError('compact release transaction mismatch')
        credit=load(run/f'CREDIT_{i}.json')
        if credit.get('decode_job_id')!=w['result']['decode_job_id'] or credit.get('raw_sha256')!=w['result']['raw_sha256'] or credit.get('decoder_ack')!=w['originals']['ack']['copy']:raise ValueError('compact native credit differs from actual archived ACK')
        job_bytes=pin['size_bytes']+sum(p['size_bytes'] for p in w['files'].values())+index['releases'][i]['size_bytes']+release['copy']['size_bytes']
        if job_bytes>512*1024:raise ValueError('compact observation byte budget exceeded')
        proof_bytes+=job_bytes
        entries.append(w['entry'])
    worker=load(checked(index['worker_exit']));stream=load(checked(index['rolling_stream']))
    if checked(index['worker_exit'])!=root/'WORKER_EXIT.json' or checked(index['rolling_stream'])!=root/'STREAM_RECEIPT.json' or proof_bytes!=index['proof_bytes'] or entries!=manifest['entries'] or worker.get('status')!='COMPLETE' or worker.get('accepted_count')!=len(pins) or worker.get('last_request_sha256')!=previous_request or stream.get('status') not in ('PASS','COMPLETE_WITH_CRC_GAPS') or stream.get('acknowledged_jobs')!=len(pins) or stream.get('confirmed_consumed')!=len(pins):raise ValueError('compact replay/worker consumption mismatch')
    return index
