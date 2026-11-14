// Candidate load/loop FIFO and payload-bound vector8 -> SSR2 I/Q16 path.
// Configuration belongs to loop_clk and must be bound before GPIO START.
// The profile port is symbolic: no physical AXI base or CDC is implied.
module helix_lbm_sample_path(
 input wire dma_clk,loop_clk,dma_resetn,loop_resetn,
 input wire [94:0] gpio,
 input wire cfg_valid,input wire [31:0] cfg_control,cfg_storage_bytes,
 output wire cfg_ready,configured,
 input wire [255:0] s_data,input wire [31:0] s_keep,
 input wire s_last,s_valid,output wire s_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,
 output wire m_last,m_valid,input wire m_ready,output wire trigger,
 output wire [3:0] faults,output wire stopped,wait_input,
 output wire [63:0] vector_count,sample_count,frame_count,dma_last_count,
 output wire load_sync,loop_sync,start_sync,dma_run_resetn,loop_run_resetn
);
 wire [255:0] raw_data;wire [31:0] raw_keep;
 wire raw_last,raw_valid,raw_ready;
 helix_lbm_load_path storage_path(
  .dma_clk(dma_clk),.loop_clk(loop_clk),.dma_resetn(dma_resetn),.loop_resetn(loop_resetn),.gpio(gpio),
  .s_data(s_data),.s_keep(s_keep),.s_last(s_last),.s_valid(s_valid),.s_ready(s_ready),
  .m_data(raw_data),.m_keep(raw_keep),.m_last(raw_last),.m_valid(raw_valid),.m_ready(raw_ready),
  .load_sync(load_sync),.loop_sync(loop_sync),.start_sync(start_sync),
  .dma_run_resetn(dma_run_resetn),.loop_run_resetn(loop_run_resetn));
 lbm_sample_formatter formatter(
  .clk(loop_clk),.resetn(loop_resetn),.fifo_resetn(loop_run_resetn),.run(start_sync),
  .cfg_valid(cfg_valid),.cfg_control(cfg_control),.cfg_storage_bytes(cfg_storage_bytes),
  .cfg_ready(cfg_ready),.configured(configured),
  .s_data(raw_data),.s_keep(raw_keep),.s_last(raw_last),.s_valid(raw_valid),.s_ready(raw_ready),
  .m_data(m_data),.m_keep(m_keep),.m_last(m_last),.m_valid(m_valid),.m_ready(m_ready),.trigger(trigger),
  .faults(faults),.stopped(stopped),.wait_input(wait_input),
  .vector_count(vector_count),.sample_count(sample_count),.frame_count(frame_count),.dma_last_count(dma_last_count));
endmodule
