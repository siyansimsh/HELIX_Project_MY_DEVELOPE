"""Original DMA backends/SDK submission with explicit register/cache/wire models."""
import ctypes as C,os,unittest,hashlib
from pathlib import Path
from helix_isac.storage import PROJECT,load,checked,atomic_json,descriptor
import test_dma_rx_owner as rxchecks
from test_ps_mixed_supervisor import WireOps,ATTEST,PREPARE,POLL,ACK,ABORT
from test_dma_quarantine import IO,Diagnostics as StopDiagnostic
from test_ps_fault_scheduler import Diagnostic as SchedulerDiagnostic
from test_platform_fault_guard import Diagnostic as GuardDiagnostic
from test_ssb_session import CsrModel,SessionOps,SessionDiagnostic,ModeDiagnostic
from test_ssb_upload import Diagnostic as UploadDiagnostic,BEGIN,POLL as LPOLL,ABORT as LABORT
from wire_event_checks import NOW,READ,WRITE
from ps_island_integrated_checks import READ as AXREAD,WRITE as AXWRITE

class BindingDiagnostic(C.Structure):
    _fields_=[(n,C.c_uint64) for n in ['lifetime','base','rx_dma','tx_dma','upload_dma']]+[(n,C.c_size_t) for n in ['rx_capacity','tx_capacity','upload_capacity','upload_bytes']]+[(n,C.c_uint32) for n in ['phase','fault','same_driver']]

