`timescale 1ns/1ps
// Candidate observer. rf_clk must keep running through synchronous TX reset.
// FF INIT belongs to FPGA configuration; rf_resetn never resets epoch/instance.
module isac_sequence_core (
 input wire rf_clk, rf_resetn,
 input wire instance_valid,
 input wire [63:0] instance_nonce,
 input wire commit_event, release_event, start_event, complete_event,
 input wire [31:0] p3_status_rf,
 output reg [1023:0] state_words
);
 localparam [63:0] MAX64=64'hffffffffffffffff;
 localparam [31:0] P3_FAULT=1, ORDER_FAULT=2, COUNTER_EXHAUSTED=4,
   INSTANCE_FAULT=8, CLOCK_EXHAUSTED=16, EPOCH_EXHAUSTED=32, RESET_PENDING=64;
 reg [63:0] bound_nonce=0, epoch=0, fabric_cycles=0;
 reg [63:0] commits=0, releases=0, starts=0, completions=0;
 reg bound=0, in_reset=0;
 reg [31:0] epoch_faults=0, lifetime_faults=0, last_fault_mask=0;
 reg [63:0] last_fault_epoch=0;
 wire any_event=commit_event || release_event || start_event || complete_event;
 wire multiple_events=(commit_event && (release_event || start_event || complete_event)) ||
   (release_event && (start_event || complete_event)) || (start_event && complete_event);
 wire bad_order=multiple_events ||
   (commit_event && commits!=completions) ||
   (release_event && (releases!=completions || releases==MAX64 || commits!=releases+64'd1)) ||
   (start_event && (starts!=completions || completions==MAX64 || releases!=completions+64'd1)) ||
   (complete_event && (completions==MAX64 || starts!=completions+64'd1 || commits!=starts || releases!=starts));
 wire exhausted=(commit_event && commits==MAX64) || (release_event && releases==MAX64) ||
   (start_event && starts==MAX64) || (complete_event && completions==MAX64);
 wire [31:0] event_faults=(|p3_status_rf[23:18] ? P3_FAULT:0) |
   (bad_order ? ORDER_FAULT:0) | (exhausted ? COUNTER_EXHAUSTED:0);
 wire [31:0] instance_fault=(!bound && instance_valid && rf_resetn) ||
   (bound && instance_valid && instance_nonce!=bound_nonce) ||
   (!bound && any_event && rf_resetn) || (instance_valid && instance_nonce==0) ? INSTANCE_FAULT:0;
 wire [31:0] current_faults=epoch_faults | lifetime_faults | (rf_resetn ? event_faults:0) | instance_fault;
 always @(posedge rf_clk) begin
  if(fabric_cycles==MAX64) lifetime_faults<=lifetime_faults | CLOCK_EXHAUSTED | instance_fault;
  else begin fabric_cycles<=fabric_cycles+64'd1;lifetime_faults<=lifetime_faults | instance_fault;end
  if(!bound && instance_valid && instance_nonce!=0 && !rf_resetn) begin bound_nonce<=instance_nonce;bound<=1;end
  if(!rf_resetn) begin
   if(!in_reset) begin
    if(epoch==MAX64) lifetime_faults<=lifetime_faults | EPOCH_EXHAUSTED | instance_fault | (fabric_cycles==MAX64 ? CLOCK_EXHAUSTED:0);
    else epoch<=epoch+64'd1;
    if(epoch!=0 && (commits!=completions || p3_status_rf[17] || current_faults!=0)) begin
     last_fault_epoch<=epoch;
     last_fault_mask<=(last_fault_epoch==epoch ? last_fault_mask:0) | current_faults |
       ((commits!=completions || p3_status_rf[17]) ? RESET_PENDING:0);
    end
   end
   in_reset<=1;commits<=0;releases<=0;starts<=0;completions<=0;epoch_faults<=0;
  end else begin
   in_reset<=0;epoch_faults<=epoch_faults | event_faults;
   if(current_faults!=0) begin last_fault_epoch<=epoch;last_fault_mask<=(last_fault_epoch==epoch ? last_fault_mask:0) | current_faults;end
   if(commit_event && commits!=MAX64) commits<=commits+64'd1;
   if(release_event && releases!=MAX64) releases<=releases+64'd1;
   if(start_event && starts!=MAX64) starts<=starts+64'd1;
   if(complete_event && completions!=MAX64) completions<=completions+64'd1;
  end
 end
 always @* begin
  state_words=0;
  state_words[0*32+:32]=32'h49535131;
  state_words[1*32+:32]=32'h00010020;
  state_words[2*32+:32]={28'd0,p3_status_rf[16],p3_status_rf[17],bound,rf_resetn};
  state_words[3*32+:32]=current_faults;
  state_words[4*32+:64]=bound_nonce;
  state_words[6*32+:64]=epoch;
  // words 8..9 are filled only by the request-cookie snapshot port.
  state_words[10*32+:64]=fabric_cycles;
  state_words[12*32+:64]=commits;state_words[14*32+:64]=releases;
  state_words[16*32+:64]=starts;state_words[18*32+:64]=completions;
  state_words[20*32+:32]=p3_status_rf;
  state_words[21*32+:32]=32'hf;state_words[22*32+:32]=1;
  state_words[24*32+:64]=last_fault_epoch;state_words[26*32+:32]=last_fault_mask;
  state_words[27*32+:32]=lifetime_faults;
 end
endmodule
