"""New full observed assembly OOC; preserve raw timing and CDC findings."""
import fcntl
import os
from pathlib import Path
import re
import subprocess
import sys
from ..storage import PROJECT,load,checked,descriptor,atomic_bytes,atomic_json
from ..checkpoint import source_identity
from ..runner import admit,requested_stop
from ..processes import process_identity,publish_terminal


OBSERVATIONS=r'''
cd $root
set f [open EVENT_TIMING.tsv w];puts $f "family start end launch capture slack_ns"
set regs [get_cells -hier -filter {NAME =~ event_source/* && REF_NAME =~ FD*}]
set ds [get_pins -of_objects $regs -filter {REF_PIN_NAME == D}]
set qs [get_pins -of_objects $regs -filter {REF_PIN_NAME == Q}]
if {[llength $regs]<100 || [llength $ds]<100 || [llength $qs]<100} {error "event registers missing"}
foreach family {EVENT_INPUT EVENT_OUTPUT} {
 if {$family eq "EVENT_INPUT"} {
  set paths [get_timing_paths -from [get_clocks udp_model] -to $ds -max_paths 100 -nworst 1]
 } else {
  set paths [get_timing_paths -from $qs -to [get_clocks udp_model] -max_paths 100 -nworst 1]
 }
 if {[llength $paths]==0} {error "event family not timed"}
 foreach path $paths {
  puts $f "$family [get_property STARTPOINT_PIN $path] [get_property ENDPOINT_PIN $path] [get_property STARTPOINT_CLOCK $path] [get_property ENDPOINT_CLOCK $path] [get_property SLACK $path]"
 }
}
close $f
set f [open RAW_FAILING_PATHS.tsv w];puts $f "start end launch capture slack_ns"
foreach path [get_timing_paths -slack_lesser_than 0 -max_paths 1000 -nworst 1] {
 puts $f "[get_property STARTPOINT_PIN $path] [get_property ENDPOINT_PIN $path] [get_property STARTPOINT_CLOCK $path] [get_property ENDPOINT_CLOCK $path] [get_property SLACK $path]"
}
close $f
report_cdc -all_checks_per_endpoint -details -file CDC_ALL_ENDPOINTS.rpt
report_clocks -file MODEL_CLOCKS.rpt
report_clock_interaction -file CLOCK_INTERACTION.rpt
report_exceptions -file EXCEPTIONS.rpt
report_timing -delay_type max -max_paths 30 -nworst 1 -file SETUP_DETAILS.rpt
'''


