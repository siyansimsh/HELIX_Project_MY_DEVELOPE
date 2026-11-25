"""Equivalence of the 29 in-house child DCPs rebuilt only from board/ (git) sources.

Per child: a mirror tree is built under a new results root from board/ files only (placed at their
recorded original paths relative to the repo), the producing script is rewritten to that mirror
(IP cache disabled, cut after the write_checkpoint of the child DCP), run in project mode as
recorded, and the result is compared with the child DCP linked into final.dcp: utilization,
sorted cell (NAME, REF_NAME, INIT) and net lists, and write_verilog -mode funcsim with header/
timestamp lines removed. Any mismatch is reported; sources are never edited to make it match.

  python3 board_equiv.py [--only <instance-substring>] [--jobs 3]
"""
import concurrent.futures as cf
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'mailbox_pfs_hold'))
from common import RESULTS, SUB, Blocked, desc, now, run_step, sha256, write_json

REPO = SUB.parent
BOARD = SUB / 'board'
ROOT = RESULTS / 'ps_board_113_integrated_board_equiv_001'
COPY = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004/opt/work/board'
PROV = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004_provenance_002/PROVENANCE.json'
VIVADO = '/home/lab609/Xilinx/Vivado/2022.2/bin/vivado'

COMPARE_TCL = r'''
lassign $argv dcp tag
open_checkpoint $dcp
report_utilization -file ${tag}_UTIL.rpt
set f [open ${tag}_CELLS.tsv w]
foreach c [lsort [get_cells -hier -filter {IS_PRIMITIVE}]] {puts $f "$c\t[get_property REF_NAME $c]\t[get_property -quiet INIT $c]"}
close $f
set f [open ${tag}_NETS.txt w]
foreach n [lsort [get_nets -hier]] {puts $f $n}
close $f
write_verilog -force -mode funcsim ${tag}_FUNCSIM.v
# Connectivity that survives IP encryption (2026-11-25): every leaf pin of every primitive and the
# flat (top-of-hierarchical-group) net it is on, plus how many pins resolve to a net at all.
set f [open ${tag}_CONN.tsv w]
set npins 0; set nnet 0; set mode top
if {[catch {get_nets -quiet -top_net_of_hierarchical_group -of_objects [lindex [get_pins -of_objects [lindex [get_cells -hier -filter {IS_PRIMITIVE}] 0]] 0]}]} {set mode segment}
foreach c [lsort [get_cells -hier -filter {IS_PRIMITIVE}]] {
    foreach p [lsort [get_pins -quiet -of_objects $c]] {
        incr npins
        if {$mode eq "top"} {set n [get_nets -quiet -top_net_of_hierarchical_group -of_objects $p]} else {set n [get_nets -quiet -of_objects $p]}
        if {[llength $n]} {incr nnet}
        puts $f "$p\t$n"
    }
}
close $f
set f [open ${tag}_CONN_STATS.txt w]; puts $f "mode=$mode pins=$npins pins_with_net=$nnet"; close $f
close_design
puts PASS_COMPARE_DUMP
'''


def child_rows():
    # MANIFEST: '#' note line (Vivado version), header, then rows; vivado_lib rows have no board file and
    # are copied from the Vivado install (vivado_source) with their sha256 checked.
    lines = [l for l in (BOARD / 'MANIFEST.tsv').read_text().splitlines() if not l.startswith('#')]
    by = {}
    for l in lines[1:]:
        child, role, bpath, h, orig, gitid, vsrc = (l.split('\t') + [''] * 7)[:7]
        by.setdefault(child, []).append(dict(role=role, board=bpath, sha256=h, orig=orig, vivado_source=vsrc))
    return by


class LibraryMismatch(Exception):
    pass


def mirror_path(mroot, orig):
    return mroot / Path(orig).relative_to(REPO)


