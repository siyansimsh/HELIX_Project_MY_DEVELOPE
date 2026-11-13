`timescale 1ns/1ps
// Serialized abstract control port, not a physical register address map.
// Three XPM handshakes keep each multibit transfer stable. A fenced bank is
// globally quiescent only after RF admission closes and the UDP path drains.
module rxs1_status_port (
 input wire ctrl_clk,rf_clk,udp_clk,udp_resetn,
 input wire command_valid,cancel_valid,input wire [7:0] command_op,
 input wire [63:0] command_cookie,command_nonce,ticket_cookie,
 output wire command_ready,
 input wire release_valid,input wire [63:0] release_cookie,
 output reg bank_valid,command_fault,output reg [1023:0] bank_words,
 output wire rf_request,input wire rf_response_send,input wire [1023:0] rf_response_words,
 output wire [199:0] rf_request_words,output wire rf_response_received,
 output wire rf_peer_fault,
 input wire [31:0] udp_cdc_faults,input wire [63:0] udp_delivered,egress_completed,
 input wire udp_valid,egress_idle,
 output reg [31:0] udp_faults
);
 reg busy=0,request_send=0;
 reg [199:0] request_hold=0;
 reg [63:0] last_cookie=0,expected_cookie=0,expected_nonce=0;
 reg [7:0] expected_op=0;
 reg ticket_healthy=0;reg [63:0] prepared_cookie=0,prepared_nonce=0;
 wire request_received;
 wire ctrl_response;wire [1023:0] ctrl_words;
 reg udp_response_send=0;wire udp_response_received;
 reg [1023:0] udp_response_words=0,udp_pending_words=0;
 reg udp_pending=0;
 wire udp_request;wire [1023:0] udp_request_words;
 reg udp_fault_level=0;
 (* ASYNC_REG="TRUE" *) reg [1:0] ctrl_fault_sync=0,udp_fault_sync=0;
 always @(posedge rf_clk)begin ctrl_fault_sync<={ctrl_fault_sync[0],command_fault};udp_fault_sync<={udp_fault_sync[0],udp_fault_level};end
 assign rf_peer_fault=ctrl_fault_sync[1] || udp_fault_sync[1];
 assign command_ready=!busy && !bank_valid && !request_send && !request_received && !ctrl_response && !command_fault && !cancel_valid;
 xpm_cdc_handshake #(.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.WIDTH(200)) commands (
  .src_clk(ctrl_clk),.src_in(request_hold),.src_send(request_send),.src_rcv(request_received),
  .dest_clk(rf_clk),.dest_out(rf_request_words),.dest_req(rf_request),.dest_ack(1'b0));
 xpm_cdc_handshake #(.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.WIDTH(1024)) rf_bank (
  .src_clk(rf_clk),.src_in(rf_response_words),.src_send(rf_response_send),.src_rcv(rf_response_received),
  .dest_clk(udp_clk),.dest_out(udp_request_words),.dest_req(udp_request),.dest_ack(1'b0));
 xpm_cdc_handshake #(.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.WIDTH(1024)) udp_bank (
  .src_clk(udp_clk),.src_in(udp_response_words),.src_send(udp_response_send),.src_rcv(udp_response_received),
  .dest_clk(ctrl_clk),.dest_out(ctrl_words),.dest_req(ctrl_response),.dest_ack(1'b0));
 initial begin bank_valid=0;command_fault=0;bank_words=0;udp_faults=0;end
 reg [1023:0] assembled;
 reg [31:0] udp_error;
 wire [7:0] udp_op=udp_pending_words[29*32+:8];
 wire fenced=(udp_op==1 || udp_op==3) && udp_pending_words[3*32+4] && !udp_pending_words[3*32+6];
 wire [63:0] expected_packets=udp_pending_words[18*32+:64];
 wire udp_quiet=udp_resetn && !udp_valid && egress_idle && udp_delivered==expected_packets && egress_completed==expected_packets;
 always @(posedge udp_clk)begin
  udp_error=0;
  if(udp_request)begin
   if(udp_pending)udp_error=udp_error|32'h00010000;
   else begin udp_pending_words<=udp_request_words;udp_pending<=1;end
  end
  if(udp_response_send && udp_response_received)udp_response_send<=0;
  if(udp_pending && fenced && (udp_delivered>expected_packets || egress_completed>expected_packets))udp_error=udp_error|32'h00020000;
  udp_faults<=udp_faults|udp_error;
  // Same source edge as the vector; no combinational reduction at RF sync D.
  udp_fault_level<=udp_fault_level || (udp_faults|udp_error)!=0;
  if(udp_pending && !udp_response_send && !udp_response_received &&
     (udp_faults!=0 || udp_error!=0 || udp_cdc_faults!=0 || udp_resetn && (!fenced || udp_quiet)))begin
   assembled=udp_pending_words;assembled[20*32+:64]=udp_delivered;assembled[22*32+:64]=egress_completed;
   assembled[27*32+:32]=udp_cdc_faults;assembled[28*32+:32]=assembled[28*32+:32]|udp_faults|udp_error;
   if(udp_faults!=0 || udp_error!=0 || udp_cdc_faults!=0)begin
    assembled[3*32+:32]=(assembled[3*32+:32]|32'd576)&~32'd48;
   end else if(fenced && udp_quiet)assembled[3*32+5]=1;
   udp_response_words<=assembled;udp_response_send<=1;udp_pending<=0;
  end
 end
 always @(posedge ctrl_clk)begin
  // Out-of-band abort never waits for the command mailbox. This retained level
  // reaches RF through two stages, before a queued three-stage START request
  // can be observed when that clock resumes. Recovery needs a fresh instance.
  if(cancel_valid)begin command_fault<=1;ticket_healthy<=0;end
  if(command_valid)begin
   if(!command_ready || release_valid || command_cookie==0 || command_cookie<=last_cookie || command_op<1 || command_op>4 ||
      command_nonce==0 || (command_op==2 ? (!ticket_healthy || ticket_cookie!=prepared_cookie || command_nonce!=prepared_nonce):ticket_cookie!=0))command_fault<=1;
   else begin
    request_hold<={command_op,ticket_cookie,command_nonce,command_cookie};request_send<=1;busy<=1;
    last_cookie<=command_cookie;expected_cookie<=command_cookie;expected_nonce<=command_nonce;expected_op<=command_op;
    if(command_op==2 || command_op==3)ticket_healthy<=0;
   end
  end
  if(request_send && request_received)request_send<=0;
  if(ctrl_response)begin
   if(!busy || bank_valid || ctrl_words[8*32+:64]!=expected_cookie || ctrl_words[4*32+:64]!=expected_nonce || ctrl_words[29*32+:8]!=expected_op)command_fault<=1;
   else begin
    bank_words<=ctrl_words;bank_valid<=1;
    if(ctrl_words[3*32+6] || ctrl_words[28*32+:32]!=0 || ctrl_words[27*32+:32]!=0)ticket_healthy<=0;
    else if(expected_op==1)begin
     if((ctrl_words[3*32+:32]&32'h7f)!=32'h33 || ctrl_words[30*32+:64]!=expected_cookie)command_fault<=1;
     else begin ticket_healthy<=1;prepared_cookie<=expected_cookie;prepared_nonce<=expected_nonce;end
    end
   end
  end
  if(release_valid)begin
   if(!bank_valid || release_cookie!=expected_cookie || command_valid)command_fault<=1;
   else begin bank_valid<=0;busy<=0;end
  end
 end
endmodule
