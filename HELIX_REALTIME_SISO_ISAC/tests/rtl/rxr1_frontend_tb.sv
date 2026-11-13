`timescale 1ns/1ps
// Protocol-only checks use a local abstract port, separate from full RXS1 bridge.
module rxr1_frontend_case #(parameter CASE=0)(output reg done,failed);
 initial begin done=0;failed=0;end
 reg axi_clk=0,clock_on=1;always #5 if(clock_on)axi_clk=~axi_clk;
 reg axi_resetn=0,command_ready=1,bank_valid=0,command_fault=0;reg [1023:0] bank_words=0;
 wire command_valid,cancel_valid,release_valid;wire [7:0] command_op;
 wire [63:0] command_cookie,command_nonce,ticket_cookie,release_cookie;
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;
 wire [1:0] s_bresp,s_rresp;
 rxs1_register_frontend dut(.*);isq_register_bfm bus(.*);
 integer commands=0,cancels=0;reg [31:0] data;reg [1:0] resp;
 always @(posedge axi_clk)begin
  if(command_valid)begin
   commands=commands+1;bank_words[8*32+:64]<=command_cookie;bank_valid<=1;command_ready<=0;
  end
  if(release_valid)begin bank_valid<=0;command_ready<=1;end
  if(cancel_valid)cancels=cancels+1;
 end
 task check(input ok,input string reason);begin if(!ok)begin failed=1;$fatal(1,"case %0d: %s",CASE,reason);end end endtask
 task write(input [11:0] a,input [31:0] d,input [1:0] expected=0,input [3:0] strobe=15,input integer mode=0,stalls=0);
  begin bus.write_reg(a,d,strobe,mode,stalls,resp);check(resp==expected,"write response");end
 endtask
 task read(input [11:0] a,input [1:0] expected=0,input integer stalls=0);
  begin bus.read_reg(a,stalls,data,resp);check(resp==expected,"read response");end
 endtask
 task stage(input [63:0] cookie,input [63:0] ticket=0);
  begin write('h10,cookie[31:0],0,15,1,3);write('h14,cookie[63:32],0,15,2,2);
   write('h18,32'h9abcdef0);write('h1c,32'h12345678);write('h20,ticket[31:0]);write('h24,ticket[63:32]);end
 endtask
 initial begin
  repeat(5)@(negedge axi_clk);axi_resetn=1;repeat(3)@(negedge axi_clk);
  case(CASE)
   0:begin
    read(0,0,4);check(data==32'h31525852,"map id");stage(64'hffffffff);write('h28,1,0,15,1,7);
    check(commands==1,"command executed once under B stall");read('h100+8*4,0,7);check(data==32'hffffffff,"frozen cookie low");
    write('h10,32'hffffffff);write('h14,0);write('h28,5);check(!bank_valid,"matching release");
    stage(64'h100000000,64'hffffffff);write('h28,2);check(commands==2,"cookie carry");
    $display("PASS axi_channels_stalls_cookie_carry");
   end
   1:begin write('h28,1,2);check(commands==0 && cancel_valid,"partial stage cancels");$display("PASS incomplete_staging_fail_closed");end
   2:begin write('h28,1,0,0);read('h2c);check(data==0 && commands==0 && !cancel_valid,"zero strobe no-op");write('h10,1,2,1);check(cancel_valid,"partial strobe");$display("PASS zero_and_partial_strobes");end
   3:begin read('h100,2);check(cancel_valid,"unheld bank read");$display("PASS unheld_bank_read_cancels");end
   4:begin stage(1);write('h28,1);write('h10,2);write('h14,0);write('h28,5,2);check(bank_valid && cancel_valid,"wrong release retains bank");$display("PASS wrong_release_preserves_bank");end
   5:begin
    write('h28,6);read('h50);check(data==1,"info generation");read('h68);check(data==1,"cold bus epoch");
    write('h10,1);write('h14,0);write('h28,7);read('h8);check(data==65,"info release");
    write('h28,6);read('h50);check(data==2,"next info generation");$display("PASS frozen_info_and_matching_release");
   end
   6:begin
    stage(1);write('h28,1);write('h30,1);check(bank_valid && cancel_valid,"cancel bypasses busy");read('h100+8*4);check(data==1,"cancel leaves frozen bank");
    $display("PASS busy_cancel_preserves_evidence");
   end
   7:begin
    @(negedge axi_clk);clock_on=0;#1 axi_resetn=0;#2 axi_resetn=1;#2 clock_on=1;
    repeat(5)@(negedge axi_clk);read('hc);check((data&64)!=0 && cancel_valid,"stopped-clock reset retained");
    $display("PASS stopped_clock_short_axi_reset");
   end
   8:begin write('h11,1,2);check(cancel_valid,"unaligned");$display("PASS unaligned_access_cancels");end
   9:begin
    stage(1,1);fork
     write('h28,2,2);
     begin wait(dut.fire);bus.read_reg('hfff,0,data,resp);check(resp==2,"bad read same issue window");end
    join
    check(commands==0 && cancel_valid,"invalid concurrent read blocks START");$display("PASS concurrent_read_fault_blocks_start");
   end
  endcase
  done=1;
 end
endmodule
module rxr1_frontend_tb;
 wire [9:0] completed,failures;
 for(genvar i=0;i<10;i=i+1)begin:cases rxr1_frontend_case #(.CASE(i)) c(completed[i],failures[i]);end
 wire done=&completed;wire failed=|failures;
 initial begin wait(done);$display("RESULT PASS rxr1_frontend_tb");$finish;end
endmodule
