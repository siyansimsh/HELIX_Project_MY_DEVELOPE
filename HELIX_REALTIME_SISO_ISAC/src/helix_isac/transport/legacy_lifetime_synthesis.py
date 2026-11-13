"""OOC retained-lifetime wrapper; report crossings without waiving them."""
from collections import Counter
from pathlib import Path
import re
from .legacy_assembly_synthesis import prepare as prepare_core, mapping_tcl, LINKS
from .legacy_assembly_analysis import classify_links
from .legacy_duplex import replace_once
from ..storage import atomic_bytes, atomic_json, descriptor, load


def observations_tcl():
    text = mapping_tcl(observe=True)
    for group, a, b, width in LINKS:
        old = ' {' + ' '.join([group, a, b, str(width)]) + '}\n'
        def inner(spec):
            kind, name = spec.split()
            assert kind in ['PORT', 'PIN']
            return 'PIN core/' + name
        new = ' {' + ' '.join([group, inner(a), inner(b), str(width)]) + '}\n'
        text = replace_once(text, old, new)
    return text + r'''
set f [open LIFETIME_PRIMITIVES.tsv w];puts $f "cell type init"
foreach cell [get_cells -hier -filter {NAME =~ lifetime/* && IS_PRIMITIVE == 1}] {
 set init [get_property -quiet INIT $cell];if {$init eq ""} {set init NONE}
 puts $f "$cell [get_property REF_NAME $cell] $init"
}
close $f
set f [open LIFETIME_PRIMITIVE_PINS.tsv w];puts $f "cell pin direction nets"
foreach cell [get_cells -hier -filter {NAME =~ lifetime/* && IS_PRIMITIVE == 1}] {
 foreach pin [get_pins -of_objects $cell] {
  set nets [get_nets -quiet -segments -of_objects $pin];if {[llength $nets]==0} {set nets NONE}
  puts $f "$cell $pin [get_property DIRECTION $pin] [join $nets ,]"
 }
}
close $f
set f [open LIFETIME_SETUP_PATHS.tsv w];puts $f "start end launch capture slack_ns"
foreach path [get_timing_paths -delay_type max -max_paths 200 -nworst 1] {
 puts $f "[get_property STARTPOINT_PIN $path] [get_property ENDPOINT_PIN $path] [get_property STARTPOINT_CLOCK $path] [get_property ENDPOINT_CLOCK $path] [get_property SLACK $path]"
}
close $f
report_timing -delay_type max -max_paths 50 -nworst 1 -path_type full_clock_expanded -file LIFETIME_SETUP_DETAILS.rpt
report_clocks -file MODEL_CLOCKS.rpt
set f [open OUTER_CONSTANTS.tsv w];puts $f "port drivers"
for {set bit 0} {$bit<8} {incr bit} {
 set port [get_ports [format {e_keep[%d]} $bit]];set drivers {}
 foreach pin [get_pins -leaf -of_objects [get_nets -segments -of_objects $port] -filter {DIRECTION == OUT}] {
  set cell [get_cells -of_objects $pin];lappend drivers "${pin}:[get_property REF_NAME $cell]"
 }
 if {[llength $drivers]==0} {set drivers NONE}
 puts $f "$port [join $drivers ,]"
}
close $f
'''


def prepare(root, archive, refs, vendor, epoch, *, cdc=False, domain_fenced=False):
    assert not cdc
    old_rows, pins = prepare_core(root, archive, refs, vendor, epoch)
    old = root / old_rows[0]['top']
    top = 'legacy_lifetime_cdc_assembly' if domain_fenced else 'legacy_lifetime_fenced_assembly'
    out = root / top
    out.mkdir()
    rtl = archive / 'src/helix_isac/transport/rtl'
    extra = [rtl / 'legacy_reset_lifetime.sv', rtl / (top + '.sv')]
    if domain_fenced:
        extra.insert(1, rtl / 'legacy_domain_reset_release.sv')
    body = Path(old_rows[0]['script']['path']).read_text()
    body = body.replace(str(old), str(out))
    body = replace_once(body, '-top legacy_return_assembly_candidate ', '-top ' + top + ' ')
    anchor = 'read_verilog -sv {' + str(rtl / 'legacy_return_assembly_candidate.sv') + '}'
    body = replace_once(body, anchor, anchor + '\n' + '\n'.join('read_verilog -sv {' + str(p) + '}' for p in extra))
    body = replace_once(body, mapping_tcl(observe=True), observations_tcl())
    script = out / 'synth.tcl'
    atomic_bytes(script, body.encode())
    row = dict(top=top, script=descriptor(script), clocks=old_rows[0]['clocks'])
    atomic_json(root / 'LEGACY_LIFETIME_SYNTH_INPUT.json', dict(
        schema='HELIX_LEGACY_LIFETIME_SYNTH_INPUT_V1', components=[row],
        core_input=descriptor(root / 'LEGACY_ASSEMBLY_SYNTH_INPUT.json'),
        added_read_files=[descriptor(p) for p in extra],
        boundary_scope='67 core groups observed at core pins; outer gated handoffs are intentionally separate nets',
        original_core_changed=False, destination_domain_reset_release=domain_fenced,
        exceptions_added=False, original_p3_input=False,
        actual_firmware_or_dma_integrated=False, hardware_accessed=False))
    return [row], pins + [descriptor(p) for p in extra] + [row['script'], descriptor(root / 'LEGACY_LIFETIME_SYNTH_INPUT.json')]


