"""Fresh OOC mapping of the envelope candidate; no DCP read or actual platform."""
from ..storage import PROJECT, descriptor, load, atomic_json


def prepare(root, epoch):
    source=root/'source_archive/src/helix_isac/transport/rtl/control_udp_envelope.sv'
    body=f'''set root {{{root}}}
proc gate {{phase}} {{
 puts "HELIX_PHASE $phase"
 if {{[file exists [file join $root STOP_REQUEST.json]]}} {{exit 0}}
}}
read_verilog -sv {{{source}}}
gate before_synthesis
synth_design -mode out_of_context -top control_udp_envelope -part xczu48dr-ffvg1517-2-e -generic {{PEER_IP=32'hc0000201 PEER_PORT=42000 LOCAL_PORT=10000}}
gate after_synthesis
create_clock -name udp_model -period 6.4 [get_ports clk]
report_utilization -file {{{root}/UTILIZATION.rpt}}
report_timing_summary -file {{{root}/TIMING.rpt}}
set f [open {{{root}/CELLS.tsv}} w]
puts $f "NAME\\tREF_NAME"
foreach c [get_cells -hier] {{puts $f "[get_property NAME $c]\\t[get_property REF_NAME $c]"}}
close $f
set f [open {{{root}/BLACKBOXES.txt}} w]
puts $f [llength [get_cells -hier -filter {{IS_BLACKBOX == 1}}]]
close $f
write_checkpoint {{{root}/candidate_synth.dcp}}
gate complete
'''
    # Gate uses global root and the same run's persistent stop marker. No force kill.
    body=body.replace('proc gate {phase} {','proc gate {phase} {\n global root')
    # A global stop is also checked between natural synthesis phases.
    stop=PROJECT/'state/runtime/STOP_ALL.json'
    body=body.replace(' puts "HELIX_PHASE $phase"', f''' if {{[file exists {{{stop}}}]}} {{
  set h [open {{{stop}}} r];set text [read $h];close $h
  if {{[regexp {{requested_host_monotonic_ns[^0-9]*([0-9]+)}} $text -> n] && $n >= {epoch}}} {{exit 0}}
 }}
 puts "HELIX_PHASE $phase"''')
    path=root/'synth.tcl';path.write_text(body)
    return [descriptor(source),descriptor(path)]


def analyze(root):
    from collections import Counter
    rows=[line.split('\t') for line in (root/'CELLS.tsv').read_text().splitlines()[1:]]
    types=Counter(row[1] for row in rows)
    assert (root/'BLACKBOXES.txt').read_text().strip()=='0'
    assert sum(n for name,n in types.items() if name.startswith('LUT'))>0
    result=dict(status='RESOURCE_MAPPING_ONLY_PHYSICAL_UNQUALIFIED',cells=dict(types),
        lut=sum(n for name,n in types.items() if name.startswith('LUT')),
        registers=sum(n for name,n in types.items() if name.startswith('FD')),
        dcp=descriptor(root/'candidate_synth.dcp'),cell_inventory=descriptor(root/'CELLS.tsv'),
        utilization=descriptor(root/'UTILIZATION.rpt'),timing=descriptor(root/'TIMING.rpt'),
        blackboxes=0,model_clock_period_ns=6.4,peer_binding='TEST_NET_CALLBACK_CANDIDATE',
        place_route_performed=False,physical_timing_qualified=False,firmware_integrated=False,
        hardware_accessed=False,rf_operations=0)
    atomic_json(root/'CONTROL_ENVELOPE_SYNTH_QA.json',result)
    return result
