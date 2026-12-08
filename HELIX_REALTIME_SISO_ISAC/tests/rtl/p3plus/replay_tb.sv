`timescale 1ps/1ps
module replay_tb;
 reg clk=0,ctrl_clk=0,dma_clk=0,resetn=0;
 always begin #2034 clk=1;#2035 clk=0;end
 always #5000 ctrl_clk=~ctrl_clk;
 always #5000 dma_clk=~dma_clk;
 reg [6:0] cfg_addr=0;reg [31:0] cfg_data=0;reg [2:0] cfg_awvalid=0,cfg_wvalid=0;
 wire [2:0] awready,wready,bvalid;wire [1:0] bresp0,bresp1,bresp2;
 reg up_arvalid=0;wire up_arready,up_rvalid;wire [31:0] up_rdata;wire [1:0] up_rresp;
reg [31:0] copies=0;
 wire [31:0] applied; reg [11:0] read_addr=12'hc; reg [31:0] done_axi;
 reg [63:0] ref_grid[0:12179];
 reg [63:0] grid_data=0;
 reg grid_valid=0,grid_last=0;
 wire buffer_ready;

 wire [63:0] ofdm_data,dac_data,buffer_data;wire buffer_valid,buffer_last,ofdm_ready,buffer_empty;wire [7:0] ofdm_keep,dac_keep;
 wire ofdm_valid,ofdm_last,ofdm_trigger,ofdm_busy,up_ready,dac_valid,dac_last,dac_trigger,up_busy;
 wire p3_permit,p3_collecting,p3_commit,p3_release,p3_fault;wire [2:0] p3_fault_code;
 tx_buffer_top buffer_dut(.copies_rf(applied),.aclk(clk),.aresetn(resetn),.p3_permit(p3_permit),.p3_collecting(p3_collecting),.p3_commit(p3_commit),.p3_release(p3_release),.p3_frame_fault(p3_fault),.p3_fault_code(p3_fault_code),.prog_empty(buffer_empty),
 .s00_axis_tdata(grid_data),.s00_axis_tlast(grid_last),.s00_axis_tvalid(grid_valid),.s00_axis_tready(buffer_ready),.m00_axis_tdata(buffer_data),.m00_axis_tlast(buffer_last),.m00_axis_tvalid(buffer_valid),.m00_axis_tready(ofdm_ready));
 OFDM_mod_top_wrp ofdm_dut(.aclk(clk),.aresetn(resetn),.s00_axi_aclk(ctrl_clk),.s00_axi_aresetn(resetn),
 .s00_axi_awaddr(cfg_addr[3:0]),.s00_axi_awprot(3'd0),.s00_axi_awvalid(cfg_awvalid[1]),.s00_axi_awready(awready[1]),
 .s00_axi_wdata(cfg_data),.s00_axi_wstrb(4'hf),.s00_axi_wvalid(cfg_wvalid[1]),.s00_axi_wready(wready[1]),
 .s00_axi_bresp(bresp1),.s00_axi_bvalid(bvalid[1]),.s00_axi_bready(1'b1),.s00_axi_araddr(4'd0),.s00_axi_arprot(3'd0),.s00_axi_arvalid(1'b0),.s00_axi_arready(),.s00_axi_rdata(),.s00_axi_rresp(),.s00_axi_rvalid(),.s00_axi_rready(1'b1),
 .triggerIn(1'b1),.s00_axis_tready(ofdm_ready),.s00_axis_tdata(buffer_data),.s00_axis_tkeep(8'hff),.s00_axis_tlast(buffer_last),.s00_axis_tvalid(buffer_valid),
 .triggerOut(ofdm_trigger),.busyOut(ofdm_busy),.m00_axis_tvalid(ofdm_valid),.m00_axis_tdata(ofdm_data),.m00_axis_tkeep(ofdm_keep),.m00_axis_tlast(ofdm_last),.m00_axis_tready(up_ready));
 TxUpsampleIFS_top_wrp up_dut(.replay_to_buffer(applied),.aclk(clk),.aresetn(resetn),.s00_axi_aclk(ctrl_clk),.s00_axi_aresetn(resetn),
 .s00_axi_awaddr({5'b0,cfg_addr}),.s00_axi_awvalid(cfg_awvalid[2]),.s00_axi_awready(awready[2]),.s00_axi_wdata(cfg_data),.s00_axi_wstrb(4'hf),.s00_axi_wvalid(cfg_wvalid[2]),.s00_axi_wready(wready[2]),
 .s00_axi_bresp(bresp2),.s00_axi_bvalid(bvalid[2]),.s00_axi_bready(1'b1),.s00_axi_araddr(read_addr),.s00_axi_arvalid(up_arvalid),.s00_axi_arready(up_arready),.s00_axi_rdata(up_rdata),.s00_axi_rresp(up_rresp),.s00_axi_rvalid(up_rvalid),.s00_axi_rready(1'b1),
 .triggerIn(ofdm_valid),.s00_axis_tready(up_ready),.s00_axis_tdata(ofdm_data),.s00_axis_tkeep(ofdm_keep),.s00_axis_tlast(ofdm_last),.s00_axis_tvalid(ofdm_valid),
 .triggerOut(dac_trigger),.busyOut(up_busy),.m00_axis_tvalid(dac_valid),.m00_axis_tdata(dac_data),.m00_axis_tkeep(dac_keep),.m00_axis_tlast(dac_last),.m00_axis_tready(1'b1),
 .p3_permit(p3_permit),.p3_collecting(p3_collecting),.p3_commit(p3_commit),.p3_release(p3_release),.p3_frame_fault(p3_fault),.p3_fault_code(p3_fault_code));
 task cfg_write(input integer which,input [6:0] addr,input [31:0] value);integer guard;reg aw_done,w_done;begin
  if(which==0)@(negedge clk);else @(negedge ctrl_clk);
  cfg_addr=addr;cfg_data=value;cfg_awvalid=1<<which;cfg_wvalid=1<<which;guard=0;aw_done=0;w_done=0;
  while(!aw_done||!w_done)begin
   if(which==0)@(posedge clk);else @(posedge ctrl_clk);
   if(awready[which]&&cfg_awvalid[which])aw_done=1;
   if(wready[which]&&cfg_wvalid[which])w_done=1;
   guard=guard+1;check(guard<1000,$sformatf("bounded independent AXI AW/W which%0d addr%h",which,addr));
   if(which==0)@(negedge clk);else @(negedge ctrl_clk);
   if(aw_done)cfg_awvalid=0;if(w_done)cfg_wvalid=0;
  end
  guard=0;
  do begin if(which==0)@(posedge clk);else @(posedge ctrl_clk);guard=guard+1;check(guard<1000,"bounded AXI response");end while(!bvalid[which]);
  check(which==0?bresp0==0:which==1?bresp1==0:bresp2==0,"AXI write response");
 end endtask
integer cycle=0, sent=0, taken=0, cp=0, dac=0, commit_count=0,release_count=0;
 integer qualify_n=0, iq_file=0;
 integer idle_cycles=512, idle_file=0;
 reg old_bus_valid, old_reset;
 reg [63:0] old_idle_data;
 bit qualify, long_test, iq_difference=0, cp_difference=0, gap=0;
 integer last_cp_end=0;
 reg [63:0] previous_cp[0:15471];
 integer first_dac=-1,last_dac=-1, nonzero=0, steady_checks=0;
 reg [63:0] previous[0:123775];
 task check(input bit ok, input string label);
   if(!ok) $fatal(1,"P1_FAIL %s cycle=%0d copies=%0d input=%0d grid=%0d cp=%0d dac=%0d",label,cycle,copies,sent,taken,cp,dac);
 endtask
 always @(posedge clk) begin
   cycle=cycle+1;
   if(idle_file!=0) begin
     if(cycle==1 || resetn!==old_reset || dac_valid!==old_bus_valid ||
        (dac_valid!==1'b1 && dac_data!==old_idle_data)) begin
       $fdisplay(idle_file,"%0d %b %b %016h",cycle,resetn,dac_valid,dac_data);
     end
     old_reset=resetn;old_bus_valid=dac_valid;old_idle_data=dac_data;
   end
   if(!resetn) begin
     sent=0;taken=0;cp=0;dac=0;commit_count=0;release_count=0;first_dac=-1;last_dac=-1;nonzero=0;steady_checks=0;
   end else begin
     if(grid_valid && buffer_ready) sent=sent+1;
     if(p3_commit) commit_count=commit_count+1;
     if(p3_release) release_count=release_count+1;
     if(buffer_valid && ofdm_ready) begin
       check(buffer_data===ref_grid[taken%12180] && buffer_last===(taken%12180==12179),"grid data or TLAST");
       taken=taken+1;
     end
     if(ofdm_valid && up_ready) begin
       if(long_test) begin
         if(cp>=30944 && !cp_difference && ofdm_data!==previous_cp[cp%15472]) begin
           cp_difference=1;
           $display("FIRST_CP_IQ cycle=%0d frame=%0d word=%0d",cycle,cp/15472+1,cp%15472);
         end
         previous_cp[cp%15472]=ofdm_data;
         if(ofdm_last) begin
           $display("CP_END frame=%0d cycle=%0d delta=%0d cp=%0d",cp/15472+1,cycle,cycle-last_cp_end,cp+1);
           last_cp_end=cycle;
         end
       end
       check(ofdm_last===(cp%15472==15471) && ofdm_keep===8'hff,"CP TLAST or keep");
       cp=cp+1;
     end
     if(dac_valid) begin
       if(qualify) $fdisplay(iq_file,"%016h",dac_data);
       if(first_dac<0) first_dac=cycle;
       if(long_test && last_dac>=0 && cycle!=last_dac+1 && !gap) begin
         gap=1;$display("FIRST_DAC_GAP cycle=%0d previous=%0d frame=%0d beat=%0d",cycle,last_dac,dac/123776+1,dac%123776);
       end
       if(!long_test && last_dac>=0) check(cycle==last_dac+1,"DAC valid gap");
       check(!$isunknown(dac_data) && dac_keep===8'hff,"DAC data/keep");
       if(dac_data!=0) nonzero=nonzero+1;
       if(dac>=247552) begin
         if(long_test && !iq_difference && dac_data!==previous[dac%123776]) begin
           iq_difference=1;$display("FIRST_DAC_IQ cycle=%0d frame=%0d beat=%0d cp=%0d",cycle,dac/123776+1,dac%123776,cp);
         end
         if(!long_test) check(dac_data===previous[dac%123776],"steady-state DAC IQ mismatch");
         steady_checks=steady_checks+1;
       end
       previous[dac%123776]=dac_data;
       if((long_test || qualify) && dac%123776==123775)
         $display("DAC_END frame=%0d cycle=%0d cp=%0d valid=%b ready=1",dac/123776+1,cycle,cp,dac_valid);
       last_dac=cycle;dac=dac+1;
     end
     check(!p3_fault,"preload fault");
   end
   if(cycle>((long_test || qualify) ? 8300000 : 850000)) $fatal(1,"P1_FAIL timeout copies=%0d permit=%b input=%0d grid=%0d cp=%0d dac=%0d",copies,p3_permit,sent,taken,cp,dac);
 end
 task reg_read(input integer addr,output reg [31:0] status); begin
     read_addr=addr;
     @(negedge ctrl_clk);up_arvalid=1;
     do @(posedge ctrl_clk); while(!up_arready);
     @(negedge ctrl_clk);up_arvalid=0;
     do @(posedge ctrl_clk); while(!up_rvalid);
     status=up_rdata;
 end endtask
 task run_burst(input integer n);
   integer i,f; reg [31:0] status;
   begin
     @(negedge clk); resetn=0;copies=n;
     repeat(40) @(negedge ctrl_clk);resetn=1;
     cfg_write(1,0,32'h003890c8);cfg_write(1,4,32'h00026b66);
     cfg_write(2,0,0);cfg_write(2,4,1);cfg_write(2,8,32'h50330001);
     if(n != 0) cfg_write(2,16,n);
     reg_read(24,status);
     while(status!==n) reg_read(24,status);
     wait(p3_permit===1'b1);
     for(i=0;i<12180;i=i+1) begin
       @(negedge clk);grid_data=ref_grid[i];grid_valid=1;grid_last=(i==12179);
       do @(posedge clk); while(!buffer_ready);
     end
     @(negedge clk);grid_valid=0;grid_last=0;
     f=n?n:1;
     if(long_test) begin
       wait(cycle>=first_dac+f*123776+20000 && first_dac>=0);
     end else wait(dac>=f*123776);repeat(idle_cycles) @(negedge clk);
     reg_read(12,status);reg_read(20,done_axi);
     if(long_test) begin
       $display("LONG_END grid=%0d releases=%0d cp=%0d dac=%0d first=%0d last=%0d status=%08h done32=%0d",taken,release_count,cp,dac,first_dac,last_dac,status,done_axi);
       return;
     end
     check(up_rresp===0 && (status>>16)==16'hd301,"legacy status flags or AXI error");
     check(status[15:0]=={4'd1,f[3:0],f[3:0],f[3:0]} && done_axi===f,"completion counters");
     check(sent==12180 && taken==f*12180 && cp==f*15472 && dac==f*123776 && commit_count==1 && release_count==f && nonzero>0,"burst totals");
     $display("P1_TX copies=%0d commit=%0d releases=%0d grid=%0d cp=%0d dac=%0d first=%0d last=%0d holes=0 nonzero=%0d steady_iq=%0d status=%08h done32=%0d",n,commit_count,release_count,taken,cp,dac,first_dac,last_dac,nonzero,steady_checks,status,done_axi);
   end
 endtask
 initial begin
   $readmemh("grid.hex",ref_grid);
   long_test=$test$plusargs("REPLAY64");
   qualify=$value$plusargs("QUALIFY=%d",qualify_n);
   if($value$plusargs("CAPTURE_IDLE=%d",idle_cycles)) begin
     idle_file=$fopen("idle_bus.rle","w");
     check(idle_file!=0 && idle_cycles>=512,"idle capture setup");
   end
   if(qualify) begin
     iq_file=$fopen("dac.hex","w"); check(iq_file!=0,"open DAC capture");
     run_burst(qualify_n); $fclose(iq_file);
   end else if(long_test) run_burst(64);
   else begin run_burst(0);run_burst(3);end
   if(idle_file!=0) begin
     $fdisplay(idle_file,"END %0d",cycle);
     $fclose(idle_file);
   end
   if(long_test) $display("LONG_TRACE_COMPLETE"); else $display("P1_TX_PASS");$finish;
 end
endmodule
