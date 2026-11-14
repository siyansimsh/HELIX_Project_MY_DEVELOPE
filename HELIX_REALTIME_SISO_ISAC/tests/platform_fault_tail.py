"""Same-run deferred C stop after actual top IRQ and atomic fenced bank."""
import ctypes as C
import shutil
from helix_isac.storage import load,checked,descriptor,atomic_json
from wire_event_checks import diagnostic


def run_fault(root,bridge,lib,fixture,supervisor,source,control,prefix):
    case=load(root/'FAULT_INPUT.json')['case'];work=root/'work'
    normal=root/'normal_work';normal.mkdir()
    for name in ['COUNTS.json','AXIS.tsv','XGMII.hex','TAP.hex','OWNERS.tsv','HRT_ACCEPT.tsv','TARGET.tsv','PS.tsv']:
        shutil.copyfile(work/name,normal/name)
    first=len(bridge.rows)
    pending=control(1,1,20,expected=0x46434731,complete=False)
    job=prefix+1;assert pending['job']==job
    assert [lib.hdd_info(fixture,index) for index in [4,5,10,11]]==[prefix,0,0,1]
    assert diagnostic(lib,source)['retired']==prefix
    bridge.access(23,case,job)
    bank_pin=descriptor(work/'FAULT_BANK.json');bank=load(checked(bank_pin))
    assert bank['fault_irq_ps']==bank['snapshot_valid_ps']==1
    assert bank['completed']==([8,4,12] if case==0 else [1,0,0])
    before=len(bridge.rows);assert lib.hds_stop(supervisor)<0
    # Existing HDS_CANCEL is the actor's stop reason. Preserve the hardware's
    # independent cause bank; do not relabel CANCEL as a hardware root cause.
    final=[lib.hdd_info(fixture,index) for index in [0,1,2,4,5,10,11]]
    assert final==[5,6,4,prefix,1,1,0]
    assert len(bridge.rows)==before
    for operation in [lib.hds_arm,lib.hds_step]:assert operation(supervisor)<0
    assert lib.hds_wire_event(supervisor,777,job,1)<0 and len(bridge.rows)==before
    bridge.access(24,case,prefix)
    atomic_json(root/'FAULT_C_QA.json',dict(status='PASS_IRQ_SNAPSHOT_TO_SINGLE_ACTOR_STOP_PENDING_HRT',case=case,normal_prefix=prefix,pending=pending,
        hardware_bank=bank_pin,source_rows=bridge.rows[first:],source_final=diagnostic(lib,source),final_owner_states=final,
        stop_added_ps_callbacks=0,late_success_rejected=True,hds_stop_reason='HDS_CANCEL_EXISTING_API',hardware_cause_is_separate=True,
        fake_dma_and_cache=True,physical_irq_gic_or_cpu_abort_executed=False,hardware_accessed=False))
