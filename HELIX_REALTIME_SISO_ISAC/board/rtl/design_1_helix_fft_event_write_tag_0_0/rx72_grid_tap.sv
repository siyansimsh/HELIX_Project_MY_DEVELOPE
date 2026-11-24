`timescale 1ns/1ps
// Qualification fence for the pinned reference's paired, one-based export.
// Observe original ready signals; never drive or replace the original path.
module rx72_grid_tap (
 input wire clk,resetn,enable,profile_ok,
 input wire [31:0] re_data,im_data,
 input wire re_valid,im_valid,re_ready,im_ready,re_last,im_last,
 input wire [3:0] re_keep,im_keep,
 input wire [11:0] count_sc,input wire [4:0] count_symbol,
 input wire marker,fifo_error,
 output wire event_fire,output wire [63:0] event_data,
 output wire [7:0] event_keep,output wire event_sof,event_last,
 output wire [31:0] source_faults,
 output reg [31:0] faults,
 output reg [63:0] observed_starts,observed_complete,
 output reg active
);
 localparam [31:0] F_CONFIG=1,F_LANES=2,F_READY=4,F_KEEP=8,F_COORD=16,
  F_MARKER=32,F_LAST=64,F_FIFO=128,F_RESET=256,F_EXHAUST=512;
 localparam [63:0] MAX64=64'hffffffffffffffff;
 reg [11:0] expected_sc=1;reg [4:0] expected_symbol=1;
 // The lifetime counters advance only on a qualified boundary beat.
 // Cache the limit on that edge so the next beat uses a local flag.
 reg observed_starts_full=0,observed_complete_full=0;
 reg [31:0] current_error;
 wire any_valid=re_valid || im_valid;
 wire first=count_sc==1 && count_symbol==1;
 wire final_word=count_sc==870 && count_symbol==14;
 initial begin faults=0;observed_starts=0;observed_complete=0;active=0;end
 always @* begin
  current_error=0;
  if(active && (!resetn || !enable))current_error=current_error | F_RESET;
  if(active && !profile_ok)current_error=current_error | F_CONFIG;
  if(enable && resetn)begin
   if(fifo_error)current_error=current_error | F_FIFO;
   if(any_valid)begin
    if(!profile_ok)current_error=current_error | F_CONFIG;
    if(re_valid!=im_valid)current_error=current_error | F_LANES;
    // The reference wrapper does not hold its generated output for TREADY.
    // This is an unqualified joint-acceptance boundary, not a measured count
    // of lost UDP packets or proof of a particular physical drop location.
    if(!re_ready || !im_ready)current_error=current_error | F_READY;
    if(re_keep!=15 || im_keep!=15)current_error=current_error | F_KEEP;
    if(count_sc<1 || count_sc>870 || count_symbol<1 || count_symbol>14 ||
       (active ? (count_sc!=expected_sc || count_symbol!=expected_symbol):!first))current_error=current_error | F_COORD;
    if(marker!=first || re_data[0]!=marker || re_data[16]!=marker)current_error=current_error | F_MARKER;
    if(re_last!=final_word || im_last!=final_word)current_error=current_error | F_LAST;
    if((first && observed_starts_full) || (final_word && observed_complete_full))current_error=current_error | F_EXHAUST;
   end
  end
 end
 assign source_faults=faults | current_error;
 assign event_fire=enable && resetn && re_valid && im_valid && re_ready && im_ready && source_faults==0;
 assign event_data={im_data,re_data}; // LE bytes I0,I1,Q0,Q1; do not clear marker bits.
 assign event_keep={im_keep,re_keep};
 assign event_sof=first;assign event_last=final_word;
 always @(posedge clk)begin
  faults<=faults | current_error;
  if(!resetn)begin active<=0;expected_sc<=1;expected_symbol<=1;end
  else if(current_error!=0 || faults!=0)active<=0;
  else if(event_fire)begin
   if(first)begin
    active<=1;
    observed_starts<=observed_starts+1'b1;
    observed_starts_full<=observed_starts==MAX64-64'd1;
   end
   if(final_word)begin
    active<=0;expected_sc<=1;expected_symbol<=1;
    observed_complete<=observed_complete+1'b1;
    observed_complete_full<=observed_complete==MAX64-64'd1;
   end
   else if(count_sc==870)begin expected_sc<=1;expected_symbol<=count_symbol+1'b1;end
   else begin expected_sc<=count_sc+1'b1;expected_symbol<=count_symbol;end
  end
 end
endmodule
