"""One RX owner routes completed HRE/ASCII bytes; all device hooks are fakes."""
from pathlib import Path
import ctypes as C,os,unittest
from helix_isac.storage import PROJECT,load,checked,atomic_json,descriptor
import test_dma_rx_owner as rxchecks


class Reply(C.Structure):
    _fields_=[('data',C.c_void_p),('length',C.c_size_t),('lifetime',C.c_uint64),('transfer',C.c_uint64),('control_sequence',C.c_uint64),('kind',C.c_uint32)]


class PsRxDispatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        accepted=load(PROJECT/'results/ps_rx_dispatch_validation_001/ACCEPTED_NATIVE.json') if 'HELIX_PS_RX_DISPATCH_TEST_ROOT' not in os.environ else None
        cls.root=Path(os.environ['HELIX_PS_RX_DISPATCH_TEST_ROOT']) if accepted is None else Path(checked(accepted['receipt'])).parent
        old=os.environ.get('HELIX_DMA_RX_TEST_ROOT');os.environ['HELIX_DMA_RX_TEST_ROOT']=str(cls.root)
        try:rxchecks.NativeDmaRxOwnerTests.setUpClass.__func__(cls)
        finally:
            if old is None:os.environ.pop('HELIX_DMA_RX_TEST_ROOT')
            else:os.environ['HELIX_DMA_RX_TEST_ROOT']=old
        lib=cls.lib;lib.hpr_host_size.restype=C.c_size_t
        for name in ['hpr_host_dispatch','hpr_host_output']:
            getattr(lib,name).argtypes=[C.c_void_p];getattr(lib,name).restype=C.c_void_p
        lib.hpr_host_init.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,C.c_int]
        lib.hpr_host_mode.argtypes=[C.c_void_p,C.c_uint32]
        lib.hpr_host_info.argtypes=[C.c_void_p,C.c_uint32];lib.hpr_host_info.restype=C.c_uint64
        for name in ['hpr_arm','hpr_step','hpr_stop']:getattr(lib,name).argtypes=[C.c_void_p]
        lib.hpr_take.argtypes=[C.c_void_p,C.POINTER(Reply)]
        lib.hpr_finish.argtypes=[C.c_void_p,C.POINTER(Reply),C.c_int]
        lib.hct_diagnostics.argtypes=[C.c_void_p,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32),C.POINTER(C.c_uint64)]
        binding=load(cls.root/'NATIVE_INPUT.json')
        cls.ascii19=checked(binding['ascii19']).read_bytes();cls.ascii127=checked(binding['ascii127']).read_bytes()

    def fixture(self,**kwargs):return rxchecks.NativeDmaRxOwnerTests.fixture(self,**kwargs)
    def trace(self,f):return rxchecks.NativeDmaRxOwnerTests.trace(self,f)
    def transaction(self):return rxchecks.NativeDmaRxOwnerTests.transaction(self)

    def fresh(self,alias=0):
        hct,position,errors,hre,hrt,total=self.transaction()
        f,rx,buf=self.fixture(max_packet=127)
        backing=C.create_string_buffer(self.lib.hpr_host_size());self.addCleanup(lambda:backing)
        self.assertEqual(self.lib.hpr_host_init(backing,rx,hct,alias),-1 if alias else 0)
        d=self.lib.hpr_host_dispatch(backing);out=self.lib.hpr_host_output(backing);C.memset(out,0xa5,128)
        return backing,d,out,f,rx,buf,hct,position,errors,hre,hrt,total

    def info(self,state,field):return self.lib.hpr_host_info(state,field)

    def deliver(self,x,payload,actual=None,flags=5):
        a,d,out,f,rx,buf,*_=x
        self.assertEqual(self.lib.hpr_arm(d),0);C.memset(buf,0xa5,512);C.memmove(buf,bytes(payload),len(payload))
        self.lib.hdma_completion(f,flags,len(payload) if actual is None else actual,0x1002)
        return self.lib.hpr_step(d)

    def reply(self,x,kind,length,transfer,sequence):
        a,d,out,f,rx,buf,*_=x;v=Reply();self.assertEqual(self.lib.hpr_take(d,C.byref(v)),0)
        self.assertEqual((v.data,v.kind,v.length,v.lifetime,v.transfer,v.control_sequence),(out,kind,length,777,transfer,sequence))
        self.assertEqual(self.lib.hdma_info(f,0),1)  # RX released, reply still leased
        return v

    def finish(self,x,v):self.assertEqual(self.lib.hpr_finish(x[1],C.byref(v),1),0)

    def faulted(self,x):
        a,d,out,f,rx,*_=x;trace=self.trace(f);completed=self.info(a,10)
        self.assertEqual(self.info(a,0),5);self.assertEqual(self.lib.hdma_info(f,0),5)
        self.assertLess(self.lib.hpr_arm(d),0);self.assertLess(self.lib.hpr_step(d),0)
        self.assertEqual(self.trace(f),trace);self.assertEqual(self.info(a,10),completed)

    def test_mixed_frames_share_one_owner_and_hre_sequence_stays_independent(self):
        x=self.fresh();a,d,out,f,rx,buf,hct,pos,errors,hre,hrt,total=x
        rows=[]
        def observed(payload,v=None):
            rows.append(dict(input_hex=payload.hex(),actual_length=self.lib.hdma_info(f,2),rx_transfer=self.lib.hdma_info(f,3),
                reply_hex=C.string_at(v.data,v.length).hex() if v else '',reply_kind=v.kind if v else 0,
                reply_control_sequence=v.control_sequence if v else 0,callback_observed_rx_state=self.info(a,6),backend_position=pos[0]))
        self.assertEqual(self.deliver(x,self.ascii19),1);v=self.reply(x,1,4,1,0)
        self.assertEqual(C.string_at(v.data,v.length),bytes.fromhex('0600feca'));self.assertEqual(pos[0],26);observed(self.ascii19,v);self.finish(x,v)
        self.assertEqual(self.deliver(x,hre),1);v=self.reply(x,2,96,2,1)
        self.assertEqual(C.string_at(v.data,96),hrt);self.assertEqual(pos[0],total);observed(hre,v);self.finish(x,v)
        self.assertEqual(self.deliver(x,self.ascii127),1);v=self.reply(x,1,4,3,0);observed(self.ascii127,v);self.finish(x,v)
        self.assertEqual(self.deliver(x,b'writeReg 0x4 7\n'),0);self.assertEqual((self.info(a,0),self.info(a,4)),(1,1));observed(b'writeReg 0x4 7\n')
        padded=self.ascii19+b' '*(96-len(self.ascii19))
        self.assertEqual(self.deliver(x,padded),1);v=self.reply(x,1,4,5,0);observed(padded,v);self.finish(x,v)
        self.assertEqual([self.info(a,k) for k in [7,8,9,10,11]],[4,1,1,4,0]);self.assertFalse(errors)
        self.assertEqual(self.info(a,6),4)  # callback sees HDRX_LEASED
        if target:=os.environ.get('HELIX_PS_RX_DISPATCH_RECORD_ROOT'):
            atomic_json(Path(target)/'MIXED_RX_QA.json',dict(status='PASS_SINGLE_OWNER_MIXED_FIVE_TRANSFERS',binary=load(self.root/'NATIVE_INPUT.json')['binary'],
                executed_tests=descriptor(Path(__file__)),control_replay=self.control_replay,rows=rows,final_counters=[self.info(a,k) for k in [7,8,9,10,11]],
                rx_trace=self.trace(f),same_rx_owner=True,mac_completion_is_constructed=True,physical_dma_cache_mmio_executed=False,hardware_accessed=False))

    def test_pending_capacity_is_not_a_packet_or_permission_to_run_c(self):
        x=self.fresh();a,d,out,f,rx,buf,*_=x;self.assertEqual(self.lib.hpr_arm(d),0)
        C.memmove(buf,self.ascii19,len(self.ascii19));self.lib.hdma_completion(f,0,512,0)
        self.assertEqual(self.lib.hpr_step(d),0);self.assertEqual(self.info(a,2),0)
        self.lib.hdma_completion(f,5,19,0x1002);self.assertEqual(self.lib.hpr_step(d),1)
        self.assertEqual((self.info(a,5),self.info(a,6)),(19,4));self.finish(x,self.reply(x,1,4,1,0))
        self.assertEqual(self.trace(f),[1,2,3,3,4])

    def test_short_ascii_cannot_read_a_valid_residual_tail(self):
        x=self.fresh();self.assertLess(self.deliver(x,self.ascii19,actual=7),0)
        self.assertEqual(self.info(x[0],2),0);self.assertEqual(x[7][0],26)
        self.assertEqual(C.string_at(x[2],128),b'\xa5'*128);self.faulted(x)

    def test_short_hre_with_valid_residual_byte_is_not_ascii_fallback(self):
        x=self.fresh();self.assertLess(self.deliver(x,x[9],actual=95),0)
        self.assertEqual((self.info(x[0],2),self.info(x[0],9)),(0,0));self.assertEqual(x[7][0],26)
        self.assertEqual(C.string_at(x[2],128),b'\xa5'*128);self.faulted(x)

    def test_malformed_magic_version_binary_or_length_never_dispatches_a_command(self):
        for variant in ['version','binary_magic','long','embedded_nul','unknown']:
            with self.subTest(variant=variant):
                x=self.fresh();payload=bytearray(x[9])
                if variant=='version':payload[4]=2
                elif variant=='binary_magic':payload[0]=0x80
                elif variant=='long':payload+=b'x'
                elif variant=='embedded_nul':payload=bytearray(b'readReg\0 6')
                else:payload=bytearray(b'notACommand 6')
                self.assertLess(self.deliver(x,payload),0);self.assertEqual(self.info(x[0],2),0);self.assertEqual(x[7][0],26);self.faulted(x)

    def test_wrong_reply_identity_never_retires_pending_hre(self):
        for field in ['data','length','lifetime','transfer','control_sequence','kind']:
            with self.subTest(field=field):
                x=self.fresh();self.assertEqual(self.deliver(x,x[9]),1);v=self.reply(x,2,96,1,1)
                setattr(v,field,getattr(v,field)+1)
                self.assertLess(self.lib.hpr_finish(x[1],C.byref(v),1),0)
                self.assertEqual((self.info(x[0],10),self.info(x[0],11)),(0,1));self.faulted(x)

    def test_stop_inflight_or_pending_hre_is_sticky_and_fails_pending_once(self):
        for pending in [False,True]:
            with self.subTest(pending=pending):
                x=self.fresh();a,d,out,f,rx,*_=x
                if pending:self.assertEqual(self.deliver(x,x[9]),1);v=self.reply(x,2,96,1,1)
                else:self.assertEqual(self.lib.hpr_arm(d),0)
                before=self.trace(f);self.assertLess(self.lib.hpr_stop(d),0);self.assertLess(self.lib.hpr_stop(d),0)
                self.assertEqual(self.trace(f),before);self.assertEqual(self.info(a,11),int(pending));self.assertEqual(self.info(a,10),0)
                if pending:self.assertLess(self.lib.hpr_finish(d,C.byref(v),1),0)
                self.faulted(x)

    def test_callback_cancel_reentry_bad_reply_and_handler_failure_do_not_publish(self):
        for mode in [1,2,3,4]:
            with self.subTest(mode=mode):
                x=self.fresh();self.lib.hpr_host_mode(x[0],mode)
                self.assertLess(self.deliver(x,self.ascii19),0)
                self.assertEqual(C.string_at(x[2],128),b'\xa5'*128)
                self.assertEqual(self.info(x[0],3),int(mode>=3));self.assertEqual(self.info(x[0],10),0);self.faulted(x)

    def test_reply_alias_rejected_and_no_reply_whitespace_does_not_call_handlers(self):
        x=self.fresh(alias=1);self.assertEqual(self.info(x[0],0),0);self.assertEqual(self.info(x[0],2),0)
        x=self.fresh();self.assertEqual(self.deliver(x,b' \t,\r\n'),0)
        self.assertEqual([self.info(x[0],k) for k in [0,2,7,8]],[1,0,1,1])

    def test_dma_error_or_invalid_actual_length_is_rejected_before_consumer(self):
        for flags,n in [(7,19),(1,19),(13,19),(5,0),(5,128)]:
            with self.subTest(flags=flags,length=n):
                x=self.fresh();self.assertLess(self.deliver(x,self.ascii19,actual=n,flags=flags),0)
                self.assertEqual(self.info(x[0],2),0);self.assertEqual(x[7][0],26)
                self.assertEqual(self.lib.hdma_info(x[3],6),0);self.faulted(x)

    def test_reply_owned_buffer_cannot_be_rearmed_or_reset_before_completion(self):
        x=self.fresh();self.assertEqual(self.deliver(x,self.ascii19),1);v=self.reply(x,1,4,1,0)
        before=self.trace(x[3]);payload=C.string_at(v.data,v.length)
        self.assertLess(self.lib.hpr_arm(x[1]),0);self.assertLess(self.lib.hpr_host_init(x[0],x[4],x[6],0),0)
        self.assertLess(self.lib.hpr_finish(x[1],C.byref(v),1),0)
        self.assertEqual(self.trace(x[3]),before);self.assertEqual(C.string_at(v.data,v.length),payload)
        self.assertEqual(self.info(x[0],10),0);self.faulted(x)

    def test_failed_control_reply_completion_fails_once_without_success_credit(self):
        x=self.fresh();self.assertEqual(self.deliver(x,x[9]),1);v=self.reply(x,2,96,1,1)
        self.assertLess(self.lib.hpr_finish(x[1],C.byref(v),0),0)
        self.assertLess(self.lib.hpr_finish(x[1],C.byref(v),1),0)
        self.assertEqual((self.info(x[0],10),self.info(x[0],11)),(0,1));self.faulted(x)
