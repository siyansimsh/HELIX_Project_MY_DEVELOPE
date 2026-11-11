#!/usr/bin/env python3
"""Pin the actual replay source, compiled snapshots and generated FIFO settings."""
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
E2 = HERE.parent / 'HELIX_E1_RX_ATTENUATION_E2_TX_GAP_20261107_001/e2'


def desc(p):
    return dict(path=str(p), size_bytes=p.stat().st_size,
                sha256=hashlib.sha256(p.read_bytes()).hexdigest())


def generics(p):
    entries = re.findall(r'\.([A-Z][A-Z0-9_]+)\(([^()]*)\)', p.read_text())
    assert len(entries) == 202
    return entries


def main():
    names = ['original/runs/S3', 'fixed/runs/S0', 'fixed/runs/S1',
             'fixed/runs/S2', 'fixed_drain/runs/S3']
    rtls = ['candidate/rtl/TxUpsampleIFS_top.vhd', 'candidate/src/tx_buffer_top.v',
            'original/src/tx_buffer_top.v', 'original/rtl/TxUpsampleIFS_top.vhd',
            'patches/tx_buffer_top.v.patch', 'patches/TxUpsampleIFS_top.vhd.patch']
    result = dict(scope='Fixed BW_LOW isolated replay, no deployed BOOT identity',
                  production_changes=False, rtl={n: desc(HERE / n) for n in rtls},
                  reference_contract=desc(E2 / 'SOURCE_CONTRACT.json'), cases={})
    audit = {}
    for name in names:
        arm = HERE / name
        case = arm.name
        stimulus = json.loads((arm / 'STIMULUS.json').read_text())
        reference = json.loads((E2 / 'runs' / case / 'STIMULUS.json').read_text())
        if name == 'fixed_drain/runs/S3':
            assert stimulus.pop('observation_tail_extension')['new_stop_udp_cycle'] == 1000000
            assert stimulus['stop_udp_cycle'] == 1000000
            stimulus['stop_udp_cycle'] = 900000
        assert stimulus == reference, name
        if not name.startswith('original/'):
            assert (arm / 'inputs/src/tx_buffer_top.v').read_bytes() == (HERE / 'candidate/src/tx_buffer_top.v').read_bytes()
            staged = (arm / 'inputs/rtl/TxUpsampleIFS_top.vhd').read_text()
            staged = staged[:staged.index('-- SIMULATION-ONLY observer;')] + 'end Behavioral;\n'
            staged = staged.replace('use STD.TEXTIO.ALL;\nuse IEEE.STD_LOGIC_TEXTIO.ALL;\n', '')
            assert staged == (HERE / 'candidate/rtl/TxUpsampleIFS_top.vhd').read_text()
        else:
            assert (arm / 'inputs/src/tx_buffer_top.v').read_bytes() == (HERE / 'original/src/tx_buffer_top.v').read_bytes()
        compiled = arm / 'project/tx_prefix.sim/sim_1/behav/xsim/xsim.dir/prefix_tb_behav/xsimk'
        result['cases'][name] = dict(source_identity=desc(arm / 'SOURCE_IDENTITY.json'),
            compiled_kernel=desc(compiled), same_source_stimulus_except_explicit_tail=True,
            same_candidate_rtl=not name.startswith('original/'))
        audit[name] = {}
        for fifo in ('FIFO_preFFT', 'FIFO_postFFT', 'FIFO_CP', 'TxFIFOin'):
            local = arm / 'generated' / fifo / 'sim' / (fifo + '.v')
            prior = E2 / 'runs' / case / 'generated' / fifo / 'sim' / (fifo + '.v')
            lhs, rhs = generics(local), generics(prior)
            assert lhs == rhs, (name, fifo)
            audit[name][fifo] = dict(generic_count=len(lhs), equal_to_E2=True,
                                     generated=desc(local), reference=desc(prior))
    for p, data in [(HERE / 'CANDIDATE_IDENTITY.json', result),
                    (HERE / 'receipts/GENERATED_FIFO_AUDIT.json', audit)]:
        with p.open('x') as f:
            json.dump(data, f, indent=2)
            f.write('\n')
    print('All five compiled kernels pinned; source, stimulus, and 20 generated FIFO wrappers verified.')


if __name__ == '__main__':
    main()
