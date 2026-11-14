`timescale 1ns/1ps
module request_file_probe_tb;
 reg [31:0] serial=0;wire [31:0] ready_serial;wire stopping;
 request_file_probe #(.ID(0)) probe(.serial(serial),.ready_serial(ready_serial),.stopping(stopping));
 integer file;
 initial begin
  #10;serial=1;#3000;
  if(ready_serial!=0 || stopping)$fatal(1,"probe accepted an unpublished request");
  file=$fopen("WE_REQ_0_000002.hex","w");$fdisplay(file,"00000002 00000001 00000000 00000000 0000000f 00000000 00000000");$fclose(file);
  #2000;if(ready_serial!=0 || stopping)$fatal(1,"probe accepted wrong serial");
  file=$fopen("WE_REQ_0_000001.hex","w");$fdisplay(file,"00000001 00000001 00000000 00000000 0000000f 00000000 00000000");$fclose(file);
  wait(ready_serial==1);if(stopping)$fatal(1,"probe stopped before request");
  #10;serial=3;#2000;
  if(ready_serial!=1 || stopping)$fatal(1,"probe adopted another pending serial");
  file=$fopen("BRIDGE_EXIT","w");$fdisplay(file,"isolated probe stop test");$fclose(file);
  wait(stopping);if(ready_serial!=1)$fatal(1,"stop fabricated a ready request");
  #20;$display("RESULT PASS request_file_probe_tb absent/wrong/matching/pending-stop");$finish;
 end
 initial begin #20000;$fatal(1,"probe test watchdog");end
endmodule
