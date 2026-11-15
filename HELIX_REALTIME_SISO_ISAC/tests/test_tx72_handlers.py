"""Real extracted TX handlers in the same SDK library; I/O stays in callbacks."""
import ctypes as C
import os, unittest
from pathlib import Path
from helix_isac.storage import PROJECT, load, checked
import test_dma0_binding as dma0checks

READ=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint64,C.POINTER(C.c_uint32))
WRITE=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint64,C.c_uint32)
DELAY=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint32)
SM=0xb000a000

class Tx72HandlerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        value=os.environ.get('HELIX_TX72_BINDING_TEST_ROOT')
        path=Path(value) if value else Path(checked(load(PROJECT/'results/tx72_sdk_validation_001/ACCEPTED_NATIVE.json')['input'])).parent
        cls.native_root=path
        cls.original=os.environ.get('HELIX_DMA0_BINDING_TEST_ROOT')
        os.environ['HELIX_DMA0_BINDING_TEST_ROOT']=str(path)
        dma0checks.Dma0BindingTests.setUpClass();cls.lib=dma0checks.Dma0BindingTests.lib
        cls.lib.hjt_configure.argtypes=[READ,WRITE,DELAY,C.c_void_p]
        cls.lib.hjt_ascii.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32)]
        cls.lib.hjt_attach.argtypes=[C.c_void_p,C.c_void_p]
        cls.lib.hjt_info.argtypes=[C.c_uint32];cls.lib.hjt_info.restype=C.c_uint64
        cls.lib.hjt_event.argtypes=[C.c_uint32,C.c_uint32];cls.lib.hjt_event.restype=C.c_uint64
    @classmethod
    def tearDownClass(cls):
        if cls.original is None:os.environ.pop('HELIX_DMA0_BINDING_TEST_ROOT',None)
        else:os.environ['HELIX_DMA0_BINDING_TEST_ROOT']=cls.original
    def setUp(self):
        self.registers={SM+4*i:0 for i in range(7)};self.calls=[];self.fail_write=None;self.fail_delay=False;self.reenter=False
        def read(_,address,out):
            self.calls.append(('read',address))
            if address not in self.registers:return -1
            out[0]=self.registers[address];return 0
        def write(_,address,value):
            self.calls.append(('write',address,value))
            if self.reenter:
                self.reenter=False;self.nested=self.call(b'readReg 0xb000a010\n')
            if address not in self.registers or address==self.fail_write:return -1
            self.registers[address]=value;return 0
        def delay(_,value):self.calls.append(('delay',value));return -1 if self.fail_delay else 0
        self.callbacks=READ(read),WRITE(write),DELAY(delay)
        self.assertEqual(self.lib.hjt_configure(*self.callbacks,None),0)
        self.helper=dma0checks.Dma0BindingTests('runTest');self.helper.lib=self.lib
        self.f=self.helper.fresh();self.addCleanup(self.helper.doCleanups)
    def call(self,raw):
        value=C.c_uint32(0xdeadbeef);reply=C.c_uint32(0x76543210)
        result=self.lib.hjt_ascii(self.f,raw,len(raw),C.byref(value),C.byref(reply))
        return result,value.value,reply.value
    def events(self):return [[self.lib.hjt_event(i,j) for j in range(3)] for i in range(self.lib.hjt_info(8))]
    def test_read_is_actual_callback_value_and_one_staged_reply(self):
        self.registers[SM+16]=12180
        self.assertEqual(self.call(b'readReg 0xb000a010\n'),(0,12180,1))
        self.assertEqual(self.events(),[[1,SM+16,12180],[3,0,12180]])
    def test_write_preserves_all_32_bits_and_has_no_reply(self):
        self.assertEqual(self.call(b'writeReg 0xb000a010 4294967295\n'),(0,0,0))
        self.assertEqual(self.registers[SM+16],0xffffffff)
        self.assertEqual(self.events(),[[2,SM+16,0xffffffff]])
    def test_trigger_uses_real_ack_clear_delay_size_start_order(self):
        self.assertEqual(self.call(b'triggerTX 194880\n'),(0,16,1))
        self.assertEqual(self.events(),[[3,0,16],[2,SM,0],[4,0,1],[2,SM+24,24360],[2,SM,1<<30]])
    def test_invalid_commands_have_no_callbacks_or_output_mutation(self):
        for raw in [b'triggerTX 0\n',b'triggerTX 7\n',b'triggerTX -1\n',b'readReg 0xb000a001\n',b'unknown\n',b'readReg 1\0\n',b'loadSSB 4032\n']:
            with self.subTest(raw=raw):self.assertEqual(self.call(raw),(-1,0xdeadbeef,0x76543210))
        self.assertEqual(self.calls,[]);self.assertEqual(self.lib.hjt_info(3),0)
    def test_io_failure_discards_staged_ack_and_prevents_later_writes(self):
        self.fail_write=SM+24
        self.assertEqual(self.call(b'triggerTX 194880\n'),(-1,0xdeadbeef,0x76543210))
        self.assertEqual(self.calls,[('write',SM,0),('delay',1),('write',SM+24,24360)])
        before=list(self.calls);self.assertLess(self.call(b'readReg 0xb000a010\n')[0],0)
        self.assertEqual(self.calls,before);self.assertEqual(self.lib.hjt_info(2),1)
    def test_delay_failure_blocks_size_and_start_writes(self):
        self.fail_delay=True;self.assertLess(self.call(b'triggerTX 97440\n')[0],0)
        self.assertEqual(self.calls,[('write',SM,0),('delay',1)])
    def test_read_failure_returns_no_ack_or_successful_value(self):
        self.assertEqual(self.call(b'readReg 0xb000b000\n'),(-1,0xdeadbeef,0x76543210))
        self.assertEqual(self.lib.hjt_info(7),0)
    def test_callback_reentry_poison_is_sticky_and_has_no_reply(self):
        self.reenter=True;self.assertLess(self.call(b'writeReg 0xb000a010 12180\n')[0],0)
        self.assertEqual(self.nested,(-1,0xdeadbeef,0x76543210));self.assertEqual(self.lib.hjt_info(2),1)
    def test_callback_rebind_is_refused_during_active_sdk_lifetime(self):
        self.assertLess(self.lib.hjt_configure(*self.callbacks,None),0)
        self.assertEqual(self.lib.hjd_info(self.f,20),0)
    def test_full_control_trace_budget_preserves_more_than_128_entries(self):
        self.assertEqual(self.lib.hjt_info(9),4096)
        self.registers[SM+16]=12180
        for _ in range(1024):self.assertEqual(self.call(b'readReg 0xb000a010\n'),(0,12180,1))
        for _ in range(73):self.assertEqual(self.call(b'writeReg 0xb000a014 8\n'),(0,0,0))
        self.assertEqual(self.lib.hjt_info(8),2121)
        self.assertEqual(self.lib.hjt_info(2),0);self.assertEqual(self.lib.hjt_info(10),0)
        self.assertEqual(self.events()[0],[1,SM+16,12180]);self.assertEqual(self.events()[-1],[2,SM+20,8])
    def test_trace_pressure_refuses_whole_read_before_any_callback(self):
        capacity=self.lib.hjt_info(9)
        for _ in range(capacity-1):self.assertEqual(self.call(b'writeReg 0xb000a014 8\n'),(0,0,0))
        before=list(self.calls)
        self.assertEqual(self.call(b'readReg 0xb000a010\n'),(-1,0xdeadbeef,0x76543210))
        self.assertEqual(self.calls,before);self.assertEqual(self.lib.hjt_info(8),capacity-1)
        self.assertEqual(self.lib.hjt_info(2),1);self.assertEqual(self.lib.hjt_info(10),1)
        self.assertEqual(self.call(b'writeReg 0xb000a014 8\n'),(-1,0xdeadbeef,0x76543210))
        self.assertEqual(self.calls,before)
    def test_device_trace_budget_preserves_prefix_and_reports_capacity_overflow(self):
        review=load(checked(load(self.native_root/'NATIVE_INPUT.json')['fixture_trace_review']))
        self.assertTrue(review['exact_restoration_verified']);self.assertTrue(review['default_fixture_unchanged'])
        self.assertEqual(checked(review['original']).read_bytes(),(PROJECT/'tests/native/dma0_binding_host.c').read_bytes())
        checked(review['derived']);checked(review['diff'])
        self.lib.hjd_event_capacity.argtypes=[];self.lib.hjd_event_capacity.restype=C.c_uint32
        capacity=self.lib.hjd_event_capacity();self.assertEqual(capacity,65536)
        # Host cache callback records only; no physical cache instruction.
        self.lib.Xil_DCacheFlushRange.argtypes=[C.c_ssize_t,C.c_ssize_t];self.lib.Xil_DCacheFlushRange.restype=None
        first=[self.lib.hjd_event(self.f,0,i)for i in range(4)]
        used=self.lib.hjd_info(self.f,19)
        for _ in range(capacity-used):self.lib.Xil_DCacheFlushRange(0x100000,64)
        self.assertEqual(self.lib.hjd_info(self.f,19),capacity);self.assertEqual(self.lib.hjd_info(self.f,20),0)
        self.lib.Xil_DCacheFlushRange(0x100000,64)
        self.assertEqual(self.lib.hjd_info(self.f,19),capacity);self.assertEqual(self.lib.hjd_info(self.f,20),1)
        self.assertEqual([self.lib.hjd_event(self.f,0,i)for i in range(4)],first)

if __name__=='__main__':unittest.main()
