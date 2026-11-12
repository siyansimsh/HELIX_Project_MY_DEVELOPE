`timescale 1ns/1ps
module sequence_port_tb;
 reg rf_clk=0,axi_clk=0,rf_running=1;
 always #2.71 if(rf_running)rf_clk=~rf_clk;
 initial begin #0.83;forever #5.17 axi_clk=~axi_clk;end
 reg [1023:0] state_words=0;always @(posedge rf_clk)state_words<=state_words+1024'd1;
 reg [3:0] latch_valid=0,release_valid=0;
 reg [3:0][63:0] latch_cookie=0,release_cookie=0;
 wire [3:0] latch_ready,bank_valid,command_fault;
 wire [3:0][1023:0] bank_words;
 reg [1023:0] held;reg done=0;
 genvar g;generate for(g=0;g<4;g=g+1)begin:ports
  isac_snapshot_port dut(.rf_clk(rf_clk),.axi_clk(axi_clk),.state_words(state_words),
   .latch_valid(latch_valid[g]),.release_valid(release_valid[g]),.latch_cookie(latch_cookie[g]),.release_cookie(release_cookie[g]),
   .latch_ready(latch_ready[g]),.bank_valid(bank_valid[g]),.command_fault(command_fault[g]),.bank_words(bank_words[g]));
 end endgenerate
 task request(input integer i,input [63:0] cookie);begin
  wait(latch_ready[i]);@(negedge axi_clk);latch_cookie[i]=cookie;latch_valid[i]=1;@(negedge axi_clk);latch_valid[i]=0;
 end endtask
 task response(input integer i);integer j;begin
  j=0;while(!bank_valid[i])begin @(negedge axi_clk);j=j+1;if(j>1000)$fatal(1,"response missing");end
 end endtask
 task release_bank(input integer i,input [63:0] cookie);begin
  @(negedge axi_clk);release_cookie[i]=cookie;release_valid[i]=1;@(negedge axi_clk);release_valid[i]=0;
 end endtask
 integer k;
 initial begin
  #0.1;
  if(bank_valid!==4'b0000 || command_fault!==4'b0000 || bank_words!==4096'd0)$fatal(1,"snapshot port cold state unknown");
  $display("PASS cold_bank_and_command_state_known");
  request(0,1);response(0);held=bank_words[0];repeat(30)@(negedge axi_clk);
  if(bank_words[0]!==held)$fatal(1,"unreleased bank changed");
  release_bank(0,2);if(!command_fault[0] || !bank_valid[0] || bank_words[0]!==held)$fatal(1,"wrong-cookie release discarded bank");
  $display("PASS wrong_release_cookie_preserves_frozen_bank");
  request(1,10);response(1);held=bank_words[1];
  @(negedge axi_clk);latch_cookie[1]=11;latch_valid[1]=1;@(negedge axi_clk);latch_valid[1]=0;
  if(!command_fault[1] || bank_words[1]!==held)$fatal(1,"busy request overwrote bank");
  $display("PASS busy_latch_fault_preserves_bank");
  @(negedge rf_clk);rf_running=0;request(2,64'h100000001);repeat(100)@(negedge axi_clk);
  if(bank_valid[2] || command_fault[2])$fatal(1,"stopped RF clock invented response");
  rf_running=1;response(2);
  if(bank_words[2][8*32+:64]!=64'h100000001)$fatal(1,"clock resume lost original cookie");
  release_bank(2,64'h100000001);wait(latch_ready[2]);request(2,64'h100000001);
  repeat(5)@(negedge axi_clk);
  if(!command_fault[2] || bank_valid[2])$fatal(1,"replayed cookie accepted");
  $display("PASS stopped_clock_waits_and_resumes_same_request");
  $display("PASS replayed_request_cookie_rejected");
  request(3,0);repeat(5)@(negedge axi_clk);
  if(!command_fault[3] || bank_valid[3])$fatal(1,"zero cookie accepted");
  $display("PASS zero_cookie_rejected");
  done=1;$display("RESULT PASS sequence_port_tb");$finish;
 end
 initial begin #200000;$fatal(1,"port test deadline");end
endmodule
