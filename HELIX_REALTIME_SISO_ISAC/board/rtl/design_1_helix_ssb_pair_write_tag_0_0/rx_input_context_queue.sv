`timescale 1ns/1ps
// Isolated RF-domain token transport. Metadata is opaque; no clock, phase,
// FFT identity, or physical qualification is generated here. The caller must
// enqueue every observed first input and retire every structurally valid
// source SOF, including grids not selected for Host capture.
//
// resetn starts a new local lifetime and masks stale RAM. Any pipeline abort,
// epoch ambiguity, lane error, or timeout must reach abort_lifetime or
// upstream_faults. Rearming requires an externally proven pipeline flush and
// metadata lifetime binding. FIFO order alone cannot prove a missing FFT SOF
// did not occur, or identify a source grid after an unobserved pipeline fault.
module rx_input_context_queue #(
 parameter integer DEPTH=4,
 parameter integer CONTEXT_WIDTH=512
) (
 input wire clk,resetn,
 input wire first_input,all_source_sof,abort_lifetime,
 input wire [31:0] upstream_faults,
 input wire [CONTEXT_WIDTH-1:0] input_context,
 output wire enqueue_accepted,retire_accepted,
 output wire [CONTEXT_WIDTH-1:0] source_context,
 output wire [63:0] source_token_ordinal,
 output wire [31:0] source_faults,
 output reg [31:0] faults,upstream_faults_latched,
 output reg [63:0] observed_inputs,observed_source_starts,
 output wire [31:0] queued
);
 localparam integer PTR_WIDTH=$clog2(DEPTH);
 localparam integer COUNT_WIDTH=$clog2(DEPTH+1);
 localparam [63:0] MAX64=64'hffffffffffffffff;
 localparam [31:0] F_OVERFLOW=1,F_UNDERFLOW=2,F_COUNT=4,
  F_ABORT=8,F_UPSTREAM=16,F_ORDER=32;
 reg [PTR_WIDTH-1:0] read_ptr=0,write_ptr=0;
 reg [COUNT_WIDTH-1:0] count=0;
 reg [CONTEXT_WIDTH-1:0] contexts[0:DEPTH-1];
 reg [63:0] ordinals[0:DEPTH-1];
 reg [31:0] current_error;
 wire head_available=count!=0;
 initial begin
  if(DEPTH<2 || DEPTH>16 || CONTEXT_WIDTH<1)$fatal(1,"invalid context queue dimensions");
  faults=0;upstream_faults_latched=0;observed_inputs=0;observed_source_starts=0;
 end
 always @* begin
  current_error=0;
  if(resetn)begin
   if(abort_lifetime)current_error=current_error|F_ABORT;
   if(upstream_faults!=0)current_error=current_error|F_UPSTREAM;
   // Deliberately no empty-queue bypass: the real FFT has nonzero latency.
   // A SOF without an earlier token is an error, even alongside a new input.
   if(all_source_sof && !head_available)current_error=current_error|F_UNDERFLOW;
   if(first_input && count==DEPTH && !all_source_sof)current_error=current_error|F_OVERFLOW;
   if((first_input && observed_inputs==MAX64) ||
      (all_source_sof && observed_source_starts==MAX64))current_error=current_error|F_COUNT;
   if(all_source_sof && head_available && observed_source_starts!=MAX64 &&
      ordinals[read_ptr]!=observed_source_starts+64'd1)current_error=current_error|F_ORDER;
  end
 end
 assign source_faults=faults|current_error;
 assign enqueue_accepted=resetn && first_input && source_faults==0;
 assign retire_accepted=resetn && all_source_sof && head_available && source_faults==0;
 assign source_context=retire_accepted ? contexts[read_ptr]:{CONTEXT_WIDTH{1'b0}};
 assign source_token_ordinal=retire_accepted ? ordinals[read_ptr]:64'd0;
 assign queued=count;
 always @(posedge clk)begin
  if(!resetn)begin
   read_ptr<=0;write_ptr<=0;count<=0;
   faults<=0;upstream_faults_latched<=0;observed_inputs<=0;observed_source_starts<=0;
  end else begin
   faults<=faults|current_error;
   upstream_faults_latched<=upstream_faults_latched|upstream_faults;
   if(enqueue_accepted)begin
    contexts[write_ptr]<=input_context;ordinals[write_ptr]<=observed_inputs+64'd1;
    observed_inputs<=observed_inputs+64'd1;
    write_ptr<=write_ptr==DEPTH-1 ? 0:write_ptr+1'b1;
   end
   if(retire_accepted)begin
    observed_source_starts<=observed_source_starts+64'd1;
    read_ptr<=read_ptr==DEPTH-1 ? 0:read_ptr+1'b1;
   end
   case({enqueue_accepted,retire_accepted})
    2'b10:count<=count+1'b1;
    2'b01:count<=count-1'b1;
    default:count<=count;
   endcase
  end
 end
endmodule
