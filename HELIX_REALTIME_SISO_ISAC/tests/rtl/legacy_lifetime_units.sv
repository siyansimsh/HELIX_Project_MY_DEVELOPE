`timescale 1ns/1ps
module legacy_lifetime_unit #(parameter integer ID=0)(output reg done);
 initial done=0;
 reg clk=0,clock_on=1,udp_resetn=0,rx_resetn=0,rf_resetn=0;
 always #3.2 if(clock_on)clk=~clk;
 wire armed,fatal,valid;wire [31:0] faults;
 legacy_reset_lifetime dut(.*);
 integer first_flags,expected,out;reg saw_valid=0;
 always @(posedge clk)if(valid)saw_valid=1;
 task automatic domain_level(input integer domain,input reg level);begin
  case(domain)0:udp_resetn=level;1:rx_resetn=level;2:rf_resetn=level;endcase
 end endtask
 initial begin
  repeat(8)@(negedge clk);
  case(ID%3)
   0:begin rf_resetn=1;repeat(3)@(negedge clk);rx_resetn=1;repeat(3)@(negedge clk);udp_resetn=1;end
   1:begin udp_resetn=1;repeat(3)@(negedge clk);rf_resetn=1;repeat(3)@(negedge clk);rx_resetn=1;end
   2:begin udp_resetn=1;repeat(3)@(negedge clk);rx_resetn=1;repeat(3)@(negedge clk);rf_resetn=1;end
  endcase
  repeat(8)@(negedge clk);
  if(!armed || !valid || fatal || faults || !saw_valid)$fatal(1,"lifetime cold arm id%0d",ID);
  if(ID==6)begin
   rx_resetn=0;rf_resetn=0;#12;rx_resetn=1;rf_resetn=1;expected=6;
  end else begin
   expected=1<<(ID%3);
   if(ID>=3)begin
    clock_on=0;#10;domain_level(ID%3,0);#12;domain_level(ID%3,1);#5;
    if(!fatal || faults!=expected || valid)$fatal(1,"reset pulse lost with clock stopped id%0d",ID);
    clock_on=1;
   end else begin domain_level(ID%3,0);repeat(3)@(negedge clk);domain_level(ID%3,1);end
  end
  repeat(8)@(negedge clk);first_flags=faults;
  if(first_flags!=expected || !fatal || valid || !armed)$fatal(1,"lifetime fault not retained id%0d",ID);
  udp_resetn=0;repeat(3)@(negedge clk);udp_resetn=1;repeat(16)@(negedge clk);
  if(faults!=(expected|1) || !fatal || valid || !armed)$fatal(1,"software reset rearmed lifetime id%0d",ID);
  out=$fopen($sformatf("LIFETIME_UNIT_%0d.json",ID),"w");
  $fdisplay(out,"{\"case\":%0d,\"first_flags\":%0d,\"final_flags\":%0d,\"cold_valid\":%0d,\"clock_stopped_probe\":%0d,\"final_valid\":%0d}",ID,first_flags,faults,saw_valid,ID>=3&&ID<=5,valid);$fclose(out);
  done=1;clock_on=0;
 end
 initial begin repeat(2000)@(posedge clk);if(!done)$fatal(1,"lifetime unit deadline id%0d",ID);end
endmodule
