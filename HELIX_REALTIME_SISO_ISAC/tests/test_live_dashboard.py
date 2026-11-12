import json
from pathlib import Path
import queue
import struct
import tempfile
import threading
import unittest
from unittest.mock import patch
from helix_isac.backend.chrome_probe import LocalCDP,ChromeProbe,BrowserStopped
from helix_isac.backend.pipeline import Pipeline
from helix_isac.communication.trace import verify_live_display
from helix_isac.storage import PROJECT,atomic_json,load
from helix_isac.transport.queues import LatestQueue


class SocketFixture:
    def __init__(self):self.sent=b''
    def sendall(self,data):self.sent+=data
    def recv(self,count):raise AssertionError('fixture did not contain a complete message')


def frame(payload,opcode=1,final=True):
    return bytes([(128 if final else 0)|opcode,len(payload)])+payload


class CDPTransportTests(unittest.TestCase):
    def client(self,data=b''):
        obj=LocalCDP.__new__(LocalCDP);obj.socket=SocketFixture();obj.buffer=bytearray(data)
        obj.sequence=0;obj.lock=threading.RLock();return obj

    def test_client_masks_short_extended_and_long_payloads(self):
        for length in [5,200,65536]:
            with self.subTest(length=length):
                client=self.client();payload=b'x'*length;client.send_frame(payload)
                wire=client.socket.sent;self.assertTrue(wire[1]&128)
                offset=2 if length<126 else (4 if length<65536 else 10)
                mask=wire[offset:offset+4];body=wire[offset+4:]
                self.assertEqual(bytes(x^mask[i%4] for i,x in enumerate(body)),payload)

    def test_fragmented_response_handles_ping_without_losing_text(self):
        client=self.client(frame(b'{"id":',final=False)+frame(b'hi',9)+frame(b'1,"result":{}}',0))
        self.assertEqual(client.receive(),dict(id=1,result={}))
        self.assertEqual(client.socket.sent[0]&15,10)

    def test_notifications_do_not_replace_matching_command_response(self):
        event=json.dumps(dict(method='Target.attachedToTarget')).encode()
        response=json.dumps(dict(id=1,result=dict(ok=True))).encode()
        self.assertEqual(self.client(frame(event)+frame(response)).request('Browser.getVersion'),dict(ok=True))

    def test_oversized_response_rejected_before_payload_read(self):
        client=self.client(bytes([129,127])+struct.pack('!Q',LocalCDP.limit+1))
        with self.assertRaisesRegex(ValueError,'exceeds bound'):client.receive()

    def test_non_loopback_and_userinfo_urls_are_rejected(self):
        probe=ChromeProbe.__new__(ChromeProbe)
        for url in ['https://example.com','http://127.0.0.1:1234@example.com/','http://localhost:1234/']:
            with self.subTest(url=url),self.assertRaisesRegex(ValueError,'owned loopback'):probe.open(url)

    def test_stop_blocks_evaluation_screenshot_and_navigation_commands(self):
        with tempfile.TemporaryDirectory() as directory:
            probe=ChromeProbe.__new__(ChromeProbe);probe.root=Path(directory)
            probe.done=threading.Event();probe.done.set();probe.lock=threading.RLock();probe.session='test'
            for method in ['Page.navigate','Runtime.evaluate','Page.captureScreenshot']:
                with self.subTest(method=method),self.assertRaises(BrowserStopped):probe.command(method)


class FanoutIsolationTests(unittest.TestCase):
    def test_slow_camera_snapshot_does_not_hold_receiver_lock(self):
        with tempfile.TemporaryDirectory() as directory:
            pipeline=Pipeline(Path(directory),'test');entered=threading.Event();release=threading.Event()
            def slow():entered.set();release.wait(2);return {}
            pipeline.camera.status=slow
            thread=threading.Thread(target=pipeline.snapshot);thread.start()
            try:
                self.assertTrue(entered.wait(1))
                acquired=pipeline.lock.acquire(blocking=False)
                self.assertTrue(acquired)
                if acquired:pipeline.lock.release()
            finally:release.set();thread.join(2)
            self.assertFalse(thread.is_alive())

    def test_consumer_drain_during_full_put_does_not_raise_or_count_false_drop(self):
        q=LatestQueue(2)
        class Drained(queue.Queue):
            first=True
            def put_nowait(self,item):
                if self.first:self.first=False;raise queue.Full
                return super().put_nowait(item)
        q.queue=Drained(2)
        q.put('newest');self.assertEqual(q.get(),'newest');self.assertEqual(q.dropped,0)


class LiveDashboardEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/live_dashboard_001'

    def test_four_frames_match_and_first_onload_precedes_final_capture(self):
        result=verify_live_display(self.root/'OVERLAP_RECEIPT.json',self.root/'chrome/BROWSER_RECEIPT.json')
        self.assertEqual((result['jobs'],result['crc_pass'],result['frames']),(12,12,4))
        self.assertEqual(result['first_displayed_frame'],1)
        self.assertGreater(result['later_camera_events'],0)
        self.assertFalse(result['virtual_time'])

    def test_virtual_time_or_browser_credit_coupling_cannot_qualify(self):
        with tempfile.TemporaryDirectory() as directory:
            browser=load(self.root/'chrome/BROWSER_RECEIPT.json')
            for field in ['virtual_time','controlled_frame_feeder','browser_controls_credits']:
                altered=dict(browser);altered[field]=True;path=Path(directory)/(field+'.json');atomic_json(path,altered)
                with self.subTest(field=field),self.assertRaisesRegex(ValueError,'real-time independent'):
                    verify_live_display(self.root/'OVERLAP_RECEIPT.json',path)

    def test_renderer_stall_does_not_stop_native_or_decoder(self):
        root=PROJECT/'results/stalled_dashboard_001'
        proof=load(root/'STALLED_RENDERER_PROOF.json')
        self.assertEqual(proof['status'],'PASS');self.assertTrue(proof['renderer_still_held'])
        self.assertEqual(proof['validated_jobs'],12)
        self.assertGreater(proof['queue_drops']['communication'],0)
        self.assertEqual(load(root/'success/native_run/NATIVE_RECEIPT.json')['completed_grids'],12)

    def test_operator_stop_witnesses_native_matlab_and_browser(self):
        root=PROJECT/'results/live_dashboard_stop_001'
        self.assertEqual(load(root/'OPERATOR_STOP.json')['status'],'STOPPED')
        self.assertEqual(load(root/'OVERLAP_RECEIPT.json')['status'],'STOPPED_BY_REQUEST')
        for branch in ['success','decoder','chrome']:
            terminal=load(root/branch/'PROCESS_TERMINAL.json')
            self.assertTrue(terminal['observed_terminal'])
            self.assertEqual(terminal['process_identity'],load(root/branch/'PROCESS.json')['process_identity'])
        self.assertFalse(load(root/'dashboard/SERVICE_CLOSE.json')['http_thread_alive'])
