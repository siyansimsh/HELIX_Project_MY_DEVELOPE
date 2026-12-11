"""Can a session start overwrite the RFDC QMC set by agc_gain.py? Static evidence only (read-only).

1. Board app ELF (P3 app 75bc63fc, the one in BOOT 867e2b05 and the P3PDUA images): call graph from
   objdump (bl/b targets). For every UDP command handler in the app's command table, list the RFDC
   driver functions it can reach, and flag QMC writes, tile reset/startup/shutdown and driver init.
   Also list who reaches XRFdc_Reset / XRFdc_CfgInitialize (expected: boot-time init_drivers only).
2. Block design (candidate_016, the P3 line parent the AGC survey used for the RFDC xci): where the
   app's EMIO GPIO (initPlatform's hard-reset pins) goes, and what drives the RFDC AXI-lite and
   stream resets.
Commands actually sent per session are counted separately by commands.py from a session pcap.
"""
import collections
import hashlib
import json
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[5]
APP = REPO/('research/HELIX_P3_INTEGRATED_BUILD_20261110_001/artifacts/boot_inputs/'
            'HELIX_freertos_directrf.75bc63fc1965874aa740148d979590cd50e8f08ba7aa13c81b4c556ab75e721b.elf')
BD = REPO/('research/HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001/candidate/project/'
           'HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.srcs/'
           'sources_1/bd/design_1/design_1.bd')
OD = ('/home/lab609/Xilinx/2025.2/gnu/aarch64/lin/aarch64-linux/x86_64-petalinux-linux/usr/bin/'
      'aarch64-amd-linux/aarch64-amd-linux-objdump')
HANDLERS = ('initPlatform', 'setNCOfreq', 'setNyquistZone', 'setQMCsettings', 'writeReg', 'readReg', 'setFreezeCal',
            'triggerTX', 'triggerRX', 'loadSSB', 'changeTXsplit', 'changeRXsplit', 'enableRX', 'configUDPServer')
RISKY = re.compile(r'QMC|_Reset$|StartUp|Shutdown|CfgInitialize|MultiConverter_Sync|SetDSA|conv_init|RFDC_driver_init')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def graph():
    calls, cur = collections.defaultdict(set), None
    for line in subprocess.run([OD, '-d', str(APP)], capture_output=True, text=True, check=True).stdout.splitlines():
        m = re.match(r'^[0-9a-f]+ <([^>]+)>:', line)
        if m:
            cur = m.group(1)
            continue
        m = re.search(r'\t(bl|b)\t[0-9a-f]+ <([^>+]+)>', line)
        if m and cur and m.group(2) != cur:
            calls[cur].add(m.group(2))
    return calls


def reach(calls, f):
    seen, stack = set(), [f]
    while stack:
        for c in calls[stack.pop()]:
            if c not in seen:
                seen.add(c)
                stack.append(c)
    return seen


def main():
    calls = graph()
    callers = collections.defaultdict(set)
    for f, cs in calls.items():
        for c in cs:
            callers[c].add(f)
    handlers = {}
    for h in HANDLERS:
        d = reach(calls, h)
        handlers[h] = dict(reachable_rfdc=sorted(x for x in d if x.startswith('XRFdc_')), flagged=sorted(x for x in d if RISKY.search(x)))
    up = {}
    for t in ('XRFdc_Reset', 'XRFdc_CfgInitialize', 'XRFdc_StartUp', 'XRFdc_SetQMCSettings', 'conv_init', 'RFDC_driver_init'):
        chain, frontier, seen = [], [t], set()
        while frontier:
            nxt = []
            for x in frontier:
                for c in sorted(callers[x]):
                    if c not in seen:
                        seen.add(c)
                        chain.append(f'{c} -> {x}')
                        nxt.append(c)
            frontier = nxt
        up[t] = chain
    bd = json.loads(BD.read_text())['design']
    nets = {}
    for name, n in bd.get('nets', {}).items():
        s = json.dumps(n.get('ports', []))
        if 'emio_gpio_o' in s or 'usp_rf_data_converter_0/' in s and 'reset' in s.lower() or 'ext_reset_in' in s:
            nets[name] = n.get('ports')
    out = dict(schema='QMC_PERSISTENCE_STATIC_V1', app_elf=dict(path=str(APP.relative_to(REPO)), sha256=sha(APP)), objdump=OD,
               block_design=dict(path=str(BD.relative_to(REPO)), sha256=sha(BD)), handlers=handlers, callers_of=up, bd_nets=nets,
               script=dict(path=str(Path(__file__).resolve().relative_to(REPO)), sha256=sha(Path(__file__).resolve())))
    path = Path(__file__).resolve().parents[1]/'STATIC.json'
    path.write_text(json.dumps(out, indent=1)+'\n')
    for h, v in handlers.items():
        print(h, 'flagged', v['flagged'])
    for t, c in up.items():
        print(t, c)


if __name__ == '__main__':
    main()
