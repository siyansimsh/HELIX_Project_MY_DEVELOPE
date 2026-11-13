"""C RX/HCT/TX ownership with explicit fake DMA, clock and wire-event sources."""
import ctypes as C
import os
from pathlib import Path
import unittest
from helix_isac.storage import PROJECT,load,checked
from axi_mailbox_checks import READ,WRITE
import register_rpc_checks as rpc
import test_dma_rx_owner as rx_checks
from helix_isac.transport.dma_duplex_validation import live_undefined

NOW=C.CFUNCTYPE(C.c_uint64,C.c_void_p)
class Lease(C.Structure):
    _fields_=[('data',C.c_void_p),('capacity',C.c_size_t),('lifetime',C.c_uint64),('transfer',C.c_uint64)]


class DmaDuplexTests(unittest.TestCase):
    transaction=rx_checks.NativeDmaRxOwnerTests.transaction

    @classmethod
    def setUpClass(cls):
        root=Path(os.environ.get('HELIX_DMA_DUPLEX_TEST_ROOT',PROJECT/'results/dma_duplex_003'))
        b=load(root/'NATIVE_INPUT.json')
        for pin in b['compile_inputs']:checked(pin)
        cls.control_replay=b['control_replay'];cls.lib=lib=C.CDLL(str(checked(b['binary'])))
        lib.hdd_size.restype=C.c_size_t
        lib.hdd_init.argtypes=[C.c_void_p,C.c_void_p,C.c_int,C.c_uint32]
        for name in ['hdd_object','hdd_buffer']:
            getattr(lib,name).argtypes=[C.c_void_p,C.c_uint32];getattr(lib,name).restype=C.c_void_p
        lib.hdd_info.argtypes=[C.c_void_p,C.c_uint32];lib.hdd_info.restype=C.c_uint64
        lib.hdd_trace.argtypes=[C.c_void_p,C.c_uint32];lib.hdd_trace.restype=C.c_uint32
        lib.hdd_now.argtypes=[C.c_void_p,C.c_uint64]
        lib.hdd_completion.argtypes=[C.c_void_p,C.c_uint32,C.c_uint32,C.c_uint32]
        lib.hdd_fail.argtypes=[C.c_void_p,C.c_uint32,C.c_uint32]
        lib.hdd_advance.argtypes=[C.c_void_p,C.c_uint32,C.c_uint64]
        for name in ['hds_arm','hds_step','hds_stop','hdtx_poll','hdtx_abort']:
            getattr(lib,name).argtypes=[C.c_void_p]
        lib.hds_wire_event.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64,C.c_int]
        lib.hds_init.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,NOW,C.c_void_p,C.c_uint32]
        lib.hdtx_begin.argtypes=[C.c_void_p,C.POINTER(Lease)]
        lib.hdtx_submit.argtypes=[C.c_void_p,C.POINTER(Lease),C.c_size_t,C.c_uint64]
        for name in ['hdtx_wire_event','hdtx_retire']:
            getattr(lib,name).argtypes=[C.c_void_p,C.c_uint64,C.c_uint64]+([C.c_int] if name.endswith('event') else [])
        for name in ['hct_size','hrc_service_size','hrd_size','axm_backend_size']:
            getattr(lib,name).restype=C.c_size_t
        lib.axm_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,C.c_uint32,rpc.NOW,READ,WRITE,C.c_void_p]
        lib.axm_bind.argtypes=[C.c_void_p,C.c_uint64]
        lib.hct_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,
            C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint32,C.c_uint16,C.c_uint16]

    def fixture(self,*,alias=False,budget=25000,valid=True,custom_clock=None,transaction=True):
        payload=self.transaction() if transaction else (None,None,None,None,None,None)
        storage=C.create_string_buffer(self.lib.hdd_size()+63);f=(C.addressof(storage)+63)&~63
        self.addCleanup(lambda:storage)
        code=self.lib.hdd_init(f,None if custom_clock else payload[0],int(alias),budget)
        s=self.lib.hdd_object(f,2)
        if custom_clock:
            clock=NOW(lambda _:custom_clock(payload[1],payload[5]));self.addCleanup(lambda:clock)
            code=self.lib.hds_init(s,self.lib.hdd_object(f,0),self.lib.hdd_object(f,1),payload[0],clock,None,budget)
        self.assertEqual(code==0,valid)
        return f,s,payload

    def trace(self,f):return [v for i in range(256) if (v:=self.lib.hdd_trace(f,i))]
    def info(self,f,*fields):return tuple(self.lib.hdd_info(f,i) for i in fields)
    def request(self,f,s,payload,*,length=96,envelope=None):
        self.assertEqual(self.lib.hds_arm(s),0)
        data=payload[3] if envelope is None else envelope
        C.memmove(self.lib.hdd_buffer(f,0),data,len(data))
        self.lib.hdd_completion(f,0,5,length)
        return self.lib.hds_step(s)
    def tx_dma_done(self,f,s):
        self.lib.hdd_completion(f,1,5,0)
        return self.lib.hds_step(s)
    def assert_fault_locked(self,f,s,*,completed=0,failed=1):
        self.assertEqual(self.info(f,0,1,2,4,5,10,11),(5,6,4,completed,failed,1,0))
        before=self.trace(f)
        self.assertLess(self.lib.hds_arm(s),0);self.assertLess(self.lib.hds_step(s),0)
        self.assertLess(self.lib.hds_wire_event(s,777,1,1),0)
        self.assertEqual(self.trace(f),before)

    def test_ioc_alone_does_not_retire_hct_or_free_reply_buffer(self):
        f,s,p=self.fixture();self.assertEqual(self.request(f,s,p),0)
        self.assertEqual(C.string_at(self.lib.hdd_buffer(f,1),96),p[4]);self.assertEqual(p[1][0],p[5]);self.assertFalse(p[2])
        self.assertEqual(self.info(f,6,11),(96,1))
        self.assertEqual(self.tx_dma_done(f,s),0)
        self.assertEqual(self.info(f,1,4,11),(4,0,1))
        self.assertEqual(self.lib.hds_wire_event(s,777,1,1),0)
        self.assertEqual(self.lib.hds_step(s),1)
        self.assertEqual(self.info(f,1,2,4,5,10,11),(1,1,1,0,0,0))
        self.assertEqual(self.lib.hds_arm(s),0)

    def test_wire_event_before_ioc_waits_for_dma_memory_completion(self):
        f,s,p=self.fixture();self.assertEqual(self.request(f,s,p),0)
        self.assertEqual(self.lib.hds_wire_event(s,777,1,1),0)
        self.assertEqual(self.lib.hds_step(s),0);self.assertEqual(self.info(f,4,11),(0,1))
        self.assertEqual(self.tx_dma_done(f,s),1);self.assertEqual(self.info(f,4,11),(1,0))

    def test_wrong_lifetime_sequence_failure_or_duplicate_wire_event_poison(self):
        for life,seq,success,duplicate in [(778,1,1,False),(777,2,1,False),(777,1,0,False),(777,1,1,True)]:
            with self.subTest(lifetime=life,sequence=seq,success=success,duplicate=duplicate):
                f,s,p=self.fixture();self.assertEqual(self.request(f,s,p),0)
                if duplicate:self.assertEqual(self.lib.hds_wire_event(s,life,seq,success),0)
                self.assertLess(self.lib.hds_wire_event(s,life,seq,success),0);self.assert_fault_locked(f,s)

    def test_error_plus_ioc_never_credits_completion_and_late_success_is_rejected(self):
        f,s,p=self.fixture();self.assertEqual(self.request(f,s,p),0)
        self.lib.hdd_completion(f,1,7,0)
        self.assertLess(self.lib.hds_step(s),0);self.assert_fault_locked(f,s)

    def test_exact_deadline_expiry_preserves_fault_and_no_new_dma_io(self):
        f,s,p=self.fixture();self.assertEqual(self.request(f,s,p),0)
        self.lib.hdd_now(f,25000);before=self.trace(f)
        self.assertLess(self.lib.hds_step(s),0);self.assertEqual(self.trace(f),before)
        self.assertEqual(self.info(f,3),(5,));self.assert_fault_locked(f,s)

    def test_deadline_expiry_after_hct_prevents_any_tx_dma_submission(self):
        f,s,p=self.fixture(custom_clock=lambda position,total:25000 if position[0]==total else 0)
        self.assertLess(self.request(f,s,p),0);self.assertNotIn(21,self.trace(f));self.assertNotIn(22,self.trace(f))
        self.assertEqual(p[1][0],p[5]);self.assertEqual(self.info(f,3),(5,));self.assert_fault_locked(f,s)

    def test_slow_submit_over_deadline_is_uncertain_and_never_retried(self):
        f,s,p=self.fixture();self.lib.hdd_advance(f,22,25000)
        self.assertLess(self.request(f,s,p),0);self.assertIn(22,self.trace(f));self.assert_fault_locked(f,s)

    def test_stop_during_receive_wait_has_no_control_or_tx_io(self):
        f,s,p=self.fixture();self.assertEqual(self.lib.hds_arm(s),0)
        self.assertLess(self.lib.hds_stop(s),0);self.assertEqual(p[1][0],26)
        self.assertEqual(self.trace(f),[11,12]);self.assert_fault_locked(f,s,failed=0)

    def test_stop_after_dma_ioc_retires_pending_as_failed_only_once(self):
        f,s,p=self.fixture();self.assertEqual(self.request(f,s,p),0);self.assertEqual(self.tx_dma_done(f,s),0)
        self.assertLess(self.lib.hds_stop(s),0);self.assertLess(self.lib.hds_stop(s),0);self.assert_fault_locked(f,s)

    def test_receive_error_or_short_stale_tail_never_executes_hct_backend(self):
        for flags,length in [(7,96),(5,95)]:
            with self.subTest(flags=flags,length=length):
                f,s,p=self.fixture();self.assertEqual(self.lib.hds_arm(s),0)
                C.memmove(self.lib.hdd_buffer(f,0),p[3],96);self.lib.hdd_completion(f,0,flags,length)
                self.assertLess(self.lib.hds_step(s),0);self.assertEqual(p[1][0],26);self.assertNotIn(21,self.trace(f))
                self.assert_fault_locked(f,s,failed=0)

    def test_tx_cache_or_submit_failure_cancels_pending_without_reexecution(self):
        for stage in [1,2,3,4]:
            with self.subTest(stage=stage):
                f,s,p=self.fixture();self.lib.hdd_fail(f,1,stage)
                code=self.request(f,s,p)
                if stage>2:
                    self.assertEqual(code,0);code=self.tx_dma_done(f,s)
                self.assertLess(code,0);self.assertEqual(p[1][0],p[5]);self.assert_fault_locked(f,s)

    def test_clock_regression_is_fatal_without_starting_tx(self):
        f,s,p=self.fixture();self.lib.hdd_now(f,100);self.assertEqual(self.lib.hds_arm(s),0)
        self.lib.hdd_now(f,99);self.assertLess(self.lib.hds_step(s),0)
        self.assertEqual(self.info(f,3),(2,));self.assertEqual(p[1][0],26);self.assert_fault_locked(f,s,failed=0)

    def test_buffer_alias_and_production_budget_extension_rejected_before_dma(self):
        for kwargs in [dict(alias=True),dict(alias=2),dict(alias=4),dict(budget=25001),dict(budget=0)]:
            with self.subTest(kwargs=kwargs):
                f,_,_=self.fixture(**kwargs,valid=False);self.assertEqual(self.trace(f),[])

    def test_tx_lease_mismatch_sequence_and_oversize_are_rejected_before_hooks(self):
        for field in ['transfer','lifetime','capacity','sequence','length']:
            with self.subTest(field=field):
                f,_,_=self.fixture(transaction=False);tx=self.lib.hdd_object(f,1);lease=Lease()
                self.assertEqual(self.lib.hdtx_begin(tx,C.byref(lease)),0)
                if field not in ['sequence','length']:setattr(lease,field,getattr(lease,field)+1)
                self.assertLess(self.lib.hdtx_submit(tx,C.byref(lease),97 if field=='length' else 96,2 if field=='sequence' else 1),0)
                self.assertEqual(self.trace(f),[])

    def test_error_reply_can_finish_once_then_service_stays_faulted(self):
        f,s,p=self.fixture();q=load(checked(self.control_replay));bad=next(t for t in q['transactions'] if t['case']==5)
        self.assertEqual(self.request(f,s,p,envelope=checked(bad['envelope']).read_bytes()),0)
        self.assertNotEqual(rpc.WIRE.unpack(C.string_at(self.lib.hdd_buffer(f,1),96)[32:])[10],0)
        self.assertEqual(p[1][0],26)
        self.assertEqual(self.tx_dma_done(f,s),0);self.assertEqual(self.lib.hds_wire_event(s,777,1,1),0)
        self.assertLess(self.lib.hds_step(s),0);self.assert_fault_locked(f,s,completed=1,failed=0)


