"""Actual C owner and parser with explicit fake DMA/cache hooks, never board I/O."""
import ctypes as C
import os
import unittest
from pathlib import Path
from helix_isac.storage import PROJECT, load, checked
from axi_mailbox_checks import READ, WRITE
import register_rpc_checks as rpc


class View(C.Structure):
    _fields_ = [('data', C.c_void_p), ('length', C.c_size_t), ('lifetime', C.c_uint64), ('transfer', C.c_uint64)]


class NativeDmaRxOwnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(os.environ.get('HELIX_DMA_RX_TEST_ROOT', PROJECT/'results/dma_rx_owner_003'))
        binding = load(root/'NATIVE_INPUT.json')
        for pin in binding['compile_inputs']:
            checked(pin)
        cls.control_replay=binding['control_replay']
        cls.lib = lib = C.CDLL(str(checked(binding['binary'])))
        lib.hdma_fixture_size.restype = C.c_size_t
        lib.hdma_fixture_init.argtypes = [C.c_void_p, C.c_size_t, C.c_size_t, C.c_size_t, C.c_uint64]
        for n in ['hdma_owner', 'hdma_buffer']:
            getattr(lib, n).argtypes = [C.c_void_p];getattr(lib, n).restype = C.c_void_p
        for n in ['hdma_completion']:
            getattr(lib, n).argtypes = [C.c_void_p, C.c_uint32, C.c_uint32, C.c_uint32]
        lib.hdma_fail.argtypes = [C.c_void_p, C.c_uint32, C.c_uint32]
        for n in ['hdma_info', 'hdma_trace']:
            getattr(lib, n).argtypes = [C.c_void_p, C.c_uint32];getattr(lib, n).restype = C.c_uint32
        for n in ['hdrx_start', 'hdrx_poll', 'hdrx_abort']:
            getattr(lib, n).argtypes = [C.c_void_p]
        for n in ['hdrx_take', 'hdrx_release']:
            getattr(lib, n).argtypes = [C.c_void_p, C.POINTER(View)]
        lib.hdrx_control.argtypes = [C.c_void_p, C.c_void_p, C.c_void_p, C.c_size_t, C.POINTER(C.c_uint64)]
        for n in ['hct_size', 'hrc_service_size', 'hrd_size', 'axm_backend_size']:
            getattr(lib, n).restype = C.c_size_t
        lib.axm_init.argtypes = [C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,C.c_uint32,rpc.NOW,READ,WRITE,C.c_void_p]
        lib.axm_bind.argtypes = [C.c_void_p, C.c_uint64]
        lib.hct_init.argtypes = [C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,
                                C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint32,C.c_uint16,C.c_uint16]

    def fixture(self, bias=0, capacity=512, max_packet=512, address=0x100000, valid=True):
        storage=C.create_string_buffer(self.lib.hdma_fixture_size()+63)
        pointer=(C.addressof(storage)+63)&~63
        self.addCleanup(lambda: storage)  # keep aligned backing allocation alive
        code=self.lib.hdma_fixture_init(pointer,bias,capacity,max_packet,address)
        self.assertEqual(code==0,valid)
        return pointer,self.lib.hdma_owner(pointer),self.lib.hdma_buffer(pointer)

    def trace(self, f):
        return [v for i in range(256) if (v:=self.lib.hdma_trace(f,i))]

    def ready(self, f, s, actual=96):
        self.assertEqual(self.lib.hdrx_start(s),0)
        self.lib.hdma_completion(f,5,actual,0x1002)
        self.assertEqual(self.lib.hdrx_poll(s),1)

    def poisoned(self, f, s):
        self.assertEqual(self.lib.hdma_info(f,0),5)
        before=self.trace(f)
        self.assertLess(self.lib.hdrx_start(s),0)
        self.assertLess(self.lib.hdrx_poll(s),0)
        self.assertEqual(self.trace(f),before)

    def test_alignment_capacity_and_bus_window_reject_before_hooks(self):
        for kwargs in [dict(bias=1),dict(capacity=511),dict(max_packet=513),dict(max_packet=0),
                       dict(address=0x100008),dict(address=0x1fffc0),dict(address=0x100000000),dict(capacity=0)]:
            with self.subTest(kwargs=kwargs):
                f,_,_=self.fixture(**kwargs,valid=False);self.assertEqual(self.trace(f),[])

    def test_pending_capacity_is_ignored_then_exact_length_and_full_cache_range(self):
        f,s,b=self.fixture();self.assertEqual(self.lib.hdrx_start(s),0)
        self.lib.hdma_completion(f,0,512,0);self.assertEqual(self.lib.hdrx_poll(s),0)
        self.assertEqual(self.lib.hdma_info(f,2),0)
        self.lib.hdma_completion(f,5,95,0x1002);self.assertEqual(self.lib.hdrx_poll(s),1)
        self.assertEqual(self.trace(f),[1,2,3,3,4])
        self.assertEqual([self.lib.hdma_info(f,i) for i in [5,6]],[512,512])
        view=View();self.assertEqual(self.lib.hdrx_take(s,C.byref(view)),0)
        self.assertEqual((view.data,view.length,view.lifetime,view.transfer),(b,95,777,1))
        self.assertEqual(self.lib.hdrx_release(s,C.byref(view)),0)
        self.assertEqual(self.lib.hdrx_start(s),0);self.assertEqual(self.lib.hdma_info(f,3),2)

    def test_error_priority_invalid_lengths_and_incomplete_ioc_never_expose_buffer(self):
        for flags,length in [(7,96),(1,96),(13,96),(5,0),(5,513),(5,97)]:
            with self.subTest(flags=flags,length=length):
                f,s,_=self.fixture(max_packet=96);self.assertEqual(self.lib.hdrx_start(s),0)
                self.lib.hdma_completion(f,flags,length,0xfeed)
                self.assertLess(self.lib.hdrx_poll(s),0);self.assertEqual(self.lib.hdma_info(f,6),0)
                self.assertEqual(self.lib.hdma_info(f,4),0xfeed);self.poisoned(f,s)

    def test_hook_failures_and_cancel_keep_fault_sticky_without_new_io(self):
        for stage in range(1,5):
            for cancel in [False,True]:
                with self.subTest(stage=stage,cancel=cancel):
                    f,s,_=self.fixture();self.lib.hdma_fail(f,0 if cancel else stage,stage if cancel else 0)
                    code=self.lib.hdrx_start(s)
                    if stage>2:
                        self.assertEqual(code,0);self.lib.hdma_completion(f,5,96,0x1002);code=self.lib.hdrx_poll(s)
                    self.assertLess(code,0);self.assertEqual(self.trace(f),list(range(1,stage+1)));self.poisoned(f,s)

    def test_lease_wrong_identity_or_reuse_never_rearms_dma(self):
        for field in ['data','length','lifetime','transfer']:
            with self.subTest(field=field):
                f,s,_=self.fixture();self.ready(f,s);view=View();self.assertEqual(self.lib.hdrx_take(s,C.byref(view)),0)
                setattr(view,field,getattr(view,field)+1)
                self.assertLess(self.lib.hdrx_release(s,C.byref(view)),0);self.poisoned(f,s)
                self.assertLess(self.lib.hdma_fixture_init(f,0,512,512,0x100000),0)
        f,s,_=self.fixture();self.ready(f,s);view=View();self.assertEqual(self.lib.hdrx_take(s,C.byref(view)),0)
        self.assertLess(self.lib.hdrx_start(s),0);self.poisoned(f,s)

    def test_early_take_and_second_start_preserve_uncertain_ownership(self):
        for operation in ['hdrx_take','hdrx_start']:
            f,s,_=self.fixture();self.assertEqual(self.lib.hdrx_start(s),0);view=View()
            code=getattr(self.lib,operation)(s,C.byref(view)) if operation=='hdrx_take' else self.lib.hdrx_start(s)
            self.assertLess(code,0);self.assertEqual(self.trace(f),[1,2]);self.poisoned(f,s)

    def transaction(self):
        # Frozen mailbox responses drive actual C parser/backend code. No RTL,
        # AXI hardware, or new network transaction is executed by this replay.
        q=load(checked(self.control_replay))
        first=next(t for t in q['transactions'] if (t['case'],t['job'])==(0,1))
        tape=[r for r in q['bridges'][0]['requests'] if r['kind'] in [1,2] and r['sequence']<=first['backend_ps_last']]
        position=[0];cycles=[0];errors=[]
        def take(kind,offset,value=0):
            r=tape[position[0]];position[0]+=1
            assert (r['kind'],r['offset'])==(kind,offset)
            if kind==2:assert r['value']==value
            checked(r['request']);checked(r['reply']);cycles[0]=r['cycles'];return r
        def read(_,offset,deadline,data,response):
            try:r=take(1,offset);data[0]=r['data'];response[0]=r['response'];return 0
            except BaseException as e:errors.append(repr(e));return -1
        def write(_,offset,value,deadline,response):
            try:r=take(2,offset,value);response[0]=r['response'];return 0
            except BaseException as e:errors.append(repr(e));return -1
        now=rpc.NOW(lambda _:cycles[0]//100);rd=READ(read);wr=WRITE(write)
        lib=self.lib
        backend=C.create_string_buffer(lib.axm_backend_size());service=C.create_string_buffer(lib.hrc_service_size())
        dispatch=C.create_string_buffer(lib.hrd_size());state=C.create_string_buffer(lib.hct_size())
        self.addCleanup(lambda:(now,rd,wr,backend,service,dispatch,state))
        self.assertEqual(lib.axm_init(backend,len(backend),100,128,128,now,rd,wr,None),0)
        self.assertEqual(lib.axm_bind(backend,25000),0)
        self.assertEqual(lib.hct_init(state,len(state),backend,service,len(service),dispatch,len(dispatch),100,202,1,0xc0000201,42000,10000),0)
        self.assertEqual(position[0],26)
        return state,position,errors,checked(first['envelope']).read_bytes(),checked(first['packed']).read_bytes(),len(tape)

    def test_real_hct_parser_receives_actual96_not_capacity512(self):
        state,position,errors,envelope,expected,total=self.transaction()
        f,s,b=self.fixture();self.ready(f,s);C.memmove(b,envelope,len(envelope))
        output=C.create_string_buffer(96);seq=C.c_uint64()
        self.assertEqual(self.lib.hdrx_control(s,state,output,96,C.byref(seq)),96)
        self.assertEqual((output.raw,seq.value),(expected,1));self.assertEqual(position[0],total);self.assertFalse(errors)
        self.assertEqual(self.lib.hdma_info(f,0),1)

    def test_short_completion_with_valid_stale_tail_is_rejected_before_backend_io(self):
        state,position,errors,envelope,_,_=self.transaction()
        f,s,b=self.fixture();self.ready(f,s,95);C.memmove(b,envelope,len(envelope))
        output=C.create_string_buffer(b'\xa5'*96,96);seq=C.c_uint64(0xfeedface)
        self.assertLess(self.lib.hdrx_control(s,state,output,96,C.byref(seq)),0)
        self.assertEqual((output.raw,seq.value),(b'\xa5'*96,0xfeedface));self.assertEqual(position[0],26);self.assertFalse(errors)
        self.poisoned(f,s)

    def test_reply_buffer_alias_is_rejected_before_dispatch(self):
        state,position,errors,envelope,_,_=self.transaction()
        f,s,b=self.fixture();self.ready(f,s);C.memmove(b,envelope,len(envelope));seq=C.c_uint64()
        self.assertLess(self.lib.hdrx_control(s,state,b,96,C.byref(seq)),0)
        self.assertEqual(position[0],26);self.assertFalse(errors);self.poisoned(f,s)


class ColdClockEvidenceTests(unittest.TestCase):
    def test_two_executed_profiles_keep_the_no_reset_pulse_observation_explicit(self):
        root=PROJECT/'results/legacy_cold_start_001';r=load(root/'LEGACY_RX_RECEIPT.json');q=load(root/'LEGACY_COLD_START_QA.json')
        self.assertEqual(r['status'],'PASS');self.assertEqual(q['completed_wire_frames'],68)
        for command in r['commands']:
            self.assertEqual(command['returncode'],0)
            self.assertEqual(load(checked(command['process']))['process_identity'],load(checked(command['terminal']))['process_identity'])
        late,early=q['counts'];self.assertEqual((late['sm_reset_low_edges'],late['fifo_busy_edges'],late['first_admission_edge']),(0,45,47))
        self.assertEqual((late['upload_words_at_start'],late['tx_queued_at_start']),(2,0))
        self.assertGreater(early['sm_reset_low_edges'],0)
        for c in [late,early]:
            self.assertGreater(c['first_admission_edge'],c['first_local_release_edge'])
            self.assertGreater(c['first_admission_edge'],c['first_sm_arm_edge'])
            self.assertEqual(c['lifetime_flags'],0)
        for key in ['late_profile_internal_reset_pulse_observed','vendor_fifo_reset_minimum_cycle_contract_qualified',
                    'actual_dma_or_firmware_integrated','physical_clock_reset_io_or_pnr_qualified','continuous_throughput_or_25ms_qualified']:
            self.assertFalse(q[key])


class A53DmaBackendEvidenceTests(unittest.TestCase):
    def test_real_bsp_backend_and_vendor_entries_are_in_aarch64_partial_link(self):
        root=PROJECT/'results/dma_rx_owner_003';r=load(root/'RECEIPT.json')
        self.assertEqual(r['status'],'PASS_HOST_OWNER_AND_A53_PARTIAL_LINK_NOT_FIRMWARE')
        self.assertEqual((len(r['new_a53_objects']),len(r['retained_a53_objects'])),(5,6))
        self.assertEqual((r['retained_candidate_objects'],r['newly_compiled_objects']),(4,1))
        for row in r['new_a53_objects']:
            data=checked(row['object']).read_bytes()
            self.assertEqual((data[:5],int.from_bytes(data[16:18],'little'),int.from_bytes(data[18:20],'little')),
                             (b'\x7fELF\x02',1,183))
            for pin in row['dependencies']:checked(pin)
        for row in r['retained_a53_objects']:checked(row['source']);checked(row['object'])
        for cmd in r['commands']:
            self.assertEqual(cmd['returncode'],0)
            self.assertEqual(load(checked(cmd['process']))['process_identity'],load(checked(cmd['terminal']))['process_identity'])
        self.assertTrue(r['host_dma_cache_hooks_are_fakes'])
        for key in ['actual_mmio_backend_executed','firmware_linked','irq_handler_or_supervisor_integrated',
                    'physical_mapping_or_current_boot_qualified','dma_quiescence_or_rf_stop_qualified','hardware_accessed']:
            self.assertFalse(r[key])
        self.assertEqual(int.from_bytes(checked(r['partial_link']).read_bytes()[16:18],'little'),1)
        defined=(root/'defined_symbols/stdout').read_text()
        for name in ['hdrx_control','hdrx_xaxidma_bind','hct_handle','XAxiDma_SimpleTransfer','Xil_DCacheInvalidateRange']:
            self.assertRegex(defined,r'(?m)\b'+name+r'$')