def prepare_domains(root, archive, refs, vendor, epoch, *, cdc=False):
    return prepare(root, archive, refs, vendor, epoch, cdc=cdc, domain_fenced=True)


def classify_inner_links(rows, rtl, outer_constants):
    """Retain both-pruned inner aliases; never fabricate a missing net."""
    assert len(rows) == sum(x[3] for x in LINKS)
    assert Counter(r[0] for r in rows) == {g: w for g, a, b, w in LINKS}
    assert len({(r[0], r[1], r[2]) for r in rows}) == len(rows)
    assert "assign m_keep=8'hff;" in (rtl / 'control_udp_envelope.sv').read_text()
    assert 'assign rf_data=s_data;assign ps_data=s_data;' in (rtl / 'legacy_udp_demux.sv').read_text()
    assert len(re.findall(r'\bs_axis_tlast\b', (rtl / 'packet_fragmentation_candidate.sv').read_text())) == 1
    driver = 'legacy/udp_complete_inst/udp_64_inst/udp_ip_rx_64_inst/'
    upload = {r[1]: r for r in rows if r[0] == 'RF_UPLOAD_DATA'}
    result = []
    for group, a, b, net, kind, source, dest in rows:
        if kind == 'WIRE':
            assert net != 'NONE'
            classification = 'SHARED_PHYSICAL_NET'
        else:
            assert kind == 'NO_SHARED_NET' and net == 'NONE'
            if group == 'HRE_KEEP':
                assert source == 'NONE' and dest in ['NONE', 'VCC/P:VCC']
                bit = int(re.search(r'\[(\d+)\]$', b)[1])
                assert outer_constants[f'e_keep[{bit}]'] == 'VCC/P:VCC'
                classification = 'PRUNED_INNER_ALIASES_TOP_VCC_OBSERVED' if dest == 'NONE' else 'CONSTANT_DESTINATION_VCC_PRUNED_SOURCE_ALIAS'
            elif group == 'ARP_USER':
                assert source == 'NONE' and dest == 'GND/G:GND'
                classification = 'CONSTANT_DESTINATION_GND_PRUNED_SOURCE_ALIAS'
            elif group == 'PS_RX_DATA':
                bit = int(re.search(r'\[(\d+)\]$', a)[1])
                expected = driver + f'm_udp_payload_axis_tdata_reg_reg[{bit}]/Q:FDRE'
                anchor = upload[f'legacy/rf_data[{bit}]']
                assert source == 'NONE' and dest == expected and anchor[4] == 'WIRE' and anchor[5] == anchor[6] == dest
                classification = 'PRUNED_ALIAS_SAME_ACTUAL_UDP_DATA_DRIVER'
            elif group == 'PS_RX_LAST':
                assert source == 'NONE' and dest == driver + 'm_udp_payload_axis_tlast_reg_reg/Q:FDRE'
                classification = 'PRUNED_ALIAS_ACTUAL_UDP_LAST_DRIVER'
            elif group == 'RF_UPLOAD_LAST':
                assert source == driver + 'm_udp_payload_axis_tlast_reg_reg/Q:FDRE' and dest == 'GND/G:GND'
                classification = 'UNUSED_FRAGMENTER_INPUT_LAST_PRUNED_NOT_A_CONNECTED_PATH'
            else:
                raise AssertionError(('unexplained inner endpoint', group, a, b, source, dest))
        result.append(dict(group=group, source=a, destination=b, segment=net,
                           observed_source_drivers=source, observed_destination_drivers=dest,
                           classification=classification))
    return result, dict(Counter(r['classification'] for r in result))


