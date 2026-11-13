"""Whole legacy RX/SM/return/original-MAC mapping; no physical qualification."""
import re
from .axi_transaction_validation import _synth_script
from .legacy_duplex import replace_once
from ..storage import atomic_bytes,atomic_json,descriptor,load

LINKS=[
 ('RX_DATA','PIN mac/rx_axis_tdata','PIN shared_rx/s_data',64),
 ('RX_KEEP','PIN mac/rx_axis_tkeep','PIN shared_rx/s_keep',8),
 ('RX_VALID','PIN mac/rx_axis_tvalid','PIN shared_rx/s_valid',1),
 ('RX_LAST','PIN mac/rx_axis_tlast','PIN shared_rx/s_last',1),
 ('RX_USER','PIN mac/rx_axis_tuser','PIN shared_rx/s_user',1),
 ('RX_READY','PIN shared_rx/s_ready','PIN mac/rx_axis_tready',1),
 ('LEGACY_DATA','PIN shared_rx/legacy_data','PIN legacy/mac_rx_axis_tdata',64),
 ('LEGACY_KEEP','PIN shared_rx/legacy_keep','PIN legacy/mac_rx_axis_tkeep',8),
 ('LEGACY_VALID','PIN shared_rx/legacy_valid','PIN legacy/mac_rx_axis_tvalid',1),
 ('LEGACY_LAST','PIN shared_rx/legacy_last','PIN legacy/mac_rx_axis_tlast',1),
 ('LEGACY_USER','PIN shared_rx/legacy_user','PIN legacy/mac_rx_axis_tuser',1),
 ('LEGACY_READY','PIN legacy/mac_rx_axis_tready','PIN shared_rx/legacy_ready',1),
 ('HRE_DATA','PIN shared_rx/m_data','PORT e_data',64),
 ('HRE_KEEP','PIN shared_rx/m_keep','PORT e_keep',8),
 ('HRE_VALID','PIN shared_rx/m_valid','PORT e_valid',1),
 ('HRE_LAST','PIN shared_rx/m_last','PORT e_last',1),
 ('HRE_READY','PORT e_ready','PIN shared_rx/m_ready',1),
 ('HRT_DATA','PORT hrt_dma_data','PIN return_path/hrt_data',64),
 ('HRT_VALID','PORT hrt_dma_valid','PIN return_path/hrt_valid',1),
 ('HRT_LAST','PORT hrt_dma_last','PIN return_path/hrt_last',1),
 ('HRT_READY','PIN return_path/hrt_ready','PORT hrt_dma_ready',1),
 ('PS_RX_DATA','PIN legacy/ps_data','PORT ps_data',64),
 ('PS_RX_KEEP','PIN legacy/ps_keep','PORT ps_keep',8),
 ('PS_RX_VALID','PIN legacy/ps_valid','PORT ps_valid',1),
 ('PS_RX_LAST','PIN legacy/ps_last','PORT ps_last',1),
 ('PS_RX_USER','PIN legacy/ps_user','PORT ps_user',1),
 ('PS_RX_READY','PORT ps_ready','PIN legacy/ps_ready',1),
 ('PS_REPLY_DATA','PORT ps_reply_data','PIN return_path/ps_reply',32),
 ('PS_REPLY_VALID','PORT ps_reply_valid','PIN return_path/ps_valid',1),
 ('PS_REPLY_READY','PIN return_path/ps_ready','PORT ps_reply_ready',1),
 ('ARP_DATA','PIN legacy/mac_tx_axis_tdata','PIN return_path/arp_data',64),
 ('ARP_KEEP','PIN legacy/mac_tx_axis_tkeep','PIN return_path/arp_keep',8),
 ('ARP_VALID','PIN legacy/mac_tx_axis_tvalid','PIN return_path/arp_valid',1),
 ('ARP_LAST','PIN legacy/mac_tx_axis_tlast','PIN return_path/arp_last',1),
 ('ARP_USER','PIN legacy/mac_tx_axis_tuser','PIN return_path/arp_user',1),
 ('ARP_READY','PIN return_path/arp_ready','PIN legacy/mac_tx_axis_tready',1),
 ('RF_UPLOAD_DATA','PIN legacy/rf_data','PIN sm/s00_udp_axis_tdata',64),
 ('RF_UPLOAD_VALID','PIN legacy/rf_valid','PIN sm/s00_udp_axis_tvalid',1),
 ('RF_UPLOAD_LAST','PIN legacy/rf_last','PIN sm/s00_udp_axis_tlast',1),
 ('RF_UPLOAD_READY','PIN sm/s00_udp_axis_tready','PIN legacy/rf_ready',1),
 ('RF_OUT_DATA','PIN sm/m01_rf_axis_tdata','PORT rf_data',64),
 ('RF_OUT_VALID','PIN sm/m01_rf_axis_tvalid','PORT rf_valid',1),
 ('RF_OUT_LAST','PIN sm/m01_rf_axis_tlast','PORT rf_last',1),
 ('RF_OUT_READY','PORT rf_ready','PIN sm/m01_rf_axis_tready',1),
 ('RF_IN_DATA','PORT return_input_data','PIN sm/s01_rf_axis_tdata',64),
 ('RF_IN_VALID','PORT return_input_valid','PIN sm/s01_rf_axis_tvalid',1),
 ('RF_IN_LAST','PORT return_input_last','PIN sm/s01_rf_axis_tlast',1),
 ('RF_IN_READY','PIN sm/s01_rf_axis_tready','PORT return_input_ready',1),
 ('SM_RETURN_DATA','PIN sm/m00_udp_axis_tdata','PIN return_path/rf_data',64),
 ('SM_RETURN_VALID','PIN sm/m00_udp_axis_tvalid','PIN return_path/rf_valid',1),
 ('SM_RETURN_LAST','PIN sm/m00_udp_axis_tlast','PIN return_path/rf_last',1),
 ('SM_RETURN_READY','PIN return_path/rf_ready','PIN sm/m00_udp_axis_tready',1),
 ('TX_DATA','PIN return_path/m_data','PIN mac/tx_axis_tdata',64),
 ('TX_KEEP','PIN return_path/m_keep','PIN mac/tx_axis_tkeep',8),
 ('TX_VALID','PIN return_path/m_valid','PIN mac/tx_axis_tvalid',1),
 ('TX_LAST','PIN return_path/m_last','PIN mac/tx_axis_tlast',1),
 ('TX_USER','PIN return_path/m_user','PIN mac/tx_axis_tuser',1),
 ('TX_READY','PIN mac/tx_axis_tready','PIN return_path/m_ready',1),
 ('TERM_DATA','PIN mac/xgmii_txd','PIN return_path/xgmii_data',64),
 ('TERM_CTRL','PIN mac/xgmii_txc','PIN return_path/xgmii_ctrl',8),
 ('XGMII_TX_DATA','PIN mac/xgmii_txd','PORT x_txd',64),
 ('XGMII_TX_CTRL','PIN mac/xgmii_txc','PORT x_txc',8),
 ('XGMII_RX_DATA','PORT x_rxd','PIN mac/xgmii_rxd',64),
 ('XGMII_RX_CTRL','PORT x_rxc','PIN mac/xgmii_rxc',8),
 ('BAD_FRAME','PIN mac/tx_fifo_bad_frame','PIN return_path/mac_bad_frame',1),
 ('OVERFLOW','PIN mac/tx_fifo_overflow','PIN return_path/mac_overflow',1),
 ('UNDERFLOW','PIN mac/tx_error_underflow','PIN return_path/mac_underflow',1)]


