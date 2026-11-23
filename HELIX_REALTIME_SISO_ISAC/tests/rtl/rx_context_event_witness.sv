`timescale 1ns/1ps
// Passive testbench observer. Sample identity only on accepted events; the
// DUT's event-qualified ordinal is deliberately not required to persist.
module rx_context_event_witness(
 input wire clk,resetn,enqueue,retire,
 input wire [511:0] enqueue_context,retire_context,
 input wire [63:0] retire_ordinal
);
 localparam [31:0] F_UNKNOWN=1,F_OVERLAP=2,F_ORPHAN=4,
  F_ORDINAL=8,F_CONTEXT=16,F_OVERFLOW=32;
 reg [31:0] faults=0,next_faults;
 reg [63:0] enqueues=0,retires=0,last_ordinal=0;
 reg pending=0;
 reg [511:0] saved_context=0,last_context=0;
 always @(posedge clk)begin
  if(resetn===1'b0)begin
   faults<=0;enqueues<=0;retires<=0;last_ordinal<=0;
   pending<=0;saved_context<=0;last_context<=0;
  end else begin
   next_faults=faults;
   if(resetn!==1'b1 || $isunknown({enqueue,retire}))next_faults=next_faults|F_UNKNOWN;
   if(enqueue===1'b1)begin
    if($isunknown(enqueue_context))next_faults=next_faults|F_UNKNOWN;
    if(pending && retire!==1'b1)next_faults=next_faults|F_OVERLAP;
    if(enqueues==64'hffffffffffffffff)next_faults=next_faults|F_OVERFLOW;
    else enqueues<=enqueues+64'd1;
    saved_context<=enqueue_context;
   end
   if(retire===1'b1)begin
    if($isunknown({retire_ordinal,retire_context}))next_faults=next_faults|F_UNKNOWN;
    if(!pending)next_faults=next_faults|F_ORPHAN;
    if(retire_ordinal!==(retires+64'd1))next_faults=next_faults|F_ORDINAL;
    if(retire_context!==saved_context)next_faults=next_faults|F_CONTEXT;
    if(retires==64'hffffffffffffffff)next_faults=next_faults|F_OVERFLOW;
    else retires<=retires+64'd1;
    last_ordinal<=retire_ordinal;last_context<=retire_context;
   end
   case({enqueue,retire})
    2'b10,2'b11:pending<=1;
    2'b01:pending<=0;
    default:;
   endcase
   faults<=next_faults;
  end
 end
endmodule
