"""Executed origin-specific legacy completion, C ownership and full-top evidence."""
from pathlib import Path
import unittest,zlib
from helix_isac.storage import PROJECT,load,checked

STAGE=PROJECT/'results/legacy_completion_validation_001'


class LegacyCompletionEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b=load(STAGE/'ACCEPTED_LWE.json');cls.r=load(checked(b['receipt']));cls.q=load(checked(b['qa']))
        cls.root=Path(b['receipt']['path']).parent;cls.c=load(checked(cls.q['legacy_wire_c']))

    def test_origin_queue_pairs_one_ps_ticket_with_its_own_mac_completion(self):
        rows=[line.split() for line in checked(self.q['legacy_origin_trace']).read_text().splitlines()]
        queued=[r for r in rows if r[0]=='Q'];done=[r for r in rows if r[0]=='C']
        self.assertEqual([int(r[1]) for r in queued],list(range(1,5)))
        self.assertEqual([int(r[1]) for r in done],list(range(1,5)))
        self.assertEqual(sum(int(r[2]) for r in queued),1)
        self.assertEqual([int(r[2]) for r in done].count(6),1)
        ordinal=next(int(r[1]) for r in queued if r[2]=='1')
        self.assertEqual(int(done[ordinal-1][2]),6)
        self.assertEqual(self.q['legacy_completion_counts'],dict(enqueued=1,completed=1,ticket=6,retired=1,fatal=0,tracker_faults=0,lane_completed=4))
        bank=self.c['bank_before_ack']['bank']
        self.assertEqual(bank[:12],[0x3145574c,0x10000,21,0,777,0,6,0,6,0,0xcafe0005,1])
        self.assertEqual([bank[i:i+2] for i in [12,14,16,18]],[[1,0]]*4)
        self.assertEqual(bank[20:24],[6,0,0,0]);self.assertFalse(self.q['legacy_completion_uses_time_join'])

    def test_c_commit_is_read_before_dma_and_ack_follows_dispatcher_finish(self):
        rows=self.c['source_rows'];reads=self.c['immutable_commit_reads']
        self.assertEqual([r['offset'] for r in reads],[96,100,104,108,112])
        first_dma=next(r['serial'] for r in rows if r['kind']==18)
        self.assertTrue(all(r['serial']<first_dma and not r['tx_started'] for r in reads))
        ack=[r for r in rows if (r['kind'],r['offset'],r['value'])==(43,32,5)]
        self.assertEqual(len(ack),1);self.assertEqual(ack[0]['dispatcher_phase'],1)
        self.assertEqual({k:self.c['source_final'][k] for k in ['fault','pending','delivered','retired']},dict(fault=0,pending=0,delivered=0,retired=1))
        for row in rows:
            for key in ['request','reply','model_observation']:checked(row[key])
            self.assertEqual(load(checked(row['model_observation'])),row['model_status'])
        self.assertTrue(self.c['actual_csr_bfm']);self.assertFalse(self.c['physical_mmio_or_gic'])

    def test_sixteen_units_reject_misattribution_and_distinguish_repeated_values(self):
        b=load(STAGE/'ACCEPTED_UNITS.json');r=load(checked(b['receipt']));q=load(checked(b['qa']))
        self.assertEqual(r['status'],'PASS');self.assertEqual([v['returncode'] for v in r['commands']],[0]*3)
        self.assertEqual([v['case'] for v in q['cases']],list(range(16)))
        for n in [0,10]:self.assertEqual((q['cases'][n]['fatal'],q['cases'][n]['tracker_faults']),(0,0))
        for n in [1,2,3,4,5,6,7,8,9,11,12,13,14,15]:self.assertNotEqual(q['cases'][n]['fatal'],0)
        self.assertEqual((q['cases'][4]['completed_ticket'],q['cases'][4]['fatal']),(7,128))
        root=Path(b['receipt']['path']).parent
        banks=[[int(v,16) for v in (root/'work'/name).read_text().split()] for name in ['LWE_BANK_FIRST.hex','LWE_BANK_SECOND.hex']]
        self.assertEqual([v[6:10] for v in banks],[[6,0,6,0],[9,0,8,0]])
        self.assertEqual([v[10] for v in banks],[0xcafe0005]*2)
        self.assertEqual(banks[1][28:32],[6,0,6,0]);self.assertFalse(q['actual_mac'])

    def test_current_rtl_and_native_c_match_executed_archives(self):
        self.assertEqual(self.r['status'],'PASS');self.assertEqual([v['returncode'] for v in self.r['commands']],[0]*5)
        for name in ['legacy_frame_tracker.sv','legacy_wire_event_csr.sv','legacy_stream_tagged.sv','ps_legacy_event_island.sv','ps_dma_completion_island.sv']:
            rel='src/helix_isac/transport/rtl/'+name
            self.assertEqual((self.root/'source_archive'/rel).read_bytes(),(PROJECT/rel).read_bytes())
        b=load(STAGE/'ACCEPTED_NATIVE.json');r=load(checked(b['receipt']))
        self.assertEqual(r['native_tests_passed'],8);self.assertEqual(r['source_pre_post'],'UNCHANGED')
        self.assertEqual(r['binary'],self.c['binary']);checked(r['binary'])
        for name in ['legacy_wire_source.c','legacy_wire_source.h']:
            rel='src/helix_isac/transport/native/'+name
            self.assertEqual((Path(b['receipt']['path']).parent/'source_archive'/rel).read_bytes(),(PROJECT/rel).read_bytes())
        obj=checked(r['new_a53_objects'][0]['object']).read_bytes()
        self.assertEqual(obj[:4],b'\x7fELF');self.assertEqual(int.from_bytes(obj[16:18],'little'),1)
        self.assertEqual(int.from_bytes(obj[18:20],'little'),183);self.assertFalse(r['firmware_linked'])

    def test_full_fft_all_fcs_and_both_reply_consumers_share_this_run(self):
        q=self.q;n=load(checked(q['native']));dma=load(checked(q['dma_c']))
        self.assertEqual(q['status'],'PASS_LWE_EXACT_ORIGIN_C_SINGLE_DMA_FULL_FFT_MAC')
        self.assertEqual(q['owner_completion_prefixes'],[8,4,12]);self.assertEqual(q['wire_fcs_frames'],24)
        raw=checked(q['received_raw']).read_bytes()
        tap=b''.join(int(line.split()[1],16).to_bytes(8,'little') for line in (self.root/'work/TAP.hex').read_text().splitlines())
        self.assertEqual(len(raw),97440);self.assertEqual(raw,tap)
        self.assertEqual((dma['reply_completed'],dma['control_completed'],dma['ascii_completed']),(9,8,1))
        self.assertEqual(checked(dma['transfers'][5]['reply']).read_bytes(),bytes.fromhex('0500feca'))
        self.assertEqual(n['source_final']['retired'],8);self.assertTrue(n['overlapping_control_jobs'])
        for frame in q['frames']:
            data=checked(frame['frame']).read_bytes();self.assertEqual(data[-4:],zlib.crc32(data[:-4]).to_bytes(4,'little'))
        self.assertEqual(q['dma_axis_clock_binding'],'REFERENCE_UDP_PHY_TX')
        self.assertFalse(q['mixed_supervisor_integrated']);self.assertFalse(q['legacy_csr_base_assigned'])
        self.assertFalse(q['legacy_gic_installed']);self.assertFalse(q['physical_or_25ms_qualified'])
