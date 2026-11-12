"""TX observer ABI and fail-closed Host evidence logic; no board transport."""
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
from helix_isac.sequence.abi import Snapshot,SequenceGuard,SequenceError,MAX64
from helix_isac.sequence.reference import generate,SOURCE
from helix_isac.storage import PROJECT,checked,load,sha256
from helix_isac import checkpoint

NONCE=0x123456789abcdef0


def bank(*,counts=(0,0,0,0),cookie=1,epoch=1,cycles=100,flags=3,faults=0,p3_fault=0,changes=None):
    w=[0]*32;w[0]=0x49535131;w[1]=0x10020;w[2]=flags;w[3]=faults
    for i,value in [(4,NONCE),(6,epoch),(8,cookie),(10,cycles),*zip([12,14,16,18],counts)]:
        w[i]=value&0xFFFFFFFF;w[i+1]=value>>32
    w[20]=0xD3000000 | (bool(flags&8)<<16) | (bool(flags&4)<<17) | p3_fault
    w[20]|=sum((value&15)<<shift for value,shift in zip(counts,[12,8,4,0]))
    w[21]=15;w[22]=1
    for i,value in (changes or {}).items():w[i]=value
    return struct.pack('<32I',*w)


def armed():
    g=SequenceGuard(NONCE);g.establish(bank(),1);g.arm(bank(cookie=2,cycles=101,flags=11),2);return g


class SequenceCodecTests(unittest.TestCase):
    def test_exact_word_count_version_capabilities_and_reserved_fields(self):
        for content in [b'',bank()[:-1],bank()+b'\0',bank(changes={0:0xD3000000}),bank(changes={1:0x10018}),
                        bank(changes={21:31}),bank(changes={22:2}),bank(changes={23:1}),bank(changes={31:1})]:
            with self.subTest(size=len(content)),self.assertRaises(SequenceError):Snapshot.decode(content)

    def test_little_endian_high_words_are_preserved_above_32_bits(self):
        s=Snapshot.decode(bank(counts=(0x100000000,)*4,epoch=0x200000003,cookie=0x300000004,cycles=MAX64))
        self.assertEqual((s.instance_nonce,s.epoch,s.cookie,s.fabric_cycles,s.counters),
                         (NONCE,0x200000003,0x300000004,MAX64,(0x100000000,)*4))

    def test_busy_permit_flags_must_match_p3_word(self):
        with self.assertRaisesRegex(SequenceError,'flags disagree'):Snapshot.decode(bank(changes={2:11}))

    def test_instance_nonce_is_exact_nonzero_unsigned_integer(self):
        for value in [0,-1,MAX64+1,True,'1']:
            with self.subTest(value=value),self.assertRaises(SequenceError):SequenceGuard(value)


