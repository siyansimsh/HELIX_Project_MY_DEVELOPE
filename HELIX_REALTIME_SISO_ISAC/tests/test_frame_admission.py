"""Whole-frame admission evidence at actual parser, C and SM boundaries."""
from pathlib import Path
import tempfile,unittest
from helix_isac.storage import PROJECT,load,checked,descriptor,atomic_json
from helix_isac.transport.frame_admission_model import analyze_admission

STAGE=PROJECT/'results/frame_admission_validation_001'


class FrameAdmissionEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bindings={i:load(STAGE/f'ACCEPTED_CASE_{i}.json') for i in range(14,20)}
        cls.roots={i:Path(b['receipt']['path']).parent for i,b in cls.bindings.items()}
        cls.r={i:load(checked(b['receipt'])) for i,b in cls.bindings.items()}
        cls.q={i:load(checked(b['qa'])) for i,b in cls.bindings.items()}

    def test_executed_gate_has_sixteen_independent_unit_scenarios(self):
        b=load(STAGE/'ACCEPTED_UNITS.json');q=load(checked(b['qa']));r=load(checked(b['receipt']))
        self.assertEqual(q['status'],'PASS_SIXTEEN_WHOLE_FRAME_ADMISSION_UNITS')
        self.assertEqual([v['returncode'] for v in r['commands']],[0,0,0])
        self.assertEqual([v['case'] for v in q['cases']],list(range(16)))
        for i,flag in [(10,64),(11,512)]:
            self.assertEqual((q['cases'][i]['rejected'],q['cases'][i]['output_words'],q['cases'][i]['fatal_faults']),(0,0,flag))
        self.assertEqual((q['cases'][9]['admitted'],q['cases'][9]['completed'],q['cases'][9]['fatal_faults']),(3,3,0))
        self.assertEqual((q['cases'][14]['admitted'],q['cases'][14]['completed'],q['cases'][14]['output_words']),(1,0,1))
        root=Path(b['receipt']['path']).parent
        relative='src/helix_isac/transport/rtl/axis_frame_admission.sv'
        self.assertEqual((root/'source_archive'/relative).read_bytes(),(PROJECT/relative).read_bytes())
        for i,root in self.roots.items():
            self.assertEqual(self.r[i]['status'],'PASS');self.assertEqual([v['returncode'] for v in self.r[i]['commands']],[0]*5)
            for name in ['axis_frame_admission.sv','legacy_stream_admission.sv','ps_legacy_admission_island.sv','ps_admitted_fault_island.sv']:
                relative='src/helix_isac/transport/rtl/'+name
                self.assertEqual((root/'source_archive'/relative).read_bytes(),(PROJECT/relative).read_bytes())

    def test_late_error_cannot_reach_ps_and_good_command_has_actual_length(self):
        prior=load(PROJECT/'results/platform_protocol_case11_003/QA.json')
        self.assertEqual(prior['errors']['ps_words_accepted_before_fence'],7)
        for i in [14,19]:
            q=self.q[i];c=load(checked(q['legacy_recovery']))
            self.assertEqual((q['bad_payload_ps_words'],q['bad_payload_sm_words'],q['bad_payload_rf_words']),(0,0,0))
            self.assertEqual(c['actual_received_length'],19)
            self.assertEqual(checked(c['payload']).read_bytes(),b'readReg 0x00000006\n')
            self.assertEqual(c['admitted_lengths'],[19]*3);self.assertEqual(c['value'],0xcafe0006)
            self.assertTrue(c['device_access_is_host_stub']);self.assertFalse(c['saved_reply_used'])
            self.assertFalse(q['physical_dma_actual_length_contract_qualified'])

    def test_ps128_reject_then_ps127_actual_c_recovery(self):
        q=self.q[16];c=load(checked(q['legacy_recovery']));a=q['admission']
        self.assertEqual((a['ps_dropped'],a['ps_errors'],a['extra_ps_words']),(1,8,16))
        self.assertEqual(checked(c['payload']).read_bytes(),b'readReg 0x00000006\n'+b' '*108)
        self.assertEqual(c['actual_received_length'],127);self.assertEqual(c['admitted_lengths'],[127]*16)
        self.assertEqual(c['value'],0xcafe0006)

    def test_good_rf_is_byte_identical_and_bad_rf_has_available_sm_credit(self):
        expected=b''.join((0xadd1000000000000+i).to_bytes(8,'little') for i in range(1024))
        for i,root in self.roots.items():
            q=self.q[i];sm=[v.split() for v in checked(q['admitted_rf_input']).read_text().splitlines()]
            rf=[v.split() for v in checked(q['actual_rf_output']).read_text().splitlines()]
            self.assertEqual(b''.join(int(v[1],16).to_bytes(8,'little') for v in sm),expected)
            self.assertEqual(b''.join(int(v[0],16).to_bytes(8,'little') for v in rf),expected)
            self.assertEqual([int(v[3]) for v in sm],[8192]*1024)
            self.assertEqual([int(v[2]) for v in sm],[0]*1023+[1])
            self.assertEqual([int(v[1]) for v in rf],[int(n%16==15) for n in range(1024)])
            self.assertEqual(q['admission']['rf_credit_before_error'],1)
            self.assertEqual(q['bad_payload_sm_words'],0);self.assertEqual(q['bad_payload_rf_words'],0)
        for i,error in [(17,16),(18,8)]:
            a=self.q[i]['admission'];self.assertEqual((a['rf_dropped'],a['rf_errors']),(1,error))

    def test_full_fft_prefix_and_pending_c_failure_are_not_success_reused(self):
        for i,q in self.q.items():
            c=load(checked(q['fault_native']));prefix=8 if i==19 else 1
            self.assertEqual(c['final_owner_states'],[5,6,4,prefix,1,1,0]);self.assertEqual(c['stop_added_ps_callbacks'],0)
            self.assertEqual((c['source_final']['fault'],c['source_final']['pending'],c['source_final']['retired']),(1,1,prefix))
            self.assertFalse(q['hardware_accessed']);self.assertEqual(q['rf_operations'],0)
            self.assertFalse(q['new_top_ooc_cdc_or_pnr_qualified']);self.assertFalse(q['physical_25ms_or_rf_stop_qualified'])
        q=self.q[19];n=load(checked(q['normal']))
        self.assertEqual((n['owner_completion_prefixes'],n['wire_fcs_frames'],n['grid_bytes']),([8,4,12],24,97440))
        self.assertEqual((q['bank']['completed'],q['fcs_wire_frames']),([8,5,12],25))
        self.assertEqual([self.r[i]['new_fft_runs'] for i in range(14,20)],[0,0,0,0,0,1])

    def test_analyzer_rejects_extra_bad_sm_beat_and_forged_ps_length(self):
        root=self.roots[14]
        for kind in ['bad_sm_beat','wrong_ps_length']:
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as folder:
                target=Path(folder);(target/'work').mkdir()
                for name in ['ADMISSION_INPUT.json','FAULT_C_QA.json']:(target/name).write_bytes((root/name).read_bytes())
                for name in ['ADMISSION_BANK.json','FAULT_FINAL.json']:(target/'work'/name).write_bytes((root/'work'/name).read_bytes())
                if kind=='bad_sm_beat':
                    a=load(target/'work/ADMISSION_BANK.json');a['extra_sm_words']+=1;atomic_json(target/'work/ADMISSION_BANK.json',a)
                else:
                    c=load(target/'FAULT_C_QA.json');ps=load(checked(c['legacy_recovery']));ps['admitted_lengths']=[256]*3
                    atomic_json(target/'forged_ps.json',ps);c['legacy_recovery']=descriptor(target/'forged_ps.json');atomic_json(target/'FAULT_C_QA.json',c)
                with self.assertRaises(AssertionError):analyze_admission(target)
