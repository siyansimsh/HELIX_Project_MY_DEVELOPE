`timescale 1ns/1fs
module configured_rx_tb;
 configured_rx_fixture f();reg done=0;wire failed=f.failed;
 integer p,n,file,packets=0;reg [31:0] state,value;reg [1:0] resp;
 initial begin
  f.boot();$display("PASS configured_full_fft_sealed_at_100mhz_control");
  for(p=0;p<2;p=p+1)begin
   if(p==1)begin
    @(negedge f.rf_clk);f.data_release_request=0;repeat(16)@(negedge f.rf_clk);
    f.check(f.profile_ready && !f.data_resetn && f.config_faults==0,"quiet data reset changed sealed profile");
    f.data_release_request=1;repeat(16)@(negedge f.rf_clk);
   end
   f.phase=p;f.ref_phase=0;
   f.issue(1,3*p+1);f.bank($sformatf("CFG_PREPARE_%0d.hex",p),3*p+1);f.release_bank(3*p+1);
   f.issue(2,3*p+2,3*p+1);f.bank($sformatf("CFG_START_%0d.hex",p),3*p+2);f.release_bank(3*p+2);
   packets=packets+12;f.final_target=packets;f.hold_final=1;
   fork
    f.input_slots(p,1);
    begin
     wait(f.ref_phase==12180);f.issue(3,3*p+3);wait(f.final_blocked);repeat(60)@(negedge f.ctrl_clk);
     f.read(8,state);f.read(12,value);
     f.check(!(state&2) && value==0 && f.egress_completed==packets-1,"configured STOP passed held Ethernet LAST");
     f.hold_final=0;f.bank($sformatf("CFG_STOP_%0d.hex",p),3*p+3);f.release_bank(3*p+3);
    end
   join
   n=0;while(f.wire_packets!=packets)begin @(negedge f.rf_clk);n=n+1;f.check(n<200000,"configured full drain deadline");end
   f.check(f.config_faults==0 && f.tap_faults==0 && f.session_faults==0 && f.egress_faults==0 && f.profile_ready,"configured healthy path fault");
   $display("PASS configured_full_window_%0d",p);
  end
  // Start a third transaction, then reject a same-value configuration write
  // while its actual FFT grid is being captured. No partial grid may export.
  f.phase=2;f.ref_phase=0;f.issue(1,7);f.bank("CFG_PREPARE_2.hex",7);f.release_bank(7);
  f.issue(2,8,7);f.bank("CFG_START_2.hex",8);f.release_bank(8);
  fork
   f.input_slots(2,1);
   begin
    wait(f.ref_phase>=1000 && f.capture_in_grid);f.cfg.write_reg(0,f.CFG_CP,15,1,3,resp);
    f.check(resp==2,"postseal full-path write response");
   end
  join
  repeat(100)@(negedge f.rf_clk);f.issue(4,9);f.bank("CFG_FAULT.hex",9,0);
  f.check(f.config_faults==16 && !f.profile_ready && !f.data_resetn && !f.capture_running && f.session_faults!=0,"configuration fault did not abort capture");
  f.check(f.dut.path.receiver.session.producer.last_aborted_sequence==2 && f.wire_packets==24 && f.egress_completed==24 && f.dut.path.receiver.session.source_committed==24,"partial configuration-fault grid exported");
  f.check(f.input_count<46080 && f.selected_words>24360 && f.selected_words<36540,"fault path input/capture denominator");
  file=$fopen("CONFIGURED_COUNTS.json","w");
  $fdisplay(file,"{\"input_beats_admitted_to_reference\":%0d,\"reference_beats\":%0d,\"selected_words\":%0d,\"wire_packets\":%0d,\"wire_stalls\":%0d,\"egress_completed\":%0d,\"source_committed\":%0d,\"config_faults\":%0d,\"session_faults\":%0d,\"aborted_sequence\":%0d}",f.input_count,f.ref_count,f.selected_words,f.wire_packets,f.wire_stalls,f.egress_completed,f.dut.path.receiver.session.source_committed,f.config_faults,f.session_faults,f.dut.path.receiver.session.producer.last_aborted_sequence);$fclose(file);
  f.finish();done=1;$display("PASS configured_full_locked_write_aborts_partial_grid");$display("RESULT PASS configured_rx_tb");$finish;
 end
 initial begin #6000000;f.check(0,"configured full-path deadline");end
endmodule
