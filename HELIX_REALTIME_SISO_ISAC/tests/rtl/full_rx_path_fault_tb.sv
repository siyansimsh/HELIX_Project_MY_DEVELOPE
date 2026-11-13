`timescale 1ns/1fs
module full_rx_fault_case #(parameter ID=1)(output reg done);
 initial done=0;
 full_rx_fixture #(.ID(ID)) f();integer file;reg [63:0] fault_cookie;
 initial begin
  f.boot();f.issue(1,1);f.bank($sformatf("FAULT_PREPARE_%0d.hex",ID),1);f.release_bank(1);
  if(ID==1)begin
   f.issue(2,2,1);f.bank("FAULT_START_1.hex",2);f.release_bank(2);
   fork
    f.input_slots(0,1);
    begin wait(f.ref_phase>=1000 && f.capture_in_grid);@(negedge f.rf_clk);f.profile_ok=0;end
   join
   repeat(100)@(negedge f.rf_clk);f.issue(4,3);fault_cookie=3;
   f.bank("FAULT_PROFILE.hex",3,0);
   f.check((f.tap_faults&1)!=0 && f.dut.receiver.session.producer.last_aborted_sequence==1,"profile fault did not retain aborted sequence");
   f.check(f.selected_words>0 && f.selected_words<12180 && f.tap_complete==0,"profile failure committed whole grid");
  end else begin
   // Entire reset pulse is between UDP edges; actual engines were quiescent.
   @(negedge f.udp_clk);#0.1;f.udp_resetn=0;#0.3;f.udp_resetn=1;#0.001;
   f.check(f.dut.egress.fatal_level && f.dut.egress.reset_event && f.egress_faults==0,"short UDP reset was not retained without a clock edge");
   repeat(100)@(negedge f.rf_clk);f.issue(2,2,1);fault_cookie=2;f.bank("FAULT_UDP_RESET.hex",2,0);
   f.check((f.egress_faults&1)!=0 && f.selected_words==0,"reset prepared session admitted input");
  end
  f.check(!f.capture_running && f.session_faults!=0 && f.wire_packets==0 && f.dut.receiver.session.source_committed==0 && f.egress_completed==0,"fault path exported or auto-healed");
  file=$fopen($sformatf("FULL_FAULT_%0d.json",ID),"w");
  $fdisplay(file,"{\"case\":%0d,\"fault_cookie\":%0d,\"selected_words\":%0d,\"tap_complete\":%0d,\"tap_faults\":%0d,\"session_faults\":%0d,\"egress_faults\":%0d,\"wire_packets\":%0d,\"source_committed\":%0d,\"egress_completed\":%0d,\"running\":%0d}",ID,fault_cookie,f.selected_words,f.tap_complete,f.tap_faults,f.session_faults,f.egress_faults,f.wire_packets,f.dut.receiver.session.source_committed,f.egress_completed,f.capture_running);
  $fclose(file);f.finish();done=1;$display("PASS full_path_fault_case_%0d",ID);
 end
endmodule

module egress_counter_case(output reg done,failed);
 initial begin done=0;failed=0;end
 reg clk=0;always #3.2 clk=~clk;
 reg resetn=0,valid=0;wire ready,mvalid,mlast,muser,idle,level;
 wire [63:0] data,accepted,completed;wire [7:0] keep;wire [31:0] faults;
 rxm1_eth_egress dut(.udp_clk(clk),.udp_resetn(resetn),.s_data(64'd0),.s_keep(8'hff),.s_valid(valid),.s_last(1'b1),.s_user(1'b0),.s_ready(ready),
  .m_data(data),.m_keep(keep),.m_valid(mvalid),.m_last(mlast),.m_user(muser),.m_ready(1'b1),
  .accepted_packets(accepted),.completed_packets(completed),.idle(idle),.faults(faults),.fatal_level(level));
 task check(input ok,input string message);begin if(ok!==1'b1)begin failed=1;$fatal(1,"egress counter: %s",message);end end endtask
 integer n,file;
 initial begin
  repeat(16)@(negedge clk);resetn=1;repeat(16)@(negedge clk);
  // Constructed boundary, not a measured lifetime or valid RXM1 grid.
  dut.accepted_packets=64'hffffffffffffffff;dut.completed_packets=64'hffffffffffffffff;
  @(negedge clk);valid=1;n=0;do begin @(posedge clk);n=n+1;check(n<10000,"source acceptance deadline");end while(!ready);
  @(negedge clk);valid=0;n=0;while(!(mvalid && mlast))begin @(negedge clk);n=n+1;check(n<10000,"output deadline");end
  repeat(20)@(negedge clk);
  check(accepted==64'hffffffffffffffff && completed==64'hffffffffffffffff && (faults&32)!=0 && level && !idle,"counter wrapped or healthy idle invented");
  file=$fopen("EGRESS_COUNTER.json","w");$fdisplay(file,"{\"accepted\":%0d,\"completed\":%0d,\"faults\":%0d,\"level\":%0d,\"idle\":%0d}",accepted,completed,faults,level,idle);$fclose(file);
  done=1;$display("PASS full_path_egress_counter_exhaustion");
 end
endmodule

module full_rx_path_fault_tb;
 wire [2:0] complete;wire counter_failed;
 full_rx_fault_case #(.ID(1)) profile(complete[0]);full_rx_fault_case #(.ID(2)) reset(complete[1]);
 egress_counter_case counter(complete[2],counter_failed);
 wire done=&complete;wire failed=profile.f.failed || reset.f.failed || counter_failed;
 initial begin wait(done);$display("RESULT PASS full_rx_path_fault_tb");$finish;end
 initial begin #5000000;profile.f.check(0,"full-path fault simulation deadline");end
endmodule
