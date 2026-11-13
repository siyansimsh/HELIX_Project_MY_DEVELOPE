"""Owned offline build; RX prefix retained, new TX/backend/supervisor verified."""
import fcntl,os,re,shutil,subprocess,sys
from pathlib import Path
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def live_undefined(relocations,names):
    """Keep raw UND names; GNU ld -r can retain names without live references.
    Require wide readelf output and actual AArch64 relocation observations.
    """
    references=[]
    for line in relocations.splitlines():
        if 'R_AARCH64_' not in line:continue
        fields=line.split()
        if len(fields)<5 or not re.fullmatch(r'[0-9a-fA-F]+',fields[0]) or not fields[2].startswith('R_AARCH64_'):
            raise ValueError('malformed AArch64 relocation')
        references.append(fields[4])
    if not references:raise ValueError('no observed AArch64 relocation entries')
    return sorted(set(names)&set(references)),len(references)


def run(root,*,entry,started_ns,standby=False,retain_prefix=None,revise_prefix=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    if standby:owner.standby()
    source=source_identity();commands=[];pins=[];objects=[];failure=None;stopped=False;binary=partial=None;undefined=[];retained=None;libraries=[];prefix=None;roots=[];live=[];relocation_count=0;retained_count=0;native_retained=0
    def execute(name,argv,*,env=None,cwd=None):
        owner.check_stop();owner.progress(name)
        for pin in pins:checked(pin)
        folder=root/name;folder.mkdir();cwd=cwd or root
        atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(cwd),identity_gate_before_exec=True))
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                gate='import os,sys; assert sys.stdin.buffer.read(1)==b"G"; os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=cwd,env=env,stdout=out,stderr=err,stdin=subprocess.PIPE)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_DMA_DUPLEX_BUILD',hardware_accessed=False)
                if not record['process_identity']:raise RuntimeError('gated child identity unavailable')
                registry=PROJECT/f'state/runtime/PROCESS_HDUP_{child.pid}_{owner.epoch}.json'
                atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            code=child.wait();publish_terminal(record,registry,returncode=code)
        commands.append(dict(name=name,command=descriptor(folder/'COMMAND.json'),process=descriptor(folder/'PROCESS.json'),
            terminal=descriptor(folder/'PROCESS_TERMINAL.json'),stdout=descriptor(folder/'stdout'),stderr=descriptor(folder/'stderr'),returncode=code))
        if code:raise RuntimeError(name+': '+(folder/'stderr').read_text()[-4000:])
        owner.check_stop();return (folder/'stdout').read_text().strip()
    try:
        assert not revise_prefix or retain_prefix
        owner.archive(source);archive=root/'source_archive';native=archive/'src/helix_isac/transport/native'
        gcc=Path(shutil.which('gcc')).resolve();python=Path(sys.executable).resolve()
        compiler=Path('/home/lab609/Xilinx/Vitis/2022.2/gnu/aarch64/lin/aarch64-none/bin/aarch64-none-elf-gcc')
        readelf=compiler.with_name('aarch64-none-elf-readelf');nm=compiler.with_name('aarch64-none-elf-nm')
        prefix=PROJECT/'results/dma_rx_owner_003/RECEIPT.json';old=load(prefix)
        assert old['status']=='PASS_HOST_OWNER_AND_A53_PARTIAL_LINK_NOT_FIRMWARE'
        retained=dict(receipt=descriptor(prefix),partial_link=old['partial_link'],candidate_objects=old['new_a53_objects'],core_objects=old['retained_a53_objects'])
        for pin in old['pins']:checked(pin)
        checked(retained['partial_link']);pins.extend([descriptor(prefix),retained['partial_link'],*old['pins']])
        for row in old['new_a53_objects']+old['retained_a53_objects']:
            path=checked(row['source'])
            if (native/path.name).exists():assert descriptor(native/path.name)['sha256']==row['source']['sha256']
        pins.extend(descriptor(p) for p in [gcc,python,compiler,readelf,nm])
        if retain_prefix:
            retain_prefix=retain_prefix.resolve(strict=True)
            assert retain_prefix.is_relative_to(PROJECT/'results') and retain_prefix!=root
            prefix=descriptor(retain_prefix/'RECEIPT.json');previous=load(checked(prefix))
            assert previous['status']=='FAILED' and {x.split()[-1] for x in previous['undefined_symbols']}=={'_sbrk','xil_printf'}
            assert len(previous['new_a53_objects'])==5
            native_execution=load(checked(previous['retained_prefix'])) if revise_prefix else previous
            test=next(r for r in native_execution['commands'] if r['name']=='native_tests')
            assert test['returncode']==0 and 'Ran 15 tests' in checked(test['stderr']).read_text()
            for pin in previous['pins']:checked(pin)
            objects=[] if revise_prefix else previous['new_a53_objects'][:3]
            retained_count=native_retained=0 if revise_prefix else 3
            libraries=previous['libraries'];binary=previous['binary']
            for row in objects:
                checked(row['object']);assert descriptor(native/Path(row['source']['path']).name)['sha256']==row['source']['sha256']
            pins.extend([prefix,binary,*previous['pins']])
            if not revise_prefix:atomic_json(root/'NATIVE_INPUT.json',dict(load(retain_prefix/'NATIVE_INPUT.json'),retained_execution=prefix))
        names=['axi_completion','axi_mailbox_backend','register_rpc_service','control_envelope','control_reply',
               'control_transaction_fault','dma_rx_owner','dma_rx_control','dma_tx_owner','dma_control_supervisor']
        units=[native/(n+'.c') for n in names]+[archive/'tests/native/dma_duplex_host.c']
        inputs=[descriptor(p) for p in [*units,*native.glob('*.h'),native/'control_transaction.c',archive/'tests/test_dma_duplex.py',archive/'tests/test_dma_rx_owner.py']]
        pins.extend(inputs);lib=root/'dma_duplex_host.so'
        if not prefix or revise_prefix:
            execute('native_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wconversion',
                '-fsanitize=undefined','-fno-sanitize-recover=all','-fPIC','-shared','-I',str(native),*map(str,units),'-o',str(lib)])
            binary=descriptor(lib);pins.append(binary)
            replay=descriptor(PROJECT/'results/control_transaction_001/CONTROL_TRANSACTION_NATIVE_QA.json');pins.append(replay)
            atomic_json(root/'NATIVE_INPUT.json',dict(compile_inputs=inputs,binary=binary,control_replay=replay,source_sha256=source,
                dma_cache_clock_and_wire_hooks='EXPLICIT_HOST_FAKES_OR_SAVED_AXI_RESPONSES',actual_mmio_backend_included=False))
            env=dict(os.environ,HELIX_DMA_DUPLEX_TEST_ROOT=str(root),PYTHONPATH=os.pathsep.join([str(archive/'src'),str(archive/'tests'),str(REPO)]))
            execute('native_tests',[str(python),'-m','unittest','-v','test_dma_duplex.DmaDuplexTests'],env=env,cwd=archive/'tests')
        bsp=PROJECT/'results/historical_a53_bsp_003/bsp/psu_cortexa53_0';include=PROJECT/'results/historical_a53_headers_001/include'
        a53=[native/(n+'.c') for n in ['dma_tx_owner','dma_control_supervisor','dma_tx_xaxidma']]
        a53.extend(bsp/'libsrc/axidma_v9_15/src'/n for n in ['xaxidma_bdring.c','xaxidma_bd.c'])
        pins.extend(descriptor(p) for p in [*include.rglob('*.h'),*a53])
        for i,unit in enumerate(a53):
            if prefix and not revise_prefix and i<3:continue
            if revise_prefix:
                row=previous['new_a53_objects'][i]
                assert Path(row['source']['path']).name==unit.name
                if descriptor(unit)['sha256']==row['source']['sha256']:
                    checked(row['object'])
                    if i>=3:
                        cmd=next(r for r in previous['commands'] if r['name']==f'a53_compile_{i:02d}')
                        assert '-ffunction-sections' in load(checked(cmd['command']))['argv']
                    pins.extend([row['source'],row['object'],*row['dependencies']]);objects.append(row)
                    retained_count+=1;native_retained+=int(i<3);continue
            obj=root/(unit.stem+'.o');dep=root/(unit.stem+'.d')
            flags=['-Wall','-Wextra','-Werror','-Wconversion'] if i<3 else ['-Wall','-Wextra']
            execute(f'a53_compile_{i:02d}',[str(compiler),'-std=c11' if i<3 else '-std=gnu11','-O2','-ffreestanding','-fno-common',
                *flags,*(['-ffunction-sections','-fdata-sections'] if i>=3 else []),'-I',str(include),'-I',str(native),'-MD','-MF',str(dep),'-c',str(unit),'-o',str(obj)])
            dependencies=[descriptor(Path(n)) for n in dep.read_text().replace('\\\n',' ').split(':',1)[1].split()]
            pins.extend(dependencies);data=obj.read_bytes()
            assert data[:5]==b'\x7fELF\x02' and int.from_bytes(data[18:20],'little')==183
            objects.append(dict(source=descriptor(unit),object=descriptor(obj),dependencies=dependencies,depfile=descriptor(dep)))
        for name,arg in ([] if prefix else [('libc','-print-file-name=libc.a'),('libgcc','-print-libgcc-file-name')]):
            path=Path(execute('locate_'+name,[str(compiler),arg]));pin=descriptor(path);pins.append(pin);libraries.append(pin)
        target=root/'dma_control_closed_partial.o'
        # Preserve EVERY public definition from the prior RX/core/driver/cache
        # partial and all new project objects. Only unreachable vendor helper
        # sections are collected (e.g. SG ring allocation/debug dump).
        inventory=execute('roots_inventory',[str(nm),'-g','--defined-only',retained['partial_link']['path'],*[r['object']['path'] for r in objects[:3]]])
        roots=sorted({r.split()[-1] for r in inventory.splitlines() if len(r.split())==3 and r.split()[-2] in ['T','W','B','D','R','V']})
        assert len(roots)>40
        atomic_json(root/'PUBLIC_ROOTS.json',dict(roots=roots,inventory=descriptor(root/'roots_inventory/stdout'),scope='all baseline and new-project public definitions retained'))
        execute('partial_link',[str(compiler),'-nostdlib','-r',retained['partial_link']['path'],*[r['object']['path'] for r in objects],
            '-Wl,--gc-sections,--print-gc-sections',*[f'-Wl,--undefined={name}' for name in roots],f'-Wl,-Map,{root/"partial_link.map"}',
            '-Wl,--start-group',*[p['path'] for p in libraries],'-Wl,--end-group','-o',str(target)])
        partial=descriptor(target);text=execute('partial_elf',[str(readelf),'-h',str(target)])
        assert 'AArch64' in text and int.from_bytes(target.read_bytes()[16:18],'little')==1
        defined=execute('defined_symbols',[str(nm),'--defined-only',str(target)])
        for name in roots:assert re.search(r'\b'+name+r'$',defined,re.M),name
        for name in ['hds_step','hdtx_xaxidma_bind','hdma_a53_clock_us','hct_handle','hct_external_fault','XAxiDma_BdRingStart','memcmp','memcpy','memset']:
            assert re.search(r'\b'+name+r'$',defined,re.M),name
        undefined=execute('undefined_symbols',[str(nm),'-u',str(target)]).splitlines()
        relocation_text=execute('relocations',[str(readelf),'-rW',str(target)])
        live,relocation_count=live_undefined(relocation_text,[line.split()[-1] for line in undefined]);assert not live,live
        for pin in pins:checked(pin)
        assert source_identity()==source
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS_DUPLEX_C_AND_A53_DEPENDENCY_CLOSURE_NOT_FIRMWARE')
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_DMA_DUPLEX_VALIDATION_V1',status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,commands=commands,pins=pins,
            binary=binary,new_a53_objects=objects,retained_rx_partial=retained,libraries=libraries,partial_link=partial,undefined_symbols=undefined,
            retained_prefix=prefix,retained_native_objects=native_retained,retained_a53_object_count=retained_count,newly_compiled_objects=len(objects)-retained_count,public_roots=roots,
            live_undefined_symbols=live,relocation_count=relocation_count,
            source_count=len(source),source_pre_post='UNCHANGED' if source_identity()==source else 'MISMATCH',host_dma_cache_clock_and_wire_hooks_are_fakes=True,
            firmware_linked=False,actual_mmio_backend_executed=False,actual_wire_event_source_integrated=False,irq_handler_integrated=False,
            physical_mapping_or_current_boot_qualified=False,physical_25ms_or_rf_stop_qualified=False,owned_processes_after=owner.others(),hardware_accessed=False,
            new_synthesis_runs=0,new_xsim_runs=0,new_fft_runs=0,new_cb_tb_crc_evaluations=0,p3_dcp_opened=False,board_commands=0,rf_operations=0,deployment_operations=0))
        owner.finish('STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS'),failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
