"""Real scheduler/guard/quarantine/HMS with redirected genuine DMA backend."""
import ctypes as C,os,unittest
from pathlib import Path
from helix_isac.storage import PROJECT,load,checked,descriptor,atomic_json
import test_ps_mixed_supervisor as mixed
from test_platform_fault_guard import Diagnostic as GuardDiagnostic
from test_dma_quarantine import Diagnostics as DmaDiagnostic,IO
from wire_event_checks import READ,WRITE

MMREAD=C.CFUNCTYPE(C.c_uint32,C.c_void_p,C.c_uint64)
MMWRITE=C.CFUNCTYPE(None,C.c_void_p,C.c_uint64,C.c_uint32)
class Diagnostic(C.Structure):
    _fields_=[('lifetime',C.c_uint64)]+[(n,C.c_uint32) for n in ['bound','stopped','reason','errors','stop_requests']]

def configure(cls):
    value=os.environ.get('HELIX_FAULT_SCHEDULER_TEST_ROOT')
    root=Path(value) if value else Path(checked(load(PROJECT/'results/fault_scheduler_validation_001/ACCEPTED_NATIVE.json')['receipt'])).parent
    binding=load(root/'NATIVE_INPUT.json');prior=os.environ.get('HELIX_MIXED_SUPERVISOR_TEST_ROOT')
    os.environ['HELIX_MIXED_SUPERVISOR_TEST_ROOT']=str(Path(checked(binding['retained_actor_receipt'])).parent)
    try:mixed.configure(cls)
    finally:
        if prior is None:os.environ.pop('HELIX_MIXED_SUPERVISOR_TEST_ROOT')
        else:os.environ['HELIX_MIXED_SUPERVISOR_TEST_ROOT']=prior
    cls.root=root;cls.binding=binding;cls.stoplib=C.CDLL(str(checked(binding['quarantine_binary'])))
    lib=cls.scheduler=C.CDLL(str(checked(binding['binary'])))
    for name in ['hfs_size','hqb_size']:getattr(lib,name).restype=C.c_size_t
    lib.hqb_base.restype=C.c_uint64
    lib.hfs_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.POINTER(IO),C.c_uint32,C.c_uint32,C.c_uint32,READ,WRITE,C.c_void_p]
    for name in ['hfs_bind','hfs_arm','hfs_step','hfs_poll']:getattr(lib,name).argtypes=[C.c_void_p,C.c_uint64]
    lib.hfs_stop.argtypes=[C.c_void_p];lib.hfs_diagnostics.argtypes=[C.c_void_p,C.POINTER(Diagnostic),C.POINTER(GuardDiagnostic),C.POINTER(DmaDiagnostic)]
    lib.hqb_init.argtypes=[C.c_void_p,C.c_uint32,MMREAD,MMWRITE,C.c_void_p]
    lib.hqb_rebind.argtypes=[C.c_void_p];lib.hqb_read.argtypes=[C.c_void_p,C.c_uint32,C.POINTER(C.c_uint32)]
    lib.hqb_write.argtypes=[C.c_void_p,C.c_uint32,C.c_uint32];lib.hqb_io_for_hms.argtypes=[C.c_void_p,C.c_void_p,C.POINTER(IO)]
    cls.stoplib.hdq_host_gate.argtypes=[C.c_void_p,C.c_uint32,C.c_uint32]
    cls.bank=[int(v,16) for v in checked(binding['csr_bank']).read_text().split()]
    if os.environ.get('HELIX_FAULT_SCHEDULER_TEST_ROOT'):
        from helix_isac.processes import process_identity
        maps=Path('/proc/self/maps').read_text().splitlines();rows=[]
        for key in ['binary','quarantine_binary','guard_binary','retained_actor_binary']:
            pin=binding[key];path=checked(pin);inode=path.stat().st_ino
            matches=[line for line in maps if line.split()[-1]==str(path) and int(line.split()[4])==inode]
            assert matches,(key,path)
            rows.append(dict(library=pin,inode=inode,mappings=matches))
        atomic_json(root/'RUNTIME_LIBRARIES.json',dict(status='FOUR_LIBRARIES_VERIFIED_WHILE_TEST_ACTOR_ALIVE',pid=os.getpid(),process_identity=process_identity(os.getpid()),libraries=rows,hardware_accessed=False))

