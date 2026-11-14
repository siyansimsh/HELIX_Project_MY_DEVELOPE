"""Owned PS decode/CDC validation with actual AXM, HWE and ISQ1 registers."""
import fcntl
import re
import subprocess
import sys
import time
from pathlib import Path
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json,atomic_bytes
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def reference_schema(root):
    """Read reference architecture only; never allocate an apparent free base."""
    bd=REPO/'HELIX/HELIX.srcs/sources_1/bd/design_1/design_1.bd'
    pin=descriptor(bd);d=load(checked(pin))['design']
    segments=d['addressing']['/zynq_ultra_ps_e_0']['address_spaces']['Data']['segments']
    ps=d['components']['zynq_ultra_ps_e_0']['parameters']
    count=d['components']['axi_interconnect_7']['parameters']['NUM_MI']['value']
    clocks={name:v for name,v in d['nets'].items() if any(s in name for s in ['pl_clk','s_axis_aclk1_1','MTS_Block_clk_out3'])}
    atomic_json(root/'REFERENCE_SCHEMA.json',dict(schema='HELIX_PS_REFERENCE_SCHEMA_V1',bd=pin,
        design_info=d['design_info'],ps_hpm1_data_width=int(ps['PSU__MAXIGP1__DATA_WIDTH']['value']),
        interconnect_outputs=int(count),ps_data_segments=segments,clock_nets=clocks,
        physical_axm_base=None,physical_hwe_base=None,reference_architecture_only=True,
        deployed_boot_identity_proven=False,new_physical_segment_allocated=False))
    return pin


