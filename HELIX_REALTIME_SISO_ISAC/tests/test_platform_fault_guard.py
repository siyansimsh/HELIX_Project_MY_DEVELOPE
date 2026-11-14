"""Actual C guard, retained HMS actors, saved RTL bank and synthetic CSR I/O."""
from pathlib import Path
import ctypes as C,os,unittest
from helix_isac.storage import PROJECT,load,checked,descriptor,atomic_json
import test_ps_mixed_supervisor as mixed
from wire_event_checks import NOW,READ,WRITE

class Diagnostic(C.Structure):
    _fields_=[(n,C.c_uint32) for n in ['monitor_fault','stopped','bank_valid','last_status','local_faults','stop_io_calls']]+[('bank',C.c_uint32*14),('lifetime',C.c_uint64)]


class PlatformFaultGuardTests(unittest.TestCase):
    transaction=mixed.MixedSupervisorTests.transaction
    info=mixed.MixedSupervisorTests.info
    trace=mixed.MixedSupervisorTests.trace
    actor=mixed.MixedSupervisorTests.fresh
    @classmethod
    def setUpClass(cls):
        if name:=os.environ.get('HELIX_PLATFORM_GUARD_TEST_ROOT'):cls.root=Path(name)
        else:cls.root=Path(checked(load(PROJECT/'results/platform_guard_validation_001/ACCEPTED_NATIVE.json')['receipt'])).parent
        old=os.environ.get('HELIX_MIXED_SUPERVISOR_TEST_ROOT');os.environ['HELIX_MIXED_SUPERVISOR_TEST_ROOT']=str(cls.root)
        try:mixed.configure(cls)
        finally:
            if old is None:os.environ.pop('HELIX_MIXED_SUPERVISOR_TEST_ROOT')
            else:os.environ['HELIX_MIXED_SUPERVISOR_TEST_ROOT']=old
        cls.bank=[int(v,16) for v in checked(load(cls.root/'NATIVE_INPUT.json')['csr_bank']).read_text().split()]
        lib=cls.lib;lib.hpf_size.restype=C.c_size_t
        lib.hpf_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_uint32,NOW,READ,WRITE,C.c_void_p]
        for name in ['hpf_bind','hpf_poll','hpf_arm','hpf_step']:getattr(lib,name).argtypes=[C.c_void_p,C.c_uint64]
        lib.hpf_stop.argtypes=[C.c_void_p];lib.hpf_diagnostics.argtypes=[C.c_void_p,C.POINTER(Diagnostic)]
    def fresh(self,bind=True):
        x=self.actor();lib=self.lib;s=C.create_string_buffer(lib.hpf_size())
        reg={0:0x31534650,4:0x10000,8:0,12:0,16:0,20:0,24:0,28:14};stage={}
        ctx=dict(history=[],bank_reads=0,fail_at=None,errors=[],mutate=None,trip_on_completed=False,readback_changed=False)
        def access(kind,offset,value=0):
            lib.hmp_now(x['f'],lib.hmp_clock(x['f'])+1)
            ctx['history'].append((kind,offset,value,*self.info(x,1,2,4)))
            if ctx['fail_at']==len(ctx['history']):return -1,None
            if ctx['trip_on_completed'] and lib.hmp_info(x['f'],4)==1:reg[8]|=2
            if kind=='W':
                if offset in [40,44]:stage[offset]=value;reg[24]|=1 if offset==40 else 2
                else:
                    assert (offset,value)==(32,1);reg.update({16:stage[40],20:stage[44],24:0,8:1})
                return 0,0
            if offset>=256:
                assert self.info(x,0,1,2)==(5,6,4),'bank read before actual HMS stop'
                ctx['bank_reads']+=1;value=self.bank[(offset-256)//4]
                if ctx['mutate']:value=ctx['mutate'](offset,value,ctx['bank_reads'])
                return 0,value
            return 0,reg.get(offset,0)
        def read(_,offset,deadline,out):
            try:
                code,value=access('R',offset)
                if not code:out[0]=value
                return code
            except BaseException as error:ctx['errors'].append(repr(error));return -1
        def write(_,offset,value,deadline):
            try:return access('W',offset,value)[0]
            except BaseException as error:ctx['errors'].append(repr(error));return -1
        now=NOW(lambda _:lib.hmp_clock(x['f']));rd=READ(read);wr=WRITE(write)
        self.addCleanup(lambda:(s,now,rd,wr,ctx,reg,x))
        self.assertEqual(lib.hpf_init(s,len(s),x['s'],64,now,rd,wr,None),0)
        result=dict(actor=x,state=s,reg=reg,ctx=ctx)
        if bind:self.assertEqual(lib.hpf_bind(s,self.deadline(result)),0)
        return result
    def deadline(self,x):return self.lib.hmp_clock(x['actor']['f'])+25000
    def diag(self,x):
        d=Diagnostic();self.assertEqual(self.lib.hpf_diagnostics(x['state'],C.byref(d)),0);return d
    def request(self,x,payload=None):
        a=x['actor'];lib=self.lib;self.assertEqual(lib.hpf_arm(x['state'],self.deadline(x)),0)
        data=a['payload'][3] if payload is None else payload;C.memmove(lib.hmp_buffer(a['f'],0),data,len(data))
        lib.hmp_completion(a['f'],0,5,len(data));code=lib.hpf_step(x['state'],self.deadline(x));self.assertFalse(x['ctx']['errors']);return code
    def sticky(self,x):
        before=(len(x['ctx']['history']),self.trace(x['actor']))
        self.assertLess(self.lib.hpf_arm(x['state'],self.deadline(x)),0);self.assertLess(self.lib.hpf_step(x['state'],self.deadline(x)),0)
        self.assertEqual((len(x['ctx']['history']),self.trace(x['actor'])),before);self.assertEqual(x['actor']['aborts'],1);self.assertFalse(x['ctx']['errors'])

    def test_clean_guard_runs_actual_hms_without_any_bank_reads(self):
        x=self.fresh();self.assertEqual(self.request(x),0);a=x['actor'];a['ready']=True;self.lib.hmp_completion(a['f'],1,5,0)
        self.assertEqual(self.lib.hpf_step(x['state'],self.deadline(x)),1);self.assertEqual(self.info(a,4,6),(1,1))
        self.assertEqual((self.diag(x).stopped,x['ctx']['bank_reads']),(0,0))

    def test_irq_stops_pending_hms_before_bank_then_collects_delayed_saved_rtl_bank(self):
        x=self.fresh();self.assertEqual(self.request(x),0);x['reg'][8]=3;start=len(x['ctx']['history'])
        self.assertEqual(self.lib.hpf_poll(x['state'],self.deadline(x)),1)
        d=self.diag(x);self.assertEqual((d.monitor_fault,d.stopped,d.bank_valid,d.stop_io_calls),(0,1,0,1))
        self.assertEqual(self.info(x['actor'],0,1,2,4,11),(5,6,4,0,1));self.assertEqual(x['ctx']['bank_reads'],0)
        x['reg'][8]=7;self.assertEqual(self.lib.hpf_poll(x['state'],self.deadline(x)),2);d=self.diag(x)
        self.assertEqual(list(d.bank),self.bank);self.assertEqual(d.bank_valid,1);self.assertEqual(self.info(x['actor'],4),(0,))
        self.assertTrue(all(row[4]==4 for row in x['ctx']['history'][start+1:]));self.sticky(x)
        if os.environ.get('HELIX_PLATFORM_GUARD_TEST_ROOT'):
            atomic_json(self.root/'IRQ_FIRST_STOP_QA.json',dict(status='PASS_C_STOP_BEFORE_DELAYED_SAVED_RTL_BANK',stop_io_calls=d.stop_io_calls,bank=list(d.bank),
                history=[list(v) for v in x['ctx']['history'][start:]],hms_completed=0,hms_failed_pending=1,csr_control_callbacks_constructed=True,bank_payload_from_saved_rtl=True,tests=descriptor(Path(__file__)),hardware_accessed=False))

    def test_irq_stops_ascii_pending_without_inventing_hct_failure(self):
        x=self.fresh();self.assertEqual(self.request(x,b'readReg 6\n'),0);x['reg'][8]=3
        self.assertEqual(self.lib.hpf_poll(x['state'],self.deadline(x)),1)
        self.assertEqual(self.info(x['actor'],4,10,11),(0,0,0));self.sticky(x)

    def test_double_read_bank_corruption_never_publishes_a_valid_bank(self):
        for index in range(14):
            x=self.fresh();x['reg'][8]=7
            x['ctx']['mutate']=lambda offset,value,n,index=index:value^1 if n>14 and offset==256+4*index else value
            self.assertLess(self.lib.hpf_poll(x['state'],self.deadline(x)),0);d=self.diag(x)
            self.assertNotEqual(d.monitor_fault,0);self.assertEqual(d.bank_valid,0);self.sticky(x)

    def test_bad_identity_geometry_or_adopted_nonce_is_rejected_during_bind(self):
        for offset,value in [(0,0),(4,2),(8,1),(16,777),(28,13)]:
            x=self.fresh(bind=False);x['reg'][offset]=value
            self.assertLess(self.lib.hpf_bind(x['state'],self.deadline(x)),0);self.sticky(x)

    def test_read_write_callback_errors_poison_once_and_prevent_retry(self):
        for n in [1,3,8,10,11,13,14]:
            x=self.fresh(bind=False);x['ctx']['fail_at']=n
            self.assertLess(self.lib.hpf_bind(x['state'],self.deadline(x)),0);self.sticky(x)
        x=self.fresh();x['reg'][8]=7;x['ctx']['fail_at']=len(x['ctx']['history'])+10
        self.assertLess(self.lib.hpf_poll(x['state'],self.deadline(x)),0);self.assertEqual(self.diag(x).bank_valid,0);self.sticky(x)

    def test_exact_deadline_and_regressing_clock_stop_without_new_io(self):
        for regression in [False,True]:
            x=self.fresh();before=len(x['ctx']['history'])
            if regression:self.lib.hmp_now(x['actor']['f'],0)
            self.assertLess(self.lib.hpf_poll(x['state'],0 if not regression else 25000),0)
            self.assertEqual(len(x['ctx']['history']),before);self.sticky(x)

    def test_irq_after_actual_retirement_preserves_completed_prefix(self):
        x=self.fresh();self.assertEqual(self.request(x),0);a=x['actor'];a['ready']=True;self.lib.hmp_completion(a['f'],1,5,0);x['ctx']['trip_on_completed']=True
        self.assertLess(self.lib.hpf_step(x['state'],self.deadline(x)),0);self.assertEqual(self.info(a,4,6,10),(1,1,1))
        self.assertEqual((self.diag(x).stopped,self.diag(x).bank_valid),(1,0));self.sticky(x)

    def test_no_reply_command_does_not_consume_tx_and_irq_blocks_next_arm(self):
        x=self.fresh();self.assertEqual(self.request(x,b'writeReg 4 7\n'),2);self.assertEqual(self.info(x['actor'],5,7,9),(1,1,0))
        x['reg'][8]=3;self.assertLess(self.lib.hpf_arm(x['state'],self.deadline(x)),0);self.sticky(x)

    def test_bank_not_ready_never_permits_speculative_bank_read(self):
        x=self.fresh();x['reg'][8]=3
        for _ in range(3):self.assertEqual(self.lib.hpf_poll(x['state'],self.deadline(x)),1)
        self.assertEqual(x['ctx']['bank_reads'],0);self.assertEqual(x['actor']['aborts'],1);self.sticky(x)

    def test_local_warm_reset_fault_stops_before_any_snapshot_exists(self):
        x=self.fresh();x['reg'].update({8:11,12:1});self.assertEqual(self.lib.hpf_poll(x['state'],self.deadline(x)),1)
        d=self.diag(x);self.assertEqual((d.local_faults,d.stopped,d.bank_valid),(1,1,0));self.sticky(x)

    def test_impossible_status_nonce_or_bank_counters_are_not_adopted(self):
        for status in [0,5,17]:
            x=self.fresh();x['reg'][8]=status;self.assertLess(self.lib.hpf_poll(x['state'],self.deadline(x)),0);self.sticky(x)
        x=self.fresh();x['reg'][16]=778;self.assertLess(self.lib.hpf_poll(x['state'],self.deadline(x)),0);self.sticky(x)
        for index,value in [(0,99),(12,8),(13,0)]:
            x=self.fresh();x['reg'][8]=7;x['ctx']['mutate']=lambda offset,data,n,index=index,value=value:value if offset==256+4*index else data
            self.assertLess(self.lib.hpf_poll(x['state'],self.deadline(x)),0);self.assertEqual(self.diag(x).bank_valid,0);self.sticky(x)
