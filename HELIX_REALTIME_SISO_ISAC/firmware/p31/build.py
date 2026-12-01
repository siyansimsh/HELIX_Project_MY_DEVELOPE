"""Build P3.1 in a fresh output directory from the archived DirectRF sources and BSP."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = Path('/home/lab609/HELIX_fw/directrf_ws_orig/HELIX_vitis_directrf_ws_noboot/HELIX_freertos_directrf')
P3 = HERE.parents[2] / 'research/HELIX_P3_INTEGRATED_BUILD_20261110_001/artifacts'
TOOLCHAIN = Path('/home/lab609/Xilinx/Vitis/2022.2/gnu/aarch64/lin/aarch64-none/bin')
BOOTGEN = '/home/lab609/Xilinx/Vitis/2022.2/bin/bootgen'
ORIGINAL_ELF = '75bc63fc1965874aa740148d979590cd50e8f08ba7aa13c81b4c556ab75e721b'
ORIGINAL_BOOT = '867e2b05b92118efc8bca96a351a74ff835b2c5ee69c0ad373a0cfb6fec29a28'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def parts(image, log):
    data = image.read_bytes()
    rows = []
    for section in log.split('PARTITION HEADER TABLE ')[1:]:
        start = 4 * int(re.search(r'partition_offset \(0x20\)\s*:\s*(0x\w+)', section)[1], 16)
        size = 4 * int(re.search(r'unencrypted_length \(0x04\)\s*:\s*(0x\w+)', section)[1], 16)
        require(0 < size <= len(data) - start, 'partition outside image')
        rows.append((re.search(r'dest_device \[([^]]+)\]', section)[1], data[start:start+size]))
    require([dev for dev, _ in rows] == ['PS', 'PL', 'PS'], 'unexpected BOOT layout')
    return [payload for _, payload in rows]


def build(out):
    out.mkdir(parents=True, exist_ok=False)
    src = out / 'src'
    src.mkdir()
    pins = json.loads((HERE / 'inputs.json').read_text())
    require(sha(BASE / 'Debug/HELIX_freertos_directrf.elf') == ORIGINAL_ELF, 'archive ELF identity')
    for name, digest in pins.items():
        p = BASE / 'src' / name
        require(sha(p) == digest, name)
        (src / name).write_text(p.read_text())   # archived C files have CRLF
    subprocess.run(['patch', '--batch', '--fuzz=0', '-p1', '-i', HERE/'p31.patch'], cwd=src, check=True)
    with (out/'build.log').open('w') as log:
        subprocess.run(['make', '-j2', '-f', HERE.parent/'b41/Makefile', f'SRC={src}', f'OUT={out}'],
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    elf = out / 'HELIX_freertos_directrf.elf'
    mapfile = elf.with_suffix('.map')
    nm = subprocess.check_output([TOOLCHAIN/'aarch64-none-elf-nm', '-S', '-n', elf], text=True)
    symbols = {}
    for name, expected in [('ssb_dma', 262144), ('tx_buf', 64), ('recv_buf', 64)]:
        m = re.search(rf'^([\da-f]+) ([\da-f]+) [bB] {name}$', nm, re.M)
        require(m is not None, name)
        address, size = (int(x, 16) for x in m.groups())
        require(size == expected and address % 64 == 0, name)
        symbols[name] = [address, address + size]
    start = min(pair[0] for pair in symbols.values())
    end = max(pair[1] for pair in symbols.values())
    stack_end = int(re.search(r'^([\da-f]+) \w __el0_stack$', nm, re.M)[1], 16)
    require(0 < stack_end <= start < end <= 0x80000000, 'map DDR or stack overlap')
    ranges = sorted(symbols.values())
    require(all(a[1] <= b[0] for a, b in zip(ranges, ranges[1:])), 'buffers overlap')
    old = P3/'BOOT_HELIX_P3_GRID_PRELOAD_E81_001.bin'
    require(sha(old) == ORIGINAL_BOOT, 'reference BOOT')
    old_bif = (P3/'boot.bif').read_text()
    template = re.findall(r'\]\s+([^\n]+)', old_bif)
    require(len(template) == 4, 'input BIF')
    for name in template:
        p = Path(name)
        require(sha(p) == p.name.split('.')[-2], f'input identity {name}')
    bif = out/'boot.bif'
    bif.write_text(old_bif.replace(template[3], str(elf)))
    boot = out/'BOOT_P31.bin'
    subprocess.run([BOOTGEN, '-arch', 'zynqmp', '-image', bif, '-o', boot], cwd=out, check=True)
    def read_boot(path):
        log = subprocess.check_output([BOOTGEN, '-arch', 'zynqmp', '-read', path], cwd=out, text=True)
        (out/(path.stem+'.read.log')).write_text(log)
        return parts(path, log)
    ref, new = read_boot(old), read_boot(boot)
    raw = out/'app.load.bin'
    subprocess.run([TOOLCHAIN/'aarch64-none-elf-objcopy', '-O', 'binary', elf, raw], check=True)
    require(new[:2] == ref[:2] and new[2] == raw.read_bytes() and new[2] != ref[2], 'partition comparison')
    hashes = {p.name: sha(p) for p in (elf, mapfile, boot, HERE/'p31.patch')}
    receipt = dict(status='PASS', scope='offline ELF, linker layout and BOOT partition comparison',
                   parent_boot_sha256=sha(old), parent_elf_sha256=ORIGINAL_ELF, hashes=hashes,
                   stack_end=stack_end, dma_intervals=symbols, inputs=template[:3],
                   partitions=[dict(bytes=len(buf), sha256=hashlib.sha256(buf).hexdigest(),
                                    equal_parent=buf == ref[i]) for i, buf in enumerate(new)])
    (out/'BOOT_MANIFEST.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    build(parser.parse_args().output.resolve())
