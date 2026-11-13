"""Managed new HRT1 TX route; completed RX/C/FFT experiments are not repeated."""
import fcntl
from pathlib import Path
import re,shutil,subprocess,sys
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def run(root,*,entry,started_ns,standby=False,synth=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    if standby:owner.standby()
    commands,inputs,support=[],[],[];failure=binary=kernel=oracle=None;stopped=False
    toolroot=Path('/home/lab609/Xilinx/Vivado/2022.2');gcc=Path(shutil.which('gcc')).resolve();python=Path(sys.executable).resolve()
    tools={gcc.name:descriptor(gcc),python.name:descriptor(python)}
    for name in (['vivado'] if synth else ['xvlog','xelab','xsim']):
        tools[name]=descriptor(toolroot/'bin'/name);support.append(descriptor(toolroot/'bin/unwrapped/lnx64.o'/name))
    support.append(descriptor(toolroot/'data/xsim/xsim.ini'))

    def execute(name,argv):
        owner.check_stop();owner.progress(name)
        for pin in [*tools.values(),*support,*inputs]:checked(pin)
        if binary:checked(binary)
        if kernel:checked(kernel)
        stage=root/name;stage.mkdir();atomic_json(stage/'COMMAND.json',dict(argv=argv,cwd=str(root/'work')))
        with (stage/'stdout').open('xb') as out,(stage/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                child=subprocess.Popen(argv,cwd=root/'work',stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(stage),kind='HOST_CONTROL_REPLY_CHECK',hardware_accessed=False)
                registry=PROJECT/f'state/runtime/PROCESS_HRT_{child.pid}_{owner.epoch}.json'
                atomic_json(stage/'PROCESS.json',record);atomic_json(registry,record)
            code=child.wait();publish_terminal(record,registry,returncode=code)
        row=dict(name=name,command=descriptor(stage/'COMMAND.json'),stdout=descriptor(stage/'stdout'),stderr=descriptor(stage/'stderr'),returncode=code,process=descriptor(stage/'PROCESS.json'),terminal=descriptor(stage/'PROCESS_TERMINAL.json'))
        commands.append(row)
        for pin in [*tools.values(),*support,*inputs]:checked(pin)
        if binary:checked(binary)
        if kernel:checked(kernel)
        output=(stage/'stdout').read_text(errors='replace')+'\n'+(stage/'stderr').read_text(errors='replace')
        if requested_stop(root,owner.epoch):raise InterruptedError('control reply bounded stage stop')
        if code or re.search(r'(^|\n)(ERROR:|Fatal:|Error:|ERROR\s)',output):raise RuntimeError(name+': '+str(code)+'\n'+output[-2200:])
        return output

    try:
        owner.archive(source_identity());(root/'work').mkdir()
        if synth:
            from .control_reply_synthesis import prepare_synthesis,analyze_synthesis
            inputs.extend(prepare_synthesis(root,owner.epoch))
            execute('synthesis',[str(toolroot/'bin/vivado'),'-mode','batch','-nolog','-nojournal','-source',str(root/'synth.tcl')])
            analyze_synthesis(root)
            oracle=descriptor(root/'CONTROL_REPLY_SYNTH_QA.json')
            return
        for name in ['cc1','collect2','as','ld','libubsan.so']:
            flag='-print-file-name=' if name=='libubsan.so' else '-print-prog-name='
            path=subprocess.check_output([str(gcc),flag+name],text=True).strip()
            support.append(descriptor(Path(shutil.which(path) if '/' not in path else path).resolve()))
        archive=root/'source_archive';native=archive/'src/helix_isac/transport/native';library=root/'control_reply.so'
        inputs.extend(descriptor(p) for p in [native/'control_reply.c',native/'control_reply.h',native/'control_envelope.h'])
        execute('c_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wconversion','-fsanitize=undefined','-fno-sanitize-recover=all','-fPIC','-shared',str(native/'control_reply.c'),'-o',str(library)])
        binary=descriptor(library)
        prefix='from pathlib import Path\nimport sys\n'+f'sys.path[:0]=[{str(archive/"src")!r},{str(archive/"tests")!r},{str(REPO)!r}]\nfrom helix_isac.transport.control_reply import prepare,analyze\n'
        prepare_script=root/'PREPARE.py';prepare_script.write_text(prefix+f'prepare(Path({str(root)!r}),Path({str(library)!r}),Path({str(PROJECT)!r}))\n')
        inputs.append(descriptor(prepare_script));execute('prepare_inputs',[str(python),str(prepare_script)])
        binding=load(root/'CONTROL_REPLY_INPUT.json')
        for pin in binding['stimulus']:checked(pin)
        from .udp_reference import archive_reference as udp_reference
        from .platform_reference import archive_reference as platform_reference
        udp=udp_reference(root)[:6];mac=platform_reference(root)
        rtl=archive/'src/helix_isac/transport/rtl'
        files=[*dict.fromkeys([*udp,*mac]),rtl/'control_reply_stream.sv',rtl/'control_legacy_arbiter.sv',
            rtl/'rxm1_mac_boundary.sv',root/'control_reply_eth_egress.sv',rtl/'control_reply_mac_candidate.sv',archive/'tests/rtl/control_reply_tb.sv']
        inputs.extend(descriptor(p) for p in files);inputs.extend(binding['stimulus'])
        execute('rtl_compile',[str(toolroot/'bin/xvlog'),'--sv','-i',str(root/'work'),*map(str,files)])
        execute('elaborate',[str(toolroot/'bin/xelab'),'--debug','typical','--mt','2','work.control_reply_tb','--snapshot','control_reply_sim'])
        kernel=descriptor(root/'work/xsim.dir/control_reply_sim/xsimk')
        script=root/'simulate.tcl';script.write_text('run all\nquit\n');inputs.append(descriptor(script))
        output=execute('simulate',[str(toolroot/'bin/xsim'),'control_reply_sim','--tclbatch',str(script)])
        if 'RESULT PASS control_reply_tb' not in output:raise ValueError('control reply simulation incomplete')
        analysis_script=root/'ANALYZE.py';analysis_script.write_text(prefix+f'analyze(Path({str(root)!r}))\n');inputs.append(descriptor(analysis_script))
        execute('analyze_wire_and_localhost',[str(python),str(analysis_script)])
        oracle=descriptor(root/'CONTROL_REPLY_QA.json')
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}'
        stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS')
        atomic_json(root/'CONTROL_REPLY_RECEIPT.json',dict(schema='HELIX_CONTROL_REPLY_RECEIPT_V1',status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            commands=commands,tools=tools,tool_support=support,compile_inputs=inputs,binary=binary,simulation_kernel=kernel,oracle=oracle,
            input_binding=descriptor(root/'CONTROL_REPLY_INPUT.json') if (root/'CONTROL_REPLY_INPUT.json').exists() else None,
            owned_processes_after=owner.others(),hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0,
            p3_dcp_opened=False,actual_firmware_or_dma_integrated=False,physical_peer_or_25ms_qualified=False,
            new_register_backend_calls=0,new_rx_capture_simulations=0,new_fft_simulations=0,new_cb_tb_crc_evaluations=0,synthesis_only=synth))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
