`timescale 1ns/1fs
module rxs1_session_tb;
 rxs1_fixture #(.ID(0)) f();reg done=0;wire failed=f.failed;reg [1023:0] frozen;
 initial begin
  f.boot();f.token(64'h12,0,0);
  if(f.accepted_words || f.dut.producer_issued)f.abort($sformatf("unadmitted body entered producer"));
  f.issue(1,1,0);f.await_bank(1);f.dump("PREPARE_01.hex");frozen=f.bank_words;
  if(f.bank_words[3*32+:32]!=32'h33 || f.bank_words[10*32+:64]!=1 || f.capture_running)f.abort($sformatf("initial prepare"));
  f.command_cookie=64'hffff;f.command_nonce=0;f.token(64'h34,0,0);repeat(30)@(negedge f.ctrl_clk);
  if(f.bank_words!==frozen)f.abort($sformatf("unreleased bank changed"));
  f.release_bank(1);$display("PASS prepared_identity_is_frozen_before_admission");
  f.issue(2,2,1);f.await_bank(2);f.dump("START_02.hex");f.release_bank(2);f.token(64'h56,0,0);
  if(f.accepted_words)f.abort($sformatf("START admitted body before first SOF"));
  fork
   f.grid(0);
   begin repeat(1000)@(negedge f.rf_clk);f.issue(4,3,0);f.await_bank(3);f.dump("ACTIVE_03.hex");frozen=f.bank_words;
    repeat(3000)@(negedge f.rf_clk);if(f.bank_words!==frozen)f.abort($sformatf("active frozen bank changed"));f.release_bank(3);end
  join
  $display("PASS active_status_is_local_samples_and_does_not_gate_grid");
  fork
   begin f.grid(1);f.grid(2);end
   begin repeat(1000)@(negedge f.rf_clk);f.issue(3,4,0);f.await_bank(4);f.dump("STOP_04.hex");
    if(f.bank_words[3*32+:32]!=32'h131 || f.bank_words[12*32+:64]!=2 || f.bank_words[22*32+:64]!=24)f.abort($sformatf("graceful stop denominator"));f.release_bank(4);end
   begin wait(f.dut.source_committed==24);@(negedge f.udp_clk);f.egress_enabled=0;
    wait(f.dut.fence.rf_quiet);repeat(100)@(negedge f.ctrl_clk);
    if(f.bank_valid || f.dut.dest_delivered>=24)f.abort($sformatf("quiescent ticket appeared before UDP drain"));
    f.egress_enabled=1;
   end
  join
  if(f.accepted_words!=24360 || f.egress_completed!=24)f.abort($sformatf("STOP admitted third grid"));
  $display("PASS stop_finishes_current_grid_and_waits_actual_egress");
  f.issue(1,5,0);f.await_bank(5);f.dump("PREPARE_05.hex");
  if(f.bank_words[10*32+:64]!=3)f.abort($sformatf("resume guessed first sequence"));f.release_bank(5);
  f.issue(2,6,5);f.await_bank(6);f.dump("START_06.hex");f.release_bank(6);f.grid(2);
  f.issue(3,7,0);f.await_bank(7);f.dump("STOP_07.hex");f.release_bank(7);
  if(f.egress_completed!=36 || f.accepted_words!=36540)f.abort($sformatf("same epoch resume"));
  $display("PASS same_instance_resume_reserves_next_sequence_without_reset");
  @(negedge f.rf_clk);f.rf_resetn=0;repeat(16)@(negedge f.rf_clk);f.rf_resetn=1;repeat(16)@(negedge f.rf_clk);
  f.issue(1,8,0);f.await_bank(8);f.dump("PREPARE_08.hex");
  if(f.bank_words[6*32+:64]!=2 || f.bank_words[10*32+:64]!=1 || f.bank_words[18*32+:64]!=36)f.abort($sformatf("new RF epoch reservation"));f.release_bank(8);
  f.issue(2,9,8);f.await_bank(9);f.dump("START_09.hex");f.release_bank(9);f.grid(0);
  f.issue(3,10,0);f.await_bank(10);f.dump("STOP_10.hex");f.release_bank(10);
  if(f.egress_completed!=48 || f.accepted_words!=48720 || f.session_faults || f.command_fault)f.abort($sformatf("final session denominator"));
  $display("PASS new_epoch_uses_new_ticket_and_keeps_lifetime_counters");
  f.finish();done=1;$display("RESULT PASS rxs1_session_tb");$finish;
 end
 initial begin #10000000;f.abort($sformatf("session deadline"));end
endmodule
