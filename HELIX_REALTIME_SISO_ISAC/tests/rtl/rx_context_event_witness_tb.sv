`timescale 1ns/1ps
// Actual admission RTL plus the same passive observer used by the full model.
// CASE0 reproduces the old impossible assertion. CASE1 checks good identities
// including simultaneous old retirement/new enqueue. CASE2/3/4 corrupt only
// the observer's ordinal/payload inputs; no fault is injected into the DUT.
module rx_context_event_witness_tb;
 parameter integer CASE_ID=1;
 reg clk=0;always #5 clk=~clk;
 reg resetn=0,rf_resetn=1,global_start=1;
 reg source_window=0,source_active=0,output_active=0,all_source_sof=0,event_sof=0;
 reg [511:0] input_context=0;reg [31:0] upstream_faults=0;
 wire enqueue_accepted,retire_accepted,pending,event_admission_fault;
 wire [511:0] held_context;wire [63:0] source_token_ordinal,observed_windows,observed_source_starts;
 wire [31:0] source_faults,faults,upstream_faults_latched,pending_cycles;
 reg done=0,failed=0;
 integer f,checks=0;
 rx_window_context_admission #(.MAX_PENDING_CYCLES(32)) dut(.*);
 wire [63:0] witness_ordinal=(CASE_ID==2 && retire_accepted) ? 64'd9:source_token_ordinal;
 wire [511:0] witness_context=(CASE_ID==3 && retire_accepted) ? (held_context^512'd1):
  (CASE_ID==4 && retire_accepted) ? {held_context[511:1],1'bx}:held_context;
 rx_context_event_witness witness(.clk(clk),.resetn(resetn),
  .enqueue(enqueue_accepted),.retire(retire_accepted),.enqueue_context(input_context),
  .retire_context(witness_context),.retire_ordinal(witness_ordinal));
 function automatic [511:0] token(input [63:0] id);
  integer n;begin
   for(n=0;n<8;n=n+1)token[n*64+:64]=64'hfedcba9876543200+(n*17)+id;
  end
 endfunction
 task check(input ok,input string why);begin
  checks=checks+1;
  if(ok!==1'b1)begin
   failed=1;f=$fopen("UNIT_FAILURE.txt","w");$fdisplay(f,"%s",why);$fclose(f);
   $fatal(1,"context witness case%0d: %s",CASE_ID,why);
  end
 end endtask
 task step(input push,pop,input [63:0] id);begin
  @(negedge clk);source_window=push;all_source_sof=pop;event_sof=pop;input_context=token(id);
  @(posedge clk);#1;
 end endtask
 initial begin
  repeat(2)@(posedge clk);@(negedge clk);resetn=1;
  step(1,0,1);
  if(CASE_ID==1)begin
   step(1,1,2);step(0,1,0);
  end else step(0,1,0);
  step(0,0,99);repeat(8)@(posedge clk);#1;
  f=$fopen("UNIT_OBSERVATION.json","w");
  $fdisplay(f,"{\"case\":%0d,\"raw_ordinal\":%0d,\"dut_pending\":%0d,\"dut_faults\":%0d,\"windows\":%0d,\"starts\":%0d,\"witness_enqueues\":%0d,\"witness_retires\":%0d,\"witness_pending\":%0d,\"witness_last_ordinal_hex\":\"%016h\",\"witness_faults\":%0d,\"last_context_hex\":\"%0128h\",\"saved_context_hex\":\"%0128h\"}",
   CASE_ID,source_token_ordinal,pending,source_faults,observed_windows,observed_source_starts,
   witness.enqueues,witness.retires,witness.pending,witness.last_ordinal,witness.faults,
   witness.last_context,witness.saved_context);$fclose(f);
  check(source_faults===0 && !pending && source_token_ordinal===0,"healthy actual DUT has event-qualified idle ordinal zero");
  if(CASE_ID==0)
   check(observed_windows==1 && observed_source_starts==1 && source_token_ordinal==1 && !pending,
    "LEGACY_EPHEMERAL_ORDINAL_FINAL_CHECK");
  check(witness.faults===0,"EVENT_WITNESS_FAULT");
  check(witness.enqueues==2 && witness.retires==2 && witness.last_ordinal==2 && !witness.pending,
   "retained event counts and ordinal");
  check(witness.last_context===token(2) && witness.saved_context===token(2),"complete 512-bit retained identity");
  done=1;$display("RESULT PASS rx_context_event_witness_tb case%0d",CASE_ID);$finish;
 end
 initial begin #10000;check(0,"UNIT_MODEL_TIME_BOUND");end
endmodule
