"""Fresh HMS/HPR/HDTX/HMW C actor on the retained one-DMA LWE full top."""
from pathlib import Path
import difflib
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes


def prepare_mixed(root,pins,inputs):
    from .legacy_completion_model import prepare_legacy_event
    original,_=prepare_legacy_event(root,pins,inputs)
    text=original.read_text().replace('legacy_completion_tb','ps_mixed_tb');fixture=root/'ps_mixed_tb.sv';atomic_bytes(fixture,text.encode())
    diff=root/'MIXED_FIXTURE.diff';atomic_bytes(diff,''.join(difflib.unified_diff(original.read_text().splitlines(True),text.splitlines(True))).encode())
    b=load(PROJECT/'results/mixed_supervisor_validation_001/ACCEPTED_NATIVE.json');r=load(checked(b['receipt']));checked(r['binary'])
    for name in ['ps_mixed_supervisor.c','ps_mixed_supervisor.h','mixed_wire_source.c','mixed_wire_source.h','ps_rx_dispatch.c','dma_rx_owner.c','dma_tx_owner.c','wire_event_source.c','legacy_wire_source.c']:
        rel='src/helix_isac/transport/native/'+name
        assert (Path(b['receipt']['path']).parent/'source_archive'/rel).read_bytes()==(root/'source_archive'/rel).read_bytes()
    atomic_json(root/'MIXED_NATIVE_INPUT.json',dict(binary=r['binary'],receipt=b['receipt'],saved_csr_or_control_replay_used=False,
        preparation_prefix_retained_binaries_are_not_the_mixed_actor=True,actual_actor_library='one combined HPR/HMS/HDTX/HMW/HWE/HLE library',csr_base_assigned=False,gic_installed=False))
    actor=root/'source_archive/tests/ps_mixed_native_checks.py';pins.extend([b['receipt'],r['binary']]);inputs.extend(descriptor(p) for p in [fixture,diff,actor,root/'MIXED_NATIVE_INPUT.json'])
    return fixture,actor


def analyze_mixed(root):
    from .legacy_completion_model import analyze_legacy_event
    analyze_legacy_event(root);q=load(root/'QA.json');m=load(root/'MIXED_C_QA.json');n=load(root/'NATIVE_QA.json');c=load(root/'LEGACY_WIRE_C_QA.json')
    assert m['status']=='PASS_FRESH_MIXED_HMS_HPR_HDTX_HMW_HWE_LWE_FULL_TOP'
    assert m['final'][:12]==[1,1,1,0,9,0,9,10,9,9,9,0]
    assert m['owner_prefixes']==[[i,i,i+1,i,i,i] for i in range(1,10)]
    assert m['mac_events_and_csr_are_fresh'] and m['actual_hms_hpr_hdtx_hmw_hwe_hle_c']
    for job in n['jobs']:
        rows=n['source_rows'][job['first_row']-1:job['last_row']]
        reads=[v for v in rows if v['kind']==1 and 512<=v['offset']<608]
        assert len(reads)==24 and all(v['mixed_owner_before_access'][:2]==[2,3] for v in reads)
        ack=[v for v in rows if (v['kind'],v['offset'],v['value'])==(2,32,5)]
        assert len(ack)==1 and ack[0]['mixed_owner_before_access'][0]==1
    assert all(v['mixed_owner_before_access'][:2]==[2,3] for v in c['immutable_commit_reads'])
    ack=[v for v in c['source_rows'] if (v['kind'],v['offset'],v['value'])==(43,32,5)]
    assert len(ack)==1 and ack[0]['mixed_owner_before_access']==[1,3,5,6]
    q.update(status='PASS_FRESH_MIXED_SUPERVISOR_SINGLE_DMA_FULL_FFT_MAC',mixed_c=descriptor(root/'MIXED_C_QA.json'),mixed_supervisor_integrated=True,
        hpr_hdtx_hmw_hwe_hle_single_actor=True,rx_control_global_tx_sequences_explicit=True,hardware_dma_quiescence_qualified=False,mixed_fulltop_fault_matrix_qualified=False)
    atomic_json(root/'QA.json',q)
