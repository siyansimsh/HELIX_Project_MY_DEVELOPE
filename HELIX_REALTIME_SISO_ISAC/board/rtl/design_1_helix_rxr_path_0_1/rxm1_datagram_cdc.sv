`timescale 1ns/1ps
// Isolated RXM1 packet transport. Uses the pinned repository frame FIFO.
// RF soft reset is deliberately not an interface reset input. Complete old
// packets may drain across a quiet RF epoch transition without being retagged.
module rxm1_datagram_cdc (
 input wire s_clk,s_reset,m_clk,m_reset,
 input wire [63:0] s_data,input wire [7:0] s_keep,
 input wire s_valid,s_last,s_user,output wire s_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,
 output wire m_valid,m_last,m_user,input wire m_ready,
 output wire source_lifetime_open,source_reset_latched,
 output reg [31:0] s_faults,m_faults,
 output reg [63:0] s_committed,m_delivered
);
 initial begin s_faults=0;m_faults=0;s_committed=0;m_delivered=0;end
 localparam [31:0] F_OVERFLOW=1,F_BAD_FRAME=2,F_RESET=4,F_EXHAUST=8,F_KEEP=16,F_PEER=32;
 localparam [63:0] MAX64=64'hffffffffffffffff;
 wire fs_ready,fm_valid,overflow,bad_frame,good_frame;
 reg s_started=0,m_started=0; // interface has left its initial reset
 reg s_reset_event=0,m_reset_event=0;
 wire s_runtime_reset=s_reset && s_started;
 wire m_runtime_reset=m_reset && m_started;
 // A short reset while a domain's clock is stopped must remain observable.
 // Initial reset is excluded because started only rises with reset deasserted.
 // These lifetime latches require implementation/timing review like the FIFO.
 always @(posedge s_clk or posedge s_runtime_reset)if(s_runtime_reset)s_reset_event<=1;
 always @(posedge m_clk or posedge m_runtime_reset)if(m_runtime_reset)m_reset_event<=1;
 // Aggregate in the producing domain, then cross a single registered bit.
 // A stopped-clock reset must still reach the peer: retain asynchronous preset
 // on the exported level as well as on the diagnostic reset event. Ordinary
 // errors set the level on the SAME edge as the local fault vector.
 reg s_fault_level=0,m_fault_level=0;
 reg [31:0] s_new,m_new;
 always @(posedge s_clk or posedge s_runtime_reset)
  if(s_runtime_reset)s_fault_level<=1;
  else s_fault_level<=s_fault_level || (s_faults|s_new)!=0;
 always @(posedge m_clk or posedge m_runtime_reset)
  if(m_runtime_reset)m_fault_level<=1;
  else m_fault_level<=m_fault_level || (m_faults|m_new)!=0;
 // Multibit status/counters stay local; their owner snapshots them separately.
 (* ASYNC_REG="TRUE" *) reg [1:0] m_fault_sync=0,s_fault_sync=0;
 always @(posedge s_clk)m_fault_sync<={m_fault_sync[0],m_fault_level};
 always @(posedge m_clk)s_fault_sync<={s_fault_sync[0],s_fault_level};
 wire admit=s_faults==0 && !s_reset && !s_reset_event && !m_fault_sync[1];
 // Same retained lifetime used by FIFO input admission.
 assign source_lifetime_open=admit;
 assign source_reset_latched=s_reset_event;
 assign s_ready=admit && fs_ready;
 assign m_valid=!m_reset && fm_valid;
 axis_async_fifo #(
  .DEPTH(16384),.DATA_WIDTH(64),.KEEP_ENABLE(1),.KEEP_WIDTH(8),
  .LAST_ENABLE(1),.ID_ENABLE(0),.DEST_ENABLE(0),.USER_ENABLE(1),.USER_WIDTH(1),
  .PIPELINE_OUTPUT(2),.FRAME_FIFO(1),.USER_BAD_FRAME_VALUE(1'b1),.USER_BAD_FRAME_MASK(1'b1),
  .DROP_OVERSIZE_FRAME(1),.DROP_BAD_FRAME(1),.DROP_WHEN_FULL(0)
 ) fifo (
  .s_clk(s_clk),.s_rst(s_reset),.s_axis_tdata(s_data),.s_axis_tkeep(s_keep),
  .s_axis_tvalid(s_valid && admit),.s_axis_tready(fs_ready),.s_axis_tlast(s_last),
  .s_axis_tid(8'd0),.s_axis_tdest(8'd0),.s_axis_tuser(s_user || s_keep!=8'hff),
  .m_clk(m_clk),.m_rst(m_reset),.m_axis_tdata(m_data),.m_axis_tkeep(m_keep),
  .m_axis_tvalid(fm_valid),.m_axis_tready(m_ready && !m_reset),.m_axis_tlast(m_last),
  .m_axis_tid(),.m_axis_tdest(),.m_axis_tuser(m_user),
  .s_status_overflow(overflow),.s_status_bad_frame(bad_frame),.s_status_good_frame(good_frame),
  .m_status_overflow(),.m_status_bad_frame(),.m_status_good_frame());
 always @* begin
  s_new=0;
  if(s_reset_event || s_runtime_reset)s_new=s_new|F_RESET;
  if(overflow)s_new=s_new|F_OVERFLOW;
  if(bad_frame)s_new=s_new|F_BAD_FRAME;
  if(m_fault_sync[1])s_new=s_new|F_PEER;
  if(s_valid && s_ready)begin
   if(s_keep!=8'hff)s_new=s_new|F_KEEP;
   if(s_user)s_new=s_new|F_BAD_FRAME;
  end
  if(good_frame && s_committed==MAX64)s_new=s_new|F_EXHAUST;
 end
 always @* begin
  m_new=0;
  if(m_reset_event || m_runtime_reset)m_new=m_new|F_RESET;
  if(s_fault_sync[1])m_new=m_new|F_PEER;
  if(m_valid && m_ready && m_last && m_delivered==MAX64)m_new=m_new|F_EXHAUST;
 end
 always @(posedge s_clk)begin
  if(!s_reset)s_started<=1;
  if(good_frame && s_committed!=MAX64)s_committed<=s_committed+1'b1;
  s_faults<=s_faults|s_new;
 end
 always @(posedge m_clk)begin
  if(!m_reset)m_started<=1;
  if(m_valid && m_ready && m_last && m_delivered!=MAX64)m_delivered<=m_delivered+1'b1;
  m_faults<=m_faults|m_new;
 end
endmodule
