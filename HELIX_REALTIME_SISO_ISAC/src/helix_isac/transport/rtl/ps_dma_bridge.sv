`timescale 1ns/1ps
// ps_clk/resetn label the DMA stream side in ASYNC mode, not AXI-Lite.
module ps_dma_bridge #(parameter IDLE_CYCLES=1048576,COMMON_CLOCK=0)(
 input wire udp_clk,udp_resetn,ps_clk,ps_resetn,
 input wire [63:0] e_data,input wire [7:0] e_keep,input wire e_valid,e_last,output wire e_ready,
 input wire [63:0] ps_data,input wire [7:0] ps_keep,input wire ps_valid,ps_last,ps_user,output wire ps_ready,
 output wire [63:0] dma_rx_data,output wire [7:0] dma_rx_keep,output wire dma_rx_valid,dma_rx_last,input wire dma_rx_ready,
 input wire [63:0] dma_tx_data,input wire [7:0] dma_tx_keep,input wire dma_tx_valid,dma_tx_last,output wire dma_tx_ready,
 output wire [63:0] hrt_dma_data,output wire hrt_dma_valid,hrt_dma_last,input wire hrt_dma_ready,
 output wire [31:0] ps_reply_data,output wire ps_reply_valid,input wire ps_reply_ready,
 output wire [31:0] dma_udp_faults,dma_ps_faults,
 output wire [63:0] rx_committed,rx_delivered,tx_committed,tx_delivered,hrt_routed,reply_routed
);
 wire [63:0] merged_data,tx_data;wire [7:0] merged_keep,tx_keep;
 wire merged_valid,merged_last,merged_user,merged_ready,tx_valid,tx_last,tx_ready,rx_fifo_valid,tx_fifo_ready;
 wire [31:0] rx_source_faults,rx_dest_faults,tx_source_faults,tx_dest_faults,router_faults;
 wire udp_enabled=udp_resetn && dma_udp_faults==0,ps_enabled=ps_resetn && dma_ps_faults==0;
 assign dma_udp_faults=rx_source_faults|tx_dest_faults|router_faults;
 assign dma_ps_faults=rx_dest_faults|tx_source_faults;
 assign dma_rx_valid=rx_fifo_valid && ps_enabled;
 assign dma_tx_ready=tx_fifo_ready && ps_enabled;
 control_legacy_arbiter merge(.clk(udp_clk),.resetn(udp_enabled),
  .legacy_data(ps_data),.legacy_keep(ps_keep),.legacy_valid(ps_valid),.legacy_last(ps_last),.legacy_user(ps_user),.legacy_ready(ps_ready),
  .control_data(e_data),.control_keep(e_keep),.control_valid(e_valid),.control_last(e_last),.control_user(1'b0),.control_ready(e_ready),
  .m_data(merged_data),.m_keep(merged_keep),.m_valid(merged_valid),.m_last(merged_last),.m_user(merged_user),.m_ready(merged_ready),.selected_control(),.idle());
 generate if(COMMON_CLOCK)begin:common_stream_clock
  ps_dma_sync_transport #(.MAX_BYTES(127),.IDLE_CYCLES(IDLE_CYCLES)) rx_fifo(
   .clk(udp_clk),.resetn(udp_enabled && ps_resetn),
   .s_data(merged_data),.s_keep(merged_keep),.s_valid(merged_valid),.s_last(merged_last),.s_user(merged_user),.s_ready(merged_ready),
   .m_data(dma_rx_data),.m_keep(dma_rx_keep),.m_valid(rx_fifo_valid),.m_last(dma_rx_last),.m_ready(dma_rx_ready && ps_enabled),
   .faults(rx_source_faults),.committed(rx_committed),.delivered(rx_delivered));
  assign rx_dest_faults=rx_source_faults;
  ps_dma_sync_transport #(.MAX_BYTES(96),.IDLE_CYCLES(IDLE_CYCLES)) tx_fifo(
   .clk(udp_clk),.resetn(udp_enabled && ps_resetn),
   .s_data(dma_tx_data),.s_keep(dma_tx_keep),.s_valid(dma_tx_valid && ps_enabled),.s_last(dma_tx_last),.s_user(1'b0),.s_ready(tx_fifo_ready),
   .m_data(tx_data),.m_keep(tx_keep),.m_valid(tx_valid),.m_last(tx_last),.m_ready(tx_ready && udp_enabled),
   .faults(tx_source_faults),.committed(tx_committed),.delivered(tx_delivered));
  assign tx_dest_faults=tx_source_faults;
 end else begin:independent_stream_clock
 ps_dma_frame_cdc #(.MAX_BYTES(127),.IDLE_CYCLES(IDLE_CYCLES)) rx_cdc(
  .s_clk(udp_clk),.s_resetn(udp_enabled),.m_clk(ps_clk),.m_resetn(ps_enabled),
  .s_data(merged_data),.s_keep(merged_keep),.s_valid(merged_valid),.s_last(merged_last),.s_user(merged_user),.s_ready(merged_ready),
  .m_data(dma_rx_data),.m_keep(dma_rx_keep),.m_valid(rx_fifo_valid),.m_last(dma_rx_last),.m_ready(dma_rx_ready && ps_enabled),
  .s_faults(rx_source_faults),.m_faults(rx_dest_faults),.committed(rx_committed),.delivered(rx_delivered));
 ps_dma_frame_cdc #(.MAX_BYTES(96),.IDLE_CYCLES(IDLE_CYCLES)) tx_cdc(
  .s_clk(ps_clk),.s_resetn(ps_enabled),.m_clk(udp_clk),.m_resetn(udp_enabled),
  .s_data(dma_tx_data),.s_keep(dma_tx_keep),.s_valid(dma_tx_valid && ps_enabled),.s_last(dma_tx_last),.s_user(1'b0),.s_ready(tx_fifo_ready),
  .m_data(tx_data),.m_keep(tx_keep),.m_valid(tx_valid),.m_last(tx_last),.m_ready(tx_ready && udp_enabled),
  .s_faults(tx_source_faults),.m_faults(tx_dest_faults),.committed(tx_committed),.delivered(tx_delivered));
 end endgenerate
 ps_dma_tx_router #(.IDLE_CYCLES(IDLE_CYCLES)) route(.clk(udp_clk),.resetn(udp_enabled),
  .s_data(tx_data),.s_keep(tx_keep),.s_valid(tx_valid && udp_enabled),.s_last(tx_last),.s_ready(tx_ready),
  .hrt_data(hrt_dma_data),.hrt_valid(hrt_dma_valid),.hrt_last(hrt_dma_last),.hrt_ready(hrt_dma_ready),
  .reply_data(ps_reply_data),.reply_valid(ps_reply_valid),.reply_ready(ps_reply_ready),
  .faults(router_faults),.hrt_delivered(hrt_routed),.reply_delivered(reply_routed));
endmodule
