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
 output wire [199:0] transport_payload,grant_payload,
 output wire rf_peer_fault,rf_delivery,rf_transport_stop,rf_grant_delivery,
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
 // The RF endpoint first acknowledges receipt of the pending START identity.
 // The CTRL owner then resolves publication against cancel on one CTRL edge.
 // Keep the original prepared ticket and normal fence validation on final delivery.
 wire transport_rf_request;
 wire [199:0] transport_rf_words;
 reg probe_send=0, grant_send=0, received_probe=0;
 reg [199:0] held_start=0;
 reg protocol_fault_rf=0;
 wire probe_received, probe_ctrl_request, grant_received, grant_rf_request;
 wire [63:0] probe_ctrl_cookie;
 wire [199:0] grant_rf_words;
 wire is_transport_start=transport_rf_words[199:192]==8'd2;
 wire grant_mismatch=grant_rf_request && (!received_probe || grant_rf_words!=held_start);
 wire probe_source_can_authorize=probe_ctrl_request && !command_fault && !cancel_valid &&
     !command_valid && !release_valid && !ctrl_response && busy && expected_op==8'd2 &&
     probe_ctrl_cookie==expected_cookie && !grant_send && !grant_received;
 wire transport_command=transport_rf_request && !is_transport_start;
 assign rf_grant_delivery=grant_rf_request;
 assign rf_delivery=transport_command || rf_grant_delivery;
 assign rf_transport_stop=transport_command && transport_rf_words[199:192]==8'd3;
 assign rf_request=transport_command ||
     (grant_rf_request && !grant_mismatch && !rf_peer_fault);
 assign rf_request_words=grant_rf_request ? grant_rf_words : transport_rf_words;
 assign transport_payload=transport_rf_words;
 assign grant_payload=grant_rf_words;

 xpm_cdc_handshake #(.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),
   .INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.WIDTH(64)) start_probe (
  .src_clk(rf_clk),.src_in(held_start[63:0]),.src_send(probe_send),.src_rcv(probe_received),
  .dest_clk(ctrl_clk),.dest_out(probe_ctrl_cookie),.dest_req(probe_ctrl_request),.dest_ack(1'b0));
 xpm_cdc_handshake #(.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),
   .INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.WIDTH(200)) start_grant (
  .src_clk(ctrl_clk),.src_in(request_hold),.src_send(grant_send),.src_rcv(grant_received),
  .dest_clk(rf_clk),.dest_out(grant_rf_words),.dest_req(grant_rf_request),.dest_ack(1'b0));

 always @(posedge rf_clk) begin
  if(probe_send && probe_received)probe_send<=0;
  if(grant_rf_request || rf_peer_fault)received_probe<=0;
  if(grant_mismatch && !rf_peer_fault)protocol_fault_rf<=1;
  if(transport_rf_request && is_transport_start && !rf_peer_fault)begin
   if(received_probe || probe_send || probe_received)protocol_fault_rf<=1;
   else begin
    held_start<=transport_rf_words;received_probe<=1;probe_send<=1;
   end
  end
 end

 assign rf_peer_fault=ctrl_fault_sync[1] || udp_fault_sync[1] || protocol_fault_rf;
 assign command_ready=!busy && !bank_valid && !request_send && !request_received && !ctrl_response && !command_fault && !cancel_valid && !grant_send && !grant_received;
 xpm_cdc_handshake #(.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.WIDTH(200)) commands (
  .src_clk(ctrl_clk),.src_in(request_hold),.src_send(request_send),.src_rcv(request_received),
  .dest_clk(rf_clk),.dest_out(transport_rf_words),.dest_req(transport_rf_request),.dest_ack(1'b0));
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
  // Sample the private bank while its CDC handshake is idle. Only an
  // eligible result raises SEND, and that edge still captures these fields.
  if(udp_pending && !udp_response_send && !udp_response_received)begin
   assembled=udp_pending_words;assembled[20*32+:64]=udp_delivered;assembled[22*32+:64]=egress_completed;
   assembled[27*32+:32]=udp_cdc_faults;assembled[28*32+:32]=assembled[28*32+:32]|udp_faults|udp_error;
   if(udp_faults!=0 || udp_error!=0 || udp_cdc_faults!=0)begin
    assembled[3*32+:32]=(assembled[3*32+:32]|32'd576)&~32'd48;
   end else if(fenced && udp_quiet)assembled[3*32+5]=1;
   udp_response_words<=assembled;
   if(udp_faults!=0 || udp_error!=0 || udp_cdc_faults!=0 || udp_resetn && (!fenced || udp_quiet))begin
    udp_response_send<=1;udp_pending<=0;
   end
  end
 end
 always @(posedge ctrl_clk)begin
  // Retain cancel without waiting for either mailbox. CTRL arbitrates START
  // authorization on the probe-return sampling edge. Recovery needs a fresh instance.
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
  if(grant_send && grant_received)grant_send<=0;
  if(probe_source_can_authorize)grant_send<=1;
  else if(probe_ctrl_request && !cancel_valid)command_fault<=1;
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
