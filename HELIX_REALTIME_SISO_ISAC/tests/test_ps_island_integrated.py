"""Fresh HRC -> PS39/AXI128/three-target island -> HWE/original MAC evidence."""
from pathlib import Path
import unittest,zlib
from helix_isac.storage import PROJECT,load,checked
from helix_isac.transport.platform_mac import decode_xgmii

STAGE=PROJECT/'results/ps_island_integrated_validation_001'


def evidence():
    binding=load(STAGE/'ACCEPTED_EXECUTION.json');r=load(checked(binding['receipt']));q=load(checked(binding['qa']));n=load(checked(binding['native']))
    return Path(binding['receipt']['path']).parent,r,q,n,binding


class PsIslandIntegratedEvidenceTests(unittest.TestCase):
    def test_execution_sources_tools_and_retained_binary_are_exact(self):
        root,r,q,n,b=evidence();self.assertEqual(r['status'],'PASS');self.assertTrue(r['production_control_island'])
        for pin in r['pins']+r['compile_inputs']:checked(pin)
        self.assertEqual(len(r['commands']),5)
        for command in r['commands']:
            self.assertEqual(command['returncode'],0)
            self.assertEqual(load(checked(command['process']))['process_identity'],load(checked(command['terminal']))['process_identity'])
        old=load(checked(b['retained']))
        for key in ['receipt','binary','a53','previous_15_cases','a53_symbols']:checked(old[key])
        for key in ['new_c_builds','new_a53_builds','new_synthesis_runs','new_ip_generation_runs','new_fft_runs','new_cb_tb_crc_evaluations']:self.assertEqual(r[key],0)

    def test_actual_ps_bus_and_user_rows_cover_each_callback(self):
        root,r,q,n,b=evidence();count=0
        for case,native in zip(q['cases'],n['cases']):
            expected=[row for row in native['source_rows'] if row['kind'] in [1,2,8,9]];count+=len(expected)
            self.assertEqual(case['callbacks'],len(expected))
            trace={}
            for line in checked(case['trace']).read_text().splitlines():
                side,serial,kind,address,data,aux,identity=line.split();key=(int(serial),side,kind)
                self.assertNotIn(key,trace);trace[key]=(int(address,16),int(data,16),int(aux,16),int(identity,16))
            users=[line.split() for line in (root/f'work/PS_USER_{case["case"]}.tsv').read_text().splitlines()]
            self.assertEqual(len(users),len(expected))
            for user,row in zip(users,expected):
                write=row['kind'] in [2,9];lane=int(row['kind'] in [1,2]);serial=row['serial'];identity=(0xfff0+serial)&65535
                kinds=['AW','W','B'] if write else ['AR','R'];address=0xb0020000+4096*lane+row['offset']
                self.assertEqual(trace[serial,'P',kinds[0]],(address,0,2,identity))
                self.assertEqual(trace[serial,'L',kinds[0]][0],address);self.assertEqual(trace[serial,'T'+str(lane),kinds[0]][0],row['offset'])
                self.assertEqual(trace[serial,'P',kinds[-1]][3],identity)
                self.assertEqual((int(user[0]),user[1],int(user[2],16)),(serial,kinds[0],(serial^(0xa55a if write else 0x5aa5))&65535))
        self.assertEqual(count,q['actual_ps_callback_transactions']);self.assertTrue(q['source_axi_id_wrap_observed'])
        self.assertEqual(sum(len(case['source_rows']) for case in n['cases']),count+114)

    def test_all_control_frames_and_full_isq_snapshot_are_same_run_bytes(self):
        root,r,q,n,b=evidence();frames_total=0
        for case in n['cases']:
            frames,starts,terms=decode_xgmii((root/f'work/JOINT_MAC_{case["case"]}.hex').read_text().splitlines())
            sent=[job for job in case['jobs'] if job['wire_reply']];self.assertEqual(len(frames),len(sent))
            for frame,job in zip(frames,sent):
                self.assertEqual(frame[-4:],zlib.crc32(frame[:-4]).to_bytes(4,'little'))
                self.assertEqual(frame[42:-4],checked(job['packed']).read_bytes()[32:])
            frames_total+=len(frames)
        self.assertEqual(frames_total,52)
        bank=[int(word,16) for word in checked(q['isq_frozen_bank']).read_text().splitlines()]
        jobs=[job for job in n['cases'][0]['jobs'] if int.from_bytes(checked(job['request']).read_bytes()[32:36],'little')==3 and 0x100<=int.from_bytes(checked(job['request']).read_bytes()[36:40],'little')<0x180]
        self.assertEqual([job['hra_data'] for job in jobs],bank);self.assertEqual(len(jobs),32)
        self.assertEqual(bank[4:10],[0x404,0x99aabbcc,1,0,77,0]);self.assertEqual(bank[12:20],[1,0]*4)
        self.assertEqual(sum(job['observation_only_data'] for job in n['cases'][0]['jobs']),2)

    def test_owner_state_proves_readback_order_after_fake_trace_saturates(self):
        root,r,q,n,b=evidence();saturated=False
        for job in n['cases'][0]['jobs']:
            rows=n['cases'][0]['source_rows'][job['first_row']-1:job['last_row']]
            reads=[row for row in rows if row['kind']==1 and 512<=row['offset']<608]
            self.assertEqual(len(reads),24)
            for row in reads:
                self.assertEqual(row['owner_state_before_access'],[2,job['job']-1,1]);saturated|=row['trace_saturated']
            ack=[row for row in rows if (row['kind'],row['offset'],row['value'])==(2,32,5)]
            self.assertEqual(len(ack),1);self.assertEqual(ack[0]['ack_owner_state'],[1,job['job']-1,0])
        self.assertTrue(saturated);self.assertEqual(q['retained_fake_trace_capacity'],256);self.assertTrue(q['owner_state_api_readback_before_dma'])

    def test_hre_and_distinct_negative_cases_keep_success_counts_honest(self):
        root,r,q,n,b=evidence();tx=load(checked(q['transaction_qa']))
        self.assertEqual((tx['fresh_hrc_requests'],tx['actual_hre_received'],tx['actual_axm_transactions'],tx['successful_control_transactions'],tx['transmitted_error_replies'],tx['wire_control_fcs_frames']),(55,54,53,51,1,52))
        self.assertEqual(n['cases'][0]['supervisor'],dict(completed=51,failed_pending=0,hct_fault=0,hct_pending=0))
        self.assertFalse(n['cases'][1]['jobs'][0]['hre_received']);self.assertFalse(n['cases'][3]['jobs'][0]['control_dispatched'])
        self.assertEqual(n['cases'][2]['jobs'][0]['hra_axi'],2)
        self.assertEqual(n['cases'][4]['supervisor'],dict(completed=0,failed_pending=1,hct_fault=1,hct_pending=0))
        self.assertEqual(tx['cases'][4]['counts']['dma_beats'],11);self.assertEqual(tx['cases'][4]['counts']['original_writes'],1)

    def test_adapter_matches39_reference_pins_with_explicit_nonsecurity_policy(self):
        root,r,q,n,b=evidence();contract=load(root/'PS_HPM1_ADAPTER_CONTRACT.json');review=load(STAGE/'ADAPTER_STATIC_REVIEW.json')
        self.assertEqual(len(contract['logical_signals']),39);self.assertEqual(set(contract['logical_signals']),set(review['ports']))
        self.assertTrue(contract['axi_user_terminated']);self.assertTrue(contract['axi_region_tied_zero']);self.assertFalse(contract['master_access_control_qualified'])
        archive=load(checked(r['source_archive']))
        row=next(row for row in archive['files'] if row['original']['path']==contract['adapter']['path'])
        self.assertEqual(row['archive']['sha256'],contract['adapter']['sha256']);checked(row['archive'])
        self.assertFalse(contract['formal_soc_mounted']);self.assertFalse(contract['physical_base_assigned'])

    def test_partial_agent_stop_and_buffered_model_transport_are_explicit(self):
        root,r,q,n,b=evidence();stop=load(STAGE/'STOPPED_ATTEMPT.json');partial=load(checked(stop['receipt']));classification=load(checked(stop['classification']))
        self.assertEqual(partial['status'],'STOPPED_BY_REQUEST');self.assertFalse(classification['project_pause_or_global_stop_written']);self.assertEqual(classification['goal_status'],'ACTIVE')
        self.assertTrue(n['model_request_atomic_rename']);self.assertFalse(n['per_model_request_fsync']);self.assertFalse(n['model_request_power_loss_qualified'])
        self.assertIsNone(load(root/'NATIVE_INPUT.json')['control_replay']);self.assertFalse(n['saved_requests_used']);self.assertFalse(n['saved_axi_responses_used'])

    def test_full_control_closure_does_not_promote_other_missing_system_gates(self):
        root,r,q,n,b=evidence();self.assertTrue(q['production_three_target_island_included']);self.assertTrue(q['isq_bank_returned_via_32_fresh_hrc_hra_frames'])
        for key in ['rxr_session_data_to_shared_mac_integrated','original_fft_datapath_included','physical_base_assigned','formal_soc_mounted','actual_ps_dma_mmio_gic_or_firmware_executed','physical_clock_reset_io_or_pnr_qualified','physical_25ms_or_rf_stop_qualified']:self.assertFalse(q[key])
        self.assertFalse(r['hardware_accessed']);self.assertEqual(r['rf_operations'],0);self.assertEqual(r['board_commands'],0)