class DuplexA53EvidenceTests(unittest.TestCase):
    def test_real_backend_clock_and_vendor_dependency_closure_are_linked_not_executed(self):
        root=PROJECT/'results/dma_duplex_003';r=load(root/'RECEIPT.json')
        self.assertEqual(r['status'],'PASS_DUPLEX_C_AND_A53_DEPENDENCY_CLOSURE_NOT_FIRMWARE')
        q=load(PROJECT/'results/dma_duplex_validation_001/A53_RELOCATION_CLOSURE_QA.json')
        self.assertEqual(q['status'],'PASS_ALL_PUBLIC_ROOTS_AND_LIVE_RELOCATIONS_CLOSED_NOT_FIRMWARE')
        self.assertEqual(q['live_undefined_symbols'],[])
        self.assertEqual(set(q['raw_undefined_names']),{'_sbrk','xil_printf'})
        text=checked(q['relocation_stdout']).read_text()
        self.assertEqual(live_undefined(text,q['raw_undefined_names']),(q['live_undefined_symbols'],q['relocation_count']))
        self.assertEqual((r['retained_native_objects'],r['retained_a53_object_count'],r['newly_compiled_objects']),(2,4,1))
        relocation=next(c for c in r['commands'] if c['name']=='relocations')
        self.assertEqual(live_undefined(checked(relocation['stdout']).read_text(),[v.split()[-1] for v in r['undefined_symbols']]),
                         (r['live_undefined_symbols'],r['relocation_count']))
        self.assertEqual(r['live_undefined_symbols'],[])
        self.assertGreater(len(r['public_roots']),40)
        definitions=(root/'defined_symbols/stdout').read_text()
        for name in r['public_roots']:self.assertRegex(definitions,r'(?m)\b'+name+r'$')
        for name in ['malloc','_sbrk','xil_printf','XAxiDma_BdRingCreate','XAxiDma_BdRingDumpRegs']:
            self.assertNotRegex(definitions,r'(?m)\b'+name+r'$')
        for cmd in r['commands']:
            self.assertEqual(cmd['returncode'],0)
            self.assertEqual(load(checked(cmd['process']))['process_identity'],load(checked(cmd['terminal']))['process_identity'])
        data=checked(r['partial_link']).read_bytes()
        self.assertEqual((int.from_bytes(data[16:18],'little'),int.from_bytes(data[18:20],'little')),(1,183))
        for key in ['firmware_linked','actual_mmio_backend_executed','actual_wire_event_source_integrated','irq_handler_integrated',
                    'physical_mapping_or_current_boot_qualified','hardware_accessed']:
            self.assertFalse(r[key])

    def test_missing_malformed_or_actual_undefined_reference_cannot_be_called_closed(self):
        row='0000000000000010 000000220000011b R_AARCH64_CALL26 0000000000000000 _sbrk + 0'
        self.assertEqual(live_undefined(row,['_sbrk','xil_printf']),(['_sbrk'],1))
        self.assertEqual(live_undefined(row.replace('_sbrk','memcpy'),['_sbrk','xil_printf']),([],1))
        for bad in ['', 'R_AARCH64_CALL26 _sbrk']:
            with self.assertRaises(ValueError):live_undefined(bad,['_sbrk'])
