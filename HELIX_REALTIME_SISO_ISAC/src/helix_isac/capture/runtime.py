"""Immutable runtime TX ledger and actual synthetic capture reconciliation."""
from pathlib import Path
from .contracts import SYNTHETIC_UDP,validate_phy
from .models import IDENTITY_MODEL
from .native import canonical_capture_id,capture_grid
from ..communication.encoded import job_transactions,encoded_transactions
from ..communication.encoder_session import validate_encoded_job
from ..storage import atomic_json,checked,descriptor,load,sha256


def derive_session(config_path,profile_path,binary,encoder_config):
    config_path,profile_path,binary,encoder_config=[Path(x).resolve(strict=True) for x in
        [config_path,profile_path,binary,encoder_config]]
    c=load(config_path);p=load(profile_path);e=load(encoder_config)
    if c.get('mode')!='SYNTHETIC_UDP_LOOPBACK_ONLY' or c.get('peer_ip')!='127.0.0.1' or 'measured' in c:
        raise ValueError('runtime admission only supports literal synthetic loopback')
    budget=c.get('runtime_jobs',{}).get('max_grids');timeout=c.get('runtime_jobs',{}).get('timeout_ms')
    if type(budget) is not int or not 1<=budget<=12 or type(timeout) is not int or not 100<=timeout<=120000:
        raise ValueError('runtime native input bounds rejected')
    credit=c.get('credits',{})
    if type(credit.get('window')) is not int or not 1<=credit['window']<=2 or \
       type(credit.get('timeout_ms')) is not int or not 100<=credit['timeout_ms']<=30000:
        raise ValueError('runtime bounded native credits required')
    if e.get('contract')!='HELIX_REALTIME_ENCODER_V2' or e.get('max_tbs')!=budget or \
       e.get('profile_dir')!=str(profile_path.parent/'profile') or not 1<=len(e.get('jobs',[]))<=12:
        raise ValueError('runtime encoder budget/profile differs from native session')
    phy=p['resolved']['phy'];validate_phy(phy)
    if p['resolved']['rf']['center_frequency_mhz']!=4900:raise ValueError('exact4.900 profile required')
    for name,key,size in [('canonical_waveform.bin','priming',97440),('ssb.txt','ssb',None)]:
        if c[key]!=descriptor(checked(p['resolved']['artifacts'][name],profile_path.parent,size=size)):
            raise ValueError('runtime priming/SSB differs from pinned PHY plan')
    build_path=binary.parent/'BUILD_RECEIPT.json';build=load(build_path)
    if build.get('status')!='PASS' or build.get('binary')!=descriptor(binary) or \
       not {'CREDIT_WINDOW_V1','DYNAMIC_TX_JOBS_V1'}.issubset(build.get('native_features',[])):
        raise ValueError('runtime native build feature/identity rejected')
    checked(build['compiled_main'])
    public=profile_path.parent/'profile'
    for name in ['public_phy.mat','ptrs.mat']:checked(p['resolved']['artifacts'][name],profile_path.parent)
    profile=dict(id='QPSK_490_RX72X',phy=phy,public_dir=str(public),
        public_phy_sha256=sha256(public/'public_phy.mat'),ptrs_sha256=sha256(public/'ptrs.mat'))
    return dict(schema='HELIX_RUNTIME_SESSION_V1',source_kind=SYNTHETIC_UDP,synthetic_model=IDENTITY_MODEL,
        max_grids=budget,profile=profile,prebound_camera_frames=0,prebound_tx_waveforms=0,
        source_documents=dict(native_config=descriptor(config_path),profile_plan=descriptor(profile_path),
            binary=descriptor(binary),build_receipt=descriptor(build_path),encoder_config=descriptor(encoder_config)),
        hardware_accessed=False,rf_operations=0)


def create_session(config_path,profile_path,binary,encoder_config,output):
    if output.exists():raise FileExistsError(output)
    s=derive_session(config_path,profile_path,binary,encoder_config);atomic_json(output,s);return s


def validate_session(path):
    s=load(path)
    if s.get('schema')!='HELIX_RUNTIME_SESSION_V1' or s.get('source_kind')!=SYNTHETIC_UDP:
        raise ValueError('synthetic runtime session required')
    d=s['source_documents']
    if s!=derive_session(checked(d['native_config']),checked(d['profile_plan']),checked(d['binary']),checked(d['encoder_config'])):
        raise ValueError('runtime session differs from immutable source bindings')
    return s


def transaction_path(session,index):
    run=Path(session['source_documents']['native_config']['path']).parent
    return run/f'transactions/TRANSACTION_{index}.json'


def validate_transaction(session_path,index):
    return validate_transaction_for(validate_session(session_path),index)


