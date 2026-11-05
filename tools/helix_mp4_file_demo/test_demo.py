import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from demo import check_claims, check_descriptor, snapshot


def claims():
    context = {'batch_id': 'TEST_ONLY_NO_RF', 'chunks': []}
    result = dict(batch_id=context['batch_id'], status='FULL_FILE_SHA_PASS_ONCE',
                  error=None, attempted_chunks=3, not_started=[], chunks=[], decode={'chunks': []})
    for i in range(3):
        sha = str(i) * 64
        context['chunks'].append(dict(wire_index=i, attempt_id=f'TEST_C{i}', reference={'sha256': sha}))
        result['chunks'].append(dict(wire_index=i, attempt_id=f'TEST_C{i}',
            classification='RX72_CAPTURE_CONTRACT_PASS',
            transport=dict(complete=True, bytes=97440, datagrams=12, pcap_equals_raw=True)))
        result['decode']['chunks'].append(dict(wire_index=i, status='PASS', tb_crc_pass=True,
            cb_crc_errors=[0, 0, 0], target_identity_pass=True, decoded_tb_sha256=sha, expected_tb_sha256=sha))
    return result, context


class GateTests(unittest.TestCase):
    def test_complete_claim(self):
        check_claims(*claims())

    def test_timeout_prevents_playback_even_with_stale_decode_pass(self):
        r, c = claims()
        r['chunks'][1]['classification'] = 'TRANSPORT_FAIL'
        with self.assertRaises(ValueError):
            check_claims(r, c)

    def test_crc_failure_prevents_playback_even_with_pass_label(self):
        r, c = claims()
        r['decode']['chunks'][1]['cb_crc_errors'] = [0, 1, 0]
        with self.assertRaises(ValueError):
            check_claims(r, c)

    def test_missing_or_duplicate_chunk_prevents_playback(self):
        for duplicate in (False, True):
            r, c = claims()
            r['decode']['chunks'].pop()
            if duplicate:
                r['decode']['chunks'].append(copy.deepcopy(r['decode']['chunks'][0]))
            with self.assertRaises(ValueError):
                check_claims(r, c)

    def test_foreign_batch_or_payload_prevents_playback(self):
        for foreign_batch in (False, True):
            r, c = claims()
            if foreign_batch:
                r['batch_id'] = 'OTHER_BATCH'
            else:
                r['decode']['chunks'][0]['decoded_tb_sha256'] = 'f' * 64
            with self.assertRaises(ValueError):
                check_claims(r, c)

    def test_changed_file_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'file'
            p.write_bytes(b'old')
            d = dict(path=str(p), size_bytes=3, sha256=hashlib.sha256(b'old').hexdigest())
            check_descriptor(d)
            p.write_bytes(b'new')
            with self.assertRaises(ValueError):
                check_descriptor(d)

    def test_progress_comes_only_from_published_capture_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(snapshot(root)['received'], 0)
            context = {'chunks': [dict(wire_index=i, attempt_id=f'TEST_C{i}', capture_root=str(root/f'C{i}')) for i in range(3)]}
            (root/'RUN_CONTEXT.json').write_text(json.dumps(context))
            for i, c in enumerate(context['chunks']):
                p = Path(c['capture_root']); p.mkdir()
                (p/'RUN_RESULT.json').write_text(json.dumps(dict(run_id=c['attempt_id'],
                    classification='RX72_CAPTURE_CONTRACT_PASS', transport=dict(bytes=97440, datagrams=12))))
                state = snapshot(root)
                self.assertEqual(state['received'], i+1)
                self.assertFalse(state['complete'])
                self.assertNotIn('media', state)


if __name__ == '__main__':
    unittest.main()
