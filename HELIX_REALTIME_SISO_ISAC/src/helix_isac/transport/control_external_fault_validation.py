"""Owned C-only qualification; saved mailbox responses, no Vivado or device I/O."""
import fcntl
from pathlib import Path
import shutil
import subprocess
import sys
import time
from ..storage import PROJECT,atomic_json,atomic_bytes,descriptor,checked,load
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def run(root,*,entry,started_ns,standby=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    if standby:owner.standby()
    commands=[];inputs=[];support=[];failure=None;stopped=False;binary=None;oracle=None
    gcc=Path(shutil.which('gcc')).resolve();python=Path(sys.executable).resolve()
    tools=[descriptor(gcc),descriptor(python)]

    def command(name,argv):
        nonlocal stopped
        owner.check_stop();owner.progress(name)
        for pin in tools+support+inputs:checked(pin)
        if binary:checked(binary)
        stage=root/name;stage.mkdir();atomic_json(stage/'COMMAND.json',dict(argv=argv,cwd=str(root)))
        with (stage/'stdout').open('xb') as out,(stage/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                child=subprocess.Popen(argv,cwd=root,stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(stage),
                            kind='HOST_EXTERNAL_FAULT_C',hardware_accessed=False)
                registry=PROJECT/f'state/runtime/PROCESS_HCF_{child.pid}_{owner.epoch}.json'
                atomic_json(stage/'PROCESS.json',record);atomic_json(registry,record)
            deadline=time.monotonic()+120;stop_time=None;timeout=False
            try:
                while child.poll() is None:
                    if requested_stop(root,owner.epoch) or time.monotonic()>=deadline:
                        if stop_time is None:
                            timeout=time.monotonic()>=deadline;stopped=not timeout
                            stop_time=time.monotonic();child.terminate()
                        if time.monotonic()-stop_time>3:child.kill()
                    time.sleep(.02)
            finally:
                if child.poll() is None:child.terminate()
                code=child.wait();publish_terminal(record,registry,returncode=code)
                commands.append(dict(name=name,command=descriptor(stage/'COMMAND.json'),stdout=descriptor(stage/'stdout'),
                    stderr=descriptor(stage/'stderr'),process=descriptor(stage/'PROCESS.json'),
                    terminal=descriptor(stage/'PROCESS_TERMINAL.json'),returncode=code))
        for pin in tools+support+inputs:checked(pin)
        if binary:checked(binary)
        if stopped:raise InterruptedError('operator stop')
        if timeout:raise TimeoutError(name)
        if code:raise RuntimeError(name+': '+(stage/'stderr').read_text(errors='replace')[-2400:])

    try:
        sources=source_identity();owner.archive(sources);archive=root/'source_archive'
        native=archive/'src/helix_isac/transport/native'
        names=['axi_completion','axi_mailbox_backend','register_rpc_service','control_envelope','control_reply','control_transaction_fault']
        files=[native/(name+'.c') for name in names]
        inputs.extend(descriptor(p)for p in [*files,*[native/(name+'.h')for name in names],
                                          native/'control_transaction.c',native/'control_transaction.h'])
        for name in ['cc1','collect2','as','ld','libubsan.so']:
            flag='-print-file-name=' if name=='libubsan.so' else '-print-prog-name='
            path=subprocess.check_output([str(gcc),flag+name],text=True).strip()
            support.append(descriptor(Path(shutil.which(path)if '/'not in path else path).resolve()))
        saved=PROJECT/'results/control_transaction_001/CONTROL_TRANSACTION_NATIVE_QA.json'
        saved_receipt=PROJECT/'results/control_transaction_001/CONTROL_TRANSACTION_RECEIPT.json'
        saved_pin=descriptor(saved);inputs.extend([saved_pin,descriptor(saved_receipt)])
        q=load(saved);transaction=next(r for r in q['transactions']if r['case']==3)
        for key in ['envelope','packed']:inputs.append(transaction[key]);checked(transaction[key])
        for row in next(b for b in q['bridges']if b['case']==3)['requests']:
            for key in ['request','reply']:inputs.append(row[key]);checked(row[key])
        atomic_json(root/'INPUT.json',dict(schema='HELIX_EXTERNAL_FAULT_INPUT_V1',saved_native_qa=saved_pin,
            saved_receipt=descriptor(saved_receipt),saved_case=3,saved_transaction=transaction,
            scope='new C fault API; exact old RTL callback response tape, no new RTL/target/network requests',
            actual_router_fault_delivery_bound=False,hardware_accessed=False))
        inputs.append(descriptor(root/'INPUT.json'))
        library=root/'control_transaction_fault.so'
        command('compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wconversion',
            '-fsanitize=undefined','-fno-sanitize-recover=all','-fPIC','-shared',*map(str,files),'-o',str(library)])
        binary=descriptor(library)
        driver=archive/'tests/control_external_fault_checks.py';wrapper=root/'CHECK.py'
        atomic_bytes(wrapper,('import sys,runpy\n'+f'sys.path[:0]=[{str(archive/"src")!r}]\n'+
                     f'runpy.run_path({str(driver)!r},run_name="__main__")\n').encode())
        inputs.extend([descriptor(driver),descriptor(wrapper)])
        command('check',[str(python),str(wrapper),str(library),str(root)])
        oracle=descriptor(root/'EXTERNAL_FAULT_QA.json')
        assert source_identity()==sources
        assert load(checked(oracle))['new_c_actor_instances']==79
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}'
        stopped=stopped or (isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch))
    finally:
        status='STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS')
        atomic_json(root/'EXTERNAL_FAULT_RECEIPT.json',dict(schema='HELIX_EXTERNAL_FAULT_RECEIPT_V1',status=status,
            failure=failure,source_archive=descriptor(root/'SOURCE_ARCHIVE.json')if(root/'SOURCE_ARCHIVE.json').exists()else None,
            commands=commands,tools=tools,tool_support=support,compile_inputs=inputs,binary=binary,oracle=oracle,
            input=descriptor(root/'INPUT.json')if(root/'INPUT.json').exists()else None,owned_processes_after=owner.others(),
            saved_mailbox_replay_only=True,new_rtl_runs=0,new_target_writes=0,hardware_accessed=False,rf_operations=0,
            p3_dcp_opened=False,actual_firmware_or_dma_integrated=False,actual_router_fault_delivery_bound=False))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