def analyze(root, rows):
    assert len(rows) == 1
    out = root / rows[0]['top']
    report = (out / 'UTILIZATION.rpt').read_text()
    def used(label):
        m = re.search(r'^\|\s*' + re.escape(label) + r'\s*\|\s*([0-9.]+)\s*\|', report, re.M)
        assert m, label
        n = float(m[1])
        return int(n) if n.is_integer() else n
    assert (out / 'BLACKBOXES.txt').read_text().strip() == '0'
    observed = [line.split() for line in (out / 'ASSEMBLY_CONNECTIONS.tsv').read_text().splitlines()[1:]]
    normalized = []
    for row in observed:
        assert len(row) == 7 and row[1].startswith('core/') and row[2].startswith('core/')
        normalized.append([row[0], row[1][5:], row[2][5:], row[3], row[4], row[5].replace('core/', ''), row[6].replace('core/', '')])
    constants = dict(line.split() for line in (out / 'OUTER_CONSTANTS.tsv').read_text().splitlines()[1:])
    classes, class_counts = classify_inner_links(normalized, root / 'source_archive/src/helix_isac/transport/rtl', constants)
    clocks = [line.split() for line in (out / 'ASSEMBLY_CLOCK_PINS.tsv').read_text().splitlines()[1:]]
    assert clocks and all(len(r) == 3 and r[2] in ['udp_model', 'rx_model', 'rf_model'] for r in clocks)
    primitive = [line.split() for line in (out / 'LIFETIME_PRIMITIVES.tsv').read_text().splitlines()[1:]]
    regs = [r for r in primitive if r[1].startswith('FD')]
    assert len(regs) == 4 and all(r[2] in ["1'b0", '0'] for r in regs), regs
    cdc = (out / 'CDC_ALL_ENDPOINTS.rpt').read_text()
    cdc_summary = [dict(rule=m[1], severity=m[2], count=int(m[3])) for m in re.finditer(r'^(CDC-\d+)\s+(Info|Warning|Critical)\s+(\d+)\s', cdc, re.M)]
    timing_paths = [line.split() for line in (out / 'LIFETIME_SETUP_PATHS.tsv').read_text().splitlines()[1:]]
    assert timing_paths and all(len(r) == 5 for r in timing_paths)
    atomic_json(root / 'LEGACY_RX_SYNTH_QA.json', dict(
        schema='HELIX_LEGACY_LIFETIME_SYNTH_QA_V1', status='RESOURCE_PASS_RESET_LIFETIME_CDC_TIMING_REVIEW_REQUIRED',
        input=descriptor(root / 'LEGACY_LIFETIME_SYNTH_INPUT.json'), top=rows[0]['top'],
        destination_domain_reset_release=load(root / 'LEGACY_LIFETIME_SYNTH_INPUT.json')['destination_domain_reset_release'],
        clb_luts=used('CLB LUTs*'), registers=used('CLB Registers'), block_ram_tiles=used('Block RAM Tile'), dsp=used('DSPs'), blackboxes=0,
        outputs=[descriptor(p) for p in sorted(out.iterdir()) if p.suffix in ['.rpt', '.tsv', '.txt', '.dcp']],
        core_link_groups=len(LINKS), core_link_bits=len(observed), core_link_class_counts=class_counts,
        core_link_classes=classes, clock_pins=len(clocks), clock_pin_counts=dict(Counter(r[2] for r in clocks)),
        lifetime_registers=regs, lifetime_primitives=primitive, cdc_summary=cdc_summary,
        reported_setup_paths=len(timing_paths), reported_worst_setup_slack_ns=min(float(r[4]) for r in timing_paths),
        analysis_method=descriptor(Path(__file__)), original_core_changed=False,
        outer_handoff_connectivity_qualified_by_core_net_query=False, exceptions_added=False,
        actual_firmware_or_dma_integrated=False, full_cdc_qualified=False,
        physical_clock_reset_or_timing_qualified=False, continuous_throughput_qualified=False,
        rf_stop_qualified=False, place_route_performed=False, original_p3_input=False,
        p3_dcp_opened=False, hardware_accessed=False, rf_operations=0))
