"""HLXAPPV1 application adapter over the shared plan/run/decode contracts."""
from __future__ import annotations
import hashlib
import os
import shutil
import subprocess
import sys
from .common import *
from .profiles import prepare_profile, plan_document
from .analysis import validated_analysis
from .media import chrome_binary, validate_video

sys.path.insert(0,str(REPO/'scripts'))
import helix_p0_protocol as p0


def media_validate(path, root, phase):
    path=Path(path).resolve();root=Path(root).resolve()
    result=dict(input=descriptor(path),ffprobe=dict(status='SKIP',reason='ffprobe executable unavailable'),
                full_media_decode=dict(status='SKIP',reason='ffmpeg executable unavailable'),
                video_frame_decode=None,audio_decode='NOT_TESTED',manual_playback='NOT_RUN')
    probe=shutil.which('ffprobe');ffmpeg=shutil.which('ffmpeg')
    if probe:
        p=subprocess.run([probe,'-v','error','-show_format','-show_streams','-of','json',str(path)],capture_output=True,text=True)
        result['ffprobe']=dict(status='PASS' if p.returncode==0 else 'FAIL',returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)
        require(p.returncode==0,'MEDIA_INVALID',p.stderr)
    if ffmpeg:
        p=subprocess.run([ffmpeg,'-v','error','-i',str(path),'-f','null','-'],capture_output=True,text=True)
        result['full_media_decode']=dict(status='PASS' if p.returncode==0 else 'FAIL',returncode=p.returncode,stderr=p.stderr)
        require(p.returncode==0,'MEDIA_DECODE_FAILED',p.stderr)
        result['audio_decode']='PASS_IF_PRESENT'
    elif chrome_binary():
        result['video_frame_decode']=validate_video(path)
    elif Path(MATLAB).is_file():
        target=root/f'{phase}_video_frames.json'
        matlab(dict(operation='media',input=str(path),output=str(target)),root,phase)
        result['video_frame_decode']=load(target)
        require(result['video_frame_decode']['status']=='PASS','MEDIA_DECODE_FAILED',result['video_frame_decode'])
    result['status']='PASS' if ffmpeg or (result['video_frame_decode'] and result['video_frame_decode']['status']=='PASS') else 'SKIP_DEPENDENCY'
    put(root/f'{phase}_media.json',result)
    return result


def prepare(input_path, kind, requested, output=None, max_chunks=256):
    source=Path(input_path).resolve();require(source.is_file(),'INPUT_FILE',source)
    require(kind in ('bytes','mp4'),'APPLICATION_KIND',kind)
    require(source.stat().st_size>0,'EMPTY_FILE_UNSUPPORTED','HLXAPPV1 requires positive original size')
    root=new_root(output,'app_prepare')
    try:
        resolved=prepare_profile(root,requested);q=resolved['phy']
        require(resolved['baseline'] and q['tbs_bytes']==p0.TB_SIZE,'APPLICATION_CONTRACT_UNSUPPORTED','HLXAPPV1 V3 application preset requires baseline PHY and 2688-byte TB; other TBS not supported')
        count=(source.stat().st_size+p0.PAYLOAD_CAPACITY-1)//p0.PAYLOAD_CAPACITY
        require(type(max_chunks) is int and 1<=count<=max_chunks<=4096,'APPLICATION_BUDGET',f'{count} chunks; maximum {max_chunks}')
        inputs=root/'application_inputs';inputs.mkdir();original=inputs/('original.mp4' if kind=='mp4' else 'original.bin')
        shutil.copyfile(source,original);content=original.read_bytes();digest=hashlib.sha256(content).hexdigest()
        media=media_validate(original,root,'input') if kind=='mp4' else None
        file_id=p0.FIXTURE_FILE_ID if digest==p0.FIXTURE_SHA256 else bytes.fromhex(digest[:32])
        tbs=[];jobs=[];lengths=[]
        for i in range(count):
            payload=content[i*p0.PAYLOAD_CAPACITY:(i+1)*p0.PAYLOAD_CAPACITY]
            raw=p0.pack_data_tb(payload,file_id=file_id,chunk_index=i,total_chunks=count,original_file_size=len(content))
            path=inputs/f'Chunk_{i}.tb';path.write_bytes(raw)
            tbs.append(descriptor(path,root));jobs.append(dict(path=str(path)));lengths.append(len(payload))
        wf=root/'waveforms';wf.mkdir()
        matlab(dict(operation='prepare',profile_dir=str(root/'profile'),inputs=jobs,output=str(wf)),root,'prepare_waveforms')
        waves=load(wf/'waveforms.json')['items'];require(len(waves)==count,'WAVEFORM_COUNT','encoder output count')
        app=dict(contract='HLXAPPV1_SHARED_RECEIPT_V3',kind=kind,file_id=file_id.hex(),size_bytes=len(content),sha256=digest,
            total_chunks=count,payload_lengths=lengths,transport_block_bytes=p0.TB_SIZE,payload_capacity=p0.PAYLOAD_CAPACITY,
            tbs=tbs,waveforms=[descriptor(wf/x['path'],root) for x in waves],input_media=media,
            original=descriptor(original,root),framing_source=descriptor(REPO/'scripts/helix_p0_protocol.py'))
        result=plan_document(requested,resolved,count,application=app)
        put(root/'plan.json',result);seal(root/'plan.json')
        return root
    except Exception as e:
        put(root/'FAILED.json',dict(error=str(e),scope=SCOPE,actual_tx_reservations=0));raise


