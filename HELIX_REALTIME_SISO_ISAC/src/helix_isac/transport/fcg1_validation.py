"""Managed actual Host/AXI FCG1 validation, distinct from full FFT simulations."""
from pathlib import Path
import fcntl
import re
import subprocess
import sys
import time

from ..storage import PROJECT, REPO, atomic_json, atomic_bytes, descriptor, checked, load
from ..checkpoint import source_identity
from ..processes import process_identity, publish_terminal
from ..runner import admit, requested_stop


def run(root, *, entry, started_ns, converter, standby=False):
    owner = admit(root, entry, started_ns=started_ns)
    if owner.others():
        raise RuntimeError('owned actors require review')
    if standby:
        owner.standby()
    owner.check_stop()
    commands, tool_pins, compile_inputs, libraries_pins = [], {}, [], []
    failure = None
    stopped = False
    oracle = kernel = binding = None
    toolroot = Path('/home/lab609/Xilinx/Vivado/2022.2')
    work = root / 'work'

    def stopping():
        return requested_stop(root, owner.epoch)

    def group(stages, timeout=60):
        nonlocal stopped
        handles = []
        try:
            for name, argv, simulation_kernel in stages:
                owner.progress(name)
                tool = tool_pins[Path(argv[0]).name]
                for pin in [*tool.values(), *libraries_pins]:
                    checked(pin)
                if simulation_kernel:
                    checked(simulation_kernel)
                stage = root / name
                stage.mkdir()
                atomic_json(stage / 'COMMAND.json', dict(argv=argv, cwd=str(work)))
                out, err = (stage / 'stdout').open('xb'), (stage / 'stderr').open('xb')
                try:
                    with (PROJECT / 'state/runtime/.operation.lock').open('a') as lock:
                        fcntl.flock(lock, fcntl.LOCK_EX)
                        if stopping():
                            raise InterruptedError('stop before FCG1 tool admission')
                        child = subprocess.Popen(argv, cwd=work, stdout=out, stderr=err)
                        record = dict(pid=child.pid, process_identity=process_identity(child.pid),
                            root=str(stage), kind='HOST_FCG1_CONTROL_VALIDATION', hardware_accessed=False)
                        registry = PROJECT / f'state/runtime/PROCESS_FCG1_{child.pid}_{owner.epoch}.json'
                        atomic_json(stage / 'PROCESS.json', record)
                        atomic_json(registry, record)
                except BaseException:
                    out.close()
                    err.close()
                    raise
                handles.append((child, record, registry, stage, tool, simulation_kernel, out, err))
            deadline = time.monotonic() + timeout
            stop_at = None
            while any(row[0].poll() is None for row in handles):
                requested = stopping()
                expired = time.monotonic() >= deadline
                bad = any(row[0].poll() not in [None, 0] for row in handles)
                if requested or expired or bad:
                    stopped = stopped or requested
                    if stop_at is None:
                        stop_at = time.monotonic()
                        atomic_bytes(work / 'BRIDGE_EXIT', b'stop\n')
                        atomic_json(root / 'STOP_REQUEST.json', dict(reason='operator' if requested else 'deadline_or_child_failure'))
                    if time.monotonic() - stop_at > 5:
                        for child, *_ in handles:
                            if child.poll() is None:
                                child.terminate()
                    if time.monotonic() - stop_at > 8:
                        for child, *_ in handles:
                            if child.poll() is None:
                                child.kill()
                time.sleep(.02)
        finally:
            for child, record, registry, stage, tool, simulation_kernel, out, err in handles:
                if child.poll() is None:
                    child.terminate()
                code = child.wait()
                out.close()
                err.close()
                publish_terminal(record, registry, returncode=code)
                commands.append(dict(name=stage.name, command=descriptor(stage/'COMMAND.json'),
                    stdout=descriptor(stage/'stdout'), stderr=descriptor(stage/'stderr'), returncode=code,
                    process=descriptor(stage/'PROCESS.json'), terminal=descriptor(stage/'PROCESS_TERMINAL.json'),
                    tool=tool, simulation_kernel=simulation_kernel))
        if stopped:
            raise InterruptedError('FCG1 control validation stopped')
        for row in commands[-len(handles):]:
            output = checked(row['stdout']).read_text(errors='replace') + '\n' + checked(row['stderr']).read_text(errors='replace')
            if row['returncode'] or re.search(r'(^|\n)(ERROR:|Fatal:|Error:|ERROR\s)', output):
                errors = re.findall(r'^(?:ERROR:|Fatal:|Error:|ERROR\s).*$', output, re.M)
                raise RuntimeError(row['name'] + ' failed: ' + '\n'.join(errors[:6]) + '\n' + output[-1000:])
            for pin in [*row['tool'].values(), *libraries_pins]:
                checked(pin)
            if row['simulation_kernel']:
                checked(row['simulation_kernel'])

    try:
        owner.archive(source_identity())
        work.mkdir()
        for name in ['xvhdl', 'xvlog', 'xelab', 'xsim']:
            tool_pins[name] = dict(launcher=descriptor(toolroot/'bin'/name),
                binary=descriptor(toolroot/'bin/unwrapped/lnx64.o'/name))
        runtime = Path(sys.executable).resolve()
        tool_pins[runtime.name] = dict(binary=descriptor(runtime))
        cc_pin = descriptor(converter.resolve(strict=True))
        cc = load(checked(cc_pin))
        if cc['status'] != 'PASS' or not cc['generation_root_guard'] or len(cc['simulation_sources']) != 1:
            raise ValueError('guarded converter receipt required')
        original = checked(cc['simulation_sources'][0])
        staged = root / 'converter_archive' / original.name
        atomic_bytes(staged, original.read_bytes())
        from .rx72_reference import REFERENCE_INPUTS
        name = 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/OFDM_DEMOD_AXI_LITE.vhd'
        source = REPO / name
        pin = descriptor(source)
        if pin['sha256'] != REFERENCE_INPUTS[name]:
            raise ValueError('original VHDL register slave identity changed')
        slave = root / 'reference_archive' / name
        atomic_bytes(slave, source.read_bytes())
        binding = dict(converter_receipt=cc_pin, converter_original=cc['simulation_sources'][0],
            converter_archive=descriptor(staged), parameters=cc['parameters'], slave_original=pin, slave_archive=descriptor(slave))
        checked(cc['parameters'])
        atomic_json(root / 'FCG1_REFERENCE_BINDING.json', binding)
        libraries = ['fifo_generator_v13_2_7', 'axi_clock_converter_v2_1_26', 'axi_register_slice_v2_1_27',
            'axi_infrastructure_v1_1_0', 'generic_baseblocks_v2_1_0', 'xpm']
        for library in libraries:
            folder = toolroot / 'data/xsim/ip' / library
            if not folder.is_dir():
                raise ValueError('missing vendor library: ' + library)
            libraries_pins.extend(descriptor(p) for p in sorted(folder.rglob('*')) if p.is_file())
        libraries_pins.append(descriptor(toolroot / 'data/xsim/xsim.ini'))
        compile_inputs.append(descriptor(slave))
        group([('vhdl_compile', [str(toolroot/'bin/xvhdl'), '--2008', str(slave)], None)])
        rtl = root / 'source_archive/src/helix_isac/transport/rtl'
        tb = root / 'source_archive/tests/rtl'
        files = [toolroot/'data/verilog/src/glbl.v', staged, rtl/'fft_config_guard.sv', rtl/'fft_config_bridge.sv',
            tb/'isq_register_bfm.sv', tb/'fcg1_host_tb.sv']
        compile_inputs.extend(descriptor(p) for p in files)
        group([('sv_compile', [str(toolroot/'bin/xvlog'), '--sv', *map(str, files)], None)])
        group([('elaborate', [str(toolroot/'bin/xelab'), '--relax', '--debug', 'typical', '--mt', '2',
            *[item for lib in libraries for item in ['-L', lib]], '-L', 'unisims_ver',
            'work.fcg1_host_tb', 'work.glbl', '--snapshot', 'fcg1_host_sim'], None)])
        kernel = descriptor(work / 'xsim.dir/fcg1_host_sim/xsimk')
        script = root / 'bridge.tcl'
        atomic_bytes(script, ('set deadline [expr {[clock milliseconds]+60000}]\nfor {set n 0} {$n < 50000} {incr n} {\n'
            f' if {{[file exists {{{work}/BRIDGE_EXIT}}] || [file exists {{{root}/STOP_REQUEST.json}}]}} {{puts "BRIDGE_EXIT_OBSERVED";break}}\n'
            ' if {[clock milliseconds]>=$deadline} {puts "BRIDGE_WALL_DEADLINE";break}\n'
            ' run 1 us\n if {[get_value /fcg1_host_tb/failed] == 1} {break}\n after 1\n}\nquit\n').encode())
        worker = root / 'source_archive/scripts/fcg1-control-worker'
        group([('bridge_simulate', [str(toolroot/'bin/xsim'), 'fcg1_host_sim', '--tclbatch', str(script)], kernel),
               ('host_control', [str(runtime), str(worker), str(root)], None)], timeout=70)
        oracle = load(root / 'FCG1_CONTROL_QA.json')
        if oracle['status'] != 'PASS' or len(oracle['cases']) != 4:
            raise ValueError('four actual FCG1 Host cases required')
        for pin in compile_inputs:
            checked(pin)
    except BaseException as error:
        failure = f'{type(error).__name__}: {error}'
    finally:
        atomic_json(root / 'FCG1_HOST_RECEIPT.json', dict(schema='HELIX_FCG1_HOST_RECEIPT_V1',
            status='STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS'), failure=failure,
            scope='actual Host callbacks through file fixture/AXI converter/FCG1/original VHDL register slave; no FFT data',
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            reference_binding=descriptor(root/'FCG1_REFERENCE_BINDING.json') if binding else None,
            commands=commands, compile_inputs=compile_inputs, vendor_library_pins=libraries_pins, tools=tool_pins,
            simulation_kernel=kernel, oracle=descriptor(root/'FCG1_CONTROL_QA.json') if oracle else None,
            file_transport=descriptor(root/'FCG1_FILE_TRANSPORT.json') if (root/'FCG1_FILE_TRANSPORT.json').exists() else None,
            owned_processes_after=owner.others(), hardware_accessed=False, rf_operations=0, deployment_operations=0,
            board_commands=0, p3_dcp_opened=False, new_ip_generated=False, full_reference_fft_included=False,
            source_input_beats=0, crc_evaluated=False, production_25ms_transport_qualified=False,
            physical_register_map_assigned=False, physical_transport_qualified=False, full_cdc_qualified=False,
            routed_timing_qualified=False, rf_time_qualified=False, phase_coherence_qualified=False,
            native_binary_changed=False, native_limits_relaxed=False))
        owner.finish('STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS'), failure)
        from ..cli import save_current
        save_current('ACTIVE' if not owner.others() else 'INTERRUPTED_OR_UNKNOWN')
    if failure and not stopped:
        raise RuntimeError(failure)
    print(root / 'FCG1_HOST_RECEIPT.json')