def run(root,*,entry,started_ns,standby=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    if standby:owner.standby()
    source=source_identity();pins=[];failure=None;stopped=False;tool_result=None
    try:
        owner.archive(source);archive=root/'source_archive'
        from .legacy_rx_reference import archive_reference
        from .legacy_lifetime_synthesis import prepare_domains,observations_tcl
        refs=archive_reference(root);tools=Path('/home/lab609/Xilinx/Vivado/2022.2');vendor=[]
        for name in ['xpm_cdc','xpm_memory','xpm_fifo']:
            origin=tools/f'data/ip/xpm/{name}/hdl/{name}.sv';pin=descriptor(origin);pins.append(pin)
            target=root/'vendor_archive'/origin.name;atomic_bytes(target,checked(pin).read_bytes());vendor.append(target)
        rows,prepared=prepare_domains(root,archive,refs,vendor,owner.epoch);pins.extend(prepared)
        original=checked(rows[0]['script']);body=original.read_text();oldtop='legacy_lifetime_cdc_assembly';top='legacy_lifetime_observed_assembly'
        assert body.count('-top '+oldtop+' ')==1 and body.count(observations_tcl())==1
        body=body.replace('-top '+oldtop+' ','-top '+top+' ').replace(observations_tcl(),OBSERVATIONS)
        rtl=archive/'src/helix_isac/transport/rtl';extra=[rtl/'hrt_wire_event_csr.sv',rtl/(top+'.sv')]
        anchor='read_verilog -sv {'+str(rtl/(oldtop+'.sv'))+'}';assert body.count(anchor)==1
        body=body.replace(anchor,anchor+'\n'+'\n'.join('read_verilog -sv {'+str(p)+'}' for p in extra))
        pins.extend(descriptor(p) for p in extra)
        output=root/oldtop
        script=root/'synth_observed.tcl';atomic_bytes(script,body.encode());pins.append(descriptor(script))
        # Do not assume the old model WNS applies. No old scoped policy or new
        # timing exception is applied in this first mapped observation.
        atomic_json(root/'INPUT_BINDING.json',dict(top=top,base_method=descriptor(original),added_sources=[descriptor(p) for p in extra],
            clocks_ns=dict(udp_model=6.4,rx_model=6.4,rf_model=4.069),source_sha256=source,
            old_scoped_policy_applied=False,new_timing_exceptions=False,original_p3_input=False))
        folder=root/'tool';folder.mkdir();launcher=descriptor(tools/'bin/vivado');binary=descriptor(tools/'bin/unwrapped/lnx64.o/vivado');pins.extend([launcher,binary])
        argv=[launcher['path'],'-mode','batch','-nolog','-nojournal','-source',str(script)]
        atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(root),license_file='/home/lab609/.Xilinx/Xilinx.lic',explicit_child_environment=True))
        for pin in pins:checked(pin)
        owner.progress('VIVADO_NEW_OBSERVED_OOC')
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=root,env=dict(os.environ,XILINXD_LICENSE_FILE='/home/lab609/.Xilinx/Xilinx.lic'),stdin=subprocess.PIPE,stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='NEW_OBSERVED_ASSEMBLY_OOC',hardware_accessed=False)
                assert record['process_identity'];registry=PROJECT/f'state/runtime/PROCESS_OBSERVED_OOC_{child.pid}_{owner.epoch}.json'
                atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            code=child.wait();publish_terminal(record,registry,returncode=code)
        tool_result=dict(returncode=code,command=descriptor(folder/'COMMAND.json'),process=descriptor(folder/'PROCESS.json'),terminal=descriptor(folder/'PROCESS_TERMINAL.json'),stdout=descriptor(folder/'stdout'),stderr=descriptor(folder/'stderr'))
        if requested_stop(root,owner.epoch):raise InterruptedError('stopped at Vivado phase boundary')
        text=(folder/'stdout').read_text();assert code==0 and not re.search(r'(^|\n)ERROR:',text)
        assert (output/'BLACKBOXES.txt').read_text().strip()=='0'
        event=[line.split() for line in (output/'EVENT_TIMING.tsv').read_text().splitlines()[1:]]
        assert {row[0] for row in event}=={'EVENT_INPUT','EVENT_OUTPUT'} and all(row[3]==row[4]=='udp_model' for row in event)
        raw=[line.split() for line in (output/'RAW_FAILING_PATHS.tsv').read_text().splitlines()[1:]]
        util=(output/'UTILIZATION.rpt').read_text()
        def used(label):
            m=re.search(r'^\|\s*'+re.escape(label)+r'\s*\|\s*([0-9.]+)\s*\|',util,re.M);assert m,label;return float(m[1])
        cdc=(output/'CDC_ALL_ENDPOINTS.rpt').read_text();summary=[dict(rule=m[1],severity=m[2],count=int(m[3])) for m in re.finditer(r'^(CDC-\d+)\s+(Info|Warning|Critical)\s+(\d+)\s',cdc,re.M)]
        atomic_json(root/'LIFETIME_OBSERVED_SYNTH_QA.json',dict(status='MAPPED_NEW_OBSERVED_ASSEMBLY_RAW_MODEL_TIMING_REVIEW_REQUIRED',top=top,
            clb_luts=used('CLB LUTs*'),registers=used('CLB Registers'),block_ram_tiles=used('Block RAM Tile'),dsp=used('DSPs'),blackboxes=0,
            event_paths=len(event),event_input_min_slack_ns=min(float(r[-1]) for r in event if r[0]=='EVENT_INPUT'),
            event_output_min_slack_ns=min(float(r[-1]) for r in event if r[0]=='EVENT_OUTPUT'),raw_failing_paths_observed=len(raw),
            cdc_summary=summary,dcp=descriptor(output/'candidate_synth.dcp'),reports=[descriptor(p) for p in sorted(output.iterdir()) if p.suffix in ['.rpt','.tsv','.txt']],
            old_scoped_policy_applied=False,new_timing_exceptions=False,physical_clock_reset_io_or_pnr_qualified=False,hardware_accessed=False,rf_operations=0))
        for pin in pins:checked(pin)
        assert source_identity()==source
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'MAPPED_REVIEW_REQUIRED'
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_LIFETIME_OBSERVED_SYNTH_RECEIPT_V1',status=status,failure=failure,pins=pins,tool=tool_result,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,source_count=len(source),owned_processes_after=owner.others(),
            p3_dcp_opened=False,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0,new_synthesis_runs=1,new_xsim_runs=0,new_fft_runs=0,new_cb_tb_crc_evaluations=0))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