def rewrite(text, mroot, out_name, kind, cut=True):
    text = text.replace(str(REPO), str(mroot))
    text = re.sub(r'set cacheID \[config_ip_cache[^\n]*\]', 'set cacheID ""', text)
    text = re.sub(r'^(\s*)config_ip_cache -add', r'\1# config_ip_cache -add', text, flags=re.M)
    if kind == 'udp':   # measurement-only open of the native child before the synthesis
        text = re.sub(r'open_checkpoint native_udp_child\.dcp\ninventory native\nclose_project\n', '', text)
    lines = text.splitlines()
    hits = [i for i, l in enumerate(lines) if 'write_checkpoint' in l and out_name in l]
    if not hits:   # e.g. synth_ip.tcl writes ${variant}_hpm1.dcp
        hits = [i for i, l in enumerate(lines) if l.strip().startswith('write_checkpoint')]
    last = max(hits)
    # Keep the whole script so every brace stays balanced (a cut inside the IP run script's
    # `if { $cacheID == "" } {` block failed three times); exit right after the child DCP is written.
    tail = ['puts PASS_BOARD_REPLAY_SYNTH'] + (['exit'] if cut else [])   # cut=False: run the rest (e.g. native.tcl netlist assertions)
    return '\n'.join(lines[:last + 1] + tail + lines[last + 1:]) + '\n'


def normalize_funcsim(p):
    """(sha of plain lines, plain line count, encrypted-block structure). Plain = outside
    `pragma protect` blocks, header comments and `timescale dropped. Encrypted blocks are re-keyed on
    every write, so only their `pragma protect` header lines (tool, key owners, byte counts) compare."""
    keep, enc, prot = [], [], False
    for l in Path(p).read_text(errors='replace').splitlines():
        if '`pragma protect begin_protected' in l:
            prot = True; enc.append([]); continue
        if '`pragma protect end_protected' in l:
            prot = False; continue
        if prot:
            if l.startswith('`pragma protect'):
                enc[-1].append(re.sub(r'\s+', ' ', l))
            continue
        if l.startswith('//') or l.startswith('`timescale'):
            continue   # tool/date/command header comments
        keep.append(l)
    return hashlib.sha256('\n'.join(keep).encode()).hexdigest(), len(keep), enc


def util_numbers(p):
    rows = {}
    for l in Path(p).read_text(errors='replace').splitlines():
        m = re.match(r'\|\s*([A-Za-z][^|]*?)\s*\|\s*(\d+)\s*\|', l)
        if m:
            rows.setdefault(m.group(1), int(m.group(2)))
    return rows


def child_dir(inst):
    return ROOT / re.sub(r'[^A-Za-z0-9_]+', '_', inst.replace('design_1_i/', ''))


def verdict(inst):
    """EQUIVALENT (attempt or recompare), ACCEPTED_EQUIVALENT (user acceptance record), else latest status."""
    d = child_dir(inst)
    res = sorted(list(d.glob('attempt_*/RESULT.json')) + list(d.glob('attempt_*/recompare_[0-9][0-9][0-9]/RESULT.json')))
    for r in res:
        if json.loads(r.read_text()).get('status') == 'EQUIVALENT':
            return 'EQUIVALENT', r
    for a in sorted(d.glob('attempt_*/ACCEPTANCE_[0-9][0-9][0-9].json')):
        if json.loads(a.read_text()).get('decision') == 'ACCEPTED_EQUIVALENT':
            return 'ACCEPTED_EQUIVALENT', a
    return (json.loads(res[-1].read_text()).get('status') if res else None), (res[-1] if res else None)


def dependency_product(dep):
    """The dependency child's DCP replayed from board/ only; it must be EQUIVALENT."""
    v, r = verdict(dep['child'])
    if v != 'EQUIVALENT':
        raise RuntimeError(f"dependency {dep['child']} is {v}, not EQUIVALENT")
    rec = json.loads(r.read_text())
    if 'replayed_child' not in rec:   # a recompare result: take the attempt's replay
        rec = json.loads((r.parent.parent / 'RESULT.json').read_text())
    path = Path(rec['replayed_child']['path'])
    if sha256(path) != rec['replayed_child']['sha256']:
        raise RuntimeError(f'dependency replay changed: {path}')
    return path, rec['replayed_child']['sha256']


