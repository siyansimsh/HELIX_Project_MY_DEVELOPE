"""Mapped full configured FFT/MAC net witnesses, not physical qualification."""
from pathlib import Path
import re
from ..storage import atomic_bytes,atomic_json,descriptor,checked,load
from .synthesis import execute,tcl_prologue,reports


def mapped_connections():
    # Run after the resource DCP has been written. A diagnostic method failure
    # retains that mapped artifact; it never authorizes another synthesis.
    return r'''
proc fm_object {kind name} {
 set filter [format {NAME == "%s"} $name]
 if {$kind eq "PIN"} {set objects [get_pins -quiet -hier -filter $filter]} else {set objects [get_ports -quiet -filter $filter]}
 if {[llength $objects]==0 && $kind eq "PIN"} {
  # The original MAC TUSER ports have width [0:0], even in scalar-user mode.
  set vector_name [format {%s[0]} $name]
  set objects [get_pins -quiet -hier -filter [format {NAME == "%s"} $vector_name]]
 }
 if {[llength $objects]!=1} {error "mapped endpoint absent or ambiguous: $kind $name $objects"}
 return $objects
}
set links [open FULL_MAC_CONNECTIONS.tsv w]
puts $links "group source destination shared_net_segment"
foreach spec {
 {TX_DATA PIN configured/m_data PIN mac/tx_axis_tdata 64}
 {TX_KEEP PIN configured/m_keep PIN mac/tx_axis_tkeep 8}
 {TX_VALID PIN configured/m_valid PIN mac/tx_axis_tvalid 1}
 {TX_LAST PIN configured/m_last PIN mac/tx_axis_tlast 1}
 {TX_USER PIN configured/m_user PIN mac/tx_axis_tuser 1}
 {TX_READY PIN mac/tx_axis_tready PIN configured/m_ready 1}
 {TERM_DATA PIN mac/xgmii_txd PIN configured/xgmii_data 64}
 {TERM_CTRL PIN mac/xgmii_txc PIN configured/xgmii_ctrl 8}
 {TX_WIRE_DATA PIN mac/xgmii_txd PORT xgmii_data 64}
 {TX_WIRE_CTRL PIN mac/xgmii_txc PORT xgmii_ctrl 8}
 {RX_WIRE_DATA PORT xgmii_rx_data PIN mac/xgmii_rxd 64}
 {RX_WIRE_CTRL PORT xgmii_rx_ctrl PIN mac/xgmii_rxc 8}
 {RX_DATA PIN mac/rx_axis_tdata PORT rx_mac_data 64}
 {RX_KEEP PIN mac/rx_axis_tkeep PORT rx_mac_keep 8}
 {RX_VALID PIN mac/rx_axis_tvalid PORT rx_mac_valid 1}
 {RX_LAST PIN mac/rx_axis_tlast PORT rx_mac_last 1}
 {RX_USER PIN mac/rx_axis_tuser PORT rx_mac_user 1}
 {RX_READY PORT rx_mac_ready PIN mac/rx_axis_tready 1}
 {BAD_FRAME PIN mac/tx_fifo_bad_frame PIN configured/mac_bad_frame 1}
 {OVERFLOW PIN mac/tx_fifo_overflow PIN configured/mac_overflow 1}
 {UNDERFLOW PIN mac/tx_error_underflow PIN configured/mac_underflow 1}
} {
 lassign $spec group ak an bk bn width
 for {set bit 0} {$bit<$width} {incr bit} {
  set a $an;set b $bn
  if {$width>1} {set a [format {%s[%d]} $a $bit];set b [format {%s[%d]} $b $bit]}
  set from [fm_object $ak $a];set to [fm_object $bk $b]
  set a_nets [get_nets -segments -of_objects $from];set b_nets [get_nets -segments -of_objects $to]
  set common {};foreach net $a_nets {if {[lsearch -exact $b_nets $net]>=0} {lappend common $net}}
  if {[llength $common]==0} {error "mapped endpoints are not connected: $a $b"}
  puts $links "$group $from $to [lindex $common 0]"
 }
}
close $links
# Synthesis can prune duplicate hierarchy clock inputs. Observe every actual
# MAC and owner register C pin, rather than infer clocks from unused aliases.
set clocks [open FULL_MAC_CLOCKS.tsv w];puts $clocks "group cell clock"
foreach spec {{MAC mac/*} {OWNER configured/path/network/boundary/*}} {
 lassign $spec group scope
 set cells [get_cells -hier -filter [format {NAME =~ "%s" && REF_NAME =~ FD*} $scope]]
 if {[llength $cells]==0} {error "mapped clock group empty: $group"}
 foreach c $cells {
  set pin [get_pins -of_objects $c -filter {REF_PIN_NAME == C}]
  set clk [get_clocks -of_objects $pin]
  if {[llength $pin]!=1 || $clk ne "udp_model"} {error "actual MAC/owner C pin clock differs: $c $pin $clk"}
  puts $clocks "$group $c $clk"
 }
}
close $clocks
set clock_ports [open FULL_MAC_HIER_CLOCK_PORTS.tsv w];puts $clock_ports "pin net"
foreach n {mac/logic_clk mac/tx_clk mac/rx_clk} {
 set pin [fm_object PIN $n];puts $clock_ports "$pin [get_nets -segments -of_objects $pin]"
}
close $clock_ports
set states [open FULL_MAC_RETAINED_STATE.tsv w];puts $states "cell type init async"
foreach name {configured/path/network/boundary/reset_event_reg configured/path/network/boundary/fatal_level_reg configured/path/network/final_fault_level_reg configured/path/network/final_fault_sync_reg[0] configured/path/network/final_fault_sync_reg[1]} {
 set c [get_cells -quiet -hier -filter [format {NAME == "%s"} $name]]
 if {[llength $c]!=1} {error "new full-MAC retained state absent: $name"}
 puts $states "$c [get_property REF_NAME $c] [get_property INIT $c] [get_property ASYNC_REG $c]"
}
close $states
'''


