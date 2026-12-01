"""Bind a live encoder job and a completed P3 RX grid before the session ends."""
from pathlib import Path

from ..contracts import P3_SESSION
from ..runtime import RuntimeLedger, transaction_path, validate_transaction_for
from ...communication.decoder_core import DecodeSource
from ...storage import checked, descriptor, load


def context(config):
    cfg = load(config)
    if (cfg['schema'] != 'HELIX_P3_CONTINUOUS_SESSION_V1' or cfg['input']['kind'] != 'RUNTIME_JOBS'
            or cfg['mode'] not in ('OFFLINE_SHIM', 'PHYSICAL_CONDUCTED')):
        raise ValueError('P3 camera config required')
    checked(cfg['encoder_config'])
    return dict(max_grids=cfg['max_grids'], source_documents=dict(
        native_config=descriptor(config), encoder_config=cfg['encoder_config']))


class CameraLedger(RuntimeLedger):
    def load_session(self, config):
        return context(config)


def live_grid(config, ordinal):
    ctx = context(config)
    txn = validate_transaction_for(ctx, ordinal)['transaction']
    pin = descriptor(transaction_path(ctx, ordinal))
    job = load(config.parent/f'TX_{ordinal}.json')
    grid_path = config.parent/'p3_run'/f'Grid_{ordinal}.json'
    row = load(grid_path)
    admitted = dict(row['runtime_transaction'])
    admitted['size_bytes'] = int(admitted['size_bytes'])
    if (job != dict(schema='HELIX_NATIVE_TX_JOB_V1', ordinal=ordinal, config_sha256=ctx['source_documents']['native_config']['sha256'], transaction=pin)
            or int(row['ordinal']) != ordinal or row['capture']['complete'] != 'true'
            or admitted != pin or row['tx_sha256'] != txn['tx_waveform']['sha256']):
        raise ValueError('P3 RX grid is not bound to this camera transaction')
    raw = descriptor(checked(dict(row['raw'], size_bytes=int(row['raw']['size_bytes'])), size=97440))
    if Path(raw['path']) != config.parent/'p3_run/engine/raw'/f'Packet_{ordinal}.bin':
        raise ValueError('P3 camera RX path differs from native capture')
    cfg = load(config)
    source = DecodeSource(f"{cfg['run_id']}_G{ordinal}", P3_SESSION, raw, txn['expected_tb']['sha256'],
                          txn['frame']['jpeg'], txn['frame']['frame_id'], txn['chunk_index'])
    return source, dict(upstream_grid_receipt=descriptor(grid_path), runtime_transaction=pin,
                        p3_ordinal=ordinal, p3_mode=cfg['mode'])
