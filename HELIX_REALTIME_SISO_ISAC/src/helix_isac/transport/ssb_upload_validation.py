"""Canonical SSB upload owner and original Host loopback; no hardware."""
import fcntl,os,re,shutil,subprocess,sys
from pathlib import Path
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json,atomic_bytes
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
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_SSB_UPLOAD_COMPILE_OR_TEST',hardware_accessed=False)
                if not record['process_identity']:raise RuntimeError('gated child identity unavailable')
                registry=PROJECT/f'state/runtime/PROCESS_HSU_{child.pid}_{owner.epoch}.json'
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
        from .legacy_ascii_reference import archive_reference
        refs=archive_reference(root)
        for row in refs:pins.extend(row.values())
        original=root/'reference_archive/arm_baremetal_app';host=archive/'tests/ascii_host'
        contract=load(PROJECT/'results/ssb_upload_validation_001/CONTRACT_AUDIT.json');pins.append(descriptor(PROJECT/'results/ssb_upload_validation_001/CONTRACT_AUDIT.json'))
        for pin in contract['files']+[contract['profile'],contract['ssb_text'],contract['canonical_binary']]:checked(pin);pins.append(pin)
        # Isolated copy; original source and existing binaries stay untouched.
        ref=root/'host_reference';files=[]
        for origin in [*sorted((REPO/'include').glob('*.h')),*[REPO/'lib'/n for n in ['udp_transport.cpp','cmd_manager.cpp','streamer.cpp']]]:
            pin=descriptor(origin);target=ref/origin.relative_to(REPO);atomic_bytes(target,checked(pin).read_bytes());files.append(dict(original=pin,archive=descriptor(target)));pins.extend([pin,descriptor(target)])
        header=ref/'include/udp_transport.h';old=header.read_text();anchor='        udp_transport(const char *_ip, int data_port, int control_port, int metadata_port)'
        assert old.count(anchor)==1
        text=old.replace(anchor,'        // TEST ONLY: keep real methods, use ephemeral local loopback ports.\n        udp_transport(const char *ip,int control_peer)\n          : data_socket(ip,0,0),control_socket(ip,0,control_peer),metadata_socket(ip,0,0) {}\n'+anchor)
        # Keep the immutable original header copy; the compile overlay is a
        # separate reference tree using identical original .cpp bodies.
        overlay=root/'host_overlay'
        for row in files:
            name=Path(row['archive']['path']).relative_to(ref);atomic_bytes(overlay/name,checked(row['archive']).read_bytes())
        atomic_bytes(overlay/'include/udp_transport.h',text.encode())
        import difflib
        diff=root/'HOST_HEADER_OVERLAY.diff';atomic_bytes(diff,''.join(difflib.unified_diff(old.splitlines(True),text.splitlines(True))).encode())
        atomic_json(root/'HOST_REFERENCE.json',dict(files=files,overlay_header=descriptor(overlay/'include/udp_transport.h'),diff=descriptor(diff),only_extra_constructor_for_test_ports=True,host_function_bodies_unmodified=True))
        gxx=Path(shutil.which('g++')).resolve();pins.append(descriptor(gxx))
        for i,flag in enumerate(['-print-prog-name=cc1plus','-print-file-name=libstdc++.so']):
            value=execute(f'cpp_support_{i}',[str(gxx),flag]);path=Path(value);pins.append(descriptor((path if path.is_absolute() else Path(shutil.which(value))).resolve()))
        client=root/'original_ssb_client'
        execute('host_client_compile',[str(gxx),'-std=c++17','-O1','-g','-Wall','-Wextra','-fsanitize=undefined','-fno-sanitize-recover=all','-I',str(overlay/'include'),str(archive/'tests/native/ssb_upload_client.cpp'),*[str(overlay/'lib'/n) for n in ['udp_transport.cpp','cmd_manager.cpp','streamer.cpp']],'-o',str(client)])
        host_client=descriptor(client);pins.append(host_client)
        inputs=[descriptor(p) for p in [native/'ssb_upload.c',native/'ssb_upload.h',native/'legacy_ascii_candidate.c',*native.glob('*.h'),archive/'tests/test_ssb_upload.py',archive/'tests/native/ssb_upload_client.cpp']];pins.extend(inputs)
        lib=root/'ssb_upload.so'
        execute('native_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wconversion','-fPIC','-shared','-fsanitize=undefined','-fno-sanitize-recover=all','-I',str(native),'-I',str(host),'-I',str(original),str(native/'ssb_upload.c'),str(native/'legacy_ascii_candidate.c'),'-Wl,-z,defs','-o',str(lib)])
        binary=descriptor(lib);pins.append(binary)
        atomic_json(root/'NATIVE_INPUT.json',dict(binary=binary,host_client=host_client,compile_inputs=inputs,source_sha256=source,canonical_binary=contract['canonical_binary'],contract_audit=descriptor(PROJECT/'results/ssb_upload_validation_001/CONTRACT_AUDIT.json'),original_host_reference=descriptor(root/'HOST_REFERENCE.json'),bulk_mode_and_loader_hooks_are_fakes=True,ack_wire_completion_constructed=True,physical_dma_or_rf_executed=False))
        env=dict(os.environ,HELIX_SSB_UPLOAD_TEST_ROOT=str(root),PYTHONPATH=os.pathsep.join([str(archive/'src'),str(archive/'tests'),str(REPO)]))
        execute('native_tests',[str(python),'-m','unittest','-v','test_ssb_upload'],env=env,cwd=archive/'tests')
        match=re.search(r'Ran (\d+) tests',(root/'native_tests/stderr').read_text());assert match and int(match[1])==18;tests_passed=18
        include=PROJECT/'results/historical_a53_headers_001/include';pins.append(descriptor(include.parent/'RECEIPT.json'))
        for i,name in enumerate(['ssb_upload','legacy_ascii_candidate']):
            unit=native/(name+'.c');obj=root/(name+'.o');dep=root/(name+'.d')
            execute(f'a53_compile_{i:02d}',[str(compiler),'-std=c11','-O2','-ffreestanding','-fno-common','-Wall','-Wextra','-Werror','-Wconversion','-I',str(native),'-I',str(original),'-I',str(include),'-MD','-MF',str(dep),'-c',str(unit),'-o',str(obj)])
            dependencies=[descriptor(Path(n)) for n in dep.read_text().replace(chr(92)+chr(10),' ').split(':',1)[1].split()];pins.extend(dependencies)
            text=execute(f'a53_elf_{i:02d}',[str(readelf),'-h',str(obj)]);assert 'AArch64' in text and int.from_bytes(obj.read_bytes()[16:18],'little')==1
            objects.append(dict(source=descriptor(unit),object=descriptor(obj),dependencies=dependencies,depfile=descriptor(dep)))
        for pin in pins:checked(pin)
        assert source_identity()==source
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS_SSB_STAGED_CANONICAL_ORIGINAL_HOST_LOOPBACK_A53_OBJECTS_ONLY')
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_SSB_UPLOAD_NATIVE_V1',status=status,failure=failure,commands=commands,pins=pins,binary=binary,new_a53_objects=objects,
            source_count=len(source),source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,source_pre_post='UNCHANGED' if source_identity()==source else 'MISMATCH',native_tests_passed=tests_passed,
            bulk_mode_and_loader_hooks_are_fakes=True,ack_wire_completion_constructed=True,original_host_loopback_executed=tests_passed==18,
            actual_csr_mmio_or_dma_executed=False,firmware_linked=False,current_ps127_path_supports_ssb=False,physical_25ms_or_rf_stop_qualified=False,
            hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0,new_synthesis_runs=0,new_fft_runs=0,new_cb_tb_crc_evaluations=0,p3_dcp_opened=False,owned_processes_after=owner.others()))
        if not failure and not stopped:atomic_json(PROJECT/'results/ssb_upload_validation_001/ACCEPTED_NATIVE.json',dict(receipt=descriptor(root/'RECEIPT.json'),input=descriptor(root/'NATIVE_INPUT.json')))
        owner.finish('STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS'),failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
