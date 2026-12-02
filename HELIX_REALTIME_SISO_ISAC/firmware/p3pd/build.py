"""Build the P31 app plus burst drain against the original BSP and P3P PL."""
import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
P31 = HERE.parent / 'p31'
spec = importlib.util.spec_from_file_location('p31', P31 / 'build.py')
p31 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p31)
P3P_BOOT = '2d278e68ba8a82dd01f54ae84b0ceb178e89efa79e43052d7a128e61ddae0294'


def build(out):
    parent = PROJECT / 'results/p3p_build_001'
    old = parent / 'BOOT_P3P.bin'
    p31.require(p31.sha(old) == P3P_BOOT, 'P3P BOOT identity')
    out.mkdir(parents=True, exist_ok=False)
    src = out / 'src'
    src.mkdir()
    for name, digest in json.loads((P31 / 'inputs.json').read_text()).items():
        original = p31.BASE / 'src' / name
        p31.require(p31.sha(original) == digest, name)
        (src / name).write_text(original.read_text())
    for patch in (P31 / 'p31.patch', HERE / 'command.patch'):
        subprocess.run(['patch', '--batch', '--fuzz=0', '-p1', '-i', patch], cwd=src, check=True)
    shutil.copyfile(HERE / 'drain.c', src / 'drain.c')
    with (out / 'build.log').open('w') as log:
        subprocess.run(['make', '-j2', '-f', HERE.parent / 'b41/Makefile', f'SRC={src}', f'OUT={out}'],
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    elf = out / 'HELIX_freertos_directrf.elf'
    bif = out / 'boot.bif'
    template = (parent / 'boot.bif').read_text()
    fsbl, pmu, bit, original_app = map(Path, re.findall(r'\]\s+([^\n]+)', template))
    reference = json.loads((parent / 'BOOT_MANIFEST.json').read_text())
    for source in (fsbl, pmu, bit, original_app):
        expected = reference['inputs'].get('fsbl' if source == fsbl else 'pmufw') if source in (fsbl, pmu) else reference['hashes'][source.name]
        p31.require(p31.sha(source) == expected, str(source))
    bif.write_text(template.replace(str(original_app), str(elf)))
    boot = out / 'BOOT_P3PD.bin'
    subprocess.run([p31.BOOTGEN, '-arch', 'zynqmp', '-image', bif, '-o', boot], cwd=out, check=True)

    def extract(path):
        log = subprocess.check_output([p31.BOOTGEN, '-arch', 'zynqmp', '-read', path], cwd=out, text=True)
        (out / (path.stem + '.read.log')).write_text(log)
        parts = p31.parts(path, log)
        (out / (path.stem + '.PL.bin')).write_bytes(parts[1])
        return parts

    before, after = extract(old), extract(boot)
    raw = out / 'app.load.bin'
    subprocess.run([p31.TOOLCHAIN / 'aarch64-none-elf-objcopy', '-O', 'binary', elf, raw], check=True)
    p31.require(after[:2] == before[:2] and after[2] != before[2] and after[2] == raw.read_bytes(),
                'BOOT partition comparison failed')
    receipt = dict(status='PASS', scope='OFFLINE_BUILD_AND_EXTRACTED_PARTITIONS', parent_sha256=p31.sha(old),
                   hashes={f.name: p31.sha(f) for f in (elf, elf.with_suffix('.map'), boot, bit, HERE / 'drain.c', HERE / 'command.patch')},
                   partitions=[dict(name=name, bytes=len(data), equal_parent=data == prior,
                                    parent_sha256=hashlib.sha256(prior).hexdigest(), sha256=hashlib.sha256(data).hexdigest())
                               for name, prior, data in zip(['FSBL+PMUFW', 'PL', 'APP'], before, after)])
    (out / 'BOOT_MANIFEST.json').write_text(json.dumps(receipt, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    build(parser.parse_args().output.resolve())
