"""Import the completed R0 ADC model and canonical decoder output into replay."""
from pathlib import Path

from tools.helix_isac_demo.framing import validated_fragment_payload
from tools.helix_live_monitor.python.helix_monitor.canonical import CanonicalReaders

from .contracts import R0_ADC_REPLAY, validate_phy
from .replay import SavedObservation, read_dmrs
from ..communication.frames import FrameDelivery
from ..storage import atomic_json, checked, descriptor, load


MODEL_PASS = 'PASS_FULL007_R0_CONTINUOUS_ADC_FFT_MAC_MODEL_ONLY'
DECODE_PASS = 'PASS_FULL007_R0_CONTINUOUS_ADC_MAC_CRC_AND_JPEG_MODEL_ONLY'


def _completed_receipt(pin, status):
    path = checked(pin)
    receipt = load(path)
    if (receipt.get('status') != status or receipt.get('first_failure') is not None
            or receipt.get('owned_processes_after') != []
            or receipt.get('hardware_accessed') is not False or receipt.get('rf_operations') != 0):
        raise ValueError('R0 source requires a completed offline receipt')
    qa = load(checked(receipt['qa'], path.parent))
    if qa.get('status') != status:
        raise ValueError('R0 receipt and review disagree')
    return path.parent, qa


def read_r0_replay(manifest):
    if manifest.get('hardware_accessed') is not False or manifest.get('rf_operations') != 0:
        raise ValueError('R0 ADC model replay is an offline source')
    model_dir, model = _completed_receipt(manifest['model_receipt'], MODEL_PASS)
    decode_dir, decode = _completed_receipt(manifest['decode_receipt'], DECODE_PASS)
    if decode['model_receipt'] != manifest['model_receipt']:
        raise ValueError('R0 decode refers to a different model batch')
    if (set(model['exact_rxm1_grids']) != {'1', '2'} or model['ethernet_fcs_verified'] != 24
            or not model['last_wire_term_udp_cycle'] < model['stop_host_bank_udp_cycle']
            or decode['evidence_kind'] != 'SINGLE_RUN_R0_ADC_MAC_GRID_WITHOUT_COMPENSATION'
            or decode['crc_pass_grids'] != 2 or decode['complete_grids_crc_evaluated'] != 2
            or decode['crc_fail_complete_grids'] != 0 or len(decode['rows']) != 2):
        raise ValueError('R0 needs both complete MAC grids, STOP and the two canonical CRC results')
    binding = load(checked(decode['payload_binding']))
    validate_phy(binding['phy'])
    summary = load(checked(decode['backend_summary'], decode_dir))
    if summary.get('reference_payload_used_for_decoding') is not False or len(summary['packets']) != 2:
        raise ValueError('R0 canonical decoder did not produce two independent packets')
    dmrs_path = checked(manifest['dmrs_export'])
    dmrs = load(dmrs_path)
    if (dmrs.get('contract') != 'HELIX_ISAC_DMRS_EXPORT_V1' or len(dmrs['rows']) != 2
            or dmrs['public_phy_sha256'] != binding['public_phy']['sha256']
            or dmrs['cross_acquisition_phase_comparable'] is not False):
        raise ValueError('R0 DMRS export differs from the decoded PHY or scope')

    readers = CanonicalReaders()
    delivery = FrameDelivery()
    observations = []
    for index, (row, packet) in enumerate(zip(decode['rows'], summary['packets'], strict=True)):
        raw = checked(row['raw'], decode_dir, size=97440)
        source_pin = model['exact_rxm1_grids'][str(index + 1)]
        checked(source_pin, model_dir, size=97440)
        raw_sha = row['raw']['sha256']
        acquisition = packet['attempt_id']
        if (row['packet'] != packet or packet['packet_index'] != index
                or row['observed_grid_ordinal'] != index
                or packet['raw_sha256'] != raw_sha or source_pin['sha256'] != raw_sha
                or packet.get('crc_pass') is not True or packet.get('nr_tb_crc_pass') is not True
                or packet['nr_tb_crc_remainder'] != 0 or packet['code_block_crc_errors'] != [0, 0, 0]):
            raise ValueError('R0 grid or CRC does not match the canonical decoder')
        tb = checked(row['decoded_tb'], decode_dir, size=2688)
        if tb != checked(packet['decoded_tb'], decode_dir/'decoded', size=2688):
            raise ValueError('R0 decoded TB is from a different packet')
        tb_sha = row['decoded_tb']['sha256']
        frame, sources = delivery.accept(validated_fragment_payload(tb.read_bytes(), tb_size=2688),
            dict(acquisition_id=acquisition, raw_sha256=raw_sha, decoded_tb_sha256=tb_sha), 0)
        if (frame is None or frame.jpeg != checked(row['jpeg'], decode_dir).read_bytes()
                or frame.frame_id != row['identity']['tx_identity']['frame_id']):
            raise ValueError('R0 replay JPEG differs from the delivered TB')

        pilot = dmrs['rows'][index]
        if (pilot['wire_index'] != index or pilot['acquisition_id'] != acquisition
                or pilot['raw_sha256'] != raw_sha or pilot['pilot_count'] != 580):
            raise ValueError('R0 DMRS is from a different grid')
        dmrs_pin = descriptor(Path(pilot['product']))
        if dmrs_pin['sha256'] != pilot['product_sha256']:
            raise ValueError('R0 DMRS product changed')
        product = checked(dmrs_pin, dmrs_path.parent)
        grid = readers.complex_samples(raw, 97440).reshape((1740, 14), order='F') / 1024.0
        cfr, subcarriers = read_dmrs(grid, product)
        for array in (grid, cfr, subcarriers):
            array.setflags(write=False)
        provenance = dict(model_receipt=manifest['model_receipt'], decode_receipt=manifest['decode_receipt'],
                          raw=row['raw'], dmrs=dmrs_pin, decoded_tb=row['decoded_tb'])
        observations.append(SavedObservation(acquisition, raw_sha, R0_ADC_REPLAY, grid, cfr,
            subcarriers, frame.jpeg, frame.frame_id, frame.sha256, tb_sha, True, provenance,
            sources, frame.capture_time_ns))
    return observations


def import_r0_replay(model: Path, decode: Path, dmrs: Path, output: Path):
    if output.exists():
        raise FileExistsError(output)
    manifest = dict(schema='HELIX_R0_ADC_REPLAY_V1', mode=R0_ADC_REPLAY,
                    model_receipt=descriptor(model), decode_receipt=descriptor(decode),
                    dmrs_export=descriptor(dmrs), hardware_accessed=False, rf_operations=0)
    observations = read_r0_replay(manifest)
    atomic_json(output, manifest)
    return len(observations)
