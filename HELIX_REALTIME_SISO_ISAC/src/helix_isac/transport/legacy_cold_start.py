"""New cold RF-clock profiles around the unchanged registered lifetime top."""
from .legacy_assembly_behavior import prepare as prepare_behavior, analyze as analyze_behavior, difference
from .legacy_duplex import replace_once
from ..storage import PROJECT, load, descriptor, atomic_bytes, atomic_json

COLD_MONITOR = r'''
 wire lifetime_armed,lifetime_fatal,lifetime_valid,lifetime_core_resetn;
 wire [31:0] lifetime_faults;
 integer cold_trace,cold_edges=0,cold_reset_low_edges=0,cold_busy_edges=0;
 integer cold_first_accept=0,cold_first_release=0,cold_first_sm_arm=0;
 integer cold_start_cycle=0,cold_start_armed=0,cold_start_local=0,cold_start_sm_reset=0;
 integer cold_start_upload=0,cold_start_tx_queued=0,cold_start_upload_offer=0;reg cold_start_tx_busy=0;
 reg cold_start_recorded=0;
 initial begin
  if(ID==0)begin wait(rf_allow);repeat(64)@(negedge clk);#0.137;end
  else begin repeat(20)@(negedge clk);#0.271;end
  cold_start_cycle=cycle;cold_start_armed=lifetime_armed;
  cold_start_local=assembly.rf_local_resetn;cold_start_sm_reset=assembly.core.sm.rx_arst_in_s;
  cold_start_upload=rf_inputs;cold_start_tx_queued=assembly.core.sm.tx_data_count;
  cold_start_upload_offer=udp_rf_valid;cold_start_tx_busy=assembly.core.sm.fifo_CCD_TX.inst.gen_fifo.xpm_fifo_axis_inst.xpm_fifo_base_inst.wr_rst_busy;
  cold_start_recorded=1;rf_clock_enable=1;
 end
 initial cold_trace=$fopen($sformatf("COLD_RF_TRACE_%0d.tsv",ID),"w");
 always @(negedge clk)begin
  if(!done && !rf_clock_enable && (rf_valid!==1'b0 || return_input_ready!==1'b0 || assembly.rf_local_resetn!==1'b0))
   $fatal(1,"RF interface released before first RF clock edge");
  if(!done && lifetime_fatal)$fatal(1,"cold clock start poisoned lifetime");
 end
 always @(posedge rf_clk)begin:cold_rf_observer
  reg accepted;reg local_before,sm_arm_before,wr_busy_before;
  accepted=return_input_valid && return_input_ready;
  local_before=assembly.rf_local_resetn;sm_arm_before=assembly.core.sm.rx_init_pipe[1];
  wr_busy_before=assembly.core.sm.fifo_CCD_RX.inst.gen_fifo.xpm_fifo_axis_inst.xpm_fifo_base_inst.wr_rst_busy;
  cold_edges=cold_edges+1;
  if(accepted && (!local_before || !sm_arm_before || wr_busy_before!==1'b0))$fatal(1,"RF admission before local/SM/FIFO ready");
  if(accepted && cold_first_accept==0)cold_first_accept=cold_edges;
  #0.01;
  if(!assembly.core.sm.rx_arst_in_s)cold_reset_low_edges=cold_reset_low_edges+1;
  if(assembly.core.sm.fifo_CCD_RX.inst.gen_fifo.xpm_fifo_axis_inst.xpm_fifo_base_inst.wr_rst_busy)cold_busy_edges=cold_busy_edges+1;
  if(assembly.rf_local_resetn && cold_first_release==0)cold_first_release=cold_edges;
  if(assembly.core.sm.rx_init_pipe[1] && cold_first_sm_arm==0)cold_first_sm_arm=cold_edges;
  if(!done && (cold_edges<=32 || accepted))
   $fdisplay(cold_trace,"%0d %0t %0d %b %b %b %b %b %b %b",cold_edges,$realtime,cycle,
    local_before,assembly.rf_local_resetn,assembly.core.sm.rx_arst_in_s,assembly.core.sm.rx_init_pipe[1],wr_busy_before,
    assembly.core.sm.fifo_CCD_RX.inst.gen_fifo.xpm_fifo_axis_inst.xpm_fifo_base_inst.wr_rst_busy,accepted);
 end
'''


