"""Same-decode-batch proof; equal raw bytes never substitute for batch identity."""
from pathlib import Path
from ..storage import atomic_json,checked,descriptor,load
from ..capture.replay import read_manifest
from ..capture.contracts import HOST_MODES
from .frames import binding_digest


def verify_display_trace(decode_path: Path, browser_path: Path, output: Path | None = None, *, runtime_display_subset=False):
    decode_path,browser_path=decode_path.resolve(strict=True),browser_path.resolve(strict=True)
    decode,browser=load(decode_path),load(browser_path)
    if decode.get('status')!='PASS' or browser.get('status')!='PASS':
        raise ValueError('completed decode and browser PASS receipts required')
    manifest_path=checked(browser['manifest'])
    if manifest_path != decode_path.parent/'REPLAY_MANIFEST.json':
        raise ValueError('browser references a different decode batch, even if raw/JPEG SHA match')
    mode=decode.get('source_kind')
    if mode not in HOST_MODES or browser.get('source_kind')!=mode or \
       decode.get('reference_payload_used_for_decoding') is not False or \
       decode.get('hardware_accessed') is not False or browser.get('hardware_accessed') is not False:
        raise ValueError('decode/browser source kind or scope mismatch')
    observations=read_manifest(manifest_path)
    if len(observations)!=decode['jobs'] or len(decode['completed_jobs'])!=len(observations):
        raise ValueError('decode input/job denominator mismatch')
    for observation,row in zip(observations,decode['completed_jobs']):
        if (row['decode_job_id'],row['raw_sha256'],row['tb_sha256'],row['crc_pass']) != \
           (observation.acquisition_id,observation.raw_sha256,observation.tb_sha256,observation.crc_pass):
            raise ValueError('decoder job/raw/TB/CRC identity mismatch')
    complete=[x for x in observations if x.jpeg is not None]
    displayed=browser['displayed_frames']
    declared=browser.get('completed_frames')
    if declared is None and browser.get('schema')=='HELIX_LIVE_HOST_BROWSER_V1':declared=len(complete)
    if runtime_display_subset and not load(manifest_path).get('runtime_session'):
        raise ValueError('display subset accounting requires a reconciled runtime Camera session')
    if declared!=len(complete) or browser.get('browser_onload_reports')!=len(displayed) or \
       (not runtime_display_subset and len(displayed)!=len(complete)) or not displayed:
        raise ValueError('browser frame/display denominator mismatch')
    selected=[];position=0
    for event in displayed:
        while position<len(complete) and complete[position].frame_id!=event['frame_id']:position+=1
        if position>=len(complete):raise ValueError('browser frame missing, duplicate or out of order in this decode batch')
        observation=complete[position];selected.append(observation);position+=1
        if (event['frame_id'],event['jpeg_sha256'],event['raw_sha256'],event['source_kind'],event['frame_binding_sha256']) != \
           (observation.frame_id,observation.frame_sha256,observation.raw_sha256,mode,binding_digest(observation.frame_sources)):
            raise ValueError('browser display does not bind this received frame and every fragment')
    worker_exit=load(checked(decode['worker_exit']))
    if worker_exit.get('status')!='COMPLETE' or worker_exit.get('accepted_count')!=decode['jobs']:
        raise ValueError('MATLAB job consumption/exit incomplete')
    terminal_path=decode_path.parent/'PROCESS_TERMINAL.json'
    terminal=load(terminal_path);process=load(decode_path.parent/'PROCESS.json')
    if terminal.get('observed_terminal') is not True or terminal.get('returncode')!=0 or \
       terminal.get('process_identity')!=process.get('process_identity'):
        raise ValueError('decoder process exit identity mismatch')
    checked(browser['screenshot'])
    skipped=[x.frame_id for x in complete if x.frame_id not in {s.frame_id for s in selected}]
    result=dict(status='PASS_WITH_DISPLAY_SKIPS' if skipped else 'PASS',scope='same Host capture/decode batch -> actual Chrome display; not RF qualification or throughput',
        source_kind=mode,jobs=decode['jobs'],crc_pass=sum(x.crc_pass for x in observations),frames=len(complete),
        decode_receipt=descriptor(decode_path),browser_receipt=descriptor(browser_path),
        decoded_manifest=descriptor(manifest_path),decoder_terminal=descriptor(terminal_path),
        displayed_frames=[dict(frame_id=x.frame_id,jpeg_sha256=x.frame_sha256,
                              raw_sha256=x.raw_sha256,frame_sources=list(x.frame_sources)) for x in selected],
        hardware_accessed=False,rf_operations=0)
    if runtime_display_subset:result.update(decoded_frames=len(complete),displayed_frame_count=len(selected),
        no_onload_report_frame_ids=skipped,display_accounting='no onload report is distinct from CRC failure or raw loss')
    if output:
        if output.exists():raise FileExistsError(output)
        atomic_json(output,result)
    return result


