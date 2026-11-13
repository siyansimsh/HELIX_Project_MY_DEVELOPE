"""Complete assembly resource/endpoint evidence; retain unqualified behavior."""
from pathlib import Path
from collections import Counter
import copy,unittest,zipfile,xml.etree.ElementTree as ET
from helix_isac.storage import PROJECT,load,checked
from helix_isac.transport.legacy_assembly_analysis import classify_links


class LegacyAssemblyEvidenceTests(unittest.TestCase):
    stage=PROJECT/'results/legacy_assembly_validation_001'
    def binding(self):return load(self.stage/'ACCEPTED_EXECUTIONS.json')
    def qa(self):return load(checked(self.binding()['accepted_saved_analysis']))
    def query(self):return Path(self.qa()['query_root'])

    def test_mapped_resources_survive_query_failure_without_resynthesis(self):
        b=self.binding();failed=load(checked(b['original_failed_execution']));q=self.qa()
        self.assertEqual(failed['status'],'FAILED');self.assertIn('endpoints not connected',failed['failure'])
        self.assertEqual(len(failed['commands']),1);self.assertEqual(failed['commands'][0]['returncode'],1)
        self.assertEqual((q['clb_luts'],q['registers'],q['block_ram_tiles'],q['dsp'],q['blackboxes']),(11148,13368,26,0,0))
        original=checked(b['original_dcp'])
        with zipfile.ZipFile(original)as archive:
            self.assertEqual(ET.fromstring(archive.read('dcp.xml')).find('Top').get('Name'),'legacy_return_assembly_candidate')
        query=load(checked(b['read_only_query']));self.assertEqual(query['status'],'PASS');self.assertFalse(query['resynthesized'])
        inp=load(self.query()/'INPUT_BINDING.json');self.assertEqual(inp['original'],b['original_dcp'])
        self.assertEqual(inp['copy']['sha256'],b['original_dcp']['sha256']);checked(inp['copy'])
        self.assertEqual([p.name for p in self.query().glob('*.dcp')],['INPUT.dcp'])

    def test_top_is_exact_five_instance_composition_with_explicit_reset_boundaries(self):
        d=load(checked(self.binding()['derivation']));source=checked(d['generated']).read_text()
        self.assertEqual(len(d['instances']),5);self.assertEqual(len(d['ports']),102)
        for row in d['instances']:
            body=row['preimage']
            for before,after in row['substitutions']:body=body.replace(before,after,1)
            self.assertEqual(body,row['generated']);self.assertEqual(source.count(body),1)
        self.assertNotIn('tx_allow',source);self.assertNotIn('return_allow',source)
        self.assertIn('.rx_rst(!rx_resetn)',source);self.assertIn('.rf_aresetn(rf_resetn)',source)
        self.assertFalse(self.qa()['behavioral_assembly_tested'])

    def test_full_denominator_keeps_nets_aliases_constants_and_unused_last_separate(self):
        q=self.qa();classes=q['link_class_counts']
        self.assertEqual(q['mapped_link_bits'],1043);self.assertEqual(q['mapped_link_groups'],67)
        self.assertEqual(classes['SHARED_PHYSICAL_NET'],968)
        self.assertEqual(classes['PRUNED_ALIAS_SAME_ACTUAL_UDP_DATA_DRIVER'],64)
        self.assertEqual(classes['PRUNED_ALIAS_ACTUAL_UDP_LAST_DRIVER'],1)
        self.assertEqual(classes['CONSTANT_DESTINATION_VCC_PRUNED_SOURCE_ALIAS'],8)
        self.assertEqual(classes['CONSTANT_DESTINATION_GND_PRUNED_SOURCE_ALIAS'],1)
        unused=[r for r in q['link_classes']if r['classification'].startswith('UNUSED_')]
        self.assertEqual(len(unused),1);self.assertEqual(unused[0]['group'],'RF_UPLOAD_LAST')
        self.assertEqual(unused[0]['observed_destination_drivers'],'GND/G:GND')
        self.assertNotEqual(unused[0]['observed_source_drivers'],unused[0]['observed_destination_drivers'])

    def test_unexplained_missing_path_or_wrong_constant_is_rejected(self):
        root=Path(self.qa()['execution_root']);rtl=root/'source_archive/src/helix_isac/transport/rtl'
        rows=[line.split()for line in(self.query()/'ASSEMBLY_CONNECTIONS.tsv').read_text().splitlines()[1:]]
        for group in ['RX_DATA','HRE_KEEP','PS_RX_DATA']:
            mutated=copy.deepcopy(rows);row=next(r for r in mutated if r[0]==group)
            if group=='RX_DATA':row[3:]=['NONE','NO_SHARED_NET','NONE','NONE']
            elif group=='HRE_KEEP':row[6]='GND/G:GND'
            else:row[6]='unrelated/Q:FDRE'
            with self.assertRaises(AssertionError):classify_links(mutated,rtl)

    def test_every_active_register_or_bram_clock_pin_has_one_declared_model_clock(self):
        q=self.qa();rows=[r.split()for r in(self.query()/'ASSEMBLY_CLOCK_PINS.tsv').read_text().splitlines()[1:]]
        self.assertEqual(len(rows),13426);self.assertEqual(q['clock_pins'],len(rows))
        self.assertEqual(Counter(r[2]for r in rows),dict(udp_model=12796,rx_model=470,rf_model=160))
        for cell,pin,clock in rows:
            if cell.startswith(('return_path/','shared_rx/','legacy/')):self.assertEqual(clock,'udp_model')
            elif cell.startswith('sm/'):self.assertIn(clock,['udp_model','rf_model'])
            elif cell.startswith('mac/'):self.assertIn(clock,['udp_model','rx_model'])
            else:self.fail(cell)

    def test_reset_fanout_and_open_cdc_timing_issues_are_not_promoted_to_closure(self):
        rows=[r.split()for r in(self.query()/'ASSEMBLY_RESET_ENDPOINTS.tsv').read_text().splitlines()[1:]]
        self.assertEqual(len(rows),8947);self.assertEqual(Counter(r[0]for r in rows),dict(resetn=8808,rx_resetn=113,rf_resetn=26))
        q=self.qa();self.assertEqual({r['rule']:r['count']for r in q['cdc_summary']},{'CDC-2':7,'CDC-3':5,'CDC-5':2,'CDC-6':8,'CDC-15':12})
        prefix=load(checked(self.binding()['resource_prefix']))
        self.assertEqual(prefix['initial_setup_failing_endpoints'],41);self.assertEqual(prefix['initial_wns_ns'],-0.327)
        self.assertIn('KEEP16',prefix['critical_netlist_warning'])
        for key in ['behavioral_assembly_tested','full_cdc_qualified','physical_clock_reset_or_timing_qualified','place_route_performed','cpu_or_actual_firmware_included','fft_or_decoder_included','hardware_accessed']:
            self.assertFalse(q[key])

    def test_exact_compiled_inputs_and_saved_analysis_methods_are_retained(self):
        b=self.binding();root=Path(self.qa()['execution_root']);r=load(checked(b['original_failed_execution']))
        for pin in r['compile_inputs']:
            p=checked(pin)
            if p.is_relative_to(root/'source_archive'):self.assertEqual(p.read_bytes(),(PROJECT/p.relative_to(root/'source_archive')).read_bytes())
        methods=load(checked(b['methods']))
        for m in methods['methods']:self.assertEqual(checked(m['current']).read_bytes(),checked(m['archive']).read_bytes())
        self.assertEqual(self.qa()['analysis_method']['sha256'],methods['methods'][0]['archive']['sha256'])
        for key in ['original_failed_execution','read_only_query']:
            r=load(checked(b[key]));commands=r['commands']if'commands'in r else[r['tool_execution']]
            for c in commands:
                self.assertEqual(load(checked(c['process']))['process_identity'],load(checked(c['terminal']))['process_identity'])


if __name__=='__main__':unittest.main()
