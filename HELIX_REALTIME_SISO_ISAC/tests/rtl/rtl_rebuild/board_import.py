"""Import the sources that produced the reference final.dcp (5f290515) children into git (board/).

For each of the 29 in-house children whose sources were not fully in git, a recipe names the script
that actually wrote the child DCP (Vivado IP run script or Codex stage script), its working
directory, its tclargs and the DCP it writes. Every repo path the script/args reference, every
cwd-relative input, every read_ip xci and the files of the IP package (component.xml file sets)
or module-reference directory it needs are copied byte-for-byte into board/ and listed in
board/MANIFEST.tsv with the original path. BD/xci/XDC/TOP files of the board are also imported.

  python3 board_import.py --dry-run   # count only
  python3 board_import.py             # copy (board/ must not exist)
"""
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path('/home/lab609/HELIX_Project_My_Develope')
SUB = REPO / 'HELIX_REALTIME_SISO_ISAC'
RES = SUB / 'results'
BOARD = SUB / 'board'
BUILD = RES / 'ps_board_113_integrated_rtl_rebuild_004'
COPY = BUILD / 'opt/work/board'
PROV = RES / 'ps_board_113_integrated_rtl_rebuild_004_provenance_002/PROVENANCE.json'
SPIRIT = '{http://www.spiritconsortium.org/XMLSchema/SPIRIT/1685-2009}'
PATH_RE = re.compile(r'/home/lab609/HELIX_Project_My_Develope/[^\s\'"{}\[\]]+')
HDL = ('.v', '.sv', '.vhd', '.vhdl')
PREP = RES / 'rx_time_tx_bram_preparation_001'

# Children not produced by a Vivado IP run: the stage script that wrote the child DCP.
BESPOKE = {
    'design_1_i/helix_hpm1_control_0': dict(
        script=SUB / 'tests/rtl/rtl_rebuild/synth_ip.tcl', cwd=BUILD / 'ip/work', out='candidate_hpm1.dcp',
        argv_from=BUILD / 'ip/synth_candidate/COMMAND.json', rel=[]),
    'design_1_i/helix_pfs1_0': dict(
        script=PREP / 'BOARD_012_TX_BRAM_REGISTERED_READ_001/pfs_udp_terminal/native.tcl',
        cwd=RES / 'ps_board_012_49_pfs_udp_terminal_native_001/work', out='native_pfs.dcp',
        argv_from=RES / 'ps_board_012_49_pfs_udp_terminal_native_001/native/COMMAND.json',
        rel=['rf_owner_cone.tcl', 'truth.tcl']),   # sourced at the top of native.tcl (added 2026-11-25)
    'design_1_i/rx_blocks/automatic_gain_contr_0': dict(
        script=RES / 'ps_board_012_agc_registered_boundaries_child_001/work/child.tcl',
        cwd=RES / 'ps_board_012_agc_registered_boundaries_child_001/work', out='design_1_automatic_gain_contr_0_0.dcp',
        argv_from=None, rel=['dont_touch.xdc']),
    'design_1_i/stream_manager_0': dict(
        script=RES / 'ps_board_113_manager_pre_mask_native_001/work/native.tcl',
        cwd=RES / 'ps_board_113_manager_pre_mask_native_001/work', out='manager.dcp',
        argv_from=None, rel=['dont_touch.xdc', 'fifo_restart.sv', 'legacy_domain_reset_release.sv']),
    'design_1_i/tx_blocks/helix_tx_owner_0': dict(
        script=RES / 'ps_board_113_tx_control_integration_native_001/work/native_read.tcl',
        cwd=RES / 'ps_board_113_tx_control_integration_native_001/work', out='native_tx_owner.dcp',
        argv_from=None, rel=['dont_touch.xdc']),
    'design_1_i/udp_stack_0': dict(
        script=PREP / 'BOARD_033_UDP_COHERENT_OOC_002/synth.tcl',
        cwd=RES / 'ps_board_033_udp_coherent_ooc_002/work', out='candidate_udp_child.dcp',
        argv_from=None, rel=['dont_touch.xdc', 'original.xci', 'overlay', 'seed_package', 'seed_eth']),
}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def blob(p):
    d = Path(p).read_bytes()
    return hashlib.sha1(b'blob %d\0' % len(d) + d).hexdigest()


