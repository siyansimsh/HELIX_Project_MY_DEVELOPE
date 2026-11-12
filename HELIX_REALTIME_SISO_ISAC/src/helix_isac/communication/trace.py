"""Same-decode-batch proof; equal raw bytes never substitute for batch identity."""
from pathlib import Path
from ..storage import atomic_json,checked,descriptor,load
from ..capture.replay import read_manifest
from ..capture.contracts import HOST_MODES
from .frames import binding_digest


def verify_display_trace(decode_path: Path, browser_path: Path, output: Path | None = None):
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
    if browser.get('completed_frames')!=len(complete) or browser.get('browser_onload_reports')!=len(complete) or len(displayed)!=len(complete):
        raise ValueError('browser frame/display denominator mismatch')
    for observation,event in zip(complete,displayed):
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
    result=dict(status='PASS',scope='same saved Host capture/decode batch -> controlled actual Chrome display; not RF qualification or throughput',
        source_kind=mode,jobs=decode['jobs'],crc_pass=sum(x.crc_pass for x in observations),frames=len(complete),
        decode_receipt=descriptor(decode_path),browser_receipt=descriptor(browser_path),
        decoded_manifest=descriptor(manifest_path),decoder_terminal=descriptor(terminal_path),
        displayed_frames=[dict(frame_id=x.frame_id,jpeg_sha256=x.frame_sha256,
                              raw_sha256=x.raw_sha256,frame_sources=list(x.frame_sources)) for x in complete],
        hardware_accessed=False,rf_operations=0)
    if output:
        if output.exists():raise FileExistsError(output)
        atomic_json(output,result)
    return result
