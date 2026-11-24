`timescale 1ns/1ps
// One immutable 360-bit request and one RF-frozen 44-word response in flight.
// XPM WIDTH is limited to1024; two704-bit lanes share one held source send.
// No RF soft reset resets the mailboxes. CTRL channel reset poisons ownership.
module tx_continuous_command_port(
 input wire ctrl_clk,ctrl_resetn,rf_clk,
 input wire command_valid,cancel_valid,input wire [7:0] command_op,
 input wire [31:0] command_key,
 input wire [63:0] command_cookie,command_nonce,command_epoch,command_sequence,command_profile,
 output wire command_ready,
 input wire release_valid,input wire [63:0] release_cookie,
 output reg bank_valid=0,command_fault=0,output reg [1407:0] bank_words=0,
 output wire rf_request,output wire [359:0] rf_request_words,
 input wire rf_response_send,input wire [1407:0] rf_response_words,
 output wire rf_response_received,rf_response_busy,rf_peer_fault,input wire rf_command_ready
);
 reg busy=0,request_send=0,ever_up=0,reset_event=0;
 reg [359:0] request_hold=0;
 reg [63:0] last_cookie=0,expected_cookie=0,expected_nonce=0,expected_epoch=0;
 reg [7:0] expected_op=0;
 // Only ctrl_resetn drives the asynchronous preset. ever_up belongs on the
 // synchronous cold-start clear/poison decision, never on the preset cone.
 // Cold reset is cleared on the first released CTRL edge. A warm pulse is
 // retained even while CTRL is stopped and can never clear itself afterward.
 always @(posedge ctrl_clk or negedge ctrl_resetn)
  if(!ctrl_resetn)reset_event<=1;
  else if(!ever_up)reset_event<=0;
 wire unexpected_reset=ever_up&&(!ctrl_resetn||reset_event);
 wire request_received;
 wire [1:0] ctrl_response,rf_received;
 wire [703:0] lane_words[0:1];
 wire ack_lo,ack_hi,valid_lo,valid_hi;
 wire [703:0] data_lo,data_hi;
 assign rf_received={ack_hi,ack_lo};assign ctrl_response={valid_hi,valid_lo};
 assign lane_words[0]=data_lo;assign lane_words[1]=data_hi;
 reg [1:0] lanes=0;reg [1407:0] assembled=0;
 // Registered retained CTRL error/cancel arrives before a queued3-stage XPM
 // command when an already stopped RF clock resumes. ACK is never RF_STOP.
 (* ASYNC_REG="TRUE" *) reg [1:0] peer_sync=0;
 reg fault_level=0;
 (* ASYNC_REG="TRUE" *) reg [1:0] ready_sync=0;
 always @(posedge ctrl_clk)ready_sync<={ready_sync[0],rf_command_ready};
 always @(posedge rf_clk)peer_sync<={peer_sync[0],fault_level};
 assign rf_peer_fault=peer_sync[1];
 assign command_ready=ctrl_resetn&&!reset_event&&!command_fault&&!cancel_valid&&!busy&&!bank_valid&&
  !request_send&&!request_received&&lanes==0&&ctrl_response==0&&ready_sync[1];
 xpm_cdc_handshake #(.WIDTH(360),.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1)) commands(
  .src_clk(ctrl_clk),.src_in(request_hold),.src_send(request_send),.src_rcv(request_received),
  .dest_clk(rf_clk),.dest_out(rf_request_words),.dest_req(rf_request),.dest_ack(1'b0));
 xpm_cdc_handshake #(.WIDTH(704),.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1)) response_lo(
  .src_clk(rf_clk),.src_in(rf_response_words[0+:704]),.src_send(rf_response_send),.src_rcv(ack_lo),
  .dest_clk(ctrl_clk),.dest_out(data_lo),.dest_req(valid_lo),.dest_ack(1'b0));
 xpm_cdc_handshake #(.WIDTH(704),.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1)) response_hi(
  .src_clk(rf_clk),.src_in(rf_response_words[704+:704]),.src_send(rf_response_send),.src_rcv(ack_hi),
  .dest_clk(ctrl_clk),.dest_out(data_hi),.dest_req(valid_hi),.dest_ack(1'b0));
 assign rf_response_received=&rf_received;
 assign rf_response_busy=|rf_received;
 reg error;integer i;
 always @(posedge ctrl_clk)begin
  error=unexpected_reset||cancel_valid;
  if(ctrl_resetn)ever_up<=1;
  if(command_valid&&ctrl_resetn)begin
   if(!command_ready||release_valid||command_cookie==0||command_cookie<=last_cookie||
      command_nonce==0||command_op<1||command_op>4)error=1;
   else begin
    request_hold<={command_op,command_key,command_profile,command_sequence,command_epoch,command_nonce,command_cookie};
    request_send<=1;busy<=1;last_cookie<=command_cookie;
    expected_cookie<=command_cookie;expected_nonce<=command_nonce;expected_epoch<=command_epoch;expected_op<=command_op;
   end
  end
  if(request_send&&request_received)request_send<=0;
  for(i=0;i<2;i=i+1)if(ctrl_response[i])begin
   if(!busy||bank_valid||lanes[i])error=1;
   else begin assembled[i*704+:704]<=lane_words[i];lanes[i]<=1;end
  end
  if(lanes==3)begin
   lanes<=0;
   if(!busy||bank_valid||assembled[0+:32]!=32'h31434354||assembled[2*32+:32]!=44||
      assembled[8*32+:64]!=expected_cookie||assembled[38*32+:64]!=expected_nonce||
      assembled[42*32+:64]!=expected_epoch||assembled[37*32+:32]!={24'd0,expected_op})error=1;
   else begin bank_words<=assembled;bank_valid<=1;end
  end
  if(release_valid&&ctrl_resetn)begin
   if(!bank_valid||release_cookie!=expected_cookie||command_valid)error=1;
   else begin bank_valid<=0;busy<=0;end
  end
  if(error)begin command_fault<=1;fault_level<=1;end
 end
endmodule
