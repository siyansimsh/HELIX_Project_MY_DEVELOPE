#!/usr/bin/env python3
"""A1 BOOT.bin: Stage 0b BOOT-B with only the application partition replaced by the A1 ELF.

Usage: package_boot.py <a1_app.elf> <out_dir> <git_commit>
FSBL, PMUFW and the PL bitstream (c213540a) are the Stage 0b inputs; BIF order as in Stage 0/0b. Checks with
`bootgen -read`: PMUFW+FSBL and PL partitions byte-equal to BOOT-B, the application partition equal to the
A1 ELF's loadable image and different from BOOT-B's. No SD write, no JTAG, no board access.
"""
import hashlib, json, re, shutil, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

BOOTGEN = Path('/home/lab609/Xilinx/Vitis/2022.2/bin/bootgen')
OBJCOPY = Path('/home/lab609/Xilinx/Vitis/2022.2/gnu/aarch64/lin/aarch64-none/bin/aarch64-none-elf-objcopy')
S0B = Path('/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/results/stage0b_bitstream_001')
BOOT_B = S0B / 'boot/BOOT.bin'
BOOT_B_SHA = '7a840debc28786ed6b396433c52d79bc6ad4b94ed0431283bf7fb0f10868d340'
INPUTS = {
    'FSBL': (S0B / 'boot/boot_inputs/fsbl_a53.7e4b7197732847052a8075e9524d96c5e3dd245d4064bae703603c5574ac02c5.elf',
             '7e4b7197732847052a8075e9524d96c5e3dd245d4064bae703603c5574ac02c5'),
    'PMUFW': (S0B / 'boot/boot_inputs/pmufw.c12ef52a8aeaa6fea4ff64d295f9ab7adcdbb9facfae244ac3f0cedb9d70f562.elf',
              'c12ef52a8aeaa6fea4ff64d295f9ab7adcdbb9facfae244ac3f0cedb9d70f562'),
    # The boot_inputs copy is the bitstream BOOT-B was built from; artifacts/ is not used (see
    # results/stage0b_bitstream_001/INCIDENT_20261125_HSI_EXTRACT.md).
    'PL_BITSTREAM': (S0B / 'boot/boot_inputs/stage0b_final_c213540a.1e07dc071352d5b55789297ce348e7308633dc77323ad4fabae9a280f356258e.bit',
                     '1e07dc071352d5b55789297ce348e7308633dc77323ad4fabae9a280f356258e'),
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def desc(p):
    p = Path(p)
    return {'path': str(p), 'bytes': p.stat().st_size, 'sha256': sha(p)}


def read_parts(image, log):
    before = sha(image)
    proc = subprocess.run([str(BOOTGEN), '-arch', 'zynqmp', '-read', str(image)], text=True, capture_output=True)
    assert proc.returncode == 0 and sha(image) == before, proc.stderr
    Path(log).write_text(proc.stdout + proc.stderr)
    data = Path(image).read_bytes()
    parts = []
    for chunk in proc.stdout.split('PARTITION HEADER TABLE ')[1:]:
        off = 4 * int(re.search(r'partition_offset \(0x20\)\s*:\s*(0x[0-9a-f]+)', chunk)[1], 16)
        ln = 4 * int(re.search(r'unencrypted_length \(0x04\)\s*:\s*(0x[0-9a-f]+)', chunk)[1], 16)
        dev = re.search(r'dest_device \[([^]]+)\]', chunk)[1]
        parts.append({'name': chunk.split(')')[0].lstrip('('), 'dest_device': dev, 'byte_offset': off, 'bytes': ln,
                      '_payload': data[off:off + ln]})
    return parts


def main(elf, out, commit):
    elf, out = Path(elf), Path(out)
    assert not out.exists(), f'refuse to reuse {out}'
    out.mkdir(parents=True)
    inputs = out / 'boot_inputs'
    inputs.mkdir()
    assert sha(BOOT_B) == BOOT_B_SHA
    comps = {}
    for role, (src, expected) in INPUTS.items():
        assert sha(src) == expected, role
        dst = inputs / Path(src).name
        shutil.copy2(src, dst)
        comps[role] = {**desc(dst), 'source': str(src)}
    app = inputs / f'a1_app.{sha(elf)}.elf'
    shutil.copy2(elf, app)
    comps['APPLICATION'] = {**desc(app), 'source': str(elf), 'git_commit': commit}
    bif = out / 'boot.bif'
    bif.write_text('the_ROM_image:\n{\n'
                   f"  [bootloader, destination_cpu=a53-0] {comps['FSBL']['path']}\n"
                   f"  [pmufw_image] {comps['PMUFW']['path']}\n"
                   f"  [destination_device=pl] {comps['PL_BITSTREAM']['path']}\n"
                   f"  [destination_cpu=a53-0] {comps['APPLICATION']['path']}\n"
                   '}\n')
    boot = out / 'BOOT.bin'
    cmd = [str(BOOTGEN), '-arch', 'zynqmp', '-image', str(bif), '-o', str(boot)]
    proc = subprocess.run(cmd, text=True, capture_output=True, cwd=out)
    (out / 'BOOTGEN.log').write_text(proc.stdout + proc.stderr)
    assert proc.returncode == 0 and boot.is_file(), proc.stderr

    new = read_parts(boot, out / 'BOOT_READ.log')
    ref = read_parts(BOOT_B, out / 'BOOT_B_READ.log')
    app_bin = out / 'a1_app.loadable.bin'
    subprocess.run([str(OBJCOPY), '-O', 'binary', str(app), str(app_bin)], check=True)
    checks = {
        'layout_PS_PL_PS': [p['dest_device'] for p in new] == ['PS', 'PL', 'PS'],
        'pmufw_fsbl_partition_equal_boot_b': new[0]['_payload'] == ref[0]['_payload'],
        'pl_partition_equal_boot_b': new[1]['_payload'] == ref[1]['_payload'],
        'app_partition_equal_a1_elf_loadable': new[2]['_payload'] == app_bin.read_bytes(),
        'app_partition_differs_from_boot_b': new[2]['_payload'] != ref[2]['_payload'],
    }
    for p in new + ref:
        p['sha256'] = hashlib.sha256(p.pop('_payload')).hexdigest()
    app_bin.unlink()
    result = {
        'status': 'PASS_A1_BOOT_PACKAGING' if all(checks.values()) else 'FAILED',
        'created': datetime.now(timezone.utc).astimezone().isoformat(),
        'boot': desc(boot), 'bif': desc(bif), 'bootgen_command': cmd, 'components': comps,
        'partitions': new, 'boot_b': {**desc(BOOT_B), 'partitions': ref}, 'checks': checks,
        'scope': ['NOT_DEPLOYED', 'NO_SD_WRITE', 'NO_JTAG', 'NO_BOARD', 'NO_RF'],
    }
    (out / 'BOOT_MANIFEST.json').write_text(json.dumps(result, indent=1) + '\n')
    print(result['status'], json.dumps(checks), result['boot']['sha256'])


if __name__ == '__main__':
    main(*sys.argv[1:4])
