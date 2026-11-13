`timescale 1ns/1ps
// HRC + legacy ARP/control + RXM1 Ethernet to ONE existing MAC input.
// External MAC status/XGMII feedback stays in this same clock/reset lifetime.
// No second MAC, no PHY/PS/DMA instantiation or physical base allocation.
module control_reply_mac_candidate #(
 parameter [31:0] PEER_IP=0,LOCAL_IP=0,
 parameter [15:0] PEER_PORT=0,LOCAL_PORT=0,
 parameter [63:0] FIRST_SEQUENCE=1,
 parameter [47:0] DEST_MAC=48'h020000000002,SOURCE_MAC=48'h020000000001,
 parameter integer FRAME_CYCLES=4096,OWNER_BITS=2
)(
 input wire clk,resetn,
 input wire [63:0] dma_data,input wire [7:0] dma_keep,input wire dma_valid,dma_last,output wire dma_ready,
 input wire [63:0] legacy_data,input wire [7:0] legacy_keep,input wire legacy_valid,legacy_last,legacy_user,output wire legacy_ready,
 input wire [63:0] rx_data,input wire [7:0] rx_keep,input wire rx_valid,rx_last,rx_user,output wire rx_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,m_user,input wire m_ready,
 input wire [63:0] xgmii_data,input wire [7:0] xgmii_ctrl,input wire mac_bad_frame,mac_overflow,mac_underflow,
 output wire [63:0] control_accepted,control_submitted,serialized,
 output wire [63:0] non_rx_enqueued,rx_enqueued,non_rx_completed,rx_completed,
 output wire non_rx_idle,rx_idle,output wire [31:0] control_faults,mac_faults,
 output wire selected_control,selected_rx,output wire payload_last_fire,exhausted
);
 wire rst=!resetn;
 wire [63:0] p_data,c_data,a_data;
 wire [7:0] p_keep,c_keep,a_keep;
 wire p_valid,p_last,p_user,p_ready,c_valid,c_last,c_user,c_ready,a_valid,a_last,a_user,a_ready;
 wire [31:0] peer_ip,ctrl_faults,ser_faults;wire [15:0] peer_port,local_port;
 wire [63:0] ser_accepted;wire ser_idle,ser_fatal,arb_idle,mac_fatal;
 wire [OWNER_BITS:0] pending;
 assign control_faults=ctrl_faults|ser_faults;
 assign payload_last_fire=p_valid && p_ready && p_last;
 control_reply_stream #(.PEER_IP(PEER_IP),.PEER_PORT(PEER_PORT),.LOCAL_PORT(LOCAL_PORT),.FIRST_SEQUENCE(FIRST_SEQUENCE),.FRAME_CYCLES(FRAME_CYCLES)) unpack(
  .clk(clk),.resetn(!rst),.s_data(dma_data),.s_keep(dma_keep),.s_valid(dma_valid),.s_last(dma_last),.s_user(1'b0),.s_ready(dma_ready),
  .m_data(p_data),.m_keep(p_keep),.m_valid(p_valid),.m_last(p_last),.m_user(p_user),.m_ready(p_ready),
  .peer_ip(peer_ip),.peer_port(peer_port),.local_port(local_port),.accepted(control_accepted),.submitted(control_submitted),.faults(ctrl_faults),.exhausted(exhausted));
 control_reply_eth_egress #(.SOURCE_IP(LOCAL_IP),.DEST_IP(PEER_IP),.SOURCE_PORT(LOCAL_PORT),.DEST_PORT(PEER_PORT),.DEST_MAC(DEST_MAC),.SOURCE_MAC(SOURCE_MAC)) protocol(
  .udp_clk(clk),.udp_resetn(!rst),.s_data(p_data),.s_keep(p_keep),.s_valid(p_valid),.s_last(p_last),.s_user(p_user),.s_ready(p_ready),
  .m_data(c_data),.m_keep(c_keep),.m_valid(c_valid),.m_last(c_last),.m_user(c_user),.m_ready(c_ready),
  .accepted_packets(ser_accepted),.completed_packets(serialized),.idle(ser_idle),.faults(ser_faults),.fatal_level(ser_fatal));
 control_legacy_arbiter arb(.clk(clk),.resetn(!rst),
  .legacy_data(legacy_data),.legacy_keep(legacy_keep),.legacy_valid(legacy_valid),.legacy_last(legacy_last),.legacy_user(legacy_user),.legacy_ready(legacy_ready),
  .control_data(c_data),.control_keep(c_keep),.control_valid(c_valid),.control_last(c_last),.control_user(c_user),.control_ready(c_ready),
  .m_data(a_data),.m_keep(a_keep),.m_valid(a_valid),.m_last(a_last),.m_user(a_user),.m_ready(a_ready),.selected_control(selected_control),.idle(arb_idle));
 rxm1_mac_boundary #(.OWNER_BITS(OWNER_BITS)) boundary(.clk(clk),.resetn(!rst),
  .legacy_data(a_data),.legacy_keep(a_keep),.legacy_valid(a_valid),.legacy_last(a_last),.legacy_user(a_user),.legacy_ready(a_ready),
  .rx_data(rx_data),.rx_keep(rx_keep),.rx_valid(rx_valid),.rx_last(rx_last),.rx_user(rx_user),.rx_ready(rx_ready),
  .m_data(m_data),.m_keep(m_keep),.m_valid(m_valid),.m_last(m_last),.m_user(m_user),.m_ready(m_ready),
  .xgmii_data(xgmii_data),.xgmii_ctrl(xgmii_ctrl),.mac_bad_frame(mac_bad_frame),.mac_overflow(mac_overflow),.mac_underflow(mac_underflow),
  .legacy_enqueued(non_rx_enqueued),.rx_enqueued(rx_enqueued),.legacy_completed(non_rx_completed),.rx_completed(rx_completed),.legacy_idle(non_rx_idle),.rx_idle(rx_idle),
  .faults(mac_faults),.fatal_level(mac_fatal),.selected_owner(selected_rx),.pending_frames(pending));
endmodule
