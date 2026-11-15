`timescale 1ns/1ps
// Opaque constructed contexts; no ADC tick or phase assertion is generated.
module rx_context_admission_miter_tb;
 reg clk=0;always #5 clk=~clk;
 reg resetn=0,rf_resetn=1,global_start=1;
 reg source_window=0,source_active=0,output_active=0,all_source_sof=0;
 reg [511:0] input_context=0;reg [31:0] upstream_faults=0;
 wire enqueue_accepted,retire_accepted,pending;wire [511:0] held_context;
 wire [63:0] source_token_ordinal,observed_windows,observed_source_starts;
 wire [31:0] source_faults,faults,upstream_faults_latched,pending_cycles;

 integer phase=0,checks=0,retired=0,selected=0,trace,n,final_file;
 reg sweep_mode=0,sweep_fire=0,sweep_sof=0;
 wire event_fire=sweep_mode ? sweep_fire:1'b1;
 wire event_sof=sweep_mode ? sweep_sof:all_source_sof;
 wire event_admission_fault;
 rx_window_context_admission #(.MAX_PENDING_CYCLES(8)) dut(.*);
 wire r_enq,r_ret,r_pending;wire [511:0] r_context;
 wire [63:0] r_ordinal,r_windows,r_starts;
 wire [31:0] r_source_faults,r_faults,r_upstream,r_cycles;
 rx_window_context_held #(.MAX_PENDING_CYCLES(8)) reference_guard(
  .enqueue_accepted(r_enq),.retire_accepted(r_ret),.held_context(r_context),
  .source_token_ordinal(r_ordinal),.source_faults(r_source_faults),.faults(r_faults),
  .upstream_faults_latched(r_upstream),.observed_windows(r_windows),.observed_source_starts(r_starts),
  .pending(r_pending),.pending_cycles(r_cycles),.*);
 integer differential_checks=0,cofactor_checks=0,cofactor_accepts=0,sweep;
 reg matrices_start=0;wire fence_done,producer_done;
 wire [31:0] fence_checks,producer_checks,fence_accepts,producer_writes;
 rx_admission_fence_matrix fmatrix(.clk(clk),.start(matrices_start),.done(fence_done),.checks(fence_checks),.accepted(fence_accepts));
 rx_admission_producer_matrix pmatrix(.clk(clk),.start(matrices_start),.done(producer_done),.checks(producer_checks),.writes(producer_writes));
 task compare_guard;
  begin
   differential_checks=differential_checks+1;
   if({enqueue_accepted,retire_accepted,held_context,source_token_ordinal,source_faults,faults,
       upstream_faults_latched,observed_windows,observed_source_starts,pending,pending_cycles} !==
      {r_enq,r_ret,r_context,r_ordinal,r_source_faults,r_faults,r_upstream,r_windows,r_starts,r_pending,r_cycles})
    $fatal(1,"guard differential mismatch phase=%0d sweep=%0d",phase,sweep);
   if(event_fire)begin
    cofactor_checks=cofactor_checks+1;
    if((event_admission_fault || upstream_faults!=0)!==(source_faults!=0 || upstream_faults!=0))
     $fatal(1,"guard event cofactor mismatch phase=%0d sweep=%0d",phase,sweep);
    if(!event_admission_fault && upstream_faults==0)cofactor_accepts=cofactor_accepts+1;
   end
  end
 endtask

 reg done=0,failed=0;
 reg [511:0] expected_held=0;
 task check(input ok,input string why);begin
  checks=checks+1;compare_guard();
  if(ok!==1'b1)begin failed=1;$fatal(1,"window association phase=%0d: %s",phase,why);end
 end endtask
 function automatic [511:0] token(input [63:0] ordinal);
  integer lane;reg [511:0] value;begin
   for(lane=0;lane<8;lane=lane+1)value[lane*64+:64]=ordinal^(64'h123456789abcdef0+lane);
   token=value;
  end
 endfunction
 task reset_guard;
  begin
   @(negedge clk);resetn=0;rf_resetn=1;global_start=1;source_window=0;all_source_sof=0;
   source_active=0;output_active=0;upstream_faults=0;input_context=0;
   #1;check(!enqueue_accepted && !retire_accepted,"reset masks acceptance qualifiers");
   repeat(2)@(posedge clk);#1;
   check(!pending && faults==0 && observed_windows==0 && observed_source_starts==0 && held_context==0,"local reset state and held data clear");
   expected_held=0;
   @(negedge clk);resetn=1;
  end
 endtask
 task automatic step(input push,pop,input [63:0] new_id,input expect_push,expect_pop,
  input [63:0] old_id,input expected_pending,input [31:0] expected_fault,
  input [31:0] upstream=0,input active_in=0,active_out=0,rf=1,gs=1,host_select=0);
  begin
   @(negedge clk);source_window=push;all_source_sof=pop;input_context=token(new_id);
   upstream_faults=upstream;source_active=active_in;output_active=active_out;rf_resetn=rf;global_start=gs;
   #1;
   check(enqueue_accepted===expect_push && retire_accepted===expect_pop,"same-edge association fence");
   check(source_faults==expected_fault,"same-edge fault mask");
   check(held_context===expected_held,"held data independent of live input/error/retirement");
   if(expect_pop)begin
    check(source_token_ordinal==old_id && held_context===token(old_id),"old complete context identity");
    retired=retired+1;if(host_select)selected=selected+1;
    $fdisplay(trace,"%0d %0d %0d %0128h",phase,old_id,host_select,held_context);
   end else check(source_token_ordinal==0 && !retire_accepted,"invalid held data never qualified");
   @(posedge clk);#1;
   check(pending===expected_pending && faults==expected_fault,"pending/fault state");
   if(expect_push)expected_held=token(new_id);
   check(held_context===expected_held,"registered data changes only on accepted window");
  end
 endtask
 initial begin
  trace=$fopen("RX_WINDOW_CONTEXT_RETIRE.tsv","w");
  reset_guard();phase=1;
  for(n=1;n<=24;n=n+1)begin
   step(1,0,n,1,0,0,1,0);
   step(0,1,0,0,1,n,0,0,0,0,0,1,1,n!=8);
  end
  check(retired==24 && selected==23,"all-source/capture-selection denominator");
  $display("PASS all_source24_selected23");
  reset_guard();phase=2;
  step(1,0,1,1,0,0,1,0);step(1,1,2,1,1,1,1,0);step(0,1,0,0,1,2,0,0);
  $display("PASS simultaneous_old_retire_new_source");
  reset_guard();phase=3;
  step(1,0,1,1,0,0,1,0);step(1,0,2,0,0,0,1,1);step(0,1,0,0,0,0,1,1);
  check(observed_windows==1 && observed_source_starts==0,"missing SOF cannot shift a later token");
  $display("PASS missing_entire_sof_fences_next_source");
  reset_guard();phase=4;step(0,1,0,0,0,0,0,2);
  $display("PASS orphan_source_sof");
  reset_guard();phase=5;step(1,1,1,0,0,0,0,2);
  $display("PASS no_empty_same_edge_bypass");
  reset_guard();phase=6;step(1,0,1,1,0,0,1,0);
  step(0,1,0,0,0,0,1,16,32'h80000004);
  check(upstream_faults_latched==32'h80000004,"retained upstream bits");
  $display("PASS current_upstream_fault_fences_retirement");
  reset_guard();phase=7;step(1,0,1,1,0,0,1,0);
  step(0,0,0,0,0,0,1,32,0,0,0,0,1);step(0,1,0,0,0,0,1,32);
  $display("PASS pending_rf_reset_is_sticky_abort");
  reset_guard();phase=8;step(0,0,0,0,0,0,0,32,0,1,0,0,1);
  $display("PASS input_active_reset_before_window");
  reset_guard();phase=9;step(0,0,0,0,0,0,0,32,0,0,1,1,0);
  $display("PASS output_active_global_start_abort");
  reset_guard();phase=10;step(1,0,1,1,0,0,1,0);step(0,1,0,0,1,1,0,0);
  step(0,0,0,0,0,0,0,0,0,0,0,0,1);step(0,0,0,0,0,0,0,0);
  step(1,0,2,1,0,0,1,0);step(0,1,0,0,1,2,0,0);
  check(observed_windows==2 && observed_source_starts==2,"quiet reset preserves local source identity");
  $display("PASS quiet_rf_reset_allows_next_grid");
  reset_guard();phase=11;step(1,0,1,1,0,0,1,0);
  for(n=0;n<7;n=n+1)step(0,0,0,0,0,0,1,0);
  step(0,0,0,0,0,0,1,64);step(0,1,0,0,0,0,1,64);
  check(pending_cycles==7,"timeout freezes original residence");
  $display("PASS missing_final_sof_cycle_timeout");
  reset_guard();phase=12;step(1,0,1,1,0,0,1,0);
  for(n=0;n<7;n=n+1)step(0,0,0,0,0,0,1,0);
  step(0,1,0,0,1,1,0,0);
  $display("PASS sof_on_final_permitted_edge");
  reset_guard();phase=13;
  @(negedge clk);dut.observed_windows=64'hffffffffffffffff;reference_guard.observed_windows=64'hffffffffffffffff;
  step(1,0,1,0,0,0,0,4);
  $display("PASS source_counter_never_wraps");
  reset_guard();phase=14;step(1,0,1,1,0,0,1,0);
  @(negedge clk);source_window=0;dut.observed_source_starts=64'hffffffffffffffff;reference_guard.observed_source_starts=64'hffffffffffffffff;
  step(0,1,0,0,0,0,1,4);
  $display("PASS sof_counter_never_wraps");
  reset_guard();phase=15;step(1,0,1,1,0,0,1,0);
  @(negedge clk);source_window=0;dut.saved_ordinal=99;reference_guard.saved_ordinal=99;
  step(0,1,0,0,0,0,1,8);
  $display("PASS corrupted_ordinal_fence");
  reset_guard();phase=16;step(1,0,1,1,0,0,1,0);
  @(negedge clk);source_window=0;resetn=0;
  #1;check(source_faults==32 && !retire_accepted,"interface reset reports pending abort before clearing");
  reset_guard();step(1,0,1,1,0,0,1,0);step(0,1,0,0,1,1,0,0);
  $display("PASS interface_reset_masks_stale_context");
  reset_guard();phase=17;step(1,0,1,1,0,0,1,0);
  step(1,0,2,0,0,0,1,49,32'h1,0,0,1,0);
  $display("PASS combined_fault_mask");
  reset_guard();phase=18;step(1,0,1,1,0,0,1,0);
  step(0,0,99,0,0,0,1,0);step(0,1,100,0,1,1,0,0);
  $display("PASS live_metadata_changes_do_not_replace_frozen_context");
  reset_guard();phase=19;
  step(0,0,0,0,0,0,0,0,0,0,0,0,1);step(0,1,0,0,0,0,0,2);
  $display("PASS stale_sof_after_quiet_reset_without_token");
  reset_guard();phase=20;step(1,0,1,0,0,0,0,32,0,0,0,0,1);
  $display("PASS source_event_during_reset_is_abort");
  check(retired==31 && selected==23,"final retirement denominator");

  // Deliberately include invalid/corrupted states and raw SOF while event_fire=0.
  // Both implementations see identical states; the original oracle is retained.
  phase=21;sweep_mode=1;
  for(sweep=0;sweep<4096;sweep=sweep+1)begin
   @(negedge clk);
   resetn=(sweep%13!=0);rf_resetn=(sweep%17!=0);global_start=(sweep%19!=0);
   source_window=sweep[0];source_active=sweep[1];output_active=sweep[2];
   sweep_fire=sweep[3];sweep_sof=sweep[4];all_source_sof=sweep_fire && sweep_sof;
   upstream_faults=sweep%7==0 ? 32'h80000001:0;input_context=token(sweep);
   dut.pending=sweep[5];reference_guard.pending=sweep[5];
   dut.pending_cycles=sweep%3==0 ? 7:0;reference_guard.pending_cycles=dut.pending_cycles;
   dut.faults=sweep%11==0 ? 32'd8:0;reference_guard.faults=dut.faults;
   dut.observed_windows=sweep%5==0 ? 64'hffffffffffffffff:64'd15;
   reference_guard.observed_windows=dut.observed_windows;
   dut.observed_source_starts=sweep%6==0 ? 64'hffffffffffffffff:64'd14;
   reference_guard.observed_source_starts=dut.observed_source_starts;
   dut.saved_ordinal=sweep%3==0 ? 99:dut.observed_source_starts+1'b1;
   reference_guard.saved_ordinal=dut.saved_ordinal;
   #1;compare_guard();@(posedge clk);#1;compare_guard();
  end
  check(cofactor_checks>4000 && cofactor_accepts>0,"event cofactor sweep covers accepted and blocked cases");
  $display("PASS guard_cofactor_matrix4096");
  @(negedge clk);matrices_start=1;
  wait(fence_done && producer_done);#1;
  check(fence_checks==8192 && producer_checks==8192 && fence_accepts>0 && producer_writes>0,"state differential matrices complete");
  $display("PASS fence_state_cofactor_matrix4096");
  $display("PASS producer_state_write_matrix4096");
  $fclose(trace);final_file=$fopen("RX_WINDOW_CONTEXT_FINAL.json","w");
  $fdisplay(final_file,"{\"cases\":23,\"checks\":%0d,\"retired\":%0d,\"selected\":%0d,\"guard_differential_checks\":%0d,\"cofactor_checks\":%0d,\"cofactor_accepts\":%0d,\"fence_checks\":%0d,\"fence_accepts\":%0d,\"producer_checks\":%0d,\"producer_writes\":%0d,\"physical_time_or_phase_qualified\":false}",checks,retired,selected,differential_checks,cofactor_checks,cofactor_accepts,fence_checks,fence_accepts,producer_checks,producer_writes);
  $fclose(final_file);done=1;$display("RESULT PASS rx_context_admission_miter_tb");$finish;
 end
endmodule


module rx_admission_fence_matrix(input wire clk,start,output reg done,output reg [31:0] checks,accepted);
 initial begin done=0;checks=0;accepted=0;end
 reg rf_resetn=1,axis_resetn=1,event_fire=0,event_sof=0,event_last=0;
 reg producer_bound=1,producer_valid=0,producer_sent=0,peer_fault=0,request_valid=0,response_received=0;
 reg [63:0] producer_nonce=7,producer_epoch=2,producer_issued=4,source_committed=0;
 reg [31:0] producer_faults=0,source_faults=0,cdc_source_faults=0;
 reg [199:0] request_words=0;reg source_admission_fault=0;
 localparam [63:0] MAX_GRIDS=64'hffffffffffffffff/12;
 rxs1_capture_fence reference_fence(.rf_clk(clk),.rf_resetn(rf_resetn),.axis_resetn(axis_resetn),
  .event_fire(event_fire),.event_sof(event_sof),.event_last(event_last),
  .producer_bound(producer_bound),.producer_valid(producer_valid),.producer_sent(producer_sent),
  .peer_fault(peer_fault),.request_valid(request_valid),.response_received(response_received),
  .producer_nonce(producer_nonce),.producer_epoch(producer_epoch),.producer_issued(producer_issued),
  .source_committed(source_committed),.producer_faults(producer_faults),.source_faults(source_faults),
  .cdc_source_faults(cdc_source_faults),.request_words(request_words));
 rxs1_admission_capture_fence candidate_fence(.rf_clk(clk),.rf_resetn(rf_resetn),.axis_resetn(axis_resetn),
  .event_fire(event_fire),.event_sof(event_sof),.event_last(event_last),.source_admission_fault(source_admission_fault),
  .producer_bound(producer_bound),.producer_valid(producer_valid),.producer_sent(producer_sent),
  .peer_fault(peer_fault),.request_valid(request_valid),.response_received(response_received),
  .producer_nonce(producer_nonce),.producer_epoch(producer_epoch),.producer_issued(producer_issued),
  .source_committed(source_committed),.producer_faults(producer_faults),.source_faults(source_faults),
  .cdc_source_faults(cdc_source_faults),.request_words(request_words));
 integer j;
 task compare;
  begin
   checks=checks+1;
   if({reference_fence.selected_fire,reference_fence.current_error,reference_fence.response_send,reference_fence.response_words,
       reference_fence.faults,reference_fence.running,reference_fence.prepared,reference_fence.in_grid,
       reference_fence.observed_starts,reference_fence.observed_sent,reference_fence.pending,reference_fence.stopping,
       reference_fence.operation,reference_fence.command_cookie,reference_fence.last_command_cookie,
       reference_fence.reserved_cookie,reference_fence.reserved_epoch,reference_fence.reserved_nonce,reference_fence.reserved_first,reference_fence.reset_event} !==
      {candidate_fence.selected_fire,candidate_fence.current_error,candidate_fence.response_send,candidate_fence.response_words,
       candidate_fence.faults,candidate_fence.running,candidate_fence.prepared,candidate_fence.in_grid,
       candidate_fence.observed_starts,candidate_fence.observed_sent,candidate_fence.pending,candidate_fence.stopping,
       candidate_fence.operation,candidate_fence.command_cookie,candidate_fence.last_command_cookie,
       candidate_fence.reserved_cookie,candidate_fence.reserved_epoch,candidate_fence.reserved_nonce,candidate_fence.reserved_first,candidate_fence.reset_event})
    $fatal(1,"fence differential mismatch j=%0d checks=%0d",j,checks);
  end
 endtask
 initial begin
  wait(start);
  for(j=0;j<4096;j=j+1)begin
   @(negedge clk);
   rf_resetn=j%17!=0;axis_resetn=j%13!=0;event_fire=j[0];event_sof=j[1];event_last=j[2];
   producer_bound=j%11!=0;producer_valid=j[3];producer_sent=j[4];peer_fault=j%23==0;
   producer_nonce=j%19==0 ? 9:7;producer_epoch=j%29==0 ? 3:2;
   producer_issued=j%31==0 ? 64'hffffffffffffffff:4;source_committed=j%3==0 ? 0:12;
   producer_faults=j%7==0 ? 1:0;source_faults=j%5==0 ? 32'h10000000:0;cdc_source_faults=j%37==0 ? 1:0;
   // No equality is required off-event; this stresses the cofactor contract.
   source_admission_fault=event_fire ? source_faults!=0:j[5];
   request_valid=j%4==0;response_received=j[6];
   request_words={8'(j%8),64'(j%3==0 ? 10:0),64'(j%9==0 ? 0:7),64'(j%5==0 ? 0:11)};
   reference_fence.faults=j%41==0 ? 2:0;candidate_fence.faults=reference_fence.faults;
   reference_fence.running=j%3!=0;candidate_fence.running=reference_fence.running;
   reference_fence.prepared=j%3==0;candidate_fence.prepared=reference_fence.prepared;
   reference_fence.stopping=j%5==0;candidate_fence.stopping=reference_fence.stopping;
   reference_fence.in_grid=j[7];candidate_fence.in_grid=reference_fence.in_grid;
   reference_fence.observed_starts=j%6==0 ? MAX_GRIDS:0;candidate_fence.observed_starts=reference_fence.observed_starts;
   reference_fence.observed_sent=j%10==0 ? MAX_GRIDS:0;candidate_fence.observed_sent=reference_fence.observed_sent;
   reference_fence.pending=j%8==0;candidate_fence.pending=reference_fence.pending;
   reference_fence.response_send=j%16==0;candidate_fence.response_send=reference_fence.response_send;
   reference_fence.reset_event=j%43==0;candidate_fence.reset_event=reference_fence.reset_event;
   reference_fence.operation=j%4+1;candidate_fence.operation=reference_fence.operation;
   reference_fence.command_cookie=11;candidate_fence.command_cookie=11;
   reference_fence.last_command_cookie=10;candidate_fence.last_command_cookie=10;
   reference_fence.reserved_cookie=10;candidate_fence.reserved_cookie=10;
   reference_fence.reserved_epoch=2;candidate_fence.reserved_epoch=2;
   reference_fence.reserved_nonce=7;candidate_fence.reserved_nonce=7;
   reference_fence.reserved_first=j%9==0 ? 6:5;candidate_fence.reserved_first=reference_fence.reserved_first;
   #1;compare();if(reference_fence.selected_fire)accepted=accepted+1;
   @(posedge clk);#1;compare();
  end
  done=1;
 end
endmodule

module rx_admission_producer_matrix(input wire clk,start,output reg done,output reg [31:0] checks,writes);
 initial begin done=0;checks=0;writes=0;end
 reg rf_resetn=1,axis_resetn=1,bind_valid=0,input_fire=0,input_sof=0,input_last=0,input_lost=0,m_ready=1;
 reg [63:0] bind_nonce=7,input_data=0;
 reg [7:0] input_keep=255;reg [31:0] source_faults=0,meta_flags=0;
 reg [63:0] meta_tick=0,meta_sync_epoch=0,meta_cfo_epoch=0,meta_cpe_epoch=0,meta_nco_epoch=0,meta_clock_epoch=0;
 reg [31:0] meta_tick_num=0,meta_tick_den=0,meta_tick_domain=0;reg write_admission_fault=0;
 rxm1_producer reference_producer(.capture_ready(),.m_data(),.m_valid(),.m_last(),.m_keep(),.bound(),.bound_nonce(),.epoch(),.issued_sequence(),.faults(),.last_source_faults(),.last_fault_epoch(),.last_aborted_epoch(),.last_aborted_sequence(),.last_rejected_epoch(),.last_rejected_sequence(),.sent_valid(),.sent_epoch(),.sent_sequence(),.*);
 rxm1_admission_producer candidate_producer(.capture_ready(),.m_data(),.m_valid(),.m_last(),.m_keep(),.bound(),.bound_nonce(),.epoch(),.issued_sequence(),.faults(),.last_source_faults(),.last_fault_epoch(),.last_aborted_epoch(),.last_aborted_sequence(),.last_rejected_epoch(),.last_rejected_sequence(),.sent_valid(),.sent_epoch(),.sent_sequence(),.*);
 integer j;
 task compare;
  begin
   checks=checks+1;
   if({reference_producer.ram_write,reference_producer.write_address,reference_producer.ram_read,reference_producer.read_address,
       reference_producer.bound,reference_producer.bound_nonce,reference_producer.epoch,reference_producer.issued_sequence,
       reference_producer.faults,reference_producer.last_source_faults,reference_producer.last_fault_epoch,
       reference_producer.last_aborted_epoch,reference_producer.last_aborted_sequence,reference_producer.last_rejected_epoch,reference_producer.last_rejected_sequence,
       reference_producer.m_data,reference_producer.m_valid,reference_producer.m_last,reference_producer.sent_valid,reference_producer.sent_epoch,reference_producer.sent_sequence,
       reference_producer.bank_state[0],reference_producer.bank_state[1],reference_producer.bank_context[0],reference_producer.bank_context[1],
       reference_producer.capturing,reference_producer.capture_bank,reference_producer.send_bank,reference_producer.capture_word,reference_producer.send_word,
       reference_producer.packet_word,reference_producer.packet_index,reference_producer.header_word,reference_producer.send_state,reference_producer.rf_in_reset,reference_producer.axis_ever_up} !==
      {candidate_producer.ram_write,candidate_producer.write_address,candidate_producer.ram_read,candidate_producer.read_address,
       candidate_producer.bound,candidate_producer.bound_nonce,candidate_producer.epoch,candidate_producer.issued_sequence,
       candidate_producer.faults,candidate_producer.last_source_faults,candidate_producer.last_fault_epoch,
       candidate_producer.last_aborted_epoch,candidate_producer.last_aborted_sequence,candidate_producer.last_rejected_epoch,candidate_producer.last_rejected_sequence,
       candidate_producer.m_data,candidate_producer.m_valid,candidate_producer.m_last,candidate_producer.sent_valid,candidate_producer.sent_epoch,candidate_producer.sent_sequence,
       candidate_producer.bank_state[0],candidate_producer.bank_state[1],candidate_producer.bank_context[0],candidate_producer.bank_context[1],
       candidate_producer.capturing,candidate_producer.capture_bank,candidate_producer.send_bank,candidate_producer.capture_word,candidate_producer.send_word,
       candidate_producer.packet_word,candidate_producer.packet_index,candidate_producer.header_word,candidate_producer.send_state,candidate_producer.rf_in_reset,candidate_producer.axis_ever_up})
    $fatal(1,"producer differential mismatch j=%0d checks=%0d",j,checks);
   if(reference_producer.ram_write && reference_producer.memory[reference_producer.write_address] !== candidate_producer.memory[candidate_producer.write_address])
    $fatal(1,"producer prior written memory mismatch j=%0d",j);
  end
 endtask
 initial begin
  wait(start);
  for(j=0;j<4096;j=j+1)begin
   @(negedge clk);
   rf_resetn=j%17!=0;axis_resetn=j%13!=0;bind_valid=j%11==0;bind_nonce=j%19==0 ? 9:7;
   input_fire=j[0];input_sof=j[1];input_keep=j%23==0 ? 127:255;
   input_last=j%3==0;input_lost=j%29==0;input_data=64'h0123456789abcdef^j;
   source_faults=j%7==0 ? 32'h80000000:0;
   write_admission_fault=input_fire ? source_faults!=0:j[2];m_ready=j[3];
   meta_flags=j%31==0 ? 32'h80000000:0;
   reference_producer.bound=j%5!=0;candidate_producer.bound=reference_producer.bound;
   reference_producer.bound_nonce=7;candidate_producer.bound_nonce=7;
   reference_producer.epoch=j%37==0 ? 64'hffffffffffffffff:2;candidate_producer.epoch=reference_producer.epoch;
   reference_producer.issued_sequence=j%41==0 ? 64'hffffffffffffffff:3;candidate_producer.issued_sequence=reference_producer.issued_sequence;
   reference_producer.faults=j%43==0 ? 1:0;candidate_producer.faults=reference_producer.faults;
   reference_producer.bank_state[0]=j[1] ? 0:1;candidate_producer.bank_state[0]=reference_producer.bank_state[0];
   reference_producer.bank_state[1]=j%47==0 ? 1:0;candidate_producer.bank_state[1]=reference_producer.bank_state[1];
   reference_producer.capturing=!j[1];candidate_producer.capturing=reference_producer.capturing;
   reference_producer.capture_bank=0;candidate_producer.capture_bank=0;
   reference_producer.capture_word=j%3==0 ? 12179:100;candidate_producer.capture_word=reference_producer.capture_word;
   #1;compare();if(reference_producer.ram_write)writes=writes+1;
   @(posedge clk);#1;compare();
  end
  done=1;
 end
endmodule
