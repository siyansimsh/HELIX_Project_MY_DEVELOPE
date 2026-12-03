"""Package P3PDU with its P3PD software and compare the extracted partitions."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct
import subprocess

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


p31 = load_module('p31_build', PROJECT / 'firmware/p31/build.py')
bits = load_module('bit_reader', PROJECT.parent / 'research/HELIX_OFDM_LIVE_INPUT_REPLAY_001/validate_exported_artifacts.py')


def partitions(path, out):
    report = subprocess.check_output([p31.BOOTGEN, '-arch', 'zynqmp', '-read', path], cwd=out, text=True)
    (out / (path.stem + '.read.log')).write_text(report)
    first, pl, app = p31.parts(path, report)
    # Bootgen combines PMUFW then FSBL in partition 0. The boot header gives
    # the offset and the individual lengths (our inputs are unauthenticated).
    with path.open('rb') as stream:
        offset, pmu, pmu_total, fsbl, fsbl_total = struct.unpack_from('<5I', stream.read(0x48), 0x30)
        p31.require(pmu == pmu_total and fsbl == fsbl_total and pmu + fsbl == len(first), 'PMU/FSBL sizes')
        stream.seek(offset)
        p31.require(stream.read(len(first)) == first, 'PS bootloader offset')
    return dict(PMUFW=first[:pmu], FSBL=first[pmu:], PL=pl, APP=app)


def verify_tests(paths, dut_sha):
    fir_modes = set()
    lengths = set()
    evidence = {}
    for path in paths:
        receipt = json.loads(path.read_text())
        p31.require(receipt.get('status') == 'PASS' and receipt['dut_sha256'] == dut_sha, f'test / DUT identity: {path}')
        if receipt.get('mode') == 'P3PDU':
            count = receipt['n']
            p31.require(receipt['dac_words'] == count * 123776 and len(receipt['dac_frame_sha256']) == count,
                        f'DAC scoreboard: {path}')
            lengths.add(count)
        else:
            fir_modes.add(receipt['directed'])
        evidence[str(path)] = p31.sha(path)
    p31.require(lengths == {1, 3, 16, 64} and fir_modes == {False, True}, 'missing simulation coverage')
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('--tests', type=Path, nargs='+', required=True)
    args = parser.parse_args()
    out = args.build.resolve()
    dut = HERE / 'TxUpsampleIFS_top.vhd'
    evidence = verify_tests(args.tests, p31.sha(dut))
    route = (out / 'route_timing.rpt').read_text()
    timing = re.search(r'WNS\(ns\).*?\n\s*-+[^\n]*\n\s*(-?[\d.]+)\s+(-?[\d.]+)\s+\d+\s+\d+\s+(-?[\d.]+)', route, re.S)
    p31.require(timing and min(float(timing[1]), float(timing[3])) >= 0, 'routed WNS/WHS')
    route_status = (out / 'route_status.rpt').read_text()
    p31.require(re.search(r'nets with routing errors\.+\s*:\s*0\s*:', route_status), 'routing errors')

    baseline = PROJECT / 'results/p3pd_build_003'
    old = json.loads((PROJECT / 'firmware/p3pd/BOOT_MANIFEST.json').read_text())
    ref = baseline / 'BOOT_P3PD.bin'
    app = baseline / 'HELIX_freertos_directrf.elf'
    fsbl, pmu, _ = map(Path, json.loads((PROJECT / 'firmware/p31/BOOT_MANIFEST.json').read_text())['inputs'])
    for path in (ref, app):
        p31.require(p31.sha(path) == old['hashes'][path.name], path.name)
    for path in (fsbl, pmu):
        p31.require(p31.sha(path) == path.name.split('.')[-2], path.name)

    bit = out / 'p3pdu.bit'
    _, payload = bits.parse_bit(bit.read_bytes())
    expected = bytearray(len(payload))
    for index in range(4):
        expected[index::4] = payload[3-index::4]
    boot = out / 'BOOT_P3PDU.bin'
    p31.require(not boot.exists(), 'fresh BOOT output required')
    bif = out / 'p3pdu.bif'
    bif.write_text(f'the_ROM_image:\n{{\n  [bootloader, destination_cpu=a53-0] {fsbl}\n'
                   f'  [pmufw_image] {pmu}\n  [destination_device=pl] {bit}\n  [destination_cpu=a53-0] {app}\n}}\n')
    subprocess.run([p31.BOOTGEN, '-arch', 'zynqmp', '-image', bif, '-o', boot], cwd=out, check=True)
    before, after = partitions(ref, out), partitions(boot, out)
    parts = {}
    for name, chunk in after.items():
        equal = chunk == before[name]
        parts[name] = dict(size=len(chunk), sha256=hashlib.sha256(chunk).hexdigest(),
                           parent_sha256=hashlib.sha256(before[name]).hexdigest(), equal_p3pd=equal)
        p31.require(equal == (name != 'PL'), name)
    p31.require(after['PL'] == expected, 'extracted configuration payload mismatch')
    files = [boot, bit, ref, fsbl, pmu, app, dut, out / 'p3pdu_routed.dcp', out / 'route_timing.rpt']
    receipt = dict(status='PASS', scope='OFFLINE_XSIM_ROUTED_PACKAGING',
                   wns_ns=float(timing[1]), whs_ns=float(timing[3]),
                   hashes={path.name: p31.sha(path) for path in files}, parts=parts, tests=evidence)
    (out / 'BOOT_MANIFEST.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(receipt['hashes'][boot.name])


if __name__ == '__main__':
    main()
