`timescale 1ns/1ps
// One binding per configuration. TX reset does not reset either handshake.
module isac_instance_bridge (
 input wire axi_clk,rf_clk,rf_resetn,
 input wire bind_valid,
 input wire [63:0] bind_nonce,
 input wire core_bound,
 input wire [63:0] core_nonce,
 output wire bind_ready,
 output reg bind_busy,bound_axi,bind_fault,
 output reg [63:0] nonce_axi,
 output wire instance_valid,
 output wire [63:0] instance_nonce
);
 initial begin bind_busy=0;bound_axi=0;bind_fault=0;nonce_axi=0;end
 reg request_send=0;reg [63:0] request_nonce=0;
 wire request_received,rf_request;wire [63:0] rf_nonce;
 assign bind_ready=!bound_axi && !bind_busy && !request_send && !request_received && !bind_fault;
 xpm_cdc_handshake #(.WIDTH(64),.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1)) req (
  .src_clk(axi_clk),.src_in(request_nonce),.src_send(request_send),.src_rcv(request_received),
  .dest_clk(rf_clk),.dest_out(rf_nonce),.dest_req(rf_request),.dest_ack(1'b0));
 reg rf_bound=0,rf_pending=0,response_pending=0,response_send=0;
 reg [63:0] rf_bound_nonce=0,accepted_nonce=0;
 reg [64:0] response_words=0,pending_words=0;
 wire response_received,axi_response;wire [64:0] axi_words;
 // The core samples this pulse on the same edge as the request is accepted.
 assign instance_valid=rf_bound || (rf_request && !rf_resetn && !core_bound && rf_nonce!=0);
 assign instance_nonce=rf_bound ? rf_bound_nonce:rf_nonce;
 always @(posedge rf_clk) begin
  if(rf_request) begin
   if(!rf_resetn && !core_bound && !rf_bound && rf_nonce!=0) begin accepted_nonce<=rf_nonce;rf_pending<=1;end
   else begin pending_words<={1'b0,rf_nonce};response_pending<=1;end
  end
  if(rf_pending) begin
   rf_pending<=0;
   if(core_bound && core_nonce==accepted_nonce) begin
    rf_bound<=1;rf_bound_nonce<=accepted_nonce;pending_words<={1'b1,accepted_nonce};
   end else pending_words<={1'b0,accepted_nonce};
   response_pending<=1;
  end
  if(!response_send && !response_received && response_pending) begin response_words<=pending_words;response_send<=1;response_pending<=0;end
  else if(response_send && response_received)response_send<=0;
 end
 xpm_cdc_handshake #(.WIDTH(65),.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1)) ack (
  .src_clk(rf_clk),.src_in(response_words),.src_send(response_send),.src_rcv(response_received),
  .dest_clk(axi_clk),.dest_out(axi_words),.dest_req(axi_response),.dest_ack(1'b0));
 always @(posedge axi_clk) begin
  if(bind_valid)begin
   if(!bind_ready || bind_nonce==0)bind_fault<=1;
   else begin request_nonce<=bind_nonce;request_send<=1;bind_busy<=1;end
  end
  if(request_send && request_received)request_send<=0;
  if(axi_response)begin
   if(!bind_busy || !axi_words[64] || axi_words[63:0]!=request_nonce)bind_fault<=1;
   else begin nonce_axi<=axi_words[63:0];bound_axi<=1;end
   bind_busy<=0;
  end
 end
endmodule
