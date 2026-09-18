#!/usr/bin/env python3
"""Preserve bounded source/ELF checks after all-one GPIO readback; no network."""
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE = Path('/home/lab609/下載/HELIX_vitis_directrf_ws_noboot-20260819T214942Z-1-001.zip')
ELF = ROOT / 'research/exact4900_rx_export_replay/software_audit/golden_snapshot/HELIX_freertos_directrf.elf'
OBJDUMP = '/home/lab609/Xilinx/Vitis/2022.2/gnu/aarch64/lin/aarch64-none/bin/aarch64-none-elf-objdump'
OUT = HERE / 'gpio_offline_audit'


def main():
    OUT.mkdir(exist_ok=False)
    result = dict(offline_only=True, archive=str(ARCHIVE),
        archive_sha256=hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),
        elf=str(ELF), elf_sha256=hashlib.sha256(ELF.read_bytes()).hexdigest(), members=[], commands=[])
    if result['archive_sha256'] != '9092f3f3310885dcf32b18b2d9fdb2879fc665abf289e1e7f3786e407d5a0d4d':
        raise RuntimeError('archive identity changed')
    prefix = 'HELIX_vitis_directrf_ws_noboot/'
    member_names = [prefix + 'HELIX_freertos_directrf/src/' + x for x in
                    ('gpio_driver.c', 'gpio_driver.h', 'cmd_parser.c', 'main.c')]
    member_names.append(prefix + 'HELIX_directrf_platform/zynqmp_fsbl/psu_init.c')
    with zipfile.ZipFile(ARCHIVE) as archive, (OUT / 'SOURCE_EXCERPTS.md').open('x') as log:
        for name in member_names:
            raw = archive.read(name)
            lines = raw.decode().splitlines()
            result['members'].append(dict(path=name, sha256=hashlib.sha256(raw).hexdigest()))
            if name.endswith('psu_init.c'):
                selected = set()
                for i, line in enumerate(lines):
                    if ('FF0A' in line.upper() or 'GPIO_' in line) and i > 19700:
                        selected.update(range(max(0, i-2), min(len(lines), i+3)))
            else:
                selected = set(range(min(len(lines), 150)))
            log.write('\n## ' + name + '\n\n```text\n')
            for i in sorted(selected):
                log.write(f'{i+1}: {lines[i]}\n')
            log.write('```\n')
    for function in ('readReg', 'Xil_In32', 'cmdParseArg', 'config_gpio',
                     'XGpioPs_CfgInitialize', 'XGpioPs_SetDirectionPin', 'XGpioPs_SetOutputEnablePin'):
        command = [OBJDUMP, '-d', '--disassemble=' + function, str(ELF)]
        proc = subprocess.run(command, capture_output=True, text=True)
        with (OUT / (function + '.disassembly.txt')).open('x') as f:
            f.write(proc.stdout)
        with (OUT / (function + '.stderr.txt')).open('x') as f:
            f.write(proc.stderr)
        result['commands'].append(dict(argv=command, exit_code=proc.returncode))
        if proc.returncode:
            raise RuntimeError('objdump failed')
    result['limitations'] = [
        'Archived application/FSBL source and application ELF, not active-SD byte attestation',
        'No whole-boot execution or current PS MMIO state reconstructed by this offline audit',
        'GPIO init configures direction/OEN; it does not establish an all-zero output-data contract',
        'Selected generated PS-PL reset sequence uses DATA5/EMIO95, not DATA3/HELIX bits0..6',
    ]
    with (OUT / 'AUDIT.json').open('x') as f:
        json.dump(result, f, indent=2)
        f.write('\n')
    print(json.dumps(dict(offline_only=True, hashed_archive_members=len(result['members']),
                         disassembled_functions=len(result['commands']), output=str(OUT))))


if __name__ == '__main__':
    main()
