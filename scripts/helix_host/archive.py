"""Exclusive run archives for synthetic, mock, and immutable historical replay."""
from __future__ import annotations
import array
import math
import shutil
import sys
from .common import *
from .profiles import validate_plan, plan as make_plan


def run(plan_path, output=None, mode='dry-run', replay=None, reference=True, authorization=None, _approved_live=None):
    plan_path=Path(plan_path).resolve();p=validate_plan(plan_path);q=p['resolved']['phy']
    if mode=='execute-live':
        from .live import run_approved
        return run_approved(plan_path,authorization,output)
    root=new_root(output,'run')
    try:
        for d in ('raw','transport','metadata','logs','observers','public','references','provenance'): (root/d).mkdir()
        shutil.copyfile(plan_path,root/'provenance/plan.json')
        for name in ('public_phy.mat','ptrs.mat','phy_contract.json'):
            src=checked(plan_path.parent,p['resolved']['artifacts'][name]);shutil.copyfile(src,root/'public'/name)
        inputs=[];transport=[];refs=[]
        if mode=='synthetic':
            require(q['tx_split']=='SPLIT7_2x' and q['rx_split']=='SPLIT7_2x','SYNTHETIC_CONTRACT_UNSUPPORTED','identity frequency-grid model requires TX7.2x/RX7.2x; other splits are not interchangeable')
            if p.get('application'):
                waveforms=p['application']['waveforms'];ref_tbs=p['application']['tbs']
            else:
                waveforms=[p['resolved']['artifacts']['canonical_waveform.bin']]*p['schedule']['measured']
                ref_tbs=[p['resolved']['artifacts']['canonical.tb']]*p['schedule']['measured']
            for index,(wf,tb) in enumerate(zip(waveforms,ref_tbs,strict=True)):
                path=checked(plan_path.parent,wf,q['grid_bytes'])
                x=array.array('h');x.frombytes(path.read_bytes())
                if sys.byteorder!='little':x.byteswap()
                ratio=q['tx_scale']/q['rx_scale']
                y=array.array('h',(int(math.copysign(math.floor(abs(v)/ratio+.5),v)) for v in x))
                if sys.byteorder!='little':y.byteswap()
                target=root/'raw'/f'Packet_{index}.bin';target.write_bytes(y.tobytes())
                inputs.append(dict(index=index,attempt_id=f'SYNTHETIC_{index}',expected_chunk_index=index if p.get('application') else None,
                    raw=descriptor(target,root),source_waveform_sha256=wf['sha256']))
                if reference:
                    source=checked(plan_path.parent,tb,q['tbs_bytes']);dest=root/'references'/f'Attempt_{index}.tb';shutil.copyfile(source,dest)
                    refs.append(dict(index=index,raw_sha256=sha(target),tb=descriptor(dest,root)))
                transport.append(dict(index=index,status='SYNTHETIC_FILE_COMPLETE',actual_received_bytes=None,actual_datagrams=None,pcap_kernel_drops=None,uart_errors=None))
            provenance='SYNTHETIC_DIGITAL_PATH_STIMULUS'
        elif mode=='replay':
            source=Path(replay).resolve()
            if (source/'engine/manifest.json').is_file():source=source/'engine'
            original=load(source/'manifest.json');orig=original['phy']
            for field in ('modulation','n_re','rx_split','tx_split','bandwidth_mode'):
                require(orig.get(field)==q[field],'REPLAY_PROFILE_CONFLICT',field)
            require(original['rf']['center_frequency_mhz']==p['resolved']['rf']['center_frequency_mhz'],'REPLAY_PROFILE_CONFLICT','RF center')
            for field in ('expected_rx_bytes_per_packet','rx_bytes_per_packet'):
                require(original['capture'][field]==q['expected_rx_bytes'],'REPLAY_PROFILE_CONFLICT',field)
            files=sorted((source/'raw').glob('Packet_*.bin'),key=lambda x:int(x.stem.split('_')[1]))
            require(len(files)==p['schedule']['measured'],'REPLAY_COUNT','plan/capture count mismatch')
            shutil.copyfile(source/'manifest.json',root/'provenance/source_manifest.json')
            for path in files:
                index=int(path.stem.split('_')[1]);require(path.stat().st_size==q['expected_rx_bytes'],'CAPTURE_SIZE',path)
                dest=root/'raw'/path.name;shutil.copyfile(path,dest)
                inputs.append(dict(index=index,attempt_id=f'LIVE_{index}' if _approved_live else f'HISTORICAL_{index}',expected_chunk_index=index if _approved_live and p.get('application') else None,raw=descriptor(dest,root)))
                tp=source/'transport'/f'Packet_{index}_transport.json'
                record=dict(index=index,status='HISTORICAL_CAPTURE_FILE',actual_received_bytes=None,actual_datagrams=None,pcap_kernel_drops=None,uart_errors=None)
                if tp.is_file():
                    shutil.copyfile(tp,root/'transport'/tp.name);record['original_transport']=descriptor(root/'transport'/tp.name,root)
                transport.append(record)
            provenance='NEW_LIVE_CAPTURE' if _approved_live else 'HISTORICAL_CAPTURE_REPLAY'
        else:
            require(mode in ('dry-run','mock'),'RUN_MODE',mode)
            provenance='DRY_RUN_NO_CAPTURE' if mode=='dry-run' else 'MOCK_NO_CAPTURE'
        public={name:descriptor(root/'public'/name,root) for name in ('public_phy.mat','ptrs.mat','phy_contract.json')}
        manifest=dict(schema_version=6,contract='HELIX_RUN_ARCHIVE_V1',experiment_name='HELIX_HOST_OPERATOR',dry_run=not bool(_approved_live),
            scope='LIVE_CAPTURE_PENDING_ANALYSIS' if _approved_live else SCOPE,provenance_kind=provenance,actual_tx_reservations=_approved_live['actual_tx_reservations'] if _approved_live else 0,hardware_accessed=bool(_approved_live),
            requested=p['requested'],resolved=p['resolved'],phy=q,rf=p['resolved']['rf'],
            capture=dict(status='complete' if inputs else 'NO_DATA',requested_packets=p['schedule']['measured'],received_packets=len(inputs),
                expected_rx_bytes_per_packet=q['expected_rx_bytes'],rx_bytes_per_packet=q['expected_rx_bytes'],
                actual_datagrams=None,actual_tx_reservations=0,meaning='archive file accounting, not network measurements'),
            plan=descriptor(root/'provenance/plan.json',root),public=public,inputs=inputs,transport_results=transport,
            post_decode_references=refs,application=p.get('application'),
            execution=dict(mode=mode,planned=p['schedule'],actual_tx_reservations=0,priming='NOT_EXECUTED_OFFLINE',barrier_observed=False),
            observers=dict(pcap=None,uart=None,nic_counters=None,kernel_network_counters=None))
        if _approved_live:
            manifest['acquisition_outcome']=_approved_live
            manifest['capture']['actual_tx_reservations']=_approved_live['actual_tx_reservations']
            manifest['execution'].update(actual_tx_reservations=_approved_live['actual_tx_reservations'],priming='EXECUTED_RX_DISABLED',barrier_observed=True)
            manifest['observers']=_approved_live.get('observers',{'status':'SEE_ACQUISITION_ARCHIVE'})
        if mode=='replay':manifest['source_manifest']=descriptor(root/'provenance/source_manifest.json',root)
        put(root/'manifest.json',manifest);seal(root/'manifest.json')
        put(root/'execution_outcome.json',dict(status='ARCHIVED_LIVE' if _approved_live else 'ARCHIVED_OFFLINE',provenance_kind=provenance,actual_tx_reservations=manifest['actual_tx_reservations'],hardware_accessed=bool(_approved_live)))
        return root
    except Exception as e:
        put(root/'FAILED.json',dict(error=str(e),actual_tx_reservations=_approved_live['actual_tx_reservations'] if _approved_live else 0,hardware_accessed=bool(_approved_live)));raise