STOP = __import__('threading').Event()   # set on the first non-EQUIVALENT child; checked before any start


def run_child(inst, rc, rows, orig_dcp):
    if STOP.is_set():
        return dict(instance=inst, status='NOT_STARTED_STOP_RULE')
    name = re.sub(r'[^A-Za-z0-9_]+', '_', inst.replace('design_1_i/', ''))
    n = 1
    while (ROOT / name / f'attempt_{n:03d}').exists():
        n += 1
    croot = ROOT / name / f'attempt_{n:03d}'   # never reuse or delete an earlier attempt
    mroot = croot / 'mirror'
    rec = dict(instance=inst, kind=rc['kind'], script=rc['script'], original_child=desc(orig_dcp))
    try:
        for r in rows:
            dst = mirror_path(mroot, r['orig'])
            dst.parent.mkdir(parents=True, exist_ok=True)
            if r['role'] == 'vivado_lib':
                if not r['vivado_source'] or sha256(r['vivado_source']) != r['sha256']:
                    raise LibraryMismatch(f"Vivado library file differs from MANIFEST: {r['vivado_source']} ({r['orig']})")
                shutil.copyfile(r['vivado_source'], dst)
            else:
                shutil.copyfile(SUB / r['board'], dst)
            if sha256(dst) != r['sha256']:
                raise RuntimeError(f'mirror copy mismatch {dst}')
        for dep in rc.get('depends_on', []):
            src, h = dependency_product(dep)
            dst = mirror_path(mroot, dep['product']); dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            if sha256(dst) != h:
                raise RuntimeError(f'dependency copy mismatch {dst}')
            rec.setdefault('dependencies', []).append(dict(child=dep['child'], product=dep['product'], replayed_from=desc(src),
                                                           reference_sha256=dep['reference_sha256']))
        cwd = mirror_path(mroot, rc['cwd']); cwd.mkdir(parents=True, exist_ok=True)
        stext = Path(rc['script']).read_text(errors='replace')
        for blk in re.findall(r'ip_repo_paths\s+\{([^}]*)\}|ip_repo_paths\s+(\S+)', stext):
            for d in ' '.join(blk).split():
                if d.startswith(str(REPO)):
                    mirror_path(mroot, d).mkdir(parents=True, exist_ok=True)
        for d in re.findall(r'ip_output_repo\s+(\S+)', stext):
            if d.startswith(str(REPO)):
                mirror_path(mroot, d).mkdir(parents=True, exist_ok=True)
        kind = 'udp' if 'UDP_COHERENT' in rc['script'] else rc['kind']
        script_text = rewrite(Path(rc['script']).read_text(errors='replace'), mroot, rc['out'], kind)
        rscript = croot / 'replay.tcl'; rscript.write_text(script_text)
        argv = [a.replace(str(REPO), str(mroot)) for a in rc['argv']]
        r = run_step(croot, 'replay', [VIVADO, '-mode', 'batch', '-nojournal', '-nolog', '-source', str(rscript)] + (['-tclargs'] + argv if argv else []), cwd, 3 * 3600)
        out = cwd / rc['out']
        text = (croot / 'replay/stdout').read_text(errors='replace')
        if r['returncode'] != 0 or 'PASS_BOARD_REPLAY_SYNTH' not in text or not out.exists():
            raise RuntimeError(f'replay synthesis failed rc={r["returncode"]}')
        rec['replayed_child'] = desc(out)
        compare(croot, croot / 'compare', orig_dcp, out, rec)
    except Blocked as e:
        rec.update(status='BLOCKED', reason=str(e))
    except LibraryMismatch as e:
        rec.update(status='STOPPED_VIVADO_LIBRARY_MISMATCH', reason=str(e))
    except Exception as e:  # noqa: BLE001
        rec.update(status='FAILED', reason=f'{type(e).__name__}: {e}')
    if rec['status'] != 'EQUIVALENT':
        STOP.set()   # set in the worker before it can pick up the next child
    write_json(croot / 'RESULT.json', rec)
    return rec


