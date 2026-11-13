`timescale 1ns/1fs
module rxs1_fault_case #(parameter ID=1)(output reg done,output wire failed);
 rxs1_fixture #(.ID(ID)) f();reg [1023:0] frozen;
 assign failed=f.failed;
 localparam [63:0] LIMIT=64'hffffffffffffffff/64'd12;
 reg expect_command_fault=0,expect_fault_bank=0;
 initial begin
  done=0;f.boot();
  case(ID)
   1:begin f.issue(2,1,77);expect_command_fault=1;end
   2:begin f.issue(1,1,0,f.NONCE+1'b1);expect_command_fault=1;end
   3:begin f.issue(1,1,0);f.await_bank(1);frozen=f.bank_words;f.release_bank(2);expect_command_fault=1;end
   4:begin f.issue(1,1,0);f.await_bank(1);f.release_bank(1);f.issue(4,1,0);expect_command_fault=1;end
   5:begin f.issue(1,1,0);f.await_bank(1);f.release_bank(1);f.issue(2,2,99);expect_command_fault=1;end
   6:begin
    f.issue(1,1,0);f.await_bank(1);f.release_bank(1);
    @(negedge f.rf_clk);f.rf_resetn=0;repeat(16)@(negedge f.rf_clk);f.rf_resetn=1;repeat(16)@(negedge f.rf_clk);
    f.issue(2,2,1);f.await_bank(2);expect_fault_bank=1;
   end
   7:begin
    @(negedge f.rf_clk);f.rf_clock_enabled=0;f.issue(1,1,0);repeat(100)@(negedge f.ctrl_clk);
    if(f.bank_valid || f.capture_running || f.command_ready)f.abort($sformatf("RF stopped clock invented completion"));
    f.rf_clock_enabled=1;f.await_bank(1);f.dump("WAIT_RF_7.hex");f.release_bank(1);
   end
   8:begin
    @(negedge f.udp_clk);f.udp_clock_enabled=0;f.issue(1,1,0);repeat(100)@(negedge f.ctrl_clk);
    if(f.bank_valid || f.capture_running || f.command_ready)f.abort($sformatf("UDP stopped clock invented completion"));
    f.udp_clock_enabled=1;f.await_bank(1);f.dump("WAIT_UDP_8.hex");f.release_bank(1);
   end
   9:begin
    f.issue(1,1,0);f.await_bank(1);f.release_bank(1);f.issue(2,2,1);f.await_bank(2);f.release_bank(2);
    f.token(64'h10,1,0);f.source_faults=1;f.token(64'h20,0,1);f.issue(4,3,0);f.await_bank(3);expect_fault_bank=1;
   end
   10:begin
    f.issue(1,1,0);f.await_bank(1);f.release_bank(1);
    @(negedge f.udp_clk);f.udp_resetn=0;repeat(8)@(negedge f.udp_clk);f.udp_resetn=1;repeat(30)@(negedge f.rf_clk);
    f.issue(2,2,1);f.await_bank(2);expect_fault_bank=1;
   end
   11:begin
    f.issue(1,1,0);f.await_bank(1);f.release_bank(1);f.issue(3,2,0);f.await_bank(2);f.dump("CANCEL_STOP_11.hex");f.release_bank(2);
    f.issue(2,3,1);expect_command_fault=1;
   end
   12:begin
    f.issue(1,64'hffffffff,0);f.await_bank(64'hffffffff);f.dump("CARRY_PREPARE_12.hex");f.release_bank(64'hffffffff);
    f.issue(2,64'h100000000,64'hffffffff);f.await_bank(64'h100000000);f.dump("CARRY_START_12.hex");f.release_bank(64'h100000000);
    f.issue(3,64'h100000001,0);f.await_bank(64'h100000001);f.dump("CARRY_STOP_12.hex");f.release_bank(64'h100000001);
   end
   13:begin
    // Constructed counter boundary, not a measured lifetime or packet count.
    f.dut.fence.observed_starts=LIMIT;f.dut.fence.observed_sent=LIMIT;
    f.dut.transport.s_committed=LIMIT*64'd12;f.dut.transport.m_delivered=LIMIT*64'd12;f.egress_completed=LIMIT*64'd12;
    f.issue(1,1,0);f.await_bank(1);expect_fault_bank=1;
   end
   14:begin
    f.issue(1,1,0);f.await_bank(1);f.release_bank(1);
    @(negedge f.rf_clk);f.rf_clock_enabled=0;#1;f.rf_resetn=0;#1;f.rf_resetn=1;
    f.issue(2,2,1);repeat(30)@(negedge f.ctrl_clk);f.rf_clock_enabled=1;f.await_bank(2);
    if(f.bank_words[6*32+:64]!=1)f.abort($sformatf("constructed stopped-clock reset unexpectedly sampled by old epoch counter"));expect_fault_bank=1;
   end
   15:begin
    f.issue(1,1,0);f.await_bank(1);frozen=f.bank_words;
    @(negedge f.ctrl_clk);f.command_op=4;f.command_cookie=2;f.command_valid=1;
    @(negedge f.ctrl_clk);f.command_valid=0;expect_command_fault=1;
   end
   16:begin f.egress_completed=1;f.issue(1,1,0);f.await_bank(1);expect_fault_bank=1;end
   17:begin
    f.issue(1,1,0);f.await_bank(1);f.release_bank(1);
    @(negedge f.rf_clk);f.rf_clock_enabled=0;f.issue(2,2,1);repeat(100)@(negedge f.ctrl_clk);
    if(f.bank_valid || f.capture_running)f.abort("stopped RF clock invented START completion");
    @(negedge f.ctrl_clk);f.cancel_valid=1;@(negedge f.ctrl_clk);f.cancel_valid=0;
    repeat(20)@(negedge f.ctrl_clk);f.rf_clock_enabled=1;repeat(200)@(negedge f.ctrl_clk);
    if(f.ever_running || f.capture_running || f.command_ready)f.abort("cancelled START opened admission after clock resumed");
    expect_command_fault=1;
   end
  endcase
  repeat(100)@(negedge f.ctrl_clk);
  if(expect_command_fault && !f.command_fault)f.abort($sformatf("missing control fault ID=%0d",ID));
  if(expect_fault_bank && (!f.bank_valid || !f.bank_words[3*32+6] || f.capture_running))f.abort($sformatf("fault bank incorrectly healthy ID=%0d",ID));
  if(!expect_command_fault && f.command_fault)f.abort($sformatf("unexpected control fault ID=%0d",ID));
  if((ID==3 || ID==15) && f.bank_words!==frozen)f.abort($sformatf("bad command altered frozen bank"));
  if(f.bank_valid)f.dump($sformatf("FAULT_%0d.hex",ID));
  if(f.accepted_words!=(ID==9 ? 1:0))f.abort($sformatf("fault admitted unexpected input ID=%0d",ID));
  f.finish();done=1;$display("PASS rxs1_fault_case_%0d",ID);
 end
endmodule
module rxs1_fault_tb;
 wire [16:0] complete,failed_units;reg done=0,timeout_failure=0;wire failed=(|failed_units)||timeout_failure;genvar n;
 generate for(n=1;n<=17;n=n+1)begin rxs1_fault_case #(.ID(n)) unit(.done(complete[n-1]),.failed(failed_units[n-1]));end endgenerate
 initial begin wait(&complete);done=1;$display("RESULT PASS rxs1_fault_tb");$finish;end
 initial begin #5000000;timeout_failure=1;$fatal(1,"fault suite deadline");end
endmodule
