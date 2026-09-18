#!/usr/bin/env python3
"""Build one isolated preparation bundle. Host compilation only; no runner live mode."""
from pathlib import Path
import hashlib
import json
import subprocess
import shutil
import sys
import time

ROOT = Path('/home/lab609/HELIX_Project_My_Develope')
BASE = Path(__file__).resolve().parent

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for part in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(part)
    return h.hexdigest()

def write(path, value):
    with path.open('x') as stream:
        stream.write(json.dumps(value, indent=2) + '\n')

def run(out, name, command):
    receipt = dict(command=command, cwd=str(ROOT), started=time.time(), hardware_access=False)
    write(out / f'{name}_command.json', receipt)
    with (out / f'{name}.log').open('xb') as log:
        p = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    receipt.update(exit_code=p.returncode, finished=time.time())
    write(out / f'{name}_process.json', receipt)
    if p.returncode:
        raise RuntimeError(f'{name} failed ({p.returncode}); preserved {out / (name + ".log")}')

def main():
    out = BASE / 'builds' / sys.argv[1]
    out.mkdir(parents=True, exist_ok=False)
    files = [ROOT / 'experiments/experiment_runner.cpp', ROOT / 'CMakeLists.txt',
             ROOT / 'examples/helpers.cpp', ROOT / 'examples/helpers.h']
    files += sorted((ROOT / 'include').rglob('*.[hH]'))
    files += sorted((ROOT / 'lib').glob('*.cpp'))
    files += [BASE / x for x in ('campaign_a.cpp', 'campaign_a_core.hpp', 'contract.json', 'prepare.py')]
    pins = {str(p): sha(p) for p in files}
    for source in files:
        target = out / 'source_snapshot' / source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    spec = json.loads((BASE / 'contract.json').read_text())
    spec['pinned_files'] = [dict(path=p, sha256=h) for p, h in pins.items()]
    spec_path = out / 'campaign_a_spec.json'
    write(spec_path, spec)
    # The spec excludes the linked binary to avoid a hash cycle. Its hash is
    # compiled into that binary; the future approval binds BOTH hashes.
    with (out / 'campaign_pins.hpp').open('x') as stream:
        stream.write(f'#pragma once\nconstexpr const char* kSpecPath = "{spec_path}";\n'
                     f'constexpr const char* kSpecSha256 = "{sha(spec_path)}";\n')
    cmake_dir = out / 'cmake'
    run(out, 'configure', ['cmake', '-S', str(ROOT), '-B', str(cmake_dir), '-DBUILD_TESTING=OFF'])
    run(out, 'library_build', ['cmake', '--build', str(cmake_dir), '--target', 'HELIX', '-j', '4'])
    binary = out / 'campaign_a'
    command = ['g++', '-std=c++17', '-O2', '-Wall', '-Wextra', '-Wno-unused-function',
               '-I', str(ROOT), '-I', str(out), '-I', str(BASE),
               str(BASE / 'campaign_a.cpp'), str(ROOT / 'examples/helpers.cpp'),
               str(cmake_dir / 'libHELIX.a'), '-pthread', '-o', str(binary)]
    run(out, 'runner_build', command)
    drift = [p for p, h in pins.items() if sha(Path(p)) != h]
    if drift:
        raise RuntimeError(f'source changed during compilation: {drift}')
    write(out / 'build_receipt.json', dict(status='BUILT_NOT_AUTHORIZED_NOT_HARDWARE_TESTED',
        spec=dict(path=str(spec_path), sha256=sha(spec_path)),
        runner=dict(path=str(binary), sha256=sha(binary)),
        library=dict(path=str(cmake_dir / 'libHELIX.a'), sha256=sha(cmake_dir / 'libHELIX.a')),
        source_pins_unchanged=True, hardware_access=False, rf_transmission=False))
    print(out / 'build_receipt.json')

if __name__ == '__main__':
    main()