def validate_transaction_for(s,index):
    if type(index) is not int or not 0<=index<s['max_grids']:raise ValueError('runtime transaction ordinal rejected')
    previous='';previous_frame=-1;previous_chunk=-1;previous_job=-1;previous_total=0
    for ordinal in range(index+1):
        path=transaction_path(s,ordinal);row=load(path)
        if row.get('schema')!='HELIX_RUNTIME_TRANSACTION_V1' or row.get('ordinal')!=ordinal or \
           row.get('config_sha256')!=s['source_documents']['native_config']['sha256'] or \
           row.get('previous_transaction_sha256')!=previous:
            raise ValueError('runtime transaction chain/config mismatch')
        encoded=validate_encoded_job(checked(row['encoded_job']))
        if encoded['worker_config']!=s['source_documents']['encoder_config']:raise ValueError('runtime job belongs to a different encoder')
        chunk=row['transaction']['chunk_index']
        if type(chunk) is not int or not 0<=chunk<len(encoded['job']['waveforms']) or chunk>ordinal:
            raise ValueError('runtime fragment index rejected')
        candidates=job_transactions(encoded['job'],start=ordinal-chunk);transaction=candidates[chunk]
        if row['transaction']!=transaction or transaction['ordinal']!=ordinal:raise ValueError('runtime transaction differs from completed encoder job')
        frame=transaction['frame']['frame_id'];job=transaction['encoder_job_ordinal']
        if chunk==0:
            if frame<=previous_frame or job!=previous_job+1 or previous_chunk+1!=previous_total:
                raise ValueError('runtime Camera frame/job replay, reorder or incomplete preceding frame')
        elif frame!=previous_frame or job!=previous_job or chunk!=previous_chunk+1:
            raise ValueError('runtime Camera fragment order mismatch')
        previous_frame,previous_chunk,previous_job=frame,chunk,job
        previous_total=transaction['total_chunks']
        previous=sha256(path)
    return row


def validate_grid(session_path,index):
    s=validate_session(session_path);row=validate_transaction(session_path,index)
    pin=descriptor(transaction_path(s,index));run=Path(s['source_documents']['native_config']['path']).parent
    admitted=load(run/f'native_run/ADMITTED_{index}.json')
    if admitted!=dict(ordinal=index,config_sha256=s['source_documents']['native_config']['sha256'],
                     transaction=pin,tx_sha256=row['transaction']['tx_waveform']['sha256']):
        raise ValueError('native did not admit this exact runtime transaction')
    grid=load(run/f'native_run/Grid_{index}.json')
    if grid.get('runtime_transaction')!=pin:raise ValueError('native grid is not bound to its runtime admission')
    item=capture_grid(s['source_documents']['native_config'],run,index,row['transaction'])
    item['runtime_transaction']=pin
    return item


class RuntimeLedger:
    def load_session(self, path):
        return validate_session(path)

    def __init__(self,session_path):
        self.path=Path(session_path).resolve(strict=True);self.session=self.load_session(self.path)
        self.run=Path(self.session['source_documents']['native_config']['path']).parent
        (self.run/'transactions').mkdir(exist_ok=False)
        self.count=0;self.previous='';self.ended=False

    def publish_frame(self,job_path):
        if self.ended:raise RuntimeError('runtime TX ledger already sealed')
        encoded=validate_encoded_job(job_path)
        if encoded['worker_config']!=self.session['source_documents']['encoder_config']:raise ValueError('wrong runtime encoder')
        rows=job_transactions(encoded['job'],start=self.count)
        if self.count+len(rows)>self.session['max_grids']:raise ValueError('whole frame exceeds runtime native budget')
        for transaction in rows:
            ordinal=self.count;path=transaction_path(self.session,ordinal)
            atomic_json(path,dict(schema='HELIX_RUNTIME_TRANSACTION_V1',ordinal=ordinal,
                config_sha256=self.session['source_documents']['native_config']['sha256'],
                previous_transaction_sha256=self.previous,encoded_job=descriptor(Path(job_path)),transaction=transaction))
            validate_transaction_for(self.session,ordinal)
            pin=descriptor(path)
            atomic_json(self.run/f'TX_{ordinal}.json',dict(schema='HELIX_NATIVE_TX_JOB_V1',ordinal=ordinal,
                config_sha256=self.session['source_documents']['native_config']['sha256'],transaction=pin))
            self.previous=pin['sha256'];self.count+=1
        return len(rows)

    def seal(self):
        if self.ended:raise RuntimeError('runtime TX ledger already sealed')
        atomic_json(self.run/'TX_END.json',dict(schema='HELIX_NATIVE_TX_END_V1',count=self.count,
            config_sha256=self.session['source_documents']['native_config']['sha256'],last_transaction_sha256=self.previous))
        self.ended=True


