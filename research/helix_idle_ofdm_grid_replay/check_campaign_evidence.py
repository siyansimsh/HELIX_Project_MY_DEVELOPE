#!/usr/bin/env python3
"""Read-only saved Campaign A evidence; never executes campaign commands."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CAMPAIGN = ROOT / 'results/operator_campaigns/exact4900_campaign_a_retest_01'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    manifest = json.loads((CAMPAIGN / 'manifest.json').read_text())
    transport = json.loads((CAMPAIGN / 'transport/Packet_0_transport.json').read_text())
    stages = json.loads((CAMPAIGN / 'stage_evidence.json').read_text())
    registers = manifest['phy']['pl_configuration_readback']['registers']
    delay = next(r for r in registers if r['address'] == '0xB0009000')
    assert int(delay['actual'], 16) == int(delay['expected'], 16) == 10447
    assert manifest['rf']['center_frequency_mhz'] == 4900
    assert manifest['rf']['rfdc_sample_rate_mhz'] == 3932.16
    assert manifest['phy']['bandwidth_mode'] == 'BW_MODE_LOW'
    assert manifest['phy']['tx_split'] == manifest['phy']['rx_split'] == 'SPLIT7_2x'
    receive = transport['receive']
    assert receive['status'] == 'timeout_no_data'
    assert receive['received_bytes'] == receive['observed_datagram_count'] == 0
    assert receive['expected_bytes'] == 97440
    assert receive['expected_datagram_count'] == 12
    assert receive['expected_fragment_lengths'] == [8192] * 11 + [7328]
    assert stages['pss_detection'] == stages['packet_sync_runtime'] == 'unavailable'
    packet = ROOT / 'fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/packet_sync.vhd'
    assert sha(packet) == 'ce33134917132e15c719d707612b186a10b93ff8dba95c8fafc90e85949cfe9c'
    paths = [CAMPAIGN / name for name in ('manifest.json', 'stage_evidence.json',
                                         'transport/Packet_0_transport.json', 'REPORT.md')]
    paths += [packet, ROOT / 'lib/radio_control.cpp', ROOT / 'arm_baremetal_app/tx_driver.c',
              ROOT / 'research/helix_demux_ready_upstream_audit/REPORT.md',
              ROOT / 'research/helix_demux_ready_upstream_audit/upstream/REPORT.md',
              ROOT / 'research/helix_ssb_transaction_tx_audit/REPORT.md',
              ROOT / 'research/exact4900_rx_export_replay/REPORT.md',
              ROOT / 'research/exact4900_campaign_a_retest_01/postrun_audit/REPORT.md']
    result = dict(
        scope='current read-only verification of saved evidence, not a new hardware observation',
        pins={str(p.relative_to(ROOT)): sha(p) for p in paths},
        fixed_rf=manifest['rf'],
        requested_phy={k: manifest['phy'][k] for k in
                       ('tx_split', 'rx_split', 'modulation', 'n_re', 'code_rate', 'bandwidth_mode')},
        saved_receive=receive,
        saved_stage_evidence=stages,
        saved_nic_delta=transport['nic']['delta'],
        receive_elapsed_ms=(transport['control_timeline']['receive_complete_ns'] -
                            transport['control_timeline']['receive_start_ns']) / 1e6,
        deployed_delay_readback=delay,
        simulation_delay=10392,
        original_packet_source_matches_failed_control=True,
        candidate_changes_not_deployed=True,
        tx72x_ssb_applicability='source and selected archived firmware route bypass SSB_LBM; grid contains PSS; shared setup side effects remain untested',
        boot_provenance=manifest['control']['boot_image_confirmation_source'],
        inference_limits=[
            'Host TX-completed log is not a DAC or RF completion measurement',
            'zero datagrams cannot localize PSS versus framing versus transport',
            'six zero NIC drop/error deltas do not prove all network traffic arrived',
            'complete-grid export early/late-arm success is conditional on a complete input grid',
            'candidate FFT equality does not validate original demux/packet_sync or deployed golden',
            'no RF spectrum or ADC pre-sync IQ was measured in this offline test'],
        pass_read_only_checks=True)
    with (HERE / 'CAMPAIGN_EVIDENCE.json').open('x') as f:
        json.dump(result, f, indent=2)
        f.write('\n')
    print(json.dumps({k: result[k] for k in ('scope', 'receive_elapsed_ms',
                                           'deployed_delay_readback', 'pass_read_only_checks')}, indent=2))


if __name__ == '__main__':
    main()
