`timescale 1ns/1ps
// WIP: not compiled, simulated, synthesized or integrated. Reference MAC
// logic clock aliases phy_tx_clk; actual P3 clock identity remains pending.
// Observe actual MAC TX-domain XGMII. Cross ordered metadata, never I/Q or
// fabricated Ethernet bytes. One lifetime; resets/faults never auto-rearm.
module mac_native_observer #(
 parameter EVENT_DEPTH=16,parameter [31:0] STARTUP_CYCLES=32'd1048576
)(
 input wire tx_clk,tx_resetn,logic_clk,logic_resetn,
 input wire [63:0] xgmii_data,input wire [7:0] xgmii_ctrl,input wire tx_underflow,
 output wire ready,event_valid,event_start,event_term,output wire [63:0] event_sequence,
 output reg [31:0] faults=0,output wire fatal,
 // Native-domain diagnostic only: not an atomic logic-domain status word.
 output reg [31:0] native_first_fault=0,
 output reg [63:0] native_terms=0,delivered_terms=0
);
 initial if(EVENT_DEPTH<4 || EVENT_DEPTH>256 || (EVENT_DEPTH&(EVENT_DEPTH-1))!=0 || STARTUP_CYCLES<2)
  $fatal(1,"bounded event depth must be power-of-two4..256; startup cycles >=2");
 reg tx_armed=0,logic_armed=0,tx_reset_event=0,logic_reset_event=0;
 always @(posedge tx_clk)if(tx_resetn)tx_armed<=1;
 always @(posedge logic_clk)if(logic_resetn)logic_armed<=1;
 always @(posedge tx_clk or negedge tx_resetn)
  if(!tx_resetn)tx_reset_event<=1;else if(!tx_armed)tx_reset_event<=0;
 always @(posedge logic_clk or negedge logic_resetn)
  if(!logic_resetn)logic_reset_event<=1;else if(!logic_armed)logic_reset_event<=0;
 (* ASYNC_REG="TRUE" *)reg [1:0] logic_seen=0;
 always @(posedge tx_clk)logic_seen<={logic_seen[0],logic_armed};
 reg initialized=0,native_failed=0,in_wire=0;
 wire fifo_ready,fifo_valid,fifo_take;wire [71:0] fifo_data;
 always @(posedge tx_clk)
  if(tx_armed && tx_resetn && !tx_reset_event && logic_seen[1] && fifo_ready && !native_failed)initialized<=1;
 reg start_seen,term_seen,next_in_wire;reg [31:0] native_error;reg [7:0] octet;integer lane;
 always @* begin
  native_error=0;start_seen=0;term_seen=0;next_in_wire=in_wire;octet=0;
  if(tx_armed && tx_reset_event)native_error=1;
  if(tx_armed && tx_resetn && !tx_reset_event)begin
   if(tx_underflow)native_error=native_error|32'h8;
   if(initialized)begin
    for(lane=0;lane<8;lane=lane+1)begin
     octet=xgmii_data[lane*8+:8];
     if(xgmii_ctrl[lane])begin
      if(octet==8'hfb)begin
       if(next_in_wire || (lane!=0 && lane!=4) || start_seen || term_seen)native_error=native_error|32'h80;
       next_in_wire=1;start_seen=1;
      end else if(octet==8'hfd)begin
       if(!next_in_wire || term_seen || start_seen)native_error=native_error|32'h80;
       next_in_wire=0;term_seen=1;
      end else if(octet!=8'h07 || next_in_wire)native_error=native_error|32'h80;
     end else if(!next_in_wire)native_error=native_error|32'h80;
    end
    if(start_seen || term_seen)begin
     if(native_terms==64'hffffffffffffffff)native_error=native_error|32'h40;
     if(!fifo_ready)native_error=native_error|32'h400;
    end
   end
  end
 end
 wire publish=initialized && tx_resetn && !tx_reset_event && !native_failed && native_error==0 && (start_seen || term_seen);
 always @(posedge tx_clk)begin
  if(!native_failed && native_error!=0)begin native_failed<=1;native_first_fault<=native_error;end
  if(initialized && !native_failed && native_error==0)begin
   in_wire<=next_in_wire;
   if(publish && term_seen)native_terms<=native_terms+1'b1;
  end
 end
 axis_async_fifo #(.DEPTH(EVENT_DEPTH),.DATA_WIDTH(72),.KEEP_ENABLE(0),.KEEP_WIDTH(1),.LAST_ENABLE(1),
  .ID_ENABLE(0),.DEST_ENABLE(0),.USER_ENABLE(0),.FRAME_FIFO(0),.PIPELINE_OUTPUT(2)) events(
  .s_clk(tx_clk),.s_rst(!tx_resetn),.s_axis_tdata({6'd0,native_terms+64'd1,term_seen,start_seen}),.s_axis_tkeep(1'b1),
  .s_axis_tvalid(publish),.s_axis_tready(fifo_ready),.s_axis_tlast(1'b1),.s_axis_tid(8'd0),.s_axis_tdest(8'd0),.s_axis_tuser(1'b0),
  .m_clk(logic_clk),.m_rst(!logic_resetn),.m_axis_tdata(fifo_data),.m_axis_tvalid(fifo_valid),.m_axis_tready(fifo_take),
  .m_axis_tkeep(),.m_axis_tlast(),.m_axis_tid(),.m_axis_tdest(),.m_axis_tuser(),
  .s_status_overflow(),.s_status_bad_frame(),.s_status_good_frame(),.m_status_overflow(),.m_status_bad_frame(),.m_status_good_frame());
 // Only single-bit retained levels cross here. native_first_fault stays in
 // tx_clk; a logic-domain generic native-failure bit never claims atomic code.
 (* ASYNC_REG="TRUE" *)reg [1:0] init_sync=0,failed_sync=0,reset_sync=0;
 always @(posedge logic_clk)begin
  init_sync<={init_sync[0],initialized};failed_sync<={failed_sync[0],native_failed};reset_sync<={reset_sync[0],tx_reset_event};
 end
 reg received_start=0,init_seen=0;reg [31:0] startup_age=0;reg [31:0] logic_error;
 wire live=logic_armed && logic_resetn && !logic_reset_event;
 assign ready=live && init_sync[1] && !failed_sync[1] && !reset_sync[1] && faults==0;
 always @* begin
  logic_error=0;
  if(logic_armed && (logic_reset_event || (init_seen && reset_sync[1])))logic_error=1;
  if(live)begin
   if(failed_sync[1])logic_error=logic_error|32'h800;
   if(!init_sync[1] && startup_age>=STARTUP_CYCLES-1)logic_error=logic_error|32'h1000;
   if(ready && fifo_valid)begin
    if(fifo_data[71:66]!=0 || fifo_data[1:0]==0 || fifo_data[1:0]==3 ||
       delivered_terms==64'hffffffffffffffff || fifo_data[65:2]!=delivered_terms+64'd1 ||
       (fifo_data[0] ? received_start:!received_start))logic_error=logic_error|32'h4000;
   end
  end
 end
 assign fatal=(faults|logic_error)!=0;
 assign event_valid=ready && fifo_valid && logic_error==0;
 assign event_start=event_valid && fifo_data[0];assign event_term=event_valid && fifo_data[1];
 assign event_sequence=fifo_data[65:2];assign fifo_take=event_valid;
 always @(posedge logic_clk)begin
  faults<=faults|logic_error;
  if(init_sync[1])init_seen<=1;
  if(live && !init_sync[1] && faults==0 && startup_age<STARTUP_CYCLES)startup_age<=startup_age+1'b1;
  if(event_valid)begin
   received_start<=fifo_data[0];if(fifo_data[1])delivered_terms<=delivered_terms+1'b1;
  end
 end
endmodule
