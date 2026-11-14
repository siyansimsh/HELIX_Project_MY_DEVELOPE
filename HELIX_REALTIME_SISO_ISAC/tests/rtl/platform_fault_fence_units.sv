`timescale 1ns/1ps
module platform_fault_fence_agent #(parameter ID=0)(output reg done=0);
 reg udp_clk=0,rf_clk=0,ps_clk=0,udp_on=1,rf_on=1,ps_on=1;
 always #3.2 if(udp_on)udp_clk=~udp_clk;
 always #2.0345 if(rf_on)rf_clk=~rf_clk;
 always #5 if(ps_on)ps_clk=~ps_clk;
 reg udp_resetn=0,mac_rx_resetn=0,cfg_rf_resetn=0;
 reg [31:0] udp_causes=0,rf_causes=0,ps_causes=0;
 reg [191:0] owner_enqueued={64'd13,64'd3,64'd4},owner_completed={64'd12,64'd2,64'd3};
 wire run_udp_resetn,run_rf_resetn,fault_irq_ps,snapshot_valid_ps,raw_lifetime_valid;
 wire [31:0] first_causes,raw_reset_faults;wire [447:0] snapshot_ps;
 platform_fault_fence dut(.*);
 reg irq_before_resume=0,snapshot_before_resume=0;reg [447:0] held;
 integer expected,out,first_rf_edge=0,rf_edges=0;
 always @(posedge rf_clk)begin rf_edges=rf_edges+1;#0.01;if(run_rf_resetn && first_rf_edge==0)first_rf_edge=rf_edges;end
 task check(input ok,input string why);if(ok!==1'b1)$fatal(1,"fault unit %0d: %s",ID,why);endtask
 initial begin
  if(ID==9)rf_on=0;
  repeat(12)@(negedge udp_clk);udp_resetn=1;mac_rx_resetn=1;cfg_rf_resetn=1;
  repeat(20)@(negedge udp_clk);check(run_udp_resetn && !fault_irq_ps && !snapshot_valid_ps,"cold UDP");
  if(ID==9)begin
   check(!run_rf_resetn && rf_edges==0,"unclocked RF must stay reset");
   rf_on=1;repeat(6)@(negedge rf_clk);check(first_rf_edge==2,"RF two-edge release");
  end
  check(run_rf_resetn,"cold RF");
  case(ID)
   0,9:begin udp_causes=8;expected=8;end
   1:begin rf_causes=512;expected=512;end
   2:begin ps_causes=2048;expected=2048;end
   3:begin udp_resetn=0;#19;udp_resetn=1;expected=1;end
   4:begin mac_rx_resetn=0;#19;mac_rx_resetn=1;expected=2;end
   5:begin cfg_rf_resetn=0;#19;cfg_rf_resetn=1;expected=4;end
   6:begin
    udp_on=0;#13;mac_rx_resetn=0;#19;mac_rx_resetn=1;#80;
    irq_before_resume=fault_irq_ps;snapshot_before_resume=snapshot_valid_ps;
    check(irq_before_resume && !snapshot_before_resume && !run_rf_resetn,"IRQ before stopped UDP snapshot");
    udp_on=1;expected=2;
   end
   7:begin
    @(negedge rf_clk);rf_on=0;cfg_rf_resetn=0;#19;cfg_rf_resetn=1;expected=4;
   end
   8:begin
    @(negedge ps_clk);ps_on=0;udp_causes=16;#120;
    check(!snapshot_valid_ps,"stopped PS cannot publish bank");ps_on=1;expected=16;
   end
  endcase
  wait(fault_irq_ps && snapshot_valid_ps);repeat(12)@(negedge udp_clk);
  check(!run_udp_resetn && !run_rf_resetn && (first_causes&expected)!=0,"sticky fence");
  check(snapshot_ps[191:0]==owner_completed && snapshot_ps[383:192]==owner_enqueued,"atomic prefix snapshot");
  check((snapshot_ps[447:416]&expected)!=0,"first category");held=snapshot_ps;
  owner_completed={192{1'b1}};owner_enqueued=0;udp_resetn=0;#19;udp_resetn=1;
  repeat(32)@(negedge udp_clk);
  check(snapshot_ps===held && !run_udp_resetn && !run_rf_resetn && fault_irq_ps,"no reset rearm or bank rewrite");
  out=$fopen($sformatf("FAULT_UNIT_%0d.json",ID),"w");
  $fdisplay(out,"{\"case\":%0d,\"first_causes\":%0d,\"expected\":%0d,\"irq_before_udp_resume\":%0d,\"snapshot_before_udp_resume\":%0d,\"first_rf_release_edge\":%0d}",ID,first_causes,expected,irq_before_resume,snapshot_before_resume,first_rf_edge);$fclose(out);
  done=1;udp_on=0;rf_on=0;ps_on=0;
 end
 initial begin #100000;if(!done)$fatal(1,"fault unit deadline %0d",ID);end
endmodule
module platform_fault_fence_units;
 wire [9:0] done;
 for(genvar k=0;k<10;k=k+1)begin:agents platform_fault_fence_agent #(.ID(k)) a(done[k]);end
 initial begin wait(&done);$display("RESULT PASS platform_fault_fence_units");$finish;end
endmodule
