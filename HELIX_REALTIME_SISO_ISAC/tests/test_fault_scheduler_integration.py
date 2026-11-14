"""Fresh scheduler/real-stop-code evidence with explicit model boundaries."""
from pathlib import Path
import unittest,zlib
from helix_isac.storage import PROJECT,load,checked
STAGE=PROJECT/'results/fault_scheduler_validation_001'
class FaultSchedulerIntegrationEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bindings={n:load(STAGE/f'ACCEPTED_CASE_{n}.json') for n in [0,4]}
        cls.roots={n:Path(v['receipt']['path']).parent for n,v in cls.bindings.items()}
        cls.q={n:load(checked(v['qa'])) for n,v in cls.bindings.items()}
    def test_udp_stopped_real_backend_requests_both_stops_before_nonce_and_late_bank(self):
        root=self.roots[4];d=load(checked(self.q[4]['scheduler']));g=load(checked(self.q[4]['platform_guard']))
        rows=g['source_rows'];i=next(i for i,v in enumerate(rows) if v['kind']==44 and v['offset']==8 and v['data']&2)
        self.assertEqual([(v['kind'],v['offset']) for v in rows[i+1:i+5]],[(50,0),(51,0),(50,48),(51,48)])
        self.assertTrue(all(v['mixed_owner_before_access'][:2]==[6,4] for v in rows[i+1:] if v['kind'] in [44,50,51]))
        writes=[(v['offset'],v['value']) for v in rows if v['kind']==51]
        self.assertEqual(writes,[(0,0x10000),(48,0x20000)])
        stop_rows=[v.split() for v in (root/'work/DMA_STOP_MODEL.tsv').read_text().splitlines() if int(v.split()[1])==51]
        self.assertEqual(len(stop_rows),2);self.assertTrue(all(v[-2:]==['0','1'] for v in stop_rows))
        self.assertEqual(g['guard_initial']['bank_valid'],0);self.assertEqual(g['guard_final']['bank_valid'],1)
        self.assertEqual(g['injection']['udp_stopped'],1);self.assertEqual(d['dma']['phase'],3)
        self.assertEqual((d['dma']['stable_halts'],d['dma']['stop_written']),(2,3))
        self.assertEqual(d['hms'][:12],[5,6,4,8,1,0,1,2,2,2,1,1]);self.assertFalse(d['buffer_reclaimed'])
        self.assertEqual(len(g['bank_reads']),28);self.assertEqual(len([v for v in d['rows'] if v['kind']==50]),10)
    def test_normal_scheduler_full_fft_bytes_fcs_and_retirement_share_one_run(self):
        q=self.q[0];root=self.roots[0];d=load(checked(q['scheduler']))
        self.assertEqual(d['scheduler']['stopped'],0);self.assertEqual(d['scheduler']['errors'],0)
        self.assertEqual(d['dma']['phase'],1);self.assertEqual(d['hms'][:12],[1,1,1,0,9,0,9,10,9,9,9,0])
        self.assertFalse(any(v['kind'] in [50,51] for v in d['rows']))
        self.assertEqual(q['wire_fcs_frames'],24);self.assertEqual(q['owner_completion_prefixes'],[8,4,12])
        raw=checked(q['received_raw']).read_bytes();tap=b''.join(int(v.split()[1],16).to_bytes(8,'little') for v in (root/'work/TAP.hex').read_text().splitlines())
        self.assertEqual(len(raw),97440);self.assertEqual(raw,tap)
        for row in q['frames']:
            data=checked(row['frame']).read_bytes();self.assertEqual(data[-4:],zlib.crc32(data[:-4]).to_bytes(4,'little'))
    def test_real_backend_uses_unmodified_bsp_headers_redirected_io_and_current_code(self):
        b=load(STAGE/'ACCEPTED_NATIVE.json');r=load(checked(b['receipt']));root=Path(b['receipt']['path']).parent
        self.assertEqual(r['native_tests_passed'],16);self.assertEqual(len(r['new_a53_objects']),1)
        copies=load(root/'HOST_VENDOR_HEADERS.json')
        self.assertTrue(copies['all_vendor_headers_unmodified'])
        for row in copies['files']:self.assertEqual(checked(row['original']).read_bytes(),checked(row['copy']).read_bytes())
        for name in ['ps_fault_scheduler.c','ps_fault_scheduler.h','dma_quarantine_xaxidma.c','dma_quarantine_xaxidma.h']:
            rel='src/helix_isac/transport/native/'+name
            self.assertEqual((root/'source_archive'/rel).read_bytes(),(PROJECT/rel).read_bytes())
            for run in self.roots.values():self.assertEqual((run/'source_archive'/rel).read_bytes(),(PROJECT/rel).read_bytes())
        data=checked(r['new_a53_objects'][0]['object']).read_bytes()
        self.assertEqual((int.from_bytes(data[16:18],'little'),int.from_bytes(data[18:20],'little')),(1,183))
        self.assertFalse(r['actual_csr_mmio_or_dma_executed']);self.assertFalse(r['hardware_dma_quiescence_qualified']);self.assertFalse(r['firmware_linked'])
    def test_all_four_libraries_were_mapped_in_the_actual_native_and_fresh_actors(self):
        b=load(STAGE/'ACCEPTED_NATIVE.json');native=Path(b['receipt']['path']).parent
        for root,name,command in [(native,'RUNTIME_LIBRARIES.json','native_tests'),*[(r,'SCHEDULER_RUNTIME_LIBRARIES.json','c_actor') for r in self.roots.values()]]:
            d=load(root/name);r=load(root/'RECEIPT.json');row=next(v for v in r['commands'] if v['name']==command)
            self.assertEqual(d['process_identity'],load(checked(row['process']))['process_identity'])
            self.assertEqual(len(d['libraries']),4)
            for v in d['libraries']:checked(v['library']);self.assertGreater(v['inode'],0);self.assertTrue(v['mappings'])
            self.assertEqual(load(checked(row['process']))['process_identity'],load(checked(row['terminal']))['process_identity'])
        for q in self.q.values():
            self.assertTrue(q['real_stop_backend_xil_io_redirected']);self.assertTrue(q['dma_register_model_not_vendor_dma'])
            self.assertFalse(q['physical_halt_or_rf_stop_qualified'])
if __name__=='__main__':unittest.main()
