import io
import unittest
import numpy as np
from PIL import Image
from helix_isac.communication.frames import FrameDelivery
from tools.helix_isac_demo.framing import fragment_frame


def picture(noise=False):
    out=io.BytesIO()
    image=Image.fromarray(np.random.default_rng(9).integers(0,256,(120,160,3),dtype=np.uint8)) if noise else Image.new('RGB',(80,48),'green')
    image.save(out,format='JPEG');return out.getvalue()


class FrameDeliveryTests(unittest.TestCase):
    def test_multitb_out_of_order_preserves_each_source(self):
        jpeg=picture(True);parts=fragment_frame(7,1234,jpeg)
        self.assertGreater(len(parts),2)
        delivery=FrameDelivery();frame=None;sources=()
        for index in reversed(range(len(parts))):
            frame,sources=delivery.accept(parts[index],dict(acquisition_id=f'GRID_{index}'),1)
        self.assertEqual(frame.jpeg,jpeg)
        self.assertEqual([x['acquisition_id'] for x in sources],[f'GRID_{i}' for i in range(len(parts))])

    def test_duplicate_does_not_replace_original_source(self):
        parts=fragment_frame(7,1234,picture(True));delivery=FrameDelivery()
        delivery.accept(parts[0],dict(acquisition_id='ORIGINAL'),1)
        delivery.accept(parts[0],dict(acquisition_id='DUPLICATE'),2)
        self.assertEqual(delivery.last_state,'DUPLICATE_OR_STALE')
        for part in parts[1:]:frame,sources=delivery.accept(part,dict(acquisition_id='LATER'),3)
        self.assertEqual(sources[0]['acquisition_id'],'ORIGINAL')

    def test_incomplete_frame_expires_and_next_frame_recovers(self):
        delivery=FrameDelivery(timeout_ns=10)
        parts=fragment_frame(1,1234,picture(True))
        delivery.accept(parts[0],dict(acquisition_id='OLD'),1)
        frame,sources=delivery.accept(fragment_frame(2,1235,picture())[0],dict(acquisition_id='NEW'),20)
        self.assertEqual(frame.frame_id,2)
        self.assertEqual(sources,({'acquisition_id':'NEW'},))
        self.assertEqual(delivery.gaps[0]['reason'],'fragment_timeout')
        self.assertFalse(delivery.sources)

    def test_same_frame_metadata_conflict_preserves_gap(self):
        delivery=FrameDelivery();old=fragment_frame(1,1234,picture(True))
        delivery.accept(old[0],dict(acquisition_id='A'),1)
        frame,sources=delivery.accept(fragment_frame(1,9999,picture())[0],dict(acquisition_id='B'),2)
        self.assertIsNone(frame);self.assertEqual(sources,())
        self.assertEqual(delivery.last_state,'FRAME_GAP')
        self.assertFalse(delivery.sources)
