"""Exact same-run vendor AXI128/Lite/CSR/HRE/HRA/MAC and IPC stop evidence."""
from pathlib import Path
import unittest
import zlib
from helix_isac.storage import PROJECT,load,checked
from helix_isac.transport.platform_mac import decode_xgmii

STAGE=PROJECT/'results/ps_axi128_integrated_validation_001'


def evidence():
    b=load(STAGE/'ACCEPTED_EXECUTION.json');r=load(checked(b['receipt']));q=load(checked(b['qa']));n=load(checked(b['native']))
    return Path(b['receipt']['path']).parent,r,q,n,b


def qualified_bytes(relative):
    audit=PROJECT/'results/PS_AXI128_INTEGRATED_FINAL_AUDIT_001.json'
    if not audit.exists():return (PROJECT/relative).read_bytes()
    seal=load(checked(load(audit)['source_seal']))
    row=next(x for x in seal['files'] if x['original']['path']==str(PROJECT/relative))
    return checked(row['archive']).read_bytes()


class PsAxi128IntegratedEvidenceTests(unittest.TestCase):
    def test_compiled_inputs_and_all_tool_wait_identities_are_exact(self):
        root,r,q,n,b=evidence();self.assertEqual(r['status'],'PASS')
        self.assertEqual(len(r['commands']),5)
        for pin in r['pins']+r['compile_inputs']:checked(pin)
        for pin in r['compile_inputs']:
            path=checked(pin)
            if path.is_relative_to(root/'source_archive'):
                self.assertEqual(path.read_bytes(),qualified_bytes(path.relative_to(root/'source_archive')))
        for cmd in r['commands']:
            self.assertEqual(cmd['returncode'],0)
            self.assertEqual(load(checked(cmd['process']))['process_identity'],load(checked(cmd['terminal']))['process_identity'])

    def test_all2348_callbacks_match_source_lite_target_and_valid_byte_lane(self):
        root,r,q,n,b=evidence();count=0
        self.assertEqual(q['actual_ps_callback_transactions'],2348)
        for case,native in zip(q['cases'],n['cases']):
            observed={}
            for line in checked(case['trace']).read_text().splitlines():
                side,serial,kind,address,data,aux,identity=line.split();key=(int(serial),side,kind)
                self.assertNotIn(key,observed);observed[key]=(int(address,16),int(data,16),int(aux,16),int(identity,16))
            expected=set()
            for row in native['source_rows']:
                if row['kind'] not in [1,2,8,9]:continue
                count+=1;lane=0 if row['kind'] in [8,9] else 1;write=row['kind'] in [2,9]
                absolute=0xb0020000+4096*lane+row['offset'];identity=(0xfff0+row['serial'])&65535;shift=(absolute&15)*8
                kinds=['AW','W','B'] if write else ['AR','R']
                for side in ['P','L','T'+str(lane)]:expected.update((row['serial'],side,k) for k in kinds)
                a=observed[row['serial'],'P',kinds[0]];self.assertEqual(a,(absolute,0,2,identity))
                self.assertEqual(observed[row['serial'],'L',kinds[0]][0],absolute)
                self.assertEqual(observed[row['serial'],'T'+str(lane),kinds[0]][0],row['offset'])
                for side in ['L','T'+str(lane)]:
                    if write:
                        self.assertEqual(observed[row['serial'],side,'W'][1:3],(row['value'],15))
                        self.assertEqual(observed[row['serial'],side,'B'][2],row['response'])
                    else:self.assertEqual(observed[row['serial'],side,'R'][1:3],(row['data'],row['response']))
                if write:
                    w=observed[row['serial'],'P','W'];self.assertEqual(w[1]>>shift&0xffffffff,row['value']);self.assertEqual(w[2],15<<(absolute&15))
                    self.assertEqual(observed[row['serial'],'P','B'][2:],(row['response'],identity))
                else:
                    rr=observed[row['serial'],'P','R'];self.assertEqual(rr[1]>>shift&0xffffffff,row['data']);self.assertEqual(rr[2:],(4|row['response'],identity))
            self.assertEqual(set(observed),expected)
        self.assertEqual(count,2348)

    def test_id_wrap_is_actual_bus_roundtrip_and_not_callback_identity(self):
        root,r,q,n,b=evidence();self.assertTrue(q['source_axi_id_wrap_observed'])
        first={row['serial']:row for row in q['cases'][0]['projection']}
        self.assertEqual((first[15]['axi_id'],first[16]['axi_id']),(65535,0))
        self.assertEqual((first[15]['kind'],first[16]['kind']),(8,9))
        self.assertTrue(q['software_serial_is_not_device_echo']);self.assertTrue(q['actual_source_axi_id_roundtrip_verified'])

    def test_fresh_same_job_hre_and_wire_bytes_have_current_fcs(self):
        root,r,q,n,b=evidence();total=0
        self.assertIsNone(load(root/'NATIVE_INPUT.json')['control_replay'])
        self.assertFalse(n['saved_requests_used']);self.assertFalse(n['saved_axi_responses_used'])
        self.assertEqual(sum(len(c['source_rows']) for c in n['cases']),2375)
        for c in n['cases']:
            frames,starts,terms=decode_xgmii((root/f'work/JOINT_MAC_{c["case"]}.hex').read_text().splitlines())
            sent=[j for j in c['jobs'] if j['wire_reply']];self.assertEqual(len(frames),len(sent))
            for frame,job in zip(frames,sent):
                self.assertEqual(frame[-4:],zlib.crc32(frame[:-4]).to_bytes(4,'little'))
                self.assertEqual(frame[42:-4],checked(job['packed']).read_bytes()[32:])
            for job in c['jobs']:
                if job['hre_received']:self.assertEqual(checked(job['envelope']).read_bytes()[32:],checked(job['request']).read_bytes())
            total+=len(frames)
        self.assertEqual(total,9)

    def test_error_reply_and_completed_write_keep_success_and_retry_distinct(self):
        root,r,q,n,b=evidence();tx=load(checked(q['transaction_qa']))
        self.assertEqual((tx['successful_control_transactions'],tx['transmitted_error_replies'],tx['wire_control_fcs_frames']),(8,1,9))
        bad=n['cases'][2]['jobs'][0];self.assertEqual((bad['hra_axi'],bad['hra_status'],bad['hra_effects']),(2,0,3))
        c=tx['cases'][4]['counts'];self.assertEqual((c['original_writes'],c['dma_beats'],c['completed'],c['retired']),(1,11,0,0))
        self.assertEqual(n['cases'][4]['supervisor'],dict(completed=0,failed_pending=1,hct_fault=1,hct_pending=0))
        self.assertFalse(n['cases'][4]['jobs'][0]['dma_ioc_substitute_provided'])

    def test_normal_immutable_readbacks_precede_dma_and_ack_retires_once(self):
        root,r,q,n,b=evidence();normal=n['cases'][0]
        self.assertEqual(normal['supervisor'],dict(completed=8,failed_pending=0,hct_fault=0,hct_pending=0))
        for job in normal['jobs']:
            rows=normal['source_rows'][job['first_row']-1:job['last_row']]
            readback=[r for r in rows if r['kind']==1 and 512<=r['offset']<608]
            self.assertEqual(len(readback),24)
            self.assertTrue(all(r['dma_start_count']==r['tx_cache_prepare_count']==job['job']-1 for r in readback))
            acks=[r for r in rows if (r['kind'],r['offset'],r['value'])==(2,32,5)]
            self.assertEqual(len(acks),1);self.assertEqual(acks[0]['ack_owner_state'],[1,job['job']-1,0])
        self.assertEqual([c['meta']['ps_irq'] for c in q['cases']],[0,0,0,0,1])

    def test_read_only_probe_wait_and_pending_stop_have_separate_evidence(self):
        root,r,q,n,b=evidence();self.assertEqual(q['ipc_missing_file_warning_count'],0);self.assertLess(q['simulation_stdout_bytes'],65536)
        probe=load(STAGE/'ACCEPTED_PROBE.json');pr=load(checked(probe['receipt']));pq=load(checked(probe['qa']))
        self.assertEqual(pr['status'],'PASS');self.assertTrue(pr['source_pre_post'])
        for name in ['unpublished_not_ready','wrong_serial_not_adopted','matching_serial_ready','pending_stop_no_fake_ready']:self.assertTrue(pq[name])
        self.assertEqual((pq['ready_serial_at_stop'],pq['pending_serial_at_stop']),(1,3));self.assertFalse(pq['project_pause_or_global_stop_written'])
        for pin in pr['compiled_inputs']:
            path=checked(pin);self.assertEqual(path.read_bytes(),qualified_bytes(path.relative_to(Path(probe['receipt']['path']).parent/'source_archive')))
        for cmd in pr['commands']:
            self.assertEqual(cmd['returncode'],0);self.assertEqual(load(checked(cmd['process']))['process_identity'],load(checked(cmd['terminal']))['process_identity'])
        failed=load(PROJECT/'results/request_file_probe_001/RECEIPT.json');self.assertEqual(failed['status'],'FAILED');self.assertIn('Wildcard',failed['failure'])

    def test_retained_ip_c_and_offline_scope_are_not_rebuilt_or_promoted(self):
        root,r,q,n,b=evidence()
        for key in ['new_ip_generation_runs','new_c_builds','new_a53_builds','new_synthesis_runs','new_fft_runs','new_cb_tb_crc_evaluations']:self.assertEqual(r[key],0)
        self.assertTrue(r['ps_axi128_integrated']);retained=load(root/'RETAINED_VENDOR_IP.json');self.assertEqual(retained['new_ip_generation_runs'],0)
        for pin in retained['generation'].values():checked(pin)
        checked(retained['libraries'])
        c=load(checked(b['retained']))
        for key in ['binary','a53','previous_15_cases','a53_symbols']:checked(c[key])
        self.assertTrue(q['full_same_transaction_rx_hds_mac_closure']);self.assertTrue(q['upstream_128bit_conversion_included'])
        for key in ['physical_base_assigned','axi_user_security_qualified','formal_soc_mounted','actual_ps_dma_mmio_gic_or_firmware_executed','physical_clock_reset_io_or_pnr_qualified','physical_25ms_or_rf_stop_qualified']:self.assertFalse(q[key])
