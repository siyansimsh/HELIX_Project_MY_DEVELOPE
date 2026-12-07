"""Bind one received replay window to one encoded camera fragment before decoding."""
from .capture import capture_id, session_grids
from ..contracts import P3_SESSION
from ...communication.decoder_core import DecodeSource
from ...communication.encoded import job_transactions
from ...communication.encoder_session import validate_encoded_job
from ...storage import checked, descriptor, load


def bind(config, index):
    settings = load(config)
    if settings.get('storage_format') == 'P3_IQ_PACK_V1' and settings['schema'] == 'P3_TDM_HOST_V2':
        from .packed_grid import bind as bind_packed
        return bind_packed(config, index)
    if settings['schema'] == 'P3_TDM_HOST_V2':
        return bind_burst(config, index)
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

def bind_burst(config, index):
    """Resolve a verified w1 and its actual submitted TX from the same native burst."""
    root = config.parent
    entry_file = root/'decode_inputs'/f'{index:04d}.json'
    entry = load(entry_file)
    settings = load(config)
    cfg = root/'P3_SESSION_CONFIG.json'
    native = load(cfg)
    seq = entry['burst']
    folder = root/'p3_run'/f'Burst_{seq}'
    receipt = checked(entry['receipt'], root=folder)
    r = load(receipt)
    job_path = root/f'JOB_{seq}.json'
    job = load(job_path)
    if (receipt != folder/'BURST.json' or checked(dict(r['job'],size_bytes=int(r['job']['size_bytes']))) != job_path
            or r['schema'] != 'P3_TDM_BURST_V2' or int(r['burst']) != seq or job['index'] != seq
            or r['run_id'] != native['run_id'] or r['run_id'] != settings['run_id']
            or r['mode'] != settings['mode'] or r['config_sha256'] != descriptor(cfg)['sha256']
            or job['config_sha256'] != r['config_sha256'] or r['role'] != job['role'] or r['role'] != 'COMM'
            or r['status'] != 'COMPLETE' or int(r['replay_copies']) != 2 or int(r['drain_sent']) != 2
            or int(r['drain_received']) != 2 or int(r['done32_after'])-int(r['done32_before']) != 2):
        raise ValueError('mixed session camera burst identity mismatch')
    txn = job_transactions(validate_encoded_job(checked(job['encoded'],root=root))['job'])[job['chunk']]
    rows = [load(folder/f'Grid_{i}.json') for i in (0, 1)]
    for i, row in enumerate(rows):
        if (int(row['ordinal']) != i or row['capture']['complete'] != 'true' or int(row['stamp']['lost'])
                or dict(row['tx_waveform'],size_bytes=int(row['tx_waveform']['size_bytes'])) != txn['tx_waveform']
                or job['waveform'] != txn['tx_waveform']):
            raise ValueError('wrong encoded camera fragment or capture')
    if (int(rows[1]['stamp']['seq'])-int(rows[0]['stamp']['seq'])) % 2**32 != 1:
        raise ValueError('camera stamp sequence gap')
    raw = dict(rows[1]['raw'],size_bytes=97440)
    if checked(raw,root=folder,size=97440) != folder/'raw/Packet_1.bin':
        raise ValueError('wrong w1 raw')
    source = DecodeSource(f"{r['run_id']}_B{seq}_G1",P3_SESSION,raw,txn['expected_tb']['sha256'],
                          txn['frame']['jpeg'],txn['frame']['frame_id'],txn['chunk_index'])
    return source, dict(tdm_decode_index=index, tdm_input=descriptor(entry_file),
                        upstream_grid_receipt=descriptor(folder/'Grid_1.json'))
