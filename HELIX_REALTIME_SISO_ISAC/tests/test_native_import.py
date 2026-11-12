from pathlib import Path
from dataclasses import replace
import tempfile
import unittest
from helix_isac.capture.native import import_native,native_inputs,validate_input
from helix_isac.storage import PROJECT,atomic_json,descriptor,load
from helix_isac.communication.decoder_core import DecodeSource,decode_finite

TESTS=PROJECT/'results/native_session_tests_006/NATIVE_SESSION_TESTS.json'
RUN=TESTS.parent/'success'


class NativeImportTests(unittest.TestCase):
    def test_actual_capture_is_synthetic_and_transaction_bound(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'input.json'
            result=import_native(TESTS,RUN,path)
            self.assertEqual(result['source_kind'],'SYNTHETIC_UDP_LOOPBACK')
            self.assertEqual(len(result['inputs']),2)
            self.assertNotEqual(result['inputs'][0]['raw']['sha256'],result['inputs'][1]['raw']['sha256'])
            self.assertEqual(validate_input(path),result)

    def test_diagnostic_grid_cannot_be_published(self):
        for scenario in ('p3_starvation','timeout_no_data','timeout_partial'):
            with self.subTest(scenario=scenario),self.assertRaisesRegex(ValueError,'successful native case'):
                native_inputs(TESTS,TESTS.parent/scenario)

    def test_independent_native_runs_have_distinct_capture_identity(self):
        first=native_inputs(PROJECT/'results/native_session_tests_005/NATIVE_SESSION_TESTS.json',
                            PROJECT/'results/native_session_tests_005/success')
        second=native_inputs(TESTS,RUN)
        self.assertEqual(first['capture_identity_scheme'],'CONFIG_DESCRIPTOR_V1')
        self.assertNotEqual(first['inputs'][0]['capture_id'],second['inputs'][0]['capture_id'])

    def test_early_input_identity_remains_readable_as_legacy(self):
        old=validate_input(PROJECT/'results/native_capture_input_001.json')
        self.assertNotIn('capture_identity_scheme',old)

    def test_source_kind_relabel_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'input.json';value=import_native(TESTS,RUN,path)
            value['source_kind']='SAVED_RF_REPLAY';atomic_json(path,value)
            with self.assertRaisesRegex(ValueError,'input kind'):validate_input(path)

    def test_upstream_capture_relabel_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'input.json';value=import_native(TESTS,RUN,path)
            value['inputs'][0]['capture_id']='another_capture';atomic_json(path,value)
            with self.assertRaisesRegex(ValueError,'pinned source bindings'):validate_input(path)

    def test_config_cannot_swap_measured_tx(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);run=root/'success';(run/'native_run').mkdir(parents=True)
            original=load(TESTS);success=dict(original['scenarios'][0])
            native=load(Path(success['native_receipt']['path']))
            atomic_json(run/'native_run/NATIVE_RECEIPT.json',native)
            success['native_receipt']=descriptor(run/'native_run/NATIVE_RECEIPT.json')
            original['scenarios']=[success]
            atomic_json(root/'tests.json',original)
            config=load(RUN/'CONFIG.json');config['measured'].reverse()
            atomic_json(run/'CONFIG.json',config)
            with self.assertRaisesRegex(ValueError,'TX reservation identity'):
                native_inputs(root/'tests.json',run)

    def test_decoder_cannot_drop_expected_frame_binding(self):
        path=PROJECT/'results/native_capture_input_002.json'
        capture=validate_input(path)
        sources=[DecodeSource(x['capture_id'],capture['source_kind'],x['raw'],
            x['expected_tb_post_decode']['sha256'],x['expected_jpeg_post_decode'],
            x['expected_frame_id'],x['expected_p0_chunk_index']) for x in capture['inputs']]
        sources[0]=replace(sources[0],expected_frame_id=None,expected_jpeg=None)
        with tempfile.TemporaryDirectory() as directory,self.assertRaisesRegex(ValueError,'source differs from capture binding'):
            decode_finite(sources,capture['profile'],Path(directory)/'unused',
                          documents=dict(capture_input=descriptor(path)))
