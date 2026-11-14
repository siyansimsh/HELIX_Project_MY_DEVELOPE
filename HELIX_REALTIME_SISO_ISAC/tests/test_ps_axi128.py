"""Saved vendor conversion, full-address decode, byte-lane and reset evidence."""
from pathlib import Path
import re
import unittest
from helix_isac.storage import PROJECT,load,checked

STAGE=PROJECT/'results/ps_axi128_validation_001'


def evidence(name):
    b=load(STAGE/name);r=load(checked(b['receipt']));q=load(checked(b['qa']))
    return Path(b['receipt']['path']).parent,r,q,b


def qualified_bytes(relative):
    # Once sealed, this phase remains a historical qualification. Future RTL
    # successors must supply their own current-byte evidence.
    audit=PROJECT/'results/PS_AXI128_FINAL_AUDIT_001.json'
    if not audit.exists():return (PROJECT/relative).read_bytes()
    a=load(audit);seal=load(checked(a['source_seal']))
    row=next(x for x in seal['files'] if x['original']['path']==str(PROJECT/relative))
    return checked(row['archive']).read_bytes()


def trace(case):
    root,r,q,b=evidence('ACCEPTED_EXECUTION.json')
    return [line.split() for line in checked(q['trace_files'][case]).read_text().splitlines()]