def tracked():
    out = subprocess.run(['git', '-C', str(REPO), 'ls-files', '-s'], capture_output=True, text=True, check=True).stdout
    idx = {}
    for line in out.splitlines():
        meta, path = line.split('\t', 1)
        idx.setdefault(meta.split()[1], path)
    return idx


def recipes():
    prov = json.loads(PROV.read_text())
    out = {}
    for r in prov['rows']:
        if r['status'] not in ('SOME_SOURCES_ONLY_OUTSIDE_GIT', 'PRODUCED_BY_STAGE_NO_RUN_SCRIPT'):
            continue
        inst = r['instance']
        if inst in BESPOKE:
            b = BESPOKE[inst]
            argv = json.loads(b['argv_from'].read_text())['argv'] if b['argv_from'] else []
            if '-tclargs' in argv:
                argv = argv[argv.index('-tclargs') + 1:]
            else:
                argv = []
            out[inst] = dict(kind='bespoke', script=str(b['script']), cwd=str(b['cwd']), argv=argv, out=b['out'], rel=b['rel'],
                             child_sha=r['child_dcp']['sha256'])
        else:
            runs = [p for p in r['producing_runs'] if '/HELIX.runs/' in p]
            if not runs:
                raise SystemExit(f'no IP run for {inst}')
            run = Path(runs[0])
            out[inst] = dict(kind='ip_run', script=str(run.with_suffix('.tcl')), cwd=str(run.parent), argv=[], out=run.name,
                             rel=['dont_touch.xdc'], child_sha=r['child_dcp']['sha256'])
    return out


def component_of(xci, repo_dirs):
    ref = json.loads(Path(xci).read_text(), strict=False)['ip_inst']['component_reference']
    v, l, n, ver = ref.split(':')
    if (v, l) == ('xilinx.com', 'ip'):
        return ref, None
    if l == 'module_ref':
        return ref, ('mref', n)
    for repo in repo_dirs:
        for comp in glob.glob(str(Path(repo) / '**/component.xml'), recursive=True):
            try:
                root = ET.parse(comp).getroot()
            except ET.ParseError:
                continue
            t = lambda k: root.find(SPIRIT + k).text if root.find(SPIRIT + k) is not None else None
            if (t('vendor'), t('library'), t('name'), t('version')) == (v, l, n, ver):
                return ref, ('pkg', comp)
    raise SystemExit(f'package for {ref} not found in {repo_dirs}')


def package_files(comp):
    root = ET.parse(comp).getroot(); base = Path(comp).parent
    files = {Path(comp)}
    for f in root.iter(SPIRIT + 'file'):
        nm = f.find(SPIRIT + 'name')
        if nm is not None and nm.text:
            files.add((base / nm.text).resolve())
    return base, sorted(files)


