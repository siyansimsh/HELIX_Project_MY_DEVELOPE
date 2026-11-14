"""Generate unique candidate LBM simulation IPs in a new result root."""
import fcntl,json,subprocess,sys
from pathlib import Path
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json,atomic_bytes
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop
from .synthesis import tcl_prologue

def run(root,*,entry,started_ns):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns);source=source_identity();pins=[];commands=[];failure=None;stopped=False
    try:
        owner.archive(source);(root/'work').mkdir();(root/'ip').mkdir();tool=Path('/home/lab609/Xilinx/Vivado/2022.2')
        pins.extend(descriptor(p) for p in [tool/'bin/vivado',tool/'bin/unwrapped/lnx64.o/vivado',Path(sys.executable).resolve()])
        protected=load(PROJECT/'results/lbm_rtl_validation_001/BASELINE.json')['references']
        for row in protected:pins.extend([row['original'],row['copy']])
        inherited=load(PROJECT/'results/ps_island_integrated_validation_001/GENERATED_PATH_DEVIATION_ROLLUP.json')['files'];pins.extend(row['descriptor'] for row in inherited)
        specs=[];base=REPO/'fpga/IP_REPO/5G_TESTBED/SSB_LBM/src'
        for old,name,kind in [('axis_data_fifo_0','helix_lbm_cdc','axis_data_fifo'),('axis_data_fifo_1','helix_lbm_store','axis_data_fifo'),('axis_broadcaster_0','helix_lbm_bcast','axis_broadcaster')]:
            original=descriptor(base/old/(old+'.xci'));pins.append(original)
            params=json.loads(checked(original).read_text())['ip_inst']['parameters']['component_parameters']
            keys=(['TDATA_NUM_BYTES','TID_WIDTH','TDEST_WIDTH','TUSER_WIDTH','FIFO_DEPTH','FIFO_MODE','IS_ACLK_ASYNC','HAS_TSTRB','HAS_TKEEP','HAS_TLAST','FIFO_MEMORY_TYPE'] if kind=='axis_data_fifo' else ['NUM_MI','M_TDATA_NUM_BYTES','S_TDATA_NUM_BYTES','TID_WIDTH','TDEST_WIDTH','M_TUSER_WIDTH','S_TUSER_WIDTH','HAS_TSTRB','HAS_TKEEP','HAS_TLAST','HAS_ACLKEN','M00_TDATA_REMAP','M01_TDATA_REMAP'])
            values={key:params[key][0]['value'] for key in keys};original_values=dict(values)
            if name=='helix_lbm_store':values['FIFO_DEPTH']='8192'
            specs.append(dict(original=original,module=name,ip=kind,version='2.0' if kind=='axis_data_fifo' else '1.1',original_parameters=original_values,parameters=values))
        atomic_json(root/'IP_SPEC.json',dict(cores=specs,store_depth_bytes=262144,reference_store_depth_bytes=8192,source_sha256=source,physical_qualified=False))
        body=tcl_prologue(root,owner.epoch)+'create_project -in_memory -part xczu48dr-fsvg1517-2-e\n'
        for row in specs:
            name=row['module'];body+='helix_phase before_create\ncreate_ip -name '+row['ip']+' -vendor xilinx.com -library ip -version '+row['version']+' -module_name '+name+' -dir {'+str(root/'ip')+'}\n'
            properties=' '.join('CONFIG.'+k+' {'+v+'}' for k,v in row['parameters'].items())
            body+='set_property -dict [list '+properties+'] [get_ips '+name+']\nset_property GENERATE_SYNTH_CHECKPOINT false [get_files -all {'+str(root/'ip'/name/(name+'.xci'))+'}]\n'
        body+='helix_phase before_generate\ngenerate_target simulation [get_ips]\nhelix_phase complete\nexit\n'
        script=root/'generate.tcl';atomic_bytes(script,body.encode());pins.extend([descriptor(script),descriptor(root/'IP_SPEC.json')])
        folder=root/'tool';folder.mkdir();argv=[str(tool/'bin/vivado'),'-mode','batch','-nojournal','-nolog','-source',str(script)]
        atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(root/'work'),identity_gate_before_exec=True))
        for pin in pins:checked(pin)
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop();gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=root/'work',stdin=subprocess.PIPE,stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_LBM_IP_SIMULATION_GENERATION',hardware_accessed=False);assert record['process_identity']
                registry=PROJECT/f'state/runtime/PROCESS_LBM_IP_{child.pid}_{owner.epoch}.json';atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            code=child.wait();publish_terminal(record,registry,returncode=code)
        commands.append(dict(returncode=code,**{k:descriptor(folder/f) for k,f in [('command','COMMAND.json'),('process','PROCESS.json'),('terminal','PROCESS_TERMINAL.json'),('stdout','stdout'),('stderr','stderr')]}));owner.check_stop()
        if code:raise RuntimeError((folder/'stdout').read_text()[-4000:]+'\n'+(folder/'stderr').read_text()[-1000:])
        generated=[];cores=[]
        for spec in specs:
            name=spec['module'];xci=root/'ip'/name/(name+'.xci');d=json.loads(xci.read_text())['ip_inst'];params=d['parameters']['component_parameters']
            assert all(params[k][0]['value']==v for k,v in spec['parameters'].items())
            outputs=[(xci.parent/d['gen_directory']).resolve(),(xci.parent/d['parameters']['runtime_parameters']['OUTPUTDIR'][0]['value']).resolve()]
            assert all(q.is_relative_to(root) for q in outputs)
            wrapper=next(q for q in (root/'ip'/name).rglob(name+'.v') if q.parent.name=='sim')
            cores.append(dict(module=name,xci=descriptor(xci),simulation=descriptor(wrapper),outputs=list(map(str,outputs))))
        generated=[descriptor(q) for q in sorted((root/'ip').rglob('*')) if q.is_file()]
        assert generated and not list(root.rglob('*.dcp'))
        for pin in pins:checked(pin)
        assert source_identity()==source
        atomic_json(root/'QA.json',dict(status='PASS_LBM_UNIQUE_SIM_IPS_8192_WORD_STORE',cores=cores,files=generated,ip_spec=descriptor(root/'IP_SPEC.json'),all_generated_outputs_in_result_root=True,original_references_and_23_inherited_files_unchanged=True,physical_qualified=False))
    except BaseException as error:failure=f'{type(error).__name__}: {error}';stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS'
        atomic_json(root/'RECEIPT.json',dict(status=status,failure=failure,source_count=len(source),source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,pins=pins,commands=commands,new_ip_generation_runs=len(commands),new_synthesis_runs=0,new_fft_runs=0,original_p3_opened=False,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        if not failure and not stopped:atomic_json(PROJECT/'results/lbm_rtl_validation_001/ACCEPTED_IP.json',dict(receipt=descriptor(root/'RECEIPT.json'),qa=descriptor(root/'QA.json')))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
