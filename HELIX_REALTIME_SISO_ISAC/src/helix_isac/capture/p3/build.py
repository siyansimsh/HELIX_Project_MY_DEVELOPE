"""Build the P3 continuous session against the exact 11/11 P3 live objects.

Nothing under research/, lib/ or include/ is modified. The only generated
source is the continuous Guard, produced from the pinned 11/11 Guard by
checked text replacements, with the patch saved beside the binary.
"""
from __future__ import annotations
import difflib
import json
from pathlib import Path
import subprocess
from ...storage import PROJECT, REPO, atomic_json, descriptor, sha256

HERE = Path(__file__).resolve().parent
LIVE = REPO/'research/HELIX_P3_LIVE_ENTRY_TIMING_20261111_001'
E1 = REPO/'research/HELIX_E1_ATTENUATION_ENTRY_20261108_001/acquisition_001'
CAMPAIGNS = REPO/'research/exact4900_candidate_fix/build_abr_cc_successor/campaigns'
GUARD_SOURCE = LIVE/'host/p3_contract.hpp'
GUARD_SHA = 'e01eee47c6e146cde7807ad4342e16a2225949a5d28e484984c3ae8374125062'
# Objects linked into the 11/11 P3 live binary 543625934574… (receipts/BINARY_LINK.json),
# minus the one-chunk adapter/main which this session replaces.
LINKED_OBJECTS = [
    E1/'build/udp_transport_observed.o',
    CAMPAIGNS/'HELIX_RX73_PRE_PRIMING_STATUS_READ_ISOLATION_001/candidate/build/runtime_observer.o',
    CAMPAIGNS/'HELIX_RX73_PRE_PRIMING_STATUS_READ_ISOLATION_001/candidate/build/rfdc_runtime_snapshot.o',
    CAMPAIGNS/'HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/candidate/build/radio_control_10392.o',
    CAMPAIGNS/'HELIX_RX73_PRE_PRIMING_STATUS_READ_ISOLATION_001/candidate/build/helpers.o',
    REPO/'research/exact4900_campaign_a_retest_01/builds/build_001/cmake/libHELIX.a',
]
# The 11/11 adapter/main were compiled with this exact command (pre-includes radio_control_p3.h).
ADAPTER_COMPILE = REPO/'research/HELIX_P3_INTEGRATED_BUILD_20261110_001/receipts/HOST_ADAPTER_COMPILE_002.json'
ADAPTER_COMPILE_SHA = '664871ad68f131ed4c519b3c2f968775b549594f4b41358e4fe09b1894d87b76'
RADIO_CONTROL_P3 = REPO/'research/HELIX_P3_INTEGRATED_BUILD_20261110_001/host/radio_control_p3.h'
RADIO_CONTROL_P3_SHA = '3d0277ecc8ade2c679b7f663f047e75a820cec48d5582684cfd16dbdcdf2f792'

REPLACEMENTS = [
    ('namespace p3 {', 'namespace helix_isac_p3_continuous {'),
    ('bool stopped_=false,armed=false,pending=false;unsigned done=0;',
     'bool stopped_=false,armed=false,pending=false;unsigned done=0; const unsigned max_tx_;'),
    ('Trace t={},Flush f={}):read(r),write(w),now(n),pause(p),record(log),trace(t),flush(f){}',
     'Trace t={},Flush f={},unsigned max_tx=2):read(r),write(w),now(n),pause(p),record(log),trace(t),flush(f),'
     'max_tx_(max_tx){if(max_tx_<2||max_tx_>200001)fail("P3_CONTINUOUS_TX_BUDGET_REJECTED");}'),
    ('pending||done>=2', 'pending||done>=max_tx_'),
    # The 4-bit hardware counters wrap every 16 frames; compare modulo 16.
    ('if((v&0x3ffff)!=(0x10000u|done*0x1111u))', 'if((v&0x3ffff)!=(0x10000u|(done&15u)*0x1111u))'),
    ('if(n<done||n>target)fail("P3_COUNTER_RESET_SKIP_OR_WRONG_TRANSACTION");',
     'if(n!=(done&15u)&&n!=(target&15u))fail("P3_COUNTER_RESET_SKIP_OR_WRONG_TRANSACTION");'),
    ('return (v&0x3ffff)==(0x10000u|target*0x1111u);', 'return (v&0x3ffff)==(0x10000u|(target&15u)*0x1111u);'),
]


