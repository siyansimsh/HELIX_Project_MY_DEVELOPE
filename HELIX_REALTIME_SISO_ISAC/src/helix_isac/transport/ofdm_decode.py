"""Prepare reference-free canonical decode, then compare only decoded products."""
from pathlib import Path
from io import BytesIO
import numpy as np
from PIL import Image

from ..storage import REPO, atomic_json, atomic_bytes, descriptor, checked, load
from .fft_numeric import unpack_grid, RX_SCALE, ACTIVE, SYMBOLS, error_metrics


def prepare(root):
    binding = load(root/'NUMERIC_INPUT_BINDING.json')
    host = load(root/'OFDM_HOST_QA.json')
    worker = load(checked(load(checked(binding['encoded_job']))['worker_config']))
    for pin in binding['profile_artifacts']:
        checked(pin)
    profile = Path(worker['profile_dir'])
    q = load(profile/'phy_contract.json')
    output = root/'decoded'
    output.mkdir()
    job = dict(contract='HELIX_HOST_JOB_V1', operation='decode', public_dir=str(profile), phy=q,
        inputs=[dict(index=0, attempt_id='OFDM_ACTUAL_MAC_HOST_0', path=host['raw']['path'], sha256=host['raw']['sha256'])],
        output=str(output))
    atomic_json(root/'DECODE_JOB.json', job)
    return root/'DECODE_JOB.json'


def analyze(root, *, output_root=None):
    from tools.helix_isac_demo.framing import FrameAssembler, validated_fragment_payload
    binding = load(root/'NUMERIC_INPUT_BINDING.json')
    host = load(root/'OFDM_HOST_QA.json')
    summary = load(root/'decoded/backend_summary.json')
    assert summary['reference_payload_used_for_decoding'] is False
    packets = summary['packets']
    if len(packets) != 1 or packets[0]['status'] != 'decoded':
        raise ValueError('OFDM_CANONICAL_DECODER_NOT_COMPLETED')
    packet = packets[0]
    if not packet['crc_pass'] or not packet['nr_tb_crc_pass'] or packet['code_block_crc_errors'] != [0, 0, 0]:
        raise ValueError('OFDM_CANONICAL_CB_TB_CRC_FAILED')
    if packet['raw_sha256'] != host['raw']['sha256']:
        raise ValueError('OFDM_DECODER_RAW_IDENTITY')
    tb = root/'decoded'/packet['decoded_tb']['path']
    if descriptor(tb)['sha256'] != packet['decoded_tb']['sha256']:
        raise ValueError('OFDM_DECODED_TB_HASH')
    # Reference comparison follows independent decode. Earlier input-lineage
    # validation may read source artifacts; no reference payload is given to DSP.
    encoded = load(checked(binding['encoded_job']))
    admission = load(checked(encoded['admission']))
    if tb.read_bytes() != checked(admission['inputs'][0]).read_bytes():
        raise ValueError('OFDM_DECODED_TB_IDENTITY')
    frame = FrameAssembler().ingest(validated_fragment_payload(tb.read_bytes()), now_ns=1)
    if frame is None:
        raise ValueError('OFDM_FRAME_NOT_COMPLETE')
    original = load(checked(encoded['job']['frame']['receipt']))
    if frame.jpeg != checked(original['jpeg']).read_bytes() or frame.frame_id != original['frame_id']:
        raise ValueError('OFDM_DECODED_JPEG_IDENTITY')
    output_root = root if output_root is None else Path(output_root)
    target = output_root/('decoded/RECEIVED.jpg' if output_root == root else 'RECEIVED.jpg')
    atomic_bytes(target, frame.jpeg)
    image = Image.open(BytesIO(frame.jpeg))
    image.load()
    raw = checked(host['raw']).read_bytes()
    words = np.frombuffer(raw, dtype='<i2').reshape(-1, 4).astype(np.float64)
    grid = (words[:, :2].reshape(-1)+1j*words[:, 2:].reshape(-1)).reshape((ACTIVE, SYMBOLS), order='F')/RX_SCALE
    metrics = error_metrics(grid, unpack_grid(checked(binding['canonical_waveform']).read_bytes()))
    result = dict(schema='HELIX_OFDM_FULL_PATH_DECODE_QA_V1', status='PASS_IDEAL_OFDM_FULL_PATH_CB_TB_JPEG',
        input_binding=descriptor(root/'NUMERIC_INPUT_BINDING.json'), host_receipt=descriptor(root/'OFDM_HOST_QA.json'),
        decoder_job=descriptor(root/'DECODE_JOB.json'), decoder_summary=descriptor(root/'decoded/backend_summary.json'),
        received_raw=host['raw'], decoded_tb=descriptor(tb), expected_tb=admission['inputs'][0],
        decoded_jpeg=descriptor(target), expected_jpeg=original['jpeg'], frame_id=frame.frame_id,
        jpeg_dimensions=list(image.size), complete_frames=1, crc_evaluated_tbs=1, code_blocks_passed=3,
        nr_tb_crc_pass=True, received_grid_metrics=metrics,
        numerical_source='IDEAL_OFDM_FROM_ARCHIVED_CANONICAL_GRID_NOT_ORIGINAL_TX_OR_RF',
        decoder_reference_payload_used=False, browser_display_tested=False, new_camera_acquisition=False,
        original_tx_rtl_simulated=False, physical_transport_qualified=False, rf_acquisitions=0,
        hardware_accessed=False, rf_operations=0, board_commands=0, deployment_operations=0)
    atomic_json(output_root/'OFDM_DECODE_QA.json', result)
    return result


