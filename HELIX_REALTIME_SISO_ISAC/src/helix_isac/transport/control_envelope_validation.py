"""Owned fresh RTL envelope generation and native C dispatcher verification."""
import fcntl
from pathlib import Path
import re
import shutil
import subprocess
import sys
from ..storage import PROJECT, REPO, load, checked, descriptor, atomic_json
from ..checkpoint import source_identity
from ..processes import process_identity, publish_terminal
from ..runner import admit, requested_stop


def run(root, *, entry, started_ns, standby=False, synth=False):
    root=root.resolve()
    owner=admit(root,entry,started_ns=started_ns)
    if standby:
        owner.standby()
    commands,inputs,support=[],[],[]
    failure=binary=kernel=oracle=None
    stopped=False
    toolroot=Path('/home/lab609/Xilinx/Vivado/2022.2')
    gcc=Path(shutil.which('gcc')).resolve()
    python=Path(sys.executable).resolve()
    tools={gcc.name:descriptor(gcc),python.name:descriptor(python)}
    for name in (['vivado'] if synth else ['xvlog','xelab','xsim']):
        tools[name]=descriptor(toolroot/'bin'/name)
        support.append(descriptor(toolroot/'bin/unwrapped/lnx64.o'/name))
    support.append(descriptor(toolroot/'data/xsim/xsim.ini'))

    def execute(name,argv):
        owner.check_stop();owner.progress(name)
        for pin in [*tools.values(),*support,*inputs]:
            checked(pin)
        if kernel:
            checked(kernel)
        stage=root/name;stage.mkdir()
        atomic_json(stage/'COMMAND.json',dict(argv=argv,cwd=str(root/'work')))
        with (stage/'stdout').open('xb') as out,(stage/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                child=subprocess.Popen(argv,cwd=root/'work',stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(stage),
                            kind='HOST_CONTROL_ENVELOPE_CHECK',hardware_accessed=False)
                registry=PROJECT/f'state/runtime/PROCESS_HRE_{child.pid}_{owner.epoch}.json'
                atomic_json(stage/'PROCESS.json',record);atomic_json(registry,record)
            code=child.wait();publish_terminal(record,registry,returncode=code)
        row=dict(name=name,command=descriptor(stage/'COMMAND.json'),stdout=descriptor(stage/'stdout'),
            stderr=descriptor(stage/'stderr'),returncode=code,process=descriptor(stage/'PROCESS.json'),
            terminal=descriptor(stage/'PROCESS_TERMINAL.json'))
        commands.append(row)
        for pin in [*tools.values(),*support,*inputs]:
            checked(pin)
        if kernel:
            checked(kernel)
        output=(stage/'stdout').read_text(errors='replace')+'\n'+(stage/'stderr').read_text(errors='replace')
        if requested_stop(root,owner.epoch):
            raise InterruptedError('control envelope bounded stage stopped')
        if code or re.search(r'(^|\n)(ERROR:|Fatal:|Error:|ERROR\s)',output):
            raise RuntimeError(name+': '+str(code)+'\n'+output[-2200:])
        return output

    try:
        owner.archive(source_identity());(root/'work').mkdir()
        if synth:
            from .control_envelope_synthesis import prepare, analyze
            inputs.extend(prepare(root,owner.epoch))
            execute('synthesis',[str(toolroot/'bin/vivado'),'-mode','batch','-nolog','-nojournal',
                '-source',str(root/'synth.tcl')])
            analyze(root)
            oracle=descriptor(root/'CONTROL_ENVELOPE_SYNTH_QA.json')
            return
        for name in ['cc1','collect2','as','ld','libubsan.so']:
            flag='-print-file-name=' if name=='libubsan.so' else '-print-prog-name='
            path=subprocess.check_output([str(gcc),flag+name],text=True).strip()
            path=Path(shutil.which(path) if '/' not in path else path).resolve();support.append(descriptor(path))
        archive=root/'source_archive'
        rtl=archive/'src/helix_isac/transport/rtl/control_udp_envelope.sv'
        tb=archive/'tests/rtl/control_envelope_tb.sv'
        inputs.extend([descriptor(rtl),descriptor(tb)])
        execute('rtl_compile',[str(toolroot/'bin/xvlog'),'--sv',str(rtl),str(tb)])
        execute('elaborate',[str(toolroot/'bin/xelab'),'--debug','typical','--mt','2',
            'work.control_envelope_tb','--snapshot','control_envelope_sim'])
        kernel=descriptor(root/'work/xsim.dir/control_envelope_sim/xsimk')
        script=root/'simulate.tcl';script.write_text('run all\nquit\n');inputs.append(descriptor(script))
        output=execute('simulate',[str(toolroot/'bin/xsim'),'control_envelope_sim','--tclbatch',str(script)])
        labels=re.findall(r'^PASS (\w+)$',output,re.M)
        if len(labels)!=14 or 'RESULT PASS control_envelope_tb' not in output:
            raise ValueError('control envelope scenario denominator')
        native=archive/'src/helix_isac/transport/native'
        cfiles=[native/'register_rpc_service.c',native/'control_envelope.c']
        inputs.extend(descriptor(p) for p in [*cfiles,native/'register_rpc_service.h',native/'control_envelope.h'])
        library=root/'control_envelope.so'
        execute('c_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wconversion',
            '-fsanitize=undefined','-fno-sanitize-recover=all','-fPIC','-shared',*map(str,cfiles),'-o',str(library)])
        binary=descriptor(library)
        driver=archive/'tests/control_envelope_checks.py'
        wrapper=root/'CHECK.py';wrapper.write_text('import sys,runpy\n'+
            f'sys.path[:0]=[{str(archive/"src")!r},{str(archive/"tests")!r},{str(REPO)!r}]\n'+
            f'runpy.run_path({str(driver)!r},run_name="__main__")\n')
        inputs.extend([descriptor(driver),descriptor(wrapper)])
        execute('c_dispatch_checks',[str(python),str(wrapper),str(library),str(root)])
        oracle=descriptor(root/'CONTROL_ENVELOPE_QA.json')
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}'
        stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS')
        atomic_json(root/'CONTROL_ENVELOPE_RECEIPT.json',dict(schema='HELIX_CONTROL_ENVELOPE_RECEIPT_V1',status=status,
            failure=failure,source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            commands=commands,tools=tools,tool_support=support,compile_inputs=inputs,binary=binary,simulation_kernel=kernel,
            oracle=oracle,owned_processes_after=owner.others(),hardware_accessed=False,rf_operations=0,
            board_commands=0,deployment_operations=0,p3_dcp_opened=False,firmware_integrated=False,
            physical_peer_or_25ms_qualified=False,new_fft_or_mac_simulations=0,new_crc_evaluations=0,
            synthesis_only=synth))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:
        raise RuntimeError(failure)
