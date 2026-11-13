`timescale 1ns/1fs
// Fixture only: actual converter/guard and pinned original VHDL slave.
module fcg1_host_case #(parameter ID=0)(output reg failed);
 initial failed=0;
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

 integer target_writes=0,target_reads=0,request=1,request_id,file,scan,kind,offset,value,mode,stalls,strobe,snap=0;
 integer resume_file;
 reg [31:0] reply_data;reg [1:0] reply_resp;
 always @(posedge rf_clk)begin
  if(f_awvalid && f_awready)target_writes=target_writes+1;
  if(f_rvalid && f_rready)target_reads=target_reads+1;
 end
 // Out-of-band fixture clock stimulus remains serviceable while AXI waits.
 always @(negedge ctrl_clk)if(!rf_enable)begin
  resume_file=$fopen($sformatf("CFG_%0d_RESUME",ID),"r");
  if(resume_file)begin $fclose(resume_file);rf_enable=1;end
 end
 task automatic counts;
  integer f;
  begin
   f=$fopen($sformatf("CFG_%0d_COUNTS_%0d.json",ID,snap),"w");snap=snap+1;
   $fdisplay(f,"{\"id\":%0d,\"target_writes\":%0d,\"target_reads\":%0d,\"profile_ready\":%0d,\"data_resetn\":%0d,\"locked\":%0d,\"sealed\":%0d,\"faults\":%0d,\"release_request\":%0d}",ID,target_writes,target_reads,profile_ready,data_resetn,locked,sealed,config_faults,data_release_request);
   $fclose(f);
  end
 endtask
 task automatic abort(input string reason);
  begin failed=1;counts();$fatal(1,"FCG1 Host bridge case %0d: %s",ID,reason);end
 endtask
 // The standard BFM retains its ordinary 512-cycle bound. This deliberate
 // stopped-clock SEAL may stall AW/W as well as B at the real converter, so
 // all three channels have a separate large simulation-only fixture bound.
 task automatic stopped_seal(output [1:0] response);
  integer n,aw_wait,w_wait;reg [1:0] held;reg aw_accepted,w_accepted;
  begin
   fork
    begin
     @(negedge ctrl_clk);bus.s_awaddr=12'd8;bus.s_awvalid=1;aw_wait=0;aw_accepted=0;
     while(!aw_accepted)begin
      @(posedge ctrl_clk);aw_accepted=s_awready;aw_wait=aw_wait+1;
      if(aw_wait>1000000)abort("stopped SEAL AW fixture bound");
     end
     @(negedge ctrl_clk);bus.s_awvalid=0;
    end
    begin
     repeat(3)@(negedge ctrl_clk);bus.s_wdata=1;bus.s_wstrb=4'hf;bus.s_wvalid=1;w_wait=0;w_accepted=0;
     while(!w_accepted)begin
      @(posedge ctrl_clk);w_accepted=s_wready;w_wait=w_wait+1;
      if(w_wait>1000000)abort("stopped SEAL W fixture bound");
     end
     @(negedge ctrl_clk);bus.s_wvalid=0;
    end
   join
   n=0;
   while(!s_bvalid)begin @(negedge ctrl_clk);n=n+1;if(n>1000000)abort("stopped SEAL fixture bound");end
   held=s_bresp;repeat(5)begin @(negedge ctrl_clk);if(!s_bvalid || s_bresp!==held)abort("late B stall changed");end
   response=held;@(negedge ctrl_clk);bus.s_bready=1;
   @(posedge ctrl_clk);if(!s_bvalid)abort("late B disappeared");@(negedge ctrl_clk);bus.s_bready=0;
  end
 endtask
 initial begin
  repeat(16)@(negedge ctrl_clk);cfg_ctrl_resetn=1;cfg_rf_resetn=1;
  repeat(32)@(negedge ctrl_clk);file=$fopen($sformatf("CFG_%0d_READY",ID),"w");$fclose(file);
  forever begin
   file=$fopen($sformatf("CFG_%0d_REQUEST_%06d.hex",ID,request),"r");
   if(file)begin
    scan=$fscanf(file,"%h %h %h %h %h %h %h",request_id,kind,offset,value,mode,stalls,strobe);$fclose(file);
    if(scan!=7 || request_id!=request)abort("invalid immutable Host request");
    reply_data=0;reply_resp=0;
    case(kind)
     1:bus.read_reg(offset[11:0],stalls,reply_data,reply_resp);
     2:if(ID==3 && offset==8)stopped_seal(reply_resp);else bus.write_reg(offset[11:0],value,strobe[3:0],mode,stalls,reply_resp);
     3:case(offset)
      0:rf_enable=0;
      1:data_release_request=1;
      2:begin data_release_request=0;repeat(4)@(negedge rf_clk);data_release_request=1;repeat(5)@(negedge rf_clk);end
      3:begin rf_enable=0;#0.1;cfg_rf_resetn=0;#0.3;cfg_rf_resetn=1;rf_enable=1;repeat(8)@(negedge rf_clk);end
      4:corrupt_read=1;
      5:counts();
      default:abort("unknown fixture-only stimulus");
     endcase
     default:abort("unknown Host operation");
    endcase
    file=$fopen($sformatf("CFG_%0d_REPLY_%06d.hex",ID,request),"w");
    $fdisplay(file,"%08h %08h %08h %08h",request,offset,reply_resp,reply_data);$fclose(file);
    file=$fopen($sformatf("CFG_%0d_REPLY_%06d.ready",ID,request),"w");$fclose(file);request=request+1;
   end
   repeat(16)@(negedge ctrl_clk);
  end
 end
endmodule
module fcg1_host_tb;
 wire [3:0] failures;wire failed=|failures;
 generate for(genvar i=0;i<4;i=i+1)begin:cases fcg1_host_case #(.ID(i)) f(.failed(failures[i]));end endgenerate
endmodule
