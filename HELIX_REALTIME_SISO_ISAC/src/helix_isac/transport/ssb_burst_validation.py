"""Build an isolated original Host client; only constructor ports/timeout differ."""
import difflib,fcntl,os,shutil,subprocess,sys
from pathlib import Path
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop

def run(root,*,entry,started_ns):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns);source=source_identity();pins=[];commands=[];failure=None;stopped=False
    def execute(name,argv):
        owner.check_stop();owner.progress(name)
        for pin in pins:checked(pin)
        folder=root/name;folder.mkdir();atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(root),identity_gate_before_exec=True))
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=root,stdin=subprocess.PIPE,stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_SSB_BURST_CLIENT_COMPILE',hardware_accessed=False);assert record['process_identity']
                registry=PROJECT/f'state/runtime/PROCESS_SSB_BURST_COMPILE_{child.pid}_{owner.epoch}.json'
                atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            code=child.wait();publish_terminal(record,registry,returncode=code)
        commands.append(dict(name=name,returncode=code,**{k:descriptor(folder/n) for k,n in [('command','COMMAND.json'),('process','PROCESS.json'),('terminal','PROCESS_TERMINAL.json'),('stdout','stdout'),('stderr','stderr')]}))
        if code:raise RuntimeError(name+': '+(folder/'stderr').read_text()[-3000:])
        return (folder/'stdout').read_text().strip()
    try:
        owner.archive(source);reference=PROJECT/'results/ssb_upload_native_001/HOST_REFERENCE.json';pins.append(descriptor(reference));ref=load(reference);files=[]
        for row in ref['files']:
            origin=checked(row['archive']);relative=origin.relative_to(PROJECT/'results/ssb_upload_native_001/host_reference')
            target=root/'host_overlay'/relative;atomic_bytes(target,origin.read_bytes());copy=root/'host_reference'/relative;atomic_bytes(copy,origin.read_bytes());files.append(dict(original=row['original'],archive=descriptor(copy)))
            checked(row['original']);pins.extend([row['original'],row['archive']])
        header=root/'host_overlay/include/udp_transport.h';before=header.read_text();anchor='        udp_transport(const char *_ip, int data_port, int control_port, int metadata_port)'
        assert before.count(anchor)==1
        after=before.replace(anchor,'        // TEST ONLY: ephemeral loopback ports; 30s model IPC timeout.\n        udp_transport(const char *ip,int control_peer)\n          : data_socket(ip,0,0),control_socket(ip,0,control_peer,30000000),metadata_socket(ip,0,0) {}\n'+anchor)
        atomic_bytes(header,after.encode());atomic_bytes(root/'HOST_HEADER_OVERLAY.diff',''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True))).encode())
        for row in files:
            pins.append(row['archive'])
            copy=root/'host_overlay'/Path(row['archive']['path']).relative_to(root/'host_reference')
            if copy!=header:pins.append(descriptor(copy))
        gxx=Path(shutil.which('g++')).resolve();pins.append(descriptor(gxx));pins.append(descriptor(header))
        for i,flag in enumerate(['-print-prog-name=cc1plus','-print-prog-name=as','-print-prog-name=collect2','-print-prog-name=ld','-print-file-name=libstdc++.so','-print-file-name=libubsan.so']):
            value=execute(f'support_{i}',[str(gxx),flag]);path=Path(value);pins.append(descriptor((path if path.is_absolute() else Path(shutil.which(value))).resolve()))
        client=root/'original_ssb_burst_client';wrapper=root/'source_archive/tests/native/ssb_burst_client.cpp';pins.append(descriptor(wrapper))
        execute('compile',[str(gxx),'-std=c++17','-O1','-g','-Wall','-Wextra','-fsanitize=undefined','-fno-sanitize-recover=all','-I',str(header.parent),str(wrapper),*[str(root/'host_overlay/lib'/name) for name in ['udp_transport.cpp','cmd_manager.cpp','streamer.cpp']],'-o',str(client)])
        atomic_json(root/'HOST_BURST_INPUT.json',dict(binary=descriptor(client),wrapper=descriptor(wrapper),original_reference=descriptor(reference),original_files=files,overlay_header=descriptor(header),diff=descriptor(root/'HOST_HEADER_OVERLAY.diff'),original_function_bodies_unmodified=True,bulk_send_has_no_added_pacing=True,receive_timeout_us=30000000,original_default_timeout_us=200000,physical_timeout_qualified=False,only_loopback_ephemeral_ports=True))
        for pin in pins:checked(pin)
        assert source_identity()==source
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        atomic_json(root/'RECEIPT.json',dict(status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS_ISOLATED_ORIGINAL_HOST_BURST_CLIENT_COMPILE',failure=failure,source_count=len(source),source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,partial_archive=descriptor(root/'runner/PARTIAL_ARCHIVE.json') if (root/'runner/PARTIAL_ARCHIVE.json').exists() else None,commands=commands,pins=pins,source_pre_post='UNCHANGED' if source_identity()==source else 'MISMATCH',new_fft_runs=0,new_synthesis_runs=0,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        if not failure and not stopped:atomic_json(PROJECT/'results/ssb_burst_validation_001/ACCEPTED_CLIENT.json',dict(receipt=descriptor(root/'RECEIPT.json'),input=descriptor(root/'HOST_BURST_INPUT.json')))
        owner.finish('STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS',failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
