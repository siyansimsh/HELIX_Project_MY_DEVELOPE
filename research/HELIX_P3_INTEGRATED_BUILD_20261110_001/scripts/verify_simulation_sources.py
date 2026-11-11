#!/usr/bin/env python3
"""Bind new control simulation sources to the RTL actually synthesized."""
from pathlib import Path
import hashlib
import json
import re

t = Path(__file__).resolve().parents[1]
d = t/'tests/integrated_S3'
rows = []
for name in ['tx_buffer_top.v', 'p3_event_bridge.sv', 'TxUpsampleIFS_top.vhd',
             'TxUpsampleIFS_top_wrp.vhd', 'TxUpsampleIFS_AXI_LITE.vhd']:
    source = t/'src'/name
    matches = list((d/'inputs').rglob(name))
    assert len(matches) == 1
    sim = matches[0]
    a, b = source.read_text(), sim.read_text()
    byte_equal = a == b
    if not byte_equal:
        assert name == 'TxUpsampleIFS_top.vhd'
        marker = '-- SIMULATION-ONLY observer; no assignments to DUT signals.'
        assert b.count(marker) == 1
        start = b.index(marker)
        end = b.index('end process;', start) + len('end process;')
        observer = b[start:end]
        assert '<=' not in observer, 'observer drives a signal'
        assert re.search(r'offline_observer: process\(clk\)', observer)
        b = b[:start] + b[end:]
        b = b.replace('use STD.TEXTIO.ALL;\n', '').replace('use IEEE.STD_LOGIC_TEXTIO.ALL;\n', '')
        normalize = lambda text: '\n'.join(line.rstrip() for line in text.splitlines() if line.strip())
        assert normalize(a) == normalize(b), 'functional source differs from synthesis'
    rows.append({'source': str(source), 'simulation_source': str(sim),
                 'byte_equal': byte_equal, 'functional_source_equal': True,
                 'only_difference': None if byte_equal else 'read-only TEXTIO observer and blank lines',
                 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                 'simulation_sha256': hashlib.sha256(sim.read_bytes()).hexdigest()})
inputs = json.loads((d/'INPUTS.json').read_text())['sha256']
assert all(hashlib.sha256((d/p).read_bytes()).hexdigest() == sha for p, sha in inputs.items())
result = {'status': 'SIMULATION_SYNTHESIS_SOURCE_BINDING_PASS', 'new_rtl': rows,
          'simulation_input_hashes_verified': len(inputs)}
(t/'receipts/SIMULATION_SYNTHESIS_SOURCE_BINDING.json').write_text(json.dumps(result, indent=2)+'\n')
print(result['status'], len(rows), 'RTL files;', len(inputs), 'pinned simulation inputs')
