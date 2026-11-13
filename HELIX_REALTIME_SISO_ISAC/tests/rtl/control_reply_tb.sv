`timescale 1ns/1ps
`include "CONTROL_REPLY_LIMITS.vh"
module reply_agent #(parameter integer MODE=0,COUNT=2,parameter [63:0] SEED=1)(input wire clk,output reg done=0);
 reg rst=1,allow=1;
 reg [63:0] dma_data=0,l_data=0,bg_data=0;reg [7:0] dma_keep=255,l_keep=255,bg_keep=255;
 reg dma_valid=0,dma_last=0,l_valid=0,l_last=0,bg_valid=0,bg_last=0;
 wire dma_ready;wire [63:0] p_data,c_data,a_data,m_data,x_data;wire [7:0] p_keep,c_keep,a_keep,m_keep,x_ctrl;
 wire p_valid,p_last,p_user,p_ready,c_valid,c_last,c_user,c_ready,a_valid,a_last,a_user,a_ready,m_valid,m_last,m_user,m_ready;
 wire l_ready,bg_ready,arb_owner,arb_idle,selected_owner,ctrl_exhausted,ser_fatal;
 wire payload_last_fire;
 wire [31:0] peer_ip,ctrl_faults,ser_faults,mac_faults;wire [15:0] peer_port,local_port;
 wire [63:0] ctrl_accepted,ctrl_submitted,ser_accepted,ser_completed,le,re,lc,rc;
 wire legacy_idle,rx_idle,mac_fatal,mac_ready,mac_bad,mac_over,mac_under,mac_good;wire [2:0] pending;
 control_reply_mac_candidate #(.PEER_IP(32'hc0000201),.LOCAL_IP(32'hc6336402),.PEER_PORT(42000),.LOCAL_PORT(10000),.FIRST_SEQUENCE(SEED),.FRAME_CYCLES(128)) candidate(
  .clk(clk),.resetn(!rst),.dma_data(dma_data),.dma_keep(dma_keep),.dma_valid(dma_valid),.dma_last(dma_last),.dma_ready(dma_ready),
  .legacy_data(l_data),.legacy_keep(l_keep),.legacy_valid(l_valid),.legacy_last(l_last),.legacy_user(1'b0),.legacy_ready(l_ready),
  .rx_data(bg_data),.rx_keep(bg_keep),.rx_valid(bg_valid),.rx_last(bg_last),.rx_user(1'b0),.rx_ready(bg_ready),
  .m_data(m_data),.m_keep(m_keep),.m_valid(m_valid),.m_last(m_last),.m_user(m_user),.m_ready(m_ready),
  .xgmii_data(x_data),.xgmii_ctrl(x_ctrl),.mac_bad_frame(mac_bad),.mac_overflow(mac_over),.mac_underflow(mac_under),
  .control_accepted(ctrl_accepted),.control_submitted(ctrl_submitted),.serialized(ser_completed),
  .non_rx_enqueued(le),.rx_enqueued(re),.non_rx_completed(lc),.rx_completed(rc),
  .non_rx_idle(legacy_idle),.rx_idle(rx_idle),.control_faults(ctrl_faults),.mac_faults(mac_faults),
  .selected_control(arb_owner),.selected_rx(selected_owner),.payload_last_fire(payload_last_fire),.exhausted(ctrl_exhausted));
 wire [63:0] ca_data=candidate.a_data;wire [7:0] ca_keep=candidate.a_keep;
 wire ca_valid=candidate.a_valid,ca_ready=candidate.a_ready,ca_last=candidate.a_last,ca_user=candidate.a_user;
 wire ser_idle=candidate.ser_idle;

 assign m_ready=mac_ready && allow;
 eth_mac_10g_fifo #(.ENABLE_PADDING(1),.ENABLE_DIC(1),.MIN_FRAME_LENGTH(64),.TX_FIFO_DEPTH(9000),.TX_FRAME_FIFO(1),.RX_FIFO_DEPTH(9000),.RX_FRAME_FIFO(1)) mac(
  .rx_clk(clk),.rx_rst(rst),.tx_clk(clk),.tx_rst(rst),.logic_clk(clk),.logic_rst(rst),.ptp_sample_clk(1'b0),
  .tx_axis_tdata(m_data),.tx_axis_tkeep(m_keep),.tx_axis_tvalid(m_valid && allow),.tx_axis_tready(mac_ready),.tx_axis_tlast(m_last),.tx_axis_tuser(m_user),
  .m_axis_tx_ptp_ts_ready(1'b1),.rx_axis_tready(1'b1),.xgmii_rxd(64'h0707070707070707),.xgmii_rxc(8'hff),.xgmii_txd(x_data),.xgmii_txc(x_ctrl),
  .tx_error_underflow(mac_under),.tx_fifo_overflow(mac_over),.tx_fifo_bad_frame(mac_bad),.tx_fifo_good_frame(mac_good),
  .ptp_ts_96(96'd0),.ptp_ts_step(1'b0),.ifg_delay(8'd12));
 reg [63:0] words[0:COUNT*12-1];reg [79:0] legacy_words[0:`BG_LEGACY_WORDS-1],rx_words[0:`BG_RX_WORDS-1];
 integer wire_file,input_file,counts_file,accept_file,cycle=0,wr=0,rd=0,tag[0:31],lane,kind;
 integer control_wire=0,legacy_wire=0,rx_wire=0,last_payload_cycle=0,last_control_term_cycle=0,stall_cycles=0;
 reg held=0;reg [73:0] held_word;reg held_owner;
 task check(input bit ok,input string message);begin if(!ok)$fatal(1,"reply mode%0d: %s",MODE,message);end endtask
 initial begin
  $readmemh($sformatf("HRT_%0d.hex",MODE),words);
  $readmemh("BG_LEGACY.hex",legacy_words);$readmemh("BG_RX.hex",rx_words);
  wire_file=$fopen($sformatf("REPLY_XGMII_%0d.hex",MODE),"w");input_file=$fopen($sformatf("DMA_INPUT_%0d.hex",MODE),"w");
  accept_file=$fopen($sformatf("REPLY_ACCEPT_%0d.hex",MODE),"w");
 end
 always @(posedge clk)begin
  cycle=cycle+1;
  if(!rst)begin
   check(!$isunknown({x_data,x_ctrl}),"unknown XGMII");
   $fdisplay(wire_file,"%0d %016h %02h",cycle,x_data,x_ctrl);
   if(dma_valid && dma_ready)$fdisplay(input_file,"%016h %02h %1h 0",dma_data,dma_keep,dma_last);
   if(payload_last_fire)last_payload_cycle=cycle;
   if(held)check(ca_valid && {ca_user,ca_last,ca_keep,ca_data}===held_word && arb_owner==held_owner,"whole frame arbiter changed during stall");
   held=ca_valid && !ca_ready;held_word={ca_user,ca_last,ca_keep,ca_data};held_owner=arb_owner;
   if(held)stall_cycles=stall_cycles+1;
   if(m_valid && m_ready)begin
    kind=selected_owner?2:(arb_owner?1:0);
    $fdisplay(accept_file,"%0d %0d %016h %02h %1h %1h",cycle,kind,m_data,m_keep,m_last,m_user);
    if(m_last)begin tag[wr]=kind;wr=wr+1;check(wr<32,"tag queue size");end
   end
   for(lane=0;lane<8;lane=lane+1)if(x_ctrl[lane] && x_data[lane*8+:8]==8'hfd)begin
    check(rd<wr,"TERM without queued frame");
    if(tag[rd]==1)begin control_wire=control_wire+1;last_control_term_cycle=cycle;end
    else if(tag[rd]==0)legacy_wire=legacy_wire+1;
    else rx_wire=rx_wire+1;
    rd=rd+1;
   end
   check(ctrl_faults==0 && mac_faults==0,"path fault");
   check(!mac_bad && !mac_over && !mac_under,"MAC error");
  end
 end
 task dma_beat(input [63:0] value,input bit last);integer n;begin
  @(negedge clk);dma_data=value;dma_last=last;dma_valid=1;n=0;
  do begin @(posedge clk);n=n+1;check(n<100000,"DMA ready timeout");end while(!dma_ready);
  @(negedge clk);dma_valid=0;dma_last=0;
 end endtask
 task send_replies;integer i;begin
  for(i=0;i<COUNT*12;i=i+1)dma_beat(words[i],i%12==11);
 end endtask
 task send_legacy;integer i,n;begin
  if(MODE==0)for(i=0;i<`BG_LEGACY_WORDS;i=i+1)begin
   @(negedge clk);l_data=legacy_words[i][63:0];l_keep=legacy_words[i][71:64];l_last=legacy_words[i][72];l_valid=1;n=0;
   do begin @(posedge clk);n=n+1;check(n<100000,"legacy ready timeout");end while(!l_ready);
   @(negedge clk);l_valid=0;l_last=0;
  end
 end endtask
 task send_rx;integer i,n;begin
  if(MODE==0)for(i=0;i<`BG_RX_WORDS;i=i+1)begin
   @(negedge clk);bg_data=rx_words[i][63:0];bg_keep=rx_words[i][71:64];bg_last=rx_words[i][72];bg_valid=1;n=0;
   do begin @(posedge clk);n=n+1;check(n<100000,"RX background ready timeout");end while(!bg_ready);
   @(negedge clk);bg_valid=0;bg_last=0;
  end
 end endtask
 integer n;
 initial begin
  allow=MODE!=0;repeat(32)@(negedge clk);rst=0;repeat(64)@(negedge clk);
  fork
   send_replies();send_legacy();send_rx();
   begin if(MODE==0)begin repeat(80)@(negedge clk);allow=1;end end
  join
  n=0;
  while(control_wire<COUNT || legacy_wire<(MODE==0?2:0) || rx_wire<(MODE==0?1:0) || !legacy_idle || !rx_idle || !ser_idle)begin
   @(negedge clk);n=n+1;check(n<100000,"wire drain timeout");
  end
  repeat(50)@(negedge clk);
  check(ctrl_accepted==COUNT && ctrl_submitted==COUNT && ser_completed==COUNT,"payload counter");
  check(last_control_term_cycle>last_payload_cycle,"payload LAST mistaken for wire TERM");
  if(MODE==0)check(stall_cycles>0 && lc==4 && rc==1,"three-source ownership/stall");
  if(MODE==2)check(ctrl_exhausted && !dma_ready,"MAX64 wrapped");
  counts_file=$fopen($sformatf("REPLY_COUNTS_%0d.json",MODE),"w");
  $fdisplay(counts_file,"{\"control_wire\":%0d,\"legacy_wire\":%0d,\"rx_wire\":%0d,\"last_payload_cycle\":%0d,\"last_control_term_cycle\":%0d,\"faults\":%0d,\"arbiter_stall_cycles\":%0d}",control_wire,legacy_wire,rx_wire,last_payload_cycle,last_control_term_cycle,mac_faults,stall_cycles);
  $fclose(counts_file);$fclose(wire_file);$fclose(input_file);$fclose(accept_file);
  $display("PASS reply_wire_mode_%0d",MODE);done=1;
 end
endmodule

module reply_negative_agent(input wire clk,output reg done=0);
 reg resetn=0,s_valid=0,s_last=0,s_user=0,m_ready=1;reg [63:0] s_data=0;reg [7:0] s_keep=255;
 wire s_ready;wire [63:0] m_data,accepted,submitted;wire [7:0] m_keep;wire m_valid,m_last,m_user;
 wire [31:0] peer_ip,faults;wire [15:0] peer_port,local_port;wire exhausted;
 control_reply_stream #(.PEER_IP(32'hc0000201),.PEER_PORT(42000),.LOCAL_PORT(10000),.FRAME_CYCLES(128)) dut(.*);
 reg [63:0] words[0:23];integer mode,i,n;reg [63:0] value;
 initial $readmemh("HRT_0.hex",words);
 task beat(input [63:0] data,input bit last,input [7:0] keep,input bit user);begin
  @(negedge clk);s_data=data;s_last=last;s_keep=keep;s_user=user;s_valid=1;
  @(posedge clk);if(!s_ready)$fatal(1,"negative reply not ready");
  @(negedge clk);s_valid=0;s_last=0;s_user=0;s_keep=255;
 end endtask
 initial begin
  for(mode=0;mode<13;mode=mode+1)begin
   @(negedge clk);resetn=0;repeat(3)@(negedge clk);resetn=1;
   for(i=0;i<12;i=i+1)beat(words[i],i==11,255,0);
   n=0;while(submitted!=1)begin @(negedge clk);n=n+1;if(n>100)$fatal(1,"negative prefix drain");end
   for(i=0;i<(mode==9?13:(mode==8?11:(mode==12?2:12)));i=i+1)begin
    value=i<12?words[12+i]:64'hfeed;
    case(mode)
     0:if(i==0)value=0;
     1:if(i==1)value=1;
     2:if(i==2)value=value^1;
     3:if(i==2)value=value^(64'h1<<32);
     4:if(i==2)value=value^(64'h1<<48);
     5:if(i==3)value=63;
     6:if(i==4)value=0;
     7:if(i==5)value=0;
     default:begin end
    endcase
    beat(value,mode!=12 && i==(mode==9?12:(mode==8?10:11)),mode==10 && i==11?8'h7f:8'hff,mode==11 && i==11);
   end
   n=0;while(faults==0)begin @(negedge clk);n=n+1;if(n>150)$fatal(1,"negative reply fault missing");end
   repeat(5)@(negedge clk);
   if(accepted!=1 || submitted!=1 || m_valid || s_ready)$fatal(1,"negative reply changed prefix");
   $display("PASS reply_negative_%0d",mode);
  end
  done=1;
 end
endmodule
module control_reply_tb;
 reg clk=0;always #3.2 clk=~clk;
 wire a,b,c,d,e;
 reply_agent normal(clk,a);
 reply_agent #(.MODE(1),.COUNT(3),.SEED(64'hfffffffe)) carry(clk,b);
 reply_agent #(.MODE(2),.COUNT(1),.SEED(64'hffffffffffffffff)) exhausted(clk,c);
 reply_agent #(.MODE(3),.COUNT(1)) error_reply(clk,d);
 reply_negative_agent negative(clk,e);
 initial begin wait(a&&b&&c&&d&&e);$display("RESULT PASS control_reply_tb");$finish;end
 initial begin #2000000;$fatal(1,"control reply simulation deadline");end
endmodule
