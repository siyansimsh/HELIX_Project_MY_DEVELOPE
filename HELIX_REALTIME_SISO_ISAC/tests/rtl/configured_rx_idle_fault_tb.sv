`timescale 1ns/1fs
module configured_idle_fault_case #(parameter ID=1)(output reg done,failed);
 initial begin done=0;failed=0;end
 configured_rx_fixture #(.ID(ID)) f();integer file;reg [1:0] response;
 initial begin
  f.boot();f.issue(1,1);f.bank($sformatf("IDLE_PREPARE_%0d.hex",ID),1);f.release_bank(1);
  if(ID==1)begin
   f.cfg.write_reg(4,f.CFG_BINS,15,2,5,response);f.check(response==2,"idle locked-write response");
  end else begin
   @(negedge f.rf_clk);#0.1;f.cfg_rf_resetn=0;#0.3;f.cfg_rf_resetn=1;
  end
  repeat(80)@(negedge f.rf_clk);
  f.issue(2,2,1);f.bank($sformatf("IDLE_START_%0d.hex",ID),2,0);
  f.check(f.config_faults==(ID==1 ? 16:32) && !f.profile_ready && !f.data_resetn,"idle configuration fault did not latch");
  f.check(!f.capture_running && f.session_faults!=0 && f.selected_words==0 && f.ref_count==0 && f.input_count==0,"START admitted without valid configuration");
  f.check(f.wire_packets==0 && f.egress_completed==0 && f.dut.path.receiver.session.source_committed==0,"idle fault invented data completion");
  file=$fopen($sformatf("CONFIGURED_IDLE_%0d.json",ID),"w");
  $fdisplay(file,"{\"case\":%0d,\"config_faults\":%0d,\"session_faults\":%0d,\"input_beats\":%0d,\"reference_beats\":%0d,\"selected_words\":%0d,\"wire_packets\":%0d,\"source_committed\":%0d,\"egress_completed\":%0d,\"running\":%0d}",ID,f.config_faults,f.session_faults,f.input_count,f.ref_count,f.selected_words,f.wire_packets,f.dut.path.receiver.session.source_committed,f.egress_completed,f.capture_running);$fclose(file);
  f.finish();done=1;$display("PASS configured_idle_fault_case_%0d",ID);
 end
endmodule

module configured_rx_idle_fault_tb;
 wire [1:0] complete,errors;
 configured_idle_fault_case #(.ID(1)) locked(complete[0],errors[0]);
 configured_idle_fault_case #(.ID(2)) reset(complete[1],errors[1]);
 wire done=&complete,failed=|errors;
 initial begin wait(done);$display("RESULT PASS configured_rx_idle_fault_tb");$finish;end
 initial begin #100000;$fatal(1,"configured idle-fault deadline");end
endmodule
