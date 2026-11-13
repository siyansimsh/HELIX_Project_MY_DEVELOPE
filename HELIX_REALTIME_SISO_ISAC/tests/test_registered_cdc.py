"""Component CDC evidence under model clocks, never deployed/RF qualification."""
import re,unittest
from helix_isac.storage import PROJECT,checked,load


def cdc_counts(path):
    return {m[0]:int(m[1]) for m in re.findall(r'^(CDC-\d+)\s+(?:Critical|Warning|Info)\s+(\d+)\s',path.read_text(),re.M)}


class RegisteredCdcEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/fault_level_cdc_005'
    code=PROJECT/'results/rxr1_synth_002'
    constrained=PROJECT/'results/rxr1_synth_003'

    def test_six_edge_cases_use_current_sources_and_terminal_tools(self):
        r=load(self.root/'FAULT_LEVEL_RECEIPT.json');self.assertEqual(r['status'],'PASS')
        o=load(checked(r['oracle']));self.assertEqual(len(o['cases']),6);self.assertEqual(r['owned_processes_after'],[])
        archive=load(checked(r['sources']))
        for row in archive['files']:
            checked(row['archive'])
            if row['original']['path'].endswith(('rxm1_datagram_cdc.sv','rxs1_status_port.sv','fault_level_cdc_tb.sv','/test-cdc-fault-levels')):
                self.assertEqual(checked(row['original']).read_bytes(),checked(row['archive']).read_bytes())
        for c in r['commands']:
            a=load(checked(c['process']));b=load(checked(c['terminal']))
            self.assertEqual(a['process_identity'],b['process_identity']);self.assertTrue(b['observed_terminal']);self.assertEqual(b['returncode'],0)

    def test_stopped_source_and_destination_resets_reach_peer_without_source_clock(self):
        rows=load(checked(load(self.root/'FAULT_LEVEL_RECEIPT.json')['oracle']))['transport']
        self.assertEqual([(rows[i]['s_faults'],rows[i]['m_faults']) for i in [2,3]],[(36,32),(32,36)])
        self.assertTrue(all(x['s_level']==x['m_level']==1 and x['peer_edges']==3 for x in rows))
        self.assertTrue(all(rows[i]['committed']==rows[i]['delivered']==0 for i in [0,2,3,4]))

    def test_fault_vector_edge_and_udp_status_source_level_remain_consistent(self):
        o=load(checked(load(self.root/'FAULT_LEVEL_RECEIPT.json')['oracle']))
        self.assertEqual((o['transport'][0]['s_faults'],o['transport'][0]['m_faults']),(34,32))
        self.assertEqual(o['transport'][1]['delivered'],(1<<64)-1)
        self.assertEqual((o['transport'][1]['s_faults'],o['transport'][1]['m_faults']),(32,40))
        self.assertEqual((o['udp']['udp_faults'],o['udp']['level'],o['udp']['rf_peer_fault']),(0x20000,1,1))
        self.assertLessEqual(o['udp']['rf_edges_after_udp_stop'],2)

    def test_critical_reduction_precedes_instance_exceptions_and_keeps_async_exports(self):
        before=cdc_counts(PROJECT/'results/rxr1_synth_001/CDC_REVIEW.rpt');after=cdc_counts(self.code/'CDC_REVIEW.rpt')
        self.assertEqual(before['CDC-10'],3);self.assertEqual(after.get('CDC-10',0),0)
        self.assertEqual(after.get('CDC-2'),4);self.assertEqual(after.get('CDC-5'),1);self.assertEqual(after.get('CDC-15'),2260)
        receipt=load(self.code/'RXR1_SYNTH_RECEIPT.json');self.assertFalse(receipt['instance_constraints_applied'])
        rows=[x.split() for x in (self.code/'ASYNC_EVENT_CELLS.tsv').read_text().splitlines()[1:]]
        self.assertEqual(len(rows),6);self.assertTrue(all(x[1:3]==['FDPE',"1'b0"] for x in rows))
        self.assertEqual((self.code/'RAM_COUNT.txt').read_text().strip(),'48')

    def test_instance_rules_preserve_five_timed_bus_groups_and_internal_sync_stages(self):
        r=load(self.constrained/'RXR1_SYNTH_RECEIPT.json');self.assertTrue(r['instance_constraints_applied'])
        script=checked(r['instance_constraints_archive']).read_text()
        self.assertNotIn('set_clock_groups',script)
        rows=[x.split() for x in (self.constrained/'INSTANCE_CONSTRAINTS.tsv').read_text().splitlines()[1:]]
        self.assertEqual(sum(x[0]=='single_bit' for x in rows),14);self.assertEqual(sum(x[0]=='bounded_bus' for x in rows),5)
        for row in rows:
            if row[0]=='bounded_bus':
                self.assertGreater(float(row[5]),0);self.assertLessEqual(float(row[5]),float(row[4])+.002)
                self.assertEqual(row[2],row[3])
        attrs=(self.constrained/'ASYNC_PROPERTIES.tsv').read_text().splitlines()[1:];self.assertEqual(len(attrs),33)
        self.assertTrue(all(x.split()[-1].lower() in ['true','1'] for x in attrs))
        counts=cdc_counts(self.constrained/'CDC_REVIEW.rpt');self.assertEqual(counts.get('CDC-10',0),0)
        self.assertEqual(counts.get('CDC-2',0),0);self.assertEqual(counts.get('CDC-5',0),0)
        self.assertFalse(r['full_cdc_qualified']);self.assertFalse(r['routed_timing_qualified'])

    def test_current_rxs1_and_host_control_preserve_identity_and_cancel(self):
        s=load(PROJECT/'results/rxs1_session_005/CROSS_LANGUAGE.json');self.assertEqual(s['status'],'PASS')
        self.assertEqual([(x['binding']['epoch'],x['binding']['first_sequence']) for x in s['bindings']],[(1,1),(1,3),(2,1)])
        self.assertEqual((s['selected_grids'],s['packets']),(4,48));self.assertFalse(s['fault_cases'][16]['ever_running'])
        h=load(PROJECT/'results/rxr1_control_008/CONTROL_QA.json');self.assertEqual(h['status'],'PASS');self.assertEqual(len(h['events']),3)
        self.assertEqual(h['counts']['new_accepted_after_mark'],0);self.assertFalse(h['crc_evaluated'])

    def test_failed_fixture_versions_are_not_six_case_passes(self):
        for n in range(1,5):
            root=PROJECT/f'results/fault_level_cdc_{n:03d}';r=load(root/'FAULT_LEVEL_RECEIPT.json')
            self.assertEqual(r['status'],'FAILED');self.assertIsNone(r['oracle'])
        diagnostic=(PROJECT/'results/fault_level_cdc_004/work/LEVEL_TIMEOUT_1.json').read_text()
        self.assertIn('"stage":2',diagnostic);self.assertIn('"m_faults":40',diagnostic)
        # The old diagnostic's idle LAST was X; retain it as raw evidence rather
        # than parsing that non-JSON X as a zero or claiming a valid packet.
        self.assertIn('"mlast":x',diagnostic)
