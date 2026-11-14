"""Shared DMA quarantine with real retained HMS, fake registers and BSP objects."""
import fcntl,os,re,shutil,subprocess,sys
from pathlib import Path
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def run(root,*,entry,started_ns,standby=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    if standby:owner.standby()
    source=source_identity();commands=[];pins=[];objects=[];binary=None;failure=None;stopped=False;tests_passed=None
    def execute(name,argv,*,env=None,cwd=None):
        owner.check_stop();owner.progress(name)
        for pin in pins:checked(pin)
        folder=root/name;folder.mkdir();cwd=cwd or root
        atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(cwd)))
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=cwd,env=env,stdout=out,stderr=err,stdin=subprocess.PIPE)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_DMA_QUARANTINE_COMPILE_OR_TEST',hardware_accessed=False)
                if not record['process_identity']:raise RuntimeError('gated child identity unavailable')
                registry=PROJECT/f'state/runtime/PROCESS_HDQ_{child.pid}_{owner.epoch}.json'
                atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            code=child.wait();publish_terminal(record,registry,returncode=code)
        commands.append(dict(name=name,command=descriptor(folder/'COMMAND.json'),process=descriptor(folder/'PROCESS.json'),terminal=descriptor(folder/'PROCESS_TERMINAL.json'),stdout=descriptor(folder/'stdout'),stderr=descriptor(folder/'stderr'),returncode=code))
        if code:raise RuntimeError(name+': '+(folder/'stderr').read_text()[-4500:])
        owner.check_stop();return (folder/'stdout').read_text().strip()
    try:
        owner.archive(source);archive=root/'source_archive';native=archive/'src/helix_isac/transport/native'
        gcc=Path(shutil.which('gcc')).resolve();python=Path(sys.executable).resolve();hostelf=Path(shutil.which('readelf')).resolve()
        compiler=Path('/home/lab609/Xilinx/Vitis/2022.2/gnu/aarch64/lin/aarch64-none/bin/aarch64-none-elf-gcc');readelf=compiler.with_name('aarch64-none-elf-readelf')
        pins.extend(descriptor(p) for p in [gcc,python,hostelf,compiler,readelf])
        real=compiler.with_name('aarch64-none-elf-gcc.real')
        if real.exists():pins.append(descriptor(real))
        for i,(tool,flag) in enumerate([(gcc,'-print-prog-name=cc1'),(gcc,'-print-prog-name=as'),(gcc,'-print-prog-name=collect2'),(gcc,'-print-prog-name=ld'),(gcc,'-print-file-name=libubsan.so'),(compiler,'-print-prog-name=cc1'),(compiler,'-print-prog-name=as')]):
            value=execute(f'support_{i:02d}',[str(tool),flag]);path=Path(value);pins.append(descriptor((path if path.is_absolute() else Path(shutil.which(value))).resolve()))
        prior=load(PROJECT/'results/mixed_supervisor_validation_001/ACCEPTED_NATIVE.json');previous=load(checked(prior['receipt']));parent=Path(prior['receipt']['path']).parent;old=load(checked(prior['input']))
        assert previous['native_tests_passed']==22;checked(previous['binary']);pins.extend([prior['receipt'],prior['input'],previous['binary']])
        for pin in old['compile_inputs']:checked(pin)
        for name in ['ps_mixed_supervisor.c','ps_mixed_supervisor.h','mixed_wire_source.c','mixed_wire_source.h','ps_rx_dispatch.c','dma_tx_owner.c']:
            rel='src/helix_isac/transport/native/'+name
            assert (parent/'source_archive'/rel).read_bytes()==(archive/rel).read_bytes()
        inputs=[descriptor(p) for p in [native/'platform_fault_guard.c',*native.glob('*.h'),archive/'tests/test_platform_fault_guard.py',archive/'tests/test_ps_mixed_supervisor.py',archive/'tests/test_dma_rx_owner.py']];pins.extend(inputs)
        inputs=[descriptor(p) for p in [native/'dma_quarantine.c',native/'dma_quarantine_xaxidma.c',*native.glob('*.h'),archive/'tests/native/dma_quarantine_host.c',archive/'tests/test_dma_quarantine.py',archive/'tests/test_ps_mixed_supervisor.py',archive/'tests/test_dma_rx_owner.py']];pins.extend(inputs)
        lib=root/'dma_quarantine.so'
        execute('native_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wconversion','-fPIC','-shared','-fsanitize=undefined','-fno-sanitize-recover=all','-I',str(native),str(native/'dma_quarantine.c'),str(archive/'tests/native/dma_quarantine_host.c'),'-L',str(parent),'-l:ps_mixed_supervisor.so','-Wl,-z,defs','-Wl,-rpath,'+str(parent),'-o',str(lib)])
        binary=descriptor(lib);pins.append(binary)
        dynamic=execute('host_dynamic',[str(hostelf),'-d',str(lib)]);assert 'ps_mixed_supervisor.so' in dynamic and str(parent) in dynamic
        atomic_json(root/'NATIVE_INPUT.json',dict(binary=binary,compile_inputs=inputs,source_sha256=source,retained_actor_binary=previous['binary'],retained_actor_receipt=prior['receipt'],retained_actor_input=prior['input'],dependency_lookup='DT_NEEDED ps_mixed_supervisor.so with pinned RUNPATH',dma_register_callbacks_constructed=True))
        env=dict(os.environ,HELIX_DMA_QUARANTINE_TEST_ROOT=str(root),PYTHONPATH=os.pathsep.join([str(archive/'src'),str(archive/'tests'),str(REPO)]))
        execute('native_tests',[str(python),'-m','unittest','-v','test_dma_quarantine'],env=env,cwd=archive/'tests')
        match=re.search(r'Ran (\d+) tests',(root/'native_tests/stderr').read_text());assert match and int(match[1])==19;tests_passed=19
        include=PROJECT/'results/historical_a53_headers_001/include';pins.append(descriptor(PROJECT/'results/historical_a53_headers_001/RECEIPT.json'))
        nm=compiler.with_name('aarch64-none-elf-nm');pins.append(descriptor(nm))
        for i,name in enumerate(['dma_quarantine','dma_quarantine_xaxidma']):
            unit=native/(name+'.c');obj=root/(name+'.o');dep=root/(name+'.d')
            execute(f'a53_compile_{i:02d}',[str(compiler),'-std=c11','-O2','-ffreestanding','-fno-common','-Wall','-Wextra','-Werror','-Wconversion','-I',str(native),'-I',str(include),'-MD','-MF',str(dep),'-c',str(unit),'-o',str(obj)])
            dependencies=[descriptor(Path(n)) for n in dep.read_text().replace(chr(92)+chr(10),' ').split(':',1)[1].split()];pins.extend(dependencies)
            text=execute(f'a53_elf_{i:02d}',[str(readelf),'-h',str(obj)]);assert 'AArch64' in text and int.from_bytes(obj.read_bytes()[16:18],'little')==1
            objects.append(dict(source=descriptor(unit),object=descriptor(obj),dependencies=dependencies,depfile=descriptor(dep)))
        target=root/'dma_quarantine_partial.o'
        execute('a53_partial_link',[str(compiler),'-nostdlib','-r',*[r['object']['path'] for r in objects],'-o',str(target)])
        defined=execute('a53_defined',[str(nm),'--defined-only',str(target)])
        for name in ['hdq_bind','hdq_stop','hdq_poll','hdq_xaxidma_bind']:assert re.search(r'\b'+name+r'$',defined,re.M),name
        undefined=execute('a53_undefined',[str(nm),'-u',str(target)])
        assert not re.search(r'\b(XAxiDma_Reset|XAxiDma_Pause|XAxiDma_SimpleTransfer|Xil_DCacheInvalidateRange|Xil_DCacheFlushRange)\b',undefined)
        atomic_json(root/'A53_PARTIAL.json',dict(status='A53_RELOCATABLE_NOT_FIRMWARE',object=descriptor(target),undefined=undefined.splitlines(),bsp_headers_only=True,executed=False))
        for pin in pins:checked(pin)
        assert source_identity()==source
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS_DMA_QUARANTINE_RETAINED_HMS_FAKE_REGISTERS_A53_PARTIAL_ONLY')
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_DMA_QUARANTINE_NATIVE_V1',status=status,failure=failure,commands=commands,pins=pins,binary=binary,new_a53_objects=objects,
            source_count=len(source),source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,source_pre_post='UNCHANGED' if source_identity()==source else 'MISMATCH',native_tests_passed=tests_passed,
            retained_hms_actor_not_rebuilt=True,dma_register_callbacks_constructed=True,actual_hms_and_dma_gates_executed=tests_passed==19,
            actual_csr_mmio_or_dma_executed=False,firmware_linked=False,hardware_dma_quiescence_qualified=False,physical_25ms_or_rf_stop_qualified=False,
            hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0,new_synthesis_runs=0,new_fft_runs=0,new_cb_tb_crc_evaluations=0,p3_dcp_opened=False,owned_processes_after=owner.others()))
        if not failure and not stopped:atomic_json(PROJECT/'results/dma_quarantine_validation_001/ACCEPTED_NATIVE.json',dict(receipt=descriptor(root/'RECEIPT.json'),input=descriptor(root/'NATIVE_INPUT.json')))
        owner.finish('STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS'),failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
