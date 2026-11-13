"""Managed actual Host/AXI FCG1 validation, distinct from full FFT simulations."""
from pathlib import Path
import fcntl
import os
import re
import subprocess
import sys
import time

from ..storage import PROJECT, REPO, atomic_json, atomic_bytes, descriptor, checked, load
from ..checkpoint import source_identity
from ..processes import process_identity, publish_terminal
from ..runner import admit, requested_stop


def run(root, *, entry, started_ns, converter, standby=False, full=False, vendor_fifos=None, ofdm_job=None):
    owner = admit(root, entry, started_ns=started_ns)
    if owner.others():
        raise RuntimeError('owned actors require review')
    if standby:
        owner.standby()
    owner.check_stop()
    commands, tool_pins, compile_inputs, libraries_pins = [], {}, [], []
    failure = None
    stopped = False
    oracle = kernel = binding = decode_qa = None
    toolroot = Path('/home/lab609/Xilinx/Vivado/2022.2')
    work = root / 'work'
    receipt_name = 'OFDM_HOST_RECEIPT.json' if ofdm_job else ('CONFIGURED_HOST_RECEIPT.json' if full else 'FCG1_HOST_RECEIPT.json')
    oracle_name = 'OFDM_HOST_QA.json' if ofdm_job else ('CONFIGURED_HOST_QA.json' if full else 'FCG1_CONTROL_QA.json')
    transport_name = 'OFDM_FILE_TRANSPORT.json' if ofdm_job else ('CONFIGURED_FILE_TRANSPORT.json' if full else 'FCG1_FILE_TRANSPORT.json')
    top = 'ofdm_host_tb' if ofdm_job else ('configured_host_tb' if full else 'fcg1_host_tb')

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
                environment = {'MATLAB_PREFDIR': str(root/'matlab_preferences')} if Path(argv[0]).name == 'matlab' else {}
                atomic_json(stage / 'COMMAND.json', dict(argv=argv, cwd=str(work), environment_override=environment))
                out, err = (stage / 'stdout').open('xb'), (stage / 'stderr').open('xb')
                try:
                    with (PROJECT / 'state/runtime/.operation.lock').open('a') as lock:
                        fcntl.flock(lock, fcntl.LOCK_EX)
                        if stopping():
                            raise InterruptedError('stop before FCG1 tool admission')
                        child = subprocess.Popen(argv, cwd=work, stdout=out, stderr=err, env=dict(os.environ, **environment))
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
                    if stop_at is None:
                        # A self-written cleanup marker must not later turn a
                        # child failure/deadline into an operator stop receipt.
                        stopped = requested and not bad and not expired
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
        if ofdm_job:
            if not full:
                raise ValueError('OFDM Host scope requires the full path')
            from .fft_numeric import prepare
            prepare(root, ofdm_job.resolve(strict=True))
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
        rtl = root / 'source_archive/src/helix_isac/transport/rtl'
        tb = root / 'source_archive/tests/rtl'
        files = [toolroot/'data/verilog/src/glbl.v', staged, rtl/'fft_config_guard.sv', rtl/'fft_config_bridge.sv',
            tb/'isq_register_bfm.sv', tb/'fcg1_host_tb.sv']
        hdl = [slave]
        if full:
            from .rx72_reference import archive_reference as archive_rx
            from .udp_reference import archive_reference as archive_udp
            from .platform_reference import archive_reference as archive_mac
            hdl = archive_rx(root, vendor_fifo=True)
            udp = archive_udp(root)
            mac = archive_mac(root)
            mac = [p for p in mac if p.name not in {x.name for x in udp[:6]}]
            fifo_pin = descriptor(vendor_fifos.resolve(strict=True))
            fifo = load(checked(fifo_pin))
            if fifo['status'] != 'PASS' or not fifo['generation_root_guard'] or not fifo['import_ip_used']:
                raise ValueError('guarded vendor FIFO receipt required')
            staged_fifos = []
            for pin in fifo['simulation_sources']:
                original = checked(pin)
                target = root/'vendor_fifo_archive'/original.name
                atomic_bytes(target, original.read_bytes())
                staged_fifos.append(target)
            if len(staged_fifos) != 2:
                raise ValueError('two pinned FIFO wrappers required')
            names = ['rxm1_producer.sv', 'rxm1_datagram_cdc.sv', 'rxs1_capture_fence.sv', 'rxs1_status_port.sv',
                'rxs1_session_candidate.sv', 'rxs1_register_frontend.sv', 'rxs1_register_candidate.sv',
                'rx72_grid_tap.sv', 'rxm1_eth_egress.sv', 'fft_config_guard.sv', 'fft_config_bridge.sv',
                'rxm1_mac_boundary.sv', 'rxr1_mac_path_candidate.sv', 'rx72_mac_path_candidate.sv', 'rx72_configured_mac_candidate.sv']
            files = [toolroot/'data/verilog/src/glbl.v', staged, *staged_fifos, *udp[:6], *mac,
                *[rtl/name for name in names], *[tb/name for name in ['isq_register_bfm.sv', 'configured_mac_fixture.sv', top+'.sv']]]
            binding.update(full_reference=descriptor(root/'REFERENCE_BINDING.json'),
                udp_reference=descriptor(root/'UDP_REFERENCE_BINDING.json'), mac_reference=descriptor(root/'PLATFORM_REFERENCE_BINDING.json'),
                fifo_receipt=fifo_pin, fifo_originals=fifo['simulation_sources'], fifo_archives=[descriptor(p) for p in staged_fifos])
            atomic_json(root/'FCG1_REFERENCE_BINDING.json', binding)
        compile_inputs.extend(descriptor(p) for p in hdl)
        group([('vhdl_compile', [str(toolroot/'bin/xvhdl'), '--2008', *map(str, hdl)], None)])
        compile_inputs.extend(descriptor(p) for p in files)
        group([('sv_compile', [str(toolroot/'bin/xvlog'), '--sv', *map(str, files)], None)])
        group([('elaborate', [str(toolroot/'bin/xelab'), '--relax', '--debug', 'typical', '--mt', '2',
            *[item for lib in libraries for item in ['-L', lib]], '-L', 'unisims_ver',
            'work.'+top, 'work.glbl', '--snapshot', 'fcg1_host_sim'], None)])
        kernel = descriptor(work / 'xsim.dir/fcg1_host_sim/xsimk')
        script = root / 'bridge.tcl'
        atomic_bytes(script, (f'set deadline [expr {{[clock milliseconds]+{300000 if full else 60000}}}]\nfor {{set n 0}} {{$n < {20000 if full else 50000}}} {{incr n}} {{\n'
            f' if {{[file exists {{{work}/BRIDGE_EXIT}}] || [file exists {{{root}/STOP_REQUEST.json}}]}} {{puts "BRIDGE_EXIT_OBSERVED";break}}\n'
            ' if {[clock milliseconds]>=$deadline} {puts "BRIDGE_WALL_DEADLINE";break}\n'
            f' run {5 if full else 1} us\n if {{[get_value /{top}/failed] == 1}} {{break}}\n after 1\n}}\nquit\n').encode())
        worker = root / ('source_archive/scripts/ofdm-control-worker' if ofdm_job else ('source_archive/scripts/configured-control-worker' if full else 'source_archive/scripts/fcg1-control-worker'))
        group([('bridge_simulate', [str(toolroot/'bin/xsim'), 'fcg1_host_sim', '--tclbatch', str(script)], kernel),
               ('host_control', [str(runtime), str(worker), str(root)], None)], timeout=310 if full else 70)
        oracle = load(root / oracle_name)
        denominator_bad = (oracle['counts']['reference_beats'] != 12180 if ofdm_job else
                           (len(oracle['windows']) != 2 if full else len(oracle['cases']) != 4))
        if oracle['status'] != 'PASS' or denominator_bad:
            raise ValueError('actual Host scenario denominator')
        for pin in compile_inputs:
            checked(pin)
        if ofdm_job:
            from .ofdm_decode import prepare as prepare_decode, analyze as analyze_decode
            from scripts.helix_host.common import MATLAB
            job = prepare_decode(root)
            (root/'matlab_preferences').mkdir()
            tool_pins['matlab'] = dict(launcher=descriptor(Path(MATLAB)),
                binary=descriptor(Path(MATLAB).parent/'glnxa64/MATLAB'))
            quote = lambda p:str(p).replace("'", "''")
            group([('canonical_decode', [MATLAB, '-batch',
                f"addpath('{quote(REPO/'matlab')}');helix_host_backend('{quote(job)}');"], None)], timeout=180)
            decode_qa = analyze_decode(root)
    except BaseException as error:
        failure = f'{type(error).__name__}: {error}'
    finally:
        atomic_json(root / receipt_name, dict(schema='HELIX_OFDM_HOST_RECEIPT_V1' if ofdm_job else ('HELIX_CONFIGURED_HOST_RECEIPT_V1' if full else 'HELIX_FCG1_HOST_RECEIPT_V1'),
            status='STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS'), failure=failure,
            scope=('actual Host configuration/RXR1/full reference FFT/serializer/owner/original MAC and same-wire localhost reception' if full else 'actual Host callbacks through file fixture/AXI converter/FCG1/original VHDL register slave; no FFT data'),
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            reference_binding=descriptor(root/'FCG1_REFERENCE_BINDING.json') if binding else None,
            commands=commands, compile_inputs=compile_inputs, vendor_library_pins=libraries_pins, tools=tool_pins,
            simulation_kernel=kernel, oracle=descriptor(root/oracle_name) if oracle else None,
            decode_qa=descriptor(root/'OFDM_DECODE_QA.json') if decode_qa else None,
            numeric_input=descriptor(root/'NUMERIC_INPUT_BINDING.json') if ofdm_job and (root/'NUMERIC_INPUT_BINDING.json').exists() else None,
            file_transport=descriptor(root/transport_name) if (root/transport_name).exists() else None,
            owned_processes_after=owner.others(), hardware_accessed=False, rf_operations=0, deployment_operations=0,
            board_commands=0, p3_dcp_opened=False, new_ip_generated=False, full_reference_fft_included=full,
            same_run_host_full_fft_rxr1_mac_control=full and oracle is not None,
            source_input_beats=oracle['counts']['input_beats'] if full and oracle else (None if full else 0), crc_evaluated=decode_qa is not None, production_25ms_transport_qualified=False,
            physical_register_map_assigned=False, physical_transport_qualified=False, full_cdc_qualified=False,
            routed_timing_qualified=False, rf_time_qualified=False, phase_coherence_qualified=False,
            native_binary_changed=False, native_limits_relaxed=False))
        owner.finish('STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS'), failure)
        from ..cli import save_current
        save_current('ACTIVE' if not owner.others() else 'INTERRUPTED_OR_UNKNOWN')
    if failure and not stopped:
        raise RuntimeError(failure)
    print(root / receipt_name)
