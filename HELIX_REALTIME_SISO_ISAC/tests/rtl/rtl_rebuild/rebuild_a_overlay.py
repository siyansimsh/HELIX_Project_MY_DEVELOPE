"""Build the rebuild-A overlay (board/rebuild_a/) without touching the reference sources in board/.

Each overlay file replaces one original path of board/MANIFEST.tsv. The reference file's SHA must
match MANIFEST; every edit is an exact text substitution with an expected count, and the unified diff
against the reference may contain only the expected changed lines (else stop).

  python3 rebuild_a_overlay.py --w-a          # W-a: WATCHDOG_TIMEOUT_CYCLES 96 -> 12500000
  python3 rebuild_a_overlay.py --add-f2 <dir> [--dry-run]   # F2 RTL (refuses until HANDOFF_F2.md has 驗證對象版本核對)
"""
import difflib
import hashlib
import sys
from pathlib import Path

SUB = Path(__file__).resolve().parents[3]
BOARD = SUB / 'board'
OUT = BOARD / 'rebuild_a'
W_A = '12500000'

# (board path, [(old, new, expected count)], reason)
W_A_EDITS = [
    ('board/rtl/helix_pfs1_0/design_1_helix_pfs1_0_1.v',
     [('WATCHDOG_TIMEOUT_CYCLES=96}', f'WATCHDOG_TIMEOUT_CYCLES={W_A}}}', 1),
      ('.WATCHDOG_TIMEOUT_CYCLES(96)', f'.WATCHDOG_TIMEOUT_CYCLES({W_A})', 1)],
     'W-a: PFS1 synthesis wrapper (tclargs 1 of native.tcl)'),
    ('board/bd/design/design_1.bd',
     [('"WATCHDOG_TIMEOUT_CYCLES": {\n            "value": "96"', '"WATCHDOG_TIMEOUT_CYCLES": {\n            "value": "' + W_A + '"', 1)],
     'W-a: BD cell parameter (source of truth for a later XSA; not read by the rebuild-A link)'),
    ('board/bd/design/ip/design_1_helix_pfs1_0_1/design_1_helix_pfs1_0_1.xci',
     [('"WATCHDOG_TIMEOUT_CYCLES": [ { "value": "96", "value_src": "user"', '"WATCHDOG_TIMEOUT_CYCLES": [ { "value": "' + W_A + '", "value_src": "user"', 1),
      ('"WATCHDOG_TIMEOUT_CYCLES": [ { "value": "96", "resolve_type": "generated"', '"WATCHDOG_TIMEOUT_CYCLES": [ { "value": "' + W_A + '", "resolve_type": "generated"', 1)],
     'W-a: PFS1 xci component/model parameters (not read by the rebuild-A link)'),
]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def manifest():
    rows = [l.split('\t') for l in (BOARD / 'MANIFEST.tsv').read_text().splitlines() if not l.startswith('#')][1:]
    return {r[2]: r for r in rows if r[2]}


def w_a():
    man = manifest()
    entries = []
    for bpath, edits, reason in W_A_EDITS:
        ref = SUB / bpath
        row = man[bpath]
        if sha(ref) != row[3]:
            raise SystemExit(f'{bpath}: reference SHA differs from MANIFEST')
        text = ref.read_text()
        new = text
        for old, rep, n in edits:
            if new.count(old) != n:
                raise SystemExit(f'{bpath}: {old!r} found {new.count(old)} times, expected {n}')
            new = new.replace(old, rep)
        diff = list(difflib.unified_diff(text.splitlines(), new.splitlines(), bpath, 'rebuild_a/' + bpath, lineterm='', n=0))
        changed = [l for l in diff if l[:1] in '+-' and not l.startswith(('+++', '---'))]
        if len(changed) != 2 * sum(n for _, _, n in edits) or any('96' not in l and W_A not in l for l in changed):
            raise SystemExit(f'{bpath}: unexpected diff\n' + '\n'.join(diff))
        dst = OUT / Path(bpath).relative_to('board')
        if dst.exists():
            raise SystemExit(f'{dst} exists')
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(new)
        (OUT / 'diffs').mkdir(parents=True, exist_ok=True)
        (OUT / 'diffs' / (Path(bpath).name + '.diff')).write_text('\n'.join(diff) + '\n')
        entries.append((row[4], bpath, row[3], str(dst.relative_to(SUB)), sha(dst), reason))
    ov = OUT / 'OVERLAY.tsv'
    head = '' if ov.exists() else 'original_path\tboard_reference\treference_sha256\toverlay\toverlay_sha256\treason\n'
    with open(ov, 'a') as f:
        f.write(head + ''.join('\t'.join(e) + '\n' for e in entries))
    for e in entries:
        print(e[1], '->', e[3], e[4][:12])


F2_CHILDREN = ('design_1_i/helix_pfs1_0', 'design_1_i/helix_hpm1_control_0')


def add_f2(src, dry):
    """F2 RTL (results/pfs1_f2_candidate_001): only after HANDOFF_F2.md has its version-check section."""
    src = Path(src)
    handoff = (src / 'HANDOFF_F2.md').read_text()
    if '驗證對象版本核對' not in handoff:
        raise SystemExit('HANDOFF_F2.md has no 驗證對象版本核對 section yet; F2 is not merged')
    sums = {}
    for l in (src / 'SHA256SUMS').read_text().splitlines():
        h, name = l.split(None, 1)
        sums[name.strip().lstrip('./')] = h
    rows = [r for r in manifest().values()]
    entries = []
    for f in sorted((src / 'rtl').iterdir()):
        if sums.get(f'rtl/{f.name}') != sha(f):
            raise SystemExit(f'{f}: SHA differs from SHA256SUMS')
        base = src / 'orig' / f.name
        hits = [r for r in rows if r[0] in F2_CHILDREN and r[1] == 'rtl' and Path(r[2]).name == f.name]
        if not hits:
            raise SystemExit(f'{f.name}: no PFS1/HPM1 rtl row in MANIFEST')
        for r in hits:
            if r[3] != sha(base) or sha(SUB / r[2]) != r[3]:
                raise SystemExit(f'{f.name}: orig/ baseline is not the final.dcp source {r[2]}')
            dst = OUT / Path(r[2]).relative_to('board')
            entries.append((r[4], r[2], r[3], str(dst.relative_to(SUB)), sha(f), f'F2 ({src.name}/rtl/{f.name})', f))
    print('\n'.join(f'{e[1]} -> {e[3]} {e[4][:12]}' for e in entries))
    if dry:
        return
    for e in entries:
        dst = SUB / e[3]
        if dst.exists():
            raise SystemExit(f'{dst} exists')
    for e in entries:
        dst = SUB / e[3]
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(e[6].read_bytes())
        diff = difflib.unified_diff((SUB / e[1]).read_text().splitlines(), dst.read_text().splitlines(), e[1], 'rebuild_a/' + e[1], lineterm='')
        (OUT / 'diffs' / (Path(e[1]).name + '.F2.diff')).write_text('\n'.join(diff) + '\n')
    with open(OUT / 'OVERLAY.tsv', 'a') as fo:
        fo.write(''.join('\t'.join(e[:6]) + '\n' for e in entries))


if __name__ == '__main__':
    if '--w-a' in sys.argv:
        w_a()
    elif '--add-f2' in sys.argv:
        add_f2(sys.argv[sys.argv.index('--add-f2') + 1], '--dry-run' in sys.argv)
    else:
        raise SystemExit(__doc__)
