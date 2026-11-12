`timescale 1ns/1ps
module sequence_p3_tb;
 reg rf_clk=0,axi_clk=0;always #2.0345 rf_clk=~rf_clk;initial begin #0.73;forever #5.3 axi_clk=~axi_clk;end
 reg rf_resetn=0;reg [31:0] cfg_timer=0,cfg_bw=1,cfg_key=0;
 reg collecting=0,grid_commit=0,grid_release=0,frame_fault=0,starvation=0;
 reg [2:0] frame_fault_code=0;
 reg cp_valid=0,cp_ready=1,cp_last=0,out_valid=0,out_ready=1;
 reg instance_valid=1;reg [63:0] instance_nonce=64'h123456789abcdef0;
 reg latch_valid=0,release_valid=0;reg [63:0] latch_cookie=0,release_cookie=0;
 wire permit,busy,latch_ready,bank_valid,command_fault;
 wire [31:0] status_axi;wire [1023:0] bank_words;
 reg done=0;reg [1023:0] held;
 isac_sequence_candidate dut(.*);
 task tick;begin @(posedge rf_clk);#0.1;end endtask
 task idle;begin @(negedge rf_clk);cp_valid=0;cp_last=0;out_valid=0;end endtask
 task start_frame;begin
  @(negedge rf_clk);grid_commit=1;tick();@(negedge rf_clk);grid_commit=0;grid_release=1;
  tick();@(negedge rf_clk);grid_release=0;
 end endtask
 task frame;integer j;reg [63:0] before_done;begin
  before_done=dut.core.completions;start_frame();
  for(j=0;j<15472;j=j+1) begin @(negedge rf_clk);cp_valid=1;cp_last=(j==15471);tick();end
  idle();
  for(j=0;j<123776;j=j+1) begin
   @(negedge rf_clk);out_valid=1;tick();
   if(dut.core.completions!=before_done)$fatal(1,"wide completion before qualified output tail");
  end
  idle();tick();repeat(70)tick();
  if(!permit || busy || dut.core.completions!=before_done+1 || status_axi[23:18]!=0)$fatal(1,"P3 canonical frame failed %h",status_axi);
 end endtask
 task request_bank(input [63:0] cookie);integer timeout;begin
  timeout=0;
  while(!latch_ready)begin @(negedge axi_clk);timeout=timeout+1;if(timeout>1000)$fatal(1,"snapshot request not ready");end
  @(negedge axi_clk);latch_cookie=cookie;latch_valid=1;@(negedge axi_clk);latch_valid=0;
  timeout=0;
  while(!bank_valid)begin @(negedge axi_clk);timeout=timeout+1;if(timeout>1000)$fatal(1,"snapshot response missing");end
  if(command_fault || bank_words[8*32+:64]!=cookie)$fatal(1,"snapshot cookie/command");
 end endtask
 task release_bank;begin
  @(negedge axi_clk);release_cookie=latch_cookie;release_valid=1;@(negedge axi_clk);release_valid=0;
  if(bank_valid)$fatal(1,"bank did not release");
 end endtask
 task save(input string name);integer f,k;begin
  f=$fopen(name,"w");if(f==0)$fatal(1,"snapshot export open failed");
  for(k=0;k<32;k=k+1)$fdisplay(f,"%08x",bank_words[k*32+:32]);$fclose(f);
 end endtask
 integer i;
 initial begin
  repeat(100)tick();rf_resetn=1;repeat(100)tick();
  request_bank(1);save("baseline.hex");release_bank();
  @(negedge rf_clk);cfg_key=32'h50330001;repeat(100)tick();
  request_bank(2);save("armed.hex");held=bank_words;
  frame();
  if(bank_words!==held || bank_words[12*32+:64]!=0)$fatal(1,"frozen bank changed during frame");
  release_bank();request_bank(3);save("frame_01.hex");release_bank();
  for(i=2;i<=20;i=i+1) begin
   frame();request_bank(i+2);
   if(bank_words[12*32+:64]!=i || bank_words[18*32+:64]!=i || bank_words[6*32+:64]!=1)$fatal(1,"wide sequence/epoch");
   if(i==16 && bank_words[20*32+:16]!=0)$fatal(1,"reference nibble wrap not reached");
   save($sformatf("frame_%02d.hex",i));release_bank();
  end
  $display("PASS canonical_p3_20_frames_real_counts_no_early_complete");
  $display("PASS frozen_bank_across_real_frame");
  $display("PASS wide_sequence_survives_reference_four_bit_wrap");
  start_frame();@(negedge rf_clk);out_valid=1;tick();idle();repeat(100)tick();
  request_bank(23);save("valid_hole_fault.hex");
  if(bank_words[3*32+:32]==0 || bank_words[18*32+:64]!=20)$fatal(1,"valid hole became completion");
  release_bank();$display("PASS canonical_valid_hole_fault_not_complete");
  fork
   request_bank(24);
   begin wait(dut.snapshots.pending);@(negedge rf_clk);rf_resetn=0;cfg_key=0;end
  join
  if(bank_words[6*32+:64]!=1)$fatal(1,"inflight old epoch was relabelled");
  save("pre_reset_inflight.hex");held=bank_words;repeat(100)tick();
  if(bank_words!==held || dut.core.epoch!=2)$fatal(1,"soft reset corrupted bank/epoch");
  release_bank();request_bank(25);save("reset_asserted.hex");release_bank();
  rf_resetn=1;repeat(100)tick();request_bank(26);save("reset_baseline.hex");
  if(bank_words[6*32+:64]!=2 || bank_words[12*32+:256]!=0 || bank_words[24*32+:64]!=1 || !(bank_words[26*32+:32]&64))$fatal(1,"reset epoch/history lost");
  release_bank();$display("PASS inflight_snapshot_preserved_across_tx_soft_reset");
  $display("PASS reset_epoch_increment_and_interrupted_fault_history");
  done=1;$display("RESULT PASS sequence_p3_tb");$finish;
 end
 initial begin #20000000;$fatal(1,"P3 sequence test deadline");end
endmodule
