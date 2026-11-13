`timescale 1ns/1fs
module fft_config_case #(parameter ID=0)(output reg done,failed);
 initial begin done=0;failed=0;end
 localparam [31:0] CP=176|(144<<9)|(14<<18),BINS=153|(1894<<12);
 reg ctrl_clk=0,rf_clk=0,ctrl_enable=1,rf_enable=1;
 always #5 if(ctrl_enable)ctrl_clk=~ctrl_clk;
 always #2.034505208 if(rf_enable)rf_clk=~rf_clk;
 reg cfg_ctrl_resetn=0,cfg_rf_resetn=0,data_release_request=0,corrupt_read=0,slave_error=0;
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;wire [1:0] s_bresp,s_rresp;
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) bus(.axi_clk(ctrl_clk),.*);
 wire [3:0] f_awaddr,f_araddr,f_wstrb;wire [31:0] f_wdata,f_rdata,raw_rdata,r1,r2,r3;
 wire f_awvalid,f_awready,f_wvalid,f_wready,f_bvalid,f_bready,f_arvalid,f_arready,f_rvalid,f_rready;
 wire [1:0] f_bresp,f_rresp,raw_bresp;
 wire profile_ready,data_resetn,locked,sealed;wire [31:0] config_faults;
 fft_config_bridge dut(.c_awaddr(s_awaddr),.c_araddr(s_araddr),.c_awvalid(s_awvalid),.c_awready(s_awready),.c_wdata(s_wdata),.c_wstrb(s_wstrb),
  .c_wvalid(s_wvalid),.c_wready(s_wready),.c_bresp(s_bresp),.c_bvalid(s_bvalid),.c_bready(s_bready),.c_arvalid(s_arvalid),.c_arready(s_arready),
  .c_rdata(s_rdata),.c_rresp(s_rresp),.c_rvalid(s_rvalid),.c_rready(s_rready),.*);
 // Original pinned VHDL register implementation; injections affect only the
 // returned response wires, never replace the slave with a behavioral model.
 OFDM_DEMOD_AXI_LITE target(.R1(r1),.R2(r2),.R3(r3),.S_AXI_ACLK(rf_clk),.S_AXI_ARESETN(cfg_rf_resetn),
  .S_AXI_AWADDR(f_awaddr),.S_AXI_AWPROT(3'd0),.S_AXI_AWVALID(f_awvalid),.S_AXI_AWREADY(f_awready),
  .S_AXI_WDATA(f_wdata),.S_AXI_WSTRB(f_wstrb),.S_AXI_WVALID(f_wvalid),.S_AXI_WREADY(f_wready),.S_AXI_BRESP(raw_bresp),.S_AXI_BVALID(f_bvalid),.S_AXI_BREADY(f_bready),
  .S_AXI_ARADDR(f_araddr),.S_AXI_ARPROT(3'd0),.S_AXI_ARVALID(f_arvalid),.S_AXI_ARREADY(f_arready),.S_AXI_RDATA(raw_rdata),.S_AXI_RRESP(f_rresp),.S_AXI_RVALID(f_rvalid),.S_AXI_RREADY(f_rready));
 assign f_rdata=raw_rdata ^ (corrupt_read ? 32'd1:32'd0);
 assign f_bresp=slave_error ? 2'd2:raw_bresp;
 integer target_writes=0,target_reads=0,file,n;reg [31:0] value;reg [1:0] response;
 always @(posedge rf_clk)begin
  if(f_awvalid && f_awready)target_writes=target_writes+1;
  if(f_rvalid && f_rready)target_reads=target_reads+1;
 end
 task check(input ok,input string reason);begin if(ok!==1'b1)begin failed=1;$fatal(1,"FCG1 case %0d: %s",ID,reason);end end endtask
 task configure;
  begin
   bus.write_reg(0,CP,15,1,11,response);check(response==0 && r1==CP,"CP AW before W / B stalls");
   bus.write_reg(4,BINS,15,2,13,response);check(response==0 && r2==BINS,"bins W before AW / B stalls");
  end
 endtask
 task seal;
  begin bus.write_reg(8,1,15,0,9,response);check(response==0 && profile_ready && locked && sealed,"SEAL");end
 endtask
 initial begin
  repeat(16)@(negedge ctrl_clk);cfg_ctrl_resetn=1;cfg_rf_resetn=1;
  repeat(32)@(negedge ctrl_clk);check(!profile_ready && !data_resetn && config_faults==0,"initial qualification");
  if(ID==0)begin
   configure();bus.read_reg(0,17,value,response);check(response==0 && value==CP,"actual CP read / R stalls");
   bus.read_reg(4,19,value,response);check(response==0 && value==BINS,"actual bins read / R stalls");
   check(!profile_ready && !data_resetn,"unsealed release");seal();
   check(target_reads==4 && target_writes==2 && !data_resetn,"SEAL did not read actual slave twice");
   bus.write_reg('hffc,32'hdeadbeef,0,2,7,response);check(response==0 && config_faults==0 && target_writes==2,"zero strobe no-op");
   @(negedge rf_clk);data_release_request=1;
   repeat(2)begin @(posedge rf_clk);#0.000001;check(!data_resetn,"release before three edges");end
   @(posedge rf_clk);#0.000001;check(data_resetn,"three-edge reset release");
   @(negedge rf_clk);data_release_request=0;#0.000001;check(!data_resetn && profile_ready,"quiet data reset invalidated config");
   repeat(8)@(negedge rf_clk);data_release_request=1;repeat(8)@(negedge rf_clk);check(data_resetn && config_faults==0,"quiet data reset failed to resume");
  end else if(ID==1)begin
   bus.write_reg(0,CP^1,15,0,3,response);check(response==2 && config_faults==4 && r1==0,"wrong profile forwarded");
  end else if(ID==2)begin
   bus.write_reg(0,CP,7,0,3,response);check(response==2 && config_faults==2 && r1==0,"partial strobe forwarded");
  end else if(ID==3)begin
   bus.write_reg(8,1,15,0,3,response);check(response==2 && locked && config_faults==8 && target_reads==0,"early seal");
  end else if(ID==4)begin
   bus.write_reg('h100,CP,15,0,3,response);check(response==2 && config_faults==1 && target_writes==0,"high address alias");
  end else if(ID==5)begin
   configure();seal();data_release_request=1;repeat(10)@(negedge rf_clk);
   @(negedge ctrl_clk);ctrl_enable=0;#0.1;cfg_ctrl_resetn=0;#0.3;cfg_ctrl_resetn=1;
   repeat(12)@(negedge rf_clk);check(config_faults==32 && !profile_ready && !data_resetn && dut.guard.ctrl_reset_event,"short stopped-control reset lost");
   ctrl_enable=1;repeat(20)@(negedge ctrl_clk);
  end else if(ID==6)begin
   configure();seal();data_release_request=1;repeat(10)@(negedge rf_clk);
   @(negedge rf_clk);rf_enable=0;#0.1;cfg_rf_resetn=0;#0.3;cfg_rf_resetn=1;#0.001;
   check(dut.guard.rf_reset_event && !profile_ready && !data_resetn,"short stopped-RF reset lost");
   repeat(20)@(negedge ctrl_clk);check(!profile_ready && !data_resetn,"stopped RF invented release");
   rf_enable=1;repeat(20)@(negedge rf_clk);check(config_faults==32,"RF reset did not persist");
  end else if(ID==7)begin
   configure();corrupt_read=1;bus.write_reg(8,1,15,0,3,response);
   check(response==2 && locked && !sealed && config_faults==128 && target_reads==1,"corrupt readback sealed");
  end else if(ID==8)begin
   @(negedge rf_clk);rf_enable=0;
   fork
    begin bus.write_reg(0,CP,15,1,4,response);check(response==0,"same write did not resume");end
    begin repeat(30)@(negedge ctrl_clk);check(!s_bvalid && target_writes==0 && !profile_ready,"stopped RF invented write completion");rf_enable=1;end
   join
   check(target_writes==1 && r1==CP,"write duplicated after clock resume");
   bus.write_reg(4,BINS,15,2,4,response);check(response==0,"second write");
   fork
    seal();
    begin wait(dut.guard.state==7);@(negedge rf_clk);rf_enable=0;
     repeat(30)@(negedge ctrl_clk);check(!s_bvalid && !profile_ready && !data_resetn,"stopped readback invented SEAL completion");rf_enable=1;end
   join
   check(target_reads==2 && target_writes==2,"resumed seal denominator");
  end else if(ID==9)begin
   configure();seal();bus.write_reg(0,CP,15,0,5,response);
   check(response==2 && config_faults==16 && !profile_ready && target_writes==2,"postseal same-value write accepted");
  end else if(ID==10)begin
   data_release_request=1;bus.write_reg(0,CP,15,0,5,response);
   check(response==2 && config_faults==8 && !data_resetn && target_writes==0,"unsafe configuration order");
  end else if(ID==11)begin
   slave_error=1;bus.write_reg(0,CP,15,0,3,response);
   check(response==2 && config_faults==64 && r1==CP && !dut.guard.seen_cp,"downstream SLVERR hidden");
  end else if(ID==12)begin
   bus.read_reg('h100,5,value,response);check(response==2 && config_faults==1 && target_reads==0,"read address alias");
  end else if(ID==13)begin
   configure();seal();@(negedge rf_clk);rf_enable=0;
   @(negedge ctrl_clk);#0.1;cfg_ctrl_resetn=0;#0.3;cfg_ctrl_resetn=1;
   repeat(20)@(negedge ctrl_clk);check(dut.guard.ctrl_reset_event && config_faults==0,"RF-domain reset observation invented without an edge");
   rf_enable=1;repeat(20)@(negedge rf_clk);check(config_faults==32 && !profile_ready,"control reset lost across RF clock stop");
  end
  if(ID!=0 && ID!=8)begin
   data_release_request=0;bus.write_reg(0,CP,15,0,2,response);check(response==2 && !profile_ready && !data_resetn,"fault auto-healed");
  end
  bus.read_reg(20,3,value,response);check(response==0 && value==32'h46434731,"FCG1 magic");
  bus.read_reg(16,3,value,response);check(response==0 && value==config_faults,"retained fault readback");
  file=$fopen($sformatf("FFT_CFG_%0d.json",ID),"w");
  $fdisplay(file,"{\"case\":%0d,\"target_writes\":%0d,\"target_reads\":%0d,\"faults\":%0d,\"locked\":%0d,\"sealed\":%0d,\"profile_ready\":%0d,\"data_resetn\":%0d}",ID,target_writes,target_reads,config_faults,locked,sealed,profile_ready,data_resetn);$fclose(file);
  done=1;$display("PASS fft_config_case_%0d",ID);
 end
endmodule

module fft_config_tb;
 wire [13:0] complete,errors;
 genvar i;generate for(i=0;i<14;i=i+1)begin:cases fft_config_case #(.ID(i)) f(complete[i],errors[i]);end endgenerate
 wire done=&complete,failed=|errors;
 initial begin wait(done);$display("RESULT PASS fft_config_tb");$finish;end
 initial begin #200000;$fatal(1,"FFT configuration deadline");end
endmodule
