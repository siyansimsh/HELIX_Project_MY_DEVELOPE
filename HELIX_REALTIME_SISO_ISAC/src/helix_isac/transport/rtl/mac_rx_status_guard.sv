`timescale 1ns/1ps
// MAC-exported event ports already belong to logic_clk. Count each port;
// simultaneous bad_frame/bad_fcs are not two unique failed Ethernet frames.
// Ignore only cold startup. Runtime reset/lifetime loss is sticky and never
// re-labels reset-induced status transitions as new valid RX error events.
module mac_rx_status_guard(
 input wire clk,resetn,valid_lifetime,
 input wire bad_frame,bad_fcs,overflow,fifo_bad,fifo_good,
 output reg [63:0] bad_frame_count,bad_fcs_count,overflow_count,fifo_bad_count,good_count,
 output reg [31:0] faults,output wire source_fault
);
 localparam [63:0] MAX64=64'hffffffffffffffff;
 localparam [31:0] F_BAD_FRAME=1,F_BAD_FCS=2,F_OVERFLOW=4,F_FIFO_BAD=8,
  F_EXHAUST=16,F_RESET=32,F_LIFETIME=64;
 reg armed=0,reset_event=0;
 reg [31:0] current_error;
 wire valid_status_lifetime=armed && resetn && !reset_event && valid_lifetime &&
  (faults&(F_RESET|F_LIFETIME))==0;
 initial begin
  bad_frame_count=0;bad_fcs_count=0;overflow_count=0;fifo_bad_count=0;good_count=0;faults=0;
 end
 always @(posedge clk or negedge resetn)
  if(!resetn)reset_event<=1;else if(!armed)reset_event<=0;
 always @(posedge clk)
  if(!armed && resetn && valid_lifetime && !reset_event)armed<=1;
 always @* begin
  current_error=0;
  if(armed)begin
   if(!resetn || reset_event)current_error=current_error|F_RESET;
   if(!valid_lifetime)current_error=current_error|F_LIFETIME;
   if(valid_status_lifetime)begin
    if(bad_frame)current_error=current_error|F_BAD_FRAME;
    if(bad_fcs)current_error=current_error|F_BAD_FCS;
    if(overflow)current_error=current_error|F_OVERFLOW;
    if(fifo_bad)current_error=current_error|F_FIFO_BAD;
    if((bad_frame && bad_frame_count==MAX64) || (bad_fcs && bad_fcs_count==MAX64) ||
       (overflow && overflow_count==MAX64) || (fifo_bad && fifo_bad_count==MAX64) ||
       (fifo_good && good_count==MAX64))current_error=current_error|F_EXHAUST;
   end
  end
 end
 assign source_fault=(faults|current_error)!=0;
 always @(posedge clk)begin
  faults<=faults|current_error;
  if(valid_status_lifetime)begin
   if(bad_frame && bad_frame_count!=MAX64)bad_frame_count<=bad_frame_count+1'b1;
   if(bad_fcs && bad_fcs_count!=MAX64)bad_fcs_count<=bad_fcs_count+1'b1;
   if(overflow && overflow_count!=MAX64)overflow_count<=overflow_count+1'b1;
   if(fifo_bad && fifo_bad_count!=MAX64)fifo_bad_count<=fifo_bad_count+1'b1;
   if(fifo_good && good_count!=MAX64)good_count<=good_count+1'b1;
  end
 end
endmodule
