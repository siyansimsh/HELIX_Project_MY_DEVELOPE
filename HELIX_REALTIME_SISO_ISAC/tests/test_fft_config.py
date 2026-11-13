"""Retained vendor/full-FFT evidence, including failed analysis and no reruns."""
import unittest
from helix_isac.storage import PROJECT,descriptor,checked,load
from helix_isac.transport.rxs1 import Binding,RxsError


class FftConfigurationEvidenceTests(unittest.TestCase):
    actual=PROJECT/'results/fft_config_002'
    analysis=PROJECT/'results/fft_config_analysis_001'
    idle=PROJECT/'results/fft_config_idle_001'
    idle_analysis=PROJECT/'results/fft_config_idle_analysis_001'

    def test_vendor_ip_parameters_and_generated_roots_are_pinned(self):
        root=PROJECT/'results/fft_config_ip_001';r=load(root/'FFT_CONFIG_IP_RECEIPT.json')
        self.assertEqual(r['status'],'PASS');self.assertTrue(r['generation_root_guard'])
        values=dict(line.split() for line in checked(r['parameters']).read_text().splitlines())
        self.assertEqual(values,dict(PROTOCOL='AXI4LITE',READ_WRITE_MODE='READ_WRITE',ADDR_WIDTH='12',DATA_WIDTH='32',ACLK_ASYNC='1',SYNCHRONIZATION_STAGES='3'))
        for pin in r['outputs']+r['simulation_sources']+r['synthesis_sources']:self.assertTrue(checked(pin).is_relative_to(root))
        checked(r['catalog']);self.assertEqual(r['owned_processes_after'],[])

    def test_first_failed_elaboration_is_retained_and_has_no_simulation(self):
        r=load(PROJECT/'results/fft_config_001/FFT_CONFIG_RECEIPT.json')
        self.assertEqual(r['status'],'FAILED');self.assertIn('xpm_cdc_handshake',r['failure'])
        self.assertEqual(r['simulations'],[]);self.assertEqual(r['commands'][-1]['returncode'],1)

    def test_actual_vendor_converter_and_original_slave_pass_fourteen_cases(self):
        r=load(self.actual/'FFT_CONFIG_RECEIPT.json')
        self.assertEqual([(x['top'],len(x['scenarios'])) for x in r['simulations']],[('fft_config_tb',14),('configured_rx_tb',4)])
        expected=[0,4,2,8,1,32,32,128,0,16,8,64,1,32]
        for case,fault in enumerate(expected):
            row=load(self.actual/'work'/f'FFT_CFG_{case}.json');self.assertEqual(row['faults'],fault)
            if fault:self.assertEqual((row['profile_ready'],row['data_resetn']),(0,0))
        normal=load(self.actual/'work/FFT_CFG_0.json')
        self.assertEqual((normal['target_writes'],normal['target_reads'],normal['locked'],normal['sealed']),(2,4,1,1))
        stopped=load(self.actual/'work/FFT_CFG_8.json');self.assertEqual((stopped['target_writes'],stopped['target_reads']),(2,2))
        corrupt=load(self.actual/'work/FFT_CFG_7.json');self.assertEqual((corrupt['target_reads'],corrupt['sealed']),(1,0))

    def test_actual_dut_inputs_still_match_current_and_tool_terminals(self):
        for root in [self.actual,self.idle]:
            r=load(root/'FFT_CONFIG_RECEIPT.json')
            self.assertTrue(r['actual_vendor_clock_converter']);self.assertEqual(r['owned_processes_after'],[])
            for pin in r['compile_inputs']:
                source=checked(pin)
                if source.is_relative_to(root/'source_archive'):
                    current=PROJECT/source.relative_to(root/'source_archive');self.assertEqual(descriptor(current)['sha256'],pin['sha256'])
            for pin in r['vendor_library_pins']:checked(pin)
            for command in r['commands']:
                self.assertEqual(command['returncode'],0)
                process=load(checked(command['process']));terminal=load(checked(command['terminal']))
                self.assertEqual(process['process_identity'],terminal['process_identity']);self.assertEqual(terminal['returncode'],0)
                for key in ['command','stdout','stderr']:checked(command[key])
                if command['simulation_kernel']:checked(command['simulation_kernel'])

    def test_failed_analysis_is_preserved_and_new_analysis_starts_no_simulator(self):
        for source,target,reason,mode in [(self.actual,self.analysis,'CONFIGURED_FAULT_BANK','SAVED_TRACE_ANALYSIS'),
                (self.idle,self.idle_analysis,'CONFIGURED_IDLE_START_FABRICATED','SAVED_TRACE_IDLE_ANALYSIS')]:
            old=load(source/'FFT_CONFIG_RECEIPT.json');self.assertEqual(old['status'],'FAILED');self.assertEqual(old['failure'],'ValueError: '+reason)
            r=load(target/'FFT_CONFIG_RECEIPT.json');self.assertEqual(r['status'],'PASS');self.assertEqual(r['execution_mode'],mode)
            self.assertEqual(r['commands'],[]);self.assertEqual(r['new_simulations'],0)
            binding=load(checked(r['saved_trace_binding']));self.assertEqual(binding['receipt'],descriptor(source/'FFT_CONFIG_RECEIPT.json'))
            for row in binding['traces']:
                self.assertEqual(checked(row['original']).read_bytes(),checked(row['archive']).read_bytes())

    def test_two_actual_grids_survive_full_fft_cdc_and_ethernet_unchanged(self):
        q=load(self.analysis/'CONFIGURED_PATH_QA.json')
        self.assertEqual((q['complete_grids'],q['ethernet_frames']),(2,24));self.assertEqual(q['control_period_ns'],10)
        for row in q['grids']:
            self.assertEqual(checked(row['raw']).read_bytes(),checked(row['reference']).read_bytes());self.assertEqual(len(row['datagrams']),12)
        self.assertEqual([x['binding']['epoch'] for x in q['windows']],[1,2])
        self.assertEqual((q['partial_reservation']['epoch'],q['partial_reservation']['first_sequence'],q['observed_current_fault_epoch']),(2,2,3))
        self.assertEqual(q['aborted_partial_source_words'],1018);self.assertFalse(q['aborted_epoch_register_exported'])
        self.assertEqual(q['counts']['source_committed'],24);self.assertEqual(q['counts']['egress_completed'],24)

    def test_idle_faults_reject_start_without_any_adc_or_completion(self):
        q=load(self.idle_analysis/'CONFIGURED_IDLE_QA.json');self.assertEqual(q['status'],'PASS')
        self.assertEqual(q['source_input_beats'],0);self.assertEqual(len(q['cases']),2)
        for case,row in enumerate(q['cases'],1):
            self.assertEqual(row['counts']['config_faults'],16 if case==1 else 32)
            self.assertEqual(row['decoded']['flags'],705) # FATAL + ACK, never RUNNING
            p=self.idle/'work'/f'IDLE_PREPARE_{case}.hex';s=checked(row['bank'])
            to_bytes=lambda path:b''.join(int(x,16).to_bytes(4,'little') for x in path.read_text().splitlines())
            with self.assertRaisesRegex(RxsError,'RX_STATUS_FAULT'):
                Binding.from_banks(to_bytes(p),to_bytes(s),expected_nonce=0x123456789abcdef0,prepare_cookie=1,start_cookie=2,
                    source_kind='RTL_COMPONENT_SIMULATION',command_fault=False)

    def test_saved_results_do_not_qualify_physical_clocks_or_rf(self):
        for root,name in [(self.analysis,'CONFIGURED_PATH_QA.json'),(self.idle_analysis,'CONFIGURED_IDLE_QA.json')]:
            q=load(root/name)
            for key in ['physical_transport_qualified','full_cdc_qualified','routed_timing_qualified','rf_time_qualified','phase_coherence_qualified','crc_evaluated']:self.assertFalse(q[key])
            self.assertEqual(q['new_rf_acquisitions'],0)
