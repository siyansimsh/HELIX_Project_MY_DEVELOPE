`timescale 1ns/1ps
`include "MAC_LIMITS.vh"
module platform_mac_tb;
 reg clk=0,rst=1;always #3.2 clk=~clk;
 reg [63:0] s_data=0;reg [7:0] s_keep=0;reg s_valid=0,s_last=0,s_user=0;
 wire s_ready;wire [63:0] x_data;wire [7:0] x_ctrl;wire underflow,overflow,bad_frame,good_frame;
 eth_mac_10g_fifo #(.ENABLE_PADDING(1),.ENABLE_DIC(1),.MIN_FRAME_LENGTH(64),.TX_FIFO_DEPTH(9000),.TX_FRAME_FIFO(1),.RX_FIFO_DEPTH(9000),.RX_FRAME_FIFO(1)) dut(
  .rx_clk(clk),.rx_rst(rst),.tx_clk(clk),.tx_rst(rst),.logic_clk(clk),.logic_rst(rst),.ptp_sample_clk(1'b0),
  .tx_axis_tdata(s_data),.tx_axis_tkeep(s_keep),.tx_axis_tvalid(s_valid),.tx_axis_tready(s_ready),.tx_axis_tlast(s_last),.tx_axis_tuser(s_user),
  .m_axis_tx_ptp_ts_ready(1'b1),.rx_axis_tready(1'b1),.xgmii_rxd(64'h0707070707070707),.xgmii_rxc(8'hff),.xgmii_txd(x_data),.xgmii_txc(x_ctrl),
  .tx_error_underflow(underflow),.tx_fifo_overflow(overflow),.tx_fifo_bad_frame(bad_frame),.tx_fifo_good_frame(good_frame),
  .ptp_ts_96(96'd0),.ptp_ts_step(1'b0),.ifg_delay(8'd12));
 reg done=0,failed=0,in_wire=0;
 reg [79:0] stimulus[0:`MAC_WORDS-1];
 integer cycles=0,input_frames=0,wire_frames=0,good=0,bad=0,over=0,lane,file,trace,accept_trace,i,n;
 reg [7:0] byte_value;
 initial begin
  $readmemh("MAC_INPUT.hex",stimulus);trace=$fopen("MAC_XGMII.hex","w");accept_trace=$fopen("MAC_ACCEPT.hex","w");
 end
 task check(input ok,input string reason);begin if(ok!==1'b1)begin failed=1;$fatal(1,"platform MAC: %s",reason);end end endtask
 always @(posedge clk)begin
  cycles=cycles+1;
  if(!rst)begin
   check(!$isunknown({x_data,x_ctrl}),"unknown XGMII output");check(!underflow,"MAC TX underflow");
   if(s_valid && s_ready)begin
    $fdisplay(accept_trace,"%0d %016h %02h %1h %1h",cycles,s_data,s_keep,s_last,s_user);
    if(s_last)input_frames=input_frames+1;
   end
   if(good_frame)good=good+1;if(bad_frame)bad=bad+1;if(overflow)over=over+1;
   $fdisplay(trace,"%0d %016h %02h",cycles,x_data,x_ctrl);
   for(lane=0;lane<8;lane=lane+1)if(x_ctrl[lane])begin
    byte_value=x_data[lane*8+:8];
    if(byte_value==8'hfb)begin check(!in_wire && (lane==0 || lane==4),"bad XGMII START");in_wire=1;end
    else if(byte_value==8'hfd)begin check(in_wire,"orphan XGMII TERM");wire_frames=wire_frames+1;in_wire=0;end
    else check(byte_value==8'h07 && !in_wire,"unexpected XGMII control symbol");
   end
  end
 end
 task beat(input [63:0] data,input [7:0] keep,input last,user);
  integer timeout;reg accepted;
  begin
   @(negedge clk);s_data=data;s_keep=keep;s_last=last;s_user=user;s_valid=1;timeout=0;accepted=0;
   while(!accepted)begin @(posedge clk);accepted=s_ready;timeout=timeout+1;check(timeout<10000,"MAC input ready deadline");end
   @(negedge clk);s_valid=0;s_last=0;s_user=0;
  end
 endtask
 initial begin
  repeat(32)@(negedge clk);rst=0;repeat(64)@(negedge clk);
  for(i=0;i<`MAC_WORDS;i=i+1)begin
   beat(stimulus[i][63:0],stimulus[i][71:64],stimulus[i][72],1'b0);
   if(i%17==0)repeat(2)@(negedge clk);
  end
  check(input_frames==24 && wire_frames<24,"AXI LAST unexpectedly proved XGMII tail completion");
  file=$fopen("MAC_INGRESS_DONE.json","w");
  $fdisplay(file,"{\"axis_frames\":%0d,\"xgmii_frames\":%0d,\"xgmii_in_frame\":%0d,\"cycle\":%0d}",input_frames,wire_frames,in_wire,cycles);$fclose(file);
  $display("PASS mac_input_last_precedes_xgmii_drain");
  n=0;while(wire_frames<24)begin @(negedge clk);n=n+1;check(n<10000,"XGMII drain deadline");end
  repeat(100)@(negedge clk);check(good==24 && bad==0 && over==0 && !in_wire,"normal MAC status");
  $display("PASS mac_saved_24_frames_drain");
  // Explicit negative replay, not another source grid/acquisition.
  for(i=0;i<`MAC_FIRST_WORDS;i=i+1)beat(stimulus[i][63:0],stimulus[i][71:64],stimulus[i][72],stimulus[i][72]);
  repeat(100)@(negedge clk);check(bad==1 && over==0 && wire_frames==24,"bad frame was transmitted or not reported");
  $display("PASS mac_bad_tuser_frame_dropped");
  // Constructed over-capacity frame, not valid RXM1 or measured RF loss.
  for(i=0;i<2125;i=i+1)beat(i,8'hff,i==2124,1'b0);
  repeat(100)@(negedge clk);check(over==1 && bad==1 && wire_frames==24 && good==24,"oversize frame was transmitted or not reported");
  check(input_frames==26 && !in_wire,"MAC final denominator");
  file=$fopen("MAC_COUNTS.json","w");
  $fdisplay(file,"{\"axis_frames\":%0d,\"normal_frames\":24,\"good_frames\":%0d,\"bad_frames\":%0d,\"overflow_frames\":%0d,\"xgmii_frames\":%0d,\"fifo_capacity_bytes\":%0d}",input_frames,good,bad,over,wire_frames,(1<<dut.tx_fifo.fifo_inst.ADDR_WIDTH)*8);$fclose(file);
  $fclose(trace);$fclose(accept_trace);done=1;$display("PASS mac_oversize_frame_dropped");$display("RESULT PASS platform_mac_tb");$finish;
 end
 initial begin #1000000;check(0,"bounded MAC simulation deadline");end
endmodule
