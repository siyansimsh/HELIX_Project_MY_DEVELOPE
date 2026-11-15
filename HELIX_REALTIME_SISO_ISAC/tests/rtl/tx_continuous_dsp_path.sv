`timescale 1ps/1ps
`default_nettype none
// Full-size digital integration fixture. BFMs/logs are simulation-only.
module tx_continuous_dsp_path(
 input wire clk,ctrl_clk,resetn,ctrl_resetn,observe_clock,
 input wire [63:0] s_data,input wire s_valid,s_last,output wire s_ready,
 output wire commit_event,release_event,start_event,complete_event,
 output wire [31:0] status_rf,output wire [63:0] grid_words,ofdm_words,dac_words
);
 wire [11:0] c_awaddr,c_araddr,t_awaddr,t_araddr;
 wire [31:0] c_wdata,c_rdata,t_wdata,t_rdata;wire [3:0] c_wstrb,t_wstrb;
 wire c_awvalid,c_awready,c_wvalid,c_wready,c_bvalid,c_bready,c_arvalid,c_arready,c_rvalid,c_rready;
 wire t_awvalid,t_awready,t_wvalid,t_wready,t_bvalid,t_bready,t_arvalid,t_arready,t_rvalid,t_rready;
 wire [1:0] c_bresp,c_rresp,t_bresp,t_rresp;
 isq_register_bfm #(.SINGLE_OUTSTANDING(0))profile_bus(.axi_clk(ctrl_clk),
.s_awaddr(c_awaddr),.s_araddr(c_araddr),.s_awvalid(c_awvalid),.s_awready(c_awready),.s_wdata(c_wdata),.s_wstrb(c_wstrb),.s_wvalid(c_wvalid),.s_wready(c_wready),.s_bresp(c_bresp),.s_bvalid(c_bvalid),.s_bready(c_bready),.s_arvalid(c_arvalid),.s_arready(c_arready),.s_rdata(c_rdata),.s_rresp(c_rresp),.s_rvalid(c_rvalid),.s_rready(c_rready));
 isq_register_bfm #(.SINGLE_OUTSTANDING(1))command_bus(.axi_clk(ctrl_clk),
