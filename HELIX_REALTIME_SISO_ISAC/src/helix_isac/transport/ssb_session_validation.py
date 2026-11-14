"""Managed PBM1/HSC native tests and A53 objects; no device access."""
import fcntl,os,re,shutil,subprocess,sys
from pathlib import Path
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop

def run(root,*,entry,started_ns):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns);source=source_identity()
    commands=[];pins=[];objects=[];binary=None;failure=None;stopped=False;passed=None
    def execute(name,argv,*,env=None,cwd=None):
        owner.check_stop();owner.progress(name)
        for pin in pins:checked(pin)
        folder=root/name;folder.mkdir();cwd=cwd or root
        atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(cwd),identity_gate_before_exec=True))
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=cwd,env=env,stdout=out,stderr=err,stdin=subprocess.PIPE)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_SSB_SESSION_COMPILE_OR_TEST',hardware_accessed=False)
                assert record['process_identity'];registry=PROJECT/f'state/runtime/PROCESS_HSC_{child.pid}_{owner.epoch}.json'
                atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            code=child.wait();publish_terminal(record,registry,returncode=code)
        commands.append(dict(name=name,returncode=code,**{k:descriptor(folder/n) for k,n in [('command','COMMAND.json'),('process','PROCESS.json'),('terminal','PROCESS_TERMINAL.json'),('stdout','stdout'),('stderr','stderr')]}))
        if code:raise RuntimeError(name+': '+(folder/'stderr').read_text()[-4500:])
        owner.check_stop();return (folder/'stdout').read_text().strip()
    try:
        owner.archive(source);archive=root/'source_archive';native=archive/'src/helix_isac/transport/native'
        gcc=Path(shutil.which('gcc')).resolve();python=Path(sys.executable).resolve();hostelf=Path(shutil.which('readelf')).resolve()
        compiler=Path('/home/lab609/Xilinx/Vitis/2022.2/gnu/aarch64/lin/aarch64-none/bin/aarch64-none-elf-gcc');readelf=compiler.with_name('aarch64-none-elf-readelf')
        pins.extend(descriptor(p) for p in [gcc,python,hostelf,compiler,readelf]);real=compiler.with_name('aarch64-none-elf-gcc.real')
        if real.exists():pins.append(descriptor(real))
        for i,(tool,flag) in enumerate([(gcc,'-print-prog-name=cc1'),(gcc,'-print-prog-name=as'),(gcc,'-print-prog-name=collect2'),(gcc,'-print-prog-name=ld'),(gcc,'-print-file-name=libubsan.so'),(compiler,'-print-prog-name=cc1'),(compiler,'-print-prog-name=as')]):
            value=execute(f'support_{i:02d}',[str(tool),flag]);path=Path(value);pins.append(descriptor((path if path.is_absolute() else Path(shutil.which(value))).resolve()))
        b=load(PROJECT/'results/fault_scheduler_validation_001/ACCEPTED_NATIVE.json');r=load(checked(b['receipt']));old=load(checked(b['input']));pins.extend([b['receipt'],b['input']])
        sb=load(PROJECT/'results/ssb_upload_validation_001/ACCEPTED_NATIVE.json');si=load(checked(sb['input']));pins.extend([sb['receipt'],sb['input']])
        dependencies={key:old[key] for key in ['retained_actor_binary','retained_actor_receipt','retained_actor_input','quarantine_binary','guard_binary','csr_bank']}
        dependencies.update(scheduler_binary=old['binary'],ssb_binary=si['binary'])
        for pin in dependencies.values():checked(pin);pins.append(pin)
        parent=Path(old['binary']['path']).parent;ssb=Path(si['binary']['path']).parent;actor=Path(old['retained_actor_binary']['path']).parent
        original=ssb/'reference_archive/arm_baremetal_app';host=archive/'tests/ascii_host'
        for f in original.glob('*.h'):pins.append(descriptor(f))
        units=[native/'bulk_mode_backend.c',native/'ssb_session_controller.c',archive/'tests/native/ssb_session_host.c']
        inputs=[descriptor(f) for f in [*units,*native.glob('*.h'),archive/'tests/test_ssb_session.py']];pins.extend(inputs)
        lib=root/'ssb_session.so'
        execute('native_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wconversion','-fPIC','-shared','-fsanitize=undefined','-fno-sanitize-recover=all','-I',str(native),'-I',str(host),'-I',str(original),*map(str,units),'-L',str(parent),'-l:ps_fault_scheduler.so','-L',str(ssb),'-l:ssb_upload.so','-L',str(actor),'-l:ps_mixed_supervisor.so','-Wl,-z,defs','-Wl,-rpath,'+os.pathsep.join([str(parent),str(ssb),str(actor)]),'-o',str(lib)])
        binary=descriptor(lib);pins.append(binary);dynamic=execute('host_dynamic',[str(hostelf),'-d',str(lib)])
        for name in ['ps_fault_scheduler.so','ssb_upload.so','ps_mixed_supervisor.so']:assert name in dynamic
        atomic_json(root/'NATIVE_INPUT.json',dict(binary=binary,compile_inputs=inputs,source_sha256=source,**dependencies,canonical_binary=si['canonical_binary'],only_new_host_fixture8192=True,csr_wire_dma_cache_loader_are_constructed=True,reserved_ddr_or_firmware=False))
        pins.append(si['canonical_binary'])
        env=dict(os.environ,HELIX_SSB_SESSION_TEST_ROOT=str(root),PYTHONPATH=os.pathsep.join([str(archive/'src'),str(archive/'tests'),str(REPO)]))
        execute('native_tests',[str(python),'-m','unittest','-v','test_ssb_session'],env=env,cwd=archive/'tests')
        match=re.search(r'Ran (\d+) tests',(root/'native_tests/stderr').read_text());assert match and int(match[1])==32;passed=32
        assert load(root/'SESSION_QA.json')['source_sha256']==load(root/'SESSION_QA.json')['received_sha256']
        include=PROJECT/'results/historical_a53_headers_001/include';pins.append(descriptor(include.parent/'RECEIPT.json'))
        for i,name in enumerate(['bulk_mode_backend','ssb_session_controller']):
            unit=native/(name+'.c');obj=root/(name+'.o');dep=root/(name+'.d')
            execute(f'a53_compile_{i}',[str(compiler),'-std=c11','-O2','-ffreestanding','-fno-common','-Wall','-Wextra','-Werror','-Wconversion','-I',str(native),'-I',str(original),'-I',str(include),'-MD','-MF',str(dep),'-c',str(unit),'-o',str(obj)])
            headers=[descriptor(Path(n)) for n in dep.read_text().replace(chr(92)+chr(10),' ').split(':',1)[1].split()];pins.extend(headers)
            text=execute(f'a53_elf_{i}',[str(readelf),'-h',str(obj)]);assert 'AArch64' in text and int.from_bytes(obj.read_bytes()[16:18],'little')==1
            objects.append(dict(source=descriptor(unit),object=descriptor(obj),dependencies=headers,depfile=descriptor(dep)))
        for pin in pins:checked(pin)
        assert source_identity()==source
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS_PBM1_C_SINGLE_OWNER_SSB_SESSION_HOST_MODELS_A53_OBJECTS_ONLY'
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_SSB_SESSION_NATIVE_V1',status=status,failure=failure,commands=commands,pins=pins,binary=binary,new_a53_objects=objects,native_tests_passed=passed,source_count=len(source),source_pre_post='UNCHANGED' if source_identity()==source else 'MISMATCH',source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,actual_hsc_hbm_hfs_hms_hpr_hdrx_hsu_executed=passed==32,ordinary_and_bulk_same_rx_owner=passed==32,csr_wire_dma_cache_loader_are_constructed=True,concurrent_rtl_actor=False,physical_reserved_ddr_or_firmware=False,physical_25ms_or_rf_stop_qualified=False,new_fft_runs=0,new_synthesis_runs=0,new_cb_tb_crc_evaluations=0,p3_dcp_opened=False,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0,owned_processes_after=owner.others()))
        if not failure and not stopped:atomic_json(PROJECT/'results/ssb_session_validation_001/ACCEPTED_NATIVE.json',dict(receipt=descriptor(root/'RECEIPT.json'),input=descriptor(root/'NATIVE_INPUT.json')))
        owner.finish('STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS',failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
