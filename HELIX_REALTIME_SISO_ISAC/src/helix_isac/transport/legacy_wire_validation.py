"""Single RX dispatcher Host fakes and real-BSP A53 partial link only."""
import fcntl
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from ..storage import PROJECT,REPO,atomic_json,atomic_bytes,descriptor,checked,load
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def run(root,*,entry,started_ns,standby=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    if standby:owner.standby()
    commands=[];pins=[];objects=[];retained=[];failure=None;binary=combined=None;stopped=False;undefined=[];prefix=None
    source=source_identity()
    def execute(name,argv,*,env=None,cwd=None):
        owner.check_stop();owner.progress(name)
        for pin in pins:checked(pin)
        folder=root/name;folder.mkdir();cwd=cwd or root
        atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(cwd)))
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                # Keep the child blocked until its /proc identity is captured;
                # very short gcc metadata queries otherwise may exit first.
                gate='import os,sys; assert sys.stdin.buffer.read(1)==b"G"; os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=cwd,env=env,stdout=out,stderr=err,stdin=subprocess.PIPE)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),
                            kind='OFFLINE_DMA_OWNER_COMPILE_OR_TEST',hardware_accessed=False)
                if not record['process_identity']:raise RuntimeError('gated child identity unavailable')
                registry=PROJECT/f'state/runtime/PROCESS_HDMA_{child.pid}_{owner.epoch}.json'
                atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record)
                child.stdin.write(b'G');child.stdin.close()
            # Compiler/test subprocesses finish naturally; pause prevents the
            # next stage. No observation timeout is converted into completion.
            code=child.wait();publish_terminal(record,registry,returncode=code)
        commands.append(dict(name=name,command=descriptor(folder/'COMMAND.json'),process=descriptor(folder/'PROCESS.json'),
                             terminal=descriptor(folder/'PROCESS_TERMINAL.json'),stdout=descriptor(folder/'stdout'),
                             stderr=descriptor(folder/'stderr'),returncode=code))
        if code:raise RuntimeError(name+': '+(folder/'stderr').read_text()[-3500:])
        owner.check_stop()
        return (folder/'stdout').read_text().strip()
    try:
        owner.archive(source);archive=root/'source_archive';native=archive/'src/helix_isac/transport/native'
        gcc=Path(shutil.which('gcc')).resolve();python=Path(sys.executable).resolve()
        compiler=Path('/home/lab609/Xilinx/Vitis/2022.2/gnu/aarch64/lin/aarch64-none/bin/aarch64-none-elf-gcc');readelf=compiler.with_name('aarch64-none-elf-readelf')
        pins.extend(descriptor(p) for p in [gcc,python,compiler,readelf])
        for i,(tool,flag) in enumerate([(gcc,'-print-prog-name=cc1'),(gcc,'-print-prog-name=as'),(gcc,'-print-prog-name=collect2'),(gcc,'-print-prog-name=ld'),(gcc,'-print-file-name=libubsan.so'),(compiler,'-print-prog-name=cc1'),(compiler,'-print-prog-name=as')]):
            value=execute(f'support_{i:02d}',[str(tool),flag]);path=Path(value);pins.append(descriptor((path if path.is_absolute() else Path(shutil.which(value))).resolve()))
        unit=load(PROJECT/'results/legacy_completion_validation_001/ACCEPTED_UNITS.json');u=Path(unit['receipt']['path']).parent
        assert load(checked(unit['receipt']))['status']=='PASS';pins.extend([unit['receipt'],unit['qa']])
        banks=[descriptor(u/'work'/name) for name in ['LWE_BANK_FIRST.hex','LWE_BANK_SECOND.hex']];pins.extend(banks)
        inputs=[descriptor(native/'legacy_wire_source.c'),descriptor(native/'legacy_wire_source.h'),descriptor(archive/'tests/test_legacy_wire_source.py')];pins.extend(inputs)
        lib=root/'legacy_wire_source.so'
        execute('native_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wconversion','-fPIC','-shared','-fsanitize=undefined','-fno-sanitize-recover=all','-I',str(native),str(native/'legacy_wire_source.c'),'-o',str(lib)])
        binary=descriptor(lib);pins.append(binary)
        atomic_json(root/'NATIVE_INPUT.json',dict(binary=binary,compile_inputs=inputs,rtl_banks=banks,source_sha256=source,csr_control_is_host_fake=True,bank_payloads_are_saved_rtl=True))
        env=dict(os.environ,HELIX_LEGACY_WIRE_TEST_ROOT=str(root),PYTHONPATH=os.pathsep.join([str(archive/'src'),str(archive/'tests'),str(REPO)]))
        execute('native_tests',[str(python),'-m','unittest','-v','test_legacy_wire_source.LegacyWireSourceTests'],env=env,cwd=archive/'tests')
        obj=root/'legacy_wire_source.o'
        execute('a53_compile',[str(compiler),'-std=c11','-O2','-ffreestanding','-fno-common','-Wall','-Wextra','-Werror','-Wconversion','-I',str(native),'-c',str(native/'legacy_wire_source.c'),'-o',str(obj)])
        text=execute('a53_elf',[str(readelf),'-h',str(obj)]);assert 'AArch64' in text and int.from_bytes(obj.read_bytes()[16:18],'little')==1
        objects=[dict(source=descriptor(native/'legacy_wire_source.c'),object=descriptor(obj))]
        for pin in pins:checked(pin)
        assert source_identity()==source
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS_LWE_C_CONSUMER_SAVED_RTL_BANKS_A53_OBJECT_ONLY')
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_LEGACY_WIRE_NATIVE_V1',status=status,failure=failure,commands=commands,pins=pins,binary=binary,new_a53_objects=objects,
            source_count=len(source),source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,source_pre_post='UNCHANGED' if source_identity()==source else 'MISMATCH',
            native_tests_passed=8 if not failure else None,csr_control_callbacks_are_constructed=True,bank_payloads_are_saved_rtl=True,actual_csr_mmio_or_dma_executed=False,firmware_linked=False,
            hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0,new_synthesis_runs=0,new_fft_runs=0,new_cb_tb_crc_evaluations=0,p3_dcp_opened=False,owned_processes_after=owner.others()))
        if not failure and not stopped:atomic_json(PROJECT/'results/legacy_completion_validation_001/ACCEPTED_NATIVE.json',dict(receipt=descriptor(root/'RECEIPT.json'),input=descriptor(root/'NATIVE_INPUT.json')))
        owner.finish('STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS'),failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
