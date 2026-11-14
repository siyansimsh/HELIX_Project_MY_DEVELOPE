"""Actual DMA1 SDK submission, model device/GPIO/cache and HSC integration."""
import ctypes as C,os,unittest
from pathlib import Path
from helix_isac.storage import PROJECT,load,checked,descriptor,atomic_json
import test_dma0_binding as dma0
import test_ps_mixed_supervisor as mixed
from test_ssb_session import SessionOps,CsrModel
from wire_event_checks import READ,WRITE
from test_ssb_upload import BEGIN,POLL,ABORT
from test_dma_quarantine import IO


class Diagnostic(C.Structure):
    _fields_=[(n,C.c_uint64) for n in ['dma_address','last_time','deadline','wait_until','stop_deadline']]+[(n,C.c_size_t) for n in ['capacity','total','submitted','completed']]+[(n,C.c_uint32) for n in ['phase','fault','last_status','starts','acknowledged','stop_calls','stable_halt','isolated','cleanup_errors','polls','stop_polls']]


class LbmLoaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.explicit=bool(os.environ.get('HELIX_LBM_TEST_ROOT'))
        cls.root=Path(os.environ['HELIX_LBM_TEST_ROOT']) if cls.explicit else Path(checked(load(PROJECT/'results/lbm_loader_validation_001/ACCEPTED_NATIVE.json')['input'])).parent
        cfg=load(cls.root/'NATIVE_INPUT.json');cls.lib=lib=C.CDLL(str(checked(cfg['binary'])))
        lib.hjl_size.restype=C.c_size_t;lib.hll_size.restype=C.c_size_t
        lib.hjl_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint32,C.c_void_p,C.c_uint64,C.c_size_t]
        for n in ['hjl_object','hjl_source','hjl_device']:
            getattr(lib,n).argtypes=[C.c_void_p];getattr(lib,n).restype=C.c_void_p
        for n in ['hjl_release','hll_bind','hll_abort','hjl_bad_diag']:getattr(lib,n).argtypes=[C.c_void_p]
        lib.hjl_now.argtypes=[C.c_void_p,C.c_uint64]
        for n in ['hjl_reg','hjl_behavior']:getattr(lib,n).argtypes=[C.c_void_p,C.c_uint32,C.c_uint32]
        lib.hjl_info.argtypes=[C.c_void_p,C.c_uint32];lib.hjl_info.restype=C.c_uint64
        lib.hjl_event.argtypes=[C.c_void_p,C.c_uint32,C.c_uint32];lib.hjl_event.restype=C.c_uint64
        lib.hjl_done.argtypes=[C.c_void_p,C.c_uint32]
        lib.hll_begin.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_uint64]
        for n in ['hll_poll','hll_poll_stop']:getattr(lib,n).argtypes=[C.c_void_p,C.c_uint64]
        lib.hll_diagnostics.argtypes=[C.c_void_p,C.POINTER(Diagnostic)]
        cls.dma0_input=cfg['dma0_input'];old=os.environ.get('HELIX_DMA0_BINDING_TEST_ROOT');os.environ['HELIX_DMA0_BINDING_TEST_ROOT']=str(Path(checked(cls.dma0_input)).parent)
        try:dma0.Dma0BindingTests.setUpClass()
        finally:
            if old is None:os.environ.pop('HELIX_DMA0_BINDING_TEST_ROOT')
            else:os.environ['HELIX_DMA0_BINDING_TEST_ROOT']=old
    def fresh(self,total=4032,defect=0,source=None,bus=0,capacity=0,bind=True):
        backing=C.create_string_buffer(self.lib.hjl_size()+63);f=(C.addressof(backing)+63)&~63
        self.addCleanup(lambda:(self.lib.hjl_release(f),backing))
        code=self.lib.hjl_init(f,total,defect,source,bus,capacity)
        if defect:self.assertLess(code,0);self.assertEqual(self.lib.hjl_info(f,0),0);return f
        self.assertEqual(code,0);self.assertEqual(self.lib.hjl_info(f,0),0)
        s=self.lib.hjl_object(f)
        if bind:self.assertEqual(self.lib.hll_bind(s),0)
        return f,s
    def diag(self,s):
        d=Diagnostic();self.assertEqual(self.lib.hll_diagnostics(s,C.byref(d)),0);return d
    def events(self,f):return [[self.lib.hjl_event(f,i,j) for j in range(4)] for i in range(self.lib.hjl_info(f,0))]
    def begin(self,f,s,total=4032,deadline=25000):return self.lib.hll_begin(s,self.lib.hjl_source(f),total,deadline)
    def start(self,f,s,total=4032):
        self.assertEqual(self.begin(f,s,total),0);self.lib.hjl_now(f,10);self.assertEqual(self.lib.hll_poll(s,25000),0);self.assertEqual(self.diag(s).phase,4)
    def complete(self,f,s):
        while self.diag(s).phase==4:
            self.assertEqual(self.lib.hjl_done(f,0x1002),0);self.assertEqual(self.lib.hll_poll(s,25000),0)
        self.assertEqual(self.diag(s).phase,5);self.lib.hjl_now(f,self.diag(s).wait_until);self.assertEqual(self.lib.hll_poll(s,25000),1)
    def stopped(self,f,s):
        self.assertEqual(self.lib.hll_poll_stop(s,50000),0);self.assertEqual(self.lib.hll_poll_stop(s,50000),1)
        d=self.diag(s);self.assertEqual((d.phase,d.isolated,d.stop_calls),(9,1,1));self.assertEqual(self.lib.hjl_info(f,2)&7,0)
    def test_eighteen_invalid_geometry_and_memory_inputs_have_no_io(self):
        for defect in range(1,19):
            with self.subTest(defect=defect):self.fresh(defect=defect)
    def test_bind_is_read_only_once_and_rejects_stale_ioc(self):
        f,s=self.fresh(bind=False);self.lib.hjl_reg(f,4,0x1002);self.assertLess(self.lib.hll_bind(s),0)
        e=self.events(f);self.assertEqual([v[0] for v in e],[1,1]);self.assertLess(self.lib.hll_bind(s),0);self.assertEqual(self.events(f),e)
    def test_normal_bind_never_resets_or_writes_control(self):
        f,s=self.fresh();e=self.events(f);self.assertEqual([v[0] for v in e],[1,1]);self.assertLess(self.lib.hll_bind(s),0);self.assertLess(self.lib.hjl_bad_diag(f),0);self.assertEqual(self.events(f),e)
    def test_reset_hold_and_settle_are_nonblocking_minima(self):
        f,s=self.fresh();self.assertEqual(self.begin(f,s),0);self.assertEqual(self.diag(s).phase,3)
        self.lib.hjl_now(f,9);self.assertEqual(self.lib.hll_poll(s,25000),0);self.assertEqual(self.lib.hjl_info(f,4),0)
        self.lib.hjl_now(f,10);self.assertEqual(self.lib.hll_poll(s,25000),0);self.assertEqual(self.lib.hjl_done(f,0x1002),0);self.assertEqual(self.lib.hll_poll(s,25000),0)
        self.lib.hjl_now(f,1009);self.assertEqual(self.lib.hll_poll(s,25000),0);self.assertEqual(self.lib.hjl_info(f,2)&1,0)
        self.lib.hjl_now(f,1010);self.assertEqual(self.lib.hll_poll(s,25000),1);self.assertEqual(self.lib.hjl_info(f,2),5)
    def test_exact_sdk_segments_cover_canonical_multipart_and_full_capacity(self):
        # Each subcase has an independent initialized fixture. completed memory
        # is the modeled device consumer, not a copy made by the loader.
        for total in [4032,16400,262144]:
            with self.subTest(total=total):
                f,s=self.fresh(total);self.start(f,s,total);self.complete(f,s);d=self.diag(s);e=self.events(f)
                self.assertEqual(C.string_at(self.lib.hjl_device(f),total),C.string_at(self.lib.hjl_source(f),total))
                lengths=[min(8192,total-i) for i in range(0,total,8192)]
                self.assertEqual([v[3] for v in e if v[:2]==[2,0x28]],lengths)
                self.assertEqual((d.starts,d.acknowledged,d.completed), (len(lengths),len(lengths),total))
                self.assertEqual([v[2] for v in e if v[0]==4],[self.lib.hjl_info(f,5)]);self.assertEqual(self.lib.hjl_info(f,1),0)
    def test_idle_without_ioc_never_completes_or_arms(self):
        f,s=self.fresh();self.start(f,s);self.lib.hjl_reg(f,4,2);self.assertEqual(self.lib.hll_poll(s,25000),0);self.assertEqual(self.diag(s).completed,0);self.assertEqual(self.lib.hjl_info(f,2)&1,0)
    def test_error_priority_and_incomplete_ioc_do_not_acknowledge(self):
        for sr in [0x5022,0x4020,0x1000,1]:
            with self.subTest(sr=sr):
                f,s=self.fresh();self.start(f,s);self.lib.hjl_reg(f,4,sr);self.assertLess(self.lib.hll_poll(s,25000),0)
                self.assertFalse(any(v[:2]==[2,4] for v in self.events(f)));self.assertEqual(self.diag(s).completed,0);self.stopped(f,s)
        f,s=self.fresh();self.start(f,s);before=sum(v[:2]==[2,0] for v in self.events(f));self.lib.hjl_reg(f,0,0x10005)
        self.assertLess(self.lib.hll_poll(s,25000),0);self.assertEqual(sum(v[:2]==[2,0] for v in self.events(f)),before)
        self.assertEqual(self.diag(s).cleanup_errors&8,8);self.assertEqual(self.diag(s).isolated,0)
    def test_deadline_and_backward_clock_stop_with_no_success(self):
        for now in [25000,9]:
            with self.subTest(now=now):
                f,s=self.fresh();self.start(f,s);self.lib.hjl_now(f,now);self.assertLess(self.lib.hll_poll(s,25000),0);self.assertEqual(self.diag(s).fault,2)
                self.assertEqual(self.lib.hjl_info(f,2)&7,0)
    def test_abort_is_idempotent_and_keeps_source_storage(self):
        f,s=self.fresh();self.start(f,s);before=C.string_at(self.lib.hjl_source(f),4032);self.lib.hll_abort(s);e=self.events(f);self.lib.hll_abort(s);self.assertEqual(self.events(f),e);self.stopped(f,s)
        self.assertEqual(C.string_at(self.lib.hjl_source(f),4032),before);self.assertLess(self.begin(f,s),0);self.assertEqual(self.events(f),e+[[1,0,0,0x10000],[1,4,0,1]]*2)
    def test_unhalted_abort_does_not_release_or_retry(self):
        f,s=self.fresh();self.start(f,s);self.lib.hjl_behavior(f,2,1);self.lib.hll_abort(s)
        self.assertEqual(self.lib.hll_poll_stop(s,50000),0);self.lib.hjl_now(f,25010);self.assertLess(self.lib.hll_poll_stop(s,50000),0)
        self.assertEqual((self.diag(s).isolated,self.diag(s).stop_calls),(0,1));self.assertEqual(self.lib.hjl_info(f,2)&7,0)
    def test_gpio_failures_close_all_gates_and_keep_cleanup_failure_visible(self):
        for pin in [80,82,83,81]:
            with self.subTest(pin=pin):
                f,s=self.fresh();self.lib.hjl_behavior(f,0,pin);code=self.begin(f,s)
                if pin==81:self.assertEqual(code,0);self.lib.hjl_now(f,10);code=self.lib.hll_poll(s,25000)
                self.assertLess(code,0);self.stopped(f,s)
        f,s=self.fresh();self.start(f,s);self.lib.hjl_behavior(f,0,80);self.lib.hll_abort(s)
        self.assertEqual(self.lib.hll_poll_stop(s,50000),0);self.assertLess(self.lib.hll_poll_stop(s,50000),0);self.assertEqual(self.diag(s).isolated,0)
        f,s=self.fresh();self.start(f,s);self.assertEqual(self.lib.hjl_done(f,0x1002),0);self.assertEqual(self.lib.hll_poll(s,25000),0)
        self.lib.hjl_behavior(f,0,80);self.lib.hjl_now(f,1010);self.assertLess(self.lib.hll_poll(s,25000),0);self.stopped(f,s)
    def test_reentrant_gpio_callback_cannot_reopen_or_submit(self):
        f,s=self.fresh();self.lib.hjl_behavior(f,1,83);self.assertLess(self.begin(f,s),0);self.assertEqual(self.diag(s).fault,7);self.assertEqual(self.lib.hjl_info(f,4),0);self.stopped(f,s)
    def test_sdk_reject_after_bind_is_a_sticky_failure(self):
        f,s=self.fresh();self.assertEqual(self.begin(f,s),0);self.lib.hjl_behavior(f,4,1);self.lib.hjl_now(f,10);self.assertLess(self.lib.hll_poll(s,25000),0)
        self.assertEqual(self.diag(s).fault,5);self.assertEqual(self.lib.hjl_info(f,4),0);self.stopped(f,s)
    def test_fixed_clock_poll_budget_is_bounded(self):
        f,s=self.fresh();self.assertEqual(self.begin(f,s),0)
        for _ in range(1000):self.assertEqual(self.lib.hll_poll(s,25000),0)
        self.assertLess(self.lib.hll_poll(s,25000),0);self.assertEqual(self.diag(s).fault,2);self.assertEqual(self.lib.hjl_info(f,4),0);self.stopped(f,s)
    def test_caller_deadline_can_shorten_but_never_extend(self):
        f,s=self.fresh();self.assertEqual(self.begin(f,s,deadline=5000),0);self.assertEqual(self.diag(s).deadline,5000)
        self.assertEqual(self.lib.hll_poll(s,9000),0);self.assertEqual(self.diag(s).deadline,5000)
        self.assertEqual(self.lib.hll_poll(s,2000),0);self.assertEqual(self.diag(s).deadline,2000)
    def session(self,total):
        h=dma0.Dma0BindingTests('runTest');self.addCleanup(h.doCleanups);h.lib=dma0.Dma0BindingTests.lib;h.control_replay=dma0.Dma0BindingTests.control_replay
        data=bytes((i*71+i//256)&255 for i in range(total));h.canonical=data;f=h.fresh(total);t=h.transaction();self.assertEqual(h.lib.hjd_attach(f,t[0]),0);hms=h.lib.hjd_object(f,2)
        bd=dma0.BindingDiagnostic();self.assertEqual(h.lib.hdb_diagnostics(h.lib.hjd_object(f,3),C.byref(bd)),0)
        buffer=h.lib.hjd_buffer(f,2);lf,ls=self.fresh(total,source=buffer,bus=bd.upload_dma,capacity=bd.upload_capacity)
        x=dict(f=f,hms=hms,data=data,wire_ready=False,wire_delivered=False,prepared=None,loaded=None,events=[],lf=lf,ls=ls,buffer=buffer)
        def attest(_,life,tx,deadline):return 0 if (life,tx)==(777,1) else -1
        def prepare(_,r,tx,deadline):x['prepared']=(r.contents.lifetime,r.contents.transfer,tx);x['wire_delivered']=False;return 0
        def poll(_,deadline,life,ticket,seq):
            if not x['wire_ready'] or x['wire_delivered']:return 0
            life[0],ticket[0],seq[0]=x['prepared'];x['wire_delivered']=True;return 1
        wirecb=mixed.ATTEST(attest),mixed.PREPARE(prepare),mixed.POLL(poll),mixed.ACK(lambda *a:0),mixed.ABORT(lambda _:None);wire=mixed.WireOps(None,*wirecb)
        self.assertEqual(h.lib.hms_attach_wire(hms,C.byref(wire),25000),0)
        sb=C.create_string_buffer(h.lib.hfs_size()+15);scheduler=(C.addressof(sb)+15)&~15;io=IO();self.assertEqual(h.lib.hjd_stop_io(f,C.byref(io)),0)
        pfs={0:0x31534650,4:0x10000,8:0,12:0,16:0,20:0,24:0,28:14};stage={}
        def read(_,off,deadline,out):out[0]=pfs[off];return 0
        def write(_,off,value,deadline):
            if off in [40,44]:stage[off]=value;pfs[24]|=1 if off==40 else 2
            else:pfs.update({8:1,16:stage[40],20:stage[44],24:0})
            return 0
        pcb=READ(read),WRITE(write);self.assertEqual(h.lib.hfs_init(scheduler,h.lib.hfs_size(),hms,C.byref(io),25000,128,128,*pcb,None),0);self.assertEqual(h.lib.hfs_bind(scheduler,25000),0)
        model=CsrModel();cb=C.create_string_buffer(h.lib.hsc_size()+15);controller=(C.addressof(cb)+15)&~15;canonical=C.create_string_buffer(data)
        def mr(_,off,deadline,out):out[0]=model.read(off);return 0
        def mw(_,off,value,deadline):model.write(off,value);return 0
        callbacks=READ(mr),WRITE(mw),BEGIN(('hll_begin',self.lib)),POLL(('hll_poll',self.lib)),ABORT(('hll_abort',self.lib));ops=SessionOps(ls,*callbacks)
        self.assertEqual(h.lib.hsc_init(controller,h.lib.hsc_size(),hms,scheduler,canonical,total,buffer,bd.upload_capacity,9,1000000,C.byref(ops)),0);self.assertEqual(h.lib.hsc_bind(controller,25000),0)
        x.update(controller=controller,scheduler=scheduler,model=model);self.addCleanup(lambda:(x,t,wirecb,wire,sb,io,pcb,cb,canonical,callbacks,ops));return h,x
    def receive_upload(self,h,x):
        h.command(x);h.retire(x)
        for i in range(0,len(x['data']),8192):self.assertEqual(h.packet(x,x['data'][i:i+8192]),0)
        self.assertEqual(h.diag(x)[0].phase,5);self.assertEqual(self.diag(x['ls']).phase,3)
    def finish_session(self,h,x):
        lf,ls=x['lf'],x['ls'];self.lib.hjl_now(lf,10);h.lib.hjd_now(x['f'],10);self.assertEqual(h.step(x),0)
        while self.diag(ls).phase==4:
            self.assertEqual(self.lib.hjl_done(lf,0x1002),0);self.assertEqual(h.step(x),0)
        now=self.diag(ls).wait_until;self.lib.hjl_now(lf,now);h.lib.hjd_now(x['f'],now);self.assertEqual(h.step(x),3)
        self.assertEqual(C.string_at(self.lib.hjl_device(lf),len(x['data'])),x['data']);self.assertEqual(h.diag(x)[0].ready,1)
    def test_hsc_canonical_uses_actual_loader_callbacks(self):
        h,x=self.session(4032);self.receive_upload(h,x);self.finish_session(h,x)
        if self.explicit:atomic_json(self.root/'HSC_LOADER_QA.json',dict(status='PASS_HSC_DMA0_DMA1_SDK_DEVICE_MODELS',dma0_input=self.dma0_input,loader_events=self.events(x['lf']),loader_completed=self.diag(x['ls']).completed,dma0_events=h.events(x['f']),hsc_ready=h.diag(x)[0].ready,wire_csr_gpio_cache_memory_are_models=True,fresh_rtl=False,hardware_accessed=False))
    def test_hsc_multipart_loader_never_rearms_rx_until_ready(self):
        h,x=self.session(16400);self.receive_upload(h,x);starts=h.lib.hjd_info(x['f'],21);self.assertEqual(h.step(x),0);self.assertEqual(h.lib.hjd_info(x['f'],21),starts);self.finish_session(h,x)
    def test_hsc_abort_keeps_dma1_prefix_and_requires_separate_stop_poll(self):
        h,x=self.session(16400);self.receive_upload(h,x);lf,ls=x['lf'],x['ls'];self.lib.hjl_now(lf,10);h.lib.hjd_now(x['f'],10);self.assertEqual(h.step(x),0)
        self.assertEqual(self.lib.hjl_done(lf,0x1002),0);self.assertEqual(h.step(x),0);self.assertEqual(self.diag(ls).completed,8192)
        self.assertLess(h.lib.hsc_stop(x['controller']),0);self.assertEqual([h.lib.hjd_info(x['f'],i) for i in [0,1,2]],[5,6,4]);self.assertEqual(self.diag(ls).phase,8)
        for _ in range(3):h.lib.hsc_poll_stop(x['controller'],25000)
        self.stopped(lf,ls);self.assertEqual(C.string_at(x['buffer'],len(x['data'])),x['data']);self.assertEqual(C.string_at(self.lib.hjl_device(lf),8192),x['data'][:8192]);self.assertEqual(self.lib.hjl_info(lf,3),8192)

if __name__=='__main__':unittest.main()
