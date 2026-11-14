`timescale 1ns/1ps
// No clock is generated. Request2 stays pending when the stop file appears.
module native_stop_probe_tb;
 reg [31:0] serial=0;wire [31:0] ready_serial;wire stopping;
 native_file_probe dut(.serial(serial),.ready_serial(ready_serial),.stopping(stopping));
 integer file;
 initial begin
  file=$fopen("WE_REQ_0_000001.hex","w");$fdisplay(file,"fixture request1");$fclose(file);
  #100;serial=1;wait(ready_serial==1);
  #100;serial=2;
  #3000;
  if(ready_serial!=1 || stopping)$fatal(1,"pending request changed without input");
  file=$fopen("BRIDGE_EXIT","w");$fdisplay(file,"constructed local fixture stop");$fclose(file);
  wait(stopping);#1;
  if(ready_serial!=1 || serial!=2)$fatal(1,"stop fabricated completion");
  file=$fopen("PROBE_QA.json","w");
  $fdisplay(file,"{\"status\":\"PASS_STOP_WITHOUT_CLOCK_AND_PENDING_REQUEST\",\"requested_serial\":2,\"ready_serial\":1,\"stopping\":1,\"clock_edges\":0}");
  $fclose(file);
  $display("RESULT PASS native_stop_probe_tb no clock/pending request");$finish;
 end
 initial begin #100000;$fatal(1,"stop probe fixture deadline");end
endmodule
