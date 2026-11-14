"""Executed single-DMA CDC, packet ownership and same-run MAC/FFT evidence."""
from pathlib import Path
import unittest,zlib
from helix_isac.storage import PROJECT,load,checked

STAGE=PROJECT/'results/ps_dma_bridge_validation_001'


class PsDmaBridgeEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b=load(STAGE/'ACCEPTED_DMA.json');cls.r=load(checked(b['receipt']));cls.q=load(checked(b['qa']));cls.root=Path(b['receipt']['path']).parent
        cls.c=load(checked(cls.q['dma_c']));cls.n=load(checked(cls.q['native']))

    def test_current_bridge_and_wrapper_are_the_actual_compiled_top(self):
        self.assertEqual(self.r['status'],'PASS');self.assertEqual([v['returncode'] for v in self.r['commands']],[0]*5)
        for name in ['ps_dma_bridge.sv','ps_dma_frame_cdc.sv','ps_dma_tx_router.sv','ps_dma_fault_island.sv']:
            rel='src/helix_isac/transport/rtl/'+name
            self.assertEqual((self.root/'source_archive'/rel).read_bytes(),(PROJECT/rel).read_bytes())
        self.assertTrue(self.q['one_ps_dma_pair']);self.assertFalse(self.q['dma_clocks_crossed']);self.assertEqual(self.q['dma_axis_clock_binding'],'REFERENCE_UDP_PHY_TX')
        self.assertFalse(self.q['new_top_ooc_cdc_or_pnr_qualified']);self.assertFalse(self.q['physical_or_25ms_qualified'])

    def test_nine_actual_ps_side_packets_feed_one_c_owner_with_correct_lengths(self):
        self.assertEqual(self.c['status'],'PASS_SINGLE_RX_C_AND_REAL_HWE_MAC_EVENTS');self.assertTrue(self.c['single_rx_owner'])
        self.assertEqual([v['actual_length'] for v in self.c['transfers']],[96]*5+[19]+[96]*3)
        self.assertEqual([v['rx_transfer'] for v in self.c['transfers']],list(range(1,10)))
        self.assertEqual([v['control_sequence'] for v in self.c['transfers']],[1,2,3,4,5,0,6,7,8])
        for v in self.c['transfers']:
            words=[line.split() for line in checked(v['ps_dma_words']).read_text().splitlines()]
            actual=b''.join(int(w[0],16).to_bytes(8,'little')[:int(w[1],16).bit_count()] for w in words)
            self.assertEqual(actual,checked(v['received']).read_bytes());self.assertEqual(len(actual),v['actual_length'])
            self.assertEqual([int(w[2]) for w in words],[0]*(len(words)-1)+[1])
            self.assertTrue(all(int(w[1],16)==255 for w in words[:-1]))
        ascii=self.c['transfers'][5];self.assertEqual(checked(ascii['received']).read_bytes(),b'readReg 0x00000005\n')
        self.assertEqual(checked(ascii['reply']).read_bytes(),bytes.fromhex('0500feca'))
        self.assertEqual((self.c['control_completed'],self.c['ascii_completed'],self.c['reply_completed']),(8,1,9))
        self.assertEqual(self.q['dma_counts'],dict(rx_committed=9,rx_delivered=9,tx_committed=9,tx_delivered=9,hrt_routed=8,reply_routed=1,udp_faults=0,ps_faults=0))

    def test_original_hwe_immutable_readback_precedes_ps_dma_send_and_exact_ack(self):
        rows=self.n['source_rows']
        for job in self.n['jobs']:
            segment=rows[job['first_row']-1:job['last_row']]
            reads=[v for v in segment if v['kind']==1 and 512<=v['offset']<608]
            self.assertEqual(len(reads),24);self.assertTrue(all(v['dispatcher_phase']==4 and not v['tx_started'] for v in reads))
            ack=[v for v in segment if (v['kind'],v['offset'],v['value'])==(2,32,5)]
            self.assertEqual(len(ack),1);self.assertEqual((ack[0]['dispatcher_phase'],ack[0]['control_completed']),(1,job['job']))
        self.assertEqual(self.n['source_final']['retired'],8);self.assertFalse(self.c['hds_supervisor_used'])
        self.assertTrue(self.c['mac_events_are_fresh']);self.assertTrue(self.c['rx_tx_dma_cache_are_fakes'])

    def test_full_fft_raw_and_all_mac_replies_are_from_this_single_top_run(self):
        self.assertEqual(self.q['grid_bytes'],97440);self.assertEqual(self.q['owner_completion_prefixes'],[8,4,12])
        self.assertEqual(self.q['wire_fcs_frames'],24);self.assertEqual(checked(self.q['received_raw']).stat().st_size,97440)
        self.assertEqual(len(self.n['jobs']),8);self.assertTrue(self.n['overlapping_control_jobs'])
        control=[]
        for v in self.q['frames']:
            raw=checked(v['frame']).read_bytes();self.assertEqual(raw[-4:],zlib.crc32(raw[:-4]).to_bytes(4,'little'))
            if v['owner']==0:
                length=int.from_bytes(raw[16:18],'big');control.append(raw[42:14+length])
        self.assertEqual(control,[checked(v['packed']).read_bytes()[32:] for v in self.n['jobs']])
        self.assertFalse(self.n['saved_requests_used']);self.assertFalse(self.n['saved_axi_responses_used']);self.assertFalse(self.n['prebuilt_hrt_used'])

    def test_24_units_include_stopped_clocks_backpressure_and_partial_abort(self):
        b=load(STAGE/'ACCEPTED_UNITS.json');r=load(checked(b['receipt']));q=load(checked(b['qa']))
        self.assertEqual(r['status'],'PASS');self.assertEqual([v['returncode'] for v in r['commands']],[0,0,0])
        self.assertEqual(q['status'],'PASS_PS_DMA_24_COMMON_AND_ASYNC_UNITS')
        old=load(PROJECT/'results/ps_dma_units_004/RECEIPT.json');self.assertEqual(old['status'],'FAILED')
        self.assertEqual([v['returncode'] for v in old['commands']],[0,0,0])
        prior=load(STAGE/'UNIT_ANALYSIS_004.json');self.assertFalse(prior['rtl_rerun']);self.assertFalse(prior['outer_receipts_rewritten'])
        cases=q['cases'];self.assertEqual([v['case'] for v in cases],list(range(24)))
        for i in [20,22,23]:self.assertEqual((cases[i]['udp_faults'],cases[i]['ps_faults']),(0,0))
        self.assertEqual((cases[22]['rx_delivered'],cases[23]['hrt_routed']),(6,9))
        self.assertNotEqual(cases[21]['udp_faults'],0);self.assertEqual(cases[21]['hrt_words'],0)
        for i in [0,6,11,12,16,17]:self.assertEqual((cases[i]['udp_faults'],cases[i]['ps_faults']),(0,0))
        self.assertEqual((cases[16]['rx_delivered'],cases[17]['hrt_routed']),(6,9))
        for i in [1,2,3,4,5,7,8,9,10,13,14,15,18,19]:
            self.assertNotEqual(cases[i]['udp_faults'],0);self.assertNotEqual(cases[i]['ps_faults'],0)
            self.assertEqual((cases[i]['rx_delivered'],cases[i]['hrt_routed'],cases[i]['reply_routed']),(0,0,0))
        self.assertEqual((cases[15]['rx_words'],cases[15]['rx_committed']),(1,1))
        self.assertEqual((cases[19]['hrt_words'],cases[19]['tx_committed']),(4,1))
