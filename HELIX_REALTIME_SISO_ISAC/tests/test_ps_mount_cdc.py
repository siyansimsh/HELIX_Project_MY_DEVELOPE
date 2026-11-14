"""Mapped-bit CDC review and actual copied-IP generation evidence."""
from pathlib import Path
import json,re,tempfile,unittest
from helix_isac.storage import PROJECT,load,checked,descriptor
from helix_isac.transport.ip_copy import isolated_xci,verify_isolated_xci
from helix_isac.transport.ps_mount_cdc_review import classify_fifo_warnings

STAGE=PROJECT/'results/ps_mount_cdc_validation_001'
REVIEW=PROJECT/'results/ps_mount_cdc_review_001'


def analysis():
    b=load(STAGE/'ACCEPTED_REVIEW_ANALYSIS.json')
    return load(checked(b['receipt'])),load(checked(b['qa'])),load(checked(b['classification']))


def generation():
    b=load(STAGE/'ACCEPTED_COPIED_IP.json');return load(checked(b['receipt'])),load(checked(b['qa']))


def rows(name):return [line.split('\t') for line in (REVIEW/name).read_text().splitlines()[1:]]


class PsMountCdcEvidenceTests(unittest.TestCase):
    def test_original_tool_success_analysis_failure_remains_separate(self):
        r,q,c=analysis();old=load(checked(r['previous_failed_receipt']))
        self.assertEqual(old['status'],'FAILED');self.assertEqual(old['commands'][0]['returncode'],0)
        self.assertEqual(load(REVIEW/'RUNNER_RECEIPT.json')['worker_returncode'],1)
        self.assertTrue(r['previous_failed_receipt_unchanged']);self.assertEqual(r['new_vivado_runs'],0)
        self.assertFalse(r['rtl_rerun']);self.assertEqual(q['cdc_warnings'],{'CDC-6':1,'CDC-15':12})
        for pin in r['saved_report_inputs']:checked(pin)

    def test_every_destination_is_timed_or_a_real_constant_including_aliases(self):
        r,q,c=analysis();bits=rows('SOURCE_BIT_PATHS.tsv');dest=rows('BUNDLE_DESTINATIONS.tsv')
        self.assertEqual((len(bits),len(dest)),(2932,3679));self.assertEqual(len({row[2] for row in bits}),2932)
        self.assertEqual({row[2] for row in bits},{row[1] for row in dest if row[5]=='REGISTER'})
        self.assertEqual(sum(row[5]=='GND' for row in dest),747)
        # Merged source bits retain this hierarchy. One actual FF can feed
        # multiple destination bits; a different hierarchy is not required.
        for bundle,expected_destinations,expected_sources in [('island/observer/snapshots/response_cdc',648,625),
                ('island/receiver/session/control/rf_bank',659,645)]:
            group=[row for row in bits if row[0]==bundle]
            self.assertEqual(len(group),expected_destinations)
            self.assertEqual(len({row[1] for row in group}),expected_sources)
            self.assertGreater(len({row[2] for row in group}),len({row[1] for row in group}))

    def test_effective_budgets_and_bus_skew_are_real_6_4ns_paths(self):
        bounds=rows('BUNDLE_BOUNDS.tsv');bits=rows('SOURCE_BIT_PATHS.tsv')
        self.assertEqual(len(bounds),16);self.assertEqual({float(row[5]) for row in bounds},{6.4})
        self.assertEqual({float(row[5]) for row in bits},{6.4});self.assertGreater(min(float(row[6]) for row in bits),0)
        bus=(REVIEW/'BUS_SKEW.rpt').read_text();self.assertNotIn('VIOLATED',bus)
        self.assertEqual([float(value) for value in re.findall(r'^Requirement:\s*([-0-9.]+)ns',bus,re.M)],[6.4]*16)
        self.assertNotRegex((REVIEW/'APPLIED_CONSTRAINTS.xdc').read_text(),r'(?m)^set_(?:max_delay|bus_skew).* (?:1000|3003)\.0+$')

    def test_gray_is_the_exact_two_stage_bus_and_reset_scope_is_explicit(self):
        r,q,c=analysis();self.assertEqual(c['gray_normal_transitions_checked'],8192)
        self.assertTrue(c['gray_increment_wrap_included']);self.assertTrue(c['gray_two_stage_receivers'])
        gray=[row for row in c['warnings'] if row['rule']=='CDC-6'];self.assertEqual(len(gray),1)
        self.assertEqual(gray[0]['depth'],2);self.assertTrue(gray[0]['source'].endswith('/rd_ptr_gray_reg_reg[11:0]/C'))
        self.assertFalse(c['reset_transitions_covered_by_gray_invariant']);self.assertFalse(c['physical_reset_placement_metastability_or_full_cdc_qualified'])
        self.assertEqual(checked(r['fifo_source']),checked(c['fifo_compiled_source']))

    def test_frame_pointer_is_held_ce_data_and_all_warnings_remain_visible(self):
        r,q,c=analysis();self.assertTrue(c['frame_pointer_uses_update_ack_hold_and_ce'])
        self.assertFalse(c['frame_pointer_marked_async_reg']);self.assertEqual(len(c['warnings']),13)
        self.assertEqual(sum(row['rule']=='CDC-15' for row in c['warnings']),12)
        self.assertEqual((q['new_user_waivers'],c['new_waivers']),(0,0));self.assertTrue(q['all_cdc_warnings_retained'])
        self.assertFalse(q['new_clock_group_exceptions']);self.assertEqual(len(rows('ASYNC_PROPERTIES.tsv')),33)

    def test_logic_init_and_original_mount_are_preserved_without_physical_claim(self):
        r,q,c=analysis();self.assertEqual(sorted(checked(q['primitives_before']).read_text().splitlines()),sorted(checked(q['primitives_after']).read_text().splitlines()))
        old=load(checked(r['previous_failed_receipt']));original=old['pins'][2]
        self.assertEqual(descriptor(checked(original))['sha256'],descriptor(REVIEW/'INPUT.dcp')['sha256'])
        self.assertFalse(q['physical_clock_reset_io_or_timing_qualified']);self.assertFalse(q['formal_soc_mounted'])
        self.assertFalse(q['resynthesized']);self.assertFalse(q['original_p3_opened'])

    def test_three_real_ip_generations_stay_inside_the_new_result_root(self):
        r,q=generation();root=Path(r['qa']['path']).parent
        self.assertEqual((r['status'],r['commands'][0]['returncode']),('PASS',0));self.assertEqual(len(q['copies']),3)
        self.assertEqual(len(q['generated_files']),34)
        for binding,verified in zip(q['copies'],q['verified']):
            checked(binding['original']);checked(binding['preimage'])
            current=json.loads(checked(verified['copy_after_tool']).read_text(),strict=False)['ip_inst']
            self.assertEqual(current['parameters']['component_parameters'],binding['component_parameters'])
            self.assertTrue(all(Path(path).is_relative_to(root) for path in verified['resolved_output_directories']))
        for pin in q['generated_files']:self.assertTrue(checked(pin).is_relative_to(root))
        self.assertTrue(q['escaped_directory_inventory_unchanged']);self.assertTrue(q['original_generated_outputs_and_23_prior_post_hashes_unchanged'])
        self.assertFalse(list(root.rglob('*.dcp')));self.assertEqual(r['new_synthesis_runs'],0)
        for pin in r['pins']:checked(pin)

    def test_runtime_outputdir_escape_is_rejected_even_when_gen_directory_is_local(self):
        r,q=generation();original=checked(q['copies'][2]['original'])
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);binding=isolated_xci(original,root/'ip/core.xci',root)
            copied=Path(binding['copy']['path']);data=json.loads(copied.read_text())
            data['ip_inst']['parameters']['runtime_parameters']['OUTPUTDIR']=[{'value':'../../../outside'}]
            copied.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'output escaped'):verify_isolated_xci(binding,root)

    def test_warning_with_a_different_source_cannot_be_accepted_by_count(self):
        r,q,c=analysis();text=(REVIEW/'CDC_REVIEW.rpt').read_text().replace('rd_ptr_gray_reg_reg[11:0]/C','wrong_pointer_reg[11:0]/C')
        with self.assertRaises(AssertionError):classify_fifo_warnings(text,rows('SOURCE_BIT_PATHS.tsv'),rows('ASYNC_PROPERTIES.tsv'),checked(r['fifo_source']))

    def test_copy_outside_root_and_component_parameter_drift_are_rejected(self):
        r,q=generation();original=checked(q['copies'][2]['original'])
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            with self.assertRaises(ValueError):isolated_xci(original,root.parent/'outside-copy.xci',root)
            binding=isolated_xci(original,root/'ip/core.xci',root);path=Path(binding['copy']['path']);data=json.loads(path.read_text())
            data['ip_inst']['parameters']['component_parameters']['DATA_WIDTH'][0]['value']='64';path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'component parameters changed'):verify_isolated_xci(binding,root)