.s_awaddr(t_awaddr),.s_araddr(t_araddr),.s_awvalid(t_awvalid),.s_awready(t_awready),.s_wdata(t_wdata),.s_wstrb(t_wstrb),.s_wvalid(t_wvalid),.s_wready(t_wready),.s_bresp(t_bresp),.s_bvalid(t_bvalid),.s_bready(t_bready),.s_arvalid(t_arvalid),.s_arready(t_arready),.s_rdata(t_rdata),.s_rresp(t_rresp),.s_rvalid(t_rvalid),.s_rready(t_rready));
 wire [3:0] f_awaddr,f_araddr,f_wstrb;wire [31:0] f_wdata;
 wire [1:0] f_awvalid,f_awready,f_wvalid,f_wready,f_bvalid,f_bready,f_arvalid,f_arready,f_rvalid,f_rready;
 wire [3:0] f_bresp,f_rresp;wire [63:0] f_rdata;
 wire [63:0] admitted_data,buffer_data,ofdm_data,dac_data,profile_version;
 wire [7:0] admitted_keep,ofdm_keep,dac_keep;
 wire admitted_valid,admitted_last,buffer_ready,buffer_valid,buffer_last,buffer_collecting,buffer_fault;
 wire [1:0] buffer_committed_banks;
 wire [2:0] buffer_fault_code;
 wire ofdm_ready,ofdm_valid,ofdm_last,ofdm_trigger,ofdm_busy,up_ready,dac_valid,dac_last,dac_trigger,starvation;
 wire permit,owner_busy,profile_ready,locked,sealed,bank_valid,command_fault;wire [1:0] credits;
 wire [31:0] profile_faults,frontend_faults,legacy_arm;wire [1407:0] bank_words;
 tx_register_candidate tx_owner(.ctrl_clk(ctrl_clk),.ctrl_resetn(ctrl_resetn),.rf_clk(clk),.rf_resetn(resetn),
 .cfg_ctrl_resetn(ctrl_resetn),.cfg_rf_resetn(resetn),.axi_resetn(ctrl_resetn),
 .datapath_busy(ofdm_busy||buffer_valid||ofdm_valid||dac_valid),
.c_awaddr(c_awaddr),.c_araddr(c_araddr),.c_awvalid(c_awvalid),.c_awready(c_awready),.c_wdata(c_wdata),.c_wstrb(c_wstrb),.c_wvalid(c_wvalid),.c_wready(c_wready),.c_bresp(c_bresp),.c_bvalid(c_bvalid),.c_bready(c_bready),.c_arvalid(c_arvalid),.c_arready(c_arready),.c_rdata(c_rdata),.c_rresp(c_rresp),.c_rvalid(c_rvalid),.c_rready(c_rready),
.t_awaddr(t_awaddr),.t_araddr(t_araddr),.t_awvalid(t_awvalid),.t_awready(t_awready),.t_wdata(t_wdata),.t_wstrb(t_wstrb),.t_wvalid(t_wvalid),.t_wready(t_wready),.t_bresp(t_bresp),.t_bvalid(t_bvalid),.t_bready(t_bready),.t_arvalid(t_arvalid),.t_arready(t_arready),.t_rdata(t_rdata),.t_rresp(t_rresp),.t_rvalid(t_rvalid),.t_rready(t_rready),
.f_awaddr(f_awaddr),.f_araddr(f_araddr),.f_wdata(f_wdata),.f_wstrb(f_wstrb),.f_awvalid(f_awvalid),.f_awready(f_awready),.f_wvalid(f_wvalid),.f_wready(f_wready),.f_bresp(f_bresp),.f_bvalid(f_bvalid),.f_bready(f_bready),.f_arvalid(f_arvalid),.f_arready(f_arready),.f_rdata(f_rdata),.f_rresp(f_rresp),.f_rvalid(f_rvalid),.f_rready(f_rready),
 .profile_ready(profile_ready),.profile_version(profile_version),.locked(locked),.sealed(sealed),.faults(profile_faults),
 .bank_valid(bank_valid),.command_fault(command_fault),.bank_words(bank_words),.frontend_faults(frontend_faults),
 .s_data(s_data),.s_keep(8'hff),.s_valid(s_valid),.s_last(s_last),.s_ready(s_ready),
 .m_data(admitted_data),.m_keep(admitted_keep),.m_valid(admitted_valid),.m_last(admitted_last),.m_ready(buffer_ready),
 .grid_commit(commit_event),.grid_release(release_event),.frame_fault(buffer_fault),.starvation(starvation),
 .cp_valid(ofdm_valid),.cp_ready(up_ready),.cp_last(ofdm_last),.out_valid(dac_valid),.out_ready(1'b1),
 .permit(permit),.busy(owner_busy),.credits(credits));
 tx_continuous_grid_buffer buffer_dut(.clk(clk),.resetn(resetn),.permit(permit),.collecting(buffer_collecting),
 .grid_commit(commit_event),.grid_release(release_event),.frame_fault(buffer_fault),.fault_code(buffer_fault_code),.committed_banks(buffer_committed_banks),
 .s_data(admitted_data),.s_keep(admitted_keep),.s_last(admitted_last),.s_valid(admitted_valid),.s_ready(buffer_ready),
 .m_data(buffer_data),.m_last(buffer_last),.m_valid(buffer_valid),.m_ready(ofdm_ready));
 OFDM_mod_top_wrp ofdm_dut(.aclk(clk),.aresetn(resetn),.s00_axi_aclk(clk),.s00_axi_aresetn(resetn),
 .s00_axi_awaddr(f_awaddr),.s00_axi_awprot(3'd0),.s00_axi_awvalid(f_awvalid[0]),.s00_axi_awready(f_awready[0]),
 .s00_axi_wdata(f_wdata),.s00_axi_wstrb(f_wstrb),.s00_axi_wvalid(f_wvalid[0]),.s00_axi_wready(f_wready[0]),
 .s00_axi_bresp(f_bresp[0+:2]),.s00_axi_bvalid(f_bvalid[0]),.s00_axi_bready(f_bready[0]),
 .s00_axi_araddr(f_araddr),.s00_axi_arprot(3'd0),.s00_axi_arvalid(f_arvalid[0]),.s00_axi_arready(f_arready[0]),.s00_axi_rdata(f_rdata[0+:32]),.s00_axi_rresp(f_rresp[0+:2]),.s00_axi_rvalid(f_rvalid[0]),.s00_axi_rready(f_rready[0]),
 .triggerIn(1'b1),.s00_axis_tready(ofdm_ready),.s00_axis_tdata(buffer_data),.s00_axis_tkeep(8'hff),.s00_axis_tlast(buffer_last),.s00_axis_tvalid(buffer_valid),
 .triggerOut(ofdm_trigger),.busyOut(ofdm_busy),.m00_axis_tvalid(ofdm_valid),.m00_axis_tdata(ofdm_data),.m00_axis_tkeep(ofdm_keep),.m00_axis_tlast(ofdm_last),.m00_axis_tready(up_ready));
 TxUpsampleIFS_tcc_wrp up_dut(.aclk(clk),.aresetn(resetn),.s00_axi_aclk(clk),.s00_axi_aresetn(resetn),
 .s00_axi_awaddr(f_awaddr),.s00_axi_awvalid(f_awvalid[1]),.s00_axi_awready(f_awready[1]),.s00_axi_wdata(f_wdata),.s00_axi_wstrb(f_wstrb),.s00_axi_wvalid(f_wvalid[1]),.s00_axi_wready(f_wready[1]),
 .s00_axi_bresp(f_bresp[2+:2]),.s00_axi_bvalid(f_bvalid[1]),.s00_axi_bready(f_bready[1]),.s00_axi_araddr(f_araddr),.s00_axi_arvalid(f_arvalid[1]),.s00_axi_arready(f_arready[1]),.s00_axi_rdata(f_rdata[32+:32]),.s00_axi_rresp(f_rresp[2+:2]),.s00_axi_rvalid(f_rvalid[1]),.s00_axi_rready(f_rready[1]),
 .triggerIn(ofdm_valid),.s00_axis_tready(up_ready),.s00_axis_tdata(ofdm_data),.s00_axis_tkeep(ofdm_keep),.s00_axis_tlast(ofdm_last),.s00_axis_tvalid(ofdm_valid),
 .triggerOut(dac_trigger),.m00_axis_tvalid(dac_valid),.m00_axis_tdata(dac_data),.m00_axis_tkeep(dac_keep),.m00_axis_tlast(dac_last),.m00_axis_tready(1'b1),
 .p3_starvation_export(starvation),.legacy_arm_export(legacy_arm));
 // Fixture-only observation of actual RF core state; not a new CSR schema.
 assign start_event=tx_owner.owner.owner.core.start_event;
 assign complete_event=tx_owner.owner.owner.core.complete_event;
 assign status_rf={8'hc1,tx_owner.owner.owner.core.faults[15:0],3'd0,
  tx_owner.owner.owner.core.armed,tx_owner.owner.owner.core.finished,permit,owner_busy,buffer_fault};
 reg [63:0] grids=0,ofdms=0,dacs=0;assign grid_words=grids;assign ofdm_words=ofdms;assign dac_words=dacs;
 longint cycles=0;time previous_edge=0;reg clock_observed=0;
 integer gf,of,df,ev,fi,fo,fs,cp,fault_file;longint last_dac_cycle=-1;
 initial begin
  gf=$fopen("TX_GRID.tsv","w");of=$fopen("TX_OFDM.tsv","w");df=$fopen("TX_DAC.tsv","w");ev=$fopen("TX_EVENTS.tsv","w");
  fi=$fopen("TX_IFFT_INPUT.tsv","w");fo=$fopen("TX_IFFT_OUTPUT.tsv","w");fs=$fopen("TX_SCALED.tsv","w");cp=$fopen("TX_CP.tsv","w");
 end
 task check(input ok,input string why);integer ef;begin if(ok!==1'b1)begin
  ef=$fopen("TX_SIM_FAILED.txt","w");$fdisplay(ef,"%s",why);$fclose(ef);
  $fatal(1,"TCC1 DSP %s cycle%0d grid%0d ofdm%0d dac%0d status%08h",why,cycles,grids,ofdms,dacs,status_rf);
 end end endtask
 always @(posedge clk)begin
  cycles=cycles+1;
  if(observe_clock)begin
   if(clock_observed)check($time-previous_edge==4069,"RF clock paused or period changed during DSP");
   previous_edge=$time;clock_observed=1;
  end
  if(resetn)begin
   check(legacy_arm==0,"legacy P3 ARM never configured in the continuous candidate");
   if(tx_owner.owner.owner.core.faults!=0||buffer_fault||starvation||frontend_faults!=0||command_fault)begin
    fault_file=$fopen("TX_CONTINUOUS_FAULT.json","w");
    $fdisplay(fault_file,"{\"cycle\":%0d,\"core_faults\":%0d,\"first_fault\":%0d,\"epoch\":%0d,\"begun\":%0d,\"committed\":%0d,\"released\":%0d,\"cp\":%0d,\"started\":%0d,\"completed\":%0d,\"buffer_fault\":%0d,\"starvation\":%0d,\"frontend_faults\":%0d,\"last_dac_cycle\":%0d,\"dac_words\":%0d}",
      cycles,tx_owner.owner.owner.core.faults,tx_owner.owner.owner.core.first_fault,tx_owner.owner.owner.core.epoch,
      tx_owner.owner.owner.core.begun,tx_owner.owner.owner.core.committed,tx_owner.owner.owner.core.released,
      tx_owner.owner.owner.core.cp_completed,tx_owner.owner.owner.core.started,tx_owner.owner.owner.core.completed,
      buffer_fault,starvation,frontend_faults,last_dac_cycle,dacs);$fclose(fault_file);flush();
    check(0,"actual continuous owner/DSP fault; no fault masking or artificial DAC padding");
   end
   if(s_valid&&s_ready)begin
    check(!$isunknown({s_data,s_last})&&s_last==(grids%12180==12179),"primary full-grid input LAST/known data");
    $fdisplay(gf,"%016h ff %1h 0 %0d",s_data,s_last,cycles);grids=grids+1;
   end
   if(ofdm_valid&&up_ready)begin
    check(!$isunknown({ofdm_data,ofdm_keep,ofdm_last})&&ofdm_keep==255&&ofdm_last==(ofdms%15472==15471),"original OFDM full CP output");
    $fdisplay(of,"%016h %02h %1h %1h %0d",ofdm_data,ofdm_keep,ofdm_last,ofdm_trigger,cycles);ofdms=ofdms+1;
   end
   if(dac_valid)begin
    last_dac_cycle=cycles;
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
`default_nettype wire
