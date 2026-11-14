"""Mixed supervisor Host DMA fakes and saved MAC CSR replay; no board I/O."""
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
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_MIXED_OWNER_COMPILE_OR_TEST',hardware_accessed=False)
                if not record['process_identity']:raise RuntimeError('gated child identity unavailable')
                registry=PROJECT/f'state/runtime/PROCESS_HMIX_{child.pid}_{owner.epoch}.json'
                atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            code=child.wait();publish_terminal(record,registry,returncode=code)
        commands.append(dict(name=name,command=descriptor(folder/'COMMAND.json'),process=descriptor(folder/'PROCESS.json'),terminal=descriptor(folder/'PROCESS_TERMINAL.json'),stdout=descriptor(folder/'stdout'),stderr=descriptor(folder/'stderr'),returncode=code))
        if code:raise RuntimeError(name+': '+(folder/'stderr').read_text()[-4500:])
        owner.check_stop();return (folder/'stdout').read_text().strip()
    try:
        owner.archive(source);archive=root/'source_archive';native=archive/'src/helix_isac/transport/native'
        gcc=Path(shutil.which('gcc')).resolve();python=Path(sys.executable).resolve()
        compiler=Path('/home/lab609/Xilinx/Vitis/2022.2/gnu/aarch64/lin/aarch64-none/bin/aarch64-none-elf-gcc');readelf=compiler.with_name('aarch64-none-elf-readelf')
        pins.extend(descriptor(p) for p in [gcc,python,compiler,readelf])
        for i,(tool,flag) in enumerate([(gcc,'-print-prog-name=cc1'),(gcc,'-print-prog-name=as'),(gcc,'-print-prog-name=collect2'),(gcc,'-print-prog-name=ld'),(gcc,'-print-file-name=libubsan.so'),(compiler,'-print-prog-name=cc1'),(compiler,'-print-prog-name=as')]):
            value=execute(f'support_{i:02d}',[str(tool),flag]);path=Path(value);pins.append(descriptor((path if path.is_absolute() else Path(shutil.which(value))).resolve()))
        prior=load(PROJECT/'results/ps_rx_dispatch_validation_001/ACCEPTED_NATIVE.json');previous=load(checked(prior['receipt']));pins.append(prior['receipt'])
        prior_root=Path(prior['receipt']['path']).parent;original=prior_root/'reference_archive/arm_baremetal_app';parser=descriptor(prior_root/'original_parser.o')
        assert parser in previous['pins'];pins.extend(previous['pins'])
        names=['axi_completion','axi_mailbox_backend','register_rpc_service','control_envelope','control_reply','control_transaction_fault','dma_rx_owner','dma_rx_control','legacy_ascii_candidate','legacy_ascii_dispatch','ps_rx_dispatch','dma_tx_owner','ps_mixed_supervisor','wire_event_source','legacy_wire_source','mixed_wire_source']
        units=[native/(n+'.c') for n in names]+[archive/'tests/native'/name for name in ['dma_rx_owner_host.c','ps_rx_dispatch_host.c','ps_mixed_host.c']]
        inputs=[descriptor(f) for f in [*units,*native.glob('*.h'),native/'control_transaction.c',archive/'tests/test_ps_mixed_supervisor.py',archive/'tests/test_dma_rx_owner.py']];pins.extend(inputs)
        lib=root/'ps_mixed_supervisor.so';host=archive/'tests/ascii_host'
        execute('native_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wconversion','-fPIC','-shared','-fsanitize=undefined','-fno-sanitize-recover=all','-I',str(host),'-I',str(original),'-I',str(native),*map(str,units),parser['path'],'-o',str(lib)])
        binary=descriptor(lib);pins.append(binary)
        replay=descriptor(PROJECT/'results/control_transaction_001/CONTROL_TRANSACTION_NATIVE_QA.json');mac=descriptor(PROJECT/'results/legacy_event_full_002/NATIVE_QA.json');pins.extend([replay,mac])
        atomic_json(root/'NATIVE_INPUT.json',dict(binary=binary,compile_inputs=inputs,source_sha256=source,control_replay=replay,mac_replay=mac,original_parser_object=parser,original_parser_receipt=prior['receipt'],dma_cache_device_wire_hooks='HOST_FAKES',mixed_wire_csr_test_kind='SAVED_COMPONENT_TAPES_INDEPENDENT_CLOCKS'))
        env=dict(os.environ,HELIX_MIXED_SUPERVISOR_TEST_ROOT=str(root),PYTHONPATH=os.pathsep.join([str(archive/'src'),str(archive/'tests'),str(REPO)]))
        execute('native_tests',[str(python),'-m','unittest','-v','test_ps_mixed_supervisor'],env=env,cwd=archive/'tests')
        text=(root/'native_tests/stderr').read_text();match=re.search(r'Ran (\d+) tests',text);assert match and int(match[1])==22;tests_passed=22
        for i,name in enumerate(['ps_mixed_supervisor','mixed_wire_source']):
            unit=native/(name+'.c');obj=root/(name+'.o')
            execute(f'a53_compile_{i:02d}',[str(compiler),'-std=c11','-O2','-ffreestanding','-fno-common','-Wall','-Wextra','-Werror','-Wconversion','-I',str(native),'-c',str(unit),'-o',str(obj)])
            text=execute(f'a53_elf_{i:02d}',[str(readelf),'-h',str(obj)]);assert 'AArch64' in text and int.from_bytes(obj.read_bytes()[16:18],'little')==1
            objects.append(dict(source=descriptor(unit),object=descriptor(obj)))
        for pin in pins:checked(pin)
        assert source_identity()==source
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS_MIXED_SUPERVISOR_HOST_FAKES_SAVED_CSR_ADAPTER_A53_OBJECTS_ONLY')
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_MIXED_SUPERVISOR_NATIVE_V1',status=status,failure=failure,commands=commands,pins=pins,binary=binary,new_a53_objects=objects,
            source_count=len(source),source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,source_pre_post='UNCHANGED' if source_identity()==source else 'MISMATCH',native_tests_passed=tests_passed,
            actual_hpr_hdtx_hwe_hle_c_executed=True,dma_cache_device_wire_hooks_are_fakes=True,mixed_wire_adapter_uses_saved_csr_tapes=True,saved_csr_tapes_have_independent_clocks=True,
            mixed_supervisor_fresh_fulltop_integrated=False,actual_csr_mmio_or_dma_executed=False,firmware_linked=False,hardware_dma_quiescence_qualified=False,physical_25ms_or_rf_stop_qualified=False,
            hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0,new_synthesis_runs=0,new_fft_runs=0,new_cb_tb_crc_evaluations=0,p3_dcp_opened=False,owned_processes_after=owner.others()))
        if not failure and not stopped:atomic_json(PROJECT/'results/mixed_supervisor_validation_001/ACCEPTED_NATIVE.json',dict(receipt=descriptor(root/'RECEIPT.json'),input=descriptor(root/'NATIVE_INPUT.json')))
        owner.finish('STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS'),failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
