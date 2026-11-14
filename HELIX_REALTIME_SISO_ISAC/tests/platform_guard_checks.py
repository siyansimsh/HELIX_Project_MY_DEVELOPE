"""Fresh PS-domain fault CSR callbacks and deferred single-actor stop."""
import ctypes as C
import shutil
from helix_isac.storage import load,checked,descriptor,atomic_json,atomic_bytes
from test_platform_fault_guard import Diagnostic
from wire_event_checks import READ,WRITE,diagnostic


class PlatformGuard:
    def __init__(self,root,bridge,lib,supervisor):
        self.root=root;self.bridge=bridge;self.lib=lib
        lib.hpf_size.restype=C.c_size_t
        lib.hpf_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_uint32,type(bridge.now),READ,WRITE,C.c_void_p]
        for name in ['hpf_bind','hpf_poll','hpf_arm','hpf_step']:getattr(lib,name).argtypes=[C.c_void_p,C.c_uint64]
        lib.hpf_stop.argtypes=[C.c_void_p];lib.hpf_diagnostics.argtypes=[C.c_void_p,C.POINTER(Diagnostic)]
        self.state=C.create_string_buffer(lib.hpf_size());self.read=READ(self._read);self.write=WRITE(self._write)
        assert lib.hpf_init(self.state,len(self.state),supervisor,128,bridge.now,self.read,self.write,None)==0
        assert lib.hpf_bind(self.state,self.deadline())==0
    def deadline(self):return self.bridge.cycle*64//10000+25000
    def _read(self,_,offset,deadline,out):
        try:data,response=self.bridge.access(44,offset);out[0]=data;return 0 if response==0 else -1
        except BaseException as error:self.bridge.errors.append(repr(error));return -1
    def _write(self,_,offset,value,deadline):
        try:return 0 if self.bridge.access(45,offset,value)[1]==0 else -1
        except BaseException as error:self.bridge.errors.append(repr(error));return -1
    def arm(self):return self.lib.hpf_arm(self.state,self.deadline())
    def step(self):return self.lib.hpf_step(self.state,self.deadline())
    def poll(self):return self.lib.hpf_poll(self.state,self.deadline())
    def diagnostic(self):
        d=Diagnostic();assert self.lib.hpf_diagnostics(self.state,C.byref(d))==0
        return {name:getattr(d,name) for name in ['monitor_fault','stopped','bank_valid','last_status','local_faults','stop_io_calls','lifetime']}|dict(bank=list(d.bank))


def run_fault(root,bridge,lib,fixture,supervisor,control_source,legacy_source,guard,control_job,receive,jobs,owner_prefixes):
    config=load(root/'PLATFORM_GUARD_INPUT.json');case=config['case']
    bridge.access(49);normal=root/'normal_work';normal.mkdir()
    for name in ['AXIS.tsv','XGMII.hex','OWNERS.tsv','HRT_ACCEPT.tsv','TARGET.tsv','PS.tsv','TAP.hex']:shutil.copyfile(root/'work'/name,normal/name)
    first=len(bridge.rows)
    if case in [2,3]:
        binding=load(root/'LEGACY_INPUT.json');row=next(v for v in binding['frames'] if v['kind']=='PS')
        assert guard.arm()==0;bridge.access(17,row['index'],row['words']);payload,packed=receive(2,1)
        p=root/'fresh/PENDING_ASCII.bin';atomic_bytes(p,packed)
        pending=dict(kind='ASCII',rx_ticket=2,tx_sequence=2,control_sequence=0,reply=descriptor(p))
    else:
        pending=control_job(1,1,20,expected=0x46434731,complete=False)
        pending.update(kind='HRT',rx_ticket=2,tx_sequence=2,control_sequence=2,reply=pending['packed'])
    assert lib.hmp_info(fixture,4)==1 and lib.hmp_info(fixture,6)==1 and lib.hmp_info(fixture,8)==2
    bridge.tx_started=True;bridge.access(46,case,2)
    injection=load(root/'work/PFS_INJECTION.json');before_poll=len(bridge.rows)
    code=guard.poll();initial=guard.diagnostic()
    assert code in [1,2] and initial['stopped']==1 and initial['monitor_fault']==0
    assert [lib.hmp_info(fixture,i) for i in [0,1,2,4,6,10,11]]==[5,6,4,1,1,1,int(case not in [2,3])]
    if case==4:
        assert code==1 and initial['bank_valid']==0 and injection['udp_stopped'] and injection['pf_irq']==1 and injection['snapshot_valid']==0
        assert not any(v['kind']!=44 for v in bridge.rows[before_poll:])
    bridge.access(47,case)
    for _ in range(4):
        code=guard.poll()
        if code==2:break
    final=guard.diagnostic();assert code==2 and final['bank_valid']==1 and not bridge.errors
    rows=bridge.rows[before_poll:]
    first_irq=next(i for i,v in enumerate(rows) if v['kind']==44 and v['offset']==8 and v['data']&2)
    assert all(v['mixed_owner_before_access'][1]==4 for v in rows[first_irq+1:] if v['kind']==44)
    bank_reads=[v for v in rows if v['kind']==44 and 256<=v['offset']<312]
    assert len(bank_reads)==28 and all(v['mixed_owner_before_access'][:2]==[6,4] for v in bank_reads)
    assert final['bank'][13]!=0 and final['stop_io_calls']==1
    before=len(bridge.rows);assert guard.arm()<0 and guard.step()<0 and lib.hpf_stop(guard.state)<0 and len(bridge.rows)==before
    bridge.access(48,case)
    atomic_json(root/'NATIVE_QA.json',dict(status='PASS_MIXED_C_PREFIX_PENDING_PLATFORM_FAULT',jobs=jobs,source_rows=bridge.rows,owner_prefixes=owner_prefixes,
        source_final=diagnostic(lib,control_source),same_actor_hms=True,saved_requests_used=False,saved_axi_responses_used=False,prebuilt_hrt_used=False,hardware_accessed=False))
    atomic_json(root/'PLATFORM_GUARD_QA.json',dict(status='PASS_FRESH_IRQ_FIRST_MIXED_ACTOR_STOP_THEN_ATOMIC_PS_BANK',case=case,pending=pending,injection=injection,
        guard_initial=initial,guard_final=final,source_rows=bridge.rows[first:],bank_reads=bank_reads,hms_final=[lib.hmp_info(fixture,i) for i in range(14)],
        initial_irq_read_index=first_irq,guard_stop_reason_separate_from_platform_causes=True,read_clock='PS_MODEL_EDGES_SCALED_TO_6P4NS_UNITS',
        udp_stopped_did_not_block_ps_csr=case==4,hardware_quiescence_or_irq_gic_executed=False,hardware_accessed=False))