def derive_capture(session_path,native_path,peer_path,encoder_path):
    s=validate_session(session_path);d=s['source_documents'];run=Path(d['native_config']['path']).parent
    native=load(native_path);peer=load(peer_path);ending=load(run/'TX_END.json');count=ending['count']
    if type(count) is not int or not 1<=count<=s['max_grids']:raise ValueError('runtime final capture requires 1..budget actual grids')
    transactions=encoded_transactions(encoder_path,max_grids=s['max_grids'])
    if count!=len(transactions):raise ValueError('runtime final encoder/native input denominator differs')
    last=sha256(transaction_path(s,count-1)) if count else ''
    if ending!=dict(schema='HELIX_NATIVE_TX_END_V1',count=count,config_sha256=d['native_config']['sha256'],last_transaction_sha256=last):
        raise ValueError('runtime end marker differs from final transaction chain')
    if set(x.name for x in run.glob('TX_*.json'))!={*(f'TX_{i}.json' for i in range(count)),'TX_END.json'}:
        raise ValueError('unexpected runtime tail jobs')
    expected=dict(status='COMPLETE',scope='SYNTHETIC_UDP_LOOPBACK_ONLY',initializations=1,
        tx_reservations=count+1,trigger_tx_calls=count+1,trigger_rx_calls=count,completed_grids=count,
        sockets_closed=True,first_error='',cleanup_error='',hardware_accessed=False,rf_operations=0,
        runtime_jobs=True,runtime_admitted=count,runtime_input_ended=True,last_transaction_sha256=last,
        credit_window=load(checked(d['native_config']))['credits']['window'],
        credits_accepted=max(0,count-load(checked(d['native_config']))['credits']['window']))
    if any(native.get(k)!=v for k,v in expected.items()):raise ValueError('runtime native terminal/budget contract failed')
    commands=peer.get('commands',{})
    if peer.get('scope')!='SYNTHETIC_UDP_PROTOCOL_ONLY' or peer.get('scenario')!='success' or peer.get('error') is not None or \
       peer.get('rx_enabled_after') is not False or commands.get('initPlatform')!=1 or commands.get('setNCOfreq')!=2 or \
       commands.get('loadSSB')!=1 or commands.get('triggerTX')!=count+1 or commands.get('triggerRX')!=count or \
       len(peer['tx'])!=count+1 or len(peer['client_ports']['control'])!=1 or len(peer['client_ports']['data'])!=1:
        raise ValueError('runtime peer terminal/ownership contract failed')
    if peer['tx'][0]['sha256']!=load(checked(d['native_config']))['priming']['sha256'] or peer['tx'][0]['rx_enabled'] is not False:
        raise ValueError('runtime priming identity mismatch')
    inputs=[]
    for ordinal,transaction in enumerate(transactions):
        if validate_transaction(session_path,ordinal)['transaction']!=transaction or \
           peer['tx'][ordinal+1]['sha256']!=transaction['tx_waveform']['sha256'] or peer['tx'][ordinal+1]['rx_enabled'] is not True:
            raise ValueError('runtime TX peer/ledger/encoder mismatch')
        item=validate_grid(session_path,ordinal)
        sent=[e for e in peer['events'] if e['event']=='RX_SYNTHETIC_GRID_SENT' and e['tx_frame_number']==ordinal+2]
        if len(sent)!=1 or sent[0]['raw_sha256']!=item['raw']['sha256']:raise ValueError('runtime peer RX transaction mismatch')
        inputs.append(item)
    return dict(schema='HELIX_RUNTIME_CAPTURE_INPUT_V1',source_kind=SYNTHETIC_UDP,synthetic_model=IDENTITY_MODEL,
        profile=s['profile'],inputs=inputs,source_documents=dict(runtime_session=descriptor(Path(session_path)),
            native_config=d['native_config'],native_receipt=descriptor(Path(native_path)),emulator_receipt=descriptor(Path(peer_path)),
            encoder_receipt=descriptor(Path(encoder_path))),hardware_accessed=False,rf_operations=0)


def finalize_capture(session_path,native_path,peer_path,encoder_path,output):
    if output.exists():raise FileExistsError(output)
    c=derive_capture(session_path,native_path,peer_path,encoder_path);atomic_json(output,c);return c


def validate_capture(path):
    c=load(path);d=c['source_documents']
    expected=derive_capture(checked(d['runtime_session']),checked(d['native_receipt']),checked(d['emulator_receipt']),checked(d['encoder_receipt']))
    if c!=expected:raise ValueError('runtime capture differs from final source reconciliation')
    return c