class SequenceGuardTests(unittest.TestCase):
    def test_only_disarmed_zero_then_armed_zero_can_reserve(self):
        for content in [bank(flags=11),bank(counts=(1,1,1,1)),bank(flags=7),bank(epoch=0),bank(flags=1)]:
            with self.subTest(content=content),self.assertRaises(SequenceError):SequenceGuard(NONCE).establish(content,1)
        g=armed();self.assertEqual(g.reserve(),(NONCE,1,1))
        with self.assertRaisesRegex(SequenceError,'PENDING'):g.reserve()

    def test_64_transactions_cross_four_bit_wrap_without_reset_or_rearm(self):
        g=armed()
        for n in range(1,65):
            self.assertEqual(g.reserve(),(NONCE,1,n))
            self.assertEqual(g.observe(bank(counts=(n,)*4,cookie=n+2,cycles=n+101,flags=11),n+2),'COMPLETE')
        self.assertEqual((g.done,g.epoch),(64,1))

    def test_partial_stages_never_complete_until_tail_count_and_idle(self):
        g=armed();g.reserve()
        for i,counts in enumerate([(1,0,0,0),(1,1,0,0),(1,1,1,0),(1,1,1,1)],3):
            self.assertEqual(g.observe(bank(counts=counts,cookie=i,cycles=i+100,flags=15),i),'PENDING')
        self.assertEqual(g.observe(bank(counts=(1,)*4,cookie=7,cycles=107,flags=11),7),'COMPLETE')

    def test_fault_precedes_stale_cookie_changed_epoch_and_apparent_done(self):
        for fields in [dict(faults=1),dict(p3_fault=1<<18),dict(changes={24:2,26:64}),dict(changes={27:8})]:
            g=armed();g.reserve()
            with self.subTest(fields=fields),self.assertRaisesRegex(SequenceError,'TX_OBSERVATION_FAULT'):
                g.observe(bank(counts=(1,)*4,cookie=1,epoch=2,flags=11,**fields),3)
            with self.assertRaisesRegex(SequenceError,'TX_OBSERVATION_FAULT'):g.reserve()

    def test_stale_wrong_zero_cookie_and_clock_regression_are_fatal(self):
        for cookie,expected,cycles in [(2,2,102),(3,4,102),(0,0,102),(3,3,101)]:
            g=armed();g.reserve()
            with self.subTest(cookie=cookie,expected=expected,cycles=cycles),self.assertRaises(SequenceError):
                g.observe(bank(cookie=cookie,cycles=cycles,flags=11),expected)

    def test_epoch_change_cannot_be_adopted_by_old_owner(self):
        g=armed();g.reserve()
        with self.assertRaisesRegex(SequenceError,'RESET_EPOCH_CHANGED'):g.observe(bank(cookie=3,epoch=2,cycles=102,flags=11),3)
        with self.assertRaisesRegex(SequenceError,'RESET_EPOCH_CHANGED'):g.establish(bank(cookie=4,epoch=2),4)

    def test_unreserved_skip_regression_and_wrong_low_bits_are_rejected(self):
        bad=[bank(counts=(2,)*4,cookie=3,cycles=102,flags=11),
             bank(counts=(1,0,1,0),cookie=3,cycles=102,flags=15),
             bank(counts=(1,)*4,cookie=3,cycles=102,flags=11,changes={20:0xD3010000})]
        for content in bad:
            g=armed();g.reserve()
            with self.assertRaises(SequenceError):g.observe(content,3)
        g=armed();g.reserve();g.observe(bank(counts=(1,)*4,cookie=3,cycles=102,flags=11),3);g.reserve()
        with self.assertRaisesRegex(SequenceError,'REGRESSION'):g.observe(bank(cookie=4,cycles=103,flags=11),4)

    def test_command_fault_wins_and_first_error_is_not_cleared(self):
        g=armed();g.reserve()
        with self.assertRaisesRegex(SequenceError,'SNAPSHOT_COMMAND_FAULT'):g.observe(b'',0,command_fault=True)
        with self.assertRaisesRegex(SequenceError,'SNAPSHOT_COMMAND_FAULT'):g.observe(bank(),1)

    def test_snapshot_for_different_instance_is_rejected(self):
        g=armed();g.reserve()
        with self.assertRaisesRegex(SequenceError,'UNBOUND_INSTANCE'):g.observe(bank(cookie=3,cycles=102,flags=11,changes={4:1}),3)