def verify_mapping(root):
    states=[x.split() for x in (root/'FULL_MAC_RETAINED_STATE.tsv').read_text().splitlines()[1:]]
    if len(states)!=5 or any(x[2]!="1'b0" for x in states) or states[0][1]!='FDPE':
        raise ValueError('FULL_MAC_RETAINED_INIT0')
    if any(x[3].lower() not in ['true','1'] for x in states[-2:]):
        raise ValueError('FULL_MAC_RECEIVING_STAGES')
    rows=[x.split() for x in (root/'FULL_MAC_CONNECTIONS.tsv').read_text().splitlines()[1:]]
    if len(rows)!=371 or len({(x[0],x[1],x[2]) for x in rows})!=371:
        raise ValueError('FULL_MAC_NET_CONNECTION_DENOMINATOR')
    cells=[x.split() for x in (root/'CELL_INVENTORY.tsv').read_text().splitlines()[1:]]
    clocks=[x.split() for x in (root/'FULL_MAC_CLOCKS.tsv').read_text().splitlines()[1:]]
    expected={x[0] for x in cells if x[1].startswith('FD') and (x[0].startswith('mac/') or x[0].startswith('configured/path/network/boundary/'))}
    if {x[1] for x in clocks}!=expected or any(x[2]!='udp_model' for x in clocks):raise ValueError('FULL_MAC_ACTUAL_CLOCK_COVERAGE')
    if not any(x[0].startswith('mac/') for x in cells) or not any('/reference/' in x[0] for x in cells):
        raise ValueError('FULL_MAC_OR_FFT_NOT_MAPPED')


