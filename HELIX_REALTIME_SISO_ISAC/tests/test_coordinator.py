"""Service preflight, retained display identity, and actual CLI/HTTPS evidence."""
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from helix_isac.backend import runtime_coordinator as module
from helix_isac.backend.pipeline import Pipeline,Event
from helix_isac.backend.live_dashboard import DashboardService
from helix_isac.capture.replay import read_manifest
from helix_isac.communication.trace import verify_runtime_display
from helix_isac.storage import PROJECT,load,checked,atomic_json


class ServicePreflightTests(unittest.TestCase):
    profile=PROJECT/'results/camera_encode_001/plan/plan.json'
    binary=PROJECT/'results/runtime_native_build_001/isac_native_loopback'

    def config(self,base,**kw):return module.service_config(base/'results/service',self.profile,self.binary,**kw)

    def test_preflight_creates_no_listener_or_output_and_only_exposes_synthetic_mode(self):
        with tempfile.TemporaryDirectory() as d,patch.object(module,'PROJECT',Path(d)):
            c=self.config(Path(d));self.assertEqual(c['mode'],'SYNTHETIC_UDP_LOOPBACK')
            self.assertFalse(Path(c['root']).exists());self.assertNotIn('measured',c)

    def test_lan_without_tls_and_half_certificate_configuration_are_rejected(self):
        with tempfile.TemporaryDirectory() as d,patch.object(module,'PROJECT',Path(d)):
            for kw in [dict(bind='0.0.0.0'),dict(cert='missing.crt'),dict(key='missing.key')]:
                with self.subTest(kw=kw),self.assertRaisesRegex(ValueError,'HTTPS'):
                    self.config(Path(d),**kw)

    def test_unbounded_capacity_duration_and_ports_fail_before_any_output(self):
        with tempfile.TemporaryDirectory() as d,patch.object(module,'PROJECT',Path(d)):
            for kw in [dict(max_frames=13),dict(max_tbs=0),dict(duration=1000),dict(idle=0),dict(port=443),dict(duration=float('nan'))]:
                with self.subTest(kw=kw),self.assertRaises(ValueError):self.config(Path(d),**kw)
            self.assertFalse((Path(d)/'results/service').exists())

    def test_physical_mode_is_rejected_before_configuration_paths_are_read(self):
        with self.assertRaisesRegex(ValueError,'synthetic runtime'):
            module.RuntimeCoordinator(dict(schema='HELIX_RUNTIME_SERVICE_CONFIG_V1',mode='LIVE_RF'))

    def test_stop_during_preflight_prevents_even_supervisor_popen(self):
        from helix_isac import cli
        with tempfile.TemporaryDirectory() as d,patch.object(module,'PROJECT',Path(d)),patch.object(cli,'PROJECT',Path(d)), \
             patch.object(cli,'CURRENT',Path(d)/'state/runtime/CURRENT.json'),patch.object(cli.subprocess,'Popen') as popen:
            base=Path(d);config=self.config(base)
            atomic_json(base/'state/runtime/STOP_ALL.json',dict(requested_host_monotonic_ns=time.monotonic_ns()))
            args=SimpleNamespace(root=base/'results/service',profile_plan=self.profile,native_binary=self.binary,
                max_frames=12,max_tbs=12,duration=150,idle=45,bind='127.0.0.1',port=0,cert=None,key=None,
                allowed_host=None,wait_ready=0)
            with patch.object(module,'service_config',return_value=config),self.assertRaisesRegex(RuntimeError,'prevents runtime supervisor'):
                cli.start_runtime(args)
            popen.assert_not_called();self.assertFalse(Path(config['root']).exists())

    def test_cleanup_error_is_unknown_even_if_no_pid_is_live(self):
        c=SimpleNamespace(cleanup_errors=['cleanup acknowledgement unavailable'],encoder=None,decoder=None,child=None,peer=None,dashboard=None)
        self.assertTrue(module.RuntimeCoordinator._unknown(c))

    def test_persistent_pause_blocks_a_fresh_runtime_before_output_or_popen(self):
        from helix_isac import cli
        with tempfile.TemporaryDirectory() as d,patch.object(module,'PROJECT',Path(d)),patch.object(cli,'PROJECT',Path(d)), \
             patch.object(cli,'CURRENT',Path(d)/'state/runtime/CURRENT.json'),patch.object(cli.subprocess,'Popen') as popen:
            base=Path(d);config=self.config(base)
            atomic_json(base/'state/runtime/STOP_ALL.json',dict(requested_host_monotonic_ns=1,requested_action='pause',finalized=True))
            args=SimpleNamespace(root=base/'results/service',profile_plan=self.profile,native_binary=self.binary,
                max_frames=12,max_tbs=12,duration=150,idle=45,bind='127.0.0.1',port=0,cert=None,key=None,
                allowed_host=None,wait_ready=0)
            with patch.object(module,'service_config',return_value=config),self.assertRaisesRegex(RuntimeError,'HOST_PAUSED'):
                cli.start_runtime(args)
            popen.assert_not_called();self.assertFalse(Path(config['root']).exists())

    def test_dashboard_constructed_but_not_started_can_close(self):
        # Bind is mocked here; no socket or thread is started.
        with tempfile.TemporaryDirectory() as d,patch('helix_isac.backend.live_dashboard.PROJECT',Path(d)), \
             patch('helix_isac.backend.live_dashboard.create_server') as create:
            create.return_value.server_address=('127.0.0.1',12345)
            service=DashboardService(Path(d)/'results/dashboard',mode='SAVED_RF_REPLAY');service.close()
            create.return_value.shutdown.assert_not_called();create.return_value.server_close.assert_called_once()