def validate_run(root, *, check_references=True):
    root=Path(root).resolve();m=sealed(root/'manifest.json')
    require(m['contract']=='HELIX_RUN_ARCHIVE_V1','RUN_CONTRACT',root)
    q=m['phy'];require(q==m['resolved']['phy'],'PROFILE_CONFLICT','manifest/resolved PHY')
    frozen=load(checked(root,m['plan']))
    require(frozen['resolved']==m['resolved'] and frozen['application']==m['application'],'PROFILE_CONFLICT','frozen plan/manifest')
    for desc in m['public'].values():checked(root,desc)
    require(load(checked(root,m['public']['phy_contract.json']))==q,'PROFILE_CONFLICT','public PHY contract/manifest')
    indices=[];ids=[]
    for entry in m['inputs']:
        checked(root,entry['raw'],q['expected_rx_bytes']);indices.append(entry['index']);ids.append(entry['attempt_id'])
    require(len(set(indices))==len(indices) and len(set(ids))==len(ids),'ATTEMPT_MAPPING','duplicate acquisition identity')
    for row in m['post_decode_references'] if check_references else []:
        require(any(x['index']==row['index'] and x['raw']['sha256']==row['raw_sha256'] for x in m['inputs']),'REFERENCE_ASSOCIATION','unpaired BER reference')
        checked(root,row['tb'],q['tbs_bytes'])
    return m


def import_history(source, output=None):
    source=Path(source).resolve()
    if (source/'engine/manifest.json').is_file():source=source/'engine'
    m=load(source/'manifest.json');q=m['phy']
    require(q['rx_split']=='SPLIT7_2x','LEGACY_DISPATCH_REQUIRED',q['rx_split'])
    requested=dict(profile='exact4900_bwlow',modulation=q['modulation'],n_re=q['n_re'],tx_split=q['tx_split'],rx_split=q['rx_split'])
    root=new_root(output,'historical_replay')
    pp=make_plan(requested,root/'derived_plan',measured=len(list((source/'raw').glob('Packet_*.bin'))))
    return run(pp/'plan.json',root/'run',mode='replay',replay=source,reference=False)
