"""Verify the saved original-MAC -> PFS -> C -> SDK stop transaction."""
from pathlib import Path
import sys
import zlib

from helix_isac.storage import atomic_json, checked, descriptor, load
from helix_isac.transport.platform_mac import decode_xgmii
from helix_isac.transport.platform_owner import read_axis


def analyze(root):
    work = root / 'work'
    native = load(root / 'CONTEXT_PLATFORM_C_QA.json')
    assert native['status'] == 'PASS_CONTEXT_OUTER_ORIGINAL_MAC_PFS_NATIVE_SUPERVISOR_SINGLE_SDK_STOP'
    counts = {key: int(value) for key, value in (line.split()
        for line in (work / 'OUTER_PLATFORM_COUNTS.tsv').read_text().splitlines())}
    assert counts['native_prefix_before_fault'] == 1
    assert counts['good_mac'] == counts['bad_frame'] == counts['bad_fcs'] == counts['fifo_bad'] == 1
    assert counts['guard_faults'] & 11 == 11 and counts['overflow'] == 0
    assert counts['validated_before_fault'] == counts['envelopes_before_fault'] == 1
    assert counts['validated'] == counts['envelopes'] == 0
    assert counts['observed_hre_beats'] == 12 and counts['observed_hre_packets'] == counts['dma_packets'] == 1
    assert counts['first_causes'] & (1 << 6) and counts['raw_reset_faults'] == 0
    assert counts['irq'] == counts['snapshot'] == 1
    assert all(counts[key] == 0 for key in ['inputs', 'selected', 'context_windows', 'context_starts', 'udp_run', 'rf_run'])
    wire = checked(native['fault_wire']).read_bytes()
    request = checked(native['fault_request']).read_bytes()
    played, _, _ = decode_xgmii((work / 'OUTER_BAD_FCS_XGMII.hex').read_text().splitlines())
    assert played == [wire] and wire[42:-4] == request
    assert int.from_bytes(wire[-4:], 'little') ^ zlib.crc32(wire[:-4]) == 1 << 24
    sdk = load(root / 'DMA0_RTL_C_QA.json')
    runtime = load(checked(sdk['runtime_library']))
    checked(runtime['binary'])
    assert runtime['mappings'] and not runtime['old_fixture_libraries_loaded']
    assert sdk['single_register_image'] and not sdk['callback_errors']
    rows = sdk['source_rows']
    assert [row['serial'] for row in rows] == list(range(1, len(rows) + 1))
    for row in rows:
        for key in ['request', 'reply', 'model_observation']:
            checked(row[key])
        assert load(checked(row['model_observation'])) == row['model_status']
        assert row['model_status']['unknown_fault_state'] == 0
    assert not any(row['kind'] in (50, 51) for row in rows)
    fault_rows = [row for row in rows if row['kind'] == 131]
    assert len(fault_rows) == 1
    stop_rows = native['failed_step_rows']
    assert rows[stop_rows[0]['serial']-1:stop_rows[-1]['serial']] == stop_rows
    assert stop_rows[0]['kind'] == 44 and stop_rows[0]['offset'] == 8 and stop_rows[0]['data'] & 2
    assert stop_rows[0]['sdk_owners_before_access'][:3] == [2, 1, 2]
    assert all(row['sdk_owners_before_access'][:3] == [5, 6, 4] for row in stop_rows[1:])
    events = sdk['events']
    assert events[:len(native['all_device_events'])] == native['all_device_events']
    for ordinal in native['stop_event_ordinals']:
        event = events[ordinal]
        assert event[0] == 2 and event[1] in (0, 0x30) and event[3] in (0x10000, 0x20000)
        assert stop_rows[0]['sdk_device_events_before_access'] <= ordinal < stop_rows[1]['sdk_device_events_before_access']
    assert len(native['stop_event_ordinals']) == 2
    assert native['scheduler']['stopped'] == native['scheduler']['stop_requests'] == 1
    assert native['scheduler']['errors'] == native['guard']['monitor_fault'] == 0
    assert native['guard']['bank_valid'] == 1 and native['guard']['bank'][13] == counts['first_causes']
    assert native['dma']['phase'] == 3 and native['dma']['stable_halts'] >= 2
    assert native['dma']['isolated'] == native['dma']['stop_calls'] == 1
    # The sole successful control reply is actual C output on this same MAC.
    packed = (root / 'fresh/HRT_1.bin').read_bytes()
    axis = read_axis((work / 'AXIS.tsv').read_text().splitlines(), owner_column=True)
    frames, starts, terms = decode_xgmii((work / 'XGMII.hex').read_text().splitlines())
    assert len(axis) == len(frames) == len(starts) == len(terms) == 1
    assert axis[0]['owner'] == 0 and not axis[0]['bad']
    assert frames[0] == axis[0]['data'] + zlib.crc32(axis[0]['data']).to_bytes(4, 'little')
    assert frames[0][42:-4] == packed[32:]
    assert int.from_bytes(packed[8:16], 'little') == 1
    hre_words = (work / 'HRE.hex').read_text().split()
    assert len(hre_words) == counts['observed_hre_beats']
    hre = b''.join(int(word, 16).to_bytes(8, 'little') for word in hre_words)
    assert len(hre) == 96 and hre[32:] == (root / 'fresh/HRC_1.bin').read_bytes()
    assert int.from_bytes(hre[8:16], 'little') == 1
    assert (work / 'TAP.hex').stat().st_size == 0
    atomic_json(root / 'QA.json', dict(
        status='PASS_CONTEXT_OUTER_ORIGINAL_MAC_PFS_NATIVE_SUPERVISOR_SDK_STOP_MODEL',
        c=descriptor(root / 'CONTEXT_PLATFORM_C_QA.json'), counts=counts,
        native_runtime=sdk['runtime_library'], callback_count=len(rows),
        original_mac_bad_fcs_wire=descriptor(work / 'OUTER_BAD_FCS_XGMII.hex'),
        native_prefix_control_transactions=1, good_ethernet_tx_frames=1,
        bad_fcs_rx_frames=1, stop_requests=1, dual_sdk_channels_stopped=True,
        stop_before_next_nonce_or_bank_callback=True, receive_ioc_or_new_hre_required=False,
        full_outer_hierarchy_instantiated=True, actual_c_supervisor_error_handling_exercised=True,
        actual_dma_cache_or_physical_irq_exercised=False,
        active_fft_fault_or_complete_tx_sdk_flow_qualified=False,
        physical_rf_stop_or_25ms_qualified=False, indefinite_streaming_or_video_or_coherent_rd_qualified=False,
        new_top_mapped_cdc_or_routed_timing_qualified=False,
        cb_tb_crc_evaluations=0, hardware_accessed=False, rf_operations=0))
    print(f'PASS Context outer MAC/PFS/native HSC-HFS/SDK dual stop; callbacks={len(rows)}, prefix1, RX IOC absent')


if __name__ == '__main__':
    analyze(Path(sys.argv[1]).resolve())
