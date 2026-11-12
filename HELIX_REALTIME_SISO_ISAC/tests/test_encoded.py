"""Source-mapping preflight; dummy waveforms do not claim encoder validity."""
import io
from pathlib import Path
import tempfile
import unittest
import numpy as np
from PIL import Image
from helix_isac.communication.encoded import encoded_transactions
from helix_isac.storage import atomic_bytes,atomic_json,descriptor,load
from tools.helix_isac_demo.framing import pack_frame_tbs


def mapping_fixture(root):
    out=io.BytesIO()
    Image.fromarray(np.random.default_rng(4900).integers(0,256,(90,160,3),dtype=np.uint8)).save(out,format='JPEG',quality=60)
    jpeg=out.getvalue();atomic_bytes(root/'camera.jpg',jpeg)
    blocks=pack_frame_tbs(1,1234,jpeg)
    tb_rows=[];waves=[]
    for i,block in enumerate(blocks):
        tb=root/f'{i}.tb';wave=root/f'{i}.bin'
        atomic_bytes(tb,block);atomic_bytes(wave,bytes([i])*97440)
        tb_rows.append(descriptor(tb));waves.append(descriptor(wave))
    frame=dict(schema='HELIX_CAMERA_FRAME_V1',rf_transmitted=False,frame_id=1,
        source_id='MOCK_MAPPING',camera_unix_ns=1234,jpeg=descriptor(root/'camera.jpg'),
        jpeg_sha256=descriptor(root/'camera.jpg')['sha256'],transport_blocks=tb_rows)
    atomic_json(root/'FRAME.json',frame)
    record=dict(status='PASS',hardware_accessed=False,rf_operations=0,
        jobs=[dict(ordinal=0,frame=dict(receipt=descriptor(root/'FRAME.json'),frame_id=1,
                     source_id='MOCK_MAPPING',jpeg_sha256=frame['jpeg_sha256']),waveforms=waves)])
    path=root/'ENCODE_RECEIPT.json';atomic_json(path,record)
    return path


class EncodedTransactionTests(unittest.TestCase):
    def test_every_tb_keeps_its_waveform_and_chunk_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            path=mapping_fixture(Path(directory));rows=encoded_transactions(path)
            self.assertGreater(len(rows),1)
            self.assertEqual([x['chunk_index'] for x in rows],list(range(len(rows))))
            self.assertEqual([x['tx_waveform'] for x in rows],load(path)['jobs'][0]['waveforms'])
            self.assertTrue(all(x['encoder_job_ordinal']==0 and x['total_chunks']==len(rows) for x in rows))

    def test_missing_waveform_cannot_silently_drop_a_tb(self):
        with tempfile.TemporaryDirectory() as directory:
            path=mapping_fixture(Path(directory));value=load(path)
            value['jobs'][0]['waveforms'].pop();atomic_json(path,value)
            with self.assertRaisesRegex(ValueError,'TB/waveform count'):encoded_transactions(path)

    def test_flattened_budget_counts_tbs_instead_of_frame_jobs(self):
        with tempfile.TemporaryDirectory() as directory:
            path=mapping_fixture(Path(directory))
            with self.assertRaisesRegex(ValueError,'budget exceeded'):encoded_transactions(path,max_grids=1)

    def test_reordered_queued_tb_rejected_even_when_hashes_are_valid(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);path=mapping_fixture(root);frame=load(root/'FRAME.json')
            frame['transport_blocks'].reverse();atomic_json(root/'FRAME.json',frame)
            value=load(path);value['jobs'][0]['frame']['receipt']=descriptor(root/'FRAME.json');atomic_json(path,value)
            with self.assertRaisesRegex(ValueError,'canonical TB'):encoded_transactions(path)
