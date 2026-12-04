"""Bind one received replay window to one encoded camera fragment before decoding."""
from .capture import capture_id, session_grids
from ..contracts import P3_SESSION
from ...communication.decoder_core import DecodeSource
from ...communication.encoded import job_transactions
from ...communication.encoder_session import validate_encoded_job
from ...storage import checked, descriptor, load


def bind(config, index):
    root = config.parent
    binding = root / 'decode_inputs' / f'{index:04d}.json'
    entry = load(binding)
    receipt_path = checked(entry['receipt'], root=root)
    rc, grids = session_grids(receipt_path)
    cfg = checked(entry['native_config'], root=root)
    child = load(cfg)
    if (receipt_path != cfg.parent/'p3_run/P3_SESSION_RECEIPT.json' or child['run_id'] != rc['run_id']
            or rc['config_sha256'] != entry['native_config']['sha256'] or rc['status'] != 'COMPLETE'
            or rc['mode'] != load(config)['mode'] or int(rc['replay_copies']) != 2 or len(grids) != 2):
        raise ValueError('camera replay/config identity mismatch')
    txn = job_transactions(validate_encoded_job(checked(entry['encoded']))['job'])[entry['chunk']]
    grid = grids[1]  # w0 retained separately as the opening transient
    row = load(checked(grid['grid_receipt']))
    wave = txn['tx_waveform']
    if child['input']['waveforms'] != [wave] or row['tx_waveform']['sha256'] != wave['sha256']:
        raise ValueError('camera replay did not carry this encoded fragment')
    source = DecodeSource(capture_id(rc, 1), P3_SESSION, grid['raw'], txn['expected_tb']['sha256'],
                          txn['frame']['jpeg'], txn['frame']['frame_id'], txn['chunk_index'])
    return source, dict(tdm_decode_index=index, tdm_input=descriptor(binding), upstream_grid_receipt=grid['grid_receipt'])
