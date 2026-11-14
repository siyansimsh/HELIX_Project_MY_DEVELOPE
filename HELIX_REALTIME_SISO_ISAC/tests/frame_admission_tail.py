"""Only fully admitted bytes reach the retained C parser and SM observer."""
import ctypes as C
import shutil
from helix_isac.storage import load,checked,descriptor,atomic_json,atomic_bytes
from wire_event_checks import diagnostic


def run_fault(root,bridge,lib,fixture,supervisor,source,control,prefix):
    cfg=load(root/'ADMISSION_INPUT.json');case=cfg['case'];work=root/'work'
    normal=root/'normal_work';normal.mkdir()
    for name in ['COUNTS.json','AXIS.tsv','XGMII.hex','TAP.hex','OWNERS.tsv','HRT_ACCEPT.tsv','TARGET.tsv','PS.tsv']:shutil.copyfile(work/name,normal/name)
    first=len(bridge.rows)
    for row in cfg['recovery_frames']:bridge.access(30,row['index'],row['words'])
    raw=(work/'EXTRA_PS.hex').read_bytes();fields=[tuple(int(v,16) for v in line.split()) for line in raw.decode().splitlines()]
    payload=b''.join(d.to_bytes(8,'little')[:keep.bit_count()] for d,keep,last,user in fields)
    expected=bytes.fromhex(cfg['good_ps_payload_hex']);assert payload==expected and not any(user for d,keep,last,user in fields)
    lengths=[int(line.split()[-1]) for line in (work/'ADMISSION_PS.tsv').read_text().splitlines()]
    assert lengths and all(value==len(payload) for value in lengths) and len(lengths)==len(fields)
    atomic_bytes(root/'EXTRA_GOOD_PS.hex',raw);atomic_bytes(root/'EXTRA_GOOD_PS.bin',payload)
    b=load(root/'LEGACY_INPUT.json');legacy=C.CDLL(str(checked(b['binary'])))
    legacy.hcp_run_legacy.argtypes=[C.c_void_p,C.c_size_t];legacy.hc_host_reset.restype=None
    legacy.hc_host_result.argtypes=[C.POINTER(C.c_uint64),*([C.POINTER(C.c_uint32)]*3)]
    legacy.hc_host_reset();assert legacy.hcp_run_legacy(payload,len(payload))==0
    address=C.c_uint64();reply=C.c_uint32();reads=C.c_uint32();replies=C.c_uint32()
    assert legacy.hc_host_result(C.byref(address),C.byref(reply),C.byref(reads),C.byref(replies))==0
    assert (address.value,reply.value,reads.value,replies.value)==(6,0xcafe0006,1,1)
    bridge.access(31,case,reply.value)
    atomic_json(root/'EXTRA_LEGACY_C_QA.json',dict(status='PASS_ADMITTED_COMPLETE_PS_TO_ORIGINAL_C',binary=b['binary'],payload=descriptor(root/'EXTRA_GOOD_PS.bin'),
        observed_words=descriptor(root/'EXTRA_GOOD_PS.hex'),actual_received_length=len(payload),admitted_lengths=lengths,value=reply.value,
        model_recovery=descriptor(work/'EXTRA_RECOVERY.json'),device_access_is_host_stub=True,saved_reply_used=False))
    bridge.access(40);row=cfg['rf_good'];bridge.access(41,row['index'],row['words'])
    pending=control(1,1,20,expected=0x46434731,complete=False);job=prefix+1
    assert pending['job']==job and [lib.hdd_info(fixture,i) for i in [4,5,10,11]]==[prefix,0,0,1]
    bridge.access(23,case,job);bank_pin=descriptor(work/'FAULT_BANK.json');bank=load(checked(bank_pin))
    assert bank['completed']==cfg['owner_prefix'] and bank['fault_irq_ps']==bank['snapshot_valid_ps']==1
    before=len(bridge.rows);assert lib.hds_stop(supervisor)<0
    final=[lib.hdd_info(fixture,i) for i in [0,1,2,4,5,10,11]];assert final==[5,6,4,prefix,1,1,0] and len(bridge.rows)==before
    for operation in [lib.hds_arm,lib.hds_step]:assert operation(supervisor)<0
    assert lib.hds_wire_event(supervisor,777,job,1)<0 and len(bridge.rows)==before
    bridge.access(24,case,prefix)
    atomic_json(root/'FAULT_C_QA.json',dict(status='PASS_WHOLE_FRAME_PS_RF_ADMISSION_AND_PENDING_C_ABORT',case=case,normal_prefix=prefix,pending=pending,
        hardware_bank=bank_pin,source_rows=bridge.rows[first:],source_final=diagnostic(lib,source),final_owner_states=final,stop_added_ps_callbacks=0,
        late_success_rejected=True,hds_stop_reason='HDS_CANCEL_EXISTING_API',hardware_cause_is_separate=True,legacy_recovery=descriptor(root/'EXTRA_LEGACY_C_QA.json'),
        fake_dma_and_cache=True,physical_irq_gic_or_cpu_abort_executed=False,hardware_accessed=False))
