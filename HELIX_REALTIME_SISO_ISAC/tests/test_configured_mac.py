"""Retained same-run complete FFT/MAC evidence and independent corruption checks."""
import unittest
import zlib
from pathlib import Path
from helix_isac.storage import PROJECT,load,checked,descriptor
from helix_isac.transport.configured_mac import endpoint_payload,verify_input
from helix_isac.transport.platform_owner import read_axis
from helix_isac.transport.rxm1 import Packet
from helix_isac.transport.rxs1 import Status


class ConfiguredMacEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/configured_mac_001'
    validation=PROJECT/'results/configured_mac_validation_001'

    @classmethod
    def setUpClass(cls):
        cls.r=load(cls.root/'CONFIGURED_MAC_RECEIPT.json')
        cls.q=load(checked(cls.r['oracle']))

    def test_six_new_simulation_cases_have_matching_tool_and_source_identities(self):
        r=self.r;self.assertEqual(r['status'],'PASS');self.assertEqual(r['execution_mode'],'NEW_XSIM_CONFIGURED_MAC')
        self.assertEqual([(x['top'],len(x['scenarios'])) for x in r['simulations']],[('configured_mac_tb',6)])
        self.assertEqual([x['name'] for x in r['commands']],['vhdl_compile','sv_compile','configured_mac_tb_elaborate','configured_mac_tb_simulate'])
        for run in r['commands']:
            self.assertEqual(run['returncode'],0)
            self.assertEqual(load(checked(run['process']))['process_identity'],load(checked(run['terminal']))['process_identity'])
            for key in ['command','stdout','stderr']:checked(run[key])
            if run['simulation_kernel']:checked(run['simulation_kernel'])
        for pin in r['compile_inputs']:
            path=checked(pin)
            if path.is_relative_to(self.root/'source_archive'):
                self.assertEqual(descriptor(PROJECT/path.relative_to(self.root/'source_archive'))['sha256'],pin['sha256'])
        for pin in r['vendor_library_pins']:checked(pin)
        self.assertEqual(load(self.root/'RUNNER_RECEIPT.json')['owned_processes_after'],[])

    def test_synthetic_input_denominators_and_original_fft_tap_composition(self):
        q=self.q;self.assertEqual(verify_input(self.root/'work',q['counts']),[15360,15360,2442])
        self.assertEqual(q['counts']['reference_beats'],25378);self.assertEqual(q['counts']['selected_words'],25378)
        b=load(self.validation/'FFT_TAP_COMPOSITION_BINDING_001.json');self.assertTrue(b['exact_fft_tap_block_equal'])
        self.assertEqual(b['block_utf8_bytes'],2822)
        for key in ['old_top','new_top','old_network','new_configured_top']:checked(b[key])

    def test_two_grids_match_same_run_tap_and_frozen_prior_synthetic_vectors(self):
        q=self.q;self.assertEqual((q['complete_grids'],q['ethernet_frames']),(2,24))
        self.assertEqual([(x['binding']['epoch'],x['binding']['first_sequence']) for x in q['windows']],[(1,1),(2,1)])
        for row in q['grids']:
            self.assertEqual(checked(row['raw']).read_bytes(),checked(row['reference']).read_bytes());self.assertEqual(row['raw']['size_bytes'],97440)
            packets=[Packet.decode(checked(x).read_bytes()) for x in row['datagrams']]
            self.assertEqual([x.index for x in packets],list(range(12)))
            self.assertEqual({(x.context.nonce,x.context.epoch,x.context.sequence) for x in packets},{(row['binding']['nonce'],row['binding']['epoch'],1)})
        for row in load(self.validation/'FFT_SAVED_VECTOR_COMPARISON_001.json')['grids']:
            self.assertEqual(checked(row['fresh']).read_bytes(),checked(row['historical']).read_bytes())

    def test_nondefault_endpoint_and_independent_checksum_rejection(self):
        frame=checked(self.q['frames'][0]).read_bytes();payload=endpoint_payload(frame)
        self.assertEqual(Packet.decode(payload).index,0)
        for offset,reason in [(0,'ETHERNET_ENDPOINT'),(26,'IP_HEADER'),(34,'UDP_HEADER'),(50,'UDP_CHECKSUM')]:
            bad=bytearray(frame);bad[offset]^=1
            with self.subTest(offset=offset),self.assertRaisesRegex(ValueError,reason):endpoint_payload(bytes(bad))
        self.assertFalse(self.q['model_endpoint']['physical_endpoint_selected'])

    def test_all_actual_wire_frames_keep_owners_bytes_and_fcs(self):
        accepted=read_axis((self.root/'work/OWNER_ACCEPT.hex').read_text().splitlines(),owner_column=True)
        good=[x for x in accepted if not x['bad']];self.assertEqual((len(accepted),len(good)),(50,49))
        self.assertEqual((self.q['rx_wire_frames'],self.q['constructed_legacy_wire_frames'],self.q['ethernet_fcs_checks']),(24,25,49))
        for row,source in zip(self.q['mac_frames'],good):
            content=checked(row['frame']).read_bytes();self.assertEqual(content[:-4],source['data']);self.assertEqual(row['owner'],source['owner'])
            self.assertEqual(content[-4:],zlib.crc32(source['data']).to_bytes(4,'little'))
        self.assertEqual((self.q['owner_queue_peak'],self.q['owner_queue_capacity']),(3,4))

    def test_stop_waits_for_actual_mac_term_in_both_configured_windows(self):
        rx=[x for x in self.q['mac_frames'] if x['owner']==1]
        for i,fence in enumerate(self.q['final_fences']):
            target=12*(i+1);held=load(checked(fence['held']));early=load(checked(fence['serialized_before_term']))
            self.assertEqual((held['enqueued'],held['bank_valid']),(target-1,0))
            self.assertEqual((early['serialized'],early['completed'],early['bank_valid']),(target,target-2,0))
            self.assertLess(early['cycle'],rx[target-1]['term_cycle'])
            event=next(x for x in self.q['mac_bank_events'] if x['cookie']==3*(i+1))
            self.assertEqual((event['bank_completed'],event['observed_rx_completed']),(target,target))
            self.assertGreaterEqual(event['udp_cycle'],rx[target-1]['term_cycle'])

    def test_partial_abort_retains_explicit_reservation_identity_and_exports_no_grid(self):
        q=self.q;self.assertEqual(q['aborted_partial_source_words'],1018)
        self.assertTrue(q['aborted_epoch_register_exported']);self.assertEqual((q['observed_aborted_epoch'],q['observed_aborted_sequence']),(2,2))
        self.assertEqual(q['observed_current_fault_epoch'],3)
        self.assertEqual((q['counts']['source_committed'],q['counts']['rx_enqueued'],q['counts']['rx_completed']),(24,24,24))
        words=checked(q['fault_bank']).read_text().splitlines();status=Status.decode(b''.join(int(x,16).to_bytes(4,'little') for x in words))
        self.assertEqual(status.cookie,9);self.assertTrue(status.flags&64);self.assertTrue(status.faults[1]&0x20000000)

    def test_legacy_can_complete_after_the_rx_configuration_fault(self):
        event=next(x for x in self.q['mac_bank_events'] if x['cookie']==9)
        last=next(x for x in reversed(self.q['mac_frames']) if x['owner']==0)
        self.assertGreater(last['input_first_cycle'],event['udp_cycle']);self.assertGreater(last['term_cycle'],event['udp_cycle'])
        self.assertTrue(self.q['legacy_after_rx_config_fault']);self.assertEqual(self.q['counts']['legacy_completed'],25)

    def test_actual_bad_mac_drop_preserves_good_prefix_and_reaches_fatal_bank(self):
        c=self.q['counts'];self.assertEqual((c['good_frames'],c['bad_frames'],c['overflow_frames']),(49,1,0))
        self.assertEqual((c['mac_faults'],c['rx_completed'],c['legacy_completed']),(18,24,25))
        words=checked(self.q['mac_fault_bank']).read_text().splitlines();s=Status.decode(b''.join(int(x,16).to_bytes(4,'little') for x in words))
        self.assertEqual((s.cookie,s.egress_packets,s.faults[3]),(10,24,18<<16));self.assertTrue(s.flags&64);self.assertFalse(s.flags&32)

    def test_full_simulation_does_not_grant_physical_or_rf_qualification(self):
        q=self.q;self.assertTrue(q['full_configured_fft_to_mac_same_run']);self.assertTrue(q['rxr1_stop_includes_mac'])
        for key in ['physical_transport_qualified','full_cdc_qualified','routed_timing_qualified','rf_time_qualified','phase_coherence_qualified','arp_or_phy_simulated','physical_p3_boundary_confirmed','crc_evaluated']:
            self.assertFalse(q[key])
        self.assertEqual((q['new_rf_acquisitions'],q['cb_tb_crc_evaluations']),(0,0))
        p=load(self.validation/'BOARD_VALIDATION_PLAN_001.json');self.assertFalse(p['proposed_plan_grants_authority'])
        self.assertEqual((p['native_max_tb'],p['native_p3_deadline_ms']),(12,25));self.assertFalse(p['native_limits_relaxed'])
        self.assertEqual(p['status'],'PROPOSED_NOT_READY_FOR_BOARD')

    def test_saved_idle_analysis_keeps_its_own_oracle_without_new_simulation(self):
        root=PROJECT/'results/configured_mac_compat_idle_001'
        r=load(root/'FFT_CONFIG_RECEIPT.json');self.assertEqual(r['status'],'PASS')
        self.assertEqual(r['execution_mode'],'SAVED_TRACE_IDLE_ANALYSIS')
        self.assertEqual((r['commands'],r['simulations'],r['new_simulations']),([],[],0))
        self.assertEqual(Path(r['oracle']['path']).name,'CONFIGURED_IDLE_QA.json')
        q=load(checked(r['oracle']));self.assertEqual(q['source_input_beats'],0);self.assertEqual(len(q['cases']),2)
        b=load(checked(r['saved_trace_binding']));self.assertEqual((b['new_simulations'],b['new_rf_acquisitions']),(0,0))
        for row in b['traces']:self.assertEqual(checked(row['original']).read_bytes(),checked(row['archive']).read_bytes())
        o=load(root/'RUNNER_RECEIPT.json');self.assertEqual(o['status'],'PASS');self.assertEqual(o['owned_processes_after'],[])