class SequenceSourceTests(unittest.TestCase):
    def test_reference_sequential_logic_is_byte_identical_after_removing_taps(self):
        with tempfile.TemporaryDirectory() as d:
            path=generate(Path(d)/'overlay');text=path.read_text()
            text=text.replace('module isac_p3_event_tap (','module p3_event_bridge (').replace(
                ' output wire [31:0] status_rf_tap,\n output wire start_event, complete_event,\n','')
            text=text.replace(' assign status_rf_tap=status_rf;\n assign start_event=rf_resetn && out_valid && !streaming;\n assign complete_event=rf_resetn && expect_idle && !out_valid && cp_finished && !sticky_fault;\n','')
            self.assertEqual(text,SOURCE.read_text())

    def test_checkpoint_pins_rtl_and_tcl_but_not_generated_results(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in ['src/unit/design.sv','src/unit/constraint.tcl','tests/rtl/unit.sv','results/generated.sv']:
                path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(name)
            with patch.object(checkpoint,'PROJECT',root),patch.object(checkpoint,'REPO',root.parent):pins=checkpoint.source_identity()
            prefix=root.name+'/'
            self.assertEqual(set(pins),{prefix+n for n in ['src/unit/design.sv','src/unit/constraint.tcl','tests/rtl/unit.sv']})


class SequenceRtlEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/sequence_abi_xsim_003'

    def data(self,name):
        rows=(self.root/'work'/name).read_text().splitlines();self.assertEqual(len(rows),32)
        return b''.join(int(x,16).to_bytes(4,'little') for x in rows)

    def test_real_vendor_simulation_has_three_terminal_testbenches_and_18_scenarios(self):
        r=load(self.root/'SEQUENCE_ABI_RECEIPT.json')
        self.assertEqual(r['status'],'PASS');self.assertEqual(len(r['simulations']),3)
        self.assertEqual(sum(len(s['scenarios']) for s in r['simulations']),18)
        self.assertEqual(r['owned_processes_after'],[]);self.assertFalse(r['hardware_accessed'])
        self.assertFalse(r['full_cdc_qualified']);self.assertFalse(r['routed_timing_qualified'])
        checked(r['vendor_cdc'])
        self.assertEqual(len(r['simulation_kernels']),3)
        for pin in r['simulation_kernels']:checked(pin)
        for pin in r['compile_inputs']:checked(pin)
        for command in r['commands']:
            terminal=load(checked(command['terminal']));process=load(checked(command['process']))
            self.assertTrue(terminal['observed_terminal']);self.assertEqual(terminal['returncode'],0)
            self.assertEqual(terminal['process_identity'],process['process_identity'])
            for pin in command['tool'].values():checked(pin)
            if command['simulation_kernel']:checked(command['simulation_kernel'])

    def test_twenty_actual_p3_frames_are_exactly_consumed_across_nibble_wrap(self):
        g=SequenceGuard(NONCE);g.establish(self.data('baseline.hex'),1);g.arm(self.data('armed.hex'),2)
        for i in range(1,21):
            g.reserve();self.assertEqual(g.observe(self.data(f'frame_{i:02d}.hex'),i+2),'COMPLETE')
        self.assertEqual(g.done,20);s=Snapshot.decode(self.data('frame_16.hex'))
        self.assertEqual((s.p3_status&0xFFFF,s.counters),(0,(16,)*4))

    def test_inflight_reset_snapshot_stays_old_and_history_is_retained(self):
        old=Snapshot.decode(self.data('pre_reset_inflight.hex'));new=Snapshot.decode(self.data('reset_baseline.hex'))
        self.assertEqual((old.epoch,new.epoch,new.last_fault_epoch),(1,2,1));self.assertTrue(new.last_fault_mask&64)
        self.assertEqual(new.counters,(0,0,0,0));self.assertEqual(new.faults,0)

    def test_constructed_boundaries_are_faulted_and_do_not_wrap(self):
        self.assertEqual(Snapshot.decode(self.data('carry32_fixture.hex')).counters,(1<<32,)*4)
        c=Snapshot.decode(self.data('counter_exhausted_fixture.hex'));self.assertEqual(c.counters,(MAX64,)*4);self.assertTrue(c.faults&4)
        e=Snapshot.decode(self.data('epoch_exhausted_fixture.hex'));self.assertEqual(e.epoch,MAX64);self.assertTrue(e.lifetime_faults&32)
        t=Snapshot.decode(self.data('clock_exhausted_fixture.hex'));self.assertEqual(t.fabric_cycles,MAX64);self.assertTrue(t.lifetime_faults&16)

    def test_actual_cli_stops_live_simulator_with_matching_terminal(self):
        root=PROJECT/'results/sequence_abi_stop_003';qa=load(root/'STOP_QA_RECEIPT.json')
        r=load(checked(qa['simulation']));observed=load(checked(qa['observed']));terminal=load(checked(qa['terminal']))
        self.assertEqual((qa['status'],r['status']),('PASS','STOPPED_BY_REQUEST'))
        self.assertEqual(terminal['process_identity'],observed['actual_live_identity']);self.assertTrue(terminal['observed_terminal'])
        self.assertEqual(terminal['returncode'],0);self.assertEqual(qa['owned_processes_after'],[])
        self.assertEqual(observed['simulated_frames_at_least'],1);checked(observed['first_complete_frame'])
        log=(root/'sequence_p3_tb_simulate/stdout').read_text()
        self.assertIn('STOPPED_BY_REQUEST',log);self.assertNotIn('RESULT PASS sequence_p3_tb',log)
