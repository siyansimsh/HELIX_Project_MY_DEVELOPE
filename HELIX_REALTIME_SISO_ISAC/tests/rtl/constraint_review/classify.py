"""Classify the 26 failing checks of routed 20656f34 from saved text only.

Reads BOARD_FAIL.tsv, CDC.rpt (via Codex's nested parser) and TIMING.rpt of
ps_board_113_integrated_three_first_stages_001, plus the veto-latch paths that
the same TIMING.rpt reports, and writes REVIEW.json into a new results root.
The per-row decision (constraint vs RTL) is recorded together with the RTL
fact it rests on. No DCP is opened and Vivado is not run.
"""
import csv
import hashlib
import json
import re
import runpy
from pathlib import Path

SUB = Path(__file__).resolve().parents[3]
RES = SUB / 'results'
W = RES / 'ps_board_113_integrated_three_first_stages_001/work'
PARSER = RES / 'rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/qualified_constraints_readback.py'
OUT = RES / 'ps_board_113_integrated_constraint_offline_review_001'
RTL = RES / 'ps_board_113_tx_control_integration_native_001/work/source/RTL'

DECISIONS = {  # destination substring -> (group, treatment, basis)
    'profile/guard/ctrl_sync_reg[0]/D': ('cdc_first_stage', 'constraint', 'TX profile ASYNC_REG 3-stage first stage'),
    'mailbox/peer_sync_reg[0]/D': ('cdc_first_stage', 'constraint', 'TX mailbox ASYNC_REG 2-stage first stage'),
    'rx_fifo_restart/stop/request_sync_reg[0]/D': ('cdc_first_stage', 'constraint', 'manager stop request ASYNC_REG 2-stage'),
    'vt_single_sync_rx_init/dff_reg[0]/D': ('cdc_first_stage', 'constraint', 'manager rx_init ASYNC_REG 2-stage'),
    'receiver/session/control/ctrl_fault_sync_reg[0]/D': ('cdc_first_stage', 'constraint', 'RXR control fault ASYNC_REG 2-stage'),
    'helix_fcg1_0/inst/guard/ctrl_reset_sync_reg[0]/D': ('cdc_first_stage', 'constraint', 'FCG1 reset event ASYNC_REG 3-stage'),
    'receiver/session/control/udp_fault_sync_reg[0]/D': ('cdc_first_stage', 'constraint', 'RXR session UDP fault ASYNC_REG 2-stage'),
    'helix_rxr_path_0/inst/udp_fault_sync_reg[0]/D': ('cdc_first_stage', 'constraint', 'RXR path UDP fault ASYNC_REG 2-stage'),
    'bridge/startup_armed_reg/D': ('cdc_first_stage', 'rtl', 'CDC-1: startup_armed (ps_clk) samples pair_resetn=ps_resetn&&ctrl_resetn '
                                   'with no synchronizer; a bound would only hide it. Adopt the verified INIT0 candidate (ps_hpm1_startup_cdc_002).'),
    'bridge/target_release_reg': ('reset_recovery', 'constraint', 'async-assert/sync-release ASYNC_REG chain (D[0]=1); CLR release '
                                  'resolved by the chain, as xpm_cdc_async_rst constrains its own stages. CDC-10 is the 1-LUT AND of two resets.'),
    'bridge/ctrl_reset_event_reg/PRE': ('reset_recovery', 'rtl_then_constraint', 'event flop: D==Q once armed, but at cold start D=0 '
                                        'and its Q feeds startup_armed in the same domain; constrain only after the startup_armed RTL fix.'),
    'side_session/adc_raw_release_reg': ('reset_recovery', 'constraint', 'SID1 side_info_session_reset ASYNC_REG 2-stage release chain (D[0]=1).'),
    'stop_boundary/startup_fault_event_reg/PRE': ('reset_recovery', 'constraint', 'source ctrl_owner_fault is set-only (no clear in RTL); '
                                                  'mirror the existing rf_owner_fault fall-only false_path.'),
    'watchdog/request_event_reg/PRE': ('reset_recovery', 'constraint', 'same sticky ctrl_owner_fault source as above'),
    'rx_fifo_restart/stop/rf_stop_latch/PRE': ('reset_recovery', 'constraint', 'PRE release via source_hold is handshake-masked '
                                               '(mask_pre high before ACK; 52-case phase sweep VERIFIED). Confirm mounted variant in netlist.'),
    'mem_reg_bram_20/': ('same_domain', 'design_or_physical', 'ADC xbar decoder[5] -> FIFO BRAM 20 enables, 6 levels, related MMCM clocks'),
    'receiver/session/producer/': ('same_domain', 'design_or_physical', 'OFDM count -> RXR producer, 14-15 levels'),
    'TXbuildGrid_UUT': ('same_domain', 'design_or_physical', 'HLS core internal, 11 levels'),
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    OUT.mkdir(exist_ok=False)
    parser = runpy.run_path(str(PARSER))['c']['manager']['prior']['single']['parser']
    cdc = parser['parse_cdc']((W / 'CDC.rpt').read_text())
    timing = (W / 'TIMING.rpt').read_text()
    periods = {m[1]: m[2] for m in re.finditer(r'^\s*(\S+)\s+\{[^}]*\}\s+([0-9.]+)\s+[0-9.]+\s*$', timing, re.M)}
    rows = list(csv.DictReader(open(W / 'BOARD_FAIL.tsv'), delimiter='\t'))
    out = []
    for r in rows:
        key = next(k for k in DECISIONS if k in r['destination'])
        group, treatment, basis = DECISIONS[key]
        hits = [c for c in cdc if c['destination'] == r['destination']]
        kind = 'recovery' if r['destination'].endswith(('/PRE', '/CLR')) else 'setup'
        out.append(dict(kind=kind, slack=r['slack'], requirement=r['requirement'], levels=r['levels'], data=r['data'],
                        source=r['source'], destination=r['destination'], launch=r['launch'], capture=r['capture'],
                        launch_period_ns=periods.get(r['launch']), capture_period_ns=periods.get(r['capture']),
                        cdc=[dict(rule=c['rule'], severity=c['severity'], description=' '.join(c['description'].split())) for c in hits],
                        group=group, treatment=treatment, basis=basis))
    veto = []
    for blk in re.split(r'(?m)^Slack', timing):
        if 'ctrl_write_veto_latch/Q' in blk.split('Destination:')[0]:
            veto.append(dict(destination=re.search(r'Destination:\s+(\S+)', blk)[1],
                             path_type=re.search(r'Path Type:\s+(.+)', blk)[1].strip(),
                             data_ns=re.search(r'Data Path Delay:\s+([0-9.]+)', blk)[1]))
    review = dict(status='CLASSIFIED_FROM_SAVED_TEXT', routed_sha256='20656f347d142431d7f695c360da0b26083eb7710e916c17e7183f93eecf5ac0',
                  inputs={str(p): sha(p) for p in (W / 'BOARD_FAIL.tsv', W / 'CDC.rpt', W / 'TIMING.rpt', W / 'EFFECTIVE.xdc', PARSER,
                                                    RTL / 'ps_control_fabric_three_pages.sv', RTL / 'helix_tx_owner_mount.v')},
                  script=dict(path=str(Path(__file__)), sha256=sha(__file__)), periods_ns=periods, failures=out,
                  counts={k: sum(1 for x in out if (x['group'], x['treatment']) == k) for k in {(x['group'], x['treatment']) for x in out}}.__repr__(),
                  veto_latch_paths_20656f34=dict(found_enardenn_or_wea=any(('ENARDEN' in v['destination'] or '/WEA' in v['destination']) for v in veto),
                                                 note='TIMING.rpt lists only the top unclocked latch-Q paths (max_paths 3 per group); '
                                                      'no RAM enable pin and no ctrl_owner_fault C->PRE->Q arc on this version.',
                                                 paths=veto),
                  new_dcp_opens=0, vivado_runs=0, hardware_accessed=False, rf_operations=0)
    (OUT / 'REVIEW.json').write_text(json.dumps(review, ensure_ascii=False, indent=1) + '\n')
    print(review['counts'], len(out), 'veto paths', len(veto))


if __name__ == '__main__':
    main()
