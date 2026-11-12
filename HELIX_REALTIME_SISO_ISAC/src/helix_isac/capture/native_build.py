"""Isolated native build inputs. Never mutate shared HELIX sources."""
from __future__ import annotations
import difflib
from pathlib import Path
import shutil
import subprocess
from ..storage import PROJECT, REPO, atomic_json, descriptor, sha256

GUARD_SOURCE = REPO/'research/HELIX_P3_LIVE_ENTRY_TIMING_20261111_001/host/p3_contract.hpp'
GUARD_SHA = 'e01eee47c6e146cde7807ad4342e16a2225949a5d28e484984c3ae8374125062'


def generate_guard(root: Path) -> Path:
    if sha256(GUARD_SOURCE) != GUARD_SHA:
        raise ValueError('P3 guard changed; review generator before updating pin')
    original = GUARD_SOURCE.read_text()
    candidate = original
    replacements = [
        ('namespace p3 {', 'namespace helix_isac_candidate_p3 {'),
        ('bool stopped_=false,armed=false,pending=false;unsigned done=0;',
         'bool stopped_=false,armed=false,pending=false;unsigned done=0; const unsigned max_tx_;'),
        ('Trace t={},Flush f={}):read(r),write(w),now(n),pause(p),record(log),trace(t),flush(f){}',
         'Trace t={},Flush f={},unsigned max_tx=2):read(r),write(w),now(n),pause(p),record(log),trace(t),flush(f),max_tx_(max_tx){if(max_tx_<2||max_tx_>15)fail("ISAC_FINITE_TX_BUDGET_2_TO_15_REQUIRED");}'),
        ('pending||done>=2', 'pending||done>=max_tx_')]
    for old, new in replacements:
        if candidate.count(old) != 1:
            raise ValueError('P3 source transformation shape changed')
        candidate = candidate.replace(old, new)
    root.mkdir(parents=True, exist_ok=True)
    header = root/'p3_finite_candidate.hpp'
    header.write_text(candidate)
    (root/'CANDIDATE.patch').write_text(''.join(difflib.unified_diff(
        original.splitlines(True), candidate.splitlines(True), fromfile=str(GUARD_SOURCE), tofile=str(header))))
    return header


def build_session(root: Path) -> Path:
    root = root.resolve()
    if not root.is_relative_to((PROJECT/'results').resolve()):
        raise ValueError('build root must be inside subproject results')
    root.mkdir(parents=True, exist_ok=False)
    generate_guard(root)
    headers = ['udp_transport.h', 'cmd_manager.h', 'streamer.h', 'radio_control.h',
               'ldpc_configuration.h', 'defines.h']
    sources = ['udp_transport.cpp', 'cmd_manager.cpp', 'streamer.cpp', 'radio_control.cpp', 'ldpc_configuration.cpp']
    pins = []
    for directory, names in [('include', headers), ('lib', sources)]:
        (root/directory).mkdir()
        for name in names:
            origin = REPO/directory/name
            shutil.copyfile(origin, root/directory/name)
            pins.append(descriptor(origin))
    # Only the local build overlay gains an endpoint-injection overload. The
    # original constructor is unchanged; the candidate caller enforces literal
    # 127.0.0.1 before construction and chooses ephemeral local ports.
    header = root/'include/udp_transport.h'
    original = header.read_text()
    anchor = '        /** @brief UDP socket for transmitting and receiving data. */'
    if original.count(anchor) != 1:
        raise ValueError('UDP transport header injection shape changed')
    overload = '''        // Isolated loopback-only caller; separate ephemeral client / peer ports.
        udp_transport(const char* ip, int data_peer, int control_peer, int metadata_peer,
                      int data_timeout_us, int control_timeout_us)
          : data_socket(ip,0,data_peer,data_timeout_us),
            control_socket(ip,0,control_peer,control_timeout_us),
            metadata_socket(ip,0,metadata_peer,data_timeout_us) {}

'''
    header.write_text(original.replace(anchor, overload+anchor))
    (root/'UDP_ENDPOINT_OVERLAY.patch').write_text(''.join(difflib.unified_diff(
        original.splitlines(True), header.read_text().splitlines(True),
        fromfile=str(REPO/'include/udp_transport.h'), tofile=str(header))))
    main = PROJECT/'src/helix_isac/capture/native/session_main.cpp'
    compiled_main=root/'session_main.cpp'
    shutil.copyfile(main,compiled_main)
    binary = root/'isac_native_loopback'
    command = ['g++', '-std=c++17', '-O2', '-Wall', '-Wextra', '-Wno-parentheses',
               '-DBOOST_BIND_GLOBAL_PLACEHOLDERS', '-I', str(root/'include'), '-I', str(root),
               str(compiled_main), *[str(root/'lib'/name) for name in sources], '-lcrypto', '-pthread', '-o', str(binary)]
    result = subprocess.run(command, capture_output=True, text=True)
    (root/'build.stdout').write_text(result.stdout)
    (root/'build.stderr').write_text(result.stderr)
    receipt = dict(status='PASS' if result.returncode == 0 else 'FAIL',
        scope='ISOLATED_LOOPBACK_ONLY_NATIVE_BUILD_NOT_RF_QUALIFIED', command=command,
        original_library_inputs=pins, main=descriptor(main),compiled_main=descriptor(compiled_main),
        native_features=['CREDIT_WINDOW_V1','DYNAMIC_TX_JOBS_V1'],
        guard_source=descriptor(GUARD_SOURCE), guard_candidate=descriptor(root/'p3_finite_candidate.hpp'),
        endpoint_overlay=descriptor(header), hardware_accessed=False, rf_operations=0,
        binary=descriptor(binary) if binary.exists() else None)
    atomic_json(root/'BUILD_RECEIPT.json', receipt)
    if result.returncode:
        raise RuntimeError(result.stderr[-2000:])
    return binary
