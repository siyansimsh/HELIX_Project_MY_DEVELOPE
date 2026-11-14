`timescale 1ns/1ps
// Original ARP/IP/UDP, PS four-byte reply and owned SM directions as streams.
// No MAC and no wire-completion owner here. The enclosing core owns TERM.
// SM preserves whole 64-bit upload words and its original constant return USER;
// the Ethernet serializer deliberately receives USER=0, as in the old assembly.
module legacy_stream_tagged(
 input wire udp_clk,rf_clk,udp_resetn,mac_rx_resetn,cfg_rf_resetn,lifetime_valid,
 input wire [63:0] legacy_rx_data,input wire [7:0] legacy_rx_keep,
 input wire legacy_rx_valid,legacy_rx_last,legacy_rx_user,output wire legacy_rx_ready,
 output wire [63:0] legacy_data,output wire [7:0] legacy_keep,
 output wire legacy_valid,legacy_last,legacy_user,input wire legacy_ready,
 input wire [31:0] ps_reply_data,input wire ps_reply_valid,output wire ps_reply_ready,
 output wire [63:0] ps_data,output wire [7:0] ps_keep,
 output wire ps_valid,ps_last,ps_user,input wire ps_ready,
 input wire [63:0] return_input_data,input wire return_input_valid,return_input_last,
 output wire return_input_ready,
 output wire [63:0] rf_upload_data,output wire rf_upload_valid,rf_upload_last,rf_upload_user,
 input wire rf_upload_ready,side_info_completed,
 input wire [4:0] sm_awaddr,sm_araddr,input wire [31:0] sm_wdata,input wire [3:0] sm_wstrb,
 input wire sm_awvalid,sm_wvalid,sm_bready,sm_arvalid,sm_rready,
 output wire sm_awready,sm_wready,sm_bvalid,sm_arready,sm_rvalid,
 output wire [31:0] sm_rdata,output wire [1:0] sm_bresp,sm_rresp,
 output wire tx_init,rx_init,udp_local_resetn,rf_local_resetn,
 output wire [63:0] ps_accepted,ps_serialized,rf_accepted,rf_serialized,
 output wire legacy_origin_ps,legacy_ps_idle,
 output wire [15:0] ps_admitted_length,rf_admitted_length,
 output wire [31:0] ps_admission_errors,rf_admission_errors,admission_faults,
 output wire [63:0] ps_admitted,ps_delivered,ps_dropped,rf_admitted,rf_delivered,rf_dropped,
 output wire [31:0] legacy_faults,output reg [9:0] legacy_protocol_errors=0,
 output wire observed_header,output wire [15:0] observed_port,observed_length
);
 wire selected_ps,selected_rf;
 assign legacy_origin_ps=!selected_rf && selected_ps;
 wire all_raw_resetn=udp_resetn && mac_rx_resetn && cfg_rf_resetn;
 reg reset_launch=1'b1;
 always @(posedge udp_clk or negedge all_raw_resetn)
  if(!all_raw_resetn)reset_launch<=1'b1;
  else reset_launch<=!lifetime_valid;
 wire release_requestn=!reset_launch;
 legacy_domain_reset_release udp_release(.clk(udp_clk),.permitn(release_requestn),.resetn(udp_local_resetn));
 legacy_domain_reset_release rf_release(.clk(rf_clk),.permitn(release_requestn),.resetn(rf_local_resetn));
 wire [63:0] arp_data,udp_rf_data,return_output_data,p_data,r_data,a_data;
 wire [7:0] arp_keep,udp_rf_keep,p_keep,r_keep,a_keep;
 wire arp_valid,arp_last,arp_user,arp_ready,udp_rf_valid,udp_rf_last,udp_rf_user,udp_rf_ready;
 wire return_output_valid,return_output_last,return_output_user,return_ready;
 wire p_valid,p_last,p_user,p_ready,r_valid,r_last,r_user,r_ready,a_valid,a_last,a_user,a_ready;
 wire [63:0] raw_ps_data,sm_udp_data;wire [7:0] raw_ps_keep;
 wire raw_ps_valid,raw_ps_last,raw_ps_user,raw_ps_ready,sm_udp_valid,sm_udp_last,sm_udp_ready;
 wire ps_admission_fatal,rf_admission_fatal;wire [31:0] ps_admission_faults,rf_admission_faults;
 assign ps_user=1'b0;
 assign admission_faults=ps_admission_faults|rf_admission_faults;
 wire core_rx_ready,core_ps_valid,core_ps_reply_ready,core_return_ready,core_rf_valid;
 wire core_awready,core_wready,core_bvalid,core_arready,core_rvalid,core_tx_init,core_rx_init;
 wire [31:0] ps_faults,rf_faults;wire ps_idle,rf_idle,ps_fatal,rf_fatal,arp_ps_idle,others_idle;
 assign legacy_ps_idle=ps_idle;
 wire core_legacy_valid;
 assign legacy_rx_ready=core_rx_ready && udp_local_resetn;
 assign ps_valid=core_ps_valid && udp_local_resetn;
 assign ps_reply_ready=core_ps_reply_ready && udp_local_resetn;
 assign return_input_ready=core_return_ready && rf_local_resetn;
 assign rf_upload_valid=core_rf_valid && rf_local_resetn;
 assign sm_awready=core_awready && udp_local_resetn;
 assign sm_wready=core_wready && udp_local_resetn;
 assign sm_bvalid=core_bvalid && udp_local_resetn;
 assign sm_arready=core_arready && udp_local_resetn;
 assign sm_rvalid=core_rvalid && udp_local_resetn;
 assign tx_init=core_tx_init && udp_local_resetn;
 assign rx_init=core_rx_init && udp_local_resetn;
 assign legacy_valid=core_legacy_valid && udp_local_resetn;
 // Header-only parse errors remain diagnostics and let the parser drop/recover.
 // Payload early termination and TX errors can have partial ownership effects.
 wire [9:0] protocol_error_pulses;
 always @(posedge udp_clk)if(udp_local_resetn)legacy_protocol_errors<=legacy_protocol_errors|protocol_error_pulses;
 assign legacy_faults=ps_faults|rf_faults|((legacy_protocol_errors & 10'h3c4)!=0 ? 32'h80000000:32'd0)|((ps_admission_fatal || rf_admission_fatal)?32'h40000000:32'd0);
 legacy_udp_observed legacy(
  .clk(udp_clk),.rst(!udp_local_resetn),
  .mac_rx_axis_tdata(legacy_rx_data),.mac_rx_axis_tkeep(legacy_rx_keep),.mac_rx_axis_tvalid(legacy_rx_valid && udp_local_resetn),
  .mac_rx_axis_tlast(legacy_rx_last),.mac_rx_axis_tuser(legacy_rx_user),.mac_rx_axis_tready(core_rx_ready),
  .mac_tx_axis_tdata(arp_data),.mac_tx_axis_tkeep(arp_keep),.mac_tx_axis_tvalid(arp_valid),.mac_tx_axis_tlast(arp_last),.mac_tx_axis_tuser(arp_user),.mac_tx_axis_tready(arp_ready),
  .rf_data(udp_rf_data),.rf_keep(udp_rf_keep),.rf_valid(udp_rf_valid),.rf_last(udp_rf_last),.rf_user(udp_rf_user),.rf_ready(udp_rf_ready),
  .ps_data(raw_ps_data),.ps_keep(raw_ps_keep),.ps_valid(raw_ps_valid),.ps_last(raw_ps_last),.ps_user(raw_ps_user),.ps_ready(raw_ps_ready),
  .observed_header(observed_header),.observed_port(observed_port),.observed_length(observed_length),.protocol_error_pulses(protocol_error_pulses));
 axis_frame_admission #(.MAX_BYTES(127),.ALLOW_PARTIAL_LAST(1),.FATAL_ON_REJECT(0)) ps_admission(
  .clk(udp_clk),.resetn(udp_local_resetn),.header_valid(observed_header && observed_port==10000),.udp_length(observed_length),
  .s_data(raw_ps_data),.s_keep(raw_ps_keep),.s_valid(raw_ps_valid),.s_last(raw_ps_last),.s_user(raw_ps_user),.s_ready(raw_ps_ready),
  .m_data(ps_data),.m_keep(ps_keep),.m_valid(core_ps_valid),.m_last(ps_last),.m_length(ps_admitted_length),.m_ready(ps_ready && udp_local_resetn),
  .admitted(ps_admitted),.completed(ps_delivered),.rejected(ps_dropped),.packet_errors(ps_admission_errors),.fatal_faults(ps_admission_faults),.fatal(ps_admission_fatal),.queued(),.collecting());
 axis_frame_admission #(.MAX_BYTES(8192),.ALLOW_PARTIAL_LAST(0),.FATAL_ON_REJECT(1)) rf_admission(
  .clk(udp_clk),.resetn(udp_local_resetn),.header_valid(observed_header && observed_port==10001),.udp_length(observed_length),
  .s_data(udp_rf_data),.s_keep(udp_rf_keep),.s_valid(udp_rf_valid),.s_last(udp_rf_last),.s_user(udp_rf_user),.s_ready(udp_rf_ready),
  .m_data(sm_udp_data),.m_keep(),.m_valid(sm_udp_valid),.m_last(sm_udp_last),.m_length(rf_admitted_length),.m_ready(sm_udp_ready),
  .admitted(rf_admitted),.completed(rf_delivered),.rejected(rf_dropped),.packet_errors(rf_admission_errors),.fatal_faults(rf_admission_faults),.fatal(rf_admission_fatal),.queued(),.collecting());
 stream_manager_cdc_candidate sm(
  .udp_aclk(udp_clk),.udp_aresetn(udp_local_resetn),.rf_aclk(rf_clk),.rf_aresetn(rf_local_resetn),
  .s00_axi_awaddr(sm_awaddr),.s00_axi_awprot(3'd0),.s00_axi_awvalid(sm_awvalid && udp_local_resetn),.s00_axi_awready(core_awready),
  .s00_axi_wdata(sm_wdata),.s00_axi_wstrb(sm_wstrb),.s00_axi_wvalid(sm_wvalid && udp_local_resetn),.s00_axi_wready(core_wready),
  .s00_axi_bresp(sm_bresp),.s00_axi_bvalid(core_bvalid),.s00_axi_bready(sm_bready && udp_local_resetn),
  .s00_axi_araddr(sm_araddr),.s00_axi_arprot(3'd0),.s00_axi_arvalid(sm_arvalid && udp_local_resetn),.s00_axi_arready(core_arready),
  .s00_axi_rdata(sm_rdata),.s00_axi_rresp(sm_rresp),.s00_axi_rvalid(core_rvalid),.s00_axi_rready(sm_rready && udp_local_resetn),
  .s00_udp_axis_tdata(sm_udp_data),.s00_udp_axis_tvalid(sm_udp_valid),.s00_udp_axis_tlast(sm_udp_last),.s00_udp_axis_tready(sm_udp_ready),
  .s01_rf_axis_tdata(return_input_data),.s01_rf_axis_tvalid(return_input_valid && rf_local_resetn),.s01_rf_axis_tlast(return_input_last),.s01_rf_axis_tready(core_return_ready),
  .m00_udp_axis_tdata(return_output_data),.m00_udp_axis_tvalid(return_output_valid),.m00_udp_axis_tlast(return_output_last),.m00_udp_axis_tuser(return_output_user),.m00_udp_axis_tready(return_ready),
  .m01_rf_axis_tdata(rf_upload_data),.m01_rf_axis_tvalid(core_rf_valid),.m01_rf_axis_tlast(rf_upload_last),.m01_rf_axis_tuser(rf_upload_user),.m01_rf_axis_tready(rf_upload_ready && rf_local_resetn),
  .tx_init(core_tx_init),.rx_init(core_rx_init),.tx_arst_in(udp_local_resetn),.rx_arst_in(udp_local_resetn),.side_info_completed(side_info_completed));
 legacy_ps_eth_egress #(.DEST_MAC(48'h020000000002),.SOURCE_MAC(48'h020000000001),.SOURCE_IP(32'hc6336402),.DEST_IP(32'hc0000201),.SOURCE_PORT(10000),.DEST_PORT(42000)) ps_protocol(
  .udp_clk(udp_clk),.udp_resetn(udp_local_resetn),.s_data({32'd0,ps_reply_data}),.s_keep(8'h0f),.s_valid(ps_reply_valid && udp_local_resetn),.s_last(1'b1),.s_user(1'b0),.s_ready(core_ps_reply_ready),
  .m_data(p_data),.m_keep(p_keep),.m_valid(p_valid),.m_last(p_last),.m_user(p_user),.m_ready(p_ready),
  .accepted_packets(ps_accepted),.completed_packets(ps_serialized),.idle(ps_idle),.faults(ps_faults),.fatal_level(ps_fatal));
 rxm1_eth_egress #(.DEST_MAC(48'h020000000002),.SOURCE_MAC(48'h020000000001),.SOURCE_IP(32'hc6336402),.DEST_IP(32'hc0000201),.UDP_PORT(10001)) rf_protocol(
  .udp_clk(udp_clk),.udp_resetn(udp_local_resetn),.s_data(return_output_data),.s_keep(8'hff),.s_valid(return_output_valid),.s_last(return_output_last),.s_user(1'b0),.s_ready(return_ready),
  .m_data(r_data),.m_keep(r_keep),.m_valid(r_valid),.m_last(r_last),.m_user(r_user),.m_ready(r_ready),
  .accepted_packets(rf_accepted),.completed_packets(rf_serialized),.idle(rf_idle),.faults(rf_faults),.fatal_level(rf_fatal));
 control_legacy_arbiter arp_ps(.clk(udp_clk),.resetn(udp_local_resetn),
  .legacy_data(arp_data),.legacy_keep(arp_keep),.legacy_valid(arp_valid),.legacy_last(arp_last),.legacy_user(arp_user),.legacy_ready(arp_ready),
  .control_data(p_data),.control_keep(p_keep),.control_valid(p_valid),.control_last(p_last),.control_user(p_user),.control_ready(p_ready),
  .m_data(a_data),.m_keep(a_keep),.m_valid(a_valid),.m_last(a_last),.m_user(a_user),.m_ready(a_ready),.selected_control(selected_ps),.idle(arp_ps_idle));
 control_legacy_arbiter others(.clk(udp_clk),.resetn(udp_local_resetn),
  .legacy_data(a_data),.legacy_keep(a_keep),.legacy_valid(a_valid),.legacy_last(a_last),.legacy_user(a_user),.legacy_ready(a_ready),
  .control_data(r_data),.control_keep(r_keep),.control_valid(r_valid),.control_last(r_last),.control_user(r_user),.control_ready(r_ready),
  .m_data(legacy_data),.m_keep(legacy_keep),.m_valid(core_legacy_valid),.m_last(legacy_last),.m_user(legacy_user),.m_ready(legacy_ready && udp_local_resetn),.selected_control(selected_rf),.idle(others_idle));
endmodule
