`timescale 1ns/1ps
// RF-domain admission fence. PREPARE reserves an identity while no new grid
// may enter. STOP preserves the current grid and then drains complete banks.
module rxs1_admission_capture_fence (
 input wire rf_clk,rf_resetn,axis_resetn,
 input wire event_fire,event_sof,event_last,
 // Zero iff source_faults==0 on an actual event; diagnostics retain source_faults.
 input wire source_admission_fault,
 output wire selected_fire,
 input wire producer_bound,input wire [63:0] producer_nonce,producer_epoch,producer_issued,
 input wire producer_valid,producer_sent,
 input wire [31:0] producer_faults,source_faults,cdc_source_faults,
 input wire [63:0] source_committed,
 input wire peer_fault,
 input wire request_valid,input wire [199:0] request_words,
 output reg response_send,input wire response_received,output reg [1023:0] response_words,
 output reg [31:0] faults,
 output reg running,prepared,in_grid,
 output reg [63:0] observed_starts,observed_sent
);
 localparam [63:0] MAX_GRIDS=64'hffffffffffffffff/64'd12;
 localparam [7:0] PREPARE=1,START=2,STOP=3,SNAPSHOT=4;
 reg pending=0,stopping=0;
 reg [7:0] operation=0;
 reg [63:0] command_cookie=0,last_command_cookie=0;
 reg [63:0] reserved_cookie=0,reserved_epoch=0,reserved_nonce=0,reserved_first=0;
 reg reset_event=0;
 wire sensitive_reset=!rf_resetn && (prepared || running || stopping || in_grid);
 always @(posedge rf_clk or posedge sensitive_reset)if(sensitive_reset)reset_event<=1;
 wire [63:0] requested_cookie=request_words[63:0];
 wire [63:0] requested_nonce=request_words[127:64];
 wire [63:0] requested_ticket=request_words[191:128];
 wire [7:0] requested_op=request_words[199:192];
 wire stop_now=request_valid && requested_op==STOP;
 wire wants_event=rf_resetn && axis_resetn &&
  ((running && (in_grid || event_sof) && !(stop_now && !in_grid)) || (stopping && in_grid));
 wire wants_token=event_fire && wants_event;
 reg [31:0] common_error;
 always @* begin
  common_error=0;
  if(reset_event || sensitive_reset)common_error=common_error|4;
  if(producer_faults!=0 || cdc_source_faults!=0)common_error=common_error|8;
  if(peer_fault)common_error=common_error|16;
  if((prepared || running || stopping) && (producer_nonce!=reserved_nonce || producer_epoch!=reserved_epoch))common_error=common_error|32;
  if(producer_sent && observed_sent==MAX_GRIDS)common_error=common_error|2;
  if(request_valid)begin
   if(pending || response_send || requested_cookie==0 || requested_cookie<=last_command_cookie ||
      !producer_bound || requested_nonce==0 || requested_nonce!=producer_nonce ||
      requested_op<PREPARE || requested_op>SNAPSHOT)common_error=common_error|1;
   else case(requested_op)
    PREPARE:if(running || prepared || stopping || requested_ticket!=0)common_error=common_error|1;
    START:if(!prepared || running || stopping || requested_ticket!=reserved_cookie ||
      producer_epoch!=reserved_epoch || producer_issued==64'hffffffffffffffff || producer_issued+1'b1!=reserved_first)common_error=common_error|1;
    STOP:if(requested_ticket!=0)common_error=common_error|1;
    SNAPSHOT:if(requested_ticket!=0)common_error=common_error|1;
   endcase
  end
 end
 // Diagnostic error is bit-for-bit the original expression. Admission uses
 // the event_fire=true cofactor, removing event_fire -> error -> selected_fire.
 wire start_exhausted=event_sof && observed_starts==MAX_GRIDS;
 wire [31:0] current_error=common_error | (source_faults!=0 ? 32'd8:32'd0) |
  (wants_token && start_exhausted ? 32'd2:32'd0);
 assign selected_fire=event_fire && wants_event && faults==0 && common_error==0 &&
  !source_admission_fault && !start_exhausted;
 wire rf_quiet=!in_grid && !selected_fire && !producer_valid && observed_starts==observed_sent &&
  source_committed==observed_sent*64'd12 && producer_bound && producer_epoch!=0 && rf_resetn && axis_resetn;
 function automatic [1023:0] bank(input [7:0] op,input [63:0] first_sequence,ticket,
  input prep,run,fenced,input [31:0] error_mask);
  reg [1023:0] value;reg [31:0] flags;
  begin
   flags=(producer_bound ? 1:0)|(prep ? 2:0)|(run ? 4:0)|(stopping && !fenced ? 8:0)|
    (fenced ? 16:0)|(error_mask!=0 ? 64:0)|(op==START ? 128:0)|(op==STOP ? 256:0)|
    (op==START || op==SNAPSHOT || error_mask!=0 ? 512:0);
   value=0;value[0+:32]=32'h31535852;value[32+:32]=1;value[64+:32]=32;value[96+:32]=flags;
   value[4*32+:64]=producer_nonce;value[6*32+:64]=producer_epoch;value[8*32+:64]=command_cookie;
   value[10*32+:64]=first_sequence;value[12*32+:64]=producer_issued;
   value[14*32+:64]=observed_starts;value[16*32+:64]=observed_sent;value[18*32+:64]=source_committed;
   value[24*32+:32]=producer_faults;value[25*32+:32]=source_faults;value[26*32+:32]=cdc_source_faults;
   value[28*32+:32]=error_mask;value[29*32+:32]={24'd0,op};value[30*32+:64]=ticket;
   bank=value;
  end
 endfunction
 initial begin response_send=0;response_words=0;faults=0;running=0;prepared=0;in_grid=0;observed_starts=0;observed_sent=0;end
 always @(posedge rf_clk)begin
  faults<=faults|current_error;
  if(selected_fire)begin
   if(event_sof)begin in_grid<=1;observed_starts<=observed_starts+1'b1;end
   if(event_last)in_grid<=0;
  end
  if(producer_sent && observed_sent!=MAX_GRIDS)observed_sent<=observed_sent+1'b1;
  if(!rf_resetn || !axis_resetn || faults!=0 || current_error!=0)begin running<=0;in_grid<=0;end
  if(response_send && response_received)response_send<=0;
  if(request_valid && !pending && !response_send)begin
   operation<=requested_op;command_cookie<=requested_cookie;last_command_cookie<=requested_cookie;pending<=1;
   if(faults==0 && current_error==0)case(requested_op)
    START:begin running<=1;prepared<=0;end
    STOP:begin running<=0;prepared<=0;stopping<=1;reserved_epoch<=producer_epoch;reserved_nonce<=producer_nonce;end
   endcase
  end
  if(pending && !response_send && !response_received)begin
   if(faults!=0 || current_error!=0)begin
    response_words<=bank(operation,reserved_first,reserved_cookie,0,0,0,faults|current_error);response_send<=1;pending<=0;running<=0;prepared<=0;stopping<=0;
   end else if(operation==PREPARE && rf_quiet)begin
    if(producer_issued==64'hffffffffffffffff || observed_starts==MAX_GRIDS)faults<=faults|2;
    else begin
     reserved_cookie<=command_cookie;reserved_epoch<=producer_epoch;reserved_nonce<=producer_nonce;reserved_first<=producer_issued+1'b1;prepared<=1;
     response_words<=bank(operation,producer_issued+1'b1,command_cookie,1,0,1,0);response_send<=1;pending<=0;
    end
   end else if(operation==STOP && rf_quiet)begin
    response_words<=bank(operation,reserved_first,reserved_cookie,0,0,1,0);response_send<=1;pending<=0;stopping<=0;
   end else if(operation==START || operation==SNAPSHOT)begin
    response_words<=bank(operation,reserved_first,reserved_cookie,prepared,running,0,0);response_send<=1;pending<=0;
   end
  end
 end
endmodule
