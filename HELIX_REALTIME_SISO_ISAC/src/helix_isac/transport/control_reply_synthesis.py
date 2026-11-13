"""Reusable reply boundary OOC, with the existing MAC kept external."""
from collections import Counter
import re
from ..storage import PROJECT,descriptor,atomic_json,load


def prepare_synthesis(root,epoch):
    from .control_reply import stage_reply_egress
    from .udp_reference import archive_reference
    glue=stage_reply_egress(root)
    udp=archive_reference(root)[:6]
    rtl=root/'source_archive/src/helix_isac/transport/rtl'
    files=[*udp,rtl/'control_reply_stream.sv',rtl/'control_legacy_arbiter.sv',rtl/'rxm1_mac_boundary.sv',
           root/'control_reply_eth_egress.sv',rtl/'control_reply_mac_candidate.sv']
    body=f'''set root {{{root}}}
proc gate {{phase}} {{
 global root
 puts "HELIX_PHASE $phase"
 if {{[file exists [file join $root STOP_REQUEST.json]]}} {{exit 0}}
 if {{[file exists {{{PROJECT}/state/runtime/STOP_ALL.json}}]}} {{
  set f [open {{{PROJECT}/state/runtime/STOP_ALL.json}} r];set data [read $f];close $f
  if {{[regexp {{requested_host_monotonic_ns[^0-9]*([0-9]+)}} $data -> n] && $n >= {epoch}}} {{exit 0}}
 }}
}}
gate before_read
'''
    for path in files:body+=f'read_verilog -sv {{{path}}}\n'
    body+='gate before_synthesis\nsynth_design -mode out_of_context -top control_reply_mac_candidate -part xczu48dr-ffvg1517-2-e -generic {PEER_IP=32\'hc0000201 LOCAL_IP=32\'hc6336402 PEER_PORT=42000 LOCAL_PORT=10000}\ngate after_synthesis\n'
    body+=f'''create_clock -name udp_model -period 6.4 [get_ports clk]
report_utilization -file {{{root}/UTILIZATION.rpt}}
report_timing_summary -file {{{root}/TIMING.rpt}}
set f [open {{{root}/CELLS.tsv}} w];puts $f "NAME\\tREF_NAME"
foreach c [get_cells -hier] {{puts $f "[get_property NAME $c]\\t[get_property REF_NAME $c]"}}
close $f
set f [open {{{root}/BLACKBOXES.txt}} w];puts $f [llength [get_cells -hier -filter {{IS_BLACKBOX == 1}}]];close $f
write_checkpoint {{{root}/candidate_synth.dcp}}
gate complete
'''
    script=root/'synth.tcl';script.write_text(body)
    atomic_json(root/'REPLY_SYNTH_INPUT.json',dict(derived_glue=glue,mac_internal_synthesized=False,
        candidate_top='control_reply_mac_candidate',model_clock_period_ns=6.4,physical_endpoint_selected=False))
    return [*[descriptor(path) for path in files],descriptor(script),descriptor(root/'REPLY_SYNTH_INPUT.json')]


def analyze_synthesis(root,output_root=None):
    types=Counter(line.split('\t')[1] for line in (root/'CELLS.tsv').read_text().splitlines()[1:])
    assert (root/'BLACKBOXES.txt').read_text().strip()=='0'
    utilization=(root/'UTILIZATION.rpt').read_text()
    def used(label):
        match=re.search(r'^\|\s*'+re.escape(label)+r'\s*\|\s*([0-9.]+)\s*\|',utilization,re.M)
        if not match:raise ValueError('missing utilization '+label)
        value=float(match.group(1));return int(value) if value.is_integer() else value
    result=dict(status='RESOURCE_MAPPING_ONLY_PHYSICAL_UNQUALIFIED',cells=dict(types),
        lut=used('CLB LUTs*'),logic_lut=used('LUT as Logic'),memory_lut=used('LUT as Memory'),
        lut_primitive_count=sum(n for name,n in types.items() if name.startswith('LUT')),
        registers=sum(n for name,n in types.items() if name.startswith('FD')),
        block_ram_tiles=used('Block RAM Tile'),dsp=used('DSPs'),
        blackboxes=0,dcp=descriptor(root/'candidate_synth.dcp'),cell_inventory=descriptor(root/'CELLS.tsv'),
        utilization=descriptor(root/'UTILIZATION.rpt'),timing=descriptor(root/'TIMING.rpt'),
        input=descriptor(root/'REPLY_SYNTH_INPUT.json'),mac_internal_synthesized=False,
        model_clock_period_ns=6.4,place_route_performed=False,physical_timing_qualified=False,
        actual_firmware_or_dma_integrated=False,hardware_accessed=False,rf_operations=0,
        method=descriptor(__import__('pathlib').Path(__file__)),
        source_receipt=descriptor(root/'CONTROL_REPLY_RECEIPT.json') if (root/'CONTROL_REPLY_RECEIPT.json').exists() else None,
        saved_mapping_analysis=output_root is not None,new_synthesis_runs=0 if output_root is not None else 1)
    assert result['lut']>0 and result['registers']>0
    atomic_json((output_root or root)/'CONTROL_REPLY_SYNTH_QA.json',result)
    return result