def assemble(root, revision=None):
    root=Path(root).resolve()
    output=root/'application'/('assembly_'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S_%f'))
    output.parent.mkdir(exist_ok=True)
    campaign=p0.AtomicCampaign(output)
    try:
        m,s,analysis=validated_analysis(root,revision);app=m.get('application');q=m['phy']
        require(app and app['contract']=='HLXAPPV1_SHARED_RECEIPT_V3','APPLICATION_CONTRACT_UNSUPPORTED','prepare an HLXAPPV1 application plan first')
        require(q['tbs_bytes']==p0.TB_SIZE,'APPLICATION_CONTRACT_UNSUPPORTED','TBS differs from frozen HLXAPPV1')
        by_index={x['index']:x for x in m['inputs']};raw_tbs=[]
        for p in s['packets']:
            raw=checked(analysis,p['decoded_tb'],p0.TB_SIZE).read_bytes()
            b=p0.validate_transport_block(raw)
            require(b.classification=='data','PRIMING_IN_ASSEMBLER','priming cannot provide application bytes')
            require(b.header.chunk_index==by_index[p['packet_index']]['expected_chunk_index'],'ATTEMPT_CHUNK_MISMATCH','wire identity differs from expected source attempt')
            require(b.header.file_id.hex()==app['file_id'] and b.header.original_file_size==app['size_bytes'] and b.header.total_chunks==app['total_chunks'],'FILE_IDENTITY','decoded wire metadata differs from prepared file')
            raw_tbs.append(raw)
        blocks,duplicates=p0.collect_data_chunks(raw_tbs)
        for b in blocks:campaign.write_bytes(f'decoded_valid_tbs/Chunk_{b.header.chunk_index}.tb',b.raw)
        digest=m['public']['public_phy.mat']['sha256']
        expected=dict(file_id=app['file_id'],total_chunks=app['total_chunks'],original_file_size=app['size_bytes'],sha256=app['sha256'])
        profile=campaign.write_json('assembly_profile.json',dict(schema_version=1,profile_digest_identifier=digest,expected_file=expected))
        received=campaign.write_json('received_manifest.json',dict(schema_version=1,profile_digest_identifier=digest,analysis_summary_sha256=sha(analysis/'summary.json')))
        name='recovered.mp4' if app['kind']=='mp4' else 'recovered.bin'
        target=campaign.partial_directory/name
        p0.assemble_anti_copy(assembly_profile_path=profile,received_manifest_path=received,
            decoded_tbs_dir=campaign.partial_directory/'decoded_valid_tbs',output_path=target)
        require(sha(target)==app['sha256'],'OUTPUT_HASH','reassembly differs from expected file')
        media=media_validate(target,campaign.partial_directory,'output') if app['kind']=='mp4' else None
        receipt=dict(contract='HLXAPPV1_SHARED_RECEIPT_V3',status='OFFLINE_FILE_INTEGRITY_PASS',scope=SCOPE,
            run_manifest_sha256=sha(root/'manifest.json'),analysis_summary=descriptor(analysis/'summary.json',root),
            recovered=descriptor(target,campaign.partial_directory),file_sha256=sha(target),size_bytes=target.stat().st_size,
            unique_chunks=len(blocks),exact_duplicate_count=duplicates,media_validation=media,manual_playback='NOT_RUN',
            actual_tx_reservations=0,rf_p0_pass=False,live_mp4_pass=False)
        receipt_path=campaign.write_json('FILE_RECEIPT.json',receipt)
        seal(receipt_path)
        campaign.finalize_success(dict(scope=SCOPE,status='OFFLINE_FILE_INTEGRITY_PASS',actual_tx_reservations=0,rf_p0_pass=False,live_mp4_pass=False))
        return output
    except Exception as e:
        if not (campaign.partial_directory/'FAILED.json').exists():campaign.fail(failure_stage='shared_application_assembly',message=str(e))
        raise


def verify(root):
    root=Path(root).resolve();candidates=list((root/'application').glob('assembly_*/FILE_RECEIPT.json'))
    candidates=[p for p in candidates if not p.parent.name.endswith('.partial')]
    require(bool(candidates),'APPLICATION_NOT_COMPLETE','no successfully published FILE_RECEIPT')
    path=max(candidates,key=lambda p:p.stat().st_mtime_ns);r=sealed(path)
    m,s,a=validated_analysis(root,(root/r['analysis_summary']['path']).parent)
    checked(root,r['analysis_summary']);file=checked(path.parent,r['recovered'])
    require(r['run_manifest_sha256']==sha(root/'manifest.json') and r['file_sha256']==m['application']['sha256'],'APPLICATION_ASSOCIATION','output/run identity mismatch')
    require(file.stat().st_size==m['application']['size_bytes'],'OUTPUT_SIZE','file length')
    return path,r,file


def play(root,dry_run=False):
    receipt,r,file=verify(root)
    require(file.suffix=='.mp4','MEDIA_KIND','application is not MP4')
    require(r['media_validation'] and r['media_validation']['status']=='PASS','MEDIA_NOT_VALIDATED','video validation must pass first')
    player=shutil.which('ffplay') or shutil.which('xdg-open')
    require(player is not None,'PLAYBACK_DEPENDENCY','need ffplay or xdg-open')
    argv=[player,str(file)]
    if dry_run:return dict(status='PLAYBACK_NOT_EXECUTED',argv=argv,manual_playback='NOT_RUN')
    require(bool(os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')),'NO_GRAPHICAL_DESKTOP','cannot claim human playback')
    proc=subprocess.Popen(argv,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    result=dict(status='PLAYER_LAUNCH_REQUESTED',argv=argv,pid=proc.pid,manual_playback='UNCONFIRMED',file_sha256=sha(file))
    put(receipt.parent/f'play_request_{uuid.uuid4().hex}.json',result)
    return result
