"""Same-frame shared routing evidence; no new simulation or device operations."""
from pathlib import Path
import unittest
import zlib
from helix_isac.storage import PROJECT,load,checked,descriptor
from helix_isac.transport.shared_control_rx import read_axis,valid_bytes,analyze_units


class SharedControlRxEvidenceTests(unittest.TestCase):
    stage=PROJECT/'results/shared_rx_routing_validation_001'

    def binding(self):return load(self.stage/'ACCEPTED_EXECUTIONS.json')

    def normal(self):
        pin=self.binding()['normal'];r=load(checked(pin));return Path(pin['path']).parent,r

    def test_current_compiled_inputs_and_all_matching_tool_waits(self):
        root,r=self.normal();self.assertEqual(r['status'],'PASS')
        self.assertTrue(r['shared_raw_frame_router_included']);self.assertTrue(r['original_legacy_consumers_external'])
        self.assertEqual(len(r['commands']),6)
        for row in r['commands']:
            self.assertEqual(row['returncode'],0)
            self.assertEqual(load(checked(row['process']))['process_identity'],load(checked(row['terminal']))['process_identity'])
        for pin in r['compile_inputs']:
            path=checked(pin)
            if path.is_relative_to(root/'source_archive'):
                self.assertEqual(path.read_bytes(),(PROJECT/path.relative_to(root/'source_archive')).read_bytes())
        q=load(checked(r['oracle']));self.assertEqual((q['raw_mac_input_frames'],q['legacy_output_frames']),(28,8))
        self.assertFalse(q['original_legacy_consumer_executed']);self.assertFalse(q['physical_mmio_or_25ms_qualified'])

    def test_legacy_preserves_all_raw_axis_bits_and_rf_magic_is_not_control(self):
        root,r=self.normal();q=load(root/'SHARED_RX_NATIVE_QA.json')
        for row in q['legacy_frames']:
            actual=read_axis(checked(row['trace']));raw=read_axis(checked(row['raw_mac_trace']));wire=checked(row['input_frame']).read_bytes()
            self.assertEqual(actual,raw);self.assertEqual(valid_bytes(actual),wire[:-4])
            self.assertEqual(wire[-4:],zlib.crc32(wire[:-4]).to_bytes(4,'little'))
            self.assertEqual(row['c_dispatches'],0)
        rf=next(row for row in q['legacy_frames'] if row['kind']=='RF10001_WITH_HRC1_PAYLOAD')
        wire=checked(rf['input_frame']).read_bytes();self.assertEqual(int.from_bytes(wire[36:38],'big'),10001)
        self.assertEqual(wire[42:46],b'HRC1');self.assertGreater(len(wire),8192)
        negatives=[row for row in q['transactions'] if row['routed_legacy']]
        self.assertEqual(len(negatives),3)
        for row in negatives:
            self.assertEqual(read_axis(checked(row['legacy_trace'])),read_axis(checked(row['rx_mac_trace'])))
            self.assertFalse(row['dispatch_called'])

    def test_eight_same_request_replies_and_thirteen_distinct_unadmitted_requests(self):
        root,r=self.normal();q=load(checked(r['oracle']));native=load(root/'SHARED_RX_NATIVE_QA.json')
        self.assertEqual((q['host_requests'],q['host_replies'],q['unadmitted_host_requests']),(21,8,13))
        self.assertEqual((q['mac_fcs_reject'],q['ip_checksum_reject'],q['guard_reject'],q['host_frames_routed_legacy']),(1,1,8,3))
        for row in native['transactions']:
            if row['reply_sent']:
                self.assertEqual(checked(row['envelope']).read_bytes()[32:],checked(row['host_request']).read_bytes())
                self.assertEqual(checked(row['packed']).read_bytes()[32:],checked(row['host_reply']).read_bytes())
                self.assertGreater(row['term_cycle'],row['start_cycle'])
            else:self.assertFalse(row['dispatch_called']);self.assertEqual(row['ps_first'],row['ps_last'])
        self.assertEqual(len(q['tx_wire_frames']),10)
        self.assertEqual([c['enqueued'] for c in q['route_counts']],[7,10,2])

    def test_completed_unit_prefix_is_reused_without_upgrading_failed_outer_run(self):
        b=self.binding();q=load(checked(b['unit_prefix']))
        self.assertEqual(q['status'],'PASS_UNIT_PREFIX_OUTER_INTEGRATION_FAILED')
        self.assertEqual(load(checked(q['outer_receipt']))['status'],'FAILED')
        root=Path(q['execution_root']);self.assertEqual(len(analyze_units(root)),11)
        for pin in q['dut_and_testbench']:
            old=checked(pin);self.assertEqual(old.read_bytes(),(PROJECT/old.relative_to(root/'source_archive')).read_bytes())
        cases={row['mode']:row for row in q['cases']}
        self.assertEqual(cases[1]['counts']['queued'],1)
        self.assertEqual(cases[1]['counts']['completed'],1)
        self.assertEqual(cases[3]['counts']['ingress_fault'],1)
        self.assertEqual(cases[7]['counts']['ingress_fault'],0)
        self.assertEqual(cases[9]['counts']['push_pop'],1)
        self.assertEqual(cases[10]['counts']['full_pop'],1)
        new,r=self.normal();current=load(checked(r['oracle']))
        self.assertEqual(current['new_router_unit_instances'],0)
        self.assertEqual(current['reused_router_unit_qa'],b['unit_prefix'])

    def test_fixture_declaration_and_invalid_lane_oracle_failures_remain_failed(self):
        b=self.binding();first=load(checked(b['failure001']));second=load(checked(b['failure002']))
        self.assertEqual((first['status'],second['status']),('FAILED','FAILED'))
        self.assertIsNone(first['simulation_kernel']);self.assertEqual([row['returncode'] for row in first['commands']],[0,1])
        q=load(checked(b['oracle_correction']))
        self.assertTrue(q['exact_raw_axis_words_equal']);self.assertTrue(q['valid_bytes_equal'])
        self.assertFalse(q['zero_filled_invalid_lanes_equal']);self.assertFalse(q['router_rtl_changed_for_correction'])
        self.assertEqual(q['new_simulations'],0)
        self.assertEqual(read_axis(checked(q['legacy_trace'])),read_axis(checked(q['raw_mac_trace'])))

    def test_ooc_counts_distributed_memory_and_keeps_physical_platform_external(self):
        r=load(checked(self.binding()['synthesis']));q=load(checked(r['oracle']))
        self.assertEqual(r['status'],'PASS')
        self.assertEqual((q['clb_luts'],q['logic_luts'],q['memory_luts'],q['registers']),(2206,1990,216,3328))
        self.assertEqual((q['block_ram_tiles'],q['dsp'],q['blackboxes']),(0,0,0))
        self.assertTrue(q['shared_router_included']);self.assertTrue(q['legacy_consumers_external'])
        self.assertFalse(q['place_route_performed']);self.assertFalse(q['physical_reset_or_timing_qualified'])
        for key in ['dcp','utilization','timing','cell_inventory']:checked(q[key])
