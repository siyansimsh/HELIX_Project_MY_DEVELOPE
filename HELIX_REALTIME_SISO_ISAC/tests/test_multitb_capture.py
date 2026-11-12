"""New finite synthetic UDP/real MATLAB artifacts; no RF or timing claims."""
from pathlib import Path
import tempfile
import time
import unittest
from helix_isac.backend.pipeline import Pipeline,Event
from helix_isac.capture.native import validate_input
from helix_isac.capture.replay import read_manifest
from helix_isac.communication.frames import FrameDelivery
from helix_isac.communication.trace import verify_display_trace
from helix_isac.storage import PROJECT,checked,load
from tools.helix_isac_demo.tb_delivery import deliver_packet

ROOT=PROJECT/'results/multitb_decode_001'
INPUT=PROJECT/'results/multitb_capture_input_001.json'


class MultiTbCaptureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.capture=validate_input(INPUT)
        cls.observations=read_manifest(ROOT/'REPLAY_MANIFEST.json')

    def test_every_native_grid_has_its_original_frame_and_p0_index(self):
        inputs=self.capture['inputs']
        self.assertEqual(len(inputs),6)
        self.assertEqual([x['expected_frame_id'] for x in inputs],[1,1,1,2,2,2])
        self.assertEqual([x['expected_p0_chunk_index'] for x in inputs],[0,1,2,0,1,2])
        self.assertEqual(len({x['capture_id'] for x in inputs}),6)
        self.assertEqual(len({x['raw']['sha256'] for x in inputs}),6)

    def test_fresh_matlab_emits_jpeg_only_after_all_three_tbs(self):
        receipt=load(ROOT/'DECODE_RECEIPT.json');observations=self.observations
        self.assertEqual(receipt['status'],'PASS')
        self.assertEqual([x.frame_state for x in observations],['PENDING','PENDING','COMPLETE']*2)
        self.assertTrue(all(x.crc_pass for x in observations))
        self.assertEqual([x.jpeg is not None for x in observations],[False,False,True]*2)
        for end in (2,5):
            complete=observations[end];sources=complete.frame_sources
            self.assertEqual(complete.jpeg,checked(self.capture['inputs'][end]['expected_jpeg_post_decode']).read_bytes())
            self.assertEqual([x['p0_chunk_index'] for x in sources],[0,1,2])
            self.assertEqual(len({x['p0_file_id'] for x in sources}),1)
            self.assertTrue(all(x['p0_total_chunks']==3 for x in sources))
            for source,observation,upstream in zip(sources,observations[end-2:end+1],self.capture['inputs'][end-2:end+1]):
                self.assertEqual(source['acquisition_id'],observation.acquisition_id)
                self.assertEqual(source['raw_sha256'],upstream['raw']['sha256'])
                self.assertEqual(source['decoded_tb_sha256'],upstream['expected_tb_post_decode']['sha256'])

    def deliver(self,delivery,index):
        observation=self.observations[index];entry=observation.provenance
        packet=deliver_packet(checked(entry['archive_manifest']).parent,checked(entry['analysis_summary']).parent,0)
        return delivery.accept(packet.payload,dict(acquisition_id=observation.acquisition_id,
            raw_sha256=observation.raw_sha256,decoded_tb_sha256=observation.tb_sha256),time.monotonic_ns())

    def test_actual_decoded_tbs_reassemble_out_of_order_with_original_sources(self):
        delivery=FrameDelivery();frames=[]
        for index in (2,0,1,5,3,4):
            frame,sources=self.deliver(delivery,index)
            if frame:
                frames.append(frame)
                first=0 if frame.frame_id==1 else 3
                self.assertEqual([x['acquisition_id'] for x in sources],
                                 [x.acquisition_id for x in self.observations[first:first+3]])
        self.assertEqual([x.jpeg for x in frames],[self.observations[2].jpeg,self.observations[5].jpeg])

    def test_missing_fragment_never_delivers_reference_jpeg_and_next_frame_recovers(self):
        delivery=FrameDelivery();frames=[]
        for index in (0,2,3,4,5):
            frame,_=self.deliver(delivery,index)
            if frame:frames.append(frame)
        self.assertEqual([x.frame_id for x in frames],[2])
        self.assertEqual(frames[0].jpeg,self.observations[5].jpeg)
        self.assertEqual(list(delivery.gaps),[dict(frame_id=1,reason='superseded_by_complete_frame',
            received_fragments=2,expected_fragments=3)])
        self.assertFalse(delivery.sources)

    def test_pipeline_counts_six_source_grids_and_two_complete_frames(self):
        with tempfile.TemporaryDirectory() as directory:
            pipeline=Pipeline(Path(directory),'test',mode='SYNTHETIC_UDP_LOOPBACK')
            for observation in self.observations:
                pipeline.ingest(observation);pipeline._communication(Event(observation,1))
            state=pipeline.snapshot()
            self.assertEqual(state['metrics']['unique_source_captures'],6)
            self.assertEqual(state['metrics']['unique_saved_acquisitions'],0)
            self.assertEqual([x['event'] for x in state['events']].count('RX_FRAME_AVAILABLE'),2)
            self.assertEqual(len(state['frame']['frame_sources']),3)
            self.assertNotIn('CRC_GAP',[x['event'] for x in state['events']])
            self.assertIsNone(state['metrics']['live_fps'])

    def test_actual_browser_receipt_binds_every_fragment_of_both_frames(self):
        trace=verify_display_trace(ROOT/'DECODE_RECEIPT.json',
            PROJECT/'results/multitb_browser_001/BROWSER_RECEIPT.json')
        self.assertEqual((trace['jobs'],trace['crc_pass'],trace['frames']),(6,6,2))
        self.assertEqual([len(x['frame_sources']) for x in trace['displayed_frames']],[3,3])