def plan_child(inst, rc):
    script = Path(rc['script']); cwd = Path(rc['cwd'])
    text = script.read_text(errors='replace') + '\n' + '\n'.join(rc['argv'])
    items = []   # (role, original_path, board_relpath)
    name = Path(rc['out']).stem if rc['kind'] == 'ip_run' else inst.split('/')[-1]
    items.append(('script', script, f'bd/scripts/{name}/{script.name}'))
    repo_dirs = []
    for m in re.finditer(r'ip_repo_paths\s+\{([^}]*)\}|ip_repo_paths\s+(\S+)', text):
        repo_dirs += (m.group(1) or m.group(2)).split()
    repo_dirs = [d for d in repo_dirs if d.startswith('/')]
    mref_dirs = re.findall(r'modRefOverrideMrefDirPath\s+(\S+)', text)
    # Inputs only: paths given to read_*/add_files/source (incl. brace blocks) and tclargs; never outputs.
    inputs = set()
    src_text = script.read_text(errors='replace')
    for m in re.finditer(r'^\s*(?:read_verilog|read_vhdl|read_ip|read_xdc|add_files|source)\b[^\n{]*(\{[^}]*\}|[^\n]*)', src_text, re.M):
        inputs |= set(PATH_RE.findall(m.group(0)))
    for a in rc['argv']:
        inputs |= set(PATH_RE.findall(a))
    for p in sorted(inputs):
        q = Path(p.rstrip(']'))
        if not q.is_file():
            continue
        if q.suffix in HDL:
            items.append(('rtl', q, f'rtl/{name}/{q.name}'))
        elif q.suffix == '.xci':
            items.append(('xci', q, f'bd/xci/{name}/{q.name}'))
            ref, kind = component_of(q, repo_dirs)
            if kind and kind[0] == 'pkg':
                base, files = package_files(kind[1])
                for f in files:
                    if f.is_file():
                        items.append(('ip_repo', f, f'ip_repo/{base.name}/{f.relative_to(base)}'))
                for f in sorted((base / 'xgui').glob('*')) if (base / 'xgui').is_dir() else []:
                    items.append(('ip_repo', f, f'ip_repo/{base.name}/xgui/{f.name}'))
            elif kind and kind[0] == 'mref':
                for md in mref_dirs:
                    d = Path(md) / kind[1]
                    for f in sorted(d.rglob('*')) if d.is_dir() else []:
                        if f.is_file():
                            items.append(('mref', f, f'bd/mref/{kind[1]}/{f.relative_to(d)}'))
        else:
            items.append(('other', q, f'bd/other/{name}/{q.name}'))
    for rel in rc['rel']:
        if not re.search(r'(^|[\s/\[{])' + re.escape(rel) + r'(\s|$|\]|\}|/)'   # '/' added 2026-11-25: overlay/$name
           , script.read_text(errors='replace'), re.M):
            continue   # not read by this script
        q = cwd / rel
        if q.is_file():
            items.append(('cwd', q, f'bd/cwd/{name}/{rel}'))
        elif q.is_dir() and (q / 'component.xml').is_file():
            # an IP package copied whole by the stage script: keep only component.xml file sets + xgui
            base, files = package_files(q / 'component.xml')
            extra = sorted((base / 'xgui').glob('*')) if (base / 'xgui').is_dir() else []
            for f in list(files) + extra:
                if f.is_file():
                    items.append(('cwd', f, f'bd/cwd/{name}/{rel}/{f.relative_to(base)}'))
        elif q.is_dir():
            for f in sorted(q.rglob('*')):
                if f.is_file():
                    items.append(('cwd', f, f'bd/cwd/{name}/{rel}/{f.relative_to(q)}'))
        else:
            raise SystemExit(f'{inst}: missing cwd input {q}')
    return items


def board_files():
    items = []
    srcs = COPY / 'INPUT/HELIX/HELIX.srcs'
    items.append(('bd', srcs / 'sources_1/bd/design_1/design_1.bd', 'bd/design/design_1.bd'))
    for x in sorted((srcs / 'sources_1/bd/design_1/ip').glob('*/*.xci')):
        items.append(('bd_xci', x, f'bd/design/ip/{x.parent.name}/{x.name}'))
    for x in sorted((srcs / 'constrs_1/imports/src').glob('*.xdc')):
        items.append(('bd_xdc', x, f'bd/design/xdc/{x.name}'))
    items.append(('bd_xdc', COPY / 'nominal_reference_clocks.xdc', 'bd/design/xdc/nominal_reference_clocks.xdc'))
    for x in sorted((COPY / 'CLOCK_IP').rglob('*.xci')):
        items.append(('bd_xci', x, f'bd/design/clock_ip/{x.name}'))
    for x in sorted((RES / 'ps_generated_board_synth_026/TOP').glob('*')):
        items.append(('top', x, f'bd/design/top/{x.name}'))
    return items


VIVADO_VERSION = '2022.2'
VIVADO_ROOT = Path('/home/lab609/Xilinx/Vivado/2022.2')
MANIFEST_NOTE = (f'# requires Vivado {VIVADO_VERSION} ({VIVADO_ROOT}). role=vivado_lib rows are not in git: '
                 'copy vivado_source and verify sha256 before use; stop on mismatch.')
COLS = ('child', 'role', 'board_path', 'sha256', 'original_path', 'git_identical', 'vivado_source')


