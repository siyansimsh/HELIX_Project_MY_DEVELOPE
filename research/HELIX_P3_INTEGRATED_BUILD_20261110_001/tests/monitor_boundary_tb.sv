`timescale 1ns/1ps
module monitor_boundary_tb;
reg rf_clk=0,axi_clk=0; always #2.0345 rf_clk=~rf_clk; always #5 axi_clk=~axi_clk;
reg rf_resetn=0;reg [31:0] cfg_timer=0,cfg_bw=1,cfg_key=32'h50330001;
reg collecting=0,grid_commit=0,grid_release=0,frame_fault=0,starvation=0;
reg [2:0] frame_fault_code=0;
reg cp_valid=0,cp_ready=1,cp_last=0,out_valid=0,out_ready=1;
wire permit,busy;wire [31:0] status_axi;
p3_event_bridge dut(.*);
task tick;begin @(posedge rf_clk);#0.1;end endtask
task idle;begin @(negedge rf_clk);cp_valid=0;cp_last=0;out_valid=0;end endtask
task reset;begin idle();rf_resetn=0;grid_commit=0;grid_release=0;frame_fault=0;frame_fault_code=0;starvation=0;cfg_bw=1;cfg_timer=0;cfg_key=32'h50330001;repeat(70)tick();rf_resetn=1;repeat(70)tick();if(!permit)$fatal(1,"permit not established");end endtask
task start;begin @(negedge rf_clk);grid_commit=1;tick();@(negedge rf_clk);grid_commit=0;grid_release=1;tick();@(negedge rf_clk);grid_release=0;end endtask
task frame;integer i;begin
 start();
 for(i=0;i<15472;i=i+1) begin @(negedge rf_clk);cp_valid=1;cp_last=(i==15471);tick();end
 idle();
 for(i=0;i<123776;i=i+1) begin @(negedge rf_clk);out_valid=1;tick();if(i<123775 && dut.completions!=dut.starts-1)$fatal(1,"early done");end
 if(dut.completions!=dut.starts-1)$fatal(1,"done before tail qualified");
 idle();tick();repeat(70)tick();
 if(status_axi[23:18]!=0 || busy || status_axi[15:0] != {4{dut.completions}})$fatal(1,"bad completed status %h",status_axi);
end endtask
integer f,i;
initial begin
 f=$fopen("monitor_boundary_results.txt","w");
 reset();start();@(negedge rf_clk);out_ready=0;out_valid=1;tick();idle();repeat(70)tick();
 if(status_axi[18]!==1'b1 || permit!==1'b0 || dut.completions!==4'd0)$fatal(1,"RFDC not-ready failed to stop");
 $fdisplay(f,"PASS RFDC_not_ready_blocks_completion_and_permit");
 out_ready=1;reset();start();
 for(i=0;i<15472;i=i+1)begin @(negedge rf_clk);cp_valid=1;cp_last=(i==15471);tick();end
 idle();
 for(i=0;i<123777;i=i+1)begin @(negedge rf_clk);out_valid=1;tick();end
 idle();repeat(70)tick();
 if(status_axi[18]!==1'b1 || permit!==1'b0 || dut.completions!==4'd0)$fatal(1,"extra DAC beat accepted");
 $fdisplay(f,"PASS extra_DAC_beat_blocks_completion_and_permit");
 $fdisplay(f,"RESULT PASS 2 boundary scenarios");$fclose(f);$finish;
end
initial begin #10000000;$fatal(1,"test deadline");end
endmodule
