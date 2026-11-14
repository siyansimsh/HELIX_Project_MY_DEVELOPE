"""Same-top PS39/full FFT/three-owner/MAC artifact and tamper regressions."""
from pathlib import Path
from collections import Counter
import ast,tempfile,unittest
from helix_isac.storage import PROJECT,load,checked,descriptor
from helix_isac.transport.platform_owner import read_axis
from helix_isac.transport.platform_mac import decode_xgmii
from helix_isac.transport.ps_data_mac_validation import analyze_full

STAGE=PROJECT/'results/ps_data_mac_validation_001'


def model():
    b=load(STAGE/'ACCEPTED_MODEL.json');r=load(checked(b['receipt']));q=load(checked(b['qa']))
    original=load(checked(r['original']));root=Path(r['original']['path']).parent
    return root,r,q,original


class PsDataMacEvidenceTests(unittest.TestCase):
    def test_ten_owner_cases_preserve_all_completion_prefixes(self):
        b=load(STAGE/'ACCEPTED_OWNER.json');r=load(checked(b['receipt']));q=load(checked(b['qa']))
        old=load(checked(r['original']));self.assertEqual(old['status'],'FAILED')
        self.assertEqual([row['returncode'] for row in old['commands']],[0,0,0]);self.assertEqual(len(q['cases']),10)
        for row in q['cases']:
            value=load(checked(row['file']));checked(row['trace'])
            if value['case']==0:self.assertEqual(value['enqueued'],value['completed']);self.assertEqual(value['faults'],0)
            else:self.assertEqual(value['completed'],[0,0,1]);self.assertNotEqual(value['faults'],0)
        self.assertEqual(q['cases'][8]['observed']['faults'],132)

    def test_full_mixed_language_model_pass_and_failed_analysis_are_distinct(self):
        root,r,q,old=model();self.assertEqual(old['status'],'FAILED');self.assertIn('Event',old['failure'])
        self.assertEqual([row['returncode'] for row in old['commands']],[0,0,0,0])
        self.assertIn('RESULT PASS ps_data_mac_tb',(root/'simulate/stdout').read_text())
        self.assertEqual((r['new_tool_runs'],r['new_fft_runs']),(0,0));self.assertEqual(old['new_fft_runs'],1)
        failed=load(PROJECT/'results/ps_data_mac_model_001/RECEIPT.json')
        self.assertEqual([row['name'] for row in failed['commands']],['vhdl_compile','rtl_compile']);self.assertEqual(failed['new_fft_runs'],0)

    def test_ps_entry_reaches_all_targets_with_separate_hwe_clock_bridge(self):
        root,r,q,old=model();counts=q['counts']
        self.assertEqual((counts['ps_callbacks'],counts['axm_targets']),(2849,139))
        trace=(root/'work/PS.tsv').read_text().splitlines();self.assertEqual(len(trace),2849)
        self.assertEqual([int(line.split()[1]) for line in trace],list(range(1,2850)))
        self.assertTrue(all(line.split()[-1]=='0' for line in trace))
        clocks=q['independent_model_clock_periods_ns'];self.assertNotEqual(clocks['ctrl'],clocks['udp'])
        self.assertTrue(q['hwe_csr_control_to_udp_converter']);self.assertFalse(q['actual_c_dispatcher_used'])

    def test_every_wire_frame_matches_its_actual_mac_axis_owner(self):
        root,r,q,old=model();axis=read_axis((root/'work/AXIS.tsv').read_text().splitlines(),owner_column=True)
        frames,starts,terms=decode_xgmii((root/'work/XGMII.hex').read_text().splitlines())
        self.assertEqual(Counter(row['owner'] for row in axis),{0:1,1:4,2:12});self.assertEqual(len(frames),17)
        for wire,row in zip(frames,q['frames']):self.assertEqual(wire,checked(row['frame']).read_bytes())
        self.assertEqual(q['counts']['owner_completed'],[1,4,12]);self.assertTrue(q['rxr_stop_counts_only_rxr']);self.assertTrue(q['hwe_completion_counts_only_hrt'])

    def test_actual_received_grid_is_the_same_run_full_fft_tap(self):
        root,r,q,old=model();raw=checked(q['received_raw']).read_bytes()
        words=(root/'work/TAP.hex').read_text().splitlines();self.assertEqual(len(words),12180)
        self.assertEqual(raw,b''.join(int(line.split()[1],16).to_bytes(8,'little') for line in words));self.assertEqual(len(raw),97440)
        self.assertEqual(q['counts']['input_beats'],15360);self.assertEqual(q['counts']['selected_words'],12180)
        self.assertEqual((q['rxr_grids'],q['rxr_packets']),(1,12));self.assertEqual(q['cb_tb_crc_evaluations'],0)

    def test_actual_mac_receive_hrc_is_the_fresh_hre_payload(self):
        root,r,q,old=model();hre=b''.join(int(line,16).to_bytes(8,'little') for line in checked(q['actual_hre']).read_text().splitlines())
        self.assertEqual((len(hre),hre[:4]),(96,b'HRE1'));self.assertEqual(hre[32:],(root/'MODEL_HRC.bin').read_bytes())
        self.assertTrue(q['actual_mac_rx_hrc_to_hre']);self.assertFalse(q['legacy_arp_sm_engine_integrated'])
        self.assertFalse(q['physical_clock_reset_io_pnr_or_25ms_qualified']);self.assertFalse(q['rf_time_or_phase_coherence_qualified'])

    def test_archived_top_and_owner_match_current_rtl(self):
        root,r,q,old=model();archive=load(checked(old['source_archive']))
        for name in ['ps_data_mac_island.sv','three_stream_mac_owner.sv']:
            relative='src/helix_isac/transport/rtl/'+name
            row=next(row for row in archive['files'] if row['original']['path']==str(PROJECT/relative))
            self.assertEqual(checked(row['archive']).read_bytes(),(PROJECT/relative).read_bytes())
        for pin in old['compile_inputs']:checked(pin)
        for pin in r['inputs']:checked(pin)

    def test_modified_mac_axis_bytes_are_rejected_by_wire_comparison(self):
        root,r,q,old=model()
        with tempfile.TemporaryDirectory() as folder:
            testroot=Path(folder);work=testroot/'work';work.mkdir()
            for name in ['COUNTS.json','XGMII.hex']:(work/name).write_bytes((root/'work'/name).read_bytes())
            lines=(root/'work/AXIS.tsv').read_text().splitlines();fields=lines[0].split();fields[2]=f'{int(fields[2],16)^1:016x}';lines[0]=' '.join(fields)
            (work/'AXIS.tsv').write_text('\n'.join(lines)+'\n')
            with self.assertRaises(AssertionError):analyze_full(testroot)
