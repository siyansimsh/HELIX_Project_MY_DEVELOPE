`timescale 1ns/1ps
// DEPTH in this pinned axis_fifo is bytes when KEEP_WIDTH=8, not beats.
// Direct LAST counters close the latency gap before status_good_frame updates.
module ps_bulk_frame_fifo #(parameter MAX_BYTES=8192,FIFO_BYTES=32768,IDLE_CYCLES=1048576)(
 input wire clk,resetn,
 input wire [63:0] s_data,input wire [7:0] s_keep,input wire s_valid,s_last,s_user,output wire s_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,input wire m_ready,
 output reg [31:0] faults,output reg [63:0] accepted,delivered,output wire idle
);
 reg armed=0,warm=0,in_frame=0;reg [15:0] bytes_in=0;reg [31:0] age=0,events;
 initial begin faults=0;accepted=0;delivered=0;end
 always @(posedge clk)if(resetn)armed<=1;
 wire runtime_reset=armed && !resetn;
 always @(posedge clk or posedge runtime_reset)if(runtime_reset)warm<=1;
 wire enabled=resetn && !warm && faults==0;
 reg [3:0] count;integer j;
 always @* begin count=0;for(j=0;j<8;j=j+1)count=count+s_keep[j];end
 wire bad_keep=s_keep==0 || (!s_last && s_keep!=255) || (s_last && (s_keep&(s_keep+8'd1))!=0);
 wire too_big={1'b0,bytes_in}+count>MAX_BYTES;
 wire fs_ready,fm_valid,good_frame,bad_frame,overflow;
 assign s_ready=enabled && fs_ready;assign m_valid=enabled && fm_valid;
 assign idle=enabled && !in_frame && accepted==delivered && !fm_valid && !s_valid;
 axis_fifo #(.DEPTH(FIFO_BYTES),.DATA_WIDTH(64),.KEEP_ENABLE(1),.KEEP_WIDTH(8),.LAST_ENABLE(1),
  .ID_ENABLE(0),.DEST_ENABLE(0),.USER_ENABLE(1),.USER_WIDTH(1),.PIPELINE_OUTPUT(2),.FRAME_FIFO(1),
  .USER_BAD_FRAME_VALUE(1'b1),.USER_BAD_FRAME_MASK(1'b1),.DROP_OVERSIZE_FRAME(1),.DROP_BAD_FRAME(1),.DROP_WHEN_FULL(0)) fifo(
  .clk(clk),.rst(!resetn),.s_axis_tdata(s_data),.s_axis_tkeep(s_keep),.s_axis_tvalid(s_valid && enabled),.s_axis_tlast(s_last),
  .s_axis_tuser(s_user || bad_keep || too_big),.s_axis_tid(8'd0),.s_axis_tdest(8'd0),.s_axis_tready(fs_ready),
  .m_axis_tdata(m_data),.m_axis_tkeep(m_keep),.m_axis_tvalid(fm_valid),.m_axis_tlast(m_last),.m_axis_tready(m_ready && enabled),
  .m_axis_tid(),.m_axis_tdest(),.m_axis_tuser(),.status_overflow(overflow),.status_bad_frame(bad_frame),.status_good_frame(good_frame));
 initial if(MAX_BYTES<96 || MAX_BYTES>8192 || FIFO_BYTES<2*MAX_BYTES || (FIFO_BYTES&(FIFO_BYTES-1))!=0 || FIFO_BYTES%8 || IDLE_CYCLES<2)$fatal(1,"bulk FIFO geometry");
 always @(posedge clk)begin
  events=0;if(warm || runtime_reset)events=events|8;
  if(enabled)begin
   if(overflow || bad_frame)events=events|1;
   if(s_valid && s_ready)begin
    if(s_user)events=events|1;if(bad_keep)events=events|2;
    if(too_big || (!s_last && bytes_in+count>=MAX_BYTES))events=events|4;
    bytes_in<=s_last?0:bytes_in+count;in_frame<=!s_last;age<=0;
    if(s_last)begin if(accepted==64'hffffffffffffffff)events=events|64;else accepted<=accepted+1'b1;end
   end else if(in_frame && s_ready && !s_valid)begin
    if(age==IDLE_CYCLES-1)events=events|32;else age<=age+1'b1;
   end
   if(m_valid && m_ready && m_last)begin
    if(delivered==64'hffffffffffffffff || delivered>=accepted)events=events|64;
    else delivered<=delivered+1'b1;
   end
  end
  faults<=faults|events;
 end
endmodule
