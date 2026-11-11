`timescale 1ns/1ps
module monitor_tb;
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
 f=$fopen("monitor_results.txt","w");
 reset();frame();frame();if(dut.completions!=2)$fatal(1,"two frame order");$fdisplay(f,"PASS two_complete_frames_real_counts_and_no_early_done");
 reset();start();@(negedge rf_clk);out_valid=1;tick();idle();tick();repeat(70)tick();if(!status_axi[18]||permit||dut.completions!=0)$fatal(1,"valid hole not sticky");$fdisplay(f,"PASS valid_hole_stops_without_done");
 reset();start();@(negedge rf_clk);cp_valid=1;cp_last=1;tick();idle();repeat(70)tick();if(!status_axi[18]||permit)$fatal(1,"early cp TLAST");$fdisplay(f,"PASS early_cp_tlast");
 reset();@(negedge rf_clk);frame_fault=1;frame_fault_code=3;tick();repeat(70)tick();if(status_axi[23:21]!=3||permit)$fatal(1,"grid fault lost");$fdisplay(f,"PASS grid_fault_code_preserved");
 reset();@(negedge rf_clk);starvation=1;tick();repeat(70)tick();if(!status_axi[20]||permit)$fatal(1,"starvation lost");$fdisplay(f,"PASS starvation_blocks_permit");
 reset();start();@(negedge rf_clk);cfg_bw=0;repeat(70)tick();if(!status_axi[19]||permit)$fatal(1,"mode change");$fdisplay(f,"PASS mode_change_during_frame_faults");
 reset();@(negedge rf_clk);cfg_key=0;repeat(70)tick();if(permit)$fatal(1,"disarm failed");cfg_bw=0;cfg_key=32'h50330001;repeat(70)tick();if(permit)$fatal(1,"high BW accepted");cfg_bw=1;cfg_timer=1;repeat(70)tick();if(permit)$fatal(1,"IFS accepted");$fdisplay(f,"PASS disarm_and_wrong_profile_rejected");
 reset();start();@(negedge rf_clk);out_valid=1;tick();rf_resetn=0;idle();repeat(70)tick();if(status_axi[23:0]!=0)$fatal(1,"reset stale status %h",status_axi);rf_resetn=1;repeat(70)tick();frame();$fdisplay(f,"PASS active_reset_and_recovery_coherent_status");
 $fdisplay(f,"RESULT PASS 8 scenarios");$fclose(f);$finish;
end
initial begin #10000000;$fatal(1,"test deadline");end
endmodule