def mapping_tcl(*,observe=False):
    # Missing/ambiguous aliases fail the query. They do not authorize a new
    # synthesis; a saved resource DCP is written before this diagnostic step.
    text=r'''
cd $root
proc la_object {kind name} {
 set filter [format {NAME == "%s"} $name]
 if {$kind eq "PIN"} {set objects [get_pins -quiet -hier -filter $filter]} else {set objects [get_ports -quiet -filter $filter]}
 if {[llength $objects]==0 && $kind eq "PIN"} {
  set objects [get_pins -quiet -hier -filter [format {NAME == "%s[0]"} $name]]
 }
 if {[llength $objects]!=1} {error "assembly endpoint absent/ambiguous: $kind $name $objects"}
 return $objects
}
set f [open ASSEMBLY_CONNECTIONS.tsv w];puts $f "group source destination shared_net_segment"
foreach spec {
'''
    for group,a,b,width in LINKS:text+=' {'+' '.join([group,a,b,str(width)])+'}\n'
    text+=r'''} {
 lassign $spec group ak an bk bn width
 for {set bit 0} {$bit<$width} {incr bit} {
  set a $an;set b $bn
  if {$width>1} {set a [format {%s[%d]} $a $bit];set b [format {%s[%d]} $b $bit]}
  set from [la_object $ak $a];set to [la_object $bk $b]
  set aa [get_nets -segments -of_objects $from];set bb [get_nets -segments -of_objects $to]
  set common {};foreach net $aa {if {[lsearch -exact $bb $net]>=0} {lappend common $net}}
  if {[llength $common]==0} {error "assembly endpoints not connected: $a $b"}
  puts $f "$group $from $to [lindex $common 0]"
 }
}
close $f
set f [open ASSEMBLY_CLOCK_PINS.tsv w];puts $f "cell pin clock"
foreach cell [get_cells -hier -filter {IS_PRIMITIVE == 1 && (REF_NAME =~ FD* || REF_NAME =~ RAMB*)}] {
 foreach pin [get_pins -of_objects $cell -filter {REF_PIN_NAME == C || REF_PIN_NAME == CLKARDCLK || REF_PIN_NAME == CLKBWRCLK}] {
  set clocks [get_clocks -quiet -of_objects $pin]
  puts $f "$cell $pin [join $clocks ,]"
 }
}
close $f
set f [open ASSEMBLY_RESET_ENDPOINTS.tsv w];puts $f "source endpoint cell_type pin_type"
foreach name {resetn rx_resetn rf_resetn} {
 foreach pin [all_fanout -flat -endpoints_only -from [get_ports $name]] {
  set cell [get_cells -quiet -of_objects $pin]
  puts $f "$name $pin [get_property -quiet REF_NAME $cell] [get_property -quiet REF_PIN_NAME $pin]"
 }
}
close $f
report_cdc -all_checks_per_endpoint -details -file CDC_ALL_ENDPOINTS.rpt
report_clock_interaction -file CLOCK_INTERACTION.rpt
report_exceptions -file EXCEPTIONS.rpt
'''
    if observe:
        text=replace_once(text,'puts $f "group source destination shared_net_segment"',
            'puts $f "group source destination shared_net_segment class source_drivers dest_drivers"')
        old='''  if {[llength $common]==0} {error "assembly endpoints not connected: $a $b"}
  puts $f "$group $from $to [lindex $common 0]"'''
        new='''  set cls WIRE;set segment [lindex $common 0]
  if {[llength $common]==0} {set cls NO_SHARED_NET;set segment NONE}
  set drivers_a {};set drivers_b {}
  foreach nets [list $aa $bb] destination {drivers_a drivers_b} {
   if {[llength $nets]>0} {
    foreach pin [get_pins -quiet -leaf -of_objects $nets -filter {DIRECTION == OUT}] {
     set cell [get_cells -quiet -of_objects $pin]
     lappend $destination "$pin:[get_property REF_NAME $cell]"
    }
   }
   if {[llength [set $destination]]==0} {set $destination NONE}
  }
  puts $f "$group $from $to $segment $cls [join $drivers_a ,] [join $drivers_b ,]"'''
        # Tcl parses a colon after a variable as a namespace component.
        new=new.replace('"$pin:[get_property REF_NAME $cell]"','"${pin}:[get_property REF_NAME $cell]"')
        text=replace_once(text,old,new)
        text=replace_once(text,'puts $f "$cell $pin [join $clocks ,]"',
            'if {[llength $clocks]==0} {set clocks NONE}\n  puts $f "$cell $pin [join $clocks ,]"')
        text=replace_once(text,'puts $f "$name $pin [get_property -quiet REF_NAME $cell] [get_property -quiet REF_PIN_NAME $pin]"',
            'if {[llength $cell]==1} {puts $f "$name $pin [get_property REF_NAME $cell] [get_property REF_PIN_NAME $pin]"} else {puts $f "$name $pin PORT PORT"}')
    return text


