"""Host-only Vivado execution and cooperative Tcl phase boundaries."""
import fcntl
from pathlib import Path
import re
import subprocess
import time
from ..storage import PROJECT,atomic_bytes,atomic_json,descriptor,checked,load
from ..processes import process_identity,publish_terminal
from ..runner import requested_stop

TOOLROOT=Path('/home/lab609/Xilinx/Vivado/2022.2')


def tcl_prologue(root,epoch,*,standby_after_read=False):
    # An in-progress synth_design is allowed to finish naturally. The next
    # phase is gated, without killing Vivado or assuming a timed-out wait exited.
    return '''set_param general.maxThreads 2
proc helix_stop {} {
 set requested [file exists {%s/STOP_REQUEST.json}]
 if {[file exists {%s}]} {
  set f [open {%s} r];set value [read $f];close $f
  if {[regexp {requested_host_monotonic_ns[^0-9]*([0-9]+)} $value -> ns] && $ns >= %d} {set requested 1}
 }
 return $requested
}
proc helix_phase {name} {
 set f [open {%s/TCL_PHASE.txt} w];puts $f $name;close $f
 puts "HELIX_PHASE $name"
 if {[helix_stop]} {
  set f [open {%s/STOPPED_AT_TCL.txt} w];puts $f $name;close $f
  puts "HELIX_STOPPED_BEFORE $name";exit 0
 }
}
proc helix_after_read {} {
 helix_phase after_read
 if {%d} {
  set f [open {%s/READ_STANDBY_READY.txt} w];puts $f "SOURCES_READ_NO_SYNTHESIS";close $f
  for {set n 0} {$n < 3000} {incr n} {
   helix_phase before_synthesis
   if {[file exists {%s/CONTINUE_AFTER_READ}]} {return}
   after 20
  }
  error "bounded source-read inspection deadline"
 }
}
helix_phase setup
''' % (root,PROJECT/'state/runtime/STOP_ALL.json',PROJECT/'state/runtime/STOP_ALL.json',epoch,root,root,int(standby_after_read),root,root)


def execute(owner,body,inputs):
    root=owner.root;stage=root/'tool';stage.mkdir()
    tool={name:descriptor(path) for name,path in dict(launcher=TOOLROOT/'bin/vivado',binary=TOOLROOT/'bin/unwrapped/lnx64.o/vivado').items()}
    script=root/'synth.tcl';atomic_bytes(script,body.encode())
    argv=[tool['launcher']['path'],'-mode','batch','-nolog','-nojournal','-source',str(script)]
    atomic_json(stage/'COMMAND.json',dict(argv=argv,cwd=str(root)))
    record=None;code=None;failure=None
    try:
        for pin in [*inputs,*tool.values()]:checked(pin)
        owner.progress('VIVADO')
        with (stage/'stdout').open('xb') as out,(stage/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX)
                if requested_stop(root,owner.epoch):raise InterruptedError('stop before Vivado admission')
                child=subprocess.Popen(argv,cwd=root,stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(stage),kind='HOST_VIVADO_SYNTHESIS',hardware_accessed=False)
                registry=PROJECT/f'state/runtime/PROCESS_VIVADO_{child.pid}_{owner.epoch}.json'
                atomic_json(stage/'PROCESS.json',record);atomic_json(registry,record)
            code=child.wait();publish_terminal(record,registry,returncode=code)
        for pin in [*inputs,*tool.values()]:checked(pin)
        output=(stage/'stdout').read_text(errors='replace')+'\n'+(stage/'stderr').read_text(errors='replace')
        if code or re.search(r'(^|\n)ERROR:',output):raise RuntimeError('Vivado failed; inspect pinned stdout/stderr')
    except BaseException as error:failure=f'{type(error).__name__}: {error}'
    stopped=requested_stop(root,owner.epoch)
    return dict(status='FAILED' if failure and not failure.startswith('InterruptedError:') else ('STOPPED_BY_REQUEST' if stopped else 'TOOL_COMPLETED'),failure=failure,
        command=descriptor(stage/'COMMAND.json'),tcl=descriptor(script),tools=tool,returncode=code,
        stdout=descriptor(stage/'stdout') if (stage/'stdout').exists() else None,stderr=descriptor(stage/'stderr') if (stage/'stderr').exists() else None,
        process=descriptor(stage/'PROCESS.json') if record else None,terminal=descriptor(stage/'PROCESS_TERMINAL.json') if record else None)


def reports(root,checkpoint):
    return f'''helix_phase before_reports
report_clocks -file {{{root}/MODEL_CLOCKS.rpt}}
report_cdc -details -file {{{root}/CDC_REVIEW.rpt}}
report_timing_summary -file {{{root}/SYNTH_TIMING.rpt}}
report_utilization -hierarchical -file {{{root}/UTILIZATION.rpt}}
set f [open {{{root}/BLACKBOXES.txt}} w]
set boxes [get_cells -hier -filter {{IS_BLACKBOX == 1}}]
puts $f [llength $boxes];foreach c $boxes {{puts $f $c}};close $f
if {{[llength $boxes] != 0}} {{error "full resource claim requires no black boxes"}}
set f [open {{{root}/RAM_COUNT.txt}} w];puts $f [llength [get_cells -hier -filter {{REF_NAME =~ RAMB*}}]];close $f
set f [open {{{root}/CELL_INVENTORY.tsv}} w];puts $f "cell type init"
foreach c [get_cells -hier] {{puts $f "$c [get_property REF_NAME $c] [get_property -quiet INIT $c]"}};close $f
helix_phase before_checkpoint
write_checkpoint -force {{{root}/{checkpoint}}}
helix_phase complete
exit 0
'''