class FaultSchedulerTests(unittest.TestCase):
    transaction=mixed.MixedSupervisorTests.transaction
    info=mixed.MixedSupervisorTests.info
    trace=mixed.MixedSupervisorTests.trace
    actor=mixed.MixedSupervisorTests.fresh
    @classmethod
    def setUpClass(cls):configure(cls)
    def fresh(self,*,bind=True,stop_polls=100,budget=25000):
        x=self.actor();lib=self.scheduler
        back=C.create_string_buffer(lib.hfs_size()+15);state=(C.addressof(back)+15)&~15;backend=C.create_string_buffer(lib.hqb_size())
        x.update(state=state,backend=backend,history=[],pfs={0:0x31534650,4:0x10000,8:0,12:0,16:0,20:0,24:0,28:14},dma={0:0x10001,4:2,0x30:0x20001,0x34:2},stage={},bank_reads=0,fail_pfs=None,mutate_bank=False,reenter=None,callback_errors=[])
        def log(kind,offset,value=0):
            x['history'].append((kind,offset,value,*self.info(x,0,1,2,4,6,10,11)))
            if x['reenter']==len(x['history']):lib.hfs_stop(state)
        def mread(_,address):
            offset=address-lib.hqb_base();log('DMA_R',offset);return x['dma'][offset]
        def mwrite(_,address,value):
            offset=address-lib.hqb_base();log('DMA_W',offset,value);x['dma'][offset]=value
        def read(_,offset,deadline,out):
            log('PFS_R',offset)
            if x['fail_pfs']==len(x['history']):return -1
            if offset>=256:
                x['bank_reads']+=1;value=self.bank[(offset-256)//4]
                if x['mutate_bank'] and x['bank_reads']>14:value^=1
            else:value=x['pfs'][offset]
            out[0]=value;return 0
        def write(_,offset,value,deadline):
            log('PFS_W',offset,value)
            if x['fail_pfs']==len(x['history']):return -1
            if offset in [40,44]:x['stage'][offset]=value;x['pfs'][24]|=1 if offset==40 else 2
            else:x['pfs'].update({8:1,16:x['stage'][40],20:x['stage'][44],24:0})
            return 0
        callbacks=MMREAD(mread),MMWRITE(mwrite),READ(read),WRITE(write)
        self.assertEqual(lib.hqb_init(backend,0,*callbacks[:2],None),0);io=IO();lib.hqb_io_for_hms(backend,x['s'],C.byref(io))
        self.assertEqual(lib.hfs_init(state,lib.hfs_size(),x['s'],C.byref(io),budget,stop_polls,128,*callbacks[2:],None),0)
        self.addCleanup(lambda:(back,backend,callbacks,io,x));self.assertEqual(x['history'],[])
        if bind:self.assertEqual(lib.hfs_bind(state,self.deadline(x)),0)
        return x
    def deadline(self,x):return self.lib.hmp_clock(x['f'])+25000
    def diag(self,x):
        d,g,q=Diagnostic(),GuardDiagnostic(),DmaDiagnostic()
        self.assertEqual(self.scheduler.hfs_diagnostics(x['state'],C.byref(d),C.byref(g),C.byref(q)),0)
        return d,g,q
    def request(self,x,payload=None):
        s=self.scheduler;self.assertEqual(s.hfs_arm(x['state'],self.deadline(x)),0)
        data=x['payload'][3] if payload is None else payload;C.memmove(self.lib.hmp_buffer(x['f'],0),data,len(data))
        self.lib.hmp_completion(x['f'],0,5,len(data));return s.hfs_step(x['state'],self.deadline(x))
    def done(self,x):
        x['ready']=True;self.lib.hmp_completion(x['f'],1,5,0);return self.scheduler.hfs_step(x['state'],self.deadline(x))
    def halt(self,x):x['dma'][4]=x['dma'][0x34]=1
    def sticky(self,x):
        self.assertEqual(self.info(x,0,1,2),(5,6,4));self.assertEqual(self.diag(x)[2].isolated,1)
        before=list(x['history']),self.trace(x)
        for name in ['hfs_arm','hfs_step']:self.assertLess(getattr(self.scheduler,name)(x['state'],self.deadline(x)),0)
        for side in [0,1]:
            for stage in range(4):self.assertLess(self.stoplib.hdq_host_gate(x['s'],side,stage),0)
        self.assertEqual((x['history'],self.trace(x)),before)
    def test_healthy_mixed_control_ascii_and_no_reply_use_same_actor_without_stop_io(self):
        x=self.fresh()
        for data in [x['payload'][3],b'readReg 6\n',b'writeReg 4 7\n']:
            self.assertEqual(self.request(x,data),2 if data.startswith(b'write') else 0)
            if not data.startswith(b'write'):self.assertEqual(self.done(x),1)
        self.assertEqual(self.info(x,4,5,6,7),(2,1,2,3));self.assertFalse(any(v[0].startswith('DMA') for v in x['history']))
    def test_irq_requests_both_real_backend_stops_before_nonce_or_any_bank(self):
        x=self.fresh();self.assertEqual(self.request(x),0);x['pfs'][8]=7;start=len(x['history'])
        self.assertEqual(self.scheduler.hfs_poll(x['state'],self.deadline(x)),1)
        rows=x['history'][start:];self.assertEqual([(v[0],v[1]) for v in rows[:5]],[('PFS_R',8),('DMA_R',0),('DMA_W',0),('DMA_R',48),('DMA_W',48)])
        self.assertTrue(all(v[3:6]==(5,6,4) for v in rows[1:]));self.assertEqual(x['bank_reads'],28)
        self.assertEqual(self.diag(x)[1].bank_valid,1);self.assertEqual(self.diag(x)[2].stable_halts,0)
        self.halt(x);self.assertEqual(self.scheduler.hfs_poll(x['state'],self.deadline(x)),1)
        self.assertEqual(self.scheduler.hfs_poll(x['state'],self.deadline(x)),2);self.sticky(x)
        if os.environ.get('HELIX_FAULT_SCHEDULER_TEST_ROOT'):
            atomic_json(self.root/'IRQ_DMA_ORDER_QA.json',dict(status='PASS_REAL_STOP_BACKEND_BEFORE_NONCE_BANK_FAKE_IO',history=x['history'][start:],hms=list(self.info(x,0,1,2,4,6,10,11)),diagnostics={n:getattr(self.diag(x)[0],n) for n,_ in Diagnostic._fields_},buffer_reclaimed=False,hardware_accessed=False))
    def test_delayed_bank_and_halt_are_independent_and_never_credit_pending(self):
        x=self.fresh();self.assertEqual(self.request(x),0);x['pfs'][8]=3;self.halt(x)
        for _ in range(3):self.assertEqual(self.scheduler.hfs_poll(x['state'],self.deadline(x)),1)
        self.assertEqual((self.diag(x)[1].bank_valid,self.diag(x)[2].phase),(0,3));self.assertEqual(x['bank_reads'],0)
        x['pfs'][8]=7;self.assertEqual(self.scheduler.hfs_poll(x['state'],self.deadline(x)),2)
        self.assertEqual(self.info(x,4,6,10,11),(0,0,0,1));self.sticky(x)
    def test_bank_ready_without_both_halts_stays_pending(self):
        x=self.fresh();x['pfs'][8]=7;x['dma'][4]=1
        for _ in range(3):self.assertEqual(self.scheduler.hfs_poll(x['state'],self.deadline(x)),1)
        self.assertEqual(self.diag(x)[1].bank_valid,1);self.assertEqual(self.diag(x)[2].phase,2);self.sticky(x)
    def test_prior_prefix_survives_pending_ascii_or_control_fault(self):
        for pending in [b'readReg 6\n',None]:
            x=self.fresh();self.assertEqual(self.request(x,b'readReg 6\n'),0);self.assertEqual(self.done(x),1)
            self.assertEqual(self.request(x,pending),0);x['pfs'][8]=3;self.scheduler.hfs_poll(x['state'],self.deadline(x))
            self.assertEqual(self.info(x,4,6,10,11),(1,1,1,int(pending is None)));self.sticky(x)
    def test_local_fault_also_stops_when_status_irq_bit_was_not_observed(self):
        x=self.fresh();x['pfs'][12]=1;start=len(x['history']);self.assertEqual(self.scheduler.hfs_poll(x['state'],self.deadline(x)),1)
        rows=x['history'][start:];index=next(i for i,v in enumerate(rows) if v[:2]==('PFS_R',12))
        self.assertEqual(rows[index+1][:2],('DMA_R',0));self.sticky(x)
    def test_pfs_io_failure_still_halts_dma_on_later_polls(self):
        x=self.fresh();x['fail_pfs']=len(x['history'])+1
        self.assertLess(self.scheduler.hfs_poll(x['state'],self.deadline(x)),0);self.assertEqual(self.diag(x)[0].errors,1)
        pfs=sum(v[0].startswith('PFS') for v in x['history']);self.halt(x)
        for _ in range(2):self.assertLess(self.scheduler.hfs_poll(x['state'],self.deadline(x)),0)
        self.assertEqual(self.diag(x)[2].phase,3);self.assertEqual(sum(v[0].startswith('PFS') for v in x['history']),pfs);self.sticky(x)
    def test_dma_mode_error_does_not_prevent_late_valid_bank_diagnostics(self):
        x=self.fresh();x['dma'][0]|=4;x['pfs'][8]=3
        self.assertLess(self.scheduler.hfs_poll(x['state'],self.deadline(x)),0);self.assertEqual(self.diag(x)[0].errors,2)
        dma=sum(v[0].startswith('DMA') for v in x['history']);x['pfs'][8]=7
        self.assertLess(self.scheduler.hfs_poll(x['state'],self.deadline(x)),0);self.assertEqual(self.diag(x)[1].bank_valid,1)
        self.assertEqual(sum(v[0].startswith('DMA') for v in x['history']),dma);self.sticky(x)
    def test_bad_bank_never_promotes_monitor_but_dma_halt_can_complete(self):
        x=self.fresh();x['pfs'][8]=7;x['mutate_bank']=True;self.halt(x)
        for _ in range(2):self.assertLess(self.scheduler.hfs_poll(x['state'],self.deadline(x)),0)
        self.assertEqual((self.diag(x)[1].bank_valid,self.diag(x)[2].phase),(0,3));self.sticky(x)
    def test_hms_deadline_failure_is_followed_by_stop_request(self):
        x=self.fresh();self.assertEqual(self.request(x),0);self.lib.hmp_now(x['f'],25000)
        self.assertLess(self.scheduler.hfs_step(x['state'],self.deadline(x)),0)
        self.assertTrue(any(v[0]=='DMA_W' for v in x['history']));self.sticky(x)
    def test_manual_stop_and_terminal_calls_do_not_repeat_control_writes(self):
        x=self.fresh();self.assertLess(self.scheduler.hfs_stop(x['state']),0);self.halt(x)
        for _ in range(3):self.scheduler.hfs_poll(x['state'],self.deadline(x))
        before=sum(v[0]=='DMA_W' for v in x['history'])
        for _ in range(3):self.scheduler.hfs_stop(x['state'])
        self.assertEqual(sum(v[0]=='DMA_W' for v in x['history']),before);self.assertEqual(self.diag(x)[0].stop_requests,1);self.sticky(x)
    def test_callback_reentry_never_rearms_and_stops_without_recursive_register_access(self):
        for after in [1,2,3,4,5]:
            x=self.fresh();x['pfs'][8]=7;x['reenter']=len(x['history'])+after
            self.assertLess(self.scheduler.hfs_poll(x['state'],self.deadline(x)),0)
            self.assertTrue(self.diag(x)[0].errors&8);self.sticky(x)
    def test_bind_failure_and_rebind_never_adopt_a_faulted_lifetime(self):
        for rebind in [False,True]:
            x=self.fresh(bind=rebind)
            if not rebind:x['pfs'][0]=0
            self.assertLess(self.scheduler.hfs_bind(x['state'],self.deadline(x)),0);self.sticky(x)
    def test_clock_frozen_or_expired_stop_budget_preserves_bank_but_not_halt_qualification(self):
        for frozen in [False,True]:
            x=self.fresh(stop_polls=2);x['pfs'][8]=7;self.scheduler.hfs_poll(x['state'],self.deadline(x))
            if not frozen:self.lib.hmp_now(x['f'],25000)
            self.scheduler.hfs_poll(x['state'],self.deadline(x));self.assertLess(self.scheduler.hfs_poll(x['state'],self.deadline(x)),0)
            self.assertEqual(self.diag(x)[2].phase,4);self.sticky(x)
    def test_real_backend_bind_and_rebind_are_read_free_for_genuine_bsp_geometry(self):
        x=self.fresh();self.assertLess(self.scheduler.hqb_rebind(x['backend']),0)
        for mode in range(1,15):
            storage=C.create_string_buffer(self.scheduler.hqb_size());events=[]
            rd=MMREAD(lambda *a:events.append(a) or 0);wr=MMWRITE(lambda *a:events.append(a))
            self.assertLess(self.scheduler.hqb_init(storage,mode,rd,wr,None),0);self.assertEqual(events,[])
    def test_real_backend_rejects_other_registers_and_unsafe_control_values_before_io(self):
        x=self.fresh();lib=self.scheduler;out=C.c_uint32()
        for offset in [8,0x18,0x28,0x58,0xffffffff]:self.assertLess(lib.hqb_read(x['backend'],offset,C.byref(out)),0)
        for offset,value in [(4,0),(0x34,0),(0x28,4),(0,1),(0,4),(0,8),(0,16),(0,0x7000)]:self.assertLess(lib.hqb_write(x['backend'],offset,value),0)
        self.assertFalse(any(v[0].startswith('DMA') for v in x['history']))

if __name__=='__main__':unittest.main()
