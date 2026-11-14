`timescale 1ns/1ps
// Bounded complete frames using the pinned axis_async_fifo, no new wire ABI.
// Both domains permanently fence after any runtime reset or local/peer error.
module ps_dma_frame_cdc #(parameter MAX_BYTES=127,IDLE_CYCLES=1048576)(
 input wire s_clk,s_resetn,m_clk,m_resetn,
 input wire [63:0] s_data,input wire [7:0] s_keep,input wire s_valid,s_last,s_user,output wire s_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,input wire m_ready,
 output reg [31:0] s_faults,m_faults,
 output reg [63:0] committed,delivered
);
 initial begin s_faults=0;m_faults=0;committed=0;delivered=0;end
 localparam [31:0] F_FRAME=1,F_KEEP=2,F_SIZE=4,F_RESET=8,F_PEER=16,F_IDLE=32,F_COUNT=64;
 reg s_started=0,m_started=0,s_reset_event=0,m_reset_event=0;
 wire s_runtime_reset=!s_resetn && s_started,m_runtime_reset=!m_resetn && m_started;
 always @(posedge s_clk or posedge s_runtime_reset)if(s_runtime_reset)s_reset_event<=1;
 always @(posedge m_clk or posedge m_runtime_reset)if(m_runtime_reset)m_reset_event<=1;
 reg s_level=0,m_level=0;reg [31:0] s_new,m_new;
 always @(posedge s_clk or posedge s_runtime_reset)if(s_runtime_reset)s_level<=1;else s_level<=s_level || (s_faults|s_new)!=0;
 always @(posedge m_clk or posedge m_runtime_reset)if(m_runtime_reset)m_level<=1;else m_level<=m_level || (m_faults|m_new)!=0;
 (* ASYNC_REG="TRUE" *) reg [1:0] s_peer=0,m_peer=0;
 always @(posedge s_clk)s_peer<={s_peer[0],m_level};
 always @(posedge m_clk)m_peer<={m_peer[0],s_level};
 wire s_enable=s_resetn && !s_reset_event && s_faults==0 && !s_peer[1];
 wire m_enable=m_resetn && !m_reset_event && m_faults==0 && !m_peer[1];
 wire fs_ready,fm_valid,good_frame,bad_frame,overflow,fm_user;
 reg [15:0] bytes_in=0;reg in_frame=0;reg [31:0] idle_age=0;
 reg [3:0] keep_bytes;integer k;
 always @* begin keep_bytes=0;for(k=0;k<8;k=k+1)keep_bytes=keep_bytes+s_keep[k];end
 wire bad_keep=s_keep==0 || (!s_last && s_keep!=255) || (s_last && (s_keep&(s_keep+8'd1))!=0);
 wire too_big=({1'b0,bytes_in}+keep_bytes)>MAX_BYTES;
 assign s_ready=s_enable && fs_ready;assign m_valid=m_enable && fm_valid;
 axis_async_fifo #(.DEPTH(512),.DATA_WIDTH(64),.KEEP_ENABLE(1),.KEEP_WIDTH(8),.LAST_ENABLE(1),
  .ID_ENABLE(0),.DEST_ENABLE(0),.USER_ENABLE(1),.USER_WIDTH(1),.PIPELINE_OUTPUT(2),.FRAME_FIFO(1),
  .USER_BAD_FRAME_VALUE(1'b1),.USER_BAD_FRAME_MASK(1'b1),.DROP_OVERSIZE_FRAME(1),.DROP_BAD_FRAME(1),.DROP_WHEN_FULL(0)) fifo(
  .s_clk(s_clk),.s_rst(!s_resetn),.s_axis_tdata(s_data),.s_axis_tkeep(s_keep),.s_axis_tvalid(s_valid && s_enable),
  .s_axis_tready(fs_ready),.s_axis_tlast(s_last),.s_axis_tid(8'd0),.s_axis_tdest(8'd0),.s_axis_tuser(s_user || bad_keep || too_big),
  .m_clk(m_clk),.m_rst(!m_resetn),.m_axis_tdata(m_data),.m_axis_tkeep(m_keep),.m_axis_tvalid(fm_valid),
  .m_axis_tready(m_ready && m_enable),.m_axis_tlast(m_last),.m_axis_tid(),.m_axis_tdest(),.m_axis_tuser(fm_user),
  .s_status_overflow(overflow),.s_status_bad_frame(bad_frame),.s_status_good_frame(good_frame),
  .m_status_overflow(),.m_status_bad_frame(),.m_status_good_frame());
 always @* begin
  s_new=0;m_new=0;
  if(s_reset_event || s_runtime_reset)s_new=s_new|F_RESET;
  if(m_reset_event || m_runtime_reset)m_new=m_new|F_RESET;
  if(s_peer[1])s_new=s_new|F_PEER;if(m_peer[1])m_new=m_new|F_PEER;
  if(overflow || bad_frame)s_new=s_new|F_FRAME;
  if(s_valid && s_ready)begin
   if(s_user)s_new=s_new|F_FRAME;if(bad_keep)s_new=s_new|F_KEEP;if(too_big)s_new=s_new|F_SIZE;
   if(!s_last && bytes_in+keep_bytes>=MAX_BYTES)s_new=s_new|F_SIZE;
  end
  if(in_frame && s_ready && !s_valid && idle_age==IDLE_CYCLES-1)s_new=s_new|F_IDLE;
  if(good_frame && committed==64'hffffffffffffffff)s_new=s_new|F_COUNT;
  if(m_valid && fm_user)m_new=m_new|F_FRAME;
  if(m_valid && m_ready && m_last && delivered==64'hffffffffffffffff)m_new=m_new|F_COUNT;
 end
 always @(posedge s_clk)begin
  if(s_resetn)s_started<=1;
  if(s_valid && s_ready)begin bytes_in<=s_last?0:bytes_in+keep_bytes;in_frame<=!s_last;idle_age<=0;end
  else if(in_frame && s_ready && !s_valid)idle_age<=idle_age+1'b1;
  if(good_frame && committed!=64'hffffffffffffffff)committed<=committed+1'b1;
  s_faults<=s_faults|s_new;
 end
 always @(posedge m_clk)begin
  if(m_resetn)m_started<=1;
  if(m_valid && m_ready && m_last && delivered!=64'hffffffffffffffff)delivered<=delivered+1'b1;
  m_faults<=m_faults|m_new;
 end
 initial if(MAX_BYTES<4 || MAX_BYTES>127 || IDLE_CYCLES<2)$fatal(1,"PS DMA geometry");
endmodule
