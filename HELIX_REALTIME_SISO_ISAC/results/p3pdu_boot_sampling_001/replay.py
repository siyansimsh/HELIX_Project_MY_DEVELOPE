"""Recompute the eight saved S4 gates. No socket access or live mode."""
from pathlib import Path
import csv
import json
import re
import sys
from datetime import datetime

out = Path(__file__).resolve().parent
sys.path.insert(0, str(out.parents[1]/'runbooks/p3_p0'))
from boot_gate import score, sha256

results = out.parent
roots = ['p3_lab_20261203_P3PDU_001', 'p3pd_agc_ab_tM7BP9k0', 'p3_lab_20261203_P3PDU_002',
         *(f'p3_lab_20261203_P3PDU_boot{i}' for i in range(4,9))]


def store(name, data):
    (out/name).write_text(json.dumps(data, indent=2, allow_nan=False)+'\n')


def main():
    summary = []
    for i, name in enumerate(roots, 1):
        root = results/name
        r = score(root/'S4')
        store(f'BOOT{i:02}.json', r)
        cold = root/'cold_csr.tsv'
        if cold.exists():
            with cold.open() as f:
                read = list(csv.DictReader(f, delimiter='\t'))
            values = {v['name']: v['raw_hex'] for v in read}
            epoch_s = int(read[0]['unix_ns'])/1e9
        else:
            cold = root/'csr_cold.tsv'
            values = {line.split()[0]: line.split()[1] for line in cold.read_text().splitlines()}
            epoch_s = None
        uart = root/'uart.tsv'
        lines = uart.read_text(errors='replace').splitlines()
        start = next(s.split('\t')[2] for s in lines if 'Xilinx Zynq MP First Stage' in s)
        end = next(j for j,s in enumerate(lines) if 'SD Driver initialized successfully' in s)
        messages = [s.split('\t',3)[-1].strip() for s in lines[:end+1] if '\t' in s and s.split('\t',3)[-1].strip()][1:]
        # Embedded carriage returns in the FSBL release line split a UART record.
        messages.extend(s.strip() for s in lines[:end] if s.strip().startswith('Release 2022'))
        s4_start = int((root/'S4/p3_run/config_baseline_post_program.tsv').read_text().splitlines()[1].split('\t')[-1])/1e9
        if epoch_s is not None:
            assert datetime.fromisoformat(start).timestamp() <= epoch_s < s4_start
        row = dict(boot=i, root=name, verdict=r['verdict'], image=r['image'], uart_sha=sha256(uart),
                   uart_messages=messages, cold_file=cold.name, cold_sha=sha256(cold), cold_values=values,
                   first_uart_wall=start, cold_first_unix_s=epoch_s, s4_post_config_unix_s=s4_start,
                   raw=r['raw_count'], paired=r['paired'], median=r['steady_snr_median_db'],
                   w0=r['windows'][0] if r['windows'] else None,
                   max_evm_steady=max((w['evm_pct'] for w in r['windows'][1:]), default=None),
                   max_phase_steady=max((abs(w['tap_phase_vs_w1_deg']) for w in r['windows'][1:]), default=None))
        summary.append(row)
    a1 = score(results/roots[1]/'A1')
    repeat = score(results/roots[5]/'rep2/S4')
    store('BOOT02_first_A1.json', a1)
    store('BOOT06_repeat.json', repeat)
    assert [r['verdict'] for r in summary] == ['FAIL','PASS','FAIL','PASS','PASS','FAIL','FAIL','PASS']
    assert a1['evm_bad'] == [4,7,11,13,14,15] and repeat['raw_count'] == 0
    identical = [[a['boot'], b['boot']] for a in summary for b in summary
                 if a['boot'] < b['boot'] and a['verdict'] != b['verdict'] and a['cold_values'] == b['cold_values']]
    assert [4,6] in identical and [7,8] in identical
    print([(r['boot'], r['verdict'], r['median'], r['max_evm_steady']) for r in summary])
    print('equal cold register vectors with different outcomes', identical)
    store('REVIEW.json', dict(method='SAVED_CONDUCTED_S4', limits=r['limits'], rows=summary,
                             contrasts=identical, boot02_role='operator-confirmed P3PD cross-image comparator',
                             boot02_first_session='A1', boot06_repeat_counted_as_new_boot=False,
                             temp_clk104_measured=False, boot08_wait_seconds=None))


if __name__ == '__main__':
    main()
