"""Reset-cone successor and same-run PS callback/target/wire provenance."""
from collections import Counter
from pathlib import Path
import re
import unittest
import zlib
from helix_isac.storage import PROJECT,load,checked
from helix_isac.transport.platform_mac import decode_xgmii

STAGE=PROJECT/'results/ps_control_integrated_validation_001'


def evidence(name):
    b=load(STAGE/name);r=load(checked(b['receipt']));q=load(checked(b['qa']))
    return Path(b['receipt']['path']).parent,r,q,b


class PsControlIntegratedEvidenceTests(unittest.TestCase):
    def test_current_compile_inputs_and_scoped_unit_archive_difference(self):
        # The PS128 successor makes this a frozen qualification. Retain the
        # original final source seal instead of claiming current-byte coverage.
        audit=load(PROJECT/'results/PS_CONTROL_INTEGRATED_FINAL_AUDIT_001.json');source=audit['source_sha256']
        seal=load(checked(audit['source_seal']))
        frozen={Path(row['original']['path']).relative_to(PROJECT):row['archive'] for row in seal['files'] if Path(row['original']['path']).is_relative_to(PROJECT)}
        for name in ['ACCEPTED_RESET_EXECUTION.json','ACCEPTED_EXECUTION.json','ACCEPTED_SYNTHESIS.json']:
            root,r,q,b=evidence(name);a=load(checked(r['source_archive']))
            self.assertEqual(r['status'],'PASS')
            self.assertEqual(set(source)-set(a['source_sha256']),{'HELIX_REALTIME_SISO_ISAC/tests/test_ps_control_integrated.py'})
            changed=[n for n,v in a['source_sha256'].items() if source[n]!=v]
            self.assertEqual(changed,['HELIX_REALTIME_SISO_ISAC/tests/rtl/ps_control_integrated_tb.sv'] if name=='ACCEPTED_RESET_EXECUTION.json' else [])
            for pin in r['compile_inputs']:
                path=checked(pin)
                if path.is_relative_to(root/'source_archive'):
                    self.assertEqual(path.read_bytes(),checked(frozen[path.relative_to(root/'source_archive')]).read_bytes())
            for cmd in r['commands']:
                self.assertEqual(cmd['returncode'],0)
                self.assertEqual(load(checked(cmd['process']))['process_identity'],load(checked(cmd['terminal']))['process_identity'])

    def test_queued_reset_is_fenced_before_control_has_ever_clocked(self):
        root,r,q,b=evidence('ACCEPTED_RESET_EXECUTION.json')
        self.assertEqual(q['scenarios'],18)
        for i in [16,17]:
            c=q['counts'][i];self.assertEqual(c['faults'],1)
            self.assertEqual(c['lane0'],dict(aw=0,w=0,ar=0,b=0,r=0,effects=0))
            self.assertEqual(c['lane1'],dict(aw=0,w=0,ar=0,b=0,r=0,effects=0))
            self.assertEqual(c['source_r'],1 if i==16 else 2)

    def test_all_ps_callbacks_have_exact_source_and_target_handshakes(self):
        root,r,q,b=evidence('ACCEPTED_EXECUTION.json');n=load(checked(b['native']))
        self.assertEqual(q['actual_ps_callback_transactions'],2348)
        count=0
        for case,native in zip(q['cases'],n['cases']):
            observed={}
            for line in checked(case['trace']).read_text().splitlines():
                side,serial,kind,address,data,aux=line.split();key=(int(serial),side,kind)
                self.assertNotIn(key,observed);observed[key]=(int(address,16),int(data,16),int(aux,16))
            expected=set()
            for row in native['source_rows']:
                if row['kind'] not in [1,2,8,9]:continue
                count+=1;lane=0 if row['kind'] in [8,9] else 1;write=row['kind'] in [2,9]
                for side in ['P','T'+str(lane)]:
                    address=row['offset']+(4096*lane if side=='P' else 0)
                    keys=['AW','W','B'] if write else ['AR','R']
                    expected.update((row['serial'],side,k) for k in keys)
                    self.assertEqual(observed[row['serial'],side,keys[0]],(address,0,0))
                    if write:
                        self.assertEqual(observed[row['serial'],side,'W'],(0,row['value'],15))
                        self.assertEqual(observed[row['serial'],side,'B'],(0,0,row['response']))
                    else:self.assertEqual(observed[row['serial'],side,'R'],(0,row['data'],row['response']))
            self.assertEqual(set(observed),expected)
        self.assertEqual(count,2348)

    def test_actual_fcs_frames_contain_current_same_job_hrt_payloads(self):
        root,r,q,b=evidence('ACCEPTED_EXECUTION.json');n=load(checked(b['native']));total=0
        for c in n['cases']:
            frames,starts,terms=decode_xgmii((root/f'work/JOINT_MAC_{c["case"]}.hex').read_text().splitlines())
            sent=[j for j in c['jobs'] if j['wire_reply']];self.assertEqual(len(frames),len(sent))
            for frame,job in zip(frames,sent):
                self.assertEqual(frame[-4:],zlib.crc32(frame[:-4]).to_bytes(4,'little'))
                self.assertEqual(frame[42:-4],checked(job['packed']).read_bytes()[32:])
            total+=len(frames)
        self.assertEqual(total,9)
        self.assertEqual((q['fresh_hrc_requests'],q['actual_hre_received'],q['actual_axm_transactions'],q['successful_control_transactions']),(12,11,10,8))

    def test_reset_cone_ooc_has_no_user_cut_and_no_internal_violation(self):
        root,r,q,b=evidence('ACCEPTED_SYNTHESIS.json')
        self.assertEqual((q['clb_luts'],q['registers'],q['blackboxes']),(136,580,0))
        timing=checked(q['timing']).read_text();self.assertIn('All user specified timing constraints are met.',timing)
        self.assertNotIn('Slack (VIOLATED)',timing);self.assertNotIn('ctrl_warm_reset_reg/PRE',timing)
        cdc=checked(q['cdc']).read_text();self.assertRegex(cdc,r'CDC-3\s+Info\s+8')
        self.assertIsNone(re.search(r'^CDC-\d+\s+(Critical|Warning)',cdc,re.M))
        command=load(checked(r['commands'][0]['command']))['argv'];script=Path(command[-1]).read_text()
        for forbidden in ['set_false_path','set_clock_groups','set_max_delay','set_multicycle_path']:self.assertNotIn(forbidden,script)
        self.assertFalse(q['physical_cdc_reset_or_timing_qualified'])

    def test_same_run_irq_and_completed_write_fault_do_not_become_retries(self):
        root,r,q,b=evidence('ACCEPTED_EXECUTION.json');n=load(checked(b['native']))
        self.assertEqual([c['meta']['ps_irq'] for c in q['cases']],[0,0,0,0,1])
        self.assertTrue(all(c['meta']['bridge_faults']==0 for c in q['cases']))
        txn=load(checked(q['transaction_qa']));bad=txn['cases'][4]
        self.assertEqual((bad['counts']['original_writes'],bad['wire_frames']),(1,0))
        self.assertEqual(n['cases'][4]['supervisor'],dict(completed=0,failed_pending=1,hct_fault=1,hct_pending=0))
        self.assertFalse(q['actual_dma_mmio_irq_or_firmware_executed'])

    def test_historical_bindings_and_failed_compile_are_kept(self):
        base=load(STAGE/'BASELINE.json');prior=load(checked(base['prior_audit']))
        for key in ['execution','synthesis','synthesis_review']:checked(prior[key])
        r=load(PROJECT/'results/ps_control_integrated_001/RECEIPT.json')
        self.assertEqual(r['status'],'FAILED');self.assertEqual(r['commands'][-1]['name'],'rtl_compile')
        self.assertEqual(r['commands'][-1]['returncode'],1)
        self.assertIn('already implicitly declared',checked(r['commands'][-1]['stdout']).read_text())
        old=PROJECT/'results/ps_control_fabric_synth_002/TIMING.rpt'
        self.assertIn('Slack (VIOLATED)',old.read_text())

    def test_retained_c_and_model_deadline_keep_hardware_scope_open(self):
        root,r,q,b=evidence('ACCEPTED_EXECUTION.json')
        retained=load(checked(b['retained']))
        for key in ['binary','a53','previous_15_cases','a53_symbols']:checked(retained[key])
        for key in ['new_c_builds','new_a53_builds','new_synthesis_runs','new_fft_runs','new_cb_tb_crc_evaluations']:self.assertEqual(r[key],0)
        self.assertTrue(r['ps_control_fabric_integrated']);self.assertTrue(q['full_same_transaction_rx_hds_mac_closure'])
        self.assertEqual((q['source_clock_ns'],q['control_clock_ns']),(10,6.4))
        for key in ['upstream_128bit_conversion_included','physical_base_assigned','formal_soc_mounted','physical_clock_reset_io_or_pnr_qualified','physical_25ms_or_rf_stop_qualified','hardware_accessed']:self.assertFalse(q[key])
