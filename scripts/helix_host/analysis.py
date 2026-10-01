"""Manifest-driven decode dispatch and shared, hash-bound analysis receipts."""
from __future__ import annotations
import math
import shutil
import subprocess
import sys
from .common import *
from .archive import validate_run, import_history


def finite(value):
    return value if isinstance(value,(int,float)) and math.isfinite(value) else None

def decode(root):
    root=Path(root).resolve()
    if not (root/'manifest.json').exists() and (root/'engine/manifest.json').is_file():root=root/'engine'
    if load(root/'manifest.json').get('contract')!='HELIX_RUN_ARCHIVE_V1':
        if load(root/'manifest.json')['phy']['rx_split']!='SPLIT7_2x':return legacy_decode(root)
        root=import_history(root)
    m=validate_run(root);q=m['phy']
    if q['rx_split']=='SPLIT6':return split6_archive(root,m)
    require(q['rx_split']=='SPLIT7_2x','DECODE_BACKEND_UNSUPPORTED',q['rx_split'])
    for name,h in m['resolved']['backend_identities'].items():require(sha(REPO/name)==h,'BACKEND_CHANGED',name)
    first=root/'analysis/split7_2x'
    out=first if not first.exists() else root/'analysis/revisions'/('decode_'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S_%f'))
    out.mkdir(parents=True,exist_ok=False)
    try:
        # Controlled receive-only copy: no relocation of source or historical evidence.
        work=out/'receiver';public=work/'public';public.mkdir(parents=True)
        for name in ('public_phy.mat','ptrs.mat'):
            shutil.copyfile(checked(root,m['public'][name]),public/name)
        entries=[]
        for entry in m['inputs']:
            target=work/f"Grid_{entry['index']}.bin";shutil.copyfile(checked(root,entry['raw']),target)
            entries.append(dict(index=entry['index'],attempt_id=entry['attempt_id'],path=str(target),sha256=sha(target)))
        if entries:
            matlab(dict(operation='decode',public_dir=str(public),phy=q,inputs=entries,output=str(out)),out,'decode')
            backend=load(out/'backend_summary.json')
        else:backend=dict(configuration=q,packets=[])
        packets=backend['packets'];require(len(packets)==len(entries),'DECODE_COUNT','decoder dropped attempts')
        refs={x['index']:x for x in m['post_decode_references']};inputs={x['index']:x for x in m['inputs']}
        for packet in packets:
            i=packet['packet_index'];source=inputs[i]
            require(packet['raw_sha256']==source['raw']['sha256'] and packet['attempt_id']==source['attempt_id'],'ATTEMPT_MAPPING','decoder/source identity')
            packet['ber']=None;packet['wrong_bits']=None
            packet['cfo_hz']=None;packet['cfo_reason']='BW_LOW conversion not established'
            packet['raw_constellation_stage']='Raw / pre-equalization grid'
            packet['snr_db']=None;packet['snr_definition']='N/A physical calibrated SNR; estimator unit-signal assumption separately labeled'
            if packet['status']=='decoded':
                raw=checked(out,packet['decoded_tb'],q['tbs_bytes']).read_bytes()
                if i in refs:
                    ref=checked(root,refs[i]['tb'],q['tbs_bytes']).read_bytes()
                    wrong=sum((a^b).bit_count() for a,b in zip(raw,ref,strict=True))
                    packet['wrong_bits']=wrong;packet['ber']=wrong/q['tbs_bits']
                    packet['ber_reference_sha256']=refs[i]['tb']['sha256']
                packet['evm_rms_percent']=finite(packet.get('evm_rms_percent'))
                packet['dmrs_correlation']=finite(packet.get('dmrs_correlation'))
                packet['channel_identity']=descriptor(out/packet['channel_product'],out)
        complete=len(packets)==m['capture']['requested_packets'] and bool(packets)
        passed=complete and all(x['status']=='decoded' and x['crc_pass'] and x['code_block_crc_errors']==[0]*q['code_blocks'] and x['nr_tb_crc_pass'] for x in packets)
        result=dict(contract='HELIX_ANALYSIS_V1',scope=SCOPE,provenance_kind=m['provenance_kind'],
            run_manifest_sha256=sha(root/'manifest.json'),plan_sha256=m['plan']['sha256'],
            backend=descriptor(REPO/'matlab/helix_host_backend.m'),
            configuration={**q,'expected_grid_bytes':q['expected_rx_bytes'],'grid_scaling':q['rx_scale']},
            transport_status='ARCHIVE_COMPLETE' if complete else 'NO_DATA_OR_INCOMPLETE',
            network_transport_status='N/A_OFFLINE' if m['provenance_kind']!='HISTORICAL_CAPTURE_REPLAY' else 'SEE_ORIGINAL_TRANSPORT_EVIDENCE',
            decode_status='PASS' if passed else ('NO_DATA' if not packets else 'FAIL'),
            signal_analysis_status='AVAILABLE' if any(x['status']=='decoded' for x in packets) else 'N/A',
            payload_verification_status='NOT_ASSEMBLED' if m.get('application') else ('BIT_EXACT' if passed and refs and all(x.get('ber')==0 for x in packets) else 'N/A'),
            packets=packets,actual_tx_reservations=0,actual_datagrams=None,pcap=None,uart=None,
            application_contract='HLXAPPV1_SHARED_RECEIPT_V3' if m.get('application') else None,
            reference_used_for_decoding=False,reference_used_only_for_post_decode_ber=bool(refs))
        result['preview']=preview_plot(root,out,m,packets)
        put(out/'summary.json',result);seal(out/'summary.json')
        put(out/'ANALYSIS_RECEIPT.json',dict(contract='HELIX_ANALYSIS_RECEIPT_V1',summary=descriptor(out/'summary.json',root),
            run_manifest_sha256=sha(root/'manifest.json'),decode_status=result['decode_status']))
        (out/'report.txt').write_text(terminal_summary(result)+'\n')
        return out
    except Exception as e:
        put(out/'FAILED.json',dict(error=str(e),scope=SCOPE));raise


def terminal_summary(s):
    lines=[f"{s['scope']} | transport={s['transport_status']} | decode={s['decode_status']} | signal={s['signal_analysis_status']} | payload={s['payload_verification_status']}"]
    for p in s.get('packets',[]):
        val=lambda k:'N/A' if p.get(k) is None or p.get(k)==[] else str(p[k])
        cb=p.get('code_block_crc_errors');cb_text=f"{sum(x==0 for x in cb)}/{len(cb)}" if isinstance(cb,list) and cb else 'N/A'
        tb=p.get('nr_tb_crc_pass',p.get('crc_pass','N/A'))
        lines.append(f"grid {p['packet_index']}: CB={cb_text} TB={tb} CRC={p.get('crc_pass','N/A')} BER={val('ber')} DMRS={val('dmrs_correlation')} EVM={val('evm_rms_percent')}% [{p.get('evm_stage','N/A')}] CFO=N/A")
    return '\n'.join(lines)


def validated_analysis(root, revision=None):
    root=Path(root).resolve();m=validate_run(root,check_references=False)
    if revision:
        out=Path(revision).resolve();require(out.is_relative_to(root/'analysis'),'ANALYSIS_PATH',out)
    else:
        receipts=list((root/'analysis').rglob('ANALYSIS_RECEIPT.json'))
        require(bool(receipts),'ANALYSIS_MISSING','run decode first')
        out=max(receipts,key=lambda p:p.stat().st_mtime_ns).parent
    s=sealed(out/'summary.json');q=m['phy']
    require(s['run_manifest_sha256']==sha(root/'manifest.json') and s['plan_sha256']==m['plan']['sha256'],'ANALYSIS_ASSOCIATION','manifest/plan identity changed')
    require(s['configuration']['tbs_bits']==q['tbs_bits'] and s['configuration']['code_blocks']==q['code_blocks'],'ANALYSIS_ASSOCIATION','decoder contract mismatch')
    require(s['decode_status']=='PASS','DECODE_NOT_PASS',s['decode_status'])
    require(len(s['packets'])==len(m['inputs']),'ATTEMPT_MAPPING','missing decoded attempts')
    by_index={p['packet_index']:p for p in s['packets']}
    require(len(by_index)==len(s['packets']),'ATTEMPT_MAPPING','duplicate decoder index')
    for source in m['inputs']:
        p=by_index.get(source['index']);require(p is not None,'ATTEMPT_MAPPING','missing index')
        require(p['attempt_id']==source['attempt_id'] and p['raw_sha256']==source['raw']['sha256'],'ATTEMPT_MAPPING','grid/TB/source mismatch')
        require(p['crc_pass'] is True and p['nr_tb_crc_pass'] is True and p['nr_tb_crc_remainder']==0 and p['code_block_crc_errors']==[0]*q['code_blocks'],'NR_CRC_FAILED','actual CB/TB result not pass')
        checked(out,p['decoded_tb'],q['tbs_bytes'])
    return m,s,out


def legacy_decode(source):
    """Read-only historical dispatch; output always in a new derived archive."""
    m=load(source/'manifest.json');split=m['phy']['rx_split']
    require(split in ('SPLIT6','SPLIT8'),'DECODE_BACKEND_UNSUPPORTED',split)
    root=new_root(kind='legacy_replay');capture=root/'capture';capture.mkdir();(capture/'raw').mkdir()
    shutil.copyfile(source/'manifest.json',capture/'source_manifest.json')
    expected=m['capture']['expected_rx_bytes_per_packet']
    require(expected==m['capture']['rx_bytes_per_packet'],'RX_CONTRACT_CONFLICT','legacy manifest expected sizes disagree')
    raw=[]
    for p in (source/'raw').glob('Packet_*.bin'):
        require(p.stat().st_size==expected,'CAPTURE_SIZE',p)
        shutil.copyfile(p,capture/'raw'/p.name);raw.append(descriptor(capture/'raw'/p.name,root))
    if split=='SPLIT6':
        ref=Path(m['waveforms']['mat_reference'])
        if not ref.is_absolute():ref=REPO/ref
        expected_hash=m.get('control',{}).get('provenance',{}).get('mat_reference_sha256')
        require(expected_hash and sha(ref)==expected_hash,'REFERENCE_IDENTITY','legacy MAT must be manifest pinned')
        shutil.copyfile(ref,capture/'public_and_legacy_reference.mat')
        m['waveforms']['mat_reference']=str(capture/'public_and_legacy_reference.mat')
    put(capture/'manifest.json',m)
    out=root/'analysis';out.mkdir()
    if split=='SPLIT6':
        matlab(dict(operation='legacy_split6',input=str(capture),output=str(out)),root,'legacy_decode')
    else:
        require(expected==123792,'RX8_CONTRACT_UNSUPPORTED','existing bounded RX8 analyzer requires 123792 bytes')
        code=subprocess.run([sys.executable,str(REPO/'scripts/analyze_rx8_visibility.py'),str(capture),'--output-dir',str(out)],capture_output=True,text=True)
        (root/'backend.stdout').write_text(code.stdout);(root/'backend.stderr').write_text(code.stderr)
        require(code.returncode==0,'BACKEND_FAILED','RX8 visibility analyzer')
    legacy_packets=load(out/'summary.json').get('packets',[]) if split=='SPLIT6' else []
    legacy_status=('PASS' if all(p.get('crc_pass') for p in legacy_packets) else 'FAIL') if legacy_packets else 'NO_DATA'
    result=dict(contract='HELIX_LEGACY_ANALYSIS_V1',scope=SCOPE,provenance_kind='HISTORICAL_CAPTURE_REPLAY',
        source_manifest=descriptor(source/'manifest.json'),raw=raw,rx_split=split,
        transport_status='ARCHIVE_COMPLETE' if raw else 'NO_DATA',decode_status=legacy_status if split=='SPLIT6' else 'N/A_NO_TB_DECODER',
        signal_analysis_status='N/A' if split=='SPLIT6' else 'AVAILABLE',payload_verification_status='N/A',
        ber=None,ber_reason='legacy reference not independently paired per attempt; normalized BER withheld',
        actual_tx_reservations=0,actual_datagrams=None,pcap=None,uart=None,
        packets=[dict(packet_index=p['packet_index'],crc_pass=p.get('crc_pass'),ber=None) for p in legacy_packets])
    put(out/'normalized_summary.json',result)
    return out


def split6_archive(root,m):
    """Same dispatcher, existing RX6 analyzer, controlled legacy manifest copy."""
    out=root/'analysis'/('split6_'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S_%f'))
    work=out/'receiver';(work/'raw').mkdir(parents=True)
    source=m['resolved']['source_identities']['public_source'];ref=Path(source['path'])
    require(sha(ref)==source['sha256'],'REFERENCE_IDENTITY','RX6 legacy MAT changed')
    shutil.copyfile(ref,work/'legacy_reference.mat')
    for e in m['inputs']:shutil.copyfile(checked(root,e['raw']),work/'raw'/f"Packet_{e['index']}.bin")
    legacy=dict(schema_version=5,phy=m['phy'],rf=m['rf'],capture=m['capture'],
        waveforms=dict(mat_reference=str(work/'legacy_reference.mat')),
        control=dict(provenance=dict(mat_reference_sha256=source['sha256'])))
    put(work/'manifest.json',legacy)
    matlab(dict(operation='legacy_split6',input=str(work),output=str(out)),out,'legacy_decode')
    backend=load(out/'summary.json')
    packets=backend.get('packets',[])
    result=dict(contract='HELIX_LEGACY_ANALYSIS_V1',scope=SCOPE,provenance_kind=m['provenance_kind'],
        run_manifest_sha256=sha(root/'manifest.json'),rx_split='SPLIT6',
        transport_status='ARCHIVE_COMPLETE' if packets else 'NO_DATA',
        decode_status=('PASS' if all(p.get('crc_pass') for p in packets) else 'FAIL') if packets else 'NO_DATA',
        signal_analysis_status='N/A',payload_verification_status='N/A',ber=None,
        ber_reason='legacy reference not independently paired; normalized BER withheld',
        backend=descriptor(REPO/'matlab/analyze_runner_split6.m'),actual_tx_reservations=0,actual_datagrams=None,
        packets=[dict(packet_index=p['packet_index'],crc_pass=p.get('crc_pass'),ber=None) for p in packets])
    put(out/'normalized_summary.json',result)
    return out


def preview_plot(root,out,m,packets):
    """Render existing raw/channel products. No metrics or decoded bytes change."""
    decoded=next((p for p in packets if p['status']=='decoded'),None)
    if decoded is None:return None
    try:
        import numpy as np
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        sys.path.insert(0,str(REPO/'tools/helix_live_monitor/python'))
        from helix_monitor.canonical import CanonicalReaders
        reader=CanonicalReaders();products=reader.mat(out/decoded['channel_product'])
        source=next(e for e in m['inputs'] if e['index']==decoded['packet_index'])
        lanes=np.fromfile(checked(root,source['raw']),dtype='<i2').reshape(-1,4)
        values=(lanes[:,:2].reshape(-1).astype(float)+1j*lanes[:,2:].reshape(-1))/m['phy']['rx_scale']
        grid=values.reshape(tuple(m['phy']['grid_dimensions']),order='F')
        cfr=np.asarray(products['estChannelGrid']).squeeze();eq=np.asarray(products['equalizedPDSCH']).reshape(-1)
        fig,axes=plt.subplots(2,3,figsize=(13,7),constrained_layout=True)
        axes[0,0].imshow(np.abs(grid),origin='lower',aspect='auto');axes[0,0].set(title='Raw frequency grid |IQ|',xlabel='OFDM symbol',ylabel='subcarrier')
        axes[0,1].plot(np.abs(grid).mean(axis=0));axes[0,1].set(title=f'Symbol mean magnitude; grid mean={np.abs(grid).mean():.4g}',xlabel='OFDM symbol')
        axes[0,2].plot(values.real[::4],values.imag[::4],'.',ms=1);axes[0,2].set(title='Raw / pre-equalization constellation')
        axes[1,0].plot(np.abs(cfr).mean(axis=1));axes[1,0].set(title='Host DMRS CFR magnitude (mean over symbols)')
        axes[1,1].plot(np.angle(cfr[:,0]));axes[1,1].set(title='Host DMRS CFR phase (symbol 0)',ylabel='radians')
        axes[1,2].plot(eq.real,eq.imag,'.',ms=1);axes[1,2].set(title='Equalized PDSCH constellation')
        fig.suptitle(m['provenance_kind']+' | '+SCOPE)
        path=out/'signal_preview.png';fig.savefig(path,dpi=130);plt.close(fig)
        return descriptor(path,out)
    except (ImportError,ValueError,OSError,KeyError) as e:
        return dict(status='SKIP',reason=str(e))
