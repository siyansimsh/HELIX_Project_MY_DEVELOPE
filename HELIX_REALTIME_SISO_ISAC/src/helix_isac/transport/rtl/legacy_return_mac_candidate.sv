`timescale 1ns/1ps
// One immutable peer; HRT has its OWN MAC-owner lane. The other lane carries
// original ARP plus PS four-byte replies and whole SM-return UDP packets.
// One original MAC is external. Digital TERM is not PHY/remote/RF completion.
// control_reply_eth_egress and legacy_ps_eth_egress are generated, pinned
// derivations of the unchanged shared rxm1_eth_egress protocol composition.
module legacy_return_mac_candidate #(
 parameter [47:0] LOCAL_MAC=48'h020000000001,PEER_MAC=48'h020000000002,
 parameter [31:0] LOCAL_IP=32'hc6336402,PEER_IP=32'hc0000201,
 parameter [15:0] CONTROL_PORT=10000,PEER_CONTROL_PORT=42000,RF_PORT=10001,
 parameter integer OWNER_BITS=6
)(
 input wire clk,resetn,
 input wire [63:0] hrt_data,input wire [7:0] hrt_keep,input wire hrt_valid,hrt_last,output wire hrt_ready,
 input wire [63:0] arp_data,input wire [7:0] arp_keep,input wire arp_valid,arp_last,arp_user,output wire arp_ready,
 input wire [31:0] ps_reply,input wire ps_valid,output wire ps_ready,
 input wire [63:0] rf_data,input wire rf_valid,rf_last,output wire rf_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,m_user,input wire m_ready,
 input wire [63:0] xgmii_data,input wire [7:0] xgmii_ctrl,
 input wire mac_bad_frame,mac_overflow,mac_underflow,
 output wire [63:0] hrt_accepted,hrt_submitted,hrt_serialized,hrt_enqueued,hrt_completed,
 output wire [63:0] other_enqueued,other_completed,ps_accepted,ps_serialized,rf_accepted,rf_serialized,
 output wire [31:0] hrt_faults,ps_faults,rf_faults,mac_faults,
 output wire hrt_idle,other_idle,ps_idle,rf_idle,output wire selected_other
);
 wire [63:0] h_data,c_data,p_data,r_data,a_data,o_data;
 wire [7:0] h_keep,c_keep,p_keep,r_keep,a_keep,o_keep;
 wire h_valid,h_last,h_user,h_ready,c_valid,c_last,c_user,c_ready;
 wire p_valid,p_last,p_user,p_ready,r_valid,r_last,r_user,r_ready;
 wire a_valid,a_last,a_user,a_ready,o_valid,o_last,o_user,o_ready;
 wire [31:0] peer_ip,unpack_faults,protocol_faults;wire [15:0] peer_port,local_port;
 wire exhausted,control_ser_idle,control_ser_fatal,ps_fatal,rf_fatal,arb_a_idle,arb_o_idle,mac_fatal;
 wire [63:0] control_ser_accepted;wire [OWNER_BITS:0] pending;
 assign hrt_faults=unpack_faults|protocol_faults;
 control_reply_stream #(.PEER_IP(PEER_IP),.PEER_PORT(PEER_CONTROL_PORT),.LOCAL_PORT(CONTROL_PORT)) unpack(
  .clk(clk),.resetn(resetn),.s_data(hrt_data),.s_keep(hrt_keep),.s_valid(hrt_valid),.s_last(hrt_last),.s_user(1'b0),.s_ready(hrt_ready),
  .m_data(h_data),.m_keep(h_keep),.m_valid(h_valid),.m_last(h_last),.m_user(h_user),.m_ready(h_ready),
  .peer_ip(peer_ip),.peer_port(peer_port),.local_port(local_port),.accepted(hrt_accepted),.submitted(hrt_submitted),.faults(unpack_faults),.exhausted(exhausted));
 control_reply_eth_egress #(.DEST_MAC(PEER_MAC),.SOURCE_MAC(LOCAL_MAC),.SOURCE_IP(LOCAL_IP),.DEST_IP(PEER_IP),.SOURCE_PORT(CONTROL_PORT),.DEST_PORT(PEER_CONTROL_PORT)) control_protocol(
  .udp_clk(clk),.udp_resetn(resetn),.s_data(h_data),.s_keep(h_keep),.s_valid(h_valid),.s_last(h_last),.s_user(h_user),.s_ready(h_ready),
  .m_data(c_data),.m_keep(c_keep),.m_valid(c_valid),.m_last(c_last),.m_user(c_user),.m_ready(c_ready),
  .accepted_packets(control_ser_accepted),.completed_packets(hrt_serialized),.idle(control_ser_idle),.faults(protocol_faults),.fatal_level(control_ser_fatal));
 legacy_ps_eth_egress #(.DEST_MAC(PEER_MAC),.SOURCE_MAC(LOCAL_MAC),.SOURCE_IP(LOCAL_IP),.DEST_IP(PEER_IP),.SOURCE_PORT(CONTROL_PORT),.DEST_PORT(PEER_CONTROL_PORT)) ps_protocol(
  .udp_clk(clk),.udp_resetn(resetn),.s_data({32'd0,ps_reply}),.s_keep(8'h0f),.s_valid(ps_valid),.s_last(1'b1),.s_user(1'b0),.s_ready(ps_ready),
  .m_data(p_data),.m_keep(p_keep),.m_valid(p_valid),.m_last(p_last),.m_user(p_user),.m_ready(p_ready),
  .accepted_packets(ps_accepted),.completed_packets(ps_serialized),.idle(ps_idle),.faults(ps_faults),.fatal_level(ps_fatal));
 rxm1_eth_egress #(.DEST_MAC(PEER_MAC),.SOURCE_MAC(LOCAL_MAC),.SOURCE_IP(LOCAL_IP),.DEST_IP(PEER_IP),.UDP_PORT(RF_PORT)) rf_protocol(
  .udp_clk(clk),.udp_resetn(resetn),.s_data(rf_data),.s_keep(8'hff),.s_valid(rf_valid),.s_last(rf_last),.s_user(1'b0),.s_ready(rf_ready),
  .m_data(r_data),.m_keep(r_keep),.m_valid(r_valid),.m_last(r_last),.m_user(r_user),.m_ready(r_ready),
  .accepted_packets(rf_accepted),.completed_packets(rf_serialized),.idle(rf_idle),.faults(rf_faults),.fatal_level(rf_fatal));
 control_legacy_arbiter arp_ps(.clk(clk),.resetn(resetn),
  .legacy_data(arp_data),.legacy_keep(arp_keep),.legacy_valid(arp_valid),.legacy_last(arp_last),.legacy_user(arp_user),.legacy_ready(arp_ready),
  .control_data(p_data),.control_keep(p_keep),.control_valid(p_valid),.control_last(p_last),.control_user(p_user),.control_ready(p_ready),
  .m_data(a_data),.m_keep(a_keep),.m_valid(a_valid),.m_last(a_last),.m_user(a_user),.m_ready(a_ready),.idle(arb_a_idle));
 control_legacy_arbiter others(.clk(clk),.resetn(resetn),
  .legacy_data(a_data),.legacy_keep(a_keep),.legacy_valid(a_valid),.legacy_last(a_last),.legacy_user(a_user),.legacy_ready(a_ready),
  .control_data(r_data),.control_keep(r_keep),.control_valid(r_valid),.control_last(r_last),.control_user(r_user),.control_ready(r_ready),
  .m_data(o_data),.m_keep(o_keep),.m_valid(o_valid),.m_last(o_last),.m_user(o_user),.m_ready(o_ready),.idle(arb_o_idle));
 rxm1_mac_boundary #(.OWNER_BITS(OWNER_BITS)) owner(
  .clk(clk),.resetn(resetn),.legacy_data(c_data),.legacy_keep(c_keep),.legacy_valid(c_valid),.legacy_last(c_last),.legacy_user(c_user),.legacy_ready(c_ready),
  .rx_data(o_data),.rx_keep(o_keep),.rx_valid(o_valid),.rx_last(o_last),.rx_user(o_user),.rx_ready(o_ready),
  .m_data(m_data),.m_keep(m_keep),.m_valid(m_valid),.m_last(m_last),.m_user(m_user),.m_ready(m_ready),
  .xgmii_data(xgmii_data),.xgmii_ctrl(xgmii_ctrl),.mac_bad_frame(mac_bad_frame),.mac_overflow(mac_overflow),.mac_underflow(mac_underflow),
  .legacy_enqueued(hrt_enqueued),.rx_enqueued(other_enqueued),.legacy_completed(hrt_completed),.rx_completed(other_completed),
  .legacy_idle(hrt_idle),.rx_idle(other_idle),.faults(mac_faults),.fatal_level(mac_fatal),.selected_owner(selected_other),.pending_frames(pending));
endmodule
