`timescale 1ns/1ps
// Isolated symbolic RXR1 registers + RXS1 + Ethernet serialization + owner
// fence. External original MAC ports MUST share udp_clk. No board base map.
module rxr1_admission_context_mac_path_candidate #(
 parameter [47:0] DEST_MAC=48'h020000000002,SOURCE_MAC=48'h020000000001,
 parameter [31:0] SOURCE_IP=32'hc0000201,DEST_IP=32'hc6336402,
 parameter [15:0] UDP_PORT=16'd10001,parameter OWNER_BITS=6,
 parameter [31:0] FRAME_DEADLINE_CYCLES=32'd1048576,WIRE_DEADLINE_CYCLES=32'd1048576
)(
 input wire rf_clk,rf_resetn,axis_resetn,udp_clk,udp_resetn,ctrl_clk,axi_resetn,
 input wire bind_valid,input wire [63:0] bind_nonce,
 // RF-local, already associated with this all-source SOF.
 input wire [511:0] frozen_context,output wire network_fatal_rf,
 input wire event_fire,input wire [63:0] event_data,input wire [7:0] event_keep,
 input wire event_sof,event_last,input wire [31:0] source_faults,
 input wire source_admission_fault,
 input wire [11:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output wire [1:0] s_bresp,output wire s_bvalid,input wire s_bready,
 input wire [11:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output wire [31:0] s_rdata,output wire [1:0] s_rresp,output wire s_rvalid,input wire s_rready,
 input wire [63:0] legacy_data,input wire [7:0] legacy_keep,
 input wire legacy_valid,legacy_last,legacy_user,output wire legacy_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,m_user,input wire m_ready,
 input wire [63:0] xgmii_data,input wire [7:0] xgmii_ctrl,
 input wire mac_bad_frame,mac_overflow,mac_underflow,
 output wire capture_running,capture_in_grid,output wire [31:0] session_faults,serializer_faults,mac_faults,
 output wire [63:0] serialized_packets,mac_rx_enqueued,mac_rx_completed,mac_legacy_completed,
 output wire mac_rx_idle
);
 wire [63:0] payload_data,rx_data;wire [7:0] payload_keep,rx_keep;
 wire payload_valid,payload_last,payload_user,payload_ready,rx_valid,rx_last,rx_user,rx_ready;
 wire serializer_idle,serializer_fatal,mac_fatal;
 wire [63:0] serializer_accepted;
 reg final_fault_level=0;
 always @(posedge udp_clk)final_fault_level<=final_fault_level || serializer_fatal || mac_fatal;
 (* ASYNC_REG="TRUE" *)reg [1:0] final_fault_sync=0;
 always @(posedge rf_clk)final_fault_sync<={final_fault_sync[0],final_fault_level};
 assign network_fatal_rf=final_fault_sync[1];
 wire [31:0] selected_source_faults=source_faults | (final_fault_sync[1] ? 32'h40000000:32'd0);
 wire [31:0] udp_path_faults={mac_faults[15:0],serializer_faults[15:0]};
 wire egress_idle=serializer_idle && mac_rx_idle;
 rxs1_admission_register_candidate receiver(.source_faults(selected_source_faults),
  .source_admission_fault(source_admission_fault || final_fault_sync[1]),
  .m_data(payload_data),.m_keep(payload_keep),.m_valid(payload_valid),.m_last(payload_last),.m_user(payload_user),.m_ready(payload_ready),
  .egress_completed(mac_rx_completed),.egress_idle(egress_idle),.udp_path_faults(udp_path_faults),
  .meta_flags(frozen_context[31:0]),.meta_tick(frozen_context[95:32]),
  .meta_sync_epoch(frozen_context[159:96]),.meta_cfo_epoch(frozen_context[223:160]),
  .meta_cpe_epoch(frozen_context[287:224]),.meta_nco_epoch(frozen_context[351:288]),
  .meta_clock_epoch(frozen_context[415:352]),.meta_tick_num(frozen_context[447:416]),
  .meta_tick_den(frozen_context[479:448]),.meta_tick_domain(frozen_context[511:480]),.*);
 rxm1_eth_egress #(.DEST_MAC(DEST_MAC),.SOURCE_MAC(SOURCE_MAC),.SOURCE_IP(SOURCE_IP),.DEST_IP(DEST_IP),.UDP_PORT(UDP_PORT)) serializer(
  .s_data(payload_data),.s_keep(payload_keep),.s_valid(payload_valid),.s_last(payload_last),.s_user(payload_user),.s_ready(payload_ready),
  .m_data(rx_data),.m_keep(rx_keep),.m_valid(rx_valid),.m_last(rx_last),.m_user(rx_user),.m_ready(rx_ready),
  .accepted_packets(serializer_accepted),.completed_packets(serialized_packets),.idle(serializer_idle),.faults(serializer_faults),.fatal_level(serializer_fatal),.*);
 rxm1_mac_boundary #(.OWNER_BITS(OWNER_BITS),.FRAME_DEADLINE_CYCLES(FRAME_DEADLINE_CYCLES),.WIRE_DEADLINE_CYCLES(WIRE_DEADLINE_CYCLES)) boundary(.clk(udp_clk),.resetn(udp_resetn),
  .rx_enqueued(mac_rx_enqueued),.rx_completed(mac_rx_completed),.legacy_completed(mac_legacy_completed),.rx_idle(mac_rx_idle),.faults(mac_faults),.fatal_level(mac_fatal),
  .legacy_enqueued(),.legacy_idle(),.selected_owner(),.pending_frames(),.*);
endmodule
