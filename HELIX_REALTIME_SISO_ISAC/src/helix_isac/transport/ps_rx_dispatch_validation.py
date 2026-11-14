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
        compiler=Path('/home/lab609/Xilinx/Vitis/2022.2/gnu/aarch64/lin/aarch64-none/bin/aarch64-none-elf-gcc')
        readelf=compiler.with_name('aarch64-none-elf-readelf');nm=compiler.with_name('aarch64-none-elf-nm')
        pins.extend(descriptor(p) for p in [gcc,python,compiler,readelf,nm])
        real=compiler.with_name('aarch64-none-elf-gcc.real')
        if real.exists():pins.append(descriptor(real))
        for i,(tool,flag) in enumerate([(gcc,'-print-prog-name=cc1'),(gcc,'-print-prog-name=as'),(gcc,'-print-prog-name=collect2'),(gcc,'-print-prog-name=ld'),(gcc,'-print-file-name=libubsan.so'),(compiler,'-print-prog-name=cc1'),(compiler,'-print-prog-name=as'),(compiler,'-print-prog-name=ld')]):
            value=execute(f'support_{i:02d}',[str(tool),flag]);path=Path(value)
            pins.append(descriptor((path if path.is_absolute() else Path(shutil.which(value))).resolve()))
        from .legacy_ascii_reference import archive_reference
        refs=archive_reference(root)
        for row in refs:pins.extend(row.values())
        original=root/'reference_archive/arm_baremetal_app';host=archive/'tests/ascii_host'
        obj=root/'original_parser.o'
        execute('original_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-fPIC','-fsanitize=undefined','-fno-sanitize-recover=all','-include','strings.h','-I',str(host),'-I',str(original),'-c',str(original/'cmd_parser.c'),'-o',str(obj)])
        pins.append(descriptor(obj))
        names=['axi_completion','axi_mailbox_backend','register_rpc_service','control_envelope','control_reply','control_transaction_fault','dma_rx_owner','dma_rx_control','legacy_ascii_candidate','legacy_ascii_dispatch','ps_rx_dispatch']
        units=[native/(n+'.c') for n in names]+[archive/'tests/native/dma_rx_owner_host.c',archive/'tests/native/ps_rx_dispatch_host.c']
        inputs=[descriptor(f) for f in [*units,*native.glob('*.h'),native/'control_transaction.c',archive/'tests/test_ps_rx_dispatch.py',archive/'tests/test_dma_rx_owner.py']];pins.extend(inputs)
        lib=root/'ps_rx_dispatch.so'
        execute('native_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wconversion','-fPIC','-shared','-fsanitize=undefined','-fno-sanitize-recover=all','-I',str(host),'-I',str(original),'-I',str(native),*map(str,units),str(obj),'-o',str(lib)])
        binary=descriptor(lib);pins.append(binary)
        replay=descriptor(PROJECT/'results/control_transaction_001/CONTROL_TRANSACTION_NATIVE_QA.json')
        ascii19=descriptor(PROJECT/'results/frame_admission_case14_002/EXTRA_GOOD_PS.bin');ascii127=descriptor(PROJECT/'results/frame_admission_case16_001/EXTRA_GOOD_PS.bin');pins.extend([replay,ascii19,ascii127])
        atomic_json(root/'NATIVE_INPUT.json',dict(compile_inputs=inputs,binary=binary,source_sha256=source,control_replay=replay,ascii19=ascii19,ascii127=ascii127,dma_cache_hooks='EXPLICIT_HOST_FAKES',actual_xaxidma_backend_included=False))
        env=dict(os.environ,HELIX_PS_RX_DISPATCH_TEST_ROOT=str(root),PYTHONPATH=os.pathsep.join([str(archive/'src'),str(archive/'tests'),str(REPO)]))
        execute('native_tests',[str(python),'-m','unittest','-v','test_ps_rx_dispatch.PsRxDispatchTests'],env=env,cwd=archive/'tests')
        bsp_receipt=descriptor(PROJECT/'results/dma_rx_owner_003/RECEIPT.json');previous=load(checked(bsp_receipt));pins.append(bsp_receipt)
        retained=previous['new_a53_objects']+previous['retained_a53_objects'];assert len(retained)==11
        for row in retained:
            checked(row['object']);old=checked(row['source']);pins.extend([row['object'],row['source']])
            if (native/old.name).exists():assert (native/old.name).read_bytes()==old.read_bytes()
        include=PROJECT/'results/historical_a53_headers_001/include';pins.append(descriptor(include.parent/'RECEIPT.json'))
        for i,unit in enumerate([native/'ps_rx_dispatch.c',native/'legacy_ascii_candidate.c']):
            obj=root/(unit.stem+'.o');dep=root/(unit.stem+'.d')
            execute(f'a53_compile_{i:02d}',[str(compiler),'-std=c11','-O2','-ffreestanding','-fno-common','-Wall','-Wextra','-Werror','-Wconversion','-I',str(original),'-I',str(include),'-I',str(native),'-MD','-MF',str(dep),'-c',str(unit),'-o',str(obj)])
            dependencies=[descriptor(Path(n)) for n in dep.read_text().replace(chr(92)+chr(10),' ').split(':',1)[1].split()];pins.extend(dependencies)
            text=execute(f'elf_{i:02d}',[str(readelf),'-h',str(obj)]);assert 'AArch64' in text
            assert int.from_bytes(obj.read_bytes()[16:18],'little')==1
            objects.append(dict(source=descriptor(unit),object=descriptor(obj),dependencies=dependencies,depfile=descriptor(dep)))
        target=root/'ps_rx_dispatch_partial.o'
        execute('partial_link',[str(compiler),'-nostdlib','-r',*[r['object']['path'] for r in [*objects,*retained]],'-o',str(target)]);combined=descriptor(target)
        defined=execute('defined_symbols',[str(nm),'--defined-only',str(target)])
        for name in ['hpr_step','hpr_finish','hcp_parse','hdrx_xaxidma_bind','hct_handle','hct_external_fault','XAxiDma_SimpleTransfer','Xil_DCacheInvalidateRange']:
            assert re.search(r'\b'+name+r'$',defined,re.M),name
        undefined=execute('undefined_symbols',[str(nm),'-u',str(target)]).splitlines()
        assert int.from_bytes(target.read_bytes()[16:18],'little')==1
        for pin in pins:checked(pin)
        assert source_identity()==source
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}'
        stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS_SINGLE_RX_HRE_ASCII_DISPATCH_A53_PARTIAL_NOT_FIRMWARE')
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_PS_RX_DISPATCH_VALIDATION_V1',status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            commands=commands,pins=pins,binary=binary,new_a53_objects=objects,retained_a53_objects=retained,partial_link=combined,undefined_symbols=undefined,
            source_count=len(source),source_pre_post='UNCHANGED' if source_identity()==source else 'MISMATCH',native_tests_passed=10 if not failure else None,
            original_device_hooks_are_host_fakes=True,mac_completion_events_are_constructed=True,actual_mmio_backend_executed=False,firmware_linked=False,
            pl_hre_ascii_merge_tx_route_or_cdc_qualified=False,hds_deadline_wire_owner_or_gic_integrated=False,physical_mapping_or_current_boot_qualified=False,
            dma_quiescence_or_rf_stop_qualified=False,owned_processes_after=owner.others(),hardware_accessed=False,
            new_synthesis_runs=0,new_xsim_runs=0,new_fft_runs=0,new_cb_tb_crc_evaluations=0,p3_dcp_opened=False,board_commands=0,rf_operations=0,deployment_operations=0))
        if not failure and not stopped:atomic_json(PROJECT/'results/ps_rx_dispatch_validation_001/ACCEPTED_NATIVE.json',dict(receipt=descriptor(root/'RECEIPT.json'),input=descriptor(root/'NATIVE_INPUT.json')))
        owner.finish('STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS'),failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