def prepare(root,archive,refs,vendor,epoch,*,cdc=False):
    assert not cdc;rtl=archive/'src/helix_isac/transport/rtl'
    from .control_reply import stage_reply_egress
    glue=stage_reply_egress(root);path=root/'control_reply_eth_egress.sv';text=path.read_text()
    text=replace_once(text,'module control_reply_eth_egress #(','module legacy_ps_eth_egress #(')
    text=replace_once(text,"if(s_keep!=8'hff)current_error=current_error|F_KEEP;",
        "if((!s_last && s_keep!=8'hff) || (s_last && (s_keep==0 || (s_keep & (s_keep+8'd1))!=0)))current_error=current_error|F_KEEP;")
    atomic_bytes(root/'legacy_ps_eth_egress.sv',text.encode())
    include=[p.parent for p in refs if p.suffix=='.vh']
    duplicate=[p for p in refs if 'generated/fifo_CCD/hdl/axis_infrastructure_v1_1_vl_rfs.v'in str(p)]
    files=[*vendor,*[p for p in refs if p.suffix in ['.v','.vhd']and p not in duplicate],
        *[rtl/name for name in ['control_udp_envelope.sv','control_rx_ingress.sv','control_frame_router.sv','shared_control_rx.sv',
        'legacy_udp_demux.sv','legacy_udp_candidate.sv','packet_fragmentation_candidate.sv','stream_manager_candidate.sv','stream_manager_cdc_candidate.sv',
        'rxm1_eth_egress.sv','control_reply_stream.sv','control_legacy_arbiter.sv','rxm1_mac_boundary.sv','legacy_return_mac_candidate.sv','legacy_return_assembly_candidate.sv']],
        root/'control_reply_eth_egress.sv',root/'legacy_ps_eth_egress.sv']
    reads='create_project -in_memory -part xczu48dr-ffvg1517-2-e\nset_property include_dirs {'+' '.join(str(p)for p in include)+'} [current_fileset]\n'
    reads+='\n'.join(('read_vhdl -vhdl2008 'if p.suffix=='.vhd'else'read_verilog -sv ')+'{'+str(p)+'}'for p in files)
    top='legacy_return_assembly_candidate';output=root/top;output.mkdir()
    body=_synth_script(output,files[0],epoch)
    body=replace_once(body,'read_verilog -sv {'+str(files[0])+'}',reads)
    body=replace_once(body,'-top axi_transaction_engine','-top '+top+' -flatten_hierarchy none')
    body=replace_once(body,'create_clock -name control_model -period 10 [get_ports clk]',
        'create_clock -name udp_model -period 6.4 [get_ports clk]\ncreate_clock -name rx_model -period 6.4 [get_ports rx_clk]\ncreate_clock -name rf_model -period 4.069 [get_ports rf_clk]')
    gate='if {[file exists [file join $root STOP_REQUEST.json]]} {exit 0}'
    body=replace_once(body,gate,'if {[file exists {'+str(root/'STOP_REQUEST.json')+'}] || [file exists {'+str(root/'runner/STOP_REQUEST.json')+'}] || [file exists [file join $root STOP_REQUEST.json]]} {exit 0}')
    body=replace_once(body,'gate complete',mapping_tcl(observe=True)+'\ngate complete')
    script=output/'synth.tcl';atomic_bytes(script,body.encode())
    row=dict(top=top,script=descriptor(script),clocks=[['clk',6.4],['rx_clk',6.4],['rf_clk',4.069]])
    atomic_json(root/'LEGACY_ASSEMBLY_SYNTH_INPUT.json',dict(schema='HELIX_LEGACY_ASSEMBLY_SYNTH_INPUT_V1',
        components=[row],read_files=[descriptor(p)for p in files],protocol_glue=glue,mapped_link_groups=len(LINKS),mapped_link_bits=sum(x[3]for x in LINKS),
        scope='full shared RX router, original legacy ARP/IP/UDP, bidirectional SM, HRT/PS/RF return and one original TX/RX MAC; no DSP/CPU/PHY',
        fixture_admission_gates_removed=True,hardware_accessed=False))
    return [row],[descriptor(p)for p in files]+[row['script'],descriptor(root/'LEGACY_ASSEMBLY_SYNTH_INPUT.json')]


