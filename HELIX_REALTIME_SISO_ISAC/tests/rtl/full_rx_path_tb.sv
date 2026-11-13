`timescale 1ns/1fs
module full_rx_path_tb;
 full_rx_fixture f();reg done=0;wire failed=f.failed;
 integer p,grids=0,packets=0,n,file;reg [63:0] prep,start,stop;reg [31:0] state,value;
 initial begin
  f.boot();$display("PASS full_reference_axi_profile_readback");
  for(p=0;p<8;p=p+1)begin
   // Second window resumes the same instance/epoch; later windows exercise
   // quiet RF soft reset while control, frame CDC and serializers stay up.
   if(p>=2)begin @(negedge f.rf_clk);f.rf_resetn=0;repeat(16)@(negedge f.rf_clk);f.rf_resetn=1;repeat(16)@(negedge f.rf_clk);end
   f.phase=p;f.ref_phase=0;prep=p*3+1;start=prep+1;stop=prep+2;
   f.issue(1,prep);f.bank($sformatf("PREPARE_%0d.hex",p),prep);f.release_bank(prep);
   f.issue(2,start,prep);f.bank($sformatf("START_%0d.hex",p),start);f.release_bank(start);
   grids=grids+(p==0 ? 2:3);packets=grids*12;f.final_target=packets;f.hold_final=1;
   fork
    f.input_slots(p,3);
    begin
     if(p==0)wait(f.ref_phase>=13180 && f.capture_in_grid);else wait(f.ref_phase==36540);
     f.issue(3,stop);
     wait(f.final_blocked);repeat(100)@(negedge f.ctrl_clk);
     f.check(f.dut.receiver.session.source_committed==packets && f.dut.receiver.session.dest_delivered==packets,"final packet had not reached serializers");
     f.check(f.dut.egress_accepted==packets && f.egress_completed==packets-1 && f.wire_packets==packets-1 && !f.dut.egress_idle,"final Ethernet handshake not independently retained");
     f.read(8,state);f.read(12,value);f.check(!(state&2) && value==0,"STOP completed before final Ethernet LAST handshake");
     file=$fopen($sformatf("STOP_BLOCKED_%0d.json",p),"w");
     $fdisplay(file,"{\"phase\":%0d,\"source_committed\":%0d,\"cdc_delivered\":%0d,\"egress_accepted\":%0d,\"egress_completed\":%0d,\"control_status\":%0d,\"bank_valid\":0}",p,f.dut.receiver.session.source_committed,f.dut.receiver.session.dest_delivered,f.dut.egress_accepted,f.egress_completed,state);$fclose(file);
     f.hold_final=0;f.bank($sformatf("STOP_%0d.hex",p),stop);f.release_bank(stop);
    end
   join
   n=0;while(f.ref_phase!=36540 || f.wire_packets!=packets)begin @(negedge f.rf_clk);n=n+1;f.check(n<200000,"normal window drain deadline");end
   repeat(100)@(negedge f.rf_clk);
   f.check(f.tap_faults==0 && f.session_faults==0 && f.egress_faults==0 && f.dut.egress_idle && !f.tap_active && !f.capture_running,"window ended with fault/activity");
   $display("PASS full_path_phase_%0d_stop_waits_final_ethernet",p);
  end
  f.check(!f.dut.receiver.command_fault && f.dut.receiver.registers.live_faults==0,"final control fault");
  f.check(f.ref_count==292320 && f.input_count==368640 && f.selected_words==280140 && f.wire_packets==276 && f.tap_starts==24 && f.tap_complete==24 && f.wire_stalls>0,"full path denominator");
  file=$fopen("FULL_COUNTS.json","w");
  $fdisplay(file,"{\"input_beats\":%0d,\"reference_beats\":%0d,\"selected_words\":%0d,\"source_grids\":%0d,\"selected_grids\":23,\"wire_packets\":%0d,\"wire_stalls\":%0d,\"source_committed\":%0d,\"cdc_delivered\":%0d,\"egress_accepted\":%0d,\"egress_completed\":%0d,\"tap_faults\":%0d,\"session_faults\":%0d,\"egress_faults\":%0d,\"command_fault\":%0d,\"frontend_faults\":%0d}",f.input_count,f.ref_count,f.selected_words,f.tap_complete,f.wire_packets,f.wire_stalls,f.dut.receiver.session.source_committed,f.dut.receiver.session.dest_delivered,f.dut.egress_accepted,f.egress_completed,f.tap_faults,f.session_faults,f.egress_faults,f.dut.receiver.command_fault,f.dut.receiver.registers.live_faults);
  $fclose(file);f.finish();done=1;$display("RESULT PASS full_rx_path_tb");$finish;
 end
 initial begin #30000000;f.check(0,"full FFT/Ethernet simulation deadline");end
endmodule
