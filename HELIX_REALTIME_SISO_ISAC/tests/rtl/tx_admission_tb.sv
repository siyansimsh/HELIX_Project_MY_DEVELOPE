`timescale 1ns/1ps
module tx_admission_tb;
 reg clk=0,resetn=0,p3_busy=0,p3_permit=0;
 always #5 clk=~clk;
 reg [63:0] s_data=0;reg [7:0] s_keep=8'hff;
 reg s_valid=0,s_last=0,m_ready=0;
 wire s_ready,m_valid,m_last,frame_active,aborted;
 wire [63:0] m_data,admitted_frames;wire [7:0] m_keep;
 helix_p3_grid_admission dut(.*);
 integer accepted=0,fd;
 always @(posedge clk)if(m_valid&&m_ready)accepted<=accepted+1;
 task check(input bit ok,input string message);begin
  if(!ok)$fatal(1,"TX admission %s",message);
 end endtask
 task edge_wait;begin @(posedge clk);@(negedge clk);end endtask
 initial begin
  repeat(2)edge_wait();resetn=1;p3_permit=1;p3_busy=1;s_valid=1;s_data=64'h11;m_ready=1;
  repeat(4)begin edge_wait();check(!m_valid&&!s_ready&&accepted==0,"busy blocks first word");end
  p3_busy=0;m_ready=0;
  repeat(3)begin edge_wait();check(m_valid&&m_data==64'h11&&m_keep==8'hff&&!m_last,"first offer held under backpressure");end
  m_ready=1;edge_wait();check(frame_active&&accepted==1,"first accepted word owns frame");
  p3_busy=1;s_data=64'h22;m_ready=0;
  repeat(4)begin edge_wait();check(m_valid&&m_data==64'h22&&accepted==1,"own frame continues while P3 busy");end
  m_ready=1;edge_wait();check(accepted==2,"second word accepted");
  s_data=64'h33;s_last=1;s_keep=8'h33;edge_wait();
  check(accepted==3&&!frame_active&&admitted_frames==1,"LAST releases admission credit");
  s_data=64'h44;s_last=0;s_keep=8'hff;
  repeat(5)begin edge_wait();check(!m_valid&&!s_ready&&accepted==3,"next frame waits for previous DAC idle");end
  p3_busy=0;edge_wait();check(frame_active&&accepted==4,"idle admits next frame");
  p3_permit=0;edge_wait();check(aborted&&!m_valid&&!s_ready&&admitted_frames==1,"permit withdrawal aborts partial frame");
  p3_permit=1;repeat(3)begin edge_wait();check(aborted&&!m_valid&&!s_ready,"no warm restart after abort");end
  resetn=0;edge_wait();resetn=1;s_last=1;s_data=64'h55;edge_wait();
  check(!aborted&&!frame_active&&admitted_frames==1&&accepted==5,"explicit reset starts new lifetime");
  s_valid=0;fd=$fopen("TX_ADMISSION_FINAL.json","w");
  $fdisplay(fd,"{\"busy_first\":1,\"held_output\":1,\"own_frame_busy\":1,\"next_frame_wait\":1,\"permit_abort_no_warm_restart\":1,\"reset_lifetime\":1}");$fclose(fd);
  $display("RESULT PASS tx_admission_tb");$finish;
 end
 initial begin #10000;$fatal(1,"TX admission bounded timeout");end
endmodule