def run(root,*,entry,started_ns,standby=False,synth=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    if standby:owner.standby()
    sources=source_identity();commands=[];pins=[];inputs=[];kernel=None;failure=None;stopped=False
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
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_PS_CONTROL',hardware_accessed=False)
                assert record['process_identity'];registry=PROJECT/f'state/runtime/PROCESS_PS_CTRL_{child.pid}_{owner.epoch}.json'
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
        pins.append(reference_schema(root));pins.append(descriptor(Path(sys.executable).resolve()))
        for name in (['vivado'] if synth else ['xvlog','xelab','xsim']):
            pins.extend([descriptor(tool/'bin'/name),descriptor(tool/'bin/unwrapped/lnx64.o'/name)])
        pins.append(descriptor(tool/'data/xsim/xsim.ini'))
        if synth:
            rtl=archive/'src/helix_isac/transport/rtl';schema=load(root/'REFERENCE_SCHEMA.json')
            part=schema['design_info']['device'];assert part=='xczu48dr-fsvg1517-2-e'
            files=[rtl/'legacy_domain_reset_release.sv',rtl/'ps_control_fabric.sv']
            script=root/'synthesis.tcl'
            atomic_bytes(script,('create_project -in_memory -part '+part+'\nset_property XPM_LIBRARIES {XPM_CDC} [current_project]\n'+
                ''.join('read_verilog -sv {'+str(p)+'}\n' for p in files)+
                'synth_design -top ps_control_fabric -mode out_of_context -part '+part+'\n'+
                'create_clock -name ps -period 10.000 [get_ports ps_clk]\ncreate_clock -name ctrl -period 6.400 [get_ports ctrl_clk]\n'+
                'write_checkpoint -force {'+str(root/'FABRIC.dcp')+'}\n'+
                'report_utilization -file {'+str(root/'UTILIZATION.rpt')+'}\n'+
                'report_timing_summary -file {'+str(root/'TIMING.rpt')+'}\n'+
                'report_cdc -details -file {'+str(root/'CDC.rpt')+'}\n'+
                'set f [open {'+str(root/'BLACKBOXES.txt')+'} w]\nforeach c [get_cells -quiet -hier -filter {IS_BLACKBOX == 1}] {puts $f $c}\nclose $f\n'+
                'set f [open {'+str(root/'CELLS.tsv')+'} w]\nforeach c [get_cells -hier -filter {IS_PRIMITIVE == 1}] {puts $f "$c [get_property REF_NAME $c]"}\nclose $f\nexit\n').encode())
            inputs.extend(descriptor(p) for p in files+[script])
            command('synthesis',[str(tool/'bin/vivado'),'-mode','batch','-nojournal','-nolog','-source',str(script)])
            cells=(root/'CELLS.tsv').read_text().splitlines();assert cells
            text=(root/'UTILIZATION.rpt').read_text()
            def used(label):
                m=re.search(r'^\|\s*'+re.escape(label)+r'\*?\s*\|\s*([0-9.]+)\s*\|',text,re.M);assert m,label
                return int(float(m[1]))
            assert source_identity()==sources and not (root/'BLACKBOXES.txt').read_text().strip()
            atomic_json(root/'PS_CONTROL_QA.json',dict(status='PASS_FABRIC_OOC_SYNTHESIS_PHYSICAL_UNQUALIFIED',part=part,
                clb_luts=used('CLB LUTs'),registers=used('CLB Registers'),blackboxes=len((root/'BLACKBOXES.txt').read_text().split()),
                cells=descriptor(root/'CELLS.tsv'),dcp=descriptor(root/'FABRIC.dcp'),utilization=descriptor(root/'UTILIZATION.rpt'),
                cdc=descriptor(root/'CDC.rpt'),timing=descriptor(root/'TIMING.rpt'),actual_axm_hwe_isq_registers=False,
                reference_part_matches_bd=True,full_same_transaction_rx_mac_closure=False,physical_cdc_reset_or_timing_qualified=False,
                host_25ms_or_rf_stop_qualified=False,hardware_accessed=False,rf_operations=0))
            for pin in pins+inputs:checked(pin)
            return
        sv=[tool/'data/ip/xpm/xpm_cdc/hdl/xpm_cdc.sv',tool/'data/verilog/src/glbl.v']
        sv.extend(archive/'src/helix_isac/transport/rtl'/name for name in ['legacy_domain_reset_release.sv','ps_control_fabric.sv','axi_transaction_engine.sv','axi_transaction_mailbox.sv','hrt_wire_event_csr.sv'])
        sv.extend(archive/'src/helix_isac/sequence/rtl'/name for name in ['isac_instance_bridge.sv','isac_snapshot_port.sv','isac_register_frontend.sv','isac_sequence_core.sv','isac_register_candidate.sv'])
        sv.extend(archive/'tests/rtl'/name for name in ['ps_control_bfm.sv','ps_control_fabric_tb.sv'])
        inputs.extend(descriptor(p) for p in sv)
        command('compile',[str(tool/'bin/xvlog'),'--sv',*map(str,sv)])
        command('elaborate',[str(tool/'bin/xelab'),'--relax','--debug','typical','--mt','2','-L','unisims_ver','work.ps_control_fabric_tb','work.glbl','--snapshot','ps_control_sim'])
        kernel=descriptor(root/'work/xsim.dir/ps_control_sim/xsimk');pins.append(kernel)
        script=root/'simulate.tcl';atomic_bytes(script,b'run all\nquit\n');inputs.append(descriptor(script))
        command('simulate',[str(tool/'bin/xsim'),'ps_control_sim','--tclbatch',str(script)])
        output=(root/'simulate/stdout').read_text();assert 'RESULT PASS ps_control_fabric_tb' in output
        labels=re.findall(r'^PASS ps_control_(\d+)$',output,re.M);assert sorted(map(int,labels))==list(range(18))
        counts=[load(root/f'work/PS_CONTROL_{i}.json') for i in range(18)]
        assert [c['faults'] for c in counts]==[0,0,0,0,1,1,1,2,1,0,2,0,0,1,1,2,1,1]
        for c in counts:
            for lane in ['lane0','lane1']:
                assert c[lane]['b']<=c[lane]['aw'] and c[lane]['b']<=c[lane]['w'] and c[lane]['r']<=c[lane]['ar']
        for p in pins+inputs:checked(p)
        assert source_identity()==sources
        atomic_json(root/'PS_CONTROL_QA.json',dict(status='PASS_PS_DECODE_CDC_AND_ACTUAL_REGISTER_TARGETS',
            counts=counts,count_files=[descriptor(root/f'work/PS_CONTROL_{i}.json') for i in range(18)],
            scenarios=18,ps_period_ns=10,ctrl_period_ns=6.4,rf_period_ns=14,max_ps_cycles=128,
            actual_axm_hwe_isq_registers=True,full_same_transaction_rx_mac_closure=False,
            physical_base_assigned=False,upstream_128bit_axi4_conversion_included=False,
            actual_dma_mmio_irq_or_firmware_executed=False,physical_cdc_reset_or_timing_qualified=False,
            host_25ms_or_rf_stop_qualified=False,hardware_accessed=False,rf_operations=0))
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=stopped or (isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch))
    finally:
        status='STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS')
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_PS_CONTROL_RECEIPT_V1',status=status,failure=failure,source_count=len(sources),
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            commands=commands,pins=pins,compile_inputs=inputs,simulation_kernel=kernel,
            qa=descriptor(root/'PS_CONTROL_QA.json') if (root/'PS_CONTROL_QA.json').exists() else None,
            reference_schema=descriptor(root/'REFERENCE_SCHEMA.json') if (root/'REFERENCE_SCHEMA.json').exists() else None,
            owned_processes_after=owner.others(),hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0,
            p3_dcp_opened=False,new_synthesis_runs=int(synth),new_fft_runs=0,new_cb_tb_crc_evaluations=0,physical_or_25ms_qualified=False))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
