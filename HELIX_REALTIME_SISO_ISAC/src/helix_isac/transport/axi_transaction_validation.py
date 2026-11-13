"""Owned new AXI engine checks. No physical bus, address allocation or RF."""
import fcntl
from pathlib import Path
import re,shutil,subprocess,sys
from collections import Counter
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json,atomic_bytes,sha256
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def run(root,*,entry,started_ns,synth=False,standby=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    if standby:owner.standby()
    commands,inputs,support=[],[],[];failure=binary=kernel=oracle=None;stopped=False
    toolroot=Path('/home/lab609/Xilinx/Vivado/2022.2');gcc=Path(shutil.which('gcc')).resolve();python=Path(sys.executable).resolve()
    tools={gcc.name:descriptor(gcc),python.name:descriptor(python)}
    for name in (['vivado'] if synth else ['xvhdl','xvlog','xelab','xsim']):
        tools[name]=descriptor(toolroot/'bin'/name);support.append(descriptor(toolroot/'bin/unwrapped/lnx64.o'/name))
    support.append(descriptor(toolroot/'data/xsim/xsim.ini'))
    def execute(name,argv):
        owner.check_stop();owner.progress(name)
        for pin in [*tools.values(),*support,*inputs]:checked(pin)
        if binary:checked(binary)
        if kernel:checked(kernel)
        stage=root/name;stage.mkdir();atomic_json(stage/'COMMAND.json',dict(argv=argv,cwd=str(root/'work')))
        with (stage/'stdout').open('xb') as out,(stage/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                child=subprocess.Popen(argv,cwd=root/'work',stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(stage),kind='HOST_AXI_TRANSACTION_CHECK',hardware_accessed=False)
                registry=PROJECT/f'state/runtime/PROCESS_AXT_{child.pid}_{owner.epoch}.json'
                atomic_json(stage/'PROCESS.json',record);atomic_json(registry,record)
            code=child.wait();publish_terminal(record,registry,returncode=code)
        row=dict(name=name,command=descriptor(stage/'COMMAND.json'),stdout=descriptor(stage/'stdout'),stderr=descriptor(stage/'stderr'),returncode=code,process=descriptor(stage/'PROCESS.json'),terminal=descriptor(stage/'PROCESS_TERMINAL.json'))
        commands.append(row)
        for pin in [*tools.values(),*support,*inputs]:checked(pin)
        if binary:checked(binary)
        if kernel:checked(kernel)
        output=(stage/'stdout').read_text(errors='replace')+'\n'+(stage/'stderr').read_text(errors='replace')
        if requested_stop(root,owner.epoch):raise InterruptedError('AXI engine stop at bounded stage')
        if code or re.search(r'(^|\n)(ERROR:|Fatal:|Error:|ERROR\s)',output):raise RuntimeError(name+': '+str(code)+'\n'+output[-2500:])
        return output
    try:
        owner.archive(source_identity());(root/'work').mkdir();archive=root/'source_archive';rtl=archive/'src/helix_isac/transport/rtl'
        if synth:
            script=root/'synth.tcl';script.write_text(_synth_script(root,rtl/'axi_transaction_engine.sv',owner.epoch))
            inputs.extend([descriptor(script),descriptor(rtl/'axi_transaction_engine.sv')])
            execute('synthesis',[str(toolroot/'bin/vivado'),'-mode','batch','-nolog','-nojournal','-source',str(script)])
            _analyze_synth(root);oracle=descriptor(root/'AXI_TRANSACTION_SYNTH_QA.json');return
        for name in ['cc1','collect2','as','ld','libubsan.so']:
            flag='-print-file-name=' if name=='libubsan.so' else '-print-prog-name='
            path=subprocess.check_output([str(gcc),flag+name],text=True).strip();support.append(descriptor(Path(shutil.which(path) if '/' not in path else path).resolve()))
        from .rx72_reference import REFERENCE_INPUTS
        name='fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/OFDM_DEMOD_AXI_LITE.vhd'
        origin=REPO/name;assert sha256(origin)==REFERENCE_INPUTS[name]
        target=root/'reference_archive'/name;atomic_bytes(target,origin.read_bytes())
        atomic_json(root/'REGISTER_REFERENCE.json',dict(original=descriptor(origin),archive=descriptor(target),full_fft_included=False,clock_converter_included=False))
        inputs.append(descriptor(target))
        execute('vhdl_compile',[str(toolroot/'bin/xvhdl'),'--2008',str(target)])
        sv=[rtl/'axi_transaction_engine.sv',rtl/'fft_config_guard.sv',rtl/'rxs1_register_frontend.sv',archive/'tests/rtl/axi_transaction_tb.sv']
        inputs.extend(descriptor(p) for p in sv)
        execute('rtl_compile',[str(toolroot/'bin/xvlog'),'--sv',*map(str,sv)])
        execute('elaborate',[str(toolroot/'bin/xelab'),'--relax','--debug','typical','--mt','2','work.axi_transaction_tb','--snapshot','axi_transaction_sim'])
        kernel=descriptor(root/'work/xsim.dir/axi_transaction_sim/xsimk')
        script=root/'simulate.tcl';script.write_text('run all\nquit\n');inputs.append(descriptor(script))
        output=execute('simulate',[str(toolroot/'bin/xsim'),'axi_transaction_sim','--tclbatch',str(script)])
        if 'RESULT PASS axi_transaction_tb' not in output:raise ValueError('AXI transaction simulation incomplete')
        native=archive/'src/helix_isac/transport/native';library=root/'axi_completion.so'
        files=[native/'axi_completion.c',native/'register_rpc_service.c']
        inputs.extend(descriptor(p) for p in [*files,native/'axi_completion.h',native/'register_rpc_service.h'])
        execute('c_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wconversion','-fsanitize=undefined','-fno-sanitize-recover=all','-fPIC','-shared',*map(str,files),'-o',str(library)])
        binary=descriptor(library);wrapper=root/'CHECK.py';driver=archive/'tests/axi_completion_checks.py'
        wrapper.write_text('import sys,runpy\n'+f'sys.path[:0]=[{str(archive/"src")!r},{str(archive/"tests")!r},{str(REPO)!r}]\n'+f'runpy.run_path({str(driver)!r},run_name="__main__")\n')
        inputs.extend([descriptor(wrapper),descriptor(driver)])
        execute('native_frozen_bank_consumption',[str(python),str(wrapper),str(library),str(root)])
        oracle=descriptor(root/'AXI_TRANSACTION_QA.json')
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS')
        atomic_json(root/'AXI_TRANSACTION_RECEIPT.json',dict(schema='HELIX_AXI_TRANSACTION_RECEIPT_V1',status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            commands=commands,tools=tools,tool_support=support,compile_inputs=inputs,binary=binary,simulation_kernel=kernel,oracle=oracle,
            owned_processes_after=owner.others(),synthesis_only=synth,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0,
            p3_dcp_opened=False,ps_mmio_frontend_integrated=False,physical_transport_or_25ms_qualified=False,
            new_fft_or_mac_simulations=0,new_cb_tb_crc_evaluations=0))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)


