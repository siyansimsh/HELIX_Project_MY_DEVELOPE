"""Two complete legacy component OOCs; not their assembled physical design."""
import re
from pathlib import Path
from ..storage import atomic_bytes,atomic_json,descriptor
from .axi_transaction_validation import _synth_script


def prepare(root,archive,refs,vendor,epoch,*,cdc=False):
    rtl=archive/'src/helix_isac/transport/rtl'
    include=[p.parent for p in refs if p.suffix=='.vh']
    duplicate=[p for p in refs if 'generated/fifo_CCD/hdl/axis_infrastructure_v1_1_vl_rfs.v'in str(p)]
    read_files=[*vendor,*[p for p in refs if p.suffix in ['.v','.vhd']and p not in duplicate],
                *[rtl/name for name in ['legacy_udp_demux.sv','legacy_udp_candidate.sv','packet_fragmentation_candidate.sv','stream_manager_candidate.sv']]]
    if cdc:read_files.append(rtl/'stream_manager_cdc_candidate.sv')
    rows=[]
    components=[('stream_manager_cdc_candidate',[('udp_aclk',6.4),('rf_aclk',4.069)])]if cdc else[('legacy_udp_candidate',[('clk',6.4)]),('stream_manager_candidate',[('udp_aclk',6.4),('rf_aclk',4.069)])]
    for top,clocks in components:
        output=root/top;output.mkdir()
        reads='\n'.join(('read_vhdl -vhdl2008 'if p.suffix=='.vhd'else'read_verilog -sv ')+'{'+str(p)+'}'for p in read_files)
        reads='create_project -in_memory -part xczu48dr-ffvg1517-2-e\nset_property include_dirs {'+' '.join(str(p)for p in include)+'} [current_fileset]\n'+reads
        script=_synth_script(output,read_files[0],epoch)
        gate='if {[file exists [file join $root STOP_REQUEST.json]]} {exit 0}'
        assert script.count(gate)==1
        script=script.replace(gate,'if {[file exists {'+str(root/'STOP_REQUEST.json')+'}] || [file exists {'+
            str(root/'runner/STOP_REQUEST.json')+'}] || [file exists [file join $root STOP_REQUEST.json]]} {exit 0}')
        script=script.replace('read_verilog -sv {'+str(read_files[0])+'}',reads).replace('-top axi_transaction_engine','-top '+top)
        script=script.replace('create_clock -name control_model -period 10 [get_ports clk]',
            '\n'.join(f'create_clock -name {port}_model -period {period} [get_ports {port}]'for port,period in clocks))
        target=output/'synth.tcl';atomic_bytes(target,script.encode());rows.append(dict(top=top,script=descriptor(target),clocks=clocks))
    atomic_json(root/'LEGACY_SYNTH_INPUT.json',dict(components=rows,read_files=[descriptor(p)for p in read_files],
        scope='full CDC stream-manager candidate, MAC external'if cdc else'separate complete legacy UDP/ARP core and complete stream-manager candidate, not their assembly or MAC',
        udp_tx_input_idle=True,stream_manager_rx_reference_unchanged=not cdc,rx_enable_registered=cdc,hardware_accessed=False))
    return rows,[descriptor(p)for p in read_files]+[r['script']for r in rows]+[descriptor(root/'LEGACY_SYNTH_INPUT.json')]


def analyze(root,rows):
    results=[]
    for row in rows:
        output=root/row['top'];report=(output/'UTILIZATION.rpt').read_text()
        def used(label):
            match=re.search(r'^\|\s*'+re.escape(label)+r'\s*\|\s*([0-9.]+)\s*\|',report,re.M)
            assert match,label
            value=float(match.group(1));return int(value)if value.is_integer()else value
        assert(output/'BLACKBOXES.txt').read_text().strip()=='0'
        results.append(dict(top=row['top'],clocks_ns=row['clocks'],clb_luts=used('CLB LUTs*'),
            registers=used('CLB Registers'),block_ram_tiles=used('Block RAM Tile'),dsp=used('DSPs'),blackboxes=0,
            dcp=descriptor(output/'candidate_synth.dcp'),utilization=descriptor(output/'UTILIZATION.rpt'),
            timing=descriptor(output/'TIMING.rpt'),cell_inventory=descriptor(output/'CELLS.tsv')))
    atomic_json(root/'LEGACY_RX_SYNTH_QA.json',dict(status='PASS_SEPARATE_LEGACY_COMPONENT_OOC_PHYSICAL_UNQUALIFIED',
        components=results,input=descriptor(root/'LEGACY_SYNTH_INPUT.json'),complete_assembly_synthesized=False,mac_external=True,
        physical_reset_or_cdc_or_timing_qualified=False,place_route_performed=False,hardware_accessed=False,rf_operations=0))
