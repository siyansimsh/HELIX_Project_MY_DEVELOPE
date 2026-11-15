`timescale 1ns/1ps
// RF-local metadata association. One token may await the FIRST source SOF;
// the previous grid's body may still be flowing after that token retires.
// No upstream ready, clock pause, capture-selection input or empty bypass.
// This transports caller assertions; it does not create ADC/phase truth.
module rx_window_context_admission #(
 parameter integer MAX_PENDING_CYCLES=262144
) (
 input wire clk,resetn,rf_resetn,global_start,
 input wire source_window,source_active,output_active,all_source_sof,
 // Raw source coordinate; event_fire is deliberately absent from this cone.
 input wire event_sof,output wire event_admission_fault,
 input wire [511:0] input_context,
 input wire [31:0] upstream_faults,
 output wire enqueue_accepted,retire_accepted,
 output wire [511:0] held_context,
 output wire [63:0] source_token_ordinal,
 output wire [31:0] source_faults,
 output reg [31:0] faults,upstream_faults_latched,
 output reg [63:0] observed_windows,observed_source_starts,
 output reg pending,
 output reg [31:0] pending_cycles
);
 localparam [63:0] MAX64=64'hffffffffffffffff;
 localparam [31:0] F_OVERLAP=1,F_UNDERFLOW=2,F_COUNT=4,F_ORDER=8,
  F_UPSTREAM=16,F_ABORT=32,F_TIMEOUT=64;
 reg [511:0] saved_context=0;
 reg [63:0] saved_ordinal=0;
 reg [31:0] current_error;
 wire lifecycle_abort=(!resetn || !rf_resetn || !global_start) &&
  (pending || source_active || output_active || source_window || all_source_sof);
 initial begin
  if(MAX_PENDING_CYCLES<1 || MAX_PENDING_CYCLES>16777216)
   $fatal(1,"invalid pending metadata cycle bound");
  faults=0;upstream_faults_latched=0;observed_windows=0;
  observed_source_starts=0;pending=0;pending_cycles=0;
 end
 always @* begin
  current_error=0;
  if(lifecycle_abort)current_error=current_error|F_ABORT;
  if(resetn)begin
   if(upstream_faults!=0)current_error=current_error|F_UPSTREAM;
   if(source_window && pending && !all_source_sof)current_error=current_error|F_OVERLAP;
   if(all_source_sof && !pending)current_error=current_error|F_UNDERFLOW;
   if((source_window && observed_windows==MAX64) ||
      (all_source_sof && observed_source_starts==MAX64))current_error=current_error|F_COUNT;
   if(all_source_sof && pending && observed_source_starts!=MAX64 &&
      saved_ordinal!=observed_source_starts+64'd1)current_error=current_error|F_ORDER;
   // A SOF on the final permitted edge retires the existing token. Idle or
   // partial progress cannot extend its original cycle bound.
   if(pending && !all_source_sof && pending_cycles==MAX_PENDING_CYCLES-1)
    current_error=current_error|F_TIMEOUT;
  end
 end
 // Admission is evaluated with event_fire assumed true. The caller adds
 // configuration/network faults and uses this predicate ONLY with event_fire.
 // Actual current_error, every fault bit, and all sequential updates stay intact.
 reg [31:0] admission_error;
 wire admission_lifecycle_abort=(!resetn || !rf_resetn || !global_start) &&
  (pending || source_active || output_active || source_window || event_sof);
 always @* begin
  admission_error=0;
  if(admission_lifecycle_abort)admission_error=admission_error|F_ABORT;
  if(resetn)begin
   if(source_window && pending && !event_sof)admission_error=admission_error|F_OVERLAP;
   if(event_sof && !pending)admission_error=admission_error|F_UNDERFLOW;
   if((source_window && observed_windows==MAX64) ||
      (event_sof && observed_source_starts==MAX64))admission_error=admission_error|F_COUNT;
   if(event_sof && pending && observed_source_starts!=MAX64 &&
      saved_ordinal!=observed_source_starts+64'd1)admission_error=admission_error|F_ORDER;
   // A SOF on the final permitted edge retires the existing token. Idle or
   // partial progress cannot extend its original cycle bound.
   if(pending && !event_sof && pending_cycles==MAX_PENDING_CYCLES-1)
    admission_error=admission_error|F_TIMEOUT;
  end
 end
 assign event_admission_fault=(faults|admission_error)!=0;
 assign source_faults=faults|current_error;
 assign enqueue_accepted=resetn && rf_resetn && global_start && source_window && source_faults==0;
 assign retire_accepted=resetn && rf_resetn && global_start && all_source_sof && pending && source_faults==0;
 // Data is held even while retirement is invalid. Only retire_accepted
 // qualifies a consumer; source_faults still fences this same edge.
 // Avoid a wide error/event mux before downstream metadata validation.
 assign held_context=saved_context;
 assign source_token_ordinal=retire_accepted ? saved_ordinal:64'd0;
 always @(posedge clk)begin
  if(!resetn)begin
   faults<=0;upstream_faults_latched<=0;observed_windows<=0;observed_source_starts<=0;
   pending<=0;pending_cycles<=0;saved_context<=0;saved_ordinal<=0;
  end else begin
   faults<=faults|current_error;
   upstream_faults_latched<=upstream_faults_latched|upstream_faults;
   if(enqueue_accepted)begin
    saved_context<=input_context;saved_ordinal<=observed_windows+64'd1;
    observed_windows<=observed_windows+64'd1;
   end
   if(retire_accepted)observed_source_starts<=observed_source_starts+64'd1;
   case({enqueue_accepted,retire_accepted})
    2'b10,2'b11:begin pending<=1;pending_cycles<=0;end
    2'b01:begin pending<=0;pending_cycles<=0;end
    default:if(pending && source_faults==0)pending_cycles<=pending_cycles+1'b1;
   endcase
  end
 end
endmodule
