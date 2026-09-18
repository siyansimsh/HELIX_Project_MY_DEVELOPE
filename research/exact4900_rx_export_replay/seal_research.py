#!/usr/bin/env python3
"""Seal completed offline evidence, refusing to overwrite any earlier seal."""
import hashlib
import json
from pathlib import Path
import re

BASE=Path(__file__).resolve().parent
REPO=BASE.parents[1]

def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def save(p,v):
    with p.open('x') as f: json.dump(v,f,indent=2,ensure_ascii=False); f.write('\n')

def main():
    targets=[BASE/'FINAL_CHECKS.json',BASE/'SHA256SUMS',BASE/'SEAL_VERIFICATION.json']
    if any(p.exists() for p in targets): raise FileExistsError('refuse replacing existing final receipts/seal')
    run=BASE/'runs/replay_003'
    protected=json.loads((run/'source_before.json').read_text())
    assert all(sha(REPO/path)==expected for path,expected in protected.items())
    fixture=json.loads((BASE/'fixtures/grid_001/metadata.json').read_text())
    assert sha(BASE/'fixtures/grid_001/grid_cycles.txt')==fixture['grid_cycles_sha256']
    original=Path(fixture['source_directory'])
    assert all(sha(original/name)==expected for name,expected in fixture['source_sha256'].items())
    verified=json.loads((run/'final_verification/verification.json').read_text())
    assert verified['status']=='PASS' and verified['cross_arm_payload_byte_exact']
    functions={}
    for arm in ('early','late'):
        x=json.loads((run/arm/'analysis/summary.json').read_text())
        assert x['functional_pass'] and x['all_stage_contract_pass'] and x['fixture_cadence_pass']
        assert x['checker_controls']['all_pass']
        functions[arm]=dict(functional_pass=x['functional_pass'],all_stage_contract_pass=x['all_stage_contract_pass'],
            output_bytes=x['output']['actual_bytes'],fragment_lengths=x['output']['actual_fragment_bytes'])
    software=BASE/'software_audit'
    for opt in ('0','2'):
        assert (software/f'runs/probes_001/parser_original_O{opt}.exit_code.txt').read_text().strip()=='1'
        assert (software/f'runs/probes_001/parser_candidate_O{opt}.exit_code.txt').read_text().strip()=='0'
    for probes in ('probes_002','probes_003'):
        codes=list((software/'runs'/probes).glob('*.exit_code.txt'))
        assert len(codes)>=4 and all(p.read_text().strip()=='0' for p in codes)
    lineage=json.loads((software/'runs/golden_lineage_001/lineage.json').read_text())
    assert lineage['all_loadable_file_bytes_match_golden_boot']
    assert sha(REPO/'sdimage/BOOT_directrf_with_pmufw.bin')==lineage['boot_sha256']
    assert sha(software/'golden_snapshot/HELIX_freertos_directrf.elf')==lineage['elf_sha256']
    docs=[BASE/'REPORT.md',BASE/'topology_provenance.md',BASE/'fixture_notes.md',
          software/'REPORT.md',software/'SUPPLEMENT_SSB_STATUS_002.md',software/'SUPPLEMENT_SSB_DMA_003.md']
    checked_links=[]
    for doc in docs:
        for link in re.findall(r'\]\(([^)]+)\)',doc.read_text()):
            if '://' in link or link.startswith('#'): continue
            target=(doc.parent/link.split('#')[0]).resolve()
            assert target.exists(),(doc,link,target)
            checked_links.append(dict(document=str(doc.relative_to(BASE)),target=link))
    save(targets[0],dict(status='PASS',protected_source_and_evidence_count=len(protected),
        original_fixture_pins_unchanged=True,functions=functions,
        archived_golden_firmware_match=True,local_report_links_checked=len(checked_links),links=checked_links,
        no_live_result_claim=True,production_candidate_deployed=False))
    entries=[]
    for path in sorted(BASE.rglob('*')):
        if not path.is_file() or path in targets[1:]: continue
        if path.is_symlink(): raise RuntimeError(f'unexpected symlink in seal: {path}')
        entries.append((sha(path),str(path.relative_to(REPO))))
    with targets[1].open('x') as f:
        for digest,path in entries: f.write(f'{digest}  {path}\n')
    # Independently reread every sealed path; keep verification outside its own seal.
    bad=[path for digest,path in entries if sha(REPO/path)!=digest]
    assert not bad,bad
    save(targets[2],dict(status='PASS',entries=len(entries),mismatches=bad,
        checksum_file=str(targets[1].relative_to(REPO)),checksum_sha256=sha(targets[1]),
        checksum_cwd=str(REPO),verification_excluded_from_own_seal=True))
    print(json.dumps(dict(status='PASS',sealed_files=len(entries),local_links=len(checked_links)),indent=2))

if __name__=='__main__': main()
