`timescale 1ns/1ps
// Retained common-clock MM2S FIFO/router. Bulk changes only the RX path.
module ps_bulk_dma_tx_path #(parameter IDLE_CYCLES=1048576)(
 input wire clk,resetn,
 input wire [63:0] dma_tx_data,input wire [7:0] dma_tx_keep,
 input wire dma_tx_valid,dma_tx_last,output wire dma_tx_ready,
 output wire [63:0] hrt_dma_data,output wire hrt_dma_valid,hrt_dma_last,input wire hrt_dma_ready,
 output wire [31:0] ps_reply_data,output wire ps_reply_valid,input wire ps_reply_ready,
 output wire [31:0] faults,output wire [63:0] tx_committed,tx_delivered,hrt_routed,reply_routed
);
 wire [63:0] data;wire [7:0] keep;
 wire valid,last,ready,fifo_valid,fifo_ready;
 wire [31:0] fifo_faults,router_faults;
 assign faults=fifo_faults|router_faults;
 wire enabled=resetn && faults==0;
 assign dma_tx_ready=fifo_ready && enabled;
 assign valid=fifo_valid && enabled;
 ps_dma_sync_transport #(.MAX_BYTES(96),.IDLE_CYCLES(IDLE_CYCLES)) fifo(
  .clk(clk),.resetn(enabled),
  .s_data(dma_tx_data),.s_keep(dma_tx_keep),.s_valid(dma_tx_valid && enabled),.s_last(dma_tx_last),.s_user(1'b0),.s_ready(fifo_ready),
  .m_data(data),.m_keep(keep),.m_valid(fifo_valid),.m_last(last),.m_ready(ready && enabled),
  .faults(fifo_faults),.committed(tx_committed),.delivered(tx_delivered));
 ps_dma_tx_router #(.IDLE_CYCLES(IDLE_CYCLES)) route(.clk(clk),.resetn(enabled),
  .s_data(data),.s_keep(keep),.s_valid(valid),.s_last(last),.s_ready(ready),
  .hrt_data(hrt_dma_data),.hrt_valid(hrt_dma_valid),.hrt_last(hrt_dma_last),.hrt_ready(hrt_dma_ready),
  .reply_data(ps_reply_data),.reply_valid(ps_reply_valid),.reply_ready(ps_reply_ready),
  .faults(router_faults),.hrt_delivered(hrt_routed),.reply_delivered(reply_routed));
endmodule