def read_manifest():
    lines = [l for l in (BOARD / 'MANIFEST.tsv').read_text().splitlines() if not l.startswith('#')]
    head = lines[0].split('\t')
    return [dict(zip(COLS, (l.split('\t') + [''] * len(COLS))[:len(COLS)])) for l in lines[1:]], head


def write_manifest(rows):
    with open(BOARD / 'MANIFEST.tsv', 'w') as f:
        f.write(MANIFEST_NOTE + '\n' + '\t'.join(COLS) + '\n')
        for m in rows:
            f.write('\t'.join(m.get(k, '') for k in COLS) + '\n')


def gen_files(xci_roots):
    """HELIX.gen products read_ip needs: the IP state <ip>.xml and every file of its synthesis
    file sets (wrapper, ipshared copies, nested sub-IP xci, recursively)."""
    out, seen, todo = [], set(), [str(x) for x in xci_roots]
    while todo:
        x = Path(todo.pop())
        if x in seen:
            continue
        seen.add(x)
        g = Path(str(x).replace('/HELIX.srcs/', '/HELIX.gen/')).parent
        xm = g / (x.stem + '.xml')
        if not xm.is_file():
            raise SystemExit(f'no generated IP state for {x}')
        out.append(xm)
        for fs in ET.parse(xm).getroot().iter(SPIRIT + 'fileSet'):
            n = fs.find(SPIRIT + 'name').text
            if 'synth' not in n.lower() or 'sim' in n.lower():
                continue
            for f in fs.findall(SPIRIT + 'file'):
                p = Path(os.path.normpath(g / f.find(SPIRIT + 'name').text))
                if not p.is_file():
                    raise SystemExit(f'{xm}: listed synthesis file missing {p}')
                out.append(p)
                if p.suffix == '.xci':
                    todo.append(str(p))
    return out, len(seen)


def add_gen(dry):
    """Option A (2026-11-25): non-library generated products go to board/gen/<path under results>;
    Xilinx library files byte-identical to the Vivado install are recorded only (vivado_lib)."""
    existing, _ = read_manifest()
    for m in existing:
        if m['board_path'] and sha(SUB / m['board_path']) != m['sha256']:
            raise SystemExit(f'board file changed: {m["board_path"]}')
    if any(m['role'] in ('ip_gen', 'vivado_lib') for m in existing):
        raise SystemExit('generated products already imported')
    index = {}
    for dp, _, fns in os.walk(VIVADO_ROOT / 'data/ip'):
        for fn in fns:
            index.setdefault(fn, []).append(Path(dp) / fn)
    csha = {}
    idx = {k: v for k, v in tracked().items() if not v.startswith('HELIX_REALTIME_SISO_ISAC/board/')}
    rows, roots_total, xci_total = [], 0, 0
    for inst, rc in sorted(recipes().items()):
        roots = sorted({str(src) for role, src, rel in plan_child(inst, rc) if role == 'xci'})
        roots_total += len(roots)
        files, nx = gen_files(roots)
        xci_total += nx
        for p in sorted(set(files)):
            h = sha(p)
            src = ''
            for c in index.get(p.name, []):
                if c not in csha:
                    csha[c] = sha(c)
                if csha[c] == h:
                    src = str(c)
                    break
            if src:
                rows.append(dict(child=inst, role='vivado_lib', board_path='', sha256=h, original_path=str(p),
                                 git_identical='', vivado_source=src))
            else:
                rel = p.relative_to(RES) if p.is_relative_to(RES) else Path('_repo') / p.relative_to(REPO)
                rows.append(dict(child=inst, role='ip_gen', board_path=f'board/gen/{rel}', sha256=h, original_path=str(p),
                                 git_identical=idx.get(blob(p), ''), vivado_source=''))
    seen, conflicts = {}, []
    for m in rows:
        if m['board_path']:
            if seen.get(m['board_path'], m['sha256']) != m['sha256']:
                conflicts.append(m['board_path'])
            seen[m['board_path']] = m['sha256']
    libs = {m['original_path']: m for m in rows if m['role'] == 'vivado_lib'}
    summary = dict(roots=roots_total, xci_visited=xci_total, rows=len(rows),
                   ip_gen_unique=len(seen), ip_gen_bytes=sum(Path(m['original_path']).stat().st_size for m in
                                                             {m['board_path']: m for m in rows if m['board_path']}.values()),
                   vivado_lib_unique=len(libs), vivado_lib_bytes=sum(Path(p).stat().st_size for p in libs),
                   conflicts=conflicts)
    print(json.dumps(summary, indent=1))
    if conflicts:
        raise SystemExit('board/gen path conflicts; not copying')
    if dry:
        return
    for p, m in seen.items():
        dst = SUB / p
        if dst.exists():
            raise SystemExit(f'{dst} already exists')
    for m in rows:
        dst = SUB / m['board_path'] if m['board_path'] else None
        if dst and not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(m['original_path'], dst)
        if dst:
            assert sha(dst) == m['sha256']
    write_manifest(existing + rows)
    print('copied', len(seen))


