`timescale 1ns/1ps
module ps_dma_bridge_agent #(parameter ID=0)(output reg done);
 localparam COMMON=ID>=20,SCENE=ID==20?0:ID==21?5:ID==22?16:ID==23?17:ID;
 integer uc=0,pc=0;
 initial done=0;
 reg udp_clk=0,ps_clk=0,udp_on=1,ps_on=1,udp_resetn=0,ps_resetn=0;
 always #3.2 if(udp_on)udp_clk=~udp_clk;
 always #5.3 if(ps_on)ps_clk=~ps_clk;
 reg [63:0] e_data=0,ps_data=0,dma_tx_data=0;reg [7:0] e_keep=0,ps_keep=0,dma_tx_keep=0;
 reg e_valid=0,e_last=0,ps_valid=0,ps_last=0,ps_user=0,dma_tx_valid=0,dma_tx_last=0;
 wire e_ready,ps_ready,dma_tx_ready;
 wire [63:0] dma_rx_data,hrt_dma_data;wire [7:0] dma_rx_keep;wire dma_rx_valid,dma_rx_last,hrt_dma_valid,hrt_dma_last;
 wire [31:0] ps_reply_data,dma_udp_faults,dma_ps_faults;wire ps_reply_valid;
 reg rx_enable=1,hrt_enable=1;wire dma_rx_ready=rx_enable && pc%5!=0,hrt_dma_ready=hrt_enable && uc%7!=0,ps_reply_ready=uc%3!=0;
 wire [63:0] rx_committed,rx_delivered,tx_committed,tx_delivered,hrt_routed,reply_routed;
 wire dma_clock=COMMON?udp_clk:ps_clk;
 ps_dma_bridge #(.IDLE_CYCLES(32),.COMMON_CLOCK(COMMON)) dut(.ps_clk(dma_clock),.*);
 integer rx_words=0,hwords=0,replies=0,rx_expected=0,h_expected=0,reply_expected=0,fd;
 reg [63:0] rx_value[0:255],h_value[0:127];reg [7:0] rx_mask[0:255];reg rx_end[0:255];
 integer rx_packet[0:255];reg released[0:31],tx_released[0:15];reg [31:0] reply_value[0:15];
 reg rx_held=0,h_held=0,p_held=0;reg [72:0] rx_hold;reg [64:0] h_hold;reg [31:0] p_hold;
 task check(input ok,input string why);if(ok!==1'b1)$fatal(1,"PSDMA unit%0d %s",ID,why);endtask
 always @(posedge udp_clk)begin
  uc<=uc+1;
  if(!dma_udp_faults && udp_resetn)begin
   if(h_held)check(hrt_dma_valid && {hrt_dma_last,hrt_dma_data}===h_hold,"held HRT changed");
   if(p_held)check(ps_reply_valid && ps_reply_data===p_hold,"held reply changed");
   h_held=hrt_dma_valid && !hrt_dma_ready;h_hold={hrt_dma_last,hrt_dma_data};p_held=ps_reply_valid && !ps_reply_ready;p_hold=ps_reply_data;
   if(hrt_dma_valid)check(hwords<h_expected && tx_released[hwords/12],"HRT before complete input or extra beat");
   if(hrt_dma_valid && hrt_dma_ready)begin check(hrt_dma_data===h_value[hwords] && hrt_dma_last==(hwords%12==11),"HRT scoreboard");hwords=hwords+1;end
   if(ps_reply_valid && ps_reply_ready)begin check(replies<reply_expected && ps_reply_data===reply_value[replies],"reply scoreboard");replies=replies+1;end
  end else begin h_held=0;p_held=0;end
 end
 always @(posedge dma_clock)begin
  pc<=pc+1;
  if(!dma_ps_faults && ps_resetn)begin
   if(rx_held)check(dma_rx_valid && {dma_rx_last,dma_rx_keep,dma_rx_data}===rx_hold,"held RX changed");
   rx_held=dma_rx_valid && !dma_rx_ready;rx_hold={dma_rx_last,dma_rx_keep,dma_rx_data};
   if(dma_rx_valid)check(rx_words<rx_expected && released[rx_packet[rx_words]],"RX offered before upstream LAST or extra beat");
   if(dma_rx_valid && dma_rx_ready)begin
    check(dma_rx_data===rx_value[rx_words] && dma_rx_keep===rx_mask[rx_words] && dma_rx_last===rx_end[rx_words],"RX byte KEEP LAST scoreboard");rx_words=rx_words+1;
   end
  end else rx_held=0;
 end
 task expect_rx(input integer n,input [63:0] seed,input integer packet_id);integer j,w;begin
  w=(n+7)/8;for(j=0;j<w;j=j+1)begin rx_value[rx_expected]=seed+j;rx_mask[rx_expected]=j==w-1 && n%8!=0?(1<<(n%8))-1:255;rx_end[rx_expected]=j==w-1;rx_packet[rx_expected]=packet_id;rx_expected=rx_expected+1;end
 end endtask
 task automatic receive(input integer control,input integer n,input [63:0] seed,input integer packet_id,input integer bad);integer j,w,t;reg [7:0] keep;begin
  w=(n+7)/8;
  for(j=0;j<w;j=j+1)begin
   keep=j==w-1 && n%8!=0?(1<<(n%8))-1:255;
   @(negedge udp_clk);
   if(control)begin e_data=seed+j;e_keep=keep;e_last=j==w-1;e_valid=1;end
   else begin ps_data=seed+j;ps_keep=bad==2?8'h05:keep;ps_last=bad==3?0:j==w-1;ps_valid=1;ps_user=bad==1;end
   t=0;do begin @(posedge udp_clk);t=t+1;check(t<2000,"RX input bound");end while(!(control?e_ready:ps_ready));
   if(j==w-1 && bad==0)released[packet_id]=1;
   @(negedge udp_clk);if(control)e_valid=0;else begin ps_valid=0;ps_user=0;end
  end
 end endtask
 task tx_word(input [63:0] value,input [7:0] keep,input last);integer t;begin
  @(negedge dma_clock);dma_tx_data=value;dma_tx_keep=keep;dma_tx_last=last;dma_tx_valid=1;t=0;
  do begin @(posedge dma_clock);t=t+1;check(t<2000,"TX input bound");end while(!dma_tx_ready);
  @(negedge dma_clock);dma_tx_valid=0;
 end endtask
 task hrt(input integer index);integer j;begin
  for(j=0;j<12;j=j+1)h_value[h_expected+j]=j==0?64'h0001000131545248:64'hb000+index*256+j;
  h_expected=h_expected+12;
  for(j=0;j<12;j=j+1)tx_word(j==0?64'h0001000131545248:64'hb000+index*256+j,255,j==11);
  tx_released[index]=1;
 end endtask
 task ascii_reply(input [31:0] value);begin reply_value[reply_expected]=value;reply_expected=reply_expected+1;tx_word({32'd0,value},15,1);end endtask
 task settle;integer t;begin
  t=0;while(rx_words<rx_expected || hwords<h_expected || replies<reply_expected)begin @(negedge dma_clock);t=t+1;check(t<3000,"output bound");end
  repeat(32)@(negedge dma_clock);check(dma_udp_faults==0 && dma_ps_faults==0,"unexpected lifetime fault");
 end endtask
 integer j,n,negative;
 initial begin
  for(j=0;j<32;j=j+1)released[j]=0;for(j=0;j<16;j=j+1)tx_released[j]=0;
  repeat(16)@(negedge dma_clock);ps_resetn=1;udp_resetn=1;repeat(16)@(negedge dma_clock);negative=0;
  case(SCENE)
   0:begin expect_rx(96,64'h1000,0);expect_rx(19,64'h2000,1);fork receive(1,96,64'h1000,0,0);receive(0,19,64'h2000,1,0);begin hrt(0);ascii_reply(32'hcafe0006);end join settle();end
   1:begin negative=1;for(j=0;j<11;j=j+1)tx_word(j==0?64'h0001000131545248:j,255,j==10);end
   2:begin negative=1;for(j=0;j<12;j=j+1)tx_word(j==0?64'h0001000131545248:j,255,0);end
   3:begin negative=1;for(j=0;j<12;j=j+1)tx_word(j,255,j==11);end
   4:begin negative=1;tx_word(1,5,1);end
   5:begin negative=1;tx_word(64'h0001000131545248,255,1);end
   6:begin ascii_reply(32'h31545248);settle();end
   7:begin negative=1;receive(0,8,1,0,1);end
   8:begin negative=1;receive(0,8,1,0,2);end
   9:begin negative=1;receive(0,128,1,0,3);end
   10:begin negative=1;receive(0,8,1,0,3);repeat(40)@(negedge udp_clk);end
   11:begin
    @(negedge dma_clock);ps_on=0;for(j=0;j<4;j=j+1)begin expect_rx(19,64'h3000+j*256,j);receive(0,19,64'h3000+j*256,j,0);end
    repeat(40)@(negedge udp_clk);check(rx_words==0 && rx_committed==4 && dma_udp_faults==0,"stopped PS queue");ps_on=1;settle();
   end
   12:begin @(negedge udp_clk);udp_on=0;hrt(0);ascii_reply(6);repeat(40)@(negedge dma_clock);check(hwords==0 && replies==0 && tx_committed==2 && dma_ps_faults==0,"stopped UDP queue");udp_on=1;settle();end
   13:begin negative=1;receive(0,8,1,0,3);@(negedge dma_clock);ps_on=0;#17;ps_resetn=0;#19;ps_resetn=1;repeat(20)@(negedge udp_clk);check(dma_udp_faults!=0,"stopped PS reset not exported");ps_on=1;end
   14:begin negative=1;tx_word(64'h0001000131545248,255,0);@(negedge udp_clk);udp_on=0;#17;udp_resetn=0;#19;udp_resetn=1;repeat(20)@(negedge dma_clock);check(dma_ps_faults!=0,"stopped UDP reset not exported");udp_on=1;end
   15:begin
    negative=1;expect_rx(96,64'h6000,0);rx_enable=0;receive(1,96,64'h6000,0,0);wait(dma_rx_valid);@(negedge dma_clock);rx_enable=1;wait(rx_words==1);@(negedge dma_clock);rx_enable=0;ps_resetn=0;#19;ps_resetn=1;
   end
   16:begin
    rx_enable=0;for(j=0;j<3;j=j+1)begin expect_rx(96,64'h7000+j*256,2*j);expect_rx(127,64'h8000+j*256,2*j+1);end
    fork begin for(integer q=0;q<3;q=q+1)receive(1,96,64'h7000+q*256,2*q,0);end
     begin for(integer q=0;q<3;q=q+1)receive(0,127,64'h8000+q*256,2*q+1,0);end
     begin repeat(200)@(negedge udp_clk);check(dma_udp_faults==0 && rx_words==0,"full FIFO backpressure aged as idle");rx_enable=1;end join settle();
   end
   17:begin hrt_enable=0;fork begin for(integer q=0;q<9;q=q+1)hrt(q);end begin repeat(250)@(negedge dma_clock);check(dma_ps_faults==0 && hwords==0,"TX full FIFO false timeout");hrt_enable=1;end join settle();end
   18:begin negative=1;receive(0,128,1,0,0);end
   19:begin negative=1;hrt(0);wait(hwords==4);@(negedge udp_clk);udp_resetn=0;#19;udp_resetn=1;end
  endcase
  repeat(40)@(negedge dma_clock);
  if(negative)begin
   check(dma_udp_faults!=0 || dma_ps_faults!=0,"missing fatal");
   check(!e_ready && !ps_ready && !dma_tx_ready && !dma_rx_valid && !hrt_dma_valid && !ps_reply_valid,"lifetime handoff remains open");
   check(rx_delivered==0 && hrt_routed==0 && reply_routed==0,"incomplete frame counted as complete");
   if(SCENE==15)check(rx_words==1 && rx_committed==1,"partial good RX not retained accurately");
   else if(SCENE==19)check(hwords==4 && tx_committed==1,"partial HRT before reset");
   else check(rx_words==0 && hwords==0 && replies==0,"bad frame leaked");
  end else check(rx_delivered==(SCENE==0?2:SCENE==11?4:SCENE==16?6:0) && hrt_routed==h_expected/12 && reply_routed==reply_expected,"complete counts");
  fd=$fopen($sformatf("PS_DMA_UNIT_%0d.json",ID),"w");
  $fdisplay(fd,"{\"case\":%0d,\"rx_words\":%0d,\"hrt_words\":%0d,\"replies\":%0d,\"rx_committed\":%0d,\"rx_delivered\":%0d,\"tx_committed\":%0d,\"tx_delivered\":%0d,\"hrt_routed\":%0d,\"reply_routed\":%0d,\"udp_faults\":%0d,\"ps_faults\":%0d}",ID,rx_words,hwords,replies,rx_committed,rx_delivered,tx_committed,tx_delivered,hrt_routed,reply_routed,dma_udp_faults,dma_ps_faults);$fclose(fd);
  done=1;udp_on=0;ps_on=0;
 end
endmodule
module ps_dma_bridge_units;
 wire [23:0] done;
 for(genvar k=0;k<24;k=k+1)ps_dma_bridge_agent #(.ID(k)) agent(done[k]);
 initial begin wait(&done);$display("RESULT PASS ps_dma_bridge_units");$finish;end
 initial begin #2000000;$fatal(1,"PS DMA units global bound");end
endmodule
