"""Real PBM1/HSC C on constructed CSR, DMA/cache, wire and loader callbacks."""
from pathlib import Path
import ctypes as C,hashlib,os,unittest,uuid
from helix_isac.storage import PROJECT,load,checked,atomic_json,atomic_bytes,descriptor
import test_ps_fault_scheduler as sched
import test_ps_mixed_supervisor as mixed
import test_ssb_upload as upload_checks
from wire_event_checks import NOW,READ,WRITE

class ModeDiagnostic(C.Structure):
    _fields_=[(n,C.c_uint64) for n in ['lifetime','upload','last_time']]+[(n,C.c_uint32) for n in ['phase','fault','total','calls','enter_attempted','leave_attempted']]
class SessionDiagnostic(C.Structure):
    _fields_=[(n,C.c_uint64) for n in ['lifetime','upload','command_ticket','ack_tx','bulk_packets']]+[(n,C.c_uint32) for n in ['phase','fault','bound','ready','loader_abort_calls']]
class SessionOps(C.Structure):
    _fields_=[('context',C.c_void_p),('read',READ),('write',WRITE),('begin',upload_checks.BEGIN),('poll',upload_checks.POLL),('abort',upload_checks.ABORT)]

def binding_root():
    value=os.environ.get('HELIX_SSB_SESSION_TEST_ROOT')
    return Path(value) if value else Path(checked(load(PROJECT/'results/ssb_session_validation_001/ACCEPTED_NATIVE.json')['receipt'])).parent

def configure_backend(lib):
    lib.hbm_size.restype=C.c_size_t
    lib.hbm_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,NOW,READ,WRITE,C.c_void_p]
    for name in ['hbm_bind','hbm_poll','hbm_leave']:getattr(lib,name).argtypes=[C.c_void_p,C.c_uint64]
    lib.hbm_enter.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64,C.c_size_t,C.c_uint64]
    lib.hbm_abort.argtypes=[C.c_void_p];lib.hbm_diagnostics.argtypes=[C.c_void_p,C.POINTER(ModeDiagnostic)]

