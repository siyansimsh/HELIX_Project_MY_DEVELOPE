"""Exercise the real V3 questionnaire in memory with archived conducted gate inputs."""
import runpy
from unittest.mock import patch
import unittest

import demo

class OtaAuthorization(unittest.TestCase):
    def setUp(self):
        entry = runpy.run_path(str(demo.v23.SUB/'scripts/p3-session'))
        self.authorize = entry['authorize']
        boot = demo.R/'p3_lab_20261209_P3PDUA_boot1'
        gate = boot/'BOOT_GATE/BOOT_GATE.json'
        self.args = entry['p'].parse_args([
            'authorize','--output',str(demo.R/'ota_test_memory_only.json'),
            '--card-readback',str(boot/'put_K1.json'),'--ota-boot-gate',str(gate),
            '--session-id',demo.load(gate)['session'],'--run-id','TEST_OTA_MEMORY','--operator','offline',
            '--max-grids','2160','--max-seconds','120','--demo-bounds','120','120','16',
            '--demo-extension-seconds','120'])
        writer = patch.dict(self.authorize.__globals__, atomic_json=self.capture)
        writer.start()
        self.addCleanup(writer.stop)
        self.writes = []
        self.questions = []

    def capture(self,path,data):
        self.writes.append(data)

    def answers(self, text):
        self.questions.append(text)
        return 'yes'

    def test_ota(self):
        with patch('builtins.input',self.answers):
            self.authorize(self.args)
        [auth] = self.writes
        self.assertEqual(auth['rf_environment'],'OTA')
        self.assertTrue(auth['confirmations']['ota_wiring_same_boot'])
        self.assertEqual(auth['boot_gate'],demo.descriptor(self.args.ota_boot_gate))
        self.assertEqual(auth['tdm']['total_grids'],2160)
        self.assertTrue(auth['antenna_or_amplifier_connected'])
        self.assertFalse(auth['external_amplifier'])
        self.assertNotIn('total_attenuation_db',auth)
        self.assertTrue(any('持續供電' in q and '13 cm' in q for q in self.questions))

    def test_decline(self):
        with patch('builtins.input',lambda text:'no' if '雙 VERT2450 約' in text else 'yes'):
            with self.assertRaisesRegex(SystemExit,'not all confirmations'):
                self.authorize(self.args)
        self.assertFalse(self.writes)

    def test_geometry(self):
        self.args.ota_geometry='雙 VERT2450 相距 0.5 m'
        with patch('builtins.input',self.answers):
            self.authorize(self.args)
        [auth] = self.writes
        self.assertEqual(auth['ota_geometry'],'雙 VERT2450 相距 0.5 m')
        self.assertTrue(any('目前雙 VERT2450 相距 0.5 m、外接衰減 0 dB、無放大器' in q for q in self.questions))
        self.assertFalse(any('13 cm' in q for q in self.questions))

    def test_default_geometry_not_recorded(self):
        with patch('builtins.input',self.answers):
            self.authorize(self.args)
        self.assertNotIn('ota_geometry',self.writes[0])

    def test_geometry_needs_ota(self):
        self.args.ota_boot_gate=None
        self.args.ota_geometry='雙 VERT2450 相距 0.5 m'
        with self.assertRaisesRegex(SystemExit,'--ota-geometry needs --ota-boot-gate'):
            self.authorize(self.args)
        self.assertFalse(self.writes)

    def test_wrong_boot(self):
        self.args.session_id='different_boot'
        with self.assertRaisesRegex(SystemExit,'gate/session/K1 mismatch'):
            self.authorize(self.args)
        self.assertFalse(self.writes)

if __name__=='__main__':
    unittest.main()