def generate_guard(root: Path) -> Path:
    if sha256(GUARD_SOURCE) != GUARD_SHA:
        raise ValueError('11/11 P3 guard changed; review the generator before updating the pin')
    original = GUARD_SOURCE.read_text()
    candidate = original
    for old, new in REPLACEMENTS:
        if candidate.count(old) != 1:
            raise ValueError('P3 guard transformation shape changed: ' + old[:40])
        candidate = candidate.replace(old, new)
    header = root/'p3_continuous_guard.hpp'
    anchor = ' // Call on normal return'
    if candidate.count(anchor) != 1:
        raise ValueError('P3 guard interface changed')
    candidate = candidate.replace(anchor, '#include "burst_guard.inc"\n'+anchor)
    header.write_text(candidate)
    (root/'GUARD.patch').write_text(''.join(difflib.unified_diff(
        original.splitlines(True), candidate.splitlines(True), fromfile=str(GUARD_SOURCE), tofile=str(header))))
    return header


def build(root: Path) -> dict:
    root = root.resolve()
    if not root.is_relative_to((PROJECT/'results').resolve()):
        raise ValueError('build root must be inside subproject results')
    root.mkdir(parents=True, exist_ok=False)
    generate_guard(root)
    profiles = PROJECT/'runbooks/p3_p0/images.json'
    releases = json.loads(profiles.read_text())
    rows = []
    for name, image in releases.items():
        digest = image['sha256']
        if name not in ('P31', 'P3P', 'P3PD', 'P3PDU', 'P3PDUA', 'P3PDUA_A2') or len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest):
            raise ValueError('invalid P3 image registry')
        rows.append('    if (name == "'+name+'" && sha == "'+digest+'") return true;')
    (root/'p3_boot_profiles.hpp').write_text(
        'static bool qualified_image(const std::string& name, const std::string& sha) {\n'
        +'\n'.join(rows)+'\n    return false;\n}\n')
    main = HERE/'p3_session_main.cpp'
    shim = HERE/'p3_offline_shim.c'
    results = (PROJECT/'results').resolve()
    binary, shim_so = root/'p3_continuous_session', root/'p3_offline_shim.so'
    if sha256(ADAPTER_COMPILE) != ADAPTER_COMPILE_SHA or sha256(RADIO_CONTROL_P3) != RADIO_CONTROL_P3_SHA:
        raise ValueError('11/11 compile receipt or radio_control_p3.h changed')
    base = json.loads(ADAPTER_COMPILE.read_text())['command']
    i = base.index('-c')
    if base[i+1].rsplit('/', 1)[-1] != 'p3_application_adapter.cpp' or base[i+2] != '-o' or '-MMD' not in base:
        raise ValueError('11/11 compile command shape changed')
    flags = [x for x in base[1:i] if x not in ('-MMD', '-MF') and not x.endswith('.d')]
    # Keep the pinned historical streamer header intact; add inline methods only to
    # the generated adapter. Members, layout and the linked objects remain identical.
    streamer = REPO/'include/streamer.h'
    if sha256(streamer) != 'cb1e611cb06a9f4b1788de816823ade18d0586877ad35ff7e21c890e05de7ca1':
        raise ValueError('P3 streamer header identity changed')
    streamer_header = root/'streamer.h'
    marker = '        /** @brief Sets the exact expected UDP fragment size'
    original = streamer.read_text()
    if original.count(marker) != 1:
        raise ValueError('P3 streamer adapter entry changed')
    streamer_header.write_text(original.replace(marker, (HERE/'drain_streamer.inc').read_text()+'\n'+marker))
    header = root/'p3p_radio_control.h'
    anchor = '        void p3_write_arm(uint32_t value)'
    adapter = RADIO_CONTROL_P3.read_text()
    if adapter.count(anchor) != 1:
        raise ValueError('P3 register adapter entry changed')
    header.write_text(adapter.replace(anchor,
        '        void replay_copies(uint32_t n) { cmdManager->writeReg(0xB000C010u,n); }\n'
        '        void pop_rx_stamp() { cmdManager->writeReg(0xB0009020u,1); }\n'+anchor))
    flags[flags.index(str(RADIO_CONTROL_P3))] = str(header)
    compile_main = ['g++', *flags, '-Wno-subobject-linkage', f'-DPROJECT_RESULTS="{results}"', '-I', str(root), '-I', str(HERE),
                    '-c', str(main), '-o', str(root/'p3_session_main.o')]
    link = ['g++', str(root/'p3_session_main.o'), *map(str, LINKED_OBJECTS), '-lcrypto', '-ldl', '-pthread',
            '-Wl,-Map=' + str(root/'link.map'), '-o', str(binary)]
    compile_shim = ['gcc', '-O2', '-Wall', '-Wextra', '-fPIC', '-shared', str(shim), '-ldl', '-o', str(shim_so)]
    steps = []
    for name, command in [('compile_main', compile_main), ('link', link), ('compile_shim', compile_shim)]:
        result = subprocess.run(command, capture_output=True, text=True)
        (root/f'{name}.stderr').write_text(result.stderr)
        steps.append(dict(name=name, command=command, returncode=result.returncode))
        if result.returncode:
            break
    ok = all(s['returncode'] == 0 for s in steps) and len(steps) == 3
    receipt = dict(schema='HELIX_P3_CONTINUOUS_BUILD_V1', status='PASS' if ok else 'FAIL', steps=steps,
                   adapter_compile_reference=descriptor(ADAPTER_COMPILE), radio_control_p3=descriptor(RADIO_CONTROL_P3), ila_diagnostic_abi=1,
                   rd_loop_abi=1, rd_controller=descriptor(HERE/"rd_loop.py"), rd_entry=descriptor(PROJECT/"scripts/p3-session"), drain_abi=1, drain_source=descriptor(HERE/'drain.hpp'), streamer=descriptor(streamer),
                   drain_adapter=descriptor(HERE/'drain_streamer.inc'), streamer_candidate=descriptor(streamer_header),
                   tdm_abi=2, tdm_files=descriptor(HERE/"tdm_files.hpp"), tdm_source=descriptor(HERE/"tdm_session.hpp"),
                   burst_abi=1, burst_guard=descriptor(HERE/'burst_guard.inc'), burst_source=descriptor(HERE/'burst.hpp'), adapter_candidate=descriptor(header), main=descriptor(main), shim_source=descriptor(shim), boot_registry=descriptor(profiles), boot_header=descriptor(root/'p3_boot_profiles.hpp'),
                   guard_source=descriptor(GUARD_SOURCE), guard_candidate=descriptor(root/'p3_continuous_guard.hpp'),
                   linked_objects=[descriptor(p) for p in LINKED_OBJECTS],
                   live_binary_reference='research/HELIX_P3_LIVE_ENTRY_TIMING_20261111_001/p3/acquisition_001/build/mp4_runner '
                                         '543625934574deec3f777f832a87248e29d1fee62cb550dd85df0e1dcb8af1d4',
                   binary=descriptor(binary) if ok else None, shim=descriptor(shim_so) if ok else None,
                   hardware_accessed=False, rf_operations=0)
    atomic_json(root/'BUILD_RECEIPT.json', receipt)
    if not ok:
        failed = next(s for s in steps if s['returncode'])
        raise RuntimeError(failed['name'] + ': ' + (root/f"{failed['name']}.stderr").read_text()[-3000:])
    return receipt
