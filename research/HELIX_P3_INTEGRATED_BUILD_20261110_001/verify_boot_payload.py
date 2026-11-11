#!/usr/bin/env python3
"""Validate actual unencrypted BOOT partitions against the parent and BIT."""
import hashlib
import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ART = HERE / 'artifacts'
manifest = json.loads((ART / 'BOOT_MANIFEST.json').read_text())

def read_partitions(path, log):
    data = path.read_bytes()
    rows = []
    for chunk in log.read_text().split('PARTITION HEADER TABLE ')[1:]:
        offset = 4 * int(re.search(r'partition_offset \(0x20\)\s*:\s*(0x[0-9a-f]+)', chunk)[1], 16)
        length = 4 * int(re.search(r'unencrypted_length \(0x04\)\s*:\s*(0x[0-9a-f]+)', chunk)[1], 16)
        device = re.search(r'dest_device \[([^]]+)\]', chunk)[1]
        payload = data[offset:offset + length]
        assert len(payload) == length
        rows.append((device, offset, payload))
    return rows

parent = read_partitions(Path(manifest['parent_boot']['path']), ART / 'PARENT_BOOT_READ_INSPECT.log')
child = read_partitions(Path(manifest['boot']['path']), ART / 'CANDIDATE_BOOT_READ_INSPECT.log')
assert [r[0] for r in parent] == [r[0] for r in child] == ['PS', 'PL', 'PS']
digest = lambda value: hashlib.sha256(value).hexdigest()
software = []
for index in (0, 2):
    assert parent[index][2] == child[index][2]
    software.append({'partition_index': index, 'bytes': len(child[index][2]),
                     'sha256': digest(child[index][2]), 'byte_equal_to_parent': True})
spec = importlib.util.spec_from_file_location('parent_export', HERE.parent / 'HELIX_OFDM_LIVE_INPUT_REPLAY_001/validate_exported_artifacts.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
_, bit = module.parse_bit((ART / 'HELIX_P3_GRID_PRELOAD_E81_001.bit').read_bytes())
raw = child[1][2]
assert len(raw) % 4 == 0
converted = bytearray(len(raw))
for index in range(4):
    converted[index::4] = raw[3-index::4]
assert bytes(converted) == bit
result = {'status': 'BOOT_PARTITION_PAYLOAD_PASS', 'boot': manifest['boot'],
          'parent_boot': manifest['parent_boot'], 'ps_partitions': software,
          'pl_partition': {'byte_offset': child[1][1], 'bytes': len(raw),
                           'raw_sha256': digest(raw), 'word_byte_order': 'reverse each 4 bytes',
                           'converted_sha256': digest(converted),
                           'bit_configuration_payload_sha256': digest(bit),
                           'matches_external_bit_payload': True},
          'bounds_checked': True, 'scope': ['NOT_DEPLOYED', 'LIVE_EFFECT_UNVERIFIED']}
(ART / 'BOOT_PARTITION_PAYLOAD_VALIDATION.json').write_text(json.dumps(result, indent=2) + '\n')
print(result['status'])
