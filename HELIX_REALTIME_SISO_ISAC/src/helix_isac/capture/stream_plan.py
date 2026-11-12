"""Static future-input binding for SYNTHETIC UDP only; never real RF prediction."""
import hashlib
from pathlib import Path
from .contracts import SYNTHETIC_UDP,validate_phy
from .models import IDENTITY_MODEL,identity_rx
from .native import canonical_capture_id,capture_grid,validate_input
from ..communication.encoded import encoded_transactions
from ..storage import atomic_json,checked,descriptor,load,sha256


def derive_plan(config_path,profile_path,encoder_path,binary):
    config_path,profile_path,encoder_path,binary=[Path(p).resolve(strict=True) for p in
        (config_path,profile_path,encoder_path,binary)]
    config=load(config_path);profile_plan=load(profile_path)
    if config.get('mode')!='SYNTHETIC_UDP_LOOPBACK_ONLY' or config.get('peer_ip')!='127.0.0.1':
        raise ValueError('stream plan only accepts literal synthetic loopback')
    credit=config.get('credits',{})
    if type(credit.get('window')) is not int or not 1<=credit['window']<=2 or \
       type(credit.get('timeout_ms')) is not int or not 100<=credit['timeout_ms']<=30000:
        raise ValueError('bounded credit window/timeout required')
    phy=profile_plan['resolved']['phy'];validate_phy(phy)
    if profile_plan['resolved']['rf']['center_frequency_mhz']!=4900:raise ValueError('exact 4.900 GHz required')
    transactions=encoded_transactions(encoder_path)
    if config['measured']!=[x['tx_waveform'] for x in transactions]:
        raise ValueError('stream TX transaction order differs from encoder')
    for name,key,size in [('canonical_waveform.bin','priming',97440),('ssb.txt','ssb',None)]:
        expected=descriptor(checked(profile_plan['resolved']['artifacts'][name],profile_path.parent,size=size))
        if config[key]!=expected:raise ValueError('stream priming/SSB source differs from profile')
    build_path=binary.parent/'BUILD_RECEIPT.json';build=load(build_path)
    if build.get('status')!='PASS' or build.get('binary')!=descriptor(binary) or \
       'CREDIT_WINDOW_V1' not in build.get('native_features',[]):
        raise ValueError('stream binary requires pinned CREDIT_WINDOW_V1 build')
    checked(build['compiled_main'])
    public=profile_path.parent/'profile'
    for name in ['public_phy.mat','ptrs.mat']:checked(profile_plan['resolved']['artifacts'][name],profile_path.parent)
    profile=dict(id='QPSK_490_RX72X',phy=phy,public_dir=str(public),
                 public_phy_sha256=sha256(public/'public_phy.mat'),ptrs_sha256=sha256(public/'ptrs.mat'))
    config_pin=descriptor(config_path);inputs=[]
    for index,transaction in enumerate(transactions):
        # This prediction is allowed only for the named deterministic test peer.
        # Actual bytes must still arrive in a complete, P3-accepted native grid.
        raw=identity_rx(checked(transaction['tx_waveform'],size=97440).read_bytes())
        frame=transaction['frame']
        inputs.append(dict(capture_id=canonical_capture_id(config_pin,index),source_kind=SYNTHETIC_UDP,
            raw=dict(path=str(config_path.parent/f'native_run/Grid_{index}.bin'),size_bytes=97440,
                     sha256=hashlib.sha256(raw).hexdigest()),
            tx_waveform=transaction['tx_waveform'],expected_tb_post_decode=transaction['expected_tb'],
            expected_p0_chunk_index=transaction['chunk_index'],expected_jpeg_post_decode=frame['jpeg'],
            expected_frame_id=frame['frame_id'],camera_frame=transaction['frame_receipt'],rf_ticks=None,phase_epoch=None))
    return dict(schema='HELIX_NATIVE_STREAM_PLAN_V1',source_kind=SYNTHETIC_UDP,synthetic_model=IDENTITY_MODEL,
        hardware_accessed=False,rf_operations=0,profile=profile,inputs=inputs,
        source_documents=dict(native_config=config_pin,profile_plan=descriptor(profile_path),
            encoder_receipt=descriptor(encoder_path),binary=descriptor(binary),build_receipt=descriptor(build_path)))


def create_plan(config_path,profile_path,encoder_path,binary,output):
    if output.exists():raise FileExistsError(output)
    plan=derive_plan(config_path,profile_path,encoder_path,binary);atomic_json(output,plan);return plan


def validate_plan(path):
    plan=load(path)
    if plan.get('schema')!='HELIX_NATIVE_STREAM_PLAN_V1' or plan.get('source_kind')!=SYNTHETIC_UDP:
        raise ValueError('only synthetic native stream plan is enabled')
    docs=plan['source_documents']
    for item in docs.values():checked(item)
    expected=derive_plan(checked(docs['native_config']),checked(docs['profile_plan']),
                         checked(docs['encoder_receipt']),checked(docs['binary']))
    if plan!=expected:raise ValueError('stream plan differs from pinned static bindings')
    return plan


def validate_grid(plan_path,ordinal):
    plan=validate_plan(plan_path)
    if type(ordinal) is not int or not 0<=ordinal<len(plan['inputs']):raise ValueError('invalid stream grid ordinal')
    docs=plan['source_documents'];run=Path(docs['native_config']['path']).parent
    transactions=encoded_transactions(checked(docs['encoder_receipt']))
    item=capture_grid(docs['native_config'],run,ordinal,transactions[ordinal])
    if any(item[k]!=v for k,v in plan['inputs'][ordinal].items()):
        raise ValueError('received grid differs from this stream transaction')
    return item


def reconcile(plan_path,capture_path):
    plan=validate_plan(plan_path);capture=validate_input(capture_path)
    if plan['profile']!=capture['profile'] or len(plan['inputs'])!=len(capture['inputs']):
        raise ValueError('final native capture profile/count differs from stream')
    for key in ['native_config','profile_plan','encoder_receipt']:
        if plan['source_documents'][key]!=capture['source_documents'][key]:
            raise ValueError('final native capture belongs to a different stream batch')
    tests=load(checked(capture['source_documents']['native_tests']))
    if tests['binary']!=plan['source_documents']['binary'] or tests['source_identity']!=plan['source_documents']['build_receipt']:
        raise ValueError('final capture binary differs from stream plan')
    config=load(checked(plan['source_documents']['native_config']))
    native=load(checked(capture['source_documents']['native_receipt']))
    window=config['credits']['window']
    if native.get('credit_window')!=window or native.get('credits_accepted')!=max(0,len(plan['inputs'])-window):
        raise ValueError('native credit completion/budget differs from stream plan')
    for ordinal,expected in enumerate(plan['inputs']):
        actual=validate_grid(plan_path,ordinal)
        if actual!=capture['inputs'][ordinal]:raise ValueError('final native capture differs from streamed grid')
    return capture
