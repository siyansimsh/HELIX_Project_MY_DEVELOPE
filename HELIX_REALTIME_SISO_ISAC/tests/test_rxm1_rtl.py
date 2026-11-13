"""Isolated producer's actual XSim packets, RAM mapping and real standby stop."""
import unittest
from helix_isac.storage import PROJECT,checked,load
from helix_isac.transport.rxm1 import Packet


class RxmRtlEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/rxm1_rtl_004'

    def test_24_scenarios_have_pinned_tools_kernels_and_terminal_identities(self):
        r=load(self.root/'RXM1_RTL_RECEIPT.json');self.assertEqual(r['status'],'PASS')
        self.assertEqual(len(r['simulations'][0]['scenarios']),24);self.assertEqual(len(r['commands']),3)
        for c in r['commands']:
            proc=load(checked(c['process']));terminal=load(checked(c['terminal']))
            self.assertEqual(proc['process_identity'],terminal['process_identity']);self.assertTrue(terminal['observed_terminal']);self.assertEqual(terminal['returncode'],0)
            for pin in c['tool'].values():checked(pin)
            if c['simulation_kernel']:checked(c['simulation_kernel'])
        for pin in r['compile_inputs']+r['trace_exports']:checked(pin)

    def test_13_captured_grids_and_156_actual_rtl_datagrams_match_input_bytes(self):
        r=load(self.root/'CROSS_LANGUAGE.json');self.assertEqual((r['complete_grids'],r['packets']),(13,156))
        packets=[Packet.decode(checked(pin).read_bytes()) for pin in r['datagrams']]
        self.assertEqual(len(packets),156)
        for i,row in enumerate(r['grids']):
            selected=packets[i*12:(i+1)*12];self.assertEqual([p.index for p in selected],list(range(12)))
            self.assertEqual(checked(row['raw']).read_bytes(),b''.join(p.payload for p in selected))
            source=(self.root/f'work/input_{row["unit"]:02d}.hex').read_text().splitlines()[row['frame']*12180:(row['frame']+1)*12180]
            self.assertEqual(b''.join(int(x.split()[0],16).to_bytes(8,'little') for x in source),checked(row['raw']).read_bytes())

    def test_old_banks_keep_epoch_and_saved_raw_keeps_its_original_sha(self):
        r=load(self.root/'CROSS_LANGUAGE.json');rows=[x for x in r['grids'] if x['unit']==0]
        self.assertEqual([(x['epoch'],x['sequence']) for x in rows],[(1,1),(1,2),(1,3),(2,1),(2,2),(2,3),(2,4)])
        saved=[x for x in r['grids'] if x['source_kind']=='SAVED_RF_BYTES_THROUGH_ISOLATED_RTL'];self.assertEqual(len(saved),1)
        pin=load(self.root/'RXM1_RTL_RECEIPT.json')['saved_input'];self.assertEqual(saved[0]['raw']['sha256'],pin['sha256'])
        self.assertEqual(checked(pin).stat().st_size,97440);self.assertEqual(saved[0]['new_acquisitions'],0);self.assertFalse(saved[0]['crc_evaluated'])

    def test_tick_assertion_is_frozen_but_never_promoted_to_physical_qualification(self):
        r=load(self.root/'CROSS_LANGUAGE.json');rows=r['grids'];asserted=[]
        for row in rows:
            h=row['timing_assertions'];self.assertFalse(h['physical_time_qualified']);self.assertFalse(h['phase_coherence_qualified'])
            if h['rf_ticks'] is not None:asserted.append(row)
        self.assertEqual(len(asserted),1);self.assertEqual((asserted[0]['unit'],asserted[0]['frame']),(0,1))
        self.assertEqual(asserted[0]['timing_assertions']['rf_ticks'],0x100000009)

    def test_invalid_captures_have_no_export_and_precise_fault_status(self):
        lines=(self.root/'work/COUNTS.tsv').read_text().splitlines();names=lines[0].split()
        rows={int(line.split()[0]):dict(zip(names,map(int,line.split()))) for line in lines[1:]}
        expected={1:1,2:2,3:2,4:2,5:4,6:8,7:256,8:129,9:64,10:2,11:2,12:16,13:32,14:1,15:2,17:4,18:8}
        for u,fault in expected.items():self.assertEqual(rows[u]['faults'],fault)
        for u in [2,3,4,5,6,7,8,9,10,11,13,14,17,18]:self.assertEqual(rows[u]['out_beats'],0)
        self.assertEqual((rows[1]['issued'],rows[1]['rejected_sequence'],rows[1]['sent']),(3,3,2))
        self.assertEqual((rows[11]['aborted_sequence'],rows[11]['rejected_sequence']),(1,2))
        self.assertGreater(rows[0]['stalls'],0);self.assertGreater(rows[1]['stalls'],0)

    def test_current_ram_ports_map_to_43_blocks_and_old_mapping_failure_is_preserved(self):
        root=PROJECT/'results/rxm1_synth_002';r=load(root/'SYNTH_RECEIPT.json');self.assertEqual(r['status'],'PASS')
        self.assertEqual((root/'RAM_COUNT.txt').read_text().strip(),'43')
        self.assertEqual(checked(r['source']).read_bytes(),checked(r['archive']).read_bytes())
        for pin in r['outputs']:checked(pin)
        report=(root/'UTILIZATION.rpt').read_text();self.assertIn('| CLB LUTs*               | 1646 |',report);self.assertIn('| CLB Registers           | 2230 |',report)
        old=load(PROJECT/'results/rxm1_synth_001/SYNTH_RECEIPT.json')
        self.assertEqual(old['status'],'FAILED');self.assertEqual(old['returncode'],0)
        self.assertEqual((PROJECT/'results/rxm1_synth_001/RAM_COUNT.txt').read_text().strip(),'0')
        self.assertFalse(r['routed_timing_qualified']);self.assertFalse(r['full_cdc_qualified'])

    def test_current_module_and_scoreboard_equal_executed_archived_sources(self):
        r=load(self.root/'RXM1_RTL_RECEIPT.json');archive=load(checked(r['sources']))
        for name in ['transport/rtl/rxm1_producer.sv','tests/rtl/rxm1_producer_tb.sv','scripts/test-rxm1-rtl']:
            row=next(x for x in archive['files'] if x['original']['path'].endswith(name))
            self.assertEqual(checked(row['original']).read_bytes(),checked(row['archive']).read_bytes())

    def test_cli_stop_is_live_simulator_standby_after_one_complete_grid(self):
        root=PROJECT/'results/rxm1_rtl_stop_001';qa=load(root/'STOP_QA_RECEIPT.json')
        observation=load(checked(qa['observation']));terminal=load(checked(qa['terminal']));r=load(checked(qa['simulation']))
        self.assertEqual((qa['status'],r['status']),('PASS','STOPPED_BY_REQUEST'))
        self.assertEqual(observation['phase'],'SIMULATION_STANDBY_AFTER_FIRST_COMPLETE_GRID')
        self.assertEqual(observation['actual_live_identity'],terminal['process_identity']);self.assertTrue(terminal['observed_terminal'])
        self.assertEqual(observation['packets'],12);self.assertEqual(observation['raw_bytes'],97440)
        checked(observation['first_grid_output']);self.assertEqual(r['simulations'],[]);self.assertIsNone(r['oracle']);self.assertEqual(qa['owned_processes_after'],[])
