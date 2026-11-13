"""Tracked offline DMA candidate build. Actual MMIO backend is never executed."""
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


def run(root,*,entry,started_ns,standby=False,retain_prefix=None):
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
        if retain_prefix:
            retain_prefix=retain_prefix.resolve(strict=True)
            assert retain_prefix.is_relative_to(PROJECT/'results') and retain_prefix!=root
            prefix=descriptor(retain_prefix/'RECEIPT.json');previous=load(checked(prefix))
            assert previous['status']=='FAILED' and previous['failure'].startswith('RuntimeError: a53_compile_04:')
            assert len(previous['new_a53_objects'])==4 and not previous['retained_a53_objects']
            native_test=next(r for r in previous['commands'] if r['name']=='native_tests')
            assert native_test['returncode']==0 and 'Ran 9 tests' in checked(native_test['stderr']).read_text()
            for pin in previous['pins']:checked(pin)
            for row in previous['new_a53_objects']:
                checked(row['object']);p=checked(row['source'])
                if p.name.startswith('dma_rx_'):assert descriptor(native/p.name)['sha256']==row['source']['sha256']
            objects=previous['new_a53_objects'][:];binary=previous['binary'];pins.extend([prefix,binary,*previous['pins']])
            old_input=load(retain_prefix/'NATIVE_INPUT.json')
            atomic_json(root/'NATIVE_INPUT.json',dict(old_input,retained_execution=prefix))
        for i,(tool,flags) in enumerate([] if prefix else [(gcc,['-print-prog-name=cc1']),(gcc,['-print-prog-name=as']),
            (gcc,['-print-prog-name=collect2']),(gcc,['-print-prog-name=ld']),(gcc,['-print-file-name=libubsan.so']),
            (compiler,['-print-prog-name=cc1']),(compiler,['-print-prog-name=as']),(compiler,['-print-prog-name=ld'])]):
            value=execute(f'support_{i:02d}',[str(tool),*flags]);path=Path(value)
            if not path.is_absolute():path=Path(shutil.which(value))
            pins.append(descriptor(path.resolve()))
        # Wrapper dispatches gcc.real: retain the executable as well as wrapper.
        real=compiler.parent/'aarch64-none-elf-gcc.real'
        if real.exists():pins.append(descriptor(real))
        names=['axi_completion','axi_mailbox_backend','register_rpc_service','control_envelope','control_reply','control_transaction',
               'dma_rx_owner','dma_rx_control']
        units=[native/(n+'.c') for n in names]+[archive/'tests/native/dma_rx_owner_host.c']
        inputs=[descriptor(p) for p in [*units,*native.glob('*.h'),archive/'tests/test_dma_rx_owner.py']]
        pins.extend(inputs)
        lib=root/'dma_rx_owner_host.so'
        if not prefix:
            execute('native_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wconversion',
                '-fsanitize=undefined','-fno-sanitize-recover=all','-fPIC','-shared','-I',str(native),*map(str,units),'-o',str(lib)])
            binary=descriptor(lib);pins.append(binary)
            replay=descriptor(PROJECT/'results/control_transaction_001/CONTROL_TRANSACTION_NATIVE_QA.json');pins.append(replay)
            atomic_json(root/'NATIVE_INPUT.json',dict(compile_inputs=inputs,binary=binary,source_sha256=source,
                        control_replay=replay,dma_cache_hooks='EXPLICIT_HOST_FAKES',actual_xaxidma_backend_included=False))
            env=dict(os.environ,HELIX_DMA_RX_TEST_ROOT=str(root),PYTHONPATH=os.pathsep.join([str(archive/'src'),str(archive/'tests'),str(REPO)]))
            execute('native_tests',[str(python),'-m','unittest','-v','test_dma_rx_owner.NativeDmaRxOwnerTests'],env=env,cwd=archive/'tests')
        bsp=PROJECT/'results/historical_a53_bsp_003/bsp/psu_cortexa53_0'
        include=PROJECT/'results/historical_a53_headers_001/include'
        assert load(include.parent/'RECEIPT.json')['status'].startswith('PASS')
        vendor=[bsp/'libsrc/axidma_v9_15/src/xaxidma.c',bsp/'libsrc/standalone_v8_0/src/xil_cache.c']
        pins.extend(descriptor(p) for p in [*include.rglob('*.h'),*vendor,native/'dma_rx_xaxidma.c',
                     include.parent/'RECEIPT.json',bsp.parents[1]/'RECEIPT.json'])
        a53=[native/(n+'.c') for n in ['dma_rx_owner','dma_rx_control','dma_rx_xaxidma']]+vendor
        for i,unit in enumerate(a53):
            if prefix and i<4:continue
            obj=root/(unit.stem+'.o');dep=root/(unit.stem+'.d')
            flags=['-Wall','-Wextra','-Werror','-Wconversion'] if i<3 else ['-Wall','-Wextra']
            execute(f'a53_compile_{i:02d}',[str(compiler),'-std=c11' if i<3 else '-std=gnu11','-O2','-ffreestanding','-fno-common',*flags,
                    '-I',str(include),'-I',str(native),'-MD','-MF',str(dep),'-c',str(unit),'-o',str(obj)])
            headers=dep.read_text().replace('\\\n',' ').split(':',1)[1].split()
            dependencies=[descriptor(Path(n)) for n in headers];pins.extend(dependencies)
            text=execute(f'elf_{i:02d}',[str(readelf),'-h',str(obj)])
            assert 'AArch64' in text and int.from_bytes(obj.read_bytes()[16:18],'little')==1
            objects.append(dict(source=descriptor(unit),object=descriptor(obj),dependencies=dependencies,depfile=descriptor(dep)))
        old=PROJECT/'results/historical_a53_control_objects_004/RECEIPT.json'
        pins.append(descriptor(old));old_receipt=load(old)
        assert old_receipt['status']=='PASS_AARCH64_OBJECTS_ONLY_NOT_FIRMWARE'
        for row in old_receipt['objects'][:6]:
            checked(row['source']);checked(row['object']);retained.append(row);pins.extend([row['source'],row['object']])
        target=root/'dma_rx_control_partial.o'
        execute('partial_link',[str(compiler),'-nostdlib','-r',*[r['object']['path'] for r in [*objects,*retained]],'-o',str(target)])
        combined=descriptor(target);execute('partial_elf',[str(readelf),'-h',str(target)])
        defined=execute('defined_symbols',[str(nm),'--defined-only',str(target)])
        for name in ['hdrx_control','hdrx_xaxidma_bind','hct_handle','XAxiDma_SimpleTransfer','Xil_DCacheInvalidateRange']:
            assert re.search(r'\b'+name+r'$',defined,re.M),name
        undefined=execute('undefined_symbols',[str(nm),'-u',str(target)]).splitlines()
        assert int.from_bytes(target.read_bytes()[16:18],'little')==1
        for pin in pins:checked(pin)
        assert source_identity()==source
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}'
        stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS_HOST_OWNER_AND_A53_PARTIAL_LINK_NOT_FIRMWARE')
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_DMA_RX_OWNER_VALIDATION_V1',status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            commands=commands,pins=pins,binary=binary,new_a53_objects=objects,retained_a53_objects=retained,
            retained_prefix=prefix,retained_candidate_objects=4 if prefix else 0,newly_compiled_objects=len(objects)-(4 if prefix else 0),
            partial_link=combined,undefined_symbols=undefined,source_count=len(source),source_pre_post='UNCHANGED' if source_identity()==source else 'MISMATCH',
            host_dma_cache_hooks_are_fakes=True,actual_mmio_backend_executed=False,firmware_linked=False,
            irq_handler_or_supervisor_integrated=False,physical_mapping_or_current_boot_qualified=False,
            dma_quiescence_or_rf_stop_qualified=False,owned_processes_after=owner.others(),hardware_accessed=False,
            new_synthesis_runs=0,new_xsim_runs=0,new_fft_runs=0,new_cb_tb_crc_evaluations=0,p3_dcp_opened=False,
            board_commands=0,rf_operations=0,deployment_operations=0))
        owner.finish('STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS'),failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