def review(owner,receipt_path,*,standby_after_read=False):
    root=owner.root;pin=descriptor(receipt_path.resolve(strict=True));prior=load(checked(pin))
    if prior['schema']!='HELIX_CONFIGURED_MAC_SYNTH_V1' or not prior['original_mac_included'] or not prior['configured']:
        raise ValueError('full configured FFT/MAC mapping receipt required')
    if prior['status']=='FAILED':
        run=prior['tool_execution'];output=checked(run['stdout']).read_text()
        if run['returncode']!=1 or '\nmapped endpoint absent or ambiguous: PIN mac/tx_axis_tuser ' not in output:
            raise ValueError('only retained post-DCP scalar/vector query failure supported')
    elif prior['status']!='RESOURCE_PASS_CDC_REVIEW_REQUIRED':raise ValueError('successful mapping or exact retained query failure required')
    outputs={Path(x['path']).name:x for x in prior['outputs']}
    for item in outputs.values():checked(item)
    if (checked(outputs['BLACKBOXES.txt']).read_text().splitlines()[0]!='0' or
            int(checked(outputs['RAM_COUNT.txt']).read_text())<=0):raise ValueError('nonblackbox mapped resources required')
    original=checked(outputs['configured_mac_synth.dcp']);dcp=root/'INPUT.dcp';atomic_bytes(dcp,original.read_bytes());copy=descriptor(dcp)
    if copy['sha256']!=outputs['configured_mac_synth.dcp']['sha256']:raise ValueError('mapped DCP copy differs')
    for item in prior['compile_files']:checked(item)
    atomic_json(root/'INPUT_BINDING.json',dict(receipt=pin,dcp=outputs['configured_mac_synth.dcp'],archive=copy,inventory=outputs['CELL_INVENTORY.tsv'],
        original_outer_status=prior['status'],retained_failure=prior['failure'],resynthesized=False))
    folder=root/'source_archive/src/helix_isac/transport/constraints';common=folder/'rxr1_cdc_ooc.tcl';specific=folder/'full_mac_cdc_ooc.tcl'
    helper=root/'source_archive/src/helix_isac/transport/full_mac_synthesis.py'
    body=tcl_prologue(root,owner.epoch,standby_after_read=standby_after_read)
    body+=f'open_checkpoint {{{dcp}}}\nhelix_after_read\nhelix_phase before_constraint_review\n'
    body+=mapped_connections()
    body+=f'report_exceptions -file {{{root}/IMPORTED_EXCEPTIONS.rpt}}\nwrite_xdc -force {{{root}/IMPORTED_CONSTRAINTS.xdc}}\n'
    body+='reset_timing\ncreate_clock -name rf_model -period 4.069010416 [get_ports rf_clk]\ncreate_clock -name udp_model -period 6.4 [get_ports udp_clk]\ncreate_clock -name ctrl_model -period 10 [get_ports ctrl_clk]\n'
    body+=f'set cfg_common_constraint {{{common}}}\nsource {{{specific}}}\n'+reports(root,'full_mac_reviewed.dcp')
    run=execute(owner,body,[pin,outputs['configured_mac_synth.dcp'],copy,outputs['CELL_INVENTORY.tsv'],descriptor(common),descriptor(specific),descriptor(helper)])
    status=run['status'];failure=run['failure']
    if status=='TOOL_COMPLETED':
        try:
            verify_mapping(root)
            rows=[x.split() for x in (root/'INSTANCE_CONSTRAINTS.tsv').read_text().splitlines()[1:]]
            if sum(x[0]=='single_bit' for x in rows)!=26 or sum(x[0]=='bounded_bus' for x in rows)!=10:raise ValueError('full MAC scoped rule coverage differs')
            paths=[x.split() for x in (root/'CONFIGURED_BUS_PATHS.tsv').read_text().splitlines()[1:]]
            constants=(root/'CONFIGURED_BUS_CONSTANTS.tsv').read_text().splitlines()[1:]
            if len({(x[0],x[1]) for x in paths})!=1949 or len(paths)+len(constants)!=2374:raise ValueError('full MAC actual-source/destination coverage differs')
            if re.search(r'^CDC-\d+\s+Critical\s+[1-9]',(root/'CDC_REVIEW.rpt').read_text(),re.M):raise ValueError('CDC Critical remains')
            before=sorted(tuple(x.split()) for x in checked(outputs['CELL_INVENTORY.tsv']).read_text().splitlines()[1:])
            after=sorted(tuple(x.split()) for x in (root/'CELL_INVENTORY.tsv').read_text().splitlines()[1:])
            if before!=after:raise ValueError('logic/type/INIT changed during review')
            status='CONSTRAINT_REVIEW_PASS_PHYSICAL_UNQUALIFIED'
        except Exception as error:status='FAILED';failure=f'{type(error).__name__}: {error}'
    result=dict(schema='HELIX_FULL_MAC_DCP_REVIEW_V1',status=status,failure=failure,input_binding=descriptor(root/'INPUT_BINDING.json'),source_archive=descriptor(root/'SOURCE_ARCHIVE.json'),
        constraint_archives=[descriptor(common),descriptor(specific)],tool_execution=run,outputs=[descriptor(x) for x in sorted(root.glob('*')) if x.suffix in ['.rpt','.tsv','.txt','.dcp','.xdc']],
        scope='same full FCG1/FFT/owner/original MAC DCP; literal net connection proof and scoped model-clock constraints with actual per-bit timing/constant driver witnesses',
        resynthesized=False,new_ip_generated=False,blanket_clock_groups_applied=False,original_mac_included=True,reference_fft_included=True,
        hardware_accessed=False,rf_operations=0,deployment_operations=0,board_commands=0,physical_clock_binding=False,full_cdc_qualified=False,routed_timing_qualified=False,
        physical_transport_qualified=False,rf_time_qualified=False,phase_coherence_qualified=False,owned_processes_after=owner.others())
    atomic_json(root/'FULL_MAC_DCP_REVIEW.json',result);owner.finish('PASS' if status=='CONSTRAINT_REVIEW_PASS_PHYSICAL_UNQUALIFIED' else status,failure)
    from ..cli import save_current
    save_current();return status
