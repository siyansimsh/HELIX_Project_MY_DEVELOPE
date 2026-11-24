`timescale 1ns/1ps
// RF-domain admission fence. PREPARE reserves an identity while no new grid
// may enter. STOP preserves the current grid and then drains complete banks.
module rxs1_admission_capture_fence (
 input wire rf_clk,rf_resetn,axis_resetn,
 input wire event_fire,event_sof,accepted_sof_rf,accepted_last_rf,recorded_sof_rf,
 // Zero iff source_faults==0 on an actual event; diagnostics retain source_faults.
 input wire source_admission_fault,
 output wire selected_fire,
 input wire producer_bound,input wire [63:0] producer_nonce,producer_epoch,producer_issued,producer_next,
 input wire producer_full,
 input wire producer_valid,producer_sent,
 input wire [31:0] producer_faults,source_faults,cdc_source_faults,
 input wire [63:0] source_committed,
 input wire peer_fault,
 input wire request_valid,rf_delivery,rf_transport_stop,rf_grant_delivery,input wire [199:0] request_words,
 input wire [199:0] transport_payload,grant_payload,
 output reg response_send,input wire response_received,output reg [1023:0] response_words,
 output reg [31:0] faults,
 output reg running,prepared,in_grid,
 output wire [63:0] observed_starts,output reg [63:0] observed_sent
);
 localparam [63:0] MAX_GRIDS=64'hffffffffffffffff/64'd12;
 localparam [7:0] PREPARE=1,START=2,STOP=3,SNAPSHOT=4;
 reg pending=0,stopping=0;
 reg [7:0] operation=0;
 reg [63:0] command_cookie=0,last_command_cookie=0;
 reg [63:0] reserved_cookie=0,reserved_epoch=0,reserved_nonce=0,reserved_first=0;
 reg reset_event=0;
 wire reservation_live=prepared || running || stopping;
 // On an idle-to-owned transition this captures the same identity the
 // command would reserve. A healthy STOP while already owned can only
 // reserve the identity that is already held, as checked by common_error.
 always @(posedge rf_clk)
  if(!reservation_live)begin
   reserved_epoch<=producer_epoch;
   reserved_nonce<=producer_nonce;
  end
 wire sensitive_reset=!rf_resetn && (prepared || running || stopping || in_grid);
 always @(posedge rf_clk or posedge sensitive_reset)if(sensitive_reset)reset_event<=1;
 wire [63:0] requested_cookie=request_words[63:0];
 wire [7:0] requested_op=request_words[199:192];
 // The transport STOP is decoded before the START payload mux. A
 // granted START cannot supply a STOP opcode.
 wire stop_now=rf_transport_stop;
 wire wants_event=rf_resetn && axis_resetn &&
  ((running && (in_grid || event_sof) && !(stop_now && !in_grid)) || (stopping && in_grid));
 wire wants_token=event_fire && wants_event;
 reg [31:0] lifetime_error;
 reg request_error;
 // Payload validation stays adjacent to each RF-side receiver. A raw
 // grant selects its complete payload verdict, like the existing data mux.
 function automatic invalid_payload(input [199:0] words,
  input [63:0] previous_cookie,bound_nonce,prepare_cookie);
  reg [7:0] op;
  reg [63:0] cookie,nonce,ticket;
  begin
   {op,ticket,nonce,cookie}=words;
   invalid_payload=cookie==0 || cookie<=previous_cookie || nonce==0 ||
                   nonce!=bound_nonce || op<PREPARE || op>SNAPSHOT;
   case(op)
    START: invalid_payload=invalid_payload || ticket!=prepare_cookie;
    PREPARE,STOP,SNAPSHOT: invalid_payload=invalid_payload || ticket!=0;
   endcase
  end
 endfunction
 (* keep = "true" *) wire transport_payload_bad=invalid_payload(
  transport_payload,last_command_cookie,producer_nonce,reserved_cookie);
 (* keep = "true" *) wire grant_payload_bad=invalid_payload(
  grant_payload,last_command_cookie,producer_nonce,reserved_cookie);
 wire selected_payload_bad=rf_grant_delivery ? grant_payload_bad : transport_payload_bad;
 always @* begin
  lifetime_error=0;
  request_error=0;
  if(reset_event || sensitive_reset)lifetime_error=lifetime_error|4;
  if(producer_faults!=0 || cdc_source_faults!=0)lifetime_error=lifetime_error|8;
  if(peer_fault)lifetime_error=lifetime_error|16;
  if(reservation_live && (producer_nonce!=reserved_nonce || producer_epoch!=reserved_epoch))lifetime_error=lifetime_error|32;
  if(producer_sent && observed_sent==MAX_GRIDS)lifetime_error=lifetime_error|2;
  if(request_valid)begin
   if(pending || response_send || !producer_bound || selected_payload_bad)request_error=1;
   else case(requested_op)
    PREPARE:if(running || prepared || stopping)request_error=1;
    START:if(!prepared || running || stopping ||
      producer_epoch!=reserved_epoch || producer_full || producer_next!=reserved_first)request_error=1;
   endcase
  end
 end
 // Diagnostic error is bit-for-bit the original expression. Admission uses
 // the event_fire=true cofactor, removing event_fire -> error -> selected_fire.
 reg [63:0] start_count=0;
 wire [63:0] start_ahead=start_count+1'b1;
 // Include the previous edge's accepted SOF in status and limit checks
 // while the registered event retires into the count.
 assign observed_starts=recorded_sof_rf ? start_ahead : start_count;
 wire start_exhausted=event_sof && observed_starts==MAX_GRIDS;
 wire [31:0] lifetime_and_source_error=lifetime_error | (source_faults!=0 ? 32'd8:32'd0) |
  (wants_token && start_exhausted ? 32'd2:32'd0);
 // The serialized owner completes and releases the previous response
 // before requesting another START. Treat any raw grant while busy as a
 // fault immediately, even when its identity is bad.
 wire grant_overlap=rf_grant_delivery && (pending || response_send);
 wire [31:0] current_error=lifetime_and_source_error | {31'd0,(request_error || grant_overlap)};
 // A response already in progress must not inspect a new command payload.
 // Physical delivery is sufficient to detect a conflict.
 reg [31:0] pending_error;
 always @* begin
  pending_error=lifetime_and_source_error;
  if(rf_delivery)pending_error[0]=1;
 end
 assign selected_fire=event_fire && wants_event && faults==0 && lifetime_error==0 && !request_error && !grant_overlap &&
  !source_admission_fault && !start_exhausted;
 // Healthy PREPARE and STOP are pending with running already low.
 // When also outside a grid, neither can admit input on its snapshot edge.
 // Compare both values first and select at the registered SOF event.
 (* keep = "true" *) wire starts_match_before=start_count==observed_sent;
 (* keep = "true" *) wire starts_match_after=start_ahead==observed_sent;
 wire starts_match=recorded_sof_rf ? starts_match_after : starts_match_before;
 // One retired grid corresponds to 12 committed packets. Store the
 // packet count in units of four, with the low two bits implicit.
 reg [61:0] sent_quads=0;
 wire advance_sent=producer_sent && observed_sent!=MAX_GRIDS;
 wire carry_16=sent_quads[15:0]>=16'hfffd;
 wire carry_32=(&sent_quads[31:16]) && carry_16;
 wire carry_48=(&sent_quads[47:32]) && carry_32;
 wire rf_quiet=!running && !in_grid && !producer_valid && starts_match &&
  source_committed=={sent_quads,2'b00} && producer_bound && producer_epoch!=0 && rf_resetn && axis_resetn;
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
 initial begin response_send=0;response_words=0;faults=0;running=0;prepared=0;in_grid=0;observed_sent=0;end
 always @(posedge rf_clk)begin
  faults<=faults|current_error;
  if(accepted_sof_rf)in_grid<=1;
  if(accepted_last_rf)in_grid<=0;
  if(recorded_sof_rf)start_count<=start_ahead;
  if(advance_sent)begin
   observed_sent<=observed_sent+1'b1;
   sent_quads[15:0]<=sent_quads[15:0]+16'd3;
   if(carry_16)sent_quads[31:16]<=sent_quads[31:16]+1'b1;
   if(carry_32)sent_quads[47:32]<=sent_quads[47:32]+1'b1;
   if(carry_48)sent_quads[61:48]<=sent_quads[61:48]+1'b1;
  end
  if(!rf_resetn || !axis_resetn || faults!=0 || current_error!=0)begin running<=0;in_grid<=0;end
  if(response_send && response_received)response_send<=0;
  if(request_valid && !pending && !response_send)begin
   operation<=requested_op;command_cookie<=requested_cookie;last_command_cookie<=requested_cookie;pending<=1;
   if(faults==0 && current_error==0)case(requested_op)
    START:begin running<=1;prepared<=0;end
    STOP:begin running<=0;prepared<=0;stopping<=1;end
   endcase
  end
  if(pending && !response_send && !response_received)begin
   // The draft bank is private until this edge raises SEND.
   // Keep it stable throughout the CDC handshake.
   if(faults!=0 || pending_error!=0)
    response_words<=bank(operation,reserved_first,reserved_cookie,0,0,0,faults|pending_error);
   else if(operation==PREPARE)
    response_words<=bank(operation,producer_next,command_cookie,1,0,1,0);
   else if(operation==STOP)
    response_words<=bank(operation,reserved_first,reserved_cookie,0,0,1,0);
   else
    response_words<=bank(operation,reserved_first,reserved_cookie,prepared,running,0,0);
   if(faults!=0 || pending_error!=0)begin
    response_send<=1;pending<=0;running<=0;prepared<=0;stopping<=0;
   end else if(operation==PREPARE && rf_quiet)begin
    if(producer_full || observed_starts==MAX_GRIDS)faults<=faults|2;
    else begin
     reserved_cookie<=command_cookie;reserved_first<=producer_next;prepared<=1;
     response_send<=1;pending<=0;
    end
   end else if(operation==STOP && rf_quiet)begin
    response_send<=1;pending<=0;stopping<=0;
   end else if(operation==START || operation==SNAPSHOT)begin
    response_send<=1;pending<=0;
   end
  end
 end
 // synthesis translate_off
 always @(posedge rf_clk)
  if(pending && (operation==PREPARE || operation==STOP) && faults==0 && current_error==0)
   assert (!running && (!rf_quiet || !selected_fire)) else $fatal(1,"Invalid RXR quiescence phase");
 always @(posedge rf_clk)
  if(!producer_full &&
    ((pending && operation==PREPARE && rf_quiet && faults==0 && current_error==0) ||
     (request_valid && requested_op==START && prepared && !running && !stopping)))
    assert (producer_next==producer_issued+64'd1) else $fatal(1,"Idle next sequence is not the active identity");
 // synthesis translate_on
endmodule