def compare(croot, cmp_dir, orig_dcp, out, rec):
    """Dump both DCPs and compare. EQUIVALENT needs identical utilization, cell (NAME/REF/INIT), net and
    leaf-pin connectivity lists, identical funcsim outside encrypted blocks and identical encrypted-block
    structure (headers, byte counts). Ciphertext itself is not comparable (re-keyed on every write)."""
    cmp_dir.mkdir()
    (cmp_dir / 'compare.tcl').write_text(COMPARE_TCL)
    for tag, dcp in (('orig', orig_dcp), ('new', out)):
        step = f'{cmp_dir.name}_dump_{tag}'
        r = run_step(croot, step, [VIVADO, '-mode', 'batch', '-nojournal', '-nolog', '-source', 'compare.tcl', '-tclargs', str(dcp), tag], cmp_dir, 3 * 3600)
        if r['returncode'] != 0 or 'PASS_COMPARE_DUMP' not in (croot / step / 'stdout').read_text(errors='replace'):
            raise RuntimeError(f'dump {tag} failed')
    u0, u1 = util_numbers(cmp_dir / 'orig_UTIL.rpt'), util_numbers(cmp_dir / 'new_UTIL.rpt')
    c0, c1 = (cmp_dir / 'orig_CELLS.tsv').read_text(), (cmp_dir / 'new_CELLS.tsv').read_text()
    n0, n1 = (cmp_dir / 'orig_NETS.txt').read_text(), (cmp_dir / 'new_NETS.txt').read_text()
    k0, k1 = (cmp_dir / 'orig_CONN.tsv').read_text(), (cmp_dir / 'new_CONN.tsv').read_text()
    f0, f1 = normalize_funcsim(cmp_dir / 'orig_FUNCSIM.v'), normalize_funcsim(cmp_dir / 'new_FUNCSIM.v')
    rec['compare'] = dict(utilization_identical=u0 == u1, cells_identical=c0 == c1, nets_identical=n0 == n1,
                          connectivity_identical=k0 == k1,
                          connectivity_stats=dict(orig=(cmp_dir / 'orig_CONN_STATS.txt').read_text().strip(),
                                                  new=(cmp_dir / 'new_CONN_STATS.txt').read_text().strip()),
                          funcsim_plain_identical=f0[0] == f1[0], encrypted_structure_identical=f0[2] == f1[2],
                          encrypted_blocks=len(f0[2]), funcsim_raw_identical=sha256(cmp_dir / 'orig_FUNCSIM.v') == sha256(cmp_dir / 'new_FUNCSIM.v'),
                          cells=c0.count('\n'), nets=n0.count('\n'), pins=k0.count('\n'), funcsim_plain_lines=f0[1],
                          same_dcp_bytes=sha256(orig_dcp) == sha256(out),
                          util_diff={k: (u0.get(k), u1.get(k)) for k in set(u0) | set(u1) if u0.get(k) != u1.get(k)})
    keys = ('utilization_identical', 'cells_identical', 'nets_identical', 'connectivity_identical',
            'funcsim_plain_identical', 'encrypted_structure_identical')
    rec['status'] = 'EQUIVALENT' if all(rec['compare'][k] for k in keys) else 'MISMATCH'


