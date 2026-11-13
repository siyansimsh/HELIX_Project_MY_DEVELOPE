`timescale 1ns/1ps
`include "ASSEMBLY_RESET.vh"
// Three bounded observations, not a claim that independent warm resets are
// session-safe. No C actor/firmware/DMA or RF is attached to these instances.
module legacy_assembly_reset_agent #(parameter integer ID=0)(output reg done=0);
 reg clk=0,rx_clk=0,rf_clk=0,clock_on=1;
 reg resetn=0,rx_resetn=0,rf_resetn=0,logging=0;
 always #3.2 if(clock_on)clk=~clk;
 initial begin #1.1;forever #3.2 if(clock_on)rx_clk=~rx_clk;end
 always #2.0345 if(clock_on)rf_clk=~rf_clk;
 reg [63:0] x_data=64'h0707070707070707;reg [7:0] x_ctrl=8'hff;
 wire [63:0] tx_data;wire [7:0] tx_ctrl;
 reg [63:0] source_data=0;reg source_valid=0,source_last=0;wire source_ready;
 wire [11:0] awaddr,araddr;wire [31:0] wdata,rdata;wire [3:0] wstrb;wire [1:0] bresp,rresp;
 wire awvalid,awready,wvalid,wready,bvalid,bready,arvalid,arready,rvalid,rready;
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) bus(
  .axi_clk(clk),.s_awaddr(awaddr),.s_awvalid(awvalid),.s_awready(awready),.s_wdata(wdata),.s_wstrb(wstrb),.s_wvalid(wvalid),.s_wready(wready),
  .s_bresp(bresp),.s_bvalid(bvalid),.s_bready(bready),.s_araddr(araddr),.s_arvalid(arvalid),.s_arready(arready),.s_rdata(rdata),.s_rresp(rresp),.s_rvalid(rvalid),.s_rready(rready));
 legacy_return_assembly_candidate dut(
  .clk(clk),.rx_clk(rx_clk),.rf_clk(rf_clk),.resetn(resetn),.rx_resetn(rx_resetn),.rf_resetn(rf_resetn),
  .session_cancel(1'b0),.side_info_completed(1'b0),.x_rxd(x_data),.x_rxc(x_ctrl),.x_txd(tx_data),.x_txc(tx_ctrl),
  .hrt_dma_data(64'd0),.hrt_dma_valid(1'b0),.hrt_dma_last(1'b0),.ps_reply_data(32'd0),.ps_reply_valid(1'b0),
  .return_input_data(source_data),.return_input_valid(source_valid),.return_input_last(source_last),.return_input_ready(source_ready),
  .e_ready(1'b1),.ps_ready(1'b1),.rf_ready(1'b1),
  .awaddr(awaddr[4:0]),.awvalid(awvalid),.awready(awready),.wdata(wdata),.wstrb(wstrb),.wvalid(wvalid),.wready(wready),
  .bvalid(bvalid),.bresp(bresp),.bready(bready),.araddr(araddr[4:0]),.arvalid(arvalid),.arready(arready),
  .rvalid(rvalid),.rdata(rdata),.rresp(rresp),.rready(rready));
 integer cycle=0,source_accepted=0,accept_during_rf_reset=0,hre_accepted=0,input_raw_accepted=0;
 integer wire_file,input_file,event_file,out,i,assert_cycle,release_cycle;reg [1:0] response;
 reg [71:0] stimulus[0:`ASSEMBLY_RESET_WORDS-1];
 always @(posedge clk)begin
  cycle=cycle+1;
  if(logging)begin
   $fdisplay(wire_file,"%0d %016h %02h",cycle,tx_data,tx_ctrl);
   if(dut.raw_valid && dut.raw_ready)input_raw_accepted=input_raw_accepted+1;
   if(dut.e_valid)hre_accepted=hre_accepted+1;
  end
 end
 always @(posedge rf_clk)begin
  if(source_valid && source_ready)begin
   source_accepted=source_accepted+1;
   if(!rf_resetn)accept_during_rf_reset=accept_during_rf_reset+1;
   $fdisplay(input_file,"%016h %1h",source_data,source_last);
  end
 end
 task automatic send_word(input integer ordinal);begin
  @(negedge rf_clk);source_data=64'hc01d100000000000+ordinal;source_last=ordinal==3;source_valid=1;
  do @(posedge rf_clk);while(source_ready!==1'b1);
  @(negedge rf_clk);source_valid=0;
 end endtask
 initial begin
  wire_file=$fopen($sformatf("ASSEMBLY_RESET_WIRE_%0d.hex",ID),"w");
  input_file=$fopen($sformatf("ASSEMBLY_RESET_INPUT_%0d.hex",ID),"w");
  event_file=$fopen($sformatf("ASSEMBLY_RESET_EVENTS_%0d.hex",ID),"w");
  repeat(64)@(negedge clk);resetn=1;rx_resetn=1;rf_resetn=1;
  repeat(64)@(negedge clk);logging=1;
  bus.write_reg(0,0,15,0,2,response);if(response)$fatal(1,"resetprobe control response");
  bus.write_reg(4,1,15,0,2,response);if(response)$fatal(1,"resetprobe MSS response");
  bus.write_reg(8,2,15,0,2,response);if(response)$fatal(1,"resetprobe IFG response");
  bus.write_reg(12,4,15,0,2,response);if(response)$fatal(1,"resetprobe TS response");
  bus.write_reg(0,32'h80000000,15,0,2,response);if(response)$fatal(1,"resetprobe trigger response");
  send_word(0);wait(dut.other_completed==1);repeat(16)@(negedge clk);
  if(dut.owner_faults || dut.endpoint_fault)$fatal(1,"resetprobe unhealthy before reset");
  $fdisplay(event_file,"%0d BEFORE %0d %0d %0d",cycle,source_accepted,dut.other_completed,dut.owner_faults);
  if(ID==0)begin
   $readmemh("RESET_RX_FRAME.hex",stimulus,0,`ASSEMBLY_RESET_WORDS-1);
   for(i=0;i<`ASSEMBLY_RESET_WORDS;i=i+1)begin
    @(negedge rx_clk);x_data=stimulus[i][63:0];x_ctrl=stimulus[i][71:64];
    if(i==4)begin rx_resetn=0;assert_cycle=cycle;$fdisplay(event_file,"%0d ASSERT_RX_WORD4 %0d",cycle,i);end
   end
   @(negedge rx_clk);x_data=64'h0707070707070707;x_ctrl=8'hff;
   repeat(12)@(negedge rx_clk);rx_resetn=1;release_cycle=cycle;
  end else if(ID==1)begin
   @(negedge rf_clk);rf_resetn=0;assert_cycle=cycle;source_data=64'hc01d100000000001;source_last=0;source_valid=1;
   $fdisplay(event_file,"%0d ASSERT_RF %0d",cycle,source_accepted);
   repeat(12)begin @(negedge rf_clk);if(source_ready!==1'b0)$fatal(1,"RF reset accepted offered word");end
   rf_resetn=1;release_cycle=cycle;
   do @(posedge rf_clk);while(source_ready!==1'b1);
   @(negedge rf_clk);source_valid=0;
  end else begin
   @(negedge clk);resetn=0;assert_cycle=cycle;$fdisplay(event_file,"%0d ASSERT_UDP %0d",cycle,source_accepted);
   repeat(12)@(negedge clk);resetn=1;release_cycle=cycle;
  end
  $fdisplay(event_file,"%0d RELEASE %0d %0d %0d",cycle,source_accepted,dut.other_completed,dut.owner_faults);
  if(ID!=2)begin
   for(i=(ID==1?2:1);i<4;i=i+1)send_word(i);
   wait(dut.other_completed==4);
  end else begin
   @(negedge rf_clk);source_data=64'hc01d100000000001;source_valid=1;source_last=0;
  end
  repeat(1024)@(negedge clk);
  if(source_accepted!=(ID==2?1:4) || dut.other_completed!=(ID==2?1:4))$fatal(1,"resetprobe bounded accounting");
  if(dut.owner_faults!=(ID==2?1:0) || dut.endpoint_fault || hre_accepted || input_raw_accepted || accept_during_rf_reset)$fatal(1,"resetprobe unexpected boundary state");
  $fdisplay(event_file,"%0d FINAL %0d %0d %0d",cycle,source_accepted,dut.other_completed,dut.owner_faults);
  out=$fopen($sformatf("ASSEMBLY_RESET_%0d.json",ID),"w");
  $fdisplay(out,"{\"case\":%0d,\"source_accepted\":%0d,\"wire_completed\":%0d,\"owner_faults\":%0d,\"endpoint_fault\":%0d,\"hre_accepted\":%0d,\"input_raw_accepted\":%0d,\"accept_during_rf_reset\":%0d,\"assert_cycle\":%0d,\"release_cycle\":%0d}",ID,source_accepted,dut.other_completed,dut.owner_faults,dut.endpoint_fault,hre_accepted,input_raw_accepted,accept_during_rf_reset,assert_cycle,release_cycle);$fclose(out);
  $fclose(wire_file);$fclose(input_file);$fclose(event_file);logging=0;done=1;clock_on=0;
 end
 initial begin repeat(100000)@(posedge clk);if(!done)$fatal(1,"assembly reset probe bounded deadline");end
endmodule
