"""Owned OOC of original RX parsers + complete UDP guard + HRE, MAC external."""
import fcntl,re,subprocess
from pathlib import Path
from collections import Counter
from ..storage import PROJECT,load,checked,descriptor,atomic_json
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def run(root,*,entry,started_ns,shared=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    failure=None;stopped=False;commands=[];inputs=[];oracle=None
    base=Path('/home/lab609/Xilinx/Vivado/2022.2');tool=descriptor(base/'bin/vivado');binary=descriptor(base/'bin/unwrapped/lnx64.o/vivado')
    try:
        owner.archive(source_identity());(root/'work').mkdir();archive=root/'source_archive';rtl=archive/'src/helix_isac/transport/rtl'
        from .control_rx_reference import archive_reference
        refs=archive_reference(root);module=rtl/('shared_control_rx.sv' if shared else 'control_rx_ingress.sv');text=module.read_text()
        module_name='shared_control_rx' if shared else 'control_rx_ingress'
        start=text.index(')(\n input wire clk,resetn,',text.index('module '+module_name+' #('))+3
        end=text.index(');\n wire [63:0]' if shared else ');\n wire rst',start)
        ports=text[start:end];wrapper=root/'configured_top.sv'
        wrapper.write_text('module control_rx_synth_top(\n'+ports+');\n '+module_name+' #(.LOCAL_MAC(48\'h020000000001),.LOCAL_IP(32\'hc6336402),.PEER_IP(32\'hc0000201),.LOCAL_PORT(10000),.PEER_PORT(42000)) dut(.*);\nendmodule\n')
        from .axi_transaction_validation import _synth_script
        script=root/'synth.tcl';tcl=_synth_script(root,module,owner.epoch)
        extra=[rtl/'control_rx_ingress.sv',rtl/'control_frame_router.sv'] if shared else []
        read_files=[*refs,rtl/'control_udp_envelope.sv',*extra,module,wrapper]
        reads='\n'.join('read_verilog -sv {'+str(p)+'}' for p in read_files)
        tcl=tcl.replace('read_verilog -sv {'+str(module)+'}',reads).replace('-top axi_transaction_engine','-top control_rx_synth_top')
        script.write_text(tcl);inputs=[descriptor(p) for p in [*read_files,script]]
        owner.check_stop();owner.progress('SYNTHESIS');stage=root/'synthesis';stage.mkdir()
        argv=[tool['path'],'-mode','batch','-nolog','-nojournal','-source',str(script)];atomic_json(stage/'COMMAND.json',dict(argv=argv,cwd=str(root/'work')))
        for pin in [tool,binary,*inputs]:checked(pin)
        with (stage/'stdout').open('xb') as out,(stage/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop();child=subprocess.Popen(argv,cwd=root/'work',stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(stage),kind='HOST_CONTROL_RX_INGRESS_OOC',hardware_accessed=False)
                registry=PROJECT/f'state/runtime/PROCESS_HRX_SYNTH_{child.pid}_{owner.epoch}.json'
                atomic_json(stage/'PROCESS.json',record);atomic_json(registry,record)
            code=child.wait();publish_terminal(record,registry,returncode=code)
        commands.append(dict(command=descriptor(stage/'COMMAND.json'),stdout=descriptor(stage/'stdout'),stderr=descriptor(stage/'stderr'),
            returncode=code,process=descriptor(stage/'PROCESS.json'),terminal=descriptor(stage/'PROCESS_TERMINAL.json')))
        for pin in [tool,binary,*inputs]:checked(pin)
        owner.check_stop();output=(stage/'stdout').read_text()+'\n'+(stage/'stderr').read_text()
        if code or re.search(r'(^|\n)ERROR:',output):raise RuntimeError('RX ingress OOC failed: '+output[-2000:])
        report=(root/'UTILIZATION.rpt').read_text()
        def used(label):
            m=re.search(r'^\|\s*'+re.escape(label)+r'\s*\|\s*([0-9.]+)\s*\|',report,re.M)
            if not m:raise ValueError('utilization '+label)
            value=float(m.group(1));return int(value) if value.is_integer() else value
        assert (root/'BLACKBOXES.txt').read_text().strip()=='0'
        cells=Counter(line.split('\t')[1] for line in (root/'CELLS.tsv').read_text().splitlines()[1:])
        qa_name='SHARED_RX_SYNTH_QA.json' if shared else 'CONTROL_RX_SYNTH_QA.json'
        atomic_json(root/qa_name,dict(status='SHARED_ROUTER_PARSERS_GUARD_HRE_MAPPING_PHYSICAL_UNQUALIFIED' if shared else 'RX_PARSERS_GUARD_HRE_MAPPING_PHYSICAL_UNQUALIFIED',
            clb_luts=used('CLB LUTs*'),logic_luts=used('LUT as Logic'),memory_luts=used('LUT as Memory'),registers=used('CLB Registers'),
            block_ram_tiles=used('Block RAM Tile'),dsp=used('DSPs'),blackboxes=0,cells=dict(cells),dcp=descriptor(root/'candidate_synth.dcp'),
            utilization=descriptor(root/'UTILIZATION.rpt'),timing=descriptor(root/'TIMING.rpt'),cell_inventory=descriptor(root/'CELLS.tsv'),
            model_clock_period_ns=10,original_mac_external=True,ps_axi_and_c_external=True,physical_reset_or_timing_qualified=False,
            shared_router_included=shared,legacy_consumers_external=shared,
            place_route_performed=False,p3_dcp_opened=False,hardware_accessed=False,rf_operations=0))
        oracle=descriptor(root/qa_name)
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS')
        atomic_json(root/('SHARED_RX_SYNTH_RECEIPT.json' if shared else 'CONTROL_RX_SYNTH_RECEIPT.json'),dict(schema='HELIX_CONTROL_RX_SYNTH_RECEIPT_V1',status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            tools=[tool,binary],compile_inputs=inputs,commands=commands,oracle=oracle,owned_processes_after=owner.others(),
            hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0,p3_dcp_opened=False))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