def verify_live_display(overlap_path: Path, browser_path: Path, output: Path | None = None, *, runtime_display_subset=False):
    """Actual onload while native is live; requires causal future-file witness."""
    overlap_path=overlap_path.resolve(strict=True);browser_path=browser_path.resolve(strict=True)
    root=overlap_path.parent;overlap=load(overlap_path);browser=load(browser_path)
    accepted_status=('PASS','PASS_WITH_DISPLAY_SKIPS') if runtime_display_subset else ('PASS',)
    if overlap.get('status') not in accepted_status or overlap.get('dashboard') is not True or \
       browser.get('schema')!='HELIX_LIVE_HOST_BROWSER_V1' or \
       any(browser.get(k) is not False for k in ['virtual_time','controlled_frame_feeder','browser_controls_credits']):
        raise ValueError('real-time independent browser/stream PASS required')
    trace=verify_display_trace(root/'decoder/DECODE_RECEIPT.json',browser_path,runtime_display_subset=runtime_display_subset)
    proof_path=root/'FIRST_BROWSER_ONLOAD_BEFORE_FINAL_CAPTURE.json';proof=load(proof_path)
    if proof!=overlap.get('first_browser_onload_before_final_capture') or \
       proof.get('native_observed_running') is not True or \
       proof.get('acquisition_not_waiting_for_browser') is not True or proof.get('event') not in browser['displayed_frames']:
        raise ValueError('browser event is not the observed in-progress native witness')
    process=load(root/'success/PROCESS.json')
    if proof['native_identity']!=process['process_identity']:raise ValueError('native process identity differs from display witness')
    native=load(root/'success/native_run/NATIVE_RECEIPT.json')
    if native['status']!='COMPLETE' or native['completed_grids']-1 not in proof['unpublished_grid_ordinals']:
        raise ValueError('display witness does not precede final native grid')
    command=load(root/'chrome/COMMAND.json')
    if command.get('virtual_time') is not False or any('virtual-time' in arg for arg in command['argv']):
        raise ValueError('browser virtual time cannot qualify this proof')
    browser_terminal=load(root/'chrome/PROCESS_TERMINAL.json')
    if browser_terminal.get('observed_terminal') is not True or browser_terminal.get('returncode')!=0 or \
       browser_terminal.get('process_identity')!=load(root/'chrome/PROCESS.json').get('process_identity'):
        raise ValueError('browser clean exit not witnessed')
    service=load(root/'dashboard/SERVICE_CLOSE.json')
    if service.get('status')!='STOPPED' or service.get('http_thread_alive') or service.get('observer_errors'):
        raise ValueError('Dashboard shutdown/observer failed')
    pipeline=load(checked(service['pipeline_receipt']))
    last_frame=pipeline['frame']['available_host_ns'] if pipeline.get('frame') else max(
        e['host_monotonic_ns'] for e in pipeline['events'] if e['event']=='RX_FRAME_AVAILABLE')
    later_camera=[e for e in pipeline['events'] if e['event']=='CAMERA_INGRESS_HOST_ONLY' and e['host_monotonic_ns']>last_frame]
    if not later_camera or browser.get('video_state')!='STALE':raise ValueError('preview bypass after last receive was not observed')
    result=dict(trace,scope='actual real-time Chrome onload before final finite native capture; synthetic peer, no RF qualification',
        overlap=descriptor(overlap_path),browser_terminal=descriptor(root/'chrome/PROCESS_TERMINAL.json'),
        first_onload_witness=descriptor(proof_path),first_displayed_frame=proof['event']['frame_id'],
        later_camera_events=len(later_camera),virtual_time=False,browser_controls_credits=False)
    if output:
        if output.exists():raise FileExistsError(output)
        atomic_json(output,result)
    return result


