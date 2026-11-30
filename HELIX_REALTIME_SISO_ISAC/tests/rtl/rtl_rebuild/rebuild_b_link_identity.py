"""Compare the 117 sub-DCPs actually read by Vivado via Project 1-454, including self-owned mounts."""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

def digest(path):
    with open(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest() if hasattr(hashlib, 'file_digest') else read_sha(stream)

def read_sha(stream):
    h = hashlib.sha256()
    for part in iter(lambda: stream.read(1024*1024), b''):
        h.update(part)
    return h.hexdigest()

def mounts(root):
    log = root / 'opt/link_opt/stdout'
    entries = re.findall(r"Reading design checkpoint '([^']+)' for cell '([^']+)'", log.read_text())
    if len(entries) != 117 or len(set(n for _, n in entries)) != 117:
        raise ValueError(f'expected 117 unique mounts from {log}')
    return {name: (path, digest(path)) for path, name in entries}

def main(a, b, out):
    a_mount, b_mount = mounts(a), mounts(b)
    sub = Path(__file__).resolve().parents[3]
    owned = json.loads((sub / 'board/RECIPES.json').read_text())
    if set(a_mount) != set(b_mount) or not set(owned).issubset(a_mount) or len(owned) != 29:
        raise ValueError('link mounts or recipe identities differ')
    with out.open('x') as stream:
        writer = csv.writer(stream, delimiter='\t')
        writer.writerow(['mount', 'self_owned', 'a_path', 'a_sha256', 'b_path', 'b_sha256', 'changed'])
        for name in sorted(a_mount):
            left, right = a_mount[name], b_mount[name]
            writer.writerow([name, int(name in owned), *left, *right, int(left[1] != right[1])])
    changes = [n for n in a_mount if a_mount[n][1] != b_mount[n][1]]
    child = json.loads((sub / 'results/ps_board_113_integrated_rebuild_b_children_001/stream_manager_0_RESULT.json').read_text())
    if changes != ['design_1_i/stream_manager_0'] or b_mount[changes[0]][1] != child['child_dcp']['sha256']:
        raise ValueError(f'unexpected changed mounts {changes}')
    print(117, len(owned), changes, b_mount[changes[0]][1])

if __name__ == '__main__':
    main(*(Path(p) for p in sys.argv[1:]))
