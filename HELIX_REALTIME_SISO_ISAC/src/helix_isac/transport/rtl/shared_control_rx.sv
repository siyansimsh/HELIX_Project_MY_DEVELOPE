`timescale 1ns/1ps
// Shared raw-MAC RX boundary. Legacy consumer, MAC, firmware and CDC external.
module shared_control_rx #(
 parameter [47:0] LOCAL_MAC=0,
 parameter [31:0] LOCAL_IP=0,PEER_IP=0,
 parameter [15:0] LOCAL_PORT=0,PEER_PORT=0,
 parameter [63:0] FIRST_SEQUENCE=1
)(
 input wire clk,resetn,session_cancel,
 input wire [63:0] s_data,input wire [7:0] s_keep,input wire s_valid,s_last,s_user,output wire s_ready,
 output wire [63:0] legacy_data,output wire [7:0] legacy_keep,output wire legacy_valid,legacy_last,legacy_user,input wire legacy_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,input wire m_ready,
 output wire [63:0] validated,rejected,envelopes,output wire [31:0] last_rejection,output wire fault,
 output wire [6:0] parser_errors,output wire observed_header,
 output wire [31:0] observed_source_ip,observed_dest_ip,
 output wire [15:0] observed_source_port,observed_dest_port,observed_udp_length,observed_checksum,observed_ip_id,
 output wire [2:0] observed_flags,output wire [12:0] observed_fragment_offset,
 output wire route_control_fault,route_ingress_fault,route_counter_exhausted,
 output wire [63:0] route_enqueued,route_completed,route_dropped,route_legacy_completed,output wire [1:0] route_queued
);
 wire [63:0] c_data;wire [7:0] c_keep;wire c_valid,c_last,c_user,c_ready,endpoint_fault;
 assign fault=endpoint_fault || route_control_fault || route_ingress_fault || route_counter_exhausted;
 control_frame_router router(
  .clk(clk),.resetn(resetn),.control_cancel(session_cancel || endpoint_fault),
  .s_data(s_data),.s_keep(s_keep),.s_valid(s_valid),.s_last(s_last),.s_user(s_user),.s_ready(s_ready),
  .l_data(legacy_data),.l_keep(legacy_keep),.l_valid(legacy_valid),.l_last(legacy_last),.l_user(legacy_user),.l_ready(legacy_ready),
  .c_data(c_data),.c_keep(c_keep),.c_valid(c_valid),.c_last(c_last),.c_user(c_user),.c_ready(c_ready),
  .control_fault(route_control_fault),.ingress_fault(route_ingress_fault),.counter_exhausted(route_counter_exhausted),
  .control_enqueued(route_enqueued),.control_completed(route_completed),.control_dropped(route_dropped),
  .legacy_completed(route_legacy_completed),.queued(route_queued));
 control_rx_ingress #(.LOCAL_MAC(LOCAL_MAC),.LOCAL_IP(LOCAL_IP),.PEER_IP(PEER_IP),.LOCAL_PORT(LOCAL_PORT),.PEER_PORT(PEER_PORT),.FIRST_SEQUENCE(FIRST_SEQUENCE)) endpoint(
  .clk(clk),.resetn(resetn),.s_data(c_data),.s_keep(c_keep),.s_valid(c_valid),.s_last(c_last),.s_user(c_user),.s_ready(c_ready),
  .m_data(m_data),.m_keep(m_keep),.m_valid(m_valid),.m_last(m_last),.m_ready(m_ready),
  .validated(validated),.rejected(rejected),.envelopes(envelopes),.last_rejection(last_rejection),.fault(endpoint_fault),
  .parser_errors(parser_errors),.observed_header(observed_header),.observed_source_ip(observed_source_ip),.observed_dest_ip(observed_dest_ip),
  .observed_source_port(observed_source_port),.observed_dest_port(observed_dest_port),.observed_udp_length(observed_udp_length),
  .observed_checksum(observed_checksum),.observed_ip_id(observed_ip_id),.observed_flags(observed_flags),.observed_fragment_offset(observed_fragment_offset));
endmodule
