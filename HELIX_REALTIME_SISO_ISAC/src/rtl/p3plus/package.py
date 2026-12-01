"""Package the P3+ bitstream with the pinned P31 software and verify the three partitions."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def package(out, p31, tx_receipt=None, rx_receipt=None):
    helper = module('p31_build', PROJECT/'firmware/p31/build.py')
    bit_reader = module('bit_reader', PROJECT.parent/'research/HELIX_OFDM_LIVE_INPUT_REPLAY_001/validate_exported_artifacts.py')
    ref = p31/'BOOT_P31.bin'
    old = json.loads((PROJECT/'firmware/p31/BOOT_MANIFEST.json').read_text())
    helper.require(helper.sha(ref) == old['hashes'][ref.name], 'P3.1 identity')
    elf = p31/'HELIX_freertos_directrf.elf'
    helper.require(helper.sha(elf) == old['hashes'][elf.name], 'application identity')
    bit = out/'p3p.bit'
    _, payload = bit_reader.parse_bit(bit.read_bytes())
    # Bootgen packs bitstream words in little-endian order.
    expected = bytearray(len(payload))
    for i in range(4):
        expected[i::4] = payload[3-i::4]
    result = out/'BOOT_P3P.bin'
    helper.require(not result.exists(), 'fresh BOOT output required')
    fsbl, pmu, _ = map(Path,old['inputs'])
    for f in [fsbl, pmu]:
        helper.require(helper.sha(f) == f.name.split('.')[-2], 'software source identity')
    simulations = {}
    for name, bench in [('tx', tx_receipt or out/'xsim_tx_002/RECEIPT.json'),
                        ('rx', rx_receipt or out/'xsim_rx_001/RECEIPT.json')]:
        verdict = json.loads(bench.read_text())
        helper.require(verdict['status'] == 'PASS', str(bench))
        simulations[name] = dict(path=str(bench), sha256=helper.sha(bench), verdict=verdict)
    timing_report = out/'route_timing.rpt'
    timing = timing_report.read_text()
    values = re.search(r'WNS\(ns\).*?\n\s*-+[^\n]*\n\s*(-?[\d.]+)\s+(-?[\d.]+)\s+\d+\s+\d+\s+(-?[\d.]+)',timing,re.S)
    helper.require(values is not None and min(float(values[1]),float(values[3]))>=0, 'routed WNS/WHS')
    bif = out/'boot.bif'
    bif.write_text(f'the_ROM_image:\n{{\n  [bootloader, destination_cpu=a53-0] {fsbl}\n'
                   f'  [pmufw_image] {pmu}\n  [destination_device=pl] {bit}\n'
                   f'  [destination_cpu=a53-0] {elf}\n}}\n')
    subprocess.run([helper.BOOTGEN,'-arch','zynqmp','-image',bif,'-o',result],cwd=out,check=True)
    def read(f):
        log = subprocess.check_output([helper.BOOTGEN,'-arch','zynqmp','-read',f],cwd=out,text=True)
        (out/(f.stem+'.read.log')).write_text(log)
        return helper.parts(f,log)
    before, after = read(ref),read(result)
    helper.require(after[0]==before[0] and after[2]==before[2] and after[1]==expected and after[1]!=before[1],
                   'partition mismatch')
    receipt = dict(status='PASS',scope='routed timing, functional XSim and offline packaging',wns_ns=float(values[1]),
                   whs_ns=float(values[3]),hashes={f.name:helper.sha(f) for f in
                   (result,bit,out/'p3p_routed.dcp',out/'p3p.ltx',timing_report,elf,ref)},
                   simulations=simulations, inputs=dict(fsbl=helper.sha(fsbl),pmufw=helper.sha(pmu)),
                   partitions=[dict(bytes=len(p),sha256=hashlib.sha256(p).hexdigest(),equal_p31=(p==before[i])) for i,p in enumerate(after)])
    (out/'BOOT_MANIFEST.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build',type=Path)
    parser.add_argument('p31',type=Path)
    parser.add_argument('--tx-receipt',type=Path)
    parser.add_argument('--rx-receipt',type=Path)
    a=parser.parse_args()
    package(a.build.resolve(),a.p31.resolve(),a.tx_receipt,a.rx_receipt)
