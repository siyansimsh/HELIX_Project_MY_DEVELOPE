"""Managed numeric component probe: original FFT/core/wrapper, no board or RF."""
from pathlib import Path
import fcntl
import re
import subprocess

from ..storage import PROJECT, atomic_json, atomic_bytes, descriptor, checked, load
from ..checkpoint import source_identity
from ..processes import process_identity, publish_terminal
from ..runner import admit, requested_stop


def run(root, *, entry, started_ns, encoded_job, vendor_fifos, standby=False):
    owner = admit(root, entry, started_ns=started_ns)
    if owner.others():
        raise RuntimeError('owned actors require review')
    if standby:
        owner.standby()
    owner.check_stop()
    commands, tool_pins, compile_inputs, libraries = [], {}, [], []
    failure = None
    stopped = False
    numeric = reference = fifo_pin = kernel = None
    toolroot = Path('/home/lab609/Xilinx/Vivado/2022.2')
    work = root/'work'

    def execute(name, argv, simulation_kernel=None):
        nonlocal stopped
        if requested_stop(root, owner.epoch):
            stopped = True
            raise InterruptedError('numeric probe stop before tool')
        owner.progress(name)
        tool = tool_pins[Path(argv[0]).name]
        for pin in [*tool.values(), *libraries]:
            checked(pin)
        if simulation_kernel:
            checked(simulation_kernel)
        stage = root/name
        stage.mkdir()
        atomic_json(stage/'COMMAND.json', dict(argv=argv, cwd=str(work)))
        with (stage/'stdout').open('xb') as out, (stage/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                if requested_stop(root, owner.epoch):
                    stopped = True
                    raise InterruptedError('numeric probe stop before Popen')
                child = subprocess.Popen(argv, cwd=work, stdout=out, stderr=err)
                record = dict(pid=child.pid, process_identity=process_identity(child.pid), root=str(stage),
                              kind='HOST_FFT_NUMERIC_PROBE', hardware_accessed=False)
                registry = PROJECT/f'state/runtime/PROCESS_FFTNUM_{child.pid}_{owner.epoch}.json'
                atomic_json(stage/'PROCESS.json', record)
                atomic_json(registry, record)
            code = child.wait()
            publish_terminal(record, registry, returncode=code)
        row = dict(name=name, command=descriptor(stage/'COMMAND.json'), stdout=descriptor(stage/'stdout'),
            stderr=descriptor(stage/'stderr'), returncode=code, process=descriptor(stage/'PROCESS.json'),
            terminal=descriptor(stage/'PROCESS_TERMINAL.json'), tool=tool, simulation_kernel=simulation_kernel)
        commands.append(row)
        output = checked(row['stdout']).read_text(errors='replace')+'\n'+checked(row['stderr']).read_text(errors='replace')
        for pin in [*tool.values(), *libraries]:
            checked(pin)
        if simulation_kernel:
            checked(simulation_kernel)
        if code or re.search(r'(^|\n)(ERROR:|Fatal:|Error:|ERROR\s)', output):
            errors = re.findall(r'^(?:ERROR:|Fatal:|Error:|ERROR\s).*$', output, re.M)
            raise RuntimeError(name+': '+'\n'.join(errors[:8])+'\n'+output[-1000:])
        if requested_stop(root, owner.epoch):
            stopped = True
            raise InterruptedError('numeric probe cooperative stop')
        return output

    try:
        owner.archive(source_identity())
        work.mkdir()
        from .fft_numeric import prepare, analyze
        prepare(root, encoded_job.resolve(strict=True))
        from .rx72_reference import archive_reference
        hdl = archive_reference(root, vendor_fifo=True)
        reference = descriptor(root/'REFERENCE_BINDING.json')
        fifo_pin = descriptor(vendor_fifos.resolve(strict=True))
        fifo = load(checked(fifo_pin))
        if fifo['status'] != 'PASS' or not fifo['generation_root_guard'] or not fifo['import_ip_used']:
            raise ValueError('guarded vendor FIFO receipt required')
        wrappers = []
        for pin in fifo['simulation_sources']:
            origin = checked(pin)
            target = root/'vendor_fifo_archive'/origin.name
            atomic_bytes(target, origin.read_bytes())
            wrappers.append(target)
        if len(wrappers) != 2:
            raise ValueError('two vendor FIFO wrappers required')
        atomic_json(root/'FIFO_BINDING.json', dict(receipt=fifo_pin, originals=fifo['simulation_sources'],
            archives=[descriptor(p) for p in wrappers]))
        folder = toolroot/'data/xsim/ip/fifo_generator_v13_2_7'
        libraries.extend(descriptor(p) for p in sorted(folder.rglob('*')) if p.is_file())
        libraries.append(descriptor(toolroot/'data/xsim/xsim.ini'))
        for name in ['xvhdl', 'xvlog', 'xelab', 'xsim']:
            tool_pins[name] = dict(launcher=descriptor(toolroot/'bin'/name), binary=descriptor(toolroot/'bin/unwrapped/lnx64.o'/name))
        compile_inputs.extend(descriptor(p) for p in hdl)
        execute('vhdl_compile', [str(toolroot/'bin/xvhdl'), '--2008', *map(str, hdl)])
        files = [toolroot/'data/verilog/src/glbl.v', *wrappers,
            root/'source_archive/tests/rtl/isq_register_bfm.sv', root/'source_archive/tests/rtl/fft_numeric_tb.sv']
        compile_inputs.extend(descriptor(p) for p in files)
        execute('sv_compile', [str(toolroot/'bin/xvlog'), '--sv', *map(str, files)])
        execute('elaborate', [str(toolroot/'bin/xelab'), '--relax', '--debug', 'typical', '--mt', '2',
            '-L', 'fifo_generator_v13_2_7', 'work.fft_numeric_tb', 'work.glbl', '--snapshot', 'fft_numeric_sim'])
        kernel = descriptor(work/'xsim.dir/fft_numeric_sim/xsimk')
        script = root/'simulate.tcl'
        atomic_bytes(script, ('for {set n 0} {$n < 80} {incr n} {\n'
            f' if {{[file exists {{{root}/STOP_REQUEST.json}}]}} {{puts "STOPPED_BY_REQUEST";break}}\n'
            f' if {{[file exists {{{PROJECT}/state/runtime/STOP_ALL.json}}]}} {{set f [open {{{PROJECT}/state/runtime/STOP_ALL.json}} r];set data [read $f];close $f; if {{[regexp {{requested_host_monotonic_ns[^0-9]*([0-9]+)}} $data -> ns] && $ns >= {owner.epoch}}} {{puts "STOPPED_BY_REQUEST";break}}}}\n'
            ' run 20 us\n if {[get_value /fft_numeric_tb/done] == 1 || [get_value /fft_numeric_tb/failed] == 1} {break}\n}\nquit\n').encode())
        output = execute('simulate', [str(toolroot/'bin/xsim'), 'fft_numeric_sim', '--tclbatch', str(script)], kernel)
        if 'RESULT PASS fft_numeric_tb_denominators' not in output:
            raise ValueError('numeric simulation did not complete all declared denominators')
        for pin in compile_inputs:
            checked(pin)
        numeric = analyze(root)
    except BaseException as error:
        failure = f'{type(error).__name__}: {error}'
    finally:
        status = 'STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'COMPLETED_NUMERICAL_PROBE')
        atomic_json(root/'FFT_NUMERIC_RECEIPT.json', dict(schema='HELIX_FFT_NUMERIC_RECEIPT_V1', status=status,
            failure=failure, numerical_status=numeric['status'] if numeric else 'UNAVAILABLE',
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            input_binding=descriptor(root/'NUMERIC_INPUT_BINDING.json') if (root/'NUMERIC_INPUT_BINDING.json').exists() else None,
            reference_binding=reference, fifo_binding=descriptor(root/'FIFO_BINDING.json') if fifo_pin else None,
            compile_inputs=compile_inputs, commands=commands, tools=tool_pins, vendor_library_pins=libraries,
            simulation_kernel=kernel, oracle=descriptor(root/'FFT_NUMERIC_QA.json') if numeric else None,
            scope='ideal OFDM from archived canonical grid, standalone original FFT core and original wrapper; stage probes only',
            datapath_rtl_modified=False, original_tx_rtl_simulated=False, new_ip_generated=False,
            p3_dcp_opened=False, cb_tb_crc_evaluated=False, hardware_accessed=False, rf_operations=0,
            deployment_operations=0, board_commands=0, physical_transport_qualified=False,
            full_cdc_qualified=False, routed_timing_qualified=False, rf_time_qualified=False,
            owned_processes_after=owner.others()))
        owner.finish('STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS'), failure)
        from ..cli import save_current
        save_current('ACTIVE' if not owner.others() else 'INTERRUPTED_OR_UNKNOWN')
    if failure and not stopped:
        raise RuntimeError(failure)
    print(root/'FFT_NUMERIC_RECEIPT.json')
