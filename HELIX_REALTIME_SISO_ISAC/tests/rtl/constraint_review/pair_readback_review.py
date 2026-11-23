"""Offline re-review of results/ps_board_113_integrated_tx_pair_readback_001.

Codex's reopen.py review failed with KeyError 'parse_cdc' because it used the
top-level namespace of qualified_constraints_readback.py, while the parser
functions live in c['manager']['prior']['single']['parser'] (as physical.py
uses). This runs Codex's unmodified review() with only two substitutions:
  * runpy.run_path(PARSER) -> that nested parser namespace;
  * OUT -> a new results directory (the FAILED receipt stays untouched).
Only saved Vivado text outputs are read. No DCP is opened, no Vivado runs.
"""
import importlib.util
import json
import runpy
import sys
import types
from pathlib import Path

SUB = Path(__file__).resolve().parents[3]
RES = SUB / 'results'
MAILBOX = RES / ('rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/'
                 'wait_receipt/control_integration/cdc_adc_scope/profile_order_v2/mailbox')
OUT = RES / 'ps_board_113_integrated_tx_pair_readback_review_001'


def main():
    OUT.mkdir(parents=False, exist_ok=False)
    spec = importlib.util.spec_from_file_location('codex_reopen', MAILBOX / 'reopen.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    original_out = m.OUT
    real_run_path = runpy.run_path

    def run_path(path, *a, **k):
        g = real_run_path(path, *a, **k)
        if Path(path) == Path(m.PARSER):
            return g['c']['manager']['prior']['single']['parser']
        return g
    m.runpy = types.SimpleNamespace(run_path=run_path)
    # Inputs stay in the original root (saved Vivado outputs under work/);
    # every write is redirected into the new root.
    write = m.atomic_json
    writes = []

    def redirected(path, obj):
        path = Path(path)
        target = OUT / path.relative_to(original_out) if path.is_relative_to(original_out) else None
        if target is None:
            raise RuntimeError(f'unexpected write outside the review root: {path}')
        writes.append(str(target)); write(target, obj)
    m.atomic_json = redirected
    m.review()
    qa = json.loads((OUT / 'QA.json').read_text())
    write(OUT / 'RECEIPT.json', dict(
        status=qa['status'], corrected_from=dict(original_root=str(original_out),
                                                 failure='KeyError: parse_cdc (wrong parser namespace)'),
        review_script=m.descriptor(Path(__file__)), codex_review=m.descriptor(MAILBOX / 'reopen.py'),
        qa=m.descriptor(OUT / 'QA.json'), new_dcp_opens=0, vivado_runs=0, hardware_accessed=False, rf_operations=0))
    print(qa['status'])


if __name__ == '__main__':
    sys.path.insert(0, str(MAILBOX.parent))
    main()