class CsrModel:
    """Small PBM1 contract substitute, not RTL or physical mode qualification."""
    def __init__(self):
        self.reg={0:0x314d4250,4:0x10000,12:0,16:0,20:0,24:0,28:0,32:0,36:0,40:0,44:0,48:8192,52:32768,60:0}
        self.bound=False;self.bulk=False;self.deferred=False;self.drained=True
        self.stage={};self.history=[];self.fail_at=None;self.hook=None;self.on_commit=None;self.errors=[]
    def status(self):
        if 8 in self.reg:return self.reg[8]
        fatal=bool(self.reg[12] or self.reg[60]);enter=not self.bulk and not self.deferred and self.drained and not fatal
        leave=self.bulk and not self.reg[36] and not self.reg[40] and self.drained and not fatal
        return int(self.bound)|int(self.bulk)*2|int(enter)*4|int(leave)*8|int(self.deferred)*16|int(fatal)*32
    def event(self,kind,off,value):
        self.history.append((kind,off,value))
        if self.hook:self.hook(kind,off,value)
        if self.fail_at==len(self.history):raise RuntimeError('constructed mode I/O failure')
    def read(self,off):
        self.event('R',off,0)
        if off==8:return self.status()
        if off==44:return sum(1<<((key-64)//4) for key in self.stage)
        assert off in self.reg and off<=60
        return self.reg[off]
    def write(self,off,value):
        self.event('W',off,value)
        if off in [64,68,72,76,80]:
            assert not self.bulk and off not in self.stage;self.stage[off]=value;return
        assert off==56
        if value==1:
            assert self.status()&4 and len(self.stage)==5
            life=self.stage[64]|self.stage[68]<<32;tag=self.stage[72]|self.stage[76]<<32
            assert life and tag and (not self.bound or life==self.reg[16]|self.reg[20]<<32 and tag>self.reg[24]|self.reg[28]<<32)
            total=self.stage[80];assert total and total<=262144 and total%16==0
            self.reg.update({16:life&0xffffffff,20:life>>32,24:tag&0xffffffff,28:tag>>32,32:total,36:total,40:total})
            self.bulk=self.bound=True;self.stage.clear()
            if self.on_commit:self.on_commit()
        else:
            assert value==2 and self.status()&8;self.bulk=False
    def packet(self,n):
        assert self.bulk and self.reg[36]>=n and self.reg[40]>=n
        self.reg[36]-=n;self.reg[40]-=n

class BulkModeBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=binding_root();cls.lib=C.CDLL(str(checked(load(cls.root/'NATIVE_INPUT.json')['binary'])));configure_backend(cls.lib)
    def fresh(self,bind=True):
        lib=self.lib;state=C.create_string_buffer(lib.hbm_size());m=CsrModel();ctx=dict(time=0)
        def read(_,off,deadline,out):
            try:out[0]=m.read(off);return 0
            except BaseException as e:m.errors.append(repr(e));return -1
        def write(_,off,value,deadline):
            try:m.write(off,value);return 0
            except BaseException as e:m.errors.append(repr(e));return -1
        callbacks=NOW(lambda _:ctx['time']),READ(read),WRITE(write)
        self.assertEqual(lib.hbm_init(state,len(state),777,128,*callbacks,None),0);self.assertEqual(m.history,[])
        self.addCleanup(lambda:(state,m,ctx,callbacks));x=dict(state=state,model=m,ctx=ctx)
        if bind:self.assertEqual(lib.hbm_bind(state,25000),0)
        return x
    def enter(self,x,total=4032,tag=9,life=777):return self.lib.hbm_enter(x['state'],life,tag,total,25000)
    def diag(self,x):
        d=ModeDiagnostic();self.assertEqual(self.lib.hbm_diagnostics(x['state'],C.byref(d)),0);return d
    def sticky(self,x):
        before=list(x['model'].history)
        for name in ['hbm_bind','hbm_poll','hbm_leave']:self.assertLess(getattr(self.lib,name)(x['state'],25000),0)
        self.assertLess(self.enter(x),0);self.assertEqual(x['model'].history,before);self.assertEqual(self.diag(x).phase,4)
    def test_cold_bind_enter_drain_deferred_leave_and_reenter(self):
        x=self.fresh();self.assertEqual(self.enter(x),0);m=x['model']
        self.assertEqual([v for v in m.history if v[0]=='W'],[('W',64,777),('W',68,0),('W',72,9),('W',76,0),('W',80,4032),('W',56,1)])
        m.packet(4032);m.deferred=True;self.assertEqual(self.lib.hbm_poll(x['state'],25000),0);self.assertEqual(self.lib.hbm_leave(x['state'],25000),0)
        self.assertFalse(m.bulk);m.deferred=False;self.assertEqual(self.enter(x,16,10),0)
        if os.environ.get('HELIX_SSB_SESSION_TEST_ROOT'):atomic_json(self.root/'MODE_QA.json',dict(status='PASS_C_PBM1_ATOMIC_BIND_MODE_READBACK_CONSTRUCTED_CSR',history=m.history,hardware_accessed=False))
    def test_invalid_identity_version_geometry_or_adopted_binding_never_writes(self):
        for off,value in [(0,0),(4,2),(48,127),(52,512),(8,5),(16,777),(24,9),(44,1),(12,1),(60,1)]:
            x=self.fresh(False);x['model'].reg[off]=value
            if off==44:x['model'].stage[64]=777
            self.assertLess(self.lib.hbm_bind(x['state'],25000),0);self.assertFalse(any(v[0]=='W' for v in x['model'].history));self.sticky(x)
    def test_bad_lifetime_tag_or_total_fails_before_staging(self):
        for kwargs in [dict(life=778),dict(tag=0),dict(total=0),dict(total=15),dict(total=262160)]:
            x=self.fresh();start=len(x['model'].history);self.assertLess(self.enter(x,**kwargs),0);self.assertEqual(len(x['model'].history),start);self.sticky(x)
    def test_high_nonce_and_tag_halves_are_committed_exactly(self):
        x=self.fresh(False);self.lib.hbm_abort(x['state'])
        # A fresh object is required; software cannot rebind a faulted one.
        self.sticky(x)
        x=self.fresh();self.assertEqual(self.enter(x,16,0x100000009),0);self.assertEqual(x['model'].reg[28],1)
    def test_remaining_bytes_do_not_authorize_early_leave(self):
        x=self.fresh();self.enter(x);before=len(x['model'].history);self.assertLess(self.lib.hbm_leave(x['state'],25000),0)
        self.assertFalse(any(v==('W',56,2) for v in x['model'].history[before:]));self.assertTrue(x['model'].bulk);self.sticky(x)
    def test_same_tag_or_life_change_after_leave_is_not_adopted(self):
        for kwargs in [dict(tag=9),dict(life=778,tag=10)]:
            x=self.fresh();self.enter(x,16);x['model'].packet(16);self.assertEqual(self.lib.hbm_leave(x['state'],25000),0)
            self.assertLess(self.enter(x,16,**kwargs),0);self.sticky(x)
    def test_each_enter_io_failure_stops_without_retry_or_implicit_leave(self):
        good=self.fresh();start=len(good['model'].history);self.enter(good);count=len(good['model'].history)-start
        for i in range(1,count+1):
            x=self.fresh();x['model'].fail_at=len(x['model'].history)+i;self.assertLess(self.enter(x),0)
            self.assertNotIn(('W',56,2),x['model'].history);self.sticky(x)
    def test_post_commit_identity_mismatch_retains_unknown_mode(self):
        x=self.fresh();x['model'].on_commit=lambda:x['model'].reg.update({16:778})
        self.assertLess(self.enter(x),0);self.assertEqual(self.diag(x).enter_attempted,1);self.assertTrue(x['model'].bulk);self.sticky(x)
    def test_partial_progress_poll_is_not_completion(self):
        x=self.fresh();self.enter(x,16400);x['model'].packet(8192)
        self.assertEqual(self.lib.hbm_poll(x['state'],25000),0);self.assertEqual(self.diag(x).phase,3);self.assertNotIn(('W',56,2),x['model'].history)
    def test_fatal_path_or_csr_status_fences_poll(self):
        for off in [12,60]:
            x=self.fresh();self.enter(x);x['model'].reg[off]=1;self.assertLess(self.lib.hbm_poll(x['state'],25000),0);self.sticky(x)
    def test_deadline_before_io_and_after_callback_is_enforced(self):
        x=self.fresh(False);self.assertLess(self.lib.hbm_bind(x['state'],0),0);self.assertEqual(x['model'].history,[]);self.sticky(x)
        x=self.fresh();x['model'].hook=lambda *args:x['ctx'].update(time=25000);self.assertLess(self.enter(x),0);self.assertEqual(self.diag(x).fault,3);self.sticky(x)
    def test_regressing_clock_is_not_reset_or_rebound(self):
        x=self.fresh(False);x['ctx']['time']=100;self.assertEqual(self.lib.hbm_bind(x['state'],25000),0);x['ctx']['time']=99
        before=len(x['model'].history);self.assertLess(self.enter(x),0);self.assertEqual(len(x['model'].history),before);self.assertEqual(self.diag(x).fault,2);self.sticky(x)
    def test_callback_reentry_poison_prevents_next_bus_operation(self):
        x=self.fresh(False);x['model'].hook=lambda *args:self.lib.hbm_bind(x['state'],25000)
        self.assertLess(self.lib.hbm_bind(x['state'],25000),0);self.assertEqual(len(x['model'].history),1);self.assertEqual(self.diag(x).fault,7);self.sticky(x)
    def test_software_abort_performs_no_hardware_write(self):
        x=self.fresh();self.enter(x);before=list(x['model'].history);self.lib.hbm_abort(x['state']);self.assertEqual(x['model'].history,before);self.assertTrue(x['model'].bulk);self.sticky(x)
    def test_oversized_remaining_and_hardware_mode_loss_are_not_accepted(self):
        for mode in range(2):
            x=self.fresh();self.enter(x)
            if mode:x['model'].bulk=False
            else:x['model'].reg[36]=4033
            self.assertLess(self.lib.hbm_poll(x['state'],25000),0);self.sticky(x)
    def test_diagnostic_output_may_not_alias_state(self):
        x=self.fresh();self.assertLess(self.lib.hbm_diagnostics(x['state'],C.cast(x['state'],C.POINTER(ModeDiagnostic))),0)

class SsbSessionControllerTests(unittest.TestCase):
    transaction=mixed.MixedSupervisorTests.transaction
    actor=mixed.MixedSupervisorTests.fresh
    info=mixed.MixedSupervisorTests.info
    trace=mixed.MixedSupervisorTests.trace
    @classmethod
    def setUpClass(cls):
        cls.root=binding_root()
        if not os.environ.get('HELIX_SSB_SESSION_TEST_ROOT'):
            # The borrowed scheduler setup emits a live mapping receipt when
            # its explicit root env is set. General regression gets a fresh
            # root, preserving the qualified native runtime receipt verbatim.
            original=cls.root/'NATIVE_INPUT.json';runtime=PROJECT/'results'/('ssb_session_regression_runtime_'+uuid.uuid4().hex)
            runtime.mkdir();atomic_bytes(runtime/'NATIVE_INPUT.json',original.read_bytes())
            atomic_json(runtime/'BINDING_SOURCE.json',dict(binding=descriptor(original),qualified_root=str(cls.root),hardware_accessed=False));cls.root=runtime
        old=os.environ.get('HELIX_FAULT_SCHEDULER_TEST_ROOT');os.environ['HELIX_FAULT_SCHEDULER_TEST_ROOT']=str(cls.root)
        try:sched.configure(cls)
        finally:
            if old is None:os.environ.pop('HELIX_FAULT_SCHEDULER_TEST_ROOT')
            else:os.environ['HELIX_FAULT_SCHEDULER_TEST_ROOT']=old
        retained=cls.lib;lib=cls.scheduler
        # Test-only fixture adapter: real public owner/HMS types are unchanged.
        # hbc allocates8192 RX; no old fixture layout or private-state casts.
        for name,fn in list(vars(retained).items()):
            if isinstance(fn,C._CFuncPtr):
                target=getattr(lib,name);target.argtypes=fn.argtypes;target.restype=fn.restype
        for name in ['size','wire_size','init','object','buffer','now','clock','completion','fail','advance','info','trace']:
            fn=getattr(lib,'hbc_'+name);original=getattr(retained,'hmp_'+name);fn.argtypes=original.argtypes;fn.restype=original.restype
            setattr(lib,'hmp_'+name,fn)
        cls.lib=lib;configure_backend(lib);lib.hsc_size.restype=C.c_size_t
        lib.hsc_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,C.POINTER(SessionOps)]
        for name in ['hsc_bind','hsc_arm','hsc_step','hsc_poll_stop']:getattr(lib,name).argtypes=[C.c_void_p,C.c_uint64]
        lib.hsc_stop.argtypes=[C.c_void_p]
        lib.hsc_diagnostics.argtypes=[C.c_void_p,C.POINTER(SessionDiagnostic),C.POINTER(upload_checks.Diagnostic),C.POINTER(ModeDiagnostic)]
        cls.canonical=checked(load(cls.root/'NATIVE_INPUT.json')['canonical_binary']).read_bytes()
    def deadline(self,x):return self.lib.hmp_clock(x['f'])+25000
    def fresh(self,data=None,bind=True,budget=1000000):
        x=sched.FaultSchedulerTests.fresh(self);lib=self.lib;data=self.canonical if data is None else data
        backing=C.create_string_buffer(lib.hsc_size()+15);state=(C.addressof(backing)+15)&~15
        canonical=C.create_string_buffer(data);cap=(len(data)+63)//64*64;out=C.create_string_buffer(cap+63);buffer=(C.addressof(out)+63)&~63
        m=CsrModel();x.update(controller=state,model=m,source=canonical,data=data,buffer=buffer,capacity=cap,loaded=None,loader_ready=False,loader_calls=[],mode_errors=[],mode_trace=[])
        def read(_,off,deadline,outp):
            try:lib.hmp_now(x['f'],lib.hmp_clock(x['f'])+1);outp[0]=m.read(off);return 0
            except BaseException as e:x['mode_errors'].append(repr(e));return -1
        def write(_,off,value,deadline):
            try:
                lib.hmp_now(x['f'],lib.hmp_clock(x['f'])+1)
                if (off,value)==(56,1):x['mode_trace']=self.trace(x)
                m.write(off,value);return 0
            except BaseException as e:x['mode_errors'].append(repr(e));return -1
        def begin(_,pointer,length,deadline):
            x['loaded']=C.string_at(pointer,length);x['loader_calls'].append('begin');return -1 if x.get('fail_loader')=='begin' else 0
        def poll(_,deadline):x['loader_calls'].append('poll');return -1 if x.get('fail_loader')=='poll' else int(x['loader_ready'])
        def abort(_):
            x['loader_calls'].append(('abort',self.info(x,0,1,2)))
        callbacks=READ(read),WRITE(write),upload_checks.BEGIN(begin),upload_checks.POLL(poll),upload_checks.ABORT(abort)
        ops=SessionOps(None,*callbacks)
        self.assertEqual(lib.hsc_init(state,lib.hsc_size(),x['s'],x['state'],canonical,len(data),buffer,cap,9,budget,C.byref(ops)),0)
        self.assertEqual(m.history,[]);self.assertEqual(self.info(x,14,15,16,17),(8192,8192,0x100000,0x104000))
        self.addCleanup(lambda:(backing,canonical,out,callbacks,ops,x))
        if bind:self.assertEqual(lib.hsc_bind(state,self.deadline(x)),0)
        return x
    def diag(self,x):
        d,u,b=SessionDiagnostic(),upload_checks.Diagnostic(),ModeDiagnostic()
        self.assertEqual(self.lib.hsc_diagnostics(x['controller'],C.byref(d),C.byref(u),C.byref(b)),0);return d,u,b
    def command(self,x,data=None):
        lib=self.lib;data=(f'loadSSB {len(x["data"])} \n'.encode() if data is None else data)
        self.assertEqual(lib.hsc_arm(x['controller'],self.deadline(x)),0)
        C.memset(lib.hmp_buffer(x['f'],0),0xa5,8192);C.memmove(lib.hmp_buffer(x['f'],0),data,len(data));lib.hmp_completion(x['f'],0,5,len(data))
        return lib.hsc_step(x['controller'],self.deadline(x))
    def complete(self,x):
        x['ready']=True;self.lib.hmp_completion(x['f'],1,5,0)
        return self.lib.hsc_step(x['controller'],self.deadline(x))
    def start(self,x):self.assertEqual(self.command(x),0);self.assertEqual(self.complete(x),1);self.assertEqual(self.diag(x)[0].phase,4)
    def packet(self,x,data,flags=5,actual=None):
        lib=self.lib;self.assertEqual(lib.hsc_step(x['controller'],self.deadline(x)),0);self.assertEqual(self.info(x,0),(2,))
        C.memset(lib.hmp_buffer(x['f'],0),0xa5,8192);C.memmove(lib.hmp_buffer(x['f'],0),data,len(data))
        lib.hmp_completion(x['f'],0,flags,len(data) if actual is None else actual);x['model'].packet(len(data))
        return lib.hsc_step(x['controller'],self.deadline(x))
    def ready(self,x):
        for i in range(0,len(x['data']),8192):self.assertEqual(self.packet(x,x['data'][i:i+8192]),0)
        self.assertEqual(x['loaded'],x['data']);self.assertEqual(self.diag(x)[0].phase,5)
        self.assertEqual(self.lib.hsc_step(x['controller'],self.deadline(x)),0);self.assertTrue(x['model'].bulk)
        x['loader_ready']=True;self.assertEqual(self.lib.hsc_step(x['controller'],self.deadline(x)),3)
        self.assertFalse(x['model'].bulk);self.assertEqual(C.string_at(x['buffer'],len(x['data'])),x['data'])
    def sticky(self,x):
        self.assertEqual(self.diag(x)[0].phase,6);self.assertEqual(self.info(x,0,1,2),(5,6,4))
        self.assertEqual(x['loader_calls'][-1],('abort',(5,6,4)))
        before=list(x['history']),list(x['model'].history),self.trace(x)
        for name in ['hsc_arm','hsc_step']:self.assertLess(getattr(self.lib,name)(x['controller'],self.deadline(x)),0)
        self.assertEqual((x['history'],x['model'].history,self.trace(x)),before);self.assertEqual(self.diag(x)[0].loader_abort_calls,1)
    def test_canonical_ack_same_rx_owner_loader_then_next_command(self):
        x=self.fresh();self.start(x);self.ready(x)
        d,u,b=self.diag(x);self.assertEqual((d.command_ticket,d.ack_tx,d.bulk_packets,u.received),(1,1,1,4032))
        self.assertEqual(self.info(x,4,7,8),(1,2,2));self.assertNotIn(21,x['mode_trace'])
        self.assertEqual(self.command(x,b'readReg 6\n'),0);self.assertEqual(x['prepared'][1:3],(3,2));self.assertEqual(self.complete(x),1)
        if os.environ.get('HELIX_SSB_SESSION_TEST_ROOT'):
            atomic_json(self.root/'SESSION_QA.json',dict(status='PASS_REAL_C_SINGLE_RX_OWNER_SSB_ACK_BULK_LOADER_ROUTING_HOST_MODELS',source_sha256=hashlib.sha256(x['data']).hexdigest(),received_sha256=hashlib.sha256(C.string_at(x['buffer'],4032)).hexdigest(),received_bytes=u.received,command_ticket=d.command_ticket,ack_tx=d.ack_tx,bulk_packets=d.bulk_packets,final_owner_sequences=list(self.info(x,4,7,8,9)),mode_history=x['model'].history,loader_calls=x['loader_calls'],wire_dma_cache_and_csr_constructed=True,physical_reserved_ddr=False,hardware_accessed=False))
    def test_multipart_keeps_global_rx_tickets_and_single_ack(self):
        data=bytes((i*73+i//256)&255 for i in range(16400));x=self.fresh(data);self.start(x);self.ready(x)
        self.assertEqual(self.info(x,4,7,8,9),(1,2,4,1));self.assertEqual(self.diag(x)[0].bulk_packets,3)
    def test_ioc_alone_does_not_start_bulk_dma(self):
        x=self.fresh();self.command(x);self.lib.hmp_completion(x['f'],1,5,0)
        self.assertEqual(self.lib.hsc_step(x['controller'],self.deadline(x)),0);self.assertEqual(self.info(x,8),(1,));self.assertEqual(self.diag(x)[0].phase,3)
        self.assertEqual(self.complete(x),1)
    def test_wire_event_alone_still_waits_for_ioc(self):
        x=self.fresh();self.command(x);x['ready']=True
        self.assertEqual(self.lib.hsc_step(x['controller'],self.deadline(x)),0);self.assertEqual(self.diag(x)[0].phase,3);self.assertEqual(self.info(x,8),(1,))
        self.assertEqual(self.complete(x),1)
    def test_control_and_no_reply_sequences_remain_distinct_before_ssb(self):
        x=self.fresh();self.assertEqual(self.command(x,x['payload'][3]),0);self.assertEqual(self.complete(x),1)
        self.assertEqual(self.command(x,b'writeReg 4 7\n'),2);self.start(x);self.ready(x)
        d=self.diag(x)[0];self.assertEqual((d.command_ticket,d.ack_tx),(3,2));self.assertEqual(self.info(x,4,5,7,8),(2,1,3,4))
    def test_wrong_ssb_command_never_prepares_ack(self):
        x=self.fresh();self.assertLess(self.command(x,b'loadSSB 16\n'),0);self.assertNotIn(21,self.trace(x));self.assertFalse(x['model'].bulk);self.sticky(x)
    def test_corrupted_bulk_never_copies_or_calls_loader(self):
        x=self.fresh();self.start(x);before=C.string_at(x['buffer'],4032);bad=bytearray(x['data']);bad[31]^=1
        self.assertLess(self.packet(x,bytes(bad)),0);self.assertEqual(C.string_at(x['buffer'],4032),before);self.assertIsNone(x['loaded']);self.sticky(x)
    def test_bad_ioc_actual_length_or_error_is_not_bulk_data(self):
        for kwargs in [dict(flags=7),dict(flags=1),dict(actual=8193),dict(actual=0)]:
            x=self.fresh();self.start(x);self.assertLess(self.packet(x,x['data'],**kwargs),0);self.assertIsNone(x['loaded']);self.sticky(x)
    def test_loader_failure_retains_uncertain_storage_and_closes_gates_first(self):
        for stage in ['begin','poll']:
            x=self.fresh();self.start(x);x['fail_loader']=stage;code=self.packet(x,x['data'])
            if stage=='poll':self.assertEqual(code,0);code=self.lib.hsc_step(x['controller'],self.deadline(x))
            self.assertLess(code,0);self.assertTrue(x['model'].bulk);self.sticky(x)
    def test_platform_irq_during_bulk_prevents_another_start(self):
        x=self.fresh();self.start(x);before=list(self.trace(x));x['pfs'][8]=3
        self.assertLess(self.lib.hsc_step(x['controller'],self.deadline(x)),0);self.assertEqual(self.trace(x),before)
        self.assertEqual((x['dma'][0]&1,x['dma'][48]&1),(0,0));self.sticky(x)
    def test_mode_fault_during_bulk_uses_same_scheduler_stop(self):
        x=self.fresh();self.start(x);x['model'].reg[60]=1
        self.assertLess(self.lib.hsc_step(x['controller'],self.deadline(x)),0);self.sticky(x)
    def test_mode_commit_io_failure_does_not_publish_ack_or_retry(self):
        x=self.fresh();x['model'].fail_at=len(x['model'].history)+2
        self.assertLess(self.command(x),0);self.assertNotIn(21,self.trace(x));self.sticky(x)
    def test_upload_timeout_and_cancel_keep_completed_prefixes(self):
        for cancel in [False,True]:
            x=self.fresh(b'a'*8208);self.start(x);self.assertEqual(self.packet(x,b'a'*8192),0)
            before=C.string_at(x['buffer'],8208)
            if cancel:code=self.lib.hsc_stop(x['controller'])
            else:self.lib.hmp_now(x['f'],1000100);code=self.lib.hsc_step(x['controller'],self.deadline(x))
            self.assertLess(code,0);self.assertEqual(C.string_at(x['buffer'],8208),before);self.assertEqual(self.info(x,4),(1,));self.sticky(x)
    def test_ready_session_cannot_rebind_another_upload(self):
        x=self.fresh();self.start(x);self.ready(x);before=list(x['model'].history)
        self.assertLess(self.command(x),0);self.assertEqual(x['model'].history,before);self.sticky(x)
    def test_ordinary_arm_during_bulk_is_api_fault(self):
        x=self.fresh();self.start(x);self.assertLess(self.lib.hsc_arm(x['controller'],self.deadline(x)),0);self.sticky(x)
    def test_stop_poll_only_observes_halt_and_does_not_reclaim_memory(self):
        x=self.fresh();self.start(x);self.lib.hsc_stop(x['controller']);x['dma'][4]=x['dma'][52]=1
        self.assertEqual(self.lib.hsc_poll_stop(x['controller'],self.deadline(x)),1)
        self.assertEqual(self.lib.hsc_poll_stop(x['controller'],self.deadline(x)),1)
        q=sched.DmaDiagnostic();g=sched.GuardDiagnostic();d=sched.Diagnostic()
        self.assertEqual(self.scheduler.hfs_diagnostics(x['state'],C.byref(d),C.byref(g),C.byref(q)),0)
        self.assertEqual((q.phase,g.bank_valid),(3,0));self.sticky(x)
