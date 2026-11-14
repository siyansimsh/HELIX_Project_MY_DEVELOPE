"""Actual retained C transactions concurrent with full FFT and one MAC."""
from pathlib import Path
import copy,tempfile,unittest
from helix_isac.storage import PROJECT,load,checked,descriptor
from helix_isac.transport.ps_data_native import analyze_native
from helix_isac.transport.platform_mac import decode_xgmii

STAGE=PROJECT/'results/ps_data_native_validation_001'


class PsDataNativeEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        binding=load(STAGE/'ACCEPTED_MODEL.json');cls.r=load(checked(binding['receipt']));cls.q=load(checked(binding['qa']))
        cls.root=Path(binding['receipt']['path']).parent;cls.n=load(checked(cls.q['native']))

    def test_retained_c_binary_and_current_actor_are_the_executed_inputs(self):
        r,q,n,root=self.r,self.q,self.n,self.root
        self.assertEqual(r['status'],'PASS');self.assertEqual([row['returncode'] for row in r['commands']],[0]*5)
        self.assertEqual([row['name'] for row in r['commands']],['vhdl_compile','rtl_compile','elaborate','simulate','c_actor'])
        retained=load(root/'RETAINED_C_AND_A53.json');self.assertEqual(retained['binary'],n['native_binary']);checked(retained['binary'])
        self.assertEqual((root/'source_archive/tests/ps_data_native_checks.py').read_bytes(),(PROJECT/'tests/ps_data_native_checks.py').read_bytes())
        self.assertEqual((root/'source_archive/src/helix_isac/transport/ps_data_native.py').read_bytes(),(PROJECT/'src/helix_isac/transport/ps_data_native.py').read_bytes())
        self.assertFalse((root/'MODEL_HRT.bin').exists());self.assertFalse(n['saved_requests_used']);self.assertFalse(n['prebuilt_hrt_used'])

    def test_every_hrc_has_actual_hre_and_c_produced_hrt_identity(self):
        n=self.n;self.assertEqual(len(n['jobs']),8)
        for job in n['jobs']:
            request=checked(job['request']).read_bytes();hre=checked(job['envelope']).read_bytes();hrt=checked(job['packed']).read_bytes()
            actual=b''.join(int(word,16).to_bytes(8,'little') for word in checked(job['actual_hre_words']).read_text().split())
            self.assertEqual(actual,hre);self.assertEqual(hre[32:],request)
            self.assertEqual((hre[:4],hrt[:4],len(hre),len(hrt)),(b'HRE1',b'HRT1',96,96))
            self.assertEqual(int.from_bytes(hre[8:16],'little'),job['job']);self.assertEqual(hrt[8:16],hre[8:16])
            self.assertEqual(hrt[40:64],request[8:32])

    def test_real_c_target_tags_are_not_paired_by_job_number_or_timestamps(self):
        n,q=self.n,self.q;tags=[row['tag'] for row in n['direct_operations']]+[job['backend']['tag'] for job in n['jobs']]
        self.assertEqual(len(n['direct_operations']),129);self.assertEqual(sorted(tags),list(range(1,138)))
        self.assertEqual((q['actual_ps_callbacks'],q['actual_axm_targets']),(11437,137))
        self.assertNotEqual(n['jobs'][4]['backend']['tag'],n['jobs'][4]['job'])
        self.assertEqual(n['jobs'][-1]['hra_data'],12);self.assertEqual(n['banks'][-1]['words'][22:24],[12,0])

    def test_all_24_immutable_words_precede_dma_and_ack_follows_retirement(self):
        n=self.n
        for job in n['jobs']:
            segment=n['source_rows'][job['first_row']-1:job['last_row']]
            reads=[row for row in segment if row['kind']==1 and 512<=row['offset']<608]
            self.assertEqual(len(reads),24)
            self.assertTrue(all(row['owner_state_before_access']==[2,job['job']-1,1] for row in reads))
            ack=[row for row in segment if (row['kind'],row['offset'],row['value'])==(2,32,5)]
            self.assertEqual(len(ack),1);self.assertEqual(ack[0]['ack_owner_state'],[1,job['job']-1,0])
        self.assertEqual(n['supervisor'],dict(completed=8,failed_pending=0,hct_fault=0,hct_pending=0))

    def test_full_c_roundtrip_completes_while_fft_source_is_still_active(self):
        n,q=self.n,self.q;self.assertEqual(q['overlapping_control_jobs'],[6,7])
        six=n['jobs'][5];last=n['source_rows'][six['last_row']-1]['model_status']
        self.assertEqual((last['inputs'],last['selected'],last['hrt_completed'],last['input_done']),(9460,6960,6,0))
        seven=n['jobs'][6];first=n['source_rows'][seven['first_row']-1]['model_status'];last=n['source_rows'][seven['last_row']-1]['model_status']
        self.assertLess(first['inputs'],15360);self.assertGreater(first['selected'],0);self.assertGreater(last['rx_completed'],first['rx_completed'])

    def test_same_mac_wire_c_replies_and_full_grid_have_distinct_prefixes(self):
        n,q,root=self.n,self.q,self.root;frames,starts,terms=decode_xgmii((root/'work/XGMII.hex').read_text().splitlines())
        self.assertEqual(len(frames),24);self.assertEqual(q['owner_completion_prefixes'],[8,4,12])
        controls=[row for row in q['frames'] if row['owner']==0];self.assertEqual(len(controls),8)
        for row,job in zip(controls,n['jobs']):self.assertEqual(checked(row['frame']).read_bytes()[42:-4],checked(job['packed']).read_bytes()[32:])
        tap=b''.join(int(line.split()[1],16).to_bytes(8,'little') for line in (root/'work/TAP.hex').read_text().splitlines())
        self.assertEqual(checked(q['received_raw']).read_bytes(),tap);self.assertEqual(len(tap),97440)
        self.assertFalse(q['legacy_arp_sm_engine_integrated']);self.assertFalse(q['physical_25ms_or_rf_stop_qualified']);self.assertEqual(q['cb_tb_crc_evaluations'],0)

    def test_stop_probe_does_not_complete_pending_request_without_clock(self):
        b=load(STAGE/'ACCEPTED_PROBE.json');r=load(checked(b['receipt']));q=load(checked(b['qa']))
        self.assertEqual(r['status'],'PASS');self.assertEqual((q['requested_serial'],q['ready_serial'],q['stopping'],q['clock_edges']),(2,1,1,0))
        self.assertFalse(q['actual_operator_pause']);self.assertFalse(q['global_stop_marker_written'])
        failed=load(PROJECT/'results/ps_data_native_probe_001/RECEIPT.json')
        self.assertEqual(failed['status'],'FAILED');self.assertIn('Wildcard',failed['failure']);self.assertEqual(failed['new_fft_runs'],0)

    def test_forged_c_hrt_bytes_cannot_match_the_actual_mac_wire(self):
        n=copy.deepcopy(self.n);root=self.root
        with tempfile.TemporaryDirectory() as folder:
            test=Path(folder);work=test/'work';work.mkdir()
            for name in ['COUNTS.json','TARGET.tsv','AXIS.tsv','XGMII.hex']:(work/name).write_bytes((root/'work'/name).read_bytes())
            packet=bytearray(checked(n['jobs'][0]['packed']).read_bytes());packet[40]^=1;fake=test/'forged_hrt.bin';fake.write_bytes(packet)
            n['jobs'][0]['packed']=descriptor(fake)
            from helix_isac.storage import atomic_json
            atomic_json(test/'NATIVE_QA.json',n)
            with self.assertRaises(AssertionError):analyze_native(test)