def prepare(root, *, reset_probe_source=None):
    prefix = PROJECT / 'results/legacy_assembly_behavior_validation_001/RESET_PREFIX_QA.json'
    assert reset_probe_source is None or reset_probe_source.resolve() == prefix
    prepare_behavior(root, reset_probe_source=prefix)
    archive = root / 'source_archive'
    original = root / 'legacy_assembly_behavior_tb.sv'
    text = original.read_text().replace('legacy_assembly_behavior_tb', 'legacy_cold_start_tb')
    text = text.replace('assembly.', 'assembly.core.')
    text = replace_once(text, ' legacy_return_assembly_candidate assembly(', COLD_MONITOR + ' legacy_lifetime_cdc_assembly assembly(')
    text = replace_once(text, '.selected_other(selected_other));',
                        '.selected_other(selected_other),.lifetime_armed(lifetime_armed),.lifetime_fatal(lifetime_fatal),.lifetime_valid(lifetime_valid),.lifetime_faults(lifetime_faults),.lifetime_core_resetn(lifetime_core_resetn));')
    text = replace_once(text, 'reg clock_on=1;', 'reg clock_on=1;reg rf_clock_enable=0;')
    text = replace_once(text, 'if(clock_on)rf_clk=~rf_clk;', 'if(clock_on && rf_clock_enable)rf_clk=~rf_clk;')
    text = replace_once(text, '  forever begin\n   file=$fopen(path,"r");',
                        '  forever begin\n   if(done)wait(0);\n   file=$fopen(path,"r");')
    text = replace_once(text, '  if(resetn)begin\n   c_pending_fault=', '  if(!done && resetn)begin\n   c_pending_fault=')
    anchor = 'c_file=$fopen($sformatf("C_DONE_%0d.ready",ID),"w");'
    report = r'''
  if(!cold_start_recorded || cold_first_accept==0 || cold_first_release<2 || lifetime_fatal || !lifetime_valid)$fatal(1,"cold profile did not reach valid data flow");
  out=$fopen($sformatf("COLD_RF_COUNTS_%0d.json",ID),"w");
  $fdisplay(out,"{\"case\":%0d,\"start_udp_cycle\":%0d,\"armed_at_start\":%0d,\"local_release_at_start\":%0d,\"sm_reset_at_start\":%0d,\"upload_words_at_start\":%0d,\"tx_queued_at_start\":%0d,\"upload_offer_at_start\":%0d,\"tx_busy_at_start\":\"%b\",\"rf_edges\":%0d,\"sm_reset_low_edges\":%0d,\"fifo_busy_edges\":%0d,\"first_local_release_edge\":%0d,\"first_sm_arm_edge\":%0d,\"first_admission_edge\":%0d,\"lifetime_flags\":%0d}",ID,cold_start_cycle,cold_start_armed,cold_start_local,cold_start_sm_reset,cold_start_upload,cold_start_tx_queued,cold_start_upload_offer,cold_start_tx_busy,cold_edges,cold_reset_low_edges,cold_busy_edges,cold_first_release,cold_first_sm_arm,cold_first_accept,lifetime_faults);$fclose(out);
  $fclose(cold_trace);
'''
    text = replace_once(text, anchor, report + anchor)
    target = root / 'legacy_cold_start_tb.sv'
    atomic_bytes(target, text.encode())
    atomic_json(root / 'LEGACY_COLD_START_INPUT.json', dict(schema='HELIX_LEGACY_COLD_START_INPUT_V1',
        base=descriptor(root / 'LEGACY_ASSEMBLY_BEHAVIOR_INPUT.json'), fixture=descriptor(target),
        fixture_diff=difference(root, 'COLD_FIXTURE.diff', original, target),
        wrapper=descriptor(archive / 'src/helix_isac/transport/rtl/legacy_lifetime_cdc_assembly.sv'),
        profiles=['RF_STOPPED_UNTIL_SM_CONFIG_AND_64_MORE_UDP_EDGES', 'RF_STOPPED_UNTIL_UDP_CYCLE20_DURING_COLD_RESET'],
        original_core_modified=False, old_reset_probes_reexecuted=False, hardware_accessed=False))


def analyze(root):
    analyze_behavior(root)
    wire = load(root / 'LEGACY_RETURN_QA.json')
    counters = [load(root / f'work/COLD_RF_COUNTS_{i}.json') for i in range(2)]
    late, early = counters
    assert late['armed_at_start'] == 1 and late['local_release_at_start'] == 0 and late['sm_reset_at_start'] == 1
    assert late['upload_words_at_start'] >= 0 and late['tx_queued_at_start'] >= 0
    assert late['upload_words_at_start'] > 0 or late['upload_offer_at_start'] == 1
    assert early['start_udp_cycle'] == 20 and early['local_release_at_start'] == 0
    assert all(c['lifetime_flags'] == 0 and c['first_admission_edge'] > c['first_local_release_edge'] >= 2 for c in counters)
    atomic_json(root / 'LEGACY_COLD_START_QA.json', dict(schema='HELIX_LEGACY_COLD_START_QA_V1',
        status='PASS_TWO_BOUNDED_RF_COLD_CLOCK_PROFILES', input=descriptor(root / 'LEGACY_COLD_START_INPUT.json'),
        wire_and_c=descriptor(root / 'LEGACY_RETURN_QA.json'), native=descriptor(root / 'LEGACY_RETURN_NATIVE_QA.json'),
        counts=counters, completed_wire_frames=wire['wire_frames_with_fcs'],
        traces=[descriptor(root / f'work/COLD_RF_TRACE_{i}.tsv') for i in range(2)],
        counter_pins=[descriptor(root / f'work/COLD_RF_COUNTS_{i}.json') for i in range(2)],
        late_profile_internal_reset_pulse_observed=late['sm_reset_low_edges'] > 0,
        old_reset_probes_executed=False, arbitrary_clock_stop_or_warm_recovery_qualified=False,
        vendor_fifo_reset_minimum_cycle_contract_qualified=False, actual_dma_or_firmware_integrated=False,
        physical_clock_reset_io_or_pnr_qualified=False, continuous_throughput_or_25ms_qualified=False,
        rf_stop_qualified=False, p3_dcp_opened=False, hardware_accessed=False, rf_operations=0))
