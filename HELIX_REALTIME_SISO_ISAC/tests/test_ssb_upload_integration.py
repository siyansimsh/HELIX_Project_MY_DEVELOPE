"""Original Host upload evidence and explicit unresolved PS capacity gate."""
from pathlib import Path
import unittest
from helix_isac.storage import PROJECT,load,checked
STAGE=PROJECT/'results/ssb_upload_validation_001'
class SsbUploadIntegrationEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b=load(STAGE/'ACCEPTED_NATIVE.json');cls.root=Path(b['receipt']['path']).parent
        cls.r=load(checked(b['receipt']));cls.input=load(checked(b['input']))
    def test_original_host_profile_and_multipart_are_received_exactly_before_next_command_reply(self):
        q=load(self.root/'ORIGINAL_HOST_QA.json');rows=[load(checked(v)) for v in q['cases']]
        self.assertEqual([v['source_bytes'] for v in rows],[4032,16400])
        self.assertEqual([v['datagram_lengths'] for v in rows],[[4032],[8192,8192,16]])
        for row in rows:
            self.assertEqual(row['status'],'PASS');self.assertEqual(row['source_sha256'],row['received_sha256'])
            self.assertTrue(row['ready_before_next_reply']);self.assertTrue(row['queued_command'].startswith('readReg '))
            self.assertEqual(row['events'],['mode','begin','poll','poll','leave'])
            self.assertEqual(load(checked(row['process']))['process_identity'],load(checked(row['terminal']))['process_identity'])
            self.assertFalse(row['hardware_accessed'])
        self.assertTrue(q['wire_ack_completion_constructed']);self.assertTrue(q['bulk_mode_and_loader_hooks_are_fakes'])
    def test_host_method_bodies_and_original_sources_are_unmodified_in_isolated_overlay(self):
        r=load(checked(self.input['original_host_reference']))
        self.assertTrue(r['host_function_bodies_unmodified']);self.assertTrue(r['only_extra_constructor_for_test_ports'])
        for row in r['files']:self.assertEqual(checked(row['original']).read_bytes(),checked(row['archive']).read_bytes())
        diff=checked(r['diff']).read_text();self.assertIn('control_socket(ip,0,control_peer)',diff)
        self.assertNotIn('-        udp_transport',diff);checked(self.input['host_client'])
    def test_current_c_core_and_parser_compile_to_two_bsp_a53_objects_only(self):
        self.assertEqual(self.r['native_tests_passed'],18);self.assertEqual(len(self.r['new_a53_objects']),2)
        for row in self.r['new_a53_objects']:
            b=checked(row['object']).read_bytes();self.assertEqual((int.from_bytes(b[16:18],'little'),int.from_bytes(b[18:20],'little')),(1,183))
            for pin in row['dependencies']:checked(pin)
        for name in ['ssb_upload.c','ssb_upload.h','legacy_ascii_candidate.c']:
            rel='src/helix_isac/transport/native/'+name
            self.assertEqual((self.root/'source_archive'/rel).read_bytes(),(PROJECT/rel).read_bytes())
        self.assertFalse(self.r['actual_csr_mmio_or_dma_executed']);self.assertFalse(self.r['current_ps127_path_supports_ssb']);self.assertFalse(self.r['firmware_linked'])
    def test_canonical_ssb_exceeds_both_current_admission_and_rx_fifo_capacity(self):
        d=load(STAGE/'PS_TRANSPORT_CAPACITY_AUDIT.json')
        for pin in d['sources']:checked(pin)
        fifo=checked(d['vendor_axis_fifo']).read_text()
        self.assertIn('$clog2(DEPTH/KEEP_WIDTH)',fifo)
        self.assertEqual((d['canonical_bytes'],d['ps_admission_max_bytes'],d['ps_dma_max_bytes']),(4032,127,127))
        self.assertEqual((d['rx_fifo_depth_parameter'],d['rx_fifo_memory_beats'],d['rx_fifo_memory_bytes']),(512,64,512))
        self.assertGreater(d['canonical_beats'],d['rx_fifo_memory_beats'])
        self.assertTrue(d['changing_only_max_bytes_is_insufficient']);self.assertFalse(d['actual_ram_mapping_or_physical_capacity_measured'])
if __name__=='__main__':unittest.main()
