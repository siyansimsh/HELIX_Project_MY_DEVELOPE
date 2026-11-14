"""Real parser diagnostics/recovery and actual pending-C stop evidence."""
from pathlib import Path
import copy,tempfile,unittest,zlib
from helix_isac.storage import PROJECT,load,checked,descriptor,atomic_json
from helix_isac.transport.platform_protocol_model import analyze_extra
from helix_isac.transport.platform_mac import decode_xgmii

STAGE=PROJECT/'results/platform_protocol_validation_001'


class PlatformProtocolEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bindings={i:load(STAGE/f'ACCEPTED_CASE_{i}.json') for i in range(7,14)}
        cls.roots={i:Path(b['receipt']['path']).parent for i,b in cls.bindings.items()}
        cls.r={i:load(checked(b['receipt'])) for i,b in cls.bindings.items()}
        cls.q={i:load(checked(b['qa'])) for i,b in cls.bindings.items()}

    def test_current_observation_derivations_are_executed_and_early_failures_are_retained(self):
        for i,root in self.roots.items():
            r=self.r[i];self.assertEqual(r['status'],'PASS');self.assertEqual([v['returncode'] for v in r['commands']],[0]*5)
            for name in ['legacy_udp_observed.sv','legacy_stream_protocol.sv','ps_legacy_protocol_island.sv','ps_protocol_fault_island.sv']:
                relative='src/helix_isac/transport/rtl/'+name
                self.assertEqual((root/'source_archive'/relative).read_bytes(),(PROJECT/relative).read_bytes())
            self.assertEqual(r['rf_operations'],0);self.assertFalse(r['original_p3_opened'])
        failed=load(PROJECT/'results/platform_protocol_case11_001/RECEIPT.json')
        self.assertEqual(failed['status'],'FAILED');self.assertFalse(failed['c_actor_invoked'])
        failed=load(PROJECT/'results/platform_protocol_case11_002/RECEIPT.json')
        self.assertEqual(failed['status'],'FAILED');self.assertTrue(failed['c_actor_invoked']);self.assertEqual(failed['new_fft_runs'],0)
        self.assertIn('legacy serializers',(PROJECT/'results/platform_protocol_case11_002/simulate/stdout').read_text())

    def test_three_header_errors_and_bad_fcs_drop_without_halting_next_ascii_command(self):
        for i,root in self.roots.items():
            q=self.q[i];c=load(checked(q['recovery']));status=load(checked(c['model_recovery']));config=load(root/'EXTRA_INPUT.json')
            self.assertEqual((status['header_errors'],status['mac_bad_fcs'],status['fault_irq_ps']),(56,1,0))
            self.assertEqual((status['ps_words'],status['bad_ps_user']),(3,0))
            self.assertEqual(checked(c['payload']).read_bytes(),b'readReg 0x00000006\n');self.assertEqual(c['value'],0xcafe0006)
            for row in config['frames']:
                raw=checked(row['wire']).read_bytes()
                self.assertEqual(raw[-4:]==zlib.crc32(raw[:-4]).to_bytes(4,'little'),row['fcs_valid'])
            self.assertFalse(q['header_error_halts_platform']);self.assertTrue(q['good_ascii_after_errors'])
            self.assertTrue(c['device_access_is_host_stub']);self.assertFalse(c['saved_reply_used'])

    def test_payload_error_is_observed_from_parser_and_partial_ps_effects_stay_visible(self):
        for i,bit in [(11,64),(12,4),(13,64)]:
            q=self.q[i];self.assertTrue(q['errors']['protocol_errors']&bit);self.assertTrue(q['bank']['first_causes']&8)
            self.assertTrue(q['payload_termination_halts_platform']);self.assertEqual(q['bank']['raw_reset_faults'],0)
            self.assertTrue(q['partial_legacy_effects_before_fence_possible'])
        # Same-run observation, not a general promise about all error timing.
        self.assertEqual((self.q[11]['errors']['ps_words_accepted_before_fence'],self.q[11]['errors']['bad_ps_user']),(7,1))

    def test_ps_control_resets_and_stopped_clocks_reach_real_bridge_category(self):
        for i in [7,8,9,10]:
            q=self.q[i];self.assertEqual(q['errors']['bridge_faults'],1);self.assertEqual(q['errors']['ps_category_observed'],1)
            self.assertEqual(q['errors']['protocol_errors'],56);self.assertEqual(q['bank']['raw_reset_faults'],0)
            self.assertTrue(q['bank']['first_causes']&(2048|64))
        for i,root in self.roots.items():
            c=load(checked(self.q[i]['fault_native']));prefix=8 if i==13 else 1
            self.assertEqual(c['final_owner_states'],[5,6,4,prefix,1,1,0]);self.assertEqual(c['stop_added_ps_callbacks'],0)
            self.assertEqual((c['source_final']['fault'],c['source_final']['pending'],c['source_final']['retired']),(1,1,prefix))
            self.assertEqual(self.q[i]['bank']['completed'],[8,5,12] if i==13 else [1,1,0])
            self.assertTrue(c['late_success_rejected']);self.assertFalse(self.q[i]['final']['reset_rearmed'])

    def test_new_top_full_fft_prefix_and_recovered_ps_reply_share_one_mac(self):
        q=self.q[13];normal=load(checked(q['normal']));n=load(checked(normal['native']))
        self.assertEqual(normal['owner_completion_prefixes'],[8,4,12]);self.assertEqual(normal['wire_fcs_frames'],24)
        self.assertEqual(checked(normal['received_raw']).stat().st_size,97440);self.assertEqual(n['banks'][-1]['words'][22:24],[12,0])
        self.assertEqual(q['fcs_wire_frames'],25);self.assertEqual(q['bank']['completed'],[8,5,12])
        self.assertEqual([self.r[i]['new_fft_runs'] for i in range(7,14)],[0,0,0,0,0,0,1])
        self.assertFalse(q['physical_irq_gic_or_mmio_qualified']);self.assertFalse(q['new_top_ooc_cdc_or_pnr_qualified'])

    def test_analyzer_rejects_a_claim_of_safe_header_recovery_with_a_fault_irq(self):
        root=self.roots[11];c=load(root/'FAULT_C_QA.json');recovery=load(checked(c['legacy_recovery']));status=load(checked(recovery['model_recovery']))
        status['fault_irq_ps']=1
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder);(target/'work').mkdir()
            for name in ['EXTRA_INPUT.json','NATIVE_QA.json']:(target/name).write_bytes((root/name).read_bytes())
            for name in ['FAULT_FINAL.json','EXTRA_ERROR_BANK.json']:(target/'work'/name).write_bytes((root/'work'/name).read_bytes())
            atomic_json(target/'forged_status.json',status);recovery['model_recovery']=descriptor(target/'forged_status.json')
            atomic_json(target/'forged_recovery.json',recovery);c['legacy_recovery']=descriptor(target/'forged_recovery.json');atomic_json(target/'FAULT_C_QA.json',c)
            with self.assertRaises(AssertionError):analyze_extra(target)
