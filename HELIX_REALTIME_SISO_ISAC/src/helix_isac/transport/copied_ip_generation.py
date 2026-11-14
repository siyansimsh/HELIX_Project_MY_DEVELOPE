"""Generate isolated copies of retained PS/FCG converters, without synthesis."""
import fcntl,subprocess,sys
from pathlib import Path
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop
from .synthesis import tcl_prologue
from .ip_copy import isolated_xci,verify_isolated_xci


def run(root,*,entry,started_ns):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    sources=source_identity();pins=[];inputs=[];commands=[];failure=None;stopped=False;copies=[]
    try:
        owner.archive(sources);(root/'work').mkdir()
        bpin=descriptor(PROJECT/'results/ps_axi128_validation_001/ACCEPTED_IP.json');b=load(checked(bpin));g=load(checked(b['generated']))
        pins.extend([bpin,b['receipt'],b['qa'],b['generated']]);pins.extend(g['files'])
        originals=[checked(g['cores'][name]['xci']) for name in ['helix_ps128_dw','helix_ps128_pc']]
        cfgpin=descriptor(PROJECT/'results/fft_config_ip_001/FFT_CONFIG_IP_RECEIPT.json');cfg=load(checked(cfgpin));pins.append(cfgpin);pins.extend(cfg['outputs'])
        originals.append(checked(next(pin for pin in cfg['outputs'] if pin['path'].endswith('/helix_fft_cfg_cc.xci'))))
        inherited=descriptor(PROJECT/'results/ps_island_integrated_validation_001/GENERATED_PATH_DEVIATION_ROLLUP.json');pins.append(inherited)
        protected=[row['descriptor'] for row in load(checked(inherited))['files']];assert len(protected)==23;pins.extend(protected)
        escaped=PROJECT/'fft_cfg_ip.gen';before={str(path.relative_to(escaped)):descriptor(path) for path in escaped.rglob('*') if path.is_file()}
        for original in originals:
            copied=isolated_xci(original,root/'ip_copy'/original.stem/original.name,root);copies.append(copied)
            pins.extend([copied['original'],copied['preimage']])
        atomic_json(root/'COPY_BINDINGS.json',copies);inputs.append(descriptor(root/'COPY_BINDINGS.json'))
        tool=Path('/home/lab609/Xilinx/Vivado/2022.2')
        pins.extend(descriptor(path) for path in [tool/'bin/vivado',tool/'bin/unwrapped/lnx64.o/vivado',Path(sys.executable).resolve()])
        body=tcl_prologue(root,owner.epoch)+'create_project -in_memory -part xczu48dr-fsvg1517-2-e\n'
        for row in copies:
            path=row['copy']['path'];body+='helix_phase before_read_ip\nread_ip {'+path+'}\nset_property GENERATE_SYNTH_CHECKPOINT false [get_files {'+path+'}]\n'
        body+='helix_phase before_generate\ngenerate_target synthesis [get_ips]\nhelix_phase after_generate\n'
        body+='set f [open {'+str(root/'TOOL_FILES.tsv')+'} w]\nforeach ip [get_ips] {foreach file [get_files -all -of_objects $ip] {puts $f "[get_property NAME $ip]\\t[get_property NAME $file]"}}\nclose $f\nhelix_phase complete\nexit\n'
        script=root/'generate.tcl';atomic_bytes(script,body.encode());inputs.append(descriptor(script))
        folder=root/'tool';folder.mkdir();argv=[str(tool/'bin/vivado'),'-mode','batch','-nojournal','-nolog','-source',str(script)]
        atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(root/'work'),identity_gate_before_exec=True))
        for pin in pins+inputs:checked(pin)
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=root/'work',stdin=subprocess.PIPE,stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_COPIED_CONVERTER_GENERATION',hardware_accessed=False);assert record['process_identity']
                registry=PROJECT/f'state/runtime/PROCESS_COPIED_IP_{child.pid}_{owner.epoch}.json';atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record)
                child.stdin.write(b'G');child.stdin.close()
            code=child.wait();publish_terminal(record,registry,returncode=code)
        commands.append(dict(returncode=code,**{key:descriptor(folder/file) for key,file in [('command','COMMAND.json'),('process','PROCESS.json'),('terminal','PROCESS_TERMINAL.json'),('stdout','stdout'),('stderr','stderr')]}))
        owner.check_stop();assert code==0
        verified=[verify_isolated_xci(row,root) for row in copies];generated=[]
        for row in copies:
            path=Path(row['copy']['path']);files=[file for file in path.parent.rglob('*') if file.is_file() and file not in [path,Path(row['preimage']['path'])]]
            assert any(file.suffix=='.v' and file.parent.name=='synth' for file in files),'missing generated synthesis wrapper'
            generated.extend(descriptor(file) for file in sorted(files))
        assert generated and not list(root.rglob('*.dcp'))
        assert {str(path.relative_to(escaped)):descriptor(path) for path in escaped.rglob('*') if path.is_file()}==before
        for pin in pins+inputs:checked(pin)
        assert source_identity()==sources
        atomic_json(root/'QA.json',dict(status='PASS_THREE_COPIED_CONVERTERS_OUTPUT_CONTAINMENT',copies=copies,verified=verified,
            generated_files=generated,all_generated_files_in_result_root=True,original_generated_outputs_and_23_prior_post_hashes_unchanged=True,
            escaped_directory_inventory_unchanged=True,escaped_directory_before=before,component_parameters_unchanged=True,
            tool_files=descriptor(root/'TOOL_FILES.tsv'),source_count=len(sources),new_ip_generation_runs=1,copied_converter_count=3,
            new_synthesis_runs=0,original_p3_opened=False,hardware_accessed=False,rf_operations=0))
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS'
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_COPIED_CONVERTER_GENERATION_V1',status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,source_count=len(sources),pins=pins,inputs=inputs,commands=commands,
            qa=descriptor(root/'QA.json') if (root/'QA.json').exists() else None,new_ip_generation_runs=len(commands),new_synthesis_runs=0,
            original_p3_opened=False,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        if not failure:atomic_json(PROJECT/'results/ps_mount_cdc_validation_001/ACCEPTED_COPIED_IP.json',dict(receipt=descriptor(root/'RECEIPT.json'),qa=descriptor(root/'QA.json')))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