class PsAxi128EvidenceTests(unittest.TestCase):
    def test_compiled_project_bytes_and_command_waits_are_pinned(self):
        for name in ['ACCEPTED_EXECUTION.json','ACCEPTED_SYNTHESIS.json']:
            root,r,q,b=evidence(name);self.assertEqual(r['status'],'PASS')
            for pin in r['compile_inputs']:
                path=checked(pin)
                if path.is_relative_to(root/'source_archive'):
                    self.assertEqual(path.read_bytes(),qualified_bytes(path.relative_to(root/'source_archive')))
            for cmd in r['commands']:
                self.assertEqual(cmd['returncode'],0)
                self.assertEqual(load(checked(cmd['process']))['process_identity'],load(checked(cmd['terminal']))['process_identity'])

    def test_reference_widths_and_conversion_parameters_match_generated_ip(self):
        b=load(STAGE/'ACCEPTED_IP.json');g=load(checked(b['generated']));q=load(checked(b['qa']))
        ref=load(checked(q['reference']));h=ref['hpm1']
        self.assertEqual([h[k] for k in ['PROTOCOL','DATA_WIDTH','ADDR_WIDTH','ID_WIDTH','AWUSER_WIDTH','ARUSER_WIDTH']],['AXI4','128','40','16','16','16'])
        self.assertEqual(g['cores']['helix_ps128_dw']['settings']['SI_ID_WIDTH'],16)
        self.assertEqual(g['cores']['helix_ps128_pc']['settings']['TRANSLATION_MODE'],2)
        for pin in g['files']:checked(pin)
        self.assertFalse(ref['deployed_boot_identity_proven']);self.assertFalse(ref['physical_base_assigned'])

    def test_independent_projection_has_precise_completion_denominators(self):
        b=load(STAGE/'ACCEPTED_ANALYSIS.json');q=load(checked(b['analysis']));checked(q['method'])
        c=q['counts']
        self.assertEqual((c['completed_jobs'],c['explicit_ps_reset_aborted_jobs']),(32,1))
        self.assertEqual((c['source_write_jobs'],c['source_read_jobs_completed'],c['source_b_beats'],c['source_r_beats']),(12,20,12,24))
        self.assertEqual((c['target_write_transactions'],c['target_read_transactions'],c['target_nonzero_strobe_transactions'],c['target_zero_strobe_noops'],c['target_slverr_writes']),(14,24,12,2,1))
        self.assertTrue(q['saved_trace_only']);self.assertEqual(q['new_experiments'],0)

    def test_narrow_writes_and_readbacks_preserve_adjacent_csr_state(self):
        root,r,q,b=evidence('ACCEPTED_EXECUTION.json');c=q['cases'][0]
        self.assertEqual((c['jobs'],c['nonzero_writes'],c['bridge_faults'],c['hwe_fatal']),(16,[5,3],0,0))
        rows=trace(0)
        for job,side,value in [(8,'T1',0x89abcdef),(9,'T1',0x12345678),(15,'T0',12),(16,'T0',101)]:
            read=next(row for row in rows if row[:3]==[side,str(job),'R'])
            self.assertEqual(int(read[4],16),value)
        for row in rows:
            if row[0]=='P' and row[2] in ['AW','AR']:self.assertGreaterEqual(int(row[6],16),0xf100)

    def test_wide_and_narrow_bursts_keep_id_length_and_noop_strobes(self):
        root,r,q,b=evidence('ACCEPTED_EXECUTION.json');c=q['cases'][1];rows=trace(1)
        wide=[row for row in rows if row[:3]==['P','1','R']]
        narrow=[row for row in rows if row[:3]==['P','2','R']]
        self.assertEqual([int(row[6],16) for row in wide],[0xffff]*2)
        self.assertEqual([int(row[6],16) for row in narrow],[0xaaaa]*4)
        self.assertEqual([int(row[5],16)>>2 for row in wide],[0,1])
        self.assertEqual([int(row[5],16)>>2 for row in narrow],[0,0,0,1])
        self.assertEqual(c['writes'],[0,5]);self.assertEqual(c['nonzero_writes'],[0,3]);self.assertEqual(c['hwe_fatal'],0)

    def test_full_address_guard_rejects_alias_before_target_access(self):
        root,r,q,b=evidence('ACCEPTED_EXECUTION.json');rows=trace(2)
        for job in [1,2,3,4]:self.assertFalse(any(row[0].startswith('T') and row[1]==str(job) for row in rows))
        high=next(row for row in rows if row[:3]==['L','1','AR'])
        self.assertEqual(int(high[3],16),0x01b0020000)
        mapping=load(checked(q['test_mapping']))
        self.assertFalse(mapping['reference_overlap']);self.assertFalse(mapping['physical_base_assigned'])
        self.assertEqual(q['cases'][2]['reads'],[1,0])

    def test_partial_strobe_and_stopped_reset_are_faults_without_replay(self):
        root,r,q,b=evidence('ACCEPTED_EXECUTION.json')
        self.assertEqual([c['bridge_faults'] for c in q['cases']],[0,0,0,0,1,1])
        self.assertEqual(q['cases'][3]['hwe_fatal'],2)
        for i in [4,5]:self.assertEqual(q['cases'][i]['writes']+q['cases'][i]['reads'],[0,0,0,0])
        rows=trace(5);self.assertFalse(any(row[:3]==['P','1','R'] for row in rows))
        self.assertEqual(next(row[6] for row in rows if row[:3]==['P','2','R']),'9444')

    def test_ooc_and_offline_scope_do_not_claim_soc_or_firmware(self):
        root,r,q,b=evidence('ACCEPTED_SYNTHESIS.json')
        self.assertEqual((q['clb_luts'],q['registers'],q['bram'],q['dsps'],q['blackboxes']),(1550,2088,0,0,0))
        timing=checked(q['timing']).read_text();self.assertIn('All user specified timing constraints are met.',timing);self.assertNotIn('Slack (VIOLATED)',timing)
        cdc=checked(q['cdc']).read_text();self.assertRegex(cdc,r'CDC-3\s+Info\s+8');self.assertIsNone(re.search(r'^CDC-\d+\s+(Critical|Warning)',cdc,re.M))
        self.assertFalse(q['downstream_axm_hwe_synthesized']);self.assertFalse(q['physical_cdc_reset_io_or_timing_qualified'])
        root,r,q,b=evidence('ACCEPTED_EXECUTION.json')
        for key in ['full_same_transaction_rx_hds_mac_closure','axi_user_security_qualified','physical_base_assigned','formal_soc_mounted','actual_ps_or_firmware_executed','physical_cdc_reset_or_timing_or_25ms_qualified']:self.assertFalse(q[key])
        failed=load(PROJECT/'results/ps_axi128_ip_001/RECEIPT.json');self.assertEqual(failed['status'],'FAILED')
        self.assertIn('does not exist',checked(failed['commands'][0]['stderr']).read_text())
