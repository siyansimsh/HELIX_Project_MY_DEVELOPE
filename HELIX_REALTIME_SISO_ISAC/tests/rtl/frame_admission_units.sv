`timescale 1ns/1ps
module frame_admission_agent #(parameter ID=0)(output reg done=0);
 reg clk=0,clock_on=1,resetn=0,header_valid=0,s_valid=0,s_last=0,s_user=0,m_ready=0;
 reg [15:0] udp_length=0;reg [63:0] s_data=0;reg [7:0] s_keep=0;
 always #3.2 if(clock_on)clk=~clk;
 wire s_ready,m_valid,m_last,fatal,collecting;wire [63:0] m_data,admitted,completed,rejected;
 wire [7:0] m_keep;wire [15:0] m_length;wire [31:0] packet_errors,fatal_faults;wire [1:0] queued;
 axis_frame_admission #(.MAX_BYTES(32),.ALLOW_PARTIAL_LAST(ID==7 || ID==8?0:1),.FATAL_ON_REJECT(ID==7 || ID==8),.IDLE_CYCLES(16),.DRAIN_WORD_LIMIT(16)) dut(.*);
 reg [63:0] expected_data[0:63];reg [7:0] expected_keep[0:63];reg expected_last[0:63];
 integer expected_length[0:63],expected_frame[0:63];reg released[0:15];
 integer expected_words=0,outputs=0,frames=0,input_frame=0;reg input_good=0;
 reg held=0;reg [88:0] held_word;integer out;
 task check(input ok,input string why);if(ok!==1'b1)$fatal(1,"admission unit%0d: %s",ID,why);endtask
 always @(posedge clk)begin
  if(s_valid && s_ready && s_last && input_good)released[input_frame]=1;
  if(resetn && !fatal)begin
   if(held)check(m_valid && {m_length,m_last,m_keep,m_data}===held_word,"held output changed");
   held=m_valid && !m_ready;held_word={m_length,m_last,m_keep,m_data};
   if(m_valid)begin
    check(outputs<expected_words,"unexpected rejected or premature output");
    check(released[expected_frame[outputs]],"consumer offered before accepted input LAST");
    check(m_data===expected_data[outputs] && m_keep===expected_keep[outputs] && m_last===expected_last[outputs] && m_length===expected_length[outputs],"byte/KEEP/LAST/length scoreboard");
    if(m_ready)outputs=outputs+1;
   end
  end else held=0;
 end
 task header(input integer bytes);begin
  @(negedge clk);udp_length=bytes+8;header_valid=1;
  @(negedge clk);header_valid=0;
 end endtask
 task word(input [63:0] value,input [7:0] keep,input last,input user);integer n;begin
  @(negedge clk);s_data=value;s_keep=keep;s_last=last;s_user=user;s_valid=1;n=0;
  do begin @(posedge clk);n=n+1;check(n<1000,"input ready bound");end while(!s_ready);
  @(negedge clk);s_valid=0;s_last=0;s_user=0;
 end endtask
 task good(input integer bytes,input [63:0] seed);integer n,k,base;reg [7:0] keep;begin
  n=(bytes+7)/8;base=expected_words;input_good=1;input_frame=frames;released[frames]=0;
  for(k=0;k<n;k=k+1)begin
   keep=(k==n-1 && bytes%8!=0)?(1<<(bytes%8))-1:255;
   expected_data[base+k]=seed+k;expected_keep[base+k]=keep;expected_last[base+k]=k==n-1;
   expected_length[base+k]=bytes;expected_frame[base+k]=frames;
  end
  expected_words=expected_words+n;frames=frames+1;header(bytes);
  for(k=0;k<n;k=k+1)word(seed+k,expected_keep[base+k],k==n-1,0);
  input_good=0;
 end endtask
 task drain;integer n;begin
  m_ready=1;n=0;
  while(completed<frames)begin @(negedge clk);n=n+1;check(n<1000,"output complete bound");end
  repeat(4)@(negedge clk);
 end endtask
 integer k,expect_error,expect_fatal,expect_rejected;
 initial begin
  for(k=0;k<16;k=k+1)released[k]=0;
  repeat(8)@(negedge clk);resetn=1;repeat(4)@(negedge clk);
  expect_error=0;expect_fatal=0;expect_rejected=0;
  case(ID)
   0:begin good(19,64'h1000);drain();end
   1,2:begin
    header(24);word(1,255,0,0);word(2,255,0,ID==2);word(3,255,1,ID==1);
    expect_error=1;expect_rejected=1;good(9,64'h2000);drain();
   end
   3:begin header(10);word(1,255,0,0);word(2,8'h05,1,0);expect_error=2;expect_rejected=1;good(8,64'h3000);drain();end
   4:begin header(24);word(1,255,0,0);word(2,255,1,0);expect_error=4;expect_rejected=1;good(8,64'h4000);drain();end
   5:begin header(8);word(1,255,0,0);word(2,255,1,0);expect_error=4;expect_rejected=1;good(8,64'h5000);drain();end
   6:begin header(40);for(k=0;k<5;k=k+1)word(k,255,k==4,0);expect_error=8;expect_rejected=1;good(24,64'h6000);drain();end
   7:begin header(9);word(1,255,0,0);word(2,1,1,0);expect_error=16;expect_rejected=1;expect_fatal=16;end
   8:begin header(16);word(1,255,0,0);word(2,255,1,1);expect_error=1;expect_rejected=1;expect_fatal=1;end
   9:begin
    good(16,64'h9000);good(16,64'ha000);
    fork
     good(8,64'hb000);
     begin repeat(64)@(negedge clk);check(!fatal && admitted==2 && completed==0,"full-slot wait aged as source idle");m_ready=1;end
    join
    drain();
   end
   10:begin header(16);word(1,255,0,0);repeat(20)@(negedge clk);expect_fatal=64;end
   11:begin header(16);for(k=0;k<16;k=k+1)word(k,255,0,0);expect_fatal=512;end
   12:begin header(16);word(1,255,0,0);header(8);expect_fatal=32;end
   13:begin header(16);word(1,255,0,0);resetn=0;#19;resetn=1;expect_fatal=128;end
   14:begin
    good(16,64'hc000);wait(m_valid);@(negedge clk);m_ready=1;
    @(posedge clk);@(negedge clk);m_ready=0;resetn=0;#19;resetn=1;expect_fatal=128;
   end
   15:begin
    header(16);word(1,255,0,0);@(negedge clk);clock_on=0;#13;resetn=0;#19;resetn=1;#13;
    check(fatal && !m_valid && !s_ready,"warm reset lost with clock stopped");clock_on=1;expect_fatal=128;
   end
  endcase
  repeat(8)@(negedge clk);
  check(packet_errors==expect_error && fatal_faults==expect_fatal && rejected==expect_rejected,"diagnostic categories or terminated-drop count");
  if(expect_fatal==0)check(admitted==frames && completed==frames && outputs==expected_words && !fatal,"normal complete prefix");
  else begin
   check(fatal && !s_ready && !m_valid,"fatal handoff fence");
   check(completed==0 && admitted==(ID==14?1:0) && outputs==(ID==14?1:0),"partial/fatal counted as completed packet");
  end
  out=$fopen($sformatf("ADMISSION_UNIT_%0d.json",ID),"w");
  $fdisplay(out,"{\"case\":%0d,\"admitted\":%0d,\"completed\":%0d,\"rejected\":%0d,\"output_words\":%0d,\"packet_errors\":%0d,\"fatal_faults\":%0d}",ID,admitted,completed,rejected,outputs,packet_errors,fatal_faults);$fclose(out);
  done=1;clock_on=0;
 end
 initial begin #100000;if(!done)$fatal(1,"admission unit deadline%0d",ID);end
endmodule
module frame_admission_units;
 wire [15:0] done;
 for(genvar k=0;k<16;k=k+1)begin:agents frame_admission_agent #(.ID(k)) a(done[k]);end
 initial begin wait(&done);$display("RESULT PASS frame_admission_units");$finish;end
endmodule