class Dma0BindingTests(unittest.TestCase):
    transaction=rxchecks.NativeDmaRxOwnerTests.transaction
    @classmethod
    def setUpClass(cls):
        value=os.environ.get('HELIX_DMA0_BINDING_TEST_ROOT');cls.explicit=bool(value)
        cls.root=Path(value) if value else Path(checked(load(PROJECT/'results/dma0_binding_validation_001/ACCEPTED_NATIVE.json')['input'])).parent
        cfg=load(cls.root/'NATIVE_INPUT.json');cls.lib=lib=C.CDLL(str(checked(cfg['binary'])));cls.control_replay=cfg['control_replay'];cls.canonical=checked(cfg['canonical_binary']).read_bytes()
        for n in ['hjd_size','hdb_size','hct_size','hrc_service_size','hrd_size','axm_backend_size','hfs_size','hsc_size']:getattr(lib,n).restype=C.c_size_t
        lib.hjd_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint32]
        for n in ['hjd_bind','hjd_release']:getattr(lib,n).argtypes=[C.c_void_p]
        for n in ['hjd_object','hjd_buffer']:
            getattr(lib,n).argtypes=[C.c_void_p,C.c_uint32];getattr(lib,n).restype=C.c_void_p
        for n in ['hjd_info','hjd_get_reg']:
            getattr(lib,n).argtypes=[C.c_void_p,C.c_uint32];getattr(lib,n).restype=C.c_uint64
        lib.hjd_event.argtypes=[C.c_void_p,C.c_uint32,C.c_uint32];lib.hjd_event.restype=C.c_uint64
        lib.hjd_clock.argtypes=[C.c_void_p];lib.hjd_clock.restype=C.c_uint64;lib.hjd_now.argtypes=[C.c_void_p,C.c_uint64]
        lib.hjd_attach.argtypes=[C.c_void_p,C.c_void_p];lib.hjd_stop_io.argtypes=[C.c_void_p,C.POINTER(IO)]
        lib.hjd_receive.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_uint32];lib.hjd_tx_done.argtypes=[C.c_void_p,C.c_uint32];lib.hjd_reg.argtypes=[C.c_void_p,C.c_uint32,C.c_uint32]
        lib.hdb_diagnostics.argtypes=[C.c_void_p,C.POINTER(BindingDiagnostic)]
        lib.axm_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,C.c_uint32,NOW,AXREAD,AXWRITE,C.c_void_p];lib.axm_bind.argtypes=[C.c_void_p,C.c_uint64]
        lib.hct_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint32,C.c_uint16,C.c_uint16]
        lib.hms_attach_wire.argtypes=[C.c_void_p,C.POINTER(WireOps),C.c_uint64]
        lib.hfs_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.POINTER(IO),C.c_uint32,C.c_uint32,C.c_uint32,READ,WRITE,C.c_void_p]
        lib.hfs_bind.argtypes=[C.c_void_p,C.c_uint64]
        lib.hfs_diagnostics.argtypes=[C.c_void_p,C.POINTER(SchedulerDiagnostic),C.POINTER(GuardDiagnostic),C.POINTER(StopDiagnostic)]
        lib.hsc_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,C.POINTER(SessionOps)]
        for n in ['hsc_bind','hsc_arm','hsc_step','hsc_poll_stop']:getattr(lib,n).argtypes=[C.c_void_p,C.c_uint64]
        lib.hsc_stop.argtypes=[C.c_void_p];lib.hsc_diagnostics.argtypes=[C.c_void_p,C.POINTER(SessionDiagnostic),C.POINTER(UploadDiagnostic),C.POINTER(ModeDiagnostic)]
    def fresh(self,size=4032,defect=0,bind=True):
        back=C.create_string_buffer(self.lib.hjd_size()+63);f=(C.addressof(back)+63)&~63
        self.addCleanup(lambda:(self.lib.hjd_release(f),back));code=self.lib.hjd_init(f,size,defect)
        if defect:return f,code
        self.assertEqual(code,0);self.assertEqual(self.lib.hjd_info(f,19),0)
        if bind:self.assertEqual(self.lib.hjd_bind(f),0)
        return f
    def events(self,f):return [[self.lib.hjd_event(f,i,j) for j in range(4)] for i in range(self.lib.hjd_info(f,19))]
    def bind_diag(self,f):
        d=BindingDiagnostic();self.assertEqual(self.lib.hdb_diagnostics(self.lib.hjd_object(f,3),C.byref(d)),0);return d
    def session(self,data=None):
        lib=self.lib;data=self.canonical if data is None else data;f=self.fresh(len(data));t=self.transaction();self.assertEqual(lib.hjd_attach(f,t[0]),0);hms=lib.hjd_object(f,2)
        x=dict(f=f,hms=hms,data=data,prepared=None,wire_ready=False,wire_delivered=False,loader_ready=False,loaded=None,events=[],errors=[])
        def attest(_,life,tx,deadline):return 0 if (life,tx)==(777,1) else -1
        def prepare(_,reply,tx,deadline):
            r=reply.contents;x['prepared']=(r.lifetime,r.transfer,tx,C.string_at(r.data,r.length));x['wire_delivered']=False;return 0
        def poll(_,deadline,life,ticket,seq):
            if not x['wire_ready'] or x['wire_delivered']:return 0
            life[0],ticket[0],seq[0]=x['prepared'][:3];x['wire_delivered']=True;return 1
        def ack(_,ticket,seq,deadline):return 0 if (ticket,seq)==x['prepared'][1:3] else -1
        def abort(_):x['events'].append('wire_abort')
        wire_callbacks=ATTEST(attest),PREPARE(prepare),POLL(poll),ACK(ack),ABORT(abort);wire=WireOps(None,*wire_callbacks)
        self.assertEqual(lib.hms_attach_wire(hms,C.byref(wire),25000),0)
        scheduler_back=C.create_string_buffer(lib.hfs_size()+15);scheduler=(C.addressof(scheduler_back)+15)&~15;io=IO();self.assertEqual(lib.hjd_stop_io(f,C.byref(io)),0)
        pfs={0:0x31534650,4:0x10000,8:0,12:0,16:0,20:0,24:0,28:14};stage={}
        def read(_,off,deadline,out):out[0]=pfs[off];return 0
        def write(_,off,value,deadline):
            if off in [40,44]:stage[off]=value;pfs[24]|=1 if off==40 else 2
            else:pfs.update({8:1,16:stage[40],20:stage[44],24:0})
            return 0
        pfs_callbacks=READ(read),WRITE(write);self.assertEqual(lib.hfs_init(scheduler,lib.hfs_size(),hms,C.byref(io),25000,128,128,*pfs_callbacks,None),0);self.assertEqual(lib.hfs_bind(scheduler,25000),0)
        model=CsrModel();controller_back=C.create_string_buffer(lib.hsc_size()+15);controller=(C.addressof(controller_back)+15)&~15;canonical=C.create_string_buffer(data)
        def mread(_,off,deadline,out):out[0]=model.read(off);return 0
        def mwrite(_,off,value,deadline):model.write(off,value);return 0
        def begin(_,p,n,deadline):x['loaded']=C.string_at(p,n);x['events'].append('loader_begin');return 0
        def lpoll(_,deadline):return int(x['loader_ready'])
        def labort(_):x['events'].append(('loader_abort',[lib.hjd_info(f,k) for k in [0,1,2]]))
        cb=READ(mread),WRITE(mwrite),BEGIN(begin),LPOLL(lpoll),LABORT(labort);ops=SessionOps(None,*cb);buffer=lib.hjd_buffer(f,2);cap=lib.hjd_info(f,18)
        self.assertEqual(lib.hsc_init(controller,lib.hsc_size(),hms,scheduler,canonical,len(data),buffer,cap,9,1000000,C.byref(ops)),0);self.assertEqual(lib.hsc_bind(controller,25000),0)
        x.update(controller=controller,scheduler=scheduler,model=model,buffer=buffer)
        self.addCleanup(lambda:(x,wire_callbacks,wire,scheduler_back,io,pfs_callbacks,controller_back,canonical,cb,ops,t));return x
    def step(self,x):return self.lib.hsc_step(x['controller'],25000)
    def diag(self,x):
        d,u,b=SessionDiagnostic(),UploadDiagnostic(),ModeDiagnostic();self.assertEqual(self.lib.hsc_diagnostics(x['controller'],C.byref(d),C.byref(u),C.byref(b)),0);return d,u,b
    def command(self,x):
        self.assertEqual(self.lib.hsc_arm(x['controller'],25000),0);raw=f'loadSSB {len(x["data"])} \n'.encode();self.assertEqual(self.lib.hjd_receive(x['f'],raw,len(raw),0x1002),0);self.assertEqual(self.step(x),0)
    def retire(self,x):
        x['wire_ready']=True;self.assertEqual(self.lib.hjd_tx_done(x['f'],0x1002),0);self.assertEqual(self.step(x),1)
    def packet(self,x,raw,sr=0x1002):
        self.assertEqual(self.step(x),0);self.assertEqual(self.lib.hjd_receive(x['f'],raw,len(raw),sr),0);x['model'].packet(len(raw));return self.step(x)
    def ready(self,x):
        for i in range(0,len(x['data']),8192):self.assertEqual(self.packet(x,x['data'][i:i+8192]),0)
        self.assertEqual(x['loaded'],x['data']);self.assertEqual(self.diag(x)[0].phase,5);starts=self.lib.hjd_info(x['f'],21)
        self.assertEqual(self.step(x),0);self.assertEqual(self.lib.hjd_info(x['f'],21),starts)
        x['loader_ready']=True;self.assertEqual(self.step(x),3)
    def test_init_rejects_eighteen_cpu_dma_geometry_contracts_without_io(self):
        for defect in range(1,19):
            with self.subTest(defect=defect):
                f,code=self.fresh(defect=defect);self.assertLess(code,0);self.assertEqual(self.lib.hjd_info(f,19),0)
    def test_pristine_bind_reads_only_one_shared_engine_and_never_rebinds(self):
        f=self.fresh();d=self.bind_diag(f);self.assertEqual((d.phase,d.same_driver,d.rx_capacity,d.tx_capacity),(3,1,8192,512))
        events=self.events(f);self.assertEqual([e[0] for e in events],[1]*4);self.assertEqual({e[1] for e in events},{0,4,0x30,0x34})
        self.assertLess(self.lib.hjd_bind(f),0);self.assertEqual(self.events(f),events)
    def test_stale_ioc_rejects_without_ack_or_cache_and_failure_is_sticky(self):
        f=self.fresh(bind=False);self.lib.hjd_reg(f,0x34,0x1002);self.assertLess(self.lib.hjd_bind(f),0);before=self.events(f)
        self.assertEqual((self.bind_diag(f).phase,self.bind_diag(f).fault),(4,2));self.assertTrue(all(e[0]==1 for e in before))
        self.lib.hjd_reg(f,0x34,2);self.assertLess(self.lib.hjd_bind(f),0);self.assertEqual(self.events(f),before)
    def test_tx_partial_bind_failure_does_not_adopt_or_start_rx(self):
        f=self.fresh(bind=False);self.lib.hjd_reg(f,4,0);self.assertLess(self.lib.hjd_bind(f),0)
        self.assertEqual((self.bind_diag(f).phase,self.bind_diag(f).fault),(4,3));self.assertTrue(all(e[0]==1 for e in self.events(f)))
    def test_sdk_writes_exact_rx_capacity_and_tx_reply_length(self):
        x=self.session();self.command(x);events=self.events(x['f'])
        self.assertIn([2,0x48,0,0x100000],events);self.assertIn([2,0x58,0,8192],events);self.assertIn([2,0x18,0,0x104000],events);self.assertIn([2,0x28,0,4],events)
        self.assertEqual(x['prepared'][3],bytes.fromhex('10000000'));self.assertEqual(self.lib.hjd_info(x['f'],20),0)
    def test_rx_length_read_then_w1c_then_full_capacity_invalidation(self):
        x=self.session();self.command(x);e=self.events(x['f']);device=next(i for i,v in enumerate(e) if v[0]==3)
        length=next(i for i,v in enumerate(e) if i>device and v[:2]==[1,0x58]);ack=next(i for i,v in enumerate(e) if i>length and v==[2,0x34,0,0x1000]);invalidate=next(i for i,v in enumerate(e) if v[0]==5)
        self.assertLess(length,ack);self.assertLess(ack,invalidate);self.assertEqual(e[invalidate][2],8192)
        self.assertEqual(self.lib.hjd_get_reg(x['f'],0x34),2);self.assertEqual([v[2] for v in e if v[0]==4],[8192,512])
    def test_ioc_without_wire_does_not_start_bulk(self):
        x=self.session();self.command(x);self.assertEqual(self.lib.hjd_tx_done(x['f'],0x1002),0);self.assertEqual(self.step(x),0)
        self.assertEqual(self.diag(x)[0].phase,3);self.assertEqual(self.lib.hjd_info(x['f'],21),1);x['wire_ready']=True;self.assertEqual(self.step(x),1)
    def test_wire_without_ioc_does_not_start_bulk(self):
        x=self.session();self.command(x);x['wire_ready']=True;self.assertEqual(self.step(x),0);self.assertEqual(self.diag(x)[0].phase,3)
        self.assertEqual(self.lib.hjd_info(x['f'],21),1);self.assertEqual(self.lib.hjd_tx_done(x['f'],0x1002),0);self.assertEqual(self.step(x),1)
    def test_rx_idle_without_ioc_keeps_cache_and_parser_unconsumed(self):
        x=self.session();self.assertEqual(self.lib.hsc_arm(x['controller'],25000),0);raw=b'loadSSB 4032\n';self.assertEqual(self.lib.hjd_receive(x['f'],raw,len(raw),2),0)
        self.assertEqual(self.step(x),0);self.assertFalse(any(e[0]==5 for e in self.events(x['f'])));self.assertIsNone(x['prepared'])
        self.lib.hjd_reg(x['f'],0x34,0x1002);self.assertEqual(self.step(x),0);self.assertEqual(x['prepared'][3],bytes.fromhex('10000000'))
    def test_canonical_same_sdk_engine_until_loader_and_next_command(self):
        x=self.session();self.command(x);self.retire(x);self.ready(x);self.assertEqual(C.string_at(x['buffer'],len(x['data'])),x['data'])
        self.assertEqual(self.lib.hsc_arm(x['controller'],25000),0);x['wire_ready']=False;raw=b'readReg 0x00000006\n';self.assertEqual(self.lib.hjd_receive(x['f'],raw,len(raw),0x1002),0);self.assertEqual(self.step(x),0);self.assertEqual(x['prepared'][3],bytes.fromhex('0600feca'));self.retire(x)
        self.assertEqual([self.lib.hjd_info(x['f'],k) for k in [4,7,8,9]],[2,3,3,2]);self.assertEqual(self.lib.hjd_info(x['f'],20),0)
        if self.explicit:atomic_json(self.root/'SESSION_DMA_QA.json',dict(status='PASS_HSC_REAL_BACKEND_SDK_REGISTER_CACHE_MODELS',source_sha256=hashlib.sha256(x['data']).hexdigest(),received_sha256=hashlib.sha256(C.string_at(x['buffer'],len(x['data']))).hexdigest(),events=self.events(x['f']),same_driver=self.bind_diag(x['f']).same_driver,wire_csr_loader_cache_memory_are_models=True,physical_mmio_executed=False,concurrent_rtl=False))
    def test_multipart_uses_8192_capacity_for_every_receive_and_actual_lengths(self):
        data=bytes((i*71+i//256)&255 for i in range(16400));x=self.session(data);self.command(x);self.retire(x);self.ready(x)
        self.assertEqual(C.string_at(x['buffer'],len(data)),data);e=self.events(x['f']);self.assertEqual([v[3] for v in e if v[:2]==[2,0x58]],[8192]*4)
        self.assertEqual([v[2] for v in e if v[0]==3 and v[1]==0x100000][1:],[8192,8192,16]);self.assertEqual(self.diag(x)[0].bulk_packets,3)
    def test_error_after_prefix_uses_same_register_stop_and_retains_buffer(self):
        data=bytes((i*71+i//256)&255 for i in range(16400));x=self.session(data);self.command(x);self.retire(x);self.assertEqual(self.packet(x,data[:8192]),0)
        self.assertLess(self.packet(x,data[8192:16384],0x4020),0);self.assertEqual(C.string_at(x['buffer'],len(data)),data[:8192]+b'\xa5'*(len(data)-8192));self.assertIsNone(x['loaded'])
        for _ in range(3):self.lib.hsc_poll_stop(x['controller'],25000)
        d,g,q=SchedulerDiagnostic(),GuardDiagnostic(),StopDiagnostic();self.assertEqual(self.lib.hfs_diagnostics(x['scheduler'],C.byref(d),C.byref(g),C.byref(q)),0)
        self.assertEqual((q.phase,q.isolated,q.stop_calls),(3,1,1));self.assertNotEqual(q.errors_seen,0);self.assertIn(('loader_abort',[5,6,4]),x['events'])
        self.assertEqual([e[3] for e in self.events(x['f']) if e[0]==2 and e[1] in [0,0x30]][-2:],[0x10000,0x20000]);before=self.events(x['f']);self.assertLess(self.lib.hsc_arm(x['controller'],25000),0);self.assertEqual(self.events(x['f']),before)
