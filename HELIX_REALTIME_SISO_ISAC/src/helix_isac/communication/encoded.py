"""Flatten verified Camera encoder jobs into ordered per-TB transactions.

This checks the saved mapping and canonical payloads. Actual waveform-to-TB
correctness is established separately by fresh decoding, never by this label.
"""
from pathlib import Path
from ..storage import checked,load
from tools.helix_isac_demo.framing import pack_frame_tbs


def encoded_transactions(receipt_path: Path, *, max_grids=12) -> list[dict]:
    encoded=load(receipt_path)
    if encoded.get('status')!='PASS' or encoded.get('hardware_accessed') is not False or \
       encoded.get('rf_operations')!=0 or not 1<=len(encoded.get('jobs',[]))<=12:
        raise ValueError('finite canonical Camera encoder proof required')
    transactions=[];last_frame_id=-1
    for ordinal,job in enumerate(encoded['jobs']):
        if job.get('ordinal')!=ordinal:
            raise ValueError('Camera encoder jobs must be ordered')
        binding=job['frame'];frame=load(checked(binding['receipt']))
        if frame.get('schema')!='HELIX_CAMERA_FRAME_V1' or frame.get('rf_transmitted') is not False or \
           (frame['frame_id'],frame['source_id'],frame['jpeg_sha256']) != \
           (binding['frame_id'],binding['source_id'],binding['jpeg_sha256']):
            raise ValueError('camera/encoder identity mismatch')
        if frame['frame_id']<=last_frame_id:
            raise ValueError('native Camera wire frame IDs must be increasing within this session')
        last_frame_id=frame['frame_id']
        jpeg=checked(frame['jpeg']).read_bytes()
        if frame['jpeg']['sha256']!=frame['jpeg_sha256']:
            raise ValueError('camera JPEG identity mismatch')
        expected=pack_frame_tbs(frame['frame_id'],frame['camera_unix_ns'],jpeg)
        if len(expected)!=len(frame['transport_blocks']) or len(expected)!=len(job['waveforms']):
            raise ValueError('Camera TB/waveform count mismatch')
        if len(transactions)+len(expected)>max_grids:
            raise ValueError('finite decoder budget exceeded by flattened Camera TBs')
        for chunk,(tb,waveform,payload) in enumerate(zip(frame['transport_blocks'],job['waveforms'],expected)):
            if checked(tb,size=2688).read_bytes()!=payload:
                raise ValueError('camera payload does not bind the canonical TB')
            checked(waveform,size=97440)
            transactions.append(dict(ordinal=len(transactions),encoder_job_ordinal=ordinal,
                chunk_index=chunk,total_chunks=len(expected),tx_waveform=waveform,
                expected_tb=tb,frame=frame,frame_receipt=binding['receipt']))
    return transactions
