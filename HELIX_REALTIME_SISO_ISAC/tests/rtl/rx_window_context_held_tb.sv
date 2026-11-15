`timescale 1ns/1ps
// Opaque constructed contexts; no ADC tick or phase assertion is generated.
module rx_window_context_held_tb;
 reg clk=0;always #5 clk=~clk;
 reg resetn=0,rf_resetn=1,global_start=1;
 reg source_window=0,source_active=0,output_active=0,all_source_sof=0;
 reg [511:0] input_context=0;reg [31:0] upstream_faults=0;
 wire enqueue_accepted,retire_accepted,pending;wire [511:0] held_context;
 wire [63:0] source_token_ordinal,observed_windows,observed_source_starts;
 wire [31:0] source_faults,faults,upstream_faults_latched,pending_cycles;
 rx_window_context_held #(.MAX_PENDING_CYCLES(8)) dut(.*);
 integer phase=0,checks=0,retired=0,selected=0,trace,n,final_file;
 reg done=0,failed=0;
 reg [511:0] expected_held=0;
 task check(input ok,input string why);begin
  checks=checks+1;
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
  @(negedge clk);dut.observed_windows=64'hffffffffffffffff;
  step(1,0,1,0,0,0,0,4);
  $display("PASS source_counter_never_wraps");
  reset_guard();phase=14;step(1,0,1,1,0,0,1,0);
  @(negedge clk);source_window=0;dut.observed_source_starts=64'hffffffffffffffff;
  step(0,1,0,0,0,0,1,4);
  $display("PASS sof_counter_never_wraps");
  reset_guard();phase=15;step(1,0,1,1,0,0,1,0);
  @(negedge clk);source_window=0;dut.saved_ordinal=99;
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
  $fclose(trace);final_file=$fopen("RX_WINDOW_CONTEXT_FINAL.json","w");
  $fdisplay(final_file,"{\"cases\":20,\"checks\":%0d,\"retired\":%0d,\"selected\":%0d,\"physical_time_or_phase_qualified\":false}",checks,retired,selected);
  $fclose(final_file);done=1;$display("RESULT PASS rx_window_context_held_tb");$finish;
 end
endmodule