def verify_runtime_display(runtime_path: Path,browser_path: Path,output: Path | None=None):
    """Explicitly account latest-view skips, while checking every decoded input."""
    runtime_path=runtime_path.resolve(strict=True);root=runtime_path.parent;runtime=load(runtime_path)
    if runtime.get('runtime_camera_tx') is not True or runtime.get('prebound_camera_frames')!=0 or runtime.get('prebound_tx_waveforms')!=0:
        raise ValueError('runtime Camera TX admission proof required')
    trace=verify_live_display(runtime_path,browser_path,runtime_display_subset=True)
    events=load(root/'RUNTIME_EVENTS.json')['events']
    ready=[e for e in events if e['event'] in ('ALL_OWNERS_READY_NO_CAMERA_OR_MEASURED_TX','SERVICE_READY_NO_CAMERA_OR_MEASURED_TX')]
    required=['encoder_ready','decoder_ready']
    if len(ready)==1:required+=['native_ready'] if ready[0]['event'].startswith('SERVICE_') else ['browser_paired']
    if len(ready)!=1 or not all(ready[0].get(k) is True for k in required):
        raise ValueError('owner readiness without prebound Camera/TX not witnessed')
    from ..capture.runtime import validate_session
    session=validate_session(root/'RUNTIME_SESSION.json')
    from ..capture.native import validate_input
    capture=validate_input(root/'CAPTURE_INPUT.json');upstream={x['capture_id']:x for x in capture['inputs']}
    for observation in read_manifest(root/'decoder/REPLAY_MANIFEST.json'):
        source=upstream[observation.provenance['source_capture_id']]
        if not observation.crc_pass or observation.tb_sha256!=source['expected_tb_post_decode']['sha256']:
            raise ValueError('runtime received TB differs from admitted Camera payload')
        if observation.jpeg is not None and (observation.frame_id!=source['expected_frame_id'] or
                observation.jpeg!=checked(source['expected_jpeg_post_decode']).read_bytes()):
            raise ValueError('runtime received JPEG differs from admitted Camera ingress')
    encoder=load(root/'encoder/ENCODE_RECEIPT.json');worker=load(checked(encoder['worker_exit']))
    terminal=load(root/'encoder/PROCESS_TERMINAL.json')
    if encoder['status']!='PASS' or encoder['admission']['source_frames_prebound']!=0 or worker['status']!='COMPLETE' or \
       worker['accepted_count']!=len(encoder['jobs']) or terminal.get('observed_terminal') is not True or terminal.get('returncode')!=0 or \
       terminal.get('process_identity')!=load(root/'encoder/PROCESS.json').get('process_identity'):
        raise ValueError('runtime encoder input/consumption/terminal proof failed')
    config=load(checked(session['source_documents']['native_config']))
    if 'measured' in config or 'runtime_jobs' not in config:raise ValueError('runtime native entry used prebound TX list')
    from .encoder_session import validate_encoded_job
    ingress=[]
    for ordinal,job in enumerate(encoder['jobs']):
        receipt=validate_encoded_job(root/f'encoder/ENCODE_JOB_{ordinal:03d}.json')
        if receipt['job']!=job:raise ValueError('runtime final encoder receipt differs from live job')
        frame=load(checked(job['frame']['receipt']))
        if frame['host_received_monotonic_ns']<=ready[0]['host_monotonic_ns']:
            raise ValueError('Camera frame was already received before owners were ready')
        ingress.append(dict(frame_id=frame['frame_id'],camera_frame_id=frame['camera_frame_id'],source_id=frame['source_id'],
            jpeg_sha256=frame['jpeg_sha256'],tb_count=len(frame['transport_blocks']),frame_receipt=job['frame']['receipt']))
    if len(ingress)!=trace['decoded_frames']:raise ValueError('runtime ingress/decoded-frame denominator differs')
    pipeline=load(root/'dashboard/RECEIPT.json');camera=pipeline['camera']
    if camera['accepted']!=camera['consumed_by_host_encoder']+camera['dropped_before_tx']+camera['pending']:
        raise ValueError('Camera ingress queue accounting does not reconcile')
    result=dict(trace,scope='runtime browser Camera ingress -> canonical encoder -> synthetic UDP -> fresh CRC -> actual display; no RF/physical camera',
        runtime_session=descriptor(root/'RUNTIME_SESSION.json'),encoder_receipt=descriptor(root/'encoder/ENCODE_RECEIPT.json'),
        encoder_terminal=descriptor(root/'encoder/PROCESS_TERMINAL.json'),camera_ingress=ingress,camera_queue=camera,
        source_frames_prebound=0,tx_waveforms_prebound=0)
    if output:
        if output.exists():raise FileExistsError(output)
        atomic_json(output,result)
    return result
