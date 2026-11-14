"""New bulk RX OOC resource mapping only; no original checkpoint or IP edits."""
import fcntl,os,re,subprocess,sys
from pathlib import Path
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json,atomic_bytes
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop

def run(root,*,entry,started_ns):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns);source=source_identity()
    pins=[];inputs=[];commands=[];failure=None;stopped=False;invoked=False
    try:
        owner.archive(source);archive=root/'source_archive';tool=Path('/home/lab609/Xilinx/Vivado/2022.2')
        pins.extend(descriptor(p) for p in [tool/'bin/vivado',tool/'bin/unwrapped/lnx64.o/vivado',Path(sys.executable).resolve()])
        old=load(PROJECT/'results/ps_bulk_validation_001/ACCEPTED_UNITS.json');previous=load(checked(old['receipt']));assert previous['status']=='PASS'
        pins.extend([old['receipt'],old['qa']])
        rtl=archive/'src/helix_isac/transport/rtl';files=[rtl/n for n in ['ps_bulk_packet_store.sv','control_legacy_arbiter.sv','ps_bulk_mode_csr.sv','ps_bulk_frame_fifo.sv','ps_bulk_rx_path.sv']]
        for p in files:assert p.read_bytes()==(Path(old['receipt']['path']).parent/'source_archive/src/helix_isac/transport/rtl'/p.name).read_bytes()
        fifo=REPO/'fpga/IP_REPO/udp_stack_1_0/hdl/axis_fifo.v';pin=descriptor(fifo);pins.append(pin);copy=root/'reference_copy/axis_fifo.v';atomic_bytes(copy,checked(pin).read_bytes());files.insert(0,copy)
        license_pin=load(PROJECT/'results/sdfec_license_diagnostic_002/LICENSE_DIAGNOSTIC.json')['license_file'];checked(license_pin);pins.append(license_pin)
        script=root/'synthesis.tcl';part='xczu48dr-fsvg1517-2-e'
        text='set_param general.maxThreads 2\n'
        text+=''.join('read_verilog -sv {'+str(p)+'}\n' for p in files)
        text+='synth_design -top ps_bulk_rx_path -mode out_of_context -flatten_hierarchy none -part '+part+'\n'
        text+='create_clock -name udp_model -period 6.400 [get_ports clk]\n'
        text+='report_utilization -hierarchical -file UTILIZATION_HIER.rpt\nreport_utilization -file UTILIZATION.rpt\nreport_timing_summary -file TIMING.rpt\nreport_cdc -details -file CDC.rpt\n'
        text+='write_checkpoint candidate_synth.dcp\n'
        text+='set f [open CELLS.tsv w]\nforeach c [get_cells -hier -filter {IS_PRIMITIVE == 1}] {puts $f "$c\\t[get_property REF_NAME $c]\\t[get_property -quiet INIT $c]"}\nclose $f\n'
        text+='set f [open BLACKBOXES.txt w]\nputs $f [llength [get_cells -quiet -hier -filter {IS_BLACKBOX == 1}]]\nclose $f\nexit\n'
        atomic_bytes(script,text.encode());inputs.extend(descriptor(p) for p in files+[script])
        folder=root/'tool';folder.mkdir();argv=[str(tool/'bin/vivado'),'-mode','batch','-nojournal','-nolog','-source',str(script)]
        atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(root),explicit_child_license_file=license_pin['path'],physical_access=False))
        for pin in pins+inputs:checked(pin)
        owner.check_stop();owner.progress('BULK_NEW_OOC_SYNTHESIS')
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=root,env=dict(os.environ,XILINXD_LICENSE_FILE=license_pin['path']),stdin=subprocess.PIPE,stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='NEW_PBM1_BULK_RX_OOC',hardware_accessed=False)
                assert record['process_identity'];registry=PROJECT/f'state/runtime/PROCESS_PBM_OOC_{child.pid}_{owner.epoch}.json'
                atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close();invoked=True
            code=child.wait();publish_terminal(record,registry,returncode=code)
        commands.append(dict(name='synthesis',returncode=code,**{k:descriptor(folder/f) for k,f in [('command','COMMAND.json'),('process','PROCESS.json'),('terminal','PROCESS_TERMINAL.json'),('stdout','stdout'),('stderr','stderr')]}))
        owner.check_stop();log=(folder/'stdout').read_text(errors='replace')
        if code or re.search(r'(^|\n)ERROR:',log):raise RuntimeError('new bulk RX OOC tool failed; preserve stdout/stderr and classify actual license/tool/design error')
        assert (root/'BLACKBOXES.txt').read_text().strip()=='0'
        util=(root/'UTILIZATION.rpt').read_text()
        def used(label):
            m=re.search(r'^\|\s*'+re.escape(label)+r'\*?\s*\|\s*([0-9.]+)\s*\|',util,re.M);assert m,label;return float(m[1])
        cells=[line.split('\t') for line in (root/'CELLS.tsv').read_text().splitlines()];ram=[v for v in cells if v[1].startswith(('RAMB','URAM'))]
        assert any(v[0].startswith('admission/') and v[1].startswith('RAMB') for v in ram) and any(v[0].startswith('rx_fifo/') for v in ram),'admission BRAM + dedicated RX FIFO memory required'
        initial=[v for v in cells if v[0] in ['csr/bound_reg','csr/bulk_active_reg']];assert len(initial)==2 and all(v[2] in ["1'b0",'0'] for v in initial)
        atomic_json(root/'QA.json',dict(status='MAPPED_BULK_RX_OOC_RESOURCES_PHYSICAL_PENDING',part=part,clock_model_ns=6.4,clb_luts=used('CLB LUTs'),registers=used('CLB Registers'),bram_tiles=used('Block RAM Tile'),uram_tiles=used('URAM'),dsp=used('DSPs'),blackboxes=0,ram_primitives=ram,mode_state_init=initial,
            dcp=descriptor(root/'candidate_synth.dcp'),reports=[descriptor(root/n) for n in ['UTILIZATION.rpt','UTILIZATION_HIER.rpt','TIMING.rpt','CDC.rpt','CELLS.tsv','BLACKBOXES.txt']],reference_fifo_unchanged=True,new_ip_generation_runs=0,physical_clock_reset_io_or_pnr_qualified=False,physical_base_or_ps_bus_cdc_integrated=False,full_legacy_udp_fft_top_integrated=False,hardware_accessed=False,rf_operations=0))
        for pin in pins+inputs:checked(pin)
        assert source_identity()==source
    except BaseException as e:failure=f'{type(e).__name__}: {e}';stopped=isinstance(e,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'MAPPED_REVIEW_REQUIRED'
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_PBM_BULK_OOC_V1',status=status,failure=failure,commands=commands,pins=pins,compile_inputs=inputs,source_count=len(source),source_pre_post='UNCHANGED' if source_identity()==source else 'MISMATCH',source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            qa=descriptor(root/'QA.json') if (root/'QA.json').exists() else None,new_synthesis_runs=int(invoked),new_ip_generation_runs=0,new_fft_runs=0,new_cb_tb_crc_evaluations=0,p3_dcp_opened=False,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0,owned_processes_after=owner.others()))
        if not failure and not stopped:atomic_json(PROJECT/'results/ps_bulk_validation_001/ACCEPTED_OOC.json',dict(receipt=descriptor(root/'RECEIPT.json'),qa=descriptor(root/'QA.json')))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
