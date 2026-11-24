"""Offline provenance audit of the 117 child DCPs of reference final.dcp (rtl_rebuild_004).

For every child: VLNV / source type, the IP run that produced the identical DCP (matched by
SHA-256 across Codex generation roots), the source files that run read (module_ref: read_verilog /
read_vhdl lines; packaged IP: component.xml file sets of the matching IP_REPO entry), and whether
each source file's exact content is tracked by git (git blob id in `git ls-files -s`).
Reads only; writes PROVENANCE.json / PROVENANCE.tsv into a new results root. No Vivado.
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'mailbox_pfs_hold'))
from common import RESULTS, SUB, desc, now, sha256, write_json

REPO = SUB.parent
BUILD = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004'
BOARD = BUILD / 'opt/work/board'
CHILDREN = RESULTS / 'ps_board_113_control_integration_board_opt_001/LOADED_CHILDREN.json'
OUT = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004_provenance_002'
FIRST = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004_provenance_001'  # producer search limited to HELIX.runs; kept
SPIRIT = '{http://www.spiritconsortium.org/XMLSchema/SPIRIT/1685-2009}'


def git_blob(path):
    data = Path(path).read_bytes()
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()


def tracked_index():
    out = subprocess.run(['git', '-C', str(REPO), 'ls-files', '-s'], capture_output=True, text=True, check=True).stdout
    idx = defaultdict(list)
    for line in out.splitlines():
        meta, path = line.split('\t', 1)
        idx[meta.split()[1]].append(path)
    return idx


def run_index(children):
    """Map child DCP sha256 -> producing IP run (generation, run dir), matched on size first."""
    want = defaultdict(set)
    for d in children.values():
        want[d['size_bytes']].add(d['sha256'])
    hits = {}
    roots = sorted(glob.glob(str(RESULTS / '*/INPUT/HELIX/HELIX.runs'))) + sorted(glob.glob(str(RESULTS / '*/work/board/INPUT/HELIX/HELIX.runs')))
    for runs in roots:
        for dcp in glob.glob(runs + '/*_synth_1/*.dcp'):
            try:
                size = os.path.getsize(dcp)
            except OSError:
                continue
            if size in want:
                h = sha256(Path(dcp))
                if h in want[size]:
                    hits.setdefault(h, []).append(dcp)
    # Children not produced by a project IP run: Codex stage outputs (native child DCPs) under work/.
    missing = {h for s in want.values() for h in s} - set(hits)
    if missing:
        sizes = {sz for sz, hs in want.items() if hs & missing}
        for pat in ('*/work/*.dcp', '*/work/*/*.dcp', '*/*.dcp', '*/work/board/*.dcp'):
            for dcp in glob.glob(str(RESULTS / pat)):
                try:
                    size = os.path.getsize(dcp)
                except OSError:
                    continue
                if size in sizes:
                    h = sha256(Path(dcp))
                    if h in missing:
                        hits.setdefault(h, []).append(dcp)
    return hits


def run_sources(run_tcl):
    t = Path(run_tcl).read_text(errors='replace')
    files = []
    for block in re.findall(r'read_(?:verilog|vhdl)[^\n{]*\{([^}]*)\}', t) + re.findall(r'read_(?:verilog|vhdl)(?: -\S+)*(?: \S+)? (/\S+\.(?:s?v|vhdl?))\s*$', t, re.M):
        files += [f for f in block.split() if f.startswith('/')]
    ips = re.findall(r'read_ip -quiet (\S+\.xci)', t)
    repos = re.findall(r'set_property ip_repo_paths \{?([^}\]\n]+)', t)
    return files, ips, [r for x in repos for r in x.split()]


def component_files(repo_dirs, vlnv):
    v, l, n, ver = vlnv.split(':')
    for repo in repo_dirs:
        for comp in glob.glob(repo + '/**/component.xml', recursive=True):
            try:
                root = ET.parse(comp).getroot()
            except ET.ParseError:
                continue
            tag = lambda k: (root.find(SPIRIT + k).text if root.find(SPIRIT + k) is not None else None)
            if (tag('vendor'), tag('library'), tag('name'), tag('version')) == (v, l, n, ver):
                base = Path(comp).parent
                files = sorted({str((base / f.find(SPIRIT + 'name').text).resolve())
                                for f in root.iter(SPIRIT + 'file')
                                if f.find(SPIRIT + 'name') is not None
                                and re.search(r'\.(s?v|vhdl?|cpp|c|h|xdc|tcl)$', f.find(SPIRIT + 'name').text or '')})
                return comp, files
    return None, []


def main():
    OUT.mkdir(exist_ok=False)
    children = json.loads(CHILDREN.read_text())
    # the rebuild copy is what final.dcp linked; only the HPM1 child differs from Codex's list
    for inst, d in children.items():
        rel = Path(d['path']).relative_to(RESULTS / 'ps_board_113_control_integration_board_opt_001/work/board')
        cur = BOARD / rel
        d.update(rebuild_path=str(cur), rebuild_sha256=sha256(cur), rebuild_size=cur.stat().st_size)
    lookup = {inst: dict(size_bytes=d['rebuild_size'], sha256=d['rebuild_sha256']) for inst, d in children.items()}
    hits = run_index(lookup)
    tracked = tracked_index()
    rows = []
    for inst, d in sorted(children.items()):
        name = Path(d['rebuild_path']).parent.name
        xci = BOARD / f'INPUT/HELIX/HELIX.srcs/sources_1/bd/design_1/ip/{name}/{name}.xci'
        ref = json.loads(xci.read_text(), strict=False)['ip_inst']['component_reference'] if xci.exists() else None
        vendor = ':'.join(ref.split(':')[:2]) if ref else 'none'
        kind = {'xilinx.com:ip': 'Xilinx catalog IP', 'xilinx.com:module_ref': 'module_ref (in-house RTL)',
                'xilinx.com:user': 'packaged in-house IP (xilinx.com:user)', 'user.org:user': 'packaged in-house IP (user.org)'}.get(vendor, 'no xci')
        runs = hits.get(d['rebuild_sha256'], [])
        run = runs[0] if runs else None
        sources, ips, repos, comp = [], [], [], None
        if inst.endswith('helix_hpm1_control_0'):
            # regenerated by rtl_rebuild_004 (tests/rtl/rtl_rebuild/synth_ip.tcl), not by a Codex IP run
            rr = json.loads((BUILD / 'RECEIPT.json').read_text())['rtl']
            runs = [str(BUILD / 'ip/work/candidate_hpm1.dcp')]; run = None
            sources = [rr[k]['path'] for k in ('release', 'mount', 'wrapper', 'candidate')]
        if run:
            tcl = Path(run).with_suffix('.tcl')
            if tcl.exists():
                sources, ips, repos = run_sources(tcl)
        if ref and vendor in ('xilinx.com:user', 'user.org:user'):
            comp, cfiles = component_files(repos or [str(BOARD / 'INPUT/fpga/IP_REPO'), str(BOARD / 'CANDIDATE_REPO')], ref)
            sources = sources + cfiles
        src_rows = []
        for f in sorted(set(sources)):
            p = Path(f)
            if p.exists() and p.is_file():
                blob = git_blob(p)
                src_rows.append(dict(path=f, sha256=sha256(p), git_tracked_paths=tracked.get(blob, []),
                                     under_results='/results/' in f))
            else:
                src_rows.append(dict(path=f, missing=True))
        xci_tracked = tracked.get(git_blob(xci), []) if xci.exists() else []
        n_src = len(src_rows); n_trk = sum(bool(s.get('git_tracked_paths')) for s in src_rows)
        rows.append(dict(instance=inst, ip=name, component_reference=ref, kind=kind, child_dcp=dict(path=d['rebuild_path'], sha256=d['rebuild_sha256']),
                         producing_runs=runs, component_xml=comp, xci_git_tracked=xci_tracked, sources=src_rows,
                         sources_total=n_src, sources_git_tracked=n_trk,
                         status=('XILINX_CATALOG' if vendor == 'xilinx.com:ip' else
                                 'NO_PRODUCER_FOUND' if not runs else
                                 'PRODUCED_BY_STAGE_NO_RUN_SCRIPT' if not n_src else
                                 'NO_SOURCE_LIST' if not n_src else
                                 'ALL_SOURCES_IN_GIT' if n_trk == n_src else
                                 'SOME_SOURCES_ONLY_OUTSIDE_GIT')))
    summary = dict(children=len(rows), by_kind=Counter(r['kind'] for r in rows), by_status=Counter(r['status'] for r in rows),
                   untracked_sources=sorted({s['path'] for r in rows for s in r['sources'] if not s.get('git_tracked_paths')}))
    write_json(OUT / 'PROVENANCE.json', dict(generated=now(), reference_final_dcp_sha256='5f29051512e6e29a0d17547aa63e28c9cd8212d36c8aeba7322e6811e1e5a4fb',
                                             children_source=desc(CHILDREN), summary=summary, rows=rows, hardware_accessed=False, vivado_runs=0))
    with open(OUT / 'PROVENANCE.tsv', 'w') as f:
        f.write('instance\tip\tkind\tstatus\tsources_git_tracked/total\tproducing_run\n')
        for r in rows:
            f.write(f"{r['instance']}\t{r['ip']}\t{r['kind']}\t{r['status']}\t{r['sources_git_tracked']}/{r['sources_total']}\t{(r['producing_runs'] or [''])[0]}\n")
    print(json.dumps(dict(summary, untracked_sources=len(summary['untracked_sources'])), indent=1, default=str))


if __name__ == '__main__':
    main()
