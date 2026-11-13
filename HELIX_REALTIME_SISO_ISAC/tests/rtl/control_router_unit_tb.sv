`timescale 1ns/1ps
module router_unit_agent #(parameter integer MODE=0)(output reg done);
 initial done=0;
 `include "ROUTER_UNIT_FIXTURE.vh"
 reg clk=0,resetn=0,control_cancel=0,s_valid=0,c_allow=1,l_allow=1,pattern=0;
 always #5 if(!done)clk=~clk;
 reg [73:0] input_word=0;
 wire [63:0] s_data=input_word[63:0];wire [7:0] s_keep=input_word[71:64];
 wire s_last=input_word[72],s_user=input_word[73];wire s_ready;
 wire [63:0] l_data,c_data;wire [7:0] l_keep,c_keep;wire l_valid,l_last,l_user,c_valid,c_last,c_user;
 wire control_fault,ingress_fault,counter_exhausted;wire [1:0] queued;
 wire [63:0] control_enqueued,control_completed,control_dropped,legacy_completed;
 integer cycle=0;wire l_ready=l_allow && (!pattern || cycle%5!=0),c_ready=c_allow && (!pattern || cycle%4!=0);
 control_frame_router #(.IDLE_CYCLES(64)) dut(.*);
 integer input_file,legacy_file,control_file,both=0,full_pop=0;
 reg hs=0,hl=0,hc=0;reg [73:0] ss,ll,cc;
 always @(posedge clk)begin
  cycle=cycle+1;
  if(resetn && !done)begin
   if($isunknown({s_ready,l_valid,c_valid,control_fault,ingress_fault,queued}))$fatal(1,"router unknown %0d",MODE);
   if(queued>2 || counter_exhausted)$fatal(1,"router bounds/counter %0d",MODE);
   if(hs && (!s_valid || input_word!==ss))$fatal(1,"source withdrew held beat");
   if(hl && (!l_valid || {l_user,l_last,l_keep,l_data}!==ll))$fatal(1,"legacy withdrew held beat %0d",MODE);
   if(hc && (!c_valid || {c_user,c_last,c_keep,c_data}!==cc))$fatal(1,"control withdrew held beat %0d",MODE);
   hs=s_valid&&!s_ready;ss=input_word;
   hl=l_valid&&!l_ready;ll={l_user,l_last,l_keep,l_data};
   hc=c_valid&&!c_ready;cc={c_user,c_last,c_keep,c_data};
   if(s_valid&&s_ready)$fdisplay(input_file,"%019h",input_word);
   if(l_valid&&l_ready)$fdisplay(legacy_file,"%019h",{l_user,l_last,l_keep,l_data});
   if(c_valid&&c_ready)$fdisplay(control_file,"%019h",{c_user,c_last,c_keep,c_data});
   if(dut.state==4 && dut.cursor==5 && dut.prefix_last && c_valid&&c_ready&&c_last)both=both+1;
   if(dut.state==1 && queued==2 && c_valid&&c_ready&&c_last)full_pop=full_pop+1;
  end
 end
 reg [73:0] stimulus[0:2047];
 task send_frame(input integer id,input bit no_last=0,input bit holes=0);integer i,n;begin
  $readmemh($sformatf("UNIT_FRAME_%0d.hex",id),stimulus,0,unit_words(id)-1);
  for(i=0;i<unit_words(id);i=i+1)begin
   @(negedge clk);input_word=stimulus[i];if(no_last)input_word[72]=0;s_valid=1;n=0;
   do begin @(posedge clk);n=n+1;if(n>10000)$fatal(1,"unit input timeout mode%0d",MODE);end while(!s_ready);
   @(negedge clk);s_valid=0;if(holes)repeat(i%3)@(negedge clk);
  end
 end endtask
 task head_last;begin
  wait(c_valid);@(negedge clk);c_allow=1;wait(dut.read_index==5);@(negedge clk);c_allow=0;
 end endtask
 task expect_counts(input integer enq,comp,drop,legacy,q,input bit cf,inf);begin
  repeat(128)@(negedge clk);
  if(control_enqueued!=enq || control_completed!=comp || control_dropped!=drop || legacy_completed!=legacy ||
     queued!=q || control_fault!=cf || ingress_fault!=inf)$fatal(1,"unit%0d counters enq%0d comp%0d drop%0d legacy%0d q%0d cf%b if%b",MODE,control_enqueued,control_completed,control_dropped,legacy_completed,queued,control_fault,ingress_fault);
 end endtask
 integer out;
 initial begin
  input_file=$fopen($sformatf("UNIT_IN_%0d.hex",MODE),"w");legacy_file=$fopen($sformatf("UNIT_LEGACY_%0d.hex",MODE),"w");control_file=$fopen($sformatf("UNIT_CONTROL_%0d.hex",MODE),"w");
  repeat(8)@(negedge clk);resetn=1;
  case(MODE)
   0:begin
    pattern=1;send_frame(0,0,1);send_frame(4);send_frame(1);send_frame(5);send_frame(6);send_frame(7);send_frame(8);send_frame(10,0,1);
    expect_counts(2,2,0,6,0,0,0);
   end
   1:begin
    c_allow=0;send_frame(0);send_frame(1);send_frame(2);send_frame(6);send_frame(4);
    if(!c_valid || !control_fault || queued!=2)$fatal(1,"full queue changed active head");
    @(negedge clk);c_allow=1;repeat(64)@(negedge clk);send_frame(3);expect_counts(2,1,2,2,1,1,0);
   end
   2:begin send_frame(9);send_frame(4);send_frame(0);expect_counts(0,0,2,1,0,1,0);end
   3:begin send_frame(0,1);expect_counts(0,0,0,0,0,1,1);if(s_ready)$fatal(1,"missing LAST rearmed");end
   4:begin send_frame(10,1);expect_counts(0,0,0,0,0,1,1);end
   5:begin
    c_allow=0;send_frame(0);wait(c_valid);@(negedge clk);control_cancel=1;@(negedge clk);control_cancel=0;
    repeat(80)@(negedge clk);send_frame(10);c_allow=1;repeat(64)@(negedge clk);send_frame(1);expect_counts(1,1,1,1,0,1,0);
   end
   6:begin
    c_allow=0;send_frame(0);head_last();send_frame(1);send_frame(2);send_frame(4);c_allow=1;expect_counts(2,1,1,1,1,1,0);
   end
   7:begin
    l_allow=0;
    fork send_frame(10);begin wait(l_valid);repeat(160)@(negedge clk);if(ingress_fault)$fatal(1,"backpressure aged watchdog");l_allow=1;end join
    expect_counts(0,0,0,1,0,0,0);
   end
   8:begin send_frame(12,1);expect_counts(0,0,0,0,0,1,1);end
   9:begin
    c_allow=0;send_frame(11);head_last();
    fork send_frame(13);begin wait(dut.state==4 && dut.cursor==5);@(negedge clk);c_allow=1;end join
    expect_counts(2,2,0,0,0,0,0);if(both!=1)$fatal(1,"missing simultaneous push/pop");
   end
   10:begin
    c_allow=0;send_frame(11);send_frame(13);head_last();
    fork send_frame(14);begin wait(dut.state==1);@(negedge clk);c_allow=1;end join
    expect_counts(3,3,0,0,0,0,0);if(full_pop!=1)$fatal(1,"full queue pop did not admit reservation");
   end
   default:$fatal(1,"unknown unit mode");
  endcase
  out=$fopen($sformatf("UNIT_COUNTS_%0d.json",MODE),"w");
  $fdisplay(out,"{\"mode\":%0d,\"enqueued\":%0d,\"completed\":%0d,\"dropped\":%0d,\"legacy\":%0d,\"queued\":%0d,\"control_fault\":%0d,\"ingress_fault\":%0d,\"push_pop\":%0d,\"full_pop\":%0d}",MODE,control_enqueued,control_completed,control_dropped,legacy_completed,queued,control_fault,ingress_fault,both,full_pop);
  $fclose(out);$fclose(input_file);$fclose(legacy_file);$fclose(control_file);done=1;
 end
 initial begin #2000000;if(!done)$fatal(1,"router unit wall model bound mode%0d",MODE);end
endmodule
