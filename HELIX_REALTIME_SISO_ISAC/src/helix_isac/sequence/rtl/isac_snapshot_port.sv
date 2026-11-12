`timescale 1ns/1ps
// Abstract register boundary, not an AXI-Lite/address-map implementation.
// Both XPM handshakes live through TX soft reset; bank is frozen until release.
module isac_snapshot_port (
 input wire rf_clk, axi_clk,
 input wire [1023:0] state_words,
 input wire latch_valid, release_valid,
 input wire [63:0] latch_cookie, release_cookie,
 output wire latch_ready,
 output reg bank_valid, command_fault,
 output reg [1023:0] bank_words
);
 initial begin bank_valid=0;command_fault=0;bank_words=0;end
 reg busy=0, request_send=0;
 reg [63:0] cookie_hold=0;
 wire request_received, rf_request;
 wire [63:0] rf_cookie;
 assign latch_ready=!busy && !request_send && !request_received && !command_fault;
 xpm_cdc_handshake #(.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.WIDTH(64)) request_cdc (
  .src_clk(axi_clk),.src_in(cookie_hold),.src_send(request_send),.src_rcv(request_received),
  .dest_clk(rf_clk),.dest_out(rf_cookie),.dest_req(rf_request),.dest_ack(1'b0));
 reg response_send=0, pending=0;
 reg [1023:0] pending_words=0, response_words=0;
 wire response_received, axi_response;
 wire [1023:0] axi_words;
 always @(posedge rf_clk) begin
  if(rf_request) begin pending_words<=state_words;pending_words[8*32+:64]<=rf_cookie;pending<=1;end
  if(!response_send && !response_received && pending) begin response_words<=pending_words;pending<=0;response_send<=1;end
  else if(response_send && response_received) response_send<=0;
 end
 xpm_cdc_handshake #(.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.WIDTH(1024)) response_cdc (
  .src_clk(rf_clk),.src_in(response_words),.src_send(response_send),.src_rcv(response_received),
  .dest_clk(axi_clk),.dest_out(axi_words),.dest_req(axi_response),.dest_ack(1'b0));
 always @(posedge axi_clk) begin
  if(latch_valid) begin
   if(!latch_ready || latch_cookie<=cookie_hold || release_valid) command_fault<=1;
   else begin cookie_hold<=latch_cookie;request_send<=1;busy<=1;end
  end
  if(request_send && request_received) request_send<=0;
  if(axi_response) begin
   if(!busy || bank_valid || axi_words[8*32+:64]!=cookie_hold) command_fault<=1;
   else begin bank_words<=axi_words;bank_valid<=1;end
  end
  if(release_valid) begin
   if(!bank_valid || release_cookie!=cookie_hold || latch_valid) command_fault<=1;
   else begin bank_valid<=0;busy<=0;end
  end
 end
endmodule
