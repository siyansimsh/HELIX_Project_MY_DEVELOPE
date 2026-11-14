"""Actual gated HMS/owners; constructed DMA register responses, no device I/O."""
import ctypes as C,os,unittest
from pathlib import Path
from helix_isac.storage import PROJECT,load,checked,atomic_json,descriptor
import test_ps_mixed_supervisor as mixed

READ=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint32,C.POINTER(C.c_uint32))
WRITE=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint32,C.c_uint32)
class IO(C.Structure):
    _fields_=[('context',C.c_void_p),('rx_context',C.c_void_p),('tx_context',C.c_void_p),('read',READ),('write',WRITE)]
class Diagnostics(C.Structure):
    _fields_=[(n,C.c_uint64) for n in ['lifetime','deadline','last_time']]+[(n,C.c_uint32) for n in ['phase','fault','isolated','polls','io_calls','stop_calls','stable_halts','tx_cr','tx_sr','rx_cr','rx_sr','errors_seen','stop_written']]

class DmaQuarantineTests(unittest.TestCase):
    transaction=mixed.MixedSupervisorTests.transaction
    fresh=mixed.MixedSupervisorTests.fresh
    info=mixed.MixedSupervisorTests.info
    trace=mixed.MixedSupervisorTests.trace
    request=mixed.MixedSupervisorTests.request
    done=mixed.MixedSupervisorTests.done
    @classmethod
    def setUpClass(cls):
        value=os.environ.get('HELIX_DMA_QUARANTINE_TEST_ROOT')
        root=Path(value) if value else Path(checked(load(PROJECT/'results/dma_quarantine_validation_001/ACCEPTED_NATIVE.json')['receipt'])).parent
        binding=load(root/'NATIVE_INPUT.json')
        previous=os.environ.get('HELIX_MIXED_SUPERVISOR_TEST_ROOT')
        os.environ['HELIX_MIXED_SUPERVISOR_TEST_ROOT']=str(Path(checked(binding['retained_actor_receipt'])).parent)
        try:mixed.configure(cls)
        finally:
            if previous is None:os.environ.pop('HELIX_MIXED_SUPERVISOR_TEST_ROOT')
            else:os.environ['HELIX_MIXED_SUPERVISOR_TEST_ROOT']=previous
        for pin in binding['compile_inputs']:checked(pin)
        cls.root=root;cls.q=C.CDLL(str(checked(binding['binary'])))
        q=cls.q;q.hdq_size.restype=C.c_size_t
        q.hdq_bind.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.POINTER(IO),C.c_uint32,C.c_uint32]
        for name in ['hdq_stop','hdq_poll']:getattr(q,name).argtypes=[C.c_void_p]
        q.hdq_diagnostics.argtypes=[C.c_void_p,C.POINTER(Diagnostics)]
        q.hdq_host_context.argtypes=[C.c_void_p,C.c_uint32];q.hdq_host_context.restype=C.c_void_p
        q.hdq_host_gate.argtypes=[C.c_void_p,C.c_uint32,C.c_uint32]
    def bind(self,*,budget=25000,polls=100,valid=True,bind=True):
        x=self.fresh();q=self.q;storage=C.create_string_buffer(q.hdq_size());x['q']=storage
        x.update(regs={0:0x10001,4:2,0x30:0x20001,0x34:2},io=[],io_fail=None,reenter_io=None)
        def check(kind,offset,value=None):
            x['io'].append((kind,offset,value,self.info(x,0,1,2,4,6,10,11)))
            if x['reenter_io']==len(x['io']):q.hdq_stop(storage)
            return -1 if x['io_fail']==len(x['io']) else 0
        def read(_,offset,value):
            code=check('r',offset);value[0]=x['regs'][offset];return code
        def write(_,offset,value):
            code=check('w',offset,value)
            if not code:x['regs'][offset]=value
            return code
        callbacks=READ(read),WRITE(write)
        io=IO(None,q.hdq_host_context(x['s'],0),q.hdq_host_context(x['s'],1),*callbacks)
        x['io_ops']=io;self.addCleanup(lambda:(storage,callbacks,io,x))
        if bind:self.assertEqual(q.hdq_bind(storage,q.hdq_size(),x['s'],C.byref(io),budget,polls)==0,valid)
        self.assertEqual(x['io'],[]);return x
    def diag(self,x):
        d=Diagnostics();self.assertEqual(self.q.hdq_diagnostics(x['q'],C.byref(d)),0);return d
    def stopped(self,x):
        self.assertEqual(self.info(x,0,1,2),(5,6,4))
        self.assertEqual(self.diag(x).isolated,1)
        before=self.trace(x),list(x['io'])
        for side in [0,1]:
            for stage in range(4):self.assertLess(self.q.hdq_host_gate(x['s'],side,stage),0)
        self.assertEqual((self.trace(x),x['io']),before)
    def halt(self,x):x['regs'][4]=x['regs'][0x34]=1
    def test_bind_idle_poll_and_rebind_do_no_io(self):
        x=self.bind();self.assertEqual(self.q.hdq_poll(x['q']),0)
        self.assertLess(self.q.hdq_bind(x['q'],self.q.hdq_size(),x['s'],C.byref(x['io_ops']),1,2),0)
        self.assertEqual(x['io'],[]);self.assertEqual(self.diag(x).phase,1)
    def test_invalid_budget_or_poll_limit_never_installs(self):
        for args in [dict(budget=0),dict(budget=25001),dict(polls=0),dict(polls=4097)]:self.bind(**args,valid=False)
    def test_wrong_context_and_live_owner_rejected(self):
        for live in [False,True]:
            x=self.bind(bind=False)
            if live:self.assertEqual(self.lib.hms_arm(x['s']),0)
            else:x['io_ops'].rx_context=1
            self.assertLess(self.q.hdq_bind(x['q'],self.q.hdq_size(),x['s'],C.byref(x['io_ops']),25000,100),0)
            self.assertEqual(x['io'],[])
    def test_normal_mixed_control_ascii_and_no_reply_through_gates(self):
        x=self.bind()
        for payload in [x['payload'][3],b'readReg 6\n',b'writeReg 4 7\n']:
            code=self.request(x,payload)
            if payload.startswith(b'write'):self.assertEqual(code,2)
            else:self.assertEqual(code,0);self.assertEqual(self.done(x),1)
        self.assertEqual(self.info(x,4,5,6,7,8),(2,1,2,3,3));self.assertEqual(x['io'],[])
    def test_stop_closes_both_gates_and_faults_hms_before_first_register(self):
        x=self.bind();self.assertEqual(self.request(x),0);before=self.trace(x)
        self.assertEqual(self.q.hdq_stop(x['q']),0);self.stopped(x)
        self.assertEqual(self.trace(x),before)
        self.assertEqual([(r[0],r[1]) for r in x['io']],[('r',0),('w',0),('r',0x30),('w',0x30)])
        self.assertTrue(all(row[3][:3]==(5,6,4) for row in x['io']))
        self.assertEqual((x['regs'][0],x['regs'][0x30]),(0x10000,0x20000))
        d=self.diag(x);self.assertEqual((d.stop_calls,d.stop_written),(1,3))
        self.assertEqual(self.info(x,4,6,10,11),(0,0,0,1))
    def test_idle_and_ioc_cannot_substitute_for_halted(self):
        for sr in [2,0x1002,0]:
            x=self.bind();self.assertEqual(self.q.hdq_stop(x['q']),0)
            x['regs'][4]=x['regs'][0x34]=sr
            for _ in range(3):self.assertEqual(self.q.hdq_poll(x['q']),0)
            self.assertEqual(self.diag(x).stable_halts,0);self.stopped(x)
    def test_both_channels_and_rs_clear_required_with_two_consecutive_sweeps(self):
        x=self.bind();self.q.hdq_stop(x['q']);x['regs'][4]=1
        self.assertEqual(self.q.hdq_poll(x['q']),0);self.assertEqual(self.diag(x).stable_halts,0)
        self.halt(x);self.assertEqual(self.q.hdq_poll(x['q']),0)
        x['regs'][0]|=1;self.assertEqual(self.q.hdq_poll(x['q']),0)
        x['regs'][0]&=~1;self.assertEqual(self.q.hdq_poll(x['q']),0)
        self.assertEqual(self.q.hdq_poll(x['q']),1);self.stopped(x)
        if os.environ.get('HELIX_DMA_QUARANTINE_TEST_ROOT'):
            atomic_json(self.root/'HALT_QA.json',dict(status='PASS_CONSTRUCTED_BOTH_CHANNEL_HALT_GATES_REMAIN_CLOSED',diagnostics={n:getattr(self.diag(x),n) for n,_ in Diagnostics._fields_},io=x['io'],tests=descriptor(Path(__file__)),hardware_accessed=False,buffer_reclaimed=False,rf_stop_qualified=False))
    def test_error_ioc_preserved_without_w1c_or_completion_credit(self):
        x=self.bind();self.assertEqual(self.request(x),0);self.q.hdq_stop(x['q'])
        x['regs'][4]=0x5011;x['regs'][0x34]=0x1041
        self.assertEqual(self.q.hdq_poll(x['q']),0);self.assertEqual(self.q.hdq_poll(x['q']),1)
        self.assertEqual(self.diag(x).errors_seen,0x4050)
        self.assertEqual(self.info(x,4,6,10,11),(0,0,0,1));self.stopped(x)
        self.assertEqual([r[1] for r in x['io'] if r[0]=='w'],[0,0x30])
    def test_existing_fault_automatically_enters_isolation_once(self):
        x=self.bind();self.assertEqual(self.request(x),0);self.lib.hms_stop(x['s'])
        self.assertEqual(self.q.hdq_poll(x['q']),0);self.assertEqual(len(x['io']),4)
        self.assertEqual(self.q.hdq_stop(x['q']),0);self.assertEqual(len(x['io']),4)
        self.assertEqual(self.diag(x).stop_calls,1);self.stopped(x)
    def test_terminal_halt_remains_isolated_and_idempotent_without_io(self):
        x=self.bind();self.q.hdq_stop(x['q']);self.halt(x)
        self.q.hdq_poll(x['q']);self.assertEqual(self.q.hdq_poll(x['q']),1);before=list(x['io'])
        for _ in range(3):self.assertEqual(self.q.hdq_stop(x['q']),1);self.assertEqual(self.q.hdq_poll(x['q']),1)
        self.assertEqual(x['io'],before);self.stopped(x)
    def test_exact_timeout_and_clock_rollback_do_no_further_register_io(self):
        for t,bit in [(25000,8),(9,4)]:
            x=self.bind();self.lib.hmp_now(x['f'],10 if t==9 else 0);self.q.hdq_stop(x['q']);before=list(x['io'])
            self.lib.hmp_now(x['f'],t);self.assertLess(self.q.hdq_poll(x['q']),0)
            self.assertEqual(self.diag(x).fault,bit);self.assertEqual(x['io'],before);self.stopped(x)
    def test_frozen_clock_still_has_poll_count_bound(self):
        x=self.bind(polls=2);self.q.hdq_stop(x['q'])
        self.assertEqual(self.q.hdq_poll(x['q']),0);self.assertEqual(self.q.hdq_poll(x['q']),0);before=list(x['io'])
        self.assertLess(self.q.hdq_poll(x['q']),0);self.assertEqual(self.diag(x).fault,16);self.assertEqual(x['io'],before);self.stopped(x)
    def test_every_request_and_poll_io_failure_sticks_without_retry(self):
        for n in range(1,9):
            x=self.bind();x['io_fail']=n;code=self.q.hdq_stop(x['q'])
            if n>4:self.assertEqual(code,0);code=self.q.hdq_poll(x['q'])
            self.assertLess(code,0);self.assertEqual(self.diag(x).fault,2);before=list(x['io']);self.stopped(x)
            self.assertLess(self.q.hdq_stop(x['q']),0);self.assertLess(self.q.hdq_poll(x['q']),0);self.assertEqual(x['io'],before)
    def test_reset_keyhole_cyclic_or_reenabled_irq_fail_without_reset_write(self):
        for bit in [4,8,16,0x1000,0x4000]:
            x=self.bind()
            if bit<32:x['regs'][0]|=bit;self.assertLess(self.q.hdq_stop(x['q']),0)
            else:self.q.hdq_stop(x['q']);x['regs'][0x30]|=bit;self.assertLess(self.q.hdq_poll(x['q']),0)
            self.assertEqual(self.diag(x).fault,32);self.assertTrue(all(not r[2]&0x701d for r in x['io'] if r[0]=='w'));self.stopped(x)
    def test_callback_reentry_poison_prevents_further_register_calls(self):
        for n in [1,2,3,4,5,6,7,8]:
            x=self.bind();x['reenter_io']=n;code=self.q.hdq_stop(x['q'])
            if n>4:code=self.q.hdq_poll(x['q'])
            self.assertLess(code,0);self.assertEqual(len(x['io']),n);self.assertEqual(self.diag(x).fault,64);self.stopped(x)
    def test_prior_completed_prefix_preserved_and_pending_failed_once(self):
        x=self.bind();self.assertEqual(self.request(x,b'readReg 6\n'),0);self.assertEqual(self.done(x),1)
        self.assertEqual(self.request(x),0);self.q.hdq_stop(x['q']);self.halt(x);self.q.hdq_poll(x['q']);self.q.hdq_poll(x['q'])
        self.assertEqual(self.info(x,4,6,7,8,9,10,11),(1,1,2,2,2,1,1));self.stopped(x)
        if os.environ.get('HELIX_DMA_QUARANTINE_TEST_ROOT'):
            atomic_json(self.root/'PREFIX_QUARANTINE_QA.json',dict(status='PASS_ACTUAL_RETAINED_HMS_PREFIX_NOT_PENDING',owner=list(self.info(x,0,1,2,4,6,7,8,9,10,11)),io=x['io'],hardware_accessed=False,mac_events_constructed=True))
    def test_unbound_calls_never_access_io(self):
        p=C.create_string_buffer(self.q.hdq_size())
        for name in ['hdq_stop','hdq_poll']:self.assertLess(getattr(self.q,name)(p),0)
    def test_abort_callback_reentry_stops_before_any_register_access(self):
        x=self.bind();abort=mixed.ABORT(lambda _:self.q.hdq_stop(x['q']))
        # HMS copied ops when attaching; change the real copied callback via a
        # fixture helper, retaining its Python callback for this whole test.
        self.q.hdq_host_abort.argtypes=[C.c_void_p,mixed.ABORT]
        self.q.hdq_host_abort(x['s'],abort);self.addCleanup(lambda:abort)
        self.assertLess(self.q.hdq_stop(x['q']),0);self.assertEqual(x['io'],[])
        self.assertEqual(self.diag(x).fault,64);self.stopped(x)
    def test_initial_clock_overflow_or_prior_hms_rollback_keeps_buffers_isolated(self):
        for overflow in [False,True]:
            x=self.bind()
            if overflow:self.lib.hmp_now(x['f'],2**64-1)
            else:
                self.lib.hmp_now(x['f'],100);self.assertEqual(self.request(x,b'writeReg 4 7\n'),2)
                self.lib.hmp_now(x['f'],99)
            self.assertLess(self.q.hdq_stop(x['q']),0);self.assertEqual(x['io'],[])
            self.assertEqual(self.diag(x).fault,4);self.stopped(x)

if __name__=='__main__':unittest.main()
