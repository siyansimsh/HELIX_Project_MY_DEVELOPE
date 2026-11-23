`timescale 1ns/1ps
module mac_rx_status_case #(parameter ID=1)(output reg done,failed);
 reg clk=0,clock_on=1,resetn=0,valid_lifetime=0;
 always #5 if(clock_on)clk=~clk;
 reg bad_frame=0,bad_fcs=0,overflow=0,fifo_bad=0,fifo_good=0;
 wire [63:0] bad_frame_count,bad_fcs_count,overflow_count,fifo_bad_count,good_count;
 wire [31:0] faults;wire source_fault;
 integer checks=0,file;reg [31:0] expected=0;
 mac_rx_status_guard dut(.*);
 initial begin done=0;failed=0;end
 task check(input ok,input string why);begin
  checks=checks+1;if(ok!==1'b1)begin failed=1;$fatal(1,"MAC RX status case=%0d: %s",ID,why);end
 end endtask
 task startup;begin
  repeat(2)@(negedge clk);resetn=1;valid_lifetime=1;
  repeat(3)@(posedge clk);#1;
  check(dut.armed && !source_fault && faults==0,"cold startup");
 end endtask
 task step(input [4:0] events,input [31:0] error);begin
  @(negedge clk);{fifo_good,fifo_bad,overflow,bad_fcs,bad_frame}=events;
  #1;check(source_fault===(error!=0),"same-edge source fault predicate");
  @(posedge clk);#1;check(faults==error,"exact sticky error mask");
 end endtask
 initial begin
  if(ID==1)begin
   @(negedge clk);resetn=1;{fifo_good,fifo_bad,overflow,bad_fcs,bad_frame}=31;
   repeat(3)@(posedge clk);#1;
   check(!dut.armed && !source_fault && faults==0 && good_count==0 && bad_frame_count==0,"invalid cold lifetime ignored");
   @(negedge clk);{fifo_good,fifo_bad,overflow,bad_fcs,bad_frame}=0;valid_lifetime=1;
   repeat(3)@(posedge clk);#1;check(dut.armed && !source_fault,"cold lifetime may arm once");
  end else begin
   startup();
   case(ID)
    2:begin
     step(16,0);step(0,0);step(16,0);step(0,0);
     check(good_count==2 && bad_frame_count==0 && bad_fcs_count==0 && overflow_count==0 && fifo_bad_count==0,"healthy good event count");
    end
    3:begin
     expected=11;step(11,expected);step(0,expected);
     check(bad_frame_count==1 && bad_fcs_count==1 && fifo_bad_count==1 && good_count==0,"coincident error ports counted separately");
    end
    4:begin expected=4;step(4,expected);step(0,expected);check(overflow_count==1,"overflow event");end
    5:begin
     @(negedge clk);dut.good_count=64'hffffffffffffffff;
     expected=16;step(16,expected);step(0,expected);check(good_count==64'hffffffffffffffff,"good event counter never wraps");
    end
    6:begin
     step(16,0);step(0,0);
     @(negedge clk);clock_on=0;#1;resetn=0;#1;
     check(source_fault && faults==0,"reset assertion retained with clock stopped before latch");
     #20;resetn=1;#1;check(source_fault,"reset pulse cannot auto-clear before clock resumes");
     clock_on=1;repeat(2)@(posedge clk);#1;expected=32;
     check(faults==expected && good_count==1 && dut.armed,"runtime reset preserves valid prefix and sticky failure");
     step(16,expected);check(good_count==1,"no adoption after runtime reset");
    end
    7:begin
     step(16,0);step(0,0);@(negedge clk);valid_lifetime=0;
     #1;check(source_fault,"lifetime loss same-edge");
     @(posedge clk);#1;expected=64;check(faults==expected,"lifetime fault mask");
     @(negedge clk);{fifo_good,fifo_bad,overflow,bad_fcs,bad_frame}=31;
     @(posedge clk);#1;check(good_count==1 && bad_frame_count==0,"invalid lifetime does not manufacture MAC event counts");
     @(negedge clk);{fifo_good,fifo_bad,overflow,bad_fcs,bad_frame}=0;valid_lifetime=1;
     @(posedge clk);#1;check(faults==expected && source_fault,"lifetime cannot silently recover");
     step(31,expected);check(good_count==1 && bad_frame_count==0,"poisoned lifetime never re-labels later events");
    end
    8:begin expected=4;step(20,expected);step(0,expected);check(good_count==1 && overflow_count==1,"different event classes may coincide");end
    9:begin
     @(negedge clk);dut.bad_frame_count=64'hffffffffffffffff;
     expected=17;step(1,expected);step(0,expected);check(bad_frame_count==64'hffffffffffffffff,"bad event counter never wraps");
    end
    default:$fatal(1,"unexpected case");
   endcase
  end
  check(faults==expected && source_fault===(expected!=0),"final predicate");
  file=$fopen($sformatf("MAC_STATUS_%0d.json",ID),"w");
  $fdisplay(file,"{\"case\":%0d,\"checks\":%0d,\"faults\":%0d,\"bad_frame\":%0d,\"bad_fcs\":%0d,\"overflow\":%0d,\"fifo_bad\":%0d,\"good\":%0d}",ID,checks,faults,bad_frame_count,bad_fcs_count,overflow_count,fifo_bad_count,good_count);
  $fclose(file);done=1;$display("PASS mac_rx_status_case_%0d",ID);
 end
endmodule

module mac_rx_status_guard_tb;
 wire [8:0] complete,failures;wire done=&complete;wire failed=|failures;
 genvar id;generate for(id=1;id<=9;id=id+1)begin:cases
  mac_rx_status_case #(.ID(id)) test(complete[id-1],failures[id-1]);
 end endgenerate
 initial begin wait(done);$display("RESULT PASS mac_rx_status_guard_tb");$finish;end
 initial begin #10000;$fatal(1,"MAC status unit deadline");end
endmodule
