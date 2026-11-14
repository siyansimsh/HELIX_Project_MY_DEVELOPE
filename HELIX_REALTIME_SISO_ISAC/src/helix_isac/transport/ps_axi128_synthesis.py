"""Synthesize the new guarded AXI128 entry using copied generated IP only."""
import fcntl,re,subprocess,sys,time
from pathlib import Path
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json,atomic_bytes
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop
from .ip_copy import isolated_xci,verify_isolated_xci


def run(root,*,entry,started_ns):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    sources=source_identity();commands=[];pins=[];inputs=[];failure=None;stopped=False
    tool=Path('/home/lab609/Xilinx/Vivado/2022.2')
    def command(name,argv):
        nonlocal stopped
        owner.check_stop();owner.progress(name)
        for p in pins+inputs:checked(p)
        folder=root/name;folder.mkdir();atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(root/'work'),identity_gate_before_exec=True))
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=root/'work',stdin=subprocess.PIPE,stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_PS_AXI128_SYNTH',hardware_accessed=False)
                assert record['process_identity'];registry=PROJECT/f'state/runtime/PROCESS_PS_AXI128_SYNTH_{child.pid}_{owner.epoch}.json'
                atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            reason=None;deadline=time.monotonic()+180
            while child.poll() is None:
                if reason is None and (requested_stop(root,owner.epoch) or time.monotonic()>=deadline):
                    stopped=requested_stop(root,owner.epoch);reason='operator' if stopped else 'deadline'
                    atomic_bytes(root/'work/BRIDGE_EXIT',b'cooperative PS control stop\n')
                    atomic_json(root/'GROUP_STOP.json',dict(reason=reason))
                time.sleep(.01)
            code=child.wait();publish_terminal(record,registry,returncode=code)
        row=dict(name=name,returncode=code,**{k:descriptor(folder/f) for k,f in [('command','COMMAND.json'),('process','PROCESS.json'),('terminal','PROCESS_TERMINAL.json'),('stdout','stdout'),('stderr','stderr')]})
        commands.append(row)
        if stopped:raise InterruptedError('PS control stop')
        output=checked(row['stdout']).read_text(errors='replace')+'\n'+checked(row['stderr']).read_text(errors='replace')
        if reason or code or re.search(r'(^|\n)(ERROR:|Fatal:|Error:)',output):raise RuntimeError(name+': '+output[-2500:])
    try:
        owner.archive(sources);(root/'work').mkdir();archive=root/'source_archive'
        b=load(PROJECT/'results/ps_axi128_validation_001/ACCEPTED_IP.json');g=load(checked(b['generated']));pins.extend([b['receipt'],b['qa'],b['generated']])
        for pin in g['files']:checked(pin)
        originals=[];copies=[];copy_bindings=[]
        for module in ['helix_ps128_dw','helix_ps128_pc']:
            xci=checked(g['cores'][module]['xci']);destination=root/'ip_copy'/module/(module+'.xci')
            binding=isolated_xci(xci,destination,root);copy_bindings.append(binding)
            copies.append(destination);originals.append(xci);pins.extend([binding['original'],binding['preimage']])
        for f in [tool/'bin/vivado',tool/'bin/unwrapped/lnx64.o/vivado',Path(sys.executable).resolve()]:pins.append(descriptor(f))
        rtl=archive/'src/helix_isac/transport/rtl';files=[rtl/n for n in ['legacy_domain_reset_release.sv','ps_control_fabric.sv','axi_aperture_guard.sv','ps_axi128_entry.sv']]
        script=root/'synthesis.tcl'
        text='create_project -in_memory -part xczu48dr-fsvg1517-2-e\nset_property XPM_LIBRARIES {XPM_CDC} [current_project]\n'
        for xci in copies:
            text+='read_ip {'+str(xci)+'}\nset_property GENERATE_SYNTH_CHECKPOINT false [get_files {'+str(xci)+'}]\n'
        text+='generate_target synthesis [get_ips]\n'
        text+=''.join('read_verilog -sv {'+str(f)+'}\n' for f in files)
        text+="synth_design -top ps_axi128_entry -mode out_of_context -part xczu48dr-fsvg1517-2-e -generic {BASE_VALID=1 BASE_ADDR=40'h00B0020000}\n"
        text+='create_clock -name ps -period 10.000 [get_ports ps_clk]\ncreate_clock -name ctrl -period 6.400 [get_ports ctrl_clk]\n'
        for cmd,name in [('write_checkpoint -force','ENTRY.dcp'),('report_utilization -file','UTILIZATION.rpt'),('report_timing_summary -file','TIMING.rpt'),('report_cdc -details -file','CDC.rpt')]:text+=cmd+' {'+str(root/name)+'}\n'
        text+='set f [open {'+str(root/'BLACKBOXES.txt')+'} w]\nforeach c [get_cells -quiet -hier -filter {IS_BLACKBOX == 1}] {puts $f $c}\nclose $f\n'
        text+='set f [open {'+str(root/'CELLS.tsv')+'} w]\nforeach c [get_cells -hier -filter {IS_PRIMITIVE == 1}] {puts $f "$c [get_property REF_NAME $c]"}\nclose $f\nexit\n'
        atomic_bytes(script,text.encode());inputs.extend(descriptor(f) for f in files+[script])
        command('synthesis',[str(tool/'bin/vivado'),'-mode','batch','-nojournal','-nolog','-source',str(script)])
        assert not (root/'BLACKBOXES.txt').read_text().strip()
        utilization=(root/'UTILIZATION.rpt').read_text()
        def used(label):
            m=re.search(r'^\|\s*'+re.escape(label)+r'\*?\s*\|\s*([0-9.]+)\s*\|',utilization,re.M);assert m,label
            return int(float(m[1]))
        for pin in pins+inputs+g['files']:checked(pin)
        copied_outputs=[verify_isolated_xci(binding,root) for binding in copy_bindings]
        assert source_identity()==sources
        atomic_json(root/'QA.json',dict(status='PASS_AXI128_ENTRY_OOC_RESOURCE_SYNTHESIS_PHYSICAL_UNQUALIFIED',
            clb_luts=used('CLB LUTs'),registers=used('CLB Registers'),blackboxes=0,bram=used('Block RAM Tile'),dsps=used('DSPs'),
            dcp=descriptor(root/'ENTRY.dcp'),timing=descriptor(root/'TIMING.rpt'),cdc=descriptor(root/'CDC.rpt'),utilization=descriptor(root/'UTILIZATION.rpt'),cells=descriptor(root/'CELLS.tsv'),
            original_ip_files_unchanged=True,test_only_base=0xb0020000,physical_base_assigned=False,formal_soc_mounted=False,
            copied_ip_bindings=copy_bindings,copied_ip_outputs=copied_outputs,output_root_contained=True,
            downstream_axm_hwe_synthesized=False,physical_cdc_reset_io_or_timing_qualified=False,hardware_accessed=False,rf_operations=0))
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=stopped or isinstance(error,(SystemExit,InterruptedError)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS'
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_PS_AXI128_ENTRY_SYNTHESIS_V1',status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            source_count=len(sources),commands=commands,pins=pins,compile_inputs=inputs,
            qa=descriptor(root/'QA.json') if (root/'QA.json').exists() else None,owned_processes_after=owner.others(),
            new_synthesis_runs=1,p3_dcp_opened=False,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
