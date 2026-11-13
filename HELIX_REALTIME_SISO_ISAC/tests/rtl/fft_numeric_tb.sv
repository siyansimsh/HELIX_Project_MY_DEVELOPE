`timescale 1ns/1fs
// Read-only internal stage probes; all datapath RTL remains pinned original.
module fft_numeric_tb;
 reg clk=0;always #2.034505208 clk=~clk;
 reg rf_resetn=0,axi_resetn=0,global_start=1;
 reg [31:0] din_re=0,din_im=0;reg din_valid=0,din_last=0;
 wire in_re_ready,in_im_ready;
 wire [11:0] count_sc;wire [4:0] count_symbol;
 wire fifo_error,marker,rv,iv,rl,il;wire [31:0] re_data,im_data;wire [3:0] rk,ik;
 wire [11:0] awaddr,araddr;wire awvalid,awready,wvalid,wready,bvalid,bready,arvalid,arready,rvalid,rready;
 wire [31:0] wdata,rdata;wire [3:0] wstrb;wire [1:0] bresp,rresp;
 OFDM_demod_TOP_v3_wrp reference (
  .GlobalStart(global_start),.countSCOut(count_sc),.countOFDMOut(count_symbol),.fifoErrorOut(fifo_error),.triggerOut(marker),
  .s00_axi_aclk(clk),.s00_axi_aresetn(axi_resetn),.s00_axi_awaddr(awaddr[3:0]),.s00_axi_awprot(3'd0),.s00_axi_awvalid(awvalid),.s00_axi_awready(awready),
  .s00_axi_wdata(wdata),.s00_axi_wstrb(wstrb),.s00_axi_wvalid(wvalid),.s00_axi_wready(wready),.s00_axi_bresp(bresp),.s00_axi_bvalid(bvalid),.s00_axi_bready(bready),
  .s00_axi_araddr(araddr[3:0]),.s00_axi_arprot(3'd0),.s00_axi_arvalid(arvalid),.s00_axi_arready(arready),.s00_axi_rdata(rdata),.s00_axi_rresp(rresp),.s00_axi_rvalid(rvalid),.s00_axi_rready(rready),
  .s00_axis_aclk(clk),.s00_axis_aresetn(rf_resetn),.s00_axis_tready(in_re_ready),.s00_axis_tdata(din_re),.s00_axis_tkeep(4'hf),.s00_axis_tlast(din_last),.s00_axis_tvalid(din_valid),
  .s01_axis_aclk(clk),.s01_axis_aresetn(rf_resetn),.s01_axis_tready(in_im_ready),.s01_axis_tdata(din_im),.s01_axis_tkeep(4'hf),.s01_axis_tlast(din_last),.s01_axis_tvalid(din_valid),
  .m00_axis_aclk(clk),.m00_axis_aresetn(rf_resetn),.m00_axis_tvalid(rv),.m00_axis_tdata(re_data),.m00_axis_tkeep(rk),.m00_axis_tlast(rl),.m00_axis_tready(1'b1),
  .m01_axis_aclk(clk),.m01_axis_aresetn(rf_resetn),.m01_axis_tvalid(iv),.m01_axis_tdata(im_data),.m01_axis_tkeep(ik),.m01_axis_tlast(il),.m01_axis_tready(1'b1));
 isq_register_bfm bus(.axi_clk(clk),.s_awaddr(awaddr),.s_awvalid(awvalid),.s_awready(awready),.s_wdata(wdata),.s_wstrb(wstrb),.s_wvalid(wvalid),.s_wready(wready),
  .s_bresp(bresp),.s_bvalid(bvalid),.s_bready(bready),.s_araddr(araddr),.s_arvalid(arvalid),.s_arready(arready),.s_rdata(rdata),.s_rresp(rresp),.s_rvalid(rvalid),.s_rready(rready));

 reg core_reset=1,core_valid=0;reg [31:0] core_re=0,core_im=0;
 wire [53:0] core_out_re,core_out_im;wire core_out_valid,core_start,core_end;
 FFT_HDL_Optimized_Streaming core(.clk(clk),.reset(core_reset),.DataIn_re(core_re),.DataIn_im(core_im),.ValidIn(core_valid),
  .DataOut_re(core_out_re),.DataOut_im(core_out_im),.ValidOut(core_out_valid),.startOut(core_start),.endOut(core_end));
 wire wrap_fft_valid=reference.b1.b2_validIn;
 wire [31:0] wrap_fft_re=reference.b1.b2_dataIn_re,wrap_fft_im=reference.b1.b2_dataIn_im;
 wire wrap_core_valid=reference.b1.b2_validOut;
 wire [53:0] wrap_core_re=reference.b1.b2_dataOut_re,wrap_core_im=reference.b1.b2_dataOut_im;
 wire shift_valid=reference.b1.b3_validOut;
 wire [31:0] shift_re=reference.b1.b3_dataOut_re,shift_im=reference.b1.b3_dataOut_im;
 reg [63:0] slot_words[0:15359],core_words[0:14335];
 integer fcore,fin,fout,fshift,fgrid,summary,cycles=0,ncore=0,nin=0,nout=0,nshift=0,ngrid=0,nslot=0,ncorein=0;
 reg done=0,failed=0,slot_done=0,core_done=0;reg [31:0] value;reg [1:0] response;
 task automatic check(input ok,input string reason);begin if(ok!==1'b1)begin failed=1;$fatal(1,"numeric probe: %s",reason);end end endtask
 initial begin
  $readmemh("SLOT_INPUT.hex",slot_words);$readmemh("CORE_INPUT.hex",core_words);
  fcore=$fopen("CORE_OUTPUT.hex","w");fin=$fopen("WRAP_FFT_INPUT.hex","w");fout=$fopen("WRAP_FFT_OUTPUT.hex","w");
  fshift=$fopen("SHIFT_OUTPUT.hex","w");fgrid=$fopen("GRID_OUTPUT.hex","w");
  repeat(16)@(negedge clk);axi_resetn=1;
  bus.write_reg(0,176|(144<<9)|(14<<18),15,1,2,response);check(response==0,"R1 response");
  bus.write_reg(4,153|(1894<<12),15,2,2,response);check(response==0,"R2 response");
  bus.read_reg(0,2,value,response);check(response==0 && value==(176|(144<<9)|(14<<18)),"R1 readback");
  bus.read_reg(4,2,value,response);check(response==0 && value==(153|(1894<<12)),"R2 readback");
  repeat(32)@(negedge clk);rf_resetn=1;core_reset=0;
 end
 initial begin
  wait(rf_resetn);repeat(16)@(negedge clk);
  for(integer i=0;i<15360;i=i+1)begin
   @(negedge clk);din_re=slot_words[i][31:0];din_im=slot_words[i][63:32];din_valid=1;din_last=i==15359;
   @(negedge clk);din_valid=0;din_last=0;din_re[0]=0;din_re[16]=0;repeat(6)@(negedge clk);
  end
  slot_done=1;
 end
 initial begin
  wait(rf_resetn);repeat(16)@(negedge clk);
  for(integer i=0;i<14336;i=i+1)begin
   @(negedge clk);core_re=core_words[i][31:0];core_im=core_words[i][63:32];core_valid=1;
   @(negedge clk);core_valid=0;repeat(6)@(negedge clk);
  end
  core_done=1;
 end
 always @(posedge clk)begin
  cycles=cycles+1;
  if(rf_resetn)begin
   check(!fifo_error,"wrapper FIFO fault");
   if(din_valid)begin check(in_re_ready && in_im_ready,"input ready");nslot=nslot+1;end
   if(core_valid)ncorein=ncorein+1;
   if(core_out_valid)begin $fdisplay(fcore,"%0d %014h %014h %1h %1h",ncore,core_out_re,core_out_im,core_start,core_end);ncore=ncore+1;end
   if(wrap_fft_valid)begin $fdisplay(fin,"%0d %08h %08h",nin,wrap_fft_re,wrap_fft_im);nin=nin+1;end
   if(wrap_core_valid)begin $fdisplay(fout,"%0d %014h %014h",nout,wrap_core_re,wrap_core_im);nout=nout+1;end
   if(shift_valid)begin $fdisplay(fshift,"%0d %08h %08h",nshift,shift_re,shift_im);nshift=nshift+1;end
   if(rv)begin
    check(iv && rk==15 && ik==15 && count_sc==ngrid%870+1 && count_symbol==ngrid/870+1,"grid geometry");
    check(marker==(ngrid==0) && rl==(ngrid==12179) && il==rl,"grid markers");
    $fdisplay(fgrid,"%0d %08h %08h",ngrid,re_data,im_data);ngrid=ngrid+1;
   end
  end
 end
 initial begin
  wait(slot_done && core_done && ncore>=14336 && ngrid>=12180);repeat(2048)@(negedge clk);
  check(ncore==14336 && nin==14336 && nout==14336 && nshift==14336 && ngrid==12180 && nslot==15360 && ncorein==14336,"denominators");
  summary=$fopen("NUMERIC_COUNTS.json","w");
  $fdisplay(summary,"{\"core_words\":%0d,\"wrapper_fft_inputs\":%0d,\"wrapper_fft_outputs\":%0d,\"shift_words\":%0d,\"grid_words\":%0d,\"slot_input_words\":%0d,\"core_input_words\":%0d}",ncore,nin,nout,nshift,ngrid,nslot,ncorein);$fclose(summary);
  $fclose(fcore);$fclose(fin);$fclose(fout);$fclose(fshift);$fclose(fgrid);done=1;
  $display("RESULT PASS fft_numeric_tb_denominators");$finish;
 end
 initial begin #2000000;failed=1;$fatal(1,"numeric simulation deadline");end
endmodule
