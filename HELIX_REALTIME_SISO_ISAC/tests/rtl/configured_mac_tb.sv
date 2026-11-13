`timescale 1ns/1fs
// Same-run configured original FFT -> RXR1 -> serializer -> owner -> original
// MAC. All input and legacy traffic synthetic; no RF or physical address map.
module configured_mac_tb;
 configured_mac_fixture f();reg done=0;wire failed=f.failed;
 integer p,n,file,packets=0,legacy_index=0;reg [31:0] state,value;reg [1:0] resp;
 initial begin
  f.boot();$display("PASS configured_mac_full_fft_sealed_at_100mhz_control");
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
     f.check(!(state&2) && value==0 && f.mac_rx_enqueued==packets-1 && f.mac_rx_completed<packets,"STOP passed held final MAC LAST");
     file=$fopen($sformatf("CONFIGURED_HELD_%0d.json",p),"w");
     $fdisplay(file,"{\"phase\":%0d,\"target\":%0d,\"enqueued\":%0d,\"completed\":%0d,\"bank_valid\":%0d,\"cycle\":%0d}",p,packets,f.mac_rx_enqueued,f.mac_rx_completed,f.dut.path.network.receiver.session.bank_valid,f.udp_cycles);$fclose(file);
     f.hold_final=0;
     wait(f.serialized_packets==packets);@(negedge f.udp_clk);
     f.check(f.mac_rx_completed<packets && !f.dut.path.network.receiver.session.bank_valid && !f.mac_rx_idle,"serializer falsely completed configured STOP");
     file=$fopen($sformatf("CONFIGURED_EARLY_%0d.json",p),"w");
     $fdisplay(file,"{\"phase\":%0d,\"target\":%0d,\"serialized\":%0d,\"completed\":%0d,\"bank_valid\":%0d,\"cycle\":%0d}",p,packets,f.serialized_packets,f.mac_rx_completed,f.dut.path.network.receiver.session.bank_valid,f.udp_cycles);$fclose(file);
     f.bank($sformatf("CFG_STOP_%0d.hex",p),3*p+3);f.release_bank(3*p+3);
    end
    begin
     if(p==0)begin wait(f.dut.path.network.rx_valid);for(legacy_index=0;legacy_index<24;legacy_index=legacy_index+1)begin f.legacy_frame(legacy_index);repeat(2000)@(negedge f.udp_clk);end end
    end
   join
   n=0;while(f.mac_rx_completed!=packets || f.mac_legacy_completed!=24)begin @(negedge f.rf_clk);n=n+1;f.check(n<200000,"configured MAC drain deadline");end
   f.check(f.config_faults==0 && f.tap_faults==0 && f.session_faults==0 && f.egress_faults==0 && f.mac_faults==0 && f.profile_ready,"configured healthy path fault");
   $display("PASS configured_mac_full_window_%0d",p);
  end
  f.phase=2;f.ref_phase=0;f.issue(1,7);f.bank("CFG_PREPARE_2.hex",7);f.release_bank(7);
  f.issue(2,8,7);f.bank("CFG_START_2.hex",8);f.release_bank(8);
  fork
   f.input_slots(2,1);
   begin wait(f.ref_phase>=1000 && f.capture_in_grid);f.cfg.write_reg(0,f.CFG_CP,15,1,3,resp);f.check(resp==2,"postseal write response");end
  join
  repeat(100)@(negedge f.rf_clk);f.issue(4,9);f.bank("CFG_FAULT.hex",9,0);f.release_bank(9);
  f.check(f.config_faults==16 && !f.profile_ready && !f.data_resetn && !f.capture_running && f.session_faults!=0,"config fault did not abort capture");
  f.check(f.dut.path.network.receiver.session.producer.last_aborted_epoch==2 && f.dut.path.network.receiver.session.producer.last_aborted_sequence==2,"partial abort identity");
  f.check(f.wire_packets==24 && f.mac_rx_completed==24 && f.dut.path.network.receiver.session.source_committed==24,"partial grid exported");
  f.check(f.input_count<46080 && f.selected_words>24360 && f.selected_words<36540,"fault input/capture denominator");
  $display("PASS configured_mac_locked_write_aborts_partial_grid");
  f.legacy_frame(24);n=0;while(f.mac_legacy_completed!=25)begin @(negedge f.udp_clk);n=n+1;f.check(n<10000,"legacy completion after RX config fault");end
  f.check(f.mac_faults==0 && f.mac_rx_completed==24 && f.wire_frames==49,"legacy path did not survive RX-only fault");
  $display("PASS configured_mac_legacy_survives_rx_config_fault");
  f.legacy_frame(25,1);repeat(100)@(negedge f.udp_clk);
  f.check(f.bad_frames==1 && f.overflow_frames==0 && !f.mac_underflow && f.mac_faults==18,"actual MAC bad drop fault");
  f.check(f.mac_rx_completed==24 && f.mac_legacy_completed==25 && !f.mac_rx_idle && !f.legacy_ready && !f.dut.path.network.rx_ready && f.wire_frames==49,"actual bad drop changed prefix");
  f.issue(4,10);f.bank("CFG_MAC_FAULT.hex",10,0);
  file=$fopen("CONFIGURED_MAC_COUNTS.json","w");
  $fdisplay(file,"{\"input_beats_admitted_to_reference\":%0d,\"reference_beats\":%0d,\"selected_words\":%0d,\"wire_packets\":%0d,\"wire_stalls\":%0d,\"serialized_packets\":%0d,\"rx_enqueued\":%0d,\"rx_completed\":%0d,\"legacy_axis_packets\":%0d,\"legacy_completed\":%0d,\"wire_frames\":%0d,\"good_frames\":%0d,\"bad_frames\":%0d,\"overflow_frames\":%0d,\"source_committed\":%0d,\"config_faults\":%0d,\"session_faults\":%0d,\"mac_faults\":%0d,\"aborted_epoch\":%0d,\"aborted_sequence\":%0d}",f.input_count,f.ref_count,f.selected_words,f.wire_packets,f.wire_stalls,f.serialized_packets,f.mac_rx_enqueued,f.mac_rx_completed,f.legacy_packets,f.mac_legacy_completed,f.wire_frames,f.good_frames,f.bad_frames,f.overflow_frames,f.dut.path.network.receiver.session.source_committed,f.config_faults,f.session_faults,f.mac_faults,f.dut.path.network.receiver.session.producer.last_aborted_epoch,f.dut.path.network.receiver.session.producer.last_aborted_sequence);$fclose(file);
  f.finish();done=1;$display("PASS configured_mac_actual_drop_preserves_completed_prefix");$display("RESULT PASS configured_mac_tb");$finish;
 end
 initial begin #6000000;f.check(0,"configured full MAC deadline");end
endmodule