def _synth_script(root,source,epoch):
    return f'''set root {{{root}}}
proc gate {{phase}} {{
 global root
 puts "HELIX_PHASE $phase"
 if {{[file exists [file join $root STOP_REQUEST.json]]}} {{exit 0}}
 if {{[file exists {{{PROJECT}/state/runtime/STOP_ALL.json}}]}} {{
  set f [open {{{PROJECT}/state/runtime/STOP_ALL.json}} r];set d [read $f];close $f
  if {{[regexp {{requested_host_monotonic_ns[^0-9]*([0-9]+)}} $d -> n] && $n >= {epoch}}} {{exit 0}}
 }}
}}
gate before_read
read_verilog -sv {{{source}}}
gate before_synthesis
synth_design -mode out_of_context -top axi_transaction_engine -part xczu48dr-ffvg1517-2-e
gate after_synthesis
create_clock -name control_model -period 10 [get_ports clk]
report_utilization -file {{{root}/UTILIZATION.rpt}}
report_timing_summary -file {{{root}/TIMING.rpt}}
set f [open {{{root}/CELLS.tsv}} w];puts $f "NAME\\tREF_NAME"
foreach c [get_cells -hier] {{puts $f "[get_property NAME $c]\\t[get_property REF_NAME $c]"}}
close $f
set f [open {{{root}/BLACKBOXES.txt}} w];puts $f [llength [get_cells -hier -filter {{IS_BLACKBOX == 1}}]];close $f
write_checkpoint {{{root}/candidate_synth.dcp}}
gate complete
'''


def _analyze_synth(root):
    text=(root/'UTILIZATION.rpt').read_text()
    def used(label):
        match=re.search(r'^\|\s*'+re.escape(label)+r'\s*\|\s*([0-9.]+)\s*\|',text,re.M)
        if not match:raise ValueError('utilization '+label)
        value=float(match.group(1));return int(value) if value.is_integer() else value
    types=Counter(line.split('\t')[1] for line in (root/'CELLS.tsv').read_text().splitlines()[1:])
    assert (root/'BLACKBOXES.txt').read_text().strip()=='0'
    result=dict(status='RESOURCE_MAPPING_ONLY_PHYSICAL_UNQUALIFIED',clb_luts=used('CLB LUTs*'),logic_luts=used('LUT as Logic'),
        memory_luts=used('LUT as Memory'),registers=used('CLB Registers'),block_ram_tiles=used('Block RAM Tile'),dsp=used('DSPs'),
        cells=dict(types),blackboxes=0,dcp=descriptor(root/'candidate_synth.dcp'),utilization=descriptor(root/'UTILIZATION.rpt'),
        timing=descriptor(root/'TIMING.rpt'),cell_inventory=descriptor(root/'CELLS.tsv'),model_clock_period_ns=10,
        ps_frontend_or_targets_synthesized=False,place_route_performed=False,physical_reset_or_timing_qualified=False,
        hardware_accessed=False,rf_operations=0)
    atomic_json(root/'AXI_TRANSACTION_SYNTH_QA.json',result)