class DisplayRetentionTests(unittest.TestCase):
    def test_camera_event_ring_cannot_erase_a_reported_onload_identity(self):
        observation=read_manifest(PROJECT/'results/saved_004_manifest.json')[0]
        with tempfile.TemporaryDirectory() as d:
            p=Pipeline(Path(d),'RETENTION_TEST');p._communication(Event(observation,1));frame=p.snapshot()['frame']
            value={k:frame[k] for k in ['frame_id','jpeg_sha256','raw_sha256','acquisition_id','frame_binding_sha256']}
            value.update(client_id='RETENTION_VIEWER',browser_performance_ms=1)
            event=p.browser_display(value)
            for i in range(300):p.record('CAMERA_INGRESS_HOST_ONLY',frame_id=i)
            s=p.snapshot();self.assertFalse(any(e['event']=='BROWSER_IMG_ONLOAD_REPORTED' for e in s['events']))
            self.assertEqual(s['display_events'],[event]);self.assertEqual(s['metrics']['browser_onload_reports'],1)
            self.assertIsNone(p.browser_display(value));self.assertEqual(len(p.display_events),1)


class ServiceArtifactTests(unittest.TestCase):
    def test_actual_empty_service_has_zero_decode_evaluation_and_normal_end(self):
        root=PROJECT/'results/coordinator_empty_001'
        self.assertEqual(load(root/'SESSION.json')['status'],'STOPPED')
        self.assertEqual(load(root/'RUNTIME_RECEIPT.json')['status'],'COMPLETE_NO_INPUTS')
        d=load(root/'decoder/DECODE_RECEIPT.json');self.assertEqual((d['jobs'],d['crc_evaluated']),(0,0))
        n=load(root/'success/native_run/NATIVE_RECEIPT.json');self.assertEqual((n['trigger_tx_calls'],n['trigger_rx_calls']),(1,0))
        self.assertFalse((root/'decoder/REPLAY_MANIFEST.json').exists())

    def test_actual_https_getusermedia_ui_has_six_received_payloads_and_onloads(self):
        root=PROJECT/'results/coordinator_https_001'
        r=verify_runtime_display(root/'RUNTIME_RECEIPT.json',root/'chrome/BROWSER_RECEIPT.json')
        self.assertEqual((r['status'],r['crc_pass'],r['decoded_frames'],r['displayed_frame_count']),('PASS',6,6,6))
        device=load(root/'GETUSERMEDIA_DEVICE.json');self.assertTrue(device['synthetic']);self.assertTrue(device['device']['secure'])
        self.assertIn('fake',device['device']['label'])
        command=load(root/'chrome/COMMAND.json')['argv']
        self.assertIn('--use-fake-device-for-media-stream',command)
        self.assertTrue(any(x.startswith('--ignore-certificate-errors-spki-list=') for x in command))
        self.assertNotIn('--ignore-certificate-errors',command)

    def test_actual_https_roles_origin_host_and_handshake_are_qualified_locally(self):
        r=load(PROJECT/'results/coordinator_https_001/HTTPS_ACCESS_TESTS.json')
        self.assertEqual(r['status'],'PASS');self.assertFalse(r['trust_installed']);self.assertFalse(r['physical_client_tested'])
        self.assertTrue(all(x['status']=='PASS' for x in r['checks']))

    def test_actual_pause_startup_and_fresh_resume_preserve_run_identity(self):
        root=PROJECT/'results/coordinator_lifecycle_001';r=load(root/'LIFECYCLE_RECEIPT.json')
        self.assertEqual(r['status'],'PASS');self.assertEqual(r['owned_processes_after'],[])
        self.assertEqual(load(root/'RESUME_CHECK_PAUSED.json')['checkpoint_status'],'PAUSED')
        first=load(root/'pause_during_startup/CONFIG.json');second=load(root/'fresh_resume/CONFIG.json')
        self.assertNotEqual(first['session_id'],second['session_id']);self.assertNotEqual(first['root'],second['root'])
        for name in ['pause_during_startup','fresh_resume']:
            process=load(root/name/'PROCESS.json');terminal=load(root/name/'PROCESS_TERMINAL.json')
            self.assertTrue(terminal['observed_terminal']);self.assertEqual(terminal['process_identity'],process['process_identity'])
            self.assertEqual(load(root/name/'RUNTIME_RECEIPT.json')['validated'],0)