def recompare(names):
    """Re-run only the comparison (no synthesis) on the latest attempt of each named child; the result
    goes to attempt_NNN/recompare_MMM/RESULT.json, the attempt's own RESULT.json is kept."""
    prov = {r['instance']: r for r in json.loads(PROV.read_text())['rows']}
    for name in names:
        att = sorted((ROOT / name).glob('attempt_*'))[-1]
        old = json.loads((att / 'RESULT.json').read_text())
        m = 1
        while (att / f'recompare_{m:03d}').exists():
            m += 1
        rdir = att / f'recompare_{m:03d}'
        rec = dict(instance=old['instance'], kind=old['kind'], script=old['script'], recompare_of=desc(att / 'RESULT.json'),
                   original_child=desc(Path(prov[old['instance']]['child_dcp']['path'])),
                   replayed_child=desc(Path(old['replayed_child']['path'])))
        if rec['replayed_child']['sha256'] != old['replayed_child']['sha256']:
            raise SystemExit(f'{name}: replayed child changed since the attempt')
        try:
            compare(att, rdir, Path(rec['original_child']['path']), Path(old['replayed_child']['path']), rec)
        except Exception as e:  # noqa: BLE001
            rdir.mkdir(exist_ok=True)
            rec.update(status='FAILED', reason=f'{type(e).__name__}: {e}')
        write_json(rdir / 'RESULT.json', rec)
        print(rec['status'], rec['instance'], json.dumps({k: v for k, v in rec.get('compare', {}).items() if k != 'util_diff'}), flush=True)
        if rec['status'] != 'EQUIVALENT':
            print('STOP: recompare not equivalent', flush=True)
            return False
    return True


def main():
    if '--recompare' in sys.argv:
        names = sys.argv[sys.argv.index('--recompare') + 1].split(',')
        sys.exit(0 if recompare(names) else 1)
    only = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None
    jobs = int(sys.argv[sys.argv.index('--jobs') + 1]) if '--jobs' in sys.argv else 3
    recipes = json.loads((BOARD / 'RECIPES.json').read_text())
    rows = child_rows()
    prov = {r['instance']: r for r in json.loads(PROV.read_text())['rows']}
    ROOT.mkdir(exist_ok=True)
    def done(i):
        return verdict(i)[0] in ('EQUIVALENT', 'ACCEPTED_EQUIVALENT')
    todo = [(i, rc) for i, rc in sorted(recipes.items()) if (only is None or only in i) and not done(i)]
    # dependencies first: a child whose depends_on children are not yet done waits for a later run
    waiting = [i for i, rc in todo if any(not done(d['child']) for d in rc.get('depends_on', []))]
    if waiting:
        print('WAITING_FOR_DEPENDENCIES', waiting, flush=True)
    todo = [(i, rc) for i, rc in todo if i not in waiting]
    results = []
    ex = cf.ThreadPoolExecutor(max_workers=jobs)
    futs = {ex.submit(run_child, i, rc, rows[i], Path(prov[i]['child_dcp']['path'])): i for i, rc in todo}
    stopped = False
    for f in cf.as_completed(futs):
        if f.cancelled():
            continue
        r = f.result()
        if r['status'] == 'NOT_STARTED_STOP_RULE':
            continue
        results.append(r)
        print(r['status'], r['instance'], r.get('reason', '')[:200], flush=True)
        if r['status'] != 'EQUIVALENT':
            STOP.set()
        if r['status'] != 'EQUIVALENT' and not stopped:
            # stop rule: any mismatch/failure -> start no further child (running ones finish)
            stopped = True
            for g in futs:
                g.cancel()
            print('STOP: not starting further children', flush=True)
    ex.shutdown(wait=True)
    summary = {i: verdict(i)[0] for i in sorted(recipes) if verdict(i)[0] is not None}
    write_json(ROOT / 'SUMMARY.json', dict(generated=now(), board_manifest=desc(BOARD / 'MANIFEST.tsv'), statuses=summary,
                                           counts={s: list(summary.values()).count(s) for s in set(summary.values())}))
    print(json.dumps({s: list(summary.values()).count(s) for s in set(summary.values())}))


if __name__ == '__main__':
    main()