def analyze(root,rows,*,query_root=None,output_root=None):
    assert len(rows)==1;out=root/rows[0]['top'];report=(out/'UTILIZATION.rpt').read_text()
    query_root=out if query_root is None else query_root
    output_root=root if output_root is None else output_root
    if output_root!=root:output_root.mkdir(parents=True,exist_ok=False)
    def used(label):
        m=re.search(r'^\|\s*'+re.escape(label)+r'\s*\|\s*([0-9.]+)\s*\|',report,re.M);assert m,label
        n=float(m.group(1));return int(n)if n.is_integer()else n
    assert(out/'BLACKBOXES.txt').read_text().strip()=='0'
    links=[s.split()for s in(query_root/'ASSEMBLY_CONNECTIONS.tsv').read_text().splitlines()[1:]]
    from .legacy_assembly_analysis import classify_links
    classes,class_counts=classify_links(links,root/'source_archive/src/helix_isac/transport/rtl')
    clocks=[s.split()for s in(query_root/'ASSEMBLY_CLOCK_PINS.tsv').read_text().splitlines()[1:]]
    assert clocks and all(len(r)==3 and r[2]in ['udp_model','rx_model','rf_model']for r in clocks)
    cdc=(query_root/'CDC_ALL_ENDPOINTS.rpt').read_text()
    cdc_summary=[dict(rule=m[1],severity=m[2],count=int(m[3]))for m in re.finditer(r'^(CDC-\d+)\s+(Info|Warning|Critical)\s+(\d+)\s',cdc,re.M)]
    assert cdc_summary
    atomic_json(output_root/'LEGACY_RX_SYNTH_QA.json',dict(schema='HELIX_LEGACY_ASSEMBLY_SYNTH_QA_V1',
        status='RESOURCE_PASS_LEGACY_ASSEMBLY_CDC_REVIEW_REQUIRED',top=rows[0]['top'],
        clb_luts=used('CLB LUTs*'),registers=used('CLB Registers'),block_ram_tiles=used('Block RAM Tile'),dsp=used('DSPs'),blackboxes=0,
        input=descriptor(root/'LEGACY_ASSEMBLY_SYNTH_INPUT.json'),outputs=[descriptor(p)for p in sorted(set(out.iterdir())|set(query_root.iterdir()))if p.suffix in ['.rpt','.tsv','.txt','.dcp']],
        mapped_link_groups=len(LINKS),mapped_link_bits=len(links),clock_pins=len(clocks),
        link_classes=classes,link_class_counts=class_counts,cdc_summary=cdc_summary,
        clock_pin_counts=dict(__import__('collections').Counter(r[2]for r in clocks)),
        saved_analysis_only=output_root!=root,execution_root=str(root.resolve()),query_root=str(query_root.resolve()),
        analysis_method=descriptor(__import__('pathlib').Path(__file__)),classification_method=descriptor(__import__('pathlib').Path(__file__).with_name('legacy_assembly_analysis.py')),
        complete_digital_legacy_return_assembly_synthesized=True,original_mac_included=True,
        fft_or_decoder_included=False,cpu_or_actual_firmware_included=False,new_ip_generated=False,
        behavioral_assembly_tested=False,full_cdc_qualified=False,physical_clock_reset_or_timing_qualified=False,
        place_route_performed=False,hardware_accessed=False,rf_operations=0))