def analyze_saved(receipt, root, *, entry, started_ns, standby=False):
    """Complete only the retained post-DSP assembler-method failure."""
    from ..runner import admit
    from ..checkpoint import source_identity
    owner = admit(root, entry, started_ns=started_ns)
    if standby:
        owner.standby()
    owner.check_stop()
    failure = None
    result = source = None
    try:
        owner.archive(source_identity())
        source = descriptor(receipt.resolve(strict=True))
        previous = load(checked(source))
        old_root = Path(source['path']).parent
        if previous['schema'] != 'HELIX_OFDM_HOST_RECEIPT_V1' or previous['status'] != 'FAILED' or previous['failure'] != "AttributeError: 'FrameAssembler' object has no attribute 'accept'":
            raise ValueError('only retained completed OFDM Host/DSP assembler-method failure is supported')
        for row in previous['commands']:
            for key in ['command','stdout','stderr','process','terminal']:
                checked(row[key])
            if row['returncode'] or load(checked(row['process']))['process_identity'] != load(checked(row['terminal']))['process_identity']:
                raise ValueError('retained tool did not exit successfully')
            for pin in row['tool'].values():
                checked(pin)
            if row['simulation_kernel']:
                checked(row['simulation_kernel'])
        if len(previous['commands']) != 6 or previous['commands'][-1]['name'] != 'canonical_decode':
            raise ValueError('retained complete simulation and canonical decode required')
        checked(previous['oracle'])
        checked(previous['numeric_input'])
        for row in load(checked(previous['source_archive']))['files']:
            checked(row['archive'])
        for pin in previous['compile_inputs'] + previous['vendor_library_pins']:
            checked(pin)
        owner.check_stop()
        result = analyze(old_root, output_root=root)
    except BaseException as error:
        failure = f'{type(error).__name__}: {error}'
    finally:
        atomic_json(root/'OFDM_SAVED_ANALYSIS_RECEIPT.json', dict(schema='HELIX_OFDM_SAVED_ANALYSIS_V1',
            status='FAILED' if failure else 'PASS', failure=failure, original_receipt=source,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            oracle=descriptor(root/'OFDM_DECODE_QA.json') if result else None, execution_mode='SAVED_COMPLETED_DSP_ANALYSIS',
            new_simulations=0, new_decoder_invocations=0, new_crc_evaluations=0,
            consumed_prior_crc_evaluated_tbs=1 if result else 0, source_receipt_modified=False,
            hardware_accessed=False, rf_operations=0, board_commands=0, deployment_operations=0,
            physical_transport_qualified=False, owned_processes_after=owner.others()))
        owner.finish('FAILED' if failure else 'PASS', failure)
        from ..cli import save_current
        save_current('ACTIVE' if not owner.others() else 'INTERRUPTED_OR_UNKNOWN')
    if failure:
        raise RuntimeError(failure)
    print(root/'OFDM_SAVED_ANALYSIS_RECEIPT.json')
