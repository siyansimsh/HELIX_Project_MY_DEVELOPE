`timescale 1ps/1ps
// Static primary TX7.2x route, not the vendor crossbar or a deployed topology.
module tx72_dsp_path(
 input wire clk,ctrl_clk,resetn,ctrl_resetn,observe_clock,
 input wire [63:0] s_data,input wire s_valid,s_last,output wire s_ready,
 output wire commit_event,release_event,start_event,complete_event,
 output wire [31:0] status_rf,output wire [63:0] grid_words,ofdm_words,dac_words
);
 wire [11:0] awaddr[0:1],araddr[0:1];
 wire [31:0] wdata[0:1],rdata[0:1];wire [3:0] wstrb[0:1];
 wire [1:0] bresp[0:1],rresp[0:1];
 wire [1:0] awvalid,awready,wvalid,wready,bvalid,bready,arvalid,arready,rvalid,rready;
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) ofdm_bus(.axi_clk(ctrl_clk),
 .s_awaddr(awaddr[0]),.s_awvalid(awvalid[0]),.s_awready(awready[0]),.s_wdata(wdata[0]),.s_wstrb(wstrb[0]),.s_wvalid(wvalid[0]),.s_wready(wready[0]),
 .s_bresp(bresp[0]),.s_bvalid(bvalid[0]),.s_bready(bready[0]),.s_araddr(araddr[0]),.s_arvalid(arvalid[0]),.s_arready(arready[0]),.s_rdata(rdata[0]),.s_rresp(rresp[0]),.s_rvalid(rvalid[0]),.s_rready(rready[0]));
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) up_bus(.axi_clk(ctrl_clk),
 .s_awaddr(awaddr[1]),.s_awvalid(awvalid[1]),.s_awready(awready[1]),.s_wdata(wdata[1]),.s_wstrb(wstrb[1]),.s_wvalid(wvalid[1]),.s_wready(wready[1]),
 .s_bresp(bresp[1]),.s_bvalid(bvalid[1]),.s_bready(bready[1]),.s_araddr(araddr[1]),.s_arvalid(arvalid[1]),.s_arready(arready[1]),.s_rdata(rdata[1]),.s_rresp(rresp[1]),.s_rvalid(rvalid[1]),.s_rready(rready[1]));
 wire [63:0] admitted_data,admitted_frames,buffer_data,ofdm_data,dac_data;
 wire [7:0] admitted_keep,ofdm_keep,dac_keep;
 wire admitted_valid,admitted_last,admission_active,admission_aborted,buffer_ready,buffer_valid,buffer_last,buffer_empty;
 wire p3_permit,p3_collecting,p3_fault;wire [2:0] p3_fault_code;
 wire ofdm_ready,ofdm_valid,ofdm_last,ofdm_trigger,ofdm_busy,up_ready,up_busy,dac_valid,dac_last,dac_trigger;
 helix_p3_grid_admission admission(.clk(clk),.resetn(resetn),.p3_busy(up_busy),.p3_permit(p3_permit),
 .s_data(s_data),.s_keep(8'hff),.s_valid(s_valid),.s_last(s_last),.s_ready(s_ready),
 .m_data(admitted_data),.m_keep(admitted_keep),.m_valid(admitted_valid),.m_last(admitted_last),.m_ready(buffer_ready),
 .frame_active(admission_active),.aborted(admission_aborted),.admitted_frames(admitted_frames));
 tx_buffer_top buffer_dut(.aclk(clk),.aresetn(resetn),.p3_permit(p3_permit),.p3_collecting(p3_collecting),
 .p3_commit(commit_event),.p3_release(release_event),.p3_frame_fault(p3_fault),.p3_fault_code(p3_fault_code),.prog_empty(buffer_empty),
 .s00_axis_tdata(admitted_data),.s00_axis_tlast(admitted_last),.s00_axis_tvalid(admitted_valid),.s00_axis_tready(buffer_ready),
 .m00_axis_tdata(buffer_data),.m00_axis_tlast(buffer_last),.m00_axis_tvalid(buffer_valid),.m00_axis_tready(ofdm_ready));
 OFDM_mod_top_wrp ofdm_dut(.aclk(clk),.aresetn(resetn),.s00_axi_aclk(ctrl_clk),.s00_axi_aresetn(ctrl_resetn),
 .s00_axi_awaddr(awaddr[0][3:0]),.s00_axi_awprot(3'd0),.s00_axi_awvalid(awvalid[0]),.s00_axi_awready(awready[0]),
 .s00_axi_wdata(wdata[0]),.s00_axi_wstrb(wstrb[0]),.s00_axi_wvalid(wvalid[0]),.s00_axi_wready(wready[0]),
 .s00_axi_bresp(bresp[0]),.s00_axi_bvalid(bvalid[0]),.s00_axi_bready(bready[0]),
 .s00_axi_araddr(araddr[0][3:0]),.s00_axi_arprot(3'd0),.s00_axi_arvalid(arvalid[0]),.s00_axi_arready(arready[0]),.s00_axi_rdata(rdata[0]),.s00_axi_rresp(rresp[0]),.s00_axi_rvalid(rvalid[0]),.s00_axi_rready(rready[0]),
 .triggerIn(1'b1),.s00_axis_tready(ofdm_ready),.s00_axis_tdata(buffer_data),.s00_axis_tkeep(8'hff),.s00_axis_tlast(buffer_last),.s00_axis_tvalid(buffer_valid),
 .triggerOut(ofdm_trigger),.busyOut(ofdm_busy),.m00_axis_tvalid(ofdm_valid),.m00_axis_tdata(ofdm_data),.m00_axis_tkeep(ofdm_keep),.m00_axis_tlast(ofdm_last),.m00_axis_tready(up_ready));
 TxUpsampleIFS_top_wrp_exported up_dut(.aclk(clk),.aresetn(resetn),.s00_axi_aclk(ctrl_clk),.s00_axi_aresetn(ctrl_resetn),
 .s00_axi_awaddr(awaddr[1][3:0]),.s00_axi_awvalid(awvalid[1]),.s00_axi_awready(awready[1]),.s00_axi_wdata(wdata[1]),.s00_axi_wstrb(wstrb[1]),.s00_axi_wvalid(wvalid[1]),.s00_axi_wready(wready[1]),
 .s00_axi_bresp(bresp[1]),.s00_axi_bvalid(bvalid[1]),.s00_axi_bready(bready[1]),.s00_axi_araddr(araddr[1][3:0]),.s00_axi_arvalid(arvalid[1]),.s00_axi_arready(arready[1]),.s00_axi_rdata(rdata[1]),.s00_axi_rresp(rresp[1]),.s00_axi_rvalid(rvalid[1]),.s00_axi_rready(rready[1]),
 .triggerIn(ofdm_valid),.s00_axis_tready(up_ready),.s00_axis_tdata(ofdm_data),.s00_axis_tkeep(ofdm_keep),.s00_axis_tlast(ofdm_last),.s00_axis_tvalid(ofdm_valid),
 .triggerOut(dac_trigger),.busyOut(up_busy),.m00_axis_tvalid(dac_valid),.m00_axis_tdata(dac_data),.m00_axis_tkeep(dac_keep),.m00_axis_tlast(dac_last),.m00_axis_tready(1'b1),
 .p3_permit(p3_permit),.p3_collecting(p3_collecting),.p3_commit(commit_event),.p3_release(release_event),.p3_frame_fault(p3_fault),.p3_fault_code(p3_fault_code),
 .p3_status_rf_export(status_rf),.p3_start_event_export(start_event),.p3_complete_event_export(complete_event));
 reg [63:0] grids=0,ofdms=0,dacs=0;assign grid_words=grids;assign ofdm_words=ofdms;assign dac_words=dacs;
 longint cycles=0;time previous_edge=0;reg clock_observed=0;
 integer gf,of,df,ev,fi,fo,fs,cp;
 initial begin
  gf=$fopen("TX_GRID.tsv","w");of=$fopen("TX_OFDM.tsv","w");df=$fopen("TX_DAC.tsv","w");ev=$fopen("TX_EVENTS.tsv","w");
  fi=$fopen("TX_IFFT_INPUT.tsv","w");fo=$fopen("TX_IFFT_OUTPUT.tsv","w");fs=$fopen("TX_SCALED.tsv","w");cp=$fopen("TX_CP.tsv","w");
 end
 task check(input ok,input string why);integer ef;begin if(ok!==1'b1)begin
  ef=$fopen("TX_SIM_FAILED.txt","w");$fdisplay(ef,"%s",why);$fclose(ef);
  $fatal(1,"TX72 DSP %s cycle%0d grid%0d ofdm%0d dac%0d status%08h",why,cycles,grids,ofdms,dacs,status_rf);
 end end endtask
 always @(posedge clk)begin
  cycles=cycles+1;
  if(observe_clock)begin
   if(clock_observed)check($time-previous_edge==4069,"RF clock paused or period changed during DSP");
   previous_edge=$time;clock_observed=1;
  end
  if(resetn)begin
   check(!p3_fault && !admission_aborted && status_rf[23:18]==0,"original P3 monitor and admission healthy");
   if(s_valid&&s_ready)begin
    check(!$isunknown({s_data,s_last})&&s_last==(grids%12180==12179),"primary full-grid input LAST/known data");
    $fdisplay(gf,"%016h ff %1h 0 %0d",s_data,s_last,cycles);grids=grids+1;
   end
   if(ofdm_valid&&up_ready)begin
    check(!$isunknown({ofdm_data,ofdm_keep,ofdm_last})&&ofdm_keep==255&&ofdm_last==(ofdms%15472==15471),"original OFDM full CP output");
    $fdisplay(of,"%016h %02h %1h %1h %0d",ofdm_data,ofdm_keep,ofdm_last,ofdm_trigger,cycles);ofdms=ofdms+1;
   end
   if(dac_valid)begin
    check(!$isunknown({dac_data,dac_keep,dac_last})&&dac_keep==255,"DAC accepted word known");
    $fdisplay(df,"%016h %02h %1h %1h %0d",dac_data,dac_keep,dac_last,dac_trigger,cycles);dacs=dacs+1;
   end
   if(commit_event||release_event||start_event||complete_event||dac_trigger||dac_last)
    $fdisplay(ev,"%0d %08h %1h %1h %1h %1h %1h %1h %0d",cycles,status_rf,commit_event,release_event,start_event,complete_event,dac_trigger,dac_last,dacs);
   if(ofdm_dut.b2.b6_validOut)$fdisplay(fi,"%08h %08h",ofdm_dut.b2.b6_dataOut_re,ofdm_dut.b2.b6_dataOut_im);
   if(ofdm_dut.b2.fftOutValid)$fdisplay(fo,"%014h %014h",ofdm_dut.b2.fftOut_re,ofdm_dut.b2.fftOut_im);
   if(ofdm_dut.b2.b0_validOut)$fdisplay(fs,"%08h %08h",ofdm_dut.b2.b0_dataOut_re,ofdm_dut.b2.b0_dataOut_im);
   if(ofdm_dut.b2.b3_validOut)$fdisplay(cp,"%08h %08h %1h",ofdm_dut.b2.b3_dataOut_re,ofdm_dut.b2.b3_dataOut_im,ofdm_dut.b2.b3_last);
  end
 end
 task flush;begin $fflush(gf);$fflush(of);$fflush(df);$fflush(ev);$fflush(fi);$fflush(fo);$fflush(fs);$fflush(cp);end endtask
endmodule
