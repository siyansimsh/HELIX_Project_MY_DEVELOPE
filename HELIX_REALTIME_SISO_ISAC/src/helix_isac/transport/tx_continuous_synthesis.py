"""Map the qualified TCC1 RF core; single-clock OOC synthesis only."""
from pathlib import Path
import fcntl,os,re,subprocess,sys
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop
from .synthesis import tcl_prologue


def run(root,*,entry,started_ns,control=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns);source=source_identity()
    pins=[];inputs=[];commands=[];failure=None;stopped=False;invoked=False
    try:
        owner.archive(source)
        rtl=root/'source_archive/src/helix_isac/transport/rtl/helix_tx_continuous_owner.sv'
        publication_dir='tx_continuous_reset_validation_001'if control else 'tx_continuous_validation_001'
        publication=load(PROJECT/'results'/publication_dir/'ACCEPTED_UNITS.json')
        unit=load(checked(publication['receipt']));qa=load(checked(publication['qa']))
        assert unit['status']=='PASS'
        assert (qa['instances']==26 and len(qa['banks'])==35 and len(qa['reset_probes'])==16)if control else len(qa['cases'])==35
        compiled=[p for p in unit['compile_inputs']if p['path'].endswith('/rtl/helix_tx_continuous_owner.sv')]
        assert len(compiled)==1 and checked(compiled[0]).read_bytes()==rtl.read_bytes()
        pins.extend([publication['receipt'],publication['qa']])
        files=[rtl]
        if control:
            for name in ['tx_continuous_command_port.sv','tx_continuous_control.sv']:
                path=root/'source_archive/src/helix_isac/transport/rtl'/name
                compiled=[pin for pin in unit['compile_inputs']if pin['path'].endswith('/rtl/'+name)]
                assert len(compiled)==1 and checked(compiled[0]).read_bytes()==path.read_bytes();files.append(path)
            binding=load(checked(qa['input']));pins.append(binding['vendor_xpm'])
            vendor=root/'vendor_xpm_cdc.sv';atomic_bytes(vendor,checked(binding['vendor_xpm']).read_bytes());files.insert(0,vendor)
        tool=Path('/home/lab609/Xilinx/Vivado/2022.2')
        pins.extend(descriptor(p)for p in [tool/'bin/vivado',tool/'bin/unwrapped/lnx64.o/vivado',Path(sys.executable).resolve()])
        lic=load(PROJECT/'results/sdfec_license_diagnostic_002/LICENSE_DIAGNOSTIC.json')['license_file']
        checked(lic);pins.append(lic)
        part='xczu48dr-fsvg1517-2-e'
        top='tx_continuous_control'if control else 'helix_tx_continuous_owner'
        clock_setup='create_clock -name rf_model -period 4.069 [get_ports '+('rf_clk'if control else 'clk')+']\n'
        if control:clock_setup+='create_clock -name ctrl_model -period 10.000 [get_ports ctrl_clk]\n'
        read_sources=''.join('read_verilog -sv {'+str(path)+'}\n'for path in files)
        extra_metrics=''
        if control:extra_metrics='''set ctrl_paths [get_timing_paths -from [get_clocks ctrl_model] -to [get_clocks ctrl_model] -max_paths 1 -delay_type max]
set ctrl_slack [get_property SLACK $ctrl_paths]
set all_slack [get_property SLACK [get_timing_paths -max_paths 1 -delay_type max]]
report_timing -from [get_clocks ctrl_model] -to [get_clocks ctrl_model] -max_paths 10 -file CTRL_TIMING.rpt
'''
        body=tcl_prologue(root,owner.epoch)+f'''helix_phase before_read
{read_sources}
helix_phase before_synthesis
synth_design -top {top} -part {part} -mode out_of_context -flatten_hierarchy none
{clock_setup}
helix_phase before_reports
report_utilization -file UTILIZATION.rpt
report_timing_summary -file TIMING.rpt
report_cdc -details -file CDC.rpt
set boxes [llength [get_cells -quiet -hier -filter {{IS_BLACKBOX == 1}}]]
if {{$boxes != 0}} {{error "TCC1 blackboxes"}}
set paths [get_timing_paths -from [get_clocks rf_model] -to [get_clocks rf_model] -max_paths 1 -delay_type max]
if {{[llength $paths] != 1}} {{error "TCC1 missing internal timing path"}}
set slack [get_property SLACK $paths]
report_timing -from [get_clocks rf_model] -to [get_clocks rf_model] -max_paths 10 -file RF_TIMING.rpt
{extra_metrics}
set f [open SYNTH_METRICS.json w]
puts $f [format {{\u007b"blackboxes":%d,"wns_ns":%.6f{',"ctrl_wns_ns":%.6f,"all_clock_wns_ns":%.6f'if control else ''}\u007d}} $boxes $slack {'$ctrl_slack $all_slack'if control else ''}]
close $f
set f [open CELLS.tsv w]
foreach c [get_cells -hier -filter {{IS_PRIMITIVE == 1}}] {{puts $f "$c\\t[get_property REF_NAME $c]\\t[get_property -quiet INIT $c]"}}
close $f
helix_phase before_checkpoint
write_checkpoint candidate_synth.dcp
helix_phase complete
exit 0
'''
        script=root/'synthesis.tcl';atomic_bytes(script,body.encode());inputs.extend(descriptor(path)for path in files+[script])
        folder=root/'tool';folder.mkdir();argv=[str(tool/'bin/vivado'),'-mode','batch','-nojournal','-nolog','-source',str(script)]
        atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(root),explicit_child_license_file=lic['path'],physical_access=False))
        for pin in pins+inputs:checked(pin)
        owner.check_stop();owner.progress('TCC1_RF_CORE_OOC_SYNTHESIS')
        with(folder/'stdout').open('xb')as out,(folder/'stderr').open('xb')as err:
            with(PROJECT/'state/runtime/.operation.lock').open('a')as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=root,env=dict(os.environ,XILINXD_LICENSE_FILE=lic['path']),stdin=subprocess.PIPE,stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='TCC1_RF_CORE_OOC',hardware_accessed=False)
                assert record['process_identity'];registry=PROJECT/f'state/runtime/PROCESS_TCC1_OOC_{child.pid}_{owner.epoch}.json'
                atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);invoked=True
                child.stdin.write(b'G');child.stdin.close()
            code=child.wait();publish_terminal(record,registry,returncode=code)
        commands.append(dict(name='synthesis',returncode=code,**{k:descriptor(folder/f)for k,f in [('command','COMMAND.json'),('process','PROCESS.json'),('terminal','PROCESS_TERMINAL.json'),('stdout','stdout'),('stderr','stderr')]}))
        if requested_stop(root,owner.epoch):raise InterruptedError('cooperative synthesis stop')
        log=(folder/'stdout').read_text(errors='replace')
        if code or re.search(r'(^|\n)ERROR:',log):raise RuntimeError('TCC1 synthesis failed; inspect actual tool log')
        metrics=load(root/'SYNTH_METRICS.json');assert metrics['blackboxes']==0
        outputs=[descriptor(root/n)for n in ['UTILIZATION.rpt','TIMING.rpt','RF_TIMING.rpt','CDC.rpt','CELLS.tsv','SYNTH_METRICS.json','candidate_synth.dcp']+(['CTRL_TIMING.rpt']if control else [])]
        atomic_json(root/'QA.json',dict(status='MAPPED_TCC1_COHERENT_CONTROL_OOC_REVIEW_REQUIRED'if control else 'MAPPED_TCC1_RF_CORE_OOC_SYNTH_ONLY',part=part,clock_model_ns=4.069,
            metrics=metrics,model_synthesis_timing_met=metrics['wns_ns']>=0 and not control,
            rf_internal_synthesis_timing_met=metrics['wns_ns']>=0,
            ctrl_internal_synthesis_timing_met=metrics.get('ctrl_wns_ns',0)>=0 if control else None,
            whole_wrapper_timing_qualified=False,
            metric_wns_scope='RF-to-RF internal paths'if control else 'single RF clock',ctrl_clock_model_ns=10.0 if control else None,
            control_wrapper_mapped=control,async_clock_constraints_reviewed=False,
            outputs=outputs,qualified_unit_receipt=publication['receipt'],
            place_route_run=False,io_delays_defined=False,coherent_cdc_qualified=False,
            physical_or_rf_qualified=False,original_p3_opened=False,hardware_accessed=False,rf_operations=0))
        for pin in pins+inputs:checked(pin)
        assert source_identity()==source
    except BaseException as e:
        failure=f'{type(e).__name__}: {e}'
        stopped=isinstance(e,(InterruptedError,SystemExit))and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST'if stopped else 'FAILED'if failure else 'PASS'
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_TCC1_RF_CORE_OOC_V1',status=status,failure=failure,
            commands=commands,pins=pins,compile_inputs=inputs,source_count=len(source),
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json')if(root/'SOURCE_ARCHIVE.json').exists()else None,
            qa=descriptor(root/'QA.json')if(root/'QA.json').exists()else None,
            source_pre_post=source_identity()==source,new_synthesis_runs=int(invoked),new_ip_generation_runs=0,
            original_p3_opened=False,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0,
            owned_processes_after=owner.others()))
        if status=='PASS':atomic_json(PROJECT/'results'/('tx_continuous_reset_validation_001'if control else 'tx_continuous_validation_001')/'ACCEPTED_OOC.json',dict(receipt=descriptor(root/'RECEIPT.json'),qa=descriptor(root/'QA.json')))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