def add_missing(dry):
    """Append rows that plan_child now yields but MANIFEST lacks (e.g. a recipe gained rel inputs)."""
    existing, _ = read_manifest()
    have = {(m['child'], m['board_path']) for m in existing}
    idx = {k: v for k, v in tracked().items() if not v.startswith('HELIX_REALTIME_SISO_ISAC/board/')}
    rows = []
    for inst, rc in sorted(recipes().items()):
        for role, src, rel in plan_child(inst, rc):
            if (inst, f'board/{rel}') not in have:
                rows.append(dict(child=inst, role=role, board_path=f'board/{rel}', sha256=sha(src), original_path=str(src),
                                 git_identical=idx.get(blob(src), ''), vivado_source=''))
    print(json.dumps([(m['child'], m['board_path'], m['sha256'][:12]) for m in rows], indent=1))
    if dry:
        return
    for m in rows:
        dst = SUB / m['board_path']
        if dst.exists():
            raise SystemExit(f'{dst} already exists')
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(m['original_path'], dst)
        assert sha(dst) == m['sha256']
    write_manifest(existing + rows)
    rcs = json.loads((BOARD / 'RECIPES.json').read_text())
    for inst, rc in recipes().items():
        rcs[inst]['rel'] = rc['rel']
    (BOARD / 'RECIPES.json').write_text(json.dumps(rcs, indent=1) + '\n')
    print('added', len(rows))


def main():
    dry = '--dry-run' in sys.argv
    if '--add-gen' in sys.argv:
        return add_gen(dry)
    if '--add-missing' in sys.argv:
        return add_missing(dry)
    rcs = recipes()
    idx = tracked()
    rows, seen = [], {}
    for inst, rc in sorted(rcs.items()):
        for role, src, rel in plan_child(inst, rc):
            rows.append((inst, role, src, rel))
    for role, src, rel in board_files():
        rows.append(('board', role, src, rel))
    manifest, conflicts, size = [], [], 0
    for inst, role, src, rel in rows:
        h = sha(src)
        if rel in seen and seen[rel] != h:
            conflicts.append((rel, str(src)))
            continue
        if rel not in seen:
            size += src.stat().st_size
        seen[rel] = h
        manifest.append(dict(child=inst, role=role, board_path=f'board/{rel}', sha256=h, original_path=str(src),
                             git_identical=idx.get(blob(src), '')))
    summary = dict(children=len(rcs), rows=len(manifest), unique_files=len(seen), bytes=size, conflicts=conflicts,
                   by_role={r: sum(1 for m in manifest if m['role'] == r) for r in sorted({m['role'] for m in manifest})})
    print(json.dumps(summary, indent=1, default=str))
    if conflicts:
        raise SystemExit('board path conflicts; not copying')
    if dry:
        return
    if BOARD.exists():
        raise SystemExit('board/ already exists')
    for m in manifest:
        dst = SUB / m['board_path']
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(m['original_path'], dst)
        assert sha(dst) == m['sha256']
    with open(BOARD / 'MANIFEST.tsv', 'w') as f:
        f.write('child\trole\tboard_path\tsha256\toriginal_path\tgit_identical\n')
        for m in manifest:
            f.write('\t'.join(m[k] for k in ('child', 'role', 'board_path', 'sha256', 'original_path', 'git_identical')) + '\n')
    (BOARD / 'RECIPES.json').write_text(json.dumps(rcs, indent=1) + '\n')
    print('copied', len(seen))


if __name__ == '__main__':
    main()
