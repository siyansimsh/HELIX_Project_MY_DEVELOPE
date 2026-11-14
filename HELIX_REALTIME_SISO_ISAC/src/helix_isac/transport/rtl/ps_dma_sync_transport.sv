`timescale 1ns/1ps
// Reference ETH DMA stream and UDP share phy_tx_clk. No added data CDC.
module ps_dma_sync_transport #(parameter MAX_BYTES=127,IDLE_CYCLES=1048576)(
 input wire clk,resetn,
 input wire [63:0] s_data,input wire [7:0] s_keep,input wire s_valid,s_last,s_user,output wire s_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,input wire m_ready,
 output reg [31:0] faults,output reg [63:0] committed,delivered
);
 reg armed=0,reset_event=0,in_frame=0;reg [15:0] bytes_in=0;reg [31:0] idle_age=0,events;
 initial begin faults=0;committed=0;delivered=0;end
 always @(posedge clk)if(resetn)armed<=1;
 wire runtime_reset=!resetn && armed;
 always @(posedge clk or posedge runtime_reset)if(runtime_reset)reset_event<=1;
 wire enabled=resetn && !reset_event && faults==0;
 wire fs_ready,fm_valid,good_frame,bad_frame,overflow;
 reg [3:0] keep_bytes;integer k;
 always @* begin keep_bytes=0;for(k=0;k<8;k=k+1)keep_bytes=keep_bytes+s_keep[k];end
 wire bad_keep=s_keep==0 || (!s_last && s_keep!=255) || (s_last && (s_keep&(s_keep+8'd1))!=0);
 wire too_big=({1'b0,bytes_in}+keep_bytes)>MAX_BYTES;
 assign s_ready=enabled && fs_ready;assign m_valid=enabled && fm_valid;
 axis_fifo #(.DEPTH(512),.DATA_WIDTH(64),.KEEP_ENABLE(1),.KEEP_WIDTH(8),.LAST_ENABLE(1),
  .ID_ENABLE(0),.DEST_ENABLE(0),.USER_ENABLE(1),.USER_WIDTH(1),.PIPELINE_OUTPUT(2),.FRAME_FIFO(1),
  .USER_BAD_FRAME_VALUE(1'b1),.USER_BAD_FRAME_MASK(1'b1),.DROP_OVERSIZE_FRAME(1),.DROP_BAD_FRAME(1),.DROP_WHEN_FULL(0)) fifo(
  .clk(clk),.rst(!resetn),.s_axis_tdata(s_data),.s_axis_tkeep(s_keep),.s_axis_tvalid(s_valid && enabled),
  .s_axis_tready(fs_ready),.s_axis_tlast(s_last),.s_axis_tid(8'd0),.s_axis_tdest(8'd0),.s_axis_tuser(s_user || bad_keep || too_big),
  .m_axis_tdata(m_data),.m_axis_tkeep(m_keep),.m_axis_tvalid(fm_valid),.m_axis_tready(m_ready && enabled),.m_axis_tlast(m_last),
  .m_axis_tid(),.m_axis_tdest(),.m_axis_tuser(),.status_overflow(overflow),.status_bad_frame(bad_frame),.status_good_frame(good_frame));
 always @(posedge clk)begin
  events=0;
  if(reset_event || runtime_reset)events=events|8;
  if(enabled)begin
   if(overflow || bad_frame)events=events|1;
   if(s_valid && s_ready)begin
    if(s_user)events=events|1;if(bad_keep)events=events|2;if(too_big || (!s_last && bytes_in+keep_bytes>=MAX_BYTES))events=events|4;
    bytes_in<=s_last?0:bytes_in+keep_bytes;in_frame<=!s_last;idle_age<=0;
   end else if(in_frame && s_ready && !s_valid)begin
    if(idle_age==IDLE_CYCLES-1)events=events|32;else idle_age<=idle_age+1'b1;
   end
   if(good_frame)begin if(committed==64'hffffffffffffffff)events=events|64;else committed<=committed+1'b1;end
   if(m_valid && m_ready && m_last)begin if(delivered==64'hffffffffffffffff)events=events|64;else delivered<=delivered+1'b1;end
  end
  faults<=faults|events;
 end
endmodule
