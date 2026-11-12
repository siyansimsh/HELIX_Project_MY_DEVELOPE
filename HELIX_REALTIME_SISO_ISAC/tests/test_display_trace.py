from pathlib import Path
import tempfile
import unittest
from helix_isac.communication.trace import verify_display_trace
from helix_isac.storage import PROJECT,atomic_json,load


class DisplayTraceTests(unittest.TestCase):
    def test_same_batch_received_frames_reach_browser(self):
        result=verify_display_trace(PROJECT/'results/native_decode_001/DECODE_RECEIPT.json',
            PROJECT/'results/native_browser_002/BROWSER_RECEIPT.json')
        self.assertEqual(result['frames'],2)
        self.assertEqual(result['source_kind'],'SYNTHETIC_UDP_LOOPBACK')

    def test_same_raw_different_decode_batch_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'different decode batch'):
            verify_display_trace(PROJECT/'results/native_decode_002/DECODE_RECEIPT.json',
                PROJECT/'results/native_browser_002/BROWSER_RECEIPT.json')

    def test_browser_fragment_binding_tamper_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            browser=load(PROJECT/'results/native_browser_002/BROWSER_RECEIPT.json')
            browser['displayed_frames'][0]['frame_binding_sha256']='0'*64
            path=Path(directory)/'browser.json';atomic_json(path,browser)
            with self.assertRaisesRegex(ValueError,'every fragment'):
                verify_display_trace(PROJECT/'results/native_decode_001/DECODE_RECEIPT.json',path)
